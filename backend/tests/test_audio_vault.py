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
