# Nghiên cứu (Research): F40 — Sa bàn 3D nước dâng

**Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đối chiếu mã ở commit `3b461f6` ngày 10/12/2026. Ghi `[S]` là dữ
kiện lấy từ tài liệu của bên thứ ba, chưa được đội kiểm lại bằng tay; Vai A kiểm trước khi gộp.

## R-01 Cách tính vùng ngập theo mực nước

**Câu hỏi**: dùng mô hình nào để trả lời "nếu nước lên thêm X cm thì vùng nào ngập", đủ nhanh cho thanh trượt, đủ đúng để
không làm người chỉ huy hiểu sai?

**Quyết định**: **độ cao so với lòng sông gần nhất** (Height Above Nearest Drainage, viết tắt HAND). Mỗi ô của mô hình độ
cao được gán hiệu giữa độ cao của nó và độ cao của điểm lòng sông mà nước từ ô đó chảy về theo hướng dốc nhất. Vùng ngập ở
mực s là tập ô có HAND ≤ s.

**Lý do**:

- Đổi mực chỉ là so một ngưỡng, nên tính lại tức thì, kể cả trên card đồ họa (R-05).
- Tập ô ngập ở mực thấp luôn nằm trong tập ở mực cao (HAND ≤ s1 kéo theo HAND ≤ s2 khi s1 < s2), nên tiêu chí 2 của danh
  mục đúng theo cách dựng chứ không phải nhờ may.
- Giữ được độ dốc dọc sông: mực +1 m nghĩa là cao hơn lòng sông tại chỗ 1 m, ở thượng lưu hay hạ lưu đều vậy. Cách "chậu
  nước phẳng" (mọi ô dưới một cao độ tuyệt đối đều ngập) làm ngập quá mức ở hạ lưu và quá ít ở thượng lưu.
- Là phương pháp được dùng cho bản đồ ngập nhanh ở quy mô lớn, ví dụ thư viện bản đồ ngập theo mực nước của cơ quan thủy văn
  Hoa Kỳ dựa trên HAND `[S]`.

**Giới hạn ghi trên giao diện** (câu giới hạn ở AC-F40-12): không mô phỏng dòng chảy, thời gian lũ truyền tới, đê, cống, vỡ
đê, xả hồ, nước biển dâng; vùng trũng kín đã được xả theo hướng dốc khi dựng (R-03); một mực nền chung cho cả khu vực ở GĐ1
(R-04).

**Đã loại**:

- Chậu nước phẳng: sai trên sông dốc như đã nói; chỉ hợp cho vùng trũng ven biển.
- Mô hình thủy lực hai chiều: cần địa hình lòng sông, lưu lượng biên, hàng giờ tính cho mỗi mực; không phải công cụ cho
  thanh trượt. Ngoài lộ trình (spec mục Ngoài phạm vi).
- Mô hình học máy dự đoán vùng ngập: không có dữ liệu huấn luyện có nhãn cho vùng này; khó giải thích; không bảo đảm tính bao
  hàm.

## R-02 Nguồn mô hình độ cao

**Câu hỏi**: lấy độ cao ở đâu, giấy phép có cho dùng trong sản phẩm không?

**Quyết định**: **Copernicus DEM GLO-30** (độ phân giải khoảng 30 m, phủ toàn cầu), bản phát hành có số phiên bản được ghim
trong tệp mô tả dữ liệu. Phương án dự phòng nếu Vai A kết luận giấy phép không hợp: NASADEM (bản xử lý lại của SRTM, thuộc
phạm vi công cộng) `[S]`.

**Lý do**:

- Giấy phép GLO-30 cho quyền dùng miễn phí, toàn cầu, không giới hạn thời gian, gồm quyền sao chép và phân phối, với điều
  kiện ghi nguồn; khi dữ liệu đã bị biến đổi phải ghi rằng sản phẩm được tạo từ Copernicus WorldDEM-30 kèm dòng bản quyền của
  nhà cung cấp `[S]`. Câu ghi nguồn nguyên văn được Vai A chép từ văn bản giấy phép vào `data/sandbox/sources.toml` (T001)
  và hiện trên bản đồ (AC-F40-30).
- Mới hơn SRTM (đo năm 2000), ít ô trống hơn.
- Có sẵn ở dạng ô 1°×1° trên kho dữ liệu mở, tải không cần tài khoản `[S]`; khung S1 cần 4 ô.

**Lưu ý chất lượng**:

- GLO-30 là mô hình **bề mặt**: đo cả mái nhà và tán cây. Ở xóm đông nhà, độ cao bị cao hơn mặt đất, nên HAND lớn hơn thực
  tế và sa bàn có xu hướng **đánh giá thấp** vùng ngập trong xóm. Câu giới hạn và khoảng sai số nói rõ điều này.
- Độ chính xác cao độ công bố cỡ vài mét `[S]`. Sai số cấu hình mặc định u = 1,5 m `[Mục tiêu]` (sai số tương đối giữa hai ô
  gần nhau nhỏ hơn sai số tuyệt đối); Vai A chốt sau khi đọc tài liệu chất lượng của nhà cung cấp.
- Nhà cung cấp công bố duy trì bộ dữ liệu tới năm 2026 `[S]`; vì bản dùng được ghim và lưu trên máy nên sa bàn không phụ thuộc
  vào việc kho còn phục vụ hay không.

**Đã loại**:

- FABDEM (bản GLO-30 đã gỡ nhà và cây, đúng thứ sa bàn cần): giấy phép **CC BY-NC-SA 4.0**, phi thương mại, nên theo mục 5
  của `AGENTS.md` không được vào sản phẩm. Được phép dùng trong `eval/` để đo độ lệch của GLO-30 ở xóm đông nhà (GĐ2+).
- ALOS AW3D30: dùng được nhưng cần đăng ký tài khoản và điều khoản riêng; không hơn GLO-30 về chất lượng ở vùng này `[S]`.
- Mô hình độ cao quốc gia của ngành đo đạc: chưa có quyền truy cập (câu hỏi Q4); là nguồn GĐ2+ qua bộ nối (R-12).

## R-03 Dựng mạng lưới sông và HAND

**Câu hỏi**: dùng công cụ nào tính hướng dòng chảy, mạng sông và HAND, với giấy phép hợp chính sách dự án?

**Quyết định**: **WhiteboxTools** (giấy phép MIT, đã kiểm trên trang mã nguồn ngày 10/12/2026), chạy trong script dựng
`data/tools/sandbox/build.py`, không chạy trong `backend/` lúc phục vụ. Chuỗi bước:

1. Ghép 4 ô, cắt theo khung `108.6,12.6,109.5,13.8` cộng vùng đệm 5 km `[Mục tiêu]` (để lưu vực chạm mép không bị cắt cụt),
   chiếu sang hệ tọa độ phẳng UTM múi 49N.
2. Xả vùng trũng kín bằng cách đào kênh chi phí thấp nhất (giữ hình lòng sông tốt hơn cách lấp đầy).
3. Hướng dòng chảy D8, tích lũy dòng chảy.
4. Tách mạng sông với ngưỡng diện tích lưu vực 1 km² `[Mục tiêu]`.
5. HAND theo mạng sông đó; làm tròn tới xăng-ti-mét, lưu số nguyên 16 bit (khoảng −327 m tới 327 m, dư cho khu vực này).
6. Cắt bỏ vùng đệm, ghi lưới HAND và lưới độ cao.

**Lý do**: đủ các bước cần trong một bộ công cụ, chạy được trên Windows và Linux, giấy phép cho phép. Chỉ dùng các công cụ
thuộc phần lõi mở (giấy phép MIT), không dùng phần mở rộng trả phí.

**Đã loại**: pysheds (GPL-3.0, đã kiểm trên trang mã nguồn), RichDEM, TauDEM, GRASS GIS (giấy phép GPL) theo mục 5 của
`AGENTS.md`. Khắc mạng sông của bản đồ mở vào mô hình độ cao: tốt hơn ở đồng bằng phẳng nhưng kéo theo câu hỏi về điều khoản
cơ sở dữ liệu dẫn xuất của giấy phép ODbL; để GĐ2+ sau khi Vai A xem.

## R-04 Mực nền theo lớp vùng ngập hiện hành

**Câu hỏi**: "0 cm" của thanh trượt là gì khi xã không có trạm đo?

**Quyết định**: mực nền s0 là mực trong lưới 0–1.500 cm, bước 10 cm, cho chỉ số trùng khớp (giao chia hợp, IoU) lớn nhất giữa
tập ô HAND ≤ s0 và các ô nằm trong đa giác của lớp vùng ngập hiện hành, tính trong **cửa sổ đánh giá** là các đa giác nới
rộng 2 km `[Mục tiêu]`. Lý do có cửa sổ: tính trên cả khu vực thì mọi bãi ven sông xa vùng ngập đều thành "dương tính giả" và
kéo chỉ số về 0. Chỉ số trùng khớp được hiện cạnh thanh; dưới 50% `[Mục tiêu]` thì ghi "mực nền chưa tin cậy". Tính lại khi
phiên bản lớp vùng ngập đổi. Lớp trống: s0 = 0 và nhãn "chưa hiệu chỉnh".

**Lý do**: lớp vùng ngập là thứ duy nhất xã đang có về "hiện tại"; khớp sa bàn với nó làm hai màn hình nói cùng một chuyện.

**Giới hạn**: một s0 chung cho các lưu vực khác nhau (sông Đà Rằng, sông Kỳ Lộ, sông Bàn Thạch). Hiệu chỉnh theo từng đoạn sông
(mỗi đoạn một s0) chính xác hơn; để GĐ2+ cùng nguồn trạm đo (R-12). Lớp vùng ngập của S1 hiện là đa giác tổng hợp nên chỉ số
trùng khớp trên lớp này chỉ minh họa cách làm (spec mục Giả định).

**Đã loại**: để người dùng tự đặt mực nền bằng tay (mỗi người một "0" khác nhau, số không so được); lấy mực nền từ dự báo khí
tượng (không có dữ liệu ở GĐ1).

## R-05 Hiển thị 3D và mặt nước

**Câu hỏi**: vẽ địa hình, mặt nước đổi theo thanh trượt và nhà nổi khối thế nào cho mượt trên laptop văn phòng?

**Quyết định**: dùng chính thư viện bản đồ của bàn trực (MapLibre GL, `web/package.json` khai báo `^6.21.0`), không thêm thư
viện 3D thứ hai.

- **Địa hình**: nguồn `raster-dem` mã hóa Terrarium từ tệp PMTiles trên máy, bật bằng `terrain` với hệ số phóng đại chọn được
  1×, 2×, 3×. Kiểm trên đặc tả kiểu bản đồ ngày 10/12/2026: nguồn `raster-dem` nhận `encoding` là `terrarium`, `mapbox` hoặc
  `custom`; `terrain` có `exaggeration`.
- **Mặt nước**: một nguồn `raster-dem` thứ hai chứa HAND (mã hóa Terrarium, độ phân giải 1/256 m) và một lớp `color-relief`
  trên nguồn đó với biểu thức theo `["elevation"]`: ô có HAND < s tô màu nước, đậm dần theo độ sâu s − HAND; ô còn lại trong
  suốt. Kéo thanh chỉ gọi `setPaintProperty` đổi biểu thức, việc tô chạy trên card đồ họa. Kiểm trên đặc tả ngày 10/12/2026:
  lớp `color-relief` có từ MapLibre GL JS 5.6.0, hỗ trợ biểu thức theo `elevation`, chưa hỗ trợ tô theo dữ liệu đặc trưng
  (không cần).
- **Nhà**: lớp `fill-extrusion` từ ô vuông 8 m × 8 m quanh tọa độ nhà, cao 3,5 m cho nhà một tầng và 7 m cho nhà nhiều tầng,
  màu theo lớp độ sâu và trạng thái hộ của F38; nhà "có thể ngập tới mái" có viền đậm. Hộ chỉ có tâm thôn vẽ bằng lớp
  `circle`.
- **Bóng đổ địa hình**: lớp `hillshade` trên nguồn độ cao, giúp đọc dốc khi nghiêng.
- **Bản 2D**: cùng bản đồ, tắt `terrain`, góc nghiêng 0, nhà vẽ bằng `fill` thay vì `fill-extrusion`. Mặt nước và con số giữ
  nguyên vì lớp `color-relief` chạy cả khi không có địa hình.

**Phải thử trước (T003)**: lớp `color-relief` trên một nguồn khác với nguồn địa hình có phủ đúng lên bề mặt 3D không, và đổi
biểu thức liên tục có giữ được ≥ 45 khung/giây không. Không đạt thì dùng phương án B: tính đường viền vùng ngập theo từng bước
10 cm trong một luồng nền của trình duyệt (thuật toán ô vuông lần đường viền) và vẽ bằng lớp `fill` phủ lên địa hình.

**Đã loại**:

- deck.gl (MIT): vẽ được mặt nước phẳng thật ở cao độ tuyệt đối, đẹp hơn khi nghiêng sát; nhưng thêm một bộ dựng thứ hai,
  tăng gói tải, khó giữ bản 2D giống hệt. Ghi là lựa chọn nâng cấp GĐ2+ nếu phương án phủ mặt nước không đủ thuyết phục.
- three.js trong lớp tùy biến, CesiumJS: nhiều mã tự viết hoặc gói tải hàng megabyte; không cần cho một khu vực cỡ xã.

## R-06 Tính ở máy chủ hay trình duyệt

**Câu hỏi**: con số tính ở đâu để vừa tức thì vừa có một nguồn đúng duy nhất?

**Quyết định**:

- **Máy chủ** (gói mới `backend/src/cuunan/sandbox/`) nạp lưới HAND bằng numpy ở chế độ ánh xạ bộ nhớ (không chép vào RAM),
  gán HAND cho từng hộ, tính sẵn các **đường cong theo bước 10 cm** (diện tích, số nóc nhà ước tính theo ô), tính mực nền, và
  là nguồn đúng cho danh sách theo dõi (bản xem trước và thao tác ghi đều tính lại ở máy chủ, không tin số do trình duyệt
  gửi lên).
- **Trình duyệt** tải một lần danh sách hộ kèm HAND và các đường cong, rồi mỗi lần kéo thanh chỉ tra mảng và tìm nhị phân trên
  danh sách hộ đã sắp theo HAND (O(log n)), nên tính lại nhanh hơn nhiều so với 1 giây.
- Hai bên dùng cùng một quy tắc (HAND ≤ s, làm tròn xuống bước 10 cm). Kiểm thử đầu–cuối so con số trên giao diện với điểm
  `GET /api/sandbox/stage` ở ba mực (T020), để hai cách cài đặt không lệch nhau.

**Lý do**: thanh trượt không phải đợi mạng hay máy chủ; vẫn chỉ có một quy tắc; vị trí hộ đi qua điểm có xác thực (AG6).

**Đã loại**: tính mọi thứ ở máy chủ cho mỗi lần kéo (trễ theo mạng, trái tiêu chí 1 khi máy chủ ở xa); đặt danh sách hộ trong
tệp tĩnh (lộ vị trí người yếu thế, trái AG6).

## R-07 Số nóc nhà khi chưa có sổ hộ

**Quyết định**: dùng lớp số nhà theo ô 200 m của F38. Với mỗi ô, giả định nhà phân bố đều trên phần đất có dữ liệu độ cao;
số nhà ngập ở mực s = số nhà của ô × tỉ lệ ô có HAND ≤ s. Tỉ lệ đọc từ biểu đồ tích lũy HAND của ô, tính một lần lúc nạp.
Tổng các ô cho đường cong "số nóc nhà ước tính" theo bước 10 cm, không giảm theo s. Nhãn "ước tính theo ô 200 m". Khi có sổ
hộ, số hộ lấy từ sổ; số nóc nhà vẫn là ước tính theo ô (hai số có thể khác nhau và giao diện ghi rõ nguồn của từng số).

**Đã loại**: đường viền nhà từ bản đồ mở hay từ ảnh vệ tinh: phủ không đều ở nông thôn, kéo theo câu hỏi giấy phép; F38 cũng
đã loại cho GĐ1 (nghiên cứu F38 mục về lớp số nhà).

## R-08 Danh sách theo dõi mô phỏng và hàng rà soát của F38

**Quyết định**:

- Bản ghi `SimulatedWatch` lưu **mực tuyệt đối** của mô hình (s0 + độ lệch lúc tạo), phiên bản dữ liệu sa bàn và danh sách mã
  hộ được chốt lúc xác nhận. Mực tuyệt đối làm tập hộ không đổi khi mực nền tính lại.
- Hộ được chốt: HAND ≤ mực, trạng thái F38 là "chưa rõ" hoặc "mất liên lạc", **không** nằm trong vùng ngập thật hiện hành
  (các hộ đó đã ở hàng rà soát). Bản xem trước đếm thêm hộ bỏ qua vì đã rõ trạng thái và hộ đã ở hàng rà soát.
- Mỗi xã một bản ghi hiệu lực. Tạo mới khi đã có thì bản cũ chuyển sang hết hiệu lực với lý do "bị thay". Đóng đợt của F38 làm
  bản ghi hết hiệu lực với lý do "đóng đợt".
- Hàng rà soát của F38 hợp hai nguồn: hộ trong vùng ngập thật (như cũ) và hộ trong danh sách theo dõi hiệu lực mà trạng thái
  **hiện tại** vẫn là "chưa rõ" hoặc "mất liên lạc". Thứ tự: mọi dòng vùng ngập thật theo thứ tự của F38, rồi mọi dòng mô
  phỏng theo cùng thứ tự. Một hộ có ở cả hai nguồn thì chỉ hiện dòng vùng ngập thật. Độ phủ chỉ tính trên vùng ngập thật. Chi
  tiết ở `contracts/review-queue-extension.md`.

**Lý do**: hộ "sẽ ngập" cần được gọi trước khi nước tới, nhưng không được chen lên trên những hộ đang ngập; độ phủ là con số
chính của xã nên không được pha số giả định.

**Đã loại**: tạo sự vụ "đi kiểm tra" cho từng hộ (trái tiêu chí 5); cộng dồn nhiều danh sách ở nhiều mực (hàng rà soát phình
ra, không ai biết dòng nào thuộc mực nào); cho cán bộ trực tạo danh sách (đây là quyết định huy động người của xã).

## R-09 Hạ cấp, trợ năng và màn hình nhỏ

**Quyết định**:

- **Chọn chế độ khi mở**: không tạo được ngữ cảnh WebGL → chế độ "không bản đồ" (thanh trượt và bảng số); có
  `prefers-reduced-motion: reduce` hoặc màn hình rộng dưới 768 px → 2D; còn lại → 3D. Người dùng đổi tay được; lựa chọn lưu
  trong bộ nhớ trình duyệt của máy (không phải dữ liệu cá nhân).
- **Đo tốc độ khung hình 5 giây đầu** ở 3D bằng bộ đếm khung hình của trình duyệt; trung vị dưới 30 khung/giây `[Mục tiêu]`
  thì hiện đề nghị chuyển 2D, không tự ép.
- **Thanh trượt** là phần tử thanh trượt gốc của HTML, theo mẫu thanh trượt của hướng dẫn thực hành ARIA: mũi tên ±10 cm,
  Page Up/Page Down ±50 cm, Home/End tới hai đầu, cộng nút "Về mực hiện tại". `aria-valuetext` đọc "cộng 50 xăng-ti-mét,
  khoảng 41 hộ bị ảnh hưởng".
- **Giảm chuyển động**: mặt nước đổi ngay không chuyển tiếp; chọn nhà không bay góc nhìn; không xoay tự động.
- Bảng số là HTML thường, không nằm trong bản đồ, nên trình đọc màn hình đọc được và không phụ thuộc bản đồ dựng được hay không.

## R-10 Ngân sách hiệu năng và kích thước dữ liệu

**Quyết định**:

- Ô địa hình và ô HAND mức zoom 8–12, ô 256 px (mức 12 cỡ 38 m mỗi điểm ảnh ở vĩ độ này, gần độ phân giải gốc); trên mức 12
  thư viện tự phóng ô. Ước tính khoảng 200 ô mỗi lớp `[Mục tiêu]`.
- **Mã hóa không mất dữ liệu**: ô Terrarium phải là PNG (hoặc WebP không mất dữ liệu); nén có mất dữ liệu làm sai giá trị độ
  cao. Script dựng từ chối định dạng có mất dữ liệu.
- Tổng dữ liệu sa bàn trên máy ≤ 80 MB `[Mục tiêu]`; lưới HAND cho máy chủ cỡ 30 MB (14,5 triệu ô × 2 byte) `[Mục tiêu]`, ánh xạ
  bộ nhớ nên gần như không tốn RAM.
- Đo tốc độ khung hình bằng kịch bản Playwright chạy trên laptop demo (xoay, zoom 30 giây; kéo thanh 10 giây), ghi trung vị và
  cấu hình máy vào `specs/040-flood-sandbox-3d/quickstart.md` mục kết quả đo.
- Lớp `fill-extrusion` cho tới 2.000 nhà; không dùng lớp chữ trên nhà (nhãn chỉ ở thẻ khi bấm).

## R-11 Giấy phép công cụ và dữ liệu

| Thứ | Giấy phép | Dùng ở đâu | Trạng thái |
|---|---|---|---|
| WhiteboxTools (phần lõi mở) | MIT | `data/tools/sandbox/` (dựng) | Đã kiểm trên trang mã nguồn 10/12/2026 |
| whitebox (gói Python gọi WhiteboxTools) | MIT | `data/tools/sandbox/` | Đã kiểm trên chỉ mục gói 10/12/2026 |
| rasterio | BSD-3-Clause | `data/tools/sandbox/` | `[S]`, kiểm bằng `tools/check_licenses.py` khi thêm |
| numpy | BSD-3-Clause | `backend/` (đã có trong `uv.lock` qua pyvroom, nay khai báo trực tiếp), `data/tools/` | `[S]` |
| Pillow | MIT-CMU | `data/tools/sandbox/` (ghi ô PNG) | `[S]` |
| go-pmtiles (CLI `pmtiles`) | BSD-3-Clause | Đóng gói ô (đã dùng ở F12) | Theo plan F12 |
| Copernicus DEM GLO-30 | Giấy phép riêng của Copernicus DEM, miễn phí, ghi nguồn | Dữ liệu sa bàn | `[S]`, Vai A đọc nguyên văn (T001) |
| FABDEM | CC BY-NC-SA 4.0 | Chỉ `eval/` (GĐ2+) | Không vào sản phẩm |
| pysheds, RichDEM, TauDEM | GPL | Không dùng | Loại |

Công cụ dựng không nằm trong `backend/` hay `web/` lúc chạy, nhưng vẫn chọn giấy phép dễ dãi để kho mã giữ một chính sách.

## R-12 Bộ nối nguồn độ cao và nguồn mực nền (GĐ2+)

**Quyết định**:

- **Nguồn độ cao**: tệp `data/sandbox/sources.toml` liệt kê nguồn (mã, cách lấy, giấy phép, câu ghi nguồn, độ phân giải, sai
  số); script dựng đọc tệp này nên thêm nguồn mới (dữ liệu đo bằng tia laser, dữ liệu của ngành đo đạc) không cần sửa mã. Danh
  sách giấy phép cho phép nằm cùng tệp và được Vai A duyệt. Ở GĐ1 nguồn duy nhất là GLO-30; nó cũng là "bản giả lập" của bộ
  nối vì cùng giao diện.
- **Nguồn mực nền**: giao diện `StageSource` với hai cài đặt: `FloodLayerCalibration` (R-04, GĐ1) và `SimulatedGauge` (đọc mực
  theo giờ từ tệp kịch bản, nhãn "theo trạm đo (mô phỏng)"). Cài đặt trạm đo thật (đài khí tượng thủy văn, VNDMS) thêm khi có
  quyền truy cập (câu hỏi Q4).

**Lý do**: luật dự án đòi mọi kết nối ra ngoài có bộ nối và bản giả lập, để sản phẩm chạy đủ luồng khi chưa có đối tác.

## Câu hỏi chờ người khác trả lời

| Câu hỏi | Ai trả lời | Ảnh hưởng |
|---|---|---|
| Giấy phép GLO-30 có cho dùng trong sản phẩm dự thi và câu ghi nguồn nguyên văn là gì? | Vai A | Chặn T013 (đóng gói ô) nếu không |
| Sai số độ cao u dùng mặc định bao nhiêu? | Vai A, sau khi đọc tài liệu chất lượng | Độ rộng khoảng sai số |
| Ngưỡng "có thể ngập tới mái" (1,5 m) và ngưỡng trùng khớp (50%) có hợp với cán bộ xã không? | Vai A, hỏi cán bộ xã | Hai ngưỡng hiển thị |
| Có lấy được ranh ngập thật đợt lũ 11/2025 (Copernicus EMSR) để thay lớp tổng hợp không? | Vai E, F22 | Chỉ số trùng khớp có ý nghĩa thật |
