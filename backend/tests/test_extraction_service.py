import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import LlmProvider, OperatingMode
from cuunan.domain.enums import Channel, Hazard, Priority, ResultSource, Vulnerable, WaterTrend
from cuunan.domain.models import RawMessage
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields, OllamaClient
from cuunan.extraction import llm as llm_mod
from cuunan.fusion import new_incident
from cuunan.geo import AdminResolver
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from cuunan.service import CommandCenter
from cuunan.triage import triage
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


def test_unexpected_client_error_still_falls_back_to_rules(settings):
    """Lỗi máy khách không tự đổi thành LlmError (AttributeError của phản hồi lạ) không được làm mất tin."""

    class Broken(FakeLlm):
        def extract(self, text, *, large=False):
            self.calls += 1
            raise AttributeError("'str' object has no attribute 'get'")

    llm = Broken(FIELDS)
    out = ExtractionService(settings, RESOLVER, llm, JsonCache(None)).extract(_msg())
    assert llm.calls == 1
    assert out.request.source == ResultSource.RULES
    assert out.llm_error == "ollama: AttributeError"  # chỉ loại lỗi, không chép thông điệp


def test_cloud_llm_not_called_offline(settings):
    llm = FakeLlm(FIELDS)
    llm.provider = "anthropic"
    llm.cloud = True  # cục bộ hay không theo chính client (F07 T029), như AnthropicClient thật
    s = settings.model_copy(update={"mode": OperatingMode.OFFLINE, "llm_provider": LlmProvider.ANTHROPIC})
    out = ExtractionService(s, RESOLVER, llm, JsonCache(None)).extract(_msg())
    assert llm.calls == 0
    assert out.request.source == ResultSource.RULES


def test_cloud_llm_used_online_after_policy(settings):
    llm = FakeLlm(FIELDS)
    llm.provider = "anthropic"
    llm.cloud = True
    s = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    out = ExtractionService(s, RESOLVER, llm, JsonCache(None)).extract(
        _msg("goi [SĐT] nha o Hoa Thinh Tay Hoa")
    )
    assert llm.calls == 1
    assert out.request.source == ResultSource.LIVE


# --- F06 T018 (AC-F06-13): bản gửi tới mô hình đám mây không còn tên người, RawMessage không đổi.
@pytest.mark.parametrize(("provider", "cloud"), [("anthropic", True), ("ollama", True)])
def test_cloud_payload_has_no_names(settings, provider, cloud):
    seen: list[str] = []

    class CapturingLlm(FakeLlm):
        def extract(self, text, *, large=False):
            seen.append(text)
            return super().extract(text, large=large)

    llm = CapturingLlm(FIELDS)
    llm.provider = provider
    llm.cloud = cloud
    s = settings.model_copy(update={"mode": OperatingMode.ONLINE})
    original = "nha bà Lan va anh Tuấn o xa Hoa Thinh, co bà ngoại 80t, chi H. goi [SĐT]"
    msg = _msg(original)
    out = ExtractionService(s, RESOLVER, llm, JsonCache(None)).extract(msg)
    assert out.request.source == ResultSource.LIVE
    assert len(seen) == 1
    assert "Lan" not in seen[0]
    assert "Tuấn" not in seen[0]
    assert "H." not in seen[0]
    assert "[TÊN]" in seen[0]
    assert "bà ngoại" in seen[0]
    assert msg.text == original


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
def test_ollama_on_this_machine_is_local(url, model, monkeypatch):
    # Tên và máy cho biết "có thể cục bộ"; Ollama xác nhận mô hình chạy ở đây (rà #91). Không kết nối thật: kiểm thử
    # không được rời máy (bất biến 7), mà host.docker.internal, ollama chỉ là máy này khi chạy trong compose.
    monkeypatch.setattr(llm_mod.httpx, "post", _show({"details": {"family": "qwen3"}}))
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
        if url.endswith("/api/chat"):  # /api/show chỉ hỏi mô hình chạy ở đâu, không mang văn bản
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


TRAPPED_WRITER = "Tôi bị kẹt trên mái nhà, nước lên tới cổ, giờ đã an toàn rồi, xã Hòa Thịnh, Phú Yên"


@pytest.mark.parametrize("victim", [None, False], ids=["mo-hinh-khong-ro", "mo-hinh-nguoi-than"])
def test_model_cannot_keep_a_trapped_writers_safe_flag_by_changing_who_writes(settings, victim):
    """Quy tắc đọc người viết là nạn nhân đang kẹt ("Tôi bị kẹt…"): chỉ quy tắc thì bỏ cờ "đã an toàn" và giữ P1. Mô hình
    trả reporter_is_victim là null hay false từng giữ lại cờ đó (CHO_NGUOI_DUYET), mà với null thì không ghi bất đồng."""
    rules_only = ExtractionService(settings, RESOLVER).extract(_msg(TRAPPED_WRITER)).request
    assert not rules_only.says_already_safe
    fields = FAITHFUL.model_copy(update={"reporter_is_victim": victim, "says_already_safe": True})
    out = ExtractionService(settings, RESOLVER, FakeLlm(fields), JsonCache(None)).extract(
        _msg(TRAPPED_WRITER)
    )
    assert out.request.source == ResultSource.LIVE
    assert not out.request.says_already_safe
    assert out.request.partly_safe  # "đã an toàn" vẫn được đánh dấu cho người trực đọc
    assert "reporter_is_victim" in out.disagreements
    decision = triage(
        new_incident(out.request), T0, abstain_below_confidence=settings.abstain_below_extraction_confidence
    )
    assert decision.category == Priority.P1, decision.rationale_vi


def test_extract_ledger_entry_lists_disagreements_without_message_text(settings):
    """F07 T018: bản ghi EXTRACT nêu tên trường mô hình và quy tắc bất đồng, để người duyệt thấy; không chép văn bản."""
    llm = FakeLlm(FAITHFUL.model_copy(update={"says_already_safe": True, "water_trend": WaterTrend.DANG_RUT}))
    center = CommandCenter(settings, client=llm)
    r = center.ingest(LIFE_TEXT, Channel.ZALO)
    assert llm.calls == 1
    assert r.priority == "P1"
    extract = next(e for e in center.ledger if e.action == "EXTRACT")
    assert extract.payload["source"] == "live"
    assert extract.payload["disagreements"] == ["says_already_safe", "water_trend"]
    assert "Phu Thu" not in str(extract.payload)
    plain = CommandCenter(settings, use_configured_client=False)
    plain.ingest(LIFE_TEXT, Channel.ZALO)
    assert next(e for e in plain.ledger if e.action == "EXTRACT").payload["disagreements"] == []


class _TruncatedReply:
    """Ollama trả JSON cụt: thông điệp lỗi của pydantic chép lại một đoạn đầu ra, có tên người trong tin."""

    def raise_for_status(self):
        return None

    def json(self):
        return {"message": {"content": '{"reporter_is_victim": true, "ghi_chu": "ba Nguyen Thi Lan 85 tuoi'}}


def test_llm_error_in_the_ledger_names_the_error_kind_not_the_model_output(settings, monkeypatch):
    monkeypatch.setattr(httpx, "post", lambda url, **kwargs: _TruncatedReply())
    s = settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA, "ollama_model": "qwen3:1.7b"})
    center = CommandCenter(s)
    center.ingest("Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, co em be 2 thang", Channel.WEB)
    extract = next(e for e in center.ledger if e.action == "EXTRACT")
    assert extract.payload["source"] == "rules"
    assert extract.payload["llm_error"] == "ollama: ValidationError (1 lỗi)"
    assert "Nguyen" not in str(extract.payload)
    assert center.ledger.verify()


class _CloudSpy(FakeLlm):
    provider = "anthropic"
    cloud = True

    def __init__(self):
        super().__init__(FIELDS)
        self.seen: list[str] = []

    def extract(self, text, *, large=False):
        self.seen.append(text)
        return super().extract(text, large=large)


@pytest.mark.parametrize(
    "raw", ["0900 - 000 - 125", "0900  000 126", "0257 3823 456", "+84 (0) 900 000 123", "0900/000/127"]
)
def test_online_cloud_call_never_sees_a_raw_phone(settings, raw):
    """ONLINE, LLM đám mây: số dạng lạ từng tới mô hình nguyên văn và không thành contact_ref. Nay cổng tiếp nhận che
    và giữ số để gọi lại; dạng cổng không nhận ("0900/000/127") thì POL-003 chặn, tin đi bằng bộ quy tắc."""
    spy = _CloudSpy()
    center = CommandCenter(
        settings.model_copy(update={"mode": OperatingMode.ONLINE, "contact_key": SecretStr("test-key")}),
        client=spy,
    )
    r = center.ingest(f"Nhà bà Lan thôn Mỹ Xuân xã Hòa Thịnh kẹt trên mái, nước lên, gọi {raw}", Channel.ZALO)
    assert all(not any(ch.isdigit() for ch in t) for t in spy.seen), spy.seen
    if raw == "0900/000/127":
        assert spy.seen == []
        assert any(e.action == "POLICY:CHAN" for e in center.ledger)
    else:
        assert len(spy.seen) == 1
        assert center.store.messages[r.msg_id].contact_ref is not None


@pytest.mark.parametrize("model", ["gemma4:31b-cloud", "deepseek-v4.1-flash:cloud", "glm-4.6:cloud"])
def test_cloud_suffixed_local_model_treated_as_cloud(settings, monkeypatch, model):
    """AC-F18-17 (F18 T032): Ollama trên chính máy này nhưng tên mô hình mang hậu tố đám mây là mô hình đám mây.

    OFFLINE: không gửi gì, kết quả nhãn ``rules``. ONLINE: đi qua POL-003 như mọi mô hình đám mây; văn còn số dạng
    cổng tiếp nhận không che bị chặn (``POLICY:CHAN``, không gửi), văn sạch được gửi đúng một lần với nhãn ``live``.
    """
    posts: list[str] = []

    def fake_post(url, **kwargs):
        posts.append(kwargs["json"]["messages"][-1]["content"])
        return _OllamaReply()

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaClient("http://localhost:11434", model)
    assert client.cloud is True

    offline = CommandCenter(settings.model_copy(update={"mode": OperatingMode.OFFLINE}), client=client)
    r = offline.ingest("Nhà thôn Mỹ Xuân xã Hòa Thịnh kẹt trên mái, nước lên", Channel.ZALO)
    assert posts == []
    assert _extract_source(offline, r.msg_id) == ResultSource.RULES.value

    online = CommandCenter(settings.model_copy(update={"mode": OperatingMode.ONLINE}), client=client)
    online.ingest("Nhà thôn Mỹ Xuân xã Hòa Thịnh kẹt trên mái, gọi 0900/000/127", Channel.ZALO)
    assert posts == []  # POL-003 chặn trước khi tới mạng
    assert [e.payload["requested"] for e in online.ledger if e.action == "POLICY:CHAN"] == ["GOI_LLM_DAM_MAY"]
    r = online.ingest("Nhà thôn Phú Thứ xã Hòa Đồng kẹt trên mái, nước lên nhanh", Channel.ZALO)
    assert len(posts) == 1
    assert _extract_source(online, r.msg_id) == ResultSource.LIVE.value


def _extract_source(center: CommandCenter, msg_id: str) -> str:
    return next(
        e.payload["source"] for e in center.ledger if e.action == "EXTRACT" and e.payload["msg_id"] == msg_id
    )


# ------------------------------------------------------------------ rà #91: bí danh của mô hình đám mây (POL-003)
def _show(payload, status=200, calls=None):
    def post(url, json=None, timeout=None, **kw):
        assert url.endswith("/api/show")
        if calls is not None:
            calls.append(json)
        return httpx.Response(status, json=payload, request=httpx.Request("POST", url))

    return post


@pytest.mark.parametrize(
    "payload",
    [
        {"remote_host": "https://ollama.com:443", "remote_model": "gpt-oss:120b"},
        {"remote_model": "gpt-oss:120b"},
        {"remote_host": "https://ollama.com:443"},
    ],
)
def test_ollama_alias_of_a_cloud_model_counts_as_cloud(monkeypatch, payload):
    """``ollama cp gpt-oss:120b-cloud mo-hinh-cua-em`` tạo một tên trông như mô hình cục bộ, nhưng Ollama vẫn gửi văn bản
    lên máy chủ của nó. Tên không nói được điều đó; ``/api/show`` thì có (``remote_host``, ``remote_model``)."""
    monkeypatch.setattr(llm_mod.httpx, "post", _show(payload))
    assert OllamaClient("http://localhost:11434", "mo-hinh-cua-em").cloud is True


def test_a_model_ollama_runs_here_is_local_and_asked_once(monkeypatch):
    calls: list = []
    monkeypatch.setattr(
        llm_mod.httpx, "post", _show({"details": {"family": "qwen3"}, "model_info": {}}, calls=calls)
    )
    client = OllamaClient("http://localhost:11434", "qwen3:1.7b")
    assert client.cloud is False
    assert client.cloud is False
    assert calls == [{"model": "qwen3:1.7b"}]


def test_ollama_not_running_is_not_cloud_and_is_asked_again(monkeypatch):
    """Không kết nối được tới Ollama trên máy này: không văn bản nào rời máy (lời gọi trích xuất cũng hỏng), nên không
    coi là đám mây; hỏi lại sau vài giây vì Ollama có thể vừa bật."""
    calls: list = []

    def refused(url, json=None, timeout=None, **kw):
        calls.append(url)
        raise httpx.ConnectError("refused", request=httpx.Request("POST", url))

    monkeypatch.setattr(llm_mod.httpx, "post", refused)
    client = OllamaClient("http://localhost:11434", "qwen3:1.7b")
    assert client.cloud is False
    assert client.cloud is False
    assert (
        len(calls) == 1
    )  # nhớ vài giây (UNREACHABLE_RECHECK_S); hỏi lại sau đó: tests/test_ollama_down_probe.py


@pytest.mark.parametrize(
    "post",
    [
        _show({"error": "lỗi máy chủ"}, status=500),
        _show(["không phải một đối tượng"]),
        lambda url, **kw: (_ for _ in ()).throw(
            httpx.ReadTimeout("chậm", request=httpx.Request("POST", url))
        ),
    ],
    ids=["500", "sai-dang", "qua-gio"],
)
def test_an_unclear_answer_from_ollama_counts_as_cloud(monkeypatch, post):
    """Ollama trả lời nhưng không rõ mô hình chạy ở đâu: đóng khi lỗi, coi như đám mây (OFFLINE không gọi, chế độ khác
    qua POL-003)."""
    monkeypatch.setattr(llm_mod.httpx, "post", post)
    assert OllamaClient("http://localhost:11434", "qwen3:1.7b").cloud is True


def test_model_not_pulled_is_not_cloud(monkeypatch):
    monkeypatch.setattr(llm_mod.httpx, "post", _show({"error": "model not found"}, status=404))
    assert OllamaClient("http://localhost:11434", "chua-tai").cloud is False


def test_report_writer_uses_the_same_check(monkeypatch):
    from cuunan.reports.rewrite import OllamaWriter

    monkeypatch.setattr(llm_mod.httpx, "post", _show({"remote_model": "gpt-oss:120b"}))
    assert OllamaWriter("http://localhost:11434", "mo-hinh-cua-em").cloud is True


# --- F07 T040 (AC-F07-21, AC-F07-22): giá trị chỉ do mô hình và đoạn địa chỉ phải có căn cứ trong tin --------------------
ADULTS = "nha co 3 nguoi lon, nuoc len toi dau goi"
INVENTED = LlmFields(
    reporter_is_victim=True,
    people_count=3,
    vulnerable=[Vulnerable.TRE_SO_SINH],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text=None,
    confidence=0.9,
)


def _center_with(settings, fields) -> CommandCenter:
    return CommandCenter(settings, client=FakeLlm(fields))


def test_model_only_value_flagged(settings):
    """Mô hình gắn "trẻ sơ sinh" cho tin chỉ có người lớn: giá trị được giữ nhưng bị đánh dấu, và mỗi trường có nguồn."""
    out = ExtractionService(settings, RESOLVER, FakeLlm(INVENTED), JsonCache(None)).extract(_msg(ADULTS))
    assert Vulnerable.TRE_SO_SINH in out.request.vulnerable
    assert out.model_only == ("vulnerable:tre_so_sinh",)
    assert out.provenance["vulnerable"] == "mo_hinh"
    assert out.provenance["hazards"] == "ca_hai"
    assert out.provenance["says_already_safe"] == "ca_hai"


@pytest.mark.parametrize(
    "text",
    [
        "nha co 2 be duoi 1 tuoi, nuoc len toi dau goi",
        "vợ em mới đẻ, nước lên tới đầu gối",
        "can sua bim gap, nuoc len toi dau goi",
        "we have a 6 months old, water rising",
    ],
)
def test_loose_wording_is_enough_ground(settings, text):
    """Luật có thể không nhận ra cách nói này, nhưng tin có nhắc: giá trị của mô hình không bị đánh dấu."""
    out = ExtractionService(settings, RESOLVER, FakeLlm(INVENTED), JsonCache(None)).extract(_msg(text))
    assert "vulnerable:tre_so_sinh" not in out.model_only


def test_invented_danger_waits_for_a_human_instead_of_becoming_p1(settings):
    center = _center_with(settings, INVENTED)
    inc = center.incident(center.ingest(ADULTS, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET  # không P1 vì mô hình, cũng không tự P2/P3
    assert "R_CHI_DO_MO_HINH" in inc.triage.rule_hits
    assert not [h for h in inc.triage.rule_hits if h.startswith("R_TINH_MANG")]
    assert "gọi lại" in inc.triage.rationale_vi
    assert center.incident_detail(inc.incident_id)["model_only"] == ["vulnerable:tre_so_sinh"]
    payload = next(e for e in center.ledger if e.action == "EXTRACT").payload
    assert payload["model_only"] == ["vulnerable:tre_so_sinh"]
    assert payload["provenance"]["vulnerable"] == "mo_hinh"


def test_rule_danger_keeps_p1_next_to_an_invented_one(settings):
    """Sàn P1 của luật không đổi: "kẹt trên mái, nước đang lên" vẫn P1 dù mô hình bịa thêm."""
    center = _center_with(settings, INVENTED)
    inc = center.incident(center.ingest(LIFE_TEXT, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert "R_CHI_DO_MO_HINH" not in inc.triage.rule_hits


# --- F18 T062: số người chỉ do mô hình nói ra -------------------------------------------------------------------------------
QUIET = "nuoc vo san nha em, duong con di duoc, o xa hoa thinh"
SIX = LlmFields(
    reporter_is_victim=None,
    people_count=6,
    vulnerable=[],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.KHONG_RO,
    says_already_safe=False,
    address_text=None,
    confidence=0.9,
)


def test_a_head_count_only_the_model_claims_waits_for_a_human(settings):
    alone = CommandCenter(settings, client=FakeLlm(SIX.model_copy(update={"people_count": None})))
    # thêm dấu chấm than để không trúng kết quả mô hình đã lưu của câu dưới
    plain = alone.incident(alone.ingest(f"{QUIET}!", Channel.ZALO).incident_id)
    assert plain.triage is not None
    assert plain.triage.category in {Priority.P2, Priority.P3}  # không có số bịa thì máy tự xếp được

    center = _center_with(settings, SIX)
    inc = center.incident(center.ingest(QUIET, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET
    assert inc.triage.abstained
    assert "R_CHI_DO_MO_HINH" in inc.triage.rule_hits
    assert "6 người" in inc.triage.rationale_vi
    assert "gọi lại" in inc.triage.rationale_vi
    assert inc.triage.criteria["N"] == plain.triage.criteria["N"]  # số bịa không vào điểm U
    payload = next(e for e in center.ledger if e.action == "EXTRACT").payload
    assert payload["model_only"] == ["people_count:6"]


@pytest.mark.parametrize(
    ("text", "flagged"),
    [
        ("nha so 5 thon 3, ong 80 tuoi, nuoc vo san 2 met", True),  # số nhà, thôn, tuổi, mét không đếm người
        ("Ba em đứng ngoài sân coi nước", True),  # "ba em" là cha em
        ("Nhà em bảy mạng ở trong xóm, nước vô sân", False),
        ("Hai vợ chồng em với mấy đứa nhỏ, nước vô sân", False),
        ("Bốn anh em tụi em đứng coi nước, nước vô sân", False),
        ("còn 6 đang đứng ngoài sân coi nước", False),
        ("six of us here, water in the yard", False),
    ],
)
def test_only_a_number_that_counts_people_is_ground_for_a_head_count(settings, text, flagged):
    out = ExtractionService(settings, RESOLVER, FakeLlm(SIX), JsonCache(None)).extract(_msg(text))
    assert ("people_count:6" in out.model_only) is flagged


def test_an_all_clear_with_a_claimed_head_count_is_read_by_a_human_too(settings):
    text = "Nha em da an toan roi, cam on moi nguoi, xa hoa thinh"
    center = _center_with(
        settings, SIX.model_copy(update={"hazards": [Hazard.KHAC], "says_already_safe": True})
    )
    inc = center.incident(center.ingest(text, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.requests[0].says_already_safe
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET


def test_a_claimed_head_count_never_delays_or_lowers_a_p1(settings):
    text = "ca nha ket tren mai, nuoc dang len, xa hoa thinh"
    claimed = _center_with(settings, SIX)
    inc = claimed.incident(claimed.ingest(text, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert claimed._model_only[inc.report_ids[0]] == ("people_count:6",)
    assert inc.triage.category == Priority.P1
    assert "R_CHI_DO_MO_HINH" not in inc.triage.rule_hits
    as_before = triage(
        inc, claimed.now(), abstain_below_confidence=settings.abstain_below_extraction_confidence
    )
    assert inc.triage.urgency >= as_before.urgency  # không tụt xuống sau các ca P1 khác
    assert "hỏi lại khi gọi" in inc.triage.rationale_vi


def test_a_landslide_p1_that_rests_on_the_claimed_head_count_stays_p1(settings):
    fields = SIX.model_copy(update={"hazards": [Hazard.SAT_LO]})
    center = _center_with(settings, fields)
    inc = center.incident(center.ingest("sat lo sau nha o xa hoa thinh", Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1


def test_a_human_who_corrects_the_head_count_ends_the_wait(settings, operator):
    center = _center_with(settings, SIX)
    iid = center.ingest(QUIET, Channel.ZALO).incident_id
    center.fields.edit(iid, operator, "gọi lại: nhà có bốn người", people_count=4)
    inc = center.incident(iid)
    assert inc.triage is not None
    assert inc.triage.category in {Priority.P2, Priority.P3}


def test_rules_alone_never_carry_a_claimed_head_count(settings):
    out = ExtractionService(settings, RESOLVER, None, JsonCache(None)).extract(_msg(QUIET))
    assert out.request.people_count is None
    assert out.model_only == ()


# --- F18 T062 (chủ F07): "trẻ sơ sinh", "nước đang lên" chỉ do mô hình nói ra trên tin không có luật tính mạng --------
SAFE_SUPPLIES = "Nha o xa Hoa Thinh, nuoc da rut, ca nha an toan nhung het nuoc uong va gao"
FABRICATED_NEWBORN = LlmFields(
    reporter_is_victim=True,
    people_count=None,
    vulnerable=[Vulnerable.TRE_SO_SINH],
    hazards=[Hazard.THIEU_NHU_YEU_PHAM],
    water_trend=WaterTrend.DANG_RUT,
    says_already_safe=True,
    address_text=None,
    confidence=0.9,
)
FABRICATED_RISING = LlmFields(
    reporter_is_victim=True,
    people_count=None,
    vulnerable=[],
    hazards=[Hazard.THIEU_NHU_YEU_PHAM],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text=None,
    confidence=0.9,
)


def test_ungrounded_newborn_on_safe_p3_message_waits_for_a_human(settings):
    """F18 T062: mô hình bịa 'trẻ sơ sinh' trên tin đã an toàn/P3 không được nằm yên không qua người xem."""
    clean = _center_with(settings, FABRICATED_NEWBORN.model_copy(update={"vulnerable": []}))
    plain = clean.incident(clean.ingest(f"{SAFE_SUPPLIES}!", Channel.ZALO).incident_id)
    assert plain.triage is not None
    assert plain.triage.category == Priority.P3

    center = _center_with(settings, FABRICATED_NEWBORN)
    inc = center.incident(center.ingest(SAFE_SUPPLIES, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET
    assert inc.triage.abstained
    assert "R_CHI_DO_MO_HINH" in inc.triage.rule_hits
    assert inc.triage.criteria["V"] == plain.triage.criteria["V"]  # không đẩy điểm U
    assert center.incident_detail(inc.incident_id)["model_only"] == ["vulnerable:tre_so_sinh"]


def test_ungrounded_rising_water_on_supplies_p3_waits_for_a_human(settings):
    """F18 T062: mô hình bịa 'nước đang lên' trên tin chỉ xin nhu yếu phẩm phải qua người xem."""
    supplies_only = "Thon 2 xa Hoa Thinh het gao va nuoc uong, xin ho tro luong thuc"
    clean = _center_with(settings, FABRICATED_RISING.model_copy(update={"water_trend": WaterTrend.KHONG_RO}))
    plain = clean.incident(clean.ingest(f"{supplies_only}!", Channel.ZALO).incident_id)
    assert plain.triage is not None
    assert plain.triage.category == Priority.P3

    center = _center_with(settings, FABRICATED_RISING)
    inc = center.incident(center.ingest(supplies_only, Channel.ZALO).incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.CHO_NGUOI_DUYET
    assert inc.triage.abstained
    assert "R_CHI_DO_MO_HINH" in inc.triage.rule_hits
    assert inc.triage.criteria["R"] == plain.triage.criteria["R"]
    assert center.incident_detail(inc.incident_id)["model_only"] == ["water_trend:dang_len"]


def test_human_clearing_ungrounded_newborn_returns_safe_message_to_p3(settings, operator):
    center = _center_with(settings, FABRICATED_NEWBORN)
    iid = center.ingest(SAFE_SUPPLIES, Channel.ZALO).incident_id
    center.fields.edit(iid, operator, "gọi lại: nhà không có trẻ sơ sinh", vulnerable=[])
    inc = center.incident(iid)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P3
    assert center.incident_detail(iid)["model_only"] == []


def test_a_human_who_confirms_the_group_makes_it_count(settings, operator):
    """Người trực gọi lại, xác nhận có trẻ sơ sinh: từ đó là giá trị của người và luật tính mạng áp dụng như thường."""
    center = _center_with(settings, INVENTED)
    iid = center.ingest(ADULTS, Channel.ZALO).incident_id
    center.fields.edit(
        iid,
        operator,
        "gọi lại: có cháu 2 tháng và người già",
        vulnerable=[Vulnerable.TRE_SO_SINH, Vulnerable.NGUOI_GIA],
    )
    inc = center.incident(iid)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert center.incident_detail(iid)["model_only"] == []


def test_a_value_set_by_a_human_survives_a_later_invented_claim(settings, operator):
    """Người trực đặt "trẻ sơ sinh" trước; tin sau của cùng hộ chỉ có mô hình nêu: giá trị của người không bị bỏ theo."""
    llm = FakeLlm(INVENTED.model_copy(update={"vulnerable": []}))
    center = CommandCenter(settings, client=llm)
    text = "nha toi o thon 2 xa hoa dong, co 3 nguoi lon, nuoc len toi dau goi"
    iid = center.ingest(text, Channel.ZALO, phone="0900000811").incident_id
    center.fields.edit(
        iid,
        operator,
        "gọi lại: có cháu 2 tháng, bà cụ",
        vulnerable=[Vulnerable.TRE_SO_SINH, Vulnerable.NGUOI_GIA],
    )
    llm.fields = INVENTED
    again = center.ingest(text + ", van con cho", Channel.ZALO, phone="0900000811")
    assert again.incident_id == iid
    inc = center.incident(iid)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert center.incident_detail(iid)["model_only"] == []


def test_detail_shows_where_each_field_came_from(settings):
    """Hợp đồng api-health-and-detail: mỗi tin có ``provenance`` là danh sách trường, nguồn và dấu chỉ do mô hình."""
    center = _center_with(settings, INVENTED)
    iid = center.ingest(ADULTS, Channel.ZALO).incident_id
    [row] = center.incident_detail(iid)["requests"]
    by_field = {p["field"]: p for p in row["provenance"]}
    assert by_field["vulnerable"] == {"field": "vulnerable", "origin": "mo_hinh", "model_only": True}
    assert by_field["hazards"] == {"field": "hazards", "origin": "ca_hai", "model_only": False}


def test_ungrounded_address_hint_dropped(settings):
    """Mô hình chép "Hòa Mỹ Đông" trong khi tin nói Hòa Đồng: bỏ đoạn đó, giải vị trí từ chính văn bản tin."""
    text = "cuu voi nha toi o thon 2 xa hoa dong, nuoc ngap toi nguc"
    wrong = INVENTED.model_copy(update={"address_text": "xã Hòa Mỹ Đông, huyện Tây Hòa"})
    svc = ExtractionService(settings, RESOLVER, FakeLlm(wrong), JsonCache(None))
    out = svc.extract(_msg(text))
    plain = ExtractionService(settings, RESOLVER).extract(_msg(text))
    assert out.address_hint_dropped
    assert out.request.location.commune_code == plain.request.location.commune_code
    copied = INVENTED.model_copy(update={"address_text": "Thôn 2, xã Hòa Đồng"})  # thêm dấu không phải là bịa
    assert (
        not ExtractionService(settings, RESOLVER, FakeLlm(copied), JsonCache(None))
        .extract(_msg(text))
        .address_hint_dropped
    )


def test_address_segment_is_the_hint_of_the_locate_step(settings, monkeypatch):
    """AC-F06-16: đoạn địa chỉ tách từ tin (tên đơn vị cũ giữ nguyên) tới bước vị trí làm gợi ý khi không có mô hình."""
    from cuunan.extraction import service as service_mod

    hints = []
    real = service_mod.locate

    def spy(text, resolver, *, hint=None, **kwargs):
        hints.append(hint)
        return real(text, resolver, hint=hint, **kwargs)

    monkeypatch.setattr(service_mod, "locate", spy)
    ExtractionService(settings, RESOLVER).extract(
        _msg("nha e o thon 3 xa hoa dong huyen tay hoa, nuoc dang len")
    )
    assert hints == ["thon 3 xa hoa dong huyen tay hoa"]


def test_flags_read_by_the_rules_reach_the_request_with_and_without_a_model(settings, tmp_path):
    """Thiếu một cờ ở một đường thì luật tính mạng hoặc sàn P2 dựa vào cờ đó im lặng không chạy trên đường ấy."""
    where = ", xã Hòa Thịnh, huyện Tây Hòa, Phú Yên"
    cases = {
        "life_threat_stated": "Có người nguy hiểm tính mạng",
        "life_threat_unclear": "Nghe nói có người nguy hiểm tính mạng",
        "needs_care": "Mẹ em hết thuốc huyết áp mấy hôm, cần bác sĩ khám",
        "needs_moving": "Xin đưa bà ngoại em đi trước khi nước lên",
        "cut_off": "Nhà em 4 người, nước bao quanh nhà, không ra được",
        "at_shelter": "Trường tiểu học đang có 40 người tránh lũ, thiếu mì",
        "general_notice": "Thông báo: đường vào thôn ngập, bà con đi vòng",
        "told_as_over": "Bài 6 người trên mái là chuyện hôm 27, xong lâu rồi",
    }
    offline = ExtractionService(settings, RESOLVER, None, JsonCache(tmp_path / "a.json"))
    live = ExtractionService(settings, RESOLVER, FakeLlm(FIELDS), JsonCache(tmp_path / "b.json"))
    wrong = FakeLlm(FIELDS.model_copy(update={"confidence": 9.0}))
    blocked = ExtractionService(settings, RESOLVER, wrong, JsonCache(tmp_path / "c.json"))
    for name, text in cases.items():
        for path, svc in {"quy tắc": offline, "mô hình": live, "bộ đệm": live, "bị chặn": blocked}.items():
            assert getattr(svc.extract(_msg(text + where)).request, name), (name, path)


def test_floors_read_by_the_rules_reach_the_request_with_and_without_a_model(settings, tmp_path):
    """Mô hình không có hai trường này: quy tắc đọc và đường nào (quy tắc, mô hình, bộ đệm, đầu ra bị chặn) cũng phải mang
    theo."""
    signs = _msg("Vết nứt dài trên đồi sau nhà em, xã Hòa Thịnh, huyện Tây Hòa, Phú Yên")
    upstairs = _msg("Cả nhà em ở trên lầu, dưới nhà ngập nửa mét, xã Hòa Thịnh, huyện Tây Hòa, Phú Yên")
    offline = ExtractionService(settings, RESOLVER, None, JsonCache(tmp_path / "a.json"))
    live = ExtractionService(settings, RESOLVER, FakeLlm(FIELDS), JsonCache(tmp_path / "b.json"))
    wrong = FakeLlm(FIELDS.model_copy(update={"confidence": 9.0}))  # validator chặn, quay về quy tắc
    blocked = ExtractionService(settings, RESOLVER, wrong, JsonCache(tmp_path / "c.json"))
    for svc in (offline, live, live, blocked):  # lần hai của ``live`` đọc từ bộ đệm
        assert svc.extract(signs).request.landslide_signs
        assert svc.extract(upstairs).request.sheltering_upstairs
        assert not svc.extract(upstairs).request.landslide_signs
