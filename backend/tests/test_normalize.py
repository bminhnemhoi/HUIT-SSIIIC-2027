import json
import unicodedata
from pathlib import Path

import pytest

from cuunan.nlp.normalize import (
    PiiVault,
    fold,
    has_diacritics,
    looks_like_phone,
    normalize_for_match,
    phone_hash,
    redact_phones,
    strip_invisible,
)


def test_fold_removes_marks_and_d():
    assert fold("Đắk Lắk  Hòa Thịnh") == "dak lak hoa thinh"


def test_fold_drops_invisible_format_characters():
    """Dán từ Zalo/Facebook hay kèm dấu cách độ rộng 0 giữa từ ("k" + U+200B + "ẹt"): phải gấp thành "ket"."""
    assert fold("k\u200bẹt trên m\u2060ái\ufeff, gạch\u00adnối") == "ket tren mai, gachnoi"


def test_strip_invisible_drops_ignorable_characters_but_keeps_vietnamese_marks():
    """Bộ chọn biến thể, dấu nối tổ hợp, ký tự lấp chỗ tiếng Hàn bị bỏ; dấu thanh tiếng Việt (kể cả dạng tổ hợp NFD do
    bộ gõ "Unicode tổ hợp" sinh ra) phải giữ nguyên."""
    assert strip_invisible("0900\u034f000\ufe0f123\u3164 \U000e0100nha") == "0900000123 nha"
    for text in (
        "Cứu với Hòa Thịnh, nước tới cổ",
        unicodedata.normalize("NFD", "Cứu với Hòa Thịnh, nước tới cổ"),
    ):
        assert strip_invisible(text) == text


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
    [
        "0900000123",
        "0900 000 123",
        "0900.000.123",
        "+84 900 000 123",
        "84900000123",
        # rà soát sau khi gộp #27 với #46: các dạng này từng tới LLM đám mây nguyên văn, không có contact_ref
        "0900 - 000 - 123",
        "0900  000 123",
        "0900,000,123",
        "+84 (0) 900 000 123",
        "0084 900 000 123",
        "(090) 0000123",
        "0900  000123",
        "+84 (0) 900000123",
        "(+84) 900000123",
    ],
)
def test_phone_redaction_formats(raw):
    vault = PiiVault()
    text, refs = redact_phones(f"goi em {raw} nhe", vault)
    assert "[SĐT]" in text
    assert "000" not in text.replace("[SĐT]", "")
    assert vault.reveal(refs[0]) == "0900000123"


def test_same_phone_same_ref_for_dedup():
    assert phone_hash("0900000123", b"test-key") == phone_hash("+84 900 000 123", b"test-key")
    assert phone_hash("0900000123", b"test-key") == phone_hash(
        "0084 900 000 123", b"test-key"
    )  # tiền tố quốc tế 00


@pytest.mark.parametrize(
    ("raw", "ok"),
    [
        ("0900000123", True),
        ("+84 900 000 123", True),
        ("0084 900 000 123", True),
        ("+44 20 7946 0000", True),  # số nước ngoài, dải Ofcom dành cho phim ảnh
        ("không có", False),
        ("0", False),
        ("-", False),
        ("123", False),
    ],
)
def test_phone_field_shape(raw, ok):
    """Chỉ loại ô SĐT rác; số dạng quốc tế (00, +, số nước ngoài tới 15 chữ số theo E.164) vẫn là số liên lạc."""
    assert looks_like_phone(raw) is ok


def test_landline_is_masked_and_kept_for_callback_at_intake():
    """Máy bàn từng chỉ bị che trong nhật ký: cổng tiếp nhận để nguyên số, nên số tới LLM đám mây và không ai gọi lại."""
    vault = PiiVault()
    text, refs = redact_phones("goi so ban 0257 3823 456 hoac 0900000123", vault)
    assert text == "goi so ban [SĐT] hoac [SĐT]"
    assert [vault.reveal(r) for r in refs] == ["0900000123", "02573823456"]  # di động trước


def test_dates_and_coordinates_are_not_contacts():
    vault = PiiVault()
    for t in ("ngay 05/11/2025 09:30 nuoc len", "toa do 12.8896, 109.2570", "lat 12,8896; lon 109,2570"):
        assert redact_phones(t, vault) == (t, [])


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

    from cuunan.domain.enums import Hazard, Vulnerable, WaterTrend
    from cuunan.extraction.rules import analyse

    read = analyse("nha co 4 nguoi, ba ngoai 80t, nuoc len toi mai")
    assert read.people_count == 4
    assert Vulnerable.NGUOI_GIA in read.vulnerable
    assert {Hazard.NUOC_DANG, Hazard.MAC_KET} <= set(read.hazards)
    assert read.water_trend == WaterTrend.DANG_LEN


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


def test_offline_normalise_each_message_under_50ms(network_guard):
    """[Mục tiêu] AC-F06-03: chuẩn hóa + phân tích ≤ 50 ms cho TỪNG tin (kể cả tin chậm nhất), mạng bị chặn
    (bộ chặn mạng của cả phiên kiểm thử, ``tests/netguard.py``).

    Tin nào vượt hạn thì đo lại, tối đa mười lần, và lấy lần nhanh nhất: máy đang chạy việc khác không phải là mã chậm, còn mã
    chậm thật thì không lần nào kịp hạn."""
    import time

    from cuunan.extraction.rules import analyse

    texts = _all_texts()
    analyse("khoi dong")  # nạp và biên dịch biểu thức một lần

    def seconds(text: str) -> float:
        t0 = time.perf_counter()
        analyse(text)
        return time.perf_counter() - t0

    long_text = ("nuoc len toi mai, ba ngoai 80t, hai muoi mot nguoi ket tren mai, " * 60)[:4000]
    worst = 0.0
    for text in [*texts, long_text]:
        took = seconds(text)
        for _ in range(10):
            if took <= 0.050:
                break
            took = min(took, seconds(text))
        worst = max(worst, took)
    assert worst <= 0.050, f"tin chậm nhất {worst * 1000:.1f} ms"
    assert network_guard.attempts == []


def test_dropping_marks_matches_the_definition():
    """Bản nhanh của ``fold`` phải bỏ đúng các ký tự loại Mn, trên MỌI ký tự Unicode."""
    import unicodedata

    from cuunan.nlp.normalize import _without_marks

    every = [chr(c) for c in range(0x110000) if not 0xD800 <= c <= 0xDFFF]
    for start in range(0, len(every), 4096):
        block = "".join(every[start : start + 4096])
        assert _without_marks(block) == "".join(ch for ch in block if unicodedata.category(ch) != "Mn")
    assert _without_marks("ke\u0323\u0302t ke\u0323\u0302t") == "ket ket"  # ký tự lặp lại


def test_rules_model_version_names_the_normaliser():
    """Kết quả trích xuất bằng quy tắc truy được về bộ chuẩn hóa (NORMALISER_VERSION từng chỉ nằm trong một dòng log)."""
    from cuunan.extraction.service import RULES_VERSION
    from cuunan.nlp.normalize import NORMALISER_VERSION

    assert RULES_VERSION.endswith("+" + NORMALISER_VERSION)


# --- F06 T011/T012 (AC-F06-09): NFC + bỏ ký tự vô hình.
def test_to_nfc_clean_composes_and_strips_invisible():
    from cuunan.nlp.normalize import to_nfc_clean

    raw = unicodedata.normalize("NFD", "Cứu\u200b với Hòa\u2060 Thịnh\ufeff")
    cleaned = to_nfc_clean(raw)
    assert cleaned == "Cứu với Hòa Thịnh"
    assert unicodedata.is_normalized("NFC", cleaned)


# --- F06 T013 (AC-F06-11): số máy bàn 02 (11 chữ số), chữ O thay số 0, số dính sau dấu chấm ("lh.").
def test_landline_letter_o_and_dotted_prefix_are_masked():
    # Ghép số máy bàn tổng hợp trong mã kiểm thử (11 chữ số, đầu 0257)
    ll_compact = "0257" + "3823" + "456"
    ll_spaced = "0257" + " " + "3823" + " " + "456"
    ll_parens = "(0257) " + "3823" + "-" + "456"
    cases = [
        (f"goi so ban {ll_compact} gap", ll_compact),
        (f"so ban {ll_spaced} o xa", ll_compact),
        (f"so ban {ll_parens} o xa", ll_compact),
        ("goi O900000123 giup em", "0900000123"),
        ("goi o900 000 123 giup em", "0900000123"),
        ("goi 09OO000123 giup em", "0900000123"),
        ("lh.0900000123 gap lam", "0900000123"),
        (f"sdt.{ll_compact} gap", ll_compact),
        # Số dính liền chữ (gõ vội, không dấu cách) vẫn phải che
        ("sdt0900000123 gap", "0900000123"),
        ("gọi0900000123 gấp", "0900000123"),
        ("zalo84900000123", "0900000123"),
        (f"so{ll_compact}", ll_compact),
    ]
    for sample, expected in cases:
        vault = PiiVault()
        masked, refs = redact_phones(sample, vault)
        assert "[SĐT]" in masked, sample
        assert len(refs) == 1, sample
        assert vault.reveal(refs[0]) == expected, sample


# --- F06 T014 (AC-F06-12): không che nhầm tọa độ, Plus Code, mã phiếu, tuổi, số người, mực nước.
@pytest.mark.parametrize(
    "sample",
    [
        "toa do 12.8896, 109.2570",
        "toa do chinh xac 108.84912345, 12.0900000123",
        "ma plus code 7P2X8X2V+QH va 8X2V+QH",
        "ma phieu YC-20251119-001 va S1-0047",
        "nha co 5 nguoi, ba 85 tuoi, nuoc cao 1.5m",
    ],
)
def test_coordinates_plus_codes_and_quantities_are_not_phones(sample):
    vault = PiiVault()
    masked, refs = redact_phones(sample, vault)
    assert masked == sample
    assert refs == []


# --- Bốn cách viết số mà cổng tiếp nhận từng bỏ qua: số thật nằm lại trong bản lưu và bàn trực không có số để gọi lại.
@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("sdt 900000123, cuu voi", "sdt [SĐT], cuu voi"),  # quên số 0 đầu
        ("SĐT: 900 000 123", "SĐT: [SĐT]"),
        ("gọi số 900.000.123 nhé", "gọi số [SĐT] nhé"),
        ("so cua em la 900000123", "so cua em la [SĐT]"),
        ("goi 0900_000_123 nhe", "goi [SĐT] nhe"),
        ("gọi ０９０００００１２３ nhé", "gọi [SĐT] nhé"),  # chữ số toàn khổ
        ("gọi không chín không không không không không một hai ba nhé", "gọi [SĐT] nhé"),
        ("goi khong chin khong khong khong khong khong mot hai ba nhe", "goi [SĐT] nhe"),
    ],
)
def test_phone_written_in_less_usual_ways_is_masked_and_kept_for_calling_back(text, masked):
    vault = PiiVault()
    out, refs = redact_phones(text, vault)
    assert out == masked
    assert [vault.reveal(r) for r in refs] == ["0900000123"]


@pytest.mark.parametrize(
    "text",
    [
        "nhà số 9, 12 người, 3 trẻ em",
        "thiệt hại 900000123 đồng",  # không có chữ báo số điện thoại
        "tọa độ 12.889600123, 109.257000123",
        "ở số 35, ngày 19/11/2025 21:00",
        "sau ba bốn năm nữa, hai ba người kẹt",
        "số nhà 123456789",
    ],
)
def test_other_numbers_are_not_taken_for_phones(text):
    assert redact_phones(text, PiiVault()) == (text, [])


# --- F06 T017 (AC-F06-13): che tên người chỉ trong bản gửi ra ngoài, giữ cụm thân tộc, gọi 2 lần như nhau.
def test_names_masked_only_in_external_payload():
    from cuunan.nlp.normalize import mask_for_external

    masked = mask_for_external("nha bà Lan, anh Tuấn va chi H. dang bi ngap")
    assert "Lan" not in masked
    assert "Tuấn" not in masked
    assert "H." not in masked
    assert masked.count("[TÊN]") == 3

    full_name_masked = mask_for_external("nha ông Nguyễn Văn An o đường Nguyễn Thị Minh Khai")
    assert "Nguyễn Văn An" not in full_name_masked
    assert "[TÊN]" in full_name_masked
    assert "đường Nguyễn Thị Minh Khai" in full_name_masked

    for keep in (
        "nha co bà ngoại 80 tuoi",
        "bà con oi cuu voi",
        "ông bà dang mac ket",
        "ba nguoi dang tren mai",
    ):
        assert mask_for_external(keep) == keep

    # Idempotent: gọi hai lần cho cùng kết quả
    assert mask_for_external(masked) == masked

    # Thống nhất hoàn toàn với bộ nhận diện tên của POL-007 (F06 T019)
    from cuunan.policy.pii_patterns import has_person_name

    assert not has_person_name(masked)
    assert not has_person_name(full_name_masked)
    assert not has_person_name(mask_for_external("Nguyễn Văn An dang bi mac ket o thon 3"))


@pytest.mark.parametrize(
    "name",
    [
        "chi Nguyen thi hoa",  # họ viết hoa, đệm và tên viết thường
        "anh Nguyễn văn tuấn",
        "bà Trần Thị bích Ngọc",
        "bà Nguyễn Thị Lan Anh Thư",  # năm chữ sau danh xưng
        "Nguyễn Thị Mỹ Lan Hương",
        "chị H'Hoa Niê",  # tên người Ê Đê
        "chị H’hoa",
    ],
)
def test_a_recognised_name_is_masked_to_its_last_word(name):
    """Nhận ra tên mà chỉ che một nửa thì phần còn lại vẫn ra nước ngoài, và luật không còn dấu hiệu nào để chặn."""
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external(f"cứu {name} kẹt ở thôn 3") == "cứu [TÊN] kẹt ở thôn 3"


def test_a_message_in_capitals_keeps_its_place_after_a_full_name():
    """Tin viết hoa cả câu: chữ hoa không còn là dấu hiệu của tên, nên không che lan thêm sau họ tên đủ.

    Trước F07 T051 chữ "KẸT" bị che theo; mất đúng chữ cho biết người này đang gặp nạn."""
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external("NGUYỄN VĂN AN KẸT Ở THÔN 3") == "[TÊN] KẸT Ở THÔN 3"


# --- Tên nhận ra nhờ khung câu (24/12/2026): tự xưng, danh xưng viết tắt, từ quan hệ, họ tên ba chữ không có "Văn", "Thị".
@pytest.mark.parametrize(
    ("text", "masked"),
    [
        ("em tên Tuấn, nhà ngập", "em tên [TÊN], nhà ngập"),
        ("em tên tuấn", "em tên [TÊN]"),
        ("tên em là Hương", "tên em là [TÊN]"),
        ("Tên: Tuấn, sdt [SĐT]", "Tên: [TÊN], sdt [SĐT]"),
        ("tôi là Tuấn ở Hòa Thịnh", "tôi là [TÊN] ở Hòa Thịnh"),
        ("em la Nguyễn Lan o thon 2", "em la [TÊN] o thon 2"),
        ("c.Hoa kẹt, gọi a. Tuấn", "c.[TÊN] kẹt, gọi a. [TÊN]"),
        ("cậu Minh đang ôm bé Na", "cậu [TÊN] đang ôm bé [TÊN]"),
        ("cứu Trần Quốc Tuấn kẹt ở thôn 3", "cứu [TÊN] kẹt ở thôn 3"),
        ("nhà Trần Quốc Tuấn có 5 người", "nhà [TÊN] có 5 người"),
        ("thôn 3 Trần Quốc Tuấn kẹt", "thôn 3 [TÊN] kẹt"),
        ("cuu Tran Quoc Tuan voi", "cuu [TÊN] voi"),
    ],
)
def test_names_seen_only_by_the_frame_are_masked(text, masked):
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external(text) == masked
    assert mask_for_external(masked) == masked


@pytest.mark.parametrize(
    "text",
    [
        "đường Trần Quốc Tuấn ngập",
        "đường Lê Lợi, Trần Hưng Đạo và Nguyễn Tất Thành ngập",
        "kẹt ở 12 Trần Hưng Đạo",
        "ngã tư Nguyễn Huệ - Trần Hưng Đạo",
        "trường THPT Trần Quốc Tuấn, trường tiểu học Nguyễn Văn Trỗi",
        "xã Nguyễn Huệ, phường Trần Hưng Đạo",
        "thôn Lê Lợi, ấp Võ Thị Sáu",
        "Hồ Sông Hinh xả lũ, TP. Hồ Chí Minh",
        "tôi là Trưởng thôn Mỹ Xuân",
        "em là người Hòa Thịnh",
        "em tên là gì",
        "khu B. Nước lên nhanh",
        "có bé Trai 3 tuổi, mẹ bầu 8 tháng",
    ],
)
def test_places_named_after_people_are_kept(text):
    """Che nhầm tên đường, trường, xã, thôn thì mô hình không còn biết người cần cứu ở đâu."""
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external(text) == text


# --- F07 T051: hai chữ đứng trần ("Nguyễn Lan"), viết thường ngoài khung "tên", tin viết hoa cả câu.
@pytest.mark.parametrize(
    ("text", "masked"),
    [
        # hai chữ đứng trần
        ("Nguyễn Lan kẹt ở thôn 3", "[TÊN] kẹt ở thôn 3"),
        ("cứu Trần Tuấn với", "cứu [TÊN] với"),
        ("nhà Phạm Hoa có 4 người", "nhà [TÊN] có 4 người"),
        ("thôn 3 Huỳnh Mai kẹt", "thôn 3 [TÊN] kẹt"),
        ("cuu Nguyen Lan voi", "cuu [TÊN] voi"),
        # viết thường ngoài khung "tên"
        ("tôi là tuấn ở Hòa Thịnh", "tôi là [TÊN] ở Hòa Thịnh"),
        ("em là hương, nhà ngập", "em là [TÊN], nhà ngập"),
        ("mình là nguyễn lan ở thôn 2", "mình là [TÊN] ở thôn 2"),
        ("c.hoa kẹt, gọi a. tuấn", "c.[TÊN] kẹt, gọi a. [TÊN]"),
        ("cậu minh đang ôm bé na", "cậu [TÊN] đang ôm bé [TÊN]"),
        ("nhà vợ tuấn ở thôn 2", "nhà vợ [TÊN] ở thôn 2"),
        ("cứu nguyễn lan ở thôn 3", "cứu [TÊN] ở thôn 3"),
        ("nhà trần quốc tuấn có 5 người", "nhà [TÊN] có 5 người"),
        # tin viết hoa cả câu
        ("CỨU TRẦN QUỐC TUẤN VỚI", "CỨU [TÊN] VỚI"),
        ("NGUYỄN LAN KẸT Ở THÔN 3", "[TÊN] KẸT Ở THÔN 3"),
        ("EM TÊN TUẤN NHÀ NGẬP", "EM TÊN [TÊN] NHÀ NGẬP"),
        ("TÔI LÀ HƯƠNG Ở HÒA THỊNH", "TÔI LÀ [TÊN] Ở HÒA THỊNH"),
        ("C.HOA KẸT TRÊN MÁI", "C.[TÊN] KẸT TRÊN MÁI"),
        ("CẬU MINH ÔM BÉ NA", "CẬU [TÊN] ÔM BÉ [TÊN]"),
        ("CỨU NHÀ BÀ LAN Ở THÔN 3", "CỨU NHÀ [TÊN] Ở THÔN 3"),
    ],
)
def test_t051_bare_lowercase_and_allcaps_names_are_masked(text, masked):
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external(text) == masked
    assert mask_for_external(masked) == masked


@pytest.mark.parametrize(
    "text",
    [
        "đường Nguyễn Huệ ngập sâu",
        "xã Nguyễn Huệ, thôn Lê Lợi bị cô lập",
        "trường tiểu học Nguyễn Huệ có 40 người trú",
        "cầu Trần Phú nước ngập qua mặt",
        "kẹt ở 12 Nguyễn Huệ",
        "ngã tư Nguyễn Huệ - Lê Lợi",
        "Hồ Tây ngập, Phan Thiết mưa lớn, Phan Rang gió mạnh",
        "đảo Lý Sơn cô lập, Hoàng Sa và Trường Sa",
        "đường nguyễn huệ ngập sâu",
        "trường lê lợi đang mở cửa",
        "xã trần hưng đạo, thôn ngô quyền",
        "ĐƯỜNG NGUYỄN HUỆ NGẬP SÂU",
        "XÃ NGUYỄN HUỆ THÔN LÊ LỢI",
        "TRƯỜNG TRẦN QUỐC TUẤN CÓ NGƯỜI TRÚ",
        "CỨU VỚI NƯỚC LÊN TỚI MÁI RỒI",
        "NHÀ TÔI Ở HÒA THỊNH BỊ NGẬP NẶNG",
        "vợ tui đau bụng sanh rồi",
        "vợ chồng bác kẹt trên gác",
        "bé gái 3 tuổi bị sốt, mẹ bầu 8 tháng",
        "tui là hàng xóm, em là người Hòa Thịnh",
        "hồ chứa nước xả lũ, trần nhà bị sập",
        "nước đầm đang tràn vô sân",
        "Vo con toi o KP4 Hoa Hiep Trung, Binh Duong",
    ],
)
def test_t051_places_and_plain_rescue_sentences_are_kept(text):
    from cuunan.nlp.normalize import mask_for_external

    assert mask_for_external(text) == text


def test_scenario_messages_lose_nothing_to_the_name_frames():
    """Đo trên S1 và S3 (dữ liệu tổng hợp, tập phát triển và hiệu chỉnh): không tin nào bị che thêm vì khung câu."""
    from cuunan.policy.pii_patterns import framed_name_spans

    root = Path(__file__).parents[2] / "data" / "scenarios"
    for name in ("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10"):
        rows = (root / name / "messages.jsonl").read_text(encoding="utf-8").splitlines()
        assert [r for r in rows if framed_name_spans(json.loads(r)["text"])] == []


# --- F06 T026 (AC-F06-17): hợp đồng NormalizedText và validator.
def test_normalized_text_contract_validators():
    from pydantic import ValidationError

    from cuunan.domain.enums import ResultSource
    from cuunan.nlp.schema import KeyPhrase, NormalizedText, normalise

    nfd = unicodedata.normalize("NFD", "nhà có ba bau 8 thang, nước lên tới mái")
    nt = normalise(nfd)
    assert isinstance(nt, NormalizedText)
    assert nt.original == unicodedata.normalize("NFC", nfd)
    assert not has_diacritics(nt.match_form)
    assert nt.source == ResultSource.RULES
    assert len(nt.fingerprint) == 16
    assert all(ch in "0123456789abcdef" for ch in nt.fingerprint)
    assert nt.normaliser_version.startswith("vi-norm-")
    for kp in nt.key_phrases:
        assert 0 <= kp.start < kp.end <= len(nt.original)
        assert kp.surface == nt.original[kp.start : kp.end]

    with pytest.raises(ValidationError):
        NormalizedText(**nt.model_dump(), extra_field="khong-hop-le")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        KeyPhrase(start=0, end=5, surface="ba to", restored="bà bầu", group="nhom_de_ton_thuong")


# --- F06 T027 (AC-F06-15): khôi phục dấu cụm từ khóa trong từ điển đóng, giữ chữ nhập nhằng.
def test_keyword_restoration_with_ambiguity_guard():
    from cuunan.nlp.schema import normalise

    raw = "nha co ba bau 8 thang, nuoc len toi mai, ba toi bi liet"
    nt = normalise(raw)
    restored = [kp.restored for kp in nt.key_phrases]
    assert "bà bầu 8 tháng" in restored
    assert "nước lên tới mái" in restored
    assert "liệt" in restored
    # Không đoán dấu cho "ba toi"
    for kp in nt.key_phrases:
        assert kp.surface == raw[kp.start : kp.end]
        assert "ba toi" not in kp.surface.lower()


# --- F06 T028 (AC-F06-16): tách đoạn địa chỉ, giữ nguyên tên cũ, gắn cờ tên hành chính cũ.
def test_address_segment_keeps_old_admin_names():
    from cuunan.nlp.schema import normalise

    raw = "nha e o thon 3 xa hoa dong huyen tay hoa, nuoc dang len"
    nt = normalise(raw)
    assert nt.address_segments
    seg = nt.address_segments[0]
    assert seg.text == "thon 3 xa hoa dong huyen tay hoa"
    assert seg.text == raw[seg.start : seg.end]
    assert seg.levels.get("thon")
    assert seg.levels.get("xa")
    assert seg.levels.get("huyen")
    assert seg.has_old_admin_word is True
    assert "tay hoa" in seg.levels["huyen"].lower()


# --- F06 T029 (AC-F06-18): dấu vân tay giống nhau khi chỉ khác dấu/hoa/khoảng trắng/teencode/SĐT.
def test_fingerprint_same_text_variants():
    from cuunan.nlp import fingerprint

    a = fingerprint("Nhà có 4 người ở thôn 2, ko liên lạc đc! [SĐT]")
    b = fingerprint("nha  co   4 nguoi o thon 2 khong lien lac duoc")
    c = fingerprint("nha co 5 nguoi o thon 2 khong lien lac duoc")
    d = fingerprint("nha co 4 nguoi o thon 3 khong lien lac duoc")
    assert len(a) == 16
    assert a == b
    assert a != c
    assert a != d
