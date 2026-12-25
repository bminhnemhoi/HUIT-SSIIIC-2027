# Mô hình dữ liệu (Data Model): F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Mọi hợp đồng mới là Pydantic v2 strict (`extra="forbid"`), thời gian có múi giờ. Tên trường tiếng Anh theo quy ước của
`backend/src/cuunan/domain/models.py`; nhãn hiển thị tiếng Việt có dấu.

## 1. `TaskCard` (mới, GĐ1)

| Trường | Kiểu | Nguồn | Ràng buộc |
|---|---|---|---|
| `card_id` | `str` | sinh mới | Duy nhất |
| `idempotency_key` | `str` | SHA-256 của `plan_id`, `incident_id`, `team_id` | Duy nhất trong các thẻ hiệu lực |
| `plan_id`, `incident_id`, `team_id` | `str` | `DispatchPlan`, `Assignment` | `team_id` trùng `Incident.assigned_team_id` lúc sinh |
| `version` | `int` | | Bắt đầu 1, tăng khi trường quan trọng đổi (mục 3) |
| `status` | `Literal["hieu_luc", "thu_hoi"]` | | |
| `revoked_reason` | `str \| None` | | Bắt buộc khi `status = thu_hoi`, cấm khi `hieu_luc` (validator) |
| `ticket_code` | `str` | `Incident.ticket_code` | |
| `priority`, `rationale_vi` | `str \| None` | `TriageDecision` | |
| `lat`, `lon` | `float \| None` | `Location` | Cùng có hoặc cùng không |
| `plus_code` | `str \| None` | `Location.plus_code`, hoặc `geo/pluscode.encode(lat, lon)` | Khi có tọa độ thì mã phải giải ra ô chứa tọa độ (validator) |
| `address_new` | `str \| None` | `Location.commune_name`, `Location.province_name` | |
| `address_old` | `str \| None` | `Location.old_admin_text` | Nguyên văn người dân dùng |
| `raw_place_text` | `str \| None` | `Location.raw_text` đã che số điện thoại | Dùng khi chưa có tọa độ |
| `place_note_vi` (25/12) | `str \| None` | `geo/place_note.py::place_note_vi` | Có khi tọa độ là tâm xã hay điểm của thôn (FR-015); xóa cùng nội dung tin và trên bản thu hồi |
| `people_count` | `int \| None` | `Incident` | |
| `vulnerable`, `hazards` | `list[str]` | `Incident` | Giá trị của `Vulnerable`, `Hazard` |
| `mode` | `TeamMode` | `Assignment.mode` | `duong_bo`, `ca_no`, `di_bo` |
| `route_ref`, `eta_minutes` | `str \| None`, `float` | `Assignment` | Chỉ cho đội; không bao giờ vào tin gửi người dân |
| `has_contact` | `bool` | có `contact_ref` trong các yêu cầu của sự vụ | Thẻ không mang số; số lấy qua điểm vào xem số (mục 5) |
| `approver_id` | `str` | `DispatchPlan.approver_id` | |
| `people_carried` (F14 T027) | `int \| None` | `Assignment.people_carried` của lệnh chính | Chỉ có khi sự vụ được tách cho nhiều đội |
| `support_teams` (F14 T027) | `list[tuple[str, int \| None]]` | `DispatchPlan.support_assignments` của cùng sự vụ: (mã đội, số người đội đó chở) | GĐ1 đội hỗ trợ không có thẻ riêng; thẻ của đội chính ghi để đội trưởng phối hợp (Vai A duyệt 18/12/2026) |
| `drill` (24/12) | `bool`, mặc định `False` | `CommandCenter.rehearsal_mode` lúc sinh thẻ: dữ liệu tổng hợp VÀ CAP không ở `Actual` | `True` thì giao diện và tin gửi đội có dòng đầu "DIỄN TẬP: không phải tình hình thật" (FR-014). Chặt hơn báo cáo nhanh: lệnh thật bị coi là tập là hại nhất, nên không chắc thì không ghi |
| `approved_at` | `datetime` | thời điểm của bản ghi `PLAN:DA_DUYET` | |
| `households` | `list[str]` | mã hộ F38 liên kết với sự vụ | Rỗng khi F38 chưa có |
| `changed_fields` | `list[str]` | so với phiên bản trước | Rỗng ở `version = 1` |
| `channel_delivered` | `bool \| None` | cổng `TeamChannel` | `None` khi phiên bản này chưa gửi qua kênh |
| `channel_simulated` | `bool` | cổng `TeamChannel` | `True` thì giao diện ghi "mô phỏng" |
| `channel_version` | `int \| None` | cổng `TeamChannel` | Phiên bản mới nhất đội đã nhận; `None` khi chưa nhận bản nào |
| `created_at`, `updated_at` | `datetime` | | |

Trường thiếu dữ liệu: giao diện hiện "chưa có" (FR-003); thiếu tọa độ thì hiện "chưa có tọa độ" kèm `raw_place_text`. Hàm
dựng thẻ không đoán tọa độ hay địa chỉ.

## 2. `TeamAction` (mở rộng `TeamUpdateIn`, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | `str` | |
| `status` | `Literal["nhan", "da_toi", "da_an_toan", "khong_tiep_can"]` | `da_toi` mới |
| `note` | `str` | Tối đa 300 ký tự; bắt buộc không rỗng với `khong_tiep_can` từ GĐ1 |
| `client_action_id` | `str \| None` | Mới; trùng thì coi là chạm đúp hay gửi lại, trả lời là đã ghi. Từ 24/12/2026 không giới hạn 3 giây; kho giữ mã băm của 2.000 lần bấm gần nhất |

Thao tác hợp lệ theo trạng thái sự vụ:

| Thao tác | Trạng thái cho phép | Kết quả |
|---|---|---|
| `nhan` | `ASSIGNED` | sang `EN_ROUTE`, gửi `DOI_DANG_DEN` |
| `da_toi` | `EN_ROUTE`, chưa có `arrived_at` | ghi `arrived_at`, không đổi trạng thái |
| `da_an_toan` | `EN_ROUTE` | sang `RESOLVED`, đội về `san_sang`, thẻ thu hồi với lý do "đã xong" |
| `khong_tiep_can` | `EN_ROUTE` | sang `BLOCKED` rồi `TRIAGED`, bỏ `assigned_team_id`, đội về `san_sang`, thẻ thu hồi với lý do "đội báo không tiếp cận được" (F14 đọc lý do này để ưu tiên đội khác) |

Sai trạng thái: 409, thông báo tiếng Việt theo contracts/task-card-api.md, dữ liệu không đổi.

## 3. Trường mới của `Incident`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `arrived_at` | `datetime \| None` | Ghi một lần; chỉ khi `state = EN_ROUTE`; xóa khi sự vụ quay về `TRIAGED` |

Sửa `Incident` là sửa hợp đồng: kiểm thử hợp đồng sửa trong cùng thay đổi (nguyên tắc II). Bảng chuyển của F01 không đổi.

Trường quan trọng để tăng `version` của thẻ: `lat`, `lon`, `plus_code`, `address_new`, `address_old`, `place_note_vi`, `people_count`,
`vulnerable`, `hazards`, `households`.

## 4. Bản ghi nhật ký (F02)

| Hành động | Tác nhân | Payload | Khi nào |
|---|---|---|---|
| `CARD:TAO` | hệ thống, kèm `approver_id` | `card_id`, `idempotency_key`, `plan_id`, `incident_id`, `team_id` | thẻ sinh lần đầu |
| `CARD:CAP_NHAT` | hệ thống | `card_id`, `version`, `changed_fields` | trường quan trọng đổi |
| `CARD:THU_HOI` | người hoặc hệ thống gây ra | `card_id`, `reason` | sự vụ rời đội, xong, hoặc chỉ huy hủy |
| `TEAM:DA_TOI` | đội trưởng (`human`, mã người, `doi_truong`) | `incident_id`, `team_id`, `arrived_at` | thao tác `da_toi` |
| `CONTACT:XEM` | người xem | `card_id`, `report_id` | mỗi lần xem số, ghi trước khi trả số |
| `AUTH:TU_CHOI` | người gọi | theo F26, `reason = "phạm vi đội"` | đội khác thao tác hoặc xem số |

Ba nút có sẵn vẫn ghi bản ghi chuyển trạng thái như hiện nay (`center.py:198`, `_walk`). Không bản ghi nào chứa số điện
thoại hay địa chỉ thô, chỉ có mã (AC-F15-13). `CONTACT:XEM` không ghi `contact_ref` như bản 10/12: F02 không cho khóa liên
lạc vào nhật ký, vì nhật ký không xóa được mà khóa nối được các tin của cùng một người.

## 5. Xem số liên lạc (GĐ1)

`ContactReveal`: `card_id`, `phone` (dạng chuẩn từ `PiiVault.reveal`), `sender_kind` (số của người gặp nạn hay người thân,
bổ sung 23/12/2026), `valid_until` (5 phút [Mục tiêu]). Chỉ trả cho đội
trưởng có `team_id` trùng `assigned_team_id`, sự vụ ở `ASSIGNED` hoặc `EN_ROUTE`, thẻ `hieu_luc`; hoặc cho `truc_xa`,
`chi_huy`. Không đi qua luồng sự kiện, không lưu ở trình duyệt.

## 6. Sự kiện thời gian thực

| Sự kiện | Dữ liệu | Khi nào |
|---|---|---|
| `card.upserted` | `TaskCard` (không có số) | sinh hoặc cập nhật |
| `card.revoked` | `card_id`, `team_id`, `reason` | thu hồi |

Phát qua `store.emit` (`backend/src/cuunan/store/memory.py:38`), cùng luồng với `incident.upserted` (`center.py:189-190`).

## 7. Cổng kênh đội `TeamChannel` (GĐ1)

```text
send_card(card: TaskCard) -> DeliveryResult(delivered: bool, simulated: bool, error: str | None)
revoke_card(card: TaskCard) -> DeliveryResult                 # thẻ đã mang lý do thu hồi
link(sender_ref: str) -> TeamLink(user_id, team_id) | None    # tài khoản đội trưởng của người bấm nút
```

Nút bấm từ kênh đi qua `CommandCenter.team_channel_reply`, cùng hàm thao tác đội. Bản mô phỏng giữ 200 tin gần nhất trong
bộ nhớ và trả `simulated = True`. Bộ chuyển đổi kênh thật ánh xạ `sender_ref` sang tài khoản
đội trưởng qua trường `telegram_id` của tài khoản F26; chỉ chạy ở ONLINE, chế độ khác thì trả `delivered = False` mà
không gọi ra ngoài (T025, `backend/src/cuunan/cards/channel_adapter.py`).

## 8. Dấu "đã kiểm tra" sang sổ hộ của F38 (GĐ1)

| Trường của F38 `HouseholdStatus` | Giá trị F15 ghi |
|---|---|
| `household_id` | hộ trong `TaskCard.households` |
| `state` | `da_kiem_tra` |
| `source` | `doi_danh_dau` |
| `actor_id` | mã đội trưởng bấm |
| `at` | giờ máy chủ |
| `incident_id` | sự vụ của thẻ |
| `episode_id` | đợt hiện hành của F38 |

Điều kiện: thẻ `hieu_luc`, hộ nằm trong `households`, người bấm là đội trưởng của đội được giao hoặc `chi_huy`. Nhật ký
chỉ có mã hộ. F38 tự đóng sự vụ kiểm tra theo `contracts/check-incident.md` của F38.
