# Hợp đồng API: F23 — Định tuyến tránh đa giác ngập

**Ngày**: 2026-12-10 · Khớp kiểu của `backend/src/cuunan/api/main.py` (tiền tố `/api`, JSON, lỗi `HTTPException` có
`detail` tiếng Việt) và danh tính demo GĐ0 của `backend/src/cuunan/api/deps.py` (header `X-Actor-Id`, `X-Actor-Role`;
thiếu thì 401, vai trò lạ thì 400). Xác thực thật thuộc F26.

Mọi điểm cuối dưới đây là **mới (GĐ1)**, trừ khi ghi "đổi". GĐ0 không thêm điểm cuối nào.

## 1. `GET /api/routing/status` (mới)

Trạng thái bộ định tuyến và lớp chặn, để màn điều động hiện nhãn.

```json
{
  "router": "valhalla",
  "reachable": true,
  "graph_version": "dak-lak-osm-2026-12-15",
  "closures_snapshot": "lop-chan-S1@3f9a0c1d2e4b",
  "closures_count": 11,
  "mode": "OFFLINE",
  "source_label": "live"
}
```

- `router = "none"` khi `CUUNAN_ROUTER=none` (hành vi GĐ0); khi đó `reachable = false` và màn điều động ghi "ước lượng,
  chưa tránh vùng ngập".
- Không cần danh tính (chỉ đọc, không chứa dữ liệu cá nhân).

## 2. `GET /api/reference/closures` (mới)

Lớp chặn đang áp dụng, dạng GeoJSON `FeatureCollection`, kèm phiên bản.

```json
{
  "type": "FeatureCollection",
  "layer_id": "lop-chan-S1",
  "content_hash": "3f9a0c1d2e4b…",
  "closures_snapshot": "lop-chan-S1@3f9a0c1d2e4b",
  "features": [
    {
      "type": "Feature",
      "properties": {
        "closure_id": "cl-0a1b2c3d4e",
        "kind": "nguoi_ve",
        "source": "nguoi_ve",
        "depth_class": null,
        "captured_at": "2026-12-20T09:15:00+07:00",
        "label_vi": "Vùng chặn do người vẽ"
      },
      "geometry": {"type": "Polygon", "coordinates": [[[109.10, 13.05], [109.12, 13.05], [109.12, 13.07], [109.10, 13.05]]]}
    }
  ]
}
```

- Không trả `reason` hay `drawn_by` (chỉ có trong kho lớp chặn và nhật ký dạng băm).
- Không cần danh tính. Điểm cuối `/api/reference/flood-zones` đã có giữ nguyên cho lớp hiển thị của F12.

## 3. `POST /api/closures` (mới)

Người trực hoặc người chỉ huy thêm một vùng chặn đường.

- Header: `X-Actor-Id`, `X-Actor-Role` ∈ {`truc_xa`, `chi_huy`}. Vai trò khác → 403 "chỉ cán bộ trực hoặc người chỉ huy
  được vẽ vùng chặn đường".
- Thân:

```json
{
  "polygon": [[109.10, 13.05], [109.12, 13.05], [109.12, 13.07], [109.10, 13.05]],
  "reason": "Đội báo cầu tràn ngập sâu, xe không qua được"
}
```

- 201:

```json
{"closure_id": "cl-0a1b2c3d4e", "closures_snapshot": "lop-chan-S1@9b8c7d6e5f4a", "pending_plans_flagged": ["plan-…"]}
```

- Gửi lại đúng đa giác đang có (cùng mã nội dung sau khi thêm): 200 trả `closure_id` cũ, không sinh phiên bản mới và
  không ghi thêm bản ghi nhật ký (kiểm bằng `test_same_closure_twice_is_one_version`).
- 422 khi đa giác hỏng (không khép, tự cắt, ngoài tỉnh) hoặc thiếu lý do; lớp giữ phiên bản cũ.
- Tác dụng: phiên bản mới; vùng chặn được ghi vào tệp trạng thái để còn sau khởi động lại (FR-019); đúng một bản ghi `CLOSURE:THEM`; mọi phương án `DE_XUAT` đang chờ được đặt
  `closures_changed = true` (không tính lại); phát sự kiện SSE `closures.changed`.

## 4. `DELETE /api/closures/{closure_id}` (mới)

- Header như trên; thân `{"reason": "Nước đã rút, đội xác nhận xe qua được"}`.
- Chỉ gỡ được vùng `kind = nguoi_ve`; gỡ vùng `vung_ngap` → 409 "vùng ngập lưu sẵn chỉ đổi khi thay lớp dữ liệu".
- 200 trả `closures_snapshot` mới; đúng một bản ghi `CLOSURE:GO`; 404 khi không có `closure_id`.

## 5. `GET /api/dispatch/{plan_id}/routes` (mới)

Hình học tuyến của phương án, cho bản đồ màn điều động.

- Header: vai trò ∈ {`truc_xa`, `chi_huy`}; vai trò khác → 403. Đội nhận tuyến qua thẻ nhiệm vụ của F15 sau phê duyệt,
  không qua điểm cuối này.
- 200:

```json
{
  "type": "FeatureCollection",
  "plan_id": "plan-…",
  "closures_snapshot": "lop-chan-S1@3f9a0c1d2e4b",
  "features": [
    {
      "type": "Feature",
      "properties": {
        "route_ref": "route:plan-…:inc-…:team-…",
        "incident_id": "inc-…",
        "team_id": "team-…",
        "mode": "duong_bo",
        "route_source": "tranh_ngap",
        "access_point_only": true,
        "crosses_closure": false,
        "length_m": 8420,
        "duration_s": 1515,
        "label_vi": "Tránh vùng ngập · đường bộ chỉ tới mép vùng ngập, chặng cuối cần đường thủy"
      },
      "geometry": {"type": "LineString", "coordinates": [[109.05, 13.02], [109.07, 13.03]]}
    }
  ]
}
```

- 404 khi không có phương án.

## 6. `GET /api/dispatch/plans` và `POST /api/dispatch/propose` (đổi)

`Assignment` trong phương án thêm `route_source`, `access_point_only`, `crosses_closure`; `route_ref` là mã tham chiếu.
`DispatchPlan` thêm `closures_changed`, `fallback_pairs`; `closures_snapshot` theo `data-model.md` mục 4. Web sinh lại
kiểu bằng `pnpm gen:api` (`web/src/lib/api/types.ts`).

## 7. Sự kiện SSE (đổi)

| Sự kiện | Khi nào | Dữ liệu |
|---|---|---|
| `closures.changed` (mới) | Thêm hoặc gỡ vùng chặn | `{"closures_snapshot": "…", "pending_plans_flagged": [...]}` |
| `plan.proposed` (đã có) | Lập phương án | Như `GET /api/dispatch/plans`, thêm trường mới |

## 8. Bộ định tuyến cục bộ (dịch vụ trong `infra/`, không phải API của sản phẩm)

Backend gọi dịch vụ Valhalla ở `CUUNAN_ROUTER_URL`: `POST /route` (costing `auto`, `exclude_polygons` là các vòng ngoài
của lớp chặn, kết quả có hình học mã hóa polyline6) và, nếu spike T004 xác nhận, `POST /sources_to_targets`. Mọi lượt
gọi qua `backend/src/cuunan/geo/valhalla.py`, có thời hạn, gọi ngoài `store.lock`, không bao giờ gọi ra Internet.
