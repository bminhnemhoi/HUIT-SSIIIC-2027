# Kế hoạch triển khai (Implementation Plan): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/002-decision-ledger/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0005 (lưu trữ repository), ADR-0008 (nhật ký quyết định chuỗi băm)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Lõi nhật ký đã có và đúng thiết kế. `DecisionLedger` ghi thêm có khóa, băm SHA-256 trên JSON chuẩn hóa có
`prev_hash`, gốc là 64 chữ số 0. `verify()` báo dòng đứt đầu tiên; có hàm đọc theo sự vụ và nạp lại từ JSONL.
`transition()` ghi đúng một bản ghi cho mỗi chuyển (I7). API `/api/ledger`, `/api/ledger/verify` và bàn trực
đã hiện bảng nhật ký, đầu chuỗi và cờ hợp lệ.

So với ADR-0008 và hiến pháp, GĐ0 còn bốn khoảng trống:

1. Chưa có kho lưu bền chặn sửa và xóa. Hiện chỉ có bộ nhớ hoặc JSONL sửa được; trigger chỉ nằm ở lược đồ
   Postgres thí điểm và chưa từng chạy.
2. Hợp đồng thiếu `approver_id` và `inputs_hash`.
3. Dữ liệu cá nhân lọt vào nhật ký qua ghi chú gọi lại, ghi chú duyệt kế hoạch và tọa độ ghim vị trí. Đây là
   vi phạm CC-08 trong mã hiện tại.
4. Bản ghi của cổng chính sách dùng giờ máy thật.

Cách làm:

- Kho SQLite một tệp bằng `sqlite3` của thư viện chuẩn, chế độ WAL, có trigger chặn UPDATE, DELETE và bản
  ghi nối sai chuỗi.
- Hai trường mới không đưa vào dạng chuẩn hóa khi để trống, nên chuỗi cũ không đứt.
- Bộ che chữ tự do được gọi tập trung trong `append()`.
- Đồng hồ chung được truyền vào `DecisionLedger`.

GĐ1 thêm:

- xuất JSONL qua POL-006;
- công cụ kiểm chứng độc lập chỉ dùng thư viện chuẩn;
- neo đầu chuỗi trên báo cáo nhanh;
- kiểm toán AG4, I1, I6;
- sửa lỗi quyền ở trigger của Postgres thí điểm.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`). TypeScript (`web/`) cho kiểu `LedgerEntry`, nhãn hiển thị và nút xuất

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 cho hợp đồng `DecisionLogEntry`. Thư viện chuẩn: `hashlib`, `json`, `sqlite3`, `threading`. FastAPI cho đọc, kiểm chứng và xuất. LangGraph 1.3, chỉ ở chỗ nút `apply_*` được gọi sau `interrupt()`. Next.js + shadcn/ui cho bảng nhật ký

**Lưu trữ (Storage)**: GĐ0 hiện lưu trong bộ nhớ, tùy chọn ghi thêm JSONL (`backend/src/cuunan/config.py:40-41`). Sẽ thay bằng tệp SQLite `<state_dir>/ledger.sqlite3` có trigger (mới, T016); JSONL giữ làm định dạng xuất. GĐ1 dùng bảng `audit_log` của Postgres thí điểm theo `infra/db/schema.sql:319-360`, sau khi sửa quyền (T042)

**Kiểm thử (Testing)**: pytest `backend/tests/`: `test_ledger.py`, cùng các tệp mới `test_ledger_store.py`, `test_ledger_perf.py`, `test_ledger_decisions.py`, `test_ledger_redaction.py`, `test_ledger_clock.py` (GĐ0); `test_ledger_audit.py`, `test_sitrep_anchor.py`, `test_verify_ledger_tool.py`, `test_pilot_audit_log.py` (GĐ1). Mỗi việc kiểm thử chạy song song ghi vào một tệp riêng. Playwright `web/e2e/ledger.spec.ts` (mới, GĐ1). Không dùng LLM nên không có ca promptfoo

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest; GĐ1 thêm dịch vụ Postgres trong CI cho kho thí điểm

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`, cộng một công cụ dòng lệnh độc lập `tools/verify_ledger.py` (GĐ1)

**Mục tiêu hiệu năng (Performance Goals)**: ghi trung vị ≤ 5 ms trên 1.000 lần ghi liên tiếp vào kho lưu bền [Mục tiêu]; kiểm chứng toàn chuỗi 5.000 bản ghi ≤ 1 s trên laptop demo [Mục tiêu]; công cụ kiểm chứng độc lập chạy xong tệp xuất của một lần phát lại S1 trong ≤ 1 phút [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7); không ghi số điện thoại, họ tên, tọa độ thô vào nhật ký (AG6, CC-08); không đổi dạng chuẩn hóa theo cách làm đứt chuỗi đã ghi; mỗi chuỗi chỉ có một tiến trình ghi (ADR-0008); không thêm phụ thuộc ở GĐ0; mã đóng băng lúc 16:00 11/12

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 có 77 tin, mỗi lần phát lại sinh vài trăm bản ghi; một buổi demo có vài lần phát lại, tổng dưới 10.000 bản ghi; một xã, mỗi lần triển khai là một chuỗi

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/ledger/ledger.py` | `DecisionLedger`: GENESIS (:22), `_canonical`/`_digest` (:25-30), nạp và kiểm chứng khi mở (:37-49), `append()` (:61-94), `verify()` (:96-104), `for_incident()` (:106-107) | Lỗi toàn vẹn chỉ là chuỗi "dòng i", không có `seq` có cấu trúc. `verify()` chỉ kiểm danh sách trong bộ nhớ, không đọc lại tệp. JSONL ghi không `fsync`. `at` mặc định là giờ máy thật |
| `backend/src/cuunan/domain/models.py:319-332` | Hợp đồng `DecisionLogEntry` (strict, `extra=forbid`) | Thiếu `approver_id` và `inputs_hash` mà ADR-0008 liệt kê |
| `backend/src/cuunan/domain/state_machine.py:74-97` | `transition()` kiểm bất biến rồi ghi `STATE:A->B` kèm `reason`, `role` | Không ghi `approver_id`; `reason` không qua bộ che |
| `backend/src/cuunan/service/center.py` | Mọi điểm ghi nhật ký: :226-237 `MSG:RECEIVED`, :257-271 `EXTRACT`, :281-288 `MERGE`, :343-359 `TRIAGE`, :399-406 `OUTBOX`, :504-516 `PRIORITY_OVERRIDE`, :536-543 `CALLBACK`, :587-594 `SET_LOCATION`, :614-622 `ESCALATED`, :626-640 `PLAN:DE_XUAT`, :716-722 `PLAN:DA_DUYET/TU_CHOI`, :766-773 `ALERT:P1_QUA_HAN` | :536-543 ghi `note` tự do không che. :587-594 ghi `lat`, `lon` thô. :716-722 ghi `note` không che và không có `inputs_hash`. :281-288 lý do gộp chứa khóa hộ. :322-342 tự hạ P1 khi xếp lại (thuộc F11) |
| `backend/src/cuunan/policy/engine.py:68-80` | Ghi `POLICY:CHAN` và `POLICY:HOI_NGUOI` | Không truyền `at`, nên lấy giờ máy thật. `CHO_PHEP` không được ghi (thuộc F18) |
| `backend/src/cuunan/nlp/normalize.py:14` | Mẫu nhận dạng số di động `_PHONE`, dùng qua `redact_phones` | Chỉ bắt số di động; số máy bàn bỏ sót (F05, F06). Bộ che của nhật ký dùng lại mẫu này |
| `backend/src/cuunan/graph/pipelines.py` | Nút `ask` (:76) và `await_approval` (:110) gọi `interrupt()`; nút `apply` (:88, :114) gọi `center.apply_*` | Checkpointer là `InMemorySaver` (:66, :98, :129). Khi có checkpoint bền (F03, GĐ1), nút `apply` chạy lại có thể ghi trùng |
| `backend/src/cuunan/api/main.py` | `/health` (:90-108, `ledger_entries`, `ledger_valid`); chi tiết sự vụ kèm nhật ký (:166-171); `GET /api/ledger` (:226-231, `limit` ≤ 5.000); `GET /api/ledger/verify` (:234-239) | Chưa có endpoint xuất. Lỗi kiểm chứng trả chuỗi, không có `broken_seq` |
| `backend/src/cuunan/config.py:40-41` | `state_dir`, `persist_ledger=False` | `infra/docker-compose.yml:20` bật, `backend/env.example:23` tắt |
| `backend/src/cuunan/reports/sitrep.py` | `sitrep_numbers`, `sitrep_text` | Chưa in neo đầu chuỗi |
| `infra/db/schema.sql:319-391` | Bảng `audit_log`; trigger chặn UPDATE/DELETE/TRUNCATE (:335-342); trigger nối chuỗi (:346-360); vai trò `NOLOGIN` (:383-385); `REVOKE` (:391) | Trigger nối chuỗi dùng `SELECT … FOR UPDATE`, nhưng :391 thu quyền UPDATE của `cuunan_app`, nên tài khoản ứng dụng không ghi được. Các vai trò không đăng nhập được. Compose đăng nhập bằng chủ sở hữu, nên trigger chặn không có tác dụng với ứng dụng |
| `web/src/components/console/reports-view.tsx:174-247` | `LedgerSection`: 200 bản ghi gần nhất, nút kiểm tra chuỗi, chip đầu chuỗi (:191-196) | Chưa có nút xuất |
| `web/src/lib/vocab.ts:270-271` | Nhãn `SET_LOCATION` hiện vĩ độ, kinh độ | Đổi khi bản ghi không còn tọa độ (T028) |
| `web/src/lib/api/types.ts:139-151`, `:272-277` | Kiểu `LedgerEntry`, `LedgerVerify` | Thêm trường mới (T005) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — (GĐ0) | — | — | Không thêm phụ thuộc: `sqlite3`, `hashlib`, `json` thuộc thư viện chuẩn Python | — |
| pg8000 (GĐ1, nhóm tùy chọn `pilot`) | ≥ 1.31 | BSD-3-Clause | Trình điều khiển Postgres thuần Python, đồng bộ, cho kho nhật ký thí điểm (T043). Không chọn psycopg vì LGPL-3.0 thuộc nhóm "cần duyệt riêng" của `tools/check_licenses.py` | Chưa; ghi khi T043 thêm gói |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Hành động có hậu quả duy nhất F02 thêm là xuất nhật ký ra ngoài (GĐ1). Việc này đi qua `XUAT_BAO_CAO` của POL-006 và do `chi_huy` duyệt: `backend/tests/policy/test_pol_006_report_release.py::test_external_needs_commander`; dự kiến `backend/tests/test_api.py::test_ledger_export_requires_role` (T030, T035) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `backend/src/cuunan/domain/models.py:319-332` (strict, `extra=forbid`). Thêm validator đòi `approver_id` trùng `actor_id` với quyết định của người: `backend/tests/test_ledger.py::test_entry_requires_approver_for_human_decisions` (T003, T004) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F02 không tự chuyển trạng thái; bản ghi được ghi tại `backend/src/cuunan/domain/state_machine.py:74-97`; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | Tính năng không dùng LLM và không quyết ưu tiên hay phân công. Nó chỉ ghi lại `model_version` khi bên khác ghi đầu ra của mô hình đã qua hợp đồng |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Bản ghi quyết định của người được ghi trong nút `apply`, sau `interrupt()`: `backend/src/cuunan/graph/pipelines.py:88-90`, `:114-116`. Xuất nhật ký qua POL-006 (T035). Khóa chống lặp cho nút chạy lại: `backend/tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry` (T041, T045, GĐ1, làm trước khi F03 bật checkpoint bền) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`; `backend/tests/test_replay.py::test_s1_scenario_safety_bar`. Kho chặn sửa và xóa: `backend/tests/test_ledger_store.py::test_store_rejects_update` (T010, T016) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Ghi, kiểm chứng, kiểm toán đều chạy cục bộ; `specs/002-decision-ledger/quickstart.md` chạy khi tắt mạng (T048). Bản ghi trích xuất giữ nhãn nguồn. Mốc 5 ms và mọi SC gắn [Mục tiêu]. Đồng hồ chung: `backend/tests/test_ledger_clock.py::test_policy_entries_use_scenario_clock` (T022, T029) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Mã hiện tại vi phạm ở `backend/src/cuunan/service/center.py:536-543` (ghi chú gọi lại), `:716-722` (ghi chú duyệt) và `:587-594` (tọa độ). Plan sửa trong GĐ0 bằng T026, T027: `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger`, `::test_set_location_entry_has_no_raw_coordinates`. Số trong tin người dân đã không lọt: `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | GĐ0 không thêm gói. GĐ1 thêm pg8000 (BSD-3-Clause) ở nhóm tùy chọn, kiểm bằng `tools/check_licenses.py` (T043) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế nhật ký theo ADR-0008 của đội; không dùng thuật ngữ cấm; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T046) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Cả 19 AC đều có dòng trong ma trận AC → kiểm thử của `specs/002-decision-ledger/tasks.md`. Mỗi phase có "### Kiểm thử" đứng trước "### Cài đặt". AC-F02-07 đã có `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition` |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Nhãn "Nhật ký quyết định", "Kiểm tra chuỗi băm" đã có ở `web/src/components/console/reports-view.tsx:183-204`; nhãn "Xuất nhật ký" sẽ thêm ở T037, kiểm bằng `web/e2e/ledger.spec.ts` (T034). Đầu vào thực địa (lý do không dấu, viết tắt, có số điện thoại) có ở AC-F02-09: `backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger` |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận sau khi viết `data-model.md` và `contracts/`.
CC-08 chỉ còn ĐẠT nếu T026 và T027 xong trước 16:00 11/12. Nếu không xong, cổng này đổi thành VI PHẠM và cần
một dòng ở "Theo dõi độ phức tạp" do Vai A duyệt. Khóa hộ trong lý do gộp là định danh gián tiếp; được chấp
nhận với dữ liệu tổng hợp ở GĐ0; T049 đã rút gọn ngày 24/12/2026, nhật ký chỉ còn loại lý do.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/002-decision-ledger/
├── spec.md                         # đặc tả, 19 kịch bản chấp nhận, mục Hiện trạng
├── plan.md                         # tệp này
├── research.md                     # Phase 0: D1–D14
├── data-model.md                   # Phase 1: bản ghi, dạng chuẩn hóa, danh mục hành động, DDL
├── quickstart.md                   # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── ledger-api.md               # endpoint đọc, kiểm chứng, xuất
│   └── ledger-canonical-form.md    # đặc tả công khai cho công cụ kiểm chứng độc lập
├── checklists/requirements.md      # danh mục tự kiểm của spec
└── tasks.md                        # T001–T050
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/domain/models.py            # DecisionLogEntry: approver_id, inputs_hash, validator
backend/src/cuunan/domain/state_machine.py     # transition() ghi approver_id
backend/src/cuunan/ledger/ledger.py            # LedgerIntegrityError(seq, reason), clock, verify đọc lại kho, khóa chống lặp (GĐ1)
backend/src/cuunan/ledger/store.py             # (mới) kho SQLite một tệp có trigger
backend/src/cuunan/ledger/redact.py            # (mới) che chữ tự do cho nhật ký
backend/src/cuunan/ledger/audit.py             # (mới, GĐ1) kiểm toán AG4, I1, I6
backend/src/cuunan/service/center.py           # approver_id, inputs_hash, SET_LOCATION không tọa độ, clock
backend/src/cuunan/api/main.py                 # broken_seq; GĐ1: GET /api/ledger/export
backend/src/cuunan/reports/sitrep.py           # (GĐ1) neo đầu chuỗi
backend/src/cuunan/store/ledger_pg.py          # (mới, GĐ1) kho nhật ký thí điểm
infra/db/schema.sql                            # (GĐ1) sửa trigger và quyền của audit_log
tools/verify_ledger.py                         # (mới, GĐ1) công cụ kiểm chứng độc lập
backend/tests/test_ledger.py
backend/tests/test_ledger_store.py             # (mới)
backend/tests/test_ledger_perf.py              # (mới)
backend/tests/test_ledger_decisions.py         # (mới)
backend/tests/test_ledger_redaction.py         # (mới)
backend/tests/test_ledger_clock.py             # (mới)
backend/tests/test_ledger_audit.py             # (mới, GĐ1)
backend/tests/test_sitrep_anchor.py            # (mới, GĐ1)
backend/tests/test_verify_ledger_tool.py       # (mới, GĐ1)
backend/tests/test_pilot_audit_log.py          # (mới, GĐ1)
web/src/lib/api/types.ts
web/src/lib/vocab.ts
web/src/components/console/reports-view.tsx    # (GĐ1) nút "Xuất nhật ký"
web/e2e/ledger.spec.ts                         # (mới, GĐ1)
```

**Quyết định cấu trúc**:

- Mọi thứ thuộc nhật ký nằm trong `backend/src/cuunan/ledger/`, tức mô-đun M7 theo `docs/kien-truc/README.md`
  mục 2.
- Kho SQLite một tệp đặt cạnh `ledger.py` vì chỉ phục vụ nhật ký. Kho thí điểm đặt ở `backend/src/cuunan/store/`
  cùng các repository Postgres khác (ADR-0005).
- Bộ che đặt trong `ledger/` chứ không trong `nlp/`, vì nó phải chạy ở điểm ghi duy nhất là `append()`. Nó dùng
  lại `_PHONE` của `backend/src/cuunan/nlp/normalize.py` và đặt mẫu số máy bàn mới ngay cạnh `_PHONE` trong tệp
  đó (T026), để cả nhật ký lẫn cổng tiếp nhận (F05, F06) chỉ có một định nghĩa số điện thoại.
- Công cụ kiểm chứng độc lập đặt ở `tools/`, vì giám khảo chạy nó mà không cài gói `cuunan`.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Thứ tự làm và phương án cắt (GĐ0, trước 16:00 11/12)

Làm từ trên xuống, cắt từ dưới lên. Thứ tự này đặt việc rẻ và lộ ngay trước giám khảo lên đầu; kho SQLite đắt
nhất và có phương án thay nên đứng cuối.

1. **Đồng hồ chung** (T022, T029, khoảng 1h). Bảng nhật ký trên demo đang lẫn giờ năm 2026 của cổng chính sách
   với giờ kịch bản 19/11/2025; giám khảo thấy ngay.
2. **`approver_id`, `inputs_hash`** (T003, T004, T005, T020, T024, T025, khoảng 4.5h). Đúng nguyên văn
   AC-F02-03.
3. **Dữ liệu cá nhân** (T021, T026, T027, T028, khoảng 2.5h). Sửa vi phạm CC-08 đang có trong mã.
4. **Báo vị trí đứt theo `seq` và kiểm chứng đọc lại tệp** (T002, T009, T015, khoảng 2.5h). Đủ để trình
   diễn AC-F02-01 và AC-F02-05 trên tệp JSONL.
5. **Đo thời gian ghi** (T011, khoảng 0.5h).
6. **Kho SQLite có trigger** (T010, T016, T017, khoảng 4.5h), mốc kiểm lúc 12:00 11/12. Nếu chưa xanh thì
   T010 và T016 chuyển sang GĐ1; buổi demo dùng JSONL cùng T015, và mục Hiện trạng ghi trung thực AC-F02-02
   là "Một phần".

Việc của Vai A (T046, T047) và việc chạy quickstart (T048) làm song song, không nằm trên đường găng.

## Rủi ro và cách giảm

| Rủi ro | Ảnh hưởng | Cách giảm |
|---|---|---|
| Đổi `DecisionLogEntry` làm đứt chuỗi JSONL cũ hoặc làm hỏng kiểm thử khác | Cờ nhật ký đỏ trong buổi demo | Không đưa trường mới để trống vào dạng chuẩn hóa; kiểm thử băm cố định T003 chạy trước và sau T004 |
| `synchronous=FULL` của SQLite trên Windows vượt 5 ms | AC-F02-04 không đạt | Mặc định WAL + `synchronous=NORMAL`, vốn bền khi tiến trình chết và đủ cho AC-F02-06. T011 đo cả hai chế độ và ghi số thật vào quickstart |
| Bộ che bắt nhầm (che cả tên thôn) hoặc bỏ sót tên viết thường | Mất thông tin trong lý do, hoặc lọt tên | Chỉ che tên viết hoa đứng sau danh xưng. Bỏ sót tên viết thường là giới hạn đã biết (mục Trường hợp biên của spec); F13 nhắc người trực |
| Bản ghi chặn của cổng chính sách nằm giữa hai bản ghi của cùng một thao tác | Thứ tự khó đọc | Không đổi thứ tự ghi, chỉ đổi đồng hồ |
| Người có toàn quyền tắt trigger rồi viết lại toàn chuỗi | Kho một máy không chứng minh được | Neo đầu chuỗi trên báo cáo nhanh (GĐ1, T039) và trong tóm tắt xuất; ký số để GĐ2+ |
| Xung đột với phần tích hợp bản đồ (đang làm — nhánh feat/goong-geo) khi cùng sửa `center.py` | Xung đột khi gộp | T027 chỉ sửa khối `SET_LOCATION` (:587-594); gộp nhánh kia trước, hoặc rebase ngay sau |

## Phase 0: Nghiên cứu (research.md)

- Mười bốn quyết định, mỗi mục ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc:
  - D1: dạng chuẩn hóa hiện tại.
  - D2: tương thích ngược khi thêm trường.
  - D3: kho SQLite và chế độ đồng bộ đĩa.
  - D4: định nghĩa `inputs_hash` theo từng hành động.
  - D5: tập hành động bắt buộc có `approver_id`.
  - D6: bộ che chữ tự do.
  - D7: băm vị trí có muối.
  - D8: đồng hồ chung.
  - D9: xuất nhật ký.
  - D10: công cụ kiểm chứng độc lập.
  - D11: sửa trigger Postgres thí điểm.
  - D12: khóa chống lặp.
  - D13: luật kiểm toán.
  - D14: nhận bản ghi của tính năng khác vào danh mục (GĐ2+).
- Sau phase này không còn điểm cần làm rõ trong spec và plan. Các câu hỏi cần Vai A quyết (thời hạn lưu giữ,
  khóa hộ trong lý do gộp, định danh cán bộ, ghi verdict `CHO_PHEP`) đều có mặc định để làm tiếp.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**:
  - trường hiện có và trường mới của `DecisionLogEntry`, cùng validator;
  - dạng chuẩn hóa;
  - danh mục hành động và nội dung của từng loại, gồm `EXPORT` mới, các bản ghi đã có từ PR #46 và cách xoay
    chuỗi khi làm mới dữ liệu demo (mục 3.1);
  - bản ghi của F29, F30, F31, F33, F34, F35, F36, F37, F42, F43 đã nhận vào danh mục, kèm chín quy tắc chung
    (mục 3.2, GĐ2+); sổ tiền tố đã giữ chỗ (mục 3.4); hai trường mới `release_id`, `locale_pack` (mục 3.5, GĐ2+);
  - DDL SQLite và thay đổi cột của `audit_log` thí điểm;
  - cấu trúc kết quả kiểm chứng, tóm tắt xuất, neo và vi phạm kiểm toán.
- **contracts/**:
  - `ledger-api.md`: đọc; kiểm chứng có `broken_seq`; xuất ở GĐ1 với tiêu đề `X-Actor-Id`, `X-Actor-Role`;
  - `ledger-canonical-form.md`: đặc tả công khai để viết công cụ kiểm chứng độc lập.
- **quickstart.md**:
  - chạy kiểm thử nhật ký;
  - phát lại S1 và xem `ledger_entries`, `ledger_valid`;
  - gọi `/api/ledger/verify`;
  - trình diễn can thiệp vào kho;
  - làm mới chuỗi giữa hai buổi demo;
  - phần GĐ1 cho xuất nhật ký và công cụ kiểm chứng độc lập.
