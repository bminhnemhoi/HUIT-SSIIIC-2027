# Mô hình dữ liệu (Phase 1): F13 — Duyệt, sửa và ghi đè của con người

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Nghiên cứu**: [research.md](./research.md)

F13 không thêm hợp đồng ở GĐ0. Phần dưới mô tả các lệnh của người đã có, quy tắc dùng chung, và các hợp đồng mới ở
GĐ1. Mọi hợp đồng mới kế thừa `Strict` (cấm trường lạ) như các hợp đồng trong `backend/src/cuunan/domain/models.py`.

## 1. Lệnh của người (GĐ0, đã có)

| Lệnh | Hàm | Tác nhân | Kiểm trước khi đổi | Bản ghi nhật ký sinh ra |
|---|---|---|---|---|
| Đổi mức | `CommandCenter.set_priority` | người có vai trò | mức thuộc P1, P2, P3; POL-001 khi hạ từ P1; (T018) lý do không rỗng sau khi cắt khoảng trắng, mức khác mức hiện tại | `PRIORITY_OVERRIDE` {from, to, reason, role} |
| Duyệt: giữ mức hoặc chọn mức | `CommandCenter.review` → `apply_review` | người | sự vụ ở `REVIEW` và trong hàng chờ; mức khác `CHO_NGUOI_DUYET`; POL-001; (T018) lý do không rỗng | `PRIORITY_OVERRIDE`, rồi `STATE:REVIEW->TRIAGED` |
| Duyệt: bác bỏ | `CommandCenter.review` → `apply_review` | người | sự vụ ở `REVIEW`; POL-005; I6 ở `transition()`; (T018) lý do không rỗng | `STATE:REVIEW->REJECTED` {reason, role} |
| Ghi gọi lại | `CommandCenter.record_callback` | người | không | `CALLBACK` {result, note}, rồi các `STATE:*` tùy kết quả |
| Ghim vị trí | `CommandCenter.set_location` | người | khung Việt Nam ở lược đồ; vùng hoạt động (F01) | `SET_LOCATION` (F02 bỏ tọa độ thô), rồi `STATE:NEED_INFO->NORMALISED` … nếu đang thiếu vị trí |

Kết quả gọi lại và tác dụng (`backend/src/cuunan/service/center.py:544-562`):

| Kết quả | Trạng thái trước | Đường đi | Ghi chú |
|---|---|---|---|
| `xac_nhan` (còn nguy hiểm) | `UNCONFIRMED` / `STALE` | → `CONFIRMED` / → `TRIAGED` | I2: chỉ kết quả này mở được `CONFIRMED` |
| `da_an_toan` | `UNCONFIRMED`, `TRIAGED`, `REVIEW`, `STALE` | … → `STALE` → `RESOLVED` | gửi mẫu `XAC_NHAN_AN_TOAN`; rời hàng chờ duyệt |
| `chua_lien_lac_duoc` | bất kỳ | không đổi | bằng chứng trung tính, không giảm mức (AC-F13-14) |
| `sai_thong_tin` | `TRIAGED` | → `REVIEW` | vào hàng chờ duyệt để người bác bỏ (AC-F13-12) |

## 2. Quy tắc lý do (dùng chung mọi lệnh)

- Bắt buộc với đổi mức, duyệt, bác bỏ; GĐ1 thêm dừng, bật lại, trả về hàng chờ xã, sửa trường, tách, gộp.
- Lược đồ đòi 3–500 ký tự (tính cả khoảng trắng); lớp dịch vụ (T018) đòi lý do không rỗng sau khi cắt khoảng trắng,
  đúng như FR-008 của spec.
- Không dùng để phân loại tự động; không gửi tới mô hình; số điện thoại bị che trước khi ghi nhật ký (F02).

## 3. `TriageDecision` khi người quyết (đã có)

| Trường | Giá trị khi người quyết | Ghi chú |
|---|---|---|
| `category` | P1, P2 hoặc P3 do người chọn | không bao giờ `CHO_NGUOI_DUYET` |
| `decided_by` | `human` | validator đòi `override_reason` |
| `override_reason` | lý do của người | |
| `rationale_vi` | "P2 do <mã người> quyết: <lý do>. (Hệ thống đề xuất P1.)" + lý do cũ | hiển thị "do người quyết" |
| `rule_hits` | tập luật lúc người quyết, không làm mới khi giữ quyết định của người | GĐ1 dùng để biết dấu hiệu tính mạng mới (research.md R4) |

## 4. Hợp đồng mới ở GĐ1

### `BlindAssessment` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | chuỗi | sự vụ thuộc tập "có thể là P1" |
| `actor_id`, `role` | chuỗi, `Role` | `truc_xa` hoặc `chi_huy` |
| `independent` | `Priority` | P1, P2 hoặc P3 |
| `system_proposal` | `Priority` hoặc rỗng | điền khi đề xuất được hiện ra cho người đó |
| `final` | `Priority` hoặc rỗng | điền khi người giữ mức của mình hoặc theo đề xuất |
| `at` | thời điểm | theo đồng hồ chung của nhật ký (F02) |

Validator: `system_proposal` không được điền trước `independent`; nếu `final` thấp hơn P1 mà `system_proposal` là P1
thì phải có lý do (đi qua POL-001). Bản ghi nhật ký: `BLIND_ASSESSMENT` {independent}, rồi `BLIND_REVEAL`
{system_proposal, final, agree}.

Thống kê bất đồng (chỉ tổng hợp): số ca n, số ca khớp, tỷ lệ bất đồng, số ca người thấp hơn máy và cao hơn máy. Không
có cột theo từng cán bộ.

### `AutomationSwitch` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `state` | `DANG_CHAY` hoặc `DA_DUNG` | |
| `changed_by`, `role` | chuỗi, `Role` | dừng: `truc_xa` hoặc `chi_huy`; bật lại: chỉ `chi_huy` |
| `reason` | chuỗi | quy tắc lý do |
| `since` | thời điểm | |

Bản ghi nhật ký: `AUTOMATION_STOP`, `AUTOMATION_RESUME`. Lệnh dừng khi đã dừng (hoặc bật khi đang chạy) không đổi gì
và không ghi bản ghi.

### `OverrideLabel` (mới)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kind` | `DOI_MUC`, `BAC_BO`, `SUA_TRUONG`, `TACH`, `GOP` | `DOI_MUC` chỉ khi mức thật sự đổi; duyệt giữ nguyên mức không ra nhãn (24/12/2026) |
| `incident_id`, `ledger_seq` | chuỗi, số | trỏ về bản ghi nhật ký gốc |
| `system_value`, `human_value` | chuỗi | `system_value` là giá trị của hệ thống, kể cả khi người sửa lần thứ hai; người đưa về đúng giá trị đó thì không ra nhãn (24/12/2026) |
| `reason_masked` | chuỗi | đã che; không chứa chuỗi có dáng số điện thoại |
| `actor_id` | chuỗi | mã, không họ tên |
| `rules_version`, `model_version` | chuỗi | |
| `status` | `NHAN_VAN_HANH_CHUA_RA` | bộ đánh giá từ chối nạp vào tập đóng băng |

[GĐ2+] F37 mở rộng `OverrideLabel` bằng các trường tùy chọn `field`, `source`, `node_id`, `origin_at`, `release_id`,
`legal_basis`, `allowed_purposes`, `batch_id` và hai loại `KET_QUA_GOI_LAI`, `KET_QUA_THUC_DIA` (F37 research.md R-05,
data-model.md mục 2.1, nhánh `spec/F37-governed-learning-loop`). Trạng thái đầu giữ `NHAN_VAN_HANH_CHUA_RA`. Kiểm thử
GĐ1 của F13 không đổi. Từ 24/12/2026 mã đã có `label_id`, `field`, `source`, `origin_at`, `legal_basis`,
`allowed_purposes` và hai loại kết quả; `node_id`, `release_id`, `batch_id` chờ nút biên và bản phát hành (F37 T021).

### Trường mới của sự vụ (GĐ1)

| Trường | Ý nghĩa |
|---|---|
| `merged_into` | mã sự vụ đích khi bị người gộp; mọi chỗ đọc sự vụ mở bỏ qua sự vụ này |
| `split_from` | mã sự vụ gốc khi được người tách; bước gộp trùng không ghép lại cặp này |

Bản ghi nhật ký mới: `EDIT_FIELDS` {field, from, to, reason}. Tách và gộp dùng `SPLIT` và `MANUAL_MERGE` của F09, trường theo
`specs/002-decision-ledger/data-model.md` mục 3; `MERGE` là bước gộp tự động của hệ thống, không phải việc của người. Bộ xuất nhãn đọc
hai bản ghi này từ mã đang chạy (sửa ngày 17/12/2026: trước đó nó đọc tên trường của bản thiết kế nên bỏ sót mọi lần tách và gộp).

## 5. Tập "ca có thể là P1" (GĐ1)

Sự vụ thuộc tập này khi có ít nhất một điều kiện: có luật `R_TINH_MANG_*` kích hoạt (kể cả khi chỉ từ tin chia sẻ
lại); nguy hiểm thuộc mắc kẹt, sạt lở hoặc cấp cứu y tế; mức là `CHO_NGUOI_DUYET`. Tập này không suy ra từ mức cuối.
