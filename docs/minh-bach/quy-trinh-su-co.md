# Quy trình xử lý sự cố AI và sự cố dữ liệu cá nhân

> Claude soạn ngày 23/12/2026 cho F28 T072. **Vai A duyệt như bản nháp ngày 23/12/2026, qua câu hỏi**, gồm các mốc nội bộ
> trong bảng và mốc 72 giờ báo sự cố AI nghiêm trọng. Mốc 72 giờ thông báo vi phạm dữ liệu cá nhân là của luật. Cách hiểu
> "sự cố nghiêm trọng" dưới đây vẫn chờ Chính phủ quy định ngưỡng. Quy trình áp dụng khi Kairos chạy thí điểm với một Ban Chỉ huy thật. Demo dùng dữ liệu tổng hợp nên không
> phát sinh nghĩa vụ báo cáo.

## Căn cứ

Claude đã đọc toàn văn hai điều luật dưới đây; Vai A chưa tự đọc.

- **Luật 134/2025/QH15 Điều 12** (sự cố AI):
  - khoản 1: mọi bên phải kịp thời phát hiện, khắc phục sự cố có thể gây tổn hại;
  - khoản 2, khi có sự cố nghiêm trọng:
    - nhà phát triển, nhà cung cấp phải khẩn trương khắc phục, tạm dừng hoặc thu hồi hệ thống, và thông báo cơ quan có
      thẩm quyền (điểm a);
    - bên triển khai và người sử dụng phải ghi nhận, thông báo kịp thời và phối hợp khắc phục (điểm b);
  - khoản 4: báo cáo qua cổng thông tin điện tử một cửa về trí tuệ nhân tạo.
- **Luật 91/2025/QH15 Điều 23** (vi phạm về bảo vệ dữ liệu cá nhân):
  - khoản 1: vi phạm có thể xâm phạm tính mạng, sức khỏe, danh dự, nhân phẩm, tài sản của chủ thể dữ liệu phải được báo
    cho cơ quan chuyên trách bảo vệ dữ liệu cá nhân chậm nhất 72 giờ kể từ khi phát hiện; bên xử lý phát hiện vi phạm
    thì báo ngay cho bên kiểm soát;
  - khoản 2: bên kiểm soát lập biên bản xác nhận vi phạm và phối hợp xử lý.

Vai trò theo `tu-phan-loai-ai.md`, mục "Phạm vi và vai trò" (giả định khi thí điểm; Vai A duyệt quy trình với giả định này):
- đội phát triển Kairos là nhà phát triển, nhà cung cấp, và bên xử lý dữ liệu cá nhân theo hợp đồng;
- Ban Chỉ huy dùng Kairos là bên triển khai, và là bên kiểm soát dữ liệu cá nhân.

## Thế nào là sự cố

- **Sự cố AI:** hệ thống đề xuất sai hàng loạt hoặc sai theo một kiểu lặp lại; ví dụ:
  - xếp P3 cho nhiều tin có dấu hiệu nguy hiểm tính mạng;
  - gộp nhầm hai hộ khác nhau;
  - đề xuất điều động vào vùng đã biết là ngập sâu.

  Một đề xuất sai đơn lẻ mà người duyệt đã sửa thì chưa phải sự cố: đó là việc hằng ngày của bàn trực, và lần sửa nằm
  trong nhật ký.
- **Sự cố nghiêm trọng** (Luật 134 Điều 12 khoản 2): sự cố đã hoặc có thể làm chậm cứu một người đang nguy hiểm tính
  mạng. Luật chưa định nghĩa ngưỡng này; Chính phủ sẽ quy định (Điều 12 khoản 5). Đây là cách hiểu của quy trình, chờ văn bản đó.
- **Vi phạm dữ liệu cá nhân:** số điện thoại, tên, vị trí của người dân bị lộ, bị gửi ra ngoài trái `dpia.md`, mục
  "Luồng dữ liệu ra ngoài", hoặc bị dùng sai mục đích (Luật 91 Điều 23 khoản 3).

## Các bước

| Bước | Ai làm | Kênh hoặc chức năng | Mốc thời gian | Kiểm thử |
|---|---|---|---|---|
| Phát hiện và báo người chỉ huy ca trực | bất kỳ ai thấy: cán bộ trực, thành viên đội cứu hộ, quản trị | gọi điện hoặc nói trực tiếp với người chỉ huy ca trực | ngay khi thấy | không dựa vào chức năng |
| Dừng tự động hóa | cán bộ trực hoặc người chỉ huy; đội trưởng đội cứu hộ không bấm được | nút dừng trên bàn trực (`POST /api/automation/stop`, ghi lý do); mô hình ngừng được gọi, máy ngừng tự đề xuất, mọi tin mới vào hàng người duyệt | ngay, không chờ xác minh nguyên nhân | `backend/tests/test_human_review.py::test_kill_switch_stop_rules`, `backend/tests/test_human_review.py::test_kill_switch_stops_llm_and_proposals` |
| Hạ chế độ vận hành về OFFLINE nếu nghi lỗi từ mô hình đám mây hoặc dịch vụ bản đồ trực tuyến | cán bộ trực hoặc người chỉ huy (POL-013) | chức năng đổi chế độ, ghi lý do; ở OFFLINE backend không mở kết nối ra ngoài máy | ngay sau khi dừng tự động hóa | `backend/tests/test_mode_api.py::test_desk_officer_can_lower_the_mode` |
| Rà lại các quyết định máy đã đề xuất từ lúc nghi có sự cố | cán bộ trực | hàng người duyệt; hạ P1 phải ghi lý do và tên người hạ | trong ca trực đang diễn ra | `backend/tests/test_human_review.py::test_downgrade_p1_with_reason_logs_human_actor` |
| Giữ bằng chứng: kiểm chứng nhật ký quyết định | quản trị | `python tools/verify_ledger.py <tệp nhật ký>` chạy độc lập với mã sản phẩm; chỉ ra số thứ tự bản ghi đầu tiên bị sửa | trong 24 giờ kể từ khi phát hiện | `backend/tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120` |
| Báo đội phát triển (bên triển khai báo nhà cung cấp) | người chỉ huy | điện thoại và văn bản tới đầu mối kỹ thuật của đội phát triển ghi trong biên bản bàn giao thí điểm | trong 24 giờ kể từ khi phát hiện | không dựa vào chức năng |
| Đội phát triển báo Ban Chỉ huy khi chính đội phát hiện vi phạm dữ liệu cá nhân (bên xử lý báo bên kiểm soát, Luật 91 Điều 23 khoản 1) | đội phát triển | điện thoại tới người chỉ huy, sau đó văn bản | ngay khi phát hiện, để Ban Chỉ huy còn trọn 72 giờ | không dựa vào chức năng |
| Khắc phục kỹ thuật: sửa, tạm dừng hẳn hoặc thu hồi phiên bản | đội phát triển | bản sửa đi kèm kiểm thử hồi quy tái hiện lỗi; phiên bản mới ghi vào nhật ký như mọi lần đổi luật | bắt đầu ngay khi nhận báo; sự cố nghiêm trọng thì giữ tự động hóa dừng cho tới khi có bản sửa | không dựa vào chức năng |
| Báo cơ quan có thẩm quyền về sự cố AI nghiêm trọng (Luật 134 Điều 12 khoản 2 điểm a) | đội phát triển (nhà cung cấp), với xác nhận của Ban Chỉ huy (bên triển khai) | cổng thông tin điện tử một cửa về trí tuệ nhân tạo (Điều 12 khoản 4) | trong 72 giờ kể từ khi phát hiện (luật ghi "khẩn trương", chưa có số giờ; Vai A chọn 72 giờ cho trùng mốc dữ liệu cá nhân) | không dựa vào chức năng |
| Lập biên bản xác nhận vi phạm dữ liệu cá nhân (Luật 91 Điều 23 khoản 2) | người chỉ huy (bên kiểm soát), đội phát triển phối hợp | văn bản; ghi thời điểm phát hiện, dữ liệu bị ảnh hưởng, số người, biện pháp đã làm | trước khi gửi thông báo vi phạm | không dựa vào chức năng |
| Thông báo vi phạm dữ liệu cá nhân cho cơ quan chuyên trách bảo vệ dữ liệu cá nhân (Luật 91 Điều 23 khoản 1) | người chỉ huy (bên kiểm soát) | theo mẫu và kênh của nghị định hướng dẫn (Điều 23 khoản 5; NĐ 356/2025/NĐ-CP, Claude chưa đọc) | chậm nhất 72 giờ kể từ khi phát hiện | không dựa vào chức năng |
| Bật lại tự động hóa | chỉ người chỉ huy (POL-024); hệ thống, mô hình, cán bộ trực, quản trị đều không bật được | nút bật lại, ghi lý do; tin tồn đọng giữ nguyên quyết định người đã ra | sau khi nguyên nhân rõ và đã có bản sửa hoặc biện pháp tạm | `backend/tests/test_human_review.py::test_only_commander_resumes_automation` |
| Rút kinh nghiệm | đội phát triển và Ban Chỉ huy | thêm ca vào bộ ca đánh giá `eval/` và một dòng vào mục "Rủi ro mở" của `dpia.md` hoặc mục "Việc chưa xác minh" của `tu-phan-loai-ai.md` | trong 7 ngày sau khi đóng sự cố | không dựa vào chức năng |

## Chưa xác minh

- Tên cơ quan chuyên trách bảo vệ dữ liệu cá nhân, mẫu thông báo và kênh nộp. Nghị định hướng dẫn chưa được đọc.
- Cổng thông tin điện tử một cửa về trí tuệ nhân tạo đã vận hành chưa, và địa chỉ của nó.
- Ngưỡng "sự cố nghiêm trọng": Chính phủ chưa quy định, hoặc Claude chưa tìm thấy văn bản quy định.
- Đầu mối kỹ thuật của đội phát triển trong thí điểm: điền khi có biên bản bàn giao. Không ghi tên hay số điện thoại thật
  vào repo.
