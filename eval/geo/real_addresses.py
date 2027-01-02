"""Đo bước giải tên xã trên địa chỉ thật (F08): câu chỉ có tên xã, huyện, tỉnh cũ có ra đúng xã mới không.

Đầu vào là tệp của ``build_real_addresses.py``. Mỗi tên đơn vị ("Hòa Trị, Phú Hòa, Phú Yên") tính một lần dù có bao nhiêu
nhà cùng ghi. Một xã được coi là đúng khi ít nhất 20% số nhà mang tên đó nằm trong xã ấy, vì xã cũ có thể bị chia và vì
người vẽ bản đồ đôi khi ghi sai. Bốn kết quả:

* ``dung``: trả đúng xã;
* ``co_bao``: trả một phần của xã cũ đã bị chia, câu báo có nêu xã đúng và bảo hỏi thôn;
* ``sai``: trả xã khác mà không báo;
* ``hoi_lai``: không gắn xã, sự vụ chờ người trực hỏi lại.

Nhóm ``giu-rieng`` là các tỉnh KHÔNG dùng để chỉnh quy tắc. Mỗi lần mở nhóm này phải ghi một dòng ở ``eval/geo/README.md``;
nhóm này chỉ in số tổng, không in địa chỉ sai.

    cd backend && uv run python ../eval/geo/real_addresses.py <dia-chi-that.jsonl> --group phat-trien [--errors]
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from collections.abc import Iterable
from pathlib import Path

from cuunan.geo.admin import AdminMatch, AdminResolver
from cuunan.geo.locate import MIN_COMMUNE_SCORE
from cuunan.nlp.normalize import fold

DEV_PROVINCES = (
    "Đắk Lắk", "Khánh Hòa", "Gia Lai", "Lâm Đồng", "Đồng Nai",
    "Nghệ An", "Thanh Hóa", "Hồ Chí Minh", "Cần Thơ", "Tây Ninh",
)  # fmt: skip
GROUPS = ("phat-trien", "giu-rieng")
OUTCOMES = ("dung", "co_bao", "sai", "hoi_lai")
MIN_SHARE = 0.2


def read_rows(path: Path, group: str) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        rows = [json.loads(line) for line in fh]
    dev = group == "phat-trien"
    return [r for r in rows if (r["province_new"] in DEV_PROVINCES) == dev and unit_text(r)]


def unit_text(row: dict) -> str:
    """ "Hòa Trị, Phú Hòa, Phú Yên"; rỗng khi thiếu xã hoặc huyện."""
    parts = [row.get("subdistrict"), row.get("district"), row.get("province") or row.get("city")]
    clean = [(p or "").strip(" ,") for p in parts]
    return ", ".join(p for p in clean if p) if clean[0] and clean[1] else ""


def by_unit(rows: Iterable[dict]) -> dict[str, dict[str, list[dict]]]:
    """Tỉnh mới → tên đơn vị → các địa chỉ ghi tên đó."""
    out: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for r in rows:
        out[r["province_new"]][unit_text(r)].append(r)
    return out


def right_codes(rows: list[dict]) -> set[str]:
    share = Counter(str(r["code"]) for r in rows)
    return {code for code, n in share.items() if n >= MIN_SHARE * len(rows)}


def answer(resolver: AdminResolver, text: str) -> AdminMatch | None:
    found = resolver.resolve(text)
    return found if found is not None and found.score >= MIN_COMMUNE_SCORE else None


def outcome(found: AdminMatch | None, right: set[str]) -> str:
    if found is None:
        return "hoi_lai"
    if found.ward_code in right:
        return "dung"
    return "co_bao" if right & {code for code, _ in found.also} else "sai"


def wilson(hits: int, n: int) -> tuple[float, float]:
    """Khoảng Wilson 95%."""
    p, z2 = hits / n, 1.959964**2
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = math.sqrt(z2) * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("addresses", type=Path)
    parser.add_argument("--group", choices=GROUPS, required=True)
    parser.add_argument("--errors", action="store_true", help="in từng tên sai (chỉ nhóm phát triển)")
    args = parser.parse_args()
    if args.errors and args.group != "phat-trien":
        parser.error("không xem lỗi của nhóm giữ riêng: xem rồi thì nhóm này không còn giữ riêng")

    rows = read_rows(args.addresses, args.group)
    counts: dict[str, Counter[str]] = {"có dấu": Counter(), "không dấu": Counter()}
    for province, units in sorted(by_unit(rows).items()):
        resolver = AdminResolver([province])
        for text, group in units.items():
            right = right_codes(group)
            for form, asked in (("có dấu", text), ("không dấu", fold(text))):
                found = answer(resolver, asked)
                result = outcome(found, right)
                counts[form][result] += 1
                if args.errors and form == "có dấu" and result == "sai" and found is not None:
                    print(f"{province}: {asked!r} ra {found.ward}")
    print(f"nhóm {args.group}: {len(rows)} địa chỉ, {counts['có dấu'].total()} tên đơn vị")
    for form, c in counts.items():
        n = c.total()
        cells = []
        for name in OUTCOMES:
            low, high = wilson(c[name], n)
            cells.append(f"{name} {c[name]} ({100 * c[name] / n:.1f}%, {100 * low:.1f}–{100 * high:.1f}%)")
        print(f"  {form}: " + "; ".join(cells))


if __name__ == "__main__":
    main()
