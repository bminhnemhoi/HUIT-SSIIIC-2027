# Hợp đồng: tập huấn luyện, bộ che, bộ quét, loại trừ, hồ sơ huấn luyện (F37)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/learning/dataset.py`, `masking.py`, `scanner.py`,
`exclusion.py`; `tools/training/`

## 1. Thư mục tập

```text
LEARNING_DIR/datasets/<dataset_id>/
  data.jsonl        # một dòng mỗi tin, sắp xếp theo label_ids[0]
  manifest.json     # TrainingDataset (data-model.md mục 2.3)
  excluded.csv      # label_id, reason (không có văn bản)
```

Dòng của `data.jsonl`:

```json
{"label_ids": ["lbl-812-people_count"], "messages": [
  {"role": "system", "content": "<lời nhắc của bản đang chạy>"},
  {"role": "user", "content": "nha <HO_TEN> o thon 4 co ba me con toi voi ong noi, nuoc len toi mai"},
  {"role": "assistant", "content": "{\"people_count\": 4, \"vulnerable\": [\"nguoi_gia\", \"tre_em\"], …}"}]}
```

- `assistant` là JSON của `LlmFields` sau khi áp giá trị cuối của mọi nhãn `SUA_TRUONG` đã rà của các tin trong sự vụ; trường không có nhãn giữ
  giá trị trích xuất gốc. Nhãn `DOI_MUC`, `BAC_BO`, `KET_QUA_*` không đổi `assistant` (AC-F37-15).
- Tin của sự vụ có nhiều tin: mỗi tin một dòng; nhãn trường áp cho tin mà người đã sửa khi `EDIT_FIELDS` ghi `request_id`, nếu không thì áp cho
  tin đầu của sự vụ.

## 2. Nhãn giữ chỗ của bộ che

| Nhãn | Thay cho |
|---|---|
| `<SO_DIEN_THOAI>` | số di động, số máy bàn, kể cả viết cách, chấm, `+84` |
| `<THU_DIEN_TU>` | địa chỉ thư điện tử |
| `<HO_TEN>` | họ tên sau danh xưng (ông, bà, anh, chị, cô, chú, bác, em, cháu) và mọi chuỗi trùng tên trong két PII của tin |
| `<SO_NHA>`, `<TEN_DUONG>` | số nhà, tên đường, kiệt, hẻm, ngõ |
| `<GIAY_TO>` | chuỗi 9 hay 12 chữ số sau "CCCD", "CMND", "căn cước" |
| `<BIEN_SO>` | biển số xe |

Giữ nguyên: thôn, xã, huyện cũ, tỉnh, tuổi, số người, nhóm dễ tổn thương, mốc nước, tên địa điểm công cộng (trường, chùa, chợ).

## 3. Bộ quét

| Lớp | Cách | Kết quả |
|---|---|---|
| Dáng | biểu thức chính quy riêng trong `scanner.py` (không nhập `masking.py`, kiểm tĩnh T039) | `shape_hits` theo loại |
| Khớp chính xác | giá trị thật của két PII theo mã tin, so sau khi bỏ dấu, chữ thường, bỏ khoảng trắng và dấu câu | `exact_hits` theo loại |

`shape_hits + exact_hits > 0` → không ghi `data.jsonl`, ghi `DATASET:REFUSED` với số đếm theo loại, mã thoát 2.

## 4. Loại trừ

| `reason` | Điều kiện |
|---|---|
| `dong_bang` | SHA-256 của văn bản chuẩn hóa (NFC, bỏ dấu, chữ thường, gộp khoảng trắng) trùng một tin của tệp có trong `eval/FROZEN.md` hay `data/scenarios/frozen.json` |
| `gan_trung_dong_bang` | Jaccard 5-gram ký tự ≥ 0,8 `[Mục tiêu]` với một tin đóng băng |
| `phat_lai` | `source = phat_lai` |
| `dien_tap` | dữ liệu có dấu phòng diễn tập (không lẽ ra có; gặp là lỗi, dừng dựng) |
| `phan_doi` | nhãn `BI_LOAI_TRU` |
| `lo_bi_loai`, `chua_ra` | nhãn `LO_BI_LOAI`, `DA_RA_SAI` hay `NHAN_VAN_HANH_CHUA_RA` |
| `chua_co_co_so_phap_ly` | `purpose = huan_luyen`, nhãn từ dữ liệu thật, không có `huan_luyen` trong `allowed_purposes` |
| `tu_trieu_tieu` | cặp `GOP` rồi `TACH` (hay ngược lại) trên cùng hai sự vụ |
| `mau_thuan` | hai người sửa cùng trường của cùng sự vụ ra hai giá trị khác; gửi về người rà, không vào tập |

## 5. Hồ sơ huấn luyện (`tools/training/`)

- `preflight.py --dataset DIR [--probe HOST:PORT ...]`: chỉ dùng thư viện chuẩn, chạy trước khi nạp `torch`. Kiểm mạng (mặc định mở kết nối
  TCP tới 1.1.1.1:443 và tới `huggingface.co:443`; một kết nối thành công thì thoát mã 6); kiểm `data.jsonl` không có tin nào trùng chỉ mục
  loại trừ hay mang dấu diễn tập (chỉ mục chép kèm tập; vi phạm thì in `label_ids` và thoát mã 7, AC-F37-37). Đạt thì in JSON
  `{network_probe, exclusion_index_sha256, checked_items}` và thoát 0.
- `train.py --dataset DIR --base DIR --out DIR --seed N`: gọi `preflight.py` trước tiên và thoát theo mã của nó; huấn luyện LoRA; gộp; lưu
  Safetensors; ghi `run.json` (data-model.md mục 2.4) kèm kết quả của `preflight.py`.
- `export_gguf.py --in DIR --quant Q4_K_M --llama-cpp PATH`: gọi `convert_hf_to_gguf.py` và `llama-quantize`; ghi `gguf_sha256` và phiên bản llama.cpp
  vào `run.json`.
- Kết quả chỉ vào hệ thống qua `cuunan-learning training record` rồi `release register` (contracts/learning-cli.md).
