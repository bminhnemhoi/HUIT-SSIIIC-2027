"""Mưa (Open-Meteo) và lưu lượng sông (Open-Meteo Flood, mô hình GloFAS). Đều là MÔ HÌNH, không phải trạm đo.

Gói miễn phí chỉ cho dùng phi thương mại, dưới 10.000 lượt mỗi ngày. Trang giá không nói rõ yêu cầu nhiều điểm tính mấy
lượt, nên ``Budget`` tính mỗi điểm là một lượt.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from cuunan.hazard.frames import Frame, lattice
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import (
    PointGeometry,
    RainCollection,
    RainFeature,
    RainProperties,
    RiverCollection,
    RiverDay,
    RiverFeature,
    RiverProperties,
)

RAIN_SOURCE = "Open-Meteo (mô hình dự báo thời tiết)"
RIVER_SOURCE = "Open-Meteo Flood (mô hình GloFAS của Copernicus)"
RAIN_URL = "https://api.open-meteo.com/v1/forecast"
RIVER_URL = "https://flood-api.open-meteo.com/v1/flood"
BATCH = 100  # số điểm mỗi yêu cầu, để URL không quá dài
RAIN_STEP, RAIN_STEP_NATIONAL = 0.25, 1.5
RIVER_STEP = 0.05  # đúng ô lưới của GloFAS v4
RIVER_MIN_M3S = 5.0  # ô dưới mức này là suối nhỏ hoặc sườn đất, không vẽ
RIVER_DAYS = 4

# Điểm xem cho bản cả nước: ô GloFAS có lưu lượng trung bình lớn nhất trong khoảng 0,1° quanh đô thị ven sông
# trong 14 ngày đầu tháng 11/2025 (dò bằng ``python -m cuunan.hazard.snapshot --rivers`` ngày 22/12/2026).
STATIONS: tuple[tuple[str, float, float], ...] = (
    ("Sông Hồng, Hà Nội", 105.775, 21.075),
    ("Sông Thao, Yên Bái", 104.875, 21.625),
    ("Sông Lô, Tuyên Quang", 105.225, 21.775),
    ("Sông Đà, Hòa Bình", 105.225, 20.825),
    ("Sông Mã, Thanh Hóa", 105.875, 19.775),
    ("Sông Cả, Nam Đàn", 105.575, 18.575),
    ("Sông Gianh, Ba Đồn", 106.325, 17.775),
    ("Sông Thạch Hãn, Quảng Trị", 107.125, 16.875),
    ("Sông Hương, Huế", 107.575, 16.575),
    ("Sông Thu Bồn, Hội An", 108.325, 15.875),
    ("Sông Trà Khúc, Quảng Ngãi", 108.825, 15.125),
    ("Sông Đà Rằng, Tuy Hòa", 109.275, 13.075),
    ("Sông Đồng Nai, Biên Hòa", 106.825, 10.825),
    # mô hình dồn cả sông Tiền và sông Hậu vào một dòng, nên chỉ đặt một điểm cho toàn sông Mê Kông
    ("Sông Mê Kông (Tiền và Hậu), Tân Châu", 105.325, 10.725),
)


class Budget:
    """Trần số điểm gửi Open-Meteo trong một ngày (UTC)."""

    def __init__(self, limit: int, clock: Callable[[], datetime]) -> None:
        self._limit, self._clock = limit, clock
        self._lock = threading.Lock()
        self._day: date | None = None
        self.used = 0

    def spend(self, n: int) -> None:
        today = self._clock().astimezone(UTC).date()
        with self._lock:
            if today != self._day:
                self._day, self.used = today, 0
            if self.used + n > self._limit:
                raise SourceError("đã hết hạn mức gọi Open-Meteo trong ngày")
            self.used += n


def query(
    fetcher: Fetcher, budget: Budget, url: str, points: list[tuple[float, float]], extra: dict[str, str]
) -> list[dict[str, Any]]:
    budget.spend(len(points))
    out: list[dict[str, Any]] = []
    for i in range(0, len(points), BATCH):
        part = points[i : i + BATCH]
        body = fetcher.get_json(
            url,
            {
                "latitude": ",".join(f"{lat:g}" for _, lat in part),
                "longitude": ",".join(f"{lon:g}" for lon, _ in part),
                "timezone": "GMT",
                **extra,
            },
        )
        rows = body if isinstance(body, list) else [body]  # một điểm thì nguồn trả thẳng một đối tượng
        if len(rows) != len(part) or not all(isinstance(r, dict) for r in rows):
            raise SourceError("nguồn trả thiếu điểm")
        out += rows
    return out


def _series(row: dict[str, Any], block: str, name: str, unit: str) -> tuple[list[str], list[float | None]]:
    try:
        times, values = row[block]["time"], row[block][name]
        if row[f"{block}_units"][name] != unit or len(times) != len(values) or not times:
            raise ValueError
        return list(times), [None if v is None else float(v) for v in values]
    except (KeyError, TypeError, ValueError):
        raise SourceError("số liệu của nguồn sai định dạng") from None


def _total(values: list[float | None], hours: int) -> float | None:
    """Tổng chỉ khi đủ mọi giờ: thiếu giờ nào thì không biết, không coi là 0."""
    known = [v for v in values if v is not None]
    return round(sum(known), 1) if len(known) == len(values) == hours else None


def fetch_rain(fetcher: Fetcher, budget: Budget, frame: Frame, now: datetime) -> RainCollection | None:
    points = lattice(frame.bbox, RAIN_STEP_NATIONAL if frame.national else RAIN_STEP)
    # Giá trị ở mốc giờ T là lượng mưa của giờ TRƯỚC T, nên lấy các mốc trong (now-24h, now] và (now, now+24h]
    pivot = now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
    span = {
        "hourly": "precipitation",
        "start_hour": f"{pivot - timedelta(hours=23):%Y-%m-%dT%H:%M}",
        "end_hour": f"{pivot + timedelta(hours=24):%Y-%m-%dT%H:%M}",
    }
    features = []
    for row in query(fetcher, budget, RAIN_URL, points, span):
        times, values = _series(row, "hourly", "precipitation", "mm")
        when = [datetime.fromisoformat(t).replace(tzinfo=UTC) for t in times]
        past = [v for t, v in zip(when, values, strict=True) if t <= pivot]
        ahead = [v for t, v in zip(when, values, strict=True) if t > pivot]
        props = RainProperties(
            valid_from=pivot,
            past_24h_mm=_total(past, 24),
            next_24h_mm=_total(ahead, 24),
            next_24h_max_hour_mm=max((v for v in ahead if v is not None), default=None)
            if _total(ahead, 24) is not None
            else None,
        )
        if props.past_24h_mm is not None or props.next_24h_mm is not None:
            features.append(RainFeature(geometry=_point(row), properties=props))
    return RainCollection(features=features) if features else None


def _point(row: dict[str, Any]) -> PointGeometry:
    """Tâm ô lưới nguồn thật sự dùng, có thể lệch vài km so với điểm hỏi."""
    try:
        return PointGeometry(
            coordinates=(round(float(row["longitude"]), 4), round(float(row["latitude"]), 4))
        )
    except (KeyError, TypeError, ValueError):
        raise SourceError("nguồn trả tọa độ sai") from None


def fetch_river(fetcher: Fetcher, budget: Budget, frame: Frame, now: datetime) -> RiverCollection | None:
    """``None`` khi mọi ô đều không có số liệu (ví dụ khung toàn biển)."""
    if frame.national:
        names: list[str | None] = [name for name, _, _ in STATIONS]
        points = [(lon, lat) for _, lon, lat in STATIONS]
    else:
        w, s, e, n = frame.bbox
        half = RIVER_STEP / 2  # hỏi đúng tâm ô, không hỏi ở ranh giữa hai ô
        points = lattice((w + half, s + half, e - half, n - half), RIVER_STEP)
        names = [None] * len(points)
    today = now.astimezone(UTC).date()
    span = {
        "daily": "river_discharge",
        "start_date": today.isoformat(),
        "end_date": (today + timedelta(days=RIVER_DAYS - 1)).isoformat(),
    }
    features, known = [], 0
    for name, row in zip(names, query(fetcher, budget, RIVER_URL, points, span), strict=True):
        times, values = _series(row, "daily", "river_discharge", "m³/s")
        have = [v for v in values if v is not None]
        if not have:
            continue
        known += 1
        if name is None and max(have) < RIVER_MIN_M3S:
            continue
        days = [RiverDay(date=t, discharge_m3s=v) for t, v in zip(times, values, strict=True)]
        props = RiverProperties(name=name, days=days, peak_m3s=max(have))
        features.append(RiverFeature(geometry=_point(row), properties=props))
    return RiverCollection(features=features) if known else None
