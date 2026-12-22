"""Tải nguồn cho danh thắng: đối tượng OpenStreetMap quanh từng nơi (Overpass), có đệm trên đĩa, mỗi lúc một lời gọi.

python data/tools/blender_danh_thang/tai_nguon.py <kairos-geo/src/danh-thang>

Mỗi nơi một tệp <id>.json. Chạy lại thì bỏ qua tệp đã có. Dữ liệu © OpenStreetMap contributors, ODbL 1.0.
"""

import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# Các máy chủ Overpass công cộng; máy đang quá tải thì chờ rồi thử máy kế.
URLS = [
    "https://overpass.openstreetmap.fr/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
]
# id: (vĩ độ, kinh độ gần đúng để tìm, bán kính lấy nền nhà (m), bán kính tìm theo tên (m), mẫu tên)
TIM = {
    "lang-bac": (21.0367, 105.8347, 150, 600, "Lăng Chủ tịch|Ho Chi Minh Mausoleum"),
    "van-mieu": (21.0285, 105.8357, 200, 400, "Khuê Văn|Văn Miếu|Đại Thành"),
    "cao-bang": (22.8549, 106.7220, 400, 3000, "Bản Giốc|Trúc Lâm|Phật Tích"),
    "lung-cu": (23.3634, 105.3163, 200, 2000, "Lũng Cú|Cột cờ"),
    "dien-bien": (21.3857, 103.0165, 250, 2500, "Tượng đài|tượng đài|Chiến thắng"),
    "lai-chau": (22.3870, 103.4700, 300, 4000, "Tượng đài|Quảng trường|Hội nghị|Bảo tàng|Nhà thờ"),
    "pa-uon": (21.8780, 103.5960, 100, 6000, "Pá Uôn|Pa Uon"),
    "sa-pa": (22.3353, 103.8424, 120, 500, "Nhà thờ|Sa Pa|Church"),
    "thai-nguyen": (21.5940, 105.8400, 300, 2500, "Bảo tàng|Nhà thờ|Quảng trường|Chùa"),
    "lang-son": (21.8500, 106.7600, 200, 14000, "Ga Đồng Đăng|Ga Lạng Sơn|Nhà thờ|Chùa|Đền|Bảo tàng"),
    "ha-long": (20.9000, 107.0300, 100, 9000, "Đảo|Hòn|Hang|Đỉnh"),
    "chua-dau": (21.0353, 106.0418, 200, 1500, "Chùa Dâu|Hòa Phong|Pháp Vân|Diên Ứng"),
    "den-hung": (21.3680, 105.3240, 500, 1500, "Đền|Lăng|Hùng|Chùa"),
    "hai-phong": (20.8573, 106.6817, 150, 1000, "Nhà hát|Opera"),
    "chua-keo": (20.4096, 106.2300, 250, 2500, "Keo|Gác chuông"),
    "bai-dinh": (20.2757, 105.8650, 500, 1500, "Tháp|Bái Đính|Điện"),
    "thanh-nha-ho": (20.0780, 105.6050, 600, 1500, "Cổng|Cửa|Thành nhà Hồ|Thành Nhà Hồ"),
    "nghe-an": (18.6700, 105.6900, 300, 14000, "Quảng trường Hồ Chí Minh|Tượng|Làng Sen|Kim Liên|Hoàng Trù"),
    "dong-loc": (18.3760, 105.6890, 500, 3000, "Đồng Lộc|Tháp chuông|Tượng đài|Tháp"),
    "hien-luong": (17.0040, 107.0520, 250, 1500, "Hiền Lương|Cột cờ|Bến Hải"),
    "ngo-mon": (16.4683, 107.5790, 200, 600, "Ngọ Môn|Thái Hòa|Noon Gate"),
    "cau-rong": (16.0611, 108.2275, 100, 1200, "Cầu Rồng|Dragon"),
    "chua-cau": (15.8771, 108.3260, 60, 300, "Chùa Cầu|Lai Viễn|Japanese"),
    "my-son": (15.7640, 108.1240, 500, 1200, "Mỹ Sơn|My Son|Tháp|Nhóm|Group|^[A-H][0-9]*$"),
    "kon-tum": (14.3440, 108.0060, 200, 1500, "Nhà thờ|Chính tòa|gỗ|Cathedral"),
    "thap-doi": (13.7860, 109.2110, 150, 800, "Tháp Đôi|Tháp|Twin"),
    "thap-nhan": (13.0880, 109.3040, 200, 1200, "Tháp Nhạn|Nhạn"),
    "po-nagar": (12.2654, 109.1954, 150, 500, "Po Nagar|Ponagar|Tháp|Pô Nagar"),
    "ga-da-lat": (11.9417, 108.4540, 150, 600, "Ga Đà Lạt|Đà Lạt"),
    "dong-nai": (10.9490, 106.8720, 400, 3500, "Văn [Mm]iếu|Trấn Biên"),
    "duc-ba": (10.7798, 106.6990, 120, 300, "Đức Bà|Notre"),
    "landmark-81": (10.7949, 106.7220, 150, 400, "Landmark 81"),
    "toa-thanh": (11.3036, 106.1335, 200, 800, "Tòa [Tt]hánh|Toà [Tt]hánh|Đền Thánh|Cao Dai"),
    "dong-thap": (10.3600, 106.3730, 200, 1500, "Vĩnh Tràng"),
    "vinh-long": (9.9170, 106.3050, 300, 2500, "Chùa|Âng|Ang"),
    "mieu-ba": (10.6830, 105.0800, 250, 1500, "Miếu Bà|Chúa Xứ|Tây An|Thoại"),
    "cau-can-tho": (10.0350, 105.8100, 100, 4000, "Cầu Cần Thơ|Can Tho Bridge"),
    "mui-ca-mau": (8.6155, 104.7240, 500, 3000, "Mũi|Mốc|Cột|Biểu tượng|Panorama"),
}


def query(q):
    data = urllib.parse.urlencode({"data": q}).encode()
    wait = 10
    for k in range(30):
        try:
            req = urllib.request.Request(URLS[k % len(URLS)], data, {"User-Agent": "geo-research-script/1.0"})
            with urllib.request.urlopen(req, timeout=70) as r:
                return json.load(r)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code not in (429, 502, 503, 504):
                raise
            print("chờ", wait, e, flush=True)
            time.sleep(wait)
            wait = min(wait * 1.6, 300)
    raise SystemExit("Overpass không trả lời")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for key, (lat, lon, near, far, name) in TIM.items():
        path = out / f"{key}.json"
        if path.exists():
            continue
        box = lambda m: f"({lat - m / 110574:.5f},{lon - m / 104000:.5f},{lat + m / 110574:.5f},{lon + m / 104000:.5f})"
        a, b = box(near), box(far)
        kinds = "".join(f'{"nw" if k == "historic" else "way"}{a}["{k}"];' for k in ("building", "building:part", "historic", "tourism", "man_made", "bridge"))
        res = query(f'[out:json][timeout:60];({kinds}nwr{b}["name"~"{name}"];);out body geom;')
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        print(key, len(res["elements"]), flush=True)
        time.sleep(3)


if __name__ == "__main__":
    main()
