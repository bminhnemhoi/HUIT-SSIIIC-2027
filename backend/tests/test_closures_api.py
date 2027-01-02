"""F23 T021, T042 (GĐ1): vùng chặn đường do người vẽ (contracts/routing-api.md mục 2–4, FR-019).

- Thêm vùng chặn: lớp lên phiên bản mới; đúng một bản ghi ``CLOSURE:THEM``, chỉ có băm lý do, không tọa độ, không số
  điện thoại; phương án đang chờ duyệt chỉ bị gắn cờ ``closures_changed``, không tính lại; phát ``closures.changed``.
- Gửi lại đúng đa giác đang có: trả mã cũ, không sinh phiên bản thừa, không ghi thêm.
- Chỉ ``truc_xa`` và ``chi_huy`` được vẽ, gỡ; đội bị chặn và có bản ghi ``AUTH:TU_CHOI``.
- Đa giác hỏng, ngoài địa bàn hay thiếu lý do: 422, lớp giữ phiên bản cũ. Gỡ vùng ngập lưu sẵn: 409.
- Vùng do người vẽ còn sau khi dựng lại ``CommandCenter`` trên cùng thư mục trạng thái; tệp hỏng thì báo chưa khôi phục
  và ``closures_snapshot`` là phiên bản thực đang dùng.

Đa giác tổng hợp, quanh (109.10, 13.05) trong địa bàn Phú Yên cũ; số điện thoại dạng 0900000xxx.
"""

from __future__ import annotations

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.auth.permissions import RoleDeniedError
from cuunan.domain.enums import Channel, SenderKind
from cuunan.service import CommandCenter, PlanDecision
from tests.test_center_flow import MSG_A

RING = [[109.10, 13.05], [109.12, 13.05], [109.12, 13.07], [109.10, 13.07], [109.10, 13.05]]
REASON = "Đội báo cầu tràn ngập sâu, xe không qua được, gọi anh Ba 0900000777"
NHA_TRANG = [[109.18, 12.24], [109.20, 12.24], [109.20, 12.26], [109.18, 12.26], [109.18, 12.24]]


@pytest.fixture
def client(settings, monkeypatch) -> Iterator[TestClient]:
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


def _entries(center, action):
    return [e for e in center.ledger if e.action == action]


def _headers(role="truc_xa", actor="truc-xa-01"):
    return {"X-Actor-Id": actor, "X-Actor-Role": role}


def test_drawn_closure_new_version_one_ledger_entry(center, operator):
    before = center.closures_view()
    out = center.add_closure(RING, REASON, operator)
    assert out["created"] is True
    assert out["closure_id"].startswith("cl-")
    assert out["closures_snapshot"] != before["closures_snapshot"]
    [entry] = _entries(center, "CLOSURE:THEM")
    assert entry.payload["closure_id"] == out["closure_id"]
    assert entry.payload["closures_snapshot"] == out["closures_snapshot"]
    assert len(entry.payload["reason_hash"]) == 64
    assert entry.at == center.now()
    raw = json.dumps(entry.payload, ensure_ascii=False)
    assert "0900000777" not in raw
    assert "cầu tràn" not in raw
    assert "109.1" not in raw  # nhật ký không mang tọa độ vùng chặn
    view = center.closures_view()
    assert view["closures_snapshot"] == out["closures_snapshot"]
    [drawn] = [f for f in view["features"] if f["properties"]["kind"] == "nguoi_ve"]
    assert drawn["properties"]["closure_id"] == out["closure_id"]
    assert "reason" not in drawn["properties"]
    assert "drawn_by" not in drawn["properties"]
    assert drawn["geometry"]["coordinates"] == [RING]


def test_pending_plan_flagged_not_recomputed(center, operator, commander):
    center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch(commander)
    assert plan["status"] == "DE_XUAT"
    assert plan["closures_changed"] is False
    seq = center.store.events_since(0)[-1].seq

    out = center.add_closure(RING, REASON, operator)

    assert out["pending_plans_flagged"] == [plan["plan_id"]]
    stored = center.store.plans[plan["plan_id"]]
    assert stored.closures_changed is True
    assert stored.status == "DE_XUAT"
    assert [a.model_dump(mode="json") for a in stored.assignments] == plan["assignments"]
    kinds = [e.kind for e in center.store.events_since(seq)]
    assert "closures.changed" in kinds
    assert "plan.proposed" not in kinds  # không tính lại


def test_team_role_cannot_draw_closure(center, team_lead, client):
    with pytest.raises(RoleDeniedError):
        center.add_closure(RING, REASON, team_lead)
    assert _entries(center, "CLOSURE:THEM") == []
    assert _entries(center, "AUTH:TU_CHOI")
    r = client.post("/api/closures", json={"polygon": RING, "reason": REASON}, headers=_headers("doi_truong"))
    assert r.status_code == 403


def test_same_closure_twice_is_one_version(center, operator, client):
    first = center.add_closure(RING, REASON, operator)
    again = center.add_closure(RING, "lý do khác", operator)
    assert again["created"] is False
    assert again["closure_id"] == first["closure_id"]
    assert again["closures_snapshot"] == first["closures_snapshot"]
    assert len(_entries(center, "CLOSURE:THEM")) == 1
    other = [[x + 0.05, y] for x, y in RING]
    r1 = client.post("/api/closures", json={"polygon": other, "reason": REASON}, headers=_headers())
    r2 = client.post("/api/closures", json={"polygon": other, "reason": REASON}, headers=_headers())
    assert (r1.status_code, r2.status_code) == (201, 200)
    assert r1.json()["closure_id"] == r2.json()["closure_id"]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ({"polygon": RING[:-1], "reason": REASON}, "khép kín"),
        (
            {
                "polygon": [
                    [109.10, 13.05],
                    [109.12, 13.07],
                    [109.12, 13.05],
                    [109.10, 13.07],
                    [109.10, 13.05],
                ],
                "reason": REASON,
            },
            "tự cắt",
        ),
        ({"polygon": NHA_TRANG, "reason": REASON}, "ngoài địa bàn"),
        ({"polygon": RING, "reason": " "}, ""),
    ],
    ids=["khong-khep", "tu-cat", "ngoai-dia-ban", "thieu-ly-do"],
)
def test_invalid_closure_rejected_layer_unchanged(center, client, body, message):
    before = client.get("/api/reference/closures").json()["closures_snapshot"]
    r = client.post("/api/closures", json=body, headers=_headers())
    assert r.status_code == 422
    assert message in r.text
    assert client.get("/api/reference/closures").json()["closures_snapshot"] == before


def test_remove_drawn_closure_but_not_stored_flood_zone(center, operator, client):
    base = center.closures_view()["closures_snapshot"]
    added = center.add_closure(RING, REASON, operator)
    removed = center.remove_closure(added["closure_id"], "Nước đã rút, đội xác nhận xe qua được", operator)
    assert removed["closures_snapshot"] == base
    [entry] = _entries(center, "CLOSURE:GO")
    assert entry.payload["closure_id"] == added["closure_id"]
    assert "rút" not in json.dumps(entry.payload, ensure_ascii=False)
    flood_id = next(f["properties"]["closure_id"] for f in center.closures_view()["features"])
    r = client.request(
        "DELETE", f"/api/closures/{flood_id}", json={"reason": "thử gỡ"}, headers=_headers("chi_huy")
    )
    assert r.status_code == 409
    assert "vùng ngập lưu sẵn chỉ đổi khi thay lớp dữ liệu" in r.text
    r = client.request("DELETE", "/api/closures/cl-khong-co", json={"reason": "thử"}, headers=_headers())
    assert r.status_code == 404


def test_drawn_closures_survive_restart(settings, clock, operator):
    first = CommandCenter(settings, use_configured_client=False, clock=clock)
    added = first.add_closure(RING, REASON, operator)
    gone = first.add_closure([[x + 0.05, y] for x, y in RING], REASON, operator)
    first.remove_closure(gone["closure_id"], "đã thông", operator)

    again = CommandCenter(settings, use_configured_client=False, clock=clock)
    view = again.closures_view()
    assert view["restored"] is True
    assert view["closures_snapshot"] == first.closures_view()["closures_snapshot"]
    ids = {f["properties"]["closure_id"] for f in view["features"]}
    assert added["closure_id"] in ids
    assert gone["closure_id"] not in ids
    stored = (settings.state_dir / "closures.jsonl").read_text(encoding="utf-8")
    assert "0900000777" not in stored  # lý do lưu là bản đã che

    with (settings.state_dir / "closures.jsonl").open("a", encoding="utf-8") as fh:
        fh.write("{hỏng\n")
    broken = CommandCenter(settings, use_configured_client=False, clock=clock)
    view = broken.closures_view()
    assert view["restored"] is False  # màn điều động báo chưa khôi phục
    # closures_snapshot là lớp thực đang dùng (chỉ vùng ngập lưu sẵn), không giả như đã có vùng người vẽ
    assert not any(f["properties"]["kind"] == "nguoi_ve" for f in view["features"])
    assert (
        view["closures_snapshot"]
        == CommandCenter(
            settings.model_copy(update={"state_dir": settings.state_dir / "khac"}),
            use_configured_client=False,
            clock=clock,
        ).closures_view()["closures_snapshot"]
    )


def test_flagging_a_plan_keeps_its_inputs_hash(center, operator, commander):
    """F02 FR-008 (AC-F02-03): vùng chặn vẽ thêm lúc chờ duyệt không làm bản ghi duyệt lệch băm với bản ghi đề xuất."""
    r = center.ingest(MSG_A, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN)
    plan = center.propose_dispatch(commander)
    center.add_closure(RING, REASON, operator)
    center.decide_plan(plan["plan_id"], PlanDecision(approve=[r.incident_id]), commander)
    [proposed], [approved] = _entries(center, "PLAN:DE_XUAT"), _entries(center, "PLAN:DA_DUYET")
    assert approved.inputs_hash == proposed.inputs_hash
    assert approved.payload["closures_changed"] is True  # người đọc nhật ký biết lúc duyệt lớp chặn đã đổi
