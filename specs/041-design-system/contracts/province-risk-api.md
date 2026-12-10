# Hợp đồng điểm đọc: `GET /api/reference/province-risk`

**Tính năng**: F41 · **Giai đoạn**: GĐ1 · **Tệp mã**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/geo/province_risk.py`

Theo khuôn của `GET /api/reference/flood-zones` (`backend/src/cuunan/api/main.py:226-231`) và điểm đọc lớp nguy cơ của F22:
đọc tệp lưu sẵn, không gọi mạng. Tệp là `data/scenarios/<settings.scenario>/province_risk.json`
(`backend/src/cuunan/config.py:73`), đi qua mô hình `ProvinceRiskSnapshot` (data-model.md mục 5) trước khi trả. Phân quyền đọc
thuộc F26 (tham chiếu, không đặc tả lại); ở GĐ1 điểm này đọc được như các điểm `reference` khác.

## Yêu cầu

Không tham số.

## Trả về 200, có dữ liệu

```json
{
  "status": "ok",
  "scenario_id": "S1-dong-dak-lak-2025-11",
  "version": "s1-province-risk-2026.12",
  "kind": "mo_phong",
  "source_label": "cached",
  "source": "tổng hợp của đội",
  "attribution": "Cấp độ rủi ro mô phỏng cho kịch bản, không phải bản tin cảnh báo",
  "data_time": "2025-11-19T18:00:00+07:00",
  "entries": [{ "province_code": "66", "level": 3 }]
}
```

`entries` chỉ có tỉnh có dòng trong tệp; giao diện coi tỉnh vắng mặt là "chưa có dữ liệu" (data-model.md mục 5).

## Trả về 200, kịch bản không có tệp

```json
{ "status": "none", "scenario_id": "S1-dong-dak-lak-2025-11", "entries": [] }
```

Atlas vẫn vẽ đủ 34 tỉnh, không tô tỉnh nào, và hiện câu "Kịch bản này chưa có cấp độ rủi ro theo tỉnh".

## Trả về 200, tệp hỏng

```json
{ "status": "invalid", "scenario_id": "S1-dong-dak-lak-2025-11", "reason": "province_code 99 không thuộc 34 tỉnh", "entries": [] }
```

Lỗi một dòng làm từ chối cả tệp (cùng cách của F22); hệ thống vẫn chạy; lý do ghi vào log máy chủ và hiện trên atlas.

## Kiểm thử

| Kiểm thử | AC |
|---|---|
| `backend/tests/test_province_risk.py::test_snapshot_validates` | AC-F41-30 |
| `backend/tests/test_province_risk.py::test_bad_file_rejected_whole` | AC-F41-30 |
| `backend/tests/test_province_risk.py::test_endpoint_none_and_invalid` | AC-F41-30 |
