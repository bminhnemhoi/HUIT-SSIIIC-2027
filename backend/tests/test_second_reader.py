"""F07 T053: người đọc thứ hai chỉ đưa tin P3 sang người trực, tắt theo mặc định, chạy tại chỗ và cho cùng kết quả mỗi lần."""

import json
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import train_second_reader  # noqa: E402

from cuunan.api import main as api  # noqa: E402
from cuunan.config import Settings  # noqa: E402
from cuunan.domain.enums import Channel, Priority  # noqa: E402
from cuunan.domain.models import RawMessage  # noqa: E402
from cuunan.extraction import second_reader as module  # noqa: E402
from cuunan.extraction.second_reader import CARD, SecondReader, second_reader  # noqa: E402
from cuunan.fusion.dedup import new_incident  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402
from cuunan.triage.scoring import SECOND_READER_RULE, triage  # noqa: E402

NOW = datetime.fromisoformat("2025-11-20T06:00:00+07:00")
# Kể bằng từ mà luật ngày 25/12/2026 chưa biết: chỉ quy tắc thì ra P3
UNKNOWN_WORDS = "thằng bé lả hẳn trên tay em, không khóc nữa"
EVERY_LEVEL = {
    Priority.P1: "Nước lên tới mái rồi, cả nhà 4 người đang ở trên nóc",
    Priority.P2: "Mẹ em đang sốt nhẹ, nhà còn khô, xin thuốc hạ sốt",
    Priority.CHO_NGUOI_DUYET: "Cứu với",
    Priority.P3: "Cho em hỏi mấy giờ xã phát gạo",
}


def _incident(settings, text):
    center = CommandCenter(settings, use_configured_client=False)
    raw = RawMessage(channel=Channel.WEB, received_at=NOW, text=text, address_hint="xã Hòa Thịnh")
    incident = new_incident(center.extraction.extract(raw).request)
    incident.credibility = 0.5
    return incident


def _decide(incident):
    return triage(incident, NOW, abstain_below_confidence=0.5)


@pytest.fixture
def on(settings):
    return settings.model_copy(update={"second_reader": True})


def test_it_is_off_unless_somebody_turns_it_on(settings):
    assert Settings(_env_file=None).second_reader is False
    assert "CUUNAN_SECOND_READER=false" in (ROOT / "backend/env.example").read_text(encoding="utf-8")
    incident = _incident(settings, UNKNOWN_WORDS)
    assert incident.requests[0].second_reader_alarm is False
    assert _decide(incident).category == Priority.P3


def test_words_the_rules_do_not_know_reach_a_person_when_it_is_on(on):
    decision = _decide(_incident(on, UNKNOWN_WORDS))
    assert decision.category == Priority.CHO_NGUOI_DUYET
    assert decision.abstained
    assert SECOND_READER_RULE in decision.rule_hits
    assert "cần đọc lại cả tin" in decision.rationale_vi


@pytest.mark.parametrize(("level", "text"), EVERY_LEVEL.items())
def test_an_alarm_only_ever_moves_p3_and_only_towards_a_person(settings, level, text):
    incident = _incident(settings, text)
    before = _decide(incident)
    assert before.category == level
    incident.requests[0] = incident.requests[0].model_copy(update={"second_reader_alarm": True})
    after = _decide(incident)
    if level == Priority.P3:
        assert (after.category, after.rule_hits) == (
            Priority.CHO_NGUOI_DUYET,
            [*before.rule_hits, SECOND_READER_RULE],
        )
        assert after.urgency == before.urgency
        assert after.model_version == f"{before.model_version}+d2"
    else:
        assert after.model_dump(exclude={"decided_at"}) == before.model_dump(exclude={"decided_at"})


def test_a_plain_question_is_left_at_p3(on):
    assert _decide(_incident(on, EVERY_LEVEL[Priority.P3])).category == Priority.P3


def test_typing_without_marks_changes_nothing():
    reader = second_reader()
    assert reader.suspicion("Ông cụ nằm im, gọi mãi không dậy") == reader.suspicion(
        "ong cu nam im, goi mai khong day"
    )


@pytest.mark.parametrize("text", ["", "   ", "???", "😭😭😭"])
def test_a_message_without_words_raises_no_alarm(text):
    assert second_reader().suspects(text) is False


def test_stored_weights_come_from_the_declared_training_set():
    """Học lại từ tập đã khai phải ra đúng trọng số đang dùng: không có trọng số lạ, không quên học lại khi tập đổi."""
    assert train_second_reader.main(["--check"]) == 0
    card = json.loads(CARD.read_text(encoding="utf-8"))
    assert card["trained_on"] == "eval/cases/doc-cap-cuu.yaml"
    assert card["threshold"] == train_second_reader.THRESHOLD == second_reader().threshold


def test_it_never_learns_from_held_out_or_replay_data():
    source = Path(train_second_reader.__file__).read_text(encoding="utf-8")
    assert train_second_reader.CASES.name == "doc-cap-cuu.yaml"
    assert "scenarios" not in source


def test_missing_weights_are_an_error_not_a_silent_pass(tmp_path, monkeypatch):
    monkeypatch.setattr(module, "WEIGHTS", tmp_path / "khong-co.npz")
    second_reader.cache_clear()
    try:
        with pytest.raises(FileNotFoundError):
            second_reader()
    finally:
        monkeypatch.undo()
        second_reader.cache_clear()


def test_score_stays_between_zero_and_one_at_extreme_weights():
    reader = SecondReader(np.full(module.DIM, 1e6), 0.0, 0.6, "thu")
    assert 0.0 <= reader.suspicion("nước lên") <= 1.0


@pytest.mark.parametrize(("flag", "shown"), [(False, None), (True, "second-reader-1")])
def test_meta_says_whether_it_is_on(settings, monkeypatch, flag, shown):
    monkeypatch.setattr(api, "get_settings", lambda: settings.model_copy(update={"second_reader": flag}))
    with TestClient(api.app) as client:
        assert client.get("/api/meta").json()["second_reader"] == shown
        assert client.get("/health").json()["second_reader"] == shown
