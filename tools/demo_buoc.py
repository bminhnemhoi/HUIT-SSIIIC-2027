#!/usr/bin/env python3
"""Các bước trình diễn CHƯA CÓ MÀN HÌNH, làm qua API công khai của máy chủ đang chạy và in ra câu tiếng Việt.

Web chưa có nút thu hồi lệnh, nút ghi kết quả gọi đội, bàn 113 mô phỏng, bảng cả tỉnh, báo cáo sau diễn tập và nhãn người
sửa. Runbook chung kết (docs/HUIT-SSIIC-2026/11-runbook-chung-ket.md) dùng lệnh này cho các bước đó.

Cách dùng (Python 3.12, chỉ thư viện chuẩn, không cần mạng). MÃ là mã phiếu sáu ký tự đang hiện trên bàn trực::

    python -X utf8 tools/demo_buoc.py lenh
    python -X utf8 tools/demo_buoc.py thu-hoi MÃ --ly-do "Đội chưa bấm Nhận, gọi không được"
    python -X utf8 tools/demo_buoc.py goi-doi MÃ --duoc            (hoặc --khong-duoc)
    python -X utf8 tools/demo_buoc.py ban-113 MÃ --viec trom_cuop
    python -X utf8 tools/demo_buoc.py tinh
    python -X utf8 tools/demo_buoc.py bao-cao --ra bao-cao.md
    python -X utf8 tools/demo_buoc.py nhan

Cùng giới hạn an toàn với ``demo_diem_danh.py``: chỉ nối máy chủ trên chính máy này, và dừng trước khi làm gì nếu máy chủ
không tự khai là dữ liệu tổng hợp. Máy chủ vẫn là nơi xét quyền; lệnh này chỉ đóng vai các danh tính demo.

Mã thoát: 0 khi xong, 1 khi máy chủ làm sai luật, 2 khi không làm được, 3 khi người chỉ huy không duyệt.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from demo_diem_danh import (
    COMMANDER,
    OFFICER,
    BrokenPromiseError,
    Desk,
    RefusedError,
    ask_commander,
    http_sender,
    require_synthetic,
)

KINDS = (
    "trom_cuop",
    "gay_roi",
    "danh_nhau",
    "mat_tich_nghi_bi_hai",
    "chay",
    "sap_nha",
    "cap_cuu_y_te",
)
STATE_VI = {"ASSIGNED": "chờ đội bấm Nhận", "EN_ROUTE": "đội đã nhận"}
Say = Callable[[str], None]


def _find(desk: Desk, code: str) -> dict[str, Any]:
    code = code.strip().upper()
    for inc in desk.call("GET", "/api/incidents", COMMANDER):
        if inc["ticket_code"] == code:
            return inc
    raise RefusedError(f"Không có sự vụ nào mang mã phiếu {code}. Xem lại mã trên bàn trực")


def _teams(desk: Desk) -> dict[str, str]:
    return {
        t["team_id"]: t["name"].replace(" (TỔNG HỢP)", "") for t in desk.call("GET", "/api/teams", COMMANDER)
    }


def orders(desk: Desk, say: Say) -> None:
    """Các lệnh đang giao, lệnh đội im lặng lên trước."""
    names = _teams(desk)
    rows = [i for i in desk.call("GET", "/api/incidents", COMMANDER) if i["state"] in STATE_VI]
    rows.sort(key=lambda i: (i["team_silence"] is None, i["state"], i["ticket_code"]))
    silent = sum(1 for i in rows if i["team_silence"])
    say(f"{len(rows)} lệnh đang giao, {silent} lệnh có báo đội im lặng.")
    for i in rows:
        mark = "ĐỘI IM LẶNG, " if i["team_silence"] else ""
        place = i["location"].get("commune") or "chưa rõ xã"
        say(
            f"  {i['ticket_code']}  {i['priority']}  {place}: {names[i['assigned_team_id']]}, {mark}{STATE_VI[i['state']]}"
        )


def recall(desk: Desk, code: str, reason: str, say: Say) -> None:
    inc = _find(desk, code)
    path = f"/api/incidents/{inc['incident_id']}/recall"
    body = {"reason": reason, "team_id": inc["assigned_team_id"]}
    status, out = desk.raw("POST", path, OFFICER, body)
    if status != 403:
        raise BrokenPromiseError(f"Cán bộ trực thu hồi được lệnh giao đội (mã {status}): dừng ngay")
    say(f"Cán bộ trực thử thu hồi: bị từ chối (403). {out['detail']}")
    after = desk.call("POST", path, COMMANDER, body)
    if after["priority"] != inc["priority"] or after["assigned_team_id"] is not None:
        raise BrokenPromiseError(f"Sau khi thu hồi, sự vụ {inc['ticket_code']} đổi mức hoặc vẫn còn đội")
    team = _teams(desk)[inc["assigned_team_id"]]
    say(
        f"Người chỉ huy đã thu hồi lệnh. Sự vụ {inc['ticket_code']} giữ mức {after['priority']}, về hàng chờ điều động."
    )
    say(f"{team} chưa được đề xuất lại cho sự vụ này tới khi có tin của đội.")


def contact(desk: Desk, code: str, reached: bool, say: Say) -> None:
    """Ghi đã gọi đội của sự vụ: đội đang giữ lệnh, hoặc đội vừa bị thu hồi lệnh."""
    inc = _find(desk, code)
    team = inc["assigned_team_id"] or next(iter(inc["teams_held_off"]), None)
    if team is None:
        raise RefusedError(
            f"Sự vụ {inc['ticket_code']} không có đội nào đang giữ lệnh hay vừa bị thu hồi lệnh"
        )
    result = "lien_lac_duoc" if reached else "khong_lien_lac_duoc"
    out = desk.call("POST", f"/api/teams/{team}/contact", OFFICER, {"result": result})
    name = _teams(desk)[team]
    if reached:
        say(
            f"Đã ghi: gọi được {name}. Đóng {out['alerts_closed']} lần báo im lặng; đội lại được đề xuất như thường."
        )
    elif inc["assigned_team_id"]:
        say(f"Đã ghi: gọi {name} không được. Lệnh vẫn của đội; người chỉ huy quyết có thu hồi không.")
    else:
        say(f"Đã ghi: gọi {name} không được. Đội vẫn chưa được đề xuất lại cho sự vụ này.")


def desk_113(desk: Desk, code: str, kind: str, confirm: Callable[[], bool], say: Say) -> bool:
    inc = _find(desk, code)
    body = {"incident_id": inc["incident_id"], "kind": kind}
    pre = desk.call("POST", "/api/interop/handoffs/preview", OFFICER, body)
    if not pre["can_send"]:
        say(f"Máy không cho lập thẻ. {pre['refusal_vi']}")
        return True
    say(f"Thẻ gửi {pre['partner_name_vi']}, đúng các trường này và không có chữ tự do:")
    for f in pre["fields"]:
        say(f"  {f['label_vi']}: {f['value_vi']}")
    card = desk.call("POST", "/api/interop/handoffs", OFFICER, body)
    say(f"Cán bộ trực đã đề nghị. {card['state_vi']}.")
    decide = f"/api/policy/pending/{card['action_id']}/decision"
    status, out = desk.raw("POST", decide, OFFICER, {"approve": True, "note": "tự duyệt"})
    if status != 403:
        raise BrokenPromiseError(f"Cán bộ trực tự duyệt được thẻ của mình (mã {status}): dừng ngay")
    say(f"Cán bộ trực thử tự duyệt: bị từ chối (403). {out['detail']}")
    approve = confirm()
    note = "đã gọi 113" if approve else "người chỉ huy không duyệt"
    desk.call("POST", decide, COMMANDER, {"approve": approve, "note": note})
    card = desk.call("GET", f"/api/interop/handoffs/{card['handoff_id']}", OFFICER)
    if card["simulated"] is not True:
        raise BrokenPromiseError("Thẻ trả về không còn dấu mô phỏng: dừng ngay")
    say(f"{card['state_vi']}. {card['acceptance_code'] or ''}".rstrip())
    say(f"{card['call_hint_vi']}.")
    return approve


def province(desk: Desk, say: Say, top: int = 8) -> None:
    o = desk.call("GET", "/api/province/overview", COMMANDER)
    if o["simulated"]:
        say(o["simulated_vi"])
    say(o["source_vi"])
    say(f"  {'Xã':<22}{'đang mở':>8}{'P1':>5}{'P1 chưa có đội':>16}")
    busy = [r for r in o["communes"] if r["open"]]
    for r in [*busy[:top], o["unknown"], o["totals"]]:
        flag = "  QUÁ TẢI" if r["overload"] and r["overload"]["overloaded"] else ""
        say(
            f"  {r['commune_name']:<22}{r['open']:>8}{r['by_priority']['P1']:>5}{r['p1_unassigned']:>16}{flag}"
        )
    if len(busy) > top:
        say(f"  ({len(busy) - top} xã khác có sự vụ đang mở, đã cộng vào hàng Tổng)")
    say(o["overload_rule"]["text_vi"])


def drill_report(desk: Desk, target: Path | None, say: Say) -> None:
    text = desk.call("GET", "/api/drill/reports/latest.md", COMMANDER)
    say(text.split("\n## Từng ca", 1)[0].rstrip())
    if target is not None:
        target.write_text(text, encoding="utf-8", newline="\n")
        say(f"\nBản đầy đủ, có dòng thời gian từng ca: {target}")


def labels(desk: Desk, say: Say) -> None:
    s = desk.call("GET", "/api/learning/labels/stats", COMMANDER)
    if s["simulated"]:
        say(s["simulated_vi"])
    say(
        f"{s['labels']} nhãn từ việc người trực đã làm, đọc từ {s['entries']} bản ghi nhật ký ({s['status_vi']})."
    )
    for g in s["groups"]:
        changes = ", ".join(f"{c['system'] or 'chưa có'} → {c['human']} ({c['n']})" for c in g["changes"])
        say(f"  {g['kind_vi']}: {g['count']} lần; {changes}. {g['review_vi']}")
    say(s["note_vi"])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Các bước trình diễn chưa có màn hình, qua API của máy chủ ở máy này"
    )
    p.add_argument("--may-chu", default="http://127.0.0.1:8000", help="địa chỉ API trên chính máy này")
    sub = p.add_subparsers(dest="buoc", required=True)
    sub.add_parser("lenh", help="các lệnh đang giao và lệnh đội im lặng")
    a = sub.add_parser("thu-hoi", help="người chỉ huy thu hồi lệnh của đội chưa bấm Nhận")
    a.add_argument("ma")
    a.add_argument("--ly-do", required=True)
    a = sub.add_parser("goi-doi", help="bàn trực ghi kết quả gọi đội")
    a.add_argument("ma")
    one = a.add_mutually_exclusive_group(required=True)
    one.add_argument("--duoc", action="store_true")
    one.add_argument("--khong-duoc", action="store_true")
    a = sub.add_parser("ban-113", help="chuyển việc an ninh sang bàn 113 mô phỏng")
    a.add_argument("ma")
    a.add_argument("--viec", choices=KINDS, default=KINDS[0])
    sub.add_parser("tinh", help="mỗi xã một hàng")
    a = sub.add_parser("bao-cao", help="báo cáo của buổi phát lại gần nhất")
    a.add_argument("--ra", type=Path, help="ghi bản đầy đủ ra tệp Markdown")
    sub.add_parser("nhan", help="tổng hợp người đã sửa gì")
    o = p.parse_args(argv)
    try:
        desk = Desk(http_sender(o.may_chu))
        require_synthetic(desk)
        match o.buoc:
            case "lenh":
                orders(desk, print)
            case "thu-hoi":
                recall(desk, o.ma, o.ly_do, print)
            case "goi-doi":
                contact(desk, o.ma, o.duoc, print)
            case "ban-113":
                return 0 if desk_113(desk, o.ma, o.viec, ask_commander, print) else 3
            case "tinh":
                province(desk, print)
            case "bao-cao":
                drill_report(desk, o.ra, print)
            case _:
                labels(desk, print)
    except RefusedError as exc:
        print(f"KHÔNG LÀM ĐƯỢC: {exc}", file=sys.stderr)
        return 2
    except BrokenPromiseError as exc:
        print(f"SAI LUẬT: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
