"""Kiểm thử bộ chấm chuẩn hóa tiếng Việt (F06 T021, AC-F06-14)."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from cuunan.nlp.evaluate import evaluate_pairs, word_accuracy


def _write_pair_set(tmp_path: Path, yaml_text: str, *, sha_override: str | None = None) -> tuple[Path, Path]:
    pair_file = tmp_path / "cap-chuan-hoa.yaml"
    pair_file.write_text(yaml_text, encoding="utf-8")
    digest = sha_override or hashlib.sha256(pair_file.read_bytes()).hexdigest()
    readme = tmp_path / "README.md"
    readme.write_text(
        f"tap: eval/normalise/cap-chuan-hoa.yaml\n"
        f"sha256: {digest}\n"
        f"dong_bang: 2026-12-16\n"
        f"nguoi_viet: Vai E\n"
        f"so_cap: 2\n",
        encoding="utf-8",
    )
    return pair_file, readme


def test_word_accuracy_alignment():
    # Khớp hết
    assert word_accuracy("nha co 4 nguoi", "nha co 4 nguoi") == (4, 4)
    # Thay một từ
    assert word_accuracy("nha co 4 ng", "nha co 4 nguoi") == (3, 4)
    # Thiếu một từ
    assert word_accuracy("nha 4 nguoi", "nha co 4 nguoi") == (3, 4)
    # Thừa một từ
    assert word_accuracy("nha co 4 nguoi roi", "nha co 4 nguoi") == (4, 4)


def test_frozen_set_hash_checked(tmp_path):
    yaml_text = (
        '- id: N01\n'
        '  input: "nha co 4 nguoi"\n'
        '  reference: "Nhà có 4 người"\n'
        '  tags: [khong_dau]\n'
    )
    pair_file, readme = _write_pair_set(tmp_path, yaml_text, sha_override="0" * 64)
    with pytest.raises(ValueError, match="đóng băng"):
        evaluate_pairs(pair_file, readme)


def test_report_lists_failures_and_version(tmp_path):
    yaml_text = (
        '- id: N01\n'
        '  input: "nha co 4 nguoi, ba ngoai 80t"\n'
        '  reference: "Nhà có 4 người, bà ngoại 80 tuổi"\n'
        '  tags: [khong_dau, tuoi_viet_tat]\n'
        '  key_phrases: ["bà ngoại 80 tuổi"]\n'
        '- id: N02\n'
        '  input: "cuuuuu voi nha ngap"\n'
        '  reference: "Cứu với nhà ngập"\n'
        '  tags: [chu_keo_dai]\n'
    )
    pair_file, readme = _write_pair_set(tmp_path, yaml_text)
    report = evaluate_pairs(pair_file, readme)
    assert report["pairs"] == 2
    assert report["normaliser_version"].startswith("vi-norm-")
    assert report["set_sha256"] == hashlib.sha256(pair_file.read_bytes()).hexdigest()
    assert report["label"] == "đo trên tập tổng hợp"
    assert 0.0 <= report["word_accuracy"] <= 1.0
    assert report["key_phrase_accuracy"] is not None
    # N02 ("cuuuuu" chưa rút gọn) phải xuất hiện trong danh sách ca sai
    assert any(f["id"] == "N02" for f in report["failures"])
    assert all({"id", "input", "expected", "got"} <= set(f) for f in report["failures"])
