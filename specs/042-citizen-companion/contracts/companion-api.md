# Hợp đồng: điểm HTTP của trợ lý đồng hành (F42)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/companion/api.py` (gắn vào `cuunan-api`)

Thân lỗi theo RFC 9457 (`application/problem+json`, trường `code` như mục 6). Không điểm nào trả văn bản tin chưa che, số liên lạc hay họ
tên. Điểm công khai (mục 1, 2) không cần đăng nhập, có giới hạn tần suất theo địa chỉ và theo mã phiếu; điểm bàn trực (mục 4, 5) đòi danh tính
và thao tác theo bảng quyền của F26 (mục 3), từ chối thì 403 và `AUTH:TU_CHOI`.

## 1. Trang đồng hành (công khai)

| Điểm | Kết quả |
|---|---|
| `GET /api/companion/session?ticket=<mã>&k=<khóa trang>` | Phiên trang đồng hành: mã phiếu, mã xã, trạng thái hiển thị của F16, có đợt điểm danh đang mở không (nút của F32), phiên bản gói nội dung. `k` là khóa ngẫu nhiên trong đường dẫn của tin xác nhận (F16); sai thì 404 như mã không có |
| `POST /api/companion/messages` | Thân `{ticket, k, update_id, composed_at, text, battery_pct?}`: chuyển vào cổng F05 kênh `web` với `update_id` làm mã chống trùng; trả `{status: "da_nhan" \| "trung", received_at}`. Trả lời của trợ lý về sau đọc ở điểm dưới |
| `GET /api/companion/replies?ticket=<mã>&k=…&after=<giờ>` | Các câu trả lời đã gửi cho phiếu qua kênh web: mã mẫu, phiên bản, nội dung có nhãn tin tự động, giờ |
| `GET /api/companion/guide/{commune_code}` | Gói nội dung (contracts/companion-catalog.md mục 5) |

Giới hạn: 30 yêu cầu mỗi phút mỗi địa chỉ, 10 tin mỗi phút mỗi phiếu `[Mục tiêu]`; vượt thì 429 `RATE_LIMITED` kèm `Retry-After`.

## 2. Người thân (công khai)

| Điểm | Kết quả |
|---|---|
| `POST /api/companion/relatives/verify` | Thân `{phone}`: gửi mã 6 chữ số; luôn trả 202 `{verification_id}` |
| `POST /api/companion/relatives/verify/{id}` | Thân `{code}`: đúng thì trả `{relative_token}` (hạn 30 ngày, gắn `relative_ref`); sai 422 `CODE_WRONG`; quá 5 lần 429 `TOO_MANY_ATTEMPTS` |
| `POST /api/companion/relatives/subscriptions` | `Authorization: Bearer <relative_token>`, thân `{household_phone}`: luôn trả 202 cùng câu `{message_vi}` cố định; lời mời gửi trong hàng việc (contracts/relative-circle.md mục 2) |
| `GET /api/companion/relatives/subscriptions` | Đăng ký của người thân: `subscription_id`, ba số cuối số của hộ, trạng thái, hạn; không có thông tin hộ khi chưa `dang_theo_doi` |
| `DELETE /api/companion/relatives/subscriptions/{id}` | Người thân tự hủy |
| `POST /api/companion/relatives/subscriptions/{id}/last-seen` | Thân `{at, contact_method, battery_pct?, note?}`: chỉ khi `dang_theo_doi`; khác thì 404 (không lộ trạng thái); lưu `LastSeen` nguồn `nguoi_than` |

## 3. Thao tác và vai (đề nghị chủ F26 thêm, [[T:f26_touch]])

| Thao tác | `truc_xa` | `chi_huy` | `duyet_noi_dung` (mới) | `y_te` (mới) | `quan_tri` |
|---|---|---|---|---|---|
| `companion.queue.read` | có | có | — | — | — |
| `companion.queue.answer` | có | có | — | — | — |
| `companion.template.read` | có | có | có | có | có |
| `companion.template.approve` | — | — | có | có (chỉ mẫu `y_te`) | — |
| `companion.template.revoke` | — | — | có | có (chỉ mẫu `y_te`) | — |
| `companion.guide.publish` | — | — | có | — | — |
| `companion.commune.configure` | — | có (xã của mình) | — | — | có |
| `companion.relative.record_consent` | có | — | — | — | — |
| `companion.relative.approve_consent` | — | có | — | — | — |
| `companion.relative.read` | — | có | — | — | — |

## 4. Bàn trực: hàng câu hỏi, danh mục, cấu hình

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `GET /api/companion/queue?status=cho` | `companion.queue.read` | Mục theo thứ tự ở data-model.md mục 2.4: văn bản đã che của từng câu, mã sự vụ, mức, thời gian chờ, lý do, cờ |
| `POST /api/companion/queue/{item_id}/answer` | `companion.queue.answer` | Thân `{template_id}`; chỉ mẫu dùng được của xã; qua POL-002 và luật tin đồng hành; 409 `TEMPLATE_NOT_USABLE`, `ITEM_CLOSED` |
| `POST /api/companion/queue/{item_id}/called-back` | `companion.queue.answer` | Thân `{note?}`; `da_goi_lai` |
| Sự kiện SSE `companion.queue` trên kênh bàn trực | `companion.queue.read` | `{item_id, status, flag_danger, count_waiting}` |
| `GET /api/companion/templates?kind=&status=` | `companion.template.read` | Danh mục kèm duyệt, hạn, số lần dùng 30 ngày |
| `POST /api/companion/templates/{id}/approve`, `/revoke` | `companion.template.approve`, `.revoke` | contracts/companion-catalog.md mục 3; 409 `SELF_APPROVAL`, `WRONG_ROLE_FOR_KIND` |
| `PUT /api/companion/communes/{code}/templates/{id}`, `PUT …/config` | `companion.commune.configure` | contracts/companion-catalog.md mục 4 |
| `POST /api/companion/communes/{code}/guide/publish` | `companion.guide.publish` | contracts/companion-catalog.md mục 5 |

## 5. Bàn trực: đồng ý trực tiếp cho hộ

| Điểm | Thao tác | Kết quả |
|---|---|---|
| `POST /api/companion/relatives/consents` | `companion.relative.record_consent` | Thân `{household_id, relative_phone, reason}`: tạo đăng ký `cho_dong_y` với `consent_via = can_bo_ghi`, chờ chỉ huy |
| `POST /api/companion/relatives/consents/{id}/approve` | `companion.relative.approve_consent` | `dang_theo_doi`; 409 `SELF_APPROVAL` khi người duyệt là người ghi; gửi `NT_DA_DONG_Y_CAN_BO` cho hộ nếu hộ có số |
| `GET /api/companion/households/{id}/followers` | `companion.relative.read` | Ba số cuối của người theo dõi, trạng thái, hạn |

## 6. Mã lỗi

`RATE_LIMITED`, `CODE_WRONG`, `TOO_MANY_ATTEMPTS`, `TEMPLATE_NOT_USABLE`, `ITEM_CLOSED`, `SELF_APPROVAL`, `WRONG_ROLE_FOR_KIND`,
`NOT_FOUND` (cũng dùng cho mã phiếu sai, khóa trang sai, đăng ký không phải của người gọi), `POLICY_BLOCKED` (kèm `rule_id`).

## 7. Kiểm thử

- `backend/tests/companion/test_api_public.py` ([[T:api_public_test]]): khóa trang sai trả 404 như mã không có; giới hạn tần suất; `update_id` trùng.
- `backend/tests/companion/test_api_console.py` ([[T:queue_test]]): quyền theo mục 3, thứ tự hàng, trả lời bằng mẫu, gọi lại.
