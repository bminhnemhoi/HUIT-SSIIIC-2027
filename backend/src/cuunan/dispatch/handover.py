"""Thẻ chuyển giao cho đúng nơi tiếp nhận (F14 GĐ1, AC-F14-20, FR-018; issue #13 mục 6.5).

Hệ thống chỉ GỢI Ý nơi nhận (115, 114, 113, UBND xã) theo bảng chuyển đúng nơi đã được Vai A duyệt và lập sẵn thẻ để
cán bộ đọc qua điện thoại. Hệ thống không tự gọi và không tự gửi cho nơi nhận; liên thông trực tiếp là GĐ2+ (F36).

Bảng ở ``data/reference/handover_targets.json``. Chưa có người duyệt (``approved_by``, ``approved_on``) thì không dùng
(research.md của F14, câu hỏi 4). Gợi ý chỉ dựa trên loại nguy hiểm đã trích được (``Hazard``): cháy, sập nhà, an ninh
chưa có trong lược đồ trích xuất, nên với chúng hệ thống không đoán mà để người chọn nơi nhận trong bảng.

Tóm tắt trên thẻ chỉ dựng từ trường có cấu trúc của sự vụ (tên xã, tọa độ, Plus Code, số người, mức, loại nguy hiểm,
mã bằng chứng, độ tin cậy), không chép văn bản người dân, nên không mang số điện thoại hay tên người báo.
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, model_validator

from cuunan.domain.enums import Hazard, Vulnerable
from cuunan.domain.models import Incident, Strict
from cuunan.geo.place_note import place_note_vi

TargetCode = Literal["115", "114", "113", "UBND_XA"]

HAZARD_VI: dict[Hazard, str] = {
    Hazard.NUOC_DANG: "nước dâng",
    Hazard.MAC_KET: "mắc kẹt",
    Hazard.SAT_LO: "sạt lở",
    Hazard.CAP_CUU_Y_TE: "cấp cứu y tế",
    Hazard.THIEU_NHU_YEU_PHAM: "thiếu nhu yếu phẩm",
    Hazard.KHAC: "khác",
}
VULNERABLE_VI: dict[Vulnerable, str] = {
    Vulnerable.TRE_SO_SINH: "trẻ sơ sinh",
    Vulnerable.TRE_EM: "trẻ em",
    Vulnerable.NGUOI_GIA: "người già",
    Vulnerable.THAI_PHU: "thai phụ",
    Vulnerable.KHUYET_TAT: "người khuyết tật",
    Vulnerable.BENH_NEN: "người có bệnh nền",
    Vulnerable.NAM_LIET: "người nằm liệt",
}


class HandoverTarget(Strict):
    target: TargetCode
    name_vi: str = Field(min_length=1)
    call: str = Field(pattern=r"^\d{3,11}$")  # 115, 114, 113 hoặc số của UBND xã (dữ liệu demo: 0900000xxx)
    hazards: list[Hazard] = Field(
        default_factory=list
    )  # loại nguy hiểm được gợi ý nơi này; rỗng: chỉ người chọn
    note_vi: str = ""


class HandoverTable(Strict):
    version: str = Field(min_length=1)
    source: str = ""
    approved_by: str | None = None
    approved_on: date | None = None
    targets: list[HandoverTarget] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> HandoverTable:
        codes = [t.target for t in self.targets]
        if len(codes) != len(set(codes)):
            raise ValueError("bảng chuyển đúng nơi có nơi nhận lặp lại")
        return self

    @property
    def approved(self) -> bool:
        return bool(self.approved_by) and self.approved_on is not None

    def get(self, code: str) -> HandoverTarget:
        for t in self.targets:
            if t.target == code:
                return t
        raise ValueError(f"nơi nhận {code} không có trong bảng chuyển đúng nơi ({self.version})")

    def suggest(self, hazards: list[Hazard]) -> HandoverTarget | None:
        """Nơi đầu tiên theo thứ tự trong bảng có loại nguy hiểm khớp; thứ tự bảng là thứ tự ưu tiên đã duyệt."""
        for t in self.targets:
            if set(t.hazards) & set(hazards):
                return t
        return None


class HandoverRecord(Strict):
    """Một lần cán bộ đã gọi nơi nhận và bấm "Đã chuyển"; đọc lại từ nhật ký, không lưu riêng."""

    target: str  # mã trong bảng lúc ghi; bảng sau này có thể đã bỏ nơi đó
    target_name_vi: str
    handed_over_by: str
    at: datetime


class HandoverCard(Strict):
    """``data-model.md`` của F14, mục HandoverCard. ``target`` là ``None`` khi bảng không có nơi khớp nhu cầu."""

    incident_id: str
    target: TargetCode | None
    target_name_vi: str | None
    call: str | None
    summary_vi: str
    targets: list[HandoverTarget]  # mọi nơi nhận đã duyệt, để người chọn nơi khác gợi ý
    table_version: str
    handed_over_by: str | None = None
    at: datetime | None = None
    # Mọi lần đã chuyển, cũ trước mới sau: người trực khác mở thẻ phải thấy 115 đã được gọi, để không gọi lại
    handed_over: list[HandoverRecord] = Field(default_factory=list)


def load_table(path: Path) -> HandoverTable:
    """Đọc và kiểm bảng; thiếu tệp, tệp hỏng hay chưa duyệt thì ``ValueError`` với lời tiếng Việt (API: 409)."""
    if not path.is_file():
        raise ValueError(
            "chưa có bảng chuyển đúng nơi (data/reference/handover_targets.json): chuyển giao bằng tay"
        )
    try:
        table = HandoverTable.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, ValidationError) as exc:
        raise ValueError(f"bảng chuyển đúng nơi không hợp lệ: {exc}") from None
    if not table.approved:
        raise ValueError(
            f"bảng chuyển đúng nơi {table.version} chưa được duyệt (cần người duyệt và ngày duyệt): chưa dùng"
        )
    return table


def summary_vi(inc: Incident, *, hide_proposal: bool = False) -> str:
    """Vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy; chỉ từ trường có cấu trúc.

    ``hide_proposal``: bỏ mức và độ tin cậy của máy với người chưa đánh giá độc lập (F13 AC-F13-18)."""
    loc = inc.location
    place = ", ".join(p for p in (loc.commune_name, loc.province_name) if p) or "chưa rõ xã"
    if loc.old_admin_text:
        place += f" (tên cũ: {loc.old_admin_text})"
    if loc.lat is not None and loc.lon is not None:
        place += f"; tọa độ {loc.lat:.5f}, {loc.lon:.5f}"
    if loc.plus_code:
        place += f"; Plus Code {loc.plus_code}"
    # F08 T050: tổng đài nghe tọa độ sẽ cho người tới đúng chỗ đó, nên phải nói khi điểm mới là tâm xã
    if note := place_note_vi(loc):
        place += f". LƯU Ý: {note.rstrip('.')}"
    people = f"{inc.people_count} người" if inc.people_count else "chưa rõ số người"
    if inc.vulnerable:
        people += " (có " + ", ".join(VULNERABLE_VI[v] for v in inc.vulnerable) + ")"
    level = inc.triage.category.value if inc.triage else "chưa xếp mức"
    sure = f"{inc.credibility:.2f}".replace(".", ",")
    hazards = ", ".join(HAZARD_VI[h] for h in inc.hazards) or "chưa rõ loại nguy hiểm"
    evidence = ", ".join(f"{e.type.value} {e.evidence_id}" for e in inc.evidence) or "chưa có"
    if hide_proposal:
        return f"Vị trí: {place}. Số người: {people}. Nguy hiểm: {hazards}. Bằng chứng: {evidence}."
    return (
        f"Vị trí: {place}. Số người: {people}. Mức: {level}; nguy hiểm: {hazards}. "
        f"Bằng chứng: {evidence}. Độ tin cậy: {sure}."
    )


def build_card(inc: Incident, table: HandoverTable, *, hide_proposal: bool = False) -> HandoverCard:
    target = table.suggest(inc.hazards)
    return HandoverCard(
        incident_id=inc.incident_id,
        target=target.target if target else None,
        target_name_vi=target.name_vi if target else None,
        call=target.call if target else None,
        summary_vi=summary_vi(inc, hide_proposal=hide_proposal),
        targets=table.targets,
        table_version=table.version,
    )


__all__ = [
    "HandoverCard",
    "HandoverRecord",
    "HandoverTable",
    "HandoverTarget",
    "build_card",
    "load_table",
    "summary_vi",
]
