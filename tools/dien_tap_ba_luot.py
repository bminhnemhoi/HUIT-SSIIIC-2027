#!/usr/bin/env python3
"""Diễn tập các lượt S1 liên tiếp qua API của máy chủ đang chạy, đo giờ từng bước (F27 T033, AC-F27-03).

Một lượt theo Clarifications của ``specs/027-deploy-ci/spec.md``: đặt lại phiên, phát hết S1, gửi một tin thực địa, đề xuất
điều động, người chỉ huy duyệt, đội nhận và báo an toàn, báo cáo nhanh có duyệt, CAP ở trạng thái diễn tập, kiểm nhật ký.

Cách dùng (Python 3.12, chỉ thư viện chuẩn, không cần mạng). Lệnh XÓA phiên đang có trên máy chủ, nên phải ghi rõ máy chủ
nào và thêm ``--yes``::

    python -X utf8 tools/dien_tap_ba_luot.py --may-chu http://127.0.0.1:8101 --yes --ra thu-muc-bang-chung

Lượt bị coi là lỗi khi: dừng giữa chừng; trình phát báo lỗi tin; có phản hồi ngoài 2xx; nhật ký không hợp lệ; có sự vụ P1
đang mở mà không có đội, không nằm trong danh sách chưa xếp kèm lý do, không chờ người xem lại và không phải tin thiếu vị trí.
P1 chờ người xem lại hoặc thiếu vị trí không làm lượt lỗi, nhưng được liệt kê ở ``p1_ngoai_phuong_an`` để người trực đối chiếu.
Lệnh này không thử giao diện và không xác nhận được máy đã rút mạng.

Mã thoát: 0 khi mọi lượt qua, 1 khi có lượt lỗi hoặc các lượt ra số khác nhau, 2 khi không chạy được.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import xml.etree.ElementTree as ET
from collections import Counter
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from demo_diem_danh import (
    COMMANDER,
    OFFICER,
    SCENARIO,
    BrokenPromiseError,
    Desk,
    RefusedError,
    http_sender,
    require_synthetic,
)

TEAM_LEAD = {"X-Actor-Id": "doi-truong-demo", "X-Actor-Role": "doi_truong"}
CITIZEN: dict[str, str] = {}  # biểu mẫu người dân không gửi danh tính
# Tin thực địa ở quickstart mục 4 bước 6 (dữ liệu tổng hợp).
FIELD_MESSAGE = "nuoc len toi mai roi, 3 nguoi ket tren noc nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa"
CAP_NS = "urn:oasis:names:tc:emergency:cap:1.2"
CLOSED = frozenset({"RESOLVED", "REJECTED"})
SAME_EACH_RUN = ("tin", "su_vu", "p1", "lenh", "chua_co_doi")
Say = Callable[[str], None]


def _wait(what: str, ready: Callable[[], Any], timeout_s: float, every_s: float = 0.25) -> Any:
    until = time.monotonic() + timeout_s
    while time.monotonic() < until:
        if (value := ready()) is not None:
            return value
        time.sleep(every_s)
    raise BrokenPromiseError(f"Quá {timeout_s:.0f} giây mà {what}")


def _require(ok: bool, message: str) -> None:
    if not ok:
        raise BrokenPromiseError(message)


def p1_waiting(incident: dict[str, Any]) -> str | None:
    """Vì sao một P1 chưa có đội vẫn có người lo: chờ người xem lại, hoặc chưa biết ở đâu nên phải gọi lại hỏi."""
    if incident["state"] == "REVIEW":
        return "cho_nguoi_xem"
    if incident["state"] == "NEED_INFO" and incident["location"]["lat"] is None:
        return "thieu_vi_tri"
    return None


def p1_without_order(incidents: list[dict[str, Any]], plan: dict[str, Any]) -> list[dict[str, Any]]:
    """P1 đang mở, không có đội và cũng không nằm trong danh sách chưa xếp kèm lý do của phương án."""
    explained = {i for i in plan["unassigned"] if plan["unassigned_reasons"].get(i)}
    return [
        i
        for i in incidents
        if i["priority"] == "P1"
        and i["state"] not in CLOSED
        and i["assigned_team_id"] is None
        and i["incident_id"] not in explained
    ]


class Run:
    """Một lượt. ``steps`` ghi giây thực của từng bước, ``facts`` ghi số đếm; cả hai còn lại khi lượt dừng giữa chừng."""

    def __init__(self, desk: Desk, speed: float, timeout_s: float, out: Path | None) -> None:
        self.desk = desk
        self.speed = speed
        self.timeout_s = timeout_s
        self.out = out
        self.steps: dict[str, float] = {}
        self.facts: dict[str, Any] = {}

    def _timed(self, name: str, step: Callable[[], Any]) -> Any:
        t0 = time.perf_counter()
        try:
            return step()
        finally:
            self.steps[name] = round(time.perf_counter() - t0, 2)

    def _keep(self, name: str, text: str) -> None:
        if self.out is not None:
            (self.out / name).write_text(text, encoding="utf-8", newline="\n")

    def reset(self) -> None:
        self.desk.call("POST", "/api/demo/reset", COMMANDER)
        h = self.desk.call("GET", "/health", COMMANDER)
        _require(h["mode"] == "OFFLINE", f"Máy chủ đang ở chế độ {h['mode']}, không phải OFFLINE")
        _require(h["messages"] == 0 and h["incidents"] == 0, "Sau khi đặt lại, phiên vẫn còn dữ liệu")
        _require(h["ledger_valid"], "Nhật ký không hợp lệ ngay sau khi đặt lại")
        self.facts |= {"bo_giai_ma": h["llm_provider"], "kho_ben": h["store_durable"]}

    def play(self) -> None:
        self.desk.call("POST", "/api/replay/start", COMMANDER, {"scenario": SCENARIO, "speed": self.speed})

        def finished() -> dict[str, Any] | None:
            s = self.desk.call("GET", "/api/replay", COMMANDER)
            return None if s["running"] else s

        s = _wait("chưa phát xong S1", finished, self.timeout_s, 1.0)
        _require(not s["errors"], f"Trình phát báo lỗi tin: {s['errors'][:3]}")
        _require(s["sent"] == s["total"] > 0, f"Mới phát {s['sent']}/{s['total']} tin")
        self.facts |= {
            "tin_phat": s["sent"],
            "tre_nhat_s": round(s["max_lag_s"], 2),
            "tin_tre": s["late_count"],
        }

    def field_message(self) -> None:
        code = self.desk.call("POST", "/api/messages", CITIZEN, {"text": FIELD_MESSAGE})["ticket_code"]

        def shown() -> dict[str, Any] | None:
            rows = self.desk.call("GET", "/api/incidents", COMMANDER)
            return next((i for i in rows if i["ticket_code"] == code), None)

        inc = _wait("tin thực địa chưa thành sự vụ trên bàn trực", shown, 60.0)
        self.facts["tin_thuc_dia"] = {
            "muc": inc["priority"],
            "trang_thai": inc["state"],
            "xa": inc["location"].get("commune"),
        }

    def dispatch(self) -> dict[str, Any]:
        plan = self.desk.call("POST", "/api/dispatch/propose", COMMANDER)
        approve = [a["incident_id"] for a in plan["assignments"]]
        _require(bool(approve), "Phương án không có lệnh nào để duyệt")
        body = {"approve": approve, "seen_version": plan.get("version"), "note": "diễn tập"}
        done = self.desk.call("POST", f"/api/dispatch/{plan['plan_id']}/decision", COMMANDER, body)
        _require(done["status"] == "DA_DUYET", f"Phương án ở trạng thái {done['status']} sau khi duyệt")
        rows = self.desk.call("GET", "/api/incidents", COMMANDER)
        outside = p1_without_order(rows, plan)
        self.facts["p1_ngoai_phuong_an"] = {i["ticket_code"]: p1_waiting(i) or i["state"] for i in outside}
        stuck = [i["ticket_code"] for i in outside if p1_waiting(i) is None]
        _require(not stuck, f"P1 bị kẹt, không có đội và không có lý do: {stuck}")
        self.facts |= {
            "tin": self.desk.call("GET", "/health", COMMANDER)["messages"],
            "su_vu": len(rows),
            "p1": sum(1 for i in rows if i["priority"] == "P1"),
            "trang_thai": dict(sorted(Counter(i["state"] for i in rows).items())),
            "p1_theo_trang_thai": dict(
                sorted(Counter(i["state"] for i in rows if i["priority"] == "P1").items())
            ),
            "bo_giai": plan["solver"],
            "lenh": len(approve),
            "chua_co_doi": len(plan["unassigned"]),
            "ly_do_chua_co_doi": dict(sorted(Counter(plan["unassigned_reasons"].values()).items())),
        }
        return next(i for i in rows if i["incident_id"] == approve[0])

    def team(self, inc: dict[str, Any], status: str, expected: str) -> None:
        path = f"/api/teams/{inc['assigned_team_id']}/status"
        self.desk.call("POST", path, TEAM_LEAD, {"incident_id": inc["incident_id"], "status": status})
        rows = self.desk.call("GET", "/api/incidents", COMMANDER)
        state = next(i["state"] for i in rows if i["incident_id"] == inc["incident_id"])
        _require(state == expected, f"Đội báo {status} nhưng sự vụ {inc['ticket_code']} ở {state}")

    def sitrep(self, n: int) -> None:
        r = self.desk.call("GET", "/api/reports/sitrep", COMMANDER)
        _require(bool(r["numbers"]) and bool(r["text_vi"].strip()), "Báo cáo nhanh rỗng")
        self._keep(f"luot-{n}-bao-cao-nhanh.txt", r["text_vi"])

    def approve_report(self) -> None:
        """POL-006: CAP chỉ ra ngoài sau khi người chỉ huy duyệt đúng bản nháp cán bộ trực đã lập."""
        draft = self.desk.call("POST", "/api/reports/drafts", OFFICER)
        path = f"/api/reports/{draft['report_id']}/approve"
        done = self.desk.call("POST", path, COMMANDER, {"fingerprint": draft["fingerprint"]})
        _require(done["fingerprint"] == draft["fingerprint"], "Bản được duyệt khác bản nháp vừa lập")

    def cap(self, n: int) -> None:
        text = self.desk.call("GET", "/api/reports/cap", COMMANDER)
        status = ET.fromstring(text).findtext(f"{{{CAP_NS}}}status")
        _require(status == "Exercise", f"CAP mang trạng thái {status}, không phải Exercise")
        self.facts["cap"] = status
        self._keep(f"luot-{n}-cap.xml", text)

    def ledger(self, n: int) -> None:
        # Xuất trước rồi mới kiểm: việc xuất cũng ghi vào nhật ký.
        text = self.desk.call("GET", "/api/ledger/export", COMMANDER)
        self._keep(f"luot-{n}-nhat-ky.jsonl", text if isinstance(text, str) else json.dumps(text))
        v = self.desk.call("GET", "/api/ledger/verify", COMMANDER)
        _require(v["valid"] is True, f"Nhật ký không hợp lệ: {v}")
        self.facts |= {"nhat_ky_dong": v["entries"], "nhat_ky_hop_le": True}

    def go(self, n: int) -> None:
        self._timed("dat_lai", self.reset)
        self._timed("phat_s1", self.play)
        self._timed("tin_thuc_dia", self.field_message)
        inc = self._timed("de_xuat_va_duyet", self.dispatch)
        self._timed("doi_nhan", lambda: self.team(inc, "nhan", "EN_ROUTE"))
        self._timed("doi_bao_an_toan", lambda: self.team(inc, "da_an_toan", "RESOLVED"))
        self._timed("bao_cao_nhanh", lambda: self.sitrep(n))
        self._timed("duyet_bao_cao", self.approve_report)
        self._timed("cap", lambda: self.cap(n))
        self._timed("nhat_ky", lambda: self.ledger(n))


def rehearse(
    desk: Desk, runs: int, speed: float, timeout_s: float, out: Path | None, say: Say
) -> dict[str, Any]:
    """Chạy đủ số lượt; lượt lỗi vẫn được ghi rồi chạy lượt sau, vì lượt sau bắt đầu bằng đặt lại."""
    results: list[dict[str, Any]] = []
    for n in range(1, runs + 1):
        run = Run(desk, speed, timeout_s, out)
        began = datetime.now().astimezone().isoformat(timespec="seconds")
        t0 = time.perf_counter()
        error = None
        try:
            run.go(n)
        except (RefusedError, BrokenPromiseError) as exc:
            error = str(exc)
        total = round(time.perf_counter() - t0, 1)
        results.append(
            {"luot": n, "dat": error is None, "loi": error, "bat_dau": began, "tong_s": total}
            | {"buoc_s": run.steps, "so_lieu": run.facts}
        )
        f = run.facts
        say(
            f"Lượt {n}/{runs}: ĐẠT, {total} giây. {f['tin']} tin, {f['su_vu']} sự vụ, {f['p1']} P1, {f['lenh']} lệnh, "
            f"{f['chua_co_doi']} chưa có đội, nhật ký {f['nhat_ky_dong']} dòng hợp lệ."
            if error is None
            else f"Lượt {n}/{runs}: LỖI sau {total} giây ở bước {next(reversed(run.steps), 'đầu')}. {error}"
        )
    keys = {tuple(r["so_lieu"].get(k) for k in SAME_EACH_RUN) for r in results}
    return {
        "kich_ban": SCENARIO,
        "toc_do": speed,
        "so_luot_dat": sum(r["dat"] for r in results),
        "so_luot": runs,
        "cac_luot_cung_so": len(keys) == 1,
        "luot": results,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Diễn tập các lượt S1 liên tiếp qua API trên chính máy này")
    p.add_argument("--may-chu", required=True, help="địa chỉ API trên máy này, ví dụ http://127.0.0.1:8101")
    p.add_argument("--luot", type=int, default=3)
    p.add_argument("--toc-do", type=float, default=600.0)
    p.add_argument("--cho-toi-da", type=float, default=900.0, help="giây chờ phát xong mỗi lượt")
    p.add_argument("--ra", type=Path, help="thư mục ghi số đo, báo cáo nhanh, CAP và nhật ký từng lượt")
    p.add_argument("--yes", action="store_true", help="đồng ý xóa phiên đang có trên máy chủ này")
    o = p.parse_args(argv)
    if not o.yes:
        print("KHÔNG LÀM: mỗi lượt xóa phiên đang có. Thêm --yes nếu đúng máy chủ diễn tập.", file=sys.stderr)
        return 2
    try:
        if o.ra is not None:
            o.ra.mkdir(parents=True, exist_ok=True)
        desk = Desk(http_sender(o.may_chu))
        require_synthetic(desk)
        report = rehearse(desk, o.luot, o.toc_do, o.cho_toi_da, o.ra, print)
    except (RefusedError, OSError) as exc:
        print(f"KHÔNG LÀM ĐƯỢC: {exc}", file=sys.stderr)
        return 2
    if o.ra is not None:
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        (o.ra / "ket-qua.json").write_text(text, encoding="utf-8", newline="\n")
    passed = report["so_luot_dat"] == o.luot and report["cac_luot_cung_so"]
    same = "cùng số" if report["cac_luot_cung_so"] else "KHÁC SỐ nhau"
    print(f"{report['so_luot_dat']}/{o.luot} lượt đạt, các lượt {same}.")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
