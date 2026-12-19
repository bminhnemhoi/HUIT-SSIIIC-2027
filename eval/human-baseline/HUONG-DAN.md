# Hướng dẫn buổi đo Baseline người (F24 T032, AC-F24-03, AC-F24-19)

Tài liệu dùng để tổ chức buổi đo **3–5 người × 100 yêu cầu** (dự kiến tuần 27/12–02/01) nhằm tạo đường cơ sở so sánh trung thực với hệ thống **[Tên dự án]** trên cùng tập yêu cầu giữ riêng.

---

## 1. Quy tắc bảo vệ quyền riêng tư và tính độc lập

1. **Người tham gia**: 3–5 người **không tham gia chỉnh quy tắc/lời nhắc** của dự án trong GĐ1.
2. **Ẩn danh trong repo**: Mỗi người được cấp một mã bí danh cố định (`NG-01`, `NG-02`, …, `NG-05`). **Tuyệt đối không ghi họ tên, email hay số điện thoại thật** vào các tệp phiếu trong `eval/human-baseline/phieu/`.
3. **Văn bản đồng ý**: Người tham gia ký xác nhận mẫu đồng ý ở mục 5; **bản đã ký do Vai A lưu giữ ngoài repo**, không commit lên Git.
4. **Chống lộ đáp án**: Bảng tính phát cho người tham gia xuất bằng `eval/human_baseline.py sample` — đã xóa hoàn toàn nhãn vàng và đề xuất AI.

---

## 2. Chuẩn bị phiếu (Vai C / Vai E)

```bash
# Xuất 100 yêu cầu trộn theo hạt giống cố định (ví dụ trên tập giữ riêng S2 đã đóng băng)
python eval/human_baseline.py sample \
  --input data/scenarios/S2-yagi-bac-bo-2024-09/messages.jsonl \
  --k 100 --seed 2026 \
  --out eval/human-baseline/mau-phieu.csv
```

Sao chép `mau-phieu.csv` thành từng bản riêng `NG-01.csv`, `NG-02.csv`, … cho mỗi người tham gia.

---

## 3. Quy trình bấm giờ và gán nhãn

- Mỗi người làm độc lập trên phiếu của mình, không trao đổi trong lúc làm.
- Với từng dòng (`item_id`, `text`), người tham gia điền:
  - `priority`: chọn một trong `P1` (nguy hiểm tính mạng cấp bách), `P2` (cần cứu trợ khẩn nhưng chưa đe dọa tính mạng ngay), `P3` (nhu yếu phẩm / thông tin / đã an toàn).
  - `is_duplicate`: `co` hoặc `khong` (nếu nhận thấy trùng với tin trước đó trong phiếu).
  - `seconds`: số giây thực tế từ lúc bắt đầu đọc tin đến khi chốt mức (bấm đồng hồ từng tin hoặc ghi giờ bắt đầu/kết thúc từng khối).
  - `note`: ghi chú ngắn nếu tin mơ hồ (tùy chọn).
- Nếu người tham gia dừng giữa chừng (ví dụ làm xong 70/100 tin), **để trống các dòng chưa làm** — không điền bừa; bộ tổng hợp sẽ ghi đúng cỡ mẫu thực `n = 70`.

---

## 4. Tổng hợp kết quả và đặt cạnh hệ thống

Lưu các phiếu đã điền (chỉ mang mã bí danh `NG-01.csv`, …) vào `eval/human-baseline/phieu/` rồi chạy:

```bash
python eval/human_baseline.py aggregate \
  --sheets eval/human-baseline/phieu/ \
  --gold data/scenarios/S2-yagi-bac-bo-2024-09/labels.jsonl \
  --out eval/results/human-baseline-summary.json
```

Báo cáo phải ghi rõ **cỡ mẫu thực `n = …`**, **trung vị (`seconds_median`)**, **phân vị 90 (`seconds_p90`)**, độ đồng thuận với nhãn vàng và recall P1 đặt cạnh kết quả máy trên đúng cùng tập `item_id`.

---

## 5. Mẫu văn bản đồng ý tham gia (bản đã ký giữ NGOÀI repo)

> **PHIẾU ĐỒNG Ý THAM GIA THỬ NGHIỆM ĐÁNH GIÁ HỆ THỐNG [Tên dự án]**
>
> Tôi đồng ý tham gia buổi gán nhãn 100 tin kêu cứu **tổng hợp** (không chứa dữ liệu người thật) phục vụ đánh giá khoa học cuộc thi HUIT SSIIC 2026.
> - Tôi hiểu rằng kết quả của tôi chỉ được lưu trong kho mã nguồn dưới **mã bí danh** (`NG-__`), không gắn họ tên thật.
> - Tôi có quyền dừng bất kỳ lúc nào mà không chịu ràng buộc.
>
> Mã bí danh được cấp: `NG-____`  |  Ngày: `____/____/2026`  |  Chữ ký người tham gia: `____________`
