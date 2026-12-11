"""Niêm phong trường nhạy cảm của sổ ghi kênh (F05; rà soát vòng 8, phát hiện 1)."""

from __future__ import annotations

import pytest

from cuunan.intake.channels.seal import SealError, seal, unseal

KEY = b"k" * 32


def test_round_trip_and_no_plaintext():
    value = {"text": "nuoc ngap nha ba Lan", "contact": "0900000123", "location": {"lat": 16.4637}}
    token = seal(KEY, value)
    assert unseal(KEY, token) == value
    for secret in ("ba Lan", "0900000123", "16.4637"):
        assert secret not in token
    assert seal(KEY, value) != token  # nonce mới mỗi lần


def test_tampered_or_wrong_key_is_rejected():
    token = seal(KEY, {"text": "x"})
    flipped = token[:-2] + ("A" if token[-2] != "A" else "B") + token[-1]
    with pytest.raises(SealError):
        unseal(KEY, flipped)
    with pytest.raises(SealError):
        unseal(b"z" * 32, token)
    with pytest.raises(SealError):
        unseal(KEY, "khong-phai-ban-niem-phong")
