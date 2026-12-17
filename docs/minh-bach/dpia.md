# Đánh giá tác động xử lý dữ liệu cá nhân (DPIA): bản nháp

> **Trạng thái: bản nháp, chưa được Vai A duyệt.** Claude soạn ngày 16/12/2026 theo F28 T034 (Vai A là Minh). Căn cứ
> pháp lý ghi "[chưa xác minh điều khoản]" cho tới khi đối chiếu văn bản gốc (F28 T041). Thời hạn lưu mang nhãn
> [Mục tiêu] cho tới khi đội chốt `chinh-sach-luu-giu.md` (F28 T043). Mọi dữ liệu trong repo và trong buổi demo là dữ
> liệu tổng hợp (số dạng 0900000xxx); chưa xử lý dữ liệu cá nhân thật của người dân.
>
> Hai bảng "Trường dữ liệu" và "Luồng dữ liệu ra ngoài" được lệnh
> `uv run --project backend python tools/transparency_pack.py check --only dpia` đối chiếu với mã: thêm một trường vào
> hợp đồng hay một mô-đun gọi mạng mà chưa thêm dòng ở đây thì lệnh thoát mã 7.

## Mô tả xử lý

- **Hệ thống**: [Tên dự án], trợ lý hỗ trợ ra quyết định cho Ban Chỉ huy Phòng thủ dân sự cấp xã. AI đề xuất, người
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
`vault.sqlite`, còn `store.sqlite` được cất vào `archive/` như mọi tệp phiên.

| Hợp đồng.trường | Loại | Mục đích | Cơ sở pháp lý | Nơi lưu | Thời hạn lưu | Ai được xem | Ra khỏi hệ thống |
|---|---|---|---|---|---|---|---|
| `Assignment.access_point_only` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.capacity_warning` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.crosses_closure` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.eta_minutes` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.mode` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.people_total` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.route_ref` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.route_source` | không phải cá nhân |  |  |  |  |  |  |
| `Assignment.team_id` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.area_count` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.identifier` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.msg_type` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.references` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.sender` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.sent` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.status` | không phải cá nhân |  |  |  |  |  |  |
| `CAPAlert.xml` | không phải cá nhân |  |  |  |  |  |  |
| `CallbackAnswers.danger` | cá nhân nhạy cảm | kết quả gọi lại có cấu trúc (F10 GĐ1): nguy hiểm đang gặp, có thể có thương tích, sức khỏe | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.people` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): số người cần cứu | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.where` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): nơi ở theo lời người được gọi | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackAnswers.who` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): ai đang cần cứu (có thể có họ tên) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackIn.answers` | cá nhân | kết quả gọi lại có cấu trúc (F10 GĐ1): bốn câu hỏi cố định | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định giữ bản đã che số, tên, tọa độ | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CallbackIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `CallbackIn.result` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenMessage.automated` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.body_vi` | cá nhân | nội dung tin gửi người dân từ mẫu đã duyệt | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenMessage.channel` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `CitizenMessage.template_id` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenMessage.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `CitizenReplyIn.kind` | cá nhân | người dân tự báo còn nguy hiểm hay đã an toàn qua mã phiếu (F16) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký quyết định (`CITIZEN:REPLY`) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `CitizenReplyOut.closed` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.message_vi` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.status_vi` | không phải cá nhân |  |  |  |  |  |  |
| `CitizenReplyOut.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ClosureLayer.content_hash` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.flood_source_version` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.layer_id` | không phải cá nhân |  |  |  |  |  |  |
| `ClosureLayer.polygons` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.captured_at` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.closure_id` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.depth_class` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.drawn_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ClosurePolygon.kind` | không phải cá nhân |  |  |  |  |  |  |
| `ClosurePolygon.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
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
| `DecisionLogEntry.action` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.actor_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.actor_kind` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.at` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.idempotency_key` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.inputs_hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.payload` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DecisionLogEntry.prev_hash` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.ruleset_version` | không phải cá nhân |  |  |  |  |  |  |
| `DecisionLogEntry.seq` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `DispatchPlan.assignments` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.closures_changed` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.closures_snapshot` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.fallback_pairs` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.held_for_review` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.objective` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.plan_id` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.solver` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.solver_version` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.status` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.travel_time_source` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.unassigned` | không phải cá nhân |  |  |  |  |  |  |
| `DispatchPlan.unassigned_reasons` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.flagged_at` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.kind` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.reasons` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.score` | không phải cá nhân |  |  |  |  |  |  |
| `DuplicateCandidate.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.at` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.callback_result` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.detail` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `EvidenceItem.evidence_id` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.illustrative` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.source` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.superseded_by` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.type` | không phải cá nhân |  |  |  |  |  |  |
| `EvidenceItem.weight` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.asks_for_help` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.channel` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.contact_lost` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.extraction_confidence` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.hazards` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.is_reshare` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.missing_fields` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.partly_safe` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.people_count` | cá nhân | số người cần cứu của một hộ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.reporter_is_victim` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.says_already_safe` | cá nhân | đánh giá tình huống của người báo tin để xếp ưu tiên | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `ExtractedRequest.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.source` | không phải cá nhân |  |  |  |  |  |  |
| `ExtractedRequest.vulnerable` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ExtractedRequest.water_trend` | không phải cá nhân |  |  |  |  |  |  |
| `FlagReviewIn.conclusion` | không phải cá nhân |  |  |  |  |  |  |
| `FlagReviewIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ImageIn.data_b64` | cá nhân nhạy cảm | ảnh hiện trường kèm tin kêu cứu, để người trực xem và mô hình cục bộ mô tả (F21) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho ảnh trên đĩa của máy chạy hệ thống (`CUUNAN_MEDIA_DIR`, đã xóa EXIF, tên tệp là băm) | [Mục tiêu] theo chinh-sach-luu-giu.md; tệp ảnh còn trên đĩa tới khi đặt lại phiên | bàn trực xã, chỉ huy | chỉ tới mô hình cục bộ (Ollama trên máy chạy hệ thống); không bao giờ tới mô hình đám mây |
| `ImageIn.mime` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.arrived_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.assigned_team_id` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.credibility` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.evidence` | cá nhân | bằng chứng kiểm chứng, gồm kết quả gọi lại | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.first_reported_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.hazards` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.independent_sources` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.last_confirmed_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.last_update_at` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.merged_into` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.people_count` | cá nhân | số người cần cứu của một hộ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.possible_duplicates` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.report_ids` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.requests` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.split_from` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.state` | không phải cá nhân |  |  |  |  |  |  |
| `Incident.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `Incident.triage` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Incident.vulnerable` | cá nhân nhạy cảm | xếp ưu tiên (sàn P1 cho người dễ tổn thương, thương tích) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Incident.water_trend` | không phải cá nhân |  |  |  |  |  |  |
| `LedgerAnchorRef.hash` | không phải cá nhân |  |  |  |  |  |  |
| `LedgerAnchorRef.seq` | không phải cá nhân |  |  |  |  |  |  |
| `Location.accuracy_m` | không phải cá nhân |  |  |  |  |  |  |
| `Location.commune_code` | cá nhân | địa bàn xã của sự vụ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.commune_name` | cá nhân | địa bàn xã của sự vụ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.confidence` | không phải cá nhân |  |  |  |  |  |  |
| `Location.in_area` | không phải cá nhân |  |  |  |  |  |  |
| `Location.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.old_admin_text` | cá nhân | giải địa chỉ khi tin không có tọa độ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `Location.plus_code` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `Location.province_name` | cá nhân | địa bàn tỉnh của sự vụ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `Location.raw_text` | cá nhân | giải địa chỉ khi tin không có tọa độ | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `Location.resolution` | không phải cá nhân |  |  |  |  |  |  |
| `Location.uncertainty_m` | không phải cá nhân |  |  |  |  |  |  |
| `LocationIn.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `LocationIn.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `LocationIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `MergeIncidentsIn.absorb_incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `MergeIncidentsIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `MessageIn.channel` | không phải cá nhân |  |  |  |  |  |  |
| `MessageIn.images` | cá nhân nhạy cảm | ảnh hiện trường kèm tin kêu cứu, để người trực xem và mô hình cục bộ mô tả (F21) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho ảnh trên đĩa của máy chạy hệ thống (`CUUNAN_MEDIA_DIR`, đã xóa EXIF, tên tệp là băm) | [Mục tiêu] theo chinh-sach-luu-giu.md; tệp ảnh còn trên đĩa tới khi đặt lại phiên | bàn trực xã, chỉ huy | chỉ tới mô hình cục bộ (Ollama trên máy chạy hệ thống); không bao giờ tới mô hình đám mây |
| `MessageIn.phone` | cá nhân | liên lạc lại người báo tin; gộp trùng theo số đã băm | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho dữ liệu cá nhân (PiiVault; bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, đội được giao (tra số có ghi nhật ký) | không |
| `MessageIn.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `MessageIn.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `MessageIn.text` | cá nhân nhạy cảm | trích xuất yêu cầu cứu nạn từ tin gốc | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `MessageOut.image_ids` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.merged` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.priority` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.state` | không phải cá nhân |  |  |  |  |  |  |
| `MessageOut.ticket_code` | cá nhân | mã theo dõi cho người dân tra trạng thái | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, người giữ mã | không |
| `NeedsReviewItem.attempts` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.item_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.priority_at_flag` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.reason` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.replaced_by` | không phải cá nhân |  |  |  |  |  |  |
| `NeedsReviewItem.rerun_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `NeedsReviewItem.status` | không phải cá nhân |  |  |  |  |  |  |
| `OnSiteIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `OnSiteIn.who_role` | không phải cá nhân |  |  |  |  |  |  |
| `PendingDecisionIn.approve` | không phải cá nhân |  |  |  |  |  |  |
| `PendingDecisionIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PendingPolicyAction.action` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `PendingPolicyAction.action_id` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.decided_at` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.decided_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `PendingPolicyAction.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PendingPolicyAction.requested_at` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.result` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.rules` | không phải cá nhân |  |  |  |  |  |  |
| `PendingPolicyAction.status` | không phải cá nhân |  |  |  |  |  |  |
| `PiiVault.so_that` | cá nhân | liên lạc lại người báo tin; gộp trùng theo số đã băm | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho dữ liệu cá nhân (PiiVault; bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, đội được giao (tra số có ghi nhật ký) | không |
| `PlanDecision.approve` | không phải cá nhân |  |  |  |  |  |  |
| `PlanDecision.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `PlanDecision.swaps` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.reason_vi` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.rule_id` | không phải cá nhân |  |  |  |  |  |  |
| `PolicyVerdict.verdict` | không phải cá nhân |  |  |  |  |  |  |
| `PriorityIn.priority` | không phải cá nhân |  |  |  |  |  |  |
| `PriorityIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ProposedAction.action` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.actor_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ProposedAction.actor_kind` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.actor_role` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `ProposedAction.payload` | cá nhân | tải trọng của thao tác; có thể chứa chữ tự do | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `RawMessage.attachments` | cá nhân nhạy cảm | tệp đính kèm của tin (ảnh, vị trí) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `RawMessage.channel` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.contact_ref` | cá nhân | trỏ tới số liên lạc mà không mang số thô (bút danh) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `RawMessage.msg_id` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.received_at` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.reported_location` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `RawMessage.sender_kind` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.source_ref` | không phải cá nhân |  |  |  |  |  |  |
| `RawMessage.text` | cá nhân nhạy cảm | trích xuất yêu cầu cứu nạn từ tin gốc | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho tin gốc (bộ nhớ ở GĐ0) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | văn bản đã che số và tên tới mô hình đám mây chỉ ở ONLINE, qua POL-003 |
| `ReasonIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `ReplayIn.limit` | không phải cá nhân |  |  |  |  |  |  |
| `ReplayIn.scenario` | không phải cá nhân |  |  |  |  |  |  |
| `ReplayIn.speed` | không phải cá nhân |  |  |  |  |  |  |
| `ReplaySeekIn.to` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approval_id` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approved_at` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.approver_id` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `ReportApproval.fingerprint` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproval.report_id` | không phải cá nhân |  |  |  |  |  |  |
| `ReportApproveIn.fingerprint` | không phải cá nhân |  |  |  |  |  |  |
| `ReportedLocation.accuracy_m` | không phải cá nhân |  |  |  |  |  |  |
| `ReportedLocation.lat` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ReportedLocation.lon` | cá nhân nhạy cảm | định vị người cần cứu để xếp ưu tiên và điều động | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm); nhật ký chỉ giữ băm có muối | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy, đội được giao | không |
| `ReportedLocation.source` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.action` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.priority` | không phải cá nhân |  |  |  |  |  |  |
| `ReviewDecision.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `SitRep.anchor_taken_at` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.approval` | cá nhân | đối tượng con chứa trường cá nhân (xem dòng của lớp con) | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `SitRep.cap` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.created_at` | không phải cá nhân |  |  |  |  |  |  |
| `SitRep.created_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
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
| `SplitIn.reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `SplitIn.report_id` | không phải cá nhân |  |  |  |  |  |  |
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
| `TeamUpdateIn.note` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `TeamUpdateIn.status` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.abstained` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.actionability` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.category` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.credibility` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.criteria` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.decided_by` | cá nhân | truy vết ai thao tác hoặc phê duyệt | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | chỉ huy, quản trị | không |
| `TriageDecision.evidence_ids` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.incident_id` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.model_version` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.override_reason` | cá nhân | ghi lý do của người dùng hệ thống để truy vết | thực hiện nhiệm vụ của Ban Chỉ huy; truy vết quyết định (Luật 134/2025/QH15) [chưa xác minh điều khoản] | nhật ký quyết định (chữ tự do đã che số, tên, tọa độ: F02) | [Mục tiêu] theo chinh-sach-luu-giu.md (nhật ký quyết định) | bàn trực xã, chỉ huy, quản trị | không |
| `TriageDecision.rationale_vi` | cá nhân | lý do xếp mức có trích bằng chứng | xử lý khẩn cấp để bảo vệ tính mạng, sức khỏe (Luật 91/2025/QH15) [chưa xác minh điều khoản] | kho sự vụ (bộ nhớ ở GĐ0; Postgres thí điểm) | [Mục tiêu] theo chinh-sach-luu-giu.md; GĐ0 trong bộ nhớ, mất khi tắt máy chủ | bàn trực xã, chỉ huy | không |
| `TriageDecision.rule_hits` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.ruleset_version` | không phải cá nhân |  |  |  |  |  |  |
| `TriageDecision.urgency` | không phải cá nhân |  |  |  |  |  |  |

## Luồng dữ liệu ra ngoài

Cột cuối là số bản ghi dữ liệu cá nhân thật của người dân đã ra nước ngoài qua kênh đó; hiện là 0 vì hệ thống chỉ
chạy trên dữ liệu tổng hợp. Lệnh `check` dò mọi mô-đun của `backend/src/cuunan/` có nhập `httpx`, `anthropic`,
`openai`, `requests`, `urllib.request`, `http.client` hoặc `socket`; mô-đun nào chưa có ở cột Mô-đun thì báo lỗi.

| Kênh | Mô-đun | Chế độ bật | Nơi đặt máy chủ nhận | Dữ liệu đi qua | Biện pháp chặn | Kiểm thử | Dữ liệu cá nhân thật ra nước ngoài |
|---|---|---|---|---|---|---|---|
| Mô hình cục bộ (Ollama) | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | mọi chế độ khi đặt `CUUNAN_LLM_PROVIDER=ollama` | máy chạy hệ thống; máy chủ khác hoặc mô hình đuôi đám mây được coi là đám mây | văn bản tin đã che số; số liệu báo cáo tổng hợp | `OllamaLocality` xếp máy chủ khác vào nhóm đám mây, khi đó đi qua POL-003 | `backend/tests/test_extraction_service.py::test_ollama_cloud_model_or_other_host_counts_as_cloud` | 0 |
| Mô hình đám mây (Anthropic) | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | chỉ ONLINE hoặc DEGRADED, cần `uv sync --extra cloud` | máy chủ của nhà cung cấp ở nước ngoài [chưa xác minh vùng] | văn bản tin đã che số, tên; số liệu báo cáo tổng hợp | OFFLINE không gọi; POL-003 chặn văn bản còn số, thư điện tử, họ tên; chỉ dữ liệu tổng hợp tới khi có thỏa thuận xử lý dữ liệu | `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` | 0 |
| Cổng tương thích OpenAI | `cuunan/extraction/llm.py`, `cuunan/reports/rewrite.py` | chỉ ONLINE hoặc DEGRADED, khi đặt `base_url` | theo `base_url`, luôn coi là đám mây | văn bản tin đã che số, tên; số liệu báo cáo tổng hợp | luôn coi là đám mây (OFFLINE không gọi, chế độ khác qua POL-003); rủi ro mở R5 | `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` | 0 |
| Mô hình nhìn cục bộ (Ollama, mô tả ảnh F21) | `cuunan/extraction/vision.py` | mọi chế độ khi bật mô tả ảnh | chỉ máy chạy hệ thống hoặc máy cục bộ khai trong `local_hosts`; địa chỉ khác và mô hình đuôi đám mây bị từ chối khi khởi tạo | ảnh đã xóa EXIF, thu nhỏ | không có bản gọi mô hình đám mây cho ảnh; ONLINE vẫn chỉ gọi mô hình cục bộ | `backend/tests/test_vision.py::test_no_cloud_vision_client_exists`, `backend/tests/test_vision.py::test_non_local_vision_url_rejected_by_settings`, `backend/tests/test_image_offline.py::test_image_never_sent_to_cloud_online` | 0 |
| Lời dò kết nối (F19 US4) | `cuunan/modes/monitor.py` | chỉ khi đặt `CUUNAN_MODE_PROBE_URL` (mặc định không dò); dò khi chế độ khác OFFLINE, hoặc OFFLINE do chính bộ theo dõi hạ | theo địa chỉ cấu hình | không có: `HEAD` không thân, không tham số, không cookie, không khóa | địa chỉ có tên đăng nhập, mật khẩu hay tham số bị từ chối khi khởi động; `trust_env=False` | `backend/tests/test_mode_monitor.py::test_http_probe_carries_no_data`, `test_probe_address_must_be_http` | 0 |
| Lỗi HTTP của các kênh trên | `cuunan/extraction/service.py` | không tự gọi mạng; chỉ nhập `httpx` để nhận diện lỗi HTTP | không có | không có | không áp dụng | không áp dụng | 0 |
| Vết chạy của LangGraph (thư viện `langsmith`, gián tiếp) | `cuunan/graph/pipelines.py` | tắt mặc định; chỉ bật khi môi trường đặt `LANGSMITH_TRACING=true`; OFFLINE tắt hẳn bất kể biến môi trường | máy chủ của nhà cung cấp ở nước ngoài | vết chạy của đồ thị (có thể chứa trạng thái sự vụ) | `disable_remote_tracing()` khi khởi động ở OFFLINE; dự án không dùng dịch vụ này | `backend/tests/test_offline_network.py::test_offline_center_turns_off_langsmith_tracing_set_in_the_environment` | 0 |

Dịch vụ bản đồ và địa chỉ trong nước (nhánh `feat/goong-geo`) chưa gộp; thêm dòng khi gộp (F28 T037).

## Rủi ro mở

Rủi ro chỉ ghi "đóng" khi kiểm thử ở cột 4 có trong repo và Vai A đã rà. Bản nháp này giữ mọi rủi ro ở trạng thái mở.

| Mã | Mô tả | Tính năng sửa | Kiểm thử đóng rủi ro | Trạng thái (mở/đóng) |
|---|---|---|---|---|
| R1 | Số máy bàn và họ tên trong tin có thể lọt qua bộ che (ví dụ tin không dấu "goi chi Lan so 0257 3823 456"). Đã có che số máy bàn và chặn họ tên kèm đại từ xưng hô ở POL-003; bộ che tên đầy đủ của F06 chưa có | F06, F18 | `backend/tests/test_normalize.py::test_landline_is_masked_and_kept_for_callback_at_intake`, `backend/tests/policy/test_pol_003_cloud_pii.py::test_honorific_with_name_blocked` (một phần) | mở |
| R2 | Ghi chú tự do khi gọi lại, khi duyệt phương án, lý do tự do khi đổi mức, tọa độ khi ghim vị trí đi vào nhật ký quyết định. Đã che số, tên, tọa độ trong chữ tự do và băm có muối tọa độ ghim; cần Vai A rà phạm vi | F02 | `backend/tests/test_ledger_redaction.py::test_phone_in_center_flow_never_reaches_ledger`, `backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates` | mở |
| R3 | Kho dữ liệu cá nhân không xóa theo hạn. Bản bộ nhớ: số thật mất khi tắt máy chủ. Bản bền (`vault.sqlite`, F03 T017): số thật ở lại trên đĩa, không mã hóa, tới khi làm mới dữ liệu hoặc chạy lệnh đặt lại; bản lưu trữ `archive/` vẫn giữ văn bản tin đã che số | F05 (kho dữ liệu cá nhân, đang làm), F26 (quyền xem số thật) | chưa có | mở |
| R4 | Nhật ký quyết định chỉ ghi thêm nên không xóa được từng bản ghi; thời hạn lưu và cách ẩn danh khi hết hạn chưa chốt | F02, F28 T043 | chưa có | mở |
| R5 | Cổng tương thích OpenAI được dựng cả khi dữ liệu không được đánh dấu tổng hợp | F07 T028 | chưa có | mở |
| R6 | Đọc và luồng sự kiện (`/api/incidents`, `/api/events`) chưa đòi định danh ở GĐ1 | F26, F12 T059 | chưa có | mở |
