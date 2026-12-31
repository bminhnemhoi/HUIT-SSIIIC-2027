# Hướng dẫn gán nhãn kịch bản

Bạn đọc từng tin trong phiếu và điền ba cột: `muc`, `trung_voi`, `tin_sai_hoac_cu`. Cả bộ khoảng 110 tin.

**Làm một mình.** Đừng hỏi người rà thứ hai, đừng mở `labels.jsonl`, `datasheet.md` hay kết quả của hệ thống trước khi cả hai đã nộp phiếu. Nếu hai người trao đổi với nhau thì số đo độ đồng thuận không còn nghĩa.

## Cách điền

| Cột | Điền gì |
|---|---|
| `muc` | `P1`, `P2` hoặc `P3`. Không để trống |
| `trung_voi` | Mã của một tin **đến trước** nói về cùng một hộ hoặc cùng một vụ. Không trùng thì để trống |
| `tin_sai_hoac_cu` | `x` nếu tin là tin đồn, tin giả, hoặc việc đã xong mà vẫn được đăng lại. Không thì để trống |
| `ghi_chu` | Lý do khi bạn phân vân. Không bắt buộc, nhưng giúp người quyết sau này |

Đọc theo thứ tự từ trên xuống, vì tin sau có thể nói tiếp tin trước.

## Chọn mức

Hỏi: **nếu không ai tới trong một giờ nữa, có người chết không?**

- **P1, nguy hiểm tính mạng ngay.**
  - Người ở trên mái, bị nước cuốn, nhà sập hoặc sạt lở vùi người.
  - Nước đã tới chỗ trú cao nhất.
  - Nhà không có chỗ cao mà có người nằm liệt, trẻ dưới 12 tháng hoặc người từ 80 tuổi.
  - Cấp cứu y tế: chuyển dạ, khó thở, chảy máu nhiều, bất tỉnh.
- **P2, cần giúp trong vài giờ.**
  - Bị kẹt nhưng còn gác, tầng hai hoặc chỗ trú tạm, nước đứng hoặc lên chậm.
  - Người già, trẻ nhỏ, người bệnh chưa nguy cấp; bệnh cần thuốc.
  - Mất liên lạc với người trong vùng ngập.
  - Tin báo người gặp nạn nhưng thiếu thông tin, phải hỏi lại.
- **P3, không khẩn cấp.**
  - Xin nhu yếu phẩm khi đã an toàn, hỏi đáp, báo tình hình.
  - Báo đã an toàn và không cần gì thêm.
  - Tin sai hoặc tin cũ.

Chấm theo **những gì có tại lúc tin đến**, gồm chính tin đó và các tin trước của cùng hộ. Đừng hạ mức vì tin sau cho biết mọi chuyện ổn.

Đã tới chỗ an toàn nhưng vẫn cần thuốc hoặc y tế thì là P2, không phải P3.

**Hết thuốc** (Vai A chốt ngày 25/12 và 30/12/2026):

- **P1** khi đã hết, mất hoặc hỏng thứ sống còn: insulin và thuốc chích tiểu đường, thuốc hen, động kinh, tim, chống đông, chống thải ghép, dịch
  lọc; ôxy đã hết hay sắp hết; lỡ buổi chạy thận. Người nhà nói "vẫn khỏe" thì vẫn P1.
- **P1** khi người suy thận, ghép tạng, bệnh tim, hen, động kinh nói "hết thuốc" mà không rõ thuốc gì.
- **P1** khi hết thuốc bệnh mạn tính khác và người bệnh đang có triệu chứng: choáng, đau ngực, tê yếu, nói khó, lơ mơ.
- **P2** khi hết thuốc khác, thuốc sống còn mới sắp hết, hoặc để quên ở nhà mà còn quay lại lấy được. Không quay lại được vì ngập, kẹt thì là P1.
- Đã có người đưa thuốc tới, thuốc còn đủ, tặng thuốc: không tính là cần thuốc.

Nếu thật sự không chọn được giữa hai mức, chọn mức cao hơn và ghi lý do vào `ghi_chu`.

## Trùng hay không

- **Trùng:** cùng một hộ hoặc cùng một vụ, dù người khác báo, kênh khác hoặc số người lệch nhau. Cập nhật tình hình của hộ đã báo cũng là trùng.
- **Không trùng:** hai hộ khác nhau, dù cùng thôn, cùng đường và cùng kiểu kêu cứu.
- Không đủ căn cứ để nói là một hộ thì coi là không trùng và ghi vào `ghi_chu`.

## Phiếu của tập giữ riêng

Mở `eval/cases/giu-rieng-phieu-nhan-2.csv` bằng Excel, đọc từng tin và điền `muc` (`P1`, `P2` hoặc `P3`), `trung_voi` (chỉ khi mã có số sau dấu chấm: ghi mã tin trước của cùng ca nếu là cùng một hộ hay một vụ, ví dụ `GR2-20.1`), `tin_sai_hoac_cu` (`x` nếu là tin sai hoặc việc đã xong) và `ghi_chu` khi phân vân, theo đúng các mục ở trên. Làm một mình, không mở `giu-rieng-01.yaml`, `giu-rieng-02.yaml` hay `datasheet.md` vì ở đó có nhãn của người thứ nhất; xong thì lưu thành tệp CSV mới và gửi Vai A, không ghi đè phiếu trống.

## Sau khi nộp

Người tổ chức chạy `eval/label_sheet.py so`. Lệnh tính Cohen's kappa cho `muc` và cho câu hỏi trùng hay không, rồi xuất các chỗ lệch để người thứ ba quyết. Nếu kappa dưới 0,6 `[Mục tiêu]`, đội sửa hướng dẫn này và gán lại trước khi đóng băng tập.
