"""Giải địa chỉ hành chính: tên CŨ (63 tỉnh, có huyện) → đơn vị MỚI (34 tỉnh, 2 cấp, từ 1/7/2025).

Người dân vẫn viết "xã Hòa Thịnh, huyện Tây Hòa, Phú Yên" dù Phú Yên đã nhập vào Đắk Lắk.
Thư viện ``vietnamadminunits`` (MIT) có hai hàm, mỗi hàm sai theo một kiểu (đã thử thực tế):

* ``convert_address`` (cũ → mới) đúng với chuỗi kiểu cũ nhưng không nhận chuỗi kiểu mới;
* ``parse_address`` (kiểu mới) với chuỗi kiểu cũ có thể khớp nhầm TÊN HUYỆN cũ thành tên xã
  mới trùng tên ("huyện Tây Hòa" → "Xã Tây Hòa"), và với văn bản tự do có thể khớp bậy
  ("có bà già" → "Xã Cô Ba, Cao Bằng").

Vì vậy bộ giải ở đây sinh nhiều ứng viên, CHẤM ĐIỂM bằng bằng chứng có trong chính văn bản,
loại ứng viên ngoài địa bàn hoạt động, và trả về cả điểm để tầng trên quyết định có hỏi lại không.
"""

from __future__ import annotations

import csv
import re
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from vietnamadminunits import convert_address, parse_address

from cuunan.nlp.normalize import fold

_PUNCT = re.compile(r"[^\w\s]")
_SPACES = re.compile(r"\s+")
# Dấu hiệu chuỗi viết theo địa giới CŨ: còn cấp huyện/quận/thị xã
_OLD_MARKERS = re.compile(r"\b(huyen|quan|thi xa|tx|h)\b")
# Chỗ bắt đầu một cụm địa chỉ trong câu
_ADDR_START = re.compile(r"\b(o|tai|thon|xom|ap|khu pho|kp|to|xa|phuong|p|thi tran|tt)\b")


def _clean(text: str) -> str:
    return _SPACES.sub(" ", _PUNCT.sub(" ", fold(text))).strip()


def _contains(haystack: str, needle: str | None) -> bool:
    if not needle:
        return False
    n = _clean(needle)
    return bool(n) and f" {n} " in f" {haystack} "


@dataclass(frozen=True, slots=True)
class AdminMatch:
    ward: str  # tên đầy đủ đơn vị mới, ví dụ "Xã Hòa Thịnh"
    province: str  # "Tỉnh Đắk Lắk"
    ward_code: str
    lat: float
    lon: float
    old_text: str | None  # "Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên" nếu giải từ tên cũ
    method: str  # alias | convert | parse
    score: float  # bằng chứng trong văn bản; < 2 nghĩa là chưa đủ tin


def _short_ward_needle(short_ward: str | None, ward_type: str | None) -> str | None:
    if short_ward and short_ward.isdigit():  # "Phường 9" — riêng số "9" không đủ
        return f"{ward_type or ''} {short_ward}"
    return short_ward


class AdminResolver:
    def __init__(self, operating_provinces: Iterable[str], aliases_csv: Path | None = None) -> None:
        self._provinces = {
            _clean(p).removeprefix("tinh ").removeprefix("thanh pho ") for p in operating_provinces
        }
        self._aliases: list[tuple[str, AdminMatch]] = []
        if aliases_csv is not None and aliases_csv.exists():
            self._load_aliases(aliases_csv)

    # ------------------------------------------------------------ gazetteer địa phương
    def _load_aliases(self, path: Path) -> None:
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                try:
                    match = AdminMatch(
                        ward=row["new_ward"],
                        province=row["new_province"],
                        ward_code=str(row["ward_code"]),
                        lat=float(row["lat"]),
                        lon=float(row["lon"]),
                        old_text=", ".join(
                            x
                            for x in (row.get("old_ward"), row.get("old_district"), row.get("old_province"))
                            if x
                        )
                        or None,
                        method="alias",
                        score=3.0,
                    )
                except (KeyError, ValueError):
                    continue
                alias = _clean(row.get("alias_text", ""))
                if len(alias) >= 4:
                    self._aliases.append((alias, match))
        self._aliases.sort(key=lambda t: len(t[0]), reverse=True)  # khớp dài nhất trước

    def _in_scope(self, province: str | None) -> bool:
        if not self._provinces:
            return True
        p = _clean(province or "").removeprefix("tinh ").removeprefix("thanh pho ")
        return p in self._provinces

    # ------------------------------------------------------------ giải
    def resolve(self, text: str) -> AdminMatch | None:
        hay = _clean(text)
        if not hay:
            return None
        for alias, match in self._aliases:
            if f" {alias} " in f" {hay} ":
                return match
        best: AdminMatch | None = None
        for chunk in self._chunks(text, hay):
            for cand in self._candidates(chunk, hay):
                if best is None or cand.score > best.score:
                    best = cand
        return best

    @staticmethod
    def _chunks(text: str, hay: str) -> list[str]:
        chunks = [text]
        m = _ADDR_START.search(hay)
        if m:
            words = hay[m.start() :].split()
            chunks.append(" ".join(words[:14]))
        return chunks

    def _candidates(self, chunk: str, hay: str) -> list[AdminMatch]:
        out: list[AdminMatch] = []
        old_style = bool(_OLD_MARKERS.search(hay))
        conv = _safe(convert_address, chunk)
        if conv is not None and conv.ward_code and self._in_scope(conv.province):
            old = getattr(conv, "OldAdminUnit", None)
            score = 0.0
            if old is not None:
                score += 2.0 * _contains(hay, _short_ward_needle(old.short_ward, old.ward_type))
                score += 1.0 * _contains(hay, old.short_district)
                score += 1.0 * _contains(hay, old.short_province)
            score += 0.25 * old_style
            out.append(
                AdminMatch(
                    ward=conv.ward,
                    province=conv.province,
                    ward_code=str(conv.ward_code),
                    lat=float(conv.latitude),
                    lon=float(conv.longitude),
                    old_text=f"{old.ward}, {old.district}, {old.province}" if old is not None else None,
                    method="convert",
                    score=score,
                )
            )
        parsed = _safe(parse_address, chunk)
        if parsed is not None and parsed.ward_code and self._in_scope(parsed.province):
            needle = _short_ward_needle(parsed.short_ward, parsed.ward_type)
            score = 2.0 * _contains(hay, needle) + 1.0 * _contains(hay, parsed.short_province)
            # Tên xã mới trùng tên huyện cũ có trong câu ("huyện Tây Hòa") → gần như chắc là khớp nhầm
            n = _clean(needle or "")
            if n and re.search(rf"\b(huyen|h|quan|thi xa|tx) {re.escape(n)}\b", hay):
                score -= 2.5
            out.append(
                AdminMatch(
                    ward=parsed.ward,
                    province=parsed.province,
                    ward_code=str(parsed.ward_code),
                    lat=float(parsed.latitude),
                    lon=float(parsed.longitude),
                    old_text=None,
                    method="parse",
                    score=score,
                )
            )
        return out


def _safe(fn, text: str):  # type: ignore[no-untyped-def]
    try:
        return fn(text)
    except Exception:  # thư viện ném nhiều kiểu lỗi khác nhau khi không khớp
        return None


@lru_cache(maxsize=4)
def get_resolver(provinces: tuple[str, ...], aliases_csv: str | None) -> AdminResolver:
    return AdminResolver(provinces, Path(aliases_csv) if aliases_csv else None)
