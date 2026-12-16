# Đặc tả tổng thể của [Tên dự án]

Thư mục này là **lớp trên cùng của bộ Spec Kit**: nó mô tả sản phẩm như một tổng thể, còn từng tính năng
được đặc tả ở `specs/NNN-ten-ngan/` (một thư mục cho một `Fxx`). Mọi spec tính năng dẫn chiếu về đây thay
vì nhắc lại bối cảnh.

> Tên sản phẩm: đội đề xuất đặt là **Aegis** (quyết định của Tiến, 10/12/2026). Việc đổi tên phải qua pull
> request sửa hiến pháp theo mục *Quản trị*, vì hiến pháp nguyên tắc X và `tools/check_specs.py` đang cấm
> chữ này. Cho tới khi PR đó được duyệt, mọi tài liệu giữ nguyên placeholder `[Tên dự án]`.
>
> Cập nhật 17/12/2026: chưa có PR sửa hiến pháp nào được duyệt. `AGENTS.md` mục 2 vẫn cấm dùng chữ này trong tên sản
> phẩm, tên mô-đun và giao diện; đề xuất trên chỉ là ghi chép, không áp dụng.

## Thứ tự đọc

| Tệp | Nội dung | Ai cần đọc |
|---|---|---|
| [01-tam-nhin.md](01-tam-nhin.md) | Sản phẩm là gì, giải quyết bài toán nào, cho ai, đo bằng gì, không làm gì | Cả đội, giám khảo |
| [02-kien-truc.md](02-kien-truc.md) | Chuỗi quyết định L0–L5, bảy mô-đun, máy trạng thái, tám bất biến, hợp đồng dữ liệu, ba chế độ, luật kết nối kèm giả lập | Người viết spec, plan, mã |
| [03-giao-dien.md](03-giao-dien.md) | Các màn hình, luồng thao tác của từng vai, nguyên tắc thiết kế | Vai D (frontend), người viết F12, F13, F38, F40, F41 |
| [04-ha-tang.md](04-ha-tang.md) | Nơi chạy từng thành phần, LLM, dữ liệu cá nhân, ngân sách tài nguyên | Vai B, Vai E |
| [05-lo-trinh.md](05-lo-trinh.md) | Sáu giai đoạn GĐ0–GĐ5, danh mục đủ 43 tính năng theo mô-đun, định nghĩa "xong 100%" | Cả đội |
| [06-phan-cong.md](06-phan-cong.md) | Ai phụ trách tính năng nào, việc trước giờ đóng băng mã, hồ sơ Vòng Loại | Cả đội |
| [07-cau-hoi-mo.md](07-cau-hoi-mo.md) | Câu hỏi còn mở và điều kiện mở khóa từng phần GĐ2+ | Trưởng nhóm, Tiến |
| [08-de-xuat-sua-hien-phap.md](08-de-xuat-sua-hien-phap.md) | Nháp PR sửa hiến pháp: tên Aegis, luật kết nối kèm giả lập, nhãn GĐ2+ | Trưởng nhóm, cả đội |

## Quan hệ với các tài liệu khác

- **Hiến pháp** `.specify/memory/constitution.md` có hiệu lực cao nhất. Thư mục này không được mâu thuẫn
  với hiến pháp; chỗ nào cần đổi thì mở PR sửa hiến pháp trước.
- **Đề án** `docs/DE-AN-SAN-PHAM.md` là tầm nhìn đầy đủ; **bản idea thống nhất v1** (issue #13) là bản đã
  rà với mã. Thư mục này gom hai nguồn đó cùng các quyết định ở issue #2 thành đầu vào cho Spec Kit.
- **Danh mục tính năng** `docs/FEATURES.md` giữ tiêu chí chấp nhận gốc (mục 3), thứ tự làm (mục 5.3) và
  bảng ánh xạ spec (mục 5.5). Các tính năng mới F38, F40–F43 được thêm vào danh mục đó.
- **Kiến trúc mã** `docs/kien-truc/README.md` và các ADR ở `docs/adr/` giữ lý do công nghệ.
- **Bảng điều phối spec** `specs/README.md` (PR #20) giữ: ai giữ spec nào, mục lục số AC và giờ việc, bảng việc
  trước giờ đóng băng, kế hoạch GĐ1, rủi ro, câu hỏi D1–D10. Thư mục này là lớp sản phẩm phía trên, không nhân đôi
  bảng đó.

## Cách dùng khi viết một spec

1. Đọc mục của tính năng trong `docs/FEATURES.md` mục 3 và dòng của nó ở [05-lo-trinh.md](05-lo-trinh.md).
2. Tạo thư mục bằng lệnh không tương tác ở `docs/FEATURES.md` mục 5.4 (không dùng `create-new-feature.sh`).
3. Viết `spec.md` theo mẫu `.specify/templates/overrides/spec-template.md`; phần bối cảnh chung chỉ cần
   dẫn về tệp tương ứng ở thư mục này.
4. Chạy `python tools/check_specs.py specs/NNN-ten-ngan`; gói đầy đủ chạy thêm `--strict`.

**Ngày lập**: 10/12/2026. **Trạng thái**: Nháp, chờ trưởng nhóm duyệt (PR riêng, chỉ thêm tài liệu).
