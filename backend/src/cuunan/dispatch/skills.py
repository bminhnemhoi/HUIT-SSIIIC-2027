"""Kỹ năng và phương tiện cần cho từng sự vụ (F14 GĐ1, AC-F14-14, FR-014).

Bảng ánh xạ ở ``data/reference/dispatch_skills.json``, do Vai A duyệt. Chưa có bảng, bảng chưa duyệt hay bảng hỏng thì
bộ giải chạy như GĐ0 (research.md của F14, câu hỏi 4): tắt một tính năng an toàn hơn là đoán kỹ năng.

Mỗi quy tắc khớp theo tổ hợp, không theo từng loại nguy hiểm riêng lẻ. Lý do: tin sạt lở có người kẹt được trích ra
``mac_ket`` cùng ``sat_lo``, nên "mắc kẹt" một mình không được đòi ca nô; chỉ "nước dâng" đi cùng "mắc kẹt" (nước tới
ngực, tới mái) mới đòi đội đường thủy.

- ``require_any``: đội phải có ít nhất một kỹ năng trong danh sách. Mọi quy tắc khớp đều phải thỏa (và).
- ``prefer_any``: ưu tiên đội có một kỹ năng trong danh sách, nếu có đội như vậy rảnh và trong tầm với. Ưu tiên không
  bao giờ làm sự vụ mất đội: bộ giải nới ưu tiên cho sự vụ nào vì nó mà không có đội (``solver.plan_dispatch``).
"""

from __future__ import annotations

import json
import logging
from datetime import date
from pathlib import Path

from pydantic import Field, ValidationError, model_validator

from cuunan.domain.enums import Hazard, Vulnerable
from cuunan.domain.models import Incident, Strict, Team

log = logging.getLogger(__name__)


class SkillRule(Strict):
    when_hazards: list[Hazard] = Field(default_factory=list)  # khớp khi sự vụ có MỌI loại nguy hiểm này
    when_vulnerable: list[Vulnerable] = Field(
        default_factory=list
    )  # và (nếu có) ít nhất một nhóm dễ tổn thương này
    require_any: list[str] = Field(default_factory=list)
    prefer_any: list[str] = Field(default_factory=list)
    note_vi: str = ""

    @model_validator(mode="after")
    def _has_condition(self) -> SkillRule:
        if not self.when_hazards and not self.when_vulnerable:
            raise ValueError("quy tắc kỹ năng phải nêu loại nguy hiểm hoặc nhóm dễ tổn thương")
        return self

    def matches(self, inc: Incident) -> bool:
        if not set(self.when_hazards) <= set(inc.hazards):
            return False
        return not self.when_vulnerable or bool(set(self.when_vulnerable) & set(inc.vulnerable))


class SkillTable(Strict):
    version: str = Field(min_length=1)
    source: str = ""
    approved_by: str | None = None
    approved_on: date | None = None
    rules: list[SkillRule] = Field(min_length=1)

    @model_validator(mode="after")
    def _every_hazard(self) -> SkillTable:
        covered = {h for r in self.rules for h in r.when_hazards}
        missing = [h.value for h in Hazard if h not in covered]
        if missing:
            raise ValueError(f"bảng kỹ năng thiếu dòng cho loại nguy hiểm: {', '.join(missing)}")
        return self

    @property
    def approved(self) -> bool:
        return bool(self.approved_by) and self.approved_on is not None

    def required(self, inc: Incident) -> list[set[str]]:
        """Các nhóm "ít nhất một trong": đội đủ kỹ năng khi thỏa mọi nhóm."""
        return [set(r.require_any) for r in self.rules if r.require_any and r.matches(inc)]

    def preferred(self, inc: Incident) -> list[set[str]]:
        return [set(r.prefer_any) for r in self.rules if r.prefer_any and r.matches(inc)]

    def qualified(self, team: Team, inc: Incident) -> bool:
        have = set(team.skills)
        return all(have & group for group in self.required(inc))

    def favoured(self, team: Team, inc: Incident) -> bool:
        """Đội có mọi kỹ năng ưu tiên của sự vụ; sự vụ không có ưu tiên nào thì không đội nào được ưu ái."""
        groups = self.preferred(inc)
        have = set(team.skills)
        return bool(groups) and all(have & group for group in groups)


def load_skill_table(path: Path) -> SkillTable | None:
    """Bảng đã duyệt, hoặc ``None`` (tắt) khi chưa có, chưa duyệt hay hỏng; trường hợp hỏng có ghi log."""
    if not path.is_file():
        return None
    try:
        table = SkillTable.model_validate(json.loads(path.read_text(encoding="utf-8")))
    except (ValueError, ValidationError):
        log.exception("bảng kỹ năng điều động hỏng, bộ giải chạy không xét kỹ năng: %s", path)
        return None
    return table if table.approved else None


__all__ = ["SkillRule", "SkillTable", "load_skill_table"]
