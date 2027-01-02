# Kế hoạch triển khai (Implementation Plan): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/008-admin-unit-location/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0004, ADR-0006, ADR-0007; `specs/001-domain-state-machine/` (vùng hoạt động, T016–T018); `specs/002-decision-ledger/` (T027, bản ghi ghim không có tọa độ thô); `specs/009-dedup-clustering/` (T011, T013)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

Bước định vị đã có ở `backend/src/cuunan/geo/`: `locate()` xét theo thứ tự tọa độ trong tin, Plus Code, rồi địa chỉ
hành chính; `AdminResolver` đổi tên cũ sang xã mới bằng bảng bí danh, danh bạ địa danh 388 mục của tỉnh hoạt động (286 xã, phường, thị trấn cũ và 102 xã, phường mới) và
thư viện `vietnamadminunits`, có chấm điểm bằng chứng và không đoán khi hòa. Phần GĐ0 còn thiếu là sáu lỗi nhỏ, mỗi
lỗi sửa trong một hàm: (1) nhánh tọa độ không sinh Plus Code (`locate.py:38-40`); (2) mã ngắn khôi phục không kiểm
khoảng cách và lưu mã ngắn (`locate.py:42-56`); (3) tên tỉnh cũ viết trơn khớp phường trùng tên (`admin.py:84,349`);
(4) không có bán kính bất định theo nguồn tọa độ, web tự tra bảng cố định theo độ phân giải mô tả (`vocab.ts:97-104`,
`geo.ts:38`; cỡ vòng trên bản đồ do F12 sửa), và bước gộp coi tọa độ tâm xã của tin cấp số nhà là chính xác (`dedup.py:25`); (5) tọa độ ngoài địa bàn
được nhận, phần này do F01 làm (validator và bản vá ở bước định vị, `specs/001-domain-state-machine/tasks.md`), F08
chỉ viết kiểm thử mức bước định vị và nhãn hiển thị trên bàn trực; (6) vị trí "không rõ" vẫn mang mã xã của ứng viên
điểm thấp, ví dụ "nhà ở huyện Tây Hòa" mang 22255 (`locate.py:30-36,58-59`; phiên rà ngày 10/12/2026 tìm ra).
GĐ1 thêm danh sách tên cũ giữ riêng để đo độ chính xác, lớp ranh giới xã để gán xã cho tọa độ và tính lại xã khi
ghim, vùng hoạt động theo ranh giới tỉnh, và trường độ chính xác thiết bị trong `Location` (đổi hợp đồng qua F01).
Không thêm phụ thuộc mã nào.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho vòng bất định và hiển
thị Plus Code

**Phụ thuộc chính (Primary Dependencies)**: `vietnamadminunits` 1.0.4 (MIT, đã khai báo) cho danh bạ đơn vị cũ và
mới, tâm xã; Pydantic v2 (`Location`); FastAPI (dữ liệu sự vụ); Next.js + MapLibre GL (vòng bất định). Plus Code tự
cài theo đặc tả công khai (`backend/src/cuunan/geo/pluscode.py`), không dùng thư viện ngoài

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` (GĐ0); dữ liệu tham chiếu trong `data/reference/`
(`admin_aliases.csv`, GĐ1 thêm `communes.geojson`); danh sách tên cũ giữ riêng trong `eval/geo/` (GĐ1). Bảng
`admin_unit.boundary` ở `infra/db/schema.sql:51-60` dùng khi kho chuyển sang Postgres (không thuộc F08)

**Kiểm thử (Testing)**: pytest `backend/tests/test_geo.py`, `test_center_flow.py`, `test_api.py`, `test_dedup.py`;
GĐ1 thêm `test_geo_accuracy.py`, `test_geo_boundaries.py`. Web chỉ có Playwright; vòng bất định được khóa bằng kiểm
thử dữ liệu sự vụ ở backend và bước 5 của quickstart

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: định vị một tin ≤ 20 ms sau khi bộ giải đã dựng [Mục tiêu]; dựng bộ giải
lúc khởi động mất 0,9–1,9 giây [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026], không đặt mục tiêu mới ở GĐ0; tra xã
theo ranh giới (GĐ1) ≤ 20 ms một điểm [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); bước định vị tất định, không gọi mạng; không gửi dữ liệu cá nhân ra
ngoài (AG6); không thêm phụ thuộc ở GĐ0; không đổi hợp đồng `Location` trước giờ đóng băng 16:00 11/12 (đổi hợp đồng
là việc của F01, để GĐ1); không làm lại phần đang làm — nhánh feat/goong-geo (xem dưới); bước gộp đổi cùng nhánh với
F09

**Quy mô/Phạm vi (Scale/Scope)**: một tỉnh sau sắp xếp (Đắk Lắk, gồm Đắk Lắk cũ và Phú Yên cũ); kịch bản S1 77 tin,
67 tin có nhãn xã; bảng bí danh 77 dòng (`data/reference/admin_aliases.csv`); danh sách giữ riêng ≥ 50 dòng (GĐ1)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/geo/locate.py:22-72` | `locate()`: tọa độ → Plus Code → địa chỉ hành chính; độ phân giải, độ tin cậy | :30-36 điền xã trước khi xét điểm, nên vị trí "không rõ" vẫn mang mã xã (T036); :38-40 không gắn Plus Code, không gán xã cho tọa độ; :42-56 mã ngắn không kiểm khoảng cách, :53 lưu mã ngắn; :61-72 cấp thôn, số nhà vẫn là tâm xã (đúng, nhưng chưa ai nói ra bán kính) |
| `backend/src/cuunan/geo/admin.py:103-333` | `AdminResolver`: bí danh, danh bạ địa danh, hai hàm của thư viện có chấm điểm | :84 và :222-230 chỉ loại tên sau chữ chỉ cấp huyện, tỉnh; :349 nhận tên trơn hai từ, nên "o Phu Yen" khớp phường Phú Yên (22240); :313-332 nhánh phân tích có thể cho cùng kết quả |
| `backend/src/cuunan/geo/pluscode.py` | Mã hóa, giải, khôi phục Plus Code | :3 ví dụ "8X2V+QH Hòa Thịnh" khôi phục ra điểm cách tâm xã 55,3 km; :70-87 không kiểm khoảng cách |
| `backend/src/cuunan/geo/coords.py:11-22` | Tìm tọa độ trong văn bản | chỉ chặn khung lãnh thổ, không chặn ngoài địa bàn (F01 T018 sửa ở `locate.py`) |
| `backend/src/cuunan/geo/coords.py:32-44` | Điểm trong đa giác (lớp ngập) | dùng lại cho ranh giới xã ở GĐ1, không thêm thư viện |
| `backend/src/cuunan/domain/models.py:80-110` | `Location`, validator, `usable` | chưa có trường độ chính xác thiết bị (GĐ1, qua F01) |
| `backend/src/cuunan/extraction/llm.py:39-53` | `LlmFields`: mô hình chỉ điền `address_text` | đúng AG2: không có trường tọa độ |
| `backend/src/cuunan/extraction/service.py:82,98,139` | Gọi `locate()` với gợi ý hoặc toàn văn | không đổi |
| `backend/src/cuunan/service/center.py:296-311` | `NEED_INFO` khi "không rõ"; tin mới gỡ `NEED_INFO` | không đổi ở GĐ0 |
| `backend/src/cuunan/service/center.py:368-374` | Gửi `HOI_VI_TRI` một lần khi sự vụ mới | không đổi |
| `backend/src/cuunan/service/center.py:570-598` | `set_location()` của cán bộ trực | :576-585 giữ xã cũ (GĐ1 T028); :587-594 ghi tọa độ thô vào nhật ký (F02 T027 sửa) |
| `backend/src/cuunan/service/views.py:25-34` | Khối `location` của dữ liệu sự vụ | thiếu `plus_code`, `uncertainty_m`, `precise` (T017) |
| `backend/src/cuunan/fusion/dedup.py:25,160-165` | Bước gộp so khoảng cách khi cả hai "chính xác" | `_PRECISE` gồm cấp số nhà ở tâm xã (T019) |
| `backend/src/cuunan/replay/evaluate.py:131` | `location_commune_accuracy` trên nhãn kịch bản | đo trên S1 (tập phát triển); GĐ1 thêm lệnh đo riêng (T023) |
| `backend/src/cuunan/reports/cap.py:18-23,88-89` | Vùng tròn CAP theo bảng bán kính cố định | cùng lỗi gốc; F17 (PR #9) đổi sang hàm của F08, chỉ tham chiếu |
| `web/src/lib/vocab.ts:97-104`, `web/src/components/map/geo.ts:38,68-74` | Bảng bán kính theo độ phân giải; chỉ vẽ vòng cho cấp thôn, xã | F08 không sửa: F12 T034 (GĐ0, vòng 3 km cho tọa độ tâm xã), F12 T036 (GĐ1, vẽ theo `uncertainty_m`); F08 T034 chỉ thêm nhãn nhật ký ở `vocab.ts` |
| `web/src/components/console/incident-detail.tsx:98-102` | Tên xã, tên cũ | T018 thêm Plus Code |

### Phần đang làm — nhánh feat/goong-geo (chưa gộp, chỉ đọc để tránh làm trùng)

Nhánh này thêm cổng tra địa chỉ trực tuyến chỉ chạy ở ONLINE (gợi ý địa chỉ cấp thôn, đổi tên cũ sang mới, bộ đệm,
ngân sách, ngắt mạch, luật POL-007, `/api/geo/status|suggest|place`, `/api/incidents/{id}/location-candidates` cho
cán bộ chọn, ô địa chỉ có gợi ý trên form người dân, ma trận thời gian đường bộ tùy chọn, lệnh `cuunan-geo-check`,
ADR-0009). Nó cũng thêm vào `geo/admin.py` các hàm cục bộ mà F08 dùng lại, không viết lại: `operating_bbox()` (khung
bao địa bàn; khi gộp, hàm này lấy khung từ `OperatingArea`, không giữ khung riêng, theo D7), `commune_radius_m()` (bán kính tương đương của xã theo diện tích, F08 dùng từ GĐ1 qua T033),
`search()` và `lookup()` (tra danh bạ cục bộ). Nhánh viết lại chữ ký `set_location()` (thêm nguồn "ghim" hay "gợi ý
địa chỉ"), nhưng thao tác ghim vẫn giữ xã cũ, nên T028 (GĐ1) viết trên chữ ký mới nếu nhánh đã gộp. Thứ tự gộp ghi
ở research.md R-07.

### Tham số (đặt tay ở GĐ0, chưa hiệu chuẩn)

| Tham số | Giá trị | Nơi đặt | Ghi chú |
|---|---|---|---|
| Khoảng cách tối đa khi khôi phục Plus Code ngắn | 3 lần bán kính cỡ xã, trong khoảng 5–33 km (Vai A quyết 23/12/2026, thay 15 km) | `backend/src/cuunan/geo/locate.py` | research.md R-02 |
| Bán kính bất định khi tọa độ là tâm xã | bán kính tương đương của xã (hợp đồng C2, thay sàn 3000 m) | `backend/src/cuunan/geo/area.py` (`radius_of`) | research.md R-04 |
| Bán kính bất định của tọa độ thật | GPS, link 50 m; ghim của cán bộ trực 30 m; thiết bị: đúng số nó báo | `geo/locate.py`, `service/center.py` | research.md R-04 |
| Bán kính gộp (ngưỡng "chính xác") | 800 m | `config.py:62` (`dedup_radius_m`, có sẵn) | của F09 |
| Vùng hoạt động | hợp khung bao các huyện cũ của tỉnh trong `operating_provinces` (mặc định Đắk Lắk), không biên đệm | `geo/area.py` (`OperatingArea`, có từ PR #46), đọc qua `AdminResolver.area` | của F01, không định nghĩa lại; D7 ở specs/README.md mục 8.1 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mã ở GĐ0 và GĐ1; điểm trong đa giác dùng lại `coords.py` | — |
| Dữ liệu ranh giới xã (GĐ1): COD-AB Việt Nam của OCHA | bản 18/02/2026, tải 23/12/2026 | CC-BY-3.0-IGO | gán xã cho tọa độ, vùng hoạt động theo ranh giới tỉnh | Có: mục 4, dòng "Ranh giới xã COD-AB" |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Tác dụng phụ duy nhất là mẫu `HOI_VI_TRI` đã duyệt, gửi qua `_send` và POL-002 (`backend/src/cuunan/service/center.py:368-408`, `backend/tests/policy/test_pol_002_citizen_template.py::test_approved_template_allowed`, `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1`). Ghim vị trí là thao tác của người. Không đề xuất điều đội (F14) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `Location` có validator cặp tọa độ, lãnh thổ, độ phân giải (`backend/src/cuunan/domain/models.py:91-100`, `backend/tests/test_models.py::TestLocation`). Validator "ngoài địa bàn thì hỏi lại" do F01 T016 thêm; F08 kiểm ở mức bước định vị bằng T006 (`backend/tests/test_geo.py::test_locate_drops_out_of_area_coordinates`). Bất biến "vị trí không rõ thì không mang mã xã" hiện bị vi phạm (`backend/src/cuunan/geo/locate.py:30-36`), sửa ở GĐ0 bằng T036, khóa bằng T035 (`backend/tests/test_geo.py::test_locate_district_only_has_no_commune`) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Vào, ra `NEED_INFO` qua `_walk()` gọi `transition()` (`backend/src/cuunan/service/center.py:198-200,296-311`); `backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info`, `backend/tests/test_state_machine.py::test_illegal_transition_rejected`. F08 không gán trạng thái trực tiếp |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mô hình chỉ điền `address_text`, không có trường tọa độ (`backend/src/cuunan/extraction/llm.py:39-53`); tọa độ, mã xã, độ phân giải, bán kính do hàm tất định tính (`backend/src/cuunan/geo/locate.py:1-5`); khi mô hình hỏng vẫn định vị bằng quy tắc (`backend/tests/test_extraction_service.py::test_llm_failure_falls_back_to_rules`) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Chỉ có mẫu tin đã duyệt (không cần `interrupt()` theo AG3); gửi một lần khi sự vụ mới (`backend/src/cuunan/service/center.py:368-374`); POL-002 kiểm mẫu (`backend/tests/policy/test_pol_002_citizen_template.py::test_template_slots_enforced`); T009 khẳng định đúng một `HOI_VI_TRI` |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi chuyển một bản ghi (`backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`); ghim vị trí một bản ghi `SET_LOCATION` (`backend/src/cuunan/service/center.py:587-594`); cờ ngoài địa bàn nằm trong bản ghi `EXTRACT` sẵn có (F01), không thêm bản ghi |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Bộ giải đọc dữ liệu đi kèm gói, chỉ đọc (`backend/src/cuunan/geo/admin.py:357-365`); mọi ca `backend/tests/test_geo.py` chạy không mạng; ngưỡng 15 km, 3 km, 100 m và độ chính xác đều gắn [Mục tiêu]; số trên S1 ghi là tập phát triển (T024) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Bước định vị nhận văn bản đã che số điện thoại (`backend/src/cuunan/extraction/service.py:76-77`), không gọi API ngoài. Mã hiện tại ghi tọa độ ghim thô vào nhật ký (`backend/src/cuunan/service/center.py:587-594`); F02 sửa ở GĐ0 bằng T027 với kiểm thử `backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` (dự kiến). Cờ ngoài địa bàn không chép tọa độ (F01 T018) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm gói nào (bảng trên); dữ liệu ranh giới xã GĐ1 chọn theo giấy phép ở research.md R-06 và khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4, dòng "Ranh giới xã COD-AB" (T032) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Plus Code tự cài theo đặc tả công khai (`backend/src/cuunan/geo/pluscode.py:1-6`); không có thuật ngữ cấm trong spec; khai báo AI cho thay đổi GĐ0 bằng T030 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Mỗi AC có kiểm thử trong ma trận của `specs/008-admin-unit-location/tasks.md`; mỗi phase viết kiểm thử đỏ trước cài đặt (T035 trước T036; T004, T005 trước T008; T009 trước T012; T013–T015 trước T016–T019) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Kịch bản không dấu và tên cũ: AC-F08-05, AC-F08-07, AC-F08-11, AC-F08-12, AC-F08-14; lý do hiển thị "tọa độ ngoài địa bàn đã bị bỏ" có dấu; kiểm bằng `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan` (T002) |

CC-08 chỉ còn ĐẠT nếu việc bỏ tọa độ thô khỏi bản ghi ghim vị trí của F02 (`specs/002-decision-ledger/tasks.md`) xong
trước 16:00 11/12. Nếu việc đó bị cắt, cổng này đổi thành VI PHẠM, thêm một dòng ở Theo dõi độ phức tạp và cần Vai A
duyệt; dữ liệu demo là tổng hợp nên rủi ro thật bằng không tới khi thí điểm.

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên. Thiết kế không thêm hợp đồng mới ở GĐ0 (bán kính và cờ chính xác là
giá trị tính, không lưu); trường độ chính xác thiết bị ở GĐ1 đi qua F01 như một thay đổi hợp đồng có kiểm thử.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/008-admin-unit-location/
├── spec.md
├── plan.md                  # tệp này
├── research.md              # Phase 0: R-01 … R-09
├── data-model.md            # Phase 1
├── quickstart.md            # Phase 1: kiểm chứng OFFLINE
├── contracts/
│   └── location-api.md      # hàm định vị, dữ liệu sự vụ, ghim vị trí, bản ghi nhật ký
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/geo/locate.py            # T036: không rõ thì không mang mã xã; T008: Plus Code đầy đủ, chặn mã ngắn xa; GĐ1 T027: xã theo ranh giới
backend/src/cuunan/geo/admin.py             # T012: tên tỉnh trơn không khớp phường trùng tên
backend/src/cuunan/geo/pluscode.py          # T008: sửa ví dụ sai trong chú thích
backend/src/cuunan/geo/precision.py         # T016: uncertainty_m(), is_precise(), đọc bán kính ghi sẵn trên Location (C2)
backend/src/cuunan/geo/boundaries.py        # (mới) GĐ1 T027: nạp ranh giới xã, tra xã theo điểm
backend/src/cuunan/geo/evaluate.py          # (mới) GĐ1 T023: lệnh đo trên danh sách giữ riêng
backend/src/cuunan/config.py                # T008, T016: ba tham số mới ở bảng Tham số
backend/src/cuunan/service/views.py         # T017: plus_code, uncertainty_m, precise
backend/src/cuunan/service/center.py        # GĐ1 T028: ghim tính lại xã
backend/src/cuunan/fusion/dedup.py          # T019: dùng is_precise()
backend/src/cuunan/domain/models.py         # GĐ1 T029: độ chính xác thiết bị (qua F01)
backend/tests/test_geo.py                   # T002, T035, T004, T005, T006, T013
backend/tests/test_center_flow.py           # T009, T010
backend/tests/test_api.py                   # T014
backend/tests/test_dedup.py                 # T015
backend/tests/test_geo_accuracy.py          # (mới) GĐ1 T021
backend/tests/test_geo_boundaries.py        # (mới) GĐ1 T025
web/src/lib/vocab.ts                        # T034: nhãn ngoài địa bàn (cỡ vòng do F12 sửa, không thuộc F08)
web/src/lib/api/types.ts                    # T018: thêm trường vào IncidentLocation
web/src/components/console/incident-detail.tsx  # T018: hiện Plus Code
eval/geo/old_admin_names.csv                # (mới) GĐ1 T020
data/reference/communes.geojson             # (mới) GĐ1 T026
```

**Quyết định cấu trúc**: mọi logic vị trí ở `geo/` đúng `docs/kien-truc/README.md` mục 2 (dòng `geo/`: "đơn vị hành
chính cũ sang mới, geocode, Plus Code, đa giác xã và vùng ngập"). Bán kính bất định nằm ngay trên `Location`
(`uncertainty_m`, hợp đồng C2) và hỏi qua `is_precise()` ở `geo/precision.py`, để `views.py`,
`dedup.py`, `evidence.py` và (F17) `reports/cap.py` cùng dùng một số, thay cho ba bảng bán kính đang lệch nhau. Không
tạo mô-đun mới ngoài `geo/`.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Plus Code: độ dài, nguồn, lưu mã đầy đủ hay mã ngắn.
- R-02 Ngưỡng khôi phục mã ngắn.
- R-03 Tên tỉnh trùng tên phường: sửa ở đâu để không làm hỏng tên xã trơn.
- R-04 Bán kính bất định theo nguồn tọa độ, không đổi hợp đồng ở GĐ0.
- R-05 Tọa độ ngoài địa bàn: chia việc giữa F01, F08, F14.
- R-06 Nguồn ranh giới xã cho GĐ1 và giấy phép.
- R-07 Phối hợp với nhánh feat/goong-geo và thứ tự gộp.
- R-08 Danh sách tên cũ giữ riêng: nguồn nhãn đúng, chống tự xác nhận.
- R-09 Kịch bản hỏi lại cố định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu chỉ đội quyết được nằm ở research.md mục "Câu
  hỏi cho trưởng nhóm" kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `Location` và bất biến sẵn có; quy tắc tính bán kính bất định và cờ chính xác; khối `location`
  của dữ liệu sự vụ; trường bản ghi `EXTRACT` (F01) và `SET_LOCATION` (F02) mà F08 chạm; danh sách giữ riêng và lớp
  ranh giới xã (GĐ1); trường độ chính xác thiết bị (GĐ1).
- **contracts/location-api.md**: chữ ký `locate()`, `uncertainty_m()`, `is_precise()`; khối `location` của
  `GET /api/incidents` và `GET /api/incidents/{id}`; `POST /api/incidents/{id}/location`; các đầu nối của nhánh
  feat/goong-geo chỉ liệt kê, không đặc tả.
- **quickstart.md**: kiểm thử có mục tiêu, phát lại S1, năm tin tổng hợp gửi qua API khi rút mạng và kết quả mong đợi,
  kiểm vòng bất định trên bàn trực.
