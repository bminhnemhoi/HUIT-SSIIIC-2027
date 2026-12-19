"""F05 T016 (AC-F05-09, AC-F05-10): tin dài lưu nguyên văn, tin dồn bị gắn cờ nhưng tin tính mạng vẫn xếp trước."""

from cuunan.domain.enums import Channel, Priority
from cuunan.service import CommandCenter
from tests.test_center_flow import MSG_A

PHONE = "0900000123"
LIFE = "nuoc toi mai, co em be 2 thang, 3 nguoi ket tren noc nha o thon 2 xa Hoa Thinh"


def _ledger_actions(center: CommandCenter) -> list[str]:
    return [e.action for e in center.ledger]


def test_long_message_kept_and_truncated(center: CommandCenter):
    long_text = ("nuoc len toi mai, 3 nguoi ket o thon 2 xa Hoa Thinh. " * 200)[:6000]
    r = center.ingest(long_text, Channel.WEB)
    stored = center.store.messages[r.msg_id].text
    assert len(stored) == 6000, "bản lưu phải nguyên văn"
    entry = next(e for e in center.ledger if e.action == "MSG:TRUNCATED")
    assert entry.payload["msg_id"] == r.msg_id
    assert entry.payload["chars"] == 6000
    assert entry.payload["kept"] == center.settings.intake_extract_max_chars == 2000


def test_short_message_is_not_truncated(center: CommandCenter):
    center.ingest(MSG_A, Channel.WEB)
    assert "MSG:TRUNCATED" not in _ledger_actions(center)


def test_flood_flagged_but_life_threat_first(center: CommandCenter, clock):
    ids = []
    for i in range(30):
        ids.append(center.ingest(f"cuu voi {i}, nuoc dang len o thon 3", Channel.WEB, phone=PHONE).msg_id)
        clock.advance(seconds=1)
    flagged = [e.payload["msg_id"] for e in center.ledger if e.action == "MSG:FLAGGED_FLOOD"]
    assert flagged == ids[10:], "từ tin thứ 11 trong 60 giây thì có cờ, 10 tin đầu thì không"
    # tin tính mạng của cùng số vẫn được xử lý như bình thường: P1, không bị hạ vì dồn
    r = center.ingest(LIFE, Channel.WEB, phone=PHONE)
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert r.msg_id in [e.payload["msg_id"] for e in center.ledger if e.action == "MSG:FLAGGED_FLOOD"]


def test_other_phone_not_flagged_and_window_slides(center: CommandCenter, clock):
    for i in range(12):
        center.ingest(f"cuu voi {i}", Channel.WEB, phone=PHONE)
    center.ingest("cuu voi khac so", Channel.WEB, phone="0900000999")
    flagged_before = _ledger_actions(center).count("MSG:FLAGGED_FLOOD")
    assert flagged_before == 2  # tin 11 và 12 của số đầu; số khác không bị tính
    clock.advance(seconds=90)
    center.ingest("cuu voi sau 90 giay", Channel.WEB, phone=PHONE)
    assert _ledger_actions(center).count("MSG:FLAGGED_FLOOD") == flagged_before


def test_flood_deferred_after_normal_but_life_threat_goes_now(center: CommandCenter, clock):
    """AC-F05-10: 30 tin cùng số trong 1 phút đều được lưu; tin vượt ngưỡng xử lý sau tin thường của số khác,
    tin tính mạng trong số đó đi tiếp ngay, không tin nào bị bỏ."""
    flood = []
    for i in range(30):
        flood.append(center.accept(f"cuu voi {i}, nuoc dang len o thon 3", Channel.WEB, phone=PHONE).msg_id)
        clock.advance(seconds=1)
    life = center.accept(LIFE, Channel.WEB, phone=PHONE).msg_id
    other = center.accept(MSG_A, Channel.WEB, phone="0900000999").msg_id
    assert len(center.intake_queue) == 32

    order, results = [], {}
    while (result := center.run_once()) is not None:
        order.append(result.msg_id)
        results[result.msg_id] = result

    assert sorted(order) == sorted([*flood, life, other]), "không tin nào bị bỏ"
    normal = [*flood[:10], life, other]
    deferred = flood[10:]
    every = center.intake_queue.defer_every
    assert [m for m in order if m in normal] == normal, "tin thường giữ thứ tự đến"
    assert [m for m in order if m in deferred] == deferred, "tin xếp sau giữ thứ tự đến"
    # tin thường đi trước; tin xếp sau chỉ xen vào sau mỗi `every` tin thường
    for k, msg_id in enumerate(normal):
        assert order.index(msg_id) == k + k // every
    assert order.index(life) < order.index(deferred[3])
    flags = {
        e.payload["msg_id"]: e.payload["deferred"] for e in center.ledger if e.action == "MSG:FLAGGED_FLOOD"
    }
    assert flags[life] is False
    assert all(flags[m] is True for m in deferred)
    inc = center.incident(results[life].incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1


def test_deferred_not_starved_by_steady_normal_stream():
    """Cảnh báo bảo mật: luồng tin thường không dứt không được làm tin xếp sau chờ mãi."""
    from cuunan.intake.queue import IntakeItem, IntakeQueue

    q = IntakeQueue()
    q.push(IntakeItem("lap", "boot", 0, None, deferred=True))
    for i in range(1, 20):
        q.push(IntakeItem(f"thuong-{i}", "boot", i, None))
    served = [q.pop() for _ in range(q.defer_every + 1)]
    assert "lap" in [x.msg_id for x in served if x is not None]
