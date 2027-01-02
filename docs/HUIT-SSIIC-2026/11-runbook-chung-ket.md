# Runbook demo Chung kết 08/01/2027

> Tài liệu nội bộ của đội Kairos, viết ngày 25/12/2026 trên commit `0e337cf2`, sửa ngày 02/01/2027 theo bản ghép (PR #276): mục 6.3 tới 6.9 nay
> bấm trên web. Bản 12/12 (`08-runbook-demo.md`) giữ làm lịch sử.
>
> - **Cách chạy** (Vai A chốt ngày 25/12/2026): một laptop có tên, chạy thẳng bằng `uv` và `pnpm`, OFFLINE, không Docker. Điện thoại qua mạng
>   LAN chỉ là phần thêm. Laptop demo: `____________________`. Laptop dự phòng: `____________________`.
> - **Bộ quy tắc và người đọc thứ hai** (Vai A chốt ngày 25/12/2026, `infra/offline/demo.env`). Người đọc thứ hai là bộ phân loại thống kê
>   học từ tin do AI viết; nó chỉ chuyển một tin P3 sang người trực, không đặt và không hạ mức. Không có mô hình ngôn ngữ; muốn xem thì trình diễn riêng.
>   Các số ghi ở mục 10 đo trước khi bật người đọc thứ hai: chạy lại ở mục 2 bước 3 rồi mới nói.
> - Đường chính và các đường ngắn trên web đã được trình duyệt tự động bấm hết ngày 02/01/2027, trên máy chủ thật ở chế độ OFFLINE
>   (`web/e2e/final-rehearsal.spec.ts`, ba ca; cách chạy ở mục 10). **Chưa có người nào bấm tay.** Chỗ nào còn nhãn **(chưa bấm thử)** thì máy
>   cũng chưa bấm.
> - Lệnh viết cho PowerShell trên Windows, chạy từ thư mục gốc repo.
> - Nhãn [Mục tiêu]: con số mong muốn, chưa đo.

## Thẻ nhắc nhanh (in một trang, để cạnh laptop)

| Việc | Làm gì |
|---|---|
| Cửa sổ 1, backend | `cd backend` rồi `uv run --no-sync python -X utf8 ../tools/chung_ket.py`. Chờ tới một phút |
| Cửa sổ 2, web | `cd web` rồi `pnpm start -H 127.0.0.1` |
| Cửa sổ 3, lệnh diễn | Khối lệnh ở mục 4, sau đó gõ `buoc lenh`, `buoc tinh`… |
| Kiểm backend | `curl.exe -s http://127.0.0.1:8000/health`: `OFFLINE`, `"llm_provider":"none"`, `"second_reader":"second-reader-1"`, `"ledger_valid":true`, `"store_durable":true` |
| Kiểm bản đồ | `curl.exe -s http://127.0.0.1:3000/basemap-status`: `{"tiles":true,"labels":true}` |
| Bàn trực | http://127.0.0.1:3000, vai **Người chỉ huy** |
| Cổng người dân | http://127.0.0.1:3000/gui-yeu-cau, cửa sổ hẹp bên phải |
| Đường chính | Phát S1 → mở một P1 → tin của giám khảo → sự vụ gộp → phương án → đội nhận → kiểm tra chuỗi |
| Số nói được | 77 tin thành 59 sự vụ, 21 P1, 15 chờ người duyệt; không P1 nào của S1 bị xếp thấp khi tin đến. S1 là tập phát triển |
| Dữ liệu rối | Diễn tập → **Dừng** → **Làm mới dữ liệu demo** → **Làm mới dữ liệu**, phát lại (khoảng 65 giây) |
| Backend treo | Cửa sổ 1: `Ctrl+C`, chạy lại. Dữ liệu còn nguyên, trang tự nối lại |
| Quá 30 giây chưa phục hồi | Mở `demo-du-phong-08-01.webm` (Hiếu quay 30/12, 78 giây, giao diện trước bản ghép 31/12; [biên bản](12-kiem-chung-30-12.md)) |
| Không bao giờ | Bật mô hình ngôn ngữ trên sân khấu; dùng tên thật hay số thật; phê duyệt khi đang phát lại |

## 1. Buổi thi và cách chấm

Chung kết ngày 08/01/2027, 07:30–11:30. Mỗi đội 10–15 phút: 7–10 phút trình bày và demo, 3–5 phút hỏi đáp, năm giám khảo
(`00-CONTEXT.md` mục 5 và 8). Trọng số từng tiêu chí chưa công bố.

| Tiêu chí (`00-CONTEXT.md` mục 7) | Chỗ thể hiện trong demo |
|---|---|
| Phân tích bài toán, tính cấp thiết | Hàng đợi đầy lên trong một phút (bước 1) |
| Thông minh, đổi mới | Gộp có lý do, xếp mức có luật, phương án theo giờ tới nơi (bước 2, 4, 5) |
| Chất lượng kỹ thuật, độ hoàn thiện | Tin gõ tại chỗ đi trọn đường (bước 3 tới 6), rút mạng vẫn chạy, chuỗi nhật ký (bước 7) |
| Khả thi, giá trị, hướng phát triển | Các đường ngắn ở mục 6: thu hồi lệnh, bàn 113 mô phỏng, tổng quan tỉnh, chạy 72 giờ |
| Trình bày, demo, vấn đáp | Nói giới hạn trước khi bị hỏi (mục 9), phiếu `10-hoi-dap-van-dap.md` |

**Slide:** `trinh-bay/SlideChungKet_DT38.pptx`, lời nói từng trang ở `trinh-bay/kich-ban-noi-chung-ket.md`. Bốn trang phụ lục ở cuối chỉ mở khi được
hỏi.

**Phân vai.** *Người thao tác* chỉ bấm và gõ. *Người trình bày* nói, mời giám khảo đọc tin. *Người trực máy* nhìn cửa sổ lệnh,
bấm giờ, đếm 30 giây khi có sự cố và mở video dự phòng trên laptop thứ hai. Tên từng người ghi tay: `________ / ________ / ________`.

## 2. Tối trước (07/01, còn mạng)

Mã đóng băng ngày 05/01. Sau đó chỉ sửa lỗi chặn demo.

1. [ ] `git status` sạch, đúng commit đã chốt. Ghi `git rev-parse --short HEAD`: `____________`.
2. [ ] Trong `backend`: `uv sync`, rồi `uv run --no-sync pytest -q`. Phải xanh hết.
3. [ ] Trong `backend`, lấy lại số của S1 trên đúng bản này:

   ```powershell
   $env:PYTHONIOENCODING="utf-8"; $env:CUUNAN_MODE="OFFLINE"; $env:CUUNAN_LLM_PROVIDER="none"; $env:CUUNAN_SECOND_READER="true"
   uv run --no-sync cuunan-replay --provider none --json
   ```

   So với mục 10. Lệch dòng nào thì sửa số trên slide, thẻ và phiếu hỏi đáp trước khi nói.
4. [ ] Trong `web`: `pnpm install --frozen-lockfile`, `pnpm exec next telemetry disable`, `pnpm build`.
5. [ ] Nền bản đồ không nằm trong Git. Hai lệnh sau phải trả `True`:

   ```powershell
   Test-Path web/public/tiles/vn-dak-lak.pmtiles
   Test-Path "web/public/basemaps-assets/fonts/Noto Sans Regular/0-255.pbf"
   ```

   Thiếu thì chép từ USB của đội, hoặc chạy `node scripts/fetch-tiles.mjs --run --assets` trong `web` khi còn mạng.
   Chép xong phải khởi động lại web.
6. [ ] USB: hai thư mục bản đồ kèm `SHA256SUMS.txt` (cách làm ở `08-runbook-demo.md` mục 2.5), slide PDF, video dự phòng,
   `git bundle create` của repo, tài liệu này.
7. [ ] Video dự phòng: Hiếu đã quay luồng chính ngày 30/12 (`demo-du-phong-08-01.webm`, có nhãn dữ liệu tổng hợp và phụ đề), nhưng màn hình
   đã đổi ở bản ghép 31/12. Quay lại sau khi đóng băng mã, giữ tên tệp, rồi mở thử trên máy phụ.
8. [ ] Ổ đĩa còn chỗ: `Get-PSDrive C, D` phải còn ít nhất 5 GB ở cả ổ hệ thống lẫn ổ chứa repo. Ngày 25/12 ổ C của máy phát triển
   đầy, và nút làm mới dữ liệu demo bị từ chối cho tới khi dọn chỗ.
9. [ ] Máy: cắm sạc, tắt ngủ, tạm dừng Windows Update, bật "Không làm phiền", thoát mọi ứng dụng nhắn tin. Tỉ lệ màn hình 100%, thử
   với máy chiếu. Hồ sơ trình duyệt sạch.
10. [ ] In thẻ nhắc nhanh, mục 7 và phiếu hỏi đáp.

## 3. Chạy trọn một lượt với mạng đã rút

1. [ ] Tắt Wi-Fi, rút cáp, bật chế độ máy bay. Đóng trình duyệt, dừng cả ba cửa sổ lệnh.
2. [ ] Khởi động theo mục 4, mở http://127.0.0.1:3000 bằng `Ctrl+F5`. Bản đồ phải có nền và nhãn tiếng Việt.
3. [ ] Đi trọn mục 5, bấm giờ. Trong lúc S1 đang phát, chạy ở cửa sổ 3:

   ```powershell
   $apiPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen).OwningProcess | Select-Object -First 1
   Get-NetTCPConnection -OwningProcess $apiPid | Where-Object RemoteAddress -notin '127.0.0.1','::1','0.0.0.0','::'
   ```

   Lệnh thứ hai không được in dòng nào. Có dòng nào thì ghi lại địa chỉ, dừng dùng bản đó. Chạy thêm một lần khi còn mạng, vì
   lúc rút mạng một kết nối hỏng ngay có thể không kịp hiện.
4. [ ] Mở F12, thẻ Network: không yêu cầu nào ra ngoài `127.0.0.1`. **(chưa bấm thử)**
5. [ ] Thử hai cách phục hồi: `Ctrl+C` rồi chạy lại backend; làm mới dữ liệu demo.
6. [ ] Làm ba lượt liên tiếp, ghi vào bảng dưới. Bảng này cũng là biên bản của F27 T033.

| Lượt (mạng đã rút) | Ngày giờ, commit | Máy | Tổng thời gian đường chính | Bước chậm nhất | Sự cố, cách xử lý | Người ghi (vai) |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

Các việc OFFLINE khác cần đúng laptop demo và người làm. Làm chung một buổi khi mạng đã rút:

- [ ] F02 T048 và T050: `specs/002-decision-ledger/quickstart.md` mục 1 tới 8.
- [ ] F05: `specs/005-multichannel-intake/quickstart.md` mục 1 tới 3.
- [ ] F06: `specs/006-vi-text-normalise/quickstart.md` mục 1 tới 3.
- [ ] F07 T049: `specs/007-typed-extraction/quickstart.md` mục 1 và 4. Mục 4 và việc T020 cần mô hình cục bộ. Bản Chung kết không chạy
  mô hình ngôn ngữ nên Vai A quyết có làm hay không.
- [ ] F08 T031: `specs/008-admin-unit-location/quickstart.md` mục 1 tới 5.
- [ ] F09 T047: `specs/009-dedup-clustering/quickstart.md` mục 1 tới 5.
- [ ] F27 T033: ba lượt ở bảng trên, đối chiếu `specs/027-deploy-ci/quickstart.md` mục 5, rồi chép vào mục 7 của tệp đó. Lệnh
  phát lại ở đó nay cần danh tính người chỉ huy; bấm trên màn Diễn tập là đủ.

## 4. Khởi động (sáng 08/01)

**Cửa sổ 1, backend.** Lần đo ngày 25/12 máy chủ lên sau 10 tới 46 giây, lúc máy đang rất bận.

```powershell
cd backend
uv run --no-sync python -X utf8 ../tools/chung_ket.py     # http://127.0.0.1:8000
```

Lệnh tự đặt cấu hình Chung kết (OFFLINE, không mô hình ngôn ngữ, bật người đọc thứ hai, lưu xuống đĩa), kiểm cổng, ổ đĩa, nền bản đồ, bản dựng web và
commit, rồi mới bật máy chủ. Thêm `--kiem` để chỉ kiểm. Lên xong thì mở `http://127.0.0.1:8000/health`, phải thấy `"mode":"OFFLINE"` và
`"second_reader":"second-reader-1"`. Không thấy dòng sau là người đọc thứ hai chưa bật.

**Cửa sổ 2, web.**

```powershell
cd web
$env:NEXT_TELEMETRY_DISABLED = "1"
pnpm start -H 127.0.0.1                     # http://127.0.0.1:3000; cảnh báo "standalone" là vô hại
```

**Cửa sổ 3, lệnh diễn.** Dự phòng khi web hỏng, và cho hai việc chưa có màn hình: nhãn từ việc người trực (6.8), tin SMS giả lập (6.12).

```powershell
cd backend
$env:PYTHONIOENCODING = "utf-8"; [Console]::OutputEncoding = [Text.Encoding]::UTF8
function buoc { uv run --no-sync python -X utf8 ../tools/demo_buoc.py @args }
function diemdanh { uv run --no-sync python -X utf8 ../tools/demo_diem_danh.py @args }
buoc tinh                                   # in được bảng là cửa sổ này dùng được
```

**Làm ấm rồi làm sạch.** Lần đề xuất phương án đầu tiên sau khi khởi động từng mất 17 giây trên máy đang bận; các lần sau 2 tới 4
giây. Vì vậy chạy thử một vòng trước khi ra sân khấu:

1. Góc phải thanh trên, chọn vai **Người chỉ huy**.
2. **Diễn tập** (`/dien-tap`): ô **Kịch bản** chọn `S1-dong-dak-lak-2025-11`, tốc độ **2000×**, bấm **Bắt đầu phát**, chờ 77/77.
3. **Điều động** (`/dieu-dong`): bấm **Đề xuất phương án**, chờ có lệnh, không duyệt.
4. **Diễn tập**: **Làm mới dữ liệu demo** → **Làm mới dữ liệu**. Bàn trực phải trống.
5. Từ lúc này tới lúc phát, đừng bấm thao tác nào ghi nhật ký (đề xuất phương án, đổi mức, gọi lại). Lỡ bấm thì **Bắt đầu phát** báo 409
   "đồng hồ lùi": làm mới lần nữa.
6. Mở sẵn: Diễn tập, Bàn trực, Điều động, Thẻ nhiệm vụ của đội, Báo cáo. Cửa sổ thứ hai hẹp khoảng 420 px, đặt bên phải, mở cổng người dân.

## 5. Đường chính, khoảng 4 phút [Mục tiêu]

Phần máy chủ của cả đường này đã chạy liền một mạch hai lần ngày 25/12 (mục 10). Thời gian người bấm và nói chưa ai đo.

Mở lời: "Kairos giúp bàn trực cấp xã xử lý tin kêu cứu trong lũ. Hôm nay sản phẩm chạy trên một laptop, không có mạng, bằng bộ
quy tắc và một bộ soát thống kê nhỏ, không có mô hình ngôn ngữ. Mọi dữ liệu là tổng hợp."

| Bước, giờ | Bấm gì | Hiện ra | Nói gì | Hỏng thì |
|---|---|---|---|---|
| 1. 0:00 | Diễn tập (`/dien-tap`): S1, 2000×, **Bắt đầu phát** | Số tin đã phát chạy lên; hết 77 tin sau khoảng 65 giây | "77 tin tổng hợp, dựng theo diễn biến lũ phía đông Đắk Lắk tháng 11/2025. 36 giờ gói trong một phút." | Báo 409: làm mới dữ liệu demo, phát lại |
| 2. 0:15 | Bàn trực (`/`): bấm một sự vụ P1, thẻ **Lý do** | Mức, luật đã kích hoạt, dòng "Bộ luật xếp mức, máy không tự quyết." | "Mức ưu tiên do luật đặt, không do mô hình ngôn ngữ. Mỗi mức kèm lý do. Chỉ con người được hạ P1." | Hàng đợi chưa kịp đầy: chờ vài giây, nói tiếp về bài toán |
| 3. 0:50 | Cổng người dân (`/gui-yeu-cau`): gõ đúng từng chữ tin giám khảo đọc, **Gửi yêu cầu** | "Đã ghi nhận, giữ máy bên mình", mã phiếu, "Đây chưa phải xác nhận cứu hộ." Tin hiện ở bàn trực sau 1 tới 2 giây | "Mời thầy cô đọc một tin cầu cứu. Không dấu, sai chính tả nhẹ hay tên xã cũ đều được. Xin đừng dùng tên hay số thật." | Không ai đọc: gõ tin mẫu A. Cổng lỗi: nhập ở bàn trực (phím `C`) |
| 4. 1:30 | Bàn trực: mở sự vụ ở xã Hòa Thịnh có nhãn **4 tin gộp**, thẻ **Bằng chứng** | "Tin đã gộp · 4", vị trí kèm sai số | "Bốn người báo cùng một nhà, bàn trực thấy một sự vụ. Không chắc cùng một nhà thì máy chỉ gắn cờ, không tự gộp." | Không thấy: mở sự vụ có nhãn "3 tin gộp" |
| 5. 2:10 | Điều động (`/dieu-dong`), **khi đã phát xong**: **Đề xuất phương án** → **Phê duyệt … lệnh** → **Giao … nhiệm vụ** | Danh sách lệnh, phút tới nơi, "Chưa có đội phù hợp: …", dấu ĐÃ DUYỆT | "Máy lo P1 trước, chọn cách để người nguy hiểm nhất được tới sớm. Máy chỉ đề xuất, người chỉ huy duyệt. Thiếu đội thì nói thẳng là thiếu." | "Phương án không có lệnh nào": đang có phương án chờ duyệt, kéo xuống duyệt phương án đó |
| 6. 3:00 | Đổi vai **Đội trưởng**; Thẻ nhiệm vụ của đội (`/doi`): chọn đội có lệnh, **Nhận nhiệm vụ, lên đường** | Nút kế tiếp "Đã tới" | "Đội bấm trên điện thoại. Bàn trực biết ai đã nhận, ai còn im lặng." | Nút xám: xem lại vai và đội đã chọn |
| 7. 3:30 | Đổi về **Người chỉ huy**; Báo cáo (`/bao-cao`), thẻ **Nhật ký quyết định**, **Kiểm tra chuỗi** | "Chuỗi hợp lệ, … dòng" | "Mọi quyết định của máy và của người đều nằm trong một chuỗi. Sửa một dòng là phát hiện được." | Dùng tệp xuất ở mục 6.10 |

**Báo động đội im lặng trên đường này.** Lệnh giao mà không đội nào bấm Nhận sau 10 phút giờ kịch bản thì bàn trực báo "Đội im lặng".

- Duyệt **sau khi phát xong** (đúng như bước 5): đồng hồ chạy theo giờ thật, nên không có báo động nào trong 10 phút tiếp theo. Tới phút thứ
  10 thì mọi lệnh chưa nhận báo cùng lúc: đo được 17 báo động. Web chỉ hiện cùng lúc ba thông báo.
- Duyệt **khi đang phát**: báo động tới trong vài giây. Đo được 8 báo động sau 4 giây ở 600× (8 lệnh), 20 báo động ở 2000× (20 lệnh).
- Thấy báo động thì làm một trong hai việc: bấm **Nhận nhiệm vụ, lên đường** trên thẻ của đội, hoặc dùng luôn làm chuyện ở mục 6.3. Nói: "Đây là
  đội mô phỏng chưa bấm Nhận, hệ thống nhắc đúng như thiết kế."

**Tin mẫu** (đã chạy lại ngày 25/12 trên dữ liệu S1 vừa phát xong, mục 10):

| Tin | Kết quả | Nói gì |
|---|---|---|
| A. `nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi` | P1, 4 người, xã Hòa Mỹ; chi tiết ghi tên cũ Hòa Mỹ Đông | "Không dấu, tên xã cũ, vẫn ra đúng xã mới." |
| B. `Nước lên tới mái rồi, thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt, cứu với` | P1 | "Luật nước tới mái và người không tự đi được." |
| C. `cứu với nước lên nhanh quá có ông già 90 tuổi` | P1, thiếu vị trí | "Máy không đoán vị trí. Người trực gọi lại rồi ghim." |
| D. `Nhà tôi không bị ngập, chỉ cần ít gạo, xã Hòa Mỹ` | P3 | "Không phải tin nào cũng là P1." |
| E. `Hàng xóm đã an toàn rồi, nhưng nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh còn 3 người trên mái nhà, nước vẫn lên` | P1 | "Câu 'đã an toàn' của hàng xóm không xóa nguy hiểm của nhà này." |
| F. Địa chỉ ngoài tỉnh, xin nước uống | Chờ người duyệt, thiếu vị trí | "Ngoài địa bàn thì hỏi lại, không tự điều đội." |

Tin của giám khảo bị xếp sai mức thì nói thẳng: "Bộ quy tắc còn sai với câu lạ. Vì vậy người trực luôn xem lại." Bấm **Đổi mức**, chọn mức
đúng, ghi lý do.

Tin "hết thuốc" (Vai A chốt ngày 25/12 và 30/12): hết thuốc sống còn (insulin, thuốc hen, tim, động kinh, chống đông, chống thải ghép, dịch lọc, ôxy) là P1,
kể cả khi người nhà nói vẫn khỏe. Hết thuốc bệnh mạn tính khác là P2, có triệu chứng thì P1. Hết thuốc thông thường là P2.

## 6. Đường ngắn cho phần hỏi đáp

Mỗi đường dưới một phút, trừ chỗ có ghi. **Việc khác** là nút **⋯** cuối thanh bên trái. Mã sự vụ là mã sáu ký tự trên màn Bàn trực.
Lệnh ở cửa sổ 3 chỉ nối tới máy này và từ chối chạy khi máy chủ báo dữ liệu không phải tổng hợp.

### 6.1. Gộp và gắn cờ

1. Cổng người dân, gửi lần lượt hai tin, cùng số `0900000121`:
   - `Nước ngập tới ngực, nhà 4 người và bà cụ 80 tuổi kẹt ở thôn Phú Hữu xã Hòa Thịnh, cứu với`
   - `Mẹ tôi 80 tuổi cùng 3 người nữa kẹt ở nhà thôn Phú Hữu xã Hòa Thịnh, nước tới ngực, gọi giúp`
2. Bàn trực: một sự vụ P1, "2 tin gộp". Tra mã phiếu thứ hai vẫn ra trạng thái.
3. Gửi tiếp tin mẫu B rồi `Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh còn 3 người trên mái nhà, nước vẫn lên`. Kết quả là **hai** sự vụ. Thẻ
   **Nhật ký** ghi "Nghi trùng, chưa gộp" với lý do "chưa có chi tiết riêng nào cho thấy là cùng một nhà".
4. Muốn gộp tay: nút **⋯** → **Gộp sự vụ khác vào đây**, ghi lý do. Gộp nhầm thì **Tách tin ra**.

Nói: "Gộp nhầm hai nhà thì một nhà mất cứu, nên khi chưa chắc máy để người quyết."
Hỏng thì: chỉ vào sự vụ "4 tin gộp" có sẵn của S1.

### 6.2. Phương án, duyệt và giờ tới nơi

1. Điều động: chỉ cột phút tới nơi, "điểm 2/3" của đội đi nhiều nơi, mục "Chưa có đội phù hợp".
2. Đổi vai **Cán bộ trực xã**, bấm **Gửi thử để xem lá chắn chính sách**: bị chặn, câu "POL-004: Chỉ người chỉ huy mới được giao nhiệm vụ". Cần một
   phương án đang chờ duyệt.

Nói: "Bản trước chọn tổng quãng đường ngắn nhất. Bản này lo cho nhiều sự vụ có đội nhất, rồi chọn cách tới sớm nhất. Trên 60 kịch bản tổng hợp, P1 được tới sớm
hơn trung bình 2,8 phút, khoảng tin cậy 95% từ 0,7 tới 5,5 phút." Nguồn: `eval/routing/BAO-CAO-GIO-TOI.md`, 24/12/2026, mã ở commit
`bf707681`; bộ giải còn được sửa sau đó và bộ 60 kịch bản không chạy lại.
Phút tới nơi, nói đúng như màn hình: "Ca nô: đường chim bay nhân 1,4. Xe: theo đường OpenStreetMap lưu sẵn, tốc độ giả định, chưa tránh vùng ngập. Chỗ nào xe
không vào tới nơi thì dòng lệnh ghi còn cách bao xa." Bản demo không tự tìm đường vòng; vẽ một vùng chặn thì các lệnh cắt qua nó có cảnh báo.
Hỏng thì: nói từ ảnh chụp phương án.

### 6.3. Đội im lặng, thu hồi lệnh

Dùng ngay phương án vừa duyệt ở đường chính. Điều động, mục **Lệnh đã giao**:

1. Chọn một lệnh ghi "chờ đội bấm Nhận", bấm **Thu hồi lệnh**, ghi lý do `Đội chưa bấm Nhận, gọi không được`, bấm **Thu hồi lệnh**. Hộp xác nhận nói rõ
   hậu quả: thẻ của đội hết hiệu lực, sự vụ giữ mức ưu tiên và về hàng chờ. Bấm **Thu hồi lệnh** lần nữa.
2. Cán bộ trực không thấy nút này; chỉ người chỉ huy thu hồi được.
3. Khi có báo động im lặng, hàng lệnh có **Chưa gọi được** và **Đã liên lạc được đội**. Ghi kết quả gọi thì báo động đổi theo.

Đội vừa bị thu hồi không được đề xuất lại cho đúng sự vụ này tới khi có tin của đội. Lệnh mà đội đã bấm Nhận thì không thu hồi được: phải gọi đội.

Muốn thấy báo động "Đội im lặng" nổi lên trên bàn trực (khoảng một phút): làm mới dữ liệu, phát S1 ở **600×**, **Số tin tối đa** 20. Khi được 12 tin
(khoảng 37 giây) thì đề xuất và phê duyệt. Vài giây sau báo động hiện ra. Đường này xóa dữ liệu của đường chính nên để sau cùng.
Nói: "Im lặng không có nghĩa là đội đã đi. Hệ thống nhắc, người chỉ huy quyết." Ngưỡng 10 phút và 30 phút là [Mục tiêu].
Hỏng thì: `buoc lenh`, rồi `buoc thu-hoi MÃ --ly-do "…"` hoặc `buoc goi-doi MÃ --duoc`.

### 6.4. Bàn 113 mô phỏng

1. Cổng người dân: `Có người lạ phá cửa trộm đồ nhà dân đi sơ tán ở thôn Mỹ Xuân xã Hòa Thịnh, gọi 0900000123`. Ghi lại mã phiếu.
2. Bàn trực, vai **Cán bộ trực xã**: mở sự vụ, **⋯** → **Chuyển 113, 114, 115**, nơi nhận **Công an 113**. Tờ này để người trực tự gọi.
3. Mở **Gửi kèm thẻ điện tử (mô phỏng)**. Chọn việc "sập nhà": hệ thống trả lời việc này của 114, không gửi. Chọn "trộm cướp": hiện đúng bảy
   dòng sẽ gửi, không có số điện thoại. Bấm **Đề nghị gửi thẻ mô phỏng**.
4. Đổi vai **Người chỉ huy**. Điều động, mục **Chờ người có thẩm quyền**: **Duyệt và gửi thẻ**, xác nhận.
5. **Việc khác** → **Bàn 113 (mô phỏng)**: gói vừa tới, mã tiếp nhận `MP-113-…`, bên nhận đọc được gì.

Bản không cần máy chủ: `uv run --no-sync python -m cuunan.interop` trong `backend` (khoảng nửa phút).
Nói: "Đây là bàn mô phỏng do đội dựng. 113 thật chưa nối và chưa biết việc này. Hệ thống không thay 112, 113, 114, 115."
Hỏng thì: `buoc ban-113 MÃ --viec trom_cuop`.

### 6.5. Báo cáo sau buổi diễn tập

Diễn tập, sau khi phát xong: **Xem báo cáo**. **Tải báo cáo** ra tệp đầy đủ. Chưa phát kịch bản nào thì màn nói rõ là chưa có.
Chỉ vào ba chỗ: P1 bị xếp thấp (0 trên 16 sự vụ), gộp nhầm hai hộ (1 cặp tin), bỏ sót tin cùng hộ (16 cặp tin, 4 cặp đã có cờ). Số ngày 02/01/2027.
Nói: "Máy tự chấm mình sau mỗi buổi tập, kể cả chỗ sai. Đây là số của buổi tập trên S1, không phải hiệu quả cứu nạn thật."
Hỏng thì: mở tệp đã tải tối trước, hoặc `buoc bao-cao`.

### 6.6. Chạy OFFLINE 72 giờ

Không chạy trọn trên sân khấu. Lần đo đầy đủ: 72 giờ mô phỏng trong 435 giây, 879 trên 879 tin, không mất tin nào, 0 kết nối ra ngoài, tắt ngang rồi
mở lại sau 3,08 giây, nhật ký 19.882 bản ghi hợp lệ (`specs/034-commune-edge-node/quickstart.md` mục T110, 24/12/2026, commit `547e044d`, máy
i5-12450HX, 16 GB).
Bản ngắn, dưới nửa phút, không đụng máy chủ đang chạy:

```powershell
uv run --no-sync python -m cuunan.replay.autonomy --hours 6 --per-hour 4
```

Dòng cuối phải là "ĐẠT". Nói: "Đồng hồ chạy nhanh, người và đội do chương trình đóng vai. Chưa ai cắm máy 72 giờ thật."

### 6.7. Tổng quan theo xã

**Việc khác** → **Tổng quan theo xã** (`/tinh`): số sự vụ mở, P1, P1 chưa có đội của từng xã, xã quá tải viền đỏ. Số lấy từ chính bàn trực đang chạy. Chỉ đọc.
Nói: "Đây là một bàn trực đếm theo xã. Đồng bộ nhiều xã về tỉnh chưa làm, mới có bản thiết kế."
Hỏng thì: `buoc tinh`.

### 6.8. Nhãn từ việc người trực đã làm (**chỉ có lệnh**)

Trước đó cần ít nhất một lần đổi mức, gọi lại hoặc đội báo kết quả. `buoc nhan` in số nhãn theo loại.
Nói: "Người trực sửa thì máy ghi lại để đội xem. Không luật hay trọng số nào tự đổi."

### 6.9. Một đợt điểm danh an toàn (**để sau cùng vì phải làm mới dữ liệu**)

1. Diễn tập → **Làm mới dữ liệu demo**. Chọn S1, tốc độ **600×**, **Bắt đầu phát**. Ở tốc độ này câu trả lời giả tới trong vài giây.
2. **Việc khác** → **Điểm danh an toàn** → **Soạn đợt mới**: xã Hòa Thịnh, thôn 1 tới 4, **Xem trước người nhận**. Trong vùng có 24 hộ, 15 hộ nhận tin,
   9 hộ chưa có số nên phải có người tới hỏi.
3. **Duyệt và gửi** (chỉ người chỉ huy), rồi **Cho hộ giả trả lời (mô phỏng)**. Các ô số đổi theo từng câu trả lời.
4. Được vài câu trả lời thì **Đóng đợt**: hộ chưa trả lời vẫn là chưa rõ tình trạng.

Nói: "Nhà im lặng nằm trong danh sách phải có người tới, không bao giờ được tính là an toàn. Tin gửi và câu trả lời đều do bộ giả lập sinh."
Số trả lời thay đổi theo lúc đóng đợt, nên đọc số trên màn, đừng học thuộc.
Hỏng thì: `diemdanh --tu-dau` ở cửa sổ 3, gõ `DUYET` khi được hỏi.

### 6.10. "Sửa nhật ký thì sao?"

1. Báo cáo → **Kiểm tra chuỗi**.
2. Kiểm độc lập, không dùng mã sản phẩm:

   ```powershell
   curl.exe -s -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" http://127.0.0.1:8000/api/ledger/export -o nhat-ky.jsonl
   uv run --no-sync python -X utf8 ../tools/verify_ledger.py nhat-ky.jsonl
   ```

3. Mở `nhat-ky.jsonl` bằng Notepad, sửa một chữ, lưu, chạy lại dòng thứ hai: "chuỗi đứt tại seq …". Xóa tệp khi xong.

Nói thêm: "Chuỗi giúp phát hiện sửa. Nó không ngăn người giữ máy xóa cả tệp; vì vậy có neo ghi trong báo cáo đã duyệt."

### 6.11. Báo cáo gửi cấp trên và CAP

Báo cáo: **Lưu bản nháp** → **Duyệt báo cáo** → **Xuất bản đã duyệt**, **Tải CAP 1.2**. Chưa duyệt thì tải CAP bị chặn (POL-006).
Tệp CAP ghi `Exercise`. Đội tải tệp về máy, không gửi tới hệ thống nào.

### 6.12. Tin SMS giả lập (**chỉ có lệnh**)

`uv run --no-sync python -m cuunan.intake.channels.sms_sim "CUU nha toi ngap toi mai, 3 nguoi, thon Phu Huu xa Hoa Thinh" --from 0900000155`. Lệnh chạy ở
cửa sổ mới đã đặt **cùng các biến** như cửa sổ 1. Tin hiện trên bàn trực; lệnh in hai tin trả lời tự động. Chưa nối nhà mạng nào.

## 7. Sự cố và cách lui

| Dấu hiệu | Làm gì | Lui về |
|---|---|---|
| Backend không lên, báo lỗi `ValidationError` về kho | Thiếu một trong ba biến kho ở mục 4 | Đặt cả ba về `memory`, `memory`, `false`: chạy bằng bộ nhớ, tắt là mất dữ liệu |
| Lệnh kiểm báo web ở cổng 3000 "là bản khác" | Tắt cửa sổ web rồi `pnpm start -H 127.0.0.1` lại: máy chủ web bật trước lần dựng cuối không có mã mới | Khởi động lại máy |
| Cổng 8000 hoặc 3000 đang bị dùng | `Get-NetTCPConnection -LocalPort 8000 -State Listen \| Select-Object OwningProcess`, rồi `Stop-Process -Id <số>` | Khởi động lại máy |
| Thanh trên báo mất luồng quá 5 giây, hoặc backend đứng | Cửa sổ 1: `Ctrl+C`, chạy lại. Sự vụ, tin, phương án chờ duyệt và giờ kịch bản còn nguyên; lượt phát đang dở không tự chạy tiếp | Video |
| **Bắt đầu phát** báo 409 | Đọc câu báo. "Đang có … sự vụ" hoặc "đồng hồ lùi": làm mới dữ liệu demo | Tắt backend, `uv run --no-sync python -m cuunan.ops.reset --yes` (cùng biến như cửa sổ 1), chạy lại |
| Làm mới báo "Đang phát lại kịch bản" | Bấm **Dừng**, chờ hai giây, làm mới lại | Như trên |
| Làm mới báo "ổ đĩa … đã hết chỗ" | Xóa bớt tệp trên ổ đó (thùng rác, video cũ), bấm làm mới lại; không phải khởi động lại | Đặt `CUUNAN_STATE_DIR` sang ổ khác, chạy lại cửa sổ 1 |
| Nút bị khóa, "Không có quyền" | Xem lại vai ở góc phải thanh trên | — |
| "Phương án không có lệnh nào" | Có phương án khác đang chờ duyệt hoặc hết đội phù hợp. Duyệt hay từ chối phương án cũ | "Máy không bịa ra đội." |
| Đề xuất phương án quá 10 giây | Chờ, nói tiếp về cách duyệt. Lần đầu sau khởi động chậm hơn | Ảnh chụp phương án |
| Nhiều báo động "Đội im lặng" | Bấm Nhận trên thẻ đội, hoặc kể chuyện mục 6.3 | Đóng thông báo, đi tiếp |
| Lệnh `buoc` báo không nối được | Backend chưa chạy hoặc đang ở cổng khác: thêm `--may-chu http://127.0.0.1:<cổng>` ngay sau `buoc` | Kể bằng lời, chỉ vào nhật ký |
| Lệnh `buoc` in chữ vỡ dấu | Chạy lại dòng `[Console]::OutputEncoding…` ở mục 4 | Phóng to phần số |
| Nền bản đồ là lưới giấy | Trước giám khảo thì không sửa. Sự vụ và đội vẫn hiện | Lúc khác: chép bản đồ từ USB, khởi động lại web |
| Trang trắng | `Ctrl+F5`; không được thì chạy lại cửa sổ 2 | Video |
| Máy chiếu không nhận | Người trực máy mở video và slide trên laptop dự phòng | Trình bày với ảnh in |
| Quá 30 giây | Mở `demo-du-phong-08-01.webm`, nói: "Để giữ giờ, đội chuyển sang video quay trên chính bản này." | Ảnh chụp |

## 8. Phần thêm: điện thoại qua mạng LAN

Chưa ai thử trên điện thoại thật. Chỉ dùng nếu đã diễn trọn một lượt với đúng điện thoại đó ngày 07/01.

- Điện thoại mở trang bằng `http://`. Từ 25/12 gửi tin được trên trang như vậy (`web/src/lib/new-id.ts`), nhưng trình duyệt **không cho lấy
  vị trí và không cho sao chép** qua http. Người gửi phải gõ thôn, xã.
- Dùng điểm phát Wi-Fi riêng không có Internet, đặt mật khẩu, tắt ngay sau demo. Bản demo không có đăng nhập: ai vào được điểm phát cũng mở được bàn trực.
- Backend: thêm hai biến trước khi chạy ở mục 4, `<IP>` là địa chỉ IPv4 của laptop (`ipconfig`):

  ```powershell
  $env:CUUNAN_API_HOST = "0.0.0.0"
  $env:CUUNAN_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000,http://<IP>:3000"
  ```

- Web phải build lại: `$env:NEXT_PUBLIC_API_BASE = "http://<IP>:8000"; pnpm build; pnpm start`.
- Tường lửa Windows: chỉ cho phép trên mạng Private.
- Lui về một máy: bỏ ba biến trên, `pnpm build` lại. Mất vài phút, nên quyết trước giờ thi.

Ngày 25/12 mới kiểm một phần: máy chủ chấp nhận trang ở địa chỉ có trong danh sách và từ chối địa chỉ lạ. Chưa mở cổng ra mạng LAN.

## 9. Nói thật về giới hạn

- **Dữ liệu tổng hợp.** Tin, đội, hộ dân và số `0900000xxx` do đội soạn, có AI hỗ trợ. Không có dữ liệu người thật.
- **S1 là tập phát triển**, nhãn chưa được người thứ hai rà. Số trên S1 không phải kết quả đánh giá độc lập. Kết quả tập giữ riêng (đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà): 19/22 sự vụ P1 được xếp P1 ngay ở S2, 11/19 ở S4, mục tiêu 95%: **không đạt, đã chạm điều kiện dừng an toàn**. Trả lời theo câu 49 của bộ hỏi đáp.
- **Máy còn sai.** Trên S1, 8 trong 10 cờ nghi trùng là báo thừa; 6 trong 25 tin trùng vừa không gộp vừa không có cờ; 10 trong 32 tin máy xếp P1 không
  phải P1 theo nhãn. Trên 240 tin lời thường do AI viết, còn 10 trong 120 tin cấp cứu rơi xuống P2 hoặc P3.
- **Danh tính là danh tính demo**, chọn ở thanh trên. Chế độ đăng nhập có trong mã (`CUUNAN_AUTH_MODE=login`) nhưng demo không bật.
- **Chưa có màn hình:** nhãn từ việc người trực, tin SMS giả lập. Bàn 113, điểm danh và số theo xã có màn nhưng là mô phỏng trên một máy.
- **Mới có bản thiết kế, chưa dựng:** tổng đài tự động (F31), đồng bộ hai chiều xã với tỉnh (F34), ứng dụng cài cho đội hiện trường (F29), gói Indonesia (F43).
- **Chưa nối kênh thật:** SMS, 112, 113, 114, 115 đều là mô phỏng hoặc tờ bàn giao cho người gọi.
- **Vùng ngập là ảnh vệ tinh thật nhưng chỉ một thời điểm** (Copernicus EMSR848, lũ tháng 11/2025), không phải nước lúc này. Chỗ ảnh không chụp tới thì ghi
  "chưa biết có ngập". Mưa theo giờ và lớp nguy cơ theo xã là số dựng. Giờ tới nơi là ước lượng.
- **Gói Docker:** xem dưới.

Không nói: "AI quyết định", "chính xác 100%", "đã triển khai", "chưa ai làm". Nói: "chúng tôi không tìm thấy … trong phạm vi đã tìm".

**Gói Docker ngoại tuyến** (`infra/offline/README.md`) **chưa bao giờ chạy trên Docker Desktop thật.** Ngày 11/12 gói chỉ bộ quy tắc khởi động được sau 21
giây trên một máy ảo Ubuntu. Lỗi khởi động trên Windows đã sửa ngày 24/12 và chỉ thử bằng Docker giả. Đừng dùng làm đường chính. Muốn dùng thì phải diễn
đủ ba lượt trên laptop demo trước 05/01.

## 10. Biên bản chạy thử

### Trên trình duyệt, 02/01/2027

Cùng cách chạy như lượt 25/12 ở dưới, trên bản ghép `580021ae` kèm các sửa hiển thị cùng ngày.

| Bộ | Kết quả |
|---|---|
| Đường chính (mục 5) | Đạt, 1 phút 21 giây, trong đó 61 giây chờ S1 phát xong; không có yêu cầu nào ra ngoài |
| Đường ngắn 6.1, 6.2, 6.4 (tờ bàn giao), 6.10, 6.11 và **Đổi mức** | Đạt, 19 giây |
| Đường ngắn 6.3, 6.4 (thẻ điện tử), 6.5, 6.7, 6.9 | Đạt, 30 giây |

### Trên trình duyệt, 25/12/2026

Chromium do Playwright điều khiển, máy phát triển, máy chủ thật, OFFLINE, chỉ bộ quy tắc, mọi yêu cầu ra ngoài `127.0.0.1` bị chặn.

| Bộ | Kết quả |
|---|---|
| Đường chính (mục 5) | Đạt, 1 phút 24 giây; không có yêu cầu nào ra ngoài |
| Đường ngắn 6.1, 6.2, 6.4, 6.10, 6.11 và **Đổi mức** | Đạt, 24 giây |
| 21 bộ khác của bàn trực, cổng người dân, bản đồ, màn 3D | Không có ca hỏng ngoài dự kiến; hai bộ nữa tự bỏ qua trên máy chủ thật (chịu tải, cả nước 3D). Mười ca đánh dấu trước là chưa đạt: bảy ca bản đồ cả nước (F24), hai ca mức ưu tiên và một ca trang mẫu (F41) |

Lượt này tìm ra một lỗi thật: làm mới dữ liệu rồi để bàn trực trống khoảng 30 giây thì **Bắt đầu phát** trả 409. Đã sửa trong cùng ngày. Nếu vẫn gặp 409
trên sân khấu: **Làm mới dữ liệu demo** rồi bấm phát ngay.

Cách chạy lại, từ thư mục `web/`, khi backend đang chạy ở cổng 8000 (bản dựng phải có `NEXT_PUBLIC_E2E=1`):
`node_modules/.bin/playwright test e2e/final-rehearsal.spec.ts --workers=1`.

### Phần máy chủ

Ngày 25/12/2026, 01:43 tới 02:13, máy phát triển i5-12450HX 16 GB đang chạy việc khác (CPU gần đầy), cổng 8123, OFFLINE, chỉ bộ quy tắc, kho SQLite. Mã
backend là `eadaf1a5`; các commit `51e2c167`, `f818ac66`, `0e337cf2` sau đó chỉ thêm lệnh diễn trong `tools/` và kiểm thử. Người chạy: Claude. **Máy lúc đó còn
nối mạng**, nên đây không thay cho lượt rút mạng.

| Bước | Kết quả |
|---|---|
| Khởi động, `/health` | Lên sau 9,9; 15,6 và 45,5 giây; OFFLINE, `none`, nhật ký hợp lệ, `store_durable` true |
| Thiếu hai trong ba biến kho | Máy chủ từ chối khởi động, đúng thiết kế |
| Cán bộ trực bấm phát lại | 403; người chỉ huy 200 |
| Phát S1 ở 2000× (năm lần) | Lần nào cũng đủ 77/77 tin trong khoảng 65 giây. Đếm mức ở hai lần: 59 sự vụ, 22 P1, 12 P2, 11 P3, 14 chờ người duyệt |
| Kết nối ra ngoài của tiến trình API, lúc phát và lúc cuối | Không có dòng nào |
| Tin gõ thêm sau S1 | Hiện sau 0,26 tới 0,44 giây ở API; mức như bảng tin mẫu |
| Hai tin cùng số, thôn Phú Hữu | Một sự vụ P1, 2 tin |
| Hai tin thôn Mỹ Xuân | Hai sự vụ, cờ nghi trùng; gộp tay 200, tách tay 200, mức vẫn P1 |
| Đề xuất phương án | 19 lệnh cho 7 đội, 3 P1 chưa có đội; 2,2 tới 3,4 giây. Lần đầu sau khởi động: 16,9 giây |
| Phê duyệt | Cán bộ trực 403 POL-004; người chỉ huy 200 trong dưới nửa giây |
| Đội nhận, đã tới, đã an toàn | 200, 200, 200; bấm Nhận lần hai 409 |
| Báo động đội im lặng | 17 ở phút thứ 10 sau khi duyệt lúc đã phát xong; 8 ở 600×; 20 ở 2000× |
| Thu hồi lệnh | Cán bộ trực 403; người chỉ huy 200, giữ P1; lệnh đã nhận 409 |
| Bàn 113 mô phỏng | Người chỉ huy duyệt mới có mã; "cháy" và "sập nhà" bị trả về 114; nối thật bị chặn POL-019 |
| Báo cáo, CAP | CAP trước khi duyệt 403 POL-006; duyệt xong 200, `Exercise`; neo nhật ký khớp |
| Kiểm chuỗi, xuất, kiểm độc lập | Hợp lệ; sửa một dòng trong tệp thì báo chuỗi đứt |
| Khởi động lại giữa chừng | 10 sự vụ, 10 tin, phương án chờ duyệt, giờ kịch bản còn nguyên |
| Điểm danh từ đầu | 15 hộ nhận tin: 10 an toàn, 2 cần giúp, 1 trả lời khác, 11 chưa rõ; 2,2 giây |
| `cuunan.interop`; `autonomy --hours 6 --per-hour 4` | Đúng kịch bản, 33 giây; "ĐẠT", 19 giây, 0 kết nối ra ngoài |
| SMS giả lập | Thành sự vụ P1, hai tin trả lời |

Số của S1 (`cuunan-replay --provider none --json`, commit `0915a53c`, 02/01/2027, tập phát triển, nhãn chưa rà):

| Chỉ số | Giá trị |
|---|---|
| Tin, sự vụ của máy, sự vụ theo nhãn | 77, 59, 52 |
| P1 khi tin đến: recall, precision | 1,0 và 0,688 |
| P1 theo sự vụ: recall, precision | 1,0 và 0,762 |
| Gộp theo cặp tin: precision, recall | 0,958 và 0,59 |
| 25 tin trùng | 17 gộp, 2 gắn cờ, 6 sót; 10 cờ, 8 cờ thừa |
| Nhóm dễ tổn thương, F1 | 0,896 |
| Đúng xã | 0,955 |
| Nhật ký | 630 bản ghi, hợp lệ |
