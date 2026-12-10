# Nghiên cứu (Phase 0): F29 — Ứng dụng hiện trường ngoại tuyến

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-11

Mỗi mục: quyết định, lý do, phương án bị loại. Không mục nào còn "cần làm rõ"; câu hỏi chờ người khác trả lời ở cuối, mỗi câu
có giả định mặc định để làm tiếp.

## R-01 Ứng dụng web cài được là đường chính

- **Quyết định**: ứng dụng web cài được (tệp kê khai và tiến trình chạy nền tự viết theo hướng dẫn ứng dụng web cài được của
  Next.js), phục vụ ở tuyến `/hien-truong` với phạm vi riêng, tách khỏi màn bàn trực. Ứng dụng nhỏ trong ứng dụng nhắn tin là
  bộ nối thay thế cùng hợp đồng thao tác (R-05), làm sau khi F30 có tài khoản chính thức.
- **Lý do**: đội tình nguyện dùng điện thoại của mình, không qua cửa hàng ứng dụng của cơ quan; ứng dụng web cài được mở lạnh
  được khi mất mạng nếu tiến trình nền đã lưu sẵn vỏ ứng dụng; không phụ thuộc nhà cung cấp duyệt; cùng mã TypeScript với `web/`.
- **Loại**: ứng dụng di động gốc (phải phát hành qua cửa hàng, hai nền tảng, tốn công); chỉ dùng ứng dụng nhỏ trong ứng dụng nhắn
  tin (phụ thuộc tài khoản chính thức và duyệt; khả năng lưu khi mất mạng hạn chế hơn); thư viện tạo tiến trình nền tự động (thêm
  phụ thuộc, khó kiểm soát cách lưu; phần cần thiết chỉ vài chục dòng).

## R-02 Lưu trên máy và mở lạnh khi mất mạng

- **Quyết định**: tiến trình nền lưu vỏ ứng dụng (HTML, JS, CSS, phông, biểu tượng) theo phiên bản; dữ liệu nhiệm vụ và hàng thao
  tác lưu trong IndexedDB của trình duyệt. Thẻ được tải trước mỗi khi có mạng (`GET /api/field/cards`), nên khi mất mạng ứng dụng
  luôn có bản mới nhất đã thấy. Đồng bộ chạy khi ứng dụng mở và có mạng, cộng đồng bộ nền ở trình duyệt hỗ trợ.
- **Lý do**: IndexedDB giữ được dữ liệu qua khởi động lại; vỏ ứng dụng lưu sẵn cho phép mở lạnh (AC-F29-24). Đồng bộ nền không có
  trên mọi trình duyệt, nên không dựa vào nó: ứng dụng tự gửi khi được mở lại.
- **Loại**: lưu trong bộ nhớ tạm của trang (mất khi đóng); lưu khóa-giá trị đơn giản của trình duyệt (dung lượng nhỏ, đồng bộ chặn
  luồng giao diện).
- **Vị trí tệp**: Next.js chỉ nhận `manifest.ts` ở gốc `app/`, và tệp đó gắn vào mọi trang, kể cả bàn trực. Vì vậy tệp kê khai
  của F29 là tệp tĩnh `web/public/hien-truong/manifest.webmanifest`, chỉ gắn qua `metadata.manifest` trong layout của
  `/hien-truong`. Tiến trình nền đặt ở `web/public/sw-hien-truong.js` và đăng ký với phạm vi `/hien-truong` (không có gạch chéo
  cuối, vì Next.js chuyển `/hien-truong/` về `/hien-truong`).
- **Phép thử T002**: dựng tệp kê khai, tiến trình nền, mở lạnh khi tắt mạng trên trình duyệt di động mô phỏng; ghi kết quả và cấu
  hình vào mục này trước khi làm Phase 3.

## R-03 Mỗi thao tác ghi nhận đúng một lần

- **Quyết định**: máy sinh mã thao tác (định dạng có thứ tự thời gian) và số thứ tự tăng dần của máy ngay lúc bấm. Máy chủ giữ bảng
  "mã thao tác đã thấy" kèm kết quả; lần gửi lại trả đúng kết quả cũ, không áp lần hai. Lô thao tác của một máy được áp theo số thứ
  tự của máy.
- **Lý do**: mạng rớt giữa lúc gửi là chuyện thường; chỉ khóa do máy sinh mới chống được việc gửi lại sau khi máy không nhận được
  xác nhận (AC-F29-07). Số thứ tự của máy giữ đúng thứ tự đội bấm kể cả khi đồng hồ máy sai.
- **Loại**: chống trùng theo nội dung (hai lần bấm thật cùng nội dung bị gộp sai); dựa vào giờ máy để sắp (đồng hồ có thể sai).

## R-04 Hai mốc giờ và độ lệch đồng hồ

- **Quyết định**: mỗi lần đồng bộ, máy gửi kèm giờ máy hiện tại; máy chủ tính độ lệch = giờ máy chủ − giờ máy (bỏ qua nửa thời gian
  khứ hồi). Giờ bấm hiệu chỉnh = giờ bấm theo máy + độ lệch. Độ lệch quá 12 giờ hoặc giờ máy chạy lùi giữa hai lần đồng bộ thì gắn
  cờ "đồng hồ máy không tin được" và dùng giờ máy chủ nhận cho chỉ số.
- **Lý do**: chỉ số thời gian tiếp cận cần giờ đội thực sự bấm, không phải giờ có sóng (AC-F29-08). Sai số vài giây không ảnh hưởng
  chỉ số tính theo phút.
- **Loại**: buộc đồng bộ giờ máy trước khi dùng (không làm được khi mất mạng).

## R-05 Bảng phân loại thao tác khi đồng bộ

| Thao tác hợp lệ với trạng thái hiện tại? | Đội gửi còn được giao? | Kết quả đã có trùng với thao tác? | Phân loại |
|---|---|---|---|
| Có | Có | — | Áp (đi qua hàm chuyển trạng thái trung tâm) |
| Không | Có hoặc không | Có (ví dụ sự vụ đã `RESOLVED`, thao tác là "Đã đưa ra an toàn") | Trùng kết quả: ghi làm bằng chứng |
| Không | Không | Không | Xung đột: vào hàng cho người |
| Không | Có | Không (ví dụ "Nhận" khi sự vụ đã bị hủy giao) | Xung đột |
| — | Máy đã thu hồi hoặc người bấm không có quyền tại giờ bấm | — | Bị từ chối, ghi dòng an ninh |
| — | Đội gửi chưa từng được giao sự vụ đó | — | Bị từ chối, ghi dòng an ninh |

- Khi một thao tác của sự vụ thành xung đột, các thao tác sau của **cùng sự vụ** trong cùng lô dừng lại, đi kèm mục xung đột đó
  (không áp vượt bước). Thao tác của sự vụ khác vẫn áp bình thường.
- "Áp" khi xử lý xung đột gọi lại hàm chuyển trạng thái trung tâm với trạng thái **lúc xử lý**; bị từ chối nếu không còn hợp lệ.
- **Lý do**: đúng quy tắc của đề án mục 4.4 ("hệ thống không tự chọn bên thắng"); phân biệt "trùng kết quả" để không làm phiền cán
  bộ trực bằng những mục không có gì để quyết.
- **Loại**: lấy thao tác mới nhất thắng (có thể đóng sai sự vụ còn người); cơ chế tự hợp nhất dữ liệu (tự chọn bên thắng, trái
  nguyên tắc ở `docs/tong-the/04-ha-tang.md`).

## R-06 Danh tính máy và chữ ký thao tác

- **Quyết định**: mỗi máy tạo một cặp khóa không xuất được bằng API mật mã của trình duyệt khi đăng ký; khóa công khai được người
  chỉ huy hoặc quản trị gắn với đội và thành viên (`FieldDevice`). Mỗi thao tác được máy ký (mã thao tác, sự vụ, loại, giờ bấm, số
  thứ tự). Máy chủ kiểm chữ ký và kiểm quyền **tại giờ bấm**. Thu hồi máy làm mọi chữ ký sau đó bị từ chối.
- **Lý do**: thao tác có thể tới máy chủ sau nhiều giờ, khi phiên đăng nhập đã hết hạn; chữ ký chứng minh ai bấm và lúc nào, độc lập
  với phiên. Thu hồi khi mất máy chặn được người nhặt máy (AC-F29-19).
- **Loại**: chỉ dùng phiên đăng nhập (hết hạn khi mất mạng lâu, hoặc phải để phiên dài, rủi ro khi mất máy).

## R-07 Vệt vị trí và giới hạn của trình duyệt

- **Quyết định**: dùng API vị trí của trình duyệt theo dõi liên tục khi ứng dụng đang mở và đội có nhiệm vụ đang tới hoặc đã tới;
  lấy mẫu mỗi 2 phút hoặc khi di chuyển quá 100 m; gửi gom. Cảnh báo im lặng dựa trên mốc cuối nghe được từ đội (vị trí hoặc thao
  tác hoặc SMS).
- **Giới hạn trung thực**: ứng dụng web không ghi vị trí khi màn hình tắt hoặc ứng dụng bị đưa xuống nền trên nhiều máy. Vì vậy vệt
  có thể đứt, và cảnh báo im lặng có thể xuất hiện khi đội vẫn ổn. Đây là chủ ý: cảnh báo chỉ nhắc gọi, không đổi gì (AC-F29-03).
  Hướng dẫn cho đội ghi rõ "để màn hình sáng khi di chuyển" nếu muốn vệt liền.
- **Loại**: ứng dụng gốc để ghi vị trí nền (R-01 đã loại); không có vệt, chỉ dựa thao tác (mất thông tin vị trí cuối, rất cần khi
  đội gặp nạn).

## R-08 Ảnh: nén trên máy, gửi sau thao tác

- **Quyết định**: chụp bằng ô chọn tệp có gợi ý máy ảnh; nén trên máy về cạnh dài 1.600 điểm ảnh, chất lượng 0,8, bỏ toàn bộ siêu dữ
  liệu gốc của tệp; giờ và tọa độ do ứng dụng ghi riêng (từ R-07 và R-04). Hàng gửi ưu tiên thao tác trạng thái trước, ảnh sau theo
  thứ tự chụp; mỗi ảnh có mã riêng như thao tác.
- **Lý do**: băng thông vùng lũ yếu; thao tác trạng thái quan trọng hơn ảnh (AC-F29-16); siêu dữ liệu gốc của tệp có thể chứa thông
  tin máy không cần thiết.
- **Loại**: gửi ảnh gốc (nặng, chậm); gửi ảnh qua kênh nhắn tin (không gắn được vào sự vụ có kiểm soát).

## R-09 SMS trạng thái

- **Quyết định**: cú pháp `TT <mã phiếu> <số nút> [ghi chú]`, không phân biệt hoa thường, bỏ dấu. Tin đi vào bộ nối SMS của F05 (kèm
  bản giả lập), được nhận ra bằng tiền tố `TT` trước khi vào luồng tin kêu cứu, **chỉ khi số gửi đã đăng ký cho một đội**; tin từ số
  chưa đăng ký luôn đi tiếp vào cổng tiếp nhận, để tin kêu cứu tình cờ mở đầu bằng "TT" không bị nuốt. Tin trả lời theo luật SMS
  của F05: không dấu, tối đa 160 ký tự, ba mẫu cố định, qua luật chính sách `GUI_TIN_DOI`. Chỉ nhận từ số đã đăng ký cho đội đang được giao
  sự vụ mang mã phiếu đó; mã thao tác của SMS là băm của (mã tin nhà cung cấp, số gửi) để gửi lại không áp hai lần.
- **Lý do**: cú pháp ngắn gõ được trên máy bàn phím số; kiểm số đăng ký chặn người lạ đổi trạng thái (AC-F29-22).
- **Loại**: hiểu SMS tự do bằng mô hình ngôn ngữ (không kiểm chứng được, trái hiến pháp nguyên tắc IV cho thao tác có hậu quả).

## R-10 Mã hóa dữ liệu trên máy

- **Quyết định**: số liên lạc và địa chỉ chi tiết trong IndexedDB được mã hóa bằng khóa đối xứng không xuất được, tạo trên máy, lưu
  trong IndexedDB của chính ứng dụng. Khi thu hồi máy hoặc đăng xuất, khóa bị xóa trước, dữ liệu sau.
- **Giới hạn trung thực**: cách này chống việc đọc kho lưu bằng công cụ khác hay sao chép tệp trình duyệt (AC-F29-20), không chống
  một người đang cầm máy đã mở khóa và mở ứng dụng. Vì vậy dữ liệu bị xóa ngay khi không còn cần (AC-F29-05, AC-F29-18) và máy mất
  thì thu hồi (AC-F29-19).
- **Loại**: không mã hóa; mã khóa do người dùng nhập mỗi lần mở (đội không dùng nổi giữa lũ).

## R-11 Nâng cấp không làm mất hàng thao tác

- **Quyết định**: tiến trình nền mới ở trạng thái chờ; ứng dụng chỉ kích hoạt bản mới khi hàng thao tác rỗng, hoặc khi người dùng
  bấm "cập nhật" và hàng đã được đọc ra rồi ghi lại theo lược đồ mới (có phiên bản lược đồ và hàm chuyển). Lược đồ IndexedDB chỉ
  thêm trường, không xóa trường đang dùng.
- **Lý do**: AC-F29-26; một bản cập nhật đúng lúc mất mạng không được làm mất "Đã đưa ra an toàn".

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Ai trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Ngưỡng im lặng và chu kỳ vị trí phù hợp với đội cứu hộ ca nô? | Vai A, đội cứu hộ tình nguyện thí điểm | 30 phút, 2 phút |
| Q2 | Hạn lưu vệt vị trí của thành viên đội và căn cứ xử lý? | Vai A (pháp lý, F28) | Hết đợt ứng phó cộng 30 ngày; đồng ý của thành viên |
| Q3 | Số SMS của xã và nhà cung cấp SMS hai chiều? | F30, câu hỏi Q2 ở `docs/tong-the/07-cau-hoi-mo.md` | Bản giả lập có nhãn "mô phỏng" |
| Q4 | Máy của đội: tỉ lệ Android và iPhone, đời máy? | Hiếu Nguyễn (phỏng vấn đội) | Android tầm trung; iPhone dùng được trừ đồng bộ nền |
| Q5 | Có tài khoản chính thức để làm ứng dụng nhỏ trong ứng dụng nhắn tin không? | F30 | Chưa; bộ nối thay thế chỉ có bản giả lập |
