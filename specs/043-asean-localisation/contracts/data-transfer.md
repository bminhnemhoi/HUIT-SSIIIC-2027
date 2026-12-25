# Hợp đồng: luật dữ liệu, chặn chuyển ra nước ngoài, lưu trong nước (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/locale/data_rules.py`,
`backend/src/cuunan/policy/rules/pol_data_transfer.py` (tên tệp đổi theo số luật do chủ F18 cấp)

## 1. Điểm kiểm

Điểm duy nhất trong mã gửi dữ liệu tin ra một máy chủ ngoài là lời gọi mô hình đám mây ở `extraction/service.py:160-192`. Trước khi gọi, dịch vụ
tạo `ProposedAction` `GOI_LLM_DAM_MAY` (đã có) với `payload`:

```json
{"text": "<văn bản đã che>", "provider": "anthropic", "region": "US", "step": "extraction"}
```

`region` lấy từ cấu hình `CUUNAN_CLOUD_PROVIDER_REGION`; rỗng thì `null`. Bộ máy chính sách chạy POL-003 (đã có) và luật chuyển dữ liệu (mới) trên
cùng hành động; một luật `CHAN` là chặn.

Điểm gửi mới thêm sau này (bộ nối của kênh ngoài nước, dịch vụ bản đồ ngoài) PHẢI đi qua cùng hành động hay một hành động cùng luật; kiểm thử ở
mục 5 bắt điểm gửi chưa đăng ký.

## 2. Luật chuyển dữ liệu

| `cross_border` của gói | `region` | Kết quả | Lý do (`reason_vi`, `reason_code`) |
|---|---|---|---|
| `deny` | bằng `code` của gói | `CHO_PHEP` | "Máy chủ mô hình ở trong nước", `DATA_IN_COUNTRY` |
| `deny` | khác `code`, hay `null` | `CHAN` | "Luật dữ liệu của gói cấm chuyển ra ngoài nước", `DATA_CROSS_BORDER_DENIED` |
| `redacted_only` | bất kỳ | không ý kiến (`None`); POL-003 quyết như hôm nay | — |
| `allow` | bất kỳ | không ý kiến; POL-003 vẫn chạy | — |

Luật không đọc `text`; POL-003 đọc `text` và dùng `find_phones` của gói (research.md R-16).

## 3. Khi bị chặn

1. Ghi `TransferDecision` (`outcome = blocked`) và nhật ký `DATA:TRANSFER_BLOCKED` (data-model.md mục 7). Không ghi `text`.
2. Bản phát hành đang chạy (F37) có `llm_local` và Ollama sẵn sàng: chạy trích xuất bằng mô hình cục bộ, `fallback = local_model`, nguồn kết quả
   `LIVE` như mọi lần chạy cục bộ.
3. Không có: quy tắc của gói, `fallback = rules`, nguồn `RULES`, lý do bằng `reason_vi` của luật.
4. Lời gọi nâng lên mô hình lớn (`escalate`) dùng cùng quyết định của lượt nhỏ khi cùng nhà cung cấp và cùng `region`; khác thì kiểm lại.

## 4. Lưu trong nước

- `residency = required`: lúc `cuunan-api` khởi động với `run_mode` khác `drill` và gói `kind = operational`, kiểm `CUUNAN_STORAGE_REGION == code`;
  sai hay rỗng thì thoát mã 78 (cấu hình sai) với thông báo "Luật dữ liệu của gói <short_id> buộc lưu trong nước; đặt CUUNAN_STORAGE_REGION=<code>".
- Kiểm cả kho sao lưu của F27 khi F27 có cấu hình vùng (câu hỏi gửi chủ F27 khi làm GĐ5).
- Gói `VN` phiên bản 1: `not_required`, không kiểm gì thêm.

## 5. Kiểm thử chứng minh không có gì rời máy

- Fixture `no_network` (`backend/tests/locale/conftest.py`): thay `socket.socket.connect` và `socket.create_connection` bằng hàm ghi lại địa chỉ và
  ném `OSError`; trả danh sách địa chỉ đã thử.
- Kiểm thử chạy bộ ca của gói `XA` (luật `deny`) với `CUUNAN_LLM_PROVIDER=anthropic`, khóa giả và `CUUNAN_CLOUD_PROVIDER_REGION` để trống: danh sách địa chỉ
  phải rỗng, mọi tin có `DATA:TRANSFER_BLOCKED`.
- Kiểm thử ngược: luật `redacted_only`, nhà cung cấp giả lập bằng `httpx.MockTransport`: chỉ văn bản đã che tới bộ giả lập, và văn bản đó không
  khớp `find_phones`.
- Kiểm thử gói `VN`: so hành vi với trước khi tách (AC-F43-24): cùng tập tin được gửi, cùng văn bản đã che.

## 6. Thông báo xử lý dữ liệu

`GET /api/locale/privacy-notice` (contracts/locale-api.md mục 1) dựng từ `legal_basis` theo ngôn ngữ, `residency`, `cross_border`; F28 dùng hàm
`data_rules_summary(runtime)` để điền đánh giá tác động và bộ hồ sơ minh bạch. Gói thiếu văn bản của một ngôn ngữ cho một mục đích là lỗi nạp
(`COMPONENT_SCHEMA`).
