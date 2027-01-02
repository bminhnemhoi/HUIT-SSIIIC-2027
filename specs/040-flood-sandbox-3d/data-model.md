# Mô hình dữ liệu (Phase 1): F40 — Sa bàn 3D nước dâng

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mọi mô hình mới là Pydantic v2 kế thừa `Strict` (`backend/src/cuunan/domain/models.py`), đặt ở gói mới
`backend/src/cuunan/sandbox/`. Đơn vị độ cao trong mọi hợp đồng là **xăng-ti-mét, số nguyên**; mực luôn là bội của bước 10 cm.

## 1. Hợp đồng đã có mà F40 dùng

| Hợp đồng | Chủ | Trường F40 đọc | Ghi chú |
|---|---|---|---|
| `Household` (mới) | F38 | `household_id`, `commune_code`, `thon`, `lat`, `lon`, `location_resolution`, `vulnerable`, `cannot_self_move`, `single_storey` | Chỉ đọc |
| `HouseholdStatus` (mới) | F38 | trạng thái hiện tại theo quy tắc đọc của F38 | Chỉ đọc |
| `ReviewRow` (mới) | F38 | thêm `basis`, `simulated_stage_delta_cm` (mục 2.6) | Đề nghị chủ F38 thêm hai trường |
| Lớp vùng ngập | F22 (mã hiện tại: `FloodLayer` ở `backend/src/cuunan/geo/coords.py:58-90`) | đa giác, `version` | Chỉ đọc |
| Lớp số nhà theo ô | F38 (`building_cell`) | `cell_id`, `buildings` | Chỉ đọc |

## 2. Hợp đồng mới

### 2.1 `SandboxDataset`

Đọc từ `manifest.json` của dữ liệu sa bàn (contracts/sandbox-dataset.md).

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `version` | `str` | Dạng `sb-<ngày dựng YYYYMMDD>-<8 ký tự đầu mã kiểm lưới HAND>` |
| `bbox` | `tuple[float, float, float, float]` | Tây, Nam, Đông, Bắc; trong hộp giới hạn Việt Nam |
| `source_id` | `str` | Khóa trong `data/sandbox/sources.toml` |
| `source_name`, `source_release` | `str` | Ví dụ "Copernicus DEM GLO-30", "2024_1" |
| `licence` | `str` | Phải nằm trong danh sách cho phép của `sources.toml` |
| `attribution` | `str` | Nguyên văn câu ghi nguồn, không rỗng |
| `resolution_m` | `float` | > 0 |
| `vertical_error_cm` | `int` | > 0; là u của khoảng sai số |
| `stream_threshold_km2` | `float` | > 0 |
| `stage_step_cm` | `int` | = 10 |
| `files` | `dict[str, str]` | Tên tệp → mã kiểm SHA-256 |
| `built_at` | `datetime` | Có múi giờ |

### 2.2 `StageBaseline`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `stage_abs_cm` | `int` | ≥ 0, bội 10 |
| `source` | `Literal["lop_ngap", "chua_hieu_chinh", "tram_do_mo_phong"]` | `tram_do_mo_phong` chỉ ở GĐ2+ |
| `flood_layer_version` | `str \| None` | Bắt buộc khi `source = lop_ngap` |
| `fit_iou` | `float \| None` | 0–1; bắt buộc khi `source = lop_ngap` |
| `trusted` | `bool` | `fit_iou ≥ ngưỡng`; luôn `false` với `chua_hieu_chinh` |
| `computed_at` | `datetime` | |

### 2.3 `FloodStageResult`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `stage_abs_cm` | `int` | Bội 10 |
| `delta_cm` | `int` | `stage_abs_cm − baseline.stage_abs_cm`; −100 tới +300 `[Mục tiêu]` |
| `area_km2` | `Band` | |
| `roofs_est` | `Band` | Ước tính theo ô |
| `households` | `Band \| None` | `None` khi chưa có sổ hộ |
| `vulnerable_households` | `Band \| None` | Hộ có `vulnerable` không rỗng hoặc `cannot_self_move` |
| `roof_risk_houses` | `Band \| None` | Nhà một tầng có độ sâu ước tính ≥ 150 cm `[Mục tiêu]` |
| `unknown_households` | `int \| None` | Hộ bị ảnh hưởng ở mực giữa đang "chưa rõ" hoặc "mất liên lạc" |
| `outside_model` | `int` | Hộ ngoài khu vực có dữ liệu |
| `dataset_version` | `str` | |
| `baseline` | `StageBaseline` | |
| `label` | `Literal["mo_phong_uoc_tinh"]` | Luôn có |

`Band` = `{low, mid, high}` cùng kiểu số, validator `low ≤ mid ≤ high`; `low` tính ở `stage_abs_cm − u`, `high` ở
`stage_abs_cm + u`, cả hai làm tròn xuống bước 10 cm và kẹp ở 0.

### 2.4 `HouseholdStage`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `household_id` | `str` | |
| `hand_cm` | `int \| None` | `None` khi ngoài khu vực hoặc ô thiếu dữ liệu |
| `method` | `Literal["nha", "tam_thon", "ngoai_khu_vuc", "thieu_du_lieu"]` | `nha` khi có tọa độ nhà |

Độ sâu ước tính của một nhà ở mực s là `s − hand_cm` khi dương. Giao diện chỉ hiện **lớp độ sâu**, dùng chung tên lớp với lớp
vùng ngập (`duoi_0_5m`, `0_5_1m`, `1_2m`, `tren_2m`), không hiện số xăng-ti-mét (FR-006).

### 2.5 `SimulatedWatch`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `watch_id` | `str` | Duy nhất |
| `commune_code` | `str` | |
| `stage_abs_cm` | `int` | Bội 10 |
| `delta_cm_at_creation` | `int` | Để hiển thị "+X cm" |
| `dataset_version` | `str` | |
| `household_ids` | `list[str]` | Không trùng; có thể rỗng thì không ghi bản ghi (spec mục Trường hợp biên) |
| `created_by` | `str` | Mã người dùng vai `chi_huy` |
| `created_at` | `datetime` | |
| `active` | `bool` | |
| `ended_reason` | `Literal["bi_thay", "bi_xoa", "dong_dot"] \| None` | Bắt buộc khi `active = false` |
| `ended_at` | `datetime \| None` | Cùng có với `ended_reason` |

Bất biến: mỗi `commune_code` có nhiều nhất một bản ghi `active = true` (kiểm ở kho và bằng chỉ mục duy nhất có điều kiện ở
Postgres).

Vòng đời:

```text
(xác nhận bản xem trước) → active
active → ended(bi_thay)   khi chi_huy xác nhận một danh sách mới
active → ended(bi_xoa)    khi chi_huy xóa
active → ended(dong_dot)  khi chi_huy đóng đợt của F38
```

### 2.6 Hai trường thêm vào `ReviewRow` của F38

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `basis` | `Literal["vung_ngap", "mo_phong", "ngoai_anh"]` | Mặc định `vung_ngap` để không đổi hành vi cũ |
| `simulated_stage_delta_cm` | `int \| None` | Bắt buộc khi `basis = mo_phong` |

`reason_vi` của dòng mô phỏng bắt đầu bằng "Theo mô phỏng +X cm · " rồi tới các cờ như dòng thường.

### 2.7 `WatchPreview` (chỉ trả về, không lưu)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `stage_abs_cm`, `delta_cm` | `int` | |
| `to_add` | `int` | Hộ sẽ được chốt |
| `skipped_known` | `int` | Hộ bị ảnh hưởng nhưng đã rõ trạng thái |
| `already_in_review` | `int` | Hộ đã ở hàng rà soát (vùng ngập thật) |
| `dataset_version` | `str` | |
| `preview_token` | `str` | Băm của các trường trên và tập hộ; thao tác ghi phải gửi lại, máy chủ tính lại và từ chối nếu khác |

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`)

| Bảng | Cột chính | Chỉ mục |
|---|---|---|
| `sandbox_watch` | các trường của `SimulatedWatch`; `household_ids` dạng mảng văn bản | Khóa chính `watch_id`; duy nhất `(commune_code) WHERE active` |

GĐ1 chạy được bằng kho trong bộ nhớ (`store/memory.py`); bảng Postgres dùng khi bản công khai chạy Postgres, cùng cách với F38.
Dữ liệu sa bàn không vào CSDL: là tệp trên đĩa, nạp lúc khởi động.

## 4. Tệp dữ liệu

| Tệp | Nội dung | Vào Git? |
|---|---|---|
| `data/sandbox/sources.toml` | Nguồn độ cao, danh sách giấy phép cho phép | Có |
| `data/sandbox/build/manifest.json` | `SandboxDataset` | Không (`.gitignore`); mã kiểm ghi ở `data/sandbox/CHECKSUMS.txt` (có vào Git) |
| `data/sandbox/build/hand_cm.npy`, `hand_transform.json` | Lưới HAND số nguyên 16 bit và phép biến đổi lưới sang tọa độ | Không |
| `data/sandbox/build/cells_hist.npz` | Biểu đồ tích lũy HAND theo ô 200 m | Không |
| `web/public/sandbox/terrain.pmtiles`, `web/public/sandbox/hand.pmtiles` | Ô địa hình và ô HAND (Terrarium, PNG) | Không (`web/.gitignore`, như nền bản đồ của F12) |
| `data/scenarios/S1-dong-dak-lak-2025-11/gauge.json` | Mực trạm đo mô phỏng theo giờ (GĐ2+) | Có |

## 5. Bản ghi nhật ký F40 sinh ra (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Khi nào | Payload |
|---|---|---|
| `SANDBOX:WATCH_CREATED` | Xác nhận danh sách đầu tiên | `watch_id`, `commune_code`, `stage_abs_cm`, `delta_cm`, `dataset_version`, `count` |
| `SANDBOX:WATCH_REPLACED` | Xác nhận danh sách mới khi đã có | như trên, thêm `replaced_watch_id` |
| `SANDBOX:WATCH_CLEARED` | `chi_huy` xóa | `watch_id` |
| `SANDBOX:WATCH_EXPIRED` | Đóng đợt của F38 | `watch_id`, `episode_id` |

Không payload nào chứa tên người, số điện thoại hay tọa độ; danh sách mã hộ nằm ở bản ghi `SimulatedWatch`, không lặp lại trong
nhật ký.
