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
# Cuối bảng là các dòng của spec F26 CHƯA áp dụng: dữ liệu cho T009 (điểm đọc), F19, F04; đọc bảng này không có nghĩa các
# điểm đó đã bị hạn chế. Thứ tự vai trong mỗi dòng theo thứ tự của enum `Role`.
PERMISSIONS: dict[str, Permission] = {
    p.op: p
    for p in (
        Permission("incident.read", _ALL, "xem sự vụ", "F26", "xa_minh"),  # doi_truong: chỉ đội mình (T010)
        # Duyệt sự vụ cần xem, đổi mức (hạ P1 và bác bỏ còn qua POL-001, POL-005), gọi lại người dân, ghim vị trí.
        Permission("incident.review", _DESK, "duyệt sự vụ", "F13", "xa_minh"),
        Permission("incident.split", _DESK, "tách một tin khỏi sự vụ", "F09", "xa_minh"),
        Permission("incident.merge", _DESK, "gộp tay hai sự vụ", "F09", "xa_minh"),
        # F13 đánh giá độc lập: chọn mức trước khi thấy đề xuất của máy; thống kê bất đồng chỉ ở dạng tổng hợp.
        Permission("blind.assess", _DESK, "đánh giá độc lập", "F13"),
        # Bật/tắt chế độ lúc đang chạy: chỉ người chỉ huy, vì đổi cái bàn trực thấy giữa buổi trực.
        Permission("blind.mode", (Role.CHI_HUY,), "bật/tắt đánh giá độc lập", "F13"),
        Permission("stats.disagreement", (Role.CHI_HUY, Role.QUAN_TRI), "xem thống kê bất đồng", "F13"),
        # F13 GĐ1: sửa số người, nhóm dễ tổn thương, loại nguy hiểm trên sự vụ (tin gốc không đổi).
        Permission("incident.edit_fields", _DESK, "sửa trường của sự vụ", "F13"),
        Permission("plan.propose", _DESK, "đề xuất phương án điều động", "F14", "xa_minh"),
        # Kiểm sau POL-004 trong ``CommandCenter.decide_plan`` (F26 T004).
        Permission("plan.decide", (Role.CHI_HUY,), "duyệt phương án điều động", "F14", "xa_minh"),
        # Đội bấm Nhận, Đã an toàn, Không tiếp cận được (ASSIGNED → EN_ROUTE → RESOLVED, hoặc BLOCKED).
        Permission(
            "team.update", (Role.CHI_HUY, Role.DOI_TRUONG), "cập nhật trạng thái đội", "F01", "doi_minh"
        ),
        # Cán bộ trực nhập cuộc gọi vào cổng tiếp nhận (F05 T041, AC-F05-20).
        Permission("intake.call", (Role.TRUC_XA,), "nhập cuộc gọi", "F05"),
        # Nút dừng tự động hóa (F13 US6): dừng là hướng an toàn nên cả cán bộ trực được bấm; bật lại qua luật
        # POL-024 (chỉ chỉ huy), không qua bảng này.
        Permission("automation.stop", _DESK, "dừng tự động hóa", "F13"),
        # F28 T073: hàng phản ánh của người có dữ liệu bị xử lý (Luật 91/2025/QH15 Điều 19 khoản 2 điểm d). Xem số để
        # gọi lại chỉ người chỉ huy, vì đó là số thật trong kho dữ liệu cá nhân (contracts/kenh-phan-anh.md mục 3).
        Permission("data_request.handle", _COMMANDER_ADMIN, "xử lý phản ánh về dữ liệu cá nhân", "F28"),
        Permission("data_request.contact", (Role.CHI_HUY,), "xem số để gọi lại người phản ánh", "F28"),
        # F20: giọng nói nhận ra được người nói. Quản trị xóa theo hạn lưu nhưng không nghe (contracts/voice-intake-api.md).
        Permission("voice.listen", _DESK, "nghe âm thanh gốc", "F20", "xa_minh"),
        Permission("voice.purge", (Role.QUAN_TRI,), "xóa âm thanh gốc", "F20", "xa_minh"),
        # F28: chạy thử và xóa dữ liệu quá hạn lưu trên toàn hệ thống (service/retention.py), cùng vai với xóa âm thanh.
        Permission("retention.run", (Role.QUAN_TRI,), "xóa dữ liệu theo hạn lưu", "F28"),
        # F12 GĐ1: sổ hộ có dữ liệu nhạy cảm (người già, khuyết tật, sống một mình) nên đọc cũng cần vai; đề nghị cử
        # người chỉ là đề nghị chờ chi_huy (giao nhiệm vụ thật còn qua POL-004).
        Permission("household.view", _DESK, "xem hàng rà soát hộ", "F12"),
        Permission("household.check_request", _DESK, "đề nghị cử người kiểm tra hộ", "F12"),
        # F38 AC-F38-15: đóng đợt của sổ hộ đưa mọi hộ về "chưa rõ" ở đợt mới, nên chỉ người chỉ huy
        Permission("household.episode_close", (Role.CHI_HUY,), "đóng đợt của sổ hộ", "F38"),
        # F38 US3: "đi kiểm tra" tạo sự vụ kiểm tra; sự vụ đó vẫn qua bộ quy tắc và cổng duyệt điều động của F14
        Permission("household.check", _DESK, "đi kiểm tra hộ", "F38"),
        Permission("household.link", _DESK, "gắn hoặc gỡ gắn sự vụ với hộ", "F38"),
        # F38 US8: ghi tình trạng hộ (một hộ hoặc danh sách ở điểm sơ tán); đội trưởng chỉ ghi qua thẻ của F15
        Permission("household.status", _DESK, "ghi tình trạng hộ", "F38"),
        # F38 T055: nút "Đã kiểm tra" từng nhà trên thẻ của F15; đội đúng nhiệm vụ do dịch vụ sổ hộ tự kiểm
        Permission("household.mark_checked", (Role.DOI_TRUONG,), "đánh dấu đã kiểm tra hộ", "F38"),
        # F40: sa bàn nước dâng. Xem là việc của bàn trực; đưa hộ của một mực mô phỏng vào hàng rà soát là quyết định huy động
        # người của xã nên chỉ người chỉ huy.
        Permission("sandbox.view", _DESK, "xem sa bàn nước dâng", "F40"),
        Permission("sandbox.watch", (Role.CHI_HUY,), "đưa hộ của sa bàn vào rà soát", "F40"),
        # F15 T007, T018: thẻ nhiệm vụ và số liên lạc. Đội trưởng chỉ với đội của mình; xem số còn đòi phiên đăng nhập,
        # vì ở chế độ demo đội là do người gọi tự khai (F15 research R1). Quản trị không cần số của người dân.
        Permission(
            "card.read",
            (Role.TRUC_XA, Role.CHI_HUY, Role.DOI_TRUONG),
            "xem thẻ nhiệm vụ của đội",
            "F15",
            "doi_minh",
        ),
        Permission(
            "card.contact",
            (Role.TRUC_XA, Role.CHI_HUY, Role.DOI_TRUONG),
            "xem số liên lạc trên thẻ nhiệm vụ",
            "F15",
            "doi_minh",
        ),
        # F32: cán bộ trực soạn và theo dõi đợt điểm danh; chỉ người chỉ huy duyệt, hủy, đóng (R-01 lớp 2, AC-F32-05)
        Permission("checkin.draft", _DESK, "soạn đợt điểm danh", "F32"),
        Permission("checkin.view", _DESK, "xem đợt điểm danh", "F32"),
        Permission("checkin.approve", (Role.CHI_HUY,), "duyệt đợt điểm danh", "F32"),
        Permission("checkin.cancel", (Role.CHI_HUY,), "hủy đợt điểm danh", "F32"),
        Permission("checkin.close", (Role.CHI_HUY,), "đóng đợt điểm danh", "F32"),
        Permission("checkin.simulator", _DESK, "bật bộ giả lập trả lời", "F32"),
        # F36: bàn trực xem trước và đề xuất gửi thẻ; duyệt là ``policy.decide`` (chỉ người chỉ huy), không có dòng riêng
        Permission("interop.send.propose", _DESK, "đề xuất gửi thẻ tới bàn 113 mô phỏng", "F36"),
        Permission("interop.simulator", _COMMANDER_ADMIN, "bật kiểu hỏng của bàn 113 mô phỏng", "F36"),
        # Xuất toàn bộ nhật ký quyết định (F02 T035, research.md D9). Bản ra ngoài còn cần chỉ huy ký qua POL-006.
        Permission("ledger.export", (Role.CHI_HUY, Role.QUAN_TRI), "xuất nhật ký quyết định", "F02"),
        # Leo thang và rút leo thang là quyết định của người chỉ huy (I4, bảng chuyển dòng 19 và 27); đóng sự vụ đã leo
        # thang khi người dân đã an toàn thì người nào của bàn trực, đội hay quản trị cũng làm được (dòng 26).
        Permission("incident.escalate", (Role.CHI_HUY,), "đề nghị cấp trên hỗ trợ", "F01", "xa_minh"),
        Permission("incident.return_to_queue", (Role.CHI_HUY,), "trả sự vụ về hàng chờ xã", "F01"),
        Permission("incident.recall", (Role.CHI_HUY,), "thu hồi lệnh giao đội", "F01", "xa_minh"),
        # Bàn trực ghi kết quả gọi một đội im lặng (F29 AC-F29-15): gọi được thì đội lại được đề xuất
        Permission("team.contact", _DESK, "ghi kết quả gọi đội", "F29"),
        Permission("incident.resolve", _ALL, "đóng sự vụ đã đề nghị cấp trên hỗ trợ", "F01"),
        # Hàng "Chờ người có thẩm quyền" (F18 T043, contracts/policy-api.md mục 3): mọi vai xem, chỉ chỉ huy quyết.
        # Thẻ chuyển giao cho 115, 114, 113, UBND xã (F14 FR-018): bàn trực xem gợi ý và bấm "Đã chuyển".
        Permission("incident.handover", _DESK, "chuyển giao sự vụ cho nơi tiếp nhận", "F14"),
        # Vùng chặn đường do người vẽ (F23 US4): thêm và gỡ; đội nhận tuyến qua thẻ nhiệm vụ, không vẽ.
        Permission("closure.edit", _DESK, "vẽ hoặc gỡ vùng chặn đường", "F23"),
        # Hình học tuyến của phương án (F23 T025): chỉ bàn trực; đội nhận tuyến qua thẻ nhiệm vụ sau khi duyệt.
        Permission("routes.view", _DESK, "xem tuyến của phương án điều động", "F23"),
        # Gợi ý địa chỉ và tọa độ địa điểm từ Goong (#16, ADR-0009): tốn hạn mức và gửi truy vấn ra ngoài nên chỉ bàn
        # trực; thiếu vai thì API trả gợi ý cục bộ, không 403 (ô địa chỉ không bao giờ bị chặn).
        Permission("geo.live", _DESK, "tìm địa chỉ trực tuyến (Goong)", "F08"),
        # Hàng "Cần người xem" (F03 contracts/needs-review-api.md): quản trị xem được, chạy lại là việc của bàn trực.
        Permission("needs_review.read", _NO_TEAM, "xem hàng cần người xem", "F03"),
        Permission("needs_review.rerun", _DESK, "chạy lại một tin cần người xem", "F03"),
        Permission("callback_queue.view", _DESK, "xem danh sách cần gọi lại", "F10"),
        Permission("policy.decide", (Role.CHI_HUY,), "duyệt hành động chờ người có thẩm quyền", "F18"),
        # Báo cáo nhanh (F17 T033, contracts/report-api.md): bàn trực và quản trị lập, xem, tải bản nội bộ; chỉ chỉ huy
        # duyệt. Tải ra ngoài còn qua POL-006: chỉ chỉ huy, và chỉ bản đã duyệt khớp dấu vết.
        Permission("report.draft", (*_DESK, Role.QUAN_TRI), "lập báo cáo nhanh", "F17", "xa_minh"),
        Permission("report.view", (*_DESK, Role.QUAN_TRI), "xem và tải báo cáo nhanh", "F17"),
        Permission("report.approve", (Role.CHI_HUY,), "duyệt báo cáo gửi ra ngoài", "F17"),
        # Các dòng của spec F26 CHƯA áp dụng ở máy chủ (chờ T009 và các tính năng liên quan). ``ledger.verify_export`` và
        # ``report.release`` là tên trong spec; việc kiểm thật hôm nay đi qua ``ledger.export`` và ``report.approve``.
        Permission("ledger.read", _NO_TEAM, "xem nhật ký", "F02"),
        Permission("outbox.read", _NO_TEAM, "xem hộp thư đi", "F26"),
        Permission("ledger.verify_export", _COMMANDER_ADMIN, "kiểm chứng hoặc xuất nhật ký", "F02"),
        Permission("report.release", (Role.CHI_HUY,), "phát hành báo cáo", "F17", "xa_minh"),
        Permission("mode.lower", _NO_TEAM, "hạ chế độ vận hành", "F19"),
        Permission("mode.raise", _COMMANDER_ADMIN, "nâng chế độ vận hành", "F19"),
        # Chỉ huy và quản trị: quyết định của Vai A ngày 16/12/2026 (F04 AC-F04-23); ``REHEARSAL_ROLES`` đọc dòng này.
        Permission("replay.control", _COMMANDER_ADMIN, "điều khiển phát lại", "F04"),
        Permission("team.read", _ALL, "xem đội", "F26", "xa_minh"),
        Permission("review.read", _ALL, "xem hàng chờ duyệt", "F26", "xa_minh"),
        Permission("plan.read", _ALL, "xem phương án điều động", "F26", "xa_minh"),
        Permission("replay.read", _ALL, "xem trạng thái phát lại", "F26", "xa_minh"),
        Permission("events.read", _ALL, "nghe luồng sự kiện", "F26", "xa_minh"),
        # T009 (19/12/2026): trạng thái chung của bàn trực (chế độ, tự động hóa, danh mục xã, vùng chặn, trạng thái bản đồ)
        Permission("console.read", _ALL, "xem trạng thái bàn trực", "F26", "tat_ca"),
    )
}


class RoleDeniedError(PermissionError):
    """Người gọi không có vai được phép; API trả 403 với ``{"detail", "op"}``."""

    def __init__(self, op: str, message: str) -> None:
        super().__init__(message)
        self.op = op


class ScopeDeniedError(RoleDeniedError):
    """Đúng vai nhưng sự vụ ngoài xã hoặc đội của người dùng (F26 T022, T010); API trả 403 như sai vai."""


def is_allowed(op: str, actor: Actor) -> bool:
    """Chỉ con người có vai trong dòng của thao tác; hệ thống, mô hình và người không có vai đều không."""
    return actor.kind == ActorKind.HUMAN and actor.role in PERMISSIONS[op].roles


def denial_message(op: str, action_vi: str | None = None) -> str:
    perm = PERMISSIONS[op]
    roles = " hoặc ".join(ROLE_VI[r] for r in perm.roles)
    return f"Cần vai {roles} để {action_vi or perm.label_vi}"
