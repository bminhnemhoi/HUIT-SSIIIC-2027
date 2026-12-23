"""Bão và áp thấp nhiệt đới còn hiệu lực gần Việt Nam, từ GDACS. Tin chính thức vẫn là của cơ quan khí tượng Việt Nam."""

from __future__ import annotations

import logging
import re
from datetime import UTC, datetime, timedelta
from typing import Any

import shapely
from shapely.geometry import shape

from cuunan.hazard.flood import multipolygon
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import (
    LineGeometry,
    PointGeometry,
    StormCollection,
    StormFeature,
    StormProperties,
)

log = logging.getLogger(__name__)
SOURCE = "GDACS (Liên Hợp Quốc và Ủy ban châu Âu)"
LIST_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
TRACK_URL = "https://www.gdacs.org/gdacsapi/api/polygons/getgeometry"
# Nhìn lùi đủ xa để danh sách toàn cầu luôn có vài cơn đã tan: danh sách trống khi đó là nguồn hỏng hay hỏi sai, không phải
# là "không có bão". Nguồn trả tối đa 100 cơn, mới nhất trước.
LOOKBACK_DAYS = 120
STALE_AFTER = timedelta(hours=36)  # nguồn cập nhật 6 đến 12 giờ một lần; im quá lâu là bão đã tan
NEAR = (98.0, 3.0, 125.0, 27.0)  # vị trí, đường đi hay vùng sai số chạm khung này là "gần Việt Nam"
WATCH = (90.0, -5.0, 150.0, 40.0)  # ngoài khung này thì khỏi tải đường đi


def _utc(raw: Any) -> datetime:
    t = datetime.fromisoformat(str(raw))
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def _point_time(label: str, start: datetime) -> datetime | None:
    """Nhãn điểm của nguồn, ví dụ "22/12 06:00 UTC", không có năm: lấy năm gần ngày bắt đầu bão nhất."""
    m = re.fullmatch(r"(\d{2})/(\d{2}) (\d{2}):(\d{2}) UTC", label.strip())
    if m is None:
        return None
    day, month, hour, minute = map(int, m.groups())
    options = []
    for year in (start.year - 1, start.year, start.year + 1):
        try:
            options.append(datetime(year, month, day, hour, minute, tzinfo=UTC))
        except ValueError:  # 29/02 ở năm không nhuận
            continue
    return min(options, key=lambda t: abs(t - start)) if options else None


def _track(body: Any, base: dict[str, Any], start: datetime, latest: datetime) -> list[StormFeature]:
    out: list[StormFeature] = []
    for f in body["features"]:
        p = f["properties"]
        cls, label = str(p.get("Class", "")), str(p.get("polygonlabel", ""))
        geom = shape(f["geometry"])
        if cls.startswith("Line_Line"):
            line = LineGeometry(coordinates=[(x, y) for x, y, *_ in geom.coords])
            ahead = str(p.get("forecast", False)).lower() == "true"
            props = StormProperties(**base, part="track", at=None, forecast=ahead, strength=label or None)
            out.append(StormFeature(geometry=line, properties=props))
        elif cls.startswith("Point_Polygon_Point"):
            at = _point_time(label, start)
            if at is None:
                continue
            c = geom.centroid
            props = StormProperties(**base, part="position", at=at, forecast=at > latest, strength=None)
            where = PointGeometry(coordinates=(round(c.x, 3), round(c.y, 3)))
            out.append(StormFeature(geometry=where, properties=props))
        elif cls == "Poly_Cones" and (cone := multipolygon(shapely.make_valid(geom), 3)) is not None:
            props = StormProperties(**base, part="cone", at=None, forecast=True, strength=None)
            out.append(StormFeature(geometry=cone, properties=props))
    return out


def fetch(fetcher: Fetcher, now: datetime) -> tuple[StormCollection, datetime | None]:
    """(các phần của bão, giờ bản tin mới nhất). Danh sách rỗng ở đây nghĩa là nguồn trả lời rõ: không có bão."""
    body = fetcher.get_json(
        LIST_URL,
        {
            "eventlist": "TC",
            "alertlevel": "Green;Orange;Red",  # bỏ trống thì nguồn âm thầm loại bão mức Green
            "fromDate": f"{now - timedelta(days=LOOKBACK_DAYS):%Y-%m-%d}",
            "toDate": f"{now + timedelta(days=1):%Y-%m-%d}",
        },
    )
    if not isinstance(body, dict) or not body.get("features"):
        raise SourceError("danh sách bão trống bất thường")
    features: list[StormFeature] = []
    newest: datetime | None = None
    try:
        for event in body["features"]:
            p = event["properties"]
            latest = min(_utc(p["todate"]), now)
            if p["eventtype"] != "TC" or str(p["iscurrent"]).lower() != "true" or now - latest > STALE_AFTER:
                continue
            lon, lat = (float(v) for v in event["geometry"]["coordinates"][:2])
            if not (WATCH[0] <= lon <= WATCH[2] and WATCH[1] <= lat <= WATCH[3]):
                continue
            severity = p.get("severitydata") or {}
            in_kmh = severity.get("severityunit") == "km/h"
            base = {
                "storm_id": f"gdacs:TC:{int(p['eventid'])}",
                "name": str(p.get("eventname") or p["name"])[:80],
                "max_wind_kmh": round(float(severity["severity"])) if in_kmh else None,
            }
            parts: list[StormFeature] = []
            try:
                keys = {"eventtype": "TC", "eventid": str(int(p["eventid"]))}
                track = fetcher.get_json(TRACK_URL, {**keys, "episodeid": str(int(p["episodeid"]))})
                parts = _track(track, base, _utc(p["fromdate"]), latest)
            except (SourceError, KeyError, TypeError, ValueError, AttributeError) as exc:
                log.warning("không lấy được đường đi của bão (%s)", type(exc).__name__)
            if not any(f.properties.part == "position" and not f.properties.forecast for f in parts):
                # không được giấu cơn bão chỉ vì thiếu đường đi: giữ vị trí trong danh sách sự kiện
                props = StormProperties(**base, part="position", at=latest, forecast=False, strength=None)
                parts.append(StormFeature(geometry=PointGeometry(coordinates=(lon, lat)), properties=props))
            near = shapely.box(*NEAR)
            if any(near.intersects(shape(f.geometry.model_dump())) for f in parts):
                features += parts
                newest = max(newest or latest, latest)
    except (KeyError, TypeError, ValueError, AttributeError):
        raise SourceError("danh sách bão sai định dạng") from None
    return StormCollection(features=features), newest
