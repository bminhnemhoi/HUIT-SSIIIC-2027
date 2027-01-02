# Kế hoạch triển khai (Implementation Plan): F43 — Bản địa hóa cho ASEAN

**Nhánh**: `spec/F43-asean-localisation` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo `docs/tong-the/06-phan-cong.md`: Tiến, hỗ trợ Luân

**Đầu vào**: `specs/043-asean-localisation/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết mức và phân
công), ADR-0006 (offline-first), ADR-0007 (giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 2.6, 10.7, 11.1; `docs/tong-the/05-lo-trinh.md`,
`docs/tong-the/06-phan-cong.md`, `docs/tong-the/07-cau-hoi-mo.md` (PR #22); spec F01, F02, F18 (PR #17, #18, #19), F05 (PR #23), F16 (PR #24),
F17 (PR #9), F26 (PR #11), F35 (PR #39), F36 (PR #44), F37 (PR #51), F41 (PR #33), F42 (PR #52), F06, F07, F08, F09, F11, F12, F24, F28 (PR #20);
tài liệu hiện hành của next-intl, phonenumbers, Babel; đặc tả CAP 1.2 (nhiều khối `<info>` theo ngôn ngữ), tra ngày 10/12/2026

**Đối chiếu mã**: commit `8f7b37a` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F43 thêm gói `backend/src/cuunan/locale/`, lệnh `cuunan-locale`, thư mục gói `data/locales/`, ba màn quản trị trong
`web/src/app/(console)/quan-tri/goi-vung/`, và lớp chuỗi giao diện bằng next-intl. Nguyên tắc chung: mọi thứ đổi theo nước hay ngôn ngữ nằm trong
một gói có mã băm và người duyệt; lược đồ, máy trạng thái, luật xếp mức và luật chính sách không đổi theo nước. Có năm phần:

1. **Định dạng gói và bộ nạp**: 19 loại thành phần (research.md R-02), mỗi thành phần một tệp JSON có mã băm; bộ nạp kiểm lược đồ, mã băm, an toàn
   của biểu thức chính quy, độ dài tin nhắn ngắn, dòng cuối của mẫu, giấy phép tệp dữ liệu, rồi dựng một `LocaleRuntime` bất biến. Mỗi tin giữ ảnh
   của gói lấy lúc bắt đầu xử lý; mỗi bản ghi nhật ký mang mã ngắn của gói.
2. **Tách gói Việt Nam không đổi hành vi**: công cụ sinh gói `VN` từ đúng hằng số đang có; ba lớp đối chiếu (từng thành phần bằng hằng số; phát
   lại S1 so từng quyết định bằng cờ `--dump-decisions`; bộ hồi quy của F24); chỉ khi xanh mới xóa hằng số trong một commit riêng. Nới quy tắc che
   số điện thoại đi sau, đo riêng.
3. **Khung đa ngôn ngữ**: chuỗi giao diện bằng next-intl (không định tuyến theo ngôn ngữ, chép từ gói lúc dựng); mẫu tin theo ngôn ngữ đã lưu của
   khóa liên lạc, rơi về ngôn ngữ mặc định đã duyệt, không dịch máy; độ dài tin nhắn ngắn theo bảng mã; CAP một khối `<info>` mỗi ngôn ngữ; báo
   cáo theo ngôn ngữ người xuất; giờ theo múi giờ của tỉnh của sự vụ. Lưới an toàn chạy bảng từ khóa của mọi ngôn ngữ và lấy hợp.
4. **Kích hoạt có điều kiện và luật dữ liệu**: đối tác bản địa duyệt từng thành phần gắn mã băm; cổng theo ngôn ngữ với ba ngưỡng cứng; kích hoạt là
   `ProposedAction` qua luật mới, cần quản trị thứ hai, chạy hai pha, quay về được; thu hồi duyệt không bao giờ gỡ bảng từ khóa tính mạng. Luật dữ
   liệu của gói chặn lời gọi mô hình đám mây trước khi gửi, ở đúng chỗ POL-003 đang kiểm; luật lưu trong nước kiểm lúc khởi động.
5. **Gói thử, gói mô phỏng và thí điểm**: gói `XA` (hai ngôn ngữ giả, mọi giá trị khác Việt Nam) bắt chỗ viết cứng từ đợt 1; gói Indonesia mô phỏng
   chỉ chạy ở phòng diễn tập; thí điểm thật thay gói mô phỏng bằng gói của đối tác.

Mọi việc thuộc GĐ2+: đợt 1 (tách gói `VN`, khung đa ngôn ngữ, 75 việc), đợt 2 (kích hoạt, luật dữ liệu, số khẩn cấp, gói `ID` mô phỏng, 58 việc),
đợt 3 (thí điểm với đối tác, 5 việc). Không việc nào ở GĐ0, GĐ1.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2 đã có (`backend/pyproject.toml:8-19`); thêm phonenumbers, babel, tzdata
(`backend/`) và next-intl (`web/`) theo bảng CC-09. Dùng lại: `normalize_for_match`, `redact_phones` của F06; `analyse` của F07; `AdminResolver`
của F08; bảng từ của F09; `LIFE_RULES` của F11 (không đổi); bộ mẫu của F16; `build_cap`, `sitrep_text` của F17; `PolicyEngine` của F18; bộ chạy và
`grade.py` của F24; bảng quyền của F26; bộ hồ sơ minh bạch của F28; chế độ diễn tập của F35; bảng kê và chạy bóng của F37; hệ thiết kế của F41

**Lưu trữ (Storage)**: gói là thư mục tệp trong kho Git (`data/locales/`); khi chạy trên laptop, duyệt, kết quả cổng, kích hoạt, ngôn ngữ liên lạc
nằm trong kho bộ nhớ; khi F27 bật Postgres, sáu bảng `locale_*`, `contact_languages`, `transfer_decisions` của data-model.md mục 4. Chuỗi giao diện
chép vào `web/messages/` lúc dựng

**Kiểm thử (Testing)**: pytest trong `backend/tests/locale/`: `test_models.py`, `test_hashing.py`, `test_loader.py`, `test_regex_safety.py`,
`test_vn_pack.py`, `test_vn_replay_identity.py`, `test_ledger_locale.py`, `test_territory.py`, `test_templates_language.py`,
`test_cap_sitrep_language.py`, `test_sms_units.py`, `test_contact_language.py`, `test_no_vn_literals.py`, `test_life_floor_language.py`,
`test_multi_language_rules.py`, `test_prompt_language.py`, `test_admin_table.py`, `test_phones.py`, `test_activation_blocking.py`, `test_gate.py`,
`test_approvals.py`, `test_activation.py`, `test_pack_kind.py`, `test_revoke.py`, `test_admin_api.py`, `test_data_transfer.py`,
`test_residency.py`, `test_vn_transfer.py`, `test_privacy_notice.py`, `test_emergency_channels.py`, `test_footer.py`, `test_hardcode_sweep.py`,
`test_data_licenses.py`, `test_partner_signature.py`, `test_locale_postgres.py`, `test_locale_perf.py`; `backend/tests/policy/test_pol_locale_activation.py`,
`test_pol_data_transfer.py`. Playwright: `web/e2e/locale-pseudo.spec.ts`, `locale-format.spec.ts`, `locale-admin.spec.ts`,
`locale-call-button.spec.ts`. Bộ ca theo ngôn ngữ: `eval/cases/locale/<thẻ>/`. Gói thử `XA` ở `backend/tests/locale/fixtures/XA/`; fixture
`no_network` chặn mọi socket; mô hình giả, nên kiểm thử không cần Ollama hay mạng

**Nền tảng đích (Target Platform)**: máy chủ của bàn trực xã (Linux, Docker Compose của F27); laptop demo Windows (cần `tzdata`); trình duyệt
điện thoại phổ thông cho trang công khai

**Loại dự án (Project Type)**: web app (backend + frontend)

**Mục tiêu hiệu năng (Performance Goals)**: [Mục tiêu] thời gian xử lý một tin p95 tăng ≤ 5% sau khi tách gói `VN` (SC-007, đo ở T135); mỗi mẫu
biểu thức chính quy ≤ 50 ms trên chuỗi đối kháng 10 KB; nạp gói `VN` ≤ 2 giây trên laptop demo

**Ràng buộc (Constraints)**: phát lại S1 cho cùng từng quyết định trước và sau khi tách; không dịch máy, không đoán ngôn ngữ bằng mô hình; lưới
an toàn không bao giờ hẹp hơn hôm nay (hợp, không giao); quy tắc che số không bao giờ hẹp hơn gói `VN`; không gói `simulated` hay `test` nào chạy ở
chế độ vận hành; luật dữ liệu chặn trước khi gửi; gói nạp và kích hoạt không cần mạng

**Quy mô/Phạm vi (Scale/Scope)**: một gói vận hành (`VN`) trong đợt 1–2; một gói mô phỏng (`ID`) và một gói thử (`XA`); một gói đối tác ở đợt 3;
548 dòng mã trong `web/src` có chữ tiếng Việt cần chuyển vào tệp thông điệp (đếm bằng `rg` ngày 10/12/2026)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/nlp/normalize.py:14,19-50,53-74,95-104,131` | Mẫu số điện thoại Việt Nam, teencode, `fold`, `normalize_for_match`, `canonical_phone`, `redact_phones` | Sinh vào gói (T024); đọc gói (T026); nhận diện số dùng chung, dạng chuẩn theo gói (T071) |
| `backend/src/cuunan/extraction/rules.py:22,97,168-248,266` | `HAZARD_PATTERNS`, `VULNERABLE_PATTERNS`, bảng trích xuất, `_LIFE_WORDS`, `analyse` | Đọc gói một ngôn ngữ (T027), rồi nhiều ngôn ngữ và hợp nhất (T068) |
| `backend/src/cuunan/extraction/service.py:160-192` | `_llm_fields`: chặn OFFLINE, POL-003 qua `GOI_LLM_DAM_MAY`, gọi mô hình, nâng mô hình | Chọn lời nhắc theo ngôn ngữ (T069); luật chuyển dữ liệu và rơi về mô hình cục bộ (T102, T103); hôm nay bị chặn thì chỉ về quy tắc |
| `backend/src/cuunan/extraction/llm.py:21-23` | `PROMPT_VERSION`, lời nhắc tiếng Việt | Thuộc bản phát hành của F37; F43 chọn theo tên `extract.<thẻ>` (T069) |
| `backend/src/cuunan/fusion/dedup.py:30-47` | Bảng từ của khóa hộ (danh xưng, mốc, tên thôn, quan hệ, nhóm hộ) | Đọc `dedup_words` (T028) |
| `backend/src/cuunan/geo/admin.py:103-116,357` | `AdminResolver` trên `vietnamadminunits` | Bọc sau giao thức `AdminTree` (T029); cây chung cho gói khác (T070) |
| `backend/src/cuunan/geo/locate.py:18-19` | `_HAMLET`, `_HOUSE_NO` | Thành `address_patterns` (T029) |
| `backend/src/cuunan/domain/models.py:36-48,96,246` | `VN_LAT`, `VN_LON`, `in_vietnam`, validator của `Location`, `Team` | `in_territory` (T030) |
| `backend/src/cuunan/domain/models.py:291,298-305,319-332` | `CitizenMessage.body_vi`, `ProposedAction.action`, `DecisionLogEntry` | `language` (T054); `KICH_HOAT_GOI_VUNG` (T081); `locale_pack` (T016) |
| `backend/src/cuunan/domain/enums.py:8-14` | `Channel` | Không thêm giá trị; gói chọn kênh bật (T113) |
| `backend/src/cuunan/comms/templates.py:14,16-23,30-43` | `FOOTER` có số 112, `APPROVED_TEMPLATES`, `render` | Mẫu theo ngôn ngữ, dòng cuối có `{emergency}` (T052, T053, T112) |
| `backend/src/cuunan/policy/rules/pol_002_citizen_template.py:13-28` | POL-002: mẫu đã duyệt, có `FOOTER` | Kiểm dòng cuối của gói (T053) |
| `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py:1-3,12,16-28` | POL-003 và căn cứ pháp lý Việt Nam trong chú thích | Dùng `find_phones` (T071); căn cứ chép vào `data_rules` của gói `VN` (T024) |
| `backend/src/cuunan/policy/engine.py:19-30,64` | Đăng ký luật, `PolicyEngine.check` | Đăng ký luật kích hoạt và luật chuyển dữ liệu (T082, T102) |
| `backend/src/cuunan/ledger/ledger.py:61-82` | `append` ghi `ruleset_version`, `model_version` | Mã gói trên mọi bản ghi (T016, T032); tám hành động mới (T017) |
| `backend/src/cuunan/reports/cap.py:31,67` | `build_cap`, `language` = `vi-VN` | Một khối mỗi ngôn ngữ (T058) |
| `backend/src/cuunan/reports/sitrep.py:54-65` | `_VUL_VI`, `sitrep_text` | Chuỗi báo cáo theo ngôn ngữ người xuất (T059) |
| `backend/src/cuunan/triage/scoring.py:40,75` | `CRITERIA_VI` (chữ hiển thị), `LIFE_RULES` | `CRITERIA_VI` thành khóa (T059); `LIFE_RULES` không đổi và không vào gói |
| `backend/src/cuunan/config.py:46-58` | Nhà cung cấp mô hình, tỉnh hoạt động, tỉnh gợi ý | Thêm `LOCALE_*`, `STORAGE_REGION`, `CLOUD_PROVIDER_REGION` (T008); tỉnh vào `admin_tree` của gói `VN` (T024) |
| `backend/src/cuunan/replay/cli.py:27-32` | Cờ của `cuunan-replay` | Thêm `--locale-pack`, `--dump-decisions`, `--legacy-constants` (T031) |
| `backend/src/cuunan/api/main.py:125` | Trả `APPROVED_TEMPLATES` cho giao diện | Trả mẫu theo ngôn ngữ của gói (T053, T057) |
| `backend/pyproject.toml:24-26` | `[project.scripts]` | Thêm `cuunan-locale` (T019) |
| `web/src/app/layout.tsx:23` | `<html lang="vi">` | Theo ngôn ngữ đang chọn (T043) |
| `web/src/app/(public)/layout.tsx:12-15` | Nút "Khẩn cấp: gọi 112" luôn có `tel:112` | Số từ gói, không bấm được ở diễn tập (T114) |
| `web/src/lib/format.ts:2-13,74` | Múi giờ và định dạng Việt Nam cố định | Theo ngôn ngữ và múi giờ của sự vụ (T050) |
| `web/src/lib/vocab.ts` | Nhãn mã nghiệp vụ bằng tiếng Việt | Thành khóa `vocab.*` (T048) |
| `eval/cases/tiep-nhan.yaml` | 21 ca tiếp nhận tiếng Việt | Định dạng ca theo ngôn ngữ (T085); bộ ca `vi-VN` cho các phiên bản sau của gói `VN` |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `next-intl` | 4.17.2 | MIT | `web/` | Chuỗi giao diện, cú pháp ICU, thành phần máy chủ của Next 16 (research.md R-10) |
| `phonenumbers` | 9.0.45 | Apache-2.0 | `backend/` | Nhận diện và chuẩn hóa số của mọi nước (R-16) |
| `babel` | 2.19.0 | BSD-3-Clause | `backend/` | Ngày giờ, số theo ngôn ngữ trong báo cáo và CAP (R-11) |
| `tzdata` | theo `uv` | Apache-2.0 | `backend/` | Cơ sở dữ liệu múi giờ IANA trên Windows (R-11) |
| `pythainlp`, `PyICU` | 5.4.1, 2.17 | Apache-2.0, MIT | `backend/` | Chỉ thêm khi có đối tác dùng ngôn ngữ không có khoảng trắng (R-06); không thêm trong kế hoạch này |

Dữ liệu `cahyadsn/wilayah` (mã MIT; dữ liệu theo Kepmendagri) chỉ dùng cho gói `ID` mô phỏng sau câu hỏi Q2 (T129). `tools/check_licenses.py` quét
như hiện có; tệp dữ liệu trong gói qua kiểm giấy phép của bộ nạp (T119). Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` ở T137.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Kích hoạt cần quản trị khác người đề nghị (`backend/tests/locale/test_activation.py::test_activation_needs_second_admin`, T075); người soạn không tự duyệt thành phần (`backend/tests/locale/test_approvals.py::test_self_approval_rejected`, T074); tin cho người dân chỉ là bản mẫu đã duyệt, thiếu thì về ngôn ngữ mặc định đã duyệt (`backend/tests/locale/test_templates_language.py::test_missing_language_falls_back_and_logs`, T038); mẫu không còn bản đã duyệt thì chuyển người (`backend/tests/locale/test_revoke.py::test_template_without_approval_goes_to_human`, T077) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới từ chối khóa lạ (`backend/tests/locale/test_models.py::test_models_reject_unknown_keys`, T004); gói hỏng bị từ chối cả gói, không chạy nửa gói (`backend/tests/locale/test_loader.py::test_loader_error_codes`, `test_failed_load_keeps_current_pack`, T006); `ExtractedRequest` không đổi lược đồ ở mọi gói (`backend/tests/locale/test_life_floor_language.py::test_extracted_request_schema_unchanged`, T062) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F43 không thêm trạng thái sự vụ; tách gói không đổi một quyết định nào trên S1 (`backend/tests/locale/test_vn_replay_identity.py::test_s1_decisions_identical_legacy_vs_pack`, T021); đổi gói giữa chừng không làm một tin chạy nửa gói (T014) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | `LIFE_RULES` và trọng số không thuộc gói; bảng từ khóa đưa về cùng mã nên sàn P1 áp cho mọi ngôn ngữ (`backend/tests/locale/test_life_floor_language.py::test_life_phrase_in_pack_language_gets_p1_floor`, T062); hợp nhất lấy hợp (`backend/tests/locale/test_multi_language_rules.py::test_union_never_intersection`, T063); không có đường dịch máy (`backend/tests/locale/test_templates_language.py::test_template_render_imports_no_llm`, T038) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Kích hoạt là `ProposedAction` qua luật kích hoạt (`backend/tests/locale/test_activation_blocking.py::test_activation_blocked_lists_missing`, T072; `backend/tests/policy/test_pol_locale_activation.py`, T082) rồi người duyệt; lời gọi mô hình ra ngoài qua luật chuyển dữ liệu trước khi gửi (`backend/tests/locale/test_data_transfer.py::test_deny_blocks_before_send_no_socket`, T097); hai pha, lỗi giữ gói cũ (`backend/tests/locale/test_activation.py::test_two_phase_failure_keeps_old`, T075); chép duyệt F16 chạy một lần mỗi mã băm (T089) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mọi bản ghi mang mã gói (`backend/tests/locale/test_ledger_locale.py::test_every_entry_has_locale_pack`, T022); tám hành động mới (data-model.md mục 7, T017); bản ghi không có văn bản tin hay số (`backend/tests/locale/test_data_transfer.py::test_blocked_log_has_no_text`, T097; `backend/tests/locale/test_contact_language.py::test_contact_language_log_has_no_phone`, T041) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Gói nạp từ đĩa, cổng chạy cục bộ, kiểm thử chặn mọi socket (T097); gói mô phỏng mang nhãn ở mọi tin và màn (`backend/tests/locale/test_pack_kind.py::test_sim_label_on_messages`, T076; T096); nút gọi không bấm được ở diễn tập (`web/e2e/locale-call-button.spec.ts`, T109); mọi ngưỡng ghi `[Mục tiêu]` |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Số nước ngoài bị che và quy tắc che không hẹp hơn hôm nay (`backend/tests/locale/test_phones.py::test_foreign_number_redacted`, `test_vn_redaction_never_narrower`, T066); luật `deny` chặn trước khi gửi (T097); gói `VN` giữ đúng hành vi (`backend/tests/locale/test_vn_transfer.py::test_vn_transfer_behaviour_unchanged`, T099); ngôn ngữ liên lạc lưu theo khóa đã băm (T041) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Bảng trên: chỉ MIT, Apache-2.0, BSD-3-Clause; tệp dữ liệu của gói qua kiểm giấy phép (`backend/tests/locale/test_data_licenses.py::test_partner_data_files_need_license`, T117) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | F43 xây theo đề án mục 2.6, 10.7 của nhóm; gói mô phỏng do nhóm soạn từ dữ liệu tổng hợp; không dùng mã, tên tác tử hay thuật ngữ của công trình tham khảo; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md`, gồm phần hỗ trợ soạn gói `ID` (T137) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/043-asean-localisation/tasks.md` phủ 29/29 AC; mỗi phase có "Kiểm thử" trước "Cài đặt"; F43 không thêm việc cho mô hình ngôn ngữ, nhưng cổng của mỗi ngôn ngữ chạy bộ ca qua bộ khung của F24 (T085, T086, T087, T131) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Gói `VN` là mặc định, chuỗi tiếng Việt có dấu giữ nguyên (`backend/tests/locale/test_cap_sitrep_language.py::test_vn_sitrep_unchanged`, T039); bộ ca theo ngôn ngữ có tin không dấu, viết tắt, trộn ngôn ngữ (T087, T131) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ bốn điểm: gói chỉ chứa dữ liệu, không chứa mã chạy được (bước chuẩn
hóa lấy từ bộ cố định, mẫu qua kiểm an toàn; T011, T012, T067); `LIFE_RULES`, trọng số và lược đồ nằm ngoài gói, nên đổi gói không đổi được cách
xếp mức (T062, T063); kích hoạt và thu hồi đi qua luật chính sách và người duyệt, và bảng từ khóa tính mạng đang chạy không bao giờ bị gỡ (T082,
T084); luật dữ liệu kiểm ở đúng chỗ duy nhất gọi mô hình đám mây, có kiểm thử chặn socket chứng minh (T102, T097).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/043-asean-localisation/
├── spec.md
├── plan.md               # tệp này
├── research.md           # Phase 0: R-01 … R-28, câu hỏi Q1 … Q13
├── data-model.md         # Phase 1: hợp đồng, thay đổi ở tính năng khác, bảng, vòng đời, ánh xạ gói VN, bản ghi, cấu hình
├── quickstart.md         # Phase 1: chạy thử từng story trên máy phát triển
├── contracts/
│   ├── locale-pack.md              # thư mục gói, ví dụ, mã băm, trình tự nạp, mã lỗi
│   ├── locale-cli.md               # cuunan-locale và cờ mới của cuunan-replay
│   ├── locale-api.md               # điểm công khai và quản trị, bảng quyền, sự kiện, mã lỗi
│   ├── data-transfer.md            # luật chuyển dữ liệu, khi bị chặn, lưu trong nước, kiểm thử chặn socket
│   ├── activation-and-approval.md  # duyệt, thu hồi, điều kiện chặn, kích hoạt hai pha, quay về, cổng
│   └── multilingual-output.md      # mẫu tin, tin nhắn ngắn, CAP, báo cáo, chuỗi giao diện, chặn chuỗi viết cứng
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/locale/__init__.py
backend/src/cuunan/locale/models.py, components.py   # (mới) hợp đồng và lược đồ thành phần (T009, T011)
backend/src/cuunan/locale/hashing.py                 # (mới) JSON chuẩn hóa, mã băm (T010)
backend/src/cuunan/locale/regex_safety.py            # (mới) kiểm an toàn mẫu (T012)
backend/src/cuunan/locale/loader.py, licenses.py     # (mới) bộ nạp, kiểm giấy phép (T013, T119)
backend/src/cuunan/locale/runtime.py                 # (mới) LocaleRuntime (T014)
backend/src/cuunan/locale/roles.py                   # (mới) hằng vai tới khi F26 gộp (T018)
backend/src/cuunan/locale/cli.py                     # (mới) cuunan-locale (T019, T024, T086, T088, T089)
backend/src/cuunan/locale/extract_vn.py              # (mới) sinh gói VN từ hằng số (T024)
backend/src/cuunan/locale/normalizer.py              # (mới) bộ bước chuẩn hóa (T026, T067)
backend/src/cuunan/locale/admin_tree.py, territory.py, phones.py   # (mới) cây đơn vị, lãnh thổ, số điện thoại (T029, T070, T030, T071)
backend/src/cuunan/locale/sms.py, contact_language.py, prompts.py  # (mới) đếm tin nhắn ngắn, ngôn ngữ liên lạc, chọn lời nhắc (T055, T056, T069)
backend/src/cuunan/locale/approvals.py, activation.py, gate.py, shadow.py   # (mới) duyệt, kích hoạt, cổng, chạy bóng (T080, T083, T084, T086, T095)
backend/src/cuunan/locale/data_rules.py, channels.py, bot_language.py      # (mới) luật dữ liệu, kênh, hỏi ngôn ngữ (T101, T113, T115)
backend/src/cuunan/locale/api.py, pg_store.py        # (mới) /api/locale/*, /api/admin/locale/*; kho Postgres (T056, T057, T090, T134)
backend/src/cuunan/policy/rules/pol_locale_activation.py, pol_data_transfer.py   # (mới) hai luật (T082, T102)
backend/src/cuunan/nlp/normalize.py                  # sửa (F06): đọc gói, find_phones (T026, T071)
backend/src/cuunan/extraction/rules.py, service.py   # sửa (F07): đọc gói, nhiều ngôn ngữ, lời nhắc, luật chuyển dữ liệu (T027, T068, T069, T102, T103)
backend/src/cuunan/geo/admin.py, locate.py           # sửa (F08): AdminTree, address_patterns (T029)
backend/src/cuunan/fusion/dedup.py                   # sửa (F09): dedup_words (T028)
backend/src/cuunan/triage/scoring.py                 # sửa (F11): CRITERIA_VI thành khóa (T059)
backend/src/cuunan/comms/templates.py, models.py     # sửa (F16): mẫu theo ngôn ngữ, dòng cuối (T052, T053, T112)
backend/src/cuunan/reports/cap.py, sitrep.py         # sửa (F17): khối theo ngôn ngữ, báo cáo (T058, T059)
backend/src/cuunan/reports/transparency.py           # sửa (F28): data_rules_summary (T107)
backend/src/cuunan/policy/rules/pol_002_citizen_template.py, pol_003_cloud_pii.py, engine.py   # sửa (F18) (T053, T071, T082, T102)
backend/src/cuunan/domain/models.py                  # sửa (F01): in_territory, language, KICH_HOAT_GOI_VUNG, locale_pack (T030, T054, T081, T016)
backend/src/cuunan/ledger/ledger.py, docs/tong-the/02-kien-truc.md   # sửa (F02): mã gói, hành động mới (T016, T017, T032)
backend/src/cuunan/auth/permissions.py               # sửa (F26): vai và thao tác locale.* (T018)
backend/src/cuunan/replay/cli.py, dump.py            # sửa (F04): cờ mới (T031)
backend/src/cuunan/service/center.py                 # sửa: ảnh gói theo tin, kênh bật (T014, T113)
backend/src/cuunan/config.py, backend/env.example, backend/pyproject.toml   # sửa: khóa, phụ thuộc, lệnh (T003, T008, T019)
backend/src/cuunan/api/main.py                       # sửa: gắn bộ định tuyến, sự kiện SSE, kiểm lưu trong nước (T057, T091, T104)
backend/tests/locale/                                # (mới) kiểm thử, fixture XA, no_network, chuỗi đối kháng
backend/tests/policy/test_pol_locale_activation.py, test_pol_data_transfer.py   # (mới, T082, T102)
data/locales/VN/1/, data/locales/ID/sim-1/           # (mới) gói VN, gói ID mô phỏng (T025, T126–T129)
data/scenarios/S-ID-sim-01/                          # (mới) kịch bản tiếng Indonesia (T130)
eval/cases/locale/                                   # (mới) bộ ca theo ngôn ngữ (T087, T131)
eval/provider.py, eval/grade.py                      # sửa (F24): định dạng ca theo ngôn ngữ (T085)
infra/db/schema.sql                                  # sửa: sáu bảng (T133)
.github/workflows/ci.yml                             # sửa: build-vn --check, so phát lại (T034)
web/src/i18n/request.ts, web/messages/, web/scripts/gen-locale.mjs   # (mới) next-intl, thông điệp, chép từ gói (T043, T044)
web/src/components/locale/                           # (mới) bộ chọn ngôn ngữ, dải "Mô phỏng", dải lệch mã băm (T044, T051, T096)
web/src/app/(console)/quan-tri/goi-vung/             # (mới) ba màn quản trị (T092, T093, T094)
web/src/app/(public)/du-lieu/page.tsx                # (mới) thông báo xử lý dữ liệu (T106)
web/src/app/**, web/src/components/**, web/src/lib/vocab.ts, format.ts   # sửa: chữ thành khóa, định dạng (T045–T048, T050)
web/src/app/layout.tsx, web/src/app/(public)/layout.tsx, web/eslint.config.mjs, web/package.json   # sửa (T043, T049, T114)
web/e2e/locale-*.spec.ts                             # (mới) bốn tệp Playwright
docs/KHAI-BAO-SU-DUNG-AI.md                          # sửa (T137)
```

**Quyết định cấu trúc**: theo `docs/FEATURES.md` mục 3 (F43: M6). Mã riêng của F43 nằm trong `backend/src/cuunan/locale/`; các mô-đun khác chỉ
đổi chỗ đọc giá trị (từ hằng số sang `LocaleRuntime`), không thêm logic theo nước, nên một gói mới không cần sửa mã.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Phạm vi: đợt 1 tách gói `VN` và khung đa ngôn ngữ; đợt 2 kích hoạt, luật dữ liệu, số khẩn cấp, gói `ID` mô phỏng; đợt 3 thí điểm; không phần
  nào ở 12/12 hay Chung kết.
- R-02 Danh mục 19 loại thành phần ánh xạ về mã hiện có; `LIFE_RULES`, lược đồ, lời nhắc không thuộc gói.
- R-03 Một tệp JSON một thành phần, mã băm như F37, `LocaleRuntime` bất biến, ảnh theo tin.
- R-04 Sinh gói `VN` bằng công cụ; ba lớp đối chiếu; xóa hằng số trong commit riêng.
- R-05 Biểu thức chính quy được phép nhưng qua kiểm lượng từ lồng và ngân sách thời gian.
- R-06 Chuẩn hóa là chuỗi bước từ bộ cố định; bộ tách từ cho ngôn ngữ không có khoảng trắng chỉ thêm khi có đối tác.
- R-07 Lưới an toàn chạy mọi ngôn ngữ, hợp nhất bằng hợp.
- R-08 Lời nhắc theo ngôn ngữ trong bản phát hành của F37; thiếu thì quy tắc.
- R-09 Ngôn ngữ của khóa liên lạc do người dân chọn, lưu theo khóa đã băm.
- R-10 next-intl không định tuyến theo ngôn ngữ; chép chuỗi lúc dựng; luật chặn chữ viết thẳng và kiểm thử ngôn ngữ thử.
- R-11 Múi giờ theo tỉnh của sự vụ; Babel và `zoneinfo` ở backend.
- R-12 Mẫu theo ngôn ngữ; độ dài theo bảng mã GSM-7, UCS-2, ASCII; rơi về ngôn ngữ mặc định đã duyệt.
- R-13 CAP nhiều khối `<info>`; báo cáo theo ngôn ngữ người xuất; `reason_code`.
- R-14 Giao thức `AdminTree`: bộ nối `vietnamadminunits` và cây chung.
- R-15 Lãnh thổ khung và đa giác; gói `VN` giữ khung cũ.
- R-16 phonenumbers hợp với mẫu cũ; dạng chuẩn cũ cho số Việt Nam để `phone_hash` không đổi.
- R-17 Số khẩn cấp và kênh từ gói; không thêm giá trị `Channel`.
- R-18 Luật dữ liệu ba mức, kiểm ở chỗ POL-003; thiếu vùng coi như nước ngoài; lưu trong nước kiểm lúc khởi động.
- R-19 Duyệt của đối tác gắn mã băm; người soạn khác người duyệt; chép duyệt F16 cho gói `VN`.
- R-20 Cổng theo ngôn ngữ, hai lượt, ba ngưỡng cứng.
- R-21 Kích hoạt hai pha qua luật mới, ba chế độ, quay về.
- R-22 Thu hồi về bản đã duyệt trước; không gỡ bảng từ khóa tính mạng.
- R-23 Gói thử `XA` hai ngôn ngữ giả, mọi giá trị khác Việt Nam.
- R-24 Gói `ID` mô phỏng, chỉ ở phòng diễn tập.
- R-25 Mã gói và tám hành động trong nhật ký.
- R-26 F28 đọc luật dữ liệu của gói.
- R-27 Giao diện: bộ chọn ngôn ngữ, dải "Mô phỏng", ba màn quản trị.
- R-28 Phụ thuộc, giấy phép, hiệu năng.
- Mười ba câu hỏi chờ trả lời (nước của gói mô phỏng; giấy phép dữ liệu Indonesia; người duyệt gói `VN`; điểm chạm F01, F02, F18, F16, F26, F37,
  F28, F35, F30, F09), mỗi câu kèm cách làm trong lúc chờ.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F43 dùng; mười một hợp đồng mới có validator (bảng kê, thành phần và lược đồ nội dung, tệp dữ liệu, đơn vị
  hành chính, luật dữ liệu, duyệt, kết quả cổng, kích hoạt, ngôn ngữ liên lạc, quyết định chuyển dữ liệu, `LocaleRuntime`); hai mươi hai thay đổi ở
  hợp đồng của tính năng khác; sáu bảng Postgres; ba vòng đời; ánh xạ gói `VN` về mã; tám bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục);
  cấu hình và tệp dữ liệu.
- **contracts/**: `locale-pack.md`, `locale-cli.md`, `locale-api.md`, `data-transfer.md`, `activation-and-approval.md`, `multilingual-output.md`
  (như cây ở trên).
- **quickstart.md**: chạy thử từng story trên máy phát triển với gói `VN`, gói `XA` và gói `ID` mô phỏng, lệnh kiểm từng tiêu chí thành công.
- **Kiểm lại hiến pháp**: xem cuối mục "Kiểm tra hiến pháp".
