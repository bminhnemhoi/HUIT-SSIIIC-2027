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

from cuunan.auth.permissions import DENIAL_ACTION
from cuunan.domain.enums import ActorKind, IncidentState, Role
from cuunan.domain.households import (
    CONTACT_SOURCES,
    KNOWN_STATES,
    REVIEW_STATES,
    CheckRequest,
    Coverage,
    Episode,
    Household,
    HouseholdLink,
    HouseholdState,
    HouseholdStatus,
    LinkMethod,
    ReviewRow,
    StatusSource,
)
from cuunan.domain.state_machine import Actor
from cuunan.geo import pluscode
from cuunan.geo.coords import haversine_m
from cuunan.geo.grid import Cell, cell_of, cells_within
from cuunan.geo.precision import is_precise
from cuunan.ledger.redact import redact_free_text
from cuunan.service.center import NotFoundError, TeamActionError

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

SAFE_STAY_VALID_FOR = timedelta(hours=6)  # [Mục tiêu] hạn mặc định của "ở lại, an toàn" (#13 mục 6.1)
# F38 US8: cặp (trạng thái, nguồn) bàn trực được ghi tay. "Cần hỗ trợ" chỉ đi kèm một sự vụ (gắn hoặc "đi kiểm tra"),
# "đã kiểm tra" chỉ do đội ghi qua thẻ (F15), "hết hạn", "sự vụ đóng" và "sự vụ mở" là của hệ thống.
MANUAL_SOURCES: dict[HouseholdState, frozenset[StatusSource]] = {
    HouseholdState.DA_SO_TAN: frozenset(
        {StatusSource.DIEM_SO_TAN, StatusSource.TO_TRUONG, StatusSource.DAN_TRA_LOI, StatusSource.CAN_BO}
    ),
    HouseholdState.O_LAI_AN_TOAN: frozenset(
        {StatusSource.TO_TRUONG, StatusSource.DAN_TRA_LOI, StatusSource.CAN_BO}
    ),
    HouseholdState.MAT_LIEN_LAC: frozenset({StatusSource.TO_TRUONG, StatusSource.CAN_BO}),
    HouseholdState.CHUA_RO: frozenset({StatusSource.CAN_BO}),
}
BULK_MAX = 1000
LINK_RADIUS_M = 100.0  # [Mục tiêu] F38 R-04: bán kính gắn sự vụ với hộ (Q2, chờ Vai A hỏi cán bộ xã)
CANDIDATE_RADIUS_M = 1_000.0  # hộ gần nhất đưa người chọn khi không gắn chắc được
MAX_CANDIDATES = 5
_CLOSED_INCIDENT = frozenset({IncidentState.RESOLVED, IncidentState.REJECTED})
_TEAM_ON_TASK = frozenset({IncidentState.ASSIGNED, IncidentState.EN_ROUTE})
SYSTEM_ACTOR_ID = "he-thong"

_FLAG_LABELS = (
    ("cannot_self_move", "Người không tự di chuyển được"),
    ("lives_alone", "Người già sống một mình"),
    ("single_storey", "Nhà một tầng"),
)


SEEDED = "ban-dau-"  # mã sự kiện của trạng thái ban đầu nạp từ kịch bản


def load_registry_file(path: Path) -> tuple[list[Household], list[HouseholdStatus]]:
    """Đọc ``households.json`` của kịch bản: ``households`` và ``initial_status`` (tùy chọn). Dữ liệu sai thì ném lỗi."""
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    households = [Household.model_validate(h) for h in raw.get("households", [])]
    statuses = [
        HouseholdStatus.model_validate({"event_id": f"{SEEDED}{i:04d}", **s})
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
        self._unseen: set[str] = set()
        self._events: dict[str, list[HouseholdStatus]] = {}
        self._requests: dict[str, CheckRequest] = {}  # request_id → đề nghị
        self._episodes: dict[str, Episode] = {}  # mọi đợt, đợt đang mở là đợt chưa có closed_at
        self._flood_key: tuple[int, str] | None = None  # lớp ngập đã dùng để tính _in_flood
        self._grid: dict[Cell, list[str]] = {}  # ô lưới 200 m → mã hộ có tọa độ trong ô
        self._links: list[HouseholdLink] = []  # chỉ ghi thêm; gỡ gắn thì thay bản ghi bằng bản active=False
        # Sự kiện ngay trước lần gắn (mã hộ, mã sự vụ) → sự kiện đó (None: hộ chưa có sự kiện), để gỡ gắn khôi phục được
        self._before_link: dict[tuple[str, str], HouseholdStatus | None] = {}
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
            self._links.clear()
            self._before_link.clear()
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
            self._unseen = {
                hid
                for hid, h in self._households.items()
                if h.lat is not None and h.lon is not None and not flood.covers(h.lat, h.lon)
            }
            self._flood_key = key
        return self._in_flood

    def _outside_image(self) -> set[str]:
        """Hộ có tọa độ mà nằm ngoài vùng phủ của ảnh vệ tinh: chưa biết có ngập hay không (F10 AC-F10-16)."""
        self._flooded()
        return self._unseen

    def in_flood(self, household_id: str) -> bool:
        """Hộ đang nằm trong vùng ngập của lớp ngập hiện tại."""
        with self._c.store.lock:
            return self._flooded().get(household_id, False)

    def household(self, household_id: str) -> Household:
        """Hộ theo mã; hộ lạ thì ``NotFoundError``."""
        with self._c.store.lock:
            return self._household(household_id)

    def _household(self, household_id: str) -> Household:
        try:
            return self._households[household_id]
        except KeyError:
            raise NotFoundError(household_id) from None

    def _in_scope(self, op: str, actor: Actor, household_id: str) -> Household:
        """Hộ có trong sổ (không thì ``NotFoundError``) và thuộc xã của người gọi (F26 FR-012)."""
        household = self._household(household_id)
        self._c.check_household_scope(op, actor, household_id, household.commune_code)
        return household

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
        actor_kind: ActorKind | None = None,
        note: str = "",
    ) -> HouseholdStatus:
        """Ghi một sự kiện trạng thái (chỉ ghi thêm) và một dòng ``HOUSEHOLD:STATUS`` vào nhật ký.

        "Ở lại, an toàn" không kèm hạn thì lấy ``SAFE_STAY_VALID_FOR`` kể từ ``at``. Hộ lạ: ``NotFoundError``.
        """
        if state == HouseholdState.O_LAI_AN_TOAN and expires_at is None:
            expires_at = at + SAFE_STAY_VALID_FOR
        with self._c.store.lock:
            self._household(household_id)
            if (
                state == HouseholdState.DA_KIEM_TRA
                and source == StatusSource.DOI_DANH_DAU
                and incident_id is not None
            ):
                # contracts/check-incident.md "Hai đường cùng nguồn doi_danh_dau", ý 1: khóa (mã hộ, mã sự vụ)
                done = self._team_checked(household_id, incident_id)
                if done is not None:
                    return done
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
            if state not in REVIEW_STATES:
                self._close_requests(household_id)
            payload: dict[str, Any] = {
                "household_id": household_id,
                "state": state.value,
                "source": source.value,
                "expires_at": expires_at.isoformat() if expires_at else None,
            }
            if incident_id:
                payload["incident_id"] = incident_id
            if note:
                payload["note"] = note  # nhật ký tự che PII trong ghi chú (ledger/redact.py)
            if actor_kind is None:
                actor_kind = ActorKind.SYSTEM if source == StatusSource.HET_HAN else ActorKind.HUMAN
            self._c.ledger.append(
                actor_kind=actor_kind,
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
        """Hộ trong vùng ngập chưa rõ tình trạng hoặc đã mất liên lạc, đã xếp theo thứ tự rà soát.

        Sau mọi hộ đang ở vùng ngập thật là hộ của danh sách theo dõi mô phỏng (F40, ``basis = mo_phong``) còn chưa rõ, theo
        cùng thứ tự: hộ sắp ngập cần được gọi trước, nhưng không chen lên trên hộ đang ngập. Cuối hàng là hộ nằm ngoài ảnh
        vệ tinh (``basis = ngoai_anh``): lớp ngập không nói gì về họ, và thiếu bằng chứng không phải là an toàn (FR-002).
        Họ không vào độ phủ."""
        with self._c.store.lock:
            now = now or self._c.now()
            open_requests = {r.household_id: r.request_id for r in self._requests.values()}
            picked: list[tuple[Household, HouseholdState]] = []
            flooded = self._flooded()
            simulated = self._c.sandbox.active_ids()
            unseen = self._outside_image()

            def rank(hid: str) -> int:
                return 0 if flooded[hid] else 1 if hid in simulated else 2

            for hid, h in self._households.items():
                if not flooded[hid] and hid not in simulated and hid not in unseen:
                    continue
                state = self._effective(hid, now)
                if state in REVIEW_STATES:
                    picked.append((h, state))
            picked.sort(key=lambda p: (rank(p[0].household_id), self._order_key(p[0])))
            checks = {
                hid: self.open_check_incident(hid)
                for hid in {lk.household_id for lk in self._links if lk.active}
            }
            checkin = getattr(self._c, "checkin", None)  # F32 T039: "không trả lời điểm danh lúc HH:MM"
            return [
                self._row(
                    h,
                    state,
                    now,
                    open_requests.get(h.household_id),
                    checks.get(h.household_id),
                    checkin.silent_note(h.household_id) if checkin is not None else None,
                    None if flooded[h.household_id] else simulated.get(h.household_id),
                    outside_image=rank(h.household_id) == 2,
                )
                for h, state in picked
            ]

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
    def _row(
        h: Household,
        state: HouseholdState,
        now: datetime,
        request_id: str | None,
        check_id: str | None = None,
        checkin_note: str | None = None,
        simulated_delta_cm: int | None = None,
        *,
        outside_image: bool = False,
    ) -> ReviewRow:
        flags = [label for attr, label in _FLAG_LABELS if getattr(h, attr)]
        silent = (
            None
            if h.last_contact_at is None
            else max(0, int((now - h.last_contact_at).total_seconds() // 60))
        )
        parts = [flags[0], *(f[0].lower() + f[1:] for f in flags[1:])] if flags else []
        parts.append(_silence_vi(silent))
        if checkin_note:
            parts.append(checkin_note)
        why = (
            "ngoài ảnh vệ tinh, chưa biết có ngập"
            if outside_image
            else f"theo mô phỏng {simulated_delta_cm:+d} cm"
            if simulated_delta_cm is not None
            else None
        )
        if why is not None:
            parts = [why, parts[0][0].upper() + parts[0][1:], *parts[1:]]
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
            open_check_incident_id=check_id,  # F38: sự vụ kiểm tra đang mở của hộ, nếu có
            basis="ngoai_anh" if outside_image else "vung_ngap" if simulated_delta_cm is None else "mo_phong",
            simulated_stage_delta_cm=simulated_delta_cm,
        )

    def coverage(self, now: datetime | None = None, *, viewer: Actor | None = None) -> Coverage:
        """Số hộ trong vùng ngập đã rõ tình trạng trên số hộ trong vùng ngập. Hộ ngoài vùng ngập không tính.

        ``viewer``: chỉ tính hộ thuộc xã của người xem (F26 FR-012; demo hay ``None`` thì cả sổ)."""
        with self._c.store.lock:
            now = now or self._c.now()
            flooded = self._flooded()
            in_flood = [
                hid
                for hid, h in self._households.items()
                if flooded[hid] and self._c.sees_commune(viewer, h.commune_code)
            ]
            outside = sum(  # ngoài ảnh là chưa biết, không phải không ngập (F10 AC-F10-16)
                self._c.sees_commune(viewer, self._households[hid].commune_code)
                for hid in self._outside_image()
            )
            known = sum(1 for hid in in_flood if self._effective(hid, now) in KNOWN_STATES)
            ratio = known / len(in_flood) if in_flood else None
            if not self._households:
                label = "Chưa có sổ hộ"
            elif ratio is None:
                label = "Chưa có hộ nào trong vùng ngập"
            else:
                label = f"{round(ratio * 100)}% ({known}/{len(in_flood)} hộ trong vùng ngập đã rõ tình trạng)"
            if outside:
                label += f". {outside} hộ ở ngoài ảnh vệ tinh, chưa biết có ngập hay không"
            return Coverage(
                known=known,
                in_flood=len(in_flood),
                outside_image=outside,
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
        trạng thái thì hạn đã được áp từ trước, nên sự kiện này chỉ làm lịch sử và nhật ký đầy đủ, không đổi kết quả.

        Trạng thái ban đầu của kịch bản mang giờ kịch bản, nên chỉ ghi hết hạn khi kịch bản đã được phát. Ghi theo giờ máy
        lúc bàn trực còn trống thì nhật ký có dòng muộn hơn giờ gốc, và trình phát từ chối phát (F04 AC-F04-11)."""
        with self._c.store.lock:
            now = now or self._c.now()
            written: list[HouseholdStatus] = []
            played = self._c.data_scenario is not None
            for hid in sorted(self._households):
                latest = self._latest(hid)
                if (
                    latest is not None
                    and (played or not latest.event_id.startswith(SEEDED))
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
            self._requests.clear()  # đề nghị thuộc đợt vừa đóng; đợt mới có đề nghị mới
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="HOUSEHOLD:EPISODE_CLOSED",
                payload={"episode_id": old.episode_id, "next_episode_id": new.episode_id, "note": note},
                at=now,
            )
            self._c.sandbox.expire(old.episode_id, actor)
            return old.episode_id

    # ------------------------------------------------------------------ cho API (có kiểm vai)
    def review_page(self, actor: Actor, page: int, size: int) -> dict[str, Any]:
        self._c.check_role("household.view", actor)
        rows = [r for r in self.review_queue() if self._c.sees_commune(actor, r.commune_code)]  # F26 FR-012
        start = (page - 1) * size
        return {
            "rows": [r.model_dump(mode="json") for r in rows[start : start + size]],
            "total": len(rows),
            "computed_at": self._c.now().isoformat(),
        }

    def coverage_view(self, actor: Actor) -> dict[str, Any]:
        self._c.check_role("household.view", actor)
        return self.coverage(viewer=actor).model_dump(mode="json")

    def map_view(self, actor: Actor) -> dict[str, Any]:
        """Tầng hộ của bản đồ (AC-F38-08, AC-F38-18): điểm của hộ trong vùng ngập, tô theo trạng thái. Hộ ngoài ảnh vệ
        tinh cũng có mặt như ở hàng rà soát (``outside_image``): chưa biết có ngập thì không được giấu khỏi bản đồ. Chỉ mã
        hộ, thôn, số người, trạng thái, cờ không tự di chuyển được và độ phân giải; không tên, không số, không khóa liên lạc."""
        self._c.check_role("household.view", actor)
        with self._c.store.lock:
            now = self._c.now()
            flooded, outside = self._flooded(), self._outside_image()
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
                        "outside_image": h.household_id in outside,
                    },
                }
                for h in sorted(self._households.values(), key=lambda h: h.household_id)
                if (flooded[h.household_id] or h.household_id in outside)
                and h.lat is not None
                and h.lon is not None
                and self._c.sees_commune(actor, h.commune_code)  # F26 FR-012
            ]
            return {"type": "FeatureCollection", "features": features, "computed_at": now.isoformat()}

    # ------------------------------------------------------------------ đề nghị cử người kiểm tra
    def request_check(self, household_id: str, actor: Actor, note: str = "") -> tuple[CheckRequest, bool]:
        """Ghi một đề nghị chờ người chỉ huy. Trả (đề nghị, mới tạo?); hộ đã có đề nghị đang chờ thì trả đề nghị đó.

        Không tạo sự vụ, không đổi trạng thái hộ, không gửi gì ra ngoài. Người chỉ huy đồng ý bằng nút "Đi kiểm tra" (F38,
        ``create_check_incident``); từ đó giao nhiệm vụ là việc của F14: chỉ ``chi_huy`` giao được, qua POL-004. Đề nghị hết
        việc khi hộ có sự vụ hoặc đã rõ tình trạng (``_close_requests``), nên hộ mất liên lạc lại thì đề nghị lại được.
        Hộ đã rõ tình trạng hoặc đang có sự vụ mở: ``ValueError``, vì đề nghị đó không ai cần quyết.
        """
        with self._c.store.lock:
            self._c.check_role("household.check_request", actor, None, "đề nghị cử người kiểm tra")
            self._in_scope("household.check_request", actor, household_id)
            for existing in self._requests.values():
                if existing.household_id == household_id:
                    return existing, False
            if (iid := self._open_incident_of(household_id)) is not None:
                raise ValueError(
                    f"Hộ {household_id} đang gắn với sự vụ {iid} chưa đóng: theo dõi ở sự vụ đó, không cần đề nghị thêm."
                )
            if self._effective(household_id, self._c.now()) not in REVIEW_STATES:
                raise ValueError(
                    f"Hộ {household_id} đã rõ tình trạng, không còn trong hàng rà soát. Nếu chưa chắc, ghi lại tình trạng "
                    "của hộ rồi đề nghị."
                )
            note = redact_free_text(
                note
            )  # người chỉ huy đọc lại ghi chú này: không giữ số điện thoại, tên người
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

    def _close_requests(self, household_id: str) -> None:
        """Đề nghị của hộ hết việc. Không ghi thêm vào nhật ký: sự kiện làm nó hết việc đã có bản ghi riêng."""
        for rid in [r.request_id for r in self._requests.values() if r.household_id == household_id]:
            del self._requests[rid]

    def waiting_checks(self, actor: Actor) -> list[dict[str, Any]]:
        """``GET /api/households/check-requests``: đề nghị đang chờ người chỉ huy, theo thứ tự của hàng rà soát; ai đề nghị,
        lúc nào, vì sao, và lý do hộ nằm trong hàng. Chỉ hộ thuộc xã của người xem (F26 FR-012)."""
        self._c.check_role("household.view", actor)
        with self._c.store.lock:
            now = self._c.now()
            by_household = {r.household_id: r for r in self._requests.values()}
            homes = [self._households[hid] for hid in by_household if hid in self._households]
            out: list[dict[str, Any]] = []
            for h in sorted(homes, key=self._order_key):
                if not self._c.sees_commune(actor, h.commune_code):
                    continue
                req = by_household[h.household_id]
                row = self._row(h, self._effective(h.household_id, now), now, req.request_id)
                about = row.model_dump(
                    mode="json",
                    include={
                        "commune_code",
                        "thon",
                        "members",
                        "flags",
                        "state",
                        "silent_minutes",
                        "reason_vi",
                    },
                )
                out.append({**req.model_dump(mode="json"), **about})
            return out

    # ------------------------------------------------------------------ bàn trực ghi tình trạng (F38 US8)
    def open_incidents(self, household_id: str) -> list[str]:
        """Mọi sự vụ chưa đóng đang gắn với hộ, theo thứ tự gắn (F32 AC-F32-13: cờ "cùng hộ")."""
        with self._c.store.lock:
            out: list[str] = []
            for lk in self._links:
                if lk.household_id != household_id or not lk.active or lk.incident_id in out:
                    continue
                inc = self._c.store.incidents.get(lk.incident_id)
                if inc is not None and inc.state not in _CLOSED_INCIDENT:
                    out.append(lk.incident_id)
            return out

    def open_incident(self, household_id: str) -> str | None:
        """Sự vụ chưa đóng đang gắn với hộ, nếu có (F32 R-02: hộ có sự vụ mở không nhận tin điểm danh)."""
        with self._c.store.lock:
            return self._open_incident_of(household_id)

    def _open_incident_of(self, household_id: str) -> str | None:
        """Sự vụ chưa đóng đang gắn với hộ, nếu có."""
        for lk in reversed(self._links):
            if lk.household_id == household_id and lk.active:
                inc = self._c.store.incidents.get(lk.incident_id)
                if inc is not None and inc.state not in _CLOSED_INCIDENT:
                    return lk.incident_id
        return None

    def write_status(
        self, household_id: str, state: HouseholdState, source: StatusSource, actor: Actor, note: str = ""
    ) -> HouseholdStatus:
        """``POST /api/households/{id}/status`` (AC-F38-23, AC-F38-25): người ghi là cán bộ, nguồn là nơi tin đến.

        Sai vai: ``RoleDeniedError``. Cặp trạng thái và nguồn không ghi tay được: ``ValueError``. "Ở lại, an toàn" cho hộ
        đang gắn với một sự vụ mở là mâu thuẫn: ``ValueError`` nêu sự vụ đó, không ghi (contracts/household-api.md)."""
        with self._c.store.lock:
            self._c.check_role("household.status", actor, None, "ghi tình trạng hộ")
            self._in_scope("household.status", actor, household_id)
            if source not in MANUAL_SOURCES.get(state, frozenset()):
                raise ValueError(f"không ghi tay được trạng thái {state.value} với nguồn {source.value}")
            if (
                state == HouseholdState.O_LAI_AN_TOAN
                and (iid := self._open_incident_of(household_id)) is not None
            ):
                raise ValueError(
                    f'Hộ {household_id} đang gắn với sự vụ {iid} chưa đóng: không ghi "ở lại, an toàn". Đóng sự vụ đó '
                    "trước (gọi lại xác nhận an toàn) nếu đúng là hộ đã ổn."
                )
            return self.record_status(
                household_id, state, source, actor.actor_id, self._c.now(), actor_kind=actor.kind, note=note
            )

    def bulk_status(
        self,
        household_ids: list[str],
        state: HouseholdState,
        source: StatusSource,
        actor: Actor,
        note: str = "",
    ) -> dict[str, list[str]]:
        """Ghi theo danh sách ở điểm sơ tán (AC-F38-24): mã không có trong sổ được trả lại, không bỏ qua lặng lẽ."""
        with self._c.store.lock:
            self._c.check_role("household.status", actor, None, "ghi tình trạng hộ")
            if source not in MANUAL_SOURCES.get(state, frozenset()):
                raise ValueError(f"không ghi tay được trạng thái {state.value} với nguồn {source.value}")
            if len(household_ids) > BULK_MAX:
                raise ValueError(f"tối đa {BULK_MAX} mã hộ một lần")
            for (
                hid
            ) in household_ids:  # F26 FR-012: cả lô bị từ chối trước khi ghi hộ nào, không ghi nửa chừng
                if hid in self._households:
                    self._in_scope("household.status", actor, hid)
            updated: list[str] = []
            unknown: list[str] = []
            seen: set[str] = set()
            for hid in household_ids:
                if hid in seen:
                    continue
                seen.add(hid)
                if hid not in self._households:
                    unknown.append(hid)
                    continue
                self.record_status(
                    hid, state, source, actor.actor_id, self._c.now(), actor_kind=actor.kind, note=note
                )
                updated.append(hid)
            return {"updated": updated, "unknown_ids": unknown}

    # ------------------------------------------------------------------ gắn sự vụ với hộ (F38 US7, R-04)
    def links_for(self, incident_id: str) -> list[HouseholdLink]:
        """Các liên kết còn hiệu lực của một sự vụ, theo thứ tự gắn."""
        with self._c.store.lock:
            return [lk for lk in self._links if lk.incident_id == incident_id and lk.active]

    def check_label(self, incident_id: str) -> dict[str, str] | None:
        """Nhãn "Kiểm tra hộ" của sự vụ kiểm tra (AC-F38-11), hoặc None với sự vụ thường."""
        with self._c.store.lock:
            check = next(
                (
                    lk
                    for lk in self._links
                    if lk.incident_id == incident_id and lk.method == "kiem_tra" and lk.active
                ),
                None,
            )
            return (
                {"household_id": check.household_id, "label_vi": "Kiểm tra hộ"} if check is not None else None
            )

    def _active_link(self, household_id: str, incident_id: str) -> HouseholdLink | None:
        return next(
            (
                lk
                for lk in self._links
                if lk.household_id == household_id and lk.incident_id == incident_id and lk.active
            ),
            None,
        )

    def open_check_incident(self, household_id: str) -> str | None:
        """Sự vụ kiểm tra đang mở của hộ (liên kết ``kiem_tra`` còn hiệu lực, sự vụ chưa đóng), nếu có."""
        with self._c.store.lock:
            for lk in reversed(self._links):
                if lk.household_id == household_id and lk.method == "kiem_tra" and lk.active:
                    inc = self._c.store.incidents.get(lk.incident_id)
                    if inc is not None and inc.state not in _CLOSED_INCIDENT:
                        return lk.incident_id
            return None

    def link(
        self,
        household_id: str,
        incident_id: str,
        method: LinkMethod,
        actor_id: str,
        *,
        actor_kind: ActorKind = ActorKind.HUMAN,
        distance_m: float | None = None,
    ) -> HouseholdLink:
        """Gắn sự vụ với hộ: một bản ghi ``HOUSEHOLD:LINK`` và hộ sang "cần hỗ trợ" kèm mã sự vụ (AC-F38-14).

        Đã gắn rồi thì trả liên kết cũ, không ghi gì thêm. Nhật ký chỉ có mã hộ, mã sự vụ, cách gắn và khoảng cách; không
        tọa độ (AC-F02-10)."""
        with self._c.store.lock:
            self._household(household_id)
            existing = self._active_link(household_id, incident_id)
            if existing is not None:
                return existing
            now = self._c.now()
            lk = HouseholdLink(
                household_id=household_id,
                incident_id=incident_id,
                method=method,
                distance_m=round(distance_m, 1) if distance_m is not None else None,
                actor_id=actor_id,
                at=now,
            )
            self._before_link[(household_id, incident_id)] = self._latest(household_id)
            self._links.append(lk)
            self._c.ledger.append(
                actor_kind=actor_kind,
                actor_id=actor_id,
                action="HOUSEHOLD:LINK",
                incident_id=incident_id,
                payload={
                    "household_id": household_id,
                    "incident_id": incident_id,
                    "method": method,
                    "distance_m": lk.distance_m,
                },
                at=now,
            )
            self.record_status(
                household_id,
                HouseholdState.CAN_HO_TRO,
                StatusSource.SU_VU_MO,
                actor_id,
                now,
                incident_id=incident_id,
                actor_kind=actor_kind,
            )
            return lk

    def auto_link(self, incident_id: str) -> HouseholdLink | None:
        """Gắn tự động khi tọa độ của sự vụ đúng tới bán kính gắn: chỉ khi đúng MỘT hộ trong bán kính (R-04, AC-F38-20).

        Hỏi bán kính sai số, không hỏi nhãn: tin "số nhà 12 xã Hòa Thịnh" có nhãn số nhà mà tọa độ mới là tâm xã (F38 T056).

        Không có hộ, hoặc có hai hộ trở lên, thì không gắn: bàn trực chọn trong danh sách ứng viên (AC-F38-21). Sự vụ đã
        có liên kết thì không gắn thêm."""
        with self._c.store.lock:
            inc = self._c.store.incidents.get(incident_id)
            if inc is None or inc.state in _CLOSED_INCIDENT or self.links_for(incident_id):
                return None
            loc = inc.location
            if loc.lat is None or loc.lon is None or loc.in_area is False:
                return None
            if not is_precise(loc, LINK_RADIUS_M):
                return None
            near = self.nearby(loc.lat, loc.lon, LINK_RADIUS_M)
            if len(near) != 1:
                return None
            h, d = near[0]
            return self.link(
                h.household_id,
                incident_id,
                "khoang_cach",
                "he-thong",
                actor_kind=ActorKind.SYSTEM,
                distance_m=d,
            )

    def candidates(self, incident_id: str, actor: Actor) -> list[dict[str, Any]]:
        """Tối đa năm hộ gần nhất để bàn trực chọn khi không gắn chắc được (AC-F38-21). Không tọa độ, không danh tính."""
        self._c.check_role("household.view", actor, incident_id)
        with self._c.store.lock:
            loc = self._c.incident(incident_id).location
            if loc.lat is None or loc.lon is None:
                return []
            near = self.nearby(loc.lat, loc.lon, CANDIDATE_RADIUS_M)[:MAX_CANDIDATES]
            return [
                {"household_id": h.household_id, "thon": h.thon, "distance_m": round(d, 1)} for h, d in near
            ]

    def link_manual(self, incident_id: str, household_id: str, actor: Actor) -> HouseholdLink:
        """Bàn trực chọn hộ cho sự vụ (cách gắn ``nguoi_chon``, AC-F38-21)."""
        with self._c.store.lock:
            self._c.check_role("household.link", actor, incident_id, "gắn sự vụ với hộ")
            inc = self._c.incident(incident_id)
            if inc.state in _CLOSED_INCIDENT:
                raise ValueError("sự vụ đã đóng, không gắn thêm hộ")
            if household_id in self._households:  # F26 FR-012: hộ cũng phải thuộc xã của người gắn
                self._in_scope("household.link", actor, household_id)
            return self.link(household_id, incident_id, "nguoi_chon", actor.actor_id, actor_kind=actor.kind)

    def unlink(self, incident_id: str, household_id: str, actor: Actor, reason: str) -> HouseholdState:
        """Gỡ gắn: hộ về trạng thái ngay trước lần gắn, một bản ghi ``HOUSEHOLD:UNLINK`` kèm lý do (AC-F38-22)."""
        with self._c.store.lock:
            self._c.check_role("household.link", actor, incident_id, "gỡ gắn sự vụ với hộ")
            if household_id in self._households:
                self._in_scope("household.link", actor, household_id)
            lk = self._active_link(household_id, incident_id)
            if lk is None:
                raise NotFoundError(f"{household_id} không gắn với {incident_id}")
            self._links[self._links.index(lk)] = lk.model_copy(update={"active": False})
            now = self._c.now()
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="HOUSEHOLD:UNLINK",
                incident_id=incident_id,
                payload={"household_id": household_id, "incident_id": incident_id, "reason": reason},
                at=now,
            )
            before = self._before_link.pop((household_id, incident_id), None)
            if before is None:
                self.record_status(
                    household_id, HouseholdState.CHUA_RO, StatusSource.CAN_BO, actor.actor_id, now
                )
            else:
                self.record_status(
                    household_id,
                    before.state,
                    StatusSource.CAN_BO,
                    actor.actor_id,
                    now,
                    expires_at=before.expires_at,
                    incident_id=before.incident_id,
                )
            return self._effective(household_id, now)

    def card_scope(self, incident_id: str) -> list[dict[str, Any]]:
        """Hộ trong phạm vi một thẻ nhiệm vụ (F15 T028): hộ gắn với sự vụ của thẻ, kèm Plus Code để đội tìm nhà.

        Chỉ mã hộ, thôn, số người, cờ không tự di chuyển được, Plus Code và việc đội đã đánh dấu chưa; không tọa độ thô,
        không danh tính."""
        with self._c.store.lock:
            rows = []
            for lk in self.links_for(incident_id):
                h = self._household(lk.household_id)
                code = pluscode.encode(h.lat, h.lon) if h.lat is not None and h.lon is not None else None
                rows.append(
                    {
                        "household_id": h.household_id,
                        "thon": h.thon,
                        "members": h.members,
                        "cannot_self_move": h.cannot_self_move,
                        "plus_code": code,
                        "state": self._effective(h.household_id, self._c.now()).value,
                        "checked": self._team_checked(h.household_id, incident_id) is not None,
                    }
                )
            return rows

    def move_links(self, from_id: str, to_id: str, actor: Actor) -> list[HouseholdLink]:
        """Người trực gộp tay ``from_id`` vào ``to_id``: liên kết hộ đi theo các tin, không đóng theo sự vụ bị gộp.

        Gọi TRƯỚC khi sự vụ bị gộp sang ``REJECTED``, để bước đồng bộ khi đóng không đưa hộ về "chưa rõ". Mỗi liên kết
        dời là một ``HOUSEHOLD:LINK`` mới có ``from_incident_id``; hộ đang "cần hỗ trợ" theo sự vụ cũ thì trỏ sang sự vụ
        được giữ."""
        with self._c.store.lock:
            now = self._c.now()
            moved: list[HouseholdLink] = []
            for lk in self.links_for(from_id):
                self._links[self._links.index(lk)] = lk.model_copy(update={"active": False})
                before = self._before_link.pop((lk.household_id, from_id), None)
                if self._active_link(lk.household_id, to_id) is not None:
                    continue
                new = lk.model_copy(update={"incident_id": to_id, "actor_id": actor.actor_id, "at": now})
                self._links.append(new)
                self._before_link[(lk.household_id, to_id)] = before
                self._c.ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action="HOUSEHOLD:LINK",
                    incident_id=to_id,
                    payload={
                        "household_id": lk.household_id,
                        "incident_id": to_id,
                        "method": lk.method,
                        "distance_m": lk.distance_m,
                        "from_incident_id": from_id,
                    },
                    at=now,
                )
                latest = self._latest(lk.household_id)
                if (
                    latest is not None
                    and latest.state == HouseholdState.CAN_HO_TRO
                    and latest.incident_id == from_id
                ):
                    self.record_status(
                        lk.household_id,
                        HouseholdState.CAN_HO_TRO,
                        StatusSource.SU_VU_MO,
                        actor.actor_id,
                        now,
                        incident_id=to_id,
                        actor_kind=actor.kind,
                    )
                moved.append(new)
            return moved

    # ------------------------------------------------------------------ hộ theo sự vụ (F38 US3, US4)
    def on_incident_closed(self, incident_id: str, actor: Actor) -> None:
        """Sự vụ gắn với hộ vừa đóng (contracts/check-incident.md, AC-F38-13, AC-F38-14, AC-F38-28, AC-F38-29).

        * ``RESOLVED`` do đội trưởng báo: "đã kiểm tra", nguồn ``doi_danh_dau``.
        * ``RESOLVED`` theo đường khác (gọi lại, người dân báo an toàn): "ở lại, an toàn" với hạn mới, nguồn
          ``su_vu_dong``.
        * ``REJECTED``: "chưa rõ", nguồn ``su_vu_dong``.

        Hộ đã có dấu "đã kiểm tra" của đội cho đúng sự vụ này giữ nguyên, không thêm sự kiện: dấu thực địa không bị
        đảo ngược."""
        with self._c.store.lock:
            inc = self._c.store.incidents.get(incident_id)
            if inc is None or inc.state not in _CLOSED_INCIDENT:
                return
            now = self._c.now()
            for lk in self.links_for(incident_id):
                hid = lk.household_id
                if self._team_checked(hid, incident_id):
                    continue
                kind = actor.kind
                if inc.state == IncidentState.REJECTED:
                    self.record_status(
                        hid,
                        HouseholdState.CHUA_RO,
                        StatusSource.SU_VU_DONG,
                        actor.actor_id,
                        now,
                        actor_kind=kind,
                    )
                elif actor.role == Role.DOI_TRUONG:
                    self.record_status(
                        hid,
                        HouseholdState.DA_KIEM_TRA,
                        StatusSource.DOI_DANH_DAU,
                        actor.actor_id,
                        now,
                        incident_id=incident_id,
                        actor_kind=kind,
                    )
                else:
                    self.record_status(
                        hid,
                        HouseholdState.O_LAI_AN_TOAN,
                        StatusSource.SU_VU_DONG,
                        actor.actor_id,
                        now,
                        actor_kind=kind,
                    )

    def _team_checked(self, household_id: str, incident_id: str) -> HouseholdStatus | None:
        latest = self._latest(household_id)
        if (
            latest is not None
            and latest.state == HouseholdState.DA_KIEM_TRA
            and latest.source == StatusSource.DOI_DANH_DAU
            and latest.incident_id == incident_id
        ):
            return latest
        return None

    def mark_checked_by_team(
        self,
        household_id: str,
        incident_id: str,
        team_id: str,
        actor: Actor,
        *,
        card_team_id: str | None = None,
        card_revoked: bool = False,
    ) -> HouseholdStatus:
        """Đường ghi của F15 (nút "Đã kiểm tra" từng nhà trên thẻ): F38 T055, AC-F38-26, AC-F38-27, AC-F38-28.

        Chỉ ``doi_truong`` của đúng đội đang được giao sự vụ chứa hộ ghi được (``team_id`` là đội của người bấm; đi qua thẻ
        thì đội của thẻ cũng phải trùng). Sai vai: ``RoleDeniedError``. Sai đội, thẻ đã thu hồi hay hộ không thuộc sự vụ:
        ``TeamActionError`` kèm đúng một bản ghi ``AUTH:TU_CHOI`` lý do ``pham_vi_doi`` (F26) và ``chi_tiet``; sổ hộ không
        đổi. Ghi lặp cho cùng hộ và sự vụ trả sự kiện cũ, không ghi thêm."""
        with self._c.store.lock:
            self._c.check_role("household.mark_checked", actor, incident_id, "đánh dấu đã kiểm tra hộ")
            self._household(household_id)
            inc = self._c.incident(incident_id)
            own = inc.assigned_team_id == team_id and card_team_id in (None, team_id)
            done = self._team_checked(household_id, incident_id)
            if done is not None and own and not card_revoked:
                return done  # ý 3, 4: đường A đến trước hoặc bấm lặp: trả trạng thái hiện tại, không ghi thêm
            reason: str | None = None
            msg = ""
            if card_revoked or inc.assigned_team_id is None or inc.state not in _TEAM_ON_TASK:
                reason, msg = "the_thu_hoi", "Nhiệm vụ này đã kết thúc hoặc đã chuyển đội khác."
            elif not own:
                reason, msg = "sai_doi", "Nhiệm vụ này đã giao cho đội khác. Liên hệ bàn trực nếu cần."
            elif self._active_link(household_id, incident_id) is None:
                reason, msg = (
                    "ho_khong_thuoc_su_vu",
                    "Hộ này không thuộc nhiệm vụ của đội. Liên hệ bàn trực nếu cần.",
                )
            if reason is not None:
                self._c.ledger.append(
                    actor_kind=actor.kind,
                    actor_id=actor.actor_id,
                    action=DENIAL_ACTION,
                    incident_id=incident_id,
                    payload={
                        "op": "household.mark_checked",
                        "role": actor.role.value if actor.role else None,
                        "required_roles": [Role.DOI_TRUONG.value],
                        "reason": "pham_vi_doi",
                        "chi_tiet": reason,
                        "household_id": household_id,
                        "team_id": team_id,
                    },
                    at=self._c.now(),
                )
                raise TeamActionError("HOUSEHOLD:" + reason.upper(), msg, 403)
            return self.record_status(
                household_id,
                HouseholdState.DA_KIEM_TRA,
                StatusSource.DOI_DANH_DAU,
                actor.actor_id,
                self._c.now(),
                incident_id=incident_id,
            )
