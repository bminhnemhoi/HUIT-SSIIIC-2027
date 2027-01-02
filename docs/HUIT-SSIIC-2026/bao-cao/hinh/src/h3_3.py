"""Hình 3.3 — Lược đồ dữ liệu cho thí điểm (infra/db/schema.sql, PostgreSQL 17 + PostGIS + pgvector).

17 bảng lõi trong 31 bảng của lược đồ; mỗi bảng chỉ ghi khóa chính (gạch chân), khóa ngoại (nghiêng) và vài cột chính. Đường nối dùng ký hiệu chân quạ
(17 khóa ngoại). Bảng pii.contact nằm ở schema riêng `pii` (khung đỏ).
audit_log không có khóa ngoại (nhật ký phải sống lâu hơn dữ liệu nghiệp vụ); trigger chặn UPDATE, DELETE, TRUNCATE
và kiểm nối chuỗi khi chèn. hazard_snapshot cũng không có khóa ngoại. Máy trực dùng SQLite; lược đồ này cho thí điểm.
"""

from __future__ import annotations

import sys

from figlib import BLUE_FILL, BLUE_LINE, GREY, RED, Canvas

W, H = 456, 451
TW = 78  # bề rộng mỗi bảng
GAP = (W - 5 * TW) / 4
XC = [TW / 2 + k * (TW + GAP) for k in range(5)]
YR = [48, 150, 258, 358]
c = Canvas(W, H)

# tên bảng → (cột, hàng, danh sách cột); "*" = khóa chính, "~" = khóa ngoại
TABLES: dict[str, tuple[int, int, list[str]]] = {
    "admin_alias": (0, 0, ["*alias_id", "~commune_code", "alias_folded", "old_ward"]),
    "admin_unit": (0, 1, ["*commune_code", "name_new", "province_new", "boundary"]),
    "app_user": (0, 2, ["*user_id", "~commune_code", "role"]),
    "hazard_snapshot": (1, 0, ["*snapshot_id", "kind", "synthetic", "geom"]),
    "team": (1, 2, ["*team_id", "mode", "capacity", "position"]),
    "dispatch_plan": (1, 3, ["*plan_id", "~approver_id", "status", "solver"]),
    "evidence": (2, 0, ["*evidence_id", "~incident_id", "type", "weight"]),
    "incident": (
        2,
        1,
        ["*incident_id", "~commune_code", "~assigned_team_id", "state", "current_priority", "point"],
    ),
    "assignment": (
        2,
        2,
        ["*assignment_id", "~plan_id", "~incident_id", "~team_id", "approved", "eta_minutes"],
    ),
    "status_update": (2, 3, ["*update_id", "~assignment_id", "kind"]),
    "triage_decision": (3, 0, ["*decision_id", "~incident_id", "category", "rule_hits", "decided_by"]),
    "report": (
        3,
        1,
        ["*report_id", "~reporter_id", "~incident_id", "text_redacted", "extraction_source", "embedding"],
    ),
    "notification": (
        3,
        2,
        ["*notification_id", "~incident_id", "~contact_ref", "template_id", "policy_verdict"],
    ),
    "audit_log": (3, 3, ["*seq", "incident_id", "action", "prev_hash", "hash"]),
    "media": (4, 0, ["*media_id", "~report_id", "sha256", "exif_stripped"]),
    "reporter": (4, 1, ["*reporter_id", "~contact_ref", "trust_history"]),
    "pii_contact": (4, 2, ["*contact_ref", "phone_hash", "phone_enc", "purge_after"]),
}
FKS = [
    ("admin_alias", "admin_unit"),
    ("app_user", "admin_unit"),
    ("incident", "admin_unit"),
    ("incident", "team"),
    ("reporter", "pii_contact"),
    ("report", "reporter"),
    ("report", "incident"),
    ("media", "report"),
    ("evidence", "incident"),
    ("triage_decision", "incident"),
    ("dispatch_plan", "app_user"),
    ("assignment", "dispatch_plan"),
    ("assignment", "incident"),
    ("assignment", "team"),
    ("status_update", "assignment"),
    ("notification", "incident"),
    ("notification", "pii_contact"),
]
assert len(FKS) == 17 and len(TABLES) == 17


def table_label(name: str, cols: list[str], head_fill: str, line: str) -> str:
    title = "pii.contact" if name == "pii_contact" else name
    rows = [f'<TR><TD BGCOLOR="{head_fill}" WIDTH="{TW - 2}"><B>{title}</B></TD></TR>']
    for col in cols:
        if col.startswith("*"):
            txt = f"<U>{col[1:]}</U>"
        elif col.startswith("~"):
            txt = f"<I>{col[1:]}</I>"
        else:
            txt = col
        rows.append(f'<TR><TD ALIGN="LEFT" WIDTH="{TW - 2}"><FONT POINT-SIZE="9.5">{txt}</FONT></TD></TR>')
    return (
        f'<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="1.2" COLOR="{line}" BGCOLOR="white" '
        f'WIDTH="{TW}" FIXEDSIZE="FALSE">' + "".join(rows) + "</TABLE>"
    )


# khung đỏ cho schema pii (vẽ trước để nằm dưới bảng)
px, py = XC[4], YR[2]
c.rect(px - TW / 2 - 6, py - 34, px + TW / 2 + 6, py + 54, fill="#FDF1EF", line=RED, width=1.1)
c.text("pii_lab", px, py + 47, f'<FONT COLOR="{RED}"><B>schema pii</B></FONT>', html=True, fontsize=9.5)

for name, (col, row, cols) in TABLES.items():
    if name == "pii_contact":
        fill, line = "#F9D9D4", RED
    elif name in ("audit_log", "hazard_snapshot"):
        fill, line = "#E8E8E8", "#555555"
    else:
        fill, line = BLUE_FILL, BLUE_LINE
    y = YR[row] + (6 if name == "pii_contact" else 0)
    c.node(name, XC[col], y, table_label(name, cols, fill, line), html=True, shape="plain", style="")

# Lực lượng (cardinality) theo kiểu chân quạ, đọc từ schema.sql: phía bảng có khóa ngoại là "nhiều" (0..n), riêng
# reporter.contact_ref là UNIQUE nên 0..1; phía bảng được tham chiếu là đúng một khi cột NOT NULL, 0..1 khi cột cho NULL.
NULLABLE = {
    ("app_user", "admin_unit"),
    ("incident", "admin_unit"),
    ("incident", "team"),
    ("reporter", "pii_contact"),
    ("report", "reporter"),
    ("report", "incident"),
    ("dispatch_plan", "app_user"),
    ("notification", "pii_contact"),
}
for a, b in FKS:
    head = "teeodot" if (a, b) in NULLABLE else "teetee"
    tail = "teeodot" if (a, b) == ("reporter", "pii_contact") else "crowodot"
    c.edge(a, b, dir="both", arrowhead=head, arrowtail=tail, arrowsize=0.75, color="#333333")

# ghi chú cho audit_log (không khóa ngoại)
c.node(
    "audit_note",
    XC[4],
    YR[3] - 2,
    "<I>không khóa ngoại;<BR/>trigger cấm UPDATE,<BR/>DELETE, TRUNCATE;<BR/>kiểm nối chuỗi băm<BR/>khi chèn</I>",
    html=True,
    shape="note",
    style="filled",
    fillcolor="white",
    color=GREY,
    fontsize=9.5,
)
c.edge("audit_note", "audit_log", style="dotted", arrowhead="none", color=GREY)

# chú giải và dòng chú thích
LY = H - 20
LY = H - 33
c.text_left(
    "lg",
    4,
    LY,
    "Gạch chân: khóa chính; nghiêng: khóa ngoại. Ký hiệu chân quạ: phía bảng có khóa ngoại 0..n;",
    450,
    fontsize=9.5,
)
c.text_left(
    "lg2", 4, LY + 13, "phía bảng được tham chiếu: || đúng một, o| không hoặc một.", 450, fontsize=9.5
)
c.text_left(
    "cap",
    4,
    LY + 26,
    "17 bảng lõi trong 31 bảng của lược đồ thí điểm (infra/db/schema.sql); máy trực dùng SQLite.",
    450,
    fontsize=9.5,
)

dot = c.build(splines="false", comment=__doc__ or "")
sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
sys.stdout.write(dot)
