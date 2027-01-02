"""Hình 2.2 — Quy trình nghiệp vụ đề xuất (làn bơi dọc, luồng từ trên xuống).

Bám mã: theta2 = 40 tách P2 với P3, theta1 = 65 đưa ca chưa khớp luật tính mạng sang người (triage/scoring.py); phương án không có lệnh được lưu ở KHONG_CO_LENH
(service/center.py, hợp đồng C7); báo cáo gửi ra ngoài cần chỉ huy duyệt (POL-006); tin gửi người dân dùng mẫu
đã duyệt (POL-002). Hai điểm dừng interrupt(): duyệt ca hệ thống từ chối tự quyết (chỉ ca "chờ người duyệt") và duyệt từng lệnh
(graph/pipelines.py). Ca đã có mức (P1, P2, P3) vào hàng đợi, không dừng chờ ai; cán bộ trực sửa được bất cứ lúc nào.
Tin chưa có vị trí dùng được sang NEED_INFO: vẫn được xếp mức nhưng chưa vào phương án điều động.
Biểu tượng cuốn sổ: bước ghi vào nhật ký (MERGE, TRIAGE, CALLBACK, PRIORITY_OVERRIDE, PLAN:*, STATE:*, OUTBOX,
XUAT_BAO_CAO trong service/center.py).
Đường nối là đoạn thẳng; chỗ gấp khúc đặt bằng điểm trung gian (waypoint) để mọi đoạn nằm ngang hoặc dọc.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, ORANGE_FILL, ORANGE_LINE, Canvas

NAME = "{{TEN_SAN_PHAM}}"
TOP = 34
LANES = [  # (tiêu đề, bề rộng)
    ("Người<BR/>dân", 58),
    (f"Hệ thống<BR/>{NAME}", 198),
    ("Cán bộ<BR/>trực xã", 96),
    ("Người<BR/>chỉ huy", 62),
    ("Đội<BR/>cứu hộ", 58),
    ("Cấp<BR/>trên", 52),
]
W = sum(w for _, w in LANES)
r = [58, 96, 130, 166, 212, 266, 318, 370, 424, 474, 518, 562]
LEGEND = 34
H = r[-1] + 24 + LEGEND
c = Canvas(W, H)

xs = []
x = 0.0
for i, (name, w) in enumerate(LANES):
    fill = "#F4F8FC" if i == 1 else ("#F5F5F5" if i % 2 == 0 else "#FFFFFF")
    c.rect(x, 0, x + w, H - LEGEND, fill=fill, line=GREY, width=0.7)
    c.rect(x, 0, x + w, TOP, fill="#E4E4E4", line=GREY, width=0.7)
    c.text(f"hd{i}", x + w / 2, TOP / 2, f"<B>{name}</B>", html=True, fontsize=10.5)
    xs.append(x + w / 2)
    x += w
XN, _, XC, XH, XD, XT = xs
XM = 58 + 70  # cột chính trong làn hệ thống
XQ = 58 + 158  # cột kết quả xếp mức (P1, chờ người duyệt)
XP = 58 + 54  # cột đề xuất phương án
XR = 58 + 96  # cột phản hồi và báo cáo

SYS = {"fillcolor": BLUE_FILL, "color": BLUE_LINE}
HUM = {"fillcolor": ORANGE_FILL, "color": ORANGE_LINE, "penwidth": 1.3, "fontsize": 10.5}
ACT = {"fillcolor": "white"}
DIA = {
    "shape": "diamond",
    "style": "filled",
    "fillcolor": "white",
    "color": BLUE_LINE,
    "margin": "0.01,0.01",
    "fontsize": 10.5,
    "fixedsize": "true",
}
SMALL = {"fontsize": 9.5, "fontcolor": "#333333"}
NOARROW = {"arrowhead": "none"}

c.node("nd_send", XN, r[0], "Gửi tin,<BR/>nhận mã<BR/>theo dõi", html=True, **ACT)
c.node("recv", XM, r[0], "Nhận tin, tách số điện<BR/>thoại, cấp mã theo dõi", html=True, **SYS)
c.node("norm", XM, r[1], "Chuẩn hóa, trích xuất", **SYS)
c.node("geo", XM, r[2], 'Giải địa danh<BR/><FONT POINT-SIZE="10">tên xã cũ → xã mới</FONT>', html=True, **SYS)
c.node("dedup", XM, r[3], "Gộp trùng theo hộ", **SYS)
c.node("d_life", XM, r[4], "Luật tính<BR/>mạng?", html=True, width=1.0, height=0.58, **DIA)
c.node("p1", XQ, r[4], "<B>P1</B>", html=True, width=0.5, **SYS)
c.node("d_unc", XM, r[5], "Bất định?", width=0.98, height=0.5, **DIA)
c.node("wait", XQ, r[5], "Chờ người<BR/>duyệt", html=True, fontsize=10.5, **SYS)
c.node(
    "score",
    XM,
    r[6],
    'Sàn P2 và điểm U<BR/><FONT POINT-SIZE="10">U ≥ 40: P2; U &lt; 40: P3</FONT>',
    html=True,
    **SYS,
)
c.node("review", XC, r[5], "<B>Duyệt, sửa,</B><BR/><B>gọi lại</B>", html=True, **HUM)
c.node(
    "queue",
    XC,
    r[6],
    'Hàng đợi sự vụ<BR/><FONT POINT-SIZE="8.5">sửa bất cứ lúc nào</FONT>',
    html=True,
    fontsize=10,
    **ACT,
)
c.node(
    "needinfo",
    XC,
    r[2],
    'Gọi lại, ghim<BR/>vị trí <FONT POINT-SIZE="8.5">(NEED_INFO)</FONT>',
    html=True,
    fontsize=10,
    **ACT,
)
c.node("propose", XP, r[7], "Đề xuất phương án<BR/>(VROOM, giờ tới)", html=True, **SYS)
c.node("d_any", XP, r[8], "Có lệnh?", width=0.82, height=0.46, **DIA)
c.node("none", XP, r[9], "Lưu<BR/>KHONG_CO_LENH", html=True, fontsize=9.5, **SYS)
c.node("approve", XH, r[8], "<B>Duyệt từng</B><BR/><B>lệnh</B>", html=True, **HUM)
c.node("card", XD, r[9], "Nhận thẻ<BR/>nhiệm vụ", html=True, **ACT)
c.node("status", XD, r[10], "Báo trạng<BR/>thái", html=True, **ACT)
c.node("reply", XR, r[10], "Cập nhật sự vụ, soạn phản<BR/>hồi theo mẫu đã duyệt", html=True, **SYS)
c.node("nd_reply", XN, r[10], "Nhận phản<BR/>hồi", html=True, **ACT)
c.node("report", XR, r[11], "Báo cáo nhanh, CAP 1.2", **SYS)
c.node("up", XT, r[11], "Nhận báo<BR/>cáo", html=True, **ACT)

# điểm gấp khúc
c.waypoint("w_p1", XC + 44, r[4])
c.waypoint("w_p1b", XC + 44, r[6])
c.waypoint("w_req", XC, r[7])
c.waypoint("w_card", XD, r[8])

c.edge("nd_send", "recv", dir="both")
for a, b in [
    ("recv", "norm"),
    ("norm", "geo"),
    ("geo", "dedup"),
    ("dedup", "d_life"),
    ("d_life", "p1"),
    ("d_life", "d_unc"),
    ("d_unc", "wait"),
    ("d_unc", "score"),
    ("score", "queue"),
    ("wait", "review"),
    ("review", "queue"),
    ("w_p1b", "queue"),
    ("geo", "needinfo"),
    ("w_req", "propose"),
    ("propose", "d_any"),
    ("d_any", "none"),
    ("d_any", "approve"),
    ("w_card", "card"),
    ("card", "status"),
    ("status", "reply"),
    ("reply", "nd_reply"),
    ("reply", "report"),
    ("report", "up"),
]:
    c.edge(a, b)
for a, b in [("p1", "w_p1"), ("w_p1", "w_p1b"), ("queue", "w_req"), ("approve", "w_card")]:
    c.edge(a, b, **NOARROW)

# nhãn nhánh: nút chữ đặt tay cạnh đường nối, không chạm hộp nút
c.text("l_yes1", (XM + 36 + XQ - 18) / 2, r[4] - 8, "có", **SMALL)
c.text("l_no1", XM + 17, (r[4] + r[5]) / 2 + 2, "không", **SMALL)
c.text("l_yes2", (XM + 35 + XQ - 26) / 2, r[5] - 8, "có", **SMALL)
c.text("l_no2", XM + 17, (r[5] + r[6]) / 2 - 1, "không", **SMALL)
c.text("l_none", XP + 18, (r[8] + r[9]) / 2 + 1, "không", **SMALL)
c.text("l_any", XP + 46, r[8] - 8, "có", **SMALL)
c.text("l_req", 58 + 150, r[7] - 8, "yêu cầu đề xuất", **SMALL)
c.text("l_need", XM + 92, r[2] - 9, "thiếu vị trí", **SMALL)
c.text(
    "l_pol",
    (XR + 56 + XT - 26) / 2 + 6,
    r[11] - 9,
    "chỉ huy duyệt xuất (POL-006)",
    style="filled",
    fillcolor="white",
    **SMALL,
)

c.icon_on("dedup", "p1", "wait", "score", "review", "propose", "none", "approve", "status", "reply", "report")

# chú giải
ly = H - LEGEND / 2
c.rect(6, ly - 7, 26, ly + 7, fill=ORANGE_FILL, line=ORANGE_LINE, width=1.2)
c.text_left("lg1", 32, ly, "Điểm dừng chờ người (interrupt())", 150, fontsize=10)
c.rect(186, ly - 7, 206, ly + 7, fill="#FFFFFF", line="#222222", width=0.9)
c.text_left("lg4", 212, ly, "Việc của người", 70, fontsize=10)
c.rect(290, ly - 7, 310, ly + 7, fill=BLUE_FILL, line=BLUE_LINE, width=0.9)
c.text_left("lg2", 316, ly, "Bước tự động", 64, fontsize=10)
c.ledger_icon(388, ly - 6)
c.text_left("lg3", 402, ly, "Ghi vào nhật ký chuỗi băm", 118, fontsize=10)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
