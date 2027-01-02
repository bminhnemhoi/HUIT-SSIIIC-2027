# Mô hình dữ liệu (Data Model): F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi hợp đồng là model Pydantic v2 `Strict` (`extra="forbid"`) trong `backend/src/cuunan/domain/models.py`, trừ `LlmFields`
(`backend/src/cuunan/extraction/llm.py`) và `ExtractionOutcome` (`backend/src/cuunan/extraction/service.py`). Trường đánh dấu
"(mới)" chưa có ở commit `f79e2cc`.

## 1. `RawMessage` (vào, của F01 và F05)

| Trường | Kiểu | Ràng buộc | F07 dùng thế nào |
|---|---|---|---|
| `msg_id` | str | duy nhất | `report_id` của phiếu; khóa bản ghi `EXTRACT` |
| `channel` | `Channel` | enum | chép sang phiếu |
| `received_at` | datetime | có múi giờ | chép sang phiếu |
| `text` | str | 1–4000 ký tự; số điện thoại đã thay bằng `[SĐT]` | đầu vào duy nhất của mô hình và bộ quy tắc; một phần của khóa bộ đệm |
| `contact_ref` | str hoặc None | khóa tới kho dữ liệu cá nhân | chép sang phiếu; không bao giờ gửi cho mô hình |

## 2. `LlmFields` (lược đồ mô hình điền)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `reporter_is_victim` | bool hoặc None | người báo là nạn nhân hay người thân |
| `people_count` | int hoặc None | ngoài 1–500 thì bị bỏ |
| `vulnerable` | list[`Vulnerable`] | hợp với quy tắc |
| `hazards` | list[`Hazard`] | hợp với nguy hiểm tính mạng của quy tắc |
| `water_trend` | `WaterTrend` | GĐ0: không nhẹ hơn của quy tắc |
| `says_already_safe` | bool | GĐ0: chỉ giữ khi quy tắc cũng thấy |
| `contact_lost` | bool | OR với quy tắc |
| `is_reshare` | bool | GĐ0: chỉ giữ khi quy tắc cũng thấy |
| `address_text` | str hoặc None | chép nguyên văn; GĐ1 phải có căn cứ trong tin |
| `confidence` | float 0..1 | dùng cho chuyển mô hình lớn; không dùng để tin mô hình hơn quy tắc |

Không có và KHÔNG ĐƯỢC thêm: mức ưu tiên, đội, hành động, nội dung gửi người dân (FR-007). `extra="forbid"` làm đầu ra có
trường thừa bị từ chối.

## 3. `ExtractedRequest` (ra)

Đã có ở `backend/src/cuunan/domain/models.py:112-145`. Validator: số người 1–500; ít nhất một nguy hiểm; thiếu vị trí hay
liên lạc thì ghi `missing_fields`; nạn nhân không thể vừa mắc kẹt vừa "đã an toàn". `source` ∈ {`live`, `cached`, `rules`};
`model_version` là mã mô hình hoặc `RULES_VERSION`. F07 không thêm trường vào hợp đồng này ở GĐ0; nguồn gốc từng trường
(GĐ1) đi kèm qua `ExtractionOutcome` và nhật ký để không đổi hợp đồng chung.

## 4. `ExtractionOutcome` (kết quả nội bộ của `extract`)

| Trường | Kiểu | Giai đoạn | Ghi chú |
|---|---|---|---|
| `request` | `ExtractedRequest` | đã có | luôn hợp lệ |
| `llm_error` | str hoặc None | đã có | lý do rơi về quy tắc |
| `escalated` | bool | đã có | đã chuyển lên mô hình lớn |
| `disagreements` (mới) | list[str] | GĐ0 | tên trường mà giá trị mô hình bị thay bằng giá trị quy tắc, ví dụ `says_already_safe`, `water_trend` |
| `attempts` (mới) | int | GĐ1, đã cài (T041) | số lần gọi mô hình (1 + số lần thử lại, tối đa 3; thêm 1 khi chuyển lên mô hình lớn); 0 khi không gọi |
| `needs_review` (mới) | bool (thuộc tính) | GĐ1, đã cài (T041) | tín hiệu "cần người xem" cho supervisor (phương án C) |
| `review_reason` (mới) | mã lý do hoặc None | GĐ1, đã cài (T041) | `sai_cau_truc`, `sai_nghia`, `het_thoi_gian`, `loi_mo_hinh`; câu tiếng Việt do F03 dựng (`service/needs_review.py`) |
| `rejected` (mới) | tuple[(lượt, mã)] | GĐ1, đã cài (T041) | các lượt bị validator loại, mỗi lượt một bản ghi `EXTRACT:LOAI` |
| `provenance` (mới) | dict[str, `origin`] | GĐ1, đã cài (T044) | tên trường → nguồn, cho tám trường mà cả quy tắc lẫn mô hình đều đọc (`reporter_is_victim`, `people_count`, `vulnerable`, `hazards`, `water_trend`, `says_already_safe`, `contact_lost`, `is_reshare`); vị trí do công cụ giải, không có nguồn "mô hình" |
| `model_only` (mới) | tuple[str] | GĐ1, đã cài (T044) | các giá trị `trường:giá trị` (ví dụ `vulnerable:tre_so_sinh`) chỉ do mô hình mà tin không có từ nào làm căn cứ |
| `address_hint_dropped` (mới) | bool | GĐ1, đã cài (T046) | đoạn địa chỉ của mô hình bị bỏ vì có tên riêng không nằm trong tin |

## 5. `FieldProvenance` (mới, GĐ1)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `field` | str | tên trường của `ExtractedRequest` |
| `origin` | enum `quy_tac`, `mo_hinh`, `ca_hai` | nguồn của giá trị cuối |
| `model_only` | bool | true khi giá trị chỉ do mô hình và không có căn cứ trong tin (AC-F07-21) |

"Có căn cứ" (`extraction/grounding.py`): mỗi nhóm dễ tổn thương, mối nguy, xu hướng nước và cờ mất liên lạc có một bộ từ
rộng hơn bộ từ của luật (cả tiếng Anh, từ phương ngữ). Tin không có từ nào trong đó thì giá trị bị đánh dấu. Giá trị vẫn nằm
trong phiếu, nhưng bộ chấm không cho nó một mình dựng P1: sự vụ chờ người duyệt với mã `R_CHI_DO_MO_HINH`
(`specs/011-triage-scoring/data-model.md` mục 4 và 5). Giá trị người trực tự đặt thì tính như thường.

Quyết định 17/12/2026 của Vai A: giữ cách này (sự vụ chờ người), không đổi sang cách bỏ hẳn giá trị chỉ do mô hình. Đo bằng
`qwen3:1.7b` trên S3 (tập phát triển): cách này để 60/120 tin chờ người và 1 tin P1 theo nhãn rơi khỏi P1; cách bỏ hẳn chỉ
để 18/120 tin chờ nhưng 10 tin P1 rơi xuống P2 hoặc P3. Số tin chờ sẽ giảm khi đổi sang mô hình tốt hơn.

Vì sao cần (đo 17/12/2026, kịch bản phát triển và hiệu chuẩn, nhãn chưa ai rà, `kham-pha`, không phải kết quả): `qwen3:1.7b`
nêu "trẻ sơ sinh" cho 76/77 tin S1 và 120/120 tin S3, trong khi nhãn có 5 và 10 tin. Trong số luật không thấy (72 và 112 lần),
bộ từ căn cứ đánh dấu 67 và 106 lần, không lần nào trúng nhãn đúng; 4 lần sai ở mỗi kịch bản còn lọt. Bộ từ được chỉnh trên
chính hai kịch bản này nên con số lạc quan.

Cập nhật 24/12 (Claude, Minh chưa rà), cho F18 T062: số người cũng cần căn cứ. Luật không đếm được ai và tin không có con số
nào đếm người (số nhà, số thôn, tuổi, giờ, mét không tính; "vợ chồng", "mẹ con" thì tính) thì số do mô hình nói ra được đánh dấu
`people_count:<n>`. Số 1 không đánh dấu vì người gửi tự nhắn đã là một người. Sự vụ không có luật tính mạng thì chờ người duyệt
với mã `R_CHI_DO_MO_HINH` và số đó không vào điểm U. Sự vụ đã là P1 thì mức và U không đổi, lý do chỉ thêm câu nhắc hỏi lại số
người khi gọi. Người trực sửa số người thì hết chờ. "Trẻ sơ sinh" và "nước đang lên" chỉ do mô hình nêu trên tin không có luật
tính mạng vẫn chỉ được đánh dấu như trước, chưa chuyển cho người. Chưa đo lại với mô hình thật: mới kiểm bằng mô hình giả
(`backend/tests/test_extraction_service.py`).

Quyết định chủ F07 ngày 30/12/2026 (Luân, F18 T062, `mcda-v9`): đóng nốt khoảng hở này — mọi giá trị chỉ do mô hình nói ra không
có căn cứ còn nằm trên sự vụ không có luật tính mạng (gồm nhóm dễ tổn thương như "trẻ sơ sinh", mối nguy, "nước đang lên",
"mất liên lạc" và số người) đều chuyển sang chờ người duyệt với mã `R_CHI_DO_MO_HINH` và không được tính vào điểm U, kể cả trên
tin báo đã an toàn hoặc chỉ xin nhu yếu phẩm. Sự vụ đã có luật tính mạng từ quy tắc vẫn giữ P1 ngay lập tức. Khi người trực sửa
hoặc xác nhận trường đó thì hết chờ. Đo trên S1 (tập phát triển): đường chỉ quy tắc không đổi; đường bộ đệm `qwen3:1.7b` đưa
4 sự vụ P2/P3 từng giữ "trẻ sơ sinh" bịa về hàng chờ duyệt (số ca P2/P3 mang giá trị bịa không qua người: 4 → 0; `abstained_rate`
0,364 → 0,416; `p1_recall` giữ 1,0). Kiểm thử đỏ trước ở `backend/tests/test_extraction_service.py`.

## 6. Bản ghi bộ đệm (mới về định dạng; tệp đã có)

Khóa: sha256 hex của `provider|model|PROMPT_VERSION|fingerprint|text` (thêm `fingerprint` ở T007). Giá trị: `{"model": str,
"fields": LlmFields}`. Chi tiết ở `contracts/cache-format.md`.

## 7. Payload bản ghi `EXTRACT` trong nhật ký

| Khóa | Đã có | Thêm |
|---|---|---|
| `msg_id`, `source`, `confidence`, `missing`, `llm_error`, `escalated` | có (`backend/src/cuunan/service/center.py:257-271`) | — |
| `disagreements` | — | GĐ0 (T018) |
| `attempts`, `needs_review` | có | GĐ1 (T041) |
| `provenance` (chỉ tên trường và nguồn), `model_only` (chỉ mã giá trị) | có | GĐ1 (T044) |
| `address_hint_dropped` | có | GĐ1 (T046) |

Không bao giờ có văn bản tin, đoạn địa chỉ hay số điện thoại trong payload.

## 8. Chuyển trạng thái

F07 không chuyển trạng thái. Supervisor (F03) dùng kết quả: phiếu hợp lệ → `RECEIVED → NORMALISED`; thiếu vị trí →
`NORMALISED → NEED_INFO`; `needs_review` (GĐ1) với sự vụ chưa P1 → `TRIAGED → REVIEW`.
