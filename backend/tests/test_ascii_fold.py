"""ADR-0007: ``vietnamadminunits`` chạy không có Unidecode (GPLv2+); bỏ dấu bằng ``cuunan.geo.ascii_fold``."""

import importlib.util
import sys

import pytest

from cuunan.geo.ascii_fold import ascii_fold, install


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Xã Hòa Thịnh, huyện Tây Hòa, Phú Yên", "Xa Hoa Thinh, huyen Tay Hoa, Phu Yen"),
        ("ĐẮK LẮK đường Đông", "DAK LAK duong Dong"),
        ("Thừa Thiên Huế, Quảng Ngãi, Bà Rịa", "Thua Thien Hue, Quang Ngai, Ba Ria"),
        ("Mẹ tôi 90 tuổi 🙏", "Me toi 90 tuoi "),
    ],
)
def test_ascii_fold_strips_vietnamese_marks(text, expected):
    assert ascii_fold(text) == expected


def test_unidecode_is_not_installed():
    """Gói GPL không có trong môi trường (pyproject ``exclude-dependencies``); chỉ có mô-đun thay thế nội bộ."""
    install()
    assert sys.modules["unidecode"].unidecode is ascii_fold
    sys.modules.pop("unidecode")
    try:
        assert importlib.util.find_spec("unidecode") is None
    finally:
        install()


def test_admin_parser_uses_ascii_fold():
    install()  # như cuunan.geo.admin làm trước khi nạp thư viện
    from vietnamadminunits.parser import utils

    assert utils.unidecode is ascii_fold
    assert utils.key_normalize("Hòa Thịnh") == "hoathinh"
