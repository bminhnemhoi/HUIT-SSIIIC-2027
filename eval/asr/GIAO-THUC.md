# Giao thức chọn, đóng băng và đo nhận dạng giọng nói (F20 T040)

> **ĐỀ XUẤT, chờ Vai C rà và Vai A duyệt. Chưa đóng băng.** Viết ngày 31/12/2026, khi chưa có đoạn ghi âm nào, để luật có trước số. Sau khi
> đóng băng, sửa tệp này thì lệnh chạy phần kiểm từ chối.

## 1. Thứ tự

| Bước | Việc | Điều kiện để qua |
|---|---|---|
| 1 | Vai A duyệt tệp này | Dòng của `eval/asr/GIAO-THUC.md` trong `eval/FROZEN.md` |
| 2 | Đủ tập và đủ hai lượt chép (`KE-HOACH.md`) | `check_set.py --complete --audio-dir <thư mục>` có mã thoát 0 |
| 3 | Đóng băng bảng khai | Dòng của `eval/asr/manifest.yaml` trong `eval/FROZEN.md` |
| 4 | Nghe phần chọn bằng từng ứng viên, rồi chọn | `lua-chon.json` do `choose.py` ghi |
| 5 | Vai A duyệt lựa chọn, đóng băng | Dòng của `eval/asr/lua-chon.json` trong `eval/FROZEN.md` |
| 6 | Nghe phần kiểm **một lần**, tính WER | `kiem-da-chay.json` và `KET-QUA.md` |
| 7 | Vai A duyệt PR | Từ đây con số mới được lên slide |

**Trước bước 4** phải gộp xong bản bộ nhận dạng sẽ dùng ở Chung kết (tham số `r5.2`, chờ Vai A quyết giấy phép ở T049). Tham số nằm trong lựa chọn
đã đóng băng, nên lựa chọn làm với `r5.1` sẽ bị phần kiểm từ chối và phải làm lại.

## 2. Lệnh (trong `backend/`, đã đặt `CUUNAN_ASR_EVAL_DIR`)

```bash
uv run python ../eval/freeze.py --add ../eval/asr/GIAO-THUC.md --approvers "<Vai A, ngày>"          # bước 1
uv run python ../eval/asr/check_set.py --complete                                                   # bước 2
uv run python ../eval/freeze.py --add ../eval/asr/manifest.yaml --approvers "<Vai A, ngày>"         # bước 3
uv run python ../eval/asr/recognise.py --split chon --model-dir <mô hình A> --out <ngoài kho>/a.json   # bước 4, mỗi ứng viên một lần
uv run python ../eval/asr/recognise.py --split chon --model-dir <mô hình B> --out <ngoài kho>/b.json
uv run python ../eval/asr/choose.py --hyp <…>/a.json <…>/b.json --out ../eval/asr/lua-chon.json
uv run python ../eval/freeze.py --add ../eval/asr/lua-chon.json --approvers "<Vai A, ngày>"         # bước 5
uv run python ../eval/asr/recognise.py --split kiem --model-dir <mô hình đã chọn> --out <ngoài kho>/kiem.json   # bước 6
uv run python ../eval/asr/wer.py --split kiem --hyp <…>/kiem.json --result --out ../eval/asr/KET-QUA.md
```

## 3. Luật chọn bộ nhận dạng

Ứng viên và cách chạy ở `specs/020-voice-intake/research.md` R3, R5. Mọi ứng viên nghe đúng cùng các đoạn của phần chọn, trên cùng một máy.
So lần lượt, bằng nhau mới xét mức sau:

1. tỉ lệ đoạn sai trường quan trọng, trung bình ba giọng;
2. WER, trung bình ba giọng;
3. số giây xử lý cho một giây âm thanh, không tính lúc nạp mô hình.

Mỗi giọng nặng như nhau. Đoạn không ra chữ nào tính là sai hết. Thiếu một giọng hay thiếu một đoạn thì không được chọn.

## 4. Luật chọn ngưỡng "đọc lại" (`CUUNAN_ASR_REREAD_BELOW`)

- Đơn vị là **một trường quan trọng trong một đoạn**: số người, địa danh, từ chỉ nguy hiểm. Trường sai khi có cụm của nó không còn nguyên trong
  bản nhận dạng.
- Trường được tính là bắt được khi **bàn trực thật sự hiện cờ** ở trường đó: `choose.py` gọi đúng hàm gắn cờ của sản phẩm
  (`extraction/reread.py`), gồm cả cờ do người gọi tự sửa hay có nhiễu. Nghe sai đến mức không còn đọc ra giá trị nào thì không có cờ, dù độ tin
  cậy thấp. `lua-chon.json` ghi số trường sai không ngưỡng nào bắt được.
- Đoạn không ra chữ nào không tính vào việc chọn ngưỡng: cả tin đã vào hàng "Cần người xem".
- Xét các ngưỡng từ 0,30 đến 0,95, cách nhau 0,05. Lấy **ngưỡng thấp nhất** gắn cờ được ít nhất 90% [Mục tiêu] số trường sai.
- Không ngưỡng nào đạt 90%: lấy ngưỡng bắt được nhiều nhất, thấp nhất trong các ngưỡng bằng nhau.
- Có ít hơn 10 trường sai: không đủ để chọn, giữ mặc định 0,6 và ghi rõ như vậy.
- `lua-chon.json` ghi cả tỉ lệ trường bị gắn cờ ở từng ngưỡng, để Vai A thấy người trực phải đọc lại thêm bao nhiêu.

Ngưỡng chỉ gắn cờ cho người đọc lại; nó không đổi mức ưu tiên.

## 5. Phần kiểm chỉ chạy một lần

- `recognise.py --split kiem` từ chối khi tập chưa đủ, khi bảng khai, giao thức hay lựa chọn lệch sổ đóng băng, hoặc khi mô hình đang nạp khác
  lựa chọn. Bị từ chối ở đây chưa mất lượt chạy.
- Trước đó lệnh đọc trọn từng tệp: tệp bị cắt, quá 10 MB, quá 120 giây hay chỉ có im lặng thì dừng, chưa mất lượt chạy. Đoạn nghe được mà
  không ra chữ thì tính là sai hết; tệp mà bộ nhận dạng không đọc được thì lệnh dừng, không chấm.
- Trước khi nghe đoạn đầu tiên, lệnh ghi `eval/asr/kiem-da-chay.json` (giờ, mô hình, mã băm). Commit tệp này cùng báo cáo. Đã có tệp thì lệnh
  từ chối.
- Nghe xong, lệnh ghi mã băm bản nhận dạng vào dấu. `wer.py --result` chỉ nhận đúng bản nhận dạng đó, trên đúng bảng khai lúc chạy, và không
  ghi đè `KET-QUA.md`. Đóng băng lại bảng khai đã sửa không mở lại được đường này.
- `lua-chon.json` ghi mã băm bảng khai và giao thức lúc chọn. Đổi một trong hai rồi đóng băng lại thì phải nghe và chọn lại.
- Máy hỏng giữa chừng: chỉ Vai A được cho chạy lại. Ghi lý do và giờ của cả hai lượt vào phần ghi chú của `KET-QUA.md`.
- Sau khi thấy số của phần kiểm, không đổi mô hình, ngưỡng, bản chép hay cách tính rồi báo số mới như kết quả. Số tính lại là số khám phá.

## 6. Đọc kết quả thế nào

- Báo cáo có N, WER, WER bỏ dấu, lỗi trường quan trọng, khoảng tin cậy 95%, ba ca sai mỗi giọng và tỉ lệ khác nhau giữa hai lượt chép.
  Không có mục tiêu và không có chữ "đạt".
- Theo kế hoạch, phần kiểm chỉ có 12 đoạn và 2 người đọc mỗi giọng. Khoảng tin cậy rút lại theo đoạn, nên **hẹp hơn thực tế**: các đoạn của một
  người giống nhau. Không kết luận giọng nào khó hơn khi hai khoảng còn chồng nhau.
- Người đọc kịch bản trong phòng yên tĩnh, tiếng nền trộn sau. Số đo không thay cho cuộc gọi thật giữa bão.
