"""Bộ giả lập trả lời điểm danh (F32 US7, research.md R-08) cho diễn tập và Chung kết, khi chưa có kênh thật.

Tất định theo hạt giống: cùng hạt giống và cùng danh sách hộ cho cùng câu trả lời, cùng độ trễ, cùng thứ tự (AC-F32-23).
Bộ sinh số chỉ phụ thuộc hạt giống và thứ tự mã hộ, không phụ thuộc mã đợt hay giờ máy. Phân bố [Mục tiêu] theo giả định
của research.md R-08: 55% "1", 15% "3", 8% "2", 5% câu khác, 17% im lặng; độ trễ 1–15 phút sau lúc tin được giao.
Câu "khác" lấy từ ``data/reference/checkin_sim_replies.json``: câu tổng hợp, không phải lời người thật.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

REPLIES_FILE = "checkin_sim_replies.json"
# (mã, xác suất cộng dồn): "khac" là một câu tự do lấy ngẫu nhiên trong tệp; "" là im lặng
_BUCKETS: tuple[tuple[str, float], ...] = (("1", 0.55), ("3", 0.70), ("2", 0.78), ("khac", 0.83), ("", 1.0))
MIN_DELAY_S, MAX_DELAY_S = 60, 900


@dataclass(frozen=True, slots=True)
class PlannedReply:
    household_id: str
    text: str
    due_at: datetime


def load_sentences(data_dirs: list[Path]) -> list[str]:
    """Câu "trả lời khác" của tệp đầu tiên tìm thấy; không có tệp nào thì một câu mặc định (bộ giả lập vẫn chạy)."""
    for d in data_dirs:
        path = d / "reference" / REPLIES_FILE
        if path.is_file():
            rows = json.loads(path.read_text(encoding="utf-8"))["replies"]
            return [str(r) for r in rows]
    return ["nha toi nuoc chua vao, de toi xem them roi bao lai"]


def plan_replies(
    targets: list[tuple[str, datetime]], seed: int, start: datetime, sentences: list[str]
) -> list[PlannedReply]:
    """``targets``: (mã hộ, lúc tin được giao). Mỗi hộ rút đúng ba số ngẫu nhiên, kể cả hộ im lặng, nên thêm hay bớt
    một hộ ở cuối danh sách không đổi câu trả lời của các hộ đứng trước."""
    rng = random.Random(seed)  # noqa: S311 - giả lập tất định cho diễn tập, không dùng cho bảo mật
    out: list[PlannedReply] = []
    for household_id, delivered_at in sorted(targets):
        roll, delay, pick = rng.random(), rng.randint(MIN_DELAY_S, MAX_DELAY_S), rng.randrange(len(sentences))
        kind = next(code for code, upto in _BUCKETS if roll < upto)
        if not kind:
            continue
        text = sentences[pick] if kind == "khac" else kind
        out.append(PlannedReply(household_id, text, max(start, delivered_at) + timedelta(seconds=delay)))
    return sorted(out, key=lambda p: (p.due_at, p.household_id))
