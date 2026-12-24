"""Hàng đợi tin ra trên CSDL thí điểm Postgres (F16 T039, contracts/outbound-queue.md, data-model.md mục 3).

Cùng giao diện với ``MemoryOutbox`` (``add``, ``items``, ``save``, ``due``) để ``OutboundWorker`` dùng được nguyên vẹn,
thêm ``add_all`` cho các tin của một lần chuyển trạng thái. Khác bản bộ nhớ: nhiều tiến trình gửi cùng dùng một bảng.

- ``due`` vừa chọn vừa giữ dòng trong MỘT câu lệnh: chọn dòng đến hạn bằng ``FOR UPDATE SKIP LOCKED`` rồi đổi sang
  ``dang_gui`` kèm giờ giữ ``claimed_at``. Hai tiến trình không bao giờ lấy cùng một dòng; dòng đang bị khóa thì bỏ qua,
  không chờ.
- Dòng ``dang_gui`` giữ quá ``CLAIM_LEASE`` là của một tiến trình đã dừng giữa lượt gửi: được lấy lại. Dòng đã ghi
  ``da_gui`` không bao giờ bị lấy lại. Còn một khe hở: tiến trình dừng sau khi bộ nối nhận tin mà trước khi ghi
  ``da_gui`` thì tin đó được gửi lại một lần. Bộ nối nhận cả khóa chống gửi trùng, nên bộ nối thật (F30) bỏ được lần lặp.
- Thứ tự lấy: hạng hiện tại của sự vụ (``ranks``, do tiến trình gửi đọc từ kho sự vụ) rồi thứ tự vào hàng ``seq``.
- So giờ theo đồng hồ của ứng dụng truyền vào (giờ kịch bản khi phát lại), không theo ``now()`` của CSDL. Đồng hồ bị
  chỉnh lùi thì dòng hẹn thử lại hay dòng đang giữ không nằm chờ theo giờ cũ.
- Cột ``item`` là bản đầy đủ của dòng và là nguồn khi đọc; các cột còn lại để lọc và để bàn trực truy vấn. Không cột nào
  chứa số điện thoại thô: tin chỉ mang khóa liên lạc.

Giới hạn hiện nay: kho sự vụ còn ở SQLite hoặc bộ nhớ, nên tin chưa vào hàng trong cùng giao dịch với lần đổi trạng thái
của sự vụ. ``add_all`` ghi mọi tin của một lần chuyển trong một giao dịch; khi kho sự vụ chuyển sang Postgres (F27), hai
việc dùng chung kết nối và giao dịch này.

Trình điều khiển ``pg8000`` (BSD-3-Clause) ở nhóm phụ thuộc tùy chọn ``pilot``, như kho nhật ký thí điểm.
"""

from __future__ import annotations

import contextlib
import json
from collections.abc import Callable, Collection, Iterable, Mapping
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, TypeVar

from cuunan.comms.outbound import (
    BACKOFF,
    LAST_RANK,
    REPLACEABLE,
    REPLACES,
    SET_ASIDE,
    SET_ASIDE_AFTER,
    OutboundItem,
)
from cuunan.comms.send_rate import MAX_PAUSE_S
from cuunan.comms.templates import CATALOGUE
from cuunan.domain.enums import Channel
from cuunan.store.ledger_pg import _connect, _dropped

if TYPE_CHECKING:
    import pg8000.native  # pyright: ignore[reportMissingImports]  # tùy chọn: uv sync --extra pilot

# Một lượt gửi của tiến trình gửi mất vài giây (bộ nối có hạn chờ riêng); quá hạn này mà dòng vẫn "đang gửi" thì tiến
# trình giữ nó coi như đã dừng.
CLAIM_LEASE = timedelta(minutes=2)
DEFAULT_BATCH = 100
_SKEW_S = 2  # hai tiến trình gửi ở hai máy lệch giờ chừng này thì chưa coi là đồng hồ bị chỉnh lùi

# Quãng chờ dài nhất đã hẹn cho lần thử tới của một dòng, cùng luật với ``comms.outbound._wait_promised``.
_PROMISED = (
    "CASE WHEN COALESCE(CAST(item->>'refused' AS integer), 0) >= "
    + f"{SET_ASIDE_AFTER} THEN interval '{MAX_PAUSE_S + SET_ASIDE.total_seconds():.0f} seconds' "
    + " ".join(
        f"WHEN attempts = {n} THEN interval '{wait.total_seconds():.0f} seconds'"
        for n, wait in enumerate(BACKOFF, start=1)
    )
    + " ELSE interval '0 seconds' END"
)

# Còn chờ gửi, cùng luật với ``OutboundItem.waiting``.
_WAITING = "(status = 'cho_gui' OR (status = 'chua_gui_duoc' AND item->>'overdue' = 'true'))"

_INSERT = (
    "INSERT INTO cuunan.citizen_outbox (item_id, idempotency_key, incident_id, contact_ref, channel, template_id,"
    " template_version, body_vi, status, attempts, next_attempt_at, fallback_used, simulated, item)"
    " VALUES (:item_id, :idempotency_key, :incident_id, :contact_ref, CAST(:channel AS cuunan.channel), :template_id,"
    " :template_version, :body_vi, :status, :attempts, CAST(:next_attempt_at AS timestamptz), :fallback_used,"
    " :simulated, CAST(:item AS jsonb))"
    " ON CONFLICT (idempotency_key) DO NOTHING RETURNING item_id"
)
_UPDATE = (
    "UPDATE cuunan.citizen_outbox SET contact_ref = :contact_ref, channel = CAST(:channel AS cuunan.channel),"
    " template_id = :template_id, template_version = :template_version, body_vi = :body_vi, status = :status,"
    " attempts = :attempts, next_attempt_at = CAST(:next_attempt_at AS timestamptz),"
    " claimed_at = CASE WHEN :status = 'dang_gui' THEN claimed_at END, fallback_used = :fallback_used,"
    " simulated = :simulated, item = CAST(:item AS jsonb)"
    " WHERE item_id = :item_id"
)
# Phần ghép vào câu lệnh chỉ là hằng số ở trên; mọi giá trị đi qua tham số.
_CLAIM = (
    "UPDATE cuunan.citizen_outbox AS o SET status = 'dang_gui', claimed_at = CAST(:now AS timestamptz),"  # noqa: S608
    " item = jsonb_set(o.item, '{status}', '\"dang_gui\"')"
    " WHERE o.item_id IN ("
    "   SELECT item_id FROM cuunan.citizen_outbox"
    "   WHERE channel::text = ANY(CAST(:channels AS text[]))"
    f"     AND (({_WAITING} AND (next_attempt_at <= CAST(:now AS timestamptz)"
    f"            OR next_attempt_at > CAST(:now AS timestamptz) + interval '{_SKEW_S} seconds' + {_PROMISED}))"
    "          OR (status = 'dang_gui' AND (claimed_at IS NULL OR claimed_at <= CAST(:stale AS timestamptz)"
    "            OR claimed_at > CAST(:ahead AS timestamptz))))"
    "   ORDER BY COALESCE(CAST(CAST(:ranks AS jsonb)->>incident_id AS integer), CAST(:last_rank AS integer)), seq"
    "   LIMIT :batch"
    "   FOR UPDATE SKIP LOCKED)"
    " RETURNING o.seq, o.item"
)
# Cùng luật với ``comms.outbound._replaces``.
_NEWER = (
    "SELECT n.item FROM cuunan.citizen_outbox AS n JOIN cuunan.citizen_outbox AS o ON n.seq > o.seq"
    " AND n.incident_id = o.incident_id AND n.contact_ref = o.contact_ref"
    " WHERE o.item_id = :item_id AND o.template_id = ANY(CAST(:replaceable AS text[]))"
    " AND n.template_id = ANY(CAST(:replaces AS text[])) AND n.channel::text NOT IN ('replay', 'ra_soat')"
    " AND (n.status = 'da_gui' OR ((n.status IN ('cho_gui', 'dang_gui')"
    "   OR (n.status = 'chua_gui_duoc' AND n.item->>'overdue' = 'true'))"
    " AND n.channel::text = ANY(CAST(:channels AS text[]))))"
    " ORDER BY n.seq DESC LIMIT 1"
)
_MARK_OVERDUE = (
    "UPDATE cuunan.citizen_outbox SET status = 'chua_gui_duoc',"
    ' item = item || \'{"status": "chua_gui_duoc", "overdue": true}\'::jsonb'
    " WHERE status = 'cho_gui' AND CAST(item->>'queued_at' AS timestamptz) <= CAST(:before AS timestamptz)"
    " AND incident_id = ANY(CAST(:incidents AS text[])) AND channel::text = ANY(CAST(:channels AS text[]))"
    " AND channel::text NOT IN ('replay', 'ra_soat') RETURNING seq, item"
)
_SELECT = "SELECT item FROM cuunan.citizen_outbox ORDER BY seq"

T = TypeVar("T")


def _params(item: OutboundItem) -> dict[str, Any]:
    msg = item.message
    template = CATALOGUE.get(msg.template_id)
    return {
        "item_id": item.item_id,
        "idempotency_key": item.idempotency_key,
        "incident_id": item.incident_id,
        "contact_ref": msg.contact_ref,
        "channel": msg.channel.value,
        "template_id": msg.template_id,
        "template_version": template.version if template is not None else None,
        "body_vi": msg.body_vi,
        "status": item.status,
        "attempts": item.attempts,
        "next_attempt_at": item.next_attempt_at.isoformat(),
        "fallback_used": item.fallback_used,
        "simulated": item.simulated,
        "item": item.model_dump_json(),
    }


def _item(raw: Any) -> OutboundItem:
    # jsonb về dạng đối tượng Python; đọc lại qua JSON để mô hình chặt (CitizenMessage) nhận chuỗi của enum và giờ.
    return OutboundItem.model_validate_json(raw if isinstance(raw, str) else json.dumps(raw))


class PgOutbox:
    """Một kết nối cho một tiến trình gửi; ``OutboundWorker`` gọi dưới khóa của nó. ``url`` có mật khẩu: không ghi ra
    nhật ký hay thông báo lỗi. Kết nối đứt giữa hai câu lệnh thì nối lại một lần rồi chạy lại câu lệnh đó."""

    def __init__(self, url: str, *, batch: int = DEFAULT_BATCH, timeout: float = 10.0) -> None:
        if batch < 1:
            raise ValueError("batch phải ≥ 1")
        self._url, self._timeout, self._batch = url, timeout, batch
        self._closed = False
        self._con: pg8000.native.Connection | None = _connect(url, timeout)

    @property
    def con(self) -> pg8000.native.Connection:
        if self._con is None or self._closed:
            raise RuntimeError("hàng đợi tin ra đã đóng")
        return self._con

    def _call(self, fn: Callable[[pg8000.native.Connection], T]) -> T:
        try:
            return fn(self.con)
        except _dropped():
            if self._closed:
                raise
            old, self._con = self._con, None
            if old is not None:
                with contextlib.suppress(Exception):
                    old.close()
            self._con = _connect(self._url, self._timeout)
            return fn(self.con)

    def add(self, item: OutboundItem) -> bool:
        """Thêm một dòng; khóa chống gửi trùng đã có thì không thêm và trả ``False``."""
        return bool(self._call(lambda c: c.run(_INSERT, **_params(item))))

    def add_all(self, items: Iterable[OutboundItem]) -> int:
        """Thêm các tin của một lần chuyển trạng thái trong một giao dịch: một dòng hỏng thì không dòng nào được ghi.
        Trả số dòng mới (dòng trùng khóa chống gửi trùng bỏ qua)."""
        rows = [_params(item) for item in items]

        def write(con: pg8000.native.Connection) -> int:
            con.run("START TRANSACTION")
            try:
                added = sum(len(con.run(_INSERT, **row)) for row in rows)
            except BaseException:
                with contextlib.suppress(*_dropped()):
                    con.run("ROLLBACK")
                raise
            con.run("COMMIT")
            return added

        return write(
            self.con
        )  # không chạy lại sau khi đứt giữa giao dịch: không biết giao dịch đã xác nhận chưa

    def items(self) -> list[OutboundItem]:
        return [_item(row[0]) for row in self._call(lambda c: c.run(_SELECT))]

    def save(self, item: OutboundItem) -> None:
        self._call(lambda c: c.run(_UPDATE, **_params(item)))

    def due(
        self,
        now: datetime,
        channels: Collection[Channel],
        *,
        ranks: Mapping[str, int] | None = None,
        limit: int | None = None,
    ) -> list[OutboundItem]:
        """Giữ và trả các dòng đến hạn của các kênh có bộ nối, hạng nhỏ trước rồi cũ nhất trước: dòng ``cho_gui`` đã tới
        giờ thử, và dòng ``dang_gui`` mà tiến trình giữ nó đã quá hạn giữ."""
        if not channels:
            return []
        ranks = ranks or {}
        params = {
            "now": now.isoformat(),
            "stale": (now - CLAIM_LEASE).isoformat(),
            "ahead": (now + CLAIM_LEASE).isoformat(),  # giữ ở "tương lai": đồng hồ vừa bị chỉnh lùi
            "channels": sorted(c.value for c in channels),
            "ranks": json.dumps(ranks),
            "last_rank": LAST_RANK,
            "batch": self._batch if limit is None else min(limit, self._batch),
        }
        rows = self._call(lambda c: c.run(_CLAIM, **params))
        claimed = [(seq, _item(raw)) for seq, raw in rows]
        claimed.sort(key=lambda row: (ranks.get(row[1].incident_id or "", LAST_RANK), row[0]))
        return [item for _, item in claimed]

    def newer_status(self, item: OutboundItem, channels: Collection[Channel]) -> OutboundItem | None:
        """Như ``MemoryOutbox.newer_status``; so theo thứ tự vào hàng ``seq``."""
        params = {
            "item_id": item.item_id,
            "replaceable": sorted(REPLACEABLE),
            "replaces": sorted(REPLACES),
            "channels": sorted(c.value for c in channels),
        }
        rows = self._call(lambda c: c.run(_NEWER, **params))
        return _item(rows[0][0]) if rows else None

    def mark_overdue(
        self, before: datetime, incidents: Collection[str], channels: Collection[Channel]
    ) -> list[OutboundItem]:
        """Như ``MemoryOutbox.mark_overdue``, trong một câu lệnh: hai tiến trình gửi không báo cùng một tin hai lần."""
        if not incidents or not channels:
            return []
        params = {
            "before": before.isoformat(),
            "incidents": sorted(incidents),
            "channels": sorted(c.value for c in channels),
        }
        rows = self._call(lambda c: c.run(_MARK_OVERDUE, **params))
        return [_item(raw) for _, raw in sorted(rows, key=lambda row: row[0])]

    def close(self) -> None:
        self._closed = True
        if self._con is None:
            return
        try:
            self._con.close()
        finally:
            self._con = None
