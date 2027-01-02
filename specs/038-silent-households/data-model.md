# Mô hình dữ liệu (Phase 1): F38 — Người không lên tiếng

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mọi mô hình mới là Pydantic v2 kế thừa `Strict` (`backend/src/cuunan/domain/models.py`), đặt ở gói mới
`backend/src/cuunan/households/`.

## 1. Hợp đồng đã có mà F38 dùng (của F01)

| Hợp đồng | Trường F38 đọc hoặc ghi | Ghi chú |
|---|---|---|
| `Incident` | `incident_id`, `state`, `location`, `triage` | Chỉ đọc; tạo sự vụ kiểm tra qua đường tạo sự vụ chung |
| `ExtractedRequest` | dựng từ hộ (research.md R-03) | `contact_ref = None`, `source = rules` |
| `EvidenceItem` | thêm loại "hồ sơ hộ" | Đề nghị chủ F10 thêm giá trị loại bằng chứng |
| `Vulnerable` | danh sách người yếu thế của hộ | Dùng nguyên enum của F01 |

## 2. Hợp đồng mới

### 2.1 `Household`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `household_id` | `str` | Duy nhất trong xã, dạng `<mã kịch bản hoặc mã xã>-HH-<số>` |
| `commune_code` | `str` | Mã xã mới |
| `thon` | `str` | Tên thôn, tổ |
| `lat`, `lon` | `float \| None` | Cùng có hoặc cùng không; trong hộp giới hạn Việt Nam |
| `location_resolution` | `Literal["nha", "thon"]` | `nha` bắt buộc có tọa độ |
| `members` | `int` | 1–50 |
| `vulnerable` | `list[Vulnerable]` | Không trùng |
| `cannot_self_move` | `bool` | Người nằm liệt, khuyết tật vận động, trẻ sơ sinh |
| `lives_alone` | `bool` | Có người già sống một mình |
| `single_storey` | `bool` | Nhà một tầng |
| `contact_ref` | `str \| None` | Khóa liên lạc, không phải số thô |
| `list_source` | `Literal["tong_hop", "di_doi", "bao_tro"]` | GĐ1 chỉ `tong_hop` |

Validator: không trường nào trông như số điện thoại hay tên người (kiểm bằng biểu thức của `nlp/normalize.py`).

### 2.2 `HouseholdState` và `HouseholdStatus`

```text
HouseholdState = chua_ro | da_so_tan | o_lai_an_toan | can_ho_tro | mat_lien_lac | da_kiem_tra
StatusSource   = mac_dinh | dan_tra_loi | to_truong | diem_so_tan | doi_danh_dau | su_vu_dong | het_han | can_bo | su_vu_mo
```

`su_vu_mo` (thêm khi cài đặt, 18/12/2026): hộ sang `can_ho_tro` vì một sự vụ mở được gắn với hộ (gắn theo khoảng cách,
cán bộ chọn, sự vụ kiểm tra, dời liên kết khi gộp tay). Nguồn này không phải một lần liên lạc với hộ nên không cập nhật
"lần liên lạc cuối" (người báo có thể ở xa).

Khóa chống ghi lặp (contracts/check-incident.md, ý 1): `record_status` với `da_kiem_tra` nguồn `doi_danh_dau` và một
`incident_id` mà sự kiện mới nhất của hộ đã là đúng bộ ba đó thì trả sự kiện cũ, không ghi gì thêm.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `event_id` | `str` | Duy nhất |
| `household_id` | `str` | |
| `state` | `HouseholdState` | |
| `source` | `StatusSource` | |
| `actor_id` | `str` | Người ghi, hoặc `he-thong` |
| `at` | `datetime` | Có múi giờ |
| `expires_at` | `datetime \| None` | Bắt buộc khi `state = o_lai_an_toan`; cấm với trạng thái khác (validator) |
| `incident_id` | `str \| None` | Bắt buộc khi `state = can_ho_tro` |
| `episode_id` | `str` | Đợt |

Trạng thái hiện tại = sự kiện mới nhất của hộ trong đợt; nếu đó là `o_lai_an_toan` đã quá `expires_at` thì đọc ra
`mat_lien_lac` (research.md R-08). Không có sự kiện nào thì `chua_ro`.

Tập "đã rõ" cho độ phủ: `da_so_tan`, `o_lai_an_toan` còn hạn, `can_ho_tro`, `da_kiem_tra`.

Bàn trực ghi tay (US8, `POST /api/households/{id}/status`; cài đặt 18/12/2026) chỉ được các cặp sau; cặp khác trả 422:

| Trạng thái | Nguồn được ghi tay |
|---|---|
| `da_so_tan` | `diem_so_tan`, `to_truong`, `dan_tra_loi`, `can_bo` |
| `o_lai_an_toan` | `to_truong`, `dan_tra_loi`, `can_bo` (409 nếu hộ đang gắn với sự vụ chưa đóng) |
| `mat_lien_lac` | `to_truong`, `can_bo` |
| `chua_ro` | `can_bo` |

`can_ho_tro` chỉ đi kèm một sự vụ (gắn hoặc "đi kiểm tra"); `da_kiem_tra` chỉ do đội ghi qua thẻ (F15); `het_han`,
`su_vu_dong`, `su_vu_mo` là của hệ thống. Người ghi là cán bộ trực; nguồn là nơi tin đến.

### 2.3 `ReviewRow`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `household_id`, `thon`, `members` | | |
| `flags` | `list[str]` | Nhãn tiếng Việt của các cờ |
| `state` | `Literal["chua_ro", "mat_lien_lac"]` | |
| `silent_minutes` | `int` | |
| `reason_vi` | `str` | Ví dụ "Người không tự di chuyển được · nhà một tầng · im lặng 6 giờ 20 phút" |
| `suggestion` | `Literal["goi_xac_minh", "di_kiem_tra"]` | `goi_xac_minh` khi có khóa liên lạc |
| `open_check_incident_id` | `str \| None` | Sự vụ kiểm tra đang mở, nếu có |
| `basis` | `Literal["vung_ngap", "mo_phong", "ngoai_anh"]` | Vì sao hộ có trong hàng. `mo_phong` của F40. `ngoai_anh` (02/01/2027, Claude, Minh chưa rà): hộ ngoài ảnh vệ tinh, đứng cuối hàng, `reason_vi` bắt đầu bằng "Ngoài ảnh vệ tinh, chưa biết có ngập" |

### 2.4 `Coverage`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `known` | `int` | ≤ `in_flood` |
| `in_flood` | `int` | ≥ 0 |
| `outside_image` | `int` | Hộ có tọa độ nằm ngoài vùng phủ của ảnh vệ tinh: chưa biết có ngập hay không. Không vào `in_flood` (F10 AC-F10-16) |
| `ratio` | `float \| None` | `None` khi `in_flood = 0` hoặc chưa có sổ hộ |
| `has_registry` | `bool` | |
| `flood_layer_version` | `str` | |
| `computed_at` | `datetime` | |

### 2.5 `SilenceCell`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `cell_id` | `str` | Mã ô lưới vuông 200 m |
| `buildings_in_flood` | `int` | ≥ 0 |
| `located_messages` | `int` | Số tin có vị trí trong khung giờ |
| `is_silent` | `bool` | `buildings_in_flood ≥ ngưỡng` và `located_messages = 0` |
| `window_hours` | `int` | |
| `buildings_source` | `Literal["tong_hop", "that"]` | GĐ1 chỉ `tong_hop` |
| `computed_at` | `datetime` | |

Cài đặt (18/12/2026, `service/silence.py`): ô thuộc tầng vùng khi TÂM ô nằm trong vùng ngập của lớp ngập hiện hành (tính lại
khi lớp ngập đổi); khi đó `buildings_in_flood` là số nhà của cả ô. "Tin có vị trí" là yêu cầu của một tin thật (có trong kho
tin) với vị trí đến nhà hoặc tọa độ, nhận trong khung giờ; sự vụ kiểm tra không có tin gốc nên không tính. Ngưỡng và khung
giờ ở `CUUNAN_SILENCE_MIN_BUILDINGS` (30) và `CUUNAN_SILENCE_WINDOW_HOURS` (6), đều `[Mục tiêu]`. Lớp số nhà nạp từ
`building_cells.json` của kịch bản: `{"source", "cell_m", "cells": [{"cell_id", "buildings"}]}`. Sự vụ khảo sát theo ô được
giữ (mã ô → sự vụ) và lưu bền (`silence_checks`).

### 2.6 `HouseholdLink`

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `household_id`, `incident_id` | `str` | |
| `method` | `Literal["khoang_cach", "khoa_ho", "nguoi_chon", "kiem_tra", "diem_danh"]` | `diem_danh`: sự vụ sinh từ câu "Cần giúp" của điểm danh (F32, PR #26), gắn theo mã hộ |
| `distance_m` | `float \| None` | |
| `actor_id` | `str` | |
| `at` | `datetime` | |
| `active` | `bool` | `false` khi đã gỡ |

Cài đặt (18/12/2026): liên kết là bản ghi bất biến, chỉ ghi thêm; gỡ gắn thay bản ghi bằng bản `active = false`. Kèm mỗi
liên kết còn hiệu lực, dịch vụ giữ sự kiện trạng thái ngay trước lần gắn để gỡ gắn khôi phục đúng (AC-F38-22). Cả hai được
lưu bền (`household_links`, `household_before_link` trong `service/durable.py`). Gộp tay hai sự vụ dời liên kết sang sự vụ
được giữ trước khi sự vụ bị gộp sang `REJECTED`; bản ghi `HOUSEHOLD:LINK` khi dời có thêm `from_incident_id`.

### 2.7 `Episode` (thêm khi cài đặt, 18/12/2026)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `episode_id` | `str` | Dạng `EP-<số>`, tăng dần |
| `opened_at` | `datetime` | Có múi giờ |
| `closed_at`, `closed_by` | `datetime \| None`, `str \| None` | Đặt khi người chỉ huy đóng đợt |

Đợt đang mở là đợt chưa có `closed_at`. Trạng thái hộ chỉ tính từ sự kiện của đợt đang mở; đóng đợt mở `EP-<số + 1>`.

Bổ sung khi cài đặt: `Coverage.label_vi` (câu cho ô độ phủ: "60% (60/100 hộ trong vùng ngập đã rõ tình trạng)", "Chưa có sổ
hộ", "Chưa có hộ nào trong vùng ngập"); `ReviewRow.open_check_incident_id` (sự vụ kiểm tra đang mở, US3). Mã ô lưới:
`g200:<chỉ số vĩ>:<chỉ số kinh>` trên lưới cố định theo độ, cạnh 200 m theo vĩ độ và 200 m theo kinh độ ở vĩ 16°
(`backend/src/cuunan/geo/grid.py`).

## 3. Bảng lưu trữ (GĐ1, `infra/db/schema.sql`)

| Bảng | Cột chính | Chỉ mục |
|---|---|---|
| `household` | các trường của `Household` | Khóa chính `household_id`; `(commune_code, thon)` |
| `household_status_event` | các trường của `HouseholdStatus` | `(household_id, episode_id, at)`; chỉ chèn, không sửa |
| `household_link` | các trường của `HouseholdLink` | `(incident_id)`, `(household_id) WHERE active` |
| `building_cell` | `cell_id`, `buildings`, `source` | Khóa chính `cell_id` |
| `household_episode` | `episode_id`, `opened_at`, `closed_at`, `closed_by` | |

GĐ1 chạy được bằng kho trong bộ nhớ (`store/memory.py`) nạp từ tệp; bảng Postgres dùng khi bản công khai chạy Postgres (F01,
F05 cùng thư viện).

## 4. Tệp dữ liệu

| Tệp | Nội dung |
|---|---|
| `data/scenarios/S1-dong-dak-lak-2025-11/households.json` | Sổ hộ mẫu S1 (tổng hợp) |
| `data/scenarios/S1-dong-dak-lak-2025-11/building_cells.json` | Lớp số nhà theo ô (tổng hợp) |
| `data/tools/gen_households.py` | Script sinh hai tệp trên, hạt giống cố định |

## 5. Bản ghi nhật ký F38 sinh ra (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Khi nào | Payload |
|---|---|---|
| `HOUSEHOLD:STATUS` | Mỗi sự kiện trạng thái hộ | `household_id`, `state`, `source`, `expires_at` |
| `HOUSEHOLD:LINK` | Gắn sự vụ với hộ | `household_id`, `incident_id`, `method`, `distance_m` |
| `HOUSEHOLD:UNLINK` | Gỡ gắn | `household_id`, `incident_id`, `reason` |
| `HOUSEHOLD:CHECK_REQUESTED` | Bấm "đi kiểm tra" hoặc "khảo sát vùng" | `target` (mã hộ hoặc mã ô), `incident_id`, `note` (đã che) |
| `AUTH:TU_CHOI` (của F26) | Nút "Đã kiểm tra" trên thẻ bị từ chối vì sai đội, thẻ đã thu hồi hay hộ ngoài nhiệm vụ | `op`, `role`, `required_roles`, `reason = pham_vi_doi`, `chi_tiet`, `household_id`, `team_id` |
| `HOUSEHOLD:EPISODE_CLOSED` | Người chỉ huy đóng đợt | `episode_id` |

Không payload nào chứa tên người hay số điện thoại.
