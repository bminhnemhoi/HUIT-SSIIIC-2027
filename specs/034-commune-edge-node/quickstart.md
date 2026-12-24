# Hướng dẫn nhanh (Quickstart): kiểm chứng F34 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F34). Kiểm thử chạy máy chủ và nút trong cùng
tiến trình, nối qua `FlakyTransport`, với đồng hồ giả, modem giả lập, mô hình cục bộ giả và chặn mọi kết nối ra ngoài, nên không cần
mạng, không cần máy trạm thật, không cần modem (`mode=OFFLINE`, `llm_provider=none`). Mọi tài khoản, đội, sự vụ và tin nhắn là tổng hợp;
chỉ cây đơn vị hành chính là thật. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt. F34 cần chế độ và bộ theo
dõi kết nối của F19, tài khoản và bảng quyền của F26, nhật ký của F02, máy trạng thái của F01, phạm vi, nhịp và tiếp quản của F33, bộ nối
kênh của F05, mẫu tin của F16, gói ngoại tuyến của F27.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync --extra edge
uv run pytest -q tests/edge/ -m "not postgres and not real"
uv run pytest -q -m postgres tests/edge/test_edge_schema_pg.py   # cần Postgres của infra/docker-compose.yml (T105)
uv run pytest -q tests/edge/test_sync_load.py             # kiểm tải đồng bộ (T111)
uv run pytest -q tests/test_offline_autonomy.py           # một máy, không cần nút: đủ luồng OFFLINE và 72 giờ tăng tốc (T015, T110)
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
python ../tools/check_licenses.py                         # cryptography, pyserial phải qua; hypothesis (MPL-2.0) chỉ cảnh báo (T004)

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e edge smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_state_machine.py`, `tests/test_ledger.py`, `tests/test_api.py`, `tests/test_schema_sql.py`, kiểm
  thử của F19, F26, F29, F33, `web/e2e/smoke.spec.ts`.
- `tests/edge/test_sync_properties.py`: không bất biến P1–P8 nào bị vi phạm; nếu chưa cài Hypothesis thì kiểm thử báo "bỏ qua: chờ duyệt
  Q8", không báo xanh.
- `tests/edge/test_local_modem_contract.py` đạt mọi ca với `sim`; các ca `real` bị bỏ qua khi không có modem.

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có gói nút biên, chưa có điểm đồng bộ, cấu hình chưa
có vai của tiến trình, chưa có bản mô phỏng. Sau khi xong T040, T039, T010 và T003, bốn dòng phải in `True`.

```bash
uv run python - <<'PY'
from pathlib import Path
from cuunan.config import Settings
print("gói nút biên:", Path("src/cuunan/edge/merge.py").exists())
print("điểm đồng bộ:", Path("src/cuunan/api/edge_sync.py").exists())
print("vai của tiến trình:", "role" in Settings.model_fields)
print("bản mô phỏng:", Path("../data/edge_sim/README.md").exists())
PY
```

## 3. Chạy bản mô phỏng hai tiến trình để thử tay

Ba tiến trình trên một máy: máy chủ ở cổng 8000, bộ giả lập đường truyền ở cổng 8100, nút của xã Hòa Thịnh ở cổng 8010 với web ở cổng
3010. Nút nói chuyện với máy chủ qua bộ giả lập; chu kỳ nhịp rút xuống 5 giây chỉ để thử tay.

```bash
# cửa sổ 1: máy chủ
cd backend
CUUNAN_ROLE=server CUUNAN_EDGE_SIM=1 CUUNAN_PROVINCE_SIM=1 CUUNAN_COMMUNE_LINK=edge CUUNAN_PROVINCE_BEAT_S=5 uv run cuunan-api --port 8000

# cửa sổ 2: bộ giả lập đường truyền (trang điều khiển ở http://127.0.0.1:8100/)
uv run cuunan-linksim --listen 127.0.0.1:8100 --upstream http://127.0.0.1:8000

# cửa sổ 3: nút của xã Hòa Thịnh
uv run cuunan-edge enroll --server http://127.0.0.1:8100 --code "$(cat ../data/edge_sim/enrollment-code.txt)"
CUUNAN_ROLE=edge CUUNAN_EDGE_SERVER_URL=http://127.0.0.1:8100 CUUNAN_MODE_PROBE_INTERVAL_S=5 CUUNAN_MODE_UPGRADE_STABLE_MIN=1 \
  CUUNAN_EDGE_MODEM=sim uv run cuunan-api --port 8010

# cửa sổ 4, 5: web của máy chủ và của nút
cd web && pnpm dev                                         # http://localhost:3000 (máy chủ)
cd web && NEXT_PUBLIC_API_BASE=http://127.0.0.1:8010 pnpm dev --port 3010   # http://localhost:3010 (nút)
```

`data/edge_sim/enrollment-code.txt` là mã ghi danh do máy chủ tạo sẵn cho Hòa Thịnh khi `CUUNAN_EDGE_SIM=1` (T078); tài khoản demo của mỗi vai nằm trong
`data/edge_sim/README.md`. Mọi màn hình của bản mô phỏng ghi "mô phỏng". Dừng mọi tiến trình bằng Ctrl-C khi thử xong.

## 4. Thử tay: mất đường lên và trả nơi ghi (User Story 1)

1. Mở `http://localhost:3010` bằng tài khoản `truc_xa` của Hòa Thịnh: dải ghi "ONLINE · Đang làm việc trên trung tâm".
2. Ở trang điều khiển `http://127.0.0.1:8100/` bấm "Cắt đường truyền". Sau khoảng 15 giây dải ghi "OFFLINE · Đang làm việc trên máy trạm
   tại xã". Màn tỉnh ở `http://localhost:3000/tinh` ghi Hòa Thịnh "mất kết nối".
3. Thả một tệp tin tổng hợp vào `data/edge_sim/modem/inbox/` (mẫu ở `README.md`): tin hiện trong hàng của nút với nhãn kênh "SMS · mô
   phỏng". Duyệt, đề xuất và giao đội như bình thường.
4. Bằng tài khoản `truc_xa` của Hòa Thịnh, gọi thẳng máy chủ `POST http://127.0.0.1:8000/api/incidents/{incident_id}/review`: 423
   "Xã đang làm việc trên máy trạm tại xã".
5. Bấm "Nối lại đường truyền". Sau khoảng một phút dải hiện gợi ý "Nâng lên ONLINE" (`CUUNAN_MODE_UPGRADE_STABLE_MIN=1` rút khoảng ổn
   định của F19 từ 10 phút xuống 1 phút). Tài khoản
   `chi_huy` bấm: dải ghi "Đang đồng bộ…" rồi "ONLINE · Đang làm việc trên trung tâm". Màn tỉnh thấy đủ sự vụ của lúc mất kết nối.
6. Trang Nhật ký của máy chủ có `EDGE:WRITER_CHANGED` hai lần và một `EDGE:MERGED` cho mỗi lô.

## 5. Thử tay: xung đột (User Story 3)

1. Cắt đường truyền. Ở màn tỉnh, tài khoản `chi_huy_tinh` tiếp quản Hòa Thịnh và giao ca nô Z cho sự vụ A. Trên nút, tài khoản `chi_huy`
   của xã giao ca nô Z cho sự vụ B.
2. Nối lại, nâng chế độ lên DEGRADED: hàng xung đột của bàn trực có một mục "Ca nô Z có hai nhiệm vụ trùng giờ" với hai phía, ai giao, lúc
   nào; màn tỉnh cũng thấy mục đó. Sự vụ B vẫn trong hàng, chưa có đội.
3. Tài khoản `truc_xa` bấm xử lý: bị chặn. Tài khoản `chi_huy` chọn "Giữ lệnh của tỉnh", lý do "ca nô đang chở hộ ông Bảy": mục đóng; sự
   vụ B trở lại chờ đội; Nhật ký có `EDGE:CONFLICT_RESOLVED` và lệnh của nút vẫn còn trong chuỗi của nút.
4. Kết thúc tiếp quản theo quickstart của F33 mục 7.

## 6. Thử tay: chuỗi hỏng, thu hồi, modem (User Story 2, 5, 6, 7)

1. Chuỗi hỏng: cắt đường truyền, tạo vài thao tác trên nút, chạy `uv run python ../data/edge_sim/tamper_one_event.py` (sửa một sự kiện
   chưa gửi, chỉ có trong bản mô phỏng), nối lại và nâng lên DEGRADED: nút ghi "Đồng bộ bị dừng: cần quản trị kiểm tra"; trang
   `/may-tram` của máy chủ có một lô cách ly lý do `chuoi_hong`; không sự kiện nào của lô được áp dụng.
2. Lỗi đường truyền: ở trang điều khiển chọn lịch lỗi `faults/drop-response.json`, tạo 50 thao tác lúc OFFLINE, nối lại: màn tỉnh có đủ
   50 thay đổi, không lặp.
3. Thu hồi: ở `/may-tram` tài khoản `quan_tri` thu hồi nút với lý do "máy bị nước vào": nút ghi "Máy trạm đã bị thu hồi" và ngừng gửi.
   Tạo mã ghi danh mới có thay, ghi danh lại ở cửa sổ 3: bàn trực của nút có đủ sự vụ đang mở.
4. Modem: tin ra cho người vừa nhắn ở bước 4.3 xuất hiện trong `data/edge_sim/modem/outbox/` không dấu, ≤ 160 ký tự, có mã phiếu 8 ký tự.
   `GET http://127.0.0.1:8010/api/outbox` hiện tin đó. Tin không theo mẫu bị POL-002 chặn và nằm ở hàng chờ kèm lý do (ca này có trong
   `tests/edge/test_edge_modem_sync.py::test_reply_to_modem_sms_goes_via_modem`).
5. Sức khỏe: mở `http://localhost:3010/suc-khoe`: đủ nhóm đường truyền, đồng bộ, đĩa và mã hóa (bản mô phỏng ghi "ổ chưa mã hóa · mô
   phỏng"), gói cài, mô hình và bản đồ, modem "mô phỏng".

## 7. Bộ kiểm thử hợp đồng với modem thật (T094, chỉ ở xã thí điểm)

Chạy trên nút có modem cắm, SIM thử, không dùng số của người dân:

```bash
cd backend
uv run pytest -m real tests/edge/test_local_modem_contract.py --modem real --report ../infra/edge/modem-contract.json
```

Báo cáo ghi loại modem, nhà mạng, mã commit, ngày, ca đạt và không đạt; không ghi số điện thoại. Ca không đạt thì ghi rõ, không sửa ca.
`CUUNAN_EDGE_MODEM=real` chỉ được nhận khi báo cáo đạt mọi ca và trùng mã commit đang chạy.

## 8. Kết quả đo

Ghi kết quả cùng mã commit (`git rev-parse --short HEAD`). Ngưỡng nào chưa đạt thì ghi rõ, không sửa số.

| Phép đo | Ngưỡng `[Mục tiêu]` | Kết quả | Nguồn | Commit |
|---|---|---|---|---|
| Sự kiện mất hoặc áp dụng hai lần qua đường truyền lỗi, 500 và 5.000 sự kiện (SC-001) | 0 | (điền khi chạy T111) | `tests/edge/test_sync_exactly_once.py`, `tests/edge/test_sync_load.py` | |
| Vi phạm không vào hàng; lần tự chọn bên thắng (SC-002) | 0 và 0 | | `tests/edge/test_sync_properties.py`, `tests/edge/test_sync_replay.py`, diễn tập | |
| Bản ghi của xã khác trên nút sau đồng bộ (SC-003) | 0 | | `tests/edge/test_edge_scope.py` | |
| Số chu kỳ nhịp từ lúc mất đường lên tới OFFLINE; thao tác mất trong lúc chuyển (SC-004) | ≤ 3; 0 | | `tests/edge/test_edge_mode.py`, `tests/edge/test_edge_offline_flow.py` | |
| Thời gian hợp nhất 500 sự kiện ở 1 Mb/giây (SC-005), trên máy dev và trên máy đích | ≤ 60 giây | (điền khi chạy T111, T113) | `tests/edge/test_sync_load.py`, diễn tập | |
| Thời gian khôi phục nút mới tới lúc bàn trực có đủ sự vụ đang mở (SC-006) | ≤ 30 phút | (điền khi chạy T084) | máy đích ở xã thí điểm | |
| Thời gian tự chủ không Internet; đĩa, bộ nhớ, hàng chờ cuối kỳ (SC-007) | ≥ 72 giờ | Một máy, đồng hồ tăng tốc: 72 giờ kịch bản, xem bảng dưới. Nút thật trên máy đích: (điền khi chạy T113) | `tests/test_offline_autonomy.py`, diễn tập | `547e044d` |
| Thời gian trích xuất mỗi tin của mô hình cục bộ trên phần cứng của nút, trung vị và phân vị 95 | ≤ 60 giây (F19) | (điền khi chạy T114) | máy đích | |

### T110 · 72 giờ tăng tốc trên một máy

```bash
uv run python -m cuunan.replay.autonomy --json ket-qua.json      # trong backend/, lần đo dưới đây mất hơn 7 phút
CUUNAN_RUN_AUTONOMY=1 uv run pytest -q -s tests/test_offline_autonomy.py   # cùng tải, chạy như kiểm thử
```

[Đã đo: 2026-12-24, 23:18–23:26, Windows 11 Pro, Intel Core i5-12450HX, RAM 16 GB, commit `547e044d`, lệnh thứ nhất. Máy đang
chạy việc khác cùng lúc, còn trống khoảng 3,7 GB bộ nhớ]

| Chỉ số | Kết quả |
|---|---:|
| Giờ kịch bản / thời gian chạy thật | 72 giờ / 435 giây |
| Tin gửi / tin đã lưu / tin mất | 879 / 879 / 0 |
| Kết nối ra ngoài máy | 0 |
| Chế độ đã thấy trong suốt lần chạy | chỉ OFFLINE |
| Hàng chờ dài nhất (lúc tắt ngang) | 3 tin, xử lý tiếp đủ 3 |
| Phương án chờ duyệt lúc tắt ngang | còn chờ sau khi mở lại, duyệt được |
| Thời gian mở lại ở giờ 36 | 3,08 giây |
| P1 gửi trong giờ 72, không ai nhận | có cảnh báo |
| Sự vụ / đang chờ cuối kỳ | 681 / 252 |
| Bản ghi nhật ký, chuỗi băm | 19.882, hợp lệ |

| Trung vị theo giờ | Giờ 1 | Giờ 72 | Giờ 72, kho cũ |
|---|---:|---:|---:|
| Một lần ghi kho | 0,58 ms | 22,5 ms | 88,38 ms |
| Nhận và xử lý xong một tin | 32 ms | 362 ms | 985 ms |
| Bộ nhớ của tiến trình | 200,2 MB | 408,6 MB | 377,8 MB |
| Thư mục trạng thái trên đĩa | 4,42 MB | 63,5 MB | 63,0 MB |

**Kho cũ làm bàn trực chậm dần.** Lần đo trước, 21:05 cùng ngày ở commit `2d74d633`, cho cột cuối: mỗi lần nhả khóa, kho chuyển
mọi sự vụ thành JSON để tìm chỗ đổi. Từ `bc6186cf`, kho so từng trường trước và chỉ chuyển sự vụ đã đổi. Lúc đo lần trước máy
bận hơn (giờ 1: 1,02 ms và 44 ms), nên một phần chênh lệch là do máy. Số "một tin" gồm một lần ghi kho thừa của chương trình đo.
Thời gian vẫn tăng theo số sự vụ, vì mỗi lần ghi còn phải xem qua từng sự vụ một lần.

Đây là mô phỏng, không phải máy chạy liền ba ngày:

- Đồng hồ là giả, mỗi bước 5 phút (bàn trực thật có nhịp giám sát 30 giây). Tin là tin tổng hợp, 12 tin mỗi giờ là giả định.
- Người trực, người chỉ huy và đội do chương trình đóng vai, 30 phút xem hàng đợi một lần.
- Giữa chừng bàn trực bị tắt ngang trong cùng tiến trình. Ca giết hẳn tiến trình nằm ở F05 T046.
- Sự vụ P3 không được đề xuất đội nên dồn tới cuối kỳ. Đây là trường hợp nặng cho kho.
- Nút biên, nối lại và hợp nhất chưa có, kiểm ở T113.

## 9. Chạy lại từ máy sạch (T112)

Làm lại mục 1, 3, 4, 5 và 6 trên một máy chưa cài dự án, chặn mạng ngoài sau khi cài phụ thuộc. Ghi kết quả từng bước và mã commit vào
bảng dưới.

| Bước | Kết quả | Commit |
|---|---|---|
| (điền khi chạy T112) | | |
