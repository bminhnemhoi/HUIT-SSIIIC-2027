# Slide và kịch bản nói Vòng Loại 12/12/2026 (bản nháp)

> Bản nháp do trợ lý AI soạn cho Luân và Minh (#43, #40: "thuyết trình, cùng Minh"). Hai bạn sửa, chia lại phần nói,
> rồi dựng slide thật (PowerPoint hay Google Slides) theo nội dung dưới đây.
>
> - Khung 9 slide, tổng khoảng 9 phút, theo `03-goi-y-chuan-bi.md` mục 4.
> - Lời demo ở slide 6 lấy nguyên từ `08-runbook-demo.md` mục 4.2.
> - Số liệu lấy từ báo cáo ngắn và bộ hỏi đáp ở #48, và các số Luân đã kiểm (bình luận trên #48).
> - Không nêu số nào chưa đo. Chỉ tiêu ghi `[Mục tiêu]`, nguồn thứ cấp ghi `[S]`.
> - Lần 2 (11/12, 13:50): trợ lý AI phản biện theo góc nhìn giám khảo rồi sửa theo yêu cầu của Luân. Mục ngay dưới ghi
>   những gì đã sửa và những rủi ro còn mở.

## Phản biện lần 2: đã sửa và còn mở

Đã sửa trong bản này:

- **Slide 5:** giám khảo sẽ hỏi "AI ở đâu, khi demo chỉ chạy bộ quy tắc?". Slide nay nói rõ lớp đọc tin có hai tầng: bộ
  quy tắc luôn chạy, và mô hình ngôn ngữ chạy cục bộ qua Ollama. Đầu ra của mô hình phải qua schema mới được ghi. Gộp trùng
  và điểm U chuyển sang dòng "quy tắc minh bạch", không gọi là AI.
- **Slide 5:** số 63,9% của JMIR có chú thích nguồn `[S]` ngay trên slide, không chỉ nằm trong lời nói.
- **Slide 7:**
  - thêm dòng ghi commit đo, theo góp ý của Tiến ở #55;
  - ghi rõ mẫu số của "xã mới đúng" (tin có nhãn xã) và thêm tỉ lệ tin giải được mã xã;
  - ETA ghi là ước lượng (đường chim bay × 1,4), đúng giới hạn ở runbook mục 7.
- **Bảng "phải điền":** số S1 đã đo lại trên `feat` `1914888` (11/12, 13:30), giống hệt d2cbf13; cập nhật số ca kiểm thử;
  thêm các việc còn thiếu (video dự phòng, bấm giờ demo, kết quả F07, POL mới nếu #67 gộp).

Còn mở (đã đưa vào bảng "phải điền"):

- **Thời gian:** tổng 9:10, sát trần 10 phút. Hiếu Nguyễn chạy thử một lượt đầy đủ mất khoảng 215 giây, mà slide 6 chỉ có
  2:00. Phải bấm giờ 5 nhịp demo thật trong buổi diễn tập. Nếu demo quá giờ, Minh rút slide 8 còn 0:40: bỏ đoạn chi
  phí trong lời nói, giữ trên slide.
- **Video dự phòng:** slide 6 nhắc `demo-du-phong-12-12.webm`, nhưng repo chưa có tệp này.
- **Số đo trên S1 là số trong mẫu**, trên dữ liệu đội tự dựng và đã dùng để chỉnh quy tắc. Slide 7 đã nói thẳng điều
  này; giữ nguyên câu đó khi rút gọn.

## Trước khi chiếu: phải điền hoặc chốt

| Việc | Ai | Ghi chú |
|---|---|---|
| Tên đội, tên đề tài, GVHD trên slide 1 và 9 | Minh | Tên sản phẩm chưa chốt: giữ `[Tên dự án]` cho tới khi đội chọn. Không dùng tên hay phụ đề trùng với dự án khác (AGENTS.md mục 2) |
| Số S1 ở slide 5, 7 | Luân | Đã đo lại trên `feat` `1914888` (11/12, 13:30): giống hệt d2cbf13. #81 (F20) không đổi số. **Nếu gộp #56 (θ1)** thì đổi 3 số: chuyển người 0,143 → 0,169; đúng mức 0,519 → 0,494; nhật ký 568 → 570 dòng; slide 5 thêm "điểm U cao mà không khớp luật tính mạng" vào dòng "Không chắc thì hỏi người". Chạy lại `cuunan-replay --json` trên commit chốt 16:00 và ghi commit vào slide 7 |
| Kết quả rút mạng ở slide 7 | Luân, Hiếu Nguyễn | Điền sau buổi diễn tập 13:00–16:00 ngày 11/12 (runbook mục 2.4). Chưa thử thì nói "chưa thử rút mạng thật" |
| Số ca kiểm thử ở slide 7 | Luân | Đếm lại trên commit chốt. Trên `1914888`: 1.129 ca pytest backend (đếm 11/12, 13:30). Hiếu Nguyễn báo trên laptop demo (#42): 1.126 qua, 3 xfail |
| Video dự phòng `demo-du-phong-12-12.webm` (slide 6) | Luân, Hiếu Nguyễn | Repo chưa có tệp. Quay trong buổi diễn tập, để sẵn trên laptop demo và một USB |
| Bấm giờ 5 nhịp demo (slide 6) | Luân, Hiếu Nguyễn | Slide 6 có 2:00. Lượt chạy thử đầy đủ của Hiếu mất khoảng 215 giây, nên phải đo riêng 5 nhịp trên sân khấu |
| Kết quả F07 T019, T020 trên laptop demo | Luân, Hiếu Nguyễn | Đạt thì slide 5 nói được "kết quả mô hình đã chạy trước, nhãn `cached`" (bộ đệm 77/77 bằng qwen3:1.7b, #62). Chưa đạt thì chỉ nói bộ quy tắc |
| Danh sách POL ở slide 4 | Minh | Trên `feat` hiện có POL-001…006 và POL-011. Nếu #67 gộp trước 16:00 thì thêm POL-008, POL-009 |
| Ba chỗ `[S]` của #48 | Minh | Slide 8 đã viết theo cách an toàn, không nhắc NĐ 53/2022 |
| Người thao tác demo, người trực máy | Cả đội | Runbook mục 1 |

## Đề xuất chia phần nói

| Phần | Slide | Người nói (đề xuất) | Thời lượng |
|---|---|---|---|
| Mở đầu, vấn đề, giải pháp, kiến trúc | 1–4 | Minh (trưởng nhóm, backend, pháp lý) | 3:20 |
| Phần AI, demo, kết quả | 5–7 | Luân (AI/NLP, đánh giá, kiểm thử) | 4:30 |
| Khả thi, lộ trình, kết | 8–9 | Minh | 1:20 |
| **Tổng** | | | **khoảng 9:10** |

Chuyển người nói ở cuối slide 4 và cuối slide 7, bằng một câu nối đã ghi sẵn trong kịch bản.

Tổng 9:10 sát trần 10 phút. Nếu demo ở slide 6 quá 2:00, Minh rút slide 8 còn 0:40: bỏ đoạn chi phí trong lời nói, giữ
trên slide.

---

## Slide 1. Mở đầu (0:20, Minh)

**Trên slide**
- [Tên dự án]: trợ lý điều phối yêu cầu cứu nạn cấp xã
- Đội [Tên đội] · GVHD [GVHD]
- Câu định vị: *AI đề xuất, người chỉ huy quyết định, hệ thống ghi lại mọi quyết định.*

**Lời nói**
> Kính chào thầy cô. Đội [Tên đội] xin trình bày [Tên dự án]: trợ lý giúp Ban Chỉ huy Phòng thủ dân sự cấp xã xử lý
> tin kêu cứu trong lũ. Một câu tóm tắt: AI đề xuất, người chỉ huy quyết định, và hệ thống ghi lại mọi quyết định.

## Slide 2. Vấn đề (1:00, Minh)

**Trên slide**
- 2025: 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [Tiền Phong, 1/4/2026]
- Lũ Đông Đắk Lắk 11/2025: hàng trăm lời cầu cứu dưới một fanpage; có người ngồi trên mái 16 tiếng [24h/PLO, 20/11/2025]
- Bàn trực xã đọc từng bình luận, gọi từng số; một hộ bị báo nhiều lần [VnExpress, 21/11/2025]
- Bão Harvey 2017: 1.667 tin xin cứu có địa chỉ chỉ còn 824 sau khi bỏ trùng và địa chỉ sai [Zou và cs.]

**Hình gợi ý:** ảnh chụp màn hình một bài đăng có nhiều bình luận cầu cứu, đã che số và tên (nếu không có ảnh được
phép dùng thì chỉ để chữ).

**Lời nói**
> Năm 2025 thiên tai làm 484 người chết và mất tích. Chỗ tắc mà đội nhắm tới nằm ở khâu xử lý tin. Trong lũ phía đông
> Đắk Lắk tháng 11/2025, hàng trăm người để lại số điện thoại dưới fanpage Công an tỉnh, có người chờ trên mái nhà
> 16 tiếng. Ở cấp xã, cán bộ phải đọc từng bình luận, gọi từng số. Người thân ở xa báo hộ nên một nhà bị báo nhiều
> lần, còn tin cũ, tin đã an toàn vẫn nằm lẫn. Ở Mỹ, trong bão Harvey, khoảng một nửa số tin xin cứu có địa chỉ là trùng
> hoặc sai. Người dùng của đội là Ban Chỉ huy Phòng thủ dân sự cấp xã, do Chủ tịch UBND xã làm trưởng ban, và cán bộ
> trực không chuyên trách.

## Slide 3. Giải pháp và luồng sử dụng (1:00, Minh)

**Trên slide:** luồng 5 bước, mỗi bước một biểu tượng
1. **Gom tin** từ web, Zalo, SMS, tổng đài (GĐ0 demo: cổng web và trình phát lại)
2. **Hiểu tin**: trích xuất loại nguy hiểm, nhóm dễ tổn thương, số người, vị trí; đổi tên xã cũ sang xã mới
3. **Gộp trùng, kiểm chứng**: nhiều người báo một hộ thành một sự vụ
4. **Xếp mức có lý do**: P1 do luật tính mạng; bất định thì chuyển người trực
5. **Đề xuất điều động**: bộ giải phân đội, **người chỉ huy duyệt từng lệnh**

**Lời nói**
> [Tên dự án] làm năm việc. Gom tin từ mọi kênh về một bàn trực. Hiểu tin, kể cả tin không dấu hay dùng tên xã cũ trước
> sáp nhập. Gộp các tin báo cùng một hộ thành một sự vụ. Xếp mức ưu tiên có lý do kèm theo. Cuối cùng đề xuất đội nào
> đi đâu. Hai chỗ máy luôn phải dừng chờ người: bàn trực duyệt mức ưu tiên, và người chỉ huy duyệt từng lệnh điều
> động. Hệ thống bổ sung cho 112 và 113, không thay thế.

## Slide 4. Kiến trúc (1:00, Minh)

**Trên slide:** sơ đồ khối từ báo cáo ngắn mục 3 (vẽ lại cho gọn), nhấn ba điểm:
- Supervisor **tất định**: máy trạng thái 16 trạng thái + LangGraph, có 2 điểm `interrupt()` chờ người
- **Policy-as-code** POL-001…006, POL-011: chỉ con người được hạ P1; chỉ người chỉ huy được giao nhiệm vụ và xuất CAP
- **Nhật ký chỉ ghi thêm, nối chuỗi băm SHA-256**; chạy **OFFLINE** trên một laptop (FastAPI, Next.js, MapLibre, bản đồ cục bộ)

**Lời nói**
> Về kiến trúc, đội không để mô hình ngôn ngữ điều khiển luồng. Luồng đi qua một máy trạng thái tất định, có hai điểm
> dừng chờ người. Mọi hành động ra bên ngoài phải qua luật viết bằng mã: chỉ con người được hạ một ca P1, chỉ người
> chỉ huy được giao nhiệm vụ. Mọi quyết định, của máy hay của người, vào một nhật ký chỉ ghi thêm, nối chuỗi băm; sửa
> một dòng là chuỗi báo gãy. Toàn bộ chạy được không cần mạng, vì lúc lũ mạng thường mất trước tiên.
>
> *(Nối sang Luân)* Phần "thông minh" của hệ thống và demo, xin mời bạn Luân.

## Slide 5. Phần AI: làm gì, không làm gì, đo được gì (1:30, Luân)

**Trên slide**
- **AI làm: đọc tin.** Tin tiếng Việt tự do (không dấu, viết tắt, tên xã cũ) thành dữ liệu có cấu trúc. Hai tầng: bộ quy
  tắc luôn chạy, kể cả khi mất mạng; mô hình ngôn ngữ chạy ngay trên máy (Ollama). Đầu ra của mô hình phải qua schema
  Pydantic và kiểm ngữ nghĩa mới được ghi
- **Quy tắc minh bạch, không phải hộp đen:** gộp trùng theo khóa hộ, khoảng cách, thời gian, văn bản; điểm khẩn cấp U
  theo 6 tiêu chí công khai
- **AI không làm:** không tự quyết mức P1, không tự phân đội. P1 do 7 luật tính mạng; phân đội do bộ giải VROOM
- **Không chắc thì hỏi người:** tin mâu thuẫn, tin chỉ là chia sẻ lại, độ tin cậy thấp đều chuyển người trực
- Mỗi kết quả có nhãn nguồn `rules` / `cached` / `live`; demo hôm nay dùng bộ quy tắc
- *Chú thích nhỏ cuối slide:* `[S]` Nghiên cứu đăng trên JMIR năm 2024: mô hình ngôn ngữ phân loại theo chuẩn START đúng
  63,9%

**Hình:** `hinh/06-su-vu-p1-luat-tinh-mang-nhan-rules.png` (#48): sự vụ P1, các luật đã khớp, nhãn `rules`.
Ảnh này hiện "Đã chờ 34 g 54 ph" và nhãn "P1 quá hạn chưa có đội", vì được chụp trước bước điều động và giờ chờ tính
theo giờ kịch bản. Chú thích trên slide đã nói rõ điều đó. Nếu kịp, chụp lại ảnh trong buổi diễn tập, ngay sau khi duyệt
điều động.

**Lời nói**
> Phần AI của đội đặt ở chỗ con người chậm nhất: đọc và gom tin. Hệ thống đọc tin tiếng Việt tự do, kể cả không dấu,
> viết tắt hay dùng tên xã trước sáp nhập, thành các trường có kiểu, rồi gộp các tin cùng một hộ. Lớp đọc tin có hai
> tầng: bộ quy tắc luôn chạy, kể cả khi mất mạng; và mô hình ngôn ngữ chạy ngay trên máy. Mô hình trả gì cũng phải qua
> schema mới được ghi. Gộp trùng và điểm khẩn cấp là quy tắc công khai, ai cũng kiểm lại được.
>
> Ngược lại, đội cố ý không để AI quyết mức ưu tiên. Nghiên cứu trên JMIR năm 2024 cho thấy mô hình ngôn ngữ phân loại
> theo chuẩn START chỉ đúng 63,9%. Vì vậy một ca là P1 khi khớp một trong bảy luật tính mạng, như người nằm liệt không tự
> di chuyển khi nước đang lên, hay trẻ sơ sinh trong nhà ngập. Trong cùng mức, sự vụ xếp theo điểm U sáu tiêu chí. Phân đội do bộ
> giải tối ưu làm, P1 luôn được xét trước.
>
> Khi máy không chắc, ví dụ tin vừa báo đã an toàn vừa báo còn người kẹt, hay tin chỉ là chia sẻ lại, máy không tự
> quyết mà chuyển cho người trực. Mỗi kết quả đều ghi nguồn: hôm nay là bộ quy tắc, nhãn `rules`, để chắc chắn demo
> chạy được không cần mạng.

## Slide 6. Demo trực tiếp (2:00, Luân nói, [người thao tác] bấm)

**Trên slide:** chỉ một dòng "Demo trực tiếp: OFFLINE, dữ liệu tổng hợp" và mã QR/địa chỉ cổng người dân nếu dùng
điện thoại (runbook mục 5). Quá 30 giây chưa phục hồi thì chiếu `demo-du-phong-12-12.webm`.

**Lời nói:** theo đúng bảng bấm giờ ở `08-runbook-demo.md` mục 4.2 (5 nhịp: phát S1 → mở một P1 → giám khảo gõ tin →
đề xuất và duyệt điều động → kiểm tra chuỗi băm). Câu mở đầu:
> Đây là 77 tin kêu cứu **tổng hợp**, dựng theo diễn biến lũ Đông Đắk Lắk 19–21/11/2025. Không có dữ liệu của người
> thật. Xin thầy cô đừng nhập tên hay số điện thoại thật khi gõ thử.

## Slide 7. Kết quả đo và trước/sau (1:00, Luân)

**Trên slide:** bảng số trên S1 (chỉ bộ quy tắc, OFFLINE), dòng chú thích to: *số trong mẫu, S1 do đội tự dựng, nhãn
chưa có người rà độc lập; không phải độ chính xác thực địa.*

| Chỉ số trên S1 | Kết quả |
|---|---|
| 77 tin thành sự vụ (sự vụ đúng: 52) | 59 |
| Recall P1 theo sự vụ (không sót P1) | 1,0 |
| Precision P1 theo sự vụ (thà dư còn hơn sót) | 0,667 |
| Gộp trùng theo cặp: precision / recall | 0,958 / 0,59 |
| Xã mới đúng (trên các tin có nhãn xã) | 0,955 |
| Tin giải được mã xã | 0,87 |
| Tin chuyển người trực | 0,143 |
| Nhật ký quyết định | 568 dòng, chuỗi hợp lệ |

Dòng nhỏ dưới bảng: *đo trên commit `[điền commit chốt]`, lệnh `cuunan-replay --json`, chỉ bộ quy tắc, 77 tin tổng hợp,
nhãn chưa rà độc lập.*

Cột "trước/sau" (định tính, không có số thời gian vì chưa đo):

| Trước | Với [Tên dự án] |
|---|---|
| Đọc từng bình luận, gọi từng số | Một hàng đợi, P1 lên đầu, mỗi mức có lý do |
| Một hộ bị báo nhiều lần | Gộp thành một sự vụ, giữ liên kết tới mọi tin gốc |
| Phân đội theo trí nhớ | Phương án đề xuất có ETA ước lượng (đường chim bay × 1,4), chỉ huy duyệt từng lệnh |
| Không ai biết ai đã quyết gì | Nhật ký chuỗi băm, kiểm được |

Kiểm thử: [số] ca pytest backend chạy dưới bộ chặn mạng, ruff và pyright 0 lỗi; rút mạng thật: [điền sau 16:00 11/12].

**Lời nói**
> Trên kịch bản S1, hệ thống không bỏ sót sự vụ P1 nào: recall 1,0. Đổi lại nó báo dư: 2 trong 3 sự vụ được xếp P1 là
> đúng P1. Đó là lựa chọn có chủ ý, vì sót một người là lỗi không sửa được. Gộp trùng chọn an toàn: ít gộp nhầm, độ
> chính xác 0,958, nhưng còn sót khá nhiều cặp, recall 0,59; đây là việc ưu tiên tiếp theo. Khoảng 14% số tin máy
> không tự quyết mà chuyển người trực.
>
> Xin nói rõ: đây là số trên dữ liệu đội tự dựng và đã dùng để chỉnh quy tắc, nên chỉ chứng minh đường ống chạy đầu
> cuối. Đánh giá thật cần kịch bản giữ riêng có hai người gán nhãn, là việc của vòng tiếp theo.
>
> *(Nối sang Minh)* Còn triển khai thế nào, chi phí bao nhiêu, xin mời bạn Minh.

## Slide 8. Khả thi và lộ trình (1:00, Minh)

**Trên slide**
- **Triển khai:** mỗi xã một nút biên (máy mini hoặc laptop, UPS, router 4G), chạy tiếp khi mất mạng; máy chủ tỉnh đặt
  trong nước
- **Chi phí:** khoảng 160 đồng mỗi yêu cầu cho phần AI [Mục tiêu]; khoảng 80–140 triệu đồng một năm thí điểm một tỉnh,
  chưa gồm nhân sự và thiết bị [Mục tiêu]. Đòn bẩy lớn nhất là SMS dự phòng: 650–900 đồng một tin, giá khung thương
  mại [S]
- **Pháp lý:** AI không thay thẩm quyền quyết định (Luật Trí tuệ nhân tạo 134/2025/QH15); xử lý dữ liệu cá nhân để bảo
  vệ tính mạng khi cấp bách (Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15) nhưng phải có quy trình và đánh giá tác động;
  dữ liệu thật lưu trong nước
- **Lộ trình:** GĐ0 Vòng Loại (xong) → GĐ1 Chung kết: kịch bản S2 giữ riêng 300+ tin, hai người gán nhãn → GĐ2 chạy
  bóng ở hai nơi (một phường hay ngập ở TP.HCM, một xã phía đông Đắk Lắk) → GĐ3 mùa lũ 2027, có người duyệt

**Lời nói**
> Mỗi xã cần một máy nhỏ có UPS và router 4G, chạy tiếp được khi mất mạng; dữ liệu thật đặt ở máy chủ trong nước.
> Theo ước tính, phần AI tốn khoảng 160 đồng mỗi yêu cầu, rẻ hơn một tin nhắn SMS. Thiết kế "máy đề xuất, người quyết"
> cũng là để đúng Luật Trí tuệ nhân tạo: AI không thay thẩm quyền của cán bộ. Sau Vòng Loại, đội sẽ đo trên kịch bản
> giữ riêng có hai người gán nhãn. Sau đó chạy bóng song song với bàn trực thật ở hai địa phương trước mùa lũ 2027.
> Mọi con số chi phí hôm nay là ước tính, đội ghi rõ nhãn mục tiêu.

## Slide 9. Kết (0:20, Minh)

**Trên slide:** câu định vị lặp lại; liên kết mã nguồn [Liên kết repo]; "Dữ liệu demo là tổng hợp. Mã do đội viết, có
AI hỗ trợ, đã khai báo theo thể lệ"; Cảm ơn và hỏi đáp.

**Lời nói**
> Tóm lại: AI giúp xã đọc và gom tin nhanh hơn, còn quyết định vẫn thuộc về con người, và mọi quyết định đều kiểm lại
> được. Đội xin cảm ơn và sẵn sàng trả lời câu hỏi.

---

## Vấn đáp: ai trả lời gì

Bộ 38 câu kèm bằng chứng ở `10-hoi-dap-van-dap.md` (#48). Chia người trả lời để không giành lời:

| Nhóm câu hỏi | Người trả lời chính |
|---|---|
| Tính cấp thiết, người dùng, pháp lý, chi phí, liên thông 112/113 | Minh |
| Kiến trúc, policy, nhật ký chuỗi băm, phân quyền | Minh |
| Trích xuất, gộp trùng, xếp mức, số đo trên S1, giới hạn của bộ quy tắc | Luân |
| Demo, chạy offline, kiểm thử, dữ liệu tổng hợp | Luân |
| Bản đồ, giao diện, kênh Zalo/SMS (nếu có mặt) | Hiếu Yuto, Hiếu Nguyễn |

Giới hạn nói trước khi bị hỏi: `08-runbook-demo.md` mục 7 (dữ liệu tổng hợp; số là số trong mẫu; vùng ngập minh họa;
ETA đường chim bay × 1,4; demo không dùng mô hình ngôn ngữ).
