from cuunan.config import LlmProvider, OperatingMode
from cuunan.domain.enums import Channel, Hazard, ResultSource, Vulnerable, WaterTrend
from cuunan.domain.models import RawMessage
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields
from cuunan.geo import AdminResolver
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
