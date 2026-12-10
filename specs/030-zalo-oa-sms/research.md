# Nghiên cứu (Phase 0): F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-11

Mỗi mục: quyết định, lý do, phương án bị loại. Số liệu về nhà cung cấp lấy từ đề án (mục 3.3, rủi ro R4) và tài liệu của các đơn vị
tích hợp; chỗ nào chưa có tài liệu chính thức thì ghi rõ và có việc đối chiếu. Câu hỏi chờ người khác trả lời ở cuối, mỗi câu có giả
định mặc định để làm tiếp.

## R-01 Bộ nối kiểu đẩy đặt cạnh bộ nối kiểu kéo của F05

- **Quyết định**: thêm giao diện `PushChannelAdapter` gồm `verify(headers, raw_body)`, `parse(raw_body) -> list[ChannelUpdate]` và dùng
  chung `send` của `ChannelAdapter` (F05). Một điểm nhận chung `POST /api/webhooks/{channel}` đọc **thân thô** trước khi giải JSON (chữ
  ký tính trên thân thô), gọi `verify`, rồi `parse`, rồi `accept` của cổng F05 cho từng cập nhật. Sổ đăng ký kênh theo cấu hình quyết
  định kênh nào bật, bản thật hay bản giả lập.
- **Lý do**: tài khoản chính thức và SMS hai chiều đẩy tin bằng webhook, khác bot long polling của F05; dùng chung `ChannelUpdate` và
  `accept` nên idempotency, che số, lưu trong một giao dịch và hàng xử lý của F05 giữ nguyên.
- **Loại**: mỗi kênh một điểm nhận viết riêng (lặp mã kiểm và lưu); dùng bộ phát triển của nhà cung cấp (thêm phụ thuộc, khó giả lập,
  khó kiểm thử hợp đồng).

## R-02 Kiểm chữ ký, chống phát lại, xoay khóa

- **Quyết định**: kiểm chữ ký theo **tài liệu webhook chính thức** của tài khoản chính thức, bằng khóa bí mật của tài khoản, so sánh
  thời gian hằng (`hmac.compare_digest`). Thứ tự ghép chuỗi để băm **chưa xác nhận được từ tài liệu chính thức** khi viết mục này (chỉ
  có tài liệu của đơn vị tích hợp); T002 đối chiếu tài liệu và 5 sự kiện mẫu thật đã che, ghi công thức vào đây kèm đường dẫn và ngày
  đọc. Mốc thời gian của sự kiện lệch quá ±5 phút thì từ chối. Khóa idempotency là (kênh, mã tin của nhà cung cấp).
- **Xoay khóa**: cấu hình có khóa hiện tại và khóa trước kèm hạn chuyển giao (mặc định 24 giờ); trong hạn, sự kiện ký bằng khóa nào
  cũng nhận; hết hạn thì chỉ khóa hiện tại. Khóa ở dạng bí mật của cấu hình, không in ra nhật ký hay tin lỗi.
- **Lý do**: chữ ký sai hay sự kiện phát lại có thể tạo sự vụ giả, điều đội tới nơi không có người (AC-F30-01, AC-F30-10).
- **Loại**: chỉ lọc theo địa chỉ máy nguồn (nhà cung cấp đổi dải địa chỉ, không chống được giả mạo trong cùng dải); bỏ kiểm mốc thời
  gian (không chống phát lại).

## R-03 Lưu trước, trả lời ngay, xử lý sau

- **Quyết định**: điểm nhận gọi `accept` của F05 (kiểm, idempotency, che số, lưu tin cùng dòng hàng xử lý trong một giao dịch) rồi trả
  200 ngay; trích xuất, gộp trùng, xếp ưu tiên chạy ở tiến trình nền của F05. Biên nhận mã phiếu đi qua hàng tin ra của F16.
- **Lý do**: nhà cung cấp gửi lại khi không nhận được trả lời kịp; trả lời chậm gây gửi lại hàng loạt đúng lúc tràn. Lưu trước khi trả
  lời bảo đảm không mất tin khi bước xử lý lỗi (AC-F30-08).
- **Loại**: xử lý đồng bộ trong yêu cầu webhook (chậm khi mô hình ngôn ngữ chạy, dễ quá thời gian chờ của nhà cung cấp).

## R-04 Cửa sổ trả lời 48 giờ

- **Quyết định**: lưu lần người dân nhắn cuối theo (khóa liên lạc, kênh). Cửa sổ coi như đóng ở mốc lần cuối + 48 giờ − 30 phút biên an
  toàn, để tin không bị nhà cung cấp từ chối vì gửi sát giờ. Trong cửa sổ, tin trạng thái đi bằng tin trong cửa sổ, câu chữ là trường
  `body_vi` của mẫu F16 đã duyệt cộng dòng "tin tự động".
- **Lý do**: tin trong cửa sổ không tốn phí mẫu và không cần mẫu của nhà cung cấp (đề án mục 3.3).
- **Ghi chú**: nguồn về 48 giờ là đề án và tài liệu của đơn vị tích hợp; Vai A đối chiếu với nhà cung cấp (Q3).

## R-05 Bộ chọn tuyến gửi

| Điều kiện (xét theo thứ tự) | Tuyến |
|---|---|
| Kênh của người báo là tài khoản chính thức, kênh đang bật và bình thường, còn cửa sổ | Tin trong cửa sổ |
| Ngoài cửa sổ; có mẫu ZBS "đã duyệt" khớp mã và phiên bản F16; trong khung giờ cho phép; luật tuyến ZBS cho phép | Mẫu ZBS |
| Có số điện thoại; kênh SMS đang bật | SMS (trường `sms` của mẫu F16) |
| Có số điện thoại nhưng SMS lỗi hẳn hoặc kênh SMS tắt | Gọi lại: dòng trong danh sách gọi lại trên bàn trực |
| Không có số điện thoại, ngoài khung giờ hoặc không có mẫu đã duyệt | Chờ khung giờ: hiện trên bàn trực, gửi đầu tiên khi khung giờ mở |

- Mỗi lần chọn ghi một `SendRoute` và một bản ghi `CHANNEL:ROUTE` kèm lý do. Sự vụ P1 có kênh chính mất kết nối quá 5 phút thì bỏ qua
  tuyến đó (R-10).
- **Lý do**: một bảng duy nhất cho mọi tin; tin không bao giờ bị bỏ mà không ai thấy (AC-F30-03, AC-F30-11, AC-F30-12).
- **Loại**: thử lần lượt từng tuyến cho tới khi thành công (chậm, tốn phí, có thể gửi hai tuyến cho cùng một tin).

## R-06 Danh mục mẫu ZBS và luật tuyến ZBS

- **Quyết định**: tệp `data/reference/zbs-mau.toml` liệt kê mỗi mẫu ZBS: mã mẫu F16, phiên bản F16, mã mẫu bên nhà cung cấp, ánh xạ khe
  sang tham số, trạng thái, ngày nộp, ngày duyệt. Trạng thái "đã nộp" do quản trị ghi; "đã duyệt", "bị từ chối", "bị thu hồi" lấy từ báo
  của nhà cung cấp hoặc đồng bộ định kỳ mỗi giờ. Luật tuyến ZBS (số do chủ F18 cấp) chỉ cho phép khi: trạng thái "đã duyệt", phiên bản
  F16 trong danh mục bằng phiên bản F16 hiện hành của mẫu, mọi khe của tin có tham số tương ứng, đang trong khung giờ.
- **Lý do**: câu chữ mẫu ZBS cố định ở nhà cung cấp; lệch chỉ xảy ra khi F16 đổi phiên bản, nên so phiên bản là đủ và kiểm được
  (AC-F30-13). Từ 01/01/2026 tin mẫu trước đây gọi là ZNS được gộp vào "ZBS Template Message", gửi được theo số điện thoại hoặc mã người
  dùng (theo tài liệu của đơn vị tích hợp; Vai A đối chiếu, Q3).
- **Loại**: so câu chữ đã điền với văn bản mẫu tải từ nhà cung cấp (phụ thuộc định dạng trả về, dễ vỡ); cho gửi mẫu "đã nộp" (vi phạm
  AG3).

## R-07 Ứng dụng nhỏ ghim vị trí

- **Quyết định**: gói riêng `web/miniapp/` dùng bộ phát triển của nền tảng ứng dụng nhỏ (`zmp-sdk`, MIT). Màn đầu nói rõ mục đích; chỉ
  khi người dùng bấm tiếp mới gọi `getLocation`. Mã vị trí (dùng một lần, sống khoảng 2 phút theo đề án) được gửi lên
  `POST /api/channels/miniapp/report`; máy chủ giải qua giao diện lập trình mở của nhà cung cấp bằng khóa bí mật của ứng dụng. Bản giả
  lập: ứng dụng chạy ở chế độ mô phỏng trong trình duyệt, cấp mã vị trí giả; máy chủ dùng bộ giải giả lập.
- **Mã ghim**: chuỗi ngẫu nhiên 128 bit, chỉ lưu băm, gắn với phiếu và khóa liên lạc của người báo, hết hạn sau 24 giờ, dùng một lần;
  nằm trong đường dẫn của nút "Ghim vị trí" trong biên nhận. Không có mã ghim thì là yêu cầu mới.
- **Lý do**: mã vị trí giải ở máy chủ nên khóa bí mật không nằm trên máy người dùng; mã ghim chặn người khác gắn vị trí vào phiếu không
  phải của mình (AC-F30-15). Ứng dụng nhỏ phải được nền tảng duyệt, mục đích xin quyền không rõ có thể bị từ chối (đề án, câu hỏi 9).
- **Không đổi enum kênh của F01**: tin từ ứng dụng nhỏ mang kênh `zalo`, nguồn ghi trong `source_ref` (`miniapp:<mã>`), bàn trực đọc
  nguồn để hiện nhãn.
- **Loại**: trang web thường mở trong trình duyệt của ứng dụng nhắn tin (không lấy được vị trí qua nền tảng, người dùng phải cấp quyền
  trình duyệt); gửi khóa bí mật xuống ứng dụng nhỏ để tự giải (lộ khóa).

## R-08 SMS hai chiều

- **Quyết định**: bộ nối SMS hai chiều không gắn với nhà cung cấp cụ thể: tin tới qua webhook có mã tin và chữ ký hoặc khóa của nhà cung
  cấp, tin đi qua giao diện lập trình gửi. Tin dài bị chia phần được ghép theo mã ghép trước khi vào cổng; phần thiếu quá 2 phút thì đưa
  phần đã có vào cổng. Thứ tự đọc trên số chung: bộ đọc SMS trạng thái của F29 (chỉ với số đã đăng ký cho đội) trước, mọi tin còn lại
  vào cổng. F30 không tách cú pháp `CUU`: văn bản giữ nguyên cho bước trích xuất (F06, F07).
- **Tin trả lời**: trường `sms` của mẫu F16 (không dấu, ≤ 160 ký tự, có mã phiếu và "112"); bộ nối kiểm lại trước khi gửi.
- **Lý do**: cú pháp chỉ là gợi ý; bỏ tin vì sai cú pháp là bỏ người kêu cứu (AC-F30-19).
- **Loại**: buộc đúng cú pháp (người cao tuổi gõ sai); đọc cú pháp bằng mô hình ngôn ngữ ở F30 (trùng việc của F07, trái nguyên tắc IV
  khi quyết định có hậu quả).

## R-09 Hàng gửi theo hạn mức, P1 trước, thay tin lỗi thời

- **Quyết định**: mỗi kênh một thùng thẻ theo hạn mức đã cấu hình (ví dụ 2.000 yêu cầu mỗi phút với gói cao, 100 với gói thấp). Tiến
  trình gửi của F16 lấy dòng theo (mức ưu tiên **hiện tại** của sự vụ, thời điểm vào hàng), chỉ khi thùng còn thẻ. Lỗi quá giới hạn của
  nhà cung cấp: trả dòng về hàng với thời điểm thử lại theo gợi ý của nhà cung cấp hoặc lùi dần, không tính là lượt thử hỏng. Khi một
  tin mới vào hàng cho cùng (khóa liên lạc, sự vụ), tin cũ chưa gửi chuyển "đã thay". Thời gian chờ ước tính = số dòng trước nó ÷ tốc độ.
- **Lý do**: AC-F30-06, AC-F30-24, AC-F30-25; người nguy hiểm nhất không phải chờ sau người vào hàng trước.
- **Loại**: hàng vào trước ra trước (P1 chờ sau); bỏ tin khi bị giới hạn (trái AC-F30-06).

## R-10 Sức khỏe kênh, khóa truy cập, rơi về SMS

- **Quyết định**: mỗi kênh có trạng thái bình thường, chậm, mất kết nối. Khóa truy cập của tài khoản chính thức được làm mới chủ động
  trước khi hết hạn; làm mới lỗi hoặc nhà cung cấp trả lỗi xác thực thì kênh "mất kết nối" kèm giờ, bàn trực hiện dải cảnh báo. Tin vẫn
  ở hàng; tin của sự vụ P1 có kênh chính mất kết nối quá 5 phút thì bộ chọn tuyến bỏ qua kênh đó.
- **Lý do**: AC-F30-26; lỗi ngoài hệ thống phải được người trực thấy ngay, tin quan trọng có đường khác.

## R-11 Bật kênh thật bằng cấu hình, có điều kiện

- **Quyết định**: cấu hình liệt kê từng kênh `tắt`, `mô phỏng` hoặc `thật`. Chuyển sang `thật` (qua điểm của quản trị hoặc khi khởi
  động) chỉ thành công khi có báo cáo kiểm thử hợp đồng của bản thật cho đúng kênh, đúng mã commit đang chạy, đạt mọi ca; báo cáo lưu ở
  `infra/channels/`. Tắt kênh không cần sửa mã; bộ chọn tuyến bỏ kênh đã tắt.
- **Lý do**: AC-F30-22, AC-F30-28; rủi ro R4 (nhà cung cấp đổi chính sách) xử lý bằng một dòng cấu hình.

## R-12 Giấy phép và phụ thuộc

- `backend/`: không thêm gói; gọi nhà cung cấp bằng `httpx` (đã có), băm và so chữ ký bằng thư viện chuẩn.
- `web/miniapp/`: `zmp-sdk` 2.54.0, giấy phép MIT (phụ thuộc: qrcode MIT, @swc/helpers Apache-2.0, eventemitter3 MIT), đọc từ sổ gói
  ngày 11/12/2026; công cụ dựng và công cụ dòng lệnh của nền tảng ghim phiên bản và kiểm giấy phép khi thêm (T040).

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Ai trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Gói tài khoản chính thức nào, hạn mức bao nhiêu yêu cầu mỗi phút? Từ 1/6/2026 giao diện lập trình mở chỉ có ở gói trả phí (rủi ro R4) | Vai A | Gói có khoảng 2.000 yêu cầu mỗi phút |
| Q2 | Bot nhắn tin của đội là loại tài khoản gì, ai giữ? (câu hỏi Q2 của tài liệu tổng thể) | Luân, Minh Ngô | GĐ1 dùng bot long polling của F05; F30 cần tài khoản chính thức riêng |
| Q3 | Cửa sổ 48 giờ, khung giờ 6–22 giờ của mẫu ZBS, loại mẫu nào dùng được cho tin cứu nạn, có cần người dân đồng ý trước? | Vai A với nhà cung cấp | Như đề án và tài liệu đơn vị tích hợp; ngoài khung giờ rơi về SMS |
| Q4 | Nhà cung cấp SMS hai chiều và đầu số nhận tin của xã? Thỏa thuận xử lý dữ liệu? | Vai A, F28 | Bản giả lập có nhãn "mô phỏng" |
| Q5 | Công thức chữ ký webhook chính thức | Vai B (T002) | Chưa bật bản thật tới khi T002 xong |
| Q6 | Ứng dụng nhỏ xin quyền vị trí có bị phí hay điều kiện duyệt gì? (đề án, câu hỏi 9) | Vai A hỏi nhà cung cấp trước GĐ2 | Màn mục đích như AC-F30-17 |
