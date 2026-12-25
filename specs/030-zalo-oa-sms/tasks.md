---
description: "Danh sách việc của F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều"
---

# Tasks: F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

**Đầu vào (Input)**: `specs/030-zalo-oa-sms/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F30 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi số điện thoại, mã người dùng, sự kiện trong kiểm thử là tổng hợp.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt điều kiện với nhà cung cấp và đối chiếu tài liệu chính thức trước khi viết bộ nối thật.

- [ ] T001 [GĐ2+] [Vai A] [~2h] Chốt gói tài khoản chính thức và hạn mức, cửa sổ và khung giờ của mẫu ZBS, loại mẫu dùng được cho tin cứu nạn, nhà cung cấp SMS hai chiều và đầu số, thỏa thuận xử lý dữ liệu, điều kiện duyệt quyền vị trí của ứng dụng nhỏ — specs/030-zalo-oa-sms/research.md — DoD: bảng "Câu hỏi chờ người khác trả lời" có câu trả lời hoặc giữ giả định kèm người chốt và ngày
- [ ] T002 [GĐ2+] [Vai B] [~2h] Đối chiếu công thức chữ ký và dạng sự kiện với tài liệu webhook chính thức; lưu 5 sự kiện mẫu đã che từ môi trường thử — backend/tests/fixtures/zalo_oa/README.md — DoD: research.md R-02 ghi công thức đã xác nhận kèm đường dẫn tài liệu và ngày đọc; câu hỏi Q5 đóng
- [ ] T003 [GĐ2+] [Vai E] [~1.5h] Dữ liệu tổng hợp cho ba bản giả lập: văn bản, vị trí, ảnh, tin thoại, gửi lại, lệch giờ, SMS chia phần, mã vị trí `sim-` — data/reference/channel_sim.json — DoD: hook dự án không cảnh báo số có dáng thật; T005 đọc được

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, giao diện bộ nối kiểu đẩy, cấu hình kênh và điểm nhận chung dùng cho mọi story.

- [ ] T004 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hợp đồng (đỏ): `InboundEvent`, `ConversationWindow`, `ZbsTemplate` (chuyển trạng thái hợp lệ, `param_map` phủ mọi khe), `PinLink` (dùng một lần), `ChannelHealth` (`real` cần báo cáo đạt), `SendRoute` — backend/tests/test_channel_models.py — DoD: test_channel_contracts_validate đỏ
- [ ] T005 [P] [GĐ2+] [Vai E] [~2h] Viết bộ kiểm thử hợp đồng chung theo contracts/channel-contract.md, tham số `zalo_oa_sim`, `sms_sim`, `miniapp_sim` (đỏ) — backend/tests/test_channel_contract.py — DoD: test_inbound_contract, test_outbound_contract đỏ
- [ ] T006 [GĐ2+] [Vai B] [~1.5h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/intake/channels/models.py — DoD: T004 xanh; pyright 0 lỗi
- [ ] T007 [GĐ2+] [Vai B] [~2h] Giao diện `PushChannelAdapter`, `LocationResolver` và sổ đăng ký kênh theo cấu hình (`off`, `sim`, `real`) — backend/src/cuunan/intake/channels/push.py — DoD: T005 chạy tới bước gọi bộ nối
- [ ] T008 [GĐ2+] [Vai B] [~1.5h] Cấu hình kênh: chế độ từng kênh `CUUNAN_CHANNEL_ZALO_OA`, `CUUNAN_CHANNEL_SMS_TWOWAY`, `CUUNAN_CHANNEL_ZALO_MINIAPP` (`off`, `sim`, `real`; mặc định `off`), hạn mức theo contracts/send-routing.md mục 2, khóa bí mật `CUUNAN_ZALO_OA_APP_SECRET`, `CUUNAN_ZALO_OA_APP_SECRET_PREVIOUS`, `CUUNAN_SMS_TWOWAY_SECRET` dạng bí mật, hạn chuyển giao — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới; in cấu hình không thấy khóa
- [ ] T009 [GĐ2+] [Vai B] [~1.5h] Điểm nhận chung `POST /api/webhooks/{channel}` theo contracts/inbound-endpoints.md mục 1: đọc thân thô, kiểm, đọc sự kiện, gọi `accept` của F05 — backend/src/cuunan/api/webhooks.py — DoD: phần nhận của T005 xanh với `zalo_oa_sim` khi có T019

---

## Phase 3: User Story 1 — Nhận tin từ tài khoản chính thức an toàn, không trùng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: chỉ sự kiện thật vào hệ thống, mỗi tin một lần, lưu trước khi trả lời.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T010 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử chữ ký sai (đỏ): 401, không tin gốc, một `CHANNEL:EVENT_REJECTED` không chứa khóa hay số thô — backend/tests/test_zalo_oa_inbound.py — DoD: test_bad_signature_rejected_and_logged đỏ
- [ ] T011 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử gửi lại (đỏ): cùng mã tin ba lần cho một tin gốc, một mã phiếu — backend/tests/test_zalo_oa_inbound.py — DoD: test_redelivery_one_message_one_ticket đỏ
- [ ] T012 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử tin hợp lệ (đỏ): tin gốc kênh `zalo` với `source_ref` `oa:`, cửa sổ cập nhật, biên nhận đi bằng tin trong cửa sổ kèm "tin tự động" — backend/tests/test_zalo_oa_inbound.py — DoD: test_valid_event_creates_message_window_receipt đỏ
- [ ] T013 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử lưu trước trả lời sau (đỏ): bước xử lý ném lỗi vẫn có 200 và tin gốc đã lưu; cơ sở dữ liệu không ghi được thì 503 — backend/tests/test_zalo_oa_inbound.py — DoD: test_ack_after_store_even_if_processing_fails đỏ
- [ ] T014 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử ánh xạ (đỏ): vị trí thành vị trí ghim, ảnh và tin thoại thành tệp đính kèm, sự kiện lạ không tạo tin — backend/tests/test_zalo_oa_inbound.py — DoD: test_location_image_voice_mapping đỏ
- [ ] T015 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử mốc thời gian (đỏ): lệch +6 và −6 phút bị từ chối, lệch 4 phút được nhận — backend/tests/test_zalo_oa_inbound.py — DoD: test_stale_or_future_timestamp_rejected đỏ

### Cài đặt

- [ ] T016 [US1] [GĐ2+] [Vai B] [~3h] Bộ nối nhận của tài khoản chính thức: kiểm chữ ký theo công thức T002 (so sánh thời gian hằng, khóa trước trong hạn chuyển giao), kiểm mốc thời gian, ánh xạ sự kiện, khóa idempotency là mã tin — backend/src/cuunan/intake/channels/zalo_oa.py — DoD: T010, T011, T014, T015 xanh
- [ ] T017 [US1] [GĐ2+] [Vai B] [~1.5h] Cửa sổ trả lời: cập nhật khi người dân nhắn, tra khi gửi, biên an toàn 30 phút — backend/src/cuunan/comms/window.py — DoD: T012 xanh
- [ ] T018 [US1] [GĐ2+] [Vai B] [~1h] Trả lời nhà cung cấp ngay sau khi lưu, xử lý ở tiến trình nền của F05, 503 khi không lưu được — backend/src/cuunan/api/webhooks.py — DoD: T013 xanh
- [ ] T019 [US1] [GĐ2+] [Vai B] [~2h] Bản giả lập tài khoản chính thức: ký bằng khóa thử, gửi lại, lệch giờ, sự kiện lạ, đọc `data/reference/channel_sim.json`; lệnh `uv run python -m cuunan.intake.channels.fake_zalo_oa <tên sự kiện>` ký và gửi một sự kiện tới API đang chạy — backend/src/cuunan/intake/channels/fake_zalo_oa.py — DoD: phần nhận của T005 xanh với `zalo_oa_sim`; lệnh ở quickstart.md mục 3 chạy được

---

## Phase 4: User Story 2 — Tin chủ động ngoài cửa sổ chỉ dùng mẫu đã duyệt [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: một bảng chọn tuyến; mẫu ZBS chỉ khi đã duyệt và khớp phiên bản; không tin nào bị bỏ mà không ai thấy.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T020 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử ngoài cửa sổ (đỏ): mẫu đã duyệt đi tuyến `zbs`; mẫu `draft` hay `submitted` bị luật chặn, tin đi SMS khi có số, gọi lại khi SMS lỗi hẳn — backend/tests/test_send_routing.py — DoD: test_outside_window_only_approved_zbs đỏ
- [ ] T021 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trong cửa sổ (đỏ): tuyến `window`, câu chữ là `body_vi` của mẫu F16 kèm "tin tự động", không gọi bộ gửi mẫu ZBS — backend/tests/test_send_routing.py — DoD: test_inside_window_uses_window_message đỏ
- [ ] T022 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử ngoài khung giờ (đỏ): 02:00 có số thì SMS ngay; không số thì `cho_khung_gio`, được lấy đầu tiên lúc 06:00; nhật ký có tuyến và lý do — backend/tests/test_send_routing.py — DoD: test_outside_provider_hours đỏ
- [ ] T023 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử luật tuyến ZBS (đỏ): `approved` khớp phiên bản thì cho phép; lệch phiên bản F16, thiếu tham số, ngoài khung giờ thì chặn — backend/tests/policy/test_zbs_route.py — DoD: test_zbs_route_requires_approved_matching_version đỏ
- [ ] T024 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử báo của nhà cung cấp (đỏ): mẫu bị từ chối hoặc thu hồi đổi trạng thái, tin sau không dùng mẫu đó, có cảnh báo; F16 lên phiên bản thì dòng cũ thành `retired` — backend/tests/test_zbs_catalog.py — DoD: test_rejected_or_revoked_template đỏ
- [ ] T025 [P] [US2] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện danh mục mẫu (đỏ): bảng mẫu có trạng thái, phiên bản; mẫu bị thu hồi hiện cảnh báo kèm tên — web/e2e/channels.spec.ts — DoD: ca "zbs catalog warning" đỏ

### Cài đặt

- [ ] T026 [US2] [GĐ2+] [Vai B] [~2h] Danh mục mẫu ZBS: nạp tệp, vòng đời theo data-model.md mục 4, tra mẫu khớp phiên bản hiện hành của F16 — backend/src/cuunan/comms/zbs_catalog.py — DoD: phần trạng thái của T024 xanh
- [ ] T027 [US2] [GĐ2+] [Vai E] [~1h] Tệp danh mục ban đầu cho các mẫu F16 cần gửi ngoài cửa sổ, trạng thái `draft` — data/reference/zbs-mau.toml — DoD: T026 nạp được; mỗi dòng trỏ đúng mã và phiên bản F16
- [ ] T028 [US2] [GĐ2+] [Vai B] [~3h] Bộ chọn tuyến theo research.md R-05 và contracts/send-routing.md mục 1, ghi `SendRoute` và `CHANNEL:ROUTE` — backend/src/cuunan/comms/routing.py — DoD: T020, T021, T022 xanh
- [ ] T029 [US2] [GĐ2+] [Vai B] [~1.5h] Luật tuyến ZBS (số luật do chủ F18 cấp, F30 không tự đánh số), gọi qua `self.policy.check` — backend/src/cuunan/policy/rules/pol_zbs_route.py — DoD: T023 xanh; `docs/POLICY.md` có dòng luật mới kèm "F30"
- [ ] T030 [US2] [GĐ2+] [Vai B] [~3h] Bộ gửi thật của tài khoản chính thức: tin trong cửa sổ và bản thật của `TemplateMessageAdapter` cho mẫu ZBS; lưu mã yêu cầu của nhà cung cấp; ánh xạ lỗi sang `SendResult` — backend/src/cuunan/comms/channels/zalo_oa_send.py — DoD: test_outbound_contract xanh với `zalo_oa_sim`; bản thật chạy ở T057
- [ ] T031 [US2] [GĐ2+] [Vai B] [~1.5h] Nhận báo trạng thái mẫu của nhà cung cấp và đồng bộ mỗi giờ; ghi `ZBS:TEMPLATE_STATUS`, phát `zbs.template` — backend/src/cuunan/comms/zbs_catalog.py — DoD: T024 xanh
- [ ] T032 [US2] [GĐ2+] [Vai D] [~2.5h] Khung "Mẫu tin chủ động" trên bàn trực: bảng mẫu, cảnh báo, nút "đã nộp" cho `quan_tri`, danh sách "chờ khung giờ" và gọi lại — web/src/components/console/zbs-templates.tsx — DoD: T025 xanh

---

## Phase 5: User Story 3 — Ghim vị trí qua ứng dụng nhỏ [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: vị trí vào đúng phiếu, mã ghim dùng một lần, kêu cứu không cần đăng nhập hay vị trí.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T033 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử mã ghim (đỏ): mã hợp lệ gắn vị trí `source = pin` vào đúng sự vụ; dùng lại thì thành yêu cầu mới; `PIN:USED` không có tọa độ — backend/tests/test_miniapp_location.py — DoD: test_pin_link_single_use_attaches_location đỏ
- [ ] T034 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử mã vị trí quá hạn hoặc không giải được (đỏ): 422 với lý do tiếng Việt, không gắn vị trí — backend/tests/test_miniapp_location.py — DoD: test_expired_location_token_attaches_nothing đỏ
- [ ] T035 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử mở thẳng (đỏ): không mã ghim, không đăng nhập, không số điện thoại vẫn tạo tin gốc và mã phiếu; "báo cho người khác" ghi đúng loại người báo — backend/tests/test_miniapp_location.py — DoD: test_direct_open_creates_new_report_without_login đỏ
- [ ] T036 [P] [US3] [GĐ2+] [Vai D] [~2h] Viết kiểm thử giao diện ứng dụng nhỏ ở chế độ mô phỏng (đỏ): màn mục đích hiện trước khi xin quyền; từ chối quyền vẫn gửi được bằng mô tả; mã quá hạn thì hỏi lại — web/e2e/miniapp.spec.ts — DoD: ca "purpose before permission", "denied still sends", "expired asks again" đỏ

### Cài đặt

- [ ] T037 [US3] [GĐ2+] [Vai B] [~2h] Mã ghim: cấp khi gửi biên nhận qua tài khoản chính thức, chỉ lưu băm, hạn 24 giờ, dùng một lần — backend/src/cuunan/intake/channels/pin_links.py — DoD: T033 xanh
- [ ] T038 [US3] [GĐ2+] [Vai B] [~2.5h] Điểm `POST /api/channels/miniapp/report` và bộ giải mã vị trí (bản thật gọi giao diện lập trình mở bằng khóa bí mật của ứng dụng, bản giả lập giải mã `sim-`) — backend/src/cuunan/intake/channels/zalo_miniapp.py — DoD: T034, T035 xanh
- [ ] T039 [US3] [GĐ2+] [Vai D] [~3h] Ứng dụng nhỏ: màn mục đích, xin vị trí, form ngắn (cho mình, cho người khác), chữ lớn, chế độ mô phỏng có nhãn — web/miniapp/src/pages/index.tsx — DoD: T036 xanh; chuỗi giao diện tiếng Việt có dấu
- [ ] T040 [US3] [GĐ2+] [Vai D] [~1.5h] Dựng gói ứng dụng nhỏ riêng: `zmp-sdk` ghim phiên bản, công cụ dựng, cấu hình ứng dụng; thêm `miniapp` vào `exclude` của `web/tsconfig.json` và `globalIgnores` của `web/eslint.config.mjs` — web/miniapp/package.json — DoD: `pnpm --dir web/miniapp dev` và `pnpm --dir web/miniapp build` chạy; `pnpm typecheck` của `web/` không đọc `web/miniapp/`; giấy phép mọi gói mới thuộc nhóm cho phép
- [ ] T041 [US3] [GĐ2+] [Vai B] [~1h] Nút "Ghim vị trí" mang mã ghim trong biên nhận gửi qua tài khoản chính thức — backend/src/cuunan/comms/channels/zalo_oa_send.py — DoD: T033 kiểm đường dẫn có trong biên nhận và giải được

---

## Phase 6: User Story 4 — SMS hai chiều [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mọi SMS kêu cứu có mã phiếu; tin trả lời đúng luật SMS.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [x] T042 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử `CUU` (đỏ): tin gốc kênh `sms`, mã phiếu tới người gửi trong ≤ 60 giây trên bản giả lập có độ trễ mạng mô phỏng — backend/tests/test_sms_twoway.py — DoD: test_cuu_creates_sms_message_and_ticket đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): chạy ở OFFLINE với độ trễ giả định 10 giây mỗi chiều, đồng hồ giả; đo trên bản giả lập, không phải số đo của nhà mạng — bằng chứng: backend/tests/test_sms_twoway.py::test_cuu_creates_sms_message_and_ticket
- [x] T043 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử tin tự do (đỏ): "cuu voi nuoc ngap nha toi", "TT nha toi ngap" từ số chưa đăng ký đều vào cổng và có mã phiếu; "AN TOAN" từ số vừa được hỏi đi qua bộ định tuyến câu trả lời ngắn của F16, không có mã phiếu mới — backend/tests/test_sms_twoway.py — DoD: test_free_text_sms_still_intaken, test_short_reply_routed_not_new_ticket đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): "TT nha toi ngap" của số lạ vào cổng như tin người dân; "AN TOAN" gắn vào đúng sự vụ đã hỏi — bằng chứng: backend/tests/test_sms_twoway.py::test_free_text_sms_still_intaken, backend/tests/test_sms_twoway.py::test_short_reply_routed_not_new_ticket
- [x] T044 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử gửi lại (đỏ): cùng mã tin của nhà cung cấp cho một tin gốc — backend/tests/test_sms_twoway.py — DoD: test_sms_redelivery_one_message đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): giao lại ba lần cho một tin gốc, một mã phiếu, cả với câu trả lời "AN TOAN"; đọc tiếp theo mã tin hay bỏ khóa chống trùng thì kiểm thử đỏ — bằng chứng: backend/tests/test_sms_twoway.py::test_sms_redelivery_one_message
- [x] T045 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử tin trả lời (đỏ): mọi mẫu gửi qua SMS không dấu, ≤ 160 ký tự, có mã phiếu và "112"; tin sai luật bị chặn trước khi gọi nhà cung cấp — backend/tests/test_sms_twoway.py — DoD: test_sms_reply_unaccented_160 đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): mọi mẫu của bộ mẫu với khe dài nhất; tin có dấu hay quá 160 ký tự không tới nhà cung cấp — bằng chứng: backend/tests/test_sms_twoway.py::test_sms_reply_unaccented_160, backend/tests/test_sms_twoway.py::test_a_bad_sms_never_reaches_the_provider
- [x] T046 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử SMS chia phần (đỏ): ba phần ghép thành một tin; thiếu phần quá 2 phút thì phần đã có vào cổng — backend/tests/test_sms_twoway.py — DoD: test_concatenated_sms_reassembled đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): phần tới lộn thứ tự vẫn ghép đúng; thiếu phần quá 2 phút thì phần đã có vào cổng, chỗ thiếu ghi "[...]", phần tới muộn không mất — bằng chứng: backend/tests/test_sms_twoway.py::test_concatenated_sms_reassembled, backend/tests/test_sms_twoway.py::test_missing_part_does_not_hold_the_message

### Cài đặt

- [ ] T047 [US4] [GĐ2+] [Vai B] [~3h] Bộ nối SMS hai chiều bản thật: tin tới qua webhook có kiểm, ghép phần, khóa idempotency, tin đi qua giao diện gửi — backend/src/cuunan/intake/channels/sms_twoway.py — DoD: T042, T044, T046 xanh với `sms_sim`
- [ ] T048 [US4] [GĐ2+] [Vai B] [~1h] Thứ tự đọc trên số chung: bộ đọc `TT` của F29 (chỉ số đã đăng ký cho đội) trước, mọi tin còn lại vào `accept` của cổng (cổng gọi bộ định tuyến câu trả lời ngắn của F16, F32) — backend/src/cuunan/intake/channels/sms_twoway.py — DoD: T043 xanh
- [x] T049 [US4] [GĐ2+] [Vai B] [~1h] Gửi SMS bằng trường `sms` của mẫu F16, kiểm không dấu và độ dài trước khi gọi bộ nối — backend/src/cuunan/comms/channels/sms_send.py — DoD: T045 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): kiểm ngay trong bộ nối SMS chung của bản giả lập và bản thật sau này, không tách tệp riêng; bỏ bước kiểm thì kiểm thử đỏ — bằng chứng: backend/src/cuunan/intake/channels/sms.py, backend/tests/test_sms_twoway.py::test_a_bad_sms_never_reaches_the_provider
- [x] T050 [US4] [GĐ2+] [Vai E] [~1.5h] Mở rộng bản giả lập SMS của F05: độ trễ mạng mô phỏng, gửi lại, chia phần, nhãn "mô phỏng" ở dữ liệu API thay cho tiền tố trong chữ của tin (mặc định chọn 24/12, chờ Vai A quyết); lệnh `uv run python -m cuunan.intake.channels.sms_sim` gửi một tin tới API đang chạy — backend/src/cuunan/intake/channels/fake_sms.py — DoD: T042 đo được thời gian; phần SMS của T005 xanh; lệnh ở quickstart.md mục 4 chạy được — Cập nhật 24/12 (Claude, Minh chưa rà): lệnh nằm ở tệp riêng `sms_sim.py`, trao tin với máy chủ qua thư mục trạng thái, không điểm HTTP; đã chạy với `cuunan-api` ở OFFLINE; tin của kênh thật gửi hỏng không rơi về cổng giả lập — bằng chứng: backend/src/cuunan/intake/channels/fake_sms.py, backend/tests/test_sms_twoway.py::test_the_command_talks_to_a_running_server, backend/tests/test_channel_runtime.py::test_simulated_sms_runs_only_offline_or_by_name

---

## Phase 7: User Story 5 — Bản giả lập và một bộ kiểm thử hợp đồng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: chạy trọn luồng không cần tài khoản thật; bản thật chỉ bật khi qua cùng bộ kiểm thử.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T051 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử đầu–cuối ba kênh giả lập (đỏ): tin vào, biên nhận, tin trạng thái, ghim vị trí; nhãn "mô phỏng" trên hàng đợi sự vụ và hộp thư đi — web/e2e/channels.spec.ts — DoD: ca "three simulated channels end to end" đỏ
- [ ] T052 [P] [US5] [GĐ2+] [Vai B] [~1h] Viết kiểm thử bật kênh thật (đỏ): chưa có báo cáo, báo cáo có ca hỏng, hoặc lệch mã commit thì 409 kèm danh sách ca; báo cáo đạt thì bật và ghi `CHANNEL:TOGGLED` — backend/tests/test_channel_toggle.py — DoD: test_real_channel_requires_passing_contract_report đỏ
- [x] T053 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử bản giả lập (đỏ): chặn ổ cắm ra ngoài, ba bản giả lập không mở kết nối; tin ra có nhãn "mô phỏng" trong `GET /api/outbox` — backend/tests/test_channel_contract.py — DoD: test_simulators_no_network_and_labelled đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): chặn mọi ổ cắm trong lúc tin vào và tin ra; chạy với ba bản giả lập đã có (Zalo Bot, Telegram, SMS), chưa có bản của tài khoản chính thức và ứng dụng nhỏ — bằng chứng: backend/tests/test_channel_contract.py::test_simulators_no_network_and_labelled

### Cài đặt

- [ ] T054 [US5] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/channels/{channel}:mode` cho `quan_tri`, đọc báo cáo kiểm thử hợp đồng ở `infra/channels/` — backend/src/cuunan/api/channels.py — DoD: T052 xanh
- [x] T055 [US5] [GĐ2+] [Vai B] [~1h] Nhãn "mô phỏng" trên tin ra của bản giả lập và trong `GET /api/outbox` — backend/src/cuunan/comms/outbound.py — DoD: T053 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): nhãn là trường `simulated` của `GET /api/outbox/delivery`, điểm có trạng thái từng tin; `GET /api/outbox` chỉ có chữ của tin nên không đổi; màn hình là T056 — bằng chứng: backend/tests/test_channel_contract.py::test_simulators_no_network_and_labelled
- [ ] T056 [US5] [GĐ2+] [Vai D] [~2h] Nhãn kênh (tài khoản chính thức, ứng dụng nhỏ, SMS) và "mô phỏng" trên hàng đợi sự vụ và hộp thư đi của bàn trực — web/src/components/console/channel-badge.tsx — DoD: T051 xanh
- [ ] T057 [US5] [GĐ2+] [Vai E] [~2h] Chạy bộ kiểm thử hợp đồng với bản thật trên môi trường thử của nhà cung cấp, lưu báo cáo cho từng kênh (chỉ khi T001 có tài khoản) — infra/channels/README.md — DoD: báo cáo kèm mã commit; ca chưa đạt ghi rõ, không sửa ca

---

## Phase 8: User Story 6 — Không bỏ tin khi nhà cung cấp giới hạn tốc độ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: hàng gửi theo hạn mức, P1 trước, bỏ tin lỗi thời có ghi nhật ký.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [x] T058 [P] [US6] [GĐ2+] [Vai E] [~2h] Viết kiểm thử đợt 2.000 tin (đỏ): bản giả lập trả quá giới hạn theo lịch; 0 tin bỏ; mọi tin P1 gửi xong trước tin mức thấp hơn vào hàng cùng lúc — backend/tests/test_send_queue.py — DoD: test_rate_limited_burst_no_drop_p1_first đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): kịch bản 2.000 tin, ba lần nhà cung cấp bảo chậm lại, chạy với ba thứ tự ngẫu nhiên; bỏ phần xếp theo mức thì kiểm thử đỏ — bằng chứng: backend/tests/test_send_queue.py::test_rate_limited_burst_no_drop_p1_first
- [x] T059 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử tin lỗi thời (đỏ): tin "đội đang tới" chưa gửi bị thay bởi "đã an toàn" cùng người báo và sự vụ; tin cũ `da_thay`, có `CHANNEL:SUPERSEDED` — backend/tests/test_send_queue.py — DoD: test_superseded_message_not_sent đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): viết trước mã nhưng không chạy lúc còn đỏ; cố ý phá luật thay tin 4 kiểu thì kiểm thử đỏ; thêm ca tin cũ hẹn thử lại sau khi tin mới đã đi, và ca mã phiếu, hướng dẫn an toàn không bị thay — bằng chứng: backend/tests/test_send_queue.py::test_superseded_message_not_sent, backend/tests/test_send_queue.py::test_an_old_retry_does_not_go_out_after_the_newer_message
- [x] T060 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hạn mức (đỏ): với hạn mức 100 mỗi phút, không phút nào vượt; thời gian chờ ước tính đúng công thức — backend/tests/test_send_queue.py — DoD: test_quota_respected_and_eta đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): hạn mức giữ trong mọi khoảng 60 giây, kể cả giáp hai phút; bỏ hạn mức thì kiểm thử đỏ — bằng chứng: backend/tests/test_send_queue.py::test_quota_respected_and_eta
- [ ] T061 [P] [US6] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): bàn trực hiện độ dài hàng và thời gian chờ theo kênh — web/e2e/channels.spec.ts — DoD: ca "queue stats per channel" đỏ

### Cài đặt

- [x] T062 [US6] [GĐ2+] [Vai B] [~3h] Hàng gửi theo hạn mức: thùng thẻ theo kênh, lấy dòng theo mức ưu tiên hiện tại rồi thời điểm vào hàng, xử lý `rate_limited` không tính lượt hỏng — backend/src/cuunan/comms/outbound.py — DoD: T058, T060 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): thùng thẻ thay bằng đếm lời gọi trong 60 giây gần nhất, vì thùng thẻ cho gửi gấp đôi hạn mức lúc giáp phút; mức đọc từ kho sự vụ trước mỗi tin; mã 429 của Zalo và Telegram không tốn lượt thử — bằng chứng: backend/src/cuunan/comms/send_rate.py, backend/src/cuunan/comms/outbound.py, backend/tests/test_send_queue.py::test_server_sends_replies_of_p1_incidents_first
- [x] T063 [US6] [GĐ2+] [Vai B] [~1.5h] Thay tin lỗi thời trước khi gửi, ghi `CHANNEL:SUPERSEDED` — backend/src/cuunan/comms/outbound.py — DoD: T059 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): thay ngay trước khi gửi, chỉ giữa các tin trạng thái của cùng người báo và sự vụ; câu lệnh của bản Postgres chưa chạy với CSDL thật — bằng chứng: backend/src/cuunan/comms/outbound.py, backend/tests/test_send_queue.py::test_replacing_is_written_to_the_ledger_without_personal_data
- [ ] T064 [US6] [GĐ2+] [Vai D] [~2h] Khung "Kênh" trên bàn trực: độ dài hàng, thời gian chờ ước tính theo kênh, cập nhật qua sự kiện `outbox.queue` — web/src/components/console/channel-health.tsx — DoD: T061 xanh

---

## Phase 9: User Story 7 — Sức khỏe kênh và chuyển kênh dự phòng [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: người trực thấy kênh hỏng ngay; tin P1 có đường khác; khóa không lộ, xoay khóa không mất tin.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T065 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử khóa truy cập (đỏ): làm mới lỗi thì kênh `down` kèm giờ; tin không bỏ; tin P1 đi SMS sau 5 phút, tin khác chờ — backend/tests/test_channel_health.py — DoD: test_token_refresh_failure_marks_down_and_p1_falls_back đỏ
- [ ] T066 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử xoay khóa (đỏ): trong hạn chuyển giao, sự kiện ký bằng khóa trước được nhận; hết hạn thì bị từ chối; quét nhật ký, tin lỗi, trả về của API không thấy khóa — backend/tests/test_channel_health.py — DoD: test_secret_rotation_grace_and_no_leak đỏ
- [ ] T067 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử tắt kênh (đỏ): tắt tài khoản chính thức bằng cấu hình; SMS và ứng dụng nhỏ vẫn chạy; tin cần gửi qua kênh đã tắt đi tuyến dự phòng với lý do `CHANNEL_OFF` — backend/tests/test_channel_health.py — DoD: test_disabled_channel_routes_to_fallback đỏ
- [ ] T068 [P] [US7] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): kênh `down` hiện dải "mất kết nối từ HH:MM" trên bàn trực — web/e2e/channels.spec.ts — DoD: ca "channel down banner" đỏ

### Cài đặt

- [ ] T069 [US7] [GĐ2+] [Vai B] [~2.5h] Theo dõi sức khỏe kênh, làm mới khóa truy cập chủ động, ghi `CHANNEL:HEALTH`, bỏ qua kênh `down` cho sự vụ P1 sau ngưỡng — backend/src/cuunan/intake/channels/health.py — DoD: T065 xanh
- [ ] T070 [US7] [GĐ2+] [Vai B] [~1.5h] Điểm `POST /api/channels/{channel}:rotate-secret` cho `quan_tri`, ghi `CHANNEL:SECRET_ROTATED` không có khóa — backend/src/cuunan/api/channels.py — DoD: T066 xanh
- [ ] T071 [US7] [GĐ2+] [Vai B] [~1h] Bộ chọn tuyến bỏ kênh đã tắt — backend/src/cuunan/comms/routing.py — DoD: T067 xanh
- [ ] T072 [US7] [GĐ2+] [Vai D] [~1.5h] Dải cảnh báo sức khỏe kênh trong khung "Kênh" của bàn trực — web/src/components/console/channel-health.tsx — DoD: T068 xanh

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T073 [GĐ2+] [Vai B] [~1.5h] Bảng Postgres theo data-model.md mục 3, gồm ba cột thêm vào `citizen_outbox` — infra/db/schema.sql — DoD: `backend/tests/test_schema_sql.py` xanh
- [x] T074 [GĐ2+] [Vai B] [~0.5h] Thêm chín loại bản ghi `CHANNEL:*`, `ZBS:*`, `PIN:USED` vào bảng loại bản ghi của tài liệu tổng thể — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ chín loại kèm "F30" — Cập nhật 24/12 (Claude, Minh chưa rà): ghi rõ hai loại mã đã ghi (`CHANNEL:HEALTH`, `CHANNEL:SUPERSEDED`), bảy loại chưa có mã — bằng chứng: docs/tong-the/02-kien-truc.md mục 6.1
- [ ] T075 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F30 và các gói của ứng dụng nhỏ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F30; mục "Phụ thuộc" có `zmp-sdk` và công cụ dựng kèm giấy phép và lý do — Cập nhật 24/12 (Claude, Minh chưa rà): đã có dòng khai báo cho hàng gửi và SMS; chưa đánh dấu xong vì `zmp-sdk` và công cụ dựng chỉ có khi làm ứng dụng nhỏ (T040) — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md mục 2
- [ ] T076 [P] [GĐ2+] [Vai E] [~2h] Kiểm tải điểm nhận: 100 sự kiện mỗi giây trong 60 giây trên bản giả lập, đo phân vị 95 thời gian trả lời (SC-003) — backend/tests/test_webhook_load.py — DoD: test_webhook_ack_p95 xanh; số đo ghi vào quickstart.md mục 7
- [ ] T077 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE với ba bản giả lập, sửa lệnh sai — specs/030-zalo-oa-sms/quickstart.md — DoD: mọi lệnh chạy được, kết quả ghi kèm mã commit
- [ ] T078 [GĐ2+] [Vai E] [~1h] Đo tỉ lệ tin tới nơi theo từng tuyến trong thí điểm (SC-006) — specs/030-zalo-oa-sms/quickstart.md — DoD: bảng mục 7 có số theo tuyến kèm mã commit và khoảng thời gian đo

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F30 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết dùng bot nhắn tin, form web và SMS giả lập của F05.

### GĐ2+ (sau Chung kết)

Đợt 1 (làm được trên bản giả lập trước khi có tài khoản): nền tảng, nhận tin từ tài khoản chính thức, SMS hai chiều, bản giả lập và
bộ kiểm thử hợp đồng, hàng gửi theo hạn mức.

- T001 · Vai A · ~2h · chốt điều kiện với nhà cung cấp
- T002 · Vai B · ~2h · đối chiếu công thức chữ ký
- T003 · Vai E · ~1.5h · dữ liệu tổng hợp cho bản giả lập
- T004 · Vai B · ~1h · kiểm thử hợp đồng (đỏ)
- T005 · Vai E · ~2h · bộ kiểm thử hợp đồng chung (đỏ)
- T006 · Vai B · ~1.5h · hợp đồng
- T007 · Vai B · ~2h · giao diện bộ nối kiểu đẩy
- T008 · Vai B · ~1.5h · cấu hình kênh
- T009 · Vai B · ~1.5h · điểm nhận chung
- T010 · Vai B · ~1h · kiểm thử chữ ký sai (đỏ)
- T011 · Vai B · ~1h · kiểm thử gửi lại (đỏ)
- T012 · Vai B · ~1h · kiểm thử tin hợp lệ (đỏ)
- T013 · Vai B · ~1h · kiểm thử lưu trước (đỏ)
- T014 · Vai B · ~1h · kiểm thử ánh xạ (đỏ)
- T015 · Vai B · ~1h · kiểm thử mốc thời gian (đỏ)
- T016 · Vai B · ~3h · bộ nối nhận tài khoản chính thức
- T017 · Vai B · ~1.5h · cửa sổ trả lời
- T018 · Vai B · ~1h · trả lời ngay sau khi lưu
- T019 · Vai B · ~2h · bản giả lập tài khoản chính thức
- T042 · Vai B · ~1h · kiểm thử `CUU` (đỏ)
- T043 · Vai B · ~1h · kiểm thử tin tự do (đỏ)
- T044 · Vai B · ~1h · kiểm thử gửi lại SMS (đỏ)
- T045 · Vai B · ~1h · kiểm thử tin trả lời SMS (đỏ)
- T046 · Vai B · ~1h · kiểm thử SMS chia phần (đỏ)
- T047 · Vai B · ~3h · bộ nối SMS hai chiều
- T048 · Vai B · ~1h · thứ tự đọc trên số chung
- T049 · Vai B · ~1h · gửi SMS theo mẫu
- T050 · Vai E · ~1.5h · mở rộng bản giả lập SMS
- T051 · Vai E · ~1.5h · kiểm thử đầu–cuối ba kênh (đỏ)
- T052 · Vai B · ~1h · kiểm thử bật kênh thật (đỏ)
- T053 · Vai E · ~1h · kiểm thử bản giả lập (đỏ)
- T054 · Vai B · ~2h · bật tắt kênh
- T055 · Vai B · ~1h · nhãn mô phỏng ở hộp thư đi
- T056 · Vai D · ~2h · nhãn kênh trên bàn trực
- T058 · Vai E · ~2h · kiểm thử đợt 2.000 tin (đỏ)
- T059 · Vai B · ~1h · kiểm thử tin lỗi thời (đỏ)
- T060 · Vai B · ~1h · kiểm thử hạn mức (đỏ)
- T061 · Vai D · ~1h · kiểm thử giao diện hàng (đỏ)
- T062 · Vai B · ~3h · hàng gửi theo hạn mức
- T063 · Vai B · ~1.5h · thay tin lỗi thời
- T064 · Vai D · ~2h · khung "Kênh"

Đợt 2 (khi có tài khoản chính thức, mẫu được duyệt, ứng dụng nhỏ được duyệt; trước mùa bão 2027): mẫu tin chủ động, ứng dụng nhỏ,
sức khỏe kênh, chạy bộ kiểm thử với bản thật, hoàn thiện.

- T020 · Vai B · ~1h · kiểm thử ngoài cửa sổ (đỏ)
- T021 · Vai B · ~1h · kiểm thử trong cửa sổ (đỏ)
- T022 · Vai B · ~1h · kiểm thử ngoài khung giờ (đỏ)
- T023 · Vai B · ~1h · kiểm thử luật tuyến ZBS (đỏ)
- T024 · Vai B · ~1h · kiểm thử báo của nhà cung cấp (đỏ)
- T025 · Vai D · ~1.5h · kiểm thử giao diện danh mục mẫu (đỏ)
- T026 · Vai B · ~2h · danh mục mẫu ZBS
- T027 · Vai E · ~1h · tệp danh mục ban đầu
- T028 · Vai B · ~3h · bộ chọn tuyến
- T029 · Vai B · ~1.5h · luật tuyến ZBS
- T030 · Vai B · ~3h · bộ gửi thật tài khoản chính thức
- T031 · Vai B · ~1.5h · báo trạng thái mẫu
- T032 · Vai D · ~2.5h · khung mẫu tin chủ động
- T033 · Vai B · ~1h · kiểm thử mã ghim (đỏ)
- T034 · Vai B · ~1h · kiểm thử mã vị trí quá hạn (đỏ)
- T035 · Vai B · ~1h · kiểm thử mở thẳng (đỏ)
- T036 · Vai D · ~2h · kiểm thử giao diện ứng dụng nhỏ (đỏ)
- T037 · Vai B · ~2h · mã ghim
- T038 · Vai B · ~2.5h · điểm nhận ứng dụng nhỏ
- T039 · Vai D · ~3h · ứng dụng nhỏ
- T040 · Vai D · ~1.5h · gói ứng dụng nhỏ
- T041 · Vai B · ~1h · nút "Ghim vị trí"
- T057 · Vai E · ~2h · bộ kiểm thử với bản thật
- T065 · Vai B · ~1h · kiểm thử khóa truy cập (đỏ)
- T066 · Vai B · ~1h · kiểm thử xoay khóa (đỏ)
- T067 · Vai B · ~1h · kiểm thử tắt kênh (đỏ)
- T068 · Vai D · ~1h · kiểm thử dải cảnh báo (đỏ)
- T069 · Vai B · ~2.5h · sức khỏe kênh
- T070 · Vai B · ~1.5h · xoay khóa
- T071 · Vai B · ~1h · bỏ kênh đã tắt
- T072 · Vai D · ~1.5h · dải cảnh báo
- T073 · Vai B · ~1.5h · bảng Postgres
- T074 · Vai B · ~0.5h · loại bản ghi nhật ký
- T075 · Vai A · ~0.5h · khai báo AI
- T076 · Vai E · ~2h · kiểm tải điểm nhận
- T077 · Vai E · ~1h · quickstart
- T078 · Vai E · ~1h · đo tỉ lệ tới nơi

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F30-01 | `backend/tests/test_zalo_oa_inbound.py::test_bad_signature_rejected_and_logged` | T010, T016 |
| AC-F30-02 | `backend/tests/test_zalo_oa_inbound.py::test_redelivery_one_message_one_ticket` | T011, T016 |
| AC-F30-03 | `backend/tests/test_send_routing.py::test_outside_window_only_approved_zbs` | T020, T028, T029 |
| AC-F30-04 | `backend/tests/test_sms_twoway.py::test_cuu_creates_sms_message_and_ticket` | T042, T047, T050 |
| AC-F30-05 | `backend/tests/test_channel_contract.py::test_inbound_contract`, `backend/tests/test_channel_contract.py::test_outbound_contract`, `web/e2e/channels.spec.ts` (ca "three simulated channels end to end") | T005, T019, T051, T056 |
| AC-F30-06 | `backend/tests/test_send_queue.py::test_rate_limited_burst_no_drop_p1_first` | T058, T062 |
| AC-F30-07 | `backend/tests/test_zalo_oa_inbound.py::test_valid_event_creates_message_window_receipt` | T012, T017 |
| AC-F30-08 | `backend/tests/test_zalo_oa_inbound.py::test_ack_after_store_even_if_processing_fails`, `backend/tests/test_webhook_load.py::test_webhook_ack_p95` | T013, T018, T076 |
| AC-F30-09 | `backend/tests/test_zalo_oa_inbound.py::test_location_image_voice_mapping` | T014, T016 |
| AC-F30-10 | `backend/tests/test_zalo_oa_inbound.py::test_stale_or_future_timestamp_rejected` | T015, T016 |
| AC-F30-11 | `backend/tests/test_send_routing.py::test_inside_window_uses_window_message` | T021, T028 |
| AC-F30-12 | `backend/tests/test_send_routing.py::test_outside_provider_hours` | T022, T028 |
| AC-F30-13 | `backend/tests/policy/test_zbs_route.py::test_zbs_route_requires_approved_matching_version` | T023, T029 |
| AC-F30-14 | `backend/tests/test_zbs_catalog.py::test_rejected_or_revoked_template`, `web/e2e/channels.spec.ts` (ca "zbs catalog warning") | T024, T025, T031, T032 |
| AC-F30-15 | `backend/tests/test_miniapp_location.py::test_pin_link_single_use_attaches_location` | T033, T037, T041 |
| AC-F30-16 | `backend/tests/test_miniapp_location.py::test_expired_location_token_attaches_nothing`, `web/e2e/miniapp.spec.ts` (ca "expired asks again") | T034, T036, T038 |
| AC-F30-17 | `web/e2e/miniapp.spec.ts` (ca "purpose before permission", "denied still sends") | T036, T039 |
| AC-F30-18 | `backend/tests/test_miniapp_location.py::test_direct_open_creates_new_report_without_login` | T035, T038 |
| AC-F30-19 | `backend/tests/test_sms_twoway.py::test_free_text_sms_still_intaken` | T043, T047, T048 |
| AC-F30-20 | `backend/tests/test_sms_twoway.py::test_sms_redelivery_one_message` | T044, T047 |
| AC-F30-21 | `backend/tests/test_sms_twoway.py::test_sms_reply_unaccented_160` | T045, T049 |
| AC-F30-22 | `backend/tests/test_channel_toggle.py::test_real_channel_requires_passing_contract_report` | T052, T054 |
| AC-F30-23 | `backend/tests/test_channel_contract.py::test_simulators_no_network_and_labelled` | T053, T055 |
| AC-F30-24 | `backend/tests/test_send_queue.py::test_superseded_message_not_sent` | T059, T063 |
| AC-F30-25 | `backend/tests/test_send_queue.py::test_quota_respected_and_eta`, `web/e2e/channels.spec.ts` (ca "queue stats per channel") | T060, T061, T062, T064 |
| AC-F30-26 | `backend/tests/test_channel_health.py::test_token_refresh_failure_marks_down_and_p1_falls_back`, `web/e2e/channels.spec.ts` (ca "channel down banner") | T065, T068, T069, T072 |
| AC-F30-27 | `backend/tests/test_channel_health.py::test_secret_rotation_grace_and_no_leak` | T066, T070 |
| AC-F30-28 | `backend/tests/test_channel_health.py::test_disabled_channel_routes_to_fallback` | T067, T071 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F30**: `accept`, khóa idempotency, `ChannelAdapter` và `FakeSmsGateway` của F05 trước T007, T009, T047, T050; bộ mẫu có phiên
  bản, hàng tin ra và `TemplateMessageAdapter` của F16 trước T026, T028, T030, T062; danh mục luật của F18 trước T029; vai `quan_tri`
  của F26 trước T054, T070; bộ đọc `TT` của F29 trước T048; khung bàn trực của F12 trước T032, T056, T064.
- **Phase 1–2**: T001 trước T030, T047, T057 (bản thật); T002 trước T016; T003 trước T005, T019, T050; T004 trước T006; T006, T007
  trước mọi việc cài đặt; T008 trước T016, T062.
- **User Story 1**: T016 cần T009; T019 cần T003, T007.
- **User Story 2**: T028 cần T017 (cửa sổ) và T026; T029 trước khi T028 gọi tuyến `zbs`; T032 cần T031.
- **User Story 3**: T037 cần T030 (biên nhận qua tài khoản chính thức); T041 cần T037; T039 cần T040.
- **User Story 4**: T048 cần T047; T049 cần bộ mẫu F16.
- **User Story 5**: T054 cần T006 (`ChannelHealth`); T057 cần T001, T030, T047, T038.
- **User Story 6**: T062 mở rộng tiến trình gửi của F16; T063 cần T062; T064 cần T062.
- **User Story 7**: T069 cần T030; T071 cần T028; T072 cần T064.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T002, T004, T006–T019, T042–T049, T052, T054, T055, T059, T060, T062, T063;
       Vai E làm T003, T005, T050, T051, T053, T058; Vai D làm T056, T061, T064; Vai A làm T001.
Đợt 2: Vai B làm T020–T024, T026, T028–T031, T033–T035, T037, T038, T041, T065–T067, T069–T071, T073, T074;
       Vai D làm T025, T032, T036, T039, T040, T068, T072; Vai E làm T027, T057, T076–T078; Vai A làm T075.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1, 4 trước: nhận tin thật an toàn là lý do F30 tồn tại; làm và kiểm được hoàn toàn trên bản giả lập.
2. User Story 5, 6 trong đợt 1: bộ kiểm thử hợp đồng và hàng gửi không bỏ tin phải có trước khi bật bất kỳ kênh thật nào.
3. User Story 2, 3, 7 ở đợt 2, khi có tài khoản, mẫu và ứng dụng nhỏ được duyệt.
4. Không bật bản thật của kênh nào trước khi T057 có báo cáo đạt cho kênh đó.
5. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/030-zalo-oa-sms` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).
