# Bộ luật chính sách (policy-as-code)

Mọi hành động sắp rời hệ thống (gửi tin cho người dân, giao nhiệm vụ, đổi mức ưu tiên, xuất báo cáo, gọi LLM đám mây, gọi dịch vụ bản đồ trực tuyến, đổi trạng thái sự vụ) được đóng gói thành một `ProposedAction`. Trước khi thực hiện, hành động đi qua `PolicyEngine` (`backend/src/cuunan/policy/engine.py`). Đây là bất biến 3 trong `AGENTS.md`.

- **Kết quả:** `CHO_PHEP`, `HOI_NGUOI` (cần người duyệt) hoặc `CHAN`. Khi nhiều luật cùng áp dụng: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`. Không luật nào áp dụng thì `CHO_PHEP`.
- **Hàng "Chờ người có thẩm quyền" (AC-F18-19, F18 T043, T044, T046):** hành động bị `HOI_NGUOI` không bị bỏ. Có ba nguồn: tin ngoài mẫu trong `_send`, yêu cầu xuất CAP của người không phải chỉ huy, và thẻ gửi bàn 113 mô phỏng (F36, từ `policy-2026.12.24.4`; API trả 202 kèm thẻ và `action_id`). Hành động vào hàng chờ (`GET /api/policy/pending`) với bản ghi `POLICY_QUEUE:CHO` và sự kiện `policy.pending`; API vẫn trả 403, kèm `action_id`. Xin lại đúng việc đó thì không thêm mục (khóa chống lặp). Chỉ `chi_huy` quyết (`POST /api/policy/pending/{action_id}/decision`, thao tác `policy.decide`). Duyệt thì hành động chạy ngay, đúng một lần, dưới danh nghĩa người duyệt (cổng xét lại); từ chối thì hủy. Cả hai ghi `POLICY_QUEUE:DA_DUYET` hoặc `POLICY_QUEUE:TU_CHOI` và phát sự kiện `policy.decided`. Mục đã quyết thì trả 409. Bản CAP đã duyệt tải ở `GET /api/policy/pending/{action_id}/result`. Chưa áp dụng cho xuất nhật ký (vẫn chỉ trả 403). Mục chờ hết hạn khi chưa ai quyết (F18 T056, Vai A chốt 23/12/2026): tin gửi người dân sau 30 phút, xuất bản tin hay CAP sau 2 giờ, thẻ gửi bàn 113 mô phỏng sau 30 phút (hành động không có dòng riêng thì lấy hạn ngắn nhất). Mục quá hạn thành `HET_HAN`, không chạy được, có đúng một bản ghi `POLICY_QUEUE:HET_HAN` và sự kiện `policy.decided`; xin lại thì mở mục mới. Mỗi mục trả `expires_at`.
- **Bộ nạp ngữ cảnh (AC-F18-14, F18 T036):** cổng của `CommandCenter` không tin khóa ngữ cảnh do bên gọi tự khai. `cuunan/policy/context.py` đặt lại các khóa sau từ kho trước khi chạy luật: `incident_state` (`GUI_TIN_DAN`), `from` (`DOI_MUC_UU_TIEN`), `rule_hits` và, khi đặt `CONFIRMED`, `has_successful_callback` (`DAT_TRANG_THAI`), `verified` (đề xuất điều động), `plan_status` (giao nhiệm vụ), `approved_report` (xuất báo cáo nhanh hoặc CAP: mã duyệt và dấu vết của bản đã duyệt `report_id`, không có thì `None`; từ `policy-2026.12.11.7`), `body`, `approver_id`, `approver_role` (`GUI_DOI_TAC`: từ thẻ `handoff_id` đúng sự vụ đó, không có thì `None`; từ `policy-2026.12.24.4`). `plan_status` chỉ là `DA_DUYET` khi phương án `plan_id` đang chờ duyệt, sự vụ nằm trong phương án đó ở `PROPOSED`, và `approver_id` trùng người đang thao tác. Không có dữ liệu trong kho thì khóa nhận giá trị đóng (`None`, `False`, `[]`, `KHONG_CO`). Bản ghi `POLICY:*` có `overridden`: các khóa bên gọi đã gửi mà khác kho. Bộ nạp lỗi thì cổng chặn với mã `POL-000`. Dấu vân tay của bộ luật gồm cả mã nguồn bộ nạp, nên sửa bộ nạp cũng phải nâng phiên bản.
- **Dấu vết của kết quả cho phép (AC-F18-15, F18 T037):** `CHO_PHEP` không sinh bản ghi `POLICY:*` riêng. Thay vào đó, bản ghi của chính hành động (`OUTBOX`, `PLAN:DA_DUYET` hay `PLAN:TU_CHOI`, `PRIORITY_OVERRIDE`, `REPORT:XUAT_CAP`, `EXPORT`, `DEMO_RESET`) mang `policy` (mã các luật đã áp dụng) và `policy_version`.
- **Đóng khi lỗi (AC-F18-11, F18 T034):** luật ném lỗi thì cổng coi là `CHAN` mang mã của chính luật đó, có bản ghi như mọi lần chặn. `ProposedAction` thiếu khóa ngữ cảnh bắt buộc bị từ chối ngay khi tạo: `DOI_MUC_UU_TIEN` cần `from` và `to`, `DAT_TRANG_THAI` cần `to`, `GOI_LLM_DAM_MAY` cần `text`, `XUAT_BAO_CAO` cần `audience`, `GUI_DOI_TAC` cần `handoff_id`, `adapter_kind`, `doc_status`. Trước đây thiếu `audience` thì POL-006 coi là bản nháp nội bộ và cho qua.
- **Nhật ký:** mọi kết quả khác `CHO_PHEP` được ghi vào nhật ký quyết định chuỗi băm, kèm mã luật và phiên bản bộ luật, theo đồng hồ của hệ thống như mọi dòng khác (giờ kịch bản khi đang phát lại). Ngoại lệ duy nhất là ô gợi ý địa chỉ của bàn trực, kiểm POL-007 với `record=False` (xem chi tiết POL-007). Khi người đổi mức được cho phép, dòng `PRIORITY_OVERRIDE` ghi thêm mã luật đã xét (`policy`, ví dụ `["POL-001"]` khi hạ P1).
- **Phiên bản hiện tại:** `policy-2027.01.02.1` (02/01/2027, F07 T051: bộ nhận tên dùng chung của POL-003 và POL-007 thấy thêm tên không có dấu hiệu nào quanh nó, tên viết thường, tin viết hoa cả câu, tên sau nghề như "bác sĩ Ngân" và họ tên sau chức danh như "trưởng thôn Nguyễn Tấn Đạt"; bớt chặn nhầm "cháu nhỏ", "cô lập", "chú công an". Bộ nhận tên nay cũng nằm trong dấu vân tay của bộ luật, nên sửa nó mà quên nâng phiên bản thì kiểm thử đỏ).
  - Trước đó, `policy-2026.12.24.4` (24/12/2026, F36: thêm POL-019 cho hành động mới `GUI_DOI_TAC`, thẻ chuyển việc an ninh sang bàn 113 mô phỏng; bộ nạp ngữ cảnh đặt nội dung thẻ và người duyệt từ thẻ trong kho).
  - Trước đó, `policy-2026.12.24.3` (24/12/2026, F43 AC-F43-17: hàm nhận SĐT dùng chung của POL-003 và POL-007 nhận thêm số nước ngoài viết với dấu "+" hay "00", như `+62…`, `0066…`, `+44…`; trước đó chỉ nhận số Việt Nam. Cổng tiếp nhận và nhật ký che cùng các số đó. Tọa độ có dấu "+", ngày giờ, số tiền không bị che thêm).
  - Trước đó, `policy-2026.12.24.2` (24/12/2026: POL-003 chặn thêm tên người nhận ra nhờ khung câu: tự xưng "em tên Tuấn", "tôi là Tuấn"; danh xưng viết tắt "c.Hoa"; từ quan hệ "cậu Minh", "vợ Tuấn", "bé Na"; họ phổ biến kèm hai chữ viết hoa "Trần Quốc Tuấn". Bộ che trước khi gửi nhận cùng các dạng đó. POL-007 không đổi phần tên, vì câu hỏi địa chỉ thường chỉ có tên đường trần. Hàm nhận SĐT dùng chung nhận thêm số di động gõ thiếu số 0 đầu, chín chữ số như "900000123"; số tiền có chữ "đồng" thì không tính. Ở cổng tiếp nhận, dạng này chỉ được che và cất làm số gọi lại khi có chữ báo đứng trước như "sdt", "gọi", "số").
  - Trước đó, `policy-2026.12.24.1` (24/12/2026, F18 T038: POL-003 chặn thêm văn bản còn dáng tên người chưa che, dùng chung bộ nhận tên với POL-007. Hàm nhận SĐT dùng chung không còn nhầm mã nội bộ toàn chữ số như `ev-0305723291` với số điện thoại, và nhận thêm số viết bằng gạch dưới, chữ số toàn khổ hay đọc thành chữ).
  - Trước đó, `policy-2026.12.22.2` (22/12/2026, F18 T060: mọi kết luận của mọi luật mang mã lý do `reason_code`, xem mục [Mã lý do](#mã-lý-do); kết quả và câu `reason_vi` của mọi luật không đổi).
  - Trước đó, `policy-2026.12.22.1` (22/12/2026, F16 US7: POL-002 đọc bộ mẫu có phiên bản `data/reference/mau-tin-nguoi-dan.toml`; mẫu chưa ghi người duyệt, hoặc tin mang phiên bản khác bản đã duyệt, thì `HOI_NGUOI`).
  - Trước đó, `policy-2026.12.19.1` (19/12/2026: POL-013 tự tính hướng đổi từ `from_mode` và `to_mode`, không tin trường `direction` của bên gọi; hướng lệch với hai chế độ, hoặc thiếu hay sai chế độ, thì `CHAN`).
  - Trước đó, `policy-2026.12.18.2` (18/12/2026: thêm POL-012 của F32, tin điểm danh chỉ gửi khi người chỉ huy đã duyệt đợt; POL-002 xét thêm mẫu điểm danh hai dạng; bộ nạp ngữ cảnh đặt `round_state`, `approver_id`, `approver_role` từ đợt trong kho).
  - Trước đó, `policy-2026.12.18.1` (18/12/2026: gộp nhánh `feat/goong-geo` (#16), thêm POL-007 dữ liệu cá nhân trong truy vấn gửi dịch vụ bản đồ trực tuyến; nhánh đó tự đặt `policy-2026.12.10`, nhưng số này đã gắn với bộ luật trước lần đổi số D4 nên không dùng lại. POL-003 và POL-007 dùng chung một hàm nhận SĐT, email trong `policy/pii_patterns.py`). Trước đó `policy-2026.12.17.1` (17/12/2026: thêm POL-013 đổi chế độ vận hành, F19). Trước đó `policy-2026.12.16.2` (16/12/2026: gộp hai nhánh cùng nâng phiên bản — `policy-2026.12.14.1` thêm POL-024 của F13, `policy-2026.12.16.1` cho POL-003 chặn mọi đề nghị gửi ảnh tới LLM đám mây của F21 T027; bộ luật gộp mang phiên bản mới, hai dấu cũ giữ nguyên trong `POLICY_FINGERPRINTS`).
  - Ghi chú trước khi gộp, nhánh F21: `policy-2026.12.16.1` (16/12/2026: POL-003 chặn mọi đề nghị gửi ảnh tới LLM đám mây, F21 T027. 11/12/2026: `.1` cho POL-001 và POL-005 chỉ nhận danh sách đóng
  - Ghi chú trước khi gộp, nhánh F12/F13: `policy-2026.12.14.1` (14/12/2026: thêm POL-024 của F13; trước đó, `policy-2026.12.11.x`: `.1` cho POL-001 và POL-005 chỉ nhận danh sách đóng
  `truc_xa`, `chi_huy`; `.2` coi lý do toàn khoảng trắng hoặc ký tự vô hình là không có lý do ở POL-001, và bắt POL-005
  đòi lý do không rỗng khi bác bỏ; `.3` thêm POL-008 và nhánh `CHAN` của POL-006 cho mô hình; `.4` thêm POL-009; `.5` thêm POL-010 và cho POL-004 bỏ qua bước đề xuất; `.6` thêm bộ nạp ngữ cảnh; `.7` cho POL-006 đòi bản đã duyệt khớp dấu vết khi gửi báo cáo ra ngoài, F17 T013), xem
  `POLICY_VERSION`. Mỗi lần thêm, sửa hay đổi mã một luật phải
  nâng phiên bản (FR-019, AC-F18-18 của spec F18). `POLICY_FINGERPRINTS` ghi dấu vân tay mã nguồn bộ luật của từng
  phiên bản; `tests/policy/test_policy_version.py` đỏ khi mã luật đổi mà phiên bản không đổi, và in dấu mới cần ghi. `policy-2026.12.10` đã gắn với bộ luật trước lần đổi số D4 và
  với bộ luật của nhánh `feat/goong-geo`, nên không dùng lại; khi gộp nhánh đó phải đặt một phiên bản mới.
- **Thêm luật:** dùng skill `.claude/skills/them-luat-chinh-sach/`. Mã luật mới lấy số trống tiếp theo trong
  [sổ đăng ký mã luật](#sổ-đăng-ký-mã-luật) ở cuối tệp này.

| Mã | Hành động | Luật | Căn cứ | Ngày thêm |
|---|---|---|---|---|
| POL-001 | `DOI_MUC_UU_TIEN` | Hạ từ P1 xuống mức khác: hệ thống hoặc mô hình → `CHAN`. Người không thuộc danh sách đóng `truc_xa`, `chi_huy` (đội trưởng, quản trị, người không có vai, vai thêm sau) → `CHAN` với lý do "Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1" (AC-F18-07, từ `policy-2026.12.11.1`). Cán bộ trực hoặc người chỉ huy không ghi lý do → `CHAN` "Hạ mức P1 phải ghi lý do"; lý do chỉ gồm khoảng trắng hoặc ký tự vô hình (dấu cách độ rộng 0, BOM, ký tự lấp chỗ; hàm che của nhật ký bỏ các ký tự này) cũng là không ghi lý do (từ `policy-2026.12.11.2`). Cán bộ trực hoặc người chỉ huy có lý do → `CHO_PHEP`. Xếp lại mức sau tin mới mà hệ thống tính ra mức thấp hơn P1 cũng là đề nghị hạ của hệ thống: bị chặn và ghi đúng một dòng `POLICY:CHAN`; sự vụ giữ P1 và giữ trạng thái, lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết" (AC-F18-06). | Luật 134/2025/QH15 Điều 4 khoản 2 (AI không thay thẩm quyền của con người), Điều 27 khoản 2; bất biến 4 | 09/12/2026 |
| POL-002 | `GUI_TIN_DAN` | Tin ngoài bộ mẫu → `HOI_NGUOI`. Mẫu trong bộ mẫu mà chưa ghi người duyệt, hoặc tin mang `template_version` khác bản đã duyệt → `HOI_NGUOI` (F16 US7, từ 19/12/2026). Đúng mẫu nhưng thiếu dòng "đây là tin tự động" → `CHAN`. | Luật 134/2025/QH15 Điều 11 khoản 1 (người nhận biết đang tương tác với hệ thống), Điều 4 khoản 2; tránh tin sai gây hoảng loạn; câu chữ có người chịu trách nhiệm duyệt | 09/12/2026 |
| POL-003 | `GOI_LLM_DAM_MAY` | Văn bản còn số điện thoại hoặc email chưa che → `CHAN`. Văn bản còn dáng tên người chưa che ("bà Lan", "bà lan", "Nguyễn Văn An", "em tên Tuấn", "c.Hoa", "cậu Minh", "Trần Quốc Tuấn") → `CHAN` (AC-F18-16, từ `policy-2026.12.24.1`; bốn dạng cuối từ `policy-2026.12.24.2`; từ `policy-2027.01.02.1` thêm họ và tên hai chữ đứng trần như "Nguyễn Lan", tên viết thường có họ như "nguyễn lan", tên trong tin viết hoa cả câu, tên sau nghề như "bác sĩ Ngân", họ tên sau chức danh như "bí thư xã Lê Văn Bảy"); dấu che "[TÊN]", "[SĐT]", cụm thân tộc ("bà con") và tên đường thì không tính là tên. Đề nghị mang ảnh (`images`, `image_ids` khác rỗng, hay `data:image/` trong văn bản) → `CHAN`, kể cả khi chữ đã che: ảnh chỉ được mô tả bằng mô hình trên máy này (F21, FR-013). "LLM đám mây" gồm mọi nhà cung cấp ngoài Ollama, và cả Ollama khi văn bản rời máy: mô hình mang nhãn `cloud` (`gemma4:31b-cloud`, `deepseek-v4.1-flash:cloud`) hoặc `CUUNAN_OLLAMA_URL` trỏ sang máy khác (mọi máy chủ ngoài `localhost`, IP loopback, `host.docker.internal` và dịch vụ compose `ollama`; tên một nhãn như `gpu-box` cũng là máy khác). Ở chế độ `OFFLINE` các mô hình này không được gọi. | Luật 91/2025/QH15 Điều 20 khoản 1 điểm c (dùng nền tảng ngoài lãnh thổ là chuyển dữ liệu xuyên biên giới), Điều 30 khoản 1; Nghị định 356/2025/NĐ-CP (thứ cấp, chưa xác minh điều khoản); bất biến 6 | 09/12/2026 |
| POL-004 | `GIAO_NHIEM_VU` (trừ bước đề xuất `stage == "de_xuat"`, thuộc POL-010) | Người thực hiện không phải chỉ huy → `CHAN`. Kế hoạch chưa ở trạng thái `DA_DUYET` hoặc chưa có người duyệt → `CHAN`. | Luật 134/2025/QH15 Điều 4 khoản 2, Điều 27 khoản 2 (người ra quyết định chịu trách nhiệm); bất biến I1 | 09/12/2026 |
| POL-005 | `DAT_TRANG_THAI` → `REJECTED` | Hệ thống hoặc mô hình tự loại sự vụ → `CHAN`, nhất là khi có dấu hiệu nguy hiểm tính mạng. Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ, ở mọi mức; người khác (đội trưởng, quản trị, người không có vai, vai thêm sau) → `CHAN` với lý do "Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ sự vụ" (AC-F18-07, từ `policy-2026.12.11.1`). Hai vai này bác bỏ mà lý do rỗng, toàn khoảng trắng hoặc toàn ký tự vô hình → `CHAN` "Bác bỏ sự vụ phải ghi lý do" (AC-F18-07 "có lý do không rỗng", từ `policy-2026.12.11.2`); bên gọi đặt lý do vào `payload["reason"]`. | Luật 134/2025/QH15 Điều 4 khoản 2; bất biến I3, I6: độ tin cậy thấp không phải lý do bỏ ca nguy hiểm tính mạng | 09/12/2026 |
| POL-006 | `XUAT_BAO_CAO` | Bản nháp nội bộ → `CHO_PHEP`. Mô hình ngôn ngữ đề nghị gửi ra ngoài → `CHAN`, kể cả khi tự xưng vai chỉ huy (AC-F18-10, từ `policy-2026.12.11.3`). Người khác chỉ huy xin gửi ra ngoài → `HOI_NGUOI`. "Ra ngoài" là mọi `audience` khác `noi_bo`. Từ `policy-2026.12.11.7` (F17 T013), báo cáo nhanh và CAP gửi ra ngoài còn phải là đúng bản chỉ huy đã duyệt: `approval_id` và `fingerprint` khớp `approved_report` mà cổng nạp từ kho; chưa duyệt hoặc lệch dấu vết → `HOI_NGUOI`, không có tệp. Xuất CAP 1.2 (`GET /api/reports/cap`) là lối tắt cho bản đã duyệt mới nhất; chưa có bản nào thì kể cả chỉ huy nhận 403 và yêu cầu vào hàng chờ (duyệt mục đó là ký một bản nháp lập lúc duyệt). Bản được xuất ghi `REPORT:XUAT_CAP` kèm `report_id`, `approval_id`, danh sách sự vụ và băm SHA-256 của tệp; báo cáo nhanh ra ngoài ghi `REPORT:SITREP`. Xuất toàn bộ nhật ký quyết định (`GET /api/ledger/export`, F02 T035) cũng qua luật này: `audience=ben_ngoai` cần chỉ huy; bản `noi_bo` qua luật nhưng còn phải qua dòng `ledger.export` của ma trận vai (chỉ huy, quản trị); lần xuất ghi `EXPORT` kèm `approver_id`, số bản ghi và đầu chuỗi. Bản xuất nhật ký (`report=nhat_ky_quyet_dinh`) không có bản duyệt nên chỉ cần chỉ huy. | Luật 134/2025/QH15 Điều 27 khoản 2: người chỉ huy chịu trách nhiệm về bản tin dùng kết quả của hệ thống; số liệu báo cáo lên cấp trên mang trách nhiệm pháp lý của Ban Chỉ huy | 09/12/2026 |
| POL-007 | `GOI_DICH_VU_BAN_DO` | Chế độ `OFFLINE`, chế độ không hợp lệ, hoặc `DEGRADED` khi chưa bật `CUUNAN_GEO_LIVE_IN_DEGRADED` → `CHAN`. Truy vấn còn số điện thoại hoặc email → `CHAN`. Truy vấn có dáng tên người (danh xưng + tên như "bà Lan", "bà lan", "anh Tuấn"; hoặc họ tên đầy đủ không danh xưng như "Nguyễn Văn A") → `CHAN`. Truy vấn có tọa độ người dân (bên gọi khai `has_coords`, hoặc chuỗi truy vấn chứa tọa độ thập phân, độ-phút hay Plus Code) mà `CUUNAN_GEO_ALLOW_COORDS_ONLINE=false` → `CHAN`. Còn lại → `CHO_PHEP`. | Luật 91/2025/QH15 Điều 37 khoản 2 điểm a (bên xử lý chỉ nhận dữ liệu khi đã có hợp đồng), Điều 31 khoản 1 (dữ liệu vị trí cá nhân); Nghị định 356/2025/NĐ-CP Điều 4 khoản 1 (thứ cấp, chưa xác minh điểm); bất biến 6, 7; ADR-0009 | 10/12/2026 (gộp 18/12/2026) |
| POL-008 | `DAT_TRANG_THAI` → `CONFIRMED` | Chưa có bằng chứng gọi lại xác nhận thành công → `CHAN` "Chỉ gọi lại xác nhận thành công mới được đặt đã xác minh", kể cả khi điểm tin cậy đã cao; chỉ giá trị `True` thật của `has_successful_callback` mới tính. Có bằng chứng → `CHO_PHEP`. Gọi ở `record_callback` trước khi chuyển `UNCONFIRMED → CONFIRMED`; máy trạng thái vẫn kiểm I2 lần nữa. | Luật 134/2025/QH15 Điều 14 khoản 1 điểm a (quản lý rủi ro), Điều 4 khoản 2; bất biến I2 | 11/12/2026 |
| POL-009 | `GUI_TIN_DAN` có khe `eta` | Sự vụ chưa ở `EN_ROUTE` (kể cả trạng thái không rõ) → `CHAN` "Không hứa giờ đến khi đội chưa lên đường": tin không vào hộp thư đi. Ở `EN_ROUTE` → `CHO_PHEP` (giờ đến là ước lượng). Tin không có khe giờ đến thì luật không áp dụng. `_send` đưa tên các khe và trạng thái sự vụ vào `payload`. Mẫu `DA_GIAO_DOI` không còn khe giờ đến, câu chữ theo F16: "Mã {ticket}: đã phân công đội cứu hộ. Hệ thống sẽ nhắn khi đội lên đường. Ở nơi cao, giữ pin điện thoại." | Không dựa vào điều luật nào: hứa giờ đến khi đội chưa nhận nhiệm vụ làm người dân bỏ chỗ trú hoặc mất niềm tin (F16 FR-002) | 11/12/2026 |
| POL-010 | `GIAO_NHIEM_VU` với `stage == "de_xuat"` | `verified` đúng bằng `True` → `CHO_PHEP` "Sự vụ đã qua bước kiểm chứng". Còn lại → `CHAN` "Sự vụ chưa qua bước kiểm chứng, chưa đưa vào phương án điều động": sự vụ không vào bộ giải và vẫn ở hàng đợi. `step_propose` hỏi cổng cho từng sự vụ trước khi giải; đã qua kiểm chứng nghĩa là có quyết định xếp mức (điểm tin cậy) và sổ bằng chứng, kể cả kết quả "chưa xác minh". | Luật 134/2025/QH15 Điều 14 khoản 1 điểm a: sự vụ thiếu sổ bằng chứng có thể là bản trùng hoặc tin chưa kiểm, đưa vào bộ giải sẽ chiếm đội của ca thật (AC-F18-12) | 11/12/2026 |
| POL-011 | `LAM_MOI_DU_LIEU_DEMO` | Dữ liệu không ở trạng thái diễn tập (`CUUNAN_CAP_STATUS` khác `Exercise`, `Test`) → `CHAN`, kể cả với chỉ huy. Hệ thống hoặc mô hình → `CHAN`. Con người không phải chỉ huy hoặc quản trị → `HOI_NGUOI`. Còn lại → `CHO_PHEP`. Gọi qua `POST /api/demo/reset`: người không đủ quyền nhận 403; lần làm mới được phép ghi `DEMO_RESET` vào cuối chuỗi nhật ký, cất chuỗi vào `ledger-archive/` rồi mở chuỗi mới ghi băm cuối của chuỗi cũ. | Luật 134/2025/QH15 Điều 14 khoản 2 điểm a; làm mới xóa cả bức tranh tình huống; nhật ký không bị xóa (bất biến I7) | 10/12/2026 |
| POL-012 | `GUI_TIN_DAN` với `kind = "diem_danh"` | Tin điểm danh an toàn (F32): đợt không có người duyệt vai `chi_huy` (`approver_role`, `approver_id` nạp từ đợt trong kho) → `CHAN` "Tin điểm danh chỉ gửi khi người chỉ huy đã duyệt đợt"; đợt không ở `da_duyet` → `CHAN` "Đợt điểm danh không ở trạng thái đã duyệt"; còn lại `CHO_PHEP`. Tin điểm danh cũng qua POL-002: mẫu `DIEM_DANH` chưa có người duyệt hoặc khác phiên bản đã duyệt → `HOI_NGUOI` "Mẫu tin chưa được duyệt"; thiếu dòng tin tự động ở bản đầy đủ hay bản SMS → `CHAN` | Luật 134/2025/QH15 Điều 4 khoản 2: hệ thống không tự mở hay tự gửi một đợt điểm danh (spec F32) | 18/12/2026 |
| POL-013 | `DOI_CHE_DO` | Đổi chế độ vận hành theo hướng: hạ (ONLINE → DEGRADED → OFFLINE) cho cán bộ trực, chỉ huy, quản trị và bộ theo dõi kết nối (`mode-monitor`); nâng chỉ cho chỉ huy hoặc quản trị. Đội trưởng, người không có vai, mô hình và hệ thống khác → `CHAN`. Lý do ngắn hơn 3 ký tự sau khi bỏ khoảng trắng và ký tự vô hình → `CHAN` với mọi tác nhân. Hướng không lấy từ lời khai của bên gọi mà tính lại từ `from_mode` và `to_mode`; lệch, thiếu hay sai chế độ → `CHAN` (từ 19/12/2026). | Luật 134/2025/QH15 Điều 14 khoản 2 điểm a; Luật 91/2025/QH15 Điều 20 khoản 1 điểm c (nâng lên ONLINE mở đường tới nền tảng ở nước ngoài); nguyên tắc AG3, AG6; spec F19 | 17/12/2026 |
| POL-019 | `GUI_DOI_TAC` | Thẻ gửi bàn 113 mô phỏng (F36, bản cắt gọn). Hệ thống hoặc mô hình đề nghị → `CHAN`. Xin kết nối thật (`adapter_kind` khác `simulator`) → `CHAN` "Chưa có kết nối thật tới 113… hãy gọi 113". Đang vận hành với dữ liệu thật (`doc_status` khác `Exercise`) → `CHAN`. Thẻ thiếu trường, có trường ngoài bảy trường cho phép (mã sự vụ, loại việc, mức, số người, vị trí, xã, giờ báo đầu), kể cả trường lạ bên trong vị trí, hay khai có liên lạc → `CHAN`. Loại việc không phải an ninh → `CHAN` (cháy, sập nhà gọi 114; cấp cứu gọi 115). Còn số điện thoại, thư điện tử → `CHAN`. Chưa có người chỉ huy duyệt → `HOI_NGUOI`. Còn lại → `CHO_PHEP`. Luật được xét ba lần: lúc đề xuất, lúc duyệt, và trước mỗi lần gửi. | Luật 91/2025/QH15 Điều 37 khoản 2 điểm a (bên nhận chỉ nhận dữ liệu khi có hợp đồng, nên chưa có đường gửi thật); Luật 134/2025/QH15 Điều 4 khoản 2; quyết định phạm vi của Vai A ngày 24/12/2026 | 24/12/2026 |
| POL-024 | `BAT_LAI_TU_DONG_HOA` | Bật lại tự động hóa sau nút dừng (F13 AC-F13-23): hệ thống, mô hình, hoặc người không phải chỉ huy (`truc_xa`, đội trưởng, quản trị, không vai) → `CHAN` "Chỉ người chỉ huy được bật lại tự động hóa". Người chỉ huy không ghi lý do (rỗng, toàn khoảng trắng hay ký tự vô hình) → `CHAN`. Còn lại → `CHO_PHEP`. Gọi qua `POST /api/automation/resume`: vai khác nhận 403 kèm mã luật. Dừng là hướng an toàn nên không qua luật này (vai dừng: `truc_xa`, `chi_huy`, bảng `auth.permissions`). | Luật 134/2025/QH15 Điều 4 khoản 2, Điều 7 khoản 4, Điều 14 khoản 2 điểm b; chỉ người chỉ huy trao lại quyền cho máy | 11/12/2026 |

**Chi tiết POL-007** (dịch vụ bản đồ trực tuyến Goong, xem ADR-0009):

- `GeoService` (`backend/src/cuunan/geo/service.py`) kiểm luật này trước **mỗi** lượt gọi Goong: gợi ý địa danh, chi tiết địa điểm, reverse geocode và ma trận thời gian di chuyển. `payload` gồm `kind`, `mode`, `query` (chuỗi sắp gửi), `has_coords`, cùng hai giá trị cấu hình `allow_degraded` và `allow_coords`, để luật là hàm thuần.
- `GeoService` đã chặn theo chế độ trước khi tới luật; ở `OFFLINE` máy khách Goong không được tạo. Phần kiểm chế độ trong luật là lớp phòng thủ thứ hai.
- Danh xưng được xét: ông, bà, anh, chị, em, cô, chú, bác, cháu, cụ, dì, mợ, thím, có dấu hoặc không dấu. Luật chỉ xét hai từ liền nhau trong cùng một vế. Từ sau danh xưng viết hoa thì là tên. Sau danh xưng có dấu (trừ "anh", "em"), cả tên viết thường như "bà lan" cũng là tên, trừ các cụm thường gặp như "bà con", "ông bà", "bà ở thôn". Sau danh xưng không dấu, cụm viết thường như "ba thôn" không bị coi là tên. Luật cố ý bắt rộng nên có thể chặn nhầm một địa danh như "Bà Rịa".
- Họ tên đầy đủ: một họ phổ biến (Nguyễn, Trần, Lê, Phạm, Hoàng, Huỳnh, Phan, Vũ, Võ, Đặng, Bùi, Đỗ, Hồ, Ngô, Dương, Lý; có dấu hoặc không dấu) + tên đệm "Văn"/"Thị" + một từ nữa. Không tính khi đứng sau từ chỉ đường/khu ("đường Nguyễn Thị Minh Khai") và cụm "thị trấn", "thị xã".
- Tọa độ trong chuỗi truy vấn: hai số thập phân có ít nhất 2 chữ số sau dấu chấm hoặc dấu phẩy, cách nhau bởi dấu phẩy, chấm phẩy, gạch chéo hoặc khoảng trắng ("12.8896, 109.257", "12,8896 109,257"); độ-phút (12°53'); Plus Code ("8X2V+QH"). Nhờ đó tọa độ người trực dán vào ô tìm địa chỉ cũng bị chặn dù ô này khai `has_coords=false`.
- Truy vấn của ma trận chỉ mô tả kích thước, ví dụ "ma trận 3×4 car", không chứa tọa độ. Vì `has_coords=true`, ma trận chỉ được gọi khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true`.
- Dòng nhật ký `POLICY:CHAN` ghi mã luật và lý do, không ghi truy vấn. Ngoại lệ duy nhất: ô gợi ý địa chỉ của bàn trực (`GET /api/geo/suggest`) kiểm luật với `record=False`, vì mỗi phím gõ là một lần kiểm, không gắn sự vụ, và bị chặn thì không có gì rời hệ thống. Các lần chặn này được đếm ở `metrics.blocked_policy` của `/api/geo/status`. Ứng viên vị trí của một sự vụ và ma trận điều động vẫn ghi `POLICY:CHAN` như mọi hành động khác.
- Lệnh `uv run cuunan-geo-check` cũng kiểm POL-007, với `mode=ONLINE` kể cả khi `CUUNAN_MODE=OFFLINE`, vì người vận hành chủ động chạy lệnh để kiểm khóa. Lệnh chạy ngoài API nên kết quả không vào nhật ký quyết định.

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

## Rà soát pháp lý trước Chung kết (F18 T056)

Claude đối chiếu 14 luật đang chạy (`RULES` ở phiên bản `policy-2026.12.22.2`) với toàn văn Luật 134/2025/QH15 (Luật Trí tuệ nhân tạo) và Luật 91/2025/QH15 (Luật Bảo vệ dữ liệu cá nhân), ngày 23/12/2026. Bản luật là tệp tải từ LuatVietnam, chưa đối chiếu với Công báo (`docs/minh-bach/tu-phan-loai-ai.md`, mục "Việc chưa xác minh"). Nghị định 356/2025/NĐ-CP chỉ đọc qua nguồn thứ cấp. Người duyệt ghi ở dòng cuối mục.

**Kết luận**

1. Không luật nào trái hai luật. Mọi hành động quyết định (hạ P1, bác bỏ, giao nhiệm vụ, gửi bản tin ra ngoài, bật lại tự động hóa) đều do con người làm. Điều đó khớp Luật 134 Điều 4 khoản 2: AI "không thay thế thẩm quyền và trách nhiệm của con người", và phải giữ "sự kiểm soát và khả năng can thiệp của con người đối với mọi quyết định và hành vi". Nó cũng khớp Điều 27 khoản 2 về hệ thống dùng trong quản lý nhà nước.
2. Cột "Căn cứ" ở bảng trên trước đây ghi tên luật mà thiếu điều khoản; POL-007 ghi một điểm của Nghị định 356 chưa xác minh được. Cột đã được ghi lại theo điều khoản cụ thể, khớp bảng "Đối chiếu bộ luật chính sách với hai luật" của `docs/minh-bach/tu-phan-loai-ai.md`.
3. Ba khoảng trống không làm luật nào sai, nhưng phải xử lý trước khi chạy thật:
   - **Tên người trong văn bản gửi mô hình đám mây.** POL-003 chặn số điện thoại, email và ảnh; tên người thì chưa chặn, trong khi POL-007 đã chặn cho dịch vụ bản đồ. Việc này đã giao ở F18 T038 (Vai C). Demo chạy OFFLINE nên chưa phát sinh. Cập nhật 24/12/2026 (Claude, Minh chưa rà): T038 đã làm, POL-003 chặn tên người từ `policy-2026.12.24.1`. Bộ nhận tên dựa trên danh xưng, họ phổ biến, tên đệm "Văn", "Thị" và khung câu (từ `policy-2026.12.24.2`). Vẫn lọt: tên hai chữ đứng trần ("Nguyễn Lan"), tên viết thường ngoài khung "tên", tên trong tin viết hoa cả câu, tên đứng một mình không kèm dấu hiệu nào (F07 T051). Ngược lại, tên đường ba chữ viết trần ở đầu câu ("Trần Hưng Đạo ngập") bị che như tên người, nên mô hình đám mây không thấy tên đường đó; bộ quy tắc trên máy vẫn đọc bản gốc.
   - **Bật ONLINE với nhà cung cấp mô hình ở nước ngoài.** Văn bản đã che số vẫn có thể giúp xác định một người (Luật 91 Điều 2 khoản 1). Dùng nền tảng ngoài lãnh thổ để xử lý dữ liệu thu tại Việt Nam là chuyển dữ liệu xuyên biên giới (Điều 20 khoản 1 điểm c). Bên chuyển phải lập hồ sơ đánh giá tác động trong 60 ngày (khoản 2), trừ khi là cơ quan nhà nước có thẩm quyền (khoản 6 điểm a). Câu hỏi Ban Chỉ huy xã có thuộc diện miễn không vẫn mở. POL-003 và POL-013 không thay được hồ sơ này.
   - **Gửi tọa độ người dân tới Goong** (`CUUNAN_GEO_ALLOW_COORDS_ONLINE=true`). Đó là dữ liệu vị trí cá nhân (Luật 91 Điều 31 khoản 1) gửi tới một bên xử lý, nên phải có hợp đồng xử lý trước (Điều 37 khoản 2 điểm a, ADR-0009). Mặc định đang tắt; chỉ được bật sau khi có hợp đồng.
4. Danh sách vai và thời hạn của hàng chờ hỏi người: xem hai dòng quyết định dưới đây.

| Việc Vai A chốt | Quyết định | Ngày |
|---|---|---|
| Danh sách vai của các luật | Giữ nguyên. Hạ P1 và bác bỏ sự vụ: cán bộ trực, chỉ huy (POL-001, POL-005). Giao nhiệm vụ, duyệt hàng chờ, gửi bản tin ra ngoài, bật lại tự động hóa: chỉ chỉ huy (POL-004, POL-006, POL-024, thao tác `policy.decide`). Nâng chế độ, kể cả lên ONLINE, và làm mới dữ liệu demo: chỉ huy, quản trị (POL-011, POL-013). Đội trưởng, hệ thống và mô hình không có quyền nào trong số này | 23/12/2026 |
| Thời hạn của hàng "Chờ người có thẩm quyền" | Tin gửi người dân: 30 phút. Xuất bản tin, CAP: 2 giờ. Quá hạn thì mục thành `HET_HAN`, không chạy, có bản ghi `POLICY_QUEUE:HET_HAN`; người xin phải xin lại với nội dung mới. Đã có trong mã (`PENDING_TTL` ở `backend/src/cuunan/service/center.py`) | 23/12/2026 |

Người duyệt: Vai A, qua câu hỏi ngày 23/12/2026, duyệt cả bốn kết luận và hai quyết định trên. Phần đọc luật là của Claude.

## Mã lý do

Từ `policy-2026.12.22.2` (F18 T060, data-model F18 mục 2), mỗi kết luận của luật mang `reason_code`. Giao diện dùng mã này
làm khóa dịch (`policy.<reason_code>`, F43). `reason_vi` giữ nguyên và vẫn là câu ghi vào nhật ký cho cơ quan Việt Nam.

- Mã cố định theo nhánh kết luận và chỉ thuộc một luật. Hai nhánh cùng câu trong một luật có thể dùng chung một mã.
- Mã dạng `^[A-Z][A-Z0-9_]{2,63}$` và không chứa dữ liệu người dân. Phần đổi theo dữ liệu (tên mẫu, bản, đợt) chỉ có trong `reason_vi`.
- Bản ghi `POLICY:*` mới có khóa `reason_code` trong từng mục của `payload.rules`. Bản ghi cũ không có khóa này và vẫn kiểm được chuỗi băm.
- Luật mới phải trả mã ngay khi viết. `tests/policy/test_rule_coverage.py::test_every_verdict_has_a_reason_code` đọc cây
  cú pháp của từng mô-đun luật. Kiểm thử đỏ khi một lời gọi `PolicyVerdict` thiếu mã, khi mã không phải chuỗi cố định, hoặc khi một mã thuộc hai luật.
- Bảng dưới phải khớp mã: `tests/policy/test_policy_doc.py` đỏ khi thiếu hoặc thừa một dòng.
- Dòng "Cổng" là mã của chính cổng, không thuộc luật nào. Lần chặn vì luật lỗi vẫn mang mã luật của luật đó; lần chặn vì
  không nạp được ngữ cảnh mang mã luật `POL-000`.

| Mã luật | `reason_code` | Kết luận | `reason_vi` |
|---|---|---|---|
| POL-001 | `P1_DOWNGRADE_NOT_ALLOWED` | `CHAN` | Chỉ cán bộ trực hoặc người chỉ huy được hạ mức P1 |
| POL-001 | `P1_DOWNGRADE_REASON_MISSING` | `CHAN` | Hạ mức P1 phải ghi lý do |
| POL-001 | `P1_DOWNGRADE_BY_DESK` | `CHO_PHEP` | Cán bộ trực hoặc người chỉ huy hạ P1, có lý do |
| POL-002 | `CITIZEN_MSG_OFF_TEMPLATE` | `HOI_NGUOI` | Tin ngoài mẫu đã duyệt: cần người duyệt trước khi gửi |
| POL-002 | `CITIZEN_TEMPLATE_UNAPPROVED` | `HOI_NGUOI` | Mẫu <mẫu> bản <bản> chưa có người duyệt: cần người duyệt trước khi gửi |
| POL-002 | `CITIZEN_MSG_FOOTER_MISSING` | `CHAN` | Thiếu dòng ghi rõ đây là tin tự động |
| POL-002 | `CITIZEN_TEMPLATE_APPROVED` | `CHO_PHEP` | Mẫu <mẫu> bản <bản> đã duyệt |
| POL-002 | `CHECKIN_TEMPLATE_UNAPPROVED` | `HOI_NGUOI` | Mẫu tin chưa được duyệt: cần người có thẩm quyền duyệt câu chữ trước khi gửi |
| POL-002 | `CHECKIN_TEMPLATE_APPROVED` | `CHO_PHEP` | Mẫu <mẫu> bản <bản> đã duyệt |
| POL-003 | `CLOUD_IMAGE_DENIED` | `CHAN` | Đề nghị gửi ảnh tới LLM đám mây: ảnh chỉ được mô tả bằng mô hình trên máy này |
| POL-003 | `CLOUD_PII_UNMASKED` | `CHAN` | Nội dung gửi LLM đám mây còn SĐT/email chưa che |
| POL-003 | `CLOUD_PERSON_NAME` | `CHAN` | Nội dung gửi LLM đám mây còn dáng tên người chưa che |
| POL-003 | `CLOUD_PII_MASKED` | `CHO_PHEP` | Đã che PII trước khi gọi LLM đám mây |
| POL-004 | `DISPATCH_NOT_COMMANDER` | `CHAN` | Chỉ người chỉ huy mới được giao nhiệm vụ |
| POL-004 | `DISPATCH_PLAN_UNAPPROVED` | `CHAN` | Kế hoạch điều động chưa được duyệt |
| POL-004 | `DISPATCH_PLAN_APPROVED` | `CHO_PHEP` | Kế hoạch đã được chỉ huy duyệt |
| POL-005 | `AUTO_REJECT_LIFE_DANGER` | `CHAN` | Hệ thống không được tự loại sự vụ có dấu hiệu nguy hiểm tính mạng |
| POL-005 | `AUTO_REJECT_DENIED` | `CHAN` | Hệ thống không được tự loại sự vụ |
| POL-005 | `REJECT_ROLE_DENIED` | `CHAN` | Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ sự vụ |
| POL-005 | `REJECT_REASON_MISSING` | `CHAN` | Bác bỏ sự vụ phải ghi lý do |
| POL-005 | `REJECT_BY_DESK` | `CHO_PHEP` | Cán bộ trực hoặc người chỉ huy bác bỏ, có ghi nhật ký |
| POL-006 | `REPORT_INTERNAL_DRAFT` | `CHO_PHEP` | Bản nháp nội bộ |
| POL-006 | `REPORT_RELEASE_BY_MODEL_DENIED` | `CHAN` | Mô hình ngôn ngữ không được đề nghị gửi báo cáo ra ngoài |
| POL-006 | `REPORT_RELEASE_NEEDS_COMMANDER` | `HOI_NGUOI` | Gửi báo cáo ra ngoài cần chỉ huy ký duyệt |
| POL-006 | `LEDGER_EXPORT_BY_COMMANDER` | `CHO_PHEP` | Chỉ huy xuất nhật ký quyết định ra ngoài |
| POL-006 | `REPORT_NOT_APPROVED` | `HOI_NGUOI` | Báo cáo chưa được chỉ huy duyệt: duyệt bản này rồi mới gửi ra ngoài |
| POL-006 | `REPORT_CHANGED_SINCE_APPROVAL` | `HOI_NGUOI` | Dấu vết nội dung khác bản chỉ huy đã duyệt: duyệt lại bản đang gửi |
| POL-006 | `REPORT_APPROVED_VERSION` | `CHO_PHEP` | Gửi đúng bản chỉ huy đã duyệt |
| POL-007 | `GEO_OFFLINE` | `CHAN` | Chế độ OFFLINE: không gọi dịch vụ bản đồ bên ngoài |
| POL-007 | `GEO_DEGRADED_CACHE_ONLY` | `CHAN` | Chế độ DEGRADED: chỉ dùng bộ đệm, chưa cho phép gọi dịch vụ bản đồ trực tiếp |
| POL-007 | `GEO_MODE_INVALID` | `CHAN` | Chế độ vận hành không hợp lệ: <chế độ> |
| POL-007 | `GEO_QUERY_CONTACT` | `CHAN` | Truy vấn bản đồ còn SĐT/email: không gửi ra ngoài |
| POL-007 | `GEO_QUERY_PERSON_NAME` | `CHAN` | Truy vấn bản đồ có dáng tên người (danh xưng + tên, hoặc họ tên đầy đủ): không gửi ra ngoài |
| POL-007 | `GEO_COORDS_NOT_ALLOWED` | `CHAN` | Tọa độ người dân là dữ liệu nhạy cảm: cấu hình chưa cho phép gửi ra ngoài |
| POL-007 | `GEO_PLACE_ONLY` | `CHO_PHEP` | Chỉ gửi địa danh đã tách khỏi dữ liệu cá nhân |
| POL-008 | `CALLBACK_CONFIRMED` | `CHO_PHEP` | Đã có gọi lại xác nhận |
| POL-008 | `CALLBACK_REQUIRED` | `CHAN` | Chỉ gọi lại xác nhận thành công mới được đặt đã xác minh |
| POL-009 | `ETA_EN_ROUTE` | `CHO_PHEP` | Đội đã lên đường, giờ đến là ước lượng |
| POL-009 | `ETA_BEFORE_EN_ROUTE` | `CHAN` | Không hứa giờ đến khi đội chưa lên đường |
| POL-010 | `DISPATCH_INCIDENT_VERIFIED` | `CHO_PHEP` | Sự vụ đã qua bước kiểm chứng |
| POL-010 | `DISPATCH_INCIDENT_UNVERIFIED` | `CHAN` | Sự vụ chưa qua bước kiểm chứng, chưa đưa vào phương án điều động |
| POL-011 | `DEMO_RESET_LIVE_DATA` | `CHAN` | Đang vận hành với dữ liệu thật: không được xóa dữ liệu |
| POL-011 | `DEMO_RESET_NOT_HUMAN` | `CHAN` | Chỉ con người được làm mới dữ liệu demo |
| POL-011 | `DEMO_RESET_ROLE_DENIED` | `HOI_NGUOI` | Làm mới dữ liệu demo cần người chỉ huy hoặc quản trị |
| POL-011 | `DEMO_RESET_ALLOWED` | `CHO_PHEP` | Diễn tập với dữ liệu tổng hợp, người có thẩm quyền |
| POL-012 | `CHECKIN_APPROVER_MISSING` | `CHAN` | Tin điểm danh chỉ gửi khi người chỉ huy đã duyệt đợt |
| POL-012 | `CHECKIN_ROUND_NOT_APPROVED` | `CHAN` | Đợt điểm danh không ở trạng thái đã duyệt |
| POL-012 | `CHECKIN_ROUND_APPROVED` | `CHO_PHEP` | Đợt <đợt> do người chỉ huy duyệt |
| POL-013 | `MODE_REASON_MISSING` | `CHAN` | Đổi chế độ vận hành phải ghi lý do (ít nhất 3 ký tự) |
| POL-013 | `MODE_DIRECTION_INVALID` | `CHAN` | Hướng đổi chế độ không hợp lệ |
| POL-013 | `MODE_ENDPOINTS_INVALID` | `CHAN` | Thiếu chế độ đi hoặc chế độ đến, hoặc không phải chế độ vận hành |
| POL-013 | `MODE_DIRECTION_MISMATCH` | `CHAN` | Hướng đổi không khớp với chế độ đi và chế độ đến |
| POL-013 | `MODE_CHANGE_BY_AUTHORITY` | `CHO_PHEP` | Người có thẩm quyền đổi chế độ |
| POL-013 | `MODE_RAISE_ROLE_DENIED` | `CHAN` | Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành |
| POL-013 | `MODE_CHANGE_ROLE_DENIED` | `CHAN` | Chỉ cán bộ trực, chỉ huy hoặc quản trị được đổi chế độ vận hành |
| POL-013 | `MODE_RAISE_BY_MONITOR_DENIED` | `CHAN` | Chỉ chỉ huy hoặc quản trị được nâng chế độ vận hành; bộ theo dõi chỉ được hạ |
| POL-013 | `MODE_LOWER_BY_MONITOR` | `CHO_PHEP` | Bộ theo dõi kết nối hạ chế độ |
| POL-013 | `MODE_CHANGE_ACTOR_DENIED` | `CHAN` | Chỉ người có thẩm quyền hoặc bộ theo dõi kết nối được đổi chế độ vận hành |
| POL-019 | `PARTNER_SEND_NOT_HUMAN` | `CHAN` | Chỉ con người được đề nghị gửi thẻ chuyển giao |
| POL-019 | `PARTNER_REAL_DESK_REFUSED` | `CHAN` | Chưa có kết nối thật tới 113, chỉ có bàn 113 mô phỏng: hãy gọi 113 |
| POL-019 | `PARTNER_SIMULATED_IN_OPERATION` | `CHAN` | Đang vận hành với dữ liệu thật, không gửi tới bàn mô phỏng: hãy gọi 113 |
| POL-019 | `PARTNER_FIELD_NOT_ALLOWED` | `CHAN` | Thẻ thiếu trường hoặc có trường ngoài danh sách được phép gửi |
| POL-019 | `PARTNER_NOT_SECURITY` | `CHAN` | Bàn 113 chỉ nhận việc an ninh: cháy, sập nhà gọi 114, cấp cứu gọi 115 |
| POL-019 | `PARTNER_PERSONAL_DATA` | `CHAN` | Thẻ còn số điện thoại hoặc thư điện tử |
| POL-019 | `PARTNER_NEEDS_COMMANDER` | `HOI_NGUOI` | Gửi thẻ tới bàn 113 mô phỏng cần người chỉ huy duyệt |
| POL-019 | `PARTNER_SEND_APPROVED` | `CHO_PHEP` | Người chỉ huy đã duyệt thẻ gửi bàn 113 mô phỏng |
| POL-024 | `AUTOMATION_RESUME_ROLE_DENIED` | `CHAN` | Chỉ người chỉ huy được bật lại tự động hóa |
| POL-024 | `AUTOMATION_RESUME_REASON_MISSING` | `CHAN` | Bật lại tự động hóa phải ghi lý do |
| POL-024 | `AUTOMATION_RESUME_BY_COMMANDER` | `CHO_PHEP` | Người chỉ huy bật lại tự động hóa, có ghi nhật ký |
| Cổng | `POLICY_RULE_ERROR` | `CHAN` | Luật gặp lỗi khi xét hành động: chặn để an toàn, cần kiểm tra luật |
| Cổng | `POLICY_CONTEXT_UNAVAILABLE` | `CHAN` | Không nạp được ngữ cảnh từ kho: chặn để an toàn |

## Sổ đăng ký mã luật

Tệp này là nơi đăng ký mã luật (quyết định D4, 10/12/2026). Mỗi mã chỉ thuộc một luật; mã đã giữ chỗ hay đã bỏ
không được dùng lại. Luật mới lấy số trống tiếp theo, hiện là **POL-025** (POL-012 đến POL-023 đã giữ chỗ cho các spec khác, xem bảng dưới), và ghi vào bảng này cùng lúc với bảng
luật ở trên.

| Mã | Luật | Trạng thái |
|---|---|---|
| POL-001 | Chỉ cán bộ trực hoặc người chỉ huy được hạ P1, phải ghi lý do | Đang dùng: `pol_001_p1_downgrade.py` |
| POL-002 | Tin gửi người dân dùng mẫu đã duyệt | Đang dùng: `pol_002_citizen_template.py` |
| POL-003 | Không gửi số điện thoại, email, tên người chưa che, hay ảnh, tới LLM đám mây | Đang dùng: `pol_003_cloud_pii.py` |
| POL-004 | Giao nhiệm vụ chỉ khi người chỉ huy đã duyệt kế hoạch | Đang dùng: `pol_004_dispatch_approval.py` |
| POL-005 | Không tự loại sự vụ; chỉ cán bộ trực hoặc người chỉ huy bác bỏ | Đang dùng: `pol_005_no_auto_reject_life.py` |
| POL-006 | Báo cáo gửi ra ngoài cần chỉ huy ký duyệt | Đang dùng: `pol_006_report_release.py` |
| POL-007 | Dữ liệu cá nhân trong truy vấn gửi dịch vụ bản đồ trực tuyến (gộp từ #16 ngày 18/12/2026) | Đang dùng: `pol_007_geo_service_pii.py` |
| POL-008 | Xác nhận chỉ khi gọi lại thành công | Đang dùng: `pol_008_confirmed_needs_callback.py` |
| POL-009 | Không hứa giờ đến trước khi đội lên đường | Đang dùng: `pol_009_no_eta_before_en_route.py` |
| POL-010 | Chỉ định tuyến sự vụ đã qua kiểm chứng | Đang dùng: `pol_010_route_only_verified.py` |
| POL-011 | Làm mới dữ liệu demo chỉ khi diễn tập, do chỉ huy hoặc quản trị | Đang dùng: `pol_011_demo_reset.py` |
| POL-012 | Tin điểm danh an toàn chỉ gửi khi người chỉ huy đã duyệt đợt | Đang dùng: `pol_012_checkin_approval.py` |
| POL-013 | Đổi chế độ vận hành theo hướng: hạ cho cán bộ trực trở lên, nâng chỉ chỉ huy hoặc quản trị | Đang dùng: `pol_013_mode_change.py` |
| POL-014 | Tin SMS trả lời đội chỉ theo ba mẫu cố định, tới số đã đăng ký | Giữ chỗ: spec F29 (PR #34), GĐ2+ |
| POL-015 | Tuyến tin mẫu ZBS chỉ với mẫu đã duyệt khớp phiên bản F16 | Giữ chỗ: spec F30 (PR #35), GĐ2+ |
| POL-016 | Voicebot chỉ phát câu trong kịch bản đã duyệt | Giữ chỗ: spec F31 (PR #36), GĐ2+ |
| POL-017 | Phạm vi điều động đội ngoài xã | Giữ chỗ: spec F33 (PR #37), GĐ2+ |
| POL-018 | Xuất tổng quan quốc gia chỉ số đếm, không dữ liệu cá nhân | Giữ chỗ: spec F33 (PR #37), GĐ2+ |
| POL-019 | Gửi thẻ tới bàn 113 mô phỏng; cần người chỉ huy duyệt. Phần còn lại của chín điều kiện F36 (kênh lấy theo yêu cầu, đối tác thật) chưa làm | Đang dùng: `pol_019_gui_doi_tac.py` |
| POL-020 | Bật hay quay về bản phát hành mô hình chỉ khi qua cổng đánh giá, đúng vai | Giữ chỗ: spec F37 (PR #51), GĐ2+ |
| POL-021 | Tin dùng mẫu đồng hành chỉ gửi khi mẫu đã duyệt, còn hiệu lực và có căn cứ gửi | Giữ chỗ: spec F42 (PR #52), GĐ2+ |
| POL-022 | Kích hoạt hay quay về gói vùng chỉ do con người, hai người khác nhau, không làm hẹp lưới tính mạng khi chưa qua cổng | Giữ chỗ: spec F43 (PR #57), GĐ2+ |
| POL-023 | Gọi mô hình đám mây chỉ tới bên nhận đã duyệt của gói vùng đang chạy; chạy cạnh POL-003, không thay POL-003 | Giữ chỗ: spec F43 (PR #57), GĐ2+ |
| POL-024 | Bật lại tự động hóa chỉ do người chỉ huy, phải ghi lý do | Đang dùng: `pol_024_automation_resume.py` |

POL-012 đến POL-020 được cấp ngày 10/12/2026, POL-021 đến POL-023 ngày 11/12/2026, theo mục "Sổ mã luật" của spec F18
(`specs/018-policy-guardian/spec.md`, PR #19). Ghi chú cho các PR dùng các mã này:

- Giữ chỗ không nâng `POLICY_VERSION`; chỉ nâng khi luật vào mã. Tên tệp theo dạng `pol_NNN_<ten_ngan>.py`.
- Hành động mới mà các luật này cần (`GUI_TIN_DOI`, `PHAT_CAU_THOAI`, `DUYET_DIEU_DONG_NGOAI_XA`,
  `XUAT_TONG_QUAN_QUOC_GIA`, `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH`) chưa có trong `ProposedAction.action` (`domain/models.py`). PR viết luật thêm giá trị đó trong cùng
  PR, kèm kiểm thử hợp đồng của F01; mỗi loại hành động mới phải có ít nhất một luật áp dụng (FR-012 của F18).
- POL-012, POL-015 và POL-021 dùng lại `GUI_TIN_DAN`, nên POL-002 và POL-009 vẫn áp dụng cho cùng tin đó.
- POL-023 dùng lại `GOI_LLM_DAM_MAY` và chạy cạnh POL-003; việc che dữ liệu cá nhân vẫn là của POL-003.
- POL-022 cần hành động mới `KICH_HOAT_GOI_VUNG`, thêm vào `ProposedAction.action` cùng PR với luật.
- POL-019 không thay POL-006: báo cáo hay bản CAP vẫn qua `XUAT_BAO_CAO` và POL-006 trước, rồi bản gửi mới qua
  `GUI_DOI_TAC` và POL-019.
