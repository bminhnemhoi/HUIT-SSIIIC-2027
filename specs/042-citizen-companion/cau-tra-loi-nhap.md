# F42: tám câu trả lời, bản nháp chờ duyệt

**Ngày**: 2026-12-24 | **Trạng thái**: NHÁP, chưa ai duyệt, chưa có trong mã | **Người soạn**: Claude, theo yêu cầu của Vai A

Người dân đã có mã phiếu hỏi một trong tám việc dưới đây thì nhận đúng câu đã duyệt, không sửa chữ, không qua mô hình ngôn ngữ. Câu
có dấu hiệu nguy hiểm tính mạng luôn được xử lý như tin kêu cứu trước, không gửi câu hướng dẫn. Câu không khớp thì vào hàng "Cần
người xem". Tính năng mặc định tắt.

| # | Người dân hỏi | Câu trả lời (sau "Mã {ticket}: ") | Nguồn |
|---|---|---|---|
| 1 | Nước sắp vào nhà, có phải ngắt điện không? | nước sắp vào nhà thì ngắt cầu dao, khóa ga. Tay ướt hay đứng trong nước thì đừng chạm đồ điện. | N1, N4 |
| 2 | Có đi qua chỗ nước chảy được không? | không lội, không chạy xe qua suối, ngầm tràn, đường ngập sâu hay chỗ nước chảy xiết. | N1, N2 |
| 3 | Dấu hiệu nào là sắp sạt lở? | thấy đất nứt, cây nghiêng, suối đục hoặc nghe tiếng lạ thì rời xa sườn dốc ngay, báo người xung quanh. | N1, N2, N3 |
| 4 | Khi nào nên đi sơ tán? | xã yêu cầu sơ tán thì đi ngay. Nhà ở chỗ trũng, ven suối, chân dốc nên đi sớm, trước khi nước lên. | N1, N5 |
| 5 | Đi sơ tán mang theo gì? | mang giấy tờ, thuốc đang dùng, nước uống, đồ ăn, đèn pin, điện thoại và sạc dự phòng. | N1, N2, N3 |
| 6 | Nước này có uống được không? | không uống nước lũ. Nước giếng, nước mưa phải để trong, đun sôi ít nhất 3 phút mới uống. | N3, N6 |
| 7 | Khi nào về nhà được? | chỉ về khi xã báo đã an toàn. Kiểm tra hệ thống điện trước khi bật, không chạm ổ cắm ướt. | N3 |
| 8 | Hỏi về thuốc, vết thương, bệnh | tin tự động không trả lời được về thuốc và bệnh. Hãy gọi 115; không được thì gọi 112. | không khuyên về y tế, chỉ chuyển số |

Bản SMS là cùng câu bỏ dấu, thêm "Tin tu dong. Khan cap goi 112."; câu dài nhất 145 ký tự với mã phiếu 7 ký tự, dưới mức 160.

## Nguồn (mở đọc ngày 24/12/2026)

- **N1**: Cục Quản lý đê điều và Phòng, chống thiên tai, theo [VOH, 28/09/2025](https://voh.com.vn/xa-hoi/nhung-dieu-can-lam-de-an-toan-truoc-bao-lu-sat-lo-dat-623431.html): ngắt điện, khóa van ga trước khi nước dâng; không đi qua ngầm tràn, cầu cống, đường ngập sâu hay nước chảy xiết; dấu hiệu sạt lở; nơi có nguy cơ cần sơ tán sớm.
- **N2**: cùng cơ quan, theo [Báo Quốc tế, 30/09/2025](https://baoquocte.vn/ky-nang-quan-trong-de-dam-bao-an-toan-truoc-thien-tai-lu-quet-va-sat-lo-dat-329420.html): vết nứt, cây nghiêng, âm thanh lạ; không lội qua sông, suối, ngầm, tràn; đồ cần chuẩn bị.
- **N3**: [UNICEF Việt Nam](https://www.unicef.org/vietnam/vi/an-toan-lu-quet-sat-lo-dat) (trang không ghi ngày): nước suối đổi đục, tiếng động bất thường; đun sôi ít nhất ba phút; chỉ về khi chính quyền báo an toàn; không chạm ổ cắm ướt; mang giấy tờ tùy thân.
- **N4**: Tổng công ty Điện lực TP.HCM, theo [Sài Gòn Giải Phóng, 12/09/2024](https://www.sggp.org.vn/khuyen-cao-de-phong-tai-nan-dien-trong-mua-mua-bao-post758524.html): ngắt cầu dao khi nhà ngập hay ướt sàn. Câu này không nói tới lúc đang đứng trong nước; phần đó là lời nhắc của người soạn.
- **N5**: cùng cơ quan với N1, theo [Báo Lào Cai, 21/07/2025](https://baolaocai.vn/11-huong-dan-ky-nang-ung-pho-voi-bao-so-3-va-mua-lu-sau-bao-post649306.html): chủ động sơ tán khi cần hoặc theo yêu cầu của chính quyền.
- **N6**: Cục Phòng bệnh, Bộ Y tế, theo [VnEconomy, 16/10/2025](https://vneconomy.vn/cuc-phong-benh-bo-y-te-huong-dan-nguoi-dan-cac-bien-phap-lam-sach-nuoc-de-su-dung-sau-mua-lu.htm): nước đã khử trùng vẫn phải đun sôi mới uống. Các nguồn ghi thời gian đun khác nhau (1, 3, 5 phút); bản nháp lấy 3 phút của UNICEF.

Các nguồn cơ quan nhà nước ở đây đọc qua báo, chưa đối chiếu văn bản gốc.

## Cố ý không đưa vào

- **Khi nào leo lên mái**: chưa tìm thấy hướng dẫn chính thức trong các nguồn trên, và tin nói nước tới mái đang được đọc là nguy hiểm tính mạng.
- **Liều Cloramin B, Aquatabs**: các nguồn không thống nhất.
- **Sơ cứu**: không có người có chuyên môn y tế duyệt.
