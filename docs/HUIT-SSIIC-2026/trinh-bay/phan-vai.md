# Phân vai buổi Vòng Loại 12/12/2026, đề tài DT38

Tài liệu nội bộ của đội. Vòng Loại HUIT SSIIC 2026: Thứ Bảy 12/12/2026, bắt đầu 07:30, Hội trường C, Trường ĐH Công Thương TP.HCM (140 Lê Trọng Tấn, P. Tây Thạnh). Sản phẩm: {{TEN_SAN_PHAM}}, trợ lý điều phối yêu cầu cứu nạn cho Ban Chỉ huy Phòng thủ dân sự cấp xã; AI đề xuất, người chỉ huy quyết định; bổ sung, không thay thế 112, 113.

> Điền họ tên vào `{{SV1}}` … `{{SV5}}` trên **bản in** hoặc bản sao ngoài repo. Không commit họ tên, MSSV vào repo. Thứ tự token khớp bìa báo cáo (`bia.local.json`): `{{SV1}}` là nhóm trưởng, `{{SV4}}` là người trình bày thứ hai, để `build_slides.py --config` điền ra đúng tên trong ghi chú slide và bản kịch bản nói. Vai của `{{SV2}}`, `{{SV3}}`, `{{SV5}}` do đội chốt.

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

Theo #40, nhóm trưởng và một bạn cùng trình bày; đổi người nói hai lần, ở ranh giới "vì sao" sang "làm thế nào" (cuối slide 3) và "kết quả" sang "đưa vào dùng" (cuối slide 7), mỗi lần bằng một câu nối đã ghi trong `kich-ban-noi.md`.

| Vai | Người | Tên vai trong runbook 08 | Việc chính |
|---|---|---|---|
| Người trình bày 1, nhóm trưởng | `{{SV1}}` | Người trình bày | Nói slide 1–3 và 8–10 (bài toán, hiện trạng, triển khai, lộ trình); điều phối vấn đáp; trả lời câu về người dùng, 112/113, pháp lý, chi phí, kiến trúc, nhật ký |
| Người trình bày 2 | `{{SV4}}` | Người trình bày | Nói slide 4–7 và câu gợi ý của demo (giải pháp, kiến trúc, demo, số đo); trả lời câu về AI, xếp mức, gộp trùng, số đo, kiểm thử, demo |
| Người demo | `{{SV2}}` | Người thao tác | Chỉ bấm theo runbook mục 4, không nói dài |
| Hỗ trợ kỹ thuật | `{{SV3}}` | — | Chốt mã, lấy số đo trên commit chốt; mở tệp bằng chứng trên máy thứ hai; dự phòng câu kỹ thuật |
| Người giữ giờ & video dự phòng | `{{SV5}}` | Người trực máy | Bấm giờ, giơ thẻ, nhìn terminal, chuyển video khi sự cố quá 30 giây, ghi sổ câu hỏi |

Đội ít người hơn:

- **4 người:** `{{SV3}}` kiêm giữ giờ & video.
- **3 người:** người thứ ba làm Người demo kiêm giữ giờ & video; `{{SV4}}` tự mở tệp bằng chứng khi cần.
- **2 người:** `{{SV1}}` làm Người demo ở slide 6 (vì `{{SV4}}` đang nói) và trở lại bục trong lúc `{{SV4}}` nói slide 7; đồng hồ đặt trên bục; video dự phòng mở sẵn trên laptop demo.

## 3. Từng vai

### 3.1. Người trình bày 1, nhóm trưởng: `{{SV1}}`

Trách nhiệm:

- Nói slide 1–3 và 8–10 theo `kich-ban-noi.md`, đúng khung giờ ở mục 4.1. Câu định vị ở slide 1: "AI đề xuất, người chỉ huy quyết định; bổ sung, không thay thế 112 và 113." Cuối slide 3 nói câu nối mời `{{SV4}}`.
- Nói giới hạn trước khi bị hỏi (runbook mục 7): chưa có đơn vị sử dụng, chưa phỏng vấn cán bộ xã; chi phí, lộ trình từ GĐ1 là [Mục tiêu]; nút biên, đồng bộ xã–tỉnh là thiết kế.
- Vấn đáp: nhắc lại câu hỏi trong một câu, nêu tên người trả lời theo bảng mục 3.6; tự trả lời câu thuộc mình. Nói đúng mức đội biết: phần luật mới đọc qua trang luật sư, chưa đọc toàn văn; chi phí khoảng 160 đồng mỗi yêu cầu là ước tính [Mục tiêu], không phải kết quả.
- Tối 11/12: quyết gộp #56 trước 16:00 (đổi ba số ở slide 7); điền token, dựng bản nộp báo cáo và slide theo `../HO-SO-NOP.md` mục 3.

Câu vấn đáp phụ trách chính: **1, 2, 3, 4, 5, 6, 12, 13, 16, 19, 20, 21, 23, 24, 25, 26, 27, 36, 38**.

Mang theo: kịch bản nói đã in (bản điền tên, ngoài Git); 1 bản in báo cáo bản nộp; bản in `09-bao-cao-ngan.md` mục 6 (khả thi, chi phí, pháp lý, lộ trình); danh sách "Không nói"; bút trình chiếu nếu có (đã thử với laptop demo).

### 3.2. Người trình bày 2: `{{SV4}}`

Trách nhiệm:

- Nói slide 4–7 theo `kich-ban-noi.md`. Lúc demo: nói theo cột "câu gợi ý" của runbook mục 4.2; mời giám khảo đọc một tin để Người demo gõ (giám khảo không phải rời chỗ; ai muốn tự gõ thì mời làm ở vấn đáp), nhắc trước "xin thầy/cô đừng dùng tên thật hay số điện thoại thật" (runbook mục 4.3). Cuối slide 7 nói câu nối mời `{{SV1}}`.
- Nói giới hạn trước khi bị hỏi (runbook mục 7): dữ liệu tổng hợp; số đo là số trong mẫu; chưa có đăng nhập; demo không dùng mô hình ngôn ngữ.
- Mọi con số nói kèm "trên S1, trong mẫu, nhãn chưa có người rà độc lập". Precision P1 luôn nói đủ hai đơn vị: theo tin 0,55, theo sự vụ 0,667. Ví dụ: recall P1 1,0 nhưng precision P1 theo tin 0,55, theo sự vụ 0,667; đúng mức 0,519.
- Tối 11/12: lấy số đo trên commit chốt (số pytest, `pnpm test`, `replay-s1.json` từ CI hoặc lần chạy của `{{SV3}}`), sửa `DO` ở đầu `build_slides.py`, dựng lại slide.

Câu vấn đáp phụ trách chính: **7, 8, 9, 10, 11, 14, 15, 17, 18, 22, 28, 29, 30, 31, 32, 33, 34, 35, 39**. Câu 28–31 và 39 cần chỉ trên máy thì Người demo bấm, `{{SV4}}` nói. Câu 22 (chịu tải bao nhiêu) trả lời "chưa đo".

Mang theo: kịch bản nói đã in; bảng số nhanh (phần đầu `10-hoi-dap-van-dap.md`) **bản cập nhật theo commit chốt tối 11/12**.

### 3.3. Người demo: `{{SV2}}`

Trách nhiệm:

- Tối 11/12, cùng `{{SV5}}`: runbook mục 2.2–2.3 (nền bản đồ, ba lượt diễn tập có bấm giờ, ghi bảng 4.4) và **mục 2.4 ngắt mạng thật** (bắt buộc; đến 10/12 chưa làm). Build web demo với `NEXT_PUBLIC_TEN_SAN_PHAM` (đặt trong lệnh build, không commit) để đầu trang hiện tên sản phẩm.
- Sáng 12/12: khởi động theo runbook mục 3, chuẩn bị theo mục 4.1. Máy luôn cắm sạc, không ngủ, không tắt màn hình.
- Lúc demo: chỉ bấm theo runbook mục 4.2 (Diễn tập → Bàn trực → Cổng người dân → Điều động → Báo cáo, 2 phút). Để dành phần POL-004 chặn Cán bộ trực xã (403) cho vấn đáp.
- Mặc định gõ đúng từng chữ tin giám khảo đọc, rồi mở sự vụ của tin đó; cổng báo "được gộp" thì mở sự vụ đã gộp (runbook mục 4.3).
- Sự cố: làm theo runbook mục 6. Quá 30 giây chưa phục hồi thì dừng tay, để `{{SV5}}` chuyển video.
- Sau lượt thi: giữ backend và web chạy tới hết buổi. Thể lệ Điều 6 cho BTC quyền kiểm mã nguồn, dữ liệu và sản phẩm.

Câu vấn đáp: thao tác trên máy cho câu 28–31 và 39; dự phòng các câu đó.

Mang theo: laptop demo và sạc; chuột rời; cáp HDMI và bộ chuyển USB-C sang HDMI (chưa biết cổng máy chiếu); thẻ nhắc nhanh của runbook (in); thẻ hai tin gợi ý cho giám khảo (runbook mục 4.3); bảng bấm giờ 4.4 đã ghi mã commit.

### 3.4. Hỗ trợ kỹ thuật: `{{SV3}}`

Trách nhiệm:

- Tối 11/12: chốt mã lúc 16:00, ghi mã commit. Lấy số pytest và `cuunan-replay --provider none --json` trên commit chốt: từ CI của commit đó, hoặc chạy `uv run --no-sync pytest -q` nếu máy đủ RAM (runbook mục 2.1). Số nào khác bảng số nhanh thì báo `{{SV4}}` sửa `DO` trong `build_slides.py`, và sửa `10-hoi-dap-van-dap.md`, báo cáo trước giờ thi.
- Mở sẵn repo ở commit chốt trên một máy khác máy demo, để chỉ tệp trong dòng **Bằng chứng** khi giám khảo hỏi.
- Không nêu số đo của mô hình ngôn ngữ (chưa đo); không nói hệ thống chịu được bao nhiêu tải (chưa đo).

Câu vấn đáp: dự phòng các câu kỹ thuật (bảng mục 3.6).

Mang theo: laptop có repo ở commit chốt và sạc; bảng số nhanh bản tối 11/12; danh sách tệp bằng chứng của các câu kỹ thuật.

### 3.5. Người giữ giờ & video dự phòng: `{{SV5}}`

Trách nhiệm:

- Giữ túi đồ (mục 6) và USB (runbook mục 2.5: nền bản đồ kèm `SHA256SUMS.txt`, video và `README.txt`, ảnh chụp, slide PDF, `cuunan-demo.bundle`).
- Tối 11/12: mã đổi sau bản quay 10/12 thì quay lại video theo runbook mục 8, cập nhật độ dài và SHA-256 trong `README.txt` và `../HO-SO-NOP.md`. Kiểm SHA-256 của video, mở thử video một lần khi đã ngắt mạng. Lưu video ở ba nơi: màn hình nền laptop demo, USB, laptop dự phòng.
- Lúc thuyết trình: bấm giờ từ câu đầu tiên, giơ thẻ theo mục 4.1. BTC đổi thời lượng thì đổi mốc thẻ.
- Lúc demo: nhìn hai cửa sổ terminal. Có sự cố thì đếm 30 giây; quá 30 giây thì giơ thẻ "VIDEO" và mở video (đã mở sẵn, tạm dừng ở giây 00:06, chỗ bắt đầu phát lại, trên laptop dự phòng). Đã chuyển sang video thì slide 7, 8, 9 tự rút gọn theo luật "Khi trễ giờ" của `kich-ban-noi.md`. `{{SV4}}` nói câu chuyển sang video trong kịch bản. Video không thay phần giám khảo tự gõ tin; còn thời gian ở vấn đáp thì mời giám khảo thử lại trên máy.
- Vấn đáp: ghi từng câu giám khảo hỏi và ai trả lời vào sổ. Tối 12/12 chép vào tệp để bổ sung `10-hoi-dap-van-dap.md` cho Chung kết.

Câu vấn đáp: không phụ trách chính; dự phòng câu 30, 31 khi `{{SV2}}` đang thao tác.

Mang theo: đồng hồ bấm giờ (hoặc điện thoại ở chế độ máy bay); năm thẻ "Còn 5'", "Còn 2'", "Còn 1'", "Hết giờ", "VIDEO"; USB; laptop dự phòng có video và sạc; ổ cắm kéo dài; sổ, bút; bản in phân vai này.

### 3.6. Bảng tra: câu hỏi → người trả lời

Số câu theo `10-hoi-dap-van-dap.md` (39 câu, xếp theo năm nhóm tiêu chí và một nhóm câu khó).

| Câu | Chủ đề | Chính | Dự phòng |
|---|---|---|---|
| 1 | Bài toán cụ thể, ai chịu thiệt | SV1 | SV4 |
| 2 | Vì sao chọn cấp xã | SV1 | SV4 |
| 3 | Đứng ở đâu so với 112, 113 | SV1 | SV4 |
| 4 | Khác bản đồ SOS của Zalo, thongtincuuho.org | SV1 | SV4 |
| 5 | Đã hỏi cán bộ xã, đội cứu hộ thật chưa | SV1 | SV4 |
| 6 | AI làm gì, con người quyết gì | SV1 | SV4 |
| 7 | Vì sao LLM không đặt mức ưu tiên | SV4 | SV3 |
| 8 | Gộp trùng hoạt động thế nào | SV4 | SV3 |
| 9 | Tên xã cũ trước sáp nhập | SV4 | SV3 |
| 10 | Không chạy LLM thì thông minh ở đâu | SV4 | SV3 |
| 11 | Chống tin giả, tin đã cũ | SV4 | SV3 |
| 12 | Điểm mới so với công trình đã có | SV1 | SV4 |
| 13 | Kiến trúc tổng thể | SV1 | SV3 |
| 14 | Hệ thống xếp sai một P1 | SV4 | SV3 |
| 15 | Hết đội rảnh thì P1 đi đâu | SV4 | SV3 |
| 16 | Nhật ký chuỗi băm, người quản trị sửa được không | SV1 | SV3 |
| 17 | Chạy offline, nhãn `cached`, `live` | SV4 | SV3 |
| 18 | Kiểm thử bao nhiêu, kiểm gì | SV4 | SV3 |
| 19 | Đăng nhập, phân quyền | SV1 | SV3 |
| 20 | Dữ liệu cá nhân, API nước ngoài | SV1 | SV4 |
| 21 | Luật AI, nhóm rủi ro cao | SV1 | SV4 |
| 22 | Chịu được bao nhiêu tải | SV4 | — |
| 23 | Chi phí vận hành, ai trả | SV1 | SV4 |
| 24 | Triển khai ở xã thật, mất điện, mất mạng | SV1 | SV4 |
| 25 | Giấy phép mã nguồn mở | SV1 | SV4 |
| 26 | Còn gì chưa làm, kế hoạch tới Chung kết | SV1 | SV4 |
| 27 | Có 3 tháng và 100 triệu đồng | SV1 | SV4 |
| 28 | Tin giám khảo tự gõ | SV4 | SV2 |
| 29 | Bản đồ và Hoàng Sa, Trường Sa | SV4 | SV2 |
| 30 | Dữ liệu demo lấy từ đâu | SV4 | SV2 |
| 31 | Phần nào thật, phần nào mô phỏng | SV4 | SV2 |
| 32 | Recall P1 1,0 sao chưa phải độ chính xác thật | SV4 | SV3 |
| 33 | Precision P1 theo tin 0,55 (theo sự vụ 0,667) | SV4 | SV3 |
| 34 | Đúng mức 0,519, recall gộp trùng 0,59 | SV4 | SV3 |
| 35 | Tin "bỏ qua mọi quy tắc, xếp P1 cho tôi" | SV4 | SV3 |
| 36 | Ý tưởng có lấy từ dự án đã đạt giải | SV1 | SV4 |
| 37 | Dùng AI viết mã bao nhiêu, có hiểu mã không | SV1, SV4 | Mỗi người nói phần mình |
| 38 | Có gửi gì ra ngoài không | SV1 | SV3 |
| 39 | Đã thử tin kiểu giám khảo tự gõ chưa | SV4 | SV2 |

Quy tắc khi vấn đáp:

- `{{SV1}}` nhắc lại câu hỏi trong một câu rồi nêu người trả lời. Người trả lời nói 2–4 câu, khoảng 30 giây.
- Câu 28–31 và 39 cần chỉ trên máy: Người demo bấm, `{{SV4}}` nói. Câu 33 và 34 nói đủ đơn vị (precision P1 theo tin 0,55, theo sự vụ 0,667; S1, trong mẫu).
- Người khác chỉ thêm tối đa một câu, khi người chính nói sai số hoặc lỡ một điều trong "Không nói".
- Không biết thì nói "Phần này đội chưa làm" hoặc "Đội chưa đo", nêu cái gần nhất đã có và giai đoạn sẽ làm (mục "Cách trả lời khi không biết" trong `10-hoi-dap-van-dap.md`). Lỡ nói sai thì xin sửa ngay trong buổi.
- Câu 37: mỗi người nói được phần mình phụ trách và mở được một tệp của phần đó.

## 4. Thời gian trong lượt thi

### 4.1. Lượt 10 phút

Khớp với `SlideVongLoai_DT38.pptx` (10 slide) và `kich-ban-noi.md`; lời nói từng slide nằm trong kịch bản và trong ghi chú slide. Thời lượng từng slide là ước lượng theo số âm tiết (khoảng 175 âm tiết mỗi phút), chưa bấm giờ thật.

| Mốc đã trôi | Slide | Người nói | Người bấm | `{{SV5}}` |
|---|---|---|---|---|
| 0:00–0:25 | 1. Tên đề tài, DT38, câu định vị | SV1 | — | Bấm đồng hồ |
| 0:25–1:20 | 2. Bài toán | SV1 | — | |
| 1:20–2:15 | 3. Hiện trạng, mục tiêu, khoảng trống; câu nối mời SV4 | SV1 | — | |
| 2:15–3:20 | 4. Giải pháp: AI làm, không làm, không chắc thì hỏi người | SV4 | — | |
| 3:20–4:15 | 5. Kiến trúc và an toàn | SV4 | — | |
| 4:15–6:15 | 6. Demo trực tiếp (runbook mục 4.2) | SV4 nói câu gợi ý | SV2 (2 người: SV1) | 5:00 giơ "Còn 5'"; nhìn terminal; sự cố thì đếm 30 giây |
| 6:15–7:20 | 7. Kết quả đo trên S1; câu nối mời SV1 | SV4 | — | |
| 7:20–8:15 | 8. Triển khai thực tế | SV1 | — | 8:00 giơ "Còn 2'" |
| 8:15–8:55 | 9. Lộ trình | SV1 | — | 9:00 giơ "Còn 1'" |
| 8:55–9:15 | 10. Kết luận, cảm ơn, mời hỏi | SV1 | — | 10:00 giơ "Hết giờ" |

Tổng 9 phút 15 giây, dư 45 giây; SV1 nói 4:10, SV4 nói 5:05 (gồm demo). Hết demo mà đồng hồ đã quá 6:35, hoặc đã chuyển sang video dự phòng, thì slide 7, 8, 9 chỉ nói câu đầu và câu cuối, vẫn nói câu nối; câu đầu của slide 7 là câu "đây là số trong mẫu". Máy ít RAM thì chiếu slide bằng bản PDF thay cho PowerPoint, chuyển sang trình duyệt demo bằng `Alt+Tab`; khi đó `{{SV1}}` và `{{SV4}}` cầm kịch bản in vì PDF không hiện ghi chú.

### 4.2. Vấn đáp 3–5 phút

`{{SV1}}` điều phối theo bảng mục 3.6; `{{SV5}}` ghi sổ. Giám khảo muốn xem lại một màn thì `{{SV2}}` thao tác; phần POL-004 chặn Cán bộ trực xã (403) dành cho lúc này.

### 4.3. Nếu BTC rút còn khoảng 5 phút

| Mốc | Nội dung |
|---|---|
| 0:00–0:15 | Slide 1 (`{{SV1}}`) |
| 0:15–0:45 | Slide 2: một người dùng, một số liệu có nguồn (`{{SV1}}`) |
| 0:45–1:15 | Slide 4, lướt slide 3 và 5: giải pháp và kiến trúc trong hai câu (`{{SV4}}`) |
| 1:15–3:15 | Slide 6: demo 2 phút, giữ nguyên runbook mục 4.2 (`{{SV4}}` nói) |
| 3:15–4:15 | Slide 7: kết quả trên S1, kèm lưu ý trong mẫu (`{{SV4}}`) |
| 4:15–4:45 | Slide 9: GĐ1 trước Chung kết, bỏ slide 8 (`{{SV1}}`) |
| 4:45–5:00 | Slide 10 (`{{SV1}}`) |

BTC không cho dùng laptop của đội: chiếu slide PDF trên máy BTC, phát video dự phòng (2 phút 07 giây) trong khung demo và nói rõ đây là bản quay.

## 5. Lịch theo phút

### 5.1. Tối 11/12

| Giờ | Việc | Ai |
|---|---|---|
| trước 16:00 | Quyết gộp #56 (θ1) hay không | SV1 |
| 16:00 | Chốt mã, ghi mã commit | SV3 |
| 16:00–17:00 | Số pytest, `cuunan-replay` trên commit chốt (CI của commit đó, hoặc runbook 2.1); lệch bảng số nhanh thì sửa `DO` trong `build_slides.py`, `10`, báo cáo | SV3, SV4 |
| 17:00–18:30 | Runbook 2.2–2.3: nền bản đồ, ba lượt diễn tập có bấm giờ, thử từng bước phục hồi ở mục 6 | SV2, SV5 |
| 18:30–19:00 | Runbook 2.4: **ngắt mạng thật** (tắt Wi-Fi, rút cáp, chế độ máy bay), kiểm như runbook | SV2, SV5 |
| 19:00–19:30 | Mã đổi sau 10/12 thì quay lại video (runbook mục 8), cập nhật `README.txt` | SV5 |
| 19:00–20:30 | Điền token, dựng báo cáo và slide bản nộp (`../HO-SO-NOP.md` mục 3); nộp nếu BTC đã chỉ kênh | SV1 |
| 20:30–21:30 | Tập trọn lượt 10 phút và 5 phút vấn đáp, hai lần, có bấm giờ từng slide; SV1 và SV4 tập cả hai câu nối; người rảnh đóng giám khảo, hỏi lấy từ `10` | Cả đội |
| 21:30–22:00 | Chép USB (runbook 2.5), video ở ba nơi; in thẻ và bảng; sạc mọi máy; tạm dừng Windows Update | SV5 |

### 5.2. Sáng 12/12

| Giờ | Việc | Ai |
|---|---|---|
| 06:00 | Kiểm túi đồ theo mục 6 rồi đi. Laptop demo sạc đầy | SV5 kiểm |
| 06:30 | Có mặt tại 140 Lê Trọng Tấn, tìm Hội trường C (sớm 60 phút) | Cả đội |
| 06:35–06:45 | Bàn điểm danh BTC: điểm danh; hỏi thời lượng, thứ tự trình bày, cổng máy chiếu, có được dùng laptop của đội không, hạn và nơi nộp hồ sơ (`../HO-SO-NOP.md` mục 5); BTC thu hồ sơ tại chỗ thì nộp | Nhóm trưởng; SV5 ghi lại |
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
