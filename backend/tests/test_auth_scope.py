"""F26 T016 (AC-F26-02, FR-012, research R7): phạm vi xã khi chạy ở chế độ đăng nhập.

Người dùng chỉ mở được sự vụ thuộc xã của tài khoản mình; ngoài phạm vi thì 403 và một dòng ``AUTH:TU_CHOI`` lý do
``pham_vi_xa``. Sự vụ chưa có mã xã (đang ``NEED_INFO``) hiện cho mọi người của địa bàn, vì chưa biết thuộc xã nào và không
được để rơi khỏi hàng đợi. Ở chế độ demo không lọc (danh tính tự khai).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.routing import iter_route_contexts
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.scope import UserScope
from cuunan.config import Settings
from cuunan.domain.enums import Channel, LocationResolution, Role
from cuunan.domain.models import Incident, Location
from cuunan.service.images import ImageUpload
from tests.asgi_stream import read_stream
from tests.conftest import T0
from tests.intake_helpers import wait_for_images
from tests.test_auth_login import (
    PASSWORD,
    ledger_actions,
    login,
    login_settings,
    make_account,
    write_accounts,
)
from tests.test_image_intake import jpeg_b64

HOA_THINH = "22276"
SON_THANH = "22250"
MSG_HOA_THINH = (
    "Cứu với nước lên tới mái nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có 3 người kẹt trên mái"
)
MSG_SON_THANH = "Cứu với nước lên tới mái nhà ở xã Sơn Thành, huyện Tây Hòa, Phú Yên, có 3 người kẹt trên mái"
RESHARE_SON_THANH = "Mọi người xem video này, ông cụ ngồi trên nóc nhà kêu cứu ở xã Sơn Thành, huyện Tây Hòa, nước cuồn cuộn. Share mạnh!"
MSG_NO_PLACE = "cứu với nước lên nhanh lắm, cả nhà đang trên mái"
OUT_OF_SCOPE = "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách"


def _account(user_id: str, role: Role, *communes: str):
    account = make_account(user_id, role)
    return account.model_copy(update={"communes": list(communes)})


@pytest.fixture
def scoped(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[tuple[TestClient, dict[str, str]]]:
    write_accounts(
        tmp_path / "accounts.json",
        _account("chi-huy-hoa-thinh", Role.CHI_HUY, HOA_THINH),
        _account("truc-hoa-thinh", Role.TRUC_XA, HOA_THINH),
        _account("chi-huy-hai-xa", Role.CHI_HUY, HOA_THINH, SON_THANH),
    )
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        center = c.app.state.center  # pyright: ignore
        ids = {
            name: center.ingest(text, Channel.ZALO).incident_id
            for name, text in (
                ("hoa_thinh", MSG_HOA_THINH),
                ("son_thanh", MSG_SON_THANH),
                ("no_place", MSG_NO_PLACE),
            )
        }
        assert center.incident(ids["hoa_thinh"]).location.commune_code == HOA_THINH
        assert center.incident(ids["son_thanh"]).location.commune_code == SON_THANH
        assert center.incident(ids["no_place"]).location.commune_code is None
        yield c, ids


def test_commander_other_commune_denied(scoped):
    client, ids = scoped
    assert login(client, "chi-huy-hoa-thinh").status_code == 200
    assert client.get(f"/api/incidents/{ids['hoa_thinh']}").status_code == 200
    r = client.get(f"/api/incidents/{ids['son_thanh']}")
    assert r.status_code == 403
    assert r.json()["detail"] == OUT_OF_SCOPE
    [denial] = [e for e in ledger_actions(client) if e.action == "AUTH:TU_CHOI"]
    assert denial.actor_id == "chi-huy-hoa-thinh"
    assert denial.incident_id == ids["son_thanh"]
    assert denial.payload["reason"] == "pham_vi_xa"
    assert denial.payload["op"] == "incident.read"


def test_actions_on_another_commune_are_refused_before_anything_changes(scoped):
    client, ids = scoped
    login(client, "truc-hoa-thinh")
    before = client.app.state.center.incident(ids["son_thanh"]).model_dump()  # pyright: ignore
    r = client.post(
        f"/api/incidents/{ids['son_thanh']}/callback", json={"result": "xac_nhan", "note": "đã gọi"}
    )
    assert r.status_code == 403
    assert r.json()["detail"] == OUT_OF_SCOPE
    assert client.app.state.center.incident(ids["son_thanh"]).model_dump() == before  # pyright: ignore


def test_lists_show_own_communes_and_incidents_without_a_commune(scoped):
    client, ids = scoped
    login(client, "chi-huy-hoa-thinh")
    listed = {row["incident_id"] for row in client.get("/api/incidents").json()}
    assert ids["hoa_thinh"] in listed
    assert ids["no_place"] in listed  # chưa biết xã: không được rơi khỏi hàng đợi (R7, I6)
    assert ids["son_thanh"] not in listed
    center = client.app.state.center  # pyright: ignore
    waiting = center.ingest(RESHARE_SON_THANH, Channel.ZALO).incident_id
    assert waiting in center.pending_reviews()  # có thật trong hàng chờ duyệt, nên vế dưới không rỗng
    reviews = set(client.get("/api/reviews").json())
    assert waiting not in reviews


def test_incident_with_conflicting_clues_is_shown_to_every_commune():
    """Lời nhắn nêu một xã, tọa độ ở xã khác: chưa biết xã nào đúng nên không xã nào bị giấu tin (R7, I6)."""
    clear = Location(commune_code=SON_THANH, resolution=LocationResolution.XA, confidence=0.6)
    doubt = clear.model_copy(update={"doubt_vi": "Tin nêu Xã Hòa Thịnh nhưng tọa độ ở Xã Sơn Thành"})
    scope = UserScope(frozenset({HOA_THINH}))
    incident = Incident(
        report_ids=["r1"], requests=[], location=clear, first_reported_at=T0, last_update_at=T0
    )
    assert scope.refuses(incident) == "pham_vi_xa"
    assert scope.refuses(incident.model_copy(update={"location": doubt})) is None


def test_an_account_with_two_communes_sees_both(scoped):
    client, ids = scoped
    login(client, "chi-huy-hai-xa")
    listed = {row["incident_id"] for row in client.get("/api/incidents").json()}
    assert {ids["hoa_thinh"], ids["son_thanh"], ids["no_place"]} <= listed
    assert client.get(f"/api/incidents/{ids['son_thanh']}").status_code == 200


def test_demo_mode_does_not_filter_by_commune(settings: Settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        center = c.app.state.center  # pyright: ignore
        a = center.ingest(MSG_HOA_THINH, Channel.ZALO).incident_id
        b = center.ingest(MSG_SON_THANH, Channel.ZALO).incident_id
        listed = {row["incident_id"] for row in c.get("/api/incidents").json()}
        assert {a, b} <= listed


def _plan_ids(plan: dict) -> set[str]:
    assigned = {a["incident_id"] for a in (*plan["assignments"], *plan.get("support_assignments", []))}
    return assigned | set(plan["unassigned"]) | set(plan.get("held_for_review", []))


def test_dispatch_proposes_only_own_communes(scoped):
    client, ids = scoped
    login(client, "chi-huy-hoa-thinh")
    plan = client.post("/api/dispatch/propose").json()
    assert ids["hoa_thinh"] in _plan_ids(plan)
    assert ids["son_thanh"] not in _plan_ids(plan)


def test_a_plan_with_another_communes_incident_is_hidden_and_cannot_be_decided(scoped):
    client, ids = scoped
    login(client, "chi-huy-hai-xa")
    plan = client.post("/api/dispatch/propose").json()
    assert ids["son_thanh"] in _plan_ids(plan)
    client.post("/api/auth/logout")

    login(client, "chi-huy-hoa-thinh")
    assert plan["plan_id"] not in {p["plan_id"] for p in client.get("/api/dispatch/plans").json()}
    token = client.post("/api/auth/reauth", json={"password": PASSWORD, "plan_id": plan["plan_id"]}).json()
    r = client.post(
        f"/api/dispatch/{plan['plan_id']}/decision",
        json={"approve": [ids["hoa_thinh"]]},
        headers={"X-Reauth-Token": token["reauth_token"]},
    )
    assert r.status_code == 403
    assert r.json()["detail"] == OUT_OF_SCOPE
    assert client.app.state.center.store.plans[plan["plan_id"]].status == "DE_XUAT"  # pyright: ignore


def test_merging_away_another_communes_incident_is_refused(scoped):
    """Gộp tay đóng sự vụ bị gộp: sự vụ trong thân yêu cầu cũng phải thuộc xã của người bấm (FR-012), nếu không thì người
    kẹt ở xã bên biến khỏi hàng đợi của xã đó."""
    client, ids = scoped
    login(client, "truc-hoa-thinh")
    center = client.app.state.center  # pyright: ignore
    before = center.incident(ids["son_thanh"]).model_dump()
    r = client.post(
        f"/api/incidents/{ids['hoa_thinh']}/merge",
        json={"absorb_incident_id": ids["son_thanh"], "reason": "tưởng là cùng một nhà"},
    )
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == OUT_OF_SCOPE
    assert center.incident(ids["son_thanh"]).model_dump() == before
    denial = ledger_actions(client)[-1]
    assert (denial.action, denial.incident_id) == ("AUTH:TU_CHOI", ids["son_thanh"])


def test_reviewing_an_image_flag_of_another_commune_is_refused(scoped):
    """Kết luận của người đóng cờ vĩnh viễn: người xã khác không thấy ảnh thì không được kết luận thay (FR-012)."""
    client, _ = scoped
    center = client.app.state.center  # pyright: ignore
    sent = center.ingest(MSG_SON_THANH, Channel.ZALO, images=[ImageUpload("image/jpeg", jpeg_b64(3))])
    wait_for_images(client)
    [flag] = center.images.flags(incident_id=sent.incident_id)
    login(client, "truc-hoa-thinh")
    r = client.post(f"/api/image-flags/{flag.flag_id}/review", json={"conclusion": "anh_cu_hoac_noi_khac"})
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == OUT_OF_SCOPE
    assert center.images.flag(flag.flag_id).status == "mo"


def test_needs_review_rows_and_reruns_stay_in_own_communes(scoped):
    """Hàng "Cần người xem" có chữ của tin: chỉ tin thuộc sự vụ trong xã, và tin chưa thành sự vụ (R7, I6)."""
    client, ids = scoped
    center = client.app.state.center  # pyright: ignore
    items = {}
    for name in ("hoa_thinh", "son_thanh"):
        item = center.needs_review.flag_checkpoint(center.incident(ids[name]))
        assert item is not None
        items[name] = item.item_id
    lost = "msg-chua-co-su-vu"
    center.needs_review.flag_lost(lost)

    login(client, "truc-hoa-thinh")
    rows = client.get("/api/needs-review").json()
    assert {r["incident_id"] for r in rows if r["msg_id"] != lost} == {ids["hoa_thinh"]}
    assert lost in {r["msg_id"] for r in rows}
    r = client.post(f"/api/needs-review/{items['son_thanh']}/rerun")
    assert r.status_code == 403, r.text
    assert r.json()["detail"] == OUT_OF_SCOPE
    assert center.store.needs_review[items["son_thanh"]].status == "mo"


def test_callback_queue_shows_only_own_communes(scoped):
    client, ids = scoped
    login(client, "truc-hoa-thinh")
    queued = {row["incident_id"] for row in client.get("/api/callback-queue").json()}
    assert ids["hoa_thinh"] in queued
    assert ids["son_thanh"] not in queued


def test_a_call_to_a_team_is_recorded_by_the_desk_that_owns_the_case(scoped):
    """F29 AC-F29-15: đội vừa bị thu hồi lệnh ở xã khác thì bàn trực xã này không cho đội đó được đề xuất lại."""
    client, ids = scoped
    center = client.app.state.center
    team = next(iter(center.store.teams))
    with center.store.lock:
        center.team_contact.hold_off(team, ids["son_thanh"])
    path, body = f"/api/teams/{team}/contact", {"result": "lien_lac_duoc"}
    login(client, "truc-hoa-thinh")
    r = client.post(path, json=body)
    assert (r.status_code, r.json()["detail"]) == (403, OUT_OF_SCOPE)
    assert center.team_contact.held_off() == {(team, ids["son_thanh"])}

    with center.store.lock:  # đội còn dính một sự vụ của xã này: ghi được, và không lộ mã sự vụ của xã kia
        center.team_contact.hold_off(team, ids["hoa_thinh"])
    r = client.post(path, json={"result": "khong_lien_lac_duoc"})
    assert (r.status_code, r.json()["incidents_held_off"]) == (200, [ids["hoa_thinh"]])


def test_event_stream_skips_other_communes(scoped):
    client, ids = scoped
    login(client, "chi-huy-hoa-thinh")
    body = read_stream(client, "/api/events", "since=0", seconds=1.5).text
    assert ids["hoa_thinh"] in body
    assert ids["no_place"] in body
    assert ids["son_thanh"] not in body


def _incident_routes() -> list[tuple[str, str]]:
    return sorted(
        (method, rc.path)
        for rc in iter_route_contexts(api.app.routes)
        if "{incident_id}" in rc.path
        for method in (rc.methods or set()) - {"HEAD"}
    )


def test_the_audit_sees_the_incident_routes():
    assert len(_incident_routes()) >= 20


@pytest.mark.parametrize(
    ("method", "path"), _incident_routes(), ids=[f"{m} {p}" for m, p in _incident_routes()]
)
def test_every_incident_route_refuses_another_commune_first(scoped, method: str, path: str):
    """Mọi điểm vào có sự vụ trên đường dẫn từ chối sự vụ xã khác TRƯỚC khi xét thân yêu cầu: thân rỗng mà vẫn ra 403 ngoài
    phạm vi (chứ không phải 422) thì phụ thuộc ``require`` đã chặn, không trông vào lớp dịch vụ (FR-012)."""
    client, ids = scoped
    url = path.replace("{incident_id}", ids["son_thanh"]).replace("{household_id}", "H-0001")
    answers = []
    for user in (
        "truc-hoa-thinh",
        "chi-huy-hoa-thinh",
    ):  # mỗi thao tác cho ít nhất một trong hai vai bàn trực
        client.cookies.clear()
        assert login(client, user).status_code == 200
        r = client.request(method, url, json={} if method != "GET" else None)
        answers.append((r.status_code, r.json().get("detail") if r.status_code == 403 else None))
    assert (403, OUT_OF_SCOPE) in answers, answers


def test_ledger_shows_only_rows_of_own_communes(scoped):
    """FR-012: nhật ký của sự vụ xã khác là dữ liệu của sự vụ đó (mức, lý do, tin gửi người báo), nên lọc như danh sách."""
    c, ids = scoped
    login(c, "truc-hoa-thinh")
    assert c.get(f"/api/incidents/{ids['son_thanh']}").status_code == 403
    assert c.get("/api/ledger", params={"incident_id": ids["son_thanh"]}).json() == []

    center = c.app.state.center
    foreign = {m for m, i in center.store.msg_to_incident.items() if i == ids["son_thanh"]}
    rows = c.get("/api/ledger", params={"limit": 5000}).json()
    assert ids["son_thanh"] not in {e["incident_id"] for e in rows}
    assert not foreign & {e["payload"].get("msg_id") for e in rows}
    assert {ids["hoa_thinh"], ids["no_place"]} <= {e["incident_id"] for e in rows}

    login(c, "chi-huy-hai-xa")
    assert c.get("/api/ledger", params={"incident_id": ids["son_thanh"]}).json()


def test_ledger_hides_a_plan_with_another_communes_incident(scoped):
    c, ids = scoped
    login(c, "chi-huy-hai-xa")
    plan = c.post("/api/dispatch/propose").json()
    assert ids["son_thanh"] in _plan_ids(plan)
    plan_id = plan["plan_id"]

    def plans_in_ledger() -> set[str]:
        rows = c.get("/api/ledger", params={"limit": 5000}).json()
        return {e["payload"].get("plan_id") for e in rows} - {None}

    assert plan_id in plans_in_ledger()
    login(c, "chi-huy-hoa-thinh")
    assert plan_id not in plans_in_ledger()
