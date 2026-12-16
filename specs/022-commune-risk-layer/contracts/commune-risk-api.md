# Hợp đồng điểm đọc: `GET /api/reference/commune-risk`

**Tính năng**: F22 · **Giai đoạn**: GĐ0 (lớp minh họa), GĐ1 (lớp đã tính) · **Tệp mã**: `backend/src/cuunan/api/main.py`

Theo khuôn của `GET /api/reference/flood-zones` (`backend/src/cuunan/api/main.py:129-135`): đọc tệp lưu sẵn trong
`data/reference/`, không gọi mạng, không cần danh tính ở GĐ0. Khác ở chỗ tệp đi qua bộ nạp có kiểm
(`backend/src/cuunan/geo/risk_layer.py`) trước khi trả. Phân quyền đọc thuộc F26 (tham chiếu, không đặc tả lại).

## Yêu cầu

Không tham số. Đồng hồ dùng để tính `in_validity` và n là đồng hồ của bộ điều phối (`CommandCenter.now()`), nên trong phát
lại lớp theo đồng hồ kịch bản.

## Trả về 200, lớp dùng được

Kiểu `application/geo+json`, một `FeatureCollection` điểm (tâm xã) hoặc đa giác (GĐ1, khi có ranh giới của F08), thêm
thuộc tính cấp tập:

```json
{
  "type": "FeatureCollection",
  "layer": {
    "status": "ok",
    "version": "minh-hoa-s1-2026.12.10",
    "kind": "minh_hoa",
    "source_label": "cached",
    "source": "tổng hợp của đội",
    "license": "CC-BY-4.0",
    "attribution": "Dữ liệu tổng hợp cho demo, không phải dự báo",
    "data_time": "2025-11-19T18:00:00+07:00",
    "valid_from": "2025-11-19T18:00:00+07:00",
    "valid_to": "2025-11-21T06:00:00+07:00",
    "in_validity": true,
    "geometry": "tam_xa"
  },
  "features": [
    {
      "type": "Feature",
      "geometry": {"type": "Point", "coordinates": [109.257, 12.8896]},
      "properties": {
        "commune_code": "22276",
        "commune_name": "Xã Hòa Thịnh",
        "old_names": ["xã Hòa Thịnh, huyện Tây Hòa"],
        "level": 0.7,
        "band": "cao"
      }
    }
  ]
}
```

GĐ1, lớp đã tính: `kind = "da_tinh"`; mỗi thuộc tính thêm `p`, `p_kind`, `e`, `n`, `raw`, `score`, `capped`, `no_data`,
`band` (`thap`, `trung_binh`, `cao`, `chua_co_du_lieu`). `n` đếm lúc gọi; `layer.geometry` là `da_giac` khi có ranh giới.

## Trả về 200, lớp không dùng được

Không trả lỗi 5xx để bàn trực vẫn chạy (AC-F22-06):

```json
{
  "type": "FeatureCollection",
  "layer": {"status": "tu_choi", "reason_vi": "xã 22276: điểm 1,4 nằm ngoài [0, 1]", "source_label": "cached"},
  "features": []
}
```

Không có tệp: `layer.status = "khong_co"`, `features` rỗng; bàn trực không vẽ lớp và không báo lỗi.

## Bất biến kiểm bằng kiểm thử

- Gọi điểm đọc không ghi nhật ký, không đổi sự vụ nào (`backend/tests/test_commune_risk.py::test_static_layer_never_touches_triage`).
- `source_label` luôn là `cached` ở mọi chế độ (`backend/tests/test_commune_risk.py::test_online_mode_reads_cached_file_only`).
- Lớp bị từ chối trả `features` rỗng và `reason_vi` (`backend/tests/test_commune_risk.py::test_invalid_snapshot_is_rejected_not_crashing`).
- Điểm đọc trả GeoJSON thô (như vùng ngập) nên không có trong OpenAPI; kiểu phía web viết tay ở `web/src/lib/api/types.ts`
  theo khuôn `FloodZoneProps`, `pnpm gen:api` không sinh kiểu này.
