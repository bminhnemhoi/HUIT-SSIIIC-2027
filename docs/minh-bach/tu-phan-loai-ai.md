# Hồ sơ tự phân loại hệ thống AI theo Luật Trí tuệ nhân tạo: bản nháp

Bản nháp cho F28 T041, T042 (AC-F28-15, FR-013). Soạn ngày 23/12/2026 trên nhánh `feat/f28-tu-phan-loai`. Claude soạn
và đối chiếu văn bản. **Vai A (Minh) duyệt qua câu hỏi ngày 23/12/2026 hai phần:** mức rủi ro tự xếp, và bốn chỗ sửa ở
mục "Hệ quả cho các tài liệu khác". Vai A chưa tự rà văn bản luật; các phần khác chưa duyệt. Hồ sơ hoàn chỉnh, đánh giá sự phù hợp, ký và thông báo cơ
quan có thẩm quyền thuộc GĐ2+, trước khi đưa hệ thống vào sử dụng thật (spec F28 mục Ngoài phạm vi).

Bản này không phải ý kiến tư vấn pháp lý. Mọi kết luận ở đây là cách đội hiểu văn bản, chờ người có chuyên môn xem.

Hai mức chắc chắn của nguồn dùng trong hồ sơ:

- **gốc**: đã đọc toàn văn của chính văn bản (tệp Word đăng lại trên trang pháp luật). Chưa đối chiếu với Công báo.
- **thứ cấp**: mới đọc bài tóm tắt, bản tin, hoặc trang trích từng điều qua công cụ đọc trang. Phải đọc bản gốc trước
  khi dùng làm căn cứ chính thức.

## Phạm vi và vai trò

Hệ thống được xếp: Kairos, trợ lý gom, gộp trùng, kiểm chứng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn cho Ban
Chỉ huy Phòng thủ dân sự cấp xã. Máy đề xuất, người quyết. Hiện chỉ chạy trên dữ liệu tổng hợp để thi; chưa đưa vào sử
dụng ở đơn vị nào.

Vai trò theo Luật 134/2025/QH15 Điều 3 và Luật 91/2025/QH15 Điều 2, khi thí điểm thật (giả định, chờ Vai A):

| Bên | Vai theo Luật 134/2025/QH15 | Vai theo Luật 91/2025/QH15 |
|---|---|---|
| Đội dự án | nhà phát triển (Điều 3 khoản 3); nhà cung cấp khi đưa hệ thống vào sử dụng dưới tên Kairos (khoản 4) | bên xử lý dữ liệu cá nhân theo hợp đồng (Điều 2 khoản 8) |
| Ban Chỉ huy Phòng thủ dân sự xã của đơn vị thí điểm | bên triển khai (khoản 5) | bên kiểm soát dữ liệu cá nhân (Điều 2 khoản 7) |
| Cán bộ trực, người chỉ huy, đội cứu hộ | người sử dụng (khoản 6) | không phải chủ thể của dữ liệu tin cứu nạn |
| Người dân gửi tin, người được báo hộ | người bị ảnh hưởng (khoản 7) | chủ thể dữ liệu cá nhân (Điều 2 khoản 5) |

## Mức rủi ro tự xếp

Lập kế hoạch như hệ thống **có rủi ro cao**. Đây là giả định mặc định của F28 (research.md, câu hỏi 2), chưa phải mức
pháp lý đã xác định. Vai A duyệt cách xếp này ngày 23/12/2026. Lúc duyệt, Vai A đã được báo rằng theo bản tin thứ cấp, sáu
lĩnh vực của Quyết định 33/2026/QĐ-TTg không có phòng thủ dân sự, và phụ lục chưa đọc.

### Lý do

1. Luật 134/2025/QH15 Điều 9 khoản 1 điểm a định nghĩa hệ thống có rủi ro cao là hệ thống "có thể gây thiệt hại đáng kể
   đến tính mạng, sức khỏe". Kairos xếp ưu tiên và đề xuất điều động cứu nạn. Một lỗi như bỏ sót ca P1, gộp nhầm hai hộ
   hay đề xuất sai đội có thể làm chậm việc cứu người.
2. Theo Nghị định 142/2026/NĐ-CP Điều 6 khoản 3 (thứ cấp), hệ thống chỉ ở mức rủi ro cao theo pháp luật khi có trong
   danh mục do Thủ tướng ban hành (Luật 134 Điều 13 khoản 4). Theo bản tin của Bộ Tư pháp (thứ cấp), danh mục ở Quyết
   định 33/2026/QĐ-TTg gồm sáu lĩnh vực: giáo dục; dân tộc và tôn giáo; y tế; ngân hàng; tố tụng; giao thông vận tải.
   Đội chưa thấy mục nào về phòng thủ dân sự, cứu nạn hay tiếp nhận cuộc gọi khẩn cấp. Tuy vậy, đội chưa đọc phụ lục,
   nên chưa loại trừ được (mục "Việc chưa xác minh").
3. Nếu không có trong danh mục, Kairos có thể ở mức trung bình. Lý do là hệ thống gửi tin tự động cho người dân, thuộc
   trường hợp ở Luật 134 Điều 9 khoản 1 điểm b và Nghị định 142/2026 Điều 9 (thứ cấp). Nếu không thuộc trường hợp đó,
   hệ thống ở mức thấp.
4. Theo trang trích Nghị định 142/2026 Điều 8 khoản 2 (thứ cấp), hệ thống chỉ phân tích, khuyến nghị và có cơ chế kỹ
   thuật bảo đảm con người giám sát thực chất thì không thuộc diện đề xuất đưa vào danh mục. Thiết kế "máy đề xuất,
   người quyết" của Kairos gần với trường hợp này. Điều đó chỉ đúng khi các biện pháp ở mục dưới thật sự chạy.
5. Đội vẫn tự áp nghĩa vụ của mức rủi ro cao (Luật 134 Điều 14), vì ba lẽ:
   - Bên triển khai là cơ quan nhà nước. Theo Luật 134 Điều 27 khoản 3, cơ quan vận hành hệ thống "có tác động đáng kể
     đến ... lợi ích công cộng" phải lập báo cáo đánh giá tác động gồm "bảo đảm khả năng giám sát, can thiệp của con
     người".
   - Theo Luật 134 Điều 10 khoản 2, nếu tích hợp thêm làm phát sinh rủi ro cao hơn thì phải phân loại lại.
   - Xếp lại sau khi đã triển khai thì đắt hơn làm từ đầu.

Mốc thời gian:

- Luật 134 có hiệu lực từ ngày 01/3/2026 (Điều 34).
- Thời hạn chuyển tiếp ở Điều 35 (12 hoặc 18 tháng) chỉ áp dụng cho hệ thống "đã được đưa vào hoạt động trước ngày Luật
  này có hiệu lực thi hành". Kairos chưa hoạt động, nên không được hưởng thời hạn này.
- Vì vậy hồ sơ phân loại phải có **trước khi đưa vào sử dụng** (Điều 10 khoản 1). Nếu ở mức trung bình hoặc cao, nhà
  cung cấp còn phải thông báo Bộ Khoa học và Công nghệ qua cổng một cửa trước khi đưa vào sử dụng (Điều 10 khoản 3).

## Căn cứ

| Văn bản | Điều khoản | Nội dung | Mức chắc chắn | Nguồn đã đọc |
|---|---|---|---|---|
| Luật 134/2025/QH15 (Luật Trí tuệ nhân tạo) | Điều 3 khoản 3–7 | định nghĩa nhà phát triển, nhà cung cấp, bên triển khai, người sử dụng, người bị ảnh hưởng | gốc | [bản Word, cổng phổ biến pháp luật Cần Thơ](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html); trùng nguyên văn với [bản Word của LuatVietnam](https://static3.luatvietnam.vn/uploaded/others/2025/12/25/luat-134-2025-qh15_2512152052.docx) |
| Luật 134/2025/QH15 | Điều 4 khoản 2 | "không thay thế thẩm quyền và trách nhiệm của con người. Bảo đảm duy trì sự kiểm soát và khả năng can thiệp của con người đối với mọi quyết định và hành vi của hệ thống" | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 7 khoản 4 | cấm "Cản trở, vô hiệu hóa hoặc làm sai lệch cơ chế giám sát, can thiệp và kiểm soát của con người" | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 9 khoản 1 điểm a, b, c | ba mức rủi ro; rủi ro cao là hệ thống "có thể gây thiệt hại đáng kể đến tính mạng, sức khỏe"; trung bình là hệ thống có thể gây nhầm lẫn khi người dùng không biết mình đang tương tác với AI | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 10 khoản 1, 2, 3 | nhà cung cấp tự phân loại trước khi đưa vào sử dụng, có hồ sơ cho mức trung bình và cao, thông báo Bộ Khoa học và Công nghệ qua cổng một cửa; bên triển khai phân loại lại khi tích hợp làm tăng rủi ro | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 11 khoản 1 | hệ thống "tương tác trực tiếp với con người được thiết kế và vận hành để người sử dụng nhận biết khi đang tương tác với hệ thống" | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 12 khoản 2 điểm b | bên triển khai và người sử dụng "có nghĩa vụ ghi nhận, thông báo kịp thời sự cố" nghiêm trọng | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 13 khoản 1, 4 | hệ thống rủi ro cao phải đánh giá sự phù hợp trước khi đưa vào sử dụng; Thủ tướng ban hành danh mục | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 14 khoản 1 điểm c, d; khoản 2 điểm b | hồ sơ kỹ thuật và "nhật ký hoạt động"; "khả năng giám sát và can thiệp của con người"; bên triển khai bảo đảm khả năng can thiệp khi sử dụng | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 21 | cơ chế thử nghiệm có kiểm soát; kết quả là căn cứ xem xét công nhận đánh giá sự phù hợp hoặc miễn, giảm nghĩa vụ | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 27 khoản 2, 3 | trong quản lý nhà nước và dịch vụ công, hệ thống "không thay thế thẩm quyền và trách nhiệm quyết định của người ra quyết định"; cơ quan vận hành lập báo cáo đánh giá tác động | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Luật 134/2025/QH15 | Điều 34; Điều 35 khoản 1 | hiệu lực từ 01/3/2026; thời hạn chuyển tiếp chỉ cho hệ thống đã hoạt động trước ngày đó | gốc | [như trên](https://pbgdpl.cantho.gov.vn/315_tu-sach-phap-luat/8566_134-2025-qh15-0.html) |
| Nghị định 142/2026/NĐ-CP (hướng dẫn Luật Trí tuệ nhân tạo) | Điều 6 khoản 3; Điều 8 khoản 1, 2; Điều 9 khoản 1 | mức cao là hệ thống có trong danh mục của Thủ tướng; tiêu chí đề xuất vào danh mục và trường hợp không đề xuất; mức trung bình là hệ thống ngoài danh mục có khả năng gây nhầm lẫn cho người dùng; ban hành 30/4/2026, hiệu lực 01/5/2026 | thứ cấp | trang trích từng điều trên hethongphapluat.com, đọc qua công cụ đọc trang; chưa đọc toàn văn và phụ lục |
| Quyết định 33/2026/QĐ-TTg (danh mục hệ thống AI có rủi ro cao) | chưa xác minh | ban hành 30/6/2026; sáu lĩnh vực: giáo dục, dân tộc và tôn giáo, y tế, ngân hàng, tố tụng, giao thông vận tải; theo trang thứ cấp, hiệu lực 15/8/2026 và có thời hạn chuyển tiếp cho hệ thống đã hoạt động trước ngày đó | thứ cấp | bản tin trên cổng Bộ Tư pháp (moj.gov.vn, 02/7/2026); trang thuộc tính văn bản trên thuviennhadat.vn; chưa đọc phụ lục |
| Luật 91/2025/QH15 (Luật Bảo vệ dữ liệu cá nhân) | Điều 2 khoản 1, 3, 7, 8 | dữ liệu cá nhân; dữ liệu nhạy cảm "thuộc danh mục do Chính phủ ban hành"; bên kiểm soát; bên xử lý | gốc | [bản Word của LuatVietnam](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx); chưa có bản thứ hai để đối chiếu |
| Luật 91/2025/QH15 | Điều 19 khoản 1 điểm a | không cần đồng ý "Để bảo vệ tính mạng, sức khỏe ... của chủ thể dữ liệu cá nhân hoặc người khác trong trường hợp cấp bách"; bên kiểm soát "có trách nhiệm chứng minh trường hợp này" | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 19 khoản 1 điểm b, c | không cần đồng ý để "giải quyết tình trạng khẩn cấp" (điểm b) và để "Phục vụ hoạt động của cơ quan nhà nước, hoạt động quản lý nhà nước theo quy định của pháp luật" (điểm c) | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 19 khoản 2 | khi xử lý không cần đồng ý phải có quy trình, biện pháp bảo vệ, đánh giá rủi ro, kiểm tra định kỳ và kênh tiếp nhận phản ánh | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 20 khoản 1 điểm c, khoản 2, khoản 6 điểm a | dùng "nền tảng ở ngoài lãnh thổ" để xử lý dữ liệu thu tại Việt Nam là chuyển xuyên biên giới; phải lập hồ sơ đánh giá tác động trong 60 ngày; cơ quan nhà nước có thẩm quyền được miễn | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 21 khoản 1, 6 | bên kiểm soát lập hồ sơ đánh giá tác động xử lý, gửi trong 60 ngày từ ngày đầu xử lý; cơ quan nhà nước có thẩm quyền được miễn | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 23 khoản 1 | thông báo vi phạm cho cơ quan chuyên trách "chậm nhất là 72 giờ kể từ khi phát hiện" | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 26 khoản 1 điểm a | thông tin sức khỏe cần đồng ý, "trừ trường hợp quy định tại khoản 1 Điều 19" | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 30 khoản 3, 4 | hệ thống AI phải có "phân quyền truy cập"; xử lý dữ liệu cá nhân bằng AI "phải thực hiện phân loại theo mức độ rủi ro" | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 37 khoản 2 điểm a | bên xử lý "Chỉ được tiếp nhận dữ liệu cá nhân sau khi có thỏa thuận, hợp đồng" với bên kiểm soát | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Luật 91/2025/QH15 | Điều 38 khoản 1, 2 | hiệu lực từ 01/01/2026; doanh nghiệp nhỏ, khởi nghiệp được chọn không làm Điều 21, 22 trong 5 năm, trừ khi "trực tiếp xử lý dữ liệu cá nhân nhạy cảm" | gốc | [như trên](https://static3.luatvietnam.vn/uploaded/others/2025/08/21/luat-91-2025-qh15_2108094942.docx) |
| Nghị định 356/2025/NĐ-CP (hướng dẫn Luật Bảo vệ dữ liệu cá nhân) | Điều 4 khoản 1 (chưa xác minh điểm) | danh mục dữ liệu cá nhân nhạy cảm; theo nguồn thứ cấp có tình trạng sức khỏe và vị trí chính xác | thứ cấp | issue #13 mục 6.3; F28 research.md R6; bản gốc trên vbpl.moj.gov.vn không tải được ngày 23/12/2026 (hết thời gian kết nối) |
| Nghị định 53/2022/NĐ-CP (hướng dẫn Luật An ninh mạng) | chưa xác minh | thời hạn lưu nhật ký hệ thống; theo nguồn thứ cấp là tối thiểu 12 tháng | thứ cấp | F28 research.md R8 |

## Biện pháp giám sát của con người

Mỗi dòng dẫn tới kịch bản chấp nhận hoặc kiểm thử đang có trong repo. `tools/transparency_pack.py`
(`self_classification_problems`) kiểm rằng mã kịch bản và tên kiểm thử có thật.

| Biện pháp | Căn cứ | Bằng chứng |
|---|---|---|
| Người chỉ huy duyệt mọi lệnh điều động; hệ thống và mô hình không tự giao nhiệm vụ (POL-004) | Luật 134 Điều 4 khoản 2, Điều 27 khoản 2 | AC-F18-01; `backend/tests/policy/test_pol_004_dispatch_approval.py::test_system_cannot_assign` |
| Chỉ con người, đúng vai và có lý do, được hạ mức P1 (POL-001) | Luật 134 Điều 4 khoản 2, Điều 14 khoản 1 điểm d | AC-F18-06; AC-F18-07; `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1` |
| Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm; mọi hành động được phép đều có bản ghi | Luật 134 Điều 14 khoản 1 điểm c | AC-F18-15; `backend/tests/test_ledger.py::test_tampering_is_detected` |
| Nhãn tin tự động ở cuối mọi tin gửi người dân | Luật 134 Điều 11 khoản 1 | `backend/tests/test_product_name.py::test_every_citizen_message_ends_with_the_named_footer`; `backend/tests/policy/test_pol_002_citizen_template.py::test_edge_missing_automated_footer_blocked` |
| Tin gửi người dân chỉ từ mẫu đã duyệt; tin ngoài mẫu chờ người (POL-002) | Luật 134 Điều 4 khoản 2 | `backend/tests/policy/test_pol_002_citizen_template.py::test_free_text_needs_human` |
| Hệ thống không tự loại sự vụ; chỉ cán bộ trực hoặc chỉ huy bác bỏ (POL-005) | Luật 134 Điều 4 khoản 2 | `backend/tests/policy/test_pol_005_no_auto_reject_life.py::test_system_cannot_reject_life_case` |
| Nút dừng tự động hóa; chỉ người chỉ huy bật lại, có lý do (POL-024) | Luật 134 Điều 7 khoản 4, Điều 14 khoản 2 điểm b | AC-F13-23; `backend/tests/policy/test_pol_024_automation_resume.py::test_commander_with_reason_allowed` |
| Không gửi số điện thoại, email chưa che tới mô hình đặt ở nước ngoài (POL-003) | Luật 91 Điều 20 khoản 1 điểm c | AC-F18-16; `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` |

## Đối chiếu bộ luật chính sách với hai luật (F18 T056)

Vai A duyệt kết quả rà ngày 23/12/2026. Kết luận, ba khoảng trống phải xử lý trước khi chạy thật và cột "Căn cứ" theo
điều khoản nằm ở `docs/POLICY.md`, mục "Rà soát pháp lý trước Chung kết (F18 T056)". POL-009 (không hứa giờ đến khi
đội chưa lên đường) không dựa vào điều luật nào, nên không có trong bảng.

| Luật chính sách | Điều khoản đội cho là gần nhất | Ghi chú |
|---|---|---|
| POL-001, POL-004, POL-005, POL-024 | Luật 134 Điều 4 khoản 2; Điều 7 khoản 4; Điều 27 khoản 2 | con người giữ quyền quyết định và quyền can thiệp |
| POL-002, POL-012 | Luật 134 Điều 11 khoản 1; Điều 4 khoản 2 | tin gửi người dân từ mẫu đã duyệt, có nhãn tin tự động |
| POL-003, POL-007 | Luật 91 Điều 20 khoản 1 điểm c; Điều 37 khoản 2 điểm a | giữ dữ liệu cá nhân thật trong nước; bên nhận phải có hợp đồng |
| POL-006 | Luật 134 Điều 27 khoản 2 | bản tin ra ngoài do người chỉ huy ký |
| POL-008, POL-010 | Luật 134 Điều 14 khoản 1 điểm a | kiểm chứng trước khi điều động là biện pháp quản lý rủi ro |
| POL-011, POL-013 | Luật 134 Điều 14 khoản 2 điểm a | vận hành đúng mục đích và phạm vi đã phân loại |
| POL-019 (thêm ngày 24/12/2026, sau lần rà trên; Vai A chưa rà) | Luật 134 Điều 4 khoản 2; Luật 91 Điều 37 khoản 2 điểm a | người chỉ huy duyệt từng thẻ; hiện chỉ gửi tới bàn 113 mô phỏng trong máy |

## Hệ quả cho các tài liệu khác

Vai A duyệt mục 1, 2, 3 ngày 23/12/2026 và Claude đã sửa cùng ngày. Mục 4 là lưu ý, không có chỗ sửa.

1. **DPIA, cột cơ sở pháp lý.**
   - 88 dòng ghi "xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản]". Nội
     dung khớp Luật 91 Điều 19 khoản 1 điểm a.
   - 34 dòng lấy Luật 134/2025/QH15 làm cơ sở xử lý dữ liệu cá nhân.
     - Cơ sở xử lý không cần đồng ý nằm ở Luật 91 Điều 19 khoản 1. Với việc của Ban Chỉ huy, điểm gần nhất là điểm c.
     - Luật 134 Điều 14 khoản 1 điểm c là nghĩa vụ ghi nhật ký. Đó không phải cơ sở để xử lý dữ liệu cá nhân.
   - Đã sửa ở `dpia.md`: 88 dòng ghi điểm a; 34 dòng ghi điểm c. Với 28 dòng truy vết, mục đích dẫn Luật 134 Điều 14
     khoản 1 điểm c. Với 6 dòng phân quyền, mục đích dẫn Luật 91 Điều 30 khoản 3.
2. **Câu 21 của `docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md`** ghi "mốc làm hồ sơ là trước 1/3/2027".
   - Mốc chuyển tiếp chỉ dành cho hệ thống đã hoạt động trước khi văn bản có hiệu lực: Luật 134 Điều 35, và theo trang
     thứ cấp là cả Quyết định 33/2026.
   - Với Kairos, hồ sơ phân loại phải có trước khi đưa vào sử dụng.
   - Đã sửa câu 21.
3. **Cơ sở "tình trạng khẩn cấp" ở F37 và F28 research.** `specs/037-governed-learning-loop/research.md` ghi "Điều 19
   khoản 1, tình trạng khẩn cấp".
   - Trong Luật 91, "tình trạng khẩn cấp" là điểm b, gắn với việc giải quyết tình trạng khẩn cấp.
   - Bảo vệ tính mạng, sức khỏe trong trường hợp cấp bách là điểm a.
   - Chọn điểm a, giống `dpia.md`.
   - Đã sửa `specs/037-governed-learning-loop/research.md`, `spec.md` và `specs/042-citizen-companion/research.md`.
   - `docs/DE-AN-SAN-PHAM.md` mục ma trận tuân thủ chỉ tóm tắt cả điểm a và điểm b, không chọn cơ sở, nên giữ nguyên.
4. **Lớp dữ liệu nhạy cảm và miễn trừ.** Luật 91 Điều 38 khoản 2 không miễn đánh giá tác động cho bên trực tiếp xử lý
   dữ liệu nhạy cảm. Vì vậy khi thí điểm thật, đội không thể dựa vào miễn trừ cho doanh nghiệp khởi nghiệp.

## Việc chưa xác minh

- Phụ lục của Quyết định 33/2026/QĐ-TTg: chưa đọc. Chưa xác minh danh mục có mục nào về phòng thủ dân sự, phòng chống
  thiên tai, cứu nạn, cứu hộ, tiếp nhận cuộc gọi khẩn cấp hay điều phối lực lượng. Riêng lĩnh vực giao thông vận tải có
  31 hệ thống mà bản tin chỉ nêu vài ví dụ.
- Toàn văn Nghị định 142/2026/NĐ-CP: chưa đọc. Điều 6, 8, 9 mới đọc qua trang trích. Chưa xác minh hồ sơ phân loại phải
  gồm những gì và thủ tục thông báo qua cổng một cửa.
- Nghị định 356/2025/NĐ-CP: chưa xác minh danh mục dữ liệu cá nhân nhạy cảm có tình trạng sức khỏe và vị trí chính xác
  ở điểm nào. Chưa xác minh thành phần hồ sơ đánh giá tác động.
- Nghị định 53/2022/NĐ-CP: chưa xác minh điều khoản về thời hạn lưu nhật ký. Chưa xác minh nghị định này còn áp dụng sau
  Luật An ninh mạng 116/2025/QH15 hay không.
- Ban Chỉ huy Phòng thủ dân sự cấp xã có phải "cơ quan nhà nước có thẩm quyền" theo Luật 91 Điều 20 khoản 6 điểm a và
  Điều 21 khoản 6 hay không: chưa xác minh, cần ý kiến pháp lý. Câu trả lời quyết định bên triển khai có phải lập và
  gửi hồ sơ đánh giá tác động hay không.
- Bản Luật 91/2025/QH15 mới đọc từ một tệp Word của LuatVietnam. Chưa đối chiếu với Công báo hay cơ sở dữ liệu quốc gia
  về văn bản pháp luật.
- Hình thức thông báo và gắn nhãn do Chính phủ quy định chi tiết (Luật 134 Điều 11 khoản 6): chưa đọc văn bản quy định.
  Nhãn tin tự động hiện có có thể phải đổi theo văn bản đó.
