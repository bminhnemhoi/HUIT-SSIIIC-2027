"""F33 (bản rút gọn, chỉ đọc): mỗi xã một hàng số đếm, khớp báo cáo nhanh, không có dữ liệu của từng sự vụ.

Mọi tin và số liên lạc là tổng hợp.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import Channel, Priority
from cuunan.province.models import ProvinceOverview
from tests.test_api import CHI_HUY, client  # noqa: F401
from tests.test_auth_login import login
from tests.test_auth_scope import (  # noqa: F401
    HOA_THINH,
    MSG_HOA_THINH,
    MSG_NO_PLACE,
    MSG_SON_THANH,
    SON_THANH,
    scoped,
)
from tests.test_center_flow import RESHARE
from tests.test_human_review import NOT_P1, PHU_HIEP

URL = "/api/province/overview"
FORBIDDEN = Path(__file__).resolve().parents[2] / "data" / "reference" / "national_forbidden_fields.txt"
MSG_HOA_MY = "Cứu với, nước ngập tới mái, hai ông bà 80 tuổi kẹt trên gác ở xã Hòa Mỹ Tây, huyện Tây Hòa"


def _busy_desk(c) -> list[str]:
    """Sự vụ ở vài xã, chưa rõ xã, đang chờ duyệt, đã leo thang, đã bác bỏ và đã gộp."""
    center = c.app.state.center
    texts = (MSG_HOA_THINH, PHU_HIEP, MSG_SON_THANH, MSG_HOA_MY, MSG_NO_PLACE, NOT_P1, RESHARE)
    ids = [center.ingest(t, Channel.ZALO, phone=f"090000073{k}").incident_id for k, t in enumerate(texts)]
    assert len(set(ids)) >= 5
    r = c.post(f"/api/incidents/{ids[2]}/escalate", json={"reason": "xã hết ca nô"}, headers=CHI_HUY)
    assert r.status_code == 200, r.text
    body = {"absorb_incident_id": ids[1], "reason": "cùng một nhà"}
    r = c.post(f"/api/incidents/{ids[0]}/merge", json=body, headers=CHI_HUY)
    assert r.status_code == 200, r.text
    return ids


def _rows(body: dict[str, Any]) -> list[dict[str, Any]]:
    return [*body["communes"], body["unknown"]]


def _walk(node: Any) -> Iterator[tuple[str, Any]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield key, value
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def test_rows_add_up_to_the_sitrep_of_the_same_moment(client):  # noqa: F811
    _busy_desk(client)
    body = client.get(URL).json()
    numbers = client.get("/api/reports/sitrep").json()["numbers"]
    rows = _rows(body)
    for source in (rows, [body["totals"]]):
        assert sum(r["open"] for r in source) == numbers["incidents_open"] >= 5
        assert sum(r["p1_unassigned"] for r in source) == numbers["p1_unassigned"] >= 3
        assert sum(r["p1_escalated"] for r in source) == numbers["p1_escalated"] == 1
        for level in Priority:
            assert sum(r["by_priority"][level] for r in source) == numbers["by_priority"].get(level, 0)
    per_commune = {r["commune_name"]: r["open"] for r in body["communes"] if r["open"]}
    assert per_commune | {"Chưa rõ vị trí": body["unknown"]["open"]} == numbers["by_commune"]
    for r in rows:  # mọi ca đang mở đều nằm ở đúng một cột
        assert r["open"] == sum(r["by_priority"].values()) + r["not_rated"] + r["level_hidden"]


def test_every_commune_has_a_row_and_the_unknown_ones_have_their_own(client):  # noqa: F811
    center = client.app.state.center
    empty = client.get(URL).json()
    assert len(empty["communes"]) == len(client.get("/api/reference/communes").json()) == 102
    assert empty["totals"]["open"] == empty["unknown"]["open"] == 0  # chưa có ca nào thì ghi 0, không bỏ hàng
    center.ingest(MSG_NO_PLACE, Channel.ZALO)
    body = client.get(URL).json()
    assert (body["unknown"]["commune_name"], body["unknown"]["commune_code"]) == ("Chưa rõ xã", None)
    assert body["unknown"]["open"] == body["totals"]["open"] == 1
    assert body["unknown"]["overload"] is None  # không phải một xã nên không có dấu quá tải
    assert not any(r["open"] for r in body["communes"])


def test_the_data_says_it_is_one_simulated_desk(client):  # noqa: F811
    body = client.get(URL).json()
    assert "một bàn trực" in body["source_vi"]
    assert "chưa có đồng bộ giữa các xã" in body["source_vi"]
    assert body["simulated"] is True
    assert "không phải sự vụ thật" in body["simulated_vi"]
    assert "[Mục tiêu]" in body["overload_rule"]["text_vi"]
    client.app.state.center.settings.data_synthetic = False
    body = client.get(URL).json()
    assert (body["simulated"], body["simulated_vi"]) == (False, None)


def test_overview_has_no_id_ticket_coordinate_or_text(client):  # noqa: F811
    ids = _busy_desk(client)
    r = client.get(URL)
    listed = [x.strip() for x in FORBIDDEN.read_text(encoding="utf-8").splitlines()]
    forbidden = {x for x in listed if x and not x.startswith("#")}
    keys = {k for k, _ in _walk(r.json())}
    assert not keys & forbidden
    # danh sách cấm thật sự bắt được dữ liệu của một sự vụ: thử trên chi tiết của chính sự vụ đó
    detail = {k for k, _ in _walk(client.get(f"/api/incidents/{ids[0]}").json())}
    assert {"incident_id", "ticket_code", "lat", "lon", "location", "text", "actor_id"} <= detail & forbidden
    assert {"phone", "full_name", "address"} <= forbidden
    center = client.app.state.center
    for inc in center.store.incidents.values():
        assert inc.incident_id not in r.text
        assert inc.ticket_code is None or inc.ticket_code not in r.text
        assert inc.location.lat is None or str(inc.location.lat) not in r.text
        assert not any(report in r.text for report in inc.report_ids)
    assert "Mỹ Xuân" not in r.text
    assert "0900000" not in r.text


def test_a_two_commune_account_sees_only_its_two(scoped):  # noqa: F811
    c, _ = scoped
    c.app.state.center.ingest(MSG_HOA_MY, Channel.ZALO, phone="0900000741")  # xã thứ ba
    assert login(c, "chi-huy-hai-xa").status_code == 200
    body = c.get(URL).json()
    assert {r["commune_code"] for r in body["communes"]} == {HOA_THINH, SON_THANH}
    assert body["totals"]["open"] == 3  # hai xã và một ca chưa rõ xã
    c.cookies.clear()
    assert login(c, "chi-huy-hoa-thinh").status_code == 200
    r = c.get(URL)
    body = r.json()
    assert [x["commune_code"] for x in body["communes"]] == [HOA_THINH]
    assert (body["totals"]["open"], body["unknown"]["open"]) == (2, 1)
    # không số hay tên nào cho biết xã khác đang có ca
    assert "Sơn Thành" not in r.text
    assert "Xã Hòa Thịnh" in body["area_vi"]
    assert not {"teams_total", "teams_busy"} & {k for k, _ in _walk(body)}


def test_a_doubtful_place_does_not_name_another_commune(scoped):  # noqa: F811
    """Tin có vị trí mâu thuẫn hiện cho mọi xã (F26 R7). Tài khoản của xã khác thấy ca đó ở hàng chưa rõ xã."""
    c, ids = scoped
    center = c.app.state.center
    inc = center.incident(ids["son_thanh"])
    inc.location = inc.location.model_copy(update={"doubt_vi": "tin nêu một xã mà tọa độ ở xã khác"})
    login(c, "chi-huy-hoa-thinh")
    r = c.get(URL)
    assert [x["commune_code"] for x in r.json()["communes"]] == [HOA_THINH]
    assert r.json()["unknown"]["open"] == 2
    assert SON_THANH not in r.text


def test_reading_needs_a_role_and_changes_nothing(scoped):  # noqa: F811
    c, _ = scoped
    center = c.app.state.center
    assert c.get(URL).status_code == 401
    login(c, "truc-hoa-thinh")
    before = [i.model_dump_json() for i in center.store.incidents.values()], len(center.ledger)
    assert c.get(URL).status_code == 200
    assert ([i.model_dump_json() for i in center.store.incidents.values()], len(center.ledger)) == before


def test_a_case_you_have_not_assessed_shows_no_level(client):  # noqa: F811
    """Đánh giá độc lập (F13): số theo mức của một xã có một ca sẽ lộ mức máy xếp, nên ca đó chỉ đếm ở ``open``."""
    r = client.post("/api/blind-assessment/mode", json={"on": True, "reason": "tập huấn"}, headers=CHI_HUY)
    assert r.status_code == 200
    client.app.state.center.ingest(MSG_HOA_THINH, Channel.ZALO)
    body = client.get(URL, headers=CHI_HUY).json()
    row = next(x for x in body["communes"] if x["commune_code"] == HOA_THINH)
    assert (row["open"], row["level_hidden"], row["p1_unassigned"]) == (1, 1, 0)
    assert not any(row["by_priority"].values())


def test_wrong_totals_and_extra_fields_are_refused(client):  # noqa: F811
    body = client.get(URL).json()
    assert ProvinceOverview.model_validate(body)
    wrong = json.loads(json.dumps(body))
    wrong["totals"]["open"] += 1
    with pytest.raises(ValidationError, match="tổng các hàng"):
        ProvinceOverview.model_validate(wrong)
    extra = json.loads(json.dumps(body))
    extra["communes"][0]["incident_ids"] = ["inc-1"]
    with pytest.raises(ValidationError):
        ProvinceOverview.model_validate(extra)
