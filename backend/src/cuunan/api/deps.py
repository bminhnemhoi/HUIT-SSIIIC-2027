"""Danh tính người dùng cho bản demo GĐ0: header ``X-Actor-Id`` + ``X-Actor-Role``.

Đây KHÔNG phải xác thực. GĐ1 thay bằng đăng nhập (OIDC) + RBAC (docs/FEATURES.md). Vai trò
vẫn được cổng chính sách kiểm, nên chỉ ``chi_huy`` mới duyệt được kế hoạch điều động.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay.runner import ReplayRunner
from cuunan.service.center import CommandCenter


def get_center(request: Request) -> CommandCenter:
    return request.app.state.center


def get_runner(request: Request) -> ReplayRunner:
    return request.app.state.runner


def get_actor(
    x_actor_id: Annotated[str | None, Header()] = None,
    x_actor_role: Annotated[str | None, Header()] = None,
) -> Actor:
    if not x_actor_id or not x_actor_role:
        raise HTTPException(401, "thiếu X-Actor-Id / X-Actor-Role (bản demo)")
    try:
        role = Role(x_actor_role)
    except ValueError:
        raise HTTPException(400, f"vai trò không hợp lệ: {x_actor_role}") from None
    return Actor(ActorKind.HUMAN, x_actor_id[:64], role)


def get_optional_actor(
    x_actor_id: Annotated[str | None, Header()] = None,
    x_actor_role: Annotated[str | None, Header()] = None,
) -> Actor | None:
    """Như ``get_actor`` nhưng không bắt buộc: thiếu header thì ``None`` (vai trò sai vẫn là lỗi 400)."""
    if not x_actor_id and not x_actor_role:
        return None
    return get_actor(x_actor_id, x_actor_role)


CenterDep = Annotated[CommandCenter, Depends(get_center)]
RunnerDep = Annotated[ReplayRunner, Depends(get_runner)]
ActorDep = Annotated[Actor, Depends(get_actor)]
OptionalActorDep = Annotated[Actor | None, Depends(get_optional_actor)]
