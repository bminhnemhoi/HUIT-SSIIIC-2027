# 04. Hạ tầng và nơi chạy

Quyết định ở issue #2 (10/12/2026): **demo chính chạy trên laptop, không cần mạng**; máy chủ chỉ để có đường
dẫn công khai cho giám khảo thử và để chạy các dịch vụ phụ trợ. Lý do: thể lệ và bất biến AG7 đòi demo chạy được
khi mạng hội trường hỏng.

## 1. Ba nơi chạy

| Nơi | Cấu hình đã biết | Chạy gì | Ghi chú |
|---|---|---|---|
| **Laptop demo** (máy có card đồ họa rời của một thành viên) | Chưa đo, cần ghi lại trước 11/12 | Toàn bộ lát cắt: dịch vụ nền, web bàn trực, CSDL, bộ giải điều động, LLM cục bộ, nền bản đồ cục bộ, gói kịch bản | Nguồn sự thật của buổi thi; một lệnh khởi động (F27) |
| **VPS của Tiến** | 2 nhân, 3,7 GB RAM, còn trống khoảng 3,1 GB sau khi dọn (10/12/2026), có swap nén trong RAM | Bản công khai: web, dịch vụ nền, CSDL, bộ giải, dịch vụ tìm đường; kênh bot | Truy cập công khai qua đường hầm có sẵn; không chạy LLM cục bộ |
| **VPS Azure của Hiếu Nguyễn** | Xeon 4 nhân, 4 GB RAM | Công cụ truy vết LLM và kho phân tích đi kèm (F25) | Tách khỏi VPS của Tiến vì riêng bộ truy vết đã cần 1,5–2 GB |

Mọi con số RAM của từng dịch vụ dưới đây là **ước tính**, phải đo lại khi dựng (F27):

| Dịch vụ | Ước tính | Nơi |
|---|---|---|
| Web bàn trực | 150–250 MB | Laptop, VPS Tiến |
| Dịch vụ nền và đồ thị xử lý | 300–400 MB | Laptop, VPS Tiến |
| CSDL không gian có tìm kiếm tương đồng | 300–400 MB | Laptop, VPS Tiến |
| Bộ giải điều động, bot | khoảng 200 MB | Laptop, VPS Tiến |
| Dịch vụ tìm đường tránh ngập (GĐ1) | 300–600 MB | Laptop, VPS Tiến |
| Bộ truy vết LLM và kho phân tích | 1,5–2 GB | VPS Azure |
| LLM cục bộ | theo mô hình | Chỉ laptop |

Dữ liệu tìm đường cho Việt Nam dựng một lần trên máy mạnh rồi chép lên VPS; không dựng trên VPS vì hết RAM.

## 2. LLM

| Đường | Dùng khi | Dữ liệu được gửi |
|---|---|---|
| LLM cục bộ | Khi bật `CUUNAN_LLM_PROVIDER=ollama`; chạy được ở OFFLINE | Mọi dữ liệu (không rời máy) |
| Bộ quy tắc | Luôn có; mặc định, và là đường duy nhất của gói demo Chung kết (`infra/offline/demo.env`) | Không gọi mô hình |
| Kết quả lưu sẵn | Demo, DEGRADED | Không gọi mô hình |
| LLM đám mây qua cổng tương thích OpenAI | ONLINE, ca khó, đo đạc | **Chỉ dữ liệu tổng hợp hoặc đã che dữ liệu cá nhân**; qua luật `POL-003` |

- Nhà cung cấp đám mây hiện có: DeepRelay gọi thẳng (mặc định), 9router làm dự phòng. Địa chỉ, khóa và tên mô hình
  nằm trong `.env` ở gốc repo (đã bị git bỏ qua); không khóa nào được ghi vào repo, issue hay spec.
- Cổng mô hình chọn mô hình theo vai trò (nhỏ cho mọi tin, lớn cho ca khó), không theo tên nhà cung cấp; đổi nhà
  cung cấp chỉ cần đổi biến môi trường (F07).
- Mô hình nhúng cho gộp trùng chạy trên máy (`bge-m3` qua Ollama), tắt mặc định (`dedup_embed_provider`). Nó chỉ gắn cờ cho
  người trực xem, không tự gộp; khi tắt, gộp trùng chạy bằng quy tắc và so khớp văn bản (F09).
- Nhà cung cấp hiện tại **không có** mô hình nhận dạng giọng nói và đọc giọng: giọng nói chạy cục bộ (F20).

## 3. Dữ liệu cá nhân và an toàn

- Dữ liệu demo là dữ liệu tổng hợp; số điện thoại ví dụ dạng `0900000xxx`.
- Kho dữ liệu cá nhân tách riêng, tham chiếu bằng `contact_ref`; nhật ký và vết truy vết không chứa dữ liệu thô.
- Bản công khai trên VPS chỉ nhận dữ liệu thử của giám khảo, có thông báo rõ "đây là bản thử, không dùng để kêu
  cứu thật; khi khẩn cấp gọi 112, 113, 114, 115".
- Không mở cổng CSDL ra Internet; chỉ web và dịch vụ nền đi qua đường hầm.

## 4. Không dùng bây giờ, và khi nào thì dùng

| Công nghệ | Lý do chưa dùng | Điều kiện thêm |
|---|---|---|
| Hàng đợi tin nhắn riêng | Ở quy mô một xã, hàng đợi trong CSDL là đủ | Khi đo thấy độ trễ tiếp nhận vượt mục tiêu ở tải nhiều xã (F33) |
| Đồng bộ kiểu tự hợp nhất (CRDT) | Tự chọn bên thắng khi xung đột, trái nguyên tắc "xung đột đưa cho người" | Không dùng; F34 dùng nhật ký sự kiện và hàng xung đột |
| Cụm nhiều máy chủ | Chưa có tải thật | GĐ3 trở đi |

Nguyên tắc chọn công nghệ: **dùng công cụ mạnh nhất phù hợp với vấn đề, và mỗi lựa chọn phải có lý do bằng nhu
cầu hoặc số đo** (ghi trong `plan.md` của từng tính năng và ADR).
