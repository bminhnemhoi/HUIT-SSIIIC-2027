# Mô hình dữ liệu (Phase 1): F22 — Lớp dự báo nguy cơ theo xã

**Ngày**: 2026-12-10 · **Đối chiếu mã**: commit `f79e2cc`

Hợp đồng mới đặt trong `backend/src/cuunan/domain/models.py`, kế thừa lớp `Strict` (cấm trường lạ) và dùng kiểu `Score01`
đã có (số thực trong [0, 1]). Thêm hợp đồng là thay đổi cộng thêm; không sửa hợp đồng nào đang có. Phối hợp với chủ F01
(người giữ `models.py`) trước khi gộp.

## 1. `CommuneRiskEntry` (mới, GĐ0)

Một dòng của lớp cho một xã.

| Trường | Kiểu | Bắt buộc | Ghi chú |
|---|---|---|---|
| `commune_code` | chuỗi 5 chữ số | có | Mã xã mới (`ward_code` của `data/reference/admin_aliases.csv`) |
| `commune_name` | chuỗi | có | Tên xã mới, ví dụ "Xã Hòa Thịnh" |
| `old_names` | danh sách chuỗi | không | Tên đơn vị cũ để hiển thị, ví dụ "xã Hòa Thịnh, huyện Tây Hòa" |
| `lat`, `lon` | số thực | có | Tâm xã mới (`new_lat`, `new_lon`); validator: trong Việt Nam như `Location` |
| `level` | `Score01` hoặc rỗng | với lớp minh họa | Mức minh họa; lớp đã tính phải để rỗng |
| `p` | `Score01` hoặc rỗng | với lớp đã tính | Xác suất vượt ngưỡng, hoặc mức xấp xỉ (R-04) |
| `p_kind` | `tap_du_bao` hoặc `xap_xi` | với lớp đã tính | Kiểu của p |
| `e` | `Score01` hoặc rỗng | với lớp đã tính | Mức phơi nhiễm (R-05) |
| `no_data` | đúng/sai | không, mặc định sai | Đúng khi xã thuộc tỉnh hoạt động nhưng không có dữ liệu; khi đó p, e rỗng |

Validator: lớp minh họa thì `level` có, `p`, `e` rỗng; lớp đã tính thì hoặc (`p`, `p_kind`, `e` đều có) hoặc `no_data`.

## 2. `CommuneRiskSnapshot` (mới, GĐ0)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `version` | chuỗi khác rỗng | Ví dụ `minh-hoa-s1-2026.12.10`, `s1-rain-2026.12.20` |
| `kind` | `minh_hoa` hoặc `da_tinh` | Lớp minh họa không bao giờ được dùng cho chấm |
| `source` | chuỗi | Ví dụ "tổng hợp của đội", "Open-Meteo qua F10" |
| `license` | chuỗi SPDX | Ví dụ `CC-BY-4.0` |
| `attribution` | chuỗi | Câu ghi công hiện trên cửa sổ chi tiết |
| `data_time` | thời điểm có múi giờ | Thời điểm của dữ liệu nguồn |
| `valid_from`, `valid_to` | thời điểm có múi giờ | `valid_from` < `valid_to` |
| `province` | chuỗi | Tỉnh hoạt động, ví dụ "Đắk Lắk" |
| `content_hash` | chuỗi | Băm SHA-256 của danh sách dòng, do bộ nạp tính, không đọc từ tệp |
| `entries` | danh sách `CommuneRiskEntry` | Ít nhất một dòng; `commune_code` không trùng |

Kiểm ngữ nghĩa khi nạp (ở `geo/risk_layer.py`, vì cần bảng đơn vị hành chính): mọi `commune_code` phải thuộc
`operating_provinces` theo danh bạ địa danh của `AdminResolver` (`backend/src/cuunan/geo/admin.py:122`, phủ mọi xã của
tỉnh hoạt động). `admin_aliases.csv` chỉ có 11 xã của S1 nên không dùng làm danh sách đủ ở GĐ1. Lỗi bất kỳ thì từ chối cả tệp, trả lý do tiếng Việt (AC-F22-06). Hai tệp
cùng `version` khác `content_hash` thì từ chối tệp sau.

## 3. `CommuneRiskScore` (mới, GĐ1)

Sinh lúc đọc bởi `score_for()` (`backend/src/cuunan/triage/commune_risk.py`), không lưu thành trạng thái riêng.

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `commune_code` | chuỗi | |
| `p`, `p_kind`, `e` | như dòng của lớp | |
| `n` | số nguyên ≥ 0 | Số sự vụ đang mở (research R-06) |
| `raw` | số thực ≥ 0 | p × e × (1 + n) |
| `score` | `Score01` | min(1, raw); validator kiểm đúng công thức |
| `capped` | đúng/sai | raw > 1 |
| `snapshot_version`, `data_time` | như lớp | |
| `in_validity` | đúng/sai | Đồng hồ nằm trong [valid_from, valid_to] |
| `computed_at` | thời điểm có múi giờ | Đồng hồ của bộ điều phối |

## 4. Tệp lớp

`data/reference/commune_risk_static.json` (GĐ0) và `data/reference/commune_risk_s1.json` (GĐ1, từ mưa thật, chưa có vì chờ
T029 của F10) cùng một dạng, là bản tuần tự hóa của `CommuneRiskSnapshot` không có `content_hash`.
`data/reference/commune_risk_s1_tong_hop.json` cũng dạng đó, tính từ mưa do đội dựng, chỉ nạp khi đặt
`CUUNAN_COMMUNE_RISK_FILE` (research R-04). Ví dụ rút gọn của lớp minh họa (số là minh họa):

```json
{
  "version": "minh-hoa-s1-2026.12.10",
  "kind": "minh_hoa",
  "source": "tổng hợp của đội",
  "license": "CC-BY-4.0",
  "attribution": "Dữ liệu tổng hợp cho demo, không phải dự báo",
  "data_time": "2025-11-19T18:00:00+07:00",
  "valid_from": "2025-11-19T18:00:00+07:00",
  "valid_to": "2025-11-21T06:00:00+07:00",
  "province": "Đắk Lắk",
  "entries": [
    {"commune_code": "22276", "commune_name": "Xã Hòa Thịnh", "old_names": ["xã Hòa Thịnh, huyện Tây Hòa"],
     "lat": 12.8896, "lon": 109.257, "level": 0.7}
  ]
}
```

Mười một xã của lớp minh họa (tâm xã từ `admin_aliases.csv`): 22276 Xã Hòa Thịnh, 22285 Xã Hòa Mỹ, 22250 Xã Sơn Thành,
22319 Xã Phú Hòa 1, 22015 Phường Tuy Hòa, 22240 Phường Phú Yên, 22261 Phường Hòa Hiệp, 22147 Xã Ô Loan, 22111 Xã Xuân
Phước, 22081 Xã Đồng Xuân, 22165 Xã Sơn Hòa.

## 5. Bảng phơi nhiễm (GĐ1)

`data/reference/commune_exposure_s1.csv`: cột `commune_code`, `e`, `basis` (câu ngắn nói vì sao đặt mức đó), `synthetic`
(luôn `1` cho tới khi có dữ liệu thật). Công cụ tính sẵn từ chối dòng có `e` ngoài [0, 1].

## 6. Nhật ký quyết định

**Bản ghi mới `RISK_SNAPSHOT_LOADED`** (GĐ1, một bản ghi mỗi lần nạp lớp đã tính lúc khởi động; lớp minh họa không ghi):
`actor_kind = SYSTEM`, `actor_id = "risk_layer"`, `incident_id` rỗng, dữ liệu kèm:
`{"version", "kind", "content_hash", "data_time", "valid_from", "valid_to", "communes_scored", "communes_no_data", "source", "license"}`.
Lớp đã tính bị từ chối thì ghi bản ghi `RISK_SNAPSHOT_REJECTED` với `version` (nếu đọc được) và lý do. Lớp minh họa,
dù hợp lệ hay bị từ chối, không ghi gì vào nhật ký (AC-F22-05).

**Bản ghi `TRIAGE` có sẵn** (`backend/src/cuunan/service/center.py:343-359`) thêm ba trường vào dữ liệu kèm, không thêm
bản ghi: `risk_snapshot` (phiên bản hoặc rỗng), `commune_score` (số hoặc rỗng), `r_source` (`diem_xa`, `xu_huong_nuoc`,
`ngoai_thoi_han`, `chua_ro_xa`, `chua_co_du_lieu`, `tat`).

## 7. Tiêu chí R và lý do

`TriageDecision.criteria["R"]` giữ nghĩa "nguy cơ xấu đi", nay = max(R theo xu hướng nước, điểm xã) khi `r_source =
diem_xa`. Câu thêm vào `rationale_vi` (theo mẫu, không dùng mô hình), ví dụ: "Nguy cơ xấu đi 0,8 theo lớp nguy cơ xã
(phiên bản s1-rain-2026.12.20, dữ liệu 19/11/2025 18:00)." hoặc "Lớp nguy cơ ngoài thời hạn, không dùng." Tổng độ dài lý
do vẫn ≤ 800 ký tự theo validator hiện có.

## 8. Cấu hình (GĐ1)

`backend/src/cuunan/config.py` thêm `commune_risk_file` (mặc định `data/reference/commune_risk_s1.json`, rơi về
`commune_risk_static.json` nếu thiếu) và `commune_risk_in_triage` (mặc định tắt cho tới khi phần chia tầng P1 của F14 đã
gộp; biến môi trường `CUUNAN_COMMUNE_RISK_IN_TRIAGE`).
