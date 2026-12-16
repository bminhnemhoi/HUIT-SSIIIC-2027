# Kế hoạch triển khai (Implementation Plan): F10 — Sổ bằng chứng và điểm tin cậy

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/010-evidence-credibility/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết ưu tiên), ADR-0006 (offline-first), ADR-0008 (nhật ký); `docs/kien-truc/README.md` mục 5, 6; báo cáo dự án mục 5, 6.3, 10; issue #13 mục 6.2, 6.3, 9, 10

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F10 là sổ bằng chứng và điểm tin cậy C. Phần lõi đã có trong `backend/src/cuunan/fusion/evidence.py`:

- `evidence_for_report`: bằng chứng tin báo, vùng ngập, nhất quán nội tại, mâu thuẫn;
- `callback_evidence`;
- `credibility()` theo công thức công khai.

I2 đã được kiểm ở hàm chuyển trung tâm. GĐ0 sửa bốn chỗ, mỗi chỗ nhỏ và nằm trong mô-đun của F10:

1. Lớp ngập tổng hợp: nguồn ghi bằng tiếng Việt, trọng số 0, không tính vào khớp hiểm họa. Vùng được phân loại bằng
   thuộc tính `source_type` của tệp lớp; thiếu thuộc tính thì coi là tổng hợp.
2. Nhãn xác minh tách khỏi trạng thái: hàm thuần `verification_status()` trong `fusion/evidence.py`, trường
   `verification` trong `incident_view`, chip trên bàn trực, và sửa lời nhắc ở ô ghi gọi lại.
3. Thành phần gọi lại của C lấy theo lần gọi lại có thông tin gần nhất.
4. Tin chia sẻ lại không vào số nguồn độc lập: hàm `count_independent_sources()` thay biểu thức ở `fusion/dedup.py:217`.

GĐ0 không thêm chuyển trạng thái, không đổi hợp đồng chung ở `domain/` (thuộc F01) và không thêm phụ thuộc.

GĐ1 thêm các phần sau:

- `fusion/sources.py` (mới): khóa người quan sát gốc, phân loại nguồn, đồng loạt, cờ số từng báo sai;
- lớp EMSR848 và bản lưu mưa, sinh bằng `data/tools/` (mới);
- dựng lại bằng chứng khi vị trí đổi;
- bốn câu gọi lại, giá trị `nguoi_tai_cho`;
- danh sách cần gọi lại `GET /api/callback-queue` (mới).

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript cho chip nhãn xác minh và lời nhắc ở bàn trực (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`EvidenceItem`, `Incident`, cấu hình qua pydantic-settings); FastAPI (`/api/incidents`, lệnh ghi gọi lại; GĐ1 thêm `/api/callback-queue`); LangGraph 1.3 (nút gộp của đồ thị tiếp nhận gọi `step_fuse`, thuộc F03; F10 không sửa đồ thị); Next.js + shadcn/ui (chip ở bàn trực)

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` (GĐ0); sổ bằng chứng nằm trong `Incident.evidence`; bảng `evidence` ở `infra/db/schema.sql:201-213` cho GĐ1. Lớp ngập là tệp `data/reference/flood_zones.geojson` (tổng hợp); GĐ1 thêm `data/reference/flood_zones_emsr848.geojson` (mới) và `data/reference/rainfall_s1.json` (mới)

**Kiểm thử (Testing)**: pytest `backend/tests/test_evidence.py` (mới), `backend/tests/test_center_flow.py`, `backend/tests/test_api.py`, `backend/tests/test_triage.py`, `backend/tests/test_replay.py`, `backend/tests/test_state_machine.py`, `backend/tests/test_dedup.py`; GĐ1 thêm Playwright `web/e2e/evidence.spec.ts` (mới). F10 không gọi LLM nên không cần ca promptfoo

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (`CUUNAN_MODE=OFFLINE`, `CUUNAN_LLM_PROVIDER=none`); CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: dựng sổ và tính C cho một tin ≤ 10 ms trên laptop demo, không gọi mạng [Mục tiêu]; xét điểm trong vùng với lớp EMSR848 đã đơn giản hóa ≤ 5 ms mỗi điểm [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); C không quyết mức (AG2, I3); chỉ gọi lại mới xác minh (I2); không trình bày số minh họa như thật (AG8); không dữ liệu cá nhân thô trong nhật ký (AG6, F02); đóng băng mã 16:00 ngày 11/12/2026, nên GĐ0 không sửa `domain/` (thuộc F01) và không đổi luật tính mạng (thuộc F11); `fusion/dedup.py` có việc của F09 trong cùng ngày (hàm `_score`), nên F10 chỉ sửa dòng 217 và thêm một tham số trong `new_incident` (224-237)

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 có 77 tin tổng hợp, 52 sự vụ theo nhãn, 59 sự vụ khi phát lại bằng bộ quy tắc; lớp tổng hợp 10 đa giác; 8 loại bằng chứng, 5 thành phần C, 4 giá trị nhãn xác minh; GĐ1 thêm S2 giữ riêng (F24) và lớp EMSR848 vùng Tuy Hòa

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/fusion/evidence.py:18` | Trọng số C: 0,20 / 0,30 / 0,20 / 0,15 / 0,30 / 0,30 | Không đổi trọng số |
| `backend/src/cuunan/fusion/evidence.py:21-68` | `evidence_for_report` | Dòng 45 ghi nguồn "lớp ngập synthetic"; dòng 37 chỉ thêm vùng ngập khi chưa có; dòng 55 ghi tên thư viện; bằng chứng tin báo (25-32) không ghi chia sẻ lại |
| `backend/src/cuunan/fusion/evidence.py:71-78` | `callback_evidence` | GĐ1 thêm bốn câu trả lời |
| `backend/src/cuunan/fusion/evidence.py:81-108` | `credibility()` | Dòng 85 tính mọi vùng ngập; dòng 87-91 lấy lần gọi lại cuối, kể cả "chưa liên lạc được"; `weight` không được đặt ở đâu |
| `backend/src/cuunan/fusion/dedup.py:201-237` | `merge_into`, `new_incident` | Dòng 217 đếm nguồn theo khóa liên lạc, tính cả tin chia sẻ lại; `new_incident` không đặt số nguồn nên luôn là 1 (mặc định ở `domain/models.py:208`) |
| `backend/src/cuunan/geo/coords.py:58-93` | `FloodLayer.load`, `zone_at` | Chưa đọc `source_type`, nguồn cấp, thời điểm ảnh, vùng phủ |
| `backend/src/cuunan/domain/models.py:148-161` | `EvidenceItem` + validator kết quả gọi lại | Thuộc F01; GĐ0 dùng trường `weight` có sẵn |
| `backend/src/cuunan/domain/models.py:218-223` | `has_successful_callback` | Đủ cho I2; không dùng làm nhãn hiển thị |
| `backend/src/cuunan/domain/state_machine.py:66-68` | Kiểm I2 trong `transition()` | Đúng; không đọc C |
| `backend/src/cuunan/service/center.py:274-306` | `step_fuse`: dựng sổ, thêm bằng chứng | Không đổi |
| `backend/src/cuunan/service/center.py:322-366` | `_retriage`: tính C, ghi `TRIAGE` có `credibility_parts`, chuyển `TRIAGED` | Không đổi ở GĐ0 (F01, F11, F18 đang sửa vùng 328-342: lỗi hệ thống tự hạ P1 khi xếp lại). Vế "P1 không tự hạ" của AC-F10-10, AC-F10-21 dựa vào bản sửa đó |
| `backend/src/cuunan/service/center.py:529-568` | `record_callback` | Chuyển `CONFIRMED` chỉ khi `UNCONFIRMED` (546-547); ghi chú vào nhật ký nguyên văn (535-543, F02 che) |
| `backend/src/cuunan/service/center.py:570-598` | `set_location` | Không dựng lại bằng chứng vùng ngập (GĐ1, T034) |
| `backend/src/cuunan/service/views.py:10-69` | `incident_view` | Thêm `verification`, `verification_vi` |
| `backend/src/cuunan/triage/scoring.py:58-66`, `222-230`, `274-279` | Vùng ngập làm luật tính mạng; sàn P1 trước nhánh C thấp; `sort_key` | Thuộc F11; F10 không sửa |
| `web/src/lib/vocab.ts:39`, `122-138` | Nhãn trạng thái, loại bằng chứng, kết quả gọi lại | Thêm `VERIFICATION_VI` |
| `web/src/components/console/queue.tsx:244-248` | Chip trên hàng đợi | Thêm chip nhãn xác minh |
| `web/src/components/console/incident-detail.tsx:108`, `198-217` | C và sổ bằng chứng ở chi tiết | Thêm chip; trọng số 0 đã ẩn sẵn |
| `web/src/components/console/incident-actions.tsx:164` | Lời nhắc ở ô ghi gọi lại | Hứa chuyển "Đã xác minh" sai |
| `data/reference/flood_zones.geojson` | 10 đa giác S1-FZ-01…10, `source` = `synthetic` | Không có `source_type`, nên bị coi là tổng hợp (đúng ý) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | GĐ0 không thêm phụ thuộc. GĐ1: công cụ chuyển lớp EMSR848 và lưu sẵn mưa viết bằng thư viện chuẩn và các gói đã có. Nếu đội cần thư viện hình học ngoài, gói đó phải là MIT, Apache-2.0 hoặc BSD và nằm trong `data/tools/`, không nằm trong `backend/` (xem research.md R-05). Dữ liệu EMSR848 và dữ liệu mưa là dữ liệu, không phải phụ thuộc mã; giấy phép và câu ghi công của chúng do Vai A kiểm (T029) | T029, T051 |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F10 không tạo hành động có hậu quả. Đánh dấu xác minh là lệnh của người ghi gọi lại (I2, `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback`). Bác bỏ sau "sai thông tin" do người duyệt làm qua F13 và POL-005 (`backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case`). Cờ GĐ1 không đổi mức hay trạng thái (T038) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `EvidenceItem` có validator kết quả gọi lại (`backend/src/cuunan/domain/models.py:158`, `backend/tests/test_models.py::test_callback_evidence_consistency`). `VerificationStatus` (mới) là kiểu liệt kê, chỉ tính từ sổ (T002, T003). GĐ1: `SourceTally`, `SourceFlag`, `CallbackAnswers` (mới) có validator ở data-model.md mục 4–7 (T036, T040) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F10 không thêm chuyển. `record_callback` chuyển qua `_walk` → `transition()` (`backend/src/cuunan/service/center.py:198-200`, `546-547`); `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; kiểm thêm bằng `backend/tests/test_center_flow.py::test_callback_before_triage_confirms` (T013) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | C do công thức tất định (`backend/src/cuunan/fusion/evidence.py:81-108`). Sàn P1 đi trước C (`backend/src/cuunan/triage/scoring.py:222-230`, `backend/tests/test_triage.py::test_p1_floor_holds_even_with_low_confidence_and_credibility`). Quét mọi C bằng `backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility` (T008) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F10 không gửi tin, không giao đội, không xuất báo cáo, không gọi dịch vụ ngoài khi vận hành. Tin "đã an toàn" sau gọi lại là việc của F13 và F16 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một bản ghi `CALLBACK` mỗi lần gọi lại (`backend/src/cuunan/service/center.py:535-543`). Thành phần C nằm trong bản ghi `TRIAGE`. Kiểm "đúng một bản ghi" bằng `backend/tests/test_center_flow.py::test_callback_on_triaged_marks_verified_without_transition` (T014). GĐ1: một bản ghi cho mỗi cờ và mỗi lần thay bằng chứng (T024, T034) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Sổ và C tính trên máy, không gọi mạng. Lớp tổng hợp ghi rõ là minh họa (`backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted`, T004). Bằng chứng GĐ1 ghi "bản lưu" kèm thời điểm (T026, T027). Mọi chỉ tiêu trong spec gắn [Mục tiêu] hoặc [Đã đo] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | F10 không gọi API ngoài. Đếm nguồn chỉ dùng `contact_ref` đã che (`backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`). Ghi chú gọi lại hiện được ghi nguyên văn vào nhật ký; F02 che trong GĐ0 (T026 của F02, hàm che chữ tự do gọi trong lúc ghi nhật ký), F10 kiểm lại bằng `backend/tests/test_center_flow.py::test_callback_note_masked_in_ledger` (T049). Bốn câu trả lời GĐ1 được che trước khi ghi (T036) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | GĐ0 không thêm phụ thuộc; CI chạy `tools/check_licenses.py`. Giấy phép dữ liệu EMSR848 và dữ liệu mưa do Vai A kiểm trước khi đưa vào repo (T029) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Không thuật ngữ cấm (bộ kiểm `tools/check_specs.py`); khai báo bản nháp và mã ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T046, T051) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/010-evidence-credibility/tasks.md`; mỗi phase đặt "Kiểm thử" trước "Cài đặt"; F10 không dùng LLM nên không cần ca promptfoo |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F10-05, AC-F10-07, AC-F10-09, AC-F10-19 dùng tin không dấu, teencode và tên huyện cũ ("Tay Hoa"). Nguồn bằng chứng đổi sang tiếng Việt, kiểm bằng `backend/tests/test_evidence.py::test_synthetic_flood_zone_labelled_and_not_counted` (T004, T006). Nhãn xác minh tiếng Việt có dấu, kiểm bằng `backend/tests/test_api.py::test_queue_marks_unverified_life_case` (T007, T010, T011) |

**Kiểm lại sau Phase 1**: 10/12/2026, giữ nguyên kết luận. Thiết kế Phase 1 không đổi hợp đồng chung ở `domain/` trong
GĐ0. Phần thêm vào gồm: một kiểu liệt kê trong mô-đun F10; hai trường trong `incident_view`; trọng số trên
`EvidenceItem.weight` có sẵn; một hàm đếm nguồn. Giá trị `nguoi_tai_cho` (GĐ1) cần chủ F01 duyệt.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/010-evidence-credibility/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0
├── data-model.md      # Phase 1
├── quickstart.md      # Phase 1
├── contracts/
│   ├── credibility-function.md   # evidence_for_report, credibility, verification_status, count_independent_sources
│   └── evidence-api.md           # /api/incidents (verification), lệnh ghi gọi lại, /api/callback-queue (GĐ1)
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/fusion/evidence.py        # sửa: nguồn tiếng Việt, trọng số, VerificationStatus, latest_informative_callback,
                                             #      count_independent_sources; GĐ1 bằng chứng mưa
backend/src/cuunan/fusion/dedup.py           # sửa: dòng 217 và new_incident gọi count_independent_sources (không chạm _score)
backend/src/cuunan/geo/coords.py             # sửa: FloodZone đọc source_type; GĐ1 nguồn cấp, thời điểm ảnh, vùng phủ
backend/src/cuunan/service/views.py          # sửa: verification, verification_vi
backend/src/cuunan/fusion/sources.py         # (mới, GĐ1) khóa người quan sát gốc, SourceTally, đồng loạt, số từng báo sai
backend/src/cuunan/service/center.py         # sửa ở GĐ1: set_location dựng lại bằng chứng; bốn câu gọi lại; xác nhận tại chỗ
backend/src/cuunan/api/main.py               # sửa ở GĐ1: /api/callback-queue (mới), /api/meta có trọng số C
backend/src/cuunan/api/schemas.py            # sửa ở GĐ1: CallbackAnswers (mới) trong CallbackIn
backend/src/cuunan/config.py                 # sửa ở GĐ1: ngưỡng đồng loạt, ngưỡng mưa, tệp lớp ngập
backend/src/cuunan/domain/enums.py           # sửa ở GĐ1 (chủ F01 duyệt): EvidenceType.NGUOI_TAI_CHO
infra/db/schema.sql                          # sửa ở GĐ1: giá trị nguoi_tai_cho trong evidence_type
data/tools/build_flood_layer.py              # (mới, GĐ1) EMSR848 → lớp lưu sẵn
data/tools/cache_rainfall.py                 # (mới, GĐ1) lưu sẵn mưa 6 giờ theo xã
data/reference/flood_zones_emsr848.geojson   # (mới, GĐ1)
data/reference/rainfall_s1.json              # (mới, GĐ1)
backend/tests/test_evidence.py               # (mới) kiểm thử đơn vị của sổ bằng chứng và C
backend/tests/test_center_flow.py            # sửa: gọi lại trước, sau bước xếp mức; GĐ1 ghim vị trí, số từng báo sai
backend/tests/test_api.py                    # sửa: verification trên hàng đợi; GĐ1 bốn câu, callback-queue
backend/tests/test_triage.py                 # sửa: quét C
backend/tests/test_replay.py                 # sửa: S1 không cộng điểm từ lớp tổng hợp
web/src/lib/vocab.ts                         # sửa: VERIFICATION_VI
web/src/lib/api/types.ts                     # sửa: IncidentView.verification
web/src/components/console/queue.tsx         # sửa: chip nhãn xác minh
web/src/components/console/incident-detail.tsx   # sửa: chip nhãn xác minh
web/src/components/console/incident-actions.tsx  # sửa: lời nhắc; GĐ1 bốn câu
web/src/components/console/callback-queue.tsx    # (mới, GĐ1)
web/e2e/evidence.spec.ts                     # (mới, GĐ1)
```

**Quyết định cấu trúc**: theo bảng mô-đun ở `docs/kien-truc/README.md` mục 3, mọi logic sổ bằng chứng và C nằm trong
`backend/src/cuunan/fusion/` (`fusion/` thuộc F09, F10). Nhãn xác minh là hàm thuần tính từ sổ, đặt trong
`fusion/evidence.py`. Nhờ vậy GĐ0 không phải sửa `domain/` của F01 trước giờ đóng băng. GĐ1, nếu cần lưu nhãn vào lược
đồ, F01 chuyển kiểu này vào `domain/enums.py`. Phần đếm nguồn của GĐ1 tách ra `fusion/sources.py` để không phình
`evidence.py` và không chạm `dedup.py` của F09 ngoài một dòng.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01: luồng thật không vào được `CONFIRMED`; thêm chuyển mới hay dùng nhãn xác minh tách riêng.
- R-02: thành phần gọi lại của C và lần "chưa liên lạc được".
- R-03: lớp tổng hợp: bỏ, giữ nguyên, hay giữ mà không tính; ảnh hưởng tới luật tính mạng và nhánh C thấp.
- R-04: cách phân loại vùng (thuộc tính `source_type`, mặc định tổng hợp).
- R-05: sản phẩm EMSR848 (vùng Tuy Hòa, ảnh radar 20/11/2025), cách chuyển, giấy phép, ghi công.
- R-06: dữ liệu mưa lưu sẵn: nguồn, khoảng 6 giờ, ngưỡng.
- R-07: giao thức đo trước và sau trên S1 (tập phát triển).
- R-08: đếm nguồn theo người quan sát gốc, trần khi chỉ có người thân, tin trùng chữ, đồng loạt.
- R-09: cờ số từng báo sai và căn cứ xử lý dữ liệu cá nhân.
- R-10: thứ tự danh sách cần gọi lại.
- Sau phase này không còn điểm cần làm rõ trong spec và plan. Các điểm thuộc quyền trưởng nhóm được ghi ở research.md,
  mục "Câu hỏi cho trưởng nhóm", kèm giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**:
  - `EvidenceItem` (trường, quy tắc trọng số theo loại);
  - các thành phần C và công thức đúng như mã;
  - `VerificationStatus` (mới) và bảng suy nhãn;
  - thuộc tính lớp ngập (`source_type`, nguồn cấp, thời điểm ảnh, vùng phủ);
  - GĐ1: `SourceTally`, `SourceFlag`, `CallbackAnswers` (mới) và trường nhãn kịch bản;
  - chuyển trạng thái F10 dựa vào.
- **contracts/**:
  - `credibility-function.md`: chữ ký và hậu điều kiện của các hàm trong `fusion/evidence.py`;
  - `evidence-api.md`: trường `verification` ở `/api/incidents`, lệnh ghi gọi lại, `/api/callback-queue` (GĐ1), bản
    ghi `CALLBACK` và `TRIAGE`.
- **quickstart.md**: lệnh kiểm chứng ở chế độ OFFLINE lấy từ `AGENTS.md` mục 8, kèm kết quả mong đợi.
- Phần đang làm ở nhánh khác: gợi ý địa chỉ và vị trí ứng viên trực tuyến chỉ có ở ONLINE, đang làm — nhánh
  feat/goong-geo. Đây là "nhánh tích hợp địa chỉ trực tuyến" mà spec nhắc tới. F10 không làm lại phần đó. Khi cán bộ
  chọn vị trí từ nhánh đó, bằng chứng vùng ngập được dựng lại như với ghim tay (T034).
