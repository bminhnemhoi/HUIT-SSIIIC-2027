# Hướng dẫn thu bản ghi hợp lệ cho Vai E (F20 T025, T037, T038)

Bản ngắn để làm theo trong buổi thu. Lý do và số lượng ở `KE-HOACH.md`. Đến 31/12/2026 chưa có người đọc hay đoạn ghi âm nào.

## Chưa đủ ba điều này thì chưa bấm ghi

1. Vai A đã duyệt `DONG-Y.md`, đã điền hạn lưu và người liên hệ.
2. Người đọc đủ 18 tuổi, tự ký và giữ một bản. Dòng "đồng ý ghi âm" và dòng "đồng ý công khai chữ đã đọc" đều là **Có**.
3. Vai A đã nhận bản ký rồi **mới** cấp mã người đọc (`B01`, `T01`, `N01`…) và mã đồng ý (`DY-2026-001`…).

Không ký thay, không điền mã tạm như "chờ ký". Công cụ coi mã tạm là chưa có đồng ý.

## Chuẩn bị thư mục

Hai thư mục riêng, ngoài kho mã, không nằm trong thư mục tự đồng bộ (OneDrive, Google Drive):

- `goc`: bản thu gốc, đặt tên bằng mã, ví dụ `T01-KB-05.wav`. Không đặt tên người.
- `tap`: chỉ các đoạn của tập. Đặt biến `CUUNAN_ASR_EVAL_DIR` trỏ vào đây.

## Ai đọc gì

| Người | Kịch bản (`scripts` trong `manifest.yaml`) | Phần |
|---|---|---|
| Bắc 1 | KB-11 đến KB-14 | chọn |
| Bắc 2, Bắc 3 | KB-15 đến KB-20 | kiểm |
| Trung 1 | KB-01 đến KB-04 | chọn |
| Trung 2, Trung 3 | KB-05 đến KB-10 | kiểm |
| Nam 1 | KB-21 đến KB-24 | chọn |
| Nam 2, Nam 3 | KB-25 đến KB-30 | kiểm |

Không đổi kịch bản giữa hai phần: công cụ từ chối. Đoạn nào trộn tiếng gì, ở mức nào: xem `ke-hoach.yaml`.

## Trong buổi thu

1. Phòng yên tĩnh, tắt quạt và chuông. Điện thoại cách miệng khoảng một gang tay. **Không bật tiếng mưa lúc đọc**; tiếng nền trộn sau.
2. Người đọc đọc đúng từng chữ, kể cả chỗ ngập ngừng và tự sửa. Mỗi kịch bản một tệp, không quá 120 giây.
3. Không nói tên, số điện thoại hay địa chỉ thật. Lỡ nói thì xóa tệp đó và thu lại.
4. Nghe lại ngay từng tệp: đủ câu, không vỡ tiếng, không có giọng người khác.

Tệp phải là WAV một kênh, 16 bit, không quá 10 MB (dùng 16 kHz thì luôn đủ); mọi tệp, kể cả tiếng nền, cùng một tần số lấy mẫu. Điện thoại cho ra `.m4a` thì đổi, đồng thời bỏ thông tin
kèm theo tệp (tên máy, vị trí):

```bash
ffmpeg -i ban-thu.m4a -map_metadata -1 -ac 1 -ar 16000 -c:a pcm_s16le T01-KB-05.wav
```

Tiếng mưa, gió, máy nổ: tự thu, hoặc lấy nguồn có giấy phép cho dùng và ghi nguồn vào `docs/KHAI-BAO-SU-DUNG-AI.md`.

## Đưa vào tập (chạy trong `backend/`; trên Windows đặt `PYTHONIOENCODING=utf-8`)

1. Đoạn sạch: chép sang `tap/<clip_id>.wav`, rồi lấy thời lượng và mã băm. Lệnh từ chối tệp hai kênh hoặc chỉ có im lặng.
   ```bash
   uv run python ../eval/asr/check_set.py --describe <tap>/trung-01-sach-01.wav
   ```
2. Đoạn có tiếng nền:
   ```bash
   uv run python ../eval/asr/mix_noise.py --speech <goc>/T01-KB-01.wav --noise mua.wav --snr 15 --clip-id trung-01-mua-01
   ```
3. Thêm một dòng vào `clips` của `manifest.yaml`. Mỗi đoạn bắt đầu bằng dấu `-`; chép đúng số mà lệnh in ra:
   ```yaml
   - clip_id: trung-01-mua-01     # giọng, số người đọc, tiếng nền, số thứ tự; không có tên người
     speaker_code: <mã Vai A cấp>
     accent: trung                # bac | trung | nam
     noise: mua                   # sach | mua | gio | may_no
     snr_db: <lệnh in ra>         # đoạn sạch thì bỏ dòng này
     split: chon                  # chon | kiem, theo bảng trên
     sha256: "<lệnh in ra>"
     duration_s: <lệnh in ra>
     script_id: KB-01
     consent_ref: <mã Vai A cấp>
     demo_consent: true           # chỉ khi bản ký ghi Có ở dòng "phát trong buổi trình diễn"; không thì bỏ dòng này
   ```
   Xóa các chú thích sau dấu `#` khi chép. Không thêm cột khác: tệp này công khai.
4. Kiểm sau **mỗi** người đọc. Lệnh báo dòng sai, việc còn thiếu và tệp không có dòng trong bảng khai:
   ```bash
   uv run python ../eval/asr/check_set.py --audio-dir <tap>
   ```

Chỉ commit `manifest.yaml`. Âm thanh, phiếu chép và bản ký không bao giờ vào kho mã.

## Sau khi đủ đoạn

- **Phát phiếu chép khi đã đủ cả tập.** Thêm đoạn sau đó thì phiếu cũ không khớp nữa.
- Vai E chép lượt một, Vai C chép lượt hai, không cho nhau xem. Lưu bằng Excel thì chọn **CSV UTF-8**. Không tự chép giọng của mình.
- Không phát, không nghe thử bằng mô hình các đoạn phần kiểm.

## Khi có người rút đồng ý

Ngừng dùng ngay và báo Vai A. Xóa mọi tệp của mã đó trong cả `goc` lẫn `tap`, bỏ dòng khỏi `clips`, rồi chạy lại lệnh ở bước 4: tệp còn sót
trong `tap` sẽ hiện ra; `goc` phải tự kiểm.
