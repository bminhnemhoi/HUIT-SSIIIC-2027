"""Đo mô tả ảnh và phát hiện ảnh đăng lại trên một tập ảnh có nhãn (F21 T039, AC-F21-17).

Tập ảnh là một tệp nhãn JSONL, mỗi dòng một ảnh: ``file`` (cạnh tệp nhãn), ``sha256``, ``fields`` (đáp án theo
``VisionFields``, ``null`` khi tệp không mở được) và ``duplicate_of`` (ảnh gốc, phải đứng ở dòng trên, hoặc ``null``).
``data/scenarios/S5-anh-kem-tin-2025-11/image_labels.jsonl`` là một ví dụ của tập phát triển.

Chỉ tệp nhãn có trong ``eval/FROZEN.md`` với đúng băm mới được gọi là "tập giữ riêng". Nhãn giữ ``sha256`` của từng ảnh
nên đổi một ảnh cũng làm lệnh dừng. Ảnh đi qua kho ảnh thật (xóa EXIF) và ``describe_image`` như khi tiếp nhận.

Cách dùng (từ gốc repo, Ollama phải đang chạy; ``--provider none`` thì chỉ đo ảnh trùng):
  backend/.venv/Scripts/python.exe eval/image_eval.py --labels <tệp nhãn> --provider ollama --out <bảng.md>
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import sys
import tempfile
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan.config import EPHEMERAL_STATE, get_settings  # noqa: E402
from cuunan.extraction.image_models import VISION_PROMPT_VERSION, VisionFields  # noqa: E402
from cuunan.extraction.vision import (  # noqa: E402
    VisionCache,
    VisionClient,
    describe_image,
    make_vision_client,
)
from cuunan.fusion.image_checks import DUPLICATE_MAX_DISTANCE, life_signal  # noqa: E402
from cuunan.fusion.image_hash import fingerprints, nearest  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402
from cuunan.service.images import ImageUpload  # noqa: E402

from eval.freeze import DEFAULT_FROZEN_MD, FreezeError, load_frozen, sha256_lf, verify  # noqa: E402
from eval.metrics import wilson  # noqa: E402

FIELDS = {
    "water_level": "Mức nước",
    "people_visible": "Số người thấy được",
    "on_roof": "Có người trên mái",
    "boat_visible": "Có thuyền",
    "structural_damage": "Hư hại công trình",
    "repost_signs": "Dấu hiệu đăng lại (đúng cả tập)",
}
HELD_OUT_DIR = "eval/images/heldout/"  # tệp ở đây phải có trong sổ mới được chạy
RECALL_TARGET = 0.90  # [Mục tiêu] SC-003


class EvalError(ValueError):
    """Tập ảnh sai luật: dừng, không in số."""


def read_labels(labels: Path) -> list[dict[str, Any]]:
    """Đọc và kiểm tập ảnh: tệp có thật, đúng ``sha256``, đáp án đúng lược đồ, ảnh gốc đứng trước bản đăng lại."""
    rows = [json.loads(line) for line in labels.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise EvalError("tệp nhãn trống")
    seen: set[str] = set()
    for row in rows:
        name = str(row["file"])
        path = (labels.parent / name).resolve()
        if not path.is_relative_to(labels.parent.resolve()) or not path.is_file():
            raise EvalError(f"không thấy ảnh {name} cạnh tệp nhãn")
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["sha256"]:
            raise EvalError(f"ảnh {name} không khớp sha256 trong nhãn")
        if name in seen:
            raise EvalError(f"ảnh {name} có hai dòng nhãn")
        if row["duplicate_of"] is not None and row["duplicate_of"] not in seen:
            raise EvalError(f"ảnh gốc của {name} phải đứng ở dòng trên")
        if row["fields"] is not None:
            VisionFields.model_validate(row["fields"])
        seen.add(name)
    return rows


def is_held_out(labels: Path, *, frozen: Path, root: Path) -> bool:
    """Có trong sổ và khớp băm. Có trong sổ mà lệch, hoặc nằm ở thư mục giữ riêng mà chưa vào sổ, thì ``FreezeError``."""
    try:
        key = labels.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return False
    if key not in load_frozen(frozen, scenario_frozen=None) and not key.startswith(HELD_OUT_DIR):
        return False
    return verify(labels, "ket-qua", frozen_path=frozen, root=root).matched


def rate(hits: int, n: int) -> dict[str, Any]:
    low, high = wilson(hits / n, n) if n else (None, None)
    return {
        "hits": hits,
        "n": n,
        "rate": round(hits / n, 3) if n else None,
        "ci_low": None if low is None else round(low, 3),
        "ci_high": None if high is None else round(high, 3),
    }


def evaluate(
    labels: Path, client: VisionClient | None, *, frozen: Path = DEFAULT_FROZEN_MD, root: Path = ROOT
) -> dict[str, Any]:
    """Một lượt đo. ``client`` rỗng thì chỉ đo phần không cần mô hình."""
    held_out = is_held_out(labels, frozen=frozen, root=root)
    rows = read_labels(labels)
    failures: list[dict[str, str]] = []
    hits = dict.fromkeys(FIELDS, 0)
    prints: dict[str, tuple[int, ...]] = {}
    unreadable = described = 0
    life = {"real": 0, "flagged": 0, "both": 0}
    with tempfile.TemporaryDirectory(prefix="do-anh-") as tmp:
        settings = get_settings().model_copy(
            update={
                **EPHEMERAL_STATE,
                "llm_provider": "none",
                "vision_provider": "none",
                "media_dir": Path(tmp) / "media",
                "vision_cache": Path(tmp) / "vision.json",  # rỗng: không lấy lại mô tả của lượt trước
            }
        )
        store = CommandCenter(settings, use_configured_client=False).images
        cache = VisionCache(settings.vision_cache)
        for row in rows:
            name, raw = row["file"], (labels.parent / row["file"]).read_bytes()
            mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
            upload = ImageUpload(mime, base64.b64encode(raw).decode("ascii"))
            att = store.store_uploads([upload], msg_id=name, received_at=datetime.now(UTC))[0]
            if att.mime == "khac":
                unreadable += 1
                if row["fields"] is not None:
                    failures.append(_failure(name, "mô tả", "không mở được tệp", "mở được"))
                continue
            data = store.media.path_of(att.stored_ref).read_bytes()
            prints[name] = fingerprints(data)
            if row["fields"] is None:
                failures.append(_failure(name, "mô tả", "mở được tệp", "không mở được"))
                continue
            if client is None:
                continue
            want = VisionFields.model_validate(row["fields"])
            danger = life_signal(want, life_rule_fired=False) is not None
            life["real"] += danger
            seen, reason, _ = describe_image(att, data, client, cache, settings)
            if seen is None:
                failures.append(_failure(name, "mô tả", reason or "không rõ lý do", "có mô tả"))
                continue
            described += 1
            got = VisionFields.model_validate(seen.model_dump(include=set(VisionFields.model_fields)))
            flagged = life_signal(got, life_rule_fired=False) is not None
            life["flagged"] += flagged
            life["both"] += flagged and danger
            for field in FIELDS:
                mine, right = _plain(got, field), _plain(want, field)
                if mine == right:
                    hits[field] += 1
                else:
                    failures.append(_failure(name, field, mine, right))
    n = sum(row["fields"] is not None for row in rows)
    if client is not None and not described:
        raise EvalError("mô hình đọc ảnh không cho mô tả nào: chưa đo được gì")
    return {
        "held_out": held_out,
        "labels": labels.name,
        "labels_sha256": sha256_lf(labels),
        "images": len(rows),
        "unreadable": unreadable,
        "model": client.model_name() if client else None,
        "prompt_version": VISION_PROMPT_VERSION,
        "commit": _commit(ROOT) or "không rõ",
        "measured_at": datetime.now(UTC).isoformat(timespec="minutes"),
        "fields": {f: rate(hits[f], n) for f in FIELDS} if client else {},
        "life_flag": {
            "recall": rate(life["both"], life["real"]),
            "precision": rate(life["both"], life["flagged"]),
        }
        if client
        else {},
        "duplicates": _duplicates(rows, prints, failures),
        "failures": failures,
    }


def _plain(fields: VisionFields, name: str) -> str:
    value = fields.model_dump(mode="json")[name]
    return ", ".join(sorted(value)) or "không có" if isinstance(value, list) else str(value)


def _failure(file: str, what: str, got: str, want: str) -> dict[str, str]:
    return {"file": file, "what": what, "got": got, "want": want}


def _duplicates(
    rows: Sequence[dict[str, Any]], prints: dict[str, tuple[int, ...]], failures: list[dict[str, str]]
) -> dict[str, Any]:
    """Như khi tiếp nhận: mỗi ảnh so với các ảnh đến trước nó, lấy ảnh gần nhất trong ngưỡng. Tìm ra ảnh của nhóm khác
    là báo nhầm, và nếu ảnh đó thật sự là bản đăng lại thì cũng là bỏ sót."""
    group: dict[str, str] = {}
    known: dict[str, tuple[int, ...]] = {}
    found = flagged = real = 0
    for row in rows:
        name, origin = row["file"], row["duplicate_of"]
        group[name] = group[origin] if origin else name
        mine = prints.get(name)
        hit = nearest(mine, known, max_distance=DUPLICATE_MAX_DISTANCE) if mine else None
        right = hit is not None and group[hit[0]] == group[name]
        real += origin is not None
        flagged += hit is not None
        found += right
        if not right and (origin is not None or hit is not None):
            got = f"trùng {hit[0]}" if hit else "không trùng ảnh nào"
            want = f"trùng {origin}" if origin else "không trùng ảnh nào"
            failures.append(_failure(name, "ảnh trùng", got, want))
        if mine:
            known[name] = mine
    return {
        "max_distance": DUPLICATE_MAX_DISTANCE,
        "precision": rate(found, flagged),
        "recall": rate(found, real),
    }


def _cell(r: dict[str, Any]) -> str:
    if not r["n"]:
        return "không đo được"
    low, high = (f"{100 * r[k]:.1f}".replace(".", ",") for k in ("ci_low", "ci_high"))
    return f"{100 * r['hits'] / r['n']:.1f}% ({low}–{high})".replace(".", ",", 1)


def render(report: dict[str, Any]) -> str:
    """Bảng Markdown. Nhãn tập đứng ngay dưới tiêu đề để không ai chép số mà bỏ nhãn."""
    label = (
        "**Tập giữ riêng**: tệp nhãn khớp băm trong `eval/FROZEN.md`."
        if report["held_out"]
        else "**Không phải số giữ riêng**: tệp nhãn chưa có trong `eval/FROZEN.md`. Số chỉ để phát triển, không công bố."
    )
    lines = [
        "# Đo mô tả ảnh và ảnh đăng lại (F21)",
        "",
        label,
        "",
        f"- Tệp nhãn `{report['labels']}`, SHA-256 `{report['labels_sha256']}`, {report['images']} ảnh, "
        f"{report['unreadable']} tệp không mở được.",
        f"- Commit `{report['commit']}`, câu lệnh `{report['prompt_version']}`, mô hình "
        f"`{report['model'] or 'không có'}`, đo lúc {report['measured_at']}.",
        "- Trong ngoặc là khoảng tin cậy Wilson 95%.",
        "",
    ]
    if report["fields"]:
        lines += ["| Trường | Đúng | Độ chính xác |", "|---|---:|---|"]
        lines += [f"| {FIELDS[f]} | {r['hits']}/{r['n']} | {_cell(r)} |" for f, r in report["fields"].items()]
        for key, name in (("recall", "độ nhạy"), ("precision", "độ chính xác")):
            r = report["life_flag"][key]
            lines.append(f"| Cờ tính mạng IMG-L1: {name} | {r['hits']}/{r['n']} | {_cell(r)} |")
        lines += ["", "Ảnh không có mô tả hợp lệ được tính là sai ở mọi trường, và là bỏ sót ở cờ tính mạng."]
    else:
        lines.append("Không đo mô tả ảnh: không có mô hình đọc ảnh.")
    dup = report["duplicates"]
    lines += [
        "",
        f"| Ảnh đăng lại (Hamming ≤ {dup['max_distance']}) | Đếm | Kết quả |",
        "|---|---:|---|",
        f"| Độ chính xác | {dup['precision']['hits']}/{dup['precision']['n']} | {_cell(dup['precision'])} |",
        f"| Độ nhạy, đích {RECALL_TARGET:.2f} [Mục tiêu] | {dup['recall']['hits']}/{dup['recall']['n']} | "
        f"{_cell(dup['recall'])} |".replace("0.90", "0,90"),
        "",
        f"## Ca hỏng ({len(report['failures'])})",
        "",
    ]
    if report["failures"]:
        lines += ["| Ảnh | Phần | Hệ thống | Đáp án |", "|---|---|---|---|"]
        lines += [
            f"| {f['file']} | {FIELDS.get(f['what'], f['what'])} | {f['got']} | {f['want']} |"
            for f in report["failures"]
        ]
    else:
        lines.append("Không có.")
    return "\n".join(lines) + "\n"


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--labels", type=Path, required=True, help="tệp nhãn JSONL, ảnh nằm cạnh nó")
    ap.add_argument("--provider", choices=("none", "ollama"), default="none")
    ap.add_argument("--frozen", type=Path, default=DEFAULT_FROZEN_MD, help="sổ đóng băng")
    ap.add_argument("--out", type=Path, default=None, help="ghi bảng Markdown vào tệp này")
    args = ap.parse_args(argv)
    try:
        if is_held_out(args.labels, frozen=args.frozen, root=ROOT):
            if args.out is None:
                raise EvalError("tập giữ riêng phải ghi bảng ra tệp: thêm --out")
            measured = args.out.read_text(encoding="utf-8") if args.out.exists() else ""
            if f"câu lệnh `{VISION_PROMPT_VERSION}`" in measured:
                raise EvalError(f"{args.out} đã có số của câu lệnh {VISION_PROMPT_VERSION}: chỉ đo một lần")
        client = None
        if args.provider == "ollama":
            client = make_vision_client(get_settings().model_copy(update={"vision_provider": "ollama"}))
        report = evaluate(args.labels, client, frozen=args.frozen, root=ROOT)
    except (EvalError, FreezeError) as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    text = render(report)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
