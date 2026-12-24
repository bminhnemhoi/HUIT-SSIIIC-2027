"""F20 T044 (AC-F20-19, AC-F20-21): kho âm thanh tách khỏi nhật ký, khóa pii://audio, có hạn xóa."""

import hashlib
import re
from datetime import UTC, datetime, timedelta

import pytest

from cuunan.store.audio import AudioNotFoundError, AudioPurgedError, AudioVault

NOW = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
REF = re.compile(r"^pii://audio/[0-9a-f]{16}$")


def test_put_returns_pii_ref_and_get_roundtrips():
    vault = AudioVault()
    ref = vault.put(b"RIFF-synthetic", "audio/wav", NOW + timedelta(days=30))
    assert REF.match(ref)
    assert vault.get(ref) == b"RIFF-synthetic"
    assert vault.sha256(ref) == hashlib.sha256(b"RIFF-synthetic").hexdigest()


def test_same_bytes_get_same_ref_and_one_record():
    vault = AudioVault()
    a = vault.put(b"x" * 10, "audio/wav", NOW + timedelta(days=1))
    b = vault.put(b"x" * 10, "audio/wav", NOW + timedelta(days=1))
    assert a == b
    assert len(vault) == 1


def test_purge_removes_bytes_once_and_get_raises_purged():
    vault = AudioVault()
    ref = vault.put(b"abc", "audio/wav", NOW + timedelta(days=1))
    assert vault.purge(ref) is True
    assert vault.purge(ref) is False  # lần hai không còn gì để xóa
    with pytest.raises(AudioPurgedError):
        vault.get(ref)
    # bản ghi (mã băm, mime) còn để nhật ký đối chiếu, chỉ byte âm thanh mất
    assert vault.sha256(ref) == hashlib.sha256(b"abc").hexdigest()


def test_unknown_ref_raises_not_found():
    vault = AudioVault()
    with pytest.raises(AudioNotFoundError):
        vault.get("pii://audio/0123456789abcdef")
    assert vault.purge("pii://audio/0123456789abcdef") is False


def test_due_for_purge_lists_only_expired_unpurged():
    vault = AudioVault()
    old = vault.put(b"old", "audio/wav", NOW - timedelta(seconds=1))
    fresh = vault.put(b"fresh", "audio/wav", NOW + timedelta(days=1))
    gone = vault.put(b"gone", "audio/wav", NOW - timedelta(days=1))
    vault.purge(gone)
    assert vault.due_for_purge(NOW) == [old]
    assert fresh not in vault.due_for_purge(NOW)


def test_rejects_bad_input():
    vault = AudioVault()
    with pytest.raises(ValueError):
        vault.put(b"", "audio/wav", NOW)
    with pytest.raises(ValueError):
        vault.put(b"x", "text/html", NOW)
    with pytest.raises(ValueError):
        vault.put(b"x", "audio/wav", datetime(2026, 12, 11, 9, 0))  # thiếu múi giờ


def test_repr_never_shows_audio_bytes():
    vault = AudioVault()
    vault.put(b"SECRET-VOICE", "audio/wav", NOW + timedelta(days=1))
    assert "SECRET-VOICE" not in repr(vault)


def test_full_disk_keeps_audio_in_memory_and_writes_it_later(tmp_path, monkeypatch, caplog):
    """Đĩa đầy: âm thanh vẫn nghe được trong lần chạy này, và được ghi ra ở lần cất sau khi đĩa có chỗ."""
    vault, later = AudioVault(tmp_path), NOW + timedelta(days=30)
    with monkeypatch.context() as full:
        full.setattr("cuunan.store.audio.os.replace", _no_space)
        ref = vault.put(b"am thanh 1", "audio/wav", later)
    assert vault.get(ref) == b"am thanh 1"
    assert "OSError" in caplog.text
    with pytest.raises(AudioNotFoundError):
        AudioVault(tmp_path).get(ref)
    vault.put(b"am thanh 2", "audio/wav", later)
    assert AudioVault(tmp_path).get(ref) == b"am thanh 1"


def test_each_recording_is_written_once(tmp_path, monkeypatch):
    """Cất tin mới không ghi lại mọi tin cũ: một đợt lũ có hàng trăm tin thoại."""
    vault, written = AudioVault(tmp_path), []
    monkeypatch.setattr(vault, "_write", lambda ref, rec: written.append(ref))
    refs = [vault.put(data, "audio/wav", NOW + timedelta(days=30)) for data in (b"mot", b"hai", b"ba")]
    assert written == refs


def _no_space(*_: object) -> None:
    raise OSError(28, "No space left on device")


@pytest.mark.parametrize("wipe", [False, True])
def test_audio_files_without_a_record_do_not_stay_on_disk(tmp_path, wipe):
    """Tiến trình tắt giữa lúc cất: tệp chưa có tệp mô tả không thuộc tin nào, để lại thì không ai xóa theo hạn lưu."""
    ref = AudioVault(tmp_path).put(b"giu lai", "audio/wav", NOW + timedelta(days=30))
    for name in ("0123456789abcdef.audio", "0123456789abcdef.audio.part", "0123456789abcdef.json.part"):
        (tmp_path / name).write_bytes(b"am thanh do dang")
    vault = AudioVault(tmp_path, wipe=wipe)
    left = {p.name for p in tmp_path.iterdir()}
    kept = ref.removeprefix("pii://audio/")
    assert left == (set() if wipe else {f"{kept}.audio", f"{kept}.json"})
    assert len(vault) == (0 if wipe else 1)


def test_a_recording_sent_again_is_kept_until_its_later_date_also_after_a_restart(tmp_path):
    ref = AudioVault(tmp_path).put(b"gui hai lan", "audio/wav", NOW + timedelta(days=30))
    AudioVault(tmp_path).put(b"gui hai lan", "audio/wav", NOW + timedelta(days=45))
    AudioVault(tmp_path).put(
        b"gui hai lan", "audio/wav", NOW + timedelta(days=31)
    )  # hạn sớm hơn không kéo lại
    vault = AudioVault(tmp_path)
    assert vault.due_for_purge(NOW + timedelta(days=44)) == []
    assert vault.due_for_purge(NOW + timedelta(days=45)) == [ref]
