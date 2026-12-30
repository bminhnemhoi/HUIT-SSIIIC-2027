# Hướng dẫn nhanh (Quickstart): kiểm chứng F41 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8, chỉ thu hẹp về các tệp của F41. Bộ kiểm hình thức và kiểm thử của chúng chạy bằng Node có sẵn,
không cần mạng, không cần máy chủ. Kiểm thử đầu–cuối cần máy chủ chạy ở OFFLINE (`mode=OFFLINE`, `llm_provider=none`). Chỉ bước
dựng atlas (mục 4) cần mạng một lần để tải dữ liệu ranh giới. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in
tiếng Việt.

## 1. Chạy bộ kiểm và kiểm thử (trong `web/`)

```bash
pnpm install
pnpm tokens --check                         # hai tệp sinh khớp tokens.json
node scripts/check-design.mjs               # đủ bảy luật; khi chưa xong, thêm --rules theo bước CI hiện tại
node scripts/check-contrast.mjs             # tương phản, khác biệt màu, hai mô phỏng mù màu
node scripts/check-design-doc.mjs           # DESIGN.md khớp tokens.json
node --test scripts/                        # kiểm thử của bốn script
pnpm design:check                           # gộp các lệnh trên, như CI
pnpm lint && pnpm typecheck && pnpm build
```

Kiểm thử đầu–cuối (cần máy chủ: `cd backend && uv run cuunan-api` ở một cửa sổ khác):

```bash
pnpm exec playwright test e2e/design-priority.spec.ts e2e/design-a11y.spec.ts e2e/design-theme.spec.ts \
  e2e/design-print.spec.ts e2e/design-honesty.spec.ts e2e/design-offline.spec.ts e2e/atlas.spec.ts
CUUNAN_SHOW_DESIGN_GALLERY=1 pnpm exec playwright test e2e/design-gallery.spec.ts
pnpm test:e2e                               # toàn bộ, gồm kiểm thử khói hiện có
```

Kiểm thử máy chủ (trong `backend/`):

```bash
uv sync
uv sync --extra atlas-build                 # chỉ khi chạy kiểm thử của script dựng atlas
uv run pytest -q tests/test_atlas_build.py
uv run pytest -q                            # toàn bộ, gồm thanh an toàn trên S1
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                          # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ1:

- Mọi kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- `pnpm design:check` mã thoát 0 với đủ bảy luật.
- Kiểm thử đầu–cuối chạy tay trên laptop demo ở OFFLINE; báo cáo Playwright có 0 bỏ qua, đính kèm PR (CI chưa chạy Playwright).
- Kiểm thử đã có vẫn xanh: `web/e2e/smoke.spec.ts`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`.

## 2. Kiểm hiện trạng trước khi làm (trong `web/src/`)

Các lệnh sau chạy được trên commit `d2cbf13` (11/12/2026; trích bằng `git archive d2cbf13 web/src`, không checkout) và cho số khớp mục "Hiện trạng" của spec. Sau khi xong T019, T020, T029,
T035, T062, mọi số phải về 0.

```bash
grep -rnoE "[a-z-]+-\[[0-9.]+px\]" --include=*.tsx --include=*.css . | wc -l              # 15 giá trị điểm ảnh tùy ý (13 ở 3b461f6)
grep -rnoE "text-\[[0-9.]+rem\]" --include=*.tsx . | wc -l                                # 111 cỡ chữ tùy ý (103 ở 3b461f6)
grep -rnoE "\b(text|bg|border|fill|stroke|ring|outline)-(white|black|(red|green|blue|amber|yellow|orange|gray|slate|zinc|neutral|stone|emerald|sky|rose)-[0-9]{2,3})\b" --include=*.tsx . | wc -l   # 26 lớp bảng màu mặc định (21 ở 3b461f6)
grep -rn "title=" --include=*.tsx . | wc -l                                               # 17 thuộc tính title= (12 ở 3b461f6)
grep -rnE "transition-all|transition-\[width\]" --include=*.tsx . | wc -l                 # 4 chuyển động sai thuộc tính (cũng 4 ở 3b461f6)
```

Hai số theo dõi thêm, Hiếu Yuto báo ở PR #33 (không về 0: số thứ nhất gồm cả dòng dùng đúng cho nhãn mức; số thứ hai gồm mã màu
trong `tokens.ts` do máy sinh sau T010):

```bash
grep -rnE "(bg|text|border|ring|fill|stroke)-(p1|review)" --include=*.tsx --include=*.ts . | grep -v "components/map/" | wc -l   # 37 dòng có lớp p1/review ngoài thư mục bản đồ (35 ở 3b461f6)
grep -rnoE "#[0-9a-fA-F]{6}\b" --include=*.ts --include=*.tsx . | wc -l                                                       # 21 mã màu hex trong .ts/.tsx (17 ở 3b461f6)
```

| Bước | Số đo ở 3b461f6 | Số đo ở d2cbf13 | Số đo sau GĐ1 | Ngày, mã commit |
|---|---|---|---|---|
| Vi phạm D-COLOR (T012 ghi) | | | 45, đều ở `map3d/` (32) và `province3d/` (13) | 31/12/2026, `303ad0cb` |
| Vi phạm D-SPACE, D-TYPE, D-RADIUS (T012 ghi) | 2, 103, 10 (đếm tay; `size-[29px]` ở `incident-map.tsx:409` không thuộc luật nào) | 2, 111, 12 (đếm tay; `size-[29px]` ở `incident-map.tsx:476` không thuộc luật nào) | 1, 11, 2 (bộ quét trước 31/12 bỏ sót `-left-[1.4rem]` ở `incident-detail.tsx`, nên từng ghi D-SPACE 0) | 31/12/2026, `303ad0cb` |
| Vi phạm D-TITLE | 12 | 17 | 2 | 31/12/2026, `303ad0cb` |
| Vi phạm D-MOTION | 4 | 4 | 2 | 31/12/2026, `303ad0cb` |
| Vi phạm D-PRIO | 28 dòng trong 12 tệp (đếm tay) | 28 cộng 2 dòng cảnh báo mới ở `incident-detail.tsx:169`, `dispatch-view.tsx:411`; 12 tệp (đếm tay; T012 ghi số đúng) | 126 trong 21 tệp | 31/12/2026, `303ad0cb` |
| Dòng có lớp `p1`/`review` ngoài `components/map/` (theo dõi) | 35 | 37 | 74 | 31/12/2026, `303ad0cb` |
| Mã màu hex 6 chữ số trong `.ts`/`.tsx` (theo dõi) | 17 | 21 | 149 | 31/12/2026, `303ad0cb` |
| Cặp tương phản không đạt ở chủ đề sáng (T013 ghi) | | | 0 cặp chữ và nền đã khai báo; 3 phép khác biệt màu, xem bảng dưới | 31/12/2026, `303ad0cb` |

Cột "Số đo sau GĐ1" ghi ngày 31/12/2026, khi T020, T029, T035, T062 chưa xong; số nợ của từng tệp nằm ở `web/scripts/design-baseline.json`.
CI chạy hai bộ kiểm với tệp đó, nên số nợ chỉ đi xuống:

```bash
node scripts/check-design.mjs --baseline scripts/design-baseline.json            # đỏ khi thêm chỗ mới, hoặc khi số ghi cao hơn thật
node scripts/check-design.mjs --baseline scripts/design-baseline.json --update   # sau khi sửa bớt: hạ số ghi, không bao giờ nâng
node scripts/check-design.mjs --baseline scripts/design-baseline.json --record   # chỉ khi ghép nhánh tách ra trước tệp này: ghi lại số thật
node scripts/check-contrast.mjs --baseline scripts/design-baseline.json          # đỏ khi có phép màu trượt mới, hoặc số đo đổi
```

`node scripts/check-contrast.mjs` ngày 31/12/2026: 395 phép đo, 10 trượt (trước khi thêm token của T026 là 227 phép, cũng 10 trượt). Mọi
cặp chữ và nền đã khai báo đạt AA ở cả hai chủ đề; ba chỗ trong mã chưa đạt nằm ở N-06 của `DESIGN.md`. Mười phép trượt đều là khác biệt màu ΔE2000, ngưỡng 15:

| Cặp | Chủ đề | Cách nhìn | Số đo | Mục trong `DESIGN.md` |
|---|---|---|---:|---|
| `review` ↔ `risk-3` | sáng | thiếu lục | 10,90 | H-14 |
| `review` ↔ `risk-3` | sáng | thiếu đỏ | 13,06 | H-14 |
| `review` ↔ `risk-3` | tối | thiếu lục | 10,30 | H-14 |
| `review` ↔ `risk-3` | tối | thiếu đỏ | 12,32 | H-14 |
| `risk-2` ↔ `risk-3` | sáng | thiếu lục | 12,14 | H-15 |
| `risk-2` ↔ `risk-3` | tối | thiếu lục | 12,14 | H-15 |
| `p1` ↔ `p3` | tối | thiếu lục | 12,09 | H-16 |
| `p1` ↔ `p3` | tối | thiếu đỏ | 14,24 | H-16 |
| `p2` ↔ `risk-3` | tối | mắt thường | 13,30 | H-17 |
| `p2` ↔ `risk-3` | tối | thiếu lục | 13,51 | H-17 |

Giá trị đề nghị (`risk-3` `#e0a28c` ở cả hai chủ đề, cùng lúc với `p3` tối `#8d8182`) đo trên bản sao cho 0 phép trượt, số thấp nhất
15,07; chờ Tiến chọn ở mục N-02 của `DESIGN.md`.

Số vi phạm của `node scripts/check-design.mjs` (đủ bảy luật) trên mã ở commit `a528db7`, chạy ngày 14/12/2026:

| Luật | Số vi phạm |
|---|---:|
| D-COLOR | 284 |
| D-SPACE | 15 |
| D-TYPE | 173 |
| D-RADIUS | 19 |
| D-TITLE | 0 |
| D-MOTION | 30 |
| D-PRIO | 98 |

## 3. Thử tay chủ đề, bản in và trang mẫu (laptop demo)

1. Mở cửa sổ ẩn danh, vào `http://127.0.0.1:3000/`: khung đầu đã tối, không chớp trắng.
2. Bấm nút đổi chủ đề ở thanh trên: đổi trong chớp mắt, bản đồ giữ nguyên khung nhìn và ca đang chọn; tải lại vẫn giữ.
3. Vào `/gui-yeu-cau` với hệ điều hành ở chế độ sáng rồi tối: trang theo hệ điều hành, kể cả khi bước 2 đã chọn tối ở bàn trực.
4. Ở chủ đề tối, mở `/bao-cao`, bấm in (Ctrl+P): bản xem trước nền trắng, chữ mực, có neo nhật ký (số thứ tự, mã băm bản ghi cuối chuỗi, thời điểm lấy neo) và thời điểm in ở dòng riêng; thêm một bản ghi vào nhật ký rồi in lại báo cáo cũ: neo không đổi.
5. Bật giảm chuyển động của hệ điều hành: mở hộp xác nhận, đổi chủ đề, mở atlas; không có gì trượt hay tự vẽ.
6. Bật tương phản cao của Windows: ca P1 vẫn có ký hiệu và chữ riêng.
7. Chạy `CUUNAN_SHOW_DESIGN_GALLERY=1 pnpm dev`, mở `/he-thiet-ke`: đủ thành phần ở mọi trạng thái, hai chủ đề cạnh nhau. Tắt cờ thì
   trang trả 404.
8. Rút mạng, mở lần lượt mọi màn và `/ca-nuoc`: phông, biểu tượng, bản đồ atlas vẫn đúng.
9. Việc sẽ làm ở buổi diễn tập 03–07/01: mở bàn trực trên máy chiếu hội trường ở cả hai chủ đề và so độ đọc (nền tối độ bão hòa thấp thường bạc màu trên máy chiếu). Chủ đề dùng cho buổi Chung kết 08/01/2027 do Chủ F41 (Tiến) quyết sau, phần thiết kế; kết quả ghi vào runbook.

| Phép đo | Kết quả | Máy, ngày |
|---|---|---|
| Thời gian màu DOM đổi xong (ca "toggle is fast and keeps incidents") | | |
| Thời gian bản đồ phát sự kiện `idle` sau khi đổi chủ đề | | |
| Số khung nền sáng trước khung tối khi mở bàn trực | | |
| Thời gian chạy `pnpm design:check` trên CI | | |

## 4. Dựng atlas (một lần, cần mạng; trong `backend/`)

```bash
uv sync --extra atlas-build
uv run python ../data/tools/atlas/build_atlas.py --sources ../data/tools/atlas/sources.toml --out ../web/src/design/atlas
uv run python ../data/tools/atlas/build_atlas.py --sources ../data/tools/atlas/sources.toml --out ../web/src/design/atlas
git -C .. status --short web/src/design/atlas    # lần dựng thứ hai không đổi tệp nào (AC-F41-29)
uv run pytest -q tests/test_atlas_build.py::test_committed_atlas_complete
```

| Phép đo | Kết quả | Ngày, mã commit |
|---|---|---|
| Dung lượng `vn34.json` sau nén | | |
| Số tỉnh, số quần đảo, số đảo trong danh sách kiểm còn sau làm gọn | | |
| Thời gian dựng | | |
