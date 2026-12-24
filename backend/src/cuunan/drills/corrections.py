"""Lần người sửa việc của máy, đọc từ nhật ký. Dùng chung cho nhãn vận hành (F13 ``replay/labels.py``) và báo cáo sau
diễn tập (F35), nên hai nơi đếm như nhau. Chỉ dùng thư viện chuẩn, chỉ đọc đầu vào."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Iterator, Mapping
from typing import Any, Literal, NamedTuple, Protocol

log = logging.getLogger(__name__)

CorrectionKind = Literal["DOI_MUC", "BAC_BO", "SUA_TRUONG", "TACH", "GOP"]


class Entry(Protocol):
    """Phần chung của ``DecisionLogEntry`` và ``ownership.Row``."""

    @property
    def seq(self) -> int: ...
    @property
    def actor_kind(self) -> str: ...
    @property
    def action(self) -> str: ...
    @property
    def incident_id(self) -> str | None: ...
    @property
    def payload(self) -> Mapping[str, Any]: ...


class Correction(NamedTuple):
    kind: CorrectionKind
    field: str | None  # chỉ ``SUA_TRUONG``
    system: Any
    human: Any


def _correction(e: Entry) -> Correction | None:
    """Lần sửa trong một bản ghi; ``None`` nếu không phải lần sửa hay thiếu trường."""
    p = e.payload
    try:
        if e.action == "PRIORITY_OVERRIDE":
            if p["from"] == p["to"]:  # duyệt mà giữ nguyên mức: người nhận quyết định, không phải lần sửa
                return None
            return Correction("DOI_MUC", None, p["from"], p["to"])
        if e.action == "STATE:REVIEW->REJECTED":
            return Correction("BAC_BO", None, "REVIEW", "REJECTED")
        if e.action == "EDIT_FIELDS":
            if p.get("confirmed"):  # F20: người trực đọc lại và thấy đúng, không phải lần sửa
                return None
            return Correction("SUA_TRUONG", str(p["field"]), p["from"], p["to"])
        if e.action == "SET_LOCATION":
            # Nhật ký không giữ tọa độ, nên chỉ biết người đã sửa khi xã đổi; ghim lại trong cùng xã không đếm.
            if p["commune_from"] == p["commune_code"]:
                return None
            return Correction("SUA_TRUONG", "commune_code", p["commune_from"], p["commune_code"])
        if e.action == "SPLIT":
            return Correction("TACH", None, e.incident_id, p["report_id"])
        if e.action == "MANUAL_MERGE":
            return Correction("GOP", None, p["absorbed_incident_id"], e.incident_id)
    except KeyError:
        log.warning("bản ghi %s (seq %d) thiếu trường, bỏ qua khi đếm lần sửa", e.action, e.seq)
    return None


def human_corrections[E: Entry](entries: Iterable[E]) -> Iterator[tuple[E, Correction]]:
    """Mỗi lần người sửa một phần tử, theo thứ tự nhật ký. Bước đóng sự vụ bị gộp tay là một phần của lệnh gộp."""
    rows = list(entries)
    absorbed = {e.payload.get("absorbed_incident_id") for e in rows if e.action == "MANUAL_MERGE"}
    for e in rows:
        if e.actor_kind != "human" or (c := _correction(e)) is None:
            continue
        if c.kind == "BAC_BO" and e.incident_id in absorbed:
            continue
        yield e, c
