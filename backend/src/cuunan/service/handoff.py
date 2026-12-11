"""Thẻ chuyển giao đến đúng nơi (F12 GĐ1 User Story 6, AC-F12-20; ``research.md`` R12).

Không phải nhu cầu nào cũng do đội cứu hộ của xã xử lý. Bảng luật dưới đây gợi ý nơi nhận theo loại nguy hiểm; bàn trực
tự gọi điện, rồi bấm "Đã chuyển" để ghi nhận. Hệ thống KHÔNG gửi gì ra ngoài (không tin nhắn, không liên thông điện tử:
việc đó là F36, GĐ2+), nên không cần điểm dừng chờ duyệt; thay vào đó lệnh ghi nhận chỉ nhận tác nhân là NGƯỜI
(``truc_xa``, ``chi_huy``) và để lại đúng một dòng ``HANDOFF:GHI_NHAN`` mang mã người cho mỗi cặp
(sự vụ, nơi nhận, mã người). Ghi nhận không đổi trạng thái hay mức của sự vụ, không đụng hộp thư đi.

Trạng thái ghi nhận nằm hoàn toàn trong nhật ký quyết định (chỉ ghi thêm), nên không có kho phụ để lệch với nhật ký.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from pydantic import AwareDatetime

from cuunan.domain.enums import Hazard, Role
from cuunan.domain.models import Strict
from cuunan.domain.state_machine import Actor
from cuunan.service.center import NotFoundError

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

ACTION = "HANDOFF:GHI_NHAN"


class Agency(StrEnum):
    """Danh mục nơi nhận. ``TONG_DAI_112`` thêm theo review #44 (F36)."""

    TRAM_Y_TE_XA = "TRAM_Y_TE_XA"
    CAP_CUU_115 = "CAP_CUU_115"
    CUU_HOA_114 = "CUU_HOA_114"
    CONG_AN_113 = "CONG_AN_113"
    TONG_DAI_112 = "TONG_DAI_112"
    UBND_XA = "UBND_XA"


@dataclass(frozen=True, slots=True)
class AgencyInfo:
    code: str
    label_vi: str
    tel: str | None  # số quốc gia để nút gọi (``tel:``); đơn vị của xã thì xã tự nhập, hệ thống không đoán số


AGENCIES: dict[str, AgencyInfo] = {
    a.code: a
    for a in (
        AgencyInfo(Agency.TRAM_Y_TE_XA, "Trạm y tế xã", None),
        AgencyInfo(Agency.CAP_CUU_115, "Cấp cứu 115 (xe cấp cứu, chuyển viện)", "115"),
        AgencyInfo(Agency.CUU_HOA_114, "Cứu hỏa, cứu nạn 114", "114"),
        AgencyInfo(Agency.CONG_AN_113, "Công an 113", "113"),
        AgencyInfo(Agency.TONG_DAI_112, "Tổng đài khẩn cấp 112", "112"),
        AgencyInfo(Agency.UBND_XA, "UBND xã và các đoàn thể", None),
    )
}

# Bảng luật cố định theo ``Hazard``. Nước dâng, mắc kẹt, sạt lở: đội cứu hộ của xã xử lý, không chuyển giao. Cháy, sập
# nhà (114) và an ninh (113) chưa có trong ``Hazard`` (F07 sẽ thêm); tới lúc đó cán bộ chọn tay từ danh mục.
SUGGESTED_BY_HAZARD: dict[Hazard, tuple[Agency, ...]] = {
    Hazard.CAP_CUU_Y_TE: (Agency.TRAM_Y_TE_XA, Agency.CAP_CUU_115),
    Hazard.THIEU_NHU_YEU_PHAM: (Agency.UBND_XA,),
    Hazard.NUOC_DANG: (),
    Hazard.MAC_KET: (),
    Hazard.SAT_LO: (),
    Hazard.KHAC: (),
}


def suggest_agencies(hazards: list[Hazard]) -> list[str]:
    """Nơi nhận gợi ý cho một tập nguy hiểm: gộp theo thứ tự bảng luật (y tế trước), không trùng."""
    wanted = {a for h in hazards for a in SUGGESTED_BY_HAZARD.get(h, ())}
    ordered = [a for hazard_agencies in SUGGESTED_BY_HAZARD.values() for a in hazard_agencies]
    seen: list[str] = []
    for a in ordered:
        if a in wanted and a.value not in seen:
            seen.append(a.value)
    return seen


class HandoffCard(Strict):
    incident_id: str
    suggested: list[str]
    chosen: str
    actor_id: str
    actor_role: Role
    at: AwareDatetime


class HandoffService:
    """Không giữ trạng thái riêng: mọi thứ đọc và ghi qua nhật ký quyết định của ``CommandCenter``."""

    def __init__(self, center: CommandCenter) -> None:
        self._c = center

    def suggestion(self, incident_id: str) -> dict[str, Any]:
        """Gợi ý theo nguy hiểm của sự vụ, danh mục để chọn tay, và các lần đã ghi nhận."""
        with self._c.store.lock:
            inc = self._c.incident(incident_id)  # NotFoundError → 404
            return {
                "incident_id": incident_id,
                "suggested": suggest_agencies(inc.hazards),
                "catalog": [
                    {"code": a.code, "label_vi": a.label_vi, "tel": a.tel} for a in AGENCIES.values()
                ],
                "recorded": [
                    c.model_dump(mode="json", include={"chosen", "actor_id", "actor_role", "at"})
                    for c in self._recorded(incident_id, inc.hazards)
                ],
            }

    def _recorded(self, incident_id: str, hazards: list[Hazard]) -> list[HandoffCard]:
        suggested = suggest_agencies(hazards)
        return [
            self._card(e.payload, e.actor_id, e.at, suggested)
            for e in self._c.ledger.for_incident(incident_id)
            if e.action == ACTION
        ]

    @staticmethod
    def _card(payload: dict[str, Any], actor_id: str, at: datetime, suggested: list[str]) -> HandoffCard:
        return HandoffCard(
            incident_id=payload["incident_id"],
            suggested=suggested,
            chosen=payload["chosen"],
            actor_id=actor_id,
            actor_role=Role(payload["actor_role"]),
            at=at,
        )

    def record(self, incident_id: str, chosen: str, actor: Actor) -> tuple[HandoffCard, bool]:
        """Ghi nhận "đã chuyển" sự vụ cho ``chosen``. Trả (thẻ, mới ghi?).

        Chỉ người có vai ``truc_xa`` hoặc ``chi_huy`` (``RoleDeniedError`` với hệ thống, mô hình và vai khác). Lặp lại
        cùng (sự vụ, nơi nhận, mã người) thì trả bản ghi cũ và không ghi thêm. Nơi nhận ngoài danh mục: ``ValueError``.
        """
        with self._c.store.lock:
            exists = incident_id in self._c.store.incidents
            self._c._require_role("handoff.record", actor, incident_id if exists else None)
            inc = self._c.incident(incident_id)  # NotFoundError → 404
            if chosen not in AGENCIES:
                raise ValueError(f"nơi nhận không thuộc danh mục: {', '.join(AGENCIES)}")
            suggested = suggest_agencies(inc.hazards)
            for e in self._c.ledger.for_incident(incident_id):
                if e.action == ACTION and e.actor_id == actor.actor_id and e.payload.get("chosen") == chosen:
                    return self._card(e.payload, e.actor_id, e.at, suggested), False
            assert actor.role is not None  # _require_role đã bảo đảm: người có vai trong bảng quyền
            entry = self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action=ACTION,
                incident_id=incident_id,
                payload={"incident_id": incident_id, "chosen": str(chosen), "actor_role": actor.role.value},
                at=self._c.now(),
            )
            return self._card(entry.payload, entry.actor_id, entry.at, suggested), True


__all__ = [
    "ACTION",
    "AGENCIES",
    "Agency",
    "HandoffCard",
    "HandoffService",
    "NotFoundError",
    "suggest_agencies",
]
