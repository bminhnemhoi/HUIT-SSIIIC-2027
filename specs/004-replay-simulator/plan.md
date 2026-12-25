# Kế hoạch triển khai (Implementation Plan): F04 — Trình phát lại kịch bản thảm họa

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/004-replay-simulator/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006
(offline-first), ADR-0008 (nhật ký chuỗi băm), ADR-0001 (supervisor tất định)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F04 đã có lõi chạy được: `backend/src/cuunan/replay/` nạp S1 (77 tin), phát ở tốc độ chỉnh được bằng một luồng nền,
đặt đồng hồ của `CommandCenter` theo giờ kịch bản, tiêm qua `CommandCenter.ingest` (cùng cổng với form web) và gọi
`tick()` sau mỗi tin; API có `GET/POST /api/replay…` và bàn trực có màn Diễn tập. GĐ0 còn năm việc kỹ thuật: (1)
tiêm với `Channel.REPLAY` thay vì kênh gốc mô phỏng; (2) sửa lỗi hai luồng cùng sống sau `stop()` rồi `start()`
(cờ dừng dùng chung, `join(timeout=5)`); (3) từ chối phát trên kho đã dùng hoặc khi đồng hồ sẽ lùi; (4) đưa
`dataset_role` và `label_review_status` vào bảng chỉ số; (5) kiểm thử cho ba tiêu chí GĐ0 cộng thanh kiểm "không tự
hạ P1" trên S1 và bước bộ kiểm kịch bản trong CI. GĐ1 mở rộng `evaluate.py` thành bộ chấm đủ trường (chấm theo ảnh
chụp mức lúc tin đến), thêm mã hộ, S2 và S4 giữ riêng có sổ đóng băng, S3 hiệu chuẩn, và điều khiển diễn tập (tạm dừng, tua,
đồng hồ chạy tiếp, phiên mới, kiểm vai `quan_tri`). Không thêm phụ thuộc mới.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript cho màn Diễn tập (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: thư viện chuẩn (`threading`, `time`, `json`, `hashlib`, `socket` cho kiểm thử chặn mạng); Pydantic v2 (`RawMessage`, `ReplayIn`); FastAPI cho lệnh điều khiển; Next.js + TanStack Query cho màn Diễn tập (đã có)

**Lưu trữ (Storage)**: kịch bản là tệp JSONL và JSON trong `data/scenarios/<mã>/`; kho bộ nhớ `backend/src/cuunan/store/memory.py` (GĐ0); sổ đóng băng `eval/FROZEN.md` do F24 giữ, F04 chỉ đọc (bản 10/12 dự kiến `data/scenarios/frozen.json`, tệp đó không được tạo); bộ đệm LLM `data/cache/llm_cache.json` (đã có)

**Kiểm thử (Testing)**: pytest `backend/tests/` (tệp mới `test_replay_runner.py`, `test_scenario_files.py`, `test_replay_eval.py`); Playwright `web/e2e/dien-tap.spec.ts` (GĐ1); không có ca promptfoo vì F04 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: độ trễ mỗi tin ≤ 1 giây so với lịch ở 60x trên laptop demo [Mục tiêu]; S1 ở 60x chạy khoảng 35 phút (127.251 giây kịch bản chia 60); bộ chấm chấm S1 ≤ 60 giây (GĐ1) [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7, ADR-0006); chỉ dữ liệu tổng hợp, số 0900000xxx (AG6); tiêm qua cổng, không gọi thẳng bước xử lý (AG5); thời điểm nhật ký không lùi trong một phiên (F02); không phụ thuộc mới

**Quy mô/Phạm vi (Scale/Scope)**: S1 77 tin, 52 sự vụ vàng, 4 kênh mô phỏng (zalo 37, sms 17, web 15, tổng đài 8), độ lệch 1.555–127.251 giây, khoảng cách nhỏ nhất 272 giây; GĐ1 tổng S1–S4 300–1.000 tin [Mục tiêu], đếm ngày 24/12/2026 được 414

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/replay/scenario.py` | Nạp kịch bản, sắp theo `(t_offset_s, msg_id)`, `Scenario.at()` | Dòng 77 dùng `CHANNEL_MAP` nên tin mang kênh gốc mô phỏng; chưa đọc `dataset_role` |
| `backend/src/cuunan/replay/runner.py` | `ReplayRunner`: `run_sync` (không chờ), `start` (luồng nền), `stop`, đồng hồ kịch bản | `_stop` là một `Event` dùng chung, `stop()` chỉ `join(timeout=5)` rồi đặt `running=False`, `start()` xóa cờ: hai luồng cùng sống được; đồng hồ đứng yên sau khi phát xong; không ghi độ trễ |
| `backend/src/cuunan/replay/evaluate.py` | Bộ chấm bản đầu, chấm theo trạng thái cuối | Thiếu F1 hiểm họa, số người, xu hướng nước, người báo là nạn nhân; thiếu tỷ lệ phân loại thiếu P1; không ghi vai trò tập |
| `backend/src/cuunan/replay/cli.py` | Lệnh `cuunan-replay` | Cờ `--warm-cache` khai mà không dùng (bộ đệm vẫn được ghi khi `--provider ollama`); trả 1 khi có lỗi tiêm |
| `backend/src/cuunan/api/main.py` | `GET /api/replay`, `POST /api/replay/start` (409), `POST /api/replay/stop` | Chưa kiểm vai; `stop` trả trạng thái ngay cả khi luồng cũ chưa ngừng |
| `backend/src/cuunan/service/center.py` | `ingest()` (che số, `MSG:RECEIVED`), `tick()` (I4, I5), `set_clock()`, `_send()` | Tin phản hồi đi theo kênh của tin đầu (dòng 381) nên cần kênh `replay` để không ra kênh thật |
| `backend/src/cuunan/store/memory.py` | Kho bộ nhớ, `emit()` có `_seq` | GĐ1 phiên mới phải giữ `_seq` |
| `data/tools/check_scenario.py` | Bộ kiểm kịch bản (thư viện chuẩn) | Ngày 24/12/2026: S1–S4 ĐẠT, chạy trong CI; kiểm `household_id` từ T030, S2 và S4 chỉ bị cảnh báo vì đã đóng băng trước khi có trường này |
| `web/src/components/console/replay-view.tsx` | Màn Diễn tập: 60x, 600x, 2000x; bắt đầu, dừng | Dặn "khởi động lại backend"; chưa hiện lời 409 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới; Cohen's kappa và băm SHA-256 viết bằng thư viện chuẩn | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Trình phát không gửi, không giao, không xuất ra ngoài; tin phản hồi của sự vụ phát lại mang kênh `replay` và dừng ở hộp thư đi nội bộ (T010, `backend/tests/test_replay_runner.py::test_injected_messages_use_replay_channel_and_gate`); GĐ1 lệnh điều khiển đòi `chi_huy` hoặc `quan_tri` (T046, `backend/tests/test_replay_rehearsal_api.py::test_denied_control_is_logged`) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Tin tiêm thành `RawMessage` (`backend/src/cuunan/domain/models.py`, giờ có múi giờ, 1–4000 ký tự); đầu vào kịch bản qua `data/tools/check_scenario.py` (T018, `backend/tests/test_scenario_files.py::test_s1_passes_scenario_checker`); bảng chỉ số theo `contracts/replay-cli.md` |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Trình phát chỉ gọi `CommandCenter.ingest` và `tick()`, không gọi `transition()` hay gán `state`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | F04 không dùng LLM, không quyết ưu tiên hay phân công; AC-F04-14 chỉ là thanh kiểm hồi quy cho F11 |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | Trình phát không có tác dụng phụ ra ngoài hệ thống; tin phản hồi sinh từ sự vụ phát lại vẫn qua POL-002 trong `CommandCenter._send` như mọi tin và không rời hộp thư đi nội bộ |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi tin tiêm có một `MSG:RECEIVED` (`backend/src/cuunan/service/center.py:214-236`); T014 chặn thời điểm lùi, kiểm ở `backend/tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock`; GĐ1 phiên mới giữ chuỗi cũ kiểm chứng được (T047) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | `backend/tests/test_replay.py::test_s1_scenario_safety_bar` chạy bằng bộ quy tắc; T012 chặn mạng (`backend/tests/test_replay_runner.py::test_s1_replays_with_network_blocked`); bảng chỉ số có `extraction_sources` và (T019) vai trò tập; mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Chỉ dữ liệu tổng hợp; cổng che số trước khi lưu (`backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`); T007 kiểm số 0900000123 chỉ còn khóa liên lạc; bảng chỉ số chỉ chứa mã tin kịch bản |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc (bảng trên); `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Kịch bản do đội sinh bằng `data/tools/build_s1.py` và quy trình tạo kịch bản của dự án; T050, T052 ghi `docs/KHAI-BAO-SU-DUNG-AI.md` |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận 25 AC ở `specs/004-replay-simulator/tasks.md`; mỗi story có "Kiểm thử (viết trước)"; S2, S4 đã đóng băng ngày 24/12/2026 và bộ chấm từ chối khi lệch sổ (T033, `backend/tests/test_scenario_files.py::test_held_out_scenarios_match_the_register`, `backend/tests/test_replay_frozen.py::test_scorer_refuses_when_a_held_out_file_differs_from_the_register`); việc đóng băng diễn ra sau hai lần đo thăm dò ngày 17/12, xem research.md R9 |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F04-06 kiểm tin không dấu, teencode, tên huyện cũ được chuyển nguyên văn (`backend/tests/test_replay_runner.py::test_field_text_is_injected_verbatim`); lời từ chối tiếng Việt có dấu (T014, T015); S1 có tin không dấu và tên đơn vị cũ (`data/scenarios/S1-dong-dak-lak-2025-11/messages.jsonl`) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở `data-model.md` và `contracts/` không thêm
tác dụng phụ ra ngoài, không thêm phụ thuộc và không thêm lời gọi LLM.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/004-replay-simulator/
├── spec.md                    # đặc tả, 25 AC, mục Hiện trạng
├── plan.md                    # tệp này
├── research.md                # Phase 0: các quyết định R1–R8
├── data-model.md              # Phase 1: tin kịch bản, nhãn, tệp mô tả, lượt phát, bảng chỉ số, sổ đóng băng
├── quickstart.md              # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── replay-api.md          # GET/POST /api/replay… (GĐ0) và lệnh GĐ1
│   ├── replay-cli.md          # cuunan-replay và khóa của bảng chỉ số
│   └── scenario-format.md     # định dạng thư mục kịch bản
├── checklists/requirements.md # danh mục tự rà chất lượng spec
└── tasks.md                   # danh sách việc, lịch theo mốc, ma trận AC → kiểm thử
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/replay/scenario.py        # T010 kênh replay, giữ origin_channel; T019 dataset_role
backend/src/cuunan/replay/runner.py          # T011 hàm chờ tiêm được, độ trễ; T014 một lượt duy nhất, từ chối kho đã dùng
                                             # GĐ1: T043 tạm dừng, T044 tua, T045 đồng hồ chạy tiếp, T048 tin trễ
backend/src/cuunan/replay/evaluate.py        # T019 vai trò tập; GĐ1: T024 F1 từng trường, T025 ảnh chụp, T026, T033
backend/src/cuunan/replay/frozen.py          # (mới, GĐ1) T033 so tệp với sổ đóng băng
backend/src/cuunan/replay/cli.py             # in bảng chỉ số (khóa mới theo contracts/replay-cli.md)
backend/src/cuunan/api/main.py               # T014 lời 409 và trạng thái stopping; GĐ1 T046 vai quan_tri, lệnh mới
backend/src/cuunan/api/schemas.py            # GĐ1: SeekIn (mới)
backend/src/cuunan/service/center.py         # GĐ1 T047 phiên diễn tập mới
backend/tests/test_replay_runner.py          # (mới) T006–T009, T012, T013, T036–T038, T040, T041
backend/tests/test_scenario_files.py         # (mới) T018, T027–T029
backend/tests/test_replay_frozen.py          # (mới, GĐ1) T033
backend/tests/test_replay_rehearsal.py       # (mới, GĐ1) T036–T038, T040, T041
backend/tests/test_replay_eval.py            # (mới, GĐ1) T021–T023
backend/tests/test_replay.py                 # T016, T017
backend/tests/test_api.py                    # GĐ1 T039
data/scenarios/S1-dong-dak-lak-2025-11/scenario.json   # thêm dataset_role
data/scenarios/S2-yagi-bac-bo-2024-09/       # (mới, GĐ1) tập giữ riêng, đã đóng băng
data/scenarios/S3-lu-mien-trung-2025-10/     # (mới, GĐ1) tập hiệu chuẩn
data/scenarios/S4-ngap-ha-noi-2025-09/       # (mới, GĐ1) tập giữ riêng, đã đóng băng
eval/FROZEN.md                               # sổ đóng băng, do F24 giữ
data/tools/check_scenario.py                 # GĐ1 T030 kiểm household_id, dataset_role
.github/workflows/ci.yml                     # T020 bước bộ kiểm kịch bản
web/src/components/console/replay-view.tsx   # T015 lời từ chối; GĐ1 T049 nút điều khiển
web/e2e/dien-tap.spec.ts                     # (mới, GĐ1) T042
```

**Quyết định cấu trúc**: giữ mọi mã của F04 trong `backend/src/cuunan/replay/` như bảng mô-đun ở
`docs/kien-truc/README.md` mục 2 và 3; trình phát chỉ chạm `CommandCenter` qua `ingest()`, `tick()`, `set_clock()`
và (GĐ1) một lệnh mở phiên mới, nên không đụng tới đồ thị (F03) hay máy trạng thái (F01). Kiểm thử trình phát tách ra
`test_replay_runner.py` để `test_replay.py` giữ vai thanh an toàn S1 trong CI.

### Thiết kế sửa lỗi GĐ0 (tóm tắt, chi tiết ở research.md)

- **Một lượt duy nhất (T014)**: mỗi lượt có `threading.Event` riêng; `start()` và `stop()` chạy dưới một
  `threading.Lock` của trình phát; `start()` từ chối khi `self._thread` còn `is_alive()`; `stop()` đặt cờ của lượt,
  chờ tối đa 5 giây, và chỉ đặt `running=False` khi luồng đã ngừng, nếu chưa thì trả `stopping=True`. Luồng nền tự
  đặt `running=False` khi thoát.
- **Kho đã dùng, đồng hồ lùi (T014)**: trước khi `_prepare`, từ chối nếu `self._used` (đã có lượt trên trung tâm
  này) hoặc nếu bản ghi nhật ký mới nhất có `at` muộn hơn `scenario.base_time`. Lời từ chối là `RuntimeError` tiếng
  Việt; API giữ ánh xạ sang 409 như hiện nay. `run_sync` (CLI, kiểm thử) dùng cùng phép kiểm.
- **Kênh `replay` (T010)**: `ScenarioMessage` giữ `origin_channel` (kênh gốc mô phỏng) để bộ chấm và giao diện đọc;
  `channel` tiêm luôn là `Channel.REPLAY`. `CHANNEL_MAP` chỉ còn dùng để kiểm giá trị hợp lệ.
- **Hàm chờ tiêm được (T011)**: `ReplayRunner(center, monotonic=time.monotonic, wait=None)`; mặc định chờ bằng
  `Event.wait` của lượt; ghi `max_lag_s` sau mỗi tin.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1 Kênh tiêm: `replay` hay kênh gốc mô phỏng → `replay` (xem Clarifications của spec).
- R2 Phạm vi so khớp của tiêu chí 2 ("trừ mã phiên") và nguồn ngẫu nhiên.
- R3 Sửa lỗi hai luồng cùng sống: khóa và cờ riêng từng lượt so với hàng đợi lệnh.
- R4 Phát lần hai: từ chối (GĐ0) so với làm mới kho (GĐ1).
- R5 Đo độ trễ 1 giây mà không chạy S1 35 phút trong CI: hàm chờ giả cộng một kịch bản nhỏ thời gian thực.
- R6 Kiểm thử OFFLINE: chặn `socket.socket.connect` và `socket.create_connection` trong tiến trình kiểm thử.
- R7 Bộ chấm GĐ1: chấm theo ảnh chụp mức lúc tin đến; giữ khóa cũ.
- R8 Những gì dời sang GĐ1 (tạm dừng, tua, đồng hồ chạy tiếp, cờ `--warm-cache`) và lý do.
- R9 (thêm 24/12/2026) Bộ kịch bản và sổ đóng băng có thật khác bản 10/12: đổi những gì, còn thiếu gì.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu hỏi cho trưởng nhóm có giả định mặc định.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: tin kịch bản, nhãn vàng (thêm `household_id` ở GĐ1), tệp mô tả (thêm `dataset_role`), lượt
  phát (`ReplayStatus` cộng `max_lag_s`, `stopping`; GĐ1 `session_id`, `paused`), bảng chỉ số, sổ đóng băng; ràng
  buộc và validator.
- **contracts/**: `replay-api.md` (lệnh điều khiển, mã lỗi, lời từ chối), `replay-cli.md` (lệnh `cuunan-replay`,
  khóa bảng chỉ số), `scenario-format.md` (thư mục kịch bản và trường).
- **quickstart.md**: lệnh theo `AGENTS.md` mục 8 để kiểm chứng OFFLINE, kết quả mong đợi, cách đo độ trễ ở 60x.
