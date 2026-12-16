"""Sổ trạng thái hộ và hàng rà soát của bàn trực (F12 GĐ1 User Story 5, AC-F12-18, AC-F12-19).

Người mất sóng không nhắn được tin, nên bàn trực có thêm một hàng RIÊNG gồm các hộ trong vùng ngập mà xã chưa biết
tình trạng. Quy tắc của mô-đun này:

* Im lặng không được tính là an toàn: "ở lại, an toàn" có hạn (mặc định 6 giờ, ``[Mục tiêu]``), hết hạn thì đọc ra
  "mất liên lạc". Hạn tính theo ĐỒNG HỒ HỆ THỐNG (``CommandCenter.now``, giờ kịch bản khi đang phát lại), lúc đọc.
* Hàng rà soát không trộn với hàng đợi sự vụ và KHÔNG có đường nào tạo ``Incident`` (mô-đun này không nhập kiểu đó,
  không gọi ``ingest``). "Đề nghị cử người kiểm tra" chỉ ghi một đề nghị chờ người chỉ huy; việc giao nhiệm vụ thật
  đi theo F14 và POL-004.
* Chỉ ghi vào nhật ký quyết định mã hộ, trạng thái, nguồn, hạn. Không họ tên, không số điện thoại, không khóa liên lạc.

Thứ tự hàng rà soát (F38 R-02; F12 data-model 7.1): không tự di chuyển được, sống một mình, nhà một tầng (có trước
không), rồi im lặng lâu nhất (chưa từng liên lạc được đứng đầu), rồi mã hộ tăng dần để thứ tự không đổi giữa các lần tính.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

from cuunan.domain.enums import ActorKind
from cuunan.domain.households import (
    CONTACT_SOURCES,
    KNOWN_STATES,
    REVIEW_STATES,
    CheckRequest,
    Coverage,
    Household,
    HouseholdState,
    HouseholdStatus,
    ReviewRow,
    StatusSource,
)
from cuunan.domain.state_machine import Actor
from cuunan.service.center import NotFoundError

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

SAFE_STAY_VALID_FOR = timedelta(hours=6)  # [Mục tiêu] hạn mặc định của "ở lại, an toàn" (#13 mục 6.1)
SYSTEM_ACTOR_ID = "he-thong"

_FLAG_LABELS = (
    ("cannot_self_move", "Người không tự di chuyển được"),
    ("lives_alone", "Người già sống một mình"),
    ("single_storey", "Nhà một tầng"),
)


def load_registry_file(path: Path) -> tuple[list[Household], list[HouseholdStatus]]:
    """Đọc ``households.json`` của kịch bản: ``households`` và ``initial_status`` (tùy chọn). Dữ liệu sai thì ném lỗi."""
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    households = [Household.model_validate(h) for h in raw.get("households", [])]
    statuses = [
        HouseholdStatus.model_validate({"event_id": f"ban-dau-{i:04d}", **s})
        for i, s in enumerate(raw.get("initial_status", []), start=1)
    ]
    return households, statuses


def _silence_vi(minutes: int | None) -> str:
    if minutes is None:
        return "chưa từng liên lạc được"
    hours, mins = divmod(minutes, 60)
    if hours == 0:
        return f"im lặng {mins} phút"
    return f"im lặng {hours} giờ" + (f" {mins} phút" if mins else "")


class HouseholdService:
    """Sổ hộ trong bộ nhớ của một phiên vận hành (lập lại khi làm mới dữ liệu demo). Khóa dùng chung với kho."""

    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._households: dict[str, Household] = {}
        self._in_flood: dict[str, bool] = {}
        self._events: dict[str, list[HouseholdStatus]] = {}
        self._requests: dict[str, CheckRequest] = {}  # request_id → đề nghị
        s = center.settings
        path = s.data_dir / "scenarios" / s.scenario / "households.json"
        if path.exists():
            households, statuses = load_registry_file(path)
            self.load(households)
            for (
                st
            ) in statuses:  # dữ liệu kịch bản nạp sẵn, không phải quyết định của người: không vào nhật ký
                self._store_event(st)

    # ------------------------------------------------------------------ nạp và ghi
    def load(self, households: list[Household]) -> None:
        """Thay toàn bộ sổ hộ (xóa trạng thái và đề nghị cũ)."""
        with self._c.store.lock:
            self._households = {h.household_id: h for h in households}
            self._in_flood = {
                h.household_id: h.lat is not None
                and h.lon is not None
                and self._c.flood.zone_at(h.lat, h.lon) is not None
                for h in households
            }
            self._events.clear()
            self._requests.clear()

    def _household(self, household_id: str) -> Household:
        try:
            return self._households[household_id]
        except KeyError:
            raise NotFoundError(household_id) from None

    def _store_event(self, st: HouseholdStatus) -> None:
        self._household(st.household_id)
        self._events.setdefault(st.household_id, []).append(st)
        if st.source in CONTACT_SOURCES:
            h = self._households[st.household_id]
            if h.last_contact_at is None or st.at > h.last_contact_at:
                self._households[st.household_id] = h.model_copy(update={"last_contact_at": st.at})

    def record_status(
        self,
        household_id: str,
        state: HouseholdState,
        source: StatusSource,
        actor_id: str,
        at: datetime,
        *,
        expires_at: datetime | None = None,
        incident_id: str | None = None,
    ) -> HouseholdStatus:
        """Ghi một sự kiện trạng thái (chỉ ghi thêm) và một dòng ``HOUSEHOLD:STATUS`` vào nhật ký.

        "Ở lại, an toàn" không kèm hạn thì lấy ``SAFE_STAY_VALID_FOR`` kể từ ``at``. Hộ lạ: ``NotFoundError``.
        """
        if state == HouseholdState.O_LAI_AN_TOAN and expires_at is None:
            expires_at = at + SAFE_STAY_VALID_FOR
        with self._c.store.lock:
            self._household(household_id)
            st = HouseholdStatus(
                household_id=household_id,
                state=state,
                source=source,
                actor_id=actor_id,
                at=at,
                expires_at=expires_at,
                incident_id=incident_id,
            )
            self._store_event(st)
            payload: dict[str, Any] = {
                "household_id": household_id,
                "state": state.value,
                "source": source.value,
                "expires_at": expires_at.isoformat() if expires_at else None,
            }
            if incident_id:
                payload["incident_id"] = incident_id
            self._c.ledger.append(
                actor_kind=ActorKind.SYSTEM if source == StatusSource.HET_HAN else ActorKind.HUMAN,
                actor_id=actor_id,
                action="HOUSEHOLD:STATUS",
                incident_id=incident_id,
                payload=payload,
                at=self._c.now(),
            )
            return st

    # ------------------------------------------------------------------ đọc
    def current_state(self, household_id: str, now: datetime | None = None) -> HouseholdState:
        """Sự kiện mới nhất của hộ; "ở lại, an toàn" đã tới hạn thì đọc ra "mất liên lạc"; chưa có gì thì "chưa rõ"."""
        with self._c.store.lock:
            self._household(household_id)
            return self._effective(household_id, now or self._c.now())

    def _effective(self, household_id: str, now: datetime) -> HouseholdState:
        events = self._events.get(household_id)
        if not events:
            return HouseholdState.CHUA_RO
        latest = max(enumerate(events), key=lambda p: (p[1].at, p[0]))[1]  # cùng giờ: sự kiện ghi sau thắng
        if (
            latest.state == HouseholdState.O_LAI_AN_TOAN
            and latest.expires_at is not None
            and now >= latest.expires_at  # tới hạn là hết hiệu lực
        ):
            return HouseholdState.MAT_LIEN_LAC
        return latest.state

    def review_queue(self, now: datetime | None = None) -> list[ReviewRow]:
        """Hộ trong vùng ngập chưa rõ tình trạng hoặc đã mất liên lạc, đã xếp theo thứ tự rà soát."""
        with self._c.store.lock:
            now = now or self._c.now()
            open_requests = {r.household_id: r.request_id for r in self._requests.values()}
            picked: list[tuple[Household, HouseholdState]] = []
            for hid, h in self._households.items():
                if not self._in_flood[hid]:
                    continue
                state = self._effective(hid, now)
                if state in REVIEW_STATES:
                    picked.append((h, state))
            picked.sort(key=lambda p: self._order_key(p[0]))
            return [self._row(h, state, now, open_requests.get(h.household_id)) for h, state in picked]

    @staticmethod
    def _order_key(h: Household) -> tuple[bool, bool, bool, bool, float, str]:
        last = h.last_contact_at
        return (
            not h.cannot_self_move,
            not h.lives_alone,
            not h.single_storey,
            last is not None,  # chưa từng liên lạc được: im lặng nhất, đứng trước
            last.timestamp() if last is not None else 0.0,  # liên lạc cũ hơn (im lặng lâu hơn) đứng trước
            h.household_id,
        )

    @staticmethod
    def _row(h: Household, state: HouseholdState, now: datetime, request_id: str | None) -> ReviewRow:
        flags = [label for attr, label in _FLAG_LABELS if getattr(h, attr)]
        silent = (
            None
            if h.last_contact_at is None
            else max(0, int((now - h.last_contact_at).total_seconds() // 60))
        )
        parts = [flags[0], *(f[0].lower() + f[1:] for f in flags[1:])] if flags else []
        parts.append(_silence_vi(silent))
        reason = " · ".join(parts)
        return ReviewRow(
            household_id=h.household_id,
            commune_code=h.commune_code,
            thon=h.thon,
            members=h.members,
            flags=flags,
            state="mat_lien_lac" if state == HouseholdState.MAT_LIEN_LAC else "chua_ro",
            silent_minutes=silent,
            reason_vi=reason[0].upper() + reason[1:],
            suggestion="goi_xac_minh" if h.contact_ref else "di_kiem_tra",
            open_check_request_id=request_id,
        )

    def coverage(self, now: datetime | None = None) -> Coverage:
        """Số hộ trong vùng ngập đã rõ tình trạng trên số hộ trong vùng ngập. Hộ ngoài vùng ngập không tính."""
        with self._c.store.lock:
            now = now or self._c.now()
            in_flood = [hid for hid in self._households if self._in_flood[hid]]
            known = sum(1 for hid in in_flood if self._effective(hid, now) in KNOWN_STATES)
            return Coverage(
                known=known,
                in_flood=len(in_flood),
                ratio=known / len(in_flood) if in_flood else None,
                has_registry=bool(self._households),
                flood_layer_version=self._c.flood.version,
                computed_at=now,
            )

    # ------------------------------------------------------------------ cho API (có kiểm vai)
    def review_page(self, actor: Actor, page: int, size: int) -> dict[str, Any]:
        self._c._require_role("household.view", actor)
        rows = self.review_queue()
        start = (page - 1) * size
        return {
            "rows": [r.model_dump(mode="json") for r in rows[start : start + size]],
            "total": len(rows),
            "computed_at": self._c.now().isoformat(),
        }

    def coverage_view(self, actor: Actor) -> dict[str, Any]:
        self._c._require_role("household.view", actor)
        return self.coverage().model_dump(mode="json")

    # ------------------------------------------------------------------ đề nghị cử người kiểm tra
    def request_check(self, household_id: str, actor: Actor, note: str = "") -> tuple[CheckRequest, bool]:
        """Ghi một đề nghị chờ người chỉ huy. Trả (đề nghị, mới tạo?); hộ đã có đề nghị đang chờ thì trả đề nghị đó.

        Không tạo sự vụ, không đổi trạng thái hộ, không gửi gì ra ngoài. Giao nhiệm vụ thật là việc của F14: chỉ
        ``chi_huy`` giao được, qua POL-004.
        """
        with self._c.store.lock:
            self._c._require_role("household.check_request", actor, None, "đề nghị cử người kiểm tra")
            self._household(household_id)
            for existing in self._requests.values():
                if existing.household_id == household_id:
                    return existing, False
            req = CheckRequest(
                household_id=household_id,
                requested_by=actor.actor_id,
                requested_role=actor.role,
                requested_at=self._c.now(),
                note=note,
            )
            self._requests[req.request_id] = req
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="HOUSEHOLD:KIEM_TRA_DE_NGHI",
                payload={
                    "request_id": req.request_id,
                    "household_id": household_id,
                    "decider_role": req.decider_role.value,
                    "note": note,
                },
                at=req.requested_at,
            )
            return req, True

    def pending_requests(self) -> list[CheckRequest]:
        with self._c.store.lock:
            return list(self._requests.values())
