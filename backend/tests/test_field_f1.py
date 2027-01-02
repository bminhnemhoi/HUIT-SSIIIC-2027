"""Kiểm thử bộ tính F1 từng trường và bộ sinh biến đổi tất định (F07 T032, AC-F07-04, AC-F07-17)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import Hazard, Vulnerable, WaterTrend
from cuunan.replay.field_f1 import (
    EXTRACTION_FIELDS,
    compare_variants,
    format_markdown_table,
    score_field_f1,
)
from cuunan.replay.variants import generate_variants


def test_field_f1_known_answers():
    # 2 ca tự dựng có đáp án biết trước cho đủ 7 trường
    gold = [
        {
            "id": "C1",
            "hazards": ["nuoc_dang", "mac_ket"],
            "vulnerable": ["nguoi_gia"],
            "people_count": 4,
            "water_trend": "dang_len",
            "reporter_is_victim": True,
            "says_already_safe": False,
            "commune_code": "22276",
        },
        {
            "id": "C2",
            "hazards": ["sat_lo"],
            "vulnerable": ["tre_so_sinh", "thai_phu"],
            "people_count": 2,
            "water_trend": "khong_ro",
            "reporter_is_victim": False,
            "says_already_safe": False,
            "commune_code": "22282",
        },
    ]
    # Dự đoán:
    # - hazards: C1 đúng {nuoc_dang, mac_ket}, C2 đoán {sat_lo, nuoc_dang} -> TP=3, FP=1, FN=0 -> P=0.75, R=1.0, F1=6/7
    # - vulnerable: C1 đúng {nguoi_gia}, C2 thiếu thai_phu -> TP=2, FP=0, FN=1 -> P=1.0, R=2/3, F1=0.8
    # - people_count: C1 đúng (4), C2 sai (3) -> 1/2 = 0.5
    # - water_trend, reporter_is_victim, says_already_safe, commune_code: đều 2/2 = 1.0
    pred = [
        {
            "id": "C1",
            "hazards": ["nuoc_dang", "mac_ket"],
            "vulnerable": ["nguoi_gia"],
            "people_count": 4,
            "water_trend": "dang_len",
            "reporter_is_victim": True,
            "says_already_safe": False,
            "commune_code": "22276",
        },
        {
            "id": "C2",
            "hazards": ["sat_lo", "nuoc_dang"],
            "vulnerable": ["tre_so_sinh"],
            "people_count": 3,
            "water_trend": "khong_ro",
            "reporter_is_victim": False,
            "says_already_safe": False,
            "commune_code": "22282",
        },
    ]

    scores = score_field_f1(gold, pred)
    assert set(scores) == set(EXTRACTION_FIELDS)
    assert scores["hazards"].precision == pytest.approx(0.75)
    assert scores["hazards"].recall == pytest.approx(1.0)
    assert scores["hazards"].f1 == pytest.approx(6 / 7, abs=1e-4)
    assert scores["vulnerable"].precision == pytest.approx(1.0)
    assert scores["vulnerable"].recall == pytest.approx(2 / 3, abs=1e-4)
    assert scores["vulnerable"].f1 == pytest.approx(0.8, abs=1e-4)
    assert scores["people_count"].f1 == pytest.approx(0.5)
    assert scores["commune_code"].f1 == pytest.approx(1.0)

    table = format_markdown_table(model_scores=scores, rules_scores=scores)
    assert "Mô hình" in table
    assert "Chỉ quy tắc" in table
    assert "hazards" in table


def test_variant_gap_reported():
    gold = [
        {"id": "V1", "hazards": ["nuoc_dang"], "vulnerable": ["nguoi_gia"], "people_count": 4},
        {"id": "V2", "hazards": ["mac_ket"], "vulnerable": ["tre_so_sinh"], "people_count": 3},
    ]
    clean_pred = [
        {"id": "V1", "hazards": ["nuoc_dang"], "vulnerable": ["nguoi_gia"], "people_count": 4},
        {"id": "V2", "hazards": ["mac_ket"], "vulnerable": ["tre_so_sinh"], "people_count": 3},
    ]
    # Trên bản biến đổi không dấu/teencode, V2 bị sót vulnerable và sai people_count
    variant_pred = [
        {"id": "V1", "hazards": ["nuoc_dang"], "vulnerable": ["nguoi_gia"], "people_count": 4},
        {"id": "V2", "hazards": ["mac_ket"], "vulnerable": [], "people_count": None},
    ]
    report = compare_variants(gold, clean_pred, variant_pred)
    assert report["hazards"]["gap"] == pytest.approx(0.0)
    assert report["hazards"]["changed_ids"] == []
    assert report["vulnerable"]["gap"] > 0.0
    assert report["vulnerable"]["changed_ids"] == ["V2"]
    assert report["people_count"]["gap"] == pytest.approx(0.5)
    assert report["people_count"]["changed_ids"] == ["V2"]


def test_variants_are_deterministic():
    sample = "Mọi người ơi, không liên lạc được, nhà ở Xã Hòa Thịnh, Tỉnh Đắk Lắk có 4 người, nước đang lên"
    first = generate_variants(sample)
    second = generate_variants(sample)
    assert first == second
    assert set(first) >= {"no_diacritics", "teencode", "old_admin", "combined"}
    # Bản bỏ dấu không còn dấu tiếng Việt
    assert "nước" not in first["no_diacritics"]
    assert "nuoc" in first["no_diacritics"].lower()
    # Bản teencode đổi từ phổ biến sang teencode thực địa
    assert (
        "ko" in first["teencode"].lower()
        or "dc" in first["teencode"].lower()
        or "nc" in first["teencode"].lower()
    )
    # Bản tên xã cũ đổi về huyện Tây Hòa, Phú Yên
    assert "Tây Hòa" in first["old_admin"] or "Phú Yên" in first["old_admin"]


def test_the_first_21_development_cases_carry_an_answer_for_all_seven_fields():
    """F07 T034: đáp án từng trường của ca 01–21 đủ 7 trường, đúng mã, và không trái với các khóa ``expect_*`` của ca."""
    path = Path(__file__).resolve().parents[2] / "eval" / "cases" / "tiep-nhan.yaml"
    cases = yaml.safe_load(path.read_text(encoding="utf-8"))[:21]
    assert [c["description"][:2] for c in cases] == [f"{n:02d}" for n in range(1, 22)]
    for case in cases:
        name, asked, answer = case["description"], case["vars"], case["metadata"]["labels"]
        assert set(answer) == set(EXTRACTION_FIELDS), name
        assert set(answer["hazards"]) <= set(Hazard), name
        assert set(answer["vulnerable"]) <= set(Vulnerable), name
        assert answer["water_trend"] in set(WaterTrend), name
        assert set(asked.get("expect_hazards", [])) <= set(answer["hazards"]), name
        assert not set(asked.get("expect_no_hazards", [])) & set(answer["hazards"]), name
        assert set(asked.get("expect_vulnerable", [])) <= set(answer["vulnerable"]), name
        if "expect_commune_code" in asked:
            assert answer["commune_code"] == asked["expect_commune_code"], name
        flags = asked.get("expect_flags", {})
        assert flags.get("says_already_safe", answer["says_already_safe"]) == answer["says_already_safe"], (
            name
        )


def test_the_review_sheet_shows_the_answers_as_they_are_now():
    """Phiếu cho người thứ hai rà (F07 T034): đủ 21 ca, năm ca nên đọc trước đứng đầu, tin và số người khớp tệp ca."""
    folder = Path(__file__).resolve().parents[2] / "eval" / "cases"
    cases = yaml.safe_load((folder / "tiep-nhan.yaml").read_text(encoding="utf-8"))[:21]
    with (folder / "tiep-nhan-phieu-ra.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = {r["ca"]: r for r in csv.DictReader(f)}
    assert list(rows)[:5] == ["04", "08", "12", "14", "15"]
    assert sorted(rows) == [c["description"][:2] for c in cases]
    for case in cases:
        row, answer = rows[case["description"][:2]], case["metadata"]["labels"]
        assert row["tin"] == " ".join(case["vars"]["text"].split())
        assert row["so_nguoi"] == str(answer["people_count"] or "tin không nói")
        assert (answer["commune_code"] or "tin không nói") in row["xa_moi"]
        assert len(row["nguy_hiem"].split(", ")) == max(1, len(answer["hazards"]))
        assert len(row["de_ton_thuong"].split(", ")) == max(1, len(answer["vulnerable"]))
