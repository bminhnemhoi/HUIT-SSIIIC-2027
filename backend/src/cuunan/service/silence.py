"""Tầng vùng im lặng (F38 US6, research.md R-05, AC-F38-06, AC-F38-19).

Lưới vuông 200 m (``geo/grid.py``). Mỗi ô có số nhà lấy từ lớp số nhà theo ô (GĐ1: lớp tổng hợp sinh cùng sổ hộ mẫu,
``building_cells.json`` của kịch bản, nhãn ``tong_hop``; định dạng chung để sau thay bằng lớp thật mà không đổi mã). Ô có
tâm nằm trong vùng ngập, đủ số nhà theo ngưỡng và không có tin nào CÓ VỊ TRÍ trong khung giờ là "vùng im lặng".

Tính tầng vùng chỉ đọc: không tạo sự vụ, tin hay bản ghi nhật ký nào. Khảo sát một ô là việc của người (nút "đề nghị khảo
sát vùng"), đi qua ``CommandCenter.create_area_check`` như sự vụ kiểm tra hộ.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from cuunan.domain.enums import IncidentState
from cuunan.domain.households import SilenceCell
from cuunan.domain.state_machine import Actor
from cuunan.geo.grid import DLAT, DLON, Cell, cell_center, cell_id, cell_of, parse_cell_id
from cuunan.geo.precision import PRECISE_MAX_M, is_precise

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

BuildingsSource = Literal["tong_hop", "that"]
_CLOSED = frozenset({IncidentState.RESOLVED, IncidentState.REJECTED})


def load_cells_file(path: Path) -> tuple[dict[str, int], BuildingsSource]:
    """Đọc lớp số nhà theo ô: ``{"source": "tong_hop"|"that", "cells": [{"cell_id", "buildings"}]}``. Sai thì ném lỗi."""
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    source = raw.get("source", "tong_hop")
    if source not in ("tong_hop", "that"):
        raise ValueError(f"{path.name}: nguồn số nhà phải là 'tong_hop' hoặc 'that', không phải {source!r}")
    cells: dict[str, int] = {}
    for row in raw.get("cells", []):
        cid, n = str(row["cell_id"]), int(row["buildings"])
        if parse_cell_id(cid) is None or n < 0:
            raise ValueError(f"{path.name}: ô {cid!r} sai mã hoặc số nhà âm")
        cells[cid] = n
    return cells, source


def cell_ring(cell: Cell) -> list[list[float]]:
    """Viền ô (kinh, vĩ), khép kín, cho GeoJSON."""
    lat0, lon0 = cell[0] * DLAT, cell[1] * DLON
    lat1, lon1 = lat0 + DLAT, lon0 + DLON
    pts = [(lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0)]
    return [[round(x, 6), round(y, 6)] for x, y in pts]


class SilenceLayer:
    """Lớp số nhà theo ô và các lần khảo sát vùng của một phiên. Khóa dùng chung với kho."""

    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._cells: dict[Cell, int] = {}
        self._source: BuildingsSource = "tong_hop"
        self._checks: dict[str, str] = {}  # mã ô → sự vụ khảo sát vùng gần nhất của ô
        self._flood_key: tuple[int, str] | None = None
        self._wet: frozenset[Cell] = frozenset()  # ô có tâm trong vùng ngập của lớp ngập ``_flood_key``
        s = center.settings
        path = s.data_dir / "scenarios" / s.scenario / "building_cells.json"
        if path.exists():
            cells, source = load_cells_file(path)
            self.load_cells(cells, source=source)

    # ------------------------------------------------------------------ nạp
    def load_cells(self, cells: Mapping[str, int], *, source: BuildingsSource = "tong_hop") -> None:
        """Thay lớp số nhà (xóa các lần khảo sát cũ). Mã ô sai thì ném lỗi, không nạp nửa chừng."""
        parsed: dict[Cell, int] = {}
        for cid, n in cells.items():
            cell = parse_cell_id(cid)
            if cell is None or n < 0:
                raise ValueError(f"ô {cid!r} sai mã hoặc số nhà âm")
            parsed[cell] = n
        with self._c.store.lock:
            self._cells = parsed
            self._source = source
            self._checks.clear()
            self._flood_key = None

    @property
    def source(self) -> BuildingsSource:
        return self._source

    def buildings(self) -> Mapping[Cell, int]:
        """Số nhà theo ô 200 m (F40 đọc để ước số nóc nhà); nạp lại thì là một bảng khác, không sửa tại chỗ."""
        return self._cells

    def has_cell(self, value: str) -> bool:
        cell = parse_cell_id(value)
        return cell is not None and cell in self._cells

    # ------------------------------------------------------------------ tính
    def _wet_cells(self) -> frozenset[Cell]:
        flood = self._c.flood
        key = (id(flood), flood.version)
        if key != self._flood_key:
            self._wet = frozenset(c for c in self._cells if flood.zone_at(*cell_center(c)) is not None)
            self._flood_key = key
        return self._wet

    def _located(self, since: datetime, now: datetime) -> dict[Cell, int]:
        """Số tin có vị trí theo ô trong (since, now]. Chỉ tin thật của người dân: sự vụ kiểm tra không có tin gốc."""
        counts: dict[Cell, int] = {}
        messages = self._c.store.messages
        for inc in self._c.store.incidents.values():
            for req in inc.requests:
                loc = req.location
                if req.report_id not in messages or loc.lat is None or loc.lon is None:
                    continue
                # Hỏi sai số, không hỏi nhãn: tin đặt tạm ở tâm xã không nói gì về ô chứa tâm xã (F38 T056)
                if not is_precise(loc, PRECISE_MAX_M) or not since < req.received_at <= now:
                    continue
                cell = cell_of(loc.lat, loc.lon)
                counts[cell] = counts.get(cell, 0) + 1
        return counts

    def cells(self, now: datetime | None = None) -> list[SilenceCell]:
        """Các ô có tâm trong vùng ngập, kèm cờ im lặng (AC-F38-06). Chỉ đọc: không ghi gì."""
        with self._c.store.lock:
            now = now or self._c.now()
            s = self._c.settings
            window, threshold = s.silence_window_hours, s.silence_min_buildings
            counts = self._located(now - timedelta(hours=window), now)
            return [
                SilenceCell(
                    cell_id=cell_id(cell),
                    buildings_in_flood=self._cells[cell],
                    located_messages=counts.get(cell, 0),
                    is_silent=self._cells[cell] >= threshold and counts.get(cell, 0) == 0,
                    window_hours=window,
                    buildings_source=self._source,
                    computed_at=now,
                )
                for cell in sorted(self._wet_cells())
            ]

    def geojson(self, actor: Actor) -> dict[str, Any]:
        """``GET /api/silence-cells``: ô trong vùng ngập dạng đa giác, thuộc tính là các trường ``SilenceCell``."""
        self._c.check_role("household.view", actor, None, "xem vùng im lặng")
        with self._c.store.lock:
            now = self._c.now()
            rows = self.cells(now)
            features = []
            for row in rows:
                cell = parse_cell_id(row.cell_id)
                assert cell is not None
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {"type": "Polygon", "coordinates": [cell_ring(cell)]},
                        "properties": {
                            **row.model_dump(mode="json"),
                            "open_check_incident_id": self.open_check(row.cell_id),
                        },
                    }
                )
            return {
                "type": "FeatureCollection",
                "features": features,
                "computed_at": now.isoformat(),
                "buildings_source": self._source,
                "window_hours": self._c.settings.silence_window_hours,
                "min_buildings": self._c.settings.silence_min_buildings,
            }

    # ------------------------------------------------------------------ khảo sát vùng
    def open_check(self, value: str) -> str | None:
        """Sự vụ khảo sát vùng đang mở của ô, nếu có (AC-F38-12 áp cho mục tiêu là ô)."""
        with self._c.store.lock:
            iid = self._checks.get(value)
            inc = self._c.store.incidents.get(iid) if iid is not None else None
            return iid if inc is not None and inc.state not in _CLOSED else None

    def record_check(self, value: str, incident_id: str) -> None:
        with self._c.store.lock:
            self._checks[value] = incident_id

    def area_label(self, incident_id: str) -> dict[str, str] | None:
        """Nhãn "Khảo sát vùng" của sự vụ khảo sát một ô, hoặc None."""
        with self._c.store.lock:
            cid = next((c for c, i in self._checks.items() if i == incident_id), None)
            return {"cell_id": cid, "label_vi": "Khảo sát vùng"} if cid is not None else None

    def in_flood(self, value: str) -> bool:
        cell = parse_cell_id(value)
        return cell is not None and cell in self._wet_cells()
