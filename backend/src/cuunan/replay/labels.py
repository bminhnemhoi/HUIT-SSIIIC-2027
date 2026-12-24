"""F13 xuất nhãn vận hành từ nhật ký (GĐ1, AC-F13-28, FR-024): việc của người thành nhãn cho người đánh giá nội bộ.

Mỗi bản ghi nhật ký do NGƯỜI ký thuộc một trong năm loại thành đúng một dòng nhãn (``data-model.md`` mục "OverrideLabel"):

=========================  =============  ==========================================  ==================
Bản ghi nhật ký            ``kind``       ``system_value``                            ``human_value``
=========================  =============  ==========================================  ==================
``PRIORITY_OVERRIDE``      ``DOI_MUC``    mức cũ (``from``)                           mức người chọn
``STATE:REVIEW->REJECTED`` ``BAC_BO``     ``REVIEW`` (máy chờ người xem)              ``REJECTED``
``EDIT_FIELDS``            ``SUA_TRUONG`` giá trị cũ, ``field`` nêu trường            giá trị mới
``SPLIT``                  ``TACH``       sự vụ gốc                                   tin được tách ra
``MANUAL_MERGE``           ``GOP``        sự vụ bị gộp                                sự vụ giữ lại
=========================  =============  ==========================================  ==================

Một lần sửa nhiều trường ghi nhiều bản ghi ``EDIT_FIELDS`` (mỗi trường một bản ghi), nên ra nhiều dòng nhãn: đúng một
dòng cho mỗi bản ghi. Gộp tay đóng sự vụ bị gộp qua ``REVIEW->REJECTED``; bước đó là một phần của lệnh gộp, không phải
người trực bác bỏ tin, nên không ra nhãn ``BAC_BO``. Duyệt mà giữ nguyên mức cũng ghi ``PRIORITY_OVERRIDE`` (``from``
bằng ``to``) nhưng không sửa gì, nên không ra nhãn ``DOI_MUC``.

Nhãn mang phiên bản bộ quy tắc của bản ghi và phiên bản mô hình của lần máy đề xuất gần nhất trên cùng sự vụ. Lý do đã che (số điện thoại, tọa độ, tên); mã người là mã, không họ tên. Mọi dòng ở trạng thái
``NHAN_VAN_HANH_CHUA_RA``: chưa ai rà, nên bộ đánh giá KHÔNG nạp tập này làm nhãn vàng của tập kiểm thử đóng băng
(``reject_operating_labels``; ``load_scenario`` gọi nó). Tệp chỉ dùng nội bộ, không ra ngoài hệ thống (bất biến 6).

Chưa có: lệnh hay điểm cuối API để xuất, và bản ghi kiểm toán của lần xuất (số dòng, phiên bản; spec "Xuất tập nhãn
vận hành"): vai người đánh giá nội bộ chưa có trong bảng quyền.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Literal

from cuunan.domain.models import DecisionLogEntry, Strict
from cuunan.drills.corrections import CorrectionKind, human_corrections
from cuunan.ledger.redact import redact_free_text
from cuunan.nlp.normalize import LANDLINE, PHONE

LABEL_STATUS = "NHAN_VAN_HANH_CHUA_RA"
LABEL_STATUS_VI = "nhãn vận hành, chưa rà"
UNKNOWN_ACTOR_ID = "khong-ro-danh-tinh"
_ACTOR_ID = re.compile(r"[\w.:-]{1,64}")


class OperatingLabelsRejectedError(ValueError):
    """Bộ đánh giá gặp nhãn vận hành chưa rà trong một tập đóng băng."""


class OverrideLabel(Strict):
    kind: CorrectionKind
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


def export_override_labels(entries: Iterable[DecisionLogEntry]) -> list[OverrideLabel]:
    """Nhãn vận hành từ các bản ghi của người, theo thứ tự nhật ký; bản ghi của hệ thống hay thiếu trường bị bỏ qua."""
    entries = list(entries)
    corrections = {e.seq: c for e, c in human_corrections(entries)}
    labels: list[OverrideLabel] = []
    model_of: dict[str | None, str] = {}  # mô hình của lần máy xử lý gần nhất trên từng sự vụ
    for e in entries:
        if e.model_version:
            model_of[e.incident_id] = e.model_version
        if (found := corrections.get(e.seq)) is None:
            continue
        kind, field, system, human = found
        reason = e.payload.get("reason")
        labels.append(
            OverrideLabel(
                kind=kind,
                incident_id=e.incident_id,
                ledger_seq=e.seq,
                field=field,
                system_value=_text(system),
                human_value=_text(human),
                reason_masked=redact_free_text(reason) if isinstance(reason, str) else "",
                actor_id=_actor(e.actor_id),
                rules_version=e.ruleset_version,
                model_version=model_of.get(e.incident_id),
            )
        )
    return labels


def write_labels_jsonl(labels: Iterable[OverrideLabel], path: Path) -> int:
    """Ghi mỗi nhãn một dòng JSON (UTF-8); trả số dòng."""
    rows = [json.dumps(lb.model_dump(mode="json"), ensure_ascii=False) for lb in labels]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in rows), encoding="utf-8")
    return len(rows)


def reject_operating_labels(rows: Iterable[dict[str, Any]]) -> None:
    """Bộ đánh giá gọi trước khi nạp nhãn vàng: có dòng nhãn vận hành chưa rà thì từ chối cả tập."""
    if any(r.get("status") == LABEL_STATUS for r in rows):
        raise OperatingLabelsRejectedError(
            f"tập có nhãn vận hành chưa rà ({LABEL_STATUS_VI}): không nạp vào tập kiểm thử đóng băng"
        )
