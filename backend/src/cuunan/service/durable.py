"""Phiên vận hành còn nguyên sau khi tiến trình tắt (F03 US3: T016, T017; FR-007 đến FR-009, FR-011).

Các bảng chính do kho bền tự giữ (``store/sqlite.py``). Tệp này lo phần còn lại:

- **đăng ký** những trạng thái nằm ngoài các bảng (phương án đang chờ, nguồn từng trường, ảnh, hộ dân, đánh giá độc lập,
  công tắc dừng tự động hóa…) để chúng được ghi cùng giao dịch với kho;
- **dựng lại** phiên lúc khởi động: suy ra những gì suy được từ kho, đối chiếu kho với nhật ký và với điểm lưu của đồ thị.

Ba tệp ghi theo thứ tự: nhật ký (ngay lúc quyết định), điểm lưu (khi một nút xong), kho (khi nhả khóa). Vì vậy tiến trình
chết giữa một thao tác thì nhật ký đi trước kho. Thao tác đó chưa trả lời cho ai và chưa gửi gì ra ngoài (hộp thư đi nằm
trong kho), nên kho ở trạng thái trước thao tác là trạng thái đúng; các bản ghi nhật ký thừa được nêu ở ``STORE:KHOI_PHUC``
và sự vụ liên quan vào hàng "Cần người xem" để người trực làm lại. Không bước nào được tự chạy tiếp.
"""

from __future__ import annotations

import logging
import secrets
import time
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from cuunan.cards.channel import CardJob
from cuunan.domain.enums import ActorKind, IncidentState
from cuunan.domain.households import CheckRequest, Episode, Household, HouseholdLink, HouseholdStatus
from cuunan.domain.models import CAPAlert, DecisionLogEntry, Incident
from cuunan.extraction.image_models import ImageAttachment, ImageFlag, ImageObservation
from cuunan.extraction.service import Origin
from cuunan.ledger import GENESIS
from cuunan.sandbox.models import SimulatedWatch
from cuunan.service.automation import AutomationSwitch
from cuunan.service.blind import BlindAssessment, BlindSwitch
from cuunan.service.images import ImageStatus
from cuunan.service.plan_version import ProposedPlan
from cuunan.store.checkpoints import clear_checkpoints

if TYPE_CHECKING:
    from langchain_core.runnables import RunnableConfig

    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

RESTORE_ACTION = "STORE:KHOI_PHUC"
_CLOCK_STEP = timedelta(seconds=5)  # giờ kịch bản ghi lại tối đa mỗi 5 giây khi không có thay đổi nào khác


class StateMismatchError(RuntimeError):
    """Kho bền và nhật ký quyết định không thuộc cùng một phiên: không dựng lại được, không đoán."""


def _thread(thread_id: str) -> RunnableConfig:
    return {"configurable": {"thread_id": thread_id}}


class SessionKeeper:
    def __init__(self, center: CommandCenter) -> None:
        self._c = center
        self._saved: dict[str, Any] = {}  # phần "session" của lần chạy trước
        self._clock_mark: tuple[datetime, int] | None = None

    # ------------------------------------------------------------------ trước khi nạp
    def admit(self) -> None:
        """Quyết định có nạp phiên cũ không, trước khi bất cứ phần nào được dựng lại.

        Tiến trình chết giữa lúc làm mới dữ liệu demo: nhật ký đã mở chuỗi mới mà kho còn dữ liệu cũ. Làm nốt việc xóa.
        Nhật ký thuộc chuỗi khác (tệp bị thay hay bị xóa): báo lỗi, vì sự vụ sẽ không còn dấu vết quyết định.
        """
        c = self._c
        if not c.store.restored:
            c.checkpointer = clear_checkpoints(c.checkpointer)  # kho mới: không luồng cũ nào còn chủ
            return
        saved = c.store.peek("session")
        ledger = saved.get("ledger") or {}
        if not ledger.get("entries"):
            return  # lần chạy trước chưa có bản ghi nào lúc ghi kho: mọi bản ghi đều đến sau
        first = c.ledger.at(0)
        if first is not None and first.hash == ledger["chain"]:
            return
        if (
            first is not None
            and first.action == "LEDGER:CHUOI_MOI"
            and first.payload.get("previous_boot_id") == saved.get("boot_id")
        ):
            log.warning("lần chạy trước dừng giữa lúc làm mới dữ liệu demo: xóa nốt dữ liệu cũ")
            c.store.reset()
            c.checkpointer = clear_checkpoints(c.checkpointer)
            return
        raise StateMismatchError(
            "Kho bền và nhật ký quyết định trong thư mục trạng thái không cùng một phiên (tệp nhật ký bị thay hoặc bị xóa). "
            "Trả lại đúng tệp ledger.sqlite3, hoặc cất phiên cũ bằng: python -m cuunan.ops.reset --yes"
        )

    # ------------------------------------------------------------------ đăng ký với kho
    def attach(self) -> None:
        c, store = self._c, self._c.store
        keep = store.attach
        from cuunan.service.center import IngestResult

        keep("ingest_results", IngestResult, lambda: store.ingest_results, store.ingest_results.update)
        # Theo tin: nguồn từng trường, giá trị chỉ do mô hình, giá trị người trực đã đặt
        keep("provenance", dict[str, Origin], lambda: c._provenance, c._provenance.update)
        keep("model_only", tuple[str, ...], lambda: c._model_only, c._model_only.update)
        keep("merge_reasons", tuple[str, ...], lambda: c._merge_reasons, c._merge_reasons.update)
        keep("human_set", set[str], lambda: c._human_set, c._human_set.update)
        keep("text_contacts", tuple[str, ...], lambda: c._text_contacts, c._text_contacts.update)
        keep("citizen_safe_at", datetime, lambda: c._citizen_safe_at, c._citizen_safe_at.update)
        keep("early_safe", datetime, lambda: c._early_safe, c._early_safe.update)
        c.citizen_danger.attach(keep)  # người dân báo vẫn còn nguy hiểm, chưa ai liên lạc
        # Phương án đang chờ: mã luồng của đồ thị và đội giữ cho P1 chờ xem lại
        keep("plan_threads", str, lambda: c._plan_threads, c._plan_threads.update)
        keep("held_teams", dict[str, str], lambda: c._held_teams, c._held_teams.update)
        keep("plans_proposed", ProposedPlan, lambda: c._proposed, c._proposed.update)
        keep("pending_docs", tuple[str, str], lambda: c._pending_docs, c._pending_docs.update)
        keep("report_areas", list[str], lambda: c._report_areas, c._report_areas.update)
        keep("cap_status_reasons", str, lambda: c._cap_status_reasons, c._cap_status_reasons.update)
        blind = c.blind
        keep("blind_records", BlindAssessment, lambda: blind._records, blind._records.update, pair=True)
        self._attach_images()
        self._attach_households()
        keep("session", Any, self._session, self._restore_session)

    def _attach_images(self) -> None:
        keep, im = self._c.store.attach, self._c.images
        keep("image_attachments", ImageAttachment, lambda: im.attachments, im.attachments.update)
        keep("image_by_msg", list[str], lambda: im._by_msg, im._by_msg.update, mutable=True)
        keep("image_prints", tuple[int, ...], lambda: im._prints, im._prints.update)
        keep("image_framed", bool, lambda: im._framed, im._framed.update)
        keep("image_pictures", str, lambda: im._pictures, im._pictures.update)
        keep("image_describable", bool, lambda: im._describable, im._describable.update)
        keep("image_status", ImageStatus, lambda: im.status, im.status.update)
        keep("image_observations", ImageObservation, lambda: im.observations, im.observations.update)
        keep("image_flags", ImageFlag, lambda: im._flags, im._flags.update)

    def _attach_households(self) -> None:
        keep, hh = self._c.store.attach, self._c.households

        def registry(rows: dict[str, Household]) -> None:
            hh.load(
                list(rows.values())
            )  # thay sổ nạp từ tệp kịch bản: sổ đang dùng lúc tắt máy mới là sổ đúng

        keep("households", Household, lambda: hh._households, registry)
        keep("household_events", list[HouseholdStatus], lambda: hh._events, hh._events.update, mutable=True)
        keep("household_requests", CheckRequest, lambda: hh._requests, hh._requests.update)
        # F38: đợt của sổ hộ; nạp sau sổ (nạp sổ mở lại EP-1), nên đợt đã lưu thay đợt mặc định
        keep("household_episodes", Episode, lambda: hh._episodes, hh._episodes.update)
        # F38 US7: liên kết hộ–sự vụ theo thứ tự gắn (bản ghi bất biến, gỡ gắn thay bằng bản active=False)
        keep(
            "household_links",
            HouseholdLink,
            lambda: {f"{i:07d}": lk for i, lk in enumerate(hh._links)},
            lambda rows: hh._links.extend(rows[k] for k in sorted(rows)),
        )
        keep(
            "household_before_link",
            HouseholdStatus | None,
            lambda: hh._before_link,
            hh._before_link.update,
            pair=True,
        )
        # F38 US6: sự vụ khảo sát vùng theo ô (lớp số nhà nạp lại từ tệp kịch bản mỗi lần mở)
        si = self._c.silence
        keep("silence_checks", str, lambda: si._checks, si._checks.update)
        # F40: danh sách theo dõi mô phỏng của sa bàn
        sb = self._c.sandbox
        keep("sandbox_watches", SimulatedWatch, lambda: sb._watches, sb._watches.update)
        # F32: đợt, danh sách nhận tin, hàng đợi tin (tắt ngang thì gửi tiếp đúng tin còn chờ), câu trả lời, liên kết
        self._c.checkin.attach(keep)
        self._c.interop.attach(keep)
        self._c.team_presses.attach(keep)  # lần đội báo muộn, lần bấm đã áp dụng (gửi lại không ghi hai lần)
        self._c.team_contact.attach(keep)  # lần cuối có tin của đội, lần báo im lặng, đội vừa bị thu hồi lệnh

    def _session(self) -> dict[str, Any]:
        """Các giá trị đơn của phiên, mỗi giá trị một dòng."""
        c = self._c
        first, entries = c.ledger.at(0), len(c.ledger)
        # Luồng khác ghi nhật ký ngoài khóa kho: đọc băm của đúng bản ghi thứ ``entries``, không đọc bản ghi cuối
        last = c.ledger.at(entries - 1)
        return {
            "boot_id": c.store.boot_id,
            # Đầu chuỗi và chỗ nhật ký đã tới lúc ghi kho: lần khởi động sau biết thao tác nào chưa kịp vào kho
            "ledger": {
                "chain": first.hash if first is not None else None,
                "entries": entries,
                "head": last.hash if last is not None else GENESIS,
            },
            "data_scenario": c.data_scenario,
            "clock": self._clock(entries),
            "cap": {
                "last_by_scope": {k: cap.model_dump(mode="json") for k, cap in c._last_caps.items()},
                "ids": sorted(c._cap_ids),
                "released": sorted(c._released_caps),
            },
            "broken_plans": sorted(c._broken_plans),
            "automation": c.automation._switch.model_dump(mode="json"),
            "blind": {
                "switch": c.blind._switch.model_dump(mode="json"),
                "preexisting": sorted(c.blind._preexisting),
            },
        }

    def _clock(self, entries: int) -> str | None:
        """Giờ kịch bản lúc ghi kho, khi đồng hồ đang theo trình phát lại; đồng hồ máy thì không cần nhớ."""
        c = self._c
        if c._clock is c._base_clock:
            return None
        now, mark = c.now(), self._clock_mark
        if mark is None or mark[1] != entries or abs(now - mark[0]) >= _CLOCK_STEP:
            self._clock_mark = mark = (now, entries)
        return mark[0].isoformat()

    def _restore_session(self, rows: dict[str, Any]) -> None:
        c = self._c
        self._saved = rows
        c.data_scenario = rows.get("data_scenario")
        cap = rows.get("cap") or {}
        # Kho lưu trước 24/12 chỉ có một đợt CAP, của cả trạm chỉ huy ("last")
        last = cap.get("last_by_scope") or ({"": cap["last"]} if cap.get("last") else {})
        c._last_caps.update({k: CAPAlert.model_validate(v) for k, v in last.items()})
        c._cap_ids.update(cap.get("ids", ()))
        c._released_caps.update(cap.get("released", ()))
        c._broken_plans.update(rows.get("broken_plans", ()))
        # Công tắc an toàn: đang dừng thì khởi động lại vẫn dừng, chỉ người chỉ huy bật lại (POL-024)
        if (switch := rows.get("automation")) is not None:
            c.automation._switch = AutomationSwitch.model_validate(switch)
        if (blind := rows.get("blind")) is not None:
            c.blind._switch = BlindSwitch.model_validate(blind["switch"])
            c.blind._preexisting = frozenset(blind["preexisting"])

    # ------------------------------------------------------------------ dựng lại
    def recover(self) -> None:
        """(Đang giữ khóa kho) Nối phiên vừa nạp với đồng hồ, nhật ký và điểm lưu. Phiên mới thì không làm gì."""
        c = self._c
        if not c.store.restored:
            return
        self._resume_clock()
        undone, missing = self._compare_ledger()
        self._derive()
        cut_threads = {
            ":".join(e.idempotency_key.split(":")[:2]) for e in undone if e.idempotency_key is not None
        }
        broken = self._check_plans(cut_threads) + self._check_reviews(cut_threads)
        # Thao tác bị cắt ngang có thể là lệnh của người: sự vụ về trạng thái trước lệnh, và người trực phải biết.
        touched = {e.incident_id for e in undone if e.incident_id is not None}
        for incident_id in sorted(touched - {i.incident_id for i in broken}):
            if (inc := c.store.incidents.get(incident_id)) is not None:
                broken.append(inc)
        for inc in broken:
            c.needs_review.flag_checkpoint(inc)
        if not (c.store.messages or undone or missing):
            return  # chưa có dữ liệu nào của phiên trước để nói tới
        c.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="supervisor",
            action=RESTORE_ACTION,
            payload={
                "previous_boot_id": self._saved.get("boot_id"),
                "boot_id": c.store.boot_id,
                "incidents": len(c.store.incidents),
                "messages": len(c.store.messages),
                "unfinished_messages": sum(1 for m in c.store.messages if m not in c.store.msg_to_incident),
                "plans_waiting": len(c._plan_threads),
                "reviews_waiting": len(c._review_open),
                "undone_from_seq": undone[0].seq if undone else None,
                "undone_entries": len(undone),
                "missing_entries": missing,
                "flagged_incidents": [i.incident_id for i in broken],
            },
            at=c.now(),
        )
        log.info(
            "đã dựng lại phiên trước: %d sự vụ, %d phương án chờ duyệt, %d thao tác dở",
            len(c.store.incidents),
            len(c._plan_threads),
            len(undone),
        )

    def _resume_clock(self) -> None:
        """Dữ liệu của kịch bản phát lại mang giờ kịch bản. Chạy tiếp 1x từ giờ đó, như sau tin cuối của một lượt phát
        (AC-F04-22); theo giờ máy thì mọi sự vụ thành "quá hạn" ngay khi mở lại."""
        c, saved = self._c, self._saved.get("clock")
        if saved is None:
            return
        last, started = datetime.fromisoformat(saved), time.monotonic()
        c.set_clock(lambda: last + timedelta(seconds=time.monotonic() - started))

    def _compare_ledger(self) -> tuple[list[DecisionLogEntry], int]:
        """Các bản ghi nhật ký của thao tác chưa kịp vào kho, và số bản ghi kho đã thấy mà nhật ký không còn.

        Trường hợp sau chỉ xảy ra khi mất điện với ``CUUNAN_LEDGER_SYNC=NORMAL``.
        """
        c = self._c
        seen = self._saved.get("ledger") or {"entries": 0, "head": None}
        entries, now = int(seen["entries"]), len(c.ledger)
        if now < entries:
            log.error("nhật ký thiếu %d bản ghi cuối mà kho bền đã thấy", entries - now)
            return [], entries - now
        last = c.ledger.at(entries - 1) if entries else None
        if last is not None and last.hash != seen["head"]:
            raise StateMismatchError(
                "Kho bền và nhật ký quyết định lệch nhau: cùng chuỗi nhưng khác bản ghi."
            )
        tail = [e for i in range(entries, now) if (e := c.ledger.at(i)) is not None]
        return tail, 0

    def _derive(self) -> None:
        """Những gì suy được từ kho thì không lưu riêng: bản trích xuất theo tin và bộ nhớ của bộ gộp trùng."""
        c = self._c
        for msg_id, incident_id in c.store.msg_to_incident.items():
            inc = c.store.incidents[incident_id]
            c._requests.update({r.report_id: r for r in inc.requests if r.report_id == msg_id})
            msg = c.store.messages[msg_id]
            c.dedup.remember(incident_id, msg.text, msg.address_hint)
        for inc in c.store.incidents.values():
            if inc.merged_into is not None:
                c.dedup.retire(inc.incident_id)
            if inc.split_from is not None:
                c.dedup.forbid_pair(inc.split_from, inc.incident_id)
        # F15 T024: lượt gửi thẻ và tin thu hồi chỉ sống trong phiên; bản mới nhất chưa tới đội thì gửi lại từ đầu
        active = set(c.store.active_card_ids.values())
        for card in c.store.cards.values():
            held = card.card_id in active or (card.status == "thu_hoi" and card.channel_version is not None)
            if held and not card.channel_delivered:
                c._card_jobs[card.card_id] = CardJob(card.card_id, card.version, c.now())

    def _waiting_at(self, graph: Any, thread: str, node: str) -> bool:
        """Điểm lưu của luồng đọc được và luồng đang dừng đúng ở ``node``."""
        try:
            return node in graph.get_state(_thread(thread)).next
        except Exception as exc:  # tệp hỏng, dạng tuần tự hóa lạ: mọi lỗi đọc đều là "không đọc được"
            log.error("không đọc được điểm lưu của luồng %s (%s)", thread, type(exc).__name__)
            return False

    def _check_plans(self, cut_threads: set[str]) -> list[Incident]:
        c, broken = self._c, []
        for plan_id, thread in list(c._plan_threads.items()):
            plan = c.store.plans.get(plan_id)
            if plan is None or plan.status != "DE_XUAT":
                del c._plan_threads[plan_id]
                continue
            if thread not in cut_threads and self._waiting_at(c.dispatch_graph, thread, "await_approval"):
                continue
            self.reopen_plan(plan_id)
            broken += [c.incident(a.incident_id) for a in plan.assignments]
        return broken

    def reopen_plan(self, plan_id: str) -> None:
        """Mở luồng mới cho một phương án còn ``DE_XUAT`` mà luồng cũ không đọc được hay đã hỏng giữa chừng.

        Luồng mới dừng ngay ở điểm chờ người. Phương án chỉ được từ chối (``_broken_plans``): sự vụ về hàng chờ bằng quyết
        định của người chỉ huy, rồi lập phương án mới. Không có luồng nào thì sự vụ kẹt ở ``PROPOSED``, kể cả P1.
        """
        c = self._c
        thread = f"dispatch:{secrets.token_hex(5)}"
        values = {"thread": thread, "plan_id": plan_id, "has_assignments": True}
        c.dispatch_graph.update_state(_thread(thread), values, as_node="propose")
        c.dispatch_graph.invoke(None, _thread(thread))
        c._plan_threads[plan_id] = thread
        c._broken_plans.add(plan_id)

    def _check_reviews(self, cut_threads: set[str]) -> list[Incident]:
        """Mọi sự vụ ở REVIEW có một luồng đang hỏi người. Luồng hỏng thì hỏi lại từ đầu: câu hỏi không có tác dụng phụ."""
        c, broken = self._c, []
        for inc in c.store.incidents.values():
            if inc.state != IncidentState.REVIEW:
                continue
            thread = f"review:{inc.incident_id}"
            if thread not in cut_threads and self._waiting_at(c.review_graph, thread, "ask"):
                c._review_open.add(inc.incident_id)
                continue
            c.checkpointer.delete_thread(thread)
            c._open_review(inc)
            broken.append(inc)
        return broken
