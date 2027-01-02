# Mô hình dữ liệu (Phase 1): F33 — Trung tâm điều hành tỉnh

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

## 1. Hợp đồng đã có mà F33 dùng

| Hợp đồng | Của | F33 dùng thế nào |
|---|---|---|
| `Incident`, `Location.commune_code` | F01 | Xã sở hữu sự vụ; lọc phạm vi; quá tải; bản đồ nhiệt |
| `TriageDecision` | F01, F11 | Mức P1 cho quá tải và thứ tự đề nghị; tỉnh không đổi |
| `Team` | F01 | Đội; đơn vị sở hữu ở `TeamOwnership` (mục 2.3), không đổi `Team` |
| `DispatchPlan`, hàm thuần của bộ giải, điểm dừng duyệt | F01, F14 | Phương án của tỉnh; what-if gọi cùng hàm thuần |
| Điểm leo thang `POST /api/incidents/{incident_id}/escalate` | F14 | Sinh `SupportRequest` |
| Lệnh `POST /api/incidents/{incident_id}/escalation/return` | F13 | Đóng `SupportRequest` với `xa_rut_lai` |
| Người dùng, phiên, bảng quyền | F26 | Vai tỉnh, phạm vi cấp tỉnh (mục 3) |
| Luật ba nhịp, chống đổi liên tục | F19 | `CommuneLinkStatus` |
| Xã ứng viên, mã tỉnh | F08 | Hàng "chưa rõ xã" |
| Ma trận thời gian tránh vùng | F23 | What-if `dong_tuyen` |
| Vùng ngập theo mực nước | F40 | What-if `muc_nuoc` |
| Hàng xung đột khi hợp nhất | F34 | Xung đột giao đội trong lúc tiếp quản |
| `ProposedAction`, `PolicyVerdict` | F01, F18 | Hai hành động mới `DUYET_DIEU_DONG_NGOAI_XA`, `XUAT_TONG_QUAN_QUOC_GIA` |
| `DecisionLogEntry` | F01, F02 | Mười loại bản ghi mới (mục 7) |

## 2. Hợp đồng mới (`backend/src/cuunan/province/models.py`)

### 2.1 `OrgUnit`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `code` | `str` | Mã đơn vị sau 1/7/2025; duy nhất trong một `tree_version` |
| `level` | `Literal["quoc_gia", "tinh", "xa"]` | |
| `parent_code` | `str \| None` | `None` chỉ khi `level = "quoc_gia"` |
| `name` | `str` | Tên mới có dấu |
| `tree_version` | `int` | Tăng khi sáp nhập hay đổi mã |
| `boundary_ref` | `str \| None` | Khóa ranh giới trong bảng đơn vị của F08 |

Validator: `xa` có cha cấp `tinh`; `tinh` có cha cấp `quoc_gia` (kiểm khi nạp cả cây).

### 2.2 `UserScope`

`user_id`, `unit_codes: list[str]` (ít nhất một), `active_unit: str` (thuộc `unit_codes`). Validator: vai `truc_tinh`, `chi_huy_tinh`
chỉ có mã cấp `tinh`; vai `truc_xa`, `chi_huy`, `doi_truong` chỉ có mã cấp `xa`; `tong_hop_quoc_gia` có đúng mã cấp `quoc_gia`. Hàm
`communes()` mở rộng mã tỉnh thành tập mã xã theo cây.

### 2.3 `TeamOwnership`

`team_id`, `owner_unit: str` (mã xã hoặc tỉnh), `resource_type: Literal["ca_no", "xuong", "xe", "doi_chuyen_nghiep", "khac"]`.
Validator: mỗi `team_id` đúng một dòng; `owner_unit` có trong cây.

### 2.4 `CommuneLinkStatus`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `commune_code` | `str` | Cấp `xa` |
| `state` | `Literal["ket_noi", "chap_chon", "mat_ket_noi"]` | Theo R-09 |
| `last_beat_at` | `datetime \| None` | Có múi giờ |
| `missed` | `int` | ≥ 0; `mat_ket_noi` thì ≥ 3 |
| `source` | `Literal["edge", "sim"]` | `sim` thì giao diện ghi "mô phỏng" |
| `since` | `datetime` | Thời điểm vào trạng thái hiện tại |

### 2.5 `SupportRequest`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `request_id` | `str` | |
| `incident_id`, `commune_code`, `province_code` | `str` | `commune_code` thuộc `province_code` |
| `status` | `Literal["cho", "tinh_da_nhan", "da_dieu_doi", "tinh_tra_lai", "xa_rut_lai"]` | Mục 5 |
| `priority` | `Priority` | Mức lúc gửi, chỉ để xếp hàng; đọc lại từ sự vụ khi hiển thị |
| `requested_by`, `requested_at` | `str`, `datetime` | Chỉ huy xã đã leo thang |
| `acked_by`, `acked_at` | `str \| None`, `datetime \| None` | Bắt buộc từ `tinh_da_nhan` |
| `returned_reason` | `str \| None` | Bắt buộc, từ 10 ký tự, khi `tinh_tra_lai` |
| `plan_id` | `str \| None` | Bắt buộc khi `da_dieu_doi`; phương án đã duyệt |
| `alerted_at` | `datetime \| None` | Lần cảnh báo chưa nhận duy nhất |

### 2.6 `Takeover`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `takeover_id` | `str` | |
| `commune_code`, `province_code` | `str` | Xã thuộc tỉnh |
| `reason` | `str` | Từ 10 ký tự |
| `started_by`, `started_at` | `str`, `datetime` | `started_by` có vai `chi_huy_tinh` |
| `link_state_at_start` | `Literal["mat_ket_noi"]` | Chỉ bắt đầu khi mất kết nối |
| `ended_by`, `ended_at`, `end_note` | `str \| None`, `datetime \| None`, `str \| None` | `ended_by` có vai `chi_huy` của xã hoặc `chi_huy_tinh` |

Validator: `ended_at` có thì `ended_by` có; `ended_at > started_at`.

### 2.7 `OverloadStatus`

`commune_code`, `p1_unassigned: int`, `p1_open: int`, `ratio: float` (0..1; 0 khi `p1_open = 0`), `overloaded: bool`, `since: datetime`,
`below_since: datetime | None` (lúc bắt đầu dưới ngưỡng, cho ngưỡng thả), `computed_at`.

### 2.8 `HeatCell`

`cell: str` (mã ô H3), `resolution: Literal[7, 8]`, `counts: dict[Priority, int]`, `total: int`. Validator: `total = sum(counts)`.
Kèm theo phản hồi: `unlocated: int`.

### 2.9 `WhatIfQuestion`, `WhatIfMetrics`, `SimulatedPlan`, `WhatIfRun`

- `WhatIfQuestion`: `kind: Literal["doi_rut", "muc_nuoc", "dong_tuyen"]`; `team_ids` (cho `doi_rut`, ít nhất một đội của tỉnh hoặc xã
  trong phạm vi), `water_delta_m` (cho `muc_nuoc`, −1,0..+2,0), `closure_geojson` (cho `dong_tuyen`, đa giác hợp lệ trong tỉnh).
  Validator: đúng một nhóm tham số theo `kind`.
- `WhatIfMetrics`: `p1_unassigned`, `p1_eta_median_min`, `p1_eta_max_min`, `unreachable_incident_ids`, `teams_used`.
- `SimulatedPlan`: `assignments: list[Assignment]` (của F01), `unassigned: list[str]`, `simulated: Literal[True]`. Không có `status`,
  `approver_id` hay `plan_id`: không đi được vào điểm duyệt của F14.
- `WhatIfRun`: `run_id`, `question`, `snapshot_at`, `snapshot_hash`, `baseline: WhatIfMetrics`, `scenario: WhatIfMetrics`,
  `plan: SimulatedPlan`, `status: Literal["dang_chay", "xong", "het_gio", "da_huy", "loi"]`, `stale: bool`, `created_by`, `simulated:
  Literal[True]`.

### 2.10 `ShiftHandover`

`handover_id`, `unit_code` (tỉnh), `composed_by`, `composed_at`, `snapshot_at`, `sections: list[HandoverSection]` (mã mục theo thứ tự
cố định `tiep_quan`, `de_nghi_chua_nhan`, `p1_qua_han`, `xa_qua_tai`, `xa_mat_ket_noi`, `xung_dot`, `nguon_luc`; mỗi mục có số và danh
sách dòng), `content_hash`, `acked_by`, `acked_at`. Validator: thứ tự mục đúng; `acked_by ≠ composed_by`.

### 2.11 `NationalOverview`

`model_config = ConfigDict(extra="forbid")`. `overview_id`, `generated_at`, `province_code`, `province_name`, `communes:
list[CommuneCounts]`, `totals: CommuneCounts`, `simulated: bool`, `approved_by: str | None`, `exported_at: datetime | None`.
`CommuneCounts`: `commune_code`, `commune_name`, `open_by_priority: dict[Priority, int]`, `open_by_state: dict[IncidentState, int]`,
`overloaded: bool`, `link_state`, `teams_by_type_status: dict[str, int]`. Không có trường nào khác.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ F01, F26, F02, F18)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| Bảng vai và bảng quyền | Vai `truc_tinh`, `chi_huy_tinh`, `tong_hop_quoc_gia`; phạm vi người dùng nhận mã cấp tỉnh và quốc gia; các dòng thao tác của F33 | F26 (Hiếu Ngô) |
| I1 | Tập vai chỉ huy gồm `chi_huy_tinh`; không thêm chuyển trạng thái | F01 (Minh Ngô) |
| POL-004 | Nhận `chi_huy_tinh` như `chi_huy`; phạm vi của người duyệt do luật phạm vi điều động kiểm | F18 (Minh Ngô) |
| Điểm leo thang | Sau chuyển thành công, cùng giao dịch, tạo `SupportRequest` | F14 |
| Lệnh trả về hàng chờ xã | Sau chuyển thành công, đóng `SupportRequest` và hủy phương án của tỉnh đang chờ | F13 |
| Bàn trực xã | Trạng thái đề nghị hỗ trợ; dải "Tỉnh đang tiếp quản"; nút "Nhận lại quyền" | F12 |
| Bước định vị | Mã tỉnh trong vị trí; danh sách xã ứng viên khi chỉ rõ tới tỉnh | F08 |
| Nhịp và hợp nhất của nút biên | Nhịp theo contracts/commune-link.md; sự kiện giao đội mang `takeover_id` được bộ hợp nhất nhận diện | F34 |
| Danh mục luật | Hai luật: phạm vi điều động, xuất tổng quan (số do chủ F18 cấp) | F18 (Minh Ngô) |
| Danh mục bản ghi | Mười loại bản ghi ở mục 7 | F02 (Minh Ngô) |

## 4. Bảng Postgres (khi F27 bật Postgres)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `org_unit` | các trường của 2.1 | Khóa chính `(code, tree_version)`; chỉ mục `parent_code` |
| `org_unit_alias` | `old_code`, `new_code`, `tree_version` | Ánh xạ mã cũ sang mã mới |
| `user_scope` | `user_id`, `unit_code`, `active` | Thay `app_user.commune_code`, giữ cột cũ tới khi F26 chuyển xong |
| `team_owner` | các trường của 2.3 | Khóa chính `team_id` |
| `commune_link` | các trường của 2.4 | Khóa chính `commune_code` |
| `support_request` | các trường của 2.5 | Duy nhất `(incident_id) WHERE status IN ('cho', 'tinh_da_nhan')` |
| `takeover` | các trường của 2.6 | Duy nhất `(commune_code) WHERE ended_at IS NULL` |
| `overload_status` | các trường của 2.7 | Khóa chính `commune_code` |
| `whatif_run` | các trường của 2.9, `question jsonb`, `result jsonb` | Không có khóa ngoại tới bảng điều động |
| `shift_handover` | các trường của 2.10, `sections jsonb` | |
| `national_export` | `overview_id`, `payload jsonb`, `approved_by`, `exported_at`, `policy_verdict jsonb` | Chỉ dòng đã xuất được tài khoản quốc gia tải |

Thêm cột `admin_unit.province_code`. Chính sách hàng (row-level security) trên `incident`, `team_owner`, `support_request`, `takeover`,
`shift_handover`: dòng chỉ hiện khi mã xã (hoặc mã tỉnh) nằm trong `current_setting('app.scope_communes')` do máy chủ đặt cho mỗi phiên.

## 5. Vòng đời đề nghị hỗ trợ

```text
cho ──(cán bộ tỉnh bấm "tỉnh đã nhận")──▶ tinh_da_nhan ──(chỉ huy tỉnh duyệt phương án)──▶ da_dieu_doi
 │                                          │
 │                                          ├──(chỉ huy tỉnh trả lại kèm lý do)──▶ tinh_tra_lai
 │                                          │
 ├──(chỉ huy tỉnh trả lại kèm lý do)───────▶ tinh_tra_lai
 │
 └──(chỉ huy xã trả sự vụ về hàng chờ xã, từ cho hoặc tinh_da_nhan)──▶ xa_rut_lai
```

`da_dieu_doi`, `tinh_tra_lai`, `xa_rut_lai` là trạng thái cuối. Một lần leo thang mới của cùng sự vụ sinh một đề nghị mới.

## 6. Trạng thái kết nối và vòng đời tiếp quản

```text
Kết nối:   ket_noi ──(lỡ 1–2 nhịp)──▶ chap_chon ──(lỡ 3 nhịp liên tiếp)──▶ mat_ket_noi
           ▲                             │                                    │
           └──────(3 nhịp đúng hạn liên tiếp)─────────────────────────────────┘

Tiếp quản: (không có) ──(chỉ huy tỉnh, lý do, xã ở mat_ket_noi)──▶ hiệu lực
           hiệu lực ──(chỉ huy xã khi xã ở ket_noi, hoặc chỉ huy tỉnh bất kỳ lúc nào)──▶ đã kết thúc
```

Tiếp quản không đổi theo trạng thái kết nối sau khi đã bắt đầu.

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không dữ liệu cá nhân của người dân) |
|---|---|---|
| `ACCESS:CROSS_SCOPE_DENIED` | `human` | người dùng, vai, phạm vi, loại dữ liệu, băm HMAC của mã bị đọc, điểm vào |
| `PROVINCE:UNIT_SWITCHED` | `human` | người dùng, đơn vị cũ, đơn vị mới |
| `PROVINCE:OWNER_SET` | `human` | `incident_id`, xã đã chọn, các xã ứng viên, người chọn |
| `PROVINCE:OVERLOAD_FLAG` | `system` | xã, `overloaded`, `p1_unassigned`, `p1_open`, ngưỡng |
| `PROVINCE:SUPPORT_ACK` | `human` | `request_id`, `incident_id`, người nhận |
| `PROVINCE:SUPPORT_RETURNED` | `human` | `request_id`, `incident_id`, lý do, người trả |
| `PROVINCE:TAKEOVER_STARTED` | `human` | `takeover_id`, xã, lý do, `approver_id`, trạng thái kết nối, nhịp cuối |
| `PROVINCE:TAKEOVER_ENDED` | `human` | `takeover_id`, xã, `approver_id`, vai của người trả, ghi chú |
| `PROVINCE:SHIFT_HANDOVER` | `human` | `handover_id`, người giao, người nhận, `content_hash` |
| `PROVINCE:NATIONAL_EXPORTED` | `human` | `overview_id`, `approved_by`, mã băm tệp, kết quả của luật |

Thao tác của cán bộ tỉnh trong lúc tiếp quản dùng bản ghi sẵn có của F13, F14 (duyệt, sửa mức, gọi lại, điều động), thêm `takeover_id`
vào payload.

## 8. Tệp dữ liệu

| Tệp | Nội dung |
|---|---|
| `data/reference/org_units.csv` | Cây đơn vị của tỉnh thí điểm (mã, cấp, cha, tên, phiên bản), sinh bằng `data/tools/build_org_units.py` |
| `data/reference/province_teams.json` | Đội của tỉnh thí điểm và đơn vị sở hữu (đợt 2) |
| `data/reference/national_forbidden_fields.txt` | Danh sách trường cấm của bản tổng quan quốc gia |
| `data/province_sim/` | Bản mô phỏng: ba xã của S1 thuộc huyện Tây Hòa cũ (Hòa Thịnh 22276, Hòa Mỹ 22285, Sơn Thành 22250), một tỉnh tổng hợp thứ hai, đội tổng hợp, tài khoản demo, kịch bản kết nối, `README.md` |
