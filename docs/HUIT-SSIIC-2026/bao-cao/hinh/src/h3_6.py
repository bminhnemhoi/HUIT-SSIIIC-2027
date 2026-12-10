"""Hình 3.4 — Sơ đồ tuần tự: người chỉ huy duyệt lệnh điều động (có nhánh bị chặn 403).

Bám mã: api/routes (POST /api/dispatch/{plan_id}/decision); service/center.py decide_plan() kiểm POL-004
(GIAO_NHIEM_VU) TRƯỚC khi tiếp tục đồ thị, nên sai quyền thì đồ thị vẫn đứng ở interrupt(); apply_plan_decision()
kiểm lại POL-004 cho từng lệnh, chuyển PROPOSED → ASSIGNED qua transition() (bất biến I1), mỗi chuyển ghi một mục
nhật ký, cuối cùng ghi PLAN:DA_DUYET và phát sự kiện plan.decided; policy/engine.py ghi POLICY:CHAN khi chặn.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, ORANGE_FILL, ORANGE_LINE, RED, Canvas

PARTS = [
    ("web", "Người chỉ huy<BR/>(trình duyệt)", ORANGE_FILL, ORANGE_LINE),
    ("api", "API<BR/>(FastAPI)", BLUE_FILL, BLUE_LINE),
    ("pol", "Cổng luật<BR/>chính sách", BLUE_FILL, BLUE_LINE),
    ("sm", "Đồ thị điều động,<BR/>máy trạng thái", BLUE_FILL, BLUE_LINE),
    ("led", "Nhật ký<BR/>chuỗi băm", BLUE_FILL, BLUE_LINE),
    ("sse", "Luồng sự kiện<BR/>(SSE)", BLUE_FILL, BLUE_LINE),
]
W = 484
X0, DX = 44, 79
X = {name: X0 + k * DX for k, (name, *_rest) in enumerate(PARTS)}
TOP, BOTTOM = 30, 400
H = BOTTOM + 16
c = Canvas(W, H)
SMALL = {"fontsize": 9.5, "fontcolor": "#222222"}

# khung hai nhánh vẽ trước, đường đời vẽ sau để không bị nền khung che
c.rect(8, 98, W - 8, 168, fill="#FDF1EF", line=RED, width=0.9)
c.rect(8, 176, W - 8, BOTTOM - 14, fill="#F4F8FC", line=BLUE_LINE, width=0.9)
for name, label, fill, line in PARTS:
    c.node(f"h_{name}", X[name], TOP, label, html=True, fillcolor=fill, color=line, fontsize=10, width=0.95)
    c.line([(X[name], TOP + 17), (X[name], BOTTOM)], color=GREY, width=0.8, dashed=True)

k = 0


def msg(y: float, a: str, b: str, text: str, *, dashed: bool = False, color: str = "#222222") -> None:
    """Thông điệp ngang từ đường đời a tới b, nhãn đặt phía trên mũi tên."""
    global k
    k += 1
    c.waypoint(f"m{k}a", X[a], y)
    c.waypoint(f"m{k}b", X[b], y)
    attrs = {"color": color}
    if dashed:
        attrs["style"] = "dashed"
    c.edge(f"m{k}a", f"m{k}b", **attrs)
    c.text(f"t{k}", (X[a] + X[b]) / 2, y - 8, text, html=True, **SMALL)


def note(y: float, at: str, text: str, width: float = 70) -> None:
    global k
    k += 1
    c.node(
        f"n{k}",
        X[at],
        y,
        text,
        html=True,
        fontsize=9,
        fillcolor="white",
        color=GREY,
        width=width / 72,
        style="filled",
    )


msg(62, "web", "api", "POST …/decision")
msg(84, "api", "pol", "kiểm GIAO_NHIEM_VU (POL-004)")
# nhánh: vai khác chỉ huy
c.text("alt1", 62, 107, f'<FONT COLOR="{RED}"><B>[vai khác chỉ huy]</B></FONT>', html=True, fontsize=9.5)
msg(124, "pol", "led", "ghi POLICY:CHAN (luật, lý do)", color=RED)
msg(144, "pol", "api", "CHAN", dashed=True, color=RED)
msg(160, "api", "web", "403 + mã luật, lý do", dashed=True, color=RED)
c.text(
    "alt1b", X["sm"] + 4, 150, "<I>đồ thị vẫn đứng ở interrupt()</I>", html=True, fontsize=9, fontcolor=RED
)
# nhánh: người chỉ huy
c.text("alt2", 50, 185, f'<FONT COLOR="{BLUE_LINE}"><B>[người chỉ huy]</B></FONT>', html=True, fontsize=9.5)
msg(202, "pol", "api", "CHO_PHEP", dashed=True)
msg(222, "api", "sm", "tiếp tục từ interrupt() với quyết định")
note(
    250,
    "sm",
    "mỗi lệnh được duyệt: kiểm lại<BR/>POL-004; PROPOSED → ASSIGNED<BR/>qua transition() (I1)",
    width=128,
)
msg(290, "sm", "led", "một mục cho mỗi chuyển")
msg(312, "sm", "led", "PLAN:DA_DUYET")
msg(334, "sm", "sse", "incident.updated, plan.decided")
msg(356, "sse", "web", "cập nhật màn hình", dashed=True)
msg(374, "api", "web", "200 + phương án DA_DUYET", dashed=True)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
