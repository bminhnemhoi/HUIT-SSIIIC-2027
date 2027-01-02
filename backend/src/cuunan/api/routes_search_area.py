"""Nên tìm ở đâu trước khi sự vụ chưa có tọa độ (F08 US8). Chỉ đọc; không đổi vị trí, ưu tiên hay đề xuất điều đội."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from itertools import groupby
from typing import Any

from fastapi import APIRouter, Depends

from cuunan.api.deps import CenterDep, require
from cuunan.api.schemas import SearchAreaOut, SearchPlaceOut
from cuunan.domain.models import Location
from cuunan.geo import pluscode
from cuunan.geo.grid import DLAT, DLON, Cell
from cuunan.geo.search_area import Clue, area_km2, at_hamlet, clue_of, search_area

router = APIRouter(tags=["sự vụ"])

_CLUE_VI = {
    Clue.XA_CU: "Tin nêu tên xã cũ: tính từ tâm xã cũ.",
    Clue.XA_MOI: "Tin chỉ nêu tên xã mới: tính từ tâm xã.",
}
_ASK_VI = {
    Clue.XA_CU: "Hỏi tên thôn, hoặc nhờ gửi vị trí trên điện thoại.",
    Clue.XA_MOI: "Hỏi tên thôn và tên xã cũ, hoặc nhờ gửi vị trí trên điện thoại.",
}
NOTE_VI = (
    "Gợi ý theo số nhà nhìn từ vệ tinh, không phải vị trí đã xác minh. Khi đo trên địa chỉ thật, khoảng 3 trong 10 nhà"
    " nằm ngoài vùng này: chưa thấy thì tìm tiếp ra cả vòng tròn. Không tính người ở rẫy, trên thuyền hay trên đường."
)


@router.get(
    "/api/incidents/{incident_id}/search-area", dependencies=[Depends(require("incident.read", read=True))]
)
def incident_search_area(incident_id: str, center: CenterDep) -> SearchAreaOut:
    """``available=false`` kèm lý do khi không giúp được; lúc đó bàn trực dùng vòng tròn bất định như thường."""
    loc = center.incident(incident_id).location
    clue = clue_of(loc)
    if clue is None:
        return SearchAreaOut(available=False, why_not_vi=_why_not(loc))
    area = search_area(loc, center.resolver, center.houses) if center.houses is not None else None
    if area is None:
        return SearchAreaOut(available=False, why_not_vi="Tìm theo vòng tròn trên bản đồ, từ tâm ra ngoài.")
    return SearchAreaOut(
        available=True,
        clue=clue.value,
        clue_vi=_CLUE_VI[clue],
        ask_vi=_ASK_VI[clue],
        note_vi=NOTE_VI,
        first_km2=round(area_km2(area.first), 1),
        next_km2=round(area_km2(area.then), 1),
        places=[
            SearchPlaceOut(
                name_vi=p.name_vi,
                lat=round(p.lat, 5),
                lon=round(p.lon, 5),
                plus_code=pluscode.encode(p.lat, p.lon),
                houses=p.houses,
                area_km2=round(area_km2(p.cells), 2),
                share=round(p.share, 2),
            )
            for p in area.places
        ],
        geojson={
            "type": "FeatureCollection",
            "features": [_feature("tim_truoc", area.first), _feature("tim_tiep", area.then)],
        },
    )


def _why_not(loc: Location) -> str:
    if loc.lat is None:
        return "Chưa biết xã: gọi lại hỏi vị trí trước."
    if at_hamlet(loc):
        return "Đã có điểm của thôn: tìm từ đó ra ngoài."
    return "Đã có tọa độ, đi thẳng tới điểm đó."


def _feature(part: str, cells: Iterable[Cell]) -> dict[str, Any]:
    return {
        "type": "Feature",
        "properties": {"part": part},
        "geometry": {"type": "MultiPolygon", "coordinates": [[_ring(*run)] for run in _runs(cells)]},
    }


def _runs(cells: Iterable[Cell]) -> Iterator[tuple[int, int, int]]:
    """Các ô liền nhau trên một hàng gộp thành một hình: (hàng, cột đầu, cột cuối)."""
    for row, in_row in groupby(sorted(cells), key=lambda c: c[0]):
        columns = [j for _, j in in_row]
        for _, run in groupby(enumerate(columns), key=lambda e: e[1] - e[0]):
            js = [j for _, j in run]
            yield row, js[0], js[-1]


def _ring(row: int, first: int, last: int) -> list[list[float]]:
    south, north = round(row * DLAT, 6), round((row + 1) * DLAT, 6)
    west, east = round(first * DLON, 6), round((last + 1) * DLON, 6)
    return [[west, south], [east, south], [east, north], [west, north], [west, south]]
