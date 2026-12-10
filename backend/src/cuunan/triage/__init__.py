"""Tầng L1 — xếp ưu tiên bằng quy tắc + công thức đa tiêu chí (không phải LLM)."""

from cuunan.triage.scoring import (
    CRITERIA_VI,
    ILLUSTRATIVE_ZONE_RULE,
    LIFE_RULES,
    WEIGHTS,
    actionability,
    criteria,
    sort_key,
    triage,
)

__all__ = [
    "CRITERIA_VI",
    "ILLUSTRATIVE_ZONE_RULE",
    "LIFE_RULES",
    "WEIGHTS",
    "actionability",
    "criteria",
    "sort_key",
    "triage",
]
