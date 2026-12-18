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

F38 thêm (``specs/038-silent-households``): đợt của sổ hộ (trạng thái tính trong đợt đang mở, chỉ người chỉ huy đóng
đợt), sự kiện "hết hạn" ghi trong ``tick`` (R-08), chỉ mục lưới 200 m để tìm hộ gần (R-04), vùng ngập tính lại khi lớp
ngập đổi (R-06) và điểm bản đồ hộ không lộ danh tính (AC-F38-08).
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
    Episode,
    Household,
    HouseholdState,
    HouseholdStatus,
    ReviewRow,
    StatusSource,
)
from cuunan.domain.state_machine import Actor
from cuunan.geo.coords import haversine_m
from cuunan.geo.grid import Cell, cell_of, cells_within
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
        self._episodes: dict[str, Episode] = {}  # mọi đợt, đợt đang mở là đợt chưa có closed_at
        self._flood_key: tuple[int, str] | None = None  # lớp ngập đã dùng để tính _in_flood
        self._grid: dict[Cell, list[str]] = {}  # ô lưới 200 m → mã hộ có tọa độ trong ô
        self._open_episode(1)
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
            self._flood_key = None
            self._grid = {}
            for h in households:
                if h.lat is not None and h.lon is not None:
                    self._grid.setdefault(cell_of(h.lat, h.lon), []).append(h.household_id)
            self._events.clear()
            self._requests.clear()
            self._episodes.clear()
            self._open_episode(1)

    def _open_episode(self, number: int) -> Episode:
        ep = Episode(episode_id=f"EP-{number}", opened_at=self._c.now())
        self._episodes[ep.episode_id] = ep
        return ep

    @property
    def episode(self) -> Episode:
        """Đợt đang mở (đợt chưa đóng có số lớn nhất)."""
        with self._c.store.lock:
            open_ = [e for e in self._episodes.values() if e.closed_at is None]
            if (
                not open_
            ):  # khôi phục từ bản lưu thiếu đợt mở: mở đợt kế tiếp, không bao giờ tính trạng thái ngoài đợt
                last = max((e.number for e in self._episodes.values()), default=0)
                return self._open_episode(last + 1)
            return max(open_, key=lambda e: e.number)

    def _flooded(self) -> dict[str, bool]:
        """Hộ nào nằm trong vùng ngập của lớp ngập hiện tại; tính lại khi lớp ngập đổi (R-06, AC-F38-16).

        Hộ chỉ biết thôn (không tọa độ) không tính vào vùng ngập ở GĐ1: sổ mẫu chưa có tâm thôn."""
        flood = self._c.flood
        key = (id(flood), flood.version)
        if key != self._flood_key:
            self._in_flood = {
                hid: h.lat is not None and h.lon is not None and flood.zone_at(h.lat, h.lon) is not None
                for hid, h in self._households.items()
            }
            self._flood_key = key
        return self._in_flood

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
                episode_id=self.episode.episode_id,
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

    def _episode_events(self, household_id: str, episode_id: str | None = None) -> list[HouseholdStatus]:
        """Sự kiện của hộ trong một đợt (mặc định đợt đang mở), theo thứ tự thời điểm; cùng giờ thì sự kiện ghi trước
        đứng trước."""
        ep = episode_id or self.episode.episode_id
        events = [e for e in self._events.get(household_id, ()) if e.episode_id == ep]
        return [e for _, e in sorted(enumerate(events), key=lambda p: (p[1].at, p[0]))]

    def _latest(self, household_id: str) -> HouseholdStatus | None:
        events = self._episode_events(household_id)
        return events[-1] if events else None

    def _effective(self, household_id: str, now: datetime) -> HouseholdState:
        latest = self._latest(household_id)
        if latest is None:
            return HouseholdState.CHUA_RO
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
            flooded = self._flooded()
            for hid, h in self._households.items():
                if not flooded[hid]:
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
            flooded = self._flooded()
            in_flood = [hid for hid in self._households if flooded[hid]]
            known = sum(1 for hid in in_flood if self._effective(hid, now) in KNOWN_STATES)
            ratio = known / len(in_flood) if in_flood else None
            if not self._households:
                label = "Chưa có sổ hộ"
            elif ratio is None:
                label = "Chưa có hộ nào trong vùng ngập"
            else:
                label = f"{round(ratio * 100)}% ({known}/{len(in_flood)} hộ trong vùng ngập đã rõ tình trạng)"
            return Coverage(
                known=known,
                in_flood=len(in_flood),
                ratio=ratio,
                has_registry=bool(self._households),
                flood_layer_version=self._c.flood.version,
                computed_at=now,
                label_vi=label,
            )

    def all_households(self) -> list[Household]:
        with self._c.store.lock:
            return list(self._households.values())

    def history(self, household_id: str, episode_id: str | None = None) -> list[HouseholdStatus]:
        """Lịch sử trạng thái của hộ trong một đợt (mặc định đợt đang mở), cũ trước. Trả bản sao (AC-F38-07)."""
        with self._c.store.lock:
            self._household(household_id)
            return list(self._episode_events(household_id, episode_id))

    def nearby(self, lat: float, lon: float, radius_m: float) -> list[tuple[Household, float]]:
        """Hộ có tọa độ cách điểm không quá ``radius_m``, gần trước, cùng khoảng cách thì theo mã (R-04)."""
        with self._c.store.lock:
            found: list[tuple[Household, float]] = []
            for cell in cells_within(lat, lon, radius_m):
                for hid in self._grid.get(cell, ()):
                    h = self._households[hid]
                    if h.lat is None or h.lon is None:  # chỉ hộ có tọa độ vào lưới; phòng khi sổ bị nạp lệch
                        continue
                    d = haversine_m(lat, lon, h.lat, h.lon)
                    if d <= radius_m:
                        found.append((h, d))
            return sorted(found, key=lambda p: (p[1], p[0].household_id))

    # ------------------------------------------------------------------ hết hạn và đợt (F38 US4)
    def expire(self, now: datetime | None = None) -> list[HouseholdStatus]:
        """Ghi sự kiện "hết hạn" cho mỗi hộ có "ở lại, an toàn" đã tới hạn (R-08). Gọi từ ``CommandCenter.tick``.

        Sự kiện mang đúng thời điểm hết hạn, nguồn ``het_han``, người ghi ``he-thong``; hộ sang "mất liên lạc". Đọc
        trạng thái thì hạn đã được áp từ trước, nên sự kiện này chỉ làm lịch sử và nhật ký đầy đủ, không đổi kết quả."""
        with self._c.store.lock:
            now = now or self._c.now()
            written: list[HouseholdStatus] = []
            for hid in sorted(self._households):
                latest = self._latest(hid)
                if (
                    latest is not None
                    and latest.state == HouseholdState.O_LAI_AN_TOAN
                    and latest.expires_at is not None
                    and now >= latest.expires_at
                ):
                    written.append(
                        self.record_status(
                            hid,
                            HouseholdState.MAT_LIEN_LAC,
                            StatusSource.HET_HAN,
                            SYSTEM_ACTOR_ID,
                            latest.expires_at,
                        )
                    )
            return written

    def close_episode(self, actor: Actor, note: str = "") -> str:
        """Người chỉ huy đóng đợt (AC-F38-15): đợt mới bắt đầu với mọi hộ "chưa rõ"; lịch sử đợt cũ giữ nguyên.

        Trả mã đợt vừa đóng. Vai khác: ``RoleDeniedError`` (một bản ghi từ chối, sổ không đổi)."""
        with self._c.store.lock:
            self._c.check_role("household.episode_close", actor, None, "đóng đợt của sổ hộ")
            now = self._c.now()
            old = self.episode
            self._episodes[old.episode_id] = old.model_copy(
                update={"closed_at": now, "closed_by": actor.actor_id}
            )
            new = self._open_episode(old.number + 1)
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="HOUSEHOLD:EPISODE_CLOSED",
                payload={"episode_id": old.episode_id, "next_episode_id": new.episode_id, "note": note},
                at=now,
            )
            return old.episode_id

    # ------------------------------------------------------------------ cho API (có kiểm vai)
    def review_page(self, actor: Actor, page: int, size: int) -> dict[str, Any]:
        self._c.check_role("household.view", actor)
        rows = self.review_queue()
        start = (page - 1) * size
        return {
            "rows": [r.model_dump(mode="json") for r in rows[start : start + size]],
            "total": len(rows),
            "computed_at": self._c.now().isoformat(),
        }

    def coverage_view(self, actor: Actor) -> dict[str, Any]:
        self._c.check_role("household.view", actor)
        return self.coverage().model_dump(mode="json")

    def map_view(self, actor: Actor) -> dict[str, Any]:
        """Tầng hộ của bản đồ (AC-F38-08, AC-F38-18): điểm của hộ trong vùng ngập, tô theo trạng thái. Chỉ mã hộ, thôn,
        số người, trạng thái, cờ không tự di chuyển được và độ phân giải; không tên, không số, không khóa liên lạc."""
        self._c.check_role("household.view", actor)
        with self._c.store.lock:
            now = self._c.now()
            flooded = self._flooded()
            features = [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [h.lon, h.lat]},
                    "properties": {
                        "household_id": h.household_id,
                        "thon": h.thon,
                        "members": h.members,
                        "state": self._effective(h.household_id, now).value,
                        "cannot_self_move": h.cannot_self_move,
                        "location_resolution": h.location_resolution,
                    },
                }
                for h in sorted(self._households.values(), key=lambda h: h.household_id)
                if flooded[h.household_id] and h.lat is not None and h.lon is not None
            ]
            return {"type": "FeatureCollection", "features": features, "computed_at": now.isoformat()}

    # ------------------------------------------------------------------ đề nghị cử người kiểm tra
    def request_check(self, household_id: str, actor: Actor, note: str = "") -> tuple[CheckRequest, bool]:
        """Ghi một đề nghị chờ người chỉ huy. Trả (đề nghị, mới tạo?); hộ đã có đề nghị đang chờ thì trả đề nghị đó.

        Không tạo sự vụ, không đổi trạng thái hộ, không gửi gì ra ngoài. Giao nhiệm vụ thật là việc của F14: chỉ
        ``chi_huy`` giao được, qua POL-004.
        """
        with self._c.store.lock:
            self._c.check_role("household.check_request", actor, None, "đề nghị cử người kiểm tra")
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
