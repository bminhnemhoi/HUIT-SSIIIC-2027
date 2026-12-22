"""Tra đối tượng OpenStreetMap theo tên qua Nominatim khi Overpass quá tải; đệm trên đĩa, 1,2 giây một lượt.

python data/tools/blender_danh_thang/tra_ten.py <kairos-geo/src/danh-thang>

Kết quả ở ten.json: câu hỏi -> danh sách (loại, mã OSM, tên, lon, lat, hình). Dữ liệu © OpenStreetMap contributors, ODbL 1.0.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HOI = """Tượng đài Chiến thắng Điện Biên Phủ|Chùa Phật Tích Trúc Lâm Bản Giốc|Thác Bản Giốc|Nhà thờ đá Sa Pa|Bảo tàng Văn hóa các dân tộc Việt Nam
Ga Đồng Đăng|Ga Lạng Sơn|Chùa Dâu, Thuận Thành|Đền Thượng, Đền Hùng|Lăng Hùng Vương|Gác chuông chùa Keo|Chùa Keo, Thái Bình|Bảo tháp chùa Bái Đính
Cổng Nam Thành nhà Hồ|Thành nhà Hồ|Quảng trường Hồ Chí Minh, Vinh|Tháp chuông Đồng Lộc|Ngã ba Đồng Lộc|Mỹ Sơn|Nhà thờ chính tòa Kon Tum|Nhà thờ gỗ Kon Tum
Tháp Đôi, Quy Nhơn|Tháp Nhạn, Tuy Hòa|Tháp Bà Ponagar|Ga Đà Lạt|Văn miếu Trấn Biên|Chùa Vĩnh Tràng|Chùa Âng, Trà Vinh|Miếu Bà Chúa Xứ Núi Sam
Mốc tọa độ quốc gia Mũi Cà Mau|Mũi Cà Mau|Quảng trường nhân dân Lai Châu|Tượng đài Bác Hồ Lai Châu|Trung tâm hội nghị văn hóa tỉnh Lai Châu|Cầu kính Rồng Mây|Nhà thờ Lai Châu
Cột cờ Hà Nội, Mũi Cà Mau|Khu di tích Nguyễn Sinh Sắc|Tòa Thánh Tây Ninh|Nhà thờ Đức Bà Sài Gòn|Landmark 81|Nhà thờ chính tòa Lạng Sơn|Cầu Cần Thơ""".replace("\n", "|").split("|")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = Path(sys.argv[1]) / "ten.json"
    kho = json.loads(path.read_text("utf-8")) if path.exists() else {}
    for q in HOI:
        if q in kho:
            continue
        u = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode({"q": q, "countrycodes": "vn", "format": "jsonv2", "limit": 4, "polygon_geojson": 1})
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "geo-research-script/1.0"}), timeout=30) as r:
                res = json.load(r)
        except (urllib.error.URLError, TimeoutError) as e:
            print("LỖI", q, e)
            time.sleep(10)
            continue
        kho[q] = [[x["osm_type"], x["osm_id"], x["name"], float(x["lon"]), float(x["lat"]), x["geojson"], x["category"] + "=" + x["type"], x["display_name"]] for x in res]
        path.write_text(json.dumps(kho, ensure_ascii=False), encoding="utf-8")
        for x in kho[q] or [["-"] * 8]:
            print(q, "|", *x[:5], x[5]["type"] if x[5] != "-" else "", x[6], str(x[7])[:70])
        time.sleep(1.2)


if __name__ == "__main__":
    main()
