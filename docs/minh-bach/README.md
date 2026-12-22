# Gói minh bạch và tuân thủ: mục lục

Trang này liệt kê các hồ sơ chứng minh Kairos làm đúng điều nó nói, ở dạng người ngoài đội kiểm được. Spec đầy đủ là F28
(`specs/028-transparency-pack/`). F28 thuộc GĐ1 (Chung kết 08/01/2027).

Đối chiếu ngày 23/12/2026 trên nhánh `feat/f28-tu-phan-loai` (tách từ `feat/khung-du-an`). Bảng chỉ ghi "Đã có" khi tệp
có thật trong repo. Bản trước của trang này (11/12/2026) còn xếp DPIA và thẻ mô hình vào "Để GĐ1"; DPIA vào repo ngày
16/12/2026 qua PR #121, thẻ mô hình cùng ngày qua nhánh `feat/luan-f28-model-card`.

## Đã có

| Hồ sơ | Tệp | Kiểm thế nào | Giới hạn hiện tại |
|---|---|---|---|
| Khai báo sử dụng AI và phụ thuộc | `docs/KHAI-BAO-SU-DUNG-AI.md` | Đọc tay. Mỗi dòng có ngày, công cụ, phần việc, người rà | Nhiều dòng ghi "Minh chưa rà". Chưa có kiểm thử đối chiếu khai báo với mã (F28 T001, T060) |
| Bảng phụ thuộc và ánh xạ giấy phép | `phu-thuoc.md`, `phu-thuoc.json`, `giay-phep-anh-xa.json` | `tools/transparency_pack.py deps` sinh lại; `check --only deps` báo lệch. Kiểm thử: `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles` | Gói chưa xác định ở nhóm sản phẩm và tùy chọn còn chờ Vai A điền (F28 T018); job CI chưa chạy bước kiểm bảng (T017) |
| Bộ kiểm giấy phép phụ thuộc | `tools/check_licenses.py`; job "giấy phép phụ thuộc (ADR-0007)" trong `.github/workflows/ci.yml` | CI chạy trên mọi pull request. Kiểm thử: `backend/tests/test_check_licenses.py` | Như bảng phụ thuộc |
| Bảng phiên bản | `phien-ban.md` | `tools/transparency_pack.py versions` đọc nhật ký quyết định. Kiểm thử: `backend/tests/test_transparency_pack.py::test_versions_from_ledger_no_payload` | |
| Thẻ mô hình | `the-mo-hinh.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_model_card_sections` | Số đo trên tập giữ riêng chờ F24 (F28 T026) |
| Đánh giá tác động xử lý dữ liệu cá nhân (DPIA), bản nháp | `dpia.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field`, `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` | Vai A chưa rà (F28 T034). Cột cơ sở pháp lý còn ghi "chưa xác minh điều khoản"; đề xuất điều khoản cụ thể ở `tu-phan-loai-ai.md`, mục "Hệ quả cho các tài liệu khác" |
| Hồ sơ tự phân loại AI, bản nháp | `tu-phan-loai-ai.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_self_classification_sections` | Vai A chưa duyệt mức tự xếp. Bốn văn bản hướng dẫn mới đọc qua nguồn thứ cấp |
| Chính sách lưu giữ, bản nháp | `chinh-sach-luu-giu.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes` | Thời hạn mang `[Mục tiêu]` chờ Vai A; phần lớn loại dữ liệu chưa có cơ chế xóa theo hạn |
| Ghi công nguồn bên thứ ba, bản nháp | `ghi-cong.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_attribution_sources_listed` (tệp hiển thị phải chứa đúng chuỗi ghi công) | Vai D chưa rà; ba khoảng hở ở trang Toàn quốc |
| Datasheet | `data/scenarios/*/datasheet.md`, `data/reference/datasheet.md`, `eval/cases/datasheet.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | Nhãn của kịch bản chưa được hai người rà |

Tài liệu liên quan, không thuộc gói nhưng gói trích: chính sách giấy phép (`docs/adr/0007-chinh-sach-giay-phep.md`), sổ
luật chính sách (`docs/POLICY.md`), quyết định về nhật ký chuỗi băm (`docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md`).

## Còn mở

| Hồ sơ | Việc | Ghi chú |
|---|---|---|
| Ghi công trên trang Toàn quốc | F28 T055 (Vai D) | Open-Meteo, ảnh đã cắt, nguồn hình tỉnh (`ghi-cong.md`, Việc còn mở) |
| Kiểm khai báo AI với mã | F28 T001, T060 | |
| Dòng dịch vụ bản đồ trực tuyến trong DPIA và khai báo | F28 T037, T061 | |
| Chạy quickstart khi chặn mạng, đo thời gian lệnh build | F28 T070 | |
| Biên bản trả lời câu hỏi pháp lý của báo cáo dự án mục 12 | F28 T071 | |
| Hồ sơ tự phân loại hoàn chỉnh, đánh giá sự phù hợp, thông báo cơ quan có thẩm quyền | GĐ2+, ngoài F28 | trước khi đưa vào sử dụng thật (Luật 134/2025/QH15 Điều 10 khoản 1, 3; Điều 13 khoản 1) |
