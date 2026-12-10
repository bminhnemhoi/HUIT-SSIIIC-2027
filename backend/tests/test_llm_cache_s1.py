"""F07 T005 (AC-F07-01, AC-F07-05): phát lại 77 tin S1 từ bộ đệm khi mọi kết nối mạng bị chặn.

Hai lớp kiểm:

* Cơ chế (chạy mọi nơi): làm nóng một bộ đệm tạm bằng mô hình giả, rồi phát lại S1 dưới bộ chặn mạng của cả phiên
  kiểm thử (``network_guard``, tests/netguard.py) với mô hình ném lỗi nếu bị gọi. Khóa các điều kiện OFFLINE của
  demo mà không cần Ollama.
* Tệp bộ đệm thật ``data/cache/llm_cache.json`` (F07 T010, Vai E làm nóng trên laptop demo): bỏ qua cho tới khi
  tệp có trong kho; khi có thì phải phục vụ đủ 77/77 tin bằng mô hình ghim trong cấu hình.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from cuunan.config import REPO_ROOT, LlmProvider, OperatingMode, get_settings
from cuunan.extraction import ExtractionService, JsonCache, LlmError, LlmFields
from cuunan.extraction.rules import analyse
from cuunan.replay import ReplayRunner, evaluate, list_scenarios, load_scenario
from cuunan.service import CommandCenter
from tests.netguard import NetworkGuard

S1 = "S1-dong-dak-lak-2025-11"
DEMO_CACHE = REPO_ROOT / "data" / "cache" / "llm_cache.json"
needs_s1 = pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")


class RulesAsModel:
    """Mô hình giả trả đúng kết quả của bộ quy tắc, để số đo P1 so được với lần chỉ dùng quy tắc."""

    provider = "ollama"
    cloud = False  # Ollama trên chính máy này: OFFLINE vẫn được gọi (lần làm nóng)

    def __init__(self, model: str) -> None:
        self.model = model
        self.calls = 0

    def model_for(self, large: bool) -> str:
        return self.model

    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        self.calls += 1
        r = analyse(text)
        return LlmFields(
            reporter_is_victim=r.reporter_is_victim,
            people_count=r.people_count,
            vulnerable=r.vulnerable,
            hazards=r.hazards,
            water_trend=r.water_trend,
            says_already_safe=r.says_already_safe,
            contact_lost=r.contact_lost,
            is_reshare=r.is_reshare,
            address_text=None,
            confidence=0.9,
        )


class MustNotCall(RulesAsModel):
    def extract(self, text: str, *, large: bool = False) -> LlmFields:
        self.calls += 1
        raise LlmError("demo OFFLINE không được gọi mô hình")


def _replay(settings, client):  # type: ignore[no-untyped-def]
    center = CommandCenter(settings, client=client)
    scenario = load_scenario(settings.data_dir, S1)
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors
    return center, evaluate(center, scenario)


def _offline_settings(cache_path: Path, model: str):  # type: ignore[no-untyped-def]
    return get_settings().model_copy(
        update={
            "mode": OperatingMode.OFFLINE,
            "llm_provider": LlmProvider.OLLAMA,
            "ollama_model": model,
            "llm_cache_path": cache_path,
        }
    )


@pytest.fixture(scope="module")
def rules_only_report() -> dict:
    s = get_settings().model_copy(update={"llm_provider": LlmProvider.NONE})
    center = CommandCenter(s, use_configured_client=False)
    scenario = load_scenario(s.data_dir, S1)
    ReplayRunner(center).run_sync(scenario)
    return evaluate(center, scenario)


@needs_s1
def test_s1_replay_from_warmed_cache_offline(tmp_path, network_guard: NetworkGuard, rules_only_report):
    """Cơ chế: bộ đệm làm nóng một lần thì lần phát lại OFFLINE sau trả 77/77 ``cached``, 0 lời gọi mô hình."""
    cache_path = tmp_path / "llm_cache.json"
    s = _offline_settings(cache_path, "mo-hinh-ghim")
    warm = RulesAsModel("mo-hinh-ghim")
    _replay(s, warm)
    assert cache_path.exists()

    client = MustNotCall("mo-hinh-ghim")
    center, report = _replay(s, client)
    assert client.calls == 0
    assert report["messages"] == 77
    assert report["extraction_sources"] == {"cached": 77}
    assert {r.model_version for r in center._requests.values()} == {"mo-hinh-ghim"}
    extract_entries = [e for e in center.ledger if e.action == "EXTRACT"]
    assert len(extract_entries) == 77
    assert all(e.model_version == "mo-hinh-ghim" for e in extract_entries)
    assert report["p1_recall"] >= rules_only_report["p1_recall"]
    assert report["incident_p1_recall"] >= rules_only_report["incident_p1_recall"]
    assert (
        network_guard.attempts == []
    )  # bộ chặn mạng của cả phiên (tests/netguard.py): không kết nối ra ngoài


@needs_s1
def test_cached_extract_under_100ms(tmp_path, network_guard: NetworkGuard):
    """AC-F07-01: trích xuất tin đã có trong bộ đệm ≤ 100 ms ``[Mục tiêu]``, kiểm ở p95 của 77 tin S1.

    Đo ngày 10/12/2026 trên máy dev Windows: trung vị ~17 ms, p95 ~60 ms, tin chậm nhất S1-0008 (459 ký tự)
    ~120 ms; phần chậm là bước giải vị trí ``locate()`` (~115 ms), không phải bộ đệm. Không nới ngưỡng cho tin đó:
    ghi thành việc của F08.

    Một lượt làm nóng, rồi lấy thời gian NHỎ NHẤT của mỗi tin qua ba lượt: máy bận (một tiến trình khác chạy song song)
    từng đẩy p95 của một lượt lên 172 ms dù mã không chậm đi (2/8 lần chạy, 10/12/2026). Ngưỡng 100 ms giữ nguyên.
    """
    cache_path = tmp_path / "llm_cache.json"
    s = _offline_settings(cache_path, "mo-hinh-ghim")
    center, _ = _replay(s, RulesAsModel("mo-hinh-ghim"))
    svc = ExtractionService(s, center.resolver, MustNotCall("mo-hinh-ghim"), JsonCache(cache_path))
    msgs = list(center.store.messages.values())
    for msg in msgs:  # lượt làm nóng
        svc.extract(msg)
    best = [float("inf")] * len(msgs)
    for _ in range(3):
        for i, msg in enumerate(msgs):
            t = time.perf_counter()
            out = svc.extract(msg)
            best[i] = min(best[i], time.perf_counter() - t)
            assert out.request.source.value == "cached"
    times = sorted(best)
    p95 = times[int(len(times) * 0.95)]
    assert p95 <= 0.1, f"p95 {p95 * 1000:.0f} ms, chậm nhất {times[-1] * 1000:.0f} ms"
    assert network_guard.attempts == []


@needs_s1
@pytest.mark.skipif(
    not DEMO_CACHE.exists(), reason="chưa có data/cache/llm_cache.json (F07 T010, Vai E làm nóng)"
)
def test_s1_replay_all_cached_offline(network_guard: NetworkGuard, rules_only_report):
    """Tệp bộ đệm demo: 77/77 ``cached`` bằng đúng mô hình ghim trong cấu hình, không gọi mô hình."""
    pinned = get_settings().ollama_model
    s = _offline_settings(DEMO_CACHE, pinned)
    client = MustNotCall(pinned)
    center, report = _replay(s, client)
    assert client.calls == 0
    assert report["extraction_sources"] == {"cached": 77}, "bộ đệm thiếu tin hoặc làm nóng bằng lời nhắc cũ"
    assert all(r.model_version for r in center._requests.values())
    assert report["p1_recall"] >= rules_only_report["p1_recall"]
    assert network_guard.attempts == []
