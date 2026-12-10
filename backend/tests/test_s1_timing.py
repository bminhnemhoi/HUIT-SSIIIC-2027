"""Thời gian xử lý trọn S1 qua ``ingest`` với bộ đệm đã làm nóng (F03 T024, AC-F03-04).

Chỉ chạy khi đặt ``CUUNAN_S1_TIMING=1`` (laptop demo, sau khi F07-T010 làm nóng bộ đệm); ở CI báo "bỏ qua". In số giây
và thất bại khi quá 60 giây. Chạy tay trong buổi diễn tập rút mạng:

    CUUNAN_S1_TIMING=1 uv run pytest -q -s tests/test_s1_timing.py
"""

from __future__ import annotations

import os
import shutil
import time

import pytest

from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.replay import ReplayRunner, load_scenario
from cuunan.service import CommandCenter

S1 = "S1-dong-dak-lak-2025-11"
LIMIT_S = 60.0


@pytest.mark.skipif(
    os.environ.get("CUUNAN_S1_TIMING") != "1", reason="đặt CUUNAN_S1_TIMING=1 để đo (laptop demo)"
)
def test_s1_cached_timing(tmp_path, capsys):
    base = get_settings()
    if not base.llm_cache_path.exists():
        pytest.fail(f"chưa có bộ đệm làm nóng ở {base.llm_cache_path}: chạy F07-T010 trước")
    cache = tmp_path / "llm_cache.json"
    shutil.copy(base.llm_cache_path, cache)  # đo trên bản sao: lần đo không làm đổi bộ đệm thật
    s = base.model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.OLLAMA,
            "persist_ledger": False,
            "llm_cache_path": cache,
        }
    )
    center = CommandCenter(s)
    scenario = load_scenario(s.data_dir, S1)
    started = time.perf_counter()
    status = ReplayRunner(center).run_sync(scenario)
    seconds = time.perf_counter() - started
    sources = [e.payload["source"] for e in center.ledger if e.action == "EXTRACT"]
    with capsys.disabled():
        print(
            f"\n[F03-T024] S1: {status.sent} tin trong {seconds:.1f} giây "
            f"(live={sources.count('live')}, cached={sources.count('cached')}, rules={sources.count('rules')})"
        )
    assert not status.errors
    assert seconds <= LIMIT_S, f"S1 mất {seconds:.1f} giây, quá {LIMIT_S:.0f} giây"
