# Mô hình dữ liệu (Phase 1): F18 — Lá chắn chính sách dạng mã

**Ngày**: 2026-12-10 · **Đối chiếu mã**: commit `f79e2cc` · **Plan**: [plan.md](./plan.md)

F18 không thêm thực thể lưu trữ ở GĐ0. Các hợp đồng dưới đây đã có trong
`backend/src/cuunan/domain/models.py` và `backend/src/cuunan/policy/engine.py`; phần ghi "(mới)" là thay đổi
của F18.

## 1. `ProposedAction` (đầu vào của cổng)

| Trường | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `action` | Literal | một trong `GUI_TIN_DAN`, `GIAO_NHIEM_VU`, `DOI_MUC_UU_TIEN`, `XUAT_BAO_CAO`, `GOI_LLM_DAM_MAY`, `DAT_TRANG_THAI` | Nhánh feat/goong-geo thêm `GOI_DICH_VU_BAN_DO` (đang làm) |
| `actor_kind` | `ActorKind` | `human`, `system`, `model` | |
| `actor_id` | str | không rỗng | Mã cán bộ hoặc mã bước (`truyen-thong`, `triage`…) |
| `actor_role` | `Role` hoặc rỗng | bắt buộc khi `actor_kind == human` trong luật cần vai trò | `truc_xa`, `chi_huy`, `doi_truong`, `quan_tri` |
| `incident_id` | str hoặc rỗng | | Dùng để nạp ngữ cảnh từ kho (GĐ1) |
| `payload` | dict | cấm trường lạ ở cấp mô hình (`Strict`); GĐ1 đòi khóa bắt buộc theo bảng 1.1 | Không bao giờ ghi nguyên văn vào nhật ký |

### 1.1. Khóa ngữ cảnh theo loại hành động

"Bắt buộc (GĐ1)" là khóa mà validator mới (T034) đòi; thiếu thì `ValidationError` khi tạo hành động
(AC-F18-11). "Nạp từ kho (GĐ1)" là khóa bộ nạp ngữ cảnh ghi đè (T036, AC-F18-14).

| `action` | Khóa | Bắt buộc (GĐ1) | Nạp từ kho (GĐ1) | Luật đọc |
|---|---|---|---|---|
| `GUI_TIN_DAN` | `template_id`, `body_vi`, `automated` | có | — | POL-002 |
| `GUI_TIN_DAN` | `slots` (mới, GĐ0), `incident_state` (mới, GĐ0) | có | `incident_state` | POL-009 |
| `GIAO_NHIEM_VU` | `plan_status`, `approver_id`, `plan_id` (mới, GĐ1) | có | `plan_status` (xem 1.2) | POL-004 |
| `DOI_MUC_UU_TIEN` | `from`, `to`, `reason` | `from`, `to` | `from` | POL-001 |
| `DAT_TRANG_THAI` | `to`, `rule_hits` | `to` | `rule_hits` | POL-005 |
| `DAT_TRANG_THAI` | `has_successful_callback` (mới, GĐ0) | khi `to == CONFIRMED` | có | POL-008 |
| `XUAT_BAO_CAO` | `audience` (giá trị mở: `noi_bo` là bản nội bộ, mọi giá trị khác là ra ngoài, ví dụ `cap_tren` của điểm xuất CAP, `ben_ngoai` của điểm xuất nhật ký F02), `format` | `audience` | — | POL-006 |
| `GOI_LLM_DAM_MAY` | `text` | có | — | POL-003 |
| `GIAO_NHIEM_VU` với `stage == "de_xuat"` (mới, GĐ1) | `verified` | có | có | POL-010 |
| `DOI_MUC_UU_TIEN`, `DAT_TRANG_THAI` sang `REJECTED` (GĐ2+) | `takeover_id` | — | có: tiếp quản còn hiệu lực của xã của sự vụ; khóa do bên gọi gửi bị ghi đè | POL-001, POL-005 |
| `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` (mới, GĐ2+) | bên gọi: `release_id`, `site`, `reason`; bộ nạp: `gate_verdict`, `gate_baseline_is_active`, `change_class`, `shadow_status`, `approvals_excluding_proposer`, `model_card_ok` (khi bật), `target_ever_approved`, `target_revoked` (khi quay về), `run_mode` (cả hai) | ba khóa bên gọi | mọi khóa bộ nạp, đọc kho F37 qua hàm chỉ đọc của F37-T094 | POL-020 |
| `GUI_TIN_DAN` có `template_id` thuộc danh mục đồng hành của F42 (GĐ2+) | bên gọi, khi có: `in_reply_to`, `subscription_id`, `relative_request_id`, `version`; bộ nạp: `companion_kind`, `template_usable`, `reply_basis` | khóa của POL-002, POL-009 như mọi `GUI_TIN_DAN` | `companion_kind`, `template_usable`, `reply_basis` (bộ nạp đọc đồng hồ chung để xét cửa sổ trả lời; luật không đọc) | POL-021 |
| `KICH_HOAT_GOI_VUNG` (mới, GĐ2+) | bên gọi: `operation` (`activate`, `rollback`), `activation_id`, `pack_sha256`, `mode`, `reason`; bộ nạp: `proposed_by`, `life_net_narrower`, `life_gate_current`, `rollback_target_valid`, `blocking_codes` | khóa bên gọi | mọi khóa bộ nạp, qua hàm chỉ đọc của F43-T082; màn duyệt của F43 dùng cùng hàm để hiện danh sách mã chặn | POL-022 |
| `GOI_LLM_DAM_MAY` khi có gói vùng (GĐ2+) | bộ nạp: `processor_id`, `region`, `cross_border`, `pack_country` | `text` như trên | mọi khóa bộ nạp, từ gói đang chạy và cấu hình thật của máy khách (nhà cung cấp, máy chủ đích, nhãn `cloud` của mô hình); không từ biến vùng do bên gọi khai | POL-023 |

Khóa bộ nạp của các dòng GĐ2+ luôn ghi đè giá trị bên gọi gửi (FR-016); bộ nạp không đặt được một khóa thì để
trống, và luật không bao giờ trả `CHO_PHEP` khi thiếu khóa (FR-014). Với hành động có dữ liệu kèm đóng (F01 data-model.md
mục 1.8: `GUI_DOI_TAC`, `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`, `KICH_HOAT_GOI_VUNG`), validator của F01 đòi đủ khóa
bên gọi, cho phép khóa bộ nạp có tên ở bảng này và từ chối mọi khóa khác. Nếu Vai A chốt câu 6 trong nhận xét PR #51
(quay về trên máy chủ dùng chung), POL-020 thêm khóa bộ nạp `server_commune_count`.

Đề nghị điều động (POL-010) dùng `action == "GIAO_NHIEM_VU"` với `payload["stage"] == "de_xuat"` để không thêm
giá trị Literal; POL-004 bỏ qua hành động có `stage == "de_xuat"` (người chỉ huy chưa duyệt ở bước này). Chi
tiết ở contracts/rule-module.md.

### 1.2. Nạp `plan_status` từ kho cho giao nhiệm vụ

Ở thời điểm người chỉ huy bấm duyệt, phương án trong kho vẫn là `DE_XUAT` (chính lần duyệt này đổi nó). Vì
vậy bộ nạp không chép nguyên trạng thái kho, mà đặt `plan_status = "DA_DUYET"` chỉ khi đủ ba điều kiện lấy
từ kho: phương án `plan_id` tồn tại và đang chờ duyệt, sự vụ `incident_id` nằm trong phương án đó ở trạng
thái `PROPOSED`, và `approver_id` trùng người đang thao tác. Thiếu một điều kiện thì `plan_status` là trạng
thái thật trong kho (hoặc "KHONG_CO"), và POL-004 trả CHAN (AC-F18-14).

## 2. `PolicyVerdict` (kết luận của một luật)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `rule_id` | str | dạng "POL-" kèm ba chữ số; khớp hằng `RULE_ID` của mô-đun luật |
| `verdict` | `Verdict` | `CHO_PHEP`, `HOI_NGUOI`, `CHAN` |
| `reason_vi` | str | không rỗng, tiếng Việt có dấu, câu cố định của luật, không chứa dữ liệu người dân |
| `reason_code` (từ `policy-2026.12.22.2`) | str hoặc `None` | khớp `^[A-Z][A-Z0-9_]{2,63}$`, ví dụ `DATA_CROSS_BORDER_DENIED`; cố định theo nhánh kết luận của luật; mỗi mã chỉ thuộc một luật; không chứa dữ liệu người dân |

`reason_code` là thay đổi hợp đồng GĐ2+ do F43 xin (PR #57, research R-13, câu hỏi Q6; data-model.md mục 3 của F43):
giao diện dịch lý do theo ngôn ngữ bằng mã này, còn `reason_vi` giữ nguyên và vẫn là câu ghi vào nhật ký cho cơ quan
Việt Nam. F18 làm trọn phần hợp đồng ở T060, trước F43-T082: thêm trường (mặc định `None` để bản ghi cũ vẫn đọc được) và
gán mã cho mọi luật đang có trong `RULES` (POL-001 đến POL-006, POL-011, cộng luật nào đã gộp lúc làm). Từ đó luật mới
trả mã ngay khi viết: POL-020 (F37-T094), POL-021 (F42-T025), POL-022 (F43-T082), POL-023 (F43-T102). F43-T060 chỉ còn
phần giao diện, hiện lý do theo khóa `policy.<reason_code>`. Trường không mang danh sách: danh sách mã chặn của POL-022
nằm ở dữ liệu của F43 (spec.md mục "Sổ mã luật"). `payload.rules` của bản ghi `POLICY:*` (mục 4) mang thêm khóa này ở
bản ghi mới; bản ghi cũ giữ nguyên nội dung đã băm nên chuỗi cũ vẫn kiểm được. Thêm trường không đổi kết quả của luật
nào nhưng sửa mã các luật, nên nâng `POLICY_VERSION` một lần (FR-019). Trong lúc chờ, giao diện hiện `reason_vi` kèm
mã luật. Việc của F18: T060.

Cập nhật 23/12/2026 (Claude, Minh chưa rà): T060 đã làm. 14 luật đang chạy trả 60 mã, cổng có thêm hai mã `POLICY_RULE_ERROR` và `POLICY_CONTEXT_UNAVAILABLE` cho lần chặn khi lỗi. Bảng mã ở `docs/POLICY.md` mục "Mã lý do".

## 3. `PolicyDecision` (kết quả của cổng)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `verdict` | `Verdict` | `max` theo thứ hạng CHAN (2) > HOI_NGUOI (1) > CHO_PHEP (0); không luật nào áp dụng → CHO_PHEP |
| `verdicts` | tuple các `PolicyVerdict` | mọi luật trả khác `None` |
| `allowed` | bool | `verdict == CHO_PHEP` |
| `reasons_vi` | list str | "mã luật: lý do" của các luật có kết quả bằng kết quả cuối |

Luật ném ngoại lệ (mới, GĐ1): cổng bắt, thêm `PolicyVerdict(rule_id=<mã luật>, verdict=CHAN, reason_vi="Luật
gặp lỗi khi chạy, chặn để an toàn")` và vẫn ghi nhật ký (AC-F18-11).

## 4. Bản ghi nhật ký của cổng

Mỗi kết quả khác CHO_PHEP sinh đúng một `DecisionLogEntry`:

| Trường | Giá trị |
|---|---|
| `actor_kind`, `actor_id` | `system`, `policy-guardian` |
| `action` | `POLICY:CHAN` hoặc `POLICY:HOI_NGUOI` |
| `incident_id` | lấy từ hành động |
| `at` | đồng hồ chung của nhật ký, tức đồng hồ của `CommandCenter` (mới, GĐ0, T029 của F02; F18 kiểm ở T013, T018), không phải giờ máy |
| `payload.policy_version` | `POLICY_VERSION` đang chạy |
| `payload.requested` | loại hành động |
| `payload.by` | "tác nhân:mã" |
| `payload.rules` | danh sách `PolicyVerdict` khác CHO_PHEP |

`DecisionLogEntry.ruleset_version` là phiên bản bộ quy tắc xếp mức (`cuunan.RULESET_VERSION`), không phải
phiên bản bộ luật chính sách; vì vậy phiên bản bộ luật nằm trong payload.

Hành động được phép và đã thực hiện (mới, GĐ1, T037): bản ghi sẵn có của hành động (`OUTBOX`,
`PLAN:DA_DUYET`, `PRIORITY_OVERRIDE`, `STATE`, `REPORT:XUAT_CAP`) thêm khóa
`payload.policy = {"version": …, "rules": ["POL-002", …]}`. Không thêm bản ghi mới (I7).

## 5. Luật mới

| Mã | Giai đoạn | Áp dụng khi | CHO_PHEP | HOI_NGUOI | CHAN |
|---|---|---|---|---|---|
| POL-008 | GĐ0 | `DAT_TRANG_THAI` và `to == CONFIRMED` | `has_successful_callback` đúng | — | `has_successful_callback` sai hoặc thiếu |
| POL-009 | GĐ0 | `GUI_TIN_DAN` và `eta` có trong `slots` | `incident_state == EN_ROUTE` | — | trạng thái khác `EN_ROUTE` hoặc thiếu |
| POL-010 | GĐ1 | đề nghị điều động một sự vụ | `verified` đúng (đã có điểm tin cậy và sổ bằng chứng, kể cả "chưa xác minh") | — | `verified` sai hoặc thiếu |

Luật sửa ở GĐ0:

| Mã | Thay đổi |
|---|---|
| POL-001 | CHO_PHEP chỉ khi `actor_kind == human`, `actor_role` thuộc {`truc_xa`, `chi_huy`} và có `reason`; vai trò khác → CHAN |
| POL-005 | CHO_PHEP bác bỏ chỉ khi `actor_role` thuộc {`truc_xa`, `chi_huy`}; vai trò khác → CHAN |
| POL-006 | thêm CHAN khi `actor_kind == model` và `audience != noi_bo`, khớp cách `pol_006_report_release.py` đang xếp mọi giá trị khác `noi_bo` vào loại ra ngoài; điểm xuất CAP gửi `cap_tren` (756a361) nên so bằng `ben_ngoai` sẽ để lọt |

Luật sửa ở GĐ2+ (User Story 7, nâng phiên bản bộ luật một lần):

| Mã | Thay đổi |
|---|---|
| POL-004 | `chi_huy_tinh` được như `chi_huy` (cùng điều kiện `plan_status` và `approver_id`); vai khác vẫn CHAN; F33-T051 sửa, F18 duyệt (T059) |
| POL-001, POL-005 | Thêm CHO_PHEP cho `truc_tinh`, `chi_huy_tinh` khi `takeover_id` (do bộ nạp đặt từ kho) khác rỗng; lý do CHAN nêu cả điều kiện tiếp quản; F18 sửa (T058) |

## 6. Hàng chờ hỏi người (mới, GĐ1)

`PendingPolicyAction` (mới) trong kho bộ nhớ, khóa theo `action_id`:

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `action_id` | str | băm của (loại hành động, `incident_id`, `template_id` hoặc `format`, mã người yêu cầu, mã phiếu của người nhận nếu là tin gửi dân): khóa chống lặp |
| `action` | `ProposedAction` | hành động gốc |
| `rules` | list `PolicyVerdict` | các kết luận HOI_NGUOI |
| `requested_at` | datetime | đồng hồ hệ thống |
| `expires_at` | datetime hoặc `null` | `requested_at` cộng 30 phút với `GUI_TIN_DAN`, 2 giờ với `XUAT_BAO_CAO`; loại khác nhận hạn ngắn nhất (`PENDING_TTL`, T056); `null` ở mục lưu trước 23/12/2026, khi đó hạn tính lại từ `requested_at` |
| `status` | `CHO`, `DA_DUYET`, `TU_CHOI`, `HET_HAN` | |
| `decided_by`, `decided_at`, `note` | | chỉ `chi_huy`; ghi nhật ký `POLICY_QUEUE:DA_DUYET` hoặc `POLICY_QUEUE:TU_CHOI`. Mục hết hạn có `decided_at` là lúc hệ thống ghi nhận hết hạn, `decided_by` để `null` |

Vòng đời: `CHO → DA_DUYET` (hành động được thực hiện ngay, đúng một lần), `CHO → TU_CHOI` (hủy) hoặc
`CHO → HET_HAN` (tới `expires_at` mà chưa ai quyết). Không có chuyển ngược. Thời hạn do Vai A chốt ngày 23/12/2026 (T056).
Hạn được xét khi hàng được đọc, khi có quyết định và khi nhận yêu cầu mới; mỗi mục hết hạn có đúng một bản ghi
`POLICY_QUEUE:HET_HAN` (`action_id`, `requested`, `by`, `expires_at`) và một sự kiện `policy.decided` với `status = HET_HAN`.
Yêu cầu mới cho đúng việc đó mở mục mới (`action_id` thêm hậu tố `-2`, `-3`…).
