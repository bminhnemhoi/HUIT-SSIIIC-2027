# Kế hoạch triển khai (Implementation Plan): F42 — Trợ lý đồng hành phía người dân

**Nhánh**: `spec/F42-citizen-companion` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo `docs/tong-the/06-phan-cong.md`: Hiếu Nguyễn, hỗ trợ Luân

**Đầu vào**: `specs/042-citizen-companion/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết mức và phân
công), ADR-0006 (offline-first), ADR-0007 (giấy phép); bản idea thống nhất #13 mục 6.4 và mục 7; `docs/tong-the/05-lo-trinh.md`,
`docs/tong-the/06-phan-cong.md` (PR #22); spec F05 (PR #23), F16 (PR #24), F38 (PR #25), F32 (PR #26), F01, F02, F18 (PR #17, #18, #19),
F06, F07, F11, F13, F24, F25, F28 (PR #20), F26 (PR #11), F29, F30, F31 (PR #34, #35, #36), F34 (PR #38), F35 (PR #39), F37 (PR #51); tài liệu
hiện hành của Serwist, Capacitor và Ollama (định dạng đầu ra có cấu trúc), tra ngày 10/12/2026

**Đối chiếu mã**: commit `8f7b37a` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F42 thêm gói `backend/src/cuunan/companion/`, lệnh `cuunan-companion`, trang công khai `/dong-hanh/` và `/nguoi-than/`, ba màn cho cán bộ
trong `web/src/app/(console)/`, và (từ GĐ3) dự án ứng dụng `apps/companion/` bọc cùng mã web. Nguyên tắc chung: hệ thống không bao giờ tự viết
lời cho người dân; mỗi câu trả lời là nguyên văn một mẫu đã duyệt. Có sáu phần:

1. **Bộ trả lời chạy song song với cổng**: nghe sự kiện `message.accepted` sau khi tin đã vào sự vụ như mọi tin cập nhật; lỗi của bộ trả lời
   không chạm tới cổng. Bước kiểm dấu hiệu chạy đầu tiên bằng quy tắc (bộ `analyse` của F07, bảng `LIFE_RULES` của F11 qua hàm bọc mới), nên
   câu có dấu hiệu nguy hiểm đi đường nguy hiểm dù mô hình nói gì, và câu y tế đi đường y tế mà không gọi mô hình.
2. **Chọn mẫu hai tầng**: quy tắc khớp cụm từ trước; khi chưa chắc, mô hình cục bộ chỉ được chọn một mã trong tập đóng (định dạng đầu ra là
   JSON Schema có `enum`, nhiệt độ 0, chạy hai lượt với hai thứ tự danh sách, phải cùng mã). Mọi trường hợp khác vào hàng câu hỏi của cán bộ
   kèm tin "Cán bộ sẽ xem". Tin ra là `ProposedAction` qua POL-002 và luật tin đồng hành mới.
3. **Hàng câu hỏi của cán bộ**: tách khỏi hàng sự vụ, gộp theo người hỏi trong 10 phút, mục của sự vụ P1 và mục có cờ đứng đầu; cán bộ chỉ trả
   lời bằng mẫu hay đánh dấu đã gọi lại.
4. **Vòng người thân**: xác minh số người thân, lời mời gửi tới hộ, hộ trả lời "DONG Y <mã>"; câu trả lời cố định khi số có hay không có trong
   sổ hộ; tin trạng thái chỉ có trạng thái, không vị trí, đội hay giờ đến; "lần cuối thấy" chỉ là bằng chứng.
5. **Trang đồng hành chạy ngoại tuyến**: service worker (Serwist), gói nội dung có phiên bản theo xã, hộp thư đi IndexedDB với mã cập nhật
   chống trùng của F05 và giờ soạn gốc, chuỗi dự phòng năm bước tới SMS và 112.
6. **Ứng dụng tùy chọn và chuyển tin (GĐ3, GĐ4)**: Capacitor bọc bản dựng tĩnh của trang; cảm biến vận động chỉ chạy trong đợt điểm danh của
   F32, có màn mục đích và có thể tắt; tín hiệu thiết bị chỉ đưa hộ vào hàng rà soát của F38. Phong bì niêm phong bằng khóa của xã, ký Ed25519,
   có hạn và số bước, đi qua máy gần (BLE) hay máy của đội (F29).

Mọi việc thuộc GĐ2+: đợt 1 là GĐ2 (thí điểm một xã, 108 việc), đợt 2 là GĐ3 (ứng dụng và cảm biến, 16 việc), đợt 3 là GĐ4 (chuyển tin, 9
việc). Không việc nào ở GĐ0, GĐ1.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js (`web/`); TypeScript, Kotlin và Swift cho plugin
của `apps/companion/` (GĐ3, GĐ4)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, httpx đã có (`backend/pyproject.toml:8-19`); `cryptography` đã có từ F29
(chữ ký Ed25519 của thiết bị); PyNaCl chỉ ở GĐ4 (mở phong bì). Mô hình cục bộ qua Ollama như F07 (`backend/src/cuunan/config.py:47-48`); không
gọi mô hình đám mây. `web/`: Serwist, `idb` (bảng CC-09); dùng thành phần shadcn/ui có sẵn. Dùng lại: bộ mẫu dữ liệu, `ReplyRouter`, `LastSeen`,
hàng tin ra của F16; cổng và `ChannelUpdate` của F05; sổ hộ, trạng thái hộ, hàng rà soát của F38; đợt điểm danh của F32; `PolicyEngine` của
F18; `normalize_for_match`, `redact_phones` của F06; `analyse` của F07; `LIFE_RULES` của F11; bảng quyền của F26; bộ chạy và `grade.py` của F24;
DPIA của F28; bản phát hành mô hình của F37 (khi có)

**Lưu trữ (Storage)**: kho trong bộ nhớ khi chạy trên laptop; khi F27 bật Postgres, mười hai bảng `companion_*`, `relative_*`, `device_*`,
`relay_*` của data-model.md mục 4 trong cùng cơ sở dữ liệu. Danh mục mẫu là tệp `data/reference/companion/templates.yaml` trong kho Git; trạng
thái duyệt và cấu hình xã nằm trong kho dữ liệu. Phía người dân: Cache Storage (gói nội dung, khung trang) và IndexedDB (hộp thư đi); trên ứng
dụng thêm kho phong bì giới hạn 20 MB

**Kiểm thử (Testing)**: pytest trong `backend/tests/companion/`: `test_models.py`, `test_catalog.py`, `test_arch.py`, `test_router.py`,
`test_select_rules.py`, `test_select_llm.py`, `test_rate.py`, `test_signs.py`, `test_medical.py`, `test_api_console.py`,
`test_relatives_consent.py`, `test_relatives_revoke.py`, `test_relatives_last_seen.py`, `test_relatives_status.py`, `test_relatives_expiry.py`,
`test_no_push.py`, `test_api_public.py`, `test_guide.py`, `test_device_signal.py`, `test_device_enroll.py`, `test_relay.py`, `test_approval.py`,
`test_eval_cases.py`, `test_ledger_companion.py`, `test_companion_postgres.py`, `test_companion_perf.py`;
`backend/tests/policy/test_pol_tin_dong_hanh.py`. Playwright: `web/e2e/companion-desk.spec.ts`, `companion-relatives.spec.ts`,
`companion-page.spec.ts`, `companion-offline.spec.ts`, `companion-outbox.spec.ts`, `companion-fallback.spec.ts`, `companion-consent.spec.ts`,
`companion-catalog.spec.ts` (dùng `context.setOffline` và đồng hồ giả). Bộ ca đánh giá: `eval/cases/companion/` (60 câu, chạy qua promptfoo và
qua pytest). Mô hình giả trả đầu ra ghi sẵn theo câu và thứ tự danh sách, nên kiểm thử không cần Ollama. Ứng dụng và BLE kiểm trên máy ảo và
máy thật theo quickstart.md

**Nền tảng đích (Target Platform)**: máy chủ của bàn trực xã (Linux, Docker Compose của F27); laptop demo Windows; nút biên của F34 phục vụ
trang khi máy chủ mất mạng; trình duyệt điện thoại phổ thông (Chrome trên Android, Safari trên iOS); ứng dụng Android và iOS (GĐ3)

**Loại dự án (Project Type)**: web app (backend + frontend) cộng một ứng dụng di động bọc trang web

**Mục tiêu hiệu năng (Performance Goals)**: [Mục tiêu] kiểm dấu hiệu ≤ 50 ms; chọn bằng quy tắc ≤ 20 ms; hai lượt mô hình ≤ 8 giây trên CPU của
máy chủ xã; câu trả lời p95 ≤ 10 giây; câu có dấu hiệu nguy hiểm lên P1 ≤ 5 giây; trang tải lần đầu ≤ 300 KB nén (mọi số là `[Mục tiêu]`, đo ở
T039, T129)

**Ràng buộc (Constraints)**: không câu chữ nào do mô hình viết tới người dân; không gửi chủ động khi không có tin đến hay đăng ký đã đồng ý;
không tư vấn y tế; tín hiệu thiết bị và lời người thân không đổi mức hay sinh điều động; không dữ liệu cá nhân thô ra API nước ngoài hay vào
nhật ký; trang và chuỗi dự phòng chạy OFFLINE; cảm biến chỉ chạy trong đợt điểm danh; phòng diễn tập chỉ dùng bản giả lập kênh

**Quy mô/Phạm vi (Scale/Scope)**: một xã thí điểm ở GĐ2 (vài trăm câu hỏi một ngày lũ đỉnh), một nhóm hộ tình nguyện ở GĐ3; khoảng 40 mẫu
đồng hành; giới hạn 6 câu mỗi người mỗi giờ

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/api/main.py:138` | `POST /api/messages`, đường vào duy nhất của tin | Bộ trả lời không thêm đường vào; nghe `message.accepted` sau khi ghi (T015, T032) |
| `backend/src/cuunan/api/main.py:146` | `GET /api/tickets/{code}` | Tra phiếu theo mã; trang đồng hành thêm khóa trang băm theo phiếu để không dò được (T016, T074) |
| `backend/src/cuunan/api/main.py:295` | `GET /api/events` (SSE) | Thêm sự kiện `companion.queue` (T052) |
| `backend/src/cuunan/service/center.py:203-229` | `ingest`, bản ghi `MSG:RECEIVED` | Chỗ phát `message.accepted` sau khi ghi (T015) |
| `backend/src/cuunan/domain/models.py:60` | `RawMessage` | Thêm `composed_at`, `companion_life_sign` (T015) |
| `backend/src/cuunan/domain/models.py:295` | `ProposedAction` | Tin đồng hành mang `companion`, `in_reply_to` hay `subscription_id` (T036, T076) |
| `backend/src/cuunan/comms/templates.py:14,16-23,30-43` | `FOOTER`, `APPROVED_TEMPLATES`, `render` | Mẫu cố định trong mã; F16 chuyển sang tệp dữ liệu, F42 thêm khối `companion` (T016); dòng tin tự động dùng lại (T036) |
| `backend/src/cuunan/policy/rules/pol_002_citizen_template.py:13-28` | POL-002: tin cho dân phải là mẫu đã duyệt | Chạy trước luật tin đồng hành (T025, T036) |
| `backend/src/cuunan/policy/engine.py:64` | `PolicyEngine.check` | Đăng ký luật tin đồng hành sau POL-002 (T025) |
| `backend/src/cuunan/extraction/rules.py:66-80,266` | Mẫu `CAP_CUU_Y_TE`, `analyse` | Bước kiểm dấu hiệu chạy `analyse` trên câu hỏi (T043) |
| `backend/src/cuunan/triage/scoring.py:75,192-202` | `LIFE_RULES`, `triage` dùng các luật tính mạng | Hàm bọc `life_rules_hit` dùng chung bảng, không đổi luật (T019) |
| `backend/src/cuunan/nlp/normalize.py:53,71,131` | `fold`, `normalize_for_match`, `redact_phones` | Chuẩn hóa cho khớp cụm từ (T022, T033); che số trong văn bản câu hỏi (T032) |
| `backend/src/cuunan/ledger/ledger.py:61-82` | `append` ghi `ruleset_version`, `model_version` | Bản ghi `COMPANION:*`, `RELATIVE:*`, `DEVICE:*`, `RELAY:*` (T020, T124) |
| `backend/src/cuunan/config.py:47-48` | `ollama_url`, `ollama_model` | Mô hình chọn mã; lấy từ bản phát hành của F37 khi có (T035) |
| `backend/src/cuunan/domain/enums.py:17-19` | `SenderKind.NGUOI_THAN` | Nút "Báo nhà cần cứu" của trang người thân gửi với loại này (T069) |
| `backend/pyproject.toml:24-26` | `[project.scripts]` | Thêm `cuunan-companion` (T024) |
| `web/src/components/citizen-portal.tsx:183-217` | Tra cứu mã phiếu, chỉ chạy khi có mạng | Trang đồng hành tách riêng, chạy ngoại tuyến (T075, T081) |
| `web/src/app/(public)/layout.tsx` | Khung trang công khai | Chứa `/dong-hanh/` và `/nguoi-than/` (T068, T075) |
| `web/src/components/console/incident-detail.tsx`, `desk-view.tsx` | Chi tiết sự vụ, thanh bàn trực | Cờ dấu hiệu nguy hiểm (T047), giờ soạn gốc (T088), ô đếm câu hỏi chờ (T054) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `serwist`, `@serwist/turbopack` | 9.6.0 | MIT | `web/` | Service worker cho trang đồng hành (research.md R-14) |
| `idb` | 8.0.4 | ISC | `web/` | Hộp thư đi IndexedDB (R-14) |
| `@capacitor/core`, `@capacitor/local-notifications`, `@capacitor/device` | 9.1.1, 9.0.0, 9.0.2 | MIT | `apps/companion/` (GĐ3) | Ứng dụng bọc trang, thông báo cục bộ (R-17) |
| `libsodium-wrappers` | 0.8.4 | ISC | `apps/companion/` (GĐ4) | Niêm phong và ký phong bì trên máy (R-19) |
| `@capacitor-community/bluetooth-le` | 8.4.0 | MIT | `apps/companion/` (GĐ4) | Trao phong bì qua BLE (R-19) |
| `PyNaCl` | 1.6.2 | Apache-2.0 | `backend/` (GĐ4) | Mở phong bì sealed box (R-19) |

`backend/` ở GĐ2 không thêm gói. `tools/check_licenses.py` mở rộng để quét `apps/companion/package.json` (T103). Ghi vào
`docs/KHAI-BAO-SU-DUNG-AI.md` ở T130.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Mọi câu trả lời là nguyên văn một mẫu đã duyệt (`backend/tests/companion/test_router.py::test_answer_is_verbatim_approved_template`, T026); mẫu chưa duyệt, hết hạn, xã tắt không bao giờ được gửi và người soạn không tự duyệt (`backend/tests/companion/test_approval.py::test_unusable_templates_never_sent`, `test_self_approval_refused`, T114); đồng ý do cán bộ ghi cần chỉ huy khác người ghi duyệt (`backend/tests/companion/test_relatives_expiry.py::test_officer_consent_needs_reason_and_approval`, T059) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới từ chối khóa lạ (`backend/tests/companion/test_models.py::test_models_reject_unknown_keys`, T008); đầu ra mô hình qua `CompanionSelection`, mã ngoài tập bị từ chối và ghi nhật ký (`backend/tests/companion/test_select_llm.py::test_out_of_set_rejected_and_logged`, T029), chữ tự do bị từ chối (`test_free_text_output_rejected`, T041) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F42 không thêm trạng thái sự vụ; câu hỏi vẫn vào sự vụ qua cổng như tin cập nhật (`backend/tests/companion/test_router.py::test_question_still_enters_incident`, T027); gói không nhập `dispatch` (`backend/tests/companion/test_arch.py::test_companion_imports_no_dispatch_no_cloud`, T011) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Mô hình chỉ chọn mã; dấu hiệu nguy hiểm do quy tắc (`backend/tests/companion/test_signs.py::test_life_sign_routes_danger_even_if_llm_says_normal`, T038); cờ của mô hình không đổi mức (`backend/tests/companion/test_api_console.py::test_llm_danger_flag_no_priority_change`, T048); tín hiệu thiết bị không sinh đề xuất (`backend/tests/companion/test_device_signal.py::test_no_proposed_action_from_device`, T089) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Mọi tin ra là `ProposedAction` qua POL-002 và luật tin đồng hành (`backend/tests/policy/test_pol_tin_dong_hanh.py::test_blocks_without_inbound_or_subscription`, T010), dùng mẫu đã duyệt sẵn thay cho `interrupt()`; không gửi chủ động (`backend/tests/companion/test_no_push.py::test_companion_send_blocked_without_inbound`, T071); chống trùng theo tin (`test_same_message_twice_skipped`, T027), theo mã cập nhật (`backend/tests/companion/test_api_public.py::test_duplicate_update_id_once`, T072), theo phong bì (`backend/tests/companion/test_relay.py::test_relay_once_with_origin_time`, T105) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi câu trả lời, mục hàng, đồng ý, tín hiệu, phong bì có một bản ghi (data-model.md mục 7, T020); bản ghi có mã mẫu và phiên bản, không có văn bản câu hỏi (`backend/tests/companion/test_ledger_companion.py::test_answer_log_has_ids_no_text`, T116) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Mô hình cục bộ, không đám mây (T011); trang và chuỗi dự phòng chạy không mạng (`web/e2e/companion-offline.spec.ts`, T077; `web/e2e/companion-fallback.spec.ts`, T079); tin soạn khi mất sóng tới đúng một lần (`web/e2e/companion-outbox.spec.ts`, T078); chân trang có phiên bản và giờ tải gói nội dung (T085); mọi tin có nhãn tin tự động; mọi ngưỡng ghi `[Mục tiêu]` |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Văn bản câu hỏi đã che (`backend/tests/companion/test_models.py::test_question_text_has_no_phone`, T008); không gọi API nước ngoài (T011); không dò được sổ hộ (`backend/tests/companion/test_relatives_consent.py::test_same_response_known_unknown_number`, T055); tin trạng thái không có vị trí, đội, giờ đến (`backend/tests/companion/test_relatives_status.py::test_status_template_has_no_location_team_eta`, T058); vòng người thân và ứng dụng chỉ chạy với dữ liệu tổng hợp tới khi dòng DPIA được duyệt (T005) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Bảng trên: chỉ MIT, ISC, Apache-2.0; bộ kiểm giấy phép quét cả `apps/companion/` (T103) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | F42 xây theo #13 mục 6.4 của nhóm; nội dung mẫu soạn từ tài liệu kỹ năng ứng phó công khai, mỗi mẫu ghi nguồn (T003); không dùng mã, tên tác tử hay thuật ngữ của công trình tham khảo; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T130) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/042-citizen-companion/tasks.md` phủ 35/35 AC; mỗi phase có "Kiểm thử" trước "Cài đặt"; bộ ca promptfoo 60 câu vì tính năng dùng LLM (T122, T123) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Trang và màn bằng tiếng Việt có dấu; SMS dùng bản không dấu có nhãn (`backend/tests/companion/test_rate.py::test_sms_answer_unaccented_with_footer`, T031); bộ ca có câu không dấu, viết tắt, teencode và tám câu chèn lệnh (T122) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ bốn điểm: mô hình không có đường nào trả chữ tới người dân, vì
đầu ra bị ép vào JSON Schema có `enum` và tin được dựng bằng `render` từ mẫu (T035, T036); bước kiểm dấu hiệu chạy trước mô hình và dùng đúng
bảng luật của xếp mức, nên không có hai định nghĩa "nguy hiểm tính mạng" (T019, T043); luật tin đồng hành chặn mọi tin thiếu tin đến hay đăng ký
đã đồng ý, kể cả khi mã gọi sai (T025, T076); tín hiệu thiết bị và lời người thân chỉ ghi bằng chứng qua giao diện của F38, không có đường tới
xếp mức hay điều động (T018, T095).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/042-citizen-companion/
├── spec.md
├── plan.md               # tệp này
├── research.md           # Phase 0: R-01 … R-24, câu hỏi Q1 … Q13
├── data-model.md         # Phase 1: hợp đồng, thay đổi ở tính năng khác, bảng, vòng đời, ánh xạ trạng thái, bản ghi, cấu hình
├── quickstart.md         # Phase 1: chạy thử từng story trên máy phát triển
├── contracts/
│   ├── companion-router.md    # bộ trả lời, kiểm dấu hiệu, chọn mẫu, luật tin đồng hành
│   ├── companion-catalog.md   # tệp danh mục, validator, duyệt, cấu hình xã, gói nội dung
│   ├── companion-api.md       # điểm công khai và điểm của cán bộ, bảng quyền, mã lỗi
│   ├── relative-circle.md     # xác minh, mời, đồng ý, tin trạng thái, lần cuối thấy, hết hạn
│   ├── offline-page.md        # service worker, hộp thư đi, chuỗi dự phòng, bố cục trang
│   └── device-and-relay.md    # ứng dụng tùy chọn, tín hiệu thiết bị, phong bì chuyển tiếp
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/companion/__init__.py
backend/src/cuunan/companion/models.py              # (mới) hợp đồng của data-model.md mục 2 (T013)
backend/src/cuunan/companion/store.py, pg_store.py  # (mới) kho bộ nhớ và Postgres (T014, T126)
backend/src/cuunan/companion/catalog.py, medical.py # (mới) nạp danh mục, validator, chữ cấm (T022, T023)
backend/src/cuunan/companion/cli.py                 # (mới) cuunan-companion (T024)
backend/src/cuunan/companion/router.py              # (mới) bộ trả lời và hàng việc (T032, T128)
backend/src/cuunan/companion/signs.py               # (mới) kiểm dấu hiệu (T043)
backend/src/cuunan/companion/select_rules.py, select_llm.py, prompts/select_v1.txt   # (mới) chọn mẫu (T033–T035, T045)
backend/src/cuunan/companion/answer.py, rate.py     # (mới) dựng tin, đề xuất hành động, giới hạn (T036, T037, T044, T076)
backend/src/cuunan/companion/queue.py               # (mới) hàng câu hỏi (T050)
backend/src/cuunan/companion/relatives.py           # (mới) vòng người thân (T061–T063, T065, T067)
backend/src/cuunan/companion/guide.py               # (mới) gói nội dung (T084)
backend/src/cuunan/companion/device.py              # (mới, GĐ3) thiết bị và tín hiệu (T093–T095)
backend/src/cuunan/companion/relay.py               # (mới, GĐ4) phong bì (T107)
backend/src/cuunan/companion/retention.py           # (mới) xóa theo hạn (T127)
backend/src/cuunan/companion/api.py                 # (mới) /api/companion/*, /api/relatives/* (T051, T064, T066, T074, T084, T093, T108, T118, T119)
backend/src/cuunan/policy/rules/pol_tin_dong_hanh.py # (mới) luật tin đồng hành (T025)
backend/src/cuunan/domain/models.py, service/center.py, intake/worker.py   # sửa (F05): composed_at, companion_life_sign, message.accepted (T015, T046)
backend/src/cuunan/comms/templates.py, models.py, replies.py   # sửa (F16): khối companion, đường dẫn trang, ba dạng trả lời (T016, T017)
backend/src/cuunan/households/models.py, review.py  # sửa (F38): nguồn thiet_bi, bằng chứng người thân (T018)
backend/src/cuunan/triage/scoring.py                # sửa (F11): life_rules_hit (T019)
backend/src/cuunan/ledger/ledger.py, docs/tong-the/02-kien-truc.md   # sửa (F02): bản ghi mới (T020)
backend/src/cuunan/auth/permissions.py              # sửa (F26): vai và thao tác companion.* (T021)
backend/src/cuunan/field/sync.py                    # sửa (F29, GĐ4): mang phong bì (T112)
backend/src/cuunan/config.py, backend/env.example   # sửa: CUUNAN_COMPANION_*, RELATIVES_*, DEVICE_*, RELAY_* (T012)
backend/src/cuunan/api/main.py                      # sửa: gắn bộ định tuyến, hàng việc, sự kiện SSE (T032, T052)
backend/tests/companion/                            # (mới) kiểm thử, conftest, dữ liệu tổng hợp
backend/tests/policy/test_pol_tin_dong_hanh.py      # (mới, T010)
data/reference/companion/templates.yaml, sources.md # (mới) danh mục mẫu và nguồn (T003, T004, T006)
eval/cases/companion/                               # (mới) 60 câu (T122)
eval/provider.py, eval/grade.py, eval/promptfooconfig.yaml   # sửa (F24): chế độ companion, ngưỡng cứng (T123)
docs/minh-bach/dpia.md, docs/KHAI-BAO-SU-DUNG-AI.md # sửa (T005, T130)
infra/db/schema.sql                                 # sửa: 12 bảng (T125)
tools/check_licenses.py                             # sửa (F27): quét apps/companion/ (T103)
web/src/app/sw.ts, web/src/app/manifest.ts, web/next.config.ts   # (mới, sửa) service worker, tệp kê (T081, T082)
web/src/app/(public)/dong-hanh/[ma]/, dong-hanh/cai-dat/, nguoi-than/, nguoi-than/[id]/   # (mới) trang công khai
web/src/app/(console)/cau-hoi/, dong-hanh/mau/, dong-hanh/xa/   # (mới) ba màn của cán bộ
web/src/components/companion/                       # (mới) trang đồng hành, chuỗi dự phòng, hàng câu hỏi, người thân, người theo dõi
web/src/lib/companion/outbox.ts, guide.ts, battery.ts   # (mới) hộp thư đi, gói nội dung, pin (T083, T085, T087)
web/src/components/console/incident-detail.tsx, desk-view.tsx   # sửa: cờ, giờ soạn, ô đếm (T047, T054, T088)
web/e2e/companion-*.spec.ts                         # (mới) tám tệp Playwright
apps/companion/                                     # (mới, GĐ3) Capacitor, plugin motion-watch, relay-ble (T096–T102, T109–T111)
```

**Quyết định cấu trúc**: theo `docs/FEATURES.md` mục 3 (F42: `backend/src/cuunan/companion/`, `web/`). Ứng dụng bọc đúng bản dựng tĩnh của
các trang `/dong-hanh/*`, nên chỉ có một mã giao diện cho người dân; phần riêng của ứng dụng chỉ là hai plugin gốc (research.md R-17).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Phạm vi: GĐ2 hỏi đáp, hàng câu hỏi, vòng người thân, trang ngoại tuyến, danh mục; GĐ3 ứng dụng và cảm biến; GĐ4 chuyển tin; không phần
  nào ở 12/12 hay Chung kết.
- R-02 Bộ trả lời chạy song song, nghe `message.accepted`; tin vẫn vào sự vụ; lỗi không ngược vào cổng.
- R-03 Kiểm dấu hiệu bằng `analyse` của F07 và `LIFE_RULES` của F11; chạy trước mọi bước chọn.
- R-04 Chọn bằng quy tắc: điểm cụm từ và khoảng cách với mẫu thứ hai.
- R-05 Mô hình chỉ chọn mã: JSON Schema có `enum`, nhiệt độ 0, hai lượt hai thứ tự, phải cùng mã.
- R-06 Danh mục khoảng 40 mẫu `[Mục tiêu]` từ tài liệu công khai, có nguồn, có bản không dấu.
- R-07 Mẫu y tế: không chẩn đoán, không chỉ thuốc; biến thể theo số trạm y tế; duyệt y tế riêng.
- R-08 Hàng câu hỏi: tách khỏi hàng sự vụ, gộp 10 phút, thứ tự theo mức và cờ.
- R-09 Giới hạn 6 câu mỗi người mỗi giờ.
- R-10 Luật tin đồng hành sau POL-002: cần tin đến trong 24 giờ hay đăng ký đã đồng ý.
- R-11 Vòng người thân: xác minh số, câu trả lời cố định, lời mời, "DONG Y <mã>".
- R-12 Tin trạng thái tối thiểu, gộp 30 phút.
- R-13 "Lần cuối thấy" của người thân là bằng chứng của hộ.
- R-14 Trang đồng hành: Serwist, IndexedDB, khóa trang băm theo phiếu.
- R-15 Chuỗi dự phòng năm bước tới SMS và 112.
- R-16 Gói nội dung có phiên bản theo xã, tự phát hành lại khi thu hồi.
- R-17 Ứng dụng Capacitor bọc trang; cảm biến chỉ trong đợt; màn mục đích quyền.
- R-18 Tín hiệu thiết bị chỉ ghi trạng thái hộ và bằng chứng.
- R-19 Phong bì sealed box và Ed25519, có hạn và số bước; BLE và máy của đội.
- R-20 Bộ ca đánh giá 60 câu, ba ngưỡng cứng.
- R-21 Hai dòng DPIA: vòng người thân, ứng dụng tùy chọn.
- R-22 Lưu trữ và thời hạn xóa.
- R-23 Giao diện: hai trang công khai, ba màn cán bộ.
- R-24 Phụ thuộc, giấy phép, hiệu năng.
- Mười ba câu hỏi chờ trả lời (nguồn nội dung và người duyệt; mẫu sơ cứu; người duyệt y tế; điểm chạm F05, F16, F18, F38, F26, F02, F11, F29;
  dòng DPIA của F28; SOS của Zalo), mỗi câu kèm cách làm trong lúc chờ.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F42 dùng; tám nhóm hợp đồng mới có validator (khối mẫu và duyệt, cấu hình xã, câu hỏi và lựa chọn, mục
  hàng, xác minh và đăng ký người thân, thiết bị và tín hiệu, phong bì, gói nội dung); mười bảy thay đổi ở hợp đồng của tính năng khác; mười hai bảng
  Postgres; bốn vòng đời; bảng ánh xạ trạng thái cho người thân; mười tám bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục); cấu hình và
  tệp dữ liệu.
- **contracts/**: `companion-router.md`, `companion-catalog.md`, `companion-api.md`, `relative-circle.md`, `offline-page.md`,
  `device-and-relay.md` (như cây ở trên).
- **quickstart.md**: chạy thử từng story trên máy phát triển với mô hình giả và Ollama cục bộ, lệnh kiểm từng tiêu chí thành công.
- **Kiểm lại hiến pháp**: xem cuối mục "Kiểm tra hiến pháp".
