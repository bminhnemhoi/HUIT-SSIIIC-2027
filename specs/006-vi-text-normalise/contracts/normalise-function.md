# Hợp đồng hàm: bộ chuẩn hóa `nlp/` (F06)

**Ngày**: 2026-12-10 | **Mã nguồn**: `backend/src/cuunan/nlp/normalize.py` | **Đối chiếu**: commit `f79e2cc`

Mọi hàm là hàm thuần: không gọi mạng, không đọc đĩa, không đọc đồng hồ, không ghi nhật ký, không đổi trạng thái sự vụ.
Ngoại lệ duy nhất có trạng thái là `PiiVault` (kho dữ liệu cá nhân trong bộ nhớ, có khóa luồng).

## GĐ0 (đã có, giữ nguyên chữ ký)

```python
def fold(text: str) -> str: ...                      # chữ thường, bỏ dấu, đ→d, gộp khoảng trắng
def expand_teencode(folded: str) -> str: ...         # bỏ dấu câu, thay từ theo TEENCODE
def fold_words(text: str) -> str: ...                # gấp + bỏ dấu câu, KHÔNG giải teencode (giữ "bà H.")
def normalize_for_match(text: str) -> str: ...       # dạng so khớp cho bộ quy tắc
def has_diacritics(text: str) -> bool: ...
def tokens(text: str) -> set[str]: ...               # tập từ cho gộp trùng (F09)
def jaccard(a: set[str], b: set[str]) -> float: ...
def canonical_phone(raw: str) -> str: ...
def phone_hash(phone: str) -> str: ...
class PiiVault: store(phone) -> str; reveal(ref) -> str | None
def redact_phones(text: str, vault: PiiVault) -> tuple[str, list[str]]: ...   # "[SĐT]" + danh sách contact_ref
```

Hậu điều kiện đang giữ (kiểm bằng `backend/tests/test_normalize.py`, `backend/tests/test_rules_extractor.py`):

- `fold("Đắk Lắk  Hòa Thịnh") == "dak lak hoa thinh"` (`test_fold_removes_marks_and_d`).
- teencode cơ bản được giải (`test_teencode_expansion`).
- số di động ở năm dạng bị che, kho trả lại số chuẩn (`test_phone_redaction_formats`); cùng số cùng khóa
  (`test_same_phone_same_ref_for_dedup`); tuổi, số người, mực nước không bị che (`test_numbers_that_are_not_phones_are_kept`).
- tin có dấu và không dấu cho cùng kết quả phân tích (`test_diacritics_do_not_change_findings`).

## GĐ0 (thay đổi đề xuất, T008, T009)

Chữ ký không đổi. `normalize_for_match` đổi bên trong:

```python
NORMALISER_VERSION = "vi-norm-2026.12.11"   # (mới)

def normalize_for_match(text: str) -> str:
    # fold → _numbers_and_units → bỏ dấu câu (giữ . , giữa hai chữ số) → expand_teencode → _number_words
    ...
```

Hậu điều kiện thêm:

- `"80t"`, `"80 t"`, `"80tuoi"` → `"80 tuoi"`; `"2th"`, `"2 th"` → `"2 thang"` (AC-F06-05).
- chữ đơn ngay sau số không đi qua `TEENCODE`: `"1,5 m"` → `"1,5 met"`, không còn `"minh"` hay `"toi"` (AC-F06-06).
- `"1.5"`, `"1,5"` giữ là một số (AC-F06-06).
- `"muoi hai nguoi"` → `"12 nguoi"`, `"hai muoi nguoi"` → `"20 nguoi"`, `"hai muoi mot nguoi"` → `"21 nguoi"`, `"hai mot nguoi"` không đổi (nhập nhằng giữa "hai mốt" và "hai, một"; không đoán),
  `"vai chuc nguoi"` không đổi, `"ba ngoai"` không đổi, `"ba nguoi"` → `"3 nguoi"` (AC-F06-07).
- Thời gian `normalize_for_match` + `analyse` ≤ 50 ms cho TỪNG tin (kể cả tin chậm nhất) khi mạng bị chặn [Mục tiêu] (AC-F06-03).
- Các kiểm thử đã có ở trên vẫn xanh; `backend/tests/test_eval_cases.py`, `backend/tests/test_dedup.py`,
  `backend/tests/test_replay.py::test_s1_scenario_safety_bar` vẫn xanh.

## GĐ1 (mới)

```python
# nlp/normalize.py
LANDLINE: re.Pattern[str]                                   # (mới) đầu 02, 11 chữ số, cho phép tách nhóm
def to_nfc_clean(text: str) -> str: ...                     # (mới) NFC + bỏ ký tự loại Cf (vô hình)
def redact_phones(text: str, vault: PiiVault) -> tuple[str, list[str]]: ...   # mở rộng: LANDLINE, chữ O, "lh.<số>"
def mask_for_external(text: str) -> str: ...                # (mới) cụm danh xưng + tên riêng → "[TÊN]"
def fingerprint(text: str) -> str: ...                      # (mới) 16 ký tự hex

# nlp/schema.py (mới)
class KeyPhrase(Strict): start: int; end: int; surface: str; restored: str; group: str
class AddressSegment(Strict): start: int; end: int; text: str; levels: dict[str, str]; has_old_admin_word: bool
class NormalizedText(Strict): original: str; match_form: str; key_phrases: list[KeyPhrase]
                              address_segments: list[AddressSegment]; fingerprint: str
                              normaliser_version: str; source: ResultSource
def normalise(raw: RawMessage | str) -> NormalizedText: ...

# nlp/keyphrases.py (mới), nlp/address.py (mới)
def find_key_phrases(original: str) -> list[KeyPhrase]: ...
def find_address_segments(original: str) -> list[AddressSegment]: ...

# nlp/evaluate.py (mới)
def word_accuracy(got: str, reference: str) -> tuple[int, int]: ...   # (khớp, tổng)
def evaluate_pairs(path: Path, readme: Path) -> dict[str, object]: ...  # dừng nếu băm khác README
```

Hậu điều kiện:

- `to_nfc_clean`: văn bản dấu tổ hợp, ký tự vô hình giữa chữ, chữ in hoa, biểu tượng cảm xúc cho cùng kết quả `analyse` như
  bản sạch, không ném lỗi (AC-F06-09). Cổng tiếp nhận (F05) gọi trước khi lưu.
- `redact_phones` mở rộng: số máy bàn đầu 02 (11 chữ số, liền hoặc tách nhóm), số có chữ O thay 0 trong cụm ≥ 9 ký tự số,
  số dính sau chữ viết tắt có dấu chấm đều thành "[SĐT]" và vào kho (AC-F06-11); tọa độ thập phân, Plus Code, mã phiếu,
  tuổi, số người, mực nước không bị che (AC-F06-12).
- `mask_for_external`: cụm danh xưng kèm tên riêng thành "[TÊN]"; cụm thân tộc giữ nguyên; idempotent (gọi hai lần cho
  cùng kết quả) (AC-F06-13). Bộ nhận diện tên lấy từ `cuunan.policy.pii_patterns` của nhánh `feat/goong-geo` sau khi gộp.
  `extraction/service.py` gọi hàm này cho mọi văn bản gửi tới nhà cung cấp không phải mô hình cục bộ, trước POL-003; khóa
  bộ đệm tính trên văn bản đã che.
- `normalise`: `original` bằng NFC của văn bản đầu vào; mỗi `KeyPhrase.surface == original[start:end]`; chữ nhập nhằng không
  khôi phục (AC-F06-15); `address_segments` giữ tên cũ (AC-F06-16); `source == ResultSource.RULES` (AC-F06-17).
- `fingerprint`: bằng nhau cho hai tin chỉ khác dấu, hoa thường, khoảng trắng, dấu câu, teencode, số đã che; khác nhau khi
  số người hoặc tên thôn khác (AC-F06-18).
- `evaluate_pairs`: trả các khóa ở `data-model.md` mục 5; ném lỗi tiếng Việt "tập đã đổi sau khi đóng băng" nếu băm không
  khớp (AC-F06-14).

## Ai gọi

| Nơi gọi | Hàm | Tính năng sở hữu nơi gọi |
|---|---|---|
| `backend/src/cuunan/service/center.py::ingest` | `redact_phones` (GĐ0), `to_nfc_clean` (GĐ1) | F05 |
| `backend/src/cuunan/extraction/rules.py::analyse` | `normalize_for_match` | F07 |
| `backend/src/cuunan/extraction/service.py::_llm_fields` | `mask_for_external` (GĐ1) | F07 |
| `backend/src/cuunan/fusion/dedup.py` | `fold`, `has_diacritics`, `tokens`, `jaccard`; `fingerprint` (GĐ1) | F09, F10 |
| `backend/src/cuunan/geo/admin.py`, `backend/src/cuunan/geo/locate.py` | `fold`; đoạn địa chỉ làm `hint` (GĐ1) | F08 |
| `backend/src/cuunan/service/views.py::incident_view` | `normalise` (GĐ1) | F12 (hiển thị) |
