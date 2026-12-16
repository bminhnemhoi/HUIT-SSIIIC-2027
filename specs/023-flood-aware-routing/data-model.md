# Mô hình dữ liệu (Phase 1): F23 — Định tuyến tránh đa giác ngập

**Ngày**: 2026-12-10 · **Spec**: [spec.md](./spec.md) · **Nghiên cứu**: [research.md](./research.md)

Hợp đồng đặt ở `backend/src/cuunan/domain/models.py` (Pydantic v2, lớp `Strict`) trừ khi ghi khác. Trường mới đều có
giá trị mặc định để không làm vỡ bên tiêu thụ hiện có (`web/src/lib/api/types.ts`, nhật ký, phát lại). Thay hợp đồng
là thay giao diện công khai: cùng thay đổi phải sinh lại kiểu web (`pnpm gen:api`) và cập nhật kiểm thử hợp đồng
(hiến pháp nguyên tắc II).

## 1. `ClosurePolygon` (mới)

Một đa giác mà tuyến đường bộ phải tránh.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `closure_id` | `str` | Duy nhất trong lớp; vùng do người vẽ có dạng `cl-<hex10>` |
| `kind` | `Literal["vung_ngap", "nguoi_ve"]` | `vung_ngap` lấy từ lớp vùng ngập lưu sẵn; `nguoi_ve` do người vẽ |
| `rings` | `list[list[tuple[float, float]]]` | Vòng ngoài trước, lỗ sau; kinh độ trước vĩ độ; mỗi vòng ≥ 4 điểm và khép kín |
| `source` | `str` | Ví dụ `synthetic`, `copernicus-ems`, `nguoi_ve` |
| `depth_class` | `str \| None` | Theo bảng `depth_classes` của lớp vùng ngập |
| `captured_at` | `datetime \| None` | Thời điểm dữ liệu (ảnh vệ tinh, lúc vẽ) |
| `drawn_by` | `str \| None` | Mã người vẽ; bắt buộc khi `kind = nguoi_ve` |
| `reason` | `str \| None` | Bắt buộc khi `kind = nguoi_ve`; đã qua bộ che dữ liệu cá nhân trước khi lưu. Bộ che hiện chỉ bắt số di động (`redact_phones`), chưa bắt số máy bàn và tên người (khoảng trống của F06, F18), nên `reason` không bao giờ ra API đọc hay nhật ký |

**Validator ngữ nghĩa**:

- Vòng khép kín (điểm đầu bằng điểm cuối), không tự cắt (kiểm giao đoạn–đoạn giữa các cạnh không kề nhau).
- Mọi đỉnh nằm trong khung vùng hoạt động của tỉnh (dùng chung với F01 và F14); đỉnh ngoài khung, hoặc cặp tọa độ trông
  như bị đảo (vĩ độ > 90 hay kinh độ < 100 ở Việt Nam), thì từ chối với lời nhắn tiếng Việt.
- `kind = nguoi_ve` mà thiếu `drawn_by` hoặc `reason` thì từ chối.

## 2. `ClosureLayer` (mới)

Lớp chặn đường đang áp dụng. Bất biến: mọi thay đổi sinh một đối tượng mới (không sửa tại chỗ).

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `layer_id` | `str` | Ví dụ `lop-chan-S1` |
| `polygons` | `tuple[ClosurePolygon, ...]` | Sắp theo `closure_id` |
| `content_hash` | `str` | `sha256` hex của JSON chuẩn hóa (tọa độ làm tròn 6 chữ số, khóa sắp xếp, kèm `source`, `depth_class`, `kind`) |
| `flood_source_version` | `str` | Định danh của tệp vùng ngập gốc, chỉ để hiển thị |
| `created_at` | `datetime` | Lúc tạo phiên bản |

**Validator ngữ nghĩa**: `content_hash` phải bằng giá trị tính lại từ `polygons` (không nhận giá trị từ ngoài).

**Hàm** (ở `backend/src/cuunan/geo/closures.py`, không ở hợp đồng):

- `snapshot() -> str`: `f"{layer_id}@{content_hash[:12]}"`; lớp rỗng trả `"chưa áp dụng vùng ngập: lớp chặn rỗng"`.
- `crosses(line, tol_m=5.0) -> bool`: đường gấp khúc có điểm chung với phần trong của đa giác nào không, kể cả chạm mép
  trong dung sai.
- `containing(lat, lon) -> ClosurePolygon | None`.
- `access_point(origin, dest, back_off_m=30.0) -> tuple[float, float] | None`: điểm trên mép đa giác chứa `dest`, lùi
  ra ngoài, theo hướng từ `origin`.

## 3. `Assignment` (đã có; thêm trường)

| Trường | Kiểu | Đã có / mới | Ràng buộc |
|---|---|---|---|
| `incident_id`, `team_id`, `mode`, `eta_minutes` | — | đã có | `eta_minutes > 0` |
| `route_ref` | `str \| None` | đã có, đổi nghĩa | Mã tham chiếu `route:<plan_id>:<incident_id>:<team_id>`, KHÔNG chứa hình học. Sửa chú thích ở `models.py:256` |
| `route_source` | `Literal["tranh_ngap", "uoc_luong", "mat_nuoc", "bang_luu_san"]` | mới | Mặc định `uoc_luong` |
| `access_point_only` | `bool` | mới | Mặc định `False`; `True` khi sự vụ nằm trong vùng ngập và tuyến đường bộ dừng ở mép |
| `crosses_closure` | `bool` | mới | Mặc định `False`; chỉ được `True` khi `route_source = uoc_luong` |

**Validator ngữ nghĩa**:

- `route_source = tranh_ngap` thì `route_ref` khác `None` và `mode != ca_no`.
- `mode = ca_no` thì `route_source ∈ {mat_nuoc, uoc_luong}`.
- `crosses_closure = True` chỉ khi `route_source = uoc_luong`.
- `access_point_only = True` chỉ khi `mode != ca_no`.

## 4. `DispatchPlan` (đã có; đổi nghĩa một trường, thêm một trường)

| Trường | Đã có / mới | Ràng buộc |
|---|---|---|
| `closures_snapshot` | đã có | Bằng `ClosureLayer.snapshot()` của lớp đã áp dụng, hoặc bắt đầu bằng `chưa áp dụng vùng ngập` kèm lý do. Chỉ mang phiên bản lớp chặn; ghi chú nguồn thời gian nằm ở `travel_time_source` của F14. Không bao giờ mang `@<hash>` khi lớp chặn không được áp dụng (`CUUNAN_ROUTER=none` hoặc bộ định tuyến không trả lời cho cặp nào) |
| `closures_changed` | mới (`bool`, mặc định `False`) | Đặt `True` khi lớp chặn đổi sau lúc lập phương án; chỉ để hiển thị, không đổi lệnh |
| `fallback_pairs` | mới (`int`, mặc định `0`) | Số cặp đội–sự vụ dùng ước lượng vì bộ định tuyến không trả lời |
| `unassigned` | đã có | Lý do "không đội nào tới được" nằm trong bảng lý do mà F14 thêm (`unassigned_reasons`, mới ở F14) |

**Validator ngữ nghĩa**: nếu có lệnh `route_source = tranh_ngap` thì `closures_snapshot` phải chứa `@`; nếu
`closures_snapshot` bắt đầu bằng `chưa áp dụng vùng ngập` thì không lệnh nào được `tranh_ngap`.

**Ba trường hợp**:

| Tình huống | `closures_snapshot` | `fallback_pairs` |
|---|---|---|
| Lớp chặn áp dụng, mọi cặp đường bộ có tuyến (kể cả phương án chỉ có ca nô) | `lop-chan-S1@<12 ký tự>` | 0 |
| Lớp chặn áp dụng, một số cặp quá hạn | `lop-chan-S1@<12 ký tự>` | > 0; các lệnh đó `route_source = uoc_luong`, có thể `crosses_closure` |
| Bộ định tuyến không trả lời cho cặp nào, hoặc `CUUNAN_ROUTER=none` | `chưa áp dụng vùng ngập: <lý do>` | số cặp đường bộ |

## 5. `RouteGeometry` (mới; ở `backend/src/cuunan/dispatch/routes.py`)

Không phải hợp đồng bàn giao giữa các bước; là bản ghi trong kho tuyến.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `route_ref` | `str` | Khóa |
| `plan_id`, `incident_id`, `team_id` | `str` | Khớp lệnh |
| `mode` | `TeamMode` | — |
| `route_source` | như `Assignment` | — |
| `line` | `list[tuple[float, float]]` | Kinh độ, vĩ độ; ≥ 2 điểm |
| `length_m`, `duration_s` | `int` | > 0 |
| `closures_snapshot` | `str` | Bằng của phương án |
| `geometry_hash` | `str` | `sha256` của `line` đã làm tròn 6 chữ số |

**Validator ngữ nghĩa**: với `route_source = tranh_ngap`, `ClosureLayer.crosses(line) is False` trên đúng phiên bản
`closures_snapshot`; vi phạm thì không lưu và cặp đó rơi về dự phòng có cờ.

## 6. Bản ghi nhật ký (`DecisionLogEntry`, đã có)

| `action` | Tác nhân | `payload` bắt buộc | Không được có |
|---|---|---|---|
| `CLOSURE:THEM` | người (`truc_xa`, `chi_huy`) | `closure_id`, `layer_id`, `content_hash_before`, `content_hash_after`, `reason_hash` | Tọa độ đa giác, lý do thô |
| `CLOSURE:GO` | người (`truc_xa`, `chi_huy`) | như trên | như trên |
| `PLAN:DE_XUAT` (F14, đã có) | hệ thống | thêm `closures_snapshot`, mỗi lệnh có `route_ref`, `route_source`, `geometry_hash`, `access_point_only`, `crosses_closure` | Tọa độ, hình học |

Lý do thô của vùng chặn nằm trong kho lớp chặn (sau bộ che); nhật ký chỉ có băm, đúng nguyên tắc VI.

Vùng chặn do người vẽ được ghi thêm (chỉ nối thêm) vào `backend/.state/closures.jsonl` và nạp lại lúc khởi động
(FR-019, T043). Nạp lỗi thì lớp chặn mang cờ chưa khôi phục và `closures_snapshot` ghi phiên bản thực dùng.

## 7. Trạng thái

F23 không thêm trạng thái sự vụ và không gọi `transition()`. Lớp chặn có vòng đời riêng, chỉ có thêm và gỡ:

```text
lớp v(n) --[người thêm vùng chặn, có lý do]--> lớp v(n+1)   (CLOSURE:THEM)
lớp v(n) --[người gỡ vùng chặn, có lý do]-->   lớp v(n+1)   (CLOSURE:GO)
hệ thống: chỉ được gợi ý, không chuyển phiên bản
```

## 8. Cấu hình (`backend/src/cuunan/config.py`, biến `CUUNAN_*`)

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `CUUNAN_ROUTER` | `none` | `none` hoặc `valhalla`; `none` giữ hành vi GĐ0 |
| `CUUNAN_ROUTER_URL` | `http://127.0.0.1:8002` | Dịch vụ định tuyến cục bộ |
| `CUUNAN_ROUTER_TIMEOUT_S` | `2.0` | Thời hạn mỗi lượt [Mục tiêu] |
| `CUUNAN_CLOSURE_TOLERANCE_M` | `5.0` | Dung sai chạm mép [Mục tiêu] |
| `CUUNAN_BOAT_SPEED_KMH` | `12.0` | Tốc độ ca nô [Mục tiêu] |
