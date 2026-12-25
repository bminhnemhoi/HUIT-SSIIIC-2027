"""Đóng vai người nhắn SMS trên cổng giả lập (F30 T050). Mọi dòng in ra mang nhãn "mô phỏng"; không mở mạng.

Chạy từ thư mục ``backend``, số người gửi chỉ dạng 0900000xxx::

    uv run python -m cuunan.intake.channels.sms_sim --demo
    uv run python -m cuunan.intake.channels.sms_sim "CUU nha toi ngap toi mai" --from 0900000121
    uv run python -m cuunan.intake.channels.sms_sim "tin dài" --parts 3 --times 2

``--demo`` diễn kịch bản ở ``data/reference/channel_sim.json`` trên một bàn trực riêng trong bộ nhớ, chế độ OFFLINE, đồng hồ
giả; không đụng tới máy chủ. Hai lệnh sau gửi tin tới máy chủ đang chạy trên máy này, qua thư mục trạng thái.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
import uuid
from collections.abc import Callable, Sequence
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, Settings, get_settings
from cuunan.intake.channels.fake_sms import SMS_FOLDER, FakeSmsGateway, drop_sms, split_sms, spool_paths
from cuunan.stdio import vietnamese_output

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

SCRIPT = "channel_sim.json"
LABEL = "[mô phỏng]"
SETTLE_S = 5  # sau tin trả lời đầu tiên còn nghe thêm chừng này giây


def play(script: dict[str, Any], settings: Settings, say: Callable[[str], None] = print) -> CommandCenter:
    """Diễn một kịch bản tin nhắn, in hai phía của cuộc trò chuyện; trả bàn trực để xem kết quả."""
    from cuunan.intake.channels.base import ChannelGateway
    from cuunan.intake.channels.poller import ChannelPoller, MemoryCursorStore
    from cuunan.intake.channels.runtime import ChannelRuntime
    from cuunan.intake.channels.sms import SmsAdapter
    from cuunan.service.center import CommandCenter

    if script.get("synthetic") is not True or not settings.data_synthetic:
        raise ValueError("cổng SMS giả lập chỉ chạy với dữ liệu tổng hợp")
    now = start = datetime.fromisoformat(script["start_at"])
    center = CommandCenter(settings, use_configured_client=False, clock=lambda: now)
    phones = FakeSmsGateway(clock=lambda: now, delay=timedelta(seconds=script["delay_s"]))
    adapter = SmsAdapter(phones)
    poller = ChannelPoller(adapter, ChannelGateway(center), MemoryCursorStore())
    runtime = ChannelRuntime(center, [adapter], MemoryCursorStore())
    read: dict[str, int] = {}

    def run(seconds: int) -> None:
        nonlocal now
        for _ in range(seconds):
            poller.poll_once()
            while center.run_once() is not None:
                pass
            runtime.send_due()
            for phone in read:
                for text in phones.phone_inbox(phone)[read[phone] :]:
                    read[phone] += 1
                    say(f"{LABEL} {now:%H:%M:%S} {phone} nhận: {text}")
            now += timedelta(seconds=1)

    for step in script["steps"]:
        now = max(now, start + timedelta(minutes=step["after_min"]))
        center.tick()
        run(30)
        phone, sms_id = step["from"], uuid.uuid4().hex
        read.setdefault(phone, 0)
        say(f"{LABEL} {now:%H:%M:%S} {phone} gửi: {step['text']}")
        if note := step.get("note_vi"):
            say(f"{LABEL}          ({note})")
        for _ in range(step.get("times", 1)):
            for n, (text, part) in enumerate(split_sms(step["text"], step.get("parts", 1), sms_id)):
                phones.receive(phone, text, sms_id=f"{sms_id}-{n}", part=part)
        run(60)
    return center


def demo(settings: Settings) -> int:
    script = json.loads((settings.data_dir / "reference" / SCRIPT).read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="kairos-sms-") as folder:
        isolated = settings.model_copy(
            update={
                **EPHEMERAL_STATE,
                "mode": OperatingMode.OFFLINE,
                "llm_provider": LlmProvider.NONE,
                "state_dir": Path(folder),
                "media_dir": Path(folder) / "media",
            }
        )
        center = play(script, isolated)
    rows = center.outbound.items()
    sent = sum(r.status == "da_gui" for r in rows)
    print(
        f"{LABEL} Kết quả: {len(center.store.incidents)} sự vụ, {len(center.store.messages)} tin gốc, "
        f"{len(center.reply_router.citizen_replies)} câu trả lời ngắn, {sent}/{len(rows)} SMS đã gửi."
    )
    return 0


def send(settings: Settings, args: argparse.Namespace) -> int:
    if not settings.sms_simulated:
        print("Cổng SMS giả lập đang tắt: xem CUUNAN_SMS_CHANNEL và CUUNAN_MODE.", file=sys.stderr)
        return 2
    folder = settings.state_dir / SMS_FOLDER
    sms_id = args.id or uuid.uuid4().hex
    _, outgoing = spool_paths(folder)
    seen = len(_replies(outgoing))
    dropped: list[Path] = []
    try:
        for _ in range(args.times):
            for n, (text, part) in enumerate(split_sms(args.text, args.parts, sms_id)):
                dropped.append(drop_sms(folder, args.sender, text, sms_id=f"{sms_id}-{n}", part=part))
    except ValueError as exc:
        print(f"Không gửi: {exc}", file=sys.stderr)
        return 2
    print(f"{LABEL} {args.sender} gửi: {args.text}")
    started = time.monotonic()
    until, answered = started + args.wait, False
    while time.monotonic() < until:
        time.sleep(0.2)
        replies = _replies(outgoing)
        # Máy chủ vừa khởi động thì tệp tin đi bắt đầu lại từ đầu
        for to, text in replies[seen if seen <= len(replies) else 0 :]:
            if to == args.sender:
                print(f"{LABEL} {to} nhận sau {time.monotonic() - started:.1f} giây: {text}")
                if not answered:
                    answered, until = True, min(until, time.monotonic() + SETTLE_S)
        seen = len(replies)
    if answered:
        return 0
    unread = [path for path in dropped if path.exists()]
    for path in unread:  # không để tin cũ rơi vào phiên chạy sau
        path.unlink(missing_ok=True)
    why = "Máy chủ chưa đọc tin, kiểm tra máy chủ đã chạy chưa." if unread else "Máy chủ đã nhận tin."
    print(f"Chưa có tin trả lời sau {args.wait:.0f} giây. {why}", file=sys.stderr)
    return 1


def _replies(outgoing: Path) -> list[tuple[str, str]]:
    try:
        lines = outgoing.read_text(encoding="utf-8").split("\n")[:-1]  # dòng đang ghi dở thì để lượt sau
    except FileNotFoundError:
        return []
    return [(row["to"], row["text"]) for row in map(json.loads, lines)]


def main(argv: Sequence[str] | None = None) -> int:
    vietnamese_output()
    parser = argparse.ArgumentParser(
        prog="python -m cuunan.intake.channels.sms_sim", description="SMS hai chiều trên cổng giả lập (F30)."
    )
    parser.add_argument("text", nargs="?", help="chữ của tin")
    parser.add_argument("--from", dest="sender", default="0900000121", help="số tổng hợp dạng 0900000xxx")
    parser.add_argument("--id", help="mã tin của nhà mạng; gửi lại cùng mã là giao lại")
    parser.add_argument("--times", type=int, default=1, help="nhà mạng giao tin này mấy lần")
    parser.add_argument("--parts", type=int, default=1, help="cắt thành mấy phần")
    parser.add_argument("--wait", type=float, default=60.0, help="chờ tin trả lời tối đa mấy giây")
    parser.add_argument("--demo", action="store_true", help="diễn kịch bản mẫu, không cần máy chủ")
    args = parser.parse_args(argv)
    if bool(args.text) == args.demo:
        parser.error("cần chữ của tin, hoặc --demo")
    settings = get_settings()
    if not settings.data_synthetic:
        print("Cổng SMS giả lập chỉ chạy với dữ liệu tổng hợp (CUUNAN_DATA_SYNTHETIC=true).", file=sys.stderr)
        return 2
    return demo(settings) if args.demo else send(settings, args)


if __name__ == "__main__":
    raise SystemExit(main())
