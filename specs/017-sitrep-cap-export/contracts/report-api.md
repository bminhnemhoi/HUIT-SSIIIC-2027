# Hợp đồng: API báo cáo tình hình và xuất CAP 1.2

**Chủ spec**: Hiếu Yuto (theo #13 mục 10) | **Spec**: [../spec.md](../spec.md) | **Mô hình**: [../data-model.md](../data-model.md)

Danh tính: GĐ0 theo hai tiêu đề demo (`backend/src/cuunan/api/deps.py:27-37`); GĐ1 theo phiên đăng nhập của F26. Mọi điểm
vào dưới đây có dòng trong bảng quyền của F26 (T033). Thông báo lỗi tiếng Việt có dấu.

## 0. Điểm vào đã có

| Điểm vào | GĐ0 | GĐ1 |
|---|---|---|
| `GET /api/reports/sitrep` | Giữ nguyên: bản xem nội bộ, không danh tính (F18-T024 ghi "báo cáo nhanh xem trên bàn trực vẫn không cần danh tính") | Đòi danh tính theo F26; vẫn là bản xem, không phải bản xuất |
| `GET /api/reports/cap.xml` | F18-T024: đòi danh tính, POL-006, chỉ `chi_huy`, ghi `REPORT:XUAT_CAP` | Thành lối tắt của mục 4 với `format=cap` cho bản đã duyệt mới nhất; chưa có bản nào được duyệt thì POL-006 trả `HOI_NGUOI` (403), không xuất bản chưa duyệt |

Từ 24/12, ở chế độ đăng nhập mọi điểm vào dưới đây theo xã của tài khoản (F26 data-model mục 8): số và vùng CAP chỉ của
các xã đó; báo cáo có xã khác thì 403 "Báo cáo này không thuộc xã bạn phụ trách".

Từ 24/12, văn báo cáo lập từ dữ liệu tổng hợp hoặc lúc đang phát lại kịch bản có dòng đầu "DIỄN TẬP: không phải tình hình
thật" ở bản xem, bản nháp và bản xuất (FR-016). Mẫu riêng hay văn viết lại không bỏ được dòng này.

## 1. `POST /api/reports/drafts` (GĐ1)

Tạo `SitRep` ở trạng thái `nhap` từ kho tại thời điểm gọi; ghi `REPORT:NHAP`.

| Mã | Khi nào |
|---|---|
| 201 | `truc_xa`, `chi_huy`, `quan_tri`; thân là `SitRep` (có `fingerprint`, `cap.xml`) |
| 403 | `doi_truong`; ghi `AUTH:TU_CHOI` |

## 2. `GET /api/reports/{report_id}` (GĐ1)

Trả `SitRep`; giao diện ghi "nháp nội bộ" hoặc "đã duyệt" theo `status`.

## 3. `POST /api/reports/{report_id}/approve` (GĐ1)

Thân: `{"fingerprint": "<dấu vết người duyệt đang thấy>"}`.

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | `chi_huy`, dấu vết khớp, bản đang `nhap` | `ReportApproval`; ghi `REPORT:DUYET` |
| 403 | vai khác | "Chỉ người chỉ huy được duyệt báo cáo gửi ra ngoài."; ghi `AUTH:TU_CHOI` |
| 409 | dấu vết không khớp | `REPORT:DAU_VET_LECH`, "Nội dung đã khác bản bạn đang xem. Tải lại rồi duyệt." |
| 409 | bản đã duyệt | `REPORT:DA_DUYET`, "Bản này đã được duyệt lúc {giờ:phút} bởi {mã người}."; không ghi bản ghi mới |

## 4. `GET /api/reports/{report_id}/export?format=sitrep|cap&audience=ben_ngoai` (GĐ1)

Gọi cổng chính sách với `XUAT_BAO_CAO`, payload `audience`, `format`, `approval_id`, `fingerprint`.

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | POL-006 `CHO_PHEP` | `format=sitrep`: `text/plain; charset=utf-8` là `text_vi` đã duyệt; `format=cap`: `application/xml` là `cap.xml` đã duyệt. Ghi `REPORT:SITREP` hoặc `REPORT:XUAT_CAP` |
| 403 | POL-006 `HOI_NGUOI` (chưa duyệt, lệch dấu vết, không phải `chi_huy`) | như hợp đồng 403 của F18 (`detail`, `rules`); không có tệp; nhật ký có `POLICY:HOI_NGUOI` |

"Ra ngoài" nghĩa là mọi `audience` khác `noi_bo`; `ben_ngoai` ở tiêu đề chỉ là một giá trị ví dụ, điều kiện của POL-006 không so bằng nó (điểm xuất CAP hiện gửi `cap_tren`).

`audience=noi_bo` trả cùng nội dung với nhãn "nháp nội bộ" trong tên tệp, không cần duyệt (POL-006 nhánh nội bộ).

## 5. `GET /api/reports/{report_id}/anchor-check` (GĐ1)

Trả `{"result": "ok" | "missing" | "mismatch", "anchor": {"seq": N, "hash": "…"}, "first_bad_seq": int | null,
"message_vi": "…"}`. `result` lấy từ `check_anchor` của F02; `first_bad_seq` lấy từ kiểm chứng chuỗi
(`Ledger.verify`). Ví dụ `message_vi`: "Nhật ký không khớp neo #318; bản ghi đầu tiên bị sửa: #205."

Quyền: `truc_xa`, `chi_huy`, `quan_tri`.
