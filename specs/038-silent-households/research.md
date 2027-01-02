# Nghiên cứu (Phase 0): F38 — Người không lên tiếng

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi: câu hỏi, quyết định, lý do, phương án đã loại. Đối chiếu mã ở commit `c100e01`.

## R-01 Sổ trạng thái hộ là vòng đời riêng

**Câu hỏi**: trạng thái hộ có nên là trạng thái của máy trạng thái sự vụ (F01) không?

**Quyết định**: không. Sổ hộ là một vòng đời riêng gồm bảng hộ và bảng sự kiện trạng thái chỉ ghi thêm; trạng thái hiện tại
là sự kiện mới nhất còn hiệu lực. Hết hạn được ghi thành một sự kiện mới (nguồn "hết hạn") khi `tick` chạy, không sửa bản
ghi cũ.

**Lý do**: một hộ có thể có nhiều sự vụ qua thời gian, và có trạng thái khi chưa có sự vụ nào. Gộp vào máy trạng thái sự vụ
sẽ phá bảng chuyển đã kiểm của F01. Sự kiện chỉ ghi thêm giữ được lịch sử để giải trình và khớp cách ghi của nhật ký F02.

**Đã loại**: thêm trạng thái hộ vào `Incident` (mỗi hộ không phải một sự vụ); lưu một cột trạng thái và ghi đè (mất lịch sử).

## R-02 Thứ tự hàng rà soát

**Quyết định**: khóa xếp là bộ năm phần tử so sánh theo thứ tự từ điển:
`(không tự di chuyển được, sống một mình, nhà một tầng, thời gian im lặng, mã hộ)`, ba phần tử đầu giảm dần (có trước không),
thời gian im lặng giảm dần, mã hộ tăng dần. Thời gian im lặng = bây giờ trừ thời điểm của bằng chứng gần nhất về hộ (hoặc
thời điểm mở đợt nếu chưa có).

**Lý do**: đúng thứ tự #13 mục 6.1 và AC-F12-18; mã hộ ở cuối làm thứ tự không đổi giữa các lần tính (SC-003). Không dùng
điểm có trọng số vì trọng số là thứ phải giải thích và chỉnh, còn thứ tự từ điển thì cán bộ đọc được ngay.

**Đã loại**: điểm có trọng số; thêm độ sâu ngập ước tính vào khóa (lớp ngập tổng hợp chưa đủ tin để xếp người).

## R-03 Sự vụ kiểm tra không xuất phát từ tin nhắn

**Câu hỏi**: mọi sự vụ hiện sinh từ tin qua cổng `ingest`. Tạo sự vụ kiểm tra thế nào mà vẫn đi đúng máy trạng thái và bộ
quy tắc xếp ưu tiên?

**Quyết định**: hàm `CommandCenter.create_check_incident(target, actor)` dựng một `ExtractedRequest` từ dữ kiện của hộ (hoặc
ô): vị trí của nhà, danh sách người yếu thế, `hazards = [nuoc_dang]` khi nhà trong vùng ngập, `contact_lost = True` khi hộ
"mất liên lạc", `contact_ref = None` (hộ không tự gửi yêu cầu nên không gửi tin trạng thái cho hộ), `source = rules`; rồi đi
qua đúng đường tạo sự vụ, gắn bằng chứng "hồ sơ hộ" và xếp ưu tiên bằng `triage()` của F11. Kênh của yêu cầu là giá trị mới
`ra_soat` (đề nghị chủ F01 thêm vào `Channel`); trong lúc chờ, dùng bảng liên kết hộ–sự vụ để nhận ra sự vụ kiểm tra.
Cập nhật 22/12/2026: chủ F01 đồng ý (Q3), kênh có từ `f8d598b`; bảng liên kết vẫn trỏ sự vụ về hộ. Bằng chứng "hồ sơ hộ"
chưa có: chủ F10 được hỏi ở #210, trong lúc chờ sự vụ kiểm tra vẫn nhận bằng chứng `bao_cao_doc_lap` như một tin.

**Lý do**: không có lối tắt nào bỏ qua máy trạng thái (I7, nguyên tắc III). Dùng chính bộ quy tắc thì một hộ nằm liệt, mất
liên lạc trong vùng ngập được luật `R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP` đưa lên P1, và lý do hiện rõ; F38 không tự đặt mức.
Người đã bấm "đi kiểm tra" nên không trái quy tắc "hàng rà soát không tự sinh sự vụ P1".

**Đã loại**: tạo sự vụ ở thẳng `TRIAGED` với mức cố định (bỏ qua quy tắc); giả một tin nhắn văn bản rồi cho đi qua bước trích
xuất (đầu ra phụ thuộc mô hình, lại sai về nguồn).

## R-04 Gắn sự vụ với hộ

**Quyết định**: khi một sự vụ có vị trí (độ phân giải đến nhà hoặc tọa độ) hoặc đổi vị trí, tìm các hộ trong bán kính 100 m.
Đúng một hộ thì gắn; không có thì thử khóa hộ trong cùng thôn (khi tin nêu được khóa hộ); còn lại không gắn và trả tối đa 5
hộ gần nhất cho bàn trực chọn. Tìm theo khoảng cách dùng chỉ mục lưới (cùng ô lưới với tầng vùng và các ô kề), đủ nhanh cho
vài nghìn hộ mà không cần chỉ mục không gian của cơ sở dữ liệu ở GĐ1.

**Lý do**: gắn sai làm một hộ đang kẹt bị coi là "đã có người lo" (#13: "nếu không chắc thì để người chọn").

**Sửa 25/12/2026 (T056)**: "đến nhà hoặc tọa độ" nay là sai số không quá 100 m, không phải nhãn của tin. Tin "nhà số 12 xã Hòa Thịnh" có nhãn số
nhà mà tọa độ là tâm xã, nên trước đây hộ ở cạnh trụ sở xã bị gắn thành "cần hỗ trợ", và ô chứa tâm xã mất cờ im lặng.

## R-05 Lớp số nhà cho tầng vùng

**Câu hỏi**: lấy số nhà theo ô ở đâu?

**Quyết định**: GĐ1 dùng lớp tổng hợp sinh cùng sổ hộ mẫu S1, mỗi ô có số nhà và nhãn "tổng hợp". Bộ nạp nhận một tệp lớp
số nhà theo ô theo định dạng chung để sau này thay bằng lớp thật mà không đổi mã.

**Nguồn thật để cân nhắc sau Chung kết** (chưa dùng, cần Vai A kiểm giấy phép từng nguồn trước khi đưa vào `data/`): dữ liệu
đường viền nhà của OpenStreetMap (ODbL, độ phủ nông thôn Việt Nam không đều); các bộ đường viền nhà mở từ ảnh vệ tinh của các
hãng lớn (giấy phép và độ phủ Việt Nam phải xác minh, chưa xác minh ở phiên này); danh sách hộ của xã (nguồn đúng nhất, cần
thư đồng ý).

**Lưới**: lưới lục giác phân cấp có thư viện giấy phép Apache-2.0 (H3), độ phân giải 9 (cạnh khoảng 174 m); hoặc lưới vuông
200 m nếu Vai A không duyệt thêm phụ thuộc. Mặc định: lưới vuông 200 m tính bằng thư viện chuẩn, không thêm phụ thuộc ở GĐ1.

## R-06 Độ phủ khi vùng ngập đổi

**Quyết định**: mẫu số là số hộ có vị trí trong hợp các đa giác ngập của phiên bản lớp ngập mới nhất; hộ chỉ có tâm thôn
tính theo tâm thôn. Kết quả mang phiên bản lớp ngập và thời điểm. Hộ mới vào vùng nhận trạng thái "chưa rõ" (không có sự
kiện nào thì mặc định là chưa rõ). Tử số chỉ đếm hộ trong mẫu số, nên tỉ lệ không vượt 100%.

## R-07 Sổ hộ mẫu S1

**Quyết định**: sinh bằng script có hạt giống cố định `data/tools/gen_households.py`, khoảng 150 hộ đặt quanh các đa giác
ngập tổng hợp của S1 (một phần trong vùng, một phần ngoài), với tỉ lệ cờ: không tự di chuyển được ~5%, sống một mình ~8%,
trẻ sơ sinh ~4%, nhà một tầng ~45% `[Mục tiêu]`, mã hộ dạng `S1-HH-0001`. Không tên người, không số thật; khóa liên lạc chỉ
cho một phần hộ, sinh từ số dạng `0900000xxx`. Thêm vài hộ được dựng để kịch bản demo có ví dụ ở #6 (cụ bà nằm liệt nhà một
tầng, ông cụ sống một mình, nhà có trẻ sơ sinh).

Cập nhật 24/12/2026 (Claude, Minh chưa rà): vùng ngập minh họa của phường Hòa Hiệp lấn ra biển nên sáu hộ từng nằm ngoài
biển. Script dời điểm của chúng tới chỗ gần nhất trên đất của phường, giữ nguyên việc hộ ở trong hay ngoài vùng ngập, và bỏ
ô số nhà có tâm ngoài biển. Còn 16 hộ, phần lớn thuộc nhóm "ngoài vùng ngập", nằm ở xã liền kề chứ không ở đúng xã ghi trong sổ; chưa sửa.

**Lý do**: tái lập được; kiểm thử và demo cùng một dữ liệu; tránh mọi dữ liệu cá nhân thật.

## R-08 Hết hạn và đồng hồ

**Quyết định**: hết hạn tính trong `CommandCenter.tick()` (đã chạy theo đồng hồ hệ thống, gồm giờ kịch bản khi phát lại),
ghi sự kiện "hết hạn" chuyển "ở lại, an toàn" sang "mất liên lạc". Hàm đọc trạng thái cũng áp hạn khi đọc, để kết quả đúng
cả khi `tick` chưa chạy.

**Sửa 25/12/2026**: trạng thái ban đầu của kịch bản mang giờ kịch bản, nên sự kiện hết hạn của chúng chỉ được ghi khi kịch bản đã phát.
Trước đó, bàn trực vừa làm mới ghi 32 dòng hết hạn theo giờ máy sau khoảng 30 giây, và trình phát từ chối phát (AC-F04-11).

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Ai trả lời | Giả định mặc định nếu chưa có |
|---|---|---|---|
| Q1 | 12/12 chọn phương án A hay B (#13 mục 11)? | Cả nhóm | A: chỉ slide; F38 làm ở GĐ1 |
| Q2 | Hạn "ở lại, an toàn", bán kính gắn hộ, ngưỡng tầng vùng | Vai A, sau khi hỏi cán bộ xã | 6 giờ, 100 m, 30 nhà trong 6 giờ |
| Q3 | Chủ F01 có đồng ý thêm `Channel.RA_SOAT` không? | Minh (F01) | **Đã trả lời 22/12/2026 (Minh): Có.** Kênh thêm ở `f8d598b` (PR #207). Loại bằng chứng hồ sơ hộ thuộc F10, hỏi chủ F10 ở #210 |
| Q4 | Có thêm thư viện lưới lục giác (Apache-2.0) không? | Vai A | Không; dùng lưới vuông 200 m |
| Q5 | Danh sách hộ thật lấy từ xã nào, theo căn cứ nào? | Vai A (sau Chung kết) | Chưa dùng; chỉ sổ tổng hợp. Điều kiện mở khóa: `docs/tong-the/07-cau-hoi-mo.md` Q11 |
| Q6 | SC-006 chưa đạt trên S1 (quickstart.md bước 4): đổi câu chuyện dữ liệu demo (cụ bà S1-HH-0001 sang "mất liên lạc"), đổi thứ tự R-02 (trạng thái trước cờ), hay giữ và ghi chưa đạt? | Vai A | Giữ, ghi chưa đạt; không sửa dữ liệu hay thứ tự khi chưa có quyết định |
| Q7 | Độ phân giải "vùng" cho sự vụ khảo sát ô (AC-F38-19) | Minh (F01), cùng Q3 | **Đã trả lời 22/12/2026 (Minh): dùng `thon_to` với bán kính 142 m** (nửa đường chéo ô), không thêm mức "vùng" vào lõi miền |

## Số đo

| Ngày, commit | Đo gì | Kết quả | Ghi chú |
|---|---|---|---|
| 18/12/2026, dde81ce | SC-005: hàng rà soát, độ phủ, tầng vùng cho 2.000 hộ và 500 ô (`tests/test_households_perf.py -s`) | 22–24 ms tổng (hàng rà soát 17–19 ms, độ phủ 3 ms, tầng vùng 3 ms), ba lần chạy | Máy dev của đội (Windows 11), chưa đo trên laptop demo; ngưỡng 1 giây là `[Mục tiêu]` |
| 18/12/2026, dde81ce | SC-006 trên S1 (`tests/test_households_s1_replay.py -s`) | Chưa đạt | Xem quickstart.md bước 4 và Q6 |
