# Nghiên cứu (Research): F41 — Hệ thiết kế và tệp DESIGN.md

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mỗi mục trả lời một câu hỏi kỹ thuật mà spec để mở. Thứ chưa kiểm trên nguồn gốc mang nhãn `[S]`. Phiên bản và giấy phép gói
npm, PyPI đã đọc trên kho gói ngày 10/12/2026.

## R-01 Định dạng và nơi đặt tệp token gốc

**Câu hỏi**: một nguồn duy nhất cho màu của giao diện (biến CSS) và của bản đồ (hằng số trong mã bản đồ) đặt ở đâu, định dạng gì?

**Quyết định**: tệp `web/src/design/tokens.json` theo định dạng của nhóm cộng đồng W3C về Design Tokens (mỗi token có `$value`,
`$type`, `$description`; chủ đề sáng, tối là hai nhánh cùng tên token) `[S]` về số phiên bản chuẩn. Một script nhỏ của đội
`web/scripts/build-tokens.mjs` (thư viện chuẩn của Node, không phụ thuộc mới) sinh:

- `web/src/app/tokens.css`: biến CSS cho `:root` (sáng), `.dark` (tối) và `@media print`, kèm giá trị dự phòng sRGB cho mỗi màu
  OKLCH;
- `web/src/design/tokens.ts`: hằng số cho bản đồ (MapLibre nhận chuỗi màu sRGB), xuất theo chủ đề.

`globals.css` chỉ còn `@import "./tokens.css"` và ánh xạ `@theme inline` sang tên tiện ích.

**Lý do**: một tệp, hai đầu ra, kiểm được bằng so mã kiểm (đầu ra sinh lại phải trùng tệp đã commit). Định dạng chuẩn cộng đồng
cho phép GĐ2+ đổi sang Style Dictionary mà không viết lại token (R-12).

**Đã loại**: Style Dictionary ngay từ GĐ1 (Apache-2.0, bản 5.8.0; hợp cho nhiều nền tảng nhưng GĐ1 chỉ có hai đầu ra); để màu
bản đồ đọc biến CSS lúc chạy bằng `getComputedStyle` (chạy được nhưng phụ thuộc thứ tự nạp, khó kiểm trong kiểm thử máy chủ và
không dùng được khi bản đồ dựng trước khi CSS nạp xong).

## R-02 Bộ kiểm hình thức

**Câu hỏi**: bắt màu viết thẳng, khoảng cách ngoài thang, `title=`, chuyển động sai thuộc tính, token ưu tiên dùng sai chỗ bằng
cách nào?

**Quyết định**: script `web/scripts/check-design.mjs` quét `web/src/**/*.{ts,tsx,css}` bằng biểu thức chính quy và in `tệp:dòng`
cho từng vi phạm, mã thoát khác 0 khi có lỗi; chạy trong CI cạnh `pnpm lint`. Luật:

| Mã | Bắt gì | Ngoại lệ |
|---|---|---|
| D-COLOR | `#rgb`, `#rrggbb`, `rgb(`, `hsl(`, `oklch(` ngoài `tokens.json`, `tokens.css`, `tokens.ts` | Danh sách `design-allowlist.json`, mỗi dòng có lý do và được ghi trong `DESIGN.md` |
| D-SPACE | Tiện ích Tailwind dạng giá trị tùy ý cho khoảng cách (`p-[13px]`, `gap-[7px]`, `m*-[…]`) không thuộc 4, 8, 12, 16, 24, 32. Chỉ bắt giá trị tùy ý: bậc chuẩn của Tailwind, kể cả 0,5, 1,5, 2,5, được phép | Như trên |
| D-TITLE | Thuộc tính JSX `title=` trên phần tử HTML. Không bắt `<title>` con của `<svg>`: đó là cách đặt tên truy cập cho hình SVG, đúng thứ atlas cần | Prop `title` của thành phần tự viết không đi xuống DOM (kiểm bằng tên thành phần trong danh sách) |
| D-MOTION | `transition-all`, `transition: all`, chuyển động `width`, `height`, `margin`, `top`, `left`; thời lượng hoặc đường cong viết thẳng | Như trên |
| D-PRIO | Tiện ích dùng token `p1`, `p2`, `p3`, `review` ngoài các tệp hiển thị mức ưu tiên | Danh sách tệp được phép trong `design-allowlist.json` |

Kiểm thử của script: `web/scripts/check-design.test.mjs` chạy bằng `node --test` (có sẵn trong Node), mỗi luật một ca đỏ và một
ca xanh.

**Lý do**: luật đều là mẫu văn bản đơn giản; một script có kiểm thử dễ đọc hơn viết plugin ESLint; không thêm phụ thuộc.

**Đã loại**: plugin ESLint riêng (tốn công cấu hình, khó bắt mẫu trong chuỗi `className`); stylelint (chỉ thấy CSS, không thấy
`className` trong TSX).

## R-03 Kiểm tương phản, khác biệt màu và mù màu

**Câu hỏi**: kiểm tự động AC-F41-01, AC-F41-02, AC-F41-11, AC-F41-33 thế nào?

**Quyết định**: script `web/scripts/check-contrast.mjs` dùng **culori** (MIT, bản 4.0.2; đã kiểm tài liệu API có
`wcagContrast`, `differenceCiede2000`, `filterDeficiencyDeuter`, `filterDeficiencyProt`):

- **Cặp tương phản** khai báo trong `web/src/design/contrast-pairs.json` (token chữ, token nền, loại: chữ thường, chữ lớn, thành
  phần). Script tính trên **giá trị dự phòng sRGB** (giá trị trình duyệt cũ thấy) và trên OKLCH đã chuyển sang sRGB, lấy tỉ lệ
  thấp hơn.
- **Khác biệt màu**: mọi cặp (màu ưu tiên, màu cấp độ rủi ro), mọi cặp (P1, mức khác), mọi cặp hai cấp độ kề nhau; tính
  CIEDE2000 ở mắt thường và sau hai bộ lọc mù màu (mức độ 1,0); ngưỡng 15 `[Mục tiêu]`, riêng cặp P1–P2 là 10 `[Mục tiêu]` và phải
  kèm hình dạng và chữ riêng (AC-F41-10). Cặp nào trượt ngưỡng thì ghi một mục `H-NN` (người chốt, ngày), không tự đổi màu.
- In bảng kết quả dạng Markdown để chép vào `DESIGN.md` (cột tỉ lệ tương phản), và một kiểm thử so bảng trong `DESIGN.md` với
  kết quả sinh ra (AC-F41-08).

**Lý do**: culori là thư viện màu nhỏ, có sẵn ba phép cần dùng; không cần tự cài công thức mô phỏng mù màu.

**Đã loại**: chỉ dùng công cụ kiểm trợ năng chạy trên trang (axe-core) — vẫn dùng ở R-09 cho trang thật, nhưng nó không thấy
màu trên bản đồ (vẽ trong canvas) và không đo khác biệt màu giữa hai thang.

## R-04 Chủ đề, mặc định theo vùng và không chớp nền sáng

**Câu hỏi**: bàn trực mặc định tối, trang công khai theo hệ điều hành, lựa chọn được nhớ, và không có khung nền sáng nào trước
khung tối?

**Quyết định**:

- Chủ đề gắn bằng lớp `dark` trên `<html>`; Tailwind 4 khai báo `@custom-variant dark (&:where(.dark, .dark *));` để các tiện ích
  `dark:` sẵn có của thành phần shadcn chạy theo lớp, không theo hệ điều hành.
- Một **đoạn mã chặn nhỏ** đặt trong `<head>` của `web/src/app/layout.tsx` (chạy trước khi vẽ). Nhóm route `(public)` của Next.js
  không có trong URL lúc chạy, nên đoạn mã chỉ biết tiền tố URL: hằng `PUBLIC_PATH_PREFIXES` (tệp `web/src/design/public-paths.json`,
  hiện có `/gui-yeu-cau`) dùng chung cho đoạn mã chặn và cho kiểm thử. Nếu đường dẫn bắt đầu bằng một tiền tố công khai thì **luôn
  theo `prefers-color-scheme`** (mặc định sáng), bỏ qua mọi lựa chọn đã lưu; còn lại đọc `localStorage["theme.console"]` trong
  `try/catch`, không có thì `dark`. Gắn `suppressHydrationWarning` cho `<html>`. `theme-color` của trình duyệt đổi theo.
- **Hai khóa**: `theme.console` (lựa chọn ở bàn trực) và `theme.public` (chỗ giữ, GĐ1 không ghi và đoạn mã chặn không đọc vì trang
  công khai không có nút đổi chủ đề). Một khóa `theme` dùng chung sẽ áp lựa chọn của bàn trực sang trang người dân trên cùng máy
  (laptop demo mở cả `/` lẫn `/gui-yeu-cau`), trái ý ở Clarifications: "Trang công khai ... theo thiết lập sáng/tối của máy".
- **Kiểm thử đường dẫn công khai**: một ca node (`web/scripts/check-design.test.mjs`, ca "public path prefixes cover every (public)
  page") duyệt `src/app/(public)/**/page.tsx`, đổi mỗi trang thành đường dẫn URL và báo trang nào chưa có trong
  `PUBLIC_PATH_PREFIXES`. Đã cân nhắc tách hai root layout (không chớp, không cần danh sách) nhưng loại vì đổi cấu trúc `app/` của
  tính năng khác; có thể làm ở GĐ2+.
- Nút đổi chủ đề ở thanh trên ghi `localStorage["theme.console"]` và lớp; đổi màu nền, chữ trong 200 ms, chỉ chuyển động màu.

**Lý do**: lựa chọn nằm ở máy (không phải dữ liệu cá nhân); đoạn mã chặn là cách duy nhất không chớp khi trang được dựng tĩnh;
mặc định khác nhau theo nhóm đường dẫn là điều thư viện có sẵn không hỗ trợ gọn.

**Đã loại**: next-themes (MIT, bản 0.4.6; một mặc định chung cho cả trang, muốn khác theo nhóm đường dẫn phải ép chủ đề từng
trang); lưu lựa chọn trong cookie để máy chủ dựng đúng lớp (buộc mọi trang thành động, mất dựng tĩnh của trang công khai).

## R-05 Bản đồ theo chủ đề

**Câu hỏi**: đổi chủ đề mà bản đồ không tải lại dữ liệu sự vụ?

**Quyết định**: nền bản đồ dùng `@protomaps/basemaps` (BSD-3-Clause, bản 5.7.2; đã kiểm mã nguồn có năm bộ màu `LIGHT`, `DARK`,
`WHITE`, `GRAYSCALE`, `BLACK`). Các nguồn và lớp nghiệp vụ (`incidents`, `teams`, `flood`, `areas`, `graticule`) được `addSource`,
`addLayer` sau sự kiện `load` (`incident-map.tsx` của #47), không nằm trong style nền; gọi `setStyle` với style nền mới mà không
làm gì thêm sẽ gỡ chúng vì style mới không có chúng. Ảnh dấu nhóm, nhãn P1 và biểu tượng đội vẽ bằng canvas, màu nằm cứng trong
ảnh nên `setPaintProperty` không đổi được. Phương án cụ thể khi đổi chủ đề:

1. `map.setStyle(newBase, { diff: true, transformStyle })` với `newBase` dựng từ bộ `dark` hoặc `light`; `transformStyle: (prev,
   next) => …` giữ nguồn và lớp nghiệp vụ của `prev` (nối vào `next`), nên nguồn GeoJSON sự vụ không bị xóa và không tải lại.
2. Sau đó vẽ lại mọi ảnh canvas theo `TOKENS[theme]` bằng `map.updateImage`, và đặt màu các lớp nghiệp vụ (vùng ngập, vùng im
   lặng, sa bàn) từ `tokens.ts` bằng `setPaintProperty`.
3. `basemap.ts` hiện gọi cứng `namedFlavor("light")` và sprite `v4/light`: thêm tham số bộ màu (T046 chạm `basemap.ts` và
   `web/test/basemap.test.mjs`).

**Kết quả T003 (15/12/2026, máy cá nhân, OFFLINE)**: phép thử `spikes/r05-setstyle.spec.ts` chạy trong `web/` với máy
chủ giả (`web/e2e/mock-api/server.mjs`, dữ liệu tổng hợp, không mạng), 2 lượt; mỗi lượt đổi tối → sáng → tối và đo lại
sau `idle`. Số đo hai lượt trùng nhau:

| Số đo | Trước (nền tối) | Sang nền sáng | Về nền tối ban đầu |
|---|---|---|---|
| Nguồn nghiệp vụ | 9: `vn-sea`, `vn-provinces`, `communes`, `flood`, `areas`, `routes`, `teams`, `incidents`, `selected` | 9, y hệt | 9, y hệt |
| Lớp nghiệp vụ | 17 (các nguồn trên, gồm `inc-*`, `flood-*`, `teams`, `routes*`, …) | 17, y hệt | 17, y hệt |
| Feature của nguồn `incidents` | 2 (`serialize()` và `querySourceFeatures()`) | 2 | 2 |
| Khung nhìn | 109.2°E, 13.07°N, zoom 11, bearing 0 | y hệt | y hệt |
| Ảnh canvas | `team-ready`, `team-busy`, `p1-tag`, `cluster:2:5` | y hệt | y hệt |
| Yêu cầu API sự vụ/đội/ngập/SSE | — | 0 | 0 |
| Yêu cầu tệp `.pmtiles` | — | 0 | 0 |

`updateImage("team-ready", ImageData 30×30 màu khác)` không lỗi, `hasImage("team-ready")` vẫn đúng. Ảnh canvas thêm bằng
`addImage` sống qua `setStyle`, nên vẽ lại màu bằng `updateImage` được.

**R-05: đạt.** **Phương án chọn:** `setStyle(newBase, { diff: true, transformStyle })` giữ nguồn và lớp nghiệp vụ của
style cũ, rồi `updateImage` ảnh canvas theo `TOKENS[theme]` và `setPaintProperty` cho lớp nghiệp vụ. Nhánh dự phòng chỉ
`setPaintProperty` cho lớp nền không cần chạy. Ghi chú: phép thử dựng nền sáng bằng `namedFlavor("light")` trần (71 lớp
nền) còn nền Kairos hiện tại có 57 lớp; cơ chế giữ dữ liệu mới là điều được đo, T046 sẽ dựng cả hai bộ qua `basemap.ts`.

**Lý do**: bộ `dark` có sẵn, cùng nguồn ô ngoại tuyến của F12; chỉ đổi kiểu, không đổi dữ liệu.

## R-06 Phân biệt mức ưu tiên không chỉ bằng màu

**Câu hỏi**: ghim trên bản đồ, nhãn trong hàng đợi phân biệt P1 thế nào khi người xem mù màu, in đen trắng, hoặc bật tương phản
cưỡng bức?

**Quyết định**:

- **Ghim**: giữ cách vẽ ảnh bằng canvas của #47 (`web/src/components/map/geo.ts`, `web/src/components/map/incident-layers.ts`),
  không đổi sang biểu tượng SDF. Bốn hình khác nhau cho P1, "Chờ người duyệt", P2, P3, cho chấm đơn lẫn dấu nhóm; dấu nhóm lấy hình
  của mức cao nhất trong nhóm (F12 AC-F12-13). P1 là hình khác hình tròn nhất và có viền dày; không mức nào dùng hình vuông, vì hình
  vuông là hình của đội (`geo.ts`, `teamIcon`). Hình cụ thể do Tiến chốt (mục "Chưa chốt" của `DESIGN.md`); spec chỉ buộc bốn hình
  khác nhau. Cỡ ghim vẫn theo số người như hiện tại. Nhãn chữ "P1" giữ như #47: lớp `inc-p1-tag` vẽ ở mọi mức zoom, không có
  `minzoom`, áp cho cả chấm đơn lẫn dấu nhóm có P1; gom cụm giữ tới mức zoom tối đa. Ca P1 không bao giờ bị giấu (F12 AC-F12-13,
  AC-F12-22; `docs/tong-the/03-giao-dien.md` mục 1.5).
- **Nhãn mức trong hàng đợi**: luôn có chữ (đã có), thêm ký hiệu đầu dòng khác nhau theo mức.
- **Tương phản cưỡng bức**: `@media (forced-colors: active)` cho nhãn mức dùng màu hệ thống `Mark`/`CanvasText` và viền dày cho
  P1; bản đồ canvas không chịu tương phản cưỡng bức nên hình dạng ghim là cách phân biệt chính.

**Lý do**: hình dạng và chữ không phụ thuộc thị giác màu; cách vẽ canvas của #47 đã chạy và đã có kiểm thử (`web/test/map-clusters.test.mjs`,
`web/e2e/smoke.spec.ts`), và nhãn "P1" ở mọi mức zoom giữ ca P1 thấy được ở mức nhìn cả địa bàn, mức người trực dùng nhiều nhất.

**Đã loại**: chỉ tăng độ bão hòa của đỏ P1 (không giúp người mù màu đỏ–lục); đặt chữ trên mọi ghim (rối khi có hàng trăm ghim); nhãn "P1" chỉ từ mức zoom 13 (ở mức nhìn cả địa bàn ca P1 chỉ còn màu và hình).

## R-07 Bản in

**Câu hỏi**: in màn báo cáo, nhật ký ra nền trắng chữ mực dù đang ở chủ đề tối?

**Quyết định**: `@media print` trong `tokens.css` đặt lại mọi biến màu về giá trị in (nền trắng ngà gần trắng cho giấy, chữ mực
đậm), ẩn thanh trên, nút và bản đồ tương tác; màn báo cáo và nhật ký có khối `data-print-meta` hiện neo nhật ký (số thứ tự, mã băm
của bản ghi cuối chuỗi, thời điểm lấy neo) và, ở dòng riêng có nhãn, thời điểm in, chỉ khi in. Neo lấy từ dữ liệu báo cáo do F17
cấp lúc tạo báo cáo (AC-F17-16, FR-015), không tính lại lúc in, để bản in khớp báo cáo đã duyệt dù nhật ký có thêm bản ghi mới; F41
chỉ lo hình thức. Nhãn nguồn dùng kiểu viền khác nhau (đặc, viền liền, viền gạch) nên đọc được ở thang xám.

**Lý do**: in là thao tác của trình duyệt; đặt lại biến là cách không phải viết kiểu in cho từng thành phần.

## R-08 Thành phần dùng chung

**Câu hỏi**: dựng các thành phần trung thực, hộp xác nhận, bốn trạng thái trên nền nào?

**Quyết định**: trên shadcn (kiểu `radix-nova` đang dùng) và Radix (`radix-ui` đã có), đặt ở `web/src/components/design/`:

| Thành phần | Nền | Ghi chú |
|---|---|---|
| `PriorityMark`, `PriorityPin` (định nghĩa hình cho bản đồ) | tự viết | thay `PriorityBadge` hiện có, bỏ `title=` |
| `SourceLabel`, `ModeBadge`, `SimulatedLabel`, `TargetLabel` | tự viết | gom từ `marks.tsx`, `app-header.tsx` |
| `ConfirmAction` | `AlertDialog` của shadcn (thêm bằng CLI shadcn) | tiêu đề, nút chính dạng động từ cộng kết quả; tiêu điểm đầu ở nút hủy |
| `DataState` (đang tải, trống, lỗi, có dữ liệu) | `Skeleton` đã có | trễ 150–200 ms, giữ ≥ 300 ms, `aria-busy`, `role="status"` |
| `Hint` | `Tooltip` đã có | thay mọi `title=`; trễ 300 ms; mở bằng tiêu điểm bàn phím |
| `HouseholdStateMark`, `RiskLevelSwatch` | tự viết | biểu tượng lucide cộng chữ cộng màu |

**Lý do**: dùng lại thành phần đã có trong kho trước khi viết mới; mọi thành phần lấy màu từ token.

## R-09 Trang mẫu thành phần và kiểm hồi quy hình ảnh

**Quyết định**: trang `web/src/app/(console)/he-thiet-ke/page.tsx` chỉ dựng khi biến `CUUNAN_SHOW_DESIGN_GALLERY=1` (bật ở bản
phát triển và bản demo, tắt ở bản công khai). Kiểm thử `web/e2e/design-gallery.spec.ts` chụp trang ở 390, 768, 1440 điểm ảnh × hai
chủ đề bằng `toHaveScreenshot` của Playwright, và chạy axe-core trên trang bằng `@axe-core/playwright` (MPL-2.0, bản 4.14.1). Gói
này chỉ nằm trong devDependencies: `tools/check_licenses.py` quét `pnpm licenses list --prod` (dòng 10 của tệp), nên gói chạy
kiểm thử không bị chặn và không đóng gói vào sản phẩm; vẫn ghi vào phần "Phụ thuộc" của `docs/KHAI-BAO-SU-DUNG-AI.md`.

## R-10 Phông chữ

**Quyết định**: tối đa **hai họ phông đóng gói** (mục "Luật nền" của `DESIGN.md`): Be Vietnam Pro (OFL, đã có) cho chữ giao diện; họ thứ
hai (phông tiêu đề hoặc phông đơn cách) do Tiến chốt trong mục "Chưa chốt", phải đủ dấu tiếng Việt và có giấy phép OFL. Phông
đơn cách của hệ thống dùng làm dự phòng, không tải về. Mọi số trong bảng, đồng hồ, mã phiếu dùng `tabular-nums`.

## R-11 Dữ liệu atlas và Hoàng Sa, Trường Sa

**Câu hỏi**: dựng bản đồ 34 tỉnh có hai quần đảo từ nguồn nào, bằng công cụ gì, nhỏ cỡ nào?

**Quyết định**:

- **Ranh giới**: ranh giới hành chính cấp tỉnh của OCHA (bộ COD-AB Việt Nam, CC BY-IGO 3.0, nguồn OCHA ROAP và Cục Thống kê) cho
  63 tỉnh cũ và hai quần đảo `[S]` về việc bộ này có hình của Hoàng Sa, Trường Sa (Vai A kiểm trước khi gộp); gộp thành 34 đơn vị
  theo Nghị quyết 202/2025/QH15 bằng bảng mã của `thanglequoc/vietnamese-provinces-database` (MIT, đã là phụ thuộc dữ liệu của dự
  án theo `AGENTS.md`). Hoàng Sa gộp vào Đà Nẵng, Trường Sa gộp vào Khánh Hòa.
- **Phương án B, bộ `thanglequoc/vietnamese-provinces-database`** (MIT, đã được duyệt ở `AGENTS.md`, `DE-AN-SAN-PHAM.md` ghi bộ này
  có đa giác xã mới): nếu bộ có đa giác cấp tỉnh sau sáp nhập thì bỏ được bước gộp 63 → 34 và không phải thêm giấy phép CC BY-IGO.
  Chưa rõ bộ này có đa giác cấp tỉnh và có hình hai đặc khu Hoàng Sa, Trường Sa hay không `[S]`. **Chọn tạm A (OCHA)**, vì chỉ A
  đã biết có ranh giới tỉnh `[S]` về hai quần đảo; T001 (Vai A) kiểm B trước: nếu B có đủ 34 tỉnh và hai quần đảo thì chọn B
  (bớt một bước gộp, bớt một giấy phép), nếu không thì giữ A và dùng B chỉ làm bảng gộp. Kết quả ghi vào bảng "Câu hỏi chờ người
  khác trả lời" và `sources.toml`.
- **Công cụ**: script Python `data/tools/atlas/build_atlas.py` dùng shapely (BSD-3-Clause, bản 2.2.0, cần ≥ 2.1) và pyproj. Gộp
  bằng `shapely.coverage_union` và làm gọn bằng `shapely.coverage_simplify` để giữ ranh giới chung giữa các tỉnh: làm gọn từng
  tỉnh riêng sẽ để lại khe hở hoặc chồng nét ở ranh giới chung. Chiếu bằng pyproj. Mỗi vòng giữ tối thiểu 4 điểm để không mất đảo
  nhỏ; danh sách đảo ven bờ phải còn sau làm gọn nằm ở `data/tools/atlas/islands_checklist.json`. GEOS (LGPL-2.1) đóng kèm wheel
  của shapely, chỉ dùng lúc dựng atlas, không vào sản phẩm chạy (plan.md, bảng giấy phép).
- **Đầu ra**: `web/src/design/atlas/vn34.json` (đường vẽ đã chiếu cho từng đơn vị, khung nhìn, vị trí nhãn) và
  `web/src/design/atlas/SOURCES.md`; thành phần `Atlas` vẽ bằng SVG nhúng, mỗi tỉnh một hình bấm được. Dung lượng ≤ 400 KB sau nén
  `[Mục tiêu]`. Tên trong `vn34.json` chỉ dùng tên tiếng Việt: không chứa "Paracel", "Spratly", "South China Sea" (T067). Dưới atlas
  luôn có dòng "Sơ đồ minh họa, không phải bản đồ chính thức".
- **Cấp độ rủi ro theo tỉnh**: một tệp JSON tĩnh trong `web/` (`web/src/design/atlas/province-risk.json`), không có điểm đọc ở máy
  chủ. Quyết định 18/2021/QĐ-TTg phân cấp theo từng loại thiên tai, 5 cấp, không có cấp 0, nên mỗi dòng có `hazard` và `level` 1–5;
  tỉnh không có dòng hiện họa tiết "chưa có dữ liệu" (data-model.md mục 5). **Đã chọn** tệp tĩnh thay cho điểm đọc `reference` ở máy
  chủ vì atlas chỉ cần một tệp cho kịch bản mô phỏng, bớt được hợp đồng ở máy chủ và việc nhờ F26 thêm một điểm công khai (Tiến, chủ
  spec, 11/12).

**Lý do**: giống cách làm đã chạy ở Folio (Tiến thiết kế) nhưng viết lại trong kho này; SVG nhúng không cần nền bản đồ bên thứ
ba và chạy ngoại tuyến.

**Đã loại**: mapshaper (MPL-2.0, bản 0.8.21; chạy tốt nhưng thêm một chuỗi công cụ Node chỉ để dựng một lần); dùng lại tệp đã
dựng của Folio (không chép tài sản từ kho Folio, xem spec mục Clarifications).

## R-12 Gói token dùng chung và chủ đề ngoài trời (GĐ2+)

**Quyết định**: khi có ứng dụng thứ hai (F29, F33), chuyển script R-01 sang Style Dictionary (Apache-2.0) đọc cùng
`tokens.json`, xuất thêm định dạng cho nền tảng của ứng dụng đó; đóng thành gói `packages/design-tokens` có phiên bản trong không
gian làm việc pnpm. Chủ đề "ngoài trời" là nhánh thứ ba trong `tokens.json`, kiểm bằng R-03 với ngưỡng 7:1.

## Câu hỏi chờ người khác trả lời

| Câu hỏi | Ai trả lời | Ảnh hưởng |
|---|---|---|
| Hướng hình thức: màu nhấn, họ phông thứ hai, hình bốn ghim, họa tiết, cách vẽ mặt nước | Tiến, sau vòng khám phá (T004), hạn 17/12; quá hạn thì dùng bộ `dark` của Protomaps cộng màu nhấn hiện có, người duyệt F41 chốt tạm, Tiến chỉnh sau | Giá trị token; không đổi cấu trúc; chặn T026, T043, T064 |
| Vai A duyệt `@axe-core/playwright` (MPL-2.0, devDependencies, không sửa mã) theo ADR-0007, cùng lượt với `hypothesis` của F34. Phương án khi không được duyệt: bỏ ca "axe has no violations" khỏi `design-gallery.spec.ts` (gỡ ca, không dùng `test.skip` để báo cáo vẫn có 0 bỏ qua), ghi trong PR rằng trợ năng chỉ kiểm bằng bộ đo màu tự viết | Vai A | CC-09 của plan.md; T002, T049, T055 |
| Bộ COD-AB Việt Nam có hình Hoàng Sa, Trường Sa và câu ghi nguồn nguyên văn; bộ `thanglequoc` có đa giác cấp tỉnh và hai quần đảo không (phương án B của R-11); đường biên giới quốc gia, Hoàng Sa, Trường Sa thể hiện đúng Luật Đo đạc và bản đồ 2018 | Vai A | Chặn T071 nếu không; khi đó lấy hình hai quần đảo từ nguồn khác có giấy phép |
| Vị trí `DESIGN.md`: danh mục ghi "ở gốc `web/`", spec ghi "ở gốc kho" | Chủ F41 (Tiến) quyết sau, phần thiết kế | Đường dẫn trong plan.md, check-design-doc, T021 |
| Tên chủ đề tối: danh mục "sa bàn chỉ huy đêm lũ", spec "phòng trực đêm" | Chủ F41 (Tiến) quyết sau, phần thiết kế | Chữ trong `DESIGN.md`, `ThemeToggle`, spec |
| Chủ đề mặc định của bàn trực: cột GĐ1 của danh mục ghi "chủ đề sáng", spec và phần Mô tả của danh mục đặt nền tối | Chủ F41 (Tiến) quyết sau, phần thiết kế | AC-F41-18, FR-009, T044 |
| Chủ đề dùng cho buổi Chung kết 08/01/2027, sau khi chiếu thử bàn trực ở cả hai chủ đề trên máy chiếu ở buổi diễn tập 03–07/01 (mặc định tối làm khác mọi ảnh chụp, video demo và hồ sơ vòng loại #48; nền tối độ bão hòa thấp thường bạc màu trên máy chiếu hội trường); kết quả ghi vào runbook | Chủ F41 (Tiến) quyết sau, phần thiết kế | Chỉ chọn chủ đề đã có; không đổi cấu trúc |
| F08: cung cấp bảng tên đơn vị hành chính (để script lấy tên dài nhất cho tệp chuỗi mẫu, T063) | Chủ F08 | `long-strings.ts`, T059, T063 |
| F26: cách đưa bước xác thực lại của AC-F26-16 vào `ConfirmAction` (trong `onConfirm` hay thêm prop) | Chủ F26 | Contract `ConfirmAction`; T052, T053 |
| F35: xác nhận dải "DIỄN TẬP" và nguồn `drill` là phần `[GĐ2+]` của F41 | Chủ F35 | `StatusBand`, token `source-drill` |
| Thêm dòng "F41 — Hệ thiết kế" vào Phụ thuộc của F02, F12, F13, F14, F17, F19, F22, F26 (hiện chưa spec nào nhắc F41) | Chủ từng tính năng | Hai chiều phụ thuộc; chỗ chạm tệp T018, T028, T037, T047, T053 |
| F19: xác nhận `ModeBadge` chỉ nhận ba chế độ, cộng trạng thái kết nối tách riêng; hộp xác nhận cho đổi chế độ (POL-013) | Chủ F19 | Contract `ModeBadge`, AC-F41-23 |
| F17: xác nhận nội dung neo trên bản in (số thứ tự, đầu chuỗi, thời điểm lấy neo), và cho biết bản in của báo cáo chưa duyệt xuất có cần dòng "bản nháp" không; F02: thống nhất từ "đầu chuỗi"; F14: nhận câu chữ hậu quả của hộp xác nhận duyệt điều động | Chủ F17, F02, F14 (Minh) | `PrintMeta` (T047), T053 |
| F22: nhận tên trạng thái `khong_co`, `tu_choi`, `reason_vi` cho tệp cấp độ rủi ro theo tỉnh, hoặc nhận hợp đồng này về F22 | Chủ F22 | `contracts/province-risk-data.md` |
| F27: GĐ1 có thêm job Playwright vào CI không, hay kiểm thử e2e của F41 chạy tay trên laptop demo ở OFFLINE (báo cáo 0 bỏ qua đính kèm PR) | Chủ F27 (Hiếu Nguyễn) | Cổng tự động cho khoảng 20 AC; hiện chạy tay |
| Chỗ đặt kiểm thử đơn vị web: `web/test/` (chạy bởi `pnpm test`) hay `web/scripts/` (chạy bởi `node --test scripts/`), và bộ kiểm spec nhận đường dẫn nào trong ma trận | Minh | Cột Kiểm thử của ma trận; T022 |
| Ngưỡng khác biệt màu 15 có giữ không | Tiến | Độ chặt của SC-003. **Đã trả lời**: giữ 15, riêng cặp P1–P2 là 10 kèm hình dạng và chữ; T013 đo lại bằng culori, cặp trượt ghi mục `H-NN` (Tiến, chủ spec, 11/12) |
