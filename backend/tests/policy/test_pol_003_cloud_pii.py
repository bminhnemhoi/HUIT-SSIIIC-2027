import json
from pathlib import Path

import pytest

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.nlp.normalize import PiiVault, mask_for_external, redact_phones
from cuunan.policy.rules.pol_003_cloud_pii import evaluate


def _a(text):
    return ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": text}
    )


def test_unmasked_phone_blocked():
    assert evaluate(_a("goi 0900 000 123 nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize("raw", ["(090) 0000123", "0900  000123", "+84 (0) 900000123", "(+84) 900000123"])
def test_unmasked_phone_in_less_common_formats_blocked(raw):
    assert evaluate(_a(f"goi {raw} nhe")).verdict == Verdict.CHAN


def test_unmasked_email_blocked():
    assert evaluate(_a("mail a@example.com")).verdict == Verdict.CHAN


def test_masked_text_allowed():
    assert evaluate(_a("goi [SĐT] nhe, nha co 5 nguoi")).verdict == Verdict.CHO_PHEP


def test_edge_ages_and_counts_are_not_phones():
    assert evaluate(_a("ba 85 tuoi, nuoc cao 1.5m, 2025")).verdict == Verdict.CHO_PHEP


def test_phone_split_by_an_invisible_character_is_blocked():
    # Dán từ Zalo hay Facebook: dấu cách độ rộng 0 (U+200B) hay WORD JOINER (U+2060) chen giữa các chữ số
    for mark in ("\u200b", "\u2060", "\ufeff"):
        assert evaluate(_a(f"goi 0900{mark}000123 nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "mark",
    # Không thuộc Cf nhưng máy bỏ qua khi hiển thị (Default_Ignorable_Code_Point), và hai ký tự nhìn như khoảng trống
    [
        "\u034f",
        "\u115f",
        "\u17b4",
        "\u180b",
        "\u3164",
        "\ufe00",
        "\ufe0f",
        "\uffa0",
        "\U000e0100",
        "\u2800",
        "\u20e3",
    ],
)
def test_phone_split_by_an_ignorable_or_blank_character_is_blocked(mark):
    assert evaluate(_a(f"goi 0900{mark}000123 nhe")).verdict == Verdict.CHAN


def test_phone_typed_as_keycap_emoji_digits_is_blocked():
    keycaps = "".join(f"{d}\ufe0f\u20e3" for d in "0900000123")  # "0️⃣9️⃣0️⃣…"
    assert evaluate(_a(f"goi {keycaps} nhe")).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "raw",
    [
        "0900 - 000 - 125",
        "0900  000 126",
        "0900/000/127",
        "0900,000,123",
        "+84 (0) 900 000 123",
        "0084 900 000 123",
        "0257 3823 456",  # máy bàn
        "(0257) 3823 456",
    ],
)
def test_phone_formats_the_old_pattern_missed_are_blocked(raw):
    """Rà soát sau khi gộp #27 với #46: các dạng này từng tới LLM đám mây nguyên văn (POL-003 cho phép)."""
    assert evaluate(_a(f"Nhà bà Lan kẹt trên mái, gọi {raw} nhé")).verdict == Verdict.CHAN


@pytest.mark.parametrize("text", ["sdt 900000123", "lien lac 900 000 123 nhe", "may minh day 90.000.0123"])
def test_phone_without_its_leading_zero_is_blocked(text):
    assert evaluate(_a(text)).reason_code == "CLOUD_PII_UNMASKED"


def test_an_amount_of_money_is_not_a_phone():
    assert evaluate(_a("thiệt hại 900 000 000 đồng, 500 bao gạo")).verdict == Verdict.CHO_PHEP


def test_coordinates_are_not_phones():
    assert evaluate(_a("kẹt trên mái 12.8896, 109.2570 và 12,8896; 109,2570")).verdict == Verdict.CHO_PHEP


# --- F18 T031 (AC-F18-16): số máy bàn đầu 02, số viết chữ "O" thay số 0, danh xưng kèm tên riêng thì CHAN; văn đã che
# thì CHO_PHEP. Chỉ số tổng hợp. Chữ "O" chặn từ #134 (F06 T014); danh xưng kèm tên chặn từ T038 (24/12/2026), dùng chung bộ
# nhận tên của ``policy/pii_patterns.py`` với POL-007 và bộ che ``mask_for_external``.


@pytest.mark.parametrize("text", ["goi so may ban 028 3823 4567", "goi 0236.3823.456 nhe", "(0257) 3823 456"])
def test_landline_o_for_zero_and_names_blocked(text):
    assert evaluate(_a(text)).verdict == Verdict.CHAN


@pytest.mark.parametrize("text", ["goi O900000123", "so O9OO OOO 123 nha"])
def test_phone_written_with_letter_o_blocked(text):
    assert evaluate(_a(text)).verdict == Verdict.CHAN


@pytest.mark.parametrize(
    "text",
    [
        "nha ba Lan o thon My Xuan",
        "bà Lan kẹt trên mái",
        "anh Tuấn đang ôm con trên nóc",
        "bà lan kẹt trên mái",  # danh xưng có dấu, tên viết thường
        "Nguyễn Văn An kẹt ở thôn 3",  # họ tên đầy đủ, không danh xưng
        "[TÊN] và bà Lan kẹt trên mái",  # che sót một người
        # khung câu, danh xưng viết tắt, từ quan hệ, họ tên không có đệm "Văn", "Thị"
        "em tên Tuấn, nhà ngập",
        "tôi là Tuấn",
        "c.Hoa kẹt trên mái",
        "cậu Minh đang ôm con",
        "cứu Trần Quốc Tuấn với",
        # F07 T051: hai chữ đứng trần, viết thường ngoài khung "tên", tin viết hoa cả câu
        "Nguyễn Lan kẹt ở thôn 3",
        "tôi là tuấn ở Hòa Thịnh",
        "c.hoa kẹt trên mái",
        "cậu minh đang ôm bé na",
        "cứu nguyễn lan ở thôn 3",
        "NGUYỄN LAN KẸT Ở THÔN 3",
        "EM TÊN TUẤN NHÀ NGẬP",
        "CỨU TRẦN QUỐC TUẤN VỚI",
    ],
)
def test_honorific_with_name_blocked(text):
    verdict = evaluate(_a(text))
    assert verdict.verdict == Verdict.CHAN
    assert verdict.reason_code == "CLOUD_PERSON_NAME"


@pytest.mark.parametrize(
    "text",
    [
        "gọi [SĐT], nhà [TÊN] thôn Mỹ Xuân kẹt trên mái",
        "bà con thôn Mỹ Xuân kẹt",
        "ông bà 80 tuổi nằm liệt",
        # Bộ che để lại danh xưng đứng trước dấu che: "ông bà Lan" thành "ông [TÊN]"
        "đưa ông [TÊN] giúp với",
        "cám ơn mấy anh [TÊN], gọi chị [SĐT] nhé",
        "đường Nguyễn Thị Minh Khai ngập",  # tên đường
        "đường Trần Quốc Tuấn, xã Nguyễn Huệ, thôn Lê Lợi ngập",
    ],
)
def test_masked_names_and_kinship_words_allowed(text):
    assert evaluate(_a(text)).verdict == Verdict.CHO_PHEP


def test_every_masked_s1_message_passes_the_rule():
    """Bộ che và luật dùng chung một bộ nhận tên: tin S1 đã che thì luật cho gửi, không có tin nào bị chặn oan."""
    path = Path(__file__).resolve().parents[3] / "data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl"
    texts = [json.loads(line)["text"] for line in path.read_text(encoding="utf-8").splitlines() if line]
    assert any(evaluate(_a(t)).reason_code == "CLOUD_PERSON_NAME" for t in texts), "S1 phải có tin nêu tên"
    vault = PiiVault()
    masked = [mask_for_external(redact_phones(t, vault)[0]) for t in texts]
    assert [m for m in masked if evaluate(_a(m)).verdict != Verdict.CHO_PHEP] == []


# --- F21 T026 (AC-F21-12, FR-013): ảnh người dân không bao giờ đi tới mô hình đặt ở nước ngoài, kể cả khi đã che chữ.
@pytest.mark.parametrize(
    "payload",
    [
        {"text": "goi [SĐT] nhe", "images": ["aGluaA=="]},  # danh sách ảnh base64 đi kèm văn bản đã che
        {"text": "anh hien truong: data:image/jpeg;base64,/9j/4AAQ"},  # ảnh nhúng trong chuỗi
        {"text": "xem anh", "image_ids": ["img_0001"]},  # mã ảnh trong kho: tra ra được byte ảnh
        {"text": "DATA:IMAGE/PNG;BASE64,iVBORw0K"},
    ],
)
def test_cloud_call_with_image_blocked(payload):
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload=payload
    )
    verdict = evaluate(action)
    assert verdict.verdict == Verdict.CHAN
    assert "ảnh" in verdict.reason_vi


def test_empty_image_list_is_not_an_image():
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY",
        actor_kind=ActorKind.SYSTEM,
        actor_id="s",
        payload={"text": "goi [SĐT] nhe", "images": [], "image_ids": []},
    )
    assert evaluate(action).verdict == Verdict.CHO_PHEP
