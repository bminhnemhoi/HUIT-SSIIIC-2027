"""Điều người trực, đội và người dân đã nói về một sự vụ đi theo sự vụ đó khi gộp tay, và về lại đúng nhà khi tách nó ra
(F09 FR-013, FR-017). Phần dựng lại từ tin nằm ở ``fusion.dedup``; ở đây chỉ có điều không suy lại được từ tin nào.

Gọi dưới khóa kho, từ ``CommandCenter.merge_incidents`` và ``CommandCenter.split_report``.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from typing import TYPE_CHECKING

from cuunan.domain.enums import EvidenceType, Hazard, Priority, Vulnerable
from cuunan.domain.models import EvidenceItem, Incident
from cuunan.fusion.evidence import STILL_IN_DANGER_VI, count_sources
from cuunan.fusion.sources import DIRECT_OBSERVER_TYPES

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

_SPOKEN = DIRECT_OBSERVER_TYPES | {EvidenceType.GOI_LAI, EvidenceType.MAU_THUAN}


def _spoken(inc: Incident) -> list[EvidenceItem]:
    """Kết quả gọi lại, xác nhận tại chỗ, lời báo an toàn hay còn nguy hiểm của sự vụ, trừ bằng chứng sinh từ một tin (đi
    theo tin)."""
    from_reports = tuple(f"Tin {r} " for r in inc.report_ids)
    return [
        e
        for e in inc.evidence
        if (e.type in _SPOKEN and not e.detail.startswith(from_reports))
        or e.detail.startswith(STILL_IN_DANGER_VI)
    ]


def restore_edits(c: CommandCenter, inc: Incident) -> None:
    """Sau khi sự vụ được dựng lại từ các tin còn lại: đặt lại số người, nhóm và nguy hiểm mà người trực đã sửa (F13),
    cộng phần của tin gộp vào sau lần sửa đó và của các sự vụ từng gộp tay vào mà tin của nó còn ở đây."""
    entries = c.ledger.for_incident(inc.incident_id)
    joined = {e.payload.get("msg_id"): e.at for e in entries if e.action == "MERGE"}
    edits = {
        str(e.payload["field"]): e for e in entries if e.action == "EDIT_FIELDS"
    }  # lần sửa cuối của mỗi trường
    for name, e in edits.items():
        later = [r for r in inc.requests if r.report_id in joined and joined[r.report_id] > e.at]
        if name == "people_count":
            inc.people_count = max(int(e.payload["to"]), *(r.people_count or 0 for r in later), 0)
        elif name == "vulnerable":
            said = [Vulnerable(v) for v in e.payload["to"]]
            inc.vulnerable = list(dict.fromkeys([*said, *(v for r in later for v in r.vulnerable)]))
        elif name == "hazards":
            seen = [Hazard(h) for h in e.payload["to"]]
            inc.hazards = list(dict.fromkeys([*seen, *(h for r in later for h in r.hazards)]))
    here = set(inc.report_ids)
    for was in list(c.store.incidents.values()):
        if was.merged_into is not None and here.intersection(was.report_ids) and _holder(c, was) is inc:
            _widen(inc, was)


def _widen(inc: Incident, other: Incident) -> None:
    """Số người lớn hơn, hợp nhóm dễ tổn thương và nguy hiểm, như ``merge_into`` nhưng theo giá trị trên sự vụ."""
    if (other.people_count or 0) > (inc.people_count or 0):
        inc.people_count = other.people_count
    inc.vulnerable = list(dict.fromkeys([*inc.vulnerable, *other.vulnerable]))
    inc.hazards = list(dict.fromkeys([*inc.hazards, *other.hazards]))


def carry_over(c: CommandCenter, absorbed: Incident, kept: Incident) -> None:
    """Gộp tay: sự vụ giữ lại nhận điều đã biết về sự vụ bị gộp mà không nằm trong tin nào của nó."""
    src, dst = absorbed.incident_id, kept.incident_id
    kept.evidence = [*kept.evidence, *_spoken(absorbed)]
    kept.independent_sources = count_sources(kept)
    _widen(kept, absorbed)
    if absorbed.last_confirmed_at is not None:
        kept.last_confirmed_at = max(
            kept.last_confirmed_at or absorbed.last_confirmed_at, absorbed.last_confirmed_at
        )
    if (safe_at := c._citizen_safe_at.get(src)) is not None:
        c._citizen_safe_at.setdefault(dst, safe_at)
    seen, known = c.store.last_seen.get(src), c.store.last_seen.get(dst)
    if seen is not None and (known is None or known.at < seen.at):
        c.store.last_seen[dst] = replace(seen, incident_id=dst)


def give_back(c: CommandCenter, origin: Incident, new: Incident, report_id: str) -> None:
    """Tách tin cuối của một sự vụ từng gộp tay vào ``origin``: điều đã biết về nhà đó, mã phiếu cũ và mức P1 của nó theo
    sang ``new``. Tin khác của nó còn ở ``origin`` thì chưa dời gì. Gọi trước khi ``new`` được xếp mức."""
    left = set(origin.report_ids)
    safe: list[datetime] = []
    for was in list(c.store.incidents.values()):
        if (
            was.merged_into is None
            or report_id not in was.report_ids
            or left.intersection(was.report_ids)
            or _holder(c, was) is not origin
        ):
            continue
        src, dst = was.incident_id, new.incident_id
        was.merged_into = dst  # mã phiếu cũ tra ra đúng nhà này, không ra nhà của ``origin``
        said = {e.evidence_id for e in _spoken(was)} - {e.evidence_id for e in new.evidence}
        new.evidence = [*new.evidence, *(e for e in _spoken(was) if e.evidence_id in said)]
        origin.evidence = [e for e in origin.evidence if e.evidence_id not in said]
        if (safe_at := c._citizen_safe_at.get(src)) is not None:
            safe.append(safe_at)
        if (seen := c.store.last_seen.get(src)) is not None:
            c.store.last_seen[dst] = replace(seen, incident_id=dst)
            if c.store.last_seen.get(origin.incident_id) == replace(seen, incident_id=origin.incident_id):
                del c.store.last_seen[origin.incident_id]
        if was.last_confirmed_at is not None:
            new.last_confirmed_at = max(new.last_confirmed_at or was.last_confirmed_at, was.last_confirmed_at)
        if was.report_ids == [report_id]:  # sự vụ một tin: đây đúng là nó trước khi bị gộp
            _widen(new, was)
            if was.triage is not None and was.triage.category == Priority.P1:
                new.triage = was.triage.model_copy(update={"incident_id": dst})  # chỉ người hạ được P1 (I3)
    _give_back_safe(c, origin, new, safe)
    origin.independent_sources = count_sources(origin)
    new.independent_sources = count_sources(new)


def _give_back_safe(c: CommandCenter, origin: Incident, new: Incident, before: list[datetime]) -> None:
    """Lời báo an toàn gửi bằng mã phiếu nay thuộc ``new`` là của nhà đó, dù lúc gửi tin còn nằm ở ``origin``.
    ``before``: cờ mà nhà đó đã có trước khi bị gộp. ``origin`` hết cờ (đã báo lại "còn nguy hiểm") thì không dựng lại."""
    codes = [code for code, iid in c.store.tickets.items() if _holder(c, c.incident(iid)) is new]
    moved_ev = [e for e in origin.evidence if e.detail.endswith(tuple(f"mã phiếu {code})" for code in codes))]
    origin.evidence = [e for e in origin.evidence if e not in moved_ev]
    new.evidence = [*new.evidence, *moved_ev]
    flagged = c._citizen_safe_at.get(origin.incident_id)
    if flagged is None:
        return
    said = [
        (e.at, e.actor_id.removeprefix("dan:") in codes)
        for e in c.ledger.for_incident(origin.incident_id)
        if e.action == "CITIZEN:REPLY" and e.payload.get("kind") == "an_toan" and e.at >= flagged
    ]
    theirs = sorted([*before, *(at for at, moved in said if moved)])
    if not theirs:
        return
    c._citizen_safe_at.setdefault(new.incident_id, theirs[0])
    if flagged in theirs:  # cờ của ``origin`` do chính nhà vừa tách ra đặt: chỉ còn lời báo của các tin ở lại
        del c._citizen_safe_at[origin.incident_id]
        if stay := [at for at, moved in said if not moved]:
            c._citizen_safe_at[origin.incident_id] = stay[0]


def _holder(c: CommandCenter, inc: Incident) -> Incident:
    while inc.merged_into is not None:
        inc = c.incident(inc.merged_into)
    return inc
