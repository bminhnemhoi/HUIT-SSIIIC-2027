"""Mẫu nhận diện dữ liệu cá nhân dùng chung (``policy/pii_patterns.py``, F18 T038): một chỗ đặt mẫu số, mã nội bộ không
bị nhầm là số điện thoại, và số thật vẫn bị bắt dù đứng ngay sau chữ hay dấu gạch. Chỉ số tổng hợp 0900000xxx."""

from __future__ import annotations

import json

import pytest

from cuunan.domain.enums import ActorKind, Priority, ResultSource, Verdict
from cuunan.domain.models import ProposedAction, TriageDecision
from cuunan.policy.pii_patterns import has_phone_or_email
from cuunan.policy.rules.pol_003_cloud_pii import evaluate
from cuunan.triage.rationale import gate_rationale


# Mã do ``new_id`` sinh: tiền tố đóng và đúng 10 chữ số hệ 16. Mã toàn chữ số từng bị coi là SĐT.
@pytest.mark.parametrize(
    "text",
    [
        "Bằng chứng: ev-0305723291",
        "Bằng chứng: ev-0305723291.",
        "ev-030572329a, ev-0257382345 và inc-0905723291",
        '{"id": "ev-0900572329", "incident_id": "inc-0305723291", "plan_id": "plan-0846234567"}',
        "Tin msg-0305723291: nước ngập 1,5 m",
    ],
)
def test_generated_ids_made_of_digits_are_not_phones(text):
    assert not has_phone_or_email(text)


@pytest.mark.parametrize(
    "text",
    [
        "SĐT-0900000123",
        "ev 0900000123",
        "ev:0900000123",
        "ev0900000123",
        "ev_0900000123",
        "EV-0900000123",
        "số-0900000123",
        "gọi inc-abc0900000123",
        "rev-0900000123",  # chữ khác tận cùng bằng "ev"
        "tel-ev-0900000123",
        "ev-0900 000 123",  # viết tách nhóm: không phải mã máy sinh
        "ev-0900.000.123",
        "ev-+84900000123",
        "ev-84900000123",  # 11 chữ số
        "ev-09000001234",
        "ev-0900000123-0900000124",
        "ev-0305723291 0900000123",  # mã thật rồi tới số thật
        "ev-0305723291/0900000123",
        "ev-0900\u200b000123 rồi 0900000124",
        "inc-0305723291 a@example.com",
    ],
)
def test_real_numbers_next_to_letters_or_dashes_are_still_caught(text):
    assert has_phone_or_email(text)


def test_pol_003_lets_a_masked_prompt_with_digit_ids_through():
    def verdict(text: str) -> Verdict:
        action = ProposedAction(
            action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": text}
        )
        result = evaluate(action)
        assert result is not None
        return result.verdict

    assert verdict(json.dumps({"evidence": [{"id": "ev-0305723291"}]})) == Verdict.CHO_PHEP
    assert verdict(json.dumps({"evidence": [{"id": "ev 0900000123"}]})) == Verdict.CHAN


def _decision(evidence: list[str]) -> TriageDecision:
    return TriageDecision(
        incident_id="inc-3f9a1c2b7d",
        category=Priority.P2,
        abstained=False,
        urgency=60,
        credibility=0.6,
        actionability=0.6,
        criteria={},
        rule_hits=[],
        rationale_vi="Lý do theo mẫu",
        evidence_ids=evidence,
        ruleset_version="rules-thu",
        model_version="mcda-v5",
    )


def _reply(text: str, cited: list[str]) -> dict[str, object]:
    return {
        "incident_id": "inc-3f9a1c2b7d",
        "text_vi": text,
        "cited_evidence_ids": cited,
        "source": ResultSource.LIVE,
        "model_version": "m",
    }


def test_rationale_citing_an_evidence_id_of_digits_is_kept():
    ev = "ev-0305723291"
    kept, reason = gate_rationale(_decision([ev]), {ev}, _reply(f"Nước dâng, bằng chứng: {ev}", [ev]))
    assert reason is None
    assert kept.source == ResultSource.LIVE


def test_rationale_with_a_number_dressed_as_an_evidence_id_is_rejected():
    """Mô hình viết một mã không có thật thì bỏ cả câu: dáng "ev-" không phải lối đưa số ra ngoài."""
    ev = "ev-0305723291"
    _, reason = gate_rationale(_decision([ev]), {ev}, _reply(f"{ev}; gọi ev-0900000123", [ev]))
    assert reason == "evidence_ids_invalid"
