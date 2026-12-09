import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.policy.rules.pol_003_cloud_pii import evaluate


def _a(text):
    return ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": text}
    )


def test_unmasked_phone_blocked():
    assert evaluate(_a("goi 0900 000 123 nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize("raw", ["(090) 0000123", "0900  000123", "+84 (0) 900000123", "(+84) 900000123"])
def test_unmasked_phone_in_less_common_formats_blocked(raw):
    assert evaluate(_a(f"goi {raw} nhe")).verdict == Verdict.CHAN


def test_unmasked_email_blocked():
    assert evaluate(_a("mail a@example.com")).verdict == Verdict.CHAN


def test_masked_text_allowed():
    assert evaluate(_a("goi [SĐT] nhe, nha co 5 nguoi")).verdict == Verdict.CHO_PHEP


def test_edge_ages_and_counts_are_not_phones():
    assert evaluate(_a("ba 85 tuoi, nuoc cao 1.5m, 2025")).verdict == Verdict.CHO_PHEP
