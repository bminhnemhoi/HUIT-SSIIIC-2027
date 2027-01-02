"""Hợp đồng dữ liệu cho bản chuẩn hóa có cấu trúc (F06 GĐ1, T031, AC-F06-17).

Đối tượng tạo bằng ``normalise(raw)``, không lưu vào kho (tính lại được, tất định). Văn bản gốc sau NFC luôn được
giữ nguyên bên cạnh các cụm từ khóa đã khôi phục dấu và đoạn địa chỉ tách được.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from pydantic import Field, model_validator

from cuunan.domain.enums import ResultSource
from cuunan.domain.models import RawMessage, Strict
from cuunan.nlp.normalize import (
    NORMALISER_VERSION,
    fold,
    has_diacritics,
    normalize_for_match,
    to_nfc_clean,
)
from cuunan.nlp.normalize import fingerprint as compute_fingerprint

KeyPhraseGroup = Literal["nguy_hiem", "nhom_de_ton_thuong", "so_luong", "xu_huong_nuoc", "dia_chi"]
ALLOWED_ADDRESS_LEVELS = frozenset({"so_nha", "thon", "xa", "huyen", "tinh"})
_HEX16 = re.compile(r"^[0-9a-f]{16}$")


class KeyPhrase(Strict):
    """Một cụm từ khóa đã khôi phục dấu từ từ điển đóng, trỏ về đúng đoạn trong văn bản gốc."""

    start: int = Field(ge=0)
    end: int = Field(gt=0)
    surface: str = Field(min_length=1)
    restored: str = Field(min_length=1)
    group: KeyPhraseGroup

    @model_validator(mode="after")
    def _validate_phrase(self) -> KeyPhrase:
        if self.end <= self.start:
            raise ValueError("end phải lớn hơn start")
        if normalize_for_match(self.restored) != normalize_for_match(self.surface):
            raise ValueError("fold của cụm khôi phục không khớp dạng so khớp của đoạn gốc")
        return self


class AddressSegment(Strict):
    """Đoạn địa chỉ tách được trong văn bản gốc; giữ nguyên tên hành chính cũ để F08 xử lý."""

    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1)
    levels: dict[str, str] = Field(default_factory=dict)
    has_old_admin_word: bool = False

    @model_validator(mode="after")
    def _validate_segment(self) -> AddressSegment:
        if self.end <= self.start:
            raise ValueError("end phải lớn hơn start")
        invalid = set(self.levels) - ALLOWED_ADDRESS_LEVELS
        if invalid:
            raise ValueError(f"cấp địa chỉ không hợp lệ: {sorted(invalid)}")
        return self


class NormalizedText(Strict):
    """Bản chuẩn hóa có cấu trúc đặt cạnh văn bản gốc (AC-F06-17)."""

    original: str = Field(min_length=1, max_length=4000)
    match_form: str
    key_phrases: list[KeyPhrase] = Field(default_factory=list)
    address_segments: list[AddressSegment] = Field(default_factory=list)
    fingerprint: str
    normaliser_version: str = Field(min_length=1)
    source: ResultSource = ResultSource.RULES

    @model_validator(mode="after")
    def _validate_contract(self) -> NormalizedText:
        if not unicodedata.is_normalized("NFC", self.original):
            raise ValueError("original phải ở dạng NFC")
        if has_diacritics(self.match_form):
            raise ValueError("match_form không được chứa ký tự có dấu")
        if any(ch.isalpha() for ch in self.original) and not self.match_form.strip():
            raise ValueError("match_form không được rỗng khi original có chữ cái")
        if self.source != ResultSource.RULES:
            raise ValueError("source của NormalizedText phải luôn là rules")
        if not _HEX16.match(self.fingerprint):
            raise ValueError("fingerprint phải là đúng 16 ký tự hex viết thường")
        prev_end = -1
        for kp in self.key_phrases:
            if kp.end > len(self.original):
                raise ValueError("vị trí KeyPhrase vượt quá độ dài original")
            if self.original[kp.start : kp.end] != kp.surface:
                raise ValueError("surface của KeyPhrase phải bằng đúng đoạn cắt trong original")
            if kp.start < prev_end:
                raise ValueError("key_phrases phải sắp theo start và không chồng vị trí")
            prev_end = kp.end
        for seg in self.address_segments:
            if seg.end > len(self.original):
                raise ValueError("vị trí AddressSegment vượt quá độ dài original")
            if self.original[seg.start : seg.end] != seg.text:
                raise ValueError("text của AddressSegment phải bằng đúng đoạn cắt trong original")
        return self


def normalise(raw: RawMessage | str) -> NormalizedText:
    """Tạo ``NormalizedText`` thuần từ ``RawMessage`` hoặc chuỗi văn bản."""
    from cuunan.nlp.address import find_address_segments
    from cuunan.nlp.keyphrases import find_key_phrases

    text = raw.text if isinstance(raw, RawMessage) else raw
    original = to_nfc_clean(text).strip()
    if not original:
        original = " "
    return NormalizedText(
        original=original[:4000],
        match_form=normalize_for_match(original),
        key_phrases=find_key_phrases(original[:4000]),
        address_segments=find_address_segments(original[:4000]),
        fingerprint=compute_fingerprint(original[:4000]),
        normaliser_version=NORMALISER_VERSION,
        source=ResultSource.RULES,
    )


__all__ = ["AddressSegment", "KeyPhrase", "NormalizedText", "fold", "normalise"]
