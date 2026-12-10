# Hợp đồng: bản sao số cấp xã và bộ kiểm bản sao số (F35)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/drills/twin.py`, `data/tools/check_twin.py`

## 1. Thư mục

```text
data/twins/22276/
  twin.json                  TwinManifest (data-model.md mục 2.13)
  roads.geojson              lớp roads (hoặc tham chiếu tới đồ thị đường của F23 trong gói ngoại tuyến)
  commune_boundary.geojson   lớp commune_boundary
  flood_history.geojson      lớp flood_history
  shelters.geojson           lớp shelters
  teams.json                 lớp teams (định dạng của data/reference/teams.json)
  vulnerable_by_village.json lớp vulnerable_by_village (danh sách VulnerableByVillage)
  ATTRIBUTION.md             câu ghi công của mọi lớp, sinh từ twin.json
```

Phòng diễn tập nạp bản sao số của buổi thay cho `data/reference/` (đội, vùng ngập) và cho lớp nguy hiểm, đồ thị đường của buổi.

## 2. `twin.json`

```json
{
  "twin_id": "22276",
  "name": "xã Hòa Thịnh, tỉnh Đắk Lắk",
  "version": "2026.12.1",
  "synthetic": true,
  "layers": [
    {
      "id": "flood_history",
      "kind": "flood_history",
      "path": "flood_history.geojson",
      "source": "Đa giác ngập tổng hợp của S1",
      "source_url": null,
      "version": "S1-2025-11",
      "retrieved_at": "2026-12-11",
      "license": "TONG-HOP-DOI",
      "attribution": "Dữ liệu tổng hợp của đội, CC BY 4.0",
      "sha256": "<sha256>",
      "synthetic": true
    }
  ]
}
```

## 3. Danh sách giấy phép cho phép

| Mã | Giấy phép | Câu ghi công bắt buộc |
|---|---|---|
| `ODbL-1.0` | Open Database License 1.0 | "© OpenStreetMap contributors" (với dữ liệu OpenStreetMap) |
| `CC-BY-4.0` | Creative Commons Attribution 4.0 | Theo nguồn |
| `CC0-1.0` | Creative Commons Zero | Không bắt buộc; vẫn ghi nguồn |
| `MIT` | MIT | Theo nguồn |
| `CEMS-ODM` | Điều khoản Copernicus EMS On-Demand Mapping (cho phép tái tạo, phân phối, chỉnh sửa, kết hợp) | Theo hướng dẫn trích dẫn của CEMS, dạng "Copernicus Emergency Management Service (© <năm> European Union), <mã kích hoạt>"; không dùng dữ liệu bị hạn chế cần đăng ký |
| `TONG-HOP-DOI` | Dữ liệu tổng hợp của đội, CC BY 4.0 (`data/README.md`) | "Dữ liệu tổng hợp của đội, CC BY 4.0" |

Mọi mã khác, kể cả giấy phép có điều khoản phi thương mại (NC), không phái sinh (ND), "không rõ" hay để trống, làm bộ kiểm báo lỗi.

## 4. Luật của bộ kiểm

`python data/tools/check_twin.py data/twins/<ward_code>` in mỗi lỗi một dòng `LỖI <lớp>: <luật>: <chi tiết>` và trả mã thoát:

| Mã | Ý nghĩa |
|---|---|
| 0 | Đạt |
| 1 | Có lỗi luật (dưới) |
| 2 | Không đọc được `twin.json` hay một tệp lớp |

| Luật | Kiểm |
|---|---|
| `T-FIELDS` | Mọi lớp có đủ trường của `TwinLayer`; `retrieved_at` là ngày hợp lệ không ở tương lai |
| `T-KINDS` | Đủ sáu `kind`, mỗi `kind` đúng một lớp |
| `T-LICENSE` | `license` thuộc mục 3; `attribution` không rỗng |
| `T-HASH` | `sha256` khớp tệp |
| `T-SYNTH` | `synthetic` của bản sao số đúng khi có ít nhất một lớp tổng hợp |
| `T-GEOM` | Tệp hình học là GeoJSON hợp lệ trong khung Việt Nam; lớp `commune_boundary` là đa giác chứa tâm xã |
| `T-VULN-GEOM` | Lớp `vulnerable_by_village` không có hình học dạng điểm (chỉ bảng, hoặc đa giác thôn) |
| `T-VULN-PII` | Không trường nào ngoài lược đồ `VulnerableByVillage`; không giá trị có dáng số điện thoại, thư điện tử, số nhà hay họ tên |
| `T-VULN-CELL` | Mọi số đếm là 0, ≥ `CUUNAN_DRILL_SMALL_CELL`, hoặc chuỗi `"<5"` |
| `T-TEAMS` | Đội có mã duy nhất, phương thức thuộc `TeamMode`; không có số điện thoại |
| `T-ATTR` | `ATTRIBUTION.md` khớp câu ghi công sinh từ `twin.json` |

Phòng diễn tập chạy cùng các luật khi tạo buổi; bản sao số không đạt thì `POST /api/drill/sessions` trả 422 kèm danh sách lỗi
(AC-F35-29).

## 5. Dựng lớp nhóm dễ tổn thương

```text
cuunan-drill twin build-vulnerable --households <sổ hộ của F38> --twin data/twins/<ward_code>
```

Đếm theo `village` của từng `Household` và từng cờ; số 1–4 thay bằng `"<5"`; ghi `vulnerable_by_village.json`, tính băm, cập nhật
`twin.json` (`synthetic` theo sổ hộ). Không chép mã hộ, vị trí hay số người của từng hộ. Kiểm thử T068 so kết quả với phép đếm độc lập trên
sổ hộ tổng hợp của F38.

## 6. Bản sao số của học phần

| `twin_id` | Tên | Lớp tổng hợp | Ghi chú |
|---|---|---|---|
| `22276` | xã Hòa Thịnh, tỉnh Đắk Lắk | vùng ngập (S1), đội, nhóm dễ tổn thương (sổ hộ mẫu F38), điểm trú ẩn | Ranh giới và đường theo nguồn của Q5 khi có; trước đó tổng hợp quanh tâm xã |
| `TH-MN01` | xã miền núi tổng hợp | mọi lớp | Không mang tên xã thật (research.md R-16) |
| `TH-DT01` | phường tổng hợp của TP.HCM | mọi lớp | Triều cường; đa giác ngập tổng hợp |

Mã `TH-*` không trùng mã đơn vị hành chính thật; bộ kiểm chấp nhận mã `TH-*` chỉ khi mọi lớp có `synthetic: true`.
