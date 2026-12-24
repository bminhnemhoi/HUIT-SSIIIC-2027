# ADR-0008: Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Cập nhật:** 2026-12-11 — mục Quyết định, Hệ quả và Xác nhận tuân thủ ghi đúng mã sau PR #27, #46, #61 và
  spec F02; không đổi phương án đã chọn (F02 T047)
- **Cập nhật:** 2026-12-22 — ba mục trên ghi đúng mã sau PR #66 (F02 GĐ1) và đợt gộp #137; không đổi phương án đã
  chọn (F02 T047; Claude soạn, Minh chưa rà)
- **Người quyết định:** Trưởng nhóm; Backend/điều phối
- **Liên quan:** hiến pháp nguyên tắc I, VI, VIII; ADR-0005; đề án mục 4.3, 4.6 (I7), 5.2 (L5), 7.3; báo cáo mục 5.6;
  spec F02 `specs/002-decision-ledger/` (PR #18)

## Bối cảnh và vấn đề

Nguyên tắc "AI đề xuất – con người quyết định – hệ thống chứng minh" đòi hỏi ghi lại được: ai quyết điều gì,
lúc nào, dựa trên đầu vào nào, với phiên bản mô hình và bộ luật nào, ai phê duyệt. Bản ghi phải phát hiện được
mọi lần sửa hay xóa về sau, kể cả do người có quyền quản trị. Câu hỏi: cấu trúc nhật ký nào đủ mạnh mà vẫn đơn
giản cho GĐ0?

## Yếu tố quyết định

- Phát hiện được sửa, chèn, xóa bản ghi.
- Không phụ thuộc khóa bí mật dễ lộ hay khóa mặc định.
- Không chứa dữ liệu cá nhân thô.
- Đơn giản, chạy cục bộ, kiểm chứng được bằng một hàm.
- Mở rộng được sang ký số và nhiều nút ở thí điểm.

## Các phương án đã xem xét

1. **Bảng log thường**, sửa được.
2. **Chữ ký HMAC từng bản ghi** bằng một khóa bí mật của máy chủ.
3. **Chuỗi băm SHA-256 chỉ ghi thêm**: mỗi bản ghi chứa băm của bản ghi trước; kho chặn UPDATE và DELETE;
   định kỳ neo đầu chuỗi ra ngoài.
4. **Blockchain hoặc sổ cái phân tán**.

## Quyết định

Chọn **phương án 3**, hiện thực trong `cuunan.ledger`. Hợp đồng bản ghi, danh mục hành động và dạng chuẩn hóa chi
tiết nằm ở spec F02 (`specs/002-decision-ledger/`: `data-model.md` mục 1 đến 3.2, `research.md` D1 đến D14,
`contracts/ledger-canonical-form.md`). Mọi gạch đầu dòng dưới đây là mã trên `feat/khung-du-an` ngày 22/12/2026, trừ
dòng ghi GĐ2+.

- **Bản ghi.** Mỗi `DecisionLogEntry` có `seq` liên tục từ 0, `at`, `actor_kind` (`human`, `system` hoặc `model`),
  `actor_id` (mã cán bộ hoặc mã thành phần, không phải họ tên), `action`, `incident_id` (không ràng buộc khóa
  ngoại), `payload`, `ruleset_version`, `model_version`, `approver_id`, `inputs_hash`, `idempotency_key`,
  `prev_hash`, `hash`. Chuyển trạng thái ghi thành hành động `STATE:<trước>-><sau>`.
- **Người duyệt và đầu vào (D4, D5).** Validator của bản ghi buộc `approver_id` có và trùng `actor_id` khi người
  quyết `PLAN:DA_DUYET`, `PLAN:TU_CHOI`, `PRIORITY_OVERRIDE`, `EXPORT`, `STATE:*->ASSIGNED`, `STATE:*->REJECTED`.
  `inputs_hash` là SHA-256 của dạng chuẩn hóa của đầu vào quyết định; bản ghi đề xuất và bản ghi duyệt của cùng
  một kế hoạch có cùng giá trị; bản ghi đổi mức mang băm của quyết định mức bị ghi đè. Tác nhân `model` thì
  `model_version` không được rỗng.
- **Băm (D1, D2).** `hash = SHA-256(JSON chuẩn hóa của bản ghi bỏ trường hash)`. `prev_hash` nằm trong phần được
  băm. JSON chuẩn hóa: khóa sắp theo thứ tự ở mọi mức, UTF-8, không khoảng trắng thừa. Bản ghi đầu dùng
  `prev_hash` là 64 chữ số 0. Các trường thêm sau (`approver_id`, `inputs_hash`, `idempotency_key`) để trống thì
  không đưa vào phần được băm, nên chuỗi ghi trước khi có chúng vẫn kiểm được; các trường cũ có giá trị `null` vẫn
  nằm trong phần được băm. Mọi thay đổi làm khác băm của bản ghi đã có cần một ADR mới.
- **Kiểm chứng.** `verify()` tính lại toàn chuỗi, đọc lại kho, và ném lỗi mang số thứ tự đứt đầu tiên cùng loại lỗi
  (`hash_mismatch`, `seq_gap`, …). Mở kho là kiểm cả chuỗi trước khi nhận ghi; chuỗi đứt thì từ chối khởi động.
  `GET /api/ledger/verify` trả cùng kết quả, `/health` mang cờ `ledger_valid` cho thanh trạng thái của bàn trực.
- **I7.** Mọi chuyển trạng thái qua `transition()` ghi **đúng một** bản ghi; chuyển bị từ chối không ghi gì.
- **Kho một máy (D3).** Khi `CUUNAN_PERSIST_LEDGER=true` (bật sẵn trong `backend/env.example` và tệp compose), nhật
  ký nằm trong SQLite `<state_dir>/ledger.sqlite3` (`ledger/store.py`, WAL, `CUUNAN_LEDGER_SYNC` chọn `NORMAL` hay
  `FULL`). Bảng `decision_log` giữ `entry_json` đúng như đã băm; trigger chặn UPDATE, DELETE và bản ghi nối sai đầu
  chuỗi. Tệp `ledger.jsonl` cũ được nhập một lần rồi đổi tên thành `ledger.jsonl.da-nhap`. Khi tắt, nhật ký chỉ
  nằm trong bộ nhớ của tiến trình. Người có toàn quyền trên máy vẫn gỡ được trigger, nên giá trị chứng minh dựa
  vào phép kiểm chứng và neo.
- **Kho thí điểm (D11).** Bảng `audit_log` trong `infra/db/schema.sql`, ghi qua `store/ledger_pg.py` (nhóm phụ thuộc
  `pilot`). Trigger chặn sửa, xóa, làm rỗng; trigger nối chuỗi dùng khóa tư vấn theo giao dịch, `SECURITY DEFINER`
  với `search_path` cố định. Ứng dụng đăng nhập bằng `cuunan_app_login`, chỉ được đọc và thêm. Nhiều tiến trình ghi
  cùng lúc không làm chuỗi phân nhánh: bản ghi đến sau bị từ chối rồi ghi lại nối đầu chuỗi mới. Xoay chuỗi bị từ
  chối trên kho này.
- **Khóa chống lặp (D12).** `append(…, idempotency_key=…)`: khóa đã có trong chuỗi thì trả về bản ghi cũ, không ghi
  mới; cột `idempotency_key` là `UNIQUE` ở cả hai kho. Nút áp dụng quyết định chạy lại sau điểm khôi phục không sinh
  bản ghi trùng.
- **Đồng hồ (D8, phương án b của F02 T029).** Mọi nơi ghi trong `CommandCenter` truyền `at` lấy từ đồng hồ chung của
  trung tâm, là giờ kịch bản khi phát lại; cổng chính sách nhận cùng đồng hồ đó. `DecisionLedger` không có đồng hồ
  riêng. Sau lệnh làm mới dữ liệu demo, đồng hồ trở về giờ máy. Lệnh bắt đầu phát lại bị từ chối (409) khi chuỗi
  đang dùng đã có bản ghi muộn hơn giờ gốc của kịch bản. Dòng sổ sách (`LEDGER:*`, `DEMO_RESET*`, `REPLAY:*`, và các
  dòng lúc khởi động `STORE:*`, `MODE:*`, `RISK_SNAPSHOT_*`) không được tính, nên chuỗi vẫn có chỗ lùi giờ:
  `LEDGER:CHUOI_MOI` mở chuỗi mới bằng giờ máy, các bản ghi phát lại sau đó mang giờ kịch bản cũ hơn.
- **Làm mới dữ liệu demo (PR #46).** Lệnh làm mới (POL-011) không sửa hay xóa bản ghi nào. Chuỗi cũ được cất nguyên
  vẹn vào `<state_dir>/ledger-archive/` (cả `.sqlite3` và bản `.jsonl`), bản ghi `DEMO_RESET` khép chuỗi đó, và chuỗi
  mới mở bằng `LEDGER:CHUOI_MOI` ghi băm cuối, số bản ghi và tên tệp của chuỗi cũ. Tệp lưu trữ đã có thì không bao
  giờ bị ghi đè. Không cất được thì không có gì bị xóa, và chuỗi đang dùng ghi `DEMO_RESET:THAT_BAI`.
- **Dữ liệu cá nhân (D6, D7).** Nhật ký không ghi dữ liệu cá nhân thô: đầu vào chỉ có băm (`inputs_hash`), người báo
  chỉ có `contact_ref`. Chữ tự do (`reason`, `note`, `resolution_note`) được che số điện thoại (di động, máy bàn),
  tọa độ thô (cặp thập phân, trong đường dẫn bản đồ, độ-phút-giây → `[TỌA ĐỘ]`) và tên người sau danh xưng TRƯỚC khi
  băm (`ledger/redact.py`), nên chuỗi vẫn hợp lệ. Lỗi LLM chỉ ghi loại lỗi. `SET_LOCATION` không ghi tọa độ ghim:
  chỉ mức phân giải cũ và mới, mã xã và `loc_hash` (băm có muối `CUUNAN_LEDGER_SALT`, trống thì muối ngẫu nhiên của
  phiên). Lý do gộp (`MERGE`) và gắn cờ (`DEDUP_FLAG`) chỉ ghi loại lý do (`cung_thon`, `gan_nhau`), không ghi
  thôn, mốc, tuổi hay số người; câu đầy đủ ở kho sự vụ, nơi xóa được (F02 T049, issue #203 phương án A).
- **Xuất và kiểm chứng độc lập (D9, D10).** `GET /api/ledger/export` trả toàn chuỗi từ số thứ tự 0 theo luồng, dòng
  đầu là tóm tắt (số bản ghi, đầu chuỗi, thời điểm xuất, phiên bản dạng chuẩn hóa). Lần xuất đi qua cổng chính sách
  (POL-006): ra ngoài hệ thống cần `chi_huy`, bản nội bộ cần `chi_huy` hoặc `quan_tri`; lần chặn có bản ghi chặn, lần
  xuất có bản ghi `EXPORT` mang `approver_id` (không nằm trong tệp vừa xuất). `tools/verify_ledger.py` chỉ dùng thư
  viện chuẩn, không import `cuunan`, in `hợp lệ · N bản ghi · đầu chuỗi …` hoặc `chuỗi đứt tại seq K`.
- **Neo.** Báo cáo nhanh in cặp (số thứ tự, băm) của đầu chuỗi lúc lập báo cáo; `GET /api/ledger/anchor` và
  `tools/verify_ledger.py --anchor SEQ:HASH` đối chiếu neo với nhật ký hiện tại và báo "nhật ký không khớp neo" khi
  chuỗi bị cắt đuôi hay viết lại toàn bộ. Màn Báo cáo hiện băm đầu chuỗi khi bấm Kiểm tra chuỗi băm.
- **Kiểm toán bất biến (D13).** `ledger/audit.py` đọc nhật ký theo thứ tự và báo vi phạm AG4/I3 (hạ P1 không phải
  do người kèm lý do), I1 (`ASSIGNED` thiếu người chỉ huy duyệt), I6 (`REJECTED` không do người), kèm số thứ tự;
  `cuunan-replay --json` in `ledger_violations`.
- **Danh mục và chuỗi riêng (D14, GĐ2+).** Loại bản ghi của tính năng khác được nhận vào danh mục theo sổ tiền tố
  (`data-model.md` mục 3.2, 3.4); kiểm thử hợp đồng giữ sổ khớp với mã. Hai trường `release_id`, `locale_pack` và
  chuỗi riêng của nút biên (F34), phòng diễn tập (F35), sổ lời gọi liên thông (F36), neo vào chuỗi chính bằng cặp
  (số thứ tự, băm), là GĐ2+. Ký số đầu chuỗi định kỳ và bản sao chỉ-ghi-một-lần cũng là GĐ2+.

## Hệ quả

**Tích cực**

- Phát hiện được sửa, chèn hay xóa ở giữa chuỗi mà không cần khóa bí mật; người ngoài kiểm lại được bằng một công cụ
  chỉ dùng thư viện chuẩn.
- Dùng làm bằng chứng cho giải trình, kiểm toán, phát lại và tạo nhãn đánh giá.
- Đơn giản; kiểm thử dễ. Ghi một bản ghi mất khoảng 0,1 ms (SQLite `NORMAL`) và 0,9 ms (`FULL`) trung vị trên
  laptop dev [Đã đo: 22/12/2026, quickstart F02 mục 6]; laptop demo chưa đo.

**Tiêu cực và rủi ro**

- Chuỗi băm không ngăn được việc cắt bỏ đuôi chuỗi hay viết lại toàn bộ chuỗi; chỉ phát hiện được nhờ neo đã in
  hoặc đã gửi ra ngoài. Ký số đầu chuỗi là GĐ2+.
- Trigger của kho một máy chặn sửa qua ứng dụng, nhưng người có toàn quyền trên máy vẫn gỡ được; khi đó phép kiểm
  chứng lúc mở kho phát hiện và từ chối khởi động. Khi tắt lưu bền, tắt tiến trình là mất nhật ký.
- Mỗi lần làm mới dữ liệu demo sinh một tệp lưu trữ; phải giữ các tệp này cùng chuỗi đang dùng thì mới kiểm được
  hai chuỗi nối nhau.
- Mọi lần ghi xếp hàng qua một khóa (khóa tiến trình ở kho một máy, khóa tư vấn ở kho thí điểm): đủ cho một xã, cần
  phân vùng theo xã ở quy mô tỉnh.
- Đồng bộ nhiều nút cần thiết kế hợp nhất riêng (F34).
- Nhật ký lớn dần; chính sách lưu giữ phải tách dữ liệu cá nhân (đã không có trong nhật ký) khỏi nghĩa vụ giữ
  nhật ký hệ thống ít nhất 12 tháng.

## Xác nhận tuân thủ

Tên kiểm thử theo mã trên `feat/khung-du-an` ngày 22/12/2026. Bảng đối chiếu đầy đủ theo tiêu chí chấp nhận nằm ở
mục Hiện trạng của `specs/002-decision-ledger/spec.md`.

- Sửa, xóa, chèn một bản ghi thì phép kiểm chứng chỉ đúng số thứ tự đứt
  (`backend/tests/test_ledger.py::test_verify_pinpoints_tampered_seq_50`, `test_verify_pinpoints_deleted_seq_50`,
  `test_verify_detects_inserted_entry`; trên kho: `backend/tests/test_ledger_store.py::test_store_verify_pinpoints_a_privileged_edit_at_seq_50`).
- UPDATE và DELETE bị từ chối: kho một máy (`backend/tests/test_ledger_store.py::test_store_rejects_update`,
  `test_store_rejects_delete`); kho thí điểm, chạy trên CSDL thật ở job CI `pilot-db`
  (`backend/tests/test_pilot_audit_log.py::test_app_role_cannot_update_or_delete`); hai tiến trình ghi không làm
  chuỗi phân nhánh (`backend/tests/test_pilot_audit_log.py::test_concurrent_writers_do_not_fork`).
- Số bản ghi bằng số chuyển trạng thái thành công; chuyển bị từ chối không sinh bản ghi
  (`backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`).
- Người duyệt và đầu vào (`backend/tests/test_ledger_decisions.py::test_dispatch_approval_entry_has_approver_and_inputs_hash`,
  `test_p1_override_entry_has_approver`, `test_p1_downgrade_without_reason_is_blocked_and_logged`); chạy lại nút
  áp dụng không ghi trùng (`backend/tests/test_ledger_decisions.py::test_replayed_apply_node_does_not_duplicate_entry`).
- Không bản ghi nào khớp mẫu số điện thoại
  (`backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`); chữ tự do được che trước khi băm
  (`backend/tests/test_ledger_redaction.py::test_free_text_is_redacted_before_ledger`); bản ghi ghim vị trí không có
  tọa độ (`backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates`).
- Làm mới dữ liệu demo cất chuỗi cũ, cả hai chuỗi đều hợp lệ và không ghi đè tệp lưu trữ
  (`backend/tests/test_demo_reset.py::test_reset_archives_the_chain_and_both_chains_verify`,
  `backend/tests/test_ledger.py::test_rotate_never_overwrites_an_existing_archive`).
- Đồng hồ: bản ghi của cổng chính sách dùng đồng hồ của cổng
  (`backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock`); mọi bản ghi của một lần phát
  lại S1 nằm trong khung giờ kịch bản và không đi lùi
  (`backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window`); phát lại bị từ chối khi
  đồng hồ sẽ lùi (`backend/tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock`).
- Xuất, kiểm chứng độc lập, neo, kiểm toán: `backend/tests/test_api.py::test_ledger_export_full_chain`,
  `test_ledger_export_requires_role`; `backend/tests/test_verify_ledger_tool.py::test_tool_pinpoints_seq_120`;
  `backend/tests/test_sitrep_anchor.py::test_anchor_detects_full_rewrite`;
  `backend/tests/test_ledger_audit.py::test_audit_flags_system_p1_downgrade`,
  `test_s1_replay_has_no_invariant_violation`.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Log thường | Đơn giản nhất | Sửa được mà không ai biết; không đạt mục tiêu "chứng minh" |
| 2. HMAC | Phát hiện sửa nếu khóa an toàn | Lộ khóa hoặc dùng khóa mặc định là mất toàn bộ giá trị; người giữ khóa vẫn giả được |
| 3. Chuỗi băm | Không cần khóa; phát hiện sửa, chèn, xóa ở giữa | Cần neo đầu chuỗi để chống viết lại toàn bộ |
| 4. Blockchain | Phân tán, khó giả | Phức tạp, tốn kém, không cần cho một đơn vị vận hành |

## Bằng chứng và tham khảo

- Đề án mục 4.6, bất biến I7; mục 5.2, tầng L5; mục 7.3, RPO bằng 0 cho nhật ký.
- Báo cáo mục 5.6: `AUDIT_LOG` dạng chuỗi băm ghi đầu vào, phiên bản mô hình và bộ luật, kết quả solver, người
  duyệt; khác với chữ ký HMAC dùng khóa mặc định.
- Báo cáo mục 6.2: nghĩa vụ ghi log với AI rủi ro cao; QA phủ 100% cuộc gọi ở Baltimore [NCC] —
  [prepared911.com](https://prepared911.com/case-studies/baltimore-911-call-processing-assistive-ai).
- [Điều 14 Đạo luật AI EU](https://artificialintelligenceact.eu/article/14/).
- Nghị định 53/2022 về lưu nhật ký hệ thống tối thiểu 12 tháng [S] —
  [vbpl.vn](https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc).
