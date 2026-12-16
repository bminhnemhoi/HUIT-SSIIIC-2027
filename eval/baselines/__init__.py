"""Các đường cơ sở máy và nhóm người (F24 T041, T042, AC-F24-22; ``eval/PROTOCOL.md`` mục 4).

Mỗi đường cơ sở nhận cùng kịch bản và trả các dòng cùng dạng với ``cuunan-replay --rows``, nên đi qua đúng một script
chỉ số (``eval/metrics.py``). Không đường cơ sở nào gọi mã xếp mức hay gộp trùng của sản phẩm. Đường cơ sở chưa chạy
được ném ``BaselineUnavailableError`` kèm lý do; bảng so sánh in lý do đó, không bỏ im lặng.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from cuunan.replay.scenario import Scenario, ScenarioMessage

Rows = list[dict[str, Any]]
_ORDER = {"P1": 0, "P2": 1, "P3": 2, None: 3}


class BaselineUnavailableError(RuntimeError):
    """Đường cơ sở chưa chạy được; thông điệp là lý do in trong bảng."""


def rows_from_levels(scenario: Scenario, level_of: Callable[[ScenarioMessage], str | None]) -> Rows:
    """Dòng chấm của một cách xếp mức không gộp trùng: mỗi tin là một mục, hàng đợi xếp theo mức rồi tới giờ đến."""
    levels = {m.msg_id: level_of(m) for m in scenario.messages}
    queue = sorted(
        range(len(scenario.messages)), key=lambda i: (_ORDER[levels[scenario.messages[i].msg_id]], i)
    )
    rank = {scenario.messages[i].msg_id: place for place, i in enumerate(queue)}
    out: Rows = []
    for order, m in enumerate(scenario.messages):
        gold = scenario.labels.get(m.msg_id)
        if gold is None:
            continue
        out.append(
            {
                "msg_id": m.msg_id,
                "order": order,
                "gold_incident": gold.get("incident_id") or m.msg_id,
                "gold_urgency": gold.get("urgency"),
                "gold_false_or_stale": bool(gold.get("is_false_or_stale")),
                "level": levels[m.msg_id],
                "abstained": False,
                "suspect": False,
                "system_cluster": m.msg_id,
                "final_level": levels[m.msg_id],
                "queue_rank": rank[m.msg_id],
            }
        )
    return out


def run_arrival_order(scenario: Scenario) -> Rows:
    """B1: xử lý theo thứ tự đến, không xếp mức, không gộp trùng."""
    return rows_from_levels(scenario, lambda _: None)


def run_keyword(scenario: Scenario) -> Rows:
    """B2: xếp mức theo danh sách từ khóa."""
    from eval.baselines.keyword import level_of

    return rows_from_levels(scenario, lambda m: level_of(m.text))


def run_llm_zero_shot(scenario: Scenario) -> Rows:
    """B4: mô hình ngôn ngữ cục bộ tự chọn mức, không ví dụ, không luật sàn."""
    from eval.baselines.llm_zero_shot import run

    return run(scenario)


def _unavailable(reason: str) -> Callable[[Scenario], Rows]:
    def run(_: Scenario) -> Rows:
        raise BaselineUnavailableError(reason)

    return run


@dataclass(frozen=True, slots=True)
class Baseline:
    key: str
    label_vi: str
    run: Callable[[Scenario], Rows]
    ranks: bool = True  # False: không xếp mức, các chỉ số về mức ghi "không áp dụng"
    merges: bool = False
    needs_model: bool = False


BASELINES: tuple[Baseline, ...] = (
    Baseline("thu-tu-den", "B1 Thứ tự đến", run_arrival_order, ranks=False),
    Baseline("tu-khoa", "B2 Từ khóa", run_keyword),
    Baseline(
        "phan-loai-cong-dong",
        "B3 Mô hình phân loại tiếng Việt",
        _unavailable(
            "chưa huấn luyện: tập phát triển chỉ có 77 tin, chưa đủ để tinh chỉnh phobert-base (MIT) mà không học thuộc"
        ),
    ),
    Baseline("llm-truc-tiep", "B4 Mô hình ngôn ngữ tự xếp mức", run_llm_zero_shot, needs_model=True),
    Baseline(
        "nhom-nguoi",
        "B5 Nhóm người",
        _unavailable("chưa đo: cần 3–5 người tham gia và văn bản đồng ý"),
    ),
)
