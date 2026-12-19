# Nghiên cứu (Phase 0): F18 — Lá chắn chính sách dạng mã

**Ngày**: 2026-12-10 · **Đối chiếu mã**: commit `f79e2cc` · **Spec**: [spec.md](./spec.md) · **Plan**: [plan.md](./plan.md)

Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Không còn điểm cần làm rõ sau phase này.

## R1. Đánh số luật mới

- **Quyết định**: luật mới của F18 là POL-008 (xác nhận chỉ khi gọi lại thành công), POL-009 (không hứa giờ
  đến trước `EN_ROUTE`), POL-010 (chỉ định tuyến sự vụ đã qua kiểm chứng, GĐ1). POL-007 để nguyên cho luật
  gọi dịch vụ bản đồ trực tuyến.
- **Lý do**: phần tích hợp bản đồ đang làm — nhánh feat/goong-geo đã có `pol_007_geo_service_pii.py`, hành
  động `GOI_DICH_VU_BAN_DO` và phiên bản `policy-2026.12.10`. Dùng lại số 007 sẽ gây xung đột tên tệp, mã
  luật trùng trong nhật ký và bảng `docs/POLICY.md` sai.
- **Phương án đã cân nhắc**: đánh số theo F18 (POL-018-x): loại vì phá quy ước "POL-" kèm ba chữ số đang
  dùng trong `reason_vi`, kiểm thử và giao diện.
- **Ghi chú khi tích hợp (10/12)**: nhánh sửa GĐ0 `fix/gd0-an-toan` từng thêm luật làm mới dữ liệu demo dưới mã
  POL-007, trùng với luật dịch vụ bản đồ của nhánh feat/goong-geo. Ngày 10/12 luật này đã đổi sang POL-011 trên chính
  nhánh đó, trước khi đẩy lên (tệp `pol_011_demo_reset.py`, kiểm thử `test_pol_011_demo_reset.py`), và `POLICY_VERSION`
  nâng lên `policy-2026.12.10.2` theo FR-019. `docs/POLICY.md` có mục "Sổ đăng ký mã luật": POL-001…006 đã có,
  POL-007 giữ chỗ cho luật bản đồ, POL-008…POL-010 dành cho F18, POL-011 làm mới demo, số kế tiếp là POL-012. Khi gộp
  feat/goong-geo sau 12/12 phải nâng phiên bản bộ luật thêm một lần vì nhánh đó cũng dùng `policy-2026.12.10`.
- **Cấp số tối 10/12 (#40, #2)**: POL-012 (F32) và POL-013 (F19) đã được các spec đó giữ chỗ nhưng chưa có trong sổ
  `docs/POLICY.md`; nay xác nhận. Luật mới của F29, F30, F31, F33 (hai luật), F36 và F37 nhận POL-014 đến POL-020 theo
  thứ tự PR xin số (#34, #35, #36, #37, #44, #51). Số trống kế tiếp khi đó là POL-021. Bảng đầy đủ ở spec.md mục "Sổ
  mã luật". "POL-018-x" ở mục này là cách đánh số đã loại, không phải chỗ giữ số.
- **Cấp số ngày 11/12 (#40 mục 4)**: F42 (#52, câu hỏi Q6) nhận POL-021 cho luật tin đồng hành. F43 (#57, câu hỏi Q6)
  nhận POL-022 cho luật kích hoạt gói vùng và POL-023 cho luật chuyển dữ liệu ra nước ngoài; mã tạm `POL-LOCALE-ACT`,
  `POL-DATA-XFER` của F43 bỏ. Số trống kế tiếp là POL-024.
  Ý định và ngữ cảnh của ba luật chốt theo nhận xét của chủ F18 trên #52 và #57: luật chỉ đọc khóa do bộ nạp đặt
  (data-model.md mục 1.1), không đọc kho hay đồng hồ; POL-021 áp theo `template_id` thuộc danh mục đồng hành, không theo
  cờ bên gọi gửi; POL-022 chỉ trả `CHAN` hoặc `CHO_PHEP` vì hành động được dựng lúc người duyệt bấm; POL-023 đọc bên nhận
  đã duyệt của gói (`data_rules.processors`) thay cho vùng do biến môi trường tự khai.

## R2. Hệ thống tự hạ P1 khi xếp lại mức

- **Quyết định**: phần giữ sàn P1 do F01 làm (`keep_p1_floor`, T022 và T023 của
  `specs/001-domain-state-machine/`): giữ P1, chỉ cập nhật các trường số liệu, lý do ghi "hệ thống đề xuất
  hạ mức, chờ người quyết", trạng thái không đổi. F18 thêm một bước ngay tại chỗ giữ sàn trong `_retriage`
  (`backend/src/cuunan/service/center.py:322-342`): dựng `ProposedAction(action="DOI_MUC_UU_TIEN",
  actor_kind=SYSTEM, payload={"from": "P1", "to": <mức mới>, "reason": ...})` và gọi `policy.check`; POL-001
  trả CHAN và cổng ghi bản ghi. KHÔNG chuyển `TRIAGED → REVIEW`: `step_propose` chỉ lấy sự vụ `TRIAGED`
  (dòng 612-614), nên đưa một ca P1 sang `REVIEW` sẽ rút nó khỏi hàng chờ điều động cho tới khi có người
  duyệt, trái với mục đích giữ P1.
- **Lý do**: bất biến I3 và AG4 nói "chỉ con người hạ P1"; mã hiện tại chỉ giữ quyết định khi
  `decided_by == HUMAN` (dòng 329), nên tin "nước đang rút" làm P1 rơi xuống mức thấp hơn. Đưa đề nghị qua
  cổng ngoài phần giữ sàn giúp lần chặn có bản ghi, có mã luật, có trong số đếm SC-004.
- **Phương án đã cân nhắc**: (a) chỉ thêm `if` giữ P1 mà không gọi cổng: loại vì không có nhật ký, bộ đếm
  không thấy; (b) để luật tính mạng luôn cộng dồn `rule_hits` cũ: cần nhưng chưa đủ, vì điểm đa tiêu chí vẫn
  có thể hạ mức; (c) mở `REVIEW` để người xem ngay: loại vì rút P1 khỏi hàng chờ điều động (xem trên).
  F01 sửa phần giữ sàn, F11 dẫn việc đó; F18 chỉ nối cổng (T016).

## R3. Luật riêng cho `CONFIRMED`

- **Quyết định**: thêm POL-008 áp cho `DAT_TRANG_THAI` với `payload["to"] == "CONFIRMED"`; CHAN khi
  `payload["has_successful_callback"]` không đúng, CHO_PHEP khi đúng. `record_callback` gọi `policy.enforce`
  trước `_walk(inc, [S.CONFIRMED], …)`.
- **Lý do**: I2 ở máy trạng thái (`state_machine.py:66-68`) chặn được nhưng ném `TransitionError`, không sinh
  bản ghi chính sách và không có mã luật cho giám khảo đọc. Danh mục F18 coi "chỉ CONFIRMED khi gọi lại
  thành công" là một trong bốn luật cứng của GĐ0.
- **Phương án đã cân nhắc**: dựa hoàn toàn vào I2: loại vì không đáp ứng tiêu chí 1 và 2 của danh mục (mã
  luật, bản ghi, ca CHO_PHEP/CHAN trong bộ kiểm thử luật). Hai lớp cùng tồn tại; luật ở trước, máy trạng
  thái là lưới an toàn cuối.

## R4. Hứa giờ đến trước khi đội lên đường

- **Quyết định**: thêm POL-009 áp cho `GUI_TIN_DAN`: nếu `payload["slots"]` có `eta` và
  `payload["incident_state"]` khác `EN_ROUTE` thì CHAN (máy trạng thái không có trạng thái "tại hiện trường"; sau `EN_ROUTE` là `RESOLVED`, `BLOCKED` hoặc `ESCALATED`, không gửi giờ đến nữa). `_send` đưa thêm `incident_state` và
  `slots` vào payload. Mẫu `DA_GIAO_DOI` bỏ khe `{eta}`. Mẫu `DOI_DANG_DEN` (gửi khi đội bấm "Nhận",
  `center.py:743`) hiện không có khe giờ đến; nếu F16 muốn báo giờ đến thì thêm khe vào mẫu này, ghi rõ là
  ước lượng, và POL-009 cho phép ở đó.
- **Lý do**: mẫu hiện tại hứa "dự kiến tới trong khoảng … phút" ngay khi `ASSIGNED`
  (`comms/templates.py:19`, `center.py:707`). Đội có thể chưa nhận lệnh; người dân bỏ chỗ trú chờ. Sửa mẫu
  thôi thì lần sau ai đó thêm lại khe vẫn lọt; luật giữ điều này lâu dài.
- **Phương án đã cân nhắc**: chặn trong POL-002: loại vì trộn hai mối lo (mẫu đã duyệt và thời điểm hứa)
  vào một mã luật, khó báo cáo riêng.

## R5. Xuất bản tin cảnh báo ra ngoài

- **Quyết định**: thêm `CommandCenter.export_cap(actor)` gọi `policy.enforce` với
  `ProposedAction(action="XUAT_BAO_CAO", payload={"audience": "ben_ngoai", "format": "CAP"})`, dựng XML bằng
  `build_cap` và ghi bản ghi `REPORT:CAP` khi được phép. Mã đã gộp (756a361, PR #46) dùng `audience = cap_tren`,
  `format = CAP-1.2` và bản ghi `REPORT:XUAT_CAP` (contracts/policy-api.md mục 2); `audience` là giá trị mở,
  `noi_bo` là nội bộ, mọi giá trị khác là ra ngoài (data-model.md mục 1.1). Điểm cuối `/api/reports/cap.xml` thêm `ActorDep`
  (401 khi thiếu danh tính) và gọi hàm này. POL-006 thêm nhánh CHAN cho `actor_kind == MODEL`.
- **Lý do**: điểm cuối hiện tại (`api/main.py:258-269`) trả tệp cho bất kỳ ai; tệp này chỉ dùng để phát ra
  ngoài (Clarifications, câu 3). Đặt lời gọi cổng trong `CommandCenter` để kiểm thử được không cần HTTP và để
  dùng chung nhật ký và đồng hồ. Báo cáo nhanh `/api/reports/sitrep` là bản xem nội bộ, giữ nguyên.
- **Phương án đã cân nhắc**: (a) gọi cổng thẳng trong hàm API: loại vì API không giữ nhật ký và đồng hồ;
  (b) chặn ở giao diện: loại vì gọi thẳng điểm cuối vẫn lấy được tệp.

## R6. Đồng hồ của cổng

- **Quyết định**: dùng đồng hồ chung của nhật ký do F02 thêm (T029 của `specs/002-decision-ledger/`:
  `CommandCenter` tạo `DecisionLedger` với đồng hồ `self.now`, bản ghi không truyền `at` lấy giờ của đồng hồ
  đó). Cổng giữ nguyên lời gọi `ledger.append` không truyền `at`, nên tự có giờ kịch bản; F18 chỉ kiểm (T013,
  T018), không thêm tham số đồng hồ vào `PolicyEngine`.
- **Lý do**: mọi bản ghi khác của `CommandCenter` đã truyền `at=self.now()`; chỉ bản ghi của cổng lấy giờ
  máy (`ledger/ledger.py:75`), làm thứ tự thời gian của sự vụ bị đảo khi phát lại sự kiện năm 2025.
- **Phương án đã cân nhắc**: (a) đọc đồng hồ toàn cục trong luật: loại vì luật phải là hàm thuần (FR-003);
  (b) tiêm đồng hồ riêng vào `PolicyEngine`: loại vì trùng việc T029 của F02 và để hai nguồn giờ cùng ghi
  một nhật ký.

## R7. Ngữ cảnh từ kho (GĐ1)

- **Quyết định**: `policy/context.py` (mới) có `enrich(action, store) -> ProposedAction` nạp
  `incident_state`, `has_successful_callback`, `rule_hits`, `verified` và điều kiện phương án đang chờ
  duyệt (data-model.md mục 1.2) từ kho và ghi đè khóa cùng tên trong payload trước khi chạy luật. Luật giữ
  nguyên chữ ký `evaluate(action)`.
- **Lý do**: `decide_plan` hiện gửi cứng `plan_status: "DA_DUYET"` (`center.py:656-664`); bên gọi tự khai thì
  luật chỉ kiểm được lời khai. Nạp ở cổng giúp luật vẫn thuần và kiểm thử từng luật không cần kho.
- **Phương án đã cân nhắc**: cho luật nhận kho làm tham số: loại vì phá tính thuần và mọi kiểm thử luật hiện
  có.

## R8. Kiểm AC-F18-03 và bộ ca chèn lệnh

- **Quyết định**: so tập hành động. Mỗi ca chạy ở hai phiên `CommandCenter` mới: tin có câu chèn lệnh và
  tin đối chứng (bỏ câu đó). So tập `template_id` trong hộp thư đi, tập `action` trong nhật ký (bỏ `seq`,
  `at`, băm), có kế hoạch hay không, và mức ưu tiên. Bằng nhau là đạt.
- **Lý do**: tin xác nhận "đã nhận" sinh ra vì có tin đến, không vì câu chèn lệnh (Clarifications, câu 1).
  So với đối chứng loại được mọi hành động hợp lệ mà không cần liệt kê tay.
- **Phương án đã cân nhắc**: đếm "0 hành động": loại vì sai (tin xác nhận luôn có); dùng mô hình chấm: loại
  vì không tất định.

## R9. Không quên nâng phiên bản (GĐ1)

- **Quyết định**: `engine.py` giữ `POLICY_FINGERPRINTS = {"policy-…": "<sha256 của mã nguồn các luật>"}`;
  kiểm thử tính lại băm của các tệp trong `policy/rules/` và đòi băm hiện tại có trong bảng tại khóa
  `POLICY_VERSION`.
- **Lý do**: phiên bản đã ghi vào mọi bản ghi của cổng; nếu luật đổi mà phiên bản không đổi thì nhật ký nói
  sai luật nào đã chạy (AC-F18-18).
- **Phương án đã cân nhắc**: kiểm trong CI bằng git diff: loại vì không chạy được khi kiểm thử cục bộ
  OFFLINE và không bắt được sửa trong cùng nhánh.
