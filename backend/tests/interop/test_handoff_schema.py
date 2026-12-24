"""F36 T082 (AC-F36-04, 21): lược đồ công bố của thẻ khớp mã, cấm khóa lạ ở mọi tầng, và thẻ thật của hệ thống hợp lệ.

Môi trường không có thư viện kiểm lược đồ JSON, nên ``_problems`` kiểm đúng các từ khóa mà lược đồ này dùng; gặp từ khóa khác
thì báo lỗi thay vì bỏ qua.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import pytest

from cuunan.config import REPO_ROOT
from cuunan.interop.handoff import build_body, published_schema
from cuunan.interop.models import HandoffBody, HandoffKind
from cuunan.interop.sim import canonical

PUBLISHED = REPO_ROOT / "docs" / "lien-thong" / "handoff-v1.schema.json"
TYPES: dict[str, tuple[type, ...]] = {
    "object": (dict,),
    "string": (str,),
    "integer": (int,),
    "number": (int, float),
    "null": (type(None),),
}
KNOWN = {
    "$schema",
    "title",
    "description",
    "type",
    "additionalProperties",
    "required",
    "properties",
    "anyOf",
    "enum",
    "pattern",
    "format",
    "minimum",
    "maximum",
    "maxLength",
}


def _problems(value: Any, schema: dict[str, Any], at: str = "$") -> list[str]:
    assert set(schema) <= KNOWN, sorted(set(schema) - KNOWN)
    if "anyOf" in schema:
        return (
            []
            if any(not _problems(value, s, at) for s in schema["anyOf"])
            else [f"{at}: không khớp nhánh nào"]
        )
    if isinstance(value, bool) or not isinstance(value, TYPES[schema["type"]]):
        return [f"{at}: sai kiểu"]
    out: list[str] = []
    if isinstance(value, dict):
        out += [f"{at}: thiếu {k}" for k in schema["required"] if k not in value]
        out += [f"{at}: khóa lạ {k}" for k in value if k not in schema["properties"]]
        for k, v in value.items():
            if k in schema["properties"]:
                out += _problems(v, schema["properties"][k], f"{at}.{k}")
    if "enum" in schema and value not in schema["enum"]:
        out.append(f"{at}: ngoài danh sách")
    if "pattern" in schema and not re.search(schema["pattern"], value):
        out.append(f"{at}: sai dạng")
    if "maxLength" in schema and len(value) > schema["maxLength"]:
        out.append(f"{at}: quá dài")
    if ("minimum" in schema and value < schema["minimum"]) or (
        "maximum" in schema and value > schema["maximum"]
    ):
        out.append(f"{at}: ngoài khoảng")
    if schema.get("format") == "date-time" and datetime.fromisoformat(value).tzinfo is None:
        out.append(f"{at}: thiếu múi giờ")
    return out


@pytest.fixture(scope="module")
def schema() -> dict[str, Any]:
    return json.loads(PUBLISHED.read_text(encoding="utf-8"))


def test_published_schema_is_the_contract_in_code(schema):
    assert schema == published_schema(), "chạy lại: uv run python -m cuunan.interop --schema"


def test_no_level_of_the_schema_accepts_an_unknown_key(schema):
    objects: list[dict[str, Any]] = []

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object":
                objects.append(node)
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(schema)
    assert len(objects) == 2
    for node in objects:
        assert node["additionalProperties"] is False
        assert set(node["required"]) == set(node["properties"])


def test_a_real_card_is_valid_and_a_padded_one_is_not(schema, center, incident_id):
    inc = center.incident(incident_id)
    card = json.loads(canonical(build_body(inc, HandoffKind.TROM_CUOP)))
    assert card["location"] is not None
    assert _problems(card, schema) == []
    blank = card | dict.fromkeys(("priority", "people_count", "location", "commune_name"))
    assert _problems(blank, schema) == []
    assert _problems(card | {"ticket_code": "ABC234"}, schema) == ["$: khóa lạ ticket_code"]
    assert _problems(card | {"security_kind": "sap_nha"}, schema) == ["$.security_kind: ngoài danh sách"]
    padded = card | {"location": card["location"] | {"raw_text": "cạnh cây khế"}}
    assert _problems(padded, schema) == ["$.location: không khớp nhánh nào"]
    for name in HandoffBody.model_fields:
        assert _problems({k: v for k, v in card.items() if k != name}, schema) == [f"$: thiếu {name}"]


def test_command_line_walk_through(capsys):
    """Bản diễn lại bằng dòng lệnh chạy hết không cần mạng, và nói đúng các mốc của câu chuyện."""
    from cuunan.interop.__main__ import main

    main([])
    out = capsys.readouterr().out
    for line in (
        "Bàn mô phỏng đang có 0 thẻ",
        "hãy gọi 114",
        "Chưa có kết nối thật tới 113",
        "Cần vai Người chỉ huy",
        "mã MP-113-000001",
        "113 thật chưa biết việc này",
        "theo 113 (mô phỏng)",
        "thử 8 lần: Chưa gửi được, hãy gọi 113",
    ):
        assert line in out
    assert "0900000" not in out
