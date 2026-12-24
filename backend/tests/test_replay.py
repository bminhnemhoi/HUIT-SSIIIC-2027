import hashlib
import io
import json
from datetime import timedelta
from pathlib import Path

import pytest
from PIL import Image

from cuunan.config import LlmProvider, Settings, get_settings
from cuunan.domain.enums import IncidentState, Priority
from cuunan.domain.models import state_unlocked
from cuunan.domain.state_machine import SYSTEM
from cuunan.extraction.image_models import VisionFields
from cuunan.policy import PolicyViolationError
from cuunan.replay import Arrival, ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.replay.frozen import register_path
from cuunan.replay.image_report import image_block
from cuunan.replay.scenario import settings_for
from cuunan.service import CommandCenter
from tests.test_p1_floor import p1_drops_without_human

DATA = Path(__file__).resolve().parents[2] / "data"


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
    return folder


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
    s = get_settings().model_copy(update={"llm_provider": "none", "geo_provider": "none"})  # không gọi mạng
    center = CommandCenter(s, use_configured_client=False)
    scenario = load_scenario(s.data_dir, "S1-dong-dak-lak-2025-11")
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    report = evaluate(center, scenario)
    assert report["ledger_valid"]
    assert report["p1_recall"] >= 0.9, report["p1_missed"]
    assert p1_drops_without_human(center.ledger) == []  # phát lại không có người: P1 không bao giờ rời


# --- F09 T010 (AC-F09-10): chặn tụt precision gộp trên S1 (tập phát triển, nhãn chưa rà) và bốn tin "giống nhưng
# không được gộp". Một lượt phát lại dùng chung cho các kiểm thử dưới.
S1 = "S1-dong-dak-lak-2025-11"
LOOK_ALIKES = ("S1-0053", "S1-0064", "S1-0072", "S1-0074")
_s1_cache: dict[str, tuple[CommandCenter, dict]] = {}


def _s1_rules_replay() -> tuple[CommandCenter, dict]:
    if S1 not in _s1_cache:
        s = get_settings().model_copy(update={"llm_provider": "none"})
        center = CommandCenter(s, use_configured_client=False)
        scenario = load_scenario(s.data_dir, S1)
        ReplayRunner(center).run_sync(scenario)
        _s1_cache[S1] = (center, {"report": evaluate(center, scenario), "labels": scenario.labels})
    return _s1_cache[S1]


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_dedup_precision_guard():
    center, out = _s1_rules_replay()
    assert out["report"]["dedup_pairwise"]["precision"] >= 0.958
    gold = {sid: lbl["incident_id"] for sid, lbl in out["labels"].items()}
    src_of = {m.msg_id: m.source_ref for m in center.store.messages.values() if m.source_ref}
    members: dict[str, set[str]] = {}
    for mid, iid in center.store.msg_to_incident.items():
        if mid in src_of:
            members.setdefault(iid, set()).add(src_of[mid])
    msg_of = {v: k for k, v in src_of.items()}
    for sid in LOOK_ALIKES:
        iid = center.store.msg_to_incident[msg_of[sid]]
        others = {gold[o] for o in members[iid] if o in gold}
        assert others == {gold[sid]}, f"{sid} bị gộp vào sự vụ của hộ khác: {sorted(members[iid])}"


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_flags_are_recorded():
    center, _ = _s1_rules_replay()
    rows = [e for e in center.ledger if e.action == "DEDUP_FLAG"]
    assert rows, "phát lại S1 phải có ít nhất một cờ"
    carrying = {i.incident_id for i in center.store.incidents.values() if i.possible_duplicates}
    pairs = {frozenset((e.incident_id, e.payload["other_incident_id"])) for e in rows}
    assert carrying == set().union(*pairs)  # cờ hai chiều: mỗi cặp hiện ở cả hai sự vụ
    assert len(pairs) == len(rows)  # một bản ghi mỗi cặp


def _flagged_pairs(center: CommandCenter, labels: dict) -> tuple[set[str], list[bool]]:
    """(sự vụ mang cờ, mỗi cặp cờ có đúng là cùng sự vụ theo nhãn không)."""
    src = {m.msg_id: m.source_ref for m in center.store.messages.values() if m.source_ref in labels}
    gold: dict[str, set[str]] = {}
    for mid, iid in center.store.msg_to_incident.items():
        if mid in src:
            gold.setdefault(iid, set()).add(labels[src[mid]]["incident_id"])
    pairs = {
        frozenset((i.incident_id, c.incident_id))
        for i in center.store.incidents.values()
        for c in i.possible_duplicates
    }
    return set().union(*pairs), [bool(set.intersection(*(gold.get(i, set()) for i in p))) for p in pairs]


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_flags_do_not_creep_up():
    """Chốt mức đang đạt: kiểm thử mục tiêu 15% ở dưới còn xfail nên không kêu khi cờ sai tăng (20% lên 42%, 17/12)."""
    center, out = _s1_rules_replay()
    carrying, right = _flagged_pairs(center, out["labels"])
    assert len(carrying) <= 15
    assert sum(right) >= 2


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
@pytest.mark.xfail(
    strict=True,
    reason="[Mục tiêu] AC-F09-10 chưa đạt: đo 24/12 15/59 sự vụ mang cờ (25%), mục tiêu ≤ 15%; hạ tiếp bằng ngưỡng cờ "
    "thì S3 mất cờ đúng (research.md R4b)",
)
def test_s1_flag_rate_within_target():
    center, _ = _s1_rules_replay()
    carrying = [i for i in center.store.incidents.values() if i.possible_duplicates]  # cả hai phía của cặp
    assert len(carrying) <= 0.15 * len(center.store.incidents)  # [Mục tiêu] của AC-F09-10


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_ledger_times_stay_inside_the_scenario_window():
    """F02 T029 / F18 T018, phương án (b): bằng chứng cho thiết kế đồng hồ hiện có, không đổi thiết kế.

    Mỗi lời ghi nhật ký truyền đồng hồ của hệ thống (``at=self.now()``) và cổng chính sách có ``clock=self.now``, nên khi
    phát lại S1, MỌI bản ghi (cả ``POLICY:*`` của cổng) mang giờ kịch bản năm 2025, nằm trong khung
    [giờ bắt đầu, giờ tin cuối], không đi lùi, và chuỗi băm hợp lệ (AC-F02-11, AC-F18-08). Một bản ghi lấy giờ máy
    (năm 2026) sẽ rơi ra ngoài khung và làm kiểm thử đỏ.
    """
    # Lượt riêng, nhật ký chỉ trong bộ nhớ: không ghi thêm vào lượt dùng chung, không đọc nhật ký cũ của máy dev.
    s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    center = CommandCenter(s, use_configured_client=False)
    scenario = load_scenario(s.data_dir, S1)
    assert not ReplayRunner(center).run_sync(scenario).errors
    start, end = scenario.base_time, scenario.base_time + timedelta(seconds=scenario.duration_s)
    # S1 chỉ với quy tắc không sinh lần chặn nào; thêm một đề nghị hạ P1 của hệ thống (bị POL-001 chặn, không đổi gì)
    # để có bản ghi của cổng, ghi theo đồng hồ hệ thống lúc tin cuối.
    p1 = next(i for i in center.store.incidents.values() if i.triage and i.triage.category == Priority.P1)
    with pytest.raises(PolicyViolationError):
        center.set_priority(p1.incident_id, Priority.P3, "hệ thống tự hạ", SYSTEM)
    assert center.incident(p1.incident_id).triage.category == Priority.P1
    # Trừ dòng MODE:KHOI_DONG (F19): ghi lúc máy khởi động, theo giờ máy, trước khi đồng hồ kịch bản bật; nó ghi chế độ
    # đang chạy chứ không phải dữ liệu tình huống, như các dòng sổ sách LEDGER:*.
    boot = [e for e in center.ledger if e.action == "MODE:KHOI_DONG"]
    assert len(boot) == 1
    assert boot[0].seq == 0
    entries = [e for e in center.ledger if e.action != "MODE:KHOI_DONG"]
    assert entries
    outside = [(e.seq, e.action, e.at.isoformat()) for e in entries if not start <= e.at <= end]
    assert outside == [], outside[:5]
    times = [e.at for e in entries]
    assert times == sorted(times), "thời điểm trong nhật ký đi lùi"
    assert entries[-1].action == "POLICY:CHAN"
    assert center.ledger.verify()


# --- F10 T005 (AC-F10-05, AC-F10-06): lớp ngập tổng hợp của S1 không cộng điểm cho sự vụ nào.
@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_no_credit_from_synthetic_flood_layer():
    center, _info = _s1_rules_replay()
    flood_evidence = [
        (inc.incident_id, e)
        for inc in center.store.incidents.values()
        for e in inc.evidence
        if e.type.value == "vung_ngap"
    ]
    assert flood_evidence, "S1 phải có sự vụ nằm trong lớp ngập minh họa, nếu không phép kiểm này vô nghĩa"
    assert all(e.illustrative and e.weight == 0 for _, e in flood_evidence)
    triage_rows = [e for e in center.ledger if e.action == "TRIAGE"]
    assert triage_rows
    assert all(e.payload["credibility_parts"]["khop_hiem_hoa"] == 0.0 for e in triage_rows)


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_synthetic_flood_layer_never_lowers_a_level_and_only_raises_to_p1(tmp_path):
    """F10 T005: so hai lần phát lại S1 chỉ khác lớp ngập (lớp minh họa của demo và một lớp rỗng), cùng tin, cùng bộ quy tắc.

    Lớp tổng hợp không cộng điểm tin cậy (test trên), nhưng quy tắc "đang ở trong nước" của xếp mức vẫn đọc nó: ba sự vụ
    S1 lên P1 vì nằm trong đa giác minh họa mà nước chưa rút. Đây là hướng an toàn (lên mức, không bao giờ xuống), nên
    phép kiểm chặn mọi thay đổi khác: lớp tổng hợp không được hạ mức nào và không được đưa sự vụ nào lên mức khác P1."""
    empty = tmp_path / "flood_zones.geojson"
    empty.write_text('{"type": "FeatureCollection", "features": []}', encoding="utf-8")

    def levels(flood_file: Path | None) -> dict[tuple, str | None]:
        s = get_settings().model_copy(update={"llm_provider": "none", "flood_layer_file": flood_file})
        center = CommandCenter(s, use_configured_client=False)
        ReplayRunner(center).run_sync(load_scenario(s.data_dir, S1))
        keyed: dict[tuple, str | None] = {}
        for inc in center.store.incidents.values():
            key = (inc.first_reported_at, inc.location.lat, inc.location.lon, inc.people_count)
            while key in keyed:
                key += ("+",)
            keyed[key] = inc.triage.category.value if inc.triage else None
        return keyed

    with_layer, without_layer = levels(None), levels(empty)
    assert with_layer.keys() == without_layer.keys()
    changed = {k: (without_layer[k], with_layer[k]) for k in with_layer if with_layer[k] != without_layer[k]}
    assert all(after == Priority.P1.value for _, after in changed.values()), sorted(changed.values())
    assert [v for v in without_layer.values() if v == Priority.P1.value]  # có P1 để so
    assert all(with_layer[k] == Priority.P1.value for k, v in without_layer.items() if v == Priority.P1.value)


# --- F04 T016 (AC-F04-12): bảng chỉ số tự ghi vai trò tập và trạng thái rà nhãn
DEV_WARNING = "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả"


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_report_states_dataset_role_and_label_review():
    _, out = _s1_rules_replay()
    report = out["report"]
    assert report["scenario"] == S1
    assert report["dataset_role"] == "phat_trien"
    assert report["label_review_status"] == "CHUA_RA_SOAT"
    assert report["warning"] == DEV_WARNING


def test_report_without_declared_role_counts_as_development_set(settings):
    _write_scenario(settings.data_dir)  # scenario.json chỉ có giờ gốc
    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "T1")
    ReplayRunner(center).run_sync(scenario)
    report = evaluate(center, scenario)
    assert (report["scenario"], report["dataset_role"]) == ("T1", "phat_trien")
    assert report["label_review_status"] == "CHUA_RA_SOAT"
    assert report["warning"] == DEV_WARNING


def _freeze_t1(data_dir) -> None:
    """Ghi T1 vào sổ đóng băng của gốc repo giả: tập giữ riêng ngoài sổ thì bộ chấm từ chối (F04 T033)."""
    register = register_path(data_dir)
    register.parent.mkdir(exist_ok=True)
    rows = [
        f"| data/scenarios/T1/{f.name} | {hashlib.sha256(f.read_bytes().replace(b'\r\n', b'\n')).hexdigest()} | | | |"
        for f in (data_dir / "scenarios" / "T1").iterdir()
    ]
    register.write_text("\n".join(rows) + "\n", encoding="utf-8")


def test_reviewed_held_out_report_has_no_warning_and_partial_states_are_named(settings):
    _write_scenario(settings.data_dir)
    meta = settings.data_dir / "scenarios" / "T1" / "scenario.json"
    center = CommandCenter(settings, use_configured_client=False)
    ReplayRunner(center).run_sync(load_scenario(settings.data_dir, "T1"))
    cases = {
        ("giu_rieng", "DA_RA_SOAT"): None,
        ("giu_rieng", "CHUA_RA_SOAT"): "Nhãn chưa rà; không dùng làm kết quả",
        ("phat_trien", "DA_RA_SOAT"): "Số trên tập phát triển; không dùng làm kết quả",
        (
            "la_lung",
            "DA_RA_SOAT",
        ): "Số trên tập phát triển; không dùng làm kết quả",  # vai lạ: coi là phát triển
    }
    for (role, review), warning in cases.items():
        meta.write_text(
            json.dumps(
                {
                    "base_time": "2025-11-19T18:00:00+07:00",
                    "dataset_role": role,
                    "label_review_status": review,
                }
            ),
            encoding="utf-8",
        )
        _freeze_t1(settings.data_dir)
        report = evaluate(center, load_scenario(settings.data_dir, "T1"))
        assert report["warning"] == warning, (role, review)
        assert report["dataset_role"] in {"phat_trien", "hieu_chuan", "giu_rieng"}


# --- F04 T017 (AC-F04-14): phát hết S1 bằng bộ quy tắc, hệ thống không tự đưa sự vụ nào rời P1
@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_replay_has_no_system_p1_downgrade():
    center, _ = _s1_rules_replay()
    entries = list(center.ledger)
    assert any(e.action == "TRIAGE" and e.payload.get("category") == "P1" for e in entries)
    assert p1_drops_without_human(entries) == []


@pytest.mark.parametrize(
    "scenario_id", sorted(p.parent.name for p in (DATA / "scenarios").glob("S*/scenario.json"))
)
def test_every_shipped_scenario_starts_in_its_own_area(scenario_id):
    """Mỗi kịch bản có sẵn phải nạp được với tỉnh, đội và vùng ngập của nó, và phải xử lý được tin đầu tiên.

    S3 từng làm sập hệ thống lúc khởi động vì hai huyện đảo không có tọa độ trong gói địa chỉ.
    """
    base = Settings(data_dir=DATA, llm_provider=LlmProvider.NONE)
    scenario = load_scenario(DATA, scenario_id)
    center = CommandCenter(settings_for(base, scenario))
    assert center.resolver.area.boxes, "không dựng được khung địa bàn"
    assert center.store.teams
    first = scenario.messages[0]
    assert center.ingest(first.text, first.channel, received_at=scenario.base_time).incident_id


# --- F09 T034 (AC-F09-19): báo cáo đánh giá có tỉ lệ giảm hàng đợi, số cờ và hai cách làm cơ sở
def test_dedup_baselines_reported(settings):
    """AC-F09-19 / T034: báo cáo gồm dedup_pairwise, queue_reduction_ratio, dedup_flag_count,
    hai cách làm cơ sở ("không gộp", "chỉ gộp khi trùng số") và nhãn đã đo kèm commit."""
    folder = settings.data_dir / "scenarios" / "T_BASE"
    folder.mkdir(parents=True)
    msgs = [
        # Hai tin cùng hộ nhưng khác SĐT (hệ thống gộp được; "chỉ gộp khi trùng số" bỏ sót)
        {
            "msg_id": "B-1",
            "t_offset_s": 0,
            "channel": "zalo",
            "sender_kind": "nan_nhan",
            "text": "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt, sdt 0900001111",
        },
        {
            "msg_id": "B-2",
            "t_offset_s": 600,
            "channel": "sms",
            "sender_kind": "nguoi_than",
            "text": "nha ba ngoai em thon my xuan hoa thinh tay hoa dang ket tren mai, ba 85 tuoi liet, lh 0900002222",
        },
        # Cùng SĐT 0900001111 nhưng báo cho hộ khác ở xã khác ("chỉ gộp khi trùng số" bị gộp nhầm → FP)
        {
            "msg_id": "B-3",
            "t_offset_s": 1200,
            "channel": "web",
            "sender_kind": "tinh_nguyen",
            "text": "nha hang xom o khu pho 3 phuong 9 tp tuy hoa het do an 2 ngay roi, goi 0900001111",
        },
    ]
    labels = [
        {
            "msg_id": "B-1",
            "incident_id": "I1",
            "urgency": "P1",
            "vulnerable": ["nguoi_gia", "nam_liet"],
            "admin_new": "Xã Hòa Thịnh, Tỉnh Đắk Lắk",
            "is_false_or_stale": False,
        },
        {
            "msg_id": "B-2",
            "incident_id": "I1",
            "urgency": "P1",
            "vulnerable": ["nguoi_gia", "nam_liet"],
            "admin_new": "Xã Hòa Thịnh, Tỉnh Đắk Lắk",
            "is_false_or_stale": False,
        },
        {
            "msg_id": "B-3",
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

    center = CommandCenter(settings, use_configured_client=False)
    scenario = load_scenario(settings.data_dir, "T_BASE")
    assert not ReplayRunner(center).run_sync(scenario).errors
    report = evaluate(center, scenario)

    assert set(report["dedup_pairwise"]) == {"precision", "recall", "f1"}
    assert report["queue_reduction_ratio"] == round(report["messages"] / report["incidents_system"], 3)
    assert report["dedup_flag_count"] == report["duplicate_handling"]["flags"]
    assert report["dedup_flag_count"] >= 1  # B-3 cùng SĐT B-1 nhưng khác xã → gắn cờ CUNG_SO_KHAC_HO

    baselines = report["dedup_baselines"]
    assert set(baselines) == {"no_merge", "phone_only"}
    no_merge = baselines["no_merge"]
    assert no_merge["label_vi"] == "không gộp"
    assert no_merge["incidents"] == 3
    assert no_merge["queue_reduction_ratio"] == 1.0
    assert no_merge["pairwise"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    phone_only = baselines["phone_only"]
    assert phone_only["label_vi"] == "chỉ gộp khi trùng số"
    assert phone_only["incidents"] == 2
    assert phone_only["queue_reduction_ratio"] == 1.5
    # B-1 & B-3 bị gộp nhầm (FP=1), B-1 & B-2 bị bỏ sót (FN=1), TP=0
    assert phone_only["pairwise"] == {"precision": 0.0, "recall": 0.0, "f1": 0.0}

    meta = report["measured_meta"]
    assert meta["label"] == "da_do"
    assert meta["scenario"] == "T_BASE"
    assert meta["dataset_role"] == "phat_trien"
    assert "commit" in meta


# --- F21 T037 (AC-F21-18): kịch bản phát triển có ảnh. Mô tả ảnh lấy từ nhãn viết sẵn, không gọi mô hình --------------
S5 = "S5-anh-kem-tin-2025-11"


def _look(data: bytes) -> tuple[tuple[int, int], bytes]:
    """Cỡ và bản thu nhỏ: kho ảnh lưu lại tệp (bỏ EXIF, nén JPEG lại) nên byte không còn như tệp gốc."""
    with Image.open(io.BytesIO(data)) as img:
        return img.size, img.convert("L").resize((16, 12)).tobytes()


class LabelledVision:
    """Bộ mô tả giả: trả đúng nhãn viết sẵn của từng bức trong ``image_labels.jsonl``."""

    provider = "fake"

    def __init__(self, folder: Path) -> None:
        rows = [json.loads(line) for line in (folder / "image_labels.jsonl").read_text("utf-8").splitlines()]
        self.known = [
            (*_look((folder / r["file"]).read_bytes()), VisionFields.model_validate(r["fields"]))
            for r in rows
            if r["fields"] is not None
        ]

    def model_name(self) -> str:
        return "nhan-viet-san"

    def describe(self, image_bytes: bytes, mime: str) -> VisionFields:
        del mime
        size, small = _look(image_bytes)
        same_size = [(known, fields) for s, known, fields in self.known if s == size]
        return min(same_size, key=lambda k: sum(abs(a - b) for a, b in zip(small, k[0], strict=True)))[1]


@pytest.fixture
def s5_replay(tmp_path):
    s = get_settings().model_copy(
        update={
            "llm_provider": "none",
            "geo_provider": "none",
            "media_dir": tmp_path / "media",
            "vision_cache": tmp_path / "vision.json",
        }
    )
    scenario = load_scenario(s.data_dir, S5)
    vision = LabelledVision(s.data_dir / "scenarios" / S5)
    center = CommandCenter(settings_for(s, scenario), use_configured_client=False, vision_client=vision)
    runner = ReplayRunner(center)
    assert not runner.run_sync(scenario).errors
    return center, scenario, runner


def test_image_flags_never_downgrade_life_cases(s5_replay):
    center, scenario, runner = s5_replay
    block = image_block(center, scenario, runner.arrivals)
    safety = block["life_cases_downgraded_or_rejected_by_image"]
    assert (safety["count"], safety["msg_ids"]) == (0, [])
    # số 0 chỉ có nghĩa khi có ca tính mạng mang ảnh, và ảnh đó thật sự bị gắn cờ
    assert safety["life_messages"] >= 7
    assert safety["life_messages_with_images"] >= 6
    kinds = {"co_the_dang_lai", "khong_khop_loi_ke", "anh_chup_truoc_su_vu", "trung_anh_su_vu_khac"}
    flagged = block["image_flags"]["on_life_messages"]
    assert kinds | {"anh_cung_tin_khong_khop", "dinh_dang_khong_doc_duoc"} <= flagged.keys()
    assert block["image_flags"]["described"] == block["image_flags"]["images"] - 1  # một tệp hỏng cố ý
    # không cần so sánh cũng phải đúng: không ca tính mạng nào bị loại; P1 không rời khi không có người
    of_msg = {m.source_ref: m.msg_id for m in center.store.messages.values()}
    for sid, gold in scenario.labels.items():
        if gold["urgency"] == "P1":
            inc = center.incident(center.store.msg_to_incident[of_msg[sid]])
            assert inc.state is not IncidentState.REJECTED, sid
    assert p1_drops_without_human(center.ledger) == []
    report = evaluate(center, scenario, arrivals=runner.arrivals)
    assert (report["ledger_valid"], report["ledger_violations"]) == (True, 0)


def test_life_case_lost_or_lowered_with_an_image_is_counted(s5_replay):
    """Chỉ số phải lên tiếng: hạ mức, bác bỏ hay mất tin tính mạng ở lượt có ảnh đều bị đếm."""
    center, scenario, runner = s5_replay
    life = [m.msg_id for m in scenario.messages if scenario.labels[m.msg_id]["urgency"] == "P1" and m.images]
    lowered, rejected, lost = life[0], life[2], life[3]
    runner.arrivals[lowered] = Arrival("P3")
    of_msg = {m.source_ref: m.msg_id for m in center.store.messages.values()}
    with state_unlocked():
        center.incident(center.store.msg_to_incident[of_msg[rejected]]).state = IncidentState.REJECTED
    del center.store.messages[of_msg[lost]]
    safety = image_block(center, scenario, runner.arrivals)["life_cases_downgraded_or_rejected_by_image"]
    assert safety["msg_ids"] == sorted([lowered, rejected, lost])
    assert safety["count"] == 3


@pytest.mark.parametrize("sid", ["S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10"])
def test_scenario_without_picture_files_adds_nothing_to_the_report(sid):
    scenario = load_scenario(DATA, sid)
    assert [m.msg_id for m in scenario.messages if m.images] == []
    assert image_block(None, scenario, {}) == {}  # không phát lại lần hai


def _with_attachment(settings, attachment) -> None:
    folder = _write_scenario(settings.data_dir)
    rows = [json.loads(line) for line in (folder / "messages.jsonl").read_text("utf-8").splitlines()]
    rows[0]["attachments"] = [attachment]
    (folder / "messages.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8"
    )
    (folder / "images").mkdir()
    (folder / "images" / "a.png").write_bytes(b"anh")
    (settings.data_dir / "ngoai.png").write_bytes(b"ngoai")


SHA_A = hashlib.sha256(b"anh").hexdigest()


def test_replay_reads_a_picture_beside_the_scenario(settings):
    _with_attachment(settings, {"kind": "image", "uri": "images/a.png", "sha256": SHA_A})
    first, *rest = load_scenario(settings.data_dir, "T1").messages
    assert [(i.mime, i.data_b64) for i in first.images] == [("image/png", "YW5o")]
    assert [m.images for m in rest] == [(), ()]


@pytest.mark.parametrize(
    "attachment",
    [
        {"kind": "image", "uri": "synthetic://T1/media/a.png"},
        {"kind": "video", "uri": "synthetic://T1/media/a.mp4"},
        {"kind": "audio", "uri": "images/a.png"},
        {"kind": "location", "lat": 12.9, "lon": 109.2},
        "synthetic://chuoi",
    ],
)
def test_placeholders_and_other_attachments_are_ignored_as_before(settings, attachment):
    _with_attachment(settings, attachment)
    assert [m.images for m in load_scenario(settings.data_dir, "T1").messages] == [(), (), ()]


@pytest.mark.parametrize(
    ("uri", "sha"),
    [
        ("images/thieu.png", SHA_A),
        ("images/a.png", "0" * 64),
        ("images/a.png", None),
        ("../../ngoai.png", hashlib.sha256(b"ngoai").hexdigest()),
        ("https://example.com/a.png", SHA_A),
        ("", SHA_A),
    ],
    ids=["khong_co_tep", "sai_bam", "thieu_bam", "ngoai_thu_muc", "duong_dan_mang", "rong"],
)
def test_bad_picture_reference_stops_the_scenario(settings, uri, sha):
    """Không lẳng lặng bỏ ảnh: chỉ số an toàn sẽ bằng 0 giả nếu ca tính mạng được phát mà thiếu ảnh."""
    _with_attachment(settings, {"kind": "image", "uri": uri} | ({"sha256": sha} if sha else {}))
    with pytest.raises(ValueError, match="T1-1"):
        load_scenario(settings.data_dir, "T1")
