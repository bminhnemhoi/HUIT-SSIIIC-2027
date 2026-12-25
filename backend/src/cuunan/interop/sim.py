"""Giao diện của bàn nhận và bàn 113 mô phỏng (F36, contracts/partner-adapters.md mục 5, bản cắt gọn).

Bàn mô phỏng chạy ngay trong tiến trình: không máy chủ, không cổng mạng, không gì rời máy. ``PartnerDesk`` là chỗ một bộ
nối thật sẽ thay vào khi tổng đài 113 công bố chuẩn và có thỏa thuận; hôm nay chỉ có ``SimulatedDesk113``.

Bàn nhận chống trùng theo khóa: cùng khóa và cùng nội dung thì trả mã cũ, nên gửi lại sau khi mất trả lời không thành hai
thẻ. Các chế độ để diễn tập lúc bàn kia trục trặc: báo trùng, hết giờ chờ (đã nhận nhưng trả lời không về), mất kết nối, từ
chối, trả lời sai khuôn.
"""

from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timedelta
from typing import Any, Literal, Protocol

from pydantic import AwareDatetime, ConfigDict, Field, ValidationError

from cuunan.domain.models import Strict
from cuunan.interop.models import DeskReceipt, DeskStatus, DeskStatusCode, HandoffBody

PARTNER_NAME_VI = "Bàn 113 (mô phỏng)"
SOURCE_VI = "theo 113 (mô phỏng)"

DeskMode = Literal["binh_thuong", "trung", "het_gio", "mat_ket_noi", "tu_choi", "sai_khuon"]
MODE_VI: dict[DeskMode, str] = {
    "binh_thuong": "Hoạt động bình thường",
    "trung": "Báo đã nhận thẻ từ trước",
    "het_gio": "Hết giờ chờ trả lời",
    "mat_ket_noi": "Mất kết nối",
    "tu_choi": "Từ chối mọi thẻ",
    "sai_khuon": "Trả lời sai khuôn",
}
# Giây kể từ lúc nhận thẻ, theo đồng hồ của hệ thống (giờ kịch bản khi phát lại) [Mục tiêu]
STATUS_AFTER_S: tuple[tuple[DeskStatusCode, int], ...] = (
    ("da_nhan", 30),
    ("da_dieu_luc_luong", 120),
    ("da_dong", 300),
)


class DeskError(RuntimeError):
    """Lần gửi không thành. ``code`` vào nhật ký và thẻ; ``retry``: thử lại có ích không."""

    def __init__(self, code: str, *, retry: bool) -> None:
        super().__init__(code)
        self.code = code
        self.retry = retry


def canonical(body: HandoffBody) -> bytes:
    """Dạng gửi của thẻ: JSON khóa sắp thứ tự, nên mọi lần gửi lại giống nhau từng byte."""
    return json.dumps(body.model_dump(mode="json"), ensure_ascii=False, sort_keys=True).encode()


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


class PartnerDesk(Protocol):
    """Một bàn nhận thẻ. ``simulated`` cho bên gọi biết bàn này có phải bản mô phỏng."""

    simulated: bool

    def deliver(self, key: str, raw: bytes, sha256: str, now: datetime) -> DeskReceipt:
        """Giao một thẻ; ``key`` giống nhau ở mọi lần gửi lại. Không giao được thì ``DeskError``."""
        ...

    def statuses(self, key: str, now: datetime) -> list[DeskStatus]:
        """Các trạng thái bàn nhận đã báo cho thẻ ``key``, cũ trước. Mất kết nối thì ``DeskError``."""
        ...


class DeskEntry(Strict):
    """Một thẻ trong sổ của bàn mô phỏng."""

    model_config = ConfigDict(frozen=True)

    acceptance_code: str
    received_at: AwareDatetime
    sha256: str
    body: HandoffBody | None  # None: đã xóa theo hạn lưu, chỉ còn mã
    deliveries: int = Field(default=1, ge=1)  # số lần gói này tới bàn, kể cả lần gửi lại
    simulated: Literal[True] = True


class SimulatedDesk113:
    simulated = True

    def __init__(self, mode: DeskMode = "binh_thuong") -> None:
        self.mode: DeskMode = mode
        # Khóa chống trùng → thẻ đã nhận. Thẻ tới ngoài khóa kho, trong lúc kho bền có thể đang duyệt sổ để ghi: mỗi lần đổi
        # là thay cả sổ, không thêm vào sổ đang được đọc.
        self.book: dict[str, DeskEntry] = {}
        self._writing = threading.Lock()

    def attach(self, keep: Any) -> None:
        keep("interop_sim_desk", DeskEntry, lambda: self.book, lambda rows: self.book.update(rows))

    def forget(self, incident_id: str) -> None:
        """Xóa nội dung các thẻ của sự vụ đã quá hạn lưu; giữ mã để không cấp lại cho thẻ khác."""
        with self._writing:
            self.book = {
                key: entry.model_copy(update={"body": None})
                if entry.body is not None and entry.body.incident_id == incident_id
                else entry
                for key, entry in self.book.items()
            }

    def deliver(self, key: str, raw: bytes, sha256: str, now: datetime) -> DeskReceipt:
        if self.mode == "mat_ket_noi":
            raise DeskError("MAT_KET_NOI", retry=True)
        if self.mode == "tu_choi":
            raise DeskError("BI_TU_CHOI", retry=False)
        if digest(raw) != sha256:
            raise DeskError("THAN_BI_SUA", retry=False)
        with self._writing:
            old = self.book.get(key)
            if old is not None and old.sha256 != sha256:
                raise DeskError("TRUNG_KHOA_KHAC_NOI_DUNG", retry=False)
            if old is None:
                try:
                    body = HandoffBody.model_validate_json(raw)
                except ValidationError:
                    raise DeskError("SAI_LUOC_DO", retry=False) from None
                code = f"MP-113-{len(self.book) + 1:06d}"
                entry = DeskEntry(acceptance_code=code, received_at=now, sha256=sha256, body=body)
            else:
                entry = old.model_copy(update={"deliveries": old.deliveries + 1})
            self.book = {**self.book, key: entry}
        if self.mode == "het_gio":  # thẻ đã tới bàn nhưng trả lời không về: bên gửi không biết
            raise DeskError("HET_GIO", retry=True)
        if self.mode == "sai_khuon":
            raise DeskError("TRA_LOI_SAI_KHUON", retry=True)
        return DeskReceipt(
            acceptance_code=entry.acceptance_code,
            received_at=entry.received_at,
            duplicate=old is not None or self.mode == "trung",
        )

    def statuses(self, key: str, now: datetime) -> list[DeskStatus]:
        if self.mode in ("mat_ket_noi", "het_gio"):
            raise DeskError("MAT_KET_NOI", retry=True)
        entry = self.book.get(key)
        if entry is None:
            return []
        return [
            DeskStatus(status=code, at=entry.received_at + timedelta(seconds=after))
            for code, after in STATUS_AFTER_S
            if now >= entry.received_at + timedelta(seconds=after)
        ]
