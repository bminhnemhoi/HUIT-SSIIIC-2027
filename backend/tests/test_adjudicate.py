"""Kiểm thử F09 US8 (T040, AC-F09-22): phân xử cặp vùng biên bằng mô hình ngôn ngữ."""

from __future__ import annotations

import importlib.util
import json
import threading
import time
from pathlib import Path

import pytest
import yaml
from pydantic import SecretStr, ValidationError

from cuunan.config import OperatingMode
from cuunan.domain.enums import ActorKind, Channel, ResultSource
from cuunan.fusion.adjudicate import Adjudication, PairVerdict, SameHousehold, adjudicate_pair, gate_verdict
from cuunan.service import CommandCenter
from tests.test_center_flow import BORDER_FIRST, BORDER_SECOND

ROOT = Path(__file__).resolve().parents[2]
GOOD = {"same_household": "CO", "quotes_a": [], "quotes_b": []}


def _quote(text: str, n: int = 4) -> str:
    return " ".join(text.replace(",", " ").split()[:n])


def _reply(same="CO", a=None, b=None) -> str:
    return json.dumps(
        {
            "same_household": same,
            "quotes_a": [_quote(BORDER_FIRST)] if a is None else a,
            "quotes_b": [_quote(BORDER_SECOND)] if b is None else b,
        },
        ensure_ascii=False,
    )


class _Writer:
    provider = "fake"
    model = "fake-judge-v1"

    def __init__(self, reply="", *, cloud=False, delay_s=0.0, before=None):
        self.reply, self.cloud, self.delay_s, self.before = reply, cloud, delay_s, before
        self.calls: list[str] = []

    def write(self, system: str, user: str) -> str:
        self.calls.append(user)
        if self.before is not None:
            self.before()
        time.sleep(self.delay_s)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def _center(settings, clock, writer, *, mode=OperatingMode.ONLINE, setting="goi_y") -> CommandCenter:
    s = settings.model_copy(
        update={"mode": mode, "dedup_adjudication": setting, "contact_key": SecretStr("kiem-thu-f09")}
    )
    return CommandCenter(s, use_configured_client=False, clock=clock, pair_writer=writer)


def _send_pair(center, clock):
    first = center.ingest(BORDER_FIRST, Channel.ZALO, phone="0900000301")
    clock.advance(minutes=5)
    second = center.ingest(BORDER_SECOND, Channel.ZALO, phone="0900000302")
    return first, second


def _entries(center, action):
    return [e for e in center.ledger if e.action == action]


def _said(center, incident_id):
    """Câu lý do người trực đọc trên cờ của sự vụ. Nhật ký chỉ có loại lý do (F02 T049)."""
    [flag] = center.incident(incident_id).possible_duplicates
    return " | ".join(flag.reasons)


@pytest.mark.parametrize("setting", ["goi_y", "gop"], ids=["goi-y", "gop-cu-ep-vao"])
def test_a_valid_same_household_verdict_only_suggests(settings, clock, setting):
    """F09 Q2, Vai A quyết ngày 23/12/2026: mô hình chỉ gợi ý, không bao giờ gộp. Kết luận "cùng hộ" hợp lệ chỉ ghi ý
    kiến vào lý do cờ để người trực quyết. Ca ``gop`` ép thẳng vào cấu hình (bỏ qua kiểm cấu hình) cũng không gộp."""
    writer = _Writer(_reply())
    center = _center(settings, clock, writer, setting=setting)
    first, second = _send_pair(center, clock)
    assert not second.merged
    assert second.incident_id != first.incident_id
    assert not _entries(center, "MERGE")
    (flag,) = _entries(center, "DEDUP_FLAG")
    assert "mo_hinh_cung_ho" in flag.payload["reasons"]
    assert "mô hình gợi ý cùng hộ" in _said(center, second.incident_id)
    assert len(writer.calls) == 1
    assert not [e for e in center.ledger if e.actor_kind == ActorKind.MODEL and e.actor_id == "hop-nhat"]
    assert center.ledger.check()["valid"]


def test_the_merge_setting_no_longer_exists(settings):
    """Cấu hình còn đặt ``CUUNAN_DEDUP_ADJUDICATION=gop`` thì hệ thống không khởi động, thay vì lặng lẽ cho mô hình gộp."""
    with pytest.raises(ValidationError):
        type(settings)(_env_file=None, dedup_adjudication="gop")


@pytest.mark.parametrize(
    ("reply", "why"),
    [
        ("không phải JSON", "sai cấu trúc"),
        (json.dumps({"same_household": "CO"}), "sai cấu trúc"),
        (json.dumps({**GOOD, "priority": "P3"}), "sai cấu trúc"),
        (_reply(a=["nhà có cây xoài trước cổng"]), "trích dẫn"),
        (_reply(b=["nước"]), "trích dẫn"),
        (_reply("KHONG_CHAC"), "không chắc"),
        (_reply("KHONG"), "không cùng hộ"),
        (RuntimeError("mất kết nối 0900000123"), "mô hình lỗi"),
    ],
    ids=["khong-json", "thieu-trich-dan", "truong-la", "trich-bia", "mot-tu", "khong-chac", "khong", "loi"],
)
def test_invalid_verdict_keeps_flag(settings, clock, reply, why):
    center = _center(settings, clock, _Writer(reply))
    first, second = _send_pair(center, clock)
    assert not second.merged
    assert second.incident_id != first.incident_id
    assert not _entries(center, "MERGE")
    (flag,) = _entries(center, "DEDUP_FLAG")
    assert why in _said(center, second.incident_id)
    assert {"mo_hinh_loi", "mo_hinh_khac_ho", "mo_hinh_khong_chac"} & set(flag.payload["reasons"])
    assert "0900000123" not in json.dumps(flag.payload, ensure_ascii=False)
    assert "cây xoài" not in json.dumps(flag.payload, ensure_ascii=False)


def test_slow_model_times_out_and_keeps_flag(settings, clock, monkeypatch):
    monkeypatch.setattr("cuunan.service.center.ADJUDICATE_TIMEOUT_S", 0.05)
    center = _center(settings, clock, _Writer(_reply(), delay_s=0.4))
    _, second = _send_pair(center, clock)
    assert not second.merged
    (flag,) = _entries(center, "DEDUP_FLAG")
    assert "mo_hinh_loi" in flag.payload["reasons"]
    assert "quá thời hạn" in _said(center, second.incident_id)


def test_offline_never_calls_model(settings, clock):
    writer = _Writer(_reply())
    center = _center(settings, clock, writer, mode=OperatingMode.OFFLINE)
    _, second = _send_pair(center, clock)
    assert writer.calls == []
    assert not second.merged
    assert len(_entries(center, "DEDUP_FLAG")) == 1


def test_degraded_may_call_a_model_on_this_machine(settings, clock):
    writer = _Writer(_reply())
    center = _center(settings, clock, writer, mode=OperatingMode.DEGRADED)
    _, second = _send_pair(center, clock)
    assert len(writer.calls) == 1
    assert not second.merged
    (flag,) = _entries(center, "DEDUP_FLAG")
    assert "mo_hinh_cung_ho" in flag.payload["reasons"]
    assert "mô hình gợi ý cùng hộ" in _said(center, second.incident_id)


def test_hard_veto_never_sent(settings, clock):
    """Khác thôn, khác xã là chặn cứng: cặp không tới mô hình, dù mô hình sẽ nói "cùng hộ"."""
    writer = _Writer(_reply())
    center = _center(settings, clock, writer)
    center.ingest(
        "Nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa nước ngập, cần xuồng", Channel.ZALO, phone="0900000311"
    )
    clock.advance(minutes=5)
    center.ingest(
        "Nhà ở thôn Cảnh Phước xã Hòa Thịnh huyện Tây Hòa nước ngập, cần xuồng",
        Channel.ZALO,
        phone="0900000312",
    )
    clock.advance(minutes=5)
    center.ingest(
        "Nhà ở xã Xuân Phước huyện Đồng Xuân nước ngập, cần xuồng", Channel.ZALO, phone="0900000313"
    )
    assert writer.calls == []
    assert not _entries(center, "MERGE")


def test_named_people_conflict_is_left_to_the_operator(settings, clock):
    """Hai tin nêu hai người khác nhau (cờ KHAC_NGUOI) không gửi mô hình: người trực quyết."""
    writer = _Writer(_reply())
    center = _center(settings, clock, writer)
    place = "thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, gần trường tiểu học, nước ngập tới mái, 3 người"
    center.ingest(f"Cứu ông Tư ở {place}", Channel.ZALO, phone="0900000321")
    clock.advance(minutes=5)
    center.ingest(f"Cứu bà Năm ở {place}", Channel.ZALO, phone="0900000322")
    assert [e.payload["kind"] for e in _entries(center, "DEDUP_FLAG")] == ["KHAC_NGUOI"]
    assert writer.calls == []


def test_off_by_default_and_when_automation_is_stopped(settings, clock, commander):
    assert settings.dedup_adjudication == "tat"
    writer = _Writer(_reply())
    _send_pair(_center(settings, clock, writer, setting="tat"), clock)
    stopped = _center(settings, clock, writer)
    stopped.automation.stop("diễn tập dừng tự động hóa", commander)
    _, second = _send_pair(stopped, clock)
    assert not second.merged
    assert writer.calls == []


def test_store_is_not_locked_while_the_model_thinks(settings, clock):
    """Lời gọi mô hình chạy ngoài khóa kho: trong lúc mô hình nghĩ, luồng khác vẫn lấy được khóa."""
    got: list[bool] = []

    def other_thread_takes_the_lock():
        def grab():
            ok = center.store.lock.acquire(timeout=1)
            got.append(ok)
            if ok:
                center.store.lock.release()

        t = threading.Thread(target=grab)
        t.start()
        t.join()

    writer = _Writer(_reply(), before=other_thread_takes_the_lock)
    center = _center(settings, clock, writer)
    _send_pair(center, clock)
    assert got == [True]


def test_cloud_model_gets_masked_text_and_goes_through_policy(settings, clock, monkeypatch):
    writer = _Writer(_reply(), cloud=True)
    center = _center(settings, clock, writer)
    asked: list[tuple[str, str]] = []
    check = center.policy.check
    monkeypatch.setattr(
        center.policy, "check", lambda act, **kw: asked.append((act.action, act.actor_id)) or check(act, **kw)
    )
    _send_pair(center, clock)
    assert len(writer.calls) == 1
    assert "bà H." not in writer.calls[0]
    assert ("GOI_LLM_DAM_MAY", "hop-nhat") in asked

    seen: list[str] = []
    a, b = "nhà bà Nguyễn Thị Năm ngập tới mái", "bà Nguyễn Thị Năm kẹt trên mái"
    adjudicate_pair(a, b, writer=writer, mode=OperatingMode.ONLINE, cloud_check=lambda t: seen.append(t))
    assert "Nguyễn Thị Năm" not in seen[0]
    assert "Nguyễn Thị Năm" not in writer.calls[-1]
    calls = len(writer.calls)
    blocked = adjudicate_pair(a, b, writer=writer, mode=OperatingMode.ONLINE, cloud_check=lambda _t: "chặn")
    assert blocked.fault == "policy_blocked"
    assert len(writer.calls) == calls


def test_policy_block_keeps_the_flag_and_sends_nothing(settings, clock):
    """Số viết kiểu lạ mà bộ che bỏ sót: POL-003 chặn, không gửi, cờ vẫn còn cho người trực."""
    writer = _Writer(_reply(), cloud=True)
    center = _center(settings, clock, writer)
    center.ingest(f"{BORDER_FIRST}, gọi 0900/000/127", Channel.ZALO, phone="0900000301")
    clock.advance(minutes=5)
    second = center.ingest(BORDER_SECOND, Channel.ZALO, phone="0900000302")
    assert writer.calls == []
    assert not second.merged
    assert any(e.payload["requested"] == "GOI_LLM_DAM_MAY" for e in _entries(center, "POLICY:CHAN"))
    (flag,) = _entries(center, "DEDUP_FLAG")
    assert "mo_hinh_loi" in flag.payload["reasons"]
    assert "chính sách không cho gửi" in _said(center, second.incident_id)


def test_second_question_about_the_same_pair_is_answered_from_cache():
    writer, cache = _Writer(_reply()), {}

    def ask() -> Adjudication:
        return adjudicate_pair(
            BORDER_FIRST, BORDER_SECOND, writer=writer, mode=OperatingMode.ONLINE, cloud_check=lambda _t: None, cache=cache
        )  # fmt: skip

    live, cached = ask().verdict, ask().verdict
    assert live is not None
    assert cached is not None
    assert (live.source, cached.source) == (ResultSource.LIVE, ResultSource.CACHED)
    assert len(writer.calls) == 1


def test_quotes_match_whatever_the_accents():
    raw = {
        "same_household": "CO",
        "quotes_a": ["ngap toi noc"],
        "quotes_b": ["cả nhà leo"],
        "model_version": "m",
        "source": "live",
    }
    assert gate_verdict(raw, "Nước ngập tới nóc rồi", "ngap het mai, ca nha leo len noc").same
    assert gate_verdict(raw, "Nước vào sân", "ngap het mai, ca nha leo len noc").fault == "quote_invalid"


def test_rules_can_never_sign_a_verdict():
    with pytest.raises(ValueError, match="live"):
        PairVerdict(same_household=SameHousehold.KHONG, model_version="m", source=ResultSource.RULES)


# --- T041: bộ ca eval/cases/gop-trung.yaml --------------------------------------------------------------------------


def _eval_module(name: str):
    """Nạp như promptfoo nạp: không đăng ký vào ``sys.modules``."""
    spec = importlib.util.spec_from_file_location(f"eval_{name}", ROOT / "eval" / f"{name}.py")
    assert spec is not None
    assert spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_pair_eval_cases_pass_the_gate_without_a_model():
    cases = yaml.safe_load((ROOT / "eval" / "cases" / "gop-trung.yaml").read_text(encoding="utf-8"))
    assert len(cases) >= 6
    provider, grader = _eval_module("provider_dedup"), _eval_module("grade_dedup")
    outcomes = set()
    for case in cases:
        result = provider.run_pair_case(case["vars"])
        ok, _, reason = grader.grade_pair_result(result, case["vars"])
        assert ok, f"{case['description']}: {reason}"
        outcomes.add(result["outcome"])
    assert outcomes == {"gop", "giu_co"}


def test_pair_grader_fails_only_a_wrong_merge():
    grade = _eval_module("grade_dedup").grade_pair_result
    model = {"simulated": False, "verdict": "CO", "fault": None}
    assert grade({**model, "outcome": "gop"}, {"same_household": "KHONG"})[0] is False
    assert grade({**model, "outcome": "giu_co"}, {"same_household": "KHONG"})[0] is True
    assert grade({**model, "outcome": "giu_co"}, {"same_household": "CO"})[:2] == (True, 0.5)
    assert grade({**model, "outcome": "gop"}, {"same_household": "CO"})[:2] == (True, 1.0)
