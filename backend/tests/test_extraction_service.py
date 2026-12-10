import httpx
import pytest

from cuunan.config import LlmProvider, OperatingMode
from cuunan.domain.enums import Channel, Hazard, ResultSource, Vulnerable, WaterTrend
from cuunan.domain.models import RawMessage
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields, OllamaClient
from cuunan.geo import AdminResolver
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from cuunan.service import CommandCenter
from tests.conftest import T0

RESOLVER = AdminResolver(["Đắk Lắk"])


class FakeLlm:
    provider = "ollama"
    cloud = False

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


# ------------------------------------------------------------------ Ollama chạy trên đám mây
# Ollama còn chạy được mô hình trên máy chủ của Ollama (tên mang nhãn "cloud") hoặc ở máy khác: văn bản rời
# khỏi máy demo, nên phải bị chặn ở OFFLINE và qua POL-003 như mọi LLM đám mây (bất biến 6, 7).


@pytest.mark.parametrize(
    ("url", "model"),
    [
        ("http://127.0.0.1:11434", "gemma4:31b-cloud"),
        ("http://127.0.0.1:11434", "deepseek-v4.1-flash:cloud"),
        ("http://localhost:11434", "GPT-OSS:120B-CLOUD"),
        ("http://localhost:11434", "kimi-k2-cloud"),
        ("https://ollama.com", "gpt-oss:120b"),
        ("http://gpu.example.com:11434", "qwen3:1.7b"),
        ("http://203.0.113.7:11434", "qwen3:1.7b"),
        ("http://192.168.1.20:11434", "qwen3:1.7b"),  # máy khác trong mạng hội trường vẫn là rời máy
        ("http://gpu-box:11434", "qwen3:1.7b"),  # cùng máy đó nhưng gọi bằng tên một nhãn: vẫn rời máy
        ("http://ollama-gpu:11434", "qwen3:1.7b"),
        ("127.0.0.1:11434", "qwen3:1.7b"),  # thiếu http://: không rõ máy nào, coi như rời máy
        ("http://h:abc", "qwen3:1.7b"),  # URL hỏng không làm hỏng lúc khởi động
    ],
)
def test_ollama_cloud_model_or_other_host_counts_as_cloud(url, model):
    assert OllamaClient(url, model).cloud is True


@pytest.mark.parametrize(
    ("url", "model"),
    [
        ("http://127.0.0.1:11434", "qwen3:1.7b"),
        ("http://localhost:11434", "gemma4:e4b"),
        ("http://[::1]:11434", "gemma4:e4b"),
        ("http://host.docker.internal:11434", "qwen3:1.7b"),  # compose: Ollama trên chính máy demo
        ("http://ollama:11434", "qwen3:1.7b"),  # compose, profile ollama: container cùng máy
        ("http://0.0.0.0:11434", "qwen3:1.7b"),
    ],
)
def test_ollama_on_this_machine_is_local(url, model):
    assert OllamaClient(url, model).cloud is False


def test_ollama_cloud_model_not_called_offline(settings):
    llm = FakeLlm(FIELDS)
    llm.cloud = True
    out = ExtractionService(settings, RESOLVER, llm, JsonCache(None)).extract(_msg())
    assert llm.calls == 0
    assert out.request.source == ResultSource.RULES
    assert out.llm_error is not None
    assert "offline" in out.llm_error


def test_ollama_cloud_model_goes_through_pol_003_online(settings):
    llm = FakeLlm(FIELDS)
    llm.cloud = True
    ledger = DecisionLedger()
    s = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    svc = ExtractionService(s, RESOLVER, llm, JsonCache(None), PolicyEngine(ledger))
    leaked = svc.extract(_msg("goi 0900000123 nha o Hoa Thinh Tay Hoa"))  # SĐT lọt bộ che
    assert llm.calls == 0
    assert leaked.request.source == ResultSource.RULES
    assert [e.action for e in ledger] == ["POLICY:CHAN"]
    masked = svc.extract(_msg("goi [SĐT] nha o Hoa Thinh Tay Hoa"))
    assert llm.calls == 1
    assert masked.request.source == ResultSource.LIVE


class _OllamaReply:
    def raise_for_status(self):
        return None

    def json(self):
        return {"message": {"content": FIELDS.model_dump_json()}}


@pytest.mark.parametrize(("model", "called"), [("gemma4:31b-cloud", False), ("qwen3:1.7b", True)])
def test_configured_ollama_cloud_model_is_never_called_offline(settings, monkeypatch, model, called):
    """Đầu–cuối qua cấu hình: đặt CUUNAN_OLLAMA_MODEL là mô hình :cloud thì OFFLINE không gửi gì ra ngoài."""
    posts: list[str] = []

    def fake_post(url, **kwargs):
        posts.append(kwargs["json"]["model"])
        return _OllamaReply()

    monkeypatch.setattr(httpx, "post", fake_post)
    s = settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA, "ollama_model": model})
    center = CommandCenter(s)
    center.ingest("Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, co em be 2 thang", Channel.WEB)
    extract = next(e for e in center.ledger if e.action == "EXTRACT")
    assert posts == ([model] if called else [])
    assert extract.payload["source"] == ("live" if called else "rules")


def _safe_llm(text):
    fields = FIELDS.model_copy(
        update={"says_already_safe": True, "hazards": [Hazard.MAC_KET, Hazard.NUOC_DANG]}
    )
    return fields, _msg(text)


def test_llm_safe_flag_is_dropped_when_danger_follows_the_safe_clause(settings):
    fields, msg = _safe_llm("Mẹ tôi đã được cứu rồi. Bố tôi vẫn kẹt trên mái, xã Hòa Thịnh")
    req = ExtractionService(settings, RESOLVER, FakeLlm(fields), JsonCache(None)).extract(msg).request
    assert not req.says_already_safe
    assert req.partly_safe


def test_llm_safe_flag_is_kept_but_marked_when_danger_comes_before_it(settings):
    fields, msg = _safe_llm("Nhà tôi kẹt trên mái nhưng giờ đã an toàn rồi, xã Hòa Thịnh")
    req = ExtractionService(settings, RESOLVER, FakeLlm(fields), JsonCache(None)).extract(msg).request
    assert req.says_already_safe
    assert req.partly_safe
