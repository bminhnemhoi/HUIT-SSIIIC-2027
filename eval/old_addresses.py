"""Kiểm bộ giải địa danh trên mọi xã cũ của cả nước (F08 AC-F08-02, AC-F08-06).

Với mỗi tỉnh mới, dựng ``AdminResolver`` của riêng tỉnh đó rồi hỏi:

* địa chỉ cũ ghi đủ xã, huyện, tỉnh ("Xã Ea Lâm Huyện Sông Hinh Tỉnh Phú Yên" và dạng trơn "Ea Lâm, Sông Hinh, Phú
  Yên") có ra đúng xã mới không;
* tin chỉ nêu huyện và tỉnh cũ có bị gắn vào một xã không (phải là không).

Đáp án là kết quả ``vietnamadminunits.convert_address`` trên tên chính thức viết đầy đủ. Bộ giải dùng cùng dữ liệu đó,
nên đây là phép kiểm luật đọc tên, không phải phép đo trên tin thật của người dân. Không gọi mạng.

    cd backend && PYTHONIOENCODING=utf-8 uv run python ../eval/old_addresses.py [--province "Đắk Lắk"] [--errors]
"""

from __future__ import annotations

import argparse
from collections import defaultdict

from cuunan.geo.admin import _COMMON_WORD_NAMES, AdminResolver, _clean, _vau_rows, convert_address
from cuunan.geo.locate import MIN_COMMUNE_SCORE


def old_units() -> dict[str, list[tuple[dict, str]]]:
    """Tỉnh mới → danh sách (xã cũ, mã xã mới đúng)."""
    by_province: dict[str, list[tuple[dict, str]]] = defaultdict(list)
    for u in _vau_rows(
        "SELECT ward, district, province, wardShort, districtShort, districtType, provinceShort "
        "FROM admin_units_legacy WHERE ward IS NOT NULL"
    ):
        new = convert_address(f"{u['ward']}, {u['district']}, {u['province']}")
        if new is not None and new.ward_code is not None and new.province is not None:
            by_province[new.province].append((u, str(new.ward_code)))
    return by_province


def check(province: str, units: list[tuple[dict, str]]) -> tuple[int, int, list[str]]:
    """(số địa chỉ, số huyện, các câu sai)."""
    resolver = AdminResolver([province])

    def commune(text: str) -> str | None:
        m = resolver.resolve(text)
        return m.ward_code if m is not None and m.score >= MIN_COMMUNE_SCORE else None

    asked, errors = 0, []
    for u, truth in units:
        texts = [f"{u['ward']} {u['district']} {u['province']}"]
        if not u["wardShort"].isdigit() and _clean(u["wardShort"]) not in _COMMON_WORD_NAMES:
            texts.append(f"{u['wardShort']}, {u['districtShort']}, {u['provinceShort']}")
        for text in texts:
            asked += 1
            if (got := commune(text)) != truth:
                errors.append(f"sai xã: {text!r} ra {got}, đúng là {truth}")
    districts = {(u["districtType"], u["districtShort"], u["provinceShort"]) for u, _ in units}
    for unit, district, old_province in sorted(districts):
        text = f"nhà ở {unit} {district}, {old_province} nước lên"
        if (got := commune(text)) is not None:
            errors.append(f"huyện thành xã: {text!r} ra {got}")
    return asked, len(districts), errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--province", help="chỉ một tỉnh mới, ví dụ 'Đắk Lắk'")
    parser.add_argument("--errors", action="store_true", help="in từng câu sai")
    args = parser.parse_args()
    asked = districts = 0
    errors: list[str] = []
    for province, units in sorted(old_units().items()):
        if args.province and _clean(args.province) not in _clean(province):
            continue
        n, d, wrong = check(province, units)
        asked, districts, errors = asked + n, districts + d, errors + [f"{province}: {e}" for e in wrong]
    in_commune = sum("sai xã" in e for e in errors)
    print(f"địa chỉ cũ ghi đủ: {asked}, sai xã: {in_commune}")
    print(f"chỉ nêu huyện và tỉnh cũ: {districts}, bị gắn vào một xã: {len(errors) - in_commune}")
    if args.errors:
        print(*errors, sep="\n")


if __name__ == "__main__":
    main()
