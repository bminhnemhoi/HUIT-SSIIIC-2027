# Hợp đồng: API Python của lõi miền (F01)

**Plan**: [../plan.md](../plan.md) | **Mô hình dữ liệu**: [../data-model.md](../data-model.md)

Các tính năng khác (F02, F03, F05, F08, F11, F14, F18) chỉ dùng lõi miền qua các tên dưới đây. Đổi chữ ký
là đổi hợp đồng: cần cập nhật tệp này và kiểm thử tương ứng trong cùng pull request.

## 1. Chuyển trạng thái

```python
# backend/src/cuunan/domain/state_machine.py
@dataclass(frozen=True, slots=True)
class Actor:
    kind: ActorKind
    actor_id: str
    role: Role | None = None
    is_commander: bool  # thuộc tính: kind == HUMAN và role == chi_huy

SYSTEM: Actor  # Actor(ActorKind.SYSTEM, "supervisor")

class TransitionError(ValueError): ...

ALLOWED: dict[IncidentState, frozenset[IncidentState]]          # 28 chuyển: 26 từ PR #46 (D3), dòng 27 (T036), dòng 28 (T058)
ALLOWED_ACTORS: dict[tuple[IncidentState, IncidentState], frozenset[ActorRule]]  # (mới, GĐ1)

def check_invariants(incident: Incident, to: IncidentState, actor: Actor) -> None: ...
def transition(incident: Incident, to: IncidentState, *, actor: Actor, ledger: DecisionLedger,
               reason: str, at: datetime | None = None) -> Incident: ...
```

| Bảo đảm | Giai đoạn | Kiểm thử |
|---|---|---|
| Chuyển ngoài `ALLOWED` ném `TransitionError` "không được chuyển A → B"; không đổi sự vụ, không ghi | có sẵn | `backend/tests/test_state_machine.py::test_illegal_transition_rejected`, `::test_triaged_to_assigned_rejected_without_ledger_entry` (mới) |
| Đích `ASSIGNED` cần `actor.is_commander` (I1) | có sẵn | `backend/tests/test_state_machine.py::test_i1_only_commander_assigns` |
| Đích `CONFIRMED` cần `incident.has_successful_callback` (I2) | có sẵn | `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` |
| Đích `REJECTED` cần `actor.kind == HUMAN` (I6) | có sẵn | `backend/tests/test_state_machine.py::test_i6_only_humans_reject` |
| Đích `ESCALATED` cần `actor.is_commander`, thông điệp mang mã `I4:` | GĐ0, có từ PR #46 | `backend/tests/test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation` |
| Từ `ASSIGNED` sang `TRIAGED` (thu hồi lệnh) cần `actor.is_commander` và `reason` có chữ đọc được; lỗi mang mã `I1:` | T058 | `backend/tests/test_state_machine.py::test_commander_revokes_assignment_with_reason` |
| Từ `ESCALATED` sang `RESOLVED` cần `actor.kind == HUMAN` | GĐ0, có từ PR #46 (D3) | như trên |
| Thành công: đúng một `ledger.append` với `action = "STATE:{from}->{to}"`, `payload = {"reason", "role"}` (I7) | có sẵn | `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition` |
| Tác nhân phải có trong `ALLOWED_ACTORS[(from, to)]` | GĐ1 (mới) | `backend/tests/test_state_machine.py::test_actor_matrix` (mới) |
| `ledger.append` lỗi: sự vụ trở lại như trước, lỗi được ném lại | GĐ1 (mới) | `backend/tests/test_state_machine.py::test_failed_ledger_append_keeps_state` (mới) |

Thông điệp lỗi là tiếng Việt có dấu và bắt đầu bằng mã bất biến khi có (`I1:`, `I2:`, `I4:`, `I6:`, `AG5:`).
`TransitionError` là `ValueError`, nên lớp API trả HTTP 409 mà không cần xử lý riêng.

## 2. Giữ sàn P1

```python
# backend/src/cuunan/domain/state_machine.py (mới, GĐ1, T022)
def keep_p1_floor(old: TriageDecision | None, new: TriageDecision) -> tuple[TriageDecision, bool]: ...
```

Hàm thuần, không đọc đồng hồ, không ghi nhật ký. Bảng quyết định ở data-model.md mục 2.4. Bên gọi
(`CommandCenter._retriage()`) ghi `p1_held: {"recomputed": <mức tính lại>}` vào dữ liệu kèm của bản ghi `TRIAGE`
khi giữ P1. Kiểm thử: `backend/tests/test_state_machine.py::test_keep_p1_floor_unit` (mới, T020).

GĐ0 (PR #46): hành vi này đã có, do hàm `_hold_p1(old, computed) -> TriageDecision` ở `service/center.py` đảm nhận
(không trả cờ; `_retriage()` tự xét điều kiện giữ). Kiểm thử trên nhánh tích hợp: `test_state_machine.py::test_hold_p1_unit`,
`test_center_flow.py::test_retriage_never_lowers_system_p1`. Bên ngoài F01 không gọi `_hold_p1`; chỉ gọi
`keep_p1_floor()` sau T022.

## 3. Vùng hoạt động (theo D7, có từ PR #46)

```python
# backend/src/cuunan/geo/area.py
Box = tuple[float, float, float, float]  # lat_min, lon_min, lat_max, lon_max

@dataclass(frozen=True, slots=True)
class OperatingArea:
    boxes: tuple[Box, ...] = ()
    commune_radius_m: Mapping[str, float]
    fallback_radius_m: float
    def contains(self, lat: float, lon: float) -> bool | None: ...  # None: không có dữ liệu vùng
    def radius_of(self, ward_code: str | None) -> float: ...

def operating_area(provinces: Iterable[str]) -> OperatingArea: ...  # gọi với Settings.operating_provinces

# backend/src/cuunan/domain/models.py
class Location:
    uncertainty_m: float | None
    in_area: bool | None
    doubt_vi: str | None  # câu báo người trực khi vị trí còn điều chưa chắc (F08 FR-020)
    @property
    def usable(self) -> bool: ...  # có tọa độ, in_area không phải False, độ phân giải dưới cấp xã
```

Bước định vị và bộ điều phối lấy vùng qua `AdminResolver.area`. Nhánh `feat/goong-geo` có `AdminResolver.operating_bbox()`
riêng; khi gộp, hàm đó dùng `OperatingArea` (F08-T001), không giữ định nghĩa thứ hai.

| Bảo đảm | Kiểm thử |
|---|---|
| Điểm trong tỉnh mới, kể cả phần tỉnh cũ đã nhập, thì `contains` đúng; điểm ở tỉnh khác thì sai | `backend/tests/test_location_area.py::test_points_in_the_merged_province_are_in_area`, `::test_points_in_other_provinces_are_out_of_area` |
| Không điểm nào của tỉnh (tâm xã, vị trí đội, tọa độ kịch bản S1) bị coi là ngoài vùng | `backend/tests/test_location_area.py::test_no_place_we_ship_is_ever_called_out_of_area` |
| Chưa cấu hình tỉnh thì `contains` trả `None` | `backend/tests/test_location_area.py::test_area_is_unknown_when_no_operating_province` |
| `in_area = False` thì `usable` sai và `ExtractedRequest` ghi thiếu `location` | `backend/tests/test_models.py::TestLocation::test_out_of_area_coordinates_are_not_usable`, `backend/tests/test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing` |
| Tọa độ ngoài lãnh thổ thì `ValidationError` có cụm "hỏi lại người dân" | `backend/tests/test_models.py::TestLocation::test_outside_vietnam_rejected` |
| Ghim của người trực ngoài vùng thì `ValueError` có cụm "ngoài địa bàn", sự vụ không đổi | `backend/tests/test_location_area.py::test_operator_pin_outside_the_area_is_refused` |

## 4. Hàm theo thời gian

```python
def p1_overdue(incident: Incident, now: datetime, minutes: int) -> bool: ...    # I4
def should_go_stale(incident: Incident, now: datetime, hours: float) -> bool: ...  # I5
```

Không đổi chữ ký. Bên gọi chịu trách nhiệm chống cảnh báo lặp và gọi `transition()` khi `should_go_stale()`
đúng. Từ PR #46: `p1_overdue()` tính cả `ESCALATED`, không tính `REJECTED`; `should_go_stale()` luôn `False` với
P1 (data-model.md mục 2.3). Kiểm thử: `backend/tests/test_state_machine.py::test_i4_p1_overdue`,
`::test_i4_escalated_p1_is_still_without_a_team`, `::test_i4_a_p1_a_human_rejected_is_not_overdue`,
`::test_i5_stale_only_for_relative_reports`, `::test_i5_never_takes_a_p1_out_of_the_queue`,
`backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`,
`::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen`,
`backend/tests/test_center_flow.py::test_p1_overdue_alert_fires_once` (mới, T025).

## 5. Hợp đồng đổi theo yêu cầu của spec GĐ1 (User Story 8)

```python
# backend/src/cuunan/domain/models.py
class ReportedLocation(Strict):          # mới, GĐ1 (F05, PR #23)
    lat: float                           # [-90, 90]
    lon: float                           # [-180, 180]
    accuracy_m: float | None = None      # > 0 khi có
    source: Literal["pin", "device"]

class RawMessage(Strict):
    text: str = Field(min_length=1, max_length=10_000)   # GĐ1, trước là 4.000
    reported_location: ReportedLocation | None = None    # GĐ1
    ...

class ProposedAction(Strict):
    action: Literal[..., "DOI_CHE_DO"]   # GĐ1 (F19, PR #10)
```

`Channel` thêm `RA_SOAT = "ra_soat"` (GĐ1, F38, PR #25).

| Bảo đảm | Kiểm thử |
|---|---|
| Văn bản 10.000 ký tự được nhận, 10.001 bị từ chối; vị trí tự gửi sai nghĩa bị từ chối | `backend/tests/test_models.py::test_raw_message_keeps_long_text_and_reported_location` (mới) |
| `DOI_CHE_DO` được nhận, loại lạ bị từ chối | `backend/tests/test_models.py::test_proposed_action_accepts_mode_change` (mới) |
| Kênh `ra_soat` được nhận và khớp lược đồ lưu trữ | `backend/tests/test_models.py::test_channel_has_household_review` (mới), `backend/tests/test_schema_sql.py::test_sql_enum_matches_domain` |

## 6. Thay đổi GĐ2+ (User Story 9, 10)

```python
# backend/src/cuunan/domain/state_machine.py
class Actor:
    @property
    def is_commander(self) -> bool: ...  # I4: người chi_huy; không đổi
    @property
    def may_assign(self) -> bool: ...    # I1 và thu hồi: người chi_huy hoặc chi_huy_tinh (mới, T057)

ASSIGN_ROLES: frozenset[Role]           # tên đề xuất (T064): tập vai I1, may_assign và POL-004 cùng đọc

ALLOWED[S.ASSIGNED] == frozenset({S.EN_ROUTE, S.TRIAGED})   # đã có (T058, F34-T062): thu hồi lệnh giao

# backend/src/cuunan/service/center.py
# Thu hồi lệnh đã có ở backend/src/cuunan/service/recall.py: center.recall.recall(incident_id, reason, actor, team_id=...).
# T059 thêm `at` và `ledger` cho nó như các thao tác dưới đây.
def record_callback(self, incident_id: str, result: CallbackResult, note: str, actor: Actor,
                    *, at: datetime | None = None, ledger: DecisionLedger | None = None) -> dict[str, Any]: ...
# cùng hai tham số chỉ-từ-khóa cho mọi thao tác có ghi nhật ký (data-model.md mục 2.6)

# backend/src/cuunan/domain/models.py (GĐ2+, F37, F43)
def in_territory(lat: float, lon: float) -> bool: ...    # theo gói vùng (F43-T030); in_vietnam là bí danh (T068)
class CitizenMessage(Strict):
    language: str = "vi-VN"                                # mới (T069); body_vi giữ nguyên
class PolicyVerdict(Strict):
    reason_code: str | None = None                         # mới (T067; chủ F18)
class DecisionLogEntry(Strict):
    release_id: str | None = None                          # mới (T066); phần băm thuộc F02
```

Từ vựng thêm theo sổ đăng ký ở data-model.md mục 1.7, ràng buộc kèm theo ở mục 1.8. Thông điệp từ chối của chuyển thu hồi bắt đầu bằng `I1:`.

| Bảo đảm | Kiểm thử |
|---|---|
| `chi_huy_tinh` giao đội được, không leo thang được (mã I4); `truc_tinh` không giao đội được (mã I1) | `backend/tests/test_state_machine.py::test_provincial_commander_assigns_but_cannot_escalate` (mới) |
| Thu hồi có lý do của người trong tập I1 về `TRIAGED` với một bản ghi, trả đội; tác nhân khác hay lý do rỗng bị từ chối mã I1 | `backend/tests/test_state_machine.py::test_commander_revokes_assignment_with_reason` (mới) |
| Thao tác dịch vụ giữ tác nhân, thời điểm gốc và nơi ghi truyền vào | `backend/tests/test_center_flow.py::test_service_calls_keep_original_actor_and_time` (mới) |
| Tác nhân `partner` bị từ chối ở mọi chuyển | `backend/tests/test_state_machine.py::test_partner_actor_cannot_transition` (mới) |
| Giá trị từ vựng GĐ2+ được nhận và khớp lược đồ; `GUI_DOI_TAC` có dữ liệu kèm đóng; `drill` chỉ ở chế độ diễn tập | `backend/tests/test_models.py::test_gd2_vocabulary`, `::test_partner_payload_is_closed`, `::test_drill_source_only_in_drill_mode` (mới) |
| Hàm chuyển và POL-004 đọc cùng một tập vai I1 | `backend/tests/test_state_machine.py::test_i1_and_pol004_share_one_role_set` (mới, T064) |
| Mối nguy `nguy_hiem_tinh_mang` được nhận và khớp lược đồ (chặn F31 bật tổng đài tự động trên đường dây thật) | `backend/tests/test_models.py::test_unspecified_life_threat_hazard_is_accepted` (mới, T065) |
| `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` đòi đúng ba khóa `release_id`, `site`, `reason`; `release_id` của bản ghi nhật ký tùy chọn | `backend/tests/test_models.py::test_release_actions_have_closed_payload`, `::test_log_entry_release_id_is_optional` (mới, T066) |
| `KICH_HOAT_GOI_VUNG` được nhận; `reason_code` của kết luận chính sách tùy chọn | `backend/tests/test_models.py::test_region_pack_activation_is_an_action`, `::test_policy_verdict_reason_code_is_optional` (mới, T067) |
| `in_vietnam` và `in_territory` của gói Việt Nam cho cùng kết quả; thông điệp từ chối giữ "hỏi lại người dân" | `backend/tests/test_models.py::test_in_vietnam_is_an_alias_of_in_territory` (mới, T068), `backend/tests/test_models.py::TestLocation::test_outside_vietnam_rejected` |
| Tin gửi người dân ghi ngôn ngữ, mặc định `vi-VN` | `backend/tests/test_models.py::test_citizen_message_records_its_language` (mới, T069) |

