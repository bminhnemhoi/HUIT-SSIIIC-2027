"""Kiểm thử hiệu chuẩn tách dấu và tập dự đoán conformal cho F11 (T024, T025, AC-F11-12, AC-F11-13)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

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
from cuunan.triage.conformal import (
    CONFORMAL_RULE,
    ConformalThresholds,
    calibrate_split_conformal,
    evaluate_conformal,
    load_conformal_thresholds,
    split_by_incident,
)
from cuunan.triage.scoring import triage

VN_TZ = timezone(timedelta(hours=7))
T0 = datetime(2025, 11, 19, 22, 0, tzinfo=VN_TZ)


def _incident(
    report_id: str,
    *,
    hazards: list[Hazard],
    vulnerable: list[Vulnerable] | None = None,
    water_trend: WaterTrend = WaterTrend.DUNG,
    people_count: int = 3,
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
    inc = new_incident(req)
    inc.credibility = 0.7
    return inc


def test_multi_label_prediction_set_abstains(tmp_path):
    # Sự vụ biên gần θ2 = 40 không có luật tính mạng
    inc = _incident(
        "inc-border",
        hazards=[Hazard.NUOC_DANG],
        vulnerable=[Vulnerable.TRE_EM],
        water_trend=WaterTrend.DUNG,
        people_count=3,
    )
    # Không có tệp ngưỡng → giữ hành vi θ1, θ2
    assert load_conformal_thresholds(tmp_path / "missing.json") is None
    base = triage(inc, T0 + timedelta(minutes=20), abstain_below_confidence=0.55)
    assert base.category in {Priority.P2, Priority.P3}

    # Ngưỡng conformal đủ rộng quanh θ2 khiến tập dự đoán có cả P2 và P3 → CHO_NGUOI_DUYET với mã R_CONFORMAL_NHIEU_MUC
    wide = ConformalThresholds(
        version="conformal-test-1",
        alpha=0.05,
        theta1=65.0,
        theta2=40.0,
        std_u=10.0,
        q_hat=2.0,
        calibration_set="synthetic-test",
        calibrated_at="2026-12-19",
    )
    dec = triage(inc, T0 + timedelta(minutes=20), abstain_below_confidence=0.55, conformal=wide)
    assert dec.category == Priority.CHO_NGUOI_DUYET
    assert CONFORMAL_RULE in dec.rule_hits


def test_life_rule_precedes_conformal():
    """Sự vụ trúng luật tính mạng luôn giữ sàn P1 bất kể tập dự đoán conformal."""
    inc = _incident(
        "inc-p1",
        hazards=[Hazard.NUOC_DANG],
        vulnerable=[Vulnerable.TRE_SO_SINH],
        water_trend=WaterTrend.DANG_LEN,
        people_count=4,
    )
    wide = ConformalThresholds(
        version="conformal-test-1",
        alpha=0.05,
        theta1=65.0,
        theta2=40.0,
        std_u=10.0,
        q_hat=5.0,
        calibration_set="synthetic-test",
        calibrated_at="2026-12-19",
    )
    dec = triage(inc, T0 + timedelta(minutes=10), abstain_below_confidence=0.55, conformal=wide)
    assert dec.category == Priority.P1
    assert CONFORMAL_RULE not in dec.rule_hits


def test_calibration_split_is_disjoint_and_reports_handoff_rate():
    rows = [
        {
            "incident_id": f"INC-{i:02d}",
            "u": 25.0 + (i % 10) * 4.0,
            "gold": "P2" if (25.0 + (i % 10) * 4.0) >= 40.0 else "P3",
        }
        for i in range(40)
    ]
    cal, test = split_by_incident(rows, cal_ratio=0.5, seed=2026)
    cal_ids = {r["incident_id"] for r in cal}
    test_ids = {r["incident_id"] for r in test}
    assert cal_ids
    assert test_ids
    assert cal_ids.isdisjoint(test_ids)
    assert len(cal_ids) + len(test_ids) == 40

    thresholds = calibrate_split_conformal(cal, alpha=0.05, calibration_set="synthetic-40")
    assert thresholds.q_hat >= 0.0
    assert thresholds.std_u > 0.0

    report = evaluate_conformal(test, thresholds)
    assert report["n"] == len(test)
    assert 0.0 <= report["handoff_rate"] <= 1.0
    assert 0.0 <= report["accepted_error_rate"] <= 1.0
    assert len(report["handoff_ci_95"]) == 2
    assert report["handoff_ci_95"][0] <= report["handoff_rate"] <= report["handoff_ci_95"][1]
