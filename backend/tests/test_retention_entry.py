"""Hai đường gọi xóa theo hạn lưu: lệnh ``cuunan-retention`` khi máy chủ đã tắt, và cặp API khi máy chủ đang chạy."""

from __future__ import annotations

import json
import re
import sqlite3

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import Channel, IncidentState, Role
from cuunan.domain.models import PURGED_TEXT
from cuunan.ops import retention as cli
from cuunan.ops.retention import holdings_on_disk
from cuunan.service import CommandCenter
from cuunan.service.retention import ACTION, plan_of
from cuunan.store.audio import AudioPurgedError
from cuunan.store.sqlite import SqliteStore
from tests.durable_tools import durable, kill, snapshot
from tests.test_api import CHI_HUY, DOI, QUAN_TRI, TRUC, client
from tests.test_auth_login import login_settings, make_account, write_accounts
from tests.test_center_flow import MSG_OTHER_P1
from tests.test_data_requests import COMPLAINT, admin
from tests.test_retention import (
    NONE_DUE,
    OTHER_PHONE,
    PHONE,
    close,
    desk,
    only_durable,
    picture,
    purges,
    report,
    voice,
)

__all__ = ["admin", "client", "desk"]

DUE = NONE_DUE | {"messages": 1, "incidents": 1, "images": 1, "audio": 1, "contacts": 1}


@pytest.fixture
def left_over(desk, clock):
    """Một phiên đã tắt: một sự vụ quá hạn, một sự vụ mở, một phản ánh mở. Trả (cấu hình, mã tin quá hạn, mở máy lại)."""
    center = desk()
    old = report(center, audio_refs=[voice(center)], images=[picture()])
    report(center, MSG_OTHER_P1, OTHER_PHONE, images=[picture(2)])
    center.accept(COMPLAINT, Channel.ZALO, phone=OTHER_PHONE)
    close(center, old)
    clock.advance(days=30)
    settings, before = center.settings, (snapshot(center), len(center.ledger))
    kill(center)
    return settings, old, before


@only_durable
def test_the_command_counts_without_changing_anything(left_over, desk, clock, capsys, admin):
    settings, _, before = left_over
    with holdings_on_disk(settings, clock) as held:
        cold = plan_of(held)
    assert cli.main([], settings=settings, clock=clock) == 0
    out = capsys.readouterr().out
    assert "chưa xóa gì" in out
    assert "Tin gốc (nội dung, địa chỉ, vị trí kèm tin): 1\n" in out
    assert PHONE not in out
    center = desk()
    assert purges(center) == []
    assert snapshot(center) == before[0]
    assert cold == center.retention.plan(
        admin
    )  # đếm trên đĩa và đếm ở bàn trực đang chạy ra đúng cùng một kế hoạch
    assert cold.counts.as_dict() == DUE


@only_durable
def test_the_command_purges_with_a_name_and_one_entry(left_over, desk, clock, capsys):
    settings, old, _ = left_over
    with pytest.raises(SystemExit):
        cli.main(["--apply"], settings=settings, clock=clock)
    assert "--by" in capsys.readouterr().err
    assert cli.main(["--apply", "--by", "quan-tri-d"], settings=settings, clock=clock) == 0
    assert "Đã xóa" in capsys.readouterr().out
    center = desk()
    (entry,) = purges(center)
    assert (entry.actor_kind.value, entry.actor_id, entry.payload["role"]) == (
        "human",
        "quan-tri-d",
        "quan_tri",
    )
    msg = center.store.messages[old]
    assert msg.text == PURGED_TEXT
    with pytest.raises(AudioPurgedError):
        center.audio.get(next(a for a in msg.attachments if a.startswith("pii://audio/")))
    assert center.ledger.verify()


@only_durable
def test_the_command_takes_an_administrator_not_just_any_name(left_over, desk, clock, capsys, tmp_path):
    """Nhật ký không xóa được: không nhận họ tên hay số điện thoại, và ở chế độ đăng nhập chỉ nhận tài khoản quản trị đang
    dùng được, để bản ghi không gán vai quản trị cho người không có vai đó."""
    settings, old, _ = left_over
    login = login_settings(settings, tmp_path)
    admin_account = make_account("quan-tri-d", Role.QUAN_TRI)
    write_accounts(
        login.accounts_file(),
        admin_account,
        make_account("truc-xa-a", Role.TRUC_XA),
        admin_account.model_copy(update={"user_id": "quan-tri-cu", "disabled": True}),
    )
    refused = [
        *((settings, by) for by in ("Nguyễn Văn An", PHONE)),
        *((login, by) for by in ("truc-xa-a", "quan-tri-cu", "khong-co-that")),
    ]
    for s, by in refused:
        assert cli.main(["--apply", "--by", by], settings=s, clock=clock) == 1
        assert "--by" in capsys.readouterr().err
    center = desk()
    assert purges(center) == []
    assert center.store.messages[old].text != PURGED_TEXT
    kill(center)
    assert cli.main(["--apply", "--by", "quan-tri-d"], settings=login, clock=clock) == 0


@only_durable
def test_the_command_refuses_while_the_server_holds_the_store(desk, clock, capsys):
    center = desk()
    for argv in ([], ["--apply", "--by", "quan-tri-d"]):
        assert cli.main(argv, settings=center.settings, clock=clock) == 1
        assert "POST /api/retention/apply" in capsys.readouterr().err
    assert purges(center) == []


def test_the_command_with_no_store_on_disk_deletes_nothing(settings, clock, capsys):
    s = durable(settings)
    s.state_dir.mkdir(parents=True)
    (s.state_dir / "vault.sqlite").write_bytes(b"khong co kho di kem")
    for argv in ([], ["--apply", "--by", "quan-tri-d"]):
        assert cli.main(argv, settings=s, clock=clock) == 0
        assert "không xóa gì" in capsys.readouterr().out
    assert (s.state_dir / "vault.sqlite").read_bytes() == b"khong co kho di kem"


def test_the_command_leaves_a_running_server_with_a_memory_store_alone(settings, clock, capsys, admin):
    """Kho bộ nhớ không khóa tệp nào, mà nhật ký vẫn có thể nằm trên đĩa: bàn trực thứ hai ghi vào đó thì máy chủ đang chạy
    không ghi, không nhận tin được nữa. Lệnh cũng không được báo "đã xóa" khi nó không thấy dữ liệu nào."""
    s = settings.model_copy(update={"persist_ledger": True})
    center = CommandCenter(s, use_configured_client=False, clock=clock)
    close(center, report(center))
    clock.advance(days=30)
    for argv in ([], ["--apply", "--by", "quan-tri-d"]):
        assert cli.main(argv, settings=s, clock=clock) == 1
        said = capsys.readouterr()
        assert "POST /api/retention/apply" in said.err
        assert said.out == ""
    assert center.ledger.verify()
    report(center, MSG_OTHER_P1, OTHER_PHONE)  # máy chủ vẫn nhận tin
    assert center.retention.plan(admin).counts.messages == 1
    center.close()


@only_durable
def test_the_command_reads_the_scenario_clock_of_a_replay(desk, clock):
    """Phiên đang theo giờ kịch bản: hạn tính theo giờ đó, không theo giờ máy, như khi mở lại bàn trực."""
    center = desk()
    close(center, report(center))
    shown = clock()
    center.set_clock(lambda: shown)
    with center.store.lock:
        pass
    settings = center.settings
    kill(center)
    clock.advance(days=90)
    with holdings_on_disk(settings, clock) as held:
        assert held.now == shown
        assert plan_of(held).counts.as_dict() == NONE_DUE


@only_durable
def test_the_command_says_why_when_the_ledger_is_not_of_this_session(left_over, clock, capsys):
    """Tệp nhật ký bị thay hay bị xóa: lệnh nói lý do và không xóa gì, không để người quản trị đọc một vết lỗi thô."""
    settings, _, _ = left_over
    for f in settings.state_dir.glob("ledger.sqlite3*"):
        f.unlink()
    assert cli.main(["--apply", "--by", "quan-tri-d"], settings=settings, clock=clock) == 1
    err = capsys.readouterr().err
    assert "không cùng một phiên" in err
    assert "không xóa gì" in err


@only_durable
def test_the_command_says_when_the_disk_did_not_take_the_purge(left_over, clock, capsys, monkeypatch):
    settings, _, _ = left_over
    monkeypatch.setattr(SqliteStore, "_write", _disk_full)
    assert cli.main(["--apply", "--by", "quan-tri-d"], settings=settings, clock=clock) == 1
    assert "chưa ghi được xuống đĩa" in capsys.readouterr().err


def _disk_full(*_):
    raise sqlite3.OperationalError("database or disk is full")


# ------------------------------------------------------------------ API
def test_the_api_does_not_say_applied_when_the_disk_did_not_take_the_purge(settings, monkeypatch):
    """Xóa trong bộ nhớ mà chưa ghi được: nội dung cũ còn trên đĩa, nên câu trả lời không được là "đã xóa"."""
    monkeypatch.setattr(api, "get_settings", lambda: durable(settings))
    with TestClient(api.app) as client:
        center = client.app.state.center
        old = report(center)
        close(center, old, IncidentState.REJECTED)
        later = center.now().replace(year=center.now().year + 1)
        monkeypatch.setattr(center, "_clock", lambda: later)
        with monkeypatch.context() as m:
            m.setattr(SqliteStore, "_write", _disk_full)
            r = client.post("/api/retention/apply", headers=QUAN_TRI)
            assert center.store.write_ok is False
        assert r.status_code == 503
        assert "chưa ghi được xuống đĩa" in r.json()["detail"]
        assert client.post("/api/retention/apply", headers=QUAN_TRI).status_code == 200  # ổ đĩa ghi lại được


def test_the_api_previews_then_purges_for_the_administrator_only(client, monkeypatch):
    center = client.app.state.center
    old = report(center)
    close(center, old, IncidentState.REJECTED)
    later = center.now().replace(year=center.now().year + 1)
    monkeypatch.setattr(center, "_clock", lambda: later)

    for who in (TRUC, CHI_HUY, DOI):
        assert client.get("/api/retention", headers=who).status_code == 403
        r = client.post("/api/retention/apply", headers=who)
        assert (r.status_code, r.json()["detail"]) == (403, "Cần vai Quản trị để xóa dữ liệu theo hạn lưu")
    assert client.get("/api/retention").status_code == 401
    assert client.post("/api/retention/apply").status_code == 401

    seen = client.get("/api/retention", headers=QUAN_TRI).json()
    assert (seen["applied"], seen["due"]) == (
        False,
        NONE_DUE | {"messages": 1, "incidents": 1, "contacts": 1},
    )
    assert purges(center) == []
    done = client.post("/api/retention/apply", headers=QUAN_TRI).json()
    assert (done["applied"], done["due"], done["files_left"]) == (True, seen["due"], 0)
    assert set(done["notes"]) == {
        "messages_without_incident",
        "live_ledger_entries",
        "unlinked_contacts",
        "unlinked_images",
        "archived_sessions",
        "unreadable_archives",
    }
    assert client.get("/api/retention", headers=QUAN_TRI).json()["due"] == NONE_DUE
    inc = client.get(f"/api/incidents/{center.store.msg_to_incident[old]}", headers=TRUC).json()
    assert inc["requests"][0]["text"] == PURGED_TEXT
    assert [e.action for e in center.ledger].count(ACTION) == 1


def test_neither_the_answer_nor_the_ledger_carries_an_identifier(client, monkeypatch):
    center = client.app.state.center
    msg_id = report(center)
    close(center, msg_id)
    later = center.now().replace(year=center.now().year + 1)
    monkeypatch.setattr(center, "_clock", lambda: later)
    body = client.post("/api/retention/apply", headers=QUAN_TRI).text
    entry = json.dumps(purges(center)[0].payload, ensure_ascii=False)
    for text in (body, entry):
        assert not re.search(r"pii://|msg_|inc_|0900|Xuân", text)
