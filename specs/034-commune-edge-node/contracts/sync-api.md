# Hợp đồng: API đồng bộ giữa nút và máy chủ (F34)

**Ngày**: 2026-12-11 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/api/edge_sync.py` (máy chủ),
`backend/src/cuunan/edge/client.py` (nút)

Mọi điểm dưới đây chỉ nút gọi, chỉ chạy khi `CUUNAN_ROLE=server`, và kiểm chữ ký nút trước mọi việc khác. Nút luôn là bên mở kết nối;
máy chủ không bao giờ gọi vào nút.

## 1. Chữ ký yêu cầu

Phần đầu được ký: `{"node_id", "ts", "method", "path", "body_sha256", "nonce"}` theo dạng chuẩn hóa của F02, ký Ed25519 bằng khóa riêng
của nút, gửi trong tiêu đề `X-Edge-Node`, `X-Edge-Ts`, `X-Edge-Nonce`, `X-Edge-Signature`. Máy chủ từ chối:

| Trường hợp | Mã | Ghi chú |
|---|---|---|
| Chữ ký sai, nút không tồn tại | 401 | Cùng một thân trả lời |
| Nút `thu_hoi` | 403 | Thân có `revoked = true`; nút hiện "Máy trạm đã bị thu hồi" và ngừng gửi |
| `ts` lệch quá 10 phút sau khi trừ độ lệch đã đo, hoặc `nonce` đã thấy trong 15 phút | 401 | Chống phát lại |

## 2. Điểm HTTP

| Phương thức, đường dẫn | Thân yêu cầu | Trả về | Lỗi |
|---|---|---|---|
| `POST /api/edge/enroll` | `code`, `public_key`, `software_version`, `protocol_version` (không ký; mã là bằng chứng) | `node_id`, `node_code`, `commune_code`, `snapshot_url`; ghi `EDGE:ENROLLED` | 400 cùng một thân cho mã sai, đã dùng, hết hạn; 409 khi xã đã có nút hiệu lực mà mã không cho thay |
| `POST /api/edge/heartbeat` | data-model.md mục 2.11 | `server_now`, `writer`, `takeover`, `feed_seq`, `min_protocol_version` | 426 khi phiên bản giao thức dưới mức tối thiểu |
| `POST /api/edge/batches` | `SyncBatch` (data-model.md mục 2.4), nén gzip | Kết quả lô | 409 kèm `expected_seq`; 413 khi quá cỡ; 426 |
| `GET /api/edge/feed?after=<feed_seq>&limit=500` | — | `items: FeedItem[]`, `next_after`, `has_more` | 410 khi `after` cũ hơn mốc giữ (nút phải lấy ảnh chụp) |
| `GET /api/edge/feed/stream` | `Last-Event-ID` | Luồng SSE các `FeedItem` của xã | — |
| `GET /api/edge/snapshot` | — | Ảnh chụp dữ liệu của xã tại `feed_seq` (sự vụ chưa đóng và đóng trong 7 ngày, đội, phương án, mục xung đột mở, tài khoản, tham chiếu theo `EDGE_REFERENCE_SET`) | — |
| `GET /api/edge/releases/{sha256}` | `Range` | Tệp của bản phát hành mô hình, tải từng phần (206); chỉ mục `release.available` của xã nút mới tải được | 403 khi bản không dành cho xã của nút; 404 khi không có; 416 khi `Range` sai |
| `PUT /api/edge/blobs/{sha256}` | `Content-Range` | 200 khi đủ và băm khớp; 308 kèm `Range` đã nhận | 422 khi băm không khớp |
| `POST /api/edge/handback` | `last_seq` | `writer = may_chu`; ghi `EDGE:WRITER_CHANGED` | 409 khi `applied_through ≠ last_seq` hoặc nút không phải nơi ghi |

## 3. Thứ tự xử lý một lô (máy chủ)

1. Kiểm chữ ký và trạng thái nút (mục 1); kiểm `protocol_version`.
2. Kiểm nối tiếp: `from_seq = applied_through + 1`, các `seq` liền. Sự kiện `seq ≤ applied_through` so băm nội dung với `edge_event_in`:
   trùng thì bỏ qua, khác thì cách ly với `gui_lai_khac_noi_dung`.
3. Kiểm chuỗi sự kiện: `prev_hash` của sự kiện đầu bằng `event_head_hash` đã neo; mỗi `hash` tính lại đúng.
4. Kiểm chuỗi nhật ký của nút trong các sự kiện `ledger.entry` theo cách của F02 (`verify`), nối tiếp `ledger_head` đã neo.
5. Mở một giao dịch. Với từng sự kiện theo `seq`: phân loại theo contracts/merge-rules.md; áp dụng qua tầng dịch vụ với `actor`, `at + offset`
   và nơi ghi đối chiếu; ghi `edge_event_in` kèm `outcome`; nâng `EntityRev`; ghi `commune_feed`.
6. Đối chiếu bản ghi do áp dụng sinh ra với bản ghi của nút (merge-rules.md mục 3). Khác thì hủy giao dịch, cách ly với `phat_lai_lech`.
7. Nâng `applied_through`, lưu `edge_ledger_entry` và `edge_ledger_segment`, ghi một `EDGE:MERGED`, ghi `batch.result` vào nguồn cấp.
   Đóng giao dịch.
8. Phát `edge.merged` (và `edge.conflict` cho mỗi mục mở) trên luồng SSE của máy chủ.

Lô bị cách ly: không sự kiện nào được áp dụng, `applied_through` giữ nguyên, ghi `EDGE:CHAIN_BROKEN`, mở mục cho quản trị trên màn máy trạm.
Nút nhận `status = cach_ly`, hiện "Đồng bộ bị dừng: cần quản trị kiểm tra" và tiếp tục làm việc như OFFLINE (sự kiện mới vẫn ghi).

## 4. Phía nút

- **Gửi**: một tác vụ nền đọc `edge_event` có `seq > acked_seq`, gom tối đa `CUUNAN_EDGE_BATCH_MAX` sự kiện hoặc `CUUNAN_EDGE_BATCH_MAX_KB`,
  gửi tuần tự (không gửi song song hai lô). `409` thì đặt lại con trỏ về `expected_seq − 1`. Lỗi mạng thì chờ lũy thừa 1, 2, 4… tối đa
  60 giây. Chạy ở mọi chế độ trừ OFFLINE. Khi ONLINE nút chỉ sinh sự kiện từ nguồn cục bộ (modem, ứng dụng hiện trường khi máy chủ không
  tới được) và đẩy ngay.
- **Kéo**: ONLINE nghe luồng SSE; DEGRADED kéo trang mỗi 10 giây; `410` thì lấy ảnh chụp rồi kéo tiếp.
- **Dựng lại**: mỗi `batch.result` làm nút bỏ phần áp dụng tạm của các `seq` đã xác nhận và lấy trạng thái từ nguồn cấp (research.md R-08).
- **Bản phát hành**: khi ONLINE, nút thấy `release.available` thì tải từng phần, kiểm chữ ký và băm (contracts/release-manifest.md mục 4 của F37), giữ tối đa hai bản (tệp chưa tải xong hoặc chưa kiểm băm, chữ ký không tính); chỉ bật khi nhận `release.activated`; `release.revoked` làm nút quay về bản trước nếu còn giữ, còn bản bị thu hồi chỉ là bản dự phòng thì chỉ bị xóa khỏi danh sách. Sau khi quay về tại chỗ nút giữ nguyên bản, bỏ qua `release.activated` không mới hơn lần quay về. Lệnh quay về tại chỗ ghi sự kiện `release.rolled_back` như mọi sự kiện khác của nút.
- **Tệp**: hàng `edge_blob_out` chỉ chạy khi ONLINE, hoặc khi người bấm "Gửi tệp ngay" ở DEGRADED.

## 5. Chuyển tiếp thao tác của bàn trực khi ONLINE

- Cán bộ luôn đăng nhập vào nút bằng tài khoản đã đồng bộ (F26, băm mật khẩu của xã), nên đổi chế độ không buộc đăng nhập lại.
- Khi nơi ghi là máy chủ, tiến trình của nút chuyển nguyên mọi yêu cầu ghi `/api/*` của bàn trực lên máy chủ, ký bằng khóa nút và thêm
  tiêu đề `X-Edge-On-Behalf-Of: <user_id>` vào phần được ký. Máy chủ coi người gọi là cán bộ đó với phạm vi bị giới hạn ở xã của nút, kiểm
  trạng thái khóa của tài khoản trên máy chủ, rồi kiểm quyền như mọi yêu cầu (`require(op)` của F26). Người dùng của xã khác trong tiêu đề
  thì 403.
- Nút trả nguyên trả lời của máy chủ và không ghi gì vào dữ liệu của mình; bản sao cập nhật qua nguồn cấp. Máy chủ không trả lời trong 10
  giây thì bàn trực báo "Không gửi được lên trung tâm, thao tác chưa được thực hiện" (AC-F34-09).
- Yêu cầu đọc được trả từ bản sao của nút, kèm `feed_seq` để bàn trực biết độ mới.
- Ứng dụng hiện trường (F29) đồng bộ với nút theo cùng cách: chuyển lên máy chủ khi nơi ghi là máy chủ, xử lý tại nút khi nút là nơi ghi.

## 6. Bộ giả lập đường truyền

### `FlakyTransport` (kiểm thử, `backend/tests/edge/flaky.py`)

Lớp vận chuyển httpx bọc ứng dụng máy chủ trong cùng tiến trình. Nhận `FaultPlan` có hạt giống:

| Lỗi | Ý nghĩa |
|---|---|
| `drop_request` | Yêu cầu không tới máy chủ |
| `drop_response` | Máy chủ đã xử lý xong, trả lời không về tới nút |
| `duplicate` | Yêu cầu tới máy chủ hai lần |
| `swap_next` | Lô này tới sau lô kế tiếp |
| `cut_body` | Thân bị cắt giữa chừng |
| `delay_ms`, `bandwidth_kbps` | Chậm, giới hạn băng thông |

### `cuunan-linksim` (demo và diễn tập, `backend/src/cuunan/edge/linksim.py`)

Proxy HTTP giữa nút và máy chủ. `GET /` là trang điều khiển ghi "mô phỏng"; `POST /control` nhận `{"link": "up" | "down", "faults":
FaultPlan}`. Khi `down`, mọi yêu cầu nhận lỗi kết nối. Mỗi lần đổi ghi một dòng vào `data/edge_sim/linksim.log`.
