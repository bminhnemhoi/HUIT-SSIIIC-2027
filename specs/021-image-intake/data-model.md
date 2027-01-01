# Mô hình dữ liệu (Phase 1): F21 — Đầu vào hình ảnh

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Trường nào đã có trong mã thì ghi đúng tên trong mã. Trường hay kiểu mới được ghi "(mới)". Các kiểu mới đặt tạm trong
`backend/src/cuunan/extraction/image_models.py` (mới). Chủ F01 duyệt rồi chuyển chúng sang `domain/`, không đổi trường.
Mọi kiểu kế thừa `Strict` (`extra="forbid"`) như các hợp đồng hiện có.

## 1. Kiểu liệt kê (mới)

| Kiểu | Giá trị | Nhãn tiếng Việt (bàn trực) |
|---|---|---|
| `WaterLevel` (mới) | `khong_thay_nuoc`, `duoi_dau_goi`, `ngang_hong`, `ngang_nguc_tro_len`, `ngap_toi_mai`, `khong_ro` | Không thấy nước; Dưới đầu gối; Ngang hông; Ngang ngực trở lên; Ngập tới mái; Không rõ |
| `TriState` (mới) | `co`, `khong`, `khong_ro` | Có; Không; Không rõ |
| `RepostSign` (mới) | `khung_chup_man_hinh`, `chu_chen`, `bieu_trung_chen`, `vien_hoac_ghep_anh`, `dau_thoi_gian_chen` | Khung chụp màn hình; Chữ chèn; Biểu trưng chèn; Viền hoặc ảnh ghép; Dấu thời gian chèn |
| `ImageFlagKind` (mới) | `co_the_dang_lai`, `trung_anh_su_vu_khac`, `anh_chup_truoc_su_vu`, `khong_khop_loi_ke`, `anh_cung_tin_khong_khop`, `dau_hieu_tinh_mang_trong_anh`, `chua_mo_ta_duoc`, `dinh_dang_khong_doc_duoc`, `anh_vuot_co` | xem mục 5 |
| `FlagStatus` (mới) | `mo`, `da_ket_luan` | Đang mở; Đã kết luận |
| `FlagConclusion` (mới) | `dung_hien_truong`, `anh_cu_hoac_noi_khac`, `khong_ket_luan_duoc` | Đúng hiện trường; Ảnh cũ hoặc nơi khác; Không kết luận được |

Không có giá trị nào mang nghĩa "ảnh do AI tạo" (FR-023).

## 2. `ImageAttachment` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `image_id` | chuỗi | tự sinh `img_…` |
| `msg_id` | chuỗi | mã `RawMessage` chứa ảnh |
| `sha256` | chuỗi 64 ký tự hex | của bản đã xóa EXIF; khóa chống trùng tệp |
| `fingerprint` | số nguyên 0 … 2⁶⁴−1, hoặc rỗng | dấu vân tay 64 bit; rỗng khi ảnh không đọc được |
| `mime` | `image/jpeg`, `image/png`, `image/webp`, hoặc `khac` | `khac` thì có cờ `dinh_dang_khong_doc_duoc` |
| `width`, `height` | số nguyên > 0, hoặc rỗng | rỗng khi không đọc được |
| `size_bytes` | số nguyên > 0 | > 10 MB `[Mục tiêu]` thì có cờ `anh_vuot_co`, không mô tả |
| `captured_at` | thời điểm có múi giờ, hoặc rỗng | từ `DateTimeOriginal`, coi là UTC+7; sau `received_at` quá 10 phút thì đặt rỗng và `captured_at_invalid = True` |
| `captured_at_invalid` | đúng/sai | mặc định sai |
| `geo_ref` | chuỗi `pii://geo/…`, hoặc rỗng | khóa tới `PiiVault`; không bao giờ là tọa độ thô |
| `exif_stripped` | đúng/sai | validator: bắt buộc `True` với ảnh đọc được, trước mọi bước AI |
| `stored_ref` | chuỗi | đường dẫn tương đối trong `CUUNAN_MEDIA_DIR`, dạng `<sha256>.<đuôi>`; không phải URL ngoài |
| `position` | số nguyên 0 … 9 | thứ tự trong tin; ≥ 3 `[Mục tiêu]` thì không mô tả |
| `received_at` | thời điểm có múi giờ | bằng `RawMessage.received_at` |

Validator ngữ nghĩa:

- `mime` khác `khac` thì phải có `fingerprint`, `width`, `height`;
- `stored_ref` không chứa `://` và `..`;
- không có trường tọa độ.

## 3. `VisionFields` (mới, đầu ra của mô hình đã đổi về mã nội bộ)

Từ 02/01/2027 mô hình trả lời theo `VISION_SCHEMA`, rồi `read_answer` đổi về kiểu này (contracts/vision-output.md, mục "Gọi mô
hình").

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `water_level` | `WaterLevel` | bắt buộc |
| `people_visible` | số nguyên 0 … 50, hoặc rỗng | rỗng là "không rõ" |
| `on_roof`, `boat_visible`, `structural_damage` | `TriState` | bắt buộc |
| `repost_signs` | danh sách `RepostSign`, không trùng | tối đa 5 |
| `scene_vi` | chuỗi 1 … 300 ký tự | sau khi qua `redact_phones` không đổi; nếu đổi thì coi là sai nghĩa và thử lại |
| `confidence` | số trong [0; 1] | — |

Validator ngữ nghĩa (sai thì thử lại, tối đa 2 lần, rồi cờ `chua_mo_ta_duoc`):

- `people_visible` = 0 thì `on_roof` không được là `co`;
- `water_level` = `khong_thay_nuoc` thì `boat_visible` không được là `co` kèm "đang chở người" trong `scene_vi` (chỉ
  kiểm bằng từ khóa, nhãn `rules`);
- `scene_vi` phải có ít nhất một ký tự tiếng Việt có dấu, hoặc trùng một câu trong danh sách câu ngắn cho phép
  ("Không rõ", "Ảnh tối, không nhìn rõ").

## 4. `ImageObservation` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `image_id` | chuỗi | khóa tới `ImageAttachment` |
| `evidence_id` | chuỗi | khóa tới `EvidenceItem` loại `anh` sinh từ quan sát này |
| các trường của `VisionFields` | như mục 3 | đã qua validator |
| `source` | `ResultSource` | chỉ `live` hoặc `cached`; validator từ chối `rules` |
| `model_version` | chuỗi | tên mô hình cục bộ, ví dụ `gemma4:e4b` |
| `prompt_version` | chuỗi | `VISION_PROMPT_VERSION` (mới) |
| `described_at` | thời điểm có múi giờ | — |

## 5. `ImageFlag` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `flag_id` | chuỗi | tự sinh `flg_…` |
| `image_id` | chuỗi | — |
| `incident_id` | chuỗi | sự vụ chứa tin mang ảnh |
| `kind` | `ImageFlagKind` | — |
| `reason_vi` | chuỗi tiếng Việt có dấu, 1 … 300 ký tự | sinh từ mẫu cố định theo `kind`, kèm chi tiết |
| `origin` | `rules` hoặc `live` / `cached` | `rules` cho cờ tất định; `live` / `cached` cho cờ từ `repost_signs` của mô hình |
| `related_incident_id` | chuỗi hoặc rỗng | bắt buộc với `co_the_dang_lai` do trùng ảnh, và với `trung_anh_su_vu_khac` |
| `hamming` | số nguyên 0 … 64, hoặc rỗng | khoảng cách tới ảnh trùng |
| `created_at` | thời điểm có múi giờ | — |
| `status` | `FlagStatus` | mặc định `mo` |
| `conclusion` | `FlagConclusion` hoặc rỗng | có khi và chỉ khi `status` = `da_ket_luan` |
| `note` | chuỗi ≤ 500 ký tự, hoặc rỗng | đã che số điện thoại trước khi lưu |
| `reviewed_by` | chuỗi hoặc rỗng | bắt buộc khi `status` = `da_ket_luan` |
| `reviewed_role` | `Role` hoặc rỗng | chỉ `truc_xa` hoặc `chi_huy` |

Không có trường mức ưu tiên, điểm khẩn cấp, trạng thái sự vụ hay C (FR-016).

Thứ tự trong danh sách cờ mở: `dau_hieu_tinh_mang_trong_anh` đứng đầu, sau đó `co_the_dang_lai`,
`anh_chup_truoc_su_vu`, `khong_khop_loi_ke`, `anh_cung_tin_khong_khop`, `trung_anh_su_vu_khac`, `chua_mo_ta_duoc`,
`dinh_dang_khong_doc_duoc`, `anh_vuot_co`. Cùng loại thì cờ cũ trước.

Mẫu lý do:

| `kind` | `reason_vi` |
|---|---|
| `co_the_dang_lai` | "Có thể là ảnh đăng lại, cần người xem: trùng ảnh của sự vụ {mã} lúc {giờ}" hoặc "…: ảnh chụp màn hình, có chữ chèn" |
| `trung_anh_su_vu_khac` | "Ảnh trùng với sự vụ {mã} (trong 24 giờ), cần người xem" |
| `anh_chup_truoc_su_vu` | "Ảnh chụp trước thời điểm sự vụ, cần người xem: chụp {ngày}" |
| `khong_khop_loi_ke` | "Ảnh không khớp lời kể, cần người xem: {luật}" |
| `anh_cung_tin_khong_khop` | "Ảnh trong cùng tin không khớp nhau, cần người xem" |
| `dau_hieu_tinh_mang_trong_anh` | "Ảnh cho thấy dấu hiệu nguy hiểm tính mạng, cần người xem" |
| `chua_mo_ta_duoc` | "Chưa mô tả được ảnh, cần người xem: {lý do ngắn}" |
| `dinh_dang_khong_doc_duoc` | "Định dạng ảnh chưa đọc được, cần người xem" |
| `anh_vuot_co` | "Ảnh vượt cỡ cho phép, cần người xem" |

## 6. `EvidenceItem` loại `anh` (đã có, thuộc F01; `backend/src/cuunan/domain/models.py:148-161`)

| Trường | Giá trị F21 đặt |
|---|---|
| `type` | `anh` |
| `detail` | dựng tất định từ quan sát, không chép `scene_vi`: "Ảnh: nước {bậc}; thấy {n} người; trên mái: {có/không/không rõ}; thuyền: {…}; hư hại: {…}" |
| `source` | "ảnh kèm tin {msg_id}, mô tả bởi mô hình cục bộ {model_version} ({live/cached})" |
| `at` | `described_at` |
| `callback_result` | rỗng (validator hiện có buộc rỗng với loại khác `goi_lai`) |
| `weight` | 0 |

Mỗi `ImageObservation` sinh đúng một `EvidenceItem`. Ảnh trùng sha256 trong cùng sự vụ không sinh thêm.

## 7. Bản ghi nhật ký (`DecisionLogEntry`, đã có; `backend/src/cuunan/domain/models.py:319-332`)

| `action` | Khi nào | `actor_kind` | `payload` (chỉ các khóa này) |
|---|---|---|---|
| `IMAGE:RECEIVED` | ảnh được lưu | hệ thống | `image_id`, `msg_id`, `sha256`, `fingerprint_hex`, `mime`, `size_bytes`, `has_captured_at`, `has_geo` |
| `IMAGE:DESCRIBED` | quan sát hợp lệ được ghi | hệ thống | `image_id`, `evidence_id`, `water_level`, `people_visible`, `on_roof`, `boat_visible`, `structural_damage`, `repost_signs`, `scene_sha256`, `source`, `attempts` |
| `IMAGE:FLAG` | một cờ được tạo | hệ thống | `flag_id`, `image_id`, `kind`, `origin`, `related_incident_id`, `hamming`, `rule_id` |
| `IMAGE:FLAG_REVIEWED` | người ghi kết luận | người | `flag_id`, `conclusion`, `note_sha256`, `role` |

- `model_version` của bản ghi `IMAGE:DESCRIBED` là tên mô hình. `ruleset_version` giữ như các bản ghi khác.
- Không bản ghi nào chứa byte ảnh, `stored_ref`, `geo_ref`, tọa độ, `scene_vi` hay `note` nguyên văn.
- Lần thử lại không sinh bản ghi riêng; số lần thử nằm trong `attempts`.

## 8. Thay đổi ở hợp đồng hiện có

| Hợp đồng | Thay đổi | Người duyệt |
|---|---|---|
| `RawMessage.attachments` | chỉ chứa `image_id`; validator (mới): mỗi phần tử khớp `img_[0-9a-z]+` | chủ F01 |
| `EvidenceItem` | validator (mới): `type` = `anh` thì `weight` = 0 | chủ F01; trước khi duyệt, `service/images.py` tự kiểm |
| `MessageIn` (`backend/src/cuunan/api/schemas.py:13-18`) | thêm `images: list[ImageIn]`, tối đa 3 phần tử được mô tả, tối đa 10 phần tử được nhận | F05, F21 |
| `MessageIn.text` | hiện bắt buộc ≥ 3 ký tự; validator (mới): được rỗng khi có ít nhất một ảnh, khi đó cổng ghi "[Tin chỉ có ảnh]" | F05, F21 |
| `MessageOut` | thêm `image_ids` | F21 |
| `ImageIn` (mới) | `mime`, `data_b64` | — |
| `FlagReviewIn` (mới) | `conclusion` (`FlagConclusion`), `note` (chuỗi hoặc rỗng) | — |
| `Settings` (`backend/src/cuunan/config.py`) | `vision_url` (mặc định bằng `ollama_url`), `local_hosts`, `vision_model` (mặc định `gemma4:e4b`), `vision_timeout_s` (60), `vision_max_retries` (2), `media_dir`, `vision_cache`, `max_images_described` (3), `max_image_bytes` (10 MB) | — |
| `PiiVault` (`backend/src/cuunan/nlp/normalize.py:107-121`) | thêm `store_geo(lat, lon) -> "pii://geo/<hash>"` và `resolve_geo` | chủ F01, Vai A |

## 9. Lược đồ GĐ1 (`infra/db/schema.sql`)

- Bảng `media` có sẵn (dòng 188-196): thêm cột `phash BIGINT`, `captured_at TIMESTAMPTZ`, `geo_ref TEXT`, `position
  SMALLINT`; chỉ mục trên `sha256`.
- Bảng `image_observation` (mới): khóa `media_id`, `evidence_id`, các trường của mục 4.
- Bảng `image_flag` (mới): các trường của mục 5; chỉ mục `(status, kind, created_at)`.
- Kiểu `evidence_type` đã có `anh` (dòng 36-38), không đổi.

## 10. Chuyển trạng thái

F21 không thêm, không bỏ, không gọi chuyển trạng thái nào. Tin kèm ảnh đi qua đúng các chuyển của luồng tiếp nhận văn
bản (`backend/src/cuunan/domain/state_machine.py:19-36`).
