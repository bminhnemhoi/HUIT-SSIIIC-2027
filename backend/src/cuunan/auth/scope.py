"""Phạm vi của người dùng đăng nhập (F26 T022, T010; ``specs/026-auth-rbac/research.md`` R7).

- Cán bộ trực, chỉ huy và quản trị: sự vụ thuộc một trong các xã của tài khoản. Sự vụ chưa có mã xã (đang
  ``NEED_INFO``) hiện cho mọi người của địa bàn, vì chưa biết thuộc xã nào và không được để rơi khỏi hàng đợi (I6).
  Tin nêu một xã mà tọa độ ở xã khác (``Location.doubt_vi``) cũng vậy, cho tới khi người trực chốt vị trí.
- Đội trưởng: sự vụ giao cho đội mình, là đội chính hay đội hỗ trợ (F14 T027). Đội có thể được điều sang xã bên cạnh,
  nên với vai này phạm vi đội thay cho phạm vi xã.

Chỉ có ở chế độ đăng nhập. Ở chế độ demo danh tính là tiêu đề tự khai, nên không có phạm vi để xét.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from cuunan.domain.models import Incident

OUT_OF_SCOPE_VI = "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách"
OUT_OF_SCOPE_HOUSEHOLD_VI = "Hộ này không thuộc xã bạn phụ trách"
OUT_OF_SCOPE_ROUND_VI = "Vòng điểm danh này không thuộc xã bạn phụ trách"
OUT_OF_SCOPE_REPORT_VI = "Báo cáo này không thuộc xã bạn phụ trách"
OUT_OF_SCOPE_CELL_VI = "Ô này không thuộc xã bạn phụ trách"

# Mã lý do trong ``AUTH:TU_CHOI`` (F26 data-model mục 6), cùng kiểu với ``vai`` và ``pham_vi_doi`` của nút "Đã kiểm tra".
ScopeReason = Literal["pham_vi_xa", "pham_vi_doi"]


@dataclass(frozen=True, slots=True)
class UserScope:
    communes: frozenset[str]
    team_id: str | None = None  # chỉ đặt khi vai của phiên là đội trưởng

    def allows_commune(self, commune_code: str | None) -> bool:
        """Dữ liệu gắn với một xã (hộ trong sổ hộ F38): theo xã của tài khoản, cả với đội trưởng. Chưa rõ xã thì hiện."""
        return commune_code is None or commune_code in self.communes

    def refuses(self, incident: Incident) -> ScopeReason | None:
        """Lý do sự vụ nằm ngoài phạm vi, hoặc ``None`` khi người dùng được xem."""
        if self.team_id is not None:
            if incident.assigned_team_id == self.team_id or self.team_id in incident.support_team_ids:
                return None
            return "pham_vi_doi"
        location = incident.location
        if location.doubt_vi is not None or self.allows_commune(location.commune_code):
            return None
        return "pham_vi_xa"
