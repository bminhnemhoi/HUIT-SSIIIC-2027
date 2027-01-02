"""Máy khách LLM cho bước trích xuất (tầng L0): Ollama (cục bộ); Anthropic và API tương thích OpenAI (đám mây,
tùy chọn).

LLM chỉ ĐIỀN TRƯỜNG theo schema ``LlmFields``; mọi giá trị còn phải qua ``ExtractedRequest``
(validator ngữ nghĩa) và lưới an toàn quy tắc. Không gửi ``temperature`` cho Anthropic (API
mới trả 400); dùng ``output_format`` (structured outputs) để nhận đối tượng đã kiểm.

Ollama không phải lúc nào cũng cục bộ: mô hình mang nhãn ``cloud`` chạy trên máy chủ của Ollama, và
``ollama_url`` có thể trỏ sang máy khác. Khi đó ``cloud`` là True và bên gọi xử lý như LLM đám mây.
"""

from __future__ import annotations

import contextlib
import copy
import functools
import hashlib
import ipaddress
import json
import logging
import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Literal, Protocol

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from cuunan.domain.enums import Hazard, Vulnerable, WaterTrend
from cuunan.obs.usage import report_usage

log = logging.getLogger(__name__)

PROMPT_VERSION = "extract-v2"

SYSTEM_PROMPT = """Bạn là bộ trích xuất thông tin cho hệ thống hỗ trợ cứu nạn cấp xã ở Việt Nam.
Đầu vào là MỘT tin nhắn kêu cứu (có thể không dấu, viết tắt, teencode, địa danh theo địa giới CŨ trước 1/7/2025).
Chỉ trích những gì tin nhắn NÓI RA, không suy đoán thêm:
- reporter_is_victim: true nếu người nhắn đang ở hiện trường; false nếu báo hộ người thân; null nếu không rõ.
- people_count: tổng số người cần cứu nếu tin nói rõ; null nếu không rõ.
- vulnerable: nhóm dễ tổn thương được nhắc tới (tre_so_sinh = dưới 12 tháng tuổi).
- hazards: các nguy hiểm được nhắc tới; dùng "khac" nếu không thuộc nhóm nào.
- water_trend: xu hướng mực nước nếu tin nói tới.
- says_already_safe: true nếu tin nói đã được cứu/đã an toàn/đừng chia sẻ nữa.
- contact_lost: true nếu người nhắn nói không liên lạc được với người cần cứu (gọi không được, mất liên lạc).
- is_reshare: true nếu đây là tin chia sẻ lại/lan truyền (kêu gọi share, "video này", "ai biết ở đâu"), người gửi không trực tiếp biết sự việc.
- address_text: chép NGUYÊN VĂN cụm địa chỉ trong tin (thôn, xã, huyện, tỉnh, mốc), không tự sửa; null nếu không có.
- confidence: mức chắc chắn tổng thể của bạn, từ 0 đến 1.
Số điện thoại đã được thay bằng [SĐT]; không cố khôi phục."""


class LlmFields(BaseModel):
    """Schema LLM được phép điền. Cố ý hẹp hơn ``ExtractedRequest``: vị trí do công cụ tất định giải."""

    model_config = ConfigDict(extra="forbid")

    reporter_is_victim: bool | None
    people_count: int | None
    vulnerable: list[Vulnerable]
    hazards: list[Hazard]
    water_trend: WaterTrend
    says_already_safe: bool
    contact_lost: bool = False
    is_reshare: bool = False
    address_text: str | None
    confidence: float = Field(ge=0, le=1)


@functools.lru_cache(maxsize=8)
def _fingerprint(prompt: str, schema: type[BaseModel]) -> str:
    raw = prompt + json.dumps(schema.model_json_schema(), sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def prompt_fingerprint() -> str:
    """Dấu vân tay nội dung lời nhắc và lược đồ ``LlmFields`` (16 ký tự hex).

    Đi vào khóa bộ đệm cùng ``PROMPT_VERSION``: ai sửa lời nhắc hoặc lược đồ mà quên nâng số phiên bản thì
    kết quả cũ không còn được trả với nhãn ``cached`` (AC-F07-06). Đọc biến toàn cục lúc gọi, không lúc nạp.
    """
    return _fingerprint(SYSTEM_PROMPT, LlmFields)


# Lỗi của riêng một tin (F03 data-model mục 1): tin đó cần người xem. Trùng giá trị với ``NeedsReviewReason``.
LlmFault = Literal["sai_cau_truc", "sai_nghia", "het_thoi_gian", "loi_mo_hinh"]


class LlmError(RuntimeError):
    """``fault``: mô hình đã nhận tin này mà không cho ra kết quả dùng được (F07 T041). ``None``: lỗi hạ tầng hoặc cấu
    hình (máy chủ tắt, sai khóa), không nói gì về tin; mọi tin đều gặp nên không đưa từng tin vào hàng "Cần người xem".

    ``attempts``: số lượt máy khách đã tự gọi, để dịch vụ không nhân số lần thử lại."""

    def __init__(self, message: str, *, fault: LlmFault | None = None, attempts: int = 1) -> None:
        super().__init__(message)
        self.fault: LlmFault | None = fault
        self.attempts = attempts


def _timed_out(exc: BaseException) -> LlmFault | None:
    """Kết nối được mà chờ câu trả lời quá giờ là lỗi của tin; không kết nối được là máy chủ tắt."""
    waiting = isinstance(exc, httpx.TimeoutException) and not isinstance(exc, httpx.ConnectTimeout)
    return "het_thoi_gian" if waiting else None


class LlmClient(Protocol):
    provider: str

    @property
    def cloud(
        self,
    ) -> bool:  # True: văn bản rời khỏi máy này → OFFLINE không gọi, chế độ khác phải qua POL-003
        ...

    def model_for(self, large: bool) -> str: ...

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        """``attempt`` > 0: lượt thử lại thứ mấy (dịch vụ chỉ truyền khi thử lại)."""
        ...


# Máy chủ Ollama được coi là "trên máy này": tên máy cục bộ, host của Docker (compose gọi Ollama của máy demo qua
# host.docker.internal) và đúng tên dịch vụ ``ollama`` của infra/docker-compose.yml (profile ollama, container cùng
# máy). Mọi tên khác, kể cả tên một nhãn như ``gpu-box`` trong mạng LAN, là máy khác: văn bản rời máy.
_THIS_MACHINE = frozenset({"localhost", "host.docker.internal", "ollama"})


def _cloud_model(model: str) -> bool:
    """Tên ``tên[:nhãn]`` của mô hình chạy trên máy chủ Ollama: ``glm-4.6:cloud``, ``gemma4:31b-cloud``."""
    return any(part == "cloud" or part.endswith("-cloud") for part in model.strip().lower().split(":", 1))


def _this_machine(url: str) -> bool:
    try:
        host = httpx.URL(url).host.lower()
    except httpx.InvalidURL:
        return False  # không rõ gửi đi đâu thì coi như rời máy
    if host in _THIS_MACHINE or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False  # tên máy khác (một nhãn hay đủ tên miền): không biết chắc là máy này
    return ip.is_loopback or ip.is_unspecified  # IP mạng riêng vẫn là máy khác: văn bản rời máy


def _served_remotely(url: str, model: str, timeout_s: float) -> bool | None:
    """Hỏi ``/api/show`` của Ollama trên máy này xem mô hình có chạy ở máy chủ khác không (rà #91, POL-003).

    Mô hình đám mây của Ollama, kể cả bí danh tạo bằng ``ollama cp`` (tên trông như mô hình cục bộ), có ``remote_host``
    hoặc ``remote_model`` trong câu trả lời. Trả về:

    - ``True``: chạy ở nơi khác, hoặc câu trả lời không rõ (lỗi máy chủ, sai dạng, quá giờ): đóng khi lỗi;
    - ``False``: Ollama xác nhận chạy ở đây, hoặc chưa tải mô hình (404: lời gọi trích xuất cũng hỏng, không gì rời máy);
    - ``None``: không kết nối được tới Ollama. Không gì rời máy; lần sau hỏi lại vì Ollama có thể vừa bật.
    """
    try:
        resp = httpx.post(f"{url}/api/show", json={"model": model}, timeout=min(timeout_s, 5.0))
    except httpx.ConnectError:
        return None
    except httpx.HTTPError:
        return True
    if getattr(resp, "status_code", None) == 404:
        return False
    try:
        resp.raise_for_status()
        info = resp.json()
    except (httpx.HTTPError, ValueError, AttributeError, TypeError):
        return True
    if not isinstance(info, dict):
        return True
    return bool(info.get("remote_host") or info.get("remote_model"))


# Ollama chưa bật thì mỗi lần hỏi ``/api/show`` là một kết nối bị từ chối (khoảng 2 giây trên Windows), mà ``cloud`` được
# đọc cho mọi tin, kể cả tin trúng bộ đệm (khóa bộ đệm phụ thuộc vào nó): S1 77 tin mất 164 giây. Nhớ "không kết nối được"
# trong khoảng này rồi mới hỏi lại; câu trả lời rõ ràng của Ollama vẫn được nhớ vĩnh viễn như trước.
UNREACHABLE_RECHECK_S = 5.0


class OllamaLocality:
    """Thuộc tính ``cloud`` của một máy khách Ollama: văn bản có rời máy này không.

    Tên mô hình mang nhãn ``cloud`` hoặc URL trỏ sang máy khác thì biết ngay. Còn lại, hỏi Ollama một lần
    (``_served_remotely``) và nhớ kết quả. Gán ``cloud`` (kiểm thử, cấu hình) thì không hỏi nữa."""

    _url: str
    _timeout: float
    _cloud: bool | None
    _unreachable_until: float = 0.0

    def _init_locality(self, url: str, model: str, timeout_s: float) -> None:
        self._locality_model = model
        self._cloud = True if (_cloud_model(model) or not _this_machine(url)) else None

    @property
    def cloud(self) -> bool:
        if self._cloud is not None:
            return self._cloud
        if time.monotonic() < self._unreachable_until:
            return False
        remote = _served_remotely(self._url, self._locality_model, self._timeout)
        if remote is None:
            self._unreachable_until = time.monotonic() + UNREACHABLE_RECHECK_S
            return False
        self._cloud = remote
        return remote

    @cloud.setter
    def cloud(self, value: bool) -> None:
        self._cloud = value

    def _confirm_here_before_sending(self) -> None:
        """Chốt ngay trước một lời gọi mang văn bản (quyết định ngày 23/12/2026 của Vai A cho PR #208, POL-003).

        Trong khoảng nhớ "không kết nối được", ``cloud`` trả ``False`` mà Ollama chưa xác nhận gì: nếu Ollama vừa bật với
        một bí danh của mô hình đám mây, tin đã qua cổng như tin cục bộ. Vì vậy khi vị trí chạy chưa được xác nhận, hỏi
        lại ngay tại đây. Vẫn không kết nối được thì không gửi. Mô hình chạy ở máy khác thì không gửi tin này; từ tin sau
        ``cloud`` là ``True`` nên tin đi qua cổng đám mây như mọi mô hình ngoài máy. Cả hai là lỗi hạ tầng
        (``fault=None``): không thử lại, không đưa tin vào hàng "Cần người xem". Mô hình đã biết là đám mây (tên, địa chỉ,
        hay câu trả lời trước của Ollama) thì để cổng POL-003 và chế độ vận hành ở tầng trên quyết.
        """
        if self._cloud is not None:
            return
        remote = _served_remotely(self._url, self._locality_model, self._timeout)
        if remote is None:
            self._unreachable_until = time.monotonic() + UNREACHABLE_RECHECK_S
            raise LlmError("ollama: không kết nối được, chưa gửi tin")
        self._cloud = remote
        if remote:
            raise LlmError("ollama: mô hình chạy ở máy khác, tin này không gửi (POL-003)")


class OllamaClient(OllamaLocality):
    """Gọi ``/api/chat`` với ``format`` = JSON Schema (structured outputs của Ollama)."""

    provider = "ollama"

    def __init__(self, url: str, model: str, timeout_s: float = 60.0) -> None:
        self._url = url.rstrip("/")
        self._model = model
        self._timeout = timeout_s
        self._init_locality(self._url, model, timeout_s)

    def model_for(self, large: bool) -> str:
        return self._model  # máy demo chỉ có một mô hình cục bộ

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        # Nhiệt độ 0 trả lại y hệt đầu ra hỏng: lượt thử lại dùng nhiệt độ thấp và hạt giống riêng, vẫn lặp lại được.
        options = {"temperature": 0.3, "seed": attempt} if attempt else {"temperature": 0}
        self._confirm_here_before_sending()
        body = {
            "model": self._model,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": text}],
            "format": LlmFields.model_json_schema(),
            "stream": False,
            "think": False,
            "options": options,
        }
        try:
            resp = httpx.post(f"{self._url}/api/chat", json=body, timeout=self._timeout)
            resp.raise_for_status()
            data = resp.json()
            fields = LlmFields.model_validate_json(data["message"]["content"])
            # F25 T011: số token của Ollama /api/chat không stream (research R5).
            report_usage(data.get("prompt_eval_count"), data.get("eval_count"))
            return fields
        except httpx.HTTPError as exc:
            raise LlmError(f"ollama: {exc}", fault=_timed_out(exc)) from exc
        except (KeyError, TypeError, ValueError) as exc:
            raise LlmError(f"ollama: {exc}", fault="sai_cau_truc") from exc


class AnthropicClient:
    """Claude qua SDK chính thức. Chỉ dùng ở chế độ ONLINE/DEGRADED, sau khi POL-003 cho phép."""

    provider = "anthropic"
    cloud = True

    def __init__(self, small: str, large: str, timeout_s: float = 60.0) -> None:
        try:
            import anthropic  # pyright: ignore[reportMissingImports]  # tùy chọn: uv sync --extra cloud
        except ImportError as exc:  # pragma: no cover
            raise LlmError("chưa cài gói anthropic (uv sync --extra cloud)") from exc
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(timeout=timeout_s, max_retries=2)
        self._small, self._large = small, large

    def model_for(self, large: bool) -> str:
        return self._large if large else self._small

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        a = self._anthropic
        try:
            resp = self._client.messages.parse(
                model=self.model_for(large),
                max_tokens=2048,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": text}],
                output_config={"effort": "low"},
                output_format=LlmFields,
            )
        except (a.APIStatusError, a.APIConnectionError) as exc:
            late = isinstance(exc, a.APITimeoutError)
            raise LlmError(f"anthropic: {exc}", fault="het_thoi_gian" if late else None) from exc
        if resp.stop_reason == "refusal" or resp.parsed_output is None:
            # Không dùng fallback mô hình phía máy chủ: phương án dự phòng của hệ thống là bộ quy tắc.
            fault: LlmFault = "loi_mo_hinh" if resp.stop_reason == "refusal" else "sai_cau_truc"
            raise LlmError(f"anthropic: không có đầu ra hợp lệ (stop_reason={resp.stop_reason})", fault=fault)
        usage = getattr(resp, "usage", None)
        report_usage(getattr(usage, "input_tokens", None), getattr(usage, "output_tokens", None))  # F25 T011
        return resp.parsed_output


def _strict_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """Lược đồ ``LlmFields`` theo yêu cầu chế độ strict của Structured Outputs: mọi trường bắt buộc, cấm trường lạ,
    bỏ ``default`` (trường có mặc định như ``contact_lost`` vẫn phải được mô hình điền rõ)."""

    def fix(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                node["required"] = list(node["properties"])
                node["additionalProperties"] = False
            node.pop("default", None)
            for value in node.values():
                fix(value)
        elif isinstance(node, list):
            for value in node:
                fix(value)

    out = copy.deepcopy(schema)
    fix(out)
    return out


# Thử lại có giới hạn (AGENTS.md bất biến 1; kien-truc mục 3: tối đa hai lần thử lại). Thử lại khi lỗi có thể khác ở
# lượt sau: lỗi tạm thời của mạng hay máy chủ (hết giờ, lỗi kết nối, HTTP 408, 409, 429, 5xx: cùng tập mã mà SDK OpenAI
# và Anthropic tự thử lại) và đầu ra sai lược đồ hay sai hình dạng. Không thử lại khi mô hình từ chối hay HTTP 4xx khác
# (khóa sai, không có mô hình): lượt sau cũng thế. Ba lượt, mỗi lượt tới ``llm_timeout_s``: đúng mức mà
# ``_ORDER_WAIT_LLM_CALLS`` của CommandCenter đã tính cho một lời gọi.
_OPENAI_ATTEMPTS = 3
_RETRY_STATUS = frozenset({408, 409, 429})
_RETRY_BACKOFF_S = (0.5, 1.0)
_sleep = time.sleep  # kiểm thử thay hàm này để khỏi chờ


class _RetryableLlmError(LlmError):
    """Lỗi của một lượt gọi mà lượt sau có thể khác (lỗi tạm thời, đầu ra sai lược đồ)."""


def _chat_completions_url(base_url: str) -> str:
    """``{base_url}/chat/completions``, sau khi từ chối các URL làm lộ khóa API hay văn bản tin.

    Từ chối: không phải http(s); ``http`` tới máy khác (khóa và tin đi dạng rõ qua mạng; ``http`` chỉ cho máy chủ trên
    chính máy này, cùng quy tắc với Ollama); URL có tên đăng nhập, mật khẩu, truy vấn hay mảnh ``#`` (khóa nhét vào URL
    sẽ hiện trong log của httpx). Thông báo lỗi không chép URL.
    """
    try:
        url = httpx.URL(base_url.strip())
    except httpx.InvalidURL as exc:
        raise LlmError("openai: CUUNAN_OPENAI_BASE_URL không phải URL hợp lệ") from exc
    if url.scheme not in {"http", "https"} or not url.host:
        raise LlmError("openai: CUUNAN_OPENAI_BASE_URL phải có dạng https://<máy>/<đường dẫn>")
    if url.userinfo or url.query or url.fragment:
        raise LlmError(
            "openai: CUUNAN_OPENAI_BASE_URL không được chứa tên đăng nhập, khóa, truy vấn hay mảnh '#'"
        )
    if url.scheme == "http" and not _this_machine(str(url)):
        raise LlmError(
            "openai: CUUNAN_OPENAI_BASE_URL tới máy khác phải dùng https (khóa API không đi dạng rõ)"
        )
    return str(url).rstrip("/") + "/chat/completions"


class OpenAICompatibleClient:
    """``POST {base_url}/chat/completions`` qua ``httpx`` (không thêm SDK). Dùng cho OpenAI hoặc cổng tương thích.

    Là nhà cung cấp ĐÁM MÂY: ``ExtractionService`` chặn ở OFFLINE và hỏi POL-003 trước mỗi lời gọi. Đầu ra luôn qua
    ``LlmFields.model_validate_json`` (cấm trường lạ). Lỗi tạm thời và đầu ra sai được thử lại tối đa hai lần; sau đó
    mọi lỗi, kể cả phản hồi sai hình dạng bất kỳ, thành ``LlmError`` để dịch vụ rơi về bộ quy tắc. Thông báo lỗi không
    chép khóa API, URL, văn bản tin hay đầu ra của mô hình vì nó được ghi vào nhật ký quyết định. Khóa giữ trong
    ``SecretStr`` và chỉ ghép vào header lúc gửi.
    """

    provider = "openai"
    cloud = True  # luôn coi là đám mây, kể cả khi base_url trỏ về máy này: OFFLINE không gọi, chế độ khác qua POL-003

    def __init__(
        self,
        base_url: str,
        api_key: str,
        small: str,
        large: str = "",
        timeout_s: float = 60.0,
        response_format: Literal["json_schema", "json_object"] = "json_schema",
    ) -> None:
        if not api_key:
            raise LlmError("openai: chưa có khóa API (đặt CUUNAN_OPENAI_API_KEY trong backend/.env)")
        if not small:
            raise LlmError("openai: chưa chọn mô hình (đặt CUUNAN_OPENAI_MODEL_SMALL)")
        self._url = _chat_completions_url(base_url)
        self._key = SecretStr(api_key.strip())
        self._small, self._large = small, large or small
        self._timeout = timeout_s
        self._format = response_format

    def model_for(self, large: bool) -> str:
        return self._large if large else self._small

    def _request(self, text: str, large: bool) -> dict[str, Any]:
        schema = _strict_schema(LlmFields.model_json_schema())
        system = SYSTEM_PROMPT
        if self._format == "json_schema":
            response_format: dict[str, Any] = {
                "type": "json_schema",
                "json_schema": {"name": "llm_fields", "schema": schema, "strict": True},
            }
        else:  # chế độ JSON cũ: lời nhắc phải có chữ "JSON" và tự mô tả lược đồ
            response_format = {"type": "json_object"}
            system += (
                "\nChỉ trả về MỘT đối tượng JSON đúng lược đồ sau, không thêm chữ nào khác:\n"
                + json.dumps(schema, ensure_ascii=False)
            )
        return {
            "model": self.model_for(large),
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}],
            "response_format": response_format,
            # Không gửi temperature: một số mô hình suy luận chỉ nhận giá trị mặc định và trả HTTP 400. Tính lặp lại
            # đến từ bộ đệm (khóa gồm nhà cung cấp, mô hình, phiên bản lời nhắc, văn bản), không từ nhiệt độ.
        }

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        body = self._request(text, large)
        for tried in range(_OPENAI_ATTEMPTS - 1):
            try:
                return self._attempt(body)
            except _RetryableLlmError as exc:
                log.warning("%s (lượt %d/%d), thử lại", exc, tried + 1, _OPENAI_ATTEMPTS)
                _sleep(_RETRY_BACKOFF_S[tried])
        try:
            return self._attempt(body)
        except LlmError as exc:  # lượt cuối: lỗi đi thẳng ra, dịch vụ rơi về bộ quy tắc và không thử lại nữa
            exc.attempts = _OPENAI_ATTEMPTS
            raise

    def _attempt(self, body: dict[str, Any]) -> LlmFields:
        headers = {"Authorization": f"Bearer {self._key.get_secret_value()}"}
        try:
            resp = httpx.post(self._url, json=body, headers=headers, timeout=self._timeout)
            resp.raise_for_status()
            payload = resp.json()
            message = payload["choices"][0]["message"]
            if not isinstance(message, dict):
                raise _RetryableLlmError(
                    "openai: phản hồi không đúng định dạng (message)", fault="sai_cau_truc"
                )
            if message.get("refusal"):
                raise LlmError("openai: mô hình từ chối trả lời", fault="loi_mo_hinh")
            content = message.get("content")
            if not isinstance(content, str):
                raise _RetryableLlmError("openai: phản hồi không có nội dung", fault="sai_cau_truc")
            fields = LlmFields.model_validate_json(content)
            usage = payload.get("usage")
            if isinstance(usage, dict):
                report_usage(usage.get("prompt_tokens"), usage.get("completion_tokens"))
            return fields
        except LlmError:
            raise
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            error = _RetryableLlmError if status in _RETRY_STATUS or status >= 500 else LlmError
            raise error(f"openai: HTTP {status}") from exc
        except httpx.HTTPError as exc:
            raise _RetryableLlmError(
                f"openai: lỗi kết nối ({type(exc).__name__})", fault=_timed_out(exc)
            ) from exc
        except ValidationError as exc:
            raise _RetryableLlmError(
                f"openai: đầu ra sai lược đồ ({exc.error_count()} lỗi)", fault="sai_cau_truc"
            ) from exc
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            raise _RetryableLlmError(
                f"openai: phản hồi không đúng định dạng ({type(exc).__name__})", fault="sai_cau_truc"
            ) from exc


class JsonCache:
    """Bộ đệm kết quả LLM trên đĩa. Kết quả lấy từ đây được gắn nhãn ``cached`` trên giao diện.

    Bộ đệm chỉ để tăng tốc, nên lỗi của nó không bao giờ được làm mất tin (F07 AC-F07-07, F27 AC-F27-05):

    * Tệp ghi dở, không đọc được hoặc không phải đối tượng JSON: bắt đầu rỗng, một cảnh báo cho lần nạp đó. Tệp ghi
      được mà đọc ra byte nhưng hỏng thì được chép sang ``<tên>.corrupt`` TRƯỚC lần ghi đầu (hợp đồng cache-format của
      F07): lần ghi sau thay tệp hỏng, bản chép còn lại để kiểm tra. Đã có bản cùng nội dung thì không chép lại; bản
      khác nội dung không bị đè mà sang ``<tên>.corrupt.1``, ``.2``… Hạt chỉ đọc không bao giờ được chép.
    * Mục sai lược đồ (thiếu mã mô hình, trường lạ, kiểu sai): coi là chưa có, một cảnh báo đếm số mục. Mục đó của tệp
      ghi được vẫn được giữ nguyên trong tệp khi ghi lại (ví dụ mục của một nhánh có thêm trường), trừ khi ``put`` ghi
      đè đúng khóa đó.
    * ``seed``: bản hạt chỉ đọc (bộ đệm làm nóng đi kèm gói, ví dụ ``/data/cache`` trong ảnh API). Được nạp trước, mục
      của tệp ghi được đè lên; hạt không bao giờ bị ghi.
    * Ghi qua tệp tạm cùng thư mục rồi ``os.replace``: tắt máy giữa chừng không để lại tệp dở. Không ghi được
      (``OSError``: không có quyền, đĩa đầy, đường dẫn nằm dưới một tệp) thì giữ kết quả trong bộ nhớ và cảnh báo một
      lần cho tới khi ghi lại được.
    """

    def __init__(self, path: Path | None, seed: Path | None = None) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._write_failing = False  # đã cảnh báo lỗi ghi; báo lại khi ghi được rồi hỏng lần nữa
        self._data: dict[str, dict] = {}
        self._kept: dict[
            str, object
        ] = {}  # mục sai lược đồ của tệp ghi được: không dùng, nhưng không xóa khỏi tệp
        if seed is not None and seed != path:
            self._data.update(self._load(seed, kind="hạt")[0])
        if path is not None:
            good, self._kept = self._load(path, kind="ghi được", writable=True)
            self._data.update(good)

    @staticmethod
    def _load(path: Path, *, kind: str, writable: bool = False) -> tuple[dict[str, dict], dict[str, object]]:
        """(mục đúng lược đồ, mục sai lược đồ) của một tệp; tệp hỏng cho ({}, {})."""
        blob: bytes | None = None
        try:
            if not path.exists():
                if kind == "hạt":
                    log.info("không có bộ đệm LLM hạt ở %s: bắt đầu không có kết quả làm sẵn", path)
                return {}, {}
            blob = path.read_bytes()
            raw = json.loads(blob.decode("utf-8"))
        except (OSError, ValueError) as exc:  # ValueError gồm JSONDecodeError và UnicodeDecodeError
            log.warning(
                "bộ đệm LLM (%s) %s hỏng hoặc không đọc được (%s): bỏ qua, coi như chưa có kết quả nào%s",
                kind,
                path,
                type(exc).__name__,
                _quarantine_note(path, blob) if writable else "",
            )
            return {}, {}
        if not isinstance(raw, dict):
            log.warning(
                "bộ đệm LLM (%s) %s không phải đối tượng JSON (%s): bỏ qua, coi như chưa có kết quả nào%s",
                kind,
                path,
                type(raw).__name__,
                _quarantine_note(path, blob) if writable else "",
            )
            return {}, {}
        good = {k: v for k, v in raw.items() if _cache_entry(v) is not None}
        bad = {k: v for k, v in raw.items() if k not in good}
        if bad:
            log.warning(
                "bộ đệm LLM (%s) %s: %d mục sai lược đồ, coi là chưa có%s (%d mục còn dùng)",
                kind,
                path,
                len(bad),
                ", vẫn giữ trong tệp" if writable else "",
                len(good),
            )
        return good, bad

    @staticmethod
    def key(provider: str, model: str, text: str) -> str:
        """sha256(provider | model | PROMPT_VERSION | dấu vân tay lời nhắc và lược đồ | văn bản đã che)."""
        raw = f"{provider}|{model}|{PROMPT_VERSION}|{prompt_fingerprint()}|{text}"
        return hashlib.sha256(raw.encode()).hexdigest()

    def get(self, key: str) -> tuple[LlmFields, str] | None:
        hit = self._data.get(key)
        if hit is None:
            return None
        entry = _cache_entry(hit)
        if entry is None:  # chỉ lọt vào được khi bộ nhớ bị sửa ngoài put(); vẫn là chưa có, không ném lỗi
            log.warning("bộ đệm LLM: mục %s… sai lược đồ, coi là chưa có", key[:12])
        return entry

    def put(self, key: str, fields: LlmFields, model: str) -> None:
        with self._lock:
            self._data[key] = {"fields": fields.model_dump(mode="json"), "model": model}
            self._kept.pop(key, None)
            if self._path is not None:
                self._write(self._path)

    def _write(self, path: Path) -> None:
        """Ghi toàn bộ bộ đệm qua tệp tạm rồi đổi tên. Gọi khi đang giữ ``_lock``."""
        tmp: Path | None = None
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            data = json.dumps({**self._kept, **self._data}, ensure_ascii=False, indent=1)
            fd, name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
            tmp = Path(name)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            # mkstemp tạo tệp 0600: tệp bộ đệm làm nóng còn được chép vào ảnh (thuộc root) làm hạt cho người dùng app
            os.chmod(tmp, 0o644)
            os.replace(tmp, path)
            tmp = None
        except OSError as exc:
            if not self._write_failing:
                log.warning(
                    "không ghi được bộ đệm LLM %s (%s: %s): kết quả vẫn dùng từ bộ nhớ, mất khi khởi động lại",
                    path,
                    type(exc).__name__,
                    exc,
                )
            self._write_failing = True
            return
        finally:
            if tmp is not None:
                with contextlib.suppress(OSError):
                    tmp.unlink()
        self._write_failing = False

    def __len__(self) -> int:
        return len(self._data)


def _quarantine_note(path: Path, blob: bytes | None) -> str:
    """Chép tệp bộ đệm hỏng sang ``<tên>.corrupt`` (hoặc ``.corrupt.N`` khi tên đó đã giữ nội dung khác) và trả phần
    đuôi của cảnh báo. Chỉ là cố gắng tốt nhất: không đọc được byte nào hay không chép được thì nói vậy, không ném lỗi."""
    if blob is None:
        return ""
    try:
        for n in range(100):
            target = path.with_name(f"{path.name}.corrupt" + (f".{n}" if n else ""))
            try:
                with open(target, "xb") as fh:  # "x": không bao giờ đè một bản đã chép
                    fh.write(blob)
            except FileExistsError:
                if target.read_bytes() == blob:
                    return f"; bản hỏng đã giữ ở {target}"
                continue
            return f"; bản hỏng chép sang {target}"
    except OSError as exc:
        return f"; không chép được bản hỏng ({type(exc).__name__})"
    return "; không chép bản hỏng (đã có quá nhiều bản .corrupt)"


def _cache_entry(value: object) -> tuple[LlmFields, str] | None:
    """Một mục bộ đệm đúng lược đồ, hoặc None (mục hỏng được coi là chưa có)."""
    if not isinstance(value, dict):
        return None
    model = value.get("model")
    if not isinstance(model, str) or not model:
        return None
    try:
        return LlmFields.model_validate(value.get("fields")), model
    except ValidationError:
        return None
