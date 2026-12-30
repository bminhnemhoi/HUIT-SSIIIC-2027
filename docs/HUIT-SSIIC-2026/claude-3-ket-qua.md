# Claude 3 · F20 T010 và T025 · 30/12/2026

Nhánh `hieuhcod0904/kairos-claude-3`, gốc `bccde856`. Chạy trên máy phát triển Windows, `CUUNAN_MODE=OFFLINE`, chỉ dữ liệu tổng hợp.
Máy vẫn nối mạng. Không chạy S2, S4. Không cần API nên không mở cổng 8103.

## Kết luận

| Việc | Trạng thái | Còn chờ |
|---|---|---|
| T010 | Các bước tự động của quickstart mục 1 đạt. **Chưa đánh dấu xong** | Lượt rút mạng thật trên máy thi |
| T025 | Xong phần 10 kịch bản và mức tiếng mưa. **Chưa đánh dấu xong** | 3 đến 5 đoạn ghi âm, bản ký đồng ý, mã băm |
| T035 | Có bản nháp `eval/asr/DONG-Y.md`. **Chưa đánh dấu xong** | Vai A duyệt, điền hạn lưu (T047) và người liên hệ |

Chưa có đoạn ghi âm, `consent_ref` hay số đo WER nào. `clips` trong bảng khai vẫn trống.

## T010: lệnh và số đo

| Lệnh (trong `backend/`, trừ hai lệnh `python` ở gốc kho) | Kết quả |
|---|---|
| `pytest`, toàn bộ, theo thứ tự mặc định, chia 6 phần song song, phần đo thời gian chạy riêng sau cùng | 8.394 đạt, 0 lỗi, 53 bỏ qua, 13 xfail; 407 giây |
| Riêng sáu tệp kiểm thử F20 (`test_voice_intake`, `test_voice_privacy`, `test_asr`, `test_asr_eval`, `test_asr_mix_noise`, `test_api_audio`) | 232 đạt, 0 lỗi, 1 xfail |
| `cuunan-replay --json` | 77 tin, 59 sự vụ, 0 lỗi, `ledger_valid` là `true`, 632 bản ghi |
| `python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11` | Đạt, 0 lỗi |
| `python tools/check_specs.py --strict specs/020-voice-intake` | 0 lỗi, 0 cảnh báo |

`p1_recall` là 1,0, bằng mốc 1,0 ghi ngày 11/12 và trên ngưỡng 0,9. S1-0022 là P1. S1-0046 là P3, không tái hiện P1 giả nên không cần
cảnh báo người điều khiển demo. Đây là số trên tập phát triển, nhãn chưa rà (`CHUA_RA_SOAT`), không dùng làm kết quả công bố.

Trong 53 ca bỏ qua, 30 ca cần Postgres và 17 ca của `test_offline_start.py` cần cổng 8000 và 3000 trống. Lúc chạy, demo đang dùng hai
cổng này. Ở lượt chạy trước đó trong ngày, hai cổng trống nên 17 ca này đã chạy và đạt. Sáu ca còn lại cần `gitleaks`, Ollama, dịch vụ
định tuyến hoặc phải bật bằng biến môi trường.

Không làm bước "Xem bằng mắt" của mục 1 vì hướng dẫn dùng cổng 8000 và 3000.

## T025: đối chiếu kịch bản

30 kịch bản của T036 đã có 10 bài giọng Trung, KB-01 đến KB-10. Cả 10 có đúng một cặp xã, huyện cũ khớp
`data/reference/admin_aliases.csv` và viết số bằng chữ. Phần thiếu là tiếng mưa. Vì vậy không viết thêm lời đọc, chỉ thêm `demo_scripts` vào
`eval/asr/manifest.yaml`: 10 dòng, mỗi dòng có `noise: mua` và mức định trộn 10, 15 hoặc 20 dB. Mức này là đề xuất, không phải số đo.

Cho bộ nhận dạng giả trả đúng từng chữ của 10 kịch bản, bộ quy tắc ra đúng số người và đúng xã mới ở cả 10. Kết quả này chỉ kiểm
kịch bản và phần sau nhận dạng, không nói gì về nhận dạng giọng thật.

Hai chỗ người rà nên xem, chưa sửa vì là luật trích xuất, ngoài phạm vi:

- KB-07, cây đổ đè sập mái, bị gắn thêm `sat_lo`. Mức vẫn là P1.
- KB-10, lỡ buổi chạy thận và thở mệt, không có `cap_cuu_y_te`. Mức vẫn là P1 vì `mac_ket`.

## Công cụ ghi âm

`eval/asr/mix_noise.py` trộn tiếng nền ở SNR định trước, chỉ dùng thư viện chuẩn. Lệnh từ chối ghi vào kho mã, không ghi đè đoạn đã có,
không sinh `consent_ref`. Đã thử với nốt nhạc và nhiễu ngẫu nhiên, chưa thử với giọng người. Các bước ghi nằm ở mục 2 của
`specs/020-voice-intake/quickstart.md`.

## Trạng thái đăng nhập rò giữa các tệp kiểm thử: đã sửa

Lỗi có sẵn ở `bccde856`, chỉ lộ khi đổi thứ tự tệp. `lifespan` trong `backend/src/cuunan/api/main.py` đặt `app.state.auth` và không gỡ khi
tắt. Kiểm thử nào chỉ thay `app.state.center` mà không qua `lifespan` thì dùng nhầm chế độ đăng nhập của tệp chạy trước và nhận 401.

Chạy ngay sau `tests/test_auth_reauth.py`, 5 ca ở 3 tệp bị lỗi: 3 ca của `test_channel_contract.py`, 1 ca của `test_intake_queue.py`, 1 ca
của `test_send_queue.py`.

Cách sửa: fixture mức tệp trong `backend/tests/conftest.py` trả `app.state` về như trước mỗi tệp (`backend/tests/app_state.py`). Mã sản phẩm
không đổi. `backend/tests/test_app_state_isolation.py` có 3 ca kiểm phần dọn này.

| Lượt chạy sau khi sửa | Kết quả |
|---|---|
| Ba tệp trên, mỗi tệp chạy ngay sau `test_auth_reauth.py` | 7, 18 và 47 đạt, 0 lỗi |
| Ba tệp trên, chạy riêng | 3, 14 và 43 đạt, 0 lỗi |
| Phần chia xen kẽ từng lỗi 3 ca | 1.527 đạt, 0 lỗi, 22 bỏ qua, 1 xfail |
| Toàn bộ backend, thứ tự mặc định, 6 phần song song | 8.397 đạt, 0 lỗi, 53 bỏ qua, 13 xfail |

## Việc F20 còn mở

`tasks.md` của F20 còn 14 việc mở. Con số 29 là tổng của bảy nhóm F05, F15, F16, F20, F25, F27, F32.

| Cần gì | Việc |
|---|---|
| Người đọc và bản ký đồng ý | T025, T037, T038; sau đó T051, T052 |
| Vai A quyết | T035 (duyệt), T047 (hạn lưu), T049 (giấy phép) |
| Máy thi, mô hình thật | T010, T019, T026, T050 |
| Chờ việc trên xong | T040 (sau ghi âm và chép chuẩn), T048 (sau T049) |

## Rà tài liệu F20

Đã đối chiếu mọi tệp và ca kiểm thử nêu trong `specs/020-voice-intake/` với kho mã và lượt chạy ngày 30/12. Mọi việc đã đánh dấu xong đều có
chứng cứ tồn tại; tệp duy nhất chưa có là `eval/asr/KET-QUA.md`, đúng vì T040 chưa làm. Đã sửa:

- `spec.md`: đoạn văn còn ghi "0 Đạt, 4 Một phần, 17 Chưa" trong khi bảng là 17 Đạt, 4 Một phần.
- `quickstart.md`: AC-F20-07 không còn xfail; ca xfail còn lại là `nguoi-gia-tin-thoai` (F07).
- `contracts/asr-eval-set.md`, `eval/README.md`: thêm `demo_scripts`, `mix_noise.py`, `DONG-Y.md`.
- `tasks.md`: ghi cập nhật cho T010, T025, T035, không đánh dấu xong.


## AC-F20-16: gỡ cờ "Đọc lại" trên bàn trực

Kiểm bằng Chromium với backend thật (cổng 8103, dữ liệu trong bộ nhớ, web ở 3103), phát lại S1 tới S1-0022, bản ghi cuộc gọi có người gọi tự
sửa 5 thành 6. Không dùng âm thanh.

- **Sửa giá trị:** đã đúng từ trước. Cờ thành "Đã sửa", tin gốc không đổi, sự vụ vẫn P1.
- **Xác nhận giá trị đúng:** có lỗi. Máy chủ nhận `confirmed` nhưng form "Sửa thông tin" không có chỗ chọn và khóa nút lưu khi không đổi gì,
  nên cán bộ không gỡ được cờ. Đã thêm nhóm "Đã đọc lại với người gọi, giá trị đúng" vào form. Trường đang sửa hoặc chưa có giá trị thì
  không hiện để xác nhận. Không đổi backend.

| Kiểm tra | Kết quả |
|---|---|
| `voice-reread.spec.ts`, backend thật | Trước khi sửa: 1 đạt, 1 lỗi. Sau khi sửa: 2 đạt |
| `voice-intake.spec.ts`, API giả lập | 4 đạt, gồm 1 ca mới |
| `pnpm test` | 787 đạt, 0 lỗi, 2 TODO |
| `pnpm typecheck`, `pnpm lint` | 0 lỗi; còn cảnh báo `useVirtualizer` có sẵn |

`voice-reread.spec.ts` cần backend thật nên không chạy ở CI dùng API giả; ca trong `voice-intake.spec.ts` thay phần đó. Ca `focus ring visible` của
`design-a11y.spec.ts` lỗi khi chạy với `next dev` vì lớp phủ của Next che nút; mã gốc cũng lỗi y hệt. Chưa chạy lại toàn bộ kiểm thử trình duyệt.
