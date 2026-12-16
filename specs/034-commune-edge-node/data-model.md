# Mô hình dữ liệu (Phase 1): F34 — Nút biên cấp xã

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Cùng một phần mềm chạy ở hai vai, chọn bằng `CUUNAN_ROLE`: `server` (máy chủ, nơi hợp nhất) và `edge` (nút của một xã). Mã mới nằm ở
`backend/src/cuunan/edge/`.

## 1. Hợp đồng đã có mà F34 dùng

| Hợp đồng | Của | F34 dùng thế nào |
|---|---|---|
| `Incident`, `Team`, `Assignment`, `DispatchPlan` | F01, F14 | Áp dụng lại qua sự kiện; không đổi lược đồ; phiên bản thực thể nằm ở `EntityRev` (mục 2.9) |
| `transition()`, `Actor`, bảng tác nhân | F01 | Áp dụng chuyển trạng thái của nút với `actor` và `at` gốc |
| `RawMessage`, cổng tiếp nhận, bộ nối kênh | F01, F05 | Tin gốc trên nút; tin chuyển xuống nút; modem cục bộ cài giao diện bộ nối |
| `DecisionLogEntry`, dạng chuẩn hóa, neo `{seq, hash}` | F02 | Chuỗi của nút; chuỗi sự kiện; bản neo `EDGE:MERGED` |
| Chế độ, bộ theo dõi kết nối, POL-013 | F19 | Hạ chế độ của nút; nâng do người; nhịp dò là nhịp của nút |
| `Heartbeat`, `CommuneLinkSource`, `Takeover`, `ScopeResolver` | F33 | Nhịp loại `edge`; tiếp quản chặn giao đội trên nút; phạm vi một xã |
| Người dùng, băm mật khẩu, bảng quyền | F26 | Tài khoản của xã xuống nút; dòng quyền mới (mục 3) |
| `Deduplicator.best_match`, điểm gộp tay | F09 | Xung đột `nghi_trung`; cách xử lý `gop` |
| Điểm duyệt phương án | F14 | Giao đội trên nút; cách xử lý xung đột giao đội |
| `FieldAction`, `FieldDevice`, bảng phân loại R-05 | F29 | Thao tác hiện trường khi xã OFFLINE đi qua nút |
| Mẫu tin, hộp thư đi, POL-002 | F16, F18 | Tin ra qua modem |
| Cơ chế bật kênh có điều kiện | F30 | Bật modem thật |
| Gói ngoại tuyến, bảng kê | F27 | Gói cài của nút |

## 2. Hợp đồng mới (`backend/src/cuunan/edge/models.py`)

### 2.1 `EdgeNode` (máy chủ)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `node_id` | `str` | `edge-<mã xã>-<4 hex>`; duy nhất |
| `node_code` | `str` | 2 ký tự `[A-Z0-9]`, duy nhất trong triển khai; tiền tố mã phiếu của nút |
| `commune_code` | `str` | Có trong cây `OrgUnit` (F33), cấp xã |
| `public_key` | `str` | Ed25519, base64 |
| `status` | `hieu_luc` \| `thu_hoi` | Tối đa một `hieu_luc` mỗi xã |
| `enrolled_at`, `enrolled_with` | `datetime`, `str` | `enrolled_with` là mã của `EnrollmentCode` |
| `revoked_at`, `revoked_by`, `revoke_reason` | | Bắt buộc khi `thu_hoi`; lý do từ 10 ký tự |
| `software_version`, `protocol_version` | `str`, `int` | Cập nhật ở mỗi nhịp |
| `running_release` | `str \| None` | Mã bản mô hình nút đang chạy; do nhịp báo, đổi khi nhận `release.rolled_back`; chỉ để hiện, không đổi bản đang bật của máy chủ |
| `release_hold` | `str \| None` | Mã bản mà nút đã quay khỏi và đang giữ tại chỗ (AC-F34-32); do nhịp báo, rỗng khi nút bỏ giữ; chỉ để hiện |
| `last_beat_at`, `clock_offset_ms`, `pending_events` | | Do nhịp báo; `pending_events ≥ 0` |
| `applied_through` | `int ≥ 0` | `seq` cuối đã áp dụng hoặc đã xếp vào hàng xung đột |
| `event_head_hash`, `ledger_head` | `str`, `{seq, hash}` | Băm cuối đã neo của chuỗi sự kiện và chuỗi nhật ký |

### 2.2 `EnrollmentCode` (máy chủ)

`code_hash` (SHA-256 của mã 12 ký tự base32; mã chỉ hiện một lần lúc tạo), `commune_code`, `created_by`, `created_at`, `expires_at`
(`created_at + CUUNAN_EDGE_ENROLL_TTL_H`), `replace_node_id` (nút hiệu lực sẽ bị thu hồi khi mã được dùng, hoặc rỗng), `used_at`,
`used_by_node`. Mã đã dùng hoặc hết hạn bị từ chối với cùng một thân trả lời.

### 2.3 `SyncEvent` (nút ghi, máy chủ nhận)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `node_id` | `str` | Nút ghi |
| `seq` | `int ≥ 1` | Liền, tăng trong cùng giao dịch với thay đổi dữ liệu |
| `kind` | `EdgeEventKind` | Danh sách đóng (dưới) |
| `commune_code` | `str` | Bằng xã của nút; khác thì máy chủ từ chối |
| `entity_kind`, `entity_id` | `str` | `incident`, `team`, `plan`, `raw_message`, `citizen_message`, `ledger` |
| `base_rev` | `int ≥ 0` | `rev` của thực thể nút thấy ở lần hợp nhất trước; 0 với thực thể nút tạo |
| `payload` | lược đồ theo `kind` | Pydantic `extra=forbid` |
| `actor` | `{kind, actor_id, role}` | Như `Actor` của F01 |
| `at` | `datetime` | Đồng hồ của nút, có múi giờ |
| `clock_offset_ms` | `int` | Độ lệch đo được lúc ghi (R-13) |
| `takeover_id` | `str \| None` | Luôn rỗng ở nút; có ở sự kiện của tỉnh trên máy chủ |
| `blob_refs` | danh sách `{sha256, bytes, mime}` | Tệp đính kèm, đi riêng (R-12) |
| `prev_hash`, `hash` | `str` 64 hex | Dạng chuẩn hóa của F02 trên mọi trường trừ `hash` |

`EdgeEventKind`: `edge.chain_start`, `raw_message.received`, `incident.created`, `incident.message_linked`, `incident.field_edited`,
`incident.transition` (`from`, `to`, `reason`), `incident.priority_override`, `incident.merged`, `incident.split`, `release.rolled_back` (`node_id`, `release_id`, `actor_id`, `reason` từ 10 ký tự), `plan.proposed`,
`plan.decided` (từng lệnh giao: đội, sự vụ, `planned_start`, `planned_end`), `team.status`, `field.action` (thao tác F29 kèm chữ ký máy
đội), `citizen_message.queued`, `ledger.entry` (một `DecisionLogEntry` của chuỗi nút).

Khung giờ của lệnh giao dùng cho `doi_trung_gio`: `[planned_start, planned_end]` nếu có, nếu không `[at, at + CUUNAN_EDGE_TASK_WINDOW_MIN]`
(120 phút [Mục tiêu]) hoặc tới lúc đội báo xong, cái nào sớm hơn.

### 2.4 `SyncBatch` (yêu cầu và trả lời của `POST /api/edge/batches`)

Yêu cầu: `node_id`, `protocol_version`, `from_seq`, `to_seq`, `events: SyncEvent[]` (liền, tăng dần), `ledger_head`, chữ ký (phần đầu).

Trả lời: `status` (`da_ap_dung` \| `cach_ly` \| `tu_choi`), `applied_through`, `results` (mỗi `seq` một `outcome`: `ap_dung`, `bang_chung`,
`xung_dot` kèm `conflict_id`, `giu_kem` kèm `conflict_id`, `tu_choi_pham_vi`), `anchor` (`{seq, hash}` của `EDGE:MERGED`), `feed_seq` hiện tại,
`server_now`. `409` kèm `expected_seq` khi lô không nối tiếp; `426` khi `protocol_version` không tương thích; `401`, `403` như R-10.

Máy chủ lưu mỗi lô: `batch_id`, `node_id`, `from_seq`, `to_seq`, `status`, `quarantine_reason` (`chuoi_hong`, `phat_lai_lech`,
`gui_lai_khac_noi_dung`) khi `cach_ly`, `received_at`, `applied_count`, `conflicts_opened`.

### 2.5 `CommuneWriter` (máy chủ)

`commune_code`, `writer` (`may_chu` \| `nut` \| `dang_tra`), `node_id`, `since`, `reason` (`nut_bao_che_do`, `mat_ket_noi`, `tra_noi_ghi`,
`ghi_danh`). Vòng đời ở mục 6.

### 2.6 `SyncConflict` (máy chủ; đồng bộ xuống nút của xã)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `conflict_id` | `str` | |
| `kind` | `doi_trung_gio` \| `hai_trang_thai` \| `nghi_trung` | |
| `commune_code` | `str` | |
| `incident_ids`, `team_id` | | `doi_trung_gio`: hai sự vụ và một đội; `hai_trang_thai`: một sự vụ; `nghi_trung`: hai sự vụ |
| `node_side` | `{node_id, seqs[]}` | Sự kiện gây xung đột trước, các sự kiện giữ kèm sau |
| `other_side` | `{origin, ledger_seqs[], takeover_id}` | `origin`: `may_chu`, `tinh` (có `takeover_id`), hoặc mã nút khác |
| `detected_at` | `datetime` | |
| `status` | `mo` \| `da_xu_ly` | Không có chuyển tự động sang `da_xu_ly` |
| `resolution` | xem dưới | Bắt buộc khi `da_xu_ly` |
| `resolved_by`, `resolved_role`, `reason`, `resolved_at` | | `reason` từ 5 ký tự; vai theo AC-F34-17 |
| `reminded_at` | `datetime \| None` | Nhắc sau `CUUNAN_EDGE_CONFLICT_REMIND_MIN` |

Cách xử lý theo loại (mỗi cách là thao tác thật qua máy trạng thái và luật chính sách):

| Loại | Cách xử lý | Thao tác thật |
|---|---|---|
| `doi_trung_gio` | `giu_may_chu` | Bỏ sự kiện giữ kèm của nút; sự vụ phía nút giữ trạng thái trên máy chủ và vào lần đề xuất sau |
| | `giu_nut` | Thu hồi lệnh phía kia (chuyển thu hồi của F01 khi có; tạm thời chỉ khi sự vụ kia `EN_ROUTE`, qua `BLOCKED → TRIAGED`), rồi áp sự kiện giữ kèm của nút |
| | `ap_ca_hai` | Người xác nhận hai nhiệm vụ không thật sự chồng giờ; áp sự kiện giữ kèm của nút |
| `hai_trang_thai` | `giu_may_chu` | Bỏ sự kiện giữ kèm |
| | `giu_nut` | Chuyển từ trạng thái hiện tại sang `to` của nút nếu bảng chuyển cho phép với vai của người xử lý; không thì cách này bị tắt |
| | `chon_trang_thai` | Người chọn một trạng thái đích hợp lệ từ trạng thái hiện tại |
| `nghi_trung` | `gop` | Điểm gộp tay của F09 |
| | `khong_trung` | Giữ hai sự vụ; ghi lý do |

Trong lúc `mo`: sự vụ liên quan hiện cờ "đang có xung đột" và cả hai phiên bản trên bàn trực; được coi là còn mở cho sàn P1 và cảnh báo
P1 chưa có người nhận (FR-009). Xử lý xung đột là thao tác ở máy chủ; khi nút là nơi ghi và còn liên lạc, bàn trực trên nút chuyển lệnh
xử lý lên máy chủ; khi OFFLINE, danh sách xung đột trên nút chỉ đọc.

### 2.7 `NodeLedgerSegment` (máy chủ)

`node_id`, `from_seq`, `to_seq`, `first_prev_hash`, `last_hash`, `batch_id`, `verify` (`ok` \| `prev_mismatch` \| `hash_mismatch` \|
`gap` \| `replay_mismatch`). Bản ghi của nút lưu nguyên dạng trong `edge_ledger_entry`.

### 2.8 `NodeHealth` (nút; một bản rút gọn đi lên trong nhịp)

`mode`, `writer`, `last_beat_ok_at`, `pending_events`, `pending_blobs`, `disk_free_pct`, `disk_encrypted` (đúng/sai), `bundle_items`
(tên, phiên bản, `sha256_ok` theo bảng kê F27), `model` (tên, đã nạp), `release` (mã bản đang chạy), `basemap_version`, `routing_version`, `software_version`,
`protocol_version`, `open_conflicts`, `modem` (`sim` \| `real` \| `tat`, tín hiệu, lỗi cuối).

### 2.9 `EntityRev` (máy chủ)

`entity_kind`, `entity_id`, `rev` (tăng 1 mỗi thay đổi đã áp dụng), `last_origin` (`may_chu`, `tinh`, mã nút), `last_change_at`. Ghi trong
cùng giao dịch với thay đổi.

### 2.10 `FeedItem` (máy chủ ghi, nút kéo)

`commune_code`, `feed_seq` (liền theo xã), `kind` (`incident.upserted`, `team.upserted`, `plan.upserted`, `batch.result`,
`raw_message.forwarded`, `citizen_message.via_modem`, `conflict.upserted`, `takeover.changed`, `writer.changed`, `account.upserted`, `account.locked`,
`reference.version`, `release.available`, `release.activated`, `release.revoked`), `entity_id`, `rev`, `payload`, `at`. Không có mục của xã khác.

### 2.11 Nhịp (`POST /api/edge/heartbeat`)

Yêu cầu: `node_id`, `beat_seq`, `sent_at`, `mode`, `pending_events`, `applied_through_known`, bản rút gọn `NodeHealth`, chữ ký. Trả lời:
`server_now`, `writer`, `takeover` (mã và `since` nếu có), `feed_seq`, `min_protocol_version`. Máy chủ chuyển `{commune_code, node_id,
seq=beat_seq, sent_at}` vào `CommuneLinkSource` loại `edge` của F33.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ F01, F02, F18, F19, F26)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| Bộ theo dõi kết nối | Dò tiếp khi OFFLINE nếu chính bộ theo dõi đã hạ chế độ | F19 (Hiếu Ngô) |
| Bảng chuyển | `ASSIGNED → TRIAGED` "thu hồi lệnh giao", người `chi_huy`, bắt buộc lý do | F01 (Minh Ngô) |
| Tầng dịch vụ | Hàm thao tác nhận `actor`, `at` và nơi ghi nhật ký truyền vào (nơi ghi đối chiếu khi hợp nhất) | F01 (Minh Ngô) |
| Danh mục bản ghi | Các loại `EDGE:*` ở mục 7; xuất và kiểm nhật ký gồm chuỗi của từng nút kèm bản neo | F02 (Minh Ngô) |
| Bảng quyền | `edge:enroll`, `edge:revoke`, `edge:import`, `edge:fleet_view`, `sync_conflict:resolve`; chủ thể loại nút có phạm vi một xã; yêu cầu do nút chuyển tiếp nhân danh cán bộ của xã (contracts/sync-api.md mục 5) | F26 (Hiếu Ngô) |
| Điểm ghi của API | Kiểm nơi ghi của xã trước mọi thao tác ghi của vai xã (`423`) | F34 (phụ thuộc dùng chung trong `backend/src/cuunan/api/`) |
| Nhịp của xã | Bản thật `edge` đọc từ điểm nhịp của F34; `CUUNAN_PROVINCE_BEAT_S` bằng chu kỳ dò | F33 |
| Gói ngoại tuyến | Tùy chọn `--edge`, profile `edge`, loại `routing` trong bảng kê | F27 |
| Bàn trực xã | Dải nơi ghi và "đang đồng bộ"; hàng xung đột gộp chung với xung đột hiện trường của F29 (cột nguồn) | F12 |
| Ứng dụng hiện trường | Địa chỉ đồng bộ là nút khi xã có nút; nút chuyển lên máy chủ khi nơi ghi là máy chủ, xử lý tại chỗ và ghi sự kiện `field.action` khi nút là nơi ghi | F29 |
| Mã phiếu | Mã của nút 8 ký tự có tiền tố `node_code` | F16 (mẫu tin hiện mã nguyên văn, không đổi) |

## 4. Bảng Postgres (khi F27 bật Postgres)

Máy chủ:

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `edge_node` | các trường của 2.1 | Duy nhất `(commune_code) WHERE status = 'hieu_luc'`; duy nhất `node_code` |
| `edge_enrollment_code` | các trường của 2.2 | Khóa chính `code_hash` |
| `edge_event_in` | các trường của 2.3, `outcome`, `conflict_id`, `batch_id` | Khóa chính `(node_id, seq)`; chỉ thêm, không sửa |
| `edge_batch` | các trường lưu của 2.4 | |
| `edge_ledger_entry` | `node_id`, `seq`, `entry jsonb`, `hash` | Khóa chính `(node_id, seq)`; chỉ thêm |
| `edge_ledger_segment` | các trường của 2.7 | |
| `commune_writer` | các trường của 2.5 | Khóa chính `commune_code` |
| `sync_conflict` | các trường của 2.6 | Chỉ mục `(commune_code) WHERE status = 'mo'` |
| `entity_rev` | các trường của 2.9 | Khóa chính `(entity_kind, entity_id)` |
| `commune_feed` | các trường của 2.10 | Khóa chính `(commune_code, feed_seq)` |
| `edge_blob` | `sha256`, `bytes`, `mime`, `status` (`cho`, `du`), `stored_path` | Khóa chính `sha256` |

Nút (thêm vào cùng lược đồ, chỉ dùng khi `CUUNAN_ROLE=edge`):

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `edge_event` | các trường của 2.3 | Khóa chính `seq`; trình kích hoạt từ chối `UPDATE`, `DELETE` |
| `edge_state` | `node_id`, `node_code`, `commune_code`, `acked_seq`, `applied_feed_seq`, `event_head_hash`, `clock_offsets` (8 giá trị), `mode_set_by` (`nguoi` \| `theo_doi`) | Một dòng |
| `edge_blob_out` | `sha256`, `path`, `bytes`, `status` (`cho`, `dang_gui`, `xong`), `sent_bytes` | Gửi lại từng phần |
| `modem_outbox` | `message_id`, `to_ref`, `body`, `status` (`cho`, `da_gui`, `loi`, `bi_chan`), `attempts`, `last_error`, `policy_verdict jsonb` | Tin ra qua modem |

Mọi bảng nghiệp vụ của xã trên nút dùng chung lược đồ với máy chủ (`infra/db/schema.sql`).

## 5. Vòng đời mục xung đột

```text
(hợp nhất phát hiện vi phạm) ──▶ mo ──(người có quyền chọn cách xử lý, thao tác thật thành công)──▶ da_xu_ly
                                  │
                                  └──(quá CUUNAN_EDGE_CONFLICT_REMIND_MIN)──▶ mo, nhắc bàn trực xã và màn tỉnh (không tự đóng)
```

Thao tác thật thất bại (luật chính sách chặn, bảng chuyển không cho) thì mục vẫn `mo` và người xử lý thấy lý do.

## 6. Vòng đời nút và nơi ghi

```text
Nút:      (mã ghi danh) ──enroll──▶ hieu_luc ──revoke (quản trị, lý do)──▶ thu_hoi        (không quay lại)

Nơi ghi:  may_chu ──nút báo DEGRADED/OFFLINE hoặc F33 mat_ket_noi──▶ nut
          nut ──người nâng nút lên ONLINE; nút đẩy hết, kéo hết, gọi handback──▶ dang_tra ──applied_through = seq cuối──▶ may_chu
          dang_tra ──handback lỗi hoặc mất kết nối──▶ nut
```

Ghi danh đặt `may_chu` cho xã nếu chưa có dòng. Thu hồi nút đang là nơi ghi đặt `may_chu` và mở mục cho quản trị (sự kiện chưa đồng bộ của
nút cũ chỉ vào qua lệnh nhập của R-10).

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Chuỗi | Payload (không dữ liệu cá nhân của người dân) |
|---|---|---|---|
| `EDGE:ENROLLMENT_ISSUED` | `human` | máy chủ | xã, người tạo, hạn, `replace_node_id` |
| `EDGE:ENROLLED` | `system` | máy chủ | `node_id`, `node_code`, xã, băm khóa công khai, `replaced_node_id` |
| `EDGE:REVOKED` | `human` | máy chủ | `node_id`, lý do, `approver_id`, `applied_through` lúc thu hồi |
| `EDGE:CHAIN_START` | `system` | nút | `node_id`, xã, băm bản ghi danh |
| `EDGE:WRITER_CHANGED` | `system` hoặc `human` | máy chủ | xã, nơi ghi cũ, mới, lý do, `node_id` |
| `EDGE:MERGED` | `system` | máy chủ | `node_id`, `from_seq`, `to_seq`, băm cuối chuỗi sự kiện, `ledger_head`, `applied`, `conflicts_opened` |
| `EDGE:CHAIN_BROKEN` | `system` | máy chủ | `node_id`, `batch_id`, `quarantine_reason`, `seq` đầu tiên lỗi |
| `EDGE:SCOPE_REJECTED` | `system` | máy chủ | `node_id`, `seq`, xã của nút, xã trong sự kiện |
| `EDGE:CONFLICT_OPENED` | `system` | máy chủ | `conflict_id`, loại, `incident_ids`, `team_id`, `node_id`, `other_origin`, `takeover_id` |
| `EDGE:CONFLICT_RESOLVED` | `human` | máy chủ | `conflict_id`, cách xử lý, lý do, `approver_id`, vai; bản ghi của thao tác thật đi kèm |
| `EDGE:IMPORTED` | `human` | máy chủ | `node_id` cũ, đoạn `seq`, kết quả kiểm chuỗi, người nhập, `approver_id` (chỉ huy xã) |

Quyết định ra trên nút (duyệt, giao đội, đổi trạng thái) dùng bản ghi sẵn có của F01, F13, F14 trong chuỗi của nút; máy chủ không ghi lại
lần hai mà neo bằng `EDGE:MERGED` (research.md R-04).

## 8. Cấu hình và tệp dữ liệu

| Biến | Mặc định | Dùng cho |
|---|---|---|
| `CUUNAN_ROLE` | `server` | Vai của tiến trình |
| `CUUNAN_EDGE_SERVER_URL` | — | Địa chỉ máy chủ (chỉ vai `edge`) |
| `CUUNAN_EDGE_KEY_PATH` | `<state_dir>/edge/node.key` | Khóa riêng của nút, quyền 0600 |
| `CUUNAN_EDGE_PROTOCOL` | `1` | Phiên bản giao thức đồng bộ |
| `CUUNAN_EDGE_BATCH_MAX`, `CUUNAN_EDGE_BATCH_MAX_KB` | 200, 256 | Cỡ lô |
| `CUUNAN_EDGE_ENROLL_TTL_H` | 24 [Mục tiêu] | Hạn mã ghi danh |
| `CUUNAN_EDGE_TASK_WINDOW_MIN` | 120 [Mục tiêu] | Khung giờ mặc định của lệnh giao |
| `CUUNAN_EDGE_CONFLICT_REMIND_MIN` | 30 [Mục tiêu] | Nhắc mục xung đột |
| `CUUNAN_EDGE_CLOCK_WARN_S` | 120 [Mục tiêu] | Cảnh báo lệch đồng hồ |
| `CUUNAN_EDGE_DISK_LOW_PCT` | 20 [Mục tiêu] | Dọn tệp đính kèm đã đồng bộ |
| `CUUNAN_EDGE_SIM` | `0` | Bản mô phỏng: máy chủ tạo sẵn mã ghi danh cho Hòa Thịnh; cho phép script sửa sự kiện của bản mô phỏng |
| `CUUNAN_EDGE_MODEM` | `sim` | `sim` \| `real` \| `tat` |
| `CUUNAN_EDGE_MODEM_PORT` | — | Cổng nối tiếp của modem thật |

| Tệp | Nội dung |
|---|---|
| `data/edge_sim/` | Bản mô phỏng: cấu hình máy chủ và một nút của xã Hòa Thịnh (22276), tài khoản demo, lịch lỗi đường truyền mẫu, thư mục modem giả lập, `README.md` |
| `infra/edge/` | `install.sh`, `edge.env.example`, hướng dẫn mã hóa ổ khi cài hệ điều hành, báo cáo kiểm thử hợp đồng modem khi có |
