"""Kho dữ liệu trong bộ nhớ: bản mặc định cho kiểm thử và phát lại, và là giao diện kho của ADR-0005.

Bản bền một tệp (``store/sqlite.py``, F03 T017) kế thừa lớp này nên có đúng các bảng và hàm dưới đây; bộ kiểm thử hợp đồng
``tests/store/test_store_contract.py`` chạy trên cả hai. Postgres + PostGIS + pgvector dành cho thí điểm
(``infra/db/schema.sql``).
"""

from __future__ import annotations

import secrets
import threading
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar

from cuunan.cards.builder import TaskCard
from cuunan.comms.outbound import MemoryOutbox
from cuunan.domain.models import (
    CitizenMessage,
    DataSubjectRequest,
    DispatchPlan,
    Incident,
    NeedsReviewItem,
    PendingPolicyAction,
    RawMessage,
    RereadFlag,
    SitRep,
    Team,
    Transcript,
)

if TYPE_CHECKING:
    from cuunan.comms.replies import CitizenReply, LastSeen
    from cuunan.dispatch.routes import RouteGeometry


def new_boot_id() -> str:
    """Mã thế hệ dữ liệu: đổi khi tiến trình khởi động lại và khi làm mới dữ liệu demo."""
    return secrets.token_hex(8)


@dataclass(frozen=True, slots=True)
class Event:
    seq: int
    kind: str  # incident.upserted | plan.proposed | plan.decided | outbox | alert | replay
    at: datetime
    data: dict[str, Any]


@dataclass(frozen=True, slots=True)
class StreamBatch:
    """Phần luồng sự kiện cho một client SSE (hợp đồng C1)."""

    boot_id: str
    last_seq: int
    reset: bool  # vị trí của client không thuộc thế hệ này: client bỏ dữ liệu đang giữ, đọc lại từ 0
    events: list[Event]


@dataclass
class MemoryStore:
    durable: ClassVar[bool] = False  # dữ liệu còn sau khi tiến trình tắt
    messages: dict[str, RawMessage] = field(default_factory=dict)
    msg_to_incident: dict[str, str] = field(default_factory=dict)
    incidents: dict[str, Incident] = field(default_factory=dict)
    teams: dict[str, Team] = field(default_factory=dict)
    plans: dict[str, DispatchPlan] = field(default_factory=dict)
    # F23 (research.md R5): hình học tuyến theo phương án; chỉ ở bộ nhớ, không vào nhật ký hay tệp trạng thái
    routes: dict[str, list[RouteGeometry]] = field(default_factory=dict)
    pending: dict[str, PendingPolicyAction] = field(default_factory=dict)  # hàng chờ HOI_NGUOI (F18 T043)
    needs_review: dict[str, NeedsReviewItem] = field(default_factory=dict)  # hàng "Cần người xem" (F03 T007)
    reports: dict[str, SitRep] = field(default_factory=dict)  # báo cáo nhanh: nháp và bản đã duyệt (F17 T012)
    # F32: đợt điểm danh theo mã đợt (CheckInRound). Ở kho để bộ nạp ngữ cảnh của POL-012 đọc người duyệt từ đây.
    checkin_rounds: dict[str, Any] = field(default_factory=dict)
    # F36: thẻ gửi bàn 113 mô phỏng (PartnerHandoff). Ở kho để bộ nạp ngữ cảnh của POL-019 đọc nội dung và người duyệt.
    partner_handoffs: dict[str, Any] = field(default_factory=dict)
    cards: dict[str, TaskCard] = field(default_factory=dict)
    active_card_ids: dict[str, str] = field(default_factory=dict)
    tickets: dict[str, str] = field(default_factory=dict)  # ticket_code → incident_id
    outbox: list[CitizenMessage] = field(default_factory=list)
    # F16 T038: trạng thái gửi của từng tin trong hộp thư đi (một dòng mỗi tin, khóa chống gửi trùng)
    outbound: MemoryOutbox = field(default_factory=MemoryOutbox)
    citizen_replies: dict[str, CitizenReply] = field(default_factory=dict)
    # F16 T047: "lần cuối thấy" theo sự vụ (bảng incident_last_seen), một dòng mỗi sự vụ
    last_seen: dict[str, LastSeen] = field(default_factory=dict)
    # F28 T073: phản ánh của người có dữ liệu bị xử lý (contracts/kenh-phan-anh.md mục 2)
    data_requests: dict[str, DataSubjectRequest] = field(default_factory=dict)
    # F20: bản phiên âm của tin thoại và cờ "đọc lại" theo msg_id; bản ghi cuộc gọi dạng chữ có cờ mà không có phiên âm
    transcripts: dict[str, Transcript] = field(default_factory=dict)
    reread_flags: dict[str, list[RereadFlag]] = field(default_factory=dict)
    alerts_sent: set[str] = field(default_factory=set)
    # F05 T012 (AC-F05-02, AC-F05-05): (kênh, khóa idempotency) → (msg_id của lần nhận đầu, băm nội dung của nó); kết
    # quả của lần đó theo msg_id, để lần lặp trả lại đúng mã phiếu. Khóa gồm cả kênh: cùng update_id ở hai kênh là
    # hai tin. Băm nội dung: trùng khóa mà khác nội dung thì không phải tin lặp.
    idempotency: dict[tuple[str, str], tuple[str, str]] = field(default_factory=dict)
    ingest_results: dict[str, Any] = field(default_factory=dict)  # msg_id → IngestResult
    boot_id: str = field(default_factory=new_boot_id)
    _events: deque[Event] = field(default_factory=lambda: deque(maxlen=5000))
    _seq: int = 0
    _floor: int = 0  # seq cuối của thế hệ trước; mọi sự kiện của thế hệ này có seq lớn hơn
    # Bộ đệm sự kiện có khóa riêng: luồng SSE không phải chờ khóa kho, vốn có thể bị giữ suốt một lời gọi LLM.
    # Thứ tự khóa luôn là ``lock`` rồi mới tới ``_events_lock``.
    _events_lock: threading.Lock = field(default_factory=threading.Lock)
    lock: threading.RLock = field(default_factory=threading.RLock)
    restored: bool = False  # kho bền vừa mở có dữ liệu của phiên trước
    write_ok: bool = True  # lần ghi xuống đĩa gần nhất thành công (kho bộ nhớ: luôn đúng)

    def attach(
        self,
        name: str,
        kind: Any,
        live: Callable[[], Mapping[Any, Any]],
        restore: Callable[[dict[Any, Any]], object],
        *,
        mutable: bool = False,
        pair: bool = False,
    ) -> None:
        """Đăng ký một phần trạng thái phiên nằm ngoài các bảng của kho, để kho bền lưu nó cùng giao dịch.

        ``live`` trả ánh xạ đang dùng; ``restore`` nhận các dòng của phiên trước, chỉ được gọi khi có. ``kind`` là kiểu
        của giá trị (Pydantic đọc được), ``mutable``: giá trị bị sửa tại chỗ, ``pair``: khóa là cặp chuỗi. Kho bộ nhớ
        không giữ gì qua lần khởi động nên bỏ qua.
        """

    def peek(self, name: str) -> dict[str, Any]:
        """Dòng đã lưu của một phần chưa đăng ký, dạng JSON thô. Kho bộ nhớ: không có."""
        return {}

    def commit(self) -> None:
        """Ghi mọi thay đổi xuống đĩa. Kho bền tự gọi khi nhả khóa kho; kho bộ nhớ không làm gì."""

    def close(self, *, commit: bool = True) -> None:
        """Đóng kho. Dữ liệu trong bộ nhớ vẫn đọc được."""

    def emit(self, kind: str, at: datetime, data: dict[str, Any]) -> Event:
        with self._events_lock:
            self._seq += 1
            ev = Event(self._seq, kind, at, data)
            self._events.append(ev)
            return ev

    def drop_place_words(self, incident_id: str) -> None:
        """Hết hạn giữ nội dung tin (F28): tên thôn và câu tả điểm rời khỏi các sự kiện còn trong bộ đệm."""
        with self._events_lock:
            for at, ev in enumerate(self._events):
                place = ev.data.get("location")
                if ev.data.get("incident_id") != incident_id or not isinstance(place, dict):
                    continue
                data = {**ev.data, "location": {**place, "hamlet": None, "place_note_vi": None}}
                self._events[at] = Event(ev.seq, ev.kind, ev.at, data)

    def events_since(self, seq: int) -> list[Event]:
        with self._events_lock:
            return [e for e in self._events if e.seq > seq]

    def stream(self, since: int, boot_id: str | None = None) -> StreamBatch:
        """Sự kiện sau vị trí ``since`` của một client đã đọc tới thế hệ ``boot_id`` (``None``: không rõ).

        Client phải làm lại từ đầu (``reset``) khi: nó đọc từ thế hệ khác; ``since`` lớn hơn mọi seq đã phát (tiến
        trình đã khởi động lại và đếm lại từ 1); ``since`` thuộc thế hệ trước lần làm mới gần nhất; hoặc sự kiện
        ngay sau ``since`` đã rơi khỏi bộ đệm. ``since=0`` là client chưa có gì nên không cần làm lại.
        """
        with self._events_lock:
            oldest = self._events[0].seq if self._events else self._seq + 1
            reset = (
                (boot_id is not None and boot_id != self.boot_id)
                or since > self._seq
                or 0 < since <= self._floor
                or 0 < since < oldest - 1
            )
            after = 0 if reset else since
            return StreamBatch(self.boot_id, self._seq, reset, [e for e in self._events if e.seq > after])

    def reset(self, boot_id: str | None = None) -> str:
        """Xóa dữ liệu vận hành và mở thế hệ dữ liệu mới; trả ``boot_id`` mới (hợp đồng C4).

        Đội cũng bị xóa: bên gọi nạp lại từ dữ liệu tham chiếu. Seq không quay về 0, nên client còn giữ vị trí của
        thế hệ trước luôn được báo ``stream.reset``.
        """
        with self.lock:
            for table in (
                self.messages,
                self.msg_to_incident,
                self.incidents,
                self.teams,
                self.plans,
                self.routes,
                self.pending,
                self.checkin_rounds,
                self.partner_handoffs,
                self.needs_review,
                self.reports,
                self.cards,
                self.active_card_ids,
                self.tickets,
                self.idempotency,
                self.ingest_results,
                self.citizen_replies,
                self.last_seen,
                self.data_requests,
                self.transcripts,
                self.reread_flags,
            ):
                table.clear()
            self.outbox.clear()
            self.outbound.clear()
            self.alerts_sent.clear()
            with self._events_lock:
                self._events.clear()
                self._floor = self._seq
                self.boot_id = boot_id or new_boot_id()
                return self.boot_id

    def compact(self) -> None:
        """Lần ghi tới không để bản cũ của dòng vừa xóa nằm lại trên đĩa. Kho bộ nhớ không làm gì."""

    @property
    def last_seq(self) -> int:
        return self._seq

    def open_incidents(self) -> list[Incident]:
        return [i for i in self.incidents.values() if i.state.value not in {"RESOLVED"}]
