#!/usr/bin/env python3
"""Diễn một đợt điểm danh an toàn (F32) trên máy chủ đang chạy, chỉ qua API công khai, cho buổi trình diễn.

Phía máy chủ của F32 đã xong nhưng bàn trực chưa có khung điểm danh (T044). Lệnh này đóng vai hai người dùng danh tính
demo: cán bộ trực soạn đợt, người chỉ huy duyệt. Sau khi duyệt, bộ giả lập của máy chủ trả lời thay các hộ.

Cách dùng (Python 3.12, chỉ thư viện chuẩn, không cần mạng)::

    python -X utf8 tools/demo_diem_danh.py --tu-dau
    python -X utf8 tools/demo_diem_danh.py --cho 120 --dong

``--tu-dau`` cần bàn trực trống: lệnh phát kịch bản tới +3 giờ, mở đợt, tua 70 phút cho đủ câu trả lời rồi dừng lượt phát.
Không có ``--tu-dau`` thì đợt chạy theo đồng hồ đang có của máy chủ: câu trả lời giả lập tới sau 1 đến 15 phút.

Giới hạn an toàn:

- chỉ nối tới máy chủ trên chính máy này (127.0.0.0/8, ::1, localhost), không qua proxy, không theo chuyển hướng;
- dừng trước khi ghi gì nếu máy chủ không tự khai là dữ liệu tổng hợp, và hủy bản nháp nếu đợt sẽ đi kênh thật;
- hộ im lặng, hộ không nhận được tin và hộ không có liên hệ riêng luôn in là CHƯA RÕ, không bao giờ tính là an toàn.
  Số của máy chủ không khớp nhau thì lệnh báo lỗi thay vì in kết luận.

Mã thoát: 0 khi xong, 1 khi số không khớp hoặc máy chủ làm sai luật, 2 khi không chạy được, 3 khi người dùng không duyệt.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

# Dòng đầu bản xem báo cáo nhanh khi số liệu là dữ liệu thử (cuunan.domain.models.DRILL_LINE_VI; kiểm thử giữ hai chỗ
# khớp nhau). Đây là chỗ API công khai cho biết dữ liệu có phải tổng hợp không.
DRILL_LINE = "DIỄN TẬP: không phải tình hình thật"
OFFICER = {"X-Actor-Id": "truc-xa-demo", "X-Actor-Role": "truc_xa"}
COMMANDER = {"X-Actor-Id": "chi-huy-demo", "X-Actor-Role": "chi_huy"}
SCENARIO = "S1-dong-dak-lak-2025-11"
HAMLETS = ("Thôn 1", "Thôn 2", "Thôn 3", "Thôn 4")
OPEN_AFTER = timedelta(hours=3)  # nước đã lên, hàng rà soát hộ đã dài
AFTER_DEADLINE = timedelta(minutes=10)  # tua quá hạn trả lời một quãng, để tin kế tiếp của kịch bản đóng đợt
LAST_REPLY = timedelta(minutes=15)  # bộ giả lập trả lời muộn nhất 15 phút sau khi tin tới
SAFE_STATES = frozenset({"da_so_tan", "o_lai_an_toan", "da_kiem_tra"})
RESULTS = ("on", "can_giup", "da_so_tan", "tra_loi_khac", "chua_tra_loi")

Send = Callable[[str, str, "dict[str, Any] | None", dict[str, str]], tuple[int, Any]]


class RefusedError(Exception):
    """Không chạy được hoặc không được phép chạy (mã thoát 2)."""


class BrokenPromiseError(Exception):
    """Máy chủ làm khác luật, hoặc số không khớp nhau: không in kết luận (mã thoát 1)."""


@dataclass
class Options:
    seed: int = 2026
    hamlets: tuple[str, ...] = HAMLETS
    event_kind: str = "mua_lu"
    deadline_minutes: int = 60
    from_start: bool = False
    wait_s: float = 60.0
    close: bool = False
    scenario: str = SCENARIO


@dataclass
class Outcome:
    """Kết quả một đợt. Cùng dữ liệu và cùng hạt giống thì mọi trường, trừ mã đợt và mã sự vụ, giống nhau."""

    round_id: str
    closed: bool
    in_area: int
    recipients: int
    counts: dict[str, int]
    said_safe: int  # hộ TỰ trả lời "Ổn" hoặc "Đã sơ tán"
    need_help: list[str] = field(default_factory=list)
    incidents: dict[str, str | None] = field(default_factory=dict)  # hộ cần giúp -> mã sự vụ
    silent: list[str] = field(default_factory=list)
    unreached: list[str] = field(default_factory=list)  # tin không tới, hoặc không có liên hệ riêng

    @property
    def unknown(self) -> int:
        """Hộ chưa rõ: im lặng, hoặc tin không tới được. Không bao giờ cộng vào ``said_safe``."""
        return self.counts["chua_tra_loi"] + len(self.unreached)


def check_local(url: str) -> str:
    """Trả địa chỉ gốc của máy chủ trên chính máy này; mọi địa chỉ khác bị từ chối."""
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    try:
        local = host == "localhost" or ipaddress.ip_address(host).is_loopback
    except ValueError:
        local = False
    if parts.scheme != "http" or not local or parts.username or parts.path not in ("", "/") or parts.query:
        raise RefusedError(
            f"Chỉ chạy với máy chủ trên chính máy này, dạng http://127.0.0.1:8000; không nhận {host or url!r}"
        )
    return f"http://{parts.netloc}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


def http_sender(base: str) -> Send:
    base = check_local(base)
    # ProxyHandler rỗng: biến HTTP_PROXY của máy không được đưa lời gọi ra ngoài
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)

    def send(method: str, path: str, body: dict[str, Any] | None, headers: dict[str, str]) -> tuple[int, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(base + path, data=data, method=method)
        for key, value in {**headers, "Content-Type": "application/json"}.items():
            req.add_header(key, value)
        try:
            with opener.open(req, timeout=60) as r:
                raw = r.read()
                if r.headers.get_content_type() == "application/json":
                    return r.status, json.loads(raw)
                return r.status, raw.decode("utf-8")  # báo cáo sau diễn tập là Markdown
        except urllib.error.HTTPError as exc:
            try:
                return exc.code, json.loads(exc.read())
            except ValueError:
                return exc.code, {}
        except OSError as exc:
            raise RefusedError(f"Không nối được máy chủ {base}: {exc}. Máy chủ đã chạy chưa?") from None

    return send


def _why(body: Any) -> str:
    if isinstance(body, dict):
        text = body.get("message_vi") or body.get("detail") or body.get("reason_vi")
        if text:
            return str(text)
    return "máy chủ không nêu lý do"


class Desk:
    """Lời gọi API; mọi mã khác 2xx thành ``RefusedError`` kèm lý do của máy chủ."""

    def __init__(self, send: Send) -> None:
        self._send = send

    def raw(self, method: str, path: str, who: dict[str, str], body: dict[str, Any] | None = None):
        return self._send(method, path, body, who)

    def call(self, method: str, path: str, who: dict[str, str], body: dict[str, Any] | None = None) -> Any:
        status, out = self.raw(method, path, who, body)
        if status == 401:
            raise RefusedError(
                "Máy chủ đòi đăng nhập (401). Lệnh này chỉ dùng danh tính demo (CUUNAN_AUTH_MODE=demo)"
            )
        if not 200 <= status < 300:
            raise RefusedError(f"{method} {path} bị từ chối ({status}): {_why(out)}")
        return out


def require_synthetic(desk: Desk) -> None:
    text = str(desk.call("GET", "/api/reports/sitrep", COMMANDER).get("text_vi", ""))
    if text.split("\n", 1)[0].strip() != DRILL_LINE:
        raise RefusedError(
            "Máy chủ không khai dữ liệu là tổng hợp (báo cáo nhanh thiếu dòng DIỄN TẬP). "
            "Không mở đợt điểm danh diễn tập trên dữ liệu thật"
        )


def _time(text: str) -> datetime:
    return datetime.fromisoformat(text)


def _play_until_open(
    desk: Desk, opts: Options, say: Callable[[str], None], sleep: Callable[[float], None]
) -> datetime:
    # Bàn trực còn dữ liệu thì máy chủ từ chối (409) kèm cách làm mới. Tốc độ 1x: tin đầu của S1 ở phút 26, nên từ lúc
    # bắt đầu tới lúc tua không tin nào kịp vào; lần nào chạy cũng có đúng các tin của ba giờ đầu.
    started = desk.call("POST", "/api/replay/start", COMMANDER, {"scenario": opts.scenario, "speed": 1})
    open_at = _time(started["scenario_time"]) + OPEN_AFTER
    _seek(desk, open_at, sleep)
    say(f"Đã phát {opts.scenario} tới {open_at:%H:%M ngày %d/%m/%Y} giờ kịch bản.")
    return open_at


def _seek(desk: Desk, to: datetime, sleep: Callable[[float], None]) -> None:
    desk.call("POST", "/api/replay/seek", COMMANDER, {"to": to.isoformat()})
    for _ in range(600):
        status = desk.call("GET", "/api/replay", COMMANDER)
        if status["scenario_time"] and _time(status["scenario_time"]) >= to:
            return
        if not status["running"]:
            break
        sleep(0.1)
    raise RefusedError(f"Trình phát lại không tới được {to:%H:%M %d/%m/%Y}")


def _flooded_states(desk: Desk) -> dict[str, str]:
    features = desk.call("GET", "/api/households/map", OFFICER)["features"]
    return {f["properties"]["household_id"]: f["properties"]["state"] for f in features}


def _check_counts(counts: dict[str, int], recipients: int) -> None:
    sent = counts["da_gui"] + counts["chua_gui_duoc"] + counts["cho_gui"] + counts["da_huy"]
    if sent != recipients or sum(counts[r] for r in RESULTS) != counts["da_gui"]:
        raise BrokenPromiseError(f"Số đếm của máy chủ không khớp {recipients} hộ nhận tin: {counts}")


def run(
    desk: Desk,
    opts: Options,
    *,
    confirm: Callable[[], bool],
    say: Callable[[str], None] = print,
    sleep: Callable[[float], None] = time.sleep,
) -> Outcome | None:
    """Chạy trọn một đợt; ``None`` khi người dùng không duyệt (bản nháp đã hủy, không tin nào ra)."""
    require_synthetic(desk)
    open_at = _play_until_open(desk, opts, say, sleep) if opts.from_start else None

    draft = desk.call(
        "POST",
        "/api/checkins",
        OFFICER,
        {
            "area": {"kind": "thon", "thon": list(opts.hamlets)},
            "event_kind": opts.event_kind,
            "deadline_minutes": opts.deadline_minutes,
        },
    )
    rid = draft["round_id"]
    path = f"/api/checkins/{rid}"

    def drop(reason: str) -> None:
        desk.call("POST", f"{path}:cancel", COMMANDER, {"reason": reason})

    if draft.get("simulated") is not True:
        drop("đợt sẽ đi kênh thật, không diễn tập")
        raise RefusedError("Đợt này sẽ gửi qua kênh thật: đã hủy bản nháp, không tin nào ra")
    pre = desk.call("GET", f"{path}/preview", OFFICER)
    recipients = pre["recipients"]
    say(f"\n1. Cán bộ trực soạn đợt {rid}: {', '.join(opts.hamlets)}, hạn {opts.deadline_minutes} phút.")
    say(
        f"   {pre['in_area']} hộ trong vùng: {len(recipients)} nhận tin, {len(pre['no_contact'])} không có liên hệ,"
    )
    say(
        f"   {len(pre['shared_contact'])} dùng chung liên hệ, {len(pre['open_incident'])} đang có sự vụ mở, "
        f"{len(pre['other_round'])} trong đợt khác."
    )
    say(f"   Tin SMS: {pre['sms']}")
    if not recipients:
        drop("không hộ nào có liên hệ riêng")
        raise RefusedError("Không hộ nào trong vùng có liên hệ riêng để nhận tin: đã hủy bản nháp")

    status, body = desk.raw("POST", f"{path}:approve", OFFICER)
    if status != 403:
        raise BrokenPromiseError(f"Cán bộ trực duyệt được đợt điểm danh (mã {status}): dừng ngay")
    say(f"\n2. Cán bộ trực thử duyệt: bị từ chối ({status}). {_why(body)}")

    if not confirm():
        drop("người chỉ huy không duyệt")
        say("   Không duyệt: bản nháp đã hủy, không tin nào ra.")
        if opts.from_start:
            desk.call("POST", "/api/replay/stop", COMMANDER)
        return None
    before = _flooded_states(desk)
    approved = desk.call("POST", f"{path}:approve", COMMANDER)
    if approved["round"]["simulated"] is not True or approved["queued"] != len(recipients):
        raise BrokenPromiseError(f"Đợt vừa duyệt khác bản xem trước: {approved['queued']} tin trong hàng đợi")
    say(f"\n3. Người chỉ huy duyệt: {approved['queued']} tin đi qua bộ nối mô phỏng, không ra khỏi máy.")

    desk.call("POST", f"{path}/simulator", COMMANDER, {"seed": opts.seed})
    say(f"4. Bộ giả lập trả lời thay các hộ, hạt giống {opts.seed}.")
    if open_at is not None:
        _seek(desk, open_at + timedelta(minutes=opts.deadline_minutes) + AFTER_DEADLINE, sleep)
    detail = _wait(desk, path, opts, say, sleep)
    if open_at is not None:
        desk.call("POST", "/api/replay/stop", COMMANDER)
    if detail["round"]["state"] == "dang_cho" and opts.close:
        desk.call("POST", f"{path}:close", COMMANDER)
        detail = desk.call("GET", path, OFFICER)
    counts = detail["counts"]
    _check_counts(counts, len(recipients))
    out = Outcome(
        round_id=rid,
        closed=detail["round"]["state"] == "da_dong",
        in_area=pre["in_area"],
        recipients=len(recipients),
        counts=counts,
        said_safe=counts["on"] + counts["da_so_tan"],
        unreached=[*pre["no_contact"], *pre["shared_contact"]],
    )
    if out.closed:
        _read_summary(desk, path, out, before)
    _report(out, pre, say)
    return out


def _wait(
    desk: Desk, path: str, opts: Options, say: Callable[[str], None], sleep: Callable[[float], None]
) -> dict[str, Any]:
    """Theo dõi tới khi đợt đóng, mọi câu trả lời giả lập đã tới, hoặc hết ``wait_s`` giây thật."""
    seen: dict[str, int] | None = None
    waited = 0.0
    while True:
        detail = desk.call("GET", path, OFFICER)
        counts = detail["counts"]
        if counts != seen:
            say(
                f"   ổn {counts['on']} · cần giúp {counts['can_giup']} · đã sơ tán {counts['da_so_tan']} · "
                f"trả lời khác {counts['tra_loi_khac']} · chưa trả lời {counts['chua_tra_loi']}"
            )
            seen = counts
        if detail["round"]["state"] != "dang_cho" or waited >= opts.wait_s:
            return detail
        now = _time(desk.call("GET", "/health", OFFICER)["now"])
        # Sau mốc này không còn câu nào tới; chừa thêm một phút cho nhịp kiểm định kỳ 30 giây của máy chủ
        if now >= _time(detail["round"]["first_delivered_at"]) + LAST_REPLY + timedelta(minutes=1):
            return detail
        sleep(1.0)
        waited += 1.0


def _read_summary(desk: Desk, path: str, out: Outcome, before: dict[str, str]) -> None:
    s = desk.call("GET", f"{path}/summary", OFFICER)
    out.silent = list(s["no_reply"])
    out.need_help = [row["household_id"] for row in s["can_giup"]]
    out.incidents = {row["household_id"]: row["incident_id"] for row in s["can_giup"]}
    out.unreached += s["not_delivered"]
    if len(out.silent) != out.counts["chua_tra_loi"] or len(out.need_help) != out.counts["can_giup"]:
        raise BrokenPromiseError(f"Bản tổng kết không khớp số đếm {out.counts}")
    after = _flooded_states(desk)
    turned = [h for h in out.silent if after.get(h) in SAFE_STATES and before.get(h) not in SAFE_STATES]
    if turned:
        raise BrokenPromiseError(
            f"Hộ im lặng mà sổ hộ vừa đổi sang an toàn: {', '.join(turned)}. Kiểm tra ai đã ghi trước khi nói gì"
        )


def _report(out: Outcome, pre: dict[str, Any], say: Callable[[str], None]) -> None:
    c = out.counts
    say(
        f"\n5. {'Đợt đã đóng' if out.closed else 'Đợt CÒN MỞ, số dưới đây còn đổi'}. {out.recipients} hộ nhận tin:"
    )
    say(f"   Tự báo an toàn : {out.said_safe} (ổn {c['on']}, đã sơ tán {c['da_so_tan']})")
    say(f"   Cần giúp       : {c['can_giup']}, đã thành sự vụ trên bàn trực")
    for home, incident in out.incidents.items():
        say(f"                    {home} -> {incident or 'chưa có sự vụ, người trực kiểm lại'}")
    say(
        f"   Trả lời khác   : {c['tra_loi_khac']}, vào cổng tiếp nhận như tin mới để xếp mức hoặc chờ người đọc"
    )
    say(f"   CHƯA RÕ        : {out.unknown} hộ, phải có người gọi hoặc tới nhà")
    say(
        f"                    {c['chua_tra_loi']} hộ im lặng{': ' + ', '.join(out.silent) if out.silent else ''}"
    )
    say(f"                    {len(out.unreached)} hộ tin không tới được hoặc không có liên hệ riêng")
    if pre["open_incident"] or pre["other_round"]:
        say(
            f"   Không hỏi lại  : {len(pre['open_incident'])} hộ đang có sự vụ mở, {len(pre['other_round'])} hộ ở đợt khác"
        )
    say("   Im lặng không phải là an toàn. Dữ liệu tổng hợp, câu trả lời do bộ giả lập sinh.")


def ask_commander() -> bool:
    print("\n   Người chỉ huy: gõ DUYET rồi Enter để duyệt, phím khác để hủy.")
    try:
        return input("   > ").strip().upper() in {"DUYET", "DUYỆT"}
    except EOFError:
        return False


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        description="Diễn một đợt điểm danh an toàn trên máy chủ Kairos đang chạy ở máy này"
    )
    p.add_argument("--may-chu", default="http://127.0.0.1:8000", help="địa chỉ API trên chính máy này")
    p.add_argument("--hat-giong", type=int, default=2026, help="hạt giống của bộ giả lập trả lời")
    p.add_argument("--thon", action="append", help=f"tên thôn, lặp lại được; mặc định {', '.join(HAMLETS)}")
    p.add_argument("--han", type=int, choices=(30, 60, 120), default=60, help="hạn trả lời, phút")
    p.add_argument("--tu-dau", action="store_true", help="bàn trực trống: tự phát kịch bản tới lúc mở đợt")
    p.add_argument("--cho", type=float, default=60.0, help="chờ tối đa ngần này giây thật")
    p.add_argument(
        "--dong", action="store_true", help="hết giờ chờ thì người chỉ huy đóng đợt để có bản tổng kết"
    )
    p.add_argument("--duyet", action="store_true", help="người chạy lệnh duyệt sẵn, không hỏi lại")
    a = p.parse_args(argv)
    opts = Options(
        seed=a.hat_giong,
        hamlets=tuple(a.thon or HAMLETS),
        deadline_minutes=a.han,
        from_start=a.tu_dau,
        wait_s=a.cho,
        close=a.dong,
    )
    try:
        out = run(Desk(http_sender(a.may_chu)), opts, confirm=(lambda: True) if a.duyet else ask_commander)
    except RefusedError as exc:
        print(f"KHÔNG CHẠY: {exc}", file=sys.stderr)
        return 2
    except BrokenPromiseError as exc:
        print(f"SAI LUẬT: {exc}", file=sys.stderr)
        return 1
    return 0 if out is not None else 3


if __name__ == "__main__":
    raise SystemExit(main())
