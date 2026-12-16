# Hợp đồng: phạm vi đa thuê bao (F33)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/province/scope.py`

## 1. Nguồn phạm vi

- Phạm vi là `UserScope` của tài khoản đã đăng nhập (F26, GĐ1). Không tiêu đề, tham số hay thân yêu cầu nào đổi được phạm vi.
- `ScopeResolver.resolve(actor) -> ResolvedScope` trả: vai, đơn vị hiệu lực, tập mã xã (mã tỉnh mở rộng theo cây `OrgUnit` cùng
  `tree_version`), các tiếp quản hiệu lực mà người dùng được hưởng (vai tỉnh, xã thuộc tỉnh của họ).
- Tác nhân hệ thống (`system`, `model`) không đi qua bộ lọc phạm vi; chúng không gọi điểm vào HTTP.

## 2. Hành vi từ chối

| Tình huống | Mã trả về | Thân | Nhật ký |
|---|---|---|---|
| Đọc một đối tượng ngoài phạm vi, hoặc mã không tồn tại | 403 | `{"detail": "Bạn không có quyền xem dữ liệu này."}` như nhau cho cả hai | `ACCESS:CROSS_SCOPE_DENIED` (chỉ khi đối tượng tồn tại hoặc mã có dạng hợp lệ) |
| Danh sách | 200 | Chỉ dòng trong phạm vi; không báo số dòng bị lọc | Không |
| Ghi của bàn trực xã bởi vai tỉnh, xã không bị tiếp quản | 403 | "Thao tác này thuộc bàn trực xã. Tỉnh chỉ làm được khi đang tiếp quản xã." | Không (thao tác bị chặn trước luật) |
| Giao đội của xã mất kết nối khi chưa tiếp quản | 403 | "Xã đang mất kết nối; cần chỉ huy tỉnh tiếp quản trước khi giao đội của xã." | Không |
| Tài khoản `tong_hop_quoc_gia` gọi điểm ngoài danh sách cho phép | 403 | "Tài khoản tổng hợp chỉ tải được bản tổng quan đã xuất." | Không |

## 3. Điểm đọc × vai

`xã` = xã trong phạm vi tài khoản; `tỉnh` = mọi xã thuộc tỉnh hiệu lực; `—` = 403.

| Điểm đọc | `truc_xa`, `chi_huy` | `doi_truong` | `truc_tinh`, `chi_huy_tinh` | `tong_hop_quoc_gia` |
|---|---|---|---|---|
| `GET /api/incidents`, `GET /api/incidents/{incident_id}` | xã | sự vụ của đội (F26) | tỉnh | — |
| `GET /api/reviews` | xã | — | tỉnh | — |
| `GET /api/teams` | đội của xã | đội của mình | đội của tỉnh và đội của xã thuộc tỉnh | — |
| `GET /api/dispatch/plans` | phương án có sự vụ của xã | — | phương án có sự vụ thuộc tỉnh | — |
| `GET /api/ledger`, `GET /api/ledger/verify` | bản ghi gắn xã (quyền theo F26) | — | bản ghi gắn xã thuộc tỉnh và bản ghi của tỉnh | — |
| `GET /api/outbox` | tin của sự vụ thuộc xã (quyền theo F26) | — | tỉnh | — |
| `GET /api/reports/sitrep`, `GET /api/reports/cap.xml` | xã | — | tỉnh | — |
| `GET /api/events` (SSE) | sự kiện của xã | sự kiện của đội | sự kiện của tỉnh và sự kiện `province.*` | — |
| `GET /api/province/*` | — | — | tỉnh | — |
| `GET /api/national/overviews/{id}` | — | — | bản của tỉnh mình | bản đã xuất |
| `GET /api/tickets/{code}` | Công khai cho người dân như hiện nay (F16); không trả dữ liệu ngoài trạng thái | | | |

## 4. Thao tác ghi × vai (các dòng thêm vào bảng quyền của F26)

| Thao tác | `truc_xa` | `chi_huy` | `truc_tinh` | `chi_huy_tinh` | `tong_hop_quoc_gia` |
|---|---|---|---|---|---|
| Duyệt, sửa, đổi mức, gọi lại, sửa vị trí sự vụ (F13) | xã | xã | chỉ xã bị tiếp quản | chỉ xã bị tiếp quản | — |
| Leo thang (F14) | — | xã | — | — | — |
| Trả sự vụ về hàng chờ xã (F13) | — | xã | — | chỉ xã bị tiếp quản | — |
| Cập nhật trạng thái đội (`POST /api/teams/{team_id}/status`) | đội của xã | đội của xã | đội của tỉnh; đội của xã bị tiếp quản | đội của tỉnh; đội của xã bị tiếp quản | — |
| Duyệt phương án dùng đội của xã (F14) | — | xã | — | chỉ xã bị tiếp quản | — |
| Duyệt phương án dùng đội của tỉnh | — | — | — | tỉnh | — |
| Nhận đề nghị hỗ trợ | — | — | tỉnh | tỉnh | — |
| Trả lại đề nghị hỗ trợ | — | — | — | tỉnh | — |
| Gán xã sở hữu cho sự vụ chưa rõ xã | — | — | tỉnh | tỉnh | — |
| Bắt đầu tiếp quản | — | — | — | tỉnh (xã mất kết nối) | — |
| Trả quyền | — | xã (khi xã có kết nối) | — | tỉnh | — |
| Chạy what-if | — | — | tỉnh | tỉnh | — |
| Soạn bàn giao ca, xác nhận nhận ca | — | — | tỉnh | tỉnh | — |
| Dựng bản xem trước tổng quan quốc gia | — | — | tỉnh | tỉnh | — |
| Duyệt xuất tổng quan quốc gia | — | — | — | tỉnh | — |
| Đổi đơn vị hiệu lực của phiên | trong `unit_codes` | trong `unit_codes` | trong `unit_codes` | trong `unit_codes` | — |

Hạ mức P1 trong lúc tiếp quản theo đúng luật hạ P1 của F13, F18 (kèm lý do, chỉ người).

## 5. Sự kiện trực tiếp

Mỗi kết nối SSE mang `ResolvedScope` lúc mở; mỗi sự kiện có `commune_code` (hoặc `province_code`) và chỉ gửi cho kết nối có phạm vi chứa
mã đó. Khi phạm vi hay tiếp quản đổi, máy chủ đóng kết nối để trình duyệt mở lại với phạm vi mới.

## 6. Chính sách hàng Postgres (khi F27 bật Postgres)

Mỗi giao dịch của một yêu cầu đặt `SET LOCAL app.scope_communes = '<mã xã, …>'` và `SET LOCAL app.scope_province = '<mã tỉnh>'` từ
`ResolvedScope`. Chính sách `USING (commune_code = ANY (string_to_array(current_setting('app.scope_communes'), ',')))` trên
`incident`, `team_owner` (theo `owner_unit`), `support_request`, `takeover`, `shift_handover` (theo tỉnh). Tác nhân hệ thống dùng vai cơ
sở dữ liệu riêng có `BYPASSRLS`, không bao giờ dùng cho yêu cầu của người.
