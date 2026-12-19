"""Tầng L1 — xếp ưu tiên bằng quy tắc + công thức đa tiêu chí (không phải LLM)."""

from cuunan.triage.scoring import (
    CRITERIA_VI,
    HIGH_URGENCY_RULE,
    ILLUSTRATIVE_ZONE_RULE,
    LIFE_RULES,
    MODEL_ONLY_RULE,
    TRIAGE_MODEL_VERSION,
    WEIGHTS,
    actionability,
    criteria,
    sort_key,
    triage,
)

__all__ = [
    "CRITERIA_VI",
    "HIGH_URGENCY_RULE",
    "ILLUSTRATIVE_ZONE_RULE",
    "LIFE_RULES",
    "MODEL_ONLY_RULE",
    "TRIAGE_MODEL_VERSION",
    "WEIGHTS",
    "actionability",
    "criteria",
    "sort_key",
    "triage",
]
