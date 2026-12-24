"""F07 US3, US4: lời gọi mô hình ra khỏi máy (AC-F07-14, AC-F07-15, AC-F07-16). Không gọi mạng thật.

Nhà cung cấp ở nước ngoài chỉ được tạo khi cấu hình khai báo rõ "chỉ dữ liệu tổng hợp" (``cloud_llm_synthetic_only``), kể
cả khi đã có bộ che họ tên của F06 (AC-F07-03, F07 T024, T027): bộ che dựa trên dấu hiệu nên không bảo đảm bắt mọi tên.
"""

from __future__ import annotations

import json
import logging

import httpx
import pytest
from pydantic import SecretStr

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import Channel, ResultSource
from cuunan.extraction import ExtractionService, JsonCache, LlmFields
from cuunan.extraction import llm as llm_mod
from cuunan.extraction.llm import OllamaClient
from cuunan.ledger import DecisionLedger
from cuunan.policy import PolicyEngine
from cuunan.service import CommandCenter
from cuunan.service.center import make_llm_client
from tests.conftest import Clock
from tests.test_llm_openai import BASE, FIELDS, KEY, RESOLVER, FakeHttp, _client, _msg

PHONE_TEXT = "goi giup em so 0900000123, nha o thon 1 hoa thinh nuoc ngap nua nha"


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch) -> None:
    monkeypatch.setattr(llm_mod, "_sleep", lambda _s: None)


@pytest.fixture
def http(monkeypatch) -> FakeHttp:
    fake = FakeHttp()
    monkeypatch.setattr(llm_mod.httpx, "post", fake)
    return fake


def _openai_settings(settings: Settings, **over: object) -> Settings:
    return settings.model_copy(
        update={
            "mode": OperatingMode.ONLINE,
            "llm_provider": LlmProvider.OPENAI,
            "openai_api_key": SecretStr(KEY),
            "openai_model_small": "mo-hinh-nho",
            "openai_base_url": BASE,
        }
        | over
    )


# ------------------------------------------------------------------ T023: AC-F07-14 qua cả luồng tiếp nhận
def test_cloud_payload_has_no_phone_digits(settings, http):
    s = _openai_settings(settings, cloud_llm_synthetic_only=True)
    center = CommandCenter(s, client=_client(), clock=Clock())
    asked: list[str] = []
    check = center.extraction._policy.check

    def spy(action):
        asked.append(f"{action.action}@{len(http.calls)}")  # số lời gọi mạng đã có lúc hỏi luật
        return check(action)

    center.extraction._policy.check = spy  # type: ignore[method-assign]
    center.ingest(PHONE_TEXT, Channel.ZALO)
    assert http.calls, "mô hình nước ngoài phải được gọi ở ONLINE khi đã khai báo dữ liệu tổng hợp"
    sent = json.dumps([c["json"] for c in http.calls], ensure_ascii=False)
    assert "0900000123" not in sent
    assert "900000123" not in sent
    assert asked[0] == "GOI_LLM_DAM_MAY@0"  # POL-003 được hỏi trước lời gọi đầu


# ------------------------------------------------------------------ T024: AC-F07-03 nội dung thật sự gửi đi
NAME_TEXT = (
    "em la Nguyen Van An, sdt 0900000123, nha o thon 3 hoa thinh nuoc ngap nua nha, "
    "bà Lan 80 tuoi va chi H. dang tren mai, may ban (0257) 3823 456"
)


def _ollama_cloud() -> OllamaClient:
    return OllamaClient("http://localhost:11434", "gemma4:31b-cloud", 5.0)


@pytest.mark.parametrize("make", [_client, _ollama_cloud], ids=["openai", "ollama-cloud"])
def test_cloud_payload_has_no_name_or_phone(settings, monkeypatch, make):
    """Bắt ở lớp vận chuyển giả lập: mọi lời gọi (lần đầu, lần thử lại, lần chuyển lên mô hình lớn) đều không mang tên
    người hay số điện thoại; POL-003 nhận đúng văn bản sẽ gửi, trước lời gọi đầu; tin trong kho giữ nguyên tên."""
    replies = ["đây không phải JSON {", FIELDS.model_copy(update={"confidence": 0.2}).model_dump_json()]
    sent: list[dict] = []

    def post(url, *, json=None, headers=None, timeout=None):
        content = replies[min(len(sent), len(replies) - 1)]
        sent.append(json)
        body = {"choices": [{"message": {"content": content}}], "message": {"content": content}}
        return httpx.Response(200, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(llm_mod.httpx, "post", post)
    center = CommandCenter(
        _openai_settings(settings, cloud_llm_synthetic_only=True), client=make(), clock=Clock()
    )
    asked: list[tuple[int, str]] = []
    check = center.extraction._policy.check

    def spy(action):
        if action.action == "GOI_LLM_DAM_MAY":
            asked.append((len(sent), action.payload["text"]))
        return check(action)

    monkeypatch.setattr(center.extraction._policy, "check", spy)
    result = center.ingest(NAME_TEXT, Channel.ZALO)

    assert len(sent) >= 2, "phải có cả lần thử lại hoặc lần chuyển lên mô hình lớn"
    for body in sent:
        [user] = [m["content"] for m in body["messages"] if m["role"] == "user"]
        assert user == asked[0][1]  # đúng văn bản POL-003 đã xét, không gửi bản khác
        for leaked in ("Nguyen", "Van An", "Lan", "H.", "0900000123", "900000123", "3823", "456"):
            assert leaked not in user
        assert "hoa thinh nuoc ngap nua nha" in user  # che tên, không làm mất nội dung cần trích
        assert user.count("[TÊN]") == 3
        assert user.count("[SĐT]") == 2
    assert asked[0][0] == 0  # hỏi luật trước lời gọi mạng đầu tiên
    assert "bà Lan" in center.store.messages[result.msg_id].text  # bản lưu trên máy không đổi


def test_local_model_receives_the_unmasked_name(settings, monkeypatch):
    """Che tên chỉ dành cho văn bản rời máy: mô hình trên máy này đọc tin đủ tên (số điện thoại đã che từ cổng)."""
    seen: list[str] = []
    local = _LocalClient()
    monkeypatch.setattr(local, "extract", lambda text, **_: seen.append(text) or FIELDS)
    CommandCenter(settings, client=local, clock=Clock()).ingest(NAME_TEXT, Channel.ZALO)
    assert "bà Lan" in seen[0]
    assert "0900000123" not in seen[0]


@pytest.mark.parametrize(
    "text",
    [
        PHONE_TEXT,  # văn bản vào bước trích xuất còn số chưa che
        'anh "Tuấn" kẹt trên mái, 4 người, nhà ở thôn 1 hòa thịnh',  # tên trong ngoặc kép: bộ che bỏ sót, luật chặn
        "nhà 4 người kẹt trên mái, gọi không chín không không không không không một hai ba",
    ],
)
def test_unmasked_text_blocked_falls_back_to_rules(settings, http, text):
    ledger = DecisionLedger()
    s = _openai_settings(settings, cloud_llm_synthetic_only=True)
    svc = ExtractionService(s, RESOLVER, _client(), JsonCache(None), PolicyEngine(ledger))
    out = svc.extract(_msg(text))
    assert http.calls == []
    assert out.request.source == ResultSource.RULES
    assert out.request.people_count == (4 if "4 người" in text else None)  # nội dung cứu nạn không mất
    [blocked] = [e for e in ledger if e.action == "POLICY:CHAN"]
    assert blocked.payload["rules"][0]["rule_id"] == "POL-003"


# ------------------------------------------------------------------ T025, T028: AC-F07-15 cờ dữ liệu tổng hợp
@pytest.mark.parametrize("provider", [LlmProvider.OPENAI, LlmProvider.ANTHROPIC])
def test_openai_compatible_requires_synthetic_flag(settings, caplog, provider):
    s = _openai_settings(settings, llm_provider=provider)
    with caplog.at_level(logging.WARNING, logger="cuunan.service.center"):
        assert make_llm_client(s) is None
    assert "CUUNAN_CLOUD_LLM_SYNTHETIC_ONLY" in caplog.text
    center = CommandCenter(s, clock=Clock())
    assert center.llm_provider == "none"  # chạy bằng quy tắc, có lý do trong log


def test_openai_compatible_built_with_synthetic_flag(settings):
    client = make_llm_client(_openai_settings(settings, cloud_llm_synthetic_only=True))
    assert client is not None
    assert client.provider == "openai"


def test_local_ollama_needs_no_synthetic_flag(settings):
    s = settings.model_copy(
        update={"llm_provider": LlmProvider.OLLAMA, "ollama_url": "http://localhost:11434"}
    )
    client = make_llm_client(s)
    assert isinstance(client, OllamaClient)


def test_openai_compatible_blocked_offline(settings, http):
    s = _openai_settings(settings, cloud_llm_synthetic_only=True, mode=OperatingMode.OFFLINE)
    center = CommandCenter(s, client=_client(), clock=Clock())
    res = center.ingest("nha o thon 1 hoa thinh nuoc ngap nua nha", Channel.ZALO)
    assert http.calls == []
    [row] = [e for e in center.ledger if e.action == "EXTRACT" and e.incident_id in (None, res.incident_id)][
        :1
    ]
    assert row.payload["source"] == ResultSource.RULES.value


def test_cloud_parse_error_falls_back_to_rules(settings, monkeypatch):
    monkeypatch.setattr(llm_mod.httpx, "post", FakeHttp(content="đây không phải JSON {"))
    s = _openai_settings(settings, cloud_llm_synthetic_only=True)
    out = ExtractionService(s, RESOLVER, _client(), JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert out.llm_error


def test_replay_and_eval_declare_synthetic_data():
    """CLI phát lại và provider của bộ đánh giá chỉ xử lý dữ liệu tổng hợp: tự khai báo cờ."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    assert "cloud_llm_synthetic_only" in (root / "backend/src/cuunan/replay/cli.py").read_text(
        encoding="utf-8"
    )
    assert "cloud_llm_synthetic_only" in (root / "eval/provider.py").read_text(encoding="utf-8")


# ------------------------------------------------------------------ T026, T029: AC-F07-16 theo địa chỉ máy chủ
@pytest.mark.parametrize(
    "url",
    [
        "http://203.0.113.5:11434",  # máy chủ công cộng
        "https://ollama.example.com",
        "http://192.168.1.20:11434",  # mạng riêng: dự án coi là máy khác (chặt hơn AC-F07-16), văn bản vẫn rời máy
        "http://gpu-box:11434",
    ],
)
def test_non_local_endpoint_treated_as_foreign(settings, monkeypatch, url):
    def no_network(*a, **k):
        raise AssertionError("OFFLINE không được gọi mô hình đặt ở máy khác")

    monkeypatch.setattr(llm_mod.httpx, "post", no_network)
    client = OllamaClient(url, "qwen3:1.7b", 5.0)
    assert client.cloud is True
    out = ExtractionService(settings, RESOLVER, client, JsonCache(None)).extract(_msg())
    assert out.request.source == ResultSource.RULES
    assert out.llm_error
    assert out.llm_error.startswith("offline")


class _LocalClient:
    """Nhà cung cấp tên khác Ollama nhưng chạy trên chính máy này: được gọi cả ở OFFLINE (phân loại theo địa chỉ)."""

    provider = "cuc-bo-khac"
    cloud = False

    def __init__(self) -> None:
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "mo-hinh-cuc-bo"

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        self.calls += 1
        from tests.test_llm_openai import FIELDS

        return FIELDS


def test_locality_follows_the_client_not_its_name(settings):
    local = _LocalClient()
    out = ExtractionService(settings, RESOLVER, local, JsonCache(None)).extract(_msg())  # settings: OFFLINE
    assert local.calls == 1
    assert out.request.source == ResultSource.LIVE


def test_offline_center_still_blocks_named_cloud_clients(settings, http):
    center = CommandCenter(
        settings, client=_client(), clock=Clock()
    )  # OpenAI luôn là đám mây, kể cả ở localhost
    center.ingest("nha o thon 1 hoa thinh nuoc ngap nua nha", Channel.ZALO)
    assert http.calls == []
