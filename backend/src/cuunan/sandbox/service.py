"""Sa bàn của một phiên vận hành (F40 T022, T040, T041): phần đọc cho màn hình và danh sách theo dõi mô phỏng.

Chỉ một thao tác có hậu quả: người chỉ huy chốt danh sách hộ cần rà soát trước khi nước tới. Danh sách chỉ thêm dòng gợi ý vào
hàng rà soát của F38 (``active_ids``); mô-đun này không tạo sự vụ, không gửi tin, không điều đội.

Phạm vi xã (F26 FR-012): số hộ, danh sách hộ và danh sách theo dõi chỉ gồm hộ của xã người gọi. ``commune_code`` của danh
sách là các mã xã của tài khoản đã chốt; chế độ demo không có xã nên ghi ``tat_ca``.
"""

from __future__ import annotations

import hashlib
import json
import threading
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from cuunan.domain.enums import ActorKind
from cuunan.domain.households import REVIEW_STATES
from cuunan.domain.models import new_id
from cuunan.domain.state_machine import Actor
from cuunan.geo.coords import FloodLayer
from cuunan.sandbox.baseline import fit_baseline
from cuunan.sandbox.dataset import SandboxData
from cuunan.sandbox.engine import Curves, LocatedHome, locate, stage_result
from cuunan.sandbox.models import (
    DELTA_MAX_CM,
    DELTA_MIN_CM,
    FIT_THRESHOLD,
    ROOF_RISK_DEPTH_CM,
    STEP_CM,
    FloodStageResult,
    SimulatedWatch,
    StageBaseline,
    WatchPreview,
)
from cuunan.service.center import TeamActionError

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

EVERYWHERE = "tat_ca"
EndReason = Literal["bi_thay", "bi_xoa", "dong_dot"]


@dataclass(frozen=True)
class _Model:
    data: SandboxData
    curves: Curves
    baseline: StageBaseline


class SandboxService:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._watches: dict[str, SimulatedWatch] = {}
        self._lock = threading.Lock()  # tính đường cong ngoài khóa kho: lần đầu mất vài trăm mili giây
        self._data: tuple[tuple[Path, int, int], SandboxData] | None = None
        self._curves: tuple[tuple[str, int], Curves] | None = None
        self._baseline: tuple[tuple[str, FloodLayer], StageBaseline] | None = None

    # ------------------------------------------------------------------ mô hình (nạp khi cần, tính lại khi đầu vào đổi)
    def _model(self) -> _Model:
        """Gói dữ liệu, đường cong và mực nền của lớp ngập hiện tại. Thiếu gói: ``SandboxDataError``."""
        c = self._c
        flood, buildings = c.flood, c.silence.buildings()
        with self._lock:
            folder = c.settings.sandbox_folder
            manifest = folder / "manifest.json"
            stamp = manifest.stat() if manifest.exists() else None
            key = (folder, stamp.st_mtime_ns if stamp else 0, stamp.st_size if stamp else 0)
            if self._data is None or self._data[0] != key:
                self._data = None  # gói cũ không được dùng tiếp khi gói mới hỏng
                self._data = (key, SandboxData.load(folder))
            data = self._data[1]
            version = data.dataset.version
            cells_key = (version, hash(frozenset(buildings.items())))
            if self._curves is None or self._curves[0] != cells_key:
                self._curves = (cells_key, Curves.compute(data, buildings))
            if self._baseline is None or self._baseline[0] != (version, flood):
                self._baseline = ((version, flood), fit_baseline(data, flood, c.now()))
            return _Model(data, self._curves[1], self._baseline[1])

    def require_data(self) -> None:
        """Ném ``SandboxDataError`` khi máy chưa có gói dữ liệu dùng được."""
        self._model()

    def _homes(self, data: SandboxData, actor: Actor) -> list[LocatedHome]:
        """Hộ của xã người gọi, theo HAND tăng dần; hộ chưa biết HAND đứng cuối."""
        c = self._c
        with c.store.lock:
            now = c.now()
            homes = [
                locate(data, h, c.households.current_state(h.household_id, now))
                for h in c.households.all_households()
                if c.sees_commune(actor, h.commune_code)
            ]
        return sorted(homes, key=lambda h: (h.hand_cm is None, h.hand_cm or 0, h.household.household_id))

    # ------------------------------------------------------------------ đọc
    def meta(self, actor: Actor) -> dict[str, Any]:
        self._c.check_role("sandbox.view", actor)
        m = self._model()
        return {
            "dataset": m.data.dataset.model_dump(mode="json"),
            "baseline": m.baseline.model_dump(mode="json"),
            "delta_range_cm": [DELTA_MIN_CM, DELTA_MAX_CM],
            "step_cm": STEP_CM,
            "roof_risk_depth_cm": ROOF_RISK_DEPTH_CM,
            "fit_threshold": FIT_THRESHOLD,
            "buildings_source": self._c.silence.source,
        }

    def households(self, actor: Actor) -> dict[str, Any]:
        """Điểm của từng hộ kèm HAND. Không tên, không số điện thoại, không khóa liên lạc (AG6)."""
        self._c.check_role("sandbox.view", actor)
        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": (
                        {"type": "Point", "coordinates": [h.household.lon, h.household.lat]}
                        if h.household.lat is not None
                        else None
                    ),
                    "properties": {
                        "household_id": h.household.household_id,
                        "thon": h.household.thon,
                        "hand_cm": h.hand_cm,
                        "method": h.method,
                        "state": h.state.value,
                        "vulnerable_any": h.vulnerable,
                        "cannot_self_move": h.household.cannot_self_move,
                        "single_storey": h.household.single_storey,
                        "location_resolution": h.household.location_resolution,
                    },
                }
                for h in self._homes(self._model().data, actor)
            ],
        }

    def curves(self, actor: Actor) -> dict[str, Any]:
        self._c.check_role("sandbox.view", actor)
        m = self._model()
        top = m.baseline.stage_abs_cm + DELTA_MAX_CM + m.data.dataset.vertical_error_cm
        n = top // STEP_CM + 1
        return {
            "stage_abs_cm": [k * STEP_CM for k in range(n)],
            "area_km2": m.curves.area_km2[:n],
            "roofs_est": m.curves.roofs_est[:n],
        }

    def stage(self, delta_cm: int, actor: Actor) -> FloodStageResult:
        self._c.check_role("sandbox.view", actor)
        m = self._model()
        return stage_result(m.data, m.curves, m.baseline, self._homes(m.data, actor), delta_cm)

    # ------------------------------------------------------------------ danh sách theo dõi
    def _communes(self, actor: Actor) -> frozenset[str] | None:
        """Xã của tài khoản; ``None`` là không giới hạn (chế độ demo)."""
        scope = self._c.scope_of(actor) if self._c.scope_of is not None else None
        return scope.communes if scope is not None else None

    def _active(self, communes: frozenset[str] | None = None) -> list[SimulatedWatch]:
        """Danh sách đang hiệu lực chạm tới các xã này; ``None`` là mọi danh sách."""
        return [
            w
            for w in self._watches.values()
            if w.active
            and (
                communes is None or w.commune_code == EVERYWHERE or communes & set(w.commune_code.split(","))
            )
        ]

    def watches(self) -> list[SimulatedWatch]:
        """Mọi danh sách của phiên, cũ trước."""
        with self._c.store.lock:
            return sorted(self._watches.values(), key=lambda w: (w.created_at, w.watch_id))

    def active_watch(self, actor: Actor) -> SimulatedWatch | None:
        """Danh sách đang hiệu lực mà người gọi được xem; chỉ gồm hộ của xã người gọi."""
        self._c.check_role("sandbox.view", actor)
        with self._c.store.lock:
            for w in self._active(self._communes(actor)):
                registry = {h.household_id: h.commune_code for h in self._c.households.all_households()}
                mine = [i for i in w.household_ids if self._c.sees_commune(actor, registry.get(i))]
                return w.model_copy(update={"household_ids": mine})
        return None

    def active_ids(self) -> Mapping[str, int]:
        """Mã hộ → độ lệch lúc chốt, của mọi danh sách đang hiệu lực. Hàng rà soát của F38 đọc ở đây."""
        with self._c.store.lock:
            return {i: w.delta_cm_at_creation for w in self._active() for i in w.household_ids}

    def _plan(self, delta_cm: int, actor: Actor) -> tuple[WatchPreview, list[str]]:
        m = self._model()
        c = self._c
        with c.store.lock:
            stage = stage_result(m.data, m.curves, m.baseline, [], delta_cm).stage_abs_cm
            wet = [h for h in self._homes(m.data, actor) if h.hand_cm is not None and h.hand_cm <= stage]
            open_ = [h.household.household_id for h in wet if h.state in REVIEW_STATES]
            add = sorted(i for i in open_ if not c.households.in_flood(i))
        body = {
            "stage_abs_cm": stage,
            "delta_cm": delta_cm,
            "to_add": len(add),
            "skipped_known": len(wet) - len(open_),
            "already_in_review": len(open_) - len(add),
            "dataset_version": m.data.dataset.version,
        }
        token = hashlib.sha256(json.dumps([body, add], sort_keys=True).encode()).hexdigest()
        return WatchPreview.model_validate({**body, "preview_token": token}), add

    def preview(self, delta_cm: int, actor: Actor) -> WatchPreview:
        self._c.check_role("sandbox.watch", actor, None, "đưa hộ của sa bàn vào rà soát")
        return self._plan(delta_cm, actor)[0]

    def create_watch(self, delta_cm: int, preview_token: str, actor: Actor) -> SimulatedWatch:
        """Chốt danh sách theo đúng bản người chỉ huy vừa xem. Tình hình đã đổi từ lúc xem trước: từ chối, không ghi."""
        c = self._c
        c.check_role("sandbox.watch", actor, None, "đưa hộ của sa bàn vào rà soát")
        with c.store.lock:
            plan, add = self._plan(delta_cm, actor)
            if plan.preview_token != preview_token:
                raise TeamActionError(
                    "sandbox_preview_stale",
                    "Tình trạng hộ hoặc mực nền vừa thay đổi. Xem lại bản xem trước rồi xác nhận.",
                )
            if not add:
                raise TeamActionError("sandbox_nothing_to_add", "Không có hộ nào để thêm vào hàng rà soát.")
            communes = self._communes(actor)
            replaced = self._active(communes)
            for old in replaced:
                self._end(old, "bi_thay")
            watch = SimulatedWatch(
                watch_id=new_id("sbw"),
                commune_code=EVERYWHERE if communes is None else ",".join(sorted(communes)),
                stage_abs_cm=plan.stage_abs_cm,
                delta_cm_at_creation=delta_cm,
                dataset_version=plan.dataset_version,
                household_ids=add,
                created_by=actor.actor_id,
                created_at=c.now(),
                active=True,
            )
            self._watches[watch.watch_id] = watch
            payload: dict[str, Any] = {
                "watch_id": watch.watch_id,
                "commune_code": watch.commune_code,
                "stage_abs_cm": watch.stage_abs_cm,
                "delta_cm": delta_cm,
                "dataset_version": watch.dataset_version,
                "count": len(add),
            }
            if replaced:
                payload["replaced_watch_id"] = ",".join(w.watch_id for w in replaced)
                self._log(actor, "SANDBOX:WATCH_REPLACED", payload)
            else:
                self._log(actor, "SANDBOX:WATCH_CREATED", payload)
            return watch

    def clear_watch(self, actor: Actor) -> None:
        c = self._c
        c.check_role("sandbox.watch", actor, None, "xóa danh sách theo dõi mô phỏng")
        with c.store.lock:
            for w in self._active(self._communes(actor)):
                self._end(w, "bi_xoa")
                self._log(actor, "SANDBOX:WATCH_CLEARED", {"watch_id": w.watch_id})

    def expire(self, episode_id: str, actor: Actor) -> None:
        """Người chỉ huy đóng đợt của sổ hộ (F38): danh sách của đợt đó hết hiệu lực."""
        with self._c.store.lock:
            for w in self._active():
                self._end(w, "dong_dot")
                self._log(actor, "SANDBOX:WATCH_EXPIRED", {"watch_id": w.watch_id, "episode_id": episode_id})

    def _end(self, watch: SimulatedWatch, reason: EndReason) -> None:
        self._watches[watch.watch_id] = watch.model_copy(
            update={"active": False, "ended_reason": reason, "ended_at": self._c.now()}
        )

    def _log(self, actor: Actor, action: str, payload: dict[str, Any]) -> None:
        """Một bản ghi cho mỗi lần đổi. Không có mã hộ, tọa độ, tên hay số điện thoại."""
        kind: ActorKind = actor.kind
        self._c.ledger.append(
            actor_kind=kind, actor_id=actor.actor_id, action=action, payload=payload, at=self._c.now()
        )
