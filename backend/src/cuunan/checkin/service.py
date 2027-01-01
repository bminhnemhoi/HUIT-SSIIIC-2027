"""Dịch vụ đợt điểm danh an toàn (F32, specs/032-safety-check-in, contracts/checkin-flow.md).

Một đợt đi một chiều: nháp → đã duyệt → đang chờ trả lời → đã đóng (hoặc nháp/đã duyệt → đã hủy). Hệ thống không bao giờ
tự mở hay tự gửi một đợt: chỉ điểm HTTP soạn nháp gọi ``draft`` (R-01 lớp 1), chỉ người chỉ huy duyệt (bảng quyền, lớp
2), và mỗi tin vẫn qua POL-012 và POL-002 lúc xếp hàng (lớp 3).

- Tin đi qua hàng đợi riêng của đợt, mỗi liên hệ một khóa chống gửi trùng (R-03). Diễn tập (CAP ``Exercise``, ``Test``),
  phát lại kịch bản, hay chưa có bộ nối thật thì cả đợt đi bộ nối giả lập (R-08, AC-F32-09).
- Hạn trả lời tính từ lúc tin đầu tiên được giao (AC-F32-19). Hết hạn mà không trả lời thì KHÔNG ghi gì vào sổ hộ: hộ
  giữ "chưa rõ" và hàng rà soát của F38 ghi lý do (AC-F32-04).
- "Ổn" và "Đã sơ tán" ghi sổ hộ với nguồn "người dân trả lời"; "Cần giúp" và câu khác vào cổng tiếp nhận như tin mới,
  mang gợi ý của hộ (R-05). Nhật ký có mã đợt, mã hộ, kết quả; không có nguyên văn, khóa liên lạc hay số điện thoại.
"""

from __future__ import annotations

import hashlib
import itertools
import logging
import secrets
import threading
from collections import Counter
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import ValidationError

from cuunan.auth.permissions import is_allowed
from cuunan.auth.scope import OUT_OF_SCOPE_ROUND_VI
from cuunan.checkin.connectors import Connector, SimulatedConnector
from cuunan.checkin.models import (
    ROUND_ALPHABET,
    AreaSpec,
    CheckInArea,
    CheckInLink,
    CheckInMessage,
    CheckInPreview,
    CheckInReply,
    CheckInRound,
    CheckInTarget,
    OutboxItem,
    ReplyResult,
    ScheduledReply,
    can_move,
)
from cuunan.checkin.replies import parse_checkin_reply
from cuunan.checkin.simulator import load_sentences, plan_replies
from cuunan.comms import templates
from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import ActorKind, Channel, LocationResolution, Role, Verdict
from cuunan.domain.households import Household, HouseholdState, StatusSource
from cuunan.domain.models import ExtractedRequest, Location, ProposedAction, RawMessage, new_id
from cuunan.domain.state_machine import Actor
from cuunan.fusion.dedup import FlagCandidate, FlagKind
from cuunan.fusion.reasons import Reason, ReasonCode
from cuunan.geo import pluscode
from cuunan.geo.communes import commune_catalog
from cuunan.service.center import NotFoundError, TeamActionError

if TYPE_CHECKING:
    from cuunan.extraction.service import Origin
    from cuunan.policy.engine import PolicyDecision
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

ACTOR_ID = "diem-danh"
TEMPLATE_ID = "DIEM_DANH"
MAX_ATTEMPTS = 3  # kênh từ chối quá số lần này thì tin là "chưa gửi được"
LATE_WINDOW = timedelta(hours=24)  # trả lời sau khi đóng, trong khoảng này vẫn ghi cho đợt (kèm "muộn")
VN = timezone(timedelta(hours=7))
LIVE_STATES = frozenset({"da_duyet", "dang_cho"})  # đợt chưa đóng đã có danh sách nhận tin
STATUS_VI = {
    "nhap": "Nháp",
    "da_duyet": "Chưa gửi",
    "dang_cho": "Đang chờ trả lời",
    "da_dong": "Đã đóng",
    "da_huy": "Đã hủy",
}
SEND_KEYS = ("da_gui", "chua_gui_duoc", "cho_gui", "da_huy")
RESULT_KEYS = ("on", "can_giup", "da_so_tan", "tra_loi_khac", "chua_tra_loi")
GROUPS = ("recipients", "shared_contact", "no_contact", "open_incident", "other_round")
_SAFE_STATE = {"on": HouseholdState.O_LAI_AN_TOAN, "da_so_tan": HouseholdState.DA_SO_TAN}
_SAFE_VI = {"on": "báo ổn", "da_so_tan": "báo đã sơ tán"}


class CheckInError(TeamActionError):
    """Lỗi nghiệp vụ của đợt điểm danh: API trả ``{"code", "message_vi"}`` với mã trạng thái của lỗi."""


class _RefusedError(Exception):
    def __init__(self, decision: PolicyDecision) -> None:
        super().__init__(decision.verdict)
        self.decision = decision


def _inside(lon: float, lat: float, ring: list[list[float]]) -> bool:
    """Điểm trong vòng đa giác ``[[kinh, vĩ], ...]`` (tia ngang, chẵn lẻ)."""
    hit = False
    for (x1, y1), (x2, y2) in itertools.pairwise(ring):
        if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def outbox_key(contact_ref: str, round_id: str, template_id: str) -> str:
    """Khóa chống gửi trùng của R-03: ``sha256(liên hệ | đợt | mẫu | 0)``; số 0 là lần gửi (GĐ1 không nhắc lại)."""
    return hashlib.sha256(f"{contact_ref}|{round_id}|{template_id}|0".encode()).hexdigest()


class CheckInService:
    """Đợt, danh sách nhận tin, hàng đợi tin, câu trả lời và bộ giả lập của F32. Mọi thao tác chạy dưới khóa kho, trừ lúc
    gọi bộ nối kênh (``pump``) và lúc đưa câu trả lời vào cổng tiếp nhận (``receive``)."""

    def __init__(self, center: CommandCenter, connectors: dict[Channel, Connector] | None = None) -> None:
        self._c = center
        # Bộ nối kênh thật do F30 đăng ký; giữ qua lần làm mới dữ liệu demo (bộ nối là cấu hình, không phải dữ liệu)
        self.connectors: dict[Channel, Connector] = connectors if connectors is not None else {}
        self._sim = SimulatedConnector()
        self._targets: dict[tuple[str, str], CheckInTarget] = {}  # (mã đợt, mã hộ)
        self._outbox: dict[str, OutboxItem] = {}  # khóa chống gửi trùng → tin
        self._replies: dict[str, CheckInReply] = {}
        self._links: dict[str, CheckInLink] = {}  # mã tin của cổng → hộ, đợt (R-05)
        self._schedule: dict[str, ScheduledReply] = {}  # câu trả lời giả đã lên lịch
        self._excluded: dict[str, dict[str, list[str]]] = {}  # mã đợt → bốn nhóm hộ bị loại lúc duyệt
        self._sending: set[str] = set()  # khóa tin đang ở bộ nối (ngoài khóa kho); hủy đợt phải chờ
        self._pump_lock = (
            threading.Lock()
        )  # một lượt gửi tại một thời điểm: tick và điểm HTTP không gửi trùng

    # ------------------------------------------------------------------ lưu bền
    def attach(self, keep: Callable[..., None]) -> None:
        store = self._c.store
        keep("checkin_rounds", CheckInRound, lambda: store.checkin_rounds, store.checkin_rounds.update)
        keep("checkin_targets", CheckInTarget, lambda: self._targets, self._targets.update, pair=True)
        keep("checkin_outbox", OutboxItem, lambda: self._outbox, self._outbox.update)
        keep("checkin_replies", CheckInReply, lambda: self._replies, self._replies.update)
        keep("checkin_links", CheckInLink, lambda: self._links, self._links.update)
        keep("checkin_schedule", ScheduledReply, lambda: self._schedule, self._schedule.update)
        keep("checkin_excluded", dict[str, list[str]], lambda: self._excluded, self._excluded.update)

    def register_connector(self, connector: Connector) -> None:
        """Bộ nối kênh thật (F30). Diễn tập và phát lại vẫn không bao giờ dùng nó (AC-F32-09)."""
        self.connectors[connector.channel] = connector

    # ------------------------------------------------------------------ đọc
    @property
    def _rounds(self) -> dict[str, CheckInRound]:
        return self._c.store.checkin_rounds

    def rounds(self) -> list[CheckInRound]:
        with self._c.store.lock:
            return sorted(self._rounds.values(), key=lambda r: (r.created_at, r.round_id))

    def round(self, round_id: str) -> CheckInRound:
        with self._c.store.lock:
            return self._round(round_id)

    def _round(self, round_id: str) -> CheckInRound:
        rnd = self._rounds.get(round_id)
        if rnd is None:
            raise NotFoundError(f"không có đợt điểm danh {round_id}")
        return rnd

    def round_in_scope(self, round_id: str, actor: Actor, op: str = "checkin.view") -> CheckInRound:
        """Vòng có thật (không thì ``NotFoundError``) và thuộc xã của người gọi (F26 FR-012; demo thì luôn thuộc)."""
        with self._c.store.lock:
            rnd = self._round(round_id)
            self._c.check_commune_scope(
                op, actor, rnd.commune_code, {"round_id": round_id}, OUT_OF_SCOPE_ROUND_VI
            )
            return rnd

    def visible_to(self, actor: Actor, round_id: str) -> bool:
        """Người gọi có được thấy vòng này không, cho luồng sự kiện (F26 T022): không ghi nhật ký, không chờ khóa kho."""
        rnd = self._rounds.get(round_id)
        return is_allowed("checkin.view", actor) and (
            rnd is None or self._c.sees_commune(actor, rnd.commune_code)
        )

    def target(self, round_id: str, household_id: str) -> CheckInTarget:
        with self._c.store.lock:
            t = self._targets.get((round_id, household_id))
            if t is None:
                raise NotFoundError(f"hộ {household_id} không nhận tin của đợt {round_id}")
            return t

    def outbox(self, round_id: str) -> list[OutboxItem]:
        with self._c.store.lock:
            return sorted(
                (i for i in self._outbox.values() if i.round_id == round_id), key=lambda i: i.household_id
            )

    def counts(self, round_id: str) -> dict[str, int]:
        with self._c.store.lock:
            self._round(round_id)
            return self._counts(round_id)

    def _counts(self, round_id: str) -> dict[str, int]:
        rows = [t for (rid, _), t in self._targets.items() if rid == round_id]
        out: dict[str, int] = dict.fromkeys((*SEND_KEYS, *RESULT_KEYS), 0)
        for t in rows:
            out[t.send_status] += 1
            if t.send_status == "da_gui":
                out[t.result] += 1
        return out

    def detail(self, round_id: str) -> dict[str, Any]:
        """Một đợt cho bàn trực: trạng thái bằng chữ, nhãn mô phỏng, hạn trả lời và số theo kết quả (AC-F32-20)."""
        with self._c.store.lock:
            return self._detail(self._round(round_id))

    def _detail(self, rnd: CheckInRound) -> dict[str, Any]:
        deadline = rnd.deadline_at
        excluded = self._excluded.get(rnd.round_id, {})
        return {
            "round": rnd.model_dump(mode="json"),
            "status_vi": STATUS_VI[rnd.state],
            "simulated_vi": "Mô phỏng" if rnd.simulated else "Kênh thật",
            "deadline_at": deadline.isoformat() if deadline else None,
            "simulator_on": any(s.round_id == rnd.round_id for s in self._schedule.values()),
            "simulator_allowed": rnd.simulated and self._c.rehearsal_mode,
            "counts": self._counts(rnd.round_id),
            # Hộ trong vùng không được nhắn, theo lý do. Không cộng vào ``counts``: đó là số của các hộ có tin
            "excluded": {g: len(excluded.get(g, ())) for g in GROUPS if g != "recipients"},
        }

    def details(self, viewer: Actor | None = None) -> list[dict[str, Any]]:
        """Mọi vòng, cũ trước; ``viewer``: chỉ vòng thuộc xã của người xem (F26 FR-012)."""
        with self._c.store.lock:
            return [
                self._detail(r)
                for r in sorted(self._rounds.values(), key=lambda r: r.created_at)
                if self._c.sees_commune(viewer, r.commune_code)
            ]

    # ------------------------------------------------------------------ soạn, xem trước
    def areas(self, viewer: Actor) -> list[CheckInArea]:
        """Các thôn có trong sổ hộ, chỉ xã của người xem (F26 FR-012), theo tên xã rồi tên thôn."""
        with self._c.store.lock:
            seen = Counter(
                (h.commune_code, h.thon)
                for h in self._c.households.all_households()
                if self._c.sees_commune(viewer, h.commune_code)
            )
            names = {e.commune_code: e.name for e in commune_catalog(self._c.resolver)}
            rows = [
                CheckInArea(commune_code=code, commune_name=names.get(code, "Xã"), thon=thon, households=n)
                for (code, thon), n in seen.items()
            ]
            return sorted(rows, key=lambda r: (r.commune_name, r.commune_code, r.thon))

    def draft(
        self,
        area: AreaSpec | dict[str, Any],
        event_kind: str,
        deadline_minutes: int,
        actor: Actor,
        *,
        commune_code: str | None = None,
    ) -> CheckInRound:
        """Lưu nháp một đợt (cán bộ trực hoặc người chỉ huy). Không gửi gì; chưa có danh sách nhận tin. Tên thôn trùng nhau
        giữa các xã, nên người soạn nêu ``commune_code``; bỏ trống thì lấy xã có nhiều hộ nhất trong vùng."""
        with self._c.store.lock:
            self._c.check_role("checkin.draft", actor, None, "soạn đợt điểm danh")
            # F26 FR-012: chỉ hộ thuộc xã của người soạn, nên vòng luôn thuộc xã đó
            households = [
                h for h in self._c.households.all_households() if self._c.sees_commune(actor, h.commune_code)
            ]
            if not households:
                raise CheckInError(
                    "CHECKIN:SO_HO_TRONG", "Chưa có sổ hộ: nạp sổ hộ trước khi mở đợt điểm danh", 409
                )
            if commune_code is not None:
                households = [h for h in households if h.commune_code == commune_code]
                if not households:
                    raise CheckInError("CHECKIN:VUNG", "Sổ hộ của bạn không có hộ nào ở xã đã chọn", 400)
            spec = self._area(area)
            if event_kind not in templates.CHECKIN_EVENTS:
                allowed = ", ".join(templates.CHECKIN_EVENTS)
                raise CheckInError(
                    "CHECKIN:LOAI_SU_KIEN",
                    f"Không có loại sự kiện {event_kind} trong danh sách đã duyệt ({allowed})",
                    400,
                )
            if deadline_minutes not in (30, 60, 120):
                raise CheckInError("CHECKIN:THOI_HAN", "Thời hạn trả lời chỉ được 30, 60 hoặc 120 phút", 400)
            if spec.kind == "thon":
                known = {h.thon for h in households}
                unknown = [t for t in spec.thon or () if t not in known]
                if unknown:
                    raise CheckInError("CHECKIN:VUNG", f"Không có trong sổ hộ: {', '.join(unknown)}", 400)
            in_area = self._in_area(spec, households)
            commune = Counter(h.commune_code for h in in_area or households).most_common(1)[0][0]
            here = {h.thon for h in in_area if h.commune_code == commune}
            if elsewhere := [
                t for t in spec.thon or () if t not in here
            ]:  # không im lặng bỏ qua thôn nào đã chọn
                raise CheckInError(
                    "CHECKIN:VUNG", f"Thuộc xã khác, cần mở đợt riêng: {', '.join(elsewhere)}", 400
                )
            tpl = templates.CHECKIN_TEMPLATES[TEMPLATE_ID]
            now = self._c.now()
            rnd = CheckInRound(
                round_id=self._new_round_id(),
                commune_code=commune,
                area=spec,
                event_kind=event_kind,  # pyright: ignore[reportArgumentType]  # đã kiểm ở trên
                template_id=tpl.template_id,
                template_version=tpl.version,
                deadline_minutes=deadline_minutes,  # pyright: ignore[reportArgumentType]
                created_by=actor.actor_id,
                state="nhap",
                created_at=now,
                simulated=self._forced_simulation(),
            )
            self._rounds[rnd.round_id] = rnd
            # Không ghi đa giác hay tên thôn: nhật ký không chứa nhãn địa điểm (AC-F02-10)
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CHECKIN:DRAFT",
                payload={
                    "round_id": rnd.round_id,
                    "area_kind": spec.kind,
                    "area_size": len(spec.thon or spec.polygon or ()),
                    "event_kind": event_kind,
                    "deadline_minutes": deadline_minutes,
                    "in_area": sum(h.commune_code == commune for h in in_area),
                },
                at=now,
            )
            self._emit(rnd)
            return rnd

    def _area(self, area: AreaSpec | dict[str, Any]) -> AreaSpec:
        if isinstance(area, AreaSpec):
            return area
        try:
            return AreaSpec.model_validate(area)
        except ValidationError as exc:
            first = exc.errors()[0]["msg"].removeprefix("Value error, ")
            raise CheckInError("CHECKIN:VUNG", f"Vùng điểm danh không hợp lệ: {first}", 400) from None

    @staticmethod
    def _in_area(area: AreaSpec, households: Iterable[Household]) -> list[Household]:
        if area.kind == "thon":
            names = set(area.thon or ())
            return [h for h in households if h.thon in names]
        ring = area.polygon or []
        return [
            h for h in households if h.lat is not None and h.lon is not None and _inside(h.lon, h.lat, ring)
        ]

    def _new_round_id(self) -> str:
        while True:
            rid = "DD" + "".join(secrets.choice(ROUND_ALPHABET) for _ in range(6))
            if rid not in self._rounds:
                return rid

    def _forced_simulation(self) -> bool:
        """Đợt đi bộ nối giả lập: đang phát lại, CAP là diễn tập hay thử, hoặc chưa có bộ nối thật cho kênh SMS."""
        conn = self.connectors.get(Channel.SMS)
        return (
            self._c.replay_running
            or self._c.settings.cap_status in ("Exercise", "Test")
            or conn is None
            or conn.simulated
        )

    def preview(self, round_id: str) -> CheckInPreview:
        """Bản xem trước (AC-F32-06): mỗi hộ trong vùng thuộc đúng một trong năm loại, cùng hai dạng của tin."""
        with self._c.store.lock:
            rnd = self._round(round_id)
            groups, in_area = self._classify(rnd)
            msg = self._render(rnd, "xem-truoc")
            others = [h for h in self._c.households.all_households() if h.commune_code != rnd.commune_code]
            return CheckInPreview(
                in_area=in_area,
                # Tên thôn trùng nhau giữa các xã là chuyện thường: chỉ vùng vẽ mới có hộ xã khác bị bỏ ngoài
                other_commune=len(self._in_area(rnd.area, others)) if rnd.area.kind == "polygon" else 0,
                **groups,
                body_vi=msg.body_vi,
                sms=msg.sms,
                deadline_minutes=rnd.deadline_minutes,
            )

    def _classify(self, rnd: CheckInRound) -> tuple[dict[str, list[str]], int]:
        """R-02: đợt khác chưa đóng → sự vụ mở → không có liên hệ → liên hệ dùng chung (cả sổ) → liên hệ riêng."""
        registry = self._c.households.all_households()
        # Tin mang tên xã của đợt, và tên thôn trùng nhau giữa các xã: chỉ hộ của xã đó (F26 FR-012)
        in_area = self._in_area(rnd.area, (h for h in registry if h.commune_code == rnd.commune_code))
        shared = Counter(h.contact_ref for h in registry if h.contact_ref)
        busy = {
            hid
            for (rid, hid), t in self._targets.items()
            if rid != rnd.round_id and self._rounds[rid].state in LIVE_STATES and t.send_status != "da_huy"
        }
        groups: dict[str, list[str]] = {g: [] for g in GROUPS}
        for h in sorted(in_area, key=lambda h: h.household_id):
            hid = h.household_id
            if hid in busy:
                groups["other_round"].append(hid)
            elif self._c.households.open_incident(hid) is not None:
                groups["open_incident"].append(hid)
            elif not h.contact_ref:
                groups["no_contact"].append(hid)
            elif shared[h.contact_ref] > 1:
                groups["shared_contact"].append(hid)
            else:
                groups["recipients"].append(hid)
        return groups, len(in_area)

    def _commune_name(self, code: str) -> str:
        for entry in commune_catalog(self._c.resolver):
            if entry.commune_code == code:
                return entry.name
        return "Xã"

    def _render(self, rnd: CheckInRound, contact_ref: str) -> CheckInMessage:
        tpl = templates.CHECKIN_TEMPLATES[rnd.template_id]
        return templates.render_checkin(
            tpl,
            round_id=rnd.round_id,
            contact_ref=contact_ref,
            channel=Channel.SMS,
            commune_name=self._commune_name(rnd.commune_code),
            event_kind=rnd.event_kind,
            deadline_minutes=rnd.deadline_minutes,
        )

    # ------------------------------------------------------------------ duyệt, gửi
    def approve(self, round_id: str, actor: Actor) -> tuple[CheckInRound, int]:
        """Người chỉ huy duyệt (AC-F32-05): mỗi tin qua POL-012 và POL-002 rồi mới vào hàng đợi; một tin bị chặn hay phải
        hỏi người thì cả đợt ở lại nháp, không tin nào vào hàng đợi (AC-F32-10). Trả (đợt, số tin đã xếp)."""
        with self._c.store.lock:
            self._c.check_role("checkin.approve", actor, None, "duyệt đợt điểm danh")
            rnd = self.round_in_scope(round_id, actor, "checkin.approve")
            if not can_move(rnd.state, "da_duyet"):
                raise CheckInError(
                    "CHECKIN:TRANG_THAI",
                    f"Đợt {round_id} đang ở trạng thái {STATUS_VI[rnd.state]}: chỉ đợt nháp mới duyệt được",
                    409,
                )
            groups, _ = self._classify(rnd)
            if not groups["recipients"]:
                raise CheckInError(
                    "CHECKIN:KHONG_NGUOI_NHAN", "Không hộ nào trong vùng có liên hệ riêng để nhận tin", 409
                )
            tpl = templates.CHECKIN_TEMPLATES[rnd.template_id]
            now = self._c.now()
            approved = CheckInRound.model_validate(
                {
                    **rnd.model_dump(),
                    "state": "da_duyet",
                    "approved_by": actor.actor_id,
                    "approved_role": actor.role,
                    "approved_at": now,
                    "template_version": tpl.version,
                    "simulated": self._forced_simulation(),
                }
            )
            # Đặt tạm đợt ở "đã duyệt" để bộ nạp ngữ cảnh của POL-012 đọc người duyệt từ kho, không từ bên gọi
            self._rounds[round_id] = approved
            queued: list[tuple[Household, CheckInMessage, PolicyDecision]] = []
            try:
                for hid in groups["recipients"]:
                    h = self._c.households.household(hid)
                    msg = self._render(approved, h.contact_ref or "")
                    decision = self._c.policy.check(self._action(approved, msg))
                    if not decision.allowed:
                        raise _RefusedError(decision)
                    queued.append((h, msg, decision))
            except _RefusedError as refused:
                self._rounds[round_id] = rnd
                d = refused.decision
                reason = "; ".join(v.reason_vi for v in d.verdicts if v.verdict == d.verdict)
                code = "CHECKIN:MAU_CHUA_DUYET" if d.verdict == Verdict.HOI_NGUOI else "CHECKIN:BI_CHAN"
                raise CheckInError(
                    code, reason or "Luật chính sách không cho gửi tin điểm danh", 422
                ) from None
            entry = self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CHECKIN:APPROVED",
                payload={
                    "round_id": round_id,
                    "approver_id": actor.actor_id,
                    "approver_role": Role.CHI_HUY.value,
                    "recipients": len(queued),
                    "template_version": tpl.version,
                },
                approver_id=actor.actor_id,
                at=now,
            )
            for h, msg, decision in queued:
                key = outbox_key(msg.contact_ref, round_id, tpl.template_id)
                self._outbox[key] = OutboxItem(
                    key=key,
                    round_id=round_id,
                    household_id=h.household_id,
                    message=msg,
                    simulated=approved.simulated,
                )
                self._targets[(round_id, h.household_id)] = CheckInTarget(
                    round_id=round_id, household_id=h.household_id, contact_ref=msg.contact_ref
                )
                self._c.ledger.append(
                    actor_kind=ActorKind.SYSTEM,
                    actor_id=ACTOR_ID,
                    action="OUTBOX",
                    payload={
                        "round_id": round_id,
                        "household_id": h.household_id,
                        "template_id": tpl.template_id,
                        "template_version": tpl.version,
                        "simulated": approved.simulated,
                        "has_contact": True,
                        **decision.trace,
                    },
                    at=now,
                    idempotency_key=f"checkin:{key}",
                )
            self._excluded[round_id] = {g: groups[g] for g in GROUPS if g != "recipients"}
            approved = approved.model_copy(update={"approval_hash": entry.hash})
            self._rounds[round_id] = approved
            self._emit(approved)
            return approved, len(queued)

    @staticmethod
    def _action(rnd: CheckInRound, msg: CheckInMessage) -> ProposedAction:
        return ProposedAction(
            action="GUI_TIN_DAN",
            actor_kind=ActorKind.SYSTEM,
            actor_id=ACTOR_ID,
            payload={
                "kind": "diem_danh",
                "round_id": rnd.round_id,
                "template_id": msg.template_id,
                "template_version": msg.template_version,
                "body_vi": msg.body_vi,
                "sms": msg.sms,
                # ba khóa dưới đây bộ nạp ngữ cảnh đặt lại từ kho (policy/context.py)
                "approver_id": rnd.approved_by,
                "approver_role": rnd.approved_role.value if rnd.approved_role else None,
                "round_state": rnd.state,
            },
        )

    def pump(self, limit: int | None = None) -> int:
        """Giao các tin đang chờ, tối đa ``limit`` tin; trả số tin kênh đã nhận. Tin giả lập luôn giao được; tin kênh thật
        chỉ giao khi có bộ nối thật, không phát lại và không ở OFFLINE (AC-F32-19). Tắt ngang giữa chừng thì lần chạy
        sau gửi tiếp đúng các tin còn "chờ gửi" (AC-F32-02)."""
        with self._pump_lock:
            with self._c.store.lock:
                picked: list[tuple[str, Connector]] = []
                due = sorted(
                    (i for i in self._outbox.values() if i.status == "cho_gui"),
                    key=lambda i: (self._rounds[i.round_id].created_at, i.round_id, i.household_id),
                )
                for item in due:
                    conn = self._sendable(item.key)
                    if conn is None:
                        continue
                    picked.append((item.key, conn))
                    if limit is not None and len(picked) >= limit:
                        break
                self._sending.update(k for k, _ in picked)
            delivered = 0
            for key, conn in picked:
                with self._c.store.lock:
                    if self._sendable(key) is None:  # đóng đợt hay mất mạng giữa lượt: tin này không ra nữa
                        self._sending.discard(key)
                        continue
                try:
                    ok = conn.send(self._outbox[key].message)
                except Exception:  # bộ nối lỗi không được làm dừng tick; tin thử lại ở lượt sau
                    log.exception("bộ nối kênh lỗi khi gửi tin điểm danh")
                    ok = False
                with self._c.store.lock:
                    self._sending.discard(key)
                    self._after_send(key, ok)
                delivered += ok
            return delivered

    def _sendable(self, key: str) -> Connector | None:
        """Bộ nối của một tin còn được phép gửi lúc này; ``None``: đợt đã đóng hay hủy, hoặc kênh thật đang tắt."""
        item = self._outbox.get(key)
        if item is None or item.status != "cho_gui" or self._rounds[item.round_id].state not in LIVE_STATES:
            return None
        return self._sim if item.simulated else self._real(item.message.channel)

    def _real(self, channel: Channel) -> Connector | None:
        conn = self.connectors.get(channel)
        if conn is None or conn.simulated or self._c.replay_running:
            return None
        return None if self._c.mode == OperatingMode.OFFLINE else conn

    def _after_send(self, key: str, ok: bool) -> None:
        item = self._outbox[key]
        now = self._c.now()
        tkey = (item.round_id, item.household_id)
        if not ok:
            if item.status == "da_huy":  # đợt đóng trong lúc kênh đang từ chối tin này: không xếp lại
                return
            failed = item.attempts + 1 >= MAX_ATTEMPTS
            status = "chua_gui_duoc" if failed else "cho_gui"
            self._outbox[key] = item.model_copy(update={"attempts": item.attempts + 1, "status": status})
            if failed:
                self._targets[tkey] = self._targets[tkey].model_copy(update={"send_status": "chua_gui_duoc"})
                self._emit(self._rounds[item.round_id])
            return
        self._outbox[key] = item.model_copy(
            update={"attempts": item.attempts + 1, "status": "da_gui", "delivered_at": now}
        )
        self._targets[tkey] = self._targets[tkey].model_copy(
            update={"send_status": "da_gui", "delivered_at": now}
        )
        rnd = self._rounds[item.round_id]
        if rnd.first_delivered_at is None:
            rnd = CheckInRound.model_validate(
                {**rnd.model_dump(), "state": "dang_cho", "first_delivered_at": now}
            )
            self._rounds[rnd.round_id] = rnd
            self._c.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id=ACTOR_ID,
                action="CHECKIN:SENT",
                payload={"round_id": rnd.round_id, "simulated": rnd.simulated},
                at=now,
            )
        self._emit(rnd)

    # ------------------------------------------------------------------ hủy, đóng, tổng kết
    def cancel(self, round_id: str, reason: str, actor: Actor) -> CheckInRound:
        """Người chỉ huy hủy đợt CHƯA giao tin nào (AC-F32-21): mọi tin chờ thành "đã hủy". Đợt đã giao tin thì chỉ đóng."""
        with self._c.store.lock:
            self._c.check_role("checkin.cancel", actor, None, "hủy đợt điểm danh")
            rnd = self.round_in_scope(round_id, actor, "checkin.cancel")
            keys = [k for k, i in self._outbox.items() if i.round_id == round_id]
            if not can_move(rnd.state, "da_huy") or any(k in self._sending for k in keys):
                raise CheckInError(
                    "CHECKIN:TRANG_THAI",
                    f"Đợt {round_id} đã giao tin hoặc đã kết thúc ({STATUS_VI[rnd.state]}): không hủy được, chỉ đóng",
                    409,
                )
            self._drop_pending(round_id)
            rnd = rnd.model_copy(update={"state": "da_huy"})
            self._rounds[round_id] = rnd
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CHECKIN:CANCELLED",
                payload={"round_id": round_id, "actor_id": actor.actor_id, "reason": reason.strip()[:200]},
                at=self._c.now(),
            )
            self._emit(rnd)
            return rnd

    def close(self, round_id: str, actor: Actor) -> CheckInRound:
        """Người chỉ huy đóng sớm một đợt đang chờ trả lời (AC-F32-21)."""
        with self._c.store.lock:
            self._c.check_role("checkin.close", actor, None, "đóng đợt điểm danh")
            rnd = self.round_in_scope(round_id, actor, "checkin.close")
            if not can_move(rnd.state, "da_dong"):
                raise CheckInError(
                    "CHECKIN:TRANG_THAI",
                    f"Đợt {round_id} đang ở trạng thái {STATUS_VI[rnd.state]}: chỉ đợt đang chờ trả lời mới đóng được",
                    409,
                )
            return self._close(rnd, "chi_huy_dong", self._c.now(), actor)

    def close_due(self, now: datetime) -> list[str]:
        """Đóng mọi đợt đã quá hạn trả lời, theo thứ tự hạn; lúc đóng là đúng giờ hạn, không phải giờ của lượt tick."""
        with self._c.store.lock:
            due = sorted(
                (r for r in self._rounds.values() if r.state == "dang_cho" and (r.deadline_at or now) <= now),
                key=lambda r: (r.deadline_at, r.round_id),
            )
            for rnd in due:
                self._close(rnd, "het_han", rnd.deadline_at or now, None)
            return [r.round_id for r in due]

    def _close(
        self, rnd: CheckInRound, reason: Literal["het_han", "chi_huy_dong"], at: datetime, actor: Actor | None
    ) -> CheckInRound:
        self._drop_pending(rnd.round_id)  # tin chưa giao của đợt đã đóng không bao giờ ra nữa
        counts = self._counts(rnd.round_id)
        closed = CheckInRound.model_validate(
            {**rnd.model_dump(), "state": "da_dong", "closed_at": at, "close_reason": reason}
        )
        entry = self._c.ledger.append(
            actor_kind=actor.kind if actor else ActorKind.SYSTEM,
            actor_id=actor.actor_id if actor else ACTOR_ID,
            action="CHECKIN:CLOSED",
            payload={"round_id": rnd.round_id, "close_reason": reason, "counts": counts},
            at=self._c.now(),
        )
        closed = closed.model_copy(update={"close_hash": entry.hash})
        self._rounds[rnd.round_id] = closed
        self._emit(closed)
        return closed

    def _drop_pending(self, round_id: str) -> None:
        for key, item in list(self._outbox.items()):
            if item.round_id == round_id and item.status == "cho_gui":
                self._outbox[key] = item.model_copy(update={"status": "da_huy"})
                tkey = (round_id, item.household_id)
                self._targets[tkey] = self._targets[tkey].model_copy(update={"send_status": "da_huy"})

    def summary(self, round_id: str) -> dict[str, Any]:
        """Bản tổng kết của đợt đã đóng (AC-F32-22): chỉ mã hộ, mã sự vụ, số đếm và mã băm nhật ký; không khóa liên lạc."""
        with self._c.store.lock:
            rnd = self._round(round_id)
            if rnd.state != "da_dong":
                raise CheckInError(
                    "CHECKIN:CHUA_DONG", "Đợt chưa đóng: bản tổng kết có sau khi đợt đóng", 409
                )
            rows = sorted(
                (t for (rid, _), t in self._targets.items() if rid == round_id), key=lambda t: t.household_id
            )
            delivered = [t for t in rows if t.send_status == "da_gui"]
            excluded = self._excluded.get(round_id, {})
            return {
                "round_id": round_id,
                "state": rnd.state,
                "close_reason": rnd.close_reason,
                "simulated": rnd.simulated,
                "counts": self._counts(round_id),
                "can_giup": [
                    {
                        "household_id": t.household_id,
                        "incident_id": self._c.store.msg_to_incident.get(t.msg_id) if t.msg_id else None,
                    }
                    for t in delivered
                    if t.result == "can_giup"
                ],
                "no_reply": [t.household_id for t in delivered if t.result == "chua_tra_loi"],
                "other_reply": [t.household_id for t in delivered if t.result == "tra_loi_khac"],
                "late": [t.household_id for t in delivered if t.late],
                "not_delivered": [t.household_id for t in rows if t.send_status == "chua_gui_duoc"],
                **{g: list(excluded.get(g, [])) for g in GROUPS if g != "recipients"},
                "approval_hash": rnd.approval_hash,
                "close_hash": rnd.close_hash,
            }

    # ------------------------------------------------------------------ câu trả lời
    def receive(
        self,
        text: str,
        channel: Channel,
        at: datetime | None = None,
        *,
        contact_ref: str,
        simulated: bool = False,
    ) -> dict[str, Any]:
        """Định tuyến một câu trả lời (contracts/checkin-flow.md "Định tuyến câu trả lời", R-04, R-06).

        Liên hệ không có đợt đang hỏi (đang chờ, hoặc đã đóng chưa quá 24 giờ) thì là tin mới như mọi tin. "Ổn" và "Đã sơ
        tán" không thành tin của cổng; "Cần giúp" và câu khác vào cổng tiếp nhận kèm liên kết với hộ."""
        at = at or self._c.now()
        with self._c.store.lock:
            target = self._prompt_for(contact_ref, at)
            result = parse_checkin_reply(text) if target is not None else None
            if target is not None and result in _SAFE_STATE:
                safe: Literal["on", "da_so_tan"] = "on" if result == "on" else "da_so_tan"
                reply = self._record_reply(target, safe, channel, at, simulated, None)
                self._apply_safe(target, safe, at)
                return {
                    "kind": "checkin",
                    "round_id": target.round_id,
                    "household_id": target.household_id,
                    "result": safe,
                    "late": reply.late,
                }
        if target is None:
            res = self._c.ingest(text, channel, at, contact_ref=contact_ref, simulated=simulated)
            return {
                "kind": "intake",
                "msg_id": res.msg_id,
                "incident_id": res.incident_id,
                "ticket_code": res.ticket_code,
            }
        kind: ReplyResult = "can_giup" if result == "can_giup" else "tra_loi_khac"
        chosen = target

        def stored(msg: RawMessage) -> None:  # dưới khóa kho, cùng lúc tin được lưu
            self._links[msg.msg_id] = CheckInLink(
                msg_id=msg.msg_id, household_id=chosen.household_id, round_id=chosen.round_id
            )
            self._record_reply(chosen, kind, channel, at, simulated, msg.msg_id)

        res = self._c.ingest(
            text,
            channel,
            at,
            contact_ref=contact_ref,
            source_ref=f"mo-phong:{target.round_id}" if simulated else None,
            simulated=simulated,
            on_stored=stored,
        )
        return {
            "kind": "intake",
            "msg_id": res.msg_id,
            "incident_id": res.incident_id,
            "ticket_code": res.ticket_code,
            "round_id": target.round_id,
            "household_id": target.household_id,
            "result": kind,
        }

    def _prompt_for(self, contact_ref: str, at: datetime) -> CheckInTarget | None:
        """Tin điểm danh gần nhất đã giao tới liên hệ này mà đợt còn nhận câu trả lời."""
        best: CheckInTarget | None = None
        for (rid, _), t in self._targets.items():
            if t.contact_ref != contact_ref or t.send_status != "da_gui" or t.delivered_at is None:
                continue
            rnd = self._rounds[rid]
            open_ = rnd.state == "dang_cho" or (
                rnd.state == "da_dong" and rnd.closed_at is not None and at - rnd.closed_at <= LATE_WINDOW
            )
            if (
                open_
                and t.delivered_at <= at
                and (best is None or t.delivered_at > (best.delivered_at or at))
            ):
                best = t
        return best

    def _record_reply(
        self,
        target: CheckInTarget,
        result: ReplyResult,
        channel: Channel,
        at: datetime,
        simulated: bool,
        msg_id: str | None,
    ) -> CheckInReply:
        """Câu sau thắng câu trước (AC-F32-17); mọi câu đều có bản ghi, không nguyên văn (AC-F32-14)."""
        rnd = self._rounds[target.round_id]
        deadline = rnd.deadline_at
        late = (rnd.closed_at is not None and at > rnd.closed_at) or (deadline is not None and at > deadline)
        reply = CheckInReply(
            reply_id=new_id("ddr"),
            round_id=target.round_id,
            household_id=target.household_id,
            result=result,
            channel=channel,
            at=at,
            late=late,
            simulated=simulated,
            msg_id=msg_id,
        )
        self._replies[reply.reply_id] = reply
        key = (target.round_id, target.household_id)
        self._targets[key] = self._targets[key].model_copy(
            update={"result": result, "replied_at": at, "late": late, "msg_id": msg_id}
        )
        self._c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id=ACTOR_ID,
            action="CHECKIN:REPLY",
            payload={
                "round_id": target.round_id,
                "household_id": target.household_id,
                "result": result,
                "channel": channel.value,
                "late": late,
                "simulated": simulated,
            },
            at=at,
        )
        self._emit(rnd)
        return reply

    def _apply_safe(self, target: CheckInTarget, result: Literal["on", "da_so_tan"], at: datetime) -> None:
        """Hộ không có sự vụ mở: ghi sổ hộ (AC-F32-14, AC-F32-15). Có sự vụ mở: sổ hộ giữ "cần hỗ trợ", sự vụ nhận bằng
        chứng mâu thuẫn và vào hàng chờ duyệt, không bao giờ tự đóng (AC-F32-16)."""
        hid, rid = target.household_id, target.round_id
        open_iid = self._c.households.open_incident(hid)
        if open_iid is None:
            self._c.households.record_status(
                hid,
                _SAFE_STATE[result],
                StatusSource.DAN_TRA_LOI,
                ACTOR_ID,
                at,
                actor_kind=ActorKind.SYSTEM,
                note=f"điểm danh {rid}",
            )
            return
        self._c.note_citizen_safe(
            open_iid, f"Người dân {_SAFE_VI[result]} qua điểm danh (đợt {rid}, hộ {hid})", at
        )

    # ------------------------------------------------------------------ gợi ý của hộ cho cổng tiếp nhận (R-05)
    def link_of(self, msg_id: str) -> CheckInLink | None:
        return self._links.get(msg_id)

    def apply_household_hint(
        self, msg_id: str, req: ExtractedRequest, provenance: dict[str, Origin]
    ) -> ExtractedRequest:
        """Chỉ điền trường còn trống, không bao giờ đè lời người dân: vị trí khi "không rõ", số người khi rỗng, người yếu
        thế hợp thêm cờ của hộ. Trường đã điền ghi nguồn ``so_ho`` trong ``provenance``."""
        link = self._links.get(msg_id)
        if link is None:
            return req
        try:
            h = self._c.households.household(link.household_id)
        except NotFoundError:  # sổ hộ đã nạp lại không còn hộ này: tin đi tiếp như mọi tin
            return req
        update: dict[str, Any] = {}
        if req.location.resolution == LocationResolution.KHONG_RO:
            update["location"] = self.house_location(h)
            provenance["location"] = "so_ho"
        if req.people_count is None:
            update["people_count"] = h.members
            provenance["people_count"] = "so_ho"
        extra = [v for v in h.vulnerable if v not in req.vulnerable]
        if extra:
            update["vulnerable"] = [*req.vulnerable, *extra]
            provenance["vulnerable"] = "so_ho"
        if "location" in update and "location" in req.missing_fields:
            update["missing_fields"] = [f for f in req.missing_fields if f != "location"]
        return req.model_copy(update=update) if update else req

    def house_location(self, h: Household) -> Location:
        """Vị trí của một hộ theo sổ: chỉ là "số nhà, sai số 30 m" khi sổ ghi đúng căn nhà, còn lại là cấp thôn."""
        located = h.lat is not None and h.lon is not None
        at_house = located and h.location_resolution == "nha"
        lat, lon = h.lat, h.lon
        return Location(
            raw_text=f"Hộ {h.household_id}, {h.thon} (theo sổ hộ)",
            lat=lat,
            lon=lon,
            plus_code=pluscode.encode(lat, lon) if lat is not None and lon is not None else None,
            commune_code=h.commune_code,
            resolution=LocationResolution.SO_NHA if at_house else LocationResolution.THON_TO,
            confidence=0.9 if at_house else 0.5,
            uncertainty_m=(30.0 if at_house else 1000.0) if located else None,
            in_area=self._c.resolver.area.contains(lat, lon) if lat is not None and lon is not None else None,
            hamlet_vi=h.thon[:80] or None,
        )

    def incidents_of_other_homes(self, msg_id: str) -> set[str]:
        """Sự vụ chỉ có câu trả lời điểm danh của hộ khác. Câu trả lời mang sẵn mã hộ, nên hai hộ trả lời cùng một câu
        không bao giờ là một sự vụ (F09). Rỗng khi tin không phải câu trả lời điểm danh."""
        link = self._links.get(msg_id)
        if link is None:
            return set()
        homes: dict[str, set[str]] = {}
        for lk in self._links.values():
            if lk.incident_id is not None:
                homes.setdefault(lk.incident_id, set()).add(lk.household_id)
        return {incident_id for incident_id, ids in homes.items() if link.household_id not in ids}

    def household_flags(self, msg_id: str, incident_id: str) -> tuple[FlagCandidate, ...]:
        """AC-F32-13: hộ trả lời "Cần giúp" mà đã gắn với sự vụ mở khác: cờ "có thể trùng" để người chọn gộp hay
        tách. Không tự gộp: liên kết cũ có thể chỉ là gắn theo khoảng cách. Gọi TRƯỚC ``link_incident``."""
        link = self._links.get(msg_id)
        if link is None:
            return ()
        return tuple(
            FlagCandidate(
                incident_id=other,
                score=1.0,
                reasons=(
                    Reason(
                        f"cùng hộ {link.household_id} trong sổ hộ (câu trả lời điểm danh đợt {link.round_id})",
                        ReasonCode.CUNG_HO_TRONG_SO,
                    ),
                ),
                kind=FlagKind.CUNG_HO,
            )
            for other in self._c.households.open_incidents(link.household_id)
            if other != incident_id
        )

    def link_incident(self, msg_id: str, incident_id: str) -> None:
        """Sau bước gộp: gắn sự vụ với hộ theo cách ``diem_danh`` (F38) và ghi mã sự vụ vào bảng liên kết."""
        link = self._links.get(msg_id)
        if link is None:
            return
        self._links[msg_id] = link.model_copy(update={"incident_id": incident_id})
        try:
            self._c.households.link(
                link.household_id, incident_id, "diem_danh", ACTOR_ID, actor_kind=ActorKind.SYSTEM
            )
        except NotFoundError:
            log.warning("hộ của câu trả lời điểm danh không còn trong sổ hộ; sự vụ không được gắn")

    def silent_note(self, household_id: str) -> str | None:
        """Lý do thêm vào hàng rà soát của F38 (T039): hộ không trả lời đợt đã đóng gần nhất có tin tới hộ."""
        last: CheckInTarget | None = None
        for (rid, hid), t in self._targets.items():
            if hid != household_id or t.send_status != "da_gui" or self._rounds[rid].state != "da_dong":
                continue
            if last is None or (t.delivered_at or datetime.min.replace(tzinfo=VN)) > (
                last.delivered_at or datetime.min.replace(tzinfo=VN)
            ):
                last = t
        if last is None or last.result != "chua_tra_loi":
            return None
        sent_at = self._rounds[last.round_id].first_delivered_at
        return f"không trả lời điểm danh lúc {sent_at.astimezone(VN):%H:%M}" if sent_at else None

    # ------------------------------------------------------------------ bộ giả lập trả lời (US7)
    def start_simulator(self, round_id: str, actor: Actor, *, seed: int) -> int:
        """Lên lịch câu trả lời giả cho mọi hộ đã nhận tin của một đợt mô phỏng (AC-F32-23). Đợt có tin trên kênh thật thì
        từ chối (AC-F32-24). Trả số hộ đặt dưới bộ giả lập (gồm cả hộ được giả lập là im lặng)."""
        with self._c.store.lock:
            self._c.check_role("checkin.simulator", actor, None, "bật bộ giả lập trả lời")
            rnd = self.round_in_scope(round_id, actor, "checkin.simulator")
            if not rnd.simulated:
                raise CheckInError(
                    "CHECKIN:KENH_THAT", "Đợt có người nhận trên kênh thật: không bật bộ giả lập trả lời", 409
                )
            # Chưa có cổng SMS thật thì đợt nào cũng là mô phỏng, kể cả khi đang trực thật: phải xét riêng
            if not self._c.rehearsal_mode:
                raise CheckInError(
                    "CHECKIN:VAN_HANH_THAT",
                    "Đang vận hành thật: hộ giả không được trả lời, vì sự vụ giả sẽ lẫn vào hàng cứu nạn",
                    409,
                )
            if rnd.state != "dang_cho":
                raise CheckInError(
                    "CHECKIN:TRANG_THAI",
                    f"Đợt {round_id} đang ở trạng thái {STATUS_VI[rnd.state]}: bộ giả lập chỉ chạy khi đợt đang chờ trả lời",
                    409,
                )
            if any(s.round_id == round_id for s in self._schedule.values()):
                raise CheckInError("CHECKIN:DA_GIA_LAP", "Bộ giả lập đã chạy cho đợt này", 409)
            delivered = [
                (t.household_id, t.delivered_at)
                for (rid, _), t in sorted(self._targets.items())
                if rid == round_id and t.send_status == "da_gui" and t.delivered_at is not None
            ]
            now = self._c.now()
            plan = plan_replies(delivered, seed, now, load_sentences(self._data_dirs()))
            for n, p in enumerate(plan):  # kế hoạch đã sắp theo (giờ đến, mã hộ)
                t = self._targets[(round_id, p.household_id)]
                s = ScheduledReply(
                    # Mã theo thứ tự kế hoạch, không ngẫu nhiên: ``tick`` xếp câu trùng giờ đến theo mã này, nên cùng hạt
                    # giống cho cùng thứ tự trên mọi máy (AC-F32-23).
                    reply_id=f"sim-{round_id}-{n:04d}",
                    round_id=round_id,
                    contact_ref=t.contact_ref,
                    text=p.text,
                    due_at=p.due_at,
                )
                self._schedule[s.reply_id] = s
            self._c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action="CHECKIN:SIMULATOR",
                payload={
                    "round_id": round_id,
                    "seed": seed,
                    "households": len(delivered),
                    "replies": len(plan),
                },
                at=now,
            )
            return len(delivered)

    def _data_dirs(self) -> list[Path]:
        default = Settings.model_fields["data_dir"].default
        return [self._c.settings.data_dir, default]

    # ------------------------------------------------------------------ nhịp đồng hồ
    def tick(self, now: datetime) -> None:
        """Gửi tin đang chờ, chạy câu trả lời giả đã tới giờ và đóng đợt quá hạn, theo đúng thứ tự thời gian: một đợt
        đóng trước câu trả lời đến sau hạn của nó, nên câu đó mang cờ "muộn" như ngoài đời."""
        self.pump()
        with self._c.store.lock:
            due = sorted(
                (s for s in self._schedule.values() if not s.done and s.due_at <= now),
                key=lambda s: (s.due_at, s.reply_id),
            )
        for s in due:
            self.close_due(s.due_at - timedelta(microseconds=1))
            with self._c.store.lock:
                self._schedule[s.reply_id] = s.model_copy(update={"done": True})
            self.receive(s.text, Channel.SMS, s.due_at, contact_ref=s.contact_ref, simulated=True)
        self.close_due(now)

    # ------------------------------------------------------------------ sự kiện cho bàn trực
    def _emit(self, rnd: CheckInRound) -> None:
        self._c.store.emit(
            "checkin",
            self._c.now(),
            {
                "round_id": rnd.round_id,
                "state": rnd.state,
                "status_vi": STATUS_VI[rnd.state],
                "simulated": rnd.simulated,
                "counts": self._counts(rnd.round_id),
            },
        )
