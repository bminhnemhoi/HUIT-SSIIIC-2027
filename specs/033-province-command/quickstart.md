# Hướng dẫn nhanh (Quickstart): kiểm chứng F33 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F33). Kiểm thử dùng bản mô phỏng ba xã, hai tỉnh,
nguồn nhịp mô phỏng, đồng hồ giả, bộ định tuyến giả và chặn mọi kết nối ra ngoài, nên không cần mạng, không cần nút biên, không cần mô
hình ngôn ngữ (`mode=OFFLINE`, `llm_provider=none`). Mọi tài khoản, đội và sự vụ là tổng hợp; chỉ cây đơn vị hành chính là thật. Trên
Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. F33 cần tài khoản, phiên và bảng quyền của F26 (kèm ba vai
mới), điểm leo thang và điểm duyệt của F14, lệnh trả về hàng chờ xã của F13, bước định vị của F08, danh mục luật của F18; câu hỏi "đóng
tuyến" cần bộ định tuyến của F23, câu hỏi "mực nước" cần phép tính của F40.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/test_province_models.py tests/test_org_tree.py tests/test_province_scope_matrix.py \
  tests/test_province_scope.py tests/test_province_overload.py tests/test_province_heatmap.py tests/test_province_picture.py \
  tests/test_province_support.py tests/test_commune_link_contract.py tests/test_commune_link_toggle.py \
  tests/test_province_takeover.py tests/test_province_whatif.py tests/test_province_handover.py tests/test_province_national.py \
  tests/policy/test_dispatch_scope.py tests/policy/test_national_export.py
uv run pytest -q -m postgres tests/test_province_rls.py   # cần Postgres của infra/docker-compose.yml (T103)
uv run pytest -q tests/test_province_load.py              # kiểm tải 100 xã, 5.000 sự vụ (T106)
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
python ../tools/check_licenses.py                         # `h3` Apache-2.0 phải qua (T034)

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e province smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_state_machine.py`, `tests/policy/test_pol_004_dispatch_approval.py`, `tests/test_geo.py`,
  `tests/test_api.py`, `tests/test_schema_sql.py`, kiểm thử của F13, F14, F26, `web/e2e/smoke.spec.ts`.
- `tests/test_province_scope_matrix.py`: 0 lần đọc ngoài phạm vi thành công trên mọi điểm × mọi vai (SC-002).
- `tests/test_commune_link_contract.py` đạt mọi ca với `commune_link_sim`; các ca `real` bị bỏ qua khi không có nút biên.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có gói màn tỉnh, chưa có điểm của màn tỉnh, chưa
có cây đơn vị, `Role` chưa có vai tỉnh. Sau khi xong T020, T025, T003 và T019, bốn dòng phải in `True`.

```bash
uv run python - <<'PY'
from pathlib import Path
from cuunan.domain.enums import Role
print("gói màn tỉnh:", Path("src/cuunan/province/scope.py").exists())
print("điểm của màn tỉnh:", Path("src/cuunan/api/province.py").exists())
print("cây đơn vị:", Path("../data/reference/org_units.csv").exists())
print("vai chi_huy_tinh:", "chi_huy_tinh" in {r.value for r in Role})
PY
```

## 3. Chạy bản mô phỏng để thử tay

Chạy API với bản mô phỏng và nhịp mô phỏng, rút ngắn các khoảng thời gian chỉ để thử tay, rồi chạy web:

```bash
cd backend
export CUUNAN_PROVINCE_SIM=1 CUUNAN_COMMUNE_LINK=sim CUUNAN_PROVINCE_BEAT_S=5
export CUUNAN_PROVINCE_OVERLOAD_RELEASE_S=60 CUUNAN_PROVINCE_SUPPORT_ALERT_S=30
export CUUNAN_PROVINCE_TAKEOVER_STALE_S=60 CUUNAN_PROVINCE_HANDOVER_REMIND_S=60
uv run cuunan-api
# cửa sổ khác
cd web && pnpm dev
```

`CUUNAN_PROVINCE_BEAT_S=5` đổi chu kỳ nhịp từ 30 xuống 5 giây, nên một xã mất kết nối sau khoảng 20 giây thay vì 2 phút. Tài khoản demo
của mỗi vai ở hai tỉnh nằm trong `data/province_sim/README.md`. Phát lại S1 bằng `POST /api/replay/start` ở `http://127.0.0.1:8000/docs`
(vai `quan_tri`, thân `{"speed": 600}`). Mọi màn hình của bản mô phỏng ghi "mô phỏng".

## 4. Thử tay: phạm vi (User Story 1)

1. Đăng nhập tài khoản `truc_tinh` của Đắk Lắk, mở `http://localhost:3000/tinh`: chỉ thấy sự vụ của các xã thuộc Đắk Lắk; không có xã
   nào của tỉnh tổng hợp thứ hai.
2. Đăng nhập tài khoản `truc_tinh` của tỉnh thứ hai ở cửa sổ khác, chép mã một sự vụ của tỉnh đó, mở `GET /api/incidents/{incident_id}`
   bằng tài khoản Đắk Lắk: 403 "Bạn không có quyền xem dữ liệu này.". Mở với một mã không tồn tại: cùng câu trả lời. Trang Nhật ký có
   một `ACCESS:CROSS_SCOPE_DENIED` có băm của mã, không có nội dung sự vụ.
3. Mở chi tiết một sự vụ của xã Hòa Thịnh bằng tài khoản `truc_tinh`: đọc được; không có nút "Duyệt", "Sửa mức". Gọi thẳng
   `POST /api/incidents/{incident_id}/review`: 403 kèm thông báo "Thao tác này thuộc bàn trực xã…".
4. Đăng nhập tài khoản `tong_hop_quoc_gia`: mọi điểm đọc sự vụ, đội, bản đồ nhiệt trả 403.

## 5. Thử tay: bức tranh chung (User Story 2)

1. Sau khi phát lại S1 chạy được vài phút: bản đồ nhiệt có ô ở phía đông tỉnh; ô "chưa có vị trí" đếm các sự vụ chưa có tọa độ.
2. Khi xã Hòa Thịnh có từ 3 P1 chưa có đội và tỷ lệ từ 50%, xã có viền "quá tải" trong ≤ 30 giây. Trang Nhật ký có một
   `PROVINCE:OVERLOAD_FLAG` kèm hai số và ngưỡng.
3. Gửi tin `POST /api/messages` với thân `{"text": "Nhà ngập tới mái, 3 người, ở Tây Hòa"}`: sự vụ nằm ở hàng "chưa rõ xã" với các xã ứng
   viên gồm Hòa Thịnh, Hòa Mỹ, Sơn Thành. Chọn Hòa Mỹ: sự vụ biến khỏi hàng và hiện ở bàn trực xã Hòa Mỹ; `PROVINCE:OWNER_SET` có
   người chọn và các xã ứng viên.
4. Bảng nguồn lực: ca nô, xe của tỉnh hiện từng đội; đội của xã chỉ hiện tổng theo trạng thái.

## 6. Thử tay: đề nghị hỗ trợ (User Story 3)

1. Ở bàn trực xã Hòa Thịnh (tài khoản `chi_huy` của xã), bấm "Đề nghị cấp trên hỗ trợ" cho một P1: màn tỉnh hiện đề nghị ở đầu hàng.
   Chờ 30 giây không nhận: màn tỉnh hiện cảnh báo một lần.
2. Tài khoản `truc_tinh` bấm "Tỉnh đã nhận": bàn trực xã hiện "tỉnh đã nhận". Bấm "Đề xuất đội của tỉnh": phương án ở trạng thái đề xuất
   chỉ có đội của tỉnh. Tài khoản `truc_tinh` bấm duyệt: bị chặn. Tài khoản `chi_huy_tinh` duyệt: sự vụ sang "đã giao đội"; bàn trực xã
   hiện "đã giao đội của tỉnh".
3. Leo thang một P1 khác, tài khoản `chi_huy_tinh` bấm "Trả lại" với lý do "đường vào bị chia cắt": bàn trực xã hiện "tỉnh trả lại"
   kèm lý do, sự vụ vẫn ở trạng thái leo thang.
4. Leo thang một P1 thứ ba, tỉnh nhận và đề xuất, rồi chỉ huy xã trả sự vụ về hàng chờ xã: đề nghị đóng "xã rút lại", phương án của
   tỉnh bị hủy.

## 7. Thử tay: tiếp quản, what-if, bàn giao ca, tổng quan quốc gia (User Story 4–7)

1. Tắt nhịp của xã Hòa Mỹ: `POST /api/province/sim/communes/22285:link` với thân `{"up": false}` (vai `quan_tri`). Sau khoảng 20 giây
   màn tỉnh ghi "mất kết nối từ …". Tài khoản `truc_tinh` thử giao một đội của xã Hòa Mỹ: bị chặn "cần chỉ huy tỉnh tiếp quản".
2. Tài khoản `chi_huy_tinh` bấm "Tiếp quản" với lý do "xã mất kết nối, có P1 chưa có đội": được. Giao đội của xã: được; bản ghi có
   `takeover_id`.
3. Bật lại nhịp (`{"up": true}`): tiếp quản vẫn hiệu lực. Bàn trực xã Hòa Mỹ hiện "Tỉnh đang tiếp quản từ …" và nút "Nhận lại quyền".
   Chờ 60 giây: màn tỉnh cảnh báo tiếp quản quá hạn. Chỉ huy xã bấm "Nhận lại quyền": `PROVINCE:TAKEOVER_ENDED` có `approver_id` là chỉ
   huy xã.
4. What-if: chọn "Đội rút", chọn một ca nô của tỉnh, chạy: bảng so sánh trước và sau ghi "mô phỏng", không có nút duyệt; hàng sự vụ và
   phương án không đổi. Kéo mực nước lên 0,5 m (khi có F40) và vẽ một vùng đóng (khi có F23); khi F23 chưa chạy, loại "đóng tuyến" bị
   tắt kèm lý do.
5. Bàn giao ca: bấm "Soạn bàn giao": bảy mục theo thứ tự, mục đầu là tiếp quản (nếu còn). Đăng nhập tài khoản tỉnh khác bấm "Đã nhận ca";
   `PROVINCE:SHIFT_HANDOVER` có mã băm nội dung.
6. Tổng quan quốc gia: tài khoản `chi_huy_tinh` của Đắk Lắk mở bản xem trước, duyệt xuất: tải được JSON và CSV, ghi "mô phỏng". Tài
   khoản `tong_hop_quoc_gia` tải được tệp vừa xuất. Đổi tên một xã của tỉnh tổng hợp thứ hai trong `data/province_sim/` thành chuỗi có
   dáng số điện thoại tổng hợp, chạy lại API, xuất bằng `chi_huy_tinh` của tỉnh đó: luật chặn kèm tên trường; nhật ký ghi lần bị chặn.
   Trả tên xã về như cũ (ca này đã có trong `tests/policy/test_national_export.py`).

## 8. Kết quả đo

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`). Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Nguồn | Commit |
|---|---|---|---|---|
| Thời gian đánh dấu quá tải sau khi dữ liệu đổi, phân vị 95 (SC-001) | ≤ 30 giây | (điền khi chạy T106) | `tests/test_province_load.py` | |
| Lần đọc ngoài phạm vi thành công trên bộ kiểm thử phạm vi (SC-002) | 0 | | `tests/test_province_scope_matrix.py` | |
| Lệnh giao đội của xã mất kết nối khi chưa có tiếp quản (SC-003) | 0 | | toàn bộ kiểm thử, phát lại, diễn tập | |
| Thay đổi trạng thái thật sau mọi lần chạy what-if (SC-004) | 0 | | `tests/test_province_whatif.py` | |
| Trường hay giá trị dữ liệu cá nhân trong bản tổng quan đã xuất (SC-005) | 0 | | `tests/test_province_national.py`, `tests/policy/test_national_export.py` | |
| Thời gian mở và vẽ xong màn tỉnh với 100 xã, 5.000 sự vụ mở (SC-006), trên máy dev và trên máy của trung tâm tỉnh | ≤ 3 giây | (điền khi chạy T106, T107) | `tests/test_province_load.py`, diễn tập | |
| Thời gian từ đề nghị hỗ trợ tới "tỉnh đã nhận" và tới lúc đội của tỉnh được giao; từ lúc xã mất kết nối tới lúc tiếp quản (SC-007) | ghi số, không có ngưỡng đạt | (điền khi chạy T107) | diễn tập thí điểm | |

## 9. Bộ kiểm thử hợp đồng với nhịp thật (T077, chỉ khi F34 có nút biên)

Chạy trên môi trường thử có nút biên, không dùng dữ liệu của người dân:

```bash
cd backend
uv run pytest -m real tests/test_commune_link_contract.py --source edge --report ../infra/edge/commune-link-contract.json
```

Báo cáo ghi nguồn, mã commit, ngày, ca đạt và không đạt. Ca không đạt thì ghi rõ, không sửa ca. `CUUNAN_COMMUNE_LINK=edge` chỉ được
nhận khi báo cáo đạt mọi ca và trùng mã commit đang chạy.

## 10. Chạy lại từ máy sạch (T108)

Làm lại mục 1, 3, 4, 5, 6 và 7 trên một máy chưa cài dự án, chặn mạng ngoài sau khi cài phụ thuộc. Ghi kết quả từng bước và mã commit
vào bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T108) | | |
