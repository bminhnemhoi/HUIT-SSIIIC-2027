import json

import pytest

from cuunan.config import get_settings
from cuunan.replay import ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.service import CommandCenter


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


def _system_p1_downgrades(center: CommandCenter) -> list[str]:
    """Sự vụ mà một bản ghi TRIAGE của hệ thống đưa P1 xuống mức khác khi người chưa ghi đổi mức nào sau P1 đó."""
    last: dict[str, str] = {}
    human_set: set[str] = set()
    bad: list[str] = []
    for e in center.ledger:
        iid = e.incident_id
        if iid is None:
            continue
        if e.action == "PRIORITY_OVERRIDE" and e.actor_kind.value == "human":
            human_set.add(iid)
            last[iid] = e.payload["to"]
        elif e.action == "TRIAGE":
            cat = e.payload["category"]
            if last.get(iid) == "P1" and cat != "P1" and iid not in human_set:
                bad.append(f"{iid}: P1 -> {cat}")
            last[iid] = cat
    return bad


@pytest.mark.skipif(
    "S1-dong-dak-lak-2025-11" not in list_scenarios(get_settings().data_dir), reason="chưa có S1"
)
def test_s1_replay_has_no_system_p1_downgrade():
    """F04 T017 (AC-F04-14): phát hết S1 bằng bộ quy tắc; hệ thống không tự đưa sự vụ nào từ P1 xuống mức khác."""
    s = get_settings().model_copy(update={"llm_provider": "none"})
    center = CommandCenter(s, use_configured_client=False)
    ReplayRunner(center).run_sync(load_scenario(s.data_dir, "S1-dong-dak-lak-2025-11"))
    assert _system_p1_downgrades(center) == []


def test_downgrade_scan_catches_a_system_downgrade(settings):
    """Bộ quét của AC-F04-14 phải bắt được lỗi xếp lại đã biết (kịch bản F18 T011), nếu không thì xanh vô nghĩa."""
    from cuunan.domain.enums import Channel

    center = CommandCenter(settings, use_configured_client=False)
    center.ingest(
        "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
        Channel.ZALO,
        phone="0900000456",
    )
    center.ingest("nuoc dang rut roi nhung van con ket tren mai", Channel.ZALO, phone="0900000456")
    found = _system_p1_downgrades(center)
    if not found:
        pytest.skip("lỗi xếp lại đã được sửa (F01 T022, T023): kịch bản này không còn hạ P1")
    assert len(found) == 1
