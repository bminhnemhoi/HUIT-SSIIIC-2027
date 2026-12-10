import pytest

from cuunan.config import LlmProvider, OperatingMode
from cuunan.domain.enums import Channel, Hazard, Priority, ResultSource, Vulnerable, WaterTrend
from cuunan.domain.models import RawMessage
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields
from cuunan.extraction import llm as llm_mod
from cuunan.fusion import new_incident
from cuunan.geo import AdminResolver
from cuunan.triage import triage
from tests.conftest import T0

RESOLVER = AdminResolver(["Đắk Lắk"])


class FakeLlm:
    provider = "ollama"

    def __init__(self, fields=None, fail=False):
        self.calls = 0
        self.fields = fields
        self.fail = fail

    def model_for(self, large):
        return "fake-small"

    def extract(self, text, *, large=False):
        self.calls += 1
        if self.fail:
            raise LlmError("down")
        return self.fields


FIELDS = LlmFields(
    reporter_is_victim=False,
    people_count=4,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="xa Hoa Thinh huyen Tay Hoa Phu Yen",
    confidence=0.8,
)


def _msg(text="Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, co em be 2 thang"):
    return RawMessage(channel=Channel.ZALO, received_at=T0, text=text)


def test_live_then_cached(settings, tmp_path):
    llm = FakeLlm(FIELDS)
    svc = ExtractionService(settings, RESOLVER, llm, JsonCache(tmp_path / "c.json"))
    first = svc.extract(_msg()).request
    second = svc.extract(_msg()).request
    assert first.source == ResultSource.LIVE
    assert second.source == ResultSource.CACHED
    assert llm.calls == 1
    assert first.location.commune_name == "Xã Hòa Thịnh"


def test_rules_safety_net_adds_newborn_llm_missed(settings, tmp_path):
    svc = ExtractionService(settings, RESOLVER, FakeLlm(FIELDS), JsonCache(None))
    req = svc.extract(_msg()).request
    assert Vulnerable.TRE_SO_SINH in req.vulnerable
    assert Vulnerable.NGUOI_GIA in req.vulnerable


def test_llm_failure_falls_back_to_rules(settings):
    out = ExtractionService(settings, RESOLVER, FakeLlm(fail=True), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert out.llm_error


def test_cloud_llm_not_called_offline(settings):
    llm = FakeLlm(FIELDS)
    llm.provider = "anthropic"
    s = settings.model_copy(update={"mode": OperatingMode.OFFLINE, "llm_provider": LlmProvider.ANTHROPIC})
    out = ExtractionService(s, RESOLVER, llm, JsonCache(None)).extract(_msg())
    assert llm.calls == 0
    assert out.request.source == ResultSource.RULES


def test_cloud_llm_used_online_after_policy(settings):
    llm = FakeLlm(FIELDS)
    llm.provider = "anthropic"
    s = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    out = ExtractionService(s, RESOLVER, llm, JsonCache(None)).extract(
        _msg("goi [SĐT] nha o Hoa Thinh Tay Hoa")
    )
    assert llm.calls == 1
    assert out.request.source == ResultSource.LIVE


# --- F07 T003 (AC-F07-06): khóa bộ đệm đổi theo nội dung lời nhắc và lược đồ, không chỉ theo số phiên bản.
# Ai sửa SYSTEM_PROMPT hoặc LlmFields thì phải nâng PROMPT_VERSION và ghim dấu vân tay mới vào bảng dưới,
# nếu không kiểm thử ghim đỏ. Nhờ vậy bộ đệm S1 cũ không bị trả với nhãn ``cached`` cho lời nhắc mới.
PINNED_PROMPT_FINGERPRINTS = {"extract-v2": "b9bafe20ddc3e478"}


def test_cache_key_changes_with_prompt_or_schema(monkeypatch):
    base = JsonCache.key("ollama", "m", "nuoc len")
    assert JsonCache.key("ollama", "m", "nuoc len") == base  # ổn định giữa các lần gọi

    monkeypatch.setattr(llm_mod, "SYSTEM_PROMPT", llm_mod.SYSTEM_PROMPT + "\n- thêm một dòng.")
    assert JsonCache.key("ollama", "m", "nuoc len") != base  # sửa lời nhắc, quên nâng số: khóa vẫn đổi
    monkeypatch.undo()

    class WiderFields(LlmFields):
        rescue_eta_min: int | None = None

    monkeypatch.setattr(llm_mod, "LlmFields", WiderFields)
    assert JsonCache.key("ollama", "m", "nuoc len") != base  # sửa lược đồ: khóa đổi
    monkeypatch.undo()
    assert JsonCache.key("ollama", "m", "nuoc len") == base


def test_prompt_fingerprint_pinned():
    assert llm_mod.PROMPT_VERSION in PINNED_PROMPT_FINGERPRINTS, (
        "PROMPT_VERSION mới: ghim dấu vân tay mới vào PINNED_PROMPT_FINGERPRINTS rồi làm nóng lại bộ đệm S1"
    )
    assert llm_mod.prompt_fingerprint() == PINNED_PROMPT_FINGERPRINTS[llm_mod.PROMPT_VERSION], (
        "SYSTEM_PROMPT hoặc LlmFields đã đổi: nâng PROMPT_VERSION, ghim dấu vân tay mới, làm nóng lại bộ đệm S1"
    )


def test_old_cache_entry_not_served_after_prompt_change(settings, tmp_path, monkeypatch):
    """Bộ đệm làm nóng với lời nhắc cũ không được trả nhãn ``cached`` cho lời nhắc mới (AC-F07-06)."""
    path = tmp_path / "c.json"
    ExtractionService(settings, RESOLVER, FakeLlm(FIELDS), JsonCache(path)).extract(_msg())
    monkeypatch.setattr(llm_mod, "SYSTEM_PROMPT", llm_mod.SYSTEM_PROMPT + " ")
    llm = FakeLlm(FIELDS)
    out = ExtractionService(settings, RESOLVER, llm, JsonCache(path)).extract(_msg())
    assert out.request.source == ResultSource.LIVE
    assert llm.calls == 1


def test_empty_cache_with_path_is_kept_and_persisted(settings, tmp_path):
    """Bộ đệm rỗng (len 0) vẫn là bộ đệm của dịch vụ: làm nóng S1 từ đầu phải ghi ra tệp (F07 T010)."""
    path = tmp_path / "cache" / "llm_cache.json"
    cache = JsonCache(path)
    assert len(cache) == 0
    ExtractionService(settings, RESOLVER, FakeLlm(FIELDS), cache).extract(_msg())
    assert len(cache) == 1
    assert path.exists()


# --- F07 T014 (AC-F07-11): mô hình một mình không làm mất P1 (AG2, AG4). Cờ hay xu hướng làm GIẢM mức chỉ có hiệu
# lực khi bộ quy tắc cũng thấy; số người trống thì lấy số của quy tắc. Bất đồng được trả về để ghi nhật ký.
LIFE_TEXT = "ba noi toi o thon Phu Thu xa Hoa Dong bi ket tren mai, nuoc dang len"
LIFE_TEXT_4 = LIFE_TEXT + ", ca nha 4 nguoi"
FAITHFUL = LlmFields(
    reporter_is_victim=False,
    people_count=None,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.MAC_KET, Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="thon Phu Thu xa Hoa Dong",
    confidence=0.9,
)


@pytest.mark.parametrize(
    ("text", "override", "field", "expected"),
    [
        (LIFE_TEXT, {"says_already_safe": True}, "says_already_safe", False),
        (LIFE_TEXT, {"is_reshare": True}, "is_reshare", False),
        (LIFE_TEXT, {"water_trend": WaterTrend.DANG_RUT}, "water_trend", WaterTrend.DANG_LEN),
        (LIFE_TEXT, {"water_trend": WaterTrend.KHONG_RO}, "water_trend", WaterTrend.DANG_LEN),
        (LIFE_TEXT_4, {"people_count": None}, "people_count", 4),
    ],
    ids=["da-an-toan", "chia-se-lai", "nuoc-rut", "nuoc-khong-ro", "so-nguoi-trong"],
)
def test_llm_cannot_downgrade_life_case(settings, text, override, field, expected):
    llm = FakeLlm(FAITHFUL.model_copy(update=override))
    out = ExtractionService(settings, RESOLVER, llm, JsonCache(None)).extract(_msg(text))
    req = out.request
    assert req.source == ResultSource.LIVE
    assert getattr(req, field) == expected
    assert field in out.disagreements
    decision = triage(
        new_incident(req), T0, abstain_below_confidence=settings.abstain_below_extraction_confidence
    )
    assert decision.category == Priority.P1, decision.rationale_vi
    assert any(h.startswith("R_TINH_MANG_") for h in decision.rule_hits)


def test_llm_may_still_raise_danger_rules_missed(settings):
    """Hợp nhất theo chiều an toàn không cấm mô hình THÊM nguy hiểm: nước đang lên mà quy tắc không thấy vẫn giữ."""
    fields = FAITHFUL.model_copy(update={"people_count": 6, "water_trend": WaterTrend.DANG_LEN})
    out = ExtractionService(settings, RESOLVER, FakeLlm(fields), JsonCache(None)).extract(
        _msg("ba noi toi o thon Phu Thu xa Hoa Dong bi ket tren mai")
    )
    assert out.request.water_trend == WaterTrend.DANG_LEN
    assert out.request.people_count == 6
    assert "water_trend" not in out.disagreements


def test_people_count_disagreement_takes_the_larger(settings):
    fields = FAITHFUL.model_copy(update={"people_count": 2})
    out = ExtractionService(settings, RESOLVER, FakeLlm(fields), JsonCache(None)).extract(_msg(LIFE_TEXT_4))
    assert out.request.people_count == 4
    assert "people_count" in out.disagreements


def test_faithful_model_has_no_disagreement(settings):
    out = ExtractionService(settings, RESOLVER, FakeLlm(FAITHFUL), JsonCache(None)).extract(_msg(LIFE_TEXT))
    assert out.disagreements == ()
