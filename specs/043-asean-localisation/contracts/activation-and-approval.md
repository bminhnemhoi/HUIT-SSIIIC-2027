# Hợp đồng: duyệt của đối tác, cổng, kích hoạt hai pha và quay về (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/locale/approvals.py`, `backend/src/cuunan/locale/activation.py`,
`backend/src/cuunan/policy/rules/pol_locale_activation.py` (tên tệp đổi theo số luật do chủ F18 cấp)

## 1. Duyệt và thu hồi

- Duyệt áp cho một cặp (thành phần, mã băm). "Thành phần đã duyệt" ⇔ có `PartnerApproval` `active` cho đúng mã băm hiện tại.
- Người duyệt có vai `doi_tac_ban_dia`, `pack_code` thuộc danh sách được giao, khác `authored_by`. Người soạn là một tài khoản vai bất kỳ; công cụ
  (`cuunan-locale build-vn`) cũng là người soạn, nên không ai bị cấm duyệt thành phần do công cụ sinh trừ khi họ sửa nó sau đó.
- Thu hồi: research.md R-22. Thứ tự tìm "bản đã duyệt trước": các phiên bản cũ của cùng `pack_code` trong `locale_packs`, mới nhất trước, lấy thành phần
  cùng `(kind, name, language)` có `PartnerApproval` `active`; nạp thành phần đó vào `LocaleRuntime` mới cùng các thành phần khác của gói hiện tại.
  Không có thì: `templates` → mẫu đó không còn bản đã duyệt (POL-002 trả `HOI_NGUOI`); `life_keywords` → giữ bản đang chạy, đặt cờ cảnh báo;
  thành phần khác → giữ bản đang chạy, cổng đỏ.

## 2. Điều kiện chặn kích hoạt (luật kích hoạt gói vùng)

Luật trả `CHAN` kèm `blocking` là danh sách mã dưới đây; `HOI_NGUOI` khi không còn mã nào (kích hoạt luôn cần người duyệt).

| Mã | Điều kiện | Áp cho `mode` |
|---|---|---|
| `LIFE_KEYWORDS_MISSING:<thẻ>` | Ngôn ngữ không có `life_keywords` hay bảng rỗng | mọi `mode` |
| `PARTNER_APPROVAL_MISSING:<thành phần>` | Thành phần có cờ đối tác chưa được duyệt cho mã băm hiện tại | `operational` |
| `PROMPT_MISSING:<thẻ>` | Bản phát hành đang chạy có `llm_local` hay `llm_cloud` mà không có lời nhắc của ngôn ngữ | `shadow`, `operational` |
| `GATE_NOT_PASSED:<thẻ>` | Không có `LocaleGateResult` `passed` cho `(mã băm gói, thẻ)` | `shadow`, `operational` |
| `KIND_NOT_ALLOWED` | Gói `simulated`; gói `test` ngoài kiểm thử | mọi `mode` |
| `LICENSE_REJECTED:<tệp>` | Tệp dữ liệu có giấy phép bị cấm | mọi `mode` |
| `COUNTRY_SWITCH` | Mã nước khác gói đang chạy ở `mode` đó và kho có sự vụ mở | mọi `mode` |
| `RESIDENCY_UNMET` | `residency = required` và `CUUNAN_STORAGE_REGION` khác mã nước | `operational` |

Gói `VN` phiên bản 1 nạp lúc khởi động khi chưa có kích hoạt nào (khởi đầu, như bản khởi đầu của F37); nó không đi qua luật này nhưng là đích quay về
hợp lệ.

## 3. Kích hoạt

1. `quan_tri_trien_khai` gọi `POST /api/admin/locale/activations` → `ProposedAction` `KICH_HOAT_GOI_VUNG` → luật ở mục 2.
2. `CHAN` → `LocaleActivation` `rejected` với `blocking`; màn hiện từng mã thành một dòng việc (mã → câu theo `ui_strings`).
3. `HOI_NGUOI` → `proposed`. Một `quan_tri_trien_khai` khác duyệt. Lần `operational` đầu của mã nước khác `VN` cần thêm `PartnerSignature`.
4. Pha 1 (`loading`): bộ nạp chạy trình tự đầy đủ (contracts/locale-pack.md mục 5) và luật ở mục 2 chạy lại (điều kiện có thể đổi giữa lúc đề
   nghị và lúc duyệt). Lỗi → `failed`, nhật ký ghi lý do, gói cũ vẫn chạy.
5. Pha 2: thay con trỏ `LocaleRuntime.current()` cho `mode` đó trong một thao tác nguyên tử; bản kích hoạt trước thành `superseded`; ghi
   `LOCALE:ACTIVATED`; phát `locale.activated`.

`mode` và nơi dùng:

| `mode` | Nơi dùng gói |
|---|---|
| `shadow` | Bộ chạy bóng: chạy quy tắc, xếp mức, vị trí với gói ứng viên trên tin thật, ghi khác biệt, không tác dụng phụ (qua cơ chế chạy bóng của F37) |
| `operational` | Luồng tin thật |

Phòng diễn tập của F35 là tiến trình riêng với kho riêng nên không đọc kích hoạt: `cuunan-drill serve` nạp gói ở `CUUNAN_LOCALE_PACK` qua đủ
trình tự nạp (contracts/locale-pack.md mục 5). Trình phát lại nạp gói theo `--locale-pack` (contracts/locale-cli.md mục 7). Gói mô phỏng chỉ
chạy ở hai nơi này (research.md R-24).

## 4. Quay về

`POST /api/admin/locale/rollback {mode}`: kích hoạt hiện hành → `rolled_back`; `previous_activation_id` → `active` (không chạy lại luật, đã từng
được duyệt; pha 1 vẫn chạy để chắc tệp còn nguyên). Nhật ký `LOCALE:ROLLED_BACK`. Không có bản trước nhưng có gói khởi đầu `VN` phiên bản 1 và mã nước
là `VN`: về gói khởi đầu.

## 5. Cổng

Lệnh và kết quả: contracts/locale-cli.md mục 4, data-model.md mục 2.7. Bộ ca theo định dạng của F24, mỗi ca thêm:

```yaml
- id: id-007
  text: "tlg, ada bayi, air sdh smp atap"
  language: id-ID
  life_threat: true
  language_mix: false
  expect:
    priority_floor: P1
    vulnerable: [tre_so_sinh]
    hazards: [nuoc_dang]
```

Ca trên là tin tổng hợp của gói mô phỏng; nhãn do người soạn gán, đối tác duyệt lại trước khi gói thành `operational`.
