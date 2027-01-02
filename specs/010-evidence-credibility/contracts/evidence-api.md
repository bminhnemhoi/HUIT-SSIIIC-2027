# Hợp đồng giao diện lập trình: nhãn xác minh, gọi lại, danh sách cần gọi lại (F10)

**Ngày**: 2026-12-10 | **Tệp**: `backend/src/cuunan/api/main.py`, `backend/src/cuunan/api/schemas.py`, `backend/src/cuunan/service/views.py`

Mọi lệnh ghi cần tiêu đề danh tính và vai trò (`backend/src/cuunan/api/deps.py`). Thiếu tiêu đề thì trả 401
(`backend/tests/test_api.py::test_actions_need_identity_and_role`). Giới hạn vai cụ thể thuộc F26.

## `GET /api/incidents` và `GET /api/incidents/{incident_id}` (đã có, GĐ0 thêm trường)

Thêm vào mỗi phần tử (từ `incident_view`):

```json
{
  "credibility": 0.35,
  "independent_sources": 1,
  "verification": "chua_xac_minh",
  "verification_vi": "chưa xác minh"
}
```

- `verification` thuộc tập `chua_xac_minh`, `da_xac_minh`, `goi_lai_bao_sai`, `da_an_toan`.
- Chi tiết (`/api/incidents/{id}`) vẫn trả `evidence[]`. Mỗi mục có `weight`, và mục vùng ngập từ lớp tổng hợp có
  `source` ghi "lớp ngập tổng hợp, minh họa — không phải ranh ngập thật" và `weight` = 0.
- Chi tiết có thêm `flood_note` (31/12/2026): chuỗi hoặc `null`. Khi lớp ngập là ảnh vệ tinh mà sự vụ không có bằng chứng vùng
  ngập, câu này nói vì sao: không có ảnh ở vị trí này, ảnh chụp cách tin quá lâu, hay ảnh không thấy nước. Không phải bằng chứng,
  không đổi C hay mức.
- Thứ tự danh sách không đổi (`sort_key` của F11).
- Kiểu TypeScript: thêm `verification`, `verification_vi` vào `IncidentView` ở `web/src/lib/api/types.ts`.

## `POST /api/incidents/{incident_id}/callback` (đã có)

GĐ0 giữ nguyên thân lệnh:

```json
{ "result": "xac_nhan", "note": "còn kẹt" }
```

- **Hậu điều kiện GĐ0**:
  - thêm đúng một bằng chứng `goi_lai`;
  - thêm đúng một bản ghi nhật ký `CALLBACK` có `actor_id`;
  - nếu sự vụ ở `UNCONFIRMED` và kết quả là `xac_nhan`, thêm bản ghi chuyển sang `CONFIRMED`;
  - tính lại C và xếp lại;
  - trả `incident_view` chi tiết có `verification`;
  - không bao giờ trả lỗi chuyển trạng thái chỉ vì sự vụ đã xếp mức.
- **GĐ1** thêm `answers` (`CallbackAnswers` ở data-model.md mục 7):

```json
{
  "result": "xac_nhan",
  "note": "",
  "answers": { "who": "bà cụ 85 tuổi liệt", "where": "cạnh chợ Hòa Thịnh", "people": 2, "danger": "nước tới mái" }
}
```

  Thiếu `answers` khi `result` là `xac_nhan` hoặc `sai_thong_tin` thì trả 422. Nhật ký chỉ giữ bản đã che.

## `POST /api/incidents/{incident_id}/on-site` (mới, GĐ1)

```json
{ "who_role": "to_truong", "note": "đã thấy nước tới mái" }
```

- `who_role`: `to_truong`, `truong_thon` thêm bằng chứng `nguoi_tai_cho`; `doi_cuu_ho` (cán bộ ghi báo cáo của đội ở hiện
  trường) thêm bằng chứng `doi_hien_truong`. Cả hai cộng một nguồn trực tiếp và ghi một bản ghi nhật ký. Hai cán bộ cùng
  ghi lời của một tổ trưởng hay một đội thì vẫn là một nguồn.
- Ghi chú được che số, tên, tọa độ (F02) trước khi vào sổ bằng chứng và nhật ký; ghi chú của `POST …/callback` cũng vậy.
- Đội bấm "Đã đưa ra an toàn" (F15) cũng thêm một bằng chứng `doi_hien_truong`. "Đã tới" và "Không tiếp cận được" thì
  không: đội chưa nói đã thấy ai.
- Không đổi `verification`, không chuyển trạng thái.

## `GET /api/callback-queue` (mới, GĐ1)

```json
[
  { "incident_id": "INC-…", "priority": "P1", "credibility": 0.2, "waiting_minutes": 42, "verification": "chua_xac_minh",
    "flags": ["so_tung_bao_sai"] }
]
```

- Chỉ gồm sự vụ mở có `verification` = `chua_xac_minh`. Thứ tự: mức, rồi `credibility` tăng dần, rồi `waiting_minutes`
  giảm dần.
- `flags` chỉ trả cho `truc_xa`, `chi_huy`.
- Đang bật đánh giá độc lập (F13 FR-015): ca chờ chính người xem đánh giá có `priority` và `credibility` là `null`, đứng
  trên mọi ca khác và xếp theo giờ chờ.

## `GET /api/meta` (đã có, GĐ1 thêm)

```json
{ "credibility_weights": { "base": 0.2, "nguon_doc_lap": 0.3, "khop_hiem_hoa": 0.2, "nhat_quan": 0.15, "goi_lai": 0.3, "mau_thuan": 0.3 },
  "burst_threshold": { "min_numbers": 3, "window_minutes": 10 } }
```

## Bản ghi nhật ký

| `action` | Khi nào | Dữ liệu kèm (payload) |
|---|---|---|
| `CALLBACK` | mỗi lần ghi gọi lại | `result`, `note` (F02 che), GĐ1 `answers` đã che |
| `TRIAGE` | mỗi lần xếp mức (F11) | gồm `credibility`, `credibility_parts` (đã có) |
| `SOURCE_FLAG` (mới, GĐ1) | gắn cờ đồng loạt hoặc số từng báo sai | `kind`, `report_ids` |
| `EVIDENCE_SUPERSEDED` (mới, GĐ1) | thay bằng chứng vùng ngập khi vị trí đổi | `evidence_id` cũ, `evidence_id` mới |
| `ON_SITE` (mới, GĐ1) | ghi xác nhận tại chỗ | `who_role`, ghi chú đã che |
