# Hợp đồng: bộ đệm kết quả mô hình

**Tệp mã**: `backend/src/cuunan/extraction/llm.py` (`JsonCache`) | **Tệp dữ liệu**: `data/cache/llm_cache.json` (mới, T010)

## Khóa

```text
sha256( provider | model | PROMPT_VERSION | fingerprint | text )
fingerprint = sha256( SYSTEM_PROMPT + json.dumps(LlmFields.model_json_schema(), sort_keys=True) )[:16]   # thêm ở T007
```

- `model` là mô hình nhỏ đã ghim (`model_for(large=False)`); kết quả của mô hình lớn được lưu dưới cùng khóa, giá trị ghi
  mã mô hình lớn.
- `text` là văn bản đã che số; cùng văn bản từ nhiều người dùng chung một mục.

## Định dạng tệp

```json
{
  "<khóa hex>": {"model": "<mã mô hình>", "fields": { "...": "các trường của LlmFields" }}
}
```

## Hành vi

| Tình huống | Hành vi |
|---|---|
| Tệp không có | bộ đệm rỗng |
| Tệp JSON hỏng | cảnh báo, chép sang `<tên>.corrupt`, bộ đệm rỗng (T008) |
| Mục không đúng lược đồ `LlmFields` | coi là trượt, cảnh báo (T008) |
| Ghi | tệp tạm cùng thư mục rồi `os.replace` (T008) |

## Dữ liệu cá nhân

- Tệp trong kho mã chỉ chứa kết quả của dữ liệu tổng hợp (S1, bộ ca). `fields.address_text` là địa chỉ tổng hợp.
- Chạy với dữ liệu thật thì đặt `CUUNAN_LLM_CACHE_PATH` vào `backend/.state/` (đã có trong `.gitignore`).
