# Biên bản tập trả lời câu hỏi pháp lý: bản chuẩn bị

Dùng cho F28 T071 và SC-007. Claude soạn ngày 23/12/2026. **Vai A (Minh) chưa tập.**

SC-007 đòi Vai A trả lời được mọi câu hỏi pháp lý trong bộ hỏi–đáp giả bằng cách chỉ tới một mục cụ thể của gói. Bản
này chuẩn bị cho lần tập: mỗi câu đã có mục để chỉ tới và ý chính lấy từ mục đó. Câu nào gói chưa trả lời được thì ghi
khoảng hở và việc mới. Kết quả từng lần tập ghi ở mục cuối.

Hai nguồn câu hỏi:

- báo cáo dự án `reports/Nâng cấp Aegis cho SSIIC 2026.md`, mục 12 (nguồn SC-007 nêu);
- bộ hỏi–đáp vấn đáp của đội, `docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md`, các câu có nội dung pháp lý.

## Câu hỏi pháp lý của báo cáo dự án mục 12

| Câu | Câu hỏi | Mục của gói để chỉ tới | Ý chính | Khoảng hở |
|---|---|---|---|---|
| 1 | Đây có phải là chép Aegis không? | `docs/KHAI-BAO-SU-DUNG-AI.md`, mục 5 "Công trình tham khảo (không sao chép mã)" | Aegis là nguồn cảm hứng ý tưởng, được khai báo; không dùng mã, giao diện, dữ liệu hay thuật ngữ riêng; repo Aegis không có giấy phép; lịch sử Git từ ngày đầu | không |
| 2 | Sao không để AI tự quyết cho nhanh? | `tu-phan-loai-ai.md`, mục "Biện pháp giám sát của con người" | Luật 134/2025/QH15 Điều 27 khoản 2: trong quản lý nhà nước, hệ thống không thay thẩm quyền và trách nhiệm của người quyết định. Người chỉ huy duyệt mọi lệnh điều động (POL-004); chỉ người được hạ P1 (POL-001); mỗi biện pháp dẫn tới một kiểm thử có thật | không |
| 3a | Nếu AI xếp sai và có người chết, ai chịu trách nhiệm? | `tu-phan-loai-ai.md`, mục "Phạm vi và vai trò" và mục "Biện pháp giám sát của con người"; `quy-trinh-su-co.md`, mục "Các bước" | Đội là nhà phát triển, khi đưa vào dùng là nhà cung cấp; Ban Chỉ huy là bên triển khai (Luật 134 Điều 3). Người quyết định giữ trách nhiệm quyết định (Điều 27 khoản 2). Nhà cung cấp chịu nghĩa vụ quản lý rủi ro và xử lý sự cố (Điều 12, Điều 14) | Đã có bản nháp quy trình xử lý sự cố (T072), Vai A chưa duyệt: ai dừng tự động hóa, ai báo ai, báo cơ quan có thẩm quyền và báo vi phạm dữ liệu trong 72 giờ. Còn mở: tên cơ quan chuyên trách và kênh nộp, xem mục "Chưa xác minh" của quy trình |
| 3b | Xử lý số điện thoại, vị trí không cần đồng ý có hợp pháp không? | `dpia.md`, cột "Cơ sở pháp lý" của mục "Trường dữ liệu"; `chinh-sach-luu-giu.md`, mục "Bảng lưu giữ"; kênh phản ánh: `../../specs/028-transparency-pack/contracts/kenh-phan-anh.md` | Luật 91/2025/QH15 Điều 19 khoản 1 điểm a: bảo vệ tính mạng, sức khỏe trong trường hợp cấp bách; điểm c cho việc của Ban Chỉ huy. Dữ liệu cá nhân xóa 30 ngày sau khi đóng sự vụ (Vai A duyệt 23/12/2026, chưa thực thi trong mã). Không đưa dữ liệu cá nhân thật ra nước ngoài (`dpia.md`, mục "Luồng dữ liệu ra ngoài") | Đã có kênh phản ánh trong hệ thống (T073): tin bắt đầu bằng "phản ánh" vào hàng riêng cho chỉ huy và quản trị, hạn phản hồi 2 ngày làm việc. Màn hình hàng phản ánh chưa có (Vai D), nên khi tập nói rõ phần nào đã chạy. Còn mở: điểm a buộc chứng minh trường hợp cấp bách; điểm c phụ thuộc Ban Chỉ huy có phải cơ quan nhà nước không (`tu-phan-loai-ai.md`, mục "Việc chưa xác minh") |
| 4 | Dữ liệu demo lấy từ đâu, có phải bịa không? | `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md`; `dpia.md`, khối trạng thái đầu trang | Dữ liệu tổng hợp, nói rõ là tổng hợp; số dạng 0900000xxx; không có tin thật của người thật | Báo cáo mục 12 câu 4 nói "hai người gán nhãn độc lập, có hệ số kappa". Việc này chưa làm: mục lục gói ghi nhãn kịch bản chưa được hai người rà. Khi tập, không nói đã có kappa. Việc đã có ở F24, không tạo việc mới |
| 15 | Đội dùng AI viết code bao nhiêu? Có vi phạm thể lệ không? | `docs/KHAI-BAO-SU-DUNG-AI.md`, mục 2 "Mã nguồn" và mục 4 "Phụ thuộc và giấy phép"; `phu-thuoc.md` | Mỗi lần dùng AI đáng kể có một dòng: công cụ, phần việc, người rà. `backend/tests/test_khai_bao.py` đối chiếu khai báo với mã. Bảng phụ thuộc có mã SPDX cho mọi gói, 0 gói cấm, và CI kiểm | Nhiều dòng khai báo ghi "Minh chưa rà". Đó là việc rà, gói vẫn trả lời được câu hỏi |

Câu 5 đến 14 của mục 12 không hỏi về pháp lý: kỹ thuật, chi phí, nguồn tiền, thị trường, độ chính xác.

## Câu hỏi pháp lý trong bộ hỏi–đáp vấn đáp của đội

| Câu | Câu hỏi | Mục của gói để chỉ tới | Ghi chú khi tập |
|---|---|---|---|
| 20 | Dữ liệu cá nhân và API nước ngoài xử lý thế nào? Có hợp pháp không? | `dpia.md`, mục "Luồng dữ liệu ra ngoài" và cột "Cơ sở pháp lý" | Câu trả lời trong bộ hỏi–đáp viết "đội mới đọc luật qua trang luật sư". Từ 23/12/2026, Claude đã đọc toàn văn Luật 91 (`tu-phan-loai-ai.md`, mục "Căn cứ"), nhưng Vai A chưa tự đọc. Khi tập, nói đúng mức này |
| 21 | Theo Luật AI, sản phẩm có thuộc nhóm rủi ro cao không? | `tu-phan-loai-ai.md`, mục "Mức rủi ro tự xếp" | Đã sửa ngày 23/12/2026: bỏ mốc chuyển tiếp 1/3/2027 vì không áp dụng cho hệ thống chưa đưa vào sử dụng |
| 25 | Dùng mã nguồn mở với giấy phép nào? Có rủi ro bản quyền không? | `phu-thuoc.md`; `giay-phep-anh-xa.json`, danh sách ngoại lệ | Câu trả lời trong bộ hỏi–đáp dẫn số đếm ngày 10/12/2026 (64 gói Python, 2 gói MPL-2.0). Số hiện tại ở `phu-thuoc.md`: 92 gói Python, 715 gói Node, 31 gói cần duyệt đều có lý do; trong đó có GSAP (điều khoản riêng của Webflow) và 14 gói sharp có LGPL-3.0-or-later |
| 29 | Bản đồ có hiện Hoàng Sa, Trường Sa với nhãn sai không? | `ghi-cong.md`, mục "Rủi ro chủ quyền" | không |
| 36 | Ý tưởng có lấy từ dự án đã đạt giải không? | `docs/KHAI-BAO-SU-DUNG-AI.md`, mục 5 | Như câu 1 của báo cáo |
| 37 | Đội dùng AI viết mã bao nhiêu? Các bạn có hiểu mã không? | `docs/KHAI-BAO-SU-DUNG-AI.md`, mục 2 | Như câu 15 của báo cáo. Phần "có hiểu mã không" không thuộc gói: mỗi thành viên tự giải thích mô-đun của mình |
| 38 | Hệ thống có gửi gì ra ngoài không? | `dpia.md`, mục "Luồng dữ liệu ra ngoài" | không |

## Việc mới

- **T072** (Vai A): quy trình xử lý sự cố AI và sự cố dữ liệu cá nhân. Claude soạn `quy-trinh-su-co.md` ngày 23/12/2026; Vai A duyệt như bản nháp cùng ngày, qua câu hỏi.
  - Ai phát hiện, ai tạm dừng tự động hóa (POL-024), ai báo ai.
  - Thông báo cơ quan có thẩm quyền theo Luật 134/2025/QH15 Điều 12 khoản 2.
  - Thông báo vi phạm dữ liệu cá nhân trong 72 giờ theo Luật 91/2025/QH15 Điều 23 khoản 1.
- **T073** (Vai A): cơ chế tiếp nhận và xử lý phản ánh, kiến nghị của người có dữ liệu bị xử lý, theo Luật 91/2025/QH15
  Điều 19 khoản 2 điểm d.
  - Nêu kênh nhận, ai trả lời và trong bao lâu.
  - Chưa có kênh thì ghi "chưa có" và giao tính năng, không viết như đã có.
  - Vai A chọn làm kênh trong hệ thống ngày 23/12/2026; backend đã có (`../../specs/028-transparency-pack/contracts/kenh-phan-anh.md`), màn hình chờ Vai D.

## Các lần tập

| Ngày | Người hỏi | Câu đã hỏi | Chỉ đúng mục | Ghi chú |
|---|---|---|---|---|
| chưa tập | | | | |
