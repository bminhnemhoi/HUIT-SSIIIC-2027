---
description: "Danh sách việc của F41 — Hệ thiết kế và tệp DESIGN.md"
---

# Tasks: F41 — Hệ thiết kế và tệp DESIGN.md

**Đầu vào (Input)**: `specs/041-design-system/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Tiến chủ trì hướng hình thức (T004). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F41 ở commit d2cbf13; việc nào đã có từ #47 hoặc #49 ghi `[x]` kèm bằng chứng.

**Đối chiếu mã**: commit `d2cbf13` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.
- Bộ kiểm hình thức vào CI theo từng luật: luật nào đã sạch trên mã thì mới bật trong CI (T022, T031, T039, T065), để CI không
  đỏ trong lúc chuyển dần mã cũ.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: giấy phép dữ liệu atlas, phụ thuộc, một phép thử kỹ thuật và hướng hình thức phải có trước khi chốt giá trị token.

- [ ] T001 [GĐ1] [Vai A] [~1h] Đọc nguyên văn giấy phép bộ ranh giới hành chính COD-AB Việt Nam của OCHA, chép câu ghi nguồn bắt buộc, kiểm bộ có hình quần đảo Hoàng Sa và Trường Sa; nếu không có, chọn nguồn thay thế có giấy phép cho phép dùng lại — data/tools/atlas/sources.toml — DoD: mục "Câu hỏi chờ người khác trả lời" của research.md có câu trả lời, người chốt và ngày; `attribution` không còn chỗ trống; Vai A đã kiểm bộ `thanglequoc/vietnamese-provinces-database` (phương án B của R-11) và ghi chọn A hay B; Vai A đã kiểm đường biên giới quốc gia, Hoàng Sa và Trường Sa theo quy định về bản đồ (Luật Đo đạc và bản đồ 2018), không chỉ giấy phép dữ liệu
- [ ] T002 [GĐ1] [Vai D] [~0.5h] Thêm devDependencies culori và @axe-core/playwright (gói này chỉ thêm sau khi Vai A duyệt theo ADR-0007, cùng lượt với `hypothesis`; chưa duyệt thì chỉ thêm culori); thêm lệnh `tokens`, `design:check` vào package.json; `dev`, `build` gọi `tokens` trước — web/package.json — DoD: `pnpm install --frozen-lockfile` xanh sau khi cập nhật khóa; `pnpm licenses list --prod --json | python ../tools/check_licenses.py node` xanh
- [x] T003 [GĐ1] [Vai D] [~2h] Phép thử R-05: đổi nền bản đồ giữa bộ màu tối và sáng bằng `setStyle(newBase, { diff: true, transformStyle })` (giữ nguồn và lớp nghiệp vụ của style cũ) khi đang có nguồn sự vụ, đếm yêu cầu tải lại dữ liệu, kiểm khung nhìn và lớp nghiệp vụ còn nguyên, và `updateImage` đổi được màu ảnh canvas — specs/041-design-system/research.md — DoD: R-05 ghi "đạt" hoặc "không đạt" và phương án chọn (`setStyle` có `diff` và `transformStyle` giữ nguồn, lớp nghiệp vụ rồi `updateImage` ảnh canvas, hoặc chỉ `setPaintProperty`) — bằng chứng: specs/041-design-system/spikes/r05-setstyle.spec.ts, 2 lượt ngày 15/12/2026 (máy chủ giả, OFFLINE); kết quả ở research.md R-05: R-05 đạt, chọn `setStyle` diff + `transformStyle` rồi `updateImage`
- [ ] T004 [GĐ1] [Vai D] [~4h] Tiến chủ trì vòng khám phá 2–3 hướng hình thức dựng trên màn bàn trực thật ở nhánh nháp (màu nhấn, chủ đề tối, họ phông thứ hai, bốn hình ghim, họa tiết vùng im lặng, cách vẽ mặt nước); chụp 390, 768, 1440 điểm ảnh; Tiến chốt. Hạn 17/12; quá hạn thì dùng bộ `dark` của Protomaps cộng màu nhấn hiện có, người duyệt F41 chốt tạm, Tiến chỉnh sau — DESIGN.md — DoD: mục "Hướng đã chốt" có các mục `H-NN` kèm người chốt và ngày; mọi lựa chọn chưa chốt nằm ở "Chưa chốt" kèm người quyết
- [x] T086 [GĐ1] [Vai D] [~0.5h] Chép các luật thiết kế của Tiến đang dùng (tối đa hai họ phông, cấm hộp gợi ý mặc định của trình duyệt, luật chuyển động, …) vào mục "Luật nền" của `DESIGN.md`, mỗi luật một dòng kèm ngày; việc của chủ F41 (Tiến): người khác và trợ lý AI không tự viết nội dung luật; làm trước T006 vì bộ kiểm dựa vào các luật này — DESIGN.md — DoD: mục "Luật nền" có mỗi luật một dòng kèm ngày, người chốt là Tiến; spec, plan và research dẫn mục này thay cho tên kỹ năng ngoài kho — Cập nhật 24/12 (Claude, Minh chưa rà): mục "Luật nền" có chín luật, người chốt là Tiến, một ngày 19/12/2026 cho cả danh sách — bằng chứng: DESIGN.md mục Luật nền

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: tệp token gốc, lệnh dựng và ba bộ kiểm dùng chung cho mọi story.

- [x] T005 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử lệnh dựng token (đỏ): tệp token tổng hợp nhỏ sinh ra `tokens.css` có dự phòng sRGB trước OKLCH và `tokens.ts` chỉ gồm token bản đồ; dựng hai lần cho cùng nội dung; token thiếu giá trị ở một chủ đề khai báo trong `$themes` hay có `decision` trỏ tới mục "Chưa chốt" làm lệnh dừng — web/scripts/build-tokens.test.mjs — DoD: ca "generates css and ts", "build is deterministic", "fails on missing theme value" đỏ — bằng chứng: web/scripts/build-tokens.test.mjs::"generates css and ts", web/scripts/build-tokens.test.mjs::"build is deterministic", web/scripts/build-tokens.test.mjs::"fails on missing theme value"; commit a528db7, PR #110, chưa gộp; đỏ ở f33c8b1 vì chưa có script
- [x] T006 [P] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử bộ kiểm mã (đỏ): mỗi luật D-COLOR, D-SPACE, D-TYPE, D-RADIUS, D-TITLE, D-MOTION, D-PRIO có một đoạn mã vi phạm và một đoạn hợp lệ; dòng ngoại lệ thiếu lý do làm mã thoát 2; mỗi vi phạm in tệp, dòng, cột — web/scripts/check-design.test.mjs — DoD: ca theo từng luật và ca "allowlist entry needs a reason" đỏ — bằng chứng: web/scripts/check-design.test.mjs::"D-COLOR flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-SPACE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-TYPE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-RADIUS flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-TITLE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-MOTION flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-PRIO flags violation and accepts valid code", web/scripts/check-design.test.mjs::"allowlist entry needs a reason"; commit a528db7, PR #110, chưa gộp; đỏ ở f33c8b1 vì chưa có script
- [x] T007 [P] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử bộ đo màu (đỏ): tỉ lệ tương phản tính trên dự phòng và OKLCH lấy giá trị thấp hơn; khác biệt màu dưới ngưỡng (15; cặp P1–P2 là 10) bị báo ở mắt thường và sau hai bộ lọc mù màu; bảng Markdown ghi được vào giữa hai dấu của `DESIGN.md` — web/scripts/check-contrast.test.mjs — DoD: ca "computes wcag ratio on fallback", "flags delta E below threshold", "writes table between markers" đỏ — bằng chứng: web/scripts/check-contrast.test.mjs::"computes wcag ratio on fallback", web/scripts/check-contrast.test.mjs::"flags delta E below threshold", web/scripts/check-contrast.test.mjs::"writes table between markers"; commit a528db7, PR #110, chưa gộp; đỏ ở f33c8b1 vì chưa có script
- [x] T008 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử bộ đồng bộ tài liệu (đỏ): token thiếu dòng trong `DESIGN.md`, dòng thừa, giá trị lệch, mục `H-NN` thiếu người hay ngày, token có `decision` là `N-NN`, mục "Ngoại lệ" mang tiền tố `N-` thay vì `X-`, giá trị liệt kê của `vocab.ts` thiếu token — web/scripts/check-design-doc.test.mjs — DoD: ca "token missing in DESIGN.md", "decision points to open item", "vocab value without token" đỏ — bằng chứng: web/scripts/check-design-doc.test.mjs::"token missing in DESIGN.md", web/scripts/check-design-doc.test.mjs::"decision points to open item", web/scripts/check-design-doc.test.mjs::"vocab value without token"; commit a528db7, PR #110, chưa gộp; đỏ ở f33c8b1 vì chưa có script
- [x] T009 [GĐ1] [Vai D] [~2.5h] Tạo tệp token gốc với `$themes: ["light"]`: chuyển bộ "sổ trực ban" hiện có (`web/src/app/globals.css:69-122`, `web/src/components/map/geo.ts:9-20`) thành token; thêm thang chữ, khoảng cách, bo góc, bóng, chuyển động theo data-model.md mục 2.2 — web/src/design/tokens.json — DoD: tệp qua kiểm cấu trúc của T010; mọi token có `$description`, `usage`, `decision` — Cập nhật 24/12 (Claude, Minh chưa rà): tệp token qua kiểm cấu trúc của T010; mô tả và cách dùng ghi một lần ở nhánh sáng, nhánh tối dùng chung — bằng chứng: web/src/design/tokens.json, web/scripts/build-tokens.test.mjs
- [x] T010 [GĐ1] [Vai D] [~2h] Lệnh dựng token theo contracts/design-tokens.md, có chế độ `--check` — web/scripts/build-tokens.mjs — DoD: T005 xanh — bằng chứng: web/scripts/build-tokens.test.mjs::"generates css and ts", web/scripts/build-tokens.test.mjs::"build is deterministic", web/scripts/build-tokens.test.mjs::"fails on missing theme value", node scripts/build-tokens.mjs --check (thoát 0); commit a528db7, PR #110, chưa gộp
- [x] T011 [GĐ1] [Vai D] [~2h] `globals.css` nhập `tokens.css`; `@theme inline` ánh xạ thêm nhóm trạng thái, nguồn, chế độ, cấp độ rủi ro, điểm nguy cơ, trạng thái hộ, độ sâu, thang chữ `text-ui-*` (giá trị bằng rem, tên không trùng `text-sm`, `text-base`, `text-lg` mặc định mà thành phần shadcn đang dùng; không đổi cỡ phần tử đang có), chuyển động; xóa giá trị viết thẳng trong `:root` — web/src/app/globals.css — DoD: `pnpm build` xanh; ảnh chụp bàn trực ở 1440 điểm ảnh trước và sau lệch ≤ 0,1% số điểm ảnh — bằng chứng: `NEXT_PUBLIC_E2E=1 pnpm build` xanh (r2.md mục 4.1); ảnh chụp `/`, `/dieu-dong`, `/bao-cao` ở 1440 lệch ≤ 0,1% (`maxDiffPixelRatio: 0.001`, ca ảnh tạm đã xóa sau khi đo, r2.md mục 4.3); commit 62b1c68, PR #110, chưa gộp
- [x] T012 [GĐ1] [Vai E] [~2.5h] Bộ kiểm mã theo contracts/design-checks.md mục 1, nhận `--rules` để chọn luật bật — web/scripts/check-design.mjs — DoD: T006 xanh; chạy mọi luật trên mã hiện tại và ghi số vi phạm theo luật vào quickstart.md mục 2 — bằng chứng: web/scripts/check-design.test.mjs::"D-COLOR flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-SPACE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-TYPE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-RADIUS flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-TITLE flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-MOTION flags violation and accepts valid code", web/scripts/check-design.test.mjs::"D-PRIO flags violation and accepts valid code", web/scripts/check-design.test.mjs::"allowlist entry needs a reason", số vi phạm theo luật ở quickstart.md mục 2; commit a528db7, PR #110, chưa gộp
- [ ] T013 [GĐ1] [Vai E] [~2.5h] Bộ đo màu theo contracts/design-checks.md mục 2 và tệp cặp tương phản ban đầu cho mọi token chữ trên mọi nền — web/scripts/check-contrast.mjs — DoD: T007 xanh; chạy trên chủ đề sáng hiện có bằng culori, đo cả cặp P1–P2 (ngưỡng 10) và mọi cặp ưu tiên–cấp độ rủi ro (ngưỡng 15); ghi số đo và cặp không đạt (nếu có) vào quickstart.md mục 2, mỗi cặp trượt thành một mục `H-NN` (người chốt, ngày) để ghi vào `DESIGN.md` ở T021 — còn thiếu: số đo ghi vào quickstart.md mục 2 và mục `H-NN` cho từng cặp trượt. Hiện trạng: `node scripts/check-contrast.mjs` → 221 phép đo, 10 trượt (review ↔ risk-3, risk-2 ↔ risk-3, p1 ↔ p3, p2 ↔ risk-3), chưa ai chốt; specs/041-design-system/quickstart.md mục 2 còn là bảng lệnh "kiểm hiện trạng", không có số đo; DESIGN.md mục 12 chỉ có H-01…H-04, không có mục cho bốn nhóm cặp trượt (báo cáo r2.md mục kiểm, d3.md, d4.md)
- [x] T014 [GĐ1] [Vai E] [~2h] Bộ đồng bộ tài liệu theo contracts/design-checks.md mục 3 — web/scripts/check-design-doc.mjs — DoD: T008 xanh — bằng chứng: web/scripts/check-design-doc.test.mjs::"token missing in DESIGN.md", web/scripts/check-design-doc.test.mjs::"decision points to open item", web/scripts/check-design-doc.test.mjs::"vocab value without token"; commit a528db7, PR #110, chưa gộp

---

## Phase 3: User Story 1 — Một nguồn duy nhất cho hình thức, có kiểm tự động [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: màu của giao diện và bản đồ cùng sinh từ một tệp; `DESIGN.md` khớp tệp đó; CI bắt màu, khoảng cách, cỡ chữ viết thẳng.

**Kiểm thử độc lập**: đổi một giá trị trong tệp gốc, dựng lại, so nút chính và đường viền bản đồ; thêm mã màu viết thẳng và chạy CI.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T015 [P] [US1] [GĐ1] [Vai E] [~1h] Viết kiểm thử "một giá trị đổi cả giao diện lẫn bản đồ" (đỏ): đổi `primary` trong bản sao tệp gốc rồi dựng, `tokens.css` và `tokens.ts` cùng đổi; mã bản đồ không còn hằng màu — web/scripts/build-tokens.test.mjs — DoD: ca "one value drives css and map" đỏ — bằng chứng: web/scripts/build-tokens.test.mjs::"one value drives css and map" đỏ trước bản sửa (65 dòng hex/rgb viết thẳng trong `components/map`, r2.md mục Bước 2) rồi xanh sau 62b1c68; commit 7f470e3, PR #110, chưa gộp
- [x] T016 [P] [US1] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "cây mã sạch" cho D-COLOR, D-SPACE, D-TYPE, D-RADIUS (đỏ trên mã hiện tại) — web/scripts/check-design.test.mjs — DoD: ca "src tree is clean (colour, space, type, radius)" đỏ — bằng chứng: web/scripts/check-design.test.mjs::"src tree is clean (colour, space, type, radius)" đỏ trên mã hiện tại (D-COLOR 284 · D-SPACE 15 · D-TYPE 173 · D-RADIUS 19, r2.md mục Bước 2) rồi để `todo` của `node:test` cho CI xanh; đỏ có chủ đích (todo của node:test) chờ T019, T020; commit 7f470e3, PR #110, chưa gộp
- [ ] T017 [P] [US1] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "DESIGN.md của kho khớp tệp token" (đỏ: chưa có `DESIGN.md`) — web/scripts/check-design-doc.test.mjs — DoD: ca "repo DESIGN.md in sync" đỏ — còn thiếu: ca "repo DESIGN.md in sync". web/scripts/check-design-doc.test.mjs trên origin/feat/f41-design-tools có 11 ca (`token missing in DESIGN.md` :128, `extra row` :138, `base tokens are listed` :150, `value mismatch` :178, `stale contrast table` :188, bốn ca mục H-NN :194–:238, `vocab value without token` :238, `write fills both tables` :248) nhưng đều chạy trên chuỗi markdown dựng trong ca, không ca nào đọc `DESIGN.md` của kho; `git log --all -S "repo DESIGN.md in sync"` không thấy commit nào

### Cài đặt

- [ ] T018 [US1] [GĐ1] [Vai D] [~2h] Mã bản đồ đọc màu từ `tokens.ts` theo chủ đề hiện hành; gỡ hằng `MAP_COLORS` và 9 màu viết thẳng trong bản đồ — web/src/components/map/geo.ts, web/src/components/map/incident-layers.ts, web/src/components/map/incident-map.tsx — DoD: T015 xanh; D-COLOR 0 trong `components/map/` — hiện trạng 15/12: màu bản đồ đã đọc từ token (D-COLOR 0 trong components/map, T015 xanh; commit 62b1c68, PR #110, chưa gộp); còn thiếu: gỡ hằng MAP_COLORS (geo.ts:12) và đọc theo chủ đề hiện hành thay cho TOKENS.dark cố định
- [x] T019 [US1] [GĐ1] [Vai D] [~3h] Gỡ màu viết thẳng còn lại: `themeColor` đọc từ `tokens.ts`, 5 màu OKLCH và 9 lớp bảng màu mặc định ở thanh trên, lớp `text-white` ở nhãn mức, bộ lọc, thẻ đội, trang công khai — web/src/app/layout.tsx, web/src/components/app-header.tsx — DoD: D-COLOR 0 trên toàn `web/src/` — bằng chứng: `node scripts/check-design.mjs --rules D-COLOR` trên mã của origin/feat/f41-design-tools (baf5bac, chép `web/src` + script ra thư mục tạm rồi chạy lại 15/12/2026) → `Tổng: D-COLOR 0`, thoát 0; luật D-COLOR phủ cả mã hex, `rgb()/hsl()/oklch()` và lớp bảng màu Tailwind (`text-white`, `bg-*-*`) nên 0 nghĩa là cả `themeColor` lẫn 5 màu OKLCH và 9 lớp bảng màu đã rời mã; `themeColor` ở web/src/app/layout.tsx:24 nay đọc `TOKENS.dark["background"]`; bảng 61 dòng màu viết thẳng chuyển sang token (r3-truoc.txt 61 → r3-sau.txt 0, báo cáo r3.md mục 1–2); commit 66c0e9b, PR #110, chưa gộp
- [ ] T020 [US1] [GĐ1] [Vai D] [~3h] Quy 111 cỡ chữ `text-[…rem]` về thang chữ `text-ui-*` và 15 giá trị điểm ảnh tùy ý về thang khoảng cách, bo góc, độ dày viền (giữ nguyên tệp shadcn khi chỉ đổi lớp) — web/src/components/ — DoD: D-TYPE, D-SPACE, D-RADIUS 0; ảnh chụp ba màn `/`, `/dieu-dong`, `/bao-cao` ở 1440 điểm ảnh trước và sau đặt cạnh nhau trong PR
- [ ] T021 [US1] [GĐ1] [Vai D] [~3h] Viết phần còn lại của `DESIGN.md` (mục "Luật nền" do T086 chép, giữ nguyên): bảng token (tên, giá trị sáng và tối, tỉ lệ tương phản sinh bởi `check-contrast --write-design-md`, chỗ dùng), lý do theo nhóm, luật dùng màu mức ưu tiên, mục "Hướng đã chốt" (từ T004), "Chưa chốt" (`N-NN`), "Ngoại lệ" (`X-NN`) — DESIGN.md — DoD: T017 xanh; `node scripts/check-design-doc.mjs` mã thoát 0
- [ ] T022 [US1] [GĐ1] [Vai E] [~0.5h] Bật trong CI job web: `pnpm tokens --check`, `check-design --rules D-COLOR,D-SPACE,D-TYPE,D-RADIUS`, `check-contrast`, `check-design-doc`, `node --test scripts/` — .github/workflows/ci.yml — DoD: T016 xanh; nhánh thử thêm `#ff0000` vào một thành phần làm CI đỏ và in đúng tệp:dòng; job web chưa chạy Playwright, kiểm thử đầu–cuối của F41 chạy tay trên laptop demo ở OFFLINE (plan.md, mục Kiểm thử) — Cập nhật 25/12 (Claude, Minh chưa rà): job web đã chạy `pnpm tokens --check` và các kiểm thử `scripts/*.test.mjs` (qua `pnpm test`). Chưa bật ba bộ kiểm kia vì mã đang trượt: `check-design` còn 58 chỗ (D-COLOR 45, D-TYPE 11, D-RADIUS 2), `check-contrast` trượt 10 trên 227 phép đo, `check-design-doc` thiếu token trong DESIGN.md; sửa giao diện là việc của Vai D

**Điểm dừng (Checkpoint)**: một nguồn duy nhất cho màu, có `DESIGN.md` và CI gác bốn luật.

---

## Phase 4: User Story 2 — Màu mang nghĩa: mức ưu tiên, cấp độ rủi ro, trạng thái hộ [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: P1 nhận ra được bằng hình dạng và chữ; thang cấp độ rủi ro theo QĐ 18/2021 không trùng màu ưu tiên; trạng thái hộ
chưa rõ không mang màu an toàn; màu mức ưu tiên chỉ dùng cho mức.

**Kiểm thử độc lập**: đo khác biệt màu ở mắt thường và hai mô phỏng; chụp bản đồ, hàng đợi ở thang xám; quét D-PRIO.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T023 [P] [US2] [GĐ1] [Vai E] [~1h] Viết kiểm thử khác biệt màu (đỏ: chưa có token cấp độ rủi ro, trạng thái hộ): mọi cặp màu ưu tiên–cấp độ (ngưỡng 15), P1 với "Chờ người duyệt" và P3 (ngưỡng 15), P1 với P2 (ngưỡng 10), hai cấp kề nhau, trạng thái hộ chưa rõ với an toàn, ở mắt thường và hai mô phỏng, mọi chủ đề trong `$themes` — web/scripts/check-contrast.test.mjs — DoD: ca "priority vs risk delta E", "adjacent risk levels", "household unknown is not safe hue" đỏ — còn thiếu: cả ba ca chưa có trong web/scripts/check-contrast.test.mjs (tệp trên origin/feat/f41-design-tools chỉ có 6 ca: :15, :47, :80, :118, :138, :157); `git log --all -S "priority vs risk delta E"` và `-S "household unknown is not safe hue"` không thấy commit nào
- [x] T024 [P] [US2] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử đầu–cuối (đỏ): bàn trực có sự vụ P1, chờ duyệt, P2, P3; lớp ký hiệu ghim dùng bốn ảnh khác nhau theo mức (đọc nguồn, lớp và biểu thức của lớp qua `window[E2E_MAP_KEY]`, móc kiểm thử của #49 ở `web/src/lib/test-hook.ts`; không tạo móc mới); trong hàng đợi mỗi mức có ký hiệu riêng và chữ; ảnh chụp có bộ lọc thang xám lưu làm bằng chứng; chú giải ghi số cấp độ rủi ro — web/e2e/design-priority.spec.ts — DoD: ca "priority readable in grayscale", "legend shows numbers" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-priority.spec.ts::"priority readable in grayscale", ::"legend shows numbers" đỏ đúng chỗ khi bỏ dấu (lần lượt `Chỉ có 0 ảnh ghim` và `Chú giải thiếu số cấp độ rủi ro`) rồi đánh `test.fail(true, …)`; đỏ có chủ đích (test.fail) chờ T027, T028, T030; Playwright 7 passed, 0 bỏ qua (e6a.md mục Kết quả kiểm); commit 2013d71, PR #110, chưa gộp
- [ ] T025 [P] [US2] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "cây mã sạch" cho D-PRIO (đỏ: 28 dòng dùng `p1`, `review` cho lỗi, cảnh báo, luật chặn, nút khẩn cấp) — web/scripts/check-design.test.mjs — DoD: ca "src tree is clean (priority tokens)" đỏ — còn thiếu: ca này chưa có. web/scripts/check-design.test.mjs trên origin/feat/f41-design-tools chỉ có một ca "src tree is clean" (:237, cho colour/space/type/radius, đang `todo` "chờ Tiến chọn bậc cho 92 giá trị ngoài thang"); `git log --all -S "src tree is clean (priority tokens)"` không thấy commit nào

### Cài đặt

- [ ] T026 [US2] [GĐ1] [Vai D] [~2h] Token `risk-1` … `risk-5` theo tên màu QĐ 18/2021 Điều 4, `hazard-1` … `hazard-5` một sắc độ không xanh lá, sáu token trạng thái hộ, bốn token độ sâu, họa tiết vùng im lặng và `pattern-no-data` (giá trị theo `H-NN` của T004); bổ sung cặp tương phản — web/src/design/tokens.json — DoD: T023 xanh ở chủ đề sáng
- [ ] T027 [US2] [GĐ1] [Vai D] [~3h] Thành phần `PriorityMark` (ký hiệu riêng theo mức cộng chữ, gợi ý chữ dài qua `Hint`) thay `PriorityBadge` ở mọi chỗ dùng — web/src/components/design/priority-mark.tsx — DoD: phần hàng đợi của T024 xanh
- [ ] T028 [US2] [GĐ1] [Vai D] [~3.5h] Bốn hình cho chấm đơn và dấu nhóm (dấu nhóm lấy hình theo mức cao nhất của nhóm), giữ cách vẽ ảnh bằng canvas của #47, cỡ vẫn theo số người, P1 viền dày, không mức nào là hình vuông (hình của đội); giữ lớp `inc-p1-tag` ở mọi mức zoom (không `minzoom`) và gom cụm tới mức zoom tối đa của #47, P1 không bao giờ bị giấu (F12: cụm mang màu của mức cao nhất); lớp ghim đặt `icon-allow-overlap` và `icon-ignore-placement` — web/src/components/design/priority-pin.ts, web/src/components/map/geo.ts, web/src/components/map/incident-layers.ts — DoD: phần bản đồ của T024 xanh; `web/test/map-clusters.test.mjs` và `web/e2e/smoke.spec.ts` vẫn xanh
- [ ] T029 [US2] [GĐ1] [Vai D] [~2.5h] Token `danger`, `warning`, `success`, `info`, `emergency`; chuyển 28 dòng dùng sai sang token trạng thái (`destructive` thành tên khác của `danger`, `ok` đổi thành `success`); danh sách tệp được phép dùng token mức ở `design-allowlist.json` — web/src/components/, web/src/design/design-allowlist.json — DoD: T025 xanh
- [ ] T030 [US2] [GĐ1] [Vai D] [~2h] Thành phần `HouseholdStateMark`, `RiskLevelSwatch` theo contracts/shared-components.md mục 2; mở rộng `MapLegend` đã có từ #47 (thêm thang cấp độ rủi ro và trạng thái hộ), không tạo `MapLegend` thứ hai — web/src/components/design/household-state-mark.tsx, web/src/components/design/risk-level-swatch.tsx, web/src/components/map/map-legend.tsx — DoD: ca "legend shows numbers" của T024 xanh
- [ ] T031 [US2] [GĐ1] [Vai E] [~0.25h] Bật D-PRIO trong CI — .github/workflows/ci.yml — DoD: T025 xanh trên CI

---

## Phase 5: User Story 3 — Đọc được với mọi người, ở cả hai chủ đề [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: chữ đạt AA, vòng tiêu điểm thấy được, gợi ý không dùng hộp mặc định của trình duyệt, vùng bấm đủ lớn, tương phản
cưỡng bức vẫn đọc được.

**Kiểm thử độc lập**: đo tương phản mọi cặp; quét `title=`; đi Tab; đo vùng bấm; bật tương phản cưỡng bức.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T032 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "mọi cặp chữ–nền đạt AA ở mọi chủ đề" trên tệp cặp tương phản đầy đủ của kho (đỏ: chưa có chủ đề tối) — web/scripts/check-contrast.test.mjs — DoD: ca "text pairs meet AA in both themes" đỏ — còn thiếu: ca này chưa có; web/scripts/check-contrast.test.mjs trên origin/feat/f41-design-tools không có ca nào đọc cả hai chủ đề (6 ca hiện có ở :15, :47, :80, :118, :138, :157); `git log --all -S "text pairs meet AA"` không thấy commit nào
- [ ] T033 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "cây mã sạch" cho D-TITLE (đỏ: 17 thuộc tính `title=`) — web/scripts/check-design.test.mjs — DoD: ca "src tree is clean (native tooltips)" đỏ — còn thiếu: ca này chưa có; tệp chỉ có ca "src tree is clean" cho colour/space/type/radius (:237, đang `todo`); `git log --all -S "src tree is clean (native tooltips)"` không thấy commit nào
- [x] T034 [P] [US3] [GĐ1] [Vai D] [~2h] Viết kiểm thử trợ năng (đỏ): gợi ý mở khi nhận tiêu điểm bàn phím và đóng bằng Esc; đi Tab qua bàn trực ở hai chủ đề, mỗi phần tử có vòng tiêu điểm với tương phản ≥ 3:1 so với nền kề; vùng bấm ≥ 24 × 24 ở 768 và 1440, nút chính và mục điều hướng ≥ 44 × 44 ở 390; tương phản cưỡng bức giữ ký hiệu, chữ P1 và nhãn nguồn, nhãn chế độ — web/e2e/design-a11y.spec.ts — DoD: ca "hint opens on keyboard focus", "focus ring visible", "target sizes", "forced colors" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-a11y.spec.ts::"hint opens on keyboard focus", ::"focus ring visible", ::"target sizes" đỏ đúng chỗ khi bỏ dấu (không tới được nhãn mức bằng Tab; 3 phần tử không có vòng tiêu điểm, thấp nhất 1,79:1; `Ghi kết quả` 112×28 ở 390) rồi đánh `test.fail(true, …)`; đỏ có chủ đích (test.fail) chờ T035, T036, T037; ca "forced colors" đã đạt sẵn (không đặt `test.fail`); Playwright 7 passed, 0 bỏ qua (e6a.md mục 3–6, Kết quả kiểm); commit 2013d71, PR #110, chưa gộp

### Cài đặt

- [ ] T035 [US3] [GĐ1] [Vai D] [~2h] Thành phần `Hint` trên `Tooltip` đã có; thay 17 thuộc tính `title=` ở `marks.tsx`, `incident-detail.tsx`, `incident-map.tsx`, `incident-actions.tsx`, `queue.tsx`, `reports-view.tsx`, `dispatch-view.tsx`, `field-view.tsx`, `replay-view.tsx`, `map-legend.tsx`, `spot-list.tsx`; nút chỉ có biểu tượng có nhãn trợ năng — web/src/components/design/hint.tsx — DoD: T033 xanh; ca "hint opens on keyboard focus" của T034 xanh
- [x] T036 [US3] [GĐ1] [Vai D] [~1.5h] Token tiêu điểm theo chủ đề; `:focus-visible` dùng `focus-ring`, độ dày, khoảng lệch; cặp tương phản `focus-ring` với `panel`, `background`, `chrome` — web/src/design/tokens.json, web/src/app/globals.css — DoD: ca "focus ring visible" của T034 xanh — bằng chứng: 19/12/2026, web/e2e/design-a11y.spec.ts "focus ring visible" xanh
- [x] T037 [US3] [GĐ1] [Vai D] [~2h] Vùng bấm tối thiểu cho nút cỡ biểu tượng và cỡ nhỏ, mục điều hướng, chip lọc mức; 44 × 44 cho nút chính và điều hướng ở khung hẹp — web/src/components/ui/button.tsx, web/src/components/app-header.tsx, web/src/components/console/queue.tsx — DoD: ca "target sizes" của T034 xanh — bằng chứng: 19/12/2026, web/e2e/design-a11y.spec.ts "target sizes" xanh
- [x] T038 [US3] [GĐ1] [Vai D] [~1.5h] Kiểu cho `@media (forced-colors: active)`: nhãn mức dùng màu hệ thống và viền dày cho P1, nhãn nguồn và nhãn chế độ giữ viền — web/src/design/tokens.json — DoD: ca "forced colors" của T034 xanh — bằng chứng: 19/12/2026, web/e2e/design-a11y.spec.ts "forced colors" xanh
- [ ] T039 [US3] [GĐ1] [Vai E] [~0.25h] Bật D-TITLE trong CI — .github/workflows/ci.yml — DoD: T033 xanh trên CI

---

## Phase 6: User Story 4 — Chủ đề tối "phòng trực đêm", chủ đề sáng và bản in [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: bàn trực tối ngay từ khung đầu, trang công khai theo máy, lựa chọn được nhớ, bản đồ đổi màu không tải lại, bản
in nền trắng có neo nhật ký của báo cáo.

**Kiểm thử độc lập**: hồ sơ trình duyệt mới; đổi và tải lại; chặn bộ nhớ trình duyệt; đo thời gian; in thử.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T040 [P] [US4] [GĐ1] [Vai D] [~2.5h] Viết kiểm thử chủ đề (đỏ): chặn tải các khối JavaScript của ứng dụng rồi mở `/`, thẻ `<html>` đã có lớp `dark` và nền thân trang tối (đoạn mã chặn chạy trước React); `/gui-yeu-cau` theo `colorScheme` giả lập sáng và tối; chọn tối ở bàn trực rồi mở `/gui-yeu-cau`, trang vẫn theo hệ điều hành; đổi chủ đề rồi tải lại vẫn giữ; bộ nhớ trình duyệt ném lỗi thì về mặc định; màu của DOM đổi xong trong ≤ 200 ms, bản đồ phát sự kiện `idle` trong ≤ 1 s `[Mục tiêu]`, và không có thêm yêu cầu tải sự vụ; ca node duyệt `src/app/(public)/**/page.tsx` và báo trang chưa có trong `PUBLIC_PATH_PREFIXES` — web/e2e/design-theme.spec.ts, web/scripts/check-design.test.mjs — DoD: ca "dark from first frame", "public follows OS", "console choice does not reach public page", "choice persists", "storage blocked falls back", "toggle is fast and keeps incidents" và "public path prefixes cover every (public) page" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — đã viết: web/e2e/design-theme.spec.ts có đủ 6 ca giao diện đúng tên DoD ("dark from first frame" :74, "public follows OS" :93, "console choice does not reach public page" :114, "choice persists" :134, "storage blocked falls back" :155, "toggle is fast and keeps incidents" :181) và ca node "public path prefixes cover every (public) page" ở web/scripts/check-design.test.mjs:251; trong 7 ca, 5 ca xanh vì hành vi đã có sẵn, 2 ca còn đỏ có lý do: test.fail "chờ F41 T044" (design-theme.spec.ts:86) và todo "chờ F41 T044" (check-design.test.mjs:253); bỏ dấu test.fail thì ca "dark from first frame" đỏ đúng chỗ (`Expected value: "dark"; Received array: ["h-full"]`) và ca node đỏ đúng chỗ (chưa có PUBLIC_PATH_PREFIXES); hai lượt Playwright 8 passed, 0 bỏ qua, không có test.skip/fixme (báo cáo e6c.md mục 1–3); commit 2184fed, PR #110, chưa gộp; còn 2 ca đỏ chờ T044 — còn thiếu: DoD đòi cả 7 ca đỏ, 5 ca đã xanh vì hành vi có sẵn; chờ Vai A chấp nhận hoặc sửa DoD; 2 ca đỏ chờ T044
- [ ] T041 [P] [US4] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử nền không tuyền và nhấn tối giảm bão hòa (đỏ: chưa có chủ đề tối) — web/scripts/check-contrast.test.mjs — DoD: ca "no pure black or white", "dark accent less saturated" đỏ — còn thiếu: bằng chứng đỏ. Hai ca cùng tên đã có từ T007 (web/scripts/check-contrast.test.mjs:118, :138) và xanh ngay bằng fixture tổng hợp, chưa từng đỏ; chúng không đọc web/src/design/tokens.json nên chưa chứng minh được vế "chưa có chủ đề tối"; việc thêm ca đọc tệp token thật bị hoãn tới khi T043 chốt giá trị (báo cáo e6c.md mục T041 và Thấy thêm 1)
- [x] T042 [P] [US4] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử bản in (đỏ): ở chủ đề tối giả lập phương tiện in cho `/bao-cao`, nền thân trang gần trắng, chữ đậm, khối in hiện neo nhật ký (số thứ tự, mã băm bản ghi cuối chuỗi, thời điểm lấy neo) lấy từ dữ liệu báo cáo của F17 và thời điểm in ở dòng riêng có nhãn, thanh trên và nút bị ẩn; thêm một bản ghi vào nhật ký giữa lúc tạo báo cáo và lúc in thì neo trên bản in không đổi; ảnh chụp thang xám cho thấy ba kiểu viền của nhãn nguồn — web/e2e/design-print.spec.ts — DoD: ca "print is light with log anchor" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-print.spec.ts::"print is light with log anchor" (:92) mang test.fail có lý do "chờ F41 T047: chưa có nhánh in, khối PrintMeta và neo nhật ký" (:112); bỏ dấu thì đỏ đúng chỗ ở phép kiểm độ sáng nền thân trang khi in (`Expected: > 0.9; Received: 0.0092…`, design-print.spec.ts:114); hai lượt Playwright 8 passed, 0 bỏ qua (báo cáo e6c.md mục 1–3); commit 2184fed, PR #110, chưa gộp; còn test.fail chờ T047

### Cài đặt

- [ ] T043 [US4] [GĐ1] [Vai D] [~3h] Giá trị chủ đề tối cho mọi token theo `H-NN` của T004, thêm `dark` vào `$themes`; chạy lại bộ đo màu và chỉnh tới khi đạt — web/src/design/tokens.json — DoD: T023, T032, T041 xanh ở cả hai chủ đề
- [ ] T044 [US4] [GĐ1] [Vai D] [~2.5h] Đoạn mã chặn trong `<head>` đọc `theme.console` trong `try/catch`, trang có tiền tố trong `PUBLIC_PATH_PREFIXES` luôn theo hệ điều hành và bỏ qua lựa chọn đã lưu; biến thể `dark` theo lớp cho Tailwind; `suppressHydrationWarning`; `theme-color` theo chủ đề; bỏ `colorScheme: "light"` cố định — web/src/app/layout.tsx, web/src/app/globals.css, web/src/design/public-paths.json — DoD: ca "dark from first frame", "public follows OS", "console choice does not reach public page", "storage blocked falls back", "public path prefixes cover every (public) page" của T040 xanh
- [ ] T045 [US4] [GĐ1] [Vai D] [~1.5h] Thành phần `ThemeToggle` ở thanh trên của màn nội bộ (ghi `theme.console`), đổi màu nền và chữ trong `duration-theme`, chỉ chuyển động màu — web/src/components/design/theme-toggle.tsx, web/src/components/app-header.tsx — DoD: ca "choice persists" của T040 xanh — Cập nhật 25/12 (Claude, Minh chưa rà): nút đổi chủ đề đã có ở `web/src/components/shell/console-shell.tsx` (`useConsoleTheme`, ghi `theme.console`), ca "choice persists" xanh ngày 15/12 theo ghi chú T040; ô còn mở vì chưa có tệp `theme-toggle.tsx`, chưa chỗ nào dùng `duration-theme` và ca trình duyệt chưa chạy lại ở bản này
- [ ] T046 [US4] [GĐ1] [Vai D] [~2.5h] Bản đồ theo chủ đề theo phương án của T003: nền bộ màu tối hoặc sáng, màu lớp nghiệp vụ đặt lại từ `tokens.ts`, giữ khung nhìn, ca đang chọn và nguồn dữ liệu; `basemap.ts` nhận tham số bộ màu thay cho `namedFlavor("light")` và sprite `v4/light` đang cố định, cập nhật `web/test/basemap.test.mjs` theo tham số mới; đổi nền bằng `setStyle(newBase, { diff: true, transformStyle })` giữ nguồn và lớp nghiệp vụ, rồi `updateImage` ảnh canvas theo `TOKENS[theme]` — web/src/components/map/incident-map.tsx, web/src/components/map/basemap.ts, web/test/basemap.test.mjs — DoD: ca "toggle is fast and keeps incidents" của T040 xanh; `web/test/basemap.test.mjs` xanh
- [ ] T047 [US4] [GĐ1] [Vai D] [~2h] Nhánh `print` trong tệp token, ẩn thanh trên, nút và bản đồ tương tác khi in; thành phần `PrintMeta` ở màn báo cáo, nhận `anchor` từ dữ liệu báo cáo của F17 (FR-015 của F17) và không tự đọc nhật ký lúc in; thêm khối in cho màn nhật ký khi F02 dựng màn đó (phối hợp chủ F02, F17) — web/src/design/tokens.json, web/src/components/design/print-meta.tsx, web/src/components/console/reports-view.tsx — DoD: T042 xanh

---

## Phase 7: User Story 5 — Thành phần dùng chung cho sự trung thực và hành động có hậu quả [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: nhãn nguồn, chế độ, mô phỏng, mục tiêu giống nhau ở mọi màn; hộp xác nhận thống nhất; bốn trạng thái dữ liệu; trang
mẫu thành phần có kiểm hồi quy hình ảnh.

**Kiểm thử độc lập**: đi mọi màn ở OFFLINE; mở hộp xác nhận; xem trang mẫu ở ba khung.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T048 [P] [US5] [GĐ1] [Vai E] [~2h] Viết kiểm thử nhãn trung thực (đỏ): máy chủ ở OFFLINE; ở `/`, `/dieu-dong`, `/doi`, `/bao-cao`, `/dien-tap` nhãn chế độ ghi OFFLINE; mỗi trường máy sinh trong bảng bằng chứng có nhãn nguồn; đội tổng hợp có nhãn "mô phỏng"; số chưa đo có nhãn "mục tiêu"; mọi nhãn mang thuộc tính `data-design-component`; mỗi hành động có hậu quả đang có mở hộp xác nhận — web/e2e/design-honesty.spec.ts — DoD: ca "offline labels on every route", "consequential actions confirm" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-honesty.spec.ts::"offline labels on every route", ::"consequential actions confirm" đỏ đúng chỗ khi bỏ dấu (`chưa ghi OFFLINE` ở `design-honesty.spec.ts:113`; không mở `alertdialog` ở `:232`) rồi đánh `test.fail(true, …)`; đỏ có chủ đích (test.fail) chờ T050, T053; Playwright 11 passed, 0 bỏ qua (e6b.md mục 1–2); commit 61ee858, PR #110, chưa gộp
- [ ] T049 [P] [US5] [GĐ1] [Vai D] [~2h] Viết kiểm thử trang mẫu (đỏ): hộp xác nhận có tiêu điểm đầu ở nút hủy, Esc hủy, nút phá hủy nền `danger` có chữ, tiêu đề dạng động từ; trạng thái dữ liệu: khung xương hiện ở 150–200 ms và giữ ≥ 300 ms với mạng giả chậm, `aria-busy`, câu hướng dẫn khi trống, nút "Thử lại" khi lỗi; ảnh chuẩn (chụp trong container Linux, vì tên ảnh của `toHaveScreenshot` gắn với hệ điều hành) ở 390, 768, 1440 × hai chủ đề; axe-core 0 lỗi; trang trả 404 khi tắt cờ — web/e2e/design-gallery.spec.ts — DoD: ca "confirm action", "data states", "visual regression", "axe has no violations", "gallery hidden without flag" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua

### Cài đặt

- [ ] T050 [US5] [GĐ1] [Vai D] [~2.5h] Thành phần `SourceLabel`, `ModeBadge`, `SimulatedLabel`, `TargetLabel` theo contracts/shared-components.md mục 1; chuyển `marks.tsx`, nhãn chế độ của thanh trên (trạng thái mất kết nối dùng `danger`), nhãn tự làm ở các màn — web/src/components/design/labels.tsx — DoD: ca "offline labels on every route" của T048 xanh
- [x] T051 [US5] [GĐ1] [Vai D] [~1h] Hộp thoại cảnh báo của shadcn — web/src/components/ui/alert-dialog.tsx — bằng chứng: đã có từ #47, `web/src/components/ui/alert-dialog.tsx` ở d2cbf13; không thêm bằng CLI lần nữa
- [ ] T052 [US5] [GĐ1] [Vai D] [~2.5h] Chuyển `ConfirmDialog` (`web/src/components/console/confirm-dialog.tsx`, từ #47) sang `web/src/components/design/confirm-action.tsx` thành `ConfirmAction`: giữ API cũ (`children` là phần hậu quả, `cancelLabel`, `confirmClassName`, `describe`), thêm `tone` và phần người chịu trách nhiệm theo contracts/shared-components.md mục 3; đổi hai chỗ dùng cũ; không tạo thành phần thứ hai — web/src/components/design/confirm-action.tsx, web/src/components/console/confirm-dialog.tsx, web/src/components/console/replay-view.tsx, web/src/components/console/field-view.tsx — DoD: ca "confirm action" của T049 xanh; hộp "Làm mới dữ liệu demo" và "Đã an toàn" giữ hành vi cũ (tiêu điểm đầu ở "Quay lại", bấm ra ngoài không đóng)
- [x] T053 [US5] [GĐ1] [Vai D] [~2.5h] Nối `ConfirmAction` cho hành động có hậu quả đang có: duyệt điều động, hạ P1, bác bỏ, xuất báo cáo; phối hợp chủ F13, F14, F17 về câu chữ hậu quả — web/src/components/console/dispatch-view.tsx, web/src/components/console/incident-actions.tsx, web/src/components/console/reports-view.tsx — DoD: ca "consequential actions confirm" của T048 xanh; `web/e2e/smoke.spec.ts` vẫn xanh — bằng chứng: 19/12/2026, web/e2e/design-honesty.spec.ts "consequential actions confirm" xanh
- [ ] T054 [US5] [GĐ1] [Vai D] [~2.5h] Thành phần `DataState`; dùng cho hàng đợi, danh sách đội, đề xuất điều động, báo cáo; bỏ chỉ báo xoay toàn màn trừ lần khởi động đầu — web/src/components/design/data-state.tsx — DoD: ca "data states" của T049 xanh
- [ ] T055 [US5] [GĐ1] [Vai D] [~2.5h] Trang mẫu `/he-thiet-ke` chỉ dựng khi `CUUNAN_SHOW_DESIGN_GALLERY=1`: bảng token có ô màu, mọi thành phần ở mọi trạng thái, hai chủ đề cạnh nhau, chuỗi dài nhất — web/src/app/(console)/he-thiet-ke/page.tsx — DoD: ca "visual regression", "axe has no violations", "gallery hidden without flag" của T049 xanh, báo cáo Playwright có 0 bỏ qua; ảnh chuẩn chụp trong container Linux được commit
- [ ] T056 [US5] [GĐ1] [Vai A] [~1h] Duyệt câu chữ của thành phần dùng chung: tiêu đề và nút hộp xác nhận, câu trạng thái trống, câu lỗi, nhãn trợ năng — web/src/lib/vocab.ts — DoD: Vai A ghi "đã duyệt" và ngày trong PR

---

## Phase 8: User Story 6 — Ngoại tuyến, chuyển động có chừng mực, chữ tiếng Việt không vỡ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: không yêu cầu nào ra Internet; tối đa hai họ phông; chuyển động theo token và tôn trọng giảm chuyển động; chuỗi
dài nhất không cắt dấu ở ba khung.

**Kiểm thử độc lập**: chặn mạng rồi mở từng màn; bật giảm chuyển động; chụp chuỗi dài nhất.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T057 [P] [US6] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử ngoại tuyến (đỏ: `/ca-nuoc` chưa có): chặn mọi yêu cầu ra ngoài máy (dùng lại cách của `web/e2e/smoke.spec.ts`); mở mọi màn nội bộ, `/gui-yeu-cau`, `/ca-nuoc`, `/he-thiet-ke`; 0 yêu cầu ra ngoài; `document.fonts` có ≤ 2 họ phông giao diện (không tính phông glyph của nhãn nền bản đồ, "Noto Sans Regular" ở `basemap-status/route.ts:19`, vốn không nằm trong `document.fonts`); bảng, thời gian, phần tử `.tabular` dùng chữ số đều — web/e2e/design-offline.spec.ts — DoD: ca "no external requests on any route", "font families at most two" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-offline.spec.ts::"no external requests on any route", ::"font families at most two" đỏ đúng chỗ khi bỏ dấu (`/he-thiet-ke` trả 404 ở `:35`; `/` nạp ba họ phông ở `:99`) rồi đánh `test.fail(true, …)`; đỏ có chủ đích (test.fail) chờ T055, T064; Playwright 11 passed, 0 bỏ qua (e6b.md mục 1–2); commit 61ee858, PR #110, chưa gộp
- [x] T058 [P] [US6] [GĐ1] [Vai E] [~1h] Viết kiểm thử giảm chuyển động (đỏ): giả lập giảm chuyển động; mọi thời lượng chuyển động của phần tử bấm được ≤ 150 ms; không còn hoạt ảnh trang trí sau khi mở hộp xác nhận và đổi chủ đề — web/e2e/design-a11y.spec.ts — DoD: ca "reduced motion" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/design-a11y.spec.ts::"reduced motion" đo được 0 phần tử bấm được có tổng thời lượng > 150 ms và 0 hoạt ảnh chạy sau khi mở hộp xác nhận nên đã đạt sẵn, không đặt `test.fail` (e6a.md mục 7); Playwright 7 passed, 0 bỏ qua; commit 2013d71, PR #110, chưa gộp
- [ ] T059 [P] [US6] [GĐ1] [Vai E] [~2h] Viết kiểm thử chuỗi tiếng Việt dài nhất (đỏ): trang mẫu và các màn S01 `/gui-yeu-cau`, S05 `/`, S07 `/dieu-dong`, S09 `/bao-cao` (thêm S12, S13 khi F38, F40 có màn) ở 390, 768, 1440; không phần tử chữ nào tràn khung ngang (trừ bảng dữ liệu có cuộn) và với phần tử chữ có `overflow` ẩn, cắt hoặc dấu chấm lửng thì `scrollHeight ≤ clientHeight` (dấu bị cắt theo chiều dọc không làm phần tử tràn ngang); tệp chuỗi mẫu có các ký tự dấu chồng (Ặ, Ẫ, Ỷ, Ỗ); thêm ca phóng to 200% (khung nhìn rộng 720 điểm ảnh, bằng 1440 chia 2) không mất nội dung hay chức năng và bảng bằng chứng xuống dòng, và ca trang công khai `/gui-yeu-cau` dùng được ở 320 điểm ảnh không cuộn ngang; ảnh chụp lưu làm bằng chứng — web/e2e/design-gallery.spec.ts — DoD: ca "long vietnamese strings" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — còn thiếu: bằng chứng đỏ. Ca nằm ở web/e2e/design-strings.spec.ts:157 (không phải design-gallery.spec.ts như dòng việc ghi) và xanh ngay với 0 vi phạm ở cả hai lượt quét (390/768/1440, 720 và /gui-yeu-cau ở 320); nhánh đỏ chỉ bật khi có vi phạm (design-strings.spec.ts:244–246, test.fail "chờ F41 T063"), chưa có lượt đỏ nào được ghi. Thêm nữa API không trả `requests[].text` nên chuỗi dài thô không tới hàng đợi, phiếu chi tiết hay báo cáo; ca chỉ chạm ô kể chuyện của /gui-yeu-cau (báo cáo e6c.md mục T059 và Thấy thêm 2)
- [ ] T060 [P] [US6] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử "cây mã sạch" cho D-MOTION (đỏ: `transition-all` ở ba tệp shadcn, động chiều rộng ở trình phát lại) — web/scripts/check-design.test.mjs — DoD: ca "src tree is clean (motion)" đỏ — còn thiếu: ca này chưa có; tệp chỉ có ca "src tree is clean" cho colour/space/type/radius (:237, đang `todo`); `git log --all -S "src tree is clean (motion)"` không thấy commit nào

### Cài đặt

- [x] T061 [US6] [GĐ1] [Vai D] [~1.5h] Token chuyển động ánh xạ sang tiện ích; khối giảm chuyển động đổi thành: tắt hoạt ảnh trang trí, chuyển trạng thái ≤ 150 ms — web/src/design/tokens.json, web/src/app/globals.css — DoD: T058 xanh — bằng chứng: 19/12/2026, web/e2e/design-a11y.spec.ts "reduced motion" xanh
- [ ] T062 [US6] [GĐ1] [Vai D] [~2h] Thay `transition-all` ở nhãn, nút, thẻ chuyển bằng danh sách thuộc tính cụ thể; thanh tiến độ của trình phát lại dùng tỉ lệ ngang thay cho chiều rộng; thời lượng viết thẳng về token — web/src/components/ui/badge.tsx, web/src/components/ui/button.tsx, web/src/components/ui/tabs.tsx, web/src/components/console/replay-view.tsx — DoD: T060 xanh
- [ ] T063 [US6] [GĐ1] [Vai D] [~2h] Chữ tiếng Việt: chiều cao dòng tối thiểu cho chữ có dấu chồng, xuống dòng theo từ cho địa danh, cách xem đủ qua `Hint` khi phải rút gọn; tệp chuỗi dài nhất, trong đó tên đơn vị hành chính dài nhất lấy bằng script từ bảng đơn vị hành chính của F08 (không chọn tay), cộng chuỗi dấu chồng Ặ, Ẫ, Ỷ, Ỗ — web/src/design/fixtures/long-strings.ts, web/scripts/gen-long-strings.mjs, web/src/app/globals.css — DoD: T059 xanh; chạy lại script cho cùng tên dài nhất; Vai A duyệt nội dung tệp chuỗi
- [x] T064 [US6] [GĐ1] [Vai D] [~1h] Họ phông thứ hai theo `H-NN` của T004 (đóng gói cục bộ, giấy phép OFL, đủ dấu tiếng Việt) hoặc ghi "không dùng" trong `DESIGN.md` — web/src/app/layout.tsx — DoD: ca "font families at most two" của T057 xanh — bằng chứng: 19/12/2026, web/e2e/design-offline.spec.ts "font families at most two"; chỉ dùng một phông Be Vietnam Pro xanh
- [ ] T065 [US6] [GĐ1] [Vai E] [~0.25h] Bật D-MOTION trong CI; từ đây CI chạy đủ bảy luật — .github/workflows/ci.yml — DoD: T060 xanh trên CI

---

## Phase 9: User Story 7 — Atlas cả nước nét mực [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: màn atlas 34 tỉnh có Hoàng Sa, Trường Sa, Biển Đông, dựng tái lập từ dữ liệu có giấy phép, tô cấp độ rủi ro mô
phỏng, đi được bằng bàn phím.

**Kiểm thử độc lập**: đếm hình; đối chiếu danh sách đảo; dựng hai lần; đi bàn phím; chặn mạng.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T066 [P] [US7] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử script dựng atlas trên dữ liệu tổng hợp nhỏ (đỏ): gộp đúng theo bảng gộp, đảo nhỏ còn sau làm gọn, dựng hai lần cùng mã kiểm, giấy phép ngoài danh sách làm script dừng — backend/tests/test_atlas_build.py — DoD: test_merge_by_table, test_islands_survive_simplify, test_build_is_reproducible, test_refuses_unlisted_licence đỏ — bằng chứng: backend/tests/test_atlas_build.py::test_merge_by_table, ::test_islands_survive_simplify, ::test_build_is_reproducible, ::test_refuses_unlisted_licence chạy đỏ (6 failed, 1 passed; a4.md mục 2) rồi đánh `xfail(strict=True)` (a4.md mục A4b: 1 passed, 6 xfailed); đỏ có chủ đích (xfail strict) chờ T071; commit c7288ff, 208388f, PR #110, chưa gộp
- [x] T067 [P] [US7] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử tệp atlas đã commit (đỏ: chưa có tệp): đúng 34 tỉnh, 2 quần đảo gắn mã tỉnh Đà Nẵng và Khánh Hòa, nhãn Biển Đông, mọi điểm của danh sách đảo nằm trong một hình, ≤ 400 KB sau nén, có bảng nguồn; `vn34.json` không chứa "Paracel", "Spratly", "South China Sea"; `province-risk.json` hợp lệ theo data-model.md mục 5 (mã tỉnh thuộc 34 mã, cấp 1–5 và không có cấp 0, loại thiên tai thuộc danh sách, không trùng cặp) — backend/tests/test_atlas_build.py — DoD: test_committed_atlas_complete, test_no_foreign_sea_names, test_province_risk_file_valid đỏ — bằng chứng: backend/tests/test_atlas_build.py::test_committed_atlas_complete, ::test_no_foreign_sea_names đỏ có chủ đích (xfail strict) chờ T071; ::test_province_risk_file_valid đã xanh ngay trong lượt đó vì T073 làm cùng lúc (lượt chạy ghi 6 failed, 1 passed rồi 1 passed, 6 xfailed; a4.md mục 2 và A4b), không phải vế đỏ của T067; commit c7288ff, 208388f, PR #110, chưa gộp
- [x] T068 [P] [US7] [GĐ1] [Vai B] [~1h] Kiểm thử hợp đồng và điểm đọc cấp độ rủi ro theo tỉnh ở máy chủ — backend/tests/test_province_risk.py — bằng chứng: BỎ, không còn điểm đọc ở máy chủ vì atlas đọc một tệp JSON tĩnh trong web; kiểm tệp ở T067, kiểm bộ nạp ở T069 (Tiến, chủ spec, 11/12)
- [x] T069 [P] [US7] [GĐ1] [Vai D] [~2h] Viết kiểm thử đầu–cuối atlas (đỏ): nhãn Hoàng Sa, Trường Sa, Biển Đông và dòng "Sơ đồ minh họa, không phải bản đồ chính thức"; 34 hình tỉnh; tỉnh có dòng được tô kèm số cấp, loại thiên tai và nhãn "mô phỏng"; tỉnh không có dòng mang họa tiết `pattern-no-data` kèm chữ "chưa có dữ liệu"; bộ nạp từ chối cả tệp mẫu sai (trả `tu_choi` kèm `reason_vi`, atlas không tô tỉnh nào); danh sách tỉnh đi bằng Tab, Enter mở; bấm Đắk Lắk mở bàn trực; giảm chuyển động thì không có hiệu ứng vẽ nét; không có yêu cầu ra ngoài máy — web/e2e/atlas.spec.ts — DoD: ca "atlas complete", "risk levels with numbers", "no data pattern", "invalid risk file rejected whole", "keyboard list", "click opens desk", "reduced motion" đỏ (đỏ vì lỗi, không vì bị bỏ qua), báo cáo Playwright có 0 bỏ qua — bằng chứng: web/e2e/atlas.spec.ts bảy ca cùng tên đỏ đúng chỗ khi bỏ dấu (thiếu dòng "Sơ đồ minh họa…", 0 hình tỉnh, 0 họa tiết, 0 dòng danh sách; e6b.md mục 2) rồi đánh `test.fail(true, …)`; đỏ có chủ đích (test.fail) chờ T074, T075; Playwright 11 passed, 0 bỏ qua (e6b.md mục 1); commit 61ee858, PR #110, chưa gộp

### Cài đặt

- [ ] T070 [US7] [GĐ1] [Vai E] [~1h] Nguồn dựng (từ T001), danh sách tối thiểu 10 đảo ven bờ, nhóm phụ thuộc tùy chọn `atlas-build` (shapely, pyproj) — data/tools/atlas/sources.toml, data/tools/atlas/islands_checklist.json, backend/pyproject.toml — DoD: `uv lock` cập nhật; `python tools/check_licenses.py` xanh
- [ ] T071 [US7] [GĐ1] [Vai E] [~3.5h] Script dựng atlas: tải và kiểm sha256, gộp 63 thành 34 đơn vị theo bảng, gắn hai quần đảo, chiếu, làm gọn giữ tối thiểu 4 điểm mỗi vòng, xuất `vn34.json` và `SOURCES.md` theo thứ tự cố định — data/tools/atlas/build_atlas.py — DoD: T066 xanh; T067 xanh sau khi commit tệp dựng; không bắt đầu trước khi T001 xong
- [x] T072 [US7] [GĐ1] [Vai B] [~2h] Hợp đồng `ProvinceRiskSnapshot` và điểm đọc `GET /api/reference/province-risk` ở máy chủ — backend/src/cuunan/api/main.py — bằng chứng: BỎ, đã chọn tệp JSON tĩnh trong web thay cho điểm đọc ở máy chủ nên không đụng backend và không cần F26 thêm điểm công khai (Tiến, chủ spec, 11/12)
- [x] T073 [US7] [GĐ1] [Vai E] [~1h] Tệp cấp độ rủi ro theo tỉnh mô phỏng cho S1 (nhãn `mo_phong`, nguồn, thời điểm theo dòng thời gian của kịch bản; mỗi dòng có loại thiên tai và cấp 1–5) và danh sách mã loại thiên tai theo Quyết định 18/2021 — web/src/design/atlas/province-risk.json, web/src/lib/vocab.ts — DoD: ca test_province_risk_file_valid của T067 xanh trên tệp thật; không có dòng cấp 0 — bằng chứng: backend/tests/test_atlas_build.py::test_province_risk_file_valid xanh trên `web/src/design/atlas/province-risk.json` (a4.md mục 2: 1 passed); 6 dòng cấp 1–4, không có dòng cấp 0, `hazard` lấy từ HAZARD_CODES 22 mã của `web/src/lib/vocab.ts` (Quyết định 18/2021 Điều 3); commit 0714d91, PR #110, chưa gộp
- [ ] T074 [US7] [GĐ1] [Vai D] [~3.5h] Màn atlas: vẽ từ `vn34.json`, tô bằng `RiskLevelSwatch`, nhãn quần đảo và Biển Đông, nhãn "mô phỏng", dòng "Sơ đồ minh họa, không phải bản đồ chính thức", chú giải; bộ nạp `province-risk.ts` trả `ok`, `khong_co` hoặc `tu_choi` kèm `reason_vi` theo contracts/province-risk-data.md; tỉnh không có dòng tô họa tiết `pattern-no-data` kèm chữ; danh sách tỉnh dạng văn bản, bấm tỉnh có xã demo mở bàn trực — web/src/app/(console)/ca-nuoc/page.tsx, web/src/components/atlas/ — DoD: ca "atlas complete", "risk levels with numbers", "no data pattern", "invalid risk file rejected whole", "keyboard list", "click opens desk" của T069 xanh
- [ ] T075 [US7] [GĐ1] [Vai D] [~1h] Lối vào atlas trên thanh trên; hiệu ứng mở chỉ khi không giảm chuyển động — web/src/components/app-header.tsx, web/src/components/atlas/ — DoD: ca "reduced motion" của T069 xanh; T057 xanh

---

## Phase 10: User Story 8 — Token dùng chung cho ứng dụng khác và chủ đề ngoài trời [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: gói token có phiên bản cho bàn trực, ứng dụng hiện trường và trung tâm tỉnh; chủ đề ngoài trời tương phản cao.

**Kiểm thử độc lập**: hai ứng dụng mẫu cùng nạp gói; đổi một token và nâng phiên bản; đo tương phản chủ đề ngoài trời.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T076 [P] [US8] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử gói (đỏ): hai ứng dụng mẫu nạp gói token, không ứng dụng nào có giá trị token chép lại; đổi một token, nâng phiên bản, cả hai đổi — web/scripts/token-package.test.mjs — DoD: ca "consumers follow the package" đỏ
- [ ] T077 [P] [US8] [GĐ2+] [Vai E] [~0.5h] Viết kiểm thử chủ đề ngoài trời (đỏ): chữ–nền ≥ 7:1, thành phần ≥ 4,5:1 — web/scripts/check-contrast.test.mjs — DoD: ca "outdoor theme contrast" đỏ

### Cài đặt

- [ ] T078 [US8] [GĐ2+] [Vai D] [~3h] Không gian làm việc pnpm và gói `packages/design-tokens` dựng bằng Style Dictionary từ cùng `tokens.json`; bàn trực dùng gói thay cho script riêng — packages/design-tokens/ — DoD: T076 xanh; bàn trực dựng và qua mọi kiểm thử như trước
- [ ] T079 [US8] [GĐ2+] [Vai D] [~1h] Quy tắc phiên bản (thêm token là bản nhỏ, đổi giá trị là bản vá, đổi tên hay xóa là bản lớn) và `CHANGELOG.md`; CI báo khi đổi token mà không nâng phiên bản — packages/design-tokens/package.json — DoD: nhánh thử đổi token không nâng phiên bản làm CI đỏ
- [ ] T080 [US8] [GĐ2+] [Vai D] [~2.5h] Chủ đề `outdoor` trong tệp token và lựa chọn thứ ba của `ThemeToggle` cho ứng dụng hiện trường — web/src/design/tokens.json — DoD: T077 xanh
- [ ] T081 [US8] [GĐ2+] [Vai E] [~1h] Hướng dẫn tích hợp gói cho F29, F33 — packages/design-tokens/README.md — DoD: một ứng dụng mẫu làm theo hướng dẫn dựng được trong ≤ 15 phút

---

## Phase 11: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T082 [GĐ1] [Vai A] [~0.5h] Khai báo AI cho F41 và phụ thuộc mới (culori, @axe-core/playwright, shapely, pyproj, GEOS kèm wheel shapely, phông thứ hai nếu có; GĐ2+: Style Dictionary) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F41 và dòng phụ thuộc kèm giấy phép
- [ ] T083 [GĐ1] [Vai E] [~1h] Chạy quickstart ở chế độ ngoại tuyến từ máy sạch, ghi kết quả từng bước — specs/041-design-system/quickstart.md — DoD: mọi bước có kết quả và mã commit
- [ ] T084 [GĐ1] [Vai D] [~1.5h] Dựng các màn chính ở 390, 768, 1440 × hai chủ đề, rà hình thức theo mục "Luật nền" của `DESIGN.md`, sửa chỗ lệch — specs/041-design-system/quickstart.md — DoD: ảnh và danh sách sửa đổi đính trong PR; Tiến duyệt
- [ ] T085 [GĐ1] [Vai D] [~0.5h] Cập nhật mục Hiện trạng của spec theo bằng chứng sau khi xong GĐ1 — specs/041-design-system/spec.md — DoD: mọi AC GĐ1 có bằng chứng tệp:dòng hoặc tên kiểm thử

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F41 thuộc GĐ1 theo quyết định ở #2; bàn trực GĐ0 dùng bộ màu sáng đang có.

### GĐ1 (13/12 → 07/01)

Tổng GĐ1 còn mở 130,25 giờ (77 việc; Vai D 93 giờ, Vai E 34,75 giờ, Vai A 2,5 giờ). Nếu quá tải, cắt theo mục "Đường cắt
GĐ1" ở cuối phần này.

Tuần 1 (13–19/12): giấy phép atlas, phép thử, hướng hình thức, tệp token, lệnh dựng, bộ kiểm.

- T001 · Vai A · ~1h · giấy phép atlas
- T002 · Vai D · ~0.5h · phụ thuộc, lệnh
- T003 · Vai D · ~2h · phép thử đổi nền bản đồ
- T004 · Vai D · ~4h · vòng khám phá, Tiến chốt (hạn 17/12)
- T086 · Vai D · ~0.5h · chép luật nền vào DESIGN.md (trước T006)
- T005 · Vai E · ~1h · kiểm thử lệnh dựng (đỏ)
- T006 · Vai E · ~1.5h · kiểm thử bộ kiểm mã (đỏ)
- T007 · Vai E · ~1.5h · kiểm thử bộ đo màu (đỏ)
- T008 · Vai E · ~1h · kiểm thử đồng bộ tài liệu (đỏ)
- T009 · Vai D · ~2.5h · tệp token gốc
- T010 · Vai D · ~2h · lệnh dựng token
- T011 · Vai D · ~2h · globals.css nhập token
- T012 · Vai E · ~2.5h · bộ kiểm mã
- T013 · Vai E · ~2.5h · bộ đo màu
- T014 · Vai E · ~2h · bộ đồng bộ tài liệu
- T066 · Vai E · ~1.5h · kiểm thử dựng atlas (đỏ)
- T070 · Vai E · ~1h · nguồn atlas, danh sách đảo
- T073 · Vai E · ~1h · tệp cấp độ rủi ro tỉnh S1 (JSON tĩnh trong web)

Tuần 2 (20–26/12): một nguồn duy nhất, màu mang nghĩa, đọc được.

- T015 · Vai E · ~1h · kiểm thử một giá trị (đỏ)
- T016 · Vai E · ~0.5h · kiểm thử cây mã sạch, bốn luật (đỏ)
- T017 · Vai E · ~0.5h · kiểm thử DESIGN.md (đỏ)
- T018 · Vai D · ~2h · màu bản đồ từ token
- T019 · Vai D · ~3h · gỡ màu viết thẳng
- T020 · Vai D · ~3h · thang chữ, khoảng cách, bo góc
- T021 · Vai D · ~3h · DESIGN.md
- T022 · Vai E · ~0.5h · CI bốn luật
- T023 · Vai E · ~1h · kiểm thử khác biệt màu (đỏ)
- T024 · Vai D · ~1.5h · kiểm thử mức ưu tiên thang xám (đỏ)
- T025 · Vai E · ~0.5h · kiểm thử D-PRIO (đỏ)
- T026 · Vai D · ~2h · token cấp độ, trạng thái hộ, độ sâu
- T027 · Vai D · ~3h · PriorityMark
- T028 · Vai D · ~3.5h · ghim bốn hình
- T029 · Vai D · ~2.5h · token trạng thái, chuyển 28 dòng
- T030 · Vai D · ~2h · HouseholdStateMark, RiskLevelSwatch, mở rộng MapLegend
- T031 · Vai E · ~0.25h · CI D-PRIO
- T032 · Vai E · ~0.5h · kiểm thử AA hai chủ đề (đỏ)
- T033 · Vai E · ~0.5h · kiểm thử D-TITLE (đỏ)
- T034 · Vai D · ~2h · kiểm thử trợ năng (đỏ)
- T035 · Vai D · ~2h · Hint, gỡ title=
- T036 · Vai D · ~1.5h · vòng tiêu điểm
- T037 · Vai D · ~2h · vùng bấm
- T038 · Vai D · ~1.5h · tương phản cưỡng bức
- T039 · Vai E · ~0.25h · CI D-TITLE
- T067 · Vai E · ~1.5h · kiểm thử tệp atlas và tệp cấp độ rủi ro (đỏ)
- T071 · Vai E · ~3.5h · script dựng atlas

Tuần 3 (27/12–02/01): chủ đề tối, bản in, thành phần trung thực.

- T040 · Vai D · ~2.5h · kiểm thử chủ đề (đỏ)
- T041 · Vai E · ~0.5h · kiểm thử nền, nhấn tối (đỏ)
- T042 · Vai D · ~1.5h · kiểm thử bản in (đỏ)
- T043 · Vai D · ~3h · giá trị chủ đề tối
- T044 · Vai D · ~2.5h · đoạn mã chặn
- T045 · Vai D · ~1.5h · ThemeToggle
- T046 · Vai D · ~2.5h · bản đồ theo chủ đề
- T047 · Vai D · ~2h · bản in, PrintMeta
- T048 · Vai E · ~2h · kiểm thử nhãn trung thực (đỏ)
- T049 · Vai D · ~2h · kiểm thử trang mẫu (đỏ)
- T050 · Vai D · ~2.5h · bốn nhãn trung thực
- T052 · Vai D · ~2.5h · ConfirmAction (chuyển từ ConfirmDialog)
- T053 · Vai D · ~2.5h · nối hộp xác nhận
- T054 · Vai D · ~2.5h · DataState
- T055 · Vai D · ~2.5h · trang mẫu
- T056 · Vai A · ~1h · duyệt câu chữ

Tuần 4 (03–07/01): ngoại tuyến, chuyển động, chữ, atlas, hoàn thiện.

- T057 · Vai E · ~1.5h · kiểm thử ngoại tuyến (đỏ)
- T058 · Vai E · ~1h · kiểm thử giảm chuyển động (đỏ)
- T059 · Vai E · ~2h · kiểm thử chuỗi dài, phóng to 200%, 320 điểm ảnh (đỏ)
- T060 · Vai E · ~0.5h · kiểm thử D-MOTION (đỏ)
- T061 · Vai D · ~1.5h · token chuyển động
- T062 · Vai D · ~2h · sửa chuyển động
- T063 · Vai D · ~2h · chữ tiếng Việt, script tên dài nhất
- T064 · Vai D · ~1h · họ phông thứ hai
- T065 · Vai E · ~0.25h · CI đủ bảy luật
- T069 · Vai D · ~2h · kiểm thử atlas (đỏ)
- T074 · Vai D · ~3.5h · màn atlas
- T075 · Vai D · ~1h · lối vào atlas
- T082 · Vai A · ~0.5h · khai báo AI
- T083 · Vai E · ~1h · quickstart ngoại tuyến
- T084 · Vai D · ~1.5h · rà ba khung
- T085 · Vai D · ~0.5h · cập nhật Hiện trạng

### GĐ2+ (sau Chung kết)

Làm khi bắt đầu ứng dụng hiện trường (F29) hoặc trung tâm tỉnh (F33).

- T076 · Vai E · ~1.5h · kiểm thử gói (đỏ)
- T077 · Vai E · ~0.5h · kiểm thử chủ đề ngoài trời (đỏ)
- T078 · Vai D · ~3h · gói token
- T079 · Vai D · ~1h · quy tắc phiên bản
- T080 · Vai D · ~2.5h · chủ đề ngoài trời
- T081 · Vai E · ~1h · hướng dẫn tích hợp

### Đường cắt GĐ1 (chờ D10)

**Vì sao cần**: F41 là cỡ M ở danh mục (2–3 ngày-người), cỡ thực tế là L, còn GĐ1 của gói này là 130,25 giờ, riêng Vai D 93 giờ, dồn vào tuần 20–26/12 và
27/12–02/01 cùng lúc Vai D còn việc của nhiều spec khác. Mục này chia việc thành ba tầng để cắt khi D10 quyết. Các việc vẫn ghi
`[GĐ1]` cho tới khi D10 quyết và có PR đổi nhãn.

**Tiêu chí chọn việc bắt buộc** (một việc vào tầng 1 khi thỏa ít nhất một điều dưới đây; việc là điều kiện trước của việc đã chọn cũng vào):

1. **F12, bàn trực**: màu và hình mức ưu tiên đọc đúng ở bản đồ, hàng đợi, chú giải; P1 không bị giấu, không bị đọc nhầm; màu mức
   ưu tiên không còn dùng cho lỗi và cảnh báo (AC-F41-02, AC-F41-10 đến AC-F41-13).
2. **F13, duyệt và hạ P1**: lỗi, cảnh báo, luật chặn có token riêng, không còn mượn màu P1. Hộp xác nhận `ConfirmDialog` của #47 dùng tiếp;
   F13 đưa lý do đã nhập vào phần `children` của hộp, nên chưa cần T052, T053.
3. **Báo cáo F17**: nhãn nguồn, chế độ, mô phỏng, mục tiêu dùng chung (AG7, AG8); bản in nền trắng có neo nhật ký. Vì chủ đề tối là mặc
   định của màn nội bộ, thiếu nhánh in (T042, T047) thì báo cáo F17 in ra nền tối.
4. **Năm tiêu chí của danh mục F41** (AC-F41-01 đến AC-F41-05), ở cả chủ đề sáng và tối.
5. **Điều kiện trước**: tệp token, lệnh dựng, bộ kiểm màu và bộ kiểm mã.

Không vào tầng 1: việc chỉ làm kiểm tự động phụ hoặc làm đẹp (luật khoảng cách, cỡ chữ, bo góc; hồi quy hình ảnh; trang mẫu), tài liệu
`DESIGN.md` và bộ đồng bộ của nó, và atlas.

**Tầng 1, bắt buộc, 74,75 giờ (42 việc; Vai D 54,5 giờ, Vai E 19,75 giờ, Vai A 0,5 giờ)**:

| Nhóm | Việc | Giờ | Phục vụ |
|---|---|---|---|
| Nền tảng | T002, T003, T004, T005, T006, T007, T009, T010, T011, T012, T013, T086 | 22,5 | Điều kiện trước; T004 chặn T026, T043; T086 trước T006 |
| Một nguồn cho màu | T015, T016, T018, T019, T022 | 7 | AC-F41-06, AC-F41-07 (D-COLOR) |
| Màu mang nghĩa | T023, T024, T025, T026, T027, T028, T029, T030, T031 | 16,25 | F12, F13; AC-F41-02, AC-F41-10 đến AC-F41-13 |
| Chữ đạt AA | T032 | 0,5 | AC-F41-01 |
| Chủ đề tối và bản in | T040, T042, T043, T044, T045, T046, T047 | 15,5 | F12, F17; AC-F41-18 đến AC-F41-21 |
| Nhãn trung thực | T048, T050 | 4,5 | F17, AG7, AG8; AC-F41-22 |
| Ngoại tuyến, chuyển động, chữ Việt | T057, T058, T059, T061, T063 | 8 | AC-F41-03 đến AC-F41-05 |
| Khai báo AI | T082 | 0,5 | Hiến pháp nguyên tắc X |

Khi chạy tầng 1 một mình:

- T022 chỉ bật các bước đã có bộ kiểm (lệnh dựng, D-COLOR, `check-contrast`); chưa có bước `check-design-doc` vì T014 ở tầng 2.
- T048 bỏ ca "consequential actions confirm" (đi theo T053); T057 bỏ `/ca-nuoc` và `/he-thiet-ke` khỏi danh sách đường dẫn.
- T059 và T063 chạy trên màn thật (S01, S05, S07, S09) khi chưa có trang mẫu T055.
- T013 ghi mục `H-NN` của cặp màu trượt vào quickstart.md mục 2 cho tới khi có phần bảng token của `DESIGN.md` (T021); T086 chỉ tạo `DESIGN.md` với mục "Luật nền".

**Tầng 2, nếu còn giờ, 39,5 giờ (26 việc), theo thứ tự ưu tiên**:

1. `DESIGN.md` và bộ đồng bộ: T008, T014, T017, T021 (6,5 giờ; AC-F41-08, AC-F41-09).
2. Hộp xác nhận thống nhất và trang mẫu: T049, T052, T053, T054, T055, T056 (13 giờ; AC-F41-23 đến AC-F41-25). T053 làm sau khi #49 gộp.
3. Trợ năng: T033, T034, T035, T036, T037, T038, T039 (9,75 giờ; AC-F41-14 đến AC-F41-17).
4. Luật khoảng cách, cỡ chữ, bo góc và nền không tuyền: T020, T041 (3,5 giờ; AC-F41-07, AC-F41-20).
5. Chuyển động và phông thứ hai: T060, T062, T064, T065 (3,75 giờ; AC-F41-26, AC-F41-27).
6. Hoàn thiện: T083, T084, T085 (3 giờ).

**Tầng 3, dời GĐ2+, 16 giờ (9 việc; Vai D 6,5 giờ, Vai E 8,5 giờ, Vai A 1 giờ)**: atlas S21 gồm T001, T066, T067, T069, T070, T071, T073, T074, T075 (T068 và T072 đã bỏ). Slide dùng
một ảnh tĩnh. Khi D10 quyết, một PR đổi nhãn có Vai A duyệt chuyển T001, T066 đến T075 (trừ T068 và T072 đã bỏ), User Story 7, FR-019, FR-020 và AC-F41-28 đến
AC-F41-31 sang `[GĐ2+]`.

**Kịch bản chấp nhận (AC) khi chỉ làm tầng 1**:

- Đủ việc: AC-F41-01, 02, 04, 05, 06, 10, 11, 12, 13, 18, 19, 21, 22.
- Một phần: AC-F41-03 (thiếu phông thứ hai T064 và lối vào atlas T075), AC-F41-07 (chỉ D-COLOR), AC-F41-09 (`DESIGN.md` mới có mục "Luật nền", chưa có "Hướng đã chốt"),
  AC-F41-20 (thiếu T041), AC-F41-23 (còn hộp xác nhận của #47, chưa chuyển T052), AC-F41-27 (thiếu T064).
- Chưa làm: AC-F41-08, 14, 15, 16, 17, 24, 25, 26 và AC-F41-28 đến AC-F41-31 (atlas).

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F41-01 | `web/scripts/check-contrast.test.mjs` (ca "text pairs meet AA in both themes") | T032, T013, T043 |
| AC-F41-02 | `web/scripts/check-contrast.test.mjs` (ca "priority vs risk delta E") | T023, T026, T043 |
| AC-F41-03 | `web/e2e/design-offline.spec.ts` (ca "no external requests on any route") | T057, T064, T075 |
| AC-F41-04 | `web/e2e/design-a11y.spec.ts` (ca "reduced motion") | T058, T061 |
| AC-F41-05 | `web/e2e/design-gallery.spec.ts` (ca "long vietnamese strings") | T059, T063 |
| AC-F41-06 | `web/scripts/build-tokens.test.mjs` (ca "one value drives css and map") | T005, T015, T009, T010, T018 |
| AC-F41-07 | `web/scripts/check-design.test.mjs` (ca "src tree is clean (colour, space, type, radius)") | T006, T016, T012, T019, T020, T022 |
| AC-F41-08 | `web/scripts/check-design-doc.test.mjs` (ca "repo DESIGN.md in sync") | T008, T017, T014, T021 |
| AC-F41-09 | `web/scripts/check-design-doc.test.mjs` (ca "decision points to open item") | T008, T004, T021 |
| AC-F41-10 | `web/e2e/design-priority.spec.ts` (ca "priority readable in grayscale") | T024, T027, T028 |
| AC-F41-11 | `web/scripts/check-contrast.test.mjs` (ca "adjacent risk levels") | T023, T024, T026, T030 |
| AC-F41-12 | `web/scripts/check-contrast.test.mjs` (ca "household unknown is not safe hue") | T023, T026, T030 |
| AC-F41-13 | `web/scripts/check-design.test.mjs` (ca "src tree is clean (priority tokens)") | T025, T029, T031 |
| AC-F41-14 | `web/scripts/check-design.test.mjs` (ca "src tree is clean (native tooltips)") | T033, T034, T035, T039 |
| AC-F41-15 | `web/e2e/design-a11y.spec.ts` (ca "focus ring visible") | T034, T036 |
| AC-F41-16 | `web/e2e/design-a11y.spec.ts` (ca "target sizes") | T034, T037 |
| AC-F41-17 | `web/e2e/design-a11y.spec.ts` (ca "forced colors") | T034, T038 |
| AC-F41-18 | `web/e2e/design-theme.spec.ts` (ca "dark from first frame") | T040, T044 |
| AC-F41-19 | `web/e2e/design-theme.spec.ts` (ca "toggle is fast and keeps incidents") | T040, T045, T046 |
| AC-F41-20 | `web/scripts/check-contrast.test.mjs` (ca "no pure black or white") | T041, T043 |
| AC-F41-21 | `web/e2e/design-print.spec.ts` (ca "print is light with log anchor") | T042, T047 |
| AC-F41-22 | `web/e2e/design-honesty.spec.ts` (ca "offline labels on every route") | T048, T050 |
| AC-F41-23 | `web/e2e/design-gallery.spec.ts` (ca "confirm action") | T049, T048, T052, T053 |
| AC-F41-24 | `web/e2e/design-gallery.spec.ts` (ca "data states") | T049, T054 |
| AC-F41-25 | `web/e2e/design-gallery.spec.ts` (ca "visual regression") | T049, T055 |
| AC-F41-26 | `web/scripts/check-design.test.mjs` (ca "src tree is clean (motion)") | T060, T062, T065 |
| AC-F41-27 | `web/e2e/design-offline.spec.ts` (ca "font families at most two") | T057, T064 |
| AC-F41-28 | `backend/tests/test_atlas_build.py::test_committed_atlas_complete` | T067, T069, T071, T074 |
| AC-F41-29 | `backend/tests/test_atlas_build.py::test_build_is_reproducible` | T066, T001, T070, T071 |
| AC-F41-30 | `web/e2e/atlas.spec.ts` (ca "risk levels with numbers") | T069, T067, T073, T074 |
| AC-F41-31 | `web/e2e/atlas.spec.ts` (ca "reduced motion") | T069, T075 |
| AC-F41-32 | `web/scripts/token-package.test.mjs` (ca "consumers follow the package") | T076, T078, T079 |
| AC-F41-33 | `web/scripts/check-contrast.test.mjs` (ca "outdoor theme contrast") | T077, T080 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F41**: không cần tính năng nào xong trước để bắt đầu. Trạng thái hộ của F38 (F38-T006) cần có trước khi `HouseholdStateMark`
  được dùng trên màn thật, nhưng T026, T030 dựng được từ danh sách giá trị trong data-model của F38; màn nhật ký của F02 cần có trước
  phần nhật ký của T047.
- **Phase 1–2**: T004 trước T026, T043, T064 (giá trị tối, màu cấp độ, phông thứ hai chờ Tiến chốt); T003 trước T046; T001 trước
  T070, T071; T005 trước T010; T086 trước T006; T006 trước T012; T007 trước T013; T008 trước T014; T009 trước T010, T011.
- **User Story 1**: T018–T020 cần T011; T021 cần T004 và T013; T022 cần T016 xanh.
- **User Story 2**: T027, T028 cần T026; T029 trước T031.
- **User Story 3**: T035 trước T039; T036 cần T043 để ca chủ đề tối xanh.
- **User Story 4**: T043 cần T004; T046 cần T003, T018.
- **User Story 5**: T052 dựa trên `alert-dialog.tsx` đã có từ #47 (T051 xong); T053 cần T052 và làm sau khi #49 gộp, vì chạm `incident-actions.tsx`, `dispatch-view.tsx` mà #49 vừa đổi; T055 cần T050, T052, T054.
- **User Story 6**: T057 xanh hoàn toàn khi có T074; T063 cần T055 (trang mẫu chứa chuỗi dài).
- **User Story 7**: T071 cần T001, T070; T074 cần T030, T071, T073.
- **User Story 8**: sau Chung kết; T078 trước T079, T080.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Tuần 1: Vai E làm T005–T008 rồi T012–T014, T066, T070, T073; Vai D làm T002, T003, T009–T011; Tiến làm T004; Vai A làm T001.
Tuần 2: Vai E làm T015–T017, T023, T025, T032, T033, T022, T031, T039, T067, T071; Vai D làm T018–T021, T024, T026–T030,
        T034–T038.
Tuần 3: Vai D làm T040, T042–T047, T049–T055; Vai E làm T041, T048; Vai A làm T056.
Tuần 4: Vai E làm T057–T060, T065, T083; Vai D làm T061–T064, T069, T074, T075, T084, T085; Vai A làm T082.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng (Phase 1–2): tệp token, lệnh dựng và bộ kiểm có trước để mọi việc sau kiểm được ngay.
2. User Story 1: chuyển mã cũ về một nguồn duy nhất trước khi thêm chủ đề tối, để chủ đề tối chỉ là thêm một nhánh giá trị.
3. User Story 2, 3: an toàn đọc P1 và trợ năng trước phần thẩm mỹ.
4. User Story 4, 5: chủ đề tối và thành phần trung thực, phần giám khảo nhìn thấy nhiều nhất.
5. User Story 6, 7: ngoại tuyến, chuyển động, chữ, atlas.
6. User Story 8 sau Chung kết.
7. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất (T086). Việc ghi `[x]` kèm "bằng chứng: BỎ" (T068, T072) là việc đã bỏ, không phải việc đã làm; giờ của chúng không còn trong tổng.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5); các điểm lệch với danh mục, kể cả cỡ M sang L, ghi ở spec.md, tiểu mục "Đề nghị người tích hợp sửa danh mục".
- Chạy `python tools/check_specs.py --strict specs/041-design-system` trước khi mở pull request (cần bản bộ kiểm có nhãn
  `[GĐ2+]`, PR #29).
