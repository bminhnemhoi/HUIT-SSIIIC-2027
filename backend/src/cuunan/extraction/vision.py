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
from typing import TYPE_CHECKING, Any, Protocol

import httpx
from PIL import Image, ImageOps, ImageStat
from pydantic import ValidationError

from cuunan.domain.enums import ResultSource
from cuunan.domain.models import new_id
from cuunan.extraction.image_models import (
    VISION_PROMPT_VERSION,
    ImageAttachment,
    ImageObservation,
    RepostSign,
    TriState,
    VisionFields,
    WaterLevel,
)
from cuunan.extraction.llm import _cloud_model, _this_machine

if TYPE_CHECKING:
    from cuunan.config import Settings

log = logging.getLogger(__name__)

MAX_SIDE = 1024  # [Mục tiêu] cạnh dài của mỗi ảnh gửi cho mô hình; ảnh lưu trong kho giữ cỡ gốc
# Mỗi phần phóng to lấy bao nhiêu chiều rộng và chiều cao của ảnh gốc. Mực nước: các phần chồng nhau một dải ở giữa, để cửa
# chính nằm giữa ảnh không bị cắt đôi. Đếm người: không chồng nhau, để không đếm một người hai lần.
WATER_ZOOM, SCENE_ZOOM = 0.55, 0.5
LOAD_TIMEOUT_S = 180.0  # [Mục tiêu] nạp mô hình lần đầu từ ổ đĩa, tính riêng với thời gian mô tả một ảnh
KEEP_ALIVE = "30m"  # giữ mô hình trong bộ nhớ giữa hai ảnh cách nhau vài phút
NO_MODEL = "không có mô hình đọc ảnh trên máy"
BLANK = "ảnh quá tối hoặc không có chi tiết"
MIN_CONTRAST = (
    8.0  # [Mục tiêu] độ lệch chuẩn mức xám; ảnh đêm chỉ có đèn pin của bộ phát triển thấp nhất là 22,7
)
UNREACHABLE = "không gọi được mô hình đọc ảnh"


class VisionError(RuntimeError):
    """Một lần mô tả hỏng (mạng nội bộ, quá giờ, JSON sai, validator từ chối). Thông điệp là lý do ngắn tiếng Việt."""


# Nhãn đưa cho mô hình chọn, khác mã nội bộ. Gemma 4 không phân biệt được các mã không dấu (``co``, ``khong``,
# ``khong_ro``) nên gần như luôn đáp ``khong_ro``; số đo ở specs/021-image-intake/research.md R-01.
WATER_QUESTIONS = (
    "building_visible",
    "ground_under_water",
    "wall_above_water",
    "bottom_of_door_visible",
    "window_sill_above_water",
)
YES_NO_LABELS = {"có": TriState.CO, "không": TriState.KHONG, "không rõ": TriState.KHONG_RO}
SIGN_LABELS = {
    "khung chụp màn hình điện thoại": RepostSign.KHUNG_CHUP_MAN_HINH,
    "chữ chèn lên ảnh": RepostSign.CHU_CHEN,
    "biểu trưng kênh chèn lên ảnh": RepostSign.BIEU_TRUNG_CHEN,
    "viền trắng hoặc ảnh ghép": RepostSign.VIEN_HOAC_GHEP_ANH,
    "ngày giờ in trên ảnh": RepostSign.DAU_THOI_GIAN_CHEN,
}

VISION_SYSTEM_PROMPT = f"""Bạn đọc ảnh người dân gửi kèm tin kêu cứu trong mưa lũ ở Việt Nam ({VISION_PROMPT_VERSION}).
Chỉ trả JSON đúng lược đồ. Chỉ ghi cái nhìn thấy trong ảnh. Không đoán địa điểm, thời gian.
Không chép biển số xe, số điện thoại, tên người, chữ trên giấy tờ.
Ảnh thứ nhất là toàn cảnh. Bốn ảnh sau là các phần phóng to của chính ảnh đó, để nhìn kỹ hơn; đừng đếm một người hai lần.
- scene_vi: một hoặc hai câu tiếng Việt có dấu, tối đa 300 ký tự, tả nhà, nước và người.
- people_visible: đếm số người trong ảnh. Không có ai thì 0. Chỉ ghi null khi ảnh quá tối hoặc quá mờ.
- people_on_roof: trong số đó, bao nhiêu người đang ngồi hoặc đứng trên mái nhà. Mái nhà có thể chỉ còn nhô lên
  khỏi mặt nước.
- boat_visible: có thuyền, ghe, xuồng không.
- structural_damage: tường có đổ hay mái có thủng, sập không.
- repost_signs: thứ được chèn thêm lên ảnh sau khi chụp. Ảnh chụp bình thường thì để danh sách rỗng.
- "không rõ" chỉ dùng khi ảnh tối, mờ hoặc bị che.
- confidence: mức chắc chắn từ 0 đến 1."""

# Mực nước hỏi ở lượt riêng: hỏi gộp với người và thuyền thì mô hình trả lời năm câu này kém hẳn (research.md R-01).
WATER_SYSTEM_PROMPT = """Bạn xem ảnh mưa lũ ở Việt Nam và trả lời về mực nước.
Chỉ trả JSON đúng lược đồ, chỉ ghi cái nhìn thấy trong ảnh.
Ảnh thứ nhất là toàn cảnh, bốn ảnh sau là phần phóng to của chính ảnh đó.
Trả lời từng câu hỏi, câu nào cũng nhìn lại ảnh."""
WATER_PROMPT = """Có thấy căn nhà nào không, kể cả khi chỉ còn mái?
Mặt đất quanh nhà hoặc quanh người có bị nước phủ không?
Có thấy tường nhà phía trên mặt nước không?
Có thấy chân cửa chính không?
Bệ cửa sổ có còn ở trên mặt nước không?"""


def _enum(labels: dict[str, Any]) -> dict[str, Any]:
    return {"type": "string", "enum": list(labels)}


# Câu mô tả đứng đầu: mô hình viết điều nó thấy trước khi chọn nhãn. Mọi trường bắt buộc, nên không trường nào bị bỏ trống
# mà không ai biết. "Trên mái" hỏi bằng số người: hỏi "có ai trên mái không" thì mô hình đáp "có" cả khi ảnh không có người.
_SEEN = {"type": "string", "enum": ["có", "không"]}
_COUNT = {"type": "integer", "minimum": 0, "maximum": 50}
VISION_PROPERTIES: dict[str, Any] = {
    "scene_vi": {"type": "string", "minLength": 1, "maxLength": 300},
    "people_visible": {"anyOf": [_COUNT, {"type": "null"}]},
    "people_on_roof": _COUNT,
    "boat_visible": _enum(YES_NO_LABELS),
    "structural_damage": _enum(YES_NO_LABELS),
    "repost_signs": {"type": "array", "items": _enum(SIGN_LABELS), "maxItems": 5},
    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
}


def _schema(properties: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


VISION_SCHEMA = _schema(VISION_PROPERTIES)
WATER_SCHEMA = _schema(dict.fromkeys(WATER_QUESTIONS, _SEEN))


def water_level(
    *,
    building_visible: bool,
    ground_under_water: bool,
    wall_above_water: bool,
    bottom_of_door_visible: bool,
    window_sill_above_water: bool,
) -> WaterLevel:
    """Bậc mực nước suy từ năm câu có/không về vật mốc.

    Để mô hình tự chọn bậc thì nó gần như luôn chọn một bậc cho mọi ảnh. Câu trả lời tự mâu thuẫn, hoặc không có nhà để
    so, thì là không rõ: không đoán thay."""
    if not building_visible:
        return WaterLevel.KHONG_RO if ground_under_water else WaterLevel.KHONG_THAY_NUOC
    if not ground_under_water:
        return WaterLevel.KHONG_THAY_NUOC if wall_above_water else WaterLevel.KHONG_RO
    if not wall_above_water:
        return WaterLevel.NGAP_TOI_MAI
    if bottom_of_door_visible:
        return WaterLevel.DUOI_DAU_GOI
    return WaterLevel.NGANG_HONG if window_sill_above_water else WaterLevel.NGANG_NGUC_TRO_LEN


def read_answer(*contents: str) -> VisionFields:
    """Ghép các câu trả lời của mô hình rồi đổi về ``VisionFields``. Thiếu trường, thừa trường hay nhãn lạ thì hỏng, không
    điền thay."""
    try:
        raw: dict[str, Any] = {}
        for content in contents:
            raw |= json.loads(content)
        if set(raw) != {*VISION_PROPERTIES, *WATER_QUESTIONS}:
            raise ValueError("thiếu hoặc thừa trường")
        people, on_roof = raw["people_visible"], raw.pop("people_on_roof")
        if on_roof > (people or 0):
            raise VisionError("đầu ra mâu thuẫn")
        seen = {q: {"có": True, "không": False}[raw.pop(q)] for q in WATER_QUESTIONS}
        seen["building_visible"] |= on_roof > 0  # có người trên mái thì có nhà
        fields = raw | {
            "water_level": WaterLevel.KHONG_RO if people is None else water_level(**seen),
            "on_roof": TriState.CO if on_roof else TriState.KHONG_RO if people is None else TriState.KHONG,
            "boat_visible": YES_NO_LABELS[raw["boat_visible"]],
            "structural_damage": YES_NO_LABELS[raw["structural_damage"]],
            "repost_signs": list(dict.fromkeys(SIGN_LABELS[s] for s in raw["repost_signs"])),
        }
    except (ValueError, KeyError, TypeError) as exc:
        raise VisionError("đầu ra sai cấu trúc") from exc
    try:
        return VisionFields.model_validate(fields)
    except ValidationError as exc:
        raise VisionError(_reason(exc)) from exc


class VisionClient(Protocol):
    provider: str  # chỉ "ollama" hoặc "fake"

    def model_name(self) -> str: ...

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields: ...


class OllamaVisionClient:
    """``POST {url}/api/chat`` hai lượt cho một ảnh: mực nước, rồi người, thuyền và hư hại. Cả hai trong một hạn giờ."""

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
        if _blank(image_bytes):
            raise VisionError(BLANK)
        self._load()
        deadline = time.monotonic() + self._timeout
        return read_answer(
            self._ask(
                WATER_SYSTEM_PROMPT, WATER_PROMPT, WATER_SCHEMA, views(image_bytes, WATER_ZOOM), deadline
            ),
            self._ask(
                VISION_SYSTEM_PROMPT,
                "Mô tả ảnh theo lược đồ.",
                VISION_SCHEMA,
                views(image_bytes, SCENE_ZOOM),
                deadline,
            ),
        )

    def _ask(
        self, system: str, question: str, schema: dict[str, Any], images: list[str], deadline: float
    ) -> str:
        left = deadline - time.monotonic()
        if left <= 0:
            raise VisionError("quá thời gian")
        body = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": question, "images": images},
            ],
            "format": schema,
            "stream": False,
            "think": False,
            "keep_alive": KEEP_ALIVE,
            "options": {"temperature": 0},
        }
        try:
            resp = httpx.post(f"{self._url}/api/chat", json=body, timeout=left)
            resp.raise_for_status()
            return str(resp.json()["message"]["content"])
        except httpx.TimeoutException as exc:
            raise VisionError("quá thời gian") from exc
        except (httpx.HTTPError, KeyError, ValueError, TypeError) as exc:
            raise VisionError(UNREACHABLE) from exc

    def _load(self) -> None:
        """Bảo Ollama nạp mô hình rồi mới tính giờ mô tả. Ollama hủy việc nạp khi bên gọi bỏ giữa chừng, nên nếu để lần
        nạp nằm trong thời gian chờ của một ảnh thì máy chậm sẽ hỏng cả ba lần thử. Đã nạp rồi thì trả lời ngay."""
        try:
            httpx.post(
                f"{self._url}/api/generate",
                json={"model": self._model, "keep_alive": KEEP_ALIVE},
                timeout=httpx.Timeout(LOAD_TIMEOUT_S, connect=self._timeout),
            ).raise_for_status()
        except httpx.HTTPError as exc:
            raise VisionError(UNREACHABLE) from exc


def _reason(exc: ValidationError) -> str:
    return (
        "đầu ra mâu thuẫn" if any(e["type"] == "value_error" for e in exc.errors()) else "đầu ra sai cấu trúc"
    )


def _blank(data: bytes) -> bool:
    """Ảnh đen kịt hay trắng xóa: mô hình vẫn trả lời "đất khô, không có ai", nên phải chặn trước khi hỏi."""
    with Image.open(io.BytesIO(data)) as img:
        gray = img.convert("L")
    gray.thumbnail((256, 256))
    return ImageStat.Stat(gray).stddev[0] < MIN_CONTRAST


def views(data: bytes, zoom: float) -> list[str]:
    """Toàn cảnh rồi bốn phần phóng to, dạng base64.

    Ollama ép mỗi ảnh còn khoảng 280 ô nhìn và không cho tăng, nên người ngồi trên mái ở xa chỉ còn vài ô. Gửi thêm bốn phần
    cắt từ ảnh gốc là cách duy nhất để mô hình nhìn kỹ hơn; số đo trước và sau ở research.md R-01."""
    with Image.open(io.BytesIO(data)) as img:
        full = ImageOps.exif_transpose(img).convert("RGB")
    w, h = full.size
    zw, zh = round(w * zoom), round(h * zoom)
    parts = [full.crop((x, y, x + zw, y + zh)) for y in (0, h - zh) for x in (0, w - zw)]
    out = []
    for part in (full, *parts):
        part.thumbnail((MAX_SIDE, MAX_SIDE))
        buf = io.BytesIO()
        part.save(buf, "JPEG", quality=90)
        out.append(base64.b64encode(buf.getvalue()).decode("ascii"))
    return out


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
