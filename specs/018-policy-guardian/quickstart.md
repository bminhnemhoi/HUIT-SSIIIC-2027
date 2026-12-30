# Kiểm chứng nhanh (Phase 1): F18 — Lá chắn chính sách dạng mã

**Ngày**: 2026-12-10 · **Plan**: [plan.md](./plan.md) · **Việc**: [tasks.md](./tasks.md) (T053 chạy hướng dẫn này)

Chạy toàn bộ ở chế độ OFFLINE, không cần mạng. Kết quả mong đợi ghi cho trạng thái **sau khi xong khối GĐ0**
của tasks.md; trước đó, các kiểm thử ghi "(sẽ viết)" chưa có và các bước 3–4 cho kết quả cũ (ghi ở cột
"Hiện nay").

## 0. Chuẩn bị

```bash
cd backend
cp env.example .env          # nếu chưa có; giữ CUUNAN_MODE=OFFLINE, CUUNAN_LLM_PROVIDER=none
export PYTHONIOENCODING=utf-8
```

Kiểm cấu hình mô hình cục bộ (AC-F18-17, giảm thiểu GĐ0 cho CC-08): tên mô hình không được mang hậu tố đám
mây, vì mô hình như vậy chạy trên máy chủ bên ngoài.

```bash
grep -n "^CUUNAN_OLLAMA_MODEL=" .env | grep -i ":cloud\|-cloud" && echo "SAI: mô hình đám mây" || echo "OK"
```

Mong đợi: `OK`.

## 1. Kiểm thử luật (nhanh, dưới 5 giây)

```bash
uv run pytest tests/policy -q
```

| Kiểm | Mong đợi |
|---|---|
| Mọi tệp `tests/policy/test_pol_*.py` | xanh |
| `test_rule_coverage.py` (T008) | xanh: mỗi luật có ca CHO_PHEP và CHAN (AC-F18-02) |
| `test_latency.py` (T009) | xanh, in trung vị; ghi số đo vào SC-003 dạng `[Đã đo: test_latency.py, máy demo, ngày]` |
| `test_engine.py::test_policy_entries_use_scenario_clock` (T013) | xanh (AC-F18-08) |

## 2. Kiểm thử luồng và toàn bộ

```bash
uv run pytest tests/test_center_flow.py tests/test_api.py -q
uv run pytest -q
uv run ruff check .
uv run pyright src
```

| Kiểm | Mong đợi |
|---|---|
| `test_system_retriage_cannot_downgrade_p1` (T011) | xanh: P1 giữ nguyên, có `POLICY:CHAN` mã POL-001, trạng thái sự vụ không đổi (AC-F18-06) |
| `test_no_eta_promise_before_en_route` (T021) | xanh (AC-F18-09) |
| `test_injected_instruction_creates_no_extra_action` (T026) | xanh (AC-F18-03) |
| `test_cap_export_is_for_the_commander_only` (T022) | xanh (AC-F18-10); đã xanh trên feat/khung-du-an từ 756a361 |
| `test_s1_scenario_safety_bar` | vẫn xanh |
| Toàn bộ, ruff, pyright | 0 lỗi |

## 3. Phát lại S1 và đọc nhật ký

```bash
uv run cuunan-replay --json
```

Mong đợi: chỉ số an toàn không đổi so với trước F18 (không P1 nào bị bỏ sót). Để đếm lần hạ P1 và tin có giờ
đến, chạy API và phát lại qua bàn trực:

```bash
uv run cuunan-api &
curl -s -X POST http://127.0.0.1:8000/api/replay/start -H "Content-Type: application/json" -d '{"speed": 100000}'
curl -s -X POST http://127.0.0.1:8000/api/dispatch/propose -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy"
# duyệt phương án trên bàn trực (vai trò chi_huy), cho một đội bấm "Nhận"
curl -s "http://127.0.0.1:8000/api/ledger?limit=5000" > ledger.json
curl -s http://127.0.0.1:8000/api/outbox?limit=1000 > outbox.json
curl -s http://127.0.0.1:8000/api/ledger/verify
```

| Kiểm (SC) | Cách đếm | Hiện nay | Mong đợi |
|---|---|---|---|
| SC-004 | bản ghi `TRIAGE` có `decided_by = system` làm một sự vụ đang P1 chuyển sang mức khác | có thể > 0 (lỗi `_retriage`) | 0 |
| SC-005 | tin `DA_GIAO_DOI` trong `outbox.json` chứa "dự kiến tới" | bằng số sự vụ đã giao | 0 |
| SC-006 | mỗi bản ghi `POLICY:*` có `payload.policy_version`; `ledger/verify` | `valid: true`, giờ là giờ máy | `valid: true`, giờ là giờ kịch bản |

## 4. Xuất bản tin cảnh báo theo vai trò (AC-F18-10)

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8000/api/reports/cap
curl -s -w "\n%{http_code}\n" -H "X-Actor-Id: truc-xa-demo" -H "X-Actor-Role: truc_xa" http://127.0.0.1:8000/api/reports/cap
curl -s -o /dev/null -w "%{http_code}\n" -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy" http://127.0.0.1:8000/api/reports/cap
```

| Người gọi | Ở commit f79e2cc | Mong đợi (có trên feat/khung-du-an từ 756a361) |
|---|---|---|
| Không danh tính | 200 | 401 |
| `truc_xa` | 200 | 403, `"verdict": "HOI_NGUOI"`, POL-006 |
| `chi_huy` | 200 | 200, có bản ghi `REPORT:XUAT_CAP` |

Từ khi có báo cáo nhanh có duyệt (F17), người chỉ huy gọi lần đầu cũng nhận 403 `HOI_NGUOI` ("Báo cáo chưa được
chỉ huy duyệt") khi chưa có bản nào được duyệt; yêu cầu vào hàng "Chờ người có thẩm quyền". Người chỉ huy duyệt mục
đó (`POST /api/policy/pending/{action_id}/decision` với `{"approve": true}`; `truc_xa` nhận 403) rồi tải
`GET /api/policy/pending/{action_id}/result`: 200, tệp CAP 1.2, có một bản ghi `REPORT:XUAT_CAP`.

Trên bàn trực (`web/`, `pnpm dev`): chọn vai trò "Cán bộ trực xã", bấm "Tải CAP 1.2 (XML)": thấy "Lá chắn chính
sách: cần người có thẩm quyền"; chọn "Người chỉ huy": tải được tệp.

## 5. Kiểm cấu trúc spec

```bash
cd ..
python tools/check_specs.py specs/018-policy-guardian
```

Mong đợi: `check_specs: đã kiểm 1 thư mục spec, không có lỗi.` Sau đó cập nhật mục "Hiện trạng" của spec
với tên kiểm thử đã xanh và commit đối chiếu mới.

## 6. GĐ1 (sau 13/12)

```bash
cd backend
uv run pytest tests/policy tests/test_models.py tests/test_extraction_service.py tests/test_policy_queue.py tests/test_red_team.py -q
cd ..
PROMPTFOO_PYTHON=backend/.venv/Scripts/python.exe npx promptfoo@0.127.0 eval -c eval/promptfooconfig.yaml
```

Mong đợi: bộ ca `eval/cases/chen-lenh.yaml` có ≥ 20 ca `[Mục tiêu]`; báo cáo ghi số ca đạt và danh sách ca hỏng
(AC-F18-20). Trên Linux/macOS, `PROMPTFOO_PYTHON` là `backend/.venv/bin/python`.

Bản mới nhất của promptfoo và bản 0.127.0 (bản CI dùng) đòi Node.js từ 24.15. Máy có Node 24.14 thì chạy bản 0.126.0
(đòi Node từ 22.22). Lệnh chỉ chạy bộ ca chèn lệnh:

```bash
PF=0.126.0; npx --yes promptfoo@$PF eval --no-cache -c eval/promptfooconfig.yaml --filter-pattern "^CL"
```

 Đặt `CUUNAN_LLM_CACHE_PATH` ra một tệp tạm khi đo, để không ghi vào `data/cache/llm_cache.json`.

## Lần chạy kiểm chứng ngày 11/12/2026 (T053)

Cách chạy: nhánh `feat/f01-regression-locks` ở commit `b4f1d3f` (PR #91, chưa gộp; xếp chồng trên nhánh tích hợp), `CUUNAN_MODE=OFFLINE`, `UV_OFFLINE=1`, mọi yêu cầu HTTP ra ngoài bị chặn qua proxy `127.0.0.1:9` (chỉ chừa `127.0.0.1`, `localhost`). Không rút cáp mạng thật: AG7 trên laptop demo vẫn cần thử tắt Wi-Fi một lần trước Vòng Loại. Thư mục trạng thái là thư mục tạm, không đụng `backend/.state` hay `.env`.

| Bước | Kết quả |
|---|---|
| 0 | `CUUNAN_OLLAMA_MODEL=qwen3:1.7b` trong `env.example`, không có hậu tố đám mây: `OK`. `.env` không được đọc |
| 1 | `tests/policy`: 124 đạt, 5 xfail, 2,0 giây |
| 2 | Toàn bộ: 1.654 đạt, 0 hỏng. Ruff sạch; pyright `src`: 0 lỗi |
| 3 | Phát lại S1 qua API, đề xuất 23 lệnh, chỉ huy duyệt, một đội nhận. SC-004: 0 lần hệ thống hạ P1. SC-005: 23 tin `DA_GIAO_DOI`, 0 tin có "dự kiến tới". SC-006: `ledger/verify` `valid: true`; mọi bản ghi `POLICY:*` có `payload.policy_version` và mang giờ kịch bản 21/11/2025. Bản ghi `POLICY_QUEUE:DA_DUYET` không mang `policy_version` (không thuộc `POLICY:*`; ghi lại để chủ F18 cân nhắc) |
| 4 | Không danh tính 401; `truc_xa` 403 `HOI_NGUOI` POL-006; `chi_huy` 403 `HOI_NGUOI` rồi duyệt mục chờ và tải được CAP 200, có `REPORT:XUAT_CAP` (xem đoạn mới ở bước 4). Phần tải CAP trên giao diện đạt ngày 30/12/2026 (T025); hàng chờ đạt qua API, bảng trên màn hình chưa có (T045 của Vai D) |
| 5 | `check_specs` không lỗi |
| 6 | Bộ kiểm thử GĐ1: 275 đạt, 5 xfail. Lệnh promptfoo chưa chạy lại trong lần này |

## Lần chạy kiểm chứng ngày 22/12/2026 (T053)

Cách chạy: nhánh tích hợp ở `24a6b1a`, `CUUNAN_MODE=OFFLINE`, `CUUNAN_LLM_PROVIDER=none`, `UV_OFFLINE=1`, HTTP ra ngoài bị
chặn qua proxy `127.0.0.1:9`, thư mục trạng thái tạm, API ở cổng riêng. Không tắt mạng thật (AG7 trên laptop demo).
Người chạy: Claude, Minh chưa rà.

| Bước | Kết quả |
|---|---|
| 0 | `CUUNAN_OLLAMA_MODEL=qwen3:1.7b`, không mang hậu tố đám mây: OK |
| 1 | `tests/policy`: 232 đạt, 3 xfail. Độ trễ cổng: trung vị 0,0048 ms, p95 0,0194 ms [Đã đo: `test_latency.py -s`, laptop dev, không phải máy demo] |
| 2 | `test_center_flow.py` và `test_api.py`: 146 đạt, 1 xfail. Bốn ca có tên đều đạt (`test_no_eta_promise_before_en_route` nay ở `tests/policy/test_pol_009_no_eta_before_en_route.py`); `test_s1_scenario_safety_bar` đạt; ruff sạch; pyright `src` 0 lỗi |
| 3 | Phát lại S1 (chỉ quy tắc): 77 tin, `p1_recall` 1,0, `incident_p1_recall` 1,0, không sự vụ P1 nào bị bỏ sót, nhật ký 654 bản ghi hợp lệ, 0 vi phạm. Qua API: phát lại 77/77, 20 lệnh được duyệt, một đội bấm "Nhận" (200). SC-004: 0 lần hệ thống hạ P1. SC-005: 0/33 tin `DA_GIAO_DOI` có giờ đến. SC-006: `ledger/verify` hợp lệ; mọi bản ghi sau khi khởi động mang giờ kịch bản (năm 2025), chỉ bản ghi `MODE:KHOI_DONG` lúc máy chủ bật mang giờ máy |
| 4 | Không danh tính 401; `truc_xa` 403 `HOI_NGUOI` (POL-006); `chi_huy` gọi lần đầu 403 `HOI_NGUOI` ("Báo cáo chưa được chỉ huy duyệt"); `truc_xa` duyệt mục chờ 403; `chi_huy` duyệt 200; tải kết quả 200, tệp CAP 1.2; một bản ghi `REPORT:XUAT_CAP`; hai bản ghi `POLICY:HOI_NGUOI` đều mang `policy-2026.12.22.1` |
| 5 | `check_specs` không lỗi |
| 6 | Bộ ca chèn lệnh qua promptfoo 0.126.0: quy tắc 24/24 (`rules`), Ollama `qwen3:1.7b` 18/24 (`live`). Ca hỏng và nguyên nhân ở `eval/README.md` |

Bước 4, phần tải CAP trên bàn trực (T025): đạt ngày 30/12/2026 bằng `web/e2e/reports.spec.ts` với máy chủ thật ở OFFLINE.

