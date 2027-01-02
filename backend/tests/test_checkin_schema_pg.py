"""F32 T051: năm bảng điểm danh và bảng ``reply_prompt`` (F16, hai cột của F32) trên CSDL thí điểm Postgres.

Hàng thử lập từ chính mô hình của F32 và ``ReplyPrompt`` của F16, ghi bằng tài khoản đăng nhập của ứng dụng, đọc lại rồi dựng
lại mô hình: cột thiếu, sai kiểu hay sai giá trị cho phép đều lộ ra. Đây là hợp đồng lưu trữ, chưa phải kho Postgres của F32: lúc
chạy, F32 vẫn dùng kho trong bộ nhớ hoặc SQLite. Thiếu CSDL thí điểm thì bỏ qua (``tests/pilot_db.py``).
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import timedelta
from hashlib import sha256
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from cuunan.checkin.models import (
    CheckInLink,
    CheckInMessage,
    CheckInReply,
    CheckInRound,
    CheckInTarget,
    OutboxItem,
)
from cuunan.comms.replies import ReplyPrompt
from cuunan.comms.templates import CHECKIN_SMS_FOOTER, FOOTER
from cuunan.domain.enums import Channel, Role
from tests.conftest import T0
from tests.pilot_db import PilotDb, requires_pilot

pytestmark = requires_pilot

ROUND = "DDABC234"
CONTACT = "ct-tong-hop-1"
TICKET = "ABC234"

DRAFT: dict[str, Any] = {
    "round_id": ROUND,
    "commune_code": "22147",
    "area": {"kind": "thon", "thon": ["Thôn 1"]},
    "event_kind": "mua_lu",
    "template_id": "DIEM_DANH",
    "template_version": "1",
    "deadline_minutes": 60,
    "created_by": "truc-xa-demo",
    "state": "nhap",
    "created_at": T0,
    "simulated": True,
}
APPROVED = DRAFT | {
    "state": "da_duyet",
    "approved_by": "chi-huy-demo",
    "approved_role": Role.CHI_HUY,
    "approved_at": T0,
    "approval_hash": "a" * 64,
}
WAITING = APPROVED | {"state": "dang_cho", "first_delivered_at": T0}
CLOSED = WAITING | {"state": "da_dong", "closed_at": T0, "close_reason": "het_han", "close_hash": "b" * 64}


@pytest.fixture
def db(pilot_db: PilotDb) -> Iterator[Any]:
    con = pilot_db.connect()
    try:
        con.run("SET search_path = cuunan, public")
        yield con
    finally:
        con.close()


def put(con: Any, table: str, values: dict[str, Any]) -> None:
    row = {k: json.dumps(v) if isinstance(v, dict) else v for k, v in values.items()}
    con.run(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join(':' + k for k in row)})", **row)


def refused(con: Any, table: str, values: dict[str, Any]) -> str:
    """Tên ràng buộc đã chặn hàng này; không bị chặn thì hỏng."""
    from pg8000.exceptions import DatabaseError

    with pytest.raises(DatabaseError) as caught:
        put(con, table, values)
    return caught.value.args[0].get("n", "")


def stored(model: BaseModel) -> dict[str, Any]:
    """Giá trị theo cột: thời điểm giữ kiểu, đối tượng con thành JSON."""
    as_json = model.model_dump(mode="json")
    return {k: as_json[k] if isinstance(v, dict | str) else v for k, v in model.model_dump().items()}


def read[M: BaseModel](con: Any, table: str, model: type[M]) -> list[M]:
    fields = list(model.model_fields)
    return [
        model.model_validate(dict(zip(fields, row, strict=True)), strict=False)
        for row in con.run(f"SELECT {', '.join(fields)} FROM {table}")
    ]


def test_every_f32_record_survives_a_round_trip(db):
    round_ = CheckInRound.model_validate(CLOSED)
    target = CheckInTarget(
        round_id=ROUND,
        household_id="ho-1",
        contact_ref=CONTACT,
        send_status="da_gui",
        delivered_at=T0,
        result="can_giup",
        replied_at=T0 + timedelta(minutes=5),
        msg_id="msg-1",
    )
    reply = CheckInReply(
        reply_id="tl-1",
        round_id=ROUND,
        household_id="ho-1",
        result="can_giup",
        channel=Channel.SMS,
        at=T0 + timedelta(minutes=5),
        late=False,
        simulated=True,
        msg_id="msg-1",
    )
    message = CheckInMessage(
        round_code=ROUND,
        contact_ref=CONTACT,
        channel=Channel.SMS,
        template_id="DIEM_DANH",
        template_version="1",
        body_vi=f"Diễn tập.\n{FOOTER}",
        sms=f"Dien tap. {CHECKIN_SMS_FOOTER}",
    )
    item = OutboxItem(
        key=sha256(f"{CONTACT}|{ROUND}|DIEM_DANH|0".encode()).hexdigest(),
        round_id=ROUND,
        household_id="ho-1",
        message=message,
        status="da_gui",
        simulated=True,
        attempts=1,
        delivered_at=T0,
    )
    link = CheckInLink(msg_id="msg-1", household_id="ho-1", round_id=ROUND, incident_id="inc-1")
    for table, record in (
        ("checkin_round", round_),
        ("checkin_target", target),
        ("checkin_reply", reply),
        ("checkin_outbox", item),
        ("checkin_message_link", link),
    ):
        put(db, table, stored(record))
        assert read(db, table, type(record)) == [record]
    assert refused(db, "checkin_outbox", stored(item)) == "checkin_outbox_pkey"  # AC-F32-02: không gửi trùng


@pytest.mark.parametrize("values", [DRAFT, APPROVED, WAITING, CLOSED], ids=lambda v: v["state"])
def test_states_the_model_accepts_are_stored(db, values):
    put(db, "checkin_round", stored(CheckInRound.model_validate(values)))


@pytest.mark.parametrize(
    "bad",
    [
        APPROVED | {"approved_role": None},
        APPROVED | {"approved_role": Role.TRUC_XA},
        APPROVED | {"approved_by": None},
        APPROVED | {"approved_by": ""},
        APPROVED | {"approved_at": None},
        WAITING | {"first_delivered_at": None},
        CLOSED | {"closed_at": None},
        CLOSED | {"close_reason": None},
        DRAFT | {"close_reason": "het_han"},
        DRAFT | {"round_id": "DDABC10O"},
        DRAFT | {"commune_code": ""},
        DRAFT | {"deadline_minutes": 45},
    ],
    ids=[
        "thieu-vai-duyet",
        "truc-xa-duyet",
        "thieu-nguoi-duyet",
        "nguoi-duyet-rong",
        "thieu-gio-duyet",
        "cho-ma-chua-giao",
        "dong-thieu-gio",
        "dong-thieu-ly-do",
        "nhap-co-ly-do-dong",
        "ma-dot-sai",
        "thieu-xa",
        "han-la",
    ],
)
def test_the_database_refuses_what_the_model_refuses(db, bad):
    with pytest.raises(ValidationError):
        CheckInRound.model_validate(bad)
    row = {k: v.value if isinstance(v, Role) else v for k, v in bad.items()}
    assert refused(db, "checkin_round", row).startswith("checkin_round_")


def ask(**changes: Any) -> dict[str, Any]:
    p = ReplyPrompt("inc-1", CONTACT, TICKET, "CON_NGUY_HIEM", T0)
    base = {k: getattr(p, k) for k in ("incident_id", "contact_ref", "ticket_code", "template_id", "sent_at")}
    return {"kind": "su_vu"} | base | changes


def ask_round(**changes: Any) -> dict[str, Any]:
    base = {"kind": "diem_danh", "round_id": ROUND, "contact_ref": CONTACT, "template_id": "DIEM_DANH"}
    return base | {"sent_at": T0} | changes


def test_the_latest_question_decides_who_the_answer_belongs_to(db):
    """R-04: "1" sau câu hỏi điểm danh là của đợt; sau câu hỏi mới hơn của sự vụ thì là của sự vụ."""
    latest = "SELECT kind, incident_id, round_id FROM reply_prompt WHERE contact_ref = :c ORDER BY sent_at DESC LIMIT 1"
    put(db, "checkin_round", stored(CheckInRound.model_validate(WAITING)))
    put(db, "reply_prompt", ask())
    put(db, "reply_prompt", ask_round(sent_at=T0 + timedelta(minutes=1)))
    assert db.run(latest, c=CONTACT) == [["diem_danh", None, ROUND]]
    put(db, "reply_prompt", ask(ticket_code="XYZ789", sent_at=T0 + timedelta(minutes=2)))
    assert db.run(latest, c=CONTACT) == [["su_vu", "inc-1", None]]


def test_asking_again_moves_the_same_question_forward(db):
    """``ReplyRouter`` giữ một lần hỏi mỗi (liên hệ, mã phiếu); sự vụ gộp hay tách thì dòng đó đổi sự vụ."""
    put(db, "reply_prompt", ask())
    assert refused(db, "reply_prompt", ask(sent_at=T0 + timedelta(hours=1))) == "reply_prompt_ticket"
    db.run("UPDATE reply_prompt SET incident_id = 'inc-2' WHERE ticket_code = :t", t=TICKET)
    put(db, "checkin_round", stored(CheckInRound.model_validate(WAITING)))
    put(db, "reply_prompt", ask_round())
    assert refused(db, "reply_prompt", ask_round(sent_at=T0 + timedelta(hours=1))) == "reply_prompt_round"


@pytest.mark.parametrize(
    "bad",
    [
        ask(kind="khac"),
        ask(kind=None),
        ask(incident_id=None),
        ask(ticket_code=None),
        ask(ticket_code="ABC10O"),
        ask(round_id=ROUND),
        ask_round(round_id=None),
        ask_round(incident_id="inc-1"),
        ask_round(ticket_code=TICKET),
        ask_round(round_id="DDXYZ789"),
        ask(sent_at=None),
    ],
    ids=[
        "loai-la",
        "thieu-loai",
        "su-vu-thieu-ma",
        "su-vu-thieu-phieu",
        "phieu-sai",
        "su-vu-kem-dot",
        "diem-danh-thieu-dot",
        "diem-danh-kem-su-vu",
        "diem-danh-kem-phieu",
        "dot-khong-co",
        "thieu-gio",
    ],
)
def test_a_question_belongs_to_exactly_one_incident_or_round(db, bad):
    from pg8000.exceptions import DatabaseError

    put(db, "checkin_round", stored(CheckInRound.model_validate(WAITING)))
    with pytest.raises(DatabaseError) as caught:
        put(db, "reply_prompt", bad)
    assert caught.value.args[0]["C"] in {"23502", "23503", "23514"}  # NOT NULL, khóa ngoại, CHECK
