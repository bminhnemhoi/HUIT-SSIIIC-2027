"""Bộ mô tả ảnh cục bộ (F21 T015 phần đơn vị, T017, T029; contracts/vision-output.md).

Viết thay Vai C (Minh, 16/12/2026); chủ F21 rà lại.
"""

from __future__ import annotations

import base64
import io
import itertools
import json
from datetime import UTC, datetime

import httpx
import pytest
from PIL import Image

from cuunan.config import Settings
from cuunan.domain.enums import ResultSource
from cuunan.extraction import vision
from cuunan.extraction.image_models import (
    VISION_PROMPT_VERSION,
    ImageAttachment,
    RepostSign,
    TriState,
    VisionFields,
    WaterLevel,
)
from cuunan.extraction.vision import (
    SIGN_LABELS,
    VISION_SCHEMA,
    WATER_SCHEMA,
    YES_NO_LABELS,
    FakeVisionClient,
    OllamaVisionClient,
    VisionCache,
    VisionError,
    describe_image,
    make_vision_client,
    read_answer,
    views,
    water_level,
)
from tests.test_image_intake import WATER_ANSWERS, as_answer

AT = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)


def _png(w: int = 2000, h: int = 1000) -> bytes:
    img = Image.new("RGB", (w, h), (20, 90, 160))
    img.paste((220, 210, 190), (w // 4, h // 4, w // 2, h // 2))
    out = io.BytesIO()
    img.save(out, "PNG")
    return out.getvalue()


def _att() -> ImageAttachment:
    return ImageAttachment(
        image_id="img_ab12",
        msg_id="msg-1",
        sha256="c" * 64,
        fingerprint=1,
        mime="image/png",
        width=2000,
        height=1000,
        size_bytes=10,
        exif_stripped=True,
        stored_ref="c" * 64 + ".png",
        position=0,
        received_at=AT,
    )


def _ok(**kw) -> VisionFields:
    base = {
        "water_level": WaterLevel.NGAP_TOI_MAI,
        "people_visible": 2,
        "on_roof": TriState.CO,
        "boat_visible": TriState.KHONG,
        "structural_damage": TriState.KHONG_RO,
        "scene_vi": "Nhà ngập tới mái, hai người ngồi trên mái tôn.",
        "confidence": 0.8,
    }
    return VisionFields(**(base | kw))


def _settings(tmp_path, **kw) -> Settings:
    return Settings(vision_cache=tmp_path / "vision.json", **kw)


def test_no_client_means_no_observation(tmp_path):
    s = _settings(tmp_path)
    obs, reason, attempts = describe_image(_att(), _png(), None, VisionCache(None), s)
    assert obs is None
    assert reason == "không có mô hình đọc ảnh trên máy"
    assert attempts == 0


def test_valid_first_answer_is_live(tmp_path):
    s = _settings(tmp_path)
    client = FakeVisionClient([_ok()])
    obs, reason, attempts = describe_image(_att(), _png(), client, VisionCache(None), s)
    assert reason is None
    assert attempts == 1
    assert obs is not None
    assert obs.source is ResultSource.LIVE
    assert obs.prompt_version == VISION_PROMPT_VERSION
    assert obs.model_version == client.model_name()
    assert obs.image_id == "img_ab12"


def test_invalid_answers_retried_twice_then_reason(tmp_path):
    s = _settings(tmp_path)
    client = FakeVisionClient(
        [
            VisionError("đầu ra sai cấu trúc"),
            VisionError("đầu ra mâu thuẫn"),
            VisionError("đầu ra sai cấu trúc"),
            _ok(),
        ]
    )
    cache = VisionCache(tmp_path / "vision.json")
    obs, reason, attempts = describe_image(_att(), _png(), client, cache, s)
    assert obs is None
    assert attempts == 3
    assert client.calls == 3
    assert reason == "đầu ra sai cấu trúc"
    assert len(cache) == 0  # lần hỏng không được đệm


def test_retry_then_success(tmp_path):
    client = FakeVisionClient([VisionError("quá thời gian"), _ok()])
    obs, reason, attempts = describe_image(_att(), _png(), client, VisionCache(None), _settings(tmp_path))
    assert obs is not None
    assert reason is None
    assert attempts == 2


def test_cache_hit_skips_model_and_is_labelled_cached(tmp_path):
    s = _settings(tmp_path)
    cache = VisionCache(tmp_path / "vision.json")
    describe_image(_att(), _png(), FakeVisionClient([_ok()]), cache, s)
    again = FakeVisionClient([])
    obs, _, attempts = describe_image(_att(), _png(), again, VisionCache(tmp_path / "vision.json"), s)
    assert obs is not None
    assert obs.source is ResultSource.CACHED
    assert again.calls == 0
    assert attempts == 0
    stored = (tmp_path / "vision.json").read_text(encoding="utf-8")
    assert "base64" not in stored
    assert "c" * 64 not in stored  # khóa là băm, không phải sha256 của ảnh


def test_cache_key_depends_on_model_and_prompt_version(tmp_path):
    a = VisionCache.key("m1", "v1", "c" * 64)
    assert a != VisionCache.key("m2", "v1", "c" * 64)
    assert a != VisionCache.key("m1", "v2", "c" * 64)


def test_corrupt_cache_file_starts_empty(tmp_path):
    p = tmp_path / "vision.json"
    p.write_text("{không phải json", encoding="utf-8")
    assert len(VisionCache(p)) == 0


def test_ollama_vision_client_sends_downscaled_image_and_schema(monkeypatch):
    seen, good = [], json.dumps(as_answer(_ok()))

    def fake_post(url, json=None, timeout=None):
        if url.endswith("/api/chat"):
            seen.append((url, json, timeout))
        return httpx.Response(
            200,
            json={"message": {"content": good}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b", timeout_s=7)
    fields = client.describe(_png(), "image/png")
    assert fields.on_roof is TriState.CO
    assert {url for url, _, _ in seen} == {"http://127.0.0.1:11434/api/chat"}
    bodies = [body for _, body, _ in seen]
    assert [b["format"] for b in bodies] == [WATER_SCHEMA, VISION_SCHEMA]
    assert all(b["options"] == {"temperature": 0} for b in bodies)
    for body, zoomed in zip(bodies, [(1024, 512), (1000, 500)], strict=True):
        sent = [Image.open(io.BytesIO(base64.b64decode(b))) for b in body["messages"][1]["images"]]
        assert [img.size for img in sent] == [(1024, 512)] + [zoomed] * 4  # cạnh dài không quá 1024


def test_both_questions_share_the_time_limit_of_one_picture(monkeypatch):
    """Hai lượt hỏi không được cộng thành hai lần 60 giây: lượt sau chỉ còn phần giờ lượt trước để lại."""
    clock, left = [100.0], []

    def slow_post(url, json=None, timeout=None):
        if url.endswith("/api/chat"):
            left.append(timeout)
            clock[0] += 5
        return httpx.Response(200, json={"message": {"content": "{}"}}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", slow_post)
    monkeypatch.setattr(vision.time, "monotonic", lambda: clock[0])
    with pytest.raises(VisionError, match="sai cấu trúc"):
        OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b", timeout_s=7).describe(_png(), "image/png")
    assert left == [7, 2]
    with pytest.raises(VisionError, match="quá thời gian"):
        OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b", timeout_s=5).describe(_png(), "image/png")
    assert left == [7, 2, 5], "hết giờ thì không hỏi lượt sau"


def test_someone_on_the_roof_means_there_is_a_house():
    """Mô hình đếm được người trên mái nhưng đáp "không thấy nhà": nhà chỉ còn mái vẫn là ngập tới mái."""
    answer = as_answer(_ok(water_level=WaterLevel.NGAP_TOI_MAI), building_visible="không")
    assert answer["people_on_roof"] > 0
    assert read_answer(json.dumps(answer)).water_level is WaterLevel.NGAP_TOI_MAI


@pytest.mark.parametrize("zoom", [vision.WATER_ZOOM, vision.SCENE_ZOOM])
def test_zoomed_views_cover_the_whole_picture_in_order(zoom):
    """Ảnh đầu là toàn cảnh, bốn ảnh sau phủ kín ảnh gốc theo thứ tự trên trái, trên phải, dưới trái, dưới phải."""
    img = Image.new("RGB", (2000, 1000))
    corners = {(0, 0): (255, 0, 0), (1900, 0): (0, 255, 0), (0, 900): (0, 0, 255), (1900, 900): (255, 255, 0)}
    for at, colour in corners.items():
        img.paste(colour, (*at, at[0] + 100, at[1] + 100))
    out = io.BytesIO()
    img.save(out, "PNG")
    _, *zoomed = [Image.open(io.BytesIO(base64.b64decode(b))) for b in views(out.getvalue(), zoom)]
    spots = [(5, 5), (-5, 5), (5, -5), (-5, -5)]
    for view, (x, y), colour in zip(zoomed, spots, corners.values(), strict=True):
        pixel = view.getpixel((x % view.width, y % view.height))
        assert all(abs(a - b) < 40 for a, b in zip(pixel, colour, strict=True))


def test_model_labels_cover_every_internal_code():
    assert set(YES_NO_LABELS.values()) == set(TriState)
    assert set(SIGN_LABELS.values()) == set(RepostSign)
    for schema in (VISION_SCHEMA, WATER_SCHEMA):
        assert set(schema["required"]) == set(schema["properties"])


@pytest.mark.parametrize("missing", sorted([*VISION_SCHEMA["properties"], *WATER_SCHEMA["properties"]]))
def test_missing_field_is_an_error_not_a_default(missing):
    """Hợp đồng: không điền giá trị mặc định thay cho trường thiếu, kể cả số người."""
    answer = as_answer(_ok())
    assert read_answer(json.dumps(answer)) == _ok()
    del answer[missing]
    with pytest.raises(VisionError, match="sai cấu trúc"):
        read_answer(json.dumps(answer))


@pytest.mark.parametrize(
    ("people", "on_roof", "expected"),
    [(3, 1, TriState.CO), (3, 0, TriState.KHONG), (0, 0, TriState.KHONG), (None, 0, TriState.KHONG_RO)],
)
def test_on_roof_comes_from_the_count(people, on_roof, expected):
    answer = as_answer(_ok(), people_visible=people, people_on_roof=on_roof)
    assert read_answer(json.dumps(answer)).on_roof is expected


@pytest.mark.parametrize("people", [0, 1, None])
def test_more_people_on_the_roof_than_in_the_picture_is_a_contradiction(people):
    with pytest.raises(VisionError, match="mâu thuẫn"):
        read_answer(json.dumps(as_answer(_ok(), people_visible=people, people_on_roof=2)))


@pytest.mark.parametrize("bad", ["không phải json", "[]", "null", json.dumps({"water_level": "khong_ro"})])
def test_answer_that_is_not_the_schema_is_an_error(bad):
    with pytest.raises(VisionError, match="sai cấu trúc"):
        read_answer(bad)


def test_unknown_label_is_an_error():
    with pytest.raises(VisionError, match="sai cấu trúc"):
        read_answer(json.dumps(as_answer(_ok(), ground_under_water="hơi hơi")))


@pytest.mark.parametrize("level", list(WaterLevel))
def test_water_level_is_read_from_the_reference_objects(level):
    answer = as_answer(_ok(water_level=level, people_visible=1, on_roof=TriState.KHONG))
    assert read_answer(json.dumps(answer)).water_level is level
    assert set(WATER_ANSWERS) == set(WaterLevel)


def test_water_level_never_guesses_when_the_answers_disagree():
    """Mọi tổ hợp đều ra một bậc; không thấy nhà mà có nước, hoặc đất khô mà không thấy tường, thì là không rõ."""
    for building, ground, wall, door, sill in itertools.product((True, False), repeat=5):
        got = water_level(
            building_visible=building,
            ground_under_water=ground,
            wall_above_water=wall,
            bottom_of_door_visible=door,
            window_sill_above_water=sill,
        )
        unclear = (not building and ground) or (building and not ground and not wall)
        assert (got is WaterLevel.KHONG_RO) == unclear
        assert (got is WaterLevel.NGAP_TOI_MAI) == (building and ground and not wall)


def test_too_dark_to_count_people_means_the_water_level_is_unclear_too():
    answer = as_answer(_ok(), people_visible=None, people_on_roof=0, ground_under_water="không")
    assert read_answer(json.dumps(answer)).water_level is WaterLevel.KHONG_RO


@pytest.mark.parametrize("colour", [(6, 6, 8), (128, 120, 110), (255, 255, 255)], ids=["đen", "xám", "trắng"])
def test_blank_picture_goes_to_a_person_without_asking_the_model(monkeypatch, colour):
    """Ảnh đen kịt từng bị mô hình đọc thành "đất khô, không có ai"."""
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: pytest.fail("không được hỏi mô hình"))
    out = io.BytesIO()
    Image.new("RGB", (400, 300), colour).save(out, "PNG")
    with pytest.raises(VisionError, match="ảnh quá tối hoặc không có chi tiết"):
        OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b").describe(out.getvalue(), "image/png")


def test_ollama_vision_client_bad_json_is_vision_error(monkeypatch):
    monkeypatch.setattr(
        httpx,
        "post",
        lambda url, json=None, timeout=None: httpx.Response(
            200, json={"message": {"content": "{}"}}, request=httpx.Request("POST", url)
        ),
    )
    with pytest.raises(VisionError):
        OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b").describe(_png(), "image/png")


@pytest.mark.parametrize("model", ["gemma4:31b-cloud", "glm-4.6:cloud"])
def test_cloud_suffixed_vision_model_rejected(model):
    with pytest.raises(ValueError, match="cục bộ"):
        OllamaVisionClient("http://127.0.0.1:11434", model)


@pytest.mark.parametrize("url", ["https://ollama.com", "http://10.0.0.5:11434", "http://gpu-box:11434"])
def test_non_local_vision_url_rejected_by_settings(url):
    with pytest.raises(ValueError):
        Settings(vision_url=url)


def test_extra_local_host_allowed():
    s = Settings(vision_url="http://gpu-box:11434", local_hosts=["gpu-box"])
    assert s.vision_endpoint() == "http://gpu-box:11434"


def test_vision_url_defaults_to_ollama_url():
    s = Settings(ollama_url="http://127.0.0.1:11434")
    assert s.vision_endpoint() == "http://127.0.0.1:11434"


def test_make_vision_client_off_by_default():
    assert make_vision_client(Settings()) is None
    client = make_vision_client(Settings(vision_provider="ollama"))
    assert isinstance(client, OllamaVisionClient)
    assert client.provider == "ollama"


def test_no_cloud_vision_client_exists():
    import cuunan.extraction.vision as v

    src = open(v.__file__, encoding="utf-8").read()  # noqa: SIM115
    assert "anthropic" not in src.lower()
    assert "openai" not in src.lower()
    assert json.dumps(VisionFields.model_json_schema())  # lược đồ tuần tự hóa được
