"""Kiểm thử công cụ phân tích độ nhạy trọng số xếp mức (F11 T030, AC-F11-14)."""

from __future__ import annotations

import sys
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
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
from cuunan.triage.scoring import WEIGHTS, triage
from cuunan.triage.sensitivity import (
    PERTURBATION_DELTAS,
    _is_night,
    format_sensitivity_table,
    perturb_weight,
    run_sensitivity,
)

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import weight_sensitivity  # noqa: E402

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


# Tin tổng hợp đi qua các nhánh KHÔNG do trọng số quyết: thiếu vị trí, đã an toàn, kêu cứu chưa rõ, chỉ xin nhu yếu phẩm
RULE_DECIDED = (
    "Cứu với, nước vào nhà rồi",
    "Nhà mình ở xã Hòa Thịnh an toàn rồi, nước rút, cảm ơn mọi người",
    "Cứu với, nhà em ở xã Hòa Thịnh huyện Tây Hòa",
    "Xã Hòa Thịnh huyện Tây Hòa cần mì gói và nước uống",
    "Chia sẻ giúp: có người ở xã Hòa Thịnh huyện Tây Hòa kẹt trên mái nhà, nước dâng",
)


def test_baseline_is_exactly_what_the_scorer_decides(settings):
    """Mốc chuẩn lệch bộ chấm thì mọi dòng "đổi mức" của bảng đều vô nghĩa."""
    center = CommandCenter(settings, use_configured_client=False, clock=lambda: T0)
    for k, text in enumerate(RULE_DECIDED):
        center.ingest(text, Channel.ZALO, T0, phone=f"090000040{k}")
    incidents = [
        *center.store.incidents.values(),
        _incident("inc-p2", hazards=[Hazard.NUOC_DANG], vulnerable=[Vulnerable.TRE_EM]),
    ]
    gate = settings.abstain_below_extraction_confidence
    report = run_sensitivity(incidents, now=T0, abstain_below_confidence=gate)
    real = [triage(i, T0, abstain_below_confidence=gate) for i in incidents]
    assert list(report.baseline_priorities) == [d.category for d in real]
    assert len({d.category for d in real}) >= 3  # ca thử có đi qua nhiều nhánh


def test_night_variant_uses_local_time():
    """17:00 UTC là nửa đêm ở Việt Nam, 03:00 UTC là 10 giờ sáng."""
    assert _is_night(datetime(2025, 11, 19, 17, 0, tzinfo=UTC))
    assert not _is_night(datetime(2025, 11, 19, 3, 0, tzinfo=UTC))


def test_the_command_replays_a_development_scenario_and_fails_when_a_p1_is_lost(monkeypatch, capsys):
    report = weight_sensitivity.measure("S3-lu-mien-trung-2025-10", limit=6)
    assert report.total_incidents >= 4
    assert len(report.rows) == 2 + 6 * len(PERTURBATION_DELTAS)
    lost = replace(report, rows=(*report.rows[:-1], replace(report.rows[-1], p1_lost=1)))
    for measured, code in ((report, 0), (lost, 1)):
        monkeypatch.setattr(weight_sensitivity, "measure", lambda _, found=measured: found)
        assert weight_sensitivity.main([]) == code
    assert "| Mốc chuẩn |" in capsys.readouterr().out


def test_the_command_refuses_a_held_out_scenario(monkeypatch):
    monkeypatch.setattr(weight_sensitivity, "is_held_out", lambda *_: True)
    monkeypatch.setattr(
        weight_sensitivity, "measure", lambda *_: pytest.fail("không được phát tập giữ riêng")
    )
    assert weight_sensitivity.main([]) == 2
