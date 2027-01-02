"""F37 (bản rút gọn): xuất nhãn vận hành thành tệp nội bộ và bản tổng hợp "người đã sửa gì" (AC-F13-28, FR-024 của F13).

Hệ thống chỉ chỉ ra chỗ nên xem lại. Mô-đun này không có đường nào ghi vào quy tắc, trọng số, lời nhắc, cấu hình hay mức của
sự vụ; thứ duy nhất nó ghi là một bản ghi ``EXPORT`` cho mỗi lần lấy tệp. Muốn đổi quy tắc thì người phụ trách sửa mã và qua
duyệt như mọi thay đổi khác.

Quyền: ``ledger.export`` (chỉ huy, quản trị), vì tệp nhãn là một phần của nhật ký. Chuỗi băm đứt thì không ra tệp. Tài khoản
theo xã chỉ nhận nhãn của sự vụ mình được xem.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from datetime import UTC
from typing import TYPE_CHECKING, Any

from cuunan import RULESET_VERSION
from cuunan.domain.models import ProposedAction
from cuunan.domain.state_machine import Actor
from cuunan.drills.report import CORRECTION_VI
from cuunan.ledger import CANONICAL_VERSION
from cuunan.replay.labels import (
    LABEL_STATUS,
    LABEL_STATUS_VI,
    LabelKind,
    LabelRun,
    OverrideLabel,
    label_line,
    read_labels,
)

if TYPE_CHECKING:
    from cuunan.domain.models import DecisionLogEntry
    from cuunan.service.center import CommandCenter

OP = "ledger.export"
REPORT = "nhan_van_hanh"  # khóa ``report`` của bản ghi EXPORT, để phân biệt với bản xuất cả nhật ký

NOTE_VI = (
    "Nhãn là việc người trực đã làm, chưa ai rà, nên chưa chắc đúng. Không quy tắc, trọng số, lời nhắc hay mức ưu tiên nào "
    "bị đổi. Muốn đổi quy tắc thì phải có người xem các bản ghi, sửa mã và duyệt."
)
SIMULATED_VI = "Có nhãn từ buổi phát lại hoặc diễn tập với dữ liệu tổng hợp, không phải vận hành thật."

KIND_VI: dict[LabelKind, str] = {
    **CORRECTION_VI,  # pyright: ignore[reportAssignmentType]
    "KET_QUA_GOI_LAI": "kết quả gọi lại",
    "KET_QUA_THUC_DIA": "kết quả đội báo từ thực địa",
}
# Người nên xem lại cái gì; hệ thống không tự làm bước nào sau đó
_REVIEW_VI: dict[LabelKind, str] = {
    "DOI_MUC": "Xem lại quy tắc xếp mức ở các bản ghi này.",
    "BAC_BO": "Xem vì sao tin sai vào được hàng chờ duyệt.",
    "SUA_TRUONG": "Xem lại bước đọc trường này trong tin.",
    "TACH": "Xem lại bước gộp trùng: máy đã gộp tin của hai vụ khác nhau.",
    "GOP": "Xem lại bước gộp trùng: máy đã để riêng tin của cùng một vụ.",
    "KET_QUA_GOI_LAI": "So mức máy xếp với điều người dân xác nhận.",
    "KET_QUA_THUC_DIA": "So mức máy xếp với điều đội thấy tại chỗ.",
}
# Loại có tập giá trị đóng: đếm được "từ gì thành gì". Loại khác mang mã sự vụ, mã tin hoặc danh sách nên chỉ đếm số lần
_COUNT_CHANGES = frozenset({"DOI_MUC", "KET_QUA_GOI_LAI", "KET_QUA_THUC_DIA"})


def _collect(center: CommandCenter, actor: Actor) -> tuple[list[DecisionLogEntry], LabelRun]:
    """(Dưới khóa kho) Chuỗi đã kiểm và nhãn người gọi được xem; đứt chuỗi thì ``LedgerIntegrityError``."""
    entries = center.ledger.verified_snapshot()
    run = read_labels(entries, "phat_lai" if center.data_synthetic else "van_hanh")
    if center.report_communes(actor) is None:  # tài khoản không có phạm vi xã
        return entries, run
    known = center.store.incidents

    def seen(incident_id: str | None) -> bool:
        return incident_id in known and center.sees(actor, incident_id)

    incident_of = {e.seq: e.incident_id for e in entries}
    return entries, LabelRun(
        [lb for lb in run.labels if seen(lb.incident_id)],
        [seq for seq in run.back_to_system if seen(incident_of[seq])],
    )


def _header(entries: list[DecisionLogEntry], run: LabelRun) -> dict[str, Any]:
    """Phần chung của tệp và của bản tổng hợp. ``status`` cũng ở đây nên bộ đánh giá từ chối cả tệp không có nhãn nào."""
    simulated = any(lb.source != "van_hanh" for lb in run.labels)
    return {
        "status": LABEL_STATUS,
        "status_vi": LABEL_STATUS_VI,
        "note_vi": NOTE_VI,
        "simulated": simulated,
        "simulated_vi": SIMULATED_VI if simulated else None,
        "labels": len(run.labels),
        "entries": len(entries),
        "head": entries[-1].hash if entries else None,
        "to_seq": entries[-1].seq if entries else None,
        "rules_version": RULESET_VERSION,  # bộ quy tắc đang chạy; từng nhãn mang phiên bản lúc người quyết
    }


def export_labels(center: CommandCenter, actor: Actor) -> tuple[str, str]:
    """Tệp nhãn (JSONL, dòng đầu là tóm tắt) và tên tệp. Ghi đúng một ``EXPORT``, sau khi chốt chuỗi như bản xuất nhật ký.

    Tệp chỉ dùng nội bộ: không có lựa chọn gửi ra ngoài. Thứ tự cổng chính sách rồi vai giống ``export_ledger``.
    """
    with center.store.lock:
        request = {"audience": "noi_bo", "format": "jsonl", "report": REPORT}
        allowed = center.policy.enforce(
            ProposedAction(
                action="XUAT_BAO_CAO",
                actor_kind=actor.kind,
                actor_id=actor.actor_id,
                actor_role=actor.role,
                payload=request,
            )
        )
        center.check_role(OP, actor, action_vi="xuất nhãn vận hành")
        entries, run = _collect(center, actor)
        now = center.now()
        header = {
            "kind": "summary",
            **_header(entries, run),
            "exported_at": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        }
        text = json.dumps(header, ensure_ascii=False) + "\n" + "".join(map(label_line, run.labels))
        center.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action="EXPORT",
            payload={
                "audience": "noi_bo",
                "report": REPORT,
                "labels": len(run.labels),
                "entries": header["entries"],
                "head": header["head"],
                "to_seq": header["to_seq"],
                "canonical_version": CANONICAL_VERSION,
                "rules_version": RULESET_VERSION,
                "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "role": actor.role.value if actor.role else None,
                **allowed.trace,
            },
            at=now,
            approver_id=actor.actor_id,
        )
    return text, f"nhan-van-hanh-{(header['head'] or 'rong')[:12]}.jsonl"


def label_summary(center: CommandCenter, actor: Actor) -> dict[str, Any]:
    """Người đã sửa gì của máy, gom theo loại, trường, phiên bản quy tắc và nguồn. Chỉ đọc, không ghi nhật ký.

    Mỗi nhóm kèm số thứ tự mọi bản ghi làm bằng chứng. Không có tỷ lệ hay kết luận: đếm bao nhiêu nói bấy nhiêu.
    """
    with center.store.lock:
        center.check_role(OP, actor, action_vi="xem tổng hợp nhãn vận hành")
        entries, run = _collect(center, actor)
    groups: dict[tuple[str, str, str, str], list[OverrideLabel]] = {}
    for lb in run.labels:
        groups.setdefault((lb.kind, lb.field or "", lb.rules_version, lb.source or ""), []).append(lb)
    return {
        **_header(entries, run),
        "by_kind": dict(Counter(lb.kind for lb in run.labels)),
        "by_source": dict(Counter(lb.source for lb in run.labels)),
        "groups": [_group(rows) for _, rows in sorted(groups.items())],
        "back_to_system": {
            "count": len(run.back_to_system),
            "ledger_seqs": run.back_to_system,
            "text_vi": "Lần người đưa giá trị về đúng như hệ thống đã đề xuất; lần sửa trước đó không còn đứng.",
        },
    }


def _group(rows: list[OverrideLabel]) -> dict[str, Any]:
    first = rows[0]
    changes = (
        Counter((lb.system_value, lb.human_value) for lb in rows) if first.kind in _COUNT_CHANGES else {}
    )
    return {
        "kind": first.kind,
        "kind_vi": KIND_VI[first.kind],
        "field": first.field,
        "rules_version": first.rules_version,
        "source": first.source,
        "count": len(rows),
        "changes": [{"system": a, "human": b, "n": n} for (a, b), n in sorted(changes.items())],
        "ledger_seqs": [lb.ledger_seq for lb in rows],
        "review_vi": _REVIEW_VI[first.kind],
    }
