"""Bộ đệm kết quả LLM trên đĩa (``JsonCache``) chịu được tệp hỏng, mục sai lược đồ và vùng không ghi được.

F07 AC-F07-07: tệp ghi dở (tắt máy giữa lúc ghi) hoặc mục sai lược đồ được coi là chưa có, máy chủ vẫn khởi động, có
cảnh báo trong nhật ký vận hành, và lần ghi sau không để lại tệp dở.
F27 AC-F27-05: máy chủ trong gói nạp bộ đệm hạt chỉ đọc, ghi kết quả mới vào vùng ghi được; không ghi được thì tin vẫn
được nhận (201), kết quả vẫn dùng được từ bộ nhớ, chỉ sinh một cảnh báo; không bao giờ trả "từ chối quyền".
"""

from __future__ import annotations

import json
import logging
import os
import stat
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from cuunan.api import main as api
from cuunan.domain.enums import ResultSource
from cuunan.extraction import ExtractionService, JsonCache
from cuunan.extraction import llm as llm_mod
from cuunan.service import CommandCenter
from cuunan.service import center as center_mod
from tests.intake_helpers import wait_for_incident
from tests.test_extraction_service import FIELDS, RESOLVER, FakeLlm, _msg

LOGGER = "cuunan.extraction.llm"
MODEL = "fake-small"


def _key(text: str) -> str:
    return JsonCache.key("ollama", MODEL, text)


K1, K2, K3 = _key("tin 1"), _key("tin 2"), _key("tin 3")


def _warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == LOGGER and r.levelno == logging.WARNING]


def _write_cache(path: Path, *keys: str) -> None:
    cache = JsonCache(path)
    for k in keys:
        cache.put(k, FIELDS, MODEL)


# ------------------------------------------------------------------ F07 AC-F07-07: tệp hỏng, mục sai, ghi nguyên tử
def test_truncated_cache_file_starts_empty_with_warning(settings, tmp_path, caplog):
    path = tmp_path / "llm_cache.json"
    msg = _msg()
    _write_cache(path, _key(msg.text))
    whole = path.read_text(encoding="utf-8")
    half = whole[: len(whole) // 2]
    path.write_text(half, encoding="utf-8")  # tắt máy giữa lúc ghi

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(path)
        CommandCenter(  # máy chủ vẫn khởi động trên chính tệp hỏng
            settings.model_copy(update={"llm_cache_path": path}), use_configured_client=False
        )
    assert len(cache) == 0
    warnings = _warnings(caplog)
    assert len(warnings) == 2  # một lần cho mỗi lần nạp, không lặp theo từng mục
    assert all(str(path) in w for w in warnings)
    # cache-format.md "Tệp JSON hỏng": chép sang <tên>.corrupt trước khi bắt đầu rỗng; hai lần nạp cùng tệp hỏng chỉ để
    # lại một bản, và cảnh báo nêu bản đó.
    corrupt = path.with_name("llm_cache.json.corrupt")
    assert corrupt.read_text(encoding="utf-8") == half
    assert sorted(p.name for p in tmp_path.glob("llm_cache.json.corrupt*")) == [corrupt.name]
    assert all(str(corrupt) in w for w in warnings)

    # Mục hỏng là chưa có: tin chạy bằng mô hình với nhãn live, không phải cached.
    llm = FakeLlm(FIELDS)
    out = ExtractionService(settings, RESOLVER, llm, cache).extract(msg).request
    assert (out.source, llm.calls) == (ResultSource.LIVE, 1)
    # Lần ghi sau thay tệp hỏng bằng tệp đọc được; bản hỏng vẫn nguyên ở <tên>.corrupt để kiểm tra.
    assert json.loads(path.read_text(encoding="utf-8")).keys() == {_key(msg.text)}
    assert corrupt.read_text(encoding="utf-8") == half
    assert ExtractionService(settings, RESOLVER, llm, JsonCache(path)).extract(msg).request.source == (
        ResultSource.CACHED
    )


def test_a_second_corrupt_file_never_overwrites_the_first_copy(tmp_path, caplog):
    path = tmp_path / "llm_cache.json"
    path.write_bytes(b'{"a": 1')
    JsonCache(path)
    path.write_bytes(b"[1, 2")
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(path)
    assert (tmp_path / "llm_cache.json.corrupt").read_bytes() == b'{"a": 1'
    assert (tmp_path / "llm_cache.json.corrupt.1").read_bytes() == b"[1, 2"
    assert str(tmp_path / "llm_cache.json.corrupt.1") in _warnings(caplog)[-1]
    cache.put(K1, FIELDS, MODEL)
    assert (tmp_path / "llm_cache.json.corrupt").read_bytes() == b'{"a": 1'


def test_corrupt_seed_is_never_copied(tmp_path, caplog):
    """Hạt chỉ đọc (thư mục của nó thuộc root trong ảnh): không chép, chỉ cảnh báo và bỏ qua."""
    seed = tmp_path / "seed" / "llm_cache.json"
    seed.parent.mkdir()
    seed.write_bytes(b'{"a": 1')
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(tmp_path / "state" / "llm_cache.json", seed=seed)
    assert len(cache) == 0
    assert len(_warnings(caplog)) == 1
    assert sorted(p.name for p in seed.parent.iterdir()) == ["llm_cache.json"]


def test_off_schema_entries_stay_in_the_file(tmp_path, caplog):
    """Mục sai lược đồ là chưa có, nhưng lần ghi sau không xóa nó khỏi tệp (ví dụ mục của nhánh có thêm trường)."""
    path = tmp_path / "llm_cache.json"
    good = {"fields": FIELDS.model_dump(mode="json"), "model": MODEL}
    other = {"fields": {**good["fields"], "truong_moi": 1}, "model": MODEL}
    path.write_text(json.dumps({K1: good, K2: other}, ensure_ascii=False), encoding="utf-8")
    cache = JsonCache(path)
    assert (cache.get(K1), cache.get(K2), len(cache)) == ((FIELDS, MODEL), None, 1)
    cache.put(K3, FIELDS, MODEL)
    on_disk = json.loads(path.read_text(encoding="utf-8"))
    assert on_disk.keys() == {K1, K2, K3}
    assert on_disk[K2] == other
    cache.put(K2, FIELDS, MODEL)  # ghi lại đúng lược đồ thì mục mới thay mục cũ
    assert json.loads(path.read_text(encoding="utf-8"))[K2] == good
    assert JsonCache(path).get(K2) == (FIELDS, MODEL)


@pytest.mark.parametrize(
    "content", [b"", b"[]", '"chuỗi"'.encode(), b'{"a": 1', bytes([0xFF, 0xFE, 0x00, 0x81])], ids=repr
)
def test_cache_file_that_is_not_a_json_object_starts_empty_with_warning(tmp_path, caplog, content):
    path = tmp_path / "llm_cache.json"
    path.write_bytes(content)  # rỗng, không phải đối tượng, ghi dở, byte không phải UTF-8
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(path)
    assert len(cache) == 0
    assert len(_warnings(caplog)) == 1


def test_unreadable_cache_file_starts_empty_with_warning(tmp_path, caplog):
    path = tmp_path / "llm_cache.json"
    path.mkdir()  # đọc một thư mục: OSError (IsADirectoryError, hoặc PermissionError trên Windows)
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(path)
        cache.put(K1, FIELDS, MODEL)  # cũng không ghi được: vẫn không ném lỗi
    assert cache.get(K1) == (FIELDS, MODEL)
    assert len(_warnings(caplog)) == 2  # một khi nạp, một khi ghi


def test_invalid_entry_is_cache_miss(settings, tmp_path, caplog):
    msg = _msg()
    bad = _key(msg.text)
    path = tmp_path / "llm_cache.json"
    good = {"fields": FIELDS.model_dump(mode="json"), "model": MODEL}
    path.write_text(
        json.dumps(
            {
                bad: {"fields": {**good["fields"], "people_count": "nhiều"}, "model": MODEL},
                K1: good,
                K2: {"fields": good["fields"]},  # thiếu mã mô hình
                K3: "rác",
                _key("trường lạ"): {"fields": {**good["fields"], "priority": "P4"}, "model": MODEL},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(path)
    assert cache.get(K1) == (FIELDS, MODEL)
    assert [cache.get(k) for k in (bad, K2, K3, _key("trường lạ"))] == [None] * 4
    assert len(cache) == 1
    warnings = _warnings(caplog)
    assert len(warnings) == 1
    assert "4 mục" in warnings[0]

    llm = FakeLlm(FIELDS)
    out = ExtractionService(settings, RESOLVER, llm, cache).extract(msg).request
    assert (out.source, llm.calls) == (ResultSource.LIVE, 1)


def test_entry_corrupted_in_memory_is_still_a_miss(tmp_path, caplog):
    """Phòng thủ thêm: mục sai lược đồ lọt vào bộ nhớ (sửa tay, phiên bản cũ) vẫn là chưa có, không ném lỗi."""
    cache = JsonCache(None)
    cache._data[K1] = {"fields": {"people_count": -3}, "model": MODEL}
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        assert cache.get(K1) is None
    assert len(_warnings(caplog)) == 1


def test_put_leaves_no_partial_file(tmp_path, monkeypatch, caplog):
    path = tmp_path / "llm_cache.json"
    cache = JsonCache(path)
    cache.put(K1, FIELDS, MODEL)
    before = path.read_bytes()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["llm_cache.json"]  # ghi xong không còn tệp tạm

    def crash(*_a: object, **_k: object) -> None:
        raise OSError("đĩa đầy giữa lúc đổi tên")

    monkeypatch.setattr(llm_mod.os, "replace", crash)
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache.put(K2, FIELDS, MODEL)  # không ném lỗi ra luồng tiếp nhận
    assert path.read_bytes() == before  # tệp cũ nguyên vẹn, không bị ghi dở
    assert sorted(p.name for p in tmp_path.iterdir()) == ["llm_cache.json"]  # tệp tạm đã dọn
    assert cache.get(K2) == (FIELDS, MODEL)  # kết quả vẫn dùng được từ bộ nhớ
    assert len(_warnings(caplog)) == 1

    monkeypatch.undo()
    cache.put(K3, FIELDS, MODEL)
    assert json.loads(path.read_text(encoding="utf-8")).keys() == {K1, K2, K3}
    assert sorted(p.name for p in tmp_path.iterdir()) == ["llm_cache.json"]


# ------------------------------------------------------------------ F27 AC-F27-05: hạt chỉ đọc, vùng không ghi được
def test_cache_seeds_from_readonly_copy(settings, tmp_path):
    seed = tmp_path / "data" / "cache" / "llm_cache.json"
    _write_cache(seed, K1)
    seed_bytes = seed.read_bytes()
    seed.chmod(stat.S_IREAD)  # hạt trong ảnh thuộc root, người dùng app chỉ đọc
    writable = tmp_path / "state" / "cache" / "llm_cache.json"
    try:
        cache = JsonCache(writable, seed=seed)
        assert cache.get(K1) == (FIELDS, MODEL)
        cache.put(K2, FIELDS, MODEL)
        assert seed.read_bytes() == seed_bytes  # hạt không bao giờ bị ghi
        assert json.loads(writable.read_text(encoding="utf-8")).keys() == {K1, K2}

        # Qua cấu hình: Settings.llm_cache_seed_path tới tận CommandCenter.
        s = settings.model_copy(
            update={"llm_cache_path": tmp_path / "state2" / "llm_cache.json", "llm_cache_seed_path": seed}
        )
        assert CommandCenter(s, use_configured_client=False).cache.get(K1) == (FIELDS, MODEL)
    finally:
        seed.chmod(stat.S_IREAD | stat.S_IWRITE)


def test_writable_cache_keeps_its_entries_over_the_seed(tmp_path):
    """Đã có tệp ghi được (lần chạy trước): mục của nó được giữ, hạt chỉ bù các khóa còn thiếu."""
    seed = tmp_path / "seed.json"
    writable = tmp_path / "state" / "llm_cache.json"
    _write_cache(seed, K1, K2)
    _write_cache(writable, K2, K3)
    newer = FIELDS.model_copy(update={"people_count": 7})
    data = json.loads(writable.read_text(encoding="utf-8"))
    data[K2]["fields"] = newer.model_dump(mode="json")
    writable.write_text(json.dumps(data), encoding="utf-8")
    cache = JsonCache(writable, seed=seed)
    assert {k: cache.get(k) for k in (K1, K2, K3)} == {
        K1: (FIELDS, MODEL),
        K2: (newer, MODEL),
        K3: (FIELDS, MODEL),
    }


def test_missing_seed_is_not_an_error(tmp_path, caplog):
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache = JsonCache(tmp_path / "state" / "llm.json", seed=tmp_path / "khong-co.json")
    assert len(cache) == 0
    assert _warnings(caplog) == []  # gói --rules-only không có hạt: không phải lỗi vận hành


def test_put_on_unwritable_path_keeps_result(tmp_path, caplog):
    blocker = tmp_path / "blocker"
    blocker.write_text("", encoding="utf-8")  # thư mục bộ đệm nằm dưới một tệp: mkdir ném OSError
    cache = JsonCache(blocker / "cache" / "llm_cache.json")
    with caplog.at_level(logging.WARNING, logger=LOGGER):
        cache.put(K1, FIELDS, MODEL)
        cache.put(K2, FIELDS, MODEL)
    assert (cache.get(K1), cache.get(K2)) == ((FIELDS, MODEL), (FIELDS, MODEL))
    warnings = _warnings(caplog)
    assert len(warnings) == 1, warnings  # một cảnh báo, không lặp theo từng tin
    assert "blocker" in warnings[0]


def test_put_warns_again_after_the_disk_recovers_and_fails_again(tmp_path, monkeypatch, caplog):
    path = tmp_path / "llm_cache.json"
    cache = JsonCache(path)

    def crash(*_a: object, **_k: object) -> None:
        raise PermissionError("bị khóa")

    with caplog.at_level(logging.WARNING, logger=LOGGER):
        monkeypatch.setattr(llm_mod.os, "replace", crash)
        cache.put(K1, FIELDS, MODEL)
        cache.put(K2, FIELDS, MODEL)
        monkeypatch.undo()
        cache.put(K3, FIELDS, MODEL)  # ghi lại được: lần hỏng sau là sự cố mới, báo lại
        monkeypatch.setattr(llm_mod.os, "replace", crash)
        cache.put(_key("tin 4"), FIELDS, MODEL)
    assert len(_warnings(caplog)) == 2
    assert os.path.exists(path)


def test_post_message_survives_unwritable_cache(settings, tmp_path, monkeypatch, caplog):
    blocker = tmp_path / "blocker"
    blocker.write_text("", encoding="utf-8")
    s = settings.model_copy(update={"llm_cache_path": blocker / "cache" / "llm_cache.json"})
    fake = FakeLlm(FIELDS)
    monkeypatch.setattr(center_mod, "make_llm_client", lambda _s: fake)
    monkeypatch.setattr(api, "get_settings", lambda: s)
    text = _msg().text
    with caplog.at_level(logging.WARNING, logger=LOGGER), TestClient(api.app) as client:
        first = client.post("/api/messages", json={"text": text, "channel": "web"})
        second = client.post("/api/messages", json={"text": text, "channel": "web"})
        assert (first.status_code, second.status_code) == (201, 201), (first.text, second.text)
        ids = [wait_for_incident(client, response.json()["ticket_code"]) for response in (first, second)]
        sources = [r["source"] for iid in ids for r in client.get(f"/api/incidents/{iid}").json()["requests"]]
    assert ResultSource.LIVE.value in sources
    assert sources[-1] == ResultSource.CACHED.value  # lần sau lấy từ bộ nhớ
    assert fake.calls == 1
    assert len(_warnings(caplog)) == 1
