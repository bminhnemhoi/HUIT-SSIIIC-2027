# Nghiên cứu (Phase 0): F16 — Phản hồi người dân

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi: câu hỏi, quyết định, lý do, phương án đã loại. Đối chiếu mã ở commit `c100e01`.

## R-01 Gửi tin theo từng chỗ hay theo bảng trạng thái

**Câu hỏi**: hiện mỗi chỗ đổi trạng thái tự gọi `_send` (`backend/src/cuunan/service/center.py:707`, `:743`, `:560`,
`:778`). Có nên giữ như vậy?

**Quyết định**: GĐ0 giữ nguyên chỗ gọi, chỉ sửa câu chữ và thêm kiểm thử, để không đụng tệp nhiều người đang sửa trước
giờ đóng băng. GĐ1 gom về một bảng `STATUS_TEMPLATES` (trạng thái đích → mẫu tin) trong `comms/notifier.py`, gọi một lần
sau mỗi lần `_walk` xong, ngoài khóa của kho.

**Lý do**: một bảng duy nhất thì kiểm được "mỗi trạng thái công khai sinh tối đa một tin" (AC-F16-17) và không quên
`BLOCKED` như hiện nay (AC-F16-16). Gọi sau `_walk` chứ không trong `transition()` của F01, vì `transition()` là hàm thuần
của lõi miền, không được có tác dụng phụ ra ngoài (hiến pháp nguyên tắc III và V).

**Đã loại**: gọi trong `transition()` (trộn lõi miền với kênh); nghe sự kiện SSE `incident.upserted` (sự kiện này phát cả
khi chỉ đổi điểm, sẽ sinh tin thừa).

## R-02 Không hứa giờ đến trước khi đội lên đường

**Câu hỏi**: mẫu `DA_GIAO_DOI` có khe `{eta}` và được gửi lúc chỉ huy duyệt (`ASSIGNED`). Sửa ở đâu?

**Quyết định**: hai lớp. (1) Câu chữ: bỏ khe giờ đến khỏi `DA_GIAO_DOI`, câu mới chốt ở spec mục Clarifications. (2) Chặn:
luật POL-009 của F18 trả `CHAN` cho mọi tin có khe giờ đến khi sự vụ chưa `EN_ROUTE`. Cả hai làm một lần ở F18-T023 theo
thỏa thuận ghi trong spec F18 (PR #19); F16 chỉ viết kiểm thử câu chữ (T007). GĐ1 thêm mẫu `DOI_DANG_DEN_ETA` có khe
`{eta}` và chữ "ước lượng", chỉ được gửi ở `EN_ROUTE`.

**Lý do**: lúc `ASSIGNED`, đội chưa bấm "Nhận"; giờ đến lấy từ ma trận tính sẵn, không tính đường ngập (F23 là GĐ1). Một
con số sai có thể khiến người dân rời chỗ trú. Chặn bằng luật để mẫu mới thêm sau này cũng không vô tình hứa giờ.

**Đã loại**: giữ khe nhưng ghi "ước lượng" (vẫn hứa khi đội chưa nhận lệnh); bỏ hẳn giờ đến (người dân cần biết còn bao
lâu khi đội đã đi).

## R-03 Người dân trả lời "đã an toàn" ở GĐ0

**Câu hỏi**: tiêu chí 4 cần người báo đóng được phiếu. GĐ0 chưa có bot hay SMS hai chiều.

**Quyết định**: thêm điểm `POST /api/tickets/{code}/reply` với `kind` là `an_toan` hoặc `con_nguy_hiem`, gọi
`CommandCenter.citizen_reply`. Trang tra cứu có hai nút. Tác nhân là `Actor(HUMAN, "dan:<mã phiếu>", role=None)`: người,
không có vai nội bộ nên không vượt được I1, I6 hay kiểm vai của F13.

**Lý do**: mã phiếu là thứ duy nhất người báo giữ; không cần đăng nhập. Gắn với mã nên không phải đoán sự vụ như khi nhắn
một tin mới (một tin "da an toan roi" không có vị trí có thể không gộp được vào đúng sự vụ theo F09). Bảng chuyển của F01
đã cho `STALE → RESOLVED` với tác nhân là người.

**Rủi ro và cách giảm**: ai đoán được mã thì đóng được một sự vụ đang `STALE`. Mã có 6 ký tự trên bảng 32 ký tự, khoảng
1,07 tỉ khả năng, cấp ngẫu nhiên bằng `secrets`; chỉ sự vụ `STALE` bị ảnh hưởng, và mọi lần đóng đều có bản ghi nhật ký với
tác nhân "dân". GĐ1 áp giới hạn số lần thử theo thiết bị cho cả tra cứu và trả lời (AC-F16-24).

**Đã loại**: dùng lại `record_callback` (đó là thao tác của cán bộ có vai `truc_xa`, có bằng chứng gọi lại; người dân tự
báo không phải gọi lại thành công, không được đặt `CONFIRMED` theo I2).

## R-04 Định tuyến câu trả lời ngắn (GĐ1)

**Câu hỏi**: "CON", "AN TOAN", "15%" qua bot hay SMS đi đâu?

**Quyết định**: `ReplyRouter` trong `comms/replies.py` chạy trong hàm `accept` của cổng F05, trước khi đưa tin vào hàng đợi
xử lý. Nhận dạng bằng quy tắc (bỏ dấu, viết thường, so với danh sách từ khóa đã duyệt ở spec mục Giả định); chỉ nhận khi
khóa liên lạc có sự vụ đang mở mà hệ thống vừa hỏi (tin `CON_NGUY_HIEM` hoặc `HOI_PIN` trong 24 giờ). Có một sự vụ thì ghi
câu trả lời vào sự vụ đó; có nhiều thì gửi mẫu `CHON_MA` liệt kê mã; không có thì để tin đi tiếp như tin mới.

**Lý do**: tin ngắn không có vị trí; nếu để bước gộp trùng xử lý, nó thành sự vụ mới ở `NEED_INFO` hoặc gộp nhầm. Không
dùng LLM: tập câu trả lời nhỏ, quy tắc kiểm được và chạy OFFLINE.

**Đã loại**: để LLM hiểu câu trả lời (không cần, và đóng phiếu là việc có hậu quả); bắt người dân gõ mã phiếu trong mọi
câu trả lời (người đang kẹt không nhớ mã).

## R-05 Hàng đợi tin ra (GĐ1)

**Câu hỏi**: hộp thư đi hiện là danh sách trong bộ nhớ (`backend/src/cuunan/service/center.py:398`).

**Quyết định**: bảng `citizen_outbox` trong Postgres, cùng thư viện và cùng cách khóa hàng `SKIP LOCKED` với hộp thư vào của
F05 (F05 research R-03). Khóa chống gửi trùng là băm của (khóa liên lạc, mã sự vụ, mã mẫu, số thứ tự trạng thái), ràng buộc
duy nhất. Thử lại có lùi theo cấp số nhân (5 giây, 30 giây, 2 phút, 10 phút), tối đa 5 lần; hết lượt thì thử kênh SMS nếu
có số, không thì đánh dấu "chưa gửi được" cho bàn trực. Bộ nối kênh dùng chung giao diện `ChannelAdapter.send` của F05.

**Lý do**: một xã không cần hàng đợi riêng (đã chốt ở #2: thêm NATS chỉ khi đo thấy cần). Ghi tin vào hàng đợi trong cùng
giao dịch đổi trạng thái thì không thể có trạng thái mới mà không có tin.

**Đã loại**: gửi ngay trong lời gọi đổi trạng thái (lỗi kênh làm hỏng thao tác của chỉ huy); hàng đợi riêng (thêm một dịch
vụ phải vận hành cho một xã).

## R-06 Bản tin SMS không dấu

**Câu hỏi**: tin có dấu dài hơn 70 ký tự sẽ bị chia nhiều tin và tốn tiền; nhiều máy cũ hiển thị lỗi.

**Quyết định**: mỗi mẫu có thêm trường `sms` viết sẵn, không dấu, đã duyệt, gồm mã phiếu và "112", dài tối đa 160 ký tự
sau khi điền khe dài nhất. Không sinh tự động bằng cách cắt: kiểm thử khẳng định mọi mẫu đều vừa (SC-006).

**Lý do**: cắt tự động có thể cắt mất "112" hoặc đổi nghĩa câu. Câu chữ gửi người dân phải do người duyệt.

## R-07 Bảng số đo trước và sau GĐ0

| Lần đo | Commit | Tin có số phút trước `EN_ROUTE` | Có tin `DOI_DANG_DEN` khi đội nhận | Người báo đóng được phiếu `STALE` |
|---|---|---|---|---|
| Trước sửa GĐ0 (đo khi viết spec, 10/12/2026) | `c100e01` | 1 (mẫu `DA_GIAO_DOI` lúc `ASSIGNED`) | Có | Không (chưa có đường trả lời) |
| Trước sửa GĐ0 (T001, trên commit tích hợp) | `1914888` (11/12/2026, laptop demo) | 1 | Có | Không |
| Sau sửa GĐ0 (đo một phần: PR #76, chưa có #67) | `7117782` (11/12/2026) | 1 (câu `DA_GIAO_DOI` mới nằm ở #67) | Có | Có |
| Sau sửa GĐ0 (T054, sau khi #67 và #76 gộp) | `929f23f` (22/12/2026, laptop của Minh, OFFLINE) | 0 | Có | Có (`citizen_reply`; theo quyết định Vai A ngày 16/12, câu "an toàn" vào hàng duyệt và người trực đóng) |

Cách đo ở quickstart.md bước 2.

## R-08 "Lần cuối thấy" (GĐ1)

**Câu hỏi**: lưu phần trăm pin và vị trí cuối ở đâu? F38 cần đọc để dựng sổ trạng thái hộ.

**Quyết định**: bảng riêng `incident_last_seen` (một dòng mỗi sự vụ, ghi đè khi có thông tin mới) và trường chỉ đọc
`last_seen` trong `incident_view`; không thêm trường vào `Incident` của F01. Cờ "pin yếu" tính khi dựng giao diện, không lưu.

**Lý do**: không đổi hợp đồng của F01 khi chưa cần; F38 đọc qua cùng hàm truy vấn. Không ảnh hưởng mức ưu tiên (F11 không
đọc bảng này), đúng AC-F16-21.

## R-09 Bộ mẫu tin có phiên bản (GĐ1)

**Quyết định**: chuyển `APPROVED_TEMPLATES` từ hằng trong mã sang tệp `data/reference/mau-tin-nguoi-dan.toml`, đọc bằng
`tomllib` (thư viện chuẩn), kiểm bằng mô hình Pydantic `MessageTemplate`. Mỗi mẫu có `id`, `version`, `body_vi`, `sms`,
`slots`, `allowed_states`, `approved_by`, `approved_on`. Mẫu thiếu `approved_by` vẫn nạp được nhưng POL-002 trả `HOI_NGUOI`.
Nhật ký `OUTBOX` ghi `template_id` và `template_version`.

**Lý do**: đổi câu chữ không cần sửa mã; người duyệt và phiên bản nằm trong lịch sử Git của tệp dữ liệu. `tomllib` có sẵn
từ Python 3.11 nên không thêm phụ thuộc.

## R-10 Chặn dò mã phiếu (GĐ1)

**Quyết định**: giới hạn theo cửa sổ trượt trong bộ nhớ, khóa là băm của địa chỉ IP người gọi: tối đa 10 mã khác nhau mỗi
phút cho tra cứu và trả lời cộng lại; vượt thì khóa 5 phút, trả 429 với câu tiếng Việt có "112". Bản công khai sau proxy đọc
địa chỉ từ header proxy tin cậy (cấu hình F27).

**Lý do**: một tiến trình API cho một xã là đủ; không thêm dịch vụ. Địa chỉ IP băm nên không lưu dữ liệu cá nhân thô.

## R-11 Số đo SC-004 và SC-005 (T057, GĐ1)

Cách đo: `backend/tests/test_f16_success_criteria.py`. Mã được đo: `118ba91`, nhánh `feat/f16-templates` (#200) sau khi
gộp nhánh tích hợp. Đo ngày 22/12/2026 trên laptop của Minh. Bộ câu do Claude viết trước khi chạy; Minh chưa rà.

| Tiêu chí | Bộ đo | Kết quả | So với mục tiêu |
|---|---|---|---|
| SC-004 | 30 câu trả lời ngắn tổng hợp theo danh sách từ khóa ở spec mục Giả định, có biến thể hoa thường, có dấu hoặc không, khoảng trắng thừa, kênh Zalo hoặc SMS. Ba tình huống: A, 14 câu trả lời câu hỏi lại khi sự vụ `STALE`; B, 8 câu trả lời câu hỏi pin; C, 4 cặp (8 câu) khi cùng số có hai sự vụ đang mở | 30/30. A: 14/14 về đúng sự vụ. B: 8/8 về đúng sự vụ, ghi đúng phần trăm pin. C: 4/4 câu đầu được hỏi lại kèm đủ hai mã phiếu, 4/4 mã được chọn về đúng sự vụ. 0 sự vụ mới, 0 tin mới, 0 lần gộp | Đạt `[Mục tiêu]` 100% |
| SC-005 | 5 hạt giống × 200 tin `DOI_DANG_DEN` qua tiến trình gửi thật. Bộ nối giả lập lỗi tạm thời mỗi lượt với xác suất 0,2; tỉ lệ lỗi thật 0,170 đến 0,222 theo hạt giống, chung là 250/1.250 lượt = 0,200. Tiến trình gửi thứ hai chạy chen vào giữa mỗi lượt gửi của tiến trình thứ nhất | 1.000/1.000 tin tới đúng một lần. 0 tin tới hai lần, 0 tin "chưa gửi được", 0 tin phải rơi về SMS | Đạt `[Mục tiêu]` 100% |

Phép đo có bắt được lỗi không: 7 lượt cố ý phá, mỗi lượt sửa một chỗ trong mã, đều làm kiểm thử đỏ.

- Cổng tiếp nhận bỏ qua bộ định tuyến: 26/26 ca SC-004 đỏ.
- Không bỏ dấu trước khi so từ khóa: 8 ca có dấu đỏ.
- Không hỏi lại khi có hai sự vụ: 4/4 ca tình huống C đỏ.
- Mẫu pin không nhận khoảng trắng trước "%": ca " 20 % " đỏ.
- Không đánh dấu "đang gửi" khi lấy tin: 5/5 hạt giống đỏ, vì tin bị gửi hai lần. Lượt đầu dùng hai luồng thật thì lỗi
  này sống sót, vì hai luồng không chen nhau đúng lúc. Phép đo đã đổi sang cho tiến trình thứ hai chạy chen vào một cách
  tất định.
- Tin đã gửi vẫn để "chờ gửi": 5/5 đỏ.
- Không thử lại khi lỗi tạm thời: 5/5 đỏ.

Giới hạn:

- **Ngoài danh sách từ khóa (Q5).** Bộ 30 câu chỉ gồm dạng trong danh sách. Đo thêm 8 dạng ngoài danh sách: "Còn nha",
  "còn ạ", "an toàn rồi ạ", "đã an toàn rồi", "pin còn 15%", "15 phần trăm", "ok", "Cảm ơn".
  - 0/8 được hiểu là câu trả lời.
  - 8/8 đi qua cổng tiếp nhận như tin thường và gộp vào đúng sự vụ của người báo; 0 sự vụ mới.
  - Hệ quả: "an toàn rồi ạ" không vào hàng duyệt "đã an toàn", "pin còn 15%" không ghi "lần cuối thấy".
  - Đây là dữ liệu cho Vai C và Luân khi trả lời Q5. Kiểm thử
    `test_reply_outside_the_keyword_list_never_opens_an_incident` giữ điều kiện "không sinh sự vụ mới" cả khi danh sách
    được mở rộng.
- **Bản bộ nhớ của hàng đợi.** SC-005 đo trên hàng đợi trong bộ nhớ. Khi tắt máy giữa lúc gửi, dòng "đang gửi" có thể
  được gửi lại một lần (contracts/outbound-queue.md); bản Postgres (T039) chưa làm.
- **Chỉ lỗi tạm thời.** Bộ nối giả lập chỉ lỗi tạm thời. Lỗi hẳn và bộ nối treo lâu không nằm trong phép đo này; lỗi hẳn
  có kiểm thử riêng ở `test_outbound_queue.py`.

## R-12 Câu hướng dẫn lên cao gửi cho ca nào (24/12/2026)

**Câu hỏi**: `HUONG_DAN_CHO` khuyên "hãy lên chỗ cao nhất an toàn". Trước 24/12 câu này đi theo mọi luật `R_TINH_MANG_*`, kể
cả sạt lở (lên sườn đang trượt là đi vào chỗ nguy hiểm) và cấp cứu y tế (không giúp gì cho người đau ngực).

**Quyết định của Vai A, 24/12/2026**: không gửi khi luật tính mạng kích hoạt chỉ là sạt lở hoặc cấp cứu. Câu chữ giữ nguyên.

**Ca có nhiều dấu hiệu** (Claude chọn, Minh chưa rà), ở `backend/src/cuunan/comms/wait_guidance.py`:

| Ca | Gửi | Lý do |
|---|---|---|
| Ngập, mắc kẹt trong nước | có | đúng tình huống câu được viết cho |
| Ngập và cấp cứu | có | nước là mối nguy đang tới; câu nói "chỗ cao nhất an toàn", không bắt leo |
| Ngập và sạt lở | không | leo lên chỗ cao là leo về phía sườn đang trượt |
| Ngập và mới có dấu hiệu sắp sạt lở (đồi kêu, suối đục bất thường) | không | cùng lý do, dù luật sạt lở chưa kích hoạt |
| Chỉ sạt lở, chỉ cấp cứu | không | quyết định của Vai A |

Bộ trích xuất xếp cả "nhà sập", "tường nứt" vào `sat_lo`, nên nhà đang sập trong nước lên cũng không nhận câu này.

**Vẫn gửi như cũ**: tin xác nhận `TIEP_NHAN` với mã phiếu và "Khẩn cấp gọi 112", và câu hỏi pin. Tin gửi người dân hiện chỉ
nêu 112; không câu nào nêu 115, kể cả cho ca cấp cứu.

**Đã đóng 02/01/2027** (Vai A duyệt bản 2, xem R-13): bản 1 của `DA_GIAO_DOI` có đoạn "Ở nơi cao, giữ pin điện thoại" và đi cho mọi sự vụ được giao đội, không xét loại nguy hiểm.
Lời đó có thể sai với ca sạt lở, nhà sập, và thừa với ca cấp cứu, ca xin nhu yếu phẩm. Bản 2 bỏ đoạn này.

## R-13 Đề xuất cho T056 (31/12/2026): Vai A đã duyệt điểm 2 và 3 ngày 02/01/2027, điểm 1 Luân trả lời 02/01/2027, chờ Vai A duyệt

Danh sách từ khóa **chưa đổi**; câu `DA_GIAO_DOI` đã lên bản 2. Đã rà: 15 mẫu trong `data/reference/mau-tin-nguoi-dan.toml` và mẫu
`DIEM_DANH` đều có người duyệt và ngày; ngưỡng pin 20% đã duyệt (Q2). Còn ba điểm:

**1. Từ khóa trả lời (Q5).** Giữ cách so nguyên câu, thêm:

| Loại | Thêm | Không thêm, và lý do |
|---|---|---|
| Mọi loại | bỏ dấu `.` `,` `!` và một tiếng đệm cuối câu: "ạ", "nha", "nhé", "nghe", "hen" | không bỏ dấu "?" vì "an toàn không?" là câu hỏi |
| An toàn | "đã an toàn rồi", "tui an toàn rồi", "tôi an toàn rồi", "cả nhà an toàn (rồi)", "hết nguy hiểm (rồi)" | "ok", "cảm ơn", "ổn": không nói rõ người đã an toàn |
| Còn nguy hiểm | "vẫn còn nguy hiểm", "còn nguy hiểm lắm", "chưa an toàn", "chưa hết nguy hiểm" | "còn kẹt", "nước còn lên": là tin mới, phải qua trích xuất |
| Pin | "pin còn 15%", "còn 15%", "15 phần trăm" | "còn 15" không có "%" hay "pin": có thể là số người |

Đo thử ngày 31/12/2026 bằng một bản nháp ngoài kho mã, trên `f6b13b24`: nhận 6/8 dạng ngoài danh sách ở R-11 (còn "ok" và "Cảm ơn",
cố ý); 14/15 câu dễ nhầm không đổi cách hiểu, câu thứ 15 là "chưa an toàn", nay hiểu đúng là còn nguy hiểm; 0 câu mới khớp trong 190
chuỗi từ hai từ, dài tối đa 40 ký tự của `data/scenarios/` và `eval/`. Các câu thử do Claude viết, chưa có người vùng Trung hay Nam
rà. "An toàn" vẫn chỉ đưa vào hàng chờ người duyệt, không tự đóng sự vụ.

**2. Câu `DA_GIAO_DOI` (điểm còn mở ở R-12).** Vai A duyệt 02/01/2027, đã áp dụng: bản 2, bỏ "Ở nơi cao": "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn
khi đội lên đường. Giữ pin điện thoại." Lời khuyên lên cao đã có ở `HUONG_DAN_CHO`, mẫu có xét loại nguy hiểm.

**3. Năm câu `REPLY_ACK` trên trang tra cứu** (`backend/src/cuunan/comms/templates.py`). Chú thích trong mã ghi "cùng quy trình duyệt",
nhưng không có người duyệt hay ngày. Vai A duyệt nguyên văn cả năm câu ngày 02/01/2027.

## R-14 Phiếu trả lời Q5 cho Vai C và Luân (soạn 31/12/2026, trả lời 02/01/2027)

Ghi "có" hoặc "không" vào cột cuối, thêm câu quê mình hay nhắn nếu bảng thiếu. Danh sách đang chạy
(`backend/src/cuunan/comms/replies.py`): an toàn gồm "an toàn", "đã an toàn", "an toàn rồi"; còn nguy hiểm gồm "còn", "còn nguy hiểm",
"vẫn còn". So không phân biệt dấu và hoa thường, phải trùng cả câu. Câu trả lời "đã an toàn" chỉ đưa sự vụ vào hàng chờ duyệt, người
trực vẫn là người đóng.

| Người dân nhắn | Đề xuất hiểu là | Hại gì nếu hiểu sai | Vai C, Luân trả lời |
|---|---|---|---|
| "an toàn rồi ạ", "đã an toàn rồi" | đã an toàn | Thấp: còn người trực duyệt | có |
| "còn nha", "còn ạ", "dạ còn" | còn nguy hiểm | Thấp: sự vụ vẫn mở | có |
| "pin còn 15%", "15 phần trăm" | pin 15% | Thấp: không đổi mức ưu tiên | có |
| "ổn rồi", "hổng sao", "không sao rồi", "hông sao hết" | đã an toàn? | Trung bình: có thể chỉ là người báo ổn, không phải người gặp nạn | không: giữ như tin thường, người trực đọc |
| "chưa", "chưa ai tới" | còn nguy hiểm? | Thấp: hiểu là còn nguy hiểm thì sự vụ vẫn mở | có |
| "ok", "cảm ơn" | không hiểu là câu trả lời, giữ như tin thường | Cao nếu coi là an toàn: có thể chỉ là đã đọc tin | không: giữ như tin thường |

Tám dạng có ở R-11 đã đo (0/8 được hiểu); các dạng thêm ("dạ còn", "ổn rồi", "hổng sao", "không sao rồi", "hông sao hết", "chưa", "chưa ai
tới") là đoán, chưa có tin thật nào làm chứng. Có trả lời thì thêm từ vào hai tập ở `replies.py`, thêm ca vào
`backend/tests/test_f16_success_criteria.py`, rồi đóng T056.

**Đã áp dụng ngày 02/01/2027** (`backend/src/cuunan/comms/replies.py`, ca ở `backend/tests/test_reply_keywords_q5.py`). Cột trả lời do
trợ lý AI đề xuất, Luân đồng ý; chưa có tin thật hay người vùng Trung, Nam nào khác làm chứng. Khác với đề xuất ở R-13:

- Tiếng đệm cuối câu chỉ nhận "ạ", "nha", "nhé". Bỏ "hen" và "nghe" vì so sau khi bỏ dấu: "con hen" (con bị hen), "con nghe" sẽ
  bị hiểu là "còn".
- Thêm bốn câu "còn nguy hiểm" của R-13 ("vẫn còn nguy hiểm", "còn nguy hiểm lắm", "chưa an toàn", "chưa hết nguy hiểm"): hiểu nhầm thì
  chỉ thừa một cuộc gọi lại.
- Chưa thêm "tui an toàn rồi", "tôi an toàn rồi", "cả nhà an toàn", "hết nguy hiểm": không có trong phiếu này nên chưa ai trả lời.

Khi làm thấy một lỗi có sẵn: sự vụ chưa `STALE` mà người dân trả lời "còn nguy hiểm" qua bot hay SMS thì câu được cất vào
`citizen_replies` nhưng bàn trực không được báo, trái với `contracts/reply-router.md` quy tắc 3. Nút trên trang tra cứu không bị. Đã sửa.

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Ai trả lời | Giả định mặc định nếu chưa có |
|---|---|---|---|
| Q1 | Tên sản phẩm trong dòng tin tự động là gì sau PR đổi tên? | Vai A, Minh | Giữ chỗ giữ tên hiện tại. Đã trả lời 22/12/2026: Vai A duyệt "(Tin tự động từ hệ thống hỗ trợ cứu nạn Kairos. Khẩn cấp gọi 112.)" |
| Q2 | Ngưỡng "pin yếu" và khung chờ câu hỏi pin | Vai A | 20%, 10 phút. Đã trả lời 19/12/2026: Vai A duyệt 20%, hỏi tối đa một lần mỗi sự vụ |
| Q3 | Bot Zalo của đội có gửi tin chủ động ngoài cửa sổ trả lời được không? | Luân, Minh (#2) | Không; ngoài cửa sổ thì rơi về SMS |
| Q4 | Mẫu tin chủ động của nhà cung cấp nhắn tin có được duyệt trước Chung kết không? | Vai A (F30) | Không; chạy bản giả lập có nhãn "mô phỏng" |
| Q5 | Danh sách từ khóa trả lời có cần thêm phương ngữ? | Vai C, Luân | Dùng danh sách ở spec mục Giả định. Số đo 8 dạng ngoài danh sách ở R-11; danh sách đề xuất ở R-13, phiếu trả lời ở R-14. Luân trả lời 02/01/2027 ở R-14, chờ Vai A duyệt |
