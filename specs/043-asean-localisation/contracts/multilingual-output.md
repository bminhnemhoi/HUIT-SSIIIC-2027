# Hợp đồng: đầu ra đa ngôn ngữ — mẫu tin, tin nhắn ngắn, CAP, báo cáo, chuỗi giao diện (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/comms/templates.py`, `backend/src/cuunan/locale/sms.py`,
`backend/src/cuunan/reports/cap.py`, `backend/src/cuunan/reports/sitrep.py`, `web/src/i18n/`, `web/scripts/gen-locale.mjs`

## 1. Chọn ngôn ngữ cho tin gửi người dân

```text
ngôn ngữ = ContactLanguage(contact_ref).language nếu có và thuộc gói, không thì default_language
bản = templates[ngôn ngữ].items[mã mẫu] nếu có và đã duyệt cho mã băm hiện tại
      không thì templates[default_language].items[mã mẫu] nếu đã duyệt → ghi LOCALE:TEMPLATE_FALLBACK
      không thì không gửi tự động; POL-002 trả HOI_NGUOI
nội dung = bản.body (kênh web, Zalo) hay bản.sms (kênh SMS), điền khe, nối dòng cuối của cùng ngôn ngữ với {emergency} = emergency.primary
```

`CitizenMessage.language` ghi ngôn ngữ đã dùng (data-model.md mục 3). Không có nhánh nào gọi mô hình ngôn ngữ.

## 2. Độ dài tin nhắn ngắn

| `sms_encoding` | Ký tự cho phép | Giới hạn một tin | Cách đếm |
|---|---|---|---|
| `ascii` | ASCII in được | 160 | 1 ký tự = 1 (quy tắc của F16 cho `vi-VN`) |
| `gsm7` | Bảng mặc định GSM 03.38 và bảng mở rộng | 160 | Ký tự mở rộng (`^ { } \ [ ~ ] \| €`) tính 2 |
| `ucs2` | Mọi ký tự trong mặt phẳng đa ngôn ngữ cơ bản | 70 | 1 đơn vị UTF-16 = 1; ký tự ngoài mặt phẳng tính 2 |

Bộ nạp điền khe dài nhất đã khai báo (mã phiếu 6 ký tự, `eta` 3 chữ số, như F16), cộng dòng cuối (bản `sms`), đếm, từ chối khi vượt
(`TEMPLATE_SMS_LENGTH`). Ký tự ngoài bảng mã khai báo cũng là lỗi. `locale/sms.py` chứa hai bảng GSM 03.38 và hàm `sms_units(text, encoding)`.

## 3. Cảnh báo CAP

- `build_cap` nhận `LocaleRuntime`; với mỗi thẻ trong `cap.languages` (mặc định `languages` của gói) sinh một `<info>`: `<language>` = thẻ;
  `<category>`, `<event>`, `<urgency>`, `<severity>`, `<certainty>`, `<area>` giống nhau giữa các khối; `<headline>`, `<description>`,
  `<instruction>`, `<senderName>` lấy từ `report_strings` của thẻ đó và `cap.sender_name`.
- Gói `VN` phiên bản 1 cho đúng một khối `vi-VN` như hôm nay (`reports/cap.py:67`); kiểm thử so XML trước và sau khi tách (bỏ `<sent>`, `<identifier>`).
- F36 ký cả `<alert>`, không cần đổi.

## 4. Báo cáo tình hình

- `sitrep_text(n, area, runtime, language)`: `language` = tùy chọn ngôn ngữ của tài khoản người xuất, không thì `default_language`.
- Nhãn nhóm dễ tổn thương (`_VUL_VI` hôm nay) và tiêu chí xếp mức (`CRITERIA_VI`) đọc từ `report_strings`; giờ theo `timezones` của tỉnh của báo
  cáo và `formats` của ngôn ngữ; đầu báo cáo ghi múi giờ.
- Gói `VN`: văn bản báo cáo trên S1 giống từng ký tự trước khi tách.

## 5. Chuỗi giao diện web

- Tệp nguồn: thành phần `ui_strings.<thẻ>.json` của gói, cây khóa có chấm, giá trị theo cú pháp ICU MessageFormat. Khóa `public.*` cho trang công
  khai (cần đối tác duyệt), `console.*` cho bàn trực, `vocab.*` cho nhãn mã nghiệp vụ (thay `web/src/lib/vocab.ts`), `footer_marker` cho nhãn tin tự
  động.
- `pnpm gen:locale` (`web/scripts/gen-locale.mjs`): đọc `CUUNAN_LOCALE_PACK`, chép `ui_strings.*.json` vào `web/messages/<thẻ>.json`, ghi
  `web/messages/pack.json` `{short_id, sha256, languages, default_language}`. `pnpm build` chạy `gen:locale` trước, cạnh `scripts/copy-maplibre-worker.mjs` đã có.
- `web/src/i18n/request.ts` (next-intl, không định tuyến theo ngôn ngữ): ngôn ngữ = cookie `cuunan_lang` nếu thuộc `languages`, không thì
  `default_language`; múi giờ mặc định = `timezones.default`.
- `web/src/lib/format.ts`: hàm định dạng nhận `{locale, timeZone}`; `timeZone` của sự vụ lấy theo mã tỉnh của sự vụ qua `timezones.by_level1`
  (gửi kèm trong `/api/locale` dưới khóa `timezones`).
- Bộ chọn ngôn ngữ đặt cookie và tải lại trang; chỉ hiện khi `languages` có hơn một phần tử.

## 6. Chặn chuỗi viết cứng

| Lớp | Cách | Đỏ khi |
|---|---|---|
| Tĩnh | Luật `react/jsx-no-literals` (cấu hình `noStrings: true`, `allowedStrings` là ký hiệu như `·`, `—`, `/`) cho `web/src/app/**` và `web/src/components/**` | Có chữ viết thẳng trong JSX |
| Tĩnh | Kiểm thử `backend/tests/locale/test_no_vn_literals.py`: quét `backend/src/cuunan/**/*.py` (trừ `locale/extract_vn.py`, chú thích, chuỗi tài liệu) tìm chuỗi có chữ tiếng Việt có dấu, so với danh sách cho phép (nhật ký và `reason_vi` cho cơ quan Việt Nam) | Chuỗi mới có chữ tiếng Việt ngoài danh sách |
| Chạy | Playwright `web/e2e/locale-pseudo.spec.ts` với gói `XA` (`vi-XA`): duyệt mọi màn trong danh sách đường dẫn, lấy mọi nút chữ hiển thị, bỏ giá trị dữ liệu (khớp mẫu mã phiếu, số, tên đơn vị của gói thử) | Có nút chữ không nằm trong `⟦ ⟧` |
| Chạy | Kiểm thử `backend/tests/locale/test_hardcode_sweep.py`: kịch bản thử 10 tin với gói `XA`, tìm `112`, `+84`, `Asia/Ho_Chi_Minh`, `vi-VN` và 30 từ tiếng Việt thường gặp trong tin gửi, CAP, báo cáo, phản hồi API (research.md R-23) | Thấy một chuỗi |
| Chạy | Ảnh chụp ở 390, 768, 1440 px với `vi-XA` (chuỗi dài hơn 40%) cho các màn của F41 | Chữ tràn hay chồng (soát bằng mắt khi đổi giao diện) |
