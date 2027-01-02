# Kairos · DESIGN.md

> Nguồn chuẩn về hình thức của bàn trực. Kế thừa bộ nhận diện "sổ sách" từ một dự án trước của Lâm Tiến, chỉnh cho một bàn chỉ huy cứu nạn.
> Giá trị màu nằm ở web/src/design/tokens.json; hai bảng cuối tệp do lệnh sinh ra, không sửa tay.
> Người quyết hướng hình ảnh: Lâm Tiến. Mục "Chưa chốt": không tự quyết.

## 1. Ý tưởng trong một đoạn

Kairos là **sa bàn chỉ huy đêm lũ**. Màn hình là một mặt bàn than ấm. Ở giữa là bản đồ vẽ nét mực, có đường đồng mức mờ và vùng ngập loang màu nước. Thông tin nổi phía trên bằng **tấm kính mờ** (học từ Forecast Center trên motionsites.ai). Khi cần quyết định thì hiện **giấy tờ thật**: phiếu sự vụ xé mép, thẻ lệnh, con dấu "ĐÃ DUYỆT", nhật ký kẻ dòng như sổ cái. Màu chỉ xuất hiện khi mang nghĩa. Mỗi màn chỉ một khoảnh khắc chuyển động, còn lại yên tĩnh.

Thông điệp chạy suốt: **AI đề xuất, con người quyết định.**

## 2. Luật chống "AI slop" (quan trọng nhất)

Lâm Tiến đã chê bản trước vì "rối mắt, rất nhiều chữ, không chuyên nghiệp". Vì vậy:

- **Mỗi màn có một tiêu đề lớn, một hàng tối đa 4 số to, một hành động chính.** Mọi thứ khác ẩn sau một cú bấm.
- **Không** nhãn chữ in hoa đơn cách ở khắp nơi. Chỉ một nhãn nhỏ ở đầu trang. Nhãn khác viết thường.
- **Không** chuỗi "A · B · C · D" trong một dòng. Một dòng nói một ý.
- **Không** chia mọi thứ thành ô đều nhau. Có một vật chính to (bản đồ hoặc tờ phiếu), vật phụ nhỏ hơn rõ rệt.
- **Không** gradient tím xanh, không phát sáng neon, không biểu tượng trang trí vô nghĩa, không emoji.
- Thẻ hàng đợi chỉ có: tên nơi, một dòng trạng thái, số phút chờ viết to. Chi tiết vào tờ phiếu.
- Nút là động từ có kết quả: "Duyệt và điều động", "Giao 3 nhiệm vụ cho 2 đội". Không "Xác nhận", "OK".

## 3. Chế độ sáng và tối

- **Tối "phòng trực đêm" là mặc định** cho bàn trực, điều động, báo cáo, diễn tập. Có nút đổi sáng.
- **Trang người dân theo cài đặt máy** (thường sáng, ngoài trời dễ đọc).
- Tờ giấy thật (phiếu sự vụ, thẻ lệnh) **luôn sáng** ở cả hai chế độ: nó là vật nằm trên bàn.
- Mỗi màu tối có giá trị riêng đã chọn cho nền tối, không đảo màu.

## 4. Màu

Giá trị đầy đủ ở bảng token cuối tệp. Tóm tắt:

| Vai | Tối | Sáng | Luật |
|---|---|---|---|
| Mặt bàn | `#1A1814` | `#F6F2E9` | Không đen hay trắng tuyệt đối |
| Chữ | `#EDE7DA` | `#1F1C17` | |
| Mực tím (hành động) | `#A9A4F0` | `#3F3A8F` | Màu nhấn duy nhất. Cụm từ nghiêng trong tiêu đề, nút chính, tuyến đường đề xuất |
| P1 · Chờ duyệt · P2 · P3 | đỏ · hổ phách · cam · xám | | Chỉ trong thành phần ưu tiên. Luôn kèm hình ghim và chữ, không đứng một mình bằng màu |
| Cấp rủi ro 1–5 | QĐ 18/2021: xanh nhạt, vàng nhạt, cam, đỏ, tím | | Luôn ghi số cấp và loại thiên tai. Thiếu dữ liệu: gạch chéo + "chưa có dữ liệu" |

**Hình ghim bản đồ:** P1 tam giác viền dày (luôn có chữ "P1" ở mọi mức zoom) · Chờ duyệt hình thoi · P2 tròn đặc · P3 tròn rỗng · **Đội là ô vuông** (chỉ đội được dùng hình vuông).

**Luật khoảng cách màu (spec F41):** mọi màu ưu tiên cách mọi cấp rủi ro ΔE2000 ≥ 15; P1 với Chờ duyệt và P1 với P3 ≥ 15; P1 với P2 ≥ 10 kèm khác hình. Áp cho mắt thường và hai dạng mù màu đỏ–lục, ở cả hai chế độ. `--risk-4` và `--p1` đã đạt ≥ 15 ở cả hai chế độ; riêng cam cấp 3 vẫn gần vàng "Chờ duyệt" với người mù màu, nên số cấp luôn viết cạnh màu.

**Tương phản:** chữ ≥ 4,5:1, chữ lớn và thành phần giao diện ≥ 3:1, vòng focus ≥ 3:1.

## 5. Chữ

| Font | Việc |
|---|---|
| **Lora** | Tiêu đề lớn ≥ 32px, số to, mã phiếu. Mỗi tiêu đề có **một cụm nghiêng màu mực tím** ("5 lệnh *chờ chỉ huy duyệt*") |
| **Be Vietnam Pro** | Mọi chữ giao diện, nút, đoạn văn |
| **IBM Plex Mono** | Chỉ giờ, tọa độ, mã băm, số dòng nhật ký. Không làm nhãn trang trí |

Cả ba đủ dấu tiếng Việt. Số thay đổi dùng `tabular-nums`. Tiêu đề `text-wrap: balance`. Tên dài nhất phải không bị cắt: "Phường Bình Kiến (thành phố Tuy Hòa cũ)".

## 6. Khoảng cách và hình khối

- Khoảng cách 4 · 8 · 12 · 16 · 24 · 32. Khoảng giữa nhóm lớn hơn khoảng trong nhóm.
- Bo góc: 16 cho tấm kính và tờ phiếu, 24 cho thanh bên nổi, 999 cho nút và nhãn. Bo lồng nhau: trong = ngoài − padding.
- Bàn trực và thanh icon (H-05) chỉ dùng ba bậc: `radius-frame` 18 px cho góc thả tự do trên bản đồ của khối dính mép (góc dính mép để vuông), `radius-control` 8 px cho nút, ô nhập, dòng danh sách, icon và mục menu, `radius-full` cho nhãn mức, chip, chấm trạng thái và điểm sự vụ. Nút nối liền nhau chỉ bo hai đầu ngoài. Tab, dải trạng thái, vùng ngập và đường kẻ để vuông.
- Tách khối bằng nét 1px. Bóng chỉ cho vật nổi: thanh bên, menu, và giấy nằm trên bàn.

## 7. Vật trang trí (thư mục web/public/decor/)

| Vật | File | Dùng ở |
|---|---|---|
| Vân giấy | `paper-grain-dark.png`, `paper-grain-light.png` | Nền mọi màn, rất nhạt |
| Mép xé cuống phiếu | `receipt-tear-line.svg` | Mép trên tờ phiếu sự vụ, thẻ lệnh |
| Con dấu, mặt nạ mực | `stamp-perforated-frame.svg` (chưa đưa vào web), `stamp-ink-mask.png` (chưa đưa vào web), `seal-hai-nguoi-duyet.svg`, `stamp-ca-truc.svg` (chưa đưa vào web) | "ĐÃ DUYỆT" ở điều động; dấu ca trực ở thanh trên |
| Radar | `radar-dial.svg`, `radar-sweep.svg`, `pin-halo-ring.svg` (chưa đưa vào web) | Quanh ghim P1 đang chọn |
| Sổ cái | `ledger-lines.svg` (chưa đưa vào web), `divider-ledger.svg` (chưa đưa vào web) | Nhật ký quyết định |
| Bản đồ | `compass-atlas.svg`, `compass-rose-full.svg` (chưa đưa vào web), `scale-bar.svg` (chưa đưa vào web), `graticule-pattern.svg` (chưa đưa vào web), `map-fill-patterns.svg` (chưa đưa vào web), `neat-line-frame.svg` (chưa đưa vào web) | Góc bản đồ, atlas, mẫu "chưa có dữ liệu" |
| Vân bảo an | `guilloche-rosette.svg` (chưa đưa vào web), `guilloche-pattern.svg` | Cuống vé mã phiếu người dân, báo cáo in |
| Thước nước, biểu tượng thiên tai | `flood-gauge.svg` (chưa đưa vào web), `icon-lu.svg` (chưa đưa vào web), `icon-mua-lon.svg` (chưa đưa vào web), `icon-sat-lo.svg` (chưa đưa vào web) | Sa bàn, tỉnh |
| Băng dính, kẹp giấy | `tape-strip-*.svg` (chưa đưa vào web), `paperclip-top.svg` (chưa đưa vào web) | Tin gốc kẹp vào phiếu bằng chứng (dùng rất ít) |

Trang trí chỉ lấy từ thế giới giấy tờ, bản đồ, văn phòng. Không ảnh người, không ảnh cảnh lũ. Hoa văn nền không bao giờ làm chữ thân bài tụt dưới 4,5:1.

## 8. Bố cục (đã chọn trên Figma)

- **Khung app:** (đã thay bằng H-05: thanh icon rộng 56 px dính mép trái, cao hết màn, vuông; từ 860 px trở xuống nằm ở đáy) thanh bên **nổi**, bo 24, tách khỏi mép 12px, chỉ icon (có nhãn khi rê chuột), vạch nhỏ bên ngoài đánh dấu mục đang chọn. Thanh trên: tên xã và vai trò bên trái; tìm kiếm, chuông, chế độ vận hành (Online/Offline + `cached`/`live`) bên phải.
- **Toàn ứng dụng (H-06, 2026-12-18, mở rộng H-05 cho mọi màn, hướng tối giản):** thanh icon và dải trạng thái 44 px dính mép trên phải dùng chung cho mọi màn; bỏ chữ tên màn ở góc trái. Kính mờ, vân giấy, bóng đổ và sọc đã làm phẳng ngay trong định nghĩa lớp. Màn có bản đồ (Điều động, Đội, Tỉnh) theo khung của Bàn trực: bản đồ phủ kín, khối dính mép cao vừa nội dung, nút bản đồ gom về góc dưới phải, Chú giải đóng sẵn; từ 860 px trở xuống thành tấm ở nửa dưới. Màn không bản đồ (Báo cáo, Diễn tập) bỏ thẻ, ngăn phần bằng đường kẻ mảnh, cao theo nội dung. Dải "DIỄN TẬP" là vàng đặc dính mép trên, không sọc; phần "Làm mới dữ liệu demo" ngăn bằng viền đỏ nhạt. Atlas cả nước và cổng người dân giữ phong cách riêng, chỉ đưa góc bo về ba token. Ngoài `components/ui/` (shadcn), không component nào dùng giá trị bo góc ngoài ba token.
- **S05 Bàn trực (H-05, thay mô tả cũ ngay sau):** bản đồ phủ hết phần bên phải thanh icon. Hàng đợi dính góc trên trái (348 px, cao vừa nội dung), trạng thái và chi tiết dính góc trên phải (400 px), thanh nút bản đồ dính góc dưới phải; thước tỉ lệ và dòng nguồn ở góc dưới trái không bị che. Không kính mờ, không vân giấy, không mép xé, không bóng đổ. Mẫu: `docs/design/ban-truc-xa-layout-v3.html`.
- **S05 Bàn trực (bản cũ):** bản đồ phủ kín nền làm sân khấu. Trái: tiêu đề lớn + một hàng 4 số. Phải: cột 3 thẻ kính hàng đợi (P1 lên đầu, không bộ lọc nào ẩn được P1 đang mở) và tờ phiếu sự vụ đang chọn với **một nút** "Duyệt và điều động".
- **S07 Điều động:** tiêu đề "5 lệnh *chờ chỉ huy duyệt*", hàng số, đội trong xã dạng ô nhỏ; bản đồ vẽ tuyến đội → sự vụ; cột phải là chồng thẻ lệnh, thẻ đang xét là giấy sáng xé mép với số phút đi rất to. Duyệt xong: con dấu đóng xuống.
- **S08 Thẻ đội (điện thoại):** một tờ thẻ lớn, 4 nút to (Nhận, Đã tới, Đã an toàn, Không tiếp cận được), ≥ 44px.
- **S01/S02 Người dân:** hai tab Gửi yêu cầu / Tra mã phiếu; mã phiếu là cuống vé có vân bảo an; 4 bước trạng thái; nút đỏ "Gọi 112" luôn thấy.
- **S09/S10 Báo cáo và nhật ký:** trái là báo cáo nhanh (tiêu đề, 4 số, một đoạn), phải là sổ cái kẻ dòng có lề đỏ, số dòng, mã băm, dấu tích.
- **S21 Atlas:** 34 tỉnh nét mực, có Hoàng Sa, Trường Sa, Biển Đông; tô cấp rủi ro; bấm Đắk Lắk zoom vào bàn trực. Chân: "Sơ đồ minh họa, không phải bản đồ chính thức".

Mọi danh sách đủ 4 trạng thái: đang tải (skeleton đúng cỡ), trống (nói cần làm gì), lỗi (cách sửa + thử lại), có dữ liệu.

## 9. Chuyển động (mỗi màn một khoảnh khắc)

| Màn | Khoảnh khắc | Thông số |
|---|---|---|
| Bàn trực | Tia quét radar quanh ghim P1 khi có tin mới | 1 vòng / 6 s, tuyến tính; chấm lóe 600 ms |
| Điều động | Con dấu "ĐÃ DUYỆT" | 500 ms `--ease-out`, phóng 1,6 → 1, nghiêng −8° |
| Atlas | Nét bản đồ tự vẽ rồi zoom vào tỉnh | vẽ 1,7 s so le; zoom 700 ms `--ease-in-out` |
| Nhật ký | Dấu tích chạy dọc chuỗi băm khi "Kiểm tra chuỗi" | 40 ms mỗi dòng |
| Tấm kính | Một vệt sáng lướt qua đúng một lần khi mở trang | 900 ms |
| Số liệu | Đếm lên lần đầu | 900 ms `--ease-out` |

Chỉ động `transform`, `opacity`, `clip-path`. Không `transition: all`. Không xuất hiện từ `scale(0)` (nhỏ nhất 0,95). Nhấn nút `scale(0.97)` 160 ms. `prefers-reduced-motion`: mọi thứ hiện thẳng.

## 10. Bản đồ thật

- Nền: **MapLibre GL + PMTiles ngoại tuyến** (Protomaps, dữ liệu OpenStreetMap), Minh làm ở `web/src/components/map/` (PR #47). Đổi màu kiểu "light" của Protomaps sang token `--map-*` ở trên để ra chất nét mực. Ghi công OSM luôn hiện.
- **Goong REST V2** (nhánh `feat/goong-geo` của Minh, ADR-0009, chưa merge): gợi ý địa chỉ tới cấp thôn và thời gian đi đường thật. Chỉ bật khi có mạng và có khóa; mặc định tắt. Giao diện phải có chỗ cho nhãn nguồn `local` / `cached` / `live` cạnh thời gian đi và địa chỉ.
- Khung nhìn mở được ra cả nước, luôn có nhãn Hoàng Sa, Trường Sa; nút đưa về Đắk Lắk luôn có sẵn. Nền chi tiết chỉ có trong Đắk Lắk.

## 11. Bất biến hiển thị (không được phá)

- Chế độ vận hành luôn thấy ở thanh trên. Mọi trường do máy sinh có nhãn `live` / `cached` / `rules`.
- Dữ liệu tổng hợp ghi "mô phỏng"; con số chưa đo ghi "[Mục tiêu]"; chế độ diễn tập có dải "DIỄN TẬP" trên mọi màn.
- Chỉ con người hạ được P1; mọi tác dụng ra ngoài đi qua một bước xác nhận (`ConfirmAction`: tiêu đề là động từ + kết quả, focus đầu ở nút Hủy, Esc hủy, bấm ra ngoài không đóng).
- Chạy OFFLINE: font, icon, bản đồ đều tự host.

## Luật nền
Người chốt: Lâm Tiến · Ngày: 19/12/2026. Luật này thắng mọi mục mô tả cũ phía trên.
1. Tối giản, mỗi thông tin chỉ hiện một chỗ.
2. Khối cao vừa nội dung, dính mép màn hình.
3. Chỉ ba mức bo góc: `radius-frame`, `radius-control`, `radius-full`.
4. Một kiểu bóng mềm `shadow-float` cho khối nổi; không kính mờ, vân nền, chuyển màu.
5. Mỗi lúc chỉ một nút chính màu tím.
6. Tối đa hai họ phông; hiện dùng một: Be Vietnam Pro.
7. Không hiện mã lệnh hay mã nội bộ cho cán bộ trực.
8. Không dùng hộp gợi ý mặc định của trình duyệt.
9. Ký hiệu nào cũng có chữ đi kèm hoặc gợi ý; không chỉ dựa vào màu.

## 12. Hướng đã chốt
- **H-01** · Người chốt: Lâm Tiến · Ngày: 14/12/2026 · Bộ màu "sổ sách" đang dùng trong mã, tối là mặc định; giá trị ở bảng token.
- **H-02** · Người chốt: Lâm Tiến · Ngày: 14/12/2026 · Bản đồ bàn trực mở được ra cả nước, không khóa trong Đắk Lắk.
- **H-03** · Người chốt: Claude (điều phối), Lâm Tiến giao quyền, chưa xem lại · Ngày: 14/12/2026 · Cấp rủi ro 2, 3, 4 dùng #f4efa8, #f5a57b, #811839. Với bộ này cam cấp 3 gần vàng "Chờ duyệt" dưới mắt người mù màu (số đo ở H-14, H-15, H-17), nên số cấp luôn viết cạnh màu. Bộ đạt đủ ngưỡng tìm được ngày 31/12/2026 nằm ở N-02.
- **H-05** · Người chốt: Lâm Tiến · Ngày: 18/12/2026 · Sắp lại Bàn trực theo `docs/design/ban-truc-xa-layout-v3.html`: khối dính mép, cao vừa nội dung, ba bậc bo góc `radius-frame` 18 px, `radius-control` 8 px, `radius-full`; bỏ kính mờ, vân giấy và mép xé ở Bàn trực và thanh icon. Các màn khác giữ nguyên tới khi làm lại.
- **H-07** · Người chốt: Lâm Tiến · Ngày: 19/12/2026 · Phông, bóng, ký hiệu và tên. (1) Cả ứng dụng chỉ dùng Be Vietnam Pro; bỏ Lora và IBM Plex Mono. (2) Khối nổi trên bản đồ và hộp nổi có một kiểu bóng mềm `shadow-float`; nút, dòng danh sách và thẻ không có bóng; vẫn không kính mờ, vân nền, chuyển màu (sửa phần "không bóng đổ" của H-05, H-06). (3) Bản đồ và hàng đợi dùng chung bộ hình: P1 tam giác, chờ duyệt thoi, P2 tròn, P3 vòng rỗng; đội là ô vuông bo nhẹ có hình phương tiện; vùng ngập ghi độ sâu bằng lời. (4) Tên sản phẩm là Kairos; logo tạm dùng hướng B của `design/logo/`, chờ Lâm Tiến xác nhận.
- **H-08** · Người chốt: Lâm Tiến · Ngày: 20/12/2026 · Màn Toàn cảnh 3D (`/toan-canh`, làm Đông Hòa trước, cả tỉnh sau). (1) Cảnh là chính, chữ ít: một số lớn, một thanh tỉ lệ ba mức sâu, một thanh ngày; bấm vào nhà mới hiện thẻ nhỏ. (2) Nắng chiều muộn sau mưa; mái nhà phủ ảnh vệ tinh thật (không có mạng thì màu kem), chỉ nhà ngập được nhuộm màu mức nước; nước trong dần theo độ nông để thấy mặt đất. (3) Cột sáng chỉ dựng ở vị trí chính xác; tin chỉ biết tới xã thì gom thành nhãn theo xã. (4) Giữa hai ngày đo ghi "Nội suy". (5) Cảnh bay chỉ chạy khi bấm "Xem demo", có nhãn Diễn tập và nút Bỏ qua. Màu cảnh nằm ở `web/src/components/province3d/palette.ts`.
- **H-09** · Người chốt: Lâm Tiến · Ngày: 20/12/2026 · Toàn cảnh 3D bản chi tiết (thay ý 2 của H-08). (1) Nhìn xa dùng ảnh vệ tinh; lại gần thì dựng hình nhà, đường, cầu, cỏ, cây đúng vị trí thật, vì ảnh chỉ nét khoảng 0,6 m. Kiểu nhà và số tầng là minh họa và phải ghi rõ. (2) Mức ngập dùng ba bậc xanh, không dùng vàng và đỏ, để đỏ chỉ dành cho nơi kêu cứu. Nhìn xa nhuộm mái, lại gần chỉ còn viền quanh chân nhà. (3) Nước lũ nâu phù sa, phản chiếu trời. (4) Bấm vào nhà có Đường cứu và Chỗ khô; chỗ khô luôn kèm câu cần xác minh tại chỗ. (5) "Nếu nước lên thêm" luôn ghi là giả định, tính lại cả nhà lẫn đường.
- **H-10** · Người chốt: Lâm Tiến · Ngày: 21/12/2026 · (1) Toàn cảnh 3D dùng vật liệu ảnh chụp (Poly Haven, CC0) và cây chụp sẵn từ 64 hướng trong Blender; cả phường dựng sẵn ở nền ngay khi mở, không đợi lại gần. Bụi cây thấp chìm dưới nước thì không vẽ. (2) Thông báo ngắn: một dải gọn rơi từ mép trên, giữa màn; nhiều sự vụ P1 quá hạn gộp thành một thông báo có số đếm và nút "Xem". Cờ quá hạn trong hàng đợi vẫn giữ nguyên.
- **H-11** · Người chốt: Lâm Tiến · Ngày: 21/12/2026 · Bấm một căn nhà ở Toàn cảnh 3D: máy quay hạ xuống trước mặt tiền, nhà xung quanh nhạt đi, cạnh nhà có thước đo và hình người 1,6 m. Mực nước luôn là một khoảng theo mức dữ liệu ("1–2 m", "Từ thắt lưng tới quá đầu người lớn"), không ghi số lẻ. Thẻ có ba cột 20, 22, 26/11 và lối vào nhà (xe, lội, xuồng) kèm "đội cần xác minh". Nhà gần mắt dùng mẫu tự dựng trong Blender; kiểu nhà là minh họa.
- **H-12** · Người chốt: Lâm Tiến · Ngày: 21/12/2026 · Toàn cảnh 3D có ba công cụ, mỗi lúc chỉ mở một, Esc để đóng: khoanh vùng (đếm nhà ngập theo mức), nơi bị cô lập (nhà trong phường mà mọi đường ra đều qua đoạn ngập từ 0,5 m, gồm cả nhà khô, luôn kèm "Đội cần xác minh"), so hai ngày bằng vạch kéo. Hộ cần ưu tiên có biểu tượng tại nhà, chỉ hiện với vai có quyền xem sổ hộ và luôn có nhãn dữ liệu tổng hợp.
- **H-13** · Người chốt: Lâm Tiến (phạm vi và kiểu hình), chi tiết do Claude đề xuất · Ngày: 22/12/2026 · Màn 3D cả nước (`/toan-canh/ca-nuoc`). (1) Lùi ra chỉ hiện vùng ngập, bão và số nơi cần cứu mỗi tỉnh; mưa, sông là lớp bật thêm. (2) Mọi con số cắt theo ranh giới Việt Nam, không theo khung chữ nhật của nguồn. (3) Phần vệ tinh chưa nhìn rõ phủ mờ theo hình đất nước, tan dần khi lại gần; bảng luôn ghi vệ tinh nhìn rõ bao nhiêu phần trăm. (4) Hoàng Sa và Trường Sa luôn có tên, ở mọi mức nhìn xa.
- **H-04** · Người chốt: Claude (điều phối), Lâm Tiến giao quyền, chưa xem lại · Ngày: 15/12/2026 · Thang chữ, khoảng cách, bo góc, bóng và chuyển động theo giá trị đề xuất trong spec F41 (data-model mục 2.2). Mới có trong tệp token, chưa nối vào giao diện.
- **H-14** · Người chốt: Claude tạm chốt, Lâm Tiến chưa xem lại · Ngày: 31/12/2026 · Giữ màu đang dùng cho "Chờ duyệt" (`review`) và rủi ro cấp 3 (`risk-3`) dù khác biệt màu dưới ngưỡng 15 với người mù màu: chế độ sáng 10,90 (thiếu lục) và 13,06 (thiếu đỏ); chế độ tối 10,30 và 12,32. Phân biệt bằng hình thoi kèm chữ ở ca chờ duyệt và số cấp ở vùng rủi ro. Giá trị đề nghị ở N-02.
- **H-15** · Người chốt: Claude tạm chốt, Lâm Tiến chưa xem lại · Ngày: 31/12/2026 · Giữ màu rủi ro cấp 2 và cấp 3 (`risk-2`, `risk-3`) dù với người thiếu sắc tố lục chỉ cách nhau 12,14 ở cả hai chế độ, ngưỡng 15. Phân biệt bằng số cấp viết trên màu. Giá trị đề nghị ở N-02.
- **H-16** · Người chốt: Claude tạm chốt, Lâm Tiến chưa xem lại · Ngày: 31/12/2026 · Giữ màu P1 và P3 ở chế độ tối (`p1`, `p3`) dù chỉ cách nhau 12,09 (thiếu lục) và 14,24 (thiếu đỏ), ngưỡng 15. Phân biệt bằng hình: P1 tam giác viền dày có chữ "P1", P3 tròn rỗng. Chế độ sáng đạt. Giá trị đề nghị ở N-02.
- **H-17** · Người chốt: Claude tạm chốt, Lâm Tiến chưa xem lại · Ngày: 31/12/2026 · Giữ màu P2 và rủi ro cấp 3 ở chế độ tối (`p2`, `risk-3`) dù chỉ cách nhau 13,30 (mắt thường) và 13,51 (thiếu lục), ngưỡng 15. Phân biệt bằng hình tròn đặc của P2 và số cấp ở vùng rủi ro. Chế độ sáng đạt. Giá trị đề nghị ở N-02.
- **H-18** · Người chốt: Claude tạm chốt, Lâm Tiến chưa xem lại · Ngày: 31/12/2026 · Giá trị khởi đầu cho các token chưa màn nào dùng. Trạng thái hộ: chưa rõ và mất liên lạc thuộc họ tím mận, ở lại an toàn và đã sơ tán thuộc họ xanh lục và xanh mòng két, cần hỗ trợ màu nâu vàng, đã kiểm tra màu xám mực. Điểm nguy cơ xã: một sắc nâu đất, năm bậc. Vùng im lặng: gạch chéo 45°, cách 6 px, màu chữ mờ. Tỉnh chưa có dữ liệu: gạch ngược chiều. Màu luôn đi kèm hình hoặc chữ.

## 13. Chưa chốt
- **N-01** · Người quyết: Lâm Tiến · Xác nhận logo Kairos hướng B (đang dùng tạm) hay chọn A, C trong `design/logo/`.
- **N-02** · Người quyết: Lâm Tiến · Đổi `risk-3` thành `#e0a28c` (cả hai chế độ) cùng lúc với `p3` chế độ tối thành `#8d8182`, hay giữ như H-14 đến H-17. Đo trên bản sao tệp token, cả 10 phép đang trượt đều đạt, số thấp nhất 15,07. Hai giá trị phải đổi cùng nhau: chỉ đổi `risk-3` thì `p3` với `risk-3` ở chế độ tối còn 11,69. Cần nhìn bằng mắt xem `#e0a28c` còn đúng "da cam" của Quyết định 18/2021 không, vì nó nhạt và ngả hồng hơn.
- **N-03** · Người quyết: Lâm Tiến · Bộ màu trạng thái hộ, điểm nguy cơ xã và hai họa tiết ở H-18: xem trước khi nối vào bản đồ. Hiện bản đồ vẽ hộ bằng một màu mực và phân biệt bằng hình.
- **N-04** · Người quyết: Lâm Tiến · Màu cho lỗi, cảnh báo, hoàn tất, thông tin (`danger`, `warning`, `success`, `info`), để các chỗ đang mượn màu mức ưu tiên chuyển sang.
- **N-05** · Người quyết: Lâm Tiến · Cho cảnh 3D (`map3d/`, `province3d/palette.ts`) giữ màu viết thẳng thành ngoại lệ ở mục 14, hay đưa về token. Hiện 45 chỗ nằm trong số nợ của `web/scripts/design-baseline.json`.
- **N-06** · Người quyết: Lâm Tiến · Ba chỗ chữ trong mã tìm thấy khi soát ngày 31/12/2026 chưa đạt 4,5:1 nên chưa khai báo ở mục 17 (chưa đo chữ trên nền pha trong suốt): `ok` trên `ok-soft` chế độ sáng 3,80 (thẻ nhỏ kiểu `ok`, `console/marks.tsx`), `on-solid` trên `ok` chế độ sáng 4,47 (nút "Mọi người đã an toàn", `console/field-view.tsx`), `destructive` trên `secondary` chế độ tối 3,94 (nhãn "Mất kết nối", `design/labels.tsx`, chưa màn nào dùng). Đề nghị hai chỗ đầu dùng `ok-ink` (4,56 và 5,37); chỗ thứ ba cần `danger-ink` của N-04, lấy bằng giá trị `p1-ink` thì được 6,84.

## 14. Ngoại lệ
Chưa có.

## 15. Bảng token
### Hướng dẫn chọn token
| Nhóm | Vì sao tách riêng | Dùng ở |
|---|---|---|
| Nền: `background`, `panel`, `card`, `sheet`, `popover`, `chrome` | Phân lớp bằng độ sáng và nét 1 px, không cần bóng | Nền trang, khối, tờ phiếu, hộp nổi |
| Chữ: `ink`, `ink-soft`, `ink-faint` | Ba bậc là đủ phân vai, cả ba đạt 4,5:1 trên nền thường dùng | Chữ chính, chữ phụ, chú thích |
| Nhấn: `primary`, `select`, `ring`, `focus-ring` | Một màu cho hành động nên không lẫn với cảnh báo | Nút chính, mục đang chọn, vòng tiêu điểm |
| Mức ưu tiên: `p1`, `review`, `p2`, `p3` | Người trực phải thấy ca nặng ngay; dùng ở chỗ khác thì màu mất nghĩa | Chỉ ở nhãn mức, ghim, dòng sự vụ, chú giải và bộ lọc mức, luôn kèm hình và chữ. Lỗi, cảnh báo, luật chặn và nút khẩn cấp không dùng nhóm này |
| Trạng thái: `ok`, `destructive`, `emergency` | Tách việc xong, lỗi và nút gọi 112 khỏi mức ưu tiên | Dấu hoàn tất, thao tác xóa, nút "Gọi 112" |
| Cấp rủi ro: `risk-1` đến `risk-5` | Theo tên màu của Quyết định 18/2021, khác thang ưu tiên | Tô tỉnh, luôn ghi số cấp. Chữ trên cấp 1–3 dùng `vnmap-on-risk`, trên cấp 4–5 dùng `vnmap-on-risk-light` |
| Điểm nguy cơ xã: `hazard-1` đến `hazard-5` | Là số 0–1 do hệ thống tính, không phải cấp rủi ro đã công bố, nên không dùng chung thang màu | Tô xã, một sắc, không xanh lá |
| Trạng thái hộ: `household-*` | Hộ chưa rõ không được trông giống hộ an toàn | Điểm hộ trên bản đồ và chú giải, luôn kèm hình |
| Độ sâu: `water-*` | Một sắc xanh đậm dần, không dùng vàng và đỏ | Vùng ngập, luôn ghi độ sâu bằng chữ |
| Nguồn, chế độ: `source-*`, `mode-*` | Nhãn trung thực phải đọc được khi mất màu | Kiểu viền hoặc chấm, luôn kèm chữ |
| Họa tiết: `pattern-*` | "Không có tin" và "chưa có dữ liệu" không phải là an toàn, cũng không phải một cấp | Ô vùng im lặng, tỉnh chưa có dữ liệu |

Các nhóm `hazard`, `household`, `water`, `source`, `mode`, `pattern` mới có giá trị và số đo, chưa xuất ra CSS: `tokens.json` đánh dấu `"css": false`. Nối vào màn nào thì bỏ dấu rồi chạy `pnpm tokens`.

<!-- tokens:start -->
| Token | Sáng | Tối | Tương phản thấp nhất (sáng / tối) | Dùng cho |
|---|---|---|---|---|
| `background` | `#f6f2e9` | `#1a1814` | 15.20 / 14.39 | Nền mặt bàn sau cùng. |
| `panel` | `#fbf8f1` | `#211e1a` | — | Nền thanh bên và bộ điều khiển bản đồ. |
| `card` | `#fffdf8` | `#24211c` | — | Nền thẻ nội dung. |
| `sheet` | `#fffdf8` | `#2a2621` | — | Nền phiếu sự vụ và tờ báo cáo. |
| `popover` | `#fffdf8` | `#2a2621` | — | Nền hộp nổi và bảng chọn. |
| `rule` | `#e2dbcd` | `#3a352e` | — | Đường kẻ nhẹ ngăn các khối. |
| `rule-strong` | `#b9b1a2` | `#5a544a` | — | Đường kẻ đậm cho ranh giới rõ. |
| `input` | `#b9b1a2` | `#4a453d` | — | Viền ô nhập liệu. |
| `chrome` | `#fbf8f1` | `#211e1a` | — | Nền thanh điều hướng và nút tròn. |
| `chrome-foreground` | `#1f1c17` | `#ede7da` | 16.01 / 13.47 | Chữ trên thanh điều hướng. |
| `chrome-muted` | `#4a453d` | `#b9b1a2` | 8.96 / 7.80 | Chữ phụ trên thanh điều hướng. |
| `foreground` | `#1f1c17` | `#ede7da` | 15.20 / 14.39 | Chữ thân bài mặc định. |
| `ink` | `#1f1c17` | `#ede7da` | 13.58 / 11.30 | Chữ chính và nhãn đậm. |
| `ink-soft` | `#4a453d` | `#c4bcad` | 7.60 / 7.39 | Chữ phụ và mô tả ngắn. |
| `ink-faint` | `#6b655a` | `#9a9385` | 4.62 / 4.57 | Chữ mờ cho chú thích nhỏ. |
| `on-solid` | `#fffdf8` | `#1a1814` | 6.14 / 4.77 | Chữ trên nền đặc có màu ưu tiên. |
| `primary` | `#3f3a8f` | `#a9a4f0` | 7.59 / 6.14 | Màu nhấn mực tím cho hành động chính. |
| `primary-foreground` | `#fbf8f1` | `#1a1814` | 8.95 / 7.81 | Chữ trên nền màu nhấn. |
| `select` | `#e6e4f6` | `#2d2a3c` | — | Nền mục đang chọn. |
| `ring` | `#3f3a8f` | `#bab6f5` | 8.49 / 8.48 | Vòng tiêu điểm bàn phím. |
| `focus-ring` | `#3f3a8f` | `#bab6f5` | 8.49 / 8.77 | Vòng tiêu điểm bàn phím theo chủ đề (F41 T036): dày 2 px, lệch 2 px, tương phản ≥ 3:1 với nền, panel, thanh icon. |
| `secondary` | `#ede6d8` | `#2c2822` | — | Nền nút và thẻ phụ. |
| `muted` | `#ede6d8` | `#2c2822` | — | Nền vùng làm mờ. |
| `accent` | `#e6e4f6` | `#2e2a35` | — | Nền nhấn nhẹ cho trạng thái chọn. |
| `p1` | `#b8322b` | `#e0574f` | — | Ghim, nhãn và dòng sự vụ mức P1. Chỉ dùng cho mức ưu tiên. |
| `p1-ink` | `#a3262b` | `#f29a92` | 5.75 / 6.86 | Chữ mức P1 trên nền nhẹ cùng mức. |
| `p1-soft` | `#f6dfdb` | `#3a2220` | — | Nền nhẹ cho mức P1. |
| `p1-solid` | `#a3262b` | `#e0574f` | — | Nền đặc cho mức P1. |
| `review` | `#ddb02c` | `#d9a92e` | — | Dấu và nhãn ca chờ người duyệt. |
| `review-ink` | `#7a5900` | `#e8c35a` | 5.45 / 8.11 | Chữ ca chờ duyệt trên nền nhẹ cùng mức. |
| `review-soft` | `#f6ecc8` | `#352c1a` | — | Nền nhẹ cho ca chờ duyệt. |
| `p2` | `#cf6a1f` | `#db7535` | — | Ghim, nhãn và dòng sự vụ mức P2. |
| `p2-ink` | `#9a4a12` | `#ee9a62` | 4.98 / 6.51 | Chữ mức P2 trên nền nhẹ cùng mức. |
| `p2-soft` | `#f6e2d2` | `#36261b` | — | Nền nhẹ cho mức P2. |
| `p2-solid` | `#9a4a12` | `#db7535` | — | Nền đặc cho mức P2. |
| `p3` | `#6e6a63` | `#8f887c` | — | Ghim, nhãn và dòng sự vụ mức P3. |
| `p3-ink` | `#4a453d` | `#c4bcad` | 7.64 / 7.68 | Chữ mức P3 trên nền nhẹ cùng mức. |
| `p3-soft` | `#ebe6dc` | `#2c2925` | — | Nền nhẹ cho mức P3. |
| `p3-solid` | `#5c574f` | `#a39b8d` | — | Nền đặc cho mức P3. |
| `ok` | `#00866a` | `#3cc79a` | — | Dấu trạng thái hoàn tất và an toàn. |
| `ok-ink` | `#00785e` | `#3cc79a` | 4.56 / 6.40 | Chữ trạng thái hoàn tất. |
| `ok-soft` | `#dcefe7` | `#1b3229` | — | Nền nhẹ cho trạng thái hoàn tất. |
| `destructive` | `#a3262b` | `#e0574f` | — | Màu hành động xóa và lỗi. |
| `emergency` | `#a8231b` | `#a8231b` | — | Nút gọi 112 đỏ đậm cố định hai chế độ. |
| `risk-1` | `#6f9fd0` | `#6f9fd0` | — | Cấp rủi ro thiên tai 1, xanh dương nhạt. |
| `risk-2` | `#f4efa8` | `#f4efa8` | — | Cấp rủi ro thiên tai 2, vàng nhạt. |
| `risk-3` | `#f5a57b` | `#f5a57b` | — | Cấp rủi ro thiên tai 3, da cam. |
| `risk-4` | `#811839` | `#811839` | — | Cấp rủi ro thiên tai 4, đỏ thẫm. |
| `risk-5` | `#7d4596` | `#7d4596` | — | Cấp rủi ro thiên tai 5, tím. |
| `map-incident-none` | `#6b655a` | `#6b655a` | — | Dấu sự vụ chưa phân mức ưu tiên. |
| `map-ink` | `#1a1814` | `#1a1814` | — | Màu chữ và ký hiệu đậm trên sa bàn. |
| `map-label` | `#ede7da` | `#ede7da` | — | Màu nhãn chữ sáng trên sa bàn. |
| `map-primary` | `#a9a4f0` | `#a9a4f0` | — | Màu nhấn tuyến và điểm chính trên sa bàn. |
| `map-route` | `#b9b4ff` | `#b9b4ff` | — | Màu đường điều động trên sa bàn. |
| `map-flood` | `#5689b0` | `#5689b0` | — | Màu vùng ngập trên sa bàn. |
| `map-flood-line` | `#7fb0d6` | `#7fb0d6` | — | Màu viền vùng ngập trên sa bàn. |
| `map-paper` | `#1d1b17` | `#1d1b17` | — | Màu nền giấy của sa bàn. |
| `map-grid` | `#2a2721` | `#2a2721` | — | Màu lưới mảnh của sa bàn. |
| `map-grid-major` | `#38332c` | `#38332c` | — | Màu lưới chính của sa bàn. |
| `map-base-earth` | `#efe9dc` | `#211e1a` | — | Nền đất của bản đồ nền chi tiết, chủ đề sáng. |
| `map-base-water` | `#cfdbe0` | `#1d2a33` | — | Nền nước của bản đồ nền chi tiết, chủ đề sáng. |
| `map-base-buildings` | `#e2dbcc` | `#2b2721` | — | Nền nhà của bản đồ nền chi tiết, chủ đề sáng. |
| `map-base-boundaries` | `#9a9182` | `#6b655a` | — | Ranh giới hành chính của bản đồ nền, chủ đề sáng. |
| `map-base-park` | `#e6e6d6` | `#1f231d` | — | Nền công viên của bản đồ nền, chủ đề sáng. |
| `map-base-park-alt` | `#e3e5d3` | `#20261f` | — | Nền công viên xen kẽ của bản đồ nền, chủ đề sáng. |
| `map-base-wood` | `#e4e5d4` | `#20241e` | — | Nền rừng của bản đồ nền, chủ đề sáng. |
| `map-base-minor` | `#ddd5c5` | `#36322b` | — | Đường nhỏ của bản đồ nền, chủ đề sáng. |
| `map-base-minor-alt` | `#e4ddcf` | `#2f2b25` | — | Đường nhỏ xen kẽ của bản đồ nền, chủ đề sáng. |
| `map-base-major` | `#d2c8b5` | `#4a443a` | — | Đường chính của bản đồ nền, chủ đề sáng. |
| `map-base-highway` | `#c6b9a1` | `#5a5347` | — | Đường cao tốc của bản đồ nền, chủ đề sáng. |
| `map-base-city-label` | `#4a443a` | `#b9b1a2` | — | Nhãn tên thành phố của bản đồ nền, chủ đề sáng. |
| `map-base-subplace-label` | `#6b655a` | `#8f887c` | — | Nhãn tên xã phường của bản đồ nền, chủ đề sáng. |
| `map-base-ocean-label` | `#4f6f84` | `#6f8ea3` | — | Nhãn tên biển của bản đồ nền, chủ đề sáng. |
| `map-paper-light` | `#ece6d9` | `#ece6d9` | — | Nền giấy của sa bàn khi bàn trực ở chế độ sáng. |
| `map-sea` | `#d9e3e6` | `#18232b` | — | Biển phủ khung nhìn cả nước, chủ đề sáng. |
| `map-land` | `#efe9dc` | `#26231e` | — | Đất 34 tỉnh của OCHA ở tầm cả nước, chủ đề sáng. |
| `map-commune-land` | `#efe9dc` | `#24211c` | — | Nền xã Đắk Lắk khi chưa có tệp nền bản đồ, chủ đề sáng. |
| `map-boundary-line` | `#4a443a` | `#ede7da` | — | Nét ranh tỉnh và ranh xã vẽ trên sa bàn, chủ đề sáng. |
| `glass-base` | `#fbf8f1` | `#161411` | — | Màu nền đục của kính khói; globals.css pha độ trong bằng color-mix 93%. |
| `glass-edge-base` | `#1f1c17` | `#fff8eb` | — | Màu đục của viền kính và viền mặt nhám; globals.css pha 10% trong suốt. |
| `highlight-white` | `#ffffff` | `#ffffff` | — | Trắng dùng cho vệt sáng và đường sáng trên mép vật liệu; globals.css pha 4%, 5%, 7%. |
| `vignette-base` | `#000000` | `#000000` | — | Màu bóng tối ở rìa khung bản đồ; globals.css pha 35% trong suốt. |
| `vnmap-mask` | `#000000` | `#000000` | — | Đen đặc cho điểm dừng mặt nạ và vùng khoét của canvas; không theo chủ đề. |
| `vnmap-mask-white` | `#ffffff` | `#ffffff` | — | Trắng đặc cho mặt nạ ảnh tỉnh trong canvas. |
| `vnmap-on-risk` | `#1a1814` | `#1a1814` | 6.37 / 6.37 | Chữ số cấp rủi ro 1–3 trên nền màu cấp của bản đồ toàn quốc. |
| `vnmap-on-risk-light` | `#f4f0e6` | `#f4f0e6` | 5.83 / 5.83 | Chữ số cấp rủi ro 4–5 trên nền màu cấp của bản đồ toàn quốc. |
| `vnmap-pin-ink` | `#fbf8f1` | `#fbf8f1` | — | Chữ quanh nút ghim vẽ trên ảnh địa hình. |
| `vnmap-ink` | `#1f1c17` | `#1f1c17` | — | Mực ấm của viền chữ vẽ trên ảnh và bóng đổ các nút bản đồ. |
| `vnmap-key-stroke` | `#6fa6c8` | `#6fa6c8` | — | Nét ký hiệu thời tiết trong chú giải bản đồ. |
| `vnmap-key-rain` | `#7fa9cf` | `#7fa9cf` | — | Nét ký hiệu mưa trong chú giải bản đồ. |
| `vnmap-cloud-dark` | `#dce4f0` | `#dce4f0` | — | Bóng mây trên lớp thời tiết ở chế độ tối. |
| `vnmap-cloud-light` | `#3a4250` | `#3a4250` | — | Bóng mây trên lớp thời tiết ở chế độ sáng. |
| `vnmap-wave` | `#96c4e2` | `#96c4e2` | — | Nét sóng ngoài khơi trên lớp thời tiết. |
| `vnmap-wind-dark` | `#ece4d4` | `#ece4d4` | — | Vệt gió màu giấy ở chế độ tối. |
| `vnmap-wind-light` | `#787062` | `#787062` | — | Vệt gió màu xám ở chế độ sáng. |
| `vnmap-wind-gust` | `#f0be5c` | `#f0be5c` | — | Vệt gió giật mạnh; khớp nét chú giải ở vietnam-map.css:161. |
| `vnmap-rain` | `#d0e6fa` | `#d0e6fa` | — | Vệt mưa trên lớp thời tiết. |
| `vnmap-halo` | `#ffcd7d` | `#ffcd7d` | — | Vòng quầng mưa to và quầng sáng quanh con trỏ; chú giải pha 45% trong suốt. |
| `vnmap-glow` | `#f2b65a` | `#f2b65a` | — | Quầng sáng vùng mưa vừa trở lên, vẽ bằng ảnh bóng mờ. |
| `vnmap-glow-base` | `#f6f2e9` | `#f6f2e9` | — | Màu quầng sáng khi tỉnh chưa có cấp rủi ro. |
| `atlas-risk-ink` | `#1a1814` | `#1a1814` | 6.37 / 6.37 | Số cấp rủi ro trên ô màu trong bảng atlas. |
| `atlas-badge-white` | `#ffffff` | `#ffffff` | — | Chữ trên nhãn Cấp 4 của atlas. |
| `public-emergency-ink` | `#ffffff` | `#ffffff` | 7.19 / 7.19 | Chữ trên nút gọi 112 của trang người dân. |
| `replay-banner-ink` | `#1a1814` | `#1a1814` | 6.62 / 6.62 | Chữ trên dải chéo báo diễn tập. |
| `replay-banner-stripe` | `#d9a92e` | `#d9a92e` | — | Vạch vàng của dải chéo báo diễn tập. |
| `replay-banner-stripe-deep` | `#c8961f` | `#c8961f` | — | Vạch vàng sẫm của dải chéo báo diễn tập. |
| `overlay-scrim` | `#000000` | `#000000` | — | Lớp phủ tối sau hộp thoại xác nhận. |
| `source-live` | `#00785e` | `#3cc79a` | 5.37 / 7.51 | Nguồn kết quả "live": viền đặc của nhãn nguồn, cùng giá trị với ok-ink. |
| `source-cached` | `#6b655a` | `#9a9385` | 5.68 / 5.26 | Nguồn kết quả "cached": viền liền của nhãn nguồn, cùng giá trị với ink-faint. |
| `source-rules` | `#3f3a8f` | `#a9a4f0` | 9.33 / 7.07 | Nguồn kết quả "rules": viền gạch của nhãn nguồn, cùng giá trị với primary. |
| `mode-online` | `#00866a` | `#3cc79a` | 3.66 / 6.86 | Chấm chế độ trực tuyến, cùng giá trị với ok. Luôn đi kèm chữ. |
| `mode-degraded` | `#4a453d` | `#c4bcad` | 7.65 / 7.77 | Chấm chế độ suy giảm, cùng giá trị với ink-soft. Không dùng màu mức ưu tiên. |
| `mode-offline` | `#6b655a` | `#9a9385` | 4.65 / 4.80 | Chấm chế độ ngoại tuyến, cùng giá trị với ink-faint. Không dùng màu mức ưu tiên. |
| `hazard-1` | `#e3d3c1` | `#4a3a2e` | — | Điểm nguy cơ xã, bậc thấp nhất. Một sắc nâu đất, không xanh lá. |
| `hazard-2` | `#cbb095` | `#6a503c` | — | Điểm nguy cơ xã, bậc 2. |
| `hazard-3` | `#ac8a6a` | `#8d6b50` | — | Điểm nguy cơ xã, bậc 3. |
| `hazard-4` | `#876345` | `#b28c6d` | — | Điểm nguy cơ xã, bậc 4. |
| `hazard-5` | `#5f4029` | `#d8b698` | — | Điểm nguy cơ xã, bậc cao nhất. |
| `household-chua-ro` | `#451c3d` | `#926287` | 12.64 / 3.41 | Hộ chưa rõ tình trạng. Họ tím mận, khác họ xanh của hộ an toàn; luôn kèm hình và chữ. |
| `household-mat-lien-lac` | `#80257b` | `#d476cd` | 7.61 / 5.75 | Hộ mất liên lạc. Họ tím mận, đậm hơn hộ chưa rõ. |
| `household-o-lai-an-toan` | `#00866a` | `#3cc79a` | 4.07 / 7.77 | Hộ ở lại an toàn, cùng giá trị với ok. |
| `household-da-so-tan` | `#3f8c9e` | `#9bddee` | 3.44 / 11.04 | Hộ đã sơ tán. Xanh mòng két, cùng họ với hộ an toàn. |
| `household-can-ho-tro` | `#7b5a24` | `#c8a96a` | 5.64 / 7.38 | Hộ cần hỗ trợ. Nâu vàng, không dùng cam của P2. |
| `household-da-kiem-tra` | `#4a453d` | `#c4bcad` | 8.51 / 8.81 | Hộ đã kiểm tra, cùng giá trị với ink-soft. |
| `water-duoi-0-5m` | `#d2dce1` | `#2e3940` | — | Vùng ngập sâu dưới 0,5 m, bằng map-flood 25% trên panel như chú giải đang hiện. Luôn ghi độ sâu bằng chữ. |
| `water-0-5-1m` | `#adc4d2` | `#3a5061` | — | Vùng ngập sâu 0,5 đến 1 m, bằng map-flood 47% trên panel như chú giải đang hiện. Luôn ghi độ sâu bằng chữ. |
| `water-1-2m` | `#89abc4` | `#466882` | — | Vùng ngập sâu 1 đến 2 m, bằng map-flood 69% trên panel như chú giải đang hiện. Luôn ghi độ sâu bằng chữ. |
| `water-tren-2m` | `#6593b6` | `#517fa3` | — | Vùng ngập sâu trên 2 m, bằng map-flood 91% trên panel như chú giải đang hiện. Luôn ghi độ sâu bằng chữ. |
| `water-line` | `#7fb0d6` | `#7fb0d6` | 7.44 / 7.44 | Đường viền vùng ngập trên nền giấy của bản đồ, cùng giá trị với map-flood-line. |
| `pattern-silent-stroke` | `#6b655a` | `#9a9385` | 5.17 / 5.81 | Nét gạch chéo của ô "vùng im lặng", cùng giá trị với ink-faint. Không đỏ, không cam. |
| `pattern-no-data` | `#8a8273` | `#7a7264` | 3.40 / 3.73 | Nét gạch của tỉnh chưa có dữ liệu, gạch ngược chiều ô im lặng. Luôn kèm chữ "chưa có dữ liệu". |
| `shadow-float` | `0 1px 2px rgb(31 28 23 / 0.06), 0 16px 36px -12px rgb(31 28 23 / 0.22)` | `0 1px 2px rgb(0 0 0 / 0.3), 0 16px 36px -12px rgb(0 0 0 / 0.6)` | — | Bóng mềm duy nhất của khối nổi trên bản đồ và hộp nổi (H-07). |
| `shadow-raised` | `0 1px 2px rgb(31 28 23 / 0.08), 0 18px 36px -18px rgb(31 28 23 / 0.28)` | `none` | — | Bóng cho vật nổi trên mặt bàn: thẻ kính, tờ phiếu, xấp giấy. Chép từ --drop của chủ đề sáng. |
| `shadow-overlay` | `0 10px 15px -3px rgb(0 0 0 / 0.1), 0 4px 6px -4px rgb(0 0 0 / 0.1)` | `none` | — | Bóng cho lớp phủ: hộp chọn và hộp thoại xác nhận. Chép từ bóng đậm nhất đang dùng trong components/ui. |
| `shadow-glass-rim` | `inset 0 1px 0 rgb(255 255 255 / 0.7), inset 0 -1px 0 rgb(31 28 23 / 0.06)` | `inset 0 1px 0 rgb(255 255 255 / 0.12), inset 0 -1px 0 rgb(0 0 0 / 0.45)` | — | Viền sáng và viền tối bên trong mặt kính, chủ đề sáng. |
| `shadow-drop` | `0 1px 2px rgb(31 28 23 / 0.08), 0 18px 36px -18px rgb(31 28 23 / 0.28)` | `0 1px 2px rgb(0 0 0 / 0.35), 0 22px 44px -18px rgb(0 0 0 / 0.7)` | — | Bóng đổ của thẻ kính và tờ phiếu, chủ đề sáng. Giá trị trùng shadow-raised nhưng nhánh tối khác nên giữ token riêng. |
| `shadow-control` | `0 1px 2px rgb(0 0 0 / 0.4)` | `0 1px 2px rgb(0 0 0 / 0.4)` | — | Bóng nhẹ dưới mặt nhám và nút điều khiển bản đồ. |
| `shadow-pin` | `0 1px 3px rgb(0 0 0 / 0.35)` | `0 1px 3px rgb(0 0 0 / 0.35)` | — | Bóng dưới điểm ghim vị trí đang chờ xác nhận. |
<!-- tokens:end -->

## 16. Thang chữ, khoảng cách, bo góc, bóng, chuyển động
Nhóm token không theo chủ đề (nhánh `base`) cộng hai bóng theo chủ đề. Giá trị nằm ở `web/src/design/tokens.json`; bảng dưới do lệnh sinh ra, không sửa tay.
<!-- scale:start -->
| Token | Giá trị | Chỗ dùng |
|---|---|---|
| `text-ui-xs` | `0.75rem` | chưa dùng |
| `text-ui-sm` | `0.8125rem` | chưa dùng |
| `text-ui-base` | `0.875rem` | chưa dùng |
| `text-ui-md` | `0.9375rem` | chưa dùng |
| `text-ui-lg` | `1.0625rem` | chưa dùng |
| `text-ui-xl` | `1.25rem` | chưa dùng |
| `text-ui-2xl` | `1.5rem` | chưa dùng |
| `text-ui-3xl` | `1.875rem` | chưa dùng |
| `leading-tight` | `1.25` | field-view, dispatch-view, incident-detail, citizen-portal |
| `leading-base` | `1.45` | chưa dùng |
| `leading-vi-display` | `1.3` | chưa dùng |
| `space-1` | `4px` | incident-detail, incident-actions, dispatch-view, reports-view |
| `space-2` | `8px` | incident-detail, dispatch-view, incident-actions, reports-view |
| `space-3` | `12px` | dispatch-view, queue, atlas-view, replay-view |
| `space-4` | `16px` | citizen-portal, field-view, reports-view, incident-detail |
| `space-6` | `24px` | incident-detail, citizen-portal, reports-view, dispatch-view |
| `space-8` | `32px` | reports-view, queue, replay-view, select |
| `radius-sm` | `0.45rem` | dispatch-view, province-view, spot-list, tooltip |
| `radius-md` | `0.6rem` | incident-actions, atlas-view, dispatch-view, error-notice |
| `radius-lg` | `0.75rem` | incident-detail, button, select, atlas-view |
| `radius-frame` | `18px` | desk-view, map-legend, incident-map |
| `radius-control` | `8px` | console-shell, queue, incident-actions, incident-detail |
| `radius-full` | `999px` | console-shell, citizen-portal, incident-detail, queue |
| `duration-fast` | `120ms` | vietnam-map |
| `duration-base` | `160ms` | nút bấm (globals.css) |
| `duration-slow` | `240ms` | chưa dùng |
| `duration-theme` | `200ms` | vn-isl-label, incident-detail |
| `ease-out` | `cubic-bezier(0.23, 1, 0.32, 1)` | map-controller, vietnam-map |
| `ease-in-out` | `cubic-bezier(0.77, 0, 0.175, 1)` | map-controller, vietnam-map |
| `pattern-silent-gap` | `6px` | chưa nối |
| `pattern-silent-angle` | `45` | chưa nối |
<!-- scale:end -->

## 17. Bảng tương phản
Bảng chỉ gồm các cặp khai báo ở `web/src/design/contrast-pairs.json`; ba chỗ đã biết chưa đạt nằm ở N-06. Dòng ghi "KHÔNG" là phép còn trượt, đã ghi ở H-14 đến H-17. CI đỏ khi có phép trượt mới hoặc khi một số đo khác số đã ghi trong `web/scripts/design-baseline.json`; cặp chữ và nền trượt thì luôn đỏ.
<!-- contrast:start -->
| Phép | Chủ đề | Mô phỏng | Số đo | Ngưỡng | Kết quả |
|---|---|---|---|---|---|
| ink trên background | light | — | 15.20 | 4.5 | đạt |
| ink trên background | dark | — | 14.39 | 4.5 | đạt |
| ink trên panel | light | — | 16.01 | 4.5 | đạt |
| ink trên panel | dark | — | 13.47 | 4.5 | đạt |
| ink trên card | light | — | 16.70 | 4.5 | đạt |
| ink trên card | dark | — | 13.02 | 4.5 | đạt |
| ink trên sheet | light | — | 16.70 | 4.5 | đạt |
| ink trên sheet | dark | — | 12.19 | 4.5 | đạt |
| ink trên popover | light | — | 16.70 | 4.5 | đạt |
| ink trên popover | dark | — | 12.19 | 4.5 | đạt |
| ink trên secondary | light | — | 13.67 | 4.5 | đạt |
| ink trên secondary | dark | — | 11.89 | 4.5 | đạt |
| ink trên select | light | — | 13.58 | 4.5 | đạt |
| ink trên select | dark | — | 11.30 | 4.5 | đạt |
| ink-soft trên background | light | — | 8.51 | 4.5 | đạt |
| ink-soft trên background | dark | — | 9.41 | 4.5 | đạt |
| ink-soft trên panel | light | — | 8.96 | 4.5 | đạt |
| ink-soft trên panel | dark | — | 8.81 | 4.5 | đạt |
| ink-soft trên card | light | — | 9.35 | 4.5 | đạt |
| ink-soft trên card | dark | — | 8.51 | 4.5 | đạt |
| ink-soft trên sheet | light | — | 9.35 | 4.5 | đạt |
| ink-soft trên sheet | dark | — | 7.97 | 4.5 | đạt |
| ink-soft trên popover | light | — | 9.35 | 4.5 | đạt |
| ink-soft trên popover | dark | — | 7.97 | 4.5 | đạt |
| ink-soft trên secondary | light | — | 7.65 | 4.5 | đạt |
| ink-soft trên secondary | dark | — | 7.77 | 4.5 | đạt |
| ink-soft trên select | light | — | 7.60 | 4.5 | đạt |
| ink-soft trên select | dark | — | 7.39 | 4.5 | đạt |
| ink-faint trên background | light | — | 5.17 | 4.5 | đạt |
| ink-faint trên background | dark | — | 5.81 | 4.5 | đạt |
| ink-faint trên panel | light | — | 5.45 | 4.5 | đạt |
| ink-faint trên panel | dark | — | 5.44 | 4.5 | đạt |
| ink-faint trên card | light | — | 5.68 | 4.5 | đạt |
| ink-faint trên card | dark | — | 5.26 | 4.5 | đạt |
| ink-faint trên sheet | light | — | 5.68 | 4.5 | đạt |
| ink-faint trên sheet | dark | — | 4.93 | 4.5 | đạt |
| ink-faint trên secondary | light | — | 4.65 | 4.5 | đạt |
| ink-faint trên secondary | dark | — | 4.80 | 4.5 | đạt |
| ink-faint trên select | light | — | 4.62 | 4.5 | đạt |
| ink-faint trên select | dark | — | 4.57 | 4.5 | đạt |
| foreground trên background | light | — | 15.20 | 4.5 | đạt |
| foreground trên background | dark | — | 14.39 | 4.5 | đạt |
| primary-foreground trên primary | light | — | 8.95 | 4.5 | đạt |
| primary-foreground trên primary | dark | — | 7.81 | 4.5 | đạt |
| primary trên background | light | — | 8.49 | 4.5 | đạt |
| primary trên background | dark | — | 7.81 | 4.5 | đạt |
| primary trên panel | light | — | 8.95 | 4.5 | đạt |
| primary trên panel | dark | — | 7.31 | 4.5 | đạt |
| primary trên card | light | — | 9.33 | 4.5 | đạt |
| primary trên card | dark | — | 7.07 | 4.5 | đạt |
| primary trên sheet | light | — | 9.33 | 4.5 | đạt |
| primary trên sheet | dark | — | 6.62 | 4.5 | đạt |
| primary trên select | light | — | 7.59 | 4.5 | đạt |
| primary trên select | dark | — | 6.14 | 4.5 | đạt |
| background trên ink | light | — | 15.20 | 4.5 | đạt |
| background trên ink | dark | — | 14.39 | 4.5 | đạt |
| p1-ink trên p1-soft | light | — | 5.75 | 4.5 | đạt |
| p1-ink trên p1-soft | dark | — | 6.86 | 4.5 | đạt |
| review-ink trên review-soft | light | — | 5.45 | 4.5 | đạt |
| review-ink trên review-soft | dark | — | 8.11 | 4.5 | đạt |
| p2-ink trên p2-soft | light | — | 4.98 | 4.5 | đạt |
| p2-ink trên p2-soft | dark | — | 6.51 | 4.5 | đạt |
| p3-ink trên p3-soft | light | — | 7.64 | 4.5 | đạt |
| p3-ink trên p3-soft | dark | — | 7.68 | 4.5 | đạt |
| ok-ink trên ok-soft | light | — | 4.56 | 4.5 | đạt |
| ok-ink trên ok-soft | dark | — | 6.40 | 4.5 | đạt |
| p1-ink trên background | light | — | 6.55 | 4.5 | đạt |
| p1-ink trên background | dark | — | 8.28 | 4.5 | đạt |
| p1-ink trên panel | light | — | 6.90 | 4.5 | đạt |
| p1-ink trên panel | dark | — | 7.76 | 4.5 | đạt |
| p1-ink trên card | light | — | 7.20 | 4.5 | đạt |
| p1-ink trên card | dark | — | 7.49 | 4.5 | đạt |
| p1-ink trên sheet | light | — | 7.20 | 4.5 | đạt |
| p1-ink trên sheet | dark | — | 7.02 | 4.5 | đạt |
| review-ink trên background | light | — | 5.77 | 4.5 | đạt |
| review-ink trên background | dark | — | 10.45 | 4.5 | đạt |
| review-ink trên panel | light | — | 6.08 | 4.5 | đạt |
| review-ink trên panel | dark | — | 9.79 | 4.5 | đạt |
| review-ink trên card | light | — | 6.34 | 4.5 | đạt |
| review-ink trên card | dark | — | 9.46 | 4.5 | đạt |
| review-ink trên sheet | light | — | 6.34 | 4.5 | đạt |
| review-ink trên sheet | dark | — | 8.86 | 4.5 | đạt |
| p2-ink trên background | light | — | 5.59 | 4.5 | đạt |
| p2-ink trên background | dark | — | 7.96 | 4.5 | đạt |
| p2-ink trên panel | light | — | 5.89 | 4.5 | đạt |
| p2-ink trên panel | dark | — | 7.46 | 4.5 | đạt |
| p2-ink trên card | light | — | 6.14 | 4.5 | đạt |
| p2-ink trên card | dark | — | 7.21 | 4.5 | đạt |
| p2-ink trên sheet | light | — | 6.14 | 4.5 | đạt |
| p2-ink trên sheet | dark | — | 6.75 | 4.5 | đạt |
| p3-ink trên background | light | — | 8.51 | 4.5 | đạt |
| p3-ink trên background | dark | — | 9.41 | 4.5 | đạt |
| p3-ink trên panel | light | — | 8.96 | 4.5 | đạt |
| p3-ink trên panel | dark | — | 8.81 | 4.5 | đạt |
| p3-ink trên card | light | — | 9.35 | 4.5 | đạt |
| p3-ink trên card | dark | — | 8.51 | 4.5 | đạt |
| p3-ink trên sheet | light | — | 9.35 | 4.5 | đạt |
| p3-ink trên sheet | dark | — | 7.97 | 4.5 | đạt |
| ok-ink trên background | light | — | 4.88 | 4.5 | đạt |
| ok-ink trên background | dark | — | 8.30 | 4.5 | đạt |
| ok-ink trên panel | light | — | 5.14 | 4.5 | đạt |
| ok-ink trên panel | dark | — | 7.77 | 4.5 | đạt |
| ok-ink trên card | light | — | 5.37 | 4.5 | đạt |
| ok-ink trên card | dark | — | 7.51 | 4.5 | đạt |
| ok-ink trên sheet | light | — | 5.37 | 4.5 | đạt |
| ok-ink trên sheet | dark | — | 7.03 | 4.5 | đạt |
| on-solid trên p1-solid | light | — | 7.20 | 4.5 | đạt |
| on-solid trên p1-solid | dark | — | 4.77 | 4.5 | đạt |
| on-solid trên p2-solid | light | — | 6.14 | 4.5 | đạt |
| on-solid trên p2-solid | dark | — | 5.58 | 4.5 | đạt |
| on-solid trên p3-solid | light | — | 7.05 | 4.5 | đạt |
| on-solid trên p3-solid | dark | — | 6.44 | 4.5 | đạt |
| on-solid trên destructive | light | — | 7.20 | 4.5 | đạt |
| on-solid trên destructive | dark | — | 4.77 | 4.5 | đạt |
| public-emergency-ink trên emergency | light | — | 7.19 | 4.5 | đạt |
| public-emergency-ink trên emergency | dark | — | 7.19 | 4.5 | đạt |
| replay-banner-ink trên replay-banner-stripe | light | — | 8.16 | 4.5 | đạt |
| replay-banner-ink trên replay-banner-stripe | dark | — | 8.16 | 4.5 | đạt |
| replay-banner-ink trên replay-banner-stripe-deep | light | — | 6.62 | 4.5 | đạt |
| replay-banner-ink trên replay-banner-stripe-deep | dark | — | 6.62 | 4.5 | đạt |
| atlas-risk-ink trên risk-1 | light | — | 6.37 | 4.5 | đạt |
| atlas-risk-ink trên risk-1 | dark | — | 6.37 | 4.5 | đạt |
| atlas-risk-ink trên risk-2 | light | — | 14.99 | 4.5 | đạt |
| atlas-risk-ink trên risk-2 | dark | — | 14.99 | 4.5 | đạt |
| atlas-risk-ink trên risk-3 | light | — | 8.91 | 4.5 | đạt |
| atlas-risk-ink trên risk-3 | dark | — | 8.91 | 4.5 | đạt |
| chrome-foreground trên chrome | light | — | 16.01 | 4.5 | đạt |
| chrome-foreground trên chrome | dark | — | 13.47 | 4.5 | đạt |
| chrome-muted trên chrome | light | — | 8.96 | 4.5 | đạt |
| chrome-muted trên chrome | dark | — | 7.80 | 4.5 | đạt |
| ring trên background | light | — | 8.49 | 3 | đạt |
| ring trên background | dark | — | 9.37 | 3 | đạt |
| ring trên panel | light | — | 8.95 | 3 | đạt |
| ring trên panel | dark | — | 8.77 | 3 | đạt |
| ring trên card | light | — | 9.33 | 3 | đạt |
| ring trên card | dark | — | 8.48 | 3 | đạt |
| focus-ring trên background | light | — | 8.49 | 3 | đạt |
| focus-ring trên background | dark | — | 9.37 | 3 | đạt |
| focus-ring trên panel | light | — | 8.95 | 3 | đạt |
| focus-ring trên panel | dark | — | 8.77 | 3 | đạt |
| focus-ring trên chrome | light | — | 8.95 | 3 | đạt |
| focus-ring trên chrome | dark | — | 8.77 | 3 | đạt |
| vnmap-on-risk trên risk-1 | light | — | 6.37 | 4.5 | đạt |
| vnmap-on-risk trên risk-1 | dark | — | 6.37 | 4.5 | đạt |
| vnmap-on-risk trên risk-2 | light | — | 14.99 | 4.5 | đạt |
| vnmap-on-risk trên risk-2 | dark | — | 14.99 | 4.5 | đạt |
| vnmap-on-risk trên risk-3 | light | — | 8.91 | 4.5 | đạt |
| vnmap-on-risk trên risk-3 | dark | — | 8.91 | 4.5 | đạt |
| vnmap-on-risk-light trên risk-4 | light | — | 8.69 | 4.5 | đạt |
| vnmap-on-risk-light trên risk-4 | dark | — | 8.69 | 4.5 | đạt |
| vnmap-on-risk-light trên risk-5 | light | — | 5.83 | 4.5 | đạt |
| vnmap-on-risk-light trên risk-5 | dark | — | 5.83 | 4.5 | đạt |
| mode-online trên secondary | light | — | 3.66 | 3 | đạt |
| mode-online trên secondary | dark | — | 6.86 | 3 | đạt |
| mode-degraded trên secondary | light | — | 7.65 | 3 | đạt |
| mode-degraded trên secondary | dark | — | 7.77 | 3 | đạt |
| mode-offline trên secondary | light | — | 4.65 | 3 | đạt |
| mode-offline trên secondary | dark | — | 4.80 | 3 | đạt |
| source-live trên card | light | — | 5.37 | 3 | đạt |
| source-live trên card | dark | — | 7.51 | 3 | đạt |
| source-cached trên card | light | — | 5.68 | 3 | đạt |
| source-cached trên card | dark | — | 5.26 | 3 | đạt |
| source-rules trên card | light | — | 9.33 | 3 | đạt |
| source-rules trên card | dark | — | 7.07 | 3 | đạt |
| household-chua-ro trên background | light | — | 12.64 | 3 | đạt |
| household-chua-ro trên background | dark | — | 3.65 | 3 | đạt |
| household-chua-ro trên panel | light | — | 13.32 | 3 | đạt |
| household-chua-ro trên panel | dark | — | 3.41 | 3 | đạt |
| household-mat-lien-lac trên background | light | — | 7.61 | 3 | đạt |
| household-mat-lien-lac trên background | dark | — | 6.14 | 3 | đạt |
| household-mat-lien-lac trên panel | light | — | 8.02 | 3 | đạt |
| household-mat-lien-lac trên panel | dark | — | 5.75 | 3 | đạt |
| household-o-lai-an-toan trên background | light | — | 4.07 | 3 | đạt |
| household-o-lai-an-toan trên background | dark | — | 8.30 | 3 | đạt |
| household-o-lai-an-toan trên panel | light | — | 4.29 | 3 | đạt |
| household-o-lai-an-toan trên panel | dark | — | 7.77 | 3 | đạt |
| household-da-so-tan trên background | light | — | 3.44 | 3 | đạt |
| household-da-so-tan trên background | dark | — | 11.79 | 3 | đạt |
| household-da-so-tan trên panel | light | — | 3.63 | 3 | đạt |
| household-da-so-tan trên panel | dark | — | 11.04 | 3 | đạt |
| household-can-ho-tro trên background | light | — | 5.64 | 3 | đạt |
| household-can-ho-tro trên background | dark | — | 7.88 | 3 | đạt |
| household-can-ho-tro trên panel | light | — | 5.95 | 3 | đạt |
| household-can-ho-tro trên panel | dark | — | 7.38 | 3 | đạt |
| household-da-kiem-tra trên background | light | — | 8.51 | 3 | đạt |
| household-da-kiem-tra trên background | dark | — | 9.41 | 3 | đạt |
| household-da-kiem-tra trên panel | light | — | 8.96 | 3 | đạt |
| household-da-kiem-tra trên panel | dark | — | 8.81 | 3 | đạt |
| water-line trên map-paper | light | — | 7.44 | 3 | đạt |
| water-line trên map-paper | dark | — | 7.44 | 3 | đạt |
| pattern-silent-stroke trên background | light | — | 5.17 | 3 | đạt |
| pattern-silent-stroke trên background | dark | — | 5.81 | 3 | đạt |
| pattern-no-data trên background | light | — | 3.40 | 3 | đạt |
| pattern-no-data trên background | dark | — | 3.73 | 3 | đạt |
| p1 ↔ p2 | light | mắt thường | 20.89 | 10 | đạt |
| p1 ↔ p2 | light | thiếu lục | 20.04 | 10 | đạt |
| p1 ↔ p2 | light | thiếu đỏ | 21.89 | 10 | đạt |
| p1 ↔ review | light | mắt thường | 46.07 | 15 | đạt |
| p1 ↔ review | light | thiếu lục | 37.66 | 15 | đạt |
| p1 ↔ review | light | thiếu đỏ | 46.94 | 15 | đạt |
| p1 ↔ p3 | light | mắt thường | 26.51 | 15 | đạt |
| p1 ↔ p3 | light | thiếu lục | 15.25 | 15 | đạt |
| p1 ↔ p3 | light | thiếu đỏ | 16.15 | 15 | đạt |
| p1 ↔ risk-1 | light | mắt thường | 48.38 | 15 | đạt |
| p1 ↔ risk-1 | light | thiếu lục | 46.67 | 15 | đạt |
| p1 ↔ risk-1 | light | thiếu đỏ | 48.45 | 15 | đạt |
| p1 ↔ risk-2 | light | mắt thường | 56.45 | 15 | đạt |
| p1 ↔ risk-2 | light | thiếu lục | 46.19 | 15 | đạt |
| p1 ↔ risk-2 | light | thiếu đỏ | 57.99 | 15 | đạt |
| p1 ↔ risk-3 | light | mắt thường | 31.90 | 15 | đạt |
| p1 ↔ risk-3 | light | thiếu lục | 35.38 | 15 | đạt |
| p1 ↔ risk-3 | light | thiếu đỏ | 42.59 | 15 | đạt |
| p1 ↔ risk-4 | light | mắt thường | 18.14 | 15 | đạt |
| p1 ↔ risk-4 | light | thiếu lục | 20.43 | 15 | đạt |
| p1 ↔ risk-4 | light | thiếu đỏ | 24.42 | 15 | đạt |
| p1 ↔ risk-5 | light | mắt thường | 32.85 | 15 | đạt |
| p1 ↔ risk-5 | light | thiếu lục | 40.80 | 15 | đạt |
| p1 ↔ risk-5 | light | thiếu đỏ | 37.03 | 15 | đạt |
| review ↔ risk-1 | light | mắt thường | 53.48 | 15 | đạt |
| review ↔ risk-1 | light | thiếu lục | 51.55 | 15 | đạt |
| review ↔ risk-1 | light | thiếu đỏ | 48.06 | 15 | đạt |
| review ↔ risk-2 | light | mắt thường | 19.03 | 15 | đạt |
| review ↔ risk-2 | light | thiếu lục | 16.04 | 15 | đạt |
| review ↔ risk-2 | light | thiếu đỏ | 17.90 | 15 | đạt |
| review ↔ risk-3 | light | mắt thường | 21.80 | 15 | đạt |
| review ↔ risk-3 | light | thiếu lục | 10.90 | 15 | KHÔNG |
| review ↔ risk-3 | light | thiếu đỏ | 13.06 | 15 | KHÔNG |
| review ↔ risk-4 | light | mắt thường | 63.71 | 15 | đạt |
| review ↔ risk-4 | light | thiếu lục | 59.07 | 15 | đạt |
| review ↔ risk-4 | light | thiếu đỏ | 63.92 | 15 | đạt |
| review ↔ risk-5 | light | mắt thường | 66.94 | 15 | đạt |
| review ↔ risk-5 | light | thiếu lục | 61.82 | 15 | đạt |
| review ↔ risk-5 | light | thiếu đỏ | 63.04 | 15 | đạt |
| p2 ↔ risk-1 | light | mắt thường | 44.82 | 15 | đạt |
| p2 ↔ risk-1 | light | thiếu lục | 47.66 | 15 | đạt |
| p2 ↔ risk-1 | light | thiếu đỏ | 46.77 | 15 | đạt |
| p2 ↔ risk-2 | light | mắt thường | 39.48 | 15 | đạt |
| p2 ↔ risk-2 | light | thiếu lục | 28.70 | 15 | đạt |
| p2 ↔ risk-2 | light | thiếu đỏ | 34.96 | 15 | đạt |
| p2 ↔ risk-3 | light | mắt thường | 17.24 | 15 | đạt |
| p2 ↔ risk-3 | light | thiếu lục | 17.57 | 15 | đạt |
| p2 ↔ risk-3 | light | thiếu đỏ | 21.29 | 15 | đạt |
| p2 ↔ risk-4 | light | mắt thường | 37.31 | 15 | đạt |
| p2 ↔ risk-4 | light | thiếu lục | 37.45 | 15 | đạt |
| p2 ↔ risk-4 | light | thiếu đỏ | 43.12 | 15 | đạt |
| p2 ↔ risk-5 | light | mắt thường | 46.91 | 15 | đạt |
| p2 ↔ risk-5 | light | thiếu lục | 51.39 | 15 | đạt |
| p2 ↔ risk-5 | light | thiếu đỏ | 50.47 | 15 | đạt |
| p3 ↔ risk-1 | light | mắt thường | 29.56 | 15 | đạt |
| p3 ↔ risk-1 | light | thiếu lục | 29.74 | 15 | đạt |
| p3 ↔ risk-1 | light | thiếu đỏ | 30.36 | 15 | đạt |
| p3 ↔ risk-2 | light | mắt thường | 41.53 | 15 | đạt |
| p3 ↔ risk-2 | light | thiếu lục | 41.24 | 15 | đạt |
| p3 ↔ risk-2 | light | thiếu đỏ | 41.08 | 15 | đạt |
| p3 ↔ risk-3 | light | mắt thường | 33.36 | 15 | đạt |
| p3 ↔ risk-3 | light | thiếu lục | 30.92 | 15 | đạt |
| p3 ↔ risk-3 | light | thiếu đỏ | 26.69 | 15 | đạt |
| p3 ↔ risk-4 | light | mắt thường | 29.39 | 15 | đạt |
| p3 ↔ risk-4 | light | thiếu lục | 18.40 | 15 | đạt |
| p3 ↔ risk-4 | light | thiếu đỏ | 26.96 | 15 | đạt |
| p3 ↔ risk-5 | light | mắt thường | 29.80 | 15 | đạt |
| p3 ↔ risk-5 | light | thiếu lục | 26.42 | 15 | đạt |
| p3 ↔ risk-5 | light | thiếu đỏ | 28.46 | 15 | đạt |
| risk-1 ↔ risk-2 | light | mắt thường | 48.87 | 15 | đạt |
| risk-1 ↔ risk-2 | light | thiếu lục | 48.48 | 15 | đạt |
| risk-1 ↔ risk-2 | light | thiếu đỏ | 45.27 | 15 | đạt |
| risk-2 ↔ risk-3 | light | mắt thường | 28.16 | 15 | đạt |
| risk-2 ↔ risk-3 | light | thiếu lục | 12.14 | 15 | KHÔNG |
| risk-2 ↔ risk-3 | light | thiếu đỏ | 15.86 | 15 | đạt |
| risk-3 ↔ risk-4 | light | mắt thường | 50.71 | 15 | đạt |
| risk-3 ↔ risk-4 | light | thiếu lục | 55.78 | 15 | đạt |
| risk-3 ↔ risk-4 | light | thiếu đỏ | 57.57 | 15 | đạt |
| risk-4 ↔ risk-5 | light | mắt thường | 22.71 | 15 | đạt |
| risk-4 ↔ risk-5 | light | thiếu lục | 23.84 | 15 | đạt |
| risk-4 ↔ risk-5 | light | thiếu đỏ | 19.77 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | light | mắt thường | 49.51 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | light | thiếu lục | 18.29 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | light | thiếu đỏ | 33.85 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | light | mắt thường | 49.08 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | light | thiếu lục | 27.86 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | light | thiếu đỏ | 33.91 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | light | mắt thường | 47.40 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | light | thiếu lục | 15.66 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | light | thiếu đỏ | 36.30 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | light | mắt thường | 41.37 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | light | thiếu lục | 19.00 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | light | thiếu đỏ | 28.58 | 15 | đạt |
| p1 ↔ p2 | dark | mắt thường | 16.20 | 10 | đạt |
| p1 ↔ p2 | dark | thiếu lục | 10.55 | 10 | đạt |
| p1 ↔ p2 | dark | thiếu đỏ | 15.05 | 10 | đạt |
| p1 ↔ review | dark | mắt thường | 38.17 | 15 | đạt |
| p1 ↔ review | dark | thiếu lục | 21.55 | 15 | đạt |
| p1 ↔ review | dark | thiếu đỏ | 29.68 | 15 | đạt |
| p1 ↔ p3 | dark | mắt thường | 26.40 | 15 | đạt |
| p1 ↔ p3 | dark | thiếu lục | 12.09 | 15 | KHÔNG |
| p1 ↔ p3 | dark | thiếu đỏ | 14.24 | 15 | KHÔNG |
| p1 ↔ risk-1 | dark | mắt thường | 43.84 | 15 | đạt |
| p1 ↔ risk-1 | dark | thiếu lục | 40.66 | 15 | đạt |
| p1 ↔ risk-1 | dark | thiếu đỏ | 37.83 | 15 | đạt |
| p1 ↔ risk-2 | dark | mắt thường | 48.76 | 15 | đạt |
| p1 ↔ risk-2 | dark | thiếu lục | 30.91 | 15 | đạt |
| p1 ↔ risk-2 | dark | thiếu đỏ | 40.35 | 15 | đạt |
| p1 ↔ risk-3 | dark | mắt thường | 21.13 | 15 | đạt |
| p1 ↔ risk-3 | dark | thiếu lục | 19.24 | 15 | đạt |
| p1 ↔ risk-3 | dark | thiếu đỏ | 25.51 | 15 | đạt |
| p1 ↔ risk-4 | dark | mắt thường | 27.29 | 15 | đạt |
| p1 ↔ risk-4 | dark | thiếu lục | 30.43 | 15 | đạt |
| p1 ↔ risk-4 | dark | thiếu đỏ | 31.10 | 15 | đạt |
| p1 ↔ risk-5 | dark | mắt thường | 35.07 | 15 | đạt |
| p1 ↔ risk-5 | dark | thiếu lục | 42.99 | 15 | đạt |
| p1 ↔ risk-5 | dark | thiếu đỏ | 36.62 | 15 | đạt |
| review ↔ risk-1 | dark | mắt thường | 46.27 | 15 | đạt |
| review ↔ risk-1 | dark | thiếu lục | 50.78 | 15 | đạt |
| review ↔ risk-1 | dark | thiếu đỏ | 47.46 | 15 | đạt |
| review ↔ risk-2 | dark | mắt thường | 20.41 | 15 | đạt |
| review ↔ risk-2 | dark | thiếu lục | 16.86 | 15 | đạt |
| review ↔ risk-2 | dark | thiếu đỏ | 18.99 | 15 | đạt |
| review ↔ risk-3 | dark | mắt thường | 20.37 | 15 | đạt |
| review ↔ risk-3 | dark | thiếu lục | 10.30 | 15 | KHÔNG |
| review ↔ risk-3 | dark | thiếu đỏ | 12.32 | 15 | KHÔNG |
| review ↔ risk-4 | dark | mắt thường | 61.19 | 15 | đạt |
| review ↔ risk-4 | dark | thiếu lục | 56.52 | 15 | đạt |
| review ↔ risk-4 | dark | thiếu đỏ | 61.29 | 15 | đạt |
| review ↔ risk-5 | dark | mắt thường | 64.89 | 15 | đạt |
| review ↔ risk-5 | dark | thiếu lục | 60.62 | 15 | đạt |
| review ↔ risk-5 | dark | thiếu đỏ | 61.72 | 15 | đạt |
| p2 ↔ risk-1 | dark | mắt thường | 43.64 | 15 | đạt |
| p2 ↔ risk-1 | dark | thiếu lục | 46.63 | 15 | đạt |
| p2 ↔ risk-1 | dark | thiếu đỏ | 44.33 | 15 | đạt |
| p2 ↔ risk-2 | dark | mắt thường | 37.32 | 15 | đạt |
| p2 ↔ risk-2 | dark | thiếu lục | 24.79 | 15 | đạt |
| p2 ↔ risk-2 | dark | thiếu đỏ | 30.49 | 15 | đạt |
| p2 ↔ risk-3 | dark | mắt thường | 13.30 | 15 | KHÔNG |
| p2 ↔ risk-3 | dark | thiếu lục | 13.51 | 15 | KHÔNG |
| p2 ↔ risk-3 | dark | thiếu đỏ | 16.42 | 15 | đạt |
| p2 ↔ risk-4 | dark | mắt thường | 39.26 | 15 | đạt |
| p2 ↔ risk-4 | dark | thiếu lục | 40.61 | 15 | đạt |
| p2 ↔ risk-4 | dark | thiếu đỏ | 44.97 | 15 | đạt |
| p2 ↔ risk-5 | dark | mắt thường | 47.04 | 15 | đạt |
| p2 ↔ risk-5 | dark | thiếu lục | 52.38 | 15 | đạt |
| p2 ↔ risk-5 | dark | thiếu đỏ | 50.54 | 15 | đạt |
| p3 ↔ risk-1 | dark | mắt thường | 26.90 | 15 | đạt |
| p3 ↔ risk-1 | dark | thiếu lục | 27.99 | 15 | đạt |
| p3 ↔ risk-1 | dark | thiếu đỏ | 26.84 | 15 | đạt |
| p3 ↔ risk-2 | dark | mắt thường | 30.74 | 15 | đạt |
| p3 ↔ risk-2 | dark | thiếu lục | 30.11 | 15 | đạt |
| p3 ↔ risk-2 | dark | thiếu đỏ | 30.18 | 15 | đạt |
| p3 ↔ risk-3 | dark | mắt thường | 24.20 | 15 | đạt |
| p3 ↔ risk-3 | dark | thiếu lục | 20.13 | 15 | đạt |
| p3 ↔ risk-3 | dark | thiếu đỏ | 16.06 | 15 | đạt |
| p3 ↔ risk-4 | dark | mắt thường | 37.29 | 15 | đạt |
| p3 ↔ risk-4 | dark | thiếu lục | 30.78 | 15 | đạt |
| p3 ↔ risk-4 | dark | thiếu đỏ | 38.22 | 15 | đạt |
| p3 ↔ risk-5 | dark | mắt thường | 36.35 | 15 | đạt |
| p3 ↔ risk-5 | dark | thiếu lục | 33.96 | 15 | đạt |
| p3 ↔ risk-5 | dark | thiếu đỏ | 35.84 | 15 | đạt |
| risk-1 ↔ risk-2 | dark | mắt thường | 48.87 | 15 | đạt |
| risk-1 ↔ risk-2 | dark | thiếu lục | 48.48 | 15 | đạt |
| risk-1 ↔ risk-2 | dark | thiếu đỏ | 45.27 | 15 | đạt |
| risk-2 ↔ risk-3 | dark | mắt thường | 28.16 | 15 | đạt |
| risk-2 ↔ risk-3 | dark | thiếu lục | 12.14 | 15 | KHÔNG |
| risk-2 ↔ risk-3 | dark | thiếu đỏ | 15.86 | 15 | đạt |
| risk-3 ↔ risk-4 | dark | mắt thường | 50.71 | 15 | đạt |
| risk-3 ↔ risk-4 | dark | thiếu lục | 55.78 | 15 | đạt |
| risk-3 ↔ risk-4 | dark | thiếu đỏ | 57.57 | 15 | đạt |
| risk-4 ↔ risk-5 | dark | mắt thường | 22.71 | 15 | đạt |
| risk-4 ↔ risk-5 | dark | thiếu lục | 23.84 | 15 | đạt |
| risk-4 ↔ risk-5 | dark | thiếu đỏ | 19.77 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | dark | mắt thường | 49.90 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | dark | thiếu lục | 18.92 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan | dark | thiếu đỏ | 35.38 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | dark | mắt thường | 47.22 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | dark | thiếu lục | 28.41 | 15 | đạt |
| household-chua-ro ↔ household-da-so-tan | dark | thiếu đỏ | 33.18 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | dark | mắt thường | 48.98 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | dark | thiếu lục | 18.98 | 15 | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan | dark | thiếu đỏ | 37.35 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | dark | mắt thường | 37.04 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | dark | thiếu lục | 15.83 | 15 | đạt |
| household-mat-lien-lac ↔ household-da-so-tan | dark | thiếu đỏ | 23.99 | 15 | đạt |
| household-chua-ro ↔ household-o-lai-an-toan: chênh sắc | light | — | 164° | 60° | đạt |
| household-chua-ro ↔ household-da-so-tan: chênh sắc | light | — | 120° | 60° | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan: chênh sắc | light | — | 159° | 60° | đạt |
| household-mat-lien-lac ↔ household-da-so-tan: chênh sắc | light | — | 115° | 60° | đạt |
| household-chua-ro ↔ household-o-lai-an-toan: chênh sắc | dark | — | 168° | 60° | đạt |
| household-chua-ro ↔ household-da-so-tan: chênh sắc | dark | — | 120° | 60° | đạt |
| household-mat-lien-lac ↔ household-o-lai-an-toan: chênh sắc | dark | — | 163° | 60° | đạt |
| household-mat-lien-lac ↔ household-da-so-tan: chênh sắc | dark | — | 114° | 60° | đạt |
| background không tuyền sắc | light | — | #f6f2e9 | ≠ #000000, ≠ #ffffff | đạt |
| panel không tuyền sắc | light | — | #fbf8f1 | ≠ #000000, ≠ #ffffff | đạt |
| chrome không tuyền sắc | light | — | #fbf8f1 | ≠ #000000, ≠ #ffffff | đạt |
| background không tuyền sắc | dark | — | #1a1814 | ≠ #000000, ≠ #ffffff | đạt |
| panel không tuyền sắc | dark | — | #211e1a | ≠ #000000, ≠ #ffffff | đạt |
| chrome không tuyền sắc | dark | — | #211e1a | ≠ #000000, ≠ #ffffff | đạt |
| primary: tối < sáng | light ↔ dark | — | 0.11 < 0.14 | < 0.14 | đạt |
<!-- contrast:end -->
