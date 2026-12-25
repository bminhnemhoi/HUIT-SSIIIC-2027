"""Bỏ dấu tiếng Việt cho ``vietnamadminunits`` thay cho gói ``Unidecode`` (GPLv2+, bị cấm theo ADR-0007).

``vietnamadminunits`` 1.0.4 (MIT) chỉ gọi ``unidecode`` ở một chỗ: ``parser.utils.normalize_text`` bỏ dấu trước khi
so khớp tên đơn vị hành chính. ``pyproject.toml`` loại ``unidecode`` khỏi cây phụ thuộc (``tool.uv``
``exclude-dependencies``); ``install()`` đặt một mô-đun ``unidecode`` dựng từ hàm này vào ``sys.modules`` trước khi
thư viện được nạp, và gán đè tên đã nạp nếu thư viện có trước.
"""

from __future__ import annotations

import sys
import types
import unicodedata

# Chữ Latinh có nét riêng (không tách được bằng NFD) hay gặp trong tin tiếng Việt và tên nước ngoài.
_SPECIAL = str.maketrans(
    {"Đ": "D", "đ": "d", "Ð": "D", "ð": "d", "Ø": "O", "ø": "o", "Ł": "L", "ł": "l", "ß": "ss"}
)


def ascii_fold(text: str) -> str:
    """Bỏ dấu, giữ hoa thường; ký tự không quy về ASCII được thì bỏ (như ``unidecode`` với chữ tiếng Việt)."""
    decomposed = unicodedata.normalize("NFKD", text.translate(_SPECIAL))
    return "".join(ch for ch in decomposed if ch.isascii())


def install() -> None:
    """Cho ``vietnamadminunits`` dùng ``ascii_fold`` thay ``unidecode``. Gọi trước khi nhập thư viện; gọi lại vô hại."""
    module = types.ModuleType(
        "unidecode", "Thay thế nội bộ của cuunan cho gói Unidecode (xem cuunan.geo.ascii_fold)."
    )
    module.unidecode = ascii_fold  # type: ignore[attr-defined]
    sys.modules["unidecode"] = module
    utils = sys.modules.get("vietnamadminunits.parser.utils")
    if utils is not None:
        utils.unidecode = ascii_fold  # type: ignore[attr-defined]
