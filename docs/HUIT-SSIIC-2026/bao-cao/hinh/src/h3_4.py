"""Hình 3.5 — Cổng chính sách (backend/src/cuunan/policy/engine.py, policy/rules/, api/main.py).

Mọi ProposedAction (tác nhân, vai trò, loại hành động, sự vụ, dữ liệu) qua PolicyEngine.check: 15 luật đang dùng
(POL-001…013, 019, 024), phiên bản policy-2027.01.02.1. Nhiều luật cùng áp dụng thì lấy phán quyết nặng nhất: CHAN > HOI_NGUOI >
CHO_PHEP; không luật nào áp dụng thì CHO_PHEP. enforce() ném PolicyViolationError khi không phải CHO_PHEP, API trả
403 kèm verdict và mã luật. Phán quyết khác CHO_PHEP được cổng ghi vào nhật ký ("POLICY:<phán quyết>"); hành động
được phép thì bước thực hiện ghi nhật ký. Hình dùng ba màu xanh lá, cam, đỏ cho ba phán quyết.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, ORANGE_FILL, ORANGE_LINE, RED, Canvas

GREEN = "#2E7D32"
W, H = 456, 384
MY = 142  # trục giữa của luồng chính
c = Canvas(W, H)

c.node(
    "act",
    38,
    MY,
    '<B>Hành động<BR/>đề xuất</B><BR/><FONT POINT-SIZE="9.5">tác nhân,<BR/>vai trò, loại,<BR/>'
    "đối tượng,<BR/>dữ liệu</FONT>",
    html=True,
    fillcolor="white",
    fontsize=10.5,
)
RULES = [
    ("POL-001", "hạ mức P1"),
    ("POL-002", "mẫu tin cho dân"),
    ("POL-003", "PII và LLM đám mây"),
    ("POL-004", "giao nhiệm vụ"),
    ("POL-005", "không tự bác bỏ"),
    ("POL-006", "báo cáo ra ngoài"),
    ("POL-007", "PII và dịch vụ bản đồ"),
    ("POL-008", "xác minh cần gọi lại"),
    ("POL-009", "không hứa giờ đến"),
    ("POL-010", "chỉ điều sự vụ đã kiểm"),
    ("POL-011", "làm mới dữ liệu demo"),
    ("POL-012", "đợt điểm danh"),
    ("POL-013", "đổi chế độ vận hành"),
    ("POL-019", "gửi sang bàn 113"),
    ("POL-024", "bật lại tự động hóa"),
]
rows = "".join(f'<TR><TD ALIGN="LEFT"><B>{rid}</B> {txt}</TD></TR>' for rid, txt in RULES)
c.node(
    "eng",
    152,
    MY,
    '<TABLE BORDER="0" CELLSPACING="0" CELLPADDING="1">'
    "<TR><TD><B>Bộ máy luật</B></TD></TR>"
    '<TR><TD><FONT FACE="Courier New" POINT-SIZE="9.5">policy-2027.01.02.1</FONT></TD></TR>'
    '<TR><TD HEIGHT="4"></TD></TR>'
    f"{rows}</TABLE>",
    html=True,
    fillcolor=BLUE_FILL,
    color=BLUE_LINE,
    penwidth=1.2,
    fontsize=9.5,
)
c.node(
    "dia",
    262,
    MY,
    "phán<BR/>quyết",
    html=True,
    shape="diamond",
    fixedsize="true",
    width=0.72,
    height=0.72,
    fontsize=9.5,
    style="filled",
    fillcolor="white",
)
c.edge("act", "eng")
c.edge("eng", "dia")

OX = 390  # tâm cột kết quả
Y_OK, Y_ASK, Y_NO = MY - 58, MY, MY + 58
c.node("ok", OX, Y_OK, "Thực hiện", fillcolor="white", color=GREEN, penwidth=1.4, fontsize=10.5, width=1.3)
c.node(
    "ask",
    OX,
    Y_ASK,
    "Chờ người có<BR/>thẩm quyền",
    html=True,
    fillcolor=ORANGE_FILL,
    color=ORANGE_LINE,
    penwidth=1.4,
    fontsize=10.5,
    width=1.3,
)
c.node(
    "no",
    OX,
    Y_NO,
    "Từ chối, trả 403<BR/>kèm mã luật",
    html=True,
    fillcolor="white",
    color=RED,
    penwidth=1.4,
    fontsize=10.5,
    width=1.3,
)
# nhánh: lên, ngang, xuống rồi rẽ phải
c.waypoint("d_top", 262, MY - 26)
c.waypoint("d_bot", 262, MY + 26)
c.waypoint("k_top", 262, Y_OK)
c.waypoint("k_bot", 262, Y_NO)
c.edge("d_top", "k_top", arrowhead="none", color=GREEN, penwidth=1.3)
c.edge("k_top", "ok", color=GREEN, penwidth=1.3)
c.edge("dia", "ask", color=ORANGE_LINE, penwidth=1.3)
c.edge("d_bot", "k_bot", arrowhead="none", color=RED, penwidth=1.3)
c.edge("k_bot", "no", color=RED, penwidth=1.3)
c.text("l_ok", 296, Y_OK - 8, f'<FONT COLOR="{GREEN}"><B>CHO_PHEP</B></FONT>', html=True, fontsize=9.5)
c.text(
    "l_ask", 311, Y_ASK - 8, f'<FONT COLOR="{ORANGE_LINE}"><B>HOI_NGUOI</B></FONT>', html=True, fontsize=9.5
)
c.text("l_no", 292, Y_NO - 8, f'<FONT COLOR="{RED}"><B>CHAN</B></FONT>', html=True, fontsize=9.5)

# ghi chú thứ tự ưu tiên
c.node(
    "prec",
    336,
    262,
    "<I>Nhiều luật cùng áp dụng: lấy phán quyết</I><BR/>"
    "<I>nặng nhất. <B>CHAN</B> thắng <B>HOI_NGUOI</B>,</I><BR/>"
    "<I><B>HOI_NGUOI</B> thắng <B>CHO_PHEP</B>.</I>",
    html=True,
    shape="note",
    style="filled",
    fillcolor="white",
    color="#7F7F7F",
    fontsize=9.5,
)

# nhật ký chuỗi băm: ba ô nối nhau
LT, LB = 304, 360
c.rect(4, LT, 452, LB, fill="#F2F2F2", line="#555555", width=0.9)
c.text(
    "l_title",
    64,
    (LT + LB) / 2,
    "<B>Nhật ký chuỗi băm</B><BR/>(ledger/, chỉ ghi thêm,<BR/>SHA-256)",
    html=True,
    fontsize=10,
)


def cell(key: str, x: float, seq: int) -> None:
    c.node(
        key,
        x,
        (LT + LB) / 2,
        '<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1.5" BGCOLOR="white">'
        f'<TR><TD COLSPAN="2" BGCOLOR="#E0E0E0"><B>mục {seq}</B></TD></TR>'
        f'<TR><TD ALIGN="LEFT" PORT="p">prev_hash</TD><TD ALIGN="LEFT">= h{seq - 1}</TD></TR>'
        f'<TR><TD ALIGN="LEFT" PORT="h">hash</TD><TD ALIGN="LEFT">= h{seq}</TD></TR></TABLE>',
        html=True,
        shape="plain",
        style="",
        fontsize=9.5,
    )


for k, (key, x) in enumerate([("c1", 182), ("c2", 280), ("c3", 378)]):
    cell(key, x, 40 + k)
# hash của mục trước chính là prev_hash của mục sau
c.edge("c1:h:e", "c2:p:w", arrowsize=0.55)
c.edge("c2:h:e", "c3:p:w", arrowsize=0.55)

# ba nhánh cùng đổ vào nhật ký: đường gom bên phải
BUS = 450
for _key, y in [("ok", Y_OK), ("ask", Y_ASK), ("no", Y_NO)]:
    c.line([(OX + 47, y), (BUS, y)], color="#555555", width=0.9)
c.line([(BUS, Y_OK), (BUS, LT - 5)], color="#555555", width=0.9)
c.arrow_head(BUS, LT, color="#555555")

c.text_left(
    "foot",
    4,
    H - 10,
    "CHO_PHEP: bước thực hiện ghi hành động. HOI_NGUOI, CHAN: cổng ghi mục POLICY kèm mã luật.",
    450,
    fontsize=9.5,
)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
