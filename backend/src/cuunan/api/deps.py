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


ActorDep = Annotated[Actor, Depends(get_actor)]

# Người bấm nút mà không gửi X-Actor-*: nhật ký ghi rõ là không rõ danh tính, không ghi nhầm là hệ thống.
UNKNOWN_ACTOR = Actor(ActorKind.HUMAN, "khong-ro-danh-tinh")


def get_optional_actor(
    x_actor_id: Annotated[str | None, Header()] = None,
    x_actor_role: Annotated[str | None, Header()] = None,
) -> Actor:
    """Như ``get_actor`` khi có header; thiếu header thì là ``UNKNOWN_ACTOR`` thay vì 401."""
    if not x_actor_id and not x_actor_role:
        return UNKNOWN_ACTOR
    return get_actor(x_actor_id, x_actor_role)


OptionalActorDep = Annotated[Actor, Depends(get_optional_actor)]

# Diễn tập bơm tin tổng hợp vào bàn trực đang chạy và đổi đồng hồ của hệ thống. Người xưng vai trò thì phải là chỉ
# huy hoặc quản trị. Bản web GĐ0 chưa gửi danh tính trên nút phát lại, nên thiếu header vẫn được và nhật ký ghi
# ``khong-ro-danh-tinh`` (header GĐ0 là tự khai, không phải xác thực; GĐ1 bắt buộc đăng nhập). Dừng phát lại là hướng
# an toàn: không bao giờ bị từ chối vì danh tính.
REHEARSAL_ROLES = frozenset({Role.CHI_HUY, Role.QUAN_TRI})


CenterDep = Annotated[CommandCenter, Depends(get_center)]


def get_rehearsal_operator(request: Request, actor: OptionalActorDep, center: CenterDep) -> Actor:
    """Người điều khiển diễn tập (bắt đầu, tạm dừng, chạy tiếp, tua). Lần bị từ chối ghi ``REPLAY:TU_CHOI`` kèm lệnh
    và vai trò đã xưng (F04 AC-F04-23), để buổi diễn tập có dấu vết ai đã thử điều khiển."""
    if actor is not UNKNOWN_ACTOR and actor.role not in REHEARSAL_ROLES:
        center.ledger.append(
            actor_kind=actor.kind,
            actor_id=actor.actor_id,
            action="REPLAY:TU_CHOI",
            payload={
                "command": request.url.path.rstrip("/").rsplit("/", 1)[-1],
                "role": actor.role.value if actor.role else None,
            },
            at=center.now(),
        )
        raise HTTPException(403, "chỉ người chỉ huy hoặc quản trị được điều khiển diễn tập")
    return actor


RunnerDep = Annotated[ReplayRunner, Depends(get_runner)]
RehearsalDep = Annotated[Actor, Depends(get_rehearsal_operator)]
