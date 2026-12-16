# Hợp đồng: `ExtractionService.extract`

**Tệp**: `backend/src/cuunan/extraction/service.py` | **Gọi từ**: `CommandCenter.step_extract` trong đồ thị tiếp nhận (F03)

```python
def extract(self, msg: RawMessage) -> ExtractionOutcome: ...
```

## Tiền điều kiện

- `msg.text` đã che số điện thoại (cổng tiếp nhận, `redact_phones`). F07 không che lại số.
- Hàm thuần đối với kho sự vụ: không đọc, không ghi `store` (FR-014). Được phép đọc, ghi bộ đệm.

## Hậu điều kiện

- Luôn trả `ExtractionOutcome` có `request` hợp lệ; không ném lỗi do mô hình (FR-001).
- `request.source`:
  - `cached`: bộ đệm trúng (hỏi trước mọi kiểm tra chế độ, nên dùng được ở OFFLINE);
  - `live`: mô hình vừa trả lời và qua validator;
  - `rules`: không có client, OFFLINE với nhà cung cấp nước ngoài, POL-003 chặn, mô hình lỗi, hoặc validator chặn.
- Khi có kết quả mô hình: hợp nhất theo bảng R-01 của `research.md` (GĐ0, T017); `disagreements` liệt kê trường bị thay.
- GĐ1: đầu ra sai được thử lại tối đa 2 lần; hết lượt thì `request` là kết quả quy tắc, `needs_review=True`, `attempts=3`.

## Thứ tự xử lý

1. `analyse(msg.text)` (quy tắc, luôn chạy).
2. Khóa bộ đệm → trúng thì dùng kết quả lưu sẵn.
3. Nhà cung cấp nước ngoài: OFFLINE thì dừng; GĐ1 che họ tên (bộ che của F06); hỏi POL-003 (`GOI_LLM_DAM_MAY`).
4. Gọi mô hình nhỏ; ONLINE và độ chắc < `escalate_below_confidence` thì gọi mô hình lớn.
5. Ghi bộ đệm (chỉ khi gọi thành công).
6. Hợp nhất với quy tắc, định vị (`locate`, GĐ1 bỏ gợi ý địa chỉ không có căn cứ), dựng `ExtractedRequest`.

## Lỗi

| Tình huống | Kết quả | `llm_error` |
|---|---|---|
| Không có client | `rules` | None |
| OFFLINE, nhà cung cấp nước ngoài | `rules` | `offline: không gọi LLM đám mây` |
| POL-003 chặn | `rules` | lý do của luật |
| `LlmError` (mạng, quá hạn, JSON sai, trường thừa) | `rules` | thông điệp lỗi |
| Validator của `ExtractedRequest` chặn | `rules` | `validator: N lỗi` |
