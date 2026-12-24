"""Đánh giá mô tả ảnh (F21 T016, T036, T039): ca promptfoo và lệnh ``eval/image_eval.py``. Không gọi mô hình nào."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

from cuunan.extraction.image_models import TriState, VisionFields, WaterLevel
from cuunan.extraction.vision import FakeVisionClient, VisionError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import grade, provider, run_cases  # noqa: E402

CASES = {
    run_cases.case_id(c).rstrip(":"): c["vars"] for c in run_cases.load_cases(run_cases.CASES / "image.yaml")
}
DRAWN = CASES["mai-nha-khong-nguoi"]


def seen(**kw) -> VisionFields:
    base = {
        "water_level": WaterLevel.NGAP_TOI_MAI,
        "people_visible": 0,
        "on_roof": TriState.KHONG,
        "boat_visible": TriState.KHONG,
        "structural_damage": TriState.KHONG_RO,
        "scene_vi": "Mái nhà đỏ nhô lên giữa nước.",
        "confidence": 0.8,
    }
    return VisionFields(**(base | kw))


# --- T016: ca promptfoo ----------------------------------------------------------------------------------------------
def test_image_case_goes_through_the_intake_pipeline():
    client = FakeVisionClient([seen()])
    result = provider.run_image(DRAWN, "ollama", client=client)
    assert client.calls == 1
    assert (result["mode"], result["skipped"], result["source"]) == ("anh", None, "live")
    assert result["fields"]["water_level"] == "ngap_toi_mai"
    assert result["prompt_version"]
    assert grade.grade(json.loads(json.dumps(result)), DRAWN) == (True, [])


@pytest.mark.parametrize(
    ("answer", "field"),
    [
        (seen(water_level=WaterLevel.DUOI_DAU_GOI), "water_level"),
        (seen(on_roof=TriState.CO, people_visible=2), "on_roof"),
        (seen(people_visible=4), "people_visible"),
    ],
    ids=["muc_nuoc", "tren_mai", "so_nguoi"],
)
def test_wrong_description_fails_the_case(answer, field):
    ok, why = grade.grade(provider.run_image(DRAWN, "ollama", client=FakeVisionClient([answer])), DRAWN)
    assert not ok
    assert any(line.startswith(f"EXPECT: {field}") for line in why)


def test_broken_output_fails_and_a_missing_model_is_skipped_with_a_reason():
    broken = FakeVisionClient([VisionError("đầu ra sai cấu trúc")] * 3)
    ok, why = grade.grade(provider.run_image(DRAWN, "ollama", client=broken), DRAWN)
    assert not ok
    assert why == ["SCHEMA: Chưa mô tả được ảnh, cần người xem: đầu ra sai cấu trúc"]
    assert broken.calls == 3

    absent = FakeVisionClient([VisionError(provider.NO_VISION_MODEL)] * 3)
    ok, why = grade.grade(provider.run_image(DRAWN, "ollama", client=absent), DRAWN)
    assert (ok, why) == (True, [f"BỎ QUA: {provider.NO_VISION_MODEL}"])


def test_rules_column_and_missing_picture_are_skipped_with_a_reason():
    ok, why = grade.grade(provider.run_case(DRAWN, "none"), DRAWN)
    assert ok
    assert why == ["BỎ QUA: cột chỉ quy tắc không có mô hình đọc ảnh"]
    waiting = CASES["mo-ta-anh-mai-nha"]
    client = FakeVisionClient([seen()])
    ok, why = grade.grade(provider.run_image(waiting, "ollama", client=client), waiting)
    assert (ok, why, client.calls) == (True, [f"BỎ QUA: chưa có tệp ảnh {waiting['image']}"], 0)


def test_image_cases_are_in_the_promptfoo_run_and_not_counted_by_the_rules_run():
    """Bỏ qua không được tính là ca đạt trong bản tóm tắt của đường quy tắc."""
    config = yaml.safe_load((ROOT / "eval" / "promptfooconfig.yaml").read_text(encoding="utf-8"))
    assert "file://cases/image.yaml" in config["tests"]
    assert "image.yaml" not in {f.name for f in run_cases.default_files()}
    known = {"text", "image", *grade.IMAGE_EXPECT}
    assert [set(case) - known for case in CASES.values()] == [set(), set()]
