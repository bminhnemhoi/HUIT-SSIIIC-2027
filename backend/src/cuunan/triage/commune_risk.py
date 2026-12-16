"""Điểm nguy cơ theo xã cho bộ chấm (F22 GĐ1, contracts/commune-risk-function.md mục 2, 3).

Hàm thuần, tất định. Lớp minh họa không bao giờ cho điểm. Điểm chỉ thay tiêu chí "nguy cơ xấu đi" (R) khi lớn hơn R
theo xu hướng nước trong tin; không đổi luật tính mạng, độ tin cậy hay bằng chứng (``scoring.triage``).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from typing import Literal

from cuunan.domain.enums import IncidentState as S
from cuunan.domain.models import CommuneRiskScore, CommuneRiskSnapshot, Incident

# Như tập "đang mở" của báo cáo nhanh (reports/sitrep.py): mọi trạng thái trừ đã xong và đã bác bỏ
_CLOSED = frozenset({S.RESOLVED, S.REJECTED})
# Nguồn của R trong bản ghi TRIAGE (data-model mục 6)
RSource = Literal["diem_xa", "xu_huong_nuoc", "ngoai_thoi_han", "chua_ro_xa", "chua_co_du_lieu", "tat"]


def count_open(incidents: Iterable[Incident], commune_code: str) -> int:
    """Số sự vụ đang mở của xã; bỏ sự vụ chỉ gồm tin chia sẻ lại (một đợt chia sẻ không làm tăng n, AC-F22-09)."""
    return sum(
        1
        for i in incidents
        if i.location.commune_code == commune_code
        and i.state not in _CLOSED
        and not (i.requests and all(r.is_reshare for r in i.requests))
    )


def score_for(
    snapshot: CommuneRiskSnapshot, commune_code: str, n: int, now: datetime
) -> CommuneRiskScore | None:
    """``None`` khi lớp là minh họa, xã không có trong lớp hoặc dòng là "chưa có dữ liệu" (không phải 0)."""
    if snapshot.kind != "da_tinh":
        return None
    entry = next((e for e in snapshot.entries if e.commune_code == commune_code), None)
    if entry is None or entry.no_data or entry.p is None or entry.e is None or entry.p_kind is None:
        return None
    raw = entry.p * entry.e * (1 + n)
    return CommuneRiskScore(
        commune_code=commune_code,
        p=entry.p,
        p_kind=entry.p_kind,
        e=entry.e,
        n=n,
        raw=raw,
        score=min(1.0, raw),
        capped=raw > 1.0,
        snapshot_version=snapshot.version,
        data_time=snapshot.data_time,
        in_validity=snapshot.valid_from <= now <= snapshot.valid_to,
        computed_at=now,
    )


def worsening_with_risk(trend_r: float, risk: CommuneRiskScore | None) -> tuple[float, RSource | None]:
    """R dùng để chấm và nguồn của nó. ``None`` cho nguồn khi không có điểm xã (bên gọi tự ghi lý do)."""
    if risk is None:
        return trend_r, None
    if not risk.in_validity:
        return trend_r, "ngoai_thoi_han"
    if risk.score > trend_r:
        return risk.score, "diem_xa"
    return trend_r, "xu_huong_nuoc"
