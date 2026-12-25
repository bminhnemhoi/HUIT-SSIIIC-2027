# Hợp đồng: tập ghi âm đánh giá và báo cáo WER (F20, GĐ1)

**Ngày**: 2026-12-10 | **Chủ**: Vai C (bộ tính), Vai E (ghi âm, bản chép), Vai A (đồng ý, công bố)

## 1. Tệp

| Tệp | Trong kho mã công khai? | Nội dung |
|---|---|---|
| `eval/asr/manifest.yaml` (mới) | Có | `scripts`: 30 kịch bản đọc; `clips`: một dòng mỗi đoạn (mục 2) |
| `eval/asr/DONG-Y.md` (mới) | Có | mẫu văn bản đồng ý, không có chữ ký |
| `eval/asr/wer.py` (mới) | Có | bộ tính, thư viện chuẩn; đọc bảng khai bằng PyYAML đã có trong nhóm dev của backend |
| `eval/asr/KET-QUA.md` (mới) | Có | báo cáo trên phần kiểm (mục 4) |
| Tệp âm thanh | Không | thư mục do Vai E giữ, đường dẫn qua biến môi trường `CUUNAN_ASR_EVAL_DIR` |
| Bản ký đồng ý | Không | Vai A giữ; trong kho chỉ có `consent_ref` |

## 2. Dòng của `clips` trong bảng khai

Mỗi mục của `scripts` có `script_id`, `voice` (giọng hợp với cách nói), `text` (lời đọc, số viết bằng chữ) và `critical`. Đoạn
không ghi `critical` riêng thì lấy của kịch bản. `reference` luôn là bản chép của chính đoạn đó, không chép từ kịch bản, vì
người đọc có thể đọc khác một chữ.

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
  consent_ref: DY-2026-031     # có thì mới được tính
```

## 3. Luật của bộ tính

1. Đoạn thiếu `consent_ref` bị loại, được đếm trong báo cáo (AC-F20-17).
2. Chế độ ra kết quả kiểm mã băm từng tệp và mã băm bảng khai với sổ đóng băng; lệch thì dừng, không in số (AC-F20-17).
3. Không `speaker_code` nào có ở cả phần `chon` và phần `kiem`; vi phạm thì dừng.
4. Phần `kiem` chỉ chạy ở chế độ ra kết quả, sau khi bộ nhận dạng và ngưỡng đã chốt trên phần `chon`.
5. Bộ tính không gọi mô hình. Bản nhận dạng ghi sẵn trong một tệp JSON `{"engine": "...", "params": "...", "clips": {clip_id: văn
   bản}}` và đưa vào bằng `--hyp`. Đoạn không có bản nhận dạng tính là sai hết, được đếm riêng, không bị bỏ ra. Tệp âm thanh
   tên `<clip_id>.wav` trong thư mục `CUUNAN_ASR_EVAL_DIR`.
6. Chuẩn hóa văn bản và cách tính WER, lỗi trường quan trọng, khoảng tin cậy theo `research.md` R9; hạt giống cố định.

## 4. Báo cáo `eval/asr/KET-QUA.md`

Mỗi giọng một dòng:

| Giọng | N đoạn | WER | WER bỏ dấu thanh | Lỗi trường quan trọng | Khoảng tin cậy 95% của WER | Ghi chú |
|---|---|---|---|---|---|---|

Kèm: 3 ca sai nặng nhất mỗi giọng (bản chép chuẩn, bản nhận dạng, trường sai), phiên bản bộ nhận dạng và tham số, số đoạn bị
loại vì thiếu đồng ý, ngày chạy, và dòng "tập của đội, N đoạn, chưa đại diện; không đặt mục tiêu". Con số chỉ lên slide sau khi
Vai A duyệt PR.
