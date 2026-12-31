# Quickstart: kiểm chứng F20 — Đầu vào giọng nói tiếng Việt

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md)

Lệnh lấy nguyên văn từ `AGENTS.md` mục 8. Trên Windows, đặt `PYTHONIOENCODING=utf-8` trước khi chạy script in tiếng Việt.
Máy phát triển thiếu bộ nhớ: chạy trên laptop demo hoặc CI, không chạy trên máy đó. Mọi dữ liệu là tổng hợp.

## 1. GĐ0: bản ghi cuộc gọi đã phiên âm sẵn (OFFLINE, không mô hình ngôn ngữ)

Chuẩn bị (một lần, khi còn mạng), trong `backend/`:

```bash
uv sync
```

Kiểm thử (trong `backend/`). Lệnh đầy đủ gồm thanh an toàn S1 và bộ ca `eval/`:

```bash
uv run pytest -q
```

Khi chỉ cần xem phần của F20, thêm đường dẫn tệp vào cùng lệnh: `uv run pytest -q tests/test_voice_intake.py`.

Mong đợi: các kiểm thử của AC-F20-04 đến AC-F20-07 xanh. Một ca `xfailed` là đúng: `test_call_transcript_cases[nguoi-gia-tin-thoai]`,
bộ quy tắc chưa nhận ra người già khi người gọi không nói tuổi (F07).

Phát lại S1 chỉ bằng quy tắc (trong `backend/`):

```bash
uv run cuunan-replay --json
```

Mong đợi: không lỗi, `ledger_valid` là `true`, `p1_recall` ≥ 0,9 như thanh an toàn S1 (`backend/tests/test_replay.py`); so với số in
ra trước khi gộp bản sửa, `p1_recall` không giảm.

Kiểm kịch bản và kiểm spec (ở gốc repo):

```bash
python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11
python tools/check_specs.py --strict specs/020-voice-intake
```

Mong đợi: bộ kiểm kịch bản không lỗi (8 bản ghi tổng đài có chữ "TỔNG HỢP"); bộ kiểm spec báo 0 LỖI cho
`specs/020-voice-intake`.

Xem bằng mắt (trong `backend/`, rồi `web/`):

```bash
uv run cuunan-api
pnpm install && pnpm dev
```

Mở `http://localhost:3000`, phát lại S1, mở sự vụ có tin S1-0022: danh sách "Tin đã gộp" có tin "Tổng đài" (hoặc "Phát lại"
sau thay đổi của F04), bảng bằng chứng không có "cấp cứu y tế", sự vụ P1.

### Kết quả kiểm chứng ngày 11/12/2026

Chạy trên laptop demo ở chế độ OFFLINE, với bộ quy tắc và dữ liệu tổng hợp S1. Bản đối chứng là `1914888`; bản có
T004–T008 của PR #81 là `ee1a8cb`.

| Kết quả | `1914888` | `ee1a8cb` |
|---|---|---|
| Phát lại S1 | 77 tin, 59 sự vụ, 0 lỗi | 77 tin, 59 sự vụ, 0 lỗi |
| `p1_recall` | 1,0 | 1,0 |
| Nhật ký | 568 bản ghi, chuỗi băm hợp lệ | 568 bản ghi, chuỗi băm hợp lệ |
| S1-0022 | P1, 6 người, có `sat_lo` và `cap_cuu_y_te` | P1, 6 người, còn `sat_lo` |
| S1-0046 | P3, có `nuoc_dang`, không có `cap_cuu_y_te` | P3, có `nuoc_dang`, không có `cap_cuu_y_te` |

Trên `ee1a8cb`, 7/7 ca trong `test_voice_intake.py` đạt, gồm AC-F20-07 về giữ sàn P1. Toàn bộ backend đạt 1.133 ca,
có 3 xfail sẵn. `check_scenario` đạt với 0 lỗi, gồm đối chiếu địa chỉ cũ. `check_specs --strict` đạt 0 lỗi và
0 cảnh báo cho F20.

Playwright mở chi tiết sự vụ chứa S1-0022 trên bàn trực. Màn hình hiển thị P1, tin tổng đài, sạt lở và 6 người.
Mục "Bằng chứng" không có cấp cứu y tế. Trình duyệt chặn yêu cầu ra ngoài máy và ghi nhận 0 yêu cầu như vậy.

### Kết quả chạy lại ngày 30/12/2026

Chạy trên máy phát triển Windows ở `CUUNAN_MODE=OFFLINE`, gốc `bccde856`. Máy **vẫn nối mạng**: đây không phải lượt rút mạng thật
và không phải máy thi. Số trên S1 là số của tập phát triển, nhãn chưa rà.

| Kết quả | `ee1a8cb` (11/12) | `bccde856` (30/12) |
|---|---|---|
| Phát lại S1 | 77 tin, 59 sự vụ, 0 lỗi | 77 tin, 59 sự vụ, 0 lỗi |
| `p1_recall` | 1,0 | 1,0, không giảm |
| Nhật ký | 568 bản ghi, chuỗi băm hợp lệ | 632 bản ghi, chuỗi băm hợp lệ |
| S1-0022 | P1 | P1 |
| S1-0046 | P3 | P3, không tái hiện P1 giả |

`check_scenario` đạt với 0 lỗi. `check_specs --strict` đạt 0 lỗi và 0 cảnh báo cho F20. Số kiểm thử backend và các bước còn chờ
nằm ở [báo cáo ngày 30/12](../../docs/HUIT-SSIIC-2026/claude-3-ket-qua.md).

T010 còn lượt diễn tập rút mạng thật trên máy thi.

## 2. GĐ1: tin thoại trên laptop demo đã rút mạng

Chuẩn bị khi còn mạng (trong `backend/`), **sau khi Vai A quyết T049**:

1. Cài gói: `uv sync --extra asr`. Không cài `av`: gói đó kèm mã GPL nên bị loại, phần giải mã do sản phẩm tự làm. Lần `uv sync` sau
   mà thiếu `--extra asr` sẽ gỡ gói; khi đó tin thoại chờ người nghe.
   - Máy không có GPU NVIDIA: xóa `.venv/Lib/site-packages/ctranslate2/cudnn64_9.dll`. Điều khoản NVIDIA chỉ cho dùng tệp này trên máy
     có GPU của họ; chạy bằng CPU không cần nó (đã thử 31/12).
   - Để đọc tin thoại Zalo (aac), ogg, m4a, mp3: giải nén một bản FFmpeg **LGPL** ra ngoài kho mã, giữ nguyên tệp `LICENSE.txt`, đặt
     `CUUNAN_ASR_FFMPEG=<đường dẫn ffmpeg.exe>`. Bản đã thử: `ffmpeg-n9.1-latest-win64-lgpl-shared-9.1.zip` của
     `BtbN/FFmpeg-Builds`, sha256 bắt đầu bằng `4247a44c4688`. Bản có GPL bị từ chối. Bỏ qua bước này thì chỉ WAV được phiên âm.
2. Tải trọng số vào một thư mục ngoài kho mã. Thư mục phải có `model.bin`, `config.json`, `tokenizer.json`, `vocabulary.*`; mô hình
   large-v3 cần thêm `preprocessor_config.json`.

   | Ứng viên | Lấy ở đâu | Dung lượng tải | Việc cần người |
   |---|---|---|---|
   | whisper-large-v3-turbo, bản CTranslate2 (MIT) | `dropbox-dash/faster-whisper-large-v3-turbo` (tên cũ `mobiuslabsgmbh/...`), bản `0a363e9161cb`; sha256 của `model.bin` bắt đầu bằng `e76620f83d5f` | 1,6 GB | Tải và chép vào máy thi |
   | PhoWhisper small, medium, large (BSD-3-Clause) | `vinai/PhoWhisper-small`, `-medium`, `-large` | 1,0; 3,1; 6,2 GB | Đăng nhập Hugging Face, chấp nhận điều khoản, rồi đổi định dạng trên máy dev |

   ```bash
   hf download dropbox-dash/faster-whisper-large-v3-turbo --revision 0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf --local-dir C:/mo-hinh/whisper-large-v3-turbo
   ct2-transformers-converter --model vinai/PhoWhisper-medium --output_dir C:/mo-hinh/phowhisper-medium-ct2-int8 --quantization int8 --copy_files tokenizer.json preprocessor_config.json
   ```

   Lệnh đổi định dạng cần `transformers` và `torch` trong một môi trường riêng trên máy dev, không cài vào sản phẩm. Lệnh này chưa
   chạy thử vì PhoWhisper đòi đăng nhập.
3. Đặt `CUUNAN_ASR_ENGINE=faster_whisper`, `CUUNAN_ASR_MODEL_DIR=<thư mục>`, `HF_HUB_OFFLINE=1` trong `backend/.env`.
4. Rút mạng rồi chạy `uv run python -m cuunan.ops.asr_check`: phải thấy `"ready": true`, đúng `model_version`, `"av": null`, và `"reads_compressed": true` nếu đã đặt FFmpeg. Lệnh dùng một nốt
   nhạc nên chỉ chứng minh đường chạy, không nói gì về chất lượng nghe.

```bash
uv run pytest -q
uv run cuunan-api
```

Kiểm bằng tay (đúng diễn tập T050):

1. `GET http://127.0.0.1:8000/health`: `asr.ready` là `true`, `asr.model_version` đúng bản đã chọn.
2. Tải một tệp tổng hợp có đồng ý: `curl --data-binary @tep.wav -H "Content-Type: audio/wav"
   http://127.0.0.1:8000/api/messages/audio` (contracts/voice-intake-api.md): nhận `202`; trên bàn trực
   thấy bản phiên âm theo đoạn, nhãn `live`, nghe lại được bằng vai `truc_xa`.
3. Tải lại đúng tệp đó: nhãn `cached`, nội dung giống hệt.
4. Đổi vai sang `doi_truong`: nút nghe lại bị từ chối có lý do.
5. Tải tệp chỉ có tiếng mưa: tin vẫn có trong hàng "Cần người xem" với văn bản giữ chỗ.
6. `GET /api/ledger`: có `TRANSCRIBE` chỉ với mã băm và số; không có văn bản hay âm thanh.

Ghi đoạn demo (T025, cần người đọc và bản ký đồng ý thật):

1. Vai A duyệt `eval/asr/DONG-Y.md`, nhận bản ký rồi mới cấp `consent_ref`.
2. Chọn 3 đến 5 dòng trong `demo_scripts` của `eval/asr/manifest.yaml`. Người đọc giọng Trung đọc đúng từng chữ, ghi WAV một
   kênh, 16 bit, ở chỗ yên tĩnh.
3. Ghi tiếng mưa riêng, cùng tần số lấy mẫu (tự ghi, hoặc nguồn có giấy phép cho phép dùng). Trộn theo `target_snr_db`; thư mục
   `CUUNAN_ASR_EVAL_DIR` phải nằm ngoài kho mã:

   ```bash
   uv run python ../eval/asr/mix_noise.py --speech sach.wav --noise mua.wav --snr 15 --clip-id trung-01-mua-01
   ```

4. Nghe lại bản đã trộn. Chép `sha256`, `duration_s`, `snr_db` mà lệnh in ra vào một dòng của `clips`, thêm `consent_ref` thật;
   `demo_consent: true` chỉ khi bản ký đồng ý phát trong buổi trình diễn. Chưa ghi `reference`: hai lượt chép độc lập điền sau.
5. Kiểm: `uv run python ../eval/asr/check_set.py --audio-dir <thư mục>`. Hướng dẫn đầy đủ cho người đi thu ở
   `eval/asr/HUONG-DAN-THU-AM.md`.

Đo WER: làm đúng thứ tự và lệnh ở `eval/asr/GIAO-THUC.md` (chép hai lượt, đóng băng, nghe phần `chon` rồi chọn, nghe phần `kiem` một
lần, tính). `wer.py --split kiem --result` chỉ nhận bản nhận dạng của đúng lượt `recognise.py --split kiem` đó. Mong đợi: báo cáo theo ba
giọng với N và khoảng tin cậy; dừng, không in số, nếu mã băm lệch. Đến 31/12/2026 chưa có đoạn ghi âm nào nên mọi lệnh đo đều dừng.
