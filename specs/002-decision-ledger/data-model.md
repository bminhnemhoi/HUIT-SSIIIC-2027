# Mô hình dữ liệu (Phase 1): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`; các dòng ghi "PR #46"
ở mục 3 và mục 3.1 đối chiếu với merge commit `756a361` trên `feat/khung-du-an`

Tệp này mô tả hợp đồng `DecisionLogEntry` sau khi đổi, dạng chuẩn hóa, danh mục hành động, DDL của kho SQLite
và các cấu trúc kết quả. Cột "Hiện trạng" dùng ba nhãn: **có**, **mới** (GĐ0) và **mới, GĐ1**. Mục 3.2 là bản
ghi của tính năng khác đã nhận vào danh mục, tất cả ở GĐ2+; mục 3.3 là bản ghi các PR khác đề nghị mà chủ F02
chưa rà.

Trong tệp này, "Dn" không kèm nguồn là quyết định ở `research.md` của F02 (ví dụ D6 là bộ che chữ tự do, D7 là băm
vị trí). Quyết định chung của nhóm ghi kèm nguồn, ví dụ "D2 ở `specs/README.md` mục 8.1" (tên cảnh báo P1 thiếu
đội); hai dãy số trùng nhau nhưng khác nghĩa.

## 1. `DecisionLogEntry`

Định nghĩa hiện tại: `backend/src/cuunan/domain/models.py:319-332`, lớp `Strict` (`extra=forbid`, strict).

| Trường | Kiểu | Hiện trạng | Ràng buộc |
|---|---|---|---|
| `seq` | `int ≥ 0` | có | Liên tục từ 0, bằng vị trí trong chuỗi |
| `at` | `datetime` (có múi giờ) | có | Lấy từ đồng hồ chung (D8); không lùi trong một lần chạy |
| `actor_kind` | `ActorKind`: `human`, `system`, `model` | có | `model` chỉ dùng khi ghi đầu ra của mô hình đã qua hợp đồng (FR-019) |
| `actor_id` | `str` | có | Mã cán bộ hoặc mã thành phần (`cong-tiep-nhan`, `intake`, `triage`, `dieu-dong`, `policy-guardian`…); không phải họ tên |
| `action` | `str` | có | Theo danh mục ở mục 3 |
| `incident_id` | `str \| None` | có | Không ràng buộc khóa ngoại |
| `payload` | `dict[str, Any]` | có | Các khóa `reason`, `note`, `resolution_note` đã qua bộ che (D6); không có số điện thoại, họ tên, tọa độ thô |
| `ruleset_version` | `str` | có | Gán bởi `DecisionLedger.append()` từ `cuunan.RULESET_VERSION` |
| `model_version` | `str \| None` | có | Bắt buộc khi `actor_kind=model` |
| `approver_id` | `str \| None` | **mới** | Bắt buộc và bằng `actor_id` khi `actor_kind=human` và hành động thuộc tập D5 |
| `inputs_hash` | `str \| None`, 64 ký tự hex | **mới** | Bắt buộc với `PLAN:*` và `PRIORITY_OVERRIDE` (D4) |
| `idempotency_key` | `str \| None` | **mới, GĐ1** | Duy nhất trong chuỗi (D12) |
| `prev_hash` | `str`, 64 ký tự hex | có | Bằng `hash` của bản ghi `seq-1`; bản ghi 0 dùng GENESIS = `"0" * 64` |
| `hash` | `str`, 64 ký tự hex | có | SHA-256 của dạng chuẩn hóa (mục 2) |

**Validator ngữ nghĩa** (mới, T004), chạy sau khi kiểm kiểu:

1. `actor_kind == human` và `action ∈ {PLAN:DA_DUYET, PLAN:TU_CHOI, PRIORITY_OVERRIDE, EXPORT}` hoặc `action`
   khớp `^STATE:[A-Z_]+->(ASSIGNED|REJECTED)$` → `approver_id` khác rỗng và `approver_id == actor_id`.
2. `action ∈ {PLAN:DE_XUAT, PLAN:DA_DUYET, PLAN:TU_CHOI, PRIORITY_OVERRIDE}` → `inputs_hash` khớp
   `^[0-9a-f]{64}$`.
3. `actor_kind == model` → `model_version` khác rỗng.

Vi phạm thì ném `ValidationError`. Bên gọi `append()` là mã tất định của hệ thống, nên lỗi này là lỗi lập trình
và phải lộ ra trong kiểm thử. Lỗi này không phải lỗi dữ liệu của người dùng.

## 2. Dạng chuẩn hóa và hàm băm

Đặc tả đầy đủ cho bên thứ ba: [contracts/ledger-canonical-form.md](./contracts/ledger-canonical-form.md).

```text
body      = entry.model_dump(mode="json", exclude={"hash"})
body      = body bỏ các khóa approver_id, inputs_hash, idempotency_key nếu giá trị là null
canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
hash      = sha256(canonical).hexdigest()
```

- `prev_hash` nằm trong `body`, nên bản ghi nối với bản ghi trước qua băm.
- Các khóa cũ có giá trị `null` (`incident_id`, `model_version`) vẫn nằm trong `body`. Nhờ vậy bản ghi ghi trước
  thay đổi có cùng băm (D2).
- `at` tuần tự hóa theo ISO 8601. Múi giờ UTC ghi là `Z`, ví dụ `2025-11-19T01:30:00Z`.

## 3. Danh mục hành động

| `action` | Tác nhân | Nơi ghi | `payload` (sau thay đổi) | `approver_id` | `inputs_hash` |
|---|---|---|---|---|---|
| `MSG:RECEIVED` | system `cong-tiep-nhan` | `backend/src/cuunan/service/center.py:226-237` | `msg_id`, `channel`, `source_ref`, `pii_masked` (số lượng) | — | — |
| `EXTRACT` | model `intake` hoặc system | `center.py:257-271` | `msg_id`, `source` (`live`/`cached`/`rules`), `confidence`, `missing`, `llm_error`, `escalated` | — | — |
| `MERGE` | system `hop-nhat` | `center.py:281-288` | `msg_id`, `score`, `reasons` (GĐ1, T049: chỉ còn loại khóa, không còn giá trị khóa hộ) | — | — |
| `STATE:A->B` | theo tác nhân của chuyển | `backend/src/cuunan/domain/state_machine.py:74-97` | `reason` (đã che), `role` | bắt buộc khi B là `ASSIGNED` hoặc `REJECTED` | — |
| `TRIAGE` | system `triage` | `center.py:343-359` | `category`, `urgency`, `credibility`, `credibility_parts`, `rule_hits`, `abstained`, `decided_by` | — | — |
| `OUTBOX` | system `truyen-thong` | `center.py:399-406` | `template_id`, `has_contact` (có/không, không ghi số) | — | — |
| `PRIORITY_OVERRIDE` | human | `center.py:504-516` | `from`, `to`, `reason` (đã che), `role` | bắt buộc | băm của `TriageDecision` bị ghi đè |
| `CALLBACK` | human | `center.py:536-543` | `result`, `note` (đã che) | — | — |
| `SET_LOCATION` | human | `center.py:587-594` | `from`, `to`, `commune_code`, `loc_hash` (D7). Trước thay đổi là `lat`, `lon`, `from` | — | — |
| `PLAN:DE_XUAT` | system `dieu-dong` | `center.py:626-640` | `plan_id`, `requested_by`, `solver`, `solver_version`, `assignments`, `unassigned`, `matrix` | — | băm kế hoạch (D4) |
| `PLAN:DA_DUYET`, `PLAN:TU_CHOI` | human | `center.py:716-722` | `plan_id`, `approved`, `note` (đã che) | bắt buộc | cùng giá trị với `PLAN:DE_XUAT` |
| `POLICY:CHAN`, `POLICY:HOI_NGUOI` | system `policy-guardian` | `backend/src/cuunan/policy/engine.py:68-80` | `policy_version`, `requested`, `by`, `rules` | — | — |
| `ALERT:P1_QUA_HAN` | system `giam-sat-thoi-gian` | `center.py:766-773` | `minutes` | — | — |
| `EXPORT` (mới, GĐ1) | human | `backend/src/cuunan/api/main.py` (T035) | `audience` (`noi_bo`/`ben_ngoai`), `entries`, `head`, `to_seq` | bắt buộc | băm `{from_seq, to_seq, head}` |
| `ALERT:P1_CHO_DUYET` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_waiting_review` | `plan_id`, `reserved_team_id` | — | — |
| `ALERT:P1_KHONG_DU_DOI` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_no_team` | `plan_id`, `state` (trạng thái sự vụ, không đổi) | — | — |
| `REPORT:XUAT_CAP` (có, PR #46) | human, qua POL-006 | `center.py`, hàm `export_cap` | `audience` (`cap_tren`), `format`, `identifier`, `status`, `role`, `policy` (mã luật đã xét), `incident_ids`, `sha256` của tệp đã phát hành | — (T004 quyết có đưa vào tập D5 không) | — |
| `REPLAY:BAT_DAU`, `REPLAY:DUNG` (có, PR #46) | người bấm; thiếu danh tính thì mã `khong-ro-danh-tinh` (bắt đầu) hoặc system `supervisor` (dừng) | `replay/runner.py`, hàm `_record` | `scenario_id`, `speed`, `sent`, `total`, `role` | — | — |
| `DEMO_RESET` (có, PR #46) | human, qua POL-011 | `center.py`, hàm `reset_demo` | `incidents`, `messages`, `plans`, `outbox` (số đếm), `role`, `policy`, `boot_id`, `next_boot_id`, `archive` (tên tệp lưu trữ) | — | — |
| `DEMO_RESET:THAT_BAI` (có, PR #46) | human | `center.py`, hàm `reset_demo` | `role`, `boot_id`, `error` (chỉ tên lớp lỗi, không có thông điệp) | — | — |
| `LEDGER:CHUOI_MOI` (có, PR #46) | system `nhat-ky` | `ledger.py`, hàm `rotate` | `reason` (`DEMO_RESET`), `by` (dạng `loại:mã:vai`), `boot_id`, `previous_head`, `previous_entries`, `archive` | — | — |

Chuyển sang `ESCALATED` là một bản ghi `STATE:…->ESCALATED` do `transition()` ghi, không phải hành động riêng.
Từ PR #46 (D2 ở `specs/README.md` mục 8.1), hệ thống không tự chuyển sự vụ sang `ESCALATED`: P1 không có đội rảnh sinh một bản ghi
`ALERT:P1_KHONG_DU_DOI` và giữ nguyên trạng thái; chỉ người chỉ huy chuyển sang `ESCALATED` (I4 của F01). Ở commit
`f79e2cc`, bản ghi này còn do hệ thống sinh ở `center.py:614-622`.

Cột "Nơi ghi" của các dòng PR #46 nêu tên hàm thay cho số dòng, vì nhánh spec tách từ `f79e2cc` và chưa có các
hàm đó.

### 3.1 Xoay chuỗi khi làm mới dữ liệu demo (có, PR #46)

Lệnh "Làm mới dữ liệu demo" (`POST /api/demo/reset`, luật POL-011) không sửa và không xóa bản ghi nào:

1. Tệp của chuỗi đang dùng được chuyển nguyên vẹn sang `<state_dir>/ledger-archive/ledger-<giờ UTC>-<boot_id
   cũ>.jsonl`; nhật ký chỉ nằm trong bộ nhớ thì toàn chuỗi được ghi ra tệp đó. Sau đó `DEMO_RESET` được ghi làm
   bản ghi cuối của chuỗi cũ, chỉ vào tệp lưu trữ.
2. Chuỗi mới mở bằng `LEDGER:CHUOI_MOI` ở `seq` 0, `prev_hash` là GENESIS. Nội dung ghi `previous_head` (băm của
   bản ghi `DEMO_RESET`), `previous_entries` (số bản ghi của chuỗi cũ, kể cả `DEMO_RESET`) và `archive`.
3. Tệp lưu trữ đã có thì không bao giờ bị ghi đè. Không chuyển được tệp (ví dụ tệp đang bị chương trình khác mở
   trên Windows) thì không có gì bị xóa: chuỗi đang dùng ghi thêm `DEMO_RESET:THAT_BAI`, API trả 409 kèm thông báo
   tiếng Việt.

Kiểm hai chuỗi nối nhau: mỗi tệp tự hợp lệ theo `contracts/ledger-canonical-form.md` mục 3; `previous_head` của
bản ghi 0 ở chuỗi mới bằng `hash` của bản ghi cuối trong tệp lưu trữ; `previous_entries` bằng số bản ghi của tệp
đó.

Thời điểm: `LEDGER:CHUOI_MOI` mang giờ máy thật, vì sau khi làm mới, đồng hồ thôi theo giờ kịch bản. FR-011 chỉ
đòi thời điểm không lùi trong một lần chạy, nên điều này không trái FR-011.

Kiểm thử trên `feat/khung-du-an` (756a361), ghi bằng tên tệp vì nhánh spec chưa có các tệp này:
`test_ledger.py::test_rotate_moves_the_persisted_chain_intact_and_links_the_new_one`,
`test_ledger.py::test_rotate_never_overwrites_an_existing_archive`,
`test_ledger.py::test_a_rotation_that_cannot_move_the_file_writes_nothing`,
`test_demo_reset.py::test_reset_archives_the_chain_and_both_chains_verify`,
`test_demo_reset.py::test_a_reset_that_cannot_archive_the_ledger_changes_nothing`,
`test_demo_reset.py::test_reset_timestamp_of_the_new_chain_is_the_real_clock`.

### 3.2 Bản ghi của tính năng khác (GĐ2+)

Đề nghị nhận ở bình luận cập nhật ngày 10/12/2026 trên #2 và ở mục 4 của #40. Chủ F02 nhận các loại dưới đây vào
danh mục, kèm chín quy tắc chung (research.md D14). Mỗi tính năng tự ghi bản ghi của mình và tự kiểm thử; F02 không
thêm việc cài đặt nào cho các loại này. Tất cả ở **[GĐ2+]**, theo giai đoạn của tính năng đề nghị. Cột "Ghi chú
của chủ F02" là điều kiện để bản ghi được nhận; dòng ghi **khác đề nghị** là chỗ chủ F02 sửa so với đề nghị gốc.

**Quy tắc chung** (áp cho mọi dòng ở mục này và mọi loại thêm sau):

1. **Chữ tự do** chỉ đặt ở cấp đầu của `payload`, dưới khóa `reason`, `note` hoặc `resolution_note`. Bộ che của
   nhật ký chỉ chạy trên ba khóa này (D6). Mức che GĐ0 là bản của PR #27, đã gộp vào `feat/khung-du-an` ở
   `ece166c`: bỏ ký tự vô hình trước, số di động và số máy bàn thành `[SĐT]`, từ viết hoa đứng sau danh xưng thành
   `[TÊN]`, lỗi bất ngờ thì thay cả chuỗi bằng `[ĐÃ CHE]`, không bao giờ từ chối ghi. Bộ che không bắt được tên
   viết thường hay tên không đứng sau danh xưng (như lý do gộp tin trước commit `e958275`), nên mã không được tự
   ghép một tên đã biết vào chữ tự do rồi trông vào bộ che. "Lý do" trong đề nghị là `reason`, "ghi chú" là `note`. Khóa khác chỉ
   chứa mã liệt kê, mã đối tượng, số đếm, cờ, thời điểm hoặc băm.
2. **Không dữ liệu cá nhân thô**: không số điện thoại, họ tên, địa chỉ, tọa độ (của người dân và của thành viên
   đội), mã người dùng của nền tảng nhắn tin, nội dung tin, lời người gọi hay bản chép lời. Người dân chỉ được
   nhắc tới qua mã nội bộ (`msg_id`, `ticket_code`, `session_id`, `incident_id`).
3. **Băm định danh phải có khóa**: muốn đối chiếu một định danh ngoài (số gửi tới, mã người dùng của nền tảng, mã
   thiết bị chưa đăng ký, mã tham chiếu có thể chứa số) thì ghi HMAC-SHA-256 với khóa riêng của nơi triển khai,
   nằm ngoài nhật ký (cùng khóa muối `CUUNAN_LEDGER_SALT` của D7), lấy 16 ký tự hex đầu. Không ghi SHA-256 trần:
   không gian số điện thoại nhỏ nên dò ngược được.
4. **Người trong nội dung** chỉ ghi bằng mã cán bộ, như `actor_id`. Học viên diễn tập ghi bằng bí danh; bảng bí
   danh nằm ngoài nhật ký.
5. **Người duyệt** ("người duyệt", `approver_id`, `approved_by` trong đề nghị) ghi vào trường `approver_id` của
   bản ghi (FR-007), không ghi trong `payload`. Khi tính năng đó cài đặt, hành động của nó được thêm vào tập của
   validator D5.
6. **Thời điểm**: `at` là giờ của đồng hồ chung lúc máy chủ ghi (FR-011). Giờ trên thiết bị, giờ kịch bản của
   phòng diễn tập hay giờ đối tác báo là khóa riêng trong `payload`; không dùng tên khóa `at` trong `payload`.
7. **Không khóa bí mật**: không ghi khóa riêng, mã truy cập, mật khẩu, mã ghi danh. Được ghi mã khóa (`kid`,
   `key_id`), dấu vân tay khóa công khai (`jkt`), nhãn và hạn.
8. **Lỗi** ghi bằng mã lỗi hoặc tên lớp lỗi và mã trạng thái, không ghi thân trả lời hay thông điệp lỗi của bên
   ngoài, vì chúng có thể lặp lại nội dung đã gửi (như `DEMO_RESET:THAT_BAI` ở mục 3).
9. **Tác nhân**: `actor_kind` chỉ nhận giá trị của F01 (`human`, `system`, `model`). Vai (`quan_tri`, `chi_huy`…)
   ghi ở `payload.role`, như bản ghi `STATE:*`. Tác nhân `partner` của F36 chỉ dùng được sau khi chủ F01 thêm
   `ActorKind.PARTNER` (giá trị `partner`, câu hỏi Q2 của F36).

#### F29 — Ứng dụng hiện trường ngoại tuyến (PR #34; data-model.md mục 5 của F29; việc T063 của F29)

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `FIELD:ACTION` | human (người bấm) | `action_id`, `kind`, `channel`, `pressed_at_device`, `clock_skew_s`, `outcome` | `at` là giờ máy chủ nhận (quy tắc 6); gửi lại cùng `action_id` không sinh bản ghi thứ hai |
| `FIELD:CONFLICT` | system | `conflict_id`, `action_ids`, trạng thái và `team_id` lúc nhận | — |
| `FIELD:CONFLICT_RESOLVED` | human | `conflict_id`, `status`, `reason` | `reason` qua bộ che |
| `TEAM:SILENT` | system | `alert_id`, `team_id`, `last_heard_kind`, số phút im lặng | không ghi vị trí cuối của đội (quy tắc 2) |
| `TEAM:SILENT_CHECKED` | human | `alert_id`, `check_result` | `check_result` là mã liệt kê |
| `FIELD:DEVICE_REVOKED` | human | `device_id`, `team_id` | — |
| `FIELD:SECURITY` | system | mã lý do từ chối (chữ ký sai, máy đã thu hồi, số không đăng ký), băm nguồn | băm nguồn theo quy tắc 3, vì nguồn có thể là số điện thoại |

#### F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều (PR #35; data-model.md mục 5 của F30; việc T074 của F30)

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `CHANNEL:EVENT_REJECTED` | system | `channel`, `verdict`, băm nguồn | băm nguồn theo quy tắc 3 |
| `CHANNEL:ROUTE` | system | `item_id`, `route`, `reason`, mẫu và phiên bản | `reason` là mã tuyến; chữ tự do thì qua bộ che |
| `CHANNEL:SUPERSEDED` | system | `item_id` cũ, `item_id` mới | — |
| `CHANNEL:HEALTH` | system | `channel`, trạng thái cũ, trạng thái mới, mã lỗi | quy tắc 8 |
| `CHANNEL:TOGGLED` | human | `channel`, chế độ cũ, chế độ mới, mã commit của báo cáo kiểm thử | — |
| `CHANNEL:SECRET_ROTATED` | human | `channel`, hạn chuyển giao | quy tắc 7: không ghi khóa cũ, khóa mới hay băm của chúng |
| `ZBS:TEMPLATE_SUBMITTED` | human | `f16_template_id`, `f16_version`, `provider_template_id` | không ghi câu chữ của mẫu; câu chữ nằm ở danh mục mẫu của F16 |
| `ZBS:TEMPLATE_STATUS` | system | `f16_template_id`, `f16_version`, trạng thái mới, `reason` | lý do của nhà cung cấp ghi ở `reason`, qua bộ che |
| `PIN:USED` | system `ung-dung-nho` | `ticket_code`, kết quả (`attached`, `expired`, `already_used`, `token_failed`) | không tọa độ; vị trí ghim chỉ vào kho sự vụ |

#### F31 — Voicebot nhận cuộc gọi tràn (PR #36; data-model.md mục 7 của F31; việc T078 của F31)

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `VOICE:ROUTED` | system | `session_id`, `free_agents`, `queue_len`, `threshold`, `routed_to`, `reason` | không ghi số gọi đến |
| `VOICE:SCREENED` | system | `session_id`, `screen_result`, `screen_source`, độ tin cậy, `incident_id` | không ghi lời người gọi hay bản chép lời |
| `VOICE:TAKEN_OVER` | human | `session_id`, `dialog_state` lúc nhận, thời gian dừng phát | người nhận là `actor_id` |
| `VOICE:CALLBACK_SCHEDULED` | system | `session_id`, `ticket_code`, `reason` | số gọi lại chỉ nằm ở kho dữ liệu cá nhân |
| `VOICE:PROMPT_BLOCKED` | system | `session_id`, `prompt_id`, `script_version`, mã luật | đi cùng bản ghi `POLICY:CHAN` của cổng chính sách, không thay nó; chỉ mang mã luật, không lặp lý do hay phiên bản bộ luật (I7 của F18: mỗi kết quả chặn có đúng một bản ghi `POLICY:*`) |
| `VOICE:MODE_DTMF` | system | `session_id`, `reason` (lỗi nhận dạng, quá tải) | `reason` là mã liệt kê |
| `VOICE:CALL_CLOSED` | system | `session_id`, `ended_by`, `branch`, `script_version`, số lượt | — |
| `VOICE:SCRIPT_APPROVED` | human | `version`, băm bộ âm thanh | người duyệt vào `approver_id` (quy tắc 5) |

#### F33 — Trung tâm điều hành tỉnh (PR #37; data-model.md mục 7 của F33; việc T104 của F33)

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `ACCESS:CROSS_SCOPE_DENIED` | human | `role`, phạm vi, loại dữ liệu, băm có khóa của mã bị đọc, điểm vào | người dùng là `actor_id`; băm theo quy tắc 3 |
| `PROVINCE:UNIT_SWITCHED` | human | đơn vị cũ, đơn vị mới | — |
| `PROVINCE:OWNER_SET` | human | `incident_id`, mã xã đã chọn, mã các xã ứng viên | — |
| `PROVINCE:OVERLOAD_FLAG` | system | mã xã, `overloaded`, `p1_unassigned`, `p1_open`, ngưỡng | — |
| `PROVINCE:SUPPORT_ACK` | human | `request_id`, `incident_id` | người nhận là `actor_id` |
| `PROVINCE:SUPPORT_RETURNED` | human | `request_id`, `incident_id`, `reason` | `reason` qua bộ che |
| `PROVINCE:TAKEOVER_STARTED` | human | `takeover_id`, mã xã, `reason`, trạng thái kết nối, nhịp cuối | người duyệt vào `approver_id` (quy tắc 5) |
| `PROVINCE:TAKEOVER_ENDED` | human | `takeover_id`, mã xã, vai của người trả, `note` | như trên |
| `PROVINCE:SHIFT_HANDOVER` | human | `handover_id`, mã cán bộ nhận ca, `content_hash` | người giao là `actor_id`; nội dung bàn giao không vào nhật ký |
| `PROVINCE:NATIONAL_EXPORTED` | human | `overview_id`, băm tệp, kết quả của luật | `approved_by` thành `approver_id`; là một lần xuất ra ngoài như `EXPORT` |

Trong lúc tiếp quản, bản ghi sẵn có của F13, F14 thêm khóa `takeover_id` vào `payload`. Khóa thêm trong `payload`
không đổi dạng chuẩn hóa (mục 2).

#### F34 — Nút biên cấp xã (PR #38; data-model.md mục 7 của F34; việc T107 của F34)

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `EDGE:ENROLLMENT_ISSUED` | human | mã xã, hạn, `replace_node_id` | người tạo là `actor_id`; không ghi mã ghi danh (quy tắc 7) |
| `EDGE:ENROLLED` | system | `node_id`, `node_code`, mã xã, băm khóa công khai, `replaced_node_id` | — |
| `EDGE:REVOKED` | human | `node_id`, `reason`, `applied_through` | người duyệt vào `approver_id` |
| `EDGE:CHAIN_START` | system | `node_id`, mã xã, băm bản ghi danh | bản ghi `seq` 0 của chuỗi của nút, không nằm ở chuỗi máy chủ |
| `EDGE:WRITER_CHANGED` | system hoặc human | mã xã, nơi ghi cũ, nơi ghi mới, `reason`, `node_id` | — |
| `EDGE:MERGED` | system | `node_id`, `from_seq`, `to_seq`, băm cuối chuỗi sự kiện, `ledger_head`, `applied`, `conflicts_opened` | là neo của chuỗi nút trong chuỗi máy chủ (`contracts/ledger-canonical-form.md` mục 4) |
| `EDGE:CHAIN_BROKEN` | system | `node_id`, `batch_id`, `quarantine_reason`, `seq` lỗi đầu tiên | `quarantine_reason` dùng mã lỗi của mục 6 (`seq_gap`, `prev_mismatch`, `hash_mismatch`, `parse_error`) khi lỗi là lỗi chuỗi |
| `EDGE:SCOPE_REJECTED` | system | `node_id`, `seq`, mã xã của nút, mã xã trong sự kiện | — |
| `EDGE:CONFLICT_OPENED` | system | `conflict_id`, loại, `incident_ids`, `team_id`, `node_id`, `other_origin`, `takeover_id` | — |
| `EDGE:CONFLICT_RESOLVED` | human | `conflict_id`, cách xử lý, `reason`, `role` | người duyệt vào `approver_id`; bản ghi của thao tác thật đi kèm |
| `EDGE:IMPORTED` | human | `node_id` cũ, đoạn `seq`, kết quả kiểm chuỗi | người duyệt (chỉ huy xã) vào `approver_id` |

Câu hỏi Q4 của F34 (xuất và kiểm nhật ký gồm chuỗi của từng nút): chuỗi của nút là một chuỗi riêng theo đúng
`contracts/ledger-canonical-form.md` phiên bản 1; máy chủ không ghi lại quyết định của nút mà neo bằng
`EDGE:MERGED`. Bản xuất (T035) và công cụ kiểm chứng độc lập (T036) của F02 ở GĐ1 làm việc trên một chuỗi mỗi tệp,
nên kiểm được từng tệp chuỗi nút mà không cần sửa. F02 chưa có việc xuất gộp nhiều chuỗi; tới khi có, F34 dùng
`cuunan-edge ledger-export` và `cuunan-edge verify` (việc T109 của F34) và phải theo đúng hợp đồng đó.

#### F35 — Diễn tập trên bàn và bản sao số cấp xã (PR #39; data-model.md mục 7 của F35; việc T123 của F35)

Mọi bản ghi `DRILL:*` chỉ có trong nhật ký của phòng diễn tập: một chuỗi riêng theo cùng dạng chuẩn hóa, không bao
giờ trộn vào nhật ký vận hành. Bản ghi `EXTRACT` với tác nhân system `drill-script` cũng chỉ có ở chuỗi đó (câu hỏi
Q4 của F35).

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `DRILL:CREATED` | human | `session_id`, `scenario_id`, `variant`, `twin_id`, `twin_version`, `trainer_alias` | bí danh (quy tắc 4) |
| `DRILL:ROSTER_IMPORTED` | human | `session_id`, số học viên, danh sách bí danh và vai | không ghi họ tên |
| `DRILL:STARTED` | human | `session_id`, `fault_commitment`, `code_commit`, `scoring_version` | — |
| `DRILL:PAUSED`, `DRILL:RESUMED` | human (tạm dừng do khởi động lại: system) | `session_id`, giờ kịch bản, lý do (`nguoi_huan_luyen`, `khoi_dong_lai`) | giờ kịch bản là khóa riêng (quy tắc 6) |
| `DRILL:SEEKED` | human | `session_id`, giờ kịch bản đi và đến, số phần tử đã tiêm ngay | — |
| `DRILL:INJECTED` | human | `session_id`, `inject_id`, `kind`, giờ kịch bản | **khác đề nghị**: không ghi nội dung tin, kể cả bản đã che số; nội dung nằm ở kịch bản diễn tập đã có cam kết băm |
| `DRILL:CALLBACK_ROLEPLAY` | human | `session_id`, `incident_id`, bí danh học viên | — |
| `DRILL:ENDED` | human | `session_id`, trạng thái cuối, `scenario_reached_s` | — |
| `DRILL:FAULTS_REVEALED` | human | `session_id`, danh sách lỗi cài sẵn, muối, băm kiểm lại | muối này công bố sau khi lộ theo thiết kế cam kết; không phải khóa của quy tắc 3 |
| `DRILL:REVEAL_REJECTED` | human | `session_id`, băm tính được, `fault_commitment` | — |
| `DRILL:REPORT_EXPORTED` | human | `session_id` hoặc mã phép so, băm gói xuất, kết quả bộ kiểm câu chữ | — |
| `DRILL:TRAINEE_WITHDRAWN` | human | `session_id`, bí danh | — |

#### F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113 (PR #44; data-model.md mục 7 của F36; việc T137 của F36)

Cột "Tác nhân" của đề nghị ghi vai (`quan_tri`, `chi_huy`); ở đây đó là `human` kèm `payload.role` (quy tắc 9).

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `INTEROP:PARTNER_REGISTERED` | human | `partner_id`, `version`, `agreement_id`, `signed_sha256` | — |
| `INTEROP:PARTNER_ACTIVATED` | human | `partner_id`, `version` | — |
| `INTEROP:PARTNER_VERSIONED` | human | `partner_id`, `from_version`, `to_version`, `narrowing` | — |
| `INTEROP:PARTNER_SUSPENDED`, `INTEROP:PARTNER_RESUMED`, `INTEROP:PARTNER_REVOKED` | human | `partner_id`, `reason` | `reason` qua bộ che |
| `INTEROP:PARTNER_KEY_ADDED`, `INTEROP:PARTNER_KEY_REVOKED` | human | `partner_id`, `kid`, `jkt` | quy tắc 7 |
| `INTEROP:SIGNING_KEY_ADDED`, `INTEROP:SIGNING_KEY_ACTIVATED`, `INTEROP:SIGNING_KEY_REVOKED` | human | `key_id`, `label`, `not_after` | quy tắc 7 |
| `INTEROP:CAP_SIGNED` | human | `report_id`, `doc_id`, `key_id`, `sha256`, `doc_status` | người ký vào `approver_id` |
| `INTEROP:PACKAGE_BUILT` | system `interop` | `distribution_id`, `kind`, `status`, `content_kind`, `sha256` | — |
| `INTEROP:PACKAGE_REJECTED` | system `interop` | `ref_id`, `schema`, `path`, `reason` | `path` là vị trí trong lược đồ, không phải giá trị của trường |
| `INTEROP:SENT` | human | `delivery_id`, `partner_id`, `content_kind`, `ref_id`, `approval_id` | người duyệt vào `approver_id` |
| `INTEROP:DELIVERY_ATTEMPT` | system `interop` | `delivery_id`, `attempt`, `outcome` (`ok`, `retry`, `fail`), `http_status` | — |
| `INTEROP:DELIVERY_FAILED` | system `interop` | `delivery_id`, `attempts`, `last_error` | `last_error` là mã lỗi (quy tắc 8) |
| `INTEROP:HANDOFF_PROPOSED` | human | `handoff_id`, `incident_id`, `partner_id`, `card_version`, `field_names`, `includes_contact` | chỉ tên trường và cờ có liên lạc, không giá trị |
| `INTEROP:HANDOFF_APPROVED`, `INTEROP:HANDOFF_REJECTED` | human | `handoff_id`, `includes_contact`, `reason` | người duyệt vào `approver_id` |
| `INTEROP:HANDOFF_SENT` | system `interop` | `handoff_id`, `delivery_id`, `simulated` | — |
| `INTEROP:HANDOFF_ACK` | `partner` | `handoff_id`, `acceptance_code`, `simulated` | cần `ActorKind.PARTNER` (quy tắc 9) |
| `INTEROP:HANDOFF_STATUS` | `partner` | `handoff_id`, `status`, `note_code`, `partner_at` | **khác đề nghị**: khóa `at` đổi thành `partner_at` (quy tắc 6); `note_code` là mã, không nhận chữ tự do của đối tác |
| `INTEROP:CALL_LOG_ANCHOR` | system `interop` | `seq`, `hash` | **khác đề nghị**: bỏ khóa `at`, vì trùng thời điểm của bản ghi |
| `INTEROP:VOLUNTEER_SOURCE_SET` | human | `source_id`, `reliability`, `terms_sha256` | — |
| `INTEROP:VOLUNTEER_IMPORTED` | human | `import_id`, `source_id`, `file_sha256`, các số đếm | không ghi dòng nào của tệp nhập |
| `INTEROP:REFERRAL_RECEIVED` | `partner` | `partner_id`, `partner_ref`, `msg_id`, `ticket_code` | `partner_ref` có thể chứa số thì ghi băm có khóa (quy tắc 3) |

`AUTH:TU_CHOI` với tác nhân `partner` là bản ghi của F26; F02 không đặt thêm loại nào cho nó, chỉ nhắc điều kiện
của quy tắc 9.

Chuỗi `interop` của sổ lời gọi (câu hỏi Q5 của F36): là chuỗi riêng, bản ghi theo cấu trúc của F36 chứ không phải
`DecisionLogEntry`, nhưng băm và điều kiện hợp lệ theo `contracts/ledger-canonical-form.md` mục 2 và mục 3. Đầu
chuỗi được neo vào nhật ký quyết định bằng `INTEROP:CALL_LOG_ANCHOR` lúc 00:00 mỗi ngày và mỗi lần xuất sổ; đối
chiếu neo theo mục 4 của hợp đồng đó.

### 3.3 Bản ghi đề nghị chưa nhận vào danh mục (chờ chủ F02 rà)

Các PR spec dưới đây đã ghi tên bản ghi sẽ dùng nhưng chủ F02 chưa rà từng dòng. Chúng **chưa** thuộc danh mục, nên
danh mục ở mục 3 và 3.2 chưa đủ cho GĐ0 và GĐ1. Khi rà, mỗi loại theo chín quy tắc của mục 3.2 và được ghi thành bảng
như mục 3.2; tính năng đề nghị tự ghi và tự kiểm thử bản ghi của mình. Danh sách lấy từ nhánh spec của từng PR ngày
10/12/2026.

| Tính năng | PR | Giai đoạn | Loại bản ghi đề nghị | Điều chủ F02 cần xem khi rà |
|---|---|---|---|---|
| F05 Tiếp nhận đa kênh | #23 | GĐ0 (`MSG:DUPLICATE`, F05-T012), GĐ1 | `MSG:DUPLICATE`, `MSG:TRUNCATED`, `MSG:FLAGGED_FLOOD` | Khóa chống trùng và khóa liên lạc ghi băm có khóa (quy tắc 3); không ghi văn bản bị cắt |
| F17 Báo cáo tình hình, CAP | #9 | GĐ0, GĐ1 | `REPORT:SITREP`, `REPORT:NHAP`, `REPORT:DUYET`, `REPORT:DA_DUYET`, `REPORT:DAU_VET_LECH`, `REPORT:CAP` | Mã đã gộp ghi `REPORT:XUAT_CAP` (mục 3), nên `REPORT:CAP` đổi theo; `audience` theo cách của F18 (`noi_bo` là nội bộ, giá trị khác là ra ngoài) |
| F19 Chế độ vận hành | #10 | GĐ1 | `MODE:DOI`, `MODE:XUNG_DOT`, `MODE:KHOI_DONG` | Lý do đổi chế độ dưới khóa `reason` (quy tắc 1); tác nhân `mode-monitor` là system |
| F16 Phản hồi người dân | #24 | GĐ1 | `CITIZEN:REPLY`, `OUTBOX:FAILED` | Không ghi nội dung tin hay số nhận (quy tắc 2, 3); lỗi gửi là mã lỗi (quy tắc 8) |
| F38 Hộ chưa lên tiếng | #25 | GĐ1 | `HOUSEHOLD:LINK`, `HOUSEHOLD:UNLINK`, `HOUSEHOLD:STATUS`, `HOUSEHOLD:CHECK_REQUESTED`, `HOUSEHOLD:EPISODE_CLOSED` | Hộ chỉ nhắc bằng mã nội bộ; không địa chỉ, không họ tên chủ hộ |
| F32 Điểm danh an toàn | #26 | GĐ1 | `CHECKIN:DRAFT`, `CHECKIN:APPROVED`, `CHECKIN:SENT`, `CHECKIN:REPLY`, `CHECKIN:CANCELLED`, `CHECKIN:CLOSED`, `CHECKIN:SIMULATOR` | Người duyệt đợt vào `approver_id` (quy tắc 5); câu trả lời của dân không vào nhật ký |
| F40 Sa bàn ngập 3D | #30 | GĐ1 | `SANDBOX:WATCH_CREATED`, `SANDBOX:WATCH_REPLACED`, `SANDBOX:WATCH_CLEARED`, `SANDBOX:WATCH_EXPIRED` | Vùng theo dõi ghi bằng mã ô hay mã xã, không tọa độ thô (quy tắc 2) |
| F37 Vòng học có quản trị | #51 | GĐ2+ | `LABEL:*`, `DATASET:*`, `TRAINING:*`, `MODEL:*`, `DRIFT:*`, `FAIRNESS:*` (data-model.md mục 7 của F37); trường mới `release_id` của `DecisionLogEntry` (F37-T019) | `release_id` nằm trong phần được băm: phải theo D2 của research.md (bỏ khóa khi `None`) để chuỗi cũ vẫn kiểm đúng; kiểm thử băm cố định (T003) phải ghim cả bản ghi có và không có trường này |

## 4. Kho SQLite một tệp (mới, T016)

Tệp `<CUUNAN_STATE_DIR>/ledger.sqlite3`; `PRAGMA journal_mode=WAL`; `PRAGMA synchronous=NORMAL` (hoặc `FULL`
theo `CUUNAN_LEDGER_SYNC`).

```sql
CREATE TABLE IF NOT EXISTS decision_log (
    seq             INTEGER PRIMARY KEY,          -- 0, 1, 2…
    at              TEXT    NOT NULL,             -- ISO 8601
    incident_id     TEXT,
    action          TEXT    NOT NULL,
    idempotency_key TEXT    UNIQUE,               -- GĐ1
    prev_hash       TEXT    NOT NULL,
    hash            TEXT    NOT NULL UNIQUE,
    entry_json      TEXT    NOT NULL              -- entry.model_dump_json(), nguồn để verify()
) STRICT;

CREATE INDEX IF NOT EXISTS decision_log_incident ON decision_log (incident_id, seq);

CREATE TRIGGER IF NOT EXISTS decision_log_no_update
BEFORE UPDATE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được sửa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_no_delete
BEFORE DELETE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được xóa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_chain
BEFORE INSERT ON decision_log
WHEN NEW.seq IS NOT (SELECT COALESCE(MAX(seq) + 1, 0) FROM decision_log)
  OR NEW.prev_hash IS NOT COALESCE(
       (SELECT hash FROM decision_log ORDER BY seq DESC LIMIT 1),
       '0000000000000000000000000000000000000000000000000000000000000000')
BEGIN SELECT RAISE(ABORT, 'decision_log: bản ghi không nối đúng đầu chuỗi'); END;
```

Ghi chú:

- `verify()` đọc `entry_json` theo `seq`, dựng lại `DecisionLogEntry` và tính lại băm. Các cột tách riêng chỉ để
  truy vấn. Nếu cột và `entry_json` lệch nhau, đó cũng là dấu hiệu can thiệp, và `verify()` báo lỗi
  `column_mismatch`.
- SQLite không có quyền theo vai trò. Ai giữ tệp vẫn `DROP TRIGGER` được. Đây là giới hạn đã ghi ở mục Giả
  định của spec, và được bù bằng neo đầu chuỗi (GĐ1).
- `DecisionLedger` giữ bản sao trong bộ nhớ để đọc nhanh. Mọi lần ghi đi qua kho trước, rồi mới thêm vào bộ
  nhớ.

## 5. Bảng `audit_log` của kho thí điểm (GĐ1, T042)

Thay đổi so với `infra/db/schema.sql:319-391`:

| Thay đổi | Lý do |
|---|---|
| Thêm cột `approver_id text`, `inputs_hash text`, `idempotency_key text UNIQUE` | Khớp hợp đồng mục 1 |
| Trigger nối chuỗi dùng `pg_advisory_xact_lock(hashtext('cuunan.audit_log'))` thay cho `SELECT … FOR UPDATE` | `cuunan_app` không có quyền UPDATE (:391) |
| Hàm trigger `SECURITY DEFINER`, `SET search_path = pg_catalog, public`, tên bảng đủ schema | Chạy được dưới quyền tối thiểu mà không bị chiếm `search_path` |
| Thêm vai trò `cuunan_app_login LOGIN IN ROLE cuunan_app`; compose và CI đăng nhập bằng vai trò này | Vai trò hiện có là `NOLOGIN` (:383-385), nên ứng dụng đang chạy bằng chủ sở hữu |

## 6. Cấu trúc kết quả

**Kết quả kiểm chứng** (T015). Lỗi toàn vẹn mang cùng thông tin:

```json
{ "valid": false, "entries": 412, "head": "<hash của bản ghi cuối đọc được>",
  "broken_seq": 50, "reason": "hash_mismatch" }
```

`reason` nhận một trong các giá trị sau:

- `seq_gap`: `seq` khác vị trí;
- `prev_mismatch`: `prev_hash` khác `hash` của bản ghi trước;
- `hash_mismatch`: băm tính lại khác `hash`;
- `column_mismatch`: chỉ có ở SQLite;
- `parse_error`: dòng không đọc được.

Khi hợp lệ, kết quả có dạng `{ "valid": true, "entries": N, "head": "<hash>" }`. Đây là dạng `/api/ledger/verify`
đang trả, nên trường cũ vẫn giữ.

**Tóm tắt xuất** (GĐ1, T035). Đây là dòng đầu của tệp xuất:

```json
{ "kind": "summary", "entries": 5231, "head": "<hash>", "to_seq": 5230,
  "exported_at": "2026-12-20T09:00:00Z", "canonical_version": "1",
  "audience": "noi_bo", "approver_id": "cb-chihuy-01" }
```

**Neo đầu chuỗi** (GĐ1, T039): `{ "seq": N, "hash": "<hash của bản ghi N>" }`. Báo cáo nhanh in neo ở dạng
`Neo nhật ký: #N · <12 ký tự đầu của hash>…`. Hàm `check_anchor(ledger, anchor)` trả `ok`, `missing` (chuỗi
ngắn hơn N+1) hoặc `mismatch`.

**Vi phạm kiểm toán** (GĐ1, T038):

```json
{ "code": "AG4", "seq": 318, "incident_id": "inc_…",
  "message_vi": "Mức P1 bị hạ xuống P2 bởi hệ thống, không có bản ghi đổi mức của người" }
```

## 7. Ví dụ bản ghi tổng hợp

Ví dụ dưới đây là dữ liệu tổng hợp. Phần băm được rút gọn bằng dấu ba chấm, vì vậy khối này không phải đầu vào
để kiểm chứng.

```json
{"seq":57,"at":"2025-11-19T02:14:00Z","actor_kind":"human","actor_id":"cb-chihuy-01",
 "action":"PLAN:DA_DUYET","incident_id":null,
 "payload":{"plan_id":"plan_…","approved":true,"note":"goi lai [SĐT] truoc khi xuat phat"},
 "ruleset_version":"…","model_version":null,"approver_id":"cb-chihuy-01",
 "inputs_hash":"3f…","prev_hash":"9a…","hash":"c1…"}
```
