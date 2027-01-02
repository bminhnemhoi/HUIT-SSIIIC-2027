# Nguồn thông tin & cách cập nhật

## 1. Các tài liệu trong thư mục

| File | Ngày | Vai trò |
|---|---|---|
| `TheLeCuocThi01_Final_03.12.2026.pdf` | Ký **25/11/2026** | **Thể lệ chính thức — nguồn chuẩn** (5 trang, ký bởi Trưởng BTC Vũ Văn Vinh) |
| `ThongBaoSo1_CuoithiSo1_03.12.2026.pdf` | **03/12/2026**, số 40/TB-KCNTT | Thông báo kế hoạch tổ chức; bổ sung Phó BTC; **mâu thuẫn ngày thi** |
| `Thể lệ cuộc thi HUIT SSIIC 2026.pdf` | Không ghi ngày ký | Bản nháp cũ — chỉ giữ để đối chiếu lịch sử, **không dùng** |
| `ThongBaoSo2_HUIT SSIIC 2026.pdf` | **10/12/2026** | Danh sách 42 bài dự thi, tổ chức Vòng Loại, nhóm Zalo hỗ trợ. Tệp gốc có họ tên sinh viên mọi đội nên không đưa lên repo; dùng [`source/thong-bao-so-2-trich.md`](source/thong-bao-so-2-trich.md) |
| `VongLoai_PhieuCham_…2026.pdf` | Nhận 10/12/2026 | Phiếu chấm Vòng Loại (2 trang) |
| `Bieu mau bao cao cuoc thi hoc thuat_2026.docx` | Nhận 10/12/2026 | Biểu mẫu báo cáo |

Text trích xuất tương ứng nằm trong `source/`:
`the-le-pdf-raw.txt`, `TheLeCuocThi01_Final_03.12.2026-raw.txt`, `ThongBaoSo1_CuoithiSo1_03.12.2026-raw.txt`, `diff-old-vs-final.txt`, `web-crawl-2026-12-08.md` (kết quả crawl web), `thong-bao-so-2-trich.md` (đã lược tên người), `phieu-cham-vong-loai-raw.md`, `bieu-mau-bao-cao-raw.md`.

> Văn bản trích từ hai PDF mới bằng `pdftotext` bị lỗi phông tiếng Việt; bản trong `source/` chép lại từ nội dung PDF đọc trực tiếp.

## 2. Kênh công bố chính thức

| Kênh | Địa chỉ |
|---|---|
| Website Khoa CNTT | https://fit.huit.edu.vn |
| Trang thông báo | https://fit.huit.edu.vn/thong-bao |
| Fanpage Khoa CNTT – HUIT | Facebook (theo dõi thông báo từng vòng) |
| Hệ thống Cố vấn học tập | Kênh nội bộ các lớp |
| Form đăng ký | https://forms.gle/9jc5hbxnWng8gx969 |
| Trưởng BTC | ThS. Vũ Văn Vinh — `vinhvv@huit.edu.vn` |
| Phó BTC | ThS. Nguyễn Văn Lễ — `lenv@huit.edu.vn`; TS. Trần Thị Thanh Dịu — `diuttt@huit.edu.vn` |
| Văn phòng | Khoa CNTT, phòng B107, 140 Lê Trọng Tấn, P. Tây Thạnh, TP.HCM |
| Nhóm Zalo hỗ trợ | "NhomHoTro_HUIT SSIIC 2026" — nhóm trưởng tham gia (mã QR trang 8 Thông báo số 2) |

## 3. Thay đổi giữa bản nháp và bản Final

| Nội dung | Bản nháp (không ngày) | Bản Final (25/11/2026) |
|---|---|---|
| Ngày ký | Trống | 25/11/2026, có tên Trưởng BTC |
| Thành viên/đội | 01–05 | **02–05** |
| Trường khách mời | 3 trường cụ thể (TĐT, Sư phạm, Thủ Dầu Một) | **Các trường ĐH trong khu vực TP.HCM** |
| Vòng Loại | CN 13/12/2026 | **Thứ Bảy 12/12/2026** |
| Số đội vào CK | 10–15 | **12–15** |
| Chung kết | CN 17/01/2027 | **Thứ Sáu 08/01/2027** |
| Giám khảo | 5 giám khảo | **5 = 3 trong trường + 2 ngoài trường** |
| Giải thưởng | 13.000.000 đ / 06 giải / 3 KK | **15.000.000 đ / 08 giải / 5 KK** |

## 4. Mâu thuẫn ngày thi và trạng thái xác minh

| Mục | Trạng thái |
|---|---|
| **Vòng Loại** | ✅ **Đã giải quyết — Thứ Bảy 12/12/2026**, Hội trường C. BTC (ThS. Vũ Văn Vinh) xác nhận bằng email 08/12/2026. Xem [`source/xac-nhan-btc-2026-12-08.md`](source/xac-nhan-btc-2026-12-08.md). |
| **Chung kết** | ⏳ **Còn mở** — 08/01/2027 (nghiêng về) hay 17/01/2027. BTC chưa xác nhận. |

Thông báo 40/TB-KCNTT tự mâu thuẫn:

| Mục trong Thông báo | Vòng Loại | Chung kết |
|---|---|---|
| Mục 1. Thời gian và địa điểm | Sáng **Chủ nhật 13/12/2026** | Sáng **Chủ nhật 17/01/2027** |
| Mục 3. Tiến độ thực hiện | Sáng **Thứ 7, 12/12/2026** | Sáng **Thứ 6, 08/01/2027** |

Kiểm tra lịch: 12/12/2026 đúng là Thứ Bảy, 13/12/2026 là Chủ Nhật; 08/01/2027 đúng là Thứ Sáu, 17/01/2027 là Chủ Nhật. Cả hai cặp đều "đúng thứ" nên không phải lỗi gõ — đây là **hai phiên bản lịch khác nhau**.

Thể lệ Final (25/11) và mục 3 của Thông báo (03/12) cùng ghi 12/12 & 08/01. BTC đã xác nhận Vòng Loại = 12/12, khớp hai nguồn này → mục 1 của Thông báo là bản chưa cập nhật. **Suy luận** (chưa được BTC nói rõ): Chung kết cũng là 08/01/2027. Nên hỏi BTC để chắc chắn.

Đã được BTC trả lời (email 08/12/2026):
- [x] Ngày Vòng Loại → 12/12/2026.
- [x] Chưa có GVHD có đăng ký được không → **được**.

Chưa được trả lời (có trong mail gốc của đội):
- [ ] Form có áp dụng cho đội khách mời ngoài trường không (mail đáp "vẫn đăng ký được", ngầm hiểu là có).
- [ ] Ngoài form có cần xác nhận của Trường/Khoa hoặc giấy tờ khác không.
- [x] Chưa có GVHD thì ô bắt buộc trên form điền gì → không cần hỏi nữa: Thông báo số 2 đã ghi GVHD cho mọi đội.
- [ ] Ngày Chung kết (08/01 hay 17/01/2027).

Các điểm khác cần hỏi BTC:
- [ ] Hạn nộp hồ sơ từng vòng (Điều 5 chỉ ghi "theo thời hạn thông báo").
- [ ] Link nộp bài (chưa có trong tài liệu).
- [x] Biểu điểm chi tiết 5 nhóm tiêu chí → Phiếu chấm Vòng Loại: 5 × 20 điểm, 10 tiêu chí con × 10 điểm.
- [x] Mẫu báo cáo → Biểu mẫu báo cáo (docx), nhận 10/12/2026.
- [x] Kênh trao đổi với BTC → nhóm Zalo hỗ trợ (Thông báo số 2).
- [ ] Thời lượng trình bày, vấn đáp mỗi đội ở Vòng Loại và thứ tự lên trình bày (Thông báo số 2 chưa nói).
- [ ] Hội trường có máy chiếu, cổng HDMI, mạng cho đội demo trực tiếp không.
- [ ] Số đội chốt vào Chung kết (12–15 là khoảng, chưa phải con số cố định).
- [ ] Cơ cấu giải thưởng có điều chỉnh hay không.

## 5. Quy trình cập nhật thư mục này

1. Lưu bản gốc mới (PDF/ảnh/URL) vào `source/`.
2. Cập nhật `02-du-lieu-cau-truc.json` (dữ liệu máy đọc).
3. Đồng bộ `00-CONTEXT.md` (bản tóm tắt).
4. Nếu là thay đổi quy định: cập nhật `01-the-le-day-du.md` + ghi rõ phiên bản/ngày.
5. Ghi nguồn + ngày truy cập vào mục 1–2.

## 6. Ghi chú kỹ thuật về công cụ thu thập

Yêu cầu ban đầu là dùng **firecrawl MCP**. Trong phiên làm việc này:

- Không có MCP server nào được cấu hình trong `~/.config/opencode/opencode.json` (không có mục `mcp`).
- Không có biến môi trường `FIRECRAWL_API_KEY`.
- Không có tool firecrawl nào trong danh sách tool khả dụng.

Nội dung được lấy bằng: trích xuất PDF cục bộ (PyMuPDF) + `webfetch`/`websearch` cho kênh công khai.

**Đợt crawl bổ sung 08/12/2026** (WebFetch + WebSearch, không dùng firecrawl): đã đọc trang chủ, `/thong-bao` trang 1–3 và Google Form đăng ký. Kết quả: website Khoa chưa có bài về SSIIC; form đăng ký yêu cầu *Giảng viên hướng dẫn* bắt buộc. Toàn bộ ghi chép: [`source/web-crawl-2026-12-08.md`](source/web-crawl-2026-12-08.md).

Nếu muốn bật firecrawl, thêm vào `opencode.json`:

```json
{
  "mcp": {
    "firecrawl": {
      "type": "local",
      "command": ["npx", "-y", "firecrawl-mcp"],
      "environment": {
        "FIRECRAWL_API_KEY": "<your-key>"
      },
      "enabled": true
    }
  }
}
```

Sau đó khởi động lại phiên và yêu cầu crawl các URL ở mục 2.
