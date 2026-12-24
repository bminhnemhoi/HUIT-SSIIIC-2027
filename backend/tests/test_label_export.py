"""F37 US1 (bản rút gọn), F13 AC-F13-28: việc của người thành nhãn vận hành, tệp nội bộ và bản tổng hợp chỉ gợi ý.

Mọi bản ghi do lệnh thật của bộ điều phối ghi ra, không dựng tay. Mọi tin và số liên lạc là tổng hợp.
"""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import timedelta
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind, CallbackResult, Channel, Priority, Role, Vulnerable
from cuunan.domain.enums import IncidentState as S
from cuunan.drills.corrections import human_corrections
from cuunan.replay.labels import (
    LABEL_STATUS,
    LEGAL_BASIS,
    OperatingLabelsRejectedError,
    read_labels,
)
from cuunan.replay.runner import ReplayRunner
from cuunan.replay.scenario import load_scenario
from cuunan.service import PlanDecision, ReviewDecision
from cuunan.service.label_export import NOTE_VI
from tests.conftest import T0
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client  # noqa: F401
from tests.test_auth_login import login
from tests.test_auth_scope import scoped  # noqa: F401
from tests.test_center_flow import MSG_A
from tests.test_geo_boundaries import HOA_THINH, XUAN_PHUOC, center_with_map  # noqa: F401
from tests.test_human_review import FLAG_A, FLAG_B, NOT_P1, PHU_HIEP, RESHARE, SIX_STUCK

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import human_baseline  # noqa: E402

EXPORT = "/api/learning/labels/export"
STATS = "/api/learning/labels/stats"
WHY = "gọi lại bà Nguyễn Thị Lan 0900000777: nước lên nhanh"
THREE = "nước vào nhà 3 người ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, cần nước uống"
HUMAN_RECORDS = {
    "PRIORITY_OVERRIDE": "DOI_MUC",
    "STATE:REVIEW->REJECTED": "BAC_BO",
    "EDIT_FIELDS": "SUA_TRUONG",
    "SPLIT": "TACH",
    "MANUAL_MERGE": "GOP",
    "CALLBACK": "KET_QUA_GOI_LAI",
    "STATE:EN_ROUTE->RESOLVED": "KET_QUA_THUC_DIA",
    "STATE:EN_ROUTE->BLOCKED": "KET_QUA_THUC_DIA",
}


@pytest.fixture
def people(operator, commander, team_lead):
    return operator, commander, team_lead


def _session(center, people) -> dict[str, str]:
    """Một buổi có đủ bảy loại việc của người; trả mã sự vụ theo loại."""
    operator, commander, team_lead = people
    rescued = center.ingest(PHU_HIEP, Channel.ZALO).incident_id
    plan = center.propose_dispatch(commander)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[rescued]), commander)
    team = center.incident(rescued).assigned_team_id
    center.team_update(team, rescued, "nhan", team_lead)
    center.team_update(team, rescued, "khong_tiep_can", team_lead, "cầu gãy, gọi 0900000778")
    level = center.ingest(NOT_P1, Channel.ZALO, phone="0900000701").incident_id
    center.set_priority(level, Priority.P1, WHY, operator)
    edited = center.ingest(SIX_STUCK, Channel.ZALO, phone="0900000702").incident_id
    center.fields.edit(edited, operator, WHY, people_count=5, vulnerable=[Vulnerable.NGUOI_GIA])
    false = center.ingest(RESHARE, Channel.ZALO).incident_id
    center.record_callback(false, CallbackResult.SAI_THONG_TIN, WHY, operator)
    assert center.incident(false).state == S.REVIEW
    center.review(false, ReviewDecision(action="bac_bo", reason="gọi lại: tin sai"), operator)
    a = center.ingest(FLAG_A, Channel.ZALO, phone="0900000703")
    b = center.ingest(FLAG_B, Channel.ZALO, phone="0900000703")
    center.merge_incidents(b.incident_id, a.incident_id, WHY, operator)
    center.split_report(b.incident_id, a.msg_id, WHY, operator)
    return {
        "level": level,
        "edited": edited,
        "false": false,
        "absorbed": a.incident_id,
        "kept": b.incident_id,
        "rescued": rescued,
    }


def test_one_label_per_human_record(center, people):
    """AC-F37-07, AC-F13-28: đủ bảy loại, mỗi bản ghi đúng một nhãn, theo thứ tự nhật ký, đủ trường."""
    ids = _session(center, people)
    entries = list(center.ledger)
    labels = read_labels(entries, "van_hanh").labels
    expected = [
        (e.seq, HUMAN_RECORDS[e.action])
        for e in entries
        if e.actor_kind == ActorKind.HUMAN
        and e.action in HUMAN_RECORDS
        # bước đóng sự vụ bị gộp là một phần của lệnh gộp
        and not (e.action == "STATE:REVIEW->REJECTED" and e.incident_id == ids["absorbed"])
    ]
    assert [(lb.ledger_seq, lb.kind) for lb in labels] == expected
    assert {kind for _, kind in expected} == set(HUMAN_RECORDS.values())  # buổi mẫu có đủ bảy loại
    by_seq = {e.seq: e for e in entries}
    for lb in labels:
        entry = by_seq[lb.ledger_seq]
        assert lb.label_id == f"lbl-{lb.ledger_seq}-{lb.field or '_'}"
        assert (lb.incident_id, lb.actor_id, lb.origin_at) == (entry.incident_id, entry.actor_id, entry.at)
        assert lb.system_value != lb.human_value
        assert lb.rules_version == entry.ruleset_version
        assert (lb.status, lb.source, lb.legal_basis) == (LABEL_STATUS, "van_hanh", LEGAL_BASIS)
        assert lb.allowed_purposes == ("danh_gia",)
    assert len({lb.label_id for lb in labels}) == len(labels)
    outcome = {lb.kind: lb for lb in labels if lb.kind.startswith("KET_QUA")}
    assert outcome["KET_QUA_GOI_LAI"].human_value == "sai_thong_tin"
    assert (outcome["KET_QUA_THUC_DIA"].system_value, outcome["KET_QUA_THUC_DIA"].human_value) == (
        "P1",
        "khong_tiep_can",
    )


def test_edit_people_count_label_has_no_raw_pii(center, clock, operator):
    """AC-F37-01: sửa "số người" từ 3 thành 4 cho đúng một nhãn, không có số điện thoại, họ tên hay chữ của tin."""
    r = center.ingest(THREE, Channel.ZALO, phone="0900000704")
    assert center.incident(r.incident_id).people_count == 3
    at = clock.advance(minutes=4)
    center.fields.edit(r.incident_id, operator, WHY, people_count=4)
    (label,) = read_labels(center.ledger, "van_hanh").labels
    assert (label.kind, label.field, label.system_value, label.human_value) == (
        "SUA_TRUONG",
        "people_count",
        "3",
        "4",
    )
    assert (label.actor_id, label.origin_at, label.incident_id) == (operator.actor_id, at, r.incident_id)
    blob = json.dumps(label.model_dump(mode="json"), ensure_ascii=False)
    for secret in ("0900000777", "0900000704", "Nguyễn Thị Lan", "Mỹ Xuân", r.ticket_code):
        assert secret not in blob
    assert "[SĐT]" in label.reason_masked


def test_noop_edit_produces_no_label(center, operator):
    """Duyệt mà giữ nguyên mức, hay lưu mà không đổi giá trị: không phải lần sửa nên không có nhãn."""
    iid = center.ingest(THREE, Channel.ZALO, phone="0900000707").incident_id
    with pytest.raises(ValueError, match="không có trường nào thay đổi"):
        center.fields.edit(iid, operator, "gọi lại, vẫn 3 người", people_count=3)
    center.set_priority(iid, Priority.P2, "nước lên", operator)
    center.record_callback(iid, CallbackResult.SAI_THONG_TIN, "người lạ nghe máy", operator)
    assert (center.incident(iid).state, center.incident(iid).triage.category) == (S.REVIEW, Priority.P2)
    center.review(iid, ReviewDecision(action="giu_muc", reason="gọi lại lần nữa: tin đúng"), operator)
    decided = [e for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert [(e.payload["from"], e.payload["to"]) for e in decided] == [("P3", "P2"), ("P2", "P2")]
    assert [lb.kind for lb in read_labels(center.ledger).labels] == ["DOI_MUC", "KET_QUA_GOI_LAI"]


def test_system_value_is_the_systems_own_value(center, operator, commander):
    """Lần sửa thứ hai vẫn so với mức MÁY xếp, không so với mức người khác vừa đặt; đưa về mức của máy thì không ra nhãn."""
    iid = center.ingest(NOT_P1, Channel.ZALO, phone="0900000705").incident_id
    assert center.incident(iid).triage.category == Priority.P3
    center.set_priority(iid, Priority.P1, "nước lên nhanh", operator)
    center.set_priority(iid, Priority.P2, "nước đứng", commander)
    center.set_priority(iid, Priority.P3, "nước rút", commander)
    run = read_labels(center.ledger)
    assert [(lb.system_value, lb.human_value) for lb in run.labels] == [("P3", "P1"), ("P3", "P2")]
    last = [e.seq for e in center.ledger if e.action == "PRIORITY_OVERRIDE"][-1]
    assert run.back_to_system == [last]


def test_pinning_into_another_commune_is_a_location_label(center_with_map, operator):  # noqa: F811
    """Người ghim vị trí: chỉ ra nhãn khi xã đổi, và nhãn chỉ có mã xã, không có tọa độ."""
    center = center_with_map
    iid = center.ingest("nhà ở xã Hòa Thịnh, Tây Hòa nước ngập tới cổ, có 3 người", Channel.WEB).incident_id
    center.set_location(iid, *HOA_THINH, operator)  # chính xác hơn, vẫn xã đó
    assert read_labels(center.ledger) == ([], [])
    assert list(human_corrections(center.ledger)) == []  # báo cáo sau diễn tập cũng không đếm
    center.set_location(iid, *XUAN_PHUOC, operator)
    (label,) = read_labels(center.ledger).labels
    assert (label.kind, label.field, label.system_value, label.human_value) == (
        "SUA_TRUONG",
        "commune_code",
        "22276",
        "22111",
    )
    assert "13.28" not in label.model_dump_json()


def test_labels_after_a_replay_are_marked_and_repeat_exactly(center, data_dir, operator):
    """AC-F37-09 phần nguồn: nhãn của buổi phát lại mang nguồn ``phat_lai`` dù nơi gọi khai là vận hành thật."""
    folder = data_dir / "scenarios" / "T-NHAN"
    folder.mkdir(parents=True)
    row = {"msg_id": "N-0", "t_offset_s": 0, "text": MSG_A}
    (folder / "messages.jsonl").write_text(json.dumps(row, ensure_ascii=False), encoding="utf-8")
    runner = ReplayRunner(center)
    runner.start(load_scenario(data_dir, "T-NHAN"), 6000)
    runner.wait()
    (iid,) = center.store.incidents
    center.fields.edit(iid, operator, "gọi lại", people_count=7)
    (label,) = read_labels(center.ledger, "van_hanh").labels
    assert label.source == "phat_lai"
    assert label.legal_basis is None  # tin của kịch bản là tổng hợp, không phải dữ liệu cá nhân
    assert read_labels(center.ledger, "van_hanh").labels == [label]


def test_an_unknown_source_is_not_called_real_operation(center, operator):
    iid = center.ingest(NOT_P1, Channel.ZALO, phone="0900000706").incident_id
    center.set_priority(iid, Priority.P1, "nước lên nhanh", operator)
    assert [lb.source for lb in read_labels(center.ledger).labels] == [None]
    assert [lb.source for lb in read_labels(center.ledger, "van_hanh").labels] == ["van_hanh"]


# --- điểm vào ---------------------------------------------------------------------------------------------------------


def _correct(c, text: str = NOT_P1, phone: str = "0900000711") -> str:
    center = c.app.state.center
    iid = center.ingest(text, Channel.ZALO, phone=phone).incident_id
    r = c.post(f"/api/incidents/{iid}/priority", json={"priority": "P1", "reason": WHY}, headers=TRUC)
    assert r.status_code == 200, r.text
    return iid


def _running(center) -> list[str]:
    """Mọi thứ mà việc xuất nhãn không được đụng: cấu hình và ngưỡng, bộ quy tắc, tin gửi, đội, từng sự vụ."""
    from cuunan import RULESET_VERSION
    from cuunan.triage import scoring

    weights = {k: v for k, v in vars(scoring).items() if k.isupper()}
    return [
        center.settings.model_dump_json(),
        RULESET_VERSION,
        repr(weights),
        repr(center.store.outbox),
        *(t.model_dump_json() for t in center.store.teams.values()),
        *(i.model_dump_json() for i in center.store.incidents.values()),
    ]


def test_export_writes_one_record_and_changes_nothing_else(client, data_dir, tmp_path):  # noqa: F811
    iid = _correct(client)
    center = client.app.state.center
    running, entries = _running(center), list(center.ledger)
    r = client.get(EXPORT, headers=CHI_HUY)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/x-ndjson")
    head = entries[-1]
    assert f'filename="nhan-van-hanh-{head.hash[:12]}.jsonl"' in r.headers["content-disposition"]
    summary, *rows = [json.loads(x) for x in r.text.splitlines()]
    assert (summary["kind"], summary["labels"], summary["to_seq"]) == ("summary", 1, head.seq)
    assert (summary["simulated"], summary["note_vi"]) == (True, NOTE_VI)
    assert [(x["incident_id"], x["system_value"], x["human_value"], x["source"]) for x in rows] == [
        (iid, "P3", "P1", "phat_lai")
    ]
    assert {summary["status"], *(x["status"] for x in rows)} == {LABEL_STATUS}
    for secret in ("0900000777", "0900000711", "Nguyễn Thị Lan", "Mỹ Xuân"):
        assert secret not in r.text

    assert _running(center) == running  # không quy tắc, ngưỡng, mức hay tin gửi nào đổi
    added = list(center.ledger)[len(entries) :]
    assert [(e.action, e.actor_id, e.approver_id) for e in added] == [("EXPORT", "chi-huy-a", "chi-huy-a")]
    payload = added[0].payload
    assert (payload["report"], payload["audience"], payload["labels"]) == ("nhan_van_hanh", "noi_bo", 1)
    assert (payload["head"], payload["to_seq"]) == (head.hash, head.seq)
    assert payload["sha256"] == hashlib.sha256(r.content).hexdigest()
    assert center.ledger.verify()

    again = client.get(EXPORT, headers=QUAN_TRI)
    assert [json.loads(x) for x in again.text.splitlines()][1:] == rows  # xuất lại ra đúng các nhãn đó

    # bộ đánh giá từ chối cả tệp, làm nhãn vàng của kịch bản hay của buổi đo người
    folder = data_dir / "scenarios" / "T-NHAN-VANG"
    folder.mkdir(parents=True)
    (folder / "messages.jsonl").write_text('{"msg_id": "m1", "text": "x"}\n', encoding="utf-8")
    (folder / "labels.jsonl").write_bytes(r.content)
    with pytest.raises(OperatingLabelsRejectedError):
        load_scenario(data_dir, "T-NHAN-VANG")
    with pytest.raises(ValueError, match="chưa rà"):
        human_baseline._load_label_map(folder / "labels.jsonl")


def test_a_file_without_labels_is_still_refused_as_gold(client, data_dir):  # noqa: F811
    r = client.get(EXPORT, headers=CHI_HUY)
    assert len(r.text.splitlines()) == 1
    folder = data_dir / "scenarios" / "T-RONG"
    folder.mkdir(parents=True)
    (folder / "messages.jsonl").write_text('{"msg_id": "m1", "text": "x"}\n', encoding="utf-8")
    (folder / "labels.jsonl").write_bytes(r.content)
    with pytest.raises(OperatingLabelsRejectedError):
        load_scenario(data_dir, "T-RONG")
    assert human_baseline.OPERATING_LABEL == LABEL_STATUS


def test_the_summary_groups_with_evidence_and_writes_nothing(client):  # noqa: F811
    _correct(client)
    iid = _correct(client, NOT_P1.replace("Mỹ Xuân", "Phú Hiệp"), "0900000712")
    center = client.app.state.center
    center.fields.edit(iid, _duty(), "gọi lại", people_count=9)
    running, before = _running(center), len(center.ledger)
    body = client.get(STATS, headers=QUAN_TRI).json()
    assert (_running(center), len(center.ledger)) == (running, before)
    assert (body["status"], body["simulated"], body["note_vi"]) == (LABEL_STATUS, True, NOTE_VI)
    assert (body["labels"], body["by_kind"]) == (3, {"DOI_MUC": 2, "SUA_TRUONG": 1})
    level, field = body["groups"]
    seqs = [e.seq for e in center.ledger if e.action == "PRIORITY_OVERRIDE"]
    assert (level["kind"], level["count"], level["ledger_seqs"]) == ("DOI_MUC", 2, seqs)
    assert level["changes"] == [{"system": "P3", "human": "P1", "n": 2}]
    assert level["review_vi"].startswith("Xem lại quy tắc xếp mức")
    assert (field["field"], field["count"], field["changes"]) == ("people_count", 1, [])
    assert body["back_to_system"]["count"] == 0
    assert "0900000777" not in json.dumps(body)


def _duty():
    from cuunan.domain.state_machine import Actor

    return Actor(ActorKind.HUMAN, "truc-b", Role.TRUC_XA)


@pytest.mark.parametrize("url", [EXPORT, STATS])
def test_only_commander_and_admin_may_read_labels(client, url):  # noqa: F811
    assert client.get(url).status_code == 401
    center = client.app.state.center
    for who in (TRUC, DOI):
        before = len(center.ledger)
        r = client.get(url, headers=who)
        assert (r.status_code, r.json()["op"]) == (403, "ledger.export")
        assert [e.action for e in list(center.ledger)[before:]] == ["AUTH:TU_CHOI"]


@pytest.mark.parametrize("url", [EXPORT, STATS])
def test_a_broken_chain_gives_409_and_no_file(client, url):  # noqa: F811
    _correct(client)
    ledger = client.app.state.center.ledger
    ledger._entries[2] = ledger._entries[2].model_copy(update={"at": T0 - timedelta(days=1)})
    before = len(ledger)
    r = client.get(url, headers=CHI_HUY)
    assert r.status_code == 409
    assert "chuỗi băm đứt tại số thứ tự 2" in r.json()["detail"]
    assert "content-disposition" not in r.headers
    assert len(ledger) == before  # không có tệp thì không có bản ghi EXPORT


@pytest.mark.parametrize("url", [EXPORT, STATS])
def test_labels_wait_while_a_blind_assessment_is_open(client, url):  # noqa: F811
    r = client.post("/api/blind-assessment/mode", json={"on": True, "reason": "tập huấn"}, headers=CHI_HUY)
    assert r.status_code == 200
    client.app.state.center.ingest(MSG_A, Channel.ZALO)
    r = client.get(url, headers=CHI_HUY)
    assert r.status_code == 409
    assert "Còn 1 ca bạn chưa chốt mức độc lập" in r.json()["detail"]


def test_an_account_gets_labels_of_its_own_communes_only(scoped):  # noqa: F811
    c, ids = scoped
    center = c.app.state.center
    for name in ("hoa_thinh", "son_thanh", "no_place"):
        center.fields.edit(ids[name], _duty(), "gọi lại", people_count=9)
    assert login(c, "chi-huy-hoa-thinh").status_code == 200
    summary, *rows = [json.loads(x) for x in c.get(EXPORT).text.splitlines()]
    assert {x["incident_id"] for x in rows} == {ids["hoa_thinh"], ids["no_place"]}
    assert summary["labels"] == len(rows) == 2
    assert c.get(STATS).json()["labels"] == 2
    c.cookies.clear()
    assert login(c, "chi-huy-hai-xa").status_code == 200
    assert c.get(STATS).json()["labels"] == 3
