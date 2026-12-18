"""F32 T003: hợp đồng của đợt điểm danh (data-model.md mục 2) và vòng đời một chiều của đợt."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from cuunan.checkin.models import (
    AreaSpec,
    CheckInMessage,
    CheckInPreview,
    CheckInRound,
    can_move,
)
from cuunan.comms.templates import CHECKIN_TEMPLATES, FOOTER, render_checkin
from cuunan.domain.enums import Channel, Role

VN = timezone(timedelta(hours=7))
T0 = datetime(2025, 11, 19, 21, 0, tzinfo=VN)
SQUARE = [[109.22, 12.86], [109.30, 12.86], [109.30, 12.92], [109.22, 12.92], [109.22, 12.86]]


def _round(**kw) -> CheckInRound:
    base = {
        "round_id": "DDABCDEF",
        "commune_code": "22276",
        "area": AreaSpec(kind="thon", thon=["Thôn 1"]),
        "event_kind": "mua_lu",
        "template_id": "DIEM_DANH",
        "template_version": "2026.12.18.1",
        "deadline_minutes": 60,
        "created_by": "truc-xa-b",
        "state": "nhap",
        "created_at": T0,
        "simulated": True,
    }
    return CheckInRound(**{**base, **kw})


def test_checkin_contracts_validate():
    AreaSpec(kind="polygon", polygon=SQUARE)
    with pytest.raises(ValidationError, match="khép kín"):
        AreaSpec(kind="polygon", polygon=SQUARE[:-1])
    with pytest.raises(ValidationError, match="Việt Nam"):
        AreaSpec(kind="polygon", polygon=[[2.35, 48.85], [2.36, 48.85], [2.36, 48.86], [2.35, 48.85]])
    with pytest.raises(ValidationError, match="trùng"):
        AreaSpec(kind="thon", thon=["Thôn 1", "Thôn 1"])
    with pytest.raises(ValidationError):
        AreaSpec(kind="thon", thon=[])
    with pytest.raises(ValidationError):
        AreaSpec(kind="polygon", thon=["Thôn 1"])  # vùng đa giác thiếu đa giác

    _round()
    with pytest.raises(ValidationError, match="chỉ huy"):
        _round(state="da_duyet", approved_by="truc-xa-b", approved_role=Role.TRUC_XA, approved_at=T0)
    with pytest.raises(ValidationError, match="chỉ huy"):
        _round(state="da_duyet")
    _round(state="da_duyet", approved_by="chi-huy-a", approved_role=Role.CHI_HUY, approved_at=T0)
    with pytest.raises(ValidationError):  # đã đóng thì phải có lý do đóng
        _round(
            state="da_dong", approved_by="chi-huy-a", approved_role=Role.CHI_HUY, approved_at=T0, closed_at=T0
        )
    for bad in ("DD0BCDEF", "XXABCDEF", "DDABCDE"):
        with pytest.raises(ValidationError):
            _round(round_id=bad)
    with pytest.raises(ValidationError):
        _round(deadline_minutes=45)
    with pytest.raises(ValidationError):
        _round(event_kind="dong_dat")  # loại sự kiện ngoài danh sách đã duyệt

    CheckInPreview(
        in_area=3,
        recipients=["H1"],
        shared_contact=["H2"],
        no_contact=["H3"],
        open_incident=[],
        other_round=[],
        body_vi="x",
        sms="y",
        deadline_minutes=60,
    )
    with pytest.raises(ValidationError, match="rời nhau"):
        CheckInPreview(
            in_area=2,
            recipients=["H1"],
            shared_contact=["H1"],
            no_contact=[],
            open_incident=[],
            other_round=[],
            body_vi="x",
            sms="y",
            deadline_minutes=60,
        )
    with pytest.raises(ValidationError, match="tổng"):
        CheckInPreview(
            in_area=4,
            recipients=["H1"],
            shared_contact=[],
            no_contact=[],
            open_incident=[],
            other_round=[],
            body_vi="x",
            sms="y",
            deadline_minutes=60,
        )


def test_shipped_template_approved_by_vai_a():
    """AC-F32-10: câu chữ ``DIEM_DANH`` được Vai A duyệt nguyên văn ngày 19/12/2026 (research.md Q3); đổi câu chữ phải nâng
    phiên bản và để trống người duyệt cho tới khi duyệt lại."""
    tpl = CHECKIN_TEMPLATES["DIEM_DANH"]
    assert (tpl.approved_by, tpl.approved_at, tpl.version) == ("vai_a", "2026-12-19", "2026.12.18.1")


def test_sms_fits_with_longest_slots():
    """Bản SMS ASCII ≤ 160 ký tự, có "112" và dòng tin tự động, khi điền khe dài nhất (data-model.md mục 5)."""
    tpl = CHECKIN_TEMPLATES["DIEM_DANH"]
    msg = render_checkin(
        tpl,
        round_id="DDABCDEF",
        contact_ref="ref-0001",
        channel=Channel.SMS,
        commune_name="Phường Buôn Ma Thuột Mới Xa",  # 27 ký tự, dài hơn mọi tên xã của địa bàn
        event_kind="trieu_cuong",
        deadline_minutes=120,
    )
    assert msg.sms.isascii()
    assert len(msg.sms) <= 160
    assert "112" in msg.sms
    assert "Tin tu dong" in msg.sms
    assert FOOTER in msg.body_vi
    assert "Trả lời 1" in msg.body_vi
    assert msg.automated is True
    with pytest.raises(ValidationError):
        CheckInMessage(**{**msg.model_dump(), "sms": msg.sms.replace("Tin tu dong. ", "")})
    with pytest.raises(ValidationError):
        CheckInMessage(**{**msg.model_dump(), "sms": msg.sms + " Hòa"})  # có dấu
    with pytest.raises(ValidationError):
        CheckInMessage(**{**msg.model_dump(), "sms": msg.sms + "x" * 160})
    with pytest.raises(ValidationError):
        CheckInMessage(**{**msg.model_dump(), "body_vi": "Trả lời 1 nếu ổn."})  # thiếu dòng tin tự động


def test_round_lifecycle_one_way():
    """nhap → da_duyet → dang_cho → da_dong; nháp hoặc đã duyệt (chưa giao tin) sang đã hủy; không lùi."""
    allowed = {
        ("nhap", "da_duyet"),
        ("da_duyet", "dang_cho"),
        ("dang_cho", "da_dong"),
        ("nhap", "da_huy"),
        ("da_duyet", "da_huy"),
    }
    states = ("nhap", "da_duyet", "dang_cho", "da_dong", "da_huy")
    for a in states:
        for b in states:
            assert can_move(a, b) == ((a, b) in allowed), (a, b)
