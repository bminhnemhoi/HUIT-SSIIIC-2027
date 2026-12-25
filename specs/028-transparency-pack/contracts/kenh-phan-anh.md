# Hợp đồng: kênh phản ánh của người có dữ liệu bị xử lý (F28 T073)

Claude soạn ngày 23/12/2026.

**Đã duyệt:** Vai A chọn "làm kênh trong hệ thống" ngày 23/12/2026, qua câu hỏi. Cùng ngày, cũng qua câu hỏi, Vai A
duyệt câu chữ tin xác nhận `PHAN_ANH_DA_NHAN` (bản 2), hạn 10 ngày cho `phan_anh` và thời hạn giữ phản ánh 12 tháng.

**Căn cứ:**
- Luật 91/2025/QH15:
  - Điều 19 khoản 2 điểm d: phải có "cơ chế tiếp nhận và xử lý phản ánh, kiến nghị";
  - Điều 4 khoản 1, 5: quyền của chủ thể dữ liệu, và thời hạn do Chính phủ quy định;
  - Điều 10 khoản 1 và Điều 14 khoản 2: không áp dụng yêu cầu hạn chế, xóa khi xử lý theo Điều 19;
  - Điều 13 khoản 3 và Điều 14 khoản 5: không làm được thì phải báo cho người yêu cầu.

  Claude đọc toàn văn luật; Vai A chưa tự đọc.
- Nghị định 356/2025/NĐ-CP Điều 5 khoản 2–4: thời hạn. **Thứ cấp:** một tác tử phụ đọc bản trên luatvietnam.vn, trang
  bị cắt sau khoản 5. Chưa đối chiếu bản Công báo.

## 1. Nhận diện tin phản ánh

Một tin là **phản ánh** khi đủ ba điều:

1. Tin đến qua `CommandCenter.accept`, trên kênh `web`, `zalo`, `sms` hoặc `telegram`.
   - Cuộc gọi do cán bộ nhập (`accept_call`) không đi đường này.
   - Trình phát lại (`ingest`) cũng không.
2. Tin bắt đầu bằng cụm "phan anh". Cách so: bỏ dấu, không phân biệt hoa thường, bỏ khoảng trắng đầu tin. Sau cụm này
   là hết tin hoặc một ký tự không phải chữ. Vì vậy "PHẢN ÁNH", "Phan anh:", "phan anh ABC234" đều được nhận; "phan
   anhxyz" thì không.
3. Tin không có dấu hiệu cứu nạn nào. Tin bị loại khỏi hàng phản ánh nếu có bất kỳ điều nào sau:
   - bộ quy tắc trích xuất (`extraction.rules.analyse`) thấy một mối nguy cụ thể; nhãn `khac` không tính, vì đó là nhãn
     bộ quy tắc gán khi không nhận ra mối nguy nào;
   - bộ quy tắc thấy một nhóm dễ tổn thương;
   - tin có từ ngữ kêu cứu, so sau khi bỏ dấu: cứu, kẹt, ngập, lũ, nước, sập, sạt lở, chưa ai, chưa tới, mất liên lạc,
     không liên lạc, nguy hiểm, giúp, khẩn cấp, cấp cứu, bị thương, chết, sơ tán, trợ giúp, đội chưa
     (`comms.data_requests.sounds_like_rescue`).

   Tin bị loại đi luồng cứu nạn như mọi tin: nhận biên nhận `TIEP_NHAN` và không vào hàng phản ánh. Người dân hay dùng
   chữ "phản ánh" để báo chậm cứu hộ ("Phản ánh: chưa ai đến cứu nhà tôi"), mà bộ quy tắc chỉ gán nhãn `khac` cho nhiều
   tin như vậy; vì thế mới cần thêm danh sách từ. Sai theo hướng này chỉ làm một phản ánh thật vào hàng tin cứu nạn, nơi
   cán bộ trực vẫn đọc được. Một lời kêu cứu thì không bao giờ bị giữ lại ở hàng phản ánh.

Tin là câu trả lời ngắn của bộ định tuyến F16 ("AN TOAN", "CON", "15%", mã phiếu) được xét trước; cụm "phan anh" không
trùng câu trả lời nào.

## 2. Lưu và biên nhận

Một tin phản ánh tạo đúng một `DataSubjectRequest` trong kho (`store.data_requests`). Kho bền SQLite giữ yêu cầu qua lần
khởi động lại. Các trường:

| Trường | Giá trị |
|---|---|
| `request_id` | mã mới |
| `ticket_code` | mã mới, cùng bộ ký tự và không trùng mã phiếu tin cứu nạn, để người dân nhắc lại khi liên hệ. Tra cứu công khai `/api/tickets/{code}` chỉ dành cho tin cứu nạn, nên mã phản ánh tra ra "Không tìm thấy mã này" |
| `related_ticket` | mã phiếu đầu tiên trong tin đã được cấp thật (của sự vụ, của tin đang chờ xử lý, hay của một phản ánh); không có thì `null` |
| `channel` | kênh nhận |
| `contact_ref` | khóa của số liên lạc trong kho dữ liệu cá nhân, không phải số thô |
| `text` | chữ của tin, đã che số điện thoại như tin cứu nạn (`redact_phones`) |
| `received_at` | giờ nhận |
| `reply_due_at` | 2 ngày làm việc sau giờ nhận, bỏ thứ Bảy và Chủ nhật, giữ giờ trong ngày (NĐ 356 Điều 5: "phản hồi trong thời hạn 02 ngày làm việc"). Chưa trừ ngày lễ, nên hạn chỉ có thể sớm hơn hạn luật |
| `state` | `MOI` |
| `kind`, `done_due_at`, `responded_at`, `outcome`, `outcome_note`, `closed_at`, `handled_by` | `null` |
| `ack_template` | mẫu dùng cho tin xác nhận |

**Tin xác nhận** đi qua cổng POL-002 như mọi tin gửi người dân.
- Dùng mẫu `PHAN_ANH_DA_NHAN` khi mẫu đã được duyệt.
- Nếu chưa duyệt, dùng mẫu `TIEP_NHAN` đã duyệt: "Đã ghi nhận, chưa phải xác nhận cứu hộ. Mã theo dõi: …".
- Nếu cổng không cho mẫu nào thì không có tin xác nhận: `ack_template = null`.

`accept` trả `DataRequestReceipt` gồm `request_id`, `ticket_code`, `ack_template`, `ack_vi`, `ack_sms`. Bộ nối kênh gửi
`ack_vi` (hoặc `ack_sms` trên SMS). Cổng web trả `TicketReceiptOut` như tin cứu nạn.

Gửi lặp cùng `Idempotency-Key` trong một phiên trả lại đúng biên nhận lần đầu và không tạo yêu cầu mới.

## 3. Xử lý

Chỉ `chi_huy` và `quan_tri` được thao tác, quyền `data_request.handle`. Sai vai thì có một `AUTH:TU_CHOI` và lỗi 403.

| Thao tác | Điều kiện | Kết quả |
|---|---|---|
| Xem hàng: `GET /api/data-requests` | không | mọi yêu cầu, mới nhất trước; mỗi dòng có `reply_overdue` và `done_overdue` tính lúc đọc |
| Phản hồi: `POST /api/data-requests/{id}/respond` `{kind}` | yêu cầu chưa đóng | ghi loại yêu cầu và giờ phản hồi; `state = DA_PHAN_HOI`; tính `done_due_at` theo bảng ở mục 4 |
| Xem số để gọi lại: `GET /api/data-requests/{id}/contact` | chỉ `chi_huy`, quyền `data_request.contact` | trả số thật từ kho dữ liệu cá nhân, ghi `DSR:CONTACT_REVEALED`; không có số thì 404 |
| Đóng: `POST /api/data-requests/{id}/close` `{outcome, note}` | đã phản hồi, chưa đóng | `state = DA_DONG`, ghi kết quả |

Mã lạ trả 404. Thao tác sai thứ tự (đóng khi chưa phản hồi, phản hồi hay đóng khi đã đóng) trả 409.

Kết quả đóng (`outcome`):

- `da_thuc_hien`: đã làm theo yêu cầu.
- `khong_ap_dung_dieu_19`: chỉ cho loại `xoa`, `han_che`, `phan_doi`. Luật 91 Điều 10 khoản 1 và Điều 14 khoản 2 không
  áp dụng các yêu cầu này khi xử lý theo Điều 19. Ô `note` ghi đã báo người yêu cầu thế nào (Điều 14 khoản 5); bắt buộc,
  ít nhất 10 ký tự.
- `khong_thuc_hien`: không làm được vì lý do khác. Ô `note` ghi lý do đã báo người yêu cầu (Điều 13 khoản 3, Điều 14
  khoản 5); bắt buộc, ít nhất 10 ký tự.

`note` được che số điện thoại trước khi lưu.

## 4. Loại yêu cầu và hạn làm xong

Hạn tính từ giờ nhận, theo ngày lịch. NĐ 356 không ghi rõ "ngày làm việc" cho các mốc này; đọc theo ngày lịch cho hạn
sớm hơn.

| `kind` | Nghĩa | Hạn làm xong | Căn cứ |
|---|---|---|---|
| `xem` | xem dữ liệu của mình | 10 ngày | NĐ 356 Điều 5 khoản 3 (thứ cấp) |
| `sua` | sửa dữ liệu sai | 10 ngày | như trên |
| `cung_cap` | xin bản dữ liệu | 10 ngày | như trên |
| `han_che` | yêu cầu hạn chế xử lý | 15 ngày | NĐ 356 Điều 5 khoản 2 (thứ cấp); thường đóng `khong_ap_dung_dieu_19` |
| `phan_doi` | phản đối xử lý | 15 ngày | như trên |
| `xoa` | yêu cầu xóa | 20 ngày | NĐ 356 Điều 5 khoản 4 (thứ cấp); thường đóng `khong_ap_dung_dieu_19` |
| `phan_anh` | phản ánh, kiến nghị khác | 10 ngày | đề xuất của Claude, NĐ 356 phần đã đọc không nêu; Vai A duyệt 23/12/2026 |

## 5. Nhật ký quyết định

Nhật ký không ghi chữ của tin, số, khóa liên lạc hay ghi chú.

| Bản ghi | Người ghi | Nội dung |
|---|---|---|
| `DSR:RECEIVED` | hệ thống, `cong-tiep-nhan` | `request_id`, `ticket_code`, `channel`, `pii_masked` (số chỗ đã che), `has_related_ticket`, `ack_template` |
| `DSR:RESPONDED` | người phản hồi | `request_id`, `kind`, `done_due_at`, `late` (phản hồi sau `reply_due_at`) |
| `DSR:CONTACT_REVEALED` | người xem số | `request_id` |
| `DSR:CLOSED` | người đóng | `request_id`, `outcome`, `late` (đóng sau `done_due_at`) |

## 6. Ngoài phạm vi

- Màn hình hàng phản ánh trên bàn trực: việc của Vai D (Tiến). Dữ liệu cho màn hình là `GET /api/data-requests`.
- Gửi câu trả lời qua bot sau khi xử lý xong: người xử lý gọi lại bằng số ở `/contact`. Hệ thống không soạn câu trả lời
  tự do (POL-002).
- Ngày lễ trong hạn 2 ngày làm việc; gia hạn một lần theo NĐ 356 Điều 5.
