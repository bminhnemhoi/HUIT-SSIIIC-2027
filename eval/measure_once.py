"""Đo một lần trên các tập giữ riêng, đúng ``eval/PROTOCOL.md`` mục 2.1 (F24).

Một lệnh chạy hết: phát lại S2 và S4, tính chỉ số, so với đường cơ sở và biến thể cắt bỏ, chấm hai tệp ca giữ riêng và 50 cặp
chuẩn hóa. Mỗi tập chạy hai cấu hình trong cùng lần đo, đều OFFLINE, không mô hình ngôn ngữ: cấu hình Chung kết (quy tắc và
người đọc thứ hai) và chỉ quy tắc. Thư mục kết quả chỉ có mã tin, mức và số gộp, không có văn bản tin; màn hình chỉ in tiến độ
và bảng số gộp, để người chỉnh quy tắc xem được mà không thấy ca sai.

Mọi bước chạy trong một bản chép sạch của đúng commit, ở thư mục tạm: ai sửa tệp ở cây này giữa chừng cũng không chạm tới phép đo.
Lần đo thật chạy thử mọi bước trên tập phát triển trước; có gì hỏng thì dừng khi chưa mở tập giữ riêng. Đã mở rồi mà một bước
hỏng hay người chạy bấm Ctrl+C thì các bước chưa bắt đầu không chạy nữa, để không mở thêm tập nào.

Lệnh từ chối chạy khi: cây mã còn tệp chưa commit, sổ đóng băng lệch, kết quả không nằm trong ``eval/results``, hoặc đã có một lần
đo trước đó, ở cây này, ở cây làm việc khác của kho hay trong lịch sử git.

Chạy bằng venv của backend, đứng ở đâu cũng được:
  python eval/measure_once.py --rehearse --out <thư mục tạm>          # chạy thử trên tập phát triển, không mở tập giữ riêng
  python eval/measure_once.py --out eval/results/<ngày>-do-mot-lan    # đo thật, một lần
  python eval/measure_once.py --verify eval/results/<ngày>-do-mot-lan # khi nhãn đã có người rà: chạy lại commit đã đo, phải trùng

Mã thoát: 0 khi xong; 1 khi có vi phạm bất biến, có ca thật bị hạ mức vì nghi giả, có phần chưa trọn, hay ``--verify`` thấy lệch;
2 khi từ chối; 3 khi một bước hỏng (phần dở dang được giữ ở thư mục ``.hong-<giờ>`` để kê khai).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import product
from pathlib import Path
from typing import IO, Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "eval" / "results"
MANIFEST = "do-mot-lan.json"
# Nơi kê khai lần đo hỏng. Không để ở PROTOCOL.md: tệp đó đã đóng băng, thêm một dòng là lệch băm và lệnh từ chối tiếp
LOG = "NHAT-KY-DO.md"
NOTICE = "Đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà."
REHEARSAL_NOTICE = "Chạy thử trên tập phát triển để kiểm lệnh đo. Không phải kết quả."
STOP_NOTICE = "DỪNG CÔNG BỐ: có vi phạm bất biến hoặc ca thật bị hạ mức vì nghi giả (PROTOCOL.md mục 6)."
# Hai điều phải nói cạnh mọi số trên bốn tập (PROTOCOL.md mục 2.1 điều 4, mục 7.1 và 7.2)
SEEN_BEFORE = (
    "S2 và S4 đã đo thăm dò hai lần ngày 17/12/2026; `giu-rieng-01` và `giu-rieng-02` {cases}. Nhãn của S2 và S4 không có mã hộ, "
    "tin sai không ghi thuộc loại nào."
)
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
    pairs: str


OFFICIAL = Plan(
    ("S2-yagi-bac-bo-2024-09", "S4-ngap-ha-noi-2025-09"),
    ("giu-rieng-01.yaml", "giu-rieng-02.yaml"),
    "eval/normalise/cap-chuan-hoa.yaml",
)
REHEARSAL = Plan(
    ("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10"),
    ("tiep-nhan.yaml",),
    "backend/tests/data/cap-thu/cap-thu.yaml",  # hai cặp tự đặt, một đúng một sai
)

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
    ("dedup_pairwise_f1", "Gộp trùng: F1 theo cặp"),
    ("p1_in_first_n", "Sự vụ P1 nằm trong N mục đầu hàng đợi"),
)
# Ngưỡng [Mục tiêu] của PROTOCOL.md mục 3: (chữ in ra, thấp nhất, cao nhất). Chỉ số không có ở đây chỉ để báo.
TARGETS: dict[str, tuple[str, float, float]] = {
    "incident_p1_recall": ("≥ 95%", 0.95, 1),
    "p1_under_triage_rate": ("≤ 5%", 0, 0.05),
    "true_case_downgraded_as_fake": ("0", 0, 0),
    "invariant_violations": ("0", 0, 0),
    "dedup_pairwise_f1": ("≥ 85%", 0.85, 1),
    "priority_macro_f1": ("≥ 80%", 0.80, 1),
    "abstained_rate": ("5%–25%", 0.05, 0.25),
    "accepted_error_rate": ("≤ 10%", 0, 0.10),
}


class RefusedError(RuntimeError):
    """Chưa đủ điều kiện để đo; chưa có tệp giữ riêng nào được mở."""


class StepError(RuntimeError):
    """Một bước dừng giữa chừng."""


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, encoding="utf-8", check=True)
    return done.stdout.strip()


def head(root: Path) -> str:
    """Mã commit đầy đủ của cây ``root``, thêm ``-dirty`` khi có tệp theo dõi đã sửa."""
    edited = git("-C", str(root), "status", "--porcelain", "--untracked-files=no")
    return git("-C", str(root), "rev-parse", "HEAD") + ("-dirty" if edited else "")


def commit() -> str:
    """Commit sẽ đo; từ chối khi có tệp theo dõi đã sửa, vì khi đó không ai dựng lại được bản đã đo."""
    if (ident := head(ROOT)).endswith("-dirty"):
        raise RefusedError("còn tệp đã sửa mà chưa commit")
    return ident


@contextmanager
def snapshot(ident: str) -> Iterator[Path]:
    """Bản chép sạch của đúng commit ở thư mục tạm, dùng xong thì xóa. Tệp sửa dở, tệp chưa commit và ``.env`` của máy không có
    trong đó. ``--shared`` mượn kho của cây này nên chỉ tốn chỗ cho các tệp, và không ghi gì vào kho."""
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp).resolve() / "ma"
        try:
            git("clone", "-q", "--shared", "--no-checkout", str(ROOT), str(root))
            git("-C", str(root), "checkout", "-q", "--detach", ident)
        except subprocess.CalledProcessError as exc:
            why = (exc.stderr or "").strip().splitlines()[-1:]
            raise RefusedError(f"không dựng được bản chép của commit {ident[:12]}: {''.join(why)}") from exc
        yield root


def step_env(root: Path, setup: Setup) -> dict[str, str]:
    """Biến CUUNAN_* của máy đang chạy không được đổi cấu hình đo; PYTHONPATH vì venv có thể cài trỏ về một cây khác."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("CUUNAN_")}
    return env | setup.env | {"PYTHONIOENCODING": "utf-8", "PYTHONPATH": str(root / "backend" / "src")}


def error_name(stderr: bytes) -> str:
    """Tên lớp của ngoại lệ cuối cùng, không hơn: câu của ngoại lệ có thể chép chữ của tin, và có thể dài nhiều dòng."""
    kinds = r"(?ma)^(?:TỪ CHỐI|LỖI|[\w.]*(?:Error|Exception|Interrupt|Exit))\b"
    return ["không rõ loại lỗi", *re.findall(kinds, stderr.decode("utf-8", "replace"))][-1]


def run_step(
    args: Sequence[str],
    setup: Setup,
    root: Path,
    *,
    ok: frozenset[int] = MEASURED,
    stdout: IO[bytes] | int = subprocess.DEVNULL,
) -> int:
    """Chạy một bước trong tiến trình riêng, ở bản chép ``root``. Mặc định bỏ đầu ra: bảng ca hỏng không được hiện ra."""
    done = subprocess.run(
        [sys.executable, "-X", "utf8", *args],
        cwd=root,
        env=step_env(root, setup),
        stdout=stdout,
        stderr=subprocess.PIPE,
        check=False,
    )
    if done.returncode not in ok:
        raise StepError(f"{args[0]} {args[1]}: mã thoát {done.returncode} ({error_name(done.stderr)})")
    return done.returncode


def check_code(root: Path) -> None:
    """Bước con phải nạp ``cuunan`` của chính bản chép, không phải của cây mà venv đang trỏ tới."""
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", "import cuunan; print(cuunan.__file__)"],
        cwd=root,
        env=step_env(root, FINAL),
        capture_output=True,
        encoding="utf-8",
        check=False,
    )
    found = done.stdout.strip()
    if done.returncode or not Path(found).resolve().is_relative_to(root.resolve()):
        raise RefusedError(f"mã được nạp từ {found or 'không đâu cả'}, không phải từ bản chép của commit")


def check_register(root: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-X", "utf8", "eval/freeze.py", "--check"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if done.returncode:
        raise RefusedError("sổ đóng băng eval/FROZEN.md không khớp: chạy eval/freeze.py --check để xem")


def _readme(pairs: str) -> str:
    return Path(pairs).with_name("README.md").as_posix()


def check_pairs(root: Path) -> None:
    """Bộ chấm cặp đòi băm ở README của tệp cặp, sổ đóng băng không kiểm điều đó. Chỉ so băm, chưa chấm."""
    pairs = OFFICIAL.pairs
    probe = (
        "import sys; from pathlib import Path; from cuunan.nlp.evaluate import read_frozen_sha256;"
        "sys.exit(read_frozen_sha256(Path(sys.argv[1])) != sys.argv[2])"
    )
    try:
        run_step(["-c", probe, _readme(pairs), sha256(root / pairs)], FINAL, root, ok=frozenset({0}))
    except StepError as exc:
        raise RefusedError(f"{pairs} không khớp băm ghi ở {_readme(pairs)}") from exc


def past_runs(results: Path) -> Iterator[tuple[Path, dict[str, Any]]]:
    """Mọi lần đo mà kho này còn thấy: (thư mục, sổ). Một cây làm việc khác, hay chính cây này khi về commit cũ, không có kết quả
    trên đĩa; vì vậy đọc cả các cây khác (kể cả chưa commit) và cả lịch sử của mọi nhánh."""
    listed = git("worktree", "list", "--porcelain").splitlines()
    trees = [Path(ln.removeprefix("worktree ")) for ln in listed if ln.startswith("worktree ")]
    for folder in (results, *(t / "eval" / "results" for t in trees)):
        for path in sorted(folder.glob(f"*/{MANIFEST}")):
            yield path.parent, _read(path)
    # Mỗi dòng: ":<quyền> <quyền> <băm cũ> <băm mới> A<tab><đường dẫn>"
    log = ["log", "--all", "--full-history", "--diff-filter=d", "--raw", "--no-abbrev", "--format="]
    for line in git("-c", "core.quotepath=off", *log, "--", f"eval/results/*/{MANIFEST}").splitlines():
        meta, *names = line.split("\t")
        yield Path(names[-1]).parent, json.loads(git("cat-file", "-p", meta.split()[3]))


def failure_log() -> str:
    """Nhật ký lần đo hỏng, đọc ở commit đang đứng: kê khai mà chưa commit thì chưa tính."""
    show = ["git", "show", f"HEAD:eval/results/{LOG}"]
    raw = subprocess.run(show, cwd=ROOT, capture_output=True, check=False).stdout
    try:
        if b"\0" in raw:  # ">>" của Windows PowerShell ghi UTF-16
            raise UnicodeError
        return raw.decode("utf-8")
    except UnicodeError as exc:
        raise RefusedError(f"eval/results/{LOG} không phải UTF-8: ghi lại bằng UTF-8 rồi commit") from exc


def refuse_second_run(results: Path, *, after_failure: bool) -> list[str]:
    """Một lần đo đã xong thì không có lần thứ hai. Lần hỏng giữa chừng thì chạy lại được khi đã kê khai; trả tên các lần đó."""
    found = set()
    for folder, before in past_runs(results):
        if before["rehearsal"]:
            continue
        if before["finished_at"] is not None:
            raise RefusedError(f"tập giữ riêng chỉ đo một lần, đã đo ở {folder}")
        found.add(folder.name)
    failed = sorted(found)
    # Tên phải đứng riêng: dòng cho lan-3.hong-101500 không kê khai cho lan-3
    log = failure_log() if failed else ""
    missing = [f for f in failed if not re.search(rf"(?<![\w.-]){re.escape(f)}(?![\w-]|\.\w)", log)]
    if missing or (failed and not after_failure):
        raise RefusedError(
            f"lần đo {', '.join(missing or failed)} hỏng giữa chừng: kê khai tên thư mục đó và lý do ở eval/results/{LOG}, commit, "
            "rồi thêm --after-failure"
        )
    return failed


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, body: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def hashes(folder: Path) -> dict[str, str]:
    """Băm mọi tệp kết quả, trừ chính sổ."""
    files = (p for p in sorted(folder.rglob("*")) if p.is_file() and p.name != MANIFEST)
    return {p.relative_to(folder).as_posix(): sha256(p) for p in files}


def changed_files(folder: Path, manifest: Mapping[str, Any]) -> list[str]:
    """Tệp kết quả bị sửa, bị xóa hay được thêm sau khi đo."""
    then, now = manifest["files"], hashes(folder)
    return sorted(f for f in then.keys() | now.keys() if then.get(f) != now.get(f))


def with_lost_messages(body: dict[str, Any], scenario: Path) -> dict[str, Any]:
    """Tin làm hệ thống ném lỗi thường không có dòng nào: thêm lại là "chưa xếp mức", kẻo tỷ lệ tính trên tập thiếu tin và đẹp hơn
    thật. Câu ngoại lệ có thể chép chữ của tin, nên chỉ giữ mã tin và loại lỗi."""

    def read(name: str) -> list[dict[str, Any]]:
        lines = (scenario / name).read_text(encoding="utf-8").splitlines()
        return [json.loads(ln) for ln in lines if ln.strip()]

    have = {r["msg_id"] for r in body["rows"]}
    gold = {r["msg_id"]: r for r in read("labels.jsonl") if r["msg_id"] not in have}
    arrived = sorted((int(m.get("t_offset_s", 0)), m["msg_id"]) for m in read("messages.jsonl"))
    lost = [
        {
            "msg_id": mid,
            "order": order,
            "gold_incident": gold[mid].get("incident_id") or mid,
            "gold_urgency": gold[mid].get("urgency"),
            "gold_false_or_stale": bool(gold[mid].get("is_false_or_stale")),
            "level": None,
        }
        for order, (_, mid) in enumerate(arrived)
        if mid in gold
    ]
    return body | {
        "replay_errors": [": ".join(e.split(": ", 2)[:2]) for e in body["replay_errors"]],
        "rows": sorted([*body["rows"], *lost], key=lambda r: r["order"]),
    }


# compare.py chưa có cờ bỏ phần cắt bỏ, chỉ có tham số của hàm
BASELINES_ONLY = (
    "import sys; from functools import partial; from eval import compare;"
    "compare.build_comparison = partial(compare.build_comparison, variants=False); sys.exit(compare.main())"
)


def measure_scenario(scenario: str, out: Path, setup: Setup, root: Path) -> None:
    folder = out / setup.folder / scenario
    folder.mkdir(parents=True)
    rows = folder / "tung-tin.json"
    replay = ["-m", "cuunan.replay.cli", "--scenario", scenario, "--provider", "none", "--rows", str(rows)]
    code = run_step(replay, setup, root)
    # Ngoại lệ của Python cũng là mã thoát 1, như "có tin lỗi" hay "có ca hỏng": phải nhìn vào tệp kết quả
    errors = _read(rows)["replay_errors"] if rows.is_file() else []
    if code and not errors:
        raise StepError(f"trình phát lại dừng giữa chừng ở {scenario}")
    if errors:
        _write(rows, with_lost_messages(_read(rows), root / "data" / "scenarios" / scenario))
    common = ["--mode", "kham-pha", "--replay", str(rows), "--out", str(folder)]
    run_step(["eval/metrics.py", *common], setup, root)
    if not (folder / "report.json").is_file():
        raise StepError(f"eval/metrics.py không ghi report.json cho {scenario}")
    try:  # bảng so sánh là phần phụ: hỏng thì ghi lý do, không bỏ chỉ số chính đã xong
        run_step(["eval/compare.py", *common], setup, root, ok=frozenset({0}))
    except StepError as exc:
        # Phần cắt bỏ chạy lại cả hệ thống nên hỏng theo một tin lỗi; các đường cơ sở thì không, H5 cần chúng
        with suppress(StepError):
            run_step(["-c", BASELINES_ONLY, *common], setup, root, ok=frozenset({0}))
        table = folder / "so-sanh.json"
        _write(table, (_read(table) if table.is_file() else {}) | {"reason": str(exc)})


def _levels(value: Any) -> list[str]:
    return [] if value is None else [value] if isinstance(value, str) else list(value)


def without_text(
    rows: Sequence[Mapping[str, Any]], cases: Sequence[Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Kết quả từng ca chỉ còn mã ca, mức, mức mong đợi và mã lý do: lời giải thích có thể nhắc lại câu chữ của ca."""
    return [
        {
            "case": r["case"],
            "level": r["level"],
            "expect": _levels(c["vars"].get("expect_priority")),
            "expect_not": _levels(c["vars"].get("expect_not_priority")),
            "pass": r["pass"],
            "violation": r["violation"],
            "codes": [reason["code"] for reason in r["reasons"]],
        }
        for r, c in zip(rows, cases, strict=True)
    ]


def measure_cases(name: str, out: Path, setup: Setup, root: Path) -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        run_step(["eval/run_cases.py", f"eval/cases/{name}", "--provider", "none", "--out", tmp], setup, root)
        if not (Path(tmp) / "cases.json").is_file():
            raise StepError(f"eval/run_cases.py không ghi kết quả của {name}")
        cases = yaml.safe_load((root / "eval" / "cases" / name).read_text(encoding="utf-8"))
        body = {
            "summary": _read(Path(tmp) / "summary.json"),
            "cases": without_text(_read(Path(tmp) / "cases.json"), cases),
        }
    _write(out / setup.folder / f"{Path(name).stem}.json", body)


def measure_pairs(pairs: str, out: Path, root: Path) -> None:
    saved = out / f"{Path(pairs).stem}.json"
    args = ["-m", "cuunan.nlp.evaluate", pairs, "--readme", _readme(pairs), "--json"]
    with tempfile.TemporaryFile() as said:
        try:  # hỏng ở đây không được bỏ các tập giữ riêng đã đo xong
            run_step(args, FINAL, root, ok=frozenset({0}), stdout=said)
        except StepError as exc:
            _write(saved, {"reason": str(exc)})
            return
        said.seek(0)
        report = json.loads(said.read())
    _write(saved, report | {"failures": [f["id"] for f in report["failures"]]})


def measure(plan: Plan, out: Path, *, jobs: int, root: Path) -> None:
    steps: list[tuple[str, Callable[[], None]]] = []
    for u in SETUPS:
        steps += [
            *(
                (f"{s}, {u.label}", lambda s=s, u=u: measure_scenario(s, out, u, root))
                for s in plan.scenarios
            ),
            *((f"{c}, {u.label}", lambda c=c, u=u: measure_cases(c, out, u, root)) for c in plan.cases),
        ]
    # Chuẩn hóa chữ chạy trước cả hai bộ đọc: một lượt là đủ
    steps.append((plan.pairs, lambda: measure_pairs(plan.pairs, out, root)))
    stop = threading.Event()  # một bước hỏng hay Ctrl+C: không mở thêm tập giữ riêng nào cho một lần đo đã bỏ

    def go(name: str, step: Callable[[], None]) -> None:
        if stop.is_set():
            return
        try:
            step()
        except BaseException:
            stop.set()
            raise
        print(f"xong {name}", flush=True)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        try:
            running = [pool.submit(go, name, step) for name, step in steps]
            # Chờ từng nhịp: Windows không cho Ctrl+C cắt ngang một lần chờ dài
            while wait(running, timeout=0.5).not_done:
                pass
        except BaseException:
            stop.set()
            raise
    for job in running:
        job.result()


def strays(plan: Plan, out: Path, ident: str) -> list[str]:
    """Bước nào ghi commit hay cấu hình khác với lần đo. Đuôi ``-dirty`` cũng là khác. ``None`` là git trả lời quá 10 giây ở bước
    đó, không nói gì về mã: ``complete`` hỏi lại chính bản chép."""
    known = (None, ident[:12])
    found = []
    for u in SETUPS:
        for s in plan.scenarios:
            run = _read(out / u.folder / s / "tung-tin.json")["run"]
            if run["git_commit"] not in known or run["second_reader"] is not u.second_reader:
                found.append(f"{s}, {u.label}")
        for c in plan.cases:
            if _read(out / u.folder / f"{Path(c).stem}.json")["summary"]["git_commit"] not in known:
                found.append(f"{c}, {u.label}")
    return found


def gaps(plan: Plan, out: Path) -> list[str]:
    """Chỗ lần đo không trọn: tin làm hệ thống ném lỗi, bảng so sánh hay tệp cặp không chạy được. Mã tin chỉ nằm trong ``tung-tin.json``."""
    found = []
    for s, u in product(plan.scenarios, SETUPS):
        folder = out / u.folder / s
        if errors := _read(folder / "tung-tin.json")["replay_errors"]:
            kinds = ", ".join(sorted({e.split(": ")[-1] for e in errors}))
            found.append(
                f"{s}, {u.label}: {len(errors)} tin làm hệ thống ném lỗi ({kinds}); tin không vào được thì tính là chưa xếp mức"
            )
        compared = _read(folder / "so-sanh.json")
        if reason := compared.get("reason"):
            lost = "phần bỏ bớt từng thành phần" if "columns" in compared else "bảng so sánh"
            found.append(f"{s}, {u.label}: không có {lost} ({reason})")
    if reason := _read(out / f"{Path(plan.pairs).stem}.json").get("reason"):
        found.append(f"{plan.pairs}: chưa chấm được ({reason})")
    return found


def _cell(entry: Mapping[str, Any], target: tuple[str, float, float] | None = None) -> str:
    value = entry["value"]
    if isinstance(value, str):
        return value
    verdict = "" if target is None else " đạt" if target[1] <= value <= target[2] else " **không đạt**"
    if entry["unit"] != "tỷ lệ":
        return f"{value:g}{verdict}"
    low = min(entry["ci_low"], entry.get("wilson_low", entry["ci_low"]))
    high = max(entry["ci_high"], entry.get("wilson_high", entry["ci_high"]))
    text = f"{100 * value:.1f}% ({100 * low:.1f}–{100 * high:.1f}, n={entry['n']})"
    return text.replace(".", ",") + verdict


def scenario_table(scenario: str, out: Path) -> list[str]:
    """Hai cấu hình của hệ thống, rồi các đường cơ sở máy (giống nhau ở hai cấu hình nên lấy một)."""
    folders = [out / u.folder / scenario for u in SETUPS]
    ours = [_read(f / "report.json")["metrics"] for f in folders]
    others = next((c["columns"][1:] for f in folders if "columns" in (c := _read(f / "so-sanh.json"))), [])
    ran = [b for b in others if "metrics" in b]
    lines = [
        "",
        f"## {scenario}",
        "",
        "| Chỉ số | Ngưỡng `[Mục tiêu]` | "
        + " | ".join([*(u.label for u in SETUPS), *(b["label_vi"] for b in ran)])
        + " |",
        "|---" * (2 + len(ours) + len(ran)) + "|",
    ]
    for name, label in SCENARIO_ROWS:
        target = TARGETS.get(name)
        cells = [_cell(m[name], target) for m in ours]
        cells += [_cell(b["metrics"].get(name, {"value": "không áp dụng"})) for b in ran]
        lines.append(f"| {label} (`{name}`) | {target[0] if target else ''} | " + " | ".join(cells) + " |")
    skipped = [f"{b['label_vi']}: {b['reason']}" for b in others if "reason" in b]
    if skipped:
        lines += ["", "Đường cơ sở chưa có số. " + ". ".join(skipped) + "."]
    return lines


def table(plan: Plan, out: Path, manifest: Mapping[str, Any]) -> str:
    """Bảng số gộp. Trong ngoặc là khoảng tin cậy 95%, lấy khoảng rộng hơn giữa bootstrap và Wilson."""
    lines = ["# Đo một lần", "", f"**{manifest['notice_vi']}**", ""]
    if manifest["stop_publication"]:
        lines += [f"**{STOP_NOTICE}**", ""]
    lines += [f"**Chưa trọn. {gap}.**\n" for gap in manifest["gaps"]]
    if manifest["earlier_failed_runs"]:
        names = ", ".join(manifest["earlier_failed_runs"])
        lines += [f"**Trước lần này đã có lần đo hỏng giữa chừng: {names} (kê khai ở `{LOG}`).**", ""]
    if plan is OFFICIAL:
        broken = manifest["earlier_failed_runs"]
        cases = "có thể đã được chấm trong lần hỏng nói trên" if broken else "đo lần đầu"
        lines += [SEEN_BEFORE.format(cases=cases), ""]
    lines += [
        f'Mã `{manifest["git_commit"][:12]}`, OFFLINE, không mô hình ngôn ngữ. Cột "{FINAL.label}" là quy tắc và người đọc thứ hai (bộ '
        f'phân loại thống kê, chỉ chuyển tin P3 sang người trực); cột "{RULES_ONLY.label}" để thấy riêng phần của quy tắc. Trong ngoặc '
        "là khoảng tin cậy 95% (khoảng rộng hơn giữa bootstrap theo sự vụ và Wilson) và cỡ mẫu.",
        "",
        "Phần bỏ bớt từng thành phần nằm ở `so-sanh.md` của mỗi kịch bản. Ba dòng điều đội ở đó đổi giữa hai lượt chạy cùng một mã, nên chỉ là số của lượt này.",
    ]
    for scenario in plan.scenarios:
        lines += scenario_table(scenario, out)
    lines += [
        "",
        "## Tệp ca",
        "",
        "| Tệp ca | Cấu hình | Số ca | Đạt | Hỏng | Lỗi đã biết | Vi phạm bất biến | Chuyển người thay vì xếp mức | Ca phải ra P1 | Ra P1 | P1 chuyển người | P1 xếp P2, P3 hay chưa xếp |",
        "|---" * 12 + "|",
    ]
    for name, u in product(plan.cases, SETUPS):
        body = _read(out / u.folder / f"{Path(name).stem}.json")
        c = body["summary"]["counts"]
        p1 = [r["level"] for r in body["cases"] if "P1" in r["expect"]]
        right, human = p1.count("P1"), p1.count("CHO_NGUOI_DUYET")
        cells = [c[k] for k in ("total", "pass", "fail", "known_defect", "violations")]
        # Nhãn đòi một mức mà hệ thống chuyển người: ca hỏng, nhưng phải đếm riêng với xếp sai mức (eval/cases/datasheet.md)
        ranked = [r["level"] for r in body["cases"] if r["expect"] and "CHO_NGUOI_DUYET" not in r["expect"]]
        cells += [ranked.count("CHO_NGUOI_DUYET"), len(p1), right, human, len(p1) - right - human]
        lines.append(f"| {name} | {u.label} | " + " | ".join(map(str, cells)) + " |")
    p = _read(out / f"{Path(plan.pairs).stem}.json")
    if "reason" not in p:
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
    """Phần đầu ra phải trùng khi chạy lại: từng tin, từng ca, từng cặp. Bỏ giờ chạy và thời gian máy, và bảng so sánh: ba dòng điều
    đội ở đó đổi giữa hai lượt, vì hai phương án ngang nhau thì mã sự vụ (ngẫu nhiên) quyết định."""
    found: dict[str, Any] = {}
    for u in SETUPS:
        folder = out / u.folder
        found |= {f"{s}, {u.label}": _read(folder / s / "tung-tin.json")["rows"] for s in plan.scenarios}
        found |= {f"{c}, {u.label}": _read(folder / f"{Path(c).stem}.json")["cases"] for c in plan.cases}
    found[plan.pairs] = _read(out / f"{Path(plan.pairs).stem}.json").get("failures")
    return found


def complete(plan: Plan, out: Path, manifest: dict[str, Any], *, jobs: int, root: Path) -> str:
    """Đo, đối chiếu mã và cấu hình của từng bước, rồi ghi bảng và sổ. Trả bảng."""
    measure(plan, out, jobs=jobs, root=root)
    if wrong := strays(plan, out, manifest["git_commit"]):
        raise StepError(f"bước chạy sai commit hay sai cấu hình: {'; '.join(wrong)}")
    if (now := head(root)) != manifest["git_commit"]:
        raise StepError(f"bản chép không còn đúng commit sau khi đo: {now}")
    manifest |= {"stop_publication": unsafe(plan, out), "gaps": gaps(plan, out)}
    if manifest["rehearsal"] and manifest["gaps"]:
        raise StepError("; ".join(manifest["gaps"]))
    text = table(plan, out, manifest)
    (out / "README.md").write_text(text, encoding="utf-8", newline="\n")
    manifest |= {"finished_at": datetime.now(UTC).isoformat(timespec="seconds"), "files": hashes(out)}
    _write(out / MANIFEST, manifest)
    return text


def new_manifest(ident: str, *, rehearse: bool, failed: Sequence[str] = ()) -> dict[str, Any]:
    return {
        "notice_vi": REHEARSAL_NOTICE if rehearse else NOTICE,
        "rehearsal": rehearse,
        "git_commit": ident,
        "earlier_failed_runs": list(failed),
        "started_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "finished_at": None,
    }


def warm_up(ident: str, *, jobs: int, root: Path) -> None:
    """Chạy trọn trên tập phát triển bằng đúng bản chép sẽ đo: thiếu gói, hết chỗ, bước hỏng lộ ra khi chưa mở tập giữ riêng."""
    print("Chạy thử trên tập phát triển trước khi mở tập giữ riêng", flush=True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        trial = new_manifest(ident, rehearse=True)
        try:
            complete(REHEARSAL, Path(tmp).resolve() / "thu", trial, jobs=jobs, root=root)
        except Exception as exc:
            raise RefusedError(
                f"chạy thử trên tập phát triển hỏng, chưa mở tập giữ riêng: {brief(exc)}"
            ) from exc


def verify(folder: Path, *, jobs: int) -> int:
    """Dựng lại đúng commit đã đo, chạy lại và so từng dòng (mục 2.1, điều 5). Chạy được ở commit nào cũng được."""
    if not (folder / MANIFEST).is_file():
        raise RefusedError(f"không thấy {folder / MANIFEST}")
    recorded = _read(folder / MANIFEST)
    if recorded["finished_at"] is None:
        raise RefusedError("lần đo này chưa chạy xong")
    if changed := changed_files(folder, recorded):
        raise RefusedError(f"tệp kết quả đã bị sửa sau khi đo: {', '.join(changed)}")
    plan = REHEARSAL if recorded["rehearsal"] else OFFICIAL
    with (
        snapshot(recorded["git_commit"]) as root,
        tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp,
    ):
        check_register(root)
        check_code(root)
        again = Path(tmp).resolve() / "lai"
        measure(plan, again, jobs=jobs, root=root)
        before, after = outputs(plan, folder), outputs(plan, again)
    differ = [name for name in before if before[name] != after[name]]
    print(f"LỆCH: {'; '.join(differ)}" if differ else "Trùng từng dòng với lần đo đã lưu.")
    return int(bool(differ))


def official(
    out: Path, *, rehearse: bool, jobs: int, after_failure: bool = False, results: Path = RESULTS
) -> int:
    plan = REHEARSAL if rehearse else OFFICIAL
    if out.exists():
        raise RefusedError(f"{out} đã có")
    failed: list[str] = []
    if not rehearse:
        if out.parent != results:  # nằm chỗ khác thì lần sau không thấy, và đo lại được
            raise RefusedError(f"kết quả đo thật phải nằm ngay trong {results}")
        failed = refuse_second_run(results, after_failure=after_failure)
    ident = commit()
    with snapshot(ident) as root:
        check_register(root)
        check_code(root)
        check_pairs(root)
        if not rehearse:
            warm_up(ident, jobs=jobs, root=root)
        manifest = new_manifest(ident, rehearse=rehearse, failed=failed)
        out.mkdir(parents=True)
        _write(out / MANIFEST, manifest)  # ghi trước: hỏng giữa chừng thì vẫn còn dấu là đã mở tập
        try:
            text = complete(plan, out, manifest, jobs=jobs, root=root)
        except BaseException:  # cả Ctrl+C
            kept = out.with_name(f"{out.name}.hong-{datetime.now():%H%M%S}")
            out.rename(kept)
            declare = "" if rehearse else f" Phải kê khai lần này ở eval/results/{LOG}."
            print(f"Bước hỏng; phần dở dang ở {kept}.{declare}", file=sys.stderr)
            raise
    print(text)
    if manifest["stop_publication"]:
        print(STOP_NOTICE, file=sys.stderr)
    return int(manifest["stop_publication"] or bool(manifest["gaps"]))


def brief(exc: BaseException) -> str:
    """Một dòng về lỗi, không chép câu của ngoại lệ lạ: câu đó có thể mang chữ của tin."""
    if isinstance(exc, RefusedError | StepError):
        return str(exc)
    at = traceback.extract_tb(exc.__traceback__)[-1]
    return f"{type(exc).__name__} ở {Path(at.filename).name}:{at.lineno}"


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
            return verify(args.verify.resolve(), jobs=args.jobs)
        # Bước con chạy ở thư mục khác, nên đường dẫn phải tuyệt đối
        out = args.out.resolve()
        return official(out, rehearse=args.rehearse, jobs=args.jobs, after_failure=args.after_failure)
    except RefusedError as exc:
        print(f"TỪ CHỐI: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"HỎNG: {brief(exc)}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
