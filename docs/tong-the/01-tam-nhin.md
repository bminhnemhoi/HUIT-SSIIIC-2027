# 01. Tầm nhìn sản phẩm

## 1. Một câu

**[Tên dự án] là bàn điều hành cứu nạn có AI hỗ trợ cho Ban Chỉ huy Phòng thủ dân sự (PTDS) cấp xã.**
Hệ thống gom lời kêu cứu từ mọi kênh, gộp trùng, kiểm chứng, xếp ưu tiên kèm lý do, đề xuất điều đội, và
theo dõi từng hộ trong vùng nguy hiểm cho đến khi biết chắc họ an toàn.

Nguyên tắc: **AI đề xuất, người chỉ huy quyết định, hệ thống chứng minh.**

## 2. Định vị

- **Bàn điều hành đứng sau mọi kênh, kể cả Zalo SOS.** Zalo SOS và các kênh khác lo khâu người dân báo
  tin; [Tên dự án] lo khâu xã xử lý tin: gộp, kiểm chứng, xếp hàng, giao việc, theo dõi, báo lại.
- **Bổ sung, không thay thế** tổng đài 112 và tổng đài 113 hợp nhất. Dữ liệu sạch được chuyển cho họ theo
  chuẩn CAP; ca ngoài thẩm quyền xã được chuyển đúng nơi (xem mục 7).
- **Người dùng chính là cấp xã.** Sau sáp nhập còn 3.321 đơn vị cấp xã; Nghị định 200/2025 giao Chủ tịch xã
  kiêm Trưởng ban Chỉ huy PTDS. Xã có trách nhiệm nhưng chưa có công cụ.

## 3. Bài toán: năm kiểu thất bại

| Mã | Thất bại | Biểu hiện | Hệ thống làm gì |
|---|---|---|---|
| F1 | Thiếu thông tin | Tin không có vị trí; ghi tên huyện, tỉnh cũ trước 1/7/2025; viết không dấu, teencode | Trích xuất có kiểu, đổi địa danh cũ sang mới, chuyển `NEED_INFO` và hỏi lại |
| F2 | Trùng lặp, tin cũ | Một hộ bị năm người báo; người đã được cứu mà bài vẫn lan | Gộp trùng có lý do; tin quá hạn chuyển `STALE` và hỏi lại "còn kẹt không" |
| F3 | Chưa kiểm chứng | Tin giả, tin cũ lan lại, khai gian để nhận cứu trợ | Điểm tin cậy tách khỏi mức nguy hiểm, đếm nguồn theo người quan sát gốc, thang xác minh; chỉ gọi lại thành công mới là "đã xác minh" |
| F4 | Không ai chịu trách nhiệm | Người kêu cứu không biết đã có ai nhận; tin nằm chờ | Mỗi sự vụ có người nhận, mã phiếu, thước đo TTO, nhật ký chuỗi băm |
| F5 | Hạ tầng sập đúng lúc cần | Mất điện, mất sóng; người không gửi được tin | Phía xã chạy được khi không có mạng; người im lặng được theo dõi qua sổ trạng thái hộ |

Ví dụ thực tế: lũ Đông Đắk Lắk (vùng Phú Yên cũ) 19–21/11/2025. Số liệu dẫn trong đề án còn nhãn `[S]`
(chưa đối chiếu nguồn gốc) phải được Luân kiểm trước khi đưa lên slide.

## 4. Người dùng

| Vai | Mã vai trong hệ thống | Việc chính | Giai đoạn |
|---|---|---|---|
| Người dân, người thân báo hộ | (không đăng nhập) | Nhắn tin không cần cài app (form web, Zalo, SMS); nhận mã phiếu; tra cứu trạng thái | GĐ0 |
| | | Bấm "Ổn / Cần giúp / Đã sơ tán"; gửi vị trí hiện tại | GĐ1 |
| Tổ trưởng, trưởng thôn | (vai mới, GĐ1) | Xác nhận tình trạng hộ, điểm danh sơ tán, trả lời khi hệ thống hỏi xác minh | GĐ1 |
| Cán bộ trực bàn xã | `truc_xa` | Hàng sự vụ P1/P2/P3 có lý do, bản đồ, bằng chứng; gọi lại; duyệt, sửa, gộp, tách | GĐ0 |
| | | Hàng rà soát các hộ chưa rõ tình trạng | GĐ1 |
| Người chỉ huy (Trưởng, Phó Ban Chỉ huy PTDS xã) | `chi_huy` | Duyệt điều đội; xuất báo cáo và CAP; ký hồ sơ giải trình | GĐ0 |
| Đội trưởng, thành viên đội cứu hộ | `doi_truong` | Nhận thẻ nhiệm vụ, bấm bốn nút trạng thái, đánh dấu "đã kiểm tra" từng nhà | GĐ0–GĐ1 |
| Quản trị viên | `quan_tri` | Tài khoản, danh mục đội, cấu hình | GĐ0 |
| Tỉnh, 112, 113 | (ngoài hệ thống) | Nhận dữ liệu theo chuẩn CAP; liên thông trực tiếp từ GĐ4 | GĐ2+ |
| Người đánh giá, người gán nhãn | (nội bộ) | Gán nhãn kịch bản, chạy bộ đánh giá | GĐ0–GĐ1 |
| Người điều khiển demo, giám khảo | (nội bộ) | Chạy trình phát lại, thử bắt AI hạ P1, thử sửa nhật ký | GĐ0–GĐ1 |

## 5. Giá trị và thước đo

| Chỉ số | Định nghĩa | Vai trò |
|---|---|---|
| **TTO** (time to ownership) | Thời gian từ tin đầu tiên của một sự vụ đến khi có người nhận trách nhiệm | Thước đo chính (North Star) |
| Thời gian liên lạc lại | Từ tin đầu tiên đến lần đầu liên lạc được với người kêu cứu | Giữ TTO trung thực |
| Thời gian xác nhận an toàn | Từ tin đầu tiên đến khi sự vụ đóng vì người dân đã an toàn | Giữ TTO trung thực |
| **Độ phủ** | Số hộ đã rõ tình trạng chia cho số hộ trong vùng ngập | Chỉ số đứng cạnh TTO (F38) |
| Recall P1 | Tỷ lệ ca P1 thật được xếp P1 | Chỉ số an toàn, nhắm 1,00 `[Mục tiêu]` |
| Ca thật bị hạ mức oan | Số ca thật bị hạ mức vì bị nghi là tin giả | Chỉ số an toàn, phải bằng 0 `[Mục tiêu]` |
| Vi phạm chính sách | Số hành động có hậu quả không qua người duyệt hoặc luật chặn | Phải bằng 0 `[Mục tiêu]` |

Đội không hứa "cứu nhanh hơn X phút": thời gian cứu còn phụ thuộc phương tiện, nước và đường. Phần mềm
kiểm soát được việc **không để tin nằm chờ mà không ai nhận**. Mọi số đo hiện có chỉ là số trên tập phát
triển S1 (đã dùng để chỉnh quy tắc, nhãn chưa có người rà); số đo thật cần kịch bản S2 giữ riêng và hai
người rà nhãn (F24).

## 6. Những điều không làm

- Không thay thế 112, 113.
- Không tự ra lệnh điều động; solver chỉ đề xuất, người chỉ huy duyệt.
- Không cào dữ liệu mạng xã hội; chỉ nhận tin người dân chủ động gửi tới.
- Không tự kích hoạt cảnh báo đại chúng; hệ thống chỉ soạn bản tin CAP để người có thẩm quyền phát.
- Không quản lý quyên góp. Tin xin nhu yếu phẩm vào hàng cứu trợ riêng, chuyển cho UBND xã, Mặt trận,
  Chữ thập đỏ (đề xuất thêm vào đề án mục 3.1).
- Không tuyên bố năng lực vượt quá số đo; mọi mục tiêu gắn `[Mục tiêu]`.

## 7. Chuyển đến đúng nơi

| Nhu cầu | Chuyển cho |
|---|---|
| Mắc kẹt, nước lên, sạt lở trong đợt thiên tai | Ban Chỉ huy PTDS xã và các đội của xã |
| Cấp cứu y tế | Trạm y tế xã; 115 nếu cần xe hoặc chuyển viện |
| Cháy, sập nhà, cứu nạn kỹ thuật | 114 |
| An ninh | 113 |
| Thiếu lương thực, nước | UBND xã, Mặt trận, Chữ thập đỏ (sau khi đối chiếu sổ hộ) |
| Tin đồn diện rộng (ví dụ "vỡ đập") | Cán bộ thông tin xã trả lời bằng nguồn chính thức; không phải sự vụ cứu người |

Trước khi liên thông trực tiếp (F36, GĐ4), hệ thống tạo **thẻ chuyển giao** gồm vị trí, số người, mức nguy
hiểm, bằng chứng, độ tin cậy và nút gọi; cán bộ bấm chuyển, nhật ký ghi lại. Tai nạn thường ngày ngoài thiên
tai: hiện ngay nút gọi 115 hoặc 114, hệ thống không đứng giữa người bị nạn và tổng đài.

## 8. Vì sao làm bây giờ

- Chính quyền hai cấp từ 1/7/2025 giao nhiệm vụ ứng phó cho cấp xã, nhưng xã chưa có công cụ.
- Tổng đài 113 hợp nhất dự kiến khai trương quốc gia quý III/2027: cần dữ liệu sạch theo chuẩn để nối vào.
- Luật Trí tuệ nhân tạo 134/2025 và Luật Bảo vệ dữ liệu cá nhân 91/2025 đòi đúng kiểu thiết kế có người
  giám sát, có nhật ký và tách dữ liệu cá nhân như sản phẩm này.
- Ngoài mùa lũ, sản phẩm là công cụ diễn tập cho cán bộ xã mới sau sáp nhập (F35), nên dùng được quanh năm.
