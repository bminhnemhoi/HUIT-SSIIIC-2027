# Mẫu văn bản đồng ý ghi âm cho Kairos (F20)

> **BẢN NHÁP, CHƯA DÙNG ĐỂ KÝ.** Claude Code soạn ngày 30/12/2026 cho T035. Vai A phải duyệt, điền hạn lưu (T047) và điền người
> liên hệ trước khi đưa cho người đọc. Đây không phải tư vấn pháp lý. Tệp này chỉ là mẫu trống: không ghi tên, chữ ký hay
> số liên lạc vào đây.

## 1. Phần đưa cho người đọc

**Bạn được mời làm gì.** Đọc thành tiếng một hoặc vài lời cầu cứu **do đội viết ra, không có thật**, mỗi đoạn khoảng 20 đến 40 giây.
Bạn đọc đúng chữ trong kịch bản, không kể chuyện của mình, không nói tên, số điện thoại hay địa chỉ thật.

**Ghi âm để làm gì.** Đội Kairos dùng đoạn ghi âm để:

1. đo mức sai của phần chuyển giọng nói thành chữ theo giọng Bắc, Trung, Nam;
2. phát trong buổi trình diễn tại cuộc thi HUIT SSIIC 2026, nếu bạn chọn đồng ý ở mục 2.

Đội không dùng đoạn ghi âm để nhận ra bạn là ai, không dùng để tạo giọng giả hay huấn luyện mô hình, không bán và không gửi lên dịch vụ nhận dạng
trên mạng. Muốn dùng cho việc khác, đội phải hỏi lại bạn.

**Ai nghe được.** Thành viên đội làm phần giọng nói. Người dự buổi trình diễn chỉ nghe được khi bạn đồng ý ở mục 2. Giọng nói
có thể khiến người quen nhận ra bạn, kể cả khi không có tên.

**Có gì được công khai.** Kho mã công khai có: mã người đọc (ví dụ `T03`), vùng giọng, chữ bạn đã đọc, thời lượng, loại tiếng
nền, mã kiểm tra tệp và mã bản đồng ý. Phần chữ và mã này còn trong lịch sử kho mã kể cả khi bạn rút đồng ý sau đó. Tệp âm
thanh, tên và chữ ký không có trong kho mã.

**Giữ bao lâu.** Đến hết ngày `[Vai A điền sau khi quyết T047]`, rồi xóa tệp gốc, tệp đã trộn tiếng nền và các bản sao.

**Quyền của bạn.** Bạn được từ chối, dừng giữa chừng hoặc rút đồng ý bất cứ lúc nào, không cần nêu lý do. Không đồng ý
thì không ảnh hưởng gì tới học tập, công việc hay quan hệ với đội. Lời cầu cứu kể chuyện lũ lụt, thấy nặng nề thì cứ dừng. Muốn rút, báo cho
`[Vai A điền người liên hệ và cách liên hệ trên bản in]` và đọc mã bản đồng ý. Đội xóa âm thanh của bạn và thôi dùng nó cho các lần đo sau.
Số đo tổng hợp đã công bố trước đó không tách riêng được phần của bạn nên có thể vẫn còn.

**Ai được tham gia.** Người đủ 18 tuổi, tự nguyện. `[Vai A quyết nếu muốn mời người dưới 18 tuổi; bản này không áp dụng cho họ.]`

## 2. Phần ký

Chỉ ký trên bản in hoặc bản giữ ngoài kho mã.

| Mục | Người đọc điền |
|---|---|
| Mã bản đồng ý | `DY-2026-___` hoặc `DY-2027-___` (đội cấp) |
| Mã người đọc | `___` (đội cấp) |
| Vùng giọng | Bắc / Trung / Nam |
| Tôi đủ 18 tuổi, đã đọc mục 1 và được hỏi lại những chỗ chưa rõ | Có / Không |
| Đồng ý ghi âm và dùng để đo nhận dạng giọng nói | Có / Không |
| Đồng ý công khai chữ tôi đã đọc, kèm mã người đọc và vùng giọng | Có / Không |
| Đồng ý phát đoạn ghi âm trong buổi trình diễn của cuộc thi | Có / Không |
| Họ tên, chữ ký, ngày ký | |
| Người của đội nhận bản ký, ngày nhận | |

Mỗi dòng "Đồng ý" là một lựa chọn riêng, không đánh dấu sẵn. Nếu không đồng ý công khai chữ đã đọc thì đoạn đó không vào tập đánh giá,
vì bảng khai có bản chép.

## 3. Quy trình giữ bản ký

1. Vai A cấp mã bản đồng ý và mã người đọc **sau khi** nhận bản ký. Không cấp trước, không điền mã giữ chỗ vào bảng khai.
2. Bản ký và bảng nối mã với tên do Vai A giữ ngoài kho mã, ở nơi chỉ Vai A mở được, tách khỏi thư mục âm thanh.
3. Âm thanh nằm trong thư mục mà biến `CUUNAN_ASR_EVAL_DIR` trỏ tới, ngoài kho mã, không đặt trong thư mục đồng bộ công khai. Tên tệp chỉ
   có mã đoạn.
4. Đoạn chỉ vào `clips` của `manifest.yaml` khi có `consent_ref` khớp bản ký. Bộ tính loại và đếm mọi đoạn thiếu mã này.
5. Trước khi phát một đoạn trong buổi trình diễn, Vai A đối chiếu dòng "phát đoạn ghi âm" của đúng bản ký.

## 4. Khi có người rút đồng ý hoặc hết hạn lưu

1. Vai A tra mã người đọc, lập danh sách mọi đoạn của mã đó.
2. Xóa tệp gốc, tệp đã trộn, bản sao và bản dự phòng; xóa bản phiên âm lưu đệm của các đoạn đó trên máy demo.
3. Bỏ các dòng tương ứng khỏi `clips`, đóng băng lại bảng khai. Số đo cũ giữ nguyên ngày chạy và N, không sửa lùi.
4. Nếu đoạn đã được tải lên bàn trực, quản trị (`quan_tri`) xóa âm thanh trong kho có lý do (AC-F20-21).
5. Ghi ngày xóa và mã bản đồng ý vào sổ của Vai A. Lịch sử Git vẫn còn chữ và mã đã công khai; người đọc cần được nói trước điều này.

## 5. Chỗ Vai A cần quyết trước khi dùng

- Người liên hệ, nơi giữ bản giấy, và có mời người dưới 18 tuổi không.
- Ba thời hạn đề xuất, chưa ai duyệt: xóa âm thanh trong 7 ngày sau Chung kết nếu người đọc không cho giữ lâu hơn; làm xong yêu cầu rút trong
  3 ngày; giữ bản ký 12 tháng sau khi âm thanh bị xóa.
- Căn cứ luật: theo mục lục của Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, sự đồng ý ở Điều 9, rút lại đồng ý ở Điều 10. Người soạn **chưa đọc
  được nguyên văn** hai điều này. Cũng cần xem Điều 4 Nghị định 356/2025/NĐ-CP có xếp bản ghi giọng nói vào dữ liệu nhạy cảm không; nếu có
  thì mẫu phải nói rõ.
- `DE-AN-SAN-PHAM.md` dòng D2 ghi "đồng ý cho phép công bố"; mẫu này chọn hẹp hơn: tệp âm thanh không bao giờ được đăng công khai.
