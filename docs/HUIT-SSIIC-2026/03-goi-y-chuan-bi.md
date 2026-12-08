# Gợi ý chuẩn bị & chiến lược dự thi
> Phần này **không thuộc thể lệ** — là khuyến nghị suy ra từ Điều 6 & Điều 8 của thể lệ.
> Dùng như checklist nội bộ, không trích dẫn như quy định của BTC.

> ⚠️ **Lịch đang có mâu thuẫn giữa 2 văn bản**: Thể lệ Final + mục "Tiến độ" của Thông báo ghi **12/12/2026 & 08/01/2027**; mục 1 của Thông báo ghi **13/12/2026 & 17/01/2027**. Checklist dưới đây lấy mốc sớm hơn (12/12) để an toàn — xác nhận lại với BTC.

## 1. "Đọc vị" 5 nhóm tiêu chí

| Nhóm tiêu chí (Điều 8) | Giám khảo thực chất muốn thấy | Bằng chứng nên chuẩn bị |
|---|---|---|
| Phân tích bài toán & Tính cấp thiết | Vấn đề có thật, có số liệu, có người dùng cụ thể; không phải bài toán tưởng tượng | Số liệu khảo sát/phỏng vấn, quy trình hiện tại, chi phí/thời gian lãng phí |
| Smart & Innovation | Có "phần thông minh" thực chất: AI/dự báo/tối ưu/tự động hóa; khác biệt rõ so với giải pháp phổ biến | Sơ đồ pipeline AI, so sánh với 2–3 sản phẩm tương tự, điểm mới |
| Chất lượng kỹ thuật & hoàn thiện | Kiến trúc rõ, code chạy ổn, xử lý lỗi, phân quyền, dữ liệu thật; demo không "vỡ" | Kiến trúc, ERD, API, test, log, phân quyền, seed data |
| Khả thi, giá trị ứng dụng & phát triển | Có mô hình triển khai, chi phí, người trả tiền/người dùng; roadmap | Mô hình triển khai, pricing, KPI, kế hoạch pilot |
| Báo cáo, thuyết trình, demo & vấn đáp | Kể chuyện mạch lạc, đúng giờ, trả lời thẳng, demo mượt | Slide 8–10 trang, script 7–10 phút, tập Q&A |

> Trọng số từng nhóm chưa công bố. Cách an toàn: **không bỏ trắng nhóm nào**; mỗi nhóm phải có ít nhất 1 "điểm chạm" rõ ràng trong bài.

## 2. Checklist hồ sơ Vòng Loại (12/12/2026 — hoặc 13/12/2026 nếu BTC xác nhận lịch cũ)

- [ ] Đăng ký trực tuyến trước **08/12/2026** (form BTC).
- [ ] Thông tin thành viên đầy đủ: họ tên, MSSV, lớp, trường/khoa, email, SĐT.
- [ ] Tên đề tài + thông tin giảng viên hướng dẫn.
- [ ] Báo cáo ngắn (nên 2–4 trang: vấn đề → giải pháp → kiến trúc → demo → kết quả → roadmap).
- [ ] Slide thuyết trình.
- [ ] Link mã nguồn (repo) + video demo dự phòng.
- [ ] Prototype/demo chạy được offline trên máy dự thi.
- [ ] Phân công người thuyết trình / người demo / người trả lời kỹ thuật.

## 3. Dàn ý báo cáo ngắn

1. **Vấn đề & người dùng** — ai đau, đau ở đâu, hiện xử lý thế nào, tốn gì.
2. **Giải pháp** — một câu định vị sản phẩm + luồng sử dụng chính (3–5 bước).
3. **Kiến trúc & công nghệ** — sơ đồ khối, lựa chọn công nghệ và lý do.
4. **Chức năng nổi bật** — 3–4 chức năng, mỗi chức năng kèm ảnh chụp/đo lường.
5. **Kết quả** — số liệu demo: độ chính xác, thời gian xử lý, số bản ghi, tiết kiệm bao nhiêu.
6. **Tính khả thi & roadmap** — chi phí, người dùng mục tiêu, giai đoạn tiếp theo.
7. **Đội ngũ & phân công** — vai trò từng thành viên + GVHD.

## 4. Khung slide 7–10 phút

| Slide | Nội dung | Thời lượng gợi ý |
|---|---|---|
| 1 | Tên đề tài, đội, GVHD, một câu định vị | 0:20 |
| 2 | Vấn đề + số liệu + nỗi đau người dùng | 1:00 |
| 3 | Giải pháp & luồng demo | 1:00 |
| 4 | Kiến trúc hệ thống | 1:00 |
| 5 | Điểm "Smart"/AI: pipeline + kết quả đo | 1:30 |
| 6 | Demo trực tiếp (hoặc video dự phòng) | 2:00 |
| 7 | Kết quả & so sánh trước/sau | 1:00 |
| 8 | Tính khả thi, mô hình triển khai, roadmap | 1:00 |
| 9 | Đội ngũ, cảm ơn, Q&A | 0:20 |

## 5. Chuẩn bị demo (rủi ro lớn nhất)

- Chạy **offline/local**, không phụ thuộc Wi-Fi hội trường.
- Chuẩn bị **video demo 2–3 phút** đã quay sẵn + ảnh chụp các màn hình chính.
- Seed dữ liệu mẫu đủ đẹp nhưng trung thực; tránh dữ liệu "ảo" không giải thích được.
- Có **phương án B**: nếu API AI lỗi → dùng kết quả cache; nếu DB lỗi → dùng file backup.
- Tập demo đúng 2 phút, không thao tác thừa, không nhập liệu dài.

## 6. Câu hỏi vấn đáp thường gặp (chuẩn bị trước)

- Điểm khác biệt so với các sản phẩm đã có là gì?
- "Thông minh" ở đâu — nếu bỏ AI đi thì sản phẩm còn giá trị không?
- Dữ liệu huấn luyện lấy từ đâu, có được phép dùng không, độ chính xác đo thế nào?
- Kiến trúc chịu được bao nhiêu người dùng? Điểm nghẽn ở đâu?
- Chi phí vận hành/tháng? Ai trả tiền?
- Bảo mật, phân quyền, dữ liệu cá nhân xử lý ra sao?
- Nếu có 3 tháng và 100 triệu, nhóm làm gì tiếp?
- Phần nào là code của nhóm, phần nào dùng thư viện/dịch vụ ngoài?

## 7. Ba lỗi khiến mất điểm oan

1. **Demo thuyết trình thay vì demo sản phẩm** — slide nhiều chữ, không chạm sản phẩm.
2. **Nói "AI" nhưng không có pipeline/đo lường** — không chứng minh được tính thông minh.
3. **Bỏ qua tính khả thi** — không có người dùng, chi phí, roadmap → nhóm tiêu chí 4 mất điểm.

## 8. Tuân thủ & liêm chính học thuật

- Ghi rõ phần nào dùng **công cụ AI hỗ trợ** (sinh code, sinh nội dung, xử lý dữ liệu).
- Không dùng sản phẩm đã đạt giải ở cuộc thi khác (Điều 6).
- Giữ **repo sạch, lịch sử commit rõ** — BTC có quyền kiểm tra mã nguồn.
- Tôn trọng giấy phép thư viện/dữ liệu; ghi nguồn ảnh, dataset, model.
- Không dùng dữ liệu cá nhân chưa được phép; ẩn danh hóa nếu cần.

## 9. Đếm ngược từ 07/12/2026

| Ngày | Việc cần xong |
|---|---|
| 07/12 | Chốt đội, tên đề tài, GVHD; điền form đăng ký |
| 08/12 | **Hạn cuối đăng ký**; chốt phạm vi demo |
| 09–10/12 | Hoàn thiện bản demo chạy được; quay video dự phòng |
| 11/12 | Viết báo cáo ngắn + chốt slide |
| 12/12 | Tập thuyết trình 7–10 phút + Q&A; test offline. **Nếu Vòng Loại đúng 12/12: dự thi buổi sáng** |
| 13/12 | Phương án dự phòng nếu BTC xác nhận Vòng Loại 13/12 |

> Nếu đã lỡ mốc đăng ký: liên hệ ngay ThS. Vũ Văn Vinh (`vinhvv@huit.edu.vn`) hoặc Văn phòng Khoa B107 để hỏi khả năng bổ sung.
