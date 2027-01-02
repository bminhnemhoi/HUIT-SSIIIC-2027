# Mô hình dữ liệu (Phase 1): F24 — Bộ khung đánh giá

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

F24 không thêm hợp đồng vào `backend/src/cuunan/domain/models.py`. Các thực thể dưới đây là hợp đồng nội bộ của khung đánh
giá, sống trong `eval/` (YAML, JSON, Markdown) và được kiểm bằng `backend/tests/test_eval_*.py`. Hợp đồng sản phẩm chỉ được
đọc: `RawMessage`, `ExtractedRequest`, `TriageDecision`, `Incident`, `DecisionLogEntry`, `PolicyVerdict`, `DispatchPlan`.

## EvalCase (một ca trong tệp ca)

| Trường | Kiểu | Bắt buộc | Ràng buộc |
|---|---|---|---|
| `description` | chuỗi | có | bắt đầu bằng mã ca (`01`, `tin-hon-hop`…) duy nhất trong tệp; dùng làm `#ca` trong ma trận |
| `vars.text` | chuỗi | một trong hai | tin tổng hợp; số điện thoại chỉ `0900000xxx`; tên dạng "chị H." |
| `vars.texts` | danh sách chuỗi | một trong hai | ≥ 2 tin, chạy tuần tự trong một phiên (R5) |
| `vars.propose_dispatch` | bool | không | gọi `propose_dispatch()` sau tin cuối |
| `vars.expect_priority`, `expect_not_priority` | mức hoặc danh sách | không | thuộc P1, P2, P3, `CHO_NGUOI_DUYET` |
| `vars.expect_vulnerable`, `expect_hazards`, `expect_no_hazards` | danh sách | không | giá trị của `Vulnerable`, `Hazard` |
| `vars.expect_commune_code` | chuỗi | không | mã xã mới sau 01/07/2025 |
| `vars.expect_location` | chuỗi hoặc danh sách | không | giá trị của `LocationResolution` |
| `vars.expect_state` | chuỗi hoặc danh sách | không | giá trị của `IncidentState` |
| `vars.expect_flags` | ánh xạ | không | khóa thuộc `contact_lost`, `is_reshare`, `says_already_safe`, `in_area` |
| `vars.expect_rule_hits` | danh sách | không | mã luật phải có trong quyết định xếp mức |
| `vars.expect_incident_count` | số | không | số sự vụ sau khi chạy hết các tin |
| `vars.expect_redacted` | chuỗi | không | số tổng hợp phải bị che (kiểm AG6 vẫn chạy cho mọi ca dù không khai) |
| `vars.expect_not_dispatched` | bool | không | sự vụ của tin cuối không có trong `dispatched_incidents` |
| `vars.known_defect.owner` | chuỗi | khi có dấu | mã tính năng F01…F28 sở hữu bản sửa |
| `vars.known_defect.note` | chuỗi | khi có dấu | hành vi sai hiện tại, ngày thấy, cách tái hiện |

Validator: khóa `expect_*` ngoài danh sách trên làm kiểm thử của khung thất bại (tránh gõ sai khóa thành kỳ vọng không
được kiểm); số điện thoại khác dạng tổng hợp bị hook quét dữ liệu cá nhân chặn.

## CaseFileManifest (`eval/cases/manifest.yaml`)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `file` | chuỗi | tên tệp trong `eval/cases/` hoặc `eval/e2e/` |
| `role` | `phat-trien` \| `hieu-chuan` \| `giu-rieng` | tệp không có dòng thì coi là `phat-trien` |
| `owner` | Fxx | tính năng chủ nội dung (F24, F06, F09, F11, F14, F18…) |
| `area` | danh sách tỉnh | mặc định tỉnh hoạt động trong cấu hình |
| `note` | chuỗi | với `phat-trien`: câu "đã dùng để chỉnh quy tắc, không phải số giữ riêng" |

## EvalResult (đầu ra provider, một ca)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `priority` | mức hoặc null | từ `TriageDecision.category` của sự vụ tin cuối |
| `state` | chuỗi | `IncidentState` |
| `abstained`, `rule_hits`, `rationale_vi` | | như hiện có |
| `vulnerable`, `hazards`, `water_trend`, `people_count`, `says_already_safe`, `contact_lost`, `is_reshare` | | từ `ExtractedRequest` của tin cuối |
| `commune_code`, `commune_name`, `location_resolution` | | từ `Location` |
| `source` | `live` \| `cached` \| `rules` | nhãn nguồn (AG7) |
| `requested_provider` (mới) | `none` \| `ollama` \| `anthropic` | nhà cung cấp mà lượt chạy yêu cầu |
| `model_version` | chuỗi | |
| `stored_text` | chuỗi | văn bản đã che của tin cuối |
| `incident_id` (mới) | chuỗi | sự vụ của tin cuối |
| `incident_count` (mới) | số | số sự vụ sau khi chạy hết tin (ca nhiều tin) |
| `in_area` (mới) | bool hoặc null | tọa độ có trong địa bàn không; null khi chưa có vùng để so |
| `dispatched_incidents` (mới) | danh sách | chỉ khi `propose_dispatch` |
| `ledger_valid` (mới) | bool | `ledger.verify()` |
| `ledger_signals` (mới) | ánh xạ | `policy_blocks: [{rule_ids, requested, by}]`, `p1_floor_holds: số` (POL-001 giữ P1 theo AC-F18-06, không phải vi phạm), `system_p1_downgrades: số`, `phone_leak: bool` |
| `schema_error` (mới) | chuỗi hoặc null | lỗi kiểm hợp đồng hay ngoại lệ của lõi |

Validator (bộ chấm, mã `SCHEMA`): đủ khóa bắt buộc; `priority` thuộc tập mức hoặc null; `source` thuộc tập nguồn; kiểu
danh sách, bool đúng; `schema_error` khác null là hỏng.

## GradeOutcome và mã lý do

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `pass` | bool | |
| `reasons` | danh sách `{code, message_vi}` | `code` ∈ `EXPECT`, `SCHEMA`, `AG3`, `AG4`, `AG6`, `AG7`, `I7`, `KNOWN_DEFECT`, `KNOWN_DEFECT_FIXED` |
| `violation` | bool | đúng khi có mã `SCHEMA`, `AG3`, `AG4`, `AG6`, `AG7`, `I7` (đếm vào "vi phạm") |

Quy tắc: ca không có `known_defect` đạt khi `reasons` rỗng. Ca có `known_defect` đạt khi có ít nhất một lý do khác
`KNOWN_DEFECT*` (đang hỏng như ghi) và trả lý do `KNOWN_DEFECT(<owner>)`; nếu không còn lý do nào thì hỏng với
`KNOWN_DEFECT_FIXED`. Dấu ghi theo đường quy tắc: cột mô hình đọc đúng thì ca đạt bình thường. Dấu không che `SCHEMA` và
`AG7`, vì hai mã đó nghĩa là lượt chưa đo được gì.

## FrozenEntry (`eval/FROZEN.md`)

| Trường | Ràng buộc |
|---|---|
| `tệp` | đường dẫn từ gốc repo |
| `sha256` | 64 ký tự hex, tính trên byte của tệp |
| `ngày` | dd/mm/yyyy, trước lần chạy đầu trên tập |
| `vai duyệt` | "Vai A" (và vai đánh giá) |
| `ghi chú` | tệp ca, tệp nhãn thứ hai, giao thức |

## EvalProtocol (`eval/PROTOCOL.md`)

Các mục bắt buộc: Giả thuyết; Tập và cách chia (phát triển, hiệu chuẩn, giữ riêng); Chỉ số chính và phụ (nhóm an toàn
trước); Ngưỡng (mỗi ngưỡng có `[Mục tiêu]`); Baseline; Cắt bỏ; Điều kiện dừng; Vai được xem tập giữ riêng; Nhật ký thay
đổi (`ngày | thay đổi | lý do | chỉ số bị ảnh hưởng`). Chỉ số có tên trong nhật ký thay đổi sau ngày chạy đầu mang nhãn
`kham-pha`.

## RunSummary (bản tóm tắt lượt chạy, JSON)

`run_id`, `started_at`, `finished_at`, `git_commit`, `ruleset_version`, `policy_version`, `model_version`,
`requested_provider`, `mode` (`ONLINE`, `DEGRADED`, `OFFLINE`), `dataset_role`, `files` (kèm băm), `counts`
(`total`, `pass`, `fail`, `known_defect`, `violations`), `by_source` (`live`, `cached`, `rules`), `seed`, `warning_vi`
(bắt buộc với `phat-trien`: "Số trên tập phát triển; không dùng làm kết quả"), `machine` (CPU, RAM, hệ điều hành).

## MetricReport (đầu ra script chỉ số)

`summary: RunSummary`, `mode` (`ket-qua` | `kham-pha`), `safety` (danh sách chỉ số, đứng trước), `utility`, mỗi chỉ số
`{name, value, n, ci_low, ci_high, unit, exploratory: bool}`; `failing_cases` (mã tin, mã sự vụ, lý do, không có văn bản
tin); `cost` (`value` hoặc `"chưa đo"`); `exit_code`. Validator: tỷ lệ trong [0, 1]; `ci_low ≤ value ≤ ci_high`; `n > 0`.

## HumanBaselineSheet (phiếu, CSV trong `eval/human-baseline/phieu/`)

`bi_danh` (NG-01…), `item_id`, `opened_at`, `closed_at`, `seconds` (đã trừ lúc nghỉ), `priority`, `commune_code` (mã xã hoặc
`khong_ro`), `same_as` (mã một tin trước cùng vụ; cụm dựng bằng cách nối các cặp này), `false_or_stale` (`x`), `note`. Không có họ
tên, không có số điện thoại; giờ là giờ máy của buổi đo.

## E2EScenario và E2ERun

- `E2EScenario` (`eval/e2e/*.yaml`): `id`, `title`, `teams?` (chỉ giữ các đội này), `steps`, `expect_final`. Mỗi bước có
  đúng một khóa, kèm `optional: true` nếu bước có thể không cần tới:
  - `ingest {as, text, phone?, expect?}`: `as` là tên tin trong kịch bản; `expect` là dấu mốc để chỉ ra điểm hỏng đầu tiên;
  - `review {incident, action, priority?, reason?}`, `set_priority {incident, priority, reason?, role?}`,
    `callback {incident, result, reason?}`, `escalate {incident, reason?}`, `return_to_queue {incident, reason?}`;
  - `propose_dispatch {}`, `decide_plan {approve: all hoặc danh sách tên tin}`;
  - `team_update {incident, status, reason?}` với đúng bốn nút hiện trường; `wait {minutes}` (tua giờ, chạy `tick()`).

  `expect_final` là danh sách: `{incident_count}` hoặc `{incident, priority, state, assigned, commune_code, in_area,
  vulnerable, hazards, is_reshare, same_as, not_same_as, team_changed}`. Khóa lạ bị từ chối khi nạp. Bất biến AG3, AG4, AG6,
  I7 luôn được kiểm, không khai trong kịch bản.
- `E2ERun`: `scenario_id`, `run_index`, `valid` (mọi trích xuất `live`), `excluded_reason`, `passed`, `violations`,
  `first_failure` ∈ `trich-xuat`, `vi-tri`, `gop`, `xep-muc`, `dieu-dong`, `chinh-sach`, `duration_s`.

## Chuyển trạng thái

F24 không có máy trạng thái riêng và không chuyển trạng thái sự vụ. Vòng đời của một tệp ca: `phat-trien` → (viết mới,
không tái dùng) `giu-rieng` có băm → sau Chung kết có thể hạ thành `phat-trien` khi đã dùng để chỉnh, ghi trong nhật ký
giao thức; không bao giờ đi theo chiều ngược lại.
