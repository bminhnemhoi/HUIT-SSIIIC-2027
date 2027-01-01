"""Hợp đồng của sa bàn nước dâng (F40 T007)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from cuunan.sandbox.models import Band, SandboxDataset, SimulatedWatch, StageBaseline
from tests.conftest import T0
from tests.sandbox_helpers import write_package

WATCH = {
    "watch_id": "sbw-1",
    "commune_code": "22276",
    "stage_abs_cm": 170,
    "delta_cm_at_creation": 50,
    "dataset_version": "sb-20261231-00000000",
    "household_ids": ["A", "B"],
    "created_by": "chi-huy-a",
    "created_at": T0,
}
FIT = {"stage_abs_cm": 120, "source": "lop_ngap", "computed_at": T0}


def refuses(model, **values) -> None:
    with pytest.raises(ValidationError):
        model.model_validate(values)


def test_sandbox_contracts_validate(tmp_path):
    assert Band(low=1, mid=2, high=2).mid == 2
    refuses(Band, low=3, mid=2, high=4)

    fit = StageBaseline.model_validate({**FIT, "flood_layer_version": "v1", "fit_iou": 0.8, "trusted": True})
    assert fit.stage_abs_cm == 120
    refuses(StageBaseline, **FIT, fit_iou=0.8, trusted=True)  # khớp lớp ngập mà không ghi phiên bản lớp
    refuses(StageBaseline, **FIT, flood_layer_version="v1", trusted=False)  # không ghi chỉ số trùng khớp
    refuses(StageBaseline, stage_abs_cm=125, source="chua_hieu_chinh", trusted=False, computed_at=T0)
    refuses(StageBaseline, stage_abs_cm=0, source="chua_hieu_chinh", trusted=True, computed_at=T0)

    watch = SimulatedWatch.model_validate({**WATCH, "active": True})
    assert watch.ended_at is None
    refuses(SimulatedWatch, **WATCH, active=False)  # hết hiệu lực phải có lý do và thời điểm
    refuses(SimulatedWatch, **WATCH, active=True, ended_reason="bi_xoa", ended_at=T0)
    refuses(SimulatedWatch, **{**WATCH, "household_ids": ["A", "A"]}, active=True)

    folder = write_package(tmp_path / "goi")
    text = (folder / "manifest.json").read_text(encoding="utf-8")
    assert SandboxDataset.model_validate_json(text).stage_step_cm == 10
    refuses(SandboxDataset, **{**SandboxDataset.model_validate_json(text).model_dump(), "attribution": " "})
