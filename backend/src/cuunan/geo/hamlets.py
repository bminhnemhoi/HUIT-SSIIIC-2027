"""Danh bạ thôn, buôn, khu phố có tên: từ "thôn Mỹ Xuân, xã Hòa Thịnh" ra một điểm gần nhà hơn tâm xã (F08 US7).

Đo trên địa chỉ thật ở 10 tỉnh phát triển, mỗi thôn tính một lần (``eval/geo/README.md``): thôn có tên thì điểm thôn cách nhà
474 m, tâm xã cách 2,3 km. Thôn chỉ có số thì không được dùng: gộp xã làm số bị lặp, và điểm "Thôn 2" trên bản đồ chỉ gần nhà
hơn tâm xã ở 46% số thôn, như tung đồng xu. Tin nêu thôn đánh số vẫn giữ tâm xã và bán kính cả xã.

Chỉ tra trong các xã người gửi đã nêu, và chỉ nhận tên đứng ngay sau chữ "thôn", "buôn", "khu phố"... Danh bạ thiếu khoảng một
nửa số thôn, nên không thấy thì không kết luận gì.
"""

from __future__ import annotations

import csv
import logging
import math
from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from cuunan.geo.coords import haversine_m
from cuunan.nlp.hamlet import hamlet_name_key, words_after_markers

log = logging.getLogger(__name__)

FIELDS = ("commune_code", "name", "lat", "lon", "osm_id")
# 94% nhà nằm trong vòng này quanh điểm thôn [Đã đo: 24/12/2026, 226 địa chỉ, 83 thôn, mỗi thôn tính một lần]
HAMLET_RADIUS_M = 2_000.0
# Hai điểm cùng tên gần nhau hơn mức này là một thôn được vẽ hai lần
SAME_HAMLET_M = 1_000.0
# "thôn Mỹ Xuân Đông" không phải "Mỹ Xuân": thiếu tên đủ trong danh bạ thì thà không biết
_NAME_GOES_ON = frozenset({"dong", "tay", "nam", "bac", "thuong", "ha", "trung"})
# "thôn Phú Hòa 3 người kẹt": số đếm người, không phải thôn Phú Hòa 3
_COUNTED = frozenset({"nguoi", "ng", "ho", "nha", "me", "ba", "em", "be", "chau", "ong", "cu", "met", "m"})


@dataclass(frozen=True, slots=True)
class Hamlet:
    commune_code: str
    name: str
    lat: float
    lon: float


class HamletMap:
    def __init__(self, hamlets: Iterable[Hamlet]) -> None:
        self._by_commune: dict[str, dict[str, list[Hamlet]]] = defaultdict(lambda: defaultdict(list))
        for h in hamlets:
            self._by_commune[h.commune_code][hamlet_name_key(h.name)].append(h)

    @classmethod
    def load(cls, path: Path) -> HamletMap | None:
        """``None`` khi không có tệp hay tệp hỏng: hệ thống chạy tiếp với tâm xã như trước."""
        if not path.is_file():
            return None
        try:
            with path.open(encoding="utf-8", newline="") as fh:
                rows = csv.DictReader(line for line in fh if not line.startswith("#"))
                return cls(
                    Hamlet(r["commune_code"], r["name"], float(r["lat"]), float(r["lon"])) for r in rows
                )
        except (OSError, ValueError, KeyError, TypeError):
            log.exception("không đọc được danh bạ thôn %s; vị trí cấp thôn sẽ dùng tâm xã", path.name)
            return None

    def find(self, text: str, commune_codes: Iterable[str]) -> list[Hamlet]:
        """Các nơi khác nhau mà tên thôn trong tin có thể chỉ tới; rỗng khi danh bạ không có tên đó."""
        known = [names for code in commune_codes if (names := self._by_commune.get(code)) is not None]
        found: list[Hamlet] = []
        for words in words_after_markers(text):
            for h in _longest_name(words, known):
                if all(
                    h.commune_code != f.commune_code
                    or haversine_m(h.lat, h.lon, f.lat, f.lon) > SAME_HAMLET_M
                    for f in found
                ):
                    found.append(h)
        return found

    def nearest(self, lat: float, lon: float, within_m: float) -> Hamlet | None:
        """Thôn có tên gần điểm nhất, để gọi tên một chỗ trên bản đồ."""
        around = [
            (haversine_m(lat, lon, h.lat, h.lon), h.name, h)
            for names in self._by_commune.values()
            for places in names.values()
            for h in places
        ]
        off, _, hamlet = min(around, key=lambda a: a[:2], default=(math.inf, "", None))
        return hamlet if off <= within_m else None


def _longest_name(words: Sequence[str], known: list[dict[str, list[Hamlet]]]) -> list[Hamlet]:
    for size in range(len(words), 0, -1):
        key = "".join(words[:size])
        if hits := [h for names in known for h in names.get(key, ())]:
            return [] if _name_goes_on(words[size:]) else hits
    return []


def _name_goes_on(rest: Sequence[str]) -> bool:
    if not rest:
        return False
    if rest[0].isdigit():
        return len(rest) < 2 or rest[1] not in _COUNTED
    return rest[0] in _NAME_GOES_ON
