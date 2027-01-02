"""Tập 50 cặp chuẩn hóa đã đóng băng (F06 T022, T023): đúng định dạng của contracts/pair-set-format.md và khớp băm.

Chỉ báo mã cặp khi hỏng, không in nội dung cặp: người chỉnh từ điển đọc nhật ký CI. Không chạy bộ chuẩn hóa.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

import yaml

FOLDER = Path(__file__).resolve().parents[2] / "eval" / "normalise"
PAIRS = FOLDER / "cap-chuan-hoa.yaml"
TAGS = {
    "khong_dau",
    "teencode",
    "tuoi_viet_tat",
    "don_vi_sau_so",
    "so_bang_chu",
    "ten_cu",
    "nhap_nhang",
    "chu_keo_dai",
}


def test_pair_set_follows_the_contract():
    pairs = yaml.safe_load(PAIRS.read_text(encoding="utf-8"))
    assert [p["id"] for p in pairs] == [f"N{i:02d}" for i in range(1, 51)]
    assert [p["id"] for p in pairs if not p["tags"] or not set(p["tags"]) <= TAGS] == []
    assert [p["id"] for p in pairs if re.search(r"\d{8,}", p["input"] + p["reference"])] == []
    unused = [p["id"] for p in pairs for k in p["key_phrases"] if k.lower() not in p["reference"].lower()]
    assert unused == []
    assert len({p["input"] for p in pairs}) == 50


def test_pair_set_matches_the_frozen_hash_in_the_readme():
    block = dict(
        re.findall(r"^(\w+): (\S.*)$", (FOLDER / "README.md").read_text(encoding="utf-8"), re.MULTILINE)
    )
    assert block["tap"] == "eval/normalise/cap-chuan-hoa.yaml"
    assert block["so_cap"] == "50"
    lf = hashlib.sha256(PAIRS.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
    assert block["sha256"] == lf
