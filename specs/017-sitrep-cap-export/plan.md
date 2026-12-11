# Kế hoạch triển khai (Implementation Plan): F17 — Báo cáo tình hình và xuất CAP 1.2

**Nhánh**: `spec/F17-sitrep-cap-export` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/017-sitrep-cap-export/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, IV, V,
VI, VII, VIII); hợp đồng điểm xuất CAP của F18 (PR #19, `contracts/policy-api.md` mục 2); neo nhật ký của F02 (PR #18,
`data-model.md`); hàm bán kính bất định của F08 (PR #20, `contracts/location-api.md` mục 1)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Mã đã có sitrep tiếng Việt do mẫu tất định sinh từ bảng số đếm thẳng trong kho, và bản CAP 1.2 `Exercise`, `vi-VN`,
`Restricted`, mỗi sự vụ P1, P2 đang mở có tọa độ là một vùng tròn. Hai điểm xuất không đòi danh tính và không gọi POL-006;
sitrep bỏ sót P1 ở `ESCALATED`; `msgType` luôn là `Update`; người gửi là địa chỉ mẫu; bán kính vùng theo bảng cố định.

GĐ0 không viết mã mới cho F17. Có ba kiểm thử khóa (số liệu khớp kho, cấu trúc CAP, không có dữ liệu cá nhân) và một kiểm
thử bán kính vùng. Hai việc sửa mã trước đóng băng đã có chủ: F18-T022, F18-T024, F18-T025 nối POL-006 vào điểm xuất
CAP; bán kính vùng theo `uncertainty_m()` của F08-T016, mã ứng viên trên nhánh sửa lỗi GĐ0 của Minh (README của bộ spec
mục 4.2). F17 đối chiếu và ghi bằng chứng.

GĐ1 làm phần còn thiếu:

- hợp đồng `SitRep`, `CAPAlert` có dấu vết nội dung (F01-T043 đang chờ hai hợp đồng này);
- dịch vụ báo cáo: tạo nháp là ảnh chụp, chỉ huy duyệt một bản cụ thể, xuất đúng ảnh chụp đã duyệt;
- mở rộng POL-006: xuất ra ngoài cần bản đã duyệt có dấu vết khớp (phối hợp chủ spec F18);
- kiểm theo lược đồ CAP 1.2 chính thức của OASIS, chạy ngoại tuyến;
- vòng đời `msgType` và `references`; mỗi vùng thêm `polygon` 32 đỉnh ngoại tiếp vòng bất định;
- neo nhật ký của F02 trên báo cáo và bản CAP; viết lại văn bằng mô hình có bộ kiểm số; sitrep theo mẫu thật nếu xin được.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho màn báo cáo

**Phụ thuộc chính (Primary Dependencies)**: FastAPI cho điểm vào; Pydantic v2 cho `SitRep`, `CAPAlert`, `ReportApproval`;
thư viện chuẩn `xml.etree.ElementTree` (đã dùng) để dựng CAP, `hashlib` và `json` cho dấu vết nội dung, `math` cho đa
giác; `xmlschema` (MIT, chỉ nhóm kiểm thử, GĐ1) để kiểm theo lược đồ OASIS; bộ gọi mô hình của F07 cho văn viết lại;
Next.js + TanStack Query (đã có) cho màn báo cáo

**Lưu trữ (Storage)**: GĐ0 không lưu gì mới. GĐ1: bản nháp và bản đã duyệt giữ trong kho bộ nhớ `store/memory.py`
(`store.reports`, khóa theo `report_id`); bản ghi `REPORT:*` trong nhật ký của F02; lược đồ CAP 1.2 chép vào
`backend/tests/data/cap/` kèm thông báo bản quyền

**Kiểm thử (Testing)**: pytest `backend/tests/`: `test_sitrep_numbers.py`, `test_cap_structure.py`,
`test_report_privacy.py` (GĐ0); `test_report_contracts.py`, `test_cap_schema.py`, `test_report_approval.py`,
`test_cap_lifecycle.py`, `test_sitrep_template.py`, `test_sitrep_rewrite.py`, `test_report_anchor.py` (GĐ1); thêm ca
vào `tests/policy/test_pol_006_report_release.py`. Playwright `web/e2e/reports.spec.ts` (mới, GĐ1). Văn viết lại dùng mô
hình giả trong kiểm thử

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest; GĐ1 thí điểm một xã

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: tạo sitrep trên kho 200 sự vụ không quá 3 giây [Mục tiêu] (SC-005);
dựng CAP 200 vùng có đa giác dưới 1 giây [Mục tiêu]; kiểm lược đồ một tệp dưới 2 giây trong CI [Mục tiêu]

**Ràng buộc (Constraints)**: số liệu chỉ do kho đếm (AG2, nguyên tắc IV); chạy OFFLINE, kiểm lược đồ không tải gì từ mạng;
bản xuất ra ngoài không chứa họ tên, số điện thoại, nguyên văn tin (CC-08); GĐ0 chỉ thêm kiểm thử (đóng băng mã 16:00
11/12); không sửa `cap.xml` ở GĐ0 ngoài việc của F18-T024 và F08-T016

**Quy mô/Phạm vi (Scale/Scope)**: S1 dưới 50 sự vụ; thí điểm một xã, dưới 200 sự vụ mỗi đợt; vài bản báo cáo mỗi ngày

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/reports/sitrep.py:19-51` | `sitrep_numbers`: bảng số đếm từ kho | Dòng 30 loại `ESCALATED` khỏi "P1 chưa có đội", lệch bàn trực (F12); sửa ở T005 |
| `backend/src/cuunan/reports/sitrep.py:65-93` | `sitrep_text`: mẫu tất định mục 1 đến 8 | Dòng 87 cho "Theo xã/phường: ." khi kho trống; chưa có nhãn chế độ, nhãn kịch bản |
| `backend/src/cuunan/reports/cap.py:18-23` | Bảng bán kính cố định theo độ phân giải | Lệch vòng bất định của bản đồ; đổi sang `uncertainty_m()` của F08 (T020) |
| `backend/src/cuunan/reports/cap.py:31-91` | `build_cap`: `alert`, `info`, một `area` mỗi sự vụ | `msgType` luôn `Update` (dòng 51), chỉ `circle` (dòng 89), không `references` |
| `backend/src/cuunan/api/main.py:247-255` | `GET /api/reports/sitrep` | Không danh tính; giữ là bản xem nội bộ |
| `backend/src/cuunan/api/main.py:258-269` | `GET /api/reports/cap.xml` | Không danh tính, không POL-006 (F18-T024 sửa ở GĐ0); `sender` là địa chỉ mẫu (dòng 263) |
| `backend/src/cuunan/policy/rules/pol_006_report_release.py:12-24` | POL-006 theo `audience` và vai | Chưa xét bản đã duyệt; T013 mở rộng |
| `backend/src/cuunan/ledger/ledger.py:56-58` | `head` | Neo của F02 (F02-T039) dựng trên đây |
| `backend/src/cuunan/ledger/ledger.py:96-104` | `verify` ném lỗi ở dòng đầu tiên bị sửa | Dùng cho AC-F17-17 |
| `backend/src/cuunan/config.py:73` | `cap_status` mặc định `Exercise` | Chưa chặn `Actual` khi dữ liệu tổng hợp hoặc đang phát lại |
| `web/src/components/console/reports-view.tsx:90-115` | Màn báo cáo, nút "Tải CAP 1.2" | Tải thẳng; F18-T025 gửi danh tính ở GĐ0 |
| `web/src/lib/api/queries.ts:236-238` | `downloadCap` | Như trên |
| `backend/tests/test_api.py:65` | `test_reports_and_ledger` | Mới kiểm số P1, `status`, có `circle`; F18-T022 sửa để gửi danh tính |
| `backend/tests/policy/test_pol_006_report_release.py:12-21` | Ba ca của POL-006 | Thêm ca thiếu duyệt, lệch dấu vết ở T013 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| `xmlschema` (nhóm `dev`, GĐ1) | `>=3.4` | MIT | Kiểm tệp CAP theo lược đồ XSD chính thức, thuần Python, chạy ngoại tuyến | Không áp dụng (thư viện, không phải công cụ AI); chú thích giấy phép ngay dòng khai báo trong `backend/pyproject.toml` như các gói khác |
| Lược đồ CAP 1.2 của OASIS (tệp dữ liệu kiểm thử, GĐ1) | 1.2 | Thông báo bản quyền OASIS trong tệp | Chuẩn để kiểm AC-F17-02 | Không áp dụng; T011 đọc điều kiện sao chép trong thông báo trước khi chép |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Xuất ra ngoài cần chỉ huy: GĐ0 `backend/tests/test_api.py::test_cap_export_is_for_the_commander_only` (F18-T022); GĐ1 duyệt một bản cụ thể `backend/tests/test_report_approval.py::test_external_export_needs_approved_version` (T008) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `SitRep`, `CAPAlert`, `ReportApproval` strict, validator ở data-model.md mục 1 đến 3: `backend/tests/test_report_contracts.py` (T003) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F17 không đổi trạng thái sự vụ; trạng thái của bản báo cáo không thuộc máy trạng thái sự vụ |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Số do kho đếm: `backend/tests/test_sitrep_numbers.py::test_every_number_matches_store` (T001); mô hình chỉ viết lại câu chữ, lệch số bị loại: `backend/tests/test_sitrep_rewrite.py::test_wrong_number_rejected` (T025) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Xuất ra ngoài đi qua POL-006 với `XUAT_BAO_CAO`; duyệt trùng không sinh bản ghi thứ hai: `backend/tests/test_report_approval.py::test_double_approve_one_effective` (T008). Duyệt báo cáo là thao tác trực tiếp của chỉ huy trên giao diện, không đi qua đồ thị điều phối nên không có `interrupt()` |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi lần duyệt một `REPORT:DUYET`, mỗi lần xuất một `REPORT:SITREP` hoặc `REPORT:XUAT_CAP`: `backend/tests/test_report_approval.py::test_one_ledger_entry_per_approval` (T008) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | OFFLINE dùng mẫu, nhãn nguồn "mẫu": `backend/tests/test_sitrep_rewrite.py::test_offline_uses_template` (T025); kiểm lược đồ không gọi mạng (T011); mọi số trong plan gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | `backend/tests/test_report_privacy.py::test_no_personal_data_in_sitrep_or_cap` (T017); mô hình chỉ nhận bảng số tổng hợp (T026) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `xmlschema` MIT, chỉ nhóm kiểm thử, thêm vào `backend/pyproject.toml` ở T011; `tools/check_licenses.py` kiểm lại |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế từ mã của repo và đặc tả CAP 1.2 công khai; khai báo AI ở T030 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận ở tasks.md có đủ 17 AC; mỗi story viết kiểm thử trước cài đặt |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | CAP `language = vi-VN`, giữ dấu: `backend/tests/test_cap_structure.py::test_cap_language_scope_status` (T006); sitrep dùng tên xã mới kèm tên cũ; câu chữ kho trống đầy đủ: `backend/tests/test_sitrep_numbers.py::test_empty_store_text_complete` (T002) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ chỉ thêm một phụ thuộc
kiểm thử MIT, không đổi hợp đồng nhật ký của F02, không thêm trạng thái sự vụ; thay đổi POL-006 chờ chủ spec F18 đồng ý.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/017-sitrep-cap-export/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1
│   └── report-api.md
├── checklists/
│   └── requirements.md
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/domain/models.py               SitRep, CAPAlert, ReportApproval (GĐ1)
backend/src/cuunan/reports/sitrep.py              đếm ESCALATED, câu chữ kho trống, nhãn, mẫu từ tệp (GĐ1)
backend/src/cuunan/reports/cap.py                 bán kính từ F08 (GĐ0, mã ứng viên); polygon, msgType, references (GĐ1)
backend/src/cuunan/reports/service.py             (mới, GĐ1) nháp, duyệt, xuất ảnh chụp, neo
backend/src/cuunan/reports/rewrite.py             (mới, GĐ1) viết lại văn, bộ kiểm số
backend/src/cuunan/policy/rules/pol_006_report_release.py   bản đã duyệt (GĐ1, phối hợp F18)
backend/src/cuunan/api/main.py                    điểm vào báo cáo (GĐ1)
backend/tests/test_sitrep_*.py, test_cap_*.py, test_report_*.py   (mới)
backend/tests/data/cap/CAP-v1.2.xsd               (mới, GĐ1)
data/reference/sitrep_template.json               (mới, GĐ1) mẫu của đội; mẫu thật nếu có
web/src/components/console/reports-view.tsx       nhãn, nút duyệt, xuất bản đã duyệt (GĐ1)
web/e2e/reports.spec.ts                           (mới, GĐ1)
```

**Quyết định cấu trúc**: giữ gói `reports/` đã có; dịch vụ duyệt và xuất đặt cạnh hàm dựng sitrep và CAP để mọi đường ra
ngoài đi qua một chỗ, đúng cách `docs/kien-truc/README.md` mục 2 tách mô-đun theo trách nhiệm.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: hai câu làm rõ và giả định mặc định (vùng `polygon` kèm `circle`; mẫu báo cáo).
- R2: việc GĐ0 nào đã có chủ ở F18, F08; F17 làm gì trước đóng băng.
- R3: duyệt một bản cụ thể: ảnh chụp, dấu vết nội dung, quan hệ với POL-006.
- R4: kiểm theo lược đồ OASIS khi chạy ngoại tuyến.
- R5: vòng đời `msgType`, `references`, người gửi, khi nào được `Actual`.
- R6: mẫu báo cáo nhanh thật (bảng đối chiếu mục, điền ở T023).
- R7: văn do mô hình viết lại và bộ kiểm số.
- R8: neo nhật ký trên báo cáo và bản CAP.
- R9: P1 ở `ESCALATED` và nhãn khi phát lại.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `SitRep`, `CAPAlert`, `ReportApproval`, dấu vết nội dung, định nghĩa từng con số của bảng số, đa giác
  ngoại tiếp, bản ghi `REPORT:*`, khóa cấu hình mới.
- **contracts/**: `report-api.md` gồm tạo nháp, xem nháp, duyệt, xuất sitrep và CAP bản đã duyệt, đối chiếu neo, mã lỗi.
- **quickstart.md**: GĐ0 chạy kiểm thử khóa và xem màn báo cáo ở OFFLINE; GĐ1 tạo nháp, thử xuất khi chưa duyệt, duyệt,
  xuất, đổi số rồi thử xuất bản cũ, kiểm lược đồ, đối chiếu neo.
