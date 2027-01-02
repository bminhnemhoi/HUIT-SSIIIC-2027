"""F13 đánh giá độc lập trước cho ca "có thể là P1" (GĐ1, AC-F13-04, AC-F13-18..20, hiến pháp nguyên tắc I).

Người chọn mức của mình TRƯỚC; chỉ sau đó mức, điểm và lý do của máy mới tới bàn trực của người đó. Mọi đường ra tới
bàn trực che đề xuất cho tới lúc ấy: danh sách, chi tiết, nhật ký trong chi tiết và ``/api/ledger``, sự kiện SSE,
payload ``interrupt()`` của đồ thị duyệt. Chế độ chỉ đổi những gì bàn trực THẤY: mức P1 của máy vẫn đi vào đề xuất điều
động cho người chỉ huy (giới hạn đã biết, ghi ở báo cáo diễn tập).

* Chế độ tắt (mặc định): không hàm nào ở đây đổi đầu ra của hệ thống.
* Người xem được nhận qua ``X-Actor-Id``; thiếu danh tính thì coi như chưa đánh giá (hướng an toàn). SSE phát chung
  cho mọi người nên luôn che; người đã đánh giá đọc lại chi tiết bằng ``GET /api/incidents/{id}``.
* Thống kê bất đồng chỉ ở dạng tổng hợp kèm cỡ mẫu; không có cột theo từng cán bộ (AG8).
"""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError, model_validator

from cuunan import RULESET_VERSION
from cuunan.domain.enums import ActorKind, Hazard, IncidentState, Priority, Role
from cuunan.domain.models import DecisionLogEntry, Incident, Strict
from cuunan.domain.state_machine import Actor
from cuunan.nlp.normalize import strip_invisible

if TYPE_CHECKING:
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

# Mức sắp theo độ nghiêm trọng: P1 cao nhất. ``CHO_NGUOI_DUYET`` không phải một mức nên không có trong bảng.
_SEVERITY = {Priority.P1: 3, Priority.P2: 2, Priority.P3: 1}
_LEVELS = frozenset(_SEVERITY)
_BLIND_HAZARDS = frozenset({Hazard.MAC_KET, Hazard.SAT_LO, Hazard.CAP_CUU_Y_TE})
UNMEASURED: dict[str, Any] = {"measured": False, "label_vi": "chưa đo"}

# Các dòng nhật ký mang mức hay lý do của máy: bỏ khỏi nhật ký gửi tới người chưa đánh giá.
_LEAKING_ACTIONS = frozenset({"TRIAGE", "PRIORITY_OVERRIDE"})
_LEAKING_PREFIXES = ("POLICY:", "BLIND_")


class BlindSwitch(BaseModel):
    """Công tắc bật chế độ lúc đang chạy (theo mẫu ``AutomationSwitch``); vòng đời theo ``BlindService``."""

    model_config = ConfigDict(extra="forbid")

    on: bool = False
    changed_by: str | None = None
    role: str | None = None
    reason: str | None = None
    since: datetime | None = None


class BlindAssessment(Strict):
    """Mức độc lập của một người cho một sự vụ (data-model.md mục 4)."""

    incident_id: str
    actor_id: str
    role: Role
    independent: Priority
    system_proposal: Priority | None = None  # điền khi đề xuất được hiện ra cho người đó, không sớm hơn
    final: Priority | None = None
    reason: str | None = (
        None  # lý do giữ mức thấp hơn P1 của máy (đi qua POL-001); không đưa vào nhật ký BLIND_*
    )
    at: datetime

    @model_validator(mode="after")
    def _semantic(self) -> BlindAssessment:
        if self.independent not in _LEVELS:
            raise ValueError("mức độc lập phải là P1, P2 hoặc P3")
        if self.final is not None and self.final not in _LEVELS:
            raise ValueError("mức cuối phải là P1, P2 hoặc P3")
        if self.system_proposal == Priority.CHO_NGUOI_DUYET:
            raise ValueError("đề xuất của máy là một mức hoặc để trống")
        lowered = (
            self.final is not None
            and self.system_proposal == Priority.P1
            and _SEVERITY[self.final] < _SEVERITY[Priority.P1]
        )
        if lowered and not (self.reason or "").strip():
            raise ValueError("giữ mức thấp hơn P1 của máy phải có lý do")
        return self


class BaseAccuracy(BaseModel):
    """Một dòng của ``eval/results/base_accuracy.json`` do ``eval/base_accuracy.py`` xuất: con số không đi một mình."""

    model_config = ConfigDict(extra="ignore")
    accuracy: float = Field(ge=0, le=1)
    measured_on: str = Field(min_length=8)
    n: int = Field(gt=0)
    role: Literal["giu_rieng"]  # số đo trên S1 hay S3 không được hiện (AG8)
    ruleset_version: str
    provider: str  # nhà cung cấp mô hình lúc đo; "none" là không dùng mô hình ngôn ngữ
    second_reader: bool
    notice_vi: str = Field(min_length=1)  # câu phải kèm mỗi khi trích số (eval/PROTOCOL.md mục 2.1)


def load_base_accuracy(path: Path, provider: str = "none", *, second_reader: bool = False) -> dict[str, Any]:
    """Độ chính xác nền đo trên tập giữ riêng, bằng đúng cấu hình đang chạy (research R8).

    Lần đo có hai cấu hình, mỗi cấu hình một dòng; chỉ dòng trùng cả bộ luật, mô hình và người đọc thứ hai được lên màn.
    Thiếu tệp, tệp hỏng hoặc phiên bản lệch thì trả ``{"measured": False, "label_vi": "chưa đo"}``, không có con số nào
    (AC-F13-20, AG8).
    """
    try:
        rows = TypeAdapter(list[BaseAccuracy]).validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, ValidationError):
        return dict(UNMEASURED)
    running = (RULESET_VERSION, provider, second_reader)
    data = next((r for r in rows if (r.ruleset_version, r.provider, r.second_reader) == running), None)
    if data is None:
        return dict(UNMEASURED)
    return {"measured": True, **data.model_dump(include={"accuracy", "measured_on", "n", "notice_vi"})}


def mask_proposal(view: dict[str, Any]) -> None:
    """Xóa mức, điểm và lý do của máy khỏi một biểu diễn sự vụ (tại chỗ). Giữ tin, vị trí, bằng chứng, nguy hiểm."""
    for key in (
        "priority",
        "urgency",
        "credibility",
        "actionability",
        "abstained",
        "decided_by",
        "rationale_vi",
    ):
        view[key] = None
    view["rule_hits"] = []
    if "criteria" in view:
        view["criteria"] = {}
    if "override_reason" in view:
        view["override_reason"] = None


def _scrub(entry: DecisionLogEntry) -> DecisionLogEntry:
    """Dòng chuyển trạng thái ghi "xếp mức P1": giữ dòng, bỏ mức."""
    reason = entry.payload.get("reason")
    if entry.action.startswith("STATE:") and isinstance(reason, str) and reason.startswith("xếp mức"):
        return entry.model_copy(update={"payload": {**entry.payload, "reason": "đã xếp mức"}})
    return entry


class BlindService:
    """Trạng thái và lệnh của chế độ đánh giá độc lập. Một thể hiện cho mỗi phiên của ``CommandCenter``."""

    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._records: dict[tuple[str, str], BlindAssessment] = {}
        self._switch = BlindSwitch()
        # Mã sự vụ đã có lúc bật công tắc: bật lúc đang chạy chỉ áp cho sự vụ tạo sau thời điểm này.
        self._preexisting: frozenset[str] = frozenset()

    # ------------------------------------------------------------------ chế độ và tập ca
    @property
    def enabled(self) -> bool:
        return self._c.settings.blind_assessment or self._switch.on

    def applies(self, inc: Incident) -> bool:
        """Chế độ có che đề xuất của ``inc``: bật bằng cấu hình thì mọi ca; công tắc chỉ ca tạo sau khi bật.

        So tập mã sự vụ đã có lúc bật, không so thời gian: phát lại chạy bằng giờ giả.
        """
        if self._c.settings.blind_assessment:
            return True
        return self._switch.on and inc.incident_id not in self._preexisting

    @staticmethod
    def is_possible_p1(inc: Incident) -> bool:
        """Tập "ca có thể là P1" (data-model.md mục 5): suy từ tín hiệu, không từ mức cuối.

        Có luật ``R_TINH_MANG_*`` kích hoạt (kể cả khi chỉ từ tin chia sẻ lại), hoặc nguy hiểm thuộc mắc kẹt, sạt lở,
        cấp cứu y tế, hoặc mức là ``CHO_NGUOI_DUYET``. Chưa xếp mức thì chưa có gì để che.
        """
        t = inc.triage
        if t is None:
            return False
        return (
            any(h.startswith("R_TINH_MANG") for h in t.rule_hits)
            or bool(_BLIND_HAZARDS & set(inc.hazards))
            or t.category == Priority.CHO_NGUOI_DUYET
        )

    def hides(self, inc: Incident, viewer_id: str | None) -> bool | None:
        """``None``: chế độ tắt (đầu ra không đổi). ``True``: che đề xuất. ``False``: ca không bị che."""
        if not self.enabled:
            return None
        if not self.applies(inc) or not self.is_possible_p1(inc):
            return False
        return viewer_id is None or (inc.incident_id, viewer_id) not in self._records

    def masks_interrupt(self, inc: Incident) -> bool:
        """Payload ``interrupt()`` của đồ thị duyệt không gắn với một người: che hết cho ca thuộc tập."""
        return self.applies(inc) and self.is_possible_p1(inc)

    def order(self, rows: list[tuple[Incident, bool | None]]) -> list[Incident]:
        """Hàng đợi: nhóm "Chờ bạn đánh giá" lên đầu, sắp theo thời gian chờ (không theo điểm của máy)."""
        waiting = sorted((i for i, hide in rows if hide), key=lambda i: i.first_reported_at)
        return [*waiting, *(i for i, hide in rows if not hide)]

    def _base_accuracy(self) -> dict[str, Any]:
        s = self._c.settings
        return load_base_accuracy(s.base_accuracy_path, s.llm_provider.value, second_reader=s.second_reader)

    def decorate(self, view: dict[str, Any], inc: Incident, viewer_id: str | None) -> dict[str, Any]:
        """Bổ sung khối ``blind`` cho người đã đánh giá (mức độc lập, đề xuất vừa hiện ra, mức cuối)."""
        rec = self._records.get((inc.incident_id, viewer_id or ""))
        if rec is not None:
            view["blind"] = {
                "independent": rec.independent.value,
                "system_proposal": rec.system_proposal.value if rec.system_proposal else None,
                "final": rec.final.value if rec.final else None,
                "agree": None if rec.system_proposal is None else rec.independent == rec.system_proposal,
                "base_accuracy": self._base_accuracy(),
            }
        return view

    def visible_ledger(
        self, entries: list[DecisionLogEntry], viewer_id: str | None, *, incident: Incident | None = None
    ) -> list[DecisionLogEntry]:
        """Nhật ký gửi tới bàn trực: bỏ dòng mang mức hay lý do của máy với ca còn che; chế độ tắt thì nguyên văn."""
        if not self.enabled:
            return entries
        hidden: dict[str, bool] = {}

        def is_hidden(iid: str | None) -> bool:
            if iid is None:
                return False
            if iid not in hidden:
                inc = (
                    incident
                    if incident is not None and incident.incident_id == iid
                    else self._c.store.incidents.get(iid)
                )
                hidden[iid] = inc is not None and bool(self.hides(inc, viewer_id))
            return hidden[iid]

        out: list[DecisionLogEntry] = []
        for e in entries:
            if not is_hidden(e.incident_id):
                out.append(e)
            elif e.action not in _LEAKING_ACTIONS and not e.action.startswith(_LEAKING_PREFIXES):
                out.append(_scrub(e))
        return out

    # ------------------------------------------------------------------ công tắc lúc chạy
    def mode(self) -> dict[str, Any]:
        """Trạng thái cho bàn trực: nguồn bật là cấu hình hay công tắc, kèm người bật và lúc bật."""
        if self._c.settings.blind_assessment:
            return {"on": True, "since": None, "changed_by_role": None, "source": "cau_hinh"}
        sw = self._switch
        if sw.on:
            return {
                "on": True,
                "since": sw.since.isoformat() if sw.since else None,
                "changed_by_role": sw.role,
                "source": "cong_tac",
            }
        return {"on": False, "since": None, "changed_by_role": None, "source": None}

    def set_mode(self, on: bool, reason: str, actor: Actor) -> dict[str, Any]:
        """Bật/tắt lúc đang chạy (``blind.mode``: chỉ người chỉ huy).

        Bật thì chụp tập mã sự vụ đang có; ca tạo sau đó mới bị che. Tắt khi cấu hình đang bật là 409: phải đổi cấu
        hình. Bấm lại cùng trạng thái không ghi thêm bản ghi và không phát lại sự kiện.
        """
        c = self._c
        with c.store.lock:
            c.check_role("blind.mode", actor, None, "bật/tắt đánh giá độc lập")
            if not strip_invisible(reason).strip():
                raise ValueError("phải ghi lý do khi bật/tắt đánh giá độc lập")
            if on:
                if self.enabled:
                    return self.mode()
                now = c.now()
                self._preexisting = frozenset(c.store.incidents)
                self._switch = BlindSwitch(
                    on=True,
                    changed_by=actor.actor_id,
                    role=actor.role.value if actor.role else None,
                    reason=reason,
                    since=now,
                )
                action = "BLIND_MODE_ON"
            else:
                if c.settings.blind_assessment:
                    raise ValueError(
                        "chế độ đánh giá độc lập đang bật bằng cấu hình CUUNAN_BLIND_ASSESSMENT; "
                        "phải đổi cấu hình để tắt"
                    )
                if not self._switch.on:
                    return self.mode()
                now = c.now()
                self._switch = BlindSwitch(
                    on=False,
                    changed_by=actor.actor_id,
                    role=actor.role.value if actor.role else None,
                    reason=reason,
                    since=now,
                )
                action = "BLIND_MODE_OFF"
            c.ledger.append(
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                action=action,
                payload={"reason": reason, "role": self._switch.role},
                at=now,
            )
            self._announce(now)
            return self.mode()

    def _announce(self, now: datetime) -> None:
        """SSE phát chung, không kèm lý do (như ``AutomationControl._announce``)."""
        self._c.store.emit("blind_mode", now, {"on": self._switch.on, "since": now.isoformat()})

    # ------------------------------------------------------------------ lệnh
    def assess(self, incident_id: str, priority: Priority, actor: Actor) -> dict[str, Any]:
        """Ghi mức độc lập (``BLIND_ASSESSMENT``) rồi mới trả chi tiết có đề xuất của máy."""
        c = self._c
        with c.store.lock:
            inc = c.incident(incident_id)
            if not self.enabled:
                raise ValueError("chế độ đánh giá độc lập đang tắt")
            c.check_role("blind.assess", actor, incident_id, "đánh giá độc lập")
            if priority not in _LEVELS:
                raise ValueError("mức độc lập phải là P1, P2 hoặc P3")
            if not self.applies(inc):
                raise ValueError("sự vụ có trước khi bật chế độ; không đánh giá độc lập")
            if not self.is_possible_p1(inc):
                raise ValueError("sự vụ không thuộc nhóm có thể là P1")
            key = (incident_id, actor.actor_id)
            if key in self._records:
                raise ValueError("đã đánh giá độc lập sự vụ này; không đánh giá lại sau khi thấy đề xuất")
            now = c.now()
            assert actor.role is not None  # check_role đã loại người không có vai
            # Ghi nhật ký TRƯỚC khi đề xuất rời máy chủ: mức độc lập không thể bị sửa theo đề xuất.
            c.ledger.append(
                actor_kind=ActorKind.HUMAN,
                actor_id=actor.actor_id,
                action="BLIND_ASSESSMENT",
                incident_id=incident_id,
                payload={"independent": priority.value, "role": actor.role.value},
                at=now,
            )
            self._records[key] = BlindAssessment(
                incident_id=incident_id,
                actor_id=actor.actor_id,
                role=actor.role,
                independent=priority,
                system_proposal=self._proposal(inc),
                at=now,
            )
            return c.incident_detail(incident_id, actor.actor_id)

    def finalize(
        self, incident_id: str, keep: Literal["own", "system"], reason: str, actor: Actor
    ) -> dict[str, Any]:
        """Chốt mức cuối (giữ mức của mình hoặc theo máy) và ghi ``BLIND_REVEAL``.

        Mức cuối khác mức hiện tại thì đi qua lệnh đổi mức có sẵn (POL-001 khi hạ P1, vai, lý do không rỗng); lệnh
        bị chặn thì không ghi ``BLIND_REVEAL`` và người chọn lại được.
        """
        c = self._c
        with c.store.lock:
            inc = c.incident(incident_id)
            if not self.enabled:
                raise ValueError("chế độ đánh giá độc lập đang tắt")
            c.check_role("blind.assess", actor, incident_id, "chốt mức đánh giá độc lập")
            if not self.applies(inc):
                raise ValueError("sự vụ có trước khi bật chế độ; không chốt đánh giá độc lập")
            rec = self._records.get((incident_id, actor.actor_id))
            if rec is None:
                raise ValueError("chưa đánh giá độc lập sự vụ này")
            if rec.final is not None:
                raise ValueError("đã chốt mức cuối")
            if keep == "system" and rec.system_proposal is None:
                raise ValueError("hệ thống không có đề xuất mức để theo")
            final = rec.independent if keep == "own" else rec.system_proposal
            assert final is not None
            checked = rec.model_copy(update={"final": final, "reason": reason})
            if inc.triage is not None and final != inc.triage.category:
                self._apply_level(inc, final, reason, actor)  # POL-001 chặn hạ P1 không lý do (403)
            BlindAssessment.model_validate(checked.model_dump())  # giữ mức thấp hơn P1 của máy phải có lý do
            self._records[(incident_id, actor.actor_id)] = checked
            c.ledger.append(
                actor_kind=ActorKind.HUMAN,
                actor_id=actor.actor_id,
                action="BLIND_REVEAL",
                incident_id=incident_id,
                payload={
                    "system_proposal": rec.system_proposal.value if rec.system_proposal else None,
                    "final": final.value,
                    "agree": None if rec.system_proposal is None else rec.independent == rec.system_proposal,
                },
                at=c.now(),
            )
            return c.incident_detail(incident_id, actor.actor_id)

    def _apply_level(self, inc: Incident, final: Priority, reason: str, actor: Actor) -> None:
        from cuunan.service.center import ReviewDecision  # nhập muộn: center nhập module này

        c = self._c
        if inc.incident_id in c.pending_reviews() and inc.state == IncidentState.REVIEW:
            c.review(inc.incident_id, ReviewDecision(action="doi_muc", priority=final, reason=reason), actor)
        else:
            c.set_priority(inc.incident_id, final, reason, actor)

    def _proposal(self, inc: Incident) -> Priority | None:
        """Mức máy đề xuất lúc người đã chọn mức. Ca đã do người quyết thì tính lại bằng quy tắc (không có LLM)."""
        t = inc.triage
        if t is None:
            return None
        category = t.category
        if t.decided_by == ActorKind.HUMAN:
            category = self._c._score(inc, self._c.now())[
                0
            ].category  # cùng ngưỡng và lớp nguy cơ như lần xếp mức
        return category if category in _LEVELS else None

    # ------------------------------------------------------------------ thống kê
    def stats(self) -> dict[str, Any]:
        """Bất đồng tổng hợp: chỉ ca có đề xuất của máy để so (``n`` là cỡ mẫu). Không có cột theo người."""
        with self._c.store.lock:
            pairs = [(r.independent, r.system_proposal) for r in self._records.values() if r.system_proposal]
        n = len(pairs)
        agree = sum(1 for own, sys_ in pairs if own == sys_)
        lower = sum(1 for own, sys_ in pairs if sys_ and _SEVERITY[own] < _SEVERITY[sys_])
        higher = sum(1 for own, sys_ in pairs if sys_ and _SEVERITY[own] > _SEVERITY[sys_])
        return {
            "n": n,
            "agree": agree,
            "rate": round((n - agree) / n, 4) if n else None,  # tỷ lệ bất đồng; None khi chưa có mẫu
            "human_lower": lower,
            "human_higher": higher,
            "base_accuracy": self._base_accuracy(),
        }
