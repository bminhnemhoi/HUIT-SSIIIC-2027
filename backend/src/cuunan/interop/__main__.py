"""Diễn lại một lần chuyển việc an ninh sang bàn 113 MÔ PHỎNG, không cần mạng, không đụng dữ liệu đang chạy.

Chạy từ ``backend/``: ``uv run python -m cuunan.interop``. Thêm ``--schema`` để ghi lại lược đồ công bố của thẻ.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from cuunan.auth.permissions import RoleDeniedError
from cuunan.config import REPO_ROOT, LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.interop.handoff import published_schema
from cuunan.interop.models import HandoffKind, HandoffOut
from cuunan.interop.sim import SimulatedDesk113
from cuunan.policy import PolicyViolationError
from cuunan.service import CommandCenter
from cuunan.store.media import VN_TZ

SCHEMA_PATH = REPO_ROOT / "docs" / "lien-thong" / "handoff-v1.schema.json"
DUTY = Actor(ActorKind.HUMAN, "truc-xa-dien-tap", Role.TRUC_XA)
COMMANDER = Actor(ActorKind.HUMAN, "chi-huy-dien-tap", Role.CHI_HUY)
REPORTS = (
    "Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, gọi 0900000123",
    "Có đám đánh nhau ở điểm sơ tán xã Sơn Thành huyện Tây Hòa Phú Yên, gọi 0900000124",
)


def demo(state_dir: Path) -> None:
    now = [datetime(2025, 11, 19, 21, 0, tzinfo=VN_TZ)]
    settings = Settings(
        _env_file=None,  # pyright: ignore[reportCallIssue]  (không đọc .env)
        mode=OperatingMode.OFFLINE,
        llm_provider=LlmProvider.NONE,
        store_backend="memory",
        checkpoint_backend="memory",
        state_dir=state_dir,
        media_dir=state_dir / "media",
    )
    center = CommandCenter(settings, use_configured_client=False, clock=lambda: now[0])
    svc, desk = center.interop, center.interop.desk
    assert isinstance(desk, SimulatedDesk113)
    theft, fight = (str(center.ingest(text, Channel.WEB).incident_id) for text in REPORTS)

    print("1. Cán bộ trực xem trước thẻ gửi bàn 113 mô phỏng. Đúng các trường này rời bàn trực:")
    for field in svc.preview(theft, HandoffKind.TROM_CUOP, DUTY).fields:
        print(f"     {field.label_vi}: {field.value_vi}")
    print("2. Việc không thuộc 113:", svc.preview(theft, HandoffKind.SAP_NHA, DUTY).refusal_vi)
    try:
        svc.propose(theft, HandoffKind.TROM_CUOP, DUTY, "real")
    except PolicyViolationError as exc:
        print("3. Xin kết nối thật:", exc)

    card = svc.propose(theft, HandoffKind.TROM_CUOP, DUTY)[0]
    svc.pump()
    print(f"4. Đã đề xuất. {card.state_vi}. Bàn mô phỏng đang có {len(desk.book)} thẻ.")
    try:
        center.decide_pending(str(card.action_id), True, "tự duyệt", DUTY)
    except RoleDeniedError as exc:
        print("5. Cán bộ trực thử tự duyệt:", exc)
    _approve(center, card)
    sent = svc.card(card.handoff_id, DUTY)
    print(f"6. Người chỉ huy duyệt. {sent.state_vi}, mã {sent.acceptance_code}. {sent.call_hint_vi}.")
    for _ in range(3):
        now[0] += timedelta(minutes=2)
        svc.pump()
    for status in svc.card(card.handoff_id, DUTY).statuses:
        print(f"     {status.at:%H:%M:%S} {status.status_vi} ({status.source_vi})")
    print("   Trạng thái và mức của sự vụ không đổi:", center.incident(theft).state.value)

    desk.mode = "mat_ket_noi"
    lost = svc.propose(fight, HandoffKind.DANH_NHAU, DUTY)[0]
    _approve(center, lost)
    while svc.card(lost.handoff_id, DUTY).state == "dang_gui":
        now[0] += timedelta(minutes=1)
        svc.pump()
    failed = svc.card(lost.handoff_id, DUTY)
    print(f"7. Bàn mô phỏng mất kết nối, thử {failed.attempts} lần: {failed.call_hint_vi}.")


def _approve(center: CommandCenter, card: HandoffOut) -> None:
    center.decide_pending(str(card.action_id), True, "đã gọi 113", COMMANDER)
    center.interop.pump()


def main(argv: list[str] | None = None) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # pyright: ignore[reportAttributeAccessIssue]
    parser = argparse.ArgumentParser(prog="python -m cuunan.interop", description=__doc__)
    parser.add_argument("--schema", action="store_true", help="ghi lại lược đồ công bố của thẻ rồi thoát")
    if parser.parse_args(argv).schema:
        SCHEMA_PATH.parent.mkdir(parents=True, exist_ok=True)
        text = json.dumps(published_schema(), ensure_ascii=False, indent=2) + "\n"
        SCHEMA_PATH.write_text(text, encoding="utf-8", newline="\n")
        print(f"đã ghi {SCHEMA_PATH}")
        return
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        demo(Path(folder))


if __name__ == "__main__":
    main()
