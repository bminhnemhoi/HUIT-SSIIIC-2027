# Sắp lại layout màn Bàn trực xã (H-05)

Bản mô tả gốc cho lần sắp lại màn Bàn trực xã, kèm file mẫu `ban-truc-xa-layout-v3.html` cùng thư mục. File mẫu là chuẩn về bố cục, góc bo và cách bấm; màu, chữ và dữ liệu theo repo. Quyết định bền vững ghi ở mục H-05 của `DESIGN.md`.

Đây là việc sắp lại giao diện. Dữ liệu, API và logic nghiệp vụ giữ nguyên.

## Bối cảnh

- Người dùng là cán bộ trực xã mùa lũ, ngồi trước màn hình lớn, thường vào ban đêm, có lúc mất mạng.
- Việc lặp lại: xem nơi nào gấp nhất, gọi lại xác minh, ghi kết quả, sang nơi kế tiếp.
- Bản cũ rối: panel cao hết màn dù ít nội dung, một con số hiện ở nhiều chỗ, nút rải khắp bản đồ, panel che hơn nửa màn hình.
- Giữ phong cách đã duyệt: nâu ấm, chữ có chân cho tên và số lớn, tím nhạt cho thứ đang chọn.

## Bố cục

Bản đồ phủ hết phần bên phải thanh icon. Các khối đè lên bản đồ, dính sát mép màn hình, cao vừa đủ nội dung, chỉ cuộn khi vượt chiều cao tối đa.

| Khối | Vị trí | Kích thước |
|---|---|---|
| Thanh icon | mép trái, cao hết màn hình | rộng 56px |
| Hàng đợi | góc trên trái, sát thanh icon | rộng 348px, cao tối đa 100% trừ 44px |
| Trạng thái và chi tiết | góc trên phải | rộng 400px, cao tối đa 100% trừ 56px |
| Nút bản đồ | góc dưới phải | cao 40px |
| Thước tỉ lệ, nguồn bản đồ | góc dưới trái | không khối nào được che |

**Hàng đợi**, từ trên xuống:

1. Một dòng tiêu đề: "1 nơi cần cứu *ngay lúc này*". Khi không còn P1: "Không còn nơi cần cứu ngay".
2. Chip lọc theo mức, ẩn mức có 0 sự vụ. Cuối hàng là kính lúp; bấm thì ô tìm thế chỗ các chip.
3. Danh sách: ký hiệu mức, tên, "số người, việc cần", thời gian chờ. Giữ thứ tự sắp xếp hiện có.
4. Một dòng số liệu: tin nhận, đội đang đi, đã an toàn. Bấm "đã an toàn" thì lọc riêng nhóm đó.

**Trạng thái và chi tiết**, từ trên xuống:

1. Dải 44px: Offline/Online, số nhật ký, giờ, menu tài khoản. Luôn hiện.
2. Mức, trạng thái, thời gian chờ, nút đóng.
3. Tên, mã, tên cũ.
4. Số người thật lớn, bên cạnh là tình trạng và nội dung tin.
5. Ba tab Lý do, Bằng chứng, Nhật ký. Mặc định đóng; bấm để mở, bấm lại để đóng.
6. Ba nút Gọi lại, Ghim vị trí, Đổi mức. Form chỉ bung khi bấm, mỗi lúc một form hoặc một tab.

Không chọn sự vụ nào thì chỉ còn dải trạng thái.

## Khối cũ đi về đâu

| Khối cũ | Thành ra |
|---|---|
| "Bàn trực xã, Cán bộ trực xã, danh tính demo" ở góc trái | Bỏ. Nhãn "danh tính demo" chuyển vào menu tài khoản |
| Thẻ "Ca trực hiện tại" | Gộp vào hàng đợi: một dòng tiêu đề và một dòng số liệu |
| Số "sự vụ mở", "2 / 2 sự vụ" | Bỏ khỏi mắt nhìn (chip đã nói đủ) |
| Nhãn `rules` | Chuyển vào tab Lý do |
| Thanh "Khẩn cấp" | Chuyển vào tab Lý do, cạnh bảng điểm |
| Nút phóng to, thu nhỏ, toàn màn hình, Mở rộng, Chú giải | Gom vào một thanh ở góc dưới phải |
| Bảng chú giải | Mặc định đóng, mở ngay trên thanh nút, giữ đủ các mục |
| Nút "Phím tắt" | Thành icon ở cuối thanh icon |

## Luật bo góc

Chỉ dùng ba token, không viết số bo góc riêng lẻ trong component.

| Bậc | Giá trị | Dùng cho |
|---|---|---|
| Khung (`radius-frame`) | 18px, chỉ ở góc thả tự do trên bản đồ | Hàng đợi bo góc dưới phải, chi tiết bo góc dưới trái, thanh nút và chú giải bo góc trên trái. Góc dính mép để vuông |
| Nút (`radius-control`) | 8px | Nút, ô nhập, dòng danh sách, icon trong thanh, mục menu |
| Tròn (`rounded-full`) | tròn hẳn | Nhãn mức, chip, chấm trạng thái, điểm sự vụ, logo, thông báo ngắn, thanh đo |

- Nút nối liền nhau chỉ bo hai đầu ngoài, chỗ nối để vuông.
- Tab, dải trạng thái, vùng ngập và đường kẻ để vuông.
- Đội cứu hộ trên bản đồ là ô vuông, sự vụ là viên tròn.
- Không bóng đổ, kính mờ, vân nền hay chuyển màu.

## Màu và chữ

- Dùng token màu và font của repo; mã màu trong file mẫu chỉ là màu đo từ ảnh.
- Mỗi lúc chỉ một nút tím đặc. Mở form gọi lại thì "Gọi lại" chuyển nền tím nhạt để "Ghi kết quả" là nút chính.
- Không để chữ kiểu mã lệnh ở nơi cán bộ trực phải đọc; mã như `tinh_mang` đổi thành tên tiếng Việt.

## Bản đồ

- Đưa bản đồ tới một sự vụ thì tính cả phần bị khối che (MapLibre `padding`).
- Sự vụ đang chọn có viền kem; vị trí ước lượng thêm vòng nét đứt theo bán kính sai số thật, ghim xong thì mất.
- Sự vụ đang chọn được tách khỏi cụm để vòng chọn không đè cụm.
- Rê chuột vào một dòng thì điểm tương ứng sáng lên, và ngược lại.
- Giữ gộp cụm, viền "Đã giao đội", ký hiệu từng mức. Ranh giới mờ hơn để điểm sự vụ nổi.

## Cách bấm

- ↑ ↓ chuyển sự vụ, M ẩn hoặc hiện các khối. Esc lùi từng bước: bỏ ghim, đóng tìm kiếm, đóng form hoặc tab, đóng chi tiết. Không bắt phím khi đang gõ.
- "Ghi kết quả" khoá tới khi chọn một kết quả; đổi lựa chọn không mất ghi chú.
- Chuyển sự vụ thì đóng form và tab của sự vụ cũ.
- Dữ liệu tự cập nhật không làm mất chữ đang gõ, vị trí cuộn hay ô đang chọn.

## Màn hẹp

- ≤ 1180px: hàng đợi 300px, chi tiết 372px.
- ≤ 860px: thanh icon xuống đáy, hàng đợi thành tấm nửa dưới (cao tối đa 46%), chi tiết đè lên hàng đợi (cao tối đa 62%), hai tấm bo hai góc trên.

## Giữ nguyên

API, kiểu dữ liệu, bộ luật xếp mức, nhật ký kiểm tra, phân quyền, đường dẫn; các lựa chọn "Kết quả gọi lại" lấy từ code; câu nhắc không ghi số điện thoại; câu "Bộ luật xếp mức, máy không tự quyết"; chỉ "Còn nguy hiểm" mới chuyển sang Đã xác minh; tìm theo mã, xã và tên cũ; tên mục thanh icon lấy từ code. Không chép từ file mẫu: bản đồ SVG, dữ liệu MOCK và THU, mục "Thử với 10 sự vụ".

## Quyết định đã chốt với Lâm Tiến (18/12/2026)

1. **Bộ lọc trạng thái** (Đang mở, Chờ xử lý, Điều động, Đã đóng, Tất cả): mặc định Đang mở; bấm kính lúp thì hiện ô tìm kèm hàng chip 5 nhóm ngay dưới.
2. **Duyệt**: sự vụ chờ duyệt có "Duyệt" thay chỗ "Đổi mức" và là nút tím; luôn đúng 3 nút.
3. **Phạm vi**: thanh icon dính mép áp dụng cho cả 7 màn; phần còn lại chỉ đổi ở Bàn trực.
4. **Kính mờ, vân giấy, mép xé**: bỏ ở Bàn trực và thanh icon; các màn khác chưa đụng.
5. **Nhãn nguồn**: chỉ giấu `rules`; kết quả `cached`/`live` vẫn có nhãn nhỏ ở phần chi tiết.
6. **Kết quả gọi lại**: chữ rút gọn Còn nguy hiểm, Đã an toàn, Chưa gọi được, Tin sai, xếp 2×2; nhật ký vẫn ghi câu đầy đủ.
7. **Chuyển sự vụ**: máy tính tự mở sự vụ đầu hàng khi mới vào, đã đóng thì không tự mở lại; ghi kết quả xong đứng yên, bấm ↓ để sang nơi kế.
8. **"Đã an toàn"** đếm số sự vụ, khớp với danh sách hiện ra khi bấm.

Ngoài ra: Đổi mức vẫn bắt buộc lý do, ghim vẫn phải xác nhận; cảnh báo quá hạn, thiếu vị trí, ngoài địa bàn chỉ hiện khi có; Plus Code vào tab Bằng chứng; giữ cả "Xem toàn vùng" và "Mở rộng (M)" vì khác việc; J/K, G, / vẫn dùng được.
