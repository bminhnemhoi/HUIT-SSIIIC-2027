# Hợp đồng API: F18 — Lá chắn chính sách dạng mã

**Ngày**: 2026-12-10 · **Plan**: [../plan.md](../plan.md) · **Mô hình dữ liệu**: [../data-model.md](../data-model.md)

Danh tính demo GĐ0: header `X-Actor-Id` và `X-Actor-Role` (`backend/src/cuunan/api/deps.py`). Đây không phải
xác thực; F26 thay ở GĐ1. Mọi ví dụ dùng mã cán bộ tổng hợp.

## 1. Lỗi chính sách (đã có; thêm `reason_codes` ngày 23/12/2026)

Mọi điểm cuối gọi `policy.enforce` trả về khi kết quả khác CHO_PHEP:

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{
  "detail": "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt",
  "verdict": "HOI_NGUOI",
  "rules": ["POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt"],
  "reason_codes": ["REPORT_RELEASE_NEEDS_COMMANDER"]
}
```

- `verdict`: `CHAN` hoặc `HOI_NGUOI`.
- `rules`: các chuỗi "mã luật: lý do" của luật có kết quả bằng kết quả cuối (`PolicyDecision.reasons_vi`).
- `reason_codes` (thêm ngày 23/12/2026, F18 T060): mã lý do của đúng các luật trong `rules`, cùng thứ tự
  (`PolicyDecision.reason_codes`). Giao diện dịch lý do theo khóa `policy.<reason_code>` (F43). Bảng mã ở `docs/POLICY.md`,
  mục "Mã lý do". Khóa mới chỉ thêm vào, bên đọc cũ không phải đổi gì.
- Giao diện hiện "Lá chắn chính sách: cần người có thẩm quyền" (`web/src/lib/api/client.ts`, `describeError`).
- Không có danh tính: 401 `thiếu X-Actor-Id / X-Actor-Role (bản demo)`; vai trò lạ: 400.

## 2. `GET /api/reports/cap` và đường cũ `GET /api/reports/cap.xml` (xong ở GĐ0, T024)

Đã gộp vào feat/khung-du-an ở 756a361 (PR #46, commit 4c0c4b2, hợp đồng C3). `cap.xml` là đường cũ, giữ cho bản web
trước C3, đi qua cùng một cổng.

| | Trước (commit f79e2cc) | Sau T024 |
|---|---|---|
| Danh tính | Không cần | Bắt buộc (`ActorDep`) |
| Cổng | Không gọi | `XUAT_BAO_CAO`, `audience = cap_tren`, `format = CAP-1.2`, `identifier` |
| Nhật ký | Không ghi | `POLICY:HOI_NGUOI` hoặc `POLICY:CHAN` khi bị chặn; `REPORT:XUAT_CAP` khi xuất |

| Người gọi | Kết quả |
|---|---|
| Không danh tính | 401 |
| `truc_xa`, `doi_truong`, `quan_tri` | 403 `HOI_NGUOI` (POL-006), không trả tệp |
| `chi_huy` | 200 `application/xml`, một bản ghi `REPORT:XUAT_CAP` (payload: `audience`, `format`, `identifier`, `status`, `role`, `policy`, `incident_ids`, `sha256` của đúng tệp đã trả) |

Ví dụ (quickstart bước 4):

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/api/reports/cap
curl -s -H "X-Actor-Id: truc-xa-demo" -H "X-Actor-Role: truc_xa" http://127.0.0.1:8000/api/reports/cap
curl -s -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" http://127.0.0.1:8000/api/reports/cap | head -3
```

`GET /api/reports/sitrep` là bản xem nội bộ trên bàn trực, không đổi và không cần danh tính.

Phía giao diện (T025): `downloadCap(identity)` trong `web/src/lib/api/queries.ts` gửi hai header trên;
`reports-view.tsx` lấy danh tính từ `useIdentity`.

## 3. Hàng chờ hỏi người (mới, GĐ1, T043)

### `GET /api/policy/pending`

Danh tính bắt buộc; mọi vai trò xem được, chỉ `chi_huy` quyết được.

```json
[
  {
    "action_id": "pa-3f2c…",
    "action": "XUAT_BAO_CAO",
    "incident_id": null,
    "requested_by": "human:truc-xa-demo",
    "requested_at": "2025-11-19T21:40:00+07:00",
    "expires_at": "2025-11-19T23:40:00+07:00",
    "rules": [{"rule_id": "POL-006", "verdict": "HOI_NGUOI", "reason_vi": "Gửi báo cáo ra ngoài cần chỉ huy ký duyệt", "reason_code": "REPORT_RELEASE_NEEDS_COMMANDER"}],
    "status": "CHO",
    "preview": null
  }
]
```

`preview` (T063) là nội dung sẽ gửi nếu mục được duyệt, dựng bằng đúng mã lúc gửi:

| `action` | Trường của `preview` | Ai đọc được |
|---|---|---|
| `GUI_TIN_DAN` | `kind`, `template_id`, `ticket_code`, `channel`, `pushed` (`false`: chỉ lưu ở hộp thư đi), `body_vi`, `sms` (bản không dấu khi tin đi hoặc có thể đi bằng SMS, không thì `null`) | Quyền `outbox.read` |
| `GUI_DOI_TAC` | `kind`, `partner_name_vi`, `simulated`, `card_version`, `fields`, `hidden_fields` (đang che vì chưa đánh giá độc lập), `data_drift` (dữ liệu sự vụ đã khác thẻ) | Quyền `interop.send.propose` |

`null` khi mục không còn `CHO`, người gọi không có quyền, không dựng được nội dung, hoặc loại việc không có bản xem trước
(`XUAT_BAO_CAO`). Không bao giờ có số điện thoại hay khóa liên lạc. Bàn trực khóa nút duyệt của hai loại trên khi `preview` là
`null`, còn trường đang che, hoặc dữ liệu đã đổi. Máy chủ tự từ chối trường hợp dữ liệu đã đổi, chưa tự từ chối trường hợp
đang che.

### `POST /api/policy/pending/{action_id}/decision`

```json
{"approve": true, "note": "đã đối chiếu số liệu"}
```

| Người gọi | Kết quả |
|---|---|
| `chi_huy`, mục đang `CHO` | 200; `approve = true` thực hiện hành động đúng một lần, `false` hủy; ghi `POLICY_QUEUE:DA_DUYET` hoặc `POLICY_QUEUE:TU_CHOI` |
| Vai trò khác | 403 |
| Mục không còn `CHO`, kể cả mục đã quá `expires_at` (`HET_HAN`, T056) | 409 |
| `action_id` lạ | 404 |

Gọi lại cùng quyết định cho cùng `action_id` không thực hiện hành động lần hai (khóa chống lặp).

## 4. Sự kiện SSE (mới, GĐ1, T046)

Trên luồng sự kiện hiện có của bàn trực:

| Sự kiện | Khi nào | Dữ liệu |
|---|---|---|
| `policy.pending` | Một mục mới vào hàng chờ | `action_id`, `action`, `rules` |
| `policy.decided` | Người chỉ huy duyệt hoặc từ chối | `action_id`, `status` |

## 5. `GET /api/meta` (đã có)

Trả `policy_version` đang chạy; giao diện và người đánh giá đối chiếu với `payload.policy_version` trong nhật ký.
