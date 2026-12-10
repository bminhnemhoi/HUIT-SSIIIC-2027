# Hướng dẫn nhanh (Quickstart): kiểm chứng F29 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F29). Kiểm thử máy chủ dùng đồng hồ giả, máy
đội tổng hợp với cặp khóa sinh trong kiểm thử và cổng SMS giả lập của F05, nên không cần mạng, không cần mô hình ngôn ngữ
(`mode=OFFLINE`, `llm_provider=none`). Mọi đội, máy, số điện thoại là tổng hợp. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước
khi chạy lệnh in tiếng Việt. F29 cần thẻ nhiệm vụ và nút "Đã tới" của F15, vai `doi_truong` của F26 và bộ nối SMS của F05.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/test_field_models.py tests/test_field_devices.py tests/test_field_sync.py \
  tests/test_field_conflicts.py tests/test_team_safety.py tests/test_field_photos.py tests/test_field_sms.py \
  tests/test_field_contract.py tests/policy/test_team_sms_reply.py
uv run pytest -q tests/test_field_chaos.py   # 20 hạt giống, chạy lâu hơn
uv run pytest -q                             # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                           # phải 0 lỗi

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e field-offline field-conflicts team-safety field-privacy field-install smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_center_flow.py::test_full_rescue_flow`,
  `tests/test_api.py::test_team_status_requires_team_lead_or_commander`, `web/e2e/smoke.spec.ts`.
- `tests/test_field_chaos.py` báo 0 thao tác mất, 0 thao tác ghi nhận hai lần trên cả 20 hạt giống (SC-001).

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có gói `field/`, chưa có router, chưa có hai phụ
thuộc mới, chưa có tiến trình nền. Sau khi xong T007, T015, T008 cùng T039, và T058, bốn dòng phải in `True`.

```bash
python - <<'PY'
from pathlib import Path
print("gói field:", Path("src/cuunan/field").is_dir())
print("router field:", Path("src/cuunan/api/field.py").exists())
deps = Path("pyproject.toml").read_text(encoding="utf-8")
print("cryptography, python-multipart:", "cryptography" in deps, "python-multipart" in deps)
print("tiến trình nền /hien-truong:", Path("../web/public/sw-hien-truong.js").exists())
PY
```

## 3. Thử tay: mất mạng, xung đột, an toàn đội

Chạy API (`cd backend && uv run cuunan-api`) và web (`cd web && pnpm dev`). Mở `/hien-truong` trên trình duyệt di động mô phỏng (công
cụ nhà phát triển, khổ 390 điểm ảnh) với vai đội trưởng đội 3; mở bàn trực ở cửa sổ khác với vai cán bộ trực.

1. Đăng ký máy: người chỉ huy thêm máy cho thành viên đội 3 ở danh sách máy của đội. Trên ứng dụng, bật "chia sẻ vị trí khi làm
   nhiệm vụ".
2. Giao một sự vụ cho đội 3. Thẻ hiện trên ứng dụng. Tắt mạng của trình duyệt (chế độ "Offline" của công cụ nhà phát triển): nhãn
   "mất mạng" hiện.
3. Bấm "Nhận", "Đã tới", "Đã đưa ra an toàn": ba hàng "chờ đồng bộ". Đóng hẳn tab, mở lại `/hien-truong` khi vẫn mất mạng: thẻ và ba
   hàng còn nguyên.
4. Bật mạng: ba hàng biến mất trong vài giây; bàn trực thấy sự vụ đóng, mốc tới nơi đúng giờ đã bấm; trang Nhật ký có ba bản ghi
   `FIELD:ACTION`.
5. Xung đột: giao sự vụ mới cho đội 3, tắt mạng ở ứng dụng, trên bàn trực giao lại sự vụ cho đội 5, rồi ở ứng dụng bấm "Đã đưa ra an
   toàn" và bật mạng. Sự vụ không đóng; thẻ trên ứng dụng ghi "đang chờ bàn trực xác nhận" và khóa nút; bàn trực có một mục trong
   khung "Xung đột hiện trường" kèm hai phía. Chọn "áp thao tác của đội", nhập lý do: sự vụ đóng; Nhật ký có `FIELD:CONFLICT` và
   `FIELD:CONFLICT_RESOLVED`.
6. An toàn đội: chạy lại API với `CUUNAN_TEAM_SILENCE_MINUTES=2` (chỉ khi thử tay; mặc định 30), giao sự vụ cho đội 3, để ứng dụng gửi vị trí rồi tắt mạng. Sau 2 phút bàn
   trực hiện dòng "Đội 3 im lặng" kèm vị trí cuối; trạng thái sự vụ không đổi. Bấm "đã gọi", chọn kết quả: dòng đóng, Nhật ký có
   `TEAM:SILENT_CHECKED`.

## 4. Ảnh bằng chứng (T041)

1. Khi mất mạng, chụp 3 ảnh cho một sự vụ (trên máy tính: chọn tệp ảnh). Mỗi ảnh hiện "chờ đồng bộ" sau các thao tác trạng thái.
2. Bật mạng: ảnh vào sổ bằng chứng của sự vụ trên bàn trực, kèm giờ, tọa độ, tên đội; kích thước mỗi ảnh ≤ 1 MB.
3. Giao lại sự vụ cho đội khác rồi gửi thêm một ảnh: ảnh ở lại máy với nhãn "chưa gửi được" và lý do tiếng Việt; nút xóa ảnh dùng
   được.

## 5. Dữ liệu trên máy và báo mất máy (T048)

1. Khi thẻ còn trên máy, mở công cụ nhà phát triển, mục IndexedDB của `/hien-truong`: trường liên lạc ở dạng mã hóa, không thấy số
   điện thoại.
2. Đóng sự vụ trên bàn trực, để ứng dụng đồng bộ: thẻ chỉ còn mã phiếu; quét lại IndexedDB không thấy trường liên lạc của sự vụ đó.
3. Người chỉ huy bấm "báo mất máy" cho máy đang dùng: lần đồng bộ sau, ứng dụng xóa toàn bộ dữ liệu nhiệm vụ và về màn đăng ký; Nhật
   ký có `FIELD:DEVICE_REVOKED`.

## 6. SMS giả lập và nhãn kênh (T054)

Gửi tin qua cổng SMS giả lập của F05 với kịch bản `data/reference/field_sms_sim.json` (lệnh chạy kịch bản ghi ở quickstart của F05).

1. `TT <mã phiếu> 3` từ số đã đăng ký của đội đang được giao: sự vụ đóng; dòng thời gian sự vụ có nhãn "SMS" và "mô phỏng"; tin trả
   lời trong cổng giả lập là `[MO PHONG] DA GHI: ...`, không dấu.
2. `TT <mã phiếu> 5` từ cùng số: không đổi gì; tin trả lời là mẫu hướng dẫn cú pháp.
3. `TT nha toi ngap` và `TT <mã phiếu> 3` từ số chưa đăng ký: không sự vụ nào đổi trạng thái; cả hai tin hiện ở hàng tin mới của cổng
   tiếp nhận như tin người dân; Nhật ký có một dòng `FIELD:SECURITY` cho tin thứ hai, không chứa số thô.

## 7. Kết quả đo trên điện thoại thật (T061)

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`), đời máy và trình duyệt. Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Máy, trình duyệt | Commit |
|---|---|---|---|---|
| Mở lạnh khi mất mạng tới khi thấy thẻ và bốn nút | ≤ 3 giây | (điền khi chạy T061) | | |
| Gửi hết hàng 50 thao tác sau khi có mạng, phân vị 95 | ≤ 10 giây | | | |
| Kích thước ảnh sau nén, lớn nhất trong 10 ảnh | ≤ 1 MB | | | |
| Dung lượng dữ liệu trên máy với 10 thẻ và 20 ảnh chờ | ghi số, không có ngưỡng đạt | | | |

## 8. Chạy lại từ máy sạch (T066)

Làm lại mục 1, 3, 5 và 6 trên một máy chưa cài dự án, chặn mạng ngoài sau khi cài phụ thuộc. Ghi kết quả từng bước và mã commit vào
bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T066) | | |
