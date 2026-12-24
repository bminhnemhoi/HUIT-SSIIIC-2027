# Định vị người cần cứu: nghiên cứu và cách Kairos đang làm

Bản nháp do Claude soạn ngày 24/12/2026, trưởng nhóm chưa rà. Viết cho người chưa đọc mã. Mã được mô tả là bản `31cc917e`.

Cách đọc các con số:

- Số không có nhãn riêng là số đã đo. Mục 10 ghi từng số lấy từ tệp nào, lệnh nào.
- **Tỉnh phát triển** là 10 tỉnh dùng để chọn quy tắc. **Tỉnh giữ riêng** là các tỉnh còn lại, không dùng để chọn quy tắc.
  Khi hai nhóm khác nhau, hãy tin số của tỉnh giữ riêng. Phần tên xã đã mở nhóm này nhiều lần (mục 8).
- `[Mục tiêu]` là số mong muốn, chưa đo. "Chưa kiểm chứng" là điều chúng tôi chưa mở được nguồn gốc.
- Mọi tin nhắn và số điện thoại trong tài liệu này là tổng hợp.

## 1. Tóm tắt

1. Tin kêu cứu thường chỉ có tên nơi: thôn, xã, huyện. Từ ngày 1/7/2025 cấp huyện không còn và nhiều xã đã gộp, trong khi tên cũ vẫn quen miệng.
   Bài toán đầu tiên vì vậy là **đọc đúng tên**, chưa phải là GPS. Đây là giả định làm việc của đội; chưa có số liệu về tin thật (mục 2).
2. Kairos lấy manh mối tốt nhất có trong tin, theo thứ tự: tọa độ, Plus Code, vị trí máy gửi, tên thôn, tên xã. Vị trí có tọa độ luôn đi
   kèm một bán kính nói thật hệ thống biết tới đâu: từ vài chục mét tới cỡ cả xã.
3. Không chắc thì hỏi, không đoán. Trên địa chỉ thật ở các tỉnh giữ riêng, số lần gắn sai xã mà không báo giảm từ 10,2% xuống 2,4%.
4. Tên thôn đáng hỏi: điểm của thôn cách nhà 424 m, tâm xã cách 1.625 m (trung vị). Thôn chỉ có số ("thôn 2") thì không giúp được.
5. Khi chỉ biết xã mới, tìm theo nơi có nhà gặp nhà sau 6,6 km²; tìm từ tâm xã ra ngoài phải đi 20,4 km² (trung vị). Đây là chỗ bắt đầu,
   không phải vị trí: khoảng 3 trong 10 nhà nằm ngoài vùng được chỉ ra.
6. Phần yếu nhất: chưa dùng được mốc gần nhà ("sau lưng trường học"), câu trả lời nêu tên thôn thường không vào được sự vụ cũ, và chưa có
   số đo nào trên tin kêu cứu thật.

## 2. Bài toán: người gặp nạn viết gì

Một tin điển hình (tổng hợp):

> cuu voi nc len toi noc r, nha o xa hoa thinh tay hoa phu yen, co ba gia 80t voi 2 dua nho

Tin này không dấu, viết tắt, dùng tên huyện và tỉnh không còn nữa, không có thôn, không có tọa độ. Nó đủ để biết phải cứu gấp, nhưng nơi cần
tới là một xã rộng 159 km².

Năm khó khăn chính:

| Khó khăn | Ví dụ | Hậu quả nếu làm ẩu |
|---|---|---|
| Tên cũ | "huyện Tây Hòa, Phú Yên" | Tây Hòa nay là tên một xã khác; đọc vội thì gắn sai xã |
| Tên trùng | "Phú Yên" là tỉnh cũ, cũng là một phường mới | Tin chỉ nêu tỉnh bị đặt vào một phường |
| Xã cũ bị chia | "xã Hòa Trị" nay thuộc hai xã, phường | Chọn đại một nơi thì có thể sai |
| Thiếu dấu, gõ liền | "Cưmgar", "EASUP", "Ban Me Thuot" | Không tìm thấy tên trong danh bạ |
| Người báo ở xa | Con ở thành phố nhắn hộ mẹ ở quê | Lấy vị trí của máy gửi thì đội đi nhầm |

**Có bao nhiêu người ghi địa chỉ đầy đủ?** Chúng tôi không tìm thấy số liệu cho tin kêu cứu tiếng Việt trong phạm vi đã tìm. Số gần nhất chúng tôi có là của
bão Harvey ở Mỹ năm 2017: 1.667 trên 1.865 tin xin cứu (89,48%) có địa chỉ đầy đủ [Zou]. Số này **không nên** đem áp vào Việt Nam, vì hai lẽ:

- Tác giả chỉ lấy các tin có sẵn mã bưu chính, và tự ghi rằng tin thiếu mã bưu chính không được tính. Cách chọn đó đẩy tỉ lệ lên cao.
- Địa chỉ ở Houston có số nhà và tên đường. Nông thôn Việt Nam phần lớn gọi theo thôn, xã (giả định của đội, chưa kiểm chứng).

Cũng trong nghiên cứu đó, 1.667 tin chỉ còn 1.031 địa chỉ khác nhau. Nhiều tin nói về cùng một nhà, nên định vị và gộp trùng phải đi cùng nhau.

Kịch bản S1 của dự án có 77 tin tổng hợp: 21 tin (27,3%) không dấu hoặc teencode, 11 tin (14,3%) thiếu vị trí rõ, không tin nào kèm tọa độ.
Đây là tỉ lệ do đội tự đặt khi soạn, không phải bằng chứng về cách người dân viết. Bản mô tả dự án có dẫn một bài báo về việc người dân Thái Nguyên gửi
tọa độ GPS để xin cứu trong lũ tháng 10/2025 (chưa kiểm chứng trong đợt này), nên không được coi tọa độ là chuyện hiếm.

## 3. Các cách định vị và độ tốt của từng cách

"Bán kính Kairos ghi" là vòng tròn vẽ trên bản đồ: người cần cứu được cho là ở trong vòng đó.

| Cách | Người gọi phải làm gì | Tốt tới đâu | Bán kính Kairos ghi | Kairos hôm nay |
|---|---|---|---|---|
| Nút "Gửi vị trí của tôi" | Có điện thoại thông minh, có mạng, đang ở chỗ cần cứu | Tốt khi máy bắt được GPS | Đúng số máy báo; kém hơn 5 km thì bỏ | Dùng |
| Tọa độ hoặc link bản đồ trong tin | Biết sao chép tọa độ | Tốt; link có thể chỉ là tâm khung bản đồ đang xem | 50 m (đặt tay) | Dùng |
| Plus Code | Biết đọc mã trên Google Maps | Ô khoảng 14 m; mã ngắn cần kèm tên xã | Nửa đường chéo ô, ít nhất 15 m | Dùng |
| Người trực ghim tay khi gọi lại | Trả lời điện thoại | Tùy người trực thuộc địa bàn tới đâu | 30 m (đặt tay) | Dùng |
| Sổ hộ lập từ trước | Đã đăng ký trước mùa lũ | Tốt cho đúng các hộ có trong sổ | 30 m tại nhà, 1.000 m nếu chỉ biết thôn | Dùng cho tin trả lời điểm danh |
| Số nhà, tên đường | Viết đủ địa chỉ | Cần dữ liệu số nhà | Cỡ cả xã | Chưa tra được khi không có mạng (dưới bảng) |
| Tên thôn | Viết tên thôn và xã | Điểm thôn cách nhà 424 m (trung vị) | 2.000 m | Dùng cho thôn có tên trong danh bạ |
| Tên xã cũ | Viết tên xã trước 1/7/2025 | Hẹp hơn xã mới, vì xã mới gộp từ vài xã cũ | Cỡ cả xã mới | Dùng |
| Tên xã mới | Viết tên xã hiện nay | Rất rộng | Cỡ cả xã, trung vị khoảng 6,6 km ở Đắk Lắk | Dùng |
| Tên huyện, tỉnh | — | Không đủ để đi tìm | Không đặt điểm | Hỏi lại |
| Mốc gần nhà | "sau lưng ủy ban, gần cây xăng" | Có nghiên cứu cho thấy giúp được (mục 7) | — | **Chưa dùng**; người trực đọc trong tin gốc |
| Mã định danh địa điểm 12 số | Biết mã của nhà mình | Về nguyên tắc là một điểm duy nhất | — | **Chưa dùng** (mục 9) |
| Vị trí từ nhà mạng | Không phải làm gì | Kém hơn GPS trong một thí nghiệm (dưới đây) | — | Không có; cần nhà mạng và tổng đài |

Khi có mạng, người trực có thể tra địa chỉ qua dịch vụ Goong nếu bản triển khai bật nó (mặc định tắt). Kết quả chỉ là các ứng viên để người trực
chọn, hệ thống không tự lấy.

Một thí nghiệm ngoài trời quanh các ga tàu điện ngầm cho thấy điện thoại sai trung bình 144 m khi định vị bằng trạm phát sóng và 18,8 m khi dùng
GPS [Fan]. Đó là số của một thành phố lớn; vùng núi và lúc mất trạm phát sóng thì chưa kiểm chứng.

Hai điều rút ra:

- **Tọa độ thắng mọi cách khác, nhưng chỉ khi nó là chỗ của người cần cứu.** Vì vậy người báo hộ và người gặp nạn phải được xử lý khác nhau.
- **Khoảng cải thiện lớn nằm ở giữa**: từ cả xã xuống một thôn. Ở đó một câu hỏi đúng có thể đáng giá hơn một thuật toán tốt.

## 4. Kairos làm gì hôm nay

Toàn bộ phần này chạy được khi không có mạng, và cùng một tin luôn cho cùng một kết quả. Mô hình ngôn ngữ, nếu bật, chỉ được chép ra đoạn địa
chỉ có sẵn trong tin; nó không được đặt tọa độ, không được chọn xã.

**Bước 1. Đọc câu.** Tách tin thành từng tên nguyên vẹn, để ý dấu phẩy, chữ "xã", "huyện", tên đường. "TP Tuy Hòa, Phú Yên" không được đọc
thành xã "Hòa Phú". Tên Tây Nguyên gõ liền được viết lại ("Cưmgar" thành "Cư M'gar").

**Bước 2. Tìm xã.** So các tên đó với danh bạ xã cũ và xã mới, chấm điểm theo bằng chứng trong câu. Tên huyện đi kèm giúp phân biệt hai xã trùng
tên. Hai xã ngang điểm thì không chọn.

**Bước 3. Tìm điểm.** Lấy manh mối đầu tiên có được:

| Thứ tự | Manh mối | Ghi chú |
|---|---|---|
| 1 | Tọa độ hoặc link bản đồ trong tin | Đọc được cả dạng độ-phút-giây và dấu phẩy thập phân |
| 2 | Plus Code | Mã ngắn được khôi phục quanh tâm xã; ra quá xa xã thì bỏ mã và báo |
| 3 | Vị trí máy gửi kèm | Không dùng khi người gửi là người thân báo hộ |
| 4 | Tên thôn, trong các xã đã nêu | Chỉ thôn có tên; hai nơi cùng tên cách nhau trên 1 km thì bỏ |
| 5 | Tâm xã, cũ hoặc mới | Bán kính bằng cỡ cả xã, dù tin có ghi số nhà |

**Bước 4. Đối chiếu với ranh giới.** Tọa độ được gán xã theo ranh giới chính thức. Nếu vòng sai số còn chạm xã người gửi nêu thì giữ xã đó. Tọa độ
ngoài địa bàn được giữ lại cho người trực xem, nhưng không dùng để điều đội.

**Bước 5. Nói ra điều chưa chắc.** Mỗi tình huống chưa chắc thành một câu cho người trực, ví dụ:

- "Xã Hòa Trị cũ nay chia cho Xã Phú Hòa 2 và Phường Tuy Hòa: hỏi tên thôn để biết xã nào."
- "Tin nêu Xã Hòa Thịnh nhưng tọa độ gửi kèm ở Xã Xuân Phước, cách khoảng 37 km: gọi lại xác minh trước khi điều đội."
- "Mã Plus Code trong tin chỉ ra chỗ ngoài tầm Xã Hòa Thịnh: không dùng mã, gọi lại hỏi vị trí."

**Bước 6. Không có xã thì hỏi.** Sự vụ chờ ở trạng thái thiếu thông tin và người gửi nhận một mẫu tin đã duyệt: "chưa xác định được vị trí. Vui lòng
nhắn thôn/xóm, tên xã và một mốc gần nhà, hoặc gửi ghim vị trí." Tin có dấu hiệu nguy hiểm tính mạng vẫn giữ mức P1 trong lúc chờ.

**Bước 7. Chỉ biết xã thì chỉ ra nơi nên tìm trước.** Mỗi ô 200 m có công trình trên ảnh vệ tinh được một trọng số: nhiều nhà hơn và gần tâm xã hơn thì
nặng hơn. Các ô nặng nhất gom đủ một nửa trọng số là phần tìm trước; thêm tới chín phần mười là phần tìm tiếp. Kết quả có tối đa năm nơi, mỗi nơi
kèm số nhà và Plus Code để đọc qua điện thoại. Phần này trả qua `GET /api/incidents/{id}/search-area`. **Bản đồ của bàn trực chưa vẽ nó**
(việc T048 của F08).

**Bán kính được dùng ở đâu.** Bản đồ vẽ vòng theo nó. Bước gộp trùng chỉ so khoảng cách khi cả hai điểm đủ chính xác; hai tin cùng mang tâm xã không
bị coi là "cách nhau 0 m". Bước đối chiếu vùng ngập cũng hỏi bán kính trước.

**Người quyết định.** Vùng nên tìm trước không đổi vị trí, mức ưu tiên hay đề xuất điều đội. Người trực ghim lại được bất cứ lúc nào; nhật ký ghi có
ghim và xã trước đó, không ghi tọa độ.

## 5. Một ví dụ đi từ đầu tới cuối

Tin tổng hợp từ số 0900000101, chạy trên mã `31cc917e` với dữ liệu tham chiếu thật, không mạng, không mô hình ngôn ngữ. Đoạn mã để tự chạy lại ở
mục 10.

**Lúc 0 phút.** "cuu voi nc len toi noc r, nha o xa hoa thinh tay hoa phu yen, co ba gia 80t voi 2 dua nho"

| Hệ thống đọc được | Giá trị |
|---|---|
| Xã hiện nay | Xã Hòa Thịnh, Tỉnh Đắk Lắk (mã 22276) |
| Tên cũ giữ lại | Xã Hòa Thịnh, Huyện Tây Hòa, Tỉnh Phú Yên |
| Điểm đặt | tâm xã cũ, 12,87737; 109,25936 |
| Bán kính | 7.118 m, tức một vòng 159 km² |
| Mức ưu tiên | P1; không phải chờ có vị trí tốt hơn |

Nếu chỉ có vậy, đội có một vòng 159 km² mà phần lớn không có nhà: các ô có công trình cộng lại khoảng 21 km². Hỏi vùng nên tìm trước thì được:

| Nơi | Số công trình | Diện tích | Plus Code |
|---|---|---|---|
| Cách tâm xã cũ 4,6 km về phía tây bắc | 1.507 | 1,54 km² | 7P4FW67Q+75 |
| Quanh khu Mỹ Cảnh | 156 | 0,20 km² | 7P4FW69M+CM |
| Quanh khu Mỹ Điền | 151 | 0,24 km² | 7P4FW7G5+8C |
| Hai nơi nhỏ khác | 10 và 5 | 0,04 km² mỗi nơi | |

Công trình gồm cả nhà kho, trường học. Phần tìm trước rộng 2,2 km², phần tìm tiếp thêm 6,3 km². Kèm theo là câu nên hỏi: "Hỏi tên thôn, hoặc nhờ gửi vị trí trên điện thoại."

**Lúc 4 phút.** Người gọi nhắn: "em nham dia chi, nha o thon my dien xa hoa thinh". Danh bạ có đúng một thôn Mỹ Điền trong xã. Điểm chuyển tới
12,92811; 109,25987, cách tâm xã cũ 5,6 km. Bán kính còn 2.000 m, tức một vòng khoảng 12,6 km², nhỏ hơn vòng đầu khoảng 13 lần.

**Lúc 8 phút.** Người gọi gửi "12.9285, 109.2583". Bán kính còn 50 m, Plus Code `7P4FW7H5+98`. Điểm này cách điểm thôn 176 m.

Ba điều ví dụ này cho thấy:

- Tâm xã cách nhà 5,7 km. Đi thẳng tới tâm xã là đi sai chỗ, dù "đúng xã".
- Ngôi nhà nằm trong phần tìm **tiếp**, không nằm trong phần tìm **trước**. Vùng gợi ý giúp có chỗ bắt đầu, không thay được câu hỏi.
- Câu trả lời ở phút thứ 4 vào được sự vụ cũ nhờ chữ "nham dia chi". Nếu người gọi chỉ nhắn "thon my dien", hay "nha em o thon my dien xa hoa thinh",
  hệ thống hôm nay mở một sự vụ thứ hai và gắn cờ "cùng số, khác hộ" để người trực gộp tay (mục 8, dòng đầu).

Tọa độ ngôi nhà trong ví dụ do chúng tôi chọn, nên ví dụ chỉ minh họa cách chạy. Bằng chứng về độ tốt nằm ở mục 6.

## 6. Đã đo được gì

### 6.1. Tên xã

Danh sách 120 câu tổng hợp có tên xã cũ của Đắk Lắk và Phú Yên, đáp án lấy từ Nghị quyết 1660/NQ-UBTVQH15, lần chạy đầu trước khi sửa:
**115 câu đúng (95,8%)**, 1 câu sai, 4 câu không gắn xã. Khoảng tin cậy 95% là 90,6% tới 98,2%, nên chưa thể nói chắc tỉ lệ thật vượt mốc 95%
`[Mục tiêu]`. Chưa có người thứ hai rà đáp án. Sau khi sửa, danh sách đúng 120/120, nhưng con số đó chỉ để chống lỗi cũ quay lại.

Địa chỉ thật trên OpenStreetMap ở các tỉnh giữ riêng (25.005 địa chỉ, 2.672 tên đơn vị), đáp án là xã có ranh giới chứa điểm:

| | Trước khi sửa | Nay | Nay, gõ không dấu |
|---|---|---|---|
| Đúng xã | 87,1% | 88,4% | 88,3% |
| Xã bị chia, câu báo có nêu xã đúng | 0 | 4,5% | 4,4% |
| **Sai xã mà không báo** | **10,2%** | **2,4%** | 3,6% |
| Không gắn xã, chờ hỏi lại | 2,7% | 4,8% | 3,7% |

Tỉ lệ đúng gần như đứng yên. Cái được là hệ thống biết lúc nào nó không chắc. Với cứu nạn, hỏi thêm một câu rẻ hơn cho đội chạy nhầm xã.

### 6.2. Tên thôn

| | Số thôn | Điểm thôn cách nhà | Tâm xã cách nhà | Điểm thôn gần hơn |
|---|---|---|---|---|
| Thôn có tên, tỉnh giữ riêng | 72 | **424 m** | 1.625 m | **88%** số thôn |
| Thôn có tên, tỉnh phát triển | 83 | 474 m | 2.338 m | 81% số thôn |
| Thôn chỉ có số, tỉnh phát triển | 123 | 1.470 m | 2.053 m | 46% số thôn |

Khoảng cách là trung vị. Thôn đánh số không hơn tung đồng xu: mỗi xã mới gộp vài xã cũ, xã nào cũng có "thôn 2". Vì vậy Kairos không dùng chúng.

### 6.3. Tìm ở đâu trước

Diện tích phải đi qua tới khi gặp ô có nhà của địa chỉ, trung vị theo tên xã, ở xã có bán kính trên 3 km:

| | Từ tâm xã ra ngoài | Theo số nhà | Theo số nhà ít hơn ở |
|---|---|---|---|
| Tên xã mới, tỉnh giữ riêng (218 tên) | 20,4 km² | **6,6 km²** | 72% số tên |
| Tên xã cũ, tỉnh giữ riêng (643 tên) | 4,0 km² | **2,6 km²** | 57% số tên |
| Tên xã mới, tỉnh phát triển (136 tên) | 26,4 km² | 6,0 km² | 87% số tên |
| Tên xã cũ, tỉnh phát triển (520 tên) | 7,6 km² | 3,5 km² | 69% số tên |

Bảng này cũng gợi ý một điều dễ bỏ sót: **biết tên xã cũ hẹp hơn nhiều so với chỉ biết tên xã mới** (hai dòng đo trên hai nhóm tên khác nhau). Vì vậy khi
tin chỉ có tên xã mới, nên hỏi thêm "trước đây gọi là xã gì", bên cạnh tên thôn. Câu gợi ý cho người trực đã có ý này.

Hai phần tìm trước và tìm tiếp chứa 68% số nhà với tên xã mới, 71% với tên xã cũ ở tỉnh giữ riêng, thấp hơn mức công thức nhắm tới (90%). Do đó giao
diện chỉ được nói "khoảng 3 trong 10 nhà nằm ngoài", không được gọi đây là xác suất.

### 6.4. Tọa độ và ranh giới xã

Trên 7.720 địa chỉ thật ở tỉnh phát triển, cộng sai số GPS giả lập, tỉ lệ ra đúng xã:

| Máy báo sai số | Lấy xã chứa điểm đo | Giữ xã người gửi nêu khi vòng sai số còn chạm |
|---|---|---|
| 50 m | 97,6% | 98,7% |
| 350 m | 86,9% | 96,2% |
| 1 km | 65,8% | 92,9% |
| 3 km | 34,0% | 87,4% |

Dùng cả tọa độ lẫn xã người gửi nêu thì tốt hơn chỉ dùng tọa độ, và máy sai càng nhiều thì lợi càng lớn.

Vòng tròn cỡ xã cũng cần nói đúng: trên 1.081.648 công trình thật của Đắk Lắk, vòng của xã chỉ chứa 75,1% số nhà. Nó là thước đo cỡ xã, không phải lời
hứa "người cần cứu ở trong vòng".

### 6.5. Chưa đo

- Độ đúng trên tin kêu cứu thật. Không có bộ dữ liệu nào như vậy trong tay đội.
- Thời gian đội tới nơi. Mọi số ở trên là mét hoặc km², không phải phút.
- Sai số GPS thật của điện thoại trong mưa lũ. Mức 50 m và 30 m là số đặt tay.
- Người ở rẫy, trên thuyền, trên đường.

## 7. Có gì mới so với công trình đã công bố

Phạm vi đã tìm: năm bài báo và một nghị định ghi ở mục 10. Đây không phải một tổng quan có hệ thống, nên câu "không tìm thấy" chỉ có nghĩa trong
phạm vi đó.

| Công trình | Họ làm gì | Kết quả họ báo | Kairos giống và khác |
|---|---|---|---|
| CHOUCAS, cứu nạn núi ở Pháp [Viry] | Người trực biến từng manh mối của người gọi thành một vùng trên bản đồ, máy lấy phần giao | Thử với hai người cứu hộ và năm người dùng khác; phần giao đôi khi ra nhiều vùng | Cùng mục tiêu: ra một vùng, rồi gợi ý nên hỏi gì (phần gợi ý họ mới dự định). Kairos tự đọc tin chữ thay vì người trực nhập, nhưng chưa hiểu mốc |
| Vị trí mờ từ câu mô tả [Fan] | Đổi "20 m trước cửa ga" thành vùng có trọng số | Kéo sai số từ 144 m còn 18,5 m khi dùng trạm phát sóng; **làm kém đi** khi đã có GPS (18,8 m thành 23,4 m) | Kairos không cho câu chữ dời một tọa độ tốt; chỉ báo khi hai bên mâu thuẫn |
| Tên nơi không có trong danh bạ [Fernando 2026] | So giao cứng các ràng buộc với chấm điểm mềm | Chấm mềm sai 1,43 km, giao cứng 1,72 km (trung vị); giao cứng không trả lời được 108 trên 365 tên | Kairos cũng chọn trọng số thay vì cắt cứng: ô xa tâm xã chỉ nhẹ đi, không bị loại |
| Mô hình ngôn ngữ đoán tọa độ [Fernando 2025] | Tinh chỉnh mô hình trên mô tả nơi thu mẫu sinh vật | Trung bình 65% bản ghi trong vòng 10 km | Vòng 10 km rộng hơn cỡ một xã (trung vị 6,6 km). Kairos không để mô hình đặt tọa độ |
| Tin xin cứu trong bão Harvey [Zou] | Đếm và phân tích 1.865 tin | 89,48% có địa chỉ đầy đủ, theo cách chọn mẫu ở mục 2 | Cho thấy cần gộp trùng theo nơi |

Hai con số 1,43 km và 1,72 km không tính trên cùng một tập: bản giao cứng chỉ tính trên các tên nó trả lời được.

**Trong phạm vi đã tìm, chúng tôi không tìm thấy:**

1. Phép đo nào về việc đọc tên xã Việt Nam sau đợt sắp xếp 1/7/2025, với đáp án lấy từ ranh giới chính thức thay vì từ chính thư viện địa chỉ.
2. Hệ thống nào báo cho người trực rằng xã cũ đã bị chia và liệt kê các xã mới có thể.
3. Phép đo nào so "tìm theo nơi có nhà" với "tìm từ tâm xã ra ngoài" cho tin chỉ nêu tên xã.

**Những phần không mới**, và không nên nói là mới: danh bạ địa danh, Plus Code, gán điểm vào ranh giới, chia vùng tìm kiếm theo trọng số. Ngành tìm kiếm
cứu nạn đã chia vùng theo khả năng có người từ lâu (chưa kiểm chứng nguồn trong đợt này). Đóng góp của Kairos là ghép chúng cho tin nhắn tiếng Việt
sau sắp xếp hành chính, đo trên địa chỉ thật, và nói ra phần không chắc.

## 8. Cái gì chưa được, và vì sao

| Chưa được | Vì sao | Ảnh hưởng |
|---|---|---|
| Câu trả lời nêu tên thôn không vào sự vụ cũ, trừ khi tin nói là nhầm địa chỉ hoặc nhắc lại đủ chi tiết của hộ | Bước gộp cố ý không gộp khi tin mới nêu một thôn mà sự vụ chưa có, để không nhập nhầm nhà hàng xóm. Tin chỉ có tên thôn còn không định vị được, vì bước định vị đọc từng tin riêng, chưa biết xã của sự vụ trước | Người trực phải gộp tay, đúng lúc hệ thống vừa khuyên "hỏi tên thôn" |
| Vài tên trùng giữa hai nửa của tỉnh bị chọn mà không báo | Bản triển khai cài sẵn gợi ý "Phú Yên". Tin chỉ ghi "xã Hòa Thắng" ra Xã Phú Hòa 1, dù Buôn Ma Thuột cũng có xã Hòa Thắng cũ; không câu báo nào nhắc tới nơi kia | Trong 8 tên xã cũ có ở cả hai nửa, 6 tên phải nhờ gợi ý này mới chọn được: Ea Bar, Hòa An, Hòa Phong, Hòa Phú, Hòa Thắng, Hòa Thành. Người ở phía tây tỉnh có thể bị đặt sai |
| Mốc gần nhà | Chưa có danh bạ mốc và chưa có phép đo cho tiếng Việt | "Sau lưng ủy ban" chỉ người đọc hiểu, máy thì không |
| Thôn không có trong danh bạ | Bản đồ mở chỉ phủ khoảng một nửa số thôn; 8 trong 102 xã không có thôn nào | Vị trí trở lại tâm xã |
| Thôn đánh số | Đo rồi: điểm của thôn chỉ gần nhà hơn tâm xã ở 46% số thôn | Phải hỏi thêm tên xã cũ |
| Vùng tìm trước cho tin đã có tên thôn | Đo rồi bỏ: ở tỉnh giữ riêng chỉ hơn ở 45% số thôn | Dùng vòng 2 km quanh điểm thôn |
| Vùng tìm trước ở xã nhỏ | Ở tỉnh phát triển không hơn vòng tròn (2,1 so với 2,2 km²). Ở tỉnh giữ riêng lại hơn, nhưng đổi quyết định theo số đó thì số đo mất giá trị | Chỉ 1 trong 102 xã của Đắk Lắk thuộc loại này |
| Dùng lớp ngập để thu hẹp vùng tìm | Lớp ngập trong kho là minh họa; người ngoài vùng vẽ sẵn sẽ bị bỏ sót | Vùng tìm không biết nhà nào đang ngập |
| Bàn trực chưa hiện câu báo và vùng tìm | Việc giao diện T038 và T048 còn mở | Máy chủ đã có dữ liệu, người trực chưa thấy trên bản đồ |

Bốn giới hạn của chính các phép đo:

- Địa chỉ trên OpenStreetMap do người vẽ ghi lúc bình thường, thường ở nơi đông dân. Tin lúc nguy cấp khó đọc hơn, và nhà ở nơi thưa sẽ khó tìm hơn.
- Điểm thôn và địa chỉ có thể do cùng một người vẽ, nên khớp nhau hơn ngoài đời.
- Bảng 6.3 dùng bộ đếm công trình chỉ có 26 mảnh bản đồ, không phủ hết nước; xã nằm ngoài bị bỏ qua. Trong 102 xã của Đắk Lắk nhiều nhất 23 xã nằm trọn trong
  bộ đó, nên bảng 6.3 nói rất ít về chính tỉnh hoạt động. Dữ liệu dùng khi chạy (`nha-theo-o.csv`) thì đủ 102 xã.
- Các tỉnh giữ riêng đã được mở nhiều lần cho phần tên xã, nên không còn hoàn toàn "chưa thấy". Nhật ký mở nằm ở `eval/geo/README.md`.

## 9. Việc tiếp theo

Xếp theo lợi ích cho người trực, không theo độ khó.

| Việc | Ai | Ghi chú |
|---|---|---|
| Vẽ vùng nên tìm trước và hiện câu báo trên bàn trực | Vai D | F08 T048, T038 |
| Hiểu câu trả lời nêu tên thôn khi số đó đang có đúng một sự vụ mới chỉ biết xã | Cần quyết | Chạm luật gộp của F09. Cách an toàn: tra thôn trong xã của sự vụ rồi **gợi ý** người trực, không tự gộp |
| Báo khi chọn xã chỉ nhờ gợi ý "Phú Yên" | Cần quyết | Một câu báo giống câu của xã bị chia |
| Người thứ hai rà đáp án của danh sách 120 tên cũ | Vai A | F08 T022 |
| Đo lại bảng 6.3 với đủ mảnh bản đồ của Đắk Lắk | Vai B | Thêm 7 mảnh còn thiếu bằng `data/tools/build_national_house_counts.py`; chỉ chạy nhóm phát triển |
| Nhờ người địa phương rà danh bạ thôn | Đội | Điểm và tên thôn chưa có ai ở tỉnh xem |
| Thử đọc mốc gần nhà | Sau Chung kết | Theo hướng chấm điểm mềm [Fernando 2026]. Mốc chỉ để thu hẹp, không để dời tọa độ có sẵn [Fan] |
| Nhận mã định danh địa điểm 12 số | Khi có dữ liệu | Dưới đây |

**Về mã định danh địa điểm.** Nghị định 326/2026/NĐ-CP có hiệu lực từ 1/9/2026 (Điều 18). Mỗi địa điểm có một mã duy nhất gồm 12 chữ số (Điều 4). Cơ sở dữ
liệu có địa chỉ, tọa độ, lối tiếp cận và dấu hiệu nhận biết nếu có (Điều 5). Phần dữ liệu công khai tra được trên VNeID (Điều 7), và cứu nạn cứu hộ là một
trong các việc Bộ Công an được giao dùng dữ liệu này (Điều 9). Về nguyên tắc, một mã đọc qua điện thoại là đủ để tìm tới nhà. Trước khi dựa vào nó cần biết:

- Bao nhiêu nhà ở nông thôn đã có mã. Nghị định cho phép bổ sung dần theo lộ trình (Điều 17); chúng tôi chưa thấy số liệu.
- Tra mã khi mất mạng thế nào. Cơ quan nhà nước kết nối qua nền tảng chia sẻ dữ liệu và phải đạt an toàn hệ thống cấp độ 3 (Điều 7, Điều 8).
- Tọa độ theo hệ VN-2000 hay WGS-84. Điều 5 cho phép cả hai, nên phải đọc đúng hệ trước khi đưa lên bản đồ.
- Người gặp nạn có nhớ mã không. Vì vậy mã bổ sung cho tên thôn, không thay thế.

## 10. Nguồn

**Tài liệu ngoài** (đã mở bản gốc và đối chiếu các câu được trích)

- [Zou] Zou và cộng sự, *Social Media for Emergency Rescue: An Analysis of Rescue Requests on Twitter during Hurricane Harvey*, arXiv 2111.07187.
- [Viry] Viry và cộng sự, *Improving the search for victims in mountain environments with geovisualization and competing hypotheses management*, 2019,
  dự án CHOUCAS, doi 10.5194/ica-proc-2-138-2019.
- [Fan] Fan và cộng sự, *Fuzzy Positioning Modeling of Natural Language Location Description*, 2020, doi 10.5194/isprs-archives-XLIII-B4-2020-41-2020.
- [Fernando 2026] Fernando và cộng sự, *Georeferencing Non-Gazetteered Place Names using Biological Specimen Records*, arXiv 2608.06884.
- [Fernando 2025] Fernando và cộng sự, *Georeferencing complex relative locality descriptions with large language models*, arXiv 2512.14228.
- Nghị định 326/2026/NĐ-CP ngày 19/8/2026, Quy định về định danh địa điểm. Bản đã đọc không kèm Phụ lục.

**Số đo trong kho mã**

| Con số | Nằm ở | Lệnh, bản mã |
|---|---|---|
| 95,8% của 120 câu; 90,6–98,2% | `eval/geo/README.md`, "Danh sách tên cũ" | `python -m cuunan.geo.evaluate`, lần chạy đầu trước `67a098ba` |
| Bảng 6.1 (88,4%; 2,4%; 4,5%; 4,8%) | `eval/geo/README.md`, "Địa chỉ thật" | `eval/geo/real_addresses.py`, `67a098ba` |
| Bảng 6.2; phủ một nửa số thôn; vòng 2.000 m | F08 `research.md` R-11, `eval/geo/README.md` | `eval/geo/hamlet_points.py`, `a4aba093` |
| 8 trong 102 xã không có thôn | `data/reference/datasheet.md`, mục `thon.csv` | `data/tools/build_hamlets.py` |
| Bảng 6.3; 68%, 71%; 2,1 và 2,2 km²; 45% | F08 `research.md` R-12, `eval/geo/README.md` | `eval/geo/search_order.py`, `e5fb4ffd`; đầu vào đếm bằng `data/tools/build_national_house_counts.py` |
| Bảng 6.4 | F08 `research.md` R-06 | `eval/geo/point_rules.py`, 23/12/2026 |
| 23 trong 102 xã nằm trọn trong 26 mảnh | đo cho tài liệu này, 24/12/2026 | so ô có nhà trong `data/reference/nha-theo-o.csv` với tên 26 tệp đếm (tệp đếm nằm ngoài kho mã) |
| 75,1% nhà trong vòng xã | F08 `research.md` R-04 | đo ngày 23/12/2026 trên công trình của Microsoft; kho không có lệnh riêng cho số này |
| 30 m, 50 m, 15 m, 1.000 m | F08 `data-model.md` mục 3; `backend/src/cuunan/checkin/service.py` | số đặt tay, không phải số đo |
| S1: 77 tin, 21 tin, 11 tin | `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` | `data/tools/build_s1.py` |
| Ví dụ ở mục 5; trung vị 6,6 km; 21 km² có công trình; 6 tên trùng | đo cho tài liệu này, 24/12/2026 | đoạn mã dưới đây, `31cc917e` |

Chạy lại các số đo cho tài liệu này, không cần mạng:

```bash
cd backend && uv run python -X utf8 - <<'EOF'
import statistics
from cuunan.config import Settings
from cuunan.geo.admin import AdminResolver
from cuunan.geo.locate import locate
from cuunan.geo.search_area import HouseMap, area_km2, search_area

s = Settings(_env_file=None)
r = AdminResolver.for_area(s)
houses = HouseMap.load(s.reference_file("nha-theo-o.csv"))
for text in (
    "cuu voi nc len toi noc r, nha o xa hoa thinh tay hoa phu yen, co ba gia 80t voi 2 dua nho",
    "em nham dia chi, nha o thon my dien xa hoa thinh",
    "12.9285, 109.2583",
    "thon my dien",
):
    loc = locate(text, r)
    print(loc.resolution, loc.commune_name, loc.lat, loc.lon, loc.uncertainty_m, loc.plus_code)
    if area := search_area(loc, r, houses):
        print(f"  trước {area_km2(area.first):.1f} km², tiếp {area_km2(area.then):.1f} km²")
        for p in area.places:
            print("  ", p.name_vi, p.houses, f"{area_km2(p.cells):.2f} km²")
print("trung vị bán kính xã (m):", round(statistics.median(r.area.commune_radius_m.values())))
print("km² có công trình ở Xã Hòa Thịnh:", round(area_km2(list(houses.of(["22276"]))), 1))
no_hint = AdminResolver.for_area(Settings(_env_file=None, area_hint_old_provinces=[]))
for name in ("Ea Bar", "Hòa An", "Hòa Phong", "Hòa Phú", "Hòa Thắng", "Hòa Thành"):
    text = f"xã {name}"
    print(name, "→", locate(text, r).commune_name, "; bỏ gợi ý:", locate(text, no_hint).commune_name)
EOF
```

Phần gộp hay không gộp tin ở mục 5 là kết quả của cả luồng tiếp nhận, không phải của riêng bước định vị; luật nằm ở `backend/src/cuunan/fusion/dedup.py`.

**Mã liên quan**: `backend/src/cuunan/geo/` (`reading.py`, `admin.py`, `locate.py`, `hamlets.py`, `boundaries.py`, `search_area.py`);
`backend/src/cuunan/api/routes_search_area.py`. Đặc tả: `specs/008-admin-unit-location/`. Giấy phép dữ liệu: `docs/adr/0007-chinh-sach-giay-phep.md`;
số công trình của Microsoft theo CDLA-Permissive-2.0, trưởng nhóm duyệt ngày 24/12/2026.
