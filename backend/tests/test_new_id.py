"""Mã sinh ngẫu nhiên không được giống một số điện thoại.

Mười chữ số thập lục phân đôi khi toàn chữ số và bắt đầu bằng 0. Khi đó nhật ký che mã sự vụ thành "inc-[SĐT]", và các kiểm
thử dò số điện thoại trong báo cáo, tệp CAP, tổng kết điểm danh đỏ ngẫu nhiên (CI của #307, ngày 02/01/2027).
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

from cuunan.domain import models
from cuunan.ledger.redact import redact_free_text
from cuunan.nlp.normalize import PHONE


@pytest.mark.parametrize("digits", ["0337949182", "0900000123", "8490000012", "9999999999"])
def test_an_id_never_looks_like_a_phone_number(monkeypatch, digits):
    monkeypatch.setattr(models, "uuid4", lambda: SimpleNamespace(hex=digits + "0" * 22))
    made = models.new_id("inc")
    assert re.fullmatch(r"inc-[a-f][0-9a-f]{9}", made)
    assert not PHONE.search(made)
    reason = f"gộp vào {made}"
    assert redact_free_text(reason) == reason


def test_ids_keep_their_shape_and_stay_distinct():
    made = [models.new_id("inc") for _ in range(20_000)]
    assert len(set(made)) == len(made)
    assert all(re.fullmatch(r"inc-[0-9a-f]{10}", i) and not PHONE.search(i) for i in made)
