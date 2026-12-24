"""F33: mỗi xã một hàng số đếm sự vụ đang mở, kèm hàng "chưa rõ xã" và hàng tổng. Chỉ đọc.

Từng hàng đi qua ``sitrep_numbers`` của báo cáo nhanh, nên bản tổng quan và báo cáo nhanh không thể đếm khác nhau. Dấu quá
tải theo F33 research R-05; bản này tính lại ở mỗi lần đọc, chưa có ngưỡng thả 5 phút và bản ghi nhật ký (T027, T033).

Số đếm là của MỘT bàn trực. Chưa có đồng bộ hai chiều giữa các xã (F34) nên dữ liệu tự nói điều đó ở ``source_vi``.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime

from cuunan.domain.enums import Priority
from cuunan.domain.models import Incident
from cuunan.province.models import CommuneCounts, OverloadRule, OverloadStatus, ProvinceOverview
from cuunan.reports.sitrep import sitrep_numbers

OVERLOAD_MIN_P1 = 3  # [Mục tiêu] F33 research R-05
OVERLOAD_MIN_RATIO = 0.5  # [Mục tiêu]
OVERLOAD_RULE = OverloadRule(
    min_p1_unassigned=OVERLOAD_MIN_P1,
    min_ratio=OVERLOAD_MIN_RATIO,
    text_vi=(
        f"Quá tải khi có từ {OVERLOAD_MIN_P1} ca P1 chưa có đội và số đó chiếm từ {OVERLOAD_MIN_RATIO:.0%} số ca P1 đang mở. "
        "[Mục tiêu]: ngưỡng tạm, chưa kiểm bằng số liệu thật."
    ),
)
SOURCE_VI = (
    "Số đếm của một bàn trực đang chạy, chia theo xã của sự vụ. Đây không phải số do từng xã gửi về; "
    "chưa có đồng bộ giữa các xã."
)
SIMULATED_VI = "Dữ liệu tổng hợp hoặc phát lại để diễn tập, không phải sự vụ thật."
UNKNOWN_VI = "Chưa rõ xã"
TOTAL_VI = "Tổng"


def overload_status(p1_unassigned: int, p1_open: int) -> OverloadStatus:
    ratio = p1_unassigned / p1_open if p1_open else 0.0
    overloaded = p1_unassigned >= OVERLOAD_MIN_P1 and ratio >= OVERLOAD_MIN_RATIO
    said = (
        f"{p1_unassigned} trên {p1_open} ca P1 đang mở chưa có đội" if p1_open else "không có ca P1 đang mở"
    )
    return OverloadStatus(
        overloaded=overloaded,
        p1_unassigned=p1_unassigned,
        p1_open=p1_open,
        ratio=round(ratio, 2),
        text_vi=f"{'Quá tải' if overloaded else 'Chưa tới ngưỡng quá tải'}: {said}",
    )


def build_overview(
    incidents: Iterable[Incident],
    names: Mapping[str, str],
    *,
    own: Iterable[str] | None,
    hidden: Callable[[Incident], bool],
    now: datetime,
    area_vi: str,
    simulated: bool,
) -> ProvinceOverview:
    """(Dưới khóa kho) ``incidents``: đã lọc theo phạm vi người xem. ``names``: tên các xã của địa bàn. ``own``: các xã của tài
    khoản, ``None`` khi không có phạm vi. ``hidden``: ca phải che mức với người xem.

    Tài khoản theo xã còn thấy sự vụ có vị trí mâu thuẫn, mà xã của nó có thể là xã khác. Ca đó vào hàng "chưa rõ xã", để
    không hàng nào nêu tên một xã ngoài phạm vi."""
    codes = list(names) if own is None else sorted(set(own))
    groups: dict[str | None, list[Incident]] = defaultdict(list)
    shown = {code: names.get(code, f"Xã mã {code}") for code in codes}
    for inc in incidents:
        code = inc.location.commune_code
        if own is not None and code not in shown:
            code = None
        elif code is not None and code not in shown:  # điểm ở tỉnh khác: vẫn phải có hàng, không được rơi
            shown[code] = inc.location.commune_name or f"Xã mã {code}"
        groups[code].append(inc)

    def row(code: str | None, name: str, group: list[Incident]) -> CommuneCounts:
        rated = sitrep_numbers([i for i in group if not hidden(i)], [], now)
        level_hidden = sitrep_numbers([i for i in group if hidden(i)], [], now)["incidents_open"]
        by_priority = {p: rated["by_priority"].get(p.value, 0) for p in Priority}
        return CommuneCounts(
            commune_code=code,
            commune_name=name,
            open=rated["incidents_open"] + level_hidden,
            by_priority=by_priority,
            not_rated=rated["incidents_open"] - sum(by_priority.values()),
            level_hidden=level_hidden,
            p1_unassigned=rated["p1_unassigned"],
            p1_escalated=rated["p1_escalated"],
            overload=overload_status(rated["p1_unassigned"], by_priority[Priority.P1]) if code else None,
        )

    rows = [row(code, name, groups[code]) for code, name in shown.items()]
    rows.sort(
        key=lambda r: (
            not (r.overload and r.overload.overloaded),
            -r.p1_unassigned,
            -r.by_priority[Priority.P1],
            -r.open,
            r.commune_code or "",
        )
    )
    return ProvinceOverview(
        at=now,
        area_vi=area_vi,
        source_vi=SOURCE_VI,
        simulated=simulated,
        simulated_vi=SIMULATED_VI if simulated else None,
        overload_rule=OVERLOAD_RULE,
        communes=rows,
        unknown=row(None, UNKNOWN_VI, groups[None]),
        totals=row(None, TOTAL_VI, [i for g in groups.values() for i in g]),
    )
