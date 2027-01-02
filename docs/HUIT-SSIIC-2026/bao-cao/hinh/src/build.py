"""Dựng mọi hình Graphviz của báo cáo: sinh .dot (từ script h*_*.py nếu có), xuất PNG 200 dpi, ghi dpi vào tệp.

Chạy trong thư mục này: python build.py [tên ...]   (không đối số: dựng tất cả).
Cần Graphviz (lệnh dot) trên PATH và Pillow. Hình 2.3 đọc bảng ALLOWED của backend trong chính cây mã này.
Khi đã chốt tên sản phẩm: đặt biến môi trường TEN_SAN_PHAM="Tên" rồi chạy lại để thay {{TEN_SAN_PHAM}} trong hình.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from PIL import Image

SRC = Path(__file__).resolve().parent
OUT = SRC.parent
TOKEN = "{{TEN_SAN_PHAM}}"
# tên tệp ra → (bộ máy dựng, nguồn); nguồn .py thì chạy để sinh .dot cùng tên
FIGS = {
    "h1-1-quy-trinh-hien-nay": ("neato", "h1_1.py"),
    "h2-1-use-case": ("neato", "h2_1.py"),
    "h2-2-quy-trinh-de-xuat": ("neato", "h2_2.py"),
    "h2-3-may-trang-thai": ("neato", "h2_3.py"),
    "h2-4-duong-ong-xu-ly": ("neato", "h2_4.py"),
    "h3-1-kien-truc-tong-the": ("neato", "h3_1.py"),
    "h3-2-do-thi-dieu-phoi": ("neato", "h3_2.py"),
    "h3-3-erd": ("neato", "h3_3.py"),
    "h3-4-cong-chinh-sach": ("neato", "h3_4.py"),
    "h3-5-mo-hinh-trien-khai": ("neato", "h3_5.py"),
    "h3-6-tuan-tu-duyet-lenh": ("neato", "h3_6.py"),
}


def build(name: str) -> None:
    engine, src = FIGS[name]
    dot_path = SRC / f"{name}.dot"
    if src.endswith(".py"):
        text = subprocess.run(
            [sys.executable, str(SRC / src)], check=True, capture_output=True, cwd=SRC, encoding="utf-8"
        ).stdout
        dot_path.write_text(text, encoding="utf-8", newline="\n")
    render_src = dot_path
    product = os.environ.get("TEN_SAN_PHAM")
    if product:
        render_src = SRC / f".{name}.render.dot"
        render_src.write_text(
            dot_path.read_text(encoding="utf-8").replace(TOKEN, product), encoding="utf-8", newline="\n"
        )
    png = OUT / f"{name}.png"
    # "dot -Kneato" là cùng một bộ dựng với lệnh neato; có bản Graphviz cho Windows chỉ kèm lệnh dot
    args = ["dot", "-Kneato", "-n2"] if engine == "neato" else [engine]
    res = subprocess.run(
        [*args, "-Tpng", "-Gdpi=200", str(render_src), "-o", str(png)], capture_output=True, encoding="utf-8"
    )
    if render_src != dot_path:
        render_src.unlink()
    if res.returncode != 0:
        raise SystemExit(f"{name}: {res.stderr}")
    if res.stderr.strip():
        print(f"{name}: {res.stderr.strip()}", file=sys.stderr)
    with Image.open(png) as im:
        im.load()
        size = im.size
        im.save(png, dpi=(200, 200), optimize=True)
    print(f"{name}.png {size[0]}x{size[1]} px = {size[0] / 200 * 2.54:.1f} x {size[1] / 200 * 2.54:.1f} cm")


if __name__ == "__main__":
    for n in sys.argv[1:] or list(FIGS):
        if (SRC / FIGS[n][1]).exists():
            build(n)
        else:
            print(f"{n}: chưa có nguồn {FIGS[n][1]}", file=sys.stderr)
