# Hồ sơ nộp HUIT SSIIC 2026, đề tài DT38

Tài liệu nội bộ. Phần A là hồ sơ **Chung kết 08/01/2027**, soạn ngày 02/01/2027. Phần B là hồ sơ Vòng Loại 12/12/2026, giữ nguyên làm lịch sử. Tệp này không chứa họ tên, MSSV hay số điện thoại; bản đã điền tên chỉ lưu ngoài Git.

# Phần A. Chung kết 08/01/2027

## A1. Nộp gì

Thể lệ Điều 4 khoản 4c đòi báo cáo ngắn, slide, rồi thuyết trình kèm demo và trả lời vấn đáp. Mỗi đội 10–15 phút, trong đó 7–10 phút trình bày và 3–5 phút hỏi đáp. Chưa có thông báo nào của BTC trong repo nói hạn và kênh nộp cho Chung kết; nhóm trưởng cần hỏi.

| # | Hạng mục | Tệp | Trạng thái 02/01/2027 | Còn phải làm |
|---|---|---|---|---|
| 1 | Báo cáo Word và PDF | `bao-cao/BaoCao_ChungKet_DT38.docx` | Bản nháp đủ nội dung, số đo ở commit `92343919`. Chưa có thành viên nào đọc lại | Đọc lại; đo và chụp lại sau đóng băng (`bao-cao/README.md` mục 3); điền bìa |
| 2 | Slide | `trinh-bay/SlideChungKet_DT38.pptx` | Bản nháp: 10 slide nói và 4 slide phụ lục để trả lời câu hỏi. Chưa có thành viên nào đọc lại | Đọc lại; cập nhật số và ảnh (A3); điền bìa (A2) |
| 3 | Kịch bản nói | `trinh-bay/kich-ban-noi-chung-ket.md` | 9:20 [Mục tiêu], trong đó demo 4:00. Người nói từng slide mới là đề xuất, chưa ai bấm giờ | Chốt người nói, tập ba lượt có bấm giờ |
| 4 | Liên kết mã nguồn | `{{LINK_REPO}}` | Nhánh mặc định `main` chưa có bản Chung kết | Gộp lên `main`, hoặc dùng liên kết `…/tree/<commit đóng băng>`; mở thử ở cửa sổ ẩn danh |
| 5 | Video dự phòng | `demo-du-phong-08-01.webm` (ngoài Git) | Quay 30/12, giao diện trước bản ghép 31/12 | Quay lại sau đóng băng |
| 6 | Runbook demo | `11-runbook-chung-ket.md` | Máy đã bấm hết đường chính và các đường ngắn; chưa người nào bấm tay | Tập trên đúng laptop demo, rút mạng thật |
| 7 | Bộ hỏi đáp | `10-hoi-dap-van-dap.md` | Cập nhật 02/01/2027 | Điền câu về tập giữ riêng sau lần đo một lần |
| 8 | Khai báo sử dụng AI | `docs/KHAI-BAO-SU-DUNG-AI.md` | Cột người rà soát còn trống ở nhiều dòng | Đội điền trước khi gửi liên kết, ghi theo vai |

Đường dẫn trong bảng, trừ dòng 8, tính từ `docs/HUIT-SSIIC-2026/`.

## A2. Điền tên rồi dựng bản nộp

Báo cáo và slide dùng chung một tệp `bao-cao/bia.local.json` (chép từ `bia.example.json`; `.gitignore` đã loại). Dựng bản nộp vào thư mục **ngoài repo**:

```bash
cd docs/HUIT-SSIIC-2026/bao-cao
python build_report.py --config bia.local.json --out <ho-so-nop>/BaoCao_ChungKet_DT38_nop.docx --word --pdf <ho-so-nop>/BaoCao_ChungKet_DT38_nop.pdf
cd ../trinh-bay
python build_slides_chung_ket.py --config ../bao-cao/bia.local.json --out <ho-so-nop>/SlideChungKet_DT38_nop.pptx --script-out <ho-so-nop>/KichBanNoi_ChungKet.md --pdf <ho-so-nop>/SlideChungKet_DT38_nop.pdf
```

`NOI_THOI_GIAN` trong tệp JSON phải là tháng 01/2027 như ở `chung-ket.json`. Xong thì chạy lệnh tìm token ở mục 3.3 bên dưới, mở PDF xem từng trang, và chạy `git status`: không tệp nào chứa họ tên, MSSV được nằm trong repo.

## A3. Sau khi đóng băng mã 05/01/2027

1. Lấy số của đúng commit đóng băng: S1 bằng `cuunan-replay --provider none --json`, số ca kiểm thử từ lượt CI của commit đó.
2. Điền kết quả tập giữ riêng vào ba chỗ, kể cả khi số xấu: khóa `GIU_RIENG` trong bảng `DO` đầu `trinh-bay/build_slides_chung_ket.py`, câu 49 của `10-hoi-dap-van-dap.md`, mục đánh giá của báo cáo.
3. Chụp lại ảnh. Báo cáo theo `bao-cao/README.md` mục 3. Slide: bật máy chủ Chung kết và web như runbook mục 2, rồi chạy trong `web/`:

   ```bash
   node ../docs/HUIT-SSIIC-2026/trinh-bay/chup-slide.mjs <thư mục ảnh>
   cd ../docs/HUIT-SSIIC-2026/trinh-bay && python build_slides_chung_ket.py --anh <thư mục ảnh>
   ```

   Lệnh chụp **làm mới dữ liệu demo** của máy chủ. Slide 6 ghi số của báo cáo sau buổi diễn tập, slide 8 và 11 ghi số S1: đối chiếu lại với ảnh `bao-cao-buoi.png` vừa chụp và kết quả bước 1.
4. Xem từng slide trong PowerPoint, trên đúng máy sẽ trình chiếu: phông Segoe UI có sẵn trên Windows, máy Mac sẽ thay phông khác.

# Phần B. Vòng Loại 12/12/2026 (lịch sử)

Danh mục hồ sơ, nơi để từng tệp, trạng thái và việc còn phải làm trước khi nộp. Cập nhật 10/12/2026; dòng slide, liên kết mã nguồn và mục 3.2 cập nhật 11/12/2026.

Đường dẫn ghi từ gốc repo, trừ khi ghi "cạnh repo": khi đó là thư mục nằm cạnh thư mục repo trên máy của đội, không có trong Git.

## 1. BTC yêu cầu gì

| Yêu cầu | Nguồn | Ghi chú |
|---|---|---|
| Báo cáo ngắn mô tả đề tài | Thể lệ Điều 4 khoản 3c, Điều 5 khoản 3 | Viết theo Biểu mẫu báo cáo của BTC (nhận 10/12/2026): A4, Times New Roman 13, giãn dòng 1,3, lề trái 3,5 cm, ba lề còn lại 2,5 cm; bìa chính, bìa phụ, Lời cảm ơn, Mục lục, các danh mục, Mở đầu, Chương 1–4, Kết luận, Tài liệu tham khảo. Mẫu ghi: "Vòng 1 chưa yêu cầu cài đặt hệ thống. Tuy nhiên, khuyến khích các nhóm cài đặt một số chức năng chính của hệ thống." |
| Slide thuyết trình | Thể lệ Điều 4 khoản 3c, Điều 5 khoản 3 | Ghi mã đội DT38: Phiếu chấm có ô "Mã đề tài" |
| Liên kết mã nguồn hoặc video demo dự phòng (nếu có) | Thể lệ Điều 5 khoản 3 | Điều 6 cho BTC quyền kiểm mã nguồn, dữ liệu và sản phẩm thực tế |
| Trình bày ý tưởng cùng bản demo hoặc prototype trước Hội đồng giám khảo | Thể lệ Điều 4 khoản 3c; Thông báo số 2 mục II | 07h30 Thứ Bảy 12/12/2026, Hội trường C, 140 Lê Trọng Tấn, P. Tây Thạnh |
| Hạn và nơi nộp | Thể lệ Điều 5 khoản 3: "theo thời hạn thông báo" | **Chưa có.** Thông báo số 2 không nêu. Xem mục 5 |
| Thời lượng mỗi đội | Thể lệ Điều 6 (viết cho Chung kết): 10–15 phút, gồm 07–10 phút thuyết trình kèm demo, 03–05 phút vấn đáp | Vòng Loại chưa nêu. Đội chuẩn bị theo khung này và tập thêm bản khoảng 5 phút (`trinh-bay/phan-vai.md` mục 4.3) |
| Nhóm trưởng vào nhóm Zalo hỗ trợ "NhomHoTro_HUIT SSIIC 2026" | Thông báo số 2, lưu ý cuối mục II | Mã QR ở trang 8 tệp Thông báo số 2 gốc |

Khuyến nghị của đội (không phải quy định của BTC, `03-goi-y-chuan-bi.md` mục 2, 4, 5): demo chạy offline trên máy dự thi; video dự phòng 2–3 phút và ảnh chụp các màn chính; phân công người thuyết trình, người demo, người trả lời kỹ thuật.

Các tệp nguồn ở trên nằm trên nhánh `origin/docs/cap-nhat-context-tb2`, chưa có trên nhánh này. Đọc bằng `git show origin/docs/cap-nhat-context-tb2:<đường dẫn>`:

- `docs/HUIT-SSIIC-2026/00-CONTEXT.md` mục 5–7;
- `docs/HUIT-SSIIC-2026/01-the-le-day-du.md` Điều 4–6;
- `docs/HUIT-SSIIC-2026/03-goi-y-chuan-bi.md` mục 2, 4, 5;
- `docs/HUIT-SSIIC-2026/source/thong-bao-so-2-trich.md`, `source/bieu-mau-bao-cao-raw.md`, `source/phieu-cham-vong-loai-raw.md`.

## 2. Danh mục hồ sơ

| # | Hạng mục | Đường dẫn | Nộp BTC? | Trạng thái 10/12 | Còn phải làm |
|---|---|---|---|---|---|
| 1 | Báo cáo Word theo biểu mẫu | `docs/HUIT-SSIIC-2026/bao-cao/BaoCao_VongLoai_DT38.docx` (bản mặc định, token còn nguyên). Bản nộp: `bao-cao/BaoCao_VongLoai_DT38_nop.docx`, `.gitignore` đã loại | Có | Đã dựng từ `bao-cao/src/` (8 tệp) và `bao-cao/hinh/` (10 sơ đồ, 8 ảnh màn hình); là bản nháp; thư mục `bao-cao/` chưa commit | Đội rà nội dung; điền bìa, dựng bản `_nop` (mục 3.1) |
| 2 | Báo cáo PDF | `bao-cao/BaoCao_VongLoai_DT38_nop.pdf`, `.gitignore` đã loại | Có, nếu BTC nhận PDF | Chưa xuất | Tùy chọn `--pdf` (mục 3.1) |
| 3 | Slide | `docs/HUIT-SSIIC-2026/trinh-bay/SlideVongLoai_DT38.pptx`. Bản đã điền tên, PDF và kịch bản nói đã điền lưu ngoài Git (mục 3.2) | Có | Đã có: 10 slide 16:9, dựng bằng `trinh-bay/build_slides.py`; lời nói từng slide trong `trinh-bay/kich-ban-noi.md` (9:15, gồm 2:00 demo; nhóm trưởng nói slide 1–3, 8–10, người trình bày thứ hai nói slide 4–7) và trong ghi chú slide. Số kiểm thử và số S1 đo bằng CI trên `feat/khung-du-an` `c4fa129` ngày 11/12 | Đội rà nội dung; sau khi chốt mã sửa bảng `DO` đầu `build_slides.py` theo commit chốt; dựng bản điền tên và PDF (mục 3.2) |
| 4 | Liên kết mã nguồn | `{{LINK_REPO}}` | Có | Bản điền dùng gốc repo. Mã backend, web và runbook đã gộp vào nhánh tích hợp `feat/khung-du-an` (đầu nhánh 11/12: `c4fa129`); nhánh này chưa gộp vào `main` (PR #5 → #1 → `main`), nên trang gốc repo chưa hiện mã. Hồ sơ ở `docs/ho-so-vong-loai` | Liên kết tới commit chốt 16:00 ngày 11/12, có đủ backend, web, tài liệu; kiểm BTC mở được (mục 3.4) |
| 5 | Video demo dự phòng | `demo-assets/video/demo-du-phong-12-12.webm` (cạnh repo) và `demo-assets/video/README.txt` | Có, nếu BTC nhận (dạng tệp hay liên kết: hỏi BTC) | Đã có. 2 phút 07 giây, 1366×768, WebM, không tiếng, 33.926.252 byte. SHA-256 `b79fe9f1a94b35d3f41aadad04fc0b1f681e41985a60006e123800995f412434` (tính lại ngày 10/12, khớp `README.txt`). Quay tự động ngày 10/12 trên bản gộp `fix/gd0-an-toan` 7756e52 + `fix/gd0-ban-do-demo` 9f1b288, OFFLINE, chỉ bộ quy tắc, dữ liệu tổng hợp | Mã đổi sau bản quay thì quay lại tối 11/12 (runbook mục 8), sửa độ dài và SHA-256 ở `README.txt` và ở bảng này |
| 6 | Ảnh màn hình dự phòng | `demo-assets/shots/` (cạnh repo), 24 PNG | Không; dùng khi máy demo hỏng | Đã có, chụp 10/12 cùng bản gộp | Chép USB |
| 7 | Demo offline | Laptop demo, theo `docs/HUIT-SSIIC-2026/08-runbook-demo.md` | Trình diễn tại chỗ | Lần chạy thử cuối, máy vẫn nối mạng có chủ ý: móc kiểm toán socket ghi 0 lần backend kết nối hay tra tên miền ra ngoài qua 698 yêu cầu HTTP; trình duyệt 0/522 (chạy thử) và 0/533 (quay video) yêu cầu ra ngoài. **Chưa thử rút mạng thật** | Runbook mục 2.4 tối 11/12 |
| 8 | Runbook demo | `docs/HUIT-SSIIC-2026/08-runbook-demo.md` (nhánh `fix/gd0-ban-do-demo`) | Không, nội bộ | Có | In thẻ nhắc nhanh |
| 9 | Bộ hỏi đáp vấn đáp | `docs/HUIT-SSIIC-2026/10-hoi-dap-van-dap.md` | Không, nội bộ | 39 câu có bằng chứng, danh sách "Không nói"; đã soát số hai lần | Chạy lại `cuunan-replay` tối 11/12, số lệch thì sửa |
| 10 | Báo cáo ngắn | `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md` | Chỉ khi BTC muốn một bản ngắn riêng | Đã soát số hai lần. Còn ô `[Tên dự án]`, `[Tên đội]`, `[GVHD]`, `[Liên kết repo]`, `[Họ tên – vai trò]` | Nếu dùng: điền trên bản sao ngoài Git |
| 11 | Phân vai buổi thi | `docs/HUIT-SSIIC-2026/trinh-bay/phan-vai.md` | Không, nội bộ | Mới soạn | Điền tên trên bản in |
| 12 | Khai báo sử dụng AI | `docs/KHAI-BAO-SU-DUNG-AI.md` | Nằm trong repo, BTC đọc khi mở liên kết | Cột người rà soát còn trống | Đội điền trước khi gửi liên kết; ghi theo vai, không ghi họ tên, MSSV |

Mọi con số trong slide, báo cáo và lúc nói lấy từ `09-bao-cao-ngan.md` mục 5 và bảng số nhanh của `10-hoi-dap-van-dap.md`, luôn kèm lưu ý: S1 là kịch bản tổng hợp do đội tự làm, chạy OFFLINE, chỉ bộ quy tắc, số trong mẫu, nhãn chưa có người rà độc lập.

## 3. Việc phải điền trước khi nộp

| Ô | Token | Có ở đâu | Cách điền |
|---|---|---|---|
| Tên đề tài | `{{TEN_DE_TAI}}` | Bìa chính, bìa phụ báo cáo; slide 1 | Khóa `TEN_DE_TAI` trong `bia.local.json` (bìa tự in hoa); thay trong pptx |
| Tên sản phẩm | `{{TEN_SAN_PHAM}}` | Báo cáo: 15 chỗ trong `bao-cao/src/` và chữ vẽ sẵn trong Hình 2.1, 2.2; slide 1 và kịch bản nói; `09`, `10` và `demo-assets/video/README.txt` ghi `[Tên dự án]` | Khóa `TEN_SAN_PHAM`; dựng lại hai hình (mục 3.1 bước 2); thay trong pptx. Không tự đặt tên khi đội chưa chốt |
| Thành viên | `{{SV1}}` … `{{SV5}}` | Bìa báo cáo; slide 1 | Mỗi dòng theo mẫu BTC: "Mã sinh viên – Họ tên – Lớp". Ít hơn năm người: để `""` trong JSON (dòng bị bỏ khỏi bìa); xóa dòng thừa trên slide |
| Giảng viên hướng dẫn | `{{GVHD}}` | Bìa báo cáo; slide 1 | Khóa `GVHD`; thay trong pptx |
| Liên kết mã nguồn | `{{LINK_REPO}}` | Nơi BTC yêu cầu; slide nếu đội muốn ghi | Mục 3.4 |
| Mã đề tài | DT38, đã điền | Bìa báo cáo (khóa `MA_DE_TAI`); slide 1 | Chỉ kiểm lại |
| Người rà soát | — | `docs/KHAI-BAO-SU-DUNG-AI.md` | Ghi theo vai |

### 3.1. Báo cáo

Chạy trong `docs/HUIT-SSIIC-2026/bao-cao/` (chi tiết ở `bao-cao/README.md` mục 2–4):

1. Chép `bia.example.json` thành `bia.local.json`, sửa giá trị. Tệp `*.local.json` đã nằm trong `.gitignore`.
2. Dựng lại Hình 2.1 và Hình 2.2 có tên sản phẩm (cần Graphviz và Pillow):

   ```bash
   cd hinh/src
   TEN_SAN_PHAM="Tên đã chốt" PYTHONIOENCODING=utf-8 python build.py h2-1-use-case h2-2-quy-trinh-de-xuat
   cd ../..
   ```

3. Dựng bản nộp. Tùy chọn `--word`, `--pdf` cần Microsoft Word và `pywin32`, cập nhật mục lục, danh mục, số trang rồi xuất PDF:

   ```bash
   python build_report.py --config bia.local.json --out BaoCao_VongLoai_DT38_nop.docx --word --pdf BaoCao_VongLoai_DT38_nop.pdf
   ```

4. Mở PDF: mỗi bìa đúng một trang, mục lục có số trang, Hình 2.1 và 2.2 mang tên sản phẩm, không còn `{{`.

### 3.2. Slide

1. Sau khi chốt mã: sửa bảng `DO` ở đầu `trinh-bay/build_slides.py` theo commit chốt (số pytest, `pnpm test`, `replay-s1.json` của CI commit đó), chạy `python build_slides.py` để dựng lại bản token và commit.
2. Dựng bản nộp **ngoài repo** bằng cùng tệp `bia.local.json` của báo cáo (`SV1` là nhóm trưởng, `SV4` là người trình bày thứ hai; khóa riêng của báo cáo như `MA_COMMIT` được bỏ qua). `--pdf` cần PowerPoint và `pywin32`; script đóng PowerPoint sau khi xuất nếu không còn tệp nào khác đang mở:

   ```bash
   cd trinh-bay
   python build_slides.py --config <đường dẫn>/bia.local.json --out <ho-so-nop>/SlideVongLoai_DT38_nop.pptx      --script-out <ho-so-nop>/KichBanNoi_DT38.md --pdf <ho-so-nop>/SlideVongLoai_DT38_nop.pdf
   ```

3. Mở PDF xem từng trang: không chữ tràn, không còn `{{`. Hai ảnh ở slide 6 là vùng cắt, không có đầu trang web.
4. `trinh-bay/` chưa có luật `.gitignore` cho `*_nop.*`: không ghi bản nộp vào trong repo. Máy ít RAM: chạy một lệnh nặng một lúc.

### 3.3. Kiểm không còn token

Lệnh dưới in mọi token `{{...}}` còn sót trong tệp Word, PowerPoint. Không in gì là đạt. Lệnh không đọc được chữ vẽ trong ảnh, nên Hình 2.1, 2.2 phải xem bằng mắt.

```bash
python -c "
import re, sys, zipfile
for f in sys.argv[1:]:
    z = zipfile.ZipFile(f)
    for n in z.namelist():
        if n.endswith('.xml'):
            t = re.sub(r'<[^>]+>', '', z.read(n).decode('utf-8'))
            for m in sorted(set(re.findall(r'\{\{[^}]*\}\}', t))):
                print(f, n, m)
" BaoCao_VongLoai_DT38_nop.docx SlideVongLoai_DT38_nop.pptx
```

Chạy trong thư mục chứa hai tệp, hoặc ghi đường dẫn đầy đủ. Lệnh đã thử trên `BaoCao_VongLoai_DT38.docx` mặc định và in đủ tám token.

Sau đó chạy `git status` ở gốc repo: không được có `bia.local.json`, tệp `*_nop.*` hay tệp nào chứa họ tên, MSSV.

### 3.4. Liên kết mã nguồn

- Liên kết trỏ tới commit chốt 16:00 ngày 11/12 (mã commit ghi ở runbook mục 4.4), trên nhánh hoặc tag có đủ `backend/`, `web/`, `docs/`. Mã đã gộp ở `feat/khung-du-an`, nhưng `main` (nhánh mặc định) chưa có mã: nếu `LINK_REPO` là gốc repo thì BTC mở ra sẽ không thấy `backend/`, `web/`. Hoặc gộp lên `main`, hoặc dùng liên kết dạng `…/tree/<commit chốt>`.
- Kiểm BTC mở được: repo công khai thì mở thử ở cửa sổ ẩn danh; repo riêng tư thì hỏi BTC tài khoản cần mời.
- Kiểm repo không chứa họ tên, MSSV, số điện thoại thật, email gốc của BTC (các tệp này đã nằm trong `.gitignore`).
- `docs/KHAI-BAO-SU-DUNG-AI.md` đã điền cột người rà soát.

## 4. Thứ tự làm tối 11/12

Chi tiết theo giờ và người làm ở `trinh-bay/phan-vai.md` mục 5.1.

1. 16:00 chốt mã, ghi mã commit.
2. Chạy `pytest` và `cuunan-replay --provider none --json` trên commit chốt; số lệch bảng số nhanh thì sửa `10`, slide, báo cáo.
3. Runbook mục 2.2–2.4: nền bản đồ, ba lượt diễn tập, ngắt mạng thật.
4. Mã đổi sau 10/12 thì quay lại video, cập nhật SHA-256 ở mục 2.
5. Điền token, dựng báo cáo và slide bản nộp, kiểm theo mục 3.3.
6. Nộp nếu BTC đã chỉ kênh; chưa có thì mang theo trên USB (mục 5).
7. Chép USB, in bản in, sạc máy.

## 5. Câu hỏi mở gửi BTC

Đến lúc soạn tệp này (10/12), tài liệu trong repo chưa ghi câu trả lời nào của BTC về:

1. Hạn nộp và kênh nộp báo cáo, slide, liên kết mã nguồn, video (email, biểu mẫu trực tuyến, thư mục chia sẻ hay nộp tại chỗ); có cần bản in không.
2. Định dạng: báo cáo `.docx` hay PDF; slide `.pptx` hay PDF; video gửi tệp (33,9 MB) hay liên kết.
3. Thời lượng mỗi đội và thứ tự trình bày ở Vòng Loại. Suy luận, chưa được BTC xác nhận: 42 bài dự thi × 10–15 phút là 7–10,5 giờ, dài hơn buổi sáng 07:30–11:30.
4. Đội có được dùng laptop riêng để demo không; máy chiếu nhận cổng gì.

Nhóm trưởng gửi trong nhóm Zalo "NhomHoTro_HUIT SSIIC 2026", hoặc email Trưởng BTC (địa chỉ ở `00-CONTEXT.md` mục 12, nhánh `origin/docs/cap-nhat-context-tb2`). Mẫu tin:

> Dạ, em là nhóm trưởng đội DT38. Nhờ BTC cho em hỏi về Vòng Loại sáng 12/12: (1) Báo cáo, slide và liên kết mã nguồn hoặc video dự phòng nộp qua kênh nào, hạn lúc nào, có cần bản in không ạ? (2) Báo cáo nộp .docx hay PDF, slide nộp .pptx hay PDF? (3) Mỗi đội trình bày bao nhiêu phút và theo thứ tự nào ạ? (4) Đội có được dùng laptop riêng để demo không, máy chiếu dùng cổng HDMI hay cổng khác ạ? Em cảm ơn BTC.

Ghi câu trả lời vào bảng mục 1 khi có. Tới tối 11/12 vẫn chưa có trả lời: mang mọi bản điện tử trên USB (báo cáo PDF và Word, slide PDF và pptx, video, liên kết mã nguồn ghi trong tệp văn bản) cùng 1 bản in báo cáo; hỏi ở bàn điểm danh sáng 12/12.
