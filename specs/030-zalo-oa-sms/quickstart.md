# Hướng dẫn nhanh (Quickstart): kiểm chứng F30 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F30). Kiểm thử dùng ba bản giả lập (tài khoản
chính thức, SMS hai chiều, ứng dụng nhỏ), đồng hồ giả và chặn mọi kết nối ra ngoài, nên không cần mạng, không cần tài khoản nhà cung
cấp, không cần mô hình ngôn ngữ (`mode=OFFLINE`, `llm_provider=none`). Mọi số điện thoại, mã người dùng, sự kiện là tổng hợp. Trên
Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. F30 cần `accept` và bản giả lập SMS của F05, bộ mẫu có phiên bản
và hàng tin ra của F16, vai `quan_tri` của F26.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/test_channel_models.py tests/test_channel_contract.py tests/test_zalo_oa_inbound.py \
  tests/test_send_routing.py tests/test_zbs_catalog.py tests/test_miniapp_location.py tests/test_sms_twoway.py \
  tests/test_channel_toggle.py tests/test_send_queue.py tests/test_channel_health.py tests/policy/test_zbs_route.py
uv run pytest -q tests/test_webhook_load.py   # kiểm tải, chạy lâu hơn
uv run pytest -q                              # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                            # phải 0 lỗi

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm --dir miniapp build
pnpm test:e2e channels miniapp smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_api.py`, `tests/policy/` (POL-002), `web/e2e/smoke.spec.ts`.
- `tests/test_channel_contract.py` đạt mọi ca với `zalo_oa_sim`, `sms_sim`, `miniapp_sim` (SC-005); các ca `real` bị bỏ qua khi không
  có tài khoản.
- `pnpm typecheck` của `web/` không đọc tệp nào trong `web/miniapp/`.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có điểm nhận webhook, chưa có bộ chọn tuyến, chưa
có danh mục mẫu ZBS, chưa có gói ứng dụng nhỏ. Sau khi xong T009, T028, T027 và T040, bốn dòng phải in `True`.

```bash
python - <<'PY'
from pathlib import Path
print("điểm nhận webhook:", Path("src/cuunan/api/webhooks.py").exists())
print("bộ chọn tuyến:", Path("src/cuunan/comms/routing.py").exists())
print("danh mục mẫu ZBS:", Path("../data/reference/zbs-mau.toml").exists())
print("gói ứng dụng nhỏ:", Path("../web/miniapp/package.json").exists())
PY
```

## 3. Thử tay: tài khoản chính thức giả lập (T019)

Chạy API với ba kênh ở chế độ giả lập và một khóa thử chỉ dùng trên máy (không phải khóa thật, không ghi vào tệp nào):

```bash
cd backend
export CUUNAN_CHANNEL_ZALO_OA=sim CUUNAN_CHANNEL_SMS_TWOWAY=sim CUUNAN_CHANNEL_ZALO_MINIAPP=sim
export CUUNAN_ZALO_OA_APP_SECRET=khoa-thu-cuc-bo CUUNAN_SMS_TWOWAY_SECRET=khoa-thu-cuc-bo
uv run cuunan-api
```

Ở cửa sổ khác (cùng các biến trên), chạy web (`cd web && pnpm dev`), mở bàn trực với vai cán bộ trực, rồi gửi sự kiện từ
`data/reference/channel_sim.json`:

1. `uv run python -m cuunan.intake.channels.fake_zalo_oa van-ban-hop-le`: hàng đợi sự vụ có tin mới với nhãn kênh "tài khoản chính
   thức" và "mô phỏng"; hộp thư đi có biên nhận tuyến "trong cửa sổ", câu chữ kèm "tin tự động" và nút "Ghim vị trí".
2. Chạy lại đúng lệnh trên hai lần: không thêm tin, không thêm mã phiếu.
3. `uv run python -m cuunan.intake.channels.fake_zalo_oa chu-ky-sai`: lệnh in 401; không có tin mới; trang Nhật ký có một bản ghi
   `CHANNEL:EVENT_REJECTED`, không chứa khóa hay mã người dùng thô.
4. `uv run python -m cuunan.intake.channels.fake_zalo_oa lech-gio`: lệnh in 401, như bước 3.
5. `uv run python -m cuunan.intake.channels.fake_zalo_oa vi-tri` rồi `anh`: sự vụ của bước 1 có vị trí ghim và một tệp đính kèm.

## 4. Thử tay: SMS hai chiều giả lập (T050)

Không cần mục 3. Chạy trong `backend/`, cấu hình mặc định (`CUUNAN_MODE=OFFLINE`, `CUUNAN_SMS_CHANNEL=auto`). Mọi dòng lệnh in ra mang nhãn
`[mô phỏng]`; chữ của SMS giữ đúng mẫu đã duyệt.

Không cần máy chủ: `uv run python -m cuunan.intake.channels.sms_sim --demo` diễn kịch bản `data/reference/channel_sim.json` (tin giao lại
ba lần, tin dài ba phần, "AN TOAN" sau bảy giờ) và in hai phía của cuộc trò chuyện.

Với máy chủ đang chạy (`uv run cuunan-api` ở cửa sổ khác, cùng cấu hình):

1. `uv run python -m cuunan.intake.channels.sms_sim "CUU nha toi ngap toi mai" --from 0900000121`: lệnh in tin trả lời không dấu, ≤ 160
   ký tự, có mã phiếu và "112", trong ≤ 60 giây; hàng đợi có tin mới; `GET /api/outbox/delivery` ghi `simulated: true`.
2. `uv run python -m cuunan.intake.channels.sms_sim "cuu voi nuoc ngap nha toi" --from 0900000122`: như bước 1 (tin tự do không theo cú
   pháp vẫn vào cổng).
3. `uv run python -m cuunan.intake.channels.sms_sim "TT nha toi ngap" --from 0900000123` (số chưa đăng ký cho đội nào): vẫn vào hàng đợi
   như tin người dân, có mã phiếu.
4. Gửi một tin dài với `--parts 3 --times 3`: hàng đợi có một tin ghép đủ, không phải ba hay chín tin.
5. Số ngoài dải 0900000xxx: lệnh từ chối, mã thoát 2.

Ngày 24/12 (Claude, Minh chưa rà) đã chạy `--demo` và các bước 1, 3, 4 với `cuunan-api` trên máy phát triển ở commit 96d0b1ec: tin trả lời
đầu tiên in ra sau 1,4 đến 2,0 giây. Đó là thời gian của máy chủ và cổng giả lập, không gồm độ trễ của mạng di động.

## 5. Thử tay: ứng dụng nhỏ ở chế độ mô phỏng (T039)

Chạy `pnpm --dir web/miniapp dev` và mở địa chỉ nó in ra trong trình duyệt, khổ 390 điểm ảnh.

1. Mở bằng đường dẫn của nút "Ghim vị trí" trong biên nhận ở mục 3 bước 1: màn đầu nói rõ mục đích trước khi trình duyệt hỏi quyền.
   Bấm tiếp, cho phép: thông báo "Đã ghim vị trí"; trên bàn trực sự vụ của bước 1 có vị trí nguồn "ghim"; Nhật ký có `PIN:USED` không
   có tọa độ.
2. Mở lại cùng đường dẫn: thành yêu cầu mới có mã phiếu mới; sự vụ cũ không đổi vị trí.
3. Mở thẳng, từ chối quyền vị trí, nhập mô tả rồi gửi: có mã phiếu mới, không cần đăng nhập hay số điện thoại.

## 6. Bộ kiểm thử hợp đồng với bản thật (T057, chỉ khi có tài khoản)

Chạy trên môi trường thử của nhà cung cấp, không dùng số hay tài khoản của người dân:

```bash
cd backend
uv run pytest -m real tests/test_channel_contract.py --channel zalo_oa --report ../infra/channels/zalo_oa-contract.json
uv run pytest -m real tests/test_channel_contract.py --channel sms_twoway --report ../infra/channels/sms_twoway-contract.json
uv run pytest -m real tests/test_channel_contract.py --channel zalo_miniapp --report ../infra/channels/zalo_miniapp-contract.json
```

Mỗi báo cáo ghi kênh, mã commit, ngày, ca đạt và không đạt. Ca không đạt thì ghi rõ, không sửa ca. `POST /api/channels/{channel}:mode`
sang `real` chỉ được nhận khi báo cáo đạt mọi ca và trùng mã commit đang chạy.

## 7. Kết quả đo

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`). Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Nguồn | Commit |
|---|---|---|---|---|
| Đợt 2.000 tin có giới hạn tốc độ: số tin bị bỏ; P1 xong trước mức thấp hơn (SC-001) | 0 tin bỏ; đúng thứ tự | (điền khi chạy T058) | `tests/test_send_queue.py` | |
| Mã phiếu tới người gửi SMS, phân vị 95 (SC-002) | ≤ 60 giây | chưa đo: cần nhà cung cấp SMS thật | `tests/test_sms_twoway.py` | |
| Điểm nhận trả lời ở 100 sự kiện mỗi giây, phân vị 95 (SC-003) | ≤ 2 giây | (điền khi chạy T076) | `tests/test_webhook_load.py` | |
| Tin chủ động đi bằng mẫu chưa duyệt hoặc lệch phiên bản (SC-004) | 0 | | toàn bộ kiểm thử và phát lại | |
| Bộ kiểm thử hợp đồng: tỉ lệ ca đạt theo bộ nối (SC-005) | 100% với bản giả lập | | `tests/test_channel_contract.py`, `infra/channels/` | |
| Tỉ lệ tin trạng thái tới được người dân, theo tuyến trong cửa sổ, ZBS, SMS (SC-006) | ghi số theo tuyến, không có ngưỡng đạt | (điền khi chạy T078) | thí điểm | |

## 8. Chạy lại từ máy sạch (T077)

Làm lại mục 1, 3, 4 và 5 trên một máy chưa cài dự án, chặn mạng ngoài sau khi cài phụ thuộc. Ghi kết quả từng bước và mã commit vào
bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T077) | | |
