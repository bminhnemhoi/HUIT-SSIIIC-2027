"""Thẻ mô tả từng kịch bản phát được ở màn Diễn tập (F04 T049): vai trò tập, trạng thái rà nhãn, khoảng giờ và kênh gốc mô
phỏng.

Chỉ đếm và đọc siêu dữ liệu, không trả lời văn hay nhãn của tin nào. Kịch bản giữ riêng không bao giờ được mở ở đây
(``playable_scenarios`` loại ra trước khi đọc tin). Kịch bản hỏng thì bỏ qua: ``POST /api/replay/start`` đã trả 422 và nói lý do.
"""

from __future__ import annotations

from collections import Counter
from datetime import timedelta
from pathlib import Path
from typing import Any

from cuunan.replay.evaluate import dataset_header
from cuunan.replay.frozen import playable_scenarios
from cuunan.replay.scenario import Scenario, load_scenario


def scenario_card(scenario: Scenario) -> dict[str, Any]:
    """Mô tả một kịch bản đã nạp. ``last_message_at`` là mốc xa nhất còn tin để tua tới; ``offsets_s`` là giờ của từng tin
    (giây từ giờ gốc, theo thứ tự phát) để màn Diễn tập vẽ nhịp tin và nói trước bao nhiêu tin sẽ vào khi tua."""
    header = dataset_header(scenario)
    channels = Counter(m.origin_channel.value for m in scenario.messages)
    offsets = [m.t_offset_s for m in scenario.messages]
    return {
        "scenario_id": scenario.scenario_id,
        "title": str(scenario.meta.get("title") or scenario.scenario_id),
        "synthetic": scenario.meta.get("synthetic") is True,
        "dataset_role": header["dataset_role"],
        "label_review_status": header["label_review_status"],
        "warning_vi": header["warning"],
        "base_time": scenario.base_time.isoformat(),
        "last_message_at": (scenario.base_time + timedelta(seconds=max(offsets, default=0))).isoformat(),
        "message_count": len(scenario.messages),
        "origin_channels": dict(channels.most_common()),
        "offsets_s": offsets,
    }


def scenario_cards(data_dir: Path) -> list[dict[str, Any]]:
    cards = []
    for name in playable_scenarios(data_dir):
        try:
            cards.append(scenario_card(load_scenario(data_dir, name)))
        except (OSError, ValueError, LookupError, TypeError, AttributeError):
            continue
    return cards
