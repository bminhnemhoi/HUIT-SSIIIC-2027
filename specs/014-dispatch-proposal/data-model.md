# Mô hình dữ liệu (Phase 1): F14 — Đề xuất điều động và cổng phê duyệt

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Plan**: [plan.md](./plan.md)

Mọi mô hình nằm ở `backend/src/cuunan/domain/models.py` và kế thừa `Strict` (cấm trường lạ), trừ chỗ ghi khác.
Trường đánh dấu **(mới)** là trường F14 thêm; giai đoạn ghi trong ngoặc. Kiểu TypeScript ở
`web/src/lib/api/types.ts` sinh lại bằng `pnpm gen:api` sau mỗi thay đổi.

## DispatchPlan (đã có, `models.py:259-280`)

| Trường | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `plan_id` | str | mặc định `plan-xxxxxxxxxx` | |
| `solver` | `"vroom"` \| `"greedy"` | | `greedy` = phương án dự phòng, nhãn "phương án dự phòng" trên giao diện |
| `solver_version` | str | | ví dụ `pyvroom-x.y.z+gio-toi-2`: phiên bản VROOM, rồi phiên bản bước sửa theo giờ tới nơi (research.md, quyết định 6) |
| `objective` | Literal | | GĐ0 đổi ý nghĩa thành "ưu tiên theo bậc" (research.md, quyết định 1); giá trị chuỗi có thể giữ để không vỡ hợp đồng |
| `closures_snapshot` | str | | GĐ0: mang ghi chú nguồn thời gian (`MATRIX_NOTE`); GĐ1: phiên bản lớp ngập (F23) |
| `assignments` | list[`Assignment`] | | |
| `support_assignments` **(mới, GĐ1, T027)** | list[`Assignment`] | mỗi lệnh trỏ tới sự vụ đã có lệnh chính; đội hỗ trợ không có lệnh nào khác trong phương án | đội hỗ trợ của sự vụ đông hơn sức chứa đội chính (AC-F14-15) |
| `unassigned` | list[str] | | mã sự vụ chưa có đội |
| `unassigned_reasons` **(mới, GĐ0)** | dict[str, `UnassignedReason`] | khóa trùng đúng tập `unassigned` | lý do cho từng sự vụ |
| `travel_time_source` **(mới, GĐ1)** | str | không rỗng | ví dụ `uoc-luong-duong-chim-bay-x1.4`, `bang-theo-duong:s1-2026.12` |
| `explanation` **(mới, GĐ1, T032)** | `PlanExplanation` \| None | không tham gia băm đề xuất và duyệt, không vào nhật ký | có ngay khi phương án ra; `None` chỉ khi viết lời bị lỗi |
| `status` | `DE_XUAT` \| `DA_DUYET` \| `TU_CHOI` | | |
| `approver_id` | str \| None | bắt buộc khi khác `DE_XUAT` (đã có) | |
| `created_at` | datetime | | |

**Validator ngữ nghĩa**:
- Đã có: `DA_DUYET` hoặc `TU_CHOI` phải có `approver_id`; phương án `greedy` không giao một đội cho hai sự vụ.
- Mới (GĐ0): tập khóa của `unassigned_reasons` bằng tập `unassigned`; không sự vụ nào vừa có lệnh vừa chưa có đội.
- Mới (GĐ1): một đội không có tổng số người chở vượt sức chứa nhân số chuyến.
- Mới (GĐ1, T027): lệnh hỗ trợ chỉ trỏ tới sự vụ đã có lệnh chính; mỗi đội hỗ trợ một lệnh, không trùng đội của lệnh chính.

## UnassignedReason (mới, GĐ0, enum ở `enums.py`)

| Giá trị | Nhãn tiếng Việt trên giao diện | Khi nào |
|---|---|---|
| `THIEU_DOI` | "thiếu đội" | đủ điều kiện nhưng không còn đội rảnh, hoặc bị P1 khác chiếm |
| `NGOAI_DIA_BAN` | "ngoài địa bàn, cần kiểm lại vị trí" | tọa độ ngoài vùng hoạt động (F01) |
| `NGOAI_TAM_VOI` | "ngoài tầm với của đội xã" | mọi đội rảnh cách quá `dispatch_max_km` |
| `THIEU_KY_NANG` (GĐ1) | "thiếu đội đủ kỹ năng" | không đội rảnh nào có kỹ năng, phương tiện cần thiết |

## Assignment (đã có, `models.py:251-256`)

| Trường | Kiểu | Ràng buộc | Ghi chú |
|---|---|---|---|
| `incident_id`, `team_id`, `mode` | | | |
| `eta_minutes` | float | > 0 | luôn hiển thị là "ước tính" |
| `route_ref` | str \| None | | GĐ1, F23 |
| `people_total` **(mới, GĐ0)** | int \| None | ≥ 1 | số người thật của sự vụ, không cắt |
| `people_carried` **(mới, GĐ1, T027)** | int \| None | ≥ 1, ≤ `people_total`; bộ giải giữ ≤ `capacity` của đội | chỉ có khi sự vụ được tách (lệnh chính và mọi lệnh hỗ trợ); `None`: đội nhận cả sự vụ |
| `capacity_warning` **(mới, GĐ0)** | str \| None | | ví dụ "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20" |

## Incident (F01, thêm một trường cho T027)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `support_team_ids` **(mới, GĐ1)** | list[str] | đội hỗ trợ đã được duyệt cùng lệnh chính. Lệnh chính (`assigned_team_id`) vẫn là lệnh duy nhất chạy máy trạng thái; đội hỗ trợ bận khi sự vụ ở `ASSIGNED`, `EN_ROUTE`, `BLOCKED` và rảnh lại cùng lệnh chính. Về hàng chờ thì xóa; đã an toàn thì giữ để biết ai đã đi |

## PlanDecision (đã có, `service/center.py:86-88`, kế thừa `BaseModel`)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `approve` | list[str] | mã sự vụ được duyệt; còn lại về `TRIAGED` |
| `note` | str | ghi chú của người chỉ huy, vào nhật ký |
| `swaps` **(mới, GĐ1)** | dict[str, str] | mã sự vụ → mã đội thay thế; đội phải có thật, `SAN_SANG`, không bị giữ ở phương án `DE_XUAT` khác |
| `seen_version` **(mới, 24/12/2026)** | str \| None | giá trị `version` của phương án người chỉ huy đang xem (`service/plan_version.py`); khác bản đang có thì 409; trống thì không kiểm |

## PlanExplanation (mới, GĐ1, T032: `models.py`, `dispatch/explain.py`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `text_vi` | str | 1 đến 800 ký tự, tiếng Việt có dấu; câu theo mẫu không quá 600 |
| `source` | `live` \| `cached` \| `rules` | hiển thị trên giao diện |
| `model_version` | str | `template` cho câu theo mẫu, tên mô hình cho lời do mô hình viết |
| `cited_ids` | list[str] | mỗi mã phải có trong `assignments`, `support_assignments`, `unassigned` hoặc `held_for_review` (và đội đang giữ) của phương án; sai thì thay bằng mẫu |

Mã được đối chiếu lúc sinh lời, không phải bằng validator của `DispatchPlan`: người chỉ huy đổi đội hoặc chỉ duyệt một phần
thì lời của bản đề xuất được giữ, mở đầu bằng "Lời của bản máy đề xuất, trước khi người chỉ huy sửa:". Còn sự vụ P1, P2
chưa có đội mà phương án không xét (chưa rõ vị trí, chờ xem lại, ở phương án khác) thì lời theo mẫu nói rõ là chưa kể. Khi đang đánh giá độc lập (F13), lời không nêu mức ưu tiên và không hỏi mô hình.

Lời của mô hình chỉ được ghép từ mã, số, P1, P2, lý do có sẵn và các từ trong `ALLOWED_WORDS`; mỗi câu nói về một sự vụ, số
phút và số người phải của chính sự vụ đó, số đếm phải đúng thứ được đếm. Phương án có cảnh báo (thiếu chỗ, vùng ngập, sự vụ
chưa kể) thì không hỏi mô hình, vì lời của mô hình sẽ làm mất cảnh báo.

## HandoverCard (mới, GĐ1)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `incident_id` | str | sự vụ có thật |
| `target` | `115` \| `114` \| `113` \| `UBND_XA` | thuộc bảng chuyển đúng nơi đã duyệt (`data/reference/handover_targets.json`) |
| `summary_vi` | str | vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy; không chứa số điện thoại người báo |
| `handed_over_by` | str \| None | mã người bấm "Đã chuyển"; chỉ có trong câu trả lời của chính lần bấm đó |
| `at` | datetime \| None | như trên |
| `handed_over` | list[HandoverRecord] | mọi lần đã chuyển của sự vụ (`target`, `target_name_vi`, `handed_over_by`, `at`), đọc từ nhật ký, cũ trước mới sau. Người trực khác mở thẻ thấy 115 đã được gọi nên không gọi lại (25/12/2026) |

## Cấu hình (`backend/src/cuunan/config.py`)

| Khóa | Mặc định | Ghi chú |
|---|---|---|
| `dispatch_max_km` **(mới, GĐ0)** | 80 `[Mục tiêu]` | ngưỡng tầm với; biến môi trường `CUUNAN_DISPATCH_MAX_KM` |

Vùng hoạt động không có khóa cấu hình riêng: F14 đọc `OperatingArea` của F01 (`geo/area.py`, dựng từ
`operating_provinces`, không biên đệm; D7 ở specs/README.md mục 8.1).

## Trạng thái đội (`TeamStatus`)

- `SAN_SANG` → `DANG_LAM_NHIEM_VU`: khi người chỉ huy duyệt lệnh (đã có, `center.py:700-706`).
- `DANG_LAM_NHIEM_VU` → `SAN_SANG`: chỉ khi không còn sự vụ `ASSIGNED` hoặc `EN_ROUTE` giao cho đội (GĐ0 sửa,
  research.md quyết định 4).

## Chuyển trạng thái sự vụ do F14 gây ra

| Từ | Sang | Tác nhân | Bản ghi nhật ký |
|---|---|---|---|
| `TRIAGED` | `PROPOSED` | hệ thống (bộ giải) | `STATE:TRIAGED->PROPOSED` |
| `PROPOSED` | `ASSIGNED` | `chi_huy` | `STATE:PROPOSED->ASSIGNED` |
| `PROPOSED` | `TRIAGED` | `chi_huy` | `STATE:PROPOSED->TRIAGED` |
| `TRIAGED` | `ESCALATED` | `chi_huy` (GĐ1) | `STATE:TRIAGED->ESCALATED` |
| `ESCALATED` | `TRIAGED` | `chi_huy` (GĐ1; chuyển mới của F01, lệnh của F13; F14 chỉ xét lại ở lần đề xuất sau) | `STATE:ESCALATED->TRIAGED` |

## Bản ghi nhật ký

| `action` | Trường trong `payload` | Thay đổi |
|---|---|---|
| `PLAN:DE_XUAT` | `requested_by`, `solver`, `assignments`, `unassigned`, `matrix` | thêm `unassigned_reasons` (GĐ0); `travel_time_source` (GĐ1); `same_team_again`: sự vụ phải giao lại cho chính đội đã báo không tiếp cận được (GĐ1) |
| `PLAN:DA_DUYET`, `PLAN:TU_CHOI` | `approved`, `note` | thêm `swaps` và bản đề xuất gốc (GĐ1) |
| `HANDOVER` (mới, GĐ1) | `incident_id`, `target`, `handed_over_by` | |
