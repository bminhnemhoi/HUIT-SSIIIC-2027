"""Lấy đối tượng OpenStreetMap quanh từng nơi từ bảng đã tách sẵn của trích xuất cả nước (không gọi mạng).

python data/tools/blender_danh_thang/tai_nguon.py <kairos-geo/src/osm> <kairos-geo/src/danh-thang>

Cần nodes.parquet, ways.parquet, rels.parquet tách từ vietnam.osm.pbf. Mỗi nơi một tệp <id>.json theo dạng "out geom" của Overpass,
xếp trong một lượt đọc. Dữ liệu © OpenStreetMap contributors, ODbL 1.0.
"""

import json
import re
import sys
from pathlib import Path

import duckdb

# id: (vĩ độ, kinh độ gần đúng để tìm, bán kính lấy nền nhà (m), bán kính tìm theo tên (m), mẫu tên)
TIM = {
    "lang-bac": (21.0367, 105.8347, 150, 600, "Lăng Chủ tịch|Ho Chi Minh Mausoleum"),
    "van-mieu": (21.0285, 105.8357, 200, 400, "Khuê Văn|Văn Miếu|Đại Thành"),
    "cao-bang": (22.8515, 106.7185, 500, 1200, "Bản Giốc|Trúc Lâm|Phật Tích"),
    "lung-cu": (23.3634, 105.3163, 100, 300, "Lũng Cú|Cột cờ"),
    "dien-bien": (21.3921, 103.0189, 120, 300, "Tượng đài|tượng đài|Chiến thắng"),
    "lai-chau": (22.3912, 103.4727, 220, 400, "Tượng đài|Quảng trường|Hội nghị|Bảo tàng|Nhà thờ"),
    "pa-uon": (21.6947, 103.6161, 60, 600, "Pá Uôn|Pa Uon"),
    "sa-pa": (22.3353, 103.8424, 120, 500, "Nhà thờ|Sa Pa|Church"),
    "thai-nguyen": (21.5972, 105.8386, 150, 300, "Bảo tàng|Nhà thờ|Quảng trường|Chùa"),
    "lang-son": (21.8556, 106.7688, 100, 300, "Ga Đồng Đăng|Ga Lạng Sơn|Nhà thờ|Chùa|Đền|Bảo tàng"),
    "ha-long": (20.9000, 107.0300, 100, 5000, "Đảo|Hòn|Hang|Đỉnh"),
    "chua-dau": (21.0359, 106.0425, 120, 250, "Chùa Dâu|Hòa Phong|Pháp Vân|Diên Ứng"),
    "den-hung": (21.3690, 105.3242, 250, 900, "Đền|Lăng|Hùng|Chùa"),
    "hai-phong": (20.8573, 106.6817, 150, 1000, "Nhà hát|Opera"),
    "chua-keo": (20.3606, 106.2972, 250, 800, "Keo|Gác chuông"),
    "bai-dinh": (20.2761, 105.8640, 200, 700, "Tháp|Bái Đính|Điện"),
    "thanh-nha-ho": (20.0780, 105.6045, 600, 700, "Cổng|Cửa|Thành nhà Hồ|Thành Nhà Hồ"),
    "nghe-an": (18.6700, 105.6900, 100, 4000, "Quảng trường Hồ Chí Minh|Tượng|Làng Sen|Kim Liên|Hoàng Trù"),
    "dong-loc": (18.3982, 105.7402, 120, 500, "Đồng Lộc|Tháp chuông|Tượng đài|Tháp"),
    "hien-luong": (17.0040, 107.0520, 250, 1500, "Hiền Lương|Cột cờ|Bến Hải"),
    "ngo-mon": (16.4683, 107.5790, 200, 600, "Ngọ Môn|Thái Hòa|Noon Gate"),
    "cau-rong": (16.0611, 108.2275, 100, 1200, "Cầu Rồng|Dragon"),
    "chua-cau": (15.8771, 108.3260, 60, 300, "Chùa Cầu|Lai Viễn|Japanese"),
    "my-son": (15.7640, 108.1240, 350, 700, "Mỹ Sơn|My Son|Tháp|Nhóm|Group|^[A-H][0-9]*$"),
    "kon-tum": (14.3451, 108.0132, 120, 250, "Nhà thờ|Chính tòa|gỗ|Cathedral"),
    "thap-doi": (13.7860, 109.2110, 150, 800, "Tháp Đôi|Tháp|Twin"),
    "thap-nhan": (13.0823, 109.3016, 120, 300, "Tháp Nhạn|Nhạn"),
    "po-nagar": (12.2654, 109.1954, 80, 200, "Po Nagar|Ponagar|Tháp|Pô Nagar"),
    "ga-da-lat": (11.9417, 108.4540, 150, 600, "Ga Đà Lạt|Đà Lạt"),
    "dong-nai": (10.9645, 106.8014, 250, 700, "Văn [Mm]iếu|Trấn Biên"),
    "duc-ba": (10.7798, 106.6990, 120, 300, "Đức Bà|Notre"),
    "landmark-81": (10.7949, 106.7220, 150, 400, "Landmark 81"),
    "toa-thanh": (11.3036, 106.1335, 200, 800, "Tòa [Tt]hánh|Toà [Tt]hánh|Đền Thánh|Cao Dai"),
    "dong-thap": (10.3628, 106.3736, 100, 300, "Vĩnh Tràng"),
    "vinh-long": (9.9160, 106.3035, 150, 700, "Chùa|Âng|Ang"),
    "mieu-ba": (10.6830, 105.0800, 250, 1500, "Miếu Bà|Chúa Xứ|Tây An|Thoại"),
    "cau-can-tho": (10.0340, 105.8110, 60, 4500, "Cầu Cần Thơ|Can Tho Bridge"),
    "mui-ca-mau": (8.6072, 104.7204, 400, 700, "Mũi|Mốc|Cột|Biểu tượng|Panorama"),
}


def main():
    src, out = Path(sys.argv[1]).as_posix(), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    box = lambda la, lo, m: (lo - m / 104000, la - m / 110574, lo + m / 104000, la + m / 110574)
    d = duckdb.connect()
    d.execute("set memory_limit='1800MB'; set threads=4; set preserve_insertion_order=false")
    d.execute("create table o(k varchar, x0 double, y0 double, x1 double, y1 double)")
    d.executemany(
        "insert into o values (?,?,?,?,?)", [(k, *box(la, lo, far)) for k, (la, lo, _, far, _) in TIM.items()]
    )
    d.execute(
        f"create table n as select o.k, n.id, lon, lat, tags from '{src}/nodes.parquet' n join o on lon between x0 and x1 and lat between y0 and y1"
    )
    d.execute(
        f"create table u as select id, tags, refs from '{src}/ways.parquet' where cardinality(tags) > 0"
    )
    d.execute(
        "create table w as select distinct n.k, r.id from (select id, unnest(refs) nid from u) r join n on n.id = r.nid"
    )
    d.execute(
        "create table wr as select u.id, unnest(u.refs) nid, generate_subscripts(u.refs, 1) i from u where id in (select id from w)"
    )
    d.execute(
        f"create table g as select wr.id, list([lon, lat] order by i) pts from wr join '{src}/nodes.parquet' n on n.id = wr.nid group by wr.id"
    )
    for k, (la, lo, near, _, name) in TIM.items():
        x0, y0, x1, y1 = box(la, lo, near)
        gan = lambda pts: any(x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in pts)
        els = []
        for i, lon, lat, tags in d.execute(
            "select id, lon, lat, tags from n where k = ? and cardinality(tags) > 0", [k]
        ).fetchall():
            if gan([(lon, lat)]) or re.search(name, tags.get("name", "")):
                els.append({"type": "node", "id": i, "lon": lon, "lat": lat, "tags": tags})
        for i, tags, pts in d.execute(
            "select u.id, u.tags, g.pts from w join u using (id) join g using (id) where w.k = ?", [k]
        ).fetchall():
            if gan(pts) or re.search(name, tags.get("name", "")):
                els.append(
                    {"type": "way", "id": i, "tags": tags, "geometry": [{"lon": a, "lat": b} for a, b in pts]}
                )
        els.sort(key=lambda e: (e["type"], e["id"]))
        path = out / f"{k}.json"
        path.with_suffix(".tmp").write_text(
            json.dumps({"elements": els}, ensure_ascii=False), encoding="utf-8"
        )
        path.with_suffix(".tmp").replace(path)
        print(k, len(els), flush=True)


if __name__ == "__main__":
    main()
