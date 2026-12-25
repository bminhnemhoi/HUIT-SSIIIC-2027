# Runbook demo Vòng Loại 12/12/2026

> **Bản lịch sử của Vòng Loại 12/12/2026.** Chung kết 08/01/2027 dùng [`11-runbook-chung-ket.md`](11-runbook-chung-ket.md).

> Tài liệu nội bộ của đội. Dùng cho phần demo trực tiếp khoảng 2 phút (slide 6 trong khung 7–10 phút,
> `03-goi-y-chuan-bi.md` mục 4). Giám khảo đọc một tin cầu cứu, Người thao tác gõ đúng từng chữ; giám khảo muốn tự
> gõ thì mời làm ở phần hỏi đáp. Mục 4.2 khớp lời thoại slide 6 (`trinh-bay/kich-ban-noi.md`, nhánh
> `docs/ho-so-vong-loai`); lời thoại gọi Người thao tác là "Người demo".
>
> - Demo chạy trên **một laptop, OFFLINE, chỉ dùng bộ quy tắc** (không gọi mô hình ngôn ngữ). Khởi động bằng `uv` và
>   `pnpm`, **không dùng Docker**: ảnh Docker chưa từng được build và chạy trên máy thật.
> - Mã chốt lúc 16:00 ngày 11/12. Mọi bước "tối trước" làm trên đúng commit đã chốt.
> - Các lệnh viết cho **PowerShell** trên Windows, chạy từ thư mục gốc repo, trừ khi ghi khác.

## Thẻ nhắc nhanh (in ra, để cạnh laptop)

| Việc | Lệnh hoặc địa chỉ |
|---|---|
| Backend (cửa sổ 1) | `cd backend` → `$env:CUUNAN_MODE="OFFLINE"; $env:CUUNAN_LLM_PROVIDER="none"; uv run --no-sync cuunan-api` |
| Web (cửa sổ 2) | `cd web` → `pnpm start -H 127.0.0.1` |
| Kiểm backend | `curl.exe -s http://127.0.0.1:8000/health`: có `"mode":"OFFLINE"`, `"llm_provider":"none"`, `"ledger_valid":true` |
| Kiểm nền bản đồ | `curl.exe -s http://127.0.0.1:3000/basemap-status` trả `{"tiles":true,"labels":true}` |
| Mở bàn trực | http://127.0.0.1:3000, vai trò **Người chỉ huy** |
| Cổng người dân | http://127.0.0.1:3000/gui-yeu-cau, mở ở cửa sổ hẹp như điện thoại |
| Backend treo | Cửa sổ 1: `Ctrl+C`, chạy lại lệnh. Trang tự nối lại sau khoảng 3 giây |
| Dữ liệu rối | Diễn tập → Dừng → **Làm mới dữ liệu demo** |
| Quá 30 giây chưa phục hồi | Mở video dự phòng `demo-du-phong-12-12.webm`, tua tới **00:06** (chỗ bắt đầu phát lại) |

## 1. Phân vai

- **Người thao tác:** chỉ bấm và gõ, không nói dài. Gõ đúng từng chữ tin giám khảo đọc. Thuộc đường demo ở mục 4.
  Khi có sự cố thì thử phục hồi tối đa 30 giây theo mục 6; quá 30 giây thì mở video dự phòng và tua tới 00:06
  (mục 8). Cách chia này theo lời thoại slide 6.
- **Người trình bày:** nói theo cột "câu gợi ý", mời giám khảo đọc một tin, trả lời câu hỏi về giới hạn (mục 7).
- **Người trực máy:** nhìn hai cửa sổ terminal và đồng hồ. Giữ USB và video dự phòng. Khi có sự cố thì đếm 30 giây
  và báo hiệu chuyển sang video.
- **Chưa thống nhất:** `trinh-bay/phan-vai.md` (nhánh `docs/ho-so-vong-loai`) giao việc mở video cho người giữ giờ,
  trên laptop dự phòng đã dừng sẵn ở 00:06. Đội chốt một cách ở buổi diễn tập rồi sửa runbook, lời thoại và phiếu
  phân vai trong cùng một lần.

## 2. Tối trước (11/12, sau khi chốt mã)

### 2.1. Mã nguồn và phụ thuộc (cần mạng)

- [ ] Lấy đúng commit đã chốt của nhánh demo. `git status` phải sạch. Ghi mã commit (`git rev-parse --short HEAD`)
      vào bảng bấm giờ ở mục 4.4.
- [ ] Backend: `cd backend`, chạy `uv sync`, rồi `uv run --no-sync pytest -q`. Toàn bộ kiểm thử phải xanh.
- [ ] Chỉ số phát lại: `$env:CUUNAN_MODE="OFFLINE"; $env:PYTHONIOENCODING="utf-8"; uv run --no-sync cuunan-replay --provider none --json`.
      Kết quả phải có `p1_recall` 1.0, `incident_p1_recall` 1.0 và `ledger_valid` true. Chép các số sẽ nói ở mục 7
      từ **lần chạy này**, không lấy từ trí nhớ hay từ slide cũ.
- [ ] Web: `cd web`, chạy `pnpm --version` (để corepack tải sẵn pnpm khi còn mạng), `pnpm install --frozen-lockfile`,
      `pnpm exec next telemetry disable` (một lần trên máy demo, để cả lúc build Next.js cũng không gửi số liệu
      sử dụng ra ngoài), rồi `pnpm build`.
- [ ] Nếu sẽ chạy kiểm thử khói khi ngắt mạng (mục 2.4): `pnpm exec playwright install chromium`.

### 2.2. Nền bản đồ ngoại tuyến

Hai thư mục sau **không có trong Git** (`.gitignore`), phải có sẵn trên máy demo:

| Thư mục | Kiểm bằng | Dung lượng |
|---|---|---|
| `web/public/tiles/` | `Test-Path web/public/tiles/vn-dak-lak.pmtiles` | khoảng 49 MB |
| `web/public/basemaps-assets/` | `Test-Path "web/public/basemaps-assets/fonts/Noto Sans Regular/0-255.pbf"` | khoảng 11 MB |

- [ ] Cả hai lệnh `Test-Path` trả `True`.
- [ ] Có giấy phép MIT của sprite: `Test-Path web/public/basemaps-assets/sprites/LICENSE.md`. Bộ tải về trước ngày
      10/12 chưa có tệp này thì chép từ `web/scripts/licenses/tangrams-icons-LICENSE.md` sang đúng tên đó (cả bản trên
      USB), rồi lập lại `SHA256SUMS.txt` ở mục 2.5.
- [ ] Thiếu thì làm một trong hai cách:
  - chép từ USB của đội (mục 2.5);
  - tạo lại khi còn mạng bằng `node scripts/fetch-tiles.mjs --run --assets` trong `web/`. Cách này cần CLI
    `pmtiles`, xem mục "Bản đồ ngoại tuyến" của `web/README.md`.
- [ ] Sau khi chép thêm tệp thì **khởi động lại** `pnpm start`, vì máy chủ production chỉ thấy tệp có lúc khởi động.

### 2.3. Chạy thử đầy đủ

- [ ] Khởi động như mục 3 và kiểm cả hai địa chỉ trong thẻ nhắc nhanh.
- [ ] Bản đồ có nhãn địa danh tiếng Việt (Tuy Hòa, Phú Yên…), góc phải dưới ghi "Protomaps · © OpenStreetMap
      contributors".
- [ ] Góc trái dưới bản đồ có nút **Chú giải**. Chú giải thu gọn sẵn khi khung bản đồ thấp hơn 640 px (laptop
      1366×768 còn thanh trình duyệt) và mở sẵn khi khung cao hơn (ví dụ toàn màn hình `F11`). Bấm nút thì chú giải mở
      ra phía trên nút, bấm lại thì thu. Mở hay thu, dòng ghi công ở đáy bản đồ vẫn phải đọc được.
- [ ] Đi trọn đường demo ở mục 4 **ba lần**, có bấm giờ, ghi vào bảng 4.4. Giữa hai lần thì dùng "Làm mới dữ liệu demo".
- [ ] Thử từng bước phục hồi ở mục 6 ít nhất một lần: khởi động lại backend khi trang đang mở, và làm mới dữ liệu demo.

### 2.4. Thử ngắt mạng (bắt buộc)

- [ ] Tắt Wi-Fi, rút cáp mạng, bật chế độ máy bay.
- [ ] Đóng trình duyệt. Dừng rồi khởi động lại cả backend và web theo mục 3.
- [ ] Mở http://127.0.0.1:3000 bằng `Ctrl+F5` và kiểm:
  - bản đồ có nền và nhãn;
  - phát lại S1 chạy hết;
  - gửi được một tin ở cổng người dân;
  - thanh trạng thái ghi OFFLINE.
- [ ] Mở DevTools (F12), tab Network: không có yêu cầu nào đi ra ngoài `127.0.0.1`. Tab này chỉ thấy trình duyệt.
- [ ] Kiểm phía backend. Trong lúc S1 đang phát, và ngay sau khi gửi tin ở cổng người dân, mở thêm một cửa sổ
      PowerShell và chạy:

  ```powershell
  $apiPid = (Get-NetTCPConnection -LocalPort 8000 -State Listen).OwningProcess | Select-Object -First 1
  Get-NetTCPConnection -OwningProcess $apiPid | Where-Object RemoteAddress -notin '127.0.0.1','::1','0.0.0.0','::'
  ```

  Lệnh thứ hai **không được in dòng nào**: tiến trình API chỉ có kết nối trong máy. Chạy vài lần trong lúc phát lại.
  Có dòng nào thì ghi lại `RemoteAddress`, không demo bằng bản này và báo người phụ trách backend. Đừng đặt tên biến
  là `$pid`: đó là biến sẵn có của PowerShell, giữ mã tiến trình của chính cửa sổ PowerShell.

  Vì sao phải kiểm: thư viện đổi địa chỉ `vietnamadminunits` có một đường gọi ArcGIS (`geocode.arcgis.com`) khi xã
  cũ bị chia cho nhiều đơn vị mới, tức là gửi địa chỉ người dân ra ngoài máy. Backend nay **chặn đường này theo thiết
  kế**: không bao giờ geocode qua mạng, kể cả khi máy có mạng; thư viện dùng đơn vị mới mặc định
  (`backend/src/cuunan/geo/admin.py`, giữ bằng `backend/tests/test_offline_network.py`). Ngắt mạng thật chứng minh
  demo không cần mạng. Lệnh trên kiểm thêm rằng backend không mở kết nối nào ra ngoài. Khi mạng đã ngắt, một lần thử
  kết nối ra ngoài thất bại ngay nên có thể không kịp hiện; vì vậy chạy thêm lệnh này một lần ở mục 2.3, lúc máy còn
  mạng.
- [ ] Tùy chọn: khi backend và web đang chạy, chạy `pnpm test:e2e` trong `web/`. Kiểm thử khói dùng lại máy chủ ở
      cổng 3000 và **thất bại nếu trang gọi ra ngoài máy**. Kiểm thử này gửi một tin tổng hợp vào `/api/messages`.
- [ ] Xong các bước trên thì **Làm mới dữ liệu demo**. Bàn trực còn tin (từ kiểm thử khói, tin gửi thử ở cổng người
      dân hay lượt phát trước) thì **Bắt đầu phát** báo 409 cho tới khi làm mới.

### 2.5. Bản sao trên USB

- [ ] Nền bản đồ, có tổng kiểm SHA-256 tính trên **bản gốc** (Git Bash, giả sử USB là ổ `E:`):

  ```bash
  mkdir -p /e/demo-assets
  cd web/public
  find tiles basemaps-assets -type f -print0 | xargs -0 sha256sum > /e/demo-assets/SHA256SUMS.txt
  cp -r tiles basemaps-assets /e/demo-assets/
  cd /e/demo-assets && sha256sum -c --quiet SHA256SUMS.txt && echo "Bản sao khớp"
  ```

  Khi chép ngược về máy demo: chép thư mục `tiles` và `basemaps-assets` vào `web/public/`, rồi kiểm ngay trong
  `web/public/` bằng `sha256sum -c --quiet /e/demo-assets/SHA256SUMS.txt && echo "Khớp"`.
- [ ] Video và ảnh chụp dự phòng (mục 8), slide dạng PDF.
- [ ] Bản sao mã nguồn: `git bundle create /e/cuunan-demo.bundle --all`.

### 2.6. Máy và trình duyệt

- [ ] Cắm sạc. Chế độ nguồn: không ngủ, không tắt màn hình. Tạm dừng Windows Update để máy không tự khởi động lại.
- [ ] Bật "Không làm phiền". Thoát Zalo, Messenger, email: không để thông báo cá nhân hiện lên màn chiếu.
- [ ] Màn hình từ 1366 px trở lên, tỉ lệ hiển thị 100%, trình duyệt zoom 100%. Thử trên máy chiếu nếu được.
- [ ] Dùng một hồ sơ trình duyệt sạch, không có tự điền thông tin cá nhân. Đánh dấu sẵn 5 trang: Bàn trực, Diễn tập,
      Điều động, Báo cáo, Cổng người dân.
- [ ] Đóng ứng dụng nặng để còn RAM cho backend, Next.js và trình duyệt.
- [ ] **Không bật mô hình ngôn ngữ trên sân khấu.** Không đặt `CUUNAN_OLLAMA_MODEL` thành mô hình có hậu tố `:cloud`:
      mô hình đó gửi văn bản ra Internet trong khi giao diện vẫn ghi OFFLINE.

## 3. Khởi động (sáng 12/12)

Chạy backend trước rồi mới chạy web. Hai cửa sổ PowerShell, cả hai ở thư mục gốc repo.

**Cửa sổ 1, backend:**

```powershell
cd backend
$env:PYTHONIOENCODING = "utf-8"
$env:CUUNAN_MODE = "OFFLINE"            # biến môi trường được ưu tiên hơn backend/.env (nếu có)
$env:CUUNAN_LLM_PROVIDER = "none"       # chỉ bộ quy tắc, nhãn "rules" trên giao diện
uv run --no-sync cuunan-api             # http://127.0.0.1:8000
```

`--no-sync` không cho uv kiểm hay tải gói, nên lệnh chạy được khi không có mạng. Kiểm bằng lệnh sau:
`curl.exe -s http://127.0.0.1:8000/health`. Trong PowerShell phải gõ `curl.exe`, vì `curl` là bí danh của
`Invoke-WebRequest`. Kết quả phải có `"mode":"OFFLINE"`, `"llm_provider":"none"` và `"ledger_valid":true`.

**Cửa sổ 2, web:**

```powershell
cd web
$env:NEXT_TELEMETRY_DISABLED = "1"
pnpm start -H 127.0.0.1                 # http://127.0.0.1:3000, chỉ nghe trên máy này
```

- Web phải ở **cổng 3000**, vì CORS của backend chỉ cho phép `http://localhost:3000` và `http://127.0.0.1:3000`.
- `pnpm start` in một cảnh báo về `output: "standalone"`. Cảnh báo này vô hại.
- Không dùng `pnpm dev` khi demo: chế độ này chậm hơn và tốn RAM hơn.
- Kiểm: `curl.exe -s http://127.0.0.1:3000/basemap-status` trả `{"tiles":true,"labels":true}`.

Trong Git Bash, lệnh tương đương là:
`CUUNAN_MODE=OFFLINE CUUNAN_LLM_PROVIDER=none PYTHONIOENCODING=utf-8 uv run --no-sync cuunan-api` và
`NEXT_TELEMETRY_DISABLED=1 pnpm start -H 127.0.0.1`.

## 4. Đường demo 2 phút

### 4.1. Chuẩn bị trước khi giám khảo tới (không tính giờ)

1. Ở góc phải thanh trên, chọn vai trò **Người chỉ huy**.
2. Vào **Diễn tập**. Nếu đang phát thì bấm **Dừng**. Bấm **Làm mới dữ liệu demo**, rồi **Làm mới dữ liệu**. Bàn trực
   phải trống: còn bất kỳ tin nào (kể cả tin thử ở cổng người dân hay kiểm thử khói) thì **Bắt đầu phát** báo 409.
   - Hộp thoại báo backend chưa có lệnh này (404/405) thì khởi động lại backend thay cho bước này.
   - Khởi động lại không làm sạch dữ liệu khi dùng kho bền: luôn bấm **Làm mới dữ liệu demo**, hoặc tắt backend rồi chạy
     `uv run python -m cuunan.ops.reset --yes`.
3. Vẫn ở Diễn tập: chọn kịch bản `S1-dong-dak-lak-2025-11` và tốc độ **2000×**. Chưa bấm phát.
   - Từ lúc làm mới tới lúc bấm **Bắt đầu phát**, không bấm thao tác nào ghi nhật ký: **Đề xuất phương án**, xuất CAP,
     đổi mức, gọi lại, ghim, cập nhật đội, kể cả thao tác bị từ chối vì sai vai. Các bản ghi đó mang giờ máy (2026),
     muộn hơn giờ gốc của kịch bản (2025), nên **Bắt đầu phát** sẽ báo 409 "đồng hồ lùi" cho tới khi làm mới lại.
     Đổi vai trò, chuyển tab và xem bản đồ thì không ghi gì.
4. Cửa sổ trình duyệt chính mở bốn tab theo thứ tự: Bàn trực, Diễn tập, Điều động, Báo cáo. Cửa sổ thứ hai hẹp
   khoảng 420 px, đặt bên phải, mở http://127.0.0.1:3000/gui-yeu-cau. Người thao tác gõ tin của giám khảo ở cửa sổ này.
5. Thanh trạng thái phải ghi **OFFLINE** và **Cập nhật trực tiếp**.
6. Ở Bàn trực, để chú giải bản đồ **thu gọn** cho bản đồ rộng chỗ: nếu đang mở thì bấm nút **Chú giải** ở góc trái
   dưới. Trình duyệt nhớ lựa chọn này tới khi đóng tab; khi giám khảo hỏi ký hiệu thì bấm nút để mở.

### 4.2. Bấm giờ

Mở demo (trước 0:00), Người trình bày nói: "Sản phẩm chạy trên một laptop, OFFLINE, chỉ bằng bộ quy tắc, không
gọi mô hình ngôn ngữ. Toàn bộ dữ liệu là tổng hợp."

| Thời điểm | Màn | Thao tác | Câu gợi ý |
|---|---|---|---|
| 0:00–0:10 | Diễn tập | Bấm **Bắt đầu phát** | "Đây là 77 tin kêu cứu **tổng hợp**, dựng theo diễn biến lũ Đông Đắk Lắk 19–21/11/2025. Phát nhanh 2000 lần, 36 giờ còn khoảng một phút." |
| 0:10–0:45 | Bàn trực | Hàng đợi tự đầy, P1 nổi lên đầu. Bấm một sự vụ P1 để mở chi tiết | "Mỗi tin được trích xuất, gộp trùng rồi xếp mức. P1 chỉ do luật tính mạng đặt; đây là các luật đã khớp. Nhãn `rules` nghĩa là kết quả từ bộ quy tắc. Vòng nét đứt là sai số vị trí thật: tin chỉ nêu xã thì vòng to cỡ xã." |
| 0:45–1:15 | Cổng người dân, rồi Bàn trực | Giám khảo đọc một tin; Người thao tác gõ đúng từng chữ và bấm **Gửi yêu cầu**, màn hình hiện mã theo dõi. Quay về Bàn trực: tin mới hiện sau 1–2 giây. Mở sự vụ đó | "Xin mời thầy cô đọc một tin cầu cứu, bạn demo sẽ gõ đúng từng chữ; viết không dấu hay dùng tên xã cũ đều được. Xin đừng dùng tên thật hay số điện thoại thật." Sau khi mở sự vụ: "Tin của thầy cô đi cùng đường xử lý với 77 tin vừa phát. Mức ưu tiên kèm lý do; người trực duyệt hoặc sửa." |
| 1:15–1:45 | Điều động | Bấm **Đề xuất phương án**, chỉ vào các lệnh và dòng giải thích ETA, rồi bấm **Phê duyệt … lệnh** | "Bộ giải phân công P1 trước P2. ETA là ước lượng đường chim bay nhân 1,4, chỉ để tham khảo. Máy chỉ đề xuất; chỉ người chỉ huy được phê duyệt, vai trò khác bấm sẽ bị luật POL-004 chặn." |
| 1:45–2:00 | Báo cáo | Bấm **Kiểm tra chuỗi băm** | "Mọi quyết định, của máy hay của người, đều vào nhật ký chỉ ghi thêm, nối chuỗi băm. Sửa một dòng giữa chuỗi là chuỗi báo gãy." |

Đừng nói tin của giám khảo "đi đúng đường của tin từ Zalo, SMS hay tổng đài": bản 12/12 chỉ có form web và trình phát
lại, các kênh kia mới ở mức thiết kế. Ở 2000×, phát lại xong khoảng 65 giây sau khi bấm, tức trước bước Điều động. Muốn cho thấy lá chắn chính sách
(403 POL-004 khi Cán bộ trực xã bấm phê duyệt) thì để dành cho phần hỏi đáp, đừng chen vào 2 phút.

### 4.3. Tin của giám khảo

- **Mặc định Người thao tác gõ** tin giám khảo đọc: giám khảo không phải rời chỗ, khung 30 giây đủ dùng. Giám khảo
  muốn tự gõ thì mời làm ở phần hỏi đáp; khi đó nói trước: "Xin thầy/cô đừng nhập tên thật hay số điện thoại thật. Ô
  số điện thoại có thể để trống". Nếu cần số cho đủ luồng thì dùng số tổng hợp dạng `0900000xxx`.
- **Nếu giám khảo không đọc tin nào:** Người thao tác gõ tin mẫu không dấu, dùng tên xã cũ
  `nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi`, mở sự vụ rồi chỉ vào dòng
  "Tên cũ người dân dùng" trong chi tiết sự vụ ở Bàn trực.
- Nếu giám khảo cần gợi ý, đưa thẻ có hai tin đã thử:
  - `Nước lên tới mái rồi, thôn Mỹ Xuân xã Hòa Thịnh, có bà 85 tuổi nằm liệt, cứu với`
  - `nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi` (không dấu; tên xã cũ được
    đổi sang tên mới)
- Nếu cổng báo tin "được gộp với một yêu cầu khác cùng nơi", hãy mở sự vụ đó. Đây là tính năng gộp trùng: tin của
  giám khảo nằm cạnh tin phát lại cùng nơi.

Kết quả thử lại ngày 10/12/2026 trên backend của nhánh an toàn (`fix/gd0-an-toan`, commit `ba994d9`): chỉ bộ quy tắc,
OFFLINE, mỗi tin thử hai lần, trên dữ liệu trống và ngay sau khi phát hết S1. Hai lần cho cùng kết quả, không tin nào
bị gộp vào tin phát lại. **Thử lại trên bản đã gộp** tối 11/12; hàng nào lệch thì sửa bảng trước khi demo.

| Kiểu tin | Hệ thống làm gì | Người trình bày nói / làm gì |
|---|---|---|
| Nguy hiểm tính mạng rõ: trên mái, nước tới cổ, người già nằm liệt, trẻ sơ sinh, nước đang lên (hai tin trên thẻ gợi ý; "nước tới cổ, 2 ông bà già không leo lên được, xã Hòa Thịnh") | P1, nêu các luật tính mạng đã khớp. Tin không dấu ghi xã cũ Hòa Mỹ Đông được đổi sang xã Hòa Mỹ | Mở chi tiết, chỉ vào luật đã khớp |
| Không ghi nơi ở ("cứu với nước lên nhanh quá có ông già 90 tuổi") | Vẫn P1, nhưng ở trạng thái **Thiếu thông tin** (luật thiếu vị trí) | "Hệ thống không đoán bừa vị trí. Người trực gọi lại hỏi rồi ghim vị trí." |
| Địa chỉ ngoài tỉnh ("Nhà tôi ở phường Hoàn Kiếm, thành phố Hà Nội bị ngập sâu, cần hỗ trợ nước uống và thuốc") | Không giải được vị trí: mức **Chờ người duyệt** (hệ thống không tự quyết), trạng thái Thiếu thông tin. Tin ngoài tỉnh có nguy hiểm tính mạng ("… nhà tôi 3 người kẹt trên mái") thì vẫn P1, trạng thái Thiếu thông tin | "Hệ thống chỉ giải địa chỉ trong tỉnh. Không giải được thì không tự đề xuất điều động; người trực gọi lại xác minh." |
| Chỉ xin nhu yếu phẩm, nhà không ngập ("Nhà tôi không bị ngập, chỉ cần ít gạo, xã Hòa Mỹ") | P3 | — |
| Tin hỗn hợp: "Hàng xóm đã an toàn rồi, nhưng nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh còn 3 người trên mái nhà, nước vẫn lên" | P1. Khớp cả luật tính mạng lẫn luật "có tin báo đã an toàn"; lý do ghi giữ P1 cho tới khi người trực gọi lại xác nhận | "Câu 'đã an toàn' không xóa được nguy hiểm của người còn kẹt. Máy giữ P1, người trực gọi lại để chốt." |

Hai lỗi đã biết của bản trước (tin hỗn hợp bị xếp P3, tin "nước tới cổ" chỉ được P2) đã được sửa ở nhánh an toàn và
thử lại như trên. Bộ quy tắc vẫn có thể xếp sai một tin chưa gặp. Nếu tin của giám khảo bị xếp như vậy, nói thẳng đây
là lý do mức máy đề xuất luôn có người xem lại. Bấm **Đổi mức**, chọn mức đúng, ghi lý do; thao tác này vào nhật ký.

### 4.4. Bảng bấm giờ diễn tập

Commit: `_______`

| Lần | Ngày giờ | Tổng thời gian | Bước chậm nhất | Sự cố và cách xử lý |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 (ngắt mạng) | | | | |

## 5. Tùy chọn: điện thoại qua mạng LAN

Phương án mặc định là cửa sổ hẹp trên cùng laptop (mục 4.1). Chỉ dùng điện thoại khi **đủ cả ba điều kiện**:

1. **Backend cho phép origin của web qua LAN.** Mã hiện tại (`backend/src/cuunan/api/main.py`) chỉ cho phép
   `http://localhost:3000` và `http://127.0.0.1:3000`. Xem `backend/env.example` của bản đã gộp: nếu đã có biến cấu hình
   danh sách origin CORS (và biến host) thì đặt theo hướng dẫn ở đó. **Chưa có thì bỏ qua cả mục này.**
2. **Có mạng riêng không nối Internet.** Ví dụ: điểm phát Wi-Fi của một điện thoại đã tắt dữ liệu di động, hoặc router
   bỏ túi không cắm WAN. Không dùng Wi-Fi hội trường.
3. **Đã diễn tập trọn mục 4 qua LAN tối 11/12.** Không đổi phương án ngay trên sân khấu.

Các bước, gọi địa chỉ IPv4 của laptop là `<IP>`:

1. Cho laptop và điện thoại vào cùng điểm phát. Chạy `ipconfig` để lấy địa chỉ IPv4 của laptop.
2. Khởi động backend, nghe trên mọi giao diện mạng. `cuunan-api` luôn nghe ở `127.0.0.1`, nên gọi thẳng uvicorn với
   cùng ứng dụng (trừ khi `env.example` đã có biến host):

   ```powershell
   cd backend
   $env:CUUNAN_MODE = "OFFLINE"; $env:CUUNAN_LLM_PROVIDER = "none"; $env:PYTHONIOENCODING = "utf-8"
   # Đặt thêm biến danh sách origin CORS theo backend/env.example, gồm http://<IP>:3000
   uv run --no-sync uvicorn cuunan.api.main:app --host 0.0.0.0 --port 8000
   ```

3. Build lại web với địa chỉ API qua LAN. `NEXT_PUBLIC_API_BASE` được **nhúng vào mã lúc build**, nên đổi biến mà
   không build lại thì không có tác dụng:

   ```powershell
   cd web
   $env:NEXT_PUBLIC_API_BASE = "http://<IP>:8000"
   pnpm build
   pnpm start                            # nghe 0.0.0.0:3000
   ```

4. Khi Windows Firewall hỏi, chỉ cho phép `python.exe` và `node.exe` trên **mạng riêng (Private)**. Hồ sơ của mạng
   điểm phát phải là Private.
5. Kiểm từ laptop:
   - `curl.exe -s http://<IP>:8000/health` trả kết quả;
   - lệnh dưới đây phải in dòng `access-control-allow-origin: http://<IP>:3000`:

   ```powershell
   curl.exe -s -o NUL -D - -X OPTIONS http://<IP>:8000/api/messages -H "Origin: http://<IP>:3000" -H "Access-Control-Request-Method: POST" -H "Access-Control-Request-Headers: content-type"
   ```

6. Trên điện thoại, mở `http://<IP>:3000/gui-yeu-cau`, gửi một tin thử rồi xem tin hiện trên bàn trực.

Rủi ro và cách lui:

- Bật lại điểm phát có thể làm `<IP>` đổi. Khi đó bản build cũ gọi sai địa chỉ và mọi màn báo lỗi kết nối.
- Muốn quay về phương án một máy:
  1. Dừng web, chạy `Remove-Item Env:NEXT_PUBLIC_API_BASE`, rồi `pnpm build`.
  2. Khởi động lại theo mục 3.

  Việc build mất vài phút.
- Bàn trực không có đăng nhập: ai vào được điểm phát cũng mở được. Đặt mật khẩu cho điểm phát và tắt nó ngay sau demo.

## 6. Xử lý sự cố

| Dấu hiệu | Làm gì |
|---|---|
| Thanh trên ghi "Mất luồng, đang nối lại…" quá 5 giây, hoặc cửa sổ backend báo lỗi hay đứng | Ở cửa sổ 1: `Ctrl+C`, chạy lại lệnh backend ở mục 3. Trang **tự nối lại sau khoảng 3 giây** và không cần tải lại. Web nhận `boot_id` mới trong `stream.hello`, xóa cờ quá hạn rồi đọc lại toàn bộ dữ liệu. Với `CUUNAN_STORE_BACKEND=sqlite` (có sẵn trong `env.example`, xem `store_durable` ở `/health`) thì sự vụ, phương án đang chờ duyệt và giờ kịch bản còn nguyên: đi tiếp từ chỗ dừng, riêng lượt phát đang chạy dở không tự phát tiếp. Với kho `memory` thì dữ liệu đã mất: phát lại S1 (65 giây) hoặc đi tiếp với tin mới. Thanh trên không về "Cập nhật trực tiếp" thì bấm `Ctrl+F5`. |
| Phát lại báo 409 (bàn trực đã có dữ liệu, nhật ký đã có bản ghi muộn hơn giờ kịch bản, hoặc lượt cũ "chưa dừng xong"), hoặc thao tác nhầm làm dữ liệu rối | "Chưa dừng xong": chờ vài giây cho lượt cũ xử lý nốt một tin rồi bấm lại. Còn lại: vào Diễn tập, bấm **Dừng** nếu đang phát, rồi **Làm mới dữ liệu demo** → **Làm mới dữ liệu**. Mọi tab tự tải lại nhờ `stream.reset`. Nhật ký cũ được ghi thêm một bản ghi làm mới rồi cất nguyên vẹn; chuỗi băm mới bắt đầu từ đầu. Hộp thoại báo 404/405 thì khởi động lại backend. |
| Nút "Bắt đầu phát" bị khóa, hoặc báo "Không có quyền" / "Thiếu danh tính demo" | Chỉ Người chỉ huy được bắt đầu phát lại (lý do ghi ngay cạnh nút). Đổi vai trò ở góc phải thanh trên rồi bấm lại. Nút **Dừng** thì vai trò nào cũng bấm được. |
| Bấm **Đề xuất phương án** thì báo "Phương án không có lệnh nào", không có nút phê duyệt | Không phải lỗi. Không còn đội sẵn sàng phù hợp (ví dụ các đội phù hợp đã nhận lệnh ở phương án vừa duyệt), hoặc không có sự vụ P1, P2 nào có vị trí dùng được đang chờ đội. Phương án này đứng đầu **Lịch sử phương án**, với nhãn "Không có lệnh" kèm lý do ("không còn đội sẵn sàng phù hợp" hoặc "không có sự vụ nào đang chờ đội"), kèm danh sách sự vụ chưa có đội và cảnh báo P1; không cần ai duyệt, và nhật ký vẫn ghi lần đề xuất. **Trước giám khảo:** nói "máy không bịa ra đội; P1 chưa có đội thì người chỉ huy đề nghị cấp trên hỗ trợ qua kênh chỉ huy". **Lúc khác:** muốn lại đường demo có lệnh để duyệt thì **Làm mới dữ liệu demo** và phát lại S1. |
| Nút "Làm mới dữ liệu demo" bị khóa | Lý do ghi ngay cạnh nút: vai trò chưa phải Người chỉ huy (đổi ở góc phải thanh trên), hoặc đang phát lại (bấm Dừng). |
| Trang trắng, lỗi web, hoặc cửa sổ 2 đã dừng | `Ctrl+C`, chạy lại `pnpm start -H 127.0.0.1`, rồi `Ctrl+F5`. |
| Bản đồ là nền giấy có lưới, ghi "Chưa có nền bản đồ ngoại tuyến" | **Trước giám khảo:** không sửa. Sự vụ, đội và vùng ngập vẫn hiện; nói rõ nền bản đồ chưa nạp. **Lúc khác:** mở `/basemap-status`, chép hai thư mục từ USB vào `web/public/` (mục 2.5), rồi khởi động lại web. |
| Báo cổng đang bị dùng (`address already in use`, `EADDRINUSE`, lỗi 10048) | Tiến trình cũ còn chạy. Chạy `Get-NetTCPConnection -LocalPort 8000 -State Listen \| Select-Object OwningProcess`, rồi `Stop-Process -Id <số>`. Với web thì dùng cổng 3000. |
| Mọi màn báo không kết nối được API | Mở http://127.0.0.1:8000/health. Nếu không mở được: backend chưa chạy, khởi động lại. Nếu mở được: web đang dùng bản build có `NEXT_PUBLIC_API_BASE` khác (phương án LAN), build lại theo mục 5. |
| 30 giây vẫn chưa phục hồi | Chuyển sang video dự phòng (mục 8). Có thời gian ở phần hỏi đáp thì khởi động lại và demo tiếp. |

## 7. Nói trung thực về giới hạn

Nói trước khi bị hỏi, ngắn gọn. Mọi con số lấy từ lần chạy `cuunan-replay` tối 11/12 (mục 2.1).

- **Dữ liệu tổng hợp.** Mọi tin, đội cứu hộ và số điện thoại (`0900000xxx`) đều do đội viết, có AI hỗ trợ, theo mẫu
  hình báo chí về đợt lũ 19–21/11/2025. Không có dữ liệu của người thật.
- **Số đo là số trong mẫu.** S1 là tập đội đã dùng để chỉnh quy tắc, và nhãn chưa được người rà độc lập. Bộ 71 ca
  eval (`eval/cases/tiep-nhan.yaml`) cũng đã được dùng để sửa quy tắc. Vì vậy "recall P1 bằng 1,0" chỉ có nghĩa là
  trên S1 hệ thống không bỏ sót sự vụ P1 nào; đó không phải kết quả đánh giá độc lập. Đánh giá thật cần kịch bản S2
  giữ riêng, đó là việc tiếp theo. Precision P1 thấp hơn vì hệ thống được chỉnh để thà báo dư còn hơn bỏ sót.
- **Vùng ngập chỉ để minh họa.** Đó là 10 đa giác tổng hợp quanh tâm các xã cũ, không phải ranh ngập thật. Sẽ thay bằng
  sản phẩm bản đồ ngập Copernicus EMS khi kiểm xong giấy phép.
- **Vị trí.** Nhiều tin chỉ nêu tên xã nên tọa độ là tâm xã. Vòng nét đứt thể hiện sai số cỡ xã; hệ thống không giả vờ
  chính xác tới từng nhà.
- **ETA là ước lượng:** khoảng cách đường chim bay nhân 1,4, chia cho tốc độ giả định. Chưa có ma trận đường thật hay
  tuyến tránh vùng ngập. Một đội nhận nhiều điểm thì ETA điểm sau đã cộng chặng trước và 15 phút xử lý mỗi điểm (bảng
  ghi "điểm 2/3 của đội"), nên điểm gần mà ETA lớn là đúng cách tính. Tin chỉ nêu xã thì ETA tính tới tâm xã.
- **Không dùng mô hình ngôn ngữ trong demo.** Mọi trích xuất hôm nay do bộ quy tắc làm, giao diện ghi nhãn `rules`.
  Khi có mô hình cục bộ, kết quả mang nhãn `live` hoặc `cached`. Không nêu số đo của mô hình nếu chưa đo.
- **Bộ quy tắc vẫn có thể sai** với tin chưa gặp; hai lỗi đã biết của bản trước đã được sửa (mục 4.3). Vì vậy máy
  chỉ đề xuất và người trực duyệt. Chỉ con người được hạ P1, mọi lần sửa đều vào nhật ký.
- **Danh tính chỉ là danh tính demo.** Vai trò chọn ở thanh trên được gửi qua header, chưa có đăng nhập. Đăng nhập và
  phân quyền theo xã thuộc giai đoạn thí điểm.
- **Bản CAP 1.2** mang trạng thái `Exercise` vì dữ liệu là tổng hợp.
- **Triển khai:** demo chạy trực tiếp bằng `uv` và `pnpm`. Cấu hình Docker có sẵn nhưng chưa build và chạy thử trên máy
  thật.

Không nói: "AI quyết định", "chính xác 100%", "đã triển khai thực tế", "thay thế 112/113". Hệ thống bổ sung cho tổng
đài, không thay thế.

## 8. Dự phòng: video và ảnh chụp

Video dự phòng mang tên **`demo-du-phong-12-12.webm`**. Đã có một bản quay tự động tối 10/12 bằng Playwright trên
bản gộp cuối của hai nhánh (2 phút 07 giây, 1366×768, có dòng chú thích từng bước, máy chạy OFFLINE, chỉ bộ quy tắc,
0 yêu cầu ra ngoài), lưu ở `demo-assets/video/` cạnh thư mục repo, không có trong Git; `README.txt` cạnh video ghi
mốc thời gian từng bước, kích thước và SHA-256. Nếu mã còn đổi sau đó thì quay lại theo các bước dưới; bản quay
tối 11/12 lưu đè đúng tên này, để người trực máy chỉ phải tìm một tên.

- [ ] Tối 11/12, sau lần diễn tập thứ ba (máy đang ngắt mạng), quay màn hình **đúng đường demo ở mục 4**, dài 2–3 phút.
      Dùng công cụ có sẵn của Windows: `Win+Alt+R` (Xbox Game Bar) hoặc chế độ quay video của Snipping Tool. Không quay
      thông báo hay cửa sổ cá nhân.
- [ ] Chụp sáu ảnh PNG:
  1. Bàn trực có nền bản đồ, cụm sự vụ và P1 nổi đầu.
  2. Chi tiết một sự vụ P1, thấy luật đã khớp, nhãn `rules` và dòng sai số.
  3. Cổng người dân sau khi gửi, thấy mã theo dõi.
  4. Phương án điều động, thấy dòng giải thích ETA.
  5. Lỗi 403 POL-004 khi Cán bộ trực xã bấm phê duyệt.
  6. Báo cáo, thấy kết quả kiểm chuỗi băm.
- [ ] Lưu video và ảnh ở ba nơi: màn hình nền laptop demo, USB, và laptop của một thành viên khác. Mở thử video một lần
      khi ngắt mạng để chắc trình phát chạy được.
- [ ] Quy tắc chuyển: sự cố quá 30 giây thì chuyển ngay. Người thao tác mở `demo-du-phong-12-12.webm` (video không
      tiếng) và tua tới **00:06**, chỗ bắt đầu phát lại, để phần chiếu còn khoảng 2:01. Người trình bày nói: "Máy demo
      đang trục trặc. Để giữ đúng thời gian của Hội đồng, đội chuyển sang video dự phòng dài 2 phút 07 giây, quay tự
      động ngày 10/12 trên cùng đường demo, cũng OFFLINE và chỉ bộ quy tắc. Nếu máy chạy lại, đội xin mời thầy cô tự
      gõ tin trong phần hỏi đáp." Video không thay cho phần tin của giám khảo; mốc thời gian để nói kèm nằm ở
      `README.txt` cạnh video. Nếu video được quay lại tối 11/12 thì kiểm lại mốc 00:06 và độ dài trong câu nói.
