#!/usr/bin/env python3
"""Đo một mạch các việc chỉ còn chờ "rút mạng trên laptop demo", rồi ghi biên bản Markdown để dán vào các quickstart.

Người chỉ phải tắt Wi-Fi, rút cáp, bấm một lệnh và chờ khoảng nửa giờ. Lệnh chạy các mục máy kiểm được của F02 T048, T050; F03 T025,
T028; F04 T051; F07 T049. Phần phải nhìn bằng mắt (bản đồ, thẻ Network, đường demo) vẫn ở runbook chung kết mục 3.

    cd backend
    uv run --no-sync python -X utf8 ../tools/do_rut_mang.py          # khoảng 30 phút
    uv run --no-sync python -X utf8 ../tools/do_rut_mang.py --thu    # thử lệnh: một lượt 60x với 2 tin, không phải số đo

Mỗi lượt F04 bật một máy chủ mới với cấu hình Chung kết (``infra/offline/demo.env``), thư mục trạng thái tạm, ở một cổng trống, nên
không đụng dữ liệu hay máy chủ đang chạy. Máy còn đường ra mạng thì lệnh vẫn chạy nhưng biên bản ghi rõ là không dùng được.

Mã thoát: 0 khi mọi mục đạt và mạng đã rút; 1 khi có mục không đạt; 3 khi mọi mục đạt nhưng mạng chưa rút.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from chung_ket import check_commit, final_env
from demo_diem_danh import COMMANDER, OFFICER, SCENARIO, Desk, RefusedError, http_sender

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
MODEL = "qwen3:1.7b"  # mô hình đã làm nóng data/cache/llm_cache.json (specs/007 research R-04)
SHOW_SPEED = 2000  # tốc độ trình diễn đã chốt (runbook chung kết mục 5)
# (việc, mục của quickstart, tệp kiểm thử)
SUITES = (
    (
        "F02 T048",
        "mục 1 và 5",
        "test_ledger test_state_machine test_center_flow test_ledger_store test_ledger_decisions test_ledger_redaction test_ledger_clock",
    ),
    (
        "F03 T028",
        "bước 1",
        "test_supervisor_flow test_supervisor_graph test_supervisor_invalid_output test_dispatch_resume test_periodic_checks",
    ),
    ("F04 T051", "mục 2", "test_replay test_replay_runner test_scenario_files"),
    (
        "F07 T049",
        "bước 1",
        "test_extraction_service test_llm_cache test_llm_cache_s1 test_llm_providers test_api test_models policy",
    ),
)


@dataclass(frozen=True, slots=True)
class Row:
    task: str
    step: str
    said: str
    ok: bool


def network_is_down() -> bool:
    """Hỏi bảng định tuyến của máy, không gửi gói nào: nối một ổ cắm UDP chỉ là chọn đường đi."""
    for family, address in ((socket.AF_INET, "1.1.1.1"), (socket.AF_INET6, "2606:4700:4700::1111")):
        try:
            with socket.socket(family, socket.SOCK_DGRAM) as s:
                s.connect((address, 53))
        except OSError:
            continue
        return False
    return True


def machine() -> str:
    """Tên bộ xử lý và hệ điều hành; không ghi tên máy hay tên người dùng."""
    cpu = platform.processor()
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as key:
            cpu = str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
    return f"{cpu}, {platform.system()} {platform.release()}"


def python(*args: str, state: Path, **env: str) -> subprocess.CompletedProcess[str]:
    clean = {k: v for k, v in os.environ.items() if not k.startswith("CUUNAN_")}
    full = clean | {"PYTHONIOENCODING": "utf-8", "CUUNAN_STATE_DIR": str(state)} | env
    return subprocess.run(
        [sys.executable, *args],
        cwd=BACKEND,
        env=full,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )


def suite(task: str, step: str, files: str, tmp: Path, *flags: str, **env: str) -> Row:
    paths = [f"tests/{f}" if f == "policy" else f"tests/{f}.py" for f in files.split()]
    base = ["-m", "pytest", "-p", "no:cacheprovider", f"--basetemp={tmp / 'pytest'}"]
    r = python(*base, *paths, *flags, state=tmp / "state", **env)
    lines = [ln.strip() for ln in r.stdout.splitlines()]
    # Dòng số đo do chính ca kiểm in ra, dạng "[F03-T024] …", rồi câu tổng kết của pytest
    measured = [ln for ln in lines if re.match(r"\[F\d\d", ln)]
    total = next(
        (ln.strip("= ") for ln in reversed(lines) if re.search(r"\d+ (passed|failed|error)", ln)), ""
    )
    return Row(task, step, "; ".join([*measured, total or f"mã thoát {r.returncode}"]), r.returncode == 0)


def replay_cli(tmp: Path, *flags: str, **env: str) -> dict[str, Any]:
    r = python("-m", "cuunan.replay.cli", "--scenario", SCENARIO, "--json", *flags, state=tmp, **env)
    if r.returncode != 0:
        raise RefusedError(f"cuunan-replay dừng với mã {r.returncode}: {r.stderr.strip()[-300:]}")
    return json.loads(r.stdout)


def replay_rows(tmp: Path) -> list[Row]:
    rules = replay_cli(tmp / "quy-tac", "--provider", "none")
    ok = rules["ledger_valid"] is True and not rules["ledger_violations"] and not rules["replay_errors"]
    said = f"{rules['ledger_entries']} bản ghi, hợp lệ: {rules['ledger_valid']}, vi phạm: {rules['ledger_violations']}"
    out = [Row("F02 T048", "mục 2", said, ok)]
    warm = replay_cli(tmp / "mo-hinh", "--provider", "ollama", CUUNAN_OLLAMA_MODEL=MODEL)
    sources = {k: v for k, v in warm["extraction_sources"].items() if v}
    ok = sources == {"cached": warm["messages"]} and warm["p1_recall"] >= rules["p1_recall"]
    said = f"nguồn đọc {sources}, recall P1 {warm['p1_recall']} (chỉ quy tắc {rules['p1_recall']}), {MODEL}"
    return [*out, Row("F07 T049", "bước 4, phát lại", said, ok)]


def tamper_store(tmp: Path) -> Row:
    """Mục 3 của quickstart F02: kho chặn sửa; gỡ trigger rồi sửa thì lần nạp sau chỉ đúng số thứ tự."""
    from cuunan.ledger import DecisionLedger, LedgerIntegrityError

    replay_cli(tmp, "--provider", "none", CUUNAN_PERSIST_LEDGER="true")
    path = tmp / "ledger.sqlite3"
    db = sqlite3.connect(path)
    entry = json.loads(db.execute("SELECT entry_json FROM decision_log WHERE seq = 50").fetchone()[0])
    forged = json.dumps(entry | {"actor_id": "sua-trai-phep"}, ensure_ascii=False)
    update = ("UPDATE decision_log SET entry_json = ? WHERE seq = 50", (forged,))
    blocked = 0
    for sql in (update, ("DELETE FROM decision_log WHERE seq = 50", ())):
        try:
            db.execute(*sql)
        except sqlite3.DatabaseError:
            blocked += 1
    db.execute("DROP TRIGGER IF EXISTS decision_log_no_update")
    db.execute(*update)
    db.commit()
    db.close()
    try:
        DecisionLedger(path).close()
        seq = None
    except LedgerIntegrityError as exc:
        seq = exc.seq
    said = (
        f"kho chặn {blocked}/2 lệnh sửa, xóa; gỡ trigger rồi sửa bản ghi 50 thì lần nạp sau báo đứt ở {seq}"
    )
    return Row("F02 T048", "mục 3", said, blocked == 2 and seq == 50)


@contextmanager
def server(state: Path, **env: str) -> Iterator[Desk]:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    clean = {k: v for k, v in os.environ.items() if not k.startswith("CUUNAN_")}
    full = clean | final_env() | {"CUUNAN_STATE_DIR": str(state), "CUUNAN_API_PORT": str(port)} | env
    run = [sys.executable, "-X", "utf8", "-c", "from cuunan.api.main import run; run()"]
    state.mkdir(parents=True)
    with (state / "may-chu.log").open("wb") as log:
        proc = subprocess.Popen(run, cwd=BACKEND, env=full, stdout=log, stderr=log)
        desk = Desk(http_sender(f"http://127.0.0.1:{port}"))
        try:
            until = time.monotonic() + 180
            while True:
                try:
                    desk.call("GET", "/health", OFFICER)
                    break
                except RefusedError:
                    if proc.poll() is not None or time.monotonic() > until:
                        raise RefusedError(f"Máy chủ không lên, xem {log.name}") from None
                    time.sleep(1)
            yield desk
        finally:
            proc.terminate()
            proc.wait(30)


def replay_round(
    desk: Desk, name: str, speed: float, limit: int | None, *, sleep: Callable[[float], None] = time.sleep
) -> Row:
    """Một lượt phát của F04 T051 trên máy chủ vừa bật."""
    mode = desk.call("GET", "/health", OFFICER)["mode"]
    body = {"scenario": SCENARIO, "speed": speed, "limit": limit}
    st = desk.call("POST", "/api/replay/start", COMMANDER, body)
    while st["running"]:
        sleep(1)
        st = desk.call("GET", "/api/replay", COMMANDER)
    said = f"{mode}, {st['sent']}/{st['total']} tin, {len(st['errors'])} lỗi, độ trễ lớn nhất {st['max_lag_s']:.3f} giây"
    whole = st["sent"] == st["total"] > 0
    return Row("F04 T051", f"{name}, {speed:g}x", said, mode == "OFFLINE" and whole and not st["errors"])


def verify_file(path: Path, *flags: str) -> tuple[int, str]:
    r = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(ROOT / "tools" / "verify_ledger.py"), str(path), *flags],
        capture_output=True,
        encoding="utf-8",
    )
    return r.returncode, (r.stdout + r.stderr).strip()


def ledger_rows(desk: Desk, tmp: Path) -> list[Row]:
    """Mục 4, 7, 8 của quickstart F02 trên máy chủ vừa phát xong S1: duyệt lệnh, xuất, kiểm độc lập, neo, mở chuỗi mới."""
    plan = desk.call("POST", "/api/dispatch/propose", COMMANDER)
    orders = [a["incident_id"] for a in plan["assignments"]]
    desk.call("POST", f"/api/dispatch/{plan['plan_id']}/decision", COMMANDER, {"approve": orders})
    chain = desk.call("GET", "/api/ledger/verify", COMMANDER)
    last = len(desk.call("GET", "/api/ledger?limit=5", COMMANDER))
    said = f"duyệt {len(orders)} lệnh; chuỗi hợp lệ: {chain['valid']}, {chain['entries']} bản ghi; đọc được {last} bản ghi cuối"
    out = [Row("F02 T048", "mục 4", said, chain["valid"] is True and last == 5 and bool(orders))]

    export = "/api/ledger/export?audience=ben_ngoai"
    officer, _ = desk.raw("GET", export, OFFICER)
    commander, text = desk.raw("GET", export, COMMANDER)
    path = tmp / "nhat-ky.jsonl"
    path.write_text(str(text), encoding="utf-8", newline="")
    code, verdict = verify_file(path)
    out.append(
        Row(
            "F02 T050",
            "mục 8, xuất và kiểm độc lập",
            f"chỉ huy {commander}, cán bộ trực {officer}; {verdict}",
            (commander, officer, code) == (200, 403, 0),
        )
    )
    lines = path.read_text(encoding="utf-8").splitlines()
    anchor = json.loads(lines[-1])
    seq, digest = anchor["seq"], anchor["hash"]
    wrong = ("0" if digest[0] != "0" else "1") + digest[1:]
    good, bad = (
        verify_file(path, "--anchor", f"{seq}:{digest}")[0],
        verify_file(path, "--anchor", f"{seq}:{wrong}")[0],
    )
    api = [
        desk.call("GET", f"/api/ledger/anchor?seq={seq}&hash={h}", COMMANDER)["status"]
        for h in (digest, wrong)
    ]
    said = f"neo đúng: mã {good}, API {api[0]}; neo sai: mã {bad}, API {api[1]}"
    out.append(Row("F02 T050", "mục 8, neo", said, (good, bad, api) == (0, 1, ["ok", "mismatch"])))

    broken = json.loads(lines[120])  # dòng đầu là tóm tắt nên dòng này mang seq 120 khi chuỗi bắt đầu từ 1
    lines[120] = json.dumps(broken | {"actor_id": f"{broken['actor_id']}x"}, ensure_ascii=False)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="")
    code, verdict = verify_file(path)
    found = code == 1 and f"seq {broken['seq']} " in verdict
    out.append(Row("F02 T050", "mục 8, sửa một dòng", f"mã thoát {code}, {verdict}", found))

    denied, _ = desk.raw("POST", "/api/demo/reset", OFFICER)
    allowed, _ = desk.raw("POST", "/api/demo/reset", COMMANDER)
    chain = desk.call("GET", "/api/ledger/verify", COMMANDER)
    said = f"cán bộ trực {denied}, chỉ huy {allowed}; chuỗi mới {chain['entries']} bản ghi, hợp lệ: {chain['valid']}"
    fresh = chain["valid"] is True and chain["entries"] < 5
    return [*out, Row("F02 T048", "mục 7", said, (denied, allowed) == (403, 200) and fresh)]


def model_health(desk: Desk) -> Row:
    h = desk.call("GET", "/health", OFFICER)
    said = f"{h['mode']}, {h['llm_provider']}, {h['llm_model']}, {h['llm_cache_entries']} mục trong bộ đệm"
    ok = (h["mode"], h["llm_model"], h["llm_cache_entries"]) == ("OFFLINE", MODEL, 77)
    return Row("F07 T049", "bước 4, tình trạng hệ thống", said, ok)


def record(rows: list[Row], *, down: bool, trial: bool, at: datetime, where: str, commit: str) -> str:
    lines = [f"# Biên bản đo khi rút mạng, {at:%d/%m/%Y %H:%M}", ""]
    if trial:
        lines += ["**Chạy thử lệnh (`--thu`): không phải số đo.**", ""]
    if not down:
        lines += ["**MẠNG CHƯA RÚT: máy còn đường ra ngoài, không dùng biên bản này để đánh dấu việc.**", ""]
    lines += [f"- Máy: {where}", f"- {commit}", f"- Mạng: {'đã rút' if down else 'chưa rút'}", ""]
    lines += ["| Việc | Mục | Kết quả | Đạt |", "|---|---|---|---|"]
    lines += [
        f"| {r.task} | {r.step} | {r.said.replace('|', '/')} | {'đạt' if r.ok else '**KHÔNG**'} |"
        for r in rows
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--thu", action="store_true", help="thử lệnh cho nhanh, không phải số đo")
    ap.add_argument("--ra", type=Path, default=None, help="tệp biên bản (mặc định trong backend/.state/)")
    args = ap.parse_args(argv)

    down, at = network_is_down(), datetime.now()
    print(
        "Mạng đã rút." if down else "MẠNG CHƯA RÚT: tắt Wi-Fi, rút cáp rồi chạy lại để có số dùng được.",
        flush=True,
    )
    rows: list[Row] = []

    def add(*new: Row) -> None:
        rows.extend(new)
        for r in new:
            print(f"  {'[đạt]' if r.ok else '[KHÔNG]'} {r.task} {r.step}: {r.said}", flush=True)

    rounds, limit = (1, 2) if args.thu else (3, 10)
    with tempfile.TemporaryDirectory(prefix="rut-mang-", ignore_cleanup_errors=True) as folder:
        tmp = Path(folder)
        for task, step, files in SUITES:
            add(suite(task, step, files, tmp))
        add(suite("F02 T048", "mục 6", "test_ledger_perf", tmp, "-m", "perf", "-s"))
        add(suite("F03 T025, T028", "bước 2", "test_s1_timing", tmp, "-s", CUUNAN_TIMING="1"))
        add(*replay_rows(tmp))
        add(tamper_store(tmp / "sua-kho"))
        for i in range(1, rounds + 1):
            with server(tmp / f"luot-{i}") as desk:
                add(replay_round(desk, f"lượt {i}", 60, limit))
        with server(tmp / "trinh-dien") as desk:
            add(replay_round(desk, f"lượt {rounds + 1}", SHOW_SPEED, None))
            add(*ledger_rows(desk, tmp))
        with server(tmp / "mo-hinh-api", CUUNAN_LLM_PROVIDER="ollama", CUUNAN_OLLAMA_MODEL=MODEL) as desk:
            add(model_health(desk))

    down = down and network_is_down()  # cắm lại mạng giữa chừng thì cả biên bản không dùng được
    text = record(rows, down=down, trial=args.thu, at=at, where=machine(), commit=check_commit()[1])
    target = args.ra or BACKEND / ".state" / f"bien-ban-rut-mang-{at:%Y%m%d-%H%M}.md"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")
    print(f"Biên bản: {target}")
    if not all(r.ok for r in rows):
        return 1
    return 0 if down else 3


if __name__ == "__main__":
    raise SystemExit(main())
