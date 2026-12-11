"""API hàng "Cần người xem" (F03 T006, T020, T021; AC-F03-09, AC-F03-13, AC-F03-14), theo
`specs/003-supervisor-graph/contracts/needs-review-api.md`.

`GET /api/needs-review` và `POST /api/needs-review/{item_id}/rerun` chưa có (F03 T007, T008, T022), nên mọi ca là xfail
strict với `raises=AssertionError`: khi API xong chúng XPASS và bộ kiểm đỏ để nhắc gỡ dấu. Mô hình hỏng được gài qua
`CommandCenter(settings, client=...)` bằng máy khách giả cục bộ.

Giả định cần T007 xác nhận: ba loại lỗi dùng ở đây là cấu trúc sai (`LlmError` "ValidationError"), sai nghĩa (đầu ra
mâu thuẫn) và hết thời gian (`LlmError` "timed out", đúng câu lỗi mà máy khách Ollama hiện ném) ứng với lý do
`sai_cau_truc`, `sai_nghia`, `het_thoi_gian` của data-model mục 1.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import LlmProvider
from cuunan.extraction import LlmError
from cuunan.service import CommandCenter
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC
from tests.test_center_flow import MSG_A
from tests.test_needs_review import BrokenLlm, ContradictoryLlm

pytestmark = pytest.mark.xfail(
    strict=True,
    reason="chờ F03 T007, T008, T022: GET /api/needs-review và rerun",
    raises=AssertionError,
)

STRUCTURE = LlmError("ollama: ValidationError (1 lỗi)")
TIMEOUT = LlmError("ollama: timed out")

# Ba tin ở ba xã khác nhau (đã kiểm: ba sự vụ riêng, không bị gộp), nhãn trong ngoặc để máy khách giả chọn loại lỗi.
TEXT_STRUCTURE = MSG_A
TEXT_SEMANTIC = (
    "Cứu với nước lên tới mái rồi, nhà ở xã Hòa Mỹ huyện Tây Hòa Phú Yên, có ông già 80 tuổi nằm liệt (hai)"
)
TEXT_TIMEOUT = (
    "Cứu với nước ngập sâu, nhà ở xã Hòa Phong huyện Tây Hòa Phú Yên, có hai cháu nhỏ không ra được (ba)"
)


@pytest.fixture
def client(settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        yield c


@pytest.fixture
def install(settings, monkeypatch):
    """Thay trung tâm của ứng dụng bằng bản dùng máy khách giả; `monkeypatch` trả lại trung tâm cũ khi kiểm thử xong."""

    def _install(llm: BrokenLlm) -> None:
        center = CommandCenter(settings.model_copy(update={"llm_provider": LlmProvider.OLLAMA}), client=llm)
        monkeypatch.setattr(api.app.state, "center", center)

    return _install


def _send(client, text: str, phone: str | None = None) -> dict:
    r = client.post("/api/messages", json={"text": text, "channel": "zalo", "phone": phone})
    assert r.status_code == 201
    return r.json()


def _queue(client, headers=TRUC, **params) -> list[dict]:
    r = client.get("/api/needs-review", params=params, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def _ledger(client, action: str) -> list[dict]:
    r = client.get("/api/ledger", headers=CHI_HUY)
    assert r.status_code == 200, r.text
    return [e for e in r.json() if e["action"] == action]


class ByMarkerLlm(BrokenLlm):
    """Một máy khách cho cả ba loại lỗi, chọn theo nhãn trong tin: "(hai)" sai nghĩa, "(ba)" hết thời gian, còn lại sai
    cấu trúc."""

    def __init__(self) -> None:
        super().__init__(STRUCTURE)
        self._contradictory = ContradictoryLlm()

    def extract(self, text: str, *, large: bool = False):
        self.calls += 1
        if "(hai)" in text:
            return self._contradictory.extract(text, large=large)
        if "(ba)" in text:
            raise TIMEOUT
        raise STRUCTURE


def test_list_shows_text_reason_attempts(client, install):
    install(BrokenLlm(STRUCTURE))
    sent = _send(client, MSG_A, phone="0900000123")
    items = _queue(client)
    assert len(items) == 1
    [item] = items
    assert item["incident_id"] == sent["incident_id"]
    assert item["reason"] == "sai_cau_truc"
    assert item["reason_vi"]
    assert item["attempts"] == 2
    assert item["status"] == "mo"
    assert "0900000123" not in item["text_redacted"]  # văn bản tin đã che số
    assert "[SĐT]" in item["text_redacted"]


def test_list_needs_an_allowed_role(client, install):
    install(BrokenLlm(STRUCTURE))
    _send(client, MSG_A)
    assert client.get("/api/needs-review", headers=DOI).status_code == 403
    assert client.get("/api/needs-review").status_code == 401
    for who in (TRUC, CHI_HUY, QUAN_TRI):
        assert client.get("/api/needs-review", headers=who).status_code == 200


def test_filter_by_reason(client, install):
    """AC-F03-13: ba tin ba loại lỗi, mỗi mục có đúng lý do; lọc theo lý do trả đúng tập."""
    install(ByMarkerLlm())
    incident_of = {
        "sai_cau_truc": _send(client, TEXT_STRUCTURE)["incident_id"],
        "sai_nghia": _send(client, TEXT_SEMANTIC)["incident_id"],
        "het_thoi_gian": _send(client, TEXT_TIMEOUT)["incident_id"],
    }
    assert len(set(incident_of.values())) == 3, "ba tin phải thành ba sự vụ riêng"
    assert {i["reason"] for i in _queue(client)} == set(incident_of)
    for reason, incident_id in incident_of.items():
        only = _queue(client, reason=reason)
        assert [i["reason"] for i in only] == [reason]
        assert only[0]["incident_id"] == incident_id


def test_rerun_replaces_entry_and_logs_actor(client, install):
    """AC-F03-14: chạy lại thì kết quả mới thay mục cũ và nhật ký ghi ai bấm."""
    install(BrokenLlm(STRUCTURE))
    sent = _send(client, MSG_A)
    items = _queue(client)
    assert len(items) == 1
    [item] = items
    # Mô hình vẫn hỏng khi chạy lại: mục mới phải thay mục cũ.
    r = client.post(f"/api/needs-review/{item['item_id']}/rerun", headers=TRUC)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "da_chay_lai"
    assert body["incident_id"] == sent["incident_id"]  # cập nhật sự vụ có sẵn, không tạo sự vụ thứ hai
    assert body["new_item_id"]
    assert body["new_item_id"] != item["item_id"]
    assert [i["item_id"] for i in _queue(client)] == [body["new_item_id"]]
    logged = _ledger(client, "NEEDS_REVIEW:CHAY_LAI")
    assert len(logged) == 1
    assert logged[0]["actor_id"] == TRUC["X-Actor-Id"]
    assert logged[0]["payload"]["item_id"] == item["item_id"]


def test_rerun_unknown_item_is_404_and_closed_item_is_409(client, install):
    install(BrokenLlm(STRUCTURE))
    _send(client, MSG_A)
    items = _queue(client)
    assert len(items) == 1
    [item] = items
    assert client.post("/api/needs-review/khong-co/rerun", headers=TRUC).status_code == 404
    assert client.post(f"/api/needs-review/{item['item_id']}/rerun", headers=TRUC).status_code == 200
    again = client.post(f"/api/needs-review/{item['item_id']}/rerun", headers=TRUC)
    assert again.status_code == 409  # mục không còn `mo`


def test_rerun_is_for_desk_and_commander_only(client, install):
    install(BrokenLlm(STRUCTURE))
    _send(client, MSG_A)
    items = _queue(client)
    assert len(items) == 1
    [item] = items
    for who in (DOI, QUAN_TRI):
        assert client.post(f"/api/needs-review/{item['item_id']}/rerun", headers=who).status_code == 403
    assert client.post(f"/api/needs-review/{item['item_id']}/rerun", headers=CHI_HUY).status_code == 200
