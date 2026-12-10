"""F02 T021 (AC-F02-09, AC-F02-10): nhật ký không chứa dữ liệu cá nhân thô trong chữ tự do (AG6).

Nhật ký chỉ ghi thêm và không xóa được, nên số điện thoại hay tên người lọt vào lý do là nằm đó mãi. Che trước khi
băm: chuỗi băm vẫn hợp lệ và bản ghi luôn được ghi (không bao giờ từ chối ghi vì lỗi che).
"""

from __future__ import annotations

import pytest
from pydantic import SecretStr

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, IncidentState
from cuunan.domain.state_machine import SYSTEM, transition
from cuunan.ledger import DecisionLedger
from cuunan.ledger import redact as redact_mod
from cuunan.ledger.redact import redact_free_text
from tests.conftest import T0
from tests.test_center_flow import MSG_A


def test_free_text_is_redacted_before_ledger():
    ledger = DecisionLedger()
    entry = ledger.append(
        actor_kind=ActorKind.HUMAN,
        actor_id="truc-xa-b",
        action="CALLBACK",
        payload={"note": "goi lai 0900 000 123 gap ba Lan o thon My Xuan, ko lien lac dc nua", "result": "x"},
    )
    assert entry.payload["note"] == "goi lai [SĐT] gap ba [TÊN] o thon My Xuan, ko lien lac dc nua"
    assert entry.payload["result"] == "x"  # chỉ che các khóa chữ tự do
    assert ledger.verify()


@pytest.mark.parametrize(
    "note",
    [
        "goi lai 0900\u200b000\u200b125 nhe",  # dấu cách độ rộng 0 giữa các chữ số
        "goi lai 0900\u034f000125 nhe",  # dấu nối tổ hợp U+034F (không thuộc Cf)
        "goi lai " + "".join(f"{d}\ufe0f\u20e3" for d in "0900000125") + " nhe",  # emoji phím số
        "goi lai 0900\u2800000\u2800125 nhe",  # chữ nổi trống trông như dấu cách
        "may ban 0257\u200b3823\u200b456 nhe",
    ],
)
def test_invisible_characters_do_not_hide_a_phone_from_the_ledger(note):
    """Gộp #46 với #27: che SĐT trong nhật ký theo cùng thứ tự với cổng tiếp nhận (bỏ ký tự vô hình rồi mới che)."""
    entry = DecisionLedger().append(
        actor_kind=ActorKind.HUMAN, actor_id="truc-xa-b", action="CALLBACK", payload={"note": note}
    )
    assert "[SĐT]" in entry.payload["note"]
    assert not any(ch.isdigit() for ch in entry.payload["note"])


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("goi so may ban 0257 3823 456 nhe", "goi so may ban [SĐT] nhe"),
        ("UBND xa: 024.3825.1234", "UBND xa: [SĐT]"),
        ("Bà Nguyễn Thị Lan ở thôn Mỹ Xuân đã an toàn", "Bà [TÊN] ở thôn Mỹ Xuân đã an toàn"),
        ("anh Tuấn báo nhà còn 3 người", "anh [TÊN] báo nhà còn 3 người"),
        ("chau Hoa, ong Ba deu on", "chau [TÊN], ong [TÊN] deu on"),
        ("ba nguoi bi ket, nuoc len", "ba nguoi bi ket, nuoc len"),  # "ba" là số ba, chữ sau viết thường
        ("xếp mức P1 vì mắc kẹt", "xếp mức P1 vì mắc kẹt"),  # lý do hệ thống giữ nguyên
        ("anh [SĐT] goi lai", "anh [SĐT] goi lai"),
        (
            "Đã gọi ba Lan, bà Năm và chị Hoa",
            "Đã gọi ba [TÊN], bà [TÊN] và chị [TÊN]",
        ),  # "ba" không dấu vẫn là danh xưng
        ("goi lai 0084 900 000 123 gap ba Lan", "goi lai [SĐT] gap ba [TÊN]"),
    ],
)
def test_redact_free_text_cases(raw, expected):
    assert redact_free_text(raw) == expected


@pytest.mark.parametrize(
    "reason",
    [
        "Đội đi qua cầu Đà Rằng, có Lũ lên, chú ý cũ Tân",  # "đi", "cầu", "có", "cũ" không phải "dì", "cậu", "cô", "cụ"
        "Đã gọi lại, chuyển đi Bệnh viện Đa khoa",
        "Theo lệnh Chủ Tịch UBND xã",
        "Chỉ Huy trưởng đã duyệt",
    ],
)
def test_accented_place_words_are_not_taken_for_honorifics(reason):
    """F02 D8: danh xưng so sau khi bỏ dấu từng che mất nơi đội đã đi trong lý do hạ P1 hay ghi chú gọi lại."""
    assert redact_free_text(reason) == reason


def test_transition_reason_is_redacted():
    from cuunan.domain.models import Incident, Location

    ledger = DecisionLedger()
    inc = Incident(
        report_ids=["m1"],
        location=Location(),
        first_reported_at=T0,
        last_update_at=T0,
        state=IncidentState.RECEIVED,
    )
    transition(
        inc, IncidentState.NORMALISED, actor=SYSTEM, ledger=ledger, reason="chi Mai bao qua 0900000777"
    )
    assert ledger.for_incident(inc.incident_id)[-1].payload["reason"] == "chi [TÊN] bao qua [SĐT]"


def test_redaction_error_never_blocks_the_write(monkeypatch):
    def _boom(_s: str) -> str:
        raise RuntimeError("lỗi bất ngờ")

    monkeypatch.setattr(redact_mod, "_redact", _boom)
    ledger = DecisionLedger()
    entry = ledger.append(
        actor_kind=ActorKind.SYSTEM, actor_id="x", action="Y", payload={"reason": "ong Tam"}
    )
    assert entry.payload["reason"] == "[ĐÃ CHE]"
    assert ledger.verify()


def test_phone_in_center_flow_never_reaches_ledger(center, operator):
    """Toàn luồng: số trong tin và số người trực gõ vào ghi chú gọi lại đều không vào nhật ký."""
    r = center.ingest(MSG_A, Channel.ZALO)
    center.record_callback(r.incident_id, CallbackResult.XAC_NHAN, "da goi 0900000999, gap bac Hai", operator)
    dump = "".join(e.model_dump_json() for e in center.ledger)
    assert "0900000999" not in dump
    assert "bac Hai" not in dump
    assert center.ledger.verify()


def test_set_location_entry_has_no_raw_coordinates(center, operator):
    """F02 T027 (AC-F02-10, research D7): mức phân giải, mã xã và băm vị trí có muối; tọa độ chỉ ở kho sự vụ."""
    r = center.ingest("cuu voi nuoc len nha toi", Channel.WEB)
    center.set_location(r.incident_id, 12.8896, 109.257, operator)
    entry = [e for e in center.ledger if e.action == "SET_LOCATION"][-1]
    assert "lat" not in entry.payload
    assert "lon" not in entry.payload
    assert "12.8896" not in entry.model_dump_json()
    assert "109.257" not in entry.model_dump_json()
    assert set(entry.payload) == {"from", "to", "commune_code", "loc_hash"}
    assert (entry.payload["from"], entry.payload["to"]) == ("khong_ro", "toa_do")
    assert len(entry.payload["loc_hash"]) == 16
    assert int(entry.payload["loc_hash"], 16) >= 0
    loc = center.incident(r.incident_id).location
    assert (loc.lat, loc.lon) == (12.8896, 109.257)  # tọa độ đầy đủ vẫn ở kho sự vụ
    assert center.ledger.verify()


def test_location_hash_compares_pins_without_revealing_them(center, operator, settings):
    """Người giữ muối đối chiếu được hai lần ghim cùng chỗ; muối khác (nơi triển khai khác) cho băm khác."""
    from cuunan.service import CommandCenter

    r = center.ingest("cuu voi nuoc len nha toi", Channel.WEB)
    center.set_location(r.incident_id, 12.8896, 109.257, operator)
    center.set_location(r.incident_id, 12.8896, 109.257, operator)
    center.set_location(r.incident_id, 12.8897, 109.257, operator)
    first, again, moved = [e.payload["loc_hash"] for e in center.ledger if e.action == "SET_LOCATION"]
    assert first == again
    assert moved != first
    assert center.vault.location_hash(12.8896, 109.257) == first
    other = CommandCenter(settings.model_copy(update={"ledger_salt": SecretStr("muoi-khac-cua-noi-khac")}))
    assert other.vault.location_hash(12.8896, 109.257) != first
