"""OFFLINE với mô hình cục bộ thật, tin chưa có trong bộ đệm (F19 T004, AC-F19-02).

Kiểm thử này CHỈ chạy được khi máy có Ollama đang chạy và đã kéo mô hình cấu hình (laptop demo). Ở CI nó tự bỏ qua,
không đỏ. Chạy tay trước giờ demo:

    uv run pytest -q -s tests/test_mode_local_model.py

Nó in số giây trích xuất một tin chưa có trong bộ đệm, để ghi vào bước diễn tập (F19 T005).
"""

from __future__ import annotations

import time

import httpx
import pytest

from cuunan.config import LlmProvider, OperatingMode, get_settings
from cuunan.domain.enums import Channel
from cuunan.service import CommandCenter

UNCACHED = (
    "Nhà tôi ở thôn Phú Hội xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước vào nhà rồi, có hai cháu nhỏ, mất điện"
)


def _local_model_ready() -> bool:
    s = get_settings()
    try:
        tags = httpx.get(f"{s.ollama_url.rstrip('/')}/api/tags", timeout=1.0).json()
    except (httpx.HTTPError, ValueError):
        return False
    return any(m.get("name", "").startswith(s.ollama_model.split(":")[0]) for m in tags.get("models", []))


@pytest.mark.skipif(not _local_model_ready(), reason="không có Ollama cục bộ với mô hình đã cấu hình")
def test_uncached_offline_uses_local_model(tmp_path, capsys):
    s = get_settings().model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.OLLAMA,
            "persist_ledger": False,
            "llm_cache_path": tmp_path / "empty-cache.json",
            "llm_cache_seed_path": None,
        }
    )
    center = CommandCenter(s)
    started = time.perf_counter()
    center.ingest(UNCACHED, Channel.ZALO)
    seconds = time.perf_counter() - started
    [extract] = [e for e in center.ledger if e.action == "EXTRACT"]
    with capsys.disabled():
        print(
            f"\n[F19-T004] trích xuất tin chưa đệm bằng {s.ollama_model}: {seconds:.1f} giây, nguồn={extract.payload['source']}"
        )
    assert extract.payload["source"] == "live"
    assert extract.payload["llm_error"] is None
