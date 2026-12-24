"""Bàn trực của một xã tự chạy khi mất Internet, theo giờ tăng tốc (F34 T015, T110; SC-007).

    uv run python -m cuunan.replay.autonomy                              # 72 giờ kịch bản, 12 tin mỗi giờ
    uv run python -m cuunan.replay.autonomy --hours 6 --per-hour 4 --json ket-qua.json

Chạy đúng bàn trực (kho SQLite, chỉ bộ quy tắc, OFFLINE) với đồng hồ giả: tin tổng hợp tới qua form, cuộc gọi nhập tay và
cổng SMS giả lập; người trực duyệt và đề xuất, người chỉ huy phê duyệt, đội bấm nút. Giữa chừng bàn trực bị tắt ngang khi còn
tin trong hàng và một phương án chờ duyệt, rồi mở lại. Một P1 gửi trong giờ cuối cố ý không được giao, để xem cảnh báo I4.

Người và đội do trình này đóng vai; số tin mỗi giờ là giả định, không phải số đo của một trận lũ thật. Mọi kết nối ra ngoài
máy bị chặn và đếm. Thời gian ghi kho và bộ nhớ đo trên máy đang chạy, nên khi công bố phải ghi kèm máy, tải máy và commit.
"""

from __future__ import annotations

import argparse
import io
import ipaddress
import json
import random
import statistics
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from cuunan.config import LlmProvider, OperatingMode, Settings, get_settings
from cuunan.domain.enums import ActorKind, Channel, IncidentState, Priority, Role, TeamActionStatus
from cuunan.domain.state_machine import Actor
from cuunan.intake.channels.base import ChannelGateway
from cuunan.intake.channels.fake_sms import FakeSmsGateway
from cuunan.intake.channels.poller import ChannelPoller, JsonCursorStore
from cuunan.intake.channels.runtime import ChannelRuntime
from cuunan.intake.channels.sms import SmsAdapter
from cuunan.service.center import CommandCenter, PlanDecision, ReviewDecision
from cuunan.store.checkpoints import close_checkpointer
from cuunan.store.sqlite import SqliteStore

START = datetime(2025, 11, 19, 6, 0, tzinfo=timezone(timedelta(hours=7)))
STEP = timedelta(minutes=5)  # nhịp giám sát trong giờ kịch bản (bàn trực thật: 30 giây)
DESK_EVERY = timedelta(minutes=30)  # người trực và người chỉ huy xem hàng đợi

TRUC = Actor(ActorKind.HUMAN, "truc-xa-mo-phong", Role.TRUC_XA)
CHI_HUY = Actor(ActorKind.HUMAN, "chi-huy-mo-phong", Role.CHI_HUY)
DOI = Actor(ActorKind.HUMAN, "doi-mo-phong", Role.DOI_TRUONG)

HAMLETS = (
    *("Mỹ Xuân", "Phú Hữu", "Mỹ Lâm", "Mỹ Trung", "Mỹ Phú", "Cảnh Tịnh", "Mỹ Điền", "Phú Diễn", "Phú Mỹ"),
    *("Phú Nhiêu", "Quảng Mỹ", "Ngọc Lâm", "Lạc Điền", "Thạnh Phú", "Mỹ Hòa", "Mỹ Thành", "Phú Thuận"),
)
# Mỗi hộ tổng hợp mang một tên chủ nhà mà bộ gộp đọc được. Bộ gộp (24/12/2026) chưa phân biệt hai hộ cùng thôn theo số nhà,
# và không đọc "ông Ba", "ông Minh", "ông Thành" là tên; dùng các dạng đó thì nhiều hộ dồn vào một sự vụ và tải nhẹ hơn thật.
OWNERS = (
    *(
        "Hai",
        "Ba",
        "Tư",
        "Năm",
        "Sáu",
        "Bảy",
        "Tám",
        "Chín",
        "Mười",
        "Út",
        "Lành",
        "Hiền",
        "Thảo",
        "Phước",
        "Lộc",
    ),
    *(
        "Thọ",
        "Bình",
        "Minh",
        "Sơn",
        "Hải",
        "Hà",
        "Lan",
        "Huệ",
        "Cúc",
        "Đào",
        "Mận",
        "Sen",
        "Hồng",
        "Tuyết",
        "Nga",
    ),
    *(
        "Dũng",
        "Hùng",
        "Cường",
        "Thành",
        "Đạt",
        "Phát",
        "Tài",
        "Quý",
        "Vinh",
        "Khánh",
        "Long",
        "Phụng",
        "Quang",
        "Toàn",
    ),
)
LIFE_THREAT = (
    "Cứu với, nước ngập tới mái, {people} người kẹt trên gác, nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh"
)
NEEDS = (
    LIFE_THREAT,
    "Nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh, nước tới ngực, có cụ 85 tuổi nằm liệt, {people} người",
    "Nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh, nước vào nhà nửa mét, {people} người, cần xuồng đưa ra",
    "Nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh, {people} người, hết nước uống và gạo từ hôm qua",
    "Nha ong {owner} thon {hamlet}, xa Hoa Thinh, nuoc rut roi, xin {people} thung mi va nuoc sach",
    "Nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh, có bà bầu 8 tháng, nước tới gối, {people} người",
    "Nhà ông {owner} thôn {hamlet}, xã Hòa Thịnh, giúp với",  # không rõ: phải tới người duyệt
)
WEIGHTS = (1, 1, 3, 3, 2, 2, 1)
REPEAT = 0.15  # người thân báo lại cùng một nhà
TEAM_STEPS: tuple[tuple[int, TeamActionStatus], ...] = ((5, "nhan"), (25, "da_toi"), (40, "da_an_toan"))

_outbound: list[str] | None = None
_hooked = False


def _is_local(host: object) -> bool:
    if host is None or host in ("", "localhost", b"", b"localhost"):
        return True
    try:
        return ipaddress.ip_address(str(host).split("%", 1)[0]).is_loopback
    except ValueError:
        return False


def _audit(event: str, args: tuple[Any, ...]) -> None:
    if _outbound is None or not event.startswith("socket."):
        return
    if event in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        address = args[1]
        host = address[0] if isinstance(address, tuple) and address else None  # AF_UNIX: tệp trên máy này
    elif event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
        host = args[0]
    else:
        return
    if not _is_local(host):
        _outbound.append(f"{event} {host!r}")
        raise OSError("chế độ OFFLINE: kết nối ra ngoài máy bị chặn")


@contextmanager
def watch_outbound() -> Iterator[list[str]]:
    """Chặn và ghi mọi lần thử kết nối ra ngoài máy của tiến trình này (bất biến 7), kể cả lần bị thư viện nuốt lỗi."""
    global _outbound, _hooked
    if (
        not _hooked
    ):  # móc kiểm toán của Python không gỡ được: cài một lần, chỉ có tác dụng trong khối ``with``
        sys.addaudithook(_audit)
        _hooked = True
    _outbound = seen = []
    try:
        yield seen
    finally:
        _outbound = None


def rss_mb() -> float | None:
    """Bộ nhớ thật tiến trình đang chiếm (MB); ``None`` khi hệ điều hành không cho đọc bằng thư viện chuẩn."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = (
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("rest", ctypes.c_size_t * 6),
            )

        kernel32 = ctypes.WinDLL("kernel32")
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        read = kernel32.K32GetProcessMemoryInfo
        read.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
        counters = Counters(cb=ctypes.sizeof(Counters))
        if not read(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
            return None
        return round(counters.WorkingSetSize / 1e6, 1)
    try:
        for line in Path("/proc/self/status").read_text(encoding="ascii", errors="replace").splitlines():
            if line.startswith("VmRSS:"):
                return round(int(line.split()[1]) * 1024 / 1e6, 1)
    except OSError:
        pass
    return None


def offline_settings(settings: Settings, state_dir: Path) -> Settings:
    """OFFLINE, chỉ bộ quy tắc, kho bền trong ``state_dir``; không dò mạng, không kênh Zalo hay Telegram."""
    offline: dict[str, Any] = {
        "mode": OperatingMode.OFFLINE,
        "llm_provider": LlmProvider.NONE,
        "store_backend": "sqlite",
        "checkpoint_backend": "sqlite",
        "persist_ledger": True,
        "state_dir": state_dir,
        "llm_cache_path": state_dir / "llm_cache.json",
        "mode_probe_url": None,
        "zalo_bot_token": None,
        "telegram_bot_token": None,
    }
    return settings.model_copy(update=offline)


class Commune:
    """Bàn trực của một xã cùng người và đội đóng vai."""

    def __init__(self, settings: Settings, rng: random.Random) -> None:
        self.settings = settings
        self.rng = rng
        self.now = START
        self.sent = 0
        self.houses: list[dict[str, Any]] = []
        self.gateway = FakeSmsGateway()
        self.missions: list[tuple[datetime, str, str, TeamActionStatus]] = []
        self.alerts: list[tuple[datetime, str]] = []
        self.done: Counter[str] = Counter()
        self.saves: list[tuple[int, float]] = []  # (giờ thứ mấy, mili giây) của mỗi lần ghi kho có thay đổi
        self.handled: list[tuple[int, float]] = []  # (giờ thứ mấy, mili giây) nhận và xử lý xong một tin
        self.queue_max = 0
        self.modes: set[str] = set()
        self.open()

    @property
    def hour(self) -> int:
        return int((self.now - START) / timedelta(hours=1))

    # ------------------------------------------------------------------ mở và tắt ngang
    def open(self) -> None:
        self.center = center = CommandCenter(
            self.settings, use_configured_client=False, clock=lambda: self.now
        )
        store = center.store
        assert isinstance(store, SqliteStore)
        self.store = store
        cursors = JsonCursorStore(self.settings.state_dir / "channel_cursor.json")
        self.poller = ChannelPoller(SmsAdapter(self.gateway), ChannelGateway(center), cursors)
        self.runtime = ChannelRuntime(center, [SmsAdapter(self.gateway)], cursors)
        lock: Any = store.lock
        save = lock._commit

        def timed() -> None:
            db = store._db
            before = db.total_changes if db is not None else 0
            started = time.perf_counter()
            save()
            if db is not None and db.total_changes != before:
                self.saves.append((self.hour, (time.perf_counter() - started) * 1000))

        lock._commit = timed

    def cut_power(self) -> None:
        """Tắt ngang: kho không ghi nốt lần nào, chỉ nhả tệp để lần mở sau dùng được trong cùng tiến trình."""
        self.store.close(commit=False)
        self.center.vault.close()
        close_checkpointer(self.center.checkpointer)
        self.center.ledger.close()

    # ------------------------------------------------------------------ người dân
    def house(self) -> dict[str, Any]:
        if self.houses and self.rng.random() < REPEAT:
            return self.rng.choice(self.houses[-20:])
        [text] = self.rng.choices(NEEDS, WEIGHTS)
        n = len(self.houses)
        hamlet, owner = HAMLETS[n % len(HAMLETS)], OWNERS[n // len(HAMLETS) % len(OWNERS)]
        house = {"text": text, "hamlet": hamlet, "owner": owner, "people": self.rng.randint(1, 6)}
        self.houses.append(house)
        return house

    def message(self, house: dict[str, Any] | None = None) -> None:
        house = house or self.house()
        text = house["text"].format(**house)
        phone = f"0900000{self.rng.randrange(1000):03d}"
        way = self.sent % 3
        self.sent += 1
        if way == 0:
            self.center.accept(text, Channel.WEB)
        elif way == 1:
            self.center.accept_call(text, phone, TRUC)
        else:
            self.gateway.receive(phone, text)
            self.poller.poll_once()
        self.done[("web", "hotline", "sms")[way]] += 1
        self.queue_max = max(self.queue_max, len(self.waiting()))

    def waiting(self) -> list[str]:
        with self.store.lock:
            return [m for m in self.store.messages if m not in self.store.msg_to_incident]

    def drain(self) -> None:
        """Việc của tiến trình nền: xử lý hết hàng chờ, gửi tin trả lời của kênh không cần Internet."""
        while self.center.run_once() is not None:
            pass
        self.done["sms_ra"] += self.runtime.send_due()

    # ------------------------------------------------------------------ bàn trực và đội
    def teams(self) -> None:
        due = [m for m in self.missions if m[0] <= self.now]
        self.missions = [m for m in self.missions if m[0] > self.now]
        for _, team_id, incident_id, action in sorted(due, key=lambda m: m[0]):
            self.center.team_update(team_id, incident_id, action, DOI)
            self.done[f"doi_{action}"] += 1

    def review(self) -> None:
        for incident_id in self.center.pending_reviews():
            triage = self.center.incident(incident_id).triage
            unsure = triage is None or triage.category == Priority.CHO_NGUOI_DUYET
            decision = (
                ReviewDecision(action="doi_muc", priority=Priority.P2, reason="gọi lại, đã rõ tình hình")
                if unsure
                else ReviewDecision(action="giu_muc", reason="đã đối chiếu tin")
            )
            self.center.review(incident_id, decision, TRUC)
            self.done["duyet_su_vu"] += 1

    def propose(self) -> dict[str, Any]:
        plan = self.center.propose_dispatch(TRUC)
        self.done["de_xuat"] += 1
        return plan

    def approve(self, plan: dict[str, Any]) -> None:
        rows = plan["assignments"]
        if not rows:
            return
        self.center.decide_plan(
            plan["plan_id"], PlanDecision(approve=[r["incident_id"] for r in rows]), CHI_HUY
        )
        self.done["phe_duyet"] += 1
        order: Counter[str] = Counter()
        for row in rows:
            for minutes, action in TEAM_STEPS:
                at = self.now + timedelta(minutes=minutes + 40 * order[row["team_id"]])
                self.missions.append((at, row["team_id"], row["incident_id"], action))
            order[row["team_id"]] += 1

    def step(self, messages: int, *, desk: bool) -> None:
        """Năm phút kịch bản: tin tới, bàn trực xử lý, đội báo, nhịp giám sát."""
        self.now += STEP
        for _ in range(messages):
            started = time.perf_counter()
            self.message()
            self.drain()
            self.handled.append((self.hour, (time.perf_counter() - started) * 1000))
        self.teams()
        if desk and (self.now - START) % DESK_EVERY == timedelta(0):
            self.review()
            self.approve(self.propose())
        self.alerts += [(self.now, incident_id) for incident_id in self.center.tick()]
        self.drain()
        self.modes.add(self.center.mode.value)

    # ------------------------------------------------------------------ đo
    def picture(self) -> dict[str, tuple[str, str | None]]:
        """Trạng thái và mức của từng sự vụ."""
        with self.store.lock:
            return {
                i.incident_id: (i.state.value, i.triage.category.value if i.triage else None)
                for i in self.store.incidents.values()
            }

    def disk_mb(self) -> float:
        files = (p for p in self.settings.state_dir.rglob("*") if p.is_file())
        return round(sum(p.stat().st_size for p in files) / 1e6, 2)


def _median(samples: list[tuple[int, float]], hour: int) -> float | None:
    values = [ms for h, ms in samples if h == hour]
    return round(statistics.median(values), 2) if values else None


def _house(owner: str, hamlet: int, people: int) -> dict[str, Any]:
    """Một hộ chắc chắn là P1, tên chủ nhà không trùng hộ nào khác."""
    return {"text": LIFE_THREAT, "owner": owner, "hamlet": HAMLETS[hamlet], "people": people}


def _restart(commune: Commune, plan: dict[str, Any]) -> dict[str, Any]:
    """Tắt ngang khi còn ba tin trong hàng và một phương án chờ duyệt, mở lại, rồi làm tiếp."""
    commune.message(_house("Kiệt", 2, 2))
    for _ in range(2):
        commune.message()
    waiting, before = commune.waiting(), commune.picture()
    commune.cut_power()
    started = time.perf_counter()
    commune.open()
    opened_s = time.perf_counter() - started
    same = commune.picture() == before
    still_waiting = commune.waiting() == waiting
    resumed = commune.center.resume_interrupted()
    status = commune.store.plans[plan["plan_id"]].status
    commune.approve(plan)
    first = commune.center.incident(commune.store.msg_to_incident[waiting[0]])
    return {
        "hour": commune.hour,
        "open_s": round(opened_s, 2),
        "incidents_unchanged": same,
        "queued_messages": len(waiting),
        "queue_kept": still_waiting,
        "resumed_messages": resumed,
        "queued_p1_is_p1": first.triage is not None and first.triage.category == Priority.P1,
        "plan_still_waiting": status == "DE_XUAT",
        "plan_approved_after": all(
            commune.center.incident(r["incident_id"]).state == IncidentState.ASSIGNED
            for r in plan["assignments"]
        ),
    }


def run(settings: Settings, *, hours: int = 72, per_hour: float = 12, seed: int = 1) -> dict[str, Any]:
    """Chạy ``hours`` giờ kịch bản trên thư mục trạng thái (trống) của ``settings``; trả các số đo."""
    if hours < 3:
        raise ValueError("cần ít nhất 3 giờ: có lần tắt ngang ở giữa và một giờ cuối để thử cảnh báo")
    started = time.perf_counter()
    with watch_outbound() as outbound:
        commune = Commune(settings, random.Random(seed))  # noqa: S311  (tin tổng hợp, không phải bí mật)
        restart: dict[str, Any] | None = None
        steps = int(timedelta(hours=hours) / STEP)
        in_step = per_hour / (timedelta(hours=1) / STEP)
        owed = 0.0
        first_rss = first_disk = None
        last_p1 = ""
        for i in range(steps):
            last_hour = i >= steps - 12
            owed += in_step * commune.rng.uniform(0.0, 2.0)
            commune.step(int(owed), desk=not last_hour)
            owed -= int(owed)
            if i == 11:  # hết giờ đầu
                first_rss, first_disk = rss_mb(), commune.disk_mb()
            if i == steps // 2:  # để chắc chắn có một phương án chờ duyệt lúc tắt ngang
                commune.message(_house("Tấn", 0, 3))
                commune.drain()
            if restart is None and i >= steps // 2 and not last_hour:
                commune.review()
                plan = commune.propose()  # chưa ai duyệt
                if plan["assignments"]:
                    restart = _restart(commune, plan)
            if i == steps - 9:  # 40 phút cuối: P1 này cố ý không được giao đội
                commune.message(_house("Nghĩa", 1, 4))
                msg_id = commune.waiting()[-1]
                commune.drain()
                last_p1 = commune.store.msg_to_incident[msg_id]
        center, store = commune.center, commune.store
        states = Counter(state for state, _ in commune.picture().values())
        result = {
            "hours": hours,
            "messages_sent": commune.sent,
            "messages_by_channel": {c: commune.done[c] for c in ("web", "hotline", "sms")},
            "messages_stored": len(store.messages),
            "messages_lost": commune.sent - len(store.messages) + len(commune.waiting()),
            "queue_max": commune.queue_max,
            "sms_replies": commune.done["sms_ra"],
            "incidents": len(store.incidents),
            "incident_states": dict(sorted(states.items())),
            "reviews": commune.done["duyet_su_vu"],
            "plans_approved": commune.done["phe_duyet"],
            "rescues_finished": commune.done["doi_da_an_toan"],
            "p1_alerts": len(commune.alerts),
            "last_p1_alerted": any(incident_id == last_p1 for _, incident_id in commune.alerts),
            "restart": restart,
            "modes_seen": sorted(commune.modes),
            "outbound_connections": len(outbound),
            "ledger_entries": len(center.ledger),
            "ledger_valid": center.ledger.verify(),
            "store_write_ok": store.write_ok,
            "save_ms_first_hour": _median(commune.saves, 0),
            "save_ms_last_hour": _median(commune.saves, hours - 1),
            "message_ms_first_hour": _median(commune.handled, 0),
            "message_ms_last_hour": _median(commune.handled, hours - 1),
            "rss_mb_first_hour": first_rss,
            "rss_mb_last_hour": rss_mb(),
            "disk_mb_first_hour": first_disk,
            "disk_mb_last_hour": commune.disk_mb(),
        }
        center.close()
    return result | {"wall_s": round(time.perf_counter() - started, 1)}


def passed(result: dict[str, Any]) -> bool:
    restart = result["restart"] or {}
    return (
        result["messages_lost"] == 0
        and result["outbound_connections"] == 0
        and result["modes_seen"] == [OperatingMode.OFFLINE.value]
        and result["ledger_valid"]
        and result["store_write_ok"]
        and result["last_p1_alerted"]
        and all(restart.get(k) for k in ("incidents_unchanged", "queue_kept", "queued_p1_is_p1"))
        and all(restart.get(k) for k in ("plan_still_waiting", "plan_approved_after"))
        and restart["resumed_messages"] == restart["queued_messages"]
    )


def main() -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(
        prog="python -m cuunan.replay.autonomy", description=(__doc__ or "").split("\n\n")[0]
    )
    parser.add_argument("--hours", type=int, default=72, help="số giờ kịch bản (mặc định 72)")
    parser.add_argument("--per-hour", type=float, default=12, help="số tin trung bình mỗi giờ (giả định)")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--json", type=Path, help="ghi kết quả ra tệp này")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="cuunan-tu-chu-", ignore_cleanup_errors=True) as folder:
        settings = offline_settings(get_settings(), Path(folder))
        result = run(settings, hours=args.hours, per_hour=args.per_hour, seed=args.seed)
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.json:
        args.json.write_text(text + "\n", encoding="utf-8")
    ok = passed(result)
    print("ĐẠT" if ok else "KHÔNG ĐẠT")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
