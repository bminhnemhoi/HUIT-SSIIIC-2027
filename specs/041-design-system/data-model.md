# Mô hình dữ liệu (Data Model): F41 — Hệ thiết kế và tệp DESIGN.md

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

F41 không có thực thể nghiệp vụ, không thêm trạng thái sự vụ và không ghi nhật ký quyết định. Dữ liệu của F41 là các tệp cấu
hình hình thức (token, cặp tương phản, danh sách ngoại lệ), một tệp dữ liệu mô phỏng tĩnh nhỏ cho cấp độ rủi ro theo tỉnh của kịch
bản (không có điểm đọc ở máy chủ), và tệp atlas đã dựng. Mọi giá trị màu dưới đây là **tên token**; giá trị cụ thể do Tiến chốt trong `DESIGN.md` (spec mục
Clarifications), trừ chủ đề sáng đã có trong mã.

## 1. Giá trị liệt kê đã có mà F41 gán hình thức

| Hợp đồng | Giá trị | Nơi định nghĩa |
|---|---|---|
| Mức ưu tiên | `P1`, `CHO_NGUOI_DUYET`, `P2`, `P3` | F01 (`backend/src/cuunan/domain/`) |
| Nguồn kết quả | `live`, `cached`, `rules`; `drill` `[GĐ2+]` (F35, `ResultSource.DRILL`) | F01, F35 |
| Chế độ vận hành | `ONLINE`, `DEGRADED`, `OFFLINE` | F19 |
| Trạng thái hộ | `chua_ro`, `mat_lien_lac`, `o_lai_an_toan`, `da_so_tan`, `can_ho_tro`, `da_kiem_tra` | F38 (data-model mục 2.2) |
| Lớp độ sâu | `duoi_0_5m`, `0_5_1m`, `1_2m`, `tren_2m` | F22 (`data/reference/flood_zones.geojson`), F40 dùng lại |
| Điểm nguy cơ theo xã | số trong [0, 1] | F22 (`CommuneRiskEntry`) |
| Cấp độ rủi ro theo tỉnh | loại thiên tai (`hazard`, theo Quyết định 18/2021) và số nguyên 1–5, không có cấp 0 | mục 5 của tệp này (mới) |

Bộ kiểm đồng bộ (T014) đọc danh sách giá trị từ `web/src/lib/vocab.ts` và báo nếu một giá trị thiếu token.

## 2. Tệp token gốc `web/src/design/tokens.json`

### 2.1 Cấu trúc

Tệp theo định dạng của nhóm cộng đồng W3C về Design Tokens (research.md R-01): mỗi token có `$type`, `$value`, `$description`; phần
riêng của dự án đặt dưới `$extensions.cuunan`, nên GĐ2+ đổi sang Style Dictionary mà không viết lại token. Chủ đề là các nhánh cấp
cao cùng tên token (`light`, `dark`; `print` tùy chọn; `outdoor` ở GĐ2+); token không theo chủ đề (khoảng cách, cỡ chữ, thời
lượng) nằm một lần ở nhánh `base`. Khóa gốc `$themes` liệt kê các chủ đề đang bật (`["light"]` lúc đầu, thêm `"dark"` khi Tiến
chốt chủ đề tối ở T043); lệnh dựng chỉ đòi giá trị cho các chủ đề trong danh sách này.

```json
{
  "$themes": ["light", "dark"],
  "light": {
    "color": {
      "priority": {
        "p1": {
          "$type": "color",
          "$value": "oklch(0.55 0.2 27)",
          "$description": "Ghim, nhãn và dòng sự vụ mức P1. Chỉ dùng cho mức ưu tiên.",
          "$extensions": {
            "cuunan": {
              "fallback": "#c4342c",
              "usage": ["PriorityMark", "PriorityPin", "queue row", "legend"],
              "decision": "H-01"
            }
          }
        }
      }
    }
  },
  "dark": { "color": { "priority": { "p1": { "$type": "color", "$value": "oklch(...)", "$extensions": { "cuunan": { "fallback": "#......", "decision": "H-02" } } } } } }
}
```

| Trường | Bắt buộc | Ràng buộc |
|---|---|---|
| `$type` | Có | `color`, `dimension`, `duration`, `cubicBezier`, `fontFamily`, `fontWeight`, `number`, `shadow` |
| `$description` | Có, ở nhánh `light` hoặc `base` | Tiếng Việt, nói nghĩa và giới hạn dùng; các nhánh chủ đề khác kế thừa |
| `$value` | Có | Màu: OKLCH; kích thước: `px` hoặc `rem`; thời lượng: `ms` |
| `$extensions.cuunan.fallback` | Có với màu OKLCH | `#rrggbb`; kiểm tương phản tính trên cả hai và lấy tỉ lệ thấp hơn |
| `$extensions.cuunan.usage` | Có, ở nhánh `light` hoặc `base` | Danh sách chỗ dùng; bộ kiểm đồng bộ so với `DESIGN.md` |
| `$extensions.cuunan.decision` | Có, ở mọi nhánh | Mã mục trong "Hướng đã chốt" (`H-NN`; nhánh sáng ghi mục nói bộ màu "sổ trực ban" đã có); không được trỏ tới mục "Chưa chốt" (AC-F41-09) |

Màu, bóng theo `$themes`: mọi chủ đề đang bật có cùng một bộ tên token; `print` tùy chọn (mặc định lấy `light`).

### 2.2 Danh mục token

Tên trong bảng là tên tiện ích sinh ra (`bg-<tên>`, `text-<tên>`, …). Cột "Hiện có" cho biết token đã có trong
`web/src/app/globals.css` ở commit d2cbf13.

| Nhóm | Token | Hiện có | Ghi chú |
|---|---|---|---|
| Nền, mặt | `background`, `panel`, `popover`, `chrome`, `chrome-foreground`, `chrome-muted`, `select`, `rule`, `rule-strong`, `input` | Có | Không nền lớn nào là `#000` hay `#fff` (AC-F41-20) |
| Chữ | `ink`, `ink-soft`, `foreground`, `primary-foreground` | Có | `foreground` là tên khác của `ink` cho thành phần shadcn |
| Nhấn | `primary`, `ring`, `accent`, `accent-foreground`, `secondary`, `muted`, `muted-foreground` | Có | Màu nhấn tối có độ bão hòa thấp hơn sáng (AC-F41-20) |
| Mức ưu tiên | `p1`, `p1-ink`, `p1-soft`, `review`, `review-ink`, `review-soft`, `p2`, `p2-ink`, `p2-soft`, `p3`, `p3-ink`, `p3-soft` | Có | Chỉ dùng trong thành phần hiển thị mức (AC-F41-13) |
| Trạng thái chung | `danger`, `danger-ink`, `danger-soft`, `warning`, `warning-ink`, `warning-soft`, `success`, `success-ink`, `success-soft`, `info`, `info-ink`, `info-soft` | Một phần (`destructive`, `ok`, `ok-soft`) | Mới: tách lỗi, cảnh báo, luật chặn khỏi màu mức ưu tiên; `destructive` giữ làm tên khác của `danger` cho shadcn; `ok` đổi thành `success` |
| Khẩn cấp | `emergency`, `emergency-foreground` | Không | Nút "Gọi 112" của trang công khai; không dùng màu P1 |
| Nguồn kết quả | `source-live`, `source-cached`, `source-rules`; `source-drill` `[GĐ2+]` | Không | Đi với kiểu viền riêng (đặc, liền, gạch) để đọc được ở thang xám; `source-drill` cho dải "DIỄN TẬP" và nguồn `drill` của F35 (`StatusBand`) |
| Chế độ | `mode-online`, `mode-degraded`, `mode-offline` và `-foreground` | Không | Thanh trên |
| Cấp độ rủi ro | `risk-1` … `risk-5` và `risk-<n>-ink` | Không | Theo tên màu QĐ 18/2021 Điều 4: xanh dương nhạt, vàng nhạt, da cam, đỏ, tím; không có cấp 0; nơi chưa có dữ liệu dùng `pattern-no-data` (họa tiết riêng) kèm chữ "chưa có dữ liệu", không tô màu cấp nào |
| Điểm nguy cơ xã | `hazard-1` … `hazard-5` | Không | Một sắc độ, không xanh lá (spec F22 FR-002) |
| Trạng thái hộ | `household-chua-ro`, `household-mat-lien-lac`, `household-o-lai-an-toan`, `household-da-so-tan`, `household-can-ho-tro`, `household-da-kiem-tra` | Không | Hai trạng thái chưa rõ không cùng họ màu với hai trạng thái an toàn (AC-F41-12) |
| Độ sâu nước | `water-duoi-0-5m`, `water-0-5-1m`, `water-1-2m`, `water-tren-2m`, `water-line` | Một phần (`MAP_COLORS.flood`, `floodLine`) | Dùng cho lớp vùng ngập (F22) và mặt nước sa bàn (F40) |
| Bản đồ | `map-paper`, `map-grid`, `map-grid-major`, `map-incident-none`, `map-team`, `map-route`, `map-label`, `map-halo` | Một phần (`MAP_COLORS`) | Chỉ xuất ra `tokens.ts` cho bản đồ |
| Họa tiết | `pattern-silent-stroke`, `pattern-silent-gap`, `pattern-silent-angle`; `pattern-no-data` | Không | Ô "vùng im lặng" của F38 tô gạch chéo; `pattern-no-data` cho tỉnh chưa có dữ liệu trên atlas, khác họa tiết vùng im lặng, luôn đi kèm chữ |
| Tiêu điểm | `focus-ring`, `focus-ring-width`, `focus-ring-offset` | Một phần (`ring`, 2 px) | Tương phản ≥ 3:1 với nền kề (AC-F41-15) |
| Chữ | `font-sans`, `font-second`, `font-mono`; `text-ui-xs` 0,75 rem, `text-ui-sm` 0,8125 rem, `text-ui-base` 0,875 rem, `text-ui-md` 0,9375 rem, `text-ui-lg` 1,0625 rem, `text-ui-xl` 1,25 rem, `text-ui-2xl` 1,5 rem, `text-ui-3xl` 1,875 rem; `leading-tight` 1,25, `leading-base` 1,45, `leading-vi-display` 1,3 | Một phần (phông, cỡ gốc 0,875 rem) | Tên `text-ui-*` không trùng tiện ích mặc định của Tailwind (`text-sm` 14 px, `text-base` 16 px, `text-lg` 18 px) mà mã và thành phần shadcn đang dùng (`text-sm` ×14, `text-base` ×10, `text-lg` ×5 ở 3b461f6), nên T011 không đổi cỡ phần tử đang có; giá trị bằng rem để chữ theo cỡ người dùng đặt trong trình duyệt; 111 cỡ chữ tùy ý trong mã quy về thang này (T020); `font-second` chờ Tiến chốt |
| Khoảng cách | `space-1` 4, `space-2` 8, `space-3` 12, `space-4` 16, `space-6` 24, `space-8` 32 (px) | Theo thang mặc định của Tailwind | D-SPACE chỉ bắt giá trị tùy ý (`p-[13px]`); các bậc chuẩn của Tailwind, kể cả 0,5, 1,5, 2,5 (156 lớp ở 3b461f6, ví dụ `py-1.5` ×38, `gap-1.5` ×31, `px-2.5` ×14), được phép; sáu bậc ở cột token là thang cho giá trị tùy ý quy về (T020) |
| Bo góc | `radius-frame` 18 px, `radius-control` 8 px, `radius-full` (H-05, luật nền số 3 của `DESIGN.md`); `radius-sm`, `radius-md`, `radius-lg` giữ tên cũ và trỏ về `radius-control` | Có (`--radius` 0,375 rem) | 15 giá trị điểm ảnh tùy ý quy về thang này (T020) |
| Bóng | `shadow-float` cho khối nổi (H-07, luật nền số 4); `shadow-raised`, `shadow-overlay` | Không | Chủ đề tối dùng mặt sáng hơn và viền thay cho bóng |
| Chuyển động | `duration-fast` 120 ms, `duration-base` 160 ms, `duration-slow` 240 ms, `duration-theme` 200 ms; `ease-out` `cubic-bezier(0.23, 1, 0.32, 1)`, `ease-in-out` `cubic-bezier(0.77, 0, 0.175, 1)` | Không | Giá trị là đề xuất ban đầu, Tiến chốt; giảm chuyển động: mọi thời lượng ≤ 150 ms (AC-F41-04) |

### 2.3 Đầu ra sinh từ tệp gốc

| Tệp | Nội dung | Ai dùng |
|---|---|---|
| `web/src/app/tokens.css` | `:root { … }` (sáng), `.dark { … }`, `@media print { :root, .dark { … } }`, `@media (forced-colors: active) { … }`; mỗi màu ghi `--x: <fallback>; --x: <oklch>;` để trình duyệt cũ dùng dự phòng | `globals.css` |
| `web/src/design/tokens.ts` | `export const TOKENS = { light: {...}, dark: {...} } as const` chỉ gồm màu bản đồ, màu mức, độ sâu, trạng thái hộ, cấp độ rủi ro, điểm nguy cơ, họa tiết; giá trị là chuỗi `#rrggbb` | `components/map/`, `components/sandbox/`, atlas |

Hai tệp sinh có dòng đầu "Tệp sinh tự động từ tokens.json, không sửa tay" và được commit. CI dựng lại rồi so: khác nhau là đỏ.

## 3. Tệp kiểm

### 3.1 `web/src/design/contrast-pairs.json`

```json
[
  { "fg": "ink", "bg": "background", "kind": "text", "themes": ["light", "dark", "print"] },
  { "fg": "p1-ink", "bg": "p1-soft", "kind": "text", "themes": ["light", "dark"] },
  { "fg": "focus-ring", "bg": "panel", "kind": "ui", "themes": ["light", "dark"] }
]
```

| Trường | Ràng buộc |
|---|---|
| `fg`, `bg` | Tên token có trong `tokens.json` |
| `kind` | `text` (≥ 4,5:1), `large` (≥ 3:1), `ui` (≥ 3:1); GĐ2+ chủ đề `outdoor`: `text` ≥ 7:1, `ui` ≥ 4,5:1 (AC-F41-33) |
| `themes` | Tập con của chủ đề có trong tệp token |

Bộ kiểm còn tự sinh các phép đo khác biệt màu (mục 3.3), không cần khai báo.

### 3.2 `web/src/design/design-allowlist.json`

```json
{
  "D-COLOR": [{ "path": "web/src/app/layout.tsx", "line_contains": "themeColor", "reason": "…", "design_md": "X-03" }],
  "D-PRIO":  [{ "path": "web/src/components/console/queue.tsx", "reason": "Bộ lọc theo mức ưu tiên" }]
}
```

Mỗi dòng phải có `reason` và (trừ `D-PRIO`) mã mục ngoại lệ `X-NN` trong mục "Ngoại lệ" của `DESIGN.md` (tiền tố `X`, để không lẫn với `N-NN` của mục "Chưa chốt"); dòng thiếu lý do làm bộ kiểm đỏ. `D-PRIO`
liệt kê **tệp được phép** dùng token mức ưu tiên (thành phần nhãn mức, ghim, dòng sự vụ, chú giải, bộ lọc mức).

### 3.3 Phép đo khác biệt màu (SC-003)

| Tập cặp | Chủ đề | Mô phỏng | Ngưỡng |
|---|---|---|---|
| Mọi cặp (`p1`, `review`, `p2`, `p3`) × (`risk-1` … `risk-5`) | sáng, tối | không, thiếu sắc tố lục, thiếu sắc tố đỏ | CIEDE2000 ≥ 15 `[Mục tiêu]` |
| `p1` với `review`, `p3` | sáng, tối | như trên | ≥ 15 `[Mục tiêu]` |
| `p1` với `p2` | sáng, tối | như trên | ≥ 10 `[Mục tiêu]`, cộng hình dạng và chữ riêng (AC-F41-10) |
| `risk-n` với `risk-(n+1)` | sáng, tối | như trên | ≥ 15 `[Mục tiêu]` |
| `household-chua-ro`, `household-mat-lien-lac` với `household-o-lai-an-toan`, `household-da-so-tan` | sáng, tối | như trên | ≥ 15 `[Mục tiêu]` và khác họ sắc (chênh sắc độ OKLCH ≥ 60°) |
| `water-*` với nền `map-paper` | sáng, tối | không | tương phản ≥ 3:1 với ranh vùng (`water-line`) |

## 4. Lựa chọn chủ đề trên máy

| Khóa | Giá trị | Nơi lưu | Mặc định khi không có hoặc không đọc được |
|---|---|---|---|
| `theme.console` | `dark`, `light` (GĐ2+: thêm `outdoor`) | `localStorage` của trình duyệt | `dark` |
| `theme.public` | Chỗ giữ; GĐ1 không ghi, đoạn mã chặn không đọc | `localStorage` của trình duyệt | Theo `prefers-color-scheme`, không có thì `light` |

Trang công khai (đường dẫn bắt đầu bằng một tiền tố trong `PUBLIC_PATH_PREFIXES`, tệp `web/src/design/public-paths.json`) luôn theo
hệ điều hành, bỏ qua lựa chọn đã lưu ở `theme.console`: cùng một máy mở bàn trực chọn tối và `/gui-yeu-cau` vẫn theo hệ điều hành.

Không phải dữ liệu cá nhân, không gửi về máy chủ (spec mục Dữ liệu cá nhân).

## 5. Tệp mới `province-risk.json` (cấp độ rủi ro theo tỉnh)

Cấp độ rủi ro thiên tai theo tỉnh của một kịch bản, cho màn atlas (AC-F41-30). Đây là **dữ liệu mô phỏng** đi kèm kịch bản, không
phải bản tin cảnh báo thật; khác với điểm nguy cơ 0–1 theo xã của F22. Quyết định 18/2021/QĐ-TTg phân cấp độ rủi ro **theo từng
loại thiên tai**, 5 cấp, không có cấp 0, nên mỗi dòng mang loại thiên tai và cấp chỉ nhận 1–5.

Tệp: `web/src/design/atlas/province-risk.json`, một tệp tĩnh trong `web/` (chọn thay cho điểm đọc ở máy chủ; Tiến, chủ spec,
11/12). Không có mô hình Pydantic và không có điểm đọc `GET /api/reference/...`. Khi GĐ2+ có bản tin thật, hợp đồng thuộc F22 hoặc
F26 và F41 chỉ đọc lại.

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `scenario_id` | `str` | Trùng mã kịch bản trong `scenario.json` |
| `version` | `str` | Khác rỗng |
| `kind` | `"mo_phong"` | GĐ1 chỉ có dữ liệu mô phỏng; GĐ2+ thêm `ban_tin` khi có bộ nối bản tin thật |
| `source` | `str` | Ví dụ "tổng hợp của đội theo diễn biến công khai" |
| `attribution` | `str` | Câu hiện trên giao diện |
| `data_time` | `str` (ISO 8601) | Có múi giờ |
| `entries` | `list` | Cặp (`province_code`, `hazard`) không trùng |

Mỗi dòng của `entries`: `province_code: str` (mã tỉnh sau sáp nhập, thuộc danh sách 34 mã của `vn34.json`), `hazard: str` (loại thiên
tai theo Quyết định 18/2021; danh sách mã đóng nằm ở `web/src/lib/vocab.ts`, Vai E chốt cùng T073), `level: int` (1–5).

Bộ nạp (`web/src/components/atlas/province-risk.ts`, T074) trả một trong ba trạng thái, đặt tên theo F22:

| Trạng thái | Khi nào | Atlas hiển thị |
|---|---|---|
| `ok` | Tệp hợp lệ, có ít nhất một dòng | Tỉnh có dòng tô theo `level`, ghi "cấp độ rủi ro do {loại thiên tai}"; tỉnh không có dòng mang họa tiết `pattern-no-data` kèm chữ "chưa có dữ liệu" |
| `khong_co` | Kịch bản không có tệp hoặc không có dòng | Không tô tỉnh nào; câu "Kịch bản này chưa có cấp độ rủi ro theo tỉnh" |
| `tu_choi` | Tệp có một dòng sai (mã ngoài danh sách, `level` ngoài 1–5, `hazard` ngoài danh sách, cặp trùng) | Từ chối cả tệp (cùng cách của F22), không tô tỉnh nào, hiện `reason_vi` |

Tỉnh không có dòng nghĩa là "chưa có dữ liệu", không phải "an toàn" và không phải một cấp nào (F22 FR-018: "Chưa có tin báo — không
có nghĩa là an toàn"). Mỗi lần atlas tô theo một loại thiên tai; kịch bản S1 có một loại. Hợp đồng: `contracts/province-risk-data.md`.

## 6. Tệp atlas

### 6.1 Nguồn dựng `data/tools/atlas/sources.toml`

| Khóa | Ý nghĩa |
|---|---|
| `[[layer]] name, url, sha256, license, attribution` | Mỗi lớp nguồn (ranh giới tỉnh cũ, hai quần đảo nếu tách nguồn) |
| `allowed_licenses` | Danh sách giấy phép cho phép đóng gói; lớp ngoài danh sách làm script dừng (AC-F41-29) |
| `merge_table` | Đường dẫn bảng gộp 63 → 34 đơn vị (từ cơ sở dữ liệu tỉnh thành MIT đã dùng trong dự án) |

### 6.2 `data/tools/atlas/islands_checklist.json`

Danh sách đảo ven bờ phải còn sau bước làm gọn nét: `[{ "name": "...", "province_code": "...", "lon": 0.0, "lat": 0.0 }]`.
Vai E lập danh sách tối thiểu 10 đảo, có các đảo có người ở và các huyện đảo; kiểm thử T067 đối chiếu từng điểm với hình đã
dựng.

### 6.3 Đầu ra `web/src/design/atlas/vn34.json`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `version` | `str` | Mã kiểm sha256 của nội dung, không có dấu thời gian |
| `projection` | `str` | Phép chiếu và khung, ví dụ "Mercator, khung 102°–118° Đ, 6°–24° B" |
| `viewBox` | `[number, number, number, number]` | |
| `provinces` | `list` | Đúng 34 phần tử: `code`, `name`, `path` (chuỗi đường SVG), `label` `[x, y]` |
| `archipelagos` | `list` | Đúng 2 phần tử: Hoàng Sa (`province_code` của Đà Nẵng), Trường Sa (`province_code` của Khánh Hòa); `path`, `label` |
| `sea_labels` | `list` | Có "Biển Đông" |
| `sources` | `list` | Tên lớp, giấy phép, câu ghi nguồn, sha256 của tệp nguồn |

`web/src/design/atlas/SOURCES.md` chép bảng `sources` dưới dạng văn bản đọc được. Tệp ≤ 400 KB sau nén `[Mục tiêu]` (SC-007).

## 7. Nhật ký quyết định

F41 không sinh bản ghi nhật ký. Lựa chọn hình thức được ghi bằng lịch sử git và mục "Hướng đã chốt" của `DESIGN.md` (spec mục
Hành động có hậu quả).
