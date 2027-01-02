"""Ảnh chụp thật cho thẻ danh thắng, lấy từ Wikimedia Commons.

Danh sách dưới đây do người xem từng ảnh rồi chọn (23/12/2026): ảnh gần tọa độ nhất thường chụp thứ khác,
nên không chọn tự động. Nơi không có ảnh rõ đúng công trình thì để trống, không thay bằng ảnh khác.

Chạy: uv run --no-project --with pillow python data/tools/anh_danh_thang.py <anh-that.json>
Ra: web/public/geo3d/danh-thang/anh/<id>.webp và anh.json (tác giả, giấy phép, trang gốc).
"""

import io
import json
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[2] / "web/public/geo3d/danh-thang"
CHON = {
    "lang-bac": "File:Ho_Chi_Minh_Mausoleum_Hanoi_(39513836992).jpg",
    "van-mieu": "File:20220605_Temple_of_Literature,_Hanoi_13.jpg",
    "sa-pa": "File:Nha_tho_Da_,_Sapa_vietnam_-_panoramio.jpg",
    "hai-phong": "File:Nha_hat_tp.jpg",
    "bai-dinh": "File:Ninh_Binh_vue_d%27en_haut.jpg",
    "thanh-nha-ho": "File:Ho_dynasty%27s_citadel,_Vietnam.jpg",
    "ngo-mon": "File:Hue-Imperial-City-Culture-Pham-Travel.jpg",
    "cau-rong": "File:Han_River,_Da_Nang,_Vietnam.jpg",
    "chua-cau": "File:Japanese_Covered_Bridge_(15241765447).jpg",
    "kon-tum": "File:Kontum_wooden_catholic_church.jpg",
    "po-nagar": "File:Th%C3%A1p_B%C3%A0_PONAGAR_-_panoramio.jpg",
    "thap-nhan": "File:Thap_Nhan_Hindu_temple,_Tuy_Hoa,_Phu_Yen_province,_Vietnam_23.jpg",
    "ga-da-lat": "File:Dalat_Train_Station_(23009048936).jpg",
    "dong-nai": "File:B%E1%BB%ADu_Long,_Bien_Hoa,_Dong_Nai,_Vietnam_-_panoramio_(25).jpg",
    "duc-ba": "File:Lascar_Saigon_Notre-Dame_Basilica_(4607950554).jpg",
    "landmark-81": "File:T%C3%B2a_nh%C3%A0_Landmark_81_(52353066123).jpg",
    "toa-thanh": "File:T%C3%B2a_Th%C3%A1nh_T%C3%A2y_Ninh_042013.JPG",
    "dong-thap": "File:M%E1%BB%B9_Tho,_Tien_Giang,_Vietnam_-_panoramio_(6).jpg",
    "mieu-ba": "File:Chau_doc-_chua_ba_chua_xu_-_panoramio.jpg",
    "cau-can-tho": "File:Can_Tho_Bridge.jpg",
}


def tai(url: str) -> bytes:
    for lan in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "map-photo-fetch/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except OSError:
            if lan == 3:
                raise
            time.sleep(2 * (lan + 1))
    raise AssertionError


def main() -> None:
    kho = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["anh"]
    theo_trang = {a["trang_goc"].split("/wiki/")[-1]: a for a in kho}
    (OUT / "anh").mkdir(exist_ok=True)
    bang = {}
    for ma, trang in CHON.items():
        a = theo_trang[trang]
        im = Image.open(io.BytesIO(tai(a["anh_nho"]))).convert("RGB")
        im.thumbnail((500, 500))
        im.save(OUT / "anh" / f"{ma}.webp", quality=80, method=6)
        bang[ma] = {
            "rong": im.width,
            "cao": im.height,
            "tac_gia": a["tac_gia"],
            "giay_phep": a["giay_phep"],
            "trang_goc": a["trang_goc"],
            "nam": a["nam"],
        }
    (OUT / "anh.json").write_text(
        json.dumps(bang, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    print(len(bang), "ảnh")


if __name__ == "__main__":
    main()
