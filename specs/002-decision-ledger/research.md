# Nghiên cứu (Phase 0): F02 — Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`

Mỗi mục ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Bằng chứng là tệp và dòng đã đọc trực tiếp
ngày 10/12/2026. Bộ kiểm thử không được chạy vì máy thiếu bộ nhớ.

## D1. Dạng chuẩn hóa và hàm băm: giữ nguyên như mã hiện có

- **Quyết định**:
  - Giữ `_canonical` ở `backend/src/cuunan/ledger/ledger.py:25-26`: `json.dumps(…, ensure_ascii=False,
    sort_keys=True, separators=(",", ":"))`, mã hóa UTF-8.
  - Băm SHA-256 dạng hex chữ thường, tính trên `model_dump(mode="json", exclude={"hash"})`. Như vậy `prev_hash`
    là một trường trong phần được băm.
  - Gốc chuỗi là `"0" * 64` (:22).
  - Đặc tả công khai nằm ở `contracts/ledger-canonical-form.md`.
- **Lý do**:
  - `docs/FEATURES.md` ghi `sha256(prev_hash ‖ bản ghi chuẩn hóa)`. Mã nhúng `prev_hash` vào bản ghi rồi băm
    cả khối, nên tương đương về an toàn và đơn giản hơn: một dạng tuần tự hóa, không cần quy ước ghép.
  - Đổi cách băm bây giờ sẽ làm đứt mọi tệp JSONL đã ghi và mọi kiểm thử cũ, mà không thêm lợi ích gì.
- **Phương án đã cân nhắc**:
  - Ghép chuỗi `prev_hash` với JSON: đúng nguyên văn danh mục, nhưng phải đổi mã và thêm một quy ước nữa.
  - Chuẩn hóa JSON theo RFC 8785: chặt hơn về số thực, nhưng cần thư viện ngoài và công cụ kiểm chứng sẽ phức
    tạp hơn. Ghi lại cho GĐ2+ nếu cần bên thứ ba viết bằng ngôn ngữ khác.
  - HMAC có khóa: cần quản lý khóa, và người ngoài không tự kiểm được.

## D2. Thêm `approver_id`, `inputs_hash` mà không làm đứt chuỗi cũ

- **Quyết định**:
  - Thêm ba trường tùy chọn vào `DecisionLogEntry`: `approver_id: str | None`, `inputs_hash: str | None`, và ở
    GĐ1 `idempotency_key: str | None`.
  - Dạng chuẩn hóa bỏ đúng ba khóa này khi giá trị là `None`.
  - Các khóa cũ có giá trị `null` (`incident_id`, `model_version`) vẫn giữ trong dạng chuẩn hóa như hiện nay.
  - Kiểm thử băm cố định (T003) ghim băm của một bản ghi mẫu trước và sau khi đổi.
- **Lý do**:
  - Bản ghi cũ không có ba khóa này. Nếu khóa mới luôn có mặt (dù là `null`), băm tính lại của bản ghi cũ sẽ
    khác và chuỗi đứt ngay khi nạp JSONL cũ.
  - Chỉ bỏ các khóa mới, không dùng `exclude_none` cho mọi khóa, vì làm thế sẽ đổi băm của bản ghi cũ có
    `incident_id: null`.
- **Phương án đã cân nhắc**:
  - Đưa hai giá trị vào `payload`: không đứt chuỗi, nhưng kho thí điểm không có cột để ràng buộc và phép kiểm
    toán phải đoán khóa. Bị loại theo câu trả lời làm rõ số 3 của spec.
  - Đánh số phiên bản dạng chuẩn hóa và tính lại toàn chuỗi: phá giá trị chứng minh của chuỗi đã có.

## D3. Kho lưu bền GĐ0: SQLite một tệp của thư viện chuẩn

- **Quyết định**:
  - Tạo `backend/src/cuunan/ledger/store.py` (mới) dùng `sqlite3`, tệp `<state_dir>/ledger.sqlite3`.
    `journal_mode=WAL`; `synchronous=NORMAL` mặc định, có biến `CUUNAN_LEDGER_SYNC=FULL` để chọn chế độ bền
    hơn.
  - Bảng `decision_log` (DDL ở `data-model.md`) lưu `entry_json` là chính bản ghi đã tuần tự hóa, kèm các cột
    tách ra để truy vấn: `seq`, `at`, `incident_id`, `action`, `prev_hash`, `hash`.
  - Ba trigger: `BEFORE UPDATE` và `BEFORE DELETE` gọi `RAISE(ABORT, …)`; `BEFORE INSERT` từ chối khi `seq`
    khác `MAX(seq)+1` hoặc `prev_hash` khác `hash` của dòng cuối (hoặc khác GENESIS khi bảng rỗng).
  - Khi mở kho: tạo bảng nếu chưa có, đọc toàn bộ theo `seq`, chạy `verify()`. Chuỗi đứt thì từ chối khởi động
    và báo `seq` đứt. Nếu có JSONL cũ mà kho rỗng thì nhập JSONL một lần;
    lần nhập bị cắt giữa chừng thì lần mở sau nhập nốt, còn kho đã có chuỗi khác thì không trộn.
  - JSONL không còn là kho ghi; nó chỉ là định dạng xuất (D9).
  - Kiểm thử AC-F02-01 trên kho SQLite phải `DROP TRIGGER` trước khi sửa, để giả lập người có toàn quyền trên
    máy. Đó chính là kịch bản phép kiểm chứng phải bắt.
- **Lý do**:
  - ADR-0005 và ADR-0008 đã chọn SQLite cho kho một máy. `sqlite3` có sẵn nên không thêm phụ thuộc (CC-09) và
    chạy OFFLINE.
  - Trigger cho đúng hành vi của AC-F02-02 ngay tại kho.
  - WAL với `NORMAL` không mất giao dịch đã xác nhận khi tiến trình chết; chỉ có thể mất vài giao dịch cuối
    khi mất điện cả máy. Như vậy đủ cho AC-F02-06 (tắt tiến trình đột ngột).
  - Trên Windows, `FULL` phải `fsync` mỗi lần xác nhận, nên có nguy cơ vượt mốc 5 ms [Mục tiêu].
  - Đo thử ngoài repo ngày 10/12, chưa có kiểm thử ghi lại và chưa đo trên laptop demo: trung vị khoảng 0,14 ms
    mỗi lần ghi JSONL, khoảng 0,014 ms khi ghi trong bộ nhớ. T011 sẽ đo chính thức cả hai chế độ SQLite.
- **Phương án đã cân nhắc**:
  - Giữ JSONL và đặt cờ chỉ-đọc của hệ điều hành: không chặn được việc ghi thêm dòng giả, và cờ dễ gỡ.
  - Dùng chung kho checkpoint của LangGraph: trộn trạng thái thực thi với bằng chứng, và vòng đời khác nhau.
  - Postgres ngay ở GĐ0: nặng cho laptop demo, và lược đồ thí điểm còn lỗi quyền (D11).

## D4. Định nghĩa `inputs_hash` cho từng hành động

- **Quyết định**:
  - `inputs_hash = sha256(_canonical(obj))` với `obj` là:

    | Hành động | `obj` |
    |---|---|
    | `PLAN:DE_XUAT`, `PLAN:DA_DUYET`, `PLAN:TU_CHOI` | `DispatchPlan.model_dump(mode="json", exclude={"status", "approver_id", "explanation"})`, tức `plan_id`, `solver`, `solver_version`, `objective`, `closures_snapshot`, `assignments`, `unassigned`, `created_at` |
    | `PRIORITY_OVERRIDE` | `TriageDecision` bị ghi đè, dạng `model_dump(mode="json")` |
    | `EXPORT` (GĐ1) | `{"from_seq", "to_seq", "head"}` |
    | Các hành động khác, kể cả `TRIAGE` | không bắt buộc |

  - Bản ghi đề xuất và bản ghi duyệt của cùng một kế hoạch PHẢI có cùng `inputs_hash`.
- **Lý do**: trường này chứng minh thứ được duyệt chính là thứ đã được đề xuất. Vì vậy nó phải bỏ ra các
  trường thay đổi lúc duyệt (`status`, `approver_id`). Lời diễn giải (`explanation`, F14 T032, thêm 24/12/2026) cũng bỏ
  ra: nó không phải đầu vào của quyết định và có thể được thay sau khi bản đề xuất đã ghi. Phương án lưu trước khi có
  trường này vì vậy giữ nguyên băm. Cờ `closures_changed` (F23) bật khi lớp chặn đường đổi lúc phương án còn chờ, nên
  luôn băm với giá trị `false`; bản ghi duyệt mang `closures_changed` riêng khi cờ đã bật (sửa 24/12/2026).
- **Phương án đã cân nhắc**:
  - Băm toàn bộ `DispatchPlan`: bản đề xuất và bản duyệt sẽ khác băm vì `status` đổi.
  - Lưu nguyên kế hoạch trong nhật ký: phình nhật ký, và kế hoạch đã có trong kho.

## D5. Hành động bắt buộc có `approver_id`

- **Quyết định**:
  - Validator của `DecisionLogEntry`: khi `actor_kind == human` và hành động thuộc tập dưới đây, `approver_id`
    phải có và bằng `actor_id`:
    - `PLAN:DA_DUYET`, `PLAN:TU_CHOI`;
    - `PRIORITY_OVERRIDE`;
    - `EXPORT`;
    - `STATE:*->ASSIGNED`, `STATE:*->REJECTED`.
  - Hành động khác của người (`CALLBACK`, `SET_LOCATION`, chuyển trạng thái khác) được phép có `approver_id`,
    nhưng không bắt buộc.
- **Lý do**:
  - Đây đúng là các điểm I1, I3, I6, AG3 và AG4 đòi người quyết.
  - `check_invariants` đã chặn tác nhân sai ở `backend/src/cuunan/domain/state_machine.py:64`, `:70`, nên
    validator chỉ thêm yêu cầu về bằng chứng.
- **Phương án đã cân nhắc**:
  - Bắt buộc với mọi hành động của người: thừa với thao tác ghi chú.
  - Chỉ kiểm ở phép kiểm toán GĐ1: phát hiện muộn, không chặn ngay khi ghi.

## D6. Che chữ tự do trước khi ghi

- **Quyết định**:
  - Tạo `backend/src/cuunan/ledger/redact.py` (mới) với hàm `redact_free_text(s) -> str`:
    - số di động theo mẫu `_PHONE` của `backend/src/cuunan/nlp/normalize.py:14`;
    - thêm số máy bàn `0 2x` có 10–11 chữ số, cho phép khoảng trắng, dấu chấm, dấu gạch. Mẫu này đặt MỘT lần
      trong `backend/src/cuunan/nlp/normalize.py`, cạnh `_PHONE` (tên dự kiến `_LANDLINE`), không định nghĩa lại
      trong `ledger/`. F02 thêm mẫu ở GĐ0 vì nhật ký không xóa được; việc nối mẫu vào bước che tin ở cổng tiếp
      nhận (lỗi đã biết số 9) vẫn thuộc F05, F06, và hai tính năng đó dùng lại mẫu này thay vì viết mẫu riêng;
    - thay tất cả thành `[SĐT]`.
  - Tên người: một hoặc hai từ viết hoa chữ đầu, đứng ngay sau danh xưng có dấu hoặc không dấu (ông, bà, anh,
    chị, cô, chú, bác, em, cháu, cụ; dạng không dấu: ong, ba, chi, co, chu, bac, chau, cu) thì thay bằng
    `[TÊN]`.
    Danh xưng được giữ lại.
  - `DecisionLedger.append()` gọi hàm này cho mọi giá trị chuỗi dưới các khóa `reason`, `note`, `resolution_note`
    trong `payload`. `transition()` truyền `reason` qua đó. Hàm không bao giờ ném lỗi; lỗi bất ngờ thì thay cả
    chuỗi bằng `[ĐÃ CHE]`.
- **Lý do**:
  - Câu trả lời làm rõ số 2 của spec: mất bản ghi còn tệ hơn.
  - Che ở một điểm duy nhất thì mọi đường ghi mới đều được bảo vệ.
  - Ví dụ AC-F02-09: "0900 000 123" khớp `_PHONE` sẵn có; "ba Lan" khớp danh xưng không dấu cộng tên viết hoa;
    "thon My Xuan" không bị che vì "thon" không phải danh xưng.
- **Phương án đã cân nhắc**:
  - Từ chối ghi khi có dữ liệu cá nhân: mất bằng chứng của một quyết định thật.
  - Nhận dạng thực thể bằng mô hình: chậm, không tất định, cần mô hình chạy cục bộ.
  - Che ở từng nơi gọi: dễ sót, như ba chỗ đang sót ở `center.py`.
- **Hiện thực GĐ0 (mức che cơ sở)**: PR #27 (nhánh `fix/luan-gd0-vai-c`, commit `f8cee52`) làm đúng quyết định
  này và đã gộp vào `feat/khung-du-an` ở merge commit `ece166c` (10/12/2026): `backend/src/cuunan/ledger/redact.py`
  có `redact_payload` gọi trong `append()` trước khi băm, cho `reason`, `note`, `resolution_note` ở cấp đầu của
  `payload`. Những điểm khác chữ của quyết định trên, giữ theo bản đã gộp:
  - mẫu số máy bàn tên là `LANDLINE` (không có gạch dưới đầu), đặt một lần trong `backend/src/cuunan/nlp/normalize.py`
    và dùng chung với cổng tiếp nhận (`redact_phones`) và POL-003 (commit `a69de34`); số viết tách nhóm, có dấu
    chấm hay mở đầu bằng `0084` cũng bị che;
  - ký tự vô hình (dấu cách độ rộng 0, U+034F, U+2800, số gõ bằng emoji phím số) bị bỏ trước khi che, cùng thứ tự
    với cổng tiếp nhận (commit `e43415a`);
  - danh xưng thêm "dì", "mợ", "thím", "cậu". Từ có dấu phải đúng dạng có dấu, nên "đi", "cầu", "có", "cũ" không
    bị coi là danh xưng; từ không dấu ("ba", "di", "cau") vẫn tính là danh xưng (commit `ae1e2b9`);
  - tên được che tới bốn từ viết hoa liền nhau sau danh xưng ("bà Nguyễn Thị Lan"), không chỉ một hoặc hai từ.

  Kiểm thử: `test_ledger_redaction.py::test_free_text_is_redacted_before_ledger`, `::test_redact_free_text_cases`,
  `::test_invisible_characters_do_not_hide_a_phone_from_the_ledger`,
  `::test_accented_place_words_are_not_taken_for_honorifics`, `::test_redaction_error_never_blocks_the_write`,
  `::test_phone_in_center_flow_never_reaches_ledger`. Ca `::test_set_location_entry_has_no_raw_coordinates` để
  `xfail(strict=True)` vì T027 chưa làm. T021 và T026 đã đánh `[x]`. Mọi loại bản ghi mới (D14) dựa vào mức che này.

## D7. Bản ghi ghim vị trí: băm vị trí có muối

- **Quyết định**:
  - Nội dung `SET_LOCATION` có dạng `{"from": <mức cũ>, "to": <mức mới>, "commune_code": <mã xã hoặc null>,
    "loc_hash": <16 ký tự hex>}`.
  - `loc_hash = sha256(salt ‖ "{lat:.5f},{lon:.5f}")[:16]`. `salt` lấy từ biến môi trường
    `CUUNAN_LEDGER_SALT`, nằm ngoài nhật ký; demo dùng giá trị trong `backend/env.example`.
  - Tọa độ đầy đủ chỉ nằm ở `Incident.location` trong kho sự vụ.
- **Lý do**:
  - Có muối thì không dò ngược được tọa độ từ lưới, nhưng khi cần kiểm toán, người giữ muối vẫn đối chiếu được
    hai lần ghim có cùng vị trí hay không.
  - Mã xã đủ để đọc nhật ký theo địa bàn.
- **Phương án đã cân nhắc**:
  - Làm tròn tọa độ (ví dụ 0,01°): vẫn là dữ liệu vị trí, và ở vùng thưa dân vẫn trỏ tới một hộ.
  - Bỏ hẳn vị trí: mất khả năng đối chiếu.
- **Lệch khi cài đặt (11/12, PR #61 `f77f49d`, commit `33c97af`)**:
  - Mã dùng `PiiVault.location_hash` (`nlp/normalize.py`): `sha256(muối ‖ "{lat:.5f},{lon:.5f}")[:16]`, đúng công thức
    trên nhưng chưa phải HMAC như quy tắc 3 của data-model.md mục 3.2.
  - `CUUNAN_LEDGER_SALT` để trống trong `backend/env.example`; khi trống, mỗi phiên tự sinh muối ngẫu nhiên. Hai lần
    ghim trong cùng phiên đối chiếu được, qua lần khởi động lại thì không. Demo vẫn chạy OFFLINE.
  - T054 đổi `location_hash` sang hàm băm có khóa dùng chung và từ chối khởi động khi thiếu khóa ngoài demo, kiểm thử.

## D8. Đồng hồ chung

- **Quyết định**:
  - `DecisionLedger(path=…, clock: Callable[[], datetime] | None = None)`. `append()` dùng `at or self._clock()`;
    mặc định là `datetime.now(UTC)`.
  - `CommandCenter` tạo nhật ký với `clock=self.now`, đúng đồng hồ kịch bản khi phát lại.
  - `PolicyEngine` không cần sửa, vì nó gọi `append()` không có `at`.
- **Lý do**:
  - Sửa ở một chỗ là bao luôn `backend/src/cuunan/policy/engine.py:68-80` và mọi đường ghi tương lai.
  - Thời điểm không lùi trong một lần phát lại là tính chất của đồng hồ kịch bản, không phải của nhật ký.
- **Phương án đã cân nhắc**:
  - Truyền `at` ở mọi nơi gọi: dễ sót, như đã sót ở cổng chính sách.
  - Ép thời điểm đơn điệu trong nhật ký: che mất lỗi đồng hồ thay vì sửa nó.
- **Cập nhật 11/12/2026 (Vai A): đổi sang "truyền `at` ở mọi nơi gọi" (phương án (b)).** Mã đã làm theo cách này từ PR #46: mọi lời ghi truyền `at=self.now()`, `PolicyEngine` có `clock=self.now`. Rủi ro "dễ sót" ở trên được khóa bằng kiểm thử đọc mã nguồn `test_ledger_clock.py::test_every_ledger_append_passes_system_time`. Không đổi chữ ký `DecisionLedger`, nên không đụng các nhánh đang dùng nó. Hành vi đầu–cuối: `test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window`.

## D9. Xuất nhật ký (GĐ1)

- **Quyết định**:
  - Endpoint `GET /api/ledger/export` (hợp đồng ở `contracts/ledger-api.md`) trả `application/x-ndjson` theo
    luồng.
  - Dòng đầu là tóm tắt: `{"kind":"summary","entries":N,"head":…,"exported_at":…,"canonical_version":"1"}`.
    Các dòng sau là bản ghi, đúng như lưu.
  - Trước khi trả, endpoint gọi cổng chính sách với hành động `XUAT_BAO_CAO`. Ngoài hệ thống (`audience=ben_ngoai`)
    thì cần `chi_huy`; bản nội bộ để kiểm chứng (`audience=noi_bo`) thì cần `quan_tri` hoặc `chi_huy`.
  - Ghi một bản ghi `EXPORT` sau khi chốt `head`. Bản ghi này không nằm trong chính tệp xuất; lần xuất sau mới
    thấy nó.
- **Lý do**:
  - Dùng lại POL-006 có sẵn (`backend/tests/policy/test_pol_006_report_release.py`), nên không thêm luật.
  - Trả theo luồng thì không bị giới hạn 5.000 bản ghi của `GET /api/ledger`.
- **Phương án đã cân nhắc**:
  - Nâng `limit` của `GET /api/ledger`: vẫn có trần, và không đi qua cổng chính sách.
  - Xuất CSV: mất cấu trúc `payload`.

## D10. Công cụ kiểm chứng độc lập (GĐ1)

- **Quyết định**:
  - `tools/verify_ledger.py` (mới), chỉ dùng thư viện chuẩn, đọc tệp xuất. Công cụ tái lập dạng chuẩn hóa theo
    `contracts/ledger-canonical-form.md`, không import `cuunan`.
  - In `hợp lệ · N bản ghi · đầu chuỗi …` hoặc `chuỗi đứt tại seq K (lý do)`, và trả mã thoát 0 hoặc 1.
  - Tùy chọn `--anchor SEQ:HASH` để đối chiếu neo.
- **Lý do**:
  - Giám khảo chỉ cần Python, không cần mạng, không cần cài gói (SC-006).
  - Viết độc lập với mã sản phẩm thì chứng minh được rằng đặc tả công khai đủ để kiểm.
- **Phương án đã cân nhắc**:
  - Dùng lại `DecisionLedger.verify()`: không còn "độc lập".
  - Trang web kiểm chứng trên bàn trực: giám khảo phải tin chính hệ thống đang bị kiểm.

## D11. Sửa trigger của Postgres thí điểm (GĐ1)

- **Quyết định**:
  - Trigger nối chuỗi ở `infra/db/schema.sql:346-360` thay `SELECT … FOR UPDATE` bằng
    `pg_advisory_xact_lock(hashtext('audit_log'))`. Hàm đặt `SECURITY DEFINER` với `SET search_path =
    pg_catalog, public` và dùng tên bảng đủ schema.
  - Thêm cột `approver_id text`, `inputs_hash text`.
  - Tạo vai trò đăng nhập `cuunan_app_login` thuộc `cuunan_app`; compose và CI đăng nhập bằng vai trò này, không
    bằng chủ sở hữu.
- **Lý do**:
  - `:391` thu quyền UPDATE của `cuunan_app`, trong khi `FOR UPDATE` cần quyền đó. Vì vậy tài khoản ứng dụng
    không ghi được, và việc chặn chỉ có hiệu lực trên giấy.
  - Khóa tư vấn tuần tự hóa mọi lần ghi, nên AC-F02-18 không phân nhánh.
- **Phương án đã cân nhắc**:
  - Cấp lại quyền UPDATE rồi dựa vào trigger chặn: được, nhưng trái nguyên tắc quyền tối thiểu.
  - Mức cô lập `SERIALIZABLE`: phải thử lại ở tầng ứng dụng, và phức tạp hơn.

## D12. Khóa chống lặp (GĐ1)

- **Quyết định**:
  - `append(…, idempotency_key: str | None = None)`. Khóa có dạng `"{thread_id}:{node}:{plan_id hoặc
    incident_id}"`.
  - Khi khóa đã có trong chuỗi, `append()` trả về bản ghi cũ và không ghi mới. Kho SQLite đặt chỉ mục `UNIQUE`
    trên cột `idempotency_key`.
  - Nút `apply` truyền khóa khi gọi `center.apply_*`.
- **Lý do**:
  - Khi F03 chuyển sang checkpoint bền, nút sau `interrupt()` có thể chạy lại sau sự cố (hiến pháp nguyên tắc V).
  - Đặt khóa ở nhật ký là cách chặn trùng rẻ nhất.
- **Phương án đã cân nhắc**:
  - Kiểm trạng thái kế hoạch trước khi ghi: không phủ được hành động không đổi trạng thái.
  - Dựa vào checkpoint: điểm khôi phục lưu sau tác dụng phụ, nên không chặn được trùng.

## D13. Luật kiểm toán bất biến trên nhật ký (GĐ1)

- **Quyết định**: `backend/src/cuunan/ledger/audit.py` (mới) đọc nhật ký theo thứ tự và giữ mức hiện tại của
  từng sự vụ. Ba luật:
  - **AG4/I3**: mọi bản ghi `TRIAGE` hoặc `PRIORITY_OVERRIDE` làm mức đổi từ `P1` sang mức khác phải là
    `PRIORITY_OVERRIDE` của người, có `reason` khác rỗng.
  - **I1**: mọi `STATE:*->ASSIGNED` có `actor_kind=human`, `payload.role=chi_huy`, có `approver_id`.
  - **I6**: mọi `STATE:*->REJECTED` có `actor_kind=human`.

  Kết quả là danh sách vi phạm (mã, `seq`, mã sự vụ, mô tả tiếng Việt). `cuunan-replay --json` in thêm
  `ledger_violations`.
- **Lý do**:
  - Bất biến được kiểm lúc chạy, nhưng nhật ký phải tự chứng minh được khi đọc sau, kể cả khi mã lúc chạy có
    lỗi.
  - Ví dụ thật: `backend/src/cuunan/service/center.py:322-342` tự hạ P1 khi xếp lại mức (F11).
  - Kiểm thử S1 đánh dấu `xfail(strict=True)` cho tới khi F11 sửa lỗi, để không che lỗi.
- **Phương án đã cân nhắc**:
  - Chỉ dựa vào `check_invariants` lúc chạy: không phát hiện được lỗi ở đường không đi qua `transition()`, như
    đổi mức.
  - Truy vấn SQL trên kho thí điểm: chỉ có ở GĐ2+.

## D14. Nhận bản ghi của tính năng khác vào danh mục (GĐ2+)

- **Quyết định**:
  - Nhận vào danh mục các loại bản ghi mà F29, F30, F31, F33, F34, F35, F36 đề nghị (#2, #40): `FIELD:*`,
    `TEAM:SILENT*`, `CHANNEL:*`, `ZBS:*`, `PIN:USED`, `VOICE:*`, `PROVINCE:*`, `ACCESS:CROSS_SCOPE_DENIED`, `EDGE:*`,
    `DRILL:*`, `INTEROP:*`. Ngày 11/12 nhận thêm của F37 (`LABEL:*`, `DATASET:*`, `TRAINING:*`, `MODEL:*`, `DRIFT:*`,
    `FAIRNESS:*`), F42 (`COMPANION:*`, `RELATIVE:*`, `DEVICE:*`, `RELAY:*`) và F43 (`LOCALE:*`). Không nhận
    `DATA:TRANSFER_BLOCKED` của F43, vì lần chặn của POL-023 đã có bản ghi `POLICY:CHAN` (CC-06). Danh sách và
    điều kiện từng dòng ở `data-model.md` mục 3.2.
  - Mỗi tiền tố được giữ chỗ cho đúng một tính năng ở sổ tiền tố (`data-model.md` mục 3.4), cùng cách với sổ mã luật
    của F18; kiểm thử hợp đồng T051 giữ sổ khớp với mã.
  - Nhận hai trường mới `release_id` (F37) và `locale_pack` (F43) theo cách của D2: bỏ khỏi dạng chuẩn hóa và khỏi tệp
    khi `None` (`data-model.md` mục 3.5), nên chuỗi cũ và bộ kiểm chứng cũ vẫn đúng.
  - Mọi loại mới phải theo chín quy tắc chung ở mục đó: chữ tự do chỉ dưới `reason`, `note`, `resolution_note`;
    không dữ liệu cá nhân thô; băm định danh phải có khóa; người ghi bằng mã cán bộ hoặc bí danh; người duyệt vào
    trường `approver_id`; `at` theo đồng hồ chung; không khóa bí mật; lỗi ghi bằng mã; `actor_kind` chỉ nhận giá
    trị của F01.
  - Chuỗi riêng (chuỗi của nút biên F34, nhật ký phòng diễn tập F35, sổ lời gọi `interop` F36) dùng đúng
    `contracts/ledger-canonical-form.md` phiên bản 1 và được neo vào chuỗi chính bằng cặp `(seq, hash)`.
  - Ba chỗ sửa so với đề nghị gốc: `DRILL:INJECTED` không ghi nội dung tin; `INTEROP:HANDOFF_STATUS` đổi khóa `at`
    thành `partner_at`; `INTEROP:CALL_LOG_ANCHOR` bỏ khóa `at`.
  - Chỗ sửa ngày 11/12 cho F37, F42, F43: người duyệt (`approver_id`, `approved_by`) ra khỏi `payload`, vào trường
    `approver_id`; `release_id` của bước xử lý tin vào trường riêng, không lặp trong `payload`; lý do luôn dưới khóa
    `reason`; `LOCALE:CONTACT_LANGUAGE` ghi băm có khóa của khóa liên lạc, không ghi `phone_hash` (SHA-256 không khóa);
    `LOCALE:PROMPT_MISSING` dùng `msg_id`; `locale_pack` không qua chỗ tạm trong `payload`.
- **Lý do**:
  - Bộ che chỉ chạy trên ba khóa ở cấp đầu (D6), nên chữ tự do đặt chỗ khác sẽ đi thẳng vào nhật ký không xóa được.
  - Số điện thoại Việt Nam có không quá một tỷ giá trị, nên SHA-256 trần của một số dò ngược được bằng cách thử
    hết. Khóa riêng nằm ngoài nhật ký giữ được khả năng đối chiếu mà không lộ số.
  - Đặt người duyệt ở trường riêng thì phép kiểm toán (D13) và kho thí điểm đọc được mà không phải đoán khóa trong
    `payload` (câu trả lời làm rõ số 3 của spec).
  - Kịch bản diễn tập đã có cam kết băm, nên nội dung tin trong nhật ký là bản sao thừa và tăng rủi ro lộ dữ liệu
    khi phòng diễn tập dùng sổ hộ thật (câu hỏi Q2 của F35).
- **Phương án đã cân nhắc**:
  - Để mỗi tính năng tự đặt tên và nội dung, không qua danh mục: trùng tên, phép kiểm toán không đọc được, và
    không ai giữ quy tắc che.
  - Một hành động chung kèm `payload.kind`: mất khả năng lọc và kiểm theo hành động, validator D5 không áp được.
  - Mở rộng bộ che sang mọi khóa chuỗi: che nhầm mã (`ticket_code`, `delivery_id` có thể có dáng số điện thoại),
    làm mất khả năng đối chiếu, và vẫn không bắt được chữ tự do lồng sâu.

## Ghi chú liên tính năng

- **Verdict `CHO_PHEP` không được ghi** (`backend/src/cuunan/policy/engine.py:68`). Nếu ghi mọi verdict, nhật
  ký nhân đôi số bản ghi. Đề xuất cho F18: gộp `rule_ids` và `policy_version` của verdict cho phép vào
  `payload` của bản ghi hành động tương ứng (ví dụ `PLAN:DA_DUYET`). Việc này F18 quyết; F02 chỉ yêu cầu bản
  ghi chặn và hỏi người như hiện tại.
- **Khóa hộ trong lý do gộp** (`backend/src/cuunan/service/center.py:281-288`): giữ ở GĐ0 vì dữ liệu là
  tổng hợp. Từ 24/12/2026 (T049) nhật ký chỉ ghi loại lý do, không ghi giá trị, cũng không ghi mã băm của giá trị: tên
  thôn trong một xã chỉ vài chục, thử hết là đoán ra.
- **Thời hạn lưu giữ**: ít nhất 12 tháng (giả định theo yêu cầu lưu nhật ký của Nghị định 53/2022/NĐ-CP, chờ
  Vai A xác nhận). Chính sách lưu giữ và đánh giá tác động thuộc F28.
- **Tích hợp dịch vụ bản đồ và POL-007**: đang làm — nhánh feat/goong-geo. F02 chỉ ghi lại bản ghi chặn của luật
  đó và không làm lại phần đó.
