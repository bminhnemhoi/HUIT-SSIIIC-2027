"""F27 T031 (AC-F27-11): lệnh đặt lại chuyển nguyên vẹn mọi tệp phiên vào kho lưu trữ, giữ bộ đệm, phiên mới sạch.

Hợp đồng: ``specs/027-deploy-ci/contracts/cli-offline-bundle.md`` mục ``python -m cuunan.ops.reset``; bố cục kho lưu
trữ: ``data-model.md`` mục 3.
"""

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import Channel
from cuunan.extraction.asr import AsrCache, Recogniser
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.service import CommandCenter
from tests.asr_tools import FakeAsrEngine, said, send, tone
from tests.durable_tools import durable
from tests.test_center_flow import MSG_A

NOW = datetime(2026, 12, 12, 7, 30, tzinfo=UTC)
S1 = "S1-dong-dak-lak-2025-11"


@pytest.fixture
def persisted(settings):
    """Một phiên demo đã chạy: nhật ký bền có bản ghi, bộ đệm có dữ liệu, thêm một tệp phiên khác."""
    s = settings.model_copy(update={"persist_ledger": True})
    s.state_dir.mkdir(parents=True, exist_ok=True)
    center = CommandCenter(s, use_configured_client=False)
    center.ingest(MSG_A, Channel.ZALO)
    center.ledger.close()  # máy chủ đã dừng trước khi đặt lại: kho nhật ký SQLite đã đóng
    (s.state_dir / "cache").mkdir(exist_ok=True)
    (s.state_dir / "cache" / "llm_cache.json").write_text('{"k": "v"}', encoding="utf-8")
    (s.state_dir / "ledger-archive").mkdir(exist_ok=True)
    (s.state_dir / "ledger-archive" / "ledger-cu.jsonl").write_text("{}\n", encoding="utf-8")
    return s, len(center.ledger)


def _tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _info(archive: Path) -> dict[str, str]:
    lines = (archive / "LUU-TRU.txt").read_text(encoding="utf-8").splitlines()
    return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))


def test_reset_requires_confirmation(persisted, capsys):
    from cuunan.ops.reset import main

    s, _ = persisted
    before = _tree(s.state_dir)
    assert main(["--state-dir", str(s.state_dir)]) == 2
    assert _tree(s.state_dir) == before
    out = capsys.readouterr().out
    assert "Sẽ lưu trữ" in out
    assert "ledger.sqlite3" in out


def test_reset_archives_session_and_keeps_cache(persisted, capsys):
    from cuunan.ops.reset import main

    s, entries = persisted
    before = _tree(s.state_dir)
    assert main(["--state-dir", str(s.state_dir), "--yes"]) == 0
    assert sorted(p.name for p in s.state_dir.iterdir()) == ["archive", "cache"]
    session = {k for k in before if not k.startswith("cache/")}
    assert (s.state_dir / "cache" / "llm_cache.json").read_bytes() == before["cache/llm_cache.json"]
    [archive] = list((s.state_dir / "archive").iterdir())
    assert str(archive) in capsys.readouterr().out
    # tệp phiên được CHUYỂN nguyên vẹn
    for rel in session:  # kho nhật ký SQLite (và -wal, -shm nếu còn) chuyển từng byte như cũ
        assert (archive / rel).read_bytes() == before[rel], rel
    sums = (archive / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    listed = {line.split("  ", 1)[1]: line.split("  ", 1)[0] for line in sums}
    assert set(listed) == session
    assert "ledger.sqlite3" in listed
    for rel, digest in listed.items():
        assert hashlib.sha256((archive / rel).read_bytes()).hexdigest() == digest
    info = _info(archive)
    assert info["so_ban_ghi_nhat_ky"] == str(entries)
    assert info["kiem_chuoi"] == "hop_le"
    assert info["thoi_diem"]


def test_reset_deletes_the_phone_vault_and_archives_the_rest(settings, capsys):
    """F03 T017, bất biến 6: số điện thoại thật không vào kho lưu trữ; phiên sau mở ra rỗng, không báo lệch nhật ký."""
    from cuunan.ops.reset import main

    s = durable(settings)
    center = CommandCenter(s, use_configured_client=False)
    center.ingest(MSG_A, Channel.ZALO)  # có số 0900000123
    audio = tone(1)
    center.asr = Recogniser(
        FakeAsrEngine({audio: said("gọi 0900000123")}), AsrCache(s.state_dir / "asr_cache.json")
    )
    send(center, audio)
    center.close()
    (s.state_dir / "asr_cache.part").write_text("gọi 0900000123", encoding="utf-8")  # ghi dở lúc đĩa đầy
    assert b"0900000123" in (s.state_dir / "vault.sqlite").read_bytes()
    assert "0900000123" in (s.state_dir / "asr_cache.json").read_text(encoding="utf-8")
    assert main(["--state-dir", str(s.state_dir)]) == 2
    listed = (
        "Sẽ xóa hẳn, không lưu trữ (dữ liệu cá nhân): asr_cache.json, asr_cache.part, audio, vault.sqlite"
    )
    assert listed in capsys.readouterr().out

    assert main(["--state-dir", str(s.state_dir), "--yes"]) == 0
    [archive] = list((s.state_dir / "archive").iterdir())
    kept = {p.name for p in archive.iterdir()}
    assert {"store.sqlite", "ledger.sqlite3", "checkpoints.sqlite"} <= kept
    left = [p.read_bytes() for p in s.state_dir.rglob("*") if p.is_file()]
    assert all(b"0900000123" not in data for data in left)
    assert audio not in left, "tin thoại nhận ra được người nói, không vào kho lưu trữ (F20)"
    assert not list(s.state_dir.rglob("vault.sqlite*"))

    center = CommandCenter(s, use_configured_client=False)
    assert not center.store.messages
    center.close()


def test_reset_with_only_cache_has_nothing_to_archive(settings, capsys):
    from cuunan.ops.reset import main

    (settings.state_dir / "cache").mkdir(parents=True)
    assert main(["--state-dir", str(settings.state_dir), "--yes"]) == 0
    assert "Không có gì để lưu trữ" in capsys.readouterr().out
    assert sorted(p.name for p in settings.state_dir.iterdir()) == ["cache"]


def test_reset_records_broken_chain(persisted):
    """Kho bị sửa tay (gỡ trigger rồi sửa một bản ghi): kiểm chuỗi báo đứt, kho được lưu nguyên, không sửa."""
    import sqlite3
    from contextlib import closing

    from cuunan.ops.reset import archive_session

    s, _ = persisted
    path = s.state_dir / "ledger.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP TRIGGER decision_log_no_update")
        row = db.execute("SELECT entry_json FROM decision_log WHERE seq = 1").fetchone()
        entry = json.loads(row[0])
        entry["actor_id"] = "nguoi-sua-tay"  # sửa một bản ghi: băm không còn khớp
        db.execute(
            "UPDATE decision_log SET entry_json = ? WHERE seq = 1", (json.dumps(entry, ensure_ascii=False),)
        )
    tampered = path.read_bytes()
    archive = archive_session(s.state_dir, now=NOW)
    assert _info(archive)["kiem_chuoi"] == "dut_tai_dong_2"
    assert (archive / "ledger.sqlite3").read_bytes() == tampered  # lưu nguyên, không sửa

    legacy = s.state_dir / "ledger.jsonl"  # nhật ký tệp GĐ0: dòng không đọc được
    legacy.write_text("khong phai json\n", encoding="utf-8")
    archive2 = archive_session(s.state_dir, now=NOW)
    assert archive2 != archive
    assert _info(archive2)["kiem_chuoi"] == "dong_hong_1"


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_replay_after_reset_starts_clean(persisted):
    from cuunan.ops.reset import archive_session

    s, _ = persisted
    archive_session(s.state_dir, now=NOW)
    # Máy chủ khởi động lại trên CÙNG thư mục trạng thái, với dữ liệu thật của kịch bản S1, chỉ bộ quy tắc
    real = get_settings().model_copy(
        update={
            "state_dir": s.state_dir,
            "persist_ledger": True,
            "llm_provider": "none",
            "llm_cache_path": s.llm_cache_path,
        }
    )
    center = CommandCenter(real, use_configured_client=False)
    assert [e.action for e in center.ledger] == [
        "MODE:KHOI_DONG"
    ]  # chỉ dòng chế độ của lần khởi động này (F19)
    assert center.ledger.verify()
    status = ReplayRunner(center).run_sync(load_scenario(real.data_dir, S1), limit=10)
    assert status.sent == 10
    assert not status.errors
    assert center.ledger.verify()


RESET_SH = Path(__file__).resolve().parents[2] / "infra" / "offline" / "reset.sh"


def test_module_entry_point_needs_confirmation(tmp_path):
    """``python -m cuunan.ops.reset`` là lệnh mà reset.sh gọi trong vùng chứa api."""
    import subprocess
    import sys

    (tmp_path / "ledger.jsonl").write_text("", encoding="utf-8")
    r = subprocess.run(
        [sys.executable, "-m", "cuunan.ops.reset", "--state-dir", str(tmp_path)],
        capture_output=True,
        check=False,
        env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert r.returncode == 2
    assert (tmp_path / "ledger.jsonl").exists()


def test_reset_script_never_deletes():
    """reset.sh chỉ dừng, chạy mô-đun và khởi động lại api: không xóa vùng lưu, không dọn ảnh; giữ LF để bash chạy được."""
    raw = RESET_SH.read_bytes()
    assert b"\r" not in raw
    text = raw.decode("utf-8")
    for banned in ("down -v", "volume rm", "prune", "rm -rf"):
        assert banned not in text, banned
    assert "python -m cuunan.ops.reset --state-dir /state --yes" in text
    assert "--no-build --pull never" in text
    assert "DAT-LAI" in text
