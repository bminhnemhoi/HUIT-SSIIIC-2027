from hashlib import sha256

import pytest
from pydantic import ValidationError

from cuunan.config import OperatingMode, Settings
from cuunan.nlp.normalize import PiiVault


def test_contact_ref_is_keyed():
    phone = "0900000123"
    first = PiiVault(contact_key=b"test-key").store(phone)
    assert first == PiiVault(contact_key=b"test-key").store("+84 900 000 123")
    assert first != PiiVault(contact_key=b"another-test-key").store(phone)
    digest = first.rsplit("/", 1)[-1]
    assert len(digest) == 32
    assert digest != sha256(phone.encode()).hexdigest()[:32]


def test_online_requires_contact_key(monkeypatch):
    monkeypatch.delenv("CUUNAN_CONTACT_KEY", raising=False)
    with pytest.raises(ValidationError, match="CUUNAN_CONTACT_KEY"):
        Settings(mode=OperatingMode.ONLINE, _env_file=None)


def test_offline_contact_key_is_reused(tmp_path, monkeypatch):
    monkeypatch.delenv("CUUNAN_CONTACT_KEY", raising=False)
    first = Settings(state_dir=tmp_path, _env_file=None).load_contact_key()
    second = Settings(state_dir=tmp_path, _env_file=None).load_contact_key()
    assert first == second
    assert len(first) == 32
