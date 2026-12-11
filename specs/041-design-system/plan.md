# Kế hoạch triển khai (Implementation Plan): F41 — Hệ thiết kế và tệp DESIGN.md

**Nhánh**: `spec/F41-design-system` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/041-design-system/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/tong-the/03-giao-dien.md` (màn S01–S21, nguyên tắc chung); mục "Luật nền" của `DESIGN.md` (luật thiết kế của Tiến, chép vào kho ở T086); spec F22 (PR #20) cho thang điểm nguy cơ; spec F38 (PR #25) cho trạng thái hộ; spec F40 (PR #30) cho độ
sâu nước

**Đối chiếu mã**: commit `d2cbf13` ngày 11/12/2026 (gộp #47; cùng commit với mục "Hiện trạng" của spec). Số đếm cũ ở `3b461f6` nằm ở quickstart.md mục 2

## Tóm tắt (Summary)

F41 có bốn phần:

1. **Tệp token gốc và lệnh dựng** (`web/src/design/tokens.json`, `web/scripts/build-tokens.mjs`): một tệp sinh ra biến CSS cho
   chủ đề sáng, tối, bản in, tương phản cưỡng bức, và hằng màu cho bản đồ. Chủ đề sáng là bộ "sổ trực ban" đang có, chuyển nguyên
   giá trị; chủ đề tối và các thang mới chờ Tiến chốt ở vòng khám phá (T004).
2. **Ba bộ kiểm chạy trong CI** (`web/scripts/check-design.mjs`, `check-contrast.mjs`, `check-design-doc.mjs`): bắt màu, khoảng
   cách, cỡ chữ, bo góc viết thẳng, `title=`, chuyển động sai, màu mức ưu tiên dùng sai chỗ; đo tương phản, khác biệt màu ở hai
   mô phỏng mù màu; giữ `DESIGN.md` khớp tệp token. Luật bật dần trong CI theo tiến độ chuyển mã cũ.
3. **Thành phần dùng chung** (`web/src/components/design/`): nhãn nguồn, chế độ, mô phỏng, mục tiêu; nhãn và ghim mức ưu tiên
   có hình dạng riêng; hộp xác nhận; bốn trạng thái dữ liệu; gợi ý thay hộp mặc định của trình duyệt; nút đổi chủ đề; trang mẫu.
4. **Atlas cả nước** (`data/tools/atlas/`, `web/src/app/(console)/ca-nuoc/`): script dựng một lần từ dữ liệu ranh giới có giấy
   phép ra tệp đường SVG 34 tỉnh có Hoàng Sa, Trường Sa; một tệp JSON tĩnh trong `web/` giữ cấp độ rủi ro mô phỏng theo tỉnh (loại thiên tai theo Quyết định 18/2021, cấp 1–5), không có điểm đọc ở máy chủ.

Đối chiếu mã cho thấy việc lớn nhất không phải thêm mới mà là **chuyển mã cũ**: 111 cỡ chữ tùy ý, 26 lớp màu bảng màu mặc định,
màu bản đồ viết riêng, và 28 dòng dùng màu P1 hay "chờ duyệt" cho lỗi, cảnh báo, nút khẩn cấp (trái với luật ghi ngay trong
`globals.css`). Vì thế thứ tự là: nền tảng → chuyển về một nguồn → màu mang nghĩa và trợ năng → chủ đề tối → thành phần → atlas.
Tổng: 86 việc (T051 đã có từ #47; T068 và T072 đã bỏ vì atlas đọc tệp tĩnh), GĐ1 77 việc còn mở khoảng 130,25 giờ, GĐ2+ 6 việc khoảng 9,5 giờ. Đường cắt GĐ1 (tasks.md, mục "Đường cắt GĐ1"):
tầng 1 bắt buộc 74,75 giờ, tầng 2 nếu còn giờ 39,5 giờ, tầng 3 atlas 16 giờ dời GĐ2+, chờ D10. Cỡ thực tế của F41 là L (danh mục ghi M, spec mục "Đề nghị người tích hợp sửa danh mục"). Không bước nào dùng mô hình ngôn ngữ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: TypeScript với Next.js 16.5 và React 19.3, Tailwind CSS 4.3 (`web/`); Node có sẵn cho
script dựng và bộ kiểm; Python 3.12 cho script dựng atlas (`data/tools/atlas/`) và kiểm thử của nó (`backend/tests/`)

**Phụ thuộc chính (Primary Dependencies)**: đã có: shadcn (kiểu `radix-nova`), radix-ui, lucide-react, MapLibre GL `^6.21.0`,
`@protomaps/basemaps` `^5.7.2` (có bộ màu `light`, `dark`), `@fontsource/be-vietnam-pro`, Playwright `^1.65.2`, FastAPI, Pydantic
v2. Mới (devDependencies của `web/`): culori 4.0.2 cho tương phản, CIEDE2000 và mô phỏng mù màu; `@axe-core/playwright` 4.14.1 (chờ Vai A duyệt)
cho quét trợ năng trang mẫu. Mới (nhóm tùy chọn `atlas-build` của `backend/`, không cài lúc chạy): shapely 2.2, pyproj

**Lưu trữ (Storage)**: tệp trong kho: `tokens.json` và hai tệp sinh (`tokens.css`, `tokens.ts`), `DESIGN.md` ở gốc kho,
`contrast-pairs.json`, `design-allowlist.json`, `public-paths.json`, `vn34.json`, `SOURCES.md` và `province-risk.json` của atlas. Lựa chọn chủ đề ở `localStorage` của trình duyệt. Không có bảng CSDL mới

**Kiểm thử (Testing)**: `node --test` cho `web/scripts/build-tokens.test.mjs`, `check-design.test.mjs`, `check-contrast.test.mjs`,
`check-design-doc.test.mjs` (đều mới); Playwright `web/e2e/design-priority.spec.ts`, `design-a11y.spec.ts`,
`design-theme.spec.ts`, `design-print.spec.ts`, `design-honesty.spec.ts`, `design-gallery.spec.ts`, `design-offline.spec.ts`,
`atlas.spec.ts` (đều mới; cách chạy và bằng chứng ở đoạn dưới); pytest `backend/tests/test_atlas_build.py` (mới); hồi quy
`web/e2e/smoke.spec.ts`. Không cần ca promptfoo vì F41 không dùng LLM.

Kiểm thử đầu–cuối của F41 chạy tay trên laptop demo ở OFFLINE; bằng chứng là báo cáo Playwright có 0 bỏ qua, đính kèm PR. Lý do: job
`web` của CI (#47) chỉ chạy `pnpm lint`, `typecheck`, `test` và `build`, không có Playwright, và `web/e2e/smoke.spec.ts` còn
`test.skip(!backendUp, …)`, nên một lần "bỏ qua" dễ bị đọc thành "xanh"; vì vậy DoD của mọi việc e2e ghi "0 bỏ qua". Việc nhờ chủ F27
(Hiếu Nguyễn): thêm job e2e vào CI ở GĐ1 (research.md, "Câu hỏi chờ người khác trả lời"). Ảnh chuẩn của `toHaveScreenshot` gắn với hệ
điều hành nên chụp trong container Linux, không chụp trên Windows. Kiểm thử đơn vị của script nằm ở `web/scripts/*.test.mjs` và chạy
bằng `node --test scripts/` (T022), không nằm trong `pnpm test` (chạy `web/test/*.test.mjs` của #47); chỗ đặt thống nhất cho kiểm
thử đơn vị web là việc nhờ Minh (cùng chỗ đó, vì bộ kiểm spec chỉ nhận đường dẫn `backend/tests/`, `web/e2e/` trong ma trận)

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows, Linux; Chrome, Edge); VPS bản công khai (Linux, Docker
Compose); điện thoại người dân cho trang công khai (320–430 điểm ảnh)

**Loại dự án (Project Type)**: ứng dụng web: thư mục `web/src/design/` và `web/src/components/design/` (mới) + script trong
`web/scripts/` + script dựng atlas `data/tools/atlas/` (không đổi mã `backend/`)

**Mục tiêu hiệu năng (Performance Goals)**: đổi chủ đề: màu DOM ≤ 200 ms, bản đồ `idle` ≤ 1 s trên laptop demo [Mục tiêu]; 0 khung nền sáng trước khung tối đầu tiên [Mục tiêu]; tệp atlas ≤ 400 KB sau nén [Mục tiêu]; bộ kiểm hình thức chạy xong toàn `web/src/` trong ≤ 5 giây trên CI [Mục tiêu]

**Ràng buộc (Constraints)**: không phông, biểu tượng hay token nào tải từ Internet (AG7); nhãn trung thực là thành phần dùng
chung (AG7, AG8); hộp xác nhận nêu hậu quả và người chịu trách nhiệm (AG3); lựa chọn hình thức chưa chốt không vào token (spec
mục Clarifications); không đổi hợp đồng nghiệp vụ của tính năng khác; luật trong `DESIGN.md` thắng khi mâu thuẫn với thư viện
thành phần; giấy phép dữ liệu atlas được Vai A xác nhận trước khi dựng (T001 trước T071)

**Quy mô/Phạm vi (Scale/Scope)**: khoảng 60 tệp trong `web/src/` cần quét; 9 màn nội bộ và công khai hiện có cộng sa bàn (F40),
hàng rà soát (F38), atlas; 34 tỉnh và 2 quần đảo

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `web/src/app/globals.css:69-122` | Token chủ đề sáng "sổ trực ban" | Chuyển nguyên giá trị vào `tokens.json` (T009); chưa có chủ đề tối (T043) |
| `web/src/app/globals.css:5-8` | Luật "màu đỏ, cam, hổ phách, xám đá dành riêng cho mức ưu tiên" | Bị phá ở 28 dòng; bộ kiểm D-PRIO và token trạng thái (T025, T029) |
| `web/src/components/map/geo.ts:9-20` | Hằng màu bản đồ viết riêng, chú thích "khớp token" | Sinh từ tệp gốc (T018) |
| `web/src/components/map/incident-layers.ts:91-117` | Lớp ghim hình tròn chỉ khác màu và cỡ (#47) | Bốn hình theo mức (T028) |
| `web/src/components/map/incident-layers.ts:152-166` | Lớp `inc-p1-tag`: nhãn "P1" ở mọi mức zoom (#47) | Giữ nguyên, không đặt `minzoom` (T028) |
| `web/src/components/console/marks.tsx:13-60` | `PriorityBadge`, `SourceLabel` có `title=` | `PriorityMark`, `SourceLabel` dùng chung, bỏ `title=` (T027, T050) |
| `web/src/components/app-header.tsx:116-150` | Nhãn chế độ, màu viết thẳng, P1 cho trạng thái mất kết nối | `ModeBadge` dùng token `mode-*`, `danger` (T050) |
| `web/src/app/layout.tsx:16-19` | `themeColor` viết thẳng, `colorScheme: "light"` cố định | Theo chủ đề, đoạn mã chặn (T044) |
| `web/src/app/(public)/layout.tsx:13` | Nút "Gọi 112" dùng màu P1 | Token `emergency` (T029) |
| `web/src/components/ui/badge.tsx:7`, `button.tsx:7`, `tabs.tsx:65` | `transition-all` của shadcn | Danh sách thuộc tính cụ thể (T062) |
| `web/src/components/console/replay-view.tsx:83` | Động chiều rộng thanh tiến độ | Tỉ lệ ngang (T062) |
| `web/src/components/ui/tooltip.tsx` | Gợi ý của Radix, đã dùng ở thanh trên | Nền của `Hint` (T035) |
| `web/src/components/ui/alert-dialog.tsx` | Hộp thoại cảnh báo của shadcn (#47) | Đã có, không thêm lại (T051 xong) |
| `web/src/components/console/confirm-dialog.tsx:37` | `ConfirmDialog`: tiêu điểm đầu ở "Quay lại", bấm ra ngoài không đóng; dùng ở `replay-view.tsx:226`, `field-view.tsx:165` (#47) | Chuyển thành `design/confirm-action.tsx`, giữ API cũ (T052) |
| `web/src/components/map/map-legend.tsx:52` | `MapLegend` (#47) | Mở rộng thêm thang cấp độ và trạng thái hộ (T030) |
| `web/src/components/map/basemap.ts:21` | Nền bản đồ, cố định bộ màu sáng (#47) | Nhận tham số bộ màu, cập nhật `web/test/basemap.test.mjs` (T046) |
| `web/src/lib/test-hook.ts` | `E2E_MAP_KEY`, móc kiểm thử bản đồ (#49, chưa gộp vào `feat/khung-du-an`) | Dùng lại cho `design-priority.spec.ts` (T024) |
| `web/e2e/smoke.spec.ts:21-36` | Cách chặn và ghi yêu cầu ra ngoài máy | Dùng lại cho `design-offline.spec.ts` (T057) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| culori | 4.0.2 | MIT | Tương phản WCAG, CIEDE2000, mô phỏng mù màu trong bộ đo màu (devDependencies) | Chưa — T082 |
| @axe-core/playwright | 4.14.1 | MPL-2.0 | Quét trợ năng trang mẫu trong kiểm thử (devDependencies, không sửa mã; bộ kiểm giấy phép quét `--prod` nên không đóng gói). ADR-0007 xếp MPL-2.0 vào nhóm cần duyệt riêng: chờ Vai A duyệt trong pull request, cùng lượt với `hypothesis` của F34 | Chưa — T082 |
| shapely | 2.2.0 | BSD-3-Clause | Gộp, làm gọn hình trong script dựng atlas (nhóm `atlas-build`) | Chưa — T082 |
| pyproj | ghim khi thêm (T070) | MIT | Phép chiếu trong script dựng atlas (nhóm `atlas-build`) | Chưa — T082 |
| GEOS | đóng kèm wheel của shapely | LGPL-2.1 | Thư viện hình học mà shapely gọi; chỉ dùng lúc dựng atlas (nhóm `atlas-build`), không vào sản phẩm chạy | Chưa — T082 |

Không thêm phụ thuộc lúc chạy cho `web/` hay `backend/`. Hộp thoại cảnh báo của shadcn đã có từ #47 (`web/src/components/ui/alert-dialog.tsx`, dựng trên
`radix-ui` đã có), không thêm lại. Style Dictionary (Apache-2.0) chỉ thêm ở GĐ2+ (T078). Dữ liệu ranh giới không phải gói; giấy phép do Vai A xác
nhận ở T001.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F41 không thêm hành động có hậu quả; hộp xác nhận dùng chung buộc nêu hậu quả và người chịu trách nhiệm trước các hành động sẵn có của F13, F14, F17 (`web/e2e/design-gallery.spec.ts` ca "confirm action", T049; `web/e2e/design-honesty.spec.ts` ca "consequential actions confirm", T048) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | tệp cấp độ rủi ro theo tỉnh có kiểm cấu trúc, bộ nạp từ chối cả tệp khi một dòng sai (`backend/tests/test_atlas_build.py::test_province_risk_file_valid`, T067; `web/e2e/atlas.spec.ts` ca "invalid risk file rejected whole", T069); tệp token có kiểm cấu trúc trong lệnh dựng (`web/scripts/build-tokens.test.mjs` ca "fails on missing theme value", T005) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F41 không chạm trạng thái sự vụ, chỉ quy định cách hiển thị (spec mục Trạng thái nghiệp vụ chạm tới); không có mã gọi `transition()` trong `web/src/components/design/` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F41 không dùng LLM và không đổi giá trị ưu tiên; chỉ thêm hình dạng và chữ cho mức do F11 quyết (`web/e2e/design-priority.spec.ts` ca "priority readable in grayscale", T024) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Không có tác dụng phụ ra ngoài; không có điểm đọc ở máy chủ, atlas chỉ đọc tệp tĩnh (`web/e2e/atlas.spec.ts` ca "risk levels with numbers", T069) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | F41 không sinh quyết định nghiệp vụ; bản in hiện neo nhật ký do F17 cấp (bản ghi cuối chuỗi theo F02) mà không ghi thêm bản ghi (`web/e2e/design-print.spec.ts` ca "print is light with log anchor", T042) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Mọi màn mở được khi chặn mạng (`web/e2e/design-offline.spec.ts` ca "no external requests on any route", T057); nhãn nguồn, chế độ, mô phỏng, mục tiêu là thành phần dùng chung có mặt ở mọi đường dẫn (`web/e2e/design-honesty.spec.ts` ca "offline labels on every route", T048); mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | F41 không xử lý dữ liệu cá nhân; lựa chọn chủ đề nằm ở máy người dùng; trang mẫu không chứa dữ liệu thật (spec mục Dữ liệu cá nhân; `web/e2e/design-gallery.spec.ts` ca "gallery hidden without flag", T049) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | ĐẠT khi Vai A duyệt `@axe-core/playwright` (MPL-2.0, devDependencies, không sửa mã) theo ADR-0007, cùng lượt với `hypothesis`; chưa duyệt thì chỉ bỏ ca "axe has no violations" (research.md, "Câu hỏi chờ người khác trả lời"). Năm thành phần ở bảng trên: MIT, MPL-2.0 (chỉ kiểm thử), BSD-3-Clause, MIT, LGPL-2.1 (GEOS, kèm wheel shapely, chỉ lúc dựng atlas); `tools/check_licenses.py` trong CI; script dựng atlas từ chối giấy phép dữ liệu ngoài danh sách (`backend/tests/test_atlas_build.py::test_refuses_unlisted_licence`, T066) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Token, thành phần và atlas do đội viết; không chép mã hay tài sản từ kho Folio (spec mục Clarifications); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T082) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/041-design-system/tasks.md` phủ 33/33 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Chuỗi dài nhất tiếng Việt có dấu kiểm ở ba khung rộng (`web/e2e/design-gallery.spec.ts` ca "long vietnamese strings", T059); hai họ phông đều đủ dấu (`web/e2e/design-offline.spec.ts` ca "font families at most two", T057); câu chữ thành phần do Vai A duyệt (T056) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: chủ đề sáng chuyển nguyên giá trị đang có
nên chuyển mã không đổi hình thức (T011 so ảnh chụp); luật kiểm bật dần trong CI theo từng story nên không có lúc CI đỏ kéo dài;
cấp độ rủi ro theo tỉnh là tệp mô phỏng riêng, không pha với điểm nguy cơ 0–1 của F22 (data-model.md mục 5).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/041-design-system/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-12, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: giá trị liệt kê, danh mục token, tệp kiểm, tệp cấp độ rủi ro theo tỉnh, tệp atlas
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE và bảng kết quả đo
├── contracts/
│   ├── design-tokens.md        # tệp token, lệnh dựng, gói GĐ2+
│   ├── design-checks.md        # ba bộ kiểm: luật, đầu ra, mã thoát
│   ├── shared-components.md    # props và hành vi thành phần dùng chung, trang mẫu
│   └── province-risk-data.md   # tệp dữ liệu cấp độ rủi ro theo tỉnh cho atlas
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
DESIGN.md                                       # (mới) nguồn mô tả duy nhất của hình thức
web/src/design/tokens.json                      # (mới) tệp token gốc
web/src/design/tokens.ts                        # (mới, sinh) hằng màu cho bản đồ
web/src/design/contrast-pairs.json              # (mới) cặp tương phản
web/src/design/design-allowlist.json            # (mới) ngoại lệ có lý do
web/src/design/public-paths.json                # (mới) PUBLIC_PATH_PREFIXES: tiền tố URL của trang công khai
web/src/design/fixtures/long-strings.ts         # (mới) chuỗi tiếng Việt dài nhất
web/src/design/atlas/vn34.json, SOURCES.md      # (mới, sinh) atlas đã dựng
web/src/design/atlas/province-risk.json         # (mới) cấp độ rủi ro mô phỏng theo tỉnh, tệp tĩnh
web/src/app/tokens.css                          # (mới, sinh) biến CSS theo chủ đề
web/src/app/globals.css                         # nhập tokens.css, ánh xạ tiện ích, biến thể dark
web/src/app/layout.tsx                          # đoạn mã chặn chủ đề, theme-color
web/src/app/(console)/he-thiet-ke/page.tsx      # (mới) trang mẫu thành phần
web/src/app/(console)/ca-nuoc/page.tsx          # (mới) màn atlas S21
web/src/components/design/                      # (mới) priority-mark, priority-pin, labels, confirm-action (chuyển từ console/confirm-dialog.tsx), data-state, hint,
                                                #       household-state-mark, risk-level-swatch, theme-toggle, print-meta; map-legend mở rộng ở map/map-legend.tsx
web/src/components/atlas/                       # (mới) bản đồ SVG, danh sách tỉnh, bộ nạp province-risk.ts
web/scripts/build-tokens.mjs, check-design.mjs, check-contrast.mjs, check-design-doc.mjs   # (mới) và tệp .test.mjs
web/e2e/design-*.spec.ts, atlas.spec.ts         # (mới) kiểm thử đầu–cuối
data/tools/atlas/build_atlas.py, sources.toml, islands_checklist.json   # (mới)
.github/workflows/ci.yml                        # bước design:check
packages/design-tokens/                         # (mới, GĐ2+) gói token có phiên bản
```

**Quyết định cấu trúc**: token và bộ kiểm nằm trong `web/` vì GĐ1 chỉ có một ứng dụng giao diện; gói dùng chung để GĐ2+ khi có
ứng dụng thứ hai (R-12). `DESIGN.md` ở gốc kho để mọi người và trợ lý AI tìm thấy ngay (danh mục ghi "ở gốc `web/`": vị trí chờ Chủ F41 (Tiến) quyết sau, phần thiết kế). Bộ kiểm viết bằng Node có sẵn, không thêm
plugin ESLint (R-02). Script dựng atlas đặt cạnh các script dữ liệu khác trong `data/tools/` và chỉ chạy một lần; kết quả dựng
được commit vì nhỏ (≤ 400 KB) và cần cho chế độ ngoại tuyến. Các chỗ chạm tệp của tính năng khác (hộp xác nhận ở màn của F13,
F14, F17; bản in ở màn của F02) là điểm nối nhỏ có việc riêng và ghi người phối hợp.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Một tệp token định dạng cộng đồng Design Tokens, script riêng sinh CSS và hằng bản đồ.
- R-02 Bộ kiểm mã bằng biểu thức chính quy, bảy luật, danh sách ngoại lệ có lý do.
- R-03 Bộ đo màu dùng culori: tương phản trên dự phòng, CIEDE2000, hai mô phỏng mù màu.
- R-04 Chủ đề bằng lớp `dark`, đoạn mã chặn trong `<head>`, hai khóa `theme.console`, `theme.public`, trang công khai theo tiền tố `PUBLIC_PATH_PREFIXES` và luôn theo hệ điều hành; loại next-themes.
- R-05 Bản đồ đổi nền tối/sáng bằng `setStyle` với `diff` và `transformStyle` giữ lớp nghiệp vụ, `updateImage` cho ảnh canvas; không tải lại sự vụ; phép thử T003.
- R-06 Bốn hình ghim vẽ bằng canvas như #47, nhãn "P1" ở mọi mức zoom, ký hiệu và chữ trong hàng đợi, kiểu cho tương phản cưỡng bức.
- R-07 Bản in đặt lại biến màu, hiện neo nhật ký do F17 cấp lúc tạo báo cáo và thời điểm in ở dòng riêng.
- R-08 Thành phần dùng chung trên shadcn và Radix đã có.
- R-09 Trang mẫu có cờ bật, ảnh chuẩn ba khung, axe-core trong kiểm thử.
- R-10 Tối đa hai họ phông đóng gói, chữ số đều.
- R-11 Atlas từ ranh giới OCHA (phương án B: bộ `thanglequoc` nếu có đa giác tỉnh) gộp 34 đơn vị bằng `shapely.coverage_union`, làm gọn bằng `coverage_simplify`; đầu ra SVG nhúng; cấp độ rủi ro theo tỉnh là tệp JSON tĩnh.
- R-12 Gói token Style Dictionary và chủ đề ngoài trời ở GĐ2+.
- Ba câu hỏi chờ trả lời (hướng hình thức, giấy phép và độ đủ của dữ liệu ranh giới, ngưỡng khác biệt màu, đã trả lời 11/12: 15, riêng cặp P1–P2 là 10), mỗi câu có việc trả lời.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: bảy giá trị liệt kê F41 gán hình thức; cấu trúc tệp token và danh mục khoảng 20 nhóm token; tệp cặp tương
  phản, tệp ngoại lệ, phép đo khác biệt màu; khóa lựa chọn chủ đề; tệp cấp độ rủi ro theo tỉnh; tệp nguồn, danh sách đảo và
  tệp atlas đã dựng.
- **contracts/**: `design-tokens.md` (lệnh, quy tắc dựng, gói GĐ2+), `design-checks.md` (bảy luật, phép đo, đồng bộ tài liệu),
  `shared-components.md` (props, hành vi, trang mẫu), `province-risk-data.md` (tệp dữ liệu, ba trạng thái của bộ nạp).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử của F41 ở OFFLINE, chạy ba bộ kiểm, dựng atlas, thử tay chủ đề và
  bản in, bảng kết quả đo.
