"""Mẫu nhận diện dữ liệu cá nhân dùng chung (``policy/pii_patterns.py``, F18 T038): một chỗ đặt mẫu số, mã nội bộ không
bị nhầm là số điện thoại, và số thật vẫn bị bắt dù đứng ngay sau chữ hay dấu gạch.

Số điện thoại chỉ dùng dạng tổng hợp 0900000xxx; mã nội bộ chỉ dùng "0305723291" (mã đã gặp lỗi) hoặc cùng dạng đó."""

from __future__ import annotations

import json

import pytest

from cuunan.domain.enums import ActorKind, Priority, ResultSource, Verdict
from cuunan.domain.models import ProposedAction, TriageDecision, new_id
from cuunan.ledger.redact import redact_free_text
from cuunan.policy.pii_patterns import HONORIFICS_VI, has_phone_or_email, system_ids
from cuunan.policy.rules.pol_003_cloud_pii import evaluate
from cuunan.triage.rationale import gate_rationale


# Mã do ``new_id`` sinh: tiền tố đóng và đúng 10 chữ số hệ 16. Mã toàn chữ số từng bị coi là SĐT, nên một lý do đúng bị
# bỏ. Cả mã chỉ có 9 chữ số đầu rồi tới một chữ cái cũng từng bị bắt.
@pytest.mark.parametrize(
    "text",
    [
        "Bằng chứng: ev-0305723291",
        "Bằng chứng: ev-0305723291.",
        "ev-030572329a, ev-0200000123 và inc-0900000291",
        '{"id": "ev-0900000329", "incident_id": "inc-0305723291", "plan_id": "plan-0840000123"}',
        "(ev-8400000123; ev-0000000123)",
    ],
)
def test_generated_ids_made_of_digits_are_not_phones(text):
    assert not has_phone_or_email(text)


def test_new_id_of_each_exempt_prefix_is_recognised():
    """Bộ sinh mã đổi dáng thì ca này đỏ: khi đó mẫu miễn trừ phải đổi theo."""
    ids = [new_id(prefix) for prefix in ("ev", "inc", "plan")]
    assert system_ids(", ".join(ids)) == ids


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
        "msg-0900000123",  # tiền tố không nằm trong lời nhắc nào: người dân có thể viết như vậy
        "ev-0900 000 123",  # viết tách nhóm: không phải mã máy sinh
        "ev-0900.000.123",
        "ev-+84900000123",
        "ev-84900000123",  # 11 chữ số
        "ev-09000001234",
        "ev-0900000123-0900000124",
        "ev-0305723291 0900000123",  # mã thật rồi tới số thật
        "ev-0305723291/0900000123",
        "ev-0900\u200b000123",  # mã máy sinh không có ký tự vô hình
        "ev-0305723291@example.com",
        "inc-0305723291 a@example.com",
    ],
)
def test_real_numbers_next_to_letters_or_dashes_are_still_caught(text):
    assert has_phone_or_email(text)


@pytest.mark.parametrize(
    "text",
    [
        "gọi 0900_000_123",  # gạch dưới là dấu ngăn, không phải chữ
        "gọi ０９０００００１２３",  # chữ số toàn khổ của bộ gõ tiếng Nhật, tiếng Trung
        "số không chín không không không không không một hai ba nhé",
        "so khong chin khong khong khong, khong khong mot hai ba",
        "gọi không chín 0 0 0 0 0 một hai ba",
        "cộng tám bốn chín không không không không không một hai ba",
    ],
)
def test_numbers_written_another_way_are_still_caught(text):
    """Lưới cuối trước mô hình đám mây: cổng tiếp nhận chưa che các dạng này nên luật phải chặn."""
    assert has_phone_or_email(text)


@pytest.mark.parametrize(
    "text",
    [
        "không có ai, một bà hai cháu ba người lớn, bốn năm nhà bên cạnh cũng kẹt",
        "không một ai tới, năm sáu bảy người trên mái",
        "nha 3 nguoi, 2 tre em, 1 ba bau, nuoc 1.5 m",
        "12_3",
    ],
)
def test_counting_people_in_words_is_not_a_phone(text):
    assert not has_phone_or_email(text)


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


def test_ledger_redaction_knows_every_shared_title():
    """Nhật ký giữ danh sách danh xưng riêng (tránh nạp vòng): thêm danh xưng ở mẫu dùng chung thì nhật ký phải theo."""
    for title in sorted(HONORIFICS_VI):
        assert redact_free_text(f"{title} Lan kẹt trên mái") == f"{title} [TÊN] kẹt trên mái"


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


def test_rationale_naming_its_own_incident_is_kept():
    ev = "ev-0305723291"
    text = f"inc-3f9a1c2b7d ở mức P2 vì nước dâng ({ev})"
    _, reason = gate_rationale(_decision([ev]), {ev}, _reply(text, [ev]))
    assert reason is None
