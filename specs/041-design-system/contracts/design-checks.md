# Hợp đồng ba bộ kiểm hình thức

**Tính năng**: F41 · **Giai đoạn**: GĐ1 · **Tệp**: `web/scripts/check-design.mjs`, `web/scripts/check-contrast.mjs`,
`web/scripts/check-design-doc.mjs`

Cả ba chạy bằng Node có sẵn (không thêm trình chạy kiểm thử mới); kiểm thử của chúng chạy bằng `node --test`. CI gọi
`pnpm design:check`, lệnh này chạy lần lượt `pnpm tokens --check`, ba bộ kiểm dưới đây, rồi `node --test scripts/`.

**Số ghi nợ** (31/12/2026): `check-design.mjs` và `check-contrast.mjs` nhận `--baseline scripts/design-baseline.json`. Tệp này ghi
số chỗ còn vi phạm theo từng luật, từng tệp, và các phép đo màu đã biết là trượt; CI đỏ khi số tăng, khi có phép trượt mới, hoặc
khi số đã giảm mà tệp chưa hạ theo (`--update` chỉ hạ, `--record` ghi lại từ đầu). Giới hạn: trong một tệp còn nợ, bỏ một chỗ cũ
rồi thêm một chỗ mới cùng luật thì không bị bắt, nên người rà xem mọi thay đổi của tệp số ghi. Mục tiêu vẫn là 0.

## 1. `check-design.mjs`: quét mã

**Phạm vi**: `web/src/**/*.{ts,tsx,css}`, trừ `src/app/tokens.css`, `src/design/tokens.ts`, `src/lib/api/schema.d.ts`.

| Mã luật | Bắt | AC |
|---|---|---|
| D-COLOR | `#rgb`, `#rrggbb`, `#rrggbbaa`, `rgb(`, `rgba(`, `hsl(`, `oklch(` trong mã; lớp màu của bảng màu mặc định Tailwind (`text-white`, `bg-black`, `text-red-500`, …); lớp màu dạng giá trị tùy ý `text-[…]`, `bg-[…]` chứa màu | AC-F41-07 |
| D-SPACE | Tiện ích khoảng cách dạng giá trị tùy ý (`p*-[…]`, `m*-[…]`, `gap*-[…]`, `space-*-[…]`, `inset*-[…]`, `top/left/right/bottom-[…]`) có giá trị không thuộc 4, 8, 12, 16, 24, 32 px. Chỉ bắt giá trị tùy ý; không bắt tiện ích chuẩn của Tailwind, kể cả bậc 0,5, 1,5, 2,5 (`py-1.5`, `gap-1.5`, `px-2.5`) | AC-F41-07 |
| D-TYPE | Cỡ chữ dạng giá trị tùy ý `text-[<số>(px\|rem)]` | AC-F41-07 |
| D-RADIUS | Bo góc, độ dày viền và vòng dạng giá trị tùy ý (`rounded-[…]`, `border-[…px]`, `ring-[…px]`) | AC-F41-07 |
| D-TITLE | Thuộc tính `title=` trên phần tử JSX viết thường (phần tử HTML, SVG). Không bắt `<title>` con của `<svg>` (cách đặt tên truy cập cho hình SVG; atlas cần) | AC-F41-14 |
| D-MOTION | `transition-all`, `transition: all`, `transition-[width\|height\|margin\|top\|left…]`, thời lượng `duration-<số>` hay `ease-[…]` viết thẳng ngoài token | AC-F41-26 |
| D-PRIO | Tiện ích dùng token `p1`, `p2`, `p3`, `review` (kể cả `-ink`, `-soft`, `/độ mờ`) trong tệp không thuộc danh sách `D-PRIO` của `design-allowlist.json` | AC-F41-13 |

**Đầu ra**: mỗi vi phạm một dòng `D-COLOR web/src/components/x.tsx:12:7 "#c4342c" — dùng token thay cho màu viết thẳng`, cuối
cùng một dòng tổng theo luật. **Mã thoát**: 0 khi không có vi phạm; 1 khi có; 2 khi `design-allowlist.json` có dòng thiếu lý
do hoặc trỏ tới tệp không còn.

## 2. `check-contrast.mjs`: đo màu

**Đầu vào**: `tokens.json`, `contrast-pairs.json`.

| Phép đo | Cách tính | Ngưỡng | AC |
|---|---|---|---|
| Tương phản cặp khai báo | Tỉ lệ WCAG 2.x trên giá trị dự phòng sRGB và trên OKLCH đã chuyển sang sRGB, lấy tỉ lệ thấp hơn | `text` 4,5; `large`, `ui` 3 | AC-F41-01, AC-F41-15 |
| Khác biệt màu | CIEDE2000 ở mắt thường và sau hai bộ lọc thiếu sắc tố lục, thiếu sắc tố đỏ (mức 1,0) | 15 `[Mục tiêu]`; riêng cặp `p1`–`p2` là 10 `[Mục tiêu]` | AC-F41-02, AC-F41-10, AC-F41-11, AC-F41-12 |
| Nền lớn không tuyền | `background`, `panel`, `chrome` không là `#000000`/`#ffffff` ở mọi chủ đề | — | AC-F41-20 |
| Nhấn tối giảm bão hòa | Độ bão hòa OKLCH (C) của `primary` ở tối < ở sáng | — | AC-F41-20 |
| Chủ đề ngoài trời (GĐ2+) | Như cặp khai báo | `text` 7; `ui` 4,5 | AC-F41-33 |

**Đầu ra**: bảng Markdown (cặp, chủ đề, tỉ lệ, đạt hay không), in ra màn hình; với `--write-design-md` thì ghi bảng vào giữa hai
dấu `<!-- contrast:start -->` và `<!-- contrast:end -->` của `DESIGN.md`. **Mã thoát**: 0 khi mọi phép đạt; 1 khi có phép
không đạt.

## 3. `check-design-doc.mjs`: đồng bộ `DESIGN.md`

| Kiểm | AC |
|---|---|
| Mọi token trong `tokens.json` có một dòng trong bảng token của `DESIGN.md` (tên, giá trị sáng, tối, tỉ lệ tương phản, chỗ dùng) và ngược lại | AC-F41-08 |
| Giá trị trong `DESIGN.md` trùng giá trị trong `tokens.json` | AC-F41-08 |
| Bảng tương phản trong `DESIGN.md` trùng kết quả của `check-contrast.mjs` | AC-F41-08 |
| Mỗi mục "Hướng đã chốt" (`H-NN`) có người chốt và ngày; mỗi mục "Chưa chốt" (`N-NN`) có người quyết; không token nào có `decision` là `N-NN`; mục "Ngoại lệ" dùng tiền tố `X-NN`, không lẫn với `N-NN` | AC-F41-09 |
| Mọi giá trị liệt kê ở data-model.md mục 1 có token tương ứng | AC-F41-08, AC-F41-12 |

**Mã thoát**: 0 khi khớp; 1 khi lệch, in từng chỗ lệch.

## Kiểm thử

| Kiểm thử | AC |
|---|---|
| `web/scripts/check-design.test.mjs` (mỗi luật một ca đỏ, một ca xanh; ca "allowlist entry needs a reason"; ca "src tree is clean") | AC-F41-07, AC-F41-13, AC-F41-14, AC-F41-26 |
| `web/scripts/check-contrast.test.mjs` (ca "text pairs meet AA in both themes", "priority vs risk delta E", "household unknown is not safe hue", "no pure black or white", "dark accent less saturated") | AC-F41-01, AC-F41-02, AC-F41-11, AC-F41-12, AC-F41-20 |
| `web/scripts/check-design-doc.test.mjs` (ca "token missing in DESIGN.md", "decision points to open item", "repo DESIGN.md in sync") | AC-F41-08, AC-F41-09 |
