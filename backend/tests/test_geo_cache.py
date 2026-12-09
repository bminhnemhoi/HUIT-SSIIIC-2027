"""Bộ đệm địa danh: hạn dùng, nhãn cached, ghi nguyên tử, an toàn luồng, khóa không lộ truy vấn."""

import json
import threading
from datetime import UTC, datetime, timedelta

from cuunan.geo.cache import GeoCache

T0 = datetime(2026, 12, 10, 8, 0, tzinfo=UTC)


class _Clock:
    def __init__(self) -> None:
        self.t = T0

    def __call__(self) -> datetime:
        return self.t


def test_get_marks_cached_and_expires_after_ttl(tmp_path):
    clock = _Clock()
    cache = GeoCache(tmp_path / "geo.json", ttl_h=24, clock=clock)
    key = GeoCache.key("autocomplete", "goong", "Mỹ Xuân, Hòa Thịnh")
    cache.put(key, [{"label": "Mỹ Xuân", "source": "live"}])
    assert cache.get(key) == [{"label": "Mỹ Xuân", "source": "cached"}]
    assert len(cache) == 1
    clock.t += timedelta(hours=23, minutes=59)
    assert cache.get(key) is not None
    clock.t += timedelta(minutes=2)
    assert cache.get(key) is None
    assert len(cache) == 0


def test_survives_restart_and_writes_atomically(tmp_path):
    path = tmp_path / "state" / "geo.json"
    clock = _Clock()
    cache = GeoCache(path, ttl_h=24, clock=clock)
    key = GeoCache.key("detail", "goong", "pid-1")
    cache.put(key, {"lat": 12.9, "source": "live"})
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert raw["version"] == 1
    assert raw["entries"][key]["fetched_at"] == T0.isoformat()
    assert [p.name for p in path.parent.iterdir()] == ["geo.json"]  # không sót file tạm
    again = GeoCache(path, ttl_h=24, clock=clock)
    assert again.get(key) == {"lat": 12.9, "source": "cached"}


def test_key_is_a_hash_and_keeps_diacritics():
    k = GeoCache.key("autocomplete", "goong", "  Mỹ   Hòa ")
    assert len(k) == 64
    assert "hoa" not in k
    assert k == GeoCache.key("autocomplete", "goong", "mỹ hòa")
    assert k != GeoCache.key("autocomplete", "goong", "mỹ hóa")  # khác địa danh
    assert k != GeoCache.key("geocode", "goong", "mỹ hòa")


def test_corrupt_file_is_ignored(tmp_path):
    path = tmp_path / "geo.json"
    path.write_text("{không phải json", encoding="utf-8")
    cache = GeoCache(path, ttl_h=24)
    assert len(cache) == 0
    cache.put("k", [1])
    assert json.loads(path.read_text(encoding="utf-8"))["entries"]["k"]["payload"] == [1]


def test_zero_ttl_disables_cache(tmp_path):
    cache = GeoCache(tmp_path / "geo.json", ttl_h=0)
    cache.put("k", {"source": "live"})
    assert cache.get("k") is None
    assert not (tmp_path / "geo.json").exists()


def test_expired_entries_are_purged_on_write(tmp_path):
    clock = _Clock()
    cache = GeoCache(tmp_path / "geo.json", ttl_h=1, clock=clock)
    cache.put("old", 1)
    clock.t += timedelta(hours=2)
    cache.put("new", 2)
    entries = json.loads((tmp_path / "geo.json").read_text(encoding="utf-8"))["entries"]
    assert set(entries) == {"new"}


def test_concurrent_puts_keep_file_valid(tmp_path):
    path = tmp_path / "geo.json"
    cache = GeoCache(path, ttl_h=24)

    def worker(i: int) -> None:
        for j in range(10):
            cache.put(f"k-{i}-{j}", {"i": i, "j": j, "source": "live"})

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(cache) == 60
    assert len(json.loads(path.read_text(encoding="utf-8"))["entries"]) == 60


def test_put_many_writes_the_file_once(tmp_path, monkeypatch):
    import cuunan.geo.cache as cache_mod

    calls: list[str] = []
    real_replace = cache_mod.os.replace

    def counting_replace(src, dst):
        calls.append(str(dst))
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", counting_replace)
    cache = GeoCache(tmp_path / "geo.json", ttl_h=24, clock=_Clock())
    items = {GeoCache.key("matrix", "goong", f"car|{i}"): {"s": i * 60} for i in range(50)}
    cache.put_many(items)
    assert len(calls) == 1
    assert len(cache) == 50
    assert cache.get(next(iter(items))) == {"s": 0}
    cache.put_many({})
    assert len(calls) == 1  # không có gì thì không ghi


def test_replace_is_retried_when_windows_holds_the_file(tmp_path, monkeypatch):
    """Hồi quy: trình quét virus/chỉ mục mở file đích làm os.replace báo PermissionError."""
    import cuunan.geo.cache as cache_mod

    real_replace = cache_mod.os.replace
    failures = {"left": 2}

    def flaky_replace(src, dst):
        if failures["left"] > 0:
            failures["left"] -= 1
            raise PermissionError(13, "file đang được mở")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", flaky_replace)
    monkeypatch.setattr(cache_mod, "REPLACE_RETRY_DELAYS_S", (0.0, 0.0, 0.0))
    path = tmp_path / "geo.json"
    GeoCache(path, ttl_h=24).put("k", {"v": 1})
    assert json.loads(path.read_text(encoding="utf-8"))["entries"]["k"]["payload"] == {"v": 1}
    assert list(tmp_path.glob("*.tmp")) == []


def test_failed_write_is_retried_by_the_next_put(tmp_path, monkeypatch):
    import cuunan.geo.cache as cache_mod

    real_replace = cache_mod.os.replace
    state = {"locked": True}

    def replace(src, dst):
        if state["locked"]:
            raise PermissionError(13, "file đang được mở")
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", replace)
    monkeypatch.setattr(cache_mod, "REPLACE_RETRY_DELAYS_S", (0.0,))
    path = tmp_path / "geo.json"
    cache = GeoCache(path, ttl_h=24)
    cache.put("a", {"v": 1})  # không ghi được: vẫn còn trong bộ nhớ
    assert cache.get("a") == {"v": 1}
    assert not path.exists()
    state["locked"] = False
    cache.put("b", {"v": 2})
    assert set(json.loads(path.read_text(encoding="utf-8"))["entries"]) == {"a", "b"}


def test_reads_are_not_blocked_by_a_slow_write(tmp_path, monkeypatch):
    """Ghi file (có thể hàng chục ms với nghìn mục) diễn ra ngoài khóa dữ liệu."""
    import time

    import cuunan.geo.cache as cache_mod

    started = threading.Event()
    real_dump = cache_mod.json.dump

    def slow_dump(*args, **kwargs):
        started.set()
        time.sleep(0.5)
        real_dump(*args, **kwargs)

    cache = GeoCache(tmp_path / "geo.json", ttl_h=24)
    cache.put("old", {"v": 0})
    monkeypatch.setattr(cache_mod.json, "dump", slow_dump)
    writer = threading.Thread(target=cache.put, args=("new", {"v": 1}))
    writer.start()
    assert started.wait(2)
    t0 = time.perf_counter()
    assert cache.get("old") == {"v": 0}
    assert cache.get("new") == {"v": 1}  # đã vào bộ nhớ trước khi ghi file
    assert time.perf_counter() - t0 < 0.2
    writer.join()


def test_burst_of_puts_coalesces_file_writes(tmp_path, monkeypatch):
    import cuunan.geo.cache as cache_mod

    writes: list[int] = []
    real_replace = cache_mod.os.replace

    def counting_replace(src, dst):
        writes.append(1)
        real_replace(src, dst)

    monkeypatch.setattr(cache_mod.os, "replace", counting_replace)
    path = tmp_path / "geo.json"
    cache = GeoCache(path, ttl_h=24)
    barrier = threading.Barrier(16)

    def worker(i: int) -> None:
        barrier.wait()
        for j in range(5):
            cache.put(f"k-{i}-{j}", {"i": i})

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(writes) <= 80
    assert len(json.loads(path.read_text(encoding="utf-8"))["entries"]) == 80
    assert len(GeoCache(path, ttl_h=24)) == 80
