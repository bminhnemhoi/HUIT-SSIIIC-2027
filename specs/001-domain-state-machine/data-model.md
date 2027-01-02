# Mô hình dữ liệu (Phase 1): F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Nghiên cứu**: [research.md](./research.md)

Tệp chính: `backend/src/cuunan/domain/enums.py`, `backend/src/cuunan/domain/models.py`,
`backend/src/cuunan/domain/state_machine.py`, `backend/src/cuunan/config.py`. "(mới)" là phần chưa có trong mã
ở commit `f79e2cc`.

## 1. Giá trị và thực thể mới hoặc thay đổi

### 1.1 `OperatingArea` (mới, GĐ0; có từ PR #46, `backend/src/cuunan/geo/area.py`)

Theo D7, chỉ có một định nghĩa vùng: giá trị bất biến `@dataclass(frozen=True, slots=True)` ở `geo/area.py`, dựng từ dữ
liệu có sẵn của gói `vietnamadminunits` (MIT), không thêm phụ thuộc. Thiết kế cũ của mục này (khung tọa độ cấu hình
`operating_bbox`, biên đệm `operating_buffer_km` 10 km, kiểm qua ngữ cảnh kiểm tra của Pydantic) bị thay.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `boxes` | `tuple[Box, ...]`, `Box = (lat_min, lon_min, lat_max, lon_max)` | khung bao của từng huyện cũ hợp thành tỉnh mới đã cấu hình (Đắk Lắk mới = Đắk Lắk cũ + Phú Yên cũ); rỗng khi chưa cấu hình tỉnh |
| `commune_radius_m` | `Mapping[str, float]` | theo mã xã mới: bán kính hình tròn cùng diện tích với xã |
| `fallback_radius_m` | `float` | dùng khi không biết xã; 7.000 m, xấp xỉ trung vị của Đắk Lắk mới |

Phương thức: `contains(lat, lon) -> bool | None` (`None` khi không có dữ liệu vùng: không kết luận "ngoài vùng");
`radius_of(ward_code) -> float`. Hàm `operating_area(provinces)` dựng giá trị và giữ trong bộ đệm; `AdminResolver.area`
mang giá trị cho bước định vị và bộ điều phối. Không có biên đệm: hợp các khung bao huyện đã rộng hơn ranh giới thật, nên
phép thử chỉ sai về phía "trong địa bàn" (có đoạn biên tới khoảng 20 km).

Từ 23/12/2026 (F08 T027), khi có lớp ranh giới xã thì `contains` theo ranh giới: điểm trong xã của tỉnh là trong địa bàn, điểm
trong xã của tỉnh bên là ngoài; khung bao chỉ còn dùng cho mặt biển và khi thiếu tệp ranh giới. Trường mới `communes`; bán
kính xã tính từ diện tích của ranh giới (`specs/008-admin-unit-location/data-model.md` mục 8).

### 1.2 `Settings` (thay đổi, GĐ0)

| Trường | Mặc định | Ghi chú |
|---|---|---|
| `operating_provinces` (có sẵn) | `["Đắk Lắk"]` | tên tỉnh mới; nguồn duy nhất để dựng `OperatingArea` (D7) |
| `p1_escalation_minutes` | `30` | T của I4; giữ ở GĐ0 (research.md R-07) |
| `team_accept_minutes` | `10` | [Mục tiêu] đội chưa bấm "Nhận" sau chừng này phút từ lúc giao thì báo bàn trực (24/12/2026) |
| `team_silence_minutes` | `30` | [Mục tiêu] đội đã bấm "Nhận" mà chừng này phút không có tin thì báo bàn trực (24/12/2026) |
| `stale_after_hours` | `6.0` | X của I5 |

Không thêm `operating_bbox`, `operating_buffer_km` (bỏ theo D7).

### 1.3 `Location` và `ExtractedRequest` (thay đổi, GĐ0; có từ PR #46)

- `Location` thêm `uncertainty_m: float | None` (≥ 0, bán kính bất định) và `in_area: bool | None` (kết quả kiểm vùng).
  Validator: chưa có tọa độ thì cả hai phải trống. `in_area = False` vẫn là hợp đồng hợp lệ: tọa độ được giữ để người
  trực xác minh (hợp đồng C2 với bàn trực), nhưng `usable` sai nên vị trí không dùng được để điều đội.
- Tọa độ ngoài lãnh thổ Việt Nam vẫn bị từ chối như trước, thông điệp "hỏi lại người dân, không tự đoán".
- `Location` thêm `doubt_vi: str | None` (≤ 300 ký tự, 23/12/2026, F08 FR-020): câu báo người trực khi vị trí còn điều chưa
  chắc. Không có thì mọi việc như trước. **Chờ chủ F01 (Vai A) duyệt.**
- `ExtractedRequest`: vị trí `khong_ro` hoặc `in_area = False` thì thêm `location` vào `missing_fields`, nên sự vụ vào
  `NEED_INFO` và người dân nhận mẫu `HOI_VI_TRI`.
- Nơi đặt `in_area`: bước định vị (`geo/locate.py`, từ `AdminResolver.area`) và thao tác ghim của người trực
  (`CommandCenter.set_location()` từ chối ghim ngoài vùng trước khi đổi gì).

### 1.4 `Incident` (thay đổi)

| Thay đổi | Giai đoạn | Chi tiết |
|---|---|---|
| `state` mặc định `RECEIVED` | GĐ0 | `models.py:200`; `new_incident()` bỏ `state=CLUSTERED` (`fusion/dedup.py:236`) |
| khóa gán `state` lúc chạy | GĐ1 | `__setattr__` từ chối khóa `state` khi cờ nội bộ của `transition()` chưa bật; thông điệp "AG5: chỉ hàm chuyển trung tâm được đổi trạng thái" |
| kiểm tra ngữ nghĩa | GĐ1 | `last_update_at ≥ first_reported_at`; `assigned_team_id` có giá trị khi và chỉ khi trạng thái thuộc `{ASSIGNED, EN_ROUTE, BLOCKED}` hoặc đã từng giao (kiểm ở `transition()` thay vì validator, vì dữ liệu nạp lại từ kho có thể ở trạng thái trung gian) |

### 1.5 `TriageDecision` (không đổi trường)

`keep_p1_floor()` (mới, GĐ1, T022; hành vi đã có ở GĐ0 qua `_hold_p1` của tầng dịch vụ, mục 2.4) trả bản sao hợp lệ
của quyết định cũ; mọi bản sao đi qua `model_copy(update=...)` rồi `model_validate(...)` lại để không lách validator
(Pydantic không kiểm khi `model_copy`).

### 1.6 `RawMessage` và `ReportedLocation` (thay đổi, GĐ1; F05, PR #23)

| Thay đổi | Chi tiết |
|---|---|
| `text` | `Field(min_length=1, max_length=10_000)` (trước là 4.000, `models.py:66`). Phần đưa vào trích xuất vẫn do F05 cắt (F05-T022, bản ghi `MSG:TRUNCATED`) |
| `reported_location: ReportedLocation \| None = None` | tin cũ và kịch bản S1 không có trường này vẫn nạp được |
| `ReportedLocation` (mới, `Strict`) | `lat: float` trong [-90, 90]; `lon: float` trong [-180, 180]; `accuracy_m: float \| None`, lớn hơn 0 khi có; `source: Literal["pin", "device"]`. Định nghĩa theo F05 data-model.md mục 2.3; đặt trong `domain/models.py` để lõi miền không phụ thuộc gói tiếp nhận; F05-T029 dùng lại lớp này |
| Lược đồ lưu trữ | bảng `report` của `infra/db/schema.sql` thêm cột `reported_location jsonb` |

Vị trí tự gửi không phải `Location`: bước định vị (F08) dựng `Location` từ nó, đặt `uncertainty_m` theo `accuracy_m`
và kiểm vùng hoạt động như mọi tọa độ khác (mục 1.3).

### 1.7 Sổ đăng ký thay đổi từ vựng và hợp đồng do spec khác đề nghị (GĐ1, GĐ2+)

Một bảng cho mọi giá trị enum, loại hành động, trường và quy tắc của lõi miền mà spec khác cần F01 thêm hay đổi. Cột
"Việc làm mã" là việc của spec đề nghị; cột "Việc F01" là việc F01 viết kiểm thử hợp đồng trước và duyệt. Ràng buộc
đi kèm một số dòng ở mục 1.8.

| Giá trị hoặc thay đổi | Nơi | GĐ | Spec đề nghị | Việc làm mã | Việc F01, kiểm thử hợp đồng |
|---|---|---|---|---|---|
| `DOI_CHE_DO` | `ProposedAction.action` | GĐ1 | F19 (PR #10), luật POL-013 | F19-T012 | T052, T054; `test_proposed_action_accepts_mode_change` |
| `Channel.RA_SOAT = "ra_soat"` | `enums.py`, enum `channel` của `schema.sql`, `web/src/lib/vocab.ts` | GĐ1 | F38 (PR #25, câu hỏi Q3) | F38-T022 | T052, T054; `test_channel_has_household_review` |
| `EvidenceType`: loại "hồ sơ hộ" | `enums.py`, enum `evidence_type` | GĐ1 | F38 (PR #25) | Tên giá trị và trọng số do F10 quyết; giá trị vào từ vựng của lõi miền theo quy tắc dưới | T054; `test_schema_sql.py::test_sql_enum_matches_domain` |
| `Location.doubt_vi: str \| None = None`, tối đa 300 ký tự | `domain/models.py`, `Location` | GĐ1 | F08 (FR-020, 23/12/2026) | F08: `geo/locate.py`. Chờ Vai A duyệt | `test_geo_boundaries.py::test_pin_far_from_the_commune_named_is_flagged` |
| `GOI_DICH_VU_BAN_DO` | `ProposedAction.action` | GĐ1 | F08, nhánh tích hợp bản đồ (PR #16), luật POL-007 | Vào mã cùng thay đổi với POL-007 khi nhánh đó gộp | T054 |
| `Hazard.NGUY_HIEM_TINH_MANG = "nguy_hiem_tinh_mang"`. **Chặn** F31: chưa có thì không bật tổng đài tự động trên đường dây thật (#40 mục 4) | `enums.py`, enum `hazard` | GĐ2+ | F31 (PR #36, câu hỏi Q6) | F31-T033. Luật sàn P1 dùng giá trị này thuộc F31, F11 | T060, T065; `test_unspecified_life_threat_hazard_is_accepted` |
| `PHAT_CAU_THOAI` | `ProposedAction.action` | GĐ2+ | F31 (PR #36) | F31-T053, cùng PR với luật POL-016 | T060, T061; `test_gd2_vocabulary` |
| `GUI_TIN_DOI` | `ProposedAction.action` | GĐ2+ | F29 (PR #34) | F29-T068, cùng PR với luật POL-014 | T060, T061; `test_gd2_vocabulary` |
| `DUYET_DIEU_DONG_NGOAI_XA` | `ProposedAction.action` | GĐ2+ | F33 (PR #37) | F33-T052, cùng PR với luật POL-017 | T060, T061; `test_gd2_vocabulary` |
| `XUAT_TONG_QUAN_QUOC_GIA` | `ProposedAction.action` | GĐ2+ | F33 (PR #37) | F33-T099, cùng PR với luật POL-018 | T060, T061; `test_gd2_vocabulary` |
| `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` (dữ liệu kèm đóng: khóa bên gọi `release_id`, `site`, `reason`, khóa bộ nạp của POL-020; mục 1.8) | `ProposedAction.action` | GĐ2+ | F37 (PR #51, câu hỏi Q1) | F37-T018, cùng PR với luật POL-020 (F37-T094) | T061, T066; `test_release_actions_have_closed_payload` |
| `TriageDecision.release_id`, `ExtractedRequest.release_id: str \| None = None`, đặt cạnh `model_version` | `domain/models.py:132`, `:178` | GĐ2+ | F37 (PR #51, câu hỏi Q1) | F37-T017 | T066; `test_release_id_is_optional_on_triage_and_extraction` |
| `Role.HOI_DONG_MO_HINH = "hoi_dong_mo_hinh"`, `Role.KY_SU_AI = "ky_su_ai"`, `Role.KIEM_NHAN = "kiem_nhan"` | `enums.py`, enum `app_role` | GĐ2+ | F37 (PR #51, câu hỏi Q3; chủ F26 đồng ý ở `d07d37f`) | F37-T020; dòng quyền vào `backend/src/cuunan/auth/permissions.py` đã có trên `feat/khung-du-an`. Không có ở dòng nào của bảng tác nhân | T066; `test_model_governance_roles_cannot_transition` |
| `Role.TRUC_TINH`, `Role.CHI_HUY_TINH`, `Role.TONG_HOP_QUOC_GIA` | `enums.py`, enum `app_role` | GĐ2+ | F33 (PR #37) | F33-T019 sau khi chủ F26 đồng ý | T055, T062; `test_provincial_commander_assigns_but_cannot_escalate` |
| `Role.HUAN_LUYEN = "huan_luyen"` | `enums.py`, enum `app_role` | GĐ2+ | F35 (PR #39) | Chủ F26 quyết; chỉ hợp lệ khi bản chạy ở chế độ diễn tập. Không có ở dòng nào của bảng tác nhân | T062 |
| `ActorKind.PARTNER = "partner"` | `enums.py`, enum `actor_kind` | GĐ2+ | F36 (PR #44, câu hỏi Q2) | F36-T020. Không có ở dòng nào của `ALLOWED_ACTORS` | T060, T062; `test_state_machine.py::test_partner_actor_cannot_transition` |
| `Channel.BAN_DO_TINH_NGUYEN`, `Channel.DOI_TAC` | `enums.py`, enum `channel` | GĐ2+ | F36 (PR #44) | F36-T020 | T060, T062; `test_gd2_vocabulary` |
| `EvidenceType.BAN_DO_TINH_NGUYEN` | `enums.py`, enum `evidence_type` | GĐ2+ | F36 (PR #44) | F36-T020; trọng số 0 do F10 quyết | T060, T062; `test_gd2_vocabulary` |
| `GUI_DOI_TAC` (dữ liệu kèm đóng, mục 1.8) | `ProposedAction.action` | GĐ2+ | F36 (PR #44, research.md R-12 của F36) | F36-T020, cùng PR với luật POL-019 (F36-T081) | T060, T062; `test_partner_payload_is_closed` |
| `ResultSource.DRILL = "drill"` | `enums.py`, enum `result_source` | GĐ2+ | F35 (PR #39) | F35-T084 | T060, T062; `test_drill_source_only_in_drill_mode` |
| Tập vai I1 gồm `chi_huy`, `chi_huy_tinh`, dùng chung cho `Actor.may_assign` và POL-004 (mục 2.5) | `state_machine.py`; `policy/rules/pol_004_dispatch_approval.py:15` | GĐ2+ | F33 (PR #37, câu hỏi Q4) | F33-T051; F18-T059 duyệt phần POL-004 | T057, T064; `test_provincial_commander_assigns_but_cannot_escalate`, `test_i1_and_pol004_share_one_role_set` |
| Chuyển `ASSIGNED → TRIAGED` "thu hồi lệnh giao", lý do bắt buộc (mục 2.1b) | `ALLOWED` của `state_machine.py`; hàm dịch vụ `revoke_assignment()` | GĐ2+ | F34 (PR #38, câu hỏi Q6 b) | F34-T062 (dòng bảng chuyển); F01 làm hàm dịch vụ | T055, T058; `test_commander_revokes_assignment_with_reason` |
| Thao tác ở tầng dịch vụ nhận `actor`, `at` gốc và nơi ghi (mục 2.6) | `service/center.py` | GĐ2+ | F34 (PR #38, câu hỏi Q6 a) | F01 làm; F34-T037 bọc | T056, T059; `test_service_calls_keep_original_actor_and_time` |
| `DecisionLogEntry.release_id`, `DecisionLogEntry.locale_pack: str \| None = None` | `domain/models.py` | GĐ2+ | F37 (PR #51, câu hỏi Q1), F43 (PR #57, câu hỏi Q5) | F02-T053 thêm cả hai trường cùng phần băm (bỏ khi null); F37-T019, F43-T016 dùng | T066; `test_log_entry_release_id_is_optional`, `test_log_entry_locale_pack_is_optional` |
| `KICH_HOAT_GOI_VUNG` (dữ liệu kèm đóng: khóa bên gọi `operation`, `activation_id`, `pack_sha256`, `mode`, `reason`, khóa bộ nạp của POL-022; chỉ tác nhân người; mục 1.8) | `ProposedAction.action` | GĐ2+ | F43 (PR #57, câu hỏi Q4) | F43-T082, cùng PR với luật POL-022 (giá trị hành động của F43-T081 gộp vào F43-T082) | T067; `test_region_pack_activation_is_an_action` |
| `PolicyVerdict.reason_code: str \| None = None` | `domain/models.py` | GĐ2+ | F43 (PR #57, câu hỏi Q6); chủ F18 | F18-T060 (trường, dạng mã và mã cho mọi luật đang có, trước F43-T082) | T067; `test_policy_verdict_reason_code_is_optional` |
| `Territory`, `use_territory(t)`, `in_territory(lat, lon)`: đọc lãnh thổ do bộ nạp gói vùng đặt qua `use_territory`, mặc định khung Việt Nam; `domain/` không import `locale/`; `in_vietnam` giữ làm bí danh | `domain/models.py:47` (validator của `Location`, `Team`); `geo/coords.py`, `geo/locate.py` | GĐ2+ | F43 (PR #57, câu hỏi Q4) | F43-T030 | T068; `test_in_vietnam_is_an_alias_of_in_territory`, `test_domain_does_not_import_locale` |
| `CitizenMessage.language: str = "vi-VN"`; `body_vi` giữ | `domain/models.py:286` | GĐ2+ | F43 (PR #57, câu hỏi Q4) | F43-T054 | T069; `test_citizen_message_records_its_language` |
| `RawMessage.composed_at: datetime \| None = None`, chỉ để hiển thị và đối chiếu (mục 1.8) | `domain/models.py:60` | GĐ2+ | F42 (PR #52) | F42-T015 | T070; `test_raw_message_composed_at_is_display_only` |
| `Channel.RELAY = "relay"` (dùng ở GĐ4) | `enums.py`, enum `channel` của `schema.sql`, `web/src/lib/vocab.ts` | GĐ2+ | F42 (PR #52) | F42-T015 | T070; `test_channel_has_relay`, `test_schema_sql.py::test_sql_enum_matches_domain` |

Quy tắc chung cho mọi giá trị từ vựng mới (GĐ1 và GĐ2+): cùng một thay đổi thêm giá trị vào enum của miền, enum của
`infra/db/schema.sql` và nhãn tiếng Việt ở `web/src/lib/vocab.ts`; `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain`
bắt lệch giữa miền và lược đồ.

Loại hành động mới của `ProposedAction.action` vào mã trong cùng PR với luật chính sách đầu tiên áp cho nó, không
trước: F18 FR-012 đòi mỗi loại hành động có ít nhất một luật, và kiểm thử bao phủ của F18 (T008,
`test_every_action_type_has_a_rule`) đỏ nếu loại có trước luật. Người viết luật thêm giá trị; F01 duyệt. Hai việc
có thể là hai commit liên tiếp trong cùng PR, như F19-T012 rồi F19-T013 (POL-013).

Luật mới không cần loại hành động mới thì không vào sổ này: POL-012 (F32), POL-015 (F30, thêm khóa vào dữ liệu kèm) và
POL-021 (tin đồng hành của F42, PR #52 câu hỏi Q6) áp trên `GUI_TIN_DAN`; POL-023 (chuyển dữ liệu ra nước ngoài của
F43) áp trên `GOI_LLM_DAM_MAY`. Ngữ cảnh của hai luật do bộ nạp của F18 (F18-T036) đặt vào dữ liệu kèm, tên khóa ở
F18 data-model.md mục 1.1. Dữ liệu kèm của hai loại này vẫn là từ điển tự do nên F01 không đổi gì.

### 1.8 Ràng buộc kèm theo các dòng của mục 1.7

`GUI_DOI_TAC` có dữ liệu kèm đóng: validator của `ProposedAction` khi `action == "GUI_DOI_TAC"` đòi đủ và chỉ các khóa
`partner_id`, `profile_version`, `direction`, `content_kind`, `field_names`, `includes_contact`, `approval_id`,
`approver_role`, `doc_status`, `adapter_kind`, `run_mode`, `key_label` (F36 research.md R-12); khóa lạ hay thiếu khóa thì
từ chối. Loại hành động khác giữ `payload: dict[str, Any]` như hiện nay.

Nguồn `drill` chỉ hợp lệ khi bản chạy ở chế độ diễn tập (`CUUNAN_RUN_MODE` của F35). Cách validator biết chế độ do
F35-T084 chọn; F01 chỉ đòi bản vận hành thật từ chối giá trị này (AC-F01-35).

Dữ liệu kèm đóng của các hành động GĐ2+ có luật đọc ngữ cảnh (`BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`,
`KICH_HOAT_GOI_VUNG`) theo một quy tắc: khóa bên gọi gửi phải đủ; khóa bộ nạp có tên ở F18 data-model.md mục 1.1 được
phép có và luôn bị bộ nạp ghi đè (F18 FR-016); mọi khóa khác bị từ chối. Nhờ vậy validator nhận đúng dữ liệu kèm mà bộ
nạp tạo ra.

`BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`: khóa bên gọi là `release_id`, `site` (`server` hay mã nút), `reason`; khóa
bộ nạp là các khóa của POL-020. Kiểu của từng khóa (gồm việc `release_id` rỗng khi quay về bản khởi đầu) do F37-T018
chốt. `TriageDecision.release_id` và `ExtractedRequest.release_id` mặc định `None` để dữ liệu và checkpoint cũ vẫn đọc
được. Ba vai `hoi_dong_mo_hinh`, `ky_su_ai`, `kiem_nhan` không có dòng nào trong bảng tác nhân của máy trạng thái, nên
mọi chuyển với các vai này bị từ chối. `DecisionLogEntry.release_id` và `DecisionLogEntry.locale_pack` do F02-T053
thêm cùng phần băm (bỏ khi null, F02 data-model.md mục 3.5); F01-T066 duyệt và kiểm bản ghi không có hai trường vẫn
dựng được (AC-F01-36).

`KICH_HOAT_GOI_VUNG`: khóa bên gọi là `operation` ∈ {`activate`, `rollback`}, `activation_id`, `pack_sha256` (64 ký tự
hex), `mode` ∈ {`shadow`, `operational`}, `reason` (bắt buộc khi `rollback`; khi gói đích có lưới tính mạng hẹp hơn,
POL-022 đòi lý do vì chỉ bộ nạp biết điều này); khóa bộ nạp là các khóa của POL-022. Tác nhân phải là `human`: tác nhân
khác bị từ chối ngay ở validator, trước khi tới cổng chính sách. Thu hồi duyệt của đối tác không có hành động (AC-F01-37).

`RawMessage.composed_at` là thời điểm người dân soạn tin trên máy của họ (F42), chỉ để hiển thị và đối chiếu: không thay
`received_at`, không dùng để sắp thứ tự hay tính hạn I4, I5, và không vào `at` của nhật ký (quy tắc 6 của F02). Tin
không có trường này vẫn hợp lệ. `Channel.RELAY` theo quy tắc chung của từ vựng ở mục 1.7 (AC-F01-38).

`in_territory` đọc lãnh thổ đang dùng của tiến trình (`Territory`: khung, đa giác nhiều mảnh tùy chọn). Bộ nạp gói vùng
của F43 đặt lãnh thổ một lần lúc khởi động bằng `use_territory`; `domain/` không import `locale/`. Chưa gọi
`use_territory` thì lãnh thổ là khung Việt Nam. Validator chỉ chạy lúc tạo đối tượng, nên đổi lãnh thổ không làm hỏng
đối tượng đã lưu. `in_territory` với gói Việt Nam dùng đúng khung đang có (8,0–23,5 độ vĩ, 102,0–110,5 độ kinh; F43 research.md R-15) và
giữ thông điệp từ chối có "hỏi lại người dân". `in_vietnam` còn là bí danh cho tới khi mọi bên gọi đổi tên.
`CitizenMessage.language` là thẻ BCP 47; kiểm tra ngữ nghĩa của T045 (mã mẫu đã duyệt, không số điện thoại thô) áp cho
mọi ngôn ngữ. `PolicyVerdict.reason_code` do F18-T060 thêm (dạng `^[A-Z][A-Z0-9_]{2,63}$`, F18 data-model.md mục 2) và
không thay `reason_vi`; `rule_id` vẫn phải dạng POL và ba chữ số (mục 4),
nên luật của F43 dùng POL-022, POL-023 thay cho tên tạm `POL-LOCALE-ACT`, `POL-DATA-XFER` (AC-F01-37).

## 2. Máy trạng thái

### 2.1 Bảng chuyển và tác nhân được phép

Trước PR #46 bảng có 24 dòng đầu (`state_machine.py:19-36` ở `f79e2cc`). PR #46 (D3, merge `756a361`) thêm dòng 25
`ESCALATED → PROPOSED` và dòng 26 `ESCALATED → RESOLVED` ngay ở GĐ0, khớp số thứ tự của tài liệu kiến trúc trên nhánh
tích hợp. Dòng 27 thêm ở GĐ1 (T036), dòng 28 ngày 24/12/2026 (T058). Cột "GĐ0 kiểm" là điều kiện `check_invariants()`
kiểm ở GĐ0; cột "GĐ1: tác nhân được phép" là nội dung `ALLOWED_ACTORS` (R-09).
"Người (mọi vai trò)" nghĩa là `ActorKind.HUMAN` với vai trò bất kỳ trong `truc_xa`, `chi_huy`, `doi_truong`,
`quan_tri`. `MODEL` không có ở dòng nào; GĐ2+ `PARTNER` cũng vậy (mục 1.7). GĐ2+ "người `chi_huy`" ở dòng 13, 14 và 20
đọc là "người có vai trong tập I1" (`chi_huy`, `chi_huy_tinh`, mục 2.5): người được duyệt một phương án thì cũng
được không duyệt nó (dòng 14, `decide_plan` với `approved=False`). Dòng 19 giữ `chi_huy`.

| # | Từ | Sang | GĐ0 kiểm | GĐ1: tác nhân được phép | Nơi gọi hiện tại |
|---|---|---|---|---|---|
| 1 | `RECEIVED` | `NORMALISED` | bảng | hệ thống | `center.py` bước chuẩn hóa |
| 2 | `NORMALISED` | `NEED_INFO` | bảng | hệ thống | `center.py:299` |
| 3 | `NEED_INFO` | `NORMALISED` | bảng | hệ thống; người (mọi vai trò) | tin bổ sung; `set_location()` |
| 4 | `NORMALISED` | `CLUSTERED` | bảng | hệ thống; người (mọi vai trò) | bước gộp; `set_location()` |
| 5 | `CLUSTERED` | `UNCONFIRMED` | bảng | hệ thống; người (mọi vai trò) | bước kiểm chứng; `set_location()` |
| 6 | `UNCONFIRMED` | `CONFIRMED` | I2 | người (mọi vai trò) | ghi kết quả gọi lại (`center.py:546-547`) |
| 7 | `UNCONFIRMED` | `TRIAGED` | bảng | hệ thống; người (mọi vai trò) | xếp mức; gọi lại báo an toàn |
| 8 | `CONFIRMED` | `TRIAGED` | bảng | hệ thống | xếp mức |
| 9 | `TRIAGED` | `REVIEW` | bảng | hệ thống; người (mọi vai trò) | từ chối tự quyết; gọi lại báo sai |
| 10 | `REVIEW` | `TRIAGED` | bảng | người (mọi vai trò) | duyệt (`center.py:488`); gọi lại (`center.py:559`) |
| 11 | `REVIEW` | `REJECTED` | I6 | người (`truc_xa`, `chi_huy`) | duyệt (`center.py:484`) |
| 12 | `TRIAGED` | `PROPOSED` | bảng | hệ thống | `step_propose()` |
| 13 | `PROPOSED` | `ASSIGNED` | I1 | người `chi_huy` | duyệt phương án (F14) |
| 14 | `PROPOSED` | `TRIAGED` | bảng | người `chi_huy` | không duyệt phương án (`center.py:710-712`) |
| 15 | `ASSIGNED` | `EN_ROUTE` | bảng | người (`doi_truong`, `chi_huy`) | đội bấm "Nhận" |
| 16 | `EN_ROUTE` | `RESOLVED` | bảng | người (`doi_truong`, `chi_huy`) | đội báo an toàn |
| 17 | `EN_ROUTE` | `BLOCKED` | bảng | người (`doi_truong`, `chi_huy`) | đội báo không tới được |
| 18 | `BLOCKED` | `TRIAGED` | bảng | hệ thống; người (mọi vai trò) | đội báo không tới được, phân công lại (`center.py:747-749`) |
| 19 | `TRIAGED` | `ESCALATED` | người `chi_huy`, mã I4 (PR #46) | người `chi_huy` | GĐ0: không còn nơi gọi; GĐ1: endpoint leo thang |
| 20 | `ESCALATED` | `ASSIGNED` | I1 | người `chi_huy` | duyệt nguồn lực cấp trên |
| 21 | `TRIAGED` | `STALE` | bảng | hệ thống (I5); người (mọi vai trò) | `tick()`; gọi lại báo an toàn |
| 22 | `STALE` | `TRIAGED` | bảng | hệ thống (tin mới); người (mọi vai trò) | `center.py:315`; gọi lại xác nhận (`center.py:549`) |
| 23 | `STALE` | `RESOLVED` | bảng | người (mọi vai trò) | gọi lại báo an toàn |
| 24 | `REJECTED` | `TRIAGED` | bảng | hệ thống | tin mới mâu thuẫn (I6, `center.py:313`) |
| 25 | `ESCALATED` | `PROPOSED` | bảng (PR #46) | hệ thống | `step_propose()` khi có đội xã rảnh |
| 26 | `ESCALATED` | `RESOLVED` | chỉ người (PR #46) | người (mọi vai trò) | gọi lại báo an toàn; GĐ1: endpoint đóng |
| 27 | `ESCALATED` | `TRIAGED` | chưa có | người `chi_huy` | `return_to_queue()` (T036) |
| 28 | `ASSIGNED` | `TRIAGED` | chưa có | người `chi_huy`, lý do không rỗng (I1) | `service/recall.py`, `recall()` (T058) |

#### 2.1b Hai dòng đề xuất, nay đã có trong `ALLOWED` (dòng 27 và 28)

Khi gộp, mỗi dòng nhận số thứ tự nối tiếp dòng cuối của bảng hiện hành; tài liệu kiến trúc sửa số chuyển trong cùng
thay đổi.

| Từ | Sang | Giai đoạn | Tác nhân được phép | Nơi gọi dự kiến |
|---|---|---|---|---|
| `ESCALATED` | `TRIAGED` | GĐ1, T036 quyết có thêm hay không (D3) | người `chi_huy` | endpoint trả về hàng chờ |
| `ASSIGNED` | `TRIAGED` | GĐ2+ (F34, PR #38, câu hỏi Q6 b; F34-T062 làm dòng, T058 duyệt). Nếu Vai A duyệt sớm, có thể vào cùng thay đổi với T036 | người có vai trong tập I1, lý do không rỗng; bị từ chối thì thông điệp mang mã I1; bản ghi `STATE:ASSIGNED->TRIAGED` với `reason`, `role` | `revoke_assignment()`: thu hồi trên bảng điều động trước khi đội bấm "Nhận"; bỏ `assigned_team_id`, trả đội về `san_sang` khi đội hết việc |

Vai trò cụ thể ở các dòng 11, 15, 16, 17 là đề xuất cho GĐ1, cần đối chiếu với kiểm vai trò ở API
(F26) và `_TEAM_UPDATE_ROLES` của `center.py` trước khi khóa.

### 2.2 Thứ tự kiểm trong `transition()` (đích GĐ1)

1. `check_invariants(incident, to, actor)`: bảng chuyển → bảng tác nhân (GĐ1) → I1, I2, I6 → điều kiện
   `ESCALATED` (GĐ0). Lỗi đầu tiên ném `TransitionError` (con của `ValueError`) với thông điệp tiếng Việt có mã.
2. Ghi nhớ `prev_state`, `prev_updated`.
3. Mở cờ cho phép gán (GĐ1), gán `state` và `last_update_at`, đóng cờ.
4. `ledger.append(...)`; nếu ném lỗi: khôi phục `state = prev_state`, `last_update_at = prev_updated` (dưới cờ),
   rồi ném lại lỗi (GĐ1, AC-F01-24).
5. Trả về sự vụ.

### 2.3 Hàm theo thời gian (chữ ký không đổi; điều kiện đổi ở PR #46)

- `p1_overdue(incident, now, minutes)`: P1, trạng thái không thuộc `{ASSIGNED, EN_ROUTE, RESOLVED, REJECTED}`,
  quá `minutes` kể từ `first_reported_at`. `ESCALATED` vẫn tính, vì đề nghị cấp trên hỗ trợ chưa phải đã có đội
  (commit `3689313`); `REJECTED` không tính, vì người đã bác bỏ; tin mới mâu thuẫn mở lại sự vụ về `TRIAGED` thì
  nó lại tính (commit `4a1d394`). Ở `f79e2cc` tập loại trừ là `{ASSIGNED, EN_ROUTE, ESCALATED, RESOLVED}`.
- `should_go_stale(incident, now, hours)`: ở `TRIAGED`, mức không phải P1, mọi tin do người thân báo hộ, quá
  `hours` kể từ lần xác nhận cuối hoặc cập nhật cuối. P1 luôn trả `False` (commit `acac208`): `STALE` rời hàng
  chờ điều đội, nên P1 ở lại `TRIAGED`, I4 tiếp tục cảnh báo và chỉ người hạ mức, bác bỏ hay đóng nó. GĐ1 không
  được bỏ ngoại lệ này khi sửa I5.
- Kiểm thử trên `feat/khung-du-an` (`756a361`), ghi tên tệp trần vì nhánh spec chưa có:
  `test_state_machine.py::test_i4_escalated_p1_is_still_without_a_team`,
  `test_state_machine.py::test_i4_a_p1_a_human_rejected_is_not_overdue`,
  `test_state_machine.py::test_i5_never_takes_a_p1_out_of_the_queue`,
  `test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`,
  `test_center_flow.py::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen`.
- Chống cảnh báo lặp nằm ở `CommandCenter.tick()` (`store.alerts_sent`, `center.py:764-765`), không ở lõi miền.

### 2.4 Hàm `keep_p1_floor()` (hành vi có từ GĐ0; tách vào lõi miền ở GĐ1)

Bản đã gộp (D1, PR #46, đối chiếu ở `d2cbf13`): `_retriage()` (`service/center.py`, dòng 541-586) giữ P1 khi quyết
định cũ là P1 và mức tính lại khác P1, dù P1 do ai đặt; đề nghị hạ của hệ thống đi qua cổng và bị POL-001 chặn (một
`POLICY:CHAN`). Quyết định được giữ do hàm thuần `_hold_p1(old, computed)` dựng (dòng 226-246): đúng dòng cuối của
bảng dưới, thêm ba điểm: `actionability` lấy từ quyết định tính lại; `rule_hits` gồm luật tính mạng cũ cộng luật mới;
P1 do người đặt thì giữ `decided_by = HUMAN` và lý do của người. T020, T022 (GĐ1) tách hàm này thành `keep_p1_floor()`
với chữ ký dưới đây, không đổi hành vi.

Vào: `old: TriageDecision | None`, `new: TriageDecision`. Ra: `(decision, kept: bool)`.

| Điều kiện | Kết quả |
|---|---|
| `old` là `None` hoặc `old.category != P1` | `(new, False)` |
| `new.category == P1` | `(new, False)` |
| `new.decided_by == HUMAN` | `(new, False)` (người đã quyết qua POL-001) |
| còn lại | `(old` với `urgency`, `credibility`, `criteria`, `evidence_ids` của `new`, `rationale_vi` chứa nguyên cụm "hệ thống đề xuất hạ mức, chờ người quyết" (câu bắt buộc của AC-F01-14), kèm mức tính lại {new.category}, `True)` |

### 2.5 Vị từ vai trò của tác nhân (GĐ2+)

| Vị từ | Đúng khi | Dùng ở |
|---|---|---|
| `Actor.is_commander` (có sẵn) | người, vai `chi_huy` | I4: `TRIAGED → ESCALATED`; không đổi ở GĐ2+ |
| `Actor.may_assign` (mới, T057) | người, vai `chi_huy` hoặc `chi_huy_tinh` | I1: vào `ASSIGNED`; chuyển thu hồi `ASSIGNED → TRIAGED`; bảng tác nhân dòng 14 (không duyệt phương án). POL-004 đọc cùng tập vai (T064) |

F33-T051 định nới `is_commander` (`state_machine.py:49`); làm vậy sẽ cho `chi_huy_tinh` quyền leo thang, trái AC-F01-29.
POL-004 hiện so vai riêng (`pol_004_dispatch_approval.py:15`: người và vai `chi_huy`). T064 đặt tập vai I1 thành một
hằng ở lõi miền (tên đề xuất `ASSIGN_ROLES`) để `may_assign` và POL-004 cùng đọc, tránh hai danh sách lệch nhau khi F33 gộp.
Tên vị từ là đề xuất; Vai B chốt khi làm T057. Phạm vi tỉnh (chỉ huy tỉnh nào được duyệt đội nào) là luật điều động của
F33, không nằm ở hàm chuyển.

Tiếp quản xã mất kết nối (F33, PR #37, F33-T070) không đổi vị từ nào:

- `may_assign` đã gồm `chi_huy_tinh`; chỉ huy tỉnh giao đội của xã bị tiếp quản là việc của luật điều động (POL-017)
  và tầng dịch vụ của F33.
- `is_commander` vẫn chỉ `chi_huy`, kể cả trong tiếp quản: cấp tỉnh là nơi nhận đề nghị hỗ trợ và không có cấp trên
  trong hệ thống. F33-T070 không được đổi vai `chi_huy_tinh` thành `chi_huy` khi gọi `transition()`; tác nhân giữ vai
  thật để bản ghi `STATE:*` ghi đúng người tỉnh đã làm.
- Khi F33 gộp, "người (mọi vai trò)" ở bảng tác nhân GĐ1 gồm thêm `truc_tinh`, `chi_huy_tinh`, và dòng 11 (bác bỏ)
  nhận thêm hai vai này. Điều kiện "đang tiếp quản đúng xã của sự vụ" do tầng dịch vụ F33 và cổng chính sách kiểm
  (POL-001, POL-005 theo AC-F18-22 của spec F18); hàm chuyển không biết tiếp quản.

### 2.6 Tác nhân, thời điểm và nơi ghi ở tầng dịch vụ (GĐ2+)

Mọi phương thức của `CommandCenter` có ghi nhật ký (gọi lại, đổi mức, ghim vị trí, duyệt phương án, trạng thái đội,
thu hồi, gộp và tách) nhận thêm `at: datetime | None = None` và `ledger: DecisionLedger | None = None`; `actor` đã có ở
các phương thức do người gọi. Không truyền thì dùng `self.now()` và `self.ledger` như hiện nay. Có truyền thì mọi
`transition()` và `ledger.append()` bên trong dùng đúng giá trị đó. F34-T037 bọc các phương thức này để sinh `SyncEvent`;
F01 không đổi lược đồ nhật ký (T059).

## 3. Bản ghi nhật ký mới hoặc thay đổi

| Hành động | Tác nhân | Dữ liệu kèm | Giai đoạn |
|---|---|---|---|
| `TRIAGE` (sẵn có) | hệ thống | khi giữ P1: thêm `p1_held: {"recomputed": "P2" \| "P3" \| "CHO_NGUOI_DUYET"}` (bản chốt D1 ở PR #46, thay cho `kept_p1_floor`, `proposed` của bản đặc tả 10/12); cùng lần đó cổng ghi một `POLICY:CHAN` của POL-001 | GĐ0 (có từ PR #46) |
| `ALERT:P1_KHONG_DU_DOI` (mới, F01 ghi ở `step_propose()`, T010; đã có từ PR #46, hàm `_alert_p1_no_team()`) | hệ thống, `actor_id = "dieu-dong"` | `plan_id`, `state` (trạng thái sự vụ lúc cảnh báo; không ghi mức vì cảnh báo chỉ phát cho P1). Tên cảnh báo theo D2, được đề nghị cho F03 trong góp ý duyệt PR #7 | GĐ0 |
| `EXTRACT` (sẵn có) | hệ thống hoặc mô hình | không thêm trường: theo D7 kết quả kiểm vùng nằm ở `location.in_area` của yêu cầu đã trích (bỏ cờ `out_of_area`, `out_of_area_km` của bản 10/12 sáng) | GĐ0 |
| `STATE:TRIAGED->ESCALATED` | người `chi_huy` | `reason`, `role` (như mọi chuyển) | GĐ1 (endpoint) |
| `STATE:ESCALATED->TRIAGED`, `STATE:ESCALATED->RESOLVED` | người | `reason`, `role` | GĐ1 |
| `STATE:ASSIGNED->TRIAGED` (mới) | người có vai trong tập I1 | `reason` (không rỗng), `role` | GĐ2+ (F34, PR #38) |
| Mọi bản ghi do thao tác ở tầng dịch vụ sinh ra | tác nhân gốc truyền vào | như hiện nay; `at` là thời điểm gốc | GĐ2+ (F34, PR #38): ghi vào nơi ghi được truyền |

## 4. Kiểm kê 15 hợp đồng (AC-F01-25)

| # | Hợp đồng của hiến pháp | Lớp trong mã | Cấm trường lạ | Kiểm tra ngữ nghĩa hiện có | Việc còn lại (GĐ1) |
|---|---|---|---|---|---|
| 1 | `RawMessage` | `RawMessage` (`models.py:60`) | có | thời điểm phải có múi giờ (72-77) | thêm kiểm thử sai nghĩa; văn bản tới 10.000 ký tự và vị trí tự gửi (mục 1.6) |
| 2 | `ExtractedRequest` | `ExtractedRequest` (112) | có | thiếu vị trí, mâu thuẫn an toàn (134-142) | GĐ0: vùng hoạt động (có từ PR #46) |
| 3 | `Location` (thành phần) | `Location` (80) | có | cặp tọa độ, khung lãnh thổ, độ phân giải (92-100) | GĐ0: vùng hoạt động (có từ PR #46) |
| 4 | `EvidenceItem` | `EvidenceItem` (148) | có | kết quả gọi lại (157-161) | — |
| 5 | `VerifiedIncident` | `Incident` (194) | có | chưa | `last_update_at ≥ first_reported_at` |
| 6 | `TriageDecision` | `TriageDecision` (164) | có | luật tính mạng, lý do của người, từ chối tự quyết (182-191) | — |
| 7 | `Team` | `Team` (233) | có | tọa độ trong lãnh thổ (244-248) | thêm kiểm thử sai nghĩa |
| 8 | `Assignment` | `Assignment` (251) | có | chưa (chỉ ràng buộc cấu trúc `eta_minutes > 0`) | mã đội và mã sự vụ không rỗng; phương tiện khớp loại phương tiện của đội (kiểm cùng `DispatchPlan`) |
| 9 | `DispatchPlan` | `DispatchPlan` (259) | có | người duyệt khi đã quyết, phương án dự phòng không giao trùng đội (273-280); F14 T027: lệnh hỗ trợ chỉ trỏ tới sự vụ có lệnh chính, đội hỗ trợ không trùng nhau và không trùng đội của lệnh chính | — |
| 10 | `CitizenMessage` | `CitizenMessage` (286) | có | chưa | có mã mẫu tin đã duyệt; không có số điện thoại thô |
| 11 | `ProposedAction` | `ProposedAction` (295) | có | chưa | `GIAO_NHIEM_VU`, `DOI_MUC_UU_TIEN`, `DAT_TRANG_THAI` phải có `incident_id`; tác nhân người phải có `actor_role` |
| 12 | `PolicyVerdict` | `PolicyVerdict` (313) | có | chưa | `rule_id` có dạng `POL-` và ba chữ số; `reason_vi` không rỗng |
| 13 | `DecisionLogEntry` | `DecisionLogEntry` (319) | có | chưa | `prev_hash`, `hash` là 64 ký tự thập lục phân |
| 14 | `SitRep` | chưa có (F17) | — | — | F17 thêm; F01 chỉ kiểm kê |
| 15 | `CAPAlert` | chưa có (F17) | — | — | F17 thêm; F01 chỉ kiểm kê |

Ghi chú: tên ràng buộc ở cột cuối là đề xuất; Vai B chốt khi làm T044, T045 dựa trên trường thật của từng lớp.
