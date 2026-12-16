"""Bảng quyền "vai trò × thao tác" ở máy chủ (F26, ``specs/026-auth-rbac/data-model.md`` mục 1).

Đây là lớp kiểm VAI, đặt cạnh lá chắn chính sách chứ không thay nó: cổng chính sách xét nội dung hành động (hạ P1,
bác bỏ, giao đội...), bảng này xét người gọi có vai được làm thao tác đó không. GĐ0 chỉ có các dòng của bàn trực mà
F13 và ma trận của F26 cho ``truc_xa`` và ``chi_huy``, và dòng ``team.update`` (``chi_huy``, ``doi_truong``) của nút
cập nhật trạng thái đội; GĐ1 (F26 T003) đưa cả ma trận vào đây cùng phụ thuộc ``require(op)`` và phạm vi xã (với
``doi_truong`` là đội của mình).

Danh tính GĐ0 là header tự khai (``api/deps.py``), nên bảng này không chặn được người cố ý khai vai khác. Nó giữ máy
chủ đúng ma trận để giao diện ẩn nút không phải là lớp duy nhất (PR #49), và để GĐ1 chỉ phải đổi nguồn danh tính.

Lần từ chối ghi một dòng ``AUTH:TU_CHOI`` (F26 data-model mục 6) do ``CommandCenter`` ghi, rồi API trả 403 kèm
thông báo "Cần vai … để …" và mã thao tác (``contracts/auth-api.md``).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from cuunan.domain.enums import ActorKind, Role
from cuunan.domain.state_machine import Actor

DENIAL_ACTION = "AUTH:TU_CHOI"

# Tên vai trên giao diện (web/src/lib/identity.ts), dùng trong thông báo từ chối.
ROLE_VI: dict[Role, str] = {
    Role.TRUC_XA: "Cán bộ trực xã",
    Role.CHI_HUY: "Người chỉ huy",
    Role.DOI_TRUONG: "Đội trưởng",
    Role.QUAN_TRI: "Quản trị",
}


# Phạm vi của một dòng quyền (data-model mục 1): ``doi_minh`` chỉ áp cho ``doi_truong`` (đội của mình), ``xa_minh`` áp cho mọi vai
# khi đăng nhập thật (T016, T022). Ở chế độ demo chưa có xã hay đội của người dùng, nên phạm vi mới là dữ liệu mô tả.
Scope = Literal["tat_ca", "doi_minh", "xa_minh"]


@dataclass(frozen=True, slots=True)
class Permission:
    op: str
    roles: tuple[Role, ...]  # thứ tự cố định để thông báo và nhật ký ổn định
    label_vi: str
    spec: str
    scope: Scope = "tat_ca"


_DESK = (Role.TRUC_XA, Role.CHI_HUY)
_ALL = (Role.TRUC_XA, Role.CHI_HUY, Role.DOI_TRUONG, Role.QUAN_TRI)
_NO_TEAM = (Role.TRUC_XA, Role.CHI_HUY, Role.QUAN_TRI)
_COMMANDER_ADMIN = (Role.CHI_HUY, Role.QUAN_TRI)

# Các dòng theo `specs/026-auth-rbac/data-model.md` mục 1. Hai chỗ lệch có chủ ý so với spec: `roles` là tuple (thứ tự cố định cho
# thông báo) chứ không phải frozenset, và `scope` là một giá trị cho cả dòng; riêng `incident.read` và các dòng "như incident.read"
# thì `doi_truong` bị giới hạn theo ĐỘI (T010), phần đó do bộ lọc của T010 làm, không nằm ở trường này.
# CHƯA ÁP DỤNG: chỉ `incident.review`, `plan.propose`, `plan.decide`, `team.update` được kiểm ở máy chủ hôm nay. Các dòng còn lại là
# dữ liệu cho T009 (điểm đọc), F17, F19, F04; đọc bảng này không có nghĩa các điểm đó đã bị hạn chế.
# Thứ tự vai trong mỗi dòng theo thứ tự của enum `Role`. Thứ tự vai trong mỗi dòng theo thứ tự của enum `Role`.
PERMISSIONS: dict[str, Permission] = {
    p.op: p
    for p in (
        Permission("incident.read", _ALL, "xem sự vụ", "F26", "xa_minh"),  # doi_truong: chỉ đội mình (T010)
        # Duyệt sự vụ cần xem, đổi mức (hạ P1 và bác bỏ còn qua POL-001, POL-005), gọi lại người dân, ghim vị trí.
        Permission("incident.review", _DESK, "duyệt sự vụ", "F13", "xa_minh"),
        Permission("incident.escalate", (Role.CHI_HUY,), "nâng mức khẩn cấp của sự vụ", "F01", "xa_minh"),
        Permission("plan.propose", _DESK, "đề xuất phương án điều động", "F14", "xa_minh"),
        Permission("plan.decide", (Role.CHI_HUY,), "duyệt phương án điều động", "F14", "xa_minh"),
        # Đội bấm Nhận, Đã an toàn, Không tiếp cận được (ASSIGNED → EN_ROUTE → RESOLVED, hoặc BLOCKED).
        Permission(
            "team.update", (Role.CHI_HUY, Role.DOI_TRUONG), "cập nhật trạng thái đội", "F01", "doi_minh"
        ),
        Permission("ledger.read", _NO_TEAM, "xem nhật ký", "F02"),
        Permission("outbox.read", _NO_TEAM, "xem hộp thư đi", "F26"),
        Permission("ledger.verify_export", _COMMANDER_ADMIN, "kiểm chứng hoặc xuất nhật ký", "F02"),
        Permission("report.draft", _NO_TEAM, "tạo nháp báo cáo", "F17", "xa_minh"),
        Permission("report.release", (Role.CHI_HUY,), "phát hành báo cáo", "F17", "xa_minh"),
        Permission("mode.lower", _NO_TEAM, "hạ chế độ vận hành", "F19"),
        Permission("mode.raise", _COMMANDER_ADMIN, "nâng chế độ vận hành", "F19"),
        Permission("replay.control", (Role.QUAN_TRI,), "điều khiển phát lại", "F04"),
        Permission("team.read", _ALL, "xem đội", "F26", "xa_minh"),
        Permission("review.read", _ALL, "xem hàng chờ duyệt", "F26", "xa_minh"),
        Permission("plan.read", _ALL, "xem phương án điều động", "F26", "xa_minh"),
        Permission("replay.read", _ALL, "xem trạng thái phát lại", "F26", "xa_minh"),
        Permission("events.read", _ALL, "nghe luồng sự kiện", "F26", "xa_minh"),
    )
}


class RoleDeniedError(PermissionError):
    """Người gọi không có vai được phép; API trả 403 với ``{"detail", "op"}``."""

    def __init__(self, op: str, message: str) -> None:
        super().__init__(message)
        self.op = op


def is_allowed(op: str, actor: Actor) -> bool:
    """Chỉ con người có vai trong dòng của thao tác; hệ thống, mô hình và người không có vai đều không."""
    return actor.kind == ActorKind.HUMAN and actor.role in PERMISSIONS[op].roles


def denial_message(op: str, action_vi: str | None = None) -> str:
    perm = PERMISSIONS[op]
    roles = " hoặc ".join(ROLE_VI[r] for r in perm.roles)
    return f"Cần vai {roles} để {action_vi or perm.label_vi}"
