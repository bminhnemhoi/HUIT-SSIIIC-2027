"""F23 User Story 2 (GĐ1): hợp đồng tuyến của lệnh và phương án (T009 phần hợp đồng, T016; data-model.md mục 3, 4).

- ``Assignment.route_ref`` là mã tham chiếu ``route:<plan_id>:<incident_id>:<team_id>``, không chứa hình học: tọa độ người
  bị nạn không được vào nhật ký (nguyên tắc VI của hiến pháp, research.md R5).
- ``route_source`` nói thời gian lấy từ đâu; ``crosses_closure`` chỉ có nghĩa với ước lượng; ``access_point_only`` chỉ cho
  đội đường bộ. Ca nô không bao giờ "tránh ngập theo đường bộ".
- ``DispatchPlan``: có lệnh tránh ngập thì ``closures_snapshot`` phải mang phiên bản lớp chặn (``@``); phương án nói
  "chưa áp dụng vùng ngập" thì không lệnh nào được gọi là tránh ngập.

Mọi giá trị là dữ liệu tổng hợp.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cuunan.domain.enums import TeamMode
from cuunan.domain.models import Assignment, DispatchPlan
from tests.conftest import T0

REF = "route:plan-1:inc-1:doi-1"


def _a(**kw):
    base = {"incident_id": "inc-1", "team_id": "doi-1", "mode": TeamMode.DUONG_BO, "eta_minutes": 12.0}
    return Assignment(**{**base, **kw})


def test_new_route_fields_default_to_the_gd0_meaning():
    a = _a()
    assert (a.route_ref, a.route_source, a.access_point_only, a.crosses_closure) == (
        None,
        "uoc_luong",
        False,
        False,
    )


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"route_source": "tranh_ngap"}, "route_ref"),
        ({"route_source": "tranh_ngap", "route_ref": REF, "mode": TeamMode.CA_NO}, "ca nô"),
        ({"route_source": "bang_luu_san", "mode": TeamMode.CA_NO}, "ca nô"),
        ({"route_source": "tranh_ngap", "route_ref": REF, "crosses_closure": True}, "crosses_closure"),
        ({"access_point_only": True, "mode": TeamMode.CA_NO}, "access_point_only"),
        ({"route_ref": '{"type": "LineString", "coordinates": [[109.2, 12.9], [109.3, 13.0]]}'}, "route_ref"),
        ({"route_ref": "route:plan-1:inc-1"}, "route_ref"),
    ],
    ids=[
        "tranh-ngap-thieu-ref",
        "ca-no-tranh-ngap",
        "ca-no-bang-duong",
        "tranh-ngap-ma-cat",
        "ca-no-diem-tiep-can",
        "ref-chua-hinh-hoc",
        "ref-thieu-doi",
    ],
)
def test_assignment_route_fields_validated(fields, message):
    with pytest.raises(ValidationError, match=message):
        _a(**fields)


@pytest.mark.parametrize(
    "fields",
    [
        {"route_source": "tranh_ngap", "route_ref": REF},
        {"route_source": "tranh_ngap", "route_ref": REF, "access_point_only": True},
        {"route_source": "uoc_luong", "crosses_closure": True},
        {"route_source": "mat_nuoc", "mode": TeamMode.CA_NO},
        {"route_source": "uoc_luong", "mode": TeamMode.CA_NO},
        {"route_source": "bang_luu_san"},
    ],
)
def test_valid_route_fields_are_accepted(fields):
    _a(**fields)


def _plan(snapshot, *assignments):
    return DispatchPlan(
        solver="vroom",
        solver_version="kiem-thu",
        closures_snapshot=snapshot,
        assignments=list(assignments),
        created_at=T0,
    )


def test_a_flood_avoiding_order_needs_a_versioned_closure_layer():
    routed = _a(route_source="tranh_ngap", route_ref=REF)
    assert _plan("lop-chan-S1@0123456789ab", routed).fallback_pairs == 0
    with pytest.raises(ValidationError, match="closures_snapshot"):
        _plan("chưa áp dụng vùng ngập: chưa có bộ định tuyến", routed)
    with pytest.raises(ValidationError, match="closures_snapshot"):
        _plan("none", routed)


def test_fallback_pairs_is_never_negative():
    with pytest.raises(ValidationError):
        DispatchPlan(solver="vroom", solver_version="x", assignments=[], created_at=T0, fallback_pairs=-1)
