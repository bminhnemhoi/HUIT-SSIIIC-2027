"""F18 T033 (AC-F18-18, FR-019): sửa hay thêm luật mà không nâng ``POLICY_VERSION`` thì kiểm thử đỏ.

Dấu vân tay là SHA-256 của mã nguồn các mô-đun luật trong ``RULES`` (theo thứ tự đăng ký, xuống dòng chuẩn hóa về LF).
``POLICY_FINGERPRINTS`` ghi dấu vân tay của từng phiên bản đã phát hành: phiên bản hiện tại phải khớp, và hai phiên bản
không được trùng dấu vân tay, nên muốn ghi dấu mới thì phải đặt phiên bản mới.
"""

from __future__ import annotations

import pytest

from cuunan.policy import engine


def test_current_rules_match_the_recorded_fingerprint():
    fingerprint = engine.ruleset_fingerprint()
    recorded = engine.POLICY_FINGERPRINTS.get(engine.POLICY_VERSION)
    assert recorded == fingerprint, (
        f"bộ luật đã đổi mà POLICY_VERSION vẫn là {engine.POLICY_VERSION}: nâng phiên bản rồi ghi "
        f'POLICY_FINGERPRINTS["<phiên bản mới>"] = "{fingerprint}" (skill them-luat-chinh-sach, bước 3)'
    )


def test_each_version_has_its_own_fingerprint():
    values = list(engine.POLICY_FINGERPRINTS.values())
    assert len(values) == len(set(values))


def test_rules_change_requires_version_bump(monkeypatch):
    """Giả lập sửa một luật (thêm một dòng chú thích) mà không nâng phiên bản: dấu vân tay đổi, kiểm tra báo lỗi."""
    original = engine._rule_source

    def edited(module):
        src = original(module)
        return (
            src + "\n# sửa luật mà không nâng phiên bản\n"
            if getattr(module, "RULE_ID", None) == "POL-001"
            else src
        )

    monkeypatch.setattr(engine, "_rule_source", edited)
    assert engine.ruleset_fingerprint() != engine.POLICY_FINGERPRINTS[engine.POLICY_VERSION]
    with pytest.raises(AssertionError, match="nâng phiên bản"):
        test_current_rules_match_the_recorded_fingerprint()


def test_context_loader_is_part_of_the_fingerprint(monkeypatch):
    """Bộ nạp ngữ cảnh quyết định luật đọc giá trị nào: sửa nó cũng phải nâng phiên bản."""
    from cuunan.policy import context

    original = engine._rule_source

    def edited(module):
        src = original(module)
        return src + "\n# sửa bộ nạp\n" if module is context else src

    monkeypatch.setattr(engine, "_rule_source", edited)
    assert engine.ruleset_fingerprint() != engine.POLICY_FINGERPRINTS[engine.POLICY_VERSION]


def test_the_name_and_phone_recogniser_is_part_of_the_fingerprint(monkeypatch):
    """POL-003 và POL-007 chặn đúng theo bộ nhận tên: sửa nó mà quên nâng phiên bản thì nhật ký ghi sai luật đã xét."""
    from cuunan.policy import pii_patterns

    original = engine._rule_source

    def edited(module):
        src = original(module)
        return src + "\n# sửa bộ nhận tên\n" if module is pii_patterns else src

    monkeypatch.setattr(engine, "_rule_source", edited)
    assert engine.ruleset_fingerprint() != engine.POLICY_FINGERPRINTS[engine.POLICY_VERSION]
