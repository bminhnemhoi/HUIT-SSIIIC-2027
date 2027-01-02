"""OFFLINE đầu cuối trên S1: không kết nối ngoài máy, nhãn nguồn trung thực (F19 T001, AC-F19-01, AC-F19-03).

``test_offline_network.py`` đã khóa việc phát lại S1 không mở kết nối. Tệp này thêm hai điều F19 đòi: đếm cả lần thử
kết nối ở mức cổng người dân, và 100% bản ghi ``EXTRACT`` mang nhãn ``source`` thuộc {live, cached, rules}.
"""

from __future__ import annotations

import pytest

from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.service import CommandCenter
from tests.netguard import NetworkGuard

S1 = "S1-dong-dak-lak-2025-11"
HONEST_LABELS = {"live", "cached", "rules"}

pytestmark = pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")


def _offline_center(tmp_path) -> CommandCenter:
    s = get_settings().model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.NONE,
            "persist_ledger": False,
            "llm_cache_path": tmp_path / "llm.json",
        }
    )
    return CommandCenter(s)


def test_s1_offline_no_network(network_guard: NetworkGuard, tmp_path):
    center = _offline_center(tmp_path)
    scenario = load_scenario(center.settings.data_dir, S1)
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    assert status.sent > 0
    assert network_guard.attempts == [], network_guard.attempts  # 0 lần thử kết nối ngoài loopback
    extracts = [e for e in center.ledger if e.action == "EXTRACT"]
    assert len(extracts) == status.sent
    assert {e.payload["source"] for e in extracts} <= HONEST_LABELS
    assert center.ledger.verify()


def test_offline_opens_no_external_connection(network_guard: NetworkGuard, tmp_path):
    """Một tin đi qua đủ bốn bước tiếp nhận ở OFFLINE: không lần thử kết nối nào, nhãn nguồn vẫn có mặt."""
    from cuunan.domain.enums import Channel
    from tests.test_center_flow import MSG_A

    center = _offline_center(tmp_path)
    center.ingest(MSG_A, Channel.ZALO)
    assert network_guard.attempts == []
    [extract] = [e for e in center.ledger if e.action == "EXTRACT"]
    assert extract.payload["source"] in HONEST_LABELS
