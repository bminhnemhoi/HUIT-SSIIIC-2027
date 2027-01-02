# Kế hoạch triển khai (Implementation Plan): F31 — Voicebot nhận cuộc gọi tràn

**Nhánh**: `spec/F31-overflow-voicebot` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/031-overflow-voicebot/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M1, sáu quy tắc cứng của voicebot), luồng 2 và bảng tác tử; luật "mỗi kết nối ra
ngoài phải có bản giả lập" ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F20, F11, F06, F09, F10, F08, F12 (PR #20), F05
(PR #23), F16 (PR #24), F18 (PR #19), F02 (PR #18), F01 (PR #17), F26 (PR #11), F19 (PR #10), F30 (PR #35)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F31 thêm gói `backend/src/cuunan/voice/` nối bốn phần đã có thành một cuộc hội thoại an toàn: tổng đài (qua bộ nối mới), nhận dạng giọng
nói của F20, cổng tiếp nhận của F05 và luật tính mạng của F11. Có năm phần:

1. **Bộ nối tổng đài và cổng tràn**: giao diện `TelephonyAdapter` (sự kiện vào `call_offered`, `agent_state`, `utterance`, `dtmf`,
   `hangup`; lệnh ra `answer`, `play`, `stop_playback`, `enqueue_human`, `transfer_to_agent`); `OverflowGate` chuyển cuộc gọi cho người
   khi có cán bộ rảnh, cho bot chỉ khi hàng chờ vượt ngưỡng và bot còn phiên, ghi mỗi quyết định.
2. **Hội thoại tất định**: máy trạng thái hội thoại là bảng chuyển dạng dữ liệu, không mô hình ngôn ngữ; bộ phân loại câu sàng lọc bất
   đối xứng (chỉ ra "không" khi chắc chắn); nhánh "có" hay "không rõ" giữ cuộc gọi ở đầu hàng chuyển người, không có đường tới lời chào
   kết thúc; bộ đọc năm trường và câu đọc lại ghép từ đoạn ghi sẵn trong danh sách đóng.
3. **Gắn vào sự vụ**: tối đa ba phần mỗi cuộc gọi (sàng lọc, thu thập, phiên âm) đi qua `accept` của F05; phần sàng lọc có hạng xử lý
   khẩn và chỉ trích xuất bằng quy tắc, mang dấu hiệu mới `nguy_hiem_tinh_mang` để luật tính mạng mới của F11 đặt sàn P1 trong ≤ 10
   giây; khóa gộp "cùng phiên cuộc gọi" của F09; điểm bổ sung trường đã xác nhận chỉ điền chỗ trống.
4. **Kịch bản đã duyệt và hồ sơ**: kịch bản có phiên bản, `chi_huy` duyệt; luật phát câu thoại mới (số do chủ F18 cấp) kiểm trước mỗi
   lần phát; hồ sơ cuộc gọi gồm âm thanh trong kho của F20, phiên âm có độ tin cậy, phiên bản kịch bản, người nhận; dọn âm thanh theo
   hạn lưu.
5. **Bàn trực và bản giả lập**: bảng giám sát cuộc gọi (nhánh nguy hiểm trên cùng), nút "Nhận cuộc gọi" (một người nhận, bot dừng
   ≤ 2 giây), trang `/goi-thu` gọi thử qua trình duyệt ghi "mô phỏng"; chế độ chỉ phím bấm khi nhận dạng hỏng; bản thật chỉ bật qua cơ
   chế bật kênh có điều kiện của F30.

F31 không dùng mô hình ngôn ngữ trong vòng hội thoại và không thêm trạng thái sự vụ. Tổng: 82 việc, cả 82 ở GĐ2+, khoảng 132 giờ; đợt
1 (làm trên bản giả lập, trước khi có tổng đài) 77 việc khoảng 119,5 giờ, đợt 2 (khi có tổng đài, đường dây thử, người đọc câu thoại
và máy chạy nhận dạng) 5 việc khoảng 12,5 giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2; WebSocket qua `uvicorn[standard]` đã có
(`backend/pyproject.toml:12`); `httpx` đã có (`backend/pyproject.toml:14`) cho bộ nối thật; nhận dạng giọng nói và kho âm thanh dùng
gói của F20; chuẩn hóa tiếng Việt và từ điển dấu hiệu của F06; danh mục địa danh của F08. `backend/` và `web/` không thêm gói. Trang
gọi thử dùng API micro và ghi âm có sẵn của trình duyệt; TanStack Query (đã có) cho bảng giám sát

**Lưu trữ (Storage)**: kho trong bộ nhớ ở GĐ2 bản demo; sáu bảng Postgres khi F27 bật Postgres (data-model.md mục 4). Âm thanh nằm ở kho
âm thanh của F20 (`pii://audio/…`) có hạn lưu; số người gọi ở kho liên lạc của F05, phiên và nhật ký chỉ giữ băm. Bộ âm thanh câu thoại
nằm ngoài kho mã, kiểm bằng mã băm (`data/voice/README.md`)

**Kiểm thử (Testing)**: pytest `backend/tests/test_voice_models.py`, `test_telephony_contract.py`, `test_voice_overflow.py`,
`test_voice_dialog.py`, `test_voice_screening.py`, `test_voice_screening_flow.py`, `test_triage_voice_screen.py`,
`test_voice_collect.py`, `test_voice_intake_link.py`, `test_voice_script.py`, `test_voice_record.py`, `test_voice_takeover.py`,
`test_voice_toggle.py`, `test_voice_dtmf_mode.py`, `test_voice_load.py`, `backend/tests/policy/test_voice_prompt.py` (đều mới);
Playwright `web/e2e/voice.spec.ts` (mới); hồi quy kiểm thử của F01, F05, F06, F09, F10, F11, `backend/tests/test_api.py`,
`web/e2e/smoke.spec.ts`. Bộ kiểm thử hợp đồng chạy với bộ nối thật đánh dấu `real`, không chạy trong CI thường. Không cần ca promptfoo:
F31 không gọi mô hình ngôn ngữ; bản phiên âm đi qua bước trích xuất của F06 với ca promptfoo của F06

**Nền tảng đích (Target Platform)**: máy chủ của xã hoặc tỉnh (hoặc nút biên F34) nối với tổng đài của ban chỉ huy hay tổng đài đám mây
trong nước; người gọi dùng mọi loại điện thoại; bàn trực trên laptop của xã; trang gọi thử trên trình duyệt có micro

**Loại dự án (Project Type)**: ứng dụng web: gói mới `backend/src/cuunan/voice/`, router mới `backend/src/cuunan/api/voice.py`, sửa nhỏ
ở mã của F01, F05, F06, F09, F10, F11, F30; khung bàn trực và trang `/goi-thu` trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: sự vụ P1 tạm ≤ 10 giây sau câu trả lời sàng lọc ở phân vị 95 [Mục tiêu]; bot dừng ≤ 2 giây
sau khi cán bộ bấm nhận ở phân vị 95 [Mục tiêu]; 8 phiên bot đồng thời trên một máy chạy nhận dạng [Mục tiêu]; im lặng 1,2 giây kết
thúc một lượt nói [Mục tiêu]

**Ràng buộc (Constraints)**: bot chỉ phát câu thuộc phiên bản kịch bản đã duyệt, qua luật chính sách trước mỗi lần phát (AG3); không mô
hình ngôn ngữ trong hội thoại, kết quả sàng lọc do quy tắc (AG1, AG2); bot không hạ mức sự vụ P1 tạm (AG4); âm thanh và phiên âm không
rời hệ thống, đọc lại ghép từ đoạn ghi sẵn (AG6); câu thoại ghi sẵn, nhận dạng chạy trong hệ thống, chế độ chỉ phím bấm khi nhận dạng
hỏng (AG7); bản giả lập ghi "mô phỏng", ngưỡng gắn [Mục tiêu] (AG8); không đường nào của nhánh nguy hiểm tới lời chào kết thúc; hệ thống
không bao giờ tự gọi ra

**Quy mô/Phạm vi (Scale/Scope)**: một đường dây nóng của ban chỉ huy mỗi xã thí điểm; ngưỡng tràn mặc định hàng chờ từ 3 cuộc gọi
[Mục tiêu]; 8 phiên bot đồng thời [Mục tiêu]; đợt tràn vài chục cuộc gọi trong một giờ; bộ 200 cuộc gọi tổng hợp có nhãn cho kiểm thử

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/domain/enums.py:12` | Kênh `hotline` trong enum `Channel` | Giữ nguyên; mọi phần của cuộc gọi mang kênh `hotline`, mã phiên trong `source_ref` |
| `backend/src/cuunan/domain/enums.py:24-30` | Enum `Hazard` có sáu giá trị | Thêm `nguy_hiem_tinh_mang` sau khi chủ F01 đồng ý (research.md Q6, T033) |
| `backend/src/cuunan/triage/scoring.py:74-112` | Bảy luật tính mạng đọc trường đã trích | Thêm `R_TINH_MANG_SANG_LOC_THOAI` (T034) |
| `backend/src/cuunan/extraction/service.py:76` | `ExtractionService.extract` | Thêm cờ "chỉ trích xuất bằng quy tắc" cho phần sàng lọc (T032) |
| `backend/src/cuunan/fusion/dedup.py:140` | `Deduplicator.best_match` | Thêm khóa gộp chắc chắn "cùng phiên cuộc gọi" (T047) |
| `backend/src/cuunan/service/center.py:203` | `ingest` | F05 bọc bằng `accept` ở GĐ1; F31 không gọi thẳng `ingest` (T030) |
| `backend/src/cuunan/api/main.py:184` | `POST /api/incidents/{incident_id}/callback` | Danh sách cần gọi lại thuộc F10; thêm lý do `cuoc_goi_nguy_hiem_gac_may` xếp đầu (T037) |
| `backend/src/cuunan/api/main.py:295` | `GET /api/events` (SSE) | Thêm `voice.session`, `voice.alert`, `voice.queue` (T066) |
| `backend/src/cuunan/policy/engine.py:64` | `check(ProposedAction)` | Luật phát câu thoại mới gọi qua đây trước mỗi lần phát (T053) |
| `backend/src/cuunan/config.py:33-35` | `Settings` với tiền tố `CUUNAN_` | Thêm ngưỡng tràn, số phiên, thời gian im lặng, chu kỳ trấn an, ngưỡng độ tin cậy của "không" (T010) |

### Phụ thuộc mới và giấy phép (CC-09)

`backend/` và `web/` không thêm gói: WebSocket có sẵn qua `uvicorn[standard]`, giải mã âm thanh điện thoại bằng bảng tra tự viết, nhận
dạng dùng gói của F20, micro dùng API của trình duyệt (research.md R-14).

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Bot chỉ phát câu của phiên bản kịch bản do `chi_huy` duyệt (`backend/tests/test_voice_script.py::test_unapproved_script_cannot_activate`, T051); tin mã phiếu dùng mẫu của F16 qua POL-002 (`backend/tests/test_voice_collect.py::test_normal_close_reads_ticket_and_sends_receipt`, T042); nhận cuộc gọi là việc của con người; bật bộ nối thật chỉ `quan_tri` khi bộ kiểm thử hợp đồng đạt (`backend/tests/test_voice_toggle.py::test_real_telephony_requires_passing_contract_report`, T070) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `CallSession`, `CallTurn`, `ConfirmedField`, `VoiceScript`, `ScriptPrompt`, `OverflowDecision` có validator (data-model.md mục 2) ở `backend/src/cuunan/voice/models.py`; `backend/tests/test_voice_models.py::test_voice_contracts_validate` (T005) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F31 không chuyển trạng thái sự vụ: tin của cuộc gọi đi qua `accept` của F05 rồi máy trạng thái như mọi kênh; trạng thái hội thoại chỉ đổi qua bảng chuyển dạng dữ liệu (`backend/tests/test_voice_dialog.py::test_danger_branch_never_reaches_bot_close`, T021) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Kết quả sàng lọc do quy tắc cố định (`backend/tests/test_voice_screening.py::test_asymmetric_classification`, T022); mức P1 do luật tính mạng của F11 (`backend/tests/test_triage_voice_screen.py::test_screen_hazard_sets_p1_floor`, T024); cổng tràn là luật cố định (T013–T016); không mô hình ngôn ngữ trong hội thoại |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Mỗi lần phát qua `self.policy.check` với luật phát câu thoại mới (`backend/tests/policy/test_voice_prompt.py::test_prompt_must_be_in_approved_script`, T050); mỗi phần gửi vào cổng có khóa idempotency (mã phiên, tên phần) (contracts/dialog-flow.md mục 4); câu phát và tin mã phiếu dùng nội dung đã duyệt nên không cần `interrupt()` (AG3); không có lệnh gọi ra (`backend/tests/test_voice_screening_flow.py::test_held_hangup_schedules_top_callback`, T026) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Tám loại bản ghi `VOICE:*` (data-model.md mục 7); mỗi cuộc gọi đúng một `VOICE:ROUTED` (`backend/tests/test_voice_overflow.py::test_each_decision_logged_without_raw_phone`, T016); dọn âm thanh không đổi chuỗi băm (`backend/tests/test_voice_record.py::test_audio_purged_after_retention_record_kept`, T058) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Bản giả lập không mở kết nối, ghi "mô phỏng" (`backend/tests/test_telephony_contract.py::test_simulator_no_network_and_labelled`, T006); nhận dạng hỏng thì chỉ phím bấm, không ngắt cuộc gọi (`backend/tests/test_voice_dtmf_mode.py::test_asr_failure_switches_to_keypad_no_drop`, T071); đầu–cuối gọi thử qua trình duyệt (`web/e2e/voice.spec.ts`, T069); mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Chặn ổ cắm ra ngoài trong lúc gọi, âm thanh và phiên âm ở lại (`backend/tests/test_voice_record.py::test_call_record_complete_no_egress`, T056); số người gọi chỉ ở kho liên lạc, nhật ký có băm (T016); đọc lại ghép đoạn ghi sẵn nên không địa chỉ nào rời hệ thống để được đọc (T045) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/` và `web/` không thêm gói (research.md R-14); `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có tổng đài hay voicebot; kịch bản thoại do đội soạn cùng ban chỉ huy (T002), bộ cuộc gọi tổng hợp do đội viết (T003); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T079) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/031-overflow-voicebot/tasks.md` phủ 29/29 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Câu thoại, bảng giám sát và trang gọi thử tiếng Việt có dấu; bộ 200 cuộc gọi tổng hợp có tiếng ồn, im lặng, lời mơ hồ, "không" kèm từ nguy hiểm, tên thôn ngoài danh mục (T003); bộ phân loại dùng chuẩn hóa và bỏ dấu của F06 (`backend/tests/test_voice_screening.py::test_asymmetric_classification`, T022, T029) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: bảng chuyển của hội thoại là dữ liệu nên một
kiểm thử duyệt mọi đường chứng minh nhánh nguy hiểm không tới lời chào kết thúc (T021, T028); sự vụ P1 tạm đi qua cổng và luật tính
mạng như mọi tin, không có đường tắt tạo sự vụ (T030, T034); bản giả lập và bộ nối thật qua cùng một bộ kiểm thử, và bộ nối thật chỉ
bật qua cổng bật kênh của F30 đọc báo cáo đó (T006, T075).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/031-overflow-voicebot/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-14, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, thay đổi ở hợp đồng khác, bảng Postgres, máy trạng thái hội thoại, nhật ký, tệp dữ liệu
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE trên bản giả lập và bảng kết quả đo
├── contracts/
│   ├── telephony-adapter.md   # giao diện bộ nối tổng đài, bản giả lập, bộ kiểm thử hợp đồng
│   ├── dialog-flow.md         # câu đầu tiên, phân loại sàng lọc, đọc lại, ba phần gửi vào cổng, điểm bổ sung, kết thúc
│   └── voice-api.md           # điểm cho bàn trực, nhận cuộc gọi, kịch bản, hồ sơ, gọi thử, sự kiện SSE
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/voice/models.py              # (mới) sáu hợp đồng
backend/src/cuunan/voice/telephony.py           # (mới) TelephonyAdapter, các sự kiện
backend/src/cuunan/voice/sim.py                 # (mới) bản giả lập tổng đài
backend/src/cuunan/voice/runtime.py             # (mới) VoiceRuntime: phiên, giữ đầu hàng, thu thập, kết thúc, chế độ chỉ phím bấm
backend/src/cuunan/voice/overflow.py            # (mới) OverflowGate
backend/src/cuunan/voice/dialog.py              # (mới) máy trạng thái hội thoại, bảng chuyển dạng dữ liệu
backend/src/cuunan/voice/screening.py           # (mới) phân loại câu sàng lọc, câu hỏi y tế và ngoài kịch bản
backend/src/cuunan/voice/slots.py               # (mới) bộ đọc năm trường
backend/src/cuunan/voice/readback.py            # (mới) câu đọc lại ghép đoạn
backend/src/cuunan/voice/script.py              # (mới) nạp kịch bản, kiểm mã băm âm thanh
backend/src/cuunan/voice/asr_turn.py            # (mới) nhận dạng từng lượt qua gói của F20
backend/src/cuunan/voice/intake_link.py         # (mới) ba phần gửi vào cổng của F05
backend/src/cuunan/voice/hint.py                # (mới) điểm bổ sung trường đã xác nhận sau trích xuất
backend/src/cuunan/voice/store.py               # (mới) hồ sơ cuộc gọi, dọn âm thanh theo hạn lưu
backend/src/cuunan/policy/rules/pol_voice_prompt.py  # (mới) luật phát câu thoại, số do chủ F18 cấp
backend/src/cuunan/api/voice.py                 # (mới) phiên, nhận cuộc gọi, kịch bản, hồ sơ, gọi thử
backend/src/cuunan/api/main.py                  # mục gọi lại của cuộc gọi nguy hiểm (F10)
backend/src/cuunan/api/channels.py              # kênh `tong_dai` trong cơ chế bật kênh của F30
backend/src/cuunan/domain/enums.py              # `nguy_hiem_tinh_mang` (F01)
backend/src/cuunan/intake/queue.py              # hạng xử lý `-1` (F05)
backend/src/cuunan/extraction/service.py        # cờ "chỉ trích xuất bằng quy tắc" (F06)
backend/src/cuunan/fusion/dedup.py              # khóa "cùng phiên cuộc gọi" (F09)
backend/src/cuunan/triage/scoring.py            # luật R_TINH_MANG_SANG_LOC_THOAI (F11)
backend/src/cuunan/config.py                    # ngưỡng và thời gian của voicebot
infra/db/schema.sql                             # sáu bảng của F31
infra/channels/README.md                        # báo cáo kiểm thử hợp đồng của bộ nối thật
data/voice/kich-ban.toml, data/voice/sim_calls.jsonl, data/voice/README.md   # (mới)
web/src/components/console/voice-monitor.tsx    # (mới) bảng giám sát cuộc gọi
web/src/components/console/voice-summary.tsx    # (mới) thẻ tóm tắt, dòng gọi lại
web/src/app/(console)/goi-thu/page.tsx          # (mới) trang gọi thử mô phỏng
web/e2e/voice.spec.ts                           # (mới)
```

**Quyết định cấu trúc**: gói `voice/` riêng vì hội thoại có vòng đời và trạng thái riêng, không phải một kênh tin nhắn; nhưng mọi tin
của cuộc gọi vẫn đi qua `accept` của F05, nên không có đường thứ hai tạo sự vụ. Mỗi chỗ sửa vào mã của F01, F05, F06, F09, F10, F11,
F30 là một việc riêng có DoD "kiểm thử của tính năng đó vẫn xanh" (data-model.md mục 3); riêng enum `Hazard` chờ chủ F01 đồng ý. Đường
dẫn khớp danh mục (`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Bộ nối tổng đài kiểu điều khiển cuộc gọi: sự kiện vào và lệnh ra, không xử lý âm thanh liên tục.
- R-02 Cổng tràn: người trước, bot chỉ khi không ai rảnh, hàng chờ vượt ngưỡng và bot còn phiên.
- R-03 Máy trạng thái hội thoại tất định, bảng chuyển cố định, không mô hình ngôn ngữ.
- R-04 Phân loại câu trả lời sàng lọc bất đối xứng: phím trước, lời sau, chỉ ra "không" khi chắc chắn.
- R-05 Sự vụ P1 tạm trong 10 giây: phần sàng lọc hạng khẩn, trích xuất bằng quy tắc, dấu hiệu `nguy_hiem_tinh_mang`.
- R-06 Thu thập năm trường, đọc lại bằng danh sách đóng, hỏi tối đa hai lần.
- R-07 Câu thoại ghi sẵn do người thật đọc, đọc lại bằng ghép đoạn.
- R-08 Mọi phần của một cuộc gọi vào cùng một sự vụ qua khóa "cùng phiên cuộc gọi".
- R-09 Luật phát câu thoại qua bộ luật chính sách trước mỗi lần phát.
- R-10 Nhận dạng từng lượt và chế độ chỉ phím bấm khi nhận dạng hỏng hay quá tải.
- R-11 Bảng giám sát và nhận cuộc gọi: sự kiện SSE, cập nhật có điều kiện để chỉ một người nhận.
- R-12 Bản giả lập gọi qua trình duyệt và bộ kiểm thử hợp đồng chung.
- R-13 Hồ sơ cuộc gọi trong kho âm thanh của F20, dọn theo hạn lưu.
- R-14 Giấy phép: không thêm gói.
- Sáu câu hỏi chờ trả lời (tổng đài và giao diện điều khiển, năng lực máy nhận dạng, người đọc câu thoại, câu báo ghi âm và hạn lưu,
  ngưỡng tràn từng đường dây, giá trị mới của enum `Hazard`), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F31 dùng; sáu hợp đồng mới có validator; sáu thay đổi ở hợp đồng của tính năng khác (enum
  `Hazard`, hạng xử lý, cờ trích xuất, khóa gộp, luật tính mạng, lý do gọi lại); sáu bảng Postgres; máy trạng thái hội thoại; vòng đời
  kịch bản thoại; tám bản ghi nhật ký `VOICE:*` (đề nghị chủ F02 thêm vào danh mục); ba tệp dữ liệu.
- **contracts/**: `telephony-adapter.md` (sự kiện, lệnh, bản giả lập, bộ kiểm thử hợp đồng, báo cáo của bộ nối thật), `dialog-flow.md`
  (câu đầu tiên, bảng phân loại, thu thập và đọc lại, ba phần gửi vào cổng, điểm bổ sung, kết thúc kèm câu hỏi y tế và ngoài kịch bản),
  `voice-api.md` (phiên, nhận cuộc gọi, kịch bản, hồ sơ, gọi thử, sự kiện SSE).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F31 ở OFFLINE, thử tay trên bản giả lập (cuộc gọi tràn, sàng lọc "có"
  và "không rõ", gác máy khi chờ, đọc lại và sửa, câu hỏi ngoài kịch bản, nhận cuộc gọi, nhận dạng hỏng), và bảng kết quả đo.
