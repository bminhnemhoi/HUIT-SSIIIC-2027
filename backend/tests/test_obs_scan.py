"""F25 T004: hàm quét dữ liệu cá nhân tự kiểm, và đồ gá span_sink dùng được."""

import pytest

from cuunan.domain.enums import Channel
from tests.obs_scan import find_private, scan_spans


@pytest.mark.parametrize(
    ("dirty", "pattern"),
    [
        ("gọi lại số 0900 000 123 nhé", "di_dong"),
        ("liên hệ nguoibao@example.com", "email"),
        ("khóa pii://contact/ab12cd34", "khoa_lien_he"),
    ],
)
def test_scan_finds_dirty_strings(dirty, pattern):
    assert pattern in find_private(dirty)


def test_scan_passes_clean_string():
    assert (
        find_private(
            "Thôn 2 xã Hòa Thịnh, 3 người, msg-a123456789, inc-0123456789, plan-1234567890, 18,33 ms"
        )
        == []
    )


def test_scan_catches_plus84_and_landline():
    assert "di_dong" in find_private("+84 900 000 125")
    assert "may_ban" in find_private("02573 123 456")


def test_span_sink_collects_closed_spans_without_private_values(span_sink):
    center = span_sink.center()
    center.ingest(
        "nha e o thon 3 xa hoa thinh, nuoc ngap toi mai, 3 nguoi ko ra dc, sdt 0900000123", Channel.REPLAY
    )
    spans = span_sink.spans()
    assert any(s.name == "Tiếp nhận tin" for s in spans)
    assert scan_spans(spans) == []
