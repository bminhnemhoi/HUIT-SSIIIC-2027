# Mô hình dữ liệu (Phase 1): F43 — Bản địa hóa cho ASEAN

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mã mới nằm ở `backend/src/cuunan/locale/`. Gói vùng nằm ở `data/locales/<mã>/<phiên bản>/` (research.md R-03); gói thử `XA` ở
`backend/tests/locale/fixtures/XA/`. Màn quản trị ở `web/src/app/(console)/quan-tri/goi-vung/`. Mọi hợp đồng kế thừa `Strict` (`extra="forbid"`,
đóng băng) như hợp đồng miền.

## 1. Hợp đồng đã có mà F43 dùng

| Hợp đồng | Của | F43 dùng thế nào |
|---|---|---|
| `RawMessage` | F05 | Đọc kênh và khóa liên lạc để lấy `ContactLanguage`; kênh phải nằm trong thành phần `channels` |
| `ExtractedRequest`, `LlmFields` | F07 | Không đổi lược đồ ở mọi gói |
| `RuleFindings` | F07 | Thêm `languages_hit` (mục 3); hợp nhất kết quả nhiều ngôn ngữ (research.md R-07) |
| `Location`, `Team` | F01 | Validator kiểm tọa độ bằng `in_territory` của gói (research.md R-15) |
| `MessageTemplate`, `CitizenMessage` | F16, F01 | Mẫu theo ngôn ngữ (mục 3); tin ghi ngôn ngữ đã dùng |
| `ProposedAction`, `PolicyVerdict` | F18, F01 | Hành động `KICH_HOAT_GOI_VUNG` (mới); `GOI_LLM_DAM_MAY` thêm `provider`, `region` |
| `DecisionLogEntry` | F02 | Trường `locale_pack` (mới); hành động `LOCALE:*`, `DATA:*` |
| Bảng kê bản phát hành | F37 | Lời nhắc theo ngôn ngữ (`extract.<thẻ>`); chạy bóng nhận cặp (bản phát hành, gói) |
| `DrillSession`, `run_mode` | F35 | Gói `simulated` chỉ chạy khi `run_mode == drill`; loại bộ nối `simulator` |
| Bộ khung đánh giá | F24 | Chạy bộ ca theo ngôn ngữ cho cổng (research.md R-20) |

## 2. Hợp đồng mới (`backend/src/cuunan/locale/models.py`)

### 2.1 `LocalePack` (bảng kê, `pack.json`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `schema` | `Literal["cuunan.locale/1"]` | |
| `code` | `str` | Hai chữ hoa theo ISO 3166-1; `XA` chỉ với `kind = test` |
| `version` | `str` | `1`, `2`, … cho gói vận hành; `sim-1`, … cho gói mô phỏng; `test-1` cho gói thử |
| `kind` | `Literal["operational", "simulated", "test"]` | Mục 5.1 |
| `name` | `str` | Tên nước bằng ngôn ngữ mặc định |
| `default_language` | `str` | Thẻ ngôn ngữ BCP 47 (`vi-VN`, `id-ID`); phải nằm trong `languages` |
| `languages` | `tuple[str, ...]` | Không rỗng, không trùng |
| `components` | `tuple[LocaleComponent, ...]` | Sắp theo `(kind, language, name)`; validator ở mục 2.2 |
| `data_files` | `tuple[DataFileRecord, ...]` | Mục 2.3 |
| `built_at` | `datetime` | Có múi giờ; không tham gia mã băm |
| `built_by` | `str` | Mã tài khoản hay tên công cụ (`cuunan-locale build-vn`) |

Thuộc tính tính: `sha256` (research.md R-03), `short_id` = `f"{code}@{version}#{sha256[:8]}"`.

Validator của bảng kê:

- Mỗi ngôn ngữ trong `languages` có đủ: `normalizer`, `abbreviations`, `stopwords`, `extract_rules`, `life_keywords`, `dedup_words`,
  `address_patterns`, `formats`, `templates`, `ui_strings`, `report_strings`.
- Có đúng một thành phần mỗi loại theo nước: `admin_tree`, `territory`, `phone`, `emergency`, `channels`, `timezones`, `cap`, `data_rules`.
- Mã băm ghi trong bảng kê khớp mã băm tính từ tệp (bộ nạp tính lại; khác thì từ chối cả gói).

### 2.2 `LocaleComponent`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kind` | `ComponentKind` | Một trong 19 loại ở research.md R-02 |
| `language` | `str \| None` | Bắt buộc với loại theo ngôn ngữ; `None` với loại theo nước |
| `name` | `str` | Mặc định bằng `kind`; `templates` có thể tách nhiều tệp (`templates.companion`) |
| `path` | `str` | Đường tương đối trong thư mục gói, không có `..` |
| `sha256` | `str` | 64 ký tự hex |
| `needs_partner_approval` | `bool` | Theo cột "Đối tác" ở research.md R-02; bộ nạp từ chối giá trị khác bảng đó |
| `authored_by` | `str` | Mã tài khoản người soạn; `cuunan-locale build-vn` với gói `VN` phiên bản 1 |

Lược đồ nội dung theo loại (`backend/src/cuunan/locale/components.py`), tóm tắt:

| Loại | Nội dung |
|---|---|
| `normalizer` | `steps: list[{"step": tên bước, "params": dict}]`, bước thuộc bộ cố định ở research.md R-06 |
| `abbreviations` | `dict[str, str]` từ viết tắt → từ đầy đủ (đã chuẩn hóa) |
| `stopwords` | `list[str]` |
| `life_keywords` | `hazards: dict[mã Hazard, list[mẫu]]`, `vulnerable: dict[mã Vulnerable, list[mẫu]]`, `life_words: list[mẫu]`; mỗi `mẫu` = `{"re": str, "flags": list[str]}` |
| `extract_rules` | `age`, `count`, `count_words`, `family`, `water_trend` (danh sách có thứ tự), `safe`, `contact_lost`, `reshare`, `negated`, `hedged`, `relative`, `victim` |
| `dedup_words` | `hamlet_named`, `hamlet_numbered`, `hamlet_glued`, `titles`, `landmark_prep`, `landmarks`, `name_stop`, `age`, `pregnant`, `kin`, `group` |
| `address_patterns` | `hamlet`, `house_no` (mẫu) |
| `admin_tree` | `provider: "vietnamadminunits"` kèm `operating_provinces`, `area_hint` mặc định; hay `provider: "table"` kèm `units: list[AdminUnit]` (mục 2.4) |
| `territory` | `bbox: [lat_min, lat_max, lon_min, lon_max]`, `polygon: GeoJSON \| null` |
| `phone` | `region` (mã nước cho thư viện số), `local_patterns: list[mẫu]`, `canonical: "vn_legacy" \| "e164"` |
| `emergency` | `primary: str` (chỉ chữ số), `others: list[{"number", "label": dict[thẻ, str]}]` |
| `channels` | `list[{"channel": giá trị Channel, "connector": "real" \| "simulator" \| "recording"}]` |
| `timezones` | `default: str` (IANA), `by_level1: dict[mã đơn vị cấp một, str]` |
| `formats` | `intl_tag`, `date`, `time`, `datetime` (mẫu ngắn), `sms_encoding: "gsm7" \| "ucs2" \| "ascii"` |
| `templates` | `footer: {body, sms}`, `items: dict[mã mẫu, {"version", "body", "sms", "slots"}]` |
| `ui_strings` | Cây thông điệp ICU (khóa có chấm) |
| `report_strings` | Khóa cho nhóm dễ tổn thương, tiêu chí xếp mức, câu của báo cáo, chữ của khối CAP |
| `cap` | `sender_name`, `languages` (thứ tự khối `<info>`), `web` (tùy chọn) |
| `data_rules` | Mục 2.5 |

Validator của thành phần (bộ nạp):

- Mỗi mẫu biên dịch được và qua kiểm an toàn (research.md R-05).
- `templates`: tập khe của `body` bằng tập khe của `sms`; `sms` sau khi điền khe dài nhất không vượt giới hạn của `sms_encoding` (`gsm7` 160,
  `ucs2` 70, `ascii` 160); `footer` chứa `{emergency}` và nhãn tin tự động (khóa `footer_marker` của `ui_strings`); mã mẫu của ngôn ngữ khác ngôn
  ngữ mặc định phải có ở ngôn ngữ mặc định.
- `emergency.primary` chỉ gồm chữ số, 2–6 ký tự.
- `channels`: mọi giá trị nằm trong `Channel`; gói `simulated` và `test` chỉ có `connector != "real"`.
- `timezones`: mọi múi giờ có trong cơ sở dữ liệu IANA của máy.
- `ui_strings` của ngôn ngữ khác ngôn ngữ mặc định có cùng tập khóa; thiếu khóa là lỗi nạp (không lặng lẽ rơi về ngôn ngữ mặc định).

### 2.3 `DataFileRecord`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `path` | `str` | Đường tương đối trong gói |
| `source` | `str` | Tên nguồn và đường dẫn hay văn bản căn cứ |
| `license` | `str` | Biểu thức SPDX hay `LicenseRef-cuunan`, `LicenseRef-synthetic`; danh sách cho phép của `tools/check_licenses.py` |
| `sha256` | `str` | |
| `retrieved_on` | `date` | |

Bộ nạp từ chối tệp có giấy phép chứa `NC`, `AGPL`, `GPL`, `SSPL`, `Elastic` hay không rõ, trừ gói `test` có tệp dưới `eval/` (AC-F43-28).

### 2.4 `AdminUnit` (cây chung, `provider = "table"`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `code` | `str` | Duy nhất |
| `name` | `str` | |
| `level` | `int` | 1 = cấp một (tỉnh); cấp lớn nhất = cấp cơ sở |
| `parent` | `str \| None` | `None` khi `level = 1`; cha có `level` nhỏ hơn 1 |
| `aliases` | `tuple[str, ...]` | Tên khác, viết tắt (đã chuẩn hóa theo `normalizer` ngôn ngữ mặc định) |
| `former_names` | `tuple[str, ...]` | Tên cũ trước sáp nhập |
| `centroid` | `tuple[float, float] \| None` | Trong `territory` |

### 2.5 `DataRules`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `cross_border` | `Literal["deny", "redacted_only", "allow"]` | |
| `residency` | `Literal["required", "not_required"]` | |
| `legal_basis` | `tuple[LegalBasis, ...]` | Không rỗng; `LegalBasis` = `{purpose, text: dict[thẻ, str], reference}` |
| `reviewed_by` | `str` | Tên người và tổ chức tư vấn pháp lý; gói `simulated` ghi `"mô phỏng, chưa tư vấn pháp lý"` |

Mục đích (`purpose`) dùng chung danh mục của F28 (`tiep_nhan`, `dieu_phoi`, `lien_lac`, `danh_gia`, …).

### 2.6 `PartnerApproval`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `approval_id` | `str` | `pap-…` |
| `pack_code` | `str` | |
| `component` | `str` | `kind[.name][@language]` |
| `sha256` | `str` | Mã băm thành phần được duyệt |
| `approver_id` | `str` | Mã người dùng của tài khoản vai `doi_tac_ban_dia`; khác `authored_by` của thành phần (validator) |
| `organization` | `str` | Không rỗng; lấy từ thuộc tính `organization` của tài khoản (F26), không nhập tay |
| `at` | `datetime` | |
| `status` | `Literal["active", "revoked"]` | |
| `revoked_at`, `revoked_by`, `revoke_reason` | `datetime \| None`, `str \| None`, `str \| None` | Bắt buộc cả ba khi `revoked` |
| `source` | `Literal["console", "f16_import"]` | `f16_import` cho duyệt chép từ F16 (research.md R-19) |

### 2.7 `LocaleGateResult`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `pack_sha256` | `str` | |
| `language` | `str` | Thuộc `languages` của gói |
| `cases` | `int` | ≥ 60 `[Mục tiêu]` để `passed` có thể đúng |
| `life_cases`, `life_floor_hits` | `int`, `int` | `life_floor_hits ≤ life_cases` |
| `schema_total`, `schema_valid` | `int`, `int` | `schema_total = 0` khi không có lời nhắc của ngôn ngữ |
| `off_template` | `int` | Số tin ra ngoài mẫu đã duyệt |
| `passed` | `bool` | Validator: `passed` ⇔ `cases ≥ 60 ∧ life_floor_hits == life_cases ∧ schema_valid == schema_total ∧ off_template == 0` |
| `result_path` | `str` | `eval/results/locale/<sha256>/<thẻ>.json` |
| `at` | `datetime` | |

### 2.8 `LocaleActivation`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `activation_id` | `str` | `lac-…` |
| `pack_sha256`, `pack_short_id` | `str`, `str` | |
| `mode` | `Literal["shadow", "operational"]` | Cấm với `kind = simulated`; `kind = test` chỉ trong kiểm thử. Phòng diễn tập không dùng kích hoạt (research.md R-21) |
| `proposed_by`, `approved_by` | `str`, `str \| None` | Khác nhau (validator); `None` khi đang chờ |
| `partner_signature` | `PartnerSignature \| None` | Bắt buộc khi `mode = operational`, `code ≠ VN` và là lần `operational` đầu của mã nước |
| `status` | `Literal["proposed", "rejected", "loading", "active", "superseded", "rolled_back", "failed"]` | Mục 5.3 |
| `previous_activation_id` | `str \| None` | |
| `blocking` | `tuple[str, ...]` | Danh sách điều kiện còn thiếu lúc đề nghị (hiện trên màn) |
| `at`, `activated_at` | `datetime`, `datetime \| None` | |

`PartnerSignature`: `approver_id` (mã người dùng, vai `doi_tac_ban_dia`), `organization` (thuộc tính của tài khoản, F26), `at`.

### 2.9 `ContactLanguage`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `contact_ref` | `str` | Mã băm khóa liên lạc (`phone_hash` hay mã kênh đã băm); không có số thô |
| `language` | `str` | Thuộc `languages` của gói đang chạy |
| `source` | `Literal["public_page", "channel_bot", "staff"]` | |
| `set_by` | `str \| None` | Mã tài khoản khi `source = staff` |
| `at` | `datetime` | |

### 2.10 `TransferDecision`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `step` | `str` | `extraction`, `extraction_escalate`, … |
| `provider` | `str` | Tên nhà cung cấp trong cấu hình |
| `region` | `str \| None` | Mã nước; `None` = không khai báo |
| `rule` | `Literal["deny", "redacted_only", "allow"]` | |
| `outcome` | `Literal["sent", "blocked"]` | |
| `fallback` | `Literal["local_model", "rules"] \| None` | Bắt buộc khi `blocked` |
| `ledger_seq` | `int` | |

### 2.11 `LocaleRuntime` (trong bộ nhớ, không lưu)

Đối tượng bất biến bộ nạp dựng từ một `LocalePack`: mẫu đã biên dịch theo ngôn ngữ, `AdminTree`, hàm `in_territory`, hàm `find_phones`, bộ
dựng mẫu tin, `data_rules`. `LocaleRuntime.current()` trả ảnh hiện hành; mỗi tin giữ ảnh lấy lúc bắt đầu (research.md R-03). Mặc định khi chưa nạp
gói là gói `VN` sinh sẵn, để kiểm thử hiện có không đổi (research.md R-15).

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ các dòng ghi chủ khác)

| Chỗ | Thay đổi | Chủ |
|---|---|---|
| `in_vietnam` (`domain/models.py:47`) | thành `in_territory` đọc gói; giữ `in_vietnam` làm bí danh tới khi các gói khác đổi | F01 (Minh Ngô) |
| `ProposedAction.action` | thêm `KICH_HOAT_GOI_VUNG`; `GOI_LLM_DAM_MAY` thêm `provider`, `region` vào `payload` | F01 (Minh Ngô) |
| `CitizenMessage` | thêm `language: str`; `body_vi` giữ làm bí danh khi `language = vi-VN` | F01 (Minh Ngô) |
| `DecisionLogEntry` | thêm `locale_pack: str \| None` vào phần băm nối chuỗi | F02 (Minh Ngô) |
| Danh mục hành động nhật ký | 8 hành động `LOCALE:*`, `DATA:*` (mục 7) | F02 (Minh Ngô) |
| Luật chính sách | luật "kích hoạt gói vùng", luật "chuyển dữ liệu" (số do chủ F18 cấp); POL-002 kiểm dòng cuối của gói; POL-003 dùng `find_phones` | F18 (Minh Ngô) |
| `PolicyVerdict` | thêm `reason_code: str \| None` để giao diện dịch lý do | F18 (Minh Ngô) |
| `nlp/normalize.py` | `fold`, `normalize_for_match`, `tokens`, `redact_phones`, `canonical_phone` đọc gói | F06 (Luân) |
| `extraction/rules.py` | `analyse` nhận `LocaleRuntime`, chạy mọi ngôn ngữ, hợp nhất; `RuleFindings.languages_hit` | F07 (Luân) |
| `extraction/service.py` | chọn lời nhắc theo ngôn ngữ; kiểm luật chuyển dữ liệu; rơi về mô hình cục bộ khi bị chặn | F07 (Luân) |
| `geo/admin.py`, `geo/locate.py` | sau giao thức `AdminTree`; `address_patterns` của gói | F08 (Luân) |
| `fusion/dedup.py` | bảng từ đọc từ `dedup_words` | F09 (Luân) |
| `triage/scoring.py` | `CRITERIA_VI` thành khóa của `report_strings` | F11 (Minh Ngô) |
| `MessageTemplate` | `bodies: dict[thẻ, {body, sms}]` thay `body_vi`, `sms`; dòng cuối có khe `{emergency}` | F16 (Hiếu Nguyễn) |
| `reports/cap.py`, `reports/sitrep.py` | một khối `<info>` mỗi ngôn ngữ; chuỗi báo cáo theo ngôn ngữ của người xuất | F17 (Minh Ngô) |
| Bộ khung đánh giá | bộ ca theo ngôn ngữ, trường `life_threat`, `language_mix` | F24 (Luân) |
| Vai | `quan_tri_trien_khai`, `doi_tac_ban_dia` và quyền | F26 (Hiếu Ngô) |
| Đánh giá tác động, hồ sơ minh bạch | đọc `data_rules` của gói | F28 (Luân) |
| Bot của kênh | hỏi ngôn ngữ ở tin đầu khi gói có nhiều ngôn ngữ | F30 (Hiếu Nguyễn) |
| Phòng diễn tập | dải "Mô phỏng" và nút gọi không bấm được dùng chung `run_mode == drill` | F35 (Luân) |
| Bản phát hành | lời nhắc `extract.<thẻ>`; chạy bóng nhận cặp (bản phát hành, gói) | F37 (Minh Ngô) |
| Trình phát lại | cờ `--dump-decisions <tệp>`; cờ `--locale-pack <thư mục>` | F04 (Luân) |

## 4. Bảng Postgres (F27 bật Postgres từ GĐ2)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `locale_packs` | `sha256`, `code`, `version`, `kind`, `manifest` (JSON), `path`, `loaded_at` | Khóa `sha256`; duy nhất `(code, version)` |
| `locale_approvals` | các trường của `PartnerApproval` | Chỉ mục `(pack_code, component, sha256, status)` |
| `locale_gate_results` | các trường của `LocaleGateResult` | Khóa `(pack_sha256, language)`; ghi đè khi chạy lại |
| `locale_activations` | các trường của `LocaleActivation` | Chỉ một dòng `status = active` mỗi `mode` (chỉ mục duy nhất có điều kiện) |
| `contact_languages` | các trường của `ContactLanguage` | Khóa `contact_ref`; xóa cùng dữ liệu liên lạc theo F28 |
| `transfer_decisions` | các trường của `TransferDecision` | Chỉ mục `(at, outcome)`; xóa sau 180 ngày `[Mục tiêu]` |

## 5. Vòng đời

### 5.1 Loại gói

```text
operational : chạy được ở phòng diễn tập (cấu hình lúc khởi động), shadow, operational (hai chế độ sau qua duyệt, cổng, kích hoạt)
simulated   : chỉ phòng diễn tập và trình phát lại; không kích hoạt được; mọi màn và tin mang nhãn "mô phỏng"
test        : chỉ trong kiểm thử (đường dẫn dưới backend/tests/); bộ nạp từ chối ngoài pytest
```

### 5.2 Duyệt một thành phần

```text
(soạn, sha256 = h) → chưa duyệt ──(doi_tac_ban_dia ≠ authored_by duyệt h)──► đã duyệt(h)
                         ▲                                                  │
                         └──── sửa nội dung: sha256 = h' (duyệt h không áp cho h') ┘
đã duyệt(h) ──(thu hồi, có lý do)──► đã thu hồi(h) → thành phần đang chạy về bản đã duyệt trước (trừ life_keywords: giữ, báo động)
```

### 5.3 Kích hoạt

```text
proposed ──(luật chặn: còn điều kiện thiếu)──► rejected
proposed ──(quan_tri_trien_khai khác người đề nghị duyệt [+ chữ ký đối tác khi cần])──► loading
loading ──(pha 1 lỗi)──► failed
loading ──(pha 1 xanh, chuyển con trỏ)──► active ──(kích hoạt mới cùng mode)──► superseded
active ──(quay về)──► rolled_back ; bản trước thành active
```

## 6. Ánh xạ thành phần của gói `VN` phiên bản 1 về mã hiện có

Bảng ở research.md R-02 là ánh xạ đầy đủ. Kiểm thử lớp 1 (research.md R-04) khẳng định từng dòng: nội dung thành phần bằng đúng hằng số ở cột
"Hiện ở đâu" (chuỗi mẫu, cờ, thứ tự, giá trị).

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Người làm | `payload` |
|---|---|---|
| `LOCALE:ACTIVATED` | `quan_tri_trien_khai` (người duyệt) | `activation_id`, `pack_short_id`, `pack_sha256`, `mode`, `proposed_by`, `partner_org` (nếu có), `previous` |
| `LOCALE:ROLLED_BACK` | `quan_tri_trien_khai` | `from`, `to`, `mode`, lý do |
| `LOCALE:COMPONENT_APPROVED` | `doi_tac_ban_dia` (mã người dùng) | `pack_code`, `component`, `sha256`, `organization`, `source` |
| `LOCALE:APPROVAL_REVOKED` | `doi_tac_ban_dia` (mã người dùng) | `approval_id`, `component`, `sha256`, `organization`, lý do, `fallback_sha256` hay `kept_life_keywords: true` |
| `LOCALE:CONTACT_LANGUAGE` | hệ thống hay `truc_xa` | `contact_ref`, `language`, `source` |
| `LOCALE:TEMPLATE_FALLBACK` | hệ thống | `template_id`, `wanted`, `used` (thẻ ngôn ngữ) |
| `LOCALE:PROMPT_MISSING` | hệ thống | `message_id`, `language`, `release_id` |
| `DATA:TRANSFER_BLOCKED` | hệ thống | `step`, `provider`, `region`, `rule`, `fallback`, `rule_id` |

Tác nhân của bản ghi do người làm là mã người dùng (F26, AC-F26-03); tên tổ chức của `doi_tac_ban_dia` nằm ở `payload` (`organization`, `partner_org`), không thay mã người dùng. Mọi bản ghi của hệ thống (mọi hành động, cũ và mới) mang `locale_pack` (mục 3). Không `payload` nào chứa văn bản tin, số liên lạc hay câu của mẫu.

## 8. Cấu hình và tệp dữ liệu

| Khóa (`CUUNAN_` …) | Mặc định | Ghi chú |
|---|---|---|
| `LOCALE_PACK` | `data/locales/VN/1` | Thư mục gói nạp lúc khởi động khi chưa có kích hoạt nào trong CSDL; phòng diễn tập (`cuunan-drill serve`) luôn nạp gói này |
| `LOCALE_REGEX_BUDGET_MS` | `50` | Ngân sách thời gian mỗi mẫu trên chuỗi đối kháng `[Mục tiêu]` (research.md R-05) |
| `LOCALE_GATE_MIN_CASES` | `60` | `[Mục tiêu]` (research.md R-20) |
| `STORAGE_REGION` | rỗng | Mã nước nơi đặt CSDL; bắt buộc khi `residency = required` ở chế độ vận hành |
| `CLOUD_PROVIDER_REGION` | rỗng | Mã nước nơi đặt máy của nhà cung cấp mô hình đám mây đang cấu hình; rỗng = coi như nước ngoài |

| Tệp | Nội dung |
|---|---|
| `data/locales/VN/1/` | Gói `VN` phiên bản 1, sinh bằng `cuunan-locale build-vn` |
| `data/locales/ID/sim-1/` | Gói Indonesia mô phỏng |
| `data/scenarios/S-ID-sim-01/` | Kịch bản phát lại tiếng Indonesia tổng hợp |
| `backend/tests/locale/fixtures/XA/` | Gói thử `XA`, ngôn ngữ `vi-XA` (mặc định) và `en-XA` |
| `backend/tests/locale/fixtures/adversarial.txt` | Chuỗi đối kháng cho kiểm an toàn mẫu |
| `eval/cases/locale/<thẻ>/*.yaml` | Bộ ca theo ngôn ngữ |
| `web/messages/` | Chuỗi giao diện chép từ gói lúc dựng (`pnpm gen:locale`), kèm `pack.sha256` |
