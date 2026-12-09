"""Kiểm chứng & gộp trùng: tin → sự vụ, sổ bằng chứng, điểm tin cậy C."""

from cuunan.fusion.dedup import Deduplicator, MatchResult, household_keys, merge_into, new_incident
from cuunan.fusion.evidence import callback_evidence, credibility, evidence_for_report

__all__ = [
    "Deduplicator",
    "MatchResult",
    "callback_evidence",
    "credibility",
    "evidence_for_report",
    "household_keys",
    "merge_into",
    "new_incident",
]
