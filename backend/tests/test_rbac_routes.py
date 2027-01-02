"""Mọi điểm vào của ứng dụng hoặc là công khai, hoặc đi qua `require(op)` của F26 (T006).

Ở GĐ0 phần lớn điểm đọc chưa gắn kiểm vai (danh tính chỉ là tiêu đề tự khai ở các điểm ghi), nên
`test_every_route_is_public_or_guarded` là xfail strict: nó đỏ có chủ đích cho tới khi F26 T003 và T009 gắn
`require(op)` vào mọi điểm đọc, rồi XPASS làm bộ kiểm đỏ để nhắc gỡ dấu xfail. Thông báo lỗi liệt kê đúng các điểm còn
hở. Luồng sự kiện `GET /api/events` nằm ngoài (F12-T059 làm phía giao diện và phiên).
"""

from __future__ import annotations

import pytest
from fastapi.routing import APIRoute, RouteContext, iter_route_contexts

from cuunan.api import main as api
from tests.intake_helpers import submit
from tests.test_rbac_public import SPEC_PUBLIC_ROUTES

# Điểm có sẵn trong ứng dụng hôm nay mà F26 data-model mục 1 liệt kê là công khai. `/docs`, `/openapi.json` không phải
# APIRoute. `POST /api/auth/login` có từ F26 GĐ1 (19/12/2026); ở chế độ demo nó trả 404.
PUBLIC_NOW = {r for r in SPEC_PUBLIC_ROUTES if r[1] not in {"/docs", "/openapi.json"}}
EXEMPT = {("GET", "/api/events")}


def _routes() -> dict[tuple[str, str], RouteContext]:
    """Mọi điểm vào, kể cả của router con gắn bằng ``include_router``.

    Từ FastAPI 0.166, router con nằm trong ``app.routes`` dưới dạng ``_IncludedRouter`` chứ không trải phẳng; duyệt
    ``app.routes`` trực tiếp thì bỏ sót mọi điểm của router con (lỗ hổng phát hiện ngày 19/12/2026 khi thêm router đăng
    nhập). ``iter_route_contexts`` là hàm FastAPI dùng để sinh OpenAPI; ``dependant`` của nó gồm cả phụ thuộc mức router.
    """
    out: dict[tuple[str, str], RouteContext] = {}
    for context in iter_route_contexts(api.app.routes):
        if isinstance(context.original_route, APIRoute):
            for method in (context.methods or set()) - {"HEAD", "OPTIONS"}:
                out[(method, str(context.path))] = context
    return out


def _guards(route: RouteContext) -> bool:
    """Điểm có phụ thuộc `require(op)`: hàm con do `require` trả về (tên đủ `require.<locals>...`).

    Chỉ xét các phụ thuộc, không xét chính hàm xử lý, nên một hàm xử lý tên `require_*` không được tính là đã gắn.
    """

    def walk(dep) -> bool:
        if getattr(dep.call, "__qualname__", "").startswith("require.<locals>."):
            return True
        return any(walk(d) for d in dep.dependencies)

    return any(walk(d) for d in route.dependant.dependencies)


def test_public_routes_exist_in_the_app():
    """Mọi điểm công khai theo spec còn tồn tại: đổi tên đường dẫn thì danh sách công khai không lặng lẽ lệch."""
    assert set(_routes()) >= PUBLIC_NOW


def test_app_has_the_routes_this_audit_expects():
    """Chặn trường hợp bộ duyệt trống (ví dụ đổi cách đăng ký route) mà vẫn xanh."""
    assert len(_routes()) >= 25


def test_every_route_is_public_or_guarded():
    """F26 T009: mọi điểm vào hoặc công khai, hoặc gắn ``require(op)``, hoặc có cổng riêng ở ``WRITE_EXEMPT``.

    ``GET /api/auth/me`` tự đòi phiên của chính người gọi. Ở chế độ demo, ``require(op, read=True)`` không kiểm gì (danh
    tính tự khai); hành vi theo từng chế độ có kiểm thử ở ``test_auth_read_guard.py``.
    """
    allowed = PUBLIC_NOW | EXEMPT | WRITE_EXEMPT | {("GET", "/api/auth/me")}
    unguarded = sorted(
        f"{m} {p}" for (m, p), r in _routes().items() if (m, p) not in allowed and not _guards(r)
    )
    assert not unguarded, "điểm chưa công khai và chưa gắn require(op): " + "; ".join(unguarded)


# Điểm ghi không đi qua `require(op)` vì có cổng riêng đã có kiểm thử riêng: phát lại và đặt lại demo dùng `RehearsalDep` /
# POL-011 (F04, C4); bật lại tự động hóa qua POL-024 (F13); duyệt cờ ảnh qua `require_image_role` (F21). Tin và câu trả lời
# theo mã phiếu của người dân là điểm công khai.
WRITE_EXEMPT = {
    ("POST", "/api/replay/start"),
    ("POST", "/api/replay/pause"),
    ("POST", "/api/replay/resume"),
    ("POST", "/api/replay/seek"),
    ("POST", "/api/replay/stop"),
    ("POST", "/api/demo/reset"),
    ("POST", "/api/automation/resume"),
    ("POST", "/api/mode"),  # F19: quyền theo hướng đổi, cổng riêng là POL-013
    ("POST", "/api/image-flags/{flag_id}/review"),
    ("POST", "/api/auth/logout"),  # F26 GĐ1: chỉ kết thúc phiên của chính người gọi, không cần vai; luôn 204
    (
        "POST",
        "/api/tickets/{code}/reply",
    ),  # F16: công khai, có giới hạn tốc độ; spec F26 mục 1 viết trước điểm này
}


def test_every_write_route_is_guarded_by_require():
    """F26 T004: mọi điểm ghi cần vai đều có phụ thuộc `require(op)`; ngoại lệ chỉ là các điểm có cổng riêng ở trên."""
    unguarded = sorted(
        f"{m} {p}"
        for (m, p), r in _routes().items()
        if m in {"POST", "PUT", "PATCH", "DELETE"}
        and (m, p) not in PUBLIC_NOW | WRITE_EXEMPT
        and not _guards(r)
    )
    assert not unguarded, "điểm ghi chưa gắn require(op): " + "; ".join(unguarded)


def test_require_rejects_an_unknown_operation_at_import_time():
    """Gõ sai mã thao tác thì lỗi ngay khi nạp mô-đun, không đợi tới lần gọi đầu tiên (và không lặng lẽ cho qua)."""
    from cuunan.api.deps import require

    with pytest.raises(KeyError):
        require("khong.co")


# ---- Hành vi của `require` (kiểm thử không chỉ xem có gắn phụ thuộc) ---------------------------------------------------
def _client(settings, monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setattr(api, "get_settings", lambda: settings)
    return TestClient(api.app)


def test_guarded_write_routes_need_identity_and_name_the_op_on_refusal(settings, monkeypatch):
    from tests.test_api import DOI, TRUC
    from tests.test_center_flow import MSG_A

    with _client(settings, monkeypatch) as c:
        iid = submit(c, {"text": MSG_A})["incident_id"]
        assert c.post("/api/dispatch/propose").status_code == 401  # thiếu danh tính
        r = c.post("/api/dispatch/propose", headers=DOI)  # enforce="here"
        assert r.status_code == 403
        assert r.json()["op"] == "plan.propose"
        assert [e["action"] for e in c.get("/api/ledger").json()].count("AUTH:TU_CHOI") == 1
        # enforce="service": dịch vụ phải thật sự từ chối, kể cả khi gỡ dấu trên điểm vào.
        for path, body in (
            (f"/api/incidents/{iid}/callback", {"result": "xac_nhan"}),
            (f"/api/incidents/{iid}/location", {"lat": 12.889, "lon": 109.257}),
        ):
            r = c.post(path, json=body, headers=DOI)
            assert r.status_code == 403, path
            assert r.json()["op"] == "incident.review", path
        plan = c.post("/api/dispatch/propose", headers=TRUC).json()
        r = c.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=TRUC)
        assert r.status_code == 403


def test_wrong_role_on_an_unknown_incident_is_404_and_not_logged(settings, monkeypatch):
    """Sự vụ không tồn tại thì 404 như trước, và nhật ký không nhận mã sự vụ chưa kiểm chứng (tránh làm phình nhật ký)."""
    from tests.test_api import DOI

    with _client(settings, monkeypatch) as c:
        seen = len(c.get("/api/ledger", params={"limit": 5000}).json())
        r = c.post("/api/incidents/khong-co-sv/callback", json={"result": "xac_nhan"}, headers=DOI)
        assert r.status_code == 404
        assert len(c.get("/api/ledger", params={"limit": 5000}).json()) == seen


def test_plan_decide_row_of_the_table_is_what_decides(settings, monkeypatch):
    """`plan.decide` được kiểm thật: bỏ vai chỉ huy khỏi dòng thì chỉ huy cũng bị từ chối bằng AUTH:TU_CHOI."""
    from dataclasses import replace

    from cuunan.auth import permissions
    from cuunan.domain.enums import Role
    from tests.test_api import CHI_HUY, TRUC
    from tests.test_center_flow import MSG_A

    with _client(settings, monkeypatch) as c:
        iid = submit(c, {"text": MSG_A})["incident_id"]
        plan = c.post("/api/dispatch/propose", headers=TRUC).json()
        row = permissions.PERMISSIONS["plan.decide"]
        monkeypatch.setitem(permissions.PERMISSIONS, "plan.decide", replace(row, roles=(Role.QUAN_TRI,)))
        r = c.post(f"/api/dispatch/{plan['plan_id']}/decision", json={"approve": [iid]}, headers=CHI_HUY)
        assert r.status_code == 403
        assert r.json()["op"] == "plan.decide"
