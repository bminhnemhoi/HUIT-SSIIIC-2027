"""Hình 2.4 — Đường ống xử lý sáu tầng L0–L5 (docs/kien-truc/README.md mục 4, đề án mục 5.2).

L0 trích xuất có kiểu (nlp/, extraction/: bộ quy tắc luôn chạy, LLM tùy chọn phải qua schema Pydantic và kiểm tra
ngữ nghĩa); L1 quy tắc tất định (geo/, fusion/, triage/: sàn P1 R_TINH_MANG_*, điểm U, từ chối tự quyết);
L2 bộ giải (dispatch/: VROOM giải theo tầng, P1 trước rồi P2, sau đó chỉnh theo giờ tới nơi); L3 cổng luật chính sách (policy/); L4 người duyệt
(interrupt() trong graph/pipelines.py); L5 nhật ký chuỗi băm (ledger/). Mọi khối ghi nhật ký (đường chấm xám).
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, ORANGE_FILL, ORANGE_LINE, Canvas

TOP = 40
BANDS = [  # (tiêu đề, bề rộng)
    ("<B>L0</B> Trích xuất<BR/>có kiểu", 142),
    ("<B>L1</B> Quy tắc<BR/>tất định", 98),
    ("<B>L2</B><BR/>Bộ giải", 80),
    ("<B>L3</B> Luật<BR/>chính sách", 66),
    ("<B>L4</B><BR/>Người duyệt", 80),
]
W = sum(w for _, w in BANDS)
BAR_T, BAR_B = 358, 388
H = BAR_B + 6
c = Canvas(W, H)

edges = [0.0]
for i, (title, w) in enumerate(BANDS):
    x0 = edges[-1]
    c.rect(x0, 0, x0 + w, BAR_T - 8, fill="#F5F5F5" if i % 2 == 0 else "#FFFFFF", line=GREY, width=0.7)
    c.rect(x0, 0, x0 + w, TOP, fill="#E4E4E4", line=GREY, width=0.7)
    c.text(f"hd{i}", x0 + w / 2, TOP / 2, title, html=True, fontsize=10.5)
    edges.append(x0 + w)
XA, XB = 42, 106  # hai cột con trong L0
X1 = (edges[1] + edges[2]) / 2
X2 = (edges[2] + edges[3]) / 2
X3 = (edges[3] + edges[4]) / 2
X4 = (edges[4] + edges[5]) / 2 - 4

SYS = {"fillcolor": BLUE_FILL, "color": BLUE_LINE}
OPT = {"fillcolor": "white", "color": GREY, "fontcolor": "#444444", "style": "rounded,dashed,filled"}
HUM = {"fillcolor": ORANGE_FILL, "color": ORANGE_LINE, "penwidth": 1.3, "fontsize": 10.5}
SMALL = {"fontsize": 9.5, "fontcolor": "#333333"}
NOARROW = {"arrowhead": "none"}

c.text("in_lab", XA + 22, TOP + 10, "tin vào", **SMALL)
c.waypoint("w_in", XA, TOP)
c.node("norm", XA, 80, "Chuẩn hóa,<BR/>tách PII", html=True, **SYS)
c.node("llm", XB, 80, "LLM<BR/>tùy chọn", html=True, **OPT)
c.node("rules", XA, 130, "Trích xuất<BR/>bằng quy tắc", html=True, **SYS)
c.node("schema", XB, 130, "Schema +<BR/>kiểm tra<BR/>ngữ nghĩa", html=True, **SYS)
c.node("geo", X1, 180, "Giải địa danh", **SYS)
c.node("dedup", X1, 222, "Gộp trùng", **SYS)
c.node("floor", X1, 266, "Sàn P1, P2<BR/>và điểm U", html=True, **SYS)
c.node("abstain", X1, 322, "Từ chối<BR/>tự quyết", html=True, **SYS)
c.node("vroom", X2, 266, "VROOM<BR/>P1 trước,<BR/>P2 sau; chỉnh<BR/>giờ tới nơi", html=True, **SYS)
GATE_W = 56
c.node(
    "gate",
    X3,
    294,
    "Cổng<BR/>chính<BR/>sách",
    html=True,
    width=GATE_W / 72,
    height=1.25,
    fixedsize="true",
    fillcolor="white",
    color=BLUE_LINE,
    penwidth=1.3,
)
c.node(
    "approve", X4, 266, '<B>Duyệt lệnh</B><BR/><FONT POINT-SIZE="9.5">interrupt()</FONT>', html=True, **HUM
)
c.node(
    "review", X4, 322, '<B>Duyệt sự vụ</B><BR/><FONT POINT-SIZE="9.5">interrupt()</FONT>', html=True, **HUM
)
c.node(
    "note",
    70,
    268,
    "<I>LLM (tùy chọn) chỉ điền</I><BR/><I>trường thông tin; không</I><BR/><I>xếp mức, không phân công</I>",
    html=True,
    shape="note",
    fontsize=10,
    color=GREY,
    fillcolor="white",
    style="filled",
)

# điểm gấp khúc và điểm chạm cạnh cổng chính sách
MERGE_Y = 180
c.waypoint("w_ra", XA, MERGE_Y)
c.waypoint("w_rb", XB, MERGE_Y)
c.waypoint("g_in1", X3 - GATE_W / 2, 266)
c.waypoint("g_in2", X3 - GATE_W / 2, 322)
c.waypoint("g_out1", X3 + GATE_W / 2, 266)
c.waypoint("g_out2", X3 + GATE_W / 2, 322)

c.edge("w_in", "norm")
c.edge("norm", "rules")
c.edge("norm", "llm", style="dashed", color=GREY)
c.edge("llm", "schema", style="dashed", color=GREY)
c.edge("rules", "w_ra", **NOARROW)
c.edge("schema", "w_rb", **NOARROW)
c.edge("w_ra", "w_rb", **NOARROW)
c.edge("w_rb", "geo")
c.edge("geo", "dedup")
c.edge("dedup", "floor")
c.edge("floor", "abstain")
c.edge("floor", "vroom")
c.edge("vroom", "g_in1")
c.edge("abstain", "g_in2")
c.edge("g_out1", "approve")
c.edge("g_out2", "review")
c.text("l_unc", X1 + 22, 294, "bất định", **SMALL)
c.text("l_out", (XA + XB) / 2, MERGE_Y + 10, "đối tượng có kiểu", **SMALL)

# L5: thanh nhật ký dưới cùng; mọi khối ghi vào đó
c.rect(4, BAR_T, W - 4, BAR_B, fill="#E9E9E9", line="#555555", width=0.9)
c.text(
    "bar",
    W / 2,
    (BAR_T + BAR_B) / 2,
    "<B>L5 Nhật ký chuỗi băm</B>: mỗi bước ghi một mục; SHA-256, chỉ ghi thêm, kiểm lại bằng verify()",
    html=True,
    fontsize=10.5,
)
c.log_bus(["norm", "rules"], 6, BAR_T, side="left")
c.log_bus(["llm", "schema"], edges[1] - 5, BAR_T, side="right")
c.log_bus(["geo", "dedup", "floor", "abstain"], edges[1] + 6, BAR_T, side="left", dy=6)
c.line([(X2, 266 + 34), (X2, BAR_T - 4)], color=GREY, width=0.8, dashed=True)
c.arrow_head(X2, BAR_T, color=GREY)
c.log_bus(["approve", "review"], W - 4.5, BAR_T, side="right")
c.line([(X3, 294 + 45), (X3, BAR_T - 4)], color=GREY, width=0.8, dashed=True)
c.arrow_head(X3, BAR_T, color=GREY)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
