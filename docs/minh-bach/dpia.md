# Đánh giá tác động xử lý dữ liệu cá nhân (DPIA): bản nháp

> **Trạng thái: bản nháp, chưa được Vai A duyệt (F28 T034).** Claude soạn ngày 16/12/2026 (Vai A là Minh).
>
> Cột cơ sở pháp lý ghi điều khoản từ ngày 23/12/2026. Claude đọc toàn văn Luật 91/2025/QH15 và Luật 134/2025/QH15
> (F28 T041, `tu-phan-loai-ai.md`); Vai A duyệt cách ghi qua câu hỏi cùng ngày nhưng chưa tự rà văn bản luật. Hai chỗ chờ
> ý kiến pháp lý: điểm a buộc bên kiểm soát chứng minh trường hợp cấp bách; điểm c chỉ đứng được nếu Ban Chỉ huy là cơ
> quan nhà nước theo nghĩa của luật (`tu-phan-loai-ai.md`, mục Việc chưa xác minh).
>
> Thời hạn lưu mang nhãn [Mục tiêu]: từ 24/12/2026 có lệnh xóa theo hạn (`cuunan-retention`, hoặc `POST /api/retention/apply`
> khi máy chủ đang chạy), nhưng chưa có lịch tự chạy, nên dữ liệu chỉ mất khi quản trị chạy lệnh. Vai A duyệt ngày 23/12/2026 thời hạn 30 ngày cho dữ liệu
> cá nhân và 12 tháng cho nhật ký quyết định (`chinh-sach-luu-giu.md`, F28 T043). Mọi dữ liệu trong repo và trong buổi demo là dữ
> liệu tổng hợp (số dạng 0900000xxx); chưa xử lý dữ liệu cá nhân thật của người dân.
>
> Hai bảng "Trường dữ liệu" và "Luồng dữ liệu ra ngoài" được lệnh
> `uv run --project backend python tools/transparency_pack.py check --only dpia` đối chiếu với mã: thêm một trường vào
> hợp đồng hay một mô-đun gọi mạng mà chưa thêm dòng ở đây thì lệnh thoát mã 7.

## Mô tả xử lý

- **Hệ thống**: Kairos, trợ lý hỗ trợ ra quyết định cho Ban Chỉ huy Phòng thủ dân sự cấp xã. AI đề xuất, người
  chỉ huy quyết định; hệ thống bổ sung cho tổng đài 112, 113, không thay thế.
- **Chủ thể dữ liệu**: người dân gửi tin kêu cứu (Zalo, SMS, web, tổng đài), người được nhắc tới trong tin, cán bộ bàn
  trực, chỉ huy, đội cứu hộ.
- **Dữ liệu**: số điện thoại, nội dung tin (có thể có họ tên, địa chỉ, tình trạng sức khỏe, nhóm dễ tổn thương), vị
  trí, số người cần cứu, ghi chú của cán bộ, định danh tài khoản cán bộ.
- **Luồng chính**: cổng tiếp nhận lưu tin gốc và tách số điện thoại vào kho dữ liệu cá nhân (`PiiVault`), các bước sau
  chỉ mang `contact_ref` dạng `pii://contact/<băm>`; trích xuất, kiểm chứng, xếp mức chạy trên văn bản đã che số; nhật
  ký quyết định che số, tên, tọa độ trong chữ tự do và chỉ giữ băm có muối của tọa độ ghim (F02).
- **Chế độ**: OFFLINE là mặc định của buổi demo: không gọi mô hình đám mây, tắt vết chạy gửi ra ngoài. ONLINE chỉ gọi
  mô hình đám mây sau khi POL-003 kiểm văn bản gửi đi không còn số điện thoại, thư điện tử hay họ tên chưa che.

## Trường dữ liệu

Một dòng cho mỗi trường của mọi hợp đồng (lớp Pydantic của `backend/src/cuunan/domain/models.py`,
`backend/src/cuunan/api/schemas.py`, `ReviewDecision` và `PlanDecision` của `backend/src/cuunan/service/center.py`),
cộng dòng `PiiVault.so_that` cho số thật trong kho dữ liệu cá nhân. Phân loại do Claude đề xuất theo quy tắc: định danh
người dân, vị trí, chữ tự do, tình trạng sức khỏe, định danh cán bộ là dữ liệu cá nhân; mã nội bộ, trạng thái, phiên
bản, số liệu tổng hợp không phải. Vai A rà từng dòng.

Cột "Nơi lưu" và "Thời hạn lưu" ghi "bộ nhớ ở GĐ0". Từ 17/12/2026 (F03 T017), khi bật `CUUNAN_STORE_BACKEND=sqlite`, các
kho đó còn nằm trên đĩa ở thư mục trạng thái của máy trực và **không mất khi tắt máy chủ**: kho tin gốc và kho sự vụ ở
`store.sqlite` (văn bản đã che số điện thoại, có thể còn tên và địa chỉ), kho dữ liệu cá nhân ở tệp riêng `vault.sqlite`
(số điện thoại thật). Hai tệp chỉ chủ tệp đọc được (Windows theo quyền của thư mục), ghi đè dòng bị xóa, và **không mã
hóa**: máy thí điểm phải bật mã hóa ổ đĩa. Dữ liệu bị xóa khi làm mới dữ liệu demo; lệnh `cuunan.ops.reset` xóa
`vault.sqlite`, tin thoại (`audio/`) và bộ đệm phiên âm (`asr_cache.json`, lời người gọi chưa che số), còn `store.sqlite` được
cất vào `archive/` như mọi tệp phiên. Lệnh xóa theo hạn lưu xóa nội dung tin, bản phiên âm, số điện thoại, ảnh, âm thanh và
mục phiên âm trong bộ đệm của sự vụ đã đóng 30 ngày ở phiên đang dùng, không đụng tới `archive/`.

| Hợp đồng.trường | Loại | Mục đích | Cơ sở pháp lý | Nơi lưu | Thời hạn lưu | Ai được xem | Ra khỏi hệ thống |
|---|---|---|---|---|---|---|---|
| `Assignment.access_point_only` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.capacity_warning` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.crosses_closure` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.crosses_drawn` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.eta_minutes` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.mode` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.off_road_m` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.people_carried` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.people_total` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.route_ref` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.route_source` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.team_id` | không phải cá nhân |  |  |  |  |  |  |
| `AttachmentOut.attachment_id` | cá nhân | mã của ảnh tải lên trước khi gửi tin, là băm nội dung ảnh (F05 T038) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | bộ nhớ của máy chạy hệ thống, cùng ảnh gốc, không ghi ra đĩa | tối đa 30 phút `[Mục tiêu]` hoặc tới khi tắt máy chủ; tin gửi kèm mã này thì ảnh vào kho ảnh theo dòng `MessageIn.images` | người gửi tin | không |
| `CAPAlert.area_count` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.identifier` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.msg_type` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.references` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.sender` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.sent` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.status` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.xml` | không phải cá nhân |  |  |  |  |  |  |
| `CallIn.phone` | cá nhân | liên lạc lại người gọi tổng đài do cán bộ trực nhập tay (F05 T041); gộp trùng theo số đã băm | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho dữ liệu cá nhân (PiiVault); tin gốc chỉ giữ mã liên lạc HMAC có khóa (`CUUNAN_CONTACT_KEY`) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, đội được giao (tra số có ghi nhật ký) | không |
| `CallIn.text` | cá nhân nhạy cảm | nội dung cuộc gọi do cán bộ trực ghi lại, để trích xuất yêu cầu cứu nạn | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (đã che số điện thoại) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `CallbackAnswers.danger` | cá nhân nhạy cảm | kết quả gọi lại có cấu trúc (F10 GĐ1): nguy hiểm đang gặp, có thể có thương tích, sức khỏe | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.people` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): số người cần cứu | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.where` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): nơi ở theo lời người được gọi | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.who` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): ai đang cần cứu (có thể có họ tên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackIn.answers` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): bốn câu hỏi cố định | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `CallbackIn.result` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenMessage.automated` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.body_vi` | cá nhân | nội dung tin gửi người dân từ mẫu đã duyệt | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenMessage.channel` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `CitizenMessage.template_id` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `CitizenReplyIn.kind` | cá nhân | người dân tự báo còn nguy hiểm hay đã an toàn qua mã phiếu (F16) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định (`CITIZEN:REPLY`) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenReplyOut.closed` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.message_vi` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.status_vi` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ClosureLayer.content_hash` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.flood_source_version` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.layer_id` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.polygons` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.captured_at` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.closure_id` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.depth_class` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.drawn_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ClosurePolygon.kind` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ClosurePolygon.rings` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.source` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.commune_code` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.commune_name` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.e` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.lat` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.level` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.lon` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.no_data` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.old_names` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.p` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskEntry.p_kind` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.capped` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.commune_code` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.computed_at` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.data_time` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.e` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.in_validity` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.n` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.p` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.p_kind` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.raw` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.score` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskScore.snapshot_version` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.attribution` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.content_hash` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.data_time` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.entries` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.kind` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.license` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.province` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.source` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.valid_from` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.valid_to` | không phải cá nhân |  |  |  |  |  |  |
| `CommuneRiskSnapshot.version` | không phải cá nhân |  |  |  |  |  |  |
| `ContactReveal.card_id` | không phải cá nhân |  |  |  |  |  |  |
| `ContactReveal.phone` | cá nhân | số của người báo để đội đang đi cứu gọi (F15 T018); mỗi lần xem có một `CONTACT:XEM` | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: đọc từ kho dữ liệu cá nhân (`PiiVault.so_that`); trả kèm `Cache-Control: no-store` | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | đội trưởng của đội đang được giao (đã đăng nhập, sự vụ ở `ASSIGNED` hoặc `EN_ROUTE`), bàn trực xã, chỉ huy (quyền `card.contact`) | không |
| `ContactReveal.sender_kind` | cá nhân | cho đội biết số này của người gặp nạn hay của người thân báo hộ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: đọc từ kho sự vụ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | đội trưởng của đội đang được giao (đã đăng nhập, sự vụ ở `ASSIGNED` hoặc `EN_ROUTE`), bàn trực xã, chỉ huy (quyền `card.contact`) | không |
| `ContactReveal.valid_until` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestCloseIn.note` | cá nhân | ghi đã báo người yêu cầu thế nào | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | không lưu riêng: thành `DataSubjectRequest.outcome_note` sau khi che số | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestCloseIn.outcome` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestContactOut.phone` | cá nhân | số thật để người chỉ huy gọi lại người phản ánh; mỗi lần xem có một `DSR:CONTACT_REVEALED` | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | không lưu riêng: đọc từ kho dữ liệu cá nhân (`PiiVault.so_that`) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ người chỉ huy (quyền `data_request.contact`) | không |
| `DataRequestOut.ack_template` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.channel` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.closed_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.done_due_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.done_overdue` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.handled_by` | cá nhân | người chỉ huy hay quản trị đã xử lý, để truy trách nhiệm | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestOut.has_contact` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.kind` | cá nhân | loại yêu cầu người xử lý xếp (xem, sửa, xóa…), quyết định hạn làm xong | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestOut.outcome` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.outcome_note` | cá nhân | ghi đã báo người yêu cầu thế nào khi không làm theo yêu cầu (Điều 13 khoản 3, Điều 14 khoản 5), đã che số | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestOut.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.related_ticket` | cá nhân | mã phiếu tin cứu nạn mà người phản ánh nêu, để tìm đúng dữ liệu bị phản ánh | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestOut.reply_due_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.reply_overdue` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.request_id` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.responded_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.state` | không phải cá nhân |  |  |  |  |  |  |
| `DataRequestOut.text` | cá nhân nhạy cảm | nội dung phản ánh, đã che số điện thoại; có thể nhắc sức khỏe hay vị trí | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataRequestOut.ticket_code` | cá nhân | mã để người phản ánh nhắc lại khi liên hệ (F28 T073) | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | có trong tin xác nhận gửi người phản ánh |
| `DataRequestRespondIn.kind` | cá nhân | người xử lý xếp loại yêu cầu khi phản hồi | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | không lưu riêng: thành `DataSubjectRequest.kind` | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.ack_template` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.channel` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.closed_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.contact_ref` | cá nhân | trỏ tới số của người phản ánh mà không mang số thô, để chỉ huy gọi lại | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy xem số qua `data_request.contact`; hàng phản ánh không trả khóa này | không |
| `DataSubjectRequest.done_due_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.handled_by` | cá nhân | người chỉ huy hay quản trị đã xử lý, để truy trách nhiệm | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.kind` | cá nhân | loại yêu cầu người xử lý xếp (xem, sửa, xóa…), quyết định hạn làm xong | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.outcome` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.outcome_note` | cá nhân | ghi đã báo người yêu cầu thế nào khi không làm theo yêu cầu (Điều 13 khoản 3, Điều 14 khoản 5), đã che số | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.related_ticket` | cá nhân | mã phiếu tin cứu nạn mà người phản ánh nêu, để tìm đúng dữ liệu bị phản ánh | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.reply_due_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.request_id` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.responded_at` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.state` | không phải cá nhân |  |  |  |  |  |  |
| `DataSubjectRequest.text` | cá nhân nhạy cảm | nội dung phản ánh, đã che số điện thoại; có thể nhắc sức khỏe hay vị trí | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | không |
| `DataSubjectRequest.ticket_code` | cá nhân | mã để người phản ánh nhắc lại khi liên hệ (F28 T073) | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | kho trạng thái, phần `data_requests` (bộ nhớ ở GĐ0; SQLite khi bật kho bền) | [Mục tiêu] 12 tháng sau khi đóng phản ánh theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026); GĐ0 bộ nhớ mất khi tắt máy chủ | chỉ huy, quản trị (quyền `data_request.handle`) | có trong tin xác nhận gửi người phản ánh |
| `DecisionLogEntry.action` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.actor_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.actor_kind` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.at` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.idempotency_key` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.inputs_hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.payload` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.prev_hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.ruleset_version` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.seq` | không phải cá nhân |  |  |  |  |  |  |
| `DeviceLocationIn.accuracy_m` | không phải cá nhân |  |  |  |  |  |  |
| `DeviceLocationIn.lat` | cá nhân nhạy cảm | định vị người cần cứu từ nút "Gửi vị trí của tôi" của form người dân (F05 T037) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (`RawMessage.reported_location`); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `DeviceLocationIn.lon` | cá nhân nhạy cảm | định vị người cần cứu từ nút "Gửi vị trí của tôi" của form người dân (F05 T037) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (`RawMessage.reported_location`); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `DispatchPlan.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DispatchPlan.assignments` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.closures_changed` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.closures_snapshot` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.explanation` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.fallback_pairs` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.held_for_review` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.objective` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.plan_id` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.solver` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.solver_version` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.status` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.support_assignments` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.travel_time_source` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.unassigned` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.unassigned_reasons` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.flagged_at` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.kind` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.reasons` | cá nhân | vì sao hai sự vụ có thể là một hộ: nêu thôn, mốc gần nhà, tuổi, số người, ghép lại có thể nhận ra một hộ; không ghi tên người. Nhật ký chỉ ghi loại lý do (F02 T049) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `DuplicateCandidate.score` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.at` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.callback_result` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.detail` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.evidence_id` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.illustrative` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.source` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.superseded_by` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.type` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.weight` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.asks_for_help` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.channel` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.contact_lost` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.extraction_confidence` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.hazards` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.image_origins` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.is_reshare` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.missing_fields` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.partly_safe` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.people_count` | cá nhân | số người cần cứu của một hộ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.reporter_is_victim` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.says_already_safe` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.sheltering_upstairs` | cá nhân | biết người báo còn trú trên gác, lầu trong nhà ngập để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.landslide_signs` | cá nhân | biết phía trên chỗ người báo ở có dấu hiệu sắp sạt lở để xếp ưu tiên, sơ tán sớm | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.needs_care` | cá nhân nhạy cảm | biết trong tin có người ốm, cần thuốc hay cần y tế để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.needs_moving` | cá nhân | biết người khó tự đi cần được đưa đi, hoặc chỗ người báo ở không còn an toàn, để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.cut_off` | cá nhân | biết người báo bị nước hay sạt lở cắt đường ra để xếp ưu tiên | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.at_shelter` | cá nhân | biết người trong tin đang ở điểm tránh trú mà nước chưa vào để không xếp nhầm là đang gặp nạn | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.life_threat_stated` | cá nhân | biết tin nói thẳng có người đang nguy hiểm tính mạng để xếp ưu tiên cao nhất | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.life_threat_unclear` | cá nhân | biết tin có nhắc nguy hiểm tính mạng hoặc kể một cảnh nguy hiểm nhưng chưa rõ, để người trực đọc | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.second_reader_alarm` | cá nhân | biết bộ soát chữ thứ hai (mặc định tắt, bật ở Chung kết) nghi có người đang nguy trong tin quy tắc xếp P3, để người trực đọc lại; không lưu điểm, không gửi đi đâu | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.general_notice` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.told_as_over` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.source` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.text_fingerprint` | cá nhân | dấu vân tay chữ của tin (mã băm) để tin chia sẻ lại không được đếm thành nguồn thứ hai | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.vulnerable` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.water_trend` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.attempts` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.channel` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.status_vi` | không phải cá nhân |  |  |  |  |  |  |
| `FailedIntakeOut.text_redacted` | cá nhân nhạy cảm | cho người trực đọc tin mà tiến trình nền xử lý lỗi sau 3 lượt thử, để xử lý tay (F05 T022) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: dựng lúc xem từ kho tin gốc, đã che số điện thoại, tên và tọa độ | như tin gốc, theo chinh-sach-luu-giu.md | bàn trực xã, chỉ huy (quyền `incident.review`) | không |
| `FlagReviewIn.conclusion` | không phải cá nhân |  |  |  |  |  |  |
| `FlagReviewIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `GeoCandidateOut.commune_new` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.commune_old` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.distance_km` | không phải cá nhân |  |  |  |  |  |  |
| `GeoCandidateOut.district_old` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.in_commune` | không phải cá nhân |  |  |  |  |  |  |
| `GeoCandidateOut.label` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.lat` | cá nhân nhạy cảm | vị trí ứng viên của người cần cứu khi gắn với sự vụ (xếp thận trọng: địa danh công khai nhưng có thể là nơi người đang ở) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | không; tọa độ chỉ gửi Goong khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` (POL-007) |
| `GeoCandidateOut.lon` | cá nhân nhạy cảm | vị trí ứng viên của người cần cứu khi gắn với sự vụ (xếp thận trọng: địa danh công khai nhưng có thể là nơi người đang ở) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | không; tọa độ chỉ gửi Goong khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` (POL-007) |
| `GeoCandidateOut.old_label` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.place_ref` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.provider` | không phải cá nhân |  |  |  |  |  |  |
| `GeoCandidateOut.province` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `GeoCandidateOut.resolution` | không phải cá nhân |  |  |  |  |  |  |
| `GeoCandidateOut.source` | không phải cá nhân |  |  |  |  |  |  |
| `GeoCandidateOut.uncertainty_m` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.active` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.breaker_open_until` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.cache_entries` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.calls_today` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.coords_online` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.daily_limit` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.key_status` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.last_error` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.metrics` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.mode` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.provider` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.quota_remaining` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.reason_vi` | không phải cá nhân |  |  |  |  |  |  |
| `GeoStatusOut.routing_provider` | không phải cá nhân |  |  |  |  |  |  |
| `GeoSuggestOut.items` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | người gõ | như dòng của lớp con |
| `GeoSuggestOut.live_used` | không phải cá nhân |  |  |  |  |  |  |
| `GeoSuggestOut.note_vi` | không phải cá nhân |  |  |  |  |  |  |
| `GeoSuggestOut.q` | cá nhân | chuỗi người dùng gõ ở ô địa chỉ (có thể là nơi ở) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu ở kho; bộ đệm bản đồ chỉ giữ khóa băm của truy vấn | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | người gõ | tới Goong chỉ khi người gọi có vai `geo.live` và POL-007 cho qua; cổng người dân luôn `live=false` |
| `ImageIn.data_b64` | cá nhân nhạy cảm | ảnh hiện trường kèm tin kêu cứu, để người trực xem và mô hình cục bộ mô tả (F21) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho ảnh trên đĩa của máy chạy hệ thống (`CUUNAN_MEDIA_DIR`, đã xóa EXIF, tên tệp là băm) | [Mục tiêu] theo chinh-sach-luu-giu.md, cùng hạn với tin mang ảnh; lệnh xóa theo hạn xóa tệp khi không tin nào chưa tới hạn còn dùng nó. Làm mới dữ liệu demo và `cuunan.ops.reset` không xóa tệp ảnh | bàn trực xã, chỉ huy | chỉ tới mô hình cục bộ (Ollama trên máy chạy hệ thống); không bao giờ tới mô hình đám mây |
| `ImageIn.mime` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.arrived_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.assigned_team_id` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.credibility` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.evidence` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.excluded_reports` | cá nhân | lý do một tin không cộng nguồn (chia sẻ lại, đồng loạt, số từng bị kết luận báo sai) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a); phần lịch sử báo sai tắt mặc định, chờ Vai A duyệt căn cứ (F10 research.md R-09) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.first_reported_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.hazards` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.independent_sources` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.last_confirmed_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.last_update_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.merged_into` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.people_count` | cá nhân | số người cần cứu của một hộ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.possible_duplicates` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.report_ids` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.requests` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.source_flags` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a); phần lịch sử báo sai tắt mặc định, chờ Vai A duyệt căn cứ (F10 research.md R-09) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.split_from` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.state` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.support_team_ids` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `Incident.triage` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.vulnerable` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.water_trend` | không phải cá nhân |  |  |  |  |  |  |
| `LedgerAnchorRef.hash` | không phải cá nhân |  |  |  |  |  |  |
| `LedgerAnchorRef.seq` | không phải cá nhân |  |  |  |  |  |  |
| `Location.accuracy_m` | không phải cá nhân |  |  |  |  |  |  |
| `Location.commune_code` | cá nhân | địa bàn xã của sự vụ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.commune_centre` | không phải cá nhân |  |  |  |  |  |  |
| `Location.commune_name` | cá nhân | địa bàn xã của sự vụ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.confidence` | không phải cá nhân |  |  |  |  |  |  |
| `Location.doubt_vi` | cá nhân | báo người trực khi vị trí còn điều chưa chắc (xã nêu trong tin và tọa độ gửi kèm không khớp, hoặc xã cũ đã chia cho nhiều xã); chỉ có tên xã và khoảng cách làm tròn | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực mọi xã của địa bàn (chưa biết là xã nào), chỉ huy, đội được giao | không |
| `Location.hamlet_vi` | cá nhân | nhắc lại tên thôn, khu phố người gửi nêu để đội hỏi đường khi điểm trên bản đồ mới là tâm xã; chỉ có từ chỉ loại và tên thôn, không có số nhà hay tên người | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); bộ đệm sự kiện trong bộ nhớ | [Mục tiêu] theo chinh-sach-luu-giu.md: xóa cùng nội dung tin, 30 ngày sau khi đóng; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.in_area` | không phải cá nhân |  |  |  |  |  |  |
| `Location.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.old_admin_text` | cá nhân | giải địa chỉ khi tin không có tọa độ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `Location.plus_code` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.province_name` | cá nhân | địa bàn tỉnh của sự vụ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.raw_text` | cá nhân | giải địa chỉ khi tin không có tọa độ | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `Location.resolution` | không phải cá nhân |  |  |  |  |  |  |
| `Location.uncertainty_m` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.cache_hits` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.geo_active` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.geo_reason_vi` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.items` | cá nhân nhạy cảm | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | như dòng của lớp con |
| `LocationCandidatesOut.live_calls` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.note_vi` | không phải cá nhân |  |  |  |  |  |  |
| `LocationCandidatesOut.sources` | không phải cá nhân |  |  |  |  |  |  |
| `LocationIn.label` | cá nhân | nhãn địa danh người trực chọn khi đặt vị trí theo gợi ý | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (`Location.raw_text`); nhật ký không ghi (AC-F02-10) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `LocationIn.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `LocationIn.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `LocationIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `LocationIn.place_ref` | cá nhân | mã địa điểm của gợi ý (tra ngược ra tọa độ) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: chỉ dùng trong lời gọi; nhật ký không ghi (AC-F02-10) | không lưu | bàn trực xã, chỉ huy | không |
| `LocationIn.provider` | không phải cá nhân |  |  |  |  |  |  |
| `LocationIn.resolution` | không phải cá nhân |  |  |  |  |  |  |
| `LocationIn.source` | không phải cá nhân |  |  |  |  |  |  |
| `LoginRequest.password` | cá nhân | đăng nhập (F26 GĐ1) | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | không lưu: chỉ so với băm scrypt có muối trong tệp tài khoản `<state_dir>/accounts.json` trên máy trực (ngoài kho mã, không mã hóa: máy thí điểm phải bật mã hóa ổ đĩa); không vào nhật ký, log hay thông báo lỗi | không lưu | không ai (chỉ máy chủ so khớp) | không |
| `LoginRequest.role` | không phải cá nhân |  |  |  |  |  |  |
| `LoginRequest.user_id` | cá nhân | đăng nhập (F26 GĐ1) | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | tệp tài khoản `<state_dir>/accounts.json` trên máy trực (ngoài kho mã, không mã hóa: máy thí điểm phải bật mã hóa ổ đĩa); nhật ký quyết định khi sai mật khẩu hay bị khóa tạm, chỉ với mã có thật | tới khi quản trị xóa tài khoản [Mục tiêu]; bản ghi nhật ký theo chinh-sach-luu-giu.md | quản trị; chỉ huy xem nhật ký | không |
| `MergeIncidentsIn.absorb_incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `MergeIncidentsIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `MessageIn.address` | cá nhân nhạy cảm | địa chỉ người dân tự gõ ở biểu mẫu web, gợi ý cho bước giải vị trí | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (đã che số điện thoại) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không gửi nguyên văn; thẻ địa danh rút ra chỉ tới Goong khi người trực xin ứng viên vị trí, sau POL-007 |
| `MessageIn.attachment_ids` | cá nhân | mã các ảnh đã tải lên trước, để gắn ảnh vào tin kêu cứu (F05 T038) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: ảnh tìm được theo mã đi vào kho ảnh như `MessageIn.images` | không lưu | bàn trực xã, chỉ huy | không |
| `MessageIn.channel` | không phải cá nhân |  |  |  |  |  |  |
| `MessageIn.images` | cá nhân nhạy cảm | ảnh hiện trường kèm tin kêu cứu, để người trực xem và mô hình cục bộ mô tả (F21) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho ảnh trên đĩa của máy chạy hệ thống (`CUUNAN_MEDIA_DIR`, đã xóa EXIF, tên tệp là băm) | [Mục tiêu] theo chinh-sach-luu-giu.md, cùng hạn với tin mang ảnh; lệnh xóa theo hạn xóa tệp khi không tin nào chưa tới hạn còn dùng nó. Làm mới dữ liệu demo và `cuunan.ops.reset` không xóa tệp ảnh | bàn trực xã, chỉ huy | chỉ tới mô hình cục bộ (Ollama trên máy chạy hệ thống); không bao giờ tới mô hình đám mây |
| `MessageIn.location` | cá nhân nhạy cảm | định vị người cần cứu từ nút "Gửi vị trí của tôi" của form người dân (F05 T037) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (`RawMessage.reported_location`); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `MessageIn.phone` | cá nhân | liên lạc lại người báo tin; gộp trùng theo số đã băm | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho dữ liệu cá nhân (PiiVault; bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, đội được giao (tra số có ghi nhật ký) | không |
| `MessageIn.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `MessageIn.text` | cá nhân nhạy cảm | trích xuất yêu cầu cứu nạn từ tin gốc | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `MessageReceiptOut.ack_vi` | cá nhân | câu xác nhận đã nhận tin từ mẫu `TIEP_NHAN` đã duyệt, có mã phiếu của người gửi | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: dựng lại từ mẫu và mã phiếu | không lưu | người gửi tin | không |
| `MessageReceiptOut.automated` | không phải cá nhân |  |  |  |  |  |  |
| `MessageReceiptOut.images_received` | không phải cá nhân |  |  |  |  |  |  |
| `MessageReceiptOut.ticket_code` | cá nhân | mã phiếu cấp ngay khi nhận tin, để người dân tra trạng thái (F05 GĐ1) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc và kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `NeedsReviewItem.attempts` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.item_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.priority_at_flag` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.reason` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.replaced_by` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.rerun_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `NeedsReviewItem.status` | không phải cá nhân |  |  |  |  |  |  |
| `OnSiteIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `OnSiteIn.who_role` | không phải cá nhân |  |  |  |  |  |  |
| `PendingDecisionIn.approve` | không phải cá nhân |  |  |  |  |  |  |
| `PendingDecisionIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PendingPolicyAction.action` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `PendingPolicyAction.action_id` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.decided_at` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.expires_at` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.decided_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `PendingPolicyAction.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PendingPolicyAction.requested_at` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.result` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.rules` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.status` | không phải cá nhân |  |  |  |  |  |  |
| `PiiVault.so_that` | cá nhân | liên lạc lại người báo tin; gộp trùng theo số đã băm | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho dữ liệu cá nhân (PiiVault; bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, đội được giao (tra số có ghi nhật ký) | không |
| `PlanDecision.approve` | không phải cá nhân |  |  |  |  |  |  |
| `PlanDecision.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PlanDecision.seen_version` | không phải cá nhân |  |  |  |  |  |  |
| `PlanDecision.swaps` | không phải cá nhân |  |  |  |  |  |  |
| `PlanExplanation.cited_ids` | không phải cá nhân |  |  |  |  |  |  |
| `PlanExplanation.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `PlanExplanation.source` | không phải cá nhân |  |  |  |  |  |  |
| `PlanExplanation.text_vi` | cá nhân | lời diễn giải phương án cho người chỉ huy: tên xã, số người, mức của vài sự vụ; không có tên người, số điện thoại, tọa độ, mã phiếu | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); không vào nhật ký | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | người xem được phương án (mọi sự vụ của phương án thuộc phạm vi của họ) | không |
| `PolicyVerdict.reason_vi` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.reason_code` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.rule_id` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.verdict` | không phải cá nhân |  |  |  |  |  |  |
| `PriorityIn.priority` | không phải cá nhân |  |  |  |  |  |  |
| `PriorityIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ProposedAction.action` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.actor_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ProposedAction.actor_kind` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.actor_role` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.payload` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `RawMessage.address_hint` | cá nhân nhạy cảm | địa chỉ người dân tự gõ ở biểu mẫu web, gợi ý cho bước giải vị trí | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (đã che số điện thoại) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không gửi nguyên văn; thẻ địa danh rút ra chỉ tới Goong khi người trực xin ứng viên vị trí, sau POL-007 |
| `RawMessage.attachments` | cá nhân nhạy cảm | mã ảnh (F21) và khóa âm thanh `pii://audio/…` của tin thoại (F20); byte nằm ở kho ảnh và kho âm thanh | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `RawMessage.channel` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `RawMessage.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.reported_location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `RawMessage.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.simulated` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.source_ref` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.text` | cá nhân nhạy cảm | trích xuất yêu cầu cứu nạn từ tin gốc | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `ReasonIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ReauthOut.expires_at` | không phải cá nhân |  |  |  |  |  |  |
| `ReauthOut.reauth_token` | cá nhân | xác thực lại trước khi duyệt điều động (F26 GĐ1, FR-013); gắn với một cán bộ và một phương án | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | bộ nhớ máy chủ, không vào nhật ký hay log | 5 phút hoặc tới lần dùng đầu [Mục tiêu]; mất khi tắt máy chủ | chính cán bộ đó (trình duyệt) | không |
| `ReauthRequest.password` | cá nhân | xác thực lại trước khi duyệt điều động (F26 GĐ1) | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | không lưu: chỉ so với băm scrypt trong tệp tài khoản `<state_dir>/accounts.json` trên máy trực (ngoài kho mã, không mã hóa: máy thí điểm phải bật mã hóa ổ đĩa); không vào nhật ký, log hay thông báo lỗi | không lưu | không ai (chỉ máy chủ so khớp) | không |
| `ReauthRequest.plan_id` | không phải cá nhân |  |  |  |  |  |  |
| `ReplayIn.limit` | không phải cá nhân |  |  |  |  |  |  |
| `ReplayIn.scenario` | không phải cá nhân |  |  |  |  |  |  |
| `ReplayIn.speed` | không phải cá nhân |  |  |  |  |  |  |
| `ReplaySeekIn.to` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approval_id` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approved_at` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ReportApproval.fingerprint` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproveIn.fingerprint` | không phải cá nhân |  |  |  |  |  |  |
| `ReportedLocation.accuracy_m` | không phải cá nhân |  |  |  |  |  |  |
| `ReportedLocation.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ReportedLocation.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ReportedLocation.source` | không phải cá nhân |  |  |  |  |  |  |
| `RereadFlag.chosen` | cá nhân nhạy cảm | giá trị phiếu đang dùng của trường nghe không chắc (số người, vị trí, tuổi, nguy hiểm), để người trực đọc lại với người gọi (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `RereadFlag.field` | không phải cá nhân |  |  |  |  |  |  |
| `RereadFlag.heard` | cá nhân nhạy cảm | các giá trị nghe được của trường nghe không chắc, có thể là mảnh địa chỉ hoặc tình trạng sức khỏe (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `RereadFlag.reason` | không phải cá nhân |  |  |  |  |  |  |
| `RereadFlag.segment_index` | không phải cá nhân |  |  |  |  |  |  |
| `RereadFlag.status` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.audio` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.contacts` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.data_requests` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.images` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.incidents` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.ledger_archives` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionCounts.messages` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.archived_sessions` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.live_ledger_entries` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.messages_without_incident` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.unlinked_contacts` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.unlinked_images` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionNotes.unreadable_archives` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionOut.applied` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionOut.at` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionOut.due` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionOut.files_left` | không phải cá nhân |  |  |  |  |  |  |
| `RetentionOut.notes` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.action` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.priority` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `SearchAreaOut.ask_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.available` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.clue` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.clue_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.first_km2` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.geojson` | cá nhân nhạy cảm | vùng nên tìm người gặp nạn khi mới chỉ biết xã (xếp thận trọng) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API, tính lại mỗi lần gọi | không áp dụng | bàn trực xã, chỉ huy, đội được giao | không |
| `SearchAreaOut.next_km2` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.note_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SearchAreaOut.places` | cá nhân nhạy cảm | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API, tính lại mỗi lần gọi | không áp dụng | bàn trực xã, chỉ huy, đội được giao | không |
| `SearchAreaOut.why_not_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SearchPlaceOut.area_km2` | không phải cá nhân |  |  |  |  |  |  |
| `SearchPlaceOut.houses` | không phải cá nhân |  |  |  |  |  |  |
| `SearchPlaceOut.lat` | cá nhân nhạy cảm | nơi nên tìm người gặp nạn, gắn với sự vụ (xếp thận trọng: là ô có nhà, không phải vị trí của họ) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API, tính lại mỗi lần gọi | không áp dụng | bàn trực xã, chỉ huy, đội được giao | không |
| `SearchPlaceOut.lon` | cá nhân nhạy cảm | nơi nên tìm người gặp nạn, gắn với sự vụ (xếp thận trọng) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API, tính lại mỗi lần gọi | không áp dụng | bàn trực xã, chỉ huy, đội được giao | không |
| `SearchPlaceOut.name_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SearchPlaceOut.plus_code` | cá nhân nhạy cảm | nơi nên tìm người gặp nạn, gắn với sự vụ (xếp thận trọng) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API, tính lại mỗi lần gọi | không áp dụng | bàn trực xã, chỉ huy, đội được giao | không |
| `SearchPlaceOut.share` | không phải cá nhân |  |  |  |  |  |  |
| `SessionOut.communes` | không phải cá nhân |  |  |  |  |  |  |
| `SessionOut.display_name` | cá nhân | hiện tên người đang đăng nhập trên giao diện (F26 GĐ1) | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | tệp tài khoản `<state_dir>/accounts.json` trên máy trực (ngoài kho mã, không mã hóa: máy thí điểm phải bật mã hóa ổ đĩa); không vào nhật ký quyết định | tới khi quản trị xóa tài khoản [Mục tiêu] | chính cán bộ đó; quản trị | không |
| `SessionOut.expires_at` | không phải cá nhân |  |  |  |  |  |  |
| `SessionOut.role` | không phải cá nhân |  |  |  |  |  |  |
| `SessionOut.team_id` | không phải cá nhân |  |  |  |  |  |  |
| `SessionOut.user_id` | cá nhân | định danh phiên đăng nhập (F26 GĐ1); cookie phiên đã ký mang mã này | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); kiểm soát ai được thao tác là yêu cầu phân quyền truy cập (Luật 91/2025/QH15 Điều 30 khoản 3), không phải cơ sở xử lý | cookie `cuunan_phien` trên trình duyệt (HttpOnly) và tệp tài khoản `<state_dir>/accounts.json` trên máy trực (ngoài kho mã, không mã hóa: máy thí điểm phải bật mã hóa ổ đĩa); nhật ký quyết định ghi mã người làm từng thao tác | phiên 8 giờ [Mục tiêu]; tài khoản tới khi quản trị xóa tài khoản [Mục tiêu] | chính cán bộ đó; chỉ huy, quản trị qua nhật ký | không |
| `SimulateOutageRequest.on` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.anchor_taken_at` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.approval` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `SitRep.cap` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.communes` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.created_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `SitRep.fingerprint` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.ledger_anchor` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.mode` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.numbers` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.scenario_source` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.status` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.template_id` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.text_source` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.text_vi` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.at` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.by_commune` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.by_priority` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.by_state` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.escalated` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.incidents_open` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.incidents_total` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.need_location` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.oldest_p1_wait_min` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.p1_escalated` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.p1_unassigned` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.people_waiting_known` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.rejected` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.reports_total` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.resolved` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.teams_busy` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.teams_total` | không phải cá nhân |  |  |  |  |  |  |
| `SitRepNumbers.vulnerable` | không phải cá nhân |  |  |  |  |  |  |
| `SourceFlag.at` | không phải cá nhân |  |  |  |  |  |  |
| `SourceFlag.kind` | cá nhân | cờ nguồn cho người duyệt (đồng loạt, số từng bị kết luận báo sai) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a); phần lịch sử báo sai tắt mặc định, chờ Vai A duyệt căn cứ (F10 research.md R-09) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `SourceFlag.report_ids` | không phải cá nhân |  |  |  |  |  |  |
| `SourceTally.direct` | không phải cá nhân |  |  |  |  |  |  |
| `SourceTally.excluded` | không phải cá nhân |  |  |  |  |  |  |
| `SourceTally.indirect` | không phải cá nhân |  |  |  |  |  |  |
| `SplitIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `SplitIn.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `SuggestionOut.commune_new` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.commune_old` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.label` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.lat` | cá nhân nhạy cảm | vị trí ứng viên của người cần cứu khi gắn với sự vụ (xếp thận trọng: địa danh công khai nhưng có thể là nơi người đang ở) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | không; tọa độ chỉ gửi Goong khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` (POL-007) |
| `SuggestionOut.lon` | cá nhân nhạy cảm | vị trí ứng viên của người cần cứu khi gắn với sự vụ (xếp thận trọng: địa danh công khai nhưng có thể là nơi người đang ở) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | không; tọa độ chỉ gửi Goong khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` (POL-007) |
| `SuggestionOut.old_label` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.place_ref` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.provider` | không phải cá nhân |  |  |  |  |  |  |
| `SuggestionOut.province` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.secondary` | cá nhân | địa danh của ứng viên vị trí (xếp thận trọng như trên) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu: phản hồi API; bộ đệm bản đồ `backend/.state/geo_cache.json` giữ kết quả Goong theo truy vấn đã băm | bộ đệm hết hạn sau `CUUNAN_GEO_CACHE_TTL_H` giờ (mặc định 24) | bàn trực xã, chỉ huy | thẻ địa danh (tên thôn, xã, tỉnh) tới Goong khi bật, sau POL-007 |
| `SuggestionOut.source` | không phải cá nhân |  |  |  |  |  |  |
| `Team.capacity` | không phải cá nhân |  |  |  |  |  |  |
| `Team.lat` | không phải cá nhân |  |  |  |  |  |  |
| `Team.lon` | không phải cá nhân |  |  |  |  |  |  |
| `Team.mode` | không phải cá nhân |  |  |  |  |  |  |
| `Team.name` | không phải cá nhân |  |  |  |  |  |  |
| `Team.skills` | không phải cá nhân |  |  |  |  |  |  |
| `Team.status` | không phải cá nhân |  |  |  |  |  |  |
| `Team.synthetic` | không phải cá nhân |  |  |  |  |  |  |
| `Team.team_id` | không phải cá nhân |  |  |  |  |  |  |
| `TeamUpdateIn.client_action_id` | không phải cá nhân |  |  |  |  |  |  |
| `TeamUpdateIn.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `TeamUpdateIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `TeamUpdateIn.status` | không phải cá nhân |  |  |  |  |  |  |
| `TicketReceiptOut.ack_vi` | cá nhân | câu xác nhận đã nhận tin từ mẫu `TIEP_NHAN` đã duyệt, có mã phiếu của người gửi | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: dựng lại từ mẫu và mã phiếu | không lưu | người gửi tin | không |
| `TicketReceiptOut.automated` | không phải cá nhân |  |  |  |  |  |  |
| `TicketReceiptOut.ticket_code` | cá nhân | mã phiếu cấp ngay khi nhận tin, để người dân tra trạng thái (F05 GĐ1) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc và kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `Transcript.audio_ref` | cá nhân nhạy cảm | khóa trỏ tới tin thoại trong kho âm thanh; không hiện ở bàn trực hay nhật ký (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Transcript.audio_sha256` | cá nhân | mã băm của tin thoại, để đối chiếu bản phiên âm với âm thanh; nhật ký chỉ giữ 16 ký tự đầu (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Transcript.duration_s` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.engine` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.params_version` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.placeholder` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.segments` | cá nhân nhạy cảm | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | chữ đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003, và chỉ khi triển khai khai báo dữ liệu tổng hợp (F20 FR-017) |
| `Transcript.source` | không phải cá nhân |  |  |  |  |  |  |
| `Transcript.synthetic` | không phải cá nhân |  |  |  |  |  |  |
| `TranscriptSegment.confidence` | không phải cá nhân |  |  |  |  |  |  |
| `TranscriptSegment.end_s` | không phải cá nhân |  |  |  |  |  |  |
| `TranscriptSegment.speaker` | không phải cá nhân |  |  |  |  |  |  |
| `TranscriptSegment.start_s` | không phải cá nhân |  |  |  |  |  |  |
| `TranscriptSegment.text` | cá nhân nhạy cảm | lời nói đã thành chữ của người báo tin, đã che số điện thoại, để đọc yêu cầu cứu nạn (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin (`MemoryStore`: bộ nhớ, hoặc `<state_dir>/store.sqlite` khi dùng kho bền) | [Mục tiêu] 30 ngày sau khi đóng sự vụ, như tin gốc, theo chinh-sach-luu-giu.md; kho bộ nhớ thì mất khi tắt máy chủ | bàn trực xã, chỉ huy | chữ đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003, và chỉ khi triển khai khai báo dữ liệu tổng hợp (F20 FR-017) |
| `TranscriptSegment.unclear` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.abstained` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.actionability` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.category` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.credibility` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.criteria` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.decided_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `TriageDecision.evidence_ids` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.override_reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | phục vụ hoạt động của Ban Chỉ huy theo quy định của pháp luật (Luật 91/2025/QH15 Điều 19 khoản 1 điểm c); truy vết quyết định là nghĩa vụ lưu nhật ký của nhà cung cấp (Luật 134/2025/QH15 Điều 14 khoản 1 điểm c), không phải cơ sở xử lý | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `TriageDecision.rationale_model_version` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.rationale_source` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.rationale_vi` | cá nhân | lý do xếp mức có trích bằng chứng | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `TriageDecision.rule_hits` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.ruleset_version` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.urgency` | không phải cá nhân |  |  |  |  |  |  |
| `VoiceOverdueOut.due_at` | không phải cá nhân |  |  |  |  |  |  |
| `VoiceOverdueOut.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `VoiceOverdueOut.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `VoicePurgeIn.note` | cá nhân | quản trị ghi vì sao xóa âm thanh, ví dụ người gửi rút lại đồng ý; số điện thoại bị che trước khi ghi | tiếp nhận và xử lý phản ánh, kiến nghị về dữ liệu cá nhân, nghĩa vụ của bên kiểm soát khi xử lý không cần đồng ý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm đ, khoản 2 điểm d) | nhật ký quyết định (`AUDIO_PURGED`) | [Mục tiêu] 12 tháng theo chinh-sach-luu-giu.md (Vai A duyệt 23/12/2026) | quản trị ghi (quyền `voice.purge`); người đọc được nhật ký thấy | không |
| `VoicePurgeIn.reason` | không phải cá nhân |  |  |  |  |  |  |
| `VoicePurgeOut.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `VoicePurgeOut.purged` | không phải cá nhân |  |  |  |  |  |  |
| `VoiceTicketOut.ack_vi` | cá nhân | câu xác nhận đã nhận tin từ mẫu `TIEP_NHAN` đã duyệt, có mã phiếu của người gửi | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: dựng lại từ mẫu và mã phiếu | không lưu | người gửi tin | không |
| `VoiceTicketOut.ask_text_vi` | cá nhân | câu xin nhắn chữ từ mẫu `XIN_NHAN_CHU` đã duyệt, có mã phiếu của người gửi, khi máy chưa nghe được tin thoại (F20) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | không lưu riêng: dựng lại từ mẫu và mã phiếu | không lưu | người gửi tin | không |
| `VoiceTicketOut.automated` | không phải cá nhân |  |  |  |  |  |  |
| `VoiceTicketOut.ticket_code` | cá nhân | mã phiếu cấp ngay khi nhận tin, để người dân tra trạng thái (F05 GĐ1) | bảo vệ tính mạng, sức khỏe của người gặp nạn hoặc người khác trong trường hợp cấp bách (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a) | kho tin gốc và kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `VoiceTicketOut.transcript_status` | không phải cá nhân |  |  |  |  |  |  |

## Luồng dữ liệu ra ngoài

Cột cuối là số bản ghi dữ liệu cá nhân thật của người dân đã ra nước ngoài qua kênh đó; hiện là 0 vì hệ thống chỉ
chạy trên dữ liệu tổng hợp. Lệnh `check` dò mọi mô-đun của `backend/src/cuunan/` có nhập `httpx`, `anthropic`,
`openai`, `requests`, `urllib.request`, `http.client` hoặc `socket`; mô-đun nào chưa có ở cột Mô-đun thì báo lỗi.

| Kênh | Mô-đun | Chế độ bật | Nơi đặt máy chủ nhận | Dữ liệu đi qua | Biện pháp chặn | Kiểm thử | Dữ liệu cá nhân thật ra nước ngoài |
|---|---|---|---|---|---|---|---|
| Mô hình cục bộ (Ollama) | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | mọi chế độ khi đặt `CUUNAN_LLM_PROVIDER=ollama` | máy chạy hệ thống; máy chủ khác hoặc mô hình đuôi đám mây được coi là đám mây | văn bản tin đã che số; số liệu báo cáo tổng hợp; mã, mức, số người, phút của phương án điều động (F14) | `OllamaLocality` xếp máy chủ khác, mô hình đuôi đám mây và bí danh mà Ollama báo chạy ở máy khác vào nhóm đám mây, khi đó đi qua POL-003; vị trí chạy chưa được Ollama xác nhận thì hỏi lại ngay trước lời gọi mang văn bản, chạy ở máy khác thì không gửi tin đó (Vai A quyết ngày 23/12/2026 khi gộp PR #208) | `backend/tests/test_extraction_service.py::test_ollama_cloud_model_or_other_host_counts_as_cloud` | 0 |
| Mô hình nhúng cục bộ (Ollama, F09) | `cuunan/fusion/semantic.py` | tắt mặc định (`CUUNAN_DEDUP_EMBED_PROVIDER=none`); mọi chế độ khi đặt `ollama` | máy chạy hệ thống; máy chủ khác hoặc mô hình đuôi đám mây bị từ chối | văn bản tin đã che số, tên | mô hình chạy ngoài máy không bao giờ được gọi, kể cả bí danh Ollama vừa bật (hỏi lại trước mỗi lời gọi khi vị trí chưa được xác nhận); khóa bộ đệm là mã băm của văn bản đã che, vector chỉ nằm trong bộ nhớ | `backend/tests/test_dedup.py::test_embedder_off_this_machine_is_refused` | 0 |
| Mô hình đám mây (Anthropic) | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | chỉ ONLINE hoặc DEGRADED, cần `uv sync --extra cloud` | máy chủ của nhà cung cấp ở nước ngoài [chưa xác minh vùng] | văn bản tin đã che số, tên; số liệu báo cáo tổng hợp; mã, mức, số người, phút của phương án điều động, không có tên xã, tên đội, tọa độ (F14) | OFFLINE không gọi; POL-003 chặn văn bản còn số, thư điện tử, họ tên; chỉ dữ liệu tổng hợp tới khi có thỏa thuận xử lý dữ liệu | `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` | 0 |
| Cổng tương thích OpenAI | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | chỉ ONLINE hoặc DEGRADED, khi đặt `base_url` | theo `base_url`, luôn coi là đám mây | văn bản tin đã che số, tên; số liệu báo cáo tổng hợp; mã, mức, số người, phút của phương án điều động, không có tên xã, tên đội, tọa độ (F14) | luôn coi là đám mây (OFFLINE không gọi, chế độ khác qua POL-003); rủi ro mở R5 | `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` | 0 |
| Mô hình nhìn cục bộ (Ollama, mô tả ảnh F21) | `cuunan/extraction/vision.py` | mọi chế độ khi bật mô tả ảnh | chỉ máy chạy hệ thống hoặc máy cục bộ khai trong `local_hosts`; địa chỉ khác và mô hình đuôi đám mây bị từ chối khi khởi tạo | ảnh đã xóa EXIF, thu nhỏ | không có bản gọi mô hình đám mây cho ảnh; ONLINE vẫn chỉ gọi mô hình cục bộ | `backend/tests/test_vision.py::test_no_cloud_vision_client_exists`, `backend/tests/test_vision.py::test_non_local_vision_url_rejected_by_settings`, `backend/tests/test_image_offline.py::test_image_never_sent_to_cloud_online` | 0 |
| Lời dò kết nối (F19 US4) | `cuunan/modes/monitor.py` | chỉ khi đặt `CUUNAN_MODE_PROBE_URL` (mặc định không dò); dò khi chế độ khác OFFLINE, hoặc OFFLINE do chính bộ theo dõi hạ | theo địa chỉ cấu hình | không có: `HEAD` không thân, không tham số, không cookie, không khóa | địa chỉ có tên đăng nhập, mật khẩu hay tham số bị từ chối khi khởi động; `trust_env=False` | `backend/tests/test_mode_monitor.py::test_http_probe_carries_no_data`, `test_probe_address_must_be_http` | 0 |
| Lỗi HTTP của các kênh trên | `cuunan/extraction/service.py` | không tự gọi mạng; chỉ nhập `httpx` để nhận diện lỗi HTTP | không có | không có | không áp dụng | không áp dụng | 0 |
| Vết chạy của LangGraph (thư viện `langsmith`, gián tiếp) | `cuunan/graph/pipelines.py` | tắt mặc định; chỉ bật khi môi trường đặt `LANGSMITH_TRACING=true`; OFFLINE tắt hẳn bất kể biến môi trường | máy chủ của nhà cung cấp ở nước ngoài | vết chạy của đồ thị (có thể chứa trạng thái sự vụ) | `disable_remote_tracing()` khi khởi động ở OFFLINE; dự án không dùng dịch vụ này | `backend/tests/test_offline_network.py::test_offline_center_turns_off_langsmith_tracing_set_in_the_environment` | 0 |
| Dịch vụ bản đồ Goong (#16, tùy chọn) | `cuunan/geo/online/goong.py`, `cuunan/geo/service.py`, `cuunan/geo/cli.py` | tắt mặc định (`CUUNAN_GEO_PROVIDER=none`); gọi trực tiếp chỉ ở ONLINE (DEGRADED khi bật `CUUNAN_GEO_LIVE_IN_DEGRADED`), có khóa; OFFLINE không tạo máy khách; ma trận đường bộ chỉ khi `CUUNAN_ROUTING_PROVIDER=goong` | máy chủ của Goong (Công ty CP Công nghệ và Dịch vụ IMAP, Việt Nam) [chưa xác minh vị trí máy chủ] | thẻ địa danh (tên thôn, xã, tỉnh) tách khỏi tin; chuỗi người trực gõ ở ô địa chỉ; mã địa điểm; tọa độ đội và sự vụ cho ma trận chỉ khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` | POL-007 chặn SĐT, email, dáng tên người và tọa độ chưa được phép trước MỖI lượt gọi; trần lượt gọi mỗi ngày, ngắt mạch; gợi ý trực tuyến chỉ cho vai `geo.live`; ô địa chỉ của người dân chỉ dùng danh bạ cục bộ; khóa không bao giờ vào nhật ký hay phản hồi | `backend/tests/test_geo_service.py::test_offline_never_constructs_client`, `backend/tests/test_geo_service.py::test_suggest_with_personal_data_is_blocked_by_pol_007`, `backend/tests/test_geo_service.py::test_candidates_send_only_structured_tokens`, `backend/tests/test_api_geo.py::test_live_goong_needs_an_operator_identity`, `backend/tests/policy/test_pol_007_geo_service_pii.py::test_coords_need_explicit_opt_in` | 0 |
| Bot nhận tin của người dân (F05 US4): Zalo Bot, Telegram | `cuunan/intake/channels/zalo.py`, `cuunan/intake/channels/telegram.py`, `cuunan/intake/channels/download.py` | tắt mặc định; chỉ chạy khi đặt khóa bot trong `backend/.env` và chế độ khác OFFLINE | Zalo: Zalo Bot Platform (Việt Nam) [chưa xác minh vị trí máy chủ]; Telegram: nước ngoài | nhận về: tin, ảnh, tin thoại mà người dân tự gửi qua ứng dụng; gửi đi: mã cuộc trò chuyện và câu trả lời theo mẫu đã duyệt (mã phiếu, không có số, tên hay địa chỉ) | câu gửi đi qua POL-002; mã cuộc trò chuyện chỉ nằm trong kho dữ liệu cá nhân; khóa bot và nội dung tin không vào nhật ký; hiện chưa đặt khóa bot nào, chỉ chạy bản giả lập. Trước khi mở bot thật phải đánh giá lại dòng này, nhất là Telegram | `backend/tests/test_channel_adapters.py`, `backend/tests/test_channel_runtime.py::test_only_bots_with_a_token_run`, `backend/tests/test_channel_runtime.py::test_telegram_token_stays_out_of_logs_and_errors` | 0 |
| Bot gửi thẻ cho đội cứu hộ (F15 T025): Telegram | `cuunan/cards/channel_adapter.py` (gọi mạng qua `cuunan/intake/channels/telegram.py`) | tắt mặc định (`CUUNAN_TEAM_CHANNEL=simulated`); chỉ chạy khi đặt `telegram`, có khóa bot riêng, bật đăng nhập và ở ONLINE | Telegram: nước ngoài | gửi đi: mã phiếu, mức, tọa độ, Plus Code, tên xã, số người, nhóm dễ tổn thương, nguy hiểm, mã Telegram của đội trưởng; nhận về: nút bấm và lý do không tiếp cận được | thẻ không có số điện thoại, tên hay chữ địa chỉ thô; chỉ gửi sau khi người chỉ huy duyệt; chỉ tới đội trưởng của đội được giao; chữ nhận về được che trước khi vào nhật ký. Vị trí kèm nhóm dễ tổn thương là dữ liệu cá nhân có thể nhạy cảm và ra nước ngoài: phải đánh giá lại dòng này trước khi bật với dữ liệu thật (Vai A chưa duyệt) | `backend/tests/test_team_channel_adapter.py::test_nothing_leaves_the_machine_unless_online`, `backend/tests/test_team_channel_adapter.py::test_card_reaches_only_the_leader_of_the_team` | 0 |
| Máy chủ Zalo giả lập | `cuunan/intake/channels/fake_zalo.py` | kiểm thử và diễn tập | không có: trả lời ngay trong tiến trình (`httpx.MockTransport`) | dữ liệu tổng hợp | không mở cổng mạng | `backend/tests/test_channel_adapters.py` | 0 |
| Kiểu của bộ nối Goong | `cuunan/service/center.py` | không tự gọi mạng; chỉ nhập `httpx` để khai kiểu bộ truyền giả của kiểm thử cho GeoService | không có | không có | không áp dụng | không áp dụng | 0 |
| Lớp thiên tai của bản đồ | `cuunan/hazard/http.py` | chỉ ONLINE và `CUUNAN_HAZARD_LIVE=true`; DEGRADED, OFFLINE không gọi, dùng bản lưu | EODC (Áo), Open-Meteo, GDACS (Liên Hợp Quốc, EU) [chưa xác minh vị trí máy chủ] | khung bản đồ đã nới ra lưới 0,25° hoặc cả nước, ngày giờ; không có tọa độ sự vụ, không có dữ liệu người dân | chỉ https tới 5 máy chủ khai sẵn, không theo chuyển hướng; không đọc kho tin; kiểm chế độ trước mỗi lượt gọi | `backend/tests/hazard/test_service.py::test_no_network_outside_online_mode`, `backend/tests/hazard/test_service.py::test_live_switch_off_means_no_network` | 0 |
| Dịch vụ truy vết OpenTelemetry (F25, tùy chọn) | `cuunan/obs/tracing.py` | tắt mặc định (`CUUNAN_TRACE_ENABLED=false`); OFFLINE chỉ gửi tới máy cục bộ (127.0.0.1, ::1; `localhost` được ghim 127.0.0.1, không tra DNS); máy khác chỉ ở ONLINE hoặc DEGRADED và phải có tên trong `CUUNAN_TRACE_ALLOWED_HOSTS` | máy chạy hệ thống, hoặc máy chủ do đơn vị vận hành khai trong danh sách cho phép [chưa khai máy chủ ngoài nào] | tên đoạn, mã tin, mã sự vụ, kênh, chế độ, trạng thái, mức ưu tiên, số token, chi phí ước tính; không có văn bản tin, số điện thoại, tên, tọa độ | chỉ gửi thuộc tính trong danh sách cho phép (`_ALLOWED_KEYS`); `obs/scrub.py` che số điện thoại mọi dạng, thư điện tử, mã liên lạc trong giá trị; đích có tên đăng nhập, mật khẩu, hoặc không có trong danh sách bị từ chối khi khởi động; bộ gửi chạy nền, nuốt lỗi, không làm chậm tiếp nhận | `backend/tests/test_obs_export.py::test_offline_refuses_allowed_remote_host`, `backend/tests/test_obs_export.py::test_disallowed_endpoint_no_connection_one_warning`, `backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref`, `backend/tests/test_obs_privacy.py::test_s1_trace_attributes_allowlisted` | 0 |

Bàn 113 mô phỏng (F36, từ 24/12/2026) không có dòng ở bảng trên vì nó chạy ngay trong tiến trình (`cuunan/interop/sim.py`), không mở cổng mạng và không gì rời máy. Thẻ gửi tới nó có đúng bảy trường: mã sự vụ, loại việc an ninh do người trực chọn, mức, số người, vị trí kèm độ chính xác, xã, giờ báo đầu; không có số điện thoại, tên, mã phiếu, câu của người báo hay mã của người trực. Luật POL-019 chặn trường lạ, và chỉ người chỉ huy duyệt. Vị trí của một sự vụ có thể là dữ liệu cá nhân, nên trước khi có một kết nối thật phải có thỏa thuận với bên nhận (Luật 91/2025/QH15 Điều 37 khoản 2 điểm a) và đánh giá lại phần này. Kiểm thử: `backend/tests/interop/test_handoff_payload.py`. Phần này do Claude viết; Vai A rà.

Dịch vụ bản đồ Goong gộp từ #16 ngày 18/12/2026 (F28 T037): hai dòng trên và các dòng `GeoCandidateOut`, `SuggestionOut`, `GeoSuggestOut`, `GeoStatusOut`, `LocationCandidatesOut`, `LocationIn.label`, `LocationIn.place_ref`, `MessageIn.address`, `RawMessage.address_hint` ở mục Trường dữ liệu do Claude đề xuất khi gộp; Vai A rà. Điều kiện trước khi gửi dữ liệu thật tới Goong (F28 research.md câu hỏi 3, giả định mặc định; Vai A chưa duyệt): có hợp đồng xử lý dữ liệu, vì bên xử lý "Chỉ được tiếp nhận dữ liệu cá nhân sau khi có thỏa thuận, hợp đồng" (Luật 91/2025/QH15 Điều 37 khoản 2 điểm a, đã đọc bản gốc; `tu-phan-loai-ai.md`). Tới khi có hợp đồng, kênh này chỉ dùng với dữ liệu tổng hợp. Vị trí máy chủ của Goong chưa xác minh.

Nhánh F05 GĐ1 và F25 chuyển sang nền chung ngày 19/12/2026 (PR #85, #98, #100–#102): dòng truy vết OpenTelemetry ở bảng trên và các dòng `CallIn`, `DeviceLocationIn`, `MessageIn.location`, `TicketReceiptOut` ở mục Trường dữ liệu do Claude đề xuất khi chuyển; bỏ các dòng `MessageOut` và `MessageIn.received_at` vì hai trường đó không còn trong hợp đồng (form người dân nhận biên nhận, giờ nhận do hệ thống đặt). Vai A rà.

Ảnh tải lên trước (F05 T038), ngày 31/12/2026: các dòng `AttachmentOut`, `MessageIn.attachment_ids`, `MessageReceiptOut` do Claude đề xuất. Vai A rà.

## Rủi ro mở

Rủi ro chỉ ghi "đóng" khi kiểm thử ở cột 4 có trong repo và Vai A đã rà. Bản nháp này giữ mọi rủi ro ở trạng thái mở.

| Mã | Mô tả | Tính năng sửa | Kiểm thử đóng rủi ro | Trạng thái (mở/đóng) |
|---|---|---|---|---|
| R1 | Số máy bàn và họ tên trong tin có thể lọt qua bộ che (ví dụ tin không dấu "goi chi Lan so 0257 3823 456"; tin tổng hợp không dấu của AC-F28-13 "cuu voi, nuoc ngap toi mai roi, nha ong Nguyen Van T. o thon 3, goi so may ban nha 0257 3823 456"). Đã có che số máy bàn và chặn họ tên kèm đại từ xưng hô ở POL-003; bộ che tên đầy đủ của F06 chưa có | F06, F18 | `backend/tests/test_normalize.py::test_landline_is_masked_and_kept_for_callback_at_intake`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_honorific_with_name_blocked` (một phần) | mở |
| R2 | Ghi chú tự do khi gọi lại, khi duyệt phương án, lý do tự do khi đổi mức, tọa độ khi ghim vị trí đi vào nhật ký quyết định. Đã che số, tên, tọa độ trong chữ tự do và băm có muối tọa độ ghim; cần Vai A rà phạm vi | F02 | `backend/tests/test_ledger_redaction.py::test_phone_in_center_flow_never_reaches_ledger`, `backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` | mở |
| R3 | Dữ liệu cá nhân ở lại quá hạn. Từ 24/12/2026 có lệnh xóa theo hạn cho quản trị (`backend/src/cuunan/service/retention.py`): 30 ngày sau khi đóng sự vụ thì xóa số thật và nội dung tin (ghi đè trên đĩa), xóa tệp ảnh và tệp âm thanh (không ghi đè). Phần còn lại của rủi ro: không có lịch tự chạy, nên không ai chạy lệnh thì không gì bị xóa; `vault.sqlite` không mã hóa; phiên cũ trong `archive/` còn nguyên nội dung tin đã che số và lệnh chỉ đếm chứ không xóa; bộ đệm kết quả mô hình còn cụm địa chỉ chép nguyên văn từ tin và câu tả ảnh, lệnh không đụng tới; tệp ảnh còn lại sau khi làm mới dữ liệu demo hay đặt lại phiên chỉ được đếm; số do cán bộ gõ vào ghi chú không gắn với tin nào nên chỉ mất khi mọi tin và phản ánh đều đã tới hạn; khóa băm của số còn ở tin và sự vụ | F05, F28 (xóa theo hạn), F26 (quyền xem số thật) | `backend/tests/test_retention.py::test_everything_personal_goes_thirty_days_after_closing`, `backend/tests/test_retention.py::test_the_purge_survives_a_restart_and_leaves_no_trace_on_disk` (một phần) | mở |
| R4 | Nhật ký quyết định chỉ ghi thêm nên không xóa được từng bản ghi. Vai A duyệt ngày 23/12/2026 thời hạn 12 tháng; lệnh xóa theo hạn xóa nguyên tệp chuỗi đã cất quá 12 tháng. Chuỗi đang dùng không bị cắt: bản ghi quá hạn trong đó chỉ được đếm, và chưa có thao tác cất chuỗi nào ngoài làm mới dữ liệu demo | F02, F28 T043 | `backend/tests/test_retention.py::test_an_archived_chain_goes_as_a_whole_after_a_year`, `backend/tests/test_retention.py::test_the_live_chain_is_reported_and_never_cut` (một phần) | mở |
| R5 | Cổng tương thích OpenAI được dựng cả khi dữ liệu không được đánh dấu tổng hợp | F07 T028 | chưa có | mở |
| R6 | Đọc và luồng sự kiện (`/api/incidents`, `/api/events`) chưa đòi định danh ở GĐ1 | F26, F12 T059 | chưa có | mở |
