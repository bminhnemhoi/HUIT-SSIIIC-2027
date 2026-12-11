# Hợp đồng: định dạng gói vùng trên đĩa và bộ nạp (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/locale/loader.py`, `backend/src/cuunan/locale/components.py`

## 1. Thư mục

```text
data/locales/<mã>/<phiên bản>/
  pack.json                         bảng kê (data-model.md mục 2.1)
  normalizer.<thẻ>.json             một tệp cho mỗi thành phần theo ngôn ngữ
  life_keywords.<thẻ>.json
  …
  admin_tree.json                   thành phần theo nước
  admin_tree.units.json             dữ liệu của cây (khi provider = table); ghi trong data_files
  data_rules.json
  LICENSES.md                       nguồn và giấy phép của từng tệp dữ liệu, sinh từ data_files
```

Tên tệp không có trong bảng kê thì bộ nạp bỏ qua và cảnh báo; tệp có trong bảng kê mà thiếu thì từ chối cả gói.

## 2. Ví dụ bảng kê (rút gọn, gói `VN` phiên bản 1)

```json
{
  "schema": "cuunan.locale/1",
  "code": "VN",
  "version": "1",
  "kind": "operational",
  "name": "Việt Nam",
  "default_language": "vi-VN",
  "languages": ["vi-VN"],
  "components": [
    {"kind": "abbreviations", "language": "vi-VN", "name": "abbreviations", "path": "abbreviations.vi-VN.json",
     "sha256": "…", "needs_partner_approval": true, "authored_by": "cuunan-locale build-vn"},
    {"kind": "territory", "language": null, "name": "territory", "path": "territory.json",
     "sha256": "…", "needs_partner_approval": false, "authored_by": "cuunan-locale build-vn"}
  ],
  "data_files": [],
  "built_at": "2027-02-01T09:00:00+07:00",
  "built_by": "cuunan-locale build-vn"
}
```

## 3. Ví dụ thành phần

`life_keywords.vi-VN.json` (rút gọn): khóa là giá trị của `Hazard`, `Vulnerable`; mỗi mẫu giữ nguyên chuỗi và cờ của hằng số cũ (hai mẫu dưới có ở
`extraction/rules.py`); bộ nạp ghép danh sách mẫu của một mã bằng đúng cách của hàm `_rx` (`(?:p1)|(?:p2)…`).

```json
{
  "hazards": {"nuoc_dang": [{"re": "\\bnuoc da (len|ngap|vo|vao|toi|tran)\\b", "flags": []}]},
  "vulnerable": {"tre_so_sinh": [{"re": "\\bso sinh\\b", "flags": []}]},
  "life_words": [{"re": "\\bsos\\b", "flags": []}]
}
```

`emergency.json` gói `ID` mô phỏng:

```json
{"primary": "112", "others": [{"number": "113", "label": {"id-ID": "Pemadam kebakaran"}}]}
```

`data_rules.json` gói `VN` phiên bản 1:

```json
{
  "cross_border": "redacted_only",
  "residency": "not_required",
  "legal_basis": [{"purpose": "tiep_nhan", "text": {"vi-VN": "…"}, "reference": "Luật 91/2025/QH15; Nghị định 356/2025"}],
  "reviewed_by": "theo đánh giá tác động của F28"
}
```

Ví dụ chỉ minh họa hình dạng; nội dung thật của gói `VN` sinh bằng công cụ (contracts/locale-cli.md mục 1).

## 4. Mã băm

- Chuẩn hóa JSON: khóa sắp xếp, phân cách `,` và `:` không khoảng trắng, UTF-8, không xuống dòng cuối, số nguyên không có `.0`.
- `sha256` của thành phần = SHA-256 của tệp sau chuẩn hóa. Bộ nạp đọc tệp, chuẩn hóa, băm, so với bảng kê.
- `sha256` của gói = SHA-256 của bảng kê sau chuẩn hóa, bỏ trường `built_at`.
- Cùng quy tắc với bảng kê bản phát hành của F37; hàm `canonical_json` dùng chung (`backend/src/cuunan/locale/hashing.py`, F37 nhập lại).

## 5. Trình tự nạp

1. Đọc `pack.json`, kiểm lược đồ `LocalePack`.
2. Với mỗi thành phần: kiểm đường dẫn (không `..`, nằm trong thư mục gói), đọc, băm, so; kiểm lược đồ nội dung theo `kind`.
3. Kiểm từng `data_files`: tồn tại, băm khớp, giấy phép hợp lệ (data-model.md mục 2.3).
4. Biên dịch mẫu và kiểm an toàn (research.md R-05): lượng từ lồng, ngân sách thời gian `LOCALE_REGEX_BUDGET_MS` trên
   `backend/tests/locale/fixtures/adversarial.txt` (tệp được đóng gói cùng mã, không phải trong gói).
5. Kiểm chéo: đủ thành phần cho mỗi ngôn ngữ; `templates` (khe, độ dài theo `sms_encoding`, dòng cuối, mã mẫu); `ui_strings` cùng tập khóa;
   `channels` hợp `kind`; `timezones` có trong IANA; `territory` chứa mọi `centroid` của cây.
6. Kiểm loại (khi dựng `LocaleRuntime` để chạy): `test` chỉ nạp được khi biến môi trường `PYTEST_CURRENT_TEST` có mặt; `simulated` chỉ khi
   `run_mode == drill` hay trong trình phát lại. Nạp gói để duyệt (`POST /api/admin/locale/packs`) và chạy cổng dùng bước 1–5 cho mọi loại, như
   `cuunan-locale validate --allow-kind`, và không dựng `LocaleRuntime` để chạy.
7. Dựng `LocaleRuntime`.

Bất kỳ bước nào lỗi: không dựng gì, trả danh sách lỗi; hệ thống giữ gói đang chạy.

## 6. Lỗi của bộ nạp

| Mã | Khi nào |
|---|---|
| `PACK_SCHEMA` | `pack.json` sai lược đồ |
| `COMPONENT_MISSING` | Tệp thành phần thiếu, hay thiếu loại bắt buộc cho một ngôn ngữ |
| `COMPONENT_HASH` | Mã băm không khớp |
| `COMPONENT_SCHEMA` | Nội dung sai lược đồ của loại |
| `PATH_UNSAFE` | Đường dẫn ra ngoài thư mục gói |
| `REGEX_INVALID` | Mẫu không biên dịch được |
| `REGEX_UNSAFE` | Lượng từ lồng không giới hạn, hay vượt ngân sách thời gian |
| `TEMPLATE_SLOTS` | Khe của `body` và `sms` khác nhau |
| `TEMPLATE_SMS_LENGTH` | Bản tin nhắn ngắn vượt giới hạn của bảng mã |
| `TEMPLATE_FOOTER` | Dòng cuối thiếu nhãn tin tự động hay khe `{emergency}` |
| `UI_KEYS_MISMATCH` | Tập khóa chuỗi giao diện khác ngôn ngữ mặc định |
| `CHANNEL_UNKNOWN` | Kênh không có trong `Channel`, hay bộ nối `real` trong gói không vận hành |
| `TIMEZONE_UNKNOWN` | Múi giờ không có trong IANA |
| `LICENSE_REJECTED` | Tệp dữ liệu có giấy phép bị cấm hay không rõ |
| `KIND_NOT_ALLOWED` | Gói `test` ngoài kiểm thử, gói `simulated` ngoài phòng diễn tập |
| `COUNTRY_SWITCH` | Mã nước khác gói đang chạy khi kho có sự vụ mở |
