# Ánh xạ tiêu chí chấm Vòng Loại sang báo cáo

Nguồn tiêu chí: phiếu chấm Vòng Loại (`origin/docs/cap-nhat-context-tb2:docs/HUIT-SSIIC-2026/source/phieu-cham-vong-loai-raw.md`),
5 nhóm × 2 tiêu chí con × 10 điểm = 100 điểm. Phần 1 là bảng sẽ in trong báo cáo (Bảng 0.1, cuối mục "4. Cấu trúc báo
cáo" của Mở đầu). Phần 2 là bản chi tiết cho người viết và người rà: mỗi tiêu chí con có "điểm chạm" (thứ giám khảo chỉ
ra được trên trang) và cách tự kiểm.

## 1. Bảng in trong báo cáo

Câu dẫn đặt ngay trước bảng (người viết Mở đầu dùng nguyên văn hoặc sửa nhẹ): "Bảng 0.1 cho biết nội dung ứng với từng
tiêu chí con của phiếu chấm Vòng Loại nằm ở mục nào của báo cáo."

Bảng 0.1: Ánh xạ tiêu chí chấm Vòng Loại sang các mục của báo cáo

| Tiêu chí | Nội dung được chấm | Mục chính trong báo cáo | Mục bổ trợ |
|---|---|---|---|
| 1.1 | Bài toán, nhu cầu người sử dụng, tính cấp thiết | Mở đầu 1; 1.2.2; 1.2.3 | 1.1; 2.1 |
| 1.2 | Hiện trạng, mục tiêu, phạm vi | 1.2; Mở đầu 2 và 3 | 1.5; Kết luận 2 |
| 2.1 | Tính thông minh: tự động hóa, phân tích, dự đoán, đề xuất, tối ưu, hỗ trợ quyết định | 2.8 (Bảng 2.6); 3.2 | 4.3; 4.4.2 |
| 2.2 | Tính mới, khác biệt, sáng tạo so với giải pháp hiện có | 1.3; 1.5 (Bảng 1.2) | 3.5; 3.6; Kết luận 1 |
| 3.1 | Chất lượng phân tích, thiết kế; kiến trúc và công nghệ phù hợp | Chương 2; 3.1–3.4 | 3.7; 3.9 |
| 3.2 | Mức hoàn thiện chức năng, giao diện, đáp ứng nghiệp vụ, độ ổn định, bảo mật | 4.3; 4.4; 3.5; 3.6; 3.8 | 2.4; Bảng 5.1 |
| 4.1 | Khả năng triển khai thực tế, giá trị ứng dụng | 3.9; Kết luận 4.3 và 4.4 | 1.1; 2.1 |
| 4.2 | Khả năng hoàn thiện, mở rộng, định hướng phát triển | Kết luận 3 và 4 | 3.9; 4.2 |
| 5.1 | Chất lượng báo cáo, thuyết trình, demo | Toàn bộ báo cáo; 4.5 | Danh mục hình, bảng, tài liệu tham khảo |
| 5.2 | Vấn đáp, bảo vệ giải pháp, làm chủ sản phẩm | 4.4.2 (giới hạn đo); 4.6; Kết luận 3 | Bảng 3.1 (lý do chọn công nghệ) |

Ghi chú cho người dựng: số mục trong bảng theo `outline.md`; khi dựng xong, đối chiếu lại số mục, số bảng và sửa bảng
này nếu tiêu đề hay thứ tự đã đổi. Trong bảng, "Mở đầu 1" là mục "1. Giới thiệu" của Mở đầu; "Kết luận 4.3" là mục
con 4.3 của phần Kết luận.

## 2. Bản chi tiết cho người viết và người rà

| Tiêu chí | Điểm chạm phải có trên trang | Mục, hình, bảng | Bằng chứng (nguồn, tệp) | Câu tự kiểm của người rà |
|---|---|---|---|---|
| 1.1 Bài toán, nhu cầu, cấp thiết | (1) Số liệu thiệt hại có nguồn: 484 người, 104.733 tỷ đồng năm 2025 [1]. (2) Cảnh cụ thể: hàng trăm lời cầu cứu dưới fanpage, người trên mái nhà 16 tiếng [3]. (3) Người dùng có tên chức danh: Ban Chỉ huy PTDS cấp xã do Chủ tịch UBND xã làm trưởng ban [8]. (4) "Vì sao bây giờ": 3.321 xã sau sắp xếp, cán bộ không chuyên trách [7, 9]; Luật AI hiệu lực [10, 39]. (5) Chỗ nghẽn là khâu xử lý tin, không phải kênh nhận tin [5, 6, 16] | Mở đầu 1; 1.2.2; 1.2.3 (Bảng 1.1); Hình 1.1 | `docs/DE-AN-SAN-PHAM.md` mục 2.1–2.3; `09-bao-cao-ngan.md` mục 1 | Đọc riêng Mở đầu 1, giám khảo có trả lời được "ai cần, cần đến mức nào, vì sao bây giờ" không? Mọi con số có [n] không? |
| 1.2 Hiện trạng, mục tiêu, phạm vi | (1) Quy trình hiện nay vẽ thành hình, nói rõ dựng lại từ báo chí, đội chưa quan sát trực tiếp. (2) Mục tiêu M1–M6 đo được. (3) Phạm vi làm và **không** làm (không thay 112/113, không tự điều động, không cào mạng xã hội, không phát cảnh báo đại chúng, không dữ liệu thật). (4) Bảng kết quả so với mục tiêu ở Kết luận | Mở đầu 2, 3; 1.2; Hình 1.1; Bảng 5.1 | `docs/kien-truc/README.md` mục 1 (đoạn "không làm"); `docs/FEATURES.md` mục 2 | Mỗi mục tiêu M có dòng tương ứng trong Bảng 5.1 với "Đạt / Một phần / Chưa"? |
| 2.1 Tính thông minh | Bảng 2.6 ánh xạ sáu khả năng của tiêu chí (tự động hóa, phân tích, dự đoán, đề xuất, tối ưu hóa, hỗ trợ quyết định) sang thành phần cụ thể; công thức U và sàn P1; gộp trùng có lý do; VROOM theo tầng; giải địa danh cũ–mới; số đo S1 kèm giới hạn | 2.8 (Bảng 2.6, 2.7; Hình 2.4); 3.2 (Hình 3.2); Hình 4.3, 4.4, 4.6; Bảng 4.3 | `backend/src/cuunan/triage/scoring.py`, `fusion/dedup.py`, `geo/`, `dispatch/solver.py`; `wf-chot-journal.json` | Phần "dự đoán" có nói thật là lớp dự báo nguy cơ theo xã (F22) mới là kế hoạch, còn tiêu chí R đang lấy từ vùng ngập minh họa không? |
| 2.2 Tính mới, khác biệt | Bảng 1.2 so sánh 7 giải pháp (tổng đài 112/113, bản đồ SOS Zalo, nền tảng tình nguyện, PetaBencana và SOCDA, Spectee, trợ lý AI tổng đài 911, sản phẩm của nhóm) theo 5 nhóm năng lực; năm điểm khác biệt nêu rõ ở 1.5; dự án truyền cảm hứng nhắc đúng một lần ở 1.3.3 (không đưa vào Bảng 1.2), nói rõ khác gì và không tái sử dụng gì | 1.3; 1.5 (Bảng 1.2); 3.5; 3.6 | `docs/DE-AN-SAN-PHAM.md` mục 2.4, 6.1; `docs/KHAI-BAO-SU-DUNG-AI.md` mục 5 | Có câu nào nói "đầu tiên", "duy nhất" mà không chứng minh được không? (phải bỏ) |
| 3.1 Phân tích, thiết kế, kiến trúc, công nghệ | Use case, yêu cầu chức năng và phi chức năng, máy trạng thái 16 trạng thái 26 chuyển, bất biến I1–I7, kiến trúc có hình, ERD, API, lý do chọn từng công nghệ gắn ADR và giấy phép | Chương 2; 3.1–3.4; Hình 2.1–2.4, 3.1–3.3; Bảng 2.1–2.5, 3.1, 3.2 | `docs/kien-truc/README.md`; `docs/adr/0001…0008`; `infra/db/schema.sql` | Mỗi lựa chọn công nghệ trong Bảng 3.1 có cột "lý do" và "phương án đã loại" không? |
| 3.2 Hoàn thiện, giao diện, nghiệp vụ, ổn định, **bảo mật** | 8 ảnh màn hình thật; 721 ca pytest, 142 ca web, 2 ca đầu–cuối; kiểm toán OFFLINE 0 kết nối ra ngoài; POL-004 chặn cán bộ trực (ảnh); chuỗi băm hợp lệ (ảnh); tách số điện thoại; phân quyền kiểm ở backend (401/403); nói thẳng chưa có đăng nhập | 4.3 (Hình 4.1–4.8); 4.4; 3.5; 3.6; 3.8 (Bảng 3.5); 2.4 (Bảng 2.4) | `wf-chot-journal.json` khóa `socket_audit`; `backend/tests/…`; `docs/POLICY.md`; `web/README.md` mục "Danh tính và vai trò" | Bảo mật có đủ bốn ý: ai được làm gì, dữ liệu cá nhân ở đâu, cái gì rời máy, làm sao biết nhật ký không bị sửa? |
| 4.1 Triển khai thực tế, giá trị ứng dụng | Mô hình nút biên cấp xã (máy mini hoặc laptop, UPS, router 4G); người dùng, người chi trả tiềm năng; chi phí ước tính [Mục tiêu] có nguồn đơn giá; pháp lý (Luật BVDLCN, NĐ 356, Luật AI, lưu trữ trong nước); giá trị cho bàn trực, chỉ huy, đội, người dân | 3.9 (Hình 3.5); Kết luận 4.3, 4.4 (Bảng 5.3) | `docs/DE-AN-SAN-PHAM.md` mục 10.1, 10.3, 10.4, 9.1 | Mọi con số chi phí có nhãn [Mục tiêu] và tỷ giá giả định 26.000 đ/USD không? Có câu "đội chưa có khách hàng" không? |
| 4.2 Hoàn thiện, mở rộng, định hướng | Lộ trình GĐ1 (13/12/2026–07/01/2027) theo tuần, GĐ2 chế độ bóng, GĐ3 có người duyệt; điều kiện dừng; 28 tính năng F01–F28 đã có đặc tả theo Spec Kit; điểm mở rộng (kênh Zalo/SMS/tổng đài, giọng nói, Postgres, bàn cấp tỉnh, kết nối 112/113) | Kết luận 3, 4.1, 4.2 (Bảng 5.2); 3.9; 4.2 | `HUIT-speckit` nhánh `spec/nhap-cho-tien`: `specs/README.md` mục 5; `docs/FEATURES.md` | Mỗi bước lộ trình có tiêu chí xong (cổng) không? |
| 5.1 Báo cáo, thuyết trình, demo | Đúng thứ tự biểu mẫu; mỗi hình, bảng được nhắc trước khi xuất hiện; danh mục ký hiệu ba cột; tài liệu tham khảo theo mẫu có ngày truy cập; kịch bản demo hai phút và phương án dự phòng | Toàn bộ; 4.5 (Bảng 4.4) | `HUIT-demo/docs/HUIT-SSIIC-2026/08-runbook-demo.md`; `demo-assets/video/README.txt` | Có hình hay bảng nào không được nhắc trong văn bản không? Có [n] nào không có trong danh mục không? |
| 5.2 Vấn đáp, làm chủ sản phẩm | Lý do của từng quyết định (ADR); giới hạn tự nêu (số trong mẫu, ETA đường chim bay × 1,4, chưa đăng nhập, cắt đuôi nhật ký chưa phát hiện được); khai báo dùng AI và nguồn cảm hứng; phân vai A–E (không ghi tên) | 4.4.2; 4.6; Kết luận 3; Bảng 3.1 | `docs/KHAI-BAO-SU-DUNG-AI.md`; `10-hoi-dap-van-dap.md` | Mỗi giới hạn nêu trong báo cáo có câu trả lời tương ứng trong bộ hỏi–đáp 10 không? |
