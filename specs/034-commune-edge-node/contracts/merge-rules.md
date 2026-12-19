# Hợp đồng: luật hợp nhất và hàng xung đột (F34)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/edge/merge.py`

Bộ hợp nhất chạy ở bước 5 của contracts/sync-api.md mục 3, trong giao dịch của một lô. Nó là hàm tất định của (trạng thái máy chủ, lô):
cùng đầu vào cho cùng `outcome` và cùng mục xung đột. Không gọi mô hình ngôn ngữ.

## 1. Bảng phân loại

Xét từng sự kiện theo `seq`. "Nguồn khác" là mọi thay đổi có `EntityRev.last_origin` khác nút đang gửi kể từ `base_rev` (máy chủ, tỉnh khi
tiếp quản, nút khác với sự vụ liên xã).

| # | Điều kiện | `outcome` | Mục xung đột |
|---|---|---|---|
| M1 | `commune_code` khác xã của nút | `tu_choi_pham_vi` | — (ghi `EDGE:SCOPE_REJECTED`) |
| M2 | Thực thể có mục xung đột `mo` mà sự kiện này thuộc phía nút, hoặc sự kiện trước của cùng thực thể trong lô đã là `xung_dot`/`giu_kem` | `giu_kem` | Gắn vào mục đó |
| M3 | Không có thay đổi từ nguồn khác kể từ `base_rev` | `ap_dung` | — |
| M4 | Có thay đổi từ nguồn khác; loại giao hoán: `raw_message.received`, `incident.message_linked`, ghi chú, `citizen_message.queued`, `ledger.entry` | `ap_dung` | — |
| M5 | Có thay đổi từ nguồn khác; `incident.field_edited` trên trường mà nguồn khác không sửa | `ap_dung` | — |
| M6 | Như M5 nhưng nguồn khác đã sửa cùng trường thành giá trị khác | `xung_dot` | `hai_trang_thai` (trường) |
| M7 | `incident.transition`, trạng thái hiện tại bằng `from` | `ap_dung` | — |
| M8 | `incident.transition`, trạng thái hiện tại bằng `to` | `bang_chung` | — |
| M9 | `incident.transition`, trạng thái hiện tại khác `from` và `to` | `xung_dot` | `hai_trang_thai` |
| M10 | `plan.decided` giao đội T, T có lệnh còn hiệu lực từ nguồn khác mà khung giờ (đã chỉnh độ lệch) chồng lên | `xung_dot` | `doi_trung_gio` |
| M11 | `plan.decided` mà sự vụ không còn ở trạng thái cho phép duyệt | `xung_dot` | `hai_trang_thai` |
| M12 | `incident.created`; `Deduplicator.best_match` thấy sự vụ của nguồn khác tạo trong khoảng mất kết nối, vượt ngưỡng của F09 | `ap_dung` (sự vụ vẫn tạo) | `nghi_trung` |
| M13 | `incident.priority_override` hạ P1 mà tác nhân không phải người | — | Không xảy ra: nút chặn bằng POL-001 trước khi ghi; máy chủ gặp thì cách ly lô `phat_lai_lech` |
| M14 | `field.action` | Theo bảng R-05 của F29 trên trạng thái của máy chủ | Xung đột hiện trường của F29 (`FieldConflict`), cùng hàng hiển thị |
| M15 | `team.status` sang "không sẵn sàng" trong khi T có lệnh từ nguồn khác | `ap_dung` | `doi_trung_gio` (để người biết lệnh kia có thể không thực hiện được) |

"Khoảng mất kết nối" của M12 là từ nhịp thành công cuối trước khi nơi ghi chuyển sang nút tới lô hiện tại.

## 2. Mở mục xung đột

- Một mục cho mỗi (loại, tập thực thể) còn `mo`; sự kiện sau cùng loại trên cùng tập gắn vào mục đó thay vì mở mục mới.
- Mục ghi `node_side.seqs` (sự kiện gây xung đột trước, sự kiện `giu_kem` sau), `other_side` (bản ghi nhật ký của nguồn khác trên thực thể
  kể từ `base_rev`, `takeover_id` nếu có).
- Ghi `EDGE:CONFLICT_OPENED`, mục `conflict.upserted` vào nguồn cấp của xã, sự kiện `edge.conflict` trên luồng SSE (màn tỉnh nhận nếu
  `other_side.origin = tinh`).

## 3. Đối chiếu nhật ký khi áp dụng

Khi áp dụng một sự kiện, `transition()`, luật chính sách và hàm dịch vụ ghi vào `MirrorLedger` thay vì chuỗi của máy chủ. Sau mỗi sự kiện:

- Lấy các bản ghi `ledger.entry` của nút mà sự kiện tham chiếu (`payload.ledger_seqs`).
- So từng cặp theo `actor_kind`, `actor_id`, `action`, `incident_id`, `payload` (bỏ khóa `origin`), `at` (sau khi cộng độ lệch, sai số
  ±1 ms), `ruleset_version`.
- Trùng hết: bản ghi của nút được lưu ở `edge_ledger_entry`. Khác một trường: hủy giao dịch, cách ly lô với `phat_lai_lech`, báo `seq` và
  trường khác trong mục của quản trị.

Sự kiện `bang_chung`, `xung_dot`, `giu_kem` không áp dụng gì nên không đối chiếu; bản ghi của nút vẫn được lưu (quyết định đã xảy ra trên
nút, nhật ký giữ cả hai phía, AC-F34-03).

## 4. Xử lý mục xung đột

`POST /api/sync-conflicts/{conflict_id}:resolve` (contracts/edge-admin-api.md). Trình tự:

1. Kiểm vai (`chi_huy` của xã; `chi_huy_tinh` khi `other_side.origin = tinh`), mục còn `mo`, cách xử lý thuộc bảng của data-model.md mục 2.6
   và đang mở (ví dụ `giu_nut` của `hai_trang_thai` chỉ mở khi bảng chuyển cho phép).
2. Thực hiện thao tác thật qua tầng dịch vụ (chuyển trạng thái, gộp của F09, áp sự kiện giữ kèm theo thứ tự `seq` qua bảng phân loại một
   lần nữa). Mọi luật chính sách chạy như thao tác thường; bị chặn thì dừng, mục giữ `mo`.
3. Ghi `EDGE:CONFLICT_RESOLVED` kèm `approver_id`, sau bản ghi của thao tác thật, trong cùng giao dịch. Đặt `da_xu_ly`.
4. Sự kiện giữ kèm bị bỏ có `outcome` cuối là `bo_theo_xu_ly`; vẫn nằm trong `edge_event_in` và chuỗi của nút.

## 5. Bộ kiểm thử (`backend/tests/edge/`)

| Tệp | Nội dung |
|---|---|
| `test_merge_rules.py` | Một ca cho mỗi dòng M1–M15 (tên ở bảng dưới) |
| `test_sync_exactly_once.py` | 500 và 5.000 sự kiện qua `FlakyTransport` với mọi loại lỗi; so tập và thứ tự |
| `test_sync_chain.py` | Sửa một bản ghi; sửa rồi tính lại băm không ký lại; đối chiếu lệch; bản neo |
| `test_sync_conflicts.py` | Ba loại xung đột từ tiêu chí của danh mục; mỗi cách xử lý; vai sai bị từ chối |
| `test_sync_properties.py` | Kiểm thử thuộc tính có trạng thái (mục 6) |

Tên kiểm thử của bảng phân loại:

| Dòng | Kiểm thử |
|---|---|
| M1 | `test_merge_m01_scope_rejected` |
| M2 | `test_merge_m02_held_after_conflict` |
| M3 | `test_merge_m03_no_other_change_applies` |
| M4 | `test_merge_m04_commutative_applies` |
| M5 | `test_merge_m05_field_edit_disjoint_applies` |
| M6 | `test_merge_m06_field_edit_same_field_conflict` |
| M7 | `test_merge_m07_transition_from_matches_applies` |
| M8 | `test_merge_m08_same_result_evidence` |
| M9 | `test_merge_m09_two_states` |
| M10 | `test_merge_m10_team_overlap` |
| M11 | `test_merge_m11_plan_on_moved_incident` |
| M12 | `test_merge_m12_suspected_duplicate` |
| M13 | `test_merge_m13_non_human_p1_downgrade_quarantines` |
| M14 | `test_merge_m14_field_action_uses_f29_table` |
| M15 | `test_merge_m15_team_unavailable` |

## 6. Bất biến của kiểm thử thuộc tính

Máy trạng thái của kiểm thử gồm một máy chủ, một nút, một "tỉnh" có thể tiếp quản, `FlakyTransport`. Quy tắc: nút ghi sự kiện ngẫu nhiên
hợp lệ; máy chủ hoặc tỉnh ghi sự kiện; mất và có lại kết nối; gửi một lô; kéo nguồn cấp; xử lý một mục xung đột ngẫu nhiên bằng một cách hợp
lệ. Sau mỗi bước:

| # | Bất biến |
|---|---|
| P1 | Mỗi `seq` của nút có tối đa một dòng trong `edge_event_in`; các `seq` đã nhận là đoạn liền `1..applied_through` |
| P2 | `edge_event_in` theo `seq` trùng nội dung với `edge_event` của nút trên đoạn đó |
| P3 | Chuỗi sự kiện và chuỗi nhật ký của nút kiểm hợp lệ từ đầu tới bản neo cuối |
| P4 | Mỗi vi phạm (đội có hai lệnh hiệu lực chồng giờ, sự vụ có hai trạng thái khác nhau từ cùng điểm xuất phát, cặp vượt ngưỡng gộp trùng từ hai nguồn trong khoảng mất kết nối) có đúng một mục xung đột chứa nó |
| P5 | Không mục xung đột nào chứa sự kiện thuộc M3, M4, M5, M7 |
| P6 | Không có thực thể nào ở trạng thái mà bảng chuyển của F01 không đạt được từ lịch sử đã áp dụng |
| P7 | Khi hết sự kiện chờ, hết mục `mo` và nút đã kéo hết nguồn cấp: dữ liệu của xã trên nút bằng trên máy chủ (so theo băm từng thực thể) |
| P8 | Không sự vụ P1 nào bị hạ mức bởi tác nhân không phải người |
