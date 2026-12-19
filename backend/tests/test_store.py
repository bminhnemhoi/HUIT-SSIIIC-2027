def test_last_seen_survives_a_restart(tmp_path):
    """F16 T047: "lần cuối thấy" là bảng riêng một dòng mỗi sự vụ, giữ qua lần tắt máy."""
    from datetime import UTC, datetime

    from cuunan.comms.replies import LastSeen
    from cuunan.store.sqlite import SqliteStore

    path = tmp_path / "store.sqlite"
    store = SqliteStore(path)
    at = datetime(2026, 12, 19, 8, 30, tzinfo=UTC)
    with store.lock:
        store.last_seen["inc-1"] = LastSeen("inc-1", at, 15)
    with store.lock:
        store.last_seen["inc-1"] = LastSeen("inc-1", at.replace(minute=40), 12)
    store.close(commit=False)
    again = SqliteStore(path)
    try:
        assert again.last_seen == {"inc-1": LastSeen("inc-1", at.replace(minute=40), 12)}
    finally:
        again.close(commit=False)
