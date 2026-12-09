import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.ledger import DecisionLedger
from cuunan.policy import POLICY_VERSION, PolicyEngine
from cuunan.policy.pii_patterns import has_coordinates, has_honorific_name, has_person_name
from cuunan.policy.rules.pol_007_geo_service_pii import evaluate


def _a(query="Mỹ Xuân, Hòa Thịnh, Đắk Lắk", mode="ONLINE", **extra):
    payload = {"kind": "autocomplete", "mode": mode, "query": query, "has_coords": False, **extra}
    return ProposedAction(
        action="GOI_DICH_VU_BAN_DO", actor_kind=ActorKind.SYSTEM, actor_id="geo", payload=payload
    )


def test_place_names_allowed_online():
    v = evaluate(_a())
    assert v is not None
    assert v.verdict == Verdict.CHO_PHEP


@pytest.mark.parametrize(
    "query",
    [
        "bà Nguyễn Thị Lan thôn Mỹ Xuân",
        "Chị Hoa, xóm 3",
        "ba Nguyen Thi Lan thon My Xuan",  # không dấu vẫn bắt
        "gọi 0900 000 123 thôn Mỹ Xuân",
        "+84 900000123",
        "lan@example.com Hòa Thịnh",
        # hồi quy từ phản biện: các dạng từng lọt qua ô tìm địa chỉ
        "bà lan thôn canh tinh",  # danh xưng có dấu + tên viết thường
        "BÀ LAN thôn Mỹ Xuân",
        "Nguyễn Văn A thôn Canh Tịnh",  # họ tên đầy đủ, không danh xưng
        "nguyen thi hoa xom 3",
        "(090) 0000123 thon",
        "+84 (0) 900000123",
    ],
)
def test_personal_data_blocked(query):
    assert evaluate(_a(query)).verdict == Verdict.CHAN


def test_offline_always_blocked():
    assert evaluate(_a(mode="OFFLINE")).verdict == Verdict.CHAN


def test_degraded_needs_explicit_opt_in():
    assert evaluate(_a(mode="DEGRADED")).verdict == Verdict.CHAN
    assert evaluate(_a(mode="DEGRADED", allow_degraded=True)).verdict == Verdict.CHO_PHEP


def test_coords_need_explicit_opt_in():
    coords = {"kind": "reverse", "query": "12.9398,109.2305", "has_coords": True}
    assert evaluate(_a(**coords)).verdict == Verdict.CHAN
    assert evaluate(_a(**coords, allow_coords=True)).verdict == Verdict.CHO_PHEP


@pytest.mark.parametrize(
    "query",
    [
        "12.8896, 109.257",
        "toa do 12,8896 109,257",
        "12.88;109.25 thôn 2",
        "12°53'22\" N 109°15'",
        "8X2V+QH Hòa Thịnh",
    ],
)
def test_coords_typed_into_free_text_need_opt_in(query):
    """Hồi quy: ô gợi ý khai ``has_coords=False`` nhưng người trực dán tọa độ của người dân vào."""
    assert evaluate(_a(query)).verdict == Verdict.CHAN
    assert "Tọa độ" in evaluate(_a(query)).reason_vi
    assert evaluate(_a(query, allow_coords=True)).verdict == Verdict.CHO_PHEP


@pytest.mark.parametrize(
    "query",
    [
        "hoa thinh tay hoa",  # viết thường, không dấu
        "thôn 3, xã Hòa Thịnh",  # số thôn không phải SĐT
        "ba thôn Mỹ Xuân, Phú Hữu, Canh Tịnh",  # "ba" + chữ thường không phải tên
        "Hòa Thịnh, Đắk Lắk 2025",
        "Thôn 2, Hòa Thịnh, Đắk Lắk",
        "bà con thôn Canh Tịnh",  # "bà con" không phải tên
        "đường Nguyễn Thị Minh Khai, Tuy Hòa",  # tên đường đặt theo tên người
        "1.5 m nước, thôn 3",
    ],
)
def test_edge_place_queries_not_mistaken_for_names(query):
    assert evaluate(_a(query)).verdict == Verdict.CHO_PHEP


def test_unknown_mode_blocked():
    assert evaluate(_a(mode="LIVE")).verdict == Verdict.CHAN


def test_other_actions_not_applicable():
    other = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": "bà Lan"}
    )
    assert evaluate(other) is None


def test_engine_logs_block_without_query_text():
    ledger = DecisionLedger()
    decision = PolicyEngine(ledger).check(_a("bà Nguyễn Thị Lan 0900000123"))
    assert decision.verdict == Verdict.CHAN
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    entry = ledger.head and next(iter(ledger))
    assert entry.payload["policy_version"] == POLICY_VERSION == "policy-2026.12.10"
    assert "0900000123" not in entry.model_dump_json()
    assert "Nguyễn" not in entry.model_dump_json()


def test_honorific_helper_respects_clause_boundaries():
    assert has_honorific_name("cứu bà Lan với")
    assert not has_honorific_name("nhà có bà, Hòa Thịnh ngập")  # dấu phẩy ngắt vế
    assert not has_honorific_name("")


def test_name_and_coordinate_helpers():
    assert has_person_name("Lê Văn Tám")
    assert has_person_name("bà lan")
    assert not has_person_name("thị trấn La Hai")
    assert not has_person_name("ông bà ở thôn 2")
    assert has_coordinates("12.8896, 109.257")
    assert not has_coordinates("0900.000.123")
    assert not has_coordinates("thôn 3, xã Hòa Thịnh")
