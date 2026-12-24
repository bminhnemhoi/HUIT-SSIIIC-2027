"""Điều người trực, đội và người dân đã nói về một sự vụ đi theo sự vụ đó khi gộp tay, và về lại đúng nhà khi tách nó ra
(F09 FR-013, FR-017). Phần dựng lại từ tin nằm ở ``fusion.dedup``; ở đây chỉ có điều không suy lại được từ tin nào.

Gọi dưới khóa kho, từ ``CommandCenter.merge_incidents`` và ``CommandCenter.split_report``.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from cuunan.domain.enums import ActorKind, EvidenceType, Priority
from cuunan.domain.models import EvidenceItem, Incident
from cuunan.fusion.evidence import count_sources
from cuunan.fusion.sources import DIRECT_OBSERVER_TYPES

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

_SPOKEN = DIRECT_OBSERVER_TYPES | {EvidenceType.GOI_LAI, EvidenceType.MAU_THUAN}


def _spoken(inc: Incident) -> list[EvidenceItem]:
    """Kết quả gọi lại, xác nhận tại chỗ và lời báo an toàn của sự vụ, trừ bằng chứng sinh từ một tin (đi theo tin)."""
    from_reports = tuple(f"Tin {r} " for r in inc.report_ids)
    return [e for e in inc.evidence if e.type in _SPOKEN and not e.detail.startswith(from_reports)]


def edited_fields(c: CommandCenter, inc: Incident) -> dict[str, object]:
    """Giá trị đang có của các trường người trực đã sửa trên sự vụ (F13): dựng lại từ tin không được xóa chúng."""
    names = {
        str(e.payload.get("field"))
        for e in c.ledger.for_incident(inc.incident_id)
        if e.action == "EDIT_FIELDS" and e.actor_kind == ActorKind.HUMAN
    }
    return {name: getattr(inc, name) for name in names if name in type(inc).model_fields}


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
            c._citizen_safe_at.setdefault(dst, safe_at)
            if c._citizen_safe_at.get(origin.incident_id) == safe_at:
                del c._citizen_safe_at[origin.incident_id]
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
    origin.independent_sources = count_sources(origin)
    new.independent_sources = count_sources(new)


def _holder(c: CommandCenter, inc: Incident) -> Incident:
    while inc.merged_into is not None:
        inc = c.incident(inc.merged_into)
    return inc
