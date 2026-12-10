# Góp ý đề án HUIT SSIIC 2026

Rà soát cho [Issue #3](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/issues/3), ngày 10/12/2026. Căn cứ bản đề án trong PR #1 và bản demo tích hợp được mô tả ở PR #47.

## 1. Góp ý theo dòng cho PR #1

| Vị trí | Góp ý |
|---|---|
| [Đề án, dòng 8](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/docs/DE-AN-SAN-PHAM.md#L8) | **Đội đã nối thật với 112, 113 hoặc VNDMS chưa?** Câu định vị dễ khiến người đọc hiểu liên thông đã hoạt động. Đề nghị ghi rõ ngay trên slide đầu rằng bản Vòng Loại hỗ trợ bàn trực cấp xã. Liên thông là bước sau khi có thỏa thuận và hợp đồng dữ liệu. Bản CAP dùng để demo có trạng thái Exercise. [Runbook, mục 7](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/fix/gd0-ban-do-demo/docs/HUIT-SSIIC-2026/08-runbook-demo.md#L313) |
| [Đề án, dòng 154](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/docs/DE-AN-SAN-PHAM.md#L154) | **Mốc nào được tính vào thời gian tới lệnh?** Đề nghị khi báo TTO ghi rõ từ tin đầu tiên về sự vụ đến lúc người có quyền phê duyệt. Đếm riêng các ca P1 chưa có lệnh ở cuối lượt, vì loại chúng khỏi mẫu sẽ làm TTO trông tốt hơn. Giữ các mốc 10 và 30 phút ở dạng mục tiêu thí điểm. Đồng hồ phát nhanh của S1 chỉ phục vụ diễn tập. |
| [Đề án, dòng 1009](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/docs/DE-AN-SAN-PHAM.md#L1009) | **Hai hộ dùng chung một số liên lạc thì sao?** Khi trình bày gộp trùng, nên cho thấy một tình huống hai hộ cần giữ riêng. Nếu đưa chỉ số lên slide, ghi đủ precision và recall theo cặp (0,96 và 0,59 trong lần đo trên nhánh lõi hôm 10/12), kèm phạm vi là 77 tin tổng hợp đã dùng để chỉnh quy tắc, nhãn chưa có người rà. Để S2 giữ riêng cho đánh giá độc lập. [README nhánh lõi](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/756a361411fb3a765b8975db4bc05843fe34b8b7/README.md#L40) · [Thẻ dữ liệu S1](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/756a361411fb3a765b8975db4bc05843fe34b8b7/data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md) |
| [Đề án, dòng 1107](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/docs/DE-AN-SAN-PHAM.md#L1107) | **72 giờ ngoại tuyến và 8 giờ UPS đã đo ở đâu?** Đề nghị gắn nhãn [Mục tiêu thí điểm] ngay ở dòng này. Bằng chứng hiện có là chạy bản demo trên một laptop khi chặn kết nối Internet. Đo thời lượng pin, UPS và phục hồi trên thiết bị thí điểm là bước riêng. [Kết quả tích hợp](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/pull/47) |
| [Đề án, dòng 1399](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/docs/DE-AN-SAN-PHAM.md#L1399) | **Phần nào chắc chắn trình diễn kịp?** Chốt lời demo theo runbook. Dùng bộ quy tắc ngoại tuyến và form web, phát lại S1, cho chỉ huy duyệt điều động, xuất CAP Exercise. Đưa bot long polling, Gemma 4 trực tiếp và nhãn cached/live ra khỏi phạm vi cam kết trên sân khấu. [Runbook, phạm vi và khởi động](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/fix/gd0-ban-do-demo/docs/HUIT-SSIIC-2026/08-runbook-demo.md#L1) |
| [Báo cáo nghiên cứu, dòng 1060–1061](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/635f55d1e3d6c1830736bc6a6412fde792d38065/reports/N%C3%A2ng%20c%E1%BA%A5p%20Aegis%20cho%20SSIIC%202026.md#L1060-L1061) | **Vùng ngập và ETA trên màn hình lấy từ đâu?** Hai dòng đang nói lớp EMSR848 và tuyến tránh ngập tính sẵn. Sửa bảng phạm vi GĐ0 thành lớp ngập minh họa và ETA ước lượng từ đường chim bay nhân 1,4 cùng các giả định của demo. Trên sân khấu có thể cho thấy cơ chế bảo vệ khi chưa đủ thông tin: sự vụ chưa có đội vẫn hiện với lý do. [Runbook, các giới hạn](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/blob/fix/gd0-ban-do-demo/docs/HUIT-SSIIC-2026/08-runbook-demo.md#L318) |

## 2. Hai sản phẩm bổ sung và một điểm đối chiếu

| Sản phẩm | Phần đã xác minh từ nguồn công khai | Hàm ý với đề án |
|---|---|---|
| **iHanoi – Bản đồ mưa ngập**, Việt Nam | Mini app hiển thị mưa và độ sâu ngập từ mạng trạm giám sát của Hà Nội. Cổng iHanoi có mục phản ánh hiện trường. [Báo Chính phủ](https://thanglong.baochinhphu.vn/chinh-thuc-ra-mat-mini-app-ban-do-mua-ngap-tren-ihanoi-103260903160946604.htm) · [Cổng iHanoi](https://congdanso.hanoi.gov.vn/) | Bản đồ ngập và tiếp nhận phản ánh đã có tiền lệ trong nước. Phần nên chứng minh là từ một tin cầu cứu đưa đến sự vụ có bằng chứng, người chịu trách nhiệm và lệnh được duyệt. |
| **Crisis Cleanup**, Hoa Kỳ | Quản lý phiếu công việc sau thiên tai để các tổ chức tình nguyện phối hợp và giảm trùng việc. [Mô tả của nhà phát triển](https://play.google.com/store/apps/details?hl=en&id=com.crisiscleanup.prod) · [Hướng dẫn cho tổ chức](https://crisiscleanup.zendesk.com/hc/en-us/articles/200798753-Mandatory-Training-Video) | Phiếu điều phối dùng chung đã có tiền lệ. Cần phân biệt bài toán gộp nhiều tin về một hộ với bài toán tránh hai nhóm nhận cùng một việc. |
| **Sahana EDEN**, quốc tế | Nền tảng mã nguồn mở hỗ trợ phối hợp nhiều tổ chức và quản lý nguồn lực. Tổ chức phát triển ghi nhận các đợt ứng phó ở nhiều quốc gia. [Sahana Foundation](https://sahanafoundation.org/disaster-response/) | Điều phối đa bên là tính năng đã có tiền lệ. Chọn một lát cắt cụ thể để so sánh: địa danh tiếng Việt, sàn P1 và người phê duyệt trong điều kiện mất Internet. |

**Ý tưởng đem đi hỏi người trực:** Khi đổi ca, liệu ba mục **P1 chưa có đội**, **phiếu chưa gọi lại** và **sự vụ chưa rõ vị trí** có đủ để người nhận ca biết việc nào đang dang dở? Có thể kiểm tra giả thuyết bằng cách cho người nhận ca đọc hàng đợi demo và hỏi họ sẽ làm gì tiếp theo. Thử sau Vòng Loại nếu người dùng thấy có ích.

## 3. Phỏng vấn 1–2 người có kinh nghiệm trực tiếp

**Tình trạng:** đã xác định hai kênh liên hệ và chuẩn bị câu hỏi. Chưa liên hệ, chưa có kết quả phỏng vấn hoặc cam kết thí điểm.

1. **Văn phòng UBND xã Hòa Thịnh, Đắk Lắk** – gửi qua hộp thư công vụ công bố trên cổng xã và nhờ giới thiệu một người từng trực tiếp nhận hoặc chuyển tin trong đợt lũ. [Cổng UBND xã](https://hoathinh.daklak.gov.vn/)
2. **Quỹ Từ Tâm Đắk Lắk / CLB Đắk Lắk Đại Ngàn** – dùng mục Liên hệ của quỹ, xin gặp một tình nguyện viên từng tiếp nhận thông tin và phối hợp giao việc. Hỏi về cứu trợ và chuyển thông tin theo kinh nghiệm thực tế của họ. [Liên hệ của quỹ](https://www.quytutamdaklak.org/en/lien-he) · [Hoạt động vùng lũ](https://www.quytutamdaklak.org/post/mo-dot-cuu-tro-khan-cap-cho-nguoi-dan-dak-lak-o-vung-lu-nang)

### Lời mời phỏng vấn

> Chào anh/chị, em là Hiếu Nguyễn, thành viên một nhóm sinh viên dự thi HUIT SSIIC 2026 về công cụ hỗ trợ bàn trực xử lý tin cầu cứu khi mưa lũ. Nhóm em muốn xin khoảng 10–15 phút để tìm hiểu cách đơn vị tiếp nhận, xác minh và bàn giao tin trong thực tế. Nếu anh/chị có thể giới thiệu một người từng trực tiếp làm công việc này, em rất mong được trao đổi vào thời gian thuận tiện. Nhóm chỉ xin ghi chú quy trình và khó khăn chung, không cần hồ sơ hay thông tin nhận dạng của người dân. Em cảm ơn anh/chị.

### Câu hỏi

1. Anh/chị có thể kể lại quy trình xử lý một tin điển hình, từ lúc nhận đến lúc có người phụ trách, bằng một ví dụ đã bỏ thông tin nhận dạng?
2. Tin thường đến qua những kênh nào? Ba thông tin nào cần có để đi xác minh? Nếu địa chỉ thiếu hoặc dùng tên cũ thì ai gọi lại?
3. Khi nhiều người báo cùng một hộ, hoặc hai hộ nhờ chung một người gọi, anh/chị dựa vào đâu để phân biệt?
4. Lúc mất Internet hoặc mất sóng điện thoại, đơn vị ghi nhận và giao việc bằng cách nào? Khi nối lại, ai đối chiếu danh sách?
5. Khi đổi ca hoặc thiếu đội, những việc nào dễ bị quên? Người nhận ca cần biết điều gì đầu tiên?
6. Ai được quyết định giao việc và ai xác nhận đã xử lý? Nếu xem bản demo hai phút, anh/chị muốn đổi một chi tiết nào?

Ghi lại vai trò chung, kênh vào, bước dễ tắc và một yêu cầu được xác nhận. Xin đồng ý trước khi dùng nhận xét trên slide. Các ý kiến từ một hoặc hai cuộc trao đổi được báo cáo như quan sát định tính.
