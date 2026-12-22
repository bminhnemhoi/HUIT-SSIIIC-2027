"""Rút bảng danh thắng gọn cho web: web/public/geo3d/danh-thang/bang.json, từ data/reference/danh-thang.json.

python data/tools/vn3d/danh_thang_web.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
GIU = ("id", "ten", "tinh", "lon", "lat", "goc", "dai", "rong", "cao", "mat_0", "uoc_tinh", "thay_nha")

noi = json.loads((ROOT / "data/reference/danh-thang.json").read_text(encoding="utf-8"))["noi"]
ra = [{k: x[k] for k in GIU if k in x} for x in noi]
dich = ROOT / "web/public/geo3d/danh-thang/bang.json"
dich.write_text(json.dumps(ra, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
print(len(ra), "nơi,", dich.stat().st_size // 1024, "KB")
