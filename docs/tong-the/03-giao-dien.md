# 03. Giao diện và luồng thao tác

Tài liệu này liệt kê **mọi màn hình** của sản phẩm, ai dùng, ở giai đoạn nào và thuộc tính năng nào. Hình
thức (màu, chữ, chuyển động) thuộc hệ thiết kế F41 và tệp `DESIGN.md` do Tiến chủ trì; tài liệu này chỉ chốt
**nội dung và hành vi**, để spec từng tính năng không mâu thuẫn nhau.

## 1. Nguyên tắc chung

1. **Tiếng Việt có dấu** trên mọi màn hình (hiến pháp nguyên tắc XII); thuật ngữ thống nhất theo bảng ở mục 6.
2. **Mọi kết quả máy sinh đều có nhãn nguồn** `live`, `cached` hoặc `rules`, và nhãn chế độ ONLINE,
   DEGRADED, OFFLINE luôn hiện ở thanh trên cùng (AG7).
3. **Dữ liệu mô phỏng luôn có nhãn "mô phỏng"**: đội tổng hợp, kết nối giả lập, sa bàn nước dâng.
4. **Người quyết, máy gợi ý**: nút có hậu quả (duyệt điều đội, hạ P1, bác bỏ, xuất báo cáo) luôn là thao tác
   chủ động của người, có hộp xác nhận nêu rõ hậu quả; không có hành động tự chạy ẩn.
5. **Không bao giờ giấu ca P1**: không bộ lọc, chế độ xem hay phân trang nào làm một ca P1 đang mở biến mất
   khỏi tầm nhìn của bàn trực.
6. **Chạy trọn vẹn khi không có mạng**: nền bản đồ, phông chữ, biểu tượng và dữ liệu nằm trên máy.
7. **Hiệu năng là một tính năng**: bàn trực phải mượt trên laptop văn phòng xã; hiệu ứng 3D và chuyển động
   tôn trọng thiết lập giảm chuyển động của hệ điều hành và tự hạ cấp khi máy yếu.

## 2. Danh sách màn hình

| Mã | Màn hình | Người dùng | Tính năng | GĐ |
|---|---|---|---|---|
| S01 | Form gửi yêu cầu cứu nạn (có nút "Gửi vị trí của tôi", chế độ gửi hộ người thân) | Người dân | F05 | GĐ0 |
| S02 | Tra cứu mã phiếu | Người dân | F16 | GĐ0 |
| S03 | Trả lời nhanh "Ổn / Cần giúp / Đã sơ tán" từ đường dẫn trong tin nhắn | Người dân | F32, F38 | GĐ1 |
| S04 | Đăng nhập theo vai | Mọi vai nội bộ | F26 | GĐ0 |
| S05 | **Bàn trực xã** (ba vùng: hàng đợi, bản đồ, bảng bằng chứng) | `truc_xa`, `chi_huy` | F12 | GĐ0 |
| S06 | Hộp thao tác của người: duyệt, sửa trường, đổi mức, bác bỏ, gộp, tách, ghi kết quả gọi lại | `truc_xa`, `chi_huy` | F13 | GĐ0 |
| S07 | Đề xuất điều động và cổng phê duyệt từng lệnh | `chi_huy` | F14 | GĐ0 |
| S08 | Thẻ nhiệm vụ của đội (bốn nút trạng thái, dấu "đã kiểm tra" từng nhà) | `doi_truong` | F15 | GĐ0–GĐ1 |
| S09 | Báo cáo tình hình và xuất CAP (xem trước, duyệt, tải về) | `chi_huy` | F17 | GĐ0 |
| S10 | Nhật ký quyết định và kiểm chứng chuỗi | `chi_huy`, `quan_tri`, giám khảo | F02 | GĐ0–GĐ1 |
| S11 | Bảng điều khiển trình phát lại (chọn kịch bản, tốc độ, tạm dừng, tua) | Người điều khiển demo | F04 | GĐ0 |
| S12 | **Hàng rà soát và sổ trạng thái hộ** (bản đồ im lặng hai tầng: vùng và hộ) | `truc_xa`, tổ trưởng | F38 | GĐ1 |
| S13 | **Sa bàn 3D nước dâng** (thanh mực nước, số nóc nhà bị ảnh hưởng) | `chi_huy`, giám khảo | F40 | GĐ1 |
| S14 | Lớp nguy cơ theo xã | `chi_huy`, `truc_xa` | F22 | GĐ1 |
| S15 | Bảng đánh giá và chỉ số (so với nhóm người làm thủ công) | Người đánh giá, giám khảo | F24 | GĐ1 |
| S16 | Kích hoạt và theo dõi điểm danh an toàn | `chi_huy` | F32 | GĐ1 |
| S17 | Quản trị: tài khoản, đội, mẫu tin, bộ luật | `quan_tri` | F26, F18 | GĐ0–GĐ1 |
| S18 | Trung tâm điều hành tỉnh (nhiều xã, leo thang, tiếp quản) | Cán bộ tỉnh | F33 | GĐ2+ (có bản mô phỏng) |
| S19 | Ứng dụng hiện trường chạy khi không có mạng | `doi_truong` | F29 | GĐ2+ |
| S20 | Màn diễn tập có chấm điểm | Cán bộ xã, người huấn luyện | F35 | GĐ2+ |
| S21 | Màn tổng quan cả nước (atlas) | Giám khảo, cấp trên | F41, F33 | GĐ1 |

## 3. Bàn trực xã (S05), màn quan trọng nhất

```text
┌ Thanh trên: tên xã · chế độ ONLINE/DEGRADED/OFFLINE · kịch bản đang phát · bộ đếm "tin vào / sự vụ" · độ phủ ┐
├──────────────── Hàng đợi ────────────────┬──────────── Bản đồ ────────────┬──── Bảng bằng chứng ───┤
│ P1 (đỏ)                                  │ nền cục bộ, ranh giới xã       │ tin gốc (nguyên văn)    │
│ CHO_NGUOI_DUYET                          │ lớp vùng ngập (có thời điểm)   │ địa chỉ cũ → mới        │
│ P2, P3                                   │ ghim sự vụ có số ưu tiên       │ lý do xếp hạng + luật   │
│ mỗi dòng: mã phiếu, số tin gộp, số người,│ gom cụm khi chồng nhau         │ bằng chứng, độ tin cậy  │
│   người yếu thế, thời gian chờ, nhãn     │ vị trí và trạng thái đội       │ nhãn live/cached/rules  │
│   "chưa xác minh", nhãn nguồn            │ khung nhìn khóa trong địa bàn  │ phiên bản luật, mô hình │
│ Thẻ "Cần người xem" (đầu ra máy lỗi)     │                                │ nút thao tác (S06)      │
└──────────────────────────────────────────┴────────────────────────────────┴─────────────────────────┘
```

- Thứ tự hàng đợi: P1 → `CHO_NGUOI_DUYET` → P2 → P3; trong cùng mức, U giảm dần (F12 AC-03).
- Ca P1 quá hạn chưa có người nhận đổi màu và nhảy lên đầu (I4).
- Phím tắt cho thao tác lặp lại (chọn ca kế tiếp, mở bằng chứng, gọi lại), để cán bộ không phải rời bàn phím.

## 4. Luồng thao tác của từng vai

**Người dân (S01 → S02 → S03).** Gửi tin (chữ, vị trí, ảnh, tin thoại) → nhận ngay mã phiếu và câu "Đã ghi
nhận, chưa phải xác nhận cứu hộ" → nhận cập nhật theo mẫu: đã xác minh, đội đang tới, đã an toàn chưa → trả lời
"an toàn" để đóng phiếu. Trong lúc chờ: hướng dẫn an toàn theo mẫu đã duyệt và câu hỏi pin điện thoại còn bao
nhiêu phần trăm.

**Cán bộ trực xã (S05, S06, S12).** Mở ca trực → xem hàng đợi → chọn sự vụ đầu → đọc bằng chứng → gọi lại và
ghi kết quả → duyệt hoặc sửa mức, gộp, tách → yêu cầu đề xuất điều động → theo dõi đội → cuối ca xử lý hàng rà
soát (hộ chưa rõ tình trạng) và in báo cáo.

**Người chỉ huy (S07, S09, S16, S13).** Duyệt từng lệnh điều động (đổi đội nếu cần) → xem độ phủ và sa bàn →
kích hoạt điểm danh an toàn khi cần → duyệt báo cáo và xuất CAP.

**Đội cứu hộ (S08).** Nhận thẻ → "Nhận" → "Đã tới" → "Đã đưa ra an toàn" hoặc "Không tiếp cận được" (kèm lý
do) → đánh dấu từng nhà đã kiểm tra trên tuyến.

**Người điều khiển demo và giám khảo (S11, S10, S15).** Chọn kịch bản S1 → phát 60x → thử bắt hệ thống hạ một
ca P1 (bị chặn) → thử sửa trộm một dòng nhật ký (kiểm chứng báo đỏ đúng dòng) → rút mạng (chế độ OFFLINE vẫn
chạy) → xem bảng chỉ số.

## 5. Bản đồ và sa bàn

| Tầng | Mục đích | Giai đoạn |
|---|---|---|
| Atlas cả nước, nét mực | Màn tổng quan và bìa thuyết trình; học từ bản đồ vẽ bằng mã của dự án Folio (34 tỉnh, có Hoàng Sa và Trường Sa) | GĐ1 |
| Bản đồ tác chiến xã | Zoom tới thôn xóm; ranh giới xã mới; vùng ngập có thời điểm; ghim sự vụ; đội | GĐ0 |
| Bản đồ im lặng hai tầng | Vùng: ô lưới ngập nhiều nhà mà gần như không có tin; Hộ: chấm theo trạng thái hộ | GĐ1 |
| Sa bàn 3D nước dâng | Địa hình nghiêng 3D, mặt nước dâng theo thanh trượt, nóc nhà bị ảnh hưởng tô nổi; nhãn "mô phỏng ước tính" | GĐ1 |
| Lớp nguy cơ theo xã | Tô màu theo điểm nguy cơ, có thời điểm và phiên bản dữ liệu | GĐ1 |

Thang màu cấp độ rủi ro dùng theo Quyết định 18/2021/QĐ-TTg; màu P1, P2, P3 không trùng với thang này để không
gây nhầm. Mọi lớp có chú giải và thời điểm dữ liệu.

## 6. Thuật ngữ trên giao diện

| Dùng | Không dùng | Ghi chú |
|---|---|---|
| Sự vụ | Ticket, vụ việc | Một sự vụ gộp nhiều tin gốc |
| Tin gốc | Report | |
| Mã phiếu | Mã ticket | Mã người dân giữ |
| Cần người xem | Lỗi AI | Hàng cho đầu ra máy không hợp lệ |
| Chờ người duyệt | Abstain | Nhãn `CHO_NGUOI_DUYET` |
| Đề xuất điều động | Lệnh tự động | Chỉ là đề xuất cho tới khi duyệt |
| Chưa xác minh | Không tin cậy | Không bao giờ đồng nghĩa với "bị loại" |
| Hàng rà soát | Hàng chờ phụ | Các hộ chưa rõ tình trạng (F38) |
| Mô phỏng | Demo | Nhãn dữ liệu và kết nối giả lập |
