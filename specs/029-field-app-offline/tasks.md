---
description: "Danh sách việc của F29 — Ứng dụng hiện trường ngoại tuyến"
---

# Tasks: F29 — Ứng dụng hiện trường ngoại tuyến

**Đầu vào (Input)**: `specs/029-field-app-offline/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F29 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi đội, máy, số điện thoại trong kiểm thử là tổng hợp.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt thông số và thử kỹ thuật phần lưu trên máy trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~1h] Chốt ngưỡng im lặng, chu kỳ vị trí, hạn lưu vệt, giới hạn ảnh, cú pháp SMS và câu chữ màn hình đồng ý chia sẻ vị trí — specs/029-field-app-offline/research.md — DoD: bảng "Câu hỏi chờ người khác trả lời" có câu trả lời hoặc giữ giả định kèm người chốt và ngày
- [ ] T002 [GĐ2+] [Vai D] [~3h] Phép thử R-02: tệp kê khai, tiến trình nền tự viết, phạm vi `/hien-truong`, mở lạnh khi tắt mạng trên trình duyệt di động mô phỏng với Next.js 16 — specs/029-field-app-offline/research.md — DoD: R-02 ghi "đạt" hoặc "không đạt", thời gian mở lạnh đo được, cấu hình máy
- [ ] T003 [GĐ2+] [Vai E] [~1.5h] Công cụ cắt và bật mạng, khởi động lại trình duyệt, đặt lệch đồng hồ cho kiểm thử giao diện — web/e2e/fixtures/network.ts — DoD: một kiểm thử mẫu cắt mạng rồi bật lại chạy xanh

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, kho phía máy chủ, danh tính máy và kho phía máy dùng chung cho mọi story.

- [ ] T004 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử hợp đồng (đỏ): `FieldAction` (chữ ký bắt buộc trừ SMS, `rejected` phải có lý do), `FieldConflict` (xử lý phải có người, vai, lý do), `TeamTrackPoint`, `TeamSilenceAlert`, `FieldDevice` — backend/tests/test_field_models.py — DoD: test_field_contracts_validate đỏ
- [ ] T005 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử danh tính máy (đỏ): đăng ký bởi `chi_huy`, chữ ký hợp lệ được nhận, chữ ký sai bị từ chối, máy đã thu hồi bị từ chối — backend/tests/test_field_devices.py — DoD: test_device_registration_and_signature đỏ
- [ ] T006 [GĐ2+] [Vai B] [~1.5h] Hợp đồng `FieldAction`, `FieldConflict`, `TeamTrackPoint`, `TeamSilenceAlert`, `FieldDevice` có validator — backend/src/cuunan/field/models.py — DoD: T004 xanh; pyright 0 lỗi
- [ ] T007 [GĐ2+] [Vai B] [~1.5h] Kho trong bộ nhớ: thao tác theo `action_id`, theo `(device_id, seq)`, mục xung đột, vệt, nhắc im lặng, máy — backend/src/cuunan/field/store.py — DoD: kho nằm trong `CommandCenter` như các kho khác; T004 vẫn xanh
- [ ] T008 [GĐ2+] [Vai B] [~2h] Đăng ký, thu hồi máy và kiểm chữ ký ECDSA P-256 theo research.md R-06; thêm phụ thuộc `cryptography` vào `backend/pyproject.toml` — backend/src/cuunan/field/devices.py — DoD: T005 xanh; `python tools/check_licenses.py` sạch
- [ ] T009 [GĐ2+] [Vai D] [~3h] Kho phía máy: IndexedDB bốn kho (data-model.md mục 6), khóa mã hóa không xuất được, cặp khóa ký, phiên bản lược đồ — web/src/lib/field/store.ts — DoD: `pnpm typecheck` sạch; dữ liệu còn sau khi tải lại trang (kiểm tay ghi vào quickstart.md)

---

## Phase 3: User Story 1 — Thao tác của đội không mất khi mất sóng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: thao tác bấm lúc mất mạng được giữ và ghi nhận đúng một lần, đúng thứ tự.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T010 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử áp lô (đỏ): lô "Nhận", "Đã tới", "Đã đưa ra an toàn" của một máy được áp theo `seq`, sự vụ đóng, mỗi thao tác một `FIELD:ACTION` — backend/tests/test_field_sync.py — DoD: test_offline_actions_applied_in_order_once đỏ
- [ ] T011 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử gửi lại (đỏ): cùng thao tác gửi 3 lần trả cùng kết quả, một bản ghi nhật ký — backend/tests/test_field_sync.py — DoD: test_resend_is_idempotent đỏ
- [ ] T012 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử đồng hồ (đỏ): máy lệch 7 phút cho giờ bấm hiệu chỉnh đúng; lệch quá 12 giờ hoặc chạy lùi gắn cờ không tin được — backend/tests/test_field_sync.py — DoD: test_clock_skew_recorded_and_corrected đỏ
- [ ] T013 [P] [US1] [GĐ2+] [Vai D] [~2h] Viết kiểm thử giao diện mất mạng (đỏ): cắt mạng, bấm hai nút, thấy "chờ đồng bộ", khởi động lại trình duyệt, thẻ và hàng còn, bật mạng, máy chủ có đúng hai thao tác — web/e2e/field-offline.spec.ts — DoD: ca "queued actions survive restart" đỏ

### Cài đặt

- [ ] T014 [US1] [GĐ2+] [Vai B] [~3h] Dịch vụ đồng bộ: nhận lô, sắp theo `seq`, chống trùng theo `action_id`, áp thao tác hợp lệ qua `team_update`, trả kết quả từng thao tác — backend/src/cuunan/field/sync.py — DoD: T010, T011 xanh
- [ ] T015 [US1] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/field/sync`, `GET /api/field/cards`, tính độ lệch đồng hồ theo research.md R-04 — backend/src/cuunan/api/field.py — DoD: T011, T012 xanh qua HTTP
- [ ] T016 [US1] [GĐ2+] [Vai B] [~1.5h] Mở rộng `team_update` nhận `action_id`, giờ bấm hiệu chỉnh, kênh; ghi `FIELD:ACTION` thay cho bản ghi chung — backend/src/cuunan/service/center.py — DoD: `backend/tests/test_center_flow.py::test_full_rescue_flow` vẫn xanh; T010 xanh
- [ ] T017 [US1] [GĐ2+] [Vai D] [~3h] Hàng thao tác phía máy: sinh `action_id` và `seq`, ký, xếp hàng, gửi lại có lùi dần, áp kết quả, nhãn "chờ đồng bộ" — web/src/lib/field/queue.ts — DoD: T013 xanh
- [ ] T018 [US1] [GĐ2+] [Vai D] [~3h] Màn hình ứng dụng hiện trường ở tuyến `/hien-truong`: danh sách thẻ từ kho trên máy, bốn nút, nhãn chế độ "mất mạng"; tách `TaskCard` của `web/src/components/console/field-view.tsx` sang `web/src/components/field/task-card.tsx` dùng chung cho cả trang cần mạng của F15 — web/src/app/(field)/hien-truong/page.tsx — DoD: T013 xanh; trang `/doi` vẫn hiện thẻ như trước (`web/e2e/smoke.spec.ts` xanh); chuỗi giao diện tiếng Việt có dấu

---

## Phase 4: User Story 2 — Xung đột được đưa cho người, không tự chọn bên thắng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: thao tác mâu thuẫn với máy chủ thành mục xung đột cho cán bộ trực.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T019 [P] [US2] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử bảng phân loại (đỏ): mọi cặp (loại thao tác, trạng thái sự vụ, đội còn được giao hay không, kết quả đã có) cho đúng phân loại của research.md R-05; thao tác sau của cùng sự vụ dừng theo mục xung đột — backend/tests/test_field_conflicts.py — DoD: test_classification_table đỏ
- [ ] T020 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử giao lại (đỏ): sự vụ giao đội khác lúc đội mất mạng; thao tác của đội cũ không áp, có một mục xung đột mang hai phía — backend/tests/test_field_conflicts.py — DoD: test_reassigned_incident_creates_conflict đỏ
- [ ] T021 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử xử lý (đỏ): `apply` đi qua hàm chuyển trung tâm và bị từ chối khi không còn hợp lệ; `ignore` và `evidence` cần lý do; vai `doi_truong` bị từ chối — backend/tests/test_field_conflicts.py — DoD: test_resolve_apply_goes_through_transition đỏ
- [ ] T022 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trùng kết quả (đỏ): sự vụ đã đóng do chính đội báo qua SMS, thao tác cùng kết quả từ ứng dụng thành bằng chứng, không mục xung đột — backend/tests/test_field_conflicts.py — DoD: test_same_outcome_becomes_evidence đỏ
- [ ] T023 [P] [US2] [GĐ2+] [Vai D] [~2h] Viết kiểm thử giao diện (đỏ): thẻ của đội hiện "đang chờ bàn trực xác nhận" và khóa nút; bàn trực thấy mục xung đột và xử lý được — web/e2e/field-conflicts.spec.ts — DoD: ca "conflict blocks further actions", "operator resolves conflict" đỏ

### Cài đặt

- [ ] T024 [US2] [GĐ2+] [Vai B] [~3h] Bộ phân loại và hàng xung đột; gắn vào dịch vụ đồng bộ; ghi `FIELD:CONFLICT` — backend/src/cuunan/field/conflicts.py — DoD: T019, T020, T022 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): máy chủ đã giữ lần bấm muộn của đội bị rút lệnh và báo bàn trực (service/team_presses.py); chưa có mục xung đột để người chọn cách xử lý, nên chưa đạt — bằng chứng: backend/tests/test_recall_and_silence.py
- [ ] T025 [US2] [GĐ2+] [Vai B] [~1.5h] Điểm `GET /api/field/conflicts`, `POST /api/field/conflicts/{id}:resolve`, sự kiện `field.conflict` — backend/src/cuunan/api/field.py — DoD: T021 xanh
- [ ] T026 [US2] [GĐ2+] [Vai D] [~1.5h] Trạng thái thẻ "đang chờ bàn trực xác nhận", khóa nút của sự vụ đó — web/src/components/field/task-card.tsx — DoD: ca "conflict blocks further actions" của T023 xanh
- [ ] T027 [US2] [GĐ2+] [Vai D] [~2.5h] Khung "Xung đột hiện trường" trên bàn trực: hai phía, ba nút xử lý, ô lý do — web/src/components/console/field-conflicts.tsx — DoD: ca "operator resolves conflict" của T023 xanh

---

## Phase 5: User Story 3 — Kiểm tra an toàn đội bằng vệt vị trí [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bàn trực được nhắc gọi khi đội im lặng; vệt chỉ ghi khi có đồng ý và có nhiệm vụ.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T028 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử nhắc im lặng (đỏ): đồng hồ giả qua 30 phút không vị trí hay thao tác; có `TeamSilenceAlert` và `TEAM:SILENT`; trạng thái sự vụ, đội, hàng tin ra không đổi — backend/tests/test_team_safety.py — DoD: test_silence_alert_after_threshold_no_state_change đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đã có kiểm thử bản nhỏ ở bàn trực (mốc 10 và 30 phút, không đổi trạng thái); chưa có vệt vị trí nên chưa đạt — bằng chứng: backend/tests/test_recall_and_silence.py
- [ ] T029 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử điều kiện ghi vệt (đỏ): chưa bật chia sẻ hoặc không có nhiệm vụ đang tới, đã tới thì điểm bị bỏ, không lưu — backend/tests/test_team_safety.py — DoD: test_track_requires_consent_and_active_mission đỏ
- [ ] T030 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử đóng nhắc (đỏ): "đã gọi" ghi người gọi, kết quả, thời điểm; nhắc chỉ xuất hiện lại sau một khoảng im lặng mới — backend/tests/test_team_safety.py — DoD: test_checked_alert_logged_and_rearmed đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): đã có kiểm thử ghi kết quả gọi đội và báo lại sau khoảng im lặng mới; tệp test_team_safety.py viết cùng ứng dụng — bằng chứng: backend/tests/test_recall_and_silence.py
- [ ] T031 [P] [US3] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): dòng nhắc hiện trên bàn trực kèm vị trí cuối; bấm "đã gọi" đóng nhắc; nút chia sẻ vị trí trên ứng dụng bật tắt được — web/e2e/team-safety.spec.ts — DoD: ca "silence row and check", "location sharing toggle" đỏ

### Cài đặt

- [ ] T032 [US3] [GĐ2+] [Vai B] [~2h] Nhận vệt, kiểm điều kiện ghi, xóa theo hạn lưu kèm bản ghi tổng hợp — backend/src/cuunan/field/tracking.py — DoD: T029 xanh
- [ ] T033 [US3] [GĐ2+] [Vai B] [~2h] Theo dõi im lặng chạy trong `tick` của `CommandCenter`, tính mốc cuối nghe được từ vệt, thao tác, SMS; ngưỡng là cấu hình `team_silence_minutes` (mặc định 30, biến `CUUNAN_TEAM_SILENCE_MINUTES` trong `backend/src/cuunan/config.py` và `backend/env.example`); điểm `GET /api/field/silence`, `POST …:checked` — backend/src/cuunan/field/safety.py — DoD: T028, T030 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): đã có theo dõi trong tick() từ nút bấm và tin của kênh đội, thêm mốc CUUNAN_TEAM_ACCEPT_MINUTES (10), ghi kết quả qua POST /api/teams/{team_id}/contact; còn vệt vị trí, SMS và điểm /api/field/silence — bằng chứng: backend/tests/test_recall_and_silence.py
- [ ] T034 [US3] [GĐ2+] [Vai D] [~2.5h] Màn đồng ý và nút chia sẻ vị trí; theo dõi vị trí khi có nhiệm vụ đang tới, đã tới; gửi gom — web/src/lib/field/tracking.ts — DoD: ca "location sharing toggle" của T031 xanh
- [ ] T035 [US3] [GĐ2+] [Vai D] [~2.5h] Dòng nhắc "đội im lặng" và lớp vệt đội trên bản đồ của bàn trực — web/src/components/console/team-safety.tsx — DoD: ca "silence row and check" của T031 xanh

---

## Phase 6: User Story 4 — Ảnh bằng chứng từ hiện trường [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: ảnh vào đúng sự vụ, gửi sau thao tác, không ra nước ngoài.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T036 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử ảnh vào sổ bằng chứng (đỏ): ảnh mang giờ, tọa độ, tên đội; chặn ổ cắm ra ngoài trong kiểm thử, không lời gọi nào — backend/tests/test_field_photos.py — DoD: test_photo_goes_to_incident_evidence_no_egress đỏ
- [ ] T037 [P] [US4] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử thứ tự gửi (đỏ): 10 ảnh và 2 thao tác chờ; thao tác tới máy chủ trước, ảnh theo thứ tự chụp, mỗi ảnh một lần — web/e2e/field-offline.spec.ts — DoD: ca "status before photos, once each" đỏ
- [ ] T038 [P] [US4] [GĐ2+] [Vai B] [~1h] Viết kiểm thử từ chối (đỏ): ảnh quá giới hạn trả 413; sự vụ đã giao đội khác trả 409; lý do tiếng Việt — backend/tests/test_field_photos.py — DoD: test_photo_rejected_when_too_big_or_reassigned đỏ

### Cài đặt

- [ ] T039 [US4] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/field/photos`: chống trùng theo `photo_id`, kiểm kích thước và chữ ký tệp JPEG hoặc WebP, lưu ảnh vào kho bằng chứng, tạo `EvidenceItem` loại `anh`; thêm phụ thuộc `python-multipart` — backend/src/cuunan/field/photos.py — DoD: T036, T038 xanh; `python tools/check_licenses.py` sạch
- [ ] T040 [US4] [GĐ2+] [Vai D] [~3h] Chụp, nén trên máy theo research.md R-08, xếp hàng sau thao tác trạng thái — web/src/lib/field/photos.ts — DoD: T037 xanh
- [ ] T041 [US4] [GĐ2+] [Vai D] [~1h] Nhãn "chưa gửi được" kèm lý do và nút xóa ảnh trên thẻ — web/src/components/field/task-card.tsx — DoD: kiểm tay theo quickstart.md mục 4

---

## Phase 7: User Story 5 — Dữ liệu người dân chỉ ở trên máy đội khi cần [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: xóa liên lạc khi không còn cần, thu hồi máy mất, mã hóa khi lưu.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T042 [P] [US5] [GĐ2+] [Vai B] [~1h] Viết kiểm thử danh sách xóa (đỏ): trả lời đồng bộ có `purge` cho sự vụ đã đóng, đã giao đội khác, đã hủy; thẻ của đội khác không có trường liên lạc — backend/tests/test_field_sync.py — DoD: test_sync_response_purges_closed_and_reassigned đỏ
- [ ] T043 [P] [US5] [GĐ2+] [Vai D] [~2h] Viết kiểm thử quét kho lưu (đỏ): sau khi sự vụ đóng hoặc giao lại và máy đồng bộ, quét IndexedDB không thấy số liên lạc; trước đó, đọc kho bằng công cụ khác không thấy số ở dạng đọc được — web/e2e/field-privacy.spec.ts — DoD: ca "purged after close and reassign", "storage is not readable" đỏ
- [ ] T044 [P] [US5] [GĐ2+] [Vai B] [~1h] Viết kiểm thử thu hồi (đỏ): máy đã thu hồi gọi mọi điểm bị từ chối kèm `wipe_all`; nhật ký có `FIELD:DEVICE_REVOKED` — backend/tests/test_field_devices.py — DoD: test_revoked_device_rejected_and_told_to_wipe đỏ

### Cài đặt

- [ ] T045 [US5] [GĐ2+] [Vai B] [~1.5h] Tính `purge` trong dịch vụ đồng bộ; bỏ trường liên lạc khỏi thẻ không còn giao — backend/src/cuunan/field/sync.py — DoD: T042 xanh
- [ ] T046 [US5] [GĐ2+] [Vai B] [~1h] Điểm thu hồi và trả `wipe_all` ở mọi điểm của máy — backend/src/cuunan/api/field.py — DoD: T044 xanh
- [ ] T047 [US5] [GĐ2+] [Vai D] [~2h] Xóa phía máy theo `purge` và `wipe_all`: xóa khóa trước, dữ liệu sau; mã hóa trường liên lạc bằng khóa không xuất được — web/src/lib/field/store.ts — DoD: T043 xanh
- [ ] T048 [US5] [GĐ2+] [Vai D] [~1.5h] Danh sách máy của đội và nút "báo mất máy" trên bàn trực — web/src/components/console/field-devices.tsx — DoD: kiểm tay theo quickstart.md mục 5; T044 vẫn xanh

---

## Phase 8: User Story 6 — Gửi trạng thái bằng SMS khi không có dữ liệu di động [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: SMS cú pháp ngắn có tác dụng như bấm nút, chỉ từ số đã đăng ký.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T049 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử SMS đúng cú pháp (đỏ): `TT <mã> 3` từ số đã đăng ký đóng sự vụ như bấm nút, mang kênh SMS; nhận cả chữ thường, có dấu, khoảng trắng thừa; tin trả lời của bản giả lập không dấu, ≤ 160 ký tự, có tiền tố `[MO PHONG]` — backend/tests/test_field_sms.py — DoD: test_sms_status_like_button đỏ
- [ ] T050 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử SMS sai (đỏ): sai cú pháp, số nút 5, mã phiếu không có, số của đội chưa từng được giao, số chưa đăng ký; trạng thái sự vụ không đổi; dòng an ninh không chứa số thô; tin "TT nha toi ngap" và "TT 7K3P 3" từ số chưa đăng ký đi vào cổng tiếp nhận như tin người dân — backend/tests/test_field_sms.py — DoD: test_sms_bad_syntax_and_stranger_change_nothing đỏ
- [ ] T051 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử SMS rồi ứng dụng (đỏ): cùng trạng thái qua SMS rồi qua ứng dụng, sự vụ đổi một lần, thao tác sau thành bằng chứng — backend/tests/test_field_sms.py — DoD: test_sms_then_app_same_action_once đỏ
- [ ] T067 [P] [US6] [GĐ2+] [Vai B] [~1h] Viết kiểm thử luật tin trả lời đội (đỏ): tin SMS trả lời cho đội chỉ đi khi dùng một trong ba mẫu cố định của contracts/sms-status.md, không dấu, ≤ 160 ký tự, và tới đúng số đã đăng ký của một đội; nội dung khác hoặc số chưa đăng ký thì bị chặn; tin ở bản giả lập không tới bộ nối thật — backend/tests/policy/test_team_sms_reply.py — DoD: test_team_sms_reply_rule đỏ

### Cài đặt

- [ ] T052 [US6] [GĐ2+] [Vai B] [~2.5h] Bộ đọc SMS trạng thái và gắn vào bộ nối SMS của F05 trước luồng tin kêu cứu, theo contracts/sms-status.md — backend/src/cuunan/field/sms.py — DoD: T049, T050, T051 xanh
- [ ] T068 [US6] [GĐ2+] [Vai B] [~1.5h] Luật chính sách cho hành động `GUI_TIN_DOI` (số luật do chủ F18 cấp, F29 không tự đánh số), gọi qua `self.policy.check` trước mọi tin trả lời của bộ đọc SMS, như `_send` đang làm cho tin người dân — backend/src/cuunan/policy/rules/pol_team_sms_reply.py — DoD: T067 xanh; `docs/POLICY.md` có dòng luật mới kèm "F29"
- [ ] T053 [US6] [GĐ2+] [Vai E] [~1.5h] Kịch bản SMS tổng hợp cho bộ giả lập (đúng, sai, số lạ, gửi lại) — data/reference/field_sms_sim.json — DoD: T049 chạy trên kịch bản này; không số điện thoại có dáng thật (hook dự án không cảnh báo)
- [ ] T054 [US6] [GĐ2+] [Vai D] [~1h] Nhãn kênh "SMS" và "mô phỏng" trên dòng thời gian sự vụ của bàn trực — web/src/components/console/incident-detail.tsx — DoD: kiểm tay theo quickstart.md mục 6

---

## Phase 9: User Story 7 — Cài và chạy như một ứng dụng, có bộ nối thay thế [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: cài từ trình duyệt, mở lạnh khi mất mạng, cùng hợp đồng cho bộ nối thay thế, nâng cấp không mất hàng.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T055 [P] [US7] [GĐ2+] [Vai D] [~2h] Viết kiểm thử cài và mở lạnh (đỏ): mở khi có mạng, tắt mạng, mở lạnh, thấy thẻ và bốn nút, đo thời gian — web/e2e/field-install.spec.ts — DoD: ca "cold start offline" đỏ
- [ ] T056 [P] [US7] [GĐ2+] [Vai B] [~2h] Viết bộ kiểm thử hợp đồng thao tác chạy với `app`, `miniapp_sim`, `sms_sim` theo contracts/field-action-contract.md — backend/tests/test_field_contract.py — DoD: test_action_contract đỏ với `miniapp_sim`
- [ ] T057 [P] [US7] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử nâng cấp (đỏ): có thao tác chờ, phát hành bản mới, bản mới chỉ kích hoạt khi hàng đã gửi hoặc đã chuyển nguyên vẹn — web/e2e/field-install.spec.ts — DoD: ca "upgrade keeps queue" đỏ

### Cài đặt

- [ ] T058 [US7] [GĐ2+] [Vai D] [~3h] Tệp kê khai tĩnh gắn qua `metadata.manifest` của layout `/hien-truong`, biểu tượng, tiến trình nền `web/public/sw-hien-truong.js` đăng ký với phạm vi `/hien-truong` và lưu vỏ ứng dụng theo phiên bản (research.md R-02) — web/public/hien-truong/manifest.webmanifest — DoD: T055 xanh; trang bàn trực không có thẻ liên kết tới tệp kê khai
- [ ] T059 [US7] [GĐ2+] [Vai B] [~2.5h] Giao diện bộ nối `FieldChannel` và bộ giả lập ứng dụng nhỏ trong ứng dụng nhắn tin — backend/src/cuunan/field/adapters/miniapp_sim.py — DoD: T056 xanh với cả ba tham số
- [ ] T060 [US7] [GĐ2+] [Vai D] [~2h] Luồng nâng cấp: tiến trình nền mới chờ tới khi hàng rỗng hoặc người dùng bấm cập nhật, chuyển lược đồ có phiên bản — web/src/lib/field/update.ts — DoD: T057 xanh
- [ ] T061 [US7] [GĐ2+] [Vai E] [~1h] Đo mở lạnh trên điện thoại tầm trung thật, ghi số và đời máy — specs/029-field-app-offline/quickstart.md — DoD: số đo kèm mã commit trong quickstart.md mục 7

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T062 [GĐ2+] [Vai B] [~1.5h] Bảng Postgres `field_device`, `field_action`, `field_conflict`, `team_track_point`, `team_silence_alert` — infra/db/schema.sql — DoD: `backend/tests/test_schema_sql.py` xanh
- [ ] T063 [GĐ2+] [Vai B] [~0.5h] Thêm bảy loại bản ghi `FIELD:*`, `TEAM:SILENT*` vào bảng loại bản ghi của tài liệu tổng thể — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ bảy loại kèm "F29"
- [ ] T064 [P] [GĐ2+] [Vai E] [~3h] Kiểm thử mất mạng ngẫu nhiên: 200 thao tác trên 5 máy, cắt mạng và khởi động lại ngẫu nhiên có hạt giống; không mất, không trùng (SC-001) — backend/tests/test_field_chaos.py — DoD: test_random_partitions_no_loss_no_dup xanh với 20 hạt giống
- [ ] T065 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F29 và hai phụ thuộc mới (`cryptography`, `python-multipart`) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F29; mục "Phụ thuộc" có hai gói kèm giấy phép và lý do
- [ ] T066 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/029-field-app-offline/quickstart.md — DoD: mọi lệnh chạy được, kết quả ghi kèm mã commit

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F29 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: ở Chung kết, đội dùng thẻ và bốn nút cần mạng của F15.

### GĐ2+ (sau Chung kết)

Đợt 1 (thí điểm cùng đội cứu hộ tình nguyện, trước mùa lũ 2027): nền tảng, User Story 1, 2, 5.

- T001 · Vai A · ~1h · chốt thông số
- T002 · Vai D · ~3h · phép thử lưu trên máy
- T003 · Vai E · ~1.5h · công cụ cắt mạng
- T004 · Vai B · ~1h · kiểm thử hợp đồng (đỏ)
- T005 · Vai B · ~1h · kiểm thử danh tính máy (đỏ)
- T006 · Vai B · ~1.5h · hợp đồng
- T007 · Vai B · ~1.5h · kho
- T008 · Vai B · ~2h · danh tính máy
- T009 · Vai D · ~3h · kho phía máy
- T010 · Vai B · ~1h · kiểm thử áp lô (đỏ)
- T011 · Vai B · ~1h · kiểm thử gửi lại (đỏ)
- T012 · Vai B · ~1h · kiểm thử đồng hồ (đỏ)
- T013 · Vai D · ~2h · kiểm thử mất mạng (đỏ)
- T014 · Vai B · ~3h · dịch vụ đồng bộ
- T015 · Vai B · ~2h · điểm đồng bộ
- T016 · Vai B · ~1.5h · mở rộng `team_update`
- T017 · Vai D · ~3h · hàng thao tác
- T018 · Vai D · ~3h · màn hình hiện trường
- T019 · Vai B · ~1.5h · kiểm thử bảng phân loại (đỏ)
- T020 · Vai B · ~1h · kiểm thử giao lại (đỏ)
- T021 · Vai B · ~1h · kiểm thử xử lý (đỏ)
- T022 · Vai B · ~1h · kiểm thử trùng kết quả (đỏ)
- T023 · Vai D · ~2h · kiểm thử giao diện xung đột (đỏ)
- T024 · Vai B · ~3h · bộ phân loại
- T025 · Vai B · ~1.5h · điểm xung đột
- T026 · Vai D · ~1.5h · thẻ chờ xác nhận
- T027 · Vai D · ~2.5h · khung xung đột
- T042 · Vai B · ~1h · kiểm thử danh sách xóa (đỏ)
- T043 · Vai D · ~2h · kiểm thử quét kho (đỏ)
- T044 · Vai B · ~1h · kiểm thử thu hồi (đỏ)
- T045 · Vai B · ~1.5h · danh sách xóa
- T046 · Vai B · ~1h · thu hồi
- T047 · Vai D · ~2h · xóa phía máy
- T048 · Vai D · ~1.5h · báo mất máy

Đợt 2 (mùa lũ 2027): an toàn đội, ảnh, SMS, cài đặt và bộ nối thay thế, hoàn thiện.

- T028 · Vai B · ~1h · kiểm thử nhắc im lặng (đỏ)
- T029 · Vai B · ~1h · kiểm thử điều kiện vệt (đỏ)
- T030 · Vai B · ~1h · kiểm thử đóng nhắc (đỏ)
- T031 · Vai D · ~1.5h · kiểm thử giao diện an toàn đội (đỏ)
- T032 · Vai B · ~2h · nhận vệt
- T033 · Vai B · ~2h · theo dõi im lặng
- T034 · Vai D · ~2.5h · chia sẻ vị trí
- T035 · Vai D · ~2.5h · dòng nhắc, lớp vệt
- T036 · Vai B · ~1h · kiểm thử ảnh (đỏ)
- T037 · Vai D · ~1.5h · kiểm thử thứ tự gửi (đỏ)
- T038 · Vai B · ~1h · kiểm thử từ chối ảnh (đỏ)
- T039 · Vai B · ~2h · điểm ảnh
- T040 · Vai D · ~3h · chụp, nén
- T041 · Vai D · ~1h · nhãn ảnh lỗi
- T049 · Vai B · ~1h · kiểm thử SMS đúng (đỏ)
- T050 · Vai B · ~1h · kiểm thử SMS sai (đỏ)
- T051 · Vai B · ~1h · kiểm thử SMS rồi ứng dụng (đỏ)
- T052 · Vai B · ~2.5h · bộ đọc SMS
- T053 · Vai E · ~1.5h · kịch bản SMS giả lập
- T054 · Vai D · ~1h · nhãn kênh
- T067 · Vai B · ~1h · kiểm thử luật tin trả lời đội (đỏ)
- T068 · Vai B · ~1.5h · luật tin trả lời đội
- T055 · Vai D · ~2h · kiểm thử cài, mở lạnh (đỏ)
- T056 · Vai B · ~2h · kiểm thử hợp đồng thao tác (đỏ)
- T057 · Vai D · ~1.5h · kiểm thử nâng cấp (đỏ)
- T058 · Vai D · ~3h · tệp kê khai, tiến trình nền
- T059 · Vai B · ~2.5h · bộ nối thay thế giả lập
- T060 · Vai D · ~2h · luồng nâng cấp
- T061 · Vai E · ~1h · đo mở lạnh
- T062 · Vai B · ~1.5h · bảng Postgres
- T063 · Vai B · ~0.5h · loại bản ghi nhật ký
- T064 · Vai E · ~3h · kiểm thử mất mạng ngẫu nhiên
- T065 · Vai A · ~0.5h · khai báo AI
- T066 · Vai E · ~1h · quickstart

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F29-01 | `backend/tests/test_field_sync.py::test_offline_actions_applied_in_order_once`, `web/e2e/field-offline.spec.ts` (ca "queued actions survive restart") | T010, T013, T014, T017 |
| AC-F29-02 | `backend/tests/test_field_conflicts.py::test_reassigned_incident_creates_conflict`; phần đã chạy ở bàn trực: `backend/tests/test_recall_and_silence.py::test_a_late_report_does_not_touch_the_new_team` | T020, T024 |
| AC-F29-03 | `backend/tests/test_team_safety.py::test_silence_alert_after_threshold_no_state_change`; phần đã chạy ở bàn trực: `backend/tests/test_recall_and_silence.py::test_a_team_on_the_way_is_alerted_after_silence_since_its_last_news` | T028, T033 |
| AC-F29-04 | `backend/tests/test_field_photos.py::test_photo_goes_to_incident_evidence_no_egress` | T036, T039 |
| AC-F29-05 | `backend/tests/test_field_sync.py::test_sync_response_purges_closed_and_reassigned`, `web/e2e/field-privacy.spec.ts` (ca "purged after close and reassign") | T042, T043, T045, T047 |
| AC-F29-06 | `backend/tests/test_field_sms.py::test_sms_status_like_button` | T049, T052, T053 |
| AC-F29-07 | `backend/tests/test_field_sync.py::test_resend_is_idempotent`; phần đã chạy ở bàn trực: `backend/tests/test_recall_and_silence.py::test_a_resent_press_gets_the_same_answer_after_a_restart` | T011, T014, T015 |
| AC-F29-08 | `backend/tests/test_field_sync.py::test_clock_skew_recorded_and_corrected` | T012, T015 |
| AC-F29-09 | `web/e2e/field-offline.spec.ts` (ca "queued actions survive restart") | T013, T017 |
| AC-F29-10 | `backend/tests/test_field_conflicts.py::test_resolve_apply_goes_through_transition` | T021, T025 |
| AC-F29-11 | `backend/tests/test_field_conflicts.py::test_same_outcome_becomes_evidence` | T022, T024 |
| AC-F29-12 | `web/e2e/field-conflicts.spec.ts` (ca "conflict blocks further actions") | T023, T026 |
| AC-F29-13 | `backend/tests/test_team_safety.py::test_track_requires_consent_and_active_mission`, `web/e2e/team-safety.spec.ts` (ca "location sharing toggle") | T029, T031, T032, T034 |
| AC-F29-14 | `backend/tests/test_team_safety.py::test_track_requires_consent_and_active_mission` | T029, T032 |
| AC-F29-15 | `backend/tests/test_team_safety.py::test_checked_alert_logged_and_rearmed`, `web/e2e/team-safety.spec.ts` (ca "silence row and check"); phần đã chạy ở bàn trực: `backend/tests/test_recall_and_silence.py::test_the_desk_records_that_it_called_the_team` | T030, T031, T033, T035 |
| AC-F29-16 | `web/e2e/field-offline.spec.ts` (ca "status before photos, once each") | T037, T040 |
| AC-F29-17 | `backend/tests/test_field_photos.py::test_photo_rejected_when_too_big_or_reassigned` | T038, T039, T041 |
| AC-F29-18 | `backend/tests/test_field_sync.py::test_sync_response_purges_closed_and_reassigned`, `web/e2e/field-privacy.spec.ts` (ca "purged after close and reassign") | T042, T043, T045 |
| AC-F29-19 | `backend/tests/test_field_devices.py::test_revoked_device_rejected_and_told_to_wipe` | T044, T046, T048 |
| AC-F29-20 | `web/e2e/field-privacy.spec.ts` (ca "storage is not readable") | T043, T047 |
| AC-F29-21 | `backend/tests/test_field_sms.py::test_sms_bad_syntax_and_stranger_change_nothing` | T050, T052 |
| AC-F29-22 | `backend/tests/test_field_sms.py::test_sms_bad_syntax_and_stranger_change_nothing`, `backend/tests/policy/test_team_sms_reply.py::test_team_sms_reply_rule` | T050, T052, T067, T068 |
| AC-F29-23 | `backend/tests/test_field_sms.py::test_sms_then_app_same_action_once` | T051, T052, T015 |
| AC-F29-24 | `web/e2e/field-install.spec.ts` (ca "cold start offline") | T055, T058, T061 |
| AC-F29-25 | `backend/tests/test_field_contract.py::test_action_contract` | T056, T059 |
| AC-F29-26 | `web/e2e/field-install.spec.ts` (ca "upgrade keeps queue") | T057, T060 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F29**: thẻ nhiệm vụ, bốn nút và mốc "Đã tới" của F15 (F15 phải xong trước T014, T016); phân quyền và vai `doi_truong`
  của F26 trước T008, T015; bộ nối SMS kèm bản giả lập của F05 trước T052; khung bàn trực của F12 trước T027, T035.
- **Phase 1–2**: T001 trước T032, T039, T052 (thông số); T002 trước T009, T058; T003 trước T013, T023, T037, T043, T055; T004 trước
  T006; T005 trước T008; T006, T007 trước mọi việc cài đặt phía máy chủ.
- **User Story 1**: T014 cần T008 (chữ ký); T017 cần T009; T018 cần T017.
- **User Story 2**: T024 gắn vào T014; T026 cần T017; T027 cần T025.
- **User Story 3**: T033 cần mốc thao tác của T014; T035 cần T033.
- **User Story 4**: T040 cần hàng thao tác của T017 để xếp ảnh sau.
- **User Story 5**: T045 nằm trong T014; T047 cần T009.
- **User Story 6**: T052 dùng dịch vụ đồng bộ của T014; T051 cần T014 và T052; T068 cần T067 và phải xong trước khi T052 gửi tin trả lời
  thật qua bộ nối.
- **User Story 7**: T056 cần T014, T052; T058 cần kết quả T002; T060 cần T017.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.
- **Việc do spec khác làm trên F29** (không đếm lại ở đây): phần máy chủ của phong bì chuyển tiếp (yêu cầu đồng bộ kèm danh sách phong bì,
  mã người mang là mã `FieldDevice`) nằm ở F42-T112 (làm rõ Q12 của F42, GĐ4); phần máy của đội chưa làm được, chờ chọn hướng ở GĐ4.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T004, T005 rồi T006–T008, T010–T012, T014–T016, T019–T022, T024, T025, T042, T044–T046;
       Vai D làm T002, T009 rồi T013, T017, T018, T023, T026, T027, T043, T047, T048; Vai E làm T003; Vai A làm T001.
Đợt 2: Vai B làm T028–T030, T032, T033, T036, T038, T039, T049–T052, T067, T068, T056, T059, T062, T063;
       Vai D làm T031, T034, T035, T037, T040, T041, T054, T055, T057, T058, T060; Vai E làm T053, T061, T064, T066; Vai A làm T065.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng và User Story 1 trước: không mất thao tác là lý do F29 tồn tại.
2. User Story 2 ngay sau: đồng bộ mà không có hàng xung đột là tự chọn bên thắng, trái nguyên tắc.
3. User Story 5 trong đợt 1: dữ liệu cá nhân trên máy phải được xóa đúng lúc trước khi đưa cho đội thật dùng.
4. User Story 3, 4, 6, 7 ở đợt 2.
5. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/029-field-app-offline` trước khi mở pull request (cần bản bộ kiểm có nhãn
  `[GĐ2+]`, PR #29).
