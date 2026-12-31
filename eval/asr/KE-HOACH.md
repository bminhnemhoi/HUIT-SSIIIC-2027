# Kế hoạch ghi âm và chép chuẩn (F20 T025, T037, T038, T051, T052)

> **Mới là kế hoạch.** Đến 31/12/2026 chưa có người đọc, bản ký đồng ý, đoạn ghi âm, bản chép hay số đo nào. Số lượng dưới đây là
> [Mục tiêu]. Danh sách từng đoạn ở `ke-hoach.yaml`. Người đi thu dùng bản ngắn `HUONG-DAN-THU-AM.md`.

## 1. Cần ai và cần gì

| Cần | Bao nhiêu | Ai lo |
|---|---|---|
| Duyệt mẫu đồng ý `DONG-Y.md`, điền hạn lưu (T047) và người liên hệ | 1 lần, trước mọi buổi ghi | Vai A |
| Người đọc đủ 18 tuổi, có bản ký | 9 người: 3 giọng Bắc, 3 giọng Trung, 3 giọng Nam | Vai E mời, Vai A nhận bản ký và cấp mã |
| Người đọc giọng Trung thứ nhất (`trung-1`) đồng ý thêm dòng "phát đoạn ghi âm trong buổi trình diễn" | 1 trong 9 người | Vai A |
| Tiếng mưa, gió, máy nổ: tự ghi, hoặc nguồn có giấy phép cho dùng | 3 tệp WAV một kênh, 16 bit, cùng tần số lấy mẫu với lời đọc | Vai E; ghi nguồn và giấy phép vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
| Hai người chép khác nhau, không chép giọng của chính mình | 2 | Vai E (lượt một), Vai C (lượt hai) |
| Thư mục âm thanh ngoài kho mã, không nằm trong thư mục đồng bộ công khai | 1 | Vai E |
| Máy có gói nhận dạng và thư mục mô hình (T026) | 1 | Vai C |

## 2. Chia đoạn

- 48 lượt đọc cho ra 60 đoạn; mỗi giọng 20 đoạn. Hợp đồng đòi 50 đến 100 đoạn, mỗi giọng ít nhất 16.
- **Phần chọn**: người thứ nhất của mỗi giọng đọc 4 kịch bản. Mỗi lượt đọc thành hai đoạn, một sạch và một trộn tiếng nền. 24 đoạn.
- **Phần kiểm**: người thứ hai và thứ ba đọc cùng 6 kịch bản khác, mỗi kịch bản hai người ở hai mức tiếng nền khác nhau. 36 đoạn.
- Không người đọc nào và không kịch bản nào có ở cả hai phần.
- Bốn đoạn mưa của `trung-1` (KB-01 đến KB-04) dùng luôn cho T025. Chúng thuộc phần chọn, nên phát thử trên máy demo không làm lộ phần
  kiểm. **Không dùng đoạn của phần kiểm để demo, thử mô hình hay làm nóng bộ đệm.**

## 3. Buổi ghi

1. Vai A nhận bản ký, rồi mới cấp mã người đọc (`B01`, `T01`, `N01`…) và mã đồng ý (`DY-2026-001`…).
2. Người đọc đọc đúng từng chữ của kịch bản, kể cả chỗ ngập ngừng và tự sửa. Ghi ở chỗ yên tĩnh, WAV một kênh, 16 bit. Không nói tên
   hay số điện thoại thật.
3. Đoạn sạch: chép vào thư mục âm thanh với tên `<clip_id>.wav`, rồi lấy mã băm và thời lượng (chạy trong `backend/`):
   ```bash
   uv run python ../eval/asr/check_set.py --describe <thư mục>/trung-01-sach-01.wav
   ```
4. Đoạn có tiếng nền: trộn từ đoạn sạch theo `target_snr_db`. Lệnh in mã băm, thời lượng và SNR đo được:
   ```bash
   uv run python ../eval/asr/mix_noise.py --speech sach.wav --noise mua.wav --snr 15 --clip-id trung-01-mua-01
   ```
5. Thêm một dòng vào `clips` của `manifest.yaml` cho mỗi đoạn, chưa có `reference`. Đoạn sạch không ghi `snr_db`. Các cột ở
   `specs/020-voice-intake/contracts/asr-eval-set.md` mục 2.
6. Kiểm: lệnh báo dòng sai và còn thiếu bao nhiêu cho từng việc.
   ```bash
   uv run python ../eval/asr/check_set.py --audio-dir <thư mục>
   ```

## 4. Hai lượt chép

Hai người nghe riêng. Người chép lượt hai không xem phiếu lượt một; vì vậy bản lượt một nằm ở phiếu ngoài kho mã và chưa ghi vào bảng khai
cho tới khi lượt hai xong. Phiếu không có mã kịch bản để người chép viết điều nghe được, không chép lại lời viết sẵn.

```bash
uv run python ../eval/asr/transcripts.py sheet --by C1 --out <ngoài kho>/luot-1.csv     # Vai E nghe và điền cột ban_chep
uv run python ../eval/asr/transcripts.py sheet --by C2 --out <ngoài kho>/luot-2.csv     # Vai C, độc lập
uv run python ../eval/asr/transcripts.py compare --first <…>/luot-1.csv --second <…>/luot-2.csv --out <…>/thong-nhat.csv
uv run python ../eval/asr/transcripts.py settle --agreed <…>/thong-nhat.csv             # sau khi điền hết cột thong_nhat
```

- Chép đúng điều nghe được, kể cả từ địa phương, chỗ lặp và chỗ nói sai. Không sửa cho đúng ngữ pháp. Số viết bằng chữ hay chữ số đều được.
- `compare` đếm số từ khác nhau sau cùng một bước chuẩn hóa với bộ tính WER. Đoạn giống nhau được điền sẵn; đoạn khác để trống, hai
  người nghe lại cùng nhau rồi điền `thong_nhat`.
- `compare` từ chối khi hai phiếu cùng một mã người chép, còn ô trống, hoặc giống nhau từng ký tự. Lệnh in số đoạn giống nhau từng ký
  tự; gần hết tập thì hỏi lại hai người.
- Phiếu lưu bằng Excel phải là CSV UTF-8; dấu phẩy hay dấu chấm phẩy đều đọc được. Chỉ phát phiếu khi tập đã đủ đoạn.
- `settle` ghi `reference`, `ref_passes: 2` và `ref_diff` vào bảng khai. Nó từ chối cả tập khi có một dòng chưa hợp lệ. Người đọc
  đọc khác kịch bản ở trường quan trọng thì phải ghi `critical` riêng cho đoạn đó trước.
- Tỉ lệ khác nhau giữa hai lượt tự hiện trong `KET-QUA.md`.

Công cụ không chứng minh được hai người đã nghe riêng. Hai người chép tự xác nhận điều đó khi mở PR.

## 5. Bước tiếp

Chọn bộ nhận dạng, chọn ngưỡng, đóng băng và chạy phần kiểm: `GIAO-THUC.md`.
