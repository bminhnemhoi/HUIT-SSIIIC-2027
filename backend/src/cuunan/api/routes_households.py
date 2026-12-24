"""Hàng rà soát hộ, độ phủ và đề nghị cử người kiểm tra (F12 T047, ``contracts/operator-console-api.md`` mục 3).

Mọi điểm cần danh tính (``X-Actor-Id``, ``X-Actor-Role``): 401 khi thiếu, 403 kèm mã thao tác khi vai không phải
``truc_xa`` hoặc ``chi_huy``. Không điểm nào tạo sự vụ hay gửi gì ra ngoài; trả lời không có họ tên, số điện thoại,
khóa liên lạc.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from cuunan.api.deps import ActorDep, CenterDep, require
from cuunan.domain.households import HouseholdState, StatusSource
from cuunan.domain.state_machine import Actor
from cuunan.service.households import MANUAL_SOURCES

router = APIRouter(tags=["rà soát hộ"])


class CheckRequestIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field("", max_length=200)  # lý do ngắn; không ghi họ tên hay số điện thoại


@router.get("/api/households/review", dependencies=[Depends(require("household.view", read=True))])
def review(
    center: CenterDep,
    actor: ActorDep,
    page: int = Query(1, ge=1),
    size: int = Query(200, ge=1, le=500),
) -> dict[str, Any]:
    """Hộ trong vùng ngập chưa rõ tình trạng hoặc mất liên lạc, xếp theo thứ tự rà soát. ``total`` là số hộ cả hàng."""
    return center.households.review_page(actor, page, size)


@router.get("/api/households/coverage", dependencies=[Depends(require("household.view", read=True))])
def coverage(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """``known`` hộ đã rõ tình trạng trên ``in_flood`` hộ trong vùng ngập; ``ratio`` rỗng khi chưa có hộ trong vùng."""
    return center.households.coverage_view(actor)


@router.get("/api/households/check-requests", dependencies=[Depends(require("household.view", read=True))])
def check_requests(center: CenterDep, actor: ActorDep) -> list[dict[str, Any]]:
    """Đề nghị cử người kiểm tra đang chờ người chỉ huy, theo thứ tự rà soát. Đồng ý thì gọi
    ``POST /api/households/{household_id}/check``: sự vụ kiểm tra vào luồng F14, cử đội vẫn chờ duyệt qua POL-004."""
    return center.households.waiting_checks(actor)


@router.get("/api/households/map", dependencies=[Depends(require("household.view", read=True))])
def household_map(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Tầng hộ (F38 AC-F38-08, AC-F38-18): GeoJSON điểm của hộ trong vùng ngập, tô theo trạng thái; không danh tính."""
    return center.households.map_view(actor)


class EpisodeCloseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    note: str = Field("", max_length=200)  # lý do ngắn; không ghi họ tên hay số điện thoại


@router.post("/api/households/episode:close")
def close_episode(
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.episode_close", enforce="service"))],
    body: EpisodeCloseIn | None = None,
) -> dict[str, Any]:
    """Người chỉ huy đóng đợt (F38 AC-F38-15): đợt mới bắt đầu với mọi hộ "chưa rõ"; lịch sử đợt cũ giữ nguyên."""
    closed = center.households.close_episode(actor, body.note if body else "")
    return {"episode_id": closed, "next_episode_id": center.households.episode.episode_id}


@router.post("/api/households/{household_id}/check")
def check_household(
    household_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.check", enforce="service"))],
    body: CheckRequestIn | None = None,
) -> dict[str, Any]:
    """Nút "Đi kiểm tra" (F38 AC-F38-03, AC-F38-12): tạo sự vụ kiểm tra qua máy trạng thái và bộ quy tắc; gọi lại khi sự vụ
    còn mở thì trả sự vụ đó (``created: false``). Không gửi tin, không tạo lệnh điều đội."""
    incident_id, created = center.create_check_incident(household_id, actor, body.note if body else "")
    return {"incident_id": incident_id, "created": created}


class LinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    household_id: str = Field(min_length=1, max_length=64)


class UnlinkIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=3, max_length=200)


class StatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    state: HouseholdState
    source: StatusSource
    note: str = Field(default="", max_length=200)

    @model_validator(mode="after")
    def _manual_pair(self) -> StatusIn:
        if self.source not in MANUAL_SOURCES.get(self.state, frozenset()):
            allowed = (
                ", ".join(sorted(s.value for s in MANUAL_SOURCES.get(self.state, frozenset()))) or "không có"
            )
            raise ValueError(
                f"không ghi tay được trạng thái {self.state.value} với nguồn {self.source.value} (nguồn được ghi: "
                f'{allowed}). "Cần hỗ trợ" đi qua "Đi kiểm tra"; "đã kiểm tra" do đội ghi trên thẻ.'
            )
        return self


class BulkStatusIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    household_ids: list[str] = Field(min_length=1, max_length=1000)
    state: Literal["da_so_tan"] = "da_so_tan"
    source: Literal["diem_so_tan"] = "diem_so_tan"
    note: str = Field(default="", max_length=200)


@router.post("/api/households/status:bulk")
def bulk_status(
    body: BulkStatusIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.status", enforce="service"))],
) -> dict[str, list[str]]:
    """Điểm sơ tán nhập danh sách mã hộ đã có mặt (AC-F38-24): ``updated`` và ``unknown_ids`` (mã không có trong sổ)."""
    return center.households.bulk_status(
        body.household_ids, HouseholdState(body.state), StatusSource(body.source), actor, body.note
    )


@router.post("/api/households/{household_id}/status")
def write_status(
    household_id: str,
    body: StatusIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.status", enforce="service"))],
) -> dict[str, Any]:
    """Bàn trực ghi tình trạng một hộ (AC-F38-23, AC-F38-25); 409 khi mâu thuẫn với sự vụ mở."""
    return center.households.write_status(household_id, body.state, body.source, actor, body.note).model_dump(
        mode="json"
    )


@router.get("/api/silence-cells", dependencies=[Depends(require("household.view", read=True))])
def silence_cells(center: CenterDep, actor: ActorDep) -> dict[str, Any]:
    """Tầng vùng im lặng (AC-F38-06): ô trong vùng ngập dạng GeoJSON, kèm nguồn số nhà ("tổng hợp" ở GĐ1)."""
    return center.silence.geojson(actor)


@router.post("/api/silence-cells/{cell_id}/check")
def survey_cell(
    cell_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.check", enforce="service"))],
    body: CheckRequestIn | None = None,
) -> dict[str, Any]:
    """ "Đề nghị khảo sát vùng" (AC-F38-19): sự vụ kiểm tra ở tâm ô; ô đã có sự vụ mở thì ``created: false``."""
    incident_id, created = center.create_area_check(cell_id, actor, body.note if body else "")
    return {"incident_id": incident_id, "created": created}


class CardCheckIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    team_id: str = Field(min_length=1, max_length=64)  # đội của người bấm; GĐ1 lấy từ phiên đăng nhập (F26)


@router.get("/api/cards/{card_id}/households")
def card_households(
    card_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.mark_checked", enforce="service"))],
    team_id: Annotated[str, Query(min_length=1, max_length=64)],
) -> list[dict[str, Any]]:
    """Hộ trong phạm vi thẻ nhiệm vụ (F15 T028): mã hộ, thôn, Plus Code, đội đã đánh dấu chưa."""
    return center.card_households(card_id, team_id, actor)


@router.post("/api/cards/{card_id}/households/{household_id}/checked")
def card_household_checked(
    card_id: str,
    household_id: str,
    body: CardCheckIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.mark_checked", enforce="service"))],
) -> dict[str, Any]:
    """Đội trưởng đánh dấu một hộ "đã kiểm tra" (F15 AC-F15-18, AC-F15-19; F38 AC-F38-26..28). Bấm lặp trả sự kiện cũ."""
    return center.mark_household_from_card(card_id, household_id, body.team_id, actor).model_dump(mode="json")


@router.get(
    "/api/incidents/{incident_id}/household-candidates",
    dependencies=[Depends(require("household.view", read=True))],
)
def household_candidates(incident_id: str, center: CenterDep, actor: ActorDep) -> list[dict[str, Any]]:
    """Tối đa năm hộ gần nhất để chọn khi không gắn chắc được (F38 AC-F38-21): mã hộ, thôn, khoảng cách."""
    return center.households.candidates(incident_id, actor)


@router.post("/api/incidents/{incident_id}/household-link")
def link_household(
    incident_id: str,
    body: LinkIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.link", enforce="service"))],
) -> dict[str, Any]:
    """Bàn trực chọn hộ cho sự vụ (F38 AC-F38-21, cách gắn ``nguoi_chon``)."""
    return center.households.link_manual(incident_id, body.household_id, actor).model_dump(mode="json")


@router.delete("/api/incidents/{incident_id}/household-link/{household_id}")
def unlink_household(
    incident_id: str,
    household_id: str,
    body: UnlinkIn,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.link", enforce="service"))],
) -> dict[str, Any]:
    """Gỡ gắn: hộ về trạng thái trước lần gắn (F38 AC-F38-22)."""
    restored = center.households.unlink(incident_id, household_id, actor, body.reason)
    return {"restored_state": restored.value}


@router.post("/api/households/{household_id}/check-request")
def check_request(
    household_id: str,
    center: CenterDep,
    actor: Annotated[Actor, Depends(require("household.check_request", enforce="service"))],
    body: CheckRequestIn | None = None,
) -> dict[str, Any]:
    """ "Đề nghị cử người kiểm tra": chỉ tạo đề nghị ``CHO_CHI_HUY``. Gọi lại khi đề nghị còn chờ thì trả đề nghị đó
    (``created: false``). Không tạo sự vụ; người chỉ huy giao nhiệm vụ theo luồng F14 (POL-004). Hộ đã rõ tình trạng hoặc
    đang có sự vụ mở: 409."""
    req, created = center.households.request_check(household_id, actor, (body.note if body else ""))
    return {**req.model_dump(mode="json"), "created": created}
