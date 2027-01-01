"""Kiểm thử hiệu chuẩn tách dấu và tập dự đoán conformal cho F11 (T024, T025, AC-F11-12, AC-F11-13)."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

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
from cuunan.service import CommandCenter
from cuunan.triage.conformal import (
    CONFORMAL_RULE,
    ConformalThresholds,
    calibrate_split_conformal,
    evaluate_conformal,
    load_conformal_thresholds,
    split_by_incident,
)
from cuunan.triage.scoring import TRIAGE_THETA1_DEFAULT, TRIAGE_THETA2_DEFAULT, triage

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from eval import conformal_report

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


# --- T028: ngưỡng hiệu chuẩn nối vào bộ điều phối ------------------------------------------------------------------
BORDER_TEXT = "Nhà em 3 người ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, nước vào nhà 4 tấc"


def _center(settings, tmp_path, content: str | None):
    if content is not None:
        (tmp_path / "conformal_thresholds.json").write_text(content, encoding="utf-8")
    s = settings.model_copy(update={"area_reference_dir": tmp_path})
    return CommandCenter(s, use_configured_client=False, clock=lambda: T0)


def _thresholds(**update) -> str:
    """Dải rất rộng: mọi điểm U dưới θ1 đều ra hai mức. Giá trị giả định, chỉ để thử đường nối."""
    base = {
        "version": "conformal-thu",
        "alpha": 0.1,
        "theta1": TRIAGE_THETA1_DEFAULT,
        "theta2": TRIAGE_THETA2_DEFAULT,
        "std_u": 10.0,
        "q_hat": 10.0,
        "calibration_set": "giả định",
        "calibrated_at": "2026-12-23",
    }
    return json.dumps({**base, **update})


def _last_triage(center):
    return [e for e in center.ledger if e.action == "TRIAGE"][-1].payload


def test_center_uses_calibrated_thresholds_when_the_file_exists(settings, tmp_path):
    center = _center(settings, tmp_path, _thresholds())
    result = center.ingest(BORDER_TEXT, Channel.ZALO, T0, phone="0900000411")
    decision = center.incident(result.incident_id).triage
    assert decision.category == Priority.CHO_NGUOI_DUYET
    assert CONFORMAL_RULE in decision.rule_hits
    assert center.conformal_version == "conformal-thu"
    assert _last_triage(center)["conformal_version"] == "conformal-thu"


def test_life_rule_still_wins_in_the_center(settings, tmp_path):
    center = _center(settings, tmp_path, _thresholds())
    text = "Cứu với, bà 85 tuổi nằm liệt, nước ngập tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa"
    result = center.ingest(text, Channel.ZALO, T0, phone="0900000412")
    assert center.incident(result.incident_id).triage.category == Priority.P1


@pytest.mark.parametrize(
    "content",
    [None, "{hỏng", json.dumps({"version": "thieu-truong"}), _thresholds(theta2=30.0)],
    ids=["thieu-tep", "tep-hong", "thieu-truong", "lech-nguong-dang-chay"],
)
def test_unusable_thresholds_keep_theta(settings, tmp_path, content):
    """Không có ngưỡng dùng được thì chấm y như khi chưa có tính năng, không chặn tin."""
    center = _center(settings, tmp_path, content)
    result = center.ingest(BORDER_TEXT, Channel.ZALO, T0, phone="0900000413")
    decision = center.incident(result.incident_id).triage
    assert decision.category in {Priority.P2, Priority.P3}
    assert center.conformal_version is None
    assert "conformal_version" not in _last_triage(center)


# ---- lệnh báo cáo eval/conformal_report.py (T027): đo trên S3, không bật ----


def test_the_report_uses_only_incidents_whose_level_comes_from_the_score(monkeypatch):
    """Ca có luật tính mạng hay luật chờ người không vào hiệu chuẩn: conformal không bao giờ được hỏi tới chúng."""
    rows, labelled = conformal_report.scored_incidents("S1-dong-dak-lak-2025-11", limit=40)
    assert 0 < len(rows) < labelled
    assert {r["level"] for r in rows} <= {"P2", "P3"}
    assert all((r["u"] >= TRIAGE_THETA2_DEFAULT) == (r["level"] == "P2") for r in rows)
    # đúng điểm đã ghi lúc hệ thống xếp mức, không chấm lại ở giờ cuối kịch bản (phần thời gian chờ khi đó đã kịch trần)
    _, _, center = conformal_report.play("S1-dong-dak-lak-2025-11", 40)
    said = {(i.triage.urgency, i.triage.category.value) for i in center.store.incidents.values() if i.triage}
    assert {(r["u"], r["level"]) for r in rows} <= said
    few = [
        {"incident_id": f"x{i}", "u": 30.0 + i, "gold": g, "level": "P3"}
        for i, g in enumerate(["P2", "P3", "P3", "P2", "P1"])
    ]
    monkeypatch.setattr(conformal_report, "scored_incidents", lambda *_: (few, 9))
    out = conformal_report.report("bất kỳ")
    assert out["enabled"] is False
    assert out["gold_p1_among_scored"] == ["x4"]
    assert out["calibration_n"] + out["conformal"]["n"] == 4
    assert out["calibration_n_needed"] == 19


@pytest.mark.parametrize("why", ["tập giữ riêng", "ghi vào data/", "quá ít sự vụ"])
def test_the_report_refuses(why, monkeypatch, tmp_path):
    target = tmp_path / "bao-cao.json"
    if why == "tập giữ riêng":
        monkeypatch.setattr(conformal_report, "is_held_out", lambda *_: True)
    if why == "ghi vào data/":
        target = conformal_report.ROOT / "data" / "reference" / "conformal_thresholds.json"
    if why == "quá ít sự vụ":
        monkeypatch.setattr(conformal_report, "scored_incidents", lambda *_: ([], 3))
    else:
        monkeypatch.setattr(conformal_report, "scored_incidents", lambda *_: pytest.fail("không được phát"))
    assert conformal_report.main(["--out", str(target)]) == 2
    assert not target.exists()
