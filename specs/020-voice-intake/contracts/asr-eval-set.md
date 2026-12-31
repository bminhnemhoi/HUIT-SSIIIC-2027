# Hợp đồng: tập ghi âm đánh giá và báo cáo WER (F20, GĐ1)

**Ngày**: 2026-12-10 | **Chủ**: Vai C (bộ tính), Vai E (ghi âm, bản chép), Vai A (đồng ý, công bố)

## 1. Tệp

| Tệp | Trong kho mã công khai? | Nội dung |
|---|---|---|
| `eval/asr/manifest.yaml` (mới) | Có | `scripts`: 30 kịch bản đọc; `demo_scripts`: kế hoạch ghi âm demo của T025; `clips`: một dòng mỗi đoạn (mục 2) |
| `eval/asr/DONG-Y.md` (mới) | Có | mẫu văn bản đồng ý, không có chữ ký; ngày 30/12/2026 còn là bản nháp chờ Vai A duyệt |
| `eval/asr/wer.py` (mới) | Có | bộ tính, thư viện chuẩn; đọc bảng khai bằng PyYAML đã có trong nhóm dev của backend |
| `eval/asr/mix_noise.py` (mới) | Có | trộn tiếng nền vào đoạn sạch ở SNR định trước, in mã băm, thời lượng và SNR; không ghi vào kho mã, không sinh `consent_ref` |
| `eval/asr/KE-HOACH.md`, `eval/asr/ke-hoach.yaml` (mới) | Có | kế hoạch 60 đoạn [Mục tiêu] cho 9 người đọc; chỗ trống, không phải mã người |
| `eval/asr/HUONG-DAN-THU-AM.md` (mới) | Có | hướng dẫn ngắn cho người đi thu |
| `eval/asr/check_set.py` (mới) | Có | kiểm bảng khai, báo còn thiếu gì theo từng việc; chỉ đọc |
| `eval/asr/transcripts.py` (mới) | Có | phát phiếu chép trống, so hai lượt, ghi bản thống nhất; phiếu nằm ngoài kho mã |
| `eval/asr/GIAO-THUC.md` (mới) | Có | luật chọn bộ nhận dạng, chọn ngưỡng và đóng băng; đề xuất, chờ Vai A duyệt |
| `eval/asr/recognise.py`, `eval/asr/choose.py` (mới) | Có | nghe tập bằng bộ nhận dạng của sản phẩm; chọn trên phần `chon` |
| `eval/asr/lua-chon.json`, `eval/asr/kiem-da-chay.json` | Có, chỉ khi đã chạy thật | lựa chọn đã đóng băng; dấu phần `kiem` đã chạy |
| `eval/asr/KET-QUA.md` (mới) | Có | báo cáo trên phần kiểm (mục 4) |
| Tệp âm thanh | Không | thư mục do Vai E giữ, đường dẫn qua biến môi trường `CUUNAN_ASR_EVAL_DIR` |
| Bản ký đồng ý | Không | Vai A giữ; trong kho chỉ có `consent_ref` |

## 2. Dòng của `clips` trong bảng khai

Mỗi mục của `scripts` có `script_id`, `voice` (giọng hợp với cách nói), `text` (lời đọc, số viết bằng chữ) và `critical`. Đoạn
không ghi `critical` riêng thì lấy của kịch bản. `reference` luôn là bản chép của chính đoạn đó, không chép từ kịch bản, vì
người đọc có thể đọc khác một chữ.

Mỗi dòng của `demo_scripts` chỉ có `script_id`, `noise` và `target_snr_db` (mức định trộn, không phải số đo). Bộ tính bỏ qua danh sách này;
đoạn chỉ được tính khi có dòng trong `clips`. `snr_db` = 20·log10(RMS tiếng nói / RMS tiếng nền) trên cả đoạn.

```yaml
- clip_id: trung-03-mua-07
  speaker_code: T03            # mã ẩn danh, không phải tên
  accent: trung                # bac | trung | nam
  noise: mua                   # sach | mua | gio | may_no
  snr_db: 10
  split: kiem                  # chon | kiem; chia theo speaker_code
  sha256: "<64 hex>"
  duration_s: 31.2
  script_id: KB-12             # kịch bản tổng hợp do đội viết
  reference: "alo cứu với nhà tui ở thôn mỹ xuân xã hòa thịnh huyện tây hòa ..."
  critical: {people_count: "6", location: ["mỹ xuân", "hòa thịnh", "tây hòa"], hazard: ["nước lên tới giường"]}
  consent_ref: DY-2026-031     # đúng dạng mã của bản ký thì mới được tính
  demo_consent: true           # chỉ khi bản ký đồng ý phát trong buổi trình diễn; T025 chỉ đếm đoạn có dòng này
  ref_passes: 2                # số lượt chép độc lập đã thống nhất; transcripts.py ghi
  ref_diff: 1                  # số từ hai lượt chép khác nhau trước khi thống nhất
```

Bảng khai công khai nên `check_set.py` từ chối cột ngoài danh sách trên, `clip_id` không theo mẫu và số điện thoại ngoài dạng `0900000xxx`; lệnh
không in lại giá trị sai dạng vì đó có thể là tên thật.

## 3. Luật của bộ tính

1. Đoạn thiếu `consent_ref`, hoặc có chữ không đúng dạng `DY-20xx-xxx` (như "chờ ký"), bị loại, được đếm trong báo cáo (AC-F20-17).
2. Chế độ ra kết quả kiểm mã băm từng tệp và mã băm bảng khai với sổ đóng băng; lệch thì dừng, không in số (AC-F20-17).
3. Không `speaker_code` nào có ở cả phần `chon` và phần `kiem`; vi phạm thì dừng. Không `script_id` nào có ở cả hai phần: `check_set.py`
   báo lỗi, nên phần `kiem` không chạy được.
4. Phần `kiem` chỉ chạy ở chế độ ra kết quả, sau khi bộ nhận dạng và ngưỡng đã chốt trên phần `chon`.
5. Bộ tính không gọi mô hình. Bản nhận dạng ghi sẵn trong một tệp JSON `{"engine": "...", "params": "...", "clips": {clip_id: văn
   bản}}` và đưa vào bằng `--hyp`. Đoạn không có bản nhận dạng tính là sai hết, được đếm riêng, không bị bỏ ra. Tệp mà bộ nhận dạng không đọc
   được thì khác: `recognise.py` dừng, và kiểm trọn mọi tệp trước khi để dấu phần `kiem`. Tệp âm thanh
   tên `<clip_id>.wav` trong thư mục `CUUNAN_ASR_EVAL_DIR`.
6. Chuẩn hóa văn bản và cách tính WER, lỗi trường quan trọng, khoảng tin cậy theo `research.md` R9; hạt giống cố định.
7. Chế độ ra kết quả từ chối khi có đoạn chưa đủ `ref_passes: 2`. Báo cáo ghi tỉ lệ từ khác nhau giữa hai lượt chép.
8. `recognise.py --split kiem` chỉ chạy một lần, sau khi bảng khai, giao thức và lựa chọn đã vào sổ đóng băng. Lựa chọn phải được làm trên đúng
   bảng khai và giao thức đó.
9. `wer.py --result` chỉ dành cho phần `kiem`, chỉ nhận bản nhận dạng có mã băm trong `kiem-da-chay.json` và bảng khai chưa đổi từ lúc đó.

## 4. Báo cáo `eval/asr/KET-QUA.md`

Mỗi giọng một dòng:

| Giọng | N đoạn | WER | WER bỏ dấu thanh | Lỗi trường quan trọng | Khoảng tin cậy 95% của WER | Ghi chú |
|---|---|---|---|---|---|---|

Kèm: 3 ca sai nặng nhất mỗi giọng (bản chép chuẩn, bản nhận dạng, trường sai), phiên bản bộ nhận dạng và tham số, số đoạn bị
loại vì thiếu đồng ý, ngày chạy, và dòng "tập của đội, N đoạn, chưa đại diện; không đặt mục tiêu". Con số chỉ lên slide sau khi
Vai A duyệt PR.
