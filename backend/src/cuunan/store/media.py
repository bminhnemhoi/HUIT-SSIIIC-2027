"""Kho ảnh người dân gửi kèm tin (F21 T010; research.md R-04, R-06).

Mỗi ảnh đi qua đúng một chỗ trước mọi bước AI:

1. Giải mã base64. Định dạng đọc theo nội dung tệp, không theo ``mime`` người gửi khai. Chỉ nhận JPEG, PNG, WebP.
2. Đọc ``DateTimeOriginal`` (coi là giờ Việt Nam) và GPS. GPS cất vào ``PiiVault`` dạng ``pii://geo/…``; bản ghi ảnh
   chỉ giữ khóa, không bao giờ giữ tọa độ thô.
3. Áp xoay theo thẻ Orientation, rồi lưu lại KHÔNG kèm EXIF và ICC. Bản gốc chưa xóa không được ghi xuống đĩa.
4. Đặt tên tệp theo sha256 của bản đã xóa (chống trùng tệp), ghi nguyên tử.

Ảnh không đọc được hoặc quá cỡ vẫn được giữ làm tệp đính kèm, có ``problem``, và không được mô tả (FR-001): lời kêu cứu
không bao giờ bị từ chối vì ảnh. Hàm không giữ khóa kho sự vụ; ``ingest`` gọi trước khi lấy khóa.
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import io
import logging
import os
import threading
import uuid
import warnings
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

from PIL import Image, ImageOps

from cuunan.nlp.normalize import PiiVault

log = logging.getLogger(__name__)

VN_TZ = timezone(timedelta(hours=7))
# Ảnh chụp sau lúc nhận tin quá mức này thì đồng hồ máy chụp sai: bỏ giờ chụp (data-model mục 2)
CAPTURE_AFTER_RECEIPT_LIMIT = timedelta(minutes=10)
# Chặn ảnh "bom giải nén": quá số điểm ảnh này thì coi là không đọc được, không giải mã cả ảnh
MAX_PIXELS = 50_000_000

_FORMATS: dict[str, tuple[str, str]] = {
    "JPEG": ("image/jpeg", "jpg"),
    "PNG": ("image/png", "png"),
    "WEBP": ("image/webp", "webp"),
}
_EXIF_IFD, _GPS_IFD = 0x8769, 0x8825
_DATETIME_ORIGINAL = 0x9003
_EXIF_KEYS = ("exif", "Raw profile type exif", "xmp", "XML:com.adobe.xmp")

Mime = Literal["image/jpeg", "image/png", "image/webp", "khac"]
Problem = Literal["dinh_dang_khong_doc_duoc", "anh_vuot_co"]


@dataclass(frozen=True)
class StoredImage:
    """Kết quả lưu một ảnh. Các trường trùng tên với ``ImageAttachment`` của data-model mục 2 (F21 T008 dựng từ đây).

    ``problem`` là loại cờ của ảnh (``dinh_dang_khong_doc_duoc``, ``anh_vuot_co``); ``describable`` cho biết ảnh có
    được đưa cho bộ mô tả không. Không có trường tọa độ.
    """

    image_id: str
    msg_id: str
    sha256: str
    mime: Mime
    width: int | None
    height: int | None
    size_bytes: int
    captured_at: datetime | None
    captured_at_invalid: bool
    geo_ref: str | None
    exif_stripped: bool
    stored_ref: str
    position: int
    received_at: datetime
    problem: Problem | None
    describable: bool
    duplicate: bool


class MediaStore:
    """Tệp ảnh đã xóa EXIF trong ``root`` (``CUUNAN_MEDIA_DIR``), tên tệp là sha256 của nội dung đã lưu."""

    def __init__(
        self, root: Path, vault: PiiVault, *, max_bytes: int = 10 * 1024 * 1024, described: int = 3
    ) -> None:
        self.root = root
        self._vault = vault
        self._max_bytes = max_bytes
        self._described = described
        self._lock = threading.Lock()  # chỉ cho việc ghi tệp; không liên quan khóa kho sự vụ
        self._put_at: dict[str, datetime] = {}  # tệp → giờ nhận của tin mang nó gần nhất trong lần chạy này

    def path_of(self, image: StoredImage | str) -> Path:
        ref = image.stored_ref if isinstance(image, StoredImage) else image
        if "/" in ref or "\\" in ref or ".." in ref or "://" in ref:
            raise ValueError("stored_ref phải là tên tệp trong kho ảnh")
        return self.root / ref

    def put(
        self, data_b64: str, mime: str, *, msg_id: str, position: int, received_at: datetime
    ) -> StoredImage:
        """Lưu một ảnh. ``mime`` người gửi khai chỉ để tham khảo, không quyết định định dạng. Không bao giờ ném lỗi
        vì nội dung ảnh: ảnh hỏng thành ``problem = dinh_dang_khong_doc_duoc``."""
        del mime  # định dạng đọc theo nội dung tệp
        try:
            raw = base64.b64decode(data_b64, validate=True)
        except (binascii.Error, ValueError):
            raw = data_b64.encode("utf-8", "replace")
        common = {"msg_id": msg_id, "position": position, "received_at": received_at}
        decoded = _decode(raw, received_at)
        if decoded is None:
            return self._keep_unreadable(raw, **common)
        clean, fmt, (width, height), captured_at, invalid, gps = decoded
        mime_ok, ext = _FORMATS[fmt]
        geo_ref = self._vault.store_geo(*gps) if gps is not None else None
        sha, ref, duplicate = self._write(clean, ext, received_at)
        oversized = len(raw) > self._max_bytes
        return StoredImage(
            image_id=_new_id(),
            sha256=sha,
            mime=mime_ok,  # type: ignore[arg-type]
            width=width,
            height=height,
            size_bytes=len(raw),
            captured_at=captured_at,
            captured_at_invalid=invalid,
            geo_ref=geo_ref,
            exif_stripped=True,
            stored_ref=ref,
            problem="anh_vuot_co" if oversized else None,
            describable=not oversized and position < self._described,
            duplicate=duplicate,
            **common,
        )

    def _keep_unreadable(
        self, raw: bytes, *, msg_id: str, position: int, received_at: datetime
    ) -> StoredImage:
        # Không đọc được thì không xóa được EXIF: giữ nguyên byte làm tệp đính kèm (.bin), không đưa cho AI, không trả
        # qua điểm đọc ảnh (F21 T032).
        sha, ref, duplicate = self._write(raw, "bin", received_at)
        return StoredImage(
            image_id=_new_id(),
            msg_id=msg_id,
            sha256=sha,
            mime="khac",
            width=None,
            height=None,
            size_bytes=len(raw),
            captured_at=None,
            captured_at_invalid=False,
            geo_ref=None,
            exif_stripped=False,
            stored_ref=ref,
            position=position,
            received_at=received_at,
            problem="dinh_dang_khong_doc_duoc",
            describable=False,
            duplicate=duplicate,
        )

    def remove(self, ref: str, *, put_before: datetime) -> bool:
        """Xóa tệp ảnh theo hạn lưu; ``False`` khi không có tệp, hoặc ảnh vừa được gửi lại từ ``put_before`` trở đi (tệp
        được ghi trước khi tin mang nó vào kho)."""
        path = self.path_of(ref)
        with self._lock:
            if ((at := self._put_at.get(ref)) is not None and at >= put_before) or not path.exists():
                return False
            path.unlink()
            return True

    def _write(self, data: bytes, ext: str, received_at: datetime) -> tuple[str, str, bool]:
        sha = hashlib.sha256(data).hexdigest()
        ref = f"{sha}.{ext}"
        path = self.root / ref
        with self._lock:
            self._put_at[ref] = received_at
            if path.exists():
                return sha, ref, True
            try:
                self.root.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(f".{ref}.{uuid.uuid4().hex}.tmp")
                tmp.write_bytes(data)
                os.replace(tmp, path)
            except OSError as exc:  # tin vẫn phải được nhận; bên đọc thấy thiếu tệp thì báo ảnh chưa đọc được
                log.error("không ghi được ảnh vào kho: %s", type(exc).__name__)
        return sha, ref, False


def _new_id() -> str:
    return f"img_{uuid.uuid4().hex[:12]}"


def _decode(
    raw: bytes, received_at: datetime
) -> tuple[bytes, str, tuple[int, int], datetime | None, bool, tuple[float, float] | None] | None:
    """Đọc, áp xoay, xóa EXIF và ICC. ``None`` khi không đọc được (sai định dạng, hỏng, bom giải nén).

    Bắt mọi ngoại lệ: byte do người ngoài gửi làm Pillow ném đủ loại lỗi (``TypeError``, ``struct.error``…), mà một lỗi
    lọt ra ở đây làm mất cả tin cầu cứu đi kèm."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(raw)) as img:
                fmt = "JPEG" if img.format == "MPO" else img.format or ""  # MPO: JPEG của iPhone kèm ảnh phụ
                if fmt not in _FORMATS or img.width * img.height > MAX_PIXELS:
                    return None
                img.load()
                captured_at, invalid, gps = _metadata(img, received_at)
                # Bỏ trước để ``exif_transpose`` chỉ xoay, không ghi lại EXIF: gặp thẻ hỏng thì bước ghi lại ném lỗi
                for key in _EXIF_KEYS:
                    img.info.pop(key, None)
                upright = ImageOps.exif_transpose(img)
        upright.info.clear()  # không để EXIF, ICC hay thẻ khác lọt sang bản lưu qua giá trị mặc định của bộ ghi
        out = io.BytesIO()
        if fmt == "JPEG":
            if upright.mode not in ("RGB", "L", "CMYK"):
                upright = upright.convert("RGB")
            upright.save(out, "JPEG", quality=92, exif=b"")
        elif fmt == "PNG":
            upright.save(out, "PNG", exif=b"")
        else:
            upright.save(out, "WEBP", quality=90, exif=b"")
    except Exception as exc:
        log.info("ảnh không đọc được: %s", type(exc).__name__)
        return None
    return out.getvalue(), fmt, upright.size, captured_at, invalid, gps


def _metadata(
    img: Image.Image, received_at: datetime
) -> tuple[datetime | None, bool, tuple[float, float] | None]:
    """Giờ chụp và GPS. Phần mô tả hỏng thì coi như không có, vẫn giữ được hình."""
    try:
        exif = img.getexif()
        return *_capture_time(exif, received_at), _gps(exif)
    except Exception as exc:
        log.info("EXIF không đọc được: %s", type(exc).__name__)
        return None, False, None


def _capture_time(exif: Image.Exif, received_at: datetime) -> tuple[datetime | None, bool]:
    value = exif.get_ifd(_EXIF_IFD).get(_DATETIME_ORIGINAL)
    if not isinstance(value, str):
        return None, False
    try:
        at = datetime.strptime(value.strip("\x00 "), "%Y:%m:%d %H:%M:%S").replace(tzinfo=VN_TZ)
    except ValueError:
        return None, False
    if at > received_at + CAPTURE_AFTER_RECEIPT_LIMIT:
        return None, True
    return at, False


def _gps(exif: Image.Exif) -> tuple[float, float] | None:
    g = exif.get_ifd(_GPS_IFD)
    try:
        lat = _degrees(g[2]) * (-1 if str(g.get(1, "N")).upper().startswith("S") else 1)
        lon = _degrees(g[4]) * (-1 if str(g.get(3, "E")).upper().startswith("W") else 1)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        return None
    return round(lat, 6), round(lon, 6)


def _degrees(dms: object) -> float:
    d, m, s = (float(x) for x in dms)  # type: ignore[union-attr]
    return d + m / 60 + s / 3600
