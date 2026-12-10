import pytest

from cuunan.nlp.normalize import (
    PiiVault,
    fold,
    has_diacritics,
    normalize_for_match,
    phone_hash,
    redact_phones,
)


def test_fold_removes_marks_and_d():
    assert fold("Đắk Lắk  Hòa Thịnh") == "dak lak hoa thinh"


def test_teencode_expansion():
    assert (
        normalize_for_match("ko lien lac dc, mn oi cuu e voi")
        == "khong lien lac duoc moi nguoi oi cuu em voi"
    )


def test_has_diacritics():
    assert has_diacritics("nước lên")
    assert not has_diacritics("nuoc len")


@pytest.mark.parametrize(
    "raw",
    ["0900000123", "0900 000 123", "0900.000.123", "+84 900 000 123", "84900000123"],
)
def test_phone_redaction_formats(raw):
    vault = PiiVault()
    text, refs = redact_phones(f"goi em {raw} nhe", vault)
    assert "[SĐT]" in text
    assert "000" not in text.replace("[SĐT]", "")
    assert vault.reveal(refs[0]) == "0900000123"


def test_same_phone_same_ref_for_dedup():
    assert phone_hash("0900000123") == phone_hash("+84 900 000 123")


def test_numbers_that_are_not_phones_are_kept():
    vault = PiiVault()
    text, refs = redact_phones("nha co 5 nguoi, ba 85 tuoi, nuoc cao 1.5m", vault)
    assert refs == []
    assert "85 tuoi" in text


# --- F06 T002 (AC-F06-01, AC-F06-05, AC-F06-06): bước số và đơn vị chạy trước giải teencode.
def _words(text: str) -> list[str]:
    return normalize_for_match(text).split()


def test_feature_example_sentence():
    t = normalize_for_match("nha co 4 nguoi, ba ngoai 80t, nuoc len toi mai")
    assert "4 nguoi" in t
    assert "ba ngoai 80 tuoi" in t
    assert "nuoc len toi mai" in t


@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("80t", "80 tuoi"),
        ("80 t", "80 tuoi"),
        ("80tuoi", "80 tuoi"),
        ("80 tuổi", "80 tuoi"),
        ("8t", "8 tuoi"),
        ("2th", "2 thang"),
        ("2 th", "2 thang"),
        ("2thg", "2 thang"),
        ("2thang", "2 thang"),
    ],
)
def test_age_and_month_abbreviations(raw, want):
    assert want in normalize_for_match(f"be nha em {raw} roi")


def test_units_after_numbers_are_not_teencode():
    t = normalize_for_match("ong 80 t, nuoc cao 1,5 m roi")
    assert "80 tuoi" in t
    assert "1,5 met" in t
    assert "minh" not in t.split()
    assert "toi" not in t.split()
    assert "1.5 met" in normalize_for_match("nuoc sau 1.5m")
    assert "1,5" in _words("ngap 1,5")  # số thập phân giữ là một số
    assert "1.5" in _words("be 1.5 thang")


def test_height_written_as_1m6_is_not_split():
    """Cách viết "1m6" (tin S1-0009) là 1 mét 6: không được thành "1 minh 6"."""
    assert "minh" not in _words("tang tret ngap khoang 1m6")
    assert "minh" not in _words("nuoc vao nha khoang 1m2")


def test_single_letters_without_number_still_expand():
    """Chữ đơn KHÔNG đứng sau số vẫn là teencode: "e" là em, "t" là tôi (luật người báo là nạn nhân cần)."""
    assert normalize_for_match("t o nha, e be dang khoc") == "toi o nha em be dang khoc"


# --- F06 T004 phần dạng so khớp (AC-F06-07, research R-05): số ghép bằng chữ trước danh từ đếm.
@pytest.mark.parametrize(
    ("raw", "want"),
    [
        ("muoi hai nguoi", "12 nguoi"),
        ("hai muoi nguoi", "20 nguoi"),
        ("hai muoi mot nguoi", "21 nguoi"),
        ("hai mươi mốt người", "21 nguoi"),
        ("ba muoi lam nguoi", "35 nguoi"),
        ("hai muoi tu nguoi", "24 nguoi"),
        ("muoi lam nhan khau", "15 nhan khau"),
        ("ba nguoi", "3 nguoi"),
        ("tam muoi tuoi", "80 tuoi"),
        ("be ba thang", "be 3 thang"),
    ],
)
def test_number_words_become_digits_before_count_nouns(raw, want):
    assert want in normalize_for_match(f"nha co {raw} ket tren mai")


@pytest.mark.parametrize(
    "raw",
    ["hai mot nguoi", "vai chuc nguoi", "ba ngoai", "nam liet", "nam nay", "ba noi", "ong ba hai nguoi"],
)
def test_ambiguous_number_words_are_kept(raw):
    """ "hai mot" có thể là "hai mốt" hoặc "hai, một"; ước lượng và chữ nhập nhằng giữ nguyên, không đoán."""
    assert normalize_for_match(raw) == raw


# --- F06 T010 (AC-F06-03, FR-005)
def test_normaliser_error_falls_back_to_fold(monkeypatch, caplog):
    from cuunan.nlp import normalize as norm

    def boom(_: str) -> str:
        raise RuntimeError("lỗi giả")

    monkeypatch.setattr(norm, "_numbers_and_units", boom)
    with caplog.at_level("WARNING", logger="cuunan.nlp.normalize"):
        out = normalize_for_match("Ko liên lạc đc, bà ngoại 80t")
    assert out == "khong lien lac duoc ba ngoai 80t"
    assert any("RuntimeError" in r.getMessage() for r in caplog.records)
    assert all("ngoai" not in r.getMessage() for r in caplog.records)  # không ghi văn bản tin vào log


def test_normaliser_version_is_set():
    from cuunan.nlp.normalize import NORMALISER_VERSION

    assert NORMALISER_VERSION.startswith("vi-norm-")


def _all_texts() -> list[str]:
    import json
    from pathlib import Path

    import yaml

    root = Path(__file__).resolve().parents[2]
    texts = [
        c["vars"]["text"]
        for c in yaml.safe_load((root / "eval" / "cases" / "tiep-nhan.yaml").read_text("utf-8"))
    ]
    s1 = root / "data" / "scenarios" / "S1-dong-dak-lak-2025-11" / "messages.jsonl"
    if not s1.exists():
        pytest.skip("chưa có S1")
    texts += [json.loads(line)["text"] for line in s1.read_text("utf-8").splitlines() if line.strip()]
    return texts


def test_offline_normalise_each_message_under_50ms(monkeypatch):
    """[Mục tiêu] AC-F06-03: chuẩn hóa + phân tích ≤ 50 ms cho TỪNG tin (kể cả tin chậm nhất), mạng bị chặn."""
    import socket
    import time

    from cuunan.extraction.rules import analyse

    def no_net(*_a, **_k):
        raise AssertionError("bộ chuẩn hóa không được gọi mạng")

    monkeypatch.setattr(socket, "create_connection", no_net)
    monkeypatch.setattr(socket.socket, "connect", no_net)
    texts = _all_texts()
    analyse("khoi dong")  # nạp và biên dịch biểu thức một lần
    worst = 0.0
    for text in texts:
        t0 = time.perf_counter()
        analyse(text)
        worst = max(worst, time.perf_counter() - t0)
    long_text = ("nuoc len toi mai, ba ngoai 80t, hai muoi mot nguoi ket tren mai, " * 60)[:4000]
    t0 = time.perf_counter()
    analyse(long_text)
    worst = max(worst, time.perf_counter() - t0)
    assert worst <= 0.050, f"tin chậm nhất {worst * 1000:.1f} ms"
