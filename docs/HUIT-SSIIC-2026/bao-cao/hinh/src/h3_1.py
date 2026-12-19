"""Hình 3.1 — Kiến trúc tổng thể (docs/kien-truc/README.md mục 1–2; backend/src/cuunan; web/src).

Đối chiếu mã: cổng người dân là trang web/src/app/(public)/gui-yeu-cau, bàn trực là nhóm (console) dùng MapLibre với
nền /tiles/vn-dak-lak.pmtiles; API FastAPI + SSE ở api/; máy trạng thái domain/state_machine.py, ba đồ thị ở graph/,
điều phối ở service/center.py; các bước nlp, extraction, geo, fusion, triage, dispatch; cổng policy/ (7 luật);
nhật ký ledger/ ghi tệp JSONL; kho trong bộ nhớ store/memory.py; kho PII riêng (PiiVault ở nlp/normalize.py);
Postgres + PostGIS + pgvector theo infra/db/schema.sql cho thí điểm; LLM qua Ollama cục bộ hoặc đám mây (POL-003
chặn nội dung còn SĐT, email); reports/ sinh báo cáo nhanh và CAP 1.2, gửi ra ngoài cần chỉ huy duyệt (POL-006).
Nét đứt xám: chưa cài đặt ở GĐ0 hoặc tùy chọn. Nét chấm: đọc tệp cục bộ.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, Canvas

W, H = 456, 422
c = Canvas(W, H)

SYS = {"fillcolor": BLUE_FILL, "color": BLUE_LINE}
OPT = {"style": "rounded,dashed,filled", "fillcolor": "white", "color": GREY, "fontcolor": "#555555"}
FOLDER = {"shape": "folder", "style": "filled", "fillcolor": "white", "fontsize": 10}
CYL = {"shape": "cylinder", "style": "filled", "fillcolor": "white", "fontsize": 10}
NOTE = {"shape": "note", "style": "filled", "fillcolor": "white"}
LAB = {"fontsize": 9.5, "fontcolor": "#333333"}
SMALL = '<FONT POINT-SIZE="9.5">{}</FONT>'


def cluster(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    title: str,
    key: str,
    fill: str = "#F4F4F4",
    line: str = "#B5B5B5",
    bottom: bool = False,
) -> None:
    """Khung nhóm; tiêu đề ở góc trên trái, hoặc góc dưới trái (bottom=True) khi mũi tên đi vào từ trên."""
    c.rect(x0, y0, x1, y1, fill=fill, line=line, width=0.8)
    w = x1 - x0 - 12
    c.text(
        f"t_{key}",
        x0 + 6 + w / 2,
        y1 - 10 if bottom else y0 + 10,
        f'<TABLE BORDER="0" CELLPADDING="0" CELLSPACING="0"><TR><TD WIDTH="{w:.0f}" HEIGHT="15" FIXEDSIZE="TRUE" '
        f'ALIGN="LEFT">{title}</TD></TR></TABLE>',
        html=True,
        fontsize=10.5,
    )


# hàng 1: kênh vào và trình duyệt
cluster(0, 0, 166, 64, "<B>Kênh vào</B>", "in")
c.node("replay", 44, 40, "Trình phát lại<BR/>kịch bản " + SMALL.format("(replay/)"), html=True)
c.node("chan", 125, 40, "Zalo, SMS,<BR/>tổng đài (GĐ1)", html=True, **OPT)
cluster(174, 0, 456, 64, "<B>Trình duyệt</B>", "ui")
c.node("portal", 217, 40, "Cổng người dân<BR/>" + SMALL.format("/gui-yeu-cau"), html=True)
c.node("desk", 314, 40, "Bàn trực xã<BR/>" + SMALL.format("Next.js + MapLibre"), html=True)
c.node("tiles", 410, 40, "Nền bản đồ<BR/>PMTiles cục bộ", html=True, **FOLDER)

# hàng 2: backend
cluster(0, 84, 456, 250, "<B>Backend cuunan</B> (Python 3.12)", "be", fill="#EEF4FB", line=BLUE_LINE)
c.node("admin", 64, 128, "Bảng đơn vị<BR/>hành chính", html=True, **FOLDER)
c.node("api", 228, 122, "API FastAPI + SSE<BR/>" + SMALL.format("(api/)"), html=True, **SYS)
c.node(
    "steps",
    64,
    182,
    "Các bước xử lý<BR/>" + SMALL.format("nlp, extraction, geo,<BR/>fusion, triage, dispatch"),
    html=True,
    **SYS,
)
c.node(
    "sm",
    228,
    182,
    "Máy trạng thái +<BR/>đồ thị LangGraph<BR/>" + SMALL.format("(service/, domain/, graph/)"),
    html=True,
    **SYS,
)
c.node("policy", 410, 182, "Cổng chính sách<BR/>" + SMALL.format("(policy/, 7 luật)"), html=True, **SYS)
c.node("ledger", 322, 232, "Nhật ký chuỗi băm " + SMALL.format("(ledger/)"), html=True, **SYS)

# hàng 3: mô hình, lưu trữ, tệp ra; tiêu đề đặt dưới vì mũi tên đi vào từ trên
R3, R3B = 288, 402
cluster(0, R3, 128, R3B, "<B>Mô hình</B>", "model", bottom=True)
c.node("ollama", 64, R3 + 26, "Ollama cục bộ<BR/>(tùy chọn)", html=True, **OPT)
c.node(
    "cloud", 64, R3 + 70, "LLM đám mây: chỉ khi<BR/>ONLINE, sau khi che PII", html=True, fontsize=10, **OPT
)
cluster(136, R3, 372, R3B, "<B>Lưu trữ</B>", "store", bottom=True)
c.node("pii", 176, R3 + 30, "Kho PII<BR/>riêng", html=True, **CYL)
c.node("mem", 250, R3 + 30, "Kho trong<BR/>bộ nhớ (GĐ0)", html=True, **CYL)
c.node("jsonl", 330, R3 + 30, "Tệp nhật ký<BR/>JSONL", html=True, **CYL)
c.node(
    "pg",
    290,
    R3 + 84,
    "Postgres + PostGIS<BR/>+ pgvector (thí điểm)",
    html=True,
    shape="cylinder",
    fontsize=9.5,
    style="dashed,filled",
    fillcolor="white",
    color=GREY,
    fontcolor="#555555",
)
cluster(380, R3, 456, R3B, "<B>Tệp ra</B>", "out", bottom=True)
c.node("sitrep", 418, R3 + 26, "Báo cáo nhanh", **NOTE, fontsize=10)
c.node("cap", 418, R3 + 66, "CAP 1.2 XML", **NOTE, fontsize=10)

DASH = {"style": "dashed", "color": GREY}
DOT = {"style": "dotted", "arrowhead": "none", "color": "#555555"}
c.edge("replay", "api")
c.edge("chan", "api", **DASH)
c.edge("portal", "api")
c.edge("desk", "api", dir="both")
c.text("l_http", 236, 74, "HTTP", **LAB)
c.text("l_sse", 318, 74, "HTTP, SSE", **LAB)
c.edge("tiles", "desk", **DOT)
c.edge("admin", "steps", **DOT)
c.edge("api", "sm")
c.edge("sm", "steps")
c.edge("sm", "policy")
c.edge("sm", "ledger")
c.edge("policy", "ledger")
c.text("l_led", 322, 208, "ghi từng bước", **LAB)
c.edge("sm", "mem")
c.edge("steps", "pii", tailport="se", headport="n")
c.edge("ledger", "jsonl")
c.edge("mem", "pg", **DASH)
c.text("l_gd1", 234, R3 + 60, "GĐ1", fontsize=9.5, fontcolor="#555555")
c.waypoint("w_model", 64, R3)
c.edge("steps", "w_model", **DASH)
c.text(
    "l_model", 31, 269, "tùy chọn;<BR/>đám mây qua<BR/>POL-003", html=True, fontsize=9.5, fontcolor="#333333"
)
c.waypoint("w_out", 410, R3)
c.edge("policy", "w_out", tailport="s")
c.text(
    "l_out",
    370,
    269,
    "gửi ra ngoài:<BR/>chỉ huy duyệt<BR/>(POL-006)",
    html=True,
    fontsize=9.5,
    fontcolor="#333333",
)

# chú giải
LY = H - 8
c.line([(4, LY), (28, LY)], color=GREY, width=0.9, dashed=True)
c.text_left("lg1", 32, LY, "chưa cài đặt ở GĐ0 hoặc tùy chọn", 150, fontsize=9.5)
c.waypoint("lg_a", 196, LY)
c.waypoint("lg_b", 220, LY)
c.edge("lg_a", "lg_b", **DOT)
c.text_left("lg2", 224, LY, "đọc tệp dữ liệu cục bộ", 150, fontsize=9.5)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
