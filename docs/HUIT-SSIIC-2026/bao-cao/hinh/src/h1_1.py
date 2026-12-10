"""Hình 1.1 — Quy trình tiếp nhận và xử lý tin cứu nạn hiện nay (dựng lại từ báo chí [3, 6, 15, 16])."""

from __future__ import annotations

import sys

from figlib import GREY, RED, Canvas

W = 462
HEAD_X = 68  # cột tên làn
NOTE_X = 372  # cột điểm nghẽn
TOP = 20  # hàng tiêu đề cột
LANES = [
    ("Người dân,<BR/>người thân", 58),
    ("Kênh tự phát", 66),
    ("Cán bộ<BR/>trực xã", 60),
    ("Người chỉ huy<BR/>và lực lượng<BR/>tại chỗ", 62),
    ("Cấp trên", 50),
]
FOOT = 26

H = TOP + sum(h for _, h in LANES) + FOOT
c = Canvas(W, H)

# nền làn: xen kẽ xám rất nhạt / trắng, cột tiêu đề làn đậm hơn một chút
y = TOP
centres = []
for i, (name, h) in enumerate(LANES):
    fill = "#F3F3F3" if i % 2 == 0 else "#FFFFFF"
    c.rect(0, y, W, y + h, fill=fill, line=GREY, width=0.7)
    c.rect(0, y, HEAD_X, y + h, fill="#E4E4E4", line=GREY, width=0.7)
    c.text(f"lane{i}", HEAD_X / 2, y + h / 2, f"<B>{name}</B>", html=True, fontsize=10.5)
    centres.append(y + h / 2)
    y += h
c.line([(NOTE_X, TOP), (NOTE_X, y)], color=GREY, width=0.7)
c.text("hdr_note", (NOTE_X + W) / 2, TOP / 2, "<B>Điểm nghẽn</B>", html=True, fontsize=10.5, fontcolor=RED)
c.text("hdr_proc", (HEAD_X + NOTE_X) / 2, TOP / 2, "<B>Các bước xử lý</B>", html=True, fontsize=10.5)
c.text(
    "foot",
    W / 2,
    H - FOOT / 2,
    "<I>Dựng lại từ báo chí [3, 6, 15, 16], không phải quan sát trực tiếp.</I>",
    html=True,
    fontsize=10,
)

y1, y2, y3, y4, y5 = centres
STEP = {"fontsize": 11, "fillcolor": "white"}


def step(name: str, x: float, yc: float, num: int, title: str, sub: str | None = None) -> None:
    lab = f"<B>{num}.</B> {title}"
    if sub:
        lab += f'<BR/><FONT POINT-SIZE="10">{sub}</FONT>'
    c.node(name, x, yc, lab, html=True, **STEP)


step("s1", 132, y1, 1, "Gửi tin cầu cứu", "gọi, nhắn tin, đăng bài")
# kênh tự phát: bốn hộp rời nhau
CH = [
    ("ch1", "Điện thoại<BR/>cán bộ"),
    ("ch2", "Trang mạng<BR/>xã hội"),
    ("ch3", "Nhóm<BR/>Zalo"),
    ("ch4", "Bản đồ<BR/>tình nguyện"),
]
CHX = [104, 166, 228, 290]
for (n, lab), x in zip(CH, CHX, strict=True):
    c.node(
        n,
        x,
        y2,
        lab,
        html=True,
        fontsize=10,
        width=0.76,
        height=0.44,
        fixedsize="true",
        style="filled",
        fillcolor="white",
    )
step("s2", 124, y3, 2, "Ghi chép thủ công", "sổ, bảng tính,<BR/>nhóm chat")
step("s3", 246, y3, 3, "Gọi lại xác minh", "khi gọi được")
step("s4", 246, y4, 4, "Điều lực lượng", "qua điện thoại")
step("s5", 334, y4, 5, "Tổng hợp", "báo cáo")
c.node(
    "r",
    334,
    y5,
    'Nhận báo cáo<BR/><FONT POINT-SIZE="10">bằng văn bản<BR/>hoặc điện thoại</FONT>',
    html=True,
    fontsize=11,
    fillcolor="white",
)

# S1 → bốn kênh qua một thanh ngang; bốn kênh → S2 qua thanh ngang thứ hai
bus1 = y1 + 25
bus2 = y2 + 29
c.waypoint("w_s1", 132, bus1)
c.edge("s1", "w_s1", arrowhead="none")
c.line([(CHX[0], bus1), (CHX[-1], bus1)], color="#222222", width=0.9)
c.line([(CHX[0], bus2), (CHX[-1], bus2)], color="#222222", width=0.9)
for i, x in enumerate(CHX):
    c.waypoint(f"wa{i}", x, bus1)
    c.edge(f"wa{i}", f"ch{i + 1}")
    c.waypoint(f"wb{i}", x, bus2)
    c.edge(f"ch{i + 1}", f"wb{i}", arrowhead="none")
c.waypoint("w_s2", 124, bus2)
c.edge("w_s2", "s2")
c.edge("s2", "s3")
c.edge("s3", "s4")
c.edge("s4", "s5")
c.edge("s5", "r")

# điểm nghẽn: dấu chữ đỏ cạnh bước liên quan, lời giải thích ở cột phải
BADGE = {
    "shape": "circle",
    "fixedsize": "true",
    "width": 0.22,
    "height": 0.22,
    "style": "filled",
    "fillcolor": RED,
    "color": RED,
    "fontcolor": "white",
    "fontsize": 9.5,
}
c.node("ba", 197, y1 - 8, "<B>A</B>", html=True, **BADGE)
c.node("bb", 334, y2 - 13, "<B>B</B>", html=True, **BADGE)
c.node("bc", 188, y3 - 15, "<B>C</B>", html=True, **BADGE)
c.node("bd", 184, y4 - 4, "<B>D</B>", html=True, **BADGE)
NOTE = {
    "shape": "note",
    "color": RED,
    "penwidth": 1.1,
    "fontsize": 10,
    "style": "filled",
    "fillcolor": "white",
    "width": 1.12,
    "margin": "0.04,0.03",
}
nx = (NOTE_X + W) / 2
c.node("na", nx, y1, "A. Thiếu vị trí,\\ldùng tên xã cũ\\l", **NOTE)
c.node("nb", nx, y2, "B. Tin cũ đã an\\ltoàn vẫn được\\lđăng lại\\l", **NOTE)
c.node("nc", nx, y3, "C. Một hộ được\\lnhiều người báo\\lnhiều lần\\l", **NOTE)
c.node("nd", nx, y4, "D. Không biết ai\\lđã nhận; quyết\\lđịnh không\\lđược ghi lại\\l", **NOTE)

dot = c.build(splines="false", comment=__doc__ or "")
# nhãn note dùng \l để căn trái: bỏ lớp thoát kép do q() thêm
dot = dot.replace("\\\\l", "\\l")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
