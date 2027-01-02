# Báo cáo dự thi HUIT SSIIC 2026, đề tài DT38

Thư mục này chứa nguồn và công cụ dựng báo cáo trên biểu mẫu Word của Ban Tổ chức (BTC). `src/` nay là nội dung **bản Chung kết**; bản Vòng Loại (12/12/2026) giữ ở tệp Word đã dựng và trong lịch sử Git.

| Đường dẫn | Nội dung |
|---|---|
| `src/00-loi-cam-on.md` … `src/07-tai-lieu-tham-khao.md` | Nội dung từng phần, viết bằng Markdown theo quy ước ở cuối tệp này |
| `plan/` | Dàn ý, bảng ký hiệu và chữ viết tắt, danh mục tài liệu dùng chung, ánh xạ tiêu chí chấm |
| `hinh/` | 11 sơ đồ, 9 ảnh màn hình và 2 biểu đồ; nguồn ở `hinh/src/` (`build.py` vẽ sơ đồ, `chup-chung-ket.mjs` chụp màn hình, `copy_shots.py` cắt ảnh, `bieu_do.py` vẽ biểu đồ; tên tệp theo bản nháp, ví dụ `h3-6-tuan-tu-duyet-lenh.png` là Hình 3.4) |
| `mau/bieu-mau-btc.docx` | Bản sao biểu mẫu BTC (đã xóa tên người tạo trong thuộc tính tệp, nội dung giữ nguyên) |
| `build_report.py` | Bộ dựng: ghép nguồn vào biểu mẫu, sinh tệp Word |
| `bia.example.json` | Mẫu cấu hình điền bìa, toàn giá trị giả |
| `chung-ket.json` | Cấu hình bản Chung kết: tên sản phẩm và dòng thời gian trên bìa |
| `BaoCao_ChungKet_DT38.docx` | Bản Chung kết, đã cập nhật mục lục; tên đề tài, giảng viên, sinh viên, đường dẫn kho mã và mã commit còn là token `{{...}}` |
| `BaoCao_VongLoai_DT38.docx` | Bản đã dựng cho Vòng Loại, giữ nguyên để đối chiếu; đừng dựng đè |

## 1. Dựng lại báo cáo

Cần Python 3.11 trở lên và `python-docx` (cài sẵn trên máy dựng; không phải phụ thuộc của dự án). Chạy trong thư mục này:

```bash
python build_report.py --config chung-ket.json --word
```

Lệnh trên tạo `BaoCao_ChungKet_DT38.docx`. Không có Word thì bỏ `--word`. Bộ dựng làm các việc sau:

- mở một bản sao của biểu mẫu BTC, giữ khổ A4, lề (trên, dưới, phải 2,5 cm; trái 3,5 cm), phông Times New Roman 13, bìa chính và bìa phụ;
- xóa phần hướng dẫn mẫu, rồi thêm theo đúng thứ tự của biểu mẫu: Lời cảm ơn, Mục lục, Danh mục các ký hiệu và chữ viết tắt, Danh mục hình, Danh mục bảng, Mở đầu, Chương 1–4, Kết luận, Tài liệu tham khảo;
- chia bốn phần (section): bìa, bìa phụ không đánh số trang; phần đầu đánh số i, ii, …; thân bài từ Mở đầu đánh số 1, 2, … ở giữa chân trang;
- mỗi chương sang trang mới; nội dung giãn dòng 1,3, canh đều, thụt đầu dòng 1 cm; chữ trong bảng cỡ 12, dòng tiêu đề bảng in đậm và lặp lại khi bảng sang trang;
- chú thích hình đặt dưới hình, chú thích bảng đặt trên bảng, đều có trường `SEQ Hình` hoặc `SEQ Bảng` để Word tự lập danh mục hình, danh mục bảng;
- bật `updateFields` để Word đề nghị cập nhật mục lục và các danh mục khi mở tệp.
- nhúng hình dưới dạng PNG bảng 256 màu, giữ số điểm ảnh và dpi (cần Pillow; thiếu thì nhúng bản gốc), để tệp Word khoảng 1,8 MB, dưới ngưỡng 2 MB của móc pre-commit; tệp trong `hinh/` giữ nguyên.

Tùy chọn khác:

| Tùy chọn | Tác dụng |
|---|---|
| `--config <tệp.json>` | Điền bìa và token (xem mục 2) |
| `--out <tệp.docx>` | Đổi tên tệp ra |
| `--word` | (Windows có Microsoft Word và `pywin32`) mở tệp bằng Word ẩn, cập nhật mục lục, danh mục, số trang rồi lưu; mở tệp ra là đã có mục lục |
| `--pdf <tệp.pdf>` | Như `--word`, thêm bước xuất PDF |
| `--template <tệp.docx>` | Dùng biểu mẫu khác, ví dụ khi BTC gửi bản mới |

Bộ dựng dừng và báo lỗi khi: thiếu tệp hình, dòng chú thích `Bảng n.k: …` không đứng ngay trên bảng, có tiêu đề rỗng, hoặc số hình, số bảng trong một chương không bắt đầu từ 1.

## 2. Điền bìa và tên sản phẩm

Mặc định, bìa và bài viết giữ các token `{{TEN_DE_TAI}}`, `{{TEN_SAN_PHAM}}`, `{{GVHD}}`, `{{SV1}}` … `{{SV5}}`, `{{LINK_REPO}}` (đường dẫn kho mã nộp BTC) và `{{MA_COMMIT}}` (mã commit của bản trình diễn, mục 4.2) để cả nhóm thấy chỗ còn thiếu. Khi đã chốt:

1. Chép `bia.example.json` thành `bia.local.json`, sửa giá trị và thêm khóa `NOI_THOI_GIAN` như trong `chung-ket.json`. Mỗi dòng sinh viên ghi theo mẫu của BTC: "Mã sinh viên – Họ tên – Lớp". Nhóm ít hơn năm người thì để chuỗi rỗng `""` ở các dòng thừa; dòng đó bị bỏ khỏi bìa.
2. Dựng bản nộp với tên có đuôi `_nop` (đã nằm trong `.gitignore`, không lên repo vì có họ tên, mã sinh viên):

   ```bash
   python build_report.py --config bia.local.json --out BaoCao_ChungKet_DT38_nop.docx --word --pdf BaoCao_ChungKet_DT38_nop.pdf
   ```

3. Hình 2.1 và Hình 2.2 đã vẽ sẵn tên Kairos. Chỉ khi đổi tên sản phẩm mới phải dựng lại hai hình này trước bước 2 (cần Graphviz và Pillow):

   ```bash
   cd hinh/src
   TEN_SAN_PHAM="Kairos" PYTHONIOENCODING=utf-8 python build.py h2-1-use-case h2-2-quy-trinh-de-xuat
   ```

Tên đề tài trên bìa được in hoa tự động. Mã đề tài DT38 đã điền sẵn; dòng nơi và thời gian mặc định là tháng 12/2026, `chung-ket.json` đổi thành tháng 01/2027; đổi bằng khóa `MA_DE_TAI`, `NOI_THOI_GIAN` trong tệp JSON nếu cần.

Biểu mẫu chỉ vừa một trang khi tên đề tài nằm trên một dòng. Khi tên đề tài hoặc dòng sinh viên dài, bộ dựng tự giữ bìa trong một trang theo thứ tự: giảm chữ dòng sinh viên còn 13 pt, bỏ dòng trống trước "GIẢNG VIÊN HƯỚNG DẪN", giảm giãn dòng danh sách sinh viên, bỏ dòng trống trước "ĐỀ TÀI:", rồi giảm cỡ tên đề tài (18 pt, 16 pt). Dòng sinh viên quá dài thì xuống dòng thẳng hàng với chữ, không chạy về lề. Nếu vẫn không vừa, bộ dựng in CẢNH BÁO. Khi chạy `--word`, bộ dựng kiểm tra lại trên Word: bìa chính và bìa phụ phải kết thúc ở trang 1 và trang 2.

Kiểm tra nhanh việc điền: `python build_report.py --config bia.example.json --out _preview_filled.docx` tạo bản xem thử toàn giá trị giả (tệp này không lên repo).

## 3. Sau khi đóng băng mã: đo và chụp lại

Số đo và ảnh trong `src/` ứng với commit ghi ở mục 4.2 của báo cáo. Khi mã đổi, làm lại theo thứ tự:

1. Dựng web, bật bản Chung kết, rồi chụp (cần Chromium của Playwright). Lệnh chụp **làm mới dữ liệu demo** trên máy chủ nên nó dừng nếu cổng API không phải máy chủ này ở chế độ OFFLINE. Cổng 8000 bận thì đặt `CUUNAN_API_PORT`, `NEXT_PUBLIC_API_BASE` lúc dựng web và `API_BASE` cho lệnh chụp cùng một cổng khác.

   ```bash
   cd backend && uv run python -X utf8 ../tools/chung_ket.py
   cd web && pnpm build && pnpm start -H 127.0.0.1
   cd web && node ../docs/HUIT-SSIIC-2026/bao-cao/hinh/src/chup-chung-ket.mjs <thư mục ảnh>
   cd docs/HUIT-SSIIC-2026/bao-cao/hinh/src && SHOTS=<thư mục ảnh> python copy_shots.py
   ```

   Lệnh chụp ghi `so-lieu.json` kèm ảnh: mã phiếu, điểm U, C, A, số dòng nhật ký và số yêu cầu ra ngoài máy. Mã phiếu đổi sau mỗi lần chụp, nên sửa lại mã nêu ở mục 4.3.1.
2. Đo S1: `cd backend && uv run cuunan-replay --json`. Sửa Bảng 4.4, các số dẫn lại ở Mở đầu, mục 2.8 và Kết luận, rồi sửa hằng số `S1` trong `hinh/src/bieu_do.py` và chạy lại tệp đó.
3. Lấy tổng số ca kiểm thử ở lượt CI của đúng commit đó cho Bảng 4.3.
4. Dựng lại báo cáo và mở PDF xem từng trang.

## 4. Mở tệp trong Word

- Khi mở, Word hỏi "This document contains fields that may refer to other files. Do you want to update the fields in this document?". Chọn **Yes** để làm mới mục lục, danh mục hình, danh mục bảng và số trang.
- Nếu đã chọn No hoặc vừa sửa nội dung: nhấn **Ctrl+A** rồi **F9**; nếu Word hỏi cách cập nhật mục lục, chọn "Update entire table".
- Bản dựng bằng `--word` đã có sẵn mục lục, nên chọn Yes hay No đều được.
- Bản dựng không qua Word bật `updateFields`, nên Word chạy ẩn (script tự động, chuyển PDF bằng COM) sẽ dừng ở hộp thoại hỏi cập nhật. Bản dựng bằng `--word` hoặc `--pdf` đã cập nhật mục lục nên không bật `updateFields`, và người sửa cuối trong thuộc tính tệp được đặt lại là "Nhóm DT38" sau khi Word lưu.
- Nếu tệp đang mở trong Word, bộ dựng không ghi đè được (lỗi `PermissionError`). Đóng Word rồi chạy lại, hoặc dùng `--out` để ghi ra tên khác.
- Các kiểu chữ nằm trong Styles: `Heading 1`–`Heading 3`, `Nội dung báo cáo`, `Caption`, `Nội dung bảng`, `Tài liệu tham khảo`. Sửa định dạng ở kiểu chữ, đừng sửa từng đoạn.

## 5. Xuất PDF từ Word

1. Mở tệp `.docx`, chọn Yes để cập nhật trường (hoặc Ctrl+A, F9).
2. Vào **File → Save As** (hoặc **Export → Create PDF/XPS**), chọn kiểu **PDF**.
3. Bấm **Options…**, đánh dấu **Create bookmarks using: Headings** để PDF có mục lục bên trái; giữ "Document properties".
4. Lưu, rồi mở PDF xem lại bìa (mỗi bìa đúng một trang), mục lục và số trang.

Trên Windows có Word, tùy chọn `--pdf` làm đủ các bước này.

## 6. Quy ước viết nguồn Markdown

- Dòng đầu mỗi tệp là tiêu đề cấp 1: `# CHƯƠNG n: TÊN CHƯƠNG`, `# MỞ ĐẦU`, `# KẾT LUẬN`, `# TÀI LIỆU THAM KHẢO`.
- Mục `## n.m Tên`, mục con `### n.m.k Tên`. Bộ dựng thêm dấu chấm sau số và in hoa tiêu đề cấp 2 như mục lục mẫu của BTC ("1.1. MỤC TIÊU HỆ THỐNG", "1.2.1. Hiện trạng tổ chức").
- Hình: một dòng riêng `![Hình n.k: Chú thích](../hinh/<tệp>.png)`, nhắc tới hình trong văn bản trước khi hình xuất hiện. Trong chú thích, dùng gạch ngang "–" thay cho dấu hai chấm thứ hai.
- Bảng: dòng `Bảng n.k: Chú thích` ngay trên bảng dạng ống (`| … |`); dòng đầu bảng là dòng tiêu đề.
- Hình, bảng ở Mở đầu và Kết luận đánh số `MĐ.k` và `KL.k` (ví dụ `Bảng MĐ.1`, `Bảng KL.2`) để không lẫn với số chương.
- Mục con của Mở đầu và Kết luận dùng `###` không đánh số, tránh trùng số với mục của các chương.
- Ảnh chụp màn hình đã cắt (`hinh/src/copy_shots.py`) ghi dpi để định bề rộng in; ảnh không ghi dpi (72) được in rộng hết vùng chữ.
- Danh sách `- ` hoặc `1. `; chữ đậm `**…**`; mã `` `…` `` (in phông Consolas); trích dẫn `[n]` hoặc `[n, m]`.
- Dòng công thức bắt đầu bằng một chữ in hoa rồi ` = ` (ví dụ `U = 100 × (…)`) được canh giữa.
- Ngoặc kép thẳng `"…"` được đổi thành ngoặc kép cong khi dựng.
- Tài liệu tham khảo: mỗi mục một đoạn `[n] …`; đường dẫn thành liên kết. Dấu † (tiêu đề dựng lại, cần mở nguồn sửa cho đúng chữ) không được in; đặt `"GIU_DAU_DAGGER": true` trong cấu hình nếu muốn in để rà.
- Ký hiệu, chữ viết tắt mới: thêm vào `plan/abbreviations.md` hoặc danh sách `EXTRA_ABBR` trong `build_report.py`. Bộ dựng cảnh báo chữ viết tắt có trong danh mục mà không còn dùng trong bài.
