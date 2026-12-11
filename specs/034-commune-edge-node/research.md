# Nghiên cứu (Phase 0): F34 — Nút biên cấp xã

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F01 (PR #17), F02 (PR #18), F19
(PR #10), F26 (PR #11), F27, F09 (PR #20), F05 (PR #23), F29 (PR #34), F30 (PR #35), F33 (PR #37); đề án mục 4.1 (A4, A7, A8), mục
4.4 (ba tầng, ba chế độ, quy tắc đồng bộ và xung đột), mục 7.3; `docs/tong-the/04-ha-tang.md` mục 4 (không dùng tự hợp nhất, chưa dùng
hàng đợi tin nhắn riêng).

## R-01 Mô hình đồng bộ: nhật ký sự kiện theo nút, máy chủ là nơi hợp nhất duy nhất

- **Quyết định**: mỗi nút giữ một nhật ký sự kiện chỉ ghi thêm (bảng `edge_event` trong cơ sở dữ liệu của nút, cùng giao dịch với thay
  đổi dữ liệu mà sự kiện mô tả). Nút đẩy sự kiện lên máy chủ theo lô qua HTTPS; máy chủ là nơi duy nhất quyết định sự kiện nào được áp
  dụng, sự kiện nào vào hàng xung đột. Nút kéo về nguồn cấp đã hợp nhất của xã mình và dựng lại dữ liệu từ đó (R-08). Không có đồng bộ
  giữa hai nút.
- **Lý do**: đề án mục 4.4 quy tắc 3 (xung đột đưa cho người) và quyết định ở `04-ha-tang.md` mục 4 loại mọi cơ chế tự chọn bên thắng.
  Một nơi hợp nhất duy nhất có toàn cảnh (sự kiện của nút, của tỉnh khi tiếp quản, tin tới máy chủ) nên phát hiện được vi phạm bất biến
  giữa các nguồn; F33 R-11 đã giao việc này cho F34. Ghi sự kiện cùng giao dịch với dữ liệu (mẫu "hộp thư đi") bảo đảm không có thay
  đổi nào trên nút mà thiếu sự kiện, kể cả khi mất điện giữa chừng.
- **Loại**:
  - Thư viện tự hợp nhất kiểu CRDT: tự chọn bên thắng, trái quyết định của đội.
  - Sao chép logic hai chiều của cơ sở dữ liệu: đồng bộ theo dòng, không biết bất biến của máy trạng thái; khi trùng thì dừng sao chép
    hoặc giữ bản sau, không có hàng cho người.
  - Kho tài liệu có đồng bộ sẵn (kiểu CouchDB): tự chọn một bản thắng tất định để đọc, bản kia chỉ nằm trong danh sách xung đột; bàn
    trực sẽ hiện bản "thắng" như thể đã được quyết.
  - Hàng đợi tin nhắn có nút lá cho thiết bị biên: vận chuyển tốt nhưng vẫn cần bộ hợp nhất riêng, và `04-ha-tang.md` mục 4 chỉ thêm
    hàng đợi tin nhắn khi đo thấy độ trễ tiếp nhận vượt mục tiêu ở tải nhiều xã. Giữ làm phương án khi có số đo đó.

## R-02 Đơn vị đồng bộ là thao tác miền, không phải dòng dữ liệu

- **Quyết định**: mỗi `SyncEvent` mô tả một thao tác miền đã xảy ra trên nút: tin gốc nhận vào, sự vụ tạo, trường sửa, chuyển trạng thái
  (`from`, `to`, tác nhân, lý do), lệnh giao đội, trạng thái đội, thao tác của ứng dụng hiện trường (F29), bản ghi nhật ký của nút, nút quay về bản phát hành trước (`release.rolled_back`, F37). Danh
  sách loại đóng, mỗi loại một lược đồ Pydantic. Máy chủ áp dụng sự kiện bằng chính hàm dịch vụ và `transition()` (truyền `actor` và
  `at` gốc, `backend/src/cuunan/domain/state_machine.py:74-97`).
- **Lý do**: AG5 cấm ghi thẳng trạng thái; chỉ khi đi lại qua máy trạng thái với tác nhân và vai gốc thì máy chủ mới kiểm được I1, I2,
  I6 và luật chính sách. Biết "nút muốn chuyển từ A sang B" mới phân biệt được thay đổi giao hoán với xung đột (R-05); sao chép dòng chỉ
  thấy "giá trị mới".
- **Loại**: thu thay đổi dòng từ cơ sở dữ liệu của nút (mất ý định, bỏ qua máy trạng thái); gửi ảnh chụp toàn bộ dữ liệu xã (không biết
  bên nào đổi gì, nặng trên 4G).

## R-03 Đúng một lần, đúng thứ tự

- **Quyết định**:
  - Mỗi nút đánh số `seq` liền từ 1, tăng trong cùng giao dịch ghi sự kiện. Máy chủ giữ `applied_through` cho mỗi nút.
  - Lô `[from_seq, to_seq]` chỉ được nhận khi `from_seq = applied_through + 1`. Lô có khe hở hay đến trước lô trước bị từ chối với
    `409` và `expected_seq`; nút gửi lại từ đó.
  - Sự kiện `seq ≤ applied_through` là gửi lại: so băm nội dung; trùng thì bỏ qua và trả kết quả cũ, khác thì cách ly lô (dấu hiệu sửa
    dữ liệu).
  - Một lô được áp dụng trong một giao dịch của máy chủ cùng việc nâng `applied_through` và ghi bản neo (R-04), nên trả lời bị mất thì
    lần gửi lại chỉ nhận kết quả cũ.
  - Mã sự vụ và mã phiếu tạo trên nút mang đoạn mã nút: mã phiếu của nút dài 8 ký tự (2 ký tự mã nút và 6 ký tự ngẫu nhiên, vẫn khớp
    mẫu `^[A-Z0-9]{6,10}$` ở `backend/src/cuunan/domain/models.py:287`), mã của máy chủ giữ 6 ký tự (`backend/src/cuunan/service/center.py:194`).
- **Lý do**: mất mạng giữa lúc gửi là chuyện thường; thứ tự theo `seq` không phụ thuộc đồng hồ của nút (R-13). Giao dịch gộp "áp dụng và
  nâng vạch" là cách duy nhất để vừa không mất vừa không lặp khi trả lời bị rớt (AC-F34-11).
- **Loại**: thứ tự theo thời điểm của nút (đồng hồ lệch); khóa idempotency ngẫu nhiên cho từng sự kiện mà không có `seq` liền (không phát
  hiện được sự kiện bị mất ở giữa); nhận lô lệch thứ tự rồi tự sắp lại ở máy chủ (phải giữ lô chờ, phức tạp mà không lợi gì khi nút có
  thể gửi lại).

## R-04 Chuỗi băm của nút và bản neo trên máy chủ

- **Quyết định**:
  - Mỗi `SyncEvent` mang `prev_hash` và `hash` theo dạng chuẩn hóa của F02 (`json.dumps(..., sort_keys=True, separators=(",", ":"))`,
    SHA-256). Sự kiện đầu tiên của nút là `EDGE:CHAIN_START`, chứa mã nút, mã xã và băm của bản ghi danh, nên chuỗi gắn với lần ghi danh.
  - Nhật ký quyết định của nút là một `DecisionLedger` riêng (cùng lớp, cùng dạng chuẩn hóa của F02). Mỗi bản ghi của nút đi lên dưới dạng
    sự kiện loại `ledger.entry`.
  - Trước khi áp dụng một lô, máy chủ kiểm: chuỗi sự kiện nối tiếp băm đã neo; chuỗi nhật ký của nút liền và đúng băm; chữ ký lô (R-10).
  - Khi áp dụng, các bản ghi mà `transition()` và luật chính sách sinh ra **không** nối vào chuỗi của máy chủ: chúng ghi vào một nơi ghi
    đối chiếu và phải trùng (tác nhân, hành động, sự vụ, thời điểm, payload) với bản ghi của nút trong lô. Trùng: máy chủ lưu bản ghi của
    nút vào kho chuỗi của nút (`edge_ledger_entry`). Khác: cách ly lô như chuỗi hỏng.
  - Mỗi lô áp dụng xong ghi đúng một bản ghi `EDGE:MERGED` vào chuỗi của máy chủ: mã nút, đoạn `seq`, băm cuối của chuỗi sự kiện, `seq`
    và băm cuối của nhật ký nút, số sự kiện áp dụng, số mục xung đột mở. Đây là bản neo theo dạng `{seq, hash}` của F02.
- **Lý do**: một quyết định ra trên nút thì có đúng một bản ghi, ở chuỗi của nút; máy chủ không ghi trùng mà neo chuỗi đó vào chuỗi của
  mình, nên đếm quyết định khi kiểm toán không bị gấp đôi (I7). Áp dụng lại và đối chiếu bắt được nút chạy sai phiên bản luật hoặc bị sửa
  rồi tính lại băm cho khớp. Chuỗi sự kiện bảo vệ cả những thay đổi không phải quyết định (tin gốc, sửa trường).
- **Loại**: máy chủ ghi lại mọi quyết định của nút vào chuỗi của mình (hai bản ghi cho một quyết định); chỉ băm cả lô (sửa một sự kiện
  giữa hai lô không bị phát hiện); cây Merkle cho mỗi lô (không cần ở 500 đến 5.000 sự kiện, kiểm chuỗi tuyến tính đủ nhanh).

## R-05 Phân loại sự kiện khi hợp nhất

- **Quyết định**: máy chủ giữ `entity_rev(kind, id, rev, origin)` cho sự vụ và đội, tăng mỗi lần áp dụng một thay đổi (không đổi lược đồ
  `Incident`, `Team` của F01). Mỗi sự kiện của nút mang `base_rev` là `rev` mà nút thấy ở lần hợp nhất trước. Máy chủ xét từng sự kiện
  theo `seq`:

| Điều kiện | Phân loại |
|---|---|
| Sự kiện mang mã xã khác xã của nút | Từ chối, ghi `EDGE:SCOPE_REJECTED` |
| Từ `base_rev` tới nay thực thể chỉ đổi bởi chính nút này | Áp dụng |
| Có thay đổi từ nguồn khác, sự kiện giao hoán được (thêm tin gốc, thêm bằng chứng, ghi chú, sửa trường mà bên kia không sửa) | Áp dụng |
| Chuyển trạng thái `from → to`, trạng thái hiện tại vẫn là `from` | Áp dụng |
| Chuyển trạng thái, trạng thái hiện tại đã là `to` (hai bên ra cùng kết quả) | Ghi làm bằng chứng, không áp dụng lần hai |
| Chuyển trạng thái, trạng thái hiện tại khác cả `from` và `to` | Xung đột `hai_trang_thai` |
| Giao đội T, T có nhiệm vụ khác trên máy chủ mà khung giờ (đã chỉnh độ lệch) chồng lên | Xung đột `doi_trung_gio` |
| Sự vụ mới, bộ gộp trùng (`Deduplicator.best_match`, `backend/src/cuunan/fusion/dedup.py:127-140`) thấy một sự vụ do nguồn khác tạo trong lúc mất kết nối vượt ngưỡng | Tạo sự vụ, mở xung đột `nghi_trung` (không gộp) |
| Thao tác của ứng dụng hiện trường | Theo bảng R-05 của F29 trên trạng thái của máy chủ |
| `release.rolled_back` (nút quay về bản mô hình trước) | Ghi làm bằng chứng và nhớ bản đang chạy của nút; không áp dụng vào sự vụ hay đội, không đổi bản đang bật của máy chủ, không bao giờ thành xung đột |

  Một sự kiện thành xung đột thì các sự kiện sau của cùng thực thể trong lô dừng lại và đi kèm mục xung đột (như F29); sự kiện của thực
  thể khác vẫn được xét bình thường.
- **Lý do**: bảng đóng làm cho "vi phạm" có định nghĩa kiểm được; kiểm thử tạo đủ mọi ô của bảng (AC-F34-18). Không giữ lại sự kiện sau
  thì một chuyển trạng thái có thể áp dụng vượt bước khi bước trước còn đang tranh chấp.
- **Loại**: so `rev` thô và đẩy mọi khác biệt vào hàng (đưa cả thay đổi hợp lệ cho người, trái AC-F34-18); bên nào sau thì thắng; ưu tiên
  quyết định của tỉnh (F33 R-11 đã loại).

## R-06 Nơi ghi của xã và trả nơi ghi về máy chủ

- **Quyết định**: bảng `commune_writer(commune_code, writer, node_id, since, reason)` ở máy chủ. Máy chủ chuyển nơi ghi sang nút khi nút
  báo chế độ DEGRADED hay OFFLINE trong nhịp, hoặc khi F33 đánh dấu xã `mat_ket_noi`. Trong lúc nút là nơi ghi, mọi thao tác ghi vào dữ
  liệu của xã từ tài khoản vai xã trên máy chủ bị từ chối với `423` và thông báo cố định; thao tác của tỉnh chỉ qua tiếp quản (F33).
  Trả nơi ghi: người nâng chế độ nút lên ONLINE (F19) → nút ngừng nhận thao tác ghi, đẩy hết sự kiện, kéo hết nguồn cấp → gọi
  `POST /api/edge/handback` với `seq` cuối → máy chủ chỉ nhận khi `applied_through` bằng `seq` đó, đổi nơi ghi, ghi `EDGE:WRITER_CHANGED`.
- **Lý do**: hai nơi cùng nhận thao tác của cán bộ xã thì xung đột tăng vô ích; khoảng "nút đã OFFLINE nhưng máy chủ chưa biết" vẫn có
  thể có thay đổi ở máy chủ (tin tới máy chủ), và bảng R-05 bắt được những thay đổi đó. Trả nơi ghi có bắt tay thì không sự kiện nào bị
  bỏ lại trên nút.
- **Loại**: hợp đồng thuê nơi ghi có thời hạn (lease) gia hạn qua mạng: khi mất mạng chính là lúc không gia hạn được, xã sẽ mất quyền
  ghi đúng lúc cần; nút luôn là nơi ghi, kể cả khi ONLINE (màn tỉnh phải đợi đồng bộ mới thấy, và tỉnh không có một bản thật duy nhất khi
  có mạng).

## R-07 Một yêu cầu vừa là nhịp dò của F19 vừa là nhịp kết nối của F33

- **Quyết định**: nút gọi `POST /api/edge/heartbeat` mỗi `mode_probe_interval_s` (15 giây [Mục tiêu], F19 R7) với mã nút, `seq` nhịp,
  chế độ, `applied_through` nút biết, số sự kiện chưa đồng bộ, phiên bản. Trả lời `2xx` là một lần dò thành công của F19; máy chủ đẩy nhịp
  vào `CommuneLinkSource` loại `edge` của F33 và trả `server_now`, nơi ghi hiện tại, tiếp quản hiệu lực nếu có. Triển khai có nút thật đặt
  `CUUNAN_PROVINCE_BEAT_S` bằng chu kỳ dò. Trên nút, bộ theo dõi của F19 vẫn dò khi OFFLINE nếu chính nó đã hạ chế độ (người chọn OFFLINE
  thì không dò); đó là kết nối duy nhất ra ngoài khi OFFLINE.
- **Lý do**: hai nhịp riêng có thể nói hai điều khác nhau về cùng một đường truyền; một yêu cầu cho ba việc (F19 hạ chế độ, F33 trạng
  thái kết nối, đo độ lệch đồng hồ) là ít lưu lượng nhất trên 4G. Không dò khi OFFLINE thì nút không bao giờ biết đã có lại mạng, và gợi
  ý nâng chế độ của F19 R7 không xảy ra được.
- **Điểm chạm**: F19 R7 hiện ghi "dò chỉ khi chế độ khác OFFLINE"; câu hỏi Q3 đề nghị chủ F19 sửa như trên.
- **Loại**: nhịp riêng của F34 bên cạnh nhịp dò của F19; dò một địa chỉ bên ngoài (máy chủ của bên thứ ba báo "có Internet" không có
  nghĩa là tới được máy chủ của tỉnh).

## R-08 Luồng xuống: nguồn cấp theo xã và dựng lại trên nút

- **Quyết định**:
  - Máy chủ ghi mọi thay đổi gắn xã vào bảng bền `commune_feed(commune_code, feed_seq, kind, entity_id, payload)` trong cùng giao dịch
    (sự vụ, đội, lệnh giao, kết quả từng sự kiện của nút, mục xung đột, tiếp quản, tài khoản của xã, phiên bản dữ liệu tham chiếu).
  - Nút kéo bằng `GET /api/edge/feed?after=` (trang 500 mục) và, khi ONLINE, nghe luồng SSE có `Last-Event-ID` để nhận ngay.
  - Bản phát hành mô hình của F37 đi xuống qua cùng nguồn cấp bằng ba loại mục `release.available` (mã bản, băm bảng kê, cỡ),
    `release.activated`, `release.revoked`; tệp của bản không nằm trong mục mà đi qua `GET /api/edge/releases/{sha256}`, tải từng phần,
    chỉ chạy khi ONLINE, địa chỉ theo băm nội dung (cùng cách R-12, theo chiều xuống). Nút kiểm chữ ký phát hành và băm, chỉ bật khi nhận
    `release.activated`, giữ hai bản gần nhất (bản chưa tải xong hoặc chưa kiểm không tính); sau khi quay về tại chỗ nút "giữ tại chỗ" cho tới
    `release.activated` mới hơn hoặc `chi_huy` gỡ giữ, để lần đồng bộ sau không bật lại bản vừa gỡ; khóa công khai kiểm chữ ký nằm trong gói cài như một thành phần có băm (R-15).
  - Ghi danh và khôi phục dùng `GET /api/edge/snapshot`: ảnh chụp dữ liệu của xã tại một `feed_seq`, sau đó kéo tiếp từ đó.
  - Dữ liệu trên nút = ảnh chụp đã hợp nhất tới `feed_seq` cộng các sự kiện của nút chưa được xác nhận, áp dụng lại lên trên. Khi một lô
    được xác nhận, nút bỏ phần áp dụng tạm của lô đó và lấy kết quả của máy chủ.
- **Lý do**: luồng sự kiện hiện có chỉ giữ 5.000 sự kiện trong bộ nhớ (`backend/src/cuunan/store/memory.py:34`), mất khi khởi động lại,
  không dùng làm nguồn cấp được. Dựng lại từ bản đã hợp nhất làm nút và máy chủ hội tụ về cùng một trạng thái, kể cả với sự kiện bị giữ
  trong hàng xung đột (nút thấy đúng mục xung đột như máy chủ).
- **Loại**: máy chủ đẩy vào nút (nút ở sau 4G, không có địa chỉ công khai); nút tự áp dụng thay đổi của máy chủ lên dữ liệu của mình
  không qua ảnh chụp (hai nơi tự tính có thể lệch nhau mà không ai biết).

## R-09 Tin tới máy chủ cho một xã đang ghi tại nút

- **Quyết định**: cổng tiếp nhận của máy chủ (F05) vẫn lưu tin gốc và định vị như mọi tin. Nếu xã có nơi ghi là nút: nút còn liên lạc
  (nhịp trong 1,5 chu kỳ) thì tin gốc vào `commune_feed` loại `raw_message.forwarded`, nút xử lý như tin của chính nút; nút mất liên lạc thì
  máy chủ xử lý thành sự vụ với `origin = "trung_tam"`, màn tỉnh thấy ngay (F33), sự vụ xuống nút qua nguồn cấp khi có lại kết nối và đi
  qua kiểm `nghi_trung` của R-05.
- **Lý do**: không tin nào được chờ một nút có thể mất liên lạc nhiều giờ; nhưng khi nút còn liên lạc, để nút xử lý thì cán bộ xã chỉ
  nhìn một hàng.
- **Loại**: giữ tin ở máy chủ tới khi nút về (người kêu cứu chờ vô hạn); luôn xử lý ở máy chủ (cán bộ xã phải nhìn hai bàn trực).

## R-10 Danh tính nút, ghi danh và thu hồi

- **Quyết định**:
  - Quản trị tạo `EnrollmentCode` cho một xã: 12 ký tự base32 ngẫu nhiên (`secrets`), lưu băm, dùng một lần, hết hạn sau 24 giờ [Mục tiêu].
  - Khi cài, nút sinh cặp khóa Ed25519, khóa riêng nằm trên ổ đã mã hóa, quyền chỉ cho tài khoản dịch vụ. `POST /api/edge/enroll` gửi mã
    và khóa công khai; máy chủ kiểm mã, thu hồi nút hiệu lực cũ của xã nếu quản trị đã đồng ý trong lúc tạo mã, tạo `EdgeNode`, trả mã nút
    (2 ký tự dùng cho mã phiếu, R-03) và ảnh chụp đầu tiên.
  - Mỗi yêu cầu của nút (nhịp, lô, kéo) mang chữ ký Ed25519 trên dạng chuẩn hóa của phần đầu yêu cầu (mã nút, thời điểm, băm thân, `seq`).
    Máy chủ từ chối chữ ký sai (`401`), nút đã thu hồi (`403`), thời điểm lệch quá 10 phút so với độ lệch đã đo (chống phát lại).
  - Nhập sự kiện từ ổ đĩa của nút đã thu hồi: lệnh quản trị đọc nhật ký sự kiện cũ, kiểm chuỗi với khóa công khai cũ, chỉ huy xã xác nhận,
    rồi đi qua đúng bước hợp nhất của R-05 với `origin` là nút cũ.
- **Lý do**: giống danh tính máy đội của F29 R-06: chữ ký chứng minh lô từ nút nào, độc lập với phiên đăng nhập của cán bộ. Ed25519 có
  sẵn trong `cryptography` mà F29 thêm.
- **Loại**: chứng chỉ máy khách TLS hai chiều (phải vận hành cơ quan cấp chứng chỉ cho từng xã, khó thu hồi khi cấu hình đường hầm thay
  đổi); khóa bí mật dùng chung cho mọi nút (một nút mất là phải đổi khóa cả tỉnh); khóa trong mô-đun bảo mật phần cứng (chưa biết phần
  cứng, để dành khi có câu trả lời Q2).

## R-11 Phạm vi dữ liệu xuống nút

- **Quyết định**: nút là một chủ thể có phạm vi đúng một xã trong `ScopeResolver` của F33 (`tenancy-scope.md`). Ảnh chụp và nguồn cấp
  lọc theo `commune_code` bằng cùng hàm lọc. Dữ liệu tham chiếu đi xuống theo danh sách cố định `EDGE_REFERENCE_SET`: cây đơn vị
  (`OrgUnit`), vùng ngập, mẫu tin đã duyệt, bộ luật chính sách và phiên bản, phiên bản bản đồ nền và đồ thị đường, khóa công khai máy đội
  của các đội thuộc xã (F29). Tài khoản: chỉ tài khoản có đơn vị là xã đó, kèm băm mật khẩu và trạng thái khóa (F26 dùng `hashlib.scrypt`).
- **Lý do**: nút đặt ở nơi nhiều người vào; lọc bằng chính hàm của F33 thì bộ kiểm thử ma trận phạm vi phủ luôn nút. Danh sách cố định
  làm cho AC-F34-19 kiểm được bằng phép so tập.
- **Loại**: nút mang dữ liệu của cả tỉnh để làm dự phòng cho xã bên cạnh (lộ dữ liệu không cần thiết; tỉnh đã có tiếp quản cho việc đó);
  nút xác thực cán bộ qua máy chủ (không đăng nhập được khi OFFLINE).

## R-12 Ưu tiên băng thông: sự kiện nhỏ trước, tệp đính kèm sau

- **Quyết định**: tệp đính kèm (ảnh, âm thanh) không nằm trong sự kiện; sự kiện chỉ mang băm SHA-256 và cỡ. Tệp đi qua hàng riêng
  `PUT /api/edge/blobs/{sha256}`, gửi lại được từng phần, chỉ chạy khi ONLINE hoặc khi cán bộ bấm "gửi tệp ngay". Máy chủ nhận sự kiện kể
  cả khi tệp chưa tới (tệp mang trạng thái "đang chờ"). Lô sự kiện nén gzip, tối đa 200 sự kiện hoặc 256 KB.
- **Lý do**: trên 4G yếu, một ảnh 2 MB chặn hàng chục sự kiện sự vụ; AC-F34-14 yêu cầu sự vụ không chờ tệp. Địa chỉ theo băm nội dung làm
  cho gửi lại không tạo bản trùng.
- **Loại**: nhúng tệp vào sự kiện (lô to, gửi lại tốn); bỏ hẳn tệp khi DEGRADED (mất bằng chứng).

## R-13 Đồng hồ: độ lệch đo ở mỗi nhịp

- **Quyết định**: mỗi nhịp, nút ghi thời điểm gửi `t0` và nhận `t1`; máy chủ trả `server_now`; độ lệch = `server_now − (t0 + t1)/2`, giữ
  trung vị của 8 lần gần nhất. Sự kiện mang `at` theo đồng hồ của nút và `clock_offset_ms` lúc ghi. Máy chủ dùng `at + offset` cho khung giờ
  khi xét `doi_trung_gio` và cho `at` truyền vào `transition()`. Lệch quá 2 phút [Mục tiêu] thì cảnh báo trên màn máy trạm. Khi OFFLINE lâu,
  dùng độ lệch cuối cùng đã đo.
- **Lý do**: cùng cách F29 R-04 làm với máy đội; nút không chắc có đồng bộ giờ qua mạng khi mất Internet.
- **Loại**: tin đồng hồ của nút (lệch vài phút sau nhiều ngày không đồng bộ giờ); đồng hồ logic lai (không cần khi thứ tự trong một nút đã
  theo `seq` và chỉ cần so khung giờ giữa hai nguồn).

## R-14 Modem SMS tại xã

- **Quyết định**: bộ nối `LocalModemAdapter` cài giao diện bộ nối kênh của F05, nói chuyện với modem USB 4G bằng lệnh AT ở chế độ văn bản
  qua cổng nối tiếp (pyserial). Tin tới đọc theo chu kỳ 5 giây, ghép tin dài theo mã ghép như F30 R-08, đưa vào cổng tiếp nhận của nút với
  kênh `sms`, khóa idempotency là băm (số gửi đã che, thời điểm của tổng đài, nội dung). Tin ra: chỉ trường `sms` của mẫu F16 (không dấu,
  ≤ 160 ký tự) qua POL-002, hàng chờ gửi bền, thử lại có giới hạn. Bản giả lập `SimModemAdapter` đọc và ghi một thư mục cục bộ, ghi "mô
  phỏng"; bản thật chỉ bật được qua cơ chế bật kênh có điều kiện của F30 (báo cáo kiểm thử hợp đồng trùng mã commit). Khi lên máy chủ, tin
  SMS của modem là sự kiện `raw_message` như mọi tin, nên đi qua gộp trùng với tin cùng người gửi qua kênh khác (AC-F34-26).
- **Lý do**: tin nhắn thường còn chạy khi mạng dữ liệu mất; modem nằm ở xã nên không phụ thuộc đường lên. Lệnh AT là chuẩn chung của modem,
  không gắn hãng.
- **Loại**: bộ phần mềm cổng SMS phổ biến cho modem (giấy phép GPL, bị cấm trong `backend/` theo ADR-0007); điện thoại Android chạy ứng
  dụng cổng SMS trong mạng nội bộ (thêm một thiết bị có pin, cập nhật hệ điều hành ngoài tầm kiểm soát; giữ làm phương án nếu Q7 chọn
  không mua modem).

## R-15 Gói cài, kiểm mã băm, mã hóa ổ, khôi phục

- **Quyết định**:
  - Gói cài của nút là gói ngoại tuyến của F27 (`infra/offline/build-bundle.sh`, bảng kê theo
    `specs/027-deploy-ci/contracts/bundle-manifest.schema.json`, `SHA256SUMS`, kiểm bằng `tools/check_offline_bundle.py`) dựng với tùy
    chọn mới `--edge`: thêm profile `edge` của `infra/docker-compose.yml`, đồ thị đường và ma trận tính sẵn của tỉnh (loại mới `routing`
    trong bảng kê), bỏ kịch bản demo. Mỗi thành phần có tên, phiên bản ghim, SHA-256, cỡ và giấy phép như F27 đã quy định.
  - Trình cài `infra/edge/install.sh` chạy bước kiểm gói của F27 trước (thành phần sai mã băm thì dừng và nêu tên), rồi thêm ba bước
    riêng của nút: kiểm ổ dữ liệu đã mã hóa toàn phần (máy đích chạy Linux, mã hóa lúc cài hệ điều hành [Giả định]; Windows chưa hỗ trợ
    cho nút), hỏi mã ghi danh và gọi ghi danh, nạp ảnh chụp của xã.
  - Trang sức khỏe đọc lại kết quả kiểm ổ và bảng kê lúc khởi động.
  - Khôi phục: ghi danh nút mới (có đồng ý thu hồi nút cũ khi tạo mã) → ảnh chụp → kéo nguồn cấp. Không bước nào phụ thuộc dữ liệu trên
    nút cũ.
- **Lý do**: F27 đã định nghĩa cách đóng gói, ghim và kiểm mã băm cho máy không có Internet; nút biên là đúng trường hợp đó, nên dùng lại
  thay vì có một bảng kê thứ hai. Khôi phục chỉ từ máy chủ thì thời gian khôi phục chỉ phụ thuộc cỡ dữ liệu của một xã. Mã hóa ổ do hệ
  điều hành làm là cách duy nhất bảo vệ cả cơ sở dữ liệu, khóa riêng và tệp tạm.
- **Loại**: bảng kê và trình kiểm riêng cho nút (hai nơi định nghĩa "gói hợp lệ"); mã hóa từng cột trong cơ sở dữ liệu (không bảo vệ khóa
  riêng, tệp tạm, bộ đệm mô hình); trình cài ảnh đĩa nguyên khối (mỗi lần đổi mô hình hay bản đồ phải làm lại cả ảnh).

## R-16 Bộ giả lập đường truyền và kiểm thử thuộc tính có trạng thái

- **Quyết định**:
  - Trong kiểm thử: một lớp vận chuyển của httpx (`FlakyTransport`) bọc ứng dụng máy chủ, nhận lịch lỗi có hạt giống: mất yêu cầu, mất
    trả lời sau khi máy chủ đã xử lý, lặp yêu cầu, đảo thứ tự hai lô, chậm, cắt giữa thân.
  - Trong demo và diễn tập: `cuunan-linksim`, một proxy HTTP nhỏ (Starlette và httpx có sẵn) đứng giữa nút và máy chủ, bật tắt và chọn
    lỗi qua trang điều khiển, ghi "mô phỏng".
  - Kiểm thử thuộc tính có trạng thái bằng Hypothesis (`RuleBasedStateMachine`): các quy tắc là "nút ghi sự kiện", "máy chủ ghi sự kiện",
    "mất kết nối", "có lại kết nối", "gửi lô qua đường truyền lỗi", "xử lý một mục xung đột"; bất biến kiểm sau mỗi bước: không mất, không
    lặp, đúng thứ tự, chuỗi hợp lệ, mọi vi phạm đều có mục xung đột, không thay đổi hợp lệ nào vào hàng, nút và máy chủ hội tụ khi hết
    mục và hết sự kiện chờ. Hypothesis thu gọn chuỗi bước lỗi về ví dụ ngắn nhất.
- **Lý do**: lỗi đồng bộ nằm ở những thứ tự hiếm của mất, lặp và đảo; vài kịch bản viết tay không phủ được. Kiểm thử thuộc tính có trạng
  thái là công cụ mạnh nhất cho bài toán này và ví dụ thu gọn giúp sửa nhanh.
- **Loại**: chỉ kịch bản viết tay; vòng lặp ngẫu nhiên tự viết với hạt giống (không thu gọn được chuỗi bước); proxy lỗi mạng tầng TCP
  (không làm được "mất trả lời sau khi máy chủ đã xử lý" ở tầng ứng dụng, trường hợp quan trọng nhất cho đúng một lần).

## R-17 Hiệu năng và thời gian tự chủ

- **Quyết định**: 500 sự kiện ≈ 0,5–1 MB trước nén; ở 1 Mb/giây sau nén cỡ 3 lần, truyền khoảng 3 giây, phần lớn thời gian là áp dụng và
  kiểm. Mục tiêu ≤ 60 giây (SC-005) đo bằng kiểm thử có `FlakyTransport` giới hạn băng thông. Tự chủ 72 giờ: kiểm thử dùng đồng hồ tiêm
  vào (`CommandCenter(clock=...)`, `backend/src/cuunan/service/center.py:131`) chạy kịch bản 72 giờ tăng tốc; đo đĩa, bộ nhớ và độ dài hàng
  chờ; diễn tập trên máy đích ghi kèm mã commit. Dọn tệp đính kèm đã đồng bộ khi đĩa dưới 20% [Mục tiêu]; không bao giờ xóa sự kiện chưa
  đồng bộ.
- **Lý do**: đề án mục 7.3 đặt mục tiêu tự chủ và toàn vẹn khi đồng bộ lại; đồng hồ tiêm vào đã có nên kiểm 72 giờ không cần chờ thật.
- **Loại**: chỉ đo trong diễn tập (chậm, khó lặp lại).

## R-18 Giấy phép và phụ thuộc

| Phụ thuộc | Phiên bản | Giấy phép | Dùng cho | Ghi chú |
|---|---|---|---|---|
| `cryptography` | ghim khi thêm (F29 T008) | Apache-2.0 OR BSD-3-Clause | Khóa Ed25519 của nút, kiểm chữ ký | Dùng chung với F29; nếu F34 làm trước thì F34 thêm |
| `pyserial` | 3.5 | BSD-3-Clause | Lệnh AT tới modem USB | Chỉ trong nhóm phụ thuộc tùy chọn `edge` |
| `hypothesis` | 6.170.40 (chỉ nhóm `dev`) | MPL-2.0 | Kiểm thử thuộc tính có trạng thái | `tools/check_licenses.py` xếp MPL vào "cần duyệt riêng"; không sửa tệp của thư viện, không nhúng vào sản phẩm; chờ Q8 |

Không thêm gì vào `web/`. Mọi phụ thuộc ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` phần "Phụ thuộc" khi thêm.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cho tới khi có câu trả lời |
|---|---|---|---|
| Q1 | Xã thí điểm đặt nút, người giữ máy, nơi đặt có điện dự phòng | Vai A (`docs/tong-the/07-cau-hoi-mo.md` Q1) | Mọi kiểm thử và diễn tập chạy hai tiến trình trên một máy qua bộ giả lập; mọi màn hình ghi "mô phỏng" |
| Q2 | Phần cứng của nút: RAM, đĩa, bộ lưu điện, bộ định tuyến 4G, có mô-đun bảo mật phần cứng không | Vai A (`07-cau-hoi-mo.md` Q6) | Giả định máy RAM 32 GB chạy Linux; khóa riêng là tệp trên ổ mã hóa |
| Q3 | F19 R7: bộ theo dõi tiếp tục dò khi OFFLINE nếu chính nó đã hạ chế độ | Chủ F19 (Hiếu Ngô) | Nút dùng bộ theo dõi riêng có hành vi này (T020); kiểm thử T014 giữ ca "dò khi OFFLINE" |
| Q4 | F02: thêm `EDGE:*` vào danh mục hành động; xuất và kiểm nhật ký gồm chuỗi của từng nút kèm bản neo | Chủ F02 (Minh Ngô) | Chuỗi của nút xuất và kiểm riêng bằng `cuunan-edge ledger-export`, `cuunan-edge verify` (T109); loại bản ghi ghi ở tài liệu tổng thể (T107) |
| Q5 | F26: dòng quyền `edge:enroll`, `edge:revoke`, `edge:import`, `edge:fleet_view`, `sync_conflict:resolve`; chủ thể loại nút; yêu cầu do nút chuyển tiếp nhân danh cán bộ của xã | Chủ F26 (Hiếu Ngô) | Điểm của F34 kiểm vai bằng danh tính demo; T073 chờ; T053, T096 giữ đỏ ở các dòng quyền mới; T026 chờ phần chuyển tiếp nhân danh cán bộ |
| Q6 | F01: (a) hàm dịch vụ nhận `actor` và `at` gốc cho mọi thao tác, không chỉ `transition()`, và nhận nơi ghi đối chiếu cho nhật ký; (b) thêm chuyển `ASSIGNED → TRIAGED` "thu hồi lệnh giao" cho người `chi_huy`, có lý do | Chủ F01 (Minh Ngô) | (a) F34 bọc các hàm ở tầng dịch vụ (T037), không đổi lược đồ của F01; (b) cách xử lý "giữ lệnh của nút" chỉ mở khi sự vụ bên kia đã `EN_ROUTE` (đi qua `BLOCKED → TRIAGED` sẵn có), còn lại tắt kèm giải thích; T062 chờ |
| Q7 | Modem: loại modem USB, SIM của nhà mạng nào, số của ban chỉ huy xã có chuyển sang modem được không | Vai A | Chỉ bản giả lập; modem thật bật khi có báo cáo kiểm thử hợp đồng |
| Q8 | Duyệt dùng Hypothesis (MPL-2.0) trong nhóm `dev` | Cả đội (ADR-0007: "cần duyệt riêng") | Kiểm thử thuộc tính (T054) bị bỏ qua có thông báo; các kiểm thử viết tay T048–T053, T055 vẫn chạy |
| Q9 | Quy chế giữ máy và khóa ở xã: ai được vào phòng máy, ai giữ mật khẩu ổ, quy trình báo mất | Vai A, ban chỉ huy xã | Chỉ chạy ở chế độ mô phỏng; không đặt máy thật |
