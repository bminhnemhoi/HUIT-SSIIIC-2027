"""Ma trận quyền của bàn trực ở máy chủ (F26 "Ma trận quyền", F13 FR-005, PR #49).

Ở GĐ0 danh tính là header tự khai, nên kiểm vai ở máy chủ không thay được đăng nhập (GĐ1). Nhưng máy chủ vẫn phải giữ
đúng ma trận: duyệt sự vụ, đổi mức, gọi lại, ghim vị trí và đề xuất điều động chỉ dành cho cán bộ trực xã và người chỉ
huy. Đội trưởng và quản trị nhận 403 tiếng Việt nêu vai cần có; lần thử có đúng một bản ghi nhật ký; sự vụ không đổi.
Hạ P1 và bác bỏ vẫn do lá chắn chính sách chặn trước (POL-001, POL-005, AC-F18-07, AC-F13-08), nên lần chặn đó là
một dòng ``POLICY:CHAN`` chứ không phải dòng từ chối vai.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import PERMISSIONS, RoleDeniedError, is_allowed
from cuunan.domain.enums import ActorKind, CallbackResult, Channel, Priority, Role
from cuunan.domain.state_machine import SYSTEM, Actor
from cuunan.service import ReviewDecision
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_center_flow import MSG_A, RELATIVE_P2, RESHARE

DENIAL = "AUTH:TU_CHOI"
PIN = {"lat": 12.889, "lon": 109.257, "note": "ghim theo lời kể"}


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _post(text: str, client: TestClient) -> str:
    return client.app.state.center.ingest(text, Channel.ZALO).incident_id


def _ledger(client: TestClient) -> list[dict[str, Any]]:
    return client.get("/api/ledger", params={"limit": 5000}).json()


# Mỗi thao tác: (dựng sự vụ phù hợp, gọi API). Đổi mức thử P2 → P3 và nâng lên P1 để lá chắn không áp dụng (không
# phải hạ P1), nên chỉ còn lớp kiểm vai quyết định.
Case = tuple[str, Callable[[TestClient], str], Callable[[TestClient, str, dict[str, str]], Any]]
CASES: list[Case] = [
    (
        "doi_muc_p2_p3",
        lambda c: _post(RELATIVE_P2, c),
        lambda c, iid, h: c.post(
            f"/api/incidents/{iid}/priority",
            json={"priority": "P3", "reason": "gọi lại: đã có nước"},
            headers=h,
        ),
    ),
    (
        "nang_len_p1",
        lambda c: _post(RELATIVE_P2, c),
        lambda c, iid, h: c.post(
            f"/api/incidents/{iid}/priority",
            json={"priority": "P1", "reason": "gọi lại: nước lên"},
            headers=h,
        ),
    ),
    (
        "duyet",
        lambda c: _post(RESHARE, c),
        lambda c, iid, h: c.post(
            f"/api/incidents/{iid}/review",
            json={"action": "doi_muc", "priority": "P1", "reason": "đã gọi xác minh"},
            headers=h,
        ),
    ),
    (
        "goi_lai",
        lambda c: _post(MSG_A, c),
        lambda c, iid, h: c.post(
            f"/api/incidents/{iid}/callback", json={"result": "da_an_toan", "note": "đã sơ tán"}, headers=h
        ),
    ),
    (
        "ghim",
        lambda c: _post(MSG_A, c),
        lambda c, iid, h: c.post(f"/api/incidents/{iid}/location", json=PIN, headers=h),
    ),
    (
        "de_xuat",
        lambda c: _post(MSG_A, c),
        lambda c, _iid, h: c.post("/api/dispatch/propose", headers=h),
    ),
]


@pytest.mark.parametrize("who", [DOI, QUAN_TRI], ids=["doi_truong", "quan_tri"])
@pytest.mark.parametrize(("name", "setup", "call"), CASES, ids=[c[0] for c in CASES])
def test_desk_actions_refuse_team_lead_and_admin(client, who, name, setup, call):
    iid = setup(client)
    before = client.get(f"/api/incidents/{iid}").json()
    seen = len(_ledger(client))

    r = call(client, iid, who)

    assert r.status_code == 403, (name, r.text)
    body = r.json()
    assert body["detail"].startswith("Cần vai Cán bộ trực xã hoặc Người chỉ huy để ")
    assert body["op"] in PERMISSIONS
    added = _ledger(client)[seen:]
    assert [e["action"] for e in added] == [DENIAL]  # đúng một bản ghi, không có thao tác nào khác
    entry = added[0]
    assert (entry["actor_kind"], entry["actor_id"]) == ("human", who["X-Actor-Id"])
    assert entry["payload"]["op"] == body["op"]
    assert entry["payload"]["role"] == who["X-Actor-Role"]
    assert entry["payload"]["required_roles"] == ["truc_xa", "chi_huy"]
    after = client.get(f"/api/incidents/{iid}").json()
    for key in ("state", "priority", "location", "decided_by", "credibility"):
        assert after[key] == before[key], (name, key)
    assert client.get("/api/dispatch/plans").json() == []
    assert client.get("/api/ledger/verify").json()["valid"] is True


@pytest.mark.parametrize("who", [TRUC, CHI_HUY], ids=["truc_xa", "chi_huy"])
@pytest.mark.parametrize(("name", "setup", "call"), CASES, ids=[c[0] for c in CASES])
def test_desk_actions_allow_operator_and_commander(client, who, name, setup, call):
    """Đường demo (runbook dùng vai Người chỉ huy, cán bộ trực thử chặn POL-004) vẫn chạy."""
    iid = setup(client)
    r = call(client, iid, who)
    assert r.status_code == 200, (name, r.text)
    assert DENIAL not in [e["action"] for e in _ledger(client)]


@pytest.mark.parametrize("who", [DOI, QUAN_TRI], ids=["doi_truong", "quan_tri"])
def test_p1_downgrade_or_reject_by_other_roles_is_refused_by_the_policy_shield(client, who):
    """AC-F13-08, AC-F18-07 qua API: thông báo của lá chắn chính sách, đúng một POLICY:CHAN, mức không đổi."""
    iid = _post(MSG_A, client)
    assert client.get(f"/api/incidents/{iid}").json()["priority"] == "P1"
    seen = len(_ledger(client))
    body = {"priority": "P3", "reason": "gọi lại: cả nhà đã sang nhà hàng xóm 2 tầng"}
    r = client.post(f"/api/incidents/{iid}/priority", json=body, headers=who)
    assert r.status_code == 403
    assert r.json()["verdict"] == "CHAN"
    assert r.json()["rules"] == ["POL-001: Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1"]
    assert [e["action"] for e in _ledger(client)[seen:]] == ["POLICY:CHAN"]
    assert client.get(f"/api/incidents/{iid}").json()["priority"] == "P1"

    rid = _post(RESHARE, client)
    seen = len(_ledger(client))
    reject = {"action": "bac_bo", "reason": "tin cũ, đã xác minh"}
    r = client.post(f"/api/incidents/{rid}/review", json=reject, headers=who)
    assert r.status_code == 403
    assert r.json()["rules"] == ["POL-005: Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ sự vụ"]
    assert [e["action"] for e in _ledger(client)[seen:]] == ["POLICY:CHAN"]
    assert client.get(f"/api/incidents/{rid}").json()["state"] == "REVIEW"


@pytest.mark.parametrize("who", [TRUC, CHI_HUY], ids=["truc_xa", "chi_huy"])
def test_blank_or_invisible_reason_is_refused_by_the_policy_shield(client, who):
    """AC-F18-07 qua API: vai được phép vẫn phải có lý do không rỗng. Lý do toàn ký tự vô hình (qua được min_length=3 của
    lược đồ và ``str.strip``, nhưng bị hàm che của nhật ký bỏ đi) hay toàn khoảng trắng bị chặn, mức và trạng thái giữ."""
    iid = _post(MSG_A, client)
    seen = len(_ledger(client))
    body = {"priority": "P3", "reason": "​​​"}
    r = client.post(f"/api/incidents/{iid}/priority", json=body, headers=who)
    assert r.status_code == 403, r.text
    assert r.json()["rules"] == ["POL-001: Hạ mức P1 phải ghi lý do"]
    assert [e["action"] for e in _ledger(client)[seen:]] == ["POLICY:CHAN"]
    assert client.get(f"/api/incidents/{iid}").json()["priority"] == "P1"

    rid = _post(RESHARE, client)
    seen = len(_ledger(client))
    for reason in ("   ", "⁠﻿‌"):
        r = client.post(
            f"/api/incidents/{rid}/review", json={"action": "bac_bo", "reason": reason}, headers=who
        )
        assert r.status_code == 403, r.text
        assert r.json()["rules"] == ["POL-005: Bác bỏ sự vụ phải ghi lý do"]
    assert [e["action"] for e in _ledger(client)[seen:]] == ["POLICY:CHAN", "POLICY:CHAN"]
    assert client.get(f"/api/incidents/{rid}").json()["state"] == "REVIEW"
    r = client.post(
        f"/api/incidents/{rid}/review", json={"action": "bac_bo", "reason": "tin cũ"}, headers=who
    )
    assert r.status_code == 200, r.text
    assert client.get(f"/api/incidents/{rid}").json()["state"] == "REJECTED"


@pytest.mark.parametrize("who", [TRUC, QUAN_TRI], ids=["truc_xa", "quan_tri"])
def test_team_update_refusal_is_logged_like_the_desk_actions(client, who):
    """F26 data-model mục 1, 6: ``team.update`` thuộc ``chi_huy``, ``doi_truong``. Sai vai thì 403 có ``op`` và đúng một
    dòng ``AUTH:TU_CHOI`` như các thao tác của bàn trực, đội và sự vụ không đổi."""
    iid = _post(MSG_A, client)
    plan = client.post("/api/dispatch/propose", headers=TRUC).json()
    client.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
    before = client.get(f"/api/incidents/{iid}").json()
    team_id = before["assigned_team_id"]
    seen = len(_ledger(client))
    body = {"incident_id": iid, "status": "nhan"}
    r = client.post(f"/api/teams/{team_id}/status", json=body, headers=who)
    assert r.status_code == 403
    assert r.json() == {
        "detail": "Cần vai Người chỉ huy hoặc Đội trưởng để cập nhật trạng thái đội",
        "op": "team.update",
    }
    added = _ledger(client)[seen:]
    assert [e["action"] for e in added] == [DENIAL]
    assert added[0]["payload"] == {
        "op": "team.update",
        "role": who["X-Actor-Role"],
        "required_roles": ["chi_huy", "doi_truong"],
        "reason": "vai",
    }
    assert client.get(f"/api/incidents/{iid}").json()["state"] == before["state"]
    assert client.post(f"/api/teams/{team_id}/status", json=body, headers=DOI).status_code == 200


def test_denial_message_names_roles(center, team_lead):
    """Thông báo tiếng Việt có dấu, nêu vai cần có, không lộ dữ liệu sự vụ (AC-F26-05)."""
    r = center.ingest(MSG_A, Channel.ZALO)
    with pytest.raises(RoleDeniedError) as denied:
        center.record_callback(r.incident_id, CallbackResult.XAC_NHAN, "còn kẹt", team_lead)
    msg = str(denied.value)
    assert msg == "Cần vai Cán bộ trực xã hoặc Người chỉ huy để ghi kết quả gọi lại"
    assert r.incident_id not in msg
    assert denied.value.op == "incident.review"


def test_service_layer_enforces_the_matrix_for_every_caller(center, team_lead):
    """Kiểm ở CommandCenter, không chỉ ở API: lời gọi trong máy (phát lại, đồ thị) cũng không vượt được ma trận."""
    b = center.ingest(RELATIVE_P2, Channel.ZALO)
    admin = Actor(ActorKind.HUMAN, "quan-tri-d", Role.QUAN_TRI)
    no_role = Actor(ActorKind.HUMAN, "khach")
    for actor in (team_lead, admin, no_role):
        with pytest.raises(RoleDeniedError):
            center.set_location(b.incident_id, 12.889, 109.257, actor)
        with pytest.raises(RoleDeniedError):
            center.set_priority(b.incident_id, Priority.P3, "gọi lại: đã ổn", actor)
        with pytest.raises(RoleDeniedError):
            center.propose_dispatch(actor)
    with pytest.raises(RoleDeniedError):  # hệ thống không ghi kết quả gọi lại thay người
        center.record_callback(b.incident_id, CallbackResult.DA_AN_TOAN, "", SYSTEM)
    assert center.incident(b.incident_id).triage.category == Priority.P2
    assert not center.store.plans
    denials = [e for e in center.ledger if e.action == DENIAL]
    assert len(denials) == 10
    assert center.ledger.verify()
    # Đề xuất do chính hệ thống chạy (không có người bấm) vẫn được, như trước.
    assert center.propose_dispatch()["status"] in {"DE_XUAT", "KHONG_CO_LENH"}


def test_review_by_team_lead_keeps_the_incident_in_the_queue(center, team_lead):
    r = center.ingest(RESHARE, Channel.ZALO)
    with pytest.raises(RoleDeniedError):
        center.review(
            r.incident_id,
            ReviewDecision(action="doi_muc", priority=Priority.P1, reason="đã gọi xác minh"),
            team_lead,
        )
    assert r.incident_id in center.pending_reviews()


# ---- Từng ô của bảng quyền theo spec (F26 T002) ------------------------------------------------------------------
# Bảng ở `specs/026-auth-rbac/data-model.md` mục 1: thao tác sang tập vai. Phạm vi (xã, đội) là việc của GĐ1 (T016) nên
# chưa kiểm ở đây. Thao tác nào chưa có trong `PERMISSIONS` (F26 T003 sẽ thêm) thì ô tương ứng là xfail strict: khi T003
# thêm thao tác thì `NOT_YET` tự thu nhỏ và ô đó thành kiểm thử thường, được chấm theo đúng bảng vai của spec (sai vai thì đỏ).
_ALL = {Role.TRUC_XA, Role.CHI_HUY, Role.DOI_TRUONG, Role.QUAN_TRI}
_DESK = {Role.TRUC_XA, Role.CHI_HUY}
SPEC_MATRIX: dict[str, set[Role]] = {
    "incident.read": _ALL,
    "incident.review": _DESK,
    "incident.escalate": {Role.CHI_HUY},
    "incident.recall": {Role.CHI_HUY},
    "plan.propose": _DESK,
    "plan.decide": {Role.CHI_HUY},
    "team.update": {Role.CHI_HUY, Role.DOI_TRUONG},
    "ledger.read": {Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI},
    "outbox.read": {Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI},
    "ledger.verify_export": {Role.CHI_HUY, Role.QUAN_TRI},
    "report.draft": {Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI},
    "report.release": {Role.CHI_HUY},
    "mode.lower": {Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI},
    "mode.raise": {Role.CHI_HUY, Role.QUAN_TRI},
    "replay.control": {Role.CHI_HUY, Role.QUAN_TRI},  # quyết định của Vai A 16/12/2026 (F04 AC-F04-23)
    "team.read": _ALL,
    "review.read": _ALL,
    "plan.read": _ALL,
    "replay.read": _ALL,
    "events.read": _ALL,
    "console.read": _ALL,  # T009: trạng thái chung của bàn trực
}
NOT_YET = frozenset(op for op in SPEC_MATRIX if op not in PERMISSIONS)


def _cell_params() -> list[Any]:
    out: list[Any] = []
    for op, allowed in SPEC_MATRIX.items():
        for role in Role:
            mark = (
                [
                    pytest.mark.xfail(
                        strict=True,
                        reason="chờ F26 T003: thao tác chưa có trong PERMISSIONS",
                        raises=KeyError,
                    )
                ]
                if op in NOT_YET
                else []
            )
            out.append(pytest.param(op, role, role in allowed, marks=mark, id=f"{op}-{role.value}"))
    return out


@pytest.mark.parametrize(("op", "role", "expected"), _cell_params())
def test_every_cell(op: str, role: Role, expected: bool):
    """`is_allowed` đúng từng ô; hệ thống và mô hình không bao giờ được, kể cả khi mang tên vai."""
    assert is_allowed(op, Actor(ActorKind.HUMAN, "nguoi-thu", role)) is expected
    assert not is_allowed(op, Actor(ActorKind.SYSTEM, "he-thong", role))
    assert not is_allowed(op, Actor(ActorKind.MODEL, "mo-hinh", role))


def test_permission_rows_present_today_match_the_spec_roles():
    """Dòng nào đã có trong mã thì tập vai phải bằng đúng dòng của spec (không thừa, không thiếu vai).

    Thao tác của tính năng khác (F09 tách gộp, F12 sổ hộ, F13 đánh giá độc lập, F14, F17, F23...) do spec của chính
    tính năng đó quy định và ghi mã spec ở ``Permission.spec``; bảng của F26 chỉ phủ các thao tác của nó.
    """
    for op, perm in PERMISSIONS.items():
        if op not in SPEC_MATRIX:
            missing = f"{op} có trong mã nhưng không có trong bảng quyền của spec"
            assert perm.spec, missing
            assert perm.spec != "F26", missing
            continue
        assert set(perm.roles) == SPEC_MATRIX[op], op


def test_every_permission_names_its_roles():
    """Quyền kê từng vai. ``tuple(Role)`` hay một vòng lặp trên ``Role`` tự cấp quyền cho vai thêm sau này."""
    import inspect

    from cuunan.auth import permissions

    source = inspect.getsource(permissions)
    assert not re.search(r"\b(?:tuple|list|set|frozenset|sorted)\(\s*Role\s*\)|\bin Role\b|\*Role\b", source)
    assert PERMISSIONS["incident.resolve"].roles == (
        Role.TRUC_XA,
        Role.CHI_HUY,
        Role.DOI_TRUONG,
        Role.QUAN_TRI,
    )
