"""So khớp theo nghĩa cho bộ gộp trùng (F09 US8 — T043, AC-F09-21, FR-019, research R7).

Hai người thân tả cùng một nhà bằng chữ khác nhau ("nước ngập tới nóc", "ngập hết mái, cả nhà leo lên nóc") thì độ
giống từ ngữ gần như bằng 0. Vector nhúng tính CỤC BỘ kéo cặp đó lên vùng biên để người trực xem.

* Vector chỉ tính ở ``prepare``, gọi ngoài khóa kho trước khi gộp. ``signature`` và ``similarity`` chỉ đọc bộ đệm nên
  chạy được dưới khóa.
* Văn bản không rời máy: bộ nhúng có ``cloud`` thì không bao giờ được gọi (AG6, AG7). Khóa bộ đệm là mã băm của văn
  bản đã che tên và số; văn bản gốc không được giữ lại.
* Mô hình vắng hay lỗi thì so bằng cụm 3 ký tự trên chữ đã bỏ dấu, không ném lỗi, không chặn tin.

Độ giống trả về đã trừ mức nền: hai tin kêu cứu bất kỳ đều nói "nước", "ngập", "cứu", nên độ giống thô của chúng đã cao.
"""

from __future__ import annotations

import hashlib
import logging
import math
from array import array
from collections import OrderedDict
from collections.abc import Sequence
from dataclasses import dataclass
from threading import Lock
from typing import Literal, Protocol

import httpx

from cuunan.extraction.llm import LlmError, OllamaLocality
from cuunan.nlp.normalize import mask_for_external, normalize_for_match

log = logging.getLogger(__name__)

# Mức nền của độ giống thô, dưới mức này coi như không giống. Đặt tay, CHƯA hiệu chỉnh trên tập giữ riêng [Mục tiêu].
VECTOR_FLOOR = 0.6
GRAM_FLOOR = 0.4
GRAM_SIZE = 3
CACHE_SIZE = 4096  # khoảng 32 MB với vector 1.024 chiều

SimilaritySource = Literal["nhung", "chuoi"]


class Embedder(Protocol):
    """Mô hình nhúng. ``cloud``: văn bản rời máy này (khi đó không dùng)."""

    model: str

    @property
    def cloud(self) -> bool: ...

    def embed(self, texts: Sequence[str]) -> list[list[float]]: ...


class OllamaEmbedder(OllamaLocality):
    """``POST /api/embed`` của Ollama trên máy này."""

    def __init__(self, url: str, model: str, timeout_s: float) -> None:
        self._url = url.rstrip("/")
        self.model = model
        self._timeout = timeout_s
        self._init_locality(self._url, model, timeout_s)

    def embed(self, texts: Sequence[str]) -> list[list[float]]:
        self._confirm_here_before_sending()  # PR #208: chỉ gửi khi Ollama đã xác nhận mô hình chạy ở máy này
        body = {"model": self.model, "input": list(texts)}
        try:
            resp = httpx.post(f"{self._url}/api/embed", json=body, timeout=self._timeout)
            resp.raise_for_status()
            vectors = [[float(x) for x in v] for v in resp.json()["embeddings"]]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise LlmError(f"ollama embed: {type(exc).__name__}") from exc
        if len(vectors) != len(texts):
            raise LlmError("ollama embed: số vector khác số văn bản")
        return vectors


@dataclass(frozen=True, slots=True)
class Signature:
    """Dấu nghĩa của một tin: vector đơn vị (nếu đã tính) và tập cụm ký tự."""

    vector: array[float] | None
    grams: frozenset[str]


@dataclass(frozen=True, slots=True)
class Similarity:
    score: float  # 0..1, đã trừ mức nền
    source: SimilaritySource


def _grams(text: str) -> frozenset[str]:
    s = f" {normalize_for_match(text)} "
    return frozenset(s[i : i + GRAM_SIZE] for i in range(len(s) - GRAM_SIZE + 1))


def _above(raw: float, floor: float) -> float:
    return round(min(max((raw - floor) / (1 - floor), 0.0), 1.0), 3)


def _unit(values: Sequence[float]) -> array[float] | None:
    norm = math.hypot(*values)
    if not values or not math.isfinite(norm) or norm == 0:
        return None
    return array("d", (v / norm for v in values))


class SemanticMatcher:
    def __init__(self, embedder: Embedder | None, *, cache_size: int = CACHE_SIZE) -> None:
        self._embedder = embedder
        self._size = cache_size
        self._vectors: OrderedDict[str, array[float]] = OrderedDict()
        self._lock = Lock()  # ``prepare`` chạy song song ở nhiều luồng tiếp nhận

    def _key(self, masked: str) -> str:
        model = self._embedder.model if self._embedder is not None else ""
        return hashlib.sha256(f"{model}|{masked}".encode()).hexdigest()

    def prepare(self, text: str) -> bool:
        """Tính và nhớ vector của tin. Gọi NGOÀI khóa kho. Trả ``False`` khi phải dùng đường lui."""
        if self._embedder is None or self._embedder.cloud:
            return False
        masked = mask_for_external(text)
        key = self._key(masked)
        with self._lock:
            if key in self._vectors:
                self._vectors.move_to_end(key)
                return True
        try:
            vector = _unit(self._embedder.embed([masked])[0])
        except Exception as exc:  # mô hình nhúng chỉ là tín hiệu phụ: hỏng kiểu gì cũng không được chặn tin
            log.warning("bộ nhúng %s lỗi (%s): so theo chuỗi ký tự", self._embedder.model, type(exc).__name__)
            return False
        if vector is None:
            return False
        with self._lock:
            self._vectors[key] = vector
            while len(self._vectors) > self._size:
                self._vectors.popitem(last=False)
        return True

    def signature(self, text: str) -> Signature:
        """Dấu nghĩa từ bộ đệm; không gọi mô hình."""
        vector = None
        if self._embedder is not None:
            with self._lock:
                vector = self._vectors.get(self._key(mask_for_external(text)))
        return Signature(vector, _grams(text))

    @staticmethod
    def similarity(a: Signature, b: Signature) -> Similarity:
        if a.vector is not None and b.vector is not None and len(a.vector) == len(b.vector):
            return Similarity(_above(math.sumprod(a.vector, b.vector), VECTOR_FLOOR), "nhung")
        total = len(a.grams) + len(b.grams)
        dice = 2 * len(a.grams & b.grams) / total if total else 0.0
        return Similarity(_above(dice, GRAM_FLOOR), "chuoi")
