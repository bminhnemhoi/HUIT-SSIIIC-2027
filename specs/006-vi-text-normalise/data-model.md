# Mô hình dữ liệu (Phase 1): F06 — Chuẩn hóa văn bản tiếng Việt

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Đối chiếu mã**: commit `f79e2cc`

F06 không thêm bảng và không đổi hợp đồng của F01. GĐ0 chỉ đổi cách tạo dạng so khớp (chuỗi). GĐ1 thêm một hợp đồng nội bộ
`NormalizedText` và hai tệp ở `eval/normalise/`.

## 1. Hợp đồng đang dùng (không đổi)

| Hợp đồng | Tệp | Trường F06 đọc hoặc ảnh hưởng | Ghi chú |
|---|---|---|---|
| `RawMessage` | `backend/src/cuunan/domain/models.py:60-77` | `text` (1–4000 ký tự, đã che số), `contact_ref` | F06 cấp hàm che số mà cổng tiếp nhận gọi trước khi tạo đối tượng; không sửa sau đó |
| `ExtractedRequest` | `backend/src/cuunan/domain/models.py:112-142` | `people_count` (1–500), `vulnerable`, `hazards`, `water_trend` | Do bộ quy tắc hoặc mô hình điền; F06 quyết định chất lượng đầu vào của bộ quy tắc |
| `Location` | `backend/src/cuunan/domain/models.py:80-109` | `raw_text` | GĐ1: đoạn địa chỉ của F06 làm `hint` cho `geo/locate.py::locate` |
| Payload bản ghi `EXTRACT` | `backend/src/cuunan/service/center.py:252-272` | thêm khóa `normaliser_version` (GĐ1) | Không thêm bản ghi; chuỗi băm không đổi cách tính |

## 2. Dạng so khớp (GĐ0, chuỗi)

Không phải đối tượng; là kết quả của `normalize_for_match(text: str) -> str`.

Ràng buộc (kiểm bằng kiểm thử, không bằng validator):

- chỉ gồm chữ thường không dấu `a–z`, chữ số, khoảng trắng đơn, dấu chấm hoặc phẩy nằm giữa hai chữ số;
- tất định: cùng đầu vào và cùng `NORMALISER_VERSION` cho cùng chuỗi;
- bất biến với: dấu, cách đặt dấu cũ và mới, dấu tổ hợp, hoa thường, dấu câu, khoảng trắng thừa;
- tuổi, tháng, đơn vị sau số đã tách và viết đầy đủ (`80 tuoi`, `2 thang`, `1.5 met`);
- số ghép bằng chữ trước danh từ đếm đã thành chữ số (`12 nguoi`).

Hằng số mới: `NORMALISER_VERSION = "vi-norm-2026.12.11"` ở `backend/src/cuunan/nlp/normalize.py`; tăng mỗi khi đổi từ điển
hoặc luật. Tên mới dùng chính tả "normalise" cho khớp trạng thái `NORMALISED` và tên thư mục spec; hàm cũ
`normalize_for_match` và tệp `normalize.py` giữ tên để không vỡ nơi gọi.

Lỗi bất ngờ ở bước số và đơn vị hay bước số bằng chữ: `normalize_for_match` bắt lỗi, ghi cảnh báo và trả dạng của đường cũ
(`expand_teencode(fold(text))`), không ném (FR-005).

## 3. `NormalizedText` (mới, GĐ1)

Tệp: `backend/src/cuunan/nlp/schema.py` (mới). Kế thừa `Strict` (cấm trường lạ, bỏ khoảng trắng hai đầu).

| Trường | Kiểu | Ý nghĩa | Ràng buộc |
|---|---|---|---|
| `original` | `str` | Văn bản gốc sau che số, đưa về NFC | 1–4000 ký tự; bằng `unicodedata.normalize("NFC", RawMessage.text)` |
| `match_form` | `str` | Dạng so khớp (mục 2) | Không chứa ký tự có dấu; không rỗng nếu `original` có chữ cái |
| `key_phrases` | `list[KeyPhrase]` | Cụm từ khóa đã khôi phục dấu | Không trùng vị trí; sắp theo `start` |
| `address_segments` | `list[AddressSegment]` | Đoạn địa chỉ tách được | Có thể rỗng |
| `fingerprint` | `str` | 16 ký tự hex, băm SHA-256 của dạng so khớp đã bỏ dấu che | Đúng 16 ký tự `[0-9a-f]` |
| `normaliser_version` | `str` | Phiên bản bộ chuẩn hóa | Khác rỗng |
| `source` | `ResultSource` | Luôn `rules` | Bằng `ResultSource.RULES` |

### `KeyPhrase` (mới, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `start`, `end` | `int` | `0 <= start < end <= len(original)` |
| `surface` | `str` | Bằng `original[start:end]` (nguyên văn người dân gõ) |
| `restored` | `str` | Cụm có dấu từ từ điển đóng, ví dụ "bà bầu 8 tháng" |
| `group` | `str` | Một trong `nguy_hiem`, `nhom_de_ton_thuong`, `so_luong`, `xu_huong_nuoc`, `dia_chi` |

Validator mô hình: `fold(restored)` phải bằng dạng so khớp của `surface` sau bước số và đơn vị; nếu không, cụm bị loại
(không đoán).

### `AddressSegment` (mới, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `start`, `end` | `int` | Như trên |
| `text` | `str` | Bằng `original[start:end]` |
| `levels` | `dict[str, str]` | Khóa trong `so_nha`, `thon`, `xa`, `huyen`, `tinh`; giá trị là phần chữ của cấp đó, giữ nguyên tên cũ |
| `has_old_admin_word` | `bool` | Có từ "huyện" hoặc tên tỉnh trước 1/7/2025; chỉ là cờ, F08 quyết |

Không có trạng thái, không có chuyển trạng thái. Đối tượng tạo bằng `normalise(raw: RawMessage | str) -> NormalizedText`;
không lưu; tạo lại khi cần.

## 4. Tập cặp chuẩn hóa (mới, GĐ1)

Tệp `eval/normalise/cap-chuan-hoa.yaml` (định dạng ở `contracts/pair-set-format.md`). Mỗi phần tử:

| Khóa | Kiểu | Ràng buộc |
|---|---|---|
| `id` | `str` | `N01` … `N50`, duy nhất |
| `input` | `str` | Tin tổng hợp, không có số điện thoại, tên chỉ dạng "chị H." |
| `reference` | `str` | Câu tiếng Việt có dấu đầy đủ, cùng nghĩa |
| `tags` | `list[str]` | Trong `khong_dau`, `teencode`, `tuoi_viet_tat`, `don_vi_sau_so`, `so_bang_chu`, `ten_cu`, `nhap_nhang`, `chu_keo_dai` |
| `key_phrases` | `list[str]` | Tùy chọn; cụm có dấu kỳ vọng (dùng cho độ đúng cụm từ khóa) |

Đóng băng: `eval/normalise/README.md` (mới) ghi `sha256`, ngày, người viết (vai), số cặp. Bộ chấm đọc băm này và dừng nếu
khác.

## 5. Báo cáo đo (mới, GĐ1)

Đầu ra JSON của `backend/src/cuunan/nlp/evaluate.py` (mới), chép phần tóm tắt vào `eval/normalise/README.md`:

| Khóa | Kiểu | Ý nghĩa |
|---|---|---|
| `word_accuracy` | `float` | Độ chính xác cấp từ trên dạng so khớp (R-03) |
| `key_phrase_accuracy` | `float \| null` | Độ đúng cụm từ khóa có dấu; `null` nếu chưa có `key_phrases` |
| `pairs` | `int` | Số cặp đã chấm (50) |
| `set_sha256` | `str` | Băm tập lúc đo |
| `normaliser_version` | `str` | Phiên bản bộ chuẩn hóa |
| `measured_at` | `str` | Ngày đo |
| `failures` | `list[{id, input, expected, got}]` | Mọi cặp có ít nhất một từ sai |
| `label` | `str` | Luôn "đo trên tập tổng hợp" |

## 6. Quan hệ

```text
RawMessage.text ──normalize_for_match──▶ dạng so khớp ──▶ extraction/rules.py::analyse ──▶ ExtractedRequest
      │                                         └──────▶ nlp.tokens ──▶ fusion/dedup.py (F09)
      └──normalise (GĐ1)──▶ NormalizedText ──address_segments──▶ geo/locate.py hint (F08)
                                   ├──fingerprint──▶ F10 (đếm nguồn theo gốc)
                                   └──key_phrases──▶ chi tiết sự vụ (F12 hiển thị)
văn bản gửi ra ngoài (F07) ◀──mask_for_external (GĐ1)── RawMessage.text
```
