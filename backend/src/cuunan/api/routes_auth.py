"""Điểm vào đăng nhập (F26 GĐ1, T020, T023; ``specs/026-auth-rbac/contracts/auth-api.md``).

Chỉ có khi ``CUUNAN_AUTH_MODE=login``: ở chế độ demo, ``app.state.auth`` là ``None`` và mọi điểm ở đây trả 404, danh
tính vẫn lấy từ tiêu đề tự khai như trước.

Tài liệu đã đối chiếu trước khi viết (context7 không có trong phiên làm việc này nên tra thẳng nguồn, ngày 19/12/2026):
trang "Response Cookies" của FastAPI (tham số ``response: Response`` giữ cookie khi hàm trả dict hay mô hình) và chữ ký
``Response.set_cookie``/``delete_cookie`` của Starlette 1.10 đọc từ gói đã cài (``inspect.signature``).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from cuunan.api.deps import require
from cuunan.api.schemas import LoginRequest, ReauthOut, ReauthRequest, SessionOut
from cuunan.auth.sessions import SESSION_COOKIE, AuthError, AuthService
from cuunan.domain.state_machine import Actor

router = APIRouter(tags=["đăng nhập"])


def get_auth(request: Request) -> AuthService:
    auth: AuthService | None = getattr(request.app.state, "auth", None)
    if auth is None:
        raise HTTPException(404, "không tìm thấy")
    return auth


AuthDep = Annotated[AuthService, Depends(get_auth)]


def _http(exc: AuthError) -> HTTPException:
    return HTTPException(exc.status, exc.detail)


@router.post("/api/auth/login")
def login(body: LoginRequest, request: Request, response: Response, auth: AuthDep) -> SessionOut:
    """Công khai. Đúng mật khẩu thì đặt cookie phiên ``HttpOnly``, ``SameSite=Lax`` (``Secure`` khi chạy sau HTTPS)."""
    try:
        result = auth.login(body.user_id, body.password.get_secret_value(), body.role)
    except AuthError as exc:
        raise _http(exc) from None
    response.set_cookie(
        SESSION_COOKIE,
        result.cookie,
        max_age=max(1, int(auth.session_ttl.total_seconds())),
        path="/",
        secure=request.url.scheme == "https",
        httponly=True,
        samesite="lax",
    )
    account = result.account
    return SessionOut(
        user_id=account.user_id,
        role=result.role,
        communes=account.communes,
        team_id=account.team_id,
        expires_at=result.expires_at,
    )


@router.post("/api/auth/logout", status_code=204)
def logout(request: Request, auth: AuthDep) -> Response:
    """Luôn 204. Xóa cookie, và thu hồi phiên đó ở máy chủ tới lúc nó hết hạn (bản sao cookie cũng không dùng được)."""
    auth.revoke(request.cookies.get(SESSION_COOKIE))
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/", httponly=True, samesite="lax")
    return response


@router.get("/api/auth/me")
def me(request: Request, auth: AuthDep) -> SessionOut:
    try:
        actor, account, expires_at = auth.session_actor(request.cookies.get(SESSION_COOKIE))
    except AuthError as exc:
        raise _http(exc) from None
    assert actor.role is not None
    return SessionOut(
        user_id=account.user_id,
        display_name=account.display_name,
        role=actor.role,
        communes=account.communes,
        team_id=account.team_id,
        expires_at=expires_at,
    )


@router.post("/api/auth/reauth")
def reauth(
    body: ReauthRequest,
    auth: AuthDep,
    actor: Annotated[
        Actor, Depends(require("plan.decide", action_vi="xác thực lại để duyệt phương án điều động"))
    ],
) -> ReauthOut:
    """Nhập lại mật khẩu trước khi duyệt điều động (FR-013). Chỉ vai có quyền ``plan.decide``; sai vai là 403 chuẩn."""
    try:
        token, expires_at = auth.reauth(actor, body.password.get_secret_value(), body.plan_id)
    except AuthError as exc:
        raise _http(exc) from None
    return ReauthOut(reauth_token=token, expires_at=expires_at)
