"""Nhận dạng giọng nói trên máy của trung tâm (F20 T019, research.md R3–R6).

Âm thanh không rời máy: mô hình nạp từ thư mục cục bộ, không tải gì qua mạng. faster-whisper là gói tùy chọn (``--extra
asr``): thiếu gói hoặc thiếu thư mục mô hình thì ``Recogniser`` báo chưa sẵn sàng, tin thoại vẫn được giữ và chờ người nghe.
Giải mã âm thanh nằm ở ``audio_decode``, không dùng PyAV. ``Recogniser.recognise`` không bao giờ ném lỗi ra luồng tiếp nhận.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import math
import os
import threading
from collections.abc import Iterable, Sequence
from concurrent.futures import Future, wait
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import ConfigDict, Field

from cuunan.domain.enums import ResultSource
from cuunan.domain.models import Speaker, Strict, TranscriptSegment
from cuunan.extraction.audio_decode import (
    AsrTooLongError,
    Decoder,
    FfmpegRefusedError,
    NoDecoderError,
    import_faster_whisper,
)

log = logging.getLogger(__name__)

# Vì sao chưa có chữ; trùng giá trị với ``NeedsReviewReason``
UnheardReason = Literal["chua_bat_nhan_dang", "khong_nghe_ra", "tin_thoai_qua_lon", "khong_co_am_thanh"]
NOT_READY_VI = "Chưa bật nhận dạng giọng nói, tin thoại chờ người nghe"
MAX_SEGMENT_CHARS = 2000


class AsrHungError(RuntimeError):
    """Bộ nhận dạng không trả lời trong ``asr_timeout_s``."""


class AsrUnavailableError(RuntimeError):
    """Bộ nhận dạng không chạy được trên máy này (thiếu gói, hỏng mô hình): mọi tin đều gặp."""


class Recognition(Strict):
    """Kết quả thô của bộ nhận dạng: CHƯA che số điện thoại, chỉ sống trong bộ nhớ và trong bộ đệm ở thư mục trạng thái."""

    model_config = ConfigDict(frozen=True)

    duration_s: float = Field(gt=0, allow_inf_nan=False)
    segments: list[TranscriptSegment]


class AsrEngine(Protocol):
    name: str
    model_version: str
    params_version: str

    def transcribe(self, audio: bytes, max_seconds: float) -> Recognition: ...


@dataclass(frozen=True, slots=True)
class RawSegment:
    start_s: float
    end_s: float
    text: str
    confidence: float
    unclear: bool = False
    speaker: Speaker = "khong_ro"


def tidy(duration_s: float, segments: Iterable[RawSegment]) -> Recognition:
    """Đưa mốc giờ của bộ nhận dạng về đúng luật của ``Transcript``: theo thứ tự, không chồng nhau, không quá thời lượng.
    Đoạn dài bất thường là dấu hiệu bộ nhận dạng lặp câu: coi là không rõ lời."""
    out: list[TranscriptSegment] = []
    last = 0.0
    for s in sorted(segments, key=lambda s: s.start_s):
        start = min(max(s.start_s, last, 0.0), duration_s)
        end = max(min(s.end_s, duration_s), start + 0.01)
        text = " ".join(s.text.split())
        unclear = s.unclear or not any(c.isalnum() for c in text) or len(text) > MAX_SEGMENT_CHARS
        out.append(
            TranscriptSegment(
                start_s=round(start, 2),
                end_s=max(round(end, 2), round(start, 2) + 0.01),
                text="" if unclear else text,
                confidence=0.0 if unclear else min(max(s.confidence, 0.0), 1.0),
                speaker=s.speaker,
                unclear=unclear,
            )
        )
        last = out[-1].end_s
    return Recognition(duration_s=duration_s, segments=out)


# ---------------------------------------------------------------- faster-whisper
class FasterWhisperEngine:
    """Whisper hoặc PhoWhisper đã đổi sang CTranslate2, chạy bằng faster-whisper trên CPU (research.md R3, R5)."""

    name = "faster_whisper"
    # Đổi tham số nào ở ``transcribe`` thì đổi số này: nó nằm trong khóa bộ đệm
    PARAMS = "r5.2"
    NO_SPEECH = 0.6  # ngưỡng mặc định của Whisper
    COMPRESSION = 2.4

    def __init__(self, model_dir: Path, compute_type: str = "int8", ffmpeg: Path | None = None) -> None:
        if (why := self.missing(model_dir)) is not None:
            raise AsrUnavailableError(why)
        try:
            self._decode = Decoder(ffmpeg)
        except FfmpegRefusedError as exc:
            raise AsrUnavailableError(str(exc)) from exc
        self._dir, self._compute = model_dir, compute_type
        with (model_dir / "model.bin").open("rb") as weights:
            self.model_version = f"{model_dir.name}@{hashlib.file_digest(weights, 'sha256').hexdigest()[:12]}"
        self.params_version = f"{self.PARAMS}+{compute_type}"
        self._model: Any = None
        self._busy = threading.Lock()  # một tin một lúc: phiên âm song song chỉ làm cả hai chậm

    @property
    def reads_compressed(self) -> bool:
        return self._decode.reads_compressed

    @staticmethod
    def missing(model_dir: Path | None) -> str | None:
        """Thiếu gì để chạy; ``None`` khi đủ."""
        if importlib.util.find_spec("faster_whisper") is None:
            return "chưa cài gói faster-whisper"
        if model_dir is None or not (model_dir / "model.bin").is_file():
            return "không thấy thư mục mô hình (CUUNAN_ASR_MODEL_DIR)"
        absent = [n for n in ("config.json", "tokenizer.json") if not (model_dir / n).is_file()]
        if not any(model_dir.glob("vocabulary.*")):
            absent.append("vocabulary")
        return f"thư mục mô hình thiếu tệp: {', '.join(absent)}" if absent else None

    @staticmethod
    def _self_test(model: Any) -> None:
        """Lỗi làm hỏng mọi tin phải dừng bộ nhận dạng ngay lúc nạp, không để từng tin mang nhãn "không nghe ra"."""
        needs, makes = model.model.n_mels, len(model.feature_extractor.mel_filters)
        if needs != makes:
            raise AsrUnavailableError(
                f"mô hình cần {needs} dải mel nhưng đang tạo {makes}: kiểm preprocessor_config.json"
            )

    def _load(self) -> Any:
        if self._model is None:
            os.environ["HF_HUB_OFFLINE"] = "1"  # trước khi nạp gói: thư viện đọc biến này lúc nạp
            try:
                model = import_faster_whisper().WhisperModel(
                    str(self._dir), device="cpu", compute_type=self._compute, local_files_only=True
                )
                self._self_test(model)
            except AsrUnavailableError:
                raise
            except Exception as exc:
                raise AsrUnavailableError(f"không nạp được mô hình ({type(exc).__name__})") from exc
            self._model = model
        return self._model

    def transcribe(self, audio: bytes, max_seconds: float) -> Recognition:
        with self._busy:
            model = self._load()
            segments, info = model.transcribe(
                self._decode(audio, max_seconds),
                language="vi",
                beam_size=5,
                temperature=0.0,
                vad_filter=True,
                condition_on_previous_text=False,
                word_timestamps=True,
            )
            if info.duration > max_seconds:
                raise AsrTooLongError  # ``segments`` là bộ sinh: chưa giải mã gì
            return tidy(info.duration, [self._segment(s) for s in segments])

    def _segment(self, s: Any) -> RawSegment:
        logs = [math.log(max(w.probability, 1e-6)) for w in s.words or ()]
        sure = math.exp(sum(logs) / len(logs)) if logs else math.exp(s.avg_logprob)
        return RawSegment(
            start_s=s.start,
            end_s=s.end,
            text=s.text,
            confidence=sure * (1 - s.no_speech_prob),
            unclear=s.no_speech_prob > self.NO_SPEECH or s.compression_ratio > self.COMPRESSION,
        )


# ---------------------------------------------------------------- bộ đệm
class AsrCache:
    """Bản phiên âm theo mã băm âm thanh, tên mô hình và phiên bản tham số. Có chữ của người dân nên tệp nằm trong thư mục
    trạng thái, không bao giờ vào kho mã; xóa âm thanh thì xóa luôn mục của nó."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._lock = threading.Lock()
        self._rows: dict[str, Recognition] = {}
        self._stale = False  # tệp trên đĩa còn chữ mà ``_rows`` đã bỏ
        if path is None:
            return
        path.with_suffix(".part").unlink(missing_ok=True)  # lần trước tắt giữa lúc ghi
        if not path.exists():
            return
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            self._rows = {k: Recognition.model_validate(v) for k, v in raw.items()}
        except (OSError, ValueError, AttributeError) as exc:  # bộ đệm chỉ để nhanh: hỏng thì phiên âm lại
            self._stale = True
            log.warning("bộ đệm phiên âm hỏng, bỏ qua (%s)", type(exc).__name__)

    def __len__(self) -> int:
        return len(self._rows)

    @staticmethod
    def key(sha256: str, engine: AsrEngine) -> str:
        return f"{sha256}|{engine.model_version}|{engine.params_version}"

    def get(self, key: str) -> Recognition | None:
        with self._lock:
            return self._rows.get(key)

    def put(self, key: str, value: Recognition) -> None:
        with self._lock:
            self._rows[key] = value
            self._write()

    def forget(self, sha256: str = "") -> bool:
        """Bỏ mọi bản phiên âm của một âm thanh; không nêu âm thanh nào thì bỏ hết. ``False``: tệp trên đĩa chưa ghi lại
        được, nên còn chữ đã bỏ; gọi lại thì ghi lại."""
        with self._lock:
            gone = [k for k in self._rows if k.startswith(sha256)]
            for k in gone:
                del self._rows[k]
            if gone or self._stale:
                self._write()
            return not self._stale

    def _write(self) -> None:
        if self._path is None:
            return
        self._stale = True
        body = json.dumps({k: v.model_dump(mode="json") for k, v in self._rows.items()}, ensure_ascii=False)
        part = self._path.with_suffix(".part")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            part.write_text(body, encoding="utf-8")
            os.replace(part, self._path)
            self._stale = False
        except OSError as exc:
            log.warning("không ghi được bộ đệm phiên âm (%s)", type(exc).__name__)


# ---------------------------------------------------------------- mặt dùng chung
@dataclass(frozen=True, slots=True)
class Heard:
    """Một lần nghe. ``unheard`` khác ``None``: không có chữ nào dùng được, tin cần người nghe."""

    engine: str
    model_version: str
    params_version: str
    source: Literal[ResultSource.LIVE, ResultSource.CACHED] = ResultSource.LIVE
    duration_s: float | None = None
    segments: Sequence[TranscriptSegment] = ()
    unheard: UnheardReason | None = None


class Recogniser:
    """Bộ nhận dạng cùng bộ đệm, dùng chung cho mọi phiên của trung tâm. Gọi NGOÀI khóa kho: một tin có thể mất nhiều giây."""

    def __init__(
        self,
        engine: AsrEngine | None = None,
        cache: AsrCache | None = None,
        *,
        configured: str = "none",
        problem: str | None = None,
        max_seconds: float = 120,
        max_bytes: int = 10_000_000,
        timeout_s: float = 300,
    ) -> None:
        self._engine = engine
        self._cache = cache if cache is not None else AsrCache()
        self._configured = engine.name if engine is not None else configured
        self._problem = problem
        self._max_seconds, self._max_bytes, self._timeout_s = max_seconds, max_bytes, timeout_s
        self._hung: Future[Recognition] | None = None  # lần nghe quá hạn mà bộ nhận dạng chưa nhả

    @property
    def ready(self) -> bool:
        return self._engine is not None and self._why_not() is None

    def _why_not(self) -> str | None:
        if self._hung is not None and not self._hung.done():
            return "bộ nhận dạng không trả lời"
        return self._problem

    def takes(self, size: int) -> bool:
        """Sẽ thử nghe một tệp cỡ này; ``False`` thì bên nhận biết ngay là phải chờ người nghe."""
        return self.ready and size <= self._max_bytes

    def status(self) -> dict[str, Any]:
        """Phần ``asr`` của ``/health``. ``reason`` là câu cho người vận hành, ``note`` là câu bàn trực hiện."""
        return {
            "engine": self._configured,
            "model_version": self._engine.model_version if self._engine is not None else None,
            "ready": self.ready,
            "cache_entries": len(self._cache),
            "reason": self._why_not(),
            "note": None if self.ready else NOT_READY_VI,
        }

    def forget(self, sha256: str = "") -> bool:
        return self._cache.forget(sha256)

    def _transcribe(self, engine: AsrEngine, audio: bytes) -> Recognition:
        """Chạy bộ nhận dạng ở luồng riêng và chỉ chờ có hạn: thư viện treo thì tin thoại phải tới tay người."""
        job: Future[Recognition] = Future()

        def run() -> None:
            try:
                job.set_result(engine.transcribe(audio, self._max_seconds))
            except BaseException as exc:
                job.set_exception(exc)

        threading.Thread(target=run, name="cuunan-asr", daemon=True).start()
        if not wait([job], self._timeout_s).done:
            self._hung = job
            log.error("nhận dạng giọng nói không trả lời sau %g giây", self._timeout_s)
            raise AsrHungError
        return job.result()

    def recognise(self, audio: bytes, sha256: str) -> Heard:
        engine = self._engine
        if engine is None or not self.ready:
            return Heard(self._configured, "-", "-", unheard="chua_bat_nhan_dang")
        made_by = (engine.name, engine.model_version, engine.params_version)
        if len(audio) > self._max_bytes:
            return Heard(*made_by, unheard="tin_thoai_qua_lon")
        key = AsrCache.key(sha256, engine)
        source = ResultSource.CACHED
        found = self._cache.get(key)
        if found is None:
            source = ResultSource.LIVE
            try:
                found = self._transcribe(engine, audio)
                if found.duration_s > self._max_seconds:
                    raise AsrTooLongError
            except AsrTooLongError:
                return Heard(*made_by, unheard="tin_thoai_qua_lon")
            except NoDecoderError:
                # Tệp nén mà máy chưa có FFmpeg: chưa nghe tin này, các tin WAV vẫn nghe được
                log.warning("chưa giải mã được dạng âm thanh này: cần CUUNAN_ASR_FFMPEG")
                return Heard(engine.name, "-", "-", unheard="chua_bat_nhan_dang")
            except AsrUnavailableError as exc:
                self._problem = str(exc)
                log.error("nhận dạng giọng nói ngừng: %s", exc)
                return Heard(*made_by, unheard="chua_bat_nhan_dang")
            except Exception as exc:  # tệp hỏng, thư viện lỗi: tin vẫn được giữ, chờ người nghe
                log.warning("không phiên âm được tin thoại (%s)", type(exc).__name__)
                return Heard(*made_by, unheard="khong_nghe_ra")
            self._cache.put(key, found)
        said = any(s.text for s in found.segments if not s.unclear)
        return Heard(*made_by, source, found.duration_s, found.segments, None if said else "khong_nghe_ra")


def open_recogniser(
    engine: str,
    *,
    model_dir: Path | None = None,
    compute_type: str = "int8",
    ffmpeg: Path | None = None,
    cache_path: Path | None = None,
    max_seconds: float = 120,
    max_bytes: int = 10_000_000,
    timeout_s: float = 300,
) -> Recogniser:
    """Bộ nhận dạng theo cấu hình. Không bao giờ ném lỗi: thiếu gói hay thiếu mô hình thì chạy ở trạng thái chưa bật."""
    made: AsrEngine | None = None
    problem: str | None = None
    if engine == FasterWhisperEngine.name:
        try:
            problem = FasterWhisperEngine.missing(model_dir)
            if problem is None and model_dir is not None:
                made = FasterWhisperEngine(model_dir, compute_type, ffmpeg)
        except AsrUnavailableError as exc:
            problem = str(exc)
        except OSError as exc:
            problem = f"không đọc được mô hình ({type(exc).__name__})"
        if problem is not None:
            log.warning("nhận dạng giọng nói chưa bật: %s", problem)
    return Recogniser(
        made,
        AsrCache(cache_path),
        configured=engine,
        problem=problem,
        max_seconds=max_seconds,
        max_bytes=max_bytes,
        timeout_s=timeout_s,
    )
