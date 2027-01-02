# Mô hình dữ liệu (Phase 1): F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-11

## 1. Hợp đồng đã có mà F30 dùng

| Hợp đồng | Chủ | F30 dùng thế nào |
|---|---|---|
| `RawMessage`, `ReportedLocation` | F01 | Qua cổng của F05; vị trí từ ứng dụng nhỏ là `source = pin` |
| `ChannelUpdate`, `IntakeItem`, `accept` | F05 | Bộ nối kiểu đẩy dựng `ChannelUpdate`; khóa idempotency là mã tin của nhà cung cấp |
| `ChannelAdapter.send`, `FakeSmsGateway` | F05 | F30 cài bản thật cho tài khoản chính thức và SMS hai chiều; mở rộng bản giả lập SMS (độ trễ, chia phần) |
| `MessageTemplate`, `OutboundItem`, `CitizenMessage` | F16 | Bộ chọn tuyến đọc `body_vi`, `sms`, `version`; F30 thêm ba trường vào `OutboundItem` (mục 2.7) |
| `TemplateMessageAdapter` | F16 | F30 cài bản thật cho mẫu ZBS |
| `ProposedAction`, `PolicyVerdict` | F18 | `GUI_TIN_DAN` thêm `route`, `zbs_template_id`, `f16_version` trong payload |
| `DecisionLogEntry` | F02 | Các bản ghi ở mục 5 |

F30 không đổi enum `Channel` của F01: tài khoản chính thức và ứng dụng nhỏ dùng `zalo`; nguồn chi tiết nằm ở `RawMessage.source_ref`
(`oa:<mã tin>`, `miniapp:<mã>`), SMS dùng `sms`.

## 2. Hợp đồng mới (`backend/src/cuunan/intake/channels/models.py`)

### 2.1 `InboundEvent`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `channel` | `Literal["zalo_oa", "sms_twoway", "zalo_miniapp"]` | Tên bộ nối, không phải enum `Channel` |
| `provider_msg_id` | `str` | Bắt buộc với loại có tạo tin |
| `kind` | `Literal["text", "location", "image", "voice", "other"]` | |
| `provider_ts` | `datetime` | Có múi giờ |
| `contact_hash` | `str` | Băm HMAC của số hoặc mã người dùng; không lưu giá trị thô ở đây |
| `verdict` | `Literal["ok", "bad_signature", "clock_skew", "duplicate", "unknown_kind"]` | |
| `received_at` | `datetime` | |

Validator: `verdict = "ok"` cần `provider_msg_id`; `kind = "other"` thì không tạo tin gốc.

### 2.2 `ConversationWindow`

`contact_ref`, `channel`, `last_inbound_at`, `closes_at` (= `last_inbound_at` + 48 giờ − 30 phút). Validator: `closes_at > last_inbound_at`.

### 2.3 `ZbsTemplate`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `f16_template_id` | `str` | Có trong bộ mẫu của F16 |
| `f16_version` | `int ≥ 1` | |
| `provider_template_id` | `str \| None` | Bắt buộc từ trạng thái `submitted` |
| `param_map` | `dict[str, str]` | Khe của mẫu F16 → tên tham số bên nhà cung cấp; phủ mọi khe (validator) |
| `status` | `Literal["draft", "submitted", "approved", "rejected", "revoked", "retired"]` | Chuyển hợp lệ ở mục 4 |
| `submitted_on`, `approved_on` | `date \| None` | `approved_on` bắt buộc khi `approved` |
| `reject_reason` | `str \| None` | Bắt buộc khi `rejected` hoặc `revoked` |

Khóa: (`f16_template_id`, `f16_version`). Một mã mẫu F16 có thể có nhiều dòng (mỗi phiên bản một dòng); chỉ dòng khớp phiên bản hiện
hành được dùng.

### 2.4 `PinLink`

`token_hash` (băm SHA-256 của mã 128 bit), `ticket_code`, `contact_ref`, `expires_at` (cấp + 24 giờ), `used_at` (`None` tới khi dùng).
Validator: `used_at` không đặt được hai lần.

### 2.5 `ChannelHealth`

`channel`, `mode` (`off` | `sim` | `real`), `status` (`ok` | `slow` | `down`), `since`, `last_error` (đã che), `token_expires_at`,
`contract_report` (mã commit, ngày chạy, số ca đạt trên tổng). Validator: `mode = "real"` cần `contract_report` đạt mọi ca và trùng mã
commit đang chạy.

### 2.6 `SendRoute`

`item_id`, `route` (`window` | `zbs` | `sms` | `callback` | `wait_hours`), `reason` (mã lý do ở contracts/send-routing.md), `zbs_template_id`,
`f16_template_id`, `f16_version`, `decided_at`.

### 2.7 Ba trường thêm vào `OutboundItem` của F16 (cần chủ F16 đồng ý; cùng chủ spec)

| Trường | Kiểu | Ý nghĩa |
|---|---|---|
| `priority_rank` | `int` | Mức ưu tiên hiện tại của sự vụ khi lấy dòng (P1 = 1); đọc lại mỗi lần lấy, không chép cố định |
| `route` | `str \| None` | Tuyến đã chọn (mục 2.6) |
| `superseded_by` | `str \| None` | Mã dòng mới hơn thay dòng này; dòng có giá trị này không được gửi |

Trạng thái thêm cho dòng: `da_thay`, `cho_khung_gio`.

## 3. Bảng Postgres (khi F27 bật Postgres)

```sql
create table channel_event (channel text not null, provider_msg_id text, kind text not null, provider_ts timestamptz not null,
  contact_hash text not null, verdict text not null, received_at timestamptz not null,
  unique (channel, provider_msg_id));
create table conversation_window (contact_ref text not null, channel text not null, last_inbound_at timestamptz not null,
  closes_at timestamptz not null, primary key (contact_ref, channel));
create table zbs_template (f16_template_id text not null, f16_version integer not null, provider_template_id text,
  param_map jsonb not null, status text not null, submitted_on date, approved_on date, reject_reason text,
  primary key (f16_template_id, f16_version));
create table pin_link (token_hash text primary key, ticket_code text not null, contact_ref text not null,
  expires_at timestamptz not null, used_at timestamptz);
create table channel_health (channel text primary key, mode text not null, status text not null, since timestamptz not null,
  last_error text, token_expires_at timestamptz, contract_report jsonb);
create table send_route (item_id text primary key, route text not null, reason text not null, zbs_template_id text,
  f16_template_id text not null, f16_version integer not null, decided_at timestamptz not null);
alter table citizen_outbox add column priority_rank integer, add column route text, add column superseded_by text;
create index on citizen_outbox (status, priority_rank, created_at);
```

## 4. Vòng đời mẫu ZBS

| Từ | Sang | Ai | Bản ghi |
|---|---|---|---|
| `draft` | `submitted` | `quan_tri` (sau khi Vai A nộp) | `ZBS:TEMPLATE_SUBMITTED` |
| `submitted` | `approved`, `rejected` | Nhà cung cấp (báo hoặc đồng bộ) | `ZBS:TEMPLATE_STATUS` |
| `approved` | `revoked` | Nhà cung cấp | `ZBS:TEMPLATE_STATUS`, cảnh báo bàn trực |
| `approved`, `rejected`, `revoked` | `retired` | Hệ thống khi F16 lên phiên bản mới của mẫu | `ZBS:TEMPLATE_STATUS` |
| `rejected` | `draft` | `quan_tri` (sửa ánh xạ, nộp lại) | `ZBS:TEMPLATE_STATUS` |

## 5. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không số thô, không mã người dùng thô, không khóa bí mật) |
|---|---|---|
| `CHANNEL:EVENT_REJECTED` | `system` | `channel`, `verdict`, băm nguồn |
| `CHANNEL:ROUTE` | `system` | `item_id`, `route`, `reason`, mẫu và phiên bản |
| `CHANNEL:SUPERSEDED` | `system` | `item_id` cũ, `item_id` mới |
| `CHANNEL:HEALTH` | `system` | `channel`, trạng thái cũ, trạng thái mới, mã lỗi |
| `CHANNEL:TOGGLED` | `human` | `channel`, chế độ cũ, chế độ mới, mã commit của báo cáo kiểm thử |
| `CHANNEL:SECRET_ROTATED` | `human` | `channel`, hạn chuyển giao |
| `ZBS:TEMPLATE_SUBMITTED` | `human` | `f16_template_id`, `f16_version`, `provider_template_id` |
| `ZBS:TEMPLATE_STATUS` | `system` | `f16_template_id`, `f16_version`, trạng thái mới, lý do |
| `PIN:USED` | `system` (mã tác nhân `ung-dung-nho`; `ActorKind` của F01 không có người dân) | `ticket_code`, kết quả (`attached`, `expired`, `already_used`, `token_failed`); không tọa độ |

## 6. Tệp dữ liệu

| Tệp | Nội dung |
|---|---|
| `data/reference/zbs-mau.toml` | Danh mục mẫu ZBS ban đầu: một dòng cho mỗi mẫu F16 cần gửi ngoài cửa sổ, trạng thái `draft` |
| `data/reference/channel_sim.json` | Sự kiện tổng hợp cho ba bản giả lập (văn bản, vị trí, ảnh, tin thoại, gửi lại, lệch giờ, SMS chia phần). Ngày 24/12 mới có phần SMS |
| `infra/channels/<kênh>-contract.json` | Báo cáo kiểm thử hợp đồng của bản thật: kênh, mã commit, ngày, ca đạt và không đạt |
| `backend/tests/fixtures/zalo_oa/` | 5 sự kiện mẫu đã che từ môi trường thử (T002) |
