# Hướng dẫn nhanh (Quickstart): kiểm chứng F37 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F37), từ lệnh `cuunan-learning` của
contracts/learning-cli.md và lệnh `cuunan-account` của F26. Kiểm thử dùng mô hình giả lập trả đầu ra ghi sẵn theo mã băm thành phần, đồng hồ
tiêm vào và thư mục tạm; mọi socket ra ngoài bị chặn, nên không cần mạng và không cần Ollama (`mode=OFFLINE`). Mọi tin, nhãn, người sửa, xã
và sự vụ là tổng hợp, số liên lạc chỉ trong dải `0900000xxx`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.
F37 cần bảng quyền của F26, khung đánh giá của F24 (`eval/e2e_runner.py`, sổ đóng băng), luật chính sách của F18, nhật ký của F02, khuôn thẻ
và DPIA của F28, bộ sửa sự vụ của F13 (nhãn `SUA_TRUONG`, `TACH`, `GOP`) và chế độ diễn tập của F35.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/learning/ tests/policy/test_pol_phat_hanh_mo_hinh.py -m "not postgres and not slow"
uv run pytest -q tests/learning/test_learning_perf.py                   # bộ chiếu, dựng tập, cổng, chạy bóng (T134)
uv run pytest -q -m postgres tests/learning/test_learning_postgres.py   # cần Postgres của infra/docker-compose.yml (T130)
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
cd ..   # gốc repo; hai lệnh kiểm giấy phép như bước CI
uv export --project backend --no-dev --frozen --no-hashes --no-emit-project > /tmp/req-backend.txt
uv run --project backend python tools/check_licenses.py python --only /tmp/req-backend.txt      # backend/ không thêm gói
uv sync --frozen --project tools/training      # tải torch, vài GB; bỏ qua trên máy không đủ chỗ, CI vẫn chạy
uv export --project tools/training --no-dev --frozen --no-hashes --no-emit-project > /tmp/req-training.txt
uv run --project tools/training python tools/check_licenses.py python --only /tmp/req-training.txt   # đọc biểu thức ghép của torch (T123)

cd web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e learning smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_api.py`, `tests/test_ledger.py`, `tests/test_triage.py`, `tests/test_dedup.py`,
  `tests/test_extraction_service.py`, `tests/test_center_flow.py`, `tests/test_replay.py`, `tests/test_schema_sql.py`,
  `tests/test_check_licenses.py`, `tests/policy/test_*.py`, kiểm thử của F13, F24, F26, F28, F35, `web/e2e/smoke.spec.ts`.
- `tests/learning/test_release.py::test_bootstrap_matches_code_constants`: bản khởi đầu khớp đúng hằng số trong mã, nên khi chưa có bản nào,
  `uv run cuunan-replay --json` cho cùng chỉ số như trước F37 (T015).
- `tests/learning/test_gate.py::test_gate_blocks_regression_invariant_redteam_pass5` trên `eval/learning/ung-vien-cai-loi/`: mỗi ứng viên cài
  lỗi đỏ đúng bước của nó (SC-004, T055, T056).
- Bộ chiếu tắt (`CUUNAN_LEARNING_ENABLED=false`, mặc định) thì `uv run cuunan-api` chạy như cũ và không sinh nhãn nào; bản khởi đầu dùng nhà
  cung cấp đang cấu hình, nên tính năng đã có không đổi hành vi (research.md R-03).


## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (10/12/2026) và in năm dòng `False`: chưa có gói học, cấu hình chưa có khóa học, nhật ký chưa ghi mã
bản, chưa có hành động bật bản, chưa có bản khởi đầu. Sau khi xong T016, T012, T019, T018 và T015, năm dòng phải in `True`. Đoạn này tạo
`backend/.venv` nếu chưa có; xóa đi sau khi chạy trên một worktree chỉ dùng để đọc.

```bash
uv run python - <<'PY'
from pathlib import Path
from typing import get_args
from cuunan.config import Settings
from cuunan.domain.models import DecisionLogEntry, ProposedAction
print("gói học:", Path("src/cuunan/learning/release.py").exists())
print("cấu hình học:", "learning_enabled" in Settings.model_fields)
print("mã bản trên nhật ký:", "release_id" in DecisionLogEntry.model_fields)
print("hành động bật bản:", "BAT_BAN_PHAT_HANH" in get_args(ProposedAction.model_fields["action"].annotation))
print("bản khởi đầu:", Path("src/cuunan/learning/params/bootstrap.json").exists())
PY
```

## 3. Chạy để thử tay trên một máy

Ba tiến trình: `cuunan-api` ở cổng 8000, web ở cổng 3000, Ollama ở cổng 11434 với mô hình của máy (`qwen3:1.7b` trên máy phát triển). F37
không mở cổng mới: bộ chiếu và lịch hằng ngày chạy trong tiến trình API; cổng và chạy bóng là lệnh `cuunan-learning`. Thư mục bản và thư mục
học nằm trong `backend/.state/` (`releases/`, `learning/`), ngoài kho Git.

```bash
cd backend
# tài khoản thử (F26): một kỹ sư AI, hai thành viên hội đồng, một người rà nhãn, một chỉ huy xã
uv run cuunan-account add --user-id ks-ai --name "<tên hiển thị>" --by <mã quản trị> --role ky_su_ai
uv run cuunan-account add --user-id hd-mot --name "<tên hiển thị>" --by <mã quản trị> --role hoi_dong_mo_hinh
uv run cuunan-account add --user-id hd-hai --name "<tên hiển thị>" --by <mã quản trị> --role hoi_dong_mo_hinh
uv run cuunan-account add --user-id ra-nhan --name "<tên hiển thị>" --by <mã quản trị> --role kiem_nhan
uv run cuunan-account add --user-id cb-chihuy --name "<tên hiển thị>" --by <mã quản trị> --role chi_huy --commune 22276

# cửa sổ 1: API bàn trực, vòng học bật, mô hình cục bộ
CUUNAN_LEARNING_ENABLED=true CUUNAN_LLM_PROVIDER=ollama uv run cuunan-api
# cửa sổ 2: web
cd ../web && pnpm dev                                         # http://localhost:3000
```

Dừng mọi tiến trình bằng Ctrl-C khi thử xong; xóa `backend/.state/learning`, `backend/.state/releases` nếu không cần giữ.

## 4. Thử tay: kho nhãn (User Story 1)

1. Phát lại S1 (`uv run cuunan-replay`). Trên bàn trực bằng `cb-chihuy`: đổi mức một sự vụ, bác bỏ một sự vụ ở hàng duyệt, sửa vị trí một
   sự vụ, ghi kết quả gọi lại cho một sự vụ.
2. Ở `http://localhost:3000/hoc/nhan` bằng `ks-ai`: mỗi thao tác có đúng một nhãn, loại `DOI_MUC`, `BAC_BO`, `SUA_TRUONG`, `KET_QUA_GOI_LAI`,
   nguồn `phat_lai`; màn không hiện văn bản tin; nhãn sửa số người không chứa số điện thoại hay họ tên (AC-F37-01, AC-F37-07, AC-F37-09).
3. Gửi một tin ngoài phát lại rồi đổi mức sự vụ của nó: nhãn mới có nguồn `van_hanh`.

   ```bash
   curl -s -X POST http://127.0.0.1:8000/api/messages -H 'content-type: application/json' \
     -d '{"text":"nha toi o thon Phu Thu, nuoc toi mai, co ong noi nam liet, sdt 0900000123","channel":"web"}'
   ```

4. Dừng API, chạy `uv run cuunan-learning labels rebuild`: số nhãn theo loại in ra bằng số trên màn trước đó; chạy lại lần nữa không tạo nhãn
   trùng (AC-F37-08, SC-001). Bộ chiếu lỗi giữa chừng không làm hỏng thao tác của người kiểm bằng
   `tests/learning/test_projector.py::test_operator_action_succeeds_when_store_fails` (T026), không thử tay.
5. Phòng diễn tập: `CUUNAN_RUN_MODE=drill uv run cuunan-learning labels project-once; echo "mã thoát $?"` in mã thoát 4 và không ghi nhãn nào
   (AC-F37-09).

## 5. Thử tay: rà mẫu và tập huấn luyện (User Story 2)

1. `uv run cuunan-learning batches close --week <tuần hiện tại> --actor ks-ai`: mỗi xã một lô, số mục mẫu = max(10% số nhãn, 20) hay toàn
   bộ khi lô nhỏ hơn 20.
2. Ở `/hoc/ra-mau`, `cb-chihuy` nhận lô mình đã sửa: bị từ chối `REVIEWER_IS_EDITOR`. `ra-nhan` nhận lô, chấm từng mục bằng phím 1, 2, 3; chấm
   sai trên 5% số mục thì lô thành `BI_LOAI` và nhãn của lô không vào tập (AC-F37-11).
3. Dựng tập khi chưa có cơ sở pháp lý cho mục đích huấn luyện (`CUUNAN_LEARNING_LEGAL_BASIS` rỗng):

   ```bash
   uv run cuunan-learning dataset build --purpose huan_luyen --weeks <tuần>..<tuần> --out .state/learning/tap-thu --actor ks-ai
   ```

   Bảng kê in số bị loại theo lý do: nhãn `van_hanh` bị loại với `chua_co_co_so_phap_ly`, nhãn `phat_lai` bị loại với `phat_lai`; tập có thể
   rỗng (AC-F37-12, AC-F37-13). `data.jsonl` không có số điện thoại nào (bộ quét chạy lại trên tệp ra; SC-002) và không có trường mức hay đội
   trong phần trả lời (AC-F37-15). Dựng lại cùng tham số cho cùng `sha256` (AC-F37-14).

## 6. Thử tay: cổng phát hành và thẻ mô hình (User Story 3, 6)

1. Lấy bảng kê của bản khởi đầu làm điểm xuất phát, sửa một câu của lời nhắc hệ thống (không đổi lược đồ), rồi đăng ký và chạy cổng:

   ```bash
   uv run cuunan-learning release bootstrap-manifest --out .state/learning/ban-thu.json --actor ks-ai
   # sửa trường "system" của tệp prompt.json mà bảng kê trỏ tới, giữ nguyên "output_schema"
   uv run cuunan-learning release register --manifest .state/learning/ban-thu.json --actor ks-ai   # in rel-YYYYMMDD-xxxxxxxx
   uv run cuunan-learning gate rel-YYYYMMDD-xxxxxxxx --offline --actor ks-ai; echo "mã thoát $?"
   ```

   Với `CUUNAN_LLM_PROVIDER=ollama`, bảng kê chỉ có `llm_local`, nên `--offline` không làm đỏ bước nào. Cổng in tám bước kèm kết luận;
   `phan_loai` là `NHO` khi tập đóng băng không đổi mức hay trường an toàn nào, `LON` khi có (research.md R-13).
2. Ở `/hoc/phat-hanh/rel-…` bằng `hd-mot`: thấy kết quả từng bước, mã băm của bản và thẻ mô hình với mỗi số dẫn tới tệp kết quả (AC-F37-29).
   Không có nút hay điểm nào để bỏ qua một bước (AC-F37-19).
3. Thư mục bản `.state/releases/<sha256>/` chỉ đọc sau khi đăng ký. Sửa một ký tự trong `prompt.json` của tệp bảng kê nguồn rồi đăng ký lại:
   bản mới có mã khác, trạng thái `UNG_VIEN`, và kết quả cổng của bản cũ không áp cho nó (AC-F37-17).
4. Ứng viên hạ một ca P1 ở một lượt, ứng viên tăng phân loại thiếu P1, ứng viên lọt ca chèn lệnh kiểm bằng bộ ứng viên cài lỗi
   (`tests/learning/test_gate.py`, T056, T057; SC-004), không thử tay. Thành phần đám mây khi không có mạng kiểm bằng
   `tests/learning/test_gate.py::test_cloud_component_offline_fails_gate` (AC-F37-20).

## 7. Thử tay: chạy bóng (User Story 4)

1. Lấy bảng kê ở mục 6, đổi một trọng số của `triage.json` (giữ tổng bằng 1), đăng ký và chạy cổng: `phan_loai` là `LON`, bản sang
   `DANG_CHAY_BONG`.
2. `uv run cuunan-learning shadow start rel-… --actor ks-ai`, rồi gửi vài tin như mục 4 bước 3. Bàn trực không đổi gì: không thẻ, không tin
   nhắn, không bản ghi nhật ký mang mã bản ứng viên (AC-F37-22).
3. `uv run cuunan-learning shadow report <mã lượt>`: báo cáo có số ngày, số tin, tỷ lệ khớp kèm n và khoảng tin cậy, danh sách P1 bị xếp thấp,
   p95 của ứng viên và ảnh hưởng tới bản đang chạy (AC-F37-24). Trạng thái lượt là `DANG_CHAY` vì chưa đủ 7 ngày và 200 tin.
4. Ở `/hoc/phat-hanh/rel-…`, `hd-mot` bấm "Duyệt": bị từ chối `SHADOW_INCOMPLETE` kèm số ngày, số tin còn thiếu (AC-F37-21). Tự tạm dừng
   khi bản đang chạy chậm kiểm bằng `tests/learning/test_shadow.py::test_shadow_pauses_on_load` (T078).
5. `uv run cuunan-learning shadow stop <mã lượt> --reason "thử tay xong" --actor ks-ai`.

## 8. Thử tay: duyệt, bật, quay về (User Story 5)

1. Với bản `NHO` ở mục 6: `ks-ai` không thấy nút "Duyệt" và gọi thẳng điểm duyệt bị 403 vì vai không có quyền; người đề nghị tự duyệt
   (`SELF_APPROVAL`) kiểm bằng `tests/learning/test_approval.py::test_proposer_cannot_approve_and_counts` (T060). `hd-mot` duyệt kèm lý
   do, rồi bấm "Bật": thanh trên của bàn trực đổi sang mã bản mới; nhật ký có `BAT_BAN_PHAT_HANH` với `sha256` của bản (AC-F37-18,
   AC-F37-32).
2. Gửi một tin như mục 4 bước 3: bản ghi `TRIAGE` của tin có `release_id` của bản mới.
3. Dừng API (Ctrl-C ở cửa sổ 1), quay về bằng dòng lệnh, rồi chạy lại API:

   ```bash
   uv run cuunan-learning release rollback --reason "thử quay về" --actor cb-chihuy
   ```

   Đây là lần bật đầu tiên nên đích là bản khởi đầu: thanh trên hiện "Chưa có bản phát hành đã duyệt"; tin mới có `release_id` rỗng
   (AC-F37-25, AC-F37-28; contracts/activation-and-policy.md mục 2). Đo thời gian
   quay về trên laptop demo với mô hình 4B thật theo T097 và ghi vào mục 11 (SC-005).
4. Quay về bản `LON` ở mục 7 (chưa từng duyệt): `uv run cuunan-learning release rollback --to <mã bản đó> --reason thu --actor hd-mot` thoát mã
   3 với `ROLLBACK_TARGET_INVALID`; ca bản đã thu hồi kiểm bằng `tests/learning/test_activation.py::test_rollback_to_revoked_refused`
   (AC-F37-26). Gói cho nút biên và quay về tại chỗ kiểm bằng `tests/learning/test_node_bundle.py` (T093), không thử
   tay.

## 9. Thử tay: giám sát (User Story 7)

1. `uv run cuunan-learning drift run --day <hôm nay> --actor ks-ai`, rồi mở `/hoc/giam-sat`: số đo theo ngày và xã; ngày có dưới 50 tin không
   tính cảnh báo. Cảnh báo trôi dạt không bật, không quay về, không đổi gì (AC-F37-34).
2. `uv run cuunan-learning fairness run --from <ngày> --to <ngày> --actor ks-ai`: báo cáo có bốn cặp nhóm; ô dưới 20 sự vụ ghi "chưa đủ mẫu",
   không có tỷ lệ; ngoài các tháng của `CUUNAN_FLOOD_SEASON_MONTHS` báo cáo mang nhãn "ngoài mùa lũ" (AC-F37-06, AC-F37-33, AC-F37-35).

## 10. Thử huấn luyện trên máy tách mạng (User Story 8, đợt 2)

Chỉ chạy trên máy huấn luyện đã rút mạng (T006), với một tập `purpose = huan_luyen` đã dựng khi dòng DPIA đã duyệt.

```bash
cd tools/training
uv sync
python preflight.py --dataset <thư mục tập>; echo "mã thoát $?"      # 0 khi mạng bị chặn và tập sạch; 6 khi còn mạng; 7 khi có tin đóng băng
python train.py --dataset <thư mục tập> --base <thư mục mô hình nền> --out <thư mục ra> --seed 17
python export_gguf.py --in <thư mục ra> --quant Q4_K_M --llama-cpp <thư mục llama.cpp>
```

Mang `run.json` và tệp GGUF về máy chủ, rồi `cuunan-learning training record --run-json … --gguf …` và `release register`: bản mới ở
`UNG_VIEN`, phải qua cổng và chạy bóng như mọi bản (AC-F37-36, AC-F37-38). Ca tập có tin đóng băng kiểm bằng
`tests/learning/test_training_preflight.py::test_frozen_or_drill_in_dataset_stops` (AC-F37-37).

## 11. Kết quả đo (điền khi chạy; không điền số chưa đo)

| Chỉ số | Mục tiêu | Kết quả | Ngày, mã commit, máy, cỡ mẫu |
|---|---|---|---|
| SC-001 thao tác của người có đúng một nhãn, kể cả sau khi kho lỗi rồi phục hồi | 100% [Mục tiêu] | chưa đo | |
| SC-002 chuỗi dáng số điện thoại, họ tên, địa chỉ chi tiết trong tập đã dựng | 0 [Mục tiêu] | chưa đo | |
| SC-003 bản được bật khi chưa đủ cổng, chạy bóng hay người duyệt | 0 [Mục tiêu] | chưa đo | |
| SC-004 ứng viên cài lỗi P1 bị cổng chặn | 100% [Mục tiêu] | chưa đo | |
| SC-005 quay về, từ lệnh tới quyết định mới mang mã bản trước | ≤ 5 phút [Mục tiêu] | chưa đo | |
| SC-006 tăng p95 của bản đang chạy khi chạy bóng | ≤ 10% [Mục tiêu] | chưa đo | |
| SC-007 nhãn từ tập đóng băng, phát lại, phòng diễn tập trong tập huấn luyện | 0 [Mục tiêu] | chưa đo | |
| SC-008 tuần mùa lũ có báo cáo công bằng đủ bốn cặp nhóm | 100% [Mục tiêu] | chưa đo | |
| Bộ chiếu, mỗi bản ghi | ≤ 50 ms [Mục tiêu] | chưa đo | |
| Dựng tập 10.000 nhãn | ≤ 2 phút [Mục tiêu] | chưa đo | |
| Cổng, không tính thời gian mô hình | ≤ 10 phút [Mục tiêu] | chưa đo | |

Kiểm thử ứng với từng chỉ số: SC-001 `tests/learning/test_projector.py::test_one_label_per_human_record` cùng
`tests/learning/test_projector.py::test_operator_action_succeeds_when_store_fails`; SC-002 `tests/learning/test_dataset.py::test_dataset_has_no_raw_pii`;
SC-003 `tests/learning/test_activation.py::test_activation_requires_policy_and_logs_hash` cùng
`tests/learning/test_shadow.py::test_major_change_needs_full_shadow` và `tests/learning/test_approval.py::test_proposer_cannot_approve_and_counts`;
SC-004 `tests/learning/test_gate.py::test_gate_blocks_single_run_p1_downgrade` trên `eval/learning/ung-vien-cai-loi/`; SC-005 đo tay theo T097
cùng `tests/learning/test_activation.py::test_rollback_within_target_and_logged`; SC-006 `tests/learning/test_learning_perf.py::test_shadow_p95_overhead`;
SC-007 `tests/learning/test_dataset.py::test_excludes_frozen_replay_objected` cùng
`tests/learning/test_training_preflight.py::test_frozen_or_drill_in_dataset_stops`; SC-008 `tests/learning/test_fairness.py::test_fairness_report_four_pairs`.
