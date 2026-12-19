"""Phân tích độ nhạy trọng số MCDA và phương án ban đêm (F11 T031, AC-F11-14).

Chạy thuần, không sửa ``WEIGHTS`` toàn cục và không gọi mạng:
- Đổi từng trọng số trong ``L, V, W, R, N, I`` theo ``-20%, -10%, +10%, +20%`` rồi chuẩn hóa về tổng bằng ``1.0``.
- Thêm phương án cộng yếu tố ban đêm (18:00–06:00 giờ địa phương) vào tiêu chí tính mạng ``L``.
- Khẳng định không sự vụ nào có sàn P1 bị mất mức P1 khi trọng số thay đổi.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from cuunan.domain.enums import Priority
from cuunan.domain.models import Incident
from cuunan.triage.scoring import (
    TRIAGE_THETA1_DEFAULT,
    TRIAGE_THETA2_DEFAULT,
    WEIGHTS,
    criteria,
    triage,
)

PERTURBATION_DELTAS: tuple[float, ...] = (-0.20, -0.10, 0.10, 0.20)
NIGHT_LIFE_BOOST = 0.10


@dataclass(frozen=True)
class SensitivityRow:
    name: str
    weights: dict[str, float]
    p1_count: int
    p1_lost: int
    changed_count: int
    p2_to_p3: int
    p3_to_p2: int
    abstained_count: int


@dataclass(frozen=True)
class SensitivityReport:
    total_incidents: int
    baseline_p1_ids: tuple[str, ...]
    baseline_priorities: tuple[Priority, ...]
    rows: tuple[SensitivityRow, ...]


def perturb_weight(base: Mapping[str, float], key: str, delta: float) -> dict[str, float]:
    """Đổi trọng số ``key`` theo tỷ lệ tương đối ``delta`` (ví dụ ±0.10, ±0.20) rồi chuẩn hóa tổng = 1."""
    if key not in base:
        raise KeyError(f"không có trọng số '{key}'")
    raw = {k: (v * (1.0 + delta) if k == key else v) for k, v in base.items()}
    total = sum(raw.values())
    if total <= 0:
        raise ValueError("tổng trọng số phải dương")
    return {k: v / total for k, v in raw.items()}


def _is_night(at: datetime) -> bool:
    return at.hour >= 18 or at.hour < 6


def _classify_with_weights(
    inc: Incident,
    now: datetime,
    weights: Mapping[str, float],
    *,
    abstain_below_confidence: float,
    theta1: float,
    theta2: float,
    night_boost: bool = False,
) -> Priority:
    base_decision = triage(
        inc,
        now,
        abstain_below_confidence=abstain_below_confidence,
        theta1=theta1,
        theta2=theta2,
    )
    # Luật tính mạng (sàn P1) và luật dừng/từ chối chạy TRƯỚC trọng số MCDA (ADR-0003, AG4).
    if base_decision.category == Priority.P1:
        return Priority.P1
    if any(
        r.startswith(("R_DO_TIN_CAY_", "R_CHI_DO_MO_HINH", "R_DA_AN_TOAN", "R_AN_TOAN_"))
        for r in base_decision.rule_hits
    ):
        return base_decision.category

    c = criteria(inc, now)
    if night_boost and _is_night(now):
        c = {**c, "L": min(1.0, c["L"] + NIGHT_LIFE_BOOST)}
    u = round(100.0 * sum(weights[k] * c[k] for k in weights), 1)
    if u >= theta1:
        return Priority.CHO_NGUOI_DUYET
    if u >= theta2:
        return Priority.P2
    return Priority.P3


def _incident_label(inc: Incident) -> str:
    return inc.requests[0].report_id if inc.requests else inc.incident_id


def run_sensitivity(
    incidents: Sequence[Incident],
    *,
    now: datetime,
    abstain_below_confidence: float = 0.55,
    theta1: float = TRIAGE_THETA1_DEFAULT,
    theta2: float = TRIAGE_THETA2_DEFAULT,
    base_weights: Mapping[str, float] = WEIGHTS,
) -> SensitivityReport:
    """Chạy phân tích độ nhạy trên danh sách sự vụ cho mốc chuẩn, 24 hướng đổi trọng số và phương án ban đêm."""
    baseline = [
        _classify_with_weights(
            inc,
            now,
            base_weights,
            abstain_below_confidence=abstain_below_confidence,
            theta1=theta1,
            theta2=theta2,
        )
        for inc in incidents
    ]
    baseline_p1_idx = {idx for idx, p in enumerate(baseline) if p == Priority.P1}
    baseline_p1_ids = tuple(_incident_label(incidents[idx]) for idx in sorted(baseline_p1_idx))

    configs: list[tuple[str, dict[str, float], bool]] = [("Mốc chuẩn", dict(base_weights), False)]
    for key in base_weights:
        for delta in PERTURBATION_DELTAS:
            sign = "+" if delta > 0 else ""
            configs.append(
                (f"{key} {sign}{round(delta * 100)}%", perturb_weight(base_weights, key, delta), False)
            )
    configs.append(("Ban đêm (+0.1 L)", dict(base_weights), True))

    rows: list[SensitivityRow] = []
    for name, w, night in configs:
        preds = [
            _classify_with_weights(
                inc,
                now,
                w,
                abstain_below_confidence=abstain_below_confidence,
                theta1=theta1,
                theta2=theta2,
                night_boost=night,
            )
            for inc in incidents
        ]
        p1_lost = sum(1 for idx in baseline_p1_idx if preds[idx] != Priority.P1)
        changed = sum(1 for b, p in zip(baseline, preds, strict=True) if b != p)
        p2_to_p3 = sum(
            1 for b, p in zip(baseline, preds, strict=True) if b == Priority.P2 and p == Priority.P3
        )
        p3_to_p2 = sum(
            1 for b, p in zip(baseline, preds, strict=True) if b == Priority.P3 and p == Priority.P2
        )
        rows.append(
            SensitivityRow(
                name=name,
                weights=w,
                p1_count=sum(1 for p in preds if p == Priority.P1),
                p1_lost=p1_lost,
                changed_count=changed,
                p2_to_p3=p2_to_p3,
                p3_to_p2=p3_to_p2,
                abstained_count=sum(1 for p in preds if p == Priority.CHO_NGUOI_DUYET),
            )
        )

    return SensitivityReport(
        total_incidents=len(incidents),
        baseline_p1_ids=baseline_p1_ids,
        baseline_priorities=tuple(baseline),
        rows=tuple(rows),
    )


def format_sensitivity_table(report: SensitivityReport) -> str:
    """Xuất bảng Markdown tóm tắt kết quả độ nhạy cho ``specs/011-triage-scoring/research.md`` (mục R-10)."""
    lines = [
        "| Cấu hình | P1 giữ | P1 mất | Tổng ca đổi mức | P2→P3 | P3→P2 | Chờ người |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in report.rows:
        lines.append(
            f"| {r.name} | {r.p1_count} | {r.p1_lost} | {r.changed_count} | "
            f"{r.p2_to_p3} | {r.p3_to_p2} | {r.abstained_count} |"
        )
    return "\n".join(lines) + "\n"
