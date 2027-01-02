"""F16 Q5: câu trả lời ngắn theo lối nói hằng ngày, và lời "còn nguy hiểm" qua bot phải tới bàn trực.

Bảng câu do trợ lý AI đề xuất (research.md R-14), Luân đồng ý ngày 02/01/2027; chưa có tin thật nào làm chứng.
"""

from __future__ import annotations

import pytest

from cuunan.comms.replies import ReplyRouter, RouteResult
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from cuunan.service.citizen_danger import ALERT_KIND
from tests.test_center_flow import MSG_A

PHONE = "0900000123"


@pytest.fixture
def router() -> ReplyRouter:
    return ReplyRouter(
        state_for=lambda _: IncidentState.STALE, apply_reply=lambda _: None, send_choice=lambda _: True
    )


@pytest.mark.parametrize(
    "text", ["an toàn rồi ạ", "đã an toàn rồi", "Đã an toàn rồi.", "an toàn nha", "An toàn nhé!"]
)
def test_everyday_safe_replies(router, text):
    parsed = router.parse(text)
    assert parsed is not None
    assert parsed.kind == "an_toan"


@pytest.mark.parametrize(
    "text",
    [
        "còn nha",
        "còn ạ",
        "dạ còn",
        "Dạ còn ạ.",
        "chưa",
        "chưa ạ",
        "chưa ai tới",
        "chưa ai tới!!",
        "vẫn còn nguy hiểm",
        "còn nguy hiểm lắm",
        "chưa an toàn",
        "chưa hết nguy hiểm",
    ],
)
def test_everyday_danger_replies(router, text):
    parsed = router.parse(text)
    assert parsed is not None
    assert parsed.kind == "con_nguy_hiem"


@pytest.mark.parametrize(
    "text", ["pin còn 15%", "Pin còn 15", "còn 15%", "15 phần trăm", "pin còn 15 phần trăm ạ"]
)
def test_everyday_battery_replies(router, text):
    parsed = router.parse(text)
    assert parsed is not None
    assert (parsed.kind, parsed.battery_pct) == ("pin", 15)


@pytest.mark.parametrize(
    "text",
    [
        # Đã đọc tin, không nói người đã an toàn
        "ok",
        "cảm ơn",
        # Có thể chỉ là người báo ổn, không phải người gặp nạn: để người trực đọc
        "ổn rồi",
        "hổng sao",
        "không sao rồi",
        # Câu hỏi
        "an toàn không?",
        "an toàn chưa",
        "an toàn rồi ạ?",
        "chưa ai tới hả?",
        # Có thể là số người, không phải pin
        "còn 15",
        "còn 15 người",
        # Tin mới, phải qua trích xuất
        "còn kẹt",
        "nước còn lên",
        "chưa ai tới, nước lên tới cổ rồi",
        "nhà tôi an toàn nhưng bà ngoại thì chưa",
        # Bỏ dấu thì trùng chữ có nghĩa khác: con bị hen; con nghe
        "con hen",
        "con nghe",
        "pin còn 150%",
    ],
)
def test_anything_unclear_stays_an_ordinary_message(router, text):
    assert router.parse(text) is None


@pytest.mark.parametrize("text", ["CON", "còn nguy hiểm", "chưa ai tới"])
def test_danger_reply_on_an_open_incident_reaches_the_desk(center, clock, text):
    report = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=PHONE)
    assert center.incident(report.incident_id).state == IncidentState.TRIAGED
    clock.advance(minutes=3)

    result = center.accept(text, Channel.ZALO, phone=PHONE)

    assert isinstance(result, RouteResult)
    assert (result.kind, result.incident_id) == ("ROUTED", report.incident_id)
    inc = center.incident(report.incident_id)
    assert center.citizen_danger.last_at(inc) == clock()
    assert inc.state == IncidentState.TRIAGED
    replies = [e for e in center.ledger.for_incident(inc.incident_id) if e.action == "CITIZEN:REPLY"]
    assert [e.payload["kind"] for e in replies] == ["con_nguy_hiem"]
    alerts = [e for e in center.store.events_since(0) if e.kind == "alert" and e.data["kind"] == ALERT_KIND]
    assert len(alerts) == 1
