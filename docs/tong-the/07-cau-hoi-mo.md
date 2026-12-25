# 07. Câu hỏi mở và điều kiện mở khóa

Mỗi câu hỏi có người theo dõi và tính năng bị ảnh hưởng. Theo luật kết nối kèm bản giả lập, **không câu nào chặn
việc viết mã**: tính năng vẫn chạy đủ trên bản giả lập; câu trả lời chỉ quyết định khi nào cắm kết nối thật và
spec cần chỉnh chỗ nào. Cập nhật tệp này mỗi khi có câu trả lời.

| # | Câu hỏi | Ảnh hưởng | Người theo dõi | Trạng thái (10/12/2026; dòng nào cập nhật sau thì ghi ngày) |
|---|---|---|---|---|
| Q1 | Xã hoặc phường nào đồng ý thí điểm chế độ bóng? Họ đang trực, nhận tin và giao việc thế nào? | Vai trò, luồng duyệt, màn hình F12, F13, F33; điều kiện bắt đầu GĐ2 | Hiếu Nguyễn (phỏng vấn), Minh Ngô | Chưa có |
| Q2 | Bot Zalo của đội là loại tài khoản gì, ai giữ, có giao diện lập trình không, dùng cho demo 12/12 được không? | F05, F16, F30 | Luân, Minh Ngô | Đã hỏi trên issue #2, chưa trả lời |
| Q3 | Sản phẩm có thuộc nhóm "AI rủi ro cao" theo Luật Trí tuệ nhân tạo 134/2025 không? | F28; hồ sơ trước GĐ3 | Luân | 23/12/2026: Vai A duyệt cách xếp là rủi ro cao, để lập hồ sơ theo mức đó (`docs/minh-bach/tu-phan-loai-ai.md`). Còn phải đọc phụ lục của Quyết định 33/2026/QĐ-TTg |
| Q4 | Có được truy cập dữ liệu VNDMS, đài khí tượng thủy văn, Copernicus ở dạng trực tiếp không? | F10, F22, F40 | Luân | 24/12/2026: có một phần. Copernicus GFM (qua EODC), Open-Meteo và GDACS đọc trực tiếp được khi ONLINE (`backend/src/cuunan/hazard/`); VNDMS và đài khí tượng thủy văn thì chưa. OFFLINE dùng bản lưu |
| Q5 | Tổng đài 113 hợp nhất công bố chuẩn kết nối khi nào, theo định dạng gì? | F36 | Minh Ngô | Chưa có; dự kiến khai trương quý III/2027 |
| Q6 | Hạ tầng của tỉnh thí điểm: đám mây trong nước hay trung tâm dữ liệu riêng, yêu cầu an toàn thông tin cấp mấy? | F27, F34, F33 | Hiếu Nguyễn | Chưa có |
| Q7 | Kết quả đo ở Chung kết (TTO, độ phủ, chỉ số an toàn) dẫn hướng GĐ2 thế nào? | Ưu tiên GĐ2 | Luân, Tiến | Chờ 08/01/2027 |
| Q8 | Tên đề tài và sản phẩm là gì? | Toàn bộ tài liệu, công cụ kiểm | Hiếu Ngô (đầu mối BTC), Tiến | 22/12/2026: đã chốt **Kairos**, trùng tên đề tài đã đăng ký (`AGENTS.md` mục 1). Hiến pháp còn ghi `[Tên dự án]`, chờ PR sửa |
| Q9 | Hạn nộp, mẫu báo cáo ngắn, phiếu chấm có trọng số, thời lượng mỗi đội ở Vòng Loại? | Hồ sơ 12/12 | Hiếu Ngô | Chưa hỏi |
| Q10 | Cấu hình laptop demo (card đồ họa, RAM) và tốc độ LLM cục bộ đo thật? | F07, F19, F20, F21 | Hiếu Ngô | 11/12/2026: có một lượt đo `qwen3:1.7b` trên tập phát triển (`eval/results/2026-12-11-mo-hinh-cuc-bo.md`), bản ghi không nêu cấu hình máy. Chung kết chạy chỉ bộ quy tắc (`infra/offline/demo.env`), nên câu này không chặn buổi thi |
| Q11 | Danh sách hộ thật (F38) lấy từ xã nào, và xã dựa vào căn cứ nào để xử lý cờ sức khỏe, hoàn cảnh của từng hộ? | F38, F32; hồ sơ trước GĐ2 | Vai A | Chưa có; đang chỉ dùng sổ tổng hợp. Điều kiện mở khóa ở mục "F38" cuối trang |

## Điều kiện mở khóa từng phần GĐ2+

| Tính năng | Chạy đủ trên giả lập từ | Cắm kết nối thật khi |
|---|---|---|
| F30 Zalo OA | GĐ2 | Có tài khoản OA đã xác thực và mẫu tin được duyệt (Q2) |
| F31 Voicebot | GĐ3 | Có đầu số và hợp đồng nhà mạng |
| F33 Trung tâm tỉnh | GĐ2 | Có tỉnh đồng ý (Q1, Q6) |
| F34 Máy trạm tại xã | GĐ2 | Có xã thí điểm và máy đặt tại xã (Q1) |
| F38 Sổ hộ bằng danh sách thật của xã | GĐ1 (trên sổ tổng hợp) | Đủ năm điều kiện ở mục "F38" bên dưới (Q11) |
| F36 Liên thông 112/113 | GĐ4 | Chuẩn kết nối được công bố (Q5) |
| F43 Bản địa hóa ASEAN | GĐ5 | Có đối tác ở nước sở tại |

## F38: căn cứ xử lý cờ sức khỏe và hoàn cảnh của hộ (Q11)

Ghi ngày 24/12/2026 (F38 T052, Claude soạn, Minh chưa rà). Phần căn cứ là đề xuất để hỏi người có chuyên môn pháp lý, chưa
phải kết luận.

**Đang có.** Sổ hộ ghi mã hộ, thôn, vị trí, số người, nhóm dễ tổn thương, cờ "không tự di chuyển được", "sống một mình", "nhà
một tầng" và khóa liên lạc (`backend/src/cuunan/domain/households.py`, lớp `Household`). Mọi sổ hộ trong repo là dữ liệu tổng
hợp: không họ tên, khóa liên lạc là băm của số giả (`data/tools/gen_households.py`).

**Vì sao cần căn cứ riêng.** Cờ nằm liệt, khuyết tật, trẻ sơ sinh nói về sức khỏe và hoàn cảnh của người thật khi danh sách là
thật. Luật 91/2025/QH15 Điều 26 khoản 1 điểm a đòi đồng ý với thông tin sức khỏe, trừ trường hợp ở Điều 19 khoản 1
(`docs/minh-bach/tu-phan-loai-ai.md`, mục Căn cứ).

| Lúc xử lý | Căn cứ có thể dùng (Luật 91/2025/QH15) | Điểm còn phải hỏi |
|---|---|---|
| Xã lập sổ trước mùa lũ | Đồng ý của người có tên (Điều 26 khoản 1), hoặc phục vụ hoạt động của cơ quan nhà nước theo quy định của pháp luật (Điều 19 khoản 1 điểm c) | Văn bản nào giao xã lập danh sách này; có dùng lại được danh sách bảo trợ xã hội không |
| Đang có lũ, tìm hộ mất liên lạc | Bảo vệ tính mạng, sức khỏe trong trường hợp cấp bách (Điều 19 khoản 1 điểm a) | Xã phải chứng minh được tình huống cấp bách |
| Sau đợt lũ | Không có căn cứ sẵn để giữ tiếp | Thời hạn xóa |

**Điều kiện mở khóa danh sách thật** (cần đủ cả năm):

1. Có một xã đồng ý bằng văn bản và nêu căn cứ cho từng cờ (Q1).
2. Có thỏa thuận xử lý dữ liệu giữa xã và đội trước khi nhận tệp (Luật 91/2025/QH15 Điều 37 khoản 2 điểm a).
3. Bản đánh giá tác động có dòng cho sổ hộ và được Vai A duyệt. Đến 24/12/2026 `docs/minh-bach/dpia.md` chưa có dòng nào cho
   lớp `Household`; việc duyệt là F28 T034.
4. Chính sách lưu giữ có thời hạn và lệnh xóa cho sổ hộ. Bản nháp `docs/minh-bach/chinh-sach-luu-giu.md` chưa có dòng này.
5. Hệ thống chạy ở chế độ đăng nhập (`CUUNAN_AUTH_MODE=login`), để người dùng chỉ thấy hộ của xã mình
   (`backend/tests/test_auth_scope_households.py`).

Trước khi đủ năm điều kiện, sổ hộ chỉ nhận dữ liệu tổng hợp.
