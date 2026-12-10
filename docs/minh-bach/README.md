# Gói minh bạch và tuân thủ: mục lục

Trang này liệt kê các hồ sơ chứng minh [Tên dự án] làm đúng điều nó nói, ở dạng người ngoài đội kiểm được. Spec đầy đủ
là F28 (`specs/028-transparency-pack/`, bản nháp ở PR #20). F28 thuộc GĐ1 (Chung kết 08/01/2027). Ở GĐ0 (Vòng Loại
12/12/2026) chỉ có ba phần dưới đây.

Đối chiếu ngày 11/12/2026 trên `feat/khung-du-an` (`c4fa129`, sau PR #54, #61, #60). Bảng chỉ ghi "Đã có" khi tệp có
thật trong repo.

## Đã có

| Hồ sơ | Tệp | Kiểm thế nào | Giới hạn hiện tại |
|---|---|---|---|
| Khai báo sử dụng AI và phụ thuộc | `docs/KHAI-BAO-SU-DUNG-AI.md` | Đọc tay. Mỗi dòng có cột ngày, công cụ, phần việc, người rà; nhiều dòng còn chờ điền người rà, dòng PR #50 chưa khai công cụ. Số ca kiểm thử ghi kèm commit đã đếm hoặc đã chạy | Bảng phụ thuộc viết tay, gộp theo nhóm, chưa đủ mọi gói bắc cầu. Chưa có kiểm thử đối chiếu khai báo với mã (F28 T001) |
| Bộ kiểm giấy phép phụ thuộc | `tools/check_licenses.py`, kiểm thử `backend/tests/test_check_licenses.py`; job "giấy phép phụ thuộc (ADR-0007)" trong `.github/workflows/ci.yml` | CI chạy trên mọi pull request và mỗi lần đẩy lên `main`. Ở `d2cbf13` và `3adb8fe` (PR #61): 64 gói Python 0 bị cấm, 2 cần xem (MPL-2.0: certifi, tqdm); 339 gói Node 0 bị cấm | Chỉ xét phụ thuộc sản phẩm. Nhóm tùy chọn (`--extra cloud`) và ảnh Docker chưa được kiểm tự động |
| Datasheet của kịch bản S1 | `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` | Đọc tay; `data/tools/check_scenario.py` soát kịch bản | Chỉ có cho S1. Dữ liệu tham chiếu (`data/reference/`) và bộ ca `eval/` chưa có datasheet |

Tài liệu liên quan đã có, không thuộc gói nhưng gói sẽ trích: chính sách giấy phép (`docs/adr/0007-chinh-sach-giay-phep.md`),
sổ luật chính sách (`docs/POLICY.md`), quyết định về nhật ký chuỗi băm (`docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md`).

## Để GĐ1

Chưa có tệp nào cho các phần dưới đây. Không trình bày chúng như đã làm.

| Hồ sơ | Spec | Ghi chú |
|---|---|---|
| Bảng phụ thuộc đủ mọi gói, kèm mã SPDX, sinh từ hai tệp khóa | F28 | Chia ba nhóm: sản phẩm, tùy chọn, phát triển |
| Kiểm thử đối chiếu khai báo AI với mã (`backend/tests/test_khai_bao.py`) | F28 T001 | Việc GĐ0 chưa làm; chuyển GĐ1 nếu không kịp trước giờ đóng băng |
| Thẻ mô hình | F28 | Mọi con số phải có nguồn đo. Mô hình đang dùng ghi tạm ở mục 4.1 của khai báo AI |
| Datasheet cho dữ liệu tham chiếu và bộ ca đánh giá | F28, F24 | |
| Bản nháp đánh giá tác động xử lý dữ liệu cá nhân (DPIA) | F28 | |
| Bản nháp hồ sơ tự phân loại AI theo Luật Trí tuệ nhân tạo 134/2025/QH15 | F28 | Bản hoàn chỉnh ở GĐ2+ |
| Chính sách lưu giữ dữ liệu | F28 | |
