"""Thời gian tới người nhận trách nhiệm (TTO), tính từ nhật ký quyết định (F24 AC-F24-20, F35 T067).

Dùng chung cho ``eval/tto.py`` (tệp nhật ký đã xuất) và báo cáo sau diễn tập (nhật ký đang chạy), nên hai nơi không thể
hiểu khác nhau về "nhận trách nhiệm". Chỉ dùng thư viện chuẩn và chỉ đọc đầu vào; bản ghi là ``DecisionLogEntry`` hoặc
``dict`` đọc từ JSONL.

**Nhận trách nhiệm** là một trong ba việc do NGƯỜI ký, mỗi việc nhận ra bằng đúng bản ghi mà sản phẩm viết:

* ``duyet``: quyết định ở bàn trực (giữ mức, đổi mức, bác bỏ): ``PRIORITY_OVERRIDE``, ``STATE:REVIEW->REJECTED``, và
  ``BLIND_REVEAL`` khi bật đánh giá độc lập. Giữ mức cũng ghi ``PRIORITY_OVERRIDE`` với ``from`` bằng ``to``.
* ``duyet_phuong_an``: chỉ huy duyệt giao đội: ``STATE:…->ASSIGNED`` của từng sự vụ. ``PLAN:DA_DUYET`` cùng lúc đó không
  gắn vào sự vụ nào nên không dùng.
* ``doi_nhan``: đội bấm Nhận: ``STATE:ASSIGNED->EN_ROUTE``.

Một lần gọi lại không phải là nhận trách nhiệm, kể cả khi nó đưa sự vụ sang trạng thái khác.

**Bắt đầu tính** từ ``MSG:RECEIVED`` sớm nhất trong các tin thuộc sự vụ lúc có người nhận. ``MSG:RECEIVED`` không mang mã
sự vụ (lúc đó chưa có), nên tin được nối qua các bản ghi sau nó: ``MERGE``, ``SPLIT``, ``MANUAL_MERGE``, và với sự vụ mới
là cặp liền nhau ``EXTRACT`` rồi ``STATE:RECEIVED->NORMALISED`` (cùng một lần giữ khóa kho).

**Không tính được**: khi phát lại bị tạm dừng hay tua giữa lúc tin tới và lúc có người nhận, đồng hồ kịch bản không còn
đo thời gian của người. Những sự vụ đó đếm riêng kèm lý do, không ra một con số sai.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

PRIORITIES = ("P1", "P2", "P3")
REVIEWED, PLAN_APPROVED, TEAM_ACCEPTED = "duyet", "duyet_phuong_an", "doi_nhan"
OWNERSHIP_KINDS = (REVIEWED, PLAN_APPROVED, TEAM_ACCEPTED)
# Đúng các hành động sản phẩm ghi (danh mục ở specs/002-decision-ledger/data-model.md mục 3)
_OWNERSHIP_ACTIONS = {
    "PRIORITY_OVERRIDE": REVIEWED,
    "BLIND_REVEAL": REVIEWED,
    "STATE:REVIEW->REJECTED": REVIEWED,
    "STATE:ASSIGNED->EN_ROUTE": TEAM_ACCEPTED,
}

PAUSED_VI = "buổi phát bị tạm dừng trong khoảng này"
SEEKED_VI = "buổi phát bị tua trong khoảng này"
CLOCK_BACK_VI = "giờ trong nhật ký đi lùi"


@dataclass(frozen=True, slots=True)
class Row:
    """Một bản ghi nhật ký đã đọc, chỉ gồm các trường cần cho việc chấm."""

    seq: int
    at: datetime
    actor_kind: str
    actor_id: str
    action: str
    incident_id: str | None
    payload: Mapping[str, Any]


@dataclass(frozen=True, slots=True)
class Ownership:
    kind: str  # một trong ``OWNERSHIP_KINDS``
    row: Row


@dataclass(slots=True)
class Case:
    """Một sự vụ nhìn từ nhật ký. ``messages`` là mã tin thuộc sự vụ ở cuối nhật ký, theo thứ tự nhận."""

    incident_id: str
    messages: list[str] = field(default_factory=list)
    level: str | None = None  # mức ở cuối nhật ký
    last_state: str | None = None  # trạng thái ở cuối nhật ký
    owner: Ownership | None = None
    level_at_owner: str | None = None  # mức ngay sau thao tác nhận trách nhiệm
    first: Row | None = None  # ``MSG:RECEIVED`` dùng làm mốc đầu; ``None`` khi sự vụ không xuất phát từ tin
    not_computable: str | None = None  # lý do không tính được TTO, dù đã có người nhận

    @property
    def tto_s(self) -> float | None:
        """TTO theo đồng hồ của nhật ký (giây). ``None`` khi chưa ai nhận hoặc không tính được."""
        if self.owner is None or self.first is None or self.not_computable is not None:
            return None
        return round((self.owner.row.at - self.first.at).total_seconds(), 3)


@dataclass(frozen=True, slots=True)
class LedgerCases:
    cases: dict[str, Case]  # sự vụ có tin ở cuối nhật ký, theo thứ tự xuất hiện
    message_incident: dict[str, str]  # mã tin → sự vụ ở cuối nhật ký
    received: dict[str, Row]  # mã tin → bản ghi ``MSG:RECEIVED``
    # Cặp tin → bản ghi gần nhất đặt chúng chung (``MERGE``, ``MANUAL_MERGE``) hoặc tách chúng ra (``SPLIT``)
    pair_changed_by: dict[frozenset[str], Row]
    absorbed_into: dict[str, str]  # sự vụ bị gộp tay → sự vụ giữ lại
    unlinked: list[str]  # tin nhận rồi mà nhật ký không cho biết thuộc sự vụ nào


def read_rows(entries: Iterable[Any]) -> list[Row]:
    """Đọc bản ghi của nhật ký, theo ``seq``. Dòng tóm tắt đầu tệp xuất (``kind: summary``) được bỏ qua."""
    out: list[Row] = []
    for e in entries:
        if isinstance(e, Mapping):
            if e.get("kind") == "summary" and "action" not in e:
                continue
            at = e["at"]
            out.append(
                Row(
                    int(e["seq"]),
                    at if isinstance(at, datetime) else datetime.fromisoformat(str(at)),
                    str(e["actor_kind"]),
                    str(e["actor_id"]),
                    str(e["action"]),
                    e.get("incident_id"),
                    e.get("payload") or {},
                )
            )
        else:
            out.append(
                Row(
                    e.seq,
                    e.at,
                    str(getattr(e.actor_kind, "value", e.actor_kind)),
                    e.actor_id,
                    e.action,
                    e.incident_id,
                    e.payload,
                )
            )
    return sorted(out, key=lambda r: r.seq)


def ownership_kind(row: Row) -> str | None:
    """Loại nhận trách nhiệm của một bản ghi; ``None`` khi bản ghi không phải nhận trách nhiệm."""
    if row.actor_kind != "human" or row.incident_id is None:
        return None
    if row.action.startswith("STATE:") and row.action.endswith("->ASSIGNED"):
        return PLAN_APPROVED
    return _OWNERSHIP_ACTIONS.get(row.action)


def _gaps(rows: Sequence[Row]) -> list[tuple[int, int, str]]:
    """Các đoạn (seq đầu, seq cuối, lý do) mà đồng hồ kịch bản không đo thời gian của người."""
    gaps: list[tuple[int, int, str]] = []
    injected: list[int] = []  # seq của các tin do trình phát tiêm (có mã tin kịch bản)
    paused_from: int | None = None
    for r in rows:
        if r.action == "MSG:RECEIVED" and r.payload.get("source_ref"):
            injected.append(r.seq)
        elif r.action == "REPLAY:TAM_DUNG":
            paused_from = r.seq
        elif r.action in {"REPLAY:CHAY_TIEP", "REPLAY:DUNG"} and paused_from is not None:
            gaps.append((paused_from, r.seq, PAUSED_VI))
            paused_from = None
        elif r.action == "REPLAY:TUA":
            n = int(r.payload.get("injected") or 0)  # bản ghi tua đứng SAU các tin đã tiêm bù
            gaps.append((injected[-n] if 0 < n <= len(injected) else r.seq, r.seq, SEEKED_VI))
    if paused_from is not None and rows:
        gaps.append((paused_from, rows[-1].seq, PAUSED_VI))
    return gaps


def read_cases(rows: Sequence[Row]) -> LedgerCases:
    """Dựng lại từng sự vụ từ nhật ký: tin nào thuộc về nó, mức nào, ai nhận đầu tiên và lúc nào."""
    received: dict[str, Row] = {}
    where: dict[str, str] = {}
    cases: dict[str, Case] = {}
    pairs: dict[frozenset[str], Row] = {}
    absorbed: dict[str, str] = {}

    def case(iid: str) -> Case:
        return cases.setdefault(iid, Case(iid))

    def put(msg_ids: Iterable[str], iid: str, by: Row, *, apart_from: str | None = None) -> None:
        """Chuyển các tin sang ``iid``. Tin trong cùng một lần chuyển vốn đã chung sự vụ, nên cặp của chúng không đổi."""
        moved = [m for m in msg_ids if m in received]  # yêu cầu kiểm tra hộ không xuất phát từ tin nào
        target = case(iid)
        others = [m for m in cases[apart_from].messages if m not in moved] if apart_from else target.messages
        pairs.update({frozenset((m, o)): by for m in moved for o in others})
        for m in moved:
            if (old := where.get(m)) is not None:
                cases[old].messages.remove(m)
            where[m] = iid
            target.messages.append(m)

    extracted: str | None = None  # tin của bản ghi EXTRACT đứng ngay trước
    for r in rows:
        p, iid = r.payload, r.incident_id
        if r.action == "MSG:RECEIVED":
            received[str(p["msg_id"])] = r
        elif r.action == "MERGE" and iid:
            put([str(p["msg_id"])], iid, r)
        elif r.action == "SPLIT" and iid:
            put([str(p["report_id"])], str(p["new_incident_id"]), r, apart_from=iid)
        elif r.action == "MANUAL_MERGE" and iid:
            put([str(m) for m in p["moved_report_ids"]], iid, r)
            absorbed[str(p["absorbed_incident_id"])] = iid
        elif r.action == "STATE:RECEIVED->NORMALISED" and iid and extracted is not None:
            put([extracted], iid, r)
        if iid:
            c = case(iid)
            level = {"TRIAGE": "category", "PRIORITY_OVERRIDE": "to", "BLIND_REVEAL": "final"}.get(r.action)
            if level is not None:
                c.level = str(p[level])
            if r.action.startswith("STATE:"):
                c.last_state = r.action.partition("->")[2]
            if c.owner is None and (kind := ownership_kind(r)) is not None:
                c.owner, c.level_at_owner = Ownership(kind, r), c.level
                c.first = min((received[m] for m in c.messages), key=lambda x: (x.at, x.seq), default=None)
        extracted = str(p["msg_id"]) if r.action == "EXTRACT" else None

    gaps = _gaps(rows)
    for c in cases.values():
        c.messages.sort(key=lambda m: received[m].seq)
        if c.owner is None:
            c.first = min((received[m] for m in c.messages), key=lambda x: (x.at, x.seq), default=None)
        elif c.first is not None:
            start, end = c.first.seq, c.owner.row.seq
            c.not_computable = next((why for a, b, why in gaps if a <= end and b >= start), None)
            if c.not_computable is None and c.owner.row.at < c.first.at:
                c.not_computable = CLOCK_BACK_VI
    return LedgerCases(
        cases={i: c for i, c in cases.items() if c.messages},
        message_incident=where,
        received=received,
        pair_changed_by=pairs,
        absorbed_into=absorbed,
        unlinked=[m for m in received if m not in where],
    )


def percentile(values: Sequence[float], q: float) -> float:
    """Phân vị nội suy tuyến tính, cùng cách tính với ``eval/metrics.py``."""
    xs = sorted(values)
    pos = (len(xs) - 1) * q
    low = math.floor(pos)
    high = min(low + 1, len(xs) - 1)
    return xs[low] + (xs[high] - xs[low]) * (pos - low)


def summary(values: Sequence[float]) -> dict[str, float | None]:
    """Trung vị và p90 (giây); ``None`` khi không có giá trị nào, không ghi số 0 như thể đã đo."""
    if not values:
        return {"median_s": None, "p90_s": None}
    return {"median_s": round(percentile(values, 0.5), 3), "p90_s": round(percentile(values, 0.9), 3)}


def time_to_ownership(
    cases: Iterable[Case],
    *,
    level_of: Mapping[str, str | None] | None = None,
    seconds_of: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """TTO chung và theo P1, P2, P3; sự vụ chưa ai nhận và sự vụ không tính được đếm riêng, không bị bỏ.

    ``level_of``: mức dùng để chia nhóm (báo cáo diễn tập dùng mức nhãn); mặc định là mức ở cuối nhật ký.
    ``seconds_of``: giây của từng sự vụ theo cách đo khác (giây thật của người thao tác); mặc định là đồng hồ nhật ký.
    """
    rows = sorted(cases, key=lambda c: c.incident_id)

    def block(group: list[Case]) -> dict[str, Any]:
        done = [c for c in group if c.tto_s is not None]
        values = [c.tto_s if seconds_of is None else seconds_of[c.incident_id] for c in done]
        return {
            "n": len(done),
            **summary([v for v in values if v is not None]),
            "unowned": sum(1 for c in group if c.owner is None),
            "not_computable": sum(1 for c in group if c.not_computable is not None),
        }

    def level(c: Case) -> str | None:
        return c.level if level_of is None else level_of.get(c.incident_id)

    return {
        **block(rows),
        "unowned_incidents": [c.incident_id for c in rows if c.owner is None],
        "not_computable_incidents": {
            c.incident_id: c.not_computable for c in rows if c.not_computable is not None
        },
        "first_owner_by": {
            k: sum(1 for c in rows if c.owner is not None and c.owner.kind == k) for k in OWNERSHIP_KINDS
        },
        "by_priority": {p: block([c for c in rows if level(c) == p]) for p in PRIORITIES},
        "other_level": block([c for c in rows if level(c) not in PRIORITIES]),
    }
