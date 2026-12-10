import json

import pytest

from cuunan.config import get_settings
from cuunan.replay import ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.service import CommandCenter
from tests.test_p1_floor import p1_drops_without_human


def _write_scenario(data_dir):
    folder = data_dir / "scenarios" / "T1"
    folder.mkdir(parents=True)
    msgs = [
        {
            "msg_id": "T1-1",
            "t_offset_s": 0,
            "channel": "zalo",
            "sender_kind": "nan_nhan",
            "text": "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt",
        },
        {
            "msg_id": "T1-2",
            "t_offset_s": 1200,
            "channel": "sms",
            "sender_kind": "nguoi_than",
            "text": "nha ba ngoai em thon my xuan hoa thinh tay hoa dang ket tren mai, ba 85 tuoi liet",
        },
        {
            "msg_id": "T1-3",
            "t_offset_s": 2400,
            "channel": "web",
            "sender_kind": "nan_nhan",
            "text": "khu pho 3 phuong 9 tp tuy hoa het do an 2 ngay roi",
        },
    ]
    labels = [
        {
            "msg_id": "T1-1",
            "incident_id": "I1",
            "urgency": "P1",
            "vulnerable": ["nguoi_gia", "nam_liet"],
            "admin_new": "Xã Hòa Thịnh, Tỉnh Đắk Lắk",
            "is_false_or_stale": False,
        },
        {
            "msg_id": "T1-2",
            "incident_id": "I1",
            "urgency": "P1",
            "vulnerable": ["nguoi_gia", "nam_liet"],
            "admin_new": "Xã Hòa Thịnh, Tỉnh Đắk Lắk",
            "is_false_or_stale": False,
        },
        {
            "msg_id": "T1-3",
            "incident_id": "I2",
            "urgency": "P3",
            "vulnerable": [],
            "admin_new": "Phường Tuy Hòa, Tỉnh Đắk Lắk",
            "is_false_or_stale": False,
        },
    ]
    (folder / "messages.jsonl").write_text(
        "\n".join(json.dumps(m, ensure_ascii=False) for m in msgs), encoding="utf-8"
    )
    (folder / "labels.jsonl").write_text(
        "\n".join(json.dumps(m, ensure_ascii=False) for m in labels), encoding="utf-8"
    )
    (folder / "scenario.json").write_text(
        json.dumps({"base_time": "2025-11-19T18:00:00+07:00"}), encoding="utf-8"
    )


def test_replay_and_evaluate_small_scenario(settings):
    _write_scenario(settings.data_dir)
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "T1")
    status = ReplayRunner(center).run_sync(scenario)
    assert status.sent == 3
    assert not status.errors
    assert center.now().isoformat().startswith("2025-11-19T18:40")  # đồng hồ theo kịch bản
    report = evaluate(center, scenario)
    assert report["p1_recall"] == 1.0
    assert report["dedup_pairwise"]["f1"] == 1.0
    assert report["location_commune_accuracy"] == 1.0
    assert report["ledger_valid"]


@pytest.mark.skipif(
    "S1-dong-dak-lak-2025-11" not in list_scenarios(get_settings().data_dir), reason="chưa có S1"
)
def test_s1_scenario_safety_bar():
    """Thanh an toàn trên kịch bản S1 với bộ quy tắc (không LLM): không bỏ sót P1."""
    s = get_settings().model_copy(update={"llm_provider": "none"})
    center = CommandCenter(s, use_configured_client=False)
    scenario = load_scenario(s.data_dir, "S1-dong-dak-lak-2025-11")
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    report = evaluate(center, scenario)
    assert report["ledger_valid"]
    assert report["p1_recall"] >= 0.9, report["p1_missed"]
    assert p1_drops_without_human(center.ledger) == []  # phát lại không có người: P1 không bao giờ rời
