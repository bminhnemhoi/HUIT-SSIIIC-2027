"""Tệp mô tả mẫu báo cáo nhanh (F17 T024, research R6).

Mẫu là một tệp JSON: tiêu đề, các mục theo thứ tự với câu chữ cố định, và chân trang. Mỗi mục điền số bằng chỗ điền:

- ``{khoa}``: một số của bảng số (``sitrep_numbers``), ví dụ ``{p1_unassigned}``;
- ``{bang.KHOA}``: một ô của bảng đếm (``by_priority``, ``by_state``, ``by_commune``, ``vulnerable``), thiếu thì 0;
- ``{list:bang}``: cả bảng đếm thành danh sách "tên số"; bảng rỗng thì ghi "chưa có" (AC-F17-04). Danh sách xã viết
  "tên: số", vì tên xã có thể tận cùng bằng số ("Xã Phú Hòa 1: 5", không phải "Xã Phú Hòa 1 5").

Tiêu đề chỉ có ``{area}``. Chỗ điền trỏ tới khóa không có bị từ chối ngay lúc nạp (``TemplateError``), không bao giờ in ra
một câu sai hay một chỗ trống. Văn chỉ lấy số từ bảng số, nên bộ kiểm số R7 luôn qua với văn mẫu.

Mẫu của đội nằm trong gói (``templates/mau-doi-8-muc.json``). Cấu hình ``sitrep_template`` trỏ tới tệp khác khi có mẫu
thật (T023); mã mẫu đi vào ``SitRep.template_id`` và vào dấu vết nội dung.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, ValidationError, field_validator, model_validator

from cuunan.domain.enums import Vulnerable
from cuunan.domain.models import SitRepNumbers, Strict

DEFAULT_TEMPLATE_PATH = Path(__file__).parent / "templates" / "mau-doi-8-muc.json"
NONE_VI = "chưa có"

_PLACEHOLDER = re.compile(r"\{([^{}]*)\}")
_TABLES = {"by_priority", "by_state", "by_commune", "vulnerable"}
_SCALARS = {
    name
    for name, field in SitRepNumbers.model_fields.items()
    if name not in _TABLES and name != "at" and field.annotation is int
}
VULNERABLE_VI = {
    Vulnerable.TRE_SO_SINH.value: "trẻ sơ sinh",
    Vulnerable.TRE_EM.value: "trẻ em",
    Vulnerable.NGUOI_GIA.value: "người già",
    Vulnerable.THAI_PHU.value: "thai phụ",
    Vulnerable.KHUYET_TAT.value: "người khuyết tật",
    Vulnerable.BENH_NEN.value: "người có bệnh nền",
    Vulnerable.NAM_LIET.value: "người nằm liệt",
}
# Cách viết từng bảng thành danh sách: nhãn tiếng Việt, xếp giảm theo số hay giữ thứ tự, dấu ngăn, số mục tối đa.
_LISTS: dict[str, tuple[dict[str, str], bool, str, int | None]] = {
    "vulnerable": (VULNERABLE_VI, True, ", ", None),
    "by_commune": ({}, False, "; ", 10),  # sitrep_numbers đã xếp xã nhiều sự vụ trước
    "by_priority": ({}, False, ", ", None),
    "by_state": ({}, False, ", ", None),
}


class TemplateError(ValueError):
    """Tệp mẫu không đọc được hoặc trỏ tới khóa không có trong bảng số."""


def _check_placeholder(token: str) -> None:
    if token.startswith("list:"):
        table = token[len("list:") :]
        if table not in _LISTS:
            raise ValueError(f"'{{{token}}}': chỉ liệt kê được bảng đếm {sorted(_LISTS)}")
        return
    head, _, cell = token.partition(".")
    if cell:
        if head not in _TABLES or not re.fullmatch(r"[A-Za-z0-9_]+", cell):
            raise ValueError(f"'{{{token}}}': '{head}' không phải bảng đếm {sorted(_TABLES)}")
        return
    if token not in _SCALARS:
        raise ValueError(f"'{{{token}}}': không có số '{token}' trong bảng số")


class Section(Strict):
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    text: str = Field(min_length=1)

    @field_validator("text")
    @classmethod
    def _placeholders(cls, v: str) -> str:
        for token in _PLACEHOLDER.findall(v):
            _check_placeholder(token)
        if v.count("{") != v.count("}"):
            raise ValueError("dấu ngoặc nhọn không cân")
        return v


class SitrepTemplate(Strict):
    template_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    version: str | None = None
    source: str | None = None
    title: str = Field(min_length=1)
    sections: list[Section] = Field(min_length=1)
    footer: str = Field(min_length=1)

    @field_validator("title")
    @classmethod
    def _title(cls, v: str) -> str:
        if set(_PLACEHOLDER.findall(v)) - {"area"}:
            raise ValueError("tiêu đề chỉ có chỗ điền {area}")
        return v

    @field_validator("footer")
    @classmethod
    def _footer(cls, v: str) -> str:
        if _PLACEHOLDER.search(v):
            raise ValueError("chân trang là câu cố định, không có chỗ điền")
        return v

    @model_validator(mode="after")
    def _unique_ids(self) -> SitrepTemplate:
        ids = [s.id for s in self.sections]
        if len(ids) != len(set(ids)):
            raise ValueError("mã mục bị trùng")
        return self

    def render_title(self, area: str) -> str:
        return self.title.replace("{area}", area)

    def render_body(self, numbers: dict[str, Any]) -> str:
        return "\n".join(self.render_sections(numbers))

    def render_sections(self, numbers: dict[str, Any]) -> list[str]:
        """Các dòng mục đã điền số, đánh số 1, 2, 3… theo thứ tự trong tệp."""
        return [f"{k}. {_fill(s.text, numbers)}" for k, s in enumerate(self.sections, start=1)]


def _render_list(table: str, values: dict[str, int]) -> str:
    labels, by_count, sep, limit = _LISTS[table]
    items = sorted(values.items(), key=lambda kv: -kv[1]) if by_count else list(values.items())
    if limit is not None:
        items = items[:limit]
    join = ": " if table == "by_commune" else " "
    return sep.join(f"{labels.get(k, k)}{join}{v}" for k, v in items) or NONE_VI


def _fill(text: str, numbers: dict[str, Any]) -> str:
    def one(match: re.Match[str]) -> str:
        token = match.group(1)
        if token.startswith("list:"):
            table = token[len("list:") :]
            return _render_list(table, numbers.get(table) or {})
        head, _, cell = token.partition(".")
        if cell:
            return str((numbers.get(head) or {}).get(cell, 0))
        return str(numbers.get(token, 0))

    return _PLACEHOLDER.sub(one, text)


def load_template(path: Path) -> SitrepTemplate:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return SitrepTemplate.model_validate(raw)
    except (OSError, json.JSONDecodeError, ValidationError) as exc:
        raise TemplateError(f"mẫu báo cáo nhanh {Path(path).name} không dùng được: {exc}") from exc


@lru_cache(maxsize=1)
def default_template() -> SitrepTemplate:
    """Mẫu tám mục của đội, đi kèm gói."""
    return load_template(DEFAULT_TEMPLATE_PATH)
