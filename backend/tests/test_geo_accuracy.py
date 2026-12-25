"""F08 US5: danh sách địa chỉ tên cũ giữ riêng và lệnh đo (AC-F08-02, AC-F08-20, AC-F08-21).

Câu do một phiên AI khác viết, chỉ đọc nghị quyết, không đọc mã. Mã xã đúng ghép từ Điều 1 Nghị quyết 1660/NQ-UBTVQH15 và
ranh giới COD-AB, không lấy từ thư viện địa chỉ mà bộ giải dùng.
"""

import csv
import json
import re
from collections import Counter
from datetime import date

import pytest

from cuunan.config import REPO_ROOT, Settings
from cuunan.geo import AdminResolver
from cuunan.geo.evaluate import FORMS, OLD_NAMES, evaluate, judge, read_names
from cuunan.geo.locate import locate
from cuunan.nlp.normalize import fold

RESOLUTION = REPO_ROOT / "eval" / "geo" / "nghi-quyet-1660-dieu-1.txt"
REFERENCE = REPO_ROOT / "data" / "reference"


@pytest.fixture(scope="module")
def rows() -> list[dict[str, str]]:
    return read_names()


@pytest.fixture(scope="module")
def resolver() -> AdminResolver:
    return AdminResolver.for_area(Settings(_env_file=None, operating_provinces=["Đắk Lắk"]))


@pytest.fixture(scope="module")
def report(resolver) -> dict:
    return evaluate(OLD_NAMES, resolver)


def test_old_name_list_is_held_out(rows):
    """AC-F08-20: đủ lớn, đủ kiểu gõ, không trùng dữ liệu đã dùng để viết quy tắc."""
    assert len(rows) >= 50
    assert len({r["id"] for r in rows}) == len(rows)
    forms = Counter(r["form"] for r in rows)
    assert set(forms) == set(FORMS)
    assert forms["co_dau"] <= 0.7 * len(rows)

    with (REFERENCE / "admin_aliases.csv").open(encoding="utf-8", newline="") as fh:
        used = {fold(r["alias_text"]) for r in csv.DictReader(fh)}
    s1 = REPO_ROOT / "data" / "scenarios" / "S1-dong-dak-lak-2025-11" / "messages.jsonl"
    used |= {fold(json.loads(line)["text"]) for line in s1.read_text(encoding="utf-8").splitlines() if line}
    assert not used & {fold(r["text"]) for r in rows}

    for r in rows:
        assert r["reviewer_1"]
        assert r["reviewer_2"] != r["reviewer_1"], "người rà thứ hai phải khác người soạn"


def test_expected_communes_follow_the_resolution(rows):
    """Mỗi dòng nêu số khoản; khoản đó phải nhập đúng đơn vị cũ ấy vào đúng xã mới ghi ở cột đáp án."""
    clauses = {
        int(n): (new.strip(), old.strip())
        for n, new, old in (
            line.split("|")
            for line in RESOLUTION.read_text(encoding="utf-8").splitlines()
            if line[:1].isdigit()
        )
    }
    assert len(clauses) == 96  # khoản 97 là tổng số đơn vị, 6 xã không sắp xếp
    communes = json.loads((REFERENCE / "communes.geojson").read_text(encoding="utf-8"))["features"]
    name_of = {c["properties"]["commune_code"]: _same(c["properties"]["name"]) for c in communes}
    for r in rows:
        cited = re.search(r"khoản ([\d và]+): (.+), (?:huyện|thị xã|thành phố) ", r["source_note"])
        assert cited is not None, r["id"]
        numbers = [int(n) for n in cited[1].split(" và ")]
        assert [_same(clauses[n][0]) for n in numbers] == [
            _same(name) for name in r["expected_commune_name"].split("|")
        ]
        assert [name_of[code] for code in r["expected_commune_code"].split("|")] == [
            _same(name) for name in r["expected_commune_name"].split("|")
        ]
        for n in numbers:
            parts = [_same(re.sub(r"\([^)]*\)", "", old)) for old in clauses[n][1].split(";")]
            assert _same(cited[2]) in parts, r["id"]


def test_judging_a_split_commune_needs_the_note(resolver):
    """Chọn một phần của xã bị chia mà không báo thì là sai, dù phần đó có trong đáp án."""
    codes, names = ["22303", "22015"], ["Xã Phú Hòa 2", "Phường Tuy Hòa"]
    loc = locate("nhà ở xã Hòa Trị, huyện Phú Hòa", resolver)
    assert judge(loc, codes, names) == "dung"
    assert judge(loc.model_copy(update={"doubt_vi": None}), codes, names) == "sai"
    assert judge(locate("cứu với, nước lên tới cổ rồi", resolver), codes, names) == "hoi_lai"


def test_old_name_list_accuracy(report):
    """AC-F08-02: mức sàn đặt sau lần đo đầu (115/120 đúng, 1 sai, 4 hỏi lại; ``eval/geo/README.md``)."""
    assert report["accuracy"] >= 0.95, report["failures"]
    assert report["outcomes"].get("sai", 0) <= 1, report["failures"]


def test_accuracy_report_has_provenance(report, rows):
    """AC-F08-21: con số nào cũng nói rõ đo trên gì, bằng gì, ngày nào."""
    assert report["rows"] == len(rows) == sum(report["outcomes"].values())
    assert re.fullmatch(r"[0-9a-f]{64}", report["list_sha256"])
    assert report["library"].startswith("vietnamadminunits ")
    assert date.fromisoformat(report["measured_at"])
    assert "git_commit" in report
    assert report["label"] == "đã đo"
    assert report["second_reviewer"] is all(r["reviewer_2"] for r in rows)


def _same(name: str) -> str:
    return " ".join(name.replace("’", "'").lower().split())
