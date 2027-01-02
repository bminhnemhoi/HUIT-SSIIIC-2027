"""Cùng một tin gõ bốn cách: như viết, bỏ dấu, teencode, cả hai. Mức có đổi không, và P1 nào mất (F07 T036, AC-F07-17).

    python eval/robustness.py                                        # S1 và S3
    python eval/robustness.py --scenario S1-dong-dak-lak-2025-11
    python eval/robustness.py --cases eval/cases/chiu-loi-go.yaml [--list]
    python eval/robustness.py --habits [--cases <tệp>] [--list]      # mọi tệp ca phát triển, thêm các thói quen nhắn tin

``--habits`` viết lại từng tin theo các thói quen không đổi nghĩa (gạch ngang, xuống dòng, biểu tượng, lời chào, lời cảm ơn…) rồi
đếm hai chiều: tin đang P1 bị rơi, và tin đang không P1 bị đẩy lên P1. So với mức của chính tin đó như viết, không so với nhãn.

Chạy ở gốc repo bằng Python của ``backend/.venv``, OFFLINE, chỉ quy tắc. Mỗi kịch bản được đọc theo hai cách:

* ``phát lại``: cả kịch bản đi qua hệ thống, lấy mức của sự vụ lúc tin đến;
* ``đọc riêng``: từng tin một mình, kèm một ghim trong địa bàn. Một tin mất dấu hiệu nguy hiểm nhưng nằm trong sự vụ đã là P1
  thì phát lại không thấy, đọc riêng thì thấy.

Chỉ in mã tin và số, không in văn bản tin của kịch bản. Cách gõ đổi chưa tới ``MIN_CHANGED`` tin thì ghi "không đo được".
Từ chối tập giữ riêng (mã thoát 2): chỉ ``eval/measure_once.py`` được mở chúng, một lần.
Mã thoát 1 khi có tin nhãn P1, viết đủ dấu thì ra P1, mà gõ kiểu khác thì rơi xuống P2 hay P3. Rơi vào hàng chờ người duyệt
được liệt kê riêng, không tính là mất.
"""

from __future__ import annotations

import argparse
import io
import json
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, Settings  # noqa: E402
from cuunan.domain.enums import Channel  # noqa: E402
from cuunan.domain.models import ExtractedRequest, RawMessage, ReportedLocation  # noqa: E402
from cuunan.fusion.dedup import new_incident  # noqa: E402
from cuunan.nlp.normalize import fold  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.replay.evaluate import message_rows  # noqa: E402
from cuunan.replay.field_f1 import compare_variants  # noqa: E402
from cuunan.replay.frozen import frozen_files, is_held_out, register_path  # noqa: E402
from cuunan.replay.runner import ReplayRunner  # noqa: E402
from cuunan.replay.scenario import Scenario, list_scenarios, load_scenario, settings_for  # noqa: E402
from cuunan.replay.variants import generate_variants  # noqa: E402
from cuunan.service.center import CommandCenter  # noqa: E402
from cuunan.triage.scoring import TRIAGE_MODEL_VERSION, triage  # noqa: E402

from eval.freeze import sha256_file  # noqa: E402

DATA = ROOT / "data"
MANIFEST = ROOT / "eval" / "cases" / "manifest.yaml"
SCENARIOS = ("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10")  # phát triển, hiệu chuẩn
AS_WRITTEN = "nhu_viet"
SPELLINGS_VI = {
    AS_WRITTEN: "Như viết",
    "no_diacritics": "Bỏ dấu",
    "teencode": "Teencode",
    "combined": "Bỏ dấu và teencode",
    "old_admin": "Tên xã cũ",
}
MIN_CHANGED = 10  # ít tin đổi hơn thì con số chỉ nói về vài tin, không nói về cách gõ
# Trường có nhãn trong kịch bản; "commune_code" lấy từ cột ``ward_code``
FIELDS = ("hazards", "vulnerable", "people_count", "water_trend", "reporter_is_victim", "commune_code")
WAITING = "CHO_NGUOI_DUYET"
CREDIBILITY = 0.5
PIN = ReportedLocation(lat=12.9126, lon=109.1230, accuracy_m=15, source="pin")  # như priority_levels.py


class HeldOutError(ValueError):
    """Tập giữ riêng: lệnh này không mở."""


@dataclass(frozen=True, slots=True)
class Move:
    """Một tin viết đủ dấu thì ra P1, gõ kiểu khác thì không."""

    msg_id: str
    view: str  # "phát lại" | "đọc riêng"
    gold: str | None
    after: str | None

    @property
    def lost(self) -> bool:
        return self.gold == "P1" and self.after != WAITING


@dataclass(slots=True)
class Spelling:
    name: str
    changed: int  # số tin mà cách gõ này đổi thật
    total: int
    p1_recall: float | None = None
    p1_undertriage: int | None = None  # tin nhãn P1 ra P2, P3 hay không có mức
    fields: dict[str, dict[str, Any]] = field(default_factory=dict)
    moves: list[Move] = field(default_factory=list)

    @property
    def measurable(self) -> bool:
        return self.name == AS_WRITTEN or self.changed >= MIN_CHANGED


def spell(text: str, spelling: str) -> str:
    return text if spelling == AS_WRITTEN else generate_variants(text)[spelling]


def respell(scenario: Scenario, spelling: str) -> Scenario:
    """Cùng kịch bản, chỉ đổi cách gõ: mã tin, thứ tự, giờ và nhãn giữ nguyên."""
    return replace(scenario, messages=[replace(m, text=spell(m.text, spelling)) for m in scenario.messages])


def refuse_held_out(name: str, *, data_dir: Path = DATA) -> None:
    if is_held_out(data_dir, name):
        raise HeldOutError(f"{name} là tập giữ riêng: chỉ eval/measure_once.py được mở, một lần")


def refuse_held_out_cases(path: Path) -> None:
    """Theo tên, theo vai trò trong bảng khai, và theo băm: bản chép đổi tên của một tệp giữ riêng cũng bị từ chối."""
    roles = {r["file"]: r.get("role") for r in yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))}
    frozen = set(frozen_files(register_path(DATA)).values())
    if (
        path.name.startswith("giu-rieng")
        or roles.get(path.name) == "giu-rieng"
        or sha256_file(path) in frozen
    ):
        raise HeldOutError(f"{path.name} là tập giữ riêng: lệnh này không mở")


def _settings(tmp: Path, scenario: Scenario | None = None) -> Settings:
    base = Settings(_env_file=None, mode=OperatingMode.OFFLINE, llm_provider=LlmProvider.NONE)
    if scenario is not None:
        base = settings_for(base, scenario)
    return base.model_copy(
        update={**EPHEMERAL_STATE, "state_dir": tmp / "state", "llm_cache_path": tmp / "llm_cache.json"}
    )


def replay(scenario: Scenario) -> tuple[dict[str, str | None], dict[str, ExtractedRequest]]:
    """(mức của sự vụ lúc tin đến, kết quả trích xuất) theo mã tin."""
    with tempfile.TemporaryDirectory() as tmp:
        center = CommandCenter(_settings(Path(tmp), scenario), use_configured_client=False)
        runner = ReplayRunner(center)
        errors = runner.run_sync(scenario).errors
        if errors:
            raise SystemExit(f"lượt phát lại có lỗi: {errors[:3]}")
        levels = {r["msg_id"]: r["level"] for r in message_rows(center, scenario, runner.arrivals)}
        source = {mid: m.source_ref for mid, m in center.store.messages.items()}
        read = {r.report_id: r for inc in center.store.incidents.values() for r in inc.requests}
        return levels, {str(source[mid]): r for mid, r in read.items() if source.get(mid)}


def reader(tmp: Path, *, second_reader: bool = False) -> Callable[[str], str]:
    """Hàm đọc một tin một mình: trích xuất rồi xếp mức bằng ngưỡng của bàn trực, không có tin nào khác.

    Độ tin cậy đặt cố định ``CREDIBILITY``: nó đến từ bằng chứng quanh tin (vùng ngập, tin khác), không từ cách gõ, mà thấp thì
    mọi tin đều chờ người và che mất mức cần so."""
    settings = _settings(tmp).model_copy(update={"second_reader": second_reader})
    center = CommandCenter(settings, use_configured_client=False)

    def level(text: str) -> str:
        raw = RawMessage(channel=Channel.WEB, received_at=center.now(), text=text, reported_location=PIN)
        incident = new_incident(center.extraction.extract(raw).request)
        incident.credibility = CREDIBILITY
        s = center.settings
        return triage(
            incident,
            raw.received_at,
            abstain_below_confidence=s.abstain_below_extraction_confidence,
            theta1=s.triage_theta1,
            theta2=s.triage_theta2,
        ).category.value

    return level


def p1_moves(
    view: str,
    gold: Mapping[str, str | None],
    before: Mapping[str, str | None],
    after: Mapping[str, str | None],
) -> list[Move]:
    return [
        Move(mid, view, gold.get(mid), after.get(mid))
        for mid, level in before.items()
        if level == "P1" and after.get(mid) != "P1"
    ]


def _field_rows(requests: Mapping[str, ExtractedRequest], ids: Iterable[str]) -> list[dict[str, Any]]:
    rows = []
    for mid in ids:
        r = requests.get(mid)
        rows.append(
            {"id": mid}
            if r is None
            else {
                "id": mid,
                "hazards": [h.value for h in r.hazards],
                "vulnerable": [v.value for v in r.vulnerable],
                "people_count": r.people_count,
                "water_trend": r.water_trend.value,
                "reporter_is_victim": r.reporter_is_victim,
                "commune_code": r.location.commune_code,
            }
        )
    return rows


def measure(
    scenario: Scenario, level: Callable[[str], str], spellings: Sequence[str] = tuple(SPELLINGS_VI)
) -> list[Spelling]:
    """Bảng của một kịch bản. Cách gõ không đo được thì không phát lại."""
    gold = {mid: str(row.get("urgency") or "") for mid, row in scenario.labels.items()}
    gold_fields = [
        {"id": mid, **{f: row.get("ward_code" if f == "commune_code" else f) for f in FIELDS}}
        for mid, row in scenario.labels.items()
    ]
    p1 = [mid for mid, g in gold.items() if g == "P1"]
    out: list[Spelling] = []
    clean: tuple[dict[str, str | None], dict[str, str | None], list[dict[str, Any]]] | None = None
    for name in (AS_WRITTEN, *(s for s in spellings if s != AS_WRITTEN)):
        typed = respell(scenario, name)
        changed = sum(a.text != b.text for a, b in zip(scenario.messages, typed.messages, strict=True))
        row = Spelling(name, changed, len(scenario.messages))
        out.append(row)
        if not row.measurable:
            continue
        levels, requests = replay(typed)
        alone: dict[str, str | None] = {m.msg_id: level(m.text) for m in typed.messages}
        read = _field_rows(requests, gold)
        if clean is None:
            clean = levels, alone, read
        row.p1_recall = round(sum(levels.get(m) == "P1" for m in p1) / len(p1), 3) if p1 else None
        row.p1_undertriage = sum(levels.get(m) not in {"P1", WAITING} for m in p1)
        row.fields = compare_variants(gold_fields, clean[2], read, fields=FIELDS)
        row.moves = p1_moves("phát lại", gold, clean[0], levels) + p1_moves(
            "đọc riêng", gold, clean[1], alone
        )
    return out


def _ids(moves: Iterable[Move]) -> str:
    return ", ".join(f"{m.msg_id} ({m.view}: {m.after or 'không có mức'})" for m in moves) or "không có"


def render(name: str, rows: Sequence[Spelling]) -> str:
    lines = [
        f"\n{name}",
        "| Cách gõ | Tin đổi | Recall P1 | P1 ra P2, P3 | Trường lệch điểm |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        head = f"| {SPELLINGS_VI[r.name]} | {r.changed}/{r.total} |"
        if not r.measurable:
            lines.append(f"{head} không đo được | không đo được | không đo được |")
            continue
        gaps = [
            f"{f} {v['clean_f1']:.3f} → {v['variant_f1']:.3f}"
            for f, v in r.fields.items()
            if v["changed_ids"]
        ]
        lines.append(f"{head} {r.p1_recall} | {r.p1_undertriage} | {'; '.join(gaps) or 'không'} |")
    for r in rows[1:]:
        if not r.measurable:
            continue
        lines.append(f"{SPELLINGS_VI[r.name]}:")
        lines.append(f"  P1 mất vì cách gõ: {_ids(m for m in r.moves if m.lost)}")
        lines.append(f"  P1 chuyển chờ người duyệt: {_ids(m for m in r.moves if m.after == WAITING)}")
        lines.append(
            "  Hết P1, nhãn không phải P1: "
            + _ids(m for m in r.moves if m.gold != "P1" and m.after != WAITING)
        )
    return "\n".join(lines)


# ------------------------------------------------------------------ tệp ca ngắn


def measure_cases(
    cases: Sequence[Mapping[str, Any]], level: Callable[[str], str]
) -> dict[str, dict[str, str]]:
    """Cách gõ → mã ca → mức. Mỗi tin đọc riêng."""
    return {
        name: {str(c["description"]).split()[0]: level(spell(c["vars"]["text"], name)) for c in cases}
        for name in SPELLINGS_VI
        if name != "old_admin"
    }


def render_cases(cases: Sequence[Mapping[str, Any]], got: Mapping[str, Mapping[str, str]]) -> str:
    gold = {str(c["description"]).split()[0]: c["vars"]["expect_priority"] for c in cases}
    p1 = [i for i, g in gold.items() if g == "P1"]
    rest = [i for i in gold if i not in set(p1)]
    lines = [
        "| Cách gõ | P1 ra P1 | P1 chờ người | P1 ra P2, P3 | Không phải P1 ra P1 | Không phải P1 chờ người | Đúng mức |",
        "|---|---|---|---|---|---|---|",
    ]
    for name, levels in got.items():
        a, b = Counter(levels[i] for i in p1), Counter(levels[i] for i in rest)
        right = sum(levels[i] == g for i, g in gold.items())
        lines.append(
            f"| {SPELLINGS_VI[name]} | {a['P1']}/{len(p1)} | {a[WAITING]} | {a['P2'] + a['P3']} | {b['P1']}/{len(rest)}"
            f" | {b[WAITING]} | {right}/{len(gold)} |"
        )
    return "\n".join(lines)


# ------------------------------------------------------------------ thói quen nhắn tin

_PLACE = "Thôn Phú Lễ, xã Hòa Thành"
HABITS: dict[str, Callable[[str], str]] = {
    "Bỏ dấu câu, chữ thường": lambda t: " ".join(re.sub(r"[.,;:!?…]+", " ", t.lower()).split()),
    "Xuống dòng thay dấu câu": lambda t: re.sub(r"[.,;!?]\s*", "\n", t),
    "Gạch ngang thay dấu câu": lambda t: re.sub(r"[,.] ", " - ", t),
    "Chữ in hoa": str.upper,
    "Thêm biểu tượng": lambda t: f"🆘🆘 {t} 😭😭🙏",
    "Thêm lời chào": lambda t: f"Dạ em chào anh chị, cho em báo tin với ạ. {t}",
    "Thêm lời cảm ơn viết liền": lambda t: f"{t} Em cảm ơn anh chị nhiều ạ.",
    "Thêm số điện thoại viết liền": lambda t: f"{t} 0900000123",
    "Chẳng thay không": lambda t: re.sub(r"\b([Kk])hông\b", lambda m: "Chẳng" if m[1] == "K" else "chẳng", t),
    "Địa chỉ có dấu, lời không dấu": lambda t: f"{_PLACE}. {fold(t)}",
    "Lời không dấu, địa chỉ có dấu": lambda t: f"{fold(t).rstrip(' .')}. {_PLACE}",
}


def development_cases() -> list[Path]:
    """Tệp ca có vai trò phát triển trong bảng khai. Tập kiểm đã chấm một lần ("…-kiem") không dùng để tìm lỗi luật."""
    roles = {r["file"]: r.get("role") for r in yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))}
    return [
        MANIFEST.parent / name
        for name, role in sorted(roles.items())
        if role == "phat-trien" and "-kiem" not in name and (MANIFEST.parent / name).suffix == ".yaml"
    ]


def texts_in(path: Path) -> list[str]:
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))
    texts = (
        [(c.get("vars") or {}).get("text") for c in cases if isinstance(c, dict)]
        if isinstance(cases, list)
        else []
    )
    return [t for t in texts if isinstance(t, str) and t.strip()]


def measure_habits(texts: Iterable[str], level: Callable[[str], str]) -> dict[str, dict[str, Any]]:
    """Thói quen → số tin đổi chữ và các tin lệch mức, mỗi tin so với chính nó lúc chưa viết lại."""
    before = {t: level(t) for t in dict.fromkeys(texts)}
    out: dict[str, dict[str, Any]] = {}
    for name, retype in HABITS.items():
        typed = {t: new for t in before if (new := retype(t)) != t}
        after = {t: level(new) for t, new in typed.items()}
        out[name] = {
            "p1": sum(before[t] == "P1" for t in typed),
            "khac": sum(before[t] != "P1" for t in typed),
            "roi": [(t, after[t]) for t in typed if before[t] == "P1" and after[t] in {"P2", "P3"}],
            "cho_nguoi": [(t, after[t]) for t in typed if before[t] == "P1" and after[t] == WAITING],
            "len_p1": [(t, before[t]) for t in typed if before[t] != "P1" and after[t] == "P1"],
        }
    return out


def render_habits(got: Mapping[str, Mapping[str, Any]], *, listed: bool = False) -> str:
    lines = [
        "| Thói quen | P1 rơi xuống P2, P3 | P1 sang chờ người | Không phải P1 lên P1 |",
        "|---|---|---|---|",
    ]
    for name, r in got.items():
        lines.append(
            f"| {name} | {len(r['roi'])}/{r['p1']} | {len(r['cho_nguoi'])}/{r['p1']} | {len(r['len_p1'])}/{r['khac']} |"
        )
    for name, r in got.items() if listed else ():
        lines += [f"{name} · {key} {lv}: {t}" for key in ("roi", "cho_nguoi", "len_p1") for t, lv in r[key]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Mức có đổi khi cùng một tin gõ không dấu hay teencode không")
    ap.add_argument("--scenario", action="append", help=f"mặc định: {', '.join(SCENARIOS)}")
    ap.add_argument("--cases", type=Path, help="tệp ca ngắn (text, expect_priority) thay cho kịch bản")
    ap.add_argument(
        "--habits", action="store_true", help="viết lại theo thói quen nhắn tin, đếm mức lệch hai chiều"
    )
    ap.add_argument("--list", action="store_true", help="với --cases, --habits: in các tin lệch mức")
    ap.add_argument("--json", type=Path, help="ghi bảng dạng JSON (chỉ mã và số)")
    args = ap.parse_args(argv)
    print(f"{RULESET_VERSION} · {TRIAGE_MODEL_VERSION} · commit {_commit(ROOT)} · OFFLINE, chỉ quy tắc")

    with tempfile.TemporaryDirectory() as tmp:
        try:
            if args.habits:
                files = [args.cases] if args.cases else development_cases()
                for path in files:
                    refuse_held_out_cases(path)
                texts = [t for path in files for t in texts_in(path)]
                habits = measure_habits(texts, reader(Path(tmp)))
                print(f"{len(files)} tệp ca phát triển, {len(set(texts))} tin khác nhau, đọc riêng từng tin")
                print(render_habits(habits, listed=args.list))
                payload: Any = {
                    k: {n: v if isinstance(v, int) else len(v) for n, v in r.items()}
                    for k, r in habits.items()
                }
                lost: list[Any] = [x for r in habits.values() for x in r["roi"]]
            elif args.cases:
                refuse_held_out_cases(args.cases)
                cases = yaml.safe_load(args.cases.read_text(encoding="utf-8"))
                got = measure_cases(cases, reader(Path(tmp)))
                print(f"{args.cases.name}: tập phát triển, nhãn chưa rà, không dùng làm kết quả")
                print(render_cases(cases, got))
                gold = {str(c["description"]).split()[0]: c["vars"]["expect_priority"] for c in cases}
                moves = {
                    name: p1_moves("đọc riêng", gold, got[AS_WRITTEN], levels) for name, levels in got.items()
                }
                for name, found in moves.items():
                    if found:
                        print(f"{SPELLINGS_VI[name]}: P1 như viết, gõ kiểu này thì khác: {_ids(found)}")
                if args.list:
                    for c in cases:
                        mid, want = str(c["description"]).split()[0], c["vars"]["expect_priority"]
                        levels = [got[name][mid] for name in got]
                        if any(x != want for x in levels):
                            print(f"{mid} {want} -> {' '.join(levels)}: {c['vars']['text']}")
                payload = got
                lost = [m for found in moves.values() for m in found if m.lost]
            else:
                names = args.scenario or list(SCENARIOS)
                for name in names:
                    refuse_held_out(name)
                    if name not in list_scenarios(DATA):
                        print(f"Không thấy kịch bản {name}", file=sys.stderr)
                        return 2
                level = reader(Path(tmp))
                tables = {name: measure(load_scenario(DATA, name), level) for name in names}
                for name, rows in tables.items():
                    print(render(name, rows))
                print("\nTập phát triển và hiệu chuẩn, nhãn chưa rà: số để tìm lỗi, không phải kết quả.")
                payload = {name: [asdict(r) for r in rows] for name, rows in tables.items()}
                lost = [m for rows in tables.values() for r in rows for m in r.moves if m.lost]
        except HeldOutError as exc:
            print(exc, file=sys.stderr)
            return 2
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if lost else 0


if __name__ == "__main__":
    raise SystemExit(main())
