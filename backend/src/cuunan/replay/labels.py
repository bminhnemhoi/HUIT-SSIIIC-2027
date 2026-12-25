"""F13, F37 xuất nhãn vận hành từ nhật ký (AC-F13-28, AC-F37-01, AC-F37-07): việc của người thành nhãn cho người đánh giá
nội bộ. Hàm thuần: chỉ đọc bản ghi, không đổi quy tắc, trọng số hay mức nào.

Mỗi bản ghi nhật ký do NGƯỜI ký thuộc một trong bảy loại thành đúng một dòng nhãn (F13 ``data-model.md`` mục
"OverrideLabel", F37 ``research.md`` R-04):

=========================  ===================  ====================================  ============================
Bản ghi nhật ký            ``kind``             ``system_value``                      ``human_value``
=========================  ===================  ====================================  ============================
``PRIORITY_OVERRIDE``      ``DOI_MUC``          mức hệ thống xếp gần nhất             mức người chọn
``STATE:REVIEW->REJECTED`` ``BAC_BO``           ``REVIEW`` (máy chờ người xem)        ``REJECTED``
``EDIT_FIELDS``            ``SUA_TRUONG``       giá trị của hệ thống, ``field`` nêu   giá trị mới
                                                trường
``SET_LOCATION``           ``SUA_TRUONG``       mã xã trước khi ghim (rỗng: chưa      mã xã sau khi ghim
                                                rõ), ``field`` là ``commune_code``
``SPLIT``                  ``TACH``             sự vụ gốc                             tin được tách ra
``MANUAL_MERGE``           ``GOP``              sự vụ bị gộp                          sự vụ giữ lại
``CALLBACK``               ``KET_QUA_GOI_LAI``  mức hệ thống xếp gần nhất             kết quả gọi lại
``STATE:EN_ROUTE->…``      ``KET_QUA_THUC_DIA`` mức hệ thống xếp gần nhất             ``da_an_toan`` hoặc
                                                                                      ``khong_tiep_can``
=========================  ===================  ====================================  ============================

Năm loại đầu đọc qua ``drills/corrections.py``, nên số lần sửa khớp với báo cáo sau diễn tập; hai loại sau là kết quả, không
phải lần sửa. Một lần sửa nhiều trường ghi nhiều bản ghi ``EDIT_FIELDS`` (mỗi trường một bản ghi), nên ra nhiều dòng nhãn.
Không ra nhãn: duyệt mà giữ nguyên mức; bước đóng sự vụ bị gộp (một phần của lệnh gộp); ghim lại trong cùng một xã.

``system_value`` là giá trị của HỆ THỐNG, không phải giá trị đứng ngay trước: người đổi P3 thành P1 rồi P2 thì cả hai nhãn
có ``system_value`` là P3. Lần người đưa về đúng giá trị của hệ thống không ra nhãn (R-04) mà nằm ở
``LabelRun.back_to_system``, để người đọc biết lần sửa trước đó trên sự vụ không còn đứng.

Nhãn mang phiên bản bộ quy tắc của bản ghi và phiên bản mô hình của lần máy đề xuất gần nhất trên cùng sự vụ. Lý do đã che
(số điện thoại, tọa độ, tên); mã người là mã, không họ tên. ``source`` tách nhãn của buổi phát lại, diễn tập khỏi vận hành
thật. Mọi dòng ở trạng thái ``NHAN_VAN_HANH_CHUA_RA``: chưa ai rà, nên bộ đánh giá KHÔNG nạp tập này làm nhãn vàng
(``reject_operating_labels``; ``load_scenario`` gọi nó). ``allowed_purposes`` chỉ có ``danh_gia``: chưa có dòng mục đích
huấn luyện nào được duyệt trong DPIA (F37 T003). Tệp chỉ dùng nội bộ, không ra ngoài hệ thống (bất biến 6).

Lần xuất có quyền, có kiểm chuỗi và có bản ghi ``EXPORT`` nằm ở ``service/label_export.py``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, NamedTuple

from cuunan.domain.enums import ActorKind
from cuunan.domain.models import DecisionLogEntry, Strict
from cuunan.drills.corrections import CorrectionKind, human_corrections
from cuunan.ledger.redact import redact_free_text
from cuunan.nlp.normalize import LANDLINE, PHONE

LABEL_STATUS = "NHAN_VAN_HANH_CHUA_RA"
LABEL_STATUS_VI = "nhãn vận hành, chưa rà"
UNKNOWN_ACTOR_ID = "khong-ro-danh-tinh"
_ACTOR_ID = re.compile(r"[\w.:-]{1,64}")

LabelKind = CorrectionKind | Literal["KET_QUA_GOI_LAI", "KET_QUA_THUC_DIA"]
LabelSource = Literal["van_hanh", "phat_lai"]
LEGAL_BASIS = "Luật 91/2025/QH15 Điều 19 khoản 1 điểm a"  # cơ sở của việc xử lý gốc (F37 research R-09)
# Đội báo kết quả bằng nút bấm; hai bước này chỉ người đi được (domain/state_machine.py)
_FIELD_RESULTS = {"STATE:EN_ROUTE->RESOLVED": "da_an_toan", "STATE:EN_ROUTE->BLOCKED": "khong_tiep_can"}


class OperatingLabelsRejectedError(ValueError):
    """Bộ đánh giá gặp nhãn vận hành chưa rà trong một tập đóng băng."""


class OverrideLabel(Strict):
    kind: LabelKind
    incident_id: str | None
    ledger_seq: int
    field: str | None = None  # chỉ ``SUA_TRUONG``: trường được sửa
    system_value: str
    human_value: str
    reason_masked: str
    actor_id: str
    rules_version: str
    model_version: str | None
    status: Literal["NHAN_VAN_HANH_CHUA_RA"] = LABEL_STATUS
    # F37 data-model mục 2.1: trường tùy chọn, tệp nhãn cũ của F13 vẫn đọc được
    label_id: str | None = None  # ``lbl-<ledger_seq>-<field>``
    source: LabelSource | None = None  # ``None``: nơi gọi không nói, nên không coi là vận hành thật
    origin_at: datetime | None = None  # giờ của thao tác
    legal_basis: str | None = None  # dữ liệu phát lại là tổng hợp nên không có
    allowed_purposes: tuple[Literal["danh_gia"], ...] = ("danh_gia",)


class LabelRun(NamedTuple):
    labels: list[OverrideLabel]
    back_to_system: list[int]  # số thứ tự bản ghi mà người đưa về đúng giá trị của hệ thống


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, list):
        return ",".join(str(v) for v in value)
    return str(value)


def _actor(actor_id: str) -> str:
    """Mã người, không họ tên: chuỗi có khoảng trắng hay dáng số điện thoại không phải mã."""
    if _ACTOR_ID.fullmatch(actor_id) and not (PHONE.search(actor_id) or LANDLINE.search(actor_id)):
        return actor_id
    return UNKNOWN_ACTOR_ID


def _outcome(e: DecisionLogEntry) -> tuple[LabelKind, str] | None:
    """Kết quả gọi lại hoặc kết quả đội báo từ thực địa; ``None`` nếu bản ghi không phải hai loại đó."""
    if e.actor_kind != ActorKind.HUMAN:
        return None
    if e.action == "CALLBACK" and (result := e.payload.get("result")):
        return "KET_QUA_GOI_LAI", str(result)
    if found := _FIELD_RESULTS.get(e.action):
        return "KET_QUA_THUC_DIA", found
    return None


def read_labels(entries: Iterable[DecisionLogEntry], source: LabelSource | None = None) -> LabelRun:
    """Nhãn vận hành từ các bản ghi của người, theo thứ tự nhật ký; bản ghi của hệ thống hay thiếu trường bị bỏ qua.

    ``source``: nguồn do nơi gọi biết chắc. Dù nơi gọi nói gì, mọi nhãn sau lần phát lại đầu tiên trong chuỗi vẫn là
    ``phat_lai``: từ đó kho có tin của kịch bản, tới khi làm mới dữ liệu (lúc đó chuỗi cũng thay mới).
    """
    entries = list(entries)
    corrections = {e.seq: c for e, c in human_corrections(entries)}
    run = LabelRun([], [])
    model_of: dict[str | None, str] = {}  # mô hình của lần máy xử lý gần nhất trên từng sự vụ
    level_of: dict[str | None, str] = {}  # mức hệ thống tự xếp gần nhất; mức giữ theo người không tính
    system_of: dict[tuple[str | None, str], Any] = {}  # (sự vụ, trường) → giá trị của hệ thống
    human_of: dict[tuple[str | None, str], Any] = {}  # (sự vụ, trường) → giá trị người đặt gần nhất
    for e in entries:
        if e.model_version:
            model_of[e.incident_id] = e.model_version
        if e.action == "REPLAY:BAT_DAU":
            source = "phat_lai"
        elif e.action == "TRIAGE" and e.payload.get("decided_by") != ActorKind.HUMAN:
            level_of[e.incident_id] = str(e.payload.get("category") or "")
        if found := corrections.get(e.seq):
            kind, field, system, human = found
            if kind in ("DOI_MUC", "SUA_TRUONG"):
                key = (e.incident_id, field or kind)
                if key not in human_of or human_of[key] != system:  # giá trị đứng trước là của hệ thống
                    system_of[key] = system
                human_of[key] = human
                system = system_of[key]
        elif outcome := _outcome(e):
            kind, human = outcome
            field, system = None, level_of.get(e.incident_id)
        else:
            continue
        before, after = _text(system), _text(human)
        if before == after:
            run.back_to_system.append(e.seq)
            continue
        reason = e.payload.get("reason") or e.payload.get("note")
        run.labels.append(
            OverrideLabel(
                kind=kind,
                incident_id=e.incident_id,
                ledger_seq=e.seq,
                field=field,
                system_value=before,
                human_value=after,
                reason_masked=redact_free_text(reason) if isinstance(reason, str) else "",
                actor_id=_actor(e.actor_id),
                rules_version=e.ruleset_version,
                model_version=model_of.get(e.incident_id),
                label_id=f"lbl-{e.seq}-{field or '_'}",
                source=source,
                origin_at=e.at,
                legal_basis=LEGAL_BASIS if source == "van_hanh" else None,
            )
        )
    return run


def export_override_labels(entries: Iterable[DecisionLogEntry]) -> list[OverrideLabel]:
    """Riêng năm loại lần sửa của F13 (AC-F13-28), không có kết quả gọi lại và kết quả thực địa."""
    return [lb for lb in read_labels(entries).labels if not lb.kind.startswith("KET_QUA")]


def label_line(label: OverrideLabel) -> str:
    """Một dòng của tệp nhãn (UTF-8, có xuống dòng)."""
    return json.dumps(label.model_dump(mode="json"), ensure_ascii=False) + "\n"


def write_labels_jsonl(labels: Iterable[OverrideLabel], path: Path) -> int:
    """Ghi mỗi nhãn một dòng JSON (UTF-8); trả số dòng."""
    rows = [label_line(lb) for lb in labels]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(rows), encoding="utf-8")
    return len(rows)


def reject_operating_labels(rows: Iterable[dict[str, Any]]) -> None:
    """Bộ đánh giá gọi trước khi nạp nhãn vàng: có dòng nhãn vận hành chưa rà thì từ chối cả tập."""
    if any(r.get("status") == LABEL_STATUS for r in rows):
        raise OperatingLabelsRejectedError(
            f"tập có nhãn vận hành chưa rà ({LABEL_STATUS_VI}): không nạp vào tập kiểm thử đóng băng"
        )
