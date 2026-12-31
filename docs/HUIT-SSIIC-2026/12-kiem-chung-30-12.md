# Kairos · Bản diễn tập ngày 30/12/2026

Nhánh `feat/hieu-chung-ket-jan` tách từ `476823ef`. Mã ứng dụng đã thử đến `c01044d6`. Tất cả tin, hộ, số liên lạc và đội đều là dữ liệu tổng hợp. Chưa có nghiệm thu của nhóm trên máy thi.

## Mở lại trên Windows

Ở thư mục gốc của bản đã cài và dựng, chạy lệnh sau khi hai cổng 8000 và 3000 đang trống.

```powershell
pwsh -NoProfile -File .\tools\start-demo.ps1
```

Nếu đã chạy, thêm `-CheckOnly` để kiểm tra dịch vụ, bản đồ và khả năng đọc từng phần tệp. Lệnh khởi động giữ dữ liệu SQLite, chạy hai tiến trình nền trên máy và in mã tiến trình cùng đường dẫn nhật ký. Để dừng, đối chiếu đúng hai mã đang lắng nghe bằng `-CheckOnly` trước khi dùng `Stop-Process -Id` với từng mã. Khi chuẩn bị máy mới, làm theo [mục 2 của kịch bản](11-runbook-chung-ket.md) trước.

Mở [bàn trực](http://127.0.0.1:3000/) và [cổng người dân](http://127.0.0.1:3000/gui-yeu-cau). Để tập tiếp từ dữ liệu đang có, giữ nguyên phiên. Muốn phát S1 lại từ đầu, dùng chức năng làm mới trên bản diễn tập riêng. Thao tác đó xóa dữ liệu phiên.

## Đã kiểm tra

| Phần | Kết quả trên máy phát triển |
|---|---|
| Backend Python 3.12 | `uv run --no-sync pytest -o addopts=--strict-markers -q --tb=short` có 8.382 đạt, 53 bỏ qua, 13 thất bại dự kiến, một cảnh báo EXIF. |
| Web | `pnpm typecheck`, `pnpm lint` và `pnpm build` thành công. Lint còn một cảnh báo `useVirtualizer` tại `queue.tsx`. `pnpm test` có 786 đạt, 0 lỗi, 2 TODO ở kiểm tra thiết kế. |
| Chromium với FastAPI cục bộ | 26/26 đạt trên bản dựng kiểm thử. Gồm `checkin`, `citizen-form`, `field-card`, `final-rehearsal`, `outbox-delivery`, `reports`, `voice-intake`. Một số ca dùng phản hồi dựng sẵn cho tin thoại, lỗi chuyển tin và ảnh. Một ca đăng nhập đội trưởng chạy riêng cũng đạt. |
| Chromium với API giả | Trước khi thêm F32, 75 ca đúng kỳ vọng của Playwright, gồm các ca đã đánh dấu dự kiến thất bại. Sau thay đổi cuối, chạy lại 17 ca liên quan và cả 17 đạt. |
| Khôi phục | 60/60 mã sự vụ khớp sau khởi động lại. Nhật ký từ 738 lên 740 dòng với `STORE:KHOI_PHUC` và `MODE:KHOI_DONG`. Dòng khôi phục nối đúng mã băm cũ. Kiểm tra chuỗi đạt. |
| Bản chạy demo | Dựng lại khi tắt móc E2E. `OFFLINE`, `llm_provider=none`, SQLite, nền và nhãn đều có. Đọc một phần tệp PMTiles trả 206. Mở bàn trực và biểu mẫu ở 390 và 1.440 px, không ghi nhận yêu cầu ngoài máy hay lỗi JavaScript trong hai lượt này. Next.js cảnh báo về `next start` với cấu hình standalone. Đã thử đường chạy trực tiếp của nhóm. |
| Đặc tả | `python tools/check_specs.py --strict` qua 42 thư mục. Trong các việc gắn nhãn GĐ0 và GĐ1, toàn kho đánh dấu 1.227/1.520. Bảy nhóm F05, F15, F16, F20, F25, F27, F32 tăng từ 268 lên 283/312. Số việc không phản ánh thời lượng hay mức sẵn sàng thực địa. |

## 15 việc đã đóng trên nhánh

- **F05 T038**. GPS có thể từ chối. Ảnh tùy chọn đi theo hợp đồng F21 cùng tin nhắn. Khi cổng từ chối ảnh, biểu mẫu báo rõ việc gửi phần chữ.
- **F15 T008, T020, T026, T029, T034**. Đọc thẻ đội, nhận và báo đến, ghim lại vị trí, kiểm từng hộ, cảnh báo kênh mô phỏng hoặc lỗi. Chỉ thử xem số bằng tài khoản đội trưởng tổng hợp có phiên đăng nhập. Chế độ demo hướng qua bàn trực.
- **F16 T042, T048**. Lọc tin chưa gửi được, hiện pin và giờ ghi nhận gần nhất. Còn đối chiếu trường vị trí riêng của lần cuối thấy trong AC-F16-21.
- **F20 T017, T024, T030, T033**. Hiện phiên âm theo đoạn, nguồn, quyền nghe, cờ đọc lại và bốn câu hỏi. Chưa đánh giá nhận dạng trên giọng thật.
- **F32 T040, T044, T045**. Chọn thôn hoặc vẽ vùng, sửa đỉnh, xem trước năm nhóm, duyệt mô phỏng, hủy và đóng đợt. Sáu số đếm khớp với API trong cửa sổ kiểm thử hai giây sau khi có phản hồi. Có danh sách cần giúp, chưa trả lời và hai mã băm khi đóng. Chỉ cho phép duyệt kênh mô phỏng trong bản diễn tập.

## Trước khi chốt bản thi

1. Chốt máy chính, máy phụ, người nói, người thao tác và người dự phòng với nhóm. Kiểm tra lịch thi và duyệt thay đổi trên đúng nhánh. Chưa đẩy nhánh hoặc sửa cấu hình GitHub.
2. Rút mạng trên máy thi khi nhóm sẵn sàng. Tập ba lượt liên tiếp theo F27 T033 ở 600×, gồm báo an toàn và xuất CAP. Bài diễn tập trình duyệt ở 2.000× chỉ kiểm tra đường chính đến bước đội nhận và kiểm nhật ký. Ghi thời gian thực, lỗi và người xác nhận vào biên bản.
3. Thử máy phụ, USB, máy chiếu, slide và video. Tệp `demo-du-phong-08-01.webm` dài 77,72 giây, không âm thanh, có phụ đề và nhãn tổng hợp. Đã cắt 48 giây chờ phát lại. Tệp quay trước khi thêm khung điểm danh, cần đối chiếu giao diện sau khi chốt.
4. Tách phần cần người duyệt hoặc thu thập thực tế, gồm bản ghi âm có đồng ý, phép đo thủ công và lần đánh giá S2/S4 có kiểm soát. Chưa chạy phép đo một lần. Chưa thử chuyển tin thật.

Bản sao ngoài Git ở `../demo-assets/chung-ket-30-12/` tính từ thư mục dự án. Tệp `SHA256SUMS.txt` đối chiếu 793 tệp nền và phông chữ. Gói mã nguồn cần cài phụ thuộc và dựng lại trên máy mới.
