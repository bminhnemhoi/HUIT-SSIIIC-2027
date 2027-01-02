# Mô hình dữ liệu (Phase 1): F28 — Gói minh bạch và tuân thủ

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

F28 không thêm hợp đồng miền vào `backend/src/cuunan/domain/`. Các cấu trúc dưới đây là định dạng tệp của gói minh bạch
(`docs/minh-bach/`), đọc và ghi bằng `tools/transparency_pack.py` (mới) và kiểm bằng `backend/tests/test_transparency_pack.py`
(mới). Mọi tệp chỉ chứa tên trường, số đếm và dữ liệu tổng hợp; không có dữ liệu cá nhân của người dân (FR-019).

## 1. DependencyRow (dòng phụ thuộc, `docs/minh-bach/phu-thuoc.json`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `he_sinh_thai` | `"python"` \| `"node"` | bắt buộc |
| `ten` | chuỗi | tên chuẩn hóa (chữ thường, `_` → `-` cho Python) |
| `phien_ban` | chuỗi | đúng như tệp khóa |
| `nhom` | `"san-pham"` \| `"tuy-chon"` \| `"phat-trien"` | theo research.md R3 |
| `truc_tiep` | bool | khai trực tiếp trong `backend/pyproject.toml` hoặc `web/package.json` |
| `spdx` | chuỗi \| `"chưa xác định"` | biểu thức SPDX hợp lệ hoặc nhãn chưa xác định |
| `nguon_spdx` | `"siêu dữ liệu"` \| `"ánh xạ"` \| `"không có"` | `"không có"` ⇔ `spdx == "chưa xác định"` |
| `phan_loai` | `"cho-phep"` \| `"can-duyet"` \| `"cam"` \| `"chua-xac-dinh"` | từ `classify()` của `tools/check_licenses.py` sau khi ánh xạ |
| `nen_tang` | chuỗi \| null | điều kiện nền tảng của tệp khóa (ví dụ `sys_platform != 'win32'`) |
| `ly_do` | chuỗi \| null | bắt buộc khi `phan_loai` ∈ {`can-duyet`, `chua-xac-dinh`} và `nhom` ≠ `phat-trien` |
| `vai_duyet` | chuỗi \| null | "Vai A"; bắt buộc cùng điều kiện với `ly_do` |

**Validator**: số dòng `python` bằng số `[[package]]` trong `backend/uv.lock` trừ dự án `cuunan`; số dòng `node` bằng số
khóa trong mục `packages` của tài liệu YAML thứ hai của `web/pnpm-lock.yaml`; không dòng nào `cam` ở nhóm `san-pham` hay
`tuy-chon`; tệp sắp xếp theo (`he_sinh_thai`, `ten`, `phien_ban`).

## 2. LicenseMapping và LicenseException (`docs/minh-bach/giay-phep-anh-xa.json`, viết tay)

```json
{
  "anh_xa": [
    {"chuoi": "MIT License", "spdx": "MIT", "vai_duyet": "Vai A", "ngay_duyet": "dd/mm/yyyy"},
    {"goi": "ten-goi", "phien_ban": "x.y.z", "spdx": "BSD-3-Clause", "vai_duyet": "Vai A", "ngay_duyet": "dd/mm/yyyy", "ghi_chu": "đọc tệp LICENSE trong gói"}
  ],
  "ngoai_le": [
    {"goi": "ten-goi", "spdx": "MPL-2.0", "ly_do": "gián tiếp, dùng nguyên bản, không sửa mã", "vai_duyet": "Vai A", "ngay_duyet": "dd/mm/yyyy"}
  ]
}
```

Ánh xạ theo `chuoi` áp cho nhãn phân loại; ánh xạ theo (`goi`, `phien_ban`) áp cho văn bản tự do và cho nhãn mơ hồ như
"BSD License". Dòng thiếu `vai_duyet` hoặc `ngay_duyet` bị bỏ qua và bước kiểm báo lỗi.

## 3. VersionRow (dòng phiên bản, `docs/minh-bach/phien-ban.md`)

| Trường | Ràng buộc |
|---|---|
| `loai` | `bo-quy-tac` (`ruleset_version`) \| `mo-hinh` (`model_version`) \| `bo-luat` (khóa `policy_version` trong tải trọng) |
| `gia_tri` | chuỗi phiên bản như trong nhật ký hoặc trong mã |
| `so_ban_ghi` | số nguyên ≥ 0 |
| `dau`, `cuoi` | `at` của bản ghi đầu và cuối mang giá trị này; trống khi `nguon` là mã |
| `nguon` | `nhat-ky` \| `khai-trong-ma` (nhãn hiển thị "khai trong mã, chưa thấy trong nhật ký") |

Đầu bảng ghi: tệp nhật ký đã đọc (đường dẫn tương đối), số bản ghi, `hash` của bản ghi cuối, kết quả kiểm chuỗi. Không có
cột nào lấy từ tải trọng ngoài `policy_version`.

## 4. ModelCardMetric (dòng chỉ số trong `docs/minh-bach/the-mo-hinh.md`)

Bảng Markdown có cột: `Thành phần | Chỉ số | Giá trị | Nguồn | Nhãn`. Quy tắc:

- `Nguồn` dạng `eval/results/<id>/report.json#<tên chỉ số>` ⇒ bước kiểm mở tệp; `mode` phải là `ket-qua`;
  `summary.dataset_role` ∈ {`giu-rieng`, `hieu-chuan`}; băm trong `summary.files` khớp `eval/FROZEN.md`; `Giá trị` khớp
  `value`.
- `Nguồn` trống ⇒ `Nhãn` phải là `[Mục tiêu]`.
- `summary.dataset_role == "phat-trien"` hoặc `mode == "kham-pha"` ⇒ lỗi, kể cả khi có nhãn.

Các mục bắt buộc khác của thẻ: Thành phần (bộ trích xuất quy tắc, mô hình ngôn ngữ cục bộ, mô hình đám mây, công thức xếp
mức, bộ giải điều động, bộ luật chính sách); Mục đích dùng; Cách dùng ngoài phạm vi; Mô hình thật đã dùng ở từng lượt đo
và buổi demo (tên, phiên bản, giấy phép, nơi chạy, nhãn nguồn); Giới hạn; Ca hỏng đã biết; Phiên bản (nhúng
`docs/minh-bach/phien-ban.md`).

## 5. DpiaFieldRow (dòng trường dữ liệu, `docs/minh-bach/dpia.md` mục "Trường dữ liệu")

| Cột | Ràng buộc |
|---|---|
| `Hợp đồng.trường` | đúng tên lớp và tên trường trong `backend/src/cuunan/domain/models.py`, `backend/src/cuunan/api/schemas.py`, hai lớp quyết định của `backend/src/cuunan/service/center.py` hoặc dòng `PiiVault.so_that` cho kho dữ liệu cá nhân; mỗi cặp đúng một dòng |
| `Loại` | `cá nhân` \| `cá nhân nhạy cảm` \| `không phải cá nhân` |
| `Mục đích`, `Cơ sở pháp lý`, `Nơi lưu`, `Thời hạn lưu`, `Ai được xem`, `Ra khỏi hệ thống` | không trống khi `Loại` khác `không phải cá nhân` |

Bước kiểm: tập cặp (lớp, trường) từ `model_fields` của 13 hợp đồng miền, của 7 lớp trong `backend/src/cuunan/api/schemas.py`
(`MessageIn`, `MessageOut`, `PriorityIn`, `CallbackIn`, `LocationIn`, `TeamUpdateIn`, `ReplayIn`) và của `ReviewDecision`,
`PlanDecision` (`backend/src/cuunan/service/center.py:80-88`), cộng dòng `PiiVault.so_that`, phải bằng tập cặp trong bảng;
trường vị trí, sức khỏe, nhóm dễ tổn thương (`Location.*` tọa độ, `LocationIn.lat`, `LocationIn.lon`,
`ExtractedRequest.vulnerable`, `ExtractedRequest.hazards` khi có mô tả thương tích) phải là `cá nhân nhạy cảm`;
`MessageIn.phone`, `PiiVault.so_that` và mọi ô ghi chú tự do (`MessageIn.text`, `PriorityIn.reason`, `CallbackIn.note`,
`LocationIn.note`, `TeamUpdateIn.note`, `ReviewDecision.reason`, `PlanDecision.note`) không được là `không phải cá nhân`.
Lý do: số điện thoại thô chỉ đi qua `MessageIn.phone` (`backend/src/cuunan/api/schemas.py:13-18`) rồi vào kho dữ liệu cá
nhân (`backend/src/cuunan/nlp/normalize.py:107-128`); 13 hợp đồng miền chỉ mang `contact_ref`.

## 6. OutboundChannel (kênh ra ngoài, `docs/minh-bach/dpia.md` mục "Luồng dữ liệu ra ngoài")

Cột: `Kênh | Mô-đun | Chế độ bật | Nơi đặt máy chủ nhận | Dữ liệu đi qua | Biện pháp chặn | Kiểm thử | Dữ liệu cá nhân thật ra nước ngoài`.
Cột cuối chỉ nhận `0`. Bước kiểm: mọi mô-đun trong `backend/src/cuunan/` nhập `httpx`, `anthropic`, `urllib.request`,
`http.client` hoặc `socket` có mặt ở cột `Mô-đun`; dòng thư viện phụ trợ gửi vết chạy có mặt với chế độ "tắt mặc định".

## 7. OpenRisk (rủi ro mở, `docs/minh-bach/dpia.md` và `docs/minh-bach/chinh-sach-luu-giu.md`)

Cột: `Mã | Mô tả | Tính năng sửa | Kiểm thử đóng rủi ro | Trạng thái (mở/đóng)`. Rủi ro chỉ được ghi "đóng" khi kiểm thử
ở cột 4 có trong repo. Rủi ro tối thiểu ở f79e2cc: che số máy bàn và họ tên (F06, F18); ghi chú tự do, lý do tự do và tọa độ trong
nhật ký (F02); kho dữ liệu cá nhân trong bộ nhớ không xóa theo hạn (F05 giữ kho dữ liệu cá nhân, đang làm; F26 cho quyền xem số thật).

## 8. RetentionRule (`docs/minh-bach/chinh-sach-luu-giu.md`)

Cột: `Loại dữ liệu | Thời hạn | Căn cứ | Cách xóa hoặc ẩn danh | Chỗ thực thi | Trạng thái thực thi | Tính năng chịu trách nhiệm`.
Tám loại bắt buộc: tin gốc, kho dữ liệu cá nhân, sự vụ, nhật ký quyết định, bộ đệm kết quả mô hình, bản ghi phát lại, dữ
liệu đánh giá, tài khoản người dùng. Thời hạn chưa chốt mang `[Mục tiêu]`.

## 9. Datasheet (`datasheet.md` cạnh mỗi bộ dữ liệu)

Mục bắt buộc (theo `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md`): Mục đích; Nguồn và mẫu hình; Cách sinh; Tổng
hợp hay thật; Quy ước dữ liệu cá nhân; Trạng thái rà nhãn; Vai trò trong đánh giá; Giấy phép; Giới hạn. Bộ dữ liệu được
nhận diện là: mỗi thư mục con của `data/scenarios/`; mỗi tệp trong `data/reference/`; mỗi tệp `.yaml` trong `eval/cases/`.
Một datasheet có thể phủ nhiều tệp nếu có mục riêng cho từng tệp.

## 10. Quy tắc tất định

Sắp xếp mọi danh sách; JSON ghi `ensure_ascii=False`, `indent=2`, `sort_keys=True`, kết thúc bằng một dòng mới; Markdown
không có dấu thời gian chạy (chỉ commit của tệp khóa và băm của nhật ký); hai lần chạy liên tiếp cho cùng byte (SC-004).
