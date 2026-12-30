"""Đo một lần trên các tập giữ riêng, đúng ``eval/PROTOCOL.md`` mục 2.1 (F24).

Một lệnh chạy hết: phát lại S2 và S4, tính chỉ số, so với đường cơ sở và biến thể cắt bỏ, chấm hai tệp ca giữ riêng và 50 cặp
chuẩn hóa. Mỗi tập chạy hai cấu hình trong cùng lần đo, đều OFFLINE, không mô hình ngôn ngữ: cấu hình Chung kết (quy tắc và
người đọc thứ hai) và chỉ quy tắc. Thư mục kết quả chỉ có mã tin, mức và số gộp, không có văn bản tin; màn hình chỉ in tiến độ
và bảng số gộp, để người chỉnh quy tắc xem được mà không thấy ca sai.

Lệnh từ chối chạy khi: cây mã còn tệp chưa commit, sổ đóng băng lệch, hoặc đã có một lần đo trước đó.

Chạy ở gốc repo, bằng venv của backend:
  python eval/measure_once.py --rehearse --out <thư mục tạm>          # chạy thử trên tập phát triển, không mở tập giữ riêng
  python eval/measure_once.py --out eval/results/<ngày>-do-mot-lan    # đo thật, một lần
  python eval/measure_once.py --verify eval/results/<ngày>-do-mot-lan # khi nhãn đã có người rà: chạy lại, đầu ra phải trùng

Mã thoát: 0 khi xong; 1 khi có vi phạm bất biến, có ca thật bị hạ mức vì nghi giả, hay ``--verify`` thấy lệch; 2 khi từ chối;
3 khi một bước hỏng (phần dở dang được giữ ở thư mục ``.hong-<giờ>`` để kê khai).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
MANIFEST = "do-mot-lan.json"
NOTICE = "Đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà."
REHEARSAL_NOTICE = "Chạy thử trên tập phát triển để kiểm lệnh đo. Không phải kết quả."
# Mã thoát 1 của bộ chấm nghĩa là "có ca hỏng" hay "có ca bị hạ mức": đó là kết quả đo, không phải lỗi chạy.
MEASURED = frozenset({0, 1})


# Mọi biến CUUNAN_* của lượt đo. Người đọc thứ hai đặt riêng theo từng cấu hình dưới đây.
BASE_ENV = {"CUUNAN_MODE": "OFFLINE", "CUUNAN_LLM_PROVIDER": "none"}


@dataclass(frozen=True, slots=True)
class Setup:
    """Một cấu hình được đo. ``folder`` là thư mục con của kết quả."""

    folder: str
    label: str
    second_reader: bool

    @property
    def env(self) -> dict[str, str]:
        return BASE_ENV | {"CUUNAN_SECOND_READER": str(self.second_reader).lower()}


FINAL = Setup("chung-ket", "Chung kết", second_reader=True)
RULES_ONLY = Setup("chi-quy-tac", "chỉ quy tắc", second_reader=False)
SETUPS = (FINAL, RULES_ONLY)


@dataclass(frozen=True, slots=True)
class Plan:
    scenarios: tuple[str, ...]
    cases: tuple[str, ...]
    pairs: str | None


OFFICIAL = Plan(
    ("S2-yagi-bac-bo-2024-09", "S4-ngap-ha-noi-2025-09"),
    ("giu-rieng-01.yaml", "giu-rieng-02.yaml"),
    "eval/normalise/cap-chuan-hoa.yaml",
)
REHEARSAL = Plan(("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10"), ("tiep-nhan.yaml",), None)

SCENARIO_ROWS: tuple[tuple[str, str], ...] = (
    ("incident_p1_recall", "Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến"),
    ("p1_under_triage_rate", "Sự vụ P1 bị xếp thấp hơn"),
    ("p1_to_human_rate", "Sự vụ P1 chuyển người xem"),
    ("true_case_downgraded_as_fake", "Ca thật bị hạ mức vì nghi giả"),
    ("invariant_violations", "Vi phạm bất biến"),
    ("p1_precision", "Tin xếp P1 đúng là P1"),
    ("priority_macro_f1", "F1 trung bình ba mức"),
    ("abstained_rate", "Tin chuyển người xem mức"),
    ("accepted_error_rate", "Sai mức trong phần máy tự nhận"),
    ("dedup_pairwise_precision", "Gộp trùng: độ chính xác theo cặp"),
    ("dedup_pairwise_recall", "Gộp trùng: độ phủ theo cặp"),
)


class RefusedError(RuntimeError):
    """Chưa đủ điều kiện để đo; chưa có tệp giữ riêng nào được mở."""


class StepError(RuntimeError):
    """Một bước dừng giữa chừng."""


def run_step(args: Sequence[str], setup: Setup = FINAL) -> int:
    """Chạy một bước trong tiến trình riêng với cấu hình đã khai. Đầu ra bị bỏ: bảng ca hỏng không được hiện ra."""
    # Biến CUUNAN_* của máy đang chạy không được đổi cấu hình đo.
    env = {k: v for k, v in os.environ.items() if not k.startswith("CUUNAN_")}
    env |= setup.env | {"PYTHONIOENCODING": "utf-8"}
    done = subprocess.run(
        [sys.executable, "-X", "utf8", *args],
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        check=False,
    )
    if done.returncode not in MEASURED:
        # Chỉ in loại lỗi: dấu vết có thể chép cả văn bản tin
        last = done.stderr.decode("utf-8", "replace").strip().splitlines()[-1:] or ["không có thông báo"]
        raise StepError(f"{args[0]} {args[1]}: mã thoát {done.returncode} ({last[0].split(':')[0][:80]})")
    return done.returncode


def commit() -> str:
    """Mã commit đầy đủ; từ chối khi có tệp theo dõi đã sửa, vì khi đó không ai dựng lại được bản đã đo."""

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True
        ).stdout.strip()

    if git("status", "--porcelain", "--untracked-files=no"):
        raise RefusedError("còn tệp đã sửa mà chưa commit")
    return git("rev-parse", "HEAD")


def check_register() -> None:
    """Sổ đóng băng khớp, và không có tệp cấu hình riêng của máy chen vào phép đo."""
    if (ROOT / ".env").exists():
        raise RefusedError("có tệp .env ở gốc repo: cấu hình riêng của máy sẽ đổi phép đo")
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "eval/freeze.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        check=False,
    )
    if done.returncode:
        raise RefusedError("sổ đóng băng eval/FROZEN.md không khớp: chạy eval/freeze.py --check để xem")


def refuse_second_run(results: Path, *, after_failure: bool) -> None:
    """Một lần đo đã xong thì không có lần thứ hai. Lần hỏng giữa chừng thì chạy lại được khi người chạy nói rõ."""
    for path in sorted(results.glob(f"*/{MANIFEST}")):
        before = _read(path)
        if before["rehearsal"]:
            continue
        if before["finished_at"] is not None:
            raise RefusedError(f"tập giữ riêng chỉ đo một lần, đã đo ở {path.parent.name}")
        if not after_failure:
            raise RefusedError(
                f"lần đo {path.parent.name} hỏng giữa chừng: kê khai ở PROTOCOL.md mục 7.1 rồi thêm --after-failure"
            )


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, body: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def measure_scenario(scenario: str, out: Path, setup: Setup) -> None:
    folder = out / setup.folder / scenario
    folder.mkdir(parents=True)
    rows = str(folder / "tung-tin.json")
    run_step(["-m", "cuunan.replay.cli", "--scenario", scenario, "--provider", "none", "--rows", rows], setup)
    for tool, result in (("eval/metrics.py", "report.json"), ("eval/compare.py", "so-sanh.json")):
        run_step([tool, "--mode", "kham-pha", "--replay", rows, "--out", str(folder)], setup)
        if not (folder / result).is_file():  # ngoại lệ của Python cũng là mã thoát 1
            raise StepError(f"{tool} không ghi {result} cho {scenario}")


def without_text(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Kết quả từng ca chỉ còn mã ca, mức và mã lý do: lời giải thích có thể nhắc lại câu chữ của ca."""
    return [
        {
            "case": r["case"],
            "level": r["level"],
            "pass": r["pass"],
            "violation": r["violation"],
            "codes": [reason["code"] for reason in r["reasons"]],
        }
        for r in rows
    ]


def measure_cases(name: str, out: Path, setup: Setup) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        run_step(["eval/run_cases.py", f"eval/cases/{name}", "--provider", "none", "--out", tmp], setup)
        body = {
            "summary": _read(Path(tmp) / "summary.json"),
            "cases": without_text(_read(Path(tmp) / "cases.json")),
        }
    _write(out / setup.folder / f"{Path(name).stem}.json", body)


def measure_pairs(pairs: str, out: Path) -> None:
    from cuunan.nlp.evaluate import evaluate_pairs

    path = ROOT / pairs
    report = evaluate_pairs(path, path.with_name("README.md"))
    report["failures"] = [f["id"] for f in report["failures"]]
    _write(out / f"{path.stem}.json", report)


def measure(plan: Plan, out: Path, *, jobs: int) -> None:
    steps: list[tuple[str, Callable[[], None]]] = []
    for u in SETUPS:
        steps += [
            *((f"{s}, {u.label}", lambda s=s, u=u: measure_scenario(s, out, u)) for s in plan.scenarios),
            *((f"{c}, {u.label}", lambda c=c, u=u: measure_cases(c, out, u)) for c in plan.cases),
        ]
    if plan.pairs is not None:  # chuẩn hóa chữ chạy trước cả hai bộ đọc: một lượt là đủ
        pairs = plan.pairs
        steps.append((pairs, lambda: measure_pairs(pairs, out)))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        running = [(name, pool.submit(step)) for name, step in steps]
        for name, job in running:
            job.result()
            print(f"xong {name}", flush=True)


def _cell(entry: Mapping[str, Any]) -> str:
    value = entry["value"]
    if isinstance(value, str):
        return value
    if entry["unit"] != "tỷ lệ":
        return f"{value:g}"
    low = min(entry["ci_low"], entry.get("wilson_low", entry["ci_low"]))
    high = max(entry["ci_high"], entry.get("wilson_high", entry["ci_high"]))
    return " ".join(f"{100 * value:.1f}% ({100 * low:.1f}–{100 * high:.1f}, n={entry['n']})".split()).replace(
        ".", ","
    )


def table(plan: Plan, out: Path, *, notice: str, ident: str) -> str:
    """Bảng số gộp, hai cấu hình cạnh nhau. Trong ngoặc là khoảng tin cậy 95%, lấy khoảng rộng hơn giữa bootstrap và Wilson."""
    reports = {
        f"{s}, {u.label}": _read(out / u.folder / s / "report.json") for s in plan.scenarios for u in SETUPS
    }
    lines = [
        "# Đo một lần",
        "",
        f"**{notice}**",
        "",
        f'Mã `{ident}`, OFFLINE, không mô hình ngôn ngữ. Cột "{FINAL.label}" là quy tắc và người đọc thứ hai (bộ phân loại thống '
        f'kê, chỉ chuyển tin P3 sang người trực); cột "{RULES_ONLY.label}" để thấy riêng phần của quy tắc. Trong ngoặc là khoảng tin '
        "cậy 95% (khoảng rộng hơn giữa bootstrap theo sự vụ và Wilson) và cỡ mẫu.",
        "",
        "| Chỉ số | " + " | ".join(reports) + " |",
        "|---" * (len(reports) + 1) + "|",
    ]
    for name, label in SCENARIO_ROWS:
        cells = [_cell(r["metrics"][name]) for r in reports.values()]
        lines.append(f"| {label} (`{name}`) | " + " | ".join(cells) + " |")
    lines += [
        "",
        "| Tệp ca | Cấu hình | Số ca | Đạt | Hỏng | Lỗi đã biết | Vi phạm bất biến |",
        "|---|---|---|---|---|---|---|",
    ]
    for name in plan.cases:
        for u in SETUPS:
            c = _read(out / u.folder / f"{Path(name).stem}.json")["summary"]["counts"]
            lines.append(
                f"| {name} | {u.label} | {c['total']} | {c['pass']} | {c['fail']} | {c['known_defect']} | "
                f"{c['violations']} |"
            )
    if plan.pairs is not None:
        p = _read(out / f"{Path(plan.pairs).stem}.json")
        lines += [
            "",
            f"Chuẩn hóa {p['pairs']} cặp: đúng {100 * p['word_accuracy']:.1f}% số từ, {len(p['failures'])} cặp còn sai.".replace(
                ".", ",", 1
            ),
        ]
    return "\n".join(lines) + "\n"


def unsafe(plan: Plan, out: Path) -> bool:
    """Điều kiện dừng công bố của giao thức (mục 6, điều 3), xét cả hai cấu hình."""
    stops = ("true_case_downgraded_as_fake", "invariant_violations")
    for folder in (out / u.folder for u in SETUPS):
        reports = [_read(folder / s / "report.json")["metrics"] for s in plan.scenarios]
        counts = [_read(folder / f"{Path(c).stem}.json")["summary"]["counts"] for c in plan.cases]
        if any(m[k]["value"] for m in reports for k in stops) or any(c["violations"] for c in counts):
            return True
    return False


def outputs(plan: Plan, out: Path) -> dict[str, Any]:
    """Phần đầu ra phải trùng khi chạy lại: từng tin, từng ca, từng cặp. Bỏ giờ chạy và thời gian máy."""
    found: dict[str, Any] = {}
    for u in SETUPS:
        folder = out / u.folder
        found |= {f"{s}, {u.label}": _read(folder / s / "tung-tin.json")["rows"] for s in plan.scenarios}
        found |= {f"{c}, {u.label}": _read(folder / f"{Path(c).stem}.json")["cases"] for c in plan.cases}
    if plan.pairs is not None:
        found[plan.pairs] = _read(out / f"{Path(plan.pairs).stem}.json")["failures"]
    return found


def verify(folder: Path, *, jobs: int) -> int:
    """Chạy lại đúng commit đã đo và so từng dòng (mục 2.1, điều 5)."""
    recorded = _read(folder / MANIFEST)
    if commit() != recorded["git_commit"]:
        raise RefusedError(f"đang ở commit khác với lần đo ({recorded['git_commit'][:12]})")
    check_register()
    plan = REHEARSAL if recorded["rehearsal"] else OFFICIAL
    with tempfile.TemporaryDirectory() as tmp:
        again = Path(tmp) / "lai"
        measure(plan, again, jobs=jobs)
        before, after = outputs(plan, folder), outputs(plan, again)
    changed = [name for name in before if before[name] != after[name]]
    print(f"LỆCH: {', '.join(changed)}" if changed else "Trùng từng dòng với lần đo đã lưu.")
    return int(bool(changed))


def official(
    out: Path, *, rehearse: bool, jobs: int, after_failure: bool = False, results: Path = RESULTS
) -> int:
    plan = REHEARSAL if rehearse else OFFICIAL
    if out.exists():
        raise RefusedError(f"{out} đã có")
    if not rehearse:
        refuse_second_run(results, after_failure=after_failure)
    ident = commit()
    check_register()
    started = datetime.now(UTC)
    manifest = {
        "notice_vi": REHEARSAL_NOTICE if rehearse else NOTICE,
        "rehearsal": rehearse,
        "git_commit": ident,
        "started_at": started.isoformat(timespec="seconds"),
        "finished_at": None,
    }
    out.mkdir(parents=True)
    _write(out / MANIFEST, manifest)  # ghi trước: hỏng giữa chừng thì vẫn còn dấu là đã mở tập
    try:
        measure(plan, out, jobs=jobs)
    except Exception:
        kept = out.with_name(f"{out.name}.hong-{started:%H%M%S}")
        out.rename(kept)
        print(
            f"Bước hỏng; phần dở dang ở {kept}. Phải kê khai lần này trong PROTOCOL.md mục 7.1.",
            file=sys.stderr,
        )
        raise
    text = table(plan, out, notice=manifest["notice_vi"], ident=ident[:12])
    (out / "README.md").write_text(text, encoding="utf-8", newline="\n")
    manifest["finished_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    manifest["files"] = {
        p.relative_to(out).as_posix(): sha256(p)
        for p in sorted(out.rglob("*"))
        if p.is_file() and p.name != MANIFEST
    }
    _write(out / MANIFEST, manifest)
    print(text)
    if unsafe(plan, out):
        print("DỪNG CÔNG BỐ: có vi phạm bất biến hoặc ca thật bị hạ mức vì nghi giả.", file=sys.stderr)
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Đo một lần trên tập giữ riêng (F24, PROTOCOL.md mục 2.1)")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--out", type=Path, help="thư mục kết quả, chưa tồn tại")
    what.add_argument("--verify", type=Path, help="chạy lại và so với thư mục của lần đo này")
    ap.add_argument("--rehearse", action="store_true", help="chạy thử trên tập phát triển")
    ap.add_argument("--after-failure", action="store_true", help="đã kê khai lần hỏng trước; chạy lại")
    ap.add_argument("--jobs", type=int, default=3, help="số bước chạy cùng lúc")
    args = ap.parse_args(argv)
    try:
        if args.verify is not None:
            return verify(args.verify, jobs=args.jobs)
        return official(args.out, rehearse=args.rehearse, jobs=args.jobs, after_failure=args.after_failure)
    except RefusedError as exc:
        print(f"TỪ CHỐI: {exc}", file=sys.stderr)
        return 2
    except StepError as exc:
        print(f"HỎNG: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
