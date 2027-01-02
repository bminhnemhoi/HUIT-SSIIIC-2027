# Hợp đồng HTTP: tra cứu và trả lời theo mã phiếu

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Cả hai điểm mở công khai, không cần đăng nhập, chạy OFFLINE trên máy cục bộ.

## 1. `GET /api/tickets/{code}` (đã có, GĐ0 sửa nhỏ)

- `code`: chuỗi; máy chủ cắt khoảng trắng hai đầu và viết hoa trước khi tra (AC-F16-07).
- **200**: đúng ba trường, không thêm trường nào (AC-F16-03):

```json
{ "ticket_code": "AT2S7S", "status_vi": "Đội đang tới", "updated_at": "2025-11-19T22:41:00+07:00" }
```

- **404**: `{"detail": "Không tìm thấy mã này"}` (thay câu chung "không tìm thấy: <mã>" chỉ cho điểm này).
- **429** (GĐ1): `{"detail": "Bạn tra cứu quá nhiều lần, thử lại sau ít phút. Khẩn cấp gọi 112."}`, kèm header
  `Retry-After` (AC-F16-24).

`status_vi` lấy từ bảng `PUBLIC_STATUS_VI` (`backend/src/cuunan/service/center.py:57-75`); không lộ trạng thái nội bộ.

## 2. `POST /api/tickets/{code}/reply` (mới), GĐ0

Thân yêu cầu (`CitizenReplyIn`):

```json
{ "kind": "an_toan" }
```

| Trạng thái sự vụ | `kind` | Kết quả | `message_vi` | `closed` |
|---|---|---|---|---|
| `STALE` | `an_toan` | Không đổi trạng thái; vào danh sách gọi lại với cờ người dân báo an toàn | `SE_GOI_LAI` | `false` |
| `STALE` | `con_nguy_hiem` | `STALE → TRIAGED`, xếp lại ưu tiên | `DA_DUA_LAI_HANG_DOI` | `false` |
| `RESOLVED` | `an_toan` | Không đổi | `DA_AN_TOAN_TRUOC` | `false` |
| `RESOLVED` | `con_nguy_hiem` | Sự vụ cũ không đổi; câu vào cổng như tin mới có mã phiếu cũ, mã cũ từ đó tra ra sự vụ mới (AC-F16-25, 25/12) | `DANG_XU_LY` | `false` |
| `REJECTED` (không phải do gộp) | `con_nguy_hiem` | `REJECTED → TRIAGED`, xếp lại ưu tiên (I6, 25/12) | `DA_DUA_LAI_HANG_DOI` | `false` |
| Có mã phiếu, sự vụ chưa lập xong | `an_toan` | Ghi `CITIZEN:REPLY`; thành cờ gọi lại khi lập xong (AC-F16-26, 25/12) | `SE_GOI_LAI` | `false` |
| Có mã phiếu, sự vụ chưa lập xong | `con_nguy_hiem` | Ghi `CITIZEN:REPLY`; bỏ lời báo an toàn trước đó nếu có | `DANG_XU_LY` | `false` |
| Trạng thái khác | `an_toan` | Không đổi; ghi `CITIZEN:REPLY`; GĐ1 thêm bằng chứng và đưa vào hàng chờ duyệt (AC-F16-14) | `SE_GOI_LAI` | `false` |
| Trạng thái khác | `con_nguy_hiem` | Mức, trạng thái, đội không đổi; ghi `CITIZEN:REPLY`; báo bàn trực (sự kiện `alert` loại `DAN_CON_NGUY_HIEM`) và giữ `citizen_danger_at` trên sự vụ, hàng đợi, danh sách gọi lại tới khi có người liên lạc (02/01) | `DANG_XU_LY` | `false` |

- **200**: `CitizenReplyOut` (data-model.md mục 2.2).
- **404**: như mục 1.
- **422**: `kind` không thuộc tập cho phép.
- **429** (GĐ1): dùng chung giới hạn với mục 1.

Tác nhân của mọi chuyển trạng thái: `Actor(HUMAN, "dan:<mã phiếu>", role=None)` (research.md R-03).
