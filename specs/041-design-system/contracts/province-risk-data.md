# Hợp đồng tệp dữ liệu: cấp độ rủi ro theo tỉnh cho atlas

**Tính năng**: F41 · **Giai đoạn**: GĐ1 (tầng 3 của đường cắt, cùng atlas) · **Tệp mã**: `web/src/design/atlas/province-risk.json`,
`web/src/components/atlas/province-risk.ts`

Một tệp JSON tĩnh trong `web/`, đọc lúc dựng atlas; không có điểm đọc ở máy chủ, không có mô hình Pydantic, không gọi mạng. Tên
trạng thái theo khuôn lớp nguy cơ theo xã của F22 (`khong_co`, `tu_choi`, `reason_vi`). Trường và ràng buộc: data-model.md mục 5.
Quyết định 18/2021/QĐ-TTg phân cấp theo từng loại thiên tai, 5 cấp, không có cấp 0: mỗi dòng mang `hazard` và `level` từ 1 đến 5.

## Tệp hợp lệ, có dữ liệu (`ok`)

```json
{
  "scenario_id": "S1-dong-dak-lak-2025-11",
  "version": "s1-province-risk-2026.12",
  "kind": "mo_phong",
  "source": "tổng hợp của đội",
  "attribution": "Cấp độ rủi ro mô phỏng cho kịch bản, không phải bản tin cảnh báo",
  "data_time": "2025-11-19T18:00:00+07:00",
  "entries": [{ "province_code": "66", "hazard": "lu", "level": 3 }]
}
```

Mã `hazard` lấy từ danh sách trong web/src/lib/vocab.ts (Điều 3 Quyết định 18/2021/QĐ-TTg).

`entries` chỉ có tỉnh có dòng trong tệp; giao diện coi tỉnh vắng mặt là "chưa có dữ liệu" (họa tiết `pattern-no-data` kèm chữ), không
phải cấp 0 và không phải an toàn. Nguồn hiển thị trên giao diện là `cached` vì tệp lưu sẵn.

## Kịch bản không có tệp hoặc không có dòng (`khong_co`)

Bộ nạp trả `{ status: "khong_co", entries: [] }`. Atlas vẫn vẽ đủ 34 tỉnh, không tô tỉnh nào, và hiện câu "Kịch bản này chưa có cấp
độ rủi ro theo tỉnh".

## Tệp hỏng (`tu_choi`)

Bộ nạp trả `{ status: "tu_choi", reason_vi: "province_code 99 không thuộc 34 tỉnh", entries: [] }`. Lỗi một dòng làm từ chối cả tệp
(cùng cách của F22); atlas không tô tỉnh nào và hiện `reason_vi`.

## Kiểm thử

| Kiểm thử | AC |
|---|---|
| `backend/tests/test_atlas_build.py::test_province_risk_file_valid` (T067): mọi `province_code` thuộc 34 mã của `vn34.json`, `level` 1–5, không có cấp 0, `hazard` thuộc danh sách, không trùng cặp | AC-F41-30 |
| `web/e2e/atlas.spec.ts` (ca "risk levels with numbers", "no data pattern", "invalid risk file rejected whole") (T069) | AC-F41-30 |
