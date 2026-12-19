"""Kiểm thử công cụ phân tích độ nhạy trọng số xếp mức (F11 T030, AC-F11-14)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from cuunan.domain.enums import (
    Channel,
    Hazard,
    LocationResolution,
    Priority,
    ResultSource,
    Vulnerable,
    WaterTrend,
)
from cuunan.domain.models import ExtractedRequest, Location
from cuunan.fusion import new_incident
from cuunan.triage.scoring import WEIGHTS
from cuunan.triage.sensitivity import (
    PERTURBATION_DELTAS,
    format_sensitivity_table,
    perturb_weight,
    run_sensitivity,
)

VN_TZ = timezone(timedelta(hours=7))
T0 = datetime(2025, 11, 19, 22, 0, tzinfo=VN_TZ)


def _incident(
    report_id: str,
    *,
    hazards: list[Hazard],
    vulnerable: list[Vulnerable] | None = None,
    water_trend: WaterTrend = WaterTrend.DANG_LEN,
    people_count: int = 4,
):
    req = ExtractedRequest(
        report_id=report_id,
        channel=Channel.ZALO,
        received_at=T0,
        hazards=hazards,
        vulnerable=vulnerable or [],
        water_trend=water_trend,
        people_count=people_count,
        location=Location(
            raw_text="Xã Hòa Thịnh",
            commune_code="22276",
            commune_name="Xã Hòa Thịnh",
            province_name="Tỉnh Đắk Lắk",
            lat=12.8896,
            lon=109.2570,
            resolution=LocationResolution.XA,
            confidence=0.6,
        ),
        extraction_confidence=0.9,
        source=ResultSource.RULES,
        model_version="rules+vi-norm-2026.12.11",
    )
    return new_incident(req)


def test_weight_perturbation_never_loses_p1():
    # Kiểm đổi từng trọng số ±10% và ±20% rồi chuẩn hóa: tổng luôn bằng 1
    for key in WEIGHTS:
        for delta in PERTURBATION_DELTAS:
            w = perturb_weight(WEIGHTS, key, delta)
            assert set(w) == set(WEIGHTS)
            assert sum(w.values()) == pytest.approx(1.0, abs=1e-9)
            assert all(v > 0 for v in w.values())

    incidents = [
        # Ca tính mạng sàn P1 (trẻ sơ sinh + nước dâng)
        _incident("inc-p1-newborn", hazards=[Hazard.NUOC_DANG], vulnerable=[Vulnerable.TRE_SO_SINH]),
        # Ca tính mạng sàn P1 (mắc kẹt + nước dâng + người già)
        _incident(
            "inc-p1-elderly",
            hazards=[Hazard.MAC_KET, Hazard.NUOC_DANG],
            vulnerable=[Vulnerable.NGUOI_GIA],
        ),
        # Ca P2 thông thường
        _incident(
            "inc-p2",
            hazards=[Hazard.NUOC_DANG],
            vulnerable=[Vulnerable.TRE_EM],
            water_trend=WaterTrend.DANG_LEN,
        ),
        # Ca P3 nhu yếu phẩm
        _incident(
            "inc-p3",
            hazards=[Hazard.THIEU_NHU_YEU_PHAM],
            vulnerable=[],
            water_trend=WaterTrend.DUNG,
            people_count=2,
        ),
    ]

    report = run_sensitivity(incidents, now=T0 + timedelta(minutes=30))
    # Phải có đủ: mốc chuẩn + 6 trọng số × 4 hướng (±10%, ±20%) + phương án ban đêm = 26 cấu hình
    assert len(report.rows) == 1 + len(WEIGHTS) * len(PERTURBATION_DELTAS) + 1
    for row in report.rows:
        assert sum(row.weights.values()) == pytest.approx(1.0, abs=1e-6)
        assert row.p1_lost == 0, f"cấu hình {row.name} làm mất P1!"

    table = format_sensitivity_table(report)
    assert "Mốc chuẩn" in table
    assert "+20%" in table
    assert "-20%" in table
    assert "Ban đêm" in table
    assert report.baseline_p1_ids == ("inc-p1-newborn", "inc-p1-elderly")
    assert all(p == Priority.P1 for p in report.baseline_priorities[:2])
