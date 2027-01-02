"""Dựng thẻ đội từ phân công đã được duyệt."""

import hashlib
import json
from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from cuunan.domain.enums import Hazard, Priority, TeamMode, Vulnerable
from cuunan.domain.models import Assignment, Incident
from cuunan.geo import pluscode
from cuunan.geo.place_note import place_note_vi
from cuunan.ledger.redact import redact_free_text


class TaskCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    card_id: str
    idempotency_key: str
    plan_id: str
    incident_id: str
    team_id: str
    version: int = Field(default=1, ge=1)
    status: Literal["hieu_luc", "thu_hoi"] = "hieu_luc"
    revoked_reason: str | None = None
    ticket_code: str
    priority: Priority | None
    rationale_vi: str | None
    lat: float | None
    lon: float | None
    plus_code: str | None
    address_new: str | None
    address_old: str | None
    raw_place_text: str | None
    # F15 T037: điểm trên thẻ chỉ là tâm xã hay điểm của thôn thì nói thẳng, kèm tên thôn tin nêu; ``None`` khi điểm chính xác
    place_note_vi: str | None = None
    people_count: int | None
    vulnerable: list[Vulnerable]
    hazards: list[Hazard]
    mode: TeamMode
    route_ref: str | None
    eta_minutes: float = Field(gt=0)
    # Vị trí đã đổi sau khi duyệt: thời gian ở trên là của chỗ cũ. Không tự tính lại, vì đội có thể đã rời căn cứ.
    eta_outdated: bool = False
    has_contact: bool
    approver_id: str
    approved_at: AwareDatetime
    households: list[str] = Field(default_factory=list)
    # F14 T027 (AC-F14-15): sự vụ tách cho nhiều đội. Thẻ thuộc đội chính; đội hỗ trợ không có thẻ riêng ở GĐ1, nên thẻ
    # ghi số người đội chính chở và các đội hỗ trợ (mã đội, số người) để đội trưởng phối hợp.
    people_carried: int | None = None
    support_teams: list[tuple[str, int | None]] = Field(default_factory=list)
    changed_fields: list[str] = Field(default_factory=list)
    # FR-014: thẻ lập từ dữ liệu thử. Mặc định sai: thẻ cũ vẫn nạp được, và lệnh thật không bao giờ mang nhãn này do thiếu.
    drill: bool = False
    channel_delivered: bool | None = None
    channel_simulated: bool = False
    channel_version: int | None = None  # phiên bản mới nhất đội đã nhận qua kênh; ``None``: chưa nhận bản nào
    created_at: AwareDatetime
    updated_at: AwareDatetime

    @model_validator(mode="after")
    def validate_revoke_and_position(self) -> "TaskCard":
        if (self.status == "thu_hoi") != bool(self.revoked_reason):
            raise ValueError("lý do thu hồi chỉ có ở thẻ đã thu hồi")
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat và lon phải cùng có hoặc cùng thiếu")
        if self.lat is None or self.lon is None:
            if self.plus_code is not None:
                raise ValueError("thẻ chưa có tọa độ không có Plus Code")
        else:
            if self.plus_code is None:
                raise ValueError("tọa độ phải có Plus Code")
            lat, lon = pluscode.decode(self.plus_code)
            lat_size, lon_size = pluscode.cell_size_deg(self.plus_code)
            if abs(lat - self.lat) > lat_size / 2 + 1e-10 or abs(lon - self.lon) > lon_size / 2 + 1e-10:
                raise ValueError("tọa độ nằm ngoài ô Plus Code")
        return self


_VERSIONED = (
    "lat",
    "lon",
    "plus_code",
    "address_new",
    "address_old",
    "place_note_vi",
    "people_count",
    "vulnerable",
    "hazards",
)


def _incident_fields(inc: Incident, has_contact: bool | None) -> dict:
    loc = inc.location
    address = ", ".join(part for part in (loc.commune_name, loc.province_name) if part)
    return {
        "ticket_code": inc.ticket_code or "chưa có",
        "priority": inc.triage.category if inc.triage else None,
        "rationale_vi": redact_free_text(inc.triage.rationale_vi) if inc.triage else None,
        "lat": loc.lat,
        "lon": loc.lon,
        "plus_code": pluscode.encode(loc.lat, loc.lon)
        if loc.lat is not None and loc.lon is not None
        else None,
        "address_new": address or None,
        "address_old": redact_free_text(loc.old_admin_text) if loc.old_admin_text else None,
        "raw_place_text": redact_free_text(loc.raw_text) if loc.lat is None and loc.raw_text else None,
        "place_note_vi": place_note_vi(loc),
        "people_count": inc.people_count,
        "vulnerable": list(inc.vulnerable),
        "hazards": list(inc.hazards),
        # Bên gọi biết khóa nào có số gọi được; tài khoản nhắn tin không có số thì không phải số liên lạc
        "has_contact": any(r.contact_ref for r in inc.requests) if has_contact is None else has_contact,
    }


def build_card(
    inc: Incident,
    assignment: Assignment,
    plan_id: str,
    approver_id: str,
    now: datetime,
    support: list[Assignment] | None = None,
    *,
    has_contact: bool | None = None,
    drill: bool = False,
) -> TaskCard:
    key = hashlib.sha256(json.dumps([plan_id, inc.incident_id, assignment.team_id]).encode()).hexdigest()
    return TaskCard(
        card_id=f"card-{key}",
        idempotency_key=key,
        plan_id=plan_id,
        incident_id=inc.incident_id,
        team_id=assignment.team_id,
        mode=assignment.mode,
        route_ref=assignment.route_ref,
        eta_minutes=assignment.eta_minutes,
        approver_id=approver_id,
        approved_at=now,
        created_at=now,
        updated_at=now,
        people_carried=assignment.people_carried,
        support_teams=[(s.team_id, s.people_carried) for s in support or []],
        drill=drill,
        **_incident_fields(inc, has_contact),
    )


def update_card(card: TaskCard, inc: Incident, now: datetime, *, has_contact: bool | None = None) -> TaskCard:
    fields = _incident_fields(inc, has_contact)
    changed = [name for name in _VERSIONED if fields[name] != getattr(card, name)]
    if not any(value != getattr(card, name) for name, value in fields.items()):
        return card
    if "lat" in changed or "lon" in changed:
        fields |= {"eta_outdated": True, "route_ref": None}  # tuyến cũ cũng dẫn tới chỗ cũ
    return TaskCard.model_validate(
        {
            **card.model_dump(),
            **fields,
            "version": card.version + bool(changed),
            "changed_fields": changed if changed else card.changed_fields,
            "channel_delivered": None if changed else card.channel_delivered,  # đội chưa nhận phiên bản mới
            "updated_at": now,
        }
    )


def revoked_notice(card: TaskCard) -> TaskCard:
    """Thẻ đã thu hồi như đội cũ còn được thấy: mã phiếu, lý do, giờ. Nhà ở đâu, có ai, cần gì thì không (FR-007)."""
    return card.model_copy(
        update={
            "lat": None,
            "lon": None,
            "plus_code": None,
            "address_new": None,
            "address_old": None,
            "raw_place_text": None,
            "place_note_vi": None,
            "rationale_vi": None,
            "people_count": None,
            "people_carried": None,
            "vulnerable": [],
            "hazards": [],
            "households": [],
            "support_teams": [],
            "changed_fields": [],
            "route_ref": None,
        }
    )


def revoke_card(card: TaskCard, reason: str, now: datetime) -> TaskCard:
    return TaskCard.model_validate(
        {
            **card.model_dump(),
            "status": "thu_hoi",
            "revoked_reason": reason,
            "updated_at": now,
        }
    )
