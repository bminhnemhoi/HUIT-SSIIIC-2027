"""Nhà cung cấp tương thích OpenAI cho F07 (``POST {base_url}/chat/completions``). Không gọi mạng thật: ``httpx`` bị thay.

Nhà cung cấp này là đám mây (AG6): bị chặn ở OFFLINE, phải qua POL-003, và mọi lỗi (thiếu khóa, HTTP, hết giờ, đầu ra
sai lược đồ) đều rơi về bộ quy tắc với nhãn ``rules`` mà không làm hỏng luồng.
"""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import Channel, Hazard, ResultSource, Vulnerable, WaterTrend
from cuunan.domain.models import RawMessage
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields
from cuunan.extraction import llm as llm_mod
from cuunan.extraction.llm import OpenAICompatibleClient
from cuunan.geo import AdminResolver
from cuunan.ledger import DecisionLedger
from cuunan.obs.usage import counting, model_call
from cuunan.policy import PolicyEngine
from cuunan.service import CommandCenter
from cuunan.service.center import make_llm_client
from tests.conftest import T0

RESOLVER = AdminResolver(["Đắk Lắk"])
BASE = "https://llm.example.com/v1"
KEY = "sk-test-0000000000000000"  # khóa giả cho kiểm thử, không phải khóa thật
FIELDS = LlmFields(
    reporter_is_victim=False,
    people_count=4,
    vulnerable=[Vulnerable.NGUOI_GIA],
    hazards=[Hazard.NUOC_DANG],
    water_trend=WaterTrend.DANG_LEN,
    says_already_safe=False,
    address_text="xa Hoa Thinh huyen Tay Hoa Phu Yen",
    confidence=0.9,
)
TEXT = "Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, goi [SĐT]"


class FakeHttp:
    """Thay ``httpx.post`` trong mô-đun llm: ghi lại yêu cầu, trả phản hồi dựng sẵn hoặc ném lỗi."""

    def __init__(
        self, *, content: str | None = None, status: int = 200, exc: Exception | None = None, body=None
    ):
        self.calls: list[dict] = []
        self.content = FIELDS.model_dump_json() if content is None else content
        self.status = status
        self.exc = exc
        self.body = body

    def __call__(self, url, *, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        if self.exc is not None:
            raise self.exc
        body = self.body if self.body is not None else {"choices": [{"message": {"content": self.content}}]}
        return httpx.Response(self.status, json=body, request=httpx.Request("POST", url))


def _client(**kw) -> OpenAICompatibleClient:
    args = {"base_url": BASE, "api_key": KEY, "small": "mo-hinh-nho", "large": "mo-hinh-lon"} | kw
    return OpenAICompatibleClient(**args)


def _online(settings: Settings) -> Settings:
    return settings.model_copy(update={"mode": OperatingMode.ONLINE, "llm_provider": LlmProvider.OPENAI})


def _msg(text: str = TEXT) -> RawMessage:
    return RawMessage(channel=Channel.ZALO, received_at=T0, text=text)


@pytest.fixture(autouse=True)
def sleeps(monkeypatch) -> list[float]:
    """Thời gian chờ giữa các lượt thử lại được ghi lại thay vì chờ thật."""
    waited: list[float] = []
    monkeypatch.setattr(llm_mod, "_sleep", waited.append)
    return waited


@pytest.fixture
def http(monkeypatch) -> FakeHttp:
    fake = FakeHttp()
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    return fake


def test_extract_live_then_cached(settings, tmp_path, http):
    svc = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(tmp_path / "c.json"))
    first = svc.extract(_msg()).request
    second = svc.extract(_msg()).request
    assert first.source == ResultSource.LIVE
    assert first.model_version == "mo-hinh-nho"
    assert second.source == ResultSource.CACHED
    assert len(http.calls) == 1


@pytest.mark.parametrize(
    ("extra", "expected_counts"),
    [
        ({"usage": {"prompt_tokens": 412, "completion_tokens": 96}}, (412, 96)),
        ({"usage": {"prompt_tokens": 0, "completion_tokens": 0}}, (0, 0)),
        ({}, (None, None)),
        ({"usage": "không đo"}, (None, None)),
    ],
)
def test_openai_reports_usage_without_requiring_it(http, extra, expected_counts):
    http.body = {"choices": [{"message": {"content": FIELDS.model_dump_json()}}], **extra}
    client = _client()

    with counting() as counter, model_call("openai", client.model_for(False), local=False):
        assert client.extract(TEXT) == FIELDS

    [call] = counter.calls
    assert (call.input_tokens, call.output_tokens) == expected_counts
    assert len(http.calls) == 1


def test_request_shape_json_schema_strict(http):
    _client().extract(TEXT)
    call = http.calls[0]
    assert call["url"] == f"{BASE}/chat/completions"
    assert call["headers"]["Authorization"] == f"Bearer {KEY}"
    body = call["json"]
    assert body["model"] == "mo-hinh-nho"
    assert body["messages"][0] == {"role": "system", "content": llm_mod.SYSTEM_PROMPT}
    assert body["messages"][1] == {"role": "user", "content": TEXT}
    rf = body["response_format"]
    assert rf["type"] == "json_schema"
    assert rf["json_schema"]["strict"] is True
    schema = rf["json_schema"]["schema"]
    # chế độ strict: mọi trường bắt buộc, cấm trường lạ, không có "default"
    assert set(schema["required"]) == set(LlmFields.model_fields)
    assert schema["additionalProperties"] is False
    assert "default" not in json.dumps(schema)
    assert "temperature" not in body  # mô hình suy luận chỉ nhận nhiệt độ mặc định


def test_large_model_used_when_requested(http):
    _client().extract(TEXT, large=True)
    assert http.calls[0]["json"]["model"] == "mo-hinh-lon"
    assert (
        _client(large="").model_for(large=True) == "mo-hinh-nho"
    )  # không đặt mô hình lớn thì dùng mô hình nhỏ


def test_json_object_mode_for_gateways_without_structured_outputs(http):
    _client(response_format="json_object").extract(TEXT)
    body = http.calls[0]["json"]
    assert body["response_format"] == {"type": "json_object"}
    assert "JSON" in body["messages"][0]["content"]
    assert '"water_trend"' in body["messages"][0]["content"]  # lược đồ nằm trong lời nhắc hệ thống


def test_missing_key_or_model_refuses_to_build():
    with pytest.raises(LlmError, match="CUUNAN_OPENAI_API_KEY"):
        _client(api_key="")
    with pytest.raises(LlmError, match="CUUNAN_OPENAI_MODEL_SMALL"):
        _client(small="")


def test_make_llm_client_without_key_falls_back_to_rules(settings):
    s = settings.model_copy(
        update={
            "llm_provider": LlmProvider.OPENAI,
            "openai_model_small": "m",
            "openai_api_key": SecretStr(""),
        }
    )
    assert make_llm_client(s) is None


def test_make_llm_client_builds_openai_client(settings):
    s = Settings(
        llm_provider=LlmProvider.OPENAI,
        openai_api_key=KEY,
        openai_model_small="m",
        openai_base_url=BASE,
        data_dir=settings.data_dir,
        cloud_llm_synthetic_only=True,  # F07 AC-F07-15
    )
    client = make_llm_client(s)
    assert isinstance(client, OpenAICompatibleClient)
    assert client.provider == "openai"


def test_api_key_is_secret_in_settings():
    s = Settings(openai_api_key=KEY)
    assert KEY not in repr(s)
    assert KEY not in str(s.model_dump())
    assert s.openai_api_key.get_secret_value() == KEY


@pytest.mark.parametrize(
    "fake",
    [
        FakeHttp(status=500),
        FakeHttp(status=401),
        FakeHttp(exc=httpx.ReadTimeout("hết giờ")),
        FakeHttp(exc=httpx.ConnectError("không kết nối được")),
        FakeHttp(content="không phải JSON"),
        FakeHttp(content='{"priority": "P1"}'),  # trường lạ: mô hình không được tự xếp mức
        FakeHttp(content=FIELDS.model_dump_json()[:-1] + ', "priority": "P1"}'),
        FakeHttp(body={"choices": []}),
        FakeHttp(body={"choices": [{"message": {"content": None, "refusal": "không trả lời"}}]}),
        FakeHttp(body={"choices": [{"message": "chuỗi thay cho đối tượng"}]}),
        FakeHttp(body={"choices": ["chuỗi"]}),
        FakeHttp(body=["danh sách"]),
        FakeHttp(status=307),  # httpx không đi theo chuyển hướng: khóa không đi tới máy khác
    ],
    ids=[
        "http-500",
        "http-401",
        "timeout",
        "connect",
        "not-json",
        "only-extra",
        "extra-field",
        "no-choice",
        "refusal",
        "message-not-object",
        "choice-not-object",
        "body-list",
        "redirect",
    ],
)
def test_failures_fall_back_to_rules(settings, monkeypatch, fake):
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    out = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert out.llm_error
    assert out.llm_error.startswith("openai:")
    assert KEY not in out.llm_error
    assert "Hoa Thinh" not in out.llm_error  # không chép đầu ra/đầu vào của mô hình vào lỗi (đi vào nhật ký)


def test_offline_mode_never_calls_openai(settings, http):
    s = _online(settings).model_copy(update={"mode": OperatingMode.OFFLINE})
    out = ExtractionService(s, RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert http.calls == []
    assert out.request.source == ResultSource.RULES


def test_pol_003_blocks_raw_phone_before_openai(settings, http):
    ledger = DecisionLedger()
    svc = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None), PolicyEngine(ledger))
    out = svc.extract(_msg("goi 0900 000 123 nha o Hoa Thinh Tay Hoa"))
    assert http.calls == []
    assert out.request.source == ResultSource.RULES
    blocked = [e for e in ledger if e.action == "POLICY:CHAN"]
    assert len(blocked) == 1
    assert blocked[0].payload["rules"][0]["rule_id"] == "POL-003"


@pytest.mark.parametrize(
    "url",
    [
        "http://llm.example.com/v1",  # khóa và tin đi dạng rõ tới máy khác
        "http://192.168.1.20:8000/v1",  # IP mạng riêng vẫn là máy khác
        "https://user:pass@llm.example.com/v1",  # thông tin đăng nhập trong URL
        "https://llm.example.com/v1?api-key=abc",  # khóa trong truy vấn sẽ hiện trong log của httpx
        "https://llm.example.com/v1#frag",
        "llm.example.com/v1",  # thiếu scheme
        "ftp://llm.example.com/v1",
        "https://llm.example.com:abc/v1",  # cổng sai
    ],
)
def test_unsafe_base_url_refuses_to_build(url):
    with pytest.raises(LlmError, match="CUUNAN_OPENAI_BASE_URL") as info:
        _client(base_url=url)
    assert "example.com" not in str(info.value)  # lỗi không chép URL (có thể chứa khóa)
    assert "abc" not in str(info.value)


@pytest.mark.parametrize(
    "url",
    ["http://127.0.0.1:1234/v1", "http://localhost:8080/v1/", "http://host.docker.internal:11434/v1"],
)
def test_plain_http_allowed_only_on_this_machine(url, http):
    _client(base_url=url).extract(TEXT)
    assert http.calls[0]["url"] == url.rstrip("/") + "/chat/completions"


def test_make_llm_client_with_unsafe_base_url_falls_back_to_rules(settings):
    s = settings.model_copy(
        update={
            "llm_provider": LlmProvider.OPENAI,
            "openai_model_small": "m",
            "openai_api_key": SecretStr(KEY),
            "openai_base_url": "http://llm.example.com/v1",
        }
    )
    assert make_llm_client(s) is None


def test_api_key_not_kept_in_plain_attributes():
    client = _client()
    assert KEY not in repr(vars(client))
    assert KEY not in repr(client)


@pytest.mark.parametrize("base_url", [BASE, "http://127.0.0.1:1234/v1"])
def test_offline_center_never_calls_openai_even_on_this_machine(
    settings, monkeypatch, network_guard, base_url
):
    """OFFLINE (bất biến 7): nhà cung cấp openai luôn là đám mây, kể cả khi base_url trỏ về máy này."""
    fake = FakeHttp()
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    s = settings.model_copy(
        update={
            "llm_provider": LlmProvider.OPENAI,
            "openai_api_key": SecretStr(KEY),
            "openai_model_small": "mo-hinh-nho",
            "openai_base_url": base_url,
            "cloud_llm_synthetic_only": True,  # F07 AC-F07-15: có nhà cung cấp, để kiểm chặn ở OFFLINE
        }
    )
    assert s.mode == OperatingMode.OFFLINE
    center = CommandCenter(s)
    assert center.llm_provider == "openai"
    center.ingest(TEXT, Channel.ZALO)
    assert fake.calls == []
    assert network_guard.attempts == []
    extract = next(e for e in center.ledger if e.action == "EXTRACT")
    assert extract.payload["llm_error"].startswith("offline:")
    assert KEY not in json.dumps([e.payload for e in center.ledger], ensure_ascii=False)


class SeqHttp(FakeHttp):
    """Mỗi lượt gọi lấy kịch bản kế tiếp: mã HTTP, ngoại lệ hoặc nội dung trả lời; hết kịch bản thì trả FIELDS."""

    def __init__(self, *steps):
        super().__init__()
        self.steps = list(steps)

    def __call__(self, url, *, json=None, headers=None, timeout=None):
        self.calls.append({"url": url, "json": json, "headers": headers, "timeout": timeout})
        step = self.steps.pop(0) if self.steps else None
        if isinstance(step, Exception):
            raise step
        status = step if isinstance(step, int) else 200
        content = step if isinstance(step, str) else FIELDS.model_dump_json()
        body = {"choices": [{"message": {"content": content}}]}
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))


@pytest.mark.parametrize(
    "first",
    [503, 429, 408, httpx.ReadTimeout("hết giờ"), httpx.ConnectError("mất mạng"), '{"priority": "P1"}', "{"],
    ids=["http-503", "http-429", "http-408", "timeout", "connect", "extra-field", "cut-json"],
)
def test_transient_or_invalid_first_reply_is_retried(settings, monkeypatch, sleeps, first):
    fake = SeqHttp(first)
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    out = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.LIVE
    assert out.llm_error is None
    assert len(fake.calls) == 2
    assert fake.calls[0]["json"] == fake.calls[1]["json"]  # cùng yêu cầu, đã qua POL-003 một lần
    assert sleeps == [0.5]


def test_retries_are_bounded_then_rules(settings, monkeypatch, sleeps):
    fake = SeqHttp(503, 503, 503, 503)
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    out = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert out.llm_error is not None
    assert out.llm_error.startswith("openai:")
    assert len(fake.calls) == 3  # một lượt đầu, hai lần thử lại
    assert sleeps == [0.5, 1.0]


@pytest.mark.parametrize(
    "fake",
    [
        FakeHttp(status=400),
        FakeHttp(status=401),
        FakeHttp(status=404),
        FakeHttp(status=307),
        FakeHttp(body={"choices": [{"message": {"content": None, "refusal": "không trả lời"}}]}),
    ],
    ids=["http-400", "http-401", "http-404", "redirect", "refusal"],
)
def test_permanent_errors_are_not_retried(settings, monkeypatch, sleeps, fake):
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    out = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert len(fake.calls) == 1
    assert sleeps == []


@pytest.mark.parametrize("status", [401, 429, 503])
def test_ledger_error_keeps_the_http_status(settings, monkeypatch, status):
    monkeypatch.setattr(llm_mod.httpx, "post", FakeHttp(status=status))
    out = ExtractionService(_online(settings), RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.llm_error == f"openai: HTTP {status}"
