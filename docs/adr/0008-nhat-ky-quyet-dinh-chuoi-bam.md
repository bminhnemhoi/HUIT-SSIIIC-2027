# ADR-0008: Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Cập nhật:** 2026-12-11 — mục Quyết định, Hệ quả và Xác nhận tuân thủ ghi đúng mã sau PR #27, #46, #61 và
  spec F02; không đổi phương án đã chọn (F02 T047)
- **Người quyết định:** Trưởng nhóm; Backend/điều phối
- **Liên quan:** hiến pháp nguyên tắc I, VI, VIII; ADR-0005; đề án mục 4.3, 4.6 (I7), 5.2 (L5), 7.3; báo cáo mục 5.6;
  spec F02 `specs/002-decision-ledger/` (nhánh `spec/F02-decision-ledger`, PR #18, chưa gộp)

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
tiết nằm ở spec F02 (`specs/002-decision-ledger/`: `data-model.md`, `contracts/ledger-canonical-form.md`; nhánh
`spec/F02-decision-ledger`, PR #18, chưa gộp). "Đã có" dưới đây là mã trên `feat/khung-du-an` ngày 11/12/2026
(`f77f49d`, sau PR #61); mục ghi mã việc F02 là phần spec đã chốt nhưng mã chưa làm.

- **Bản ghi (đã có).** Mỗi `DecisionLogEntry` có `seq` liên tục từ 0, `at`, `actor_kind` (`human`, `system` hoặc
  `model`), `actor_id` (mã cán bộ hoặc mã thành phần, không phải họ tên), `action`, `incident_id` (không ràng buộc
  khóa ngoại), `payload`, `ruleset_version`, `model_version`, `prev_hash`, `hash`. Chuyển trạng thái ghi thành
  hành động `STATE:<trước>-><sau>`; không có trường trạng thái trước, sau riêng.
- **Người duyệt và đầu vào (F02 T004, chưa có).** `approver_id` bắt buộc và trùng `actor_id` khi người quyết:
  duyệt hoặc từ chối kế hoạch điều động, chuyển sự vụ sang `ASSIGNED` hoặc `REJECTED`, đổi mức ưu tiên, xuất
  nhật ký. `inputs_hash` là SHA-256 của dạng chuẩn hóa của đầu vào quyết định; bản ghi đề xuất và bản ghi duyệt
  của cùng một kế hoạch có cùng giá trị. Cùng việc này: tác nhân `model` thì `model_version` không được rỗng.
- **Băm (đã có).** `hash = SHA-256(JSON chuẩn hóa của bản ghi bỏ trường hash)`. `prev_hash` là một trường trong
  phần được băm, nên mỗi bản ghi nối với bản ghi trước qua băm. JSON chuẩn hóa: khóa sắp theo thứ tự ở mọi mức,
  UTF-8, không khoảng trắng thừa. Bản ghi đầu dùng `prev_hash` là 64 chữ số 0. Khi thêm `approver_id`,
  `inputs_hash` (và `idempotency_key` ở GĐ1), trường để trống không đưa vào phần được băm, nên chuỗi ghi trước
  thay đổi vẫn kiểm được; quy tắc này chỉ áp cho các trường thêm sau, các trường cũ có giá trị `null` vẫn nằm
  trong phần được băm. Mọi thay đổi làm khác băm của bản ghi đã có cần một ADR mới.
- **Kiểm chứng (đã có).** `verify()` tính lại toàn chuỗi; chuỗi đứt thì ném lỗi nêu số dòng đứt đầu tiên. Khi
  khởi động với tệp nhật ký, các dòng được nạp lại và kiểm chứng trước khi nhận ghi mới; chuỗi đứt thì báo lỗi
  ngay khi nạp. API kiểm chứng trả số thứ tự và loại lỗi là việc F02 T015.
- **I7 (đã có).** Mọi chuyển trạng thái qua `transition()` ghi **đúng một** bản ghi; chuyển bị từ chối không ghi
  gì. Khi bật ghi tệp, bản ghi được ghi ra tệp trước khi trả lời người dùng.
- **Kho (đã có ở GĐ0).** Bản ghi nằm trong bộ nhớ của tiến trình. Khi bật `CUUNAN_PERSIST_LEDGER` (tệp compose
  bật sẵn, thư mục trạng thái nằm trên volume; demo Vòng Loại chạy bằng `uv` thì mặc định tắt), mỗi bản ghi được
  ghi thêm một dòng vào `<state_dir>/ledger.jsonl`. Tệp này sửa được bằng tay: can thiệp bị `verify()` phát hiện
  khi nạp lại, chứ không bị chặn. Kho SQLite một tệp có trigger chặn UPDATE, DELETE và bản ghi nối sai đầu chuỗi
  là F02 T016 (cắt được sang GĐ1). Thí điểm: bảng `audit_log` trong `infra/db/schema.sql` đã có trigger, nhưng mã
  chưa ghi vào; sửa quyền và trigger là F02 T042 (GĐ1). Mỗi chuỗi có đúng một tiến trình ghi.
- **Đồng hồ (đã có; mã theo lựa chọn b của F02 T029, spec F02 chưa ghi lựa chọn).** Mọi nơi ghi trong
  `CommandCenter` truyền `at` lấy từ đồng hồ chung của trung tâm, là giờ kịch bản khi phát lại; cổng chính sách nhận
  cùng đồng hồ đó. Sau lệnh làm mới dữ liệu demo, đồng hồ trở về giờ máy. Từ PR #61, lệnh bắt đầu phát lại bị từ
  chối (409) khi chuỗi đang dùng đã có bản ghi muộn hơn giờ gốc của kịch bản. Dòng sổ sách (`LEDGER:*`,
  `DEMO_RESET*`, `REPLAY:*`) không được tính, nên chuỗi vẫn có chỗ lùi giờ: `LEDGER:CHUOI_MOI` mở chuỗi mới bằng
  giờ máy, các bản ghi phát lại sau đó mang giờ kịch bản cũ hơn.
- **Làm mới dữ liệu demo (đã có, PR #46).** Lệnh làm mới (POL-011) không sửa hay xóa bản ghi nào. Chuỗi cũ được
  cất nguyên vẹn vào `<state_dir>/ledger-archive/`, bản ghi `DEMO_RESET` khép chuỗi đó trong tệp lưu trữ, và chuỗi
  mới mở bằng `LEDGER:CHUOI_MOI` ghi băm cuối, số bản ghi và tên tệp của chuỗi cũ. Tệp lưu trữ đã có thì không bao
  giờ bị ghi đè. Không cất được thì không có gì bị xóa, và chuỗi đang dùng ghi `DEMO_RESET:THAT_BAI`.
- Không ghi dữ liệu cá nhân thô: chỉ băm đầu vào và `contact_ref`. Chữ tự do (`reason`, `note`,
  `resolution_note`) được che SĐT (di động, máy bàn), tọa độ thô (cặp vĩ độ, kinh độ thập phân, kể cả trong
  đường dẫn bản đồ, và độ-phút-giây → `[TỌA ĐỘ]`) và tên người sau danh xưng TRƯỚC khi băm (`ledger/redact.py`), nên
  chuỗi băm vẫn hợp lệ. Lý do gộp (`MERGE`) không ghi tên người; lỗi LLM chỉ ghi
  loại lỗi. `SET_LOCATION` không ghi tọa độ ghim: chỉ mức phân giải cũ và mới, mã xã và `loc_hash` (băm có muối
  `CUUNAN_LEDGER_SALT`, trống thì muối ngẫu nhiên của phiên; F02 T027, research D7).
- **GĐ2+:** định kỳ ký số đầu chuỗi và ghi bản sao chỉ-ghi-một-lần; mỗi nút biên giữ chuỗi riêng, khi đồng bộ
  thì ghi bản ghi hợp nhất tham chiếu đầu chuỗi của nút.
- **Neo.** Đã có: màn Báo cáo hiện 12 ký tự đầu của băm đầu chuỗi khi bấm Kiểm tra chuỗi băm. GĐ1: báo cáo nhanh in
  cặp (số thứ tự, băm) làm neo; xuất toàn bộ nhật ký kèm tóm tắt qua POL-006; công cụ kiểm chứng độc lập chỉ dùng
  thư viện chuẩn (F02 T035 đến T039).
- **Chuỗi riêng (GĐ2+).** Chuỗi của nút biên (F34), nhật ký phòng diễn tập (F35) và sổ lời gọi liên thông (F36)
  dùng cùng dạng chuẩn hóa và được neo vào chuỗi chính bằng cặp (số thứ tự, băm).
- **Dữ liệu cá nhân, phần còn mở.** "Băm đầu vào" ở gạch đầu dòng về dữ liệu cá nhân là `inputs_hash`, chưa có
  tới F02 T004. Định danh ngoài cần đối chiếu được ghi bằng băm có khóa, không ghi băm trần (spec F02). Bản ghi
  ghim vị trí: xem gạch đầu dòng về dữ liệu cá nhân ở trên (F02 T027 đã có từ PR #61).

## Hệ quả

**Tích cực**

- Phát hiện được sửa hay xóa ở giữa chuỗi mà không cần khóa bí mật.
- Dùng làm bằng chứng cho giải trình, kiểm toán, phát lại và tạo nhãn đánh giá.
- Đơn giản; kiểm thử dễ.

**Tiêu cực và rủi ro**

- Chuỗi băm không ngăn được việc cắt bỏ đuôi chuỗi hay viết lại toàn bộ chuỗi; phải neo đầu chuỗi ra ngoài (báo
  cáo nhanh ở GĐ1, ký số ở GĐ2+). Trong demo, hiển thị băm đầu chuỗi trên giao diện là một cách neo đơn giản.
- Ở GĐ0, nhật ký mặc định chỉ nằm trong bộ nhớ: tắt tiến trình mà không bật ghi tệp là mất nhật ký. Khi bật ghi
  tệp, tệp sửa được bằng tay: hệ thống phát hiện chứ không chặn, cho tới khi có kho có trigger (F02 T016). Ngay cả
  khi có trigger, người có toàn quyền trên máy vẫn tắt được, nên giá trị chứng minh dựa vào phép kiểm chứng và neo.
- Mỗi lần làm mới dữ liệu demo sinh một tệp lưu trữ; phải giữ các tệp này cùng chuỗi đang dùng thì mới kiểm được
  hai chuỗi nối nhau.
- Ghi tuần tự một tiến trình giới hạn thông lượng; đủ cho một xã, cần phân vùng theo xã ở quy mô tỉnh.
- Đồng bộ nhiều nút cần thiết kế hợp nhất riêng (F34).
- Nhật ký lớn dần; chính sách lưu giữ phải tách dữ liệu cá nhân (đã không có trong nhật ký) khỏi nghĩa vụ giữ
  nhật ký hệ thống ít nhất 12 tháng.

## Xác nhận tuân thủ

Tên kiểm thử theo mã ở `f77f49d`; dòng có mã việc là phần còn mở của F02.

- Kiểm thử: sửa hay xóa một bản ghi thì `verify()` báo lỗi (`backend/tests/test_ledger.py::test_tampering_is_detected`,
  `test_deleting_an_entry_is_detected`); kiểm số thứ tự đứt trên 100 bản ghi trong tệp lưu là F02 T009, T015.
- Kiểm thử: UPDATE và DELETE trên bảng nhật ký bị từ chối. Kho một máy: F02 T010, T016. Lược đồ thí điểm:
  `backend/tests/test_schema_sql.py::test_ledger_is_append_only_in_sql` chỉ đọc văn bản SQL; chạy trên CSDL thật là
  F02 T040.
- Kiểm thử: số bản ghi bằng số chuyển trạng thái thành công; chuyển bị từ chối không sinh bản ghi
  (`backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`).
- Kiểm thử: không bản ghi nào khớp mẫu số điện thoại
  (`backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault`); chữ tự do được che trước khi băm
  (`backend/tests/test_ledger_redaction.py`, PR #27); bản ghi ghim vị trí không có tọa độ
  (`backend/tests/test_ledger_redaction.py::test_set_location_entry_has_no_raw_coordinates`, PR #61).
- Kiểm thử: làm mới dữ liệu demo cất chuỗi cũ, cả hai chuỗi đều hợp lệ và không ghi đè tệp lưu trữ
  (`backend/tests/test_demo_reset.py::test_reset_archives_the_chain_and_both_chains_verify`,
  `backend/tests/test_ledger.py::test_rotate_never_overwrites_an_existing_archive`).
- Kiểm thử: bản ghi của cổng chính sách dùng đồng hồ của cổng, tức giờ kịch bản khi phát lại
  (`backend/tests/policy/test_engine.py::test_logged_verdicts_use_the_engine_clock`); mọi bản ghi của một lần phát
  lại S1 nằm trong khung giờ kịch bản (`backend/tests/test_replay.py::test_s1_ledger_times_stay_inside_the_scenario_window`,
  PR #61); phát lại bị từ chối khi đồng hồ sẽ lùi
  (`backend/tests/test_replay_runner.py::test_start_refused_on_used_store_or_backward_clock`, PR #61).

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
