# Hợp đồng: API nhật ký quyết định

**Tính năng**: F02 | **Mã**: `backend/src/cuunan/api/main.py` | **Kiểu phía web**: `web/src/lib/api/types.ts`
(`LedgerEntry` :139-151, `LedgerVerify` :272-277) | **Ngày**: 2026-12-10

Danh tính của bản demo đi qua hai tiêu đề `X-Actor-Id` và `X-Actor-Role` (`backend/src/cuunan/api/deps.py`).
Thiếu một trong hai thì trả 401. Mọi endpoint chạy cục bộ và không gọi ra ngoài.

## 1. `GET /api/ledger` (có, :226-231)

| Tham số | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `incident_id` | chuỗi, tùy chọn | — | Lọc theo sự vụ |
| `limit` | số nguyên từ 1 tới 5000 | 200 | Lấy `limit` bản ghi cuối; ngoài khoảng thì 422 |

- **200**: mảng `DecisionLogEntry` dạng JSON, theo `seq` tăng dần.
- Sau T004, mỗi phần tử có thêm `approver_id` và `inputs_hash`, có thể là `null`.
- Endpoint không đổi gì khác. Bàn trực dùng nó cho bảng 200 bản ghi gần nhất và cho dòng thời gian của sự vụ.

## 2. `GET /api/ledger/verify` (có, :234-239; đổi ở T015)

Kết quả hợp lệ (hiện có, giữ nguyên):

```json
{ "valid": true, "entries": 412, "head": "<64 hex>" }
```

Kết quả lỗi, hiện tại:

```json
{ "valid": false, "error": "chuỗi băm đứt tại dòng 50 (PLAN:DA_DUYET)" }
```

Kết quả lỗi sau T015. Khóa `error` giữ lại để bàn trực cũ vẫn hiển thị được:

```json
{ "valid": false, "error": "chuỗi băm đứt tại số thứ tự 50 (PLAN:DA_DUYET)",
  "broken_seq": 50, "reason": "hash_mismatch", "entries": 412 }
```

- Sau T015, endpoint kiểm trên kho lưu bền (đọc lại tệp hoặc bảng), không chỉ trên bản trong bộ nhớ. Vì vậy
  can thiệp vào kho được phát hiện mà không cần khởi động lại.
- `/health` (:90-108) dùng cùng phép kiểm và trả `ledger_valid`, `ledger_entries`. Thanh trạng thái của bàn trực
  (`web/src/components/app-header.tsx:132-142`) đọc hai trường này.

## 3. `GET /api/ledger/export` (mới, GĐ1, T035)

| Tham số | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `audience` | `noi_bo` \| `ben_ngoai` | `noi_bo` | Chuyển cho POL-006 qua hành động `XUAT_BAO_CAO`. POL-006 coi mọi giá trị khác `noi_bo` là ra ngoài (điểm xuất CAP gửi `cap_tren`; spec F18, data-model.md mục 1.1) |

| Tiêu đề | Bắt buộc | Ghi chú |
|---|---|---|
| `X-Actor-Id` | có | Thành `approver_id` của bản ghi `EXPORT` |
| `X-Actor-Role` | có | `ben_ngoai` cần `chi_huy`; `noi_bo` cần `chi_huy` hoặc `quan_tri` |

Phản hồi:

- **200** `application/x-ndjson`, trả theo luồng:
  - dòng đầu là tóm tắt (`data-model.md` mục 6);
  - các dòng sau là toàn bộ bản ghi từ `seq` 0, đúng như lưu;
  - không có trần số bản ghi;
  - tiêu đề `Content-Disposition: attachment; filename="nhat-ky-<head 12 ký tự>.jsonl"`.
- **403**: cổng chính sách chặn. Thân là `{ "detail": "<lý do tiếng Việt>", "rules": ["POL-006"] }`. Nhật ký có
  bản ghi `POLICY:CHAN`.
- **409**: chuỗi đang đứt. Không xuất, và thân phản hồi nêu `broken_seq`.

Tác dụng phụ: sau khi chốt `head`, endpoint ghi đúng một bản ghi `EXPORT` (tác nhân `human`, `approver_id`,
`audience`, `entries`, `head`, `to_seq`). Bản ghi này không nằm trong tệp vừa xuất.

`GET /api/learning/labels/export` (F37) dùng cùng quyền, cùng cách kiểm chuỗi và cùng hành động `EXPORT`, với `report` =
`nhan_van_hanh`: xem `specs/037-governed-learning-loop/contracts/learning-api.md` mục 2.

## 4. Lệnh dòng lệnh

| Lệnh | Giai đoạn | Kết quả |
|---|---|---|
| `uv run cuunan-replay --json` (trong `backend/`) | có | In `ledger_entries`, `ledger_valid`; GĐ1 thêm `ledger_violations` (T038) |
| `python tools/verify_ledger.py <tệp.jsonl> [--anchor SEQ:HASH]` | GĐ1, T036 | Mã thoát 0 và `hợp lệ · N bản ghi · đầu chuỗi <hash>`, hoặc mã thoát 1 và `chuỗi đứt tại seq K (<reason>)` |
