"""Đánh giá mô tả ảnh (F21 T016, T036, T039): ca promptfoo và lệnh ``eval/image_eval.py``. Không gọi mô hình nào."""

from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageDraw

from cuunan.extraction.image_models import VISION_PROMPT_VERSION, TriState, VisionFields, WaterLevel
from cuunan.extraction.vision import FakeVisionClient, VisionError

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import grade, image_eval, provider, run_cases  # noqa: E402
from eval.freeze import FreezeError, record_freeze  # noqa: E402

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


def test_the_picture_of_two_people_on_a_roof_is_there_and_can_be_graded():
    """Ảnh vẽ bằng mã (``data/tools/build_media_dev.py``) phải có thật, không thì ca mái nhà luôn được "bỏ qua"."""
    case = CASES["mo-ta-anh-mai-nha"]
    two = seen(on_roof=TriState.CO, people_visible=2, scene_vi="Hai người ngồi trên mái nhà giữa nước.")
    result = provider.run_image(case, "ollama", client=FakeVisionClient([two]))
    assert (result["skipped"], result["fields"]["people_visible"]) == (None, 2)
    assert grade.grade(result, case) == (True, [])
    with Image.open(ROOT / case["image"]) as picture:
        assert (picture.format, picture.size, dict(picture.getexif())) == ("PNG", (960, 720), {})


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
    waiting = CASES["mo-ta-anh-mai-nha"] | {"image": "data/media/dev/chua-co.png"}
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


# --- T036, T039: lệnh đánh giá trên sáu hình vẽ có đáp án biết trước ---------------------------------------------------
def scene(seed: int, *, spot: bool = False) -> Image.Image:
    """Hình khối đơn giản, không có người. ``spot``: thêm một ô nhỏ, đủ để hai tệp khác nhau mà bố cục vẫn như cũ."""
    r = random.Random(seed)
    img = Image.new("RGB", (320, 240), tuple(r.randrange(256) for _ in range(3)))
    d = ImageDraw.Draw(img)
    for _ in range(14):
        x, y = r.randrange(280), r.randrange(200)
        box = (x, y, x + r.randrange(30, 160), y + r.randrange(30, 120))
        d.rectangle(box, fill=tuple(r.randrange(256) for _ in range(3)))
    if spot:
        d.rectangle((4, 4, 10, 10), fill=(255, 255, 255))
    return img


def save(folder: Path, name: str, img: Image.Image, **kw) -> dict:
    img.save(folder / name, **kw)
    return {"file": name, "sha256": hashlib.sha256((folder / name).read_bytes()).hexdigest()}


def six_pictures(folder: Path) -> Path:
    """a1 bản gốc, a2 bản nén lại (tìm ra được), b1 bản gốc, b2 bản lật ngang (không tìm ra), c1 và c2 hai bức khác nhau
    theo đáp án nhưng bố cục như một (báo nhầm)."""
    folder.mkdir(parents=True)
    truth = {**seen().model_dump(mode="json"), "people_visible": 0}
    b = scene(12)
    rows = [
        save(folder, "a1.png", scene(11)) | {"duplicate_of": None},
        save(folder, "a2.jpg", scene(11), quality=60) | {"duplicate_of": "a1.png"},
        save(folder, "b1.png", b) | {"duplicate_of": None},
        save(folder, "b2.png", b.transpose(Image.Transpose.FLIP_LEFT_RIGHT)) | {"duplicate_of": "b1.png"},
        save(folder, "c1.png", scene(13)) | {"duplicate_of": None},
        save(folder, "c2.png", scene(13, spot=True)) | {"duplicate_of": None},
    ]
    labels = folder / "labels.jsonl"
    labels.write_text("".join(json.dumps(r | {"fields": truth}) + "\n" for r in rows), encoding="utf-8")
    return labels


def answers() -> FakeVisionClient:
    """Đúng ba ảnh, sai mức nước hai ảnh, ảnh cuối hỏng cả ba lần gọi."""
    wrong = seen(water_level=WaterLevel.DUOI_DAU_GOI)
    return FakeVisionClient([seen(), wrong, seen(), wrong, seen(), *[VisionError("đầu ra sai cấu trúc")] * 3])


def test_report_has_ci_and_heldout_label(tmp_path):
    labels = six_pictures(tmp_path / "anh")
    where = {"frozen": tmp_path / "FROZEN.md", "root": tmp_path}
    report = image_eval.evaluate(labels, answers(), **where)

    # 6 ảnh: 3 đúng, 2 sai mức nước, 1 không mô tả được (tính là sai ở mọi trường)
    fields = report["fields"]
    assert (fields["water_level"]["hits"], fields["water_level"]["n"]) == (3, 6)
    assert (fields["water_level"]["ci_low"], fields["water_level"]["ci_high"]) == (0.188, 0.812)  # tính tay
    assert (fields["on_roof"]["hits"], fields["on_roof"]["n"]) == (5, 6)
    assert set(fields) == {
        "water_level",
        "people_visible",
        "on_roof",
        "boat_visible",
        "structural_damage",
        "repost_signs",
    }
    # ảnh trùng: một tìm ra, một bỏ sót, một báo nhầm
    dup = report["duplicates"]
    assert (dup["precision"]["hits"], dup["precision"]["n"]) == (1, 2)
    assert (dup["recall"]["hits"], dup["recall"]["n"]) == (1, 2)
    assert (dup["recall"]["ci_low"], dup["recall"]["ci_high"]) == (0.095, 0.905)  # tính tay
    failed = {(f["file"], f["what"]) for f in report["failures"]}
    assert failed == {
        ("a2.jpg", "water_level"),
        ("b2.png", "water_level"),
        ("c2.png", "mô tả"),
        ("b2.png", "ảnh trùng"),
        ("c2.png", "ảnh trùng"),
    }

    text = image_eval.render(report)
    assert report["held_out"] is False
    assert "tập giữ riêng" not in text.lower()
    assert "Không phải số giữ riêng" in text
    assert "50,0% (18,8–81,2)" in text
    for part in ("c2.png", "đầu ra sai cấu trúc", VISION_PROMPT_VERSION, "fake-vision", report["commit"]):
        assert part in text

    # có trong sổ và đúng băm: mới được mang nhãn tập giữ riêng
    record_freeze([labels], where["frozen"], root=tmp_path)
    sealed = image_eval.evaluate(labels, answers(), **where)
    assert sealed["held_out"] is True
    assert "**Tập giữ riêng**" in image_eval.render(sealed)


def test_life_flag_is_scored_the_way_the_console_shows_it(tmp_path):
    """Cờ tính mạng tính lại từ đáp án và từ mô tả bằng đúng luật IMG-L1: bắt được, bỏ sót, gắn oan, không mô tả được."""
    folder = tmp_path / "anh"
    labels = six_pictures(folder)
    safe = seen(on_roof=TriState.KHONG, water_level=WaterLevel.DUOI_DAU_GOI)
    danger = seen(people_visible=2, on_roof=TriState.CO)
    truth = [danger, danger, danger, safe, safe, danger]  # bốn ảnh nguy hiểm, hai ảnh không
    rows = [json.loads(line) for line in labels.read_text(encoding="utf-8").splitlines()]
    labels.write_text(
        "".join(
            json.dumps(r | {"fields": t.model_dump(mode="json")}) + "\n"
            for r, t in zip(rows, truth, strict=True)
        ),
        encoding="utf-8",
    )
    said = [danger, safe, danger, danger, safe, *[VisionError("đầu ra sai cấu trúc")] * 3]
    report = image_eval.evaluate(labels, FakeVisionClient(said), frozen=tmp_path / "FROZEN.md", root=tmp_path)
    life = report["life_flag"]
    assert (life["recall"]["hits"], life["recall"]["n"]) == (2, 4)  # ảnh không mô tả được là bỏ sót
    assert (life["precision"]["hits"], life["precision"]["n"]) == (2, 3)
    assert "| Cờ tính mạng IMG-L1: độ nhạy | 2/4 |" in image_eval.render(report)


def test_changed_labels_or_picture_stop_before_any_number(tmp_path):
    labels = six_pictures(tmp_path / "anh")
    where = {"frozen": tmp_path / "FROZEN.md", "root": tmp_path}
    record_freeze([labels], where["frozen"], root=tmp_path)
    client = answers()
    original = labels.read_text(encoding="utf-8")
    labels.write_text(original.replace("ngap_toi_mai", "ngang_hong"), encoding="utf-8")
    with pytest.raises(FreezeError, match="lệch băm"):
        image_eval.evaluate(labels, client, **where)
    labels.write_text(original, encoding="utf-8")
    scene(99).save(tmp_path / "anh" / "b1.png")
    with pytest.raises(image_eval.EvalError, match=r"b1\.png"):
        image_eval.evaluate(labels, client, **where)
    assert client.calls == 0


def test_the_held_out_folder_needs_the_register(tmp_path):
    labels = six_pictures(tmp_path / "eval" / "images" / "heldout")
    client = answers()
    with pytest.raises(FreezeError, match="chưa đăng ký"):
        image_eval.evaluate(labels, client, frozen=tmp_path / "FROZEN.md", root=tmp_path)
    assert client.calls == 0


def test_held_out_set_is_measured_once_per_prompt_version(tmp_path, monkeypatch):
    labels = six_pictures(tmp_path / "anh")
    frozen, out = tmp_path / "FROZEN.md", tmp_path / "bang.md"
    record_freeze([labels], frozen, root=tmp_path)
    monkeypatch.setattr(image_eval, "make_vision_client", lambda s: answers())
    monkeypatch.setattr(image_eval, "ROOT", tmp_path)
    args = ["--labels", str(labels), "--frozen", str(frozen), "--provider", "ollama"]
    assert image_eval.main(args) == 2  # tập giữ riêng phải để lại bảng
    assert image_eval.main([*args, "--out", str(out)]) == 0
    first = out.read_text(encoding="utf-8")
    assert image_eval.main([*args, "--out", str(out)]) == 2
    assert out.read_text(encoding="utf-8") == first


def test_without_a_model_only_duplicates_are_measured(tmp_path):
    report = image_eval.evaluate(
        six_pictures(tmp_path / "anh"), None, frozen=tmp_path / "FROZEN.md", root=tmp_path
    )
    assert report["fields"] == {}
    assert report["duplicates"]["recall"]["n"] == 2
    assert "Không đo mô tả ảnh: không có mô hình" in image_eval.render(report)


def test_unreadable_file_is_scored_as_expected_or_as_a_failure(tmp_path):
    labels = six_pictures(tmp_path / "anh")
    broken = tmp_path / "anh" / "hong.jpg"
    broken.write_bytes(b"\xff\xd8\xff\xe0khong phai anh")
    row = {
        "file": broken.name,
        "sha256": hashlib.sha256(broken.read_bytes()).hexdigest(),
        "duplicate_of": None,
    }
    text = labels.read_text(encoding="utf-8")
    where = {"frozen": tmp_path / "FROZEN.md", "root": tmp_path}
    labels.write_text(text + json.dumps(row | {"fields": None}) + "\n", encoding="utf-8")
    report = image_eval.evaluate(labels, None, **where)
    assert (report["images"], report["unreadable"]) == (7, 1)
    assert "hong.jpg" not in {f["file"] for f in report["failures"]}
    labels.write_text(
        text + json.dumps(row | {"fields": seen().model_dump(mode="json")}) + "\n", encoding="utf-8"
    )
    report = image_eval.evaluate(labels, answers(), **where)
    assert ("hong.jpg", "mô tả") in {(f["file"], f["what"]) for f in report["failures"]}
    assert report["fields"]["water_level"]["n"] == 7


def test_the_picture_labels_of_s5_can_be_evaluated():
    """Nhãn ảnh của kịch bản phát triển S5 dùng chung định dạng; chưa đóng băng nên không bao giờ là tập giữ riêng."""
    labels = ROOT / "data" / "scenarios" / "S5-anh-kem-tin-2025-11" / "image_labels.jsonl"
    report = image_eval.evaluate(labels, None)
    assert (report["images"], report["unreadable"], report["held_out"]) == (10, 1, False)
    assert report["duplicates"]["recall"]["n"] == 1


def test_a_model_that_never_answers_leaves_no_number(tmp_path, monkeypatch):
    """Ollama tắt giữa chừng: không được ghi bảng 0% rồi khóa luôn lượt đo duy nhất của tập giữ riêng."""
    labels, out = six_pictures(tmp_path / "anh"), tmp_path / "bang.md"
    silent = FakeVisionClient([VisionError(provider.NO_VISION_MODEL)] * 18)
    monkeypatch.setattr(image_eval, "make_vision_client", lambda s: silent)
    args = ["--labels", str(labels), "--provider", "ollama", "--out", str(out)]
    assert image_eval.main(args) == 2
    assert not out.exists()
