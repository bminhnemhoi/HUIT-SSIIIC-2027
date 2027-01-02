# 08. Nháp đề xuất sửa hiến pháp (1.0.0 → 1.1.0)

Tệp này là **nháp** để mở pull request riêng theo mục *Quản trị* của hiến pháp: PR chỉ sửa
`.specify/memory/constitution.md` và các tệp phải đồng bộ, cần trưởng nhóm và ít nhất một thành viên khác chấp
thuận. Chưa sửa hiến pháp thật cho tới khi PR đó được duyệt. Người đề xuất: Tiến.

> Cập nhật 24/12/2026: **Sửa đổi 1 không còn áp dụng.** Vai A chốt tên Kairos ngày 22/12/2026 (`AGENTS.md` mục 1). Các sửa đổi
> còn lại giữ nguyên là đề xuất.

## Sửa đổi 1: tên sản phẩm là Aegis

> **Chưa được duyệt, không áp dụng** (đối chiếu 17/12/2026). `AGENTS.md` mục 2 và hiến pháp vẫn cấm dùng chữ này trong tên
> sản phẩm. Phần dưới chỉ giữ lại làm lịch sử thảo luận.

**Hiện trạng.** Lời mở đầu và nguyên tắc X cấm chữ "Aegis"; `AGENTS.md` mục 1, 2 nhắc lại; `tools/check_specs.py`
chặn chữ này bằng `BANNED_RE`.

**Đề xuất.**

1. Lời mở đầu: thay khối placeholder bằng "Tên sản phẩm là **Aegis**. Tên này trùng tên một dự án đã đoạt giải
   của người khác; đội chỉ dùng chung tên, không dùng chung mã, giao diện, dữ liệu hay thuật ngữ (nguyên tắc X)."
2. Nguyên tắc X giữ nguyên lệnh cấm sao chép và các thuật ngữ riêng ("Protocol Zero", "Spotlight Protocol",
   "Civilian-to-Command"); bỏ câu cấm chữ "Aegis"; thêm: "Mọi tài liệu giới thiệu sản phẩm PHẢI có một câu nêu rõ
   khác biệt với dự án cùng tên (xem `docs/tong-the/01-tam-nhin.md` mục 2)."
3. Đồng bộ: `AGENTS.md` mục 1 và 2; `tools/check_specs.py` bỏ `Aegis` khỏi `BANNED_RE` nhưng **giữ**
   `Autonomous`, `Protocol Zero`, `Spotlight Protocol`, `Civilian-to-Command`; kiểm thử của công cụ trong
   `backend/tests/test_check_specs.py`; thay `[Tên dự án]` bằng "Aegis" trong hiến pháp, `AGENTS.md`,
   `docs/FEATURES.md`, mẫu ở `.specify/templates/overrides/`, `docs/tong-the/` và mọi spec đã viết (một lệnh thay
   chuỗi, kiểm lại bằng công cụ).

**Rủi ro và cách giảm** (trưởng nhóm đã nêu ở issue #2):

| Rủi ro | Cách giảm |
|---|---|
| Giám khảo tra tên ra một dự án đã đoạt giải, nghi làm lại sản phẩm cũ | Câu phân biệt bắt buộc ở slide và báo cáo; lịch sử Git dày làm bằng chứng nguyên gốc; bảng khác biệt (cấp xã Việt Nam, luật quyết định thay vì tác tử tự trị, chạy khi mất mạng, địa danh sau sáp nhập) |
| Tên đề tài đã đăng ký có chữ Aegis nên đổi tên khác thì phải xin BTC | Giữ Aegis thì không phải xin đổi; vẫn hỏi BTC xác nhận (câu Q8 ở `07-cau-hoi-mo.md`) |
| Thể lệ cấm sản phẩm đã đoạt giải | Sản phẩm là sản phẩm mới, mã do đội viết; khai báo AI đầy đủ |

## Sửa đổi 2: luật kết nối kèm bản giả lập

**Đề xuất.** Thêm vào nguyên tắc VII một gạch đầu dòng:

> Mọi phụ thuộc bên ngoài (kênh nhắn tin, tổng đài, dữ liệu khí tượng thủy văn, dữ liệu tỉnh, dịch vụ bản đồ, dịch
> vụ tìm đường) PHẢI đi qua một cổng kết nối cố định trong mã và PHẢI có bản giả lập chạy được với dữ liệu tổng
> hợp. Giao diện và dữ liệu từ bản giả lập PHẢI mang nhãn "mô phỏng". Kiểm thử hợp đồng chạy với cả bản giả lập và
> bản thật.

Thêm vào cột "Bằng chứng tối thiểu" của cổng CC-07: "bản giả lập có nhãn 'mô phỏng' cho mọi kết nối ngoài".

**Lý do.** Để làm xong mọi task là sản phẩm chạy đủ mọi luồng theo idea, kể cả khi chưa có đối tác (Zalo OA, 113,
dữ liệu tỉnh); và để demo không phụ thuộc mạng hay dịch vụ bên ngoài.

## Sửa đổi 3: nhãn giai đoạn GĐ2+

**Đề xuất.** Ở mục "Quy trình phát triển": spec của tính năng GĐ2+ dùng nhãn story `[GĐ2+]`; plan và tasks của
tính năng GĐ2+ chỉ hiện thực phần chạy trên bản giả lập cho tới khi đủ điều kiện mở khóa
(`docs/tong-the/07-cau-hoi-mo.md`). Đồng bộ: `tools/check_specs.py` nhận nhãn `GĐ2+` ở story, siêu dữ liệu và dòng
task, thêm khối lịch "GĐ2+ (sau 08/01/2027)".

## Đồng bộ ngoài hiến pháp

- Đề án `docs/DE-AN-SAN-PHAM.md` mục 3.1 thêm dòng "Không quản lý quyên góp; tin xin nhu yếu phẩm vào hàng cứu trợ
  riêng và chuyển cho UBND xã, Mặt trận, Chữ thập đỏ" (trưởng nhóm đã đồng ý ở issue #2).
- Phiên bản: 1.1.0 (MINOR: mở rộng nguyên tắc VII, thêm nhãn giai đoạn; sửa đổi 1 đổi một câu cấm nhưng không bỏ
  nguyên tắc).
