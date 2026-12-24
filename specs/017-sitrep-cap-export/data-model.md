# Mô hình dữ liệu (Data Model): F17 — Báo cáo tình hình và xuất CAP 1.2

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Mọi hợp đồng mới là Pydantic v2 strict (`extra="forbid"`), thời gian có múi giờ, thêm vào
`backend/src/cuunan/domain/models.py` (F01 kiểm kê tên hợp đồng, F01-T043).

## 1. Bảng số `SitRepNumbers`

Giữ đúng các khóa mà `sitrep_numbers` trả hôm nay (`backend/src/cuunan/reports/sitrep.py:19-51`) để màn báo cáo không
đổi. "Đang mở" là mọi trạng thái trừ `RESOLVED`, `REJECTED`. Sự vụ đã gộp tay vào sự vụ khác (`merged_into`, F09) không
được đếm ở khóa nào: tin của nó đã nằm ở sự vụ giữ lại.

| Khóa | Định nghĩa (truy vấn kho) | Ghi chú |
|---|---|---|
| `at` | thời điểm tạo | |
| `incidents_total` | số sự vụ | |
| `incidents_open` | số sự vụ đang mở | |
| `resolved`, `rejected` | số sự vụ ở `RESOLVED`, `REJECTED` | |
| `reports_total` | tổng số tin gộp vào các sự vụ | |
| `by_priority` | đếm theo mức của sự vụ đang mở có kết quả xếp mức | |
| `by_state` | đếm theo trạng thái, mọi sự vụ | |
| `by_commune` | đếm sự vụ đang mở theo tên xã mới; không có xã thì "Chưa rõ vị trí" | |
| `people_waiting_known` | tổng `people_count` của sự vụ đang mở chưa ở `ASSIGNED`, `EN_ROUTE` | Chỉ sự vụ có ghi số người |
| `vulnerable` | đếm nhóm dễ tổn thương trên sự vụ đang mở | |
| `p1_unassigned` | P1 đang mở không ở `ASSIGNED`, `EN_ROUTE` | GĐ1 (T005): tính cả `ESCALATED`; GĐ0 loại `ESCALATED` |
| `p1_escalated` | P1 ở `ESCALATED` | Mới ở GĐ1, là một phần của `p1_unassigned` |
| `oldest_p1_wait_min` | số phút lâu nhất từ tin đầu của P1 chưa có đội, làm tròn | 0 khi không có |
| `need_location` | số sự vụ ở `NEED_INFO` | |
| `escalated` | số sự vụ ở `ESCALATED`, mọi mức | |
| `teams_total`, `teams_busy` | số đội; số đội `dang_lam_nhiem_vu` | |

Kiểm thử T001 đếm lại từng khóa bằng phép đếm viết riêng trong kiểm thử theo bảng này.

## 2. `SitRep` (mới, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `report_id` | `str` | Duy nhất |
| `created_at` | `datetime` | |
| `created_by` | `str` | Mã người tạo nháp |
| `numbers` | `SitRepNumbers` | |
| `text_vi` | `str` | |
| `text_source` | `Literal["mau", "mo_hinh"]` | `mo_hinh` chỉ khi mọi số trong văn có trong `numbers` (validator, R7) |
| `template_id` | `str` | Mã tệp mẫu đã dùng |
| `mode` | `Literal["ONLINE", "DEGRADED", "OFFLINE"]` | Từ F19 |
| `scenario_source` | `str \| None` | Tên kịch bản khi đang phát lại (F04) |
| `communes` (24/12) | `list[str] \| None` | Mã các xã được đếm (F26 data-model mục 8); `None` là cả trạm chỉ huy. Không vào dấu vết: tiêu đề và bản CAP đã ghi tên xã, và bản lưu trước đó vẫn nạp được |
| `ledger_anchor` | `{seq: int, hash: str} \| None` | Neo của F02 lúc tạo; `None` khi nhật ký rỗng |
| `anchor_taken_at` | `datetime \| None` | Bắt buộc khi có neo |
| `cap` | `CAPAlert` | Dựng cùng thời điểm |
| `fingerprint` | `str` | SHA-256 của JSON chuẩn hóa mọi trường trên trừ `fingerprint` |
| `status` | `Literal["nhap", "da_duyet"]` | |
| `approval` | `ReportApproval \| None` | Bắt buộc khi `da_duyet` |

Bất biến: một `SitRep` không sửa được sau khi tạo; số liệu mới thì tạo nháp mới.

## 3. `CAPAlert` (mới, GĐ1) và `ReportApproval`

`CAPAlert`:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `identifier` | `str` | Tiền tố cấu hình + thời điểm; không khoảng trắng, không dấu phẩy, không `<` `&` (CAP 1.2) |
| `sender` | `str` | Từ `cap_sender`; validator cấm `example.com` và mọi tên miền mẫu |
| `sent` | `datetime` | Có múi giờ |
| `status` | `Literal["Actual", "Exercise", "Test"]` | `Actual` chỉ theo R5 |
| `msg_type` | `Literal["Alert", "Update"]` | `Update` thì bắt buộc `references` |
| `references` | `list[str]` | Mỗi phần tử "sender,identifier,sent" của bản trước |
| `area_count` | `int` | Số vùng |
| `xml` | `str` | Tệp đã dựng |

`ReportApproval`:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `approval_id` | `str` | Duy nhất |
| `report_id` | `str` | |
| `fingerprint` | `str` | Phải bằng `SitRep.fingerprint` lúc duyệt |
| `approver_id` | `str` | Vai `chi_huy` |
| `approved_at` | `datetime` | |

## 4. Vùng CAP

| Phần tử | Giá trị |
|---|---|
| `areaDesc` | "P1 · tên xã · N người · sự vụ inc-…" (`reports/cap.py`); không tên người, không nguyên văn tin. Không có mã phiếu: mã này mở được `GET /api/tickets/{code}` và nút trả lời của người dân, nên không rời hệ thống (việc nhờ của F36, data-model mục 7) |
| `circle` | "lat,lon r", `r` = `uncertainty_m(location) / 1000` km (F08-T016), 5 chữ số thập phân cho tọa độ |
| `polygon` (GĐ1) | 33 cặp "lat,lon" (32 đỉnh, đỉnh đầu lặp ở cuối), đa giác đều ngoại tiếp vòng tròn: bán kính đỉnh = `r / cos(π/32)`; tính trên mặt phẳng tiếp xúc, đổi km sang độ theo vĩ độ |

Sự vụ không có tọa độ: không có `area` (trường hợp biên 1); vẫn đếm trong sitrep.

## 5. Bản ghi nhật ký (F02)

| Hành động | Tác nhân | Payload | Khi nào |
|---|---|---|---|
| `REPORT:NHAP` (GĐ1) | người tạo | `report_id`, `fingerprint`, `ledger_anchor` | tạo nháp |
| `REPORT:DUYET` (GĐ1) | `chi_huy` | `report_id`, `approval_id`, `fingerprint` | duyệt |
| `REPORT:SITREP` (GĐ1) | người xuất | `report_id`, `approval_id`, `audience` | xuất sitrep ra ngoài |
| `REPORT:XUAT_CAP` (F18-T024 ở GĐ0; GĐ1 thêm trường) | người xuất | `identifier`, `status`, số vùng; GĐ1 thêm `report_id`, `approval_id`, `msg_type` | xuất CAP |
| `POLICY:HOI_NGUOI` | người gọi | theo F18 | xuất khi chưa duyệt hoặc lệch dấu vết |
| `AUTH:TU_CHOI` | người gọi | theo F26 | vai không được duyệt |

Không bản ghi nào chứa văn sitrep hay tệp CAP; chỉ mã và dấu vết.

## 6. Khóa cấu hình mới (`backend/src/cuunan/config.py`, GĐ1)

| Khóa | Mặc định | Ghi chú |
|---|---|---|
| `cap_sender` | `ban-truc.dien-tap` | Bắt buộc đặt khác mặc định khi `cap_status = Actual` |
| `cap_identifier_prefix` | `cuunan` | |
| `sitrep_template` | `data/reference/sitrep_template.json` | R6 |
| `sitrep_rewrite_enabled` | `False` | Bật thì chỉ chạy ở ONLINE, DEGRADED |
