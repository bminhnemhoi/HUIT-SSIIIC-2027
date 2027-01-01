# web: Bàn điều hành xã của Kairos

Giao diện cho cán bộ trực xã, người chỉ huy, đội cứu hộ và người dân. **AI đề xuất, con người quyết định,
hệ thống chứng minh.** Mọi thao tác ghi (đổi mức, bác bỏ, phê duyệt điều động) do người thực hiện, đi qua
lá chắn chính sách ở backend và được ghi vào nhật ký chuỗi băm.

Stack: Next.js 16 (App Router, TypeScript strict) · Tailwind CSS 4 · shadcn/ui (Radix) · TanStack Query ·
MapLibre GL JS 6 · PMTiles · Playwright. Phông Be Vietnam Pro (OFL) đóng gói cục bộ qua `@fontsource`.

## Chạy

Cần Node 24 và pnpm 12. **Chạy backend trước**, rồi mới chạy web.

```bash
# 1. Backend (cửa sổ thứ nhất)
cd backend
uv sync
uv run cuunan-api            # http://127.0.0.1:8000, tài liệu API ở /docs

# 2. Web (cửa sổ thứ hai)
cd web
pnpm install
pnpm dev                     # http://localhost:3000
```

Web phải chạy ở **cổng 3000**: CORS của backend chỉ cho phép `http://localhost:3000` và
`http://127.0.0.1:3000`.

Muốn có dữ liệu ngay: chọn vai **Người chỉ huy** ở góc phải thanh trên, mở **Diễn tập** (`/dien-tap`), chọn `S1-dong-dak-lak-2025-11`, tốc độ 2000×, bấm
“Bắt đầu phát”. Hoặc gửi tin ở **Cổng người dân** (`/gui-yeu-cau`).

### Lệnh

| Lệnh | Việc |
|---|---|
| `pnpm dev` | Chép worker MapLibre vào `public/vendor/`, chạy máy chủ phát triển |
| `pnpm build` / `pnpm start` | Bản production (`output: "standalone"`, xem mục Docker). `next start` vẫn chạy nhưng in cảnh báo về standalone; trong Docker dùng `node server.js` |
| `pnpm lint` | ESLint (cấu hình `eslint-config-next`) |
| `pnpm typecheck` | `next typegen && tsc --noEmit` |
| `pnpm gen:api` | Sinh lại `src/lib/api/schema.d.ts` từ `http://127.0.0.1:8000/openapi.json` (cần backend chạy) |
| `pnpm test` | Kiểm thử đơn vị (`node --test`, không cần máy chủ): khung khóa bản đồ, kiểu nền, script tải nền, gom cụm sự vụ, vòng sai số và nhãn ngoài địa bàn, câu giải thích ETA, luồng sự kiện trực tiếp (khởi động lại backend, làm mới dữ liệu demo, mất luồng), cờ P1 quá hạn, lệnh tải CAP và làm mới dữ liệu demo, phương án không có lệnh (C7), chú giải bản đồ thu gọn |
| `pnpm test:e2e` | Kiểm thử khói Playwright (tự bỏ qua nếu không với tới backend) |
| `pnpm fetch-tiles` | In hướng dẫn tạo nền bản đồ ngoại tuyến; thêm `-- --run` để thực thi |

Lần đầu chạy Playwright: `pnpm exec playwright install chromium`.

## Biến môi trường

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `NEXT_PUBLIC_API_BASE` | `http://127.0.0.1:8000` | Địa chỉ API mà **trình duyệt** gọi tới. Được nhúng vào mã lúc build. |
| `NEXT_PUBLIC_E2E` | tắt | Đặt `1` để bản đồ gắn móc kiểm thử `window.__cuunanMap` cho Playwright (F12 T002). Không đặt cho bản demo hay bản thật. `playwright.config.ts` đã đặt sẵn cho máy chủ dev của nó. |
| `NEXT_PUBLIC_TEN_SAN_PHAM` | `Kairos` | Tên sản phẩm trên thanh tiêu đề, cổng người dân và tiêu đề tab. Được nhúng vào mã lúc build; tối đa 40 ký tự. Không đặt thì dùng tên mặc định. |

Đặt trong `web/.env.local` (không commit) hoặc biến môi trường của shell trước khi `pnpm dev`/`pnpm build`.

## Chạy không cần Internet

- Mọi dữ liệu đến từ API cục bộ; phông chữ, worker MapLibre và nền bản đồ đều phục vụ từ chính máy chủ web.
- Kiểm thử khói ghi lại mọi yêu cầu mạng của trang và **thất bại nếu có yêu cầu ra ngoài máy**.
- Mọi kết quả trích xuất mang nhãn nguồn: `live` (mô hình chạy trực tiếp, nền đậm), `cached` (bộ đệm đã lưu,
  viền liền), `rules` (bộ quy tắc, viền nét đứt). Thanh trạng thái luôn hiện chế độ ONLINE / DEGRADED / OFFLINE.
- Trình duyệt **không bao giờ gọi Goong trực tiếp**: mọi gợi ý địa chỉ đi qua backend. Ở OFFLINE chỉ có danh bạ xã/phường
  cũ và mới cùng bộ đệm (backend không dựng máy khách Goong). Kiểm thử khói chặn và báo lỗi mọi yêu cầu ra ngoài máy, kể cả
  `*.goong.io`.

### Bản đồ ngoại tuyến

Nền bản đồ là tệp PMTiles cắt từ bản dựng hằng ngày của Protomaps (dữ liệu © OpenStreetMap contributors),
đặt tại `web/public/tiles/vn-dak-lak.pmtiles`. Tệp này **không commit** (đã có trong `.gitignore`).

Vùng cắt là **toàn tỉnh Đắk Lắk sau sáp nhập 2025** (cả bờ biển Phú Yên cũ) cộng lề khoảng 0,3°: khung
107,2–109,8° Đ, 11,9–14,0° B, maxzoom 15, khoảng 49 MB (bản dựng 08/12/2026, 46 457 ô). Phông và sprite cho nhãn
khoảng 12 MB: chỉ ba phông Noto Sans (OFL) mà kiểu “light” dùng và sprite v4 (MIT, từ tangrams/icons), kèm
`README.md` ghi giấy phép của protomaps/basemaps-assets. Gói gốc chỉ dẫn link tới giấy phép MIT của sprite, nên script
chép thêm văn bản MIT (dòng bản quyền và lời cho phép) từ `scripts/licenses/` vào `sprites/LICENSE.md`.

```bash
# Cần CLI pmtiles (go-pmtiles, BSD-3): https://github.com/protomaps/go-pmtiles/releases
# Bản Windows x86_64: đối chiếu SHA-256 của tệp .zip với "sha256:…" ghi cạnh tệp trên trang phát hành,
# giải nén pmtiles.exe ra một thư mục NGOÀI repo rồi thêm thư mục đó vào PATH.
node scripts/fetch-tiles.mjs                  # chỉ in lệnh sẽ chạy
node scripts/fetch-tiles.mjs --run --assets   # cắt nền + tải phông glyph và sprite để hiện nhãn tiếng Việt
node scripts/fetch-tiles.mjs --run --date=20261209   # chọn ngày bản dựng khác nếu bản mặc định (hôm qua) bị 404
```

Danh sách ngày còn tải được: `https://build-metadata.protomaps.dev/builds.json`. Lần tải đầu mất vài phút (mạng
chậm khoảng 7 phút); làm một lần trước buổi demo, rồi chép `public/tiles/` và `public/basemaps-assets/` ra USB.

**Khung nhìn.** Bản đồ mở ra tới cả nước (`VN_VIEW_BOUNDS`, `VN_MIN_ZOOM` trong `src/lib/config.ts`), và **quần đảo Hoàng Sa,
quần đảo Trường Sa luôn hiện, có nhãn tiếng Việt, ở mọi mức phóng**. Ranh giới tỉnh và hai quần đảo lấy từ bộ COD-AB Việt Nam của
OCHA, Cục Thống kê (CC BY-IGO 3.0), không dùng ranh giới, nhãn biển hay nhãn đảo của nền nước ngoài. Nền chi tiết chỉ có trong vùng cắt
(`MAP_MAX_BOUNDS`, trùng khung của script tải nền). Sự vụ có tọa độ ngoài vùng này không được vẽ thành ghim: bản đồ báo số lượng để người
trực xác minh ở hàng đợi (nhãn “Ngoài địa bàn — cần xác minh”). Kiểm bằng ca "khung ca nuoc" ở `e2e/offline-map.spec.ts` và
`test/basemap.test.mjs`.

Khi bản đồ khởi động, web hỏi route cục bộ `GET /basemap-status` (kiểm tra tệp trong `public/`, không gây lỗi 404
trên trình duyệt):

- **Có tệp:** dùng kiểu Protomaps “light” (`src/components/map/basemap.ts`), góc phải dưới ghi công
  “Protomaps · © OpenStreetMap contributors”. Có thêm `public/basemaps-assets/` thì hiện nhãn địa danh tiếng Việt
  (`lang: vi`: ưu tiên `name:vi` của OSM, thiếu thì dùng tên có sẵn), không có thì vẽ nền không nhãn (không cần
  glyph).
- **Không có tệp:** nền giấy trơn có lưới kinh vĩ 0,1° và thông báo nhỏ trên bản đồ. Sự vụ, đội cứu hộ và vùng
  ngập vẫn hiển thị bình thường. Không có yêu cầu mạng nào ra ngoài.

Máy chủ production (`pnpm start`, Docker) chỉ phục vụ những tệp có trong `public/` **lúc khởi động**: thêm tệp nền
thì khởi động lại máy chủ web. Chế độ `pnpm dev` thấy tệp mới ngay. Kiểm nhanh: `GET /basemap-status` phải trả
`{"tiles":true,"labels":true}`.

**Sa bàn nước dâng (`/sa-ban`, F40)** đọc thêm địa hình và mặt nước ở `public/sandbox/`, dựng một lần trên từng máy theo
`data/sandbox/README.md`, cũng phải có trước khi khởi động máy chủ web. Thiếu hai tệp này thì các con số vẫn đúng, bản đồ báo thiếu
tệp; thiếu cả gói `data/sandbox/build/` của máy chủ thì màn báo cách dựng.

Lớp vùng ngập lấy từ `GET /api/reference/flood-zones` và luôn ghi chú **dữ liệu tổng hợp, không phải ranh ngập
thật**. MapLibre v6 tự dò worker qua `import.meta.url`, bộ đóng gói không lần theo được, nên `pnpm dev`/`pnpm build`
chép `maplibre-gl-worker.mjs` vào `public/vendor/` (đã gitignore) và ứng dụng gọi `setWorkerUrl`.

Ký hiệu trên bản đồ: chấm tròn màu theo mức (P1 đỏ, chờ người duyệt hổ phách, P2 cam, P3 xám đá), viền trắng và
viền mực ngoài cùng để chấm màu sáng vẫn rõ trên nền sáng, cỡ chấm theo số người đã biết. **P1 còn mở luôn có nhãn
chữ “P1”** cạnh dấu, nên nhận ra được cả khi không phân biệt màu. Viền xanh là sự vụ đã giao đội; hình vuông là đội
cứu hộ (đội tổng hợp). Sự vụ chưa có tọa độ không vẽ được, bản đồ báo số lượng và hàng đợi gắn nhãn “thiếu vị trí”.

**Chú giải thu gọn được.** Chú giải ở góc trái dưới là một nút nhỏ **Chú giải** (`aria-expanded`), bấm hoặc
`Enter`/`Space` để mở và thu; nội dung nằm ngay trên nút. Khi người trực chưa bấm, chú giải thu gọn nếu khung bản đồ
thấp hơn 640 px (laptop 1366×768) và mở sẵn nếu khung cao hơn. Chiều cao đo trên chính khung bản đồ bằng
`ResizeObserver`, không theo chiều cao cửa sổ. Lựa chọn của người trực thắng mặc định và được nhớ trong phiên
(`sessionStorage`), kể cả khi tải lại trang. Chú giải luôn nằm trên dòng ghi công ở đáy bản đồ (Protomaps,
© OpenStreetMap contributors theo ODbL, ghi chú “Vùng ngập: dữ liệu tổng hợp cho demo”), kể cả khi khung hẹp làm dòng
đó xuống hai dòng, nên dòng ghi công luôn hiện dù chú giải mở hay thu. Mã: `src/components/map/map-legend.tsx`,
`legend-state.ts` (kiểm thử `test/map-legend.test.mjs`).

**Vòng sai số vị trí.** Vòng nét đứt quanh chấm là vùng người dân có thể đang ở. Bán kính lấy từ
`location.uncertainty_m` của backend (hợp đồng C2): tọa độ là tâm xã thì vòng cỡ xã, **kể cả khi tin ghi thôn hay số
nhà**; GPS hoặc link bản đồ khoảng 50 m, Plus Code đầy đủ khoảng 15 m, điểm ghim tay khoảng 30 m. Chi tiết sự vụ có
dòng “Sai số: khoảng … quanh tọa độ”, rê chuột lên chấm cũng thấy con số. Backend cũ chưa gửi trường này thì giữ cách
cũ (1 km cho cấp thôn, 3 km cho cấp xã) và không nêu con số. Mỗi tâm và bán kính chỉ vẽ một vòng; sự vụ đã đóng
không có vòng. Các trường mới đọc qua `src/lib/api/guards.ts`: thiếu hoặc sai kiểu thì coi là chưa biết.

**Ngoài địa bàn.** Sự vụ có `location.in_area = false` (tọa độ ngoài tỉnh Đắk Lắk) mang nhãn “Ngoài địa bàn — cần
xác minh” ở hàng đợi và ở chi tiết, kèm lời nhắc gọi lại người báo trước khi điều động. Với backend cũ, nhãn chỉ hiện
khi tọa độ nằm ngoài khung bản đồ (khung này chứa trọn tỉnh cộng lề, nên ngoài khung chắc chắn là ngoài tỉnh).

**Gom cụm.** Nhiều sự vụ chỉ có tọa độ tâm xã hoặc tâm thôn nên trùng nhau (kịch bản S1, đo ngày 10/12/2026: 49 sự
vụ có tọa độ nằm trên 15 điểm, có điểm 9 sự vụ). Bản đồ gom chúng thành một dấu nhóm: số ở giữa là số sự vụ, vòng màu theo mức cao nhất **còn mở**
bên trong (sự vụ đã đóng không tô màu nhóm), nhóm có P1 còn mở cũng mang nhãn “P1”. Rê chuột để xem số theo từng mức.
Bấm vào nhóm thì bản đồ phóng tới mức nhóm tách ra; nếu các sự vụ **trùng tọa độ**, hoặc chỉ tách được khi vượt mức
phóng to tối đa, thì mở **danh sách sự vụ tại vị trí đó** (xếp như hàng đợi: P1, chờ người duyệt, P2, P3, chưa xếp,
đã đóng). Mỗi dòng là một nút chọn sự vụ; `Esc` hoặc nút X đóng danh sách và trả tiêu điểm về bản đồ. Vòng chọn
(vòng mực viền trắng) đặt ở **tọa độ thật** của sự vụ đang chọn. Chọn sự vụ thì bản đồ phóng tới ít nhất mức 11, nơi
các tâm xã không còn gộp chung, nên vòng trùng dấu của sự vụ (hoặc dấu nhóm của các sự vụ cùng tâm xã/thôn). Thu nhỏ
tiếp thì vòng có thể nằm lệch khỏi dấu nhóm, vì dấu nhóm đặt ở trọng tâm các thành viên. Dấu nhóm và nhãn P1 vẽ bằng canvas
(`src/components/map/geo.ts`), không cần phông glyph, nên chạy cả khi chưa có `public/basemaps-assets/`.

## Danh tính và vai trò

Máy chủ chọn một trong hai chế độ lúc khởi động (`CUUNAN_AUTH_MODE`); web đọc `auth_mode` ở `GET /api/meta` rồi theo.

**`demo` (mặc định).** Không có đăng nhập. Bộ chọn ở góc phải thanh trên lưu danh tính trong `localStorage` và gửi hai
header `X-Actor-Id`, `X-Actor-Role`. Danh sách chọn mang nhãn “Danh tính demo”.

**`login` (F26).** Mọi màn nội bộ đòi đăng nhập ở `/dang-nhap`; vai lấy từ tài khoản, không chọn được trên màn hình.
Phiên nằm trong cookie HttpOnly nên phải mở web ở `http://127.0.0.1:3000`: mở bằng `localhost` thì trình duyệt coi
API ở `127.0.0.1` là trang khác và không gửi cookie (trang đăng nhập báo đúng lỗi này). Phiên hết hạn giữa ca thì một
hộp hỏi lại mật khẩu ngay trên màn đang mở, chữ đang gõ còn nguyên. Người chỉ huy nhập lại mật khẩu trước khi quyết định
một phương án điều động. Trang người dân không cần đăng nhập ở cả hai chế độ.

| Vai trò | Mã | Làm được |
|---|---|---|
| Cán bộ trực xã | `truc_xa` | Gọi lại, ghim vị trí, đổi mức có lý do, duyệt ca bất định, yêu cầu đề xuất điều động |
| Người chỉ huy | `chi_huy` | Như trên, và **phê duyệt hoặc từ chối phương án điều động**, tải CAP 1.2, bắt đầu phát lại diễn tập, làm mới dữ liệu demo |
| Đội trưởng | `doi_truong` | Báo trạng thái nhiệm vụ ở màn Hiện trường |
| Quản trị viên | `quan_tri` | Xem tổng quan theo xã, trả lời phản ánh về dữ liệu cá nhân (không xem được số gọi lại) |

Backend là nơi quyết quyền. Nút “Phê duyệt” bị khóa (có chú thích) khi vai trò không phải `chi_huy`, nhưng màn
Điều động vẫn có liên kết “gửi thử với vai trò hiện tại” để thấy lá chắn chính sách trả 403. Mọi lỗi 403 của
chính sách hiện nguyên văn mã luật và lý do tiếng Việt từ backend (ví dụ `POL-004: Chỉ người chỉ huy mới được giao
nhiệm vụ`); 409 là trạng thái không cho phép; 401 là thiếu danh tính.

Diễn tập cũng gửi danh tính: “Bắt đầu phát” chỉ mở cho `chi_huy` (backend nhận thêm `quan_tri`) và bị khóa, có ghi
lý do, với vai trò khác; “Dừng” mở cho mọi vai trò vì dừng là hướng an toàn. Cả hai lệnh được backend ghi nhật ký.

## Bản đồ màn hình

| Đường dẫn | Màn | Tính năng | API dùng |
|---|---|---|---|
| `/` | Bàn trực: hàng đợi, bản đồ, chi tiết sự vụ, tìm vị trí chi tiết | F12, F13, F08 | `GET /api/incidents`, `/api/incidents/{id}`, `/api/reviews`, `/api/teams`, `/api/meta`, `/api/reference/flood-zones`, `/api/geo/suggest`, `/api/geo/place`; `POST …/callback`, `…/location`, `…/location-candidates`, `…/priority`, `…/review` |
| `/dieu-dong` | Đề xuất và phê duyệt phương án, danh sách lực lượng | F14 | `POST /api/dispatch/propose`, `GET /api/dispatch/plans`, `POST /api/dispatch/{plan_id}/decision` |
| `/doi` | Hiện trường (mô phỏng ứng dụng đội, dùng tốt trên điện thoại); “Đã an toàn” phải xác nhận | F15 | `POST /api/teams/{team_id}/status` |
| `/bao-cao` | Sitrep, tải CAP 1.2 (chỉ người chỉ huy), hộp thư đi “Tin tự động”, nhật ký và kiểm tra chuỗi băm | F17, F16, F02 | `GET /api/reports/sitrep`, `/api/reports/cap` (có danh tính; backend chưa có thì `/api/reports/cap.xml`), `/api/outbox`, `/api/ledger`, `/api/ledger/verify` |
| `/dien-tap` | Điều khiển trình phát lại kịch bản, làm mới dữ liệu demo (chỉ người chỉ huy) | F04 | `GET /api/replay`, `POST /api/replay/start`, `/api/replay/stop`, `/api/demo/reset` |
| `/dang-nhap` | Đăng nhập; chỉ dùng khi máy chủ chạy chế độ `login` | F26 | `POST /api/auth/login`, `/api/auth/logout`, `/api/auth/reauth`, `GET /api/auth/me` |
| `/diem-danh` | Đợt điểm danh an toàn: chọn thôn hoặc vẽ vùng, xem trước, người chỉ huy duyệt và gửi, sáu số đếm, tổng kết | F32 | `GET /api/checkins`, `/api/checkins/areas`, `…/{id}/preview`, `…/{id}/summary`; `POST /api/checkins`, `…:approve`, `…:cancel`, `…:close`, `…/simulator` |
| `/tinh` | Tổng quan theo xã, chỉ đọc: số đếm của một bàn trực chia theo xã, xã quá tải lên đầu | F33 | `GET /api/province/overview` |
| `/ban-113` | Bàn 113 mô phỏng: gói bên nhận đọc được và câu trả lời; đề nghị gửi nằm ở thẻ chuyển giao của sự vụ | F36 | `GET /api/interop/desk`, `/api/interop/handoffs`, `PUT /api/interop/desk` |
| `/phan-anh` | Phản ánh về dữ liệu cá nhân: hạn trả lời, hạn làm xong, đóng | F28 | `GET /api/data-requests`, `…/{id}/contact`; `POST …/{id}/respond`, `…/{id}/close` |
| `/ca-nuoc`, `/toan-canh`, `/toan-canh/ca-nuoc`, `/sa-ban-3d` | Bản đồ cả nước, các màn 3D; số liệu minh họa có nhãn trên màn hình | F40, F41 | Tệp dựng sẵn trong `public/`; lớp thiên tai từ `GET /api/hazards` |
| `/gui-yeu-cau` | Cổng người dân: gửi yêu cầu (kèm ô địa chỉ có gợi ý), tra cứu mã theo dõi, phản ánh về dữ liệu của mình | F05, F16, F28 | `POST /api/messages`, `GET /api/geo/suggest?live=false`, `GET /api/tickets/{code}` |

Bốn màn `/diem-danh`, `/tinh`, `/ban-113`, `/phan-anh` nằm sau nút “Việc khác” trên thanh icon; mỗi vai chỉ thấy việc của mình.

Thanh trạng thái (mọi màn nội bộ): chế độ vận hành, nhà cung cấp mô hình, dịch vụ địa chỉ (`/health` và
`GET /api/geo/status`), tình trạng chuỗi băm, kết nối SSE (`GET /api/events`), đồng hồ hệ thống (giờ kịch bản khi
đang phát lại; thời gian chờ tính theo đồng hồ này, không theo đồng hồ trình duyệt).

## Địa chỉ: danh bạ cục bộ và Goong (tùy chọn)

Backend luôn có danh bạ xã/phường **cũ và mới** (nhận chữ không dấu). Goong REST V2 là lớp trực tuyến tùy chọn, chủ yếu
để có tên **thôn/xóm**; bật và đặt khóa ở backend, xem [`backend/README.md`](../backend/README.md), mục “Cấu hình Goong
(tùy chọn)”. Web không giữ khóa và không cần cấu hình gì thêm.

**Chip “Địa chỉ” trên thanh trạng thái**

| Chip | Nghĩa |
|---|---|
| `Địa chỉ: cục bộ` | Chưa bật Goong: chỉ danh bạ cục bộ |
| `Địa chỉ: Goong · trực tiếp · còn N lượt` | Gọi trực tiếp được. N = trần trong ngày của backend (`CUUNAN_GEO_DAILY_LIMIT`) trừ số lượt đã gọi, không vượt số Goong báo còn |
| `Địa chỉ: Goong · chỉ bộ đệm` | Goong đã bật nhưng lúc này không gọi được (OFFLINE, DEGRADED, thiếu khóa, ngắt mạch, hết lượt): dùng bộ đệm và danh bạ cục bộ |

Rê chuột hoặc Tab vào chip để xem lý do backend đưa ra, khóa đã đặt hay chưa (chỉ số ký tự), số lượt đã gọi trong ngày
và số mục trong bộ đệm. Chip chuyển màu hổ phách khi đang ONLINE mà Goong không dùng được.

**Cổng người dân.** Ô “Thôn/xóm, xã (tên cũ cũng được)” không bắt buộc và không bao giờ chặn việc gửi. Gợi ý xuất hiện
sau 3 ký tự, trễ 350 ms. Combobox theo mẫu WAI-ARIA: `↓`/`↑` chọn, `Enter` dùng, `Esc` đóng. Khi chọn một xã, phần thôn
đã gõ được giữ lại (“thôn 2 hoa thinh” → “thôn 2, Xã Hòa Thịnh, Tỉnh Đắk Lắk”). Nội dung ô được gửi trong trường
`address` của `POST /api/messages`.

Cổng này **chỉ xin gợi ý cục bộ** (`live=false`), vì hai lý do:

- Chữ người dân gõ là dữ liệu cá nhân. Chỉ backend mới được tách thẻ địa danh rồi gửi Goong (POL-007).
- Ai cũng mở được cổng công khai, nên gợi ý trực tuyến ở đây có thể tiêu hết hạn mức gọi Goong trong ngày mà bàn trực cần.

Backend cũng tự giữ điều này: gợi ý Goong (`live=true`) và tra mã `goong:` chưa có trong bộ đệm chỉ chạy khi yêu cầu kèm
danh tính người trực (`X-Actor-Id`, `X-Actor-Role`). Cổng người dân không gửi danh tính. Lỗi hay không có gợi ý thì ô vẫn
nhận chữ bình thường, không báo gì.

**Bàn trực, tab “Ghim vị trí” → “Tìm vị trí chi tiết”**

- “Tìm ứng viên từ tin báo” gọi `POST /api/incidents/{id}/location-candidates` kèm danh tính demo. Nút này không tự chạy,
  vì mỗi lần gọi ghi một dòng `GEO:CANDIDATES` đứng tên người trực vào nhật ký và có thể tốn lượt Goong.
- Mỗi ứng viên hiện các thông tin sau:
  - nhãn nguồn: `trực tiếp` (nền đậm), `bộ đệm` (viền liền) hoặc `cục bộ` (viền nét đứt);
  - độ phân giải và bán kính bất định;
  - khoảng cách tới vị trí hiện tại;
  - “trong xã đã xác định” hoặc cảnh báo “khác xã — kiểm tra lại”.
- Khi Goong không dùng được, lý do của backend hiện ở đầu danh sách. Nếu không có ứng viên nào, lý do thay chỗ danh sách
  trống.
- Ô “Tra cứu thủ công” dùng `/api/geo/suggest?live=true` (cục bộ trước, Goong sau nếu được phép, mỗi gợi ý có nhãn nguồn)
  và `/api/geo/place` để lấy tọa độ của gợi ý đã chọn. Cả hai gửi kèm danh tính demo, vì backend chỉ gọi Goong cho người
  trực.
- **Không có gì tự áp dụng.** Bấm “Dùng vị trí này” rồi “Xác nhận vị trí” thì web mới gọi `POST …/location` với
  `source: "goi_y_dia_chi"`, kèm `provider`, `label`, `place_ref` và `resolution`. Nhật ký ghi “Đặt vị trí theo gợi ý địa
  chỉ”. Ghim tay trên bản đồ vẫn gửi `source: "ghim"`.

**Điều động.** Khung cảnh báo ETA đọc `closures_snapshot` của phương án và nói nguồn thời gian di chuyển theo từng
phương tiện: ước lượng đường chim bay ×1,4 ở tốc độ của phương tiện, bảng đường OpenStreetMap lưu sẵn, hoặc đường thật theo
Goong cho đội đường bộ (trực tiếp, bộ đệm, hay cả hai). Dòng lệnh ghi riêng khi số phút là ước lượng, khi đường thẳng cắt vùng
chặn, và khi xe dừng cách nơi cần tới từ 500 m. Nếu không dùng được Goong, khung ghi kèm lý do. Chuỗi gốc nằm trong tooltip để đối chiếu nhật
ký.

Phím tắt ở Bàn trực: `J`/`K` (hoặc `↑`/`↓` khi đang ở hàng đợi) chuyển sự vụ, `/` tìm, `G` ghim vị trí cho sự vụ
đang chọn, `Esc` hủy ghim.

**Luồng sự kiện trực tiếp (SSE, hợp đồng C1).** Web đọc `GET /api/events?since=N`. Đầu mỗi kết nối backend gửi
`stream.hello` với `{boot_id, last_seq}`. Nếu `boot_id` khác lần trước (backend đã khởi động lại), web xóa cờ quá hạn,
đọc lại mọi truy vấn và nối lại từ 0 ngay, không chờ backend tự nhận ra (backend chỉ biết khi `since` lớn hơn số thứ
tự mới nhất). Nhận `stream.reset` (làm mới dữ liệu demo) thì web làm như vậy trên chính kết nối đang mở. Sự kiện tới
`last_seq` của lần nối đầu là lịch sử: dữ liệu vẫn cập nhật nhưng không báo động lại. Mất luồng thì sau 3 giây web nối
lại với `since` cuối và đọc lại mọi truy vấn, nên cả với backend chưa có C1 màn hình cũng không đứng yên. Mã:
`src/lib/stream.ts` (con trỏ luồng), `src/lib/live-stream.ts` (nối dây, kiểm thử bằng EventSource giả),
`src/lib/events.tsx` (gắn vào React).

**Cờ “P1 quá hạn chưa có đội”.** Backend gửi cảnh báo `P1_QUA_HAN` một lần cho mỗi sự vụ. Web giữ các cảnh báo đã
nhận, nhưng chỉ gắn cờ khi sự vụ vẫn là P1, chưa có đội và không ở ASSIGNED, EN_ROUTE, RESOLVED hay REJECTED
(`src/lib/overdue.ts`). ESCALATED cố ý vẫn mang cờ, vì đề nghị cấp trên hỗ trợ chưa phải là đã có đội tới; đây cũng
là cách `p1_overdue` và số “P1 chưa có đội” của báo cáo tình hình tính sau bản sửa backend 3689313 (nhánh
`fix/gd0-an-toan`), nên bàn trực và báo cáo nói cùng một con số. Đội báo “Không tiếp cận được” thì sự vụ về TRIAGED,
bỏ đội, và cờ hiện lại. Các cảnh báo khác kèm lời tiếng Việt (`message_vi`), như “P1 chưa có đội phù hợp” hay “P1 chờ người
trực xem lại” khi lập phương án, hiện thành thông báo với nguyên lời của backend; không gắn cờ quá hạn.

**Phương án không có lệnh (hợp đồng C7).** Khi solver không giao được lệnh nào (không còn đội sẵn sàng phù hợp, hoặc
không có sự vụ P1, P2 nào có vị trí dùng được đang chờ đội), backend lưu phương án ở trạng thái cuối `KHONG_CO_LENH`:
không cần ai duyệt và không duyệt được (409). Nhật ký vẫn ghi `PLAN:DE_XUAT` như mọi lần đề xuất, kèm danh sách chưa có
đội và cảnh báo P1. Màn Điều động:

- báo “Phương án không có lệnh nào” kèm một dòng tóm tắt, thay cho “Đã có phương án đề xuất”;
- xếp phương án vào **Lịch sử phương án** với nhãn “Không có lệnh” kèm lý do đúng với phương án: “không còn đội sẵn
  sàng phù hợp” khi có sự vụ chờ đội mà không giao được, “P1 còn chờ người trực xem lại”, hoặc “không có sự vụ nào
  đang chờ đội”. Phương án không bao giờ vào danh sách chờ duyệt, nên không đẩy phương án mới xuống; cột người quyết
  ghi “không cần duyệt”;
- dưới dòng đó liệt kê các sự vụ chưa có đội (mở được từng sự vụ) và lời cảnh báo P1: “P1 chưa có đội phù hợp” (đề
  nghị cấp trên hỗ trợ làm qua kênh chỉ huy, ngoài hệ thống) và “P1 chờ người trực xem lại” (đội được giữ cho sự vụ).
  Phương án mới nhất mở sẵn phần này; nếu không có sự vụ nào đủ điều kiện thì dòng tóm tắt nói đúng như vậy;
- không có nút phê duyệt hay từ chối. Nút chỉ hiện ở phương án còn lệnh chờ duyệt.

Backend chưa có C7 để phương án 0 lệnh ở `DE_XUAT`; web cũng coi phương án đó là không có lệnh. Mã: `src/lib/plans.ts`
(kiểm thử `test/plans.test.mjs`).

**Thao tác cần xác nhận.** “Đã an toàn” ở Hiện trường đưa sự vụ vào RESOLVED, không đảo được, nên mở hộp thoại nhắc
mã phiếu, xã, số người, nhóm dễ tổn thương và ghi chú sẽ gửi. “Làm mới dữ liệu demo” ở Diễn tập cũng hỏi lại, kèm số sự
vụ, số đội và số bản ghi nhật ký lấy từ `/health`. Hộp thoại dùng Radix AlertDialog (`src/components/ui/alert-dialog.tsx`,
`src/components/console/confirm-dialog.tsx`): tiêu điểm đầu ở nút “Quay lại”, `Esc` đóng, bấm ra ngoài không đóng,
hộp thoại giữ mở tới khi có kết quả và hiện lỗi ngay bên trong.

**Tải CAP (hợp đồng C3) và làm mới dữ liệu demo (hợp đồng C4).** Hai lệnh gửi kèm danh tính demo
(`src/lib/api/commands.ts`). Nút chỉ bật với người chỉ huy; vai trò khác thấy lý do ngay cạnh nút. Ở Báo cáo vẫn có
liên kết “gửi thử với vai trò hiện tại” để thấy lá chắn chính sách trả 403. Làm mới dữ liệu demo còn bị khóa khi đang
phát lại; nếu backend vẫn trả 409 thì hộp thoại nói phải dừng phát lại trước, còn backend chưa có lệnh này (404/405)
thì hộp thoại hướng dẫn khởi động lại backend.

## Mã nguồn

```
src/app/(console)/        các màn nội bộ, dùng chung thanh trên và luồng SSE
src/app/(public)/         cổng người dân, không có danh tính, không mở SSE
src/components/console/   hàng đợi, chi tiết, thao tác, điều động, hiện trường, báo cáo, diễn tập
src/components/map/       MapLibre + PMTiles, gom cụm sự vụ, hình học vùng bất định, biểu tượng đội
src/lib/api/              schema.d.ts (sinh từ OpenAPI), types.ts (viết tay cho các phản hồi dict), guards.ts
                          (đọc an toàn trường tùy chọn mới), client, hooks
src/lib/api/commands.ts   lệnh có danh tính: tải CAP, làm mới dữ liệu demo
src/lib/stream.ts         con trỏ luồng SSE: since, boot_id, ranh giới lịch sử
src/lib/live-stream.ts    luồng SSE: cập nhật bộ đệm truy vấn, nối lại, phục hồi khi backend khởi động lại
src/lib/events.tsx        gắn luồng SSE vào React (thanh trạng thái, cờ quá hạn, thông báo)
src/lib/overdue.ts        cờ “P1 quá hạn chưa có đội” theo dữ liệu hiện tại
src/lib/plans.ts          trạng thái phương án điều động, chờ duyệt và lịch sử, cảnh báo P1 của phương án (C7)
src/lib/address.ts        bỏ dấu, ghép địa chỉ đã gõ với gợi ý, định dạng khoảng cách/độ bất định
src/lib/travel-source.ts  đọc closures_snapshot của phương án thành nguồn thời gian di chuyển
src/components/address-combobox.tsx   ô địa chỉ có gợi ý (WAI-ARIA combobox), dùng chung cho cổng người dân và bàn trực
scripts/                  fetch-tiles.mjs, copy-maplibre-worker.mjs
e2e/                      kiểm thử khói Playwright
```

Phản hồi của nhiều endpoint là `dict[str, Any]` nên OpenAPI không mô tả; kiểu cho chúng viết tay ở
`src/lib/api/types.ts` theo `backend/src/cuunan/service/views.py` và `domain/`. Khi backend đổi, chạy
`pnpm gen:api` và cập nhật file này.

## Docker

```bash
docker build -t ban-truc-web --build-arg NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 web
docker run --rm -p 127.0.0.1:3000:3000 \
  -v "$PWD/web/public/tiles:/app/public/tiles:ro" \
  -v "$PWD/web/public/basemaps-assets:/app/public/basemaps-assets:ro" ban-truc-web
```

Ảnh nhiều tầng trên `node:24-slim`, pnpm qua corepack, chạy `node server.js` bằng người dùng `node` (không phải
root). `infra/docker-compose.yml` tham chiếu dịch vụ `web` (profile `web`, context `../web`) và gắn sẵn hai thư mục
nền bản đồ, chỉ đọc. Nền bản đồ không nằm trong ảnh (`web/.dockerignore`), nên phải tạo trước trên máy chạy (mục
Bản đồ ngoại tuyến); thiếu thì bản đồ dùng nền giấy có lưới. Bản demo 12/12 chạy bằng `pnpm start`, không dùng
Docker: xem `docs/HUIT-SSIIC-2026/08-runbook-demo.md`.

## Phụ thuộc và giấy phép

Không có phụ thuộc AGPL, GPL hay phi thương mại. Kiểm tra bằng script của repo:

```bash
pnpm --dir web licenses list --prod --json | python tools/check_licenses.py node   # chạy ở gốc repo
```

Cây phụ thuộc đầy đủ (gồm công cụ build) có thêm 4 gói “cần xem”, không gói nào bị cấm: `lightningcss` (MPL-2.0,
Tailwind dùng lúc build), `axe-core` (MPL-2.0, trong plugin ESLint), và `@img/sharp-*` (Apache-2.0 kèm libvips
LGPL-3.0). `sharp` là phụ thuộc tùy chọn của Next cho `next/image`; web không dùng `next/image`.

| Gói | Giấy phép | Vì sao |
|---|---|---|
| next, react, react-dom | MIT | Khung giao diện |
| tailwindcss, tw-animate-css | MIT | CSS |
| shadcn (CLI + `tailwind.css`), radix-ui, cn | MIT | Thành phần giao diện truy cập được |
| class-variance-authority | Apache-2.0 | Biến thể thành phần |
| lucide-react | ISC | Biểu tượng |
| sonner | MIT | Thông báo |
| @tanstack/react-query | MIT | Truy vấn, bộ đệm, làm mới khi có SSE |
| maplibre-gl | BSD-3-Clause | Bản đồ |
| pmtiles, @protomaps/basemaps | BSD-3-Clause | Nền bản đồ ngoại tuyến |
| @fontsource/be-vietnam-pro | OFL-1.1 | Phông tiếng Việt đóng gói cục bộ |
| openapi-typescript (dev) | MIT | Sinh kiểu TypeScript từ OpenAPI |
| @playwright/test (dev) | Apache-2.0 | Kiểm thử khói |
| typescript, eslint, eslint-config-next (dev) | Apache-2.0 / MIT | Kiểm tra mã |

Dữ liệu nền bản đồ (khi tải): © OpenStreetMap contributors (ODbL), hiển thị ở góc bản đồ.

## Khoảng trống đã biết

- **Danh tính chỉ là demo.** Không có đăng nhập, không có phạm vi xã (F26 GĐ1).
- **Luồng SSE lần đầu nhận lại toàn bộ lịch sử** (`since=0`, backend chưa đọc `Last-Event-ID`). Web chỉ cập nhật dữ
  liệu và không báo động lại các cảnh báo cũ: tới `last_seq` của `stream.hello`, hoặc trong 1,5 giây đầu với backend
  chưa có hợp đồng C1.
- **Đồng hồ hệ thống giữ ở giờ kịch bản sau khi phát lại xong**, nên thời gian chờ đứng yên cho tới khi khởi động lại
  backend. Bàn trực phải trống mới phát lại được: nếu đã có tin (kể cả tin gửi thử ở cổng người dân hay kiểm thử
  khói), backend trả 409 và giao diện hiện nguyên lời của backend; bấm “Làm mới dữ liệu demo” trước (cần backend có
  hợp đồng C4).
- **Cảnh báo P1 trên màn Điều động dựng lại từ phương án:** phương án chỉ lưu mã các sự vụ chưa có đội, nên khối
  “P1 chưa có đội phù hợp” theo mức và trạng thái **hiện tại** của sự vụ. Người đã đổi mức sau lần đề xuất thì khối đi
  theo mức mới; sự vụ từ đó đã có đội (đề xuất, giao, đang tới) hay đã đóng thì rời khối, và P1 đã được xem lại thì rời
  khối “P1 chờ người trực xem lại”. Cảnh báo gốc vẫn nằm trong nhật ký (`ALERT:P1_KHONG_DU_DOI`, `ALERT:P1_CHO_DUYET`).
- **Chưa sửa từng lệnh điều động:** người chỉ huy chỉ chọn duyệt hay không từng lệnh; đổi đội cho một lệnh (F14 tiêu
  chí 3) cần backend hỗ trợ.
- **Chưa hiện tin gốc** (văn bản đã che PII) trong bảng bằng chứng (F12 tiêu chí 4): API chi tiết chưa trả trường này.
- **Hiện trường là mô phỏng:** chưa có thẻ nhiệm vụ riêng của đội (Plus Code, liên lạc chỉ cho đội được giao), chưa
  có nút “Đã tới”; dữ liệu lấy từ hàng đợi chung.
- **Chưa có công tắc chế độ** ONLINE/DEGRADED/OFFLINE trên giao diện (F19 GĐ0): chỉ hiển thị.
- **ETA chỉ là ước tính:** đội đi xe và đi bộ lấy từ bảng đường OpenStreetMap lưu sẵn (tốc độ theo loại đường là giả định, chưa
  tránh vùng ngập); ca nô và điểm ngoài bảng là khoảng cách đường chim bay × 1,4 chia cho tốc độ giả định (ca nô 12, đường
  bộ 20, đi bộ 3,5 km/h). Tuyến tránh ngập chỉ có khi máy chủ chạy với `CUUNAN_ROUTER=local`. Màn
  Điều động ghi rõ cách tính này (`etaBasisVi` trong `src/lib/vocab.ts`, kiểm thử đối chiếu với `solver.py`). Một đội
  nhận tới ba điểm: ETA của điểm sau đã cộng các chặng trước và 15 phút xử lý ở mỗi điểm trước (`SERVICE_S`), nên
  bảng lệnh ghi “điểm 2/3 của đội” cạnh ETA. Vị trí chỉ biết tới cấp xã thì ETA tính tới tâm xã.
- **Tệp CAP chỉ tải về máy.** Chỉ người chỉ huy tải được và yêu cầu mang danh tính để backend kiểm qua POL-006
  (hợp đồng C3), nhưng chưa có bước duyệt và ký bản sitrep riêng trước khi xuất (F17 tiêu chí 3).
- Màn hình nhỏ hơn 1024 px xếp ba vùng của Bàn trực theo chiều dọc; Bàn trực được thiết kế cho laptop 1366 px trở lên.
- **Ứng viên vị trí chưa xem trước trên bản đồ.** Người trực đọc nhãn, khoảng cách và cảnh báo khác xã rồi xác nhận; muốn
  chỉnh điểm thì ghim tay sau đó.
- **Gợi ý ở cổng người dân chỉ có cấp xã** (danh bạ cục bộ). Tên thôn người dân gõ vẫn được gửi trong `address`; bàn trực
  dùng nó để tìm ứng viên cấp thôn khi Goong được bật.
