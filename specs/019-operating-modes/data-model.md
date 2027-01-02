# Mô hình dữ liệu (Phase 1): F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Nghiên cứu**: [research.md](./research.md)

Mọi thứ trong tệp này là GĐ1 (User Story 3 đến 6), trừ khi ghi khác. GĐ0 không đổi mô hình dữ liệu.

## 1. `ModeState` (mới, `backend/src/cuunan/modes/state.py`)

Trạng thái chế độ toàn cục trong bộ nhớ của tiến trình. Một thể hiện cho mỗi `CommandCenter`.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `mode` | `OperatingMode` | ONLINE, DEGRADED hoặc OFFLINE; khởi tạo bằng `Settings.mode` |
| `changed_at` | `datetime` | giờ của đồng hồ chung (giờ kịch bản khi đang phát lại) |
| `changed_by` | `str` | dạng `human:<mã>:<vai>` hoặc `system:mode-monitor`; khi khởi động là `system:khoi-dong` |
| `reason` | `str` | lý do đã che; khi khởi động là "chế độ cấu hình khi khởi động" |
| `kind` | `Literal["khoi_dong", "tay", "tu_dong"]` | |
| `upgrade_suggested` | `bool` | GĐ1 User Story 4: bật khi bộ theo dõi thấy mạng ổn định đủ lâu |

Thao tác:

- `get() -> ModeSnapshot`: bản chụp chỉ đọc của các trường trên.
- `compare_and_set(from_mode, to_mode, by, reason, kind) -> bool`: trong khóa; trả `False` và không đổi gì nếu `mode`
  khác `from_mode`.
- Chỉ `ModeService` (mục 5) gọi `compare_and_set`; nơi khác chỉ gọi `get()`.

**Chế độ hiệu lực và ghi chú**: nếu `mode` là ONLINE hoặc DEGRADED mà không có máy khách đám mây, `/health` trả
`mode_note = "không có mô hình đám mây"` và giao diện ghi "ONLINE (không có mô hình đám mây)" (trường hợp biên của spec).

## 2. Lệnh đổi chế độ `ModeChangeRequest` (mới, thân của `POST /api/mode`)

| Trường | Kiểu | Validator |
|---|---|---|
| `from_mode` | `OperatingMode` | bắt buộc; chế độ người bấm đang thấy |
| `to_mode` | `OperatingMode` | bắt buộc |
| `reason` | `str` | 3 đến 300 ký tự sau khi bỏ khoảng trắng; đi qua bộ che chữ tự do của F02 trước khi ghi |

Hợp đồng strict, `extra=forbid`, như các hợp đồng khác trong `backend/src/cuunan/domain/models.py`. Người đổi lấy từ
`ActorDep` (tiêu đề `X-Actor-Id`, `X-Actor-Role` ở bản demo; đăng nhập thật khi F26 xong), không lấy từ thân lệnh.

## 3. Loại hành động `DOI_CHE_DO` (thêm vào `ProposedAction.action`)

| Khóa `payload` | Kiểu | Ghi chú |
|---|---|---|
| `from_mode` | str | chế độ hiện tại |
| `to_mode` | str | chế độ muốn đổi |
| `direction` | `Literal["ha", "nang", "giu"]` | tính bằng thứ hạng OFFLINE 0 < DEGRADED 1 < ONLINE 2 |
| `reason` | str | lý do đã che |

`actor_kind`, `actor_id`, `actor_role` dùng các trường sẵn có của `ProposedAction`. Thêm giá trị vào `Literal` là đổi hợp
đồng: kiểm thử hợp đồng và bảng loại hành động của F18 sửa cùng thay đổi (T012).

## 4. Luật POL-013 — quyền đổi chế độ theo hướng (số đã được F18 xác nhận, `pol_013_mode_change.py`)

Áp dụng khi `action == "DOI_CHE_DO"`; hành động khác trả `None`.

| Tác nhân | Vai | Hạ | Nâng | Giữ nguyên |
|---|---|---|---|---|
| `human` | `truc_xa` | CHO_PHEP | CHAN | CHO_PHEP |
| `human` | `chi_huy` | CHO_PHEP | CHO_PHEP | CHO_PHEP |
| `human` | `quan_tri` | CHO_PHEP | CHO_PHEP | CHO_PHEP |
| `human` | `doi_truong` | CHAN | CHAN | CHAN |
| `human` | không có vai | CHAN | CHAN | CHAN |
| `system` với `actor_id == "mode-monitor"` | — | CHO_PHEP | CHAN | CHO_PHEP |
| `system` với `actor_id == "drill-script"` (GĐ2+), chỉ khi `run_mode == drill` của F35 | — | CHO_PHEP | CHAN | CHO_PHEP |
| `system` với `actor_id == "drill-script"` ngoài phòng diễn tập | — | CHAN | CHAN | CHAN |
| `system` khác, `model` | — | CHAN | CHAN | CHAN |

Thêm: `reason` rỗng hoặc ngắn hơn 3 ký tự sau khi bỏ khoảng trắng → CHAN với mọi tác nhân. Lời từ chối tiếng Việt có
dấu, ví dụ "Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành". Căn cứ ghi ở sổ luật: AG3, AG6.

## 5. Luồng đổi chế độ (`ModeService`, cùng tệp với `ModeState`)

1. Dựng `ProposedAction(DOI_CHE_DO)`, gọi `PolicyEngine.check`. Không phải CHO_PHEP thì dừng; cổng đã ghi `POLICY:*`
   (AC-F19-07); API trả 403.
2. `compare_and_set`. Không khớp `from_mode` thì ghi `MODE:XUNG_DOT`; API trả 409.
3. Khớp thì ghi `MODE:DOI` và phát sự kiện `mode.changed`; API trả 200.

`to_mode == from_mode == mode` hiện tại thì trả 200, không ghi bản ghi, không phát sự kiện.

## 6. Bản ghi nhật ký (`DecisionLogEntry`, không đổi hợp đồng)

| `action` | Tác nhân | `payload` | Khi nào |
|---|---|---|---|
| `MODE:KHOI_DONG` | `system` / `khoi-dong` | `mode`, `mode_note` (có thể rỗng) | `CommandCenter` khởi tạo |
| `MODE:DOI` | người đổi hoặc `system` / `mode-monitor` | `from_mode`, `to_mode`, `kind` (`tay` hoặc `tu_dong`), `reason` | đổi thành công |
| `MODE:XUNG_DOT` | người đổi | `from_mode` gửi lên, `current_mode`, `to_mode` | `from_mode` không khớp |
| `EXTRACT` (đã có) | như hiện tại | thêm khóa `mode` | mỗi tin |

Không bản ghi nào chứa số điện thoại, họ tên, tọa độ; `reason` đi qua bộ che của F02. Chế độ tại một bản ghi bất kỳ là
chế độ của bản ghi `MODE:KHOI_DONG` hoặc `MODE:DOI` gần nhất trước nó (FR-015).

## 7. Khóa cấu hình mới (`backend/src/cuunan/config.py`, tiền tố `CUUNAN_`)

| Khóa | Kiểu | Mặc định | Dùng ở |
|---|---|---|---|
| `mode_probe_url` | `str \| None` | `None` (không dò) | User Story 4 |
| `mode_probe_interval_s` | `float` | 15 [Mục tiêu] | User Story 4 |
| `mode_probe_timeout_s` | `float` | 5 | User Story 4: lời dò quá thời gian này là một lần lỗi (thêm khi cài đặt T020) |
| `mode_probe_failures` | `int` | 3 | User Story 4 (AC-F19-03) |
| `mode_upgrade_stable_min` | `float` | 10 [Mục tiêu] | User Story 4 (AC-F19-14) |
| `degraded_cloud_max_chars` | `int` | 280 [Đã đo: 18/12/2026, chọn từ phân bố độ dài S1 đến S4, research.md R6] | User Story 5 |
| `degraded_local_model` | `str \| None` | `None` (không có mô hình cục bộ: tin dài ở DEGRADED dùng bộ quy tắc) | User Story 5 (T024) |

`mode` giữ nguyên mặc định OFFLINE và chỉ còn nghĩa là chế độ khi khởi động.

## 8. Sự kiện `mode.changed` (luồng `/api/events`)

`data`: `mode`, `from_mode`, `changed_at`, `changed_by`, `kind`, `reason`, `mode_note`. Phát qua `store.emit` như các sự
kiện khác. Giao diện nhận sự kiện thì cập nhật nhãn ngay, không đợi lần hỏi `/health` kế tiếp (5 giây).
