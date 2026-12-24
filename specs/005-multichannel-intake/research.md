# Nghiên cứu (Phase 0): F05 — Cổng tiếp nhận đa kênh

**Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md) · **Ngày**: 2026-12-10

**Đối chiếu mã**: commit `c100e01` (nhánh `speckit/nen-mau-va-linter`; `backend/` và `web/` giống commit `f79e2cc` mà
các spec ở PR #20 đối chiếu).

Mỗi mục gồm: câu hỏi, quyết định, lý do, phương án đã loại. Câu hỏi còn chờ người khác trả lời nằm ở cuối, mỗi câu có giả
định mặc định để không chặn việc.

## R-01 Mã phiếu thuộc tin hay thuộc sự vụ

- **Câu hỏi**: mã hiện cấp khi tạo sự vụ (`backend/src/cuunan/service/center.py:294`), tin gộp vào sự vụ có sẵn nhận
  mã của sự vụ. Có giữ được tiêu chí "trả mã phiếu ngay mà không cần AI" không?
- **Quyết định**: GĐ0 giữ nguyên. GĐ1 cấp **biên nhận cho từng lần tiếp nhận** (`IntakeReceipt`) ngay khi lưu tin, trước
  bước AI. Biên nhận trỏ tới sự vụ khi bước gộp xong. Mã của tin đầu tiên là mã chính hiển thị trên bàn trực. Tách cụm
  (F09) không đổi mã của tin. Tra cứu mã nào cũng ra trạng thái của sự vụ mà mã đó đang trỏ tới (F16).
- **Lý do**:
  1. Mã phải có trước AI thì mới đúng tiêu chí 1 khi mô hình chậm hay lỗi.
  2. Ba người thân báo cùng một hộ cần ba mã; nếu dùng chung mã của sự vụ, người báo sau nhận một mã họ chưa từng thấy.
  3. Khi tách cụm, mã của sự vụ đi với một nửa, nửa kia phải nhận mã mới và người dân bị đổi mã giữa chừng.
- **Đã loại**: (a) mã theo sự vụ cấp sau bước gộp: chờ AI; (b) cấp mã sự vụ tạm rồi đổi khi gộp: người dân thấy hai mã.

## R-02 Khóa idempotency

- **Câu hỏi**: lấy gì làm khóa để một cập nhật bot nhận hai lần chỉ thành một tin?
- **Quyết định**: tham số mới `idempotency_key` của cổng, tách khỏi `source_ref`. Khóa lưu là cặp (kênh, khóa). Bot và SMS
  dùng mã cập nhật của nhà cung cấp; form gửi header `Idempotency-Key` (một UUID cho mỗi bản nháp, GĐ1). Trình phát lại
  không gửi khóa.
- **Lý do**: `source_ref` đang mang mã tin kịch bản khi phát lại (`backend/src/cuunan/replay/runner.py:87`). Nếu lấy
  `source_ref` làm khóa thì lần phát lại thứ hai trên cùng một kho (không đặt lại) sẽ bị bỏ hết tin. Giữ hai trường riêng
  thì nghĩa của từng trường rõ ràng.
- **Hết hạn khóa**: GĐ0 giữ trong bộ nhớ suốt phiên. GĐ1 giữ 7 ngày trong bảng chỉ mục duy nhất; nhà cung cấp bot không
  giao lại cập nhật cũ hơn thế.
- **Đã loại**: băm nội dung tin làm khóa: hai người gửi cùng câu "cứu với" sẽ mất một tin. Việc gom tin giống nhau là của
  F09, có người duyệt.

## R-03 Hàng đợi bền và xử lý đúng một lần

- **Câu hỏi**: làm sao để không mất tin khi máy chủ khởi động lại và khi tin đổ dồn, mà không thêm hạ tầng?
- **Quyết định**: mẫu **hộp thư vào** (inbox) trong Postgres. Cổng ghi tin, biên nhận và một dòng hàng đợi trong **cùng một
  giao dịch** rồi mới trả lời. Một tiến trình nền trong cùng ứng dụng lấy dòng theo thứ tự đến bằng `SELECT … FOR UPDATE
  SKIP LOCKED`, xử lý, rồi đánh dấu xong **trong cùng giao dịch ghi sự vụ**, nên một tin không thể được xử lý hai lần. Cổng
  báo cho tiến trình nền bằng `LISTEN/NOTIFY`; nếu lỡ tín hiệu, tiến trình nền vẫn quét lại mỗi 2 giây.
- **Thứ tự**: lấy theo `(cờ ưu tiên xử lý, thời điểm nhận)`. Tin nghi gửi lặp có cờ thấp hơn, trừ khi bộ quy tắc tính mạng
  chạy ngay trong cổng thấy dấu hiệu nguy hiểm (R-07).
- **Lớp trừu tượng**: một cổng `IntakeQueue` với hai bản cài đặt: trong bộ nhớ (GĐ0, kiểm thử) và Postgres (GĐ1). Kiểm thử
  chạy cùng một bộ ca trên cả hai.
- **Lý do**: hàng đợi nằm cùng cơ sở dữ liệu với sự vụ thì "lưu tin" và "đánh dấu đã xử lý" nằm chung giao dịch, không cần
  giao thức hai pha. Ở quy mô một xã (S1 có 77 tin trong 3 ngày; mục tiêu chịu 50 tin trong 10 giây) Postgres dư sức.
  Trưởng nhóm đã đề xuất chỉ thêm NATS khi đo thấy cần (#2), và mục này không cần.
- **Đã loại**: (a) NATS JetStream: thêm một dịch vụ và một giao thức "đúng một lần" phải tự ghép với giao dịch Postgres;
  (b) hàng đợi trong bộ nhớ của tiến trình: mất tin khi khởi động lại; (c) Redis: Redis 8 có AGPL (AGENTS.md mục 5).

## R-04 Bộ nối bot nhắn tin

- **Câu hỏi**: webhook hay long polling, và bot của nền tảng nào?
- **Quyết định**: **long polling**. Bộ nối gọi lệnh lấy cập nhật với `offset` bằng mã cập nhật lớn nhất đã xác nhận cộng 1.
  Mã đó được lưu bền (bảng `channel_cursor`) **sau** khi cổng đã lưu tin, nên mất mạng hay khởi động lại cũng không thiếu,
  không trùng. Nếu cổng lưu xong mà chưa kịp ghi con trỏ thì lần sau nhận lại đúng cập nhật đó, và khóa idempotency (R-02)
  bỏ qua nó.
- **Lý do**: long polling không cần địa chỉ công khai hay chứng chỉ, chạy được sau NAT của VPS và của laptop xã. Telegram
  Bot API mô tả rõ cơ chế này (`getUpdates`, cập nhật được coi là đã xác nhận khi gọi lại với `offset` lớn hơn mã của nó).
- **Nền tảng**: chưa chốt. Câu hỏi "bot Zalo của đội là loại gì, ai giữ, có API không" đã gửi ở #2 và chưa có trả lời. Bộ
  nối viết theo giao diện `ChannelAdapter`, nên đổi nền tảng chỉ thay một tệp. **Chưa xác minh** API của Zalo Bot có lệnh
  lấy cập nhật kiểu long polling hay chỉ có webhook; người làm T030 phải đọc tài liệu chính thức trước khi viết.
- **Đã loại**: webhook cho GĐ1: cần địa chỉ HTTPS công khai, không chạy được trên laptop sau NAT khi diễn tập.

## R-05 Thư viện Postgres

- **Câu hỏi**: F05 dùng thư viện nào để nói chuyện với Postgres?
- **Quyết định**: dùng chung thư viện mà cả backend dùng ở GĐ1, mặc định **psycopg 3**. Lý do chính: bộ lưu checkpoint
  Postgres của LangGraph (F03, GĐ1) cần psycopg 3, và dự án không nên có hai thư viện cho cùng một cơ sở dữ liệu.
- **Giấy phép**: psycopg 3 dùng LGPL-3.0. `tools/check_licenses.py` xếp LGPL vào nhóm "cần duyệt riêng" (chỉ cảnh báo).
  Vai A phải duyệt và ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` trước khi thêm. F05 không tự thêm phụ thuộc này nếu F01 hoặc
  F03 đã thêm trước.
- **Đã loại**: asyncpg (Apache-2.0): giấy phép gọn hơn nhưng LangGraph không dùng được, dẫn tới hai thư viện song song.

## R-06 Khóa tham chiếu số điện thoại

- **Câu hỏi**: `contact_ref` hiện là SHA-256 không khóa của số chuẩn hóa, cắt 16 ký tự hex
  (`backend/src/cuunan/nlp/normalize.py:102-104`). Có an toàn khi lưu bền không?
- **Phát hiện**: không. Số di động Việt Nam dạng 0 + 9 chữ số có khoảng 10⁹ khả năng; máy tính cá nhân băm hết trong vài
  phút, nên ai có bản sao cơ sở dữ liệu đều dò ngược được số thật. Ở GĐ0 kho chỉ nằm trong bộ nhớ nên rủi ro thấp.
- **Quyết định (GĐ1)**: đổi sang HMAC-SHA256 với khóa bí mật của triển khai, giữ 32 ký tự hex. Khóa lấy từ biến môi trường
  `CUUNAN_CONTACT_KEY`; ở chế độ ONLINE thiếu khóa thì máy chủ từ chối khởi động; ở laptop demo OFFLINE, khóa được sinh
  một lần và lưu trong tệp bí mật cạnh dữ liệu (đã bị `.gitignore` loại trừ). Cùng một số trong cùng triển khai cho cùng
  một khóa, nên F09 vẫn gộp được.
- **Phối hợp**: hàm nằm trong `nlp/` của F06 (Vai C sở hữu); F05 chỉ đặt yêu cầu và kiểm thử.
- **Đã loại**: mã hóa số bằng khóa đối xứng: cần giải mã để so khớp, mở rộng chỗ có thể lộ số.

## R-07 Không bỏ tin khi quá tải, quá dài, gửi lặp

- **Tin dài**: kho giữ tối đa 10.000 ký tự; phần đi vào trích xuất là 2.000 ký tự đầu, kèm bản ghi `MSG:TRUNCATED` và cờ
  trên sự vụ. Hiện điểm nhận từ chối tin quá 2.000 ký tự (`backend/src/cuunan/api/schemas.py:14`) và hợp đồng `RawMessage`
  giới hạn 4.000 (`backend/src/cuunan/domain/models.py:66`); nâng giới hạn của `RawMessage` cần chủ F01 đồng ý.
- **Gửi lặp từ một số**: cửa sổ trượt 60 giây theo `contact_ref`; từ tin thứ 11 trở đi gắn cờ "nghi gửi lặp" và xếp sau
  [Mục tiêu, Vai A chốt]. Trước khi gắn cờ, cổng chạy **bộ quy tắc tính mạng** (thuần quy tắc, đã có ở F11, dưới 50 ms mỗi
  tin theo F06); tin có dấu hiệu nguy hiểm tính mạng không bao giờ bị xếp sau.
- **Quá tải tài nguyên**: nếu không ghi được vào kho (đầy đĩa, mất kết nối cơ sở dữ liệu), cổng trả lỗi kèm câu "hệ thống
  đang quá tải, vui lòng gọi 112" và **không** trả mã phiếu. Không bao giờ có mã phiếu cho tin chưa lưu.

## R-08 Bảng số đo trước và sau

| Lần đo | Commit | p95 trả mã phiếu (20 tin, OFFLINE, quy tắc) | Cùng cập nhật gửi 2 lần thành mấy tin | Tin xác nhận có câu "chưa phải xác nhận cứu hộ" |
|---|---|---|---|---|
| Trước sửa GĐ0 | `1914888` (11/12/2026, laptop demo) | 0,075 s | 2 | Không |
| Sau sửa GĐ0 | `970b484` (PR #74, chưa gộp; 11/12/2026, laptop demo) | 0,111 s | 1 | Có |

Các số đo GĐ1 của T046. Cách chạy và điều kiện đầy đủ ở quickstart.md, mục "T046".

| Lần đo GĐ1 | Commit, ngày, máy | Kết quả |
|---|---|---|
| SC-004: 50 tin, giết hẳn máy chủ sau tin thứ 25, mở lại | `2d74d633` (24/12/2026, Intel Core i5-12450HX, RAM 16 GB, CPU gần 100% vì máy đang chạy việc khác); mô hình giả chậm 1,15 giây mỗi tin | 50/50 tin có mã trong tối đa 5 giây (p95 5,0 ms); 50/50 tin xử lý xong; mất 0, trùng 0 |
| SC-004 với mô hình giả chậm 30 giây mỗi tin | `8d60b970` (24/12/2026, cùng máy, cùng tải) | 50/50 tin có mã, lâu nhất 3,3 ms; 50/50 tin xử lý xong; mất 0, trùng 0; cạn hàng đợi sau 1.108 giây |
| SC-005: ba lần ngắt mạng 10 phút, máy chủ bot giả lập | `4d8f0c5` ở PR #106 (11/12/2026, Intel Core i5-12500H, RAM 16 GB) | 21/21 tin; thiếu 0, trùng 0 |

## R-09 Đường dẫn bản đồ trong nội dung tin

- **Phát hiện**: bước định vị đã đọc tọa độ trong văn bản, gồm cặp số và đường dẫn có `@vĩ,kinh`, `q=`, `ll=`
  (`backend/src/cuunan/geo/coords.py:11-22`; kiểm ở `backend/tests/test_geo.py::test_find_coordinates_ignores_out_of_vn`).
  Đây là việc của F08 (tiêu chí 3 của F08).
- **Quyết định**: F05 **không** viết bộ đọc thứ hai. Cổng giữ nguyên đường dẫn trong văn bản, không mở đường dẫn rút gọn
  (cần gọi mạng mới biết đích, và làm lộ vị trí người dân cho dịch vụ rút gọn). F05 chỉ thêm một kiểm thử đi qua cổng để
  chắc bước che số không làm hỏng tọa độ trước khi F08 đọc.
- **Nhận xét cho F08**: dạng `!3d…!4d…` của đường dẫn chia sẻ địa điểm chưa được nhận (mẫu chỉ nhận phẩy, chấm phẩy,
  khoảng trắng giữa hai số).
- **Đã loại**: bộ đọc riêng trong cổng: trùng việc với F08 và tạo hai nguồn sự thật cho cùng một tọa độ.

## R-10 Tệp đính kèm

- **Quyết định**: lưu cục bộ theo băm nội dung (`data/runtime/attachments/<sha256>`), tối đa 10 MB mỗi tệp, nhận diện loại
  tệp theo nội dung chứ không theo đuôi. `RawMessage.attachments` (đã có, `backend/src/cuunan/domain/models.py:69`) giữ mã
  băm. Ảnh chuyển cho F21, tin thoại cho F20. Không gửi tệp ra ngoài. Siêu dữ liệu vị trí trong ảnh (nếu có) được giữ trong
  tệp, không tự đọc ở F05; F21 quyết có dùng hay không.

- **Cập nhật 24/12/2026 (Claude, Minh chưa rà)**: không làm kho tệp riêng. F21 và F20 đã có kho ảnh và kho âm thanh, có
  xóa EXIF, hạn lưu và quyền xem; thêm một kho thứ ba thì cùng một dữ liệu nằm hai nơi, một nơi không có hạn xóa. Tệp loại
  khác không lưu.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Bot của đội là loại gì (Zalo Bot, Zalo OA, Telegram), ai giữ, có API lấy cập nhật không? | Trưởng nhóm, người giữ bot (#2) | Bộ nối Telegram long polling cùng bản giả lập; giao diện sẵn để thay. **Đã chốt 11/12/2026 (Hiếu Nguyễn):** dùng Zalo Bot của nhóm (Zalo Bot Platform); xem mục "Q1: Zalo Bot của nhóm" bên dưới |
| Q2 | Ngưỡng "nghi gửi lặp" | Vai A | 10 tin mỗi 60 giây cho một khóa liên lạc |
| Q3 | Nâng giới hạn `RawMessage.text` từ 4.000 lên 10.000 ký tự | Chủ F01 | Nếu không đồng ý: giữ 4.000, phần thừa lưu vào tệp đính kèm dạng văn bản |
| Q4 | Thêm trường tọa độ người dân tự gửi vào `RawMessage` | Chủ F01 | Trường mới `reported_location` (vĩ, kinh, độ chính xác, nguồn) |
| Q5 | Duyệt psycopg 3 (LGPL-3.0) | Vai A | Duyệt, vì chỉ liên kết động và LangGraph cần |
| Q6 | Kênh thoại có được duyệt ở GĐ1 không | Vai A | Chưa; tin thoại được lưu, người gửi nhận mẫu xin nhắn chữ |

Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Q1: Zalo Bot của nhóm

**Quyết định (11/12/2026, Hiếu Nguyễn):** kênh bot của người dân là Zalo Bot của nhóm, không phải Telegram và không phải tính năng SOS của ứng dụng Zalo. Bộ nối Telegram trên PR #106 giữ lại làm bản thứ hai. Bộ nối chính là Zalo Bot.

Tra tài liệu chính thức ngày 11/12/2026: [tổng quan](https://bot.zapps.me/docs), [getUpdates](https://bot.zapps.me/docs/apis/getUpdates/), [webhook](https://bot.zapps.me/docs/webhook/), [sendMessage](https://bot.zapps.me/docs/apis/sendMessage/), [mã lỗi](https://bot.zapps.me/docs/error-code/). Những điểm khác Telegram mà bộ nối phải theo:

| Điểm | Zalo Bot | Hệ quả cho F05 |
|---|---|---|
| Địa chỉ gọi | `https://bot-api.zaloplatforms.com/bot<token>/<hàm>`, token nằm trong đường dẫn | giữ quy tắc không ghi URL vào nhật ký (httpx, httpcore ở WARNING) |
| Lấy cập nhật | `getUpdates` long polling, chỉ có tham số `timeout`, mỗi lần trả **một** sự kiện, không có `update_id` hay `offset`; mã 408 là hết giờ chờ | khóa idempotency lấy từ `message.message_id`; con trỏ bền không dùng được như Telegram; tài liệu không nói lấy xong thì sự kiện có bị xóa không, nên phải đo mất tin khi bộ nối chết giữa chừng |
| Webhook | cần URL HTTPS công khai và `secret_token` 8–256 ký tự, Zalo gửi lại ở header `X-Bot-Api-Secret-Token`; loại trừ với `getUpdates` | demo ngoại tuyến dùng `getUpdates`; webhook chỉ khi có đường hầm HTTPS, kiểm header bằng so sánh hằng thời gian |
| Loại tin | `message.text/image/sticker/voice/file/link.received`, `message.unsupported.received`; ảnh là `photo_url`, thoại là `voice_url` | tải tệp qua URL rồi đưa vào kho đính kèm như cũ |
| Vị trí | **không có** sự kiện hay trường vị trí | không có "ghim vị trí" từ Zalo Bot; người dân gõ địa chỉ hoặc dùng cổng web để ghim |
| Gửi trả lời | `sendMessage` với `chat_id`, `text` 1–2000 ký tự; tính vào hạn mức tin hằng tháng; lỗi 422 (không được gửi tới chat này), 429 (hết hạn mức) | mẫu tin dưới 2000 ký tự; 429 thì ghi `MSG:REPLY_FAILED` và báo bàn trực, tin đã nhận vẫn giữ |
| Người dùng được bảo vệ | trẻ em, người khuyết tật, người không biết chữ: bot nhận `message.unsupported.received` thay cho nội dung | vẫn cấp biên nhận và trả mẫu hướng dẫn gọi số khẩn cấp hoặc dùng cổng web |

Các SDK cộng đồng không phải của Zalo; bộ nối gọi HTTP trực tiếp bằng httpx như bản Telegram, không thêm phụ thuộc.

## Điểm chạm từ F42 (Q4 của F42, PR #52)

**Đã chốt 11/12/2026 (Hiếu Nguyễn, chủ F05):** F05 nhận thay đổi hợp đồng theo `specs/042-citizen-companion/data-model.md` mục 3. Mã làm ở GĐ2+ theo việc T015 của F42, sau khi spec F42 được gộp.

| Chỗ | Thay đổi F05 nhận |
|---|---|
| `RawMessage` | thêm `composed_at: datetime \| None` (giờ soạn trên máy người gửi, chỉ để hiển thị và xếp tin gửi chậm, không thay `received_at`) và `companion_life_sign: bool = False` |
| Cổng tiếp nhận | kênh web nhận `update_id` từ trợ lý đồng hành, dùng làm khóa idempotency như `Idempotency-Key`; kênh `relay` mới ở GĐ4; phát sự kiện `message.accepted` sau khi tin đã ghi và có biên nhận |

Ràng buộc giữ nguyên: tin vẫn được cấp biên nhận trước khi trích xuất. Đề xuất của F05, chờ F42 xác nhận khi viết T015: `composed_at` ở tương lai hay trước `received_at` quá 7 ngày thì bỏ trường đó, tin vẫn nhận; `message.accepted` không mang văn bản tin hay số liên lạc.
