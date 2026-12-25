# Hợp đồng: phòng diễn tập, bộ nối ghi lại và API của người huấn luyện (F35)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/drills/guard.py`, `recording.py`, `api.py`

## 1. Khởi động ở chế độ diễn tập

`cuunan-drill serve` đặt `CUUNAN_RUN_MODE=drill` rồi chạy theo thứ tự; bước nào lỗi thì thoát, không tạo kho hay nhật ký:

1. `guard.scan_real_adapters(env, settings)` đọc danh sách đóng `REAL_ADAPTER_VARS` (trong mã, có kiểm thử liệt kê từng biến) gồm hai
   loại, rồi in `phòng diễn tập từ chối khởi động: thấy cấu hình bộ nối thật <TÊN_BIẾN>` và thoát mã 3 khi gặp biến đầu tiên vi phạm:
   - **Bí mật hay địa chỉ của kênh thật**: vi phạm khi có giá trị khác rỗng. Ví dụ `CUUNAN_ZALO_OA_APP_SECRET`,
     `CUUNAN_ZALO_OA_APP_SECRET_PREVIOUS` (F30), `CUUNAN_SMS_TWOWAY_SECRET` (F30), `CUUNAN_EDGE_SERVER_URL` (F34), khóa của nhà cung cấp mô
     hình đám mây, biến của tổng đài (F31) và của đối tác liên thông (F36) khi các tính năng đó đặt tên.
   - **Cờ bật bản thật**: vi phạm khi giá trị bật bản thật, không phải khi có giá trị. Ví dụ `CUUNAN_CHANNEL_ZALO_OA`,
     `CUUNAN_CHANNEL_ZALO_MINIAPP`, `CUUNAN_CHANNEL_SMS_TWOWAY`, `CUUNAN_CHANNEL_TONG_DAI` (F30, F31) khác `false` hay rỗng;
     `CUUNAN_EDGE_MODEM=real` (F34; `sim` và `tat` được phép); `CUUNAN_LLM_PROVIDER=anthropic` (chỉ `none`, `ollama` được phép).
   Biến mới của một tính năng có kênh thật phải được thêm vào danh sách trong cùng pull request; kiểm thử T021 so danh sách với các biến
   kênh trong `backend/env.example`.
2. Kiểm `CUUNAN_DRILL_DATA_DIR` khác thư mục dữ liệu của bản vận hành (`CUUNAN_STATE_DIR`); trùng thì thoát mã 4.
3. Tạo `ChannelRegistry` chỉ nhận bộ nối có `kind` ∈ {`simulator`, `recording`}; đăng ký `RecordingAdapter` cho mọi kênh ra.
4. Gắn router `/api/drill/*` và `/api/replay/*`; đặt middleware thêm tiêu đề `X-Cuunan-Run-Mode: drill` cho mọi trả lời.
5. `CommandCenter` dùng `DrillExtractionService` và nguồn phán đoán cùng hộ của kịch bản (research.md R-06).

Bản vận hành (`run_mode == ops`) không import `cuunan.drills.api`; kiểm thử T007, T022 khẳng định ứng dụng vận hành không có đường dẫn nào bắt
đầu bằng `/api/drill` và gọi tới nhận 404 (AC-F35-07).

## 2. `RecordingAdapter`

Cài giao diện bộ nối kênh của F05 cho mọi kênh ra (`zalo`, `sms`, `web`, `voice`, cùng đầu ra `task_card`, `cap`, `sitrep`):

- `send(message)` ghi một dòng `RecordedOutbound` (data-model.md mục 2.16), trả `{status: "da_ghi_lai", adapter_kind: "recording"}`;
  không mở kết nối mạng nào (kiểm thử chạy với socket bị chặn).
- `kind = "recording"`; bộ kiểm thử hợp đồng kênh của F05 chạy trên nó và phải đạt mọi ca, trừ ca "giao thật tới nhà cung cấp" được đánh
  dấu không áp dụng.
- Giao diện học viên thấy mục "Đã ghi lại (diễn tập)" liệt kê tin ra của buổi.

## 3. Điểm HTTP của phòng diễn tập

Mọi điểm đòi đăng nhập bằng bí danh (data-model.md mục 2.2). Cột "Ai gọi" là vai trong buổi được phép; vai khác nhận 403.

| Phương thức, đường dẫn | Ai gọi | Trả về | Lỗi |
|---|---|---|---|
| `POST /api/drill/sessions` | `huan_luyen` | `DrillSession` ở `soan`; thân: `title`, `scenario_id`, `variant`, `fault_plan` (danh sách lỗi hoặc mã bộ soạn sẵn); ghi `DRILL:CREATED` | 422: kịch bản thiếu `drill.json`, kịch bản `S2-*`, bản sao số chưa qua bộ kiểm, lỗi cài không hợp lệ (data-model.md mục 2.7) |
| `POST /api/drill/sessions/{id}/roster` | `huan_luyen` | Danh sách bí danh kèm mã đăng nhập (chỉ trả một lần); thân là CSV; ghi `DRILL:ROSTER_IMPORTED` | 422 kèm số dòng khi có cột thừa hay dữ liệu dáng cá nhân; 409 khi buổi đã bắt đầu |
| `POST /api/drill/sessions/{id}/start` | `huan_luyen` | Mở phiên diễn tập mới của F04, tạo muối, ghi `DRILL:STARTED` kèm `fault_commitment`, bắt đầu phát | 409 khi phòng đang có buổi chạy hoặc buổi không ở `soan` |
| `POST /api/drill/sessions/{id}/pause`, `/resume` | `huan_luyen` | Trạng thái mới; ghi `DRILL:PAUSED`, `DRILL:RESUMED` | 409 sai trạng thái |
| `POST /api/drill/sessions/{id}/seek` | `huan_luyen` | Tiêm ngay mọi phần tử của dòng thời gian trước mốc theo thứ tự; ghi `DRILL:SEEKED` | 409 sai trạng thái; 422 mốc lùi hoặc vượt `duration_s` |
| `POST /api/drill/sessions/{id}/end` | `huan_luyen` | `ket_thuc` hoặc `chua_hoan_tat`; ghi `DRILL:ENDED`; tạo báo cáo | 409 sai trạng thái |
| `POST /api/drill/sessions/{id}/injects` | `huan_luyen` | `DrillInject` đã áp dụng; ghi `DRILL:INJECTED` | 422: số ngoài dải tổng hợp, `kind` sai, đội không có; 409 khi không `dang_chay` |
| `GET /api/drill/sessions/{id}/timeline` | `huan_luyen` | Phần tử đã phát và sắp tới (tin, sự kiện tiêm, lời nhắn vai diễn) | — |
| `POST /api/drill/callbacks/{incident_id}/request` | `truc_xa`, `chi_huy` | 202; màn người huấn luyện nhận sự kiện `callback_request`; ghi `DRILL:CALLBACK_ROLEPLAY` | 404 sự vụ không có |
| `GET /api/drill/callbacks/{incident_id}` | `huan_luyen` | `answer`, `result_hint` của tin đầu của sự vụ, hoặc `{answer: null}` | — |
| `GET /api/drill/sessions/{id}/faults` | `huan_luyen` | `FaultPlan` không có muối khi buổi `soan`; 403 khi `dang_chay` hoặc `tam_dung`; đủ khi đã kết thúc | 403 |
| `POST /api/drill/sessions/{id}/reveal` | `huan_luyen` | Kiểm băm; khớp: ghi `DRILL:FAULTS_REVEALED`, báo cáo cập nhật mục lỗi cài | 409 khi chưa kết thúc; 409 kèm `DRILL:REVEAL_REJECTED` khi băm không khớp |
| `GET /api/drill/reports/{session_id}` | `huan_luyen`: đủ; `truc_xa`, `chi_huy` của buổi: phần của mình (mục 4) | `AfterActionReport` đã lọc theo quyền | 403 người ngoài buổi |
| `PUT /api/drill/reports/{session_id}/notes` | `huan_luyen` | Lưu ghi chú sau khi qua bộ kiểm câu chữ | 422 kèm câu bị chặn |
| `POST /api/drill/reports/{session_id}/export` | `huan_luyen` | Gói xuất (JSON, CSV, Markdown) và băm; ghi `DRILL:REPORT_EXPORTED` | 422 khi bộ kiểm câu chữ hoặc bộ quét dữ liệu cá nhân chặn |
| `POST /api/drill/comparisons` | `huan_luyen` | `DrillComparison`; thân `before_session`, `after_session` | 422 kèm `PairCheck.failures`; 422 khi một buổi `chua_hoan_tat` |
| `POST /api/drill/sessions/{id}/withdraw` | `huan_luyen` | Đánh dấu bí danh rút; ghi `DRILL:TRAINEE_WITHDRAWN` | 404 bí danh không có |
| `GET /api/drill/events` (SSE) | `huan_luyen` | `inject_applied`, `roleplay_note`, `callback_request`, `session_state` | — |

Điểm của bàn trực (F12, F13, F14, F16) dùng nguyên trong phòng diễn tập với vai trong buổi `truc_xa`, `chi_huy`. Điều khiển phát lại của
F04 (`/api/replay/*`) chỉ nhận vai `huan_luyen` ở phòng diễn tập.

## 4. Ai xem gì trong báo cáo

| Phần | `huan_luyen` | Học viên của buổi | Ghi chú |
|---|---|---|---|
| Chỉ số chính, danh sách ca | Có | Có, nhưng cột người quyết chỉ hiện bí danh của chính mình, người khác hiện "học viên khác" | |
| `per_trainee` | Mọi bí danh | Chỉ dòng của mình | Không sắp theo kết quả; sắp theo bí danh |
| `group` | Có | Có | `null` khi số học viên chưa rút < `CUUNAN_DRILL_MIN_GROUP` |
| Mục lỗi cài | Sau công bố | Sau công bố, chỉ đánh dấu và việc của chính mình | Trước công bố trả `null` cho mọi vai |
| Ghi chú của người huấn luyện | Có | Có | Đã qua bộ kiểm câu chữ |

Bí danh đã rút bị loại khỏi `per_trainee`, `group` và gói xuất; nhật ký không đổi.

## 5. Giao diện

| Trang | Nội dung |
|---|---|
| Mọi trang của phòng diễn tập | Dải "DIỄN TẬP · <tên buổi>" màu riêng (F41) ở trên cùng; không ẩn được |
| Bàn trực (F12) | Như thật; nhãn nguồn "kịch bản diễn tập"; nút gọi lại mở "Đã gửi yêu cầu đóng vai cho người huấn luyện"; mục "Đã ghi lại (diễn tập)" |
| `/dien-tap/huan-luyen` | Trạng thái buổi, điều khiển (bắt đầu, tạm dừng, chạy tiếp, tua, kết thúc), dòng thời gian với phần tử sắp tới, lời nhắn vai diễn, hộp tiêm tay, hàng yêu cầu gọi lại kèm câu trả lời kịch bản, danh sách lỗi (che tới khi kết thúc), nút công bố |
| `/dien-tap/bao-cao/[id]` | Báo cáo theo quyền (mục 4); câu cố định ở đầu; mỗi ca mở được dòng thời gian; mục chỉ số mở rộng; nút xuất (chỉ `huan_luyen`) |
| `/dien-tap/so-sanh` | Chọn hai buổi, kết quả bộ kiểm tương đương, bảng trước, sau, thay đổi, cỡ mẫu, cảnh báo |
