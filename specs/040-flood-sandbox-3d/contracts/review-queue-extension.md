# Hợp đồng: mở rộng hàng rà soát của F38 cho danh sách theo dõi mô phỏng

F38 giữ hàng rà soát (PR #25, `specs/038-silent-households/`). F40 thêm một nguồn dòng thứ hai. Tệp này là đề nghị gửi chủ
F38; khi gộp, FR-003 và research R-02 của F38 được cập nhật theo.

## 1. Thành phần của hàng rà soát

```text
rows = [dòng của hộ trong vùng ngập thật ở "chưa rõ" hoặc "mất liên lạc"]          # như F38 hiện tại, basis = vung_ngap
     + [dòng của hộ trong SimulatedWatch hiệu lực của xã
          mà trạng thái HIỆN TẠI là "chưa rõ" hoặc "mất liên lạc"
          và KHÔNG có trong phần trên]                                              # basis = mo_phong
     + [dòng của hộ nằm ngoài ảnh vệ tinh, cùng hai trạng thái, KHÔNG có ở hai phần trên]   # basis = ngoai_anh (F38, 02/01/2027)
```

- Mỗi phần xếp theo đúng thứ tự của F38 (người không tự di chuyển được, người sống một mình hoặc trẻ sơ sinh, nhà một tầng, im
  lặng lâu nhất). Phần `mo_phong` luôn đứng sau toàn bộ phần `vung_ngap`, kể cả khi một hộ mô phỏng có cờ nặng hơn
  (AC-F40-18).
- Hộ của danh sách theo dõi đã đổi sang trạng thái rõ (đã sơ tán, ở lại an toàn, cần hỗ trợ, đã kiểm tra) thì không còn dòng.
- Hộ vừa ở vùng ngập thật vừa ở danh sách theo dõi: chỉ một dòng, `basis = vung_ngap` (AC-F40-20).
- Phân trang tính trên danh sách đã hợp.

## 2. Những gì không đổi

- **Độ phủ** (`GET /api/households/coverage`): mẫu số vẫn là số hộ trong vùng ngập thật; danh sách theo dõi không làm đổi tử số
  hay mẫu số (AC-F40-18).
- Hàng rà soát vẫn không tự tạo sự vụ, gửi tin hay điều đội (FR-004 của F38). Dòng `mo_phong` có cùng hai gợi ý "gọi xác minh"
  hoặc "đi kiểm tra" và cùng nút tạo sự vụ kiểm tra do người bấm.
- Bản đồ im lặng của F38 chỉ vẽ hộ trong vùng ngập thật; hộ mô phỏng chỉ hiện trên sa bàn.

## 3. Đóng đợt

`POST /api/households/episode:close` (vai `chi_huy`) gọi thêm `sandbox.expire_watch(commune_code, episode_id)`: bản ghi hiệu lực
chuyển `active = false`, `ended_reason = dong_dot`, ghi `SANDBOX:WATCH_EXPIRED`.

## 4. Kiểm thử thuộc F40 (chạy trên mã của F38)

| Kiểm thử | Kịch bản |
|---|---|
| `backend/tests/test_sandbox_review.py::test_simulated_rows_after_flood_rows` | AC-F40-18 |
| `backend/tests/test_sandbox_review.py::test_coverage_unchanged_by_watch` | AC-F40-18 |
| `backend/tests/test_sandbox_review.py::test_household_in_both_sources_has_one_flood_row` | AC-F40-20 |
| `backend/tests/test_sandbox_review.py::test_known_status_drops_simulated_row` | AC-F40-18 |
| `backend/tests/test_sandbox_watch.py::test_episode_close_expires_watch` | AC-F40-19 |
