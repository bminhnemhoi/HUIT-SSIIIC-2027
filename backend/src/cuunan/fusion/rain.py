"""Bản lưu lượng mưa theo xã làm bằng chứng ``mua`` (F10 US6, T033; research.md R-06).

Hệ thống chỉ đọc tệp đã lưu sẵn, không gọi mạng. Mỗi xã có các khoảng giờ, mỗi khoảng một lượng mưa (mm). Thời điểm
nhận tin không nằm trong khoảng nào thì không có số, và không suy đoán (AC-F10-15). Ngưỡng là ``[Mục tiêu]``, đặt tay.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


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
    attribution: str = ""

    @classmethod
    def load(cls, path: Path, *, threshold_mm: float) -> RainCache:
        """Tệp hỏng hay thiếu trường thì lỗi ngay lúc khởi động, không chạy tiếp với dữ liệu nửa vời."""
        raw = json.loads(path.read_text(encoding="utf-8"))
        communes = {
            code: tuple(RainReading(_time(r["start"]), _time(r["end"]), float(r["mm"])) for r in rows)
            for code, rows in raw["communes"].items()
        }
        return cls(
            provider=raw["provider"],
            licence=raw["licence"],
            cached_at=_time(raw["cached_at"]),
            communes=communes,
            threshold_mm=threshold_mm,
            attribution=raw.get("attribution", ""),
        )

    def over_threshold(self, commune_code: str | None, at: datetime) -> RainReading | None:
        """Khoảng giờ chứa thời điểm ``at`` của xã, chỉ khi lượng mưa VƯỢT ngưỡng."""
        rows = self.communes.get(commune_code or "", ())
        return next((r for r in rows if r.start <= at < r.end and r.mm > self.threshold_mm), None)


def _time(value: str) -> datetime:
    out = datetime.fromisoformat(value)
    if out.tzinfo is None:
        raise ValueError(f"thời điểm trong bản lưu mưa phải kèm múi giờ: {value}")
    return out
