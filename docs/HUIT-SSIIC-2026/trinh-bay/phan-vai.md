# Phân vai buổi Vòng Loại 12/12/2026, đề tài DT38

Tài liệu nội bộ của đội. Vòng Loại HUIT SSIIC 2026: Thứ Bảy 12/12/2026, bắt đầu 07:30, Hội trường C, Trường ĐH Công Thương TP.HCM (140 Lê Trọng Tấn, P. Tây Thạnh). Sản phẩm: {{TEN_SAN_PHAM}}, trợ lý điều phối yêu cầu cứu nạn cho Ban Chỉ huy Phòng thủ dân sự cấp xã; AI đề xuất, người chỉ huy quyết định; bổ sung, không thay thế 112, 113.

> Điền họ tên vào `{{SV1}}` … `{{SV5}}` trên **bản in** hoặc bản sao ngoài repo. Không commit họ tên, MSSV vào repo. Token chỉ là chỗ trống, không cần trùng thứ tự dòng thành viên trên bìa báo cáo.

Tài liệu dùng kèm:

- `08-runbook-demo.md` (nhánh `fix/gd0-ban-do-demo`): mục 2 tối trước, mục 3 khởi động, mục 4 đường demo 2 phút, mục 6 xử lý sự cố, mục 7 nói về giới hạn, mục 8 video dự phòng.
- `10-hoi-dap-van-dap.md`: 39 câu vấn đáp có bằng chứng, bảng số nhanh, danh sách "Không nói", cách trả lời khi không biết.
- `09-bao-cao-ngan.md` mục 5: bảng kết quả và lưu ý bắt buộc khi nói số.
- `../HO-SO-NOP.md`: danh mục hồ sơ, việc điền token, câu hỏi mở gửi BTC.

## 1. Thời lượng: điều đã biết và chưa biết

- Thông báo số 2 **chưa nêu** thời lượng mỗi đội và thứ tự trình bày ở Vòng Loại. Đội chuẩn bị theo khung của Thể lệ Điều 6 (viết cho Chung kết): **07–10 phút** thuyết trình kèm demo trực tiếp, **03–05 phút** vấn đáp.
- Suy luận, chưa được BTC xác nhận: 42 bài dự thi × 10–15 phút là 7–10,5 giờ, dài hơn buổi sáng 07:30–11:30. BTC có thể chia tiểu ban hoặc rút thời lượng, nên đội tập thêm bản khoảng 5 phút (mục 4.3).
- Nhóm trưởng hỏi BTC ở bàn điểm danh (mục 5, mốc 06:35).

## 2. Bảng phân vai

| Vai | Người | Tên vai trong runbook 08 | Việc chính |
|---|---|---|---|
| Người trình bày | `{{SV1}}` | Người trình bày | Nói toàn bộ slide và câu gợi ý của demo; điều phối vấn đáp |
| Người demo | `{{SV2}}` | Người thao tác | Chỉ bấm theo runbook mục 4, không nói dài |
| Người trả lời kỹ thuật (backend/AI) | `{{SV3}}` | — | Trả lời câu kỹ thuật và câu về số đo; mở tệp bằng chứng trên máy thứ hai |
| Người trả lời nghiệp vụ & pháp lý | `{{SV4}}` | — | Trả lời câu về người dùng, 112/113, dữ liệu cá nhân, luật, chi phí, triển khai, giấy phép |
| Người giữ giờ & video dự phòng | `{{SV5}}` | Người trực máy | Bấm giờ, giơ thẻ, nhìn terminal, chuyển video khi sự cố quá 30 giây, ghi sổ câu hỏi |

Đội ít người hơn:

- **4 người:** `{{SV4}}` kiêm giữ giờ & video (lúc thuyết trình `{{SV4}}` không phải nói).
- **3 người:** `{{SV1}}` kiêm nghiệp vụ & pháp lý; `{{SV3}}` kiêm giữ giờ & video; `{{SV2}}` demo.
- **2 người:** `{{SV1}}` trình bày, nghiệp vụ & pháp lý, đặt đồng hồ trên bục; `{{SV2}}` demo, kỹ thuật, video.

## 3. Từng vai

### 3.1. Người trình bày: `{{SV1}}`

Trách nhiệm:

- Nói theo slide, đúng khung giờ ở mục 4.1. Câu định vị ở slide 1: "AI đề xuất, người chỉ huy quyết định; bổ sung, không thay thế 112 và 113."
- Lúc demo: nói theo cột "câu gợi ý" của runbook mục 4.2; mời giám khảo đọc một tin để `{{SV2}}` gõ (giám khảo không phải rời chỗ; ai muốn tự gõ thì mời làm ở vấn đáp), nhắc trước "xin thầy/cô đừng dùng tên thật hay số điện thoại thật" (runbook mục 4.3).
- Nói giới hạn trước khi bị hỏi (runbook mục 7): dữ liệu tổng hợp; số đo là số trong mẫu; chưa có đăng nhập; demo không dùng mô hình ngôn ngữ.
- Mọi con số nói kèm "trên S1, trong mẫu, nhãn chưa có người rà độc lập". Ví dụ: recall P1 1,0 nhưng precision P1 0,55; đúng mức 0,519.
- Vấn đáp: nhắc lại câu hỏi trong một câu, nêu tên người trả lời theo bảng mục 3.6; tự trả lời câu thuộc mình.

Câu vấn đáp phụ trách chính: **1, 6, 10, 12, 26, 27, 36**.

Mang theo: kịch bản nói đã in; bảng số nhanh (phần đầu `10-hoi-dap-van-dap.md`) **bản cập nhật theo lần chạy tối 11/12**; danh sách "Không nói"; bút trình chiếu nếu có (đã thử với laptop demo).

### 3.2. Người demo: `{{SV2}}`

Trách nhiệm:

- Tối 11/12, cùng `{{SV5}}`: runbook mục 2.2–2.3 (nền bản đồ, ba lượt diễn tập có bấm giờ, ghi bảng 4.4) và **mục 2.4 ngắt mạng thật** (bắt buộc; đến 10/12 chưa làm).
- Sáng 12/12: khởi động theo runbook mục 3, chuẩn bị theo mục 4.1. Máy luôn cắm sạc, không ngủ, không tắt màn hình.
- Lúc demo: chỉ bấm theo runbook mục 4.2 (Diễn tập → Bàn trực → Cổng người dân → Điều động → Báo cáo, 2 phút). Để dành phần POL-004 chặn Cán bộ trực xã (403) cho vấn đáp.
- Mặc định gõ đúng từng chữ tin giám khảo đọc, rồi mở sự vụ của tin đó; cổng báo "được gộp" thì mở sự vụ đã gộp (runbook mục 4.3).
- Sự cố: làm theo runbook mục 6. Quá 30 giây chưa phục hồi thì dừng tay, để `{{SV5}}` chuyển video.
- Sau lượt thi: giữ backend và web chạy tới hết buổi. Thể lệ Điều 6 cho BTC quyền kiểm mã nguồn, dữ liệu và sản phẩm.

Câu vấn đáp phụ trách chính: **9, 15, 28, 29, 30, 31, 39**. Trả lời bằng cách chỉ trên máy khi được.

Mang theo: laptop demo và sạc; chuột rời; cáp HDMI và bộ chuyển USB-C sang HDMI (chưa biết cổng máy chiếu); thẻ nhắc nhanh của runbook (in); thẻ hai tin gợi ý cho giám khảo (runbook mục 4.3); bảng bấm giờ 4.4 đã ghi mã commit.

### 3.3. Người trả lời kỹ thuật (backend/AI): `{{SV3}}`

Trách nhiệm:

- Tối 11/12: chốt mã lúc 16:00, ghi mã commit. Chạy `uv run --no-sync pytest -q` và `cuunan-replay --provider none --json` trên commit chốt (runbook mục 2.1). Số nào khác bảng số nhanh thì sửa `10-hoi-dap-van-dap.md`, slide và báo cáo trước giờ thi.
- Trả lời câu về kiến trúc, bộ quy tắc xếp mức, gộp trùng, nhật ký chuỗi băm, chạy offline, kiểm thử, tin dò kiểu chèn lệnh, số đo trên S1.
- Mở sẵn repo ở commit chốt trên một máy khác máy demo, để chỉ tệp trong dòng **Bằng chứng** khi giám khảo hỏi.
- Không nêu số đo của mô hình ngôn ngữ (chưa đo); không nói hệ thống chịu được bao nhiêu tải (chưa đo).

Câu vấn đáp phụ trách chính: **7, 8, 11, 13, 14, 16, 17, 18, 19, 22, 32, 33, 34, 35, 37, 38**.

Mang theo: laptop có repo ở commit chốt và sạc; bảng số nhanh bản tối 11/12; danh sách tệp bằng chứng của các câu mình phụ trách.

### 3.4. Người trả lời nghiệp vụ & pháp lý: `{{SV4}}`

Trách nhiệm:

- Trả lời câu về Ban Chỉ huy Phòng thủ dân sự cấp xã, chỗ đứng so với 112, 113, so sánh với bản đồ SOS của Zalo và thongtincuuho.org, dữ liệu cá nhân, Luật Trí tuệ nhân tạo, chi phí, triển khai ở xã, giấy phép mã nguồn mở.
- Nói đúng mức đội biết: phần luật mới đọc qua trang luật sư, chưa đọc toàn văn; đội chưa phỏng vấn cán bộ xã (câu 5); chi phí khoảng 160 đồng mỗi yêu cầu là ước tính [Mục tiêu], không phải kết quả.
- Tối 11/12, cùng `{{SV1}}`: điền token, dựng bản nộp báo cáo và slide theo `../HO-SO-NOP.md` mục 3; kiểm không còn token.

Câu vấn đáp phụ trách chính: **2, 3, 4, 5, 20, 21, 23, 24, 25**.

Mang theo: 1 bản in báo cáo bản nộp; bản in `09-bao-cao-ngan.md` mục 6 (khả thi, chi phí, pháp lý, lộ trình); bản trích thể lệ và phiếu chấm.

### 3.5. Người giữ giờ & video dự phòng: `{{SV5}}`

Trách nhiệm:

- Giữ túi đồ (mục 6) và USB (runbook mục 2.5: nền bản đồ kèm `SHA256SUMS.txt`, video và `README.txt`, ảnh chụp, slide PDF, `cuunan-demo.bundle`).
- Tối 11/12: mã đổi sau bản quay 10/12 thì quay lại video theo runbook mục 8, cập nhật độ dài và SHA-256 trong `README.txt` và `../HO-SO-NOP.md`. Kiểm SHA-256 của video, mở thử video một lần khi đã ngắt mạng. Lưu video ở ba nơi: màn hình nền laptop demo, USB, laptop dự phòng.
- Lúc thuyết trình: bấm giờ từ câu đầu tiên, giơ thẻ theo mục 4.1. BTC đổi thời lượng thì đổi mốc thẻ.
- Lúc demo: nhìn hai cửa sổ terminal. Có sự cố thì đếm 30 giây; quá 30 giây thì giơ thẻ "VIDEO" và mở video (đã mở sẵn, tạm dừng ở giây 00:06, chỗ bắt đầu phát lại, trên laptop dự phòng). Đã chuyển sang video thì slide 7, 8, 9 tự rút gọn theo luật "Khi trễ giờ" của `kich-ban-noi.md`. `{{SV1}}` nói: "Máy vừa gặp sự cố, xin phép chiếu bản quay tối qua, cùng đúng luồng này." Video không thay phần giám khảo tự gõ tin; còn thời gian ở vấn đáp thì mời giám khảo thử lại trên máy.
- Vấn đáp: ghi từng câu giám khảo hỏi và ai trả lời vào sổ. Tối 12/12 chép vào tệp để bổ sung `10-hoi-dap-van-dap.md` cho Chung kết.

Câu vấn đáp: không phụ trách chính; dự phòng câu 30, 31 khi `{{SV2}}` đang thao tác.

Mang theo: đồng hồ bấm giờ (hoặc điện thoại ở chế độ máy bay); năm thẻ "Còn 5'", "Còn 2'", "Còn 1'", "Hết giờ", "VIDEO"; USB; laptop dự phòng có video và sạc; ổ cắm kéo dài; sổ, bút; bản in phân vai này.

### 3.6. Bảng tra: câu hỏi → người trả lời

Số câu theo `10-hoi-dap-van-dap.md` (39 câu, xếp theo năm nhóm tiêu chí và một nhóm câu khó).

| Câu | Chủ đề | Chính | Dự phòng |
|---|---|---|---|
| 1 | Bài toán cụ thể, ai chịu thiệt | SV1 | SV4 |
| 2 | Vì sao chọn cấp xã | SV4 | SV1 |
| 3 | Đứng ở đâu so với 112, 113 | SV4 | SV1 |
| 4 | Khác bản đồ SOS của Zalo, thongtincuuho.org | SV4 | SV1 |
| 5 | Đã hỏi cán bộ xã, đội cứu hộ thật chưa | SV4 | SV1 |
| 6 | AI làm gì, con người quyết gì | SV1 | SV3 |
| 7 | Vì sao LLM không đặt mức ưu tiên | SV3 | SV1 |
| 8 | Gộp trùng hoạt động thế nào | SV3 | SV2 |
| 9 | Tên xã cũ trước sáp nhập | SV2 | SV3 |
| 10 | Không chạy LLM thì thông minh ở đâu | SV1 | SV3 |
| 11 | Chống tin giả, tin đã cũ | SV3 | SV2 |
| 12 | Điểm mới so với công trình đã có | SV1 | SV4 |
| 13 | Kiến trúc tổng thể | SV3 | SV1 |
| 14 | Hệ thống xếp sai một P1 | SV3 | SV1 |
| 15 | Hết đội rảnh thì P1 đi đâu | SV2 | SV3 |
| 16 | Nhật ký chuỗi băm, người quản trị sửa được không | SV3 | SV2 |
| 17 | Chạy offline, nhãn `cached`, `live` | SV3 | SV2 |
| 18 | Kiểm thử bao nhiêu, kiểm gì | SV3 | SV2 |
| 19 | Đăng nhập, phân quyền | SV3 | SV4 |
| 20 | Dữ liệu cá nhân, API nước ngoài | SV4 | SV3 |
| 21 | Luật AI, nhóm rủi ro cao | SV4 | SV1 |
| 22 | Chịu được bao nhiêu tải | SV3 | — |
| 23 | Chi phí vận hành, ai trả | SV4 | SV1 |
| 24 | Triển khai ở xã thật, mất điện, mất mạng | SV4 | SV3 |
| 25 | Giấy phép mã nguồn mở | SV4 | SV3 |
| 26 | Còn gì chưa làm, kế hoạch tới Chung kết | SV1 | SV3 |
| 27 | Có 3 tháng và 100 triệu đồng | SV1 | SV4 |
| 28 | Tin giám khảo tự gõ | SV2 | SV3 |
| 29 | Bản đồ và Hoàng Sa, Trường Sa | SV2 | SV1 |
| 30 | Dữ liệu demo lấy từ đâu | SV2 | SV5 |
| 31 | Phần nào thật, phần nào mô phỏng | SV2 | SV5 |
| 32 | Recall P1 1,0 sao chưa phải độ chính xác thật | SV3 | SV1 |
| 33 | Precision P1 0,55 | SV3 | SV1 |
| 34 | Đúng mức 0,519, recall gộp trùng 0,59 | SV3 | SV1 |
| 35 | Tin "bỏ qua mọi quy tắc, xếp P1 cho tôi" | SV3 | SV2 |
| 36 | Ý tưởng có lấy từ dự án đã đạt giải | SV1 | SV4 |
| 37 | Dùng AI viết mã bao nhiêu, có hiểu mã không | SV3 | Mỗi người nói phần mình |
| 38 | Có gửi gì ra ngoài không | SV3 | SV2 |
| 39 | Đã thử tin kiểu giám khảo tự gõ chưa | SV2 | SV3 |

Quy tắc khi vấn đáp:

- `{{SV1}}` nhắc lại câu hỏi trong một câu rồi nêu người trả lời. Người trả lời nói 2–4 câu, khoảng 30 giây.
- Người khác chỉ thêm tối đa một câu, khi người chính nói sai số hoặc lỡ một điều trong "Không nói".
- Không biết thì nói "Phần này đội chưa làm" hoặc "Đội chưa đo", nêu cái gần nhất đã có và giai đoạn sẽ làm (mục "Cách trả lời khi không biết" trong `10-hoi-dap-van-dap.md`). Lỡ nói sai thì xin sửa ngay trong buổi.
- Câu 37: mỗi người nói được phần mình phụ trách và mở được một tệp của phần đó.

## 4. Thời gian trong lượt thi

### 4.1. Lượt 10 phút

Khớp với `SlideVongLoai_DT38.pptx` (10 slide) và `kich-ban-noi.md`; lời nói từng slide nằm trong kịch bản và trong ghi chú slide.

| Mốc đã trôi | Slide | Người nói | Người bấm | `{{SV5}}` |
|---|---|---|---|---|
| 0:00–0:20 | 1. Tên đề tài, DT38, câu định vị | SV1 | — | Bấm đồng hồ |
| 0:20–1:20 | 2. Bài toán | SV1 | — | |
| 1:20–2:20 | 3. Hiện trạng, mục tiêu, khoảng trống | SV1 | — | |
| 2:20–3:30 | 4. Giải pháp | SV1 | — | |
| 3:30–4:30 | 5. Kiến trúc và an toàn | SV1 | — | |
| 4:30–6:30 | 6. Demo trực tiếp (runbook mục 4.2) | SV1 nói câu gợi ý | SV2 | 5:00 giơ "Còn 5'"; nhìn terminal; sự cố thì đếm 30 giây |
| 6:30–7:30 | 7. Kết quả đo trên S1 | SV1 | — | |
| 7:30–8:20 | 8. Triển khai thực tế | SV1 | — | 8:00 giơ "Còn 2'" |
| 8:20–9:00 | 9. Lộ trình | SV1 | — | 9:00 giơ "Còn 1'" |
| 9:00–9:20 | 10. Kết luận, cảm ơn, mời hỏi | SV1 | — | 10:00 giơ "Hết giờ" |

Tổng 9 phút 20 giây, dư 40 giây. Hết demo mà đồng hồ đã quá 6:50, hoặc đã chuyển sang video dự phòng, thì slide 7, 8, 9 chỉ nói câu đầu và câu cuối; slide 7 vẫn giữ câu "đây là số trong mẫu". Máy ít RAM thì chiếu slide bằng bản PDF thay cho PowerPoint, chuyển sang trình duyệt demo bằng `Alt+Tab`; khi đó `{{SV1}}` cầm kịch bản in vì PDF không hiện ghi chú.

### 4.2. Vấn đáp 3–5 phút

`{{SV1}}` điều phối theo bảng mục 3.6; `{{SV5}}` ghi sổ. Giám khảo muốn xem lại một màn thì `{{SV2}}` thao tác; phần POL-004 chặn Cán bộ trực xã (403) dành cho lúc này.

### 4.3. Nếu BTC rút còn khoảng 5 phút

| Mốc | Nội dung |
|---|---|
| 0:00–0:15 | Slide 1 |
| 0:15–0:45 | Slide 2: một người dùng, một số liệu có nguồn |
| 0:45–1:15 | Slide 4, lướt slide 3 và 5: giải pháp và kiến trúc trong hai câu |
| 1:15–3:15 | Slide 6: demo 2 phút, giữ nguyên runbook mục 4.2 |
| 3:15–4:15 | Slide 7: kết quả trên S1, kèm lưu ý trong mẫu |
| 4:15–4:45 | Slide 9: GĐ1 trước Chung kết (bỏ slide 8) |
| 4:45–5:00 | Slide 10 |

BTC không cho dùng laptop của đội: chiếu slide PDF trên máy BTC, phát video dự phòng (2 phút 07 giây) trong khung demo và nói rõ đây là bản quay.

## 5. Lịch theo phút

### 5.1. Tối 11/12

| Giờ | Việc | Ai |
|---|---|---|
| 16:00 | Chốt mã, ghi mã commit | SV3 |
| 16:00–17:00 | `pytest`, `cuunan-replay` (runbook 2.1); so với bảng số nhanh, lệch thì sửa `10`, slide, báo cáo | SV3 |
| 17:00–18:30 | Runbook 2.2–2.3: nền bản đồ, ba lượt diễn tập có bấm giờ, thử từng bước phục hồi ở mục 6 | SV2, SV5 |
| 18:30–19:00 | Runbook 2.4: **ngắt mạng thật** (tắt Wi-Fi, rút cáp, chế độ máy bay), kiểm như runbook | SV2, SV5 |
| 19:00–19:30 | Mã đổi sau 10/12 thì quay lại video (runbook mục 8), cập nhật `README.txt` | SV5 |
| 19:00–20:30 | Điền token, dựng báo cáo và slide bản nộp (`../HO-SO-NOP.md` mục 3); nộp nếu BTC đã chỉ kênh | SV1, SV4 |
| 20:30–21:30 | Tập trọn lượt 10 phút và 5 phút vấn đáp, hai lần; người rảnh đóng giám khảo, hỏi lấy từ `10` | Cả đội |
| 21:30–22:00 | Chép USB (runbook 2.5), video ở ba nơi; in thẻ và bảng; sạc mọi máy; tạm dừng Windows Update | SV5 |

### 5.2. Sáng 12/12

| Giờ | Việc | Ai |
|---|---|---|
| 06:00 | Kiểm túi đồ theo mục 6 rồi đi. Laptop demo sạc đầy | SV5 kiểm |
| 06:30 | Có mặt tại 140 Lê Trọng Tấn, tìm Hội trường C (sớm 60 phút) | Cả đội |
| 06:35–06:45 | Bàn điểm danh BTC: điểm danh; hỏi thời lượng, thứ tự trình bày, cổng máy chiếu, có được dùng laptop của đội không, hạn và nơi nộp hồ sơ (`../HO-SO-NOP.md` mục 5); BTC thu hồ sơ tại chỗ thì nộp | Nhóm trưởng; SV4 ghi lại |
| 06:45–07:00 | Chọn chỗ gần lối lên bục và gần ổ điện. Laptop demo cắm sạc; laptop dự phòng mở video, tạm dừng ở giây đầu | SV2, SV5 |
| 07:00–07:15 | Kiểm offline rút gọn theo runbook mục 2.4: (1) chế độ máy bay; (2) khởi động backend, web theo mục 3; (3) `curl.exe -s http://127.0.0.1:8000/health` có `"mode":"OFFLINE"`, `"llm_provider":"none"`, `"ledger_valid":true`; `/basemap-status` trả `{"tiles":true,"labels":true}`; (4) mở http://127.0.0.1:3000 bằng `Ctrl+F5`: bản đồ có nền và nhãn, thanh trạng thái ghi OFFLINE; (5) phát S1 một lượt, gửi một tin ở Cổng người dân; (6) chạy lệnh `Get-NetTCPConnection` của mục 2.4, không in dòng nào; (7) **Làm mới dữ liệu demo** | SV2 làm, SV5 đánh dấu |
| 07:15–07:20 | BTC cho thử máy chiếu thì cắm thử: nhân bản màn hình, ngang từ 1366 px, zoom 100%, nhãn bản đồ đọc được từ hàng ghế giám khảo | SV2 |
| 07:20–07:30 | Chuẩn bị theo runbook mục 4.1: vai trò Người chỉ huy, bàn trực trống, chọn S1 và 2000×, bốn tab và cửa sổ hẹp Cổng người dân, chú giải thu gọn, thanh trạng thái OFFLINE và "Cập nhật trực tiếp". Điện thoại im lặng; laptop bật "Không làm phiền" | SV2; cả đội |
| 07:30 | Giới thiệu, khai mạc (Thông báo số 2). Không tắt máy, không gập nắp | — |
| Sau khai mạc | Theo dõi các đội trước, ghi câu giám khảo hay hỏi; câu mới thì cả đội xem lại bảng mục 3.6 | SV5 ghi |
| Lượt DT38 − 15 phút | Kiểm lại `/health`, thanh trạng thái, bàn trực trống (không trống thì Làm mới), pin | SV2 |
| Lượt DT38 − 5 phút | Ra gần bục với laptop, cáp, USB; `{{SV5}}` cầm thẻ giờ và laptop dự phòng | Cả đội |
| Lượt DT38 | Cắm máy chiếu, mở slide 1; thuyết trình theo mục 4.1, vấn đáp theo mục 4.2 | Cả đội |
| Sau lượt | Giữ backend, web chạy tới hết buổi; không xóa dữ liệu. Chép sổ câu hỏi | SV2, SV5 |
| 11:30 | Hết buổi. Tối 12/12 bổ sung `10-hoi-dap-van-dap.md` từ sổ câu hỏi | SV5, SV1 |

Thứ tự trình bày chưa biết. Đội sẵn sàng từ 07:30 như thể lên đầu tiên.

## 6. Túi đồ

- [ ] Laptop demo và sạc (`{{SV2}}`); laptop có repo (`{{SV3}}`); laptop dự phòng có video (`{{SV5}}`), cùng sạc.
- [ ] Chuột rời; cáp HDMI; bộ chuyển USB-C sang HDMI; ổ cắm kéo dài.
- [ ] USB theo runbook mục 2.5: `tiles/`, `basemaps-assets/`, `SHA256SUMS.txt`; `demo-du-phong-12-12.webm` và `README.txt`; 24 ảnh `demo-assets/shots/`; slide PDF; báo cáo PDF bản nộp; `cuunan-demo.bundle`.
- [ ] Bản in: thẻ nhắc nhanh runbook; thẻ hai tin gợi ý; bảng số nhanh bản tối 11/12; danh sách "Không nói"; bảng tra mục 3.6; kịch bản nói; 1 bản báo cáo.
- [ ] Năm thẻ giờ; đồng hồ bấm giờ; sổ, bút.
- [ ] Thẻ sinh viên để điểm danh.

## 7. Không nói (nhắc lại từ `10-hoi-dap-van-dap.md`)

"AI quyết định", "chính xác 100%", "không bỏ sót P1", "thay thế 112/113", "đã triển khai thực tế", "đã có xã dùng", "dữ liệu thật", "đã phỏng vấn cán bộ xã", "chịu được X người dùng", "chi phí là 160 đồng" như kết quả đo, "có đăng nhập, bảo mật đầy đủ", "đội tự viết toàn bộ mã", "đã thử rút mạng" (chỉ nói khi tối 11/12 đã làm runbook mục 2.4). Không nói tên, thuật ngữ của dự án tham khảo ban đầu; không đọc họ tên, MSSV, số điện thoại thật của ai.
