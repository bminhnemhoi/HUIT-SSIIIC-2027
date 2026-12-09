# web: Bàn điều hành xã của [Tên dự án]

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

Muốn có dữ liệu ngay: mở **Diễn tập** (`/dien-tap`), chọn `S1-dong-dak-lak-2025-11`, tốc độ 2000×, bấm
“Bắt đầu phát”. Hoặc gửi tin ở **Cổng người dân** (`/gui-yeu-cau`).

### Lệnh

| Lệnh | Việc |
|---|---|
| `pnpm dev` | Chép worker MapLibre vào `public/vendor/`, chạy máy chủ phát triển |
| `pnpm build` / `pnpm start` | Bản production (`output: "standalone"`, xem mục Docker). `next start` vẫn chạy nhưng in cảnh báo về standalone; trong Docker dùng `node server.js` |
| `pnpm lint` | ESLint (cấu hình `eslint-config-next`) |
| `pnpm typecheck` | `next typegen && tsc --noEmit` |
| `pnpm gen:api` | Sinh lại `src/lib/api/schema.d.ts` từ `http://127.0.0.1:8000/openapi.json` (cần backend chạy) |
| `pnpm test:e2e` | Kiểm thử khói Playwright (tự bỏ qua nếu không với tới backend) |
| `pnpm fetch-tiles` | In hướng dẫn tạo nền bản đồ ngoại tuyến; thêm `-- --run` để thực thi |

Lần đầu chạy Playwright: `pnpm exec playwright install chromium`.

## Biến môi trường

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `NEXT_PUBLIC_API_BASE` | `http://127.0.0.1:8000` | Địa chỉ API mà **trình duyệt** gọi tới. Được nhúng vào mã lúc build. |
| `NEXT_PUBLIC_CITIZEN_GEO_LIVE` | `false` | `true` cho phép ô địa chỉ ở cổng người dân xin cả gợi ý Goong (qua backend). Mặc định chỉ dùng danh bạ cục bộ, xem mục “Địa chỉ”. Nhúng vào mã lúc build. |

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

```bash
# Cần CLI pmtiles (go-pmtiles, BSD-3): https://github.com/protomaps/go-pmtiles/releases
node scripts/fetch-tiles.mjs                  # chỉ in lệnh sẽ chạy
node scripts/fetch-tiles.mjs --run            # khung 108.6,12.6 → 109.5,13.8 (lon,lat), maxzoom 15
node scripts/fetch-tiles.mjs --run --assets   # thêm phông glyph + sprite để hiện nhãn địa danh tiếng Việt
node scripts/fetch-tiles.mjs --run --date=20261208   # chọn ngày bản dựng khác nếu bản mặc định đã bị xóa
```

Khi bản đồ khởi động, web hỏi route cục bộ `GET /basemap-status` (kiểm tra tệp trong `public/`, không gây lỗi 404
trên trình duyệt):

- **Có tệp:** dùng kiểu Protomaps “light”. Có thêm `public/basemaps-assets/` thì hiện nhãn địa danh (`lang: vi`),
  không có thì vẽ nền không nhãn (không cần glyph).
- **Không có tệp:** nền giấy trơn có lưới kinh vĩ 0,1° và thông báo nhỏ trên bản đồ. Sự vụ, đội cứu hộ và vùng
  ngập vẫn hiển thị bình thường. Không có yêu cầu mạng nào ra ngoài.

Máy chủ production (`pnpm start`, Docker) chỉ phục vụ những tệp có trong `public/` **lúc khởi động**: thêm tệp nền
thì khởi động lại máy chủ web. Chế độ `pnpm dev` thấy tệp mới ngay.

Lớp vùng ngập lấy từ `GET /api/reference/flood-zones` và luôn ghi chú **dữ liệu tổng hợp, không phải ranh ngập
thật**. MapLibre v6 tự dò worker qua `import.meta.url`, bộ đóng gói không lần theo được, nên `pnpm dev`/`pnpm build`
chép `maplibre-gl-worker.mjs` vào `public/vendor/` (đã gitignore) và ứng dụng gọi `setWorkerUrl`.

Ký hiệu trên bản đồ: chấm tròn màu theo mức (P1 đỏ, chờ người duyệt hổ phách, P2 cam, P3 xám đá), cỡ chấm theo
số người đã biết; vòng nét đứt quanh chấm là **độ bất định** của vị trí cấp thôn (1 km) hoặc cấp xã (3 km); viền
xanh là sự vụ đã giao đội; hình vuông là đội cứu hộ (đội tổng hợp). Sự vụ chưa có tọa độ không vẽ được, bản đồ
báo số lượng và hàng đợi gắn nhãn “thiếu vị trí”.

## Danh tính và vai trò (demo GĐ0)

Không có đăng nhập. Bộ chọn ở góc phải thanh trên lưu danh tính trong `localStorage` và gửi hai header
`X-Actor-Id`, `X-Actor-Role` với mọi lệnh ghi. Nhãn trên giao diện: “Danh tính demo — GĐ1 thay bằng đăng nhập”.

| Vai trò | Mã | Làm được |
|---|---|---|
| Cán bộ trực xã | `truc_xa` | Gọi lại, ghim vị trí, đổi mức có lý do, duyệt ca bất định, yêu cầu đề xuất điều động |
| Người chỉ huy | `chi_huy` | Như trên, và **phê duyệt hoặc từ chối phương án điều động** |
| Đội trưởng | `doi_truong` | Báo trạng thái nhiệm vụ ở màn Hiện trường |

Backend là nơi quyết quyền. Nút “Phê duyệt” bị khóa (có chú thích) khi vai trò không phải `chi_huy`, nhưng màn
Điều động vẫn có liên kết “gửi thử với vai trò hiện tại” để thấy lá chắn chính sách trả 403. Mọi lỗi 403 của
chính sách hiện nguyên văn mã luật và lý do tiếng Việt từ backend (ví dụ `POL-004: Chỉ người chỉ huy mới được giao
nhiệm vụ`); 409 là trạng thái không cho phép; 401 là thiếu danh tính.

## Bản đồ màn hình

| Đường dẫn | Màn | Tính năng | API dùng |
|---|---|---|---|
| `/` | Bàn trực: hàng đợi, bản đồ, chi tiết sự vụ, tìm vị trí chi tiết | F12, F13, F08 | `GET /api/incidents`, `/api/incidents/{id}`, `…/location-candidates`, `/api/reviews`, `/api/teams`, `/api/meta`, `/api/reference/flood-zones`, `/api/geo/suggest`, `/api/geo/place`; `POST …/callback`, `…/location`, `…/priority`, `…/review` |
| `/dieu-dong` | Đề xuất và phê duyệt phương án, danh sách lực lượng | F14 | `POST /api/dispatch/propose`, `GET /api/dispatch/plans`, `POST /api/dispatch/{plan_id}/decision` |
| `/doi` | Hiện trường (mô phỏng ứng dụng đội, dùng tốt trên điện thoại) | F15 | `POST /api/teams/{team_id}/status` |
| `/bao-cao` | Sitrep, tải CAP 1.2, hộp thư đi “Tin tự động”, nhật ký và kiểm tra chuỗi băm | F17, F16, F02 | `GET /api/reports/sitrep`, `/api/reports/cap.xml`, `/api/outbox`, `/api/ledger`, `/api/ledger/verify` |
| `/dien-tap` | Điều khiển trình phát lại kịch bản | F04 | `GET /api/replay`, `POST /api/replay/start`, `/api/replay/stop` |
| `/gui-yeu-cau` | Cổng người dân: gửi yêu cầu (kèm ô địa chỉ có gợi ý), tra cứu mã theo dõi | F05, F16 | `POST /api/messages`, `GET /api/geo/suggest?live=false`, `GET /api/tickets/{code}` |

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

Mặc định cổng này **chỉ xin gợi ý cục bộ** (`live=false`), vì hai lý do:

- Chữ người dân gõ là dữ liệu cá nhân. Chỉ backend mới được tách thẻ địa danh rồi gửi Goong (POL-007).
- Ai cũng mở được cổng công khai, nên gợi ý trực tuyến ở đây có thể tiêu hết hạn mức gọi Goong trong ngày mà bàn trực cần.

Lỗi hay không có gợi ý thì ô vẫn nhận chữ bình thường, không báo gì. Bật `NEXT_PUBLIC_CITIZEN_GEO_LIVE=true` chỉ khi đã
cân nhắc hai điểm trên. Khi gợi ý Goong hiện ra, dưới danh sách có dòng “Gợi ý địa chỉ: Goong”.

**Bàn trực, tab “Ghim vị trí” → “Tìm vị trí chi tiết”**

- “Tìm ứng viên từ tin báo” gọi `GET /api/incidents/{id}/location-candidates`. Nút này không tự chạy, vì mỗi lần gọi ghi
  một dòng `GEO:CANDIDATES` vào nhật ký và có thể tốn lượt Goong.
- Mỗi ứng viên hiện các thông tin sau:
  - nhãn nguồn: `trực tiếp` (nền đậm), `bộ đệm` (viền liền) hoặc `cục bộ` (viền nét đứt);
  - độ phân giải và bán kính bất định;
  - khoảng cách tới vị trí hiện tại;
  - “trong xã đã xác định” hoặc cảnh báo “khác xã — kiểm tra lại”.
- Khi Goong không dùng được, lý do của backend hiện ở đầu danh sách. Nếu không có ứng viên nào, lý do thay chỗ danh sách
  trống.
- Ô “Tra cứu thủ công” dùng `/api/geo/suggest` (cục bộ trước, Goong sau nếu được phép, mỗi gợi ý có nhãn nguồn) và
  `/api/geo/place` để lấy tọa độ của gợi ý đã chọn.
- **Không có gì tự áp dụng.** Bấm “Dùng vị trí này” rồi “Xác nhận vị trí” thì web mới gọi `POST …/location` với
  `source: "goi_y_dia_chi"`, kèm `provider`, `label`, `place_ref` và `resolution`. Nhật ký ghi “Đặt vị trí theo gợi ý địa
  chỉ”. Ghim tay trên bản đồ vẫn gửi `source: "ghim"`.

**Điều động.** Khung cảnh báo ETA đọc `closures_snapshot` của phương án và nói nguồn thời gian di chuyển theo từng
phương tiện: ước lượng đường chim bay ×1,4 ở tốc độ của phương tiện, hoặc đường thật theo Goong cho đội đường bộ (trực
tiếp, bộ đệm, hay cả hai). Nếu không dùng được Goong, khung ghi kèm lý do. Chuỗi gốc nằm trong tooltip để đối chiếu nhật
ký.

Phím tắt ở Bàn trực: `J`/`K` (hoặc `↑`/`↓` khi đang ở hàng đợi) chuyển sự vụ, `/` tìm, `G` ghim vị trí cho sự vụ
đang chọn, `Esc` hủy ghim.

## Mã nguồn

```
src/app/(console)/        các màn nội bộ, dùng chung thanh trên và luồng SSE
src/app/(public)/         cổng người dân, không có danh tính, không mở SSE
src/components/console/   hàng đợi, chi tiết, thao tác, điều động, hiện trường, báo cáo, diễn tập
src/components/map/       MapLibre + PMTiles, hình học vùng bất định, biểu tượng đội
src/lib/api/              schema.d.ts (sinh từ OpenAPI), types.ts (viết tay cho các phản hồi dict), client, hooks
src/lib/address.ts        bỏ dấu, ghép địa chỉ đã gõ với gợi ý, định dạng khoảng cách/độ bất định
src/lib/travel-source.ts  đọc closures_snapshot của phương án thành nguồn thời gian di chuyển
src/components/address-combobox.tsx   ô địa chỉ có gợi ý (WAI-ARIA combobox), dùng chung cho cổng người dân và bàn trực
src/lib/events.tsx        luồng SSE: cập nhật bộ đệm truy vấn, tự nối lại với since=<seq cuối>
scripts/                  fetch-tiles.mjs, copy-maplibre-worker.mjs
e2e/                      kiểm thử khói Playwright
```

Phản hồi của nhiều endpoint là `dict[str, Any]` nên OpenAPI không mô tả; kiểu cho chúng viết tay ở
`src/lib/api/types.ts` theo `backend/src/cuunan/service/views.py` và `domain/`. Khi backend đổi, chạy
`pnpm gen:api` và cập nhật file này.

## Docker

```bash
docker build -t ban-truc-web --build-arg NEXT_PUBLIC_API_BASE=http://127.0.0.1:8000 web
docker run --rm -p 3000:3000 -v "$PWD/web/public/tiles:/app/public/tiles:ro" ban-truc-web
```

Ảnh nhiều tầng trên `node:24-slim`, pnpm qua corepack, chạy `node server.js` bằng người dùng `node` (không phải
root). `infra/docker-compose.yml` tham chiếu dịch vụ `web` (profile `web`, context `../web`).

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
- **Luồng SSE lần đầu nhận lại toàn bộ lịch sử** (`since=0`) vì `/health` chưa cho biết số thứ tự sự kiện mới nhất và
  backend chưa đọc `Last-Event-ID`. Web chỉ làm mới truy vấn và không báo động lại các cảnh báo cũ trong 1,5 giây đầu.
- **Đồng hồ hệ thống giữ ở giờ kịch bản sau khi phát lại xong**, nên thời gian chờ đứng yên cho tới khi khởi động lại
  backend. Phát lại lần nữa cộng dồn tin vào kho (chưa có lệnh xóa kho).
- **Chưa sửa từng lệnh điều động:** người chỉ huy chỉ chọn duyệt hay không từng lệnh; đổi đội cho một lệnh (F14 tiêu
  chí 3) cần backend hỗ trợ.
- **Chưa hiện tin gốc** (văn bản đã che PII) trong bảng bằng chứng (F12 tiêu chí 4): API chi tiết chưa trả trường này.
- **Hiện trường là mô phỏng:** chưa có thẻ nhiệm vụ riêng của đội (Plus Code, liên lạc chỉ cho đội được giao), chưa
  có nút “Đã tới”; dữ liệu lấy từ hàng đợi chung.
- **Chưa có công tắc chế độ** ONLINE/DEGRADED/OFFLINE trên giao diện (F19 GĐ0): chỉ hiển thị.
- **Tệp CAP chỉ tải về máy**, chưa có bước người chỉ huy duyệt trước khi xuất ra ngoài (F17 tiêu chí 3).
- Màn hình nhỏ hơn 1024 px xếp ba vùng của Bàn trực theo chiều dọc; Bàn trực được thiết kế cho laptop 1366 px trở lên.
- **Ứng viên vị trí chưa xem trước trên bản đồ.** Người trực đọc nhãn, khoảng cách và cảnh báo khác xã rồi xác nhận; muốn
  chỉnh điểm thì ghim tay sau đó.
- **Gợi ý ở cổng người dân chỉ có cấp xã** (danh bạ cục bộ). Tên thôn người dân gõ vẫn được gửi trong `address`; bàn trực
  dùng nó để tìm ứng viên cấp thôn khi Goong được bật.
