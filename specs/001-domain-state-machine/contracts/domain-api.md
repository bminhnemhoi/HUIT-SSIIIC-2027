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

ALLOWED: dict[IncidentState, frozenset[IncidentState]]          # 26 chuyển từ PR #46 (D3); bộ cuối chốt ở GĐ1 (T036)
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
| Từ `ESCALATED` sang `RESOLVED` cần `actor.kind == HUMAN` | GĐ0, có từ PR #46 (D3) | như trên |
| Thành công: đúng một `ledger.append` với `action = "STATE:{from}->{to}"`, `payload = {"reason", "role"}` (I7) | có sẵn | `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition` |
| Tác nhân phải có trong `ALLOWED_ACTORS[(from, to)]` | GĐ1 (mới) | `backend/tests/test_state_machine.py::test_actor_matrix` (mới) |
| `ledger.append` lỗi: sự vụ trở lại như trước, lỗi được ném lại | GĐ1 (mới) | `backend/tests/test_state_machine.py::test_failed_ledger_append_keeps_state` (mới) |

Thông điệp lỗi là tiếng Việt có dấu và bắt đầu bằng mã bất biến khi có (`I1:`, `I2:`, `I4:`, `I6:`, `AG5:`).
`TransitionError` là `ValueError`, nên lớp API trả HTTP 409 mà không cần xử lý riêng.

## 2. Giữ sàn P1

```python
# backend/src/cuunan/domain/state_machine.py (mới, GĐ0)
def keep_p1_floor(old: TriageDecision | None, new: TriageDecision) -> tuple[TriageDecision, bool]: ...
```

Hàm thuần, không đọc đồng hồ, không ghi nhật ký. Bảng quyết định ở data-model.md mục 2.4. Bên gọi
(`CommandCenter._retriage()`) ghi cờ trả về vào dữ liệu kèm của bản ghi `TRIAGE`. Kiểm thử:
`backend/tests/test_state_machine.py::test_keep_p1_floor_unit` (mới).

## 3. Vùng hoạt động

```python
# backend/src/cuunan/domain/models.py (mới, GĐ0)
class OperatingArea:  # giá trị bất biến
    boxes: tuple[tuple[float, float, float, float], ...]
    buffer_km: float
    label: str
    def contains(self, lat: float, lon: float) -> bool: ...
    def distance_km(self, lat: float, lon: float) -> float: ...

OPERATING_AREA_KEY = "operating_area"  # khóa trong ngữ cảnh kiểm tra của Pydantic

# backend/src/cuunan/config.py (mới, GĐ0)
class Settings:
    operating_bbox: list[tuple[float, float, float, float]]
    operating_buffer_km: float
    def operating_area(self) -> OperatingArea | None: ...  # None khi operating_bbox rỗng
```

Cách dùng ở nơi dựng hợp đồng:

```python
area = settings.operating_area()
ctx = {OPERATING_AREA_KEY: area} if area is not None else {}
loc = Location.model_validate({"lat": lat, "lon": lon, "resolution": "toa_do", "confidence": 0.9}, context=ctx)
```

| Bảo đảm | Kiểm thử |
|---|---|
| Tọa độ ngoài vùng (đã nới biên) → `ValidationError` có cụm "hỏi lại người dân" | `backend/tests/test_models.py::test_out_of_area_coordinates_rejected_with_ask_back` (mới) |
| Tọa độ trong vùng → hợp lệ | như trên |
| Không truyền ngữ cảnh → chỉ kiểm khung lãnh thổ như cũ | `backend/tests/test_models.py::TestLocation::test_outside_vietnam_rejected` |

## 4. Hàm theo thời gian

```python
def p1_overdue(incident: Incident, now: datetime, minutes: int) -> bool: ...    # I4
def should_go_stale(incident: Incident, now: datetime, hours: float) -> bool: ...  # I5
```

Không đổi chữ ký. Bên gọi chịu trách nhiệm chống cảnh báo lặp và gọi `transition()` khi `should_go_stale()`
đúng. Kiểm thử: `backend/tests/test_state_machine.py::test_i4_p1_overdue`,
`::test_i5_stale_only_for_relative_reports`, `backend/tests/test_center_flow.py::test_p1_overdue_alert_fires_once` (mới).
