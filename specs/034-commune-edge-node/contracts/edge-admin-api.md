# Hợp đồng: API quản trị nút, hàng xung đột và trang sức khỏe (F34)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/api/edge_admin.py`

Điểm của máy chủ đi qua `ScopeResolver` (F33) và `require(op)` (F26). Vai ở cột "Ai gọi" là vai được phép; vai khác nhận 403.

## 1. Điểm HTTP trên máy chủ

| Phương thức, đường dẫn | Ai gọi | Trả về | Lỗi |
|---|---|---|---|
| `POST /api/edge/enrollment-codes` | `quan_tri` | `code` (chỉ hiện một lần), `expires_at`; thân yêu cầu `commune_code`, `replace_node_id` (tùy chọn); ghi `EDGE:ENROLLMENT_ISSUED` | 409 khi xã đã có nút hiệu lực mà không chọn thay; 422 khi xã không có trong cây |
| `GET /api/edge/nodes` | `quan_tri`, `chi_huy_tinh`, `truc_tinh` | Mỗi nút: xã, trạng thái, nhịp cuối, độ lệch đồng hồ, phiên bản, `running_release`, `release_hold`, `pending_events`, `applied_through`, số mục xung đột mở, số lô cách ly, cờ cảnh báo (`lech_dong_ho`, `mat_nhip`, `can_cap_nhat`, `lo_cach_ly`, `chay_ban_thu_hoi`: `running_release` là một bản đã bị thu hồi) | — |
| `GET /api/edge/nodes/{node_id}` | như trên | Như trên kèm bản rút gọn `NodeHealth` cuối, 20 lô gần nhất | 404 ngoài phạm vi dùng cùng thân 403 của F33 |
| `POST /api/edge/nodes/{node_id}:revoke` | `quan_tri` | Nút `thu_hoi`; ghi `EDGE:REVOKED`; nơi ghi của xã về `may_chu` | 422 khi lý do dưới 10 ký tự; 409 khi đã thu hồi |
| `POST /api/edge/nodes/{node_id}:import` | `quan_tri` | 202 kèm `import_id`; thân là tệp xuất nhật ký sự kiện của nút cũ (`cuunan-edge export-events`) và `confirmed_by` | 409 khi nút chưa `thu_hoi`; 422 khi chuỗi không kiểm được bằng khóa công khai cũ |
| `POST /api/edge/imports/{import_id}:confirm` | `chi_huy` của xã | Chạy hợp nhất như một lô với `origin` là nút cũ; ghi `EDGE:IMPORTED` | 403 khi không phải chỉ huy của xã |
| `GET /api/edge/batches?status=cach_ly` | `quan_tri` | Lô cách ly kèm lý do, `seq` lỗi, trường khác (với `phat_lai_lech`) | — |
| `GET /api/communes/{commune_code}/writer` | mọi vai trong phạm vi | `CommuneWriter` | — |
| `GET /api/sync-conflicts?status=mo&commune_code=` | `truc_xa`, `chi_huy` của xã; `truc_tinh`, `chi_huy_tinh` | Mục xung đột kèm hai phía (bản ghi, tác nhân, thời điểm đã chỉnh), các cách xử lý đang mở và lý do nếu tắt | — |
| `POST /api/sync-conflicts/{conflict_id}:resolve` | `chi_huy` của xã; `chi_huy_tinh` khi mục có phía tỉnh | Mục `da_xu_ly` và kết quả thao tác thật (merge-rules.md mục 4) | 409 khi đã xử lý hoặc cách xử lý đang tắt; 422 khi lý do dưới 5 ký tự; 403 vai sai; lỗi của luật chính sách trả nguyên |

## 2. Điểm HTTP trên nút

| Phương thức, đường dẫn | Ai gọi | Trả về |
|---|---|---|
| `GET /api/edge/health` | mọi vai đã đăng nhập ở nút | `NodeHealth` đầy đủ (data-model.md mục 2.8) |
| `GET /api/edge/status` | mọi vai đã đăng nhập ở nút | `mode`, `writer`, `syncing` (đúng khi đang trả nơi ghi), `pending_events`, `takeover`, `last_beat_ok_at`, `feed_seq` |
| `POST /api/edge/blobs:send-now` | `truc_xa`, `chi_huy` | Bắt đầu gửi tệp ở DEGRADED |

## 3. Giao diện

| Trang | Nội dung |
|---|---|
| Dải trên bàn trực xã (F12) | Nhãn chế độ (F19), nơi ghi "Đang làm việc trên máy trạm tại xã" hoặc "Đang làm việc trên trung tâm", "Đang đồng bộ…" khi trả nơi ghi, số sự kiện chờ, "Tỉnh đang tiếp quản từ …" |
| Hàng xung đột (F12) | Gộp mục của F34 và `FieldConflict` của F29, cột nguồn; mỗi mục hiện hai phía cạnh nhau, cách xử lý, ô lý do; mục quá thời gian nhắc có viền cảnh báo |
| `/may-tram` (máy chủ) | Bảng nút của `GET /api/edge/nodes`, lọc theo cờ; tạo mã ghi danh, thu hồi, lô cách ly (chỉ `quan_tri` thấy nút thao tác) |
| `/suc-khoe` (nút) | `NodeHealth` theo nhóm: đường truyền, đồng bộ, đĩa và mã hóa, gói cài, mô hình và bản đồ, modem; mọi mục mô phỏng ghi "mô phỏng" |

Mọi trang dùng hệ thiết kế của F41 (nhãn chế độ, nhãn "mô phỏng", màu trạng thái).

## 4. Dòng lệnh (`cuunan-edge`, `backend/src/cuunan/edge/cli.py`)

| Lệnh | Việc |
|---|---|
| `cuunan-edge enroll --server <url> --code <mã>` | Sinh khóa, ghi danh, nạp ảnh chụp (trình cài gọi) |
| `cuunan-edge status` | In `GET /api/edge/status` |
| `cuunan-edge export-events --out <tệp>` | Xuất nhật ký sự kiện và chuỗi nhật ký của nút (dùng khi nhập từ nút cũ) |
| `cuunan-edge ledger-export --node <node_id> --out <tệp>` | Xuất chuỗi của một nút kèm các bản neo (máy chủ) |
| `cuunan-edge verify --node <node_id>` | Kiểm chuỗi của nút từ đầu tới bản neo cuối |
