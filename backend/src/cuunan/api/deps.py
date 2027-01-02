"""Danh tính người gọi API.

- ``auth_mode=demo`` (mặc định, bản demo): header ``X-Actor-Id`` + ``X-Actor-Role`` do người gọi tự khai. Đây KHÔNG
  phải xác thực; vai trò vẫn được bảng quyền và cổng chính sách kiểm, nên chỉ ``chi_huy`` duyệt được điều động.
- ``auth_mode=login`` (F26 GĐ1): danh tính lấy từ cookie phiên đã ký (``cuunan.auth.sessions``); header tự khai bị bỏ
  qua hoàn toàn (AC-F26-15). Thiếu, sai hay hết hạn phiên thì 401 "Phiên đăng nhập đã hết hạn…" (AC-F26-17).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Literal

from fastapi import Depends, Header, HTTPException, Request

from cuunan.auth.permissions import PERMISSIONS, is_allowed
from cuunan.auth.sessions import MSG_EXPIRED, SESSION_COOKIE, AuthError, AuthService
from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor
from cuunan.replay.runner import ReplayRunner
from cuunan.service.center import CommandCenter


def get_center(request: Request) -> CommandCenter:
    return request.app.state.center


def get_runner(request: Request) -> ReplayRunner:
    return request.app.state.runner


def _session_actor(request: Request) -> Actor | None:
    """Người gọi theo phiên khi ``auth_mode`` là login; ``None`` ở chế độ demo."""
    auth: AuthService | None = getattr(request.app.state, "auth", None)
    if auth is None:
        return None
    try:
        actor, _, _ = auth.session_actor(request.cookies.get(SESSION_COOKIE))
    except AuthError as exc:
        raise HTTPException(exc.status, exc.detail) from None
    return actor


def session_ended(request: Request) -> bool:
    """Phiên của một luồng đang mở đã hết dùng được chưa: đăng xuất, hết hạn, tài khoản bị khóa. Chế độ demo: không có phiên
    nên không bao giờ hết. Lúc mở luồng thì ``require`` đã đòi phiên; câu này hỏi lại trong lúc luồng chạy (F12 T059)."""
    try:
        _session_actor(request)
    except HTTPException:
        return True
    return False


def get_actor(
    request: Request,
    x_actor_id: Annotated[str | None, Header()] = None,
    x_actor_role: Annotated[str | None, Header()] = None,
) -> Actor:
    if (from_session := _session_actor(request)) is not None:
        return from_session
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
    request: Request,
    x_actor_id: Annotated[str | None, Header()] = None,
    x_actor_role: Annotated[str | None, Header()] = None,
) -> Actor:
    """Như ``get_actor`` khi có danh tính; không có thì là ``UNKNOWN_ACTOR`` thay vì 401.

    Ở chế độ đăng nhập: không có cookie phiên thì ``UNKNOWN_ACTOR``; có cookie mà sai hay hết hạn thì vẫn 401, để người
    dùng biết phải đăng nhập lại thay vì âm thầm bị coi là người lạ (AC-F26-17)."""
    if getattr(request.app.state, "auth", None) is not None:
        if SESSION_COOKIE not in request.cookies:
            return UNKNOWN_ACTOR
        return get_actor(request)
    if not x_actor_id and not x_actor_role:
        return UNKNOWN_ACTOR
    return get_actor(request, x_actor_id, x_actor_role)


OptionalActorDep = Annotated[Actor, Depends(get_optional_actor)]

# Diễn tập bơm tin tổng hợp vào bàn trực đang chạy và đổi đồng hồ của hệ thống. Người xưng vai trò thì phải là chỉ
# huy hoặc quản trị. Bản web GĐ0 chưa gửi danh tính trên nút phát lại, nên thiếu header vẫn được và nhật ký ghi
# ``khong-ro-danh-tinh`` (header GĐ0 là tự khai, không phải xác thực). Ở chế độ đăng nhập, thiếu phiên thì 401 (F26
# FR-007). Dừng phát lại là hướng an toàn: không bao giờ bị từ chối vì danh tính.
# Đọc từ dòng ``replay.control`` của ma trận quyền (F26) để chỉ có một nguồn: Vai A quyết 16/12/2026 là chỉ huy và
# quản trị (F04 AC-F04-23).
REHEARSAL_ROLES = frozenset(PERMISSIONS["replay.control"].roles)


CenterDep = Annotated[CommandCenter, Depends(get_center)]


def refuse_replay(
    center: CommandCenter, actor: Actor, command: str, reason: str, detail: str
) -> HTTPException:
    """Ghi ``REPLAY:TU_CHOI`` và trả lỗi 403 để nơi gọi ném (F04 AC-F04-23)."""
    center.ledger.append(
        actor_kind=actor.kind,
        actor_id=actor.actor_id,
        action="REPLAY:TU_CHOI",
        payload={"command": command, "role": actor.role.value if actor.role else None, "reason": reason},
        at=center.now(),
    )
    return HTTPException(403, detail)


def get_rehearsal_operator(request: Request, actor: OptionalActorDep, center: CenterDep) -> Actor:
    """Người điều khiển diễn tập (bắt đầu, tạm dừng, chạy tiếp, tua). Lần bị từ chối ghi ``REPLAY:TU_CHOI`` kèm lệnh,
    vai trò đã xưng và lý do (F04 AC-F04-23), để buổi diễn tập có dấu vết ai đã thử điều khiển.

    Hai lý do từ chối, xét theo thứ tự: ``sai_vai`` (người xưng vai không phải chỉ huy hay quản trị) và
    ``khong_phai_dien_tap`` (hệ thống không ở chế độ diễn tập, ``CommandCenter.rehearsal_mode``): khi vận hành thật,
    phát lại sẽ bơm tin tổng hợp vào cùng kho với tin thật, nên đúng vai cũng không được."""

    command = request.url.path.rstrip("/").rsplit("/", 1)[-1]
    if actor is UNKNOWN_ACTOR and getattr(request.app.state, "auth", None) is not None:
        raise HTTPException(401, MSG_EXPIRED)  # F26 FR-007: chế độ đăng nhập thì phải có phiên
    if actor is not UNKNOWN_ACTOR and actor.role not in REHEARSAL_ROLES:
        raise refuse_replay(
            center, actor, command, "sai_vai", "chỉ người chỉ huy hoặc quản trị được điều khiển diễn tập"
        )
    if not center.rehearsal_mode:
        raise refuse_replay(
            center,
            actor,
            command,
            "khong_phai_dien_tap",
            "hệ thống không ở chế độ diễn tập (đang vận hành với dữ liệu thật): không được điều khiển phát lại",
        )
    return actor


def require(
    op: str,
    *,
    action_vi: str | None = None,
    enforce: Literal["here", "service"] = "here",
    read: bool = False,
) -> Callable[..., Actor]:
    """Phụ thuộc của một điểm vào cần vai (F26 T003, T004): trả ``Actor`` khi người gọi có vai trong dòng ``op`` của
    ``PERMISSIONS``. Thiếu danh tính thì 401 (như ``get_actor``); sai vai thì ghi một ``AUTH:TU_CHOI`` rồi trả 403
    "Cần vai … để …" kèm mã thao tác.

    ``enforce="service"`` dành cho điểm vào mà lớp dịch vụ phải xét luật riêng TRƯỚC khi xét vai, hoặc cần dữ liệu trong
    thân yêu cầu để ghi nhật ký: hạ P1 và bác bỏ (POL-001, POL-005: lần chặn phải là ``POLICY:CHAN``, AC-F13-08,
    AC-F18-07), duyệt điều động (POL-004), cập nhật đội (nhật ký từ chối mang mã sự vụ trong thân). Khi đó phụ thuộc chỉ
    đòi danh tính và đánh dấu điểm vào là có kiểm vai; ``CommandCenter.check_role`` vẫn là nơi từ chối (mỗi phương thức
    dịch vụ tương ứng PHẢI gọi nó, có test hành vi ở ``test_rbac_routes.py``), nên lời gọi trong máy (phát lại, đồ thị)
    cũng không vượt được ma trận. Điểm vào có sự vụ trong đường dẫn dùng ``"service"`` để sự vụ không tồn tại vẫn là 404
    và nhật ký không nhận mã sự vụ chưa kiểm chứng; ``"here"`` hiện dành cho điểm không có đối tượng nào để tra.

    ``read=True`` dành cho điểm ĐỌC (F26 T009): ở chế độ đăng nhập thì đòi phiên (401) rồi kiểm vai như ``"here"`` (sai vai
    ghi ``AUTH:TU_CHOI`` không kèm mã sự vụ, vì sự vụ chưa được tra). Ở chế độ demo thì không kiểm gì và trả người gọi
    như ``get_optional_actor``: danh tính demo là tiêu đề tự khai, kiểm ở điểm đọc không thêm an toàn nào mà làm hỏng giao
    diện đang đọc không kèm danh tính (F12-T059).

    Phạm vi (F26 T022, T010; data-model mục 8): ở chế độ đăng nhập, điểm vào có ``{incident_id}`` trên đường dẫn còn đòi
    sự vụ thuộc xã của tài khoản (đội trưởng: đội của mình). Ngoài phạm vi thì ``AUTH:TU_CHOI`` mang mã sự vụ và 403, kể cả
    khi vai do lớp dịch vụ xét (``"service"``). Sự vụ không tồn tại thì bỏ qua để điểm vào trả 404 như cũ.
    """
    if op not in PERMISSIONS:  # lỗi cấu hình: bắt lúc nạp mô-đun, không đợi tới lần gọi đầu tiên
        raise KeyError(f"thao tác chưa có trong PERMISSIONS: {op}")

    if read:

        def read_dependency(request: Request, center: CenterDep, actor: OptionalActorDep) -> Actor:
            if getattr(request.app.state, "auth", None) is None:
                return actor
            if actor is UNKNOWN_ACTOR:
                raise HTTPException(401, MSG_EXPIRED)
            with center.store.lock:
                center.check_role(op, actor, None, action_vi)
                center.check_scope(op, actor, request.path_params.get("incident_id"))
            return actor

        return read_dependency

    def dependency(request: Request, center: CenterDep, actor: ActorDep) -> Actor:
        incident_id = request.path_params.get("incident_id")
        with center.store.lock:
            if enforce == "here":
                center.check_role(op, actor, incident_id, action_vi)
            elif is_allowed(op, actor):
                # Phạm vi xét ở đây cho mọi điểm vào có sự vụ trên đường dẫn, kể cả khi vai do lớp dịch vụ xét: ngoài
                # phạm vi thì không được chạm vào sự vụ, dù luật nào xét trước (F26 FR-012). Sai vai vẫn để lớp dịch vụ.
                center.check_scope(op, actor, incident_id)
        return actor

    return dependency


RunnerDep = Annotated[ReplayRunner, Depends(get_runner)]
RehearsalDep = Annotated[Actor, Depends(get_rehearsal_operator)]
