# Mô hình dữ liệu (Phase 1): F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Nghiên cứu**: [research.md](./research.md)

Tệp chính: `backend/src/cuunan/domain/enums.py`, `backend/src/cuunan/domain/models.py`,
`backend/src/cuunan/domain/state_machine.py`, `backend/src/cuunan/config.py`. "(mới)" là phần chưa có trong mã
ở commit `f79e2cc`.

## 1. Giá trị và thực thể mới hoặc thay đổi

### 1.1 `OperatingArea` (mới, GĐ0)

Giá trị bất biến (`@dataclass(frozen=True, slots=True)` hoặc `Strict` với `frozen=True`) trong `domain/models.py`.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `boxes` | `tuple[tuple[float, float, float, float], ...]` | mỗi khung `(lat_min, lat_max, lon_min, lon_max)`; `lat_min < lat_max`, `lon_min < lon_max`; cả khung nằm trong `VN_LAT`, `VN_LON` (`models.py:36-37`); ít nhất một khung |
| `buffer_km` | `float` | `0 ≤ buffer_km ≤ 50` |
| `label` | `str` | tên hiển thị, ví dụ "Đắk Lắk"; dùng trong thông điệp lỗi |

Phương thức: `contains(lat, lon) -> bool` (đúng nếu điểm nằm trong ít nhất một khung đã nới biên);
`distance_km(lat, lon) -> float` (khoảng cách xấp xỉ tới khung gần nhất, 0 nếu ở trong; chỉ dùng để ghi nhật
ký, làm tròn tới km).

### 1.2 `Settings` (thay đổi, GĐ0)

| Trường | Mặc định | Ghi chú |
|---|---|---|
| `operating_bbox` (mới) | `[(12.15, 13.75, 107.45, 109.50)]` [Mục tiêu] | khung tỉnh Đắk Lắk sau sắp xếp; biến môi trường `CUUNAN_OPERATING_BBOX` dạng JSON; danh sách rỗng nghĩa là chưa cấu hình vùng (chỉ kiểm khung lãnh thổ) |
| `operating_buffer_km` (mới) | `10.0` [Mục tiêu] | biên đệm |
| `p1_escalation_minutes` | `30` | T của I4; giữ ở GĐ0 (research.md R-07) |
| `stale_after_hours` | `6.0` | X của I5 |

`Settings.operating_area() -> OperatingArea | None` (mới; `None` khi `operating_bbox` rỗng, bên gọi khi đó không truyền ngữ cảnh). `operating_provinces` (`config.py:55`) giữ nguyên, dùng
cho lọc kết quả giải địa chỉ theo tên.

### 1.3 `Location` và `ExtractedRequest` (thay đổi, GĐ0)

Thêm vào validator sau sẵn có (`models.py:92-100` và `:134-142`):

- Đọc `info.context` (kiểu `ValidationInfo`); nếu có khóa `operating_area` và có `lat`, `lon` thì
  `area.contains(lat, lon)` phải đúng, sai thì `ValueError("tọa độ ngoài địa bàn hoạt động ({label}): hỏi lại người dân, không tự đoán")`.
- `ExtractedRequest` kiểm cùng điều kiện cho `location` lồng bên trong (ngữ cảnh được Pydantic truyền xuống
  mô hình con; kiểm lại ở mô hình cha để thông điệp có tên trường `location`).
- Không có ngữ cảnh: giữ kiểm tra khung lãnh thổ hiện có. Mọi kiểm thử cũ không đổi kết quả (tọa độ dùng trong
  `backend/tests/` đều nằm trong khung Đắk Lắk; đã rà ngày 10/12/2026).

### 1.4 `Incident` (thay đổi)

| Thay đổi | Giai đoạn | Chi tiết |
|---|---|---|
| `state` mặc định `RECEIVED` | GĐ0 | `models.py:200`; `new_incident()` bỏ `state=CLUSTERED` (`fusion/dedup.py:236`) |
| khóa gán `state` lúc chạy | GĐ1 | `__setattr__` từ chối khóa `state` khi cờ nội bộ của `transition()` chưa bật; thông điệp "AG5: chỉ hàm chuyển trung tâm được đổi trạng thái" |
| kiểm tra ngữ nghĩa | GĐ1 | `last_update_at ≥ first_reported_at`; `assigned_team_id` có giá trị khi và chỉ khi trạng thái thuộc `{ASSIGNED, EN_ROUTE, BLOCKED}` hoặc đã từng giao (kiểm ở `transition()` thay vì validator, vì dữ liệu nạp lại từ kho có thể ở trạng thái trung gian) |

### 1.5 `TriageDecision` (không đổi trường)

`keep_p1_floor()` (mới, GĐ0) trả bản sao hợp lệ của quyết định cũ; mọi bản sao đi qua `model_copy(update=...)`
rồi `model_validate(...)` lại để không lách validator (Pydantic không kiểm khi `model_copy`).

## 2. Máy trạng thái

### 2.1 Bảng chuyển và tác nhân được phép

Trước PR #46 bảng có 24 dòng đầu (`state_machine.py:19-36` ở `f79e2cc`). PR #46 (D3, merge `756a361`) thêm dòng 25
`ESCALATED → PROPOSED` và dòng 26 `ESCALATED → RESOLVED` ngay ở GĐ0, khớp số thứ tự của tài liệu kiến trúc trên nhánh
tích hợp. `ESCALATED → TRIAGED` là đề xuất GĐ1 ở bảng 2.1b, T036 quyết. Cột "GĐ0 kiểm" là điều kiện `check_invariants()`
kiểm ở GĐ0; cột "GĐ1: tác nhân được phép" là nội dung `ALLOWED_ACTORS` (R-09).
"Người (mọi vai trò)" nghĩa là `ActorKind.HUMAN` với vai trò bất kỳ trong `truc_xa`, `chi_huy`, `doi_truong`,
`quan_tri`. `MODEL` không có ở dòng nào.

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

#### 2.1b Dòng đề xuất, chưa có trong `ALLOWED`

Khi gộp, mỗi dòng nhận số thứ tự nối tiếp dòng cuối của bảng hiện hành; tài liệu kiến trúc sửa số chuyển trong cùng
thay đổi.

| Từ | Sang | Giai đoạn | Tác nhân được phép | Nơi gọi dự kiến |
|---|---|---|---|---|
| `ESCALATED` | `TRIAGED` | GĐ1, T036 quyết có thêm hay không (D3) | người `chi_huy` | endpoint trả về hàng chờ |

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

### 2.3 Hàm theo thời gian (không đổi)

- `p1_overdue(incident, now, minutes)`: P1, trạng thái không thuộc `{ASSIGNED, EN_ROUTE, ESCALATED, RESOLVED}`,
  quá `minutes` kể từ `first_reported_at`.
- `should_go_stale(incident, now, hours)`: ở `TRIAGED`, mọi tin do người thân báo hộ, quá `hours` kể từ lần
  xác nhận cuối hoặc cập nhật cuối.
- Chống cảnh báo lặp nằm ở `CommandCenter.tick()` (`store.alerts_sent`, `center.py:764-765`), không ở lõi miền.

### 2.4 Hàm mới `keep_p1_floor()` (GĐ0)

Vào: `old: TriageDecision | None`, `new: TriageDecision`. Ra: `(decision, kept: bool)`.

| Điều kiện | Kết quả |
|---|---|
| `old` là `None` hoặc `old.category != P1` | `(new, False)` |
| `new.category == P1` | `(new, False)` |
| `new.decided_by == HUMAN` | `(new, False)` (người đã quyết qua POL-001) |
| còn lại | `(old` với `urgency`, `credibility`, `criteria`, `evidence_ids` của `new`, `rationale_vi` chứa nguyên cụm "hệ thống đề xuất hạ mức, chờ người quyết" (câu bắt buộc của AC-F01-14), kèm mức tính lại {new.category}, `True)` |

## 3. Bản ghi nhật ký mới hoặc thay đổi

| Hành động | Tác nhân | Dữ liệu kèm | Giai đoạn |
|---|---|---|---|
| `TRIAGE` (sẵn có) | hệ thống | thêm `kept_p1_floor: bool`, `proposed: "P2" \| "P3" \| "CHO_NGUOI_DUYET" \| null` | GĐ0 |
| `ALERT:P1_KHONG_DU_DOI` (mới, F01 ghi ở `step_propose()`, T010; đã có từ PR #46, hàm `_alert_p1_no_team()`) | hệ thống, `actor_id = "dieu-dong"` | `plan_id`, `state` (trạng thái sự vụ lúc cảnh báo; không ghi mức vì cảnh báo chỉ phát cho P1). Tên cảnh báo theo D2, được đề nghị cho F03 trong góp ý duyệt PR #7 | GĐ0 |
| `EXTRACT` (sẵn có) | hệ thống hoặc mô hình | thêm `out_of_area: bool`, `out_of_area_km: int \| null` (không chép tọa độ) | GĐ0 |
| `STATE:TRIAGED->ESCALATED` | người `chi_huy` | `reason`, `role` (như mọi chuyển) | GĐ1 (endpoint) |
| `STATE:ESCALATED->TRIAGED`, `STATE:ESCALATED->RESOLVED` | người | `reason`, `role` | GĐ1 |

## 4. Kiểm kê 15 hợp đồng (AC-F01-25)

| # | Hợp đồng của hiến pháp | Lớp trong mã | Cấm trường lạ | Kiểm tra ngữ nghĩa hiện có | Việc còn lại (GĐ1) |
|---|---|---|---|---|---|
| 1 | `RawMessage` | `RawMessage` (`models.py:60`) | có | thời điểm phải có múi giờ (72-77) | thêm kiểm thử sai nghĩa |
| 2 | `ExtractedRequest` | `ExtractedRequest` (112) | có | thiếu vị trí, mâu thuẫn an toàn (134-142) | GĐ0: vùng hoạt động |
| 3 | `Location` (thành phần) | `Location` (80) | có | cặp tọa độ, khung lãnh thổ, độ phân giải (92-100) | GĐ0: vùng hoạt động |
| 4 | `EvidenceItem` | `EvidenceItem` (148) | có | kết quả gọi lại (157-161) | — |
| 5 | `VerifiedIncident` | `Incident` (194) | có | chưa | `last_update_at ≥ first_reported_at` |
| 6 | `TriageDecision` | `TriageDecision` (164) | có | luật tính mạng, lý do của người, từ chối tự quyết (182-191) | — |
| 7 | `Team` | `Team` (233) | có | tọa độ trong lãnh thổ (244-248) | thêm kiểm thử sai nghĩa |
| 8 | `Assignment` | `Assignment` (251) | có | chưa (chỉ ràng buộc cấu trúc `eta_minutes > 0`) | mã đội và mã sự vụ không rỗng; phương tiện khớp loại phương tiện của đội (kiểm cùng `DispatchPlan`) |
| 9 | `DispatchPlan` | `DispatchPlan` (259) | có | người duyệt khi đã quyết, phương án dự phòng không giao trùng đội (273-280) | — |
| 10 | `CitizenMessage` | `CitizenMessage` (286) | có | chưa | có mã mẫu tin đã duyệt; không có số điện thoại thô |
| 11 | `ProposedAction` | `ProposedAction` (295) | có | chưa | `GIAO_NHIEM_VU`, `DOI_MUC_UU_TIEN`, `DAT_TRANG_THAI` phải có `incident_id`; tác nhân người phải có `actor_role` |
| 12 | `PolicyVerdict` | `PolicyVerdict` (313) | có | chưa | `rule_id` có dạng `POL-` và ba chữ số; `reason_vi` không rỗng |
| 13 | `DecisionLogEntry` | `DecisionLogEntry` (319) | có | chưa | `prev_hash`, `hash` là 64 ký tự thập lục phân |
| 14 | `SitRep` | chưa có (F17) | — | — | F17 thêm; F01 chỉ kiểm kê |
| 15 | `CAPAlert` | chưa có (F17) | — | — | F17 thêm; F01 chỉ kiểm kê |

Ghi chú: tên ràng buộc ở cột cuối là đề xuất; Vai B chốt khi làm T044, T045 dựa trên trường thật của từng lớp.
