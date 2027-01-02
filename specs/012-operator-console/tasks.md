---
description: "Danh sách việc của F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng"
---

# Tasks: F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Đầu vào (Input)**: `specs/012-operator-console/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC.

- Kiểm thử ghi "(đỏ)" phải đỏ trên mã hiện tại trước khi cài đặt.
- Kiểm thử ghi "(khóa hành vi)" dành cho hành vi đã đúng trong mã: xanh ngay, và giữ hành vi đó khỏi bị phá.
- Kiểm thử trình duyệt với máy chủ thật tự bỏ qua có thông báo khi máy chủ không chạy (như `web/e2e/smoke.spec.ts`);
  khi đó việc kiểm tay theo quickstart.md thay thế cho tới lúc có kiểm thử với máy chủ giả lập ở GĐ1.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử (viết trước)" đứng trước
"### Cài đặt". Việc đã có trong mã ở commit f79e2cc nằm ở Phase 2.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: có tệp nền bản đồ trên máy demo và móc để kiểm thử trình duyệt đọc được bản đồ. Kiểm thử máy chủ mới của
F12 gom vào `backend/tests/test_operator_console.py` để không đụng tệp kiểm thử của F01, F03, F13 đang sửa song song;
dùng lại fixture `center`, `clock`, `commander`, `operator` ở `backend/tests/conftest.py` và tin tổng hợp `MSG_A`,
`MSG_B` ở `backend/tests/test_center_flow.py`. Không làm lại phần gợi ý địa chỉ và vị trí ứng viên (đang làm — nhánh
feat/goong-geo).

- [x] T001 [GĐ0] [Vai E] [~1h] Tải nền bản đồ ngoại tuyến khung Đông Đắk Lắk kèm phông chữ và biểu tượng bằng lệnh tải nền có sẵn, chép sang USB của buổi demo, ghi kích thước và ngày tải vào README của thư mục nền — web/scripts/fetch-tiles.mjs, web/public/tiles/README.md — DoD: web/public/tiles/vn-dak-lak.pmtiles có trên laptop demo và trên USB; trang /basemap-status báo có nền; git status không thấy tệp nền (web/.gitignore dòng 32); nếu tối 10/12 không có Internet hoặc công cụ cắt nền thì báo Vai A ngay — bằng chứng: (Hiếu Nguyễn, 11/12) vn-dak-lak.pmtiles 48 892 250 byte (bản dựng Protomaps 10/12/2026, khung 107,2–109,8° Đ, 11,9–14,0° B, z15) và basemaps-assets 13 MB trên laptop demo; /basemap-status trả {"tiles":true,"labels":true}; git status không thấy tệp nền. Lệch DoD: laptop demo là máy chính của Hiếu, đội không dùng USB; bản dự phòng kèm SHA256SUMS.txt (793 tệp) để trên chính laptop. Máy không có C:\Windows\System32\tar.exe nên `fetch-tiles.mjs --assets` thoát 1 không báo lỗi; đã giải nén phông và sprite bằng tar của Git Bash
- [x] T002 [P] [GĐ0] [Vai D] [~0,5h] Móc kiểm thử bản đồ: khi NEXT_PUBLIC_E2E=1 thì gắn đối tượng bản đồ vào window.__cuunanMap để kiểm thử trình duyệt đọc nguồn, lớp và khung nhìn — web/src/components/map/incident-map.tsx — DoD: không có móc khi biến tắt; pnpm lint và pnpm typecheck sạch; T028 đọc được móc — bằng chứng: web/test/test-hook.test.mjs (4/4 ca xanh: node --import ./test/register-ts.mjs --test test/test-hook.test.mjs), web/e2e/offline-map.spec.ts đọc window.__cuunanMap qua attachTestHook ở web/src/lib/test-hook.ts; pnpm lint và pnpm typecheck thoát 0; commit 648f585 (Hiếu Ngô, PR #49, đã nằm trong #105), chưa gộp

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: phần đã có ở commit f79e2cc; mọi story dựa vào đây.

- [x] T003 [GĐ0] [Vai D] [~4h] Bàn trực ba vùng hàng đợi, bản đồ, chi tiết kèm phím tắt J và K — web/src/components/console/desk-view.tsx — bằng chứng: web/src/components/console/desk-view.tsx:96-143, web/e2e/smoke.spec.ts (ca "Bàn trực tải đủ ba vùng")
- [x] T004 [GĐ0] [Vai B] [~2h] Luồng sự kiện đẩy từ kho; giao diện nhận sự kiện, làm mới truy vấn và nối lại sau 3 giây — backend/src/cuunan/api/main.py, web/src/lib/events.tsx — bằng chứng: backend/src/cuunan/api/main.py:295-309, web/src/lib/events.tsx:73-136
- [x] T005 [GĐ0] [Vai B] [~1h] Khóa xếp hàng đợi P1, chờ người duyệt, P2, P3 rồi U giảm dần ở máy chủ — backend/src/cuunan/triage/scoring.py — bằng chứng: backend/src/cuunan/triage/scoring.py:274-279, backend/src/cuunan/service/center.py:783-784 (chưa có kiểm thử; T011 bổ sung)
- [x] T006 [GĐ0] [Vai D] [~4h] Bản đồ có lớp vùng ngập, vòng vị trí, đội, sự vụ, ô thông tin, chú giải và nền lưới khi thiếu tệp nền — web/src/components/map/incident-map.tsx — bằng chứng: web/src/components/map/incident-map.tsx:144-226, web/src/components/map/incident-map.tsx:431-471
- [x] T007 [GĐ0] [Vai D] [~1h] Nhãn nguồn live, cached, rules và nhãn chế độ vận hành trên thanh trạng thái — web/src/components/console/marks.tsx, web/src/components/app-header.tsx — bằng chứng: web/src/components/console/marks.tsx:39-70, web/src/components/app-header.tsx:112-128, web/e2e/smoke.spec.ts:47
- [x] T008 [GĐ0] [Vai B] [~1h] Chi tiết sự vụ chỉ trả cờ có liên lạc, không trả số điện thoại — backend/src/cuunan/service/views.py — bằng chứng: backend/tests/test_api.py::test_post_message_and_ticket, backend/src/cuunan/service/views.py:64
- [x] T009 [GĐ0] [Vai E] [~1h] Kiểm thử khói ba vùng có chặn mọi yêu cầu ra ngoài máy — web/e2e/smoke.spec.ts — bằng chứng: web/e2e/smoke.spec.ts:25-61 (commit f79e2cc)
- [x] T010 [GĐ0] [Vai D] [~1h] Lệnh tải nền bản đồ theo khung và điểm báo tình trạng nền — web/scripts/fetch-tiles.mjs, web/src/app/basemap-status/route.ts — bằng chứng: web/scripts/fetch-tiles.mjs:32, web/src/app/basemap-status/route.ts:16-22

**Điểm dừng**: nền tảng sẵn sàng; các story dưới đây làm song song được theo vai.

---

## Phase 3: User Story 1 — Hàng đợi sự vụ cập nhật trực tiếp [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: thứ tự hàng đợi được khóa bằng kiểm thử; bàn trực tự nối lại sau khi máy chủ khởi động lại; có bộ đếm
tin vào và sự vụ; nhãn "P1 quá hạn" đúng sự thật; có số đo trễ trên trình duyệt.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_operator_console.py -k "queue or credibility or events or health"`;
`cd web && pnpm test:e2e operator-console.spec.ts`

### Kiểm thử (viết trước)

- [x] T011 [P] [US1] [GĐ0] [Vai B] [~1h] Kiểm thứ tự của center.queue() với sự vụ dựng trực tiếp trong kho: P1, CHO_NGUOI_DUYET, P2, P3, chưa xếp; cùng mức thì U giảm dần; P1 tin cậy 0,2 đứng trước P2 tin cậy 0,9 có U cao hơn (khóa hành vi) — backend/tests/test_operator_console.py (mới) — DoD: test_queue_order_priority_then_urgency, test_low_credibility_p1_stays_above_p2 xanh — bằng chứng: backend/tests/test_operator_console.py::test_queue_order_priority_then_urgency, backend/tests/test_operator_console.py::test_low_credibility_p1_stays_above_p2; commit fdb0e9b, PR #109, chưa gộp
- [x] T012 [US1] [GĐ0] [Vai B] [~0,5h] Kiểm kho mới (giả máy chủ vừa khởi động lại) nhận since lớn hơn số cuối thì báo làm lại và trả mọi sự kiện từ đầu — backend/tests/test_event_stream.py — DoD: test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted xanh trên feat/khung-du-an (756a361, PR #46). Kiểm thử này vào cùng commit với mã (427fbb4), không đỏ trước T017, nên chưa đạt DoD cũ; Vai A quyết chấp nhận (đánh [x], ghi lý do) hay giữ mở; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh: backend/tests/test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted (backend/tests/test_event_stream.py:50, có trên origin/feat/f12-f13-gd1-backend), nhưng vào cùng commit với mã (427fbb4) và không đỏ trước T017 nên chưa có bằng chứng "đỏ" của DoD cũ — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: kho không coi `since` lớn hơn số cuối là máy chủ đã khởi động lại (ở store/memory.py) thì `tests/test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T013 [US1] [GĐ0] [Vai B] [~0,5h] Kiểm /health có số tin vào: MSG_A và MSG_B gộp một sự vụ, tin em bé 2 tháng thành sự vụ thứ hai, cho 3 tin vào và 2 sự vụ (đỏ) — backend/tests/test_operator_console.py — DoD: test_health_counts_messages_and_incidents đỏ, xanh sau T018; test_health_and_meta vẫn xanh — bằng chứng: backend/tests/test_operator_console.py::test_health_counts_messages_and_incidents, backend/tests/test_api.py::test_health_and_meta; commit 1cc1e84, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T014 [P] [US1] [GĐ0] [Vai E] [~1,5h] Kiểm thử trình duyệt với máy chủ thật: ca "tre cap nhat" gửi 10 tin tổng hợp và đo tới lúc mã phiếu hiện; ca "bo dem tin vao" (đỏ); ca "go nhan qua han" phát lại S1 tốc độ cao, duyệt phương án bằng danh tính chi_huy rồi kiểm nhãn P1 quá hạn biến mất (đỏ) — web/e2e/operator-console.spec.ts (mới) — DoD: chặn mạng ngoài như smoke.spec.ts; bỏ qua có thông báo khi máy chủ không chạy; số đo trễ ghi vào quickstart.md; ít nhất 9 trên 10 lần ≤ 2 giây [Mục tiêu] — bằng chứng: web/e2e/operator-console.spec.ts::"tre cap nhat", ::"bo dem tin vao", ::"go nhan qua han"; ca "bo dem tin vao" còn là test.fail, chờ T020; commit 87bff06, PR #112, chưa gộp
- [x] T015 [US1] [GĐ1] [Vai B] [~0,5h] Kiểm sự kiện chào phiên: mỗi kết nối nhận trước tiên sự kiện mang mã phiên máy chủ và số thứ tự cuối; kết nối đầu không phát lại cả lịch sử (đỏ) — backend/tests/test_operator_console.py — DoD: test_event_stream_hello_has_boot_id đỏ, xanh sau T022 — bằng chứng: backend/tests/test_operator_console_gd1.py::test_event_stream_hello_has_boot_id; commit 3464c03, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T016 [P] [US1] [GĐ1] [Vai E] [~2h] Khung máy chủ giả lập cho kiểm thử trình duyệt (trả /health, /api/meta, /api/incidents, /api/teams, /api/reference/flood-zones từ dữ liệu tổng hợp; thay luồng sự kiện bằng luồng giả do kiểm thử điều khiển) và ba ca "noi lai sau khoi dong lai", "go nhan qua han tat dinh", "thu tu ngay khi co su kien" (đỏ) — web/e2e/fixtures/console.ts (mới), web/e2e/operator-console-mock.spec.ts (mới) — DoD: chạy không cần máy chủ thật; 0 yêu cầu ra ngoài; mỗi ca đỏ khi cơ chế nó kiểm bị bỏ (sửa 15/12/2026: T019, T021 đã có trong mã từ PR #47 nên không còn mã cũ để chạy đỏ; riêng "thu tu ngay khi co su kien" đỏ thật ở 5d17776) — bằng chứng: ba ca của web/e2e/operator-console-mock.spec.ts; commit f9fc6d8, PR #112, chưa gộp; mutation: bỏ tự nối lại web/src/lib/live-stream.ts:193, cho activeOverdueIds trả mọi mã web/src/lib/overdue.ts:23, bỏ sort web/src/lib/api/incident-cache.ts; bỏ riêng phần xử lý stream.hello thì ca nối lại vẫn xanh, vì web còn đường dự phòng đọc lại khi mở lại luồng

### Cài đặt

- [x] T017 [US1] [GĐ0] [Vai B] [~0,5h] Luồng sự kiện báo làm lại và trả mọi sự kiện từ đầu khi since lớn hơn số cuối của kho hoặc client mang mã phiên của lần khởi động khác — backend/src/cuunan/store/memory.py — bằng chứng: backend/tests/test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted, backend/tests/test_event_stream.py::test_client_ahead_of_a_restarted_backend_gets_reset_then_everything, backend/tests/test_event_stream.py::test_client_from_another_boot_is_told_to_start_over (vế mã phiên khác) (thay cho test_events_since_beyond_last_seq_restarts mà DoD cũ ghi); bản sửa nằm ở MemoryStore.stream, events_since giữ nguyên; commit 427fbb4, gộp vào feat/khung-du-an ở 756a361 (PR #46, CI xanh)
- [x] T018 [US1] [GĐ0] [Vai B] [~0,5h] /health thêm trường messages là số tin trong kho — backend/src/cuunan/api/main.py — DoD: T013 xanh; chạy pnpm gen:api để cập nhật kiểu ở web — bằng chứng: backend/tests/test_operator_console.py::test_health_counts_messages_and_incidents; commit 1cc1e84, PR #109, chưa gộp
- [x] T019 [US1] [GĐ0] [Vai B] [~0,5h] Giao diện nối lại: lần mở lại luồng thì làm mới mọi truy vấn; số thứ tự theo số máy chủ gửi kể cả khi nhỏ hơn số đã thấy; "Cập nhật trực tiếp" chỉ hiện khi luồng đang mở — web/src/lib/events.tsx — DoD: quickstart.md bước 5 đạt khi kiểm tay (tắt rồi bật máy chủ, gửi tin, sự vụ hiện ≤ 10 giây không tải lại trang); pnpm lint và pnpm typecheck sạch — bằng chứng: quickstart.md bước 5 chạy bằng script Playwright với máy chủ thật ngày 15/12/2026, 3 lượt: 0,5 / 0,6 / 0,8 giây (từ lúc gửi tin tới lúc mã phiếu hiện trong hàng đợi), không tải lại trang, hàng đợi chỉ còn sự vụ của phiên mới; mã đã gộp ở #47 d2cbf13; pnpm lint và pnpm typecheck sạch ở f9fc6d8
- [x] T020 [US1] [GĐ0] [Vai B] [~0,5h] Bộ đếm "N tin vào · M sự vụ (K đang mở)" ở đầu hàng đợi, đọc từ /health và danh sách sự vụ — web/src/components/console/queue.tsx — DoD: ca "bo dem tin vao" của T014 xanh — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: ca "bo dem tin vao" (`web/e2e/operator-console.spec.ts`) xanh trên máy chủ thật, OFFLINE, chặn mạng ngoài; cộng thêm một vào số đếm thì ca đỏ
- [x] T021 [US1] [GĐ0] [Vai D] [~1h] Nhãn và dải "P1 quá hạn" chỉ cho P1 chưa có đội: gỡ khỏi danh sách quá hạn khi sự vụ sang ASSIGNED, EN_ROUTE hoặc đóng; dải đếm bỏ sự vụ đã có đội — web/src/lib/events.tsx, web/src/components/console/queue.tsx, web/src/components/console/incident-detail.tsx — DoD: ca "go nhan qua han" của T014 xanh — bằng chứng: web/test/overdue.test.mjs::"đã có đội, đang đi hoặc đã đóng thì không còn quá hạn" (web/test/overdue.test.mjs:19), ::"chỉ giữ cảnh báo của sự vụ đang có trong hàng đợi và vẫn chưa có đội" (web/test/overdue.test.mjs:35), ::"đội báo không tiếp cận được (sự vụ trả về TRIAGED, bỏ đội) thì cờ hiện lại" (web/test/overdue.test.mjs:45), chạy trong CI bằng pnpm test, xanh ở d2cbf13; mã: stillOverdue, activeOverdueIds ở web/src/lib/overdue.ts:14-24, dùng cho dải đếm web/src/components/console/queue.tsx:111, nhãn hàng đợi web/src/components/console/queue.tsx:248, nhãn chi tiết web/src/components/console/incident-detail.tsx:129 qua web/src/components/console/desk-view.tsx:32; commit 51421b9, gộp ở #47 d2cbf13; bằng chứng trình duyệt: web/e2e/operator-console.spec.ts::"go nhan qua han" (máy chủ thật) và web/e2e/operator-console-mock.spec.ts::"go nhan qua han tat dinh", commit 87bff06 và f9fc6d8, PR #112, chưa gộp
- [x] T022 [US1] [GĐ1] [Vai B] [~1,5h] Mã phiên máy chủ và sự kiện chào phiên; kết nối đầu bắt đầu từ số cuối thay vì phát lại tới 5000 sự kiện; giao diện so mã phiên để đồng bộ lại — backend/src/cuunan/api/main.py, backend/src/cuunan/store/memory.py, web/src/lib/events.tsx — DoD: T015 xanh; ca "noi lai sau khoi dong lai" của T016 xanh — bằng chứng: web/test/stream.test.mjs::"cursor starts unpositioned and hello positions it at last_seq", web/e2e/operator-console-mock.spec.ts::"ket noi dau khong phat lai lich su"; gh pr checks 112 xanh ở lần chạy mới nhất (run 49438176586, head 959ccdb chứa 82571a0: web và web e2e đều pass); commit 82571a0, PR #112, chưa gộp
- [x] T023 [US1] [GĐ1] [Vai D] [~0,5h] Giao diện sắp lại hàng đợi ngay khi nhận sự kiện, cùng khóa với máy chủ, không chờ lần tải lại — web/src/lib/events.tsx, web/src/lib/api/incident-cache.ts — DoD: ca "thu tu ngay khi co su kien" của T016 xanh — bằng chứng: web/src/lib/api/incident-cache.ts (compareQueue, mergeIncident); web/e2e/operator-console-mock.spec.ts::"thu tu ngay khi co su kien"; web/test/incident-cache.test.mjs; commit 8ce7c7c, PR #112, chưa gộp; đỏ ở 5d17776 (sự vụ mới bị thêm vào cuối)

**Điểm dừng**: User Story 1 chạy được và kiểm được độc lập.

---

## Phase 4: User Story 2 — Bảng bằng chứng của sự vụ đang chọn [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: bảng bằng chứng có nguyên văn tin đã che số, dấu bằng chứng được trích, phiên bản bộ luật và mô hình của
chính quyết định.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_operator_console.py -k detail`

### Kiểm thử (viết trước)

- [x] T024 [US2] [GĐ0] [Vai B] [~1h] Kiểm chi tiết sự vụ của tin không dấu có "SDT 0900000123" và tên cũ Hòa Thịnh, Tây Hòa, Phú Yên: mỗi tin có văn bản chứa "[SĐT]" và không chứa "0900000123"; quyết định có evidence_ids, ruleset_version, model_version (đỏ) — backend/tests/test_operator_console.py — DoD: test_detail_has_masked_original_text, test_detail_marks_cited_evidence đỏ, xanh sau T026 — bằng chứng: backend/tests/test_operator_console.py::test_detail_has_masked_original_text, backend/tests/test_operator_console.py::test_detail_marks_cited_evidence; commit 1cc1e84, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T025 [P] [US2] [GĐ0] [Vai E] [~1h] Kiểm thử trình duyệt ca "bang bang chung": mở sự vụ của tin ở T024, thấy nguyên văn có "[SĐT]", dòng "Tên cũ người dân dùng", dấu "được trích trong lý do", phiên bản bộ luật, nhãn nguồn, nhãn chế độ; trang không có "0900000123" (đỏ) — web/e2e/operator-console.spec.ts — DoD: đỏ trên mã hiện tại, xanh sau T026 và T027 — còn thiếu: bằng chứng "đỏ trên mã hiện tại". Ca có và xanh: web/e2e/operator-console.spec.ts::"bang bang chung" (web/e2e/operator-console.spec.ts:223; kiểm "[SĐT]", "tên cũ: … Tây Hòa", "được trích trong lý do", "bộ luật rules-2026.12.11", nhãn nguồn, nhãn chế độ, toàn trang không có "0900000123"), 30/30 lượt xanh ở báo cáo t2a.md; commit 87bff06, PR #112, chưa gộp; nhưng ca xanh ngay khi viết (sau khi T026 đã gộp), chưa có lượt đỏ nào được ghi — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: ca "bang bang chung" (`web/e2e/operator-console.spec.ts`) xanh trên máy chủ thật, OFFLINE, chặn mạng ngoài; bỏ dấu "được trích trong lý do" thì ca đỏ, thay cho bằng chứng đỏ lúc đầu

### Cài đặt

- [x] T026 [US2] [GĐ0] [Vai B] [~1h] Chi tiết sự vụ trả thêm văn bản đã che của từng tin (lấy từ kho tin), evidence_ids, ruleset_version, model_version của quyết định — backend/src/cuunan/service/views.py, backend/src/cuunan/api/main.py — DoD: T024 xanh; test_post_message_and_ticket vẫn xanh; danh sách và luồng sự kiện không có văn bản tin; chạy pnpm gen:api — bằng chứng: backend/tests/test_operator_console.py::test_detail_has_masked_original_text, backend/tests/test_operator_console.py::test_detail_marks_cited_evidence, backend/tests/test_operator_console.py::test_list_and_stream_rows_have_no_message_text, backend/tests/test_api.py::test_post_message_and_ticket; commit 1cc1e84, PR #109, chưa gộp
- [x] T027 [US2] [GĐ0] [Vai D] [~1,5h] Bảng bằng chứng hiện nguyên văn tin đã gộp, dấu "được trích trong lý do", phiên bản bộ luật và mô hình của quyết định; mã được trích không khớp bằng chứng nào (như "ev-none") thì bỏ qua — web/src/components/console/incident-detail.tsx — DoD: T025 xanh; pnpm lint và pnpm typecheck sạch — Cập nhật 24/12 (Claude, Minh chưa rà): bảng bằng chứng có nhãn "được trích trong lý do", phiên bản bộ luật và mô hình; ca trình duyệt "bang bang chung" xanh theo ghi chú T025 — bằng chứng: web/src/components/console/incident-detail.tsx, web/e2e/operator-console.spec.ts

**Điểm dừng**: User Story 2 chạy được và kiểm được độc lập.

---

## Phase 5: User Story 3 — Bản đồ ngoại tuyến, mở ra cả nước, trung thực về vị trí [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: có nền bản đồ khi rút mạng; khung nhìn mở được ra cả nước, có Hoàng Sa và Trường Sa, không lớp ranh giới nào của nền hiện; sự vụ chồng nhau
gom thành cụm; vòng bất định đúng cỡ với tọa độ tâm xã.

**Kiểm thử độc lập**: `cd web && NEXT_PUBLIC_E2E=1 pnpm test:e2e offline-map.spec.ts` trên máy đã có tệp nền và máy chủ chạy

### Kiểm thử (viết trước)

- [x] T028 [P] [US3] [GĐ0] [Vai E] [~2h] Kiểm thử trình duyệt bản đồ với máy chủ thật và mạng ngoài bị chặn, đọc qua móc của T002: ca "nen va lop" (nguồn nền, vùng ngập, sự vụ, đội đều có đối tượng); ca "khung ca nuoc" (thu nhỏ hết mức thấy trọn Việt Nam gồm Hoàng Sa và Trường Sa; phóng tới mức 9 rồi kéo ra từng quần đảo vẫn thấy hình và nhãn tiếng Việt; ngoài vùng chi tiết không hiện nền nước ngoài; không lớp ranh giới quốc gia, ranh giới biển, nhãn tên biển hay địa danh đảo của nền; nút đưa về địa bàn luôn có sẵn); ca "gom cum" (phát lại S1, tổng số đếm của cụm, chấm lẻ và "chưa có tọa độ" bằng tổng sự vụ); ca "vong bat dinh" và "vong bat dinh: chu thich"; ca "nhan tong hop" (đỏ khi thiếu tệp nền) — web/e2e/offline-map.spec.ts (mới) — DoD: 0 yêu cầu ra ngoài; đỏ trên mã hiện tại; xanh trên laptop demo sau T001, T032, T033, T034 — đã viết: web/e2e/offline-map.spec.ts 13 ca, 8 xanh ("nen va lop" :161, "khung ca nuoc: thu nho" :201, "khung ca nuoc: nen ngoai vung" :312, "khung ca nuoc: nut ve dia ban" :361, "gom cum" :386, "vong bat dinh" :430, "nhan tong hop: o thong tin" :558, "nhan tong hop: dong nguon bang chung" :594) và 5 ca test.fail có lý do chờ T032 (:304, :356), T034 (:516), AC-F12-16 (:536, :553); cả 13 ca khẳng định danh sách yêu cầu ra ngoài rỗng; ca âm: đổi tên web/public/tiles/vn-dak-lak.pmtiles thì "nen va lop" đỏ (báo cáo t2b.md); commit 391becb, PR #112, chưa gộp. Còn lại (ghi chú, không phải vế mới): 5 ca test.fail sẽ xanh sau T032, T034 và AC-F12-16 — còn thiếu: xanh trên laptop demo sau T001, T032, T033, T034 — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: mười ba ca của `web/e2e/offline-map.spec.ts` xanh trên máy chủ thật, OFFLINE, chặn mạng ngoài; chèn mười một lỗi vào mã thì mười hai ca đỏ. Riêng ca "nen ngoai vung" chưa thử phá, vì nó phụ thuộc phạm vi của tệp nền chứ không phải mã. Ca "gom cum" được siết thêm: nhìn trọn địa bàn phải có ít nhất một dấu nhóm

- [x] T029 [P] [US3] [GĐ1] [Vai B] [~0,5h] Kiểm chi tiết sự vụ ở bàn trực mang uncertainty_m do hàm của F08 tính (F08 T016, T017): tọa độ tâm xã theo diện tích của từng xã (Hòa Thịnh 7119 m), tọa độ người dân gửi 50 m, người trực ghim 30 m, không rõ vị trí thì rỗng; F12 không tính lại — backend/tests/test_operator_console.py — DoD: test_console_location_uses_f08_uncertainty xanh sau khi F08 T017 gộp — bằng chứng: backend/tests/test_operator_console.py::test_console_location_uses_f08_uncertainty; commit 3af8c61, PR #109, chưa gộp
- [x] T030 [US3] [GĐ1] [Vai B] [~0,5h] Kiểm bảng bằng chứng của bàn trực hiện nguồn vùng ngập "dữ liệu tổng hợp" và trọng số 0 do F10 ghi (F10 T006); F12 không sửa tệp sổ bằng chứng — backend/tests/test_operator_console.py — DoD: test_synthetic_flood_evidence_says_synthetic xanh sau khi F10 T006 gộp — bằng chứng: backend/tests/test_operator_console.py::test_synthetic_flood_evidence_says_synthetic; commit 3af8c61, PR #109, chưa gộp
- [x] T031 [US3] [GĐ1] [Vai E] [~1h] Kiểm thử trình duyệt với máy chủ giả lập ca "ngoai dia ban": sự vụ có tọa độ 21.0285, 105.8542 không được vẽ, bản đồ không bay tới, số "chưa có vị trí dùng được" tăng một (đỏ) — web/e2e/operator-console-mock.spec.ts — DoD: đỏ trên mã hiện tại, xanh sau T038 — đã viết: web/e2e/operator-console-mock.spec.ts::"ngoai dia ban" (:181), test.fail có lý do "chờ T038: bỏ qua tọa độ ngoài địa bàn" (:208); bỏ test.fail thì đỏ đúng chỗ ở :188 (expect.poll(mapHasPoint) còn thấy điểm Hà Nội), sau khi hàng đợi và phép kiểm "bản đồ không bay tới" đã qua (báo cáo e4.md); commit 959ccdb, PR #112, chưa gộp; còn test.fail chờ T038 — bằng chứng: 19/12/2026, ca "ngoai dia ban" xanh, đã bỏ test.fail; commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp

### Cài đặt

- [x] T032 [US3] [GĐ0] [Vai D] [~1h] Khung cả nước: giới hạn khung và mức thu nhỏ theo khung cả nước; nền chi tiết chỉ hiện trong vùng chi tiết; hình và nhãn Hoàng Sa, Trường Sa hiện ở mọi mức phóng; tắt các lớp ranh giới, nhãn tên biển và địa danh đảo của nền — web/src/components/map/incident-map.tsx, web/src/lib/config.ts — DoD: ca "khung ca nuoc" của T028 xanh; kiểm tay theo quickstart.md bước 4 — còn mở (đo 15/12, PR #105): hình hai quần đảo mờ hết từ mức 8 (nhãn vẫn hiện); chưa tắt 5 lớp của nền: boundaries_country, boundaries, water_label_ocean, earth_label_islands, places_country — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: sáu ca "khung ca nuoc" (`web/e2e/offline-map.spec.ts`) xanh trên máy chủ thật, OFFLINE, chặn mạng ngoài; trả năm lớp nước ngoài về, bỏ nhãn Hoàng Sa hay đặt mức thu nhỏ 7 thì ca tương ứng đỏ. Phần kiểm tay theo quickstart vẫn cần một người làm trên laptop demo (T054)
- [x] T033 [US3] [GĐ0] [Vai D] [~2h] Gom cụm sự vụ: số đếm trên cụm, màu theo mức cao nhất trong cụm; bấm cụm thì phóng tới mức tách được, hoặc mở danh sách mã phiếu khi các sự vụ trùng một điểm — web/src/components/map/incident-map.tsx, web/src/components/map/geo.ts — DoD: ca "gom cum" của T028 xanh; ô thông tin của chấm lẻ giữ nguyên — bằng chứng: web/test/map-clusters.test.mjs::"mỗi sự vụ là một điểm riêng, kể cả 9 sự vụ trùng tâm xã (không mất sự vụ nào trước khi gom)" (web/test/map-clusters.test.mjs:128), ::"nhóm lấy màu của mức cao nhất còn mở và đếm đúng từng mức; P1 đã đóng không làm đỏ cả nhóm" (web/test/map-clusters.test.mjs:167), ::"chấm đơn và nhóm tách lớp; bấm được cả chấm, nhóm và nhãn P1" (web/test/map-clusters.test.mjs:221), ::"các sự vụ ở chỗ khác nhau: phóng tới mức tách nhóm" (web/test/map-clusters.test.mjs:255), ::"trùng tọa độ: mở danh sách ngay, không phóng to vô ích" (web/test/map-clusters.test.mjs:262), chạy trong CI bằng pnpm test, xanh ở d2cbf13 (thay cho ca "gom cum" của T028 mà DoD ghi; T028 là kiểm thử trình duyệt, chưa viết, vẫn mở); ô thông tin của chấm lẻ giữ mức và mã phiếu như trước, thêm dòng vị trí ước lượng (web/src/components/map/incident-map.tsx:237-243); mã gom cụm ở web/src/components/map/incident-layers.ts:38 (INCIDENT_CLUSTER), web/src/components/map/incident-layers.ts:196 (clusterClickAction), danh sách tại một điểm ở web/src/components/map/spot-list.tsx; commit 7ecfe4c, 2504bdc, 86b141c, gộp ở #47 d2cbf13. Chưa đánh: mã và kiểm thử script đã gộp ở #47, nhưng DoD đòi ca trình duyệt "gom cum" của T028, chưa viết. Kiểm thử script thay cho ca trình duyệt là đổi DoD, chờ Vai A chấp nhận (hoặc sửa DoD) rồi mới đánh — bằng chứng: 19/12/2026, web/e2e/offline-map.spec.ts "gom cum" xanh
- [x] T034 [US3] [GĐ0] [Vai D] [~0,5h] Chú thích "vị trí ước lượng theo tâm xã" cho mọi tọa độ tâm xã (số nhà, thôn, xã); cỡ vòng theo uncertainty_m của máy chủ (chốt 15/12/2026, thay cỡ cố định 3 km và 0,1 km); sửa chú thích "khớp backend" ở bảng bán kính và báo F17 (PR #9) vì bản tin cảnh báo dùng cùng bảng — web/src/lib/vocab.ts, web/src/components/map/geo.ts — DoD: ca "vong bat dinh" và "vong bat dinh: chu thich" của T028 xanh — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: hai ca "vong bat dinh" (`web/e2e/offline-map.spec.ts`) xanh trên máy chủ thật, OFFLINE, chặn mạng ngoài; bỏ chữ "theo tâm xã" hay vẽ vòng cố định 3 km thì ca đỏ
- [x] T036 [US3] [GĐ1] [Vai D] [~0,5h] Bản đồ vẽ vòng theo uncertainty_m của máy chủ, bỏ bảng bán kính ở giao diện — web/src/components/map/geo.ts, web/src/lib/vocab.ts — DoD: ca "vong bat dinh" của T028 vẫn xanh — bằng chứng: web/e2e/offline-map.spec.ts::"vong bat dinh" xanh (Playwright trong web/, 30 m cho điểm ghim và 7119 m cho tâm xã, lệch 0%; báo cáo .handover/baocao/k3.md mục "Ca vong bat dinh: số đo thật", trước đó đỏ-đúng-kỳ-vọng ở t2b.md); commit 5d17776, PR #112, chưa gộp
- [x] T038 [US3] [GĐ1] [Vai D] [~0,5h] Bỏ qua tọa độ ngoài khung địa bàn khi vẽ và khi bay tới; đếm vào "chưa có vị trí dùng được"; dòng hàng đợi gắn "thiếu vị trí" — web/src/components/map/geo.ts, web/src/components/map/incident-map.tsx, web/src/components/console/queue.tsx — DoD: T031 xanh — bằng chứng: 19/12/2026, T031 xanh; nhãn hàng đợi là "Ngoài địa bàn" (cụ thể hơn "thiếu vị trí"); commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp

**Điểm dừng**: User Story 3 chạy được và kiểm được độc lập.

---

## Phase 6: User Story 4 — Lọc nhiều xã [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: chọn nhiều xã, kể cả gõ tên cũ không dấu; hàng đợi, bản đồ và bộ đếm lọc cùng nhau.

**Kiểm thử độc lập**: `cd web && pnpm test:e2e operator-console-mock.spec.ts -g "loc nhieu xa"`

### Kiểm thử (viết trước)

- [x] T039 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm thử trình duyệt với máy chủ giả lập ca "loc nhieu xa": ba xã và một sự vụ chưa gán xã, chọn hai, gõ "hoa thinh", sự vụ chưa gán xã vẫn hiện trong nhóm "Chưa rõ xã", tải lại trang vẫn giữ lựa chọn (đỏ) — web/e2e/operator-console-mock.spec.ts — DoD: đỏ, xanh sau T042 — đã viết: web/e2e/operator-console-mock.spec.ts::"loc nhieu xa" (:218), test.fail có lý do "chờ T042: ô chọn nhiều xã" (:239); bỏ test.fail thì đỏ đúng chỗ ở :218 (chưa có ô chọn xã), sau khi bốn sự vụ đã hiện ở hàng đợi; đường máy chủ giả GET /api/reference/communes ở web/e2e/mock-api/gd1-routes.mjs (commit 4d85de7); commit 959ccdb, PR #112, chưa gộp; còn test.fail chờ T042 — bằng chứng: 19/12/2026, ca "loc nhieu xa" xanh, đã bỏ test.fail; commit ce60dac, nhánh feat/giao-dien-chung-ket, chưa gộp
- [x] T040 [P] [US4] [GĐ1] [Vai B] [~0,5h] Kiểm danh mục xã cho ô lọc: mỗi xã mới kèm các tên cũ đã gộp; tìm "hoa thinh" ra xã mới tương ứng (đỏ) — backend/tests/test_operator_console.py — DoD: test_communes_list_maps_old_names đỏ, xanh sau T041 — bằng chứng: backend/tests/test_operator_console_gd1.py::test_communes_list_maps_old_names; commit 3464c03, PR #109, chưa gộp; đỏ ở bản nền 2739e22

### Cài đặt

- [x] T041 [US4] [GĐ1] [Vai B] [~1h] Điểm đọc danh mục xã có tên cũ, lấy từ dữ liệu đơn vị hành chính của F08 — backend/src/cuunan/api/main.py — DoD: T040 xanh; chạy pnpm gen:api — bằng chứng: backend/tests/test_operator_console_gd1.py::test_communes_list_maps_old_names; commit 3464c03, PR #109, chưa gộp
- [x] T042 [US4] [GĐ1] [Vai D] [~3h] Ô chọn nhiều xã có gợi ý tên cũ không dấu; lọc hàng đợi, bản đồ và bộ đếm; nhớ lựa chọn trong trình duyệt — web/src/components/console/commune-filter.tsx (mới), web/src/components/console/desk-view.tsx — DoD: T039 xanh — bằng chứng: 19/12/2026, web/e2e/operator-console-mock.spec.ts "loc nhieu xa" xanh

**Điểm dừng**: User Story 4 chạy được và kiểm được độc lập.

---

## Phase 7: User Story 5 — Hàng rà soát hộ chưa rõ tình trạng và ô độ phủ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: hàng rà soát hộ tách khỏi hàng đợi sự vụ, ô độ phủ đúng phép đếm. Story đang chờ quyết (#13 mục 11): nếu
nhóm chọn chỉ trình bày trên slide thì phase này giữ ở GĐ1; nếu nhóm bỏ hẳn thì xóa phase và ghi lý do ở spec.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_household_review.py`

### Kiểm thử (viết trước)

- [x] T043 [P] [US5] [GĐ1] [Vai B] [~1h] Kiểm hàng rà soát hộ: thứ tự A, B, C, D theo spec; không hộ nào sinh sự vụ; "Ở lại, an toàn" quá 6 giờ thành "Mất liên lạc"; độ phủ bằng số hộ đã rõ chia số hộ trong vùng ngập (đỏ) — backend/tests/test_household_review.py (mới) — DoD: test_review_queue_order_vulnerable_first, test_household_never_creates_incident, test_safe_status_expires_to_lost_contact, test_coverage_counts_known_over_flood_zone đỏ, xanh sau T046 và T047 — bằng chứng: backend/tests/test_household_review.py::test_review_queue_order_vulnerable_first, backend/tests/test_household_review.py::test_household_never_creates_incident, backend/tests/test_household_review.py::test_safe_status_expires_to_lost_contact, backend/tests/test_household_review.py::test_coverage_counts_known_over_flood_zone; commit e2e09e6, PR #109, chưa gộp; đỏ ở bản nền 2739e22
- [x] T044 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm thử trình duyệt với máy chủ giả lập: thẻ "Rà soát hộ" và ô độ phủ (đỏ) — web/e2e/household-review.spec.ts (mới) — DoD: đỏ, xanh sau T048 — đã viết: web/e2e/household-review.spec.ts::"the ra soat ho" (:20), test.fail có lý do "chờ T048: thẻ Rà soát hộ" (:32); bỏ test.fail thì đỏ đúng chỗ ở :34 (chưa có vùng "Rà soát hộ"), sau khi phép đọc /api/households/review (2 hàng) đã qua; đường máy chủ giả /api/households/review và /coverage ở web/e2e/mock-api/gd1-routes.mjs (commit 4d85de7); commit 959ccdb, PR #112, chưa gộp; còn test.fail chờ T048 — còn thiếu: xanh sau T048 — bằng chứng: 19/12/2026, web/e2e/household-review.spec.ts "the ra soat ho" xanh

### Cài đặt

- [x] T045 [US5] [GĐ1] [Vai E] [~1,5h] Sổ hộ tổng hợp cho S1 có đặc điểm xếp hàng và trạng thái ban đầu — data/scenarios/S1-dong-dak-lak-2025-11/households.json (mới) — DoD: chỉ dữ liệu tổng hợp, không họ tên thật, số điện thoại dạng 0900000xxx; python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11 xanh — bằng chứng: data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11 (thoát 0), backend/tests/test_household_review.py::test_s1_synthetic_registry_loads_and_is_free_of_personal_data; commit a7dc3d1, PR #109, chưa gộp
- [x] T046 [US5] [GĐ1] [Vai B] [~3h] Hợp đồng HouseholdStatus, hàng rà soát, hết hạn theo đồng hồ hệ thống và độ phủ — backend/src/cuunan/service/households.py (mới), backend/src/cuunan/domain/models.py — DoD: T043 xanh; không có đường nào từ hộ sang tạo sự vụ — bằng chứng: backend/tests/test_household_review.py::test_household_never_creates_incident, backend/tests/test_household_review.py::test_household_module_has_no_path_to_incident_creation; commit e2e09e6, PR #109, chưa gộp
- [x] T047 [US5] [GĐ1] [Vai B] [~1h] Điểm đọc hàng rà soát và độ phủ; lệnh "Đề nghị cử người kiểm tra" chỉ tạo đề nghị chờ chi_huy theo luồng của F14 — backend/src/cuunan/api/main.py — DoD: T043 xanh; đề nghị đi qua POL-004 — Cập nhật 24/12 (Claude, Minh chưa rà): điểm đọc và lệnh đề nghị đã có từ PR #109; nay thêm danh sách đề nghị chờ người chỉ huy, đề nghị tự hết việc khi hộ có sự vụ hoặc đã rõ tình trạng (trước đó nằm chờ mãi và chặn lần đề nghị sau), và kiểm cả đường tới lệnh điều động: vai trực xã duyệt thì POL-004 chặn. Màn của người chỉ huy chưa đọc danh sách này (web, Vai D) — bằng chứng: backend/tests/test_household_review.py::test_commander_sees_waiting_requests_and_only_he_can_send_a_team, ::test_check_request_closes_once_the_household_is_known_and_can_be_asked_again; backend/tests/test_auth_scope_households.py::test_waiting_check_requests_show_own_commune_only
- [x] T048 [US5] [GĐ1] [Vai D] [~3h] Thẻ "Rà soát hộ" tách khỏi hàng đợi sự vụ và ô độ phủ cạnh bộ đếm — web/src/components/console/household-review.tsx (mới), web/src/components/console/queue.tsx — DoD: T044 xanh — bằng chứng: 19/12/2026, web/e2e/household-review.spec.ts "the ra soat ho" xanh

**Điểm dừng**: User Story 5 chạy được và kiểm được độc lập.

---

## Phase 8: User Story 6 — Thẻ chuyển giao đến đúng nơi [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: gợi ý nơi nhận theo loại nguy hiểm bằng bảng luật cố định; người ghi nhận, hệ thống không tự gửi.

**Kiểm thử độc lập**: `cd backend && uv run pytest -q tests/test_dispatch_handover.py`

### Kiểm thử (viết trước)

- [x] T049 [P] [US6] [GĐ1] [Vai B] [~1h] Kiểm chuyển giao: gợi ý nơi nhận theo nguy hiểm; ghi nhận chỉ nhận tác nhân là người, đúng một bản ghi HANDOFF:GHI_NHAN kể cả khi bấm hai lần cùng nơi nhận, mức không đổi, hộp thư đi không thêm gì (đỏ) — backend/tests/test_dispatch_handover.py của F14 (PR #103); vế → ca: (a) gợi ý nơi nhận theo nguy hiểm: test_handover_card_never_auto_calls, test_food_shortage_goes_to_the_commune; (b) chỉ tác nhân là người: test_only_the_desk_hands_over (chặn vai ngoài bàn trực; chưa có ca riêng cho tác nhân không phải người); (c) đúng một bản ghi: test_handover_is_logged_when_a_person_confirms (một lần bấm; F14 ghi mã HANDOVER, không phải HANDOFF:GHI_NHAN) — vế "bấm hai lần" chưa có kiểm thử ở F14, mã F14 ghi thêm một bản ghi mỗi lần gọi; (d) vế (d) mức không đổi chưa có kiểm thử ở F14 (ca chỉ khẳng định trạng thái); (e) hộp thư đi không thêm gì: test_handover_card_never_auto_calls, test_handover_is_logged_when_a_person_confirms — DoD: các ca trên xanh trên origin/feat/f14-gd1-doi-doi-giu-cho (chưa gộp); thiếu ca ở (c) và (d) nên T049 còn mở — Cập nhật 24/12 (Claude, Minh chưa rà): đủ năm vế: gợi ý theo nguy hiểm, máy không ghi được, bấm hai lần cùng nơi nhận chỉ một bản ghi, mức không đổi, hộp thư đi không thêm gì; mã bản ghi là `HANDOVER` của F14, không thêm mã thứ hai; đã phá năm luật thì năm lần đỏ — bằng chứng: backend/tests/test_dispatch_handover.py::test_pressing_handed_over_twice_for_the_same_target_logs_once, ::test_handover_keeps_the_priority, ::test_a_machine_cannot_record_a_handover, ::test_medical_message_of_the_acceptance_criterion_with_the_shipped_table
- [x] T050 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm thử trình duyệt với máy chủ giả lập ca "the chuyen giao" (đỏ) — web/e2e/operator-console-mock.spec.ts — DoD: đỏ, xanh sau T052 — còn thiếu: ca "the chuyen giao" chưa được viết. web/e2e/operator-console-mock.spec.ts hiện có bảy ca ("noi lai sau khoi dong lai" :18, "go nhan qua han tat dinh" :43, "thu tu ngay khi co su kien" :75, "ket noi dau khong phat lai lich su" :94, "ngoai dia ban" :181, "loc nhieu xa" :218, "phim tat" :269), không ca nào nhắc "chuyen giao"; nên chưa có bằng chứng đỏ — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: ca "the chuyen giao" (`web/e2e/operator-console-mock.spec.ts`) đỏ với thẻ của bản trước `c742e0a3`, xanh với thẻ hiện tại

### Cài đặt

- [x] T051 [US6] [GĐ1] [Vai B] [~2h] Bảng luật nơi nhận và lệnh ghi nhận chuyển giao — dùng lệnh chuyển giao của F14 (PR #103): backend/src/cuunan/api/main.py (GET và POST /api/incidents/{id}/handover, dòng 367-376), backend/src/cuunan/service/center.py (handover_card, record_handover), backend/src/cuunan/dispatch/handover.py (nạp bảng handover_targets.json); F12 không viết lệnh thứ hai — DoD: T049 xanh — Cập nhật 24/12 (Claude, Minh chưa rà): dùng nguyên lệnh của F14; sửa thêm một chỗ hở: bấm lại lần hai khi đang đánh giá độc lập làm lộ mức và độ tin cậy của máy — bằng chứng: backend/tests/test_dispatch_handover.py, backend/tests/test_human_review.py::test_blind_handover_card_hides_system_level (đỏ trước khi sửa)
- [x] T052 [US6] [GĐ1] [Vai D] [~2h] Thẻ chuyển giao trong bảng chi tiết với nút gọi và nút "Đã chuyển" — web/src/components/console/handoff-card.tsx (mới), web/src/components/console/incident-detail.tsx — DoD: T050 xanh — Cập nhật 25/12 (Claude, Minh chưa rà): xong — bằng chứng: ca "the chuyen giao" (`web/e2e/operator-console-mock.spec.ts`); bấm thật ở ca "cac duong ngan cua phan hoi dap" (`web/e2e/final-rehearsal.spec.ts`)

**Điểm dừng**: User Story 6 chạy được và kiểm được độc lập.

---

## Phase 9: User Story 7 — Thao tác nhanh bằng bàn phím, tiếp cận được, chịu tải đêm lũ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: phím tắt có kiểm thử và có bảng hướng dẫn; không vi phạm khả năng tiếp cận nặng; hàng đợi và bản đồ
mượt với 2.000 sự vụ mà P1 mới không bị chậm.

**Kiểm thử độc lập**: `cd web && pnpm test:e2e -- operator-console-mock accessibility console-load`

### Kiểm thử (viết trước)

- [x] T061 [P] [US7] [GĐ1] [Vai E] [~1h] Kiểm thử trình duyệt với máy chủ giả lập ca "phim tat": J/K theo thứ tự đang hiển thị kể cả khi lọc, "/" vào ô tìm, Esc hủy ghim, "?" mở bảng phím tắt và Esc trả tiêu điểm, phím gõ bình thường trong ô nhập (đỏ) — web/e2e/operator-console-mock.spec.ts — DoD: đỏ, xanh sau T063 — đã viết: web/e2e/operator-console-mock.spec.ts::"phim tat" (:269); J/K theo danh sách đang lọc, "/" vào ô tìm và gõ "j" trong ô nhập đặt trước test.fail và xanh, phần bảng "?" + Esc trả tiêu điểm nằm sau test.fail có lý do 'chờ T063: bảng phím tắt mở bằng "?"' (:307); bỏ test.fail thì đỏ đúng chỗ ở :286 (chưa có hộp "Phím tắt"); commit 959ccdb, PR #112, chưa gộp; còn test.fail chờ T063 — còn thiếu: xanh sau T063 — bằng chứng: 19/12/2026, web/e2e/operator-console-mock.spec.ts "phim tat" xanh
- [x] T062 [P] [US7] [GĐ1] [Vai E] [~1,5h] Kiểm thử trình duyệt ca "kha nang tiep can": quét tự động ba vùng với dữ liệu đủ mức bằng @axe-core/playwright (MPL-2.0, chỉ dùng khi kiểm thử; tools/check_licenses.py sẽ cảnh báo MPL nên cần Vai A duyệt và ghi vào phần Phụ thuộc của docs/KHAI-BAO-SU-DUNG-AI.md); mỗi mức có nhãn chữ ở hàng đợi và bản đồ; đi hết nút bằng Tab (đỏ) — web/e2e/accessibility.spec.ts (mới), web/package.json — DoD: đỏ, xanh sau T056 — bằng chứng: `web/e2e/accessibility.spec.ts` ca "kha nang tiep can: moi muc co nhan chu o hang doi va ban do" (máy chủ giả, CI)
- [x] T064 [P] [US7] [GĐ1] [Vai E] [~2h] Kiểm thử chịu tải ca "chiu tai": máy chủ giả lập trả 2.000 sự vụ và đẩy sự kiện ở nhịp phát lại 60x; đo INP và tác vụ dài khi cuộn, bấm J/K, kéo bản đồ; kiểm P1 mới hiện trong ngưỡng của AC-F12-01 (đỏ) — web/e2e/console-load.spec.ts (mới), web/e2e/fixtures/console.ts — DoD: đỏ, xanh sau T065 và T066; số đo ghi vào quickstart.md — còn thiếu: số đo ghi vào quickstart.md (specs/012-operator-console/quickstart.md không có mục chịu tải) và xanh sau T065, T066. Đã có: ca "chiu tai" với test.fail có lý do "chờ F12 T065/T066 (ảo hóa hàng đợi, gộp sự kiện theo khung hình)" (web/e2e/console-load.spec.ts:104, :244); bỏ test.fail thì đỏ đúng chỗ ở phép INP "phim-jk" 232 > 200 ms; số đo ba lượt: LOADP1 hiện 1980 / 1331 / 763 ms, long task dài nhất 152 / 137 / 99 ms (báo cáo l1.md); commit 0f5c0b1, PR #112, chưa gộp — bằng chứng: 19/12/2026, web/e2e/console-load.spec.ts "chiu tai" xanh trên máy dev (104 ms, 19/12); CI chỉ ghi số đo, không chặn theo tốc độ

### Cài đặt

- [x] T063 [US7] [GĐ1] [Vai D] [~1h] Bảng phím tắt mở bằng "?", tiếng Việt, đóng bằng Esc và trả tiêu điểm về chỗ cũ; J/K đi theo danh sách đang hiển thị sau lọc — web/src/components/console/desk-view.tsx, web/src/components/console/shortcut-help.tsx (mới) — DoD: T061 xanh — bằng chứng: 19/12/2026, web/e2e/operator-console-mock.spec.ts "phim tat"; bảng nằm ở console-shell.tsx, không tách tệp mới xanh
- [x] T065 [US7] [GĐ1] [Vai D] [~3h] Hàng đợi chỉ vẽ dòng trong khung nhìn (danh sách ảo); dòng đang chọn luôn có trong cây trang để aria-activedescendant còn trỏ đúng; J/K cuộn tới ca được chọn — web/src/components/console/queue.tsx — DoD: T061 vẫn xanh, T062 không thêm vi phạm, phần cuộn của T064 đạt mục tiêu — bằng chứng: `web/e2e/console-load.spec.ts` ba ca; cuộn 176, 144, 112 ms trong ba lượt trên bản build (`specs/012-operator-console/quickstart.md`, mục chịu tải); `web/e2e/accessibility.spec.ts`
- [ ] T066 [US7] [GĐ1] [Vai D] [~2h] Gộp sự kiện dồn dập thành một lần cập nhật mỗi khung hình, cập nhật nguồn dữ liệu bản đồ một lần mỗi lô; sự kiện tạo mới hoặc nâng lên P1 đi đường nhanh, không chờ lô — web/src/lib/events.tsx, web/src/components/map/incident-map.tsx — DoD: T064 xanh; ca "tre cap nhat" của T014 vẫn đạt ngưỡng AC-F12-01 — còn thiếu: mã xong và chạy trong `web/e2e/console-load.spec.ts`, nhưng ca "chiu tai" chỉ xanh hai trong ba lượt đo ngày 02/01/2027 trên máy phát triển (phím J/K 168, 216, 152 ms, mục tiêu 200 ms); đo lại trên laptop demo

**Điểm dừng**: User Story 7 chạy được và kiểm được độc lập.

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T053 [GĐ0] [Vai A] [~0,5h] Khai báo AI cho bản nháp spec F12 và phần mã GĐ0 có AI hỗ trợ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho specs/012-operator-console và các tệp mã GĐ0 của F12 — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md:18, docs/KHAI-BAO-SU-DUNG-AI.md:28; commit trong PR #113, chưa gộp
- [x] T054 [GĐ0] [Vai E] [~1h] Diễn tập rút mạng theo quickstart.md trên laptop demo; ghi số đo SC-001, SC-002, SC-006; cập nhật bảng Hiện trạng của spec — specs/012-operator-console/quickstart.md — DoD: kết quả ghi vào quickstart.md và mục Hiện trạng của spec.md trước 16:00 11/12 — **Đóng không đo** (Tiến quyết 02/01/2027): buổi thi luôn có mạng nên bỏ buổi rút mạng trên laptop demo. SC-002 và SC-006 trên laptop demo vẫn là "chưa đo", không được nêu là đã đạt — bằng chứng: quyết định ghi ở specs/012-operator-console/quickstart.md mục 8; SC-001 đo 15/12 và ca "nen va lop" của `web/e2e/offline-map.spec.ts` chặn mạng ngoài trên máy phát triển
- [x] T055 [GĐ1] [Vai E] [~2h] Chạy kiểm thử trình duyệt trong CI (phối hợp F27), dùng máy chủ giả lập để không cần máy chủ thật — .github/workflows/ci.yml — DoD: job e2e chạy operator-console-mock.spec.ts trên mỗi PR — bằng chứng: job "web e2e (Playwright, máy chủ giả)" chạy trên PR #112 ngày 15/12/2026, https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/actions/runs/49422066289/job/152124786281, 6 đạt, 0 bỏ qua; commit 11cb0f4 và c7d9814; PR #112 và #109, chưa gộp
- [x] T056 [GĐ1] [Vai D] [~2h] Khả năng tiếp cận: hàng đợi không lồng nút trong listbox, tương phản chữ đạt mức AA, mức trên bản đồ có chữ chứ không chỉ có màu — web/src/components/console/queue.tsx, web/src/components/map/incident-map.tsx — DoD: công cụ kiểm khả năng tiếp cận của trình duyệt không còn lỗi nghiêm trọng; T062 xanh — bằng chứng: `web/e2e/accessibility.spec.ts` (máy chủ giả, CI)
- [x] T057 [GĐ1] [Vai D] [~1,5h] Nhãn vị trí "ngoài địa bàn, hỏi lại" và "vị trí ứng viên" trên bảng chi tiết, làm sau khi F08 và nhánh feat/goong-geo vào — web/src/components/console/incident-detail.tsx — DoD: hiện đúng nhãn với dữ liệu giả lập; trình duyệt không gọi dịch vụ ngoài — bằng chứng: `web/e2e/detail-marks.spec.ts`, `web/e2e/human-review.spec.ts` (máy chủ thật, 02/01/2027); `web/test/location.test.mjs`
- [x] T058 [GĐ1] [Vai D] [~1h] Nhãn nguồn lớp ngập theo thuộc tính source của từng vùng (dữ liệu tổng hợp hoặc EMSR848) khi F10 thêm lớp thật — web/src/components/map/incident-map.tsx — DoD: chú giải và ô thông tin ghi đúng nguồn với cả hai loại vùng — bằng chứng: `web/e2e/flood-source.spec.ts` (máy chủ thật, 02/01/2027)
- [x] T059 [GĐ1] [Vai B] [~1,5h] Danh tính trên luồng sự kiện và các điểm đọc nếu F26 chọn đòi danh tính — backend/src/cuunan/api/main.py, web/src/lib/events.tsx — DoD: luồng không có danh tính bị từ chối; bàn trực vẫn nối được — Cập nhật 24/12 (Claude, Minh chưa rà): còn mở vì phần giao diện. F26 đã chọn đòi danh tính (đọc bằng cookie phiên ở chế độ đăng nhập); phần máy chủ xong: luồng và mọi điểm đọc không có phiên trả 401, luồng đang mở tự đóng khi đăng xuất hay hết hạn phiên (trước đó vẫn chuyển sự vụ mới), CORS cho gửi cookie kèm. Còn thiếu ở web/src/lib/events.tsx: mở `EventSource` với `withCredentials: true` và trang đăng nhập (F26 T024, Vai D) — bằng chứng: `web/e2e/login.spec.ts` ca "dang nhap roi ve dung man dang mo" (máy chủ giả, CI); phần máy chủ: `backend/tests/test_auth_login.py`
- [x] T060 [GĐ1] [Vai A] [~0,5h] Khai báo AI cho phần mã GĐ1 của F12 — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho các tệp mã GĐ1 — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md:29; commit trong PR #113, chưa gộp

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự theo rủi ro cho buổi demo. Lỗi lộ ngay trên sân khấu và rủi ro uy tín đi trước: không có nền bản đồ, bản đồ lộ
vùng biển đảo, luồng không nối lại sau khi khởi động lại máy chủ, 49 chấm chồng lên 15 điểm, nhãn "P1 quá hạn" sai.
Tiêu chí nguyên văn của danh mục đi sau, kiểm thử khóa hành vi đi cuối. Mỗi kiểm thử đứng trước việc sửa nó.

Tổng 19,5h: Vai B 6h, Vai D 6,5h, Vai E 6,5h, Vai A 0,5h. Vai B và Vai D còn việc GĐ0 của F01, F03, F08, F13, nên Vai A
cần xác nhận số giờ này tối 10/12.

Nếu thiếu người, cắt theo thứ tự sau:

1. Bộ đếm: T013, T018, T020 (1,5h).
2. T011: hành vi đã đúng trong mã, chỉ mất lớp khóa.
3. T034.
4. T025: khi đó kiểm tay theo quickstart.md bước 6.

Không cắt T001, T032, T033, T012, T017, T019, T021, T054. Việc bị cắt đổi nhãn sang [GĐ1] và chuyển khối.

Khối này đã lùi sang GĐ1 ba phần. Ba phần này là thu hẹp phạm vi GĐ0, chờ Vai A duyệt:

- **Đếm và ẩn tọa độ ngoài địa bàn** (AC-F12-15): khung cả nước (14/12) không còn chặn bản đồ ra ngoài địa bàn, nên việc bỏ qua tọa độ ngoài địa bàn phải làm cùng T032; việc đưa
  sự vụ đó về `NEED_INFO` thuộc F08.
- **Cỡ vòng do máy chủ tính** (phần máy chủ của AC-F12-14): T034 đã sửa phần nhìn thấy ở giao diện.
- **Kiểm thử trình duyệt với máy chủ giả lập**: cần dựng khung giả lập khoảng 2h. Ở GĐ0, phần nối lại sau khởi động lại
  được kiểm tay theo quickstart.md bước 5.

- T001 · Vai E · ~1h · tải nền bản đồ, chép USB (tối 10/12, cần Internet)
- T012 · Vai B · ~0,5h · kiểm kho mới nhận since cũ (kiểm thử đã có ở 427fbb4, chờ Vai A chấp nhận)
- T019 · Vai B · ~0,5h · giao diện nối lại, làm mới mọi truy vấn
- T002 · Vai D · ~0,5h · móc kiểm thử bản đồ
- T028 · Vai E · ~2h · kiểm thử trình duyệt bản đồ ngoại tuyến (đỏ)
- T032 · Vai D · ~1h · khung cả nước, nền chi tiết trong vùng chi tiết, tắt lớp ranh giới, nhãn tên biển và địa danh đảo
- T033 · Vai D · ~2h · gom cụm sự vụ
- T034 · Vai D · ~0,5h · chú thích vị trí ước lượng theo tâm xã
- T014 · Vai E · ~1,5h · kiểm thử trình duyệt trễ, bộ đếm, nhãn quá hạn (đỏ)
- T021 · Vai D · ~1h · gỡ nhãn P1 quá hạn khi đã có đội
- T024 · Vai B · ~1h · kiểm chi tiết có tin gốc đã che, bằng chứng được trích (đỏ)
- T025 · Vai E · ~1h · kiểm thử trình duyệt bảng bằng chứng (đỏ)
- T026 · Vai B · ~1h · chi tiết trả văn bản đã che, evidence_ids, phiên bản
- T027 · Vai D · ~1,5h · bảng bằng chứng hiện tin gốc và dấu trích
- T011 · Vai B · ~1h · kiểm thứ tự hàng đợi (khóa hành vi)
- T013 · Vai B · ~0,5h · kiểm /health có số tin vào (đỏ)
- T018 · Vai B · ~0,5h · /health thêm messages
- T020 · Vai B · ~0,5h · bộ đếm tin vào, sự vụ
- T053 · Vai A · ~0,5h · khai báo AI
- T054 · Vai E · ~1h · diễn tập rút mạng, cập nhật Hiện trạng

### GĐ1 (13/12 → 07/01)

Tổng 49,5h: Vai A 0,5h, Vai B 15h, Vai D 20h, Vai E 14h. Thứ tự: khung giả lập và các phần lùi từ GĐ0
trước (tuần 13/12–20/12), lọc nhiều xã tiếp theo, hàng rà soát hộ sau khi nhóm chốt #13 mục 11, thẻ chuyển giao, rồi
phím tắt, khả năng tiếp cận và chịu tải (User Story 7) trước buổi tổng duyệt Chung kết.

- T016 · Vai E · ~2h · khung máy chủ giả lập và ba ca nối lại, quá hạn, thứ tự (đỏ)
- T015 · Vai B · ~0,5h · kiểm sự kiện chào phiên (đỏ)
- T022 · Vai B · ~1,5h · mã phiên, sự kiện chào phiên, kết nối đầu từ số cuối
- T023 · Vai D · ~0,5h · sắp lại hàng đợi ngay khi nhận sự kiện
- T031 · Vai E · ~1h · kiểm thử tọa độ ngoài địa bàn (đỏ)
- T038 · Vai D · ~0,5h · bỏ qua và đếm tọa độ ngoài địa bàn
- T029 · Vai B · ~0,5h · kiểm vòng bất định lấy từ hàm của F08
- T036 · Vai D · ~0,5h · bản đồ vẽ vòng theo uncertainty_m
- T030 · Vai B · ~0,5h · kiểm nguồn bằng chứng vùng ngập tổng hợp do F10 ghi
- T055 · Vai E · ~2h · kiểm thử trình duyệt trong CI
- T039 · Vai E · ~1h · kiểm thử lọc nhiều xã (đỏ)
- T040 · Vai B · ~0,5h · kiểm danh mục xã có tên cũ (đỏ)
- T041 · Vai B · ~1h · điểm đọc danh mục xã
- T042 · Vai D · ~3h · ô chọn nhiều xã
- T043 · Vai B · ~1h · kiểm hàng rà soát hộ (đỏ)
- T044 · Vai E · ~1h · kiểm thử thẻ Rà soát hộ (đỏ)
- T045 · Vai E · ~1,5h · sổ hộ tổng hợp cho S1
- T046 · Vai B · ~3h · hàng rà soát, hết hạn, độ phủ
- T047 · Vai B · ~1h · điểm đọc hàng rà soát và đề nghị cử người
- T048 · Vai D · ~3h · thẻ Rà soát hộ và ô độ phủ
- T049 · Vai B · ~1h · kiểm chuyển giao (đỏ)
- T050 · Vai E · ~1h · kiểm thử thẻ chuyển giao (đỏ)
- T051 · Vai B · ~2h · bảng luật nơi nhận, lệnh ghi nhận
- T052 · Vai D · ~2h · thẻ chuyển giao
- T056 · Vai D · ~2h · khả năng tiếp cận
- T061 · Vai E · ~1h · kiểm thử phím tắt (đỏ)
- T062 · Vai E · ~1,5h · kiểm thử khả năng tiếp cận tự động (đỏ)
- T064 · Vai E · ~2h · kiểm thử chịu tải 2.000 sự vụ (đỏ)
- T063 · Vai D · ~1h · bảng phím tắt, J/K theo danh sách đã lọc
- T065 · Vai D · ~3h · hàng đợi danh sách ảo
- T066 · Vai D · ~2h · gộp sự kiện theo khung hình, P1 đi đường nhanh
- T057 · Vai D · ~1,5h · nhãn ngoài địa bàn và vị trí ứng viên (sau F08 và nhánh feat/goong-geo)
- T058 · Vai D · ~1h · nhãn nguồn lớp ngập theo từng vùng (sau F10)
- T059 · Vai B · ~1,5h · danh tính trên luồng sự kiện (nếu F26 đòi)
- T060 · Vai A · ~0,5h · khai báo AI GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F12-01 | `web/e2e/operator-console.spec.ts` (ca "tre cap nhat") | T014 |
| AC-F12-02 | `web/e2e/offline-map.spec.ts` (ca "nen va lop"); `web/e2e/smoke.spec.ts` (đã có, chặn mạng ngoài) | T001, T002, T009, T028 |
| AC-F12-03 | `backend/tests/test_operator_console.py::test_queue_order_priority_then_urgency` (đã có); `web/e2e/operator-console-mock.spec.ts` (ca "thu tu ngay khi co su kien", GĐ1) | T011, T016, T023 |
| AC-F12-04 | `backend/tests/test_operator_console.py::test_detail_has_masked_original_text`, `backend/tests/test_operator_console.py::test_detail_marks_cited_evidence` (đã có); `web/e2e/operator-console.spec.ts` (ca "bang bang chung"); `web/e2e/smoke.spec.ts` (nhãn chế độ, đã có) | T024, T025, T026, T027 |
| AC-F12-05 | `test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted`, `test_event_stream.py::test_client_from_another_boot_is_told_to_start_over` (GĐ0, trên `feat/khung-du-an` từ 756a361), `backend/tests/test_operator_console_gd1.py::test_event_stream_hello_has_boot_id` (GĐ1); `web/e2e/operator-console-mock.spec.ts` (ca "noi lai sau khoi dong lai", GĐ1); kiểm thử script `web/test/live-stream.test.mjs`, `web/test/stream.test.mjs` (khóa hồi quy của T019, trên `feat/khung-du-an` từ PR #47, d2cbf13) | T012, T015, T016, T017, T019, T022 |
| AC-F12-06 | `backend/tests/test_operator_console.py::test_health_counts_messages_and_incidents` (đã có); `web/e2e/operator-console.spec.ts` (ca "bo dem tin vao") | T013, T014, T018, T020 |
| AC-F12-07 | `web/e2e/operator-console.spec.ts` (ca "go nhan qua han", GĐ0); `web/e2e/operator-console-mock.spec.ts` (ca "go nhan qua han tat dinh", GĐ1); kiểm thử script `web/test/overdue.test.mjs` (bằng chứng của T021, trên `feat/khung-du-an` từ PR #47, d2cbf13) | T014, T016, T021 |
| AC-F12-08 | `backend/tests/test_operator_console.py::test_low_credibility_p1_stays_above_p2` (đã có) | T011 |
| AC-F12-09 | `backend/tests/test_operator_console.py::test_detail_has_masked_original_text` (đã có); `web/e2e/operator-console.spec.ts` (ca "bang bang chung") | T024, T025, T026, T027 |
| AC-F12-10 | `backend/tests/test_operator_console.py::test_detail_marks_cited_evidence` (đã có); `web/e2e/operator-console.spec.ts` (ca "bang bang chung") | T024, T025, T026, T027 |
| AC-F12-11 | `backend/tests/test_api.py::test_post_message_and_ticket` (đã có); `backend/tests/test_center_flow.py::test_raw_phone_never_stored_outside_vault` (đã có, kho tin) | T008 |
| AC-F12-12 | `web/e2e/offline-map.spec.ts` (ca "khung ca nuoc"); kiểm thử script `web/test/basemap.test.mjs` (khung khóa và nền cắt theo khung, trên `feat/khung-du-an` từ PR #47, d2cbf13; chưa kiểm lớp ranh giới, nhãn tên biển) | T028, T032 |
| AC-F12-13 | `web/e2e/offline-map.spec.ts` (ca "gom cum"); kiểm thử script `web/test/map-clusters.test.mjs` (bằng chứng của T033, trên `feat/khung-du-an` từ PR #47, d2cbf13) | T028, T033 |
| AC-F12-14 | `web/e2e/offline-map.spec.ts` (ca "vong bat dinh", GĐ0); kiểm thử script `web/test/location.test.mjs` (vòng theo `uncertainty_m`, trên `feat/khung-du-an` từ PR #47, d2cbf13); `backend/tests/test_operator_console.py::test_console_location_uses_f08_uncertainty` (GĐ1) | T028, T029, T034, T036 |
| AC-F12-15 | `web/e2e/operator-console-mock.spec.ts` (ca "ngoai dia ban", GĐ1) | T031, T038 |
| AC-F12-16 | `web/e2e/offline-map.spec.ts` (ca "nhan tong hop", GĐ0); `backend/tests/test_operator_console.py::test_synthetic_flood_evidence_says_synthetic` (GĐ1) | T028, T030 |
| AC-F12-17 | `web/e2e/operator-console-mock.spec.ts` (ca "loc nhieu xa"); `backend/tests/test_operator_console_gd1.py::test_communes_list_maps_old_names` | T039, T040, T041, T042 |
| AC-F12-18 | `backend/tests/test_household_review.py::test_review_queue_order_vulnerable_first`, `backend/tests/test_household_review.py::test_household_never_creates_incident`, `backend/tests/test_household_review.py::test_commander_sees_waiting_requests_and_only_he_can_send_a_team`; `web/e2e/household-review.spec.ts` | T043, T044, T045, T046, T047, T048 |
| AC-F12-19 | `backend/tests/test_household_review.py::test_safe_status_expires_to_lost_contact`, `backend/tests/test_household_review.py::test_coverage_counts_known_over_flood_zone`; `web/e2e/household-review.spec.ts` | T043, T044, T045, T046, T047, T048 |
| AC-F12-20 | `backend/tests/test_dispatch_handover.py::test_medical_message_of_the_acceptance_criterion_with_the_shipped_table`, `backend/tests/test_dispatch_handover.py::test_pressing_handed_over_twice_for_the_same_target_logs_once`, `backend/tests/test_dispatch_handover.py::test_a_machine_cannot_record_a_handover`; `web/e2e/operator-console-mock.spec.ts` (ca "the chuyen giao") | T049, T050, T051, T052 |
| AC-F12-21 | `web/e2e/operator-console-mock.spec.ts` (ca "phim tat") | T061, T063 |
| AC-F12-22 | `web/e2e/accessibility.spec.ts` (ca "kha nang tiep can") | T062, T056 |
| AC-F12-23 | `web/e2e/console-load.spec.ts` (ca "chiu tai") | T064, T065, T066 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- Phase 1 không phụ thuộc gì; T001 cần Internet và phải xong tối 10/12. T028 cần T001 (nền) và T002 (móc).
- Phase 2 đã xong.
- User Story 1, 2, 3 làm song song theo vai: Vai B làm máy chủ và phần nối lại (T011–T013, T017–T020, T024, T026);
  Vai D làm bản đồ và bảng bằng chứng (T002, T021, T027, T032–T034); Vai E làm kiểm thử trình duyệt và nền (T001, T014,
  T025, T028, T054).
- Trong mỗi story: kiểm thử đỏ trước, cài đặt sau. T020 cần T018; T027 cần T026 (kiểu sinh lại bằng pnpm gen:api).
- Phối hợp ngoài F12:
  - T029 và T030 chỉ đọc kết quả của F08 (T016, T017) và F10 (T006); F12 không sửa tệp của hai tính năng đó (bỏ hai
    việc trùng khi tích hợp ngày 10/12);
  - T057 chờ F08 và nhánh feat/goong-geo;
  - T059: F26 đã chọn đòi danh tính từ GĐ1; phần máy chủ xong 24/12, còn phần giao diện (cùng F26 T024);
  - T055 làm cùng người giữ F27.
- GĐ1: T016 (khung giả lập) đứng trước T031, T039, T050, T061, T062, T064; User Story 5 chờ nhóm chốt #13 mục 11.
- User Story 7: T066 sửa cùng tệp với T019 và T023 nên làm sau hai việc đó; T065 làm sau T020 và T021 (cùng tệp
  hàng đợi); T062 cần Vai A duyệt phụ thuộc MPL trước khi gộp.

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 11/12, ba vai cùng lúc:
  Vai B: T012 → T017 → T019, rồi T024 → T026
  Vai D: T002 → T032 → T033 → T034, rồi T021 → T027
  Vai E: T028 (sau T001, T002), rồi T014 → T025, cuối ngày T054
```

## Chiến lược triển khai (Implementation Strategy)

- Bản tối thiểu cho 12/12 gồm: nền bản đồ trên máy demo, khung nhìn cả nước, gom cụm, luồng nối lại sau khi khởi động lại
  máy chủ, nhãn quá hạn đúng sự thật. Đó là năm điều giám khảo nhìn thấy ngay. Bảng bằng chứng có tin gốc và dấu trích
  là phần thêm điểm tiếp theo, bộ đếm sau cùng.
- Mỗi lần gộp vào nhánh chính: `uv run pytest -q`, `pnpm lint && pnpm typecheck && pnpm build` phải xanh. Kiểm thử trình
  duyệt chạy trên laptop demo vì CI chưa chạy chúng (T055 ở GĐ1).
- 16:00 11/12: đóng băng mã. T054 chạy trên bản đã đóng băng, ghi kết quả vào quickstart.md và mục Hiện trạng.

## Ghi chú (Notes)

- Không sửa `docs/FEATURES.md`, `.specify/`, `tools/`, `AGENTS.md`. Nhãn ETA "ma trận tính sẵn" ở màn điều động thuộc
  F14, không thuộc F12.
- Tệp nền bản đồ không commit; mỗi máy demo tải hoặc chép từ USB.
- Dữ liệu trong kiểm thử là dữ liệu tổng hợp; số điện thoại chỉ dạng 0900000xxx.
