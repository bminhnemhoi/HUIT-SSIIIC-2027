# Mô hình dữ liệu (Phase 1): F29 — Ứng dụng hiện trường ngoại tuyến

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-11

## 1. Hợp đồng đã có mà F29 dùng

| Hợp đồng | Tệp | F29 dùng thế nào |
|---|---|---|
| `Incident` | `backend/src/cuunan/domain/models.py` | Trạng thái và `assigned_team_id` để phân loại thao tác (research.md R-05) |
| `Assignment` | như trên | Đội được giao và thời điểm giao; dùng khi xác định "còn được giao tại giờ bấm" |
| `EvidenceItem` | như trên | Ảnh và thao tác trùng kết quả thành bằng chứng loại `anh` hoặc `doi_hien_truong` |
| `DecisionLogEntry` | như trên | Các bản ghi `FIELD:*`, `TEAM:SILENT*` (mục 5) |
| Thẻ nhiệm vụ (mới, của F15) | spec F15 | Nội dung tải về máy; F29 không đổi trường của thẻ |

F29 không đổi hợp đồng nào của F01. Thao tác áp vào sự vụ đi qua `team_update` của `CommandCenter` (mở rộng nhận mã thao tác và
giờ bấm, T016), nên mọi chuyển trạng thái vẫn qua hàm chuyển trung tâm.

## 2. Hợp đồng mới (`backend/src/cuunan/field/models.py`)

### `FieldAction`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `action_id` | chuỗi | Do máy sinh, có thứ tự thời gian; duy nhất toàn hệ thống |
| `device_id` | chuỗi | Máy đã đăng ký; rỗng khi kênh là SMS |
| `seq` | số nguyên ≥ 1 | Tăng dần theo máy; SMS dùng 0 |
| `incident_id`, `team_id`, `member_id` | chuỗi | Bắt buộc |
| `kind` | `nhan` \| `da_toi` \| `da_an_toan` \| `khong_tiep_can` | Khớp bốn nút của F15 |
| `note` | chuỗi ≤ 300 ký tự | Đã che số điện thoại theo bộ che của `nlp/` trước khi lưu |
| `pressed_at_device` | thời điểm | Bắt buộc |
| `received_at` | thời điểm | Máy chủ điền |
| `clock_skew_s` | số thực | Máy chủ điền; `None` khi đồng hồ không tin được |
| `clock_untrusted` | đúng/sai | Đúng khi lệch quá 12 giờ hoặc chạy lùi |
| `channel` | `app` \| `sms` \| `miniapp` | |
| `signature` | chuỗi | Bắt buộc khi `channel` khác `sms` |
| `outcome` | `applied` \| `same_outcome` \| `conflict` \| `rejected` | Máy chủ điền; bất biến sau khi điền |

Validator: `da_toi` không đổi trạng thái (mốc của F15); `received_at ≥ pressed_at_device + clock_skew_s − 5 giây` khi đồng hồ tin
được; `outcome = rejected` phải có `reject_reason`.

### `FieldConflict`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `conflict_id` | chuỗi | |
| `action_ids` | danh sách chuỗi ≥ 1 | Thao tác đầu tiên là thao tác gây xung đột, các thao tác sau của cùng sự vụ đi kèm |
| `incident_state_at_receipt` | trạng thái sự vụ | |
| `assigned_team_at_receipt` | chuỗi hoặc rỗng | |
| `status` | `open` \| `applied` \| `ignored` \| `evidence` | |
| `resolved_by`, `resolved_role`, `reason`, `resolved_at` | | Bắt buộc khi `status` khác `open`; vai thuộc `truc_xa`, `chi_huy`; `reason` ≥ 5 ký tự |

### `TeamTrackPoint`

`team_id`, `member_id`, `incident_id`, `lat`, `lon`, `accuracy_m` (≥ 0), `measured_at`, `received_at`. Validator: tọa độ trong khung
Việt Nam như `LocationIn`; chỉ nhận khi `FieldDevice.share_location = true` và sự vụ ở `EN_ROUTE` hoặc đã có mốc "Đã tới" chưa đóng.

### `TeamSilenceAlert`

`alert_id`, `team_id`, `incident_id`, `last_heard_at`, `last_heard_kind` (`track` \| `action` \| `sms`), `last_position`
(tùy chọn), `threshold_min`, `raised_at`, `checked_by`, `checked_at`, `check_result` (`lien_lac_duoc` \| `khong_lien_lac_duoc` \|
`khac`), `check_note`. Validator: `checked_*` đi cùng nhau.

### `FieldDevice`

`device_id`, `team_id`, `member_id`, `public_key` (khóa công khai dạng JWK), `share_location` (đúng/sai, thành viên tự bật),
`status` (`active` \| `revoked`), `registered_by`, `registered_at`, `revoked_by`, `revoked_at`, `last_sync_at`.

## 3. Dạng trao đổi của đồng bộ

Yêu cầu `POST /api/field/sync`: `device_id`, `device_now`, `actions: FieldAction[]` (theo `seq` tăng dần), `known_cards`
(mã thẻ và phiên bản đang có trên máy).

Trả lời: `results` (mỗi `action_id` một kết quả và `outcome`), `cards` (thẻ mới hoặc đã đổi), `purge` (mã sự vụ mà máy phải xóa dữ
liệu cá nhân: đã đóng, đã giao đội khác, đã hủy), `wipe_all` (đúng khi máy đã bị thu hồi), `server_now`.

## 4. Bảng Postgres (khi F27 bật Postgres)

```sql
create table field_device (device_id text primary key, team_id text not null, member_id text not null,
  public_key jsonb not null, share_location boolean not null default false, status text not null,
  registered_by text not null, registered_at timestamptz not null, revoked_by text, revoked_at timestamptz,
  last_sync_at timestamptz);
create table field_action (action_id text primary key, device_id text references field_device, seq integer not null,
  incident_id text not null, team_id text not null, member_id text not null, kind text not null, note text,
  pressed_at_device timestamptz not null, received_at timestamptz not null, clock_skew_s double precision,
  clock_untrusted boolean not null, channel text not null, outcome text not null, reject_reason text,
  unique (device_id, seq));
create table field_conflict (conflict_id text primary key, action_ids text[] not null, incident_state_at_receipt text not null,
  assigned_team_at_receipt text, status text not null, resolved_by text, resolved_role text, reason text, resolved_at timestamptz);
create table team_track_point (team_id text not null, member_id text not null, incident_id text not null,
  geom geography(Point, 4326) not null, accuracy_m real not null, measured_at timestamptz not null,
  received_at timestamptz not null);
create index on team_track_point (team_id, measured_at desc);
create table team_silence_alert (alert_id text primary key, team_id text not null, incident_id text not null,
  last_heard_at timestamptz not null, last_heard_kind text not null, threshold_min integer not null, raised_at timestamptz not null,
  checked_by text, checked_at timestamptz, check_result text, check_note text);
```

Vệt vị trí có lịch xóa theo hạn lưu (research.md Q2); việc xóa ghi một bản ghi nhật ký tổng hợp (số điểm, khoảng thời gian), không
ghi tọa độ.

## 5. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không dữ liệu cá nhân thô) |
|---|---|---|
| `FIELD:ACTION` | `human` (người bấm) | `action_id`, `kind`, `channel`, `pressed_at_device`, `clock_skew_s`, `outcome` |
| `FIELD:CONFLICT` | `system` | `conflict_id`, `action_ids`, trạng thái và đội lúc nhận |
| `FIELD:CONFLICT_RESOLVED` | `human` | `conflict_id`, `status`, `reason` |
| `TEAM:SILENT` (đã có, 24/12/2026) | `system` | `alert_id`, `team_id`, `stage`, `minutes`, `last_heard_kind` |
| `TEAM:SILENT_CHECKED` (đã có, 24/12/2026) | `human` | `team_id`, `check_result`, `alert_ids`, `role` |
| `FIELD:DEVICE_REVOKED` | `human` | `device_id`, `team_id` |
| `FIELD:SECURITY` | `system` | lý do từ chối (chữ ký sai, máy đã thu hồi, số không đăng ký), băm của nguồn |

## 6. Dữ liệu trên máy (IndexedDB, phạm vi `/hien-truong`)

| Kho | Nội dung | Mã hóa |
|---|---|---|
| `cards` | Thẻ nhiệm vụ đã tải, phiên bản thẻ | Số liên lạc, địa chỉ chi tiết mã hóa (research.md R-10) |
| `queue` | Thao tác chờ gửi, theo `seq` | Ghi chú mã hóa |
| `photos` | Ảnh chờ gửi đã nén, mã ảnh, mã sự vụ | Không (ảnh không chứa liên lạc); xóa sau khi gửi xong |
| `meta` | `device_id`, `seq` cuối, phiên bản lược đồ, khóa mã hóa (không xuất được), cặp khóa ký | — |
