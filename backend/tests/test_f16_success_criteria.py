"""F16 T057: đo SC-004 và SC-005 (spec.md mục Tiêu chí thành công). Kết quả ghi ở research.md mục R-10.

SC-004: 30 câu trả lời ngắn tổng hợp, viết trước khi chạy, theo danh sách từ khóa ở spec mục Giả định ("CON",
"con nguy hiem", "van con", "AN TOAN", "an toan", "da an toan", "an toan roi"; pin dạng "15", "15%", "pin 15") với
các biến thể người dân hay gõ: hoa thường, có dấu hoặc không, khoảng trắng thừa, kênh Zalo hoặc SMS. Mỗi câu đi qua cổng
tiếp nhận thật (``CommandCenter.accept``), như tin bot nhận được. Đạt nghĩa là câu được định tuyến đúng sự vụ, hoặc hệ
thống hỏi lại để chọn mã phiếu, và không sinh sự vụ mới, tin mới hay lần gộp nào.

Các câu ngoài danh sách lúc đo (nay một phần đã vào danh sách, Q5) đo riêng ở ``test_reply_outside_the_keyword_list``, không tính vào
SC-004.

SC-005: bộ nối giả lập lỗi tạm thời đúng 20% lượt gửi (bộ sinh số ngẫu nhiên có hạt giống cố định), tin "đội đang tới"
qua tiến trình gửi thật; đạt nghĩa là mỗi tin tới nơi đúng một lần.
"""

from __future__ import annotations

import random
import threading
from collections import Counter
from collections.abc import Callable

import pytest

from cuunan.comms.outbound import MemoryOutbox, OutboundItem, OutboundWorker, SendOutcome
from cuunan.comms.replies import RouteResult
from cuunan.comms.templates import render
from cuunan.domain.enums import Channel, IncidentState, SenderKind
from tests.conftest import T0, Clock
from tests.test_center_flow import MSG_A, RELATIVE_P2
from tests.test_reply_router import SECOND_REPORT

S = IncidentState
RELATIVE_PHONE = "0900000104"
VICTIM_PHONE = "0900000123"

# --- SC-004: bộ 30 câu, chia ba tình huống ---------------------------------------------------------------------------

# Tình huống A: một sự vụ của người báo, quá 6 giờ không cập nhật nên hệ thống đã hỏi lại (CON_NGUY_HIEM). 14 câu.
ASKED_AGAIN = [
    ("CON", Channel.ZALO),
    ("Con", Channel.SMS),
    ("còn", Channel.ZALO),
    ("CÒN", Channel.SMS),
    ("con nguy hiem", Channel.ZALO),
    ("Còn nguy hiểm", Channel.SMS),
    ("van con", Channel.ZALO),
    ("Vẫn còn", Channel.SMS),
    ("AN TOAN", Channel.ZALO),
    ("an toàn", Channel.SMS),
    ("Đã an toàn", Channel.ZALO),
    ("da an toan", Channel.SMS),
    ("an toan roi", Channel.ZALO),
    ("  An toàn   rồi ", Channel.SMS),
]
# Tình huống B: người gặp nạn vừa được hỏi pin (HOI_PIN). 8 câu.
BATTERY = [
    ("15", 15),
    ("15%", 15),
    ("pin 15", 15),
    ("Pin 15%", 15),
    ("5%", 5),
    ("100", 100),
    ("PIN 0", 0),
    (" 20 % ", 20),
]
# Tình huống C: cùng số có hai sự vụ đang được hỏi lại. Câu đầu phải được hỏi lại kèm hai mã; câu sau là mã phiếu người
# gửi chọn. 4 cặp, 8 câu.
TWO_OPEN = [
    ("AN TOAN", 0, "{code}"),
    ("con", 1, "{code_lower}"),
    ("15%", 0, " {code} "),
    ("Còn nguy hiểm", 1, "{code}"),
]
assert len(ASKED_AGAIN) + len(BATTERY) + 2 * len(TWO_OPEN) == 30


def _snapshot(center) -> tuple[set[str], set[str], int, int]:
    merges = sum(1 for entry in center.ledger if entry.action == "MERGE")
    return set(center.store.incidents), set(center.store.messages), merges, len(center.intake_queue)


@pytest.mark.parametrize(("text", "channel"), ASKED_AGAIN, ids=[t.strip() for t, _ in ASKED_AGAIN])
def test_sc004_reply_after_asked_again(center, clock, text, channel):
    report = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=RELATIVE_PHONE)
    clock.advance(hours=7)
    center.tick()
    assert center.incident(report.incident_id).state == S.STALE
    before = _snapshot(center)

    result = center.accept(text, channel, phone=RELATIVE_PHONE)

    assert isinstance(result, RouteResult)
    assert (result.kind, result.incident_id) == ("ROUTED", report.incident_id)
    assert _snapshot(center) == before


@pytest.mark.parametrize(("text", "pct"), BATTERY, ids=[t.strip() for t, _ in BATTERY])
def test_sc004_battery_reply(center, clock, text, pct):
    report = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN, phone=VICTIM_PHONE)
    sent = [
        e.payload["template_id"]
        for e in center.ledger.for_incident(report.incident_id)
        if e.action == "OUTBOX"
    ]
    assert "HOI_PIN" in sent
    clock.advance(minutes=3)
    before = _snapshot(center)

    result = center.accept(text, Channel.ZALO, phone=VICTIM_PHONE)

    assert isinstance(result, RouteResult)
    assert (result.kind, result.incident_id) == ("ROUTED", report.incident_id)
    assert center.store.last_seen[report.incident_id].battery_pct == pct
    assert _snapshot(center) == before


@pytest.mark.parametrize(("text", "pick", "code_form"), TWO_OPEN, ids=[t for t, _, _ in TWO_OPEN])
def test_sc004_two_open_incidents_ask_then_route(center, clock, text, pick, code_form):
    reports = [
        center.ingest(body, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=RELATIVE_PHONE)
        for body in (RELATIVE_P2, SECOND_REPORT)
    ]
    assert reports[0].incident_id != reports[1].incident_id
    clock.advance(hours=7)
    center.tick()
    before = _snapshot(center)

    asked = center.accept(text, Channel.ZALO, phone=RELATIVE_PHONE)
    assert isinstance(asked, RouteResult)
    assert asked.kind == "ASKED_TO_CHOOSE"
    assert set(asked.ticket_codes) == {r.ticket_code for r in reports}

    chosen = reports[pick]
    code = code_form.format(code=chosen.ticket_code, code_lower=chosen.ticket_code.lower())
    clock.advance(minutes=2)
    routed = center.accept(code, Channel.ZALO, phone=RELATIVE_PHONE)
    assert isinstance(routed, RouteResult)
    assert (routed.kind, routed.incident_id) == ("ROUTED", chosen.incident_id)
    assert _snapshot(center) == before


# Ngoài danh sách từ khóa lúc đo SC-004: không tính vào SC-004. Câu nào đã nhận theo Q5: test_reply_keywords_q5.py. Câu không được hiểu là câu trả lời thì đi qua cổng tiếp nhận
# như tin thường; điều phải giữ là nó vào đúng sự vụ của người báo, không sinh sự vụ mới.
OUTSIDE_THE_LIST = [
    "Còn nha",
    "còn ạ",
    "an toàn rồi ạ",
    "đã an toàn rồi",
    "pin còn 15%",
    "15 phần trăm",
    "ok",
    "Cảm ơn",
]


@pytest.mark.parametrize("text", OUTSIDE_THE_LIST)
def test_reply_outside_the_keyword_list_never_opens_an_incident(center, clock, text):
    report = center.ingest(RELATIVE_P2, Channel.ZALO, sender_kind=SenderKind.NGUOI_THAN, phone=RELATIVE_PHONE)
    clock.advance(hours=7)
    center.tick()
    incidents = set(center.store.incidents)

    result = center.accept(text, Channel.ZALO, phone=RELATIVE_PHONE)
    if isinstance(result, RouteResult):  # Q5 đã thêm dạng này vào danh sách
        assert (result.kind, result.incident_id) in {
            ("ROUTED", report.incident_id),
            ("ASKED_TO_CHOOSE", None),
        }
    else:
        processed = center.run_once()
        assert processed is not None
        assert processed.incident_id == report.incident_id
    assert set(center.store.incidents) == incidents


# --- SC-005 ----------------------------------------------------------------------------------------------------------


class TwentyPercentFlaky:
    """Bộ nối giả lập: mỗi lượt gửi lỗi tạm thời với xác suất 20%, theo bộ sinh số có hạt giống. Đếm số lần mỗi tin
    tới nơi, theo khóa chống gửi trùng.

    ``interleave``: việc chạy chen vào ngay trước lượt gửi kế tiếp, một lần. Phép đo dùng nó để tiến trình gửi thứ hai
    chạy đúng lúc tiến trình thứ nhất đang gửi dở, nên trường hợp hai tiến trình cùng lấy một tin luôn được kiểm, không
    phụ thuộc may rủi của luồng."""

    simulated = True

    def __init__(self, channel: Channel, rng: random.Random) -> None:
        self.channel = channel
        self._rng = rng
        self.calls = 0
        self.failures = 0
        self.delivered: Counter[str] = Counter()
        self.interleave: Callable[[], object] | None = None

    def send(self, item: OutboundItem) -> SendOutcome:
        if self.interleave is not None:
            run, self.interleave = self.interleave, None
            run()
        self.calls += 1
        if self._rng.random() < 0.2:
            self.failures += 1
            return "loi_tam"
        self.delivered[item.idempotency_key] += 1
        return "da_gui"


def _en_route_rows(n: int) -> list[OutboundItem]:
    rows = []
    for i in range(n):
        msg = render("DOI_DANG_DEN", ticket=f"T{i:05d}", channel=Channel.ZALO, contact_ref=f"ref-{i}")
        rows.append(
            OutboundItem(
                item_id=f"out-{i}",
                idempotency_key=f"key-{i}",
                message=msg,
                status="cho_gui",
                next_attempt_at=T0,
                incident_id=f"inc-{i}",
            )
        )
    return rows


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_sc005_en_route_message_arrives_exactly_once(seed):
    """200 tin "đội đang tới" mỗi hạt giống; hai tiến trình gửi trên cùng hàng đợi, tiến trình thứ hai chạy chen vào giữa
    mỗi lượt gửi của tiến trình thứ nhất."""
    clock = Clock()
    rng = random.Random(seed)
    zalo = TwentyPercentFlaky(Channel.ZALO, rng)
    sms = TwentyPercentFlaky(Channel.SMS, rng)
    outbox = MemoryOutbox()
    for row in _en_route_rows(200):
        assert outbox.add(row)
    failed: list[OutboundItem] = []
    lock = threading.RLock()
    first, second = (
        OutboundWorker(
            outbox,
            {Channel.ZALO: zalo, Channel.SMS: sms},
            clock=clock,
            can_sms=lambda ref: ref is not None,
            on_failed=failed.append,
            lock=lock,
        )
        for _ in range(2)
    )

    for _ in range(40):
        zalo.interleave = second.run_once
        first.run_once()
        if all(item.status in {"da_gui", "chua_gui_duoc"} for item in outbox.items()):
            break
        clock.advance(minutes=11)

    delivered = zalo.delivered + sms.delivered
    keys = {row.idempotency_key for row in outbox.items()}
    rate = (zalo.failures + sms.failures) / (zalo.calls + sms.calls)
    print(
        f"SC-005 seed={seed}: {len(keys)} tin, {sum(1 for k in keys if delivered[k] == 1)} tới đúng một lần, "
        f"{sum(1 for k in keys if delivered[k] > 1)} tới hơn một lần, {len(failed)} chưa gửi được, "
        f"{sum(1 for i in outbox.items() if i.fallback_used)} rơi về SMS, "
        f"lượt gửi {zalo.calls + sms.calls}, tỉ lệ lỗi thật {rate:.3f}"
    )
    assert 0.15 <= rate <= 0.25  # bộ nối thật sự lỗi khoảng 20% lượt
    assert not failed
    assert all(delivered[k] == 1 for k in keys)
    assert len(keys) == 200
