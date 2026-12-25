# Kế hoạch triển khai (Implementation Plan): F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Nhánh**: `spec/F19-operating-modes` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/019-operating-modes/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, V, VI,
VII, VIII, XI, XII); ADR-0006 (chạy ngoại tuyến, nhãn nguồn); `docs/kien-truc/README.md` mục 7; README của bộ spec mục
4.1 và 8.1 (D5, D8)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Ba chế độ đã có trong mã nhưng chỉ đọc một lần từ cấu hình lúc khởi động (`Settings.mode`, mặc định OFFLINE). Chế độ chỉ
tác động ở hai chỗ của dịch vụ trích xuất: OFFLINE chặn mô hình đám mây, và chỉ ONLINE được leo lên mô hình lớn. Lỗi mô
hình đã rơi về bộ quy tắc và lý do đã nằm trong bản ghi EXTRACT.

GĐ0 không đổi mã chạy demo. Việc của GĐ0 là khóa hành vi đã có bằng kiểm thử: S1 chạy hết ở OFFLINE dưới một fixture chặn
kết nối ra ngoài; tin không mất khi mô hình đám mây hỏng; tin không dấu vẫn vào hàng đợi. Cộng thêm một lần đo mô hình
cục bộ trên laptop demo trong buổi diễn tập rút mạng.

GĐ1 làm phần còn thiếu:

- trạng thái chế độ lúc chạy `ModeState`, mọi nơi đọc cùng một giá trị;
- loại hành động mới `DOI_CHE_DO`, luật POL-013 (quyền theo hướng đổi), API đổi chế độ kiểu so rồi đặt, bản ghi
  `MODE:KHOI_DONG`, `MODE:DOI`, `MODE:XUNG_DOT`, và công tắc trên bàn trực;
- bộ theo dõi kết nối tự hạ về OFFLINE sau ba lần dò lỗi, không tự nâng;
- phân đường theo độ dài tin ở DEGRADED;
- cổng dịch vụ bản đồ của nhánh `feat/goong-geo` đọc chế độ lúc chạy.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho công tắc và thanh trạng thái

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 cho hợp đồng `ProposedAction` và lệnh đổi chế độ; FastAPI + SSE
(`sse-starlette`, đã có) cho `/api/mode` và sự kiện `mode.changed`; httpx (đã có) cho nhịp dò kết nối; thư viện chuẩn
`threading`, `socket` (fixture chặn mạng trong kiểm thử); Next.js + TanStack Query (đã có) cho công tắc

**Lưu trữ (Storage)**: chế độ lúc chạy giữ trong bộ nhớ của tiến trình (`ModeState`, mới); khởi động lại luôn về chế độ
cấu hình (AC-F19-10). Lịch sử đổi chế độ nằm trong nhật ký quyết định của F02, không có kho riêng

**Kiểm thử (Testing)**: pytest `backend/tests/`: các tệp mới `test_mode_offline_s1.py`, `test_mode_cloud_failure.py`,
`test_mode_unaccented.py`, `test_mode_local_model.py` (GĐ0); `test_mode_state.py`, `test_mode_api.py`,
`test_mode_inflight.py`, `test_mode_monitor.py`, `test_mode_degraded.py`, `test_mode_geo_gate.py`,
`policy/test_pol_013_mode_change.py` (GĐ1). Playwright `web/e2e/mode-switch.spec.ts`, `web/e2e/mode-auto.spec.ts` (mới,
GĐ1). Không có ca promptfoo: F19 không đổi lời nhắc

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: nhãn chế độ trên mọi màn hình đổi ≤ 2 giây sau lệnh đổi [Mục tiêu]; tin chưa
có trong bộ đệm ở OFFLINE trích xuất bằng mô hình cục bộ ≤ 60 giây trên laptop demo [Mục tiêu]; bộ theo dõi kết nối hạ
chế độ ≤ 60 giây sau khi mất mạng với nhịp dò 15 giây [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); OFFLINE không mở kết nối nào ra ngoài (AG6, CC-08); không thêm phụ thuộc;
mã đóng băng lúc 16:00 11/12 nên GĐ0 chỉ thêm kiểm thử; demo 12/12 chạy cố định ở OFFLINE (D8); không đổi dạng chuẩn hóa
của nhật ký (F02)

**Quy mô/Phạm vi (Scale/Scope)**: một tiến trình máy chủ, một xã; kịch bản S1 có 77 tin; vài lần đổi chế độ mỗi buổi diễn
tập

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/config.py:19-24` | `OperatingMode` ONLINE, DEGRADED, OFFLINE | Chú thích DEGRADED ghi "LLM đám mây qua 4G" |
| `backend/src/cuunan/config.py:38` | `mode` mặc định OFFLINE, đọc một lần khi khởi động | Không đổi được lúc chạy |
| `backend/src/cuunan/extraction/service.py:161-193` | `_llm_fields`: bộ đệm trước; OFFLINE chặn nhà cung cấp không phải cục bộ (:171); POL-003 trước khi gọi đám mây (:173-182); leo mô hình lớn chỉ ở ONLINE (:186); `LlmError` rơi về bộ quy tắc (:190-191) | Chỉ một máy khách, nên ONLINE hỏng thì rơi thẳng về bộ quy tắc, chưa có đường mô hình cục bộ. DEGRADED chỉ là "không phải ONLINE" |
| `backend/src/cuunan/service/center.py:105-113` | `make_llm_client` tạo đúng một máy khách theo `llm_provider` | GĐ1 cần thêm máy khách cục bộ cho DEGRADED |
| `backend/src/cuunan/service/center.py:252-272` | `step_extract` ghi bản ghi EXTRACT có `source`, `llm_error`, `escalated` | Chưa có chế độ đã dùng trong payload |
| `backend/src/cuunan/domain/models.py:295-310` | `ProposedAction.action` là `Literal` sáu loại | Chưa có `DOI_CHE_DO` |
| `backend/src/cuunan/policy/engine.py:27-35` | `RULES` sáu luật, `POLICY_VERSION`; ghi `POLICY:*` khi không phải CHO_PHEP | POL-007 (nhánh bản đồ), POL-008 đến POL-011 (F18), POL-012 (F32) đã được giữ số; F19 lấy POL-013 |
| `backend/src/cuunan/api/main.py:90-108` | `/health` trả `mode`, `llm_provider` | Không báo khi chế độ yêu cầu không đạt (ONLINE mà không có máy khách đám mây) |
| `backend/src/cuunan/api/deps.py:27-37` | `get_actor` đọc `X-Actor-Id`, `X-Actor-Role` (bản demo, không phải xác thực) | F26 thay bằng đăng nhập ở GĐ1; POL-013 chỉ đọc vai |
| `backend/src/cuunan/store/memory.py:38-47` | `emit`, `events_since` cho luồng sự kiện `/api/events` | Dùng cho sự kiện `mode.changed` |
| `web/src/components/app-header.tsx:46-51` | Thanh trạng thái hiện chế độ từ `/health` | `useHealth` hỏi lại mỗi 5 giây (`web/src/lib/api/queries.ts:48-54`), chậm hơn mục tiêu 2 giây; chưa có công tắc |
| `backend/tests/conftest.py:79-87` | Fixture `settings` chạy OFFLINE, không mô hình | Không có fixture chặn kết nối ra ngoài |
| `backend/tests/test_extraction_service.py` | `test_live_then_cached` (:45), `test_llm_failure_falls_back_to_rules` (:63), `test_cloud_llm_not_called_offline` (:69) | Chỉ kiểm từng tin, chưa kiểm cả S1 |
| `backend/src/cuunan/geo/service.py` (nhánh `feat/goong-geo`, PR #16) | `configured()` đọc `s.mode`; DEGRADED chỉ gọi khi `geo_live_in_degraded` (mặc định tắt) | Đọc chế độ cấu hình nên công tắc lúc chạy chưa có hiệu lực |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới: chặn mạng trong kiểm thử bằng thư viện chuẩn; nhịp dò dùng httpx đã có | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Đổi chế độ do người có vai bấm, có xác nhận và lý do; hệ thống chỉ được hạ, nâng lại cần `chi_huy` hoặc `quan_tri`: `backend/tests/policy/test_pol_013_mode_change.py::test_role_direction_matrix` (T007) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Loại `DOI_CHE_DO` thêm vào `ProposedAction` cùng kiểm thử hợp đồng (T012); lệnh `ModeChangeRequest` strict có validator ở data-model.md mục 2 |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F19 không đổi trạng thái sự vụ; chế độ là trạng thái toàn cục, không phải trạng thái sự vụ |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Chế độ và đường trích xuất do mã quyết (độ dài tin, chế độ); LLM không chọn chế độ: `backend/tests/test_mode_degraded.py::test_degraded_routes_by_length` (T023) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Đổi chế độ qua `PolicyEngine.check` với POL-013; người bấm chính là người quyết nên không cần `interrupt()`; lệnh mang `from_mode` để không áp hai lần: `backend/tests/test_mode_api.py::test_concurrent_switch_one_wins` (T008) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Đúng một `MODE:DOI` hoặc `MODE:XUNG_DOT` mỗi lệnh; `verify()` hợp lệ sau mọi lần đổi: `backend/tests/test_mode_api.py::test_commander_switch_logs_one_entry` (T008) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | `backend/tests/test_mode_offline_s1.py::test_s1_offline_no_network` (T001); nhãn chế độ trên mọi màn hình: `web/e2e/mode-switch.spec.ts` (T010); mọi số trong spec và plan gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | OFFLINE không mở kết nối ra ngoài (T001); POL-003 giữ nguyên ở mọi chế độ; lý do đổi chế độ đi qua bộ che chữ tự do của F02 trong `append()`; bản ghi `MODE:*` không có trường cá nhân (data-model.md mục 6) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/pyproject.toml` và `web/package.json` không đổi danh sách phụ thuộc (bảng trên) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế từ mã của repo và ADR-0006; khai báo AI ở T028 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận ở tasks.md có đủ 18 AC; mỗi story viết kiểm thử trước cài đặt |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Công tắc và hộp xác nhận tiếng Việt có dấu (T017); tin không dấu và tên xã cũ: `backend/tests/test_mode_unaccented.py::test_unaccented_old_commune_offline_not_dropped` (T003) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm phụ thuộc,
không thêm trường cá nhân, không đổi dạng chuẩn hóa nhật ký.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/019-operating-modes/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1
│   └── mode-api.md
├── checklists/
│   └── requirements.md
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/modes/__init__.py                       (mới, GĐ1)
backend/src/cuunan/modes/state.py                          (mới, GĐ1) ModeState
backend/src/cuunan/modes/monitor.py                        (mới, GĐ1) bộ theo dõi kết nối
backend/src/cuunan/policy/rules/pol_013_mode_change.py     (mới, GĐ1)
backend/src/cuunan/domain/models.py                        thêm DOI_CHE_DO
backend/src/cuunan/extraction/service.py                   đọc ModeState; phân đường DEGRADED
backend/src/cuunan/service/center.py                       MODE:KHOI_DONG; mode trong EXTRACT
backend/src/cuunan/api/main.py                             /api/mode; mode_note ở /health
backend/src/cuunan/geo/service.py                          (sau khi gộp feat/goong-geo) đọc ModeState
backend/tests/test_mode_*.py                               (mới)
backend/tests/policy/test_pol_013_mode_change.py           (mới)
web/src/components/mode-switch.tsx                         (mới, GĐ1)
web/src/components/app-header.tsx                          lý do và giờ đổi
web/e2e/mode-switch.spec.ts, web/e2e/mode-auto.spec.ts     (mới, GĐ1)
```

**Quyết định cấu trúc**: chế độ là mối quan tâm chung của nhiều mô-đun (trích xuất, bản đồ, giao diện), nên đặt ở gói
riêng `modes/` thay vì trong `extraction/`, đúng cách `docs/kien-truc/README.md` mục 2 tách mô-đun theo trách nhiệm. Luật
chính sách theo quy ước một tệp một luật của `policy/rules/`.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: ba câu làm rõ và giả định mặc định (quyền theo hướng đổi; DEGRADED ở GĐ0; mô hình cục bộ chậm).
- R2: chế độ lúc chạy nằm ở đâu (`ModeState` hay sửa `Settings`).
- R3: hai lệnh đổi cùng lúc (so rồi đặt theo `from_mode`).
- R4: ghi chế độ vào nhật ký (bản ghi khởi động, bản ghi đổi, khóa `mode` trong EXTRACT).
- R5: chặn kết nối ra ngoài trong kiểm thử không thêm phụ thuộc.
- R6: DEGRADED ở GĐ1 và ngưỡng độ dài tin.
- R7: tự hạ về đâu, khi nào được nâng lại.
- R8: dịch vụ bên thứ ba và cờ `geo_live_in_degraded`.
- R9: số luật POL-013 và story công tắc sang GĐ1.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `ModeState`, lệnh `ModeChangeRequest`, loại hành động `DOI_CHE_DO`, bảng quyền POL-013, bản ghi
  `MODE:*`, khóa cấu hình mới.
- **contracts/**: `mode-api.md` gồm `GET /api/mode`, `POST /api/mode`, sự kiện `mode.changed`, trường mới ở `/health`.
- **quickstart.md**: GĐ0 chạy kiểm thử chặn mạng và phát S1 ở OFFLINE; GĐ1 đổi chế độ bằng API, xem nhật ký, giả lập
  mất mạng.
