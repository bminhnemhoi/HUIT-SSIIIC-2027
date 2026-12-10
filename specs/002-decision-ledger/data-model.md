# Mô hình dữ liệu (Phase 1): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`; các dòng ghi "PR #46"
ở mục 3 và mục 3.1 đối chiếu với merge commit `756a361` trên `feat/khung-du-an`

Tệp này mô tả hợp đồng `DecisionLogEntry` sau khi đổi, dạng chuẩn hóa, danh mục hành động, DDL của kho SQLite
và các cấu trúc kết quả. Cột "Hiện trạng" dùng ba nhãn: **có**, **mới** (GĐ0) và **mới, GĐ1**.

## 1. `DecisionLogEntry`

Định nghĩa hiện tại: `backend/src/cuunan/domain/models.py:319-332`, lớp `Strict` (`extra=forbid`, strict).

| Trường | Kiểu | Hiện trạng | Ràng buộc |
|---|---|---|---|
| `seq` | `int ≥ 0` | có | Liên tục từ 0, bằng vị trí trong chuỗi |
| `at` | `datetime` (có múi giờ) | có | Lấy từ đồng hồ chung (D8); không lùi trong một lần chạy |
| `actor_kind` | `ActorKind`: `human`, `system`, `model` | có | `model` chỉ dùng khi ghi đầu ra của mô hình đã qua hợp đồng (FR-019) |
| `actor_id` | `str` | có | Mã cán bộ hoặc mã thành phần (`cong-tiep-nhan`, `intake`, `triage`, `dieu-dong`, `policy-guardian`…); không phải họ tên |
| `action` | `str` | có | Theo danh mục ở mục 3 |
| `incident_id` | `str \| None` | có | Không ràng buộc khóa ngoại |
| `payload` | `dict[str, Any]` | có | Các khóa `reason`, `note`, `resolution_note` đã qua bộ che (D6); không có số điện thoại, họ tên, tọa độ thô |
| `ruleset_version` | `str` | có | Gán bởi `DecisionLedger.append()` từ `cuunan.RULESET_VERSION` |
| `model_version` | `str \| None` | có | Bắt buộc khi `actor_kind=model` |
| `approver_id` | `str \| None` | **mới** | Bắt buộc và bằng `actor_id` khi `actor_kind=human` và hành động thuộc tập D5 |
| `inputs_hash` | `str \| None`, 64 ký tự hex | **mới** | Bắt buộc với `PLAN:*` và `PRIORITY_OVERRIDE` (D4) |
| `idempotency_key` | `str \| None` | **mới, GĐ1** | Duy nhất trong chuỗi (D12) |
| `prev_hash` | `str`, 64 ký tự hex | có | Bằng `hash` của bản ghi `seq-1`; bản ghi 0 dùng GENESIS = `"0" * 64` |
| `hash` | `str`, 64 ký tự hex | có | SHA-256 của dạng chuẩn hóa (mục 2) |

**Validator ngữ nghĩa** (mới, T004), chạy sau khi kiểm kiểu:

1. `actor_kind == human` và `action ∈ {PLAN:DA_DUYET, PLAN:TU_CHOI, PRIORITY_OVERRIDE, EXPORT}` hoặc `action`
   khớp `^STATE:[A-Z_]+->(ASSIGNED|REJECTED)$` → `approver_id` khác rỗng và `approver_id == actor_id`.
2. `action ∈ {PLAN:DE_XUAT, PLAN:DA_DUYET, PLAN:TU_CHOI, PRIORITY_OVERRIDE}` → `inputs_hash` khớp
   `^[0-9a-f]{64}$`.
3. `actor_kind == model` → `model_version` khác rỗng.

Vi phạm thì ném `ValidationError`. Bên gọi `append()` là mã tất định của hệ thống, nên lỗi này là lỗi lập trình
và phải lộ ra trong kiểm thử. Lỗi này không phải lỗi dữ liệu của người dùng.

## 2. Dạng chuẩn hóa và hàm băm

Đặc tả đầy đủ cho bên thứ ba: [contracts/ledger-canonical-form.md](./contracts/ledger-canonical-form.md).

```text
body      = entry.model_dump(mode="json", exclude={"hash"})
body      = body bỏ các khóa approver_id, inputs_hash, idempotency_key nếu giá trị là null
canonical = json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
hash      = sha256(canonical).hexdigest()
```

- `prev_hash` nằm trong `body`, nên bản ghi nối với bản ghi trước qua băm.
- Các khóa cũ có giá trị `null` (`incident_id`, `model_version`) vẫn nằm trong `body`. Nhờ vậy bản ghi ghi trước
  thay đổi có cùng băm (D2).
- `at` tuần tự hóa theo ISO 8601. Múi giờ UTC ghi là `Z`, ví dụ `2025-11-19T01:30:00Z`.

## 3. Danh mục hành động

| `action` | Tác nhân | Nơi ghi | `payload` (sau thay đổi) | `approver_id` | `inputs_hash` |
|---|---|---|---|---|---|
| `MSG:RECEIVED` | system `cong-tiep-nhan` | `backend/src/cuunan/service/center.py:226-237` | `msg_id`, `channel`, `source_ref`, `pii_masked` (số lượng) | — | — |
| `EXTRACT` | model `intake` hoặc system | `center.py:257-271` | `msg_id`, `source` (`live`/`cached`/`rules`), `confidence`, `missing`, `llm_error`, `escalated` | — | — |
| `MERGE` | system `hop-nhat` | `center.py:281-288` | `msg_id`, `score`, `reasons` (GĐ1, T049: chỉ còn loại khóa, không còn giá trị khóa hộ) | — | — |
| `STATE:A->B` | theo tác nhân của chuyển | `backend/src/cuunan/domain/state_machine.py:74-97` | `reason` (đã che), `role` | bắt buộc khi B là `ASSIGNED` hoặc `REJECTED` | — |
| `TRIAGE` | system `triage` | `center.py:343-359` | `category`, `urgency`, `credibility`, `credibility_parts`, `rule_hits`, `abstained`, `decided_by` | — | — |
| `OUTBOX` | system `truyen-thong` | `center.py:399-406` | `template_id`, `has_contact` (có/không, không ghi số) | — | — |
| `PRIORITY_OVERRIDE` | human | `center.py:504-516` | `from`, `to`, `reason` (đã che), `role` | bắt buộc | băm của `TriageDecision` bị ghi đè |
| `CALLBACK` | human | `center.py:536-543` | `result`, `note` (đã che) | — | — |
| `SET_LOCATION` | human | `center.py:587-594` | `from`, `to`, `commune_code`, `loc_hash` (D7). Trước thay đổi là `lat`, `lon`, `from` | — | — |
| `PLAN:DE_XUAT` | system `dieu-dong` | `center.py:626-640` | `plan_id`, `requested_by`, `solver`, `solver_version`, `assignments`, `unassigned`, `matrix` | — | băm kế hoạch (D4) |
| `PLAN:DA_DUYET`, `PLAN:TU_CHOI` | human | `center.py:716-722` | `plan_id`, `approved`, `note` (đã che) | bắt buộc | cùng giá trị với `PLAN:DE_XUAT` |
| `POLICY:CHAN`, `POLICY:HOI_NGUOI` | system `policy-guardian` | `backend/src/cuunan/policy/engine.py:68-80` | `policy_version`, `requested`, `by`, `rules` | — | — |
| `ALERT:P1_QUA_HAN` | system `giam-sat-thoi-gian` | `center.py:766-773` | `minutes` | — | — |
| `EXPORT` (mới, GĐ1) | human | `backend/src/cuunan/api/main.py` (T035) | `audience` (`noi_bo`/`ben_ngoai`), `entries`, `head`, `to_seq` | bắt buộc | băm `{from_seq, to_seq, head}` |
| `ALERT:P1_CHO_DUYET` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_waiting_review` | `plan_id`, `reserved_team_id` | — | — |
| `ALERT:P1_KHONG_DU_DOI` (có, PR #46) | system `dieu-dong` | `center.py`, hàm `_alert_p1_no_team` | `plan_id`, `state` (trạng thái sự vụ, không đổi) | — | — |
| `REPORT:XUAT_CAP` (có, PR #46) | human, qua POL-006 | `center.py`, hàm `export_cap` | `audience` (`cap_tren`), `format`, `identifier`, `status`, `role`, `policy` (mã luật đã xét), `incident_ids`, `sha256` của tệp đã phát hành | — (T004 quyết có đưa vào tập D5 không) | — |
| `REPLAY:BAT_DAU`, `REPLAY:DUNG` (có, PR #46) | người bấm; thiếu danh tính thì mã `khong-ro-danh-tinh` (bắt đầu) hoặc system `supervisor` (dừng) | `replay/runner.py`, hàm `_record` | `scenario_id`, `speed`, `sent`, `total`, `role` | — | — |
| `DEMO_RESET` (có, PR #46) | human, qua POL-011 | `center.py`, hàm `reset_demo` | `incidents`, `messages`, `plans`, `outbox` (số đếm), `role`, `policy`, `boot_id`, `next_boot_id`, `archive` (tên tệp lưu trữ) | — | — |
| `DEMO_RESET:THAT_BAI` (có, PR #46) | human | `center.py`, hàm `reset_demo` | `role`, `boot_id`, `error` (chỉ tên lớp lỗi, không có thông điệp) | — | — |
| `LEDGER:CHUOI_MOI` (có, PR #46) | system `nhat-ky` | `ledger.py`, hàm `rotate` | `reason` (`DEMO_RESET`), `by` (dạng `loại:mã:vai`), `boot_id`, `previous_head`, `previous_entries`, `archive` | — | — |

Chuyển sang `ESCALATED` là một bản ghi `STATE:…->ESCALATED` do `transition()` ghi, không phải hành động riêng.
Từ PR #46 (D2), hệ thống không tự chuyển sự vụ sang `ESCALATED`: P1 không có đội rảnh sinh một bản ghi
`ALERT:P1_KHONG_DU_DOI` và giữ nguyên trạng thái; chỉ người chỉ huy chuyển sang `ESCALATED` (I4 của F01). Ở commit
`f79e2cc`, bản ghi này còn do hệ thống sinh ở `center.py:614-622`.

Cột "Nơi ghi" của các dòng PR #46 nêu tên hàm thay cho số dòng, vì nhánh spec tách từ `f79e2cc` và chưa có các
hàm đó.

### 3.1 Xoay chuỗi khi làm mới dữ liệu demo (có, PR #46)

Lệnh "Làm mới dữ liệu demo" (`POST /api/demo/reset`, luật POL-011) không sửa và không xóa bản ghi nào:

1. Tệp của chuỗi đang dùng được chuyển nguyên vẹn sang `<state_dir>/ledger-archive/ledger-<giờ UTC>-<boot_id
   cũ>.jsonl`; nhật ký chỉ nằm trong bộ nhớ thì toàn chuỗi được ghi ra tệp đó. Sau đó `DEMO_RESET` được ghi làm
   bản ghi cuối của chuỗi cũ, chỉ vào tệp lưu trữ.
2. Chuỗi mới mở bằng `LEDGER:CHUOI_MOI` ở `seq` 0, `prev_hash` là GENESIS. Nội dung ghi `previous_head` (băm của
   bản ghi `DEMO_RESET`), `previous_entries` (số bản ghi của chuỗi cũ, kể cả `DEMO_RESET`) và `archive`.
3. Tệp lưu trữ đã có thì không bao giờ bị ghi đè. Không chuyển được tệp (ví dụ tệp đang bị chương trình khác mở
   trên Windows) thì không có gì bị xóa: chuỗi đang dùng ghi thêm `DEMO_RESET:THAT_BAI`, API trả 409 kèm thông báo
   tiếng Việt.

Kiểm hai chuỗi nối nhau: mỗi tệp tự hợp lệ theo `contracts/ledger-canonical-form.md` mục 3; `previous_head` của
bản ghi 0 ở chuỗi mới bằng `hash` của bản ghi cuối trong tệp lưu trữ; `previous_entries` bằng số bản ghi của tệp
đó.

Thời điểm: `LEDGER:CHUOI_MOI` mang giờ máy thật, vì sau khi làm mới, đồng hồ thôi theo giờ kịch bản. FR-011 chỉ
đòi thời điểm không lùi trong một lần chạy, nên điều này không trái FR-011.

Kiểm thử trên `feat/khung-du-an` (756a361), ghi bằng tên tệp vì nhánh spec chưa có các tệp này:
`test_ledger.py::test_rotate_moves_the_persisted_chain_intact_and_links_the_new_one`,
`test_ledger.py::test_rotate_never_overwrites_an_existing_archive`,
`test_ledger.py::test_a_rotation_that_cannot_move_the_file_writes_nothing`,
`test_demo_reset.py::test_reset_archives_the_chain_and_both_chains_verify`,
`test_demo_reset.py::test_a_reset_that_cannot_archive_the_ledger_changes_nothing`,
`test_demo_reset.py::test_reset_timestamp_of_the_new_chain_is_the_real_clock`.

## 4. Kho SQLite một tệp (mới, T016)

Tệp `<CUUNAN_STATE_DIR>/ledger.sqlite3`; `PRAGMA journal_mode=WAL`; `PRAGMA synchronous=NORMAL` (hoặc `FULL`
theo `CUUNAN_LEDGER_SYNC`).

```sql
CREATE TABLE IF NOT EXISTS decision_log (
    seq             INTEGER PRIMARY KEY,          -- 0, 1, 2…
    at              TEXT    NOT NULL,             -- ISO 8601
    incident_id     TEXT,
    action          TEXT    NOT NULL,
    idempotency_key TEXT    UNIQUE,               -- GĐ1
    prev_hash       TEXT    NOT NULL,
    hash            TEXT    NOT NULL UNIQUE,
    entry_json      TEXT    NOT NULL              -- entry.model_dump_json(), nguồn để verify()
) STRICT;

CREATE INDEX IF NOT EXISTS decision_log_incident ON decision_log (incident_id, seq);

CREATE TRIGGER IF NOT EXISTS decision_log_no_update
BEFORE UPDATE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được sửa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_no_delete
BEFORE DELETE ON decision_log
BEGIN SELECT RAISE(ABORT, 'decision_log là chỉ ghi thêm: không được xóa'); END;

CREATE TRIGGER IF NOT EXISTS decision_log_chain
BEFORE INSERT ON decision_log
WHEN NEW.seq IS NOT (SELECT COALESCE(MAX(seq) + 1, 0) FROM decision_log)
  OR NEW.prev_hash IS NOT COALESCE(
       (SELECT hash FROM decision_log ORDER BY seq DESC LIMIT 1),
       '0000000000000000000000000000000000000000000000000000000000000000')
BEGIN SELECT RAISE(ABORT, 'decision_log: bản ghi không nối đúng đầu chuỗi'); END;
```

Ghi chú:

- `verify()` đọc `entry_json` theo `seq`, dựng lại `DecisionLogEntry` và tính lại băm. Các cột tách riêng chỉ để
  truy vấn. Nếu cột và `entry_json` lệch nhau, đó cũng là dấu hiệu can thiệp, và `verify()` báo lỗi
  `column_mismatch`.
- SQLite không có quyền theo vai trò. Ai giữ tệp vẫn `DROP TRIGGER` được. Đây là giới hạn đã ghi ở mục Giả
  định của spec, và được bù bằng neo đầu chuỗi (GĐ1).
- `DecisionLedger` giữ bản sao trong bộ nhớ để đọc nhanh. Mọi lần ghi đi qua kho trước, rồi mới thêm vào bộ
  nhớ.

## 5. Bảng `audit_log` của kho thí điểm (GĐ1, T042)

Thay đổi so với `infra/db/schema.sql:319-391`:

| Thay đổi | Lý do |
|---|---|
| Thêm cột `approver_id text`, `inputs_hash text`, `idempotency_key text UNIQUE` | Khớp hợp đồng mục 1 |
| Trigger nối chuỗi dùng `pg_advisory_xact_lock(hashtext('cuunan.audit_log'))` thay cho `SELECT … FOR UPDATE` | `cuunan_app` không có quyền UPDATE (:391) |
| Hàm trigger `SECURITY DEFINER`, `SET search_path = pg_catalog, public`, tên bảng đủ schema | Chạy được dưới quyền tối thiểu mà không bị chiếm `search_path` |
| Thêm vai trò `cuunan_app_login LOGIN IN ROLE cuunan_app`; compose và CI đăng nhập bằng vai trò này | Vai trò hiện có là `NOLOGIN` (:383-385), nên ứng dụng đang chạy bằng chủ sở hữu |

## 6. Cấu trúc kết quả

**Kết quả kiểm chứng** (T015). Lỗi toàn vẹn mang cùng thông tin:

```json
{ "valid": false, "entries": 412, "head": "<hash của bản ghi cuối đọc được>",
  "broken_seq": 50, "reason": "hash_mismatch" }
```

`reason` nhận một trong các giá trị sau:

- `seq_gap`: `seq` khác vị trí;
- `prev_mismatch`: `prev_hash` khác `hash` của bản ghi trước;
- `hash_mismatch`: băm tính lại khác `hash`;
- `column_mismatch`: chỉ có ở SQLite;
- `parse_error`: dòng không đọc được.

Khi hợp lệ, kết quả có dạng `{ "valid": true, "entries": N, "head": "<hash>" }`. Đây là dạng `/api/ledger/verify`
đang trả, nên trường cũ vẫn giữ.

**Tóm tắt xuất** (GĐ1, T035). Đây là dòng đầu của tệp xuất:

```json
{ "kind": "summary", "entries": 5231, "head": "<hash>", "to_seq": 5230,
  "exported_at": "2026-12-20T09:00:00Z", "canonical_version": "1",
  "audience": "noi_bo", "approver_id": "cb-chihuy-01" }
```

**Neo đầu chuỗi** (GĐ1, T039): `{ "seq": N, "hash": "<hash của bản ghi N>" }`. Báo cáo nhanh in neo ở dạng
`Neo nhật ký: #N · <12 ký tự đầu của hash>…`. Hàm `check_anchor(ledger, anchor)` trả `ok`, `missing` (chuỗi
ngắn hơn N+1) hoặc `mismatch`.

**Vi phạm kiểm toán** (GĐ1, T038):

```json
{ "code": "AG4", "seq": 318, "incident_id": "inc_…",
  "message_vi": "Mức P1 bị hạ xuống P2 bởi hệ thống, không có bản ghi đổi mức của người" }
```

## 7. Ví dụ bản ghi tổng hợp

Ví dụ dưới đây là dữ liệu tổng hợp. Phần băm được rút gọn bằng dấu ba chấm, vì vậy khối này không phải đầu vào
để kiểm chứng.

```json
{"seq":57,"at":"2025-11-19T02:14:00Z","actor_kind":"human","actor_id":"cb-chihuy-01",
 "action":"PLAN:DA_DUYET","incident_id":null,
 "payload":{"plan_id":"plan_…","approved":true,"note":"goi lai [SĐT] truoc khi xuat phat"},
 "ruleset_version":"…","model_version":null,"approver_id":"cb-chihuy-01",
 "inputs_hash":"3f…","prev_hash":"9a…","hash":"c1…"}
```
