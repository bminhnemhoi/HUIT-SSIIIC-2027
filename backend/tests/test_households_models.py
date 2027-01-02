"""F38 T003: hợp đồng dữ liệu của sổ hộ (``specs/038-silent-households/data-model.md`` mục 2).

Mọi hộ ở đây là tổng hợp; số liên lạc chỉ dạng 0900000xxx.
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from pydantic import ValidationError

from cuunan.domain.households import (
    Household,
    HouseholdLink,
    HouseholdState,
    HouseholdStatus,
    SilenceCell,
    StatusSource,
)
from tests.conftest import T0

BASE = {
    "household_id": "S1-HH-9001",
    "commune_code": "22276",
    "thon": "Thôn 1",
    "lat": 12.89,
    "lon": 109.26,
    "location_resolution": "nha",
    "members": 3,
}


def _status(**kw):
    base = {
        "household_id": "S1-HH-9001",
        "state": HouseholdState.CHUA_RO,
        "source": StatusSource.CAN_BO,
        "actor_id": "truc-xa",
        "at": T0,
    }
    return HouseholdStatus.model_validate({**base, **kw})


def test_household_contracts_validate():
    assert Household.model_validate(BASE).location_resolution == "nha"
    # Tọa độ ngoài hộp giới hạn Việt Nam (Tokyo) bị từ chối
    with pytest.raises(ValidationError, match="Việt Nam"):
        Household.model_validate({**BASE, "lat": 35.68, "lon": 139.69})
    # Độ phân giải "nha" mà thiếu tọa độ
    with pytest.raises(ValidationError, match="nha"):
        Household.model_validate({**BASE, "lat": None, "lon": None})
    # Hộ chỉ biết thôn thì không cần tọa độ
    assert (
        Household.model_validate({**BASE, "lat": None, "lon": None, "location_resolution": "thon"}).lat
        is None
    )
    # Chuỗi trông như số điện thoại, ở mọi trường văn bản
    for key in ("household_id", "thon", "contact_ref"):
        with pytest.raises(ValidationError, match="số điện thoại"):
            Household.model_validate({**BASE, key: "gọi 0900000123"})

    # "Ở lại, an toàn" bắt buộc có hạn; trạng thái khác cấm hạn; "cần hỗ trợ" bắt buộc có sự vụ
    with pytest.raises(ValidationError, match="expires_at"):
        _status(state=HouseholdState.O_LAI_AN_TOAN)
    assert _status(state=HouseholdState.O_LAI_AN_TOAN, expires_at=T0 + timedelta(hours=6)).expires_at
    with pytest.raises(ValidationError, match="expires_at"):
        _status(state=HouseholdState.DA_SO_TAN, expires_at=T0 + timedelta(hours=6))
    with pytest.raises(ValidationError, match="incident_id"):
        _status(state=HouseholdState.CAN_HO_TRO)
    assert _status(state=HouseholdState.CAN_HO_TRO, incident_id="inc-1").incident_id == "inc-1"


def test_link_and_silence_cell_contracts():
    link = HouseholdLink(
        household_id="S1-HH-9001",
        incident_id="inc-1",
        method="khoang_cach",
        distance_m=40.0,
        actor_id="he-thong",
        at=T0,
    )
    assert link.active is True
    with pytest.raises(ValidationError):
        HouseholdLink(household_id="S1-HH-9001", incident_id="inc-1", method="doan_mo", actor_id="x", at=T0)
    with pytest.raises(ValidationError, match="distance_m"):
        HouseholdLink(
            household_id="S1-HH-9001", incident_id="inc-1", method="khoang_cach", actor_id="x", at=T0
        )

    cell = SilenceCell(
        cell_id="g200:6447:54663",
        buildings_in_flood=35,
        located_messages=0,
        is_silent=True,
        window_hours=6,
        buildings_source="tong_hop",
        computed_at=T0,
    )
    assert cell.is_silent
    # Một ô có tin thì không thể là "im lặng"
    with pytest.raises(ValidationError, match="im lặng"):
        SilenceCell(
            cell_id="g200:1:1",
            buildings_in_flood=35,
            located_messages=1,
            is_silent=True,
            window_hours=6,
            buildings_source="tong_hop",
            computed_at=T0,
        )
    with pytest.raises(ValidationError):
        SilenceCell(
            cell_id="g200:1:1",
            buildings_in_flood=-1,
            located_messages=0,
            is_silent=False,
            window_hours=6,
            buildings_source="tong_hop",
            computed_at=T0,
        )
