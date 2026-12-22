# Đề xuất logo Kairos

Trưng bày trực quan (mở trực tiếp không cần mạng): `index.html`.
Ảnh tự kiểm render: `preview-390.png`, `preview-1440.png`.

## 3 hướng ý tưởng

- **Hướng A — Khoanh điểm ưu tiên (`a/`):** Hai ngoặc tọa độ khoanh gọn đúng một điểm gấp nhất giữa bản đồ đêm, tách tín hiệu khẩn khỏi nhiễu (3 hình, lưới 32×32).
- **Hướng B — Khoảnh khắc Kairos (`b/`):** Vòng trực đêm 270° mở lối cho một điểm chốt duy nhất — diễn đạt thẳng nghĩa *Kairos*: đúng thời điểm phải hành động (2 hình, lưới 32×32).
- **Hướng C — Chữ K cổng duyệt (`c/`):** Chữ K dựng từ ba khối: trụ chỉ huy đứng vững, nhánh đề xuất (trên) và lệnh xuất quân (dưới) tách bởi khe duyệt ngang (3 hình, lưới 32×32).

Chữ `Kairos` trong mọi file `lockup*.svg` được chuyển thành vector `<path>` từ đúng font **Be Vietnam Pro SemiBold (600)** kèm cặp kerning GPOS; mọi biểu tượng tuân thủ bảng màu `#a9a4f0` / `#3f3a8f`, `#1a1814` / `#f6f2e9`, `#ede7da` / `#1f1c17`, không dùng đỏ/cam và không hiệu ứng chuyển màu hay bóng đổ.

## Hướng đề xuất chọn: Hướng B (Khoảnh khắc Kairos)

**Chấm nhanh ở cỡ 16 px (thang 20):** Hướng B đạt **19/20**, Hướng A đạt **16/20**, Hướng C đạt **16/20**. Người chốt cuối là Tiến.

**Lý do chọn Hướng B:**
1. **Thoáng nhất ở 16 px và in một màu đen:** chỉ gồm 2 khối (vòng dày 2 px + chấm tròn 4 px cách đều hai đầu 2 px), không bết nét trên tab trình duyệt, con dấu hay báo cáo A4 in đen trắng.
2. **Gắn trực diện với tên Kairos:** biểu tượng hóa ngay khoảnh khắc quyết định trong ca trực liên tục, bình tĩnh và đáng tin cậy cho cơ quan nhà nước.
3. **Tách khỏi giao diện bàn trực:** khối tròn mở nổi bật bên cạnh các khung chữ nhật của bản đồ và thẻ sự vụ; ít bị nhầm với biểu tượng canh khung (Hướng A) và thoáng hơn khe chéo của chữ K (Hướng C) ở kích thước nhỏ.

## Danh sách file trong `design/logo/`

- `index.html` — trang trưng bày flexbox, chạy ngoại tuyến, tự xuống dòng ở 390 px
- `preview-390.png`, `preview-1440.png` — ảnh chụp tự kiểm trên Chromium (390 px và 1440 px)
- `a/mark.svg`, `a/mark-dark.svg`, `a/lockup.svg`, `a/lockup-dark.svg`
- `b/mark.svg`, `b/mark-dark.svg`, `b/lockup.svg`, `b/lockup-dark.svg`
- `c/mark.svg`, `c/mark-dark.svg`, `c/lockup.svg`, `c/lockup-dark.svg`
- `chon/mark.svg`, `chon/mark-dark.svg`, `chon/lockup.svg`, `chon/lockup-dark.svg`
- `chon/mark-mono-dark.svg` — đơn sắc tối (`#1f1c17`, nền sáng / in đen trắng)
- `chon/mark-mono-light.svg` — đơn sắc sáng (`#ede7da`, nền tối / phản quang đêm)
- `chon/app-icon.svg` — biểu tượng ứng dụng nền đặc `#1a1814`, khổ `512×512`
- `chon/favicon.svg` — bản giản lược và tăng độ dày nét trên lưới `16×16`
- `README.md` — tóm tắt đề xuất này

XONG
