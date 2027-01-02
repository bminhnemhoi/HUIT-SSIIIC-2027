# Hướng dẫn nhanh (Quickstart): kiểm chứng F36 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F36) và từ dòng lệnh `cuunan-interop` của T016.
Kiểm thử chạy `cuunan-api` (đã gắn ứng dụng đối tác) và bản giả lập trong cùng tiến trình qua khung kiểm thử (T023), khóa của đối tác và khóa ký
sinh mới mỗi lần chạy, mọi socket ra ngoài bị chặn trừ `127.0.0.1`, nên không cần mạng, không cần đối tác thật (`mode=OFFLINE`,
`llm_provider=none`). Mọi đối tác là hồ sơ mô phỏng trong `data/reference/interop/sim_partners.json`; mọi sự vụ, tin và dòng bản đồ là tổng
hợp, số liên lạc chỉ trong dải `0900000xxx`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. F36 cần bản đã
duyệt của F17, cổng tiếp nhận `accept()` của F05, checkpointer của F03, bảng quyền của F26, bản tổng quan của F33 và `REAL_ADAPTER_VARS` của
F35.

**Phần chạy được từ 24/12/2026** (bản cắt gọn, một bàn 113 mô phỏng trong tiến trình; các lệnh còn lại của tệp này thuộc bản đầy đủ, chưa chạy được):

```bash
cd backend
uv run python -m cuunan.interop            # diễn lại: xem trước, đề xuất, duyệt, mã tiếp nhận, trạng thái, mất kết nối
uv run pytest -q tests/interop/ tests/policy/test_pol_019_gui_doi_tac.py
```

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync --extra interop
uv run pytest -q tests/interop/ tests/policy/test_pol_019_gui_doi_tac.py -m "not postgres and not slow"
uv run pytest -q -m slow tests/interop/test_volunteer_perf.py          # nhập 1.000 dòng ≤ 5 phút (T117)
uv run pytest -q tests/interop/test_interop_perf.py                     # ký, kiểm lược đồ, chiếu, SC-005 (T139)
uv run pytest -q -m postgres tests/interop/test_interop_postgres.py     # cần Postgres của infra/docker-compose.yml (T134)
uv run pytest -q tests/interop/contract/                                # bản thật in "bỏ qua: chưa có kết nối thật"
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
python ../tools/check_licenses.py                         # nhóm interop: chỉ Apache-2.0, BSD-3-Clause, MIT

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e interop smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_api.py`, `tests/test_ledger.py`, `tests/policy/test_*.py`, `tests/test_center_flow.py`,
  `tests/test_schema_sql.py`, `tests/test_check_licenses.py`, kiểm thử của F05, F10, F17, F26, F35 (`test_guard.py`),
  `web/e2e/smoke.spec.ts`.
- `tests/interop/contract/test_partner_contract.py::test_contract_sim_and_real_skip`: bốn đối tác "đạt" với bản giả lập, "bỏ qua" với bản
  thật; không ca nào của bản thật ra "đạt" (AC-F36-26).
- `tests/interop/test_field_scan.py::test_no_field_outside_agreement_on_s1`: 0 khóa ngoài thỏa thuận trên S1 (SC-002).
- Cài thiếu nhóm `interop` thì `uv run cuunan-api` vẫn chạy như cũ (không gắn `/interop/v1`); `uv run cuunan-interop serve` báo "cần `uv sync --extra interop`" và
  thoát (T015).

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (10/12/2026) và in năm dòng `False`: chưa có gói liên thông, cấu hình chưa có khóa liên thông,
chưa có chủ thể đối tác, chưa có hành động gửi đối tác, chưa có lược đồ OASIS. Sau khi xong T033, T014, T020 và T019, năm dòng phải in
`True`. Đoạn này tạo `backend/.venv` nếu chưa có; xóa đi sau khi chạy trên một worktree chỉ dùng để đọc.

```bash
uv run python - <<'PY'
from pathlib import Path
from typing import get_args
from cuunan.config import Settings
from cuunan.domain.enums import ActorKind
from cuunan.domain.models import ProposedAction
print("gói liên thông:", Path("src/cuunan/interop/signing.py").exists())
print("cấu hình liên thông:", "interop_mode" in Settings.model_fields)
print("chủ thể đối tác:", "partner" in {k.value for k in ActorKind})
print("hành động gửi đối tác:", "GUI_DOI_TAC" in get_args(ProposedAction.model_fields["action"].annotation))
print("lược đồ OASIS:", Path("src/cuunan/interop/schemas/oasis/CAP-v1.2.xsd").exists())
PY
```

## 3. Chạy để thử tay trên một máy

Ba tiến trình: `cuunan-api` ở cổng 8000 (đã gắn `/interop/v1`), bản giả lập 113 ở cổng 8300, web ở cổng 3000. Cổng 8300 mới
không trùng cổng 8100 của bộ giả lập đường truyền F34 và cổng 8200 của phòng diễn tập F35. Lần đầu chạy ở `CUUNAN_INTEROP_MODE=simulator`, khóa
ký nhãn `thi_diem` và khóa cấp mã sinh trong `backend/.state/` (T032, T062).

```bash
# thử từ chối khởi động bộ nối thật (AC-F36-28): in đúng điều kiện còn thiếu, không tạo bộ nối
cd backend
CUUNAN_INTEROP_MODE=real uv run cuunan-api; echo "mã thoát $?"
# biến của bộ nối thật nằm trong danh sách từ chối của phòng diễn tập F35 (T101): mã thoát 3, in tên biến
CUUNAN_INTEROP_REAL_TONG_DAI_113_URL=http://127.0.0.1:9 CUUNAN_DRILL_DATA_DIR=.state/drill-thu uv run cuunan-drill serve; echo "mã thoát $?"

# cửa sổ 1: API bàn trực và giao diện cho đối tác
uv run cuunan-api                                             # http://127.0.0.1:8000/interop/v1/openapi.json
# cửa sổ 2: bản giả lập 113
uv run cuunan-interop sim --partner tong_dai_113 --port 8300
# cửa sổ 3: web
cd ../web && pnpm dev                                         # http://localhost:3000
```

Dừng mọi tiến trình bằng Ctrl-C khi thử xong; xóa `backend/.state/drill-thu` nếu đã tạo.

## 4. Thử tay: CAP ký số và gói EDXL (User Story 1, 2)

1. Phát lại S1 (`uv run cuunan-replay`), rồi trên màn Báo cáo dựng báo cáo nhanh và để chỉ huy duyệt (F17).
2. Bấm "Tải CAP đã ký": tệp có `<status>Exercise</status>` và phần tử `Signature` là con cuối của `alert` (AC-F36-07, AC-F36-10). Kiểm
   không cần mạng:

   ```bash
   uv run cuunan-interop keys export > /tmp/bo-khoa.json
   uv run cuunan-interop verify ~/Downloads/<tệp CAP>.xml --keys /tmp/bo-khoa.json     # hop_le, nhãn thi_diem, mã thoát 0
   sed -i 's/<severity>Severe</<severity>Minor</' ~/Downloads/<tệp CAP>.xml
   uv run cuunan-interop verify ~/Downloads/<tệp CAP>.xml --keys /tmp/bo-khoa.json     # bi_sua, mã thoát 1 (AC-F36-01)
   ```

3. Bấm "Tải gói EDXL": gói có phần đầu (mã gói, đơn vị gửi, giờ gửi, hạn dùng, trạng thái `Exercise`), một nội dung EDXL-SitRep và mã băm
   từng nội dung; con số trong EDXL-SitRep bằng con số trên màn báo cáo (AC-F36-02, AC-F36-11, AC-F36-12). Ca nội dung sai lược đồ kiểm bằng
   `tests/interop/test_packages.py::test_invalid_content_blocks_package` (T044), không thử tay.
4. Gửi bản tổng quan quốc gia từ màn tỉnh (F33) kiểm bằng `web/e2e/interop.spec.ts` ca "send national overview" (AC-F36-13).

## 5. Thử tay: đối tác gọi giao diện lập trình (User Story 3, 6)

1. Ở `http://localhost:3000/quan-tri/lien-thong`, quản trị nhập hồ sơ đối tác mô phỏng "Tổng đài 113 (mô phỏng)": loại, vùng (xã 22276),
   phạm vi `incident.read`, danh sách trường, thỏa thuận. Lưu thiếu thỏa thuận: bị từ chối (AC-F36-29). Kích hoạt bằng chính người vừa nhập: bị
   từ chối; người thứ hai có vai chỉ huy kích hoạt được (AC-F36-30).
2. Đăng ký khóa công khai của đối tác mô phỏng, rồi chạy tệp ví dụ `docs/lien-thong/vi-du-doi-tac.py` theo
   `docs/lien-thong/huong-dan-doi-tac.md` (T070): lấy mã ở `POST /interop/v1/oauth/token`, đọc `GET /interop/v1/incidents`. Trả lời chỉ có
   trường của thỏa thuận, vị trí làm tròn theo hồ sơ (AC-F36-15, AC-F36-16).
3. Gỡ phạm vi `incident.read` ở một phiên bản hồ sơ mới rồi gọi lại: 403 kèm thân `application/problem+json` có `title` tiếng Việt (AC-F36-03).
   Tạm dừng đối tác: mã còn hạn bị từ chối trong ≤ 60 giây `[Mục tiêu]` (AC-F36-20).
4. Trên thẻ sổ lời gọi, lọc theo đối tác: mỗi lời gọi ở bước 2 và 3 có đúng một dòng; bấm "Kiểm chuỗi" (hoặc
   `uv run cuunan-interop calls verify`): nguyên vẹn (AC-F36-18).
5. `uv run cuunan-interop agreement-template > /tmp/mau.md`: bảng trường khớp danh mục, có dòng "chưa duyệt pháp lý" (AC-F36-31).

## 6. Thử tay: thẻ chuyển giao gửi 113 mô phỏng (User Story 4, 5)

1. Trên bàn trực mở một sự vụ P1 có thẻ chuyển giao chọn 113 (F12). Nút "Gửi điện tử tới 113" hiện cạnh nút gọi; hộp xem trước liệt kê
   từng trường, mỗi trường có nhãn "theo thỏa thuận"; ô "gửi kèm số liên lạc" chỉ hiện khi thỏa thuận cho (AC-F36-21, AC-F36-23).
2. Bấm gửi: thẻ vào hàng chờ chỉ huy cạnh đề xuất điều động, chưa gì rời hệ thống (`GET http://127.0.0.1:8300/_sim/received` rỗng). Chỉ
   huy duyệt: bản giả lập nhận gói, bàn trực hiện mã `MP-113-…`, huy hiệu "mô phỏng", rồi lần lượt "đã nhận", "đã điều lực lượng", "đã
   đóng" theo 113; trạng thái sự vụ của xã không đổi (AC-F36-04, AC-F36-06, AC-F36-24, AC-F36-27).
3. Dừng bản giả lập rồi chạy lại ở chế độ lỗi: `uv run cuunan-interop sim --partner tong_dai_113 --port 8300 --fault down` (hoặc đổi chế
   độ lúc chạy qua `POST /_sim/fault`, T100). Gửi một thẻ khác: chip "đang thử lại",
   nút gọi 113 vẫn hiện và bấm được; mọi lần gửi lại có cùng `Idempotency-Key`; hết lượt thì thẻ báo "gọi 113" (AC-F36-22, AC-F36-25).
4. Sự vụ người dân gõ "nhà tôi ở thôn Phú Thứ, nước tới cổ ông nội, số 0900000123": khi không đánh dấu "gửi kèm số liên lạc", gói trong
   `/_sim/received` không có số; số không có trong bản lưu, checkpoint hay nhật ký (AC-F36-23, kiểm bằng
   `tests/interop/test_handoff_contact.py::test_contact_only_with_agreement_and_flag`).

## 7. Thử tay: bản đồ tình nguyện và ca chuyển về (User Story 7, 8, 9)

User Story 8 và 9 là đợt 2 (có đối tác thật): bước 3 và 4 chạy khi T126–T133 xong; đợt 1 chỉ làm bước 1 và 2.

1. Ở thẻ "Nguồn bản đồ tình nguyện", nhập `data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.csv` với nguồn
   `data/reference/volunteer_sources/s1-ban-do-mau.json`: báo cáo nhập ghi số dòng thành tin, số dòng bị từ chối kèm lý do; dòng chép lại tin
   của S1 gộp vào sự vụ đã có; số điện thoại bị che như mọi kênh (AC-F36-05, AC-F36-32, AC-F36-35).
2. Nhập lại cùng tệp: 0 tin mới (AC-F36-33). Mở một sự vụ có dòng bản đồ: điểm tin cậy ghi dòng bản đồ là nguồn gián tiếp, mức P1 không đổi
   (AC-F36-34).
3. Ca đối tác chuyển về (`POST /interop/v1/referrals` bằng tệp ví dụ ở mục 5) trong vùng: thành tin gốc kênh đối tác có mã phiếu, hàng đợi hiện
   nhãn kênh mang tên đối tác (T130); ca có trường `priority` bị từ chối `FIELD_FORBIDDEN`; ca ngoài vùng bị từ chối (AC-F36-36, AC-F36-37).
4. Máy chủ công cụ cho tác tử (đợt 2, bật ở GĐ4) kiểm bằng `tests/interop/test_mcp.py` (T131, T132), không thử tay (AC-F36-38, AC-F36-39).

## 8. Kết quả đo (điền khi chạy; không điền số chưa đo)

| Chỉ số | Mục tiêu | Kết quả | Ngày, mã commit, máy, cỡ mẫu |
|---|---|---|---|
| SC-001 bản ký đúng kiểm hợp lệ, bản sửa một ký tự kiểm thất bại | 100% [Mục tiêu] | chưa đo | |
| SC-002 trường ngoài thỏa thuận trong trả lời và bản gửi trên S1 | 0 [Mục tiêu] | chưa đo | |
| SC-003 bản gửi rời hệ thống khi chưa có người duyệt và luật cho phép | 0 [Mục tiêu] | chưa đo | |
| SC-004 lời gọi có đúng một dòng sổ, chuỗi nguyên vẹn | 100% [Mục tiêu] | chưa đo | |
| SC-005 thẻ đã duyệt có mã tiếp nhận của bản giả lập 113, p95 | ≤ 10 giây [Mục tiêu] | chưa đo | |
| SC-006 nhập tệp bản đồ 1.000 dòng | ≤ 5 phút [Mục tiêu] | chưa đo | |
| SC-006 tin mới khi nhập lại cùng tệp | 0 [Mục tiêu] | chưa đo | |
| SC-007 thu hồi đối tác hay khóa có hiệu lực với mọi mã đang dùng | ≤ 60 giây [Mục tiêu] | chưa đo | |
| SC-008 tệp CAP, EDXL-SitRep, EDXL-DE hợp lệ theo lược đồ OASIS, không mạng | 100% [Mục tiêu] | chưa đo | |
| Ký một bản CAP | ≤ 200 ms [Mục tiêu] | chưa đo | |
| Kiểm lược đồ một gói | ≤ 1 giây [Mục tiêu] | chưa đo | |
| Chiếu 100 sự vụ | ≤ 100 ms [Mục tiêu] | chưa đo | |

Kiểm thử ứng với từng chỉ số: SC-001 `tests/interop/test_cap_signing.py::test_signed_cap_verifies_and_tamper_fails`; SC-002
`tests/interop/test_field_scan.py::test_no_field_outside_agreement_on_s1`; SC-003
`tests/interop/test_handoff_flow.py::test_handoff_sent_only_after_approval_and_policy`; SC-004
`tests/interop/test_calllog.py::test_call_log_one_row_chain_anchor`; SC-005 `tests/interop/test_interop_perf.py::test_handoff_ack_p95_under_10s`;
SC-006 `tests/interop/test_volunteer_perf.py::test_import_1000_rows_under_5_min`; SC-007
`tests/interop/test_revocation.py::test_revocation_effective_within_cache`; SC-008 `tests/interop/test_edxl_sitrep.py::test_sitrep_edxl_valid_and_packable`
cùng `tests/interop/test_schemas.py::test_schema_loader_offline`. Số đo trên bản giả lập luôn ghi kèm câu "đo trên bản giả lập, không phải
kết nối thật".
