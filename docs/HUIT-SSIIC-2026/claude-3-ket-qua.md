# Claude 3 · F20 T010 và T025 · 30/12/2026

Nhánh `hieuhcod0904/kairos-claude-3`, gốc `bccde856`. Chạy trên máy phát triển Windows, `CUUNAN_MODE=OFFLINE`, chỉ dữ liệu tổng hợp.
Máy vẫn nối mạng. Không chạy S2, S4. Không cần API nên không mở cổng 8103.

## Kết luận

| Việc | Trạng thái | Còn chờ |
|---|---|---|
| T010 | Các bước tự động của quickstart mục 1 đạt. **Chưa đánh dấu xong** | Lượt rút mạng thật trên máy thi |
| T025 | Xong phần 10 kịch bản và mức tiếng mưa. **Chưa đánh dấu xong** | 3 đến 5 đoạn ghi âm, bản ký đồng ý, mã băm |
| T019, T026 | Mã, lệnh kiểm, extra `asr` và ca thử với gói thật đã có. **Chưa đánh dấu xong** | 3 đoạn ghi âm có đồng ý, trọng số trên máy thi; Vai A quyết T049 |
| T048 | Xong 31/12 | Người rà |
| T049 | Đã kiểm và có khuyến nghị, xem mục 31/12 cuối trang. **Chưa đánh dấu xong** | Vai A quyết và ký |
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

### Xác nhận nhầm giá trị vừa đổi: đã sửa

Rà bảo mật tự động chỉ ra: tin mới có thể đổi giá trị giữa lúc cán bộ đọc lại và lúc bấm lưu, khi đó cờ bị gỡ theo giá trị chưa ai đọc.
Nay chi tiết sự vụ kèm một dấu cho mỗi trường còn cờ (`reread_marks`). Form gửi lại dấu lúc đánh dấu; giá trị hay cờ đã đổi thì ô tự bỏ chọn,
và máy chủ trả 409, cờ vẫn mở. Có đổi backend và hợp đồng API. Trên trình duyệt: `voice-reread.spec.ts` 2 đạt, `voice-intake.spec.ts` 4 đạt.

## T019, T026: bộ nhận dạng và cấu hình cục bộ

Thử gói thật trong một môi trường tạm ngoài kho mã: faster-whisper 1.2.1, ctranslate2 4.9.5 và mô hình thử `Systran/faster-whisper-tiny`
(MIT, 75 MB). Chỉ dùng nốt nhạc và tiếng ồn sinh bằng mã. **Chưa có kết quả nào trên giọng người**, và `tiny` không phải ứng viên cho sản phẩm.

| Phép thử | Kết quả |
|---|---|
| Nạp mô hình, giải mã WAV, chạy hết đường | Đạt với `av` 18.1.1; không kết nối mạng, không bịa ra lời nào |
| `av` 19.1.0 (bản mặc định khi cài hôm nay) | Hỏng mọi tệp: `TypeError ... 'metadata_errors'`. `av` 15 đến 18 giải mã được |
| Xóa `tokenizer.json` hoặc `vocabulary.*` | Trước khi sửa: `/health` báo sẵn sàng, đến tin đầu tiên mới hỏng |
| Bộ đặc trưng 128 dải mel với mô hình 80 dải | Trước khi sửa: `/health` báo sẵn sàng, mọi tin mang nhãn "không nghe ra" |

Đã sửa: `/health` nêu tên tệp mô hình bị thiếu. Lỗi giải mã và lệch dải mel làm bộ nhận dạng dừng và nêu lý do ngay khi nạp, không đổ cho từng tin.
Lệnh mới `python -m cuunan.ops.asr_check` kiểm tất cả trước diễn tập. Ca `@pytest.mark.asr` mặc định bỏ qua, bật bằng `CUUNAN_TEST_ASR_MODEL_DIR`.

**Giấy phép (ghi ngày 30/12; ngày 31/12 đã loại `av`, xem mục cuối trang):** bánh xe `av` cho Windows (đã mở bản 15 đến 19) kèm `libx264` và `libx265`, hai thư viện GPL. `plan.md` trước
đây chỉ ghi FFmpeg LGPL. `tools/check_licenses.py` không phát hiện vì chỉ đọc thẻ gói: 24 gói, 0 bị cấm, 1 cần xem (tqdm). faster-whisper nạp `av`
ngay khi khởi động nên không bỏ qua được bằng cấu hình. Các hướng để chọn: tự dựng `av` với FFmpeg không có hai thư viện này; chạy bộ nhận dạng như
dịch vụ riêng theo ADR-0007; hoặc không bật tin thoại ở Chung kết. Vì vậy chưa thêm extra `asr`.

**Chờ người:** Vai A quyết T049; tải trọng số (bảng ở `quickstart.md` mục 2), riêng PhoWhisper cần tài khoản Hugging Face chấp nhận điều khoản; chọn mô hình
theo WER sau khi có bản ghi có đồng ý (T025, T037); chạy lệnh kiểm và diễn tập trên máy thi đã rút mạng (T026, T050). T019 và T026 vẫn để mở.

Toàn bộ kiểm thử backend, 6 phần song song theo thứ tự mặc định: 8.427 đạt, 1 lỗi, 38 bỏ qua, 13 lỗi đã biết. Lỗi đó là lệnh mới in `--help` sập
với bảng mã cp1252. Đã sửa ở `489ed701`, chạy lại ca đó, các ca nhận dạng và các ca đọc tài liệu: đều đạt. Chưa chạy lại cả bộ sau sửa đổi này.

## 31/12/2026: T019, T048, T049

| Việc | Trạng thái | Còn chờ |
|---|---|---|
| T019 | Phần mã xong. **Để mở** vì DoD cần 3 đoạn có đồng ý trên laptop demo | T025 |
| T048 | Xong: mục 4 và 4.2 của khai báo AI | Người rà |
| T049 | Đã kiểm, có khuyến nghị. **Vai A chưa quyết** | Bốn câu hỏi dưới đây |

### Đã đổi

- `av` bị loại khỏi tệp khóa vì bánh xe kèm `libx264`, `libx265` (GPL). Extra mới `asr` chỉ có faster-whisper 1.2.1.
- `backend/src/cuunan/extraction/audio_decode.py` giải mã thay `av`: WAV đọc ngay trong sản phẩm; tệp nén cần FFmpeg bản LGPL đặt ngoài qua
  `CUUNAN_ASR_FFMPEG`. Chưa đặt thì tin nén, gồm tin thoại Zalo (aac), chờ người nghe.
- Bản FFmpeg có GPL hoặc nonfree bị từ chối, `/health` nêu lý do. Giọng người gọi không bị ghi ra tệp tạm.
- Tệp bị cắt giữa chừng không được coi là đã nghe hết: tin chờ người nghe.

### Câu hỏi cho Vai A (T049)

| Câu hỏi | Khuyến nghị | Chứng cứ |
|---|---|---|
| 1. GPL: có dùng `av` không? | **Không.** Đã loại, không cần ngoại lệ | Bánh xe `av` 18.1.1 cho Windows và Linux đều có tệp `libx264`, `libx265`; ADR-0007 xếp GPL nhúng vào nhóm cấm |
| 2. LGPL: có dùng FFmpeg bản LGPL không? | **Duyệt**, với điều kiện: chương trình riêng, nguyên bản, giữ `LICENSE.txt`, không đưa vào kho mã hay gói phát hành | Bản đã thử tự khai LGPL-3.0 trở lên, dựng không có `--enable-gpl`. [Trang pháp lý của FFmpeg](https://www.ffmpeg.org/legal.html); [bản dựng BtbN](https://github.com/BtbN/FFmpeg-Builds) |
| 3. ctranslate2 cho Windows kèm thư viện Intel và NVIDIA (mới phát hiện) | **Duyệt để chạy tại chỗ**, xóa `cudnn64_9.dll` sau khi cài, không phát hành lại bánh xe | NVIDIA chỉ cho dùng trên máy có GPU của họ ([điều khoản cuDNN](https://docs.nvidia.com/cudnn/reference/eula)). Đã xóa thử: bộ nhận dạng vẫn chạy. Giấy phép Intel cho phân phối lại nguyên bản kèm thông báo ([ISSL 10/2022](https://open.windriver.com/info/uni-license-list/licenses/issl-2022.html)); chưa xác minh `libiomp5md.dll` trong bánh xe theo đúng giấy phép này, trang [intel-openmp](https://pypi.org/project/intel-openmp/) ghi một EULA khác |
| 4. MPL: tqdm | **Không cần quyết lại**, Vai A đã duyệt 23/12/2026 cho cả kho | `docs/minh-bach/giay-phep-anh-xa.json` |

Nếu đồng ý, Vai A điền `vai_duyet` và `ngay_duyet` cho 5 dòng ánh xạ (ctranslate2, flatbuffers, hf-xet, huggingface-hub, tokenizers) và 1 ngoại lệ
(ctranslate2) trong `docs/minh-bach/giay-phep-anh-xa.json`, rồi sinh lại bảng bằng `tools/transparency_pack.py deps`. **Trước khi ký, bước
kiểm giấy phép của CI đỏ trên nhánh này**, đúng như thiết kế. Đã thử ký giả trên một bản sao ngoài kho mã: bước đó đạt.
Nếu không duyệt câu 3, gỡ dòng `asr` trong `backend/pyproject.toml` rồi chạy `uv lock`; sản phẩm chạy như cũ, tin thoại chờ người nghe.

Đây là kết quả đọc tài liệu, không phải tư vấn pháp lý.

### Kiểm thử

| Lệnh | Kết quả |
|---|---|
| Toàn bộ backend, 6 phần song song, ca đo thời gian chạy riêng | 8.522 ca: 8.462 đạt, 47 bỏ qua, 13 lỗi đã biết, 0 lỗi còn lại |
| `test_asr_real.py` với gói thật, mô hình `tiny`, FFmpeg LGPL | 9 đạt, 1 bỏ qua. Đủ 7 dạng: aac, ogg, webm, mp3, flac, m4a, WAV G.711 |
| `python -m cuunan.ops.asr_check` | Sẵn sàng với bản LGPL; từ chối bản GPL; vẫn sẵn sàng khi xóa `cudnn64_9.dll` |
| `check_licenses.py`, mọi extra | 88 gói, 0 bị cấm, 2 cần xem (certifi, tqdm) |
| `transparency_pack.py check --only deps` | **Đỏ**: thiếu chữ ký của Vai A cho 5 gói |
| `cuunan-replay --json` (S1), `check_scenario.py` | `p1_recall` 1,0; 632 bản ghi, chuỗi hợp lệ; 0 lỗi |
| `ruff`, `pyright src`, `check_specs.py --strict` cho F20 | 0 lỗi |

Lượt chạy toàn bộ có 2 ca của `test_khai_bao.py` lỗi vì đang sửa khai báo giữa chừng; đã sửa và chạy lại đạt. Sau lượt đó có thêm bản vá giới hạn
bảng mục lục MP4 (rà bảo mật tự động chỉ ra tệp cố ý có thể làm máy chạy rất lâu) và 2 ca mới; đã chạy lại các tệp liên quan, không chạy lại cả bộ.

Chỉ dùng nốt nhạc và tiếng ồn sinh bằng mã, mô hình thử `tiny`. **Chưa có kết quả nào trên giọng người, chưa có số đo WER.** Ca 3 đoạn có
đồng ý bị bỏ qua vì chưa có bản ghi. Máy thử vẫn nối mạng; ca thử chặn socket của Python, chưa phải diễn tập rút mạng (T050).

### Phối hợp

- **Claude 2 (hạn lưu, T047):** `docs/minh-bach/chinh-sach-luu-giu.md` đã có hạn 30 ngày cho tin thoại, Vai A duyệt 23/12. T047 còn thiếu hạn và căn
  cứ cho tập đánh giá và đoạn demo; `eval/asr/DONG-Y.md` đang chờ con số đó. Phần giải mã mới không tạo thêm bản sao âm thanh nào cần xóa.
- **Claude 4 (tập đánh giá):** ghi WAV PCM thì không cần FFmpeg. Phiên bản tham số đổi từ `r5.1` sang `r5.2`, nên bản phiên âm lưu trước đó không
  dùng lại. Khi có 3 đoạn có đồng ý trong `clips`, đặt `CUUNAN_TEST_ASR_MODEL_DIR` và `CUUNAN_ASR_EVAL_DIR` rồi chạy `tests/test_asr_real.py` để đóng T019.

### Rà bộ công cụ đánh giá của Claude 4 với bộ nhận dạng này

Đã rà nhánh `hieuhcod0904/kairos-claude-4` tới `e7cb1527`, cùng các sửa đổi chưa commit lúc rà. 55 ca của `test_asr_prepare.py` và
`test_asr_eval.py` ở `e7cb1527` đạt khi chạy với bộ nhận dạng của nhánh này. `git merge-tree` không báo xung đột giữa hai nhánh.

| Điểm | Bằng chứng | Đề nghị |
|---|---|---|
| **Tệp không đọc được bị chấm là nghe sai hết, không báo.** `recognise.py` (`listen`) không đọc `Heard.unheard` | Chạy thật với mô hình `tiny`: WAV bị cắt, và WAV 48 kHz dài 110 giây (quá 10 MB), đều ra chữ rỗng trong khi `ready` vẫn là `True`. Ở phần `kiem` thì mất lượt chạy duy nhất | Dừng khi `heard.duration_s is None`: bộ nhận dạng chỉ để trống trường này khi chưa nghe được tệp. Thử giải mã và kiểm cỡ mọi tệp trước khi ghi `kiem-da-chay.json` |
| **`choose.py` tính tỉ lệ bắt lỗi cao hơn sản phẩm.** Cụm nghe sai được coi là có cờ khi đoạn chứa nó dưới ngưỡng | `reread.py` chỉ gắn cờ độ tin cậy thấp khi còn đọc ra một giá trị trong đoạn. Thử một câu sai cả ba trường, độ tin cậy 0,2: `choose.py` tính bắt được 3/3, sản phẩm không có giá trị nào để gắn cờ | Tính cờ bằng chính `reread_flags`, hoặc ghi rõ trong `GIAO-THUC.md` rằng 90% là theo đoạn lời, không phải cờ người trực thấy |
| Phiên bản tham số là `r5.2`, nhánh kia còn `r5.1` | Lựa chọn làm với `r5.1` sẽ bị phần `kiem` từ chối | Gộp nhánh giọng nói trước khi chạy phần `chon` |
| Tên bộ nhận dạng gồm tên thư mục mô hình | `tiny@dcb76c6586fc` | Giữ nguyên tên thư mục khi chép sang máy khác |
| `test_asr_real.py` lấy 3 đoạn đầu bảng khai, có thể trúng phần `kiem` | Claude 4 đang sửa đúng dòng này, nên nhánh này không sửa trùng | Giữ bản của Claude 4 |

Khớp: dấu so ngưỡng (`<`), giới hạn 120 giây, WAV PCM 16 bit không cần FFmpeg, `uv run` không gỡ extra `asr`.

Gói quyết định T049 một trang cho Vai A: `T049-goi-quyet-dinh.md`.
