"""Hình 2.1 — Sơ đồ ca sử dụng UC01–UC14 (dàn ý mục 2.2).

Tác nhân trái: Người dân, Cán bộ trực xã, Người chỉ huy (tổng quát hóa tới Cán bộ trực xã, nên kế thừa UC03–UC07,
UC10). Tác nhân phải: Đội trưởng đội cứu hộ, Người điều khiển diễn tập, Cấp trên (hệ thống ngoài).
«include» "Kiểm tra chính sách" từ UC05, UC08, UC11, UC13: các thao tác này đi qua cổng policy/ (POL-001, POL-005,
POL-004, POL-006, POL-011). UC14 nét đứt xám: bộ nối đã có, mới chạy với máy chủ giả lập.
20 cạnh: 15 liên kết tác nhân, 1 tổng quát hóa, 4 «include».
"""

from __future__ import annotations

import sys

from figlib import BLUE_LINE, GREY, Canvas

NAME = "{{TEN_SAN_PHAM}}"
W = 478
XL, XR = 158, 330  # tâm hai cột ca sử dụng
AX_L, AX_R = 36, 440  # tâm tác nhân
BOX = (76, 14, 410, 0)  # khung hệ thống: trái, trên, phải, dưới (dưới tính sau)
STEP = 37
PAD = 33  # khoảng từ mép trên khung nhóm tới tâm ca sử dụng đầu tiên
UC_W, UC_H = 1.86, 0.47

UC = {
    "UC01": "Gửi tin cầu cứu",
    "UC02": "Tra cứu trạng thái<BR/>bằng mã",
    "UC03": "Theo dõi hàng đợi<BR/>và bản đồ",
    "UC04": "Xem bằng chứng và<BR/>lý do xếp mức",
    "UC05": "Duyệt, sửa, đổi mức,<BR/>gộp, tách, bác bỏ",
    "UC06": "Ghi kết quả gọi lại",
    "UC07": "Yêu cầu đề xuất<BR/>điều động",
    "UC08": "Duyệt, đổi đội,<BR/>thu hồi lệnh",
    "UC09": "Cập nhật trạng thái<BR/>nhiệm vụ",
    "UC10": "Xem và kiểm tra<BR/>nhật ký",
    "UC11": "Lập báo cáo nhanh,<BR/>xuất CAP 1.2",
    "UC12": "Phát lại kịch bản<BR/>diễn tập",
    "UC13": "Đặt lại dữ liệu<BR/>diễn tập",
    "UC14": "Gửi tin qua Zalo,<BR/>Telegram, SMS",
}
# nhóm: (tiêu đề, cột x, y đầu, danh sách UC)
GROUPS = [
    ("Người dân", XL, 50, ["UC01", "UC02", "UC14"]),
    ("Bàn trực", XL, 0, ["UC03", "UC04", "UC05", "UC06", "UC07", "UC10"]),
    ("Chỉ huy", XL, 0, ["UC08", "UC11"]),
    ("Hiện trường", XR, 50, ["UC09"]),
]
pos: dict[str, tuple[float, float]] = {}
frames = []
y = 50.0
for title, x, _y_start, ucs in GROUPS[:3]:
    top = y
    for k, u in enumerate(ucs):
        pos[u] = (x, top + PAD + k * STEP)
    bottom = top + PAD + (len(ucs) - 1) * STEP + 20
    frames.append((title, x, top, bottom))
    y = bottom + 8
LEFT_BOTTOM = y - 8
pos["UC09"] = (XR, 50 + PAD)
frames.append(("Hiện trường", XR, 50, 50 + PAD + 20))
pos["KT"] = (XR, pos["UC05"][1])
# Diễn tập giữa cột phải: UC13 ngay trên "Kiểm tra chính sách" để mũi tên «include» thẳng đứng; góc dưới phải
# để trống cho liên kết UC11 – Cấp trên
dt_top = 50 + PAD + 20 + 12
pos["UC12"] = (XR, dt_top + PAD)
pos["UC13"] = (XR, dt_top + PAD + STEP)
frames.append(("Diễn tập", XR, dt_top, dt_top + PAD + STEP + 20))
H = LEFT_BOTTOM + 40
box_bottom = LEFT_BOTTOM + 10

c = Canvas(W, H)
c.rect(BOX[0], BOX[1], BOX[2], box_bottom, fill="#F4F8FC", line=BLUE_LINE, width=1.1)
c.text("sys", (BOX[0] + BOX[2]) / 2, BOX[1] + 15, f"<B>{NAME}</B>", html=True, fontsize=11)
for i, (title, x, top, bottom) in enumerate(frames):
    c.rect(x - 78, top, x + 78, bottom, fill="#FFFFFF", line="#B5B5B5", width=0.6, dashed=True)
    c.text_left(f"fr_{i}", x - 74, top + 9, title, 80, fontsize=9.5, fontcolor="#666666")

for u, label in UC.items():
    x, yy = pos[u]
    attrs: dict[str, object] = {
        "shape": "ellipse",
        "fixedsize": "true",
        "width": UC_W,
        "height": UC_H,
        "fontsize": 10,
        "style": "filled",
        "fillcolor": "white",
    }
    if u == "UC14":
        attrs.update(style="dashed,filled", color=GREY, fontcolor="#555555")
    c.node(u, x, yy, f"<B>{u}</B> {label}", html=True, **attrs)
c.node(
    "KT",
    *pos["KT"],
    "Kiểm tra<BR/>chính sách",
    html=True,
    shape="ellipse",
    fixedsize="true",
    width=1.3,
    height=0.47,
    fontsize=10,
    style="filled",
    fillcolor="white",
    color=BLUE_LINE,
    penwidth=1.3,
)

# tác nhân
ACTORS = {
    "a_dan": ("L", pos["UC02"][1], "Người dân"),
    "a_truc": ("L", (pos["UC03"][1] + pos["UC10"][1]) / 2, "Cán bộ<BR/>trực xã"),
    "a_chihuy": ("L", (pos["UC08"][1] + pos["UC11"][1]) / 2 + 2, "Người<BR/>chỉ huy"),
    "a_doi": ("R", pos["UC09"][1], "Đội trưởng<BR/>đội cứu hộ"),
    "a_dientap": (
        "R",
        (pos["UC12"][1] + pos["UC13"][1]) / 2,
        'Người điều<BR/>khiển diễn tập<BR/><FONT POINT-SIZE="9">(chỉ huy,<BR/>quản trị)</FONT>',
    ),
    "a_captren": ("R", pos["UC11"][1] + 6, "Cấp trên<BR/>(hệ thống ngoài)"),
}
for name, (side, ay, label) in ACTORS.items():
    ax = AX_L if side == "L" else AX_R
    c.actor(ax, ay)
    lines = 1 + label.count("<BR/>")
    c.text(f"{name}_lab", ax, ay + 29 + 5 * max(0, lines - 2), label, html=True, fontsize=10)
    c.waypoint(name, ax + (11 if side == "L" else -11), ay - 2)

ASSOC = {"fontsize": 9.5, "arrowhead": "none", "penwidth": 0.9}
for actor, ucs in {
    "a_dan": ["UC01", "UC02", "UC14"],
    "a_truc": ["UC03", "UC04", "UC05", "UC06", "UC07", "UC10"],
    "a_chihuy": ["UC08", "UC11"],
}.items():
    for u in ucs:
        extra = {"style": "dashed", "color": GREY} if u == "UC14" else {}
        c.edge(actor, u, headport="w", **ASSOC, **extra)
for u, actor in [("UC09", "a_doi"), ("UC12", "a_dientap"), ("UC13", "a_dientap"), ("UC11", "a_captren")]:
    c.edge(u, actor, tailport="e", **ASSOC)
# tổng quát hóa: Người chỉ huy là một Cán bộ trực xã có thêm quyền
gx = AX_L
c.waypoint("g_from", gx, ACTORS["a_chihuy"][1] - 18)
c.waypoint("g_to", gx, ACTORS["a_truc"][1] + 44)
c.edge("g_from", "g_to", arrowhead="empty", arrowsize=1.0)
# «include»
INC = {"style": "dashed", "arrowhead": "vee", "arrowsize": 0.7, "color": BLUE_LINE}
c.edge("UC05", "KT", tailport="e", headport="w", **INC)
c.edge("UC08", "KT", tailport="e", headport="sw", **INC)
c.edge("UC11", "KT", tailport="e", headport="s", **INC)
c.edge("UC13", "KT", tailport="s", headport="n", **INC)
inc_lab = {"fontsize": 9.5, "fontcolor": BLUE_LINE}
kx, ky = pos["KT"]
c.text("i1", (XL + 67 + kx - 47) / 2, ky - 8, "«include»", **inc_lab)
c.text("i2", kx + 27, (ky + pos["UC13"][1]) / 2, "«include»", **inc_lab)
c.text("i3", 316, (ky + pos["UC11"][1]) / 2 + 12, "«include»", **inc_lab)

# chú giải
ly = box_bottom + 15
c.line([(BOX[0] + 4, ly), (BOX[0] + 30, ly)], color=GREY, width=0.9, dashed=True)
c.text_left("lg", BOX[0] + 36, ly, "bộ nối đã có, mới chạy với máy chủ giả lập", 210, fontsize=9.5)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
