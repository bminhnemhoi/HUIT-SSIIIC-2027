"""Ảnh kèm tin trong luồng tiếp nhận (F21 T018, T019, T028; contracts/image-api.md, data-model mục 5–7, mục 10).

Ba chặng, cùng nguyên tắc khóa như phần văn bản của ``CommandCenter.ingest``:

1. ``store_uploads`` (ngoài khóa kho): giải mã, xóa EXIF, lưu tệp, tính dấu vân tay.
2. ``record_received`` (dưới khóa kho, cùng lúc lưu tin): mỗi ảnh một bản ghi ``IMAGE:RECEIVED``.
3. ``process`` sau khi sự vụ đã được xếp mức từ văn bản: gọi mô hình đọc ảnh NGOÀI khóa, rồi lấy khóa chỉ để ghi
   bằng chứng loại ``anh`` (trọng số 0), cờ và nhật ký.

Ảnh không bao giờ gọi ``transition``, ``_walk``, ``_retriage`` hay ``_open_review`` (data-model mục 10): ảnh không đổi
mức hay trạng thái, không thêm nguồn và không cộng vào C (AC-F21-04). Việc duy nhất ảnh làm với số nguồn là chiều giảm:
hai số gửi cùng một bức tính một người quan sát (``origin_keys``, AC-F21-09), nên C có thể thấp đi. Quan sát ảnh không
điền vào tin đã trích (AC-F21-05).

Chế độ ``thread`` (API) xếp chặng 3 vào một luồng nền để mã phiếu trả về ngay; chế độ ``sync`` (kiểm thử, phát lại)
chạy chặng 3 trước khi ``ingest`` trả về, để kết quả tất định.
"""

from __future__ import annotations

import hashlib
import logging
import queue
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal

from cuunan.domain.enums import ActorKind, EvidenceType, ResultSource, Role
from cuunan.domain.models import EvidenceItem
from cuunan.extraction.image_models import (
    TRI_STATE_VI,
    WATER_LEVEL_VI,
    FlagConclusion,
    FlagStatus,
    ImageAttachment,
    ImageFlag,
    ImageFlagKind,
    ImageObservation,
    flag_reason,
    flag_sort_key,
)
from cuunan.extraction.vision import VisionCache, VisionClient, describe_image
from cuunan.fusion.image_checks import (
    FlagDraft,
    KnownImage,
    SeenImage,
    capture_flag,
    duplicate_flag,
    frame_flag,
    image_origin_key,
    life_signal,
    narrative_flags,
    repost_signs_flag,
    same_message_conflict,
)
from cuunan.fusion.image_hash import fingerprints, in_plain_frame, signature
from cuunan.store.media import MediaStore, StoredImage
from cuunan.store.staged import StagedImages

if TYPE_CHECKING:
    from cuunan.domain.models import Incident
    from cuunan.service.center import CommandCenter

log = logging.getLogger(__name__)

IMAGE_ONLY_TEXT = "[Tin chỉ có ảnh]"
DISCLAIMER_VI = "Mô tả do máy tạo, có thể sai"
GEO_HINT_VI = "vị trí ghi trong ảnh — gợi ý, cần hỏi lại"
REVIEW_HINT_VI = "Muốn đổi mức hay bác bỏ, dùng thao tác duyệt của sự vụ."
ImageStatus = Literal["cho_mo_ta", "da_mo_ta", "chua_mo_ta_duoc", "khong_mo_ta"]


@dataclass(frozen=True, slots=True)
class ImageUpload:
    """Một ảnh như kênh gửi tới: ``mime`` người gửi khai (chỉ để tham khảo) và nội dung base64."""

    mime: str
    data_b64: str


class ImagesExpiredError(ValueError):
    """Tin chỉ có ảnh, mà mọi ảnh đã khai đều hết hạn giữ tạm: không còn gì để nhận (422)."""


class FlagClosedError(ValueError):
    """Cờ đã có kết luận (409)."""


class ImageService:
    """Ảnh, quan sát và cờ của MỘT phiên vận hành. Tệp ảnh trên đĩa và bộ đệm mô tả dùng chung các phiên."""

    def __init__(
        self,
        center: CommandCenter,
        media: MediaStore,
        client: VisionClient | None,
        cache: VisionCache,
        *,
        mode: Literal["sync", "thread"] = "sync",
    ) -> None:
        self._center = center
        self.media = media
        self.staged = StagedImages()  # ảnh tải lên trước khi gửi tin (F05 T038); phiên mới thì trống
        self.client = client
        self.cache = cache
        self.mode = mode
        self.attachments: dict[str, ImageAttachment] = {}
        self._by_msg: dict[str, list[str]] = {}
        self._prints: dict[str, tuple[int, ...]] = {}
        self._framed: dict[str, bool] = {}  # IMG-K1, tính lúc lưu để khỏi đọc đĩa khi đang giữ khóa kho
        self._describable: dict[str, bool] = {}
        self._pictures: dict[str, str] = {}  # ảnh → ảnh đầu tiên cùng bức: khóa người quan sát (F21 T024)
        self._signatures: dict[str, bytes | None] = {}  # tính lại được từ tệp, không lưu
        self.status: dict[str, ImageStatus] = {}
        self.observations: dict[str, ImageObservation] = {}
        self._flags: dict[str, ImageFlag] = {}
        self._queue: queue.Queue[tuple[str, str] | None] | None = None
        self._worker: threading.Thread | None = None
        self.idle = threading.Event()
        self.idle.set()

    # ------------------------------------------------------------------ chặng 1, ngoài khóa
    def store_uploads(
        self, uploads: Sequence[ImageUpload], *, msg_id: str, received_at: datetime
    ) -> list[ImageAttachment]:
        s = self._center.settings
        if len(uploads) > s.max_images:
            raise ValueError(f"mỗi tin nhận tối đa {s.max_images} ảnh")
        out: list[ImageAttachment] = []
        for pos, up in enumerate(uploads):
            if not up.data_b64:
                continue  # phần tử rỗng: không có gì để lưu
            stored = self.media.put(
                up.data_b64, up.mime, msg_id=msg_id, position=pos, received_at=received_at
            )
            prints = self._fingerprints(stored)
            if not prints and stored.mime != "khac":
                # Tệp không nằm được trong kho: vẫn nhận tin, bàn trực thấy có một ảnh chưa đọc được
                stored = replace(stored, mime="khac", describable=False)
            att = ImageAttachment(
                image_id=stored.image_id,
                msg_id=msg_id,
                sha256=stored.sha256,
                fingerprint=prints[0] if prints else None,
                mime=stored.mime,
                width=stored.width,
                height=stored.height,
                size_bytes=max(stored.size_bytes, 1),
                captured_at=stored.captured_at,
                captured_at_invalid=stored.captured_at_invalid,
                geo_ref=stored.geo_ref,
                exif_stripped=stored.exif_stripped,
                stored_ref=stored.stored_ref,
                position=pos,
                received_at=received_at,
            )
            self._prints[att.image_id] = prints
            self._framed[att.image_id] = bool(prints) and self._in_frame(stored)
            self._describable[att.image_id] = stored.describable
            out.append(att)
        return out

    def _fingerprints(self, stored: StoredImage) -> tuple[int, ...]:
        if stored.mime == "khac":
            return ()
        try:
            return fingerprints(self.media.path_of(stored).read_bytes())
        except OSError:
            log.warning("không đọc lại được ảnh %s để tính dấu vân tay", stored.image_id)
            return ()

    def _in_frame(self, stored: StoredImage) -> bool:
        try:
            return in_plain_frame(self.media.path_of(stored).read_bytes())
        except OSError:
            return False

    def origin_keys(self, msg_id: str) -> list[str]:
        """Khóa người quan sát theo từng bức ảnh của một tin đã ghi nhận; tin không có ảnh thì rỗng."""
        return sorted({self._pictures[i] for i in self._by_msg.get(msg_id, []) if i in self._pictures})

    def _picture_key(self, att: ImageAttachment) -> str:
        """Gán lúc ghi nhận, dưới khóa kho: so với mọi ảnh đã ghi, nên thứ tự xử lý tin về sau không đổi kết quả."""
        match = image_origin_key(self._seen(att), (self._seen(a) for a in self.attachments.values()))
        return att.image_id if match is None else self._pictures.get(match, match)

    def _seen(self, att: ImageAttachment) -> SeenImage:
        prints = self._prints.get(att.image_id, ())
        return SeenImage(att.image_id, att.sha256, prints, lambda: self._signature(att))

    def _signature(self, att: ImageAttachment) -> bytes | None:
        if att.image_id not in self._signatures:
            try:
                data = self.media.path_of(att.stored_ref).read_bytes()
                self._signatures[att.image_id] = signature(data)
            except (OSError, ValueError):
                self._signatures[att.image_id] = None
        return self._signatures[att.image_id]

    # ------------------------------------------------------------------ chặng 2, dưới khóa kho
    def record_received(self, atts: Sequence[ImageAttachment], now: datetime) -> None:
        for att in atts:
            self._pictures[att.image_id] = self._picture_key(att)
            self.attachments[att.image_id] = att
            self._by_msg.setdefault(att.msg_id, []).append(att.image_id)
            self.status[att.image_id] = "cho_mo_ta" if self._describable[att.image_id] else "khong_mo_ta"
            self._center.ledger.append(
                actor_kind=ActorKind.SYSTEM,
                actor_id="cong-tiep-nhan",
                action="IMAGE:RECEIVED",
                payload={
                    "image_id": att.image_id,
                    "msg_id": att.msg_id,
                    "sha256": att.sha256,
                    "fingerprint_hex": f"{att.fingerprint:016x}" if att.fingerprint is not None else None,
                    "mime": att.mime,
                    "size_bytes": att.size_bytes,
                    "has_captured_at": att.captured_at is not None,
                    "has_geo": att.geo_ref is not None,
                },
                at=now,
            )

    # ------------------------------------------------------------------ chặng 3
    def submit(self, msg_id: str, incident_id: str) -> None:
        """Xếp việc mô tả ảnh của một tin. ``sync``: chạy ngay; ``thread``: luồng nền (không chặn mã phiếu)."""
        if not self._by_msg.get(msg_id):
            return
        if self.mode == "sync":
            self.process(msg_id, incident_id)
            return
        if self._queue is None:
            self._queue = queue.Queue()
            self._worker = threading.Thread(target=self._run, name="image-worker", daemon=True)
            self._worker.start()
        self.idle.clear()
        self._queue.put((msg_id, incident_id))

    def _run(self) -> None:
        q = self._queue
        assert q is not None
        while True:
            job = q.get()
            try:
                if job is None:
                    return
                self.process(*job)
            except Exception:  # một ảnh hỏng không được giết luồng nền
                log.exception("lỗi khi xử lý ảnh của tin %s", job[0] if job else "?")
            finally:
                q.task_done()
                if q.unfinished_tasks == 0:
                    self.idle.set()

    def stop(self) -> None:
        if self._queue is not None:
            self._queue.put(None)

    def resume(self) -> None:
        """Xếp lại việc mô tả các ảnh còn "chờ mô tả" của lần chạy trước (kho bền, F03 FR-009)."""
        with self._center.store.lock:
            jobs = [
                (msg_id, incident_id)
                for msg_id, ids in self._by_msg.items()
                if any(self.status.get(i) == "cho_mo_ta" for i in ids)
                and (incident_id := self._center.store.msg_to_incident.get(msg_id)) is not None
            ]
        for msg_id, incident_id in jobs:
            self.submit(msg_id, incident_id)

    def process(self, msg_id: str, incident_id: str) -> None:
        """Mô tả ảnh NGOÀI khóa kho, rồi ghi kết quả dưới khóa. Không đổi mức hay trạng thái của sự vụ."""
        center = self._center
        image_ids = list(self._by_msg.get(msg_id, []))
        with center.store.lock:
            seen_sha = self._described_sha(center.store.msg_to_incident.get(msg_id, incident_id))
        results: dict[str, tuple[ImageObservation | None, str | None, int]] = {}
        for image_id in image_ids:
            att = self.attachments[image_id]
            if not self._describable[image_id] or att.sha256 in seen_sha:
                continue
            seen_sha.add(att.sha256)
            try:
                data = self.media.path_of(att.stored_ref).read_bytes()
                results[image_id] = describe_image(att, data, self.client, self.cache, center.settings)
            except (OSError, ValueError) as exc:
                log.warning("không mô tả được ảnh %s: %s", image_id, type(exc).__name__)
                results[image_id] = (None, "không đọc lại được tệp ảnh", 0)
        with center.store.lock:
            # Người trực có thể đã gộp hay tách tin trong lúc mô hình chạy: kết quả vào sự vụ đang giữ tin
            inc = center.store.incidents.get(center.store.msg_to_incident.get(msg_id, incident_id))
            if inc is None or center.store.messages.get(msg_id) is None:
                return  # dữ liệu demo vừa được làm mới
            self._record(inc, msg_id, image_ids, results)

    def _described_sha(self, incident_id: str) -> set[str]:
        return {
            self.attachments[o.image_id].sha256
            for o in self.observations.values()
            if self._incident_of(o.image_id) == incident_id
        }

    def _incident_of(self, image_id: str) -> str | None:
        return self._center.store.msg_to_incident.get(self.attachments[image_id].msg_id)

    def _placed(self, f: ImageFlag) -> ImageFlag:
        """Cờ đi theo tin mang ảnh: sự vụ bị gộp hay tách thì cờ hiện ở sự vụ đang giữ tin đó."""
        home = self._incident_of(f.image_id)
        return f if home in (None, f.incident_id) else f.model_copy(update={"incident_id": home})

    def _record(
        self,
        inc: Incident,
        msg_id: str,
        image_ids: list[str],
        results: dict[str, tuple[ImageObservation | None, str | None, int]],
    ) -> None:
        center, now = self._center, self._center.now()
        req = center._requests.get(msg_id)
        msg = center.store.messages[msg_id]
        life_fired = bool(inc.triage and any(h.startswith("R_TINH_MANG") for h in inc.triage.rule_hits))
        known = self._known_images(exclude=inc.incident_id)
        levels = []
        new_evidence: list[EvidenceItem] = []
        for image_id in image_ids:
            att = self.attachments[image_id]
            drafts: list[tuple[FlagDraft, ResultSource]] = []
            problem = self._problem(att)
            if problem is not None:
                drafts.append((FlagDraft(problem, "IMG-F1"), ResultSource.RULES))
            prints = self._prints.get(image_id, ())
            if prints and (dup := duplicate_flag(prints, inc.first_reported_at, known)) is not None:
                drafts.append((dup, ResultSource.RULES))
            if (old := capture_flag(att.captured_at, inc.first_reported_at)) is not None:
                drafts.append((old, ResultSource.RULES))
            if image_id in results:
                obs, reason, attempts = results[image_id]
                if obs is None:
                    self.status[image_id] = "chua_mo_ta_duoc"
                    drafts.append(
                        (
                            FlagDraft(ImageFlagKind.CHUA_MO_TA_DUOC, "IMG-F2", detail=reason or "không rõ"),
                            ResultSource.RULES,
                        )
                    )
                else:
                    self.status[image_id] = "da_mo_ta"
                    self.observations[image_id] = obs
                    new_evidence.append(self._evidence(obs, msg_id))
                    self._log_described(inc, obs, attempts)
                    levels.append(obs.water_level)
                    if (repost := repost_signs_flag(obs)) is not None:
                        drafts.append((repost, obs.source))
                    if (life := life_signal(obs, life_rule_fired=life_fired)) is not None:
                        drafts.append((life, ResultSource.RULES))
                    for d in narrative_flags(
                        obs, text=msg.text, people_count=req.people_count if req else None
                    ):
                        drafts.append((d, ResultSource.RULES))
            elif self.status[image_id] == "cho_mo_ta":
                self.status[image_id] = "da_mo_ta"  # cùng tệp đã được mô tả trong sự vụ này: không sinh thêm
            # Mô hình tắt, hỏng hay không để ý khung: luật vẫn báo. Mô hình đã nói rồi thì không gắn thêm cờ cùng ý.
            if self._framed.get(image_id) and not any(d.rule_id == "IMG-M1" for d, _ in drafts):
                drafts.append((frame_flag(), ResultSource.RULES))
            for draft, origin in drafts:
                self._add_flag(inc, image_id, draft, origin, now)
                if draft.kind is ImageFlagKind.TRUNG_ANH_SU_VU_KHAC:
                    self._link_back(inc, draft, now)  # AC-F21-09: liên kết hiện ở cả hai sự vụ
            self._emit_image(inc.incident_id, image_id)
        if same_message_conflict(levels):
            first = next(i for i in image_ids if i in self.observations)
            self._add_flag(
                inc,
                first,
                FlagDraft(ImageFlagKind.ANH_CUNG_TIN_KHONG_KHOP, "IMG-R3"),
                ResultSource.RULES,
                now,
            )
        if new_evidence:
            # Bằng chứng trọng số 0: không gọi credibility() hay _retriage (AC-F21-04)
            inc.evidence = [*inc.evidence, *new_evidence]

    def _link_back(self, inc: Incident, d: FlagDraft, now: datetime) -> None:
        other = self._center.store.incidents.get(d.related_incident_id or "")
        if other is None or d.matched_image_id is None:
            return
        already = any(
            f.incident_id == other.incident_id
            and f.kind is ImageFlagKind.TRUNG_ANH_SU_VU_KHAC
            and f.related_incident_id == inc.incident_id
            for f in self._flags.values()
        )
        if not already:
            back = FlagDraft(
                ImageFlagKind.TRUNG_ANH_SU_VU_KHAC,
                "IMG-D2",
                related_incident_id=inc.incident_id,
                hamming=d.hamming,
                incident_ref=inc.ticket_code or inc.incident_id,
            )
            self._add_flag(other, d.matched_image_id, back, ResultSource.RULES, now)

    def _problem(self, att: ImageAttachment) -> ImageFlagKind | None:
        if att.mime == "khac":
            return ImageFlagKind.DINH_DANG_KHONG_DOC_DUOC
        if att.size_bytes > self._center.settings.image_max_bytes:
            return ImageFlagKind.ANH_VUOT_CO
        return None

    def _known_images(self, *, exclude: str) -> dict[str, KnownImage]:
        out: dict[str, KnownImage] = {}
        for image_id, prints in self._prints.items():
            if not prints:
                continue
            other_id = self._incident_of(image_id)
            if other_id is None or other_id == exclude:
                continue
            other = self._center.store.incidents.get(other_id)
            if other is None:
                continue
            out[image_id] = KnownImage(prints, other_id, other.ticket_code or "", other.first_reported_at)
        return out

    @staticmethod
    def _evidence(obs: ImageObservation, msg_id: str) -> EvidenceItem:
        people = "không rõ số" if obs.people_visible is None else str(obs.people_visible)
        detail = (
            f"Ảnh: nước {WATER_LEVEL_VI[obs.water_level]}; thấy {people} người; "
            f"trên mái: {TRI_STATE_VI[obs.on_roof]}; thuyền: {TRI_STATE_VI[obs.boat_visible]}; "
            f"hư hại: {TRI_STATE_VI[obs.structural_damage]}"
        )
        return EvidenceItem(
            evidence_id=obs.evidence_id,
            type=EvidenceType.ANH,
            detail=detail,
            source=f"ảnh kèm tin {msg_id}, mô tả bởi mô hình cục bộ {obs.model_version} ({obs.source.value})",
            at=obs.described_at,
            weight=0.0,
        )

    def _log_described(self, inc: Incident, obs: ImageObservation, attempts: int) -> None:
        self._center.ledger.append(
            actor_kind=ActorKind.MODEL,
            actor_id="doc-anh",
            action="IMAGE:DESCRIBED",
            incident_id=inc.incident_id,
            payload={
                "image_id": obs.image_id,
                "evidence_id": obs.evidence_id,
                "water_level": obs.water_level.value,
                "people_visible": obs.people_visible,
                "on_roof": obs.on_roof.value,
                "boat_visible": obs.boat_visible.value,
                "structural_damage": obs.structural_damage.value,
                "repost_signs": [s.value for s in obs.repost_signs],
                "scene_sha256": hashlib.sha256(obs.scene_vi.encode()).hexdigest(),
                "source": obs.source.value,
                "attempts": attempts,
            },
            model_version=obs.model_version,
            at=self._center.now(),
        )

    def _add_flag(
        self, inc: Incident, image_id: str, d: FlagDraft, origin: ResultSource, now: datetime
    ) -> ImageFlag:
        flag = ImageFlag(
            image_id=image_id,
            incident_id=inc.incident_id,
            kind=d.kind,
            reason_vi=flag_reason(d.kind, detail=d.detail, incident=d.incident_ref, day=d.day),
            origin=origin,
            related_incident_id=d.related_incident_id,
            hamming=d.hamming,
            created_at=now,
        )
        self._flags[flag.flag_id] = flag
        self._center.ledger.append(
            actor_kind=ActorKind.SYSTEM,
            actor_id="doi-chieu-anh",
            action="IMAGE:FLAG",
            incident_id=inc.incident_id,
            payload={
                "flag_id": flag.flag_id,
                "image_id": image_id,
                "kind": flag.kind.value,
                "origin": origin.value,
                "related_incident_id": flag.related_incident_id,
                "hamming": flag.hamming,
                "rule_id": d.rule_id,
            },
            at=now,
        )
        self._center.store.emit(
            "image_flag",
            now,
            {
                "incident_id": inc.incident_id,
                "flag_id": flag.flag_id,
                "kind": flag.kind.value,
                "status": "mo",
            },
        )
        return flag

    def _emit_image(self, incident_id: str, image_id: str) -> None:
        self._center.store.emit(
            "image",
            self._center.now(),
            {"incident_id": incident_id, "image_id": image_id, "status": self.status[image_id]},
        )

    # ------------------------------------------------------------------ đọc
    def flags(self, *, status: FlagStatus | None = None, incident_id: str | None = None) -> list[ImageFlag]:
        rows = [
            f
            for f in map(self._placed, self._flags.values())
            if (status is None or f.status is status)
            and (incident_id is None or f.incident_id == incident_id)
        ]
        return sorted(rows, key=flag_sort_key)

    def flag(self, flag_id: str) -> ImageFlag:
        return self._placed(self._flags[flag_id])

    def observations_for(self, incident_id: str) -> list[ImageObservation]:
        return [o for o in self.observations.values() if self._incident_of(o.image_id) == incident_id]

    def images_for(self, incident_id: str) -> list[ImageAttachment]:
        msgs = [m for m, i in self._center.store.msg_to_incident.items() if i == incident_id]
        return [self.attachments[i] for m in msgs for i in self._by_msg.get(m, [])]

    def view(self, incident_id: str) -> list[dict[str, Any]]:
        """Khối ``images`` của chi tiết sự vụ (contracts/image-api.md). Không có tọa độ, ``stored_ref`` hay ``geo_ref``."""
        out = []
        for att in self.images_for(incident_id):
            obs = self.observations.get(att.image_id)
            out.append(
                {
                    "image_id": att.image_id,
                    "msg_id": att.msg_id,
                    "media_url": f"/api/media/{att.image_id}",
                    "status": self.status.get(att.image_id, "khong_mo_ta"),
                    "captured_at": att.captured_at.isoformat() if att.captured_at else None,
                    "captured_at_vi": att.captured_at.strftime("%H:%M %d/%m/%Y")
                    if att.captured_at
                    else "không rõ thời điểm chụp",
                    "geo_hint_vi": GEO_HINT_VI if att.geo_ref else None,
                    "observation": None
                    if obs is None
                    else {
                        "water_level": obs.water_level.value,
                        "people_visible": obs.people_visible,
                        "on_roof": obs.on_roof.value,
                        "boat_visible": obs.boat_visible.value,
                        "structural_damage": obs.structural_damage.value,
                        "repost_signs": [s.value for s in obs.repost_signs],
                        "scene_vi": obs.scene_vi,
                        "source": obs.source.value,
                        "model_version": obs.model_version,
                        "disclaimer_vi": DISCLAIMER_VI,
                    },
                    "flags": [
                        flag_view(f)
                        for f in self.flags(incident_id=incident_id)
                        if f.image_id == att.image_id
                    ],
                }
            )
        return out

    def counts(self, incident_id: str) -> tuple[int, int]:
        """(số ảnh, số cờ đang mở) cho danh sách sự vụ."""
        n = len(self.images_for(incident_id))
        open_flags = sum(
            1
            for f in map(self._placed, self._flags.values())
            if f.incident_id == incident_id and f.status is FlagStatus.MO
        )
        return n, open_flags

    # ------------------------------------------------------------------ người kết luận cờ
    def review_flag(
        self,
        flag_id: str,
        conclusion: FlagConclusion,
        note: str | None,
        *,
        actor_id: str,
        role: Role,
        redact: Callable[[str], str],
    ) -> ImageFlag:
        """Ghi kết luận của người (dưới khóa kho). Không gọi review(), set_priority() hay transition()."""
        flag = self.flag(flag_id)
        if flag.status is FlagStatus.DA_KET_LUAN:
            raise FlagClosedError("cờ đã có kết luận")
        clean = redact(note) if note else None
        closed = flag.model_copy(
            update={
                "status": FlagStatus.DA_KET_LUAN,
                "conclusion": conclusion,
                "note": clean,
                "reviewed_by": actor_id,
                "reviewed_role": role,
            }
        )
        closed = ImageFlag.model_validate(closed.model_dump())
        self._flags[flag_id] = closed
        now = self._center.now()
        self._center.ledger.append(
            actor_kind=ActorKind.HUMAN,
            actor_id=actor_id,
            action="IMAGE:FLAG_REVIEWED",
            incident_id=flag.incident_id,
            payload={
                "flag_id": flag_id,
                "conclusion": conclusion.value,
                "note_sha256": hashlib.sha256(clean.encode()).hexdigest() if clean else None,
                "role": role.value,
            },
            at=now,
        )
        self._center.store.emit(
            "image_flag",
            now,
            {
                "incident_id": flag.incident_id,
                "flag_id": flag_id,
                "kind": flag.kind.value,
                "status": "da_ket_luan",
            },
        )
        return closed


def flag_view(f: ImageFlag) -> dict[str, Any]:
    return {
        "flag_id": f.flag_id,
        "image_id": f.image_id,
        "incident_id": f.incident_id,
        "kind": f.kind.value,
        "reason_vi": f.reason_vi,
        "origin": f.origin.value,
        "related_incident_id": f.related_incident_id,
        "hamming": f.hamming,
        "created_at": f.created_at.isoformat(),
        "status": f.status.value,
        "conclusion": f.conclusion.value if f.conclusion else None,
        "note": f.note,
        "reviewed_by": f.reviewed_by,
        "reviewed_role": f.reviewed_role.value if f.reviewed_role else None,
    }
