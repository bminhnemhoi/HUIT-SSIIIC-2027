# Hợp đồng tệp token và lệnh dựng

**Tính năng**: F41 · **Giai đoạn**: GĐ1 (gói có phiên bản ở GĐ2+) · **Tệp**: `web/src/design/tokens.json`,
`web/scripts/build-tokens.mjs`

## Lệnh

| Lệnh (trong `web/`) | Làm gì | Mã thoát |
|---|---|---|
| `pnpm tokens` | Đọc `tokens.json`, kiểm cấu trúc (data-model.md mục 2.1), ghi `src/app/tokens.css` và `src/design/tokens.ts` | 0 khi ghi xong; 1 khi tệp gốc sai cấu trúc |
| `pnpm tokens --check` | Dựng vào bộ nhớ và so với hai tệp đã commit | 0 khi trùng; 1 khi khác, in tên tệp và token lệch |

`pnpm dev` và `pnpm build` gọi `pnpm tokens` trước (cạnh `copy-maplibre-worker.mjs` đang có). CI chạy `pnpm tokens --check`.

## Quy tắc dựng

1. Thứ tự đầu ra cố định theo thứ tự khóa trong `tokens.json`; không ghi dấu thời gian; dựng hai lần cho cùng nội dung (AC-F41-06).
2. Mỗi màu OKLCH sinh hai dòng CSS: dự phòng sRGB trước, OKLCH sau.
3. Tên biến CSS: `--<tên token>`; tên tiện ích Tailwind lấy từ ánh xạ `@theme inline` trong `globals.css`.
4. `tokens.ts` chỉ xuất token có `$extensions.cuunan.usage` chứa một thành phần bản đồ (`map`, `sandbox`, `atlas`), giá trị `#rrggbb` (MapLibre
   đọc màu CSS cơ bản).
5. Token thiếu giá trị ở một chủ đề có trong `$themes`, thiếu `$extensions.cuunan.fallback` với màu OKLCH, hay `decision` trỏ tới mục "Chưa chốt"
   làm lệnh dừng với mã 1.

## Lỗi in ra

```text
tokens.json: color.priority.p1: thiếu giá trị "dark"
tokens.json: color.status.danger: "decision" trỏ tới N-02 (mục Chưa chốt)
```

## GĐ2+: gói `@cuunan/design-tokens`

- Gói nằm ở `packages/design-tokens/` trong không gian làm việc pnpm; nội dung là `tokens.json` cùng đầu ra dựng bằng Style
  Dictionary (research.md R-12).
- Phiên bản theo semver: thêm token là bản nhỏ, đổi giá trị là bản vá, đổi tên hay xóa token là bản lớn; mỗi bản có mục trong
  `CHANGELOG.md` của gói.
- Bàn trực, ứng dụng hiện trường và trung tâm tỉnh khai báo phụ thuộc vào gói, không chép giá trị (AC-F41-32).

## Kiểm thử

| Kiểm thử | AC |
|---|---|
| `web/scripts/build-tokens.test.mjs` (ca "generates css and ts", "one value drives css and map", "build is deterministic") | AC-F41-06 |
| `web/scripts/build-tokens.test.mjs` (ca "fails on missing theme value") | AC-F41-06, AC-F41-09 |
| `web/scripts/token-package.test.mjs` (GĐ2+) | AC-F41-32 |
