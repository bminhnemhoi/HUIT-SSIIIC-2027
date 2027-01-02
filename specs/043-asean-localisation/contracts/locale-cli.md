# Hợp đồng: dòng lệnh `cuunan-locale` và cờ của trình phát lại (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/locale/cli.py` (điểm vào `cuunan-locale` trong
`backend/pyproject.toml`)

Mọi lệnh chạy không cần mạng. Mã thoát: 0 thành công; 1 kiểm thất bại (in danh sách lỗi); 2 sai tham số. Thêm `--json` để in kết quả máy đọc.

## 1. `cuunan-locale build-vn --out data/locales/VN/1`

- Nhập các hằng số ở research.md R-02 và ghi gói `VN` phiên bản 1 (bảng kê và 19 thành phần).
- Chạy lại cho cùng mã băm (trường `built_at` không tính); lệnh in `short_id` và mã băm.
- `--check`: không ghi, chỉ so gói hiện có trên đĩa với gói sẽ sinh; khác thì mã thoát 1 và in thành phần khác. Dùng trong CI tới khi hằng số bị xóa
  khỏi mã (research.md R-04 bước c).

## 2. `cuunan-locale validate <thư mục gói>`

- Chạy trình tự nạp (contracts/locale-pack.md mục 5) không dựng `LocaleRuntime` dùng thật; in lỗi theo mã ở contracts/locale-pack.md mục 6.
- `--allow-kind simulated` để kiểm gói mô phỏng ngoài phòng diễn tập (chỉ kiểm, không chạy).

## 3. `cuunan-locale diff <gói A> <gói B>`

- In thành phần thêm, bớt, đổi mã băm; với thành phần đổi, in khác biệt theo khóa JSON (không in cả tệp). Dùng cho màn duyệt và cho người soạn.

## 4. `cuunan-locale gate --pack <thư mục> --lang <thẻ> [--release <mã bản phát hành>]`

- Chạy bộ ca `eval/cases/locale/<thẻ>/` bằng bộ khung của F24, hai lượt (research.md R-20): lượt 1 mô hình tắt; lượt 2 mô hình theo bản phát hành
  nếu bản đó có lời nhắc của ngôn ngữ.
- Ghi `eval/results/locale/<mã băm gói>/<thẻ>.json` và một dòng `LocaleGateResult` (khi có CSDL).
- In bảng: số ca, ca tính mạng và số nhận sàn P1, đầu ra qua lược đồ, tin ngoài mẫu, `passed`. Mã thoát 1 khi `passed = false`.

## 5. `cuunan-locale export-approvals --pack-code <mã> --out <tệp.jsonl>` và `import-approvals <tệp.jsonl>`

- `export`: mỗi `PartnerApproval` một dòng, kèm `ledger_seq` và `hash` của bản ghi `LOCALE:COMPONENT_APPROVED` (hay `APPROVAL_REVOKED`).
- `import`: kiểm mỗi dòng có bản ghi nhật ký tương ứng trong tệp nhật ký đi kèm (`--ledger <tệp>`), chuỗi băm hợp lệ; dòng không kiểm được thì bỏ và
  in lý do. Không bao giờ tạo duyệt mới.

## 6. `cuunan-locale import-f16-approvals --pack data/locales/VN/1`

- Chép `approved_by`, `approved_on` của mẫu F16 thành `PartnerApproval` với `source = f16_import` cho thành phần `templates` của gói `VN` phiên bản 1
  (research.md R-19, câu hỏi Q3). Chỉ chạy được một lần cho mỗi mã băm thành phần.

## 7. Cờ mới của `cuunan-replay`

| Cờ | Tác dụng |
|---|---|
| `--locale-pack <thư mục>` | Nạp gói này thay gói mặc định cho lần phát lại (được nạp cả gói `simulated`) |
| `--dump-decisions <tệp>` | Ghi mỗi bản ghi nhật ký thành một dòng JSON, bỏ `seq`, `at`, `prev_hash`, `hash`, `locale_pack` và mọi mã sinh ngẫu nhiên (`inc-…`, `msg-…` thay bằng thứ tự xuất hiện); sắp khóa |
| `--legacy-constants` | Chạy bằng hằng số trong mã thay vì gói (chỉ có tới khi hằng số bị xóa; dùng cho lớp 2 ở research.md R-04) |

Lớp 2 của research.md R-04:

```bash
uv run cuunan-replay --legacy-constants --dump-decisions ../tmp/s1-legacy.jsonl
uv run cuunan-replay --locale-pack ../data/locales/VN/1 --dump-decisions ../tmp/s1-pack.jsonl
cmp ../tmp/s1-legacy.jsonl ../tmp/s1-pack.jsonl
```
