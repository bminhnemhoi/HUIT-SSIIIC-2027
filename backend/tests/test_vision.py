"""Bộ mô tả ảnh cục bộ (F21 T015 phần đơn vị, T017, T029; contracts/vision-output.md).

Viết thay Vai C (Minh, 16/12/2026); chủ F21 rà lại.
"""

from __future__ import annotations

import base64
import io
import json
from datetime import UTC, datetime

import httpx
import pytest
from PIL import Image

from cuunan.config import Settings
from cuunan.domain.enums import ResultSource
from cuunan.extraction.image_models import (
    VISION_PROMPT_VERSION,
    ImageAttachment,
    TriState,
    VisionFields,
    WaterLevel,
)
from cuunan.extraction.vision import (
    FakeVisionClient,
    OllamaVisionClient,
    VisionCache,
    VisionError,
    describe_image,
    make_vision_client,
)

AT = datetime(2025, 11, 19, 21, 0, tzinfo=UTC)


def _png(w: int = 2000, h: int = 1000) -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (w, h), (20, 90, 160)).save(out, "PNG")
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
    seen = {}

    def fake_post(url, json=None, timeout=None):
        seen["url"], seen["body"], seen["timeout"] = url, json, timeout
        return httpx.Response(
            200,
            json={"message": {"content": _ok().model_dump_json()}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx, "post", fake_post)
    client = OllamaVisionClient("http://127.0.0.1:11434", "gemma4:e4b", timeout_s=7)
    fields = client.describe(_png(), "image/png")
    assert fields.on_roof is TriState.CO
    assert seen["url"] == "http://127.0.0.1:11434/api/chat"
    assert seen["timeout"] == 7
    body = seen["body"]
    assert body["format"] == VisionFields.model_json_schema()
    assert body["options"] == {"temperature": 0}
    sent = Image.open(io.BytesIO(base64.b64decode(body["messages"][1]["images"][0])))
    assert max(sent.size) <= 1024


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
