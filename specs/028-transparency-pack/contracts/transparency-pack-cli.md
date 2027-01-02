# Hợp đồng lệnh: `tools/transparency_pack.py` (F28)

**Ngày**: 2026-12-10 | **Trạng thái**: thiết kế, chưa có mã (tệp mới ở GĐ1)

Chạy ở gốc repo bằng môi trường của backend để đọc được giấy phép gói đã cài:

```bash
uv run --project backend python tools/transparency_pack.py <lệnh> [tùy chọn]
```

Mọi lệnh: không mở kết nối mạng; thông điệp in bằng tiếng Việt có dấu (đặt `PYTHONIOENCODING=utf-8` trên Windows); đầu ra
tất định (data-model.md mục 10). Tệp đích mặc định ở `docs/minh-bach/`; `--out <thư mục>` đổi nơi ghi (dùng trong kiểm thử).

## Lệnh `deps`

Sinh `phu-thuoc.json` và `phu-thuoc.md` (data-model.md mục 1).

| Tùy chọn | Ý nghĩa |
|---|---|
| `--uv-lock <tệp>` | mặc định `backend/uv.lock` |
| `--pnpm-lock <tệp>` | mặc định `web/pnpm-lock.yaml` |
| `--node-licenses <tệp>` | đầu ra đã lưu của `pnpm licenses list --json` (không `--prod`); thiếu thì mọi gói Node lấy từ bảng ánh xạ hoặc "chưa xác định" |
| `--mapping <tệp>` | mặc định `docs/minh-bach/giay-phep-anh-xa.json` |

| Mã thoát | Khi nào |
|---|---|
| 0 | sinh xong, không gói `cam` ở nhóm `san-pham`, `tuy-chon`, mọi gói cần duyệt hoặc chưa xác định của hai nhóm đó có ngoại lệ |
| 1 | có gói `cam` ở `san-pham` hoặc `tuy-chon`; in `CẤM: <tên> <phiên bản> (<spdx>) nhóm <nhóm>` |
| 2 | có gói cần duyệt hoặc chưa xác định thiếu ngoại lệ; in `THIẾU LÝ DO: <tên> <phiên bản> (<spdx>)` |
| 3 | không đọc được tệp khóa hoặc tệp ánh xạ; in tên tệp và lỗi |

## Lệnh `versions`

Sinh `phien-ban.md` (data-model.md mục 3).

| Tùy chọn | Ý nghĩa |
|---|---|
| `--ledger <tệp.jsonl>` | nhật ký cần đọc; không có tệp thì bảng ghi "chưa có nhật ký lưu bền" và chỉ liệt kê phiên bản khai trong mã |

| Mã thoát | Khi nào |
|---|---|
| 0 | sinh xong |
| 4 | chuỗi băm đứt; in `NHẬT KÝ ĐỨT CHUỖI tại seq <n>`; không ghi tệp đích |

Chỉ đọc các khóa `seq`, `at`, `action`, `actor_kind`, `ruleset_version`, `model_version`, `prev_hash`, `hash` và
`payload.policy_version`. Không in hay ghi bất kỳ khóa nào khác của `payload`.

## Lệnh `check`

Chạy mọi bước kiểm của gói, không ghi tệp nào.

| Bước | Lỗi in ra | Mã thoát |
|---|---|---|
| Bảng phụ thuộc lệch tệp khóa | `LỆCH: <tên> <phiên bản cũ> → <phiên bản mới>; chạy: uv run --project backend python tools/transparency_pack.py deps` | 5 |
| Ngoại lệ thiếu lý do, vai duyệt | như lệnh `deps` | 2 |
| Thẻ mô hình có số thiếu nguồn hoặc nguồn sai | `THẺ MÔ HÌNH dòng <n>: <lý do>` | 6 |
| DPIA thiếu trường, thiếu kênh, kênh có số khác 0 | `DPIA: thiếu <Lớp.trường>` / `DPIA: thiếu kênh <mô-đun>` | 7 |
| Datasheet thiếu hoặc thiếu mục | `DATASHEET: <bộ dữ liệu> thiếu <mục>` | 8 |

Lệnh in mọi lỗi trước khi thoát; mã thoát là mã nhỏ nhất khác 0 trong các bước lỗi.

## Lệnh `build`

Chạy `deps`, `versions` (với `--ledger` nếu có) rồi `check`. Dùng trong quickstart và trước khi nộp gói.

## Lược đồ đầu ra JSON

`phu-thuoc.json`:

```json
{
  "nguon": {"uv_lock_sha256": "<64 hex>", "pnpm_lock_sha256": "<64 hex>"},
  "dong": [
    {"he_sinh_thai": "python", "ten": "pydantic", "phien_ban": "x.y.z", "nhom": "san-pham", "truc_tiep": true,
     "spdx": "MIT", "nguon_spdx": "siêu dữ liệu", "phan_loai": "cho-phep", "nen_tang": null, "ly_do": null, "vai_duyet": null}
  ],
  "tong": {"python": 0, "node": 0, "cam": 0, "can_duyet": 0, "chua_xac_dinh": 0}
}
```

Giá trị trong ví dụ là chỗ giữ chỗ; số thật chỉ có sau khi chạy lệnh (AG8).
