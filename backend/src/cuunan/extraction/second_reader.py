"""Người đọc thứ hai: một bộ phân loại chữ nhỏ soát lại những tin mà quy tắc xếp P3.

Quy tắc đọc theo từ và cảnh đã liệt kê, nên một người viết mới luôn có thể kể ca cấp cứu bằng cách nói chưa có trong danh
sách. Người đọc thứ hai không biết từ vựng nào: nó học từ các mẩu chữ của 420 tin phát triển (``eval/cases/doc-cap-cuu.yaml``),
nên sai theo kiểu khác với quy tắc. Khi quy tắc nói P3 mà người đọc thứ hai nghi có người đang nguy, hai bên bất đồng và tin
được đưa cho người trực đọc.

Giới hạn cố ý:

- chỉ có một việc: chuyển P3 thành "Cần người xem". Không đặt mức nào, không hạ mức nào, không đụng P1 và P2;
- không phải mô hình ngôn ngữ: hồi quy logistic trên n-gram đã băm, chạy tại chỗ bằng numpy, không gọi mạng, cùng tin cùng điểm;
- mặc định TẮT (``CUUNAN_SECOND_READER``): Vai A quyết Chung kết chạy chỉ quy tắc (24/12/2026), bật hay không là quyết định riêng.

Học lại và kiểm trọng số: ``eval/train_second_reader.py``."""

import json
import zlib
from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from pathlib import Path

import numpy as np

from cuunan.nlp.normalize import normalize_for_match

DIM = 1 << 16
WEIGHTS = Path(__file__).with_name("second_reader.npz")
CARD = Path(__file__).with_name("second_reader.json")


def features(text: str) -> np.ndarray:
    """Chỉ số các mẩu chữ có trong tin: 3–5 ký tự liền nhau (qua cả dấu cách), một, hai và ba từ liền nhau.

    Đọc trên dạng gấp của ``normalize_for_match`` (bỏ dấu, viết đủ teencode) nên cách gõ khác nhau cho cùng một điểm. Băm bằng
    CRC-32 vì ``hash`` của Python đổi theo từng tiến trình."""
    said = f" {normalize_for_match(text)} "
    words = said.split()
    grams = [f"c{said[i : i + n]}" for n in (3, 4, 5) for i in range(len(said) - n + 1)]
    grams += [f"w{w}" for w in words]
    grams += [f"b{a}_{b}" for a, b in pairwise(words)]
    grams += [f"t{a}_{b}_{c}" for a, b, c in zip(words, words[1:], words[2:], strict=False)]
    return np.unique(np.fromiter((zlib.crc32(g.encode()) % DIM for g in grams), dtype=np.int64))


@dataclass(frozen=True)
class SecondReader:
    weights: np.ndarray
    bias: float
    threshold: float
    version: str

    def suspicion(self, text: str) -> float:
        """Mức nghi có người đang nguy, 0 tới 1. Không phải xác suất đã hiệu chuẩn: không in ra như một tỷ lệ."""
        found = features(text)
        if not len(found):
            return 0.0
        z = float(self.weights[found].sum()) / float(np.sqrt(len(found))) + self.bias
        return float(1.0 / (1.0 + np.exp(-z)))

    def suspects(self, text: str) -> bool:
        return self.suspicion(text) >= self.threshold


@cache
def second_reader() -> SecondReader:
    """Trọng số đi kèm gói. Thiếu hay hỏng tệp thì báo lỗi ngay: đã bật mà không soát được thì không được im lặng."""
    card = json.loads(CARD.read_text(encoding="utf-8"))
    with np.load(WEIGHTS, allow_pickle=False) as stored:
        weights = np.zeros(DIM)
        weights[stored["index"].astype(np.int64)] = stored["weight"].astype(np.float64)
        bias = float(stored["bias"])
    return SecondReader(weights, bias, float(card["threshold"]), str(card["version"]))


__all__ = ["CARD", "DIM", "WEIGHTS", "SecondReader", "features", "second_reader"]
