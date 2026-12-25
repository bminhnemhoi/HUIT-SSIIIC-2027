"""``cuunan-retention``: xóa dữ liệu theo hạn lưu trên thư mục trạng thái của một máy chủ ĐÃ TẮT.

Mặc định chỉ chạy thử: in số mục tới hạn theo loại, không xóa và không ghi nhật ký. ``--apply --by <mã người quản trị>``
mới xóa, và để lại đúng một bản ghi ``RETENTION:PURGED``. Máy chủ đang chạy thì giữ tệp kho, và lệnh này báo dùng
``GET /api/retention``, ``POST /api/retention/apply``. Không có lịch tự chạy: người quản trị chạy lệnh theo định kỳ.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime

from cuunan.auth.accounts import AccountBook
from cuunan.config import Settings, get_settings
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.extraction.image_models import ImageAttachment
from cuunan.ledger import DecisionLedger
from cuunan.ledger.ledger import LedgerIntegrityError
from cuunan.nlp.normalize import looks_like_phone
from cuunan.service.durable import StateMismatchError
from cuunan.service.retention import Holdings, Plan, plan_of
from cuunan.stdio import vietnamese_output
from cuunan.store import STORE_FILE, VAULT_FILE, open_store, open_vault
from cuunan.store.audio import AudioVault
from cuunan.store.sqlite import StoreError

LABELS_VI = {
    "messages": "Tin gốc (nội dung, địa chỉ, vị trí kèm tin)",
    "incidents": "Sự vụ còn bản chép chữ địa chỉ của tin",
    "images": "Tệp ảnh kèm tin",
    "audio": "Âm thanh tin thoại",
    "contacts": "Khóa trong kho dữ liệu cá nhân",
    "data_requests": "Phản ánh về dữ liệu cá nhân",
    "ledger_archives": "Chuỗi nhật ký đã cất",
}
NOTES_VI = {
    "messages_without_incident": "tin chưa thành sự vụ, được giữ",
    "live_ledger_entries": "bản ghi quá 12 tháng trong chuỗi nhật ký đang dùng, không bao giờ bị cắt",
    "unlinked_contacts": "khóa không gắn với tin nào, giữ tới khi không còn tin hay phản ánh nào chưa tới hạn",
    "unlinked_images": "tệp ảnh trong kho ảnh không thuộc tin nào của phiên này, phải tự quyết định xóa",
    "archived_sessions": "phiên cũ trong archive/ quá 30 ngày, còn nguyên tin gốc, phải tự quyết định xóa",
    "unreadable_archives": "tệp nhật ký đã cất không đọc được giờ, được giữ",
}


@contextmanager
def holdings_on_disk(s: Settings, clock: Callable[[], datetime]) -> Iterator[Holdings]:
    """Đọc thư mục trạng thái mà không dựng bàn trực và không ghi gì: đóng kho theo kiểu không lưu."""
    durable = s.store_backend == "sqlite"
    store = open_store(s)
    try:
        rows = {name: store.peek(name).values() for name in _CONTACT_PARTS}
        contacts = [_contact(row) for part in rows.values() for row in part]
        saved_clock = store.peek("session").get("clock")  # giờ kịch bản, khi phiên đang theo trình phát lại
        vault_refs: list[str] = []
        if durable and (s.state_dir / VAULT_FILE).exists():
            vault = open_vault(s)
            vault_refs = vault.refs()
            vault.close()
        audio_dir = s.state_dir / "audio"
        chain = s.state_dir / "ledger.sqlite3"
        ledger = DecisionLedger(chain) if s.persist_ledger and chain.exists() else None
        try:
            yield Holdings(
                now=datetime.fromisoformat(saved_clock) if saved_clock else clock(),
                store=store,
                images={
                    k: ImageAttachment.model_validate(v) for k, v in store.peek("image_attachments").items()
                },
                text_contacts=store.peek("text_contacts"),
                other_contacts=frozenset(c for c in contacts if c),
                vault_refs=frozenset(vault_refs),
                audio=AudioVault(audio_dir if durable and audio_dir.is_dir() else None),
                media_dir=s.media_dir,
                ledger=ledger if ledger is not None else (),
                state_dir=s.state_dir,
                late_notes=frozenset(
                    r["incident_id"] for r in store.peek("team_late_reports").values() if r["note"]
                ),
            )
        finally:
            if ledger is not None:
                ledger.close()
    finally:
        store.close(commit=False)


# Phần của kho giữ khóa liên lạc ngoài tin và sự vụ, như ``RetentionService._holdings`` đọc ở bàn trực đang chạy
_CONTACT_PARTS = ("households", "checkin_targets", "checkin_outbox", "checkin_schedule")


def _contact(row: dict) -> str | None:
    return row["message"]["contact_ref"] if "message" in row else row.get("contact_ref")


def _print(plan: Plan) -> None:
    for name, count in plan.counts.as_dict().items():
        print(f"  {LABELS_VI[name]}: {count}")
    for name, text in NOTES_VI.items():
        if count := getattr(plan.notes, name):
            print(f"  Lưu ý: {count} {text}")


def _by_problem(s: Settings, by: str) -> str | None:
    """Vì sao ``--by`` không đứng tên lần xóa được; ``None`` khi được. Nhật ký không xóa được, nên không nhận họ tên hay số
    điện thoại, và không gán vai quản trị cho người mà sổ tài khoản nói là không có vai đó."""
    if re.fullmatch(r"[a-z0-9-]{3,64}", by) is None or looks_like_phone(by):
        return "--by cần mã người dùng (chữ thường không dấu, số, gạch ngang), không phải họ tên hay số điện thoại"
    if s.auth_mode == "login":
        account = AccountBook.load(s.accounts_file()).get(by)
        if account is None or account.disabled or Role.QUAN_TRI not in account.roles:
            return f"--by {by}: không phải tài khoản quản trị đang dùng được"
    return None


def main(
    argv: list[str] | None = None,
    *,
    settings: Settings | None = None,
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> int:
    vietnamese_output()
    parser = argparse.ArgumentParser(
        prog="cuunan-retention",
        description="Xóa dữ liệu theo hạn lưu (docs/minh-bach/chinh-sach-luu-giu.md). Mặc định chỉ chạy thử.",
    )
    parser.add_argument("--apply", action="store_true", help="xóa thật; không có cờ này thì chỉ đếm")
    parser.add_argument("--by", help="mã người quản trị chạy lệnh; nhật ký ghi tên này")
    args = parser.parse_args(argv)
    if args.apply and not (args.by or "").strip():
        parser.error("--apply cần --by <mã người quản trị>")
    s = settings or get_settings()
    if s.store_backend != "sqlite":
        # Dữ liệu chỉ nằm trong máy chủ đang chạy. Mở bàn trực thứ hai thì nó ghi vào cùng tệp nhật ký và làm đứt chuỗi
        # của máy chủ đó, vì kho bộ nhớ không khóa tệp nào.
        print(
            "CUUNAN_STORE_BACKEND là memory: không có kho nào trên đĩa để xét hạn, không xóa gì. Máy chủ đang chạy thì dùng "
            "GET /api/retention và POST /api/retention/apply.",
            file=sys.stderr,
        )
        return 1
    if not (s.state_dir / STORE_FILE).exists():
        print(f"Không có {STORE_FILE} trong {s.state_dir}: chưa có dữ liệu nào để xét hạn, không xóa gì.")
        return 0
    if args.apply and (problem := _by_problem(s, args.by.strip())) is not None:
        print(f"{problem}. Không xóa gì.", file=sys.stderr)
        return 1
    try:
        if not args.apply:
            with holdings_on_disk(s, clock) as held:
                plan = plan_of(held)
            print(f"Chạy thử theo giờ {plan.at.isoformat(timespec='minutes')}, chưa xóa gì. Tới hạn xóa:")
            _print(plan)
            return 0
        from cuunan.service import CommandCenter

        center = CommandCenter(s, use_configured_client=False, clock=clock)
        try:
            plan, left = center.retention.apply(Actor(ActorKind.HUMAN, args.by.strip(), Role.QUAN_TRI))
            saved = center.store.write_ok
        finally:
            center.close()
    except StoreError as exc:
        print(
            f"{exc}. Máy chủ đang chạy thì dùng GET /api/retention và POST /api/retention/apply.",
            file=sys.stderr,
        )
        return 1
    except StateMismatchError as exc:
        print(f"{exc}. Lần này không xóa gì.", file=sys.stderr)
        return 1
    except LedgerIntegrityError as exc:
        print(f"Chuỗi nhật ký không kiểm được nên không xóa gì: {exc}", file=sys.stderr)
        return 1
    if not saved:
        print(
            "Kho chưa ghi được xuống đĩa (đĩa đầy hoặc tệp bị khóa): chữ của tin và phản ánh vẫn còn trên đĩa. "
            "Kiểm tra ổ đĩa rồi chạy lại lệnh này. Các mục tới hạn của lần này:",
            file=sys.stderr,
        )
        _print(plan)
        return 1
    print(f"Đã xóa theo giờ {plan.at.isoformat(timespec='minutes')}:")
    _print(plan)
    if left:
        print(f"Còn {left} tệp chưa xóa được. Chạy lại lệnh này để xóa nốt.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
