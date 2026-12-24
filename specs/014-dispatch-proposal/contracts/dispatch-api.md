# Hợp đồng API điều động: F14

**Đối chiếu mã**: commit `f79e2cc`, `backend/src/cuunan/api/main.py:205-217`, `backend/src/cuunan/api/deps.py`,
`backend/src/cuunan/service/center.py:601-723`. Mã lỗi chung: thiếu danh tính trả 401 (`deps.py`); vi phạm chính
sách trả 403 kèm lý do tiếng Việt (`main.py:69-72`); `ValueError` trả 409 (`main.py:82-86`); không tìm thấy trả 404.

Danh tính GĐ0 là danh tính demo, gửi qua hai header `X-Actor-Id` và `X-Actor-Role` (`truc_xa`, `chi_huy`,
`doi_truong`…). F26 thay bằng đăng nhập thật. Dữ liệu ví dụ dưới đây là dữ liệu tổng hợp.

## POST `/api/dispatch/propose` (đã có)

Lập phương án ở `DE_XUAT` và dừng luồng điều động ở điểm chờ duyệt.

- **Header**: `X-Actor-Id`, `X-Actor-Role` bắt buộc. GĐ0 nhận mọi vai trò; F26 giới hạn về `truc_xa`, `chi_huy`.
- **Thân**: không có.
- **200**: `DispatchPlan` (xem data-model.md). Ví dụ sau khi sửa ở GĐ0:

```json
{
  "plan_id": "plan-0a1b2c3d4e",
  "solver": "vroom",
  "solver_version": "pyvroom-x.y.z+gio-toi-2",
  "closures_snapshot": "uoc-luong-duong-chim-bay-x1.4 (chua co OSRM/vung ngap)",
  "assignments": [
    {"incident_id": "inc-1111111111", "team_id": "doi-ca-no-1", "mode": "ca_no", "eta_minutes": 18.0,
     "route_ref": null, "people_total": 8, "capacity_warning": null, "people_carried": null}
  ],
  "support_assignments": [],
  "unassigned": ["inc-2222222222", "inc-3333333333"],
  "unassigned_reasons": {"inc-2222222222": "THIEU_DOI", "inc-3333333333": "NGOAI_DIA_BAN"},
  "explanation": {"text_vi": "Máy đề xuất 1 lệnh cho 1 đội: 1 sự vụ P1. …", "source": "rules",
                  "model_version": "template", "cited_ids": ["inc-1111111111", "doi-ca-no-1"]},
  "status": "DE_XUAT",
  "approver_id": null,
  "created_at": "2025-11-19T21:00:00+07:00"
}
```

- **Tác dụng**:
  - sự vụ có lệnh sang `PROPOSED`;
  - sự vụ chưa có đội ở lại `TRIAGED`, P1 sinh cảnh báo thiếu đội (sau bản sửa của F01);
  - nhật ký ghi `PLAN:DE_XUAT` có `requested_by`.
- **Không có tác dụng phụ ra ngoài.**

## GET `/api/dispatch/plans` (đã có)

Danh sách mọi phương án (`plan_view`). GĐ0 không đòi danh tính; phương án chứa mã sự vụ, mã đội và lời
diễn giải (tên xã, số người; không có tên người, số điện thoại, tọa độ). F26 thêm kiểm danh tính.

## POST `/api/dispatch/{plan_id}/decision` (đã có, GĐ1 mở rộng)

- **Header**: `X-Actor-Id`, `X-Actor-Role` bắt buộc.
- **Thân** (`PlanDecision`):

```json
{"approve": ["inc-1111111111"], "note": "duyệt, đội ca nô xuất phát ngay"}
```

  GĐ1 thêm `"swaps": {"inc-1111111111": "doi-ca-no-2"}`.

  Thêm 24/12/2026: `"seen_version"` (tùy chọn) là giá trị `version` của phương án đang hiện trên màn hình. `version` có
  trong mọi biểu diễn phương án (`propose`, `plans`, sự kiện `plan.proposed`, `plan.decided`) và đổi khi lớp chặn đường
  đổi, khi sự vụ của một lệnh được ghim lại, đổi số người hoặc rời trạng thái chờ duyệt; không đổi khi chỉ đổi lời diễn
  giải. Không gửi thì không kiểm: bản web hiện tại chưa gửi, nên người chỉ huy vẫn chỉ thấy cờ `closures_changed`.
- **Kiểm tra theo thứ tự**:
  1. Phương án có thật, nếu không trả 404.
  2. Phương án còn `DE_XUAT` và luồng còn chờ, nếu không trả 409 "kế hoạch không còn chờ duyệt".
  3. POL-004 với vai trò người gửi, nếu sai quyền trả 403. Luồng vẫn đứng chờ, và không tác dụng phụ nào xảy ra.
  4. GĐ1: mỗi đội trong `swaps` có thật, `SAN_SANG`, không bị giữ ở phương án khác, nếu không trả 409 kèm lý do tiếng
     Việt. Đổi đội cho sự vụ đã tách cho nhiều đội (có lệnh trong `support_assignments`), hoặc đổi sang đội đang là
     đội hỗ trợ của một lệnh được duyệt trong cùng phương án, cũng trả 409 (T027, Vai A duyệt 18/12/2026).
  5. Có `seen_version`, có lệnh được duyệt, mà phương án đã đổi từ lúc xem: 409 kèm lý do; phương án vẫn chờ, không đội
     nào được giao. Tải lại phương án rồi quyết (ở chế độ đăng nhập phải xác thực lại). Trả hết lệnh về hàng chờ
     (`approve` rỗng) thì không kiểm. Bước này chạy trước bước 4.
- **200**: `DispatchPlan` với `status` là `DA_DUYET` (có ít nhất một lệnh được duyệt) hoặc `TU_CHOI`, kèm
  `approver_id`.
- **Tác dụng**:
  - lệnh được duyệt: sự vụ sang `ASSIGNED`, đội sang `DANG_LAM_NHIEM_VU`, tin `DA_GIAO_DOI` vào hộp thư đi (câu chữ do
    F16 và F18 chốt);
  - GĐ1 (T027): đội hỗ trợ của lệnh được duyệt cũng sang `DANG_LAM_NHIEM_VU` và vào `Incident.support_team_ids`;
    `PLAN:DE_XUAT` và `PLAN:DA_DUYET` ghi thêm `support_assignments`;
  - lệnh còn lại về `TRIAGED`;
  - nhật ký ghi `STATE:*` cho mỗi chuyển và `PLAN:DA_DUYET` hoặc `PLAN:TU_CHOI`.
- **Gửi lặp**: lần sau trả 409. Không giao đội lần hai, không thêm tin (AC-F14-11).

## GĐ1 — thao tác mới (dự kiến)

| Phương thức, đường dẫn | Vai trò | Kết quả |
|---|---|---|
| POST `/api/incidents/{incident_id}/escalate` | `chi_huy` | `TRIAGED` sang `ESCALATED`; vai trò khác hoặc hệ thống: 403 |
| GET `/api/incidents/{incident_id}/handover` | `truc_xa`, `chi_huy` | `HandoverCard` gợi ý, kèm `handed_over`: những nơi đã được gọi, ai bấm, lúc nào (đọc từ nhật ký); không gọi ra ngoài |
| POST `/api/incidents/{incident_id}/handover` | `truc_xa`, `chi_huy` | ghi `HANDOVER` khi người bấm "Đã chuyển"; hệ thống không tự gọi; trả lại thẻ với `handed_over` đã có nơi vừa ghi, để ca trực sau không gọi lại lần nữa |

Lệnh trả sự vụ từ `ESCALATED` về hàng chờ xã do F13 định nghĩa; F14 chỉ bảo đảm sự vụ đó vào lần đề xuất kế tiếp.
Tên đường dẫn GĐ1 chốt khi làm T037 và T039, rồi sinh lại kiểu bằng `pnpm gen:api`.
