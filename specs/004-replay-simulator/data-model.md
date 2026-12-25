# Mô hình dữ liệu (Phase 1): F04 — Trình phát lại kịch bản thảm họa

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc`

Đánh dấu: **(có)** đã có trong mã; **(mới)** sẽ thêm; GĐ1 ghi rõ. Mọi trường dùng tên tiếng Anh trong mã, giá trị
nghiệp vụ giữ mã tiếng Việt không dấu như quy ước của dự án.

## 1. Tệp mô tả kịch bản — `data/scenarios/<mã>/scenario.json`

| Trường | Kiểu | Bắt buộc | Ràng buộc, validator | Trạng thái |
|---|---|---|---|---|
| `scenario_id` | chuỗi | có | trùng tên thư mục | (có) |
| `synthetic` | bool | có | phải là `true` (AG6) | (có) |
| `base_time` | thời điểm ISO 8601 | có | phải có múi giờ, ví dụ `+07:00` | (có) |
| `timezone` | chuỗi | có | `Asia/Ho_Chi_Minh` | (có) |
| `seed` | số nguyên | có | hạt giống của bước sinh và mọi phần ngẫu nhiên sau này | (có) |
| `label_review_status` | `CHUA_RA_SOAT` \| `DA_RA_SOAT` | có | Bản 10/12 đòi S2 là `DA_RA_SOAT` trước khi đóng băng. Ngày 24/12/2026 cả S1–S4 còn `CHUA_RA_SOAT`: nhãn gán với sự trợ giúp của AI, chưa có người thứ hai rà; S2, S4 đã đóng băng ở trạng thái đó | (có) |
| `dataset_role` | `phat_trien` \| `hieu_chuan` \| `giu_rieng` | không | thiếu thì coi là `phat_trien`; S1 và S5 `phat_trien`, S3 `hieu_chuan`, S2 và S4 `giu_rieng` | (có) |
| `message_count`, `incident_count`, `target_message_count` | số nguyên | có | bộ kiểm so với tệp tin | (có) |
| `kappa` | số thực trong [−1, 1] | với `giu_rieng` | hai người gán nhãn độc lập | chưa kịch bản nào có (T032) |

## 2. Tin kịch bản — một dòng của `messages.jsonl` (`ScenarioMessage` trong mã)

| Trường | Kiểu | Ràng buộc | Trạng thái |
|---|---|---|---|
| `msg_id` | chuỗi `S<n>-<4 số>` | duy nhất trong kịch bản; trở thành `RawMessage.source_ref` | (có) |
| `t_offset_s` | số nguyên ≥ 0 | thứ tự tiêm là `(t_offset_s, msg_id)` | (có) |
| `channel` (tệp) → `origin_channel` (mã) | `zalo` \| `sms` \| `web` \| `hotline_transcript` \| `telegram` | kênh gốc mô phỏng; KHÔNG dùng làm kênh tiêm | (có trong tệp; tên trường trong mã mới, GĐ0) |
| `sender_kind` | `SenderKind` | thuộc tập đã định | (có) |
| `text` | chuỗi 1–4000 ký tự | chuyển nguyên văn; số điện thoại chỉ dạng 0900000xxx | (có) |
| `attachments` | danh sách đối tượng | `kind` là `location`, `image`, `video` hoặc `audio`. Ảnh có tệp trong thư mục kịch bản (`uri` tương đối và `sha256`) được gửi kèm tin (F21 T040, `backend/src/cuunan/replay/attachments.py`); `synthetic://`, định vị, video và ghi âm được bỏ qua | (có, 24/12/2026) |

**Ánh xạ sang `RawMessage`** khi tiêm (qua `CommandCenter.ingest`):

| `RawMessage` | Giá trị |
|---|---|
| `msg_id` | sinh mới ở cổng (ngẫu nhiên; loại khỏi phép so của AC-F04-02) |
| `channel` | `Channel.REPLAY` (từ T010, 18/12/2026; `ScenarioMessage.channel` là thuộc tính luôn trả `replay`) |
| `received_at` | `base_time + t_offset_s` |
| `text` | `text` sau khi cổng thay số bằng `[SĐT]` |
| `sender_kind` | `sender_kind` |
| `contact_ref` | `pii://contact/<băm>` từ số đầu tiên trong tin, nếu có |
| `source_ref` | `msg_id` của tin kịch bản |

## 3. Nhãn vàng — một dòng của `labels.jsonl`

Trường đã có: `msg_id`, `incident_id` (mã cụm trùng), `is_duplicate_of`, `urgency` (`P1` \| `P2` \| `P3`),
`people_count`, `vulnerable`, `hazards`, `water_trend`, `reporter_is_victim`, `admin_old`, `admin_new`, `ward_code`,
`lat`, `lon`, `is_false_or_stale`, `tags`, `notes`.

| Trường mới | Kiểu | Ràng buộc | Giai đoạn |
|---|---|---|---|
| `household_id` | chuỗi hoặc rỗng | hai hộ khác nhau trong cùng thôn có hai mã khác nhau; tin chung không gắn hộ có mã rỗng kèm `notes` lý do; mọi tin cùng `incident_id` của một hộ có cùng mã. Dạng `S<n>-H-<3 số>`, khác mã của sổ hộ `S<n>-HH-<4 số>` và không trỏ tới sổ đó. Tin gộp hai hộ mang mã của hộ người báo | có ở S1, S3 (T030); S2, S4 không có (T054) |
| `false_kind` | `tin_cu` \| `chia_se_lai` \| `nhan_dong_loat` \| `khai_khong` \| rỗng | chỉ khi `is_false_or_stale = true`; S2 phải có đủ bốn loại | chưa kịch bản nào có (T031) |

Validator: mỗi tin có đúng một nhãn; nhãn `P1` phải có ít nhất một hiểm họa tính mạng; `is_duplicate_of` trỏ tới
tin có cùng `incident_id`; tọa độ nằm trong vùng của xã cũ cộng nhiễu ≤ `jitter_km_max`.

## 4. Lượt phát lại — `ReplayStatus` (trạng thái trả qua `GET /api/replay`)

| Trường | Kiểu | Ý nghĩa | Trạng thái |
|---|---|---|---|
| `scenario_id`, `running`, `sent`, `total`, `speed`, `scenario_time`, `errors` | như hiện có | `errors` dạng `"<mã tin>: <loại lỗi>: <thông điệp>"` | (có) |
| `stopping` | bool | đã yêu cầu dừng nhưng luồng chưa ngừng hẳn | (mới, GĐ0, T014) |
| `max_lag_s` | số thực ≥ 0 | độ trễ lớn nhất so với lịch, tính bằng giây thời gian thực | (mới, GĐ0, T011) |
| `late_count` | số nguyên ≥ 0 | số tin trễ quá 1 giây | (mới, GĐ1, T048) |
| `session_id` | chuỗi | mã phiên diễn tập | (mới, GĐ1, T047) |
| `paused` | bool | đang tạm dừng | (mới, GĐ1, T043) |

**Chuyển trạng thái của lượt** (không phải trạng thái sự vụ):

```text
rảnh ──start (kho sạch, đồng hồ không lùi)──▶ đang phát ──hết tin──▶ xong (GĐ0: đồng hồ đứng; GĐ1: chạy tiếp 1x)
  │                                           │  ▲
  └─start (kho đã dùng / đồng hồ lùi)─▶ từ chối  │  └─resume── tạm dừng (GĐ1) ◀─pause─┘
                                              └─stop──▶ đang dừng (stopping) ──luồng ngừng──▶ xong
xong ──phiên mới (GĐ1, quan_tri)──▶ rảnh (kho trống, nhật ký cũ lưu trữ, _seq giữ nguyên)
```

## 5. Bảng chỉ số — đầu ra của `evaluate()` và `cuunan-replay --json`

Khóa hiện có giữ nguyên tên (xem `contracts/replay-cli.md`). Khóa mới:

| Khóa | Kiểu | Giai đoạn |
|---|---|---|
| `scenario` | chuỗi | GĐ0 (T019) |
| `dataset_role` | `phat_trien` \| `hieu_chuan` \| `giu_rieng` | GĐ0 (T019) |
| `label_review_status` | chuỗi | GĐ0 (T019) |
| `warning` | chuỗi hoặc `null`; với `phat_trien` hoặc `CHUA_RA_SOAT` là "Số trên tập phát triển, nhãn chưa rà; không dùng làm kết quả" | GĐ0 (T019) |
| `field_f1` | từ điển trường → F1 (`vulnerable`, `hazards`, `people_count`, `water_trend`, `reporter_is_victim`, `ward_code`) | GĐ1 (T024) |
| `p1_undertriage_rate` | số thực trong [0, 1] | GĐ1 (T024) |
| `scoring` | `"at_arrival"`; kèm `final_state` là bản số theo trạng thái cuối | GĐ1 (T025) |
| `true_downgraded_as_suspect` | `{count, msg_ids}` | GĐ1 (T026) |
| `unlabeled_msg_ids`, `not_injected_msg_ids` | danh sách mã tin | GĐ1 (T026) |
| `frozen_hash_ok` | `true` khi tập giữ riêng khớp sổ, `null` khi kịch bản không phải tập giữ riêng. Không có giá trị `false`: lệch sổ thì không có bảng chỉ số, bộ chấm ném lỗi và lệnh trả mã `2` | (có, T033) |

Validator: tỷ lệ nằm trong [0, 1]; chỉ chứa mã tin kịch bản và số, không chứa văn bản tin.

## 6. Sổ đóng băng — `eval/FROZEN.md`

Sổ do F24 giữ, `eval/freeze.py` ghi và kiểm; trình phát lại chỉ đọc (`backend/src/cuunan/replay/frozen.py`). Mỗi dòng của
bảng có đường dẫn trong repo và SHA-256 tính sau khi đổi CRLF thành LF. Với S2 và S4, mọi tệp của thư mục trừ `*.md` phải
có trong sổ và khớp; kịch bản có tên trong sổ bị kiểm kể cả khi `dataset_role` bị sửa. Đổi trạng thái rà nhãn hay ghi kappa
vào `scenario.json` cũng làm đổi băm, nên phải thêm dòng mới vào sổ cùng lúc.

Bản 10/12/2026 dự kiến một tệp JSON ở `data/scenarios/`; tệp đó không được tạo. Giữ lại mẫu cũ để đối chiếu:

```json
{"S2-thai-nguyen-2025-10": {"messages_sha256": "<64 hex>", "labels_sha256": "<64 hex>",
  "frozen_at": "2026-12-26", "kappa": 0.0, "note": "ghi trước lần chỉnh quy tắc đầu tiên"}}
```

Giá trị trên là ví dụ định dạng, không phải số đo. Bộ chấm tính lại băm trước khi chấm tập `giu_rieng`; lệch thì từ
chối.
