"""Hình 3.6 — Mô hình triển khai thí điểm (docs/DE-AN-SAN-PHAM.md mục 4.4; backend/src/cuunan/config.py).

Ba tầng: kết nối ngoài (112/113, Ban Chỉ huy PTDS tỉnh, kênh Zalo và SMS; nét đứt vì chưa nối ở GĐ0), máy chủ
trong nước phục vụ theo tỉnh (cụm ứng dụng tách dữ liệu theo tỉnh, Postgres + PostGIS, dịch vụ đồng bộ), nút biên
cấp xã (máy mini hoặc laptop, UPS, router 4G, vệ tinh tùy chọn; chạy bàn trực, mô hình cục bộ, bản đồ PMTiles).
Ba chế độ vận hành theo OperatingMode trong config.py và bảng chế độ của đề án. Bản demo 12/12 chạy trên một máy.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, Canvas

W, H = 456, 340
TX = 326  # mép phải vùng ba tầng
c = Canvas(W, H)

DASHN = {"style": "rounded,dashed,filled", "fillcolor": "white", "color": GREY, "fontcolor": "#444444"}
SYS = {"fillcolor": BLUE_FILL, "color": BLUE_LINE}
LAB = {"fontsize": 9.5, "fontcolor": "#333333"}


def frame(
    key: str,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    title: str,
    fill: str,
    line: str,
    dashed: bool = False,
) -> None:
    c.rect(x0, y0, x1, y1, fill=fill, line=line, width=0.9, dashed=dashed)
    w = x1 - x0 - 12
    c.text(
        f"t_{key}",
        x0 + 6 + w / 2,
        y0 + 10,
        f'<TABLE BORDER="0" CELLPADDING="0" CELLSPACING="0"><TR><TD WIDTH="{w:.0f}" HEIGHT="15" FIXEDSIZE="TRUE" '
        f'ALIGN="LEFT">{title}</TD></TR></TABLE>',
        html=True,
        fontsize=10.5,
    )


# tầng 1: kết nối ngoài
frame("ext", 0, 0, TX, 62, "<B>Kết nối ngoài</B> (thiết kế; chưa nối ở GĐ0)", "#FAFAFA", GREY, dashed=True)
c.node("e112", 52, 40, "Tổng đài<BR/>112, 113", html=True, **DASHN)
c.node("ebch", 160, 40, "Ban Chỉ huy<BR/>PTDS tỉnh", html=True, **DASHN)
c.node("ech", 266, 40, "Kênh Zalo OA,<BR/>cổng SMS", html=True, **DASHN)

# tầng 2: máy chủ trong nước
SY0, SY1 = 92, 172
frame("srv", 0, SY0, TX, SY1, "<B>Máy chủ trong nước</B>, phục vụ theo tỉnh", "#EEF4FB", BLUE_LINE)
SYC = SY0 + 46
c.node("app", 62, SYC, "Cụm ứng dụng<BR/>tách dữ liệu<BR/>theo tỉnh", html=True, **SYS)
c.node(
    "db",
    166,
    SYC,
    "Postgres + PostGIS<BR/>chính và bản sao",
    html=True,
    shape="cylinder",
    style="filled",
    fillcolor="white",
    fontsize=10,
)
c.node("sync", 268, SYC, "Dịch vụ đồng bộ<BR/>nút biên", html=True, **SYS)
c.edge("app", "db", arrowhead="none")
c.edge("db", "sync", arrowhead="none")

# liên thông ra ngoài
c.waypoint("x_top", 160, 62)
c.waypoint("x_bot", 160, SY0)
c.edge("x_bot", "x_top", dir="both", style="dashed", color=GREY)
c.text("l_x", 212, (62 + SY0) / 2, "liên thông: API, CAP 1.2", **LAB)

# tầng 3: hai nút biên cấp xã
NY0, NY1 = 212, 318
for key, x0, name in [("a", 0, "A"), ("b", 168, "B")]:
    x1 = x0 + 158
    frame(f"n{key}", x0, NY0, x1, NY1, f"<B>Nút biên cấp xã {name}</B> (ví dụ)", "#F4F4F4", "#555555")
    xc = (x0 + x1) / 2
    c.node(
        f"hw{key}",
        xc,
        NY0 + 38,
        "Máy mini hoặc laptop,<BR/>UPS, router 4G,<BR/>vệ tinh (tùy chọn)",
        html=True,
        fontsize=10,
    )
    c.node(
        f"sw{key}",
        xc,
        NY0 + 84,
        "Bàn trực, mô hình cục bộ,<BR/>bản đồ PMTiles, dữ liệu xã",
        html=True,
        fontsize=10,
        **SYS,
    )
    c.edge(f"hw{key}", f"sw{key}", arrowhead="none")

# đồng bộ: từ dịch vụ đồng bộ xuống đường gom, rẽ tới từng nút biên
BUSY = 192
c.waypoint("s_down", 268, BUSY)
c.edge("s_down", "sync")
c.line([(79, BUSY), (268, BUSY)], color="#222222", width=0.9)
for key, xc in [("a", 79), ("b", 247)]:
    c.waypoint(f"n_{key}_top", xc, NY0)
    c.waypoint(f"n_{key}_bus", xc, BUSY)
    c.edge(f"n_{key}_bus", f"n_{key}_top", dir="both")
c.text("l_sync", 150, BUSY - 8, "đồng bộ khi có mạng (cáp, 4G, vệ tinh)", **LAB)

# ba chế độ vận hành bên phải
MX0, MX1 = 338, 456
c.text("mt", (MX0 + MX1) / 2, 10, "<B>Ba chế độ vận hành</B>", html=True, fontsize=10.5)
MODES = [
    (
        "ONLINE",
        ["Mạng ổn định: chạy trên", "máy chủ, nút biên đồng", "bộ nền; LLM đám mây", "sau khi che PII."],
    ),
    ("DEGRADED", ["Mạng yếu: bàn trực chạy", "trên nút biên, chỉ gửi", "sự kiện nhỏ lên máy chủ."]),
    (
        "OFFLINE",
        ["Mất đường lên: chỉ nút", "biên, mô hình cục bộ,", "bộ đệm và quy tắc; nhãn", "chế độ luôn hiện."],
    ),
]
for k, (mode, lines) in enumerate(MODES):
    y = 70 + k * 92
    body = "<BR/>".join(lines)
    c.node(
        f"m{k}",
        (MX0 + MX1) / 2,
        y,
        '<TABLE BORDER="0" CELLPADDING="1" CELLSPACING="0">'
        f'<TR><TD ALIGN="LEFT"><B>{mode}</B></TD></TR>'
        f'<TR><TD ALIGN="LEFT" BALIGN="LEFT"><FONT POINT-SIZE="9.5">{body}</FONT></TD></TR></TABLE>',
        html=True,
        shape="box",
        style="filled",
        fillcolor="white",
        color="#555555",
        width=(MX1 - MX0 - 2) / 72,
        height=1.05,
        fixedsize="true",
        fontsize=10.5,
    )

c.text_left(
    "foot",
    4,
    H - 10,
    "Thiết kế cho giai đoạn thí điểm; bản demo 12/12 chạy trên một máy ở chế độ OFFLINE.",
    450,
    fontsize=9.5,
)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
