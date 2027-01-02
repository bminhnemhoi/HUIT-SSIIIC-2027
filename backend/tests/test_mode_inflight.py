"""AC-F19-08, FR-009: đổi chế độ khi còn tin đang chờ mô hình đám mây (F19 T009).

Tin đã bắt đầu trích xuất thì chạy nốt theo chế độ đã đọc lúc bắt đầu và bản ghi EXTRACT ghi đúng chế độ đó; tin đến
sau lệnh đổi đi đường của chế độ mới. Không tin nào mất, không tin nào bị xử lý hai lần.
"""

from __future__ import annotations

import threading

import pytest

from cuunan.config import OperatingMode as M
from cuunan.domain.enums import ActorKind, Channel, Role
from cuunan.domain.state_machine import Actor
from cuunan.extraction.llm import LlmError, LlmFields
from cuunan.modes import ModeChangeRequest
from cuunan.service.center import CommandCenter
from tests.test_extraction_service import FIELDS

CHI_HUY = Actor(ActorKind.HUMAN, "cb-chihuy-01", Role.CHI_HUY)
A = "Nha ba em o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len, co em be 2 thang"
B = "Nha ong Sau o xa Hoa Thinh huyen Tay Hoa Phu Yen nuoc len cao, co cu gia 80 tuoi"


class SlowCloud:
    """Máy khách đám mây giả: dừng ở lần gọi đầu cho tới khi kiểm thử cho đi tiếp."""

    provider = "anthropic"
    cloud = True

    def __init__(self) -> None:
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return "fake-cloud"

    def extract(self, text: str, *, large: bool = False):
        self.calls += 1
        self.started.set()
        assert self.release.wait(10), "kiểm thử không thả tin đang chờ"
        return FIELDS


def test_switch_to_offline_keeps_pending(settings, tmp_path):
    cloud = SlowCloud()
    s = settings.model_copy(
        update={"mode": M.ONLINE, "llm_cache_path": tmp_path / "cache.json", "llm_cache_seed_path": None}
    )
    center = CommandCenter(s, client=cloud)
    first = threading.Thread(target=center.ingest, args=(A, Channel.WEB))
    first.start()
    assert cloud.started.wait(10)  # tin A đang chờ mô hình đám mây, chế độ lúc bắt đầu là ONLINE

    center.modes.change(ModeChangeRequest(from_mode=M.ONLINE, to_mode=M.OFFLINE, reason="Mất mạng"), CHI_HUY)
    second = center.ingest(B, Channel.WEB)  # đến sau lệnh đổi: đường OFFLINE, không gọi đám mây
    assert second is not None
    assert cloud.calls == 1

    cloud.release.set()
    first.join(10)
    assert not first.is_alive()

    extracts = {e.payload["msg_id"]: e.payload for e in center.ledger if e.action == "EXTRACT"}
    assert len(extracts) == 2  # không tin nào mất, không tin nào ghi hai lần
    modes = sorted(p["mode"] for p in extracts.values())
    assert modes == ["OFFLINE", "ONLINE"]
    offline = next(p for p in extracts.values() if p["mode"] == "OFFLINE")
    assert offline["source"] == "rules"
    assert "offline" in offline["llm_error"]
    assert cloud.calls == 1  # tin đã xong không bị xử lý lại, tin OFFLINE không chạm đám mây
    assert len(center.store.incidents) >= 1
    assert center.ledger.verify()


class SwitchesOff:
    """Đám mây giả: chế độ bị hạ xuống OFFLINE đúng lúc lời gọi đầu đang chạy, và lời gọi đó hỏng hoặc thiếu chắc chắn."""

    provider = "anthropic"
    cloud = True

    def __init__(self, answer: LlmFields | None) -> None:
        self.answer = answer
        self.calls: list[str] = []
        self.center: CommandCenter | None = None

    def model_for(self, large: bool) -> str:
        return "lon" if large else "nho"

    def extract(self, text: str, *, large: bool = False, attempt: int = 0) -> LlmFields:
        self.calls.append("lon" if large else "nho")
        assert self.center is not None
        if self.center.mode != M.OFFLINE:
            switch = ModeChangeRequest(from_mode=M.ONLINE, to_mode=M.OFFLINE, reason="Mất mạng")
            self.center.modes.change(switch, CHI_HUY)
        if self.answer is None:
            raise LlmError("JSON cụt", fault="sai_cau_truc")
        return self.answer


@pytest.mark.parametrize(
    "answer", [None, FIELDS.model_copy(update={"confidence": 0.1})], ids=["thu-lai", "len-mo-hinh-lon"]
)
def test_no_new_cloud_call_leaves_after_the_switch(settings, tmp_path, answer):
    """OFFLINE nghĩa là văn bản thôi rời máy kể từ lúc đổi: không thử lại, không chuyển lên mô hình lớn."""
    cloud = SwitchesOff(answer)
    s = settings.model_copy(
        update={"mode": M.ONLINE, "llm_cache_path": tmp_path / "cache.json", "llm_cache_seed_path": None}
    )
    center = cloud.center = CommandCenter(s, client=cloud)
    result = center.ingest(A, Channel.WEB)
    assert cloud.calls == ["nho"]
    assert result.incident_id in center.store.incidents
    (extract,) = [e.payload for e in center.ledger if e.action == "EXTRACT"]
    assert extract["mode"] == "ONLINE"


def test_reports_follow_the_running_mode(settings):
    """Hạ xuống OFFLINE lúc chạy thì báo cáo nhanh cũng thôi gọi mô hình, và ghi đúng chế độ đang có hiệu lực."""
    asked: list[str] = []

    class Writer:
        provider, cloud, model = "ollama", False, "gia-lap"

        def write(self, system: str, user: str) -> str:
            asked.append(user)
            return "x"

    s = settings.model_copy(update={"mode": M.DEGRADED, "sitrep_rewrite_enabled": True})
    center = CommandCenter(s, use_configured_client=False, text_writer=Writer())
    assert center.create_report(CHI_HUY).mode == "DEGRADED"
    assert len(asked) == 1  # đối chứng: trước khi hạ, bộ viết được gọi
    center.modes.change(
        ModeChangeRequest(from_mode=M.DEGRADED, to_mode=M.OFFLINE, reason="Mất mạng"), CHI_HUY
    )
    report = center.create_report(CHI_HUY)
    assert report.mode == "OFFLINE"
    assert len(asked) == 1
