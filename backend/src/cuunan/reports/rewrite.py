"""Viết lại văn báo cáo nhanh bằng mô hình, có bộ kiểm số (F17 T026, research R7, AG2).

Mô hình chỉ đổi câu chữ, không đổi số. Đầu vào chỉ là bảng số tổng hợp và phần thân văn mẫu đã điền: không mã phiếu,
tọa độ, tên người, số điện thoại hay văn tin gốc. Đầu ra bị loại cả văn, và báo cáo dùng văn mẫu, khi:

- chưa bật ``sitrep_rewrite_enabled`` hoặc đang OFFLINE (chỉ ONLINE, DEGRADED mới gọi);
- mô hình chạy ngoài máy này mà POL-003 không cho gửi (``GOI_LLM_DAM_MAY``);
- mô hình lỗi, trả văn rỗng, quá dài, hay chép nhãn/neo do hệ thống ghi;
- văn có một số không có trong bảng số (``SitRepNumbers.allowed_numbers``), kể cả số có dấu chấm ngăn nghìn.

Mọi trường hợp đều có lý do bằng tiếng Việt để ghi vào ``REPORT:NHAP``. Văn được nhận mang nhãn
``MODEL_TEXT_LABEL`` kèm tên mô hình; ``SitRep`` kiểm lại số của phần do mô hình viết khi tạo bản (validator).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FuturesTimeout
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from pydantic import SecretStr

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.models import MODEL_TEXT_LABEL, SitRepNumbers, model_text_numbers
from cuunan.extraction.llm import LlmError, OllamaLocality, _chat_completions_url

log = logging.getLogger(__name__)

REWRITE_VERSION = "sitrep-rewrite-2026.12.11.1"
MAX_REPLY_CHARS = 4000
TABLE_HEADING = "BẢNG SỐ:"
BODY_HEADING = "BẢN MẪU ĐÃ ĐIỀN:"
SYSTEM_PROMPT = (
    "Bạn viết lại phần thân báo cáo nhanh tình hình cứu nạn bằng tiếng Việt cho Ban Chỉ huy Phòng thủ dân sự cấp xã.\n"
    "- Chỉ dùng các số có trong BẢNG SỐ. Không thêm số, ước tính, tỉ lệ, ngày giờ, tên người, địa chỉ hay mã phiếu.\n"
    "- Giữ đủ mọi ý của BẢN MẪU ĐÃ ĐIỀN, đúng thứ tự, mỗi ý một dòng đánh số 1., 2., 3.…\n"
    "- Viết gọn, rõ, giọng báo cáo hành chính. Chỉ trả về phần thân, không tiêu đề, không lời chào, không chân trang."
)
_SYSTEM_LINES = ("Neo nhật ký", "Thời điểm:", "Chế độ vận hành:", "DIỄN TẬP")


class TextWriter(Protocol):
    """Bộ viết văn tự do của một mô hình. ``cloud``: văn bản rời máy này (OFFLINE không gọi, chế độ khác qua POL-003)."""

    provider: str
    model: str

    @property
    def cloud(self) -> bool: ...

    def write(self, system: str, user: str) -> str: ...


def call_with_timeout(
    writer: TextWriter, system: str, user: str, timeout_s: float
) -> tuple[str | None, str | None]:
    """Gọi mô hình với thời hạn: (văn, ``None``) hoặc (``None``, mã lỗi). Dùng cho lý do xếp mức (F11), phân xử cặp (F09)."""
    pool = ThreadPoolExecutor(max_workers=1)
    fut = pool.submit(writer.write, system, user)
    try:
        return fut.result(timeout=timeout_s), None
    except FuturesTimeout:
        return None, "timeout"
    except Exception:
        return None, "model_error"
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


@dataclass(frozen=True)
class RewriteOutcome:
    body: str | None  # None: dùng văn mẫu
    model: str | None
    reason: str


def model_input(numbers: dict[str, Any], body: str) -> str:
    """Lời gửi mô hình: bảng số (bỏ thời điểm) rồi phần thân mẫu. Phần thân luôn đứng cuối."""
    table = {k: v for k, v in numbers.items() if k != "at"}
    return f"{TABLE_HEADING}\n{json.dumps(table, ensure_ascii=False)}\n\n{BODY_HEADING}\n{body}"


def stray_numbers(text: str, numbers: dict[str, Any]) -> list[int]:
    """Các số trong văn không có trong bảng số (R7). Rỗng là văn dùng được."""
    allowed = SitRepNumbers.model_validate(numbers).allowed_numbers()
    return sorted(set(model_text_numbers(text)) - allowed)


def rewrite_sitrep(
    numbers: dict[str, Any],
    body: str,
    *,
    writer: TextWriter | None,
    mode: OperatingMode,
    enabled: bool,
    cloud_check: Callable[[str], str | None],
) -> RewriteOutcome:
    """Thử viết lại ``body``. ``cloud_check(văn gửi đi)`` trả lý do chặn của POL-003, hoặc None nếu được gửi."""
    if not enabled:
        return RewriteOutcome(None, None, "không bật viết lại (sitrep_rewrite_enabled=false): dùng văn mẫu")
    if mode not in (OperatingMode.ONLINE, OperatingMode.DEGRADED):
        return RewriteOutcome(None, None, f"chế độ {mode.value}: không gọi mô hình, dùng văn mẫu")
    if writer is None:
        return RewriteOutcome(None, None, "chưa cấu hình mô hình viết lại: dùng văn mẫu")
    user = model_input(numbers, body)
    if writer.cloud:
        blocked = cloud_check(user)
        if blocked is not None:
            return RewriteOutcome(
                None, None, f"POL-003 không cho gửi mô hình ngoài máy: {blocked}; dùng văn mẫu"
            )
    try:
        reply = writer.write(SYSTEM_PROMPT, user)
    except Exception as exc:
        log.warning("viết lại báo cáo nhanh thất bại: %s", type(exc).__name__)
        return RewriteOutcome(None, None, f"mô hình {writer.model} lỗi ({type(exc).__name__}): dùng văn mẫu")
    reply = (reply or "").strip()
    if not reply:
        return RewriteOutcome(None, None, f"mô hình {writer.model} trả văn rỗng: dùng văn mẫu")
    if len(reply) > MAX_REPLY_CHARS:
        return RewriteOutcome(
            None, None, f"văn của mô hình dài {len(reply)} ký tự, quá {MAX_REPLY_CHARS}: dùng văn mẫu"
        )
    if MODEL_TEXT_LABEL in reply or any(
        line.strip().startswith(_SYSTEM_LINES) for line in reply.splitlines()
    ):
        return RewriteOutcome(None, None, "văn của mô hình chép dòng do hệ thống ghi: dùng văn mẫu")
    extra = stray_numbers(reply, numbers)
    if extra:
        shown = ", ".join(str(n) for n in extra[:10])
        return RewriteOutcome(
            None, None, f"văn của mô hình có số không có trong bảng số ({shown}): dùng văn mẫu"
        )
    return RewriteOutcome(reply, writer.model, "mọi số trong văn đã đối chiếu với bảng số")


def model_label(model: str) -> str:
    return f"{MODEL_TEXT_LABEL} ({model}); mọi số đã đối chiếu với bảng số."


class OllamaWriter(OllamaLocality):
    provider = "ollama"

    def __init__(self, url: str, model: str, timeout_s: float = 60.0) -> None:
        self._url = url.rstrip("/")
        self.model = model
        self._timeout = timeout_s
        self._init_locality(self._url, model, timeout_s)

    def write(self, system: str, user: str) -> str:
        self._confirm_here_before_sending()  # PR #208: chỉ gửi khi Ollama đã xác nhận mô hình chạy ở máy này
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "stream": False,
            "think": False,
            "options": {"temperature": 0},
        }
        try:
            resp = httpx.post(f"{self._url}/api/chat", json=body, timeout=self._timeout)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise LlmError(f"ollama: {type(exc).__name__}") from exc
        if not isinstance(content, str):
            raise LlmError("ollama: phản hồi không có văn")
        return content


class OpenAICompatibleWriter:
    """Luôn coi là đám mây, giống ``OpenAICompatibleClient``. Thông báo lỗi không chép khóa, URL hay văn."""

    provider = "openai"
    cloud = True

    def __init__(self, base_url: str, api_key: str, model: str, timeout_s: float = 60.0) -> None:
        if not api_key or not model:
            raise LlmError("openai: chưa có khóa API hoặc chưa chọn mô hình")
        self._url = _chat_completions_url(base_url)
        self._key = SecretStr(api_key.strip())
        self.model = model
        self._timeout = timeout_s

    def write(self, system: str, user: str) -> str:
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        headers = {"Authorization": f"Bearer {self._key.get_secret_value()}"}
        try:
            resp = httpx.post(self._url, json=body, headers=headers, timeout=self._timeout)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise LlmError(f"openai: {type(exc).__name__}") from exc
        if not isinstance(content, str):
            raise LlmError("openai: phản hồi không có văn")
        return content


class AnthropicWriter:
    provider = "anthropic"
    cloud = True

    def __init__(self, model: str, timeout_s: float = 60.0) -> None:
        try:
            import anthropic  # pyright: ignore[reportMissingImports]  # tùy chọn: uv sync --extra cloud
        except ImportError as exc:  # pragma: no cover
            raise LlmError("chưa cài gói anthropic (uv sync --extra cloud)") from exc
        self._anthropic = anthropic
        self._client = anthropic.Anthropic(timeout=timeout_s, max_retries=2)
        self.model = model

    def write(self, system: str, user: str) -> str:  # pragma: no cover — cần khóa và mạng
        a = self._anthropic
        try:
            resp = self._client.messages.create(
                model=self.model, max_tokens=2048, system=system, messages=[{"role": "user", "content": user}]
            )
        except (a.APIStatusError, a.APIConnectionError) as exc:
            raise LlmError(f"anthropic: {type(exc).__name__}") from exc
        if resp.stop_reason == "refusal":
            raise LlmError("anthropic: mô hình từ chối")
        return "".join(block.text for block in resp.content if block.type == "text")


def make_text_writer(s: Settings) -> TextWriter | None:
    """Bộ viết theo cùng nhà cung cấp mô hình đã cấu hình cho trích xuất (F07); mô hình nhỏ là đủ cho việc đổi câu."""
    try:
        if s.llm_provider == LlmProvider.OLLAMA:
            return OllamaWriter(s.ollama_url, s.ollama_model, s.llm_timeout_s)
        if s.llm_provider == LlmProvider.OPENAI:
            return OpenAICompatibleWriter(
                s.openai_base_url, s.openai_api_key.get_secret_value(), s.openai_model_small, s.llm_timeout_s
            )
        if s.llm_provider == LlmProvider.ANTHROPIC:
            return AnthropicWriter(s.anthropic_model_small, s.llm_timeout_s)
    except LlmError:
        log.warning("không tạo được bộ viết lại báo cáo nhanh; dùng văn mẫu")
    return None
