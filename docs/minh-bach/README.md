# Gói minh bạch và tuân thủ: mục lục

Trang này liệt kê các hồ sơ chứng minh Kairos làm đúng điều nó nói, ở dạng người ngoài đội kiểm được. Spec đầy đủ là F28
(`specs/028-transparency-pack/`). F28 thuộc GĐ1 (Chung kết 08/01/2027).

Đối chiếu lại ngày 24/12/2026 trên nhánh `docs/nguon-goc-du-lieu` (Claude, Minh chưa rà). Bảng chỉ ghi "Đã có" khi tệp
có thật trong repo. Kiểm cả gói bằng `tools/transparency_pack.py check`; phần phụ thuộc cần thêm
giấy phép gói Node lấy từ `pnpm licenses` (`specs/028-transparency-pack/quickstart.md`).

## Đã có

| Hồ sơ | Tệp | Kiểm thế nào | Giới hạn hiện tại |
|---|---|---|---|
| Khai báo sử dụng AI và phụ thuộc | `docs/KHAI-BAO-SU-DUNG-AI.md` | Đọc tay. Mỗi dòng có ngày, công cụ, phần việc, người rà | Nhiều dòng ghi "Minh chưa rà". `backend/tests/test_khai_bao.py` đối chiếu phụ thuộc, nơi dùng, mô-đun gọi ra ngoài và số đếm kiểm thử với mã (F28 T001, T060) |
| Bảng phụ thuộc và ánh xạ giấy phép | `phu-thuoc.md`, `phu-thuoc.json`, `giay-phep-anh-xa.json` | `tools/transparency_pack.py deps` sinh lại; `check --only deps` báo lệch. Kiểm thử: `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles` | Vai A duyệt mọi ánh xạ và ngoại lệ ngày 23/12/2026 qua câu hỏi, chưa tự đọc tệp giấy phép (F28 T018); 0 gói chưa xác định, 31 gói cần duyệt đều có lý do. Job "giấy phép phụ thuộc" của CI kiểm bảng khớp tệp khóa (T017) |
| Bộ kiểm giấy phép phụ thuộc | `tools/check_licenses.py`; job "giấy phép phụ thuộc (ADR-0007)" trong `.github/workflows/ci.yml` | CI chạy trên mọi pull request. Kiểm thử: `backend/tests/test_check_licenses.py` | Như bảng phụ thuộc |
| Bảng phiên bản | `phien-ban.md` | `tools/transparency_pack.py versions` đọc nhật ký quyết định. Kiểm thử: `backend/tests/test_transparency_pack.py::test_versions_from_ledger_no_payload` | |
| Thẻ mô hình | `the-mo-hinh.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_model_card_sections`, `::test_model_card_matches_final_config_rules_and_tests` (khớp `infra/offline/demo.env`, sổ luật và kiểm thử có thật) | Vai A chưa duyệt (F28 T025). Số đo trên tập giữ riêng chờ F24 (F28 T026) |
| Đánh giá tác động xử lý dữ liệu cá nhân (DPIA), bản nháp | `dpia.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field`, `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` | Vai A chưa duyệt toàn bộ (F28 T034). Cột cơ sở pháp lý ghi Điều 19 khoản 1 điểm a hoặc c của Luật 91/2025/QH15 (Vai A duyệt cách ghi 23/12/2026); `check --only dpia` buộc mỗi ô nêu Điều có ở mục Căn cứ của `tu-phan-loai-ai.md` |
| Hồ sơ tự phân loại AI, bản nháp | `tu-phan-loai-ai.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_self_classification_sections` | Vai A duyệt lập như rủi ro cao (23/12/2026). Bốn văn bản hướng dẫn mới đọc qua nguồn thứ cấp; phụ lục Quyết định 33/2026/QĐ-TTg chưa đọc |
| Chính sách lưu giữ, bản nháp | `chinh-sach-luu-giu.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes` | Vai A duyệt năm thời hạn (30 ngày cho dữ liệu cá nhân, 12 tháng cho nhật ký và cho phản ánh); các thời hạn khác chưa duyệt. Thời hạn giữ `[Mục tiêu]` vì phần lớn loại dữ liệu chưa có cơ chế xóa theo hạn |
| Ghi công nguồn bên thứ ba, bản nháp | `ghi-cong.md`; nguồn từng tệp 3D ở `web/public/geo3d/NOTICE.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_attribution_sources_listed` (tệp hiển thị phải chứa đúng chuỗi ghi công), `::test_every_source_on_screen_has_an_attribution_row` (nguồn có trên màn hình thì phải có dòng), `::test_geo3d_notice_names_every_file` | Vai D và Vai A chưa rà; năm dòng thiếu ghi công trên màn hình; tám nguồn cần người kiểm điều khoản |
| Quy trình xử lý sự cố AI và sự cố dữ liệu cá nhân | `quy-trinh-su-co.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_incident_procedure_steps_are_actionable`, `backend/tests/test_transparency_pack.py::test_check_dpia_reports_incident_step_without_deadline`; lệnh `check --only dpia` | Claude soạn 23/12/2026 (F28 T072); Vai A duyệt như bản nháp cùng ngày, gồm các mốc nội bộ; ngưỡng "sự cố nghiêm trọng" chờ Chính phủ quy định |
| Kênh phản ánh của người có dữ liệu bị xử lý | `../../specs/028-transparency-pack/contracts/kenh-phan-anh.md`; `GET /api/data-requests` | Kiểm thử: `backend/tests/test_data_requests.py` (41 ca) | F28 T073; Vai A chọn làm trong hệ thống ngày 23/12/2026; Vai A duyệt câu chữ tin xác nhận `PHAN_ANH_DA_NHAN` (bản 2), hạn 10 ngày và thời hạn giữ 12 tháng cùng ngày; màn hình hàng phản ánh là việc của Vai D |
| Biên bản tập hỏi đáp pháp lý, bản chuẩn bị | `bien-ban-hoi-dap-phap-ly.md` | Đọc tay: mỗi câu pháp lý của báo cáo dự án mục 12 và của bộ hỏi đáp vấn đáp chỉ tới một mục của gói | Vai A chưa tập (F28 T071); hai khoảng hở thành T072, T073 |
| Datasheet | `data/scenarios/*/datasheet.md`, `data/reference/datasheet.md`, `eval/cases/datasheet.md` | Kiểm thử: `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | Nhãn của kịch bản chưa được hai người rà |

Tài liệu liên quan, không thuộc gói nhưng gói trích: chính sách giấy phép (`docs/adr/0007-chinh-sach-giay-phep.md`), sổ
luật chính sách (`docs/POLICY.md`), quyết định về nhật ký chuỗi băm (`docs/adr/0008-nhat-ky-quyet-dinh-chuoi-bam.md`).

## Còn mở

| Hồ sơ | Việc | Ghi chú |
|---|---|---|
| Ghi công trên trang Toàn quốc | F28 T055 (Vai D) | Open-Meteo, ảnh đã cắt, nguồn hình tỉnh (`ghi-cong.md`, Việc còn mở) |
| Ghi công trên hai màn 3D | F28 T074 (Vai D) | WorldCover, Open-Meteo, GFM, nguồn ranh giới xã |
| Đọc điều khoản của các nguồn chưa đọc; rà lại phần EMSR848 Claude đã đọc 31/12/2026 | Vai A | `ghi-cong.md`, Việc còn mở số 1 và 2 |
| Vai A duyệt GEOS (LGPL-2.1) đi kèm shapely | ADR-0007, nhóm "cần duyệt riêng" | Bảng phụ thuộc chỉ thấy BSD-3-Clause vì shapely khai như vậy; GEOS nằm trong bản cài (`LICENSE_GEOS`), nối động, không sửa mã |
| Vai A duyệt DPIA | F28 T034 | |
| Vai A tập trả lời câu hỏi pháp lý, ghi vào biên bản | F28 T071 | |
| Màn hình hàng phản ánh trên bàn trực | Vai D | Dữ liệu ở `GET /api/data-requests` |
| Hồ sơ tự phân loại hoàn chỉnh, đánh giá sự phù hợp, thông báo cơ quan có thẩm quyền | GĐ2+, ngoài F28 | trước khi đưa vào sử dụng thật (Luật 134/2025/QH15 Điều 10 khoản 1, 3; Điều 13 khoản 1) |
