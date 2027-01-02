"""Hiệu chuẩn tách dấu (split conformal) bằng thư viện chuẩn cho nhánh từ chối của F11 (T027, AC-F11-12, AC-F11-13).

Chỉ áp dụng cho sự vụ không trúng luật tính mạng (ranh giới P2/P3 quanh θ2). Không thêm phụ thuộc ngoài.
"""

from __future__ import annotations

import json
import logging
import math
import random
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

from pydantic import Field

from cuunan.domain.enums import Priority
from cuunan.domain.models import Strict

log = logging.getLogger(__name__)

CONFORMAL_RULE = "R_CONFORMAL_NHIEU_MUC"
CONFORMAL_LABELS: tuple[Priority, ...] = (Priority.P2, Priority.P3)
Z95 = 1.959964


class ConformalThresholds(Strict):
    """Ngưỡng hiệu chuẩn tách dấu có phiên bản (lưu ở ``data/reference/conformal_thresholds.json``)."""

    version: str = Field(min_length=1)
    alpha: float = Field(gt=0.0, lt=1.0)
    theta1: float = Field(gt=0.0, le=100.0)
    theta2: float = Field(ge=0.0, lt=100.0)
    std_u: float = Field(gt=0.0)
    q_hat: float = Field(ge=0.0)
    calibration_set: str = Field(min_length=1)
    calibrated_at: str = Field(min_length=1)


def nonconformity_score(u: float, label: Priority, *, theta1: float, theta2: float, std_u: float) -> float:
    """Khoảng cách từ điểm ``u`` tới dải điểm của mức ``label``, chuẩn hóa theo ``std_u`` (research R-09)."""
    scale = max(std_u, 1e-6)
    if label == Priority.P2:
        if theta2 <= u < theta1:
            dist = 0.0
        elif u < theta2:
            dist = theta2 - u
        else:
            dist = u - theta1
    elif label == Priority.P3:
        dist = 0.0 if u < theta2 else u - theta2
    else:
        raise ValueError(f"conformal chỉ áp cho P2/P3, nhận {label}")
    return dist / scale


def prediction_set(u: float, thresholds: ConformalThresholds) -> list[Priority]:
    """Tập các mức có điểm không phù hợp ≤ ``q_hat``; từ hai mức trở lên → chuyển người duyệt."""
    out: list[Priority] = []
    for label in CONFORMAL_LABELS:
        score = nonconformity_score(
            u,
            label,
            theta1=thresholds.theta1,
            theta2=thresholds.theta2,
            std_u=thresholds.std_u,
        )
        if score <= thresholds.q_hat + 1e-12:
            out.append(label)
    return out


def split_by_incident(
    rows: Sequence[Mapping[str, Any]], *, cal_ratio: float = 0.5, seed: int = 2026
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    """Tách tập hiệu chuẩn và tập kiểm thử theo ``incident_id`` sao cho hai phần không chung sự vụ nào."""
    incident_ids = sorted({str(r["incident_id"]) for r in rows})
    rng = random.Random(seed)  # noqa: S311 - tách tập hiệu chuẩn tất định theo hạt giống
    shuffled = list(incident_ids)
    rng.shuffle(shuffled)
    cut = max(1, min(len(shuffled) - 1, round(len(shuffled) * cal_ratio)))
    cal_ids = set(shuffled[:cut])
    cal = [r for r in rows if str(r["incident_id"]) in cal_ids]
    test = [r for r in rows if str(r["incident_id"]) not in cal_ids]
    return cal, test


def _wilson_ci(hits: int, n: int) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = hits / n
    z2 = Z95 * Z95
    denom = 1.0 + z2 / n
    center = (p + z2 / (2.0 * n)) / denom
    half = (Z95 * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)) / denom
    return (round(max(0.0, center - half), 4), round(min(1.0, center + half), 4))


def calibrate_split_conformal(
    cal_rows: Sequence[Mapping[str, Any]],
    *,
    alpha: float = 0.05,
    theta1: float = 65.0,
    theta2: float = 40.0,
    calibration_set: str = "S2-cal",
    version: str | None = None,
) -> ConformalThresholds:
    """Tính phân vị bảo toàn ``ceil((n + 1) * (1 - alpha)) / n`` trên tập hiệu chuẩn (chỉ P2/P3)."""
    filtered = [
        (float(r["u"]), Priority(str(r["gold"]).upper()))
        for r in cal_rows
        if str(r.get("gold", "")).upper() in {"P2", "P3"}
    ]
    if not filtered:
        raise ValueError("tập hiệu chuẩn không có sự vụ P2/P3 nào")
    us = [u for u, _ in filtered]
    mean_u = sum(us) / len(us)
    var_u = sum((u - mean_u) ** 2 for u in us) / len(us)
    std_u = math.sqrt(var_u) if var_u > 0 else 1.0

    scores = sorted(
        nonconformity_score(u, label, theta1=theta1, theta2=theta2, std_u=std_u) for u, label in filtered
    )
    n = len(scores)
    rank = min(n, max(1, math.ceil((n + 1) * (1.0 - alpha))))
    q_hat = round(scores[rank - 1], 6)
    today = date.today().isoformat()
    return ConformalThresholds(
        version=version or f"conformal-{today}",
        alpha=alpha,
        theta1=theta1,
        theta2=theta2,
        std_u=round(std_u, 6),
        q_hat=q_hat,
        calibration_set=calibration_set,
        calibrated_at=today,
    )


def evaluate_conformal(
    test_rows: Sequence[Mapping[str, Any]], thresholds: ConformalThresholds
) -> dict[str, Any]:
    """Đánh giá tỷ lệ chuyển cho người và tỷ lệ sai trong phần tự chấp nhận kèm cỡ mẫu và khoảng tin cậy 95%."""
    filtered = [
        (float(r["u"]), Priority(str(r["gold"]).upper()))
        for r in test_rows
        if str(r.get("gold", "")).upper() in {"P2", "P3"}
    ]
    n = len(filtered)
    if n == 0:
        return {
            "n": 0,
            "handoff_count": 0,
            "handoff_rate": 0.0,
            "handoff_ci_95": (0.0, 1.0),
            "accepted_count": 0,
            "accepted_error_rate": 0.0,
            "accepted_error_ci_95": (0.0, 1.0),
        }

    handoff = 0
    accepted = 0
    accepted_errors = 0
    for u, gold in filtered:
        pset = prediction_set(u, thresholds)
        if len(pset) != 1:
            handoff += 1
        else:
            accepted += 1
            if pset[0] != gold:
                accepted_errors += 1

    handoff_rate = round(handoff / n, 4)
    err_rate = round(accepted_errors / accepted, 4) if accepted else 0.0
    return {
        "n": n,
        "handoff_count": handoff,
        "handoff_rate": handoff_rate,
        "handoff_ci_95": _wilson_ci(handoff, n),
        "accepted_count": accepted,
        "accepted_error_rate": err_rate,
        "accepted_error_ci_95": _wilson_ci(accepted_errors, accepted),
    }


def load_conformal_thresholds(path: Path) -> ConformalThresholds | None:
    """Đọc tệp ngưỡng hiệu chuẩn JSON; trả ``None`` nếu thiếu tệp để giữ θ1, θ2 mặc định."""
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return ConformalThresholds.model_validate(data)


def usable_conformal_thresholds(path: Path, *, theta1: float, theta2: float) -> ConformalThresholds | None:
    """Ngưỡng cho lõi điều phối (T028): ``None`` khi thiếu tệp, tệp hỏng, hoặc tệp hiệu chuẩn cho θ khác θ đang chạy.

    ``q_hat`` chỉ có nghĩa với đúng cặp θ lúc hiệu chuẩn. Không dùng được thì chấm bằng θ1, θ2 như khi chưa có tính năng,
    không chặn tin nào; lý do ghi vào log để người vận hành biết.
    """
    try:
        loaded = load_conformal_thresholds(path)
    except (OSError, ValueError) as exc:  # JSON hỏng và ValidationError đều là ValueError
        log.warning("bỏ qua ngưỡng hiệu chuẩn %s: %s", path.name, type(exc).__name__)
        return None
    if loaded is not None and (loaded.theta1, loaded.theta2) != (theta1, theta2):
        log.warning(
            "bỏ qua ngưỡng hiệu chuẩn %s: tính cho θ1=%g, θ2=%g, đang chạy θ1=%g, θ2=%g",
            loaded.version,
            loaded.theta1,
            loaded.theta2,
            theta1,
            theta2,
        )
        return None
    return loaded
