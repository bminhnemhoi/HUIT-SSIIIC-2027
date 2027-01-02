# Mô hình dữ liệu (Phase 1): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`; các dòng ghi "PR #46"
ở mục 3 và mục 3.1 đối chiếu với merge commit `756a361` trên `feat/khung-du-an`

Tệp này mô tả hợp đồng `DecisionLogEntry` sau khi đổi, dạng chuẩn hóa, danh mục hành động, DDL của kho SQLite
và các cấu trúc kết quả. Cột "Hiện trạng" dùng bốn nhãn: **có**, **mới** (GĐ0), **mới, GĐ1** và **mới, GĐ2+**.
Mục 3.2 là bản ghi của tính năng khác đã nhận vào danh mục, tất cả ở GĐ2+; mục 3.3 là bản ghi các PR khác đề nghị
mà chủ F02 chưa rà; mục 3.4 là sổ tiền tố đã giữ chỗ cho từng tính năng; mục 3.5 là hai trường mới của
`DecisionLogEntry` mà F37, F43 đề nghị.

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
| `release_id` | `str \| None` | **mới, GĐ2+** (F37) | Bản phát hành mô hình mà bước xử lý tin đã dùng (mục 3.5); `None` ở bản ghi khác và khi chạy bản khởi đầu |
| `locale_pack` | `str \| None` | **mới, GĐ2+** (F43) | Mã ngắn của gói vùng đang chạy, dạng `<mã nước>@<phiên bản>#<8 ký tự hex>` (mục 3.5) |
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
- GĐ2+: `release_id` và `locale_pack` theo cùng quy tắc với ba khóa trên (bỏ khi `null`), và không được ghi ra tệp
  khi giá trị là `null` (mục 3.5).

## 3. Danh mục hành động

| `action` | Tác nhân | Nơi ghi | `payload` (sau thay đổi) | `approver_id` | `inputs_hash` |
|---|---|---|---|---|---|
| `MSG:RECEIVED` | system `cong-tiep-nhan` | `backend/src/cuunan/service/center.py:226-237` | `msg_id`, `channel`, `source_ref`, `pii_masked` (số lượng) | — | — |
| `EXTRACT` | model `intake` hoặc system | `center.py:257-271` | `msg_id`, `source` (`live`/`cached`/`rules`), `confidence`, `missing`, `llm_error`, `escalated`, `attempts` (số lần gọi mô hình), `needs_review`, `disagreements`, `provenance` (tên trường → nguồn), `model_only` (mã giá trị), `address_hint_dropped`, `normaliser_version`, `location_doubt` (chỉ có khi vị trí mang câu báo, F08 mục 10; không chép câu), `capped_by_transcript` và `reread_fields` (tên trường; F20, chỉ có với tin thoại nghe không chắc) | — | — |
| `TRANSCRIBE` (có, F20 T021) | model `nhan-dang-giong-noi`; system khi chưa bật nhận dạng | `backend/src/cuunan/service/voice.py` (`transcribe`) | `msg_id`, `audio_sha256_16`, `duration_s`, `segments`, `unclear_segments`, `min_confidence`, `mean_confidence`, `engine`, `model_version`, `params_version`, `source`, `placeholder`, `reason` (chỉ khi chưa nghe được); không có âm thanh hay chữ nào của người gọi | — | — |
| `EXTRACT:LOAI` | system `validator` | `backend/src/cuunan/service/center.py` (`_record_extraction`) | `msg_id`, `reason` (`sai_cau_truc` hoặc `sai_nghia`), `attempt` (số thứ tự lượt gọi); không có đầu ra của mô hình | — | — |
| `NEEDS_REVIEW:THEM` | system `supervisor` | `backend/src/cuunan/service/needs_review.py` (`flag`) | `item_id`, `msg_id`, `reason`, `attempts` (số lần thử lại) | — | — |
| `NEEDS_REVIEW:CHAY_LAI` | human | `backend/src/cuunan/service/needs_review.py` (`rerun`) | `item_id`, `msg_id`, `new_item_id` (có khi vẫn hỏng), `role` | — | — |
| `MERGE` | system `hop-nhat` (mô hình phân xử cặp vùng biên chỉ gợi ý, không gộp: F09 Q2, Vai A quyết ngày 23/12/2026) | `center.py:281-288` | `msg_id`, `score`, `reasons` (chỉ loại lý do, `fusion/reasons.py`; T049) | — | — |
| `STATE:A->B` | theo tác nhân của chuyển | `backend/src/cuunan/domain/state_machine.py:74-97` | `reason` (đã che), `role` | bắt buộc khi B là `ASSIGNED` hoặc `REJECTED` | — |
| `TRIAGE` | system `triage` | `center.py:343-359` | `category`, `urgency`, `credibility`, `credibility_parts`, `rule_hits`, `abstained`, `decided_by`; `conformal_version` khi có ngưỡng hiệu chuẩn (F11 T028) | — | — |
| `OUTBOX` | system `truyen-thong` | `center.py:399-406` | `template_id`, `has_contact` (có/không, không ghi số) | — | — |
| `PRIORITY_OVERRIDE` | human | `center.py:504-516` | `from`, `to`, `reason` (đã che), `role` | bắt buộc | băm của `TriageDecision` bị ghi đè |
| `CALLBACK` | human | `center.py:536-543` | `result`, `note` (đã che) | — | — |
| `SET_LOCATION` | human | `center.py:587-594` | `from`, `to`, `commune_from` (mã xã trước khi ghim, từ 23/12/2026, F08 T028), `commune_code`, `loc_hash` (D7), `source` (`ghim` hoặc `goi_y_dia_chi`), `provider` (chỉ khi chọn gợi ý địa chỉ: `local` hoặc `goong`; gộp #16 ngày 18/12/2026, không ghi nhãn hay mã địa điểm vì tra ngược ra tọa độ). Trước thay đổi là `lat`, `lon`, `from` | — | — |
| `PLAN:DE_XUAT` | system `dieu-dong` | `center.py:626-640` | `plan_id`, `requested_by`, `solver`, `solver_version`, `assignments`, `unassigned`, `matrix`, `explanation_hash` (SHA-256 của lời diễn giải lúc đề xuất, không ghi văn) | — | băm kế hoạch (D4) |
| `PLAN:DA_DUYET`, `PLAN:TU_CHOI` | human | `center.py:716-722` | `plan_id`, `approved`, `note` (đã che), `closures_changed` (chỉ khi lớp chặn đường đã đổi sau lúc lập phương án), `explanation_hash` (lời diễn giải đang hiện lúc người chỉ huy quyết) | bắt buộc | cùng giá trị với `PLAN:DE_XUAT` |
| `POLICY:CHAN`, `POLICY:HOI_NGUOI` | system `policy-guardian` | `backend/src/cuunan/policy/engine.py:68-80` | `policy_version`, `requested`, `by`, `rules` | — | — |
| `ALERT:P1_QUA_HAN` | system `giam-sat-thoi-gian` | `center.py:766-773` | `minutes` | — | — |
| `EXPORT` (mới, GĐ1) | human | `backend/src/cuunan/api/main.py` (T035) | `audience` (`noi_bo`/`ben_ngoai`), `entries`, `head`, `to_seq`. Xuất nhãn vận hành (F37, `service/label_export.py`) ghi thêm `report` = `nhan_van_hanh`, `labels` (số nhãn), `rules_version`, `sha256` của tệp; `audience` luôn là `noi_bo` | bắt buộc | băm `{from_seq, to_seq, head}` |
| `ALERT:P1_CHO_DUYET` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_waiting_review` | `plan_id`, `reserved_team_id` | — | — |
| `ALERT:P1_KHONG_DU_DOI` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_no_team` | `plan_id`, `state` (trạng thái sự vụ, không đổi) | — | — |
| `REPORT:XUAT_CAP` (có, PR #46) | human, qua POL-006 | `center.py`, hàm `export_cap` | `audience` (`cap_tren`), `format`, `identifier`, `status`, `role`, `policy` (mã luật đã xét), `incident_ids`, `sha256` của tệp đã phát hành | — (T004 quyết có đưa vào tập D5 không) | — |
| `REPLAY:BAT_DAU`, `REPLAY:DUNG` (có, PR #46) | người bấm; thiếu danh tính thì mã `khong-ro-danh-tinh` (bắt đầu) hoặc system `supervisor` (dừng) | `replay/runner.py`, hàm `_record` | `scenario_id`, `speed`, `sent`, `total`, `role` | — | — |
| `DEMO_RESET` (có, PR #46) | human, qua POL-011 | `center.py`, hàm `reset_demo` | `incidents`, `messages`, `plans`, `outbox` (số đếm), `role`, `policy`, `boot_id`, `next_boot_id`, `archive` (tên tệp lưu trữ) | — | — |
| `DEMO_RESET:THAT_BAI` (có, PR #46) | human | `center.py`, hàm `reset_demo` | `role`, `boot_id`, `error` (chỉ tên lớp lỗi, không có thông điệp) | — | — |
| `LEDGER:CHUOI_MOI` (có, PR #46) | system `nhat-ky` | `ledger.py`, hàm `rotate` | `reason` (`DEMO_RESET`), `by` (dạng `loại:mã:vai`), `boot_id`, `previous_head`, `previous_entries`, `archive` | — | — |
| `STORE:KHOI_PHUC` (có, F03 T017) | system `supervisor` | `backend/src/cuunan/service/durable.py`, hàm `recover` | `previous_boot_id`, `boot_id`, số đếm `incidents`, `messages`, `unfinished_messages` (tin nhận rồi chưa có sự vụ), `plans_waiting`, `reviews_waiting`; `undone_from_seq`, `undone_entries` (bản ghi của thao tác chưa kịp vào kho), `missing_entries`, `flagged_incidents` | — | — |
| `MODE:KHOI_DONG` (có, F19) | system `khoi-dong` | `backend/src/cuunan/modes/state.py`, hàm `record_startup` | `mode`, `mode_note`; theo giờ máy, mỗi lần khởi động một dòng | — | — |
| `MODE:DOI` (có, F19) | human, hoặc system `mode-monitor`, qua POL-013 | `modes/state.py`, hàm `change` | `from_mode`, `to_mode`, `kind` (`tay`, `tu_dong`), `reason` (đã che) | — | — |
| `MODE:XUNG_DOT` (có, F19) | người đổi | `modes/state.py`, hàm `change` | `from_mode` (bên gọi tưởng là), `current_mode`, `to_mode` | — | — |
| `AUTH:TU_CHOI` (có, F26) | người bị từ chối (theo tác nhân gọi) | `center.py`, hàm `_require_role`; nút bấm từ kênh nhắn tin của người chưa liên kết: `team_channel_reply` (system `kenh-doi`) | `op` (mã quyền), `role`, `required_roles`, `reason` (`vai`); với kênh nhắn tin thêm `chi_tiet` (`chua_lien_ket`) và `sender_hash` (băm có khóa, không phải mã gốc) | — | — |
| `AUTH:DANG_NHAP_SAI` (có, F26 GĐ1 T020) | system `auth` | `backend/src/cuunan/auth/sessions.py`, hàm `_check_password` (đăng nhập và xác thực lại) | `user_id` (chỉ khi tài khoản có thật; mã không có thật ghi `user_id` rỗng và `tai_khoan_co_that` sai), `so_lan` (lần sai liên tiếp) | — | — |
| `AUTH:KHOA_TAM` (có, F26 GĐ1 T020) | system `auth` | `auth/sessions.py`, hàm `_check_password` | `user_id` (như trên), `het_khoa_luc` | — | — |
| `AUTH:XAC_THUC_LAI` (có, F26 GĐ1 T023) | human `chi_huy` | `auth/sessions.py`, hàm `reauth` | `plan_id` (không có mã xác thực lại) | — | — |
| `AUTH:TAI_KHOAN` (có, F26 GĐ1 T019) | human `quan_tri` chạy lệnh `cuunan-account` (system `auth` khi tệp sửa tay) | `auth/sessions.py`, hàm `record_account_changes`, lúc máy chủ khởi động | `user_id`, `roles`, `communes`, `team_id`, `is_demo`, `disabled`, `cap_nhat_luc`, `role` | — | — |
| `POLICY_QUEUE:CHO` (có, F18 T043) | system `policy-guardian` | `center.py`, hàm đưa kết quả `HOI_NGUOI` vào hàng chờ | `action_id`, `requested`, `by`, `rules`, `policy_version` | — | — |
| `POLICY_QUEUE:DA_DUYET`, `POLICY_QUEUE:TU_CHOI` (có, F18 T043) | human `chi_huy` | `center.py`, hàm `decide_pending` | `action_id`, `requested`, `by`, `role`, `note`, `result` | — | — |
| `POLICY_QUEUE:HET_HAN` (có, F18 T056) | system `policy-guardian` | `center.py`, hàm `_expire_pending` (khi đọc hàng, khi quyết, khi nhận yêu cầu mới) | `action_id`, `requested`, `by`, `expires_at`; đúng một bản ghi cho mỗi mục | — | — |
| `REPORT:NHAP` (có, F17) | người lập (`truc_xa`, `chi_huy`, `quan_tri`) | `center.py`, hàm `create_report` | `report_id`, `fingerprint`, `ledger_anchor`, `role`, `cap_identifier`, `cap_status`, `text_source`, `text_model`, `rewrite_reason` | — | — |
| `REPORT:DUYET` (có, F17) | human `chi_huy` | `center.py`, hàm `approve_report` | `report_id`, `approval_id`, `fingerprint` (dấu vết chỉ huy đã thấy), `role` | bắt buộc | — |
| `REPORT:SITREP` (có, F17) | human, qua POL-006 | `center.py`, hàm `_record_release` | `audience`, `format` (`sitrep`), `report_id`, `approval_id`, `fingerprint`, `role`, `policy`, `policy_version`, `sha256` của tệp | — | — |
| `DEDUP_FLAG` (có, F09 T017) | system `hop-nhat` | `center.py`, hàm `_flag_duplicates` | `msg_id`, `other_incident_id`, `score`, `reasons` (chỉ loại lý do), `kind`; một bản ghi cho mỗi cặp | — | — |
| `SPLIT` (có, F09 T023) | human | `center.py`, hàm `split_report` | `report_id`, `new_incident_id`, `new_ticket_code`, `reason` (đã che), `role`, `origin_kept_location` | — | — |
| `MANUAL_MERGE` (có, F09 T029) | human | `center.py`, hàm `merge_incidents` | `absorbed_incident_id`, `absorbed_ticket_code`, `moved_report_ids`, `reason` (đã che), `role`, `priority_floor` | — | — |
| `CARD:TAO` (có, F15) | system `the-nhiem-vu` | `center.py`, hàm `apply_plan_decision` | `card_id`, `idempotency_key`, `plan_id`, `team_id`, `approver_id` | — | — |
| `CARD:CAP_NHAT` (có, F15) | system `the-nhiem-vu` | `center.py`, hàm `_emit` | `card_id`, `version`, `changed_fields` | — | — |
| `CARD:THU_HOI` (có, F15) | người đổi phân công, hoặc system `the-nhiem-vu` | `center.py`, hàm `_emit` | `card_id`, `reason` | — | — |
| `CONTACT:XEM` (có, F15 T018) | human `doi_truong` (đội đang được giao), `truc_xa` hoặc `chi_huy` | `center.py`, hàm `card_contact` | `card_id`, `report_id` (tin mang số đã xem); không ghi số hay khóa liên lạc | — | — |
| `MSG:DUPLICATE` (có, F05) | system `cong-tiep-nhan` | `center.py`, hàm `ingest` | `msg_id` của tin đầu, `channel`, `key_hash` (HMAC có khóa, quy tắc 3) | — | — |
| `MSG:IDEMPOTENCY_MISMATCH` (có, F05) | system `cong-tiep-nhan` | `center.py`, hàm `ingest` | `first_msg_id`, `channel`, `key_hash` (HMAC có khóa) | — | — |
| `MSG:TRUNCATED` (có, F05 GĐ1) | system `cong-tiep-nhan` | `center.py`, hàm `_note_truncation` | `msg_id`, `chars` (độ dài bản lưu), `kept` (số ký tự vào trích xuất); không ghi văn bản | — | — |
| `MSG:FLAGGED_FLOOD` (có, F05 GĐ1) | system `cong-tiep-nhan` | `center.py`, hàm `_flag_flood` | `msg_id`, `count` (số tin trong cửa sổ), `window_s`, `deferred` (tin được xếp sau tin thường); không ghi mã liên lạc | — | — |
| `MSG:PROCESS_FAILED` (có, F05 GĐ1) | system `cong-tiep-nhan` | `center.py`, hàm `_intake_failed` | `msg_id`, `error_type` (tên lớp lỗi, không ghi chuỗi lỗi vì có thể chứa chữ trong tin), `attempts`; tin vào hàng "Cần xử lý tay" | — | — |
| `MSG:ATTACHMENT_REJECTED` (có, F05 GĐ1) | system `cong-tiep-nhan` | `intake/channels/base.py`, hàm `ChannelGateway.accept` | `msg_id`, `channel`, `files` (nhãn từng tệp không nhận, ví dụ `[Ảnh quá lớn, không nhận được]`); không ghi tên tệp hay nội dung | — | — |
| `MSG:CHANNEL_ERROR` (có, F05 GĐ1) | system `cong-tiep-nhan`; `kenh-doi` khi là bot của đội (F15 T025) | `intake/channels/poller.py`, hàm `_record_error` | `channel`, `error_type` (tên lớp lỗi), `consecutive_failures`, `simulated`; ghi một lần ở lỗi liên tiếp thứ ba, không ghi chuỗi lỗi | — | — |
| `CALL:ENTERED` (có, F05 GĐ1) | human `truc_xa` | `center.py`, hàm `accept_call` | `msg_id`, `ticket_code`; số người gọi chỉ vào kho dữ liệu cá nhân | — | — |
| `DSR:RECEIVED` (có, F28 T073) | system `cong-tiep-nhan` | `center.py`, hàm `_route_data_request` | `request_id`, `ticket_code`, `channel`, `pii_masked`, `has_related_ticket`, `ack_template`; không ghi chữ tin, số hay khóa liên lạc | — | — |
| `DSR:RESPONDED` (có, F28 T073) | human `chi_huy` hoặc `quan_tri` | `center.py`, hàm `respond_data_request` | `request_id`, `kind`, `done_due_at`, `late` | — | — |
| `DSR:CONTACT_REVEALED` (có, F28 T073) | human `chi_huy` | `center.py`, hàm `data_request_contact` | `request_id`; không ghi số | — | — |
| `DSR:CLOSED` (có, F28 T073) | human `chi_huy` hoặc `quan_tri` | `center.py`, hàm `close_data_request` | `request_id`, `outcome`, `late`; ghi chú chỉ ở kho, đã che số | — | — |
| `AUDIO_PURGED` (có, F20 T046) | human `quan_tri` | `service/voice.py`, hàm `purge` | `msg_id`, `role`, `audio_sha256_16`, `reason`, `note` (đã che số); không có âm thanh | — | — |
| `RETENTION:PURGED` (có, F28) | human `quan_tri` | `service/retention.py`, hàm `apply` | `role` và số mục tới hạn ngay trước khi xóa: `messages`, `incidents`, `images`, `audio`, `contacts`, `data_requests`, `ledger_archives`; `live_ledger_entries` là số bản ghi quá 12 tháng còn trong chuỗi đang dùng. Không có mã tin, khóa hay nội dung. Mỗi lần chạy lệnh xóa đúng một bản ghi, kể cả khi không có gì tới hạn | — | — |
| `EDIT_FIELDS` (có, F13 GĐ1) | human | `service/fields.py`, hàm `edit` | `field`, `from`, `to`, `reason` (đã che), `role`, `confirmed` (tên cờ, chỉ khi người trực xác nhận một trường có cờ "đọc lại" của F20: `from` bằng `to`, vị trí chỉ ghi mã xã); một bản ghi cho mỗi trường | — | — |
| `AUTOMATION_STOP`, `AUTOMATION_RESUME` (có, F13 GĐ1) | human `chi_huy` | `service/automation.py` | `reason` (đã che), `role` | — | — |
| `BLIND_MODE_ON`, `BLIND_MODE_OFF` (có, F13 GĐ1) | human | `service/blind.py` | `reason` (đã che), `role` | — | — |
| `BLIND_ASSESSMENT` (có, F13 GĐ1) | human | `service/blind.py`, ghi trước khi đề xuất rời máy chủ | `independent` (mức người tự chấm), `role` | — | — |
| `BLIND_REVEAL` (có, F13 GĐ1) | human | `service/blind.py`, hàm `finalize` | `system_proposal`, `final`, `agree` | — | — |
| `ON_SITE` (có, F13 GĐ1) | human hoặc đội | `center.py`, hàm ghi xác nhận tại chỗ | `who_role`, `note` (đã che) | — | — |
| `SOURCE_FLAG` (có, F10 GĐ1) | system `dem-nguon` | `center.py`, `_flag_sources` | `kind` (`dong_loat`, `so_tung_bao_sai`), `report_ids` (không có số hay nội dung tin) | — | — |
| `MODE:MO_PHONG` (có, F19 GĐ1) | human | `center.py`, `set_simulated_outage` | `on` | — | — |
| `HANDOVER` (có, F12) | human | `center.py`, hàm bàn giao sự vụ | `target`, `handed_over_by`, `role`, `table_version`, `suggested`, `note` (đã che) | — | — |
| `TEAM:DA_TOI` (có, F15 GĐ1) | đội cứu hộ | `center.py`, hàm nhận nút bấm của đội | `team_id`, `arrived_at` | — | — |
| `TEAM:BAO_MUON` (có, F29, 24/12/2026) | đội trưởng của đội đã bị rút lệnh | `service/team_presses.py` | `late_report_id`, `card_id`, `team_id`, `status`, `state` (của sự vụ lúc đó), `has_note`; không có chữ của ghi chú | — | — |
| `CITIZEN:REPLY` (có, F16 GĐ1) | người dân qua mã phiếu | `center.py`, hàm nhận phản hồi của người dân | `kind`, `state`, `ack`, `via_merged_ticket`; `follow_up_msg_id` (câu thành tin mới) và `msg_id` (sự vụ chưa lập xong) khi có, thêm 25/12; không có nội dung tin | — | — |
| `OUTBOX:FAILED` (có, F16 GĐ1) | system `truyen-thong` | `comms/outbound.py`, `service/center.py` | `template_id`, `attempts`, `channel`; không ghi số, khóa liên lạc hay nội dung tin | — | — |
| `CLOSURE:THEM`, `CLOSURE:GO` (có, F14) | human | `center.py`, hàm thêm và gỡ vùng cấm đường | `closure_id`, `closures_snapshot`, `reason_hash`, `pending_plans_flagged`; `CLOSURE:THEM` có thêm `vertices` | — | — |
| `HOUSEHOLD:STATUS` (có, F12) | human; hết hạn thì system | `service/households.py` | mã hộ, trạng thái, `source`, `expires_at`, `incident_id`; không địa chỉ, không họ tên | — | — |
| `HOUSEHOLD:KIEM_TRA_DE_NGHI` (có, F12) | human | `service/households.py` | `request_id`, `household_id`, `decider_role`, `note` (đã che) | — | — |
| `HOUSEHOLD:EPISODE_CLOSED` (có, F38) | human (`chi_huy`) | `service/households.py` | `episode_id`, `next_episode_id`, `note` | — | — |
| `HOUSEHOLD:CHECK_REQUESTED` (có, F38) | human (bàn trực) | `service/center.py` (`create_check_incident`) | `target` (mã hộ), `incident_id`, `note` (đã che) | — | — |
| `HOUSEHOLD:LINK` (có, F38) | system (`khoang_cach`); human (`nguoi_chon`, `kiem_tra`, gộp tay) | `service/households.py` | `household_id`, `incident_id`, `method`, `distance_m`; khi gộp tay thêm `from_incident_id`; không tọa độ | — | — |
| `HOUSEHOLD:UNLINK` (có, F38) | human (bàn trực) | `service/households.py` | `household_id`, `incident_id`, `reason` (đã che) | — | — |
| `SANDBOX:WATCH_CREATED` (có, F40) | human (`chi_huy`) | `sandbox/service.py` | `watch_id`, `commune_code`, `stage_abs_cm`, `delta_cm`, `dataset_version`, `count`; không mã hộ, không tọa độ | — | — |
| `SANDBOX:WATCH_REPLACED` (có, F40) | human (`chi_huy`) | `sandbox/service.py` | như trên, thêm `replaced_watch_id` | — | — |
| `SANDBOX:WATCH_CLEARED` (có, F40) | human (`chi_huy`) | `sandbox/service.py` | `watch_id` | — | — |
| `SANDBOX:WATCH_EXPIRED` (có, F40) | human (`chi_huy`, khi đóng đợt của sổ hộ) | `sandbox/service.py` | `watch_id`, `episode_id` | — | — |
| `CHECKIN:DRAFT` (có, F32) | human (bàn trực) | `checkin/service.py` | `round_id`, `area_kind`, `area_size`, `event_kind`, `deadline_minutes`, `in_area`; không đa giác, không tên thôn | — | — |
| `CHECKIN:APPROVED` (có, F32) | human (`chi_huy`) | `checkin/service.py` | `round_id`, `approver_id`, `approver_role`, `recipients`, `template_version` | `approver_id` | — |
| `CHECKIN:SENT` (có, F32) | system `diem-danh` | `checkin/service.py` | `round_id`, `simulated`; một lần cho mỗi đợt, lúc tin đầu tiên được giao | — | — |
| `CHECKIN:REPLY` (có, F32) | system `diem-danh` | `checkin/service.py` | `round_id`, `household_id`, `result`, `channel`, `late`, `simulated`; không nguyên văn, không khóa liên lạc | — | — |
| `CHECKIN:CANCELLED` (có, F32) | human (`chi_huy`) | `checkin/service.py` | `round_id`, `actor_id`, `reason` (đã che) | — | — |
| `CHECKIN:CLOSED` (có, F32) | system `diem-danh` (hết hạn); human (`chi_huy`, đóng sớm) | `checkin/service.py` | `round_id`, `close_reason`, `counts` | — | — |
| `CHECKIN:SIMULATOR` (có, F32) | human (bàn trực) | `checkin/service.py` | `round_id`, `seed`, `households`, `replies` | — | — |
| `IMAGE:RECEIVED` (có, F21) | system `cong-tiep-nhan` | `service/images.py` | `image_id`, `msg_id`, `sha256` và dấu vân tay của ảnh, `mime`, `size_bytes`, cờ `has_captured_at`, `has_geo`; không tọa độ | — | — |
| `IMAGE:DESCRIBED` (có, F21) | model `doc-anh` | `service/images.py` | `image_id`, `evidence_id`, các nhãn quan sát, `scene_sha256` (không ghi câu mô tả), `source`, `attempts` | — | — |
| `IMAGE:FLAG` (có, F21) | system `doi-chieu-anh` | `service/images.py` | `flag_id`, `image_id`, `kind`, `origin`, `related_incident_id`, `hamming`, `rule_id` | — | — |
| `IMAGE:FLAG_REVIEWED` (có, F21) | human | `service/images.py` | `flag_id`, `conclusion`, `note_sha256`, `role` | — | — |
| `RISK_SNAPSHOT_LOADED`, `RISK_SNAPSHOT_REJECTED` (có, F22) | system `risk_layer` | `center.py`, hàm nạp lớp nguy cơ theo xã | bản nạp được: `version`, số xã, `source`, `license`; bản bị từ chối: `version`, `reason` | — | — |
| `REPLAY:TUA` (có, F04) | người bấm | `replay/runner.py` | `scenario_id`, `to`, `injected`, `role` | — | — |
| `REPLAY:TU_CHOI` (có, F04) | người bị từ chối | `backend/src/cuunan/api/deps.py`, hàm `refuse_replay` | `command`, `role`, `reason` | — | — |
| `GEO:CANDIDATES` (có, #16 Goong, gộp 18/12/2026) | human (người yêu cầu) | `backend/src/cuunan/service/center.py`, hàm `location_candidates` | `kind`, `requested_by`, `service`, `provider`, `sources`, `query_sha256` (băm truy vấn, không ghi truy vấn), `result_count`, `live_calls`, `cache_hits` | — | — |
| `RATIONALE_FALLBACK` (có, F11 US3) | system `triage-rationale` | `backend/src/cuunan/service/center.py`, hàm `enrich_rationale` | `reason`, `model_version`; không chứa văn bản do mô hình viết | — | — |
| `PLAN_EXPLANATION` (có, F14 T032) | system `dieu-dong-dien-giai` | `backend/src/cuunan/service/center.py`, hàm `_explain_by_model` | `plan_id`, `source`, `model_version`, `reason`, `explanation_hash`; chỉ ghi khi có hỏi mô hình, không chứa văn diễn giải | — | — |

Sáu dòng `AUTH:TU_CHOI`, `POLICY_QUEUE:*`, `REPORT:NHAP`, `REPORT:DUYET`, `REPORT:SITREP` ghi bổ sung ngày 11/12/2026 (F02 T051): mã đã ghi các tên này trước khi chúng vào mục 3. Kiểm thử hợp đồng danh mục `backend/tests/test_ledger_catalogue.py` (nhánh `feat/f01-regression-locks`, PR #91) liệt kê cùng tập tên và đỏ khi một lần phát lại S1 hay một lượt thao tác tay ghi ra tên không có ở mục 3 hay mục 3.4.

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
   `[TÊN]`, lỗi bất ngờ thì thay cả chuỗi bằng `[ĐÃ CHE]`, không bao giờ từ chối ghi. PR #61 (`f77f49d`, commit `f839944`)
   thêm che tọa độ gõ vào chữ tự do: cặp vĩ độ, kinh độ thập phân có ít nhất ba chữ số sau dấu (cả dấu phẩy kiểu Việt và
   liên kết bản đồ) và dạng độ-phút-giây thành `[TỌA ĐỘ]`, chạy trước bước che số điện thoại. Bộ che không bắt được tên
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
| `TEAM:SILENT` (có từ 24/12/2026, `service/team_contact.py`) | system `giam-sat-thoi-gian` | `alert_id`, `team_id`, `stage` (`chua_nhan` \| `dang_lam`), `minutes`, `last_heard_kind` (`nut_bam` \| `kenh_nhan_tin` \| `ban_truc_goi` \| null) | không ghi vị trí cuối của đội (quy tắc 2) |
| `TEAM:SILENT_CHECKED` (có từ 24/12/2026) | human (bàn trực) | `team_id`, `check_result` (`lien_lac_duoc` \| `khong_lien_lac_duoc`), `alert_ids`, `role` | `check_result` là mã liệt kê; không có chữ tự do |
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

Từ 24/12/2026 mã đã ghi tám loại, cho một bàn 113 mô phỏng trong tiến trình (F36 spec.md mục "Bản chạy 24/12/2026"): `INTEROP:HANDOFF_PROPOSED`,
`INTEROP:HANDOFF_APPROVED`, `INTEROP:DELIVERY_ATTEMPT`, `INTEROP:DELIVERY_FAILED`, `INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK`,
`INTEROP:HANDOFF_STATUS`, và loại mới `INTEROP:SIM_MODE` (human; `partner_id`, `mode`, `simulated`). Mọi bản ghi có `simulated: true`; hai loại mà bảng
trên ghi tác nhân `partner` tạm do hệ thống `interop` ghi, vì `ActorKind.PARTNER` chưa có.

`AUTH:TU_CHOI` với tác nhân `partner` là bản ghi của F26; F02 không đặt thêm loại nào cho nó, chỉ nhắc điều kiện
của quy tắc 9.

Chuỗi `interop` của sổ lời gọi (câu hỏi Q5 của F36): là chuỗi riêng, bản ghi theo cấu trúc của F36 chứ không phải
`DecisionLogEntry`, nhưng băm và điều kiện hợp lệ theo `contracts/ledger-canonical-form.md` mục 2 và mục 3. Đầu
chuỗi được neo vào nhật ký quyết định bằng `INTEROP:CALL_LOG_ANCHOR` lúc 00:00 mỗi ngày và mỗi lần xuất sổ; đối
chiếu neo theo mục 4 của hợp đồng đó.

#### F37 — Vòng học có quản trị (PR #51; data-model.md mục 7 của F37; việc T019 của F37; câu hỏi Q4)

Nhận ngày 11/12/2026 theo trả lời của chủ F02 trên #51 (Q4); mục 7 của F37 sửa cho khớp bảng này trước khi F37-T019
gộp. Cột "Tác nhân" của đề nghị ghi vai (`ky_su_ai`, `kiem_nhan`, `hoi_dong_mo_hinh`, `quan_tri`, `chi_huy`); ở đây
đó là `human` kèm `payload.role` (quy tắc 9). "`system` / `learning`" là `actor_kind = system` với mã cố định
`actor_id = vong-hoc`, cùng kiểu với `cong-tiep-nhan`, `hop-nhat`. Bản ghi do nút xã gửi lên giữ giờ trên nút ở
`payload.origin_at`; `at` là giờ máy chủ ghi (quy tắc 6). Nhãn từng dòng nằm ở kho nhãn của F37, là bản chiếu đọc từ nhật ký (R-04 của F37); nhật ký
chỉ có bản ghi theo lô, không có bản ghi cho từng nhãn.

Ở `MODEL:*`, `DRIFT:*`, `FAIRNESS:*`, khóa `release_id` trong `payload` là bản phát hành được nói tới. Trường
`release_id` của bản ghi (mục 3.5) là bản đã sinh ra một quyết định về tin, và để `None` ở các bản ghi này.

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `LABEL:BATCH_CLOSED` | system `vong-hoc` | `batch_id`, `label_count`, `sample_size`, `sample_seed` | — |
| `LABEL:BATCH_AUDITED` | human (`kiem_nhan`) | `batch_id`, `wrong_rate`, `status` | — |
| `LABEL:EXCLUDED` | system `vong-hoc` | `label_ids`, `reason` | `reason` là mã liệt kê (phản đối, yêu cầu xóa); không ghi ai phản đối |
| `DATASET:BUILT` | human (`ky_su_ai`) | `dataset_id`, `sha256`, `purpose`, `counts`, `excluded` | `counts`, `excluded` là số đếm theo loại |
| `DATASET:REFUSED` | human (`ky_su_ai`) | `reason` (`quet_thay_pii`, `chua_co_co_so_phap_ly`), số đếm | không ghi giá trị bộ quét tìm thấy, chỉ số tin và loại (R-06 của F37) |
| `TRAINING:RECORDED` | human (`ky_su_ai`) | `run_id`, `dataset_sha256`, `base_model.sha256`, `output.gguf_sha256` | — |
| `MODEL:CANDIDATE_REGISTERED` | human (`ky_su_ai`) | `release_id`, `sha256`, `components` (loại, tên, `sha256`) | — |
| `MODEL:CANDIDATE_REFUSED` | human (`ky_su_ai`) | `reason` (`giay_phep`, `sai_ma_bam`, `thieu_ho_so`) | — |
| `MODEL:GATE_RESULT` | human (`ky_su_ai`) | `gate_id`, `release_id`, `verdict`, các cặp bước và kết quả, `change_class` | — |
| `MODEL:SHADOW_STARTED`, `MODEL:SHADOW_ENDED` | human (`ky_su_ai`) | `shadow_id`, `release_id`, `status`, `message_count` | — |
| `MODEL:RELEASE_APPROVED`, `MODEL:RELEASE_REJECTED` | human (`hoi_dong_mo_hinh`) | `release_id`, `reason` | **khác đề nghị**: `approver_id` ra khỏi `payload`, vào trường `approver_id` (quy tắc 5); `reason` qua bộ che |
| `MODEL:ACTIVATED` | human (`hoi_dong_mo_hinh`) | `release_id`, `sha256`, `site`, `from_release_id` | **khác đề nghị**: bỏ `phase`; mỗi lần bật có đúng một bản ghi, ghi khi đã bật xong (hiến pháp VI); người bật vào `approver_id`; hành động `BAT_BAN_PHAT_HANH` qua POL-020, lần bị chặn chỉ có bản ghi `POLICY:*` |
| `MODEL:ROLLED_BACK` | human (`hoi_dong_mo_hinh` hoặc `chi_huy`) | `release_id`, `sha256`, `site`, `from_release_id`, `reason` | như dòng trên, hành động `QUAY_VE_BAN_PHAT_HANH`; `reason` qua bộ che |
| `MODEL:ACTIVATION_FAILED` | system `vong-hoc` | `release_id`, `site`, `error_code` | **mới so với đề nghị**: lần bật hay quay về không xong; `error_code` là mã liệt kê (quy tắc 8); bản đang chạy giữ nguyên |
| `MODEL:NODE_APPLIED` | system `vong-hoc` | `node_id`, `release_id`, `sha256`, `origin_at` | **mới so với đề nghị**: nút xã báo đã nạp bản phát hành; `origin_at` là giờ trên nút (quy tắc 6) |
| `MODEL:REVOKED` | human (`hoi_dong_mo_hinh`) | `release_id`, `reason` | `reason` qua bộ che |
| `DRIFT:ALERT` | system `vong-hoc` | `day`, `commune_code`, `metric`, `value`, `baseline` | — |
| `DRIFT:CONFIG_SET` | human (`quan_tri`) | `key`, `from`, `to` | **khác đề nghị**: `approved_by` thành trường `approver_id` (quy tắc 5) |
| `FAIRNESS:REPORT_BUILT` | system `vong-hoc` | `period`, `release_id`, `flags` | chỉ cờ theo cặp nhóm; số đếm từng ô nằm ở báo cáo của F37, không vào nhật ký |

#### F42 — Trợ lý đồng hành phía người dân (PR #52; data-model.md mục 7 của F42; việc T020 của F42; câu hỏi Q9)

Nhận ngày 11/12/2026 theo sáu điều kiện chủ F02 đặt trên #52 (Q9); mục 7 của F42 sửa cho khớp bảng này trước khi
F42-T020 gộp. Vai (`truc_xa`, `chi_huy`, `duyet_noi_dung`, `y_te`) là `human` kèm `payload.role`; "`system` /
`companion`" là `actor_kind = system` với mã cố định `actor_id = dong-hanh`, cùng kiểu với `cong-tiep-nhan`,
`hop-nhat`, `truyen-thong`. Câu trả lời cho người dân đi qua `GUI_TIN_DAN` có `template_id` thuộc danh mục đồng hành,
nên POL-002 và luật tin đồng hành POL-021 cùng áp dụng; lần bị chặn chỉ có bản ghi `POLICY:*`.
`DEVICE:*` thuộc GĐ3 và `RELAY:*` thuộc GĐ4 của F42 (R-01 của F42); ở danh mục này cả hai ghi chung là GĐ2+.

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `COMPANION:ANSWERED` | system `dong-hanh`; `model` khi `selected_by = mo_hinh` | `question_id`, `incident_id`, `template_id`, `version`, `selected_by` | **khác đề nghị**: khi mô hình chọn mẫu, `actor_kind = model` và bắt buộc `model_version` (validator 3 ở mục 1); `release_id` vào trường của bản ghi (mục 3.5), không lặp trong `payload`; không ghi câu hỏi hay câu trả lời |
| `COMPANION:LIFE_SIGN` | system `dong-hanh` | `question_id`, `incident_id`, `rules_hit` | `rules_hit` là mã luật tính mạng, không ghi đoạn chữ đã khớp |
| `COMPANION:QUEUED` | system `dong-hanh` | `question_id`, `item_id`, `reason` | `reason` là mã liệt kê; chữ tự do thì qua bộ che |
| `COMPANION:LLM_REJECTED` | system `dong-hanh` | `question_id`, `order`, `error` | `error` là mã lỗi của validator (quy tắc 8); không ghi đầu ra của mô hình, vì nó có thể chép lại câu hỏi |
| `COMPANION:OFFICER_ANSWERED` | human (`truc_xa`) | `item_id`, `template_id`, `version` | — |
| `COMPANION:CALLED_BACK` | human (`truc_xa`) | `item_id` | — |
| `COMPANION:TEMPLATE_APPROVED`, `COMPANION:TEMPLATE_REVOKED` | human (`duyet_noi_dung`, `y_te`) | `template_id`, `version`, `role`, `reason` | người duyệt tự ghi, nên là `actor_id` và `approver_id`; `COMPANION:TEMPLATE_APPROVED` vào tập của validator D5 khi F42 cài đặt; `reason` qua bộ che; câu chữ mẫu nằm ở danh mục mẫu, không vào nhật ký |
| `COMPANION:COMMUNE_SETTING` | human (`chi_huy`) | `commune_code`, `key`, `from`, `to`; với `key = health_station_phone` chỉ `commune_code`, `key`, `changed: true` | **khác đề nghị**: số điện thoại của trạm y tế không vào nhật ký, kể cả giá trị cũ và mới (quy tắc 2) |
| `COMPANION:GUIDE_PUBLISHED` | human (`duyet_noi_dung`) | `commune_code`, `version`, `sha256` | người duyệt vào `approver_id` |
| `RELATIVE:INVITED` | system `dong-hanh` | `subscription_id` | không ghi số của người thân hay số được mời; `relative_ref`, `invitee_ref` chỉ nằm ở kho của F42 |
| `RELATIVE:CONSENTED` | system `dong-hanh` | `subscription_id`, `household_id` | — |
| `RELATIVE:CONSENT_RECORDED` | human (`truc_xa`) | `subscription_id`, `household_id`, `reason` | **khác đề nghị**: `approved_by` thành trường `approver_id` (quy tắc 5); ở bản ghi này `approver_id` là `chi_huy` đã duyệt, khác `actor_id` của người ghi, nên bản ghi **không** vào tập D5 (D5 đòi hai giá trị bằng nhau); `reason` qua bộ che |
| `RELATIVE:REVOKED`, `RELATIVE:EXPIRED` | system `dong-hanh` | `subscription_ids`, `by` (`ho`, `nguoi_than`, `het_han`) | — |
| `RELATIVE:UPDATE_SENT` | system `dong-hanh` | `subscription_id`, `template_id` | — |
| `RELATIVE:LAST_SEEN` | system `dong-hanh` | `household_id`, `contact_method`, `has_battery` | ghi chú của người thân không vào nhật ký (quy tắc 2); giờ liên lạc cuối người thân khai, nếu cần, là khóa riêng (quy tắc 6) |
| `DEVICE:ENROLLED`, `DEVICE:DISABLED` | system `dong-hanh` | `device_id`, `consent_version` | `device_id` là mã ngẫu nhiên do máy chủ cấp (F42 data-model mục 2.6); không ghi khóa liên lạc của thiết bị |
| `DEVICE:SIGNAL` | system `dong-hanh` | `signal_id`, `device_id`, `episode_id`, `kind`, `effect` | `at` là giờ máy chủ nhận; giờ trên máy, nếu cần, là khóa riêng (quy tắc 6) |
| `RELAY:RECEIVED`, `RELAY:REJECTED` | system `dong-hanh` | `msg_id`, `carrier_id`, `hops`, `result` | `carrier_id` là `device_id` đã đăng ký hoặc mã máy của đội; máy chưa đăng ký thì ghi băm có khóa (quy tắc 3); nội dung phong bì không vào nhật ký |

#### F43 — Bản địa hóa cho ASEAN (PR #57; data-model.md mục 7 của F43; việc T017 của F43; câu hỏi Q5)

Nhận ngày 11/12/2026 theo trả lời của chủ F02 trên #57 (Q5); mục 7 của F43 sửa cho khớp bảng này trước khi F43-T017
gộp. Vai (`quan_tri_trien_khai`, `doi_tac_ban_dia`, `truc_xa`) là `human` kèm `payload.role`. Mỗi lần kích hoạt hay
quay về có đúng một bản ghi kết quả, không có `phase` (hiến pháp VI), như `MODEL:*` của F37. Trường `locale_pack` mà
F43 đề nghị cho mọi bản ghi được nhận ở mục 3.5.

| `action` | Tác nhân | `payload` | Ghi chú của chủ F02 |
|---|---|---|---|
| `LOCALE:ACTIVATION_PROPOSED` | human (`quan_tri_trien_khai`, người đề nghị) | `activation_id`, `pack_short_id`, `pack_sha256`, `mode`, `operation`, `reason` | **mới so với đề nghị**; `reason` qua bộ che |
| `LOCALE:ACTIVATION_REJECTED` | human (`quan_tri_trien_khai`, người duyệt) | `activation_id`, `reason` hoặc `blocking` | **mới so với đề nghị**; `blocking` là danh sách mã chặn, không câu; `reason` qua bộ che |
| `LOCALE:ACTIVATED` | human (`quan_tri_trien_khai`, người duyệt) | `activation_id`, `pack_short_id`, `pack_sha256`, `mode`, `proposed_by`, `partner_org`, `previous` | người duyệt là `actor_id` và `approver_id` (quy tắc 5), nên bản ghi vào tập D5 khi F43 cài đặt; `proposed_by` là mã tài khoản (quy tắc 4), khác `actor_id` (POL-022); `partner_org` là tên tổ chức, không tên người; **khác đề nghị**: bỏ `phase`; hành động `KICH_HOAT_GOI_VUNG` qua POL-022, lần bị chặn chỉ có bản ghi `POLICY:*` |
| `LOCALE:ACTIVATION_FAILED` | system | `activation_id`, `pack_sha256`, `error_code` | **mới so với đề nghị**: lần kích hoạt hay quay về không xong; `error_code` là mã liệt kê (quy tắc 8); gói đang chạy giữ nguyên |
| `LOCALE:ROLLED_BACK` | human (`quan_tri_trien_khai`) | `activation_id`, `from`, `to`, `mode`, `reason` | **khác đề nghị**: lý do đặt dưới khóa `reason` để qua bộ che (quy tắc 1) |
| `LOCALE:GATE_RESULT` | system | `pack_sha256`, `language`, `passed`, `failed_checks` | **mới so với đề nghị**; `failed_checks` là mã |
| `LOCALE:COMPONENT_APPROVED` | human (`doi_tac_ban_dia`) | `pack_code`, `component`, `sha256`, `organization`, `source` | người duyệt vào `approver_id`, ghi bằng mã tài khoản; `organization` là tên tổ chức; `source` ∈ {`ui`, `f16_import`} |
| `LOCALE:PARTNER_SIGNED` | human (`doi_tac_ban_dia`) | `activation_id`, `organization` | **mới so với đề nghị**; `organization` là tên tổ chức, không tên người |
| `LOCALE:APPROVAL_REVOKED` | human (`doi_tac_ban_dia`) | `approval_id`, `component`, `sha256`, `reason`, `fallback_sha256` hoặc `kept_life_keywords` | **khác đề nghị**: lý do dưới khóa `reason`, qua bộ che |
| `LOCALE:CONTACT_LANGUAGE` | system, hoặc human (`truc_xa`) | `ticket_code`, `language`, `source` | **khác đề nghị**: nhắc người dân bằng `ticket_code` (quy tắc 2), không ghi khóa liên lạc hay băm của nó. `phone_hash` của `PiiVault` là SHA-256 không khóa (`backend/src/cuunan/nlp/normalize.py`, hàm `phone_hash`), dò ngược được; ngôn ngữ của một khóa liên lạc có thể gợi ý dân tộc (R-09 của F43). Bảng `ContactLanguage` của F43 giữ khóa của kho F16, nằm ngoài nhật ký |
| `LOCALE:TEMPLATE_FALLBACK` | system | `template_id`, `wanted`, `used` | — |
| `LOCALE:PROMPT_MISSING` | system | `msg_id`, `language` | **khác đề nghị**: `message_id` đổi thành `msg_id` như `MSG:RECEIVED`, `EXTRACT`; `release_id` vào trường của bản ghi (mục 3.5), không trong `payload` |

Không nhận `DATA:TRANSFER_BLOCKED`: lần chặn của POL-023 đã có đúng một bản ghi `POLICY:CHAN` (I7 của F18), thêm một
bản ghi nữa là hai bản ghi cho một quyết định (CC-06). Đường dự phòng sang quy tắc đã nằm ở bản ghi `EXTRACT`
(`source = rules`, lý do ở `llm_error`); cần biết rơi về đâu thì F43 thêm khóa `fallback` vào bản ghi đó.

F18-T060 thêm `reason_code` vào `PolicyVerdict` (câu hỏi Q6 của F43), nên bản ghi `POLICY:*` mới mang thêm khóa
`reason_code` trong `payload.rules`, là mã chứ không phải câu. Khóa thêm trong `payload` không đổi dạng chuẩn hóa (mục 2).

### 3.3 Bản ghi đề nghị chưa nhận vào danh mục (chờ chủ F02 rà)

Các PR spec dưới đây đã ghi tên bản ghi sẽ dùng nhưng chủ F02 chưa rà từng dòng. Chúng **chưa** thuộc danh mục, nên
danh mục ở mục 3 và 3.2 chưa đủ cho GĐ0 và GĐ1. Khi rà, mỗi loại theo chín quy tắc của mục 3.2 và được ghi thành bảng
như mục 3.2; tính năng đề nghị tự ghi và tự kiểm thử bản ghi của mình. Danh sách lấy từ nhánh spec của từng PR ngày
10/12/2026.

| Tính năng | PR | Giai đoạn | Loại bản ghi đề nghị | Điều chủ F02 cần xem khi rà |
|---|---|---|---|---|
| F05 Tiếp nhận đa kênh | #23 | GĐ0 (`MSG:DUPLICATE`, F05-T012), GĐ1 | `MSG:DUPLICATE`, `MSG:TRUNCATED`, `MSG:FLAGGED_FLOOD`, `MSG:PROCESS_FAILED`, `MSG:ATTACHMENT_REJECTED`, `MSG:CHANNEL_ERROR` | Khóa chống trùng và khóa liên lạc ghi băm có khóa (quy tắc 3); không ghi văn bản bị cắt |
| F17 Báo cáo tình hình, CAP | #9 | GĐ0, GĐ1 | `REPORT:SITREP`, `REPORT:NHAP`, `REPORT:DUYET`, `REPORT:DA_DUYET`, `REPORT:DAU_VET_LECH`, `REPORT:CAP` | Mã đã gộp ghi `REPORT:XUAT_CAP` (mục 3), nên `REPORT:CAP` đổi theo; `audience` theo cách của F18 (`noi_bo` là nội bộ, giá trị khác là ra ngoài) |
| F16 Phản hồi người dân | #24 | GĐ1 | `CITIZEN:REPLY`, `OUTBOX:FAILED` | Không ghi nội dung tin hay số nhận (quy tắc 2, 3); lỗi gửi là mã lỗi (quy tắc 8) |
| F38 Hộ chưa lên tiếng | #25 | GĐ1 | `HOUSEHOLD:LINK`, `HOUSEHOLD:UNLINK`, `HOUSEHOLD:STATUS`, `HOUSEHOLD:CHECK_REQUESTED`, `HOUSEHOLD:EPISODE_CLOSED` | Hộ chỉ nhắc bằng mã nội bộ; không địa chỉ, không họ tên chủ hộ |
| F32 Điểm danh an toàn | #26 | GĐ1 | `CHECKIN:DRAFT`, `CHECKIN:APPROVED`, `CHECKIN:SENT`, `CHECKIN:REPLY`, `CHECKIN:CANCELLED`, `CHECKIN:CLOSED`, `CHECKIN:SIMULATOR` | Người duyệt đợt vào `approver_id` (quy tắc 5); câu trả lời của dân không vào nhật ký |
| F40 Sa bàn ngập 3D | #30 | GĐ1 | `SANDBOX:WATCH_CREATED`, `SANDBOX:WATCH_REPLACED`, `SANDBOX:WATCH_CLEARED`, `SANDBOX:WATCH_EXPIRED` | Vùng theo dõi ghi bằng mã ô hay mã xã, không tọa độ thô (quy tắc 2) |

Bản ghi của F37 (#51) có ở bảng này ngày 10/12; ngày 11/12 đã nhận vào mục 3.2 theo dạng chủ F02 sửa (mã `vong-hoc`,
bỏ `phase`, thêm `MODEL:ACTIVATION_FAILED`, `MODEL:NODE_APPLIED`), kèm trường `release_id` ở mục 3.5. F42 (#52) và F43
(#57) cũng nhận thẳng vào mục 3.2 theo dạng đã sửa; gói của ba PR sửa mục 7 cho khớp trước khi việc ghi bản ghi gộp.
Ba loại `MODE:*` của F19 (#10) vào thẳng mục 3 ngày 17/12 khi mã được gộp (#151).
Các loại trong bảng này chưa giữ tiền tố ở mục 3.4.

### 3.4 Sổ tiền tố đã giữ chỗ

Sổ này giữ tên hành động theo cùng cách với sổ mã luật của F18: chủ F02 ghi tiền tố vào đây trước khi tính năng dùng; mỗi
tiền tố thuộc đúng một tính năng; tiền tố đã giữ không cấp lại cho tính năng khác, kể cả khi PR đề nghị bị đóng.
Hành động ở mục 3 (GĐ0, GĐ1) là tên đầy đủ của F02 và không nằm trong sổ này. Kiểm thử hợp đồng của sổ là T051.

Cách khớp:

- `X:*` khớp mọi `action` bắt đầu bằng `X:`. Dấu hai chấm là một phần của tiền tố, nên `LABEL:*` không khớp
  một tên như `LABELS:X`, và `FIELD:*` không khớp `FIELD_EDIT` (F13, ghi ở `docs/tong-the/02-kien-truc.md` mục 6.1 của
  PR #22, chưa rà).
- `TEAM:SILENT*` chỉ giữ các `action` bắt đầu bằng `TEAM:SILENT`; phần còn lại của `TEAM:` chưa ai giữ.
- Tên không có dấu sao (`PIN:USED`, `ACCESS:CROSS_SCOPE_DENIED`) chỉ khớp đúng tên đó; phần còn lại của `PIN:`,
  `ACCESS:` chưa ai giữ.
- Không tiền tố nào được khớp một hành động của mục 3 hay chồng lên tiền tố của tính năng khác.

Cột "Dữ liệu cá nhân" nói bản ghi có thể chạm tới dữ liệu cá nhân ở đâu. Cột "Cách che" là điều kiện ở mục 3.2 để
phần đó không vào nhật ký thô; số quy tắc là số của chín quy tắc chung ở mục 3.2.

| Tiền tố | Tính năng chủ | GĐ | PR spec | Việc ghi bản ghi | Dữ liệu cá nhân | Cách che |
|---|---|---|---|---|---|---|
| `FIELD:*` | F29 | GĐ2+ | #34 | F29-T063 | Gián tiếp: người bấm (mã cán bộ ở `actor_id`); nguồn của `FIELD:SECURITY` có thể là số điện thoại | `reason` qua bộ che (quy tắc 1); nguồn ghi băm có khóa (quy tắc 3); giờ trên máy là khóa riêng (quy tắc 6) |
| `TEAM:SILENT*` | F29 | GĐ2+ | #34 | F29-T063 | Không: mã đội, số phút | Không ghi vị trí cuối của đội (quy tắc 2) |
| `CHANNEL:*` | F30 | GĐ2+ | #35 | F30-T074 | Có thể: nguồn của sự kiện bị từ chối là số hoặc mã người dùng của nền tảng | Băm nguồn có khóa (quy tắc 3); lỗi là mã (quy tắc 8); không khóa bí mật (quy tắc 7); `reason` qua bộ che |
| `ZBS:*` | F30 | GĐ2+ | #35 | F30-T074 | Không: mã mẫu, phiên bản | Lý do của nhà cung cấp dưới `reason`, qua bộ che; không ghi câu chữ mẫu |
| `PIN:USED` | F30 | GĐ2+ | #35 | F30-T074 | Không: `ticket_code` là mã nội bộ | Không tọa độ (quy tắc 2); vị trí ghim chỉ vào kho sự vụ |
| `VOICE:*` | F31 | GĐ2+ | #36 | F31-T078 | Không trong nhật ký: chỉ mã nội bộ (`session_id`, `ticket_code`, `incident_id`) | Không số gọi đến, lời người gọi hay bản chép lời (quy tắc 2) |
| `PROVINCE:*` | F33 | GĐ2+ | #37 | F33-T104 | Gián tiếp: mã cán bộ nhận ca; chữ tự do ở `reason`, `note` | `reason`, `note` qua bộ che; nội dung bàn giao chỉ ghi `content_hash` |
| `ACCESS:CROSS_SCOPE_DENIED` | F33 | GĐ2+ | #37 | F33-T104 | Có thể: mã của dữ liệu bị đọc | Băm có khóa (quy tắc 3) |
| `EDGE:*` | F34 | GĐ2+ | #38 | F34-T107 | Không: mã nút, mã xã, băm | Không ghi mã ghi danh (quy tắc 7); `reason` qua bộ che; chuỗi của nút là chuỗi riêng, neo bằng `EDGE:MERGED` |
| `DRILL:*` | F35 | GĐ2+ | #39 | F35-T123 | Gián tiếp: học viên | Bí danh, bảng bí danh ngoài nhật ký (quy tắc 4); không nội dung tin; chỉ ở chuỗi của phòng diễn tập |
| `INTEROP:*` | F36 | GĐ2+ | #44 | F36-T137 | Có thể: `partner_ref`; số liên lạc trong thẻ chuyển giao | Chỉ tên trường và cờ `includes_contact`, không giá trị; `partner_ref` có thể chứa số thì băm có khóa (quy tắc 3); `note_code` là mã |
| `LABEL:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: mã nhãn, mã lô, số đếm | Nhãn từng dòng ở kho nhãn của F37, không vào nhật ký |
| `DATASET:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: mã tập, băm, số đếm | Bộ quét chỉ báo số tin và loại, không giá trị |
| `TRAINING:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: băm tệp | — |
| `MODEL:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: mã bản phát hành, băm | `reason` qua bộ che; người duyệt vào `approver_id` |
| `DRIFT:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: số đo theo mã xã | Người duyệt vào `approver_id` |
| `FAIRNESS:*` | F37 | GĐ2+ | #51 | F37-T019 | Không: cờ theo cặp nhóm | Số đếm từng ô ở báo cáo, không vào nhật ký |
| `COMPANION:*` | F42 | GĐ2+ | #52 | F42-T020 | Không trong nhật ký: chỉ mã câu hỏi, mã mẫu | Không câu hỏi, câu trả lời hay đầu ra của mô hình; `error` là mã (quy tắc 8); `reason` qua bộ che |
| `RELATIVE:*` | F42 | GĐ2+ | #52 | F42-T020 | Gián tiếp: quan hệ giữa một người thân và một hộ (`subscription_id`, `household_id`) | Không số của người thân hay của hộ; không ghi chú của người thân; `reason` qua bộ che |
| `DEVICE:*` | F42 | GĐ2+ (GĐ3 của F42) | #52 | F42-T020 | Gián tiếp: `device_id` gắn với một hộ ở kho của F42 | `device_id` là mã ngẫu nhiên do máy chủ cấp; không khóa liên lạc |
| `RELAY:*` | F42 | GĐ2+ (GĐ4 của F42) | #52 | F42-T020 | Gián tiếp: `carrier_id` có thể là máy của người dân khác | Máy chưa đăng ký thì băm có khóa (quy tắc 3); nội dung phong bì không vào nhật ký |
| `LOCALE:*` | F43 | GĐ2+ | #57 | F43-T017 | Gián tiếp ở `LOCALE:CONTACT_LANGUAGE`: ngôn ngữ gắn với một phiếu có thể gợi ý dân tộc | Chỉ `ticket_code`, không khóa liên lạc hay băm của nó (quy tắc 2); `reason` qua bộ che; không câu chữ mẫu hay lời nhắc |

Bảng loại bản ghi ở `docs/tong-the/02-kien-truc.md` mục 6.1 (PR #22) chép từ danh mục này; F42-T020 và F43-T017
cũng ghi vào đó. Khi hai nơi lệch nhau, mục 3, 3.2 và 3.4 của tệp này là nguồn.

### 3.5 Trường mới của `DecisionLogEntry` (GĐ2+)

| Trường | Tính năng đề nghị | Giá trị | Dữ liệu cá nhân | Quyết định của chủ F02 |
|---|---|---|---|---|
| `release_id` | F37 (#51, câu hỏi Q1 và Q4; việc T017, T019 của F37) | Mã `ModelRelease.release_id` mà bước xử lý tin đã dùng (`EXTRACT`, `MERGE`, `TRIAGE`, `COMPANION:ANSWERED`, `LOCALE:PROMPT_MISSING`…); `None` khi chạy bản khởi đầu và ở bản ghi không do bước đó sinh | Không | Nhận làm trường riêng như `approver_id`: kho thí điểm có cột, phép kiểm toán và việc tính p95 theo bản của F37 (F37-T081) đọc thẳng, không phải đoán khóa trong `payload` |
| `locale_pack` | F43 (#57, câu hỏi Q5; việc T016 của F43) | `short_id` của gói vùng đang chạy, dạng `<mã nước>@<phiên bản>#<8 ký tự hex>`, ví dụ `VN@1#3fa9c2d1` (F43 data-model mục 2.1) | Không | Nhận làm trường riêng. **Khác đề nghị**: không dùng chỗ tạm `payload["locale_pack"]`; trường vào mã trước F43-T016 (T053), để nhật ký không giữ mãi hai cách ghi cho cùng một giá trị |

Quy tắc cho cả hai trường:

1. Bỏ khỏi dạng chuẩn hóa khi `None`, như ba khóa của D2 (mục 2). `contracts/ledger-canonical-form.md` mục 2 bước 3
   thêm hai khóa này; theo mục 6 của hợp đồng đó, đây không phải phiên bản mới của dạng chuẩn hóa, `canonical_version`
   vẫn là `1`.
2. Tệp lưu và tệp xuất không có khóa khi giá trị là `None`. Nhờ vậy bộ kiểm chứng viết theo danh sách ba khóa cũ vẫn
   kiểm đúng tệp mới: bản ghi không có giá trị thì không có khóa, bản ghi có giá trị thì mọi bộ kiểm chứng đều băm
   khóa đó.
3. Giá trị khác rỗng khi có; `locale_pack` khớp dạng `short_id` ở trên. `DecisionLedger.append()` nhận hai giá trị
   như `model_version`. Với `locale_pack`, F43-T016 có thể đưa vào `DecisionLedger` một hàm trả mã gói đang chạy, như
   đồng hồ ở D8; bản ghi trong lúc xử lý một tin dùng ảnh gói của tin đó (R-03 của F43).
4. Kiểm thử băm cố định của T003 giữ nguyên. T052 thêm ca bản ghi có từng trường và chuỗi trộn bản ghi cũ và mới.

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
| Thêm cột `entry_json text NOT NULL`: chính bản ghi đã băm (bổ sung 11/12/2026 khi làm T043) | Cột `at` kiểu `timestamptz` đọc lại theo múi giờ của phiên, nên dựng lại từ các cột không ra đúng chuỗi đã băm. Như kho SQLite (mục 4), `entry_json` là nguồn để kiểm chứng, các cột khác chỉ để truy vấn, và cột lệch với `entry_json` là `column_mismatch` |
| `REVOKE ALL ON FUNCTION audit_log_chain() FROM PUBLIC`; hàm `audit_log_append_only` cũng có `search_path` cố định (bổ sung khi làm T042) | Hàm trigger chỉ do trigger gọi |

Đã chạy (11/12/2026, nhánh `feat/f01-regression-locks`, PR #91): ảnh dựng từ `infra/db/Dockerfile` (PostgreSQL 17.12, PostGIS 3.7.0, pgvector 1.0.0), nạp lược đồ không lỗi; `test_pilot_audit_log.py`, `test_ledger_store.py` (tham số hóa cả hai kho), `test_ledger.py`, `test_schema_sql.py` đạt 73/73 trên Modal và trong job CI `pilot-db`. Đối chứng: giữ `SELECT … FOR UPDATE` mà chỉ thêm vai trò đăng nhập thì tài khoản ứng dụng nhận `permission denied for table audit_log`, đúng chẩn đoán D11.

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
