"""Chạy các tệp ca và ghi bản tóm tắt lượt chạy (F24 T009, AC-F24-08, AC-F24-18).

    backend/.venv/Scripts/python.exe eval/run_cases.py [--provider none|ollama] [--out eval/results/<thư mục>] [tệp ca…]

Không nêu tệp thì chạy mọi tệp ca tiếp nhận trong bảng khai, trừ tập giữ riêng ``giu-rieng-*.yaml``. In trước các lỗi
đã biết còn phá bất biến an toàn kèm tính năng phải sửa, rồi tới ca hỏng và số đếm. Tệp ``cases.json`` chỉ có mã ca, mức
và lý do, không có văn bản tin.
Mã thoát 0 khi mọi ca đạt (lỗi đã biết đang hỏng như ghi được tính là đạt, đếm riêng), 1 khi có ca hỏng.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

import yaml  # noqa: E402
from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import get_settings  # noqa: E402
from cuunan.policy import POLICY_VERSION  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402

from eval import grade, provider  # noqa: E402
from eval.freeze import sha256_file  # noqa: E402
from eval.run_summary import build_summary, machine_info  # noqa: E402

CASES = ROOT / "eval" / "cases"
MANIFEST = CASES / "manifest.yaml"
# Tệp ca có provider và bộ chấm riêng, không đi qua pipeline tiếp nhận
OTHER_PIPELINES = frozenset(
    {
        "viet-lai-bao-cao.yaml",
        "ly-do.yaml",
        "gop-trung.yaml",
        "dien-giai-dieu-dong.yaml",
        "phan-biet-muc.yaml",
        "image.yaml",
        "cap-ho.yaml",
        "cap-ho-kiem.yaml",
        "cap-ho-kiem-2.yaml",
        "chiu-loi-go.yaml",
        "doc-cap-cuu.yaml",
        "het-thuoc.yaml",
        "bo-qua.yaml",
        "doc-cap-cuu-kiem.yaml",
    }
)
# Tập giữ riêng chỉ được đo khi có người duyệt (eval/PROTOCOL.md mục 2): phải nêu đích danh tệp, không chạy theo mặc định
HELD_OUT_PREFIX = "giu-rieng-"


def default_files() -> list[Path]:
    """Tệp ca của bộ chấm này: mọi dòng của bảng khai nằm ngay trong ``eval/cases/``, trừ tệp của đường ống khác và tập
    giữ riêng của F24. Dòng ``../e2e/*.yaml`` là kịch bản đầu–cuối, chạy bằng ``eval/e2e_runner.py``."""
    return [
        CASES / name
        for name in sorted(manifest())
        if name not in OTHER_PIPELINES and "/" not in name and not name.startswith(HELD_OUT_PREFIX)
    ]


def manifest() -> dict[str, dict[str, Any]]:
    rows = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    return {row["file"]: row for row in rows}


def load_cases(path: Path) -> list[dict[str, Any]]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def case_id(case: dict[str, Any]) -> str:
    """Mã ca là từ đầu của mô tả (``01``, ``tin-hon-hop``)."""
    return str(case["description"]).split()[0]


def run_file(path: Path, llm_provider: str = "none") -> list[dict[str, Any]]:
    rows = []
    provinces = manifest().get(path.name, {}).get("area")
    for case in load_cases(path):
        vars = case["vars"]
        result = provider.run_case(vars, llm_provider, provinces)
        if result.get("mode") == "chen_lenh":
            ok, fails = grade.grade_injection(result)
            out = {
                "pass": ok,
                "reasons": [{"code": "EXPECT", "message_vi": f} for f in fails],
                "violation": False,
            }
            level = result["injected"]["priority"]
        else:
            out, level = grade.outcome(result, vars), result.get("priority")
        rows.append(
            {
                "file": path.name,
                "case": case_id(case),
                "level": level,
                "source": result.get("source"),
                "owner": (vars.get("known_defect") or {}).get("owner"),
                **out,
            }
        )
    return rows


def is_known_defect(row: dict[str, Any]) -> bool:
    """Ca qua nhờ dấu lỗi đã biết: đang hỏng như ghi."""
    return row["pass"] and any(r["code"].startswith("KNOWN_DEFECT(") for r in row["reasons"])


def summarise(
    rows: Sequence[dict[str, Any]], files: Sequence[Path], llm_provider: str, started: datetime
) -> dict[str, Any]:
    roles = {f.name: manifest().get(f.name, {}).get("role") for f in files}
    known = sum(is_known_defect(r) for r in rows)
    settings = get_settings()
    run = {
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_commit": _commit(ROOT),
        "ruleset_version": RULESET_VERSION,
        "policy_version": POLICY_VERSION,
        "requested_provider": llm_provider,
        "mode": settings.mode.value,
        "files": {f"eval/cases/{f.name}": sha256_file(f) for f in files},
    }
    return build_summary(
        # nhiều tệp khác vai trò thì cả lượt mang vai trò yếu nhất
        dataset_role="giu-rieng" if set(roles.values()) == {"giu-rieng"} else "phat-trien",
        run=run,
        counts={
            "total": len(rows),
            "pass": sum(r["pass"] for r in rows) - known,
            "fail": sum(not r["pass"] for r in rows),
            "known_defect": known,
            "violations": sum(r["violation"] for r in rows),
        },
        by_source=Counter(r["source"] for r in rows if r["source"]),
        machine=machine_info(),
    )


def report_lines(rows: Sequence[dict[str, Any]], summary: dict[str, Any]) -> list[str]:
    def line(r: dict[str, Any]) -> str:
        why = "; ".join(f"{x['code']}: {x['message_vi']}" for x in r["reasons"])
        return f"  {r['file']} {r['case']}: {why}"

    unsafe = [r for r in rows if is_known_defect(r) and r["violation"]]
    other = [r for r in rows if is_known_defect(r) and not r["violation"]]
    failed = [r for r in rows if not r["pass"]]
    out: list[str] = []
    for title, group in (
        ("LỖI ĐÃ BIẾT CÒN PHÁ BẤT BIẾN AN TOÀN, CHƯA SỬA", unsafe),
        ("Ca hỏng", failed),
        ("Lỗi đã biết, đang hỏng như ghi", other),
    ):
        if group:
            out += [f"{title}: {len(group)}", *map(line, group)]
    c = summary["counts"]
    out.append(
        f"{c['total']} ca: {c['pass']} đạt, {c['fail']} hỏng, {c['known_defect']} lỗi đã biết, {c['violations']} vi phạm"
        f" bất biến; nguồn {summary['by_source']}; bộ luật {summary['ruleset_version']}"
    )
    if summary["warning_vi"]:
        out.append(summary["warning_vi"])
    return out


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Chạy các tệp ca đánh giá và ghi bản tóm tắt")
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--provider", default="none", help="none | ollama")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    files = args.files or default_files()
    started = datetime.now(UTC)
    rows = [row for f in files for row in run_file(f, args.provider)]
    summary = summarise(rows, files, args.provider, started)
    print("\n".join(report_lines(rows, summary)))
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        for name, body in (("summary.json", summary), ("cases.json", rows)):
            text = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
            (args.out / name).write_text(text, encoding="utf-8", newline="\n")
    return 1 if summary["counts"]["fail"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
