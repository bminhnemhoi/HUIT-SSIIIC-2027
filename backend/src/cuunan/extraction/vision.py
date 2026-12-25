"""Mô tả ảnh bằng mô hình đọc ảnh CỤC BỘ (F21 T017, T029; contracts/vision-output.md).

Ảnh chứa dữ liệu cá nhân không che được (mặt người, biển số, nhà), nên không có máy khách đám mây nào cho ảnh: chỉ
Ollama trên máy này, và mô hình mang nhãn ``cloud`` bị từ chối ngay khi dựng. Đầu ra của mô hình qua lược đồ
``VisionFields`` và validator ngữ nghĩa (bất biến 1); hỏng thì thử lại tối đa hai lần, rồi trả lý do để bên gọi gắn cờ
"chưa mô tả được". Không có giá trị mặc định nào được điền thay cho trường thiếu.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import logging
import os
import threading
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

import httpx
from PIL import Image, ImageOps
from pydantic import ValidationError

from cuunan.domain.enums import ResultSource
from cuunan.domain.models import new_id
from cuunan.extraction.image_models import (
    VISION_PROMPT_VERSION,
    ImageAttachment,
    ImageObservation,
    VisionFields,
)
from cuunan.extraction.llm import _cloud_model, _this_machine

if TYPE_CHECKING:
    from cuunan.config import Settings

log = logging.getLogger(__name__)

MAX_SIDE = 1024  # [Mục tiêu] cạnh dài của ảnh gửi cho mô hình; ảnh lưu trong kho giữ cỡ gốc
NO_MODEL = "không có mô hình đọc ảnh trên máy"
UNREACHABLE = "không gọi được mô hình đọc ảnh"

VISION_SYSTEM_PROMPT = f"""Bạn mô tả ảnh người dân gửi kèm tin kêu cứu trong mưa lũ ở Việt Nam ({VISION_PROMPT_VERSION}).
Chỉ trả JSON đúng lược đồ. Quy tắc:
- Chỉ tả cái nhìn thấy trong ảnh. Không đoán địa điểm, không đoán thời gian.
- Không đọc ra biển số xe, số điện thoại, tên người hay chữ trên giấy tờ.
- Trường nào không nhìn rõ thì ghi khong_ro; people_visible để null nếu không đếm chắc được.
- Chỉ đếm người khi thấy rõ. on_roof = co chỉ khi thấy người trên mái nhà.
- water_level theo mực nước so với người hoặc nhà trong ảnh.
- repost_signs: ghi khung chụp màn hình, chữ chèn, biểu trưng chèn, viền hoặc ảnh ghép, dấu thời gian chèn nếu thấy.
- scene_vi: một hoặc hai câu tiếng Việt có dấu, tối đa 300 ký tự, chỉ tả cảnh; ảnh tối thì ghi "Ảnh tối, không nhìn rõ".
- confidence: mức chắc chắn của bạn về các trường trên, từ 0 đến 1."""


class VisionError(RuntimeError):
    """Một lần mô tả hỏng (mạng nội bộ, quá giờ, JSON sai, validator từ chối). Thông điệp là lý do ngắn tiếng Việt."""


class VisionClient(Protocol):
    provider: str  # chỉ "ollama" hoặc "fake"

    def model_name(self) -> str: ...

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields: ...


class OllamaVisionClient:
    """``POST {url}/api/chat`` với ảnh base64 và ``format`` = JSON Schema của ``VisionFields``."""

    provider = "ollama"

    def __init__(
        self, url: str, model: str, timeout_s: float = 60.0, *, local_hosts: tuple[str, ...] = ()
    ) -> None:
        if _cloud_model(model):
            raise ValueError(
                f"mô hình đọc ảnh '{model}' chạy trên máy chủ khác: ảnh chỉ được mô tả bằng mô hình cục bộ"
            )
        host = (httpx.URL(url).host or "").lower()
        if not (_this_machine(url) or host in local_hosts):
            raise ValueError(f"máy '{host}' không phải máy cục bộ: ảnh chỉ được mô tả bằng mô hình cục bộ")
        self._url = url.rstrip("/")
        self._model = model
        self._timeout = timeout_s

    def model_name(self) -> str:
        return self._model

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields:
        del mime  # ảnh luôn được gửi lại dưới dạng JPEG đã thu nhỏ
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": VISION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": "Mô tả ảnh theo lược đồ.",
                    "images": [_downscaled_b64(image_bytes)],
                },
            ],
            "format": VisionFields.model_json_schema(),
            "stream": False,
            "think": False,
            "options": {"temperature": 0},
        }
        try:
            resp = httpx.post(f"{self._url}/api/chat", json=body, timeout=self._timeout)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        except httpx.TimeoutException as exc:
            raise VisionError("quá thời gian") from exc
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
            raise VisionError(UNREACHABLE) from exc
        try:
            return VisionFields.model_validate_json(content)
        except ValidationError as exc:
            raise VisionError(_reason(exc)) from exc


def _reason(exc: ValidationError) -> str:
    return (
        "đầu ra mâu thuẫn" if any(e["type"] == "value_error" for e in exc.errors()) else "đầu ra sai cấu trúc"
    )


def _downscaled_b64(data: bytes) -> str:
    with Image.open(io.BytesIO(data)) as img:
        small = ImageOps.exif_transpose(img).convert("RGB")
        small.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        small.save(out, "JPEG", quality=85)
    return base64.b64encode(out.getvalue()).decode("ascii")


class FakeVisionClient:
    """Bộ mô tả giả cho kiểm thử: trả lần lượt từng phần tử, ném nếu phần tử là ngoại lệ; đếm số lần gọi."""

    provider = "fake"

    def __init__(
        self, responses: list[VisionFields | Exception], delay_s: float = 0, model: str = "fake-vision"
    ) -> None:
        self._responses = list(responses)
        self._delay = delay_s
        self._model = model
        self.calls = 0

    def model_name(self) -> str:
        return self._model

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields:
        del image_bytes, mime
        self.calls += 1
        if self._delay:
            time.sleep(self._delay)
        if not self._responses:
            raise VisionError("bộ mô tả giả hết câu trả lời")
        item = self._responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class VisionCache:
    """Bộ đệm mô tả ảnh: khóa băm → trường ``VisionFields`` và tên mô hình. Không chứa ảnh hay sha256 của ảnh.

    Tệp hỏng thì bắt đầu rỗng (bộ đệm chỉ để tăng tốc, không được làm mất tin). Ghi qua tệp tạm rồi ``os.replace``.
    Chỉ quan sát hợp lệ được đưa vào; lần hỏng không được đệm để lần chạy sau thử lại.
    """

    def __init__(self, path: Path | None) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._data: dict[str, dict] = {}
        if path is not None and path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                log.warning("bộ đệm mô tả ảnh %s hỏng: bắt đầu rỗng", path.name)
            else:
                if isinstance(loaded, dict):
                    self._data = {k: v for k, v in loaded.items() if isinstance(v, dict)}

    @staticmethod
    def key(model: str, prompt_version: str, image_sha256: str) -> str:
        return hashlib.sha256(f"vision|{model}|{prompt_version}|{image_sha256}".encode()).hexdigest()

    def get(self, key: str) -> tuple[VisionFields, str] | None:
        entry = self._data.get(key)
        if entry is None:
            return None
        try:
            return VisionFields.model_validate(entry.get("fields")), str(entry["model"])
        except (ValidationError, KeyError):
            return None  # mục sai lược đồ (phiên bản cũ): coi như chưa có

    def put(self, key: str, fields: VisionFields, model: str) -> None:
        with self._lock:
            self._data[key] = {"fields": fields.model_dump(mode="json"), "model": model}
            if self._path is None:
                return
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                tmp = self._path.with_name(f".{self._path.name}.{uuid.uuid4().hex}.tmp")
                tmp.write_text(
                    json.dumps(self._data, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8"
                )
                os.replace(tmp, self._path)
            except OSError:
                log.warning("không ghi được bộ đệm mô tả ảnh: giữ trong bộ nhớ")

    def __len__(self) -> int:
        return len(self._data)


def describe_image(
    att: ImageAttachment, data: bytes, client: VisionClient | None, cache: VisionCache, settings: Settings
) -> tuple[ImageObservation | None, str | None, int]:
    """Trả (quan sát, lý do lỗi, số lần gọi mô hình). Quan sát rỗng thì lý do có giá trị.

    Tiền điều kiện: ảnh đọc được, đã xóa EXIF, không vượt cỡ (bên gọi chỉ đưa ảnh ``describable``).
    """
    if not att.exif_stripped or att.mime == "khac" or att.size_bytes > settings.image_max_bytes:
        raise ValueError("chỉ mô tả ảnh đọc được, đã xóa EXIF và không vượt cỡ")
    if client is None:
        return None, NO_MODEL, 0
    model = client.model_name()
    key = VisionCache.key(model, VISION_PROMPT_VERSION, att.sha256)
    hit = cache.get(key)
    if hit is not None:
        return _observation(att, hit[0], ResultSource.CACHED, hit[1]), None, 0
    reason = "đầu ra sai cấu trúc"
    attempts = 0
    for _ in range(1 + settings.vision_max_retries):
        attempts += 1
        try:
            fields = client.describe(data, att.mime)
            fields = VisionFields.model_validate(
                fields.model_dump()
            )  # validator chạy lại dù client nào trả về
        except VisionError as exc:
            reason = str(exc) or reason
            continue
        except ValidationError as exc:
            reason = _reason(exc)
            continue
        cache.put(key, fields, model)
        return _observation(att, fields, ResultSource.LIVE, model), None, attempts
    return None, reason, attempts


def _observation(
    att: ImageAttachment, fields: VisionFields, source: ResultSource, model: str
) -> ImageObservation:
    return ImageObservation(
        **fields.model_dump(),
        image_id=att.image_id,
        evidence_id=new_id("ev"),
        source=source,
        model_version=model,
        prompt_version=VISION_PROMPT_VERSION,
        described_at=datetime.now(UTC),
    )


def make_vision_client(settings: Settings) -> VisionClient | None:
    """Máy khách đọc ảnh theo cấu hình; ``None`` khi tắt. Không có nhánh đám mây."""
    if settings.vision_provider != "ollama":
        return None
    return OllamaVisionClient(
        settings.vision_endpoint(),
        settings.vision_model,
        settings.vision_timeout_s,
        local_hosts=tuple(settings.local_hosts),
    )
