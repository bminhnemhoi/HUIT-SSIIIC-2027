"""Bản lưu lượng mưa theo xã làm bằng chứng ``mua`` (F10 US6, T033; research.md R-06).

Hệ thống chỉ đọc tệp đã lưu sẵn, không gọi mạng. Mỗi xã có các khoảng giờ, mỗi khoảng một lượng mưa (mm). Thời điểm
nhận tin không nằm trong khoảng nào thì không có số, và không suy đoán (AC-F10-15). Ngưỡng là ``[Mục tiêu]``, đặt tay.
Ngưỡng tính trên 6 giờ, nên khoảng nào dài ngắn khác là tệp sai. Tệp không ghi ``"synthetic": false`` thì coi là số
dựng: hiện ra để giải thích, không tính vào độ tin cậy (cùng nguyên tắc với lớp ngập, research.md R-04).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

WINDOW = timedelta(hours=6)


@dataclass(frozen=True)
class RainReading:
    start: datetime
    end: datetime
    mm: float


@dataclass(frozen=True)
class RainCache:
    provider: str
    licence: str
    cached_at: datetime
    communes: dict[str, tuple[RainReading, ...]]
    threshold_mm: float
    attribution: str
    synthetic: bool = True

    @classmethod
    def load(cls, path: Path, *, threshold_mm: float) -> RainCache:
        """Tệp hỏng hay thiếu trường thì lỗi ngay lúc khởi động, không chạy tiếp với dữ liệu nửa vời."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        communes = {code: tuple(_reading(r) for r in rows) for code, rows in raw["communes"].items()}
        return cls(
            provider=raw["provider"],
            licence=raw["licence"],
            cached_at=_time(raw["cached_at"]),
            communes=communes,
            threshold_mm=threshold_mm,
            attribution=raw["attribution"],
            synthetic=raw.get("synthetic", True) is not False,
        )

    def over_threshold(self, commune_code: str | None, at: datetime) -> RainReading | None:
        """Khoảng giờ chứa thời điểm ``at`` của xã, chỉ khi lượng mưa VƯỢT ngưỡng."""
        rows = self.communes.get(commune_code or "", ())
        return next((r for r in rows if r.start <= at < r.end and r.mm > self.threshold_mm), None)


def _reading(row: dict[str, str | float]) -> RainReading:
    start, end = _time(str(row["start"])), _time(str(row["end"]))
    if end - start != WINDOW:
        raise ValueError(f"mỗi khoảng trong bản lưu mưa phải dài đúng 6 giờ: {row['start']} đến {row['end']}")
    return RainReading(start, end, float(row["mm"]))


def _time(value: str) -> datetime:
    out = datetime.fromisoformat(value)
    if out.tzinfo is None:
        raise ValueError(f"thời điểm trong bản lưu mưa phải kèm múi giờ: {value}")
    return out
