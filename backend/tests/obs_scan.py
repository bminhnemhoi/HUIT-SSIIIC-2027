"""F25 T004: quét mọi thuộc tính của mọi đoạn vết tìm dãy dáng dữ liệu cá nhân (data-model.md mục 4).

Dùng chung cho kiểm thử (đồ gá ``span_sink`` trong conftest.py) và cho lượt đo T016 trên vết S1.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_SEP = r"[ .-]?"
PRIVATE_PATTERNS = {
    "di_dong": re.compile(rf"(?<!\d)(?:0|\+?84){_SEP}[35789](?:{_SEP}\d){{8}}(?!\d)"),
    "may_ban": re.compile(rf"(?<!\d)(?:0|\+?84){_SEP}2(?:{_SEP}\d){{9}}(?!\d)"),
    "day_so": re.compile(r"\d{9,}"),
    "email": re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.IGNORECASE),
    "khoa_lien_he": re.compile(r"pii://\S+"),
}
# Mã nội bộ do hệ thống sinh, không phải dữ liệu cá nhân (tracing.py giữ nguyên các mã này).
_GENERATED = re.compile(r"(?:msg|inc|plan)-[0-9a-f]{10}")


def find_private(value: str) -> list[str]:
    """Tên các mẫu khớp trong một chuỗi; rỗng là sạch."""
    text = _GENERATED.sub("", value)
    return [name for name, pattern in PRIVATE_PATTERNS.items() if pattern.search(text)]


def scan_spans(spans: Iterable[Any]) -> list[tuple[str, str, str, list[str]]]:
    """Trả (tên đoạn, khóa, giá trị, mẫu) cho mọi thuộc tính chuỗi khớp mẫu, kể cả tên đoạn và thuộc tính sự kiện."""
    hits: list[tuple[str, str, str, list[str]]] = []

    def check(span_name: str, key: str, value: Any) -> None:
        values = value if isinstance(value, (list, tuple)) else [value]
        for item in values:
            if isinstance(item, str):
                found = find_private(item)
                if found:
                    hits.append((span_name, key, item, found))

    for span in spans:
        check(span.name, "<tên đoạn>", span.name)
        for key, value in (span.attributes or {}).items():
            check(span.name, key, value)
        for event in getattr(span, "events", ()) or ():
            for key, value in (event.attributes or {}).items():
                check(span.name, f"{event.name}.{key}", value)
        resource = getattr(span, "resource", None)
        for key, value in (getattr(resource, "attributes", None) or {}).items():
            check(span.name, f"resource.{key}", value)
    return hits
