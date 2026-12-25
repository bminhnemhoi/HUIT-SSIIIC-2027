# Hướng dẫn nhanh (Quickstart): kiểm chứng F35 ở chế độ OFFLINE

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` và Playwright về các tệp của F35) và từ dòng lệnh `cuunan-drill` của T013.
Kiểm thử chạy phòng diễn tập trong cùng tiến trình qua `DrillHarness`, với đồng hồ kịch bản giả, học viên mô phỏng bằng script, bộ
trích xuất quy tắc và chặn mọi kết nối ra ngoài, nên không cần mạng, không cần học viên thật (`mode=OFFLINE`, `llm_provider=none`). Mọi
học viên, đội, sự vụ và tin nhắn là tổng hợp; chỉ cây đơn vị hành chính là thật. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy
lệnh in tiếng Việt. F35 cần trình phát lại GĐ1 của F04, hàm TTO của F24, thao tác của F13, phán đoán cùng hộ của F09, bộ nối kênh của
F05, hộp thư đi của F16, sổ hộ tổng hợp của F38, thành phần nhãn của F41.

## 1. Chạy kiểm thử (trong `backend/` và `web/`)

```bash
cd backend
uv sync
uv run pytest -q tests/drills/ -m "not postgres"
uv run pytest -q -m postgres tests/drills/test_drill_postgres.py   # cần Postgres của infra/docker-compose.yml (T120)
uv run pytest -q tests/drills/test_scoring_perf.py                 # báo cáo của buổi 60 sự kiện ≤ 60 giây (T125)
uv run pytest -q                                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                                        # phải 0 lỗi
python ../tools/check_licenses.py                         # không có phụ thuộc mới; phải qua như trước

cd ../web
pnpm lint && pnpm typecheck && pnpm build
pnpm test:e2e drill smoke
```

Mong đợi sau khi xong các việc của từng đợt:

- Các kiểm thử trong ma trận AC → kiểm thử của tasks.md xanh.
- Kiểm thử đã có vẫn xanh: `tests/test_replay.py`, `tests/test_api.py`, `tests/test_dedup.py`, `tests/test_extraction_service.py`,
  `tests/test_ledger.py`, `tests/test_schema_sql.py`, kiểm thử của F05, F24, `web/e2e/smoke.spec.ts`.
- `tests/drills/test_drill_isolation.py::test_full_drill_no_real_outbound`: 0 socket ra ngoài, 0 lời gọi tới bộ nối `real`.
- `tests/drills/test_scoring.py::test_score_matches_hand_answers`: mọi chỉ số khớp `fixtures/hand_ledger_60/expected.json` (SC-003).

## 2. Kiểm hiện trạng trước khi làm (trong `backend/`)

Đoạn sau chạy được trên commit `dace1a6` (11/12/2026) và in bốn dòng `False`: chưa có gói diễn tập, cấu hình chưa có chế độ chạy, chưa
có bộ kiểm bản sao số, chưa có bản sao số xã Hòa Thịnh. Sau khi xong T069, T011, T106 và T109, bốn dòng phải in `True`.

```bash
uv run python - <<'PY'
from pathlib import Path
from cuunan.config import Settings
print("gói diễn tập:", Path("src/cuunan/drills/report.py").exists())
print("chế độ chạy:", "run_mode" in Settings.model_fields)
print("bộ kiểm bản sao số:", Path("../data/tools/check_twin.py").exists())
print("bản sao số xã Hòa Thịnh:", Path("../data/twins/22276/twin.json").exists())
PY
```

## 3. Kiểm dữ liệu của buổi (ở gốc repo)

```bash
python data/tools/check_scenario.py data/scenarios/D1-lu-mien-trung-A            # bộ kiểm của F04
python data/tools/check_scenario.py data/scenarios/D1-lu-mien-trung-B
python data/tools/check_twin.py data/twins/22276                                  # mã thoát 0
cd backend
uv run cuunan-drill check-scenario ../data/scenarios/D1-lu-mien-trung-A           # tệp diễn tập, băm, tham chiếu
uv run cuunan-drill check-pair ../data/scenarios/D1-lu-mien-trung-A ../data/scenarios/D1-lu-mien-trung-B
uv run cuunan-drill build ../data/scenarios/D1-lu-mien-trung-A --extractor rules \
  --fault-plan ../data/drills/fault-presets/D1-lu-mien-trung-5loi-A.json --check-effects
```

Mong đợi: `check-pair` in "đạt" và không dòng `failures`; `build --check-effects` in bảng năm dòng `fault_id, kind, source_ref,
expected_effect`, không dòng nào `khong_doi_ket_qua` trừ lỗi chủ ý ghi trong datasheet của D1 (T100); thư mục biến thể trên đĩa không đổi
ngoài `extraction_script.jsonl` và băm trong `drill.json`.

## 4. Chạy phòng diễn tập để thử tay

Hai tiến trình trên một máy: phòng diễn tập ở cổng 8200 và web của nó ở cổng 3020. Không cần bản vận hành; bước kiểm AC-F35-07 dùng
thêm bản vận hành ở cổng 8000. Bí danh và mã đăng nhập demo (HL-01, HV-01…HV-05) nằm trong `data/drills/demo-identities.md` (T019).

```bash
# thử từ chối khởi động (AC-F35-06): thoát mã 3, in tên biến, thư mục dữ liệu không có tệp nào
cd backend
CUUNAN_ZALO_OA_APP_SECRET=khong-dung CUUNAN_DRILL_DATA_DIR=.state/drill-thu uv run cuunan-drill serve; echo "mã thoát $?"
ls .state/drill-thu 2>/dev/null | wc -l                    # 0
CUUNAN_EDGE_MODEM=real uv run cuunan-drill serve; echo "mã thoát $?"   # 3
CUUNAN_DRILL_DATA_DIR=.state uv run cuunan-drill serve; echo "mã thoát $?"   # 4: trùng thư mục của bản vận hành

# cửa sổ 1: phòng diễn tập
CUUNAN_DRILL_DATA_DIR=.state/drill uv run cuunan-drill serve

# cửa sổ 2: web của phòng diễn tập
cd web && NEXT_PUBLIC_API_BASE=http://127.0.0.1:8200 pnpm dev --port 3020   # http://localhost:3020
```

Dừng mọi tiến trình bằng Ctrl-C khi thử xong; xóa `backend/.state/drill-thu` và `backend/.state/drill` nếu không cần giữ buổi.

## 5. Thử tay: buổi tách khỏi vận hành (User Story 1)

1. Đăng nhập HL-01 ở `http://localhost:3020/dien-tap/huan-luyen`. Tạo buổi "Thử D1-A": kịch bản `D1-lu-mien-trung-A`, bộ lỗi
   `D1-lu-mien-trung-5loi-A`. Nhập danh sách học viên từ CSV hai cột:

   ```text
   bi_danh,vai_trong_buoi
   HV-01,truc_xa
   HV-02,truc_xa
   HV-03,chi_huy
   ```

   Thử thêm cột `ho_ten`, hoặc một dòng có số điện thoại ở cột bí danh: bị từ chối kèm số dòng (AC-F35-09).
2. Mở bàn trực bằng HV-01 ở cửa sổ ẩn danh: dải "DIỄN TẬP · Thử D1-A" ở trên cùng mọi trang, kể cả trang người dân (AC-F35-01).
3. Bắt đầu buổi ở tốc độ ×60. HV-01 duyệt một ca P1; HV-03 duyệt phương án giao đội. Mục "Đã ghi lại (diễn tập)" có tin trả lời người
   dân và thẻ nhiệm vụ; `GET /api/reports/cap.xml` trả `<status>Exercise</status>`; báo cáo nhanh có dòng "DIỄN TẬP — không phải tình
   hình thật" ở đầu (AC-F35-08).
4. Ở một cửa sổ khác chạy bản vận hành (`uv run cuunan-api`) rồi `curl -i -X POST http://127.0.0.1:8000/api/drill/sessions`: 404;
   `curl -s http://127.0.0.1:8000/api/ledger/verify` cho cùng kết quả trước và sau (AC-F35-07).

## 6. Thử tay: dòng thời gian, tiêm tay, gọi lại (User Story 2)

1. Trên màn người huấn luyện, dòng thời gian hiện các sự kiện tiêm sắp tới của D1-A (đường liên thôn ngập, ca nô báo hỏng, mất mạng). Khi
   tới giờ kịch bản, đội đổi trạng thái trên màn Đội, đoạn đường đóng hiện trên bản đồ, nhãn chế độ đổi theo sự kiện chế độ của kịch
   bản (AC-F35-10).
2. Tiêm tay tin "nhà tôi ở thôn Phú Thứ, nước tới cổ ông nội, số 0900000123": tin vào hàng như tin kịch bản. Thử lại với một số
   ngoài dải `0900000xxx`: bị từ chối, hàng không đổi (AC-F35-11).
3. HV-01 bấm "Gọi lại" trên một sự vụ: thấy "Đã gửi yêu cầu đóng vai cho người huấn luyện". Màn người huấn luyện hiện câu trả lời kịch bản
   và kết quả gợi ý; HV-01 ghi kết quả gọi lại như thật (AC-F35-12).
4. Tạm dừng, tua tới giờ kịch bản 03:00, chạy tiếp: mọi sự kiện trước mốc đã áp dụng đúng một lần, không sự kiện nào lặp (AC-F35-13).
5. HV-01 mở `http://localhost:3020/dien-tap/huan-luyen`: bị chuyển về bàn trực (AC-F35-14).

## 7. Thử tay: kết thúc, công bố, báo cáo (User Story 3, 4)

Bản rút gọn chạy được từ 24/12/2026, khi chưa có phòng diễn tập (contracts/scoring.md mục 10). Trên API: phát một kịch bản, thao tác trên
bàn trực, dừng phát, rồi mở `GET /api/drill/reports/latest.md` với vai chỉ huy. Không có người thao tác thì chạy trong `backend/`:

```bash
uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11 --provider none --report bao-cao-s1.md   # thao tác do kịch bản máy bấm
```

Các bước dưới đây cần phòng diễn tập riêng.

1. Trong buổi, danh sách lỗi trên màn người huấn luyện bị che; mọi tin kịch bản có nhãn nguồn "kịch bản diễn tập" giống nhau (AC-F35-23).
2. Kết thúc buổi trước khi hết dòng thời gian: báo cáo có câu "Buổi chưa hoàn tất: dừng ở giờ kịch bản …" (AC-F35-20). Chạy một buổi mới
   tới hết để có buổi `ket_thuc`.
3. Mở `/dien-tap/bao-cao/<mã buổi>` bằng HL-01: câu cố định ở đầu, TTO theo P1, P2, P3, hai cột P1 thiếu, gộp nhầm và bỏ sót, danh sách ca
   mở được dòng thời gian, mục "chỉ số mở rộng" có `f35.p1_first_assignment_s` (AC-F35-02, AC-F35-15 – AC-F35-18). Mục lỗi cài trống.
4. Bấm "Công bố": mục lỗi cài hiện năm ca, mỗi ca một loại và tỷ lệ chấp nhận (AC-F35-03, AC-F35-24). Ca công bố bị sửa (danh sách hay
   muối khác lúc bắt đầu) kiểm bằng `tests/drills/test_fault_commitment.py` (T078), không thử tay.
5. Mở cùng báo cáo bằng HV-01: chỉ thấy dòng của mình, người quyết khác hiện "học viên khác", không có nút xuất (AC-F35-19).
6. Ghi chú "Buổi này chứng minh đội đã nâng hiệu quả cứu hộ" rồi lưu: bị chặn, trả hai cụm `chung minh`, `nang hieu qua` kèm câu (AC-F35-27).
   Xuất gói với ghi chú hợp lệ: JSON, CSV, Markdown, mỗi tệp mở đầu bằng câu cố định.

## 8. Thử tay: so hai biến thể (User Story 5)

Chạy một buổi với D1-B và bộ lỗi `D1-lu-mien-trung-5loi-B`, cùng ba học viên, tới hết. Mở `/dien-tap/so-sanh`, chọn buổi D1-A và D1-B:
bộ kiểm tương đương đạt; bảng có trước, sau, thay đổi, cỡ mẫu; không có chữ "có ý nghĩa" (AC-F35-04, AC-F35-26). Chọn buổi chưa hoàn tất ở
mục 7: bị từ chối.

## 9. Thử tay: bản sao số và học phần (User Story 6, 7)

```bash
cd backend
uv run cuunan-drill twin build-vulnerable --households ../data/scenarios/S1-dong-dak-lak-2025-11/households.json --twin ../data/twins/22276
python ../data/tools/check_twin.py ../data/twins/22276      # mã 0
cp -r ../data/twins/22276 /tmp/twin-loi && sed -i 's/"TONG-HOP-DOI"/"CC-BY-NC-4.0"/' /tmp/twin-loi/twin.json
python ../data/tools/check_twin.py /tmp/twin-loi            # mã 1, dòng "LỖI ...: T-LICENSE: ..." (AC-F35-29)
uv run pytest -q tests/drills/test_training_modules.py      # ba học phần: bản kê, chạy không mạng, câu chữ (AC-F35-32 – AC-F35-34)
```

Sổ hộ tổng hợp của S1 do `data/tools/gen_households.py` của F38 (PR #25) sinh; lớp `vulnerable_by_village.json` chỉ có số đếm theo thôn, ô 1–4 ghi "<5" (AC-F35-30,
AC-F35-31). Mở `docs/hoc-lieu/lu-mien-trung/README.md`: có mục tiêu, thời lượng, người duyệt nghiệp vụ hoặc câu "chưa có cố vấn nghiệp vụ
duyệt".

## 10. Kết quả đo (điền khi chạy; không điền số chưa đo)

| Chỉ số | Mục tiêu | Kết quả | Ngày, mã commit, máy, cỡ mẫu |
|---|---|---|---|
| SC-001 tin, lệnh, bản tin tới bộ nối thật | 0 [Mục tiêu] | chưa đo | |
| SC-002 thời gian có báo cáo của buổi 60 sự kiện | ≤ 60 giây [Mục tiêu] | 0,01 giây | 24/12/2026, 435586ec, máy phát triển Windows 11 (12 luồng), 463 bản ghi nhật ký, giữa của 3 lần, `uv run python -m tests.drills.test_scoring_perf` |
| SC-002 thời gian có báo cáo của buổi 2.000 sự kiện | ghi số đo, không đặt ngưỡng | 0,84 giây (0,82–1,20) | 24/12/2026, 435586ec, máy phát triển Windows 11 (12 luồng), buổi mẫu 60 tin lặp lại, 15.407 bản ghi nhật ký, giữa của 3 lần, cùng lệnh |
| SC-003 chỉ số khớp phép tính độc lập | 100% [Mục tiêu] | chưa đo | |
| SC-004 câu khẳng định hiệu quả trong báo cáo, học liệu đã xuất | 0 [Mục tiêu] | chưa đo | |
| SC-005 bản ghi có họ tên, số điện thoại, vị trí hộ trong bản sao số và báo cáo đã xuất | 0 [Mục tiêu] | chưa đo | |
| SC-006 một học phần trọn buổi trên máy không mạng, ≥ 5 học viên | 2–3 giờ [Mục tiêu] | chưa đo | |
| SC-007 tỷ lệ chấp nhận gợi ý sai trước và sau học phần (thí điểm) | không đặt ngưỡng | chưa đo | |
| SC-007 TTO trung vị P1 trước và sau học phần (thí điểm) | không đặt ngưỡng | chưa đo | |

Số đo của SC-007 luôn ghi kèm câu cố định "Số đo trong diễn tập, không phải hiệu quả ứng cứu thật" và đặt cạnh baseline người của F24
(T128), không suy diễn.
