# Bộ luật chính sách (policy-as-code)

Mọi hành động sắp rời hệ thống (gửi tin cho người dân, giao nhiệm vụ, đổi mức ưu tiên, xuất báo cáo, gọi LLM đám mây, đổi trạng thái sự vụ) được đóng gói thành một `ProposedAction`. Trước khi thực hiện, hành động đi qua `PolicyEngine` (`backend/src/cuunan/policy/engine.py`). Đây là bất biến 3 trong `AGENTS.md`.

- **Kết quả:** `CHO_PHEP`, `HOI_NGUOI` (cần người duyệt) hoặc `CHAN`. Khi nhiều luật cùng áp dụng: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`. Không luật nào áp dụng thì `CHO_PHEP`.
- **Hàng "Chờ người có thẩm quyền" (AC-F18-19, F18 T043, T044, T046):** hành động bị `HOI_NGUOI` không bị bỏ. Có hai nguồn: tin ngoài mẫu trong `_send`, và yêu cầu xuất CAP của người không phải chỉ huy. Hành động vào hàng chờ (`GET /api/policy/pending`) với bản ghi `POLICY_QUEUE:CHO` và sự kiện `policy.pending`; API vẫn trả 403, kèm `action_id`. Xin lại đúng việc đó thì không thêm mục (khóa chống lặp). Chỉ `chi_huy` quyết (`POST /api/policy/pending/{action_id}/decision`, thao tác `policy.decide`). Duyệt thì hành động chạy ngay, đúng một lần, dưới danh nghĩa người duyệt (cổng xét lại); từ chối thì hủy. Cả hai ghi `POLICY_QUEUE:DA_DUYET` hoặc `POLICY_QUEUE:TU_CHOI` và phát sự kiện `policy.decided`. Mục đã quyết thì trả 409. Bản CAP đã duyệt tải ở `GET /api/policy/pending/{action_id}/result`. Chưa áp dụng cho xuất nhật ký (vẫn chỉ trả 403); mục chờ chưa tự hết hạn (thời hạn do Vai A chốt, T056).
- **Bộ nạp ngữ cảnh (AC-F18-14, F18 T036):** cổng của `CommandCenter` không tin khóa ngữ cảnh do bên gọi tự khai. `cuunan/policy/context.py` đặt lại các khóa sau từ kho trước khi chạy luật: `incident_state` (`GUI_TIN_DAN`), `from` (`DOI_MUC_UU_TIEN`), `rule_hits` và, khi đặt `CONFIRMED`, `has_successful_callback` (`DAT_TRANG_THAI`), `verified` (đề xuất điều động), `plan_status` (giao nhiệm vụ). `plan_status` chỉ là `DA_DUYET` khi phương án `plan_id` đang chờ duyệt, sự vụ nằm trong phương án đó ở `PROPOSED`, và `approver_id` trùng người đang thao tác. Không có dữ liệu trong kho thì khóa nhận giá trị đóng (`None`, `False`, `[]`, `KHONG_CO`). Bản ghi `POLICY:*` có `overridden`: các khóa bên gọi đã gửi mà khác kho. Bộ nạp lỗi thì cổng chặn với mã `POL-000`. Dấu vân tay của bộ luật gồm cả mã nguồn bộ nạp, nên sửa bộ nạp cũng phải nâng phiên bản.
- **Dấu vết của kết quả cho phép (AC-F18-15, F18 T037):** `CHO_PHEP` không sinh bản ghi `POLICY:*` riêng. Thay vào đó, bản ghi của chính hành động (`OUTBOX`, `PLAN:DA_DUYET` hay `PLAN:TU_CHOI`, `PRIORITY_OVERRIDE`, `REPORT:XUAT_CAP`, `EXPORT`, `DEMO_RESET`) mang `policy` (mã các luật đã áp dụng) và `policy_version`.
- **Đóng khi lỗi (AC-F18-11, F18 T034):** luật ném lỗi thì cổng coi là `CHAN` mang mã của chính luật đó, có bản ghi như mọi lần chặn. `ProposedAction` thiếu khóa ngữ cảnh bắt buộc bị từ chối ngay khi tạo: `DOI_MUC_UU_TIEN` cần `from` và `to`, `DAT_TRANG_THAI` cần `to`, `GOI_LLM_DAM_MAY` cần `text`, `XUAT_BAO_CAO` cần `audience`. Trước đây thiếu `audience` thì POL-006 coi là bản nháp nội bộ và cho qua.
- **Nhật ký:** mọi kết quả khác `CHO_PHEP` được ghi vào nhật ký quyết định chuỗi băm, kèm mã luật và phiên bản bộ luật, theo đồng hồ của hệ thống như mọi dòng khác (giờ kịch bản khi đang phát lại). Khi người đổi mức được cho phép, dòng `PRIORITY_OVERRIDE` ghi thêm mã luật đã xét (`policy`, ví dụ `["POL-001"]` khi hạ P1).
- **Phiên bản hiện tại:** `policy-2026.12.11.6` (11/12/2026: `.1` cho POL-001 và POL-005 chỉ nhận danh sách đóng
  `truc_xa`, `chi_huy`; `.2` coi lý do toàn khoảng trắng hoặc ký tự vô hình là không có lý do ở POL-001, và bắt POL-005
  đòi lý do không rỗng khi bác bỏ; `.3` thêm POL-008 và nhánh `CHAN` của POL-006 cho mô hình; `.4` thêm POL-009; `.5` thêm POL-010 và cho POL-004 bỏ qua bước đề xuất; `.6` thêm bộ nạp ngữ cảnh), xem
  `POLICY_VERSION`. Mỗi lần thêm, sửa hay đổi mã một luật phải
  nâng phiên bản (FR-019, AC-F18-18 của spec F18). `POLICY_FINGERPRINTS` ghi dấu vân tay mã nguồn bộ luật của từng
  phiên bản; `tests/policy/test_policy_version.py` đỏ khi mã luật đổi mà phiên bản không đổi, và in dấu mới cần ghi. `policy-2026.12.10` đã gắn với bộ luật trước lần đổi số D4 và
  với bộ luật của nhánh `feat/goong-geo`, nên không dùng lại; khi gộp nhánh đó phải đặt một phiên bản mới.
- **Thêm luật:** dùng skill `.claude/skills/them-luat-chinh-sach/`. Mã luật mới lấy số trống tiếp theo trong
  [sổ đăng ký mã luật](#sổ-đăng-ký-mã-luật) ở cuối tệp này.

| Mã | Hành động | Luật | Căn cứ | Ngày thêm |
|---|---|---|---|---|
| POL-001 | `DOI_MUC_UU_TIEN` | Hạ từ P1 xuống mức khác: hệ thống hoặc mô hình → `CHAN`. Người không thuộc danh sách đóng `truc_xa`, `chi_huy` (đội trưởng, quản trị, người không có vai, vai thêm sau) → `CHAN` với lý do "Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1" (AC-F18-07, từ `policy-2026.12.11.1`). Cán bộ trực hoặc người chỉ huy không ghi lý do → `CHAN` "Hạ mức P1 phải ghi lý do"; lý do chỉ gồm khoảng trắng hoặc ký tự vô hình (dấu cách độ rộng 0, BOM, ký tự lấp chỗ; hàm che của nhật ký bỏ các ký tự này) cũng là không ghi lý do (từ `policy-2026.12.11.2`). Cán bộ trực hoặc người chỉ huy có lý do → `CHO_PHEP`. Xếp lại mức sau tin mới mà hệ thống tính ra mức thấp hơn P1 cũng là đề nghị hạ của hệ thống: bị chặn và ghi đúng một dòng `POLICY:CHAN`; sự vụ giữ P1 và giữ trạng thái, lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết" (AC-F18-06). | Luật AI 134/2025/QH15 (AI không thay thẩm quyền quyết định); bất biến 4 | 09/12/2026 |
| POL-002 | `GUI_TIN_DAN` | Tin ngoài mẫu đã duyệt → `HOI_NGUOI`. Đúng mẫu nhưng thiếu dòng "đây là tin tự động" → `CHAN`. | Tránh tin sai gây hoảng loạn; minh bạch nội dung do AI tạo (Luật AI 134/2025/QH15) | 09/12/2026 |
| POL-003 | `GOI_LLM_DAM_MAY` | Văn bản còn số điện thoại hoặc email chưa che → `CHAN`. "LLM đám mây" gồm mọi nhà cung cấp ngoài Ollama, và cả Ollama khi văn bản rời máy: mô hình mang nhãn `cloud` (`gemma4:31b-cloud`, `deepseek-v4.1-flash:cloud`) hoặc `CUUNAN_OLLAMA_URL` trỏ sang máy khác (mọi máy chủ ngoài `localhost`, IP loopback, `host.docker.internal` và dịch vụ compose `ollama`; tên một nhãn như `gpu-box` cũng là máy khác). Ở chế độ `OFFLINE` các mô hình này không được gọi. | Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15; Nghị định 356/2025/NĐ-CP; bất biến 6 | 09/12/2026 |
| POL-004 | `GIAO_NHIEM_VU` (trừ bước đề xuất `stage == "de_xuat"`, thuộc POL-010) | Người thực hiện không phải chỉ huy → `CHAN`. Kế hoạch chưa ở trạng thái `DA_DUYET` hoặc chưa có người duyệt → `CHAN`. | Luật AI 134/2025/QH15 (con người quyết định); bất biến I1 | 09/12/2026 |
| POL-005 | `DAT_TRANG_THAI` → `REJECTED` | Hệ thống hoặc mô hình tự loại sự vụ → `CHAN`, nhất là khi có dấu hiệu nguy hiểm tính mạng. Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ, ở mọi mức; người khác (đội trưởng, quản trị, người không có vai, vai thêm sau) → `CHAN` với lý do "Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ sự vụ" (AC-F18-07, từ `policy-2026.12.11.1`). Hai vai này bác bỏ mà lý do rỗng, toàn khoảng trắng hoặc toàn ký tự vô hình → `CHAN` "Bác bỏ sự vụ phải ghi lý do" (AC-F18-07 "có lý do không rỗng", từ `policy-2026.12.11.2`); bên gọi đặt lý do vào `payload["reason"]`. | Bất biến I3, I6: độ tin cậy thấp không phải lý do bỏ ca nguy hiểm tính mạng | 09/12/2026 |
| POL-006 | `XUAT_BAO_CAO` | Bản nháp nội bộ → `CHO_PHEP`. Mô hình ngôn ngữ đề nghị gửi ra ngoài → `CHAN`, kể cả khi tự xưng vai chỉ huy (AC-F18-10, từ `policy-2026.12.11.3`). Người khác chỉ huy xin gửi ra ngoài → `HOI_NGUOI`. Xuất CAP 1.2 (`GET /api/reports/cap`) là gửi ra ngoài: người khác chỉ huy nhận 403; bản được xuất ghi `REPORT:XUAT_CAP` kèm danh sách sự vụ và băm SHA-256 của tệp. Xuất toàn bộ nhật ký quyết định (`GET /api/ledger/export`, F02 T035) cũng qua luật này: `audience=ben_ngoai` cần chỉ huy; bản `noi_bo` qua luật nhưng còn phải qua dòng `ledger.export` của ma trận vai (chỉ huy, quản trị); lần xuất ghi `EXPORT` kèm `approver_id`, số bản ghi và đầu chuỗi. | Số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy | 09/12/2026 |
| POL-008 | `DAT_TRANG_THAI` → `CONFIRMED` | Chưa có bằng chứng gọi lại xác nhận thành công → `CHAN` "Chỉ gọi lại xác nhận thành công mới được đặt đã xác minh", kể cả khi điểm tin cậy đã cao; chỉ giá trị `True` thật của `has_successful_callback` mới tính. Có bằng chứng → `CHO_PHEP`. Gọi ở `record_callback` trước khi chuyển `UNCONFIRMED → CONFIRMED`; máy trạng thái vẫn kiểm I2 lần nữa. | Bất biến I2: "đã xác minh" là lời khẳng định của người sau khi gọi lại, không phải điểm do máy tính | 11/12/2026 |
| POL-009 | `GUI_TIN_DAN` có khe `eta` | Sự vụ chưa ở `EN_ROUTE` (kể cả trạng thái không rõ) → `CHAN` "Không hứa giờ đến khi đội chưa lên đường": tin không vào hộp thư đi. Ở `EN_ROUTE` → `CHO_PHEP` (giờ đến là ước lượng). Tin không có khe giờ đến thì luật không áp dụng. `_send` đưa tên các khe và trạng thái sự vụ vào `payload`. Mẫu `DA_GIAO_DOI` không còn khe giờ đến, câu chữ theo F16: "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại." | Hứa giờ đến khi đội chưa nhận nhiệm vụ làm người dân bỏ chỗ trú hoặc mất niềm tin (F16 FR-002) | 11/12/2026 |
| POL-010 | `GIAO_NHIEM_VU` với `stage == "de_xuat"` | `verified` đúng bằng `True` → `CHO_PHEP` "Sự vụ đã qua bước kiểm chứng". Còn lại → `CHAN` "Sự vụ chưa qua bước kiểm chứng, chưa đưa vào phương án điều động": sự vụ không vào bộ giải và vẫn ở hàng đợi. `step_propose` hỏi cổng cho từng sự vụ trước khi giải; đã qua kiểm chứng nghĩa là có quyết định xếp mức (điểm tin cậy) và sổ bằng chứng, kể cả kết quả "chưa xác minh". | Sự vụ thiếu sổ bằng chứng có thể là bản trùng hoặc tin chưa kiểm; đưa vào bộ giải sẽ chiếm đội của ca thật (AC-F18-12) | 11/12/2026 |
| POL-011 | `LAM_MOI_DU_LIEU_DEMO` | Dữ liệu không ở trạng thái diễn tập (`CUUNAN_CAP_STATUS` khác `Exercise`, `Test`) → `CHAN`, kể cả với chỉ huy. Hệ thống hoặc mô hình → `CHAN`. Con người không phải chỉ huy hoặc quản trị → `HOI_NGUOI`. Còn lại → `CHO_PHEP`. Gọi qua `POST /api/demo/reset`: người không đủ quyền nhận 403; lần làm mới được phép ghi `DEMO_RESET` vào cuối chuỗi nhật ký, cất chuỗi vào `ledger-archive/` rồi mở chuỗi mới ghi băm cuối của chuỗi cũ. | Làm mới xóa cả bức tranh tình huống; khi vận hành thật đó là mất dấu người đang chờ cứu. Nhật ký không bị xóa (bất biến I7) | 10/12/2026 |

Cạnh lớp luật này có bảng quyền "vai trò × thao tác" của máy chủ (`backend/src/cuunan/auth/permissions.py`, ma trận
của spec F26 và F13). Bảng xét vai của người gọi, không xét nội dung hành động, và không thay luật nào ở trên. Từ
11/12/2026, duyệt sự vụ, đổi mức, gọi lại, ghim vị trí và đề xuất điều động chỉ dành cho `truc_xa`, `chi_huy`; vai khác,
người không có vai, hệ thống và mô hình nhận 403 "Cần vai Cán bộ trực xã hoặc Người chỉ huy để …" kèm mã thao tác
(`op`), và nhật ký có đúng một dòng `AUTH:TU_CHOI` (`op`, `role`, `required_roles`, `reason`). Hạ P1 và bác bỏ vẫn đi qua
POL-001, POL-005 trước, nên lần chặn đó là một dòng `POLICY:CHAN` với thông báo của lá chắn. Cập nhật trạng thái đội
(`team.update`) dành cho `chi_huy`, `doi_truong`; sai vai cũng nhận 403 kèm `op` và một dòng `AUTH:TU_CHOI`. Danh tính GĐ0 là header tự
khai, nên bảng này chưa phải xác thực; GĐ1 lấy vai từ đăng nhập (F26).

Ngoài lớp luật này, cơ sở dữ liệu pilot (`infra/db/schema.sql`) chặn thêm ở tầng dữ liệu:

- phân công khi kế hoạch chưa duyệt (I1);
- hệ thống tự xếp P1 mà không có luật tính mạng;
- sửa hoặc xóa nhật ký kiểm toán (I7).

## Sổ đăng ký mã luật

Tệp này là nơi đăng ký mã luật (quyết định D4, 10/12/2026). Mỗi mã chỉ thuộc một luật; mã đã giữ chỗ hay đã bỏ
không được dùng lại. Luật mới lấy số trống tiếp theo, hiện là **POL-012**, và ghi vào bảng này cùng lúc với bảng
luật ở trên.

| Mã | Luật | Trạng thái |
|---|---|---|
| POL-001 | Chỉ cán bộ trực hoặc người chỉ huy được hạ P1, phải ghi lý do | Đang dùng: `pol_001_p1_downgrade.py` |
| POL-002 | Tin gửi người dân dùng mẫu đã duyệt | Đang dùng: `pol_002_citizen_template.py` |
| POL-003 | Không gửi số điện thoại, email chưa che tới LLM đám mây | Đang dùng: `pol_003_cloud_pii.py` |
| POL-004 | Giao nhiệm vụ chỉ khi người chỉ huy đã duyệt kế hoạch | Đang dùng: `pol_004_dispatch_approval.py` |
| POL-005 | Không tự loại sự vụ; chỉ cán bộ trực hoặc người chỉ huy bác bỏ | Đang dùng: `pol_005_no_auto_reject_life.py` |
| POL-006 | Báo cáo gửi ra ngoài cần chỉ huy ký duyệt | Đang dùng: `pol_006_report_release.py` |
| POL-007 | Dữ liệu cá nhân trong truy vấn gửi dịch vụ bản đồ trực tuyến | Giữ chỗ: nhánh `feat/goong-geo` (`pol_007_geo_service_pii.py`), chưa gộp |
| POL-008 | Xác nhận chỉ khi gọi lại thành công | Đang dùng: `pol_008_confirmed_needs_callback.py` |
| POL-009 | Không hứa giờ đến trước khi đội lên đường | Đang dùng: `pol_009_no_eta_before_en_route.py` |
| POL-010 | Chỉ định tuyến sự vụ đã qua kiểm chứng | Đang dùng: `pol_010_route_only_verified.py` |
| POL-011 | Làm mới dữ liệu demo chỉ khi diễn tập, do chỉ huy hoặc quản trị | Đang dùng: `pol_011_demo_reset.py` |
