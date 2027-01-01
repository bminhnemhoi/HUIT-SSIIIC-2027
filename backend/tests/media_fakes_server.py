"""Máy chủ thật với bộ nghe và bộ xem ảnh GIẢ, chỉ cho kiểm thử trình duyệt của F20 và F21 (``web/e2e/voice-intake.spec.ts``,
``web/e2e/image-evidence.spec.ts``).

Mọi thứ khác là mã chạy thật: cổng tiếp nhận, kho âm thanh, quyền nghe, cờ đọc lại, cờ ảnh, nhật ký. Hai bộ giả thay cho mô
hình không có trên máy kiểm thử; không bật được bằng cấu hình, như ``tests/asr_tools.py``. Lời thoại dưới đây là câu tổng
hợp, chọn theo ĐỘ DÀI của tệp WAV gửi lên (một nốt nhạc, không có giọng người). Không dùng kết quả ở đây để nói về độ chính
xác nhận dạng giọng hay đọc ảnh.

Chạy trong ``backend/``: ``uv run python -m tests.media_fakes_server`` (dữ liệu nằm trong thư mục tạm, tắt là hết).
"""

from __future__ import annotations

import io
import os
import tempfile
import wave
from pathlib import Path
from typing import Any

from cuunan.config import get_settings
from cuunan.extraction.asr import RawSegment, Recogniser, Recognition, tidy
from cuunan.extraction.image_models import TriState, VisionFields, WaterLevel

# (người nói, câu, độ tin cậy); câu trống là đoạn không nghe rõ
CALLS: dict[int, list[tuple[str, str, float]]] = {
    1: [
        ("tong_dai_vien", "Ban chỉ huy xã nghe, bà con cần gì ạ?", 0.97),
        (
            "nguoi_goi",
            "Cứu với, nhà tui ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, nước lên tới cổ rồi",
            0.92,
        ),
        ("nguoi_goi", "Nhà có năm à không sáu người đang kẹt trên gác", 0.55),
        ("khong_ro", "", 0.0),
    ],
    2: [("nguoi_goi", "Nước vô nhà rồi, nhà ở (nhiễu) xã Hòa Thịnh, có 2 người", 0.9)],
}


class ScriptedAsr:
    """Trả lời thoại viết sẵn theo số giây của tệp WAV; tệp khác thì không nghe ra chữ nào."""

    name = "gia-lap"
    model_version = "loi-thoai-viet-san"
    params_version = "kiem-thu"

    def transcribe(self, audio: bytes, max_seconds: float) -> Recognition:
        del max_seconds
        with wave.open(io.BytesIO(audio)) as f:
            seconds = f.getnframes() / f.getframerate()
        said = CALLS.get(round(seconds), [])
        step = seconds / max(len(said), 1)
        return tidy(
            seconds,
            [
                RawSegment(i * step, (i + 1) * step, text, sure, unclear=not text, speaker=who)  # type: ignore[arg-type]
                for i, (who, text, sure) in enumerate(said)
            ],
        )


class ScriptedVision:
    """Luôn "thấy" một mái nhà ngập có hai người, dù ảnh gửi lên là gì."""

    provider = "fake"

    def model_name(self) -> str:
        return "mo-ta-viet-san"

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields:
        del image_bytes, mime
        return VisionFields(
            water_level=WaterLevel.NGAP_TOI_MAI,
            people_visible=2,
            on_roof=TriState.CO,
            boat_visible=TriState.KHONG,
            structural_damage=TriState.KHONG_RO,
            scene_vi="Nhà một tầng ngập tới mái, hai người ngồi trên mái tôn.",
            confidence=0.85,
        )


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="cuunan-media-fakes-", ignore_cleanup_errors=True) as tmp:
        for name, sub in {
            "CUUNAN_STATE_DIR": "state",
            "CUUNAN_MEDIA_DIR": "media",
            "CUUNAN_VISION_CACHE": "vision.json",
            "CUUNAN_ASR_CACHE_PATH": "asr.json",
        }.items():
            os.environ[name] = str(Path(tmp) / sub)
        os.environ.update(CUUNAN_MODE="OFFLINE", CUUNAN_LLM_PROVIDER="none")
        get_settings.cache_clear()  # đã đọc một lần lúc nạp mô-đun, khi chưa có thư mục tạm

        from cuunan.api.main import run
        from cuunan.service import center

        def scripted(_engine: str, *, cache_path: Path | None = None, **_: Any) -> Recogniser:
            from cuunan.extraction.asr import AsrCache

            return Recogniser(ScriptedAsr(), AsrCache(cache_path))

        assert get_settings().vision_cache.is_relative_to(tmp), "dữ liệu giả không được ghi vào kho mã"
        center.open_recogniser = scripted  # type: ignore[assignment]
        center.make_vision_client = lambda _settings: ScriptedVision()  # type: ignore[assignment]
        run()


if __name__ == "__main__":
    main()
