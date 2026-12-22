"""Ranh giới 34 tỉnh và 3.321 xã sau 1/7/2025: đọc src/communes/wards.zip, ghi src/stage/{communes,provinces}.parquet (EPSG:4326 và 3857).

Nguồn: kho thanglequoc/vietnamese-provinces-database (MIT), hình lấy từ Bản đồ tham khảo sắp xếp đơn vị hành chính
(sapnhap.bando.com.vn). Không vẽ thêm, không sửa hình. Dừng nếu thiếu xã hay thiếu Hoàng Sa, Trường Sa.
"""
import io
import json
import re
import urllib.request
import zipfile

import geopandas as gpd
from shapely.geometry import shape

from common import OUT, SRC

COMMIT = "8b78ba5118715e1fa81769286724db79346abf52"
URL = f"https://raw.githubusercontent.com/thanglequoc/vietnamese-provinces-database/{COMMIT}/json/vn_provinces_wards_geojson.zip"
ZIP = SRC / "communes" / "wards.zip"


def main():
    if not ZIP.exists():
        ZIP.parent.mkdir(parents=True, exist_ok=True)
        ZIP.write_bytes(urllib.request.urlopen(URL, timeout=120).read())
    prov, com = [], []
    with zipfile.ZipFile(io.BytesIO(ZIP.read_bytes())) as z:
        for n in sorted(n for n in z.namelist() if n.endswith(".geojson")):
            f = json.loads(z.read(n))
            f = f["features"][0] if f["type"] == "FeatureCollection" else f
            p = f["properties"]
            row = {"code": p["code"], "name": p["fullName"], "province_code": re.match(r"geojson/(\d+)_", n)[1], "geometry": shape(f["geometry"])}
            (com if "/wards/" in n else prov).append(row)
    names = {p["code"]: p["name"] for p in prov}
    assert len(prov) == 34 and len({c["code"] for c in com}) == 3321, (len(prov), len(com))
    by = {c["code"]: c for c in com}
    assert by["20333"]["name"] == "Đặc khu Hoàng Sa" and names[by["20333"]["province_code"]] == "Thành phố Đà Nẵng"
    assert by["22736"]["name"] == "Đặc khu Trường Sa" and names[by["22736"]["province_code"]].startswith("Tỉnh Khánh Ho")
    (SRC / "stage").mkdir(parents=True, exist_ok=True)
    out = []
    for c in com:
        c["province"] = names[c["province_code"]]
        out.append({"code": c["code"], "name": c["name"], "province": c["province"], "province_code": c["province_code"],
                    "bbox": [round(v, 5) for v in c["geometry"].bounds], "houses": None})
    for name, rows in (("provinces", prov), ("communes", com)):
        g = gpd.GeoDataFrame(rows, crs=4326)
        assert g.geometry.is_valid.all()
        g.to_parquet(SRC / "stage" / f"{name}_ll.parquet")
        g.to_crs(3857).to_parquet(SRC / "stage" / f"{name}.parquet")
    OUT.mkdir(parents=True, exist_ok=True)
    (SRC / "stage" / "communes.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print("tỉnh", len(prov), "xã", len(com), "đỉnh", int(g.count_coordinates().sum()))


if __name__ == "__main__":
    main()
