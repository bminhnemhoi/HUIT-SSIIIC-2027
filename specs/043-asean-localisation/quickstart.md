# Hướng dẫn nhanh (Quickstart): kiểm chứng F43 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F43), từ lệnh `cuunan-locale` và cờ mới của
`cuunan-replay` ở contracts/locale-cli.md, lệnh `cuunan-account` của F26 và lệnh `cuunan-drill serve` của F35. Kiểm thử dùng gói thử `XA`, mô hình
giả, đồng hồ tiêm vào và kho trong bộ nhớ; fixture `no_network` chặn mọi socket, nên không cần mạng và không cần Ollama (`mode=OFFLINE`). Mọi tin
và số liên lạc là tổng hợp (số Việt Nam trong dải `0900000xxx`, số `+62` trong dải không cấp). Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi
chạy lệnh in tiếng Việt. F43 cần luật của F18, bảng quyền của F26, bộ mẫu dữ liệu của F16, bộ chạy đánh giá của F24, chế độ diễn tập của F35 và
bảng kê bản phát hành của F37.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/locale/ tests/policy/test_pol_locale_activation.py tests/policy/test_pol_data_transfer.py -m "not postgres"
uv run pytest -q tests/locale/test_vn_replay_identity.py -s                  # ba lớp đối chiếu của gói VN (T021)
uv run pytest -q tests/locale/test_locale_perf.py -s                         # p95 trước và sau khi tách (T135)
uv run pytest -q -m postgres tests/locale/test_locale_postgres.py            # cần Postgres của infra/docker-compose.yml (T134)
uv run cuunan-locale build-vn --check --out ../data/locales/VN/1; echo "mã thoát $?"   # 0 khi gói khớp hằng số (T024)
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
cd ..   # gốc repo
uv export --project backend --no-dev --frozen --no-hashes --no-emit-project > /tmp/req-backend.txt
uv run --project backend python tools/check_licenses.py python --only /tmp/req-backend.txt   # phonenumbers, babel, tzdata (T003)

cd web
pnpm install && pnpm lint && pnpm typecheck && pnpm build    # lint gồm react/jsx-no-literals (T049); build chạy gen:locale (T044)
pnpm test:e2e locale smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_api.py`, `tests/test_center_flow.py`, `tests/test_triage.py`, `tests/test_rules_extractor.py`,
  `tests/test_ledger.py`, `tests/test_replay.py`, `tests/test_schema_sql.py`, `tests/test_check_licenses.py`, `tests/policy/test_*.py`,
  kiểm thử của F06, F07, F08, F09, F16, F17, `web/e2e/smoke.spec.ts`.
- `uv run cuunan-replay --json` cho đúng chỉ số trước khi tách gói (`tests/test_replay.py::test_s1_scenario_safety_bar` vẫn xanh), và
  `tests/locale/test_vn_replay_identity.py::test_s1_decisions_identical_legacy_vs_pack` xanh: không quyết định nào đổi (SC-001).
- Gói `VN` không đổi gì ở hành vi người dùng thấy: cùng chữ, cùng số 112, cùng CAP một khối `vi-VN`, cùng báo cáo
  (`tests/locale/test_cap_sitrep_language.py::test_vn_cap_unchanged`, `test_vn_sitrep_unchanged`).

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `8f7b37a` (10/12/2026) và in bảy dòng `False`: chưa có bộ nạp gói, chưa có gói `VN`, chưa có khóa cấu hình, chưa có
lệnh `cuunan-locale`, lãnh thổ còn cố định, tin gửi chưa có ngôn ngữ, chưa có thư viện số điện thoại. Sau khi xong T013, T025, T008, T019, T030,
T054 và T003, bảy dòng phải in `True`. Đoạn này tạo `backend/.venv` nếu chưa có; xóa đi sau khi chạy trên một worktree chỉ dùng để đọc.

```bash
uv run python - <<'PY'
import importlib.util
from pathlib import Path
from cuunan.config import Settings
from cuunan.domain import models
print("bộ nạp gói vùng:", Path("src/cuunan/locale/loader.py").exists())
print("gói VN phiên bản 1:", Path("../data/locales/VN/1/pack.json").exists())
print("khóa cấu hình gói:", "locale_pack" in Settings.model_fields)
print("lệnh cuunan-locale:", "cuunan-locale" in Path("pyproject.toml").read_text(encoding="utf-8"))
print("lãnh thổ theo gói:", hasattr(models, "in_territory"))
print("ngôn ngữ của tin gửi:", "language" in models.CitizenMessage.model_fields)
print("thư viện số điện thoại:", importlib.util.find_spec("phonenumbers") is not None)
PY
```

## 3. Tách gói Việt Nam và đối chiếu (User Story 1)

```bash
cd backend
uv run cuunan-locale build-vn --out ../data/locales/VN/1        # in short_id dạng VN@1#xxxxxxxx và mã băm
uv run cuunan-locale build-vn --out ../tmp/vn-again             # chạy lại: cùng mã băm (AC-F43-07)
uv run cuunan-locale validate ../data/locales/VN/1; echo "mã thoát $?"
uv run cuunan-replay --legacy-constants --dump-decisions ../tmp/s1-legacy.jsonl
uv run cuunan-replay --locale-pack ../data/locales/VN/1 --dump-decisions ../tmp/s1-pack.jsonl
cmp ../tmp/s1-legacy.jsonl ../tmp/s1-pack.jsonl && echo "giống từng byte"   # AC-F43-01
uv run cuunan-replay --locale-pack ../data/locales/VN/1 --json            # chỉ số như trước khi tách
```

Cờ `--legacy-constants` chỉ có tới T035; sau đó lớp 2 so với tệp quyết định đã lưu lúc tách. `GET http://127.0.0.1:8000/api/ledger` (khi
`cuunan-api` chạy) cho thấy mỗi bản ghi có mã gói `VN@1#…` (AC-F43-08). Xóa `../tmp/` khi xong.

## 4. Chạy để thử tay trên một máy

Gói mô phỏng chỉ chạy ở phòng diễn tập của F35 và ở trình phát lại (contracts/activation-and-approval.md mục 3), nên có hai cách chạy:

- **Phòng diễn tập** (mục 5, 6, 9): `cuunan-drill serve` của F35 ở cổng 8200, web của nó ở cổng 3020. Đăng nhập bằng danh tính demo của F35 trong
  `data/drills/demo-identities.md` (HV-01 vai `truc_xa`). Phòng diễn tập chỉ có bộ nối giả lập và từ chối cấu hình mô hình đám mây.
- **Bản vận hành** (mục 7): `cuunan-api` ở cổng 8000, web ở cổng 3000, tài khoản tạo bằng `cuunan-account` của F26. Bản này nạp gói `ID` để duyệt và
  chạy cổng nhưng không chạy nó.

F43 không mở cổng mới. Ollama ở cổng 11434 không bắt buộc. Tin ra nằm ở `GET /api/outbox`; không gửi tin thật.

```bash
cd backend
# phòng diễn tập với gói Indonesia mô phỏng (cửa sổ 1)
CUUNAN_DRILL_DATA_DIR=.state/drill-id CUUNAN_LOCALE_PACK=../data/locales/ID/sim-1 uv run cuunan-drill serve
# web của phòng diễn tập, dựng với chuỗi của gói ID (cửa sổ 2)
cd ../web && CUUNAN_LOCALE_PACK=../data/locales/ID/sim-1 pnpm gen:locale \
  && NEXT_PUBLIC_API_BASE=http://127.0.0.1:8200 pnpm dev --port 3020        # http://localhost:3020

# bản vận hành cho màn quản trị gói (cửa sổ 3, 4); cờ --org, --pack thêm ở T018
cd backend
uv run cuunan-account add --user-id qt-mot --name "<tên hiển thị>" --by <mã quản trị> --role quan_tri_trien_khai
uv run cuunan-account add --user-id qt-hai --name "<tên hiển thị>" --by <mã quản trị> --role quan_tri_trien_khai
uv run cuunan-account add --user-id dt-id --name "<tên hiển thị>" --by <mã quản trị> --role doi_tac_ban_dia --org "Tổ chức thử" --pack ID
uv run cuunan-api
cd ../web && pnpm gen:locale && pnpm dev                                   # http://localhost:3000, gói VN
```

Dừng mọi tiến trình bằng Ctrl-C khi thử xong; xóa `backend/.state/drill-id` nếu không cần giữ buổi.

## 5. Thử tay ở phòng diễn tập: chuỗi, mẫu, định dạng (User Story 2)

1. Mở `http://localhost:3020`: dải "Mô phỏng" ở đầu màn; bộ chọn ngôn ngữ không hiện (gói `ID` một ngôn ngữ); mọi chữ bằng tiếng Indonesia; giờ của
   sự vụ theo múi giờ của tỉnh trong kịch bản, kèm tên múi giờ nếu khác máy (AC-F43-02, AC-F43-10).
2. Phát lại kịch bản: `POST http://127.0.0.1:8200/api/replay/start` với thân `{"scenario": "S-ID-sim-01"}`. Ở
   `GET http://127.0.0.1:8200/api/outbox`, mỗi tin là bản `id-ID` của mẫu, dòng cuối có nhãn
   tin tự động và số 112 của gói, kèm nhãn "mô phỏng" (AC-F43-11).
3. `GET http://127.0.0.1:8200/api/reports/cap.xml`: một khối `<info>` với `<language>id-ID</language>`. Với gói hai ngôn ngữ, kiểm bằng
   `tests/locale/test_cap_sitrep_language.py::test_cap_one_info_per_language` (T039) vì gói `XA` chỉ chạy trong kiểm thử (AC-F43-12).
4. Bản tin nhắn ngắn quá dài bị từ chối khi nạp: sửa một mẫu trong bản sao của gói `ID` cho dài hơn 160 ký tự GSM-7, chạy
   `uv run cuunan-locale validate --allow-kind simulated <bản sao>`: mã thoát 1, lỗi `TEMPLATE_SMS_LENGTH` (AC-F43-13).

## 6. Thử tay ở phòng diễn tập: lưới an toàn theo ngôn ngữ (User Story 3)

1. Gửi tin thử `tlg, ada bayi, air sdh smp atap` qua trang công khai của phòng diễn tập: sự vụ lên P1 với lý do trẻ sơ sinh và nước dâng, giống tin
   `co em be, nuoc toi mai` với gói `VN` (AC-F43-03).
2. Gửi tin có số `+62 812 0000 0000` (dải không cấp): bản đã che không còn số; `GET http://127.0.0.1:8200/api/ledger` không có số (AC-F43-17).
3. Tin trộn ngôn ngữ và lời nhắc thiếu: kiểm bằng `tests/locale/test_multi_language_rules.py::test_mixed_language_message_all_tables_run` (T063)
   và `tests/locale/test_prompt_language.py::test_missing_prompt_skips_llm_and_logs` (T064) (AC-F43-14, AC-F43-15).
4. Địa chỉ: tin `dusun Suka Maju, desa <tên làng trong cây của gói>` có `commune_code` của làng và `province_name` của tỉnh; tên không có trong cây
   thì sự vụ ở "Không rõ vị trí" và tin `HOI_VI_TRI` bằng tiếng Indonesia (AC-F43-16).

## 7. Thử tay ở bản vận hành: duyệt, cổng, kích hoạt (User Story 4)

1. Bằng `qt-mot` ở `http://localhost:3000/quan-tri/goi-vung`: nạp tệp nén của `data/locales/ID/sim-1` (`POST /api/admin/locale/packs`), trả 201 kèm
   `short_id`. Màn hiện danh sách thành phần cần duyệt và kết quả cổng "chưa chạy". Chạy cổng cho `id-ID` (bộ ca của T131): kết quả hiện số ca, ca
   tính mạng, số nhận sàn P1 (AC-F43-18).
2. Đề nghị kích hoạt chế độ `operational`: 422 `ACTIVATION_BLOCKED`, màn liệt kê `KIND_NOT_ALLOWED` và các `PARTNER_APPROVAL_MISSING:<thành phần>`
   (AC-F43-04, AC-F43-21). Chế độ `shadow` cũng bị chặn với `KIND_NOT_ALLOWED`: gói mô phỏng không kích hoạt được ở chế độ nào.
3. Bằng `dt-id` ở trang duyệt hai cột: duyệt `life_keywords@id-ID`. Nạp một bản sao đã đổi số phiên bản và sửa một ký tự của tệp đó: thành phần ở
   bản mới là "chưa duyệt", bản cũ vẫn "đã duyệt" (AC-F43-19).
4. Kích hoạt hai người và thu hồi duyệt cần một gói kích hoạt được, nên kiểm bằng gói thử `XA`:
   `tests/locale/test_activation.py::test_activation_needs_second_admin` (người đề nghị tự duyệt bị từ chối) và
   `tests/locale/test_activation.py::test_activation_logs_pack_hash` (nhật ký có `LOCALE:ACTIVATED` với mã băm), cùng ở T075 (AC-F43-20) và `tests/locale/test_revoke.py::test_revoke_never_removes_life_keywords` (T077; AC-F43-22).

## 8. Thử bằng trình phát lại: luật dữ liệu (User Story 5)

Phòng diễn tập từ chối cấu hình mô hình đám mây (F35), nên lần chặn chuyển dữ liệu của gói mô phỏng được thử bằng trình phát lại. Khóa là giả và
không bao giờ được gửi đi, vì lời gọi bị chặn trước khi rời máy.

```bash
cd backend
uv sync --extra cloud
ANTHROPIC_API_KEY=khoa-gia uv run cuunan-replay --locale-pack ../data/locales/ID/sim-1 --scenario S-ID-sim-01 \
  --provider anthropic --dump-decisions ../tmp/id-transfer.jsonl --json
grep -c '"DATA:TRANSFER_BLOCKED"' ../tmp/id-transfer.jsonl      # số lần chặn (T132)
```

1. Mọi tin vẫn được xử lý bằng quy tắc (hay mô hình cục bộ nếu có); mỗi bản ghi `DATA:TRANSFER_BLOCKED` có `region: null`, không có văn bản tin
   (AC-F43-05). Chứng minh không có kết nối: `tests/locale/test_data_transfer.py::test_deny_blocks_before_send_no_socket` (T097).
2. Lưu trong nước: kiểm bằng `tests/locale/test_residency.py::test_residency_required_refuses_start` (T098), vì gói mô phỏng không chạy ở chế độ vận
   hành (AC-F43-23).
3. Gói `VN`: `tests/locale/test_vn_transfer.py::test_vn_transfer_behaviour_unchanged` (T099) (AC-F43-24).
4. Ở phòng diễn tập, `GET http://127.0.0.1:8200/api/locale/privacy-notice?lang=id-ID`: văn bản cơ sở pháp lý của gói, nơi lưu `required`, quy tắc
   chuyển ra ngoài `deny` (AC-F43-25).

Xóa `../tmp/` khi xong.

## 9. Thử tay ở phòng diễn tập: số khẩn cấp và kênh (User Story 6)

1. Trang công khai của phòng diễn tập: nút "Darurat: 112" không có liên kết gọi và mang nhãn "mô phỏng" (AC-F43-26). Ở bản vận hành với gói `VN`,
   nút là `tel:112`.
2. Gửi tin qua kênh `zalo` (không bật trong gói `ID`): bị từ chối; tin qua `telegram` (bộ nối `simulator`) được nhận, nhãn "mô phỏng" (AC-F43-06).
3. Quét giá trị viết cứng: `tests/locale/test_hardcode_sweep.py::test_no_vn_values_with_xa_pack` (T111) xanh (SC-006).

## 10. Thí điểm (User Story 7, đợt 3)

Chỉ khi có đối tác ở nước sở tại và tư vấn pháp lý: dựng gói từ dữ liệu của đối tác (T121), `cuunan-locale validate` kiểm giấy phép từng tệp
(AC-F43-28), chạy cổng với bộ ca của đối tác (T123), chạy phòng diễn tập với gói đó và đội của đối tác (T124), rồi kích hoạt `shadow` một mùa (T125). Lần
`operational` đầu cần chữ ký của `doi_tac_ban_dia` (AC-F43-29). Ghi số đo vào mục 11.

## 11. Kết quả đo (điền khi chạy; không điền số chưa đo)

| Chỉ số | Mục tiêu | Kết quả | Ngày, mã commit, máy, cỡ mẫu |
|---|---|---|---|
| SC-001 quyết định khác nhau khi phát lại S1 trước và sau khi tách | 0 [Mục tiêu] | chưa đo | |
| SC-002 chuỗi giao diện ngoài tệp chuỗi với ngôn ngữ thử | 0 [Mục tiêu] | chưa đo | |
| SC-003 ca tính mạng nhận sàn P1 bằng bảng từ khóa, mỗi ngôn ngữ | 100% [Mục tiêu] | chưa đo | |
| SC-004 lời gọi mô hình rời máy khi luật cấm | 0 [Mục tiêu] | chưa đo | |
| SC-005 kích hoạt vận hành gói thiếu điều kiện | 0 [Mục tiêu] | chưa đo | |
| SC-006 giá trị Việt Nam còn viết cứng với gói `XA` | 0 [Mục tiêu] | chưa đo | |
| SC-007 p95 thời gian xử lý một tin tăng sau khi tách | ≤ 5% [Mục tiêu] | chưa đo | |
| SC-008 buổi diễn tập với gói và bộ ca của đối tác | ≥ 1 [Mục tiêu] | chưa đo | |
| Nạp gói `VN` trên laptop demo | ≤ 2 giây [Mục tiêu] | chưa đo | |
| Mẫu chậm nhất trên chuỗi đối kháng | ≤ 50 ms [Mục tiêu] | chưa đo | |
| Gói `ID` mô phỏng trên `S-ID-sim-01`: sự vụ, P1, tin gửi, lần chặn chuyển dữ liệu (T132) | — | chưa đo | |

Kiểm thử ứng với từng chỉ số: SC-001 `tests/locale/test_vn_replay_identity.py::test_s1_decisions_identical_legacy_vs_pack`; SC-002
`web/e2e/locale-pseudo.spec.ts` (ca "every string from pack"); SC-003 `tests/locale/test_gate.py::test_gate_red_on_missed_life_case` cùng kết quả
cổng của từng ngôn ngữ; SC-004 `tests/locale/test_data_transfer.py::test_deny_blocks_before_send_no_socket`; SC-005
`tests/locale/test_activation_blocking.py::test_activation_blocked_lists_missing` cùng `tests/locale/test_pack_kind.py::test_sim_and_test_never_operational`;
SC-006 `tests/locale/test_hardcode_sweep.py::test_no_vn_values_with_xa_pack`; SC-007 `tests/locale/test_locale_perf.py::test_vn_pack_p95_within_5_percent`;
SC-008 đo ở T124.
