"""GeoService: cổng chế độ, bộ đệm, hạn mức, ngắt mạch, POL-007 và chỉ gửi thẻ địa danh có cấu trúc."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import OperatingMode
from cuunan.domain.enums import LocationResolution, Verdict
from cuunan.domain.models import PolicyVerdict
from cuunan.geo import AdminResolver, locate
from cuunan.geo.cache import GeoCache
from cuunan.geo.service import (
    MAX_LIVE_CALLS_PER_REQUEST,
    GeoService,
    GeoUnavailableError,
)
from cuunan.ledger import DecisionLedger
from cuunan.nlp.hamlet import HamletToken, hamlet_tokens, mask_contacts, strip_person_names
from cuunan.policy import PolicyEngine
from tests.goong_fixtures import FAKE_KEY, FakeGoong, forbid_network, json_response

MSG_PII = (
    "Cứu với! bà Nguyễn Thị Lan 0900000123 ở thôn Mỹ Xuân, xã Hòa Thịnh, huyện Tây Hòa, Phú Yên "
    "kẹt trên mái, email lan@example.com"
)


class WallClock:
    def __init__(self) -> None:
        self.t = datetime(2026, 12, 10, 3, 0, tzinfo=UTC)  # 10:00 giờ Việt Nam

    def __call__(self) -> datetime:
        return self.t


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver(["Đắk Lắk"], area_hint=["Phú Yên"])


@pytest.fixture
def wall() -> WallClock:
    return WallClock()


@pytest.fixture
def make(settings, resolver, wall):
    """Dựng GeoService với cấu hình Goong giả; mặc định ONLINE."""

    def _make(handler=None, *, ledger=None, rules=None, **overrides):
        cfg = {
            "mode": OperatingMode.ONLINE,
            "geo_provider": "goong",
            "goong_api_key": SecretStr(FAKE_KEY),
            "goong_base_url": "https://goong.test",
            **overrides,
        }
        s = settings.model_copy(update=cfg)
        transport = httpx.MockTransport(handler) if handler is not None else None
        policy = PolicyEngine(ledger) if rules is None else PolicyEngine(ledger, rules=rules)
        return GeoService(s, policy, resolver, transport=transport, clock=wall)

    return _make


# ------------------------------------------------------------------ tách thẻ địa danh
def _texts(text: str, **kw) -> list[str]:
    return [h.text for h in hamlet_tokens(text, **kw)]


def test_hamlet_tokens_from_free_text():
    assert hamlet_tokens(MSG_PII) == [HamletToken("Thôn", "Mỹ Xuân")]
    assert _texts("nha o thon my xuan, hoa thinh") == ["my xuan"]
    assert _texts("Buôn Ea Kmar xã Ea Ning") == ["Ea Kmar"]
    assert _texts("khu phố 3 phường Phú Lâm") == ["Khu phố 3"]
    assert _texts("áp thấp nhiệt đới làm nước lên") == []  # "ap" + chữ thường không phải ấp
    assert _texts("cứu với nước lên nhanh quá") == []
    assert _texts("xóm bà Lan ngập") == []  # danh xưng → không phải tên thôn
    assert _texts("hàng xóm đã đưa bà sang nhà lầu") == []  # "hàng xóm" không mở đầu tên xóm
    assert _texts("xom ko kip") == []
    assert _texts("qua nha van hoa thon tranh. Duong ra QL25") == []  # "thôn tránh (lũ)"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # họ tên đầy đủ viết liền sau tên thôn (không danh xưng): dừng ở họ / ở từ trước Văn/Thị
        ("xóm Đồng Lê Văn Tám nước ngập", ["Đồng"]),
        ("Thôn Mỹ Xuân Nguyễn Thị Lan bị kẹt", ["Mỹ Xuân"]),
        ("Buôn Ea Lê Thị Hoa sdt 0900000123", []),  # còn "Ea" (2 chữ cái): quá ngắn, không gửi
        ("Cứu với ở thôn Phú Lộc Trần Văn Hùng 70 tuổi kẹt trên mái", ["Phú Lộc"]),
        ("o thon Phu Loc Tran Van Hung can cuu", ["Phu Loc"]),
        ("xóm Đồng Lương Văn Tám", ["Đồng"]),  # họ hiếm: nhận ra nhờ tên đệm "Văn" theo sau
        ("Kẹt ở xóm Đồng Lê Văn Tám, xã Hòa Thịnh, Đắk Lắk", ["Đồng"]),
        ("thôn Mỹ Xuân Phạm Hùng", ["Mỹ Xuân"]),
        ("Thôn Mỹ Xuân Lan bị kẹt", ["Mỹ Xuân"]),  # tên riêng viết liền: tối đa 2 tiếng
        ("bà lan thôn canh tinh", ["canh tinh"]),
        ("thôn 3 ông Tư cần cứu", ["Thôn 3"]),
    ],
)
def test_hamlet_tokens_never_carry_person_names(text, expected):
    assert _texts(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        # tin có dấu: "Thanh" ≠ "thành", "Tịnh" ≠ "tỉnh", "Thị" chỉ dừng khi là "thị trấn"/tên đệm
        ("thôn Thanh Bình, xã Hòa Thịnh", ["Thanh Bình"]),
        ("thôn Phước Tịnh", ["Phước Tịnh"]),
        ("xóm Hà Thanh", ["Hà Thanh"]),
        ("Thôn Canh Tịnh, gọi (090) 0000123", ["Canh Tịnh"]),
        ("thôn Mỹ Xuân thị trấn La Hai", ["Mỹ Xuân"]),
        # tin không dấu: "tinh"/"thanh" cuối tên thôn được giữ, trước tên tỉnh/thành phố thì dừng
        ("thon canh tinh xa hoa thinh", ["canh tinh"]),
        ("thon thanh binh", ["thanh binh"]),
        ("thon my xuan tinh phu yen", ["my xuan"]),
        ("thon my xuan thi tran la hai", ["my xuan"]),
    ],
)
def test_hamlet_stop_words_respect_diacritics(text, expected):
    assert _texts(text) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk", ["Thôn 2"]),  # đúng chuỗi biểu mẫu người dân dựng
        ("thôn 2 hoa thinh", ["Thôn 2"]),  # tin SMS: tên xã không bị nuốt vào thẻ
        ("Nhà tui ở thôn 2 xã Hòa Thịnh", ["Thôn 2"]),
        ("khu phố 6 Phú Lâm", ["Khu phố 6"]),
        ("kp 4 Hòa Hiệp Trung", ["Khu phố 4"]),
        ("thôn 1 và thôn 2 xã Hòa Thịnh: 14 hộ", ["Thôn 1", "Thôn 2"]),
        ("thôn Phú Hòa 1 xã Hòa Thịnh", ["Phú Hòa 1"]),
    ],
)
def test_numbered_hamlets_keep_their_type_word(text, expected):
    assert _texts(text) == expected


def test_known_commune_names_end_the_hamlet_name():
    assert _texts("thon my xuan hoa thinh") == ["my xuan"]  # tối đa 2 tiếng
    assert _texts("o thon phu huu hoa thinh tay hoa", stop_names=["Hòa Thịnh"]) == ["phu huu"]
    assert _texts("thon ea hoa thinh", stop_names=["Hòa Thịnh"]) == []  # "ea" quá ngắn


def test_hamlet_match_is_whole_word():
    two = HamletToken("Thôn", "2")
    assert two.matches("Thôn 2")
    assert two.matches("thon 02")
    assert not two.matches("Thôn 12")
    assert not two.matches("Thôn 22")
    assert not two.matches("Khu phố 2")
    assert not two.matches("2")
    named = HamletToken("Thôn", "Mỹ Xuân")
    assert named.matches("Mỹ Xuân")
    assert named.matches("Thôn Mỹ Xuân")
    assert not named.matches("Mỹ Xuân 1")
    assert not named.matches("Tân Mỹ Xuân")


def test_names_and_contacts_are_stripped_before_tokenising():
    assert "0900000123" not in mask_contacts(MSG_PII)
    assert "lan@example.com" not in mask_contacts(MSG_PII)
    stripped = strip_person_names(MSG_PII)
    assert "Nguyễn" not in stripped
    assert "Lan" not in stripped
    assert "Mỹ Xuân" in stripped
    assert strip_person_names("bà lan ở thôn Canh Tịnh") == "bà … ở thôn Canh Tịnh"
    assert strip_person_names("bà con thôn Canh Tịnh") == "bà con thôn Canh Tịnh"
    assert strip_person_names("Kẹt ở xóm Đồng Lê Văn Tám, xã Hòa Thịnh") == "Kẹt ở xóm Đồng …, xã Hòa Thịnh"
    assert strip_person_names("đường Nguyễn Thị Minh Khai") == "đường Nguyễn Thị Minh Khai"


# ------------------------------------------------------------------ cổng chế độ
def test_offline_never_constructs_client(make, resolver):
    geo = make(forbid_network, mode=OperatingMode.OFFLINE)
    r = geo.suggest("hoa thinh tay hoa")
    assert r.items
    assert {s.source for s in r.items} == {"local"}
    assert "OFFLINE" in (r.note_vi or "")
    loc = locate(MSG_PII, resolver)
    cands = geo.candidates_for_incident(loc, [MSG_PII])
    assert cands.live_calls == 0
    assert {c.source for c in cands.items} == {"local"}
    with pytest.raises(GeoUnavailableError):
        geo.place("goong:pid-thon-my-xuan")
    status = geo.status()
    assert status.active is False
    assert "OFFLINE" in status.reason_vi
    assert geo.client_constructed is False  # máy khách không hề được tạo


def test_offline_serves_unexpired_cache_labelled_cached(make, settings, wall):
    path = settings.geo_cache_file
    cache = GeoCache(path, 24, clock=wall)
    item = {
        "label": "Mỹ Xuân",
        "secondary": "Hòa Thịnh, Đắk Lắk",
        "place_ref": "goong:pid-thon-my-xuan",
        "lat": None,
        "lon": None,
        "commune_new": "Hòa Thịnh",
        "province": "Đắk Lắk",
        "commune_old": "Hòa Thịnh",
        "source": "live",
        "provider": "goong",
    }
    cache.put(GeoCache.key("autocomplete", "goong", "my xuan hoa thinh"), [item])
    geo = make(forbid_network, mode=OperatingMode.OFFLINE)
    r = geo.suggest("my xuan hoa thinh")
    assert [s.source for s in r.items if s.provider == "goong"] == ["cached"]
    wall.t += timedelta(hours=25)  # hết hạn → không dùng nữa
    assert all(
        s.provider != "goong"
        for s in make(forbid_network, mode=OperatingMode.OFFLINE).suggest("my xuan hoa thinh").items
    )


def test_degraded_is_cache_only_unless_opted_in(make):
    geo = make(forbid_network, mode=OperatingMode.DEGRADED)
    assert "DEGRADED" in (geo.suggest("my xuan hoa thinh").note_vi or "")
    assert geo.client_constructed is False
    fake = FakeGoong()
    geo = make(fake, mode=OperatingMode.DEGRADED, geo_live_in_degraded=True)
    assert geo.suggest("my xuan hoa thinh").live_used
    assert len(fake.requests) == 1


def test_provider_none_is_pure_local(settings, resolver):
    geo = GeoService(settings, PolicyEngine(), resolver, transport=httpx.MockTransport(forbid_network))
    r = geo.suggest("Hòa Thịnh")
    assert r.items[0].label == "Xã Hòa Thịnh"
    assert r.items[0].place_ref == "local:22276"
    assert geo.status().provider == "none"
    assert geo.status().cache_entries == 0
    assert not settings.geo_cache_file.exists()


# ------------------------------------------------------------------ gọi trực tiếp + bộ đệm
def test_online_suggest_live_then_cached(make):
    fake = FakeGoong()
    geo = make(fake)
    first = geo.suggest("hoa thinh tay hoa", limit=8)
    assert first.live_used
    sources = [s.source for s in first.items]
    assert "local" in sources
    assert "live" in sources
    assert all(s.province != "Gia Lai" for s in first.items)  # ngoài tỉnh địa bàn bị loại
    second = geo.suggest("hoa thinh tay hoa", limit=8)
    assert not second.live_used
    assert "cached" in [s.source for s in second.items]
    assert len(fake.requests) == 1
    st = geo.status()
    assert st.active
    assert st.calls_today == 1
    assert st.quota_remaining == 992
    assert st.cache_entries == 1
    assert st.metrics["cache_hits"] == 1


def test_local_only_suggest_when_live_false(make):
    geo = make(forbid_network)
    r = geo.suggest("hoa thinh", live=False)
    assert {s.source for s in r.items} == {"local"}


def test_place_local_and_goong(make):
    fake = FakeGoong()
    geo = make(fake)
    local = geo.place("local:22276:hoa-dong")
    assert local is not None
    assert local.source == "local"
    assert local.commune_old == "Hòa Đồng"
    assert local.commune_new == "Hòa Thịnh"
    assert local.uncertainty_m > 1000  # bán kính xã từ diện tích
    live = geo.place("goong:pid-thon-my-xuan")
    assert live is not None
    assert live.source == "live"
    assert live.resolution == LocationResolution.THON_TO
    assert geo.place("goong:pid-thon-my-xuan").source == "cached"
    assert geo.place("goong:pid-ngoai-dia-ban") is None  # tọa độ ngoài khung địa bàn
    assert geo.place("khac:123") is None


def test_suggest_with_personal_data_is_blocked_by_pol_007(make):
    ledger = DecisionLedger()
    fake = FakeGoong()
    geo = make(fake, ledger=ledger)
    r = geo.suggest("bà Nguyễn Thị Lan Hòa Thịnh")
    assert not r.live_used
    assert "POL-007" in (r.note_vi or "")
    assert fake.requests == []
    assert geo.status().metrics["blocked_policy"] == 1
    assert geo.status().calls_today == 0  # lượt giữ chỗ được trả lại


def test_blocked_suggest_keystrokes_do_not_grow_the_ledger(make, resolver):
    """Hồi quy: mỗi lần gõ một SĐT vào ô gợi ý từng thêm một dòng POLICY:CHAN vào nhật ký."""
    ledger = DecisionLedger()
    fake = FakeGoong()
    geo = make(fake, ledger=ledger)
    for i in range(20):
        geo.suggest(f"0900000{i:03d}")
    assert len(ledger) == 0
    assert geo.status().metrics["blocked_policy"] == 20
    assert fake.requests == []

    # ứng viên cho một sự vụ (gắn sự vụ) vẫn ghi dòng POLICY:CHAN khi bị chặn
    def block_all(_action):
        return PolicyVerdict(rule_id="POL-T", verdict=Verdict.CHAN, reason_vi="chặn để kiểm thử")

    text = "Kẹt ở thôn Mỹ Xuân, xã Hòa Thịnh, Đắk Lắk"
    make(fake, ledger=ledger, rules=(block_all,)).candidates_for_incident(locate(text, resolver), [text])
    assert [e.action for e in ledger][:1] == ["POLICY:CHAN"]


# ------------------------------------------------------------------ ứng viên cho sự vụ
def test_candidates_send_only_structured_tokens(make, resolver):
    fake = FakeGoong()
    geo = make(fake)
    loc = locate(MSG_PII, resolver)
    res = geo.candidates_for_incident(loc, [MSG_PII])
    sent = fake.sent_text
    for secret in ("Nguyễn", "Lan", "0900000123", "lan@example.com", "kẹt", "mái", "Cứu"):
        assert secret not in sent
    inputs = [r.url.params["input"] for r in fake.requests if r.url.path.endswith("autocomplete")]
    assert inputs == ["Mỹ Xuân, Hòa Thịnh, Đắk Lắk"]
    assert len(fake.requests) <= MAX_LIVE_CALLS_PER_REQUEST
    assert res.live_calls == len(fake.requests)
    top = res.items[0]
    assert top.source == "live"
    assert top.resolution == LocationResolution.THON_TO
    assert top.in_commune is True
    assert top.uncertainty_m == 1000
    assert top.distance_km is not None
    other = next(c for c in res.items if c.commune_new == "Phú Hòa 1")
    assert other.in_commune is False  # tên thôn trùng nhưng ở xã khác → cờ cảnh báo
    assert any(c.source == "local" and c.resolution == LocationResolution.XA for c in res.items)
    assert len(res.query_sha256) >= 2
    assert all(len(h) == 64 for h in res.query_sha256)


def test_full_name_after_hamlet_never_reaches_goong(make, resolver):
    """Hồi quy: "xóm Đồng Lê Văn Tám" từng gửi "Đồng Lê Văn Tám, Hòa Thịnh, Đắk Lắk" ra ngoài."""
    fake = FakeGoong()
    text = "Kẹt ở xóm Đồng Lê Văn Tám, xã Hòa Thịnh, Đắk Lắk"
    make(fake).candidates_for_incident(locate(text, resolver), [text])
    inputs = [r.url.params["input"] for r in fake.requests if r.url.path.endswith("autocomplete")]
    assert inputs
    assert all(i.startswith("Đồng, ") for i in inputs)
    for part in ("Lê", "Văn", "Tám"):
        assert part not in fake.sent_text


def _numbered_hamlets(request):
    """Goong giả trả nhiều thôn đánh số cùng xã: chỉ "Thôn 2" là đúng."""
    if request.url.path.endswith("autocomplete"):
        preds = [
            {
                "description": f"{main}, Hòa Thịnh, Đắk Lắk",
                "place_id": pid,
                "structured_formatting": {"main_text": main, "secondary_text": "Hòa Thịnh, Đắk Lắk"},
                "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
            }
            for main, pid in (
                ("Thôn 12", "pid-thon-12"),
                ("Thôn 22", "pid-thon-22"),
                ("Khu phố 2", "pid-kp-2"),
                ("Thôn 2", "pid-thon-2"),
            )
        ]
        return json_response({"status": "OK", "predictions": preds})
    if request.url.path.endswith("detail"):
        pid = request.url.params["place_id"]
        main = {"pid-thon-12": "Thôn 12", "pid-thon-22": "Thôn 22", "pid-kp-2": "Khu phố 2"}.get(
            pid, "Thôn 2"
        )
        return json_response(
            {
                "status": "OK",
                "result": {
                    "place_id": pid,
                    "formatted_address": f"{main}, Hòa Thịnh, Đắk Lắk",
                    "geometry": {"location": {"lat": 12.95, "lng": 109.24}},
                    "compound": {"commune": "Hòa Thịnh", "province": "Đắk Lắk"},
                    "name": main,
                    "types": ["administrative_area_level_2", "political"],
                },
            }
        )
    return None


@pytest.mark.parametrize("text", ["Nhà tui ở thôn 2 xã Hòa Thịnh", "thôn 2 hoa thinh, xã Hòa Thịnh"])
def test_numbered_hamlet_query_keeps_type_and_picks_exact_hamlet(make, resolver, text):
    fake = FakeGoong(_numbered_hamlets)
    res = make(fake).candidates_for_incident(locate(text, resolver), [text])
    inputs = [r.url.params["input"] for r in fake.requests if r.url.path.endswith("autocomplete")]
    details = [r.url.params["place_id"] for r in fake.requests if r.url.path.endswith("detail")]
    assert inputs[0] == "Thôn 2, Hòa Thịnh, Đắk Lắk"
    assert details == ["pid-thon-2"]  # không phải Thôn 12 / Thôn 22 / Khu phố 2
    live = [c for c in res.items if c.source == "live"]
    assert [c.label for c in live] == ["Thôn 2, Hòa Thịnh, Đắk Lắk"]


def test_out_of_area_results_are_dropped(make, resolver):
    def only_far(request):
        if request.url.path.endswith("autocomplete"):
            far = {
                "status": "OK",
                "predictions": [
                    {
                        "description": "Mỹ Xuân, Xã Khác, Đắk Lắk",
                        "place_id": "pid-ngoai-dia-ban",
                        "structured_formatting": {"main_text": "Mỹ Xuân"},
                        "compound": {"commune": "Xã Khác", "province": "Đắk Lắk"},
                    }
                ],
            }
            return json_response(far)
        return None

    geo = make(FakeGoong(only_far))
    res = geo.candidates_for_incident(locate(MSG_PII, resolver), [MSG_PII])
    assert all(c.source == "local" for c in res.items)
    assert geo.status().metrics["dropped_out_of_area"] >= 1


def test_at_most_four_live_calls_per_request(make, resolver):
    def elsewhere(request):  # mọi gợi ý đều ở xã khác → dịch vụ sẽ muốn thử thêm truy vấn
        if request.url.path.endswith("autocomplete"):
            preds = [
                {
                    "description": f"{request.url.params['input'].split(',')[0]}, Phú Hòa 1, Đắk Lắk",
                    "place_id": f"pid-xa-ben-canh-{i}",
                    "structured_formatting": {"main_text": request.url.params["input"].split(",")[0]},
                    "compound": {"commune": "Phú Hòa 1", "province": "Đắk Lắk"},
                }
                for i in range(3)
            ]
            return json_response({"status": "OK", "predictions": preds})
        if request.url.path.endswith("detail"):
            return json_response(
                {
                    "status": "OK",
                    "result": {
                        "formatted_address": "x, Phú Hòa 1, Đắk Lắk",
                        "geometry": {"location": {"lat": 13.04, "lng": 109.21}},
                        "compound": {"commune": "Phú Hòa 1", "province": "Đắk Lắk"},
                        "name": "x",
                    },
                }
            )
        return None

    fake = FakeGoong(elsewhere)
    text = "thôn Mỹ Xuân và xóm Phú Hữu, xã Hòa Thịnh, huyện Tây Hòa, Phú Yên ngập sâu"
    res = make(fake).candidates_for_incident(locate(text, resolver), [text])
    assert len(fake.requests) == MAX_LIVE_CALLS_PER_REQUEST
    assert res.live_calls == MAX_LIVE_CALLS_PER_REQUEST


def test_no_hamlet_means_no_live_call(make, resolver):
    text = "Hòa Thịnh, Tây Hòa, Phú Yên nước lên nhanh"
    fake = FakeGoong()
    res = make(fake).candidates_for_incident(locate(text, resolver), [text])
    assert fake.requests == []
    assert res.items
    assert "thôn" in (res.note_vi or "")


def test_reverse_geocode_needs_coordinate_opt_in(make, resolver):
    text = "nhà em ở 13.04661, 109.21672 thôn Mỹ Xuân xã Hòa Thịnh"
    loc = locate(text, resolver)
    assert loc.resolution == LocationResolution.TOA_DO
    fake = FakeGoong()
    make(fake).candidates_for_incident(loc, [text])
    assert all("latlng" not in r.url.params for r in fake.requests)
    fake = FakeGoong()
    res = make(fake, geo_allow_coords_online=True).candidates_for_incident(loc, [text])
    rev = [r for r in fake.requests if "latlng" in r.url.params]
    assert len(rev) == 1
    assert rev[0].url.params["latlng"] == "13.046600,109.216700"  # làm tròn 4 chữ số
    assert any(c.commune_new == "Phú Hòa 1" and c.in_commune is False for c in res.items)


# ------------------------------------------------------------------ hạn mức và ngắt mạch
def test_daily_budget_cap_and_vietnam_midnight_reset(make, wall):
    fake = FakeGoong()
    fake.remaining = 1001  # khóa chưa bị dùng ở nơi khác: chỉ trần của hệ thống tác dụng
    geo = make(fake, geo_daily_limit=2)
    assert geo.suggest("hoa thinh mot").live_used
    assert geo.suggest("hoa thinh hai").live_used
    third = geo.suggest("hoa thinh ba")
    assert not third.live_used
    assert "trần 2" in (third.note_vi or "")
    assert len(fake.requests) == 2
    st = geo.status()
    assert not st.active
    assert st.calls_today == 2
    wall.t = datetime(2026, 12, 10, 17, 1, tzinfo=UTC)  # 00:01 ngày 11/12 giờ Việt Nam
    assert geo.suggest("hoa thinh bon").live_used
    assert geo.status().calls_today == 1


def test_budget_respects_quota_header(make):
    fake = FakeGoong()
    fake.remaining = 201  # khóa đã bị dùng 799/1000 lượt ở nơi khác (công cụ khác, người khác)
    geo = make(fake, geo_daily_limit=800)
    assert geo.suggest("hoa thinh mot").live_used  # header báo còn 200 → khóa đã dùng 800 lượt
    assert not geo.suggest("hoa thinh hai").live_used
    assert len(fake.requests) == 1


def test_breaker_opens_after_consecutive_failures_then_recovers(make, wall):
    state = {"fail": True}

    def flaky(request):
        return httpx.Response(502, text="bad gateway") if state["fail"] else None

    fake = FakeGoong(flaky)
    geo = make(fake, geo_breaker_fails=3, geo_breaker_cooldown_s=300)
    for i in range(3):
        assert not geo.suggest(f"hoa thinh {i}").live_used
    assert len(fake.requests) == 3
    blocked = geo.suggest("hoa thinh 9")
    assert "Tạm ngừng" in (blocked.note_vi or "")
    assert len(fake.requests) == 3  # mạch đã ngắt: không gọi nữa
    st = geo.status()
    assert st.breaker_open_until is not None
    assert st.last_error == "HTTP_ERROR"
    assert not st.active
    wall.t += timedelta(seconds=301)
    state["fail"] = False
    assert geo.suggest("hoa thinh 10").live_used  # thử lại sau thời gian nghỉ
    assert geo.status().breaker_open_until is None


def test_invalid_key_opens_breaker_at_once_and_never_leaks(make):
    def bad_key(request):
        return json_response({"error": {"code": "API_KEY_INVALID", "message": "invalid"}}, 403)

    fake = FakeGoong(bad_key)
    geo = make(fake)
    r = geo.suggest("hoa thinh tay hoa")
    assert r.note_vi == "Khóa Goong không hợp lệ"
    st = geo.status()
    assert st.last_error == "API_KEY_INVALID"
    assert st.breaker_open_until is not None
    assert st.key_status == f"đã đặt ({len(FAKE_KEY)} ký tự)"
    assert FAKE_KEY not in str(st.to_dict())
    geo.suggest("hoa thinh khac")
    assert len(fake.requests) == 1


def test_timeout_is_reported_without_url(make):
    def slow(request):
        raise httpx.ReadTimeout("timeout", request=request)

    geo = make(FakeGoong(slow), geo_timeout_s=1.5)
    note = geo.suggest("hoa thinh tay hoa").note_vi or ""
    assert "1.5 giây" in note
    assert "goong.test" not in note
    assert FAKE_KEY not in note


# ------------------------------------------------------------------ hồi quy sau phản biện
@pytest.mark.parametrize("ref", ["goong:a.b.c.d", "goong:x/y/zzzz", "goong:%%%%%%", "goong:" + "a" * 600])
def test_malformed_place_ref_spends_nothing_and_never_trips_the_breaker(make, ref):
    fake = FakeGoong()
    geo = make(fake, geo_breaker_fails=3)
    for _ in range(5):
        assert geo.place(ref) is None
    st = geo.status()
    assert fake.requests == []
    assert st.calls_today == 0
    assert st.breaker_open_until is None
    assert st.active


def test_place_ids_goong_does_not_know_do_not_trip_the_breaker(make):
    """Goong trả lời bình thường ("không có mã này"): tốn lượt nhưng không phải lỗi dịch vụ."""

    def unknown(request):
        if request.url.path.endswith("detail"):
            return json_response({"status": "INVALID_REQUEST"})
        return None

    fake = FakeGoong(unknown)
    geo = make(fake, geo_breaker_fails=3)
    for i in range(5):
        with pytest.raises(GeoUnavailableError):
            geo.place(f"goong:pid-khong-co-{i}")
    st = geo.status()
    assert st.calls_today == 5
    assert st.breaker_open_until is None
    assert st.last_error == "INVALID_REQUEST"
    assert geo.suggest("hoa thinh tay hoa").live_used


def test_place_without_operator_uses_cache_only(make):
    fake = FakeGoong()
    geo = make(fake)
    with pytest.raises(GeoUnavailableError) as ei:
        geo.place("goong:pid-thon-my-xuan", live=False)
    assert "bàn trực" in ei.value.reason_vi
    assert fake.requests == []
    assert geo.place("goong:pid-thon-my-xuan") is not None  # người trực: gọi Goong, lưu bộ đệm
    cached = geo.place("goong:pid-thon-my-xuan", live=False)
    assert cached is not None
    assert cached.source == "cached"
    assert len(fake.requests) == 1


@pytest.mark.parametrize(
    "body",
    [{"status": "OK", "predictions": 5}, {"status": "OK", "predictions": {"a": 1}}, {"predictions": "x"}],
)
def test_malformed_goong_body_keeps_local_suggestions(make, body):
    fake = FakeGoong(lambda r: json_response(body) if r.url.path.endswith("autocomplete") else None)
    geo = make(fake)
    r = geo.suggest("hoa thinh")
    assert not r.live_used
    assert r.items  # danh bạ cục bộ vẫn trả
    assert r.note_vi == "Goong trả về dữ liệu không đọc được"
    st = geo.status()
    assert st.last_error == "BAD_RESPONSE"
    assert st.metrics["live_errors"] == 1


def test_unexpected_parse_error_is_contained(make, monkeypatch):
    from cuunan.geo.online import goong

    def boom(*_a, **_k):
        raise TypeError("'int' object is not iterable")

    monkeypatch.setattr(goong.GoongClient, "autocomplete", boom)
    geo = make(FakeGoong())
    r = geo.suggest("hoa thinh")
    assert r.items
    assert r.note_vi == "Goong trả về dữ liệu không đọc được"
    assert geo.status().last_error == "BAD_RESPONSE"


def test_yesterdays_key_quota_never_blocks_today(make, wall):
    """Hồi quy: sau nửa đêm, một lượt quá giờ từng chép lại Remaining=150 của hôm qua và khóa cả ngày."""
    state = {"timeout": False}

    def handler(request):
        if state["timeout"]:
            raise httpx.ReadTimeout("quá giờ", request=request)
        return json_response({"status": "OK", "predictions": []}, remaining=150)

    wall.t = datetime(2026, 12, 10, 16, 50, tzinfo=UTC)  # 23:50 giờ Việt Nam
    geo = make(FakeGoong(handler), geo_daily_limit=800)
    assert geo.suggest("hoa thinh mot").live_used  # khóa đã dùng 850/1000 hôm nay
    assert not geo.status().active
    wall.t += timedelta(hours=1)  # 00:50 hôm sau
    st = geo.status()
    assert st.active
    assert st.quota_remaining is None
    state["timeout"] = True
    assert not geo.suggest("hoa thinh hai").live_used
    state["timeout"] = False
    st = geo.status()
    assert st.active, st.reason_vi
    assert st.quota_remaining is None  # không lấy lại số của hôm qua


def test_key_quota_block_is_reprobed_once_after_a_while(make, wall):
    """Goong không công bố giờ đặt lại hạn mức: chặn chỉ theo header thì thử lại một lượt sau 15 phút."""
    fake = FakeGoong()
    fake.remaining = 151  # → header Remaining=150: khóa đã dùng 850/1000
    geo = make(fake, geo_daily_limit=800)
    assert geo.suggest("hoa thinh mot").live_used
    blocked = geo.suggest("hoa thinh hai")
    assert not blocked.live_used
    assert "Khóa Goong báo đã dùng 850/1000" in (blocked.note_vi or "")
    wall.t += timedelta(minutes=16)
    assert geo.status().active
    fake.remaining = 1001  # Goong đã đặt lại hạn mức
    assert geo.suggest("hoa thinh ba").live_used  # lượt thử lại làm mới header
    assert geo.suggest("hoa thinh bon").live_used
    assert len(fake.requests) == 3


def test_reprobe_lets_only_one_call_through(make, wall):
    fake = FakeGoong()
    fake.remaining = 151
    geo = make(fake, geo_daily_limit=800)
    geo.suggest("hoa thinh mot")
    wall.t += timedelta(minutes=16)
    results = [geo.suggest(f"hoa thinh {i}").live_used for i in range(2, 6)]
    assert results == [True, False, False, False]  # header vẫn báo hết: chờ thêm một khoảng nữa
    assert len(fake.requests) == 2


def test_parallel_requests_never_exceed_the_daily_cap(make):
    """Hồi quy: kiểm trần và giữ chỗ từng nằm ở hai khối khóa khác nhau, POL-007 chen giữa."""
    import threading
    import time

    def slow_rule(_action) -> None:  # luật không áp dụng, chỉ làm chậm
        time.sleep(0.005)  # nới rộng khe giữa kiểm trần và giữ chỗ (trước đây 40/40 lượt lọt)

    fake = FakeGoong()
    fake.remaining = 100_000
    geo = make(fake, geo_daily_limit=5, rules=(slow_rule,))
    barrier = threading.Barrier(40)

    def work(i):
        barrier.wait()
        geo.suggest(f"hoa thinh {i:02d}")

    threads = [threading.Thread(target=work, args=(i,)) for i in range(40)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(fake.requests) == 5
    assert geo.status().calls_today == 5


def test_breaker_message_is_relative_to_now(make, wall):
    fake = FakeGoong(lambda r: httpx.Response(502, text="bad gateway"))
    geo = make(fake, geo_breaker_fails=3, geo_breaker_cooldown_s=300)
    for i in range(3):
        geo.suggest(f"hoa thinh {i}")
    note = geo.suggest("hoa thinh 9").note_vi or ""
    assert "thêm khoảng 5 phút (theo đồng hồ thực)" in note
    wall.t += timedelta(seconds=170)
    assert "thêm khoảng 3 phút" in (geo.suggest("hoa thinh 10").note_vi or "")
