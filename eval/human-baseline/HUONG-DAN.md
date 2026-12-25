# Buổi đo người làm tay

Mục đích: biết một người đọc 100 tin kêu cứu bằng tay mất bao lâu, đúng tới đâu, rồi đặt cạnh máy trên đúng 100 tin đó
(F24 T032, T034; AC-F24-03, AC-F24-19). Số này trả lời câu giám khảo nào cũng hỏi: "so với người thì sao?".

**Cần:** 3 đến 5 người, mỗi người một máy tính có trình duyệt, một buổi khoảng 2 giờ kể cả nghỉ `[ước, chưa đo]`. Không cần mạng.
**Khi nào:** 27/12/2026 đến 02/01/2027.

## Ai được tham gia

- Người **không** viết hay chỉnh quy tắc của hệ thống, chưa đọc kịch bản S2. Sinh viên ngoài đội là hợp nhất; được một người từng trực ở xã thì quý.
- Không cần biết về dự án. Đừng kể cho họ máy làm thế nào hay làm đúng bao nhiêu.

## Trước buổi đo (người tổ chức)

1. Sinh trang ghi phiếu, chạy ở gốc repo:

   ```bash
   backend/.venv/Scripts/python.exe eval/human_baseline.py page --scenario S2-yagi-bac-bo-2024-09 --out eval/human-baseline/ra/phieu-do.html
   ```

   Lệnh rút 100 tin theo hạt giống 2026 và xếp theo giờ đến. Trang không có nhãn hay kết quả của máy. Thư mục `ra/` không vào
   Git vì trang có tin của tập giữ riêng: ai chỉnh luật thì đừng mở.
2. Tự làm phần **Làm thử** để biết trang chạy ra sao (5 tin của S1, tập phát triển). Muốn thử cả phần tính giờ thì dùng mã `NG-99`,
   đừng dùng mã sẽ cấp cho người tham gia: trang nhớ phần làm dở theo mã.
3. In phiếu đồng ý ở cuối trang này, mỗi người một bản.
4. Chép `phieu-do.html` sang từng máy. Mở bằng Chrome hoặc Edge, bấm đúp là chạy.
5. Cấp mã `NG-01`, `NG-02`… Bảng nối mã với tên do trưởng nhóm giữ **ngoài repo**.

## Trong buổi đo

1. Người tham gia đọc và ký phiếu đồng ý.
2. Đọc phần "Chọn mức" và "Trùng hay không" trên trang, làm thử 5 tin, hỏi cho rõ. Sau đó người tổ chức không gợi ý nữa.
3. Nhập mã bí danh, bấm **Bắt đầu**. Với mỗi tin: chọn mức, chọn xã (hoặc "không rõ"), chọn tin trước nếu cùng một vụ, bấm **Chốt**.
4. Được mở bản đồ hay trang tra cứu địa giới. Không dùng trợ lý AI, không hỏi nhau.
5. Cần nghỉ thì bấm **Tạm nghỉ**; đồng hồ dừng và chữ của tin được che.
6. Xong thì bấm **Tải phiếu** và nộp tệp `NG-01.csv`. Muốn thôi giữa chừng: bấm **Dừng và tải phiếu**, rồi **Tải phiếu**; tệp mang tên dạng
   `NG-01-moi-20-tin.csv` và vẫn dùng được. Có cả hai tệp của một người thì lệnh tổng hợp chỉ tính bản đủ. Đừng đổi tên tệp theo tên thật.

Lỡ tắt trang thì mở lại, nhập đúng mã cũ là làm tiếp từ tin đang dở.

## Sau buổi đo

1. **Chưa mở phiếu.** Chờ tới khi máy đã đo xong một lần trên tập giữ riêng (`eval/PROTOCOL.md` mục 6), để không ai chỉnh luật theo phiếu.
2. Chờ hết hạn rút phiếu ghi trong bản đồng ý rồi mới commit phiếu vào `eval/human-baseline/phieu/`: đã vào lịch sử Git thì không xóa hẳn được.
3. Ghép với kết quả của máy:

   ```bash
   backend/.venv/Scripts/python.exe eval/human_baseline.py aggregate --sheets eval/human-baseline/phieu/ \
     --gold data/scenarios/S2-yagi-bac-bo-2024-09/labels.jsonl \
     --system eval/results/<ngày>-do-mot-lan/S2-yagi-bac-bo-2024-09/tung-tin.json \
     --out eval/results/<ngày>-nguoi-lam-tay.json
   ```

   Lệnh in bảng từng người, dòng "Máy" ngay dưới tính trên đúng những tin người đó đã làm, và thời gian một tin P1 phải chờ nếu cả
   loạt tới cùng lúc.

## Đọc bảng cho đúng

- Viết kèm số người và số tin. Ba đến năm người là mẫu nhỏ: nói "ở buổi đo này", đừng nói "người thường chậm hơn".
- Nhãn S2 do AI đề xuất và chưa ai rà. Người và máy lệch nhãn chưa chắc là sai; `level_kappa` của từng người cũng là lần đầu có
  người ngoài chấm lại bộ nhãn này. Kappa dưới 0,6 `[Mục tiêu]` thì phải nói nhãn còn yếu.
- Tin máy chuyển cho người xem được tính là "không đúng mức" và "không bắt được P1", nên bảng nghiêng về phía người.
- Máy đọc cả 109 tin của S2, người đọc 100 tin rút ra. Phần so chỉ tính 100 tin đó.
- Người nào thắng máy ở cột nào thì công bố y như vậy.

## Phương án dự phòng: Excel

Không mở được trang thì dùng `eval/human_baseline.py sample --input data/scenarios/S2-yagi-bac-bo-2024-09/messages.jsonl --out eval/human-baseline/ra/NG-01.csv`.
Người tham gia điền `priority` và tự ghi `seconds`; cách này không có xã, không có cụm trùng, và giờ kém chính xác hơn.

---

## Phiếu đồng ý tham gia (in ra; bản đã ký giữ NGOÀI repo)

> **ĐỒNG Ý THAM GIA BUỔI ĐO NGƯỜI XỬ LÝ TIN KÊU CỨU**
> Đề tài Kairos, HUIT SSIIC 2026
>
> **Việc bạn làm:** đọc 100 tin kêu cứu **tổng hợp** (không phải của người thật) và cho biết mức khẩn, xã, tin trùng. Trang tự ghi
> thời gian từng tin. Một số tin mô tả lũ lụt và người gặp nạn; thấy nặng nề thì dừng.
>
> **Chúng tôi giữ gì:** câu trả lời và thời gian của bạn dưới mã bí danh `NG-__`. Tên bạn chỉ có trên tờ giấy này, do trưởng nhóm
> giữ, không đưa vào kho mã hay báo cáo.
>
> **Dùng để làm gì:** so người với máy trong báo cáo, bài thuyết trình và kho mã của cuộc thi. Không dùng để đánh giá bạn.
>
> **Quyền của bạn:** dừng bất cứ lúc nào, không cần nói lý do. Muốn rút phiếu thì báo trước ngày `____/____/2027`; chúng tôi xóa tệp.
> Sau ngày đó phiếu (chỉ có mã bí danh) được công bố cùng kho mã và không rút lại được.
>
> Tôi đã đọc, đã được giải đáp và đồng ý tham gia.
>
> Mã bí danh: `NG-____`  Ngày: `____/____/2026`  Họ tên và chữ ký: `____________________`
