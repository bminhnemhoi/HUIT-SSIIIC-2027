"""F26 FR-012 (AC-F26-02): báo cáo nhanh, bản CAP và hộp thư đi theo xã của tài khoản khi chạy ở chế độ đăng nhập.

Bản CAP mang tọa độ của từng P1, P2 nên lập báo cáo cũng là đọc sự vụ: tài khoản một xã chỉ lập, xem, duyệt và tải được báo
cáo của xã mình. Tiêu đề ghi rõ xã, để số của một xã không bị đọc thành số của cả địa bàn. Ở chế độ demo không lọc.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.domain.enums import Channel, Role
from cuunan.reports import CAP_NS
from cuunan.reports.scope import area_vi
from tests.asgi_stream import read_stream
from tests.test_auth_login import ledger_actions, login, login_settings, write_accounts
from tests.test_auth_scope import (
    HOA_THINH,
    MSG_HOA_THINH,
    MSG_NO_PLACE,
    MSG_SON_THANH,
    SON_THANH,
    _account,
)

Q = f"{{{CAP_NS}}}"
OUT_OF_SCOPE = "Báo cáo này không thuộc xã bạn phụ trách"


@pytest.fixture
def scoped(settings: Settings, tmp_path: Path, monkeypatch) -> Iterator[tuple[TestClient, dict[str, str]]]:
    write_accounts(
        tmp_path / "accounts.json",
        _account("chi-huy-hoa-thinh", Role.CHI_HUY, HOA_THINH),
        _account("truc-hoa-thinh", Role.TRUC_XA, HOA_THINH),
        _account("chi-huy-son-thanh", Role.CHI_HUY, SON_THANH),
        _account("chi-huy-hai-xa", Role.CHI_HUY, HOA_THINH, SON_THANH),
    )
    configured = login_settings(settings, tmp_path)
    monkeypatch.setattr(api, "get_settings", lambda: configured)
    with TestClient(api.app) as c:
        center = c.app.state.center  # pyright: ignore
        ids = {
            name: center.ingest(text, Channel.ZALO).incident_id
            for name, text in (
                ("hoa_thinh", MSG_HOA_THINH),
                ("son_thanh", MSG_SON_THANH),
                ("no_place", MSG_NO_PLACE),
            )
        }
        yield c, ids


def _as(client: TestClient, user: str) -> TestClient:
    client.cookies.clear()
    assert login(client, user).status_code == 200
    return client


def _draft(client: TestClient, user: str) -> dict:
    r = _as(client, user).post("/api/reports/drafts")
    assert r.status_code == 201, r.text
    return r.json()


def _approve(client: TestClient, user: str, report: dict) -> int:
    body = {"fingerprint": report["fingerprint"]}
    return _as(client, user).post(f"/api/reports/{report['report_id']}/approve", json=body).status_code


def _areas(xml: str) -> list[str]:
    return [a.text or "" for a in ET.fromstring(xml).iter(f"{Q}areaDesc")]


def test_the_preview_counts_only_own_communes_and_names_them(scoped):
    client, _ = scoped
    one = _as(client, "truc-hoa-thinh").get("/api/reports/sitrep").json()
    assert one["numbers"]["incidents_total"] == 2  # sự vụ của xã và sự vụ chưa rõ xã (R7, I6)
    assert set(one["numbers"]["by_commune"]) == {"Xã Hòa Thịnh", "Chưa rõ vị trí"}
    assert "Sơn Thành" not in one["text_vi"]
    assert _title(one["text_vi"]).endswith("— Xã Hòa Thịnh, Đắk Lắk")
    two = _as(client, "chi-huy-hai-xa").get("/api/reports/sitrep").json()
    assert two["numbers"]["incidents_total"] == 3
    assert "Xã Sơn Thành, Xã Hòa Thịnh, Đắk Lắk" in _title(two["text_vi"])


def test_a_draft_and_its_cap_carry_only_own_communes(scoped):
    client, ids = scoped
    report = _draft(client, "truc-hoa-thinh")
    assert report["communes"] == [HOA_THINH]
    assert report["numbers"]["incidents_total"] == 2
    assert "Sơn Thành" not in report["text_vi"]
    xml = report["cap"]["xml"]
    assert ids["hoa_thinh"] in xml
    assert ids["son_thanh"] not in xml
    assert len(_areas(xml)) == report["cap"]["area_count"] == 1
    headline = ET.fromstring(xml).findtext(f"{Q}info/{Q}headline") or ""
    assert headline.endswith("đang mở tại Xã Hòa Thịnh, Đắk Lắk")


def test_a_report_covering_another_commune_cannot_be_read_signed_or_exported(scoped):
    client, _ = scoped
    both = _draft(client, "chi-huy-hai-xa")
    assert len(_areas(both["cap"]["xml"])) == 2
    base = f"/api/reports/{both['report_id']}"
    _as(client, "chi-huy-hoa-thinh")
    before = len([e for e in ledger_actions(client) if e.action == "AUTH:TU_CHOI"])
    calls = [
        client.get(base),
        client.get(f"{base}/anchor-check"),
        client.get(f"{base}/export", params={"format": "cap"}),
        client.post(f"{base}/approve", json={"fingerprint": both["fingerprint"]}),
    ]
    assert [(r.status_code, r.json()["detail"]) for r in calls] == [(403, OUT_OF_SCOPE)] * 4
    denials = [e for e in ledger_actions(client) if e.action == "AUTH:TU_CHOI"][before:]
    assert [(e.payload["reason"], e.payload["report_id"]) for e in denials] == [
        ("pham_vi_xa", both["report_id"])
    ] * 4
    center = client.app.state.center  # pyright: ignore
    assert center.store.reports[both["report_id"]].status == "nhap"
    # Chiều ngược lại: người phụ trách cả hai xã mở và duyệt được báo cáo của một xã
    one = _draft(client, "truc-hoa-thinh")
    assert _approve(client, "chi-huy-hai-xa", one) == 200


def test_a_report_without_a_recorded_scope_is_not_opened_by_a_commune_account(scoped):
    """Bản lập trước khi báo cáo ghi xã (hoặc lập ở chế độ demo) là số của cả trạm: có thể mang tọa độ của xã khác."""
    client, _ = scoped
    center = client.app.state.center  # pyright: ignore
    report = _draft(client, "chi-huy-hoa-thinh")
    stored = center.store.reports[report["report_id"]]
    center.store.reports[report["report_id"]] = stored.model_copy(update={"communes": None})
    assert client.get(f"/api/reports/{report['report_id']}").status_code == 403


def test_the_cap_shortcut_never_hands_over_another_scopes_report(scoped):
    client, ids = scoped
    both = _draft(client, "chi-huy-hai-xa")
    assert _approve(client, "chi-huy-hai-xa", both) == 200
    r = _as(client, "chi-huy-hoa-thinh").get("/api/reports/cap")
    assert r.status_code == 403  # chưa có bản duyệt nào của đúng phạm vi: POL-006 hỏi chỉ huy
    assert ids["son_thanh"] not in r.text
    own = _draft(client, "chi-huy-hoa-thinh")
    assert _approve(client, "chi-huy-hoa-thinh", own) == 200
    assert len(_areas(client.get("/api/reports/cap").text)) == 1
    assert len(_areas(_as(client, "chi-huy-hai-xa").get("/api/reports/cap").text)) == 2


def test_a_queued_export_covers_the_communes_of_who_asked(scoped):
    """Chỉ huy của nhiều xã ký yêu cầu của cán bộ một xã: bản phát hành chỉ có xã đó, và người yêu cầu tải được nó. Chỉ huy
    không phụ trách xã đó thì không ký được, và yêu cầu vẫn chờ."""
    client, ids = scoped
    asked = _as(client, "truc-hoa-thinh").get("/api/reports/cap")
    assert asked.status_code == 403
    path = f"/api/policy/pending/{asked.json()['action_id']}"
    signed = _as(client, "chi-huy-son-thanh").post(f"{path}/decision", json={"approve": True})
    assert (signed.status_code, signed.json()["detail"]) == (403, OUT_OF_SCOPE)
    signed = _as(client, "chi-huy-hai-xa").post(f"{path}/decision", json={"approve": True})
    assert signed.status_code == 200, signed.text
    assert signed.json()["status"] == "DA_DUYET"
    got = _as(client, "truc-hoa-thinh").get(f"{path}/result")
    assert got.status_code == 200, got.text
    assert len(_areas(got.text)) == 1
    assert ids["son_thanh"] not in got.text
    assert _as(client, "chi-huy-son-thanh").get(f"{path}/result").status_code == 403


def _title(text: str) -> str:
    """Dòng tiêu đề, ngay sau dòng DIỄN TẬP của dữ liệu thử (F17 FR-016)."""
    return text.splitlines()[1]


def _release(client: TestClient, user: str) -> ET.Element:
    report = _draft(client, user)
    assert _approve(client, user, report) == 200
    r = client.get(
        f"/api/reports/{report['report_id']}/export", params={"format": "cap", "audience": "cap_tren"}
    )
    assert r.status_code == 200, r.text
    return ET.fromstring(r.text)


def test_a_cap_update_only_replaces_the_alert_of_the_same_communes(scoped):
    """CAP 1.2: ``Update`` thay hẳn bản nó trỏ tới. Bản của một xã mà thay bản của hai xã thì bên nhận bỏ mất các điểm cần
    cứu của xã kia."""
    client, _ = scoped
    both = _release(client, "chi-huy-hai-xa")
    one = _release(client, "chi-huy-hoa-thinh")
    assert one.findtext(f"{Q}msgType") == "Alert"
    assert one.find(f"{Q}references") is None
    again = _release(client, "chi-huy-hai-xa")
    assert again.findtext(f"{Q}msgType") == "Update"
    assert (both.findtext(f"{Q}identifier") or "?") in (again.findtext(f"{Q}references") or "")


def test_the_event_stream_does_not_announce_another_scopes_report(scoped):
    client, _ = scoped
    both = _draft(client, "chi-huy-hai-xa")
    own = _draft(client, "chi-huy-hoa-thinh")
    body = read_stream(client, "/api/events", "since=0", seconds=1.5).text
    assert own["report_id"] in body
    assert both["report_id"] not in body


def test_the_outbox_shows_only_messages_about_own_communes(scoped):
    client, ids = scoped
    center = client.app.state.center  # pyright: ignore
    with center.store.lock:
        code = {name: center.store.incidents[iid].ticket_code for name, iid in ids.items()}
    _as(client, "truc-hoa-thinh")
    shown = {m["ticket_code"] for m in client.get("/api/outbox").json()}
    assert {code["hoa_thinh"], code["no_place"]} <= shown
    assert code["son_thanh"] not in shown
    last = client.get("/api/outbox", params={"limit": 1}).json()
    assert [m["ticket_code"] for m in last] != [code["son_thanh"]]  # lọc trước, cắt sau
    assert len(last) == 1


def test_outbox_delivery_counts_and_rows_follow_the_scope(scoped):
    client, ids = scoped
    center = client.app.state.center  # pyright: ignore
    center.ingest(MSG_HOA_THINH, Channel.SMS, phone="0900000777")
    center.ingest(MSG_SON_THANH, Channel.SMS, phone="0900000778")
    everyone = _as(client, "chi-huy-hai-xa").get("/api/outbox/delivery").json()
    assert ids["son_thanh"] in {r["incident_id"] for r in everyone["items"]}
    mine = _as(client, "truc-hoa-thinh").get("/api/outbox/delivery").json()
    assert ids["son_thanh"] not in {r["incident_id"] for r in mine["items"]}
    assert mine["items"]
    assert sum(mine["counts"].values()) == len(mine["items"]) < sum(everyone["counts"].values())


def test_demo_mode_reports_the_whole_station(settings: Settings, monkeypatch):
    monkeypatch.setattr(api, "get_settings", lambda: settings)
    with TestClient(api.app) as c:
        center = c.app.state.center  # pyright: ignore
        for text in (MSG_HOA_THINH, MSG_SON_THANH):
            center.ingest(text, Channel.ZALO)
        body = c.get("/api/reports/sitrep").json()
        assert body["numbers"]["incidents_total"] == 2
        assert _title(body["text_vi"]).endswith("— Đắk Lắk")
        report = c.post(
            "/api/reports/drafts", headers={"X-Actor-Id": "chi-huy-a", "X-Actor-Role": "chi_huy"}
        ).json()
        assert report["communes"] is None
        assert len(_areas(report["cap"]["xml"])) == 2


def test_the_title_stays_short_and_true_for_a_long_list(center):
    provinces = ["Đắk Lắk"]
    codes = sorted(center.resolver.area.commune_radius_m)
    assert area_vi(None, center.resolver, provinces) == "Đắk Lắk"
    assert area_vi(codes, center.resolver, provinces) == "Đắk Lắk"  # đủ mọi xã của địa bàn
    many = area_vi([HOA_THINH, SON_THANH, *[c for c in codes if c not in {HOA_THINH, SON_THANH}][:3]], center.resolver, provinces)  # fmt: skip
    assert many.endswith("và 2 xã, phường khác, Đắk Lắk")
    assert area_vi(["99999"], center.resolver, provinces) == "xã mã 99999, Đắk Lắk"
