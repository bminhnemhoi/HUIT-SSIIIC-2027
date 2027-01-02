---
description: "Danh sách việc của F34 — Nút biên cấp xã"
---

# Tasks: F34 — Nút biên cấp xã

**Đầu vào (Input)**: `specs/034-commune-edge-node/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F34 ở commit dace1a6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi xã, đội, tài khoản, sự vụ và tin nhắn trong kiểm thử là tổng hợp, trừ cây đơn vị
  hành chính.
- Kiểm thử hai vai chạy máy chủ và nút trong cùng tiến trình, nối qua `FlakyTransport` (contracts/sync-api.md mục 6); không cần mạng.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: chốt dữ kiện của xã thí điểm, dựng bản mô phỏng, thêm phụ thuộc và gửi điểm chạm trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~2h] Chọn xã thí điểm đặt nút, người giữ máy, nơi đặt có điện dự phòng; chốt quy chế giữ máy và khóa (ai vào phòng máy, ai giữ mật khẩu ổ, quy trình báo mất) — specs/034-commune-edge-node/research.md — DoD: câu hỏi Q1, Q9 có câu trả lời kèm người chốt và ngày
- [ ] T002 [GĐ2+] [Vai A] [~2h] Đánh giá phần cứng của nút (RAM, đĩa, bộ lưu điện, bộ định tuyến 4G, mô-đun bảo mật phần cứng) và modem USB, SIM, khả năng chuyển số của ban chỉ huy xã sang modem — specs/034-commune-edge-node/research.md — DoD: câu hỏi Q2, Q7 có câu trả lời; danh sách mua có giá và nơi mua
- [ ] T003 [GĐ2+] [Vai E] [~3h] Bản mô phỏng: cấu hình máy chủ và một nút của xã Hòa Thịnh (22276), tài khoản demo mỗi vai của xã và tỉnh, hai xã còn lại của S1 (Hòa Mỹ 22285, Sơn Thành 22250) chỉ ở máy chủ, lịch lỗi đường truyền mẫu (`faults/*.json`), thư mục modem giả lập (`modem/inbox`, `modem/outbox`) kèm tin mẫu, script `tamper_one_event.py` sửa một sự kiện chưa gửi của nút mô phỏng (từ chối chạy khi `CUUNAN_EDGE_SIM` không bật), `README.md` ghi "mô phỏng" — data/edge_sim/ — DoD: hook dự án không cảnh báo số hay thư có dáng thật; `README.md` có lệnh chạy hai tiến trình như quickstart.md mục 3
- [ ] T004 [GĐ2+] [Vai B] [~1h] Thêm `cryptography` (nếu F29 chưa thêm), `pyserial` trong nhóm tùy chọn `edge`, `hypothesis` trong nhóm `dev` (sau khi Q8 được duyệt); ghim phiên bản — backend/pyproject.toml — DoD: `uv sync --extra edge` chạy được; `python tools/check_licenses.py` không lỗi, cảnh báo MPL của Hypothesis có ghi chú duyệt
- [ ] T005 [GĐ2+] [Vai A] [~1h] Gửi điểm chạm cho chủ F01, F02, F19, F26 (câu hỏi Q3, Q4, Q5, Q6) trên issue của từng spec, kèm đường dẫn data-model.md mục 3 — specs/034-commune-edge-node/research.md — DoD: mỗi câu hỏi có đường dẫn bình luận; câu trả lời ghi vào bảng câu hỏi

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, chuỗi sự kiện, cấu hình, vai của tiến trình và khung kiểm thử hai vai dùng cho mọi story.

- [ ] T006 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử hợp đồng (đỏ): `EdgeNode` (một nút hiệu lực mỗi xã ở tầng kho, lý do thu hồi từ 10 ký tự), `EnrollmentCode`, `SyncEvent` (lược đồ theo `kind`, `extra="forbid"`, `commune_code` bắt buộc), `SyncBatch` (`seq` liền), `CommuneWriter`, `SyncConflict` (trường bắt buộc khi `da_xu_ly`, cách xử lý thuộc loại), `NodeHealth`, `FeedItem` — backend/tests/edge/test_edge_models.py — DoD: test_edge_contracts_validate đỏ
- [ ] T007 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử chuỗi sự kiện (đỏ): băm theo dạng chuẩn hóa của F02, `prev_hash` nối tiếp, sự kiện đầu là `edge.chain_start`, sửa một sự kiện làm `verify` báo đúng `seq`; bảng sự kiện của nút từ chối sửa và xóa — backend/tests/edge/test_event_chain.py — DoD: test_event_chain_hash_and_append_only đỏ
- [ ] T008 [GĐ2+] [Vai B] [~2.5h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/edge/models.py — DoD: T006 xanh; pyright 0 lỗi
- [ ] T009 [GĐ2+] [Vai B] [~2.5h] Nhật ký sự kiện của nút: ghi cùng giao dịch với thay đổi, cấp `seq` liền, tính `prev_hash`/`hash`, `verify()`; bản trong bộ nhớ cho GĐ0 và giao diện cho bảng Postgres — backend/src/cuunan/edge/eventlog.py — DoD: T007 xanh
- [ ] T010 [GĐ2+] [Vai B] [~1h] Cấu hình theo data-model.md mục 8 (`CUUNAN_ROLE`, `CUUNAN_EDGE_*`) — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới, giá trị mặc định có ngưỡng ghi "[Mục tiêu]" trong chú thích
- [ ] T011 [GĐ2+] [Vai B] [~2h] Vai của tiến trình: gắn bộ định tuyến `edge_sync`, `edge_admin` theo `CUUNAN_ROLE`; `cuunan-api` nhận `--port` để chạy hai vai trên một máy; điểm vào dòng lệnh `cuunan-edge`, `cuunan-linksim` — backend/src/cuunan/api/main.py — DoD: `CUUNAN_ROLE=edge uv run cuunan-api --port 8010` không mở điểm của máy chủ; `uv run cuunan-edge --help` chạy được
- [ ] T012 [GĐ2+] [Vai E] [~3h] Khung kiểm thử hai vai: `FlakyTransport` với `FaultPlan` có hạt giống, cặp ứng dụng máy chủ và nút trong cùng tiến trình, đồng hồ tiêm vào cho từng bên, chặn mọi kết nối mạng thật trong kiểm thử — backend/tests/edge/conftest.py — DoD: một kiểm thử mẫu gửi nhịp qua `FlakyTransport` với `drop_response` chạy xanh; mở socket ra ngoài làm kiểm thử lỗi
- [ ] T013 [GĐ2+] [Vai B] [~2h] Kho cho thực thể của F34 trên kho trong bộ nhớ (GĐ0): nút, mã ghi danh, sự kiện đã nhận, lô, nơi ghi, mục xung đột, phiên bản thực thể, nguồn cấp theo xã — backend/src/cuunan/store/edge_store.py — DoD: T006 xanh phần ràng buộc ở tầng kho

---

## Phase 3: User Story 1 — Xã vẫn làm việc khi mất đường lên [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: nút tự hạ OFFLINE sau ba nhịp lỡ, chạy đủ bàn trực của xã tại chỗ, chỉ người nâng chế độ, nơi ghi đổi có bắt tay.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T014 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử hạ chế độ (đỏ): ba nhịp lỗi liên tiếp → OFFLINE qua POL-013 với tác nhân `mode-monitor`; nhịp chập chờn không hạ; bộ theo dõi vẫn dò khi chính nó đã hạ, không dò khi người chọn OFFLINE — backend/tests/edge/test_edge_mode.py — DoD: test_node_offline_after_three_failed_beats đỏ — Cập nhật 25/12 (Claude, Minh chưa rà): phần này đã có cho một máy đơn ở F19 (`backend/src/cuunan/modes/monitor.py`, `backend/tests/test_mode_monitor.py`); nhịp của nút biên chưa làm nên ô vẫn mở
- [x] T015 [P] [US1] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử bàn trực OFFLINE (đỏ): trên nút OFFLINE, nhận tin nhập tay và tin modem giả lập, trích xuất bằng quy tắc (mô hình cục bộ giả), gộp, xếp ưu tiên, duyệt, đề xuất và giao đội của xã, cảnh báo P1 chưa có người nhận; đếm kết nối ra ngoài chỉ có nhịp tới máy chủ — backend/tests/edge/test_edge_offline_flow.py — DoD: test_offline_desk_full_flow_no_outbound đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): viết lại cho một máy của xã, vì bản Chung kết không có nút biên. Bàn trực OFFLINE nhận tin từ form, cuộc gọi nhập tay và SMS giả lập, chạy bằng quy tắc, gộp, xếp mức, duyệt, giao đội, cảnh báo P1; 0 kết nối ra ngoài. Phần nút chỉ còn nhịp tới máy chủ kiểm ở T028 — bằng chứng: backend/tests/test_offline_autonomy.py::test_offline_desk_full_flow_no_outbound
- [ ] T016 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử nâng chế độ và trả nơi ghi (đỏ): nhịp ổn định không tự nâng; người không có quyền nâng thì 403; nâng lên ONLINE thì nút ngừng nhận thao tác ghi, đẩy hết, kéo hết, gọi trả nơi ghi; `status.syncing` đúng trong lúc đó; máy chủ từ chối trả nơi ghi khi còn sự kiện chưa áp dụng — backend/tests/edge/test_edge_writer.py — DoD: test_upgrade_human_only_and_handback_after_drain đỏ
- [ ] T017 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử chuyển tiếp khi ONLINE (đỏ): thao tác ghi trên nút đi lên máy chủ kèm `X-Edge-On-Behalf-Of`, bản sao trên nút cập nhật qua nguồn cấp trong 10 giây; máy chủ không trả lời thì bàn trực nhận lỗi và nút không ghi gì; người của xã khác trong tiêu đề thì 403 — backend/tests/edge/test_edge_forward.py — DoD: test_online_writes_forwarded_not_written_locally đỏ
- [ ] T018 [P] [US1] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử khi nút là nơi ghi (đỏ): tài khoản vai xã ghi trên máy chủ thì 423 với thông báo cố định; tin tới máy chủ cho xã chuyển xuống nút khi nút còn nhịp, thành sự vụ `origin = trung_tam` khi nút mất nhịp — backend/tests/edge/test_edge_writer.py — DoD: test_server_blocks_commune_writes_while_node_writes đỏ; test_server_inbound_forwarded_or_central đỏ

### Cài đặt

- [ ] T019 [US1] [GĐ2+] [Vai B] [~2.5h] Điểm nhịp của máy chủ theo contracts/sync-api.md: kiểm chữ ký, cập nhật `EdgeNode`, đẩy nhịp vào `CommuneLinkSource` loại `edge` của F33, trả `server_now`, nơi ghi, tiếp quản — backend/src/cuunan/api/edge_sync.py — DoD: kiểm thử mẫu của T012 và phần nhịp của T014 xanh
- [ ] T020 [US1] [GĐ2+] [Vai B] [~2h] Nhịp của nút là hàm dò của bộ theo dõi F19; bộ theo dõi trên nút dò tiếp khi chính nó đã hạ chế độ (theo Q3; chưa có đồng ý thì dùng bộ theo dõi riêng của nút cùng luật) — backend/src/cuunan/edge/heartbeat.py — DoD: T014 xanh
- [ ] T021 [US1] [GĐ2+] [Vai B] [~1h] Độ lệch đồng hồ: trung vị 8 lần đo gần nhất theo research.md R-13, giữ khi OFFLINE — backend/src/cuunan/edge/clock.py — DoD: backend/tests/edge/test_edge_clock.py::test_offset_median_and_kept_offline xanh
- [ ] T022 [US1] [GĐ2+] [Vai B] [~2h] Nơi ghi của xã ở máy chủ theo vòng đời data-model.md mục 6; ghi `EDGE:WRITER_CHANGED` — backend/src/cuunan/edge/writer.py — DoD: phần nơi ghi của T016, T018 xanh
- [ ] T023 [US1] [GĐ2+] [Vai B] [~1.5h] Phụ thuộc chặn ghi: mọi điểm ghi của vai xã trả 423 khi nơi ghi của xã là nút — backend/src/cuunan/api/edge_guard.py — DoD: test_server_blocks_commune_writes_while_node_writes xanh
- [ ] T024 [US1] [GĐ2+] [Vai B] [~2h] Định tuyến tin tới máy chủ cho xã đang ghi tại nút: chuyển xuống nút qua nguồn cấp, hoặc xử lý tại máy chủ với `origin = trung_tam` (research.md R-09) — backend/src/cuunan/edge/inbound.py — DoD: test_server_inbound_forwarded_or_central xanh
- [ ] T025 [US1] [GĐ2+] [Vai B] [~3h] Chuyển tiếp thao tác ghi khi nơi ghi là máy chủ: ký, `X-Edge-On-Behalf-Of`, chờ tối đa 10 giây, trả nguyên trả lời, không ghi tại chỗ; ứng dụng hiện trường F29 đi cùng đường — backend/src/cuunan/edge/forward.py — DoD: T017 xanh phần nút
- [ ] T026 [US1] [GĐ2+] [Vai B] [~1.5h] Máy chủ nhận yêu cầu chuyển tiếp: chủ thể là cán bộ trong tiêu đề, phạm vi giới hạn ở xã của nút, kiểm khóa tài khoản trên máy chủ, rồi `require(op)` của F26 (theo Q5) — backend/src/cuunan/auth/edge_principal.py — DoD: T017 xanh
- [ ] T027 [US1] [GĐ2+] [Vai B] [~2h] Trả nơi ghi: trình tự phía nút và điểm `POST /api/edge/handback` của máy chủ — backend/src/cuunan/edge/handback.py — DoD: T016 xanh
- [ ] T028 [US1] [GĐ2+] [Vai B] [~2h] Chặn kết nối ra ngoài trên nút khi OFFLINE, trừ nhịp tới `CUUNAN_EDGE_SERVER_URL`; trích xuất dùng mô hình cục bộ hoặc quy tắc, bản đồ, tìm đường, bộ giải chạy tại chỗ theo cấu hình của F19 — backend/src/cuunan/edge/offline_guard.py — DoD: T015 xanh. Bổ sung 24/12: T015 đã xanh trên một máy, nên việc này cần thêm ca trên nút: kết nối ra ngoài chỉ có nhịp tới máy chủ (backend/tests/edge/test_edge_offline_flow.py)
- [ ] T029 [US1] [GĐ2+] [Vai D] [~2.5h] Dải trạng thái trên bàn trực xã: nhãn chế độ, nơi ghi, "Đang đồng bộ…", số sự kiện chờ, "Tỉnh đang tiếp quản từ …", nút nâng chế độ khi bộ theo dõi gợi ý — web/src/components/edge/edge-status-band.tsx — DoD: `pnpm typecheck` 0 lỗi; ảnh chụp ở 390, 768, 1440 trong thư mục bằng chứng của PR
- [ ] T030 [US1] [GĐ2+] [Vai D] [~2h] Kiểm thử trình duyệt: cắt đường truyền ở `cuunan-linksim`, dải đổi sang OFFLINE, duyệt và giao đội trên nút, nối lại, nâng chế độ, thấy "Đang đồng bộ…" rồi bình thường — web/e2e/edge.spec.ts — DoD: ca "offline desk and handback" xanh

---

## Phase 4: User Story 2 — Đồng bộ lại đúng một lần, đúng thứ tự, chuỗi băm hợp lệ [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: mọi sự kiện của nút tới máy chủ đúng một lần, đúng thứ tự, có kiểm chuỗi, đối chiếu và bản neo; tệp không chặn sự vụ.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T031 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử 500 sự kiện (đỏ): nút OFFLINE sinh 500 sự kiện theo kịch bản, nối lại; tập và thứ tự trên máy chủ trùng nút; chuỗi sự kiện và chuỗi nhật ký của nút kiểm hợp lệ — backend/tests/edge/test_sync_exactly_once.py — DoD: test_500_events_exactly_once_in_order đỏ
- [ ] T032 [P] [US2] [GĐ2+] [Vai E] [~2h] Viết kiểm thử lỗi đường truyền (đỏ): mỗi loại lỗi của `FaultPlan` (`drop_request`, `drop_response`, `duplicate`, `swap_next`, `cut_body`) và tổ hợp ngẫu nhiên 50 hạt giống; khe hở trả 409 kèm `expected_seq` và nút gửi lại từ đó — backend/tests/edge/test_sync_exactly_once.py — DoD: test_faults_no_loss_no_duplicate đỏ
- [ ] T033 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử chuỗi hỏng (đỏ): sửa một bản ghi của nút; sửa rồi tính lại băm; gửi lại `seq` cũ với nội dung khác; nút chạy bộ luật khác làm bản ghi áp dụng lại lệch; mỗi ca cách ly cả lô, không áp gì, có `EDGE:CHAIN_BROKEN` đúng lý do, nút hiện "Đồng bộ bị dừng" — backend/tests/edge/test_sync_chain.py — DoD: test_tampered_entry_quarantines_batch đỏ
- [ ] T034 [P] [US2] [GĐ2+] [Vai E] [~1h] Viết kiểm thử bản neo (đỏ): mỗi lô áp dụng có đúng một `EDGE:MERGED` với mã nút, đoạn `seq`, băm cuối hai chuỗi, số áp dụng, số xung đột; quyết định của nút không có bản ghi thứ hai trong chuỗi của máy chủ — backend/tests/edge/test_sync_chain.py — DoD: test_merged_anchor_fields đỏ
- [ ] T035 [P] [US2] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử băng thông thấp (đỏ): DEGRADED với `bandwidth_kbps=128`, sự kiện có ảnh 2 MB; sự kiện sự vụ đi hết trước khi tệp bắt đầu; tệp chỉ gửi khi ONLINE hoặc khi bấm gửi ngay; gửi lại từng phần không tạo bản trùng — backend/tests/edge/test_sync_blobs.py — DoD: test_events_not_blocked_by_blobs đỏ

### Cài đặt

- [ ] T036 [US2] [GĐ2+] [Vai B] [~2h] Ký yêu cầu Ed25519 phía nút và kiểm phía máy chủ, chống phát lại bằng `ts` và `nonce` theo contracts/sync-api.md mục 1 — backend/src/cuunan/edge/signing.py — DoD: backend/tests/edge/test_edge_signing.py::test_signature_replay_and_revoked xanh
- [ ] T037 [US2] [GĐ2+] [Vai B] [~4h] Ghi sự kiện trên nút: bọc các hàm thao tác ở tầng dịch vụ (tin gốc, tạo sự vụ, gắn tin, sửa trường, chuyển trạng thái, ghi đè mức, gộp và tách, đề xuất và duyệt phương án, trạng thái đội, thao tác hiện trường, tin ra) để mỗi thao tác sinh một `SyncEvent` cùng giao dịch, kèm `base_rev`, `actor`, `at`, `clock_offset_ms` (theo Q6) — backend/src/cuunan/edge/recorder.py — DoD: backend/tests/edge/test_edge_recorder.py::test_every_operation_emits_one_event xanh
- [ ] T038 [US2] [GĐ2+] [Vai B] [~2h] Nhật ký quyết định riêng của nút (cùng lớp `DecisionLedger`, tệp hoặc bảng riêng), mỗi bản ghi thành sự kiện `ledger.entry`; `EDGE:CHAIN_START` lúc ghi danh — backend/src/cuunan/edge/node_ledger.py — DoD: phần chuỗi nhật ký của T031 xanh
- [ ] T039 [US2] [GĐ2+] [Vai B] [~3h] Điểm `POST /api/edge/batches` bước 1–4 (chữ ký, phiên bản, nối tiếp, chuỗi sự kiện, chuỗi nhật ký); 409, 413, 426 — backend/src/cuunan/api/edge_sync.py — DoD: phần từ chối của T032, T033 xanh
- [ ] T040 [US2] [GĐ2+] [Vai B] [~3.5h] Áp dụng lô trong một giao dịch (bước 5, 7, 8): gọi tầng dịch vụ với `actor` và `at + offset`, `edge_event_in`, `EntityRev`, nguồn cấp, `applied_through`, `EDGE:MERGED`, sự kiện SSE `edge.merged`; lúc này mọi sự kiện được coi như M3 — backend/src/cuunan/edge/merge.py — DoD: T031, T034 xanh
- [ ] T041 [US2] [GĐ2+] [Vai B] [~2.5h] `MirrorLedger` và đối chiếu bản ghi áp dụng lại với bản ghi của nút (contracts/merge-rules.md mục 3); lệch thì hủy giao dịch và cách ly `phat_lai_lech` — backend/src/cuunan/edge/mirror.py — DoD: ca "bộ luật khác" của T033 xanh
- [ ] T042 [US2] [GĐ2+] [Vai B] [~1.5h] Cách ly lô: `EDGE:CHAIN_BROKEN`, mục cho quản trị, trả `status = cach_ly`; nút hiện thông báo và tiếp tục ghi sự kiện như OFFLINE — backend/src/cuunan/edge/quarantine.py — DoD: T033 xanh
- [ ] T043 [US2] [GĐ2+] [Vai B] [~2.5h] Tác vụ gửi của nút: gom lô theo cỡ, gửi tuần tự, chờ lũy thừa khi lỗi mạng, đặt lại con trỏ khi 409, chạy ở mọi chế độ trừ OFFLINE — backend/src/cuunan/edge/client.py — DoD: T032 xanh
- [ ] T044 [US2] [GĐ2+] [Vai B] [~2.5h] Nguồn cấp theo xã: ghi `FeedItem` cùng giao dịch với mọi thay đổi gắn xã; `GET /api/edge/feed` có trang, 410 khi quá mốc giữ; luồng SSE có `Last-Event-ID` — backend/src/cuunan/edge/feed.py — DoD: backend/tests/edge/test_edge_feed.py::test_feed_paged_resumable_and_scoped xanh
- [ ] T045 [US2] [GĐ2+] [Vai B] [~3h] Dựng lại trên nút: ảnh chụp tới `feed_seq` cộng sự kiện chưa xác nhận áp dụng lại; bỏ phần áp dụng tạm khi `batch.result` về — backend/src/cuunan/edge/projection.py — DoD: backend/tests/edge/test_edge_projection.py::test_node_converges_after_merge xanh
- [ ] T046 [US2] [GĐ2+] [Vai B] [~2h] Điểm `GET /api/edge/snapshot`: dữ liệu của xã tại một `feed_seq` theo contracts/sync-api.md — backend/src/cuunan/edge/snapshot.py — DoD: test_node_converges_after_merge xanh phần ảnh chụp
- [ ] T047 [US2] [GĐ2+] [Vai B] [~2.5h] Tệp đính kèm theo băm nội dung: `PUT /api/edge/blobs/{sha256}` gửi lại từng phần, hàng gửi của nút chỉ chạy khi ONLINE hoặc khi bấm gửi ngay, trạng thái "đang chờ" ở máy chủ — backend/src/cuunan/edge/blobs.py — DoD: T035 xanh

---

## Phase 5: User Story 3 — Xung đột đưa cho người, không bên nào bị ghi đè [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bảng phân loại M1–M15, mục xung đột có hai phía, sự vụ còn mở trong lúc chờ, xử lý bằng thao tác thật.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T048 [P] [US3] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử bảng phân loại phần 1 (đỏ): một ca cho mỗi dòng M1–M8 của contracts/merge-rules.md mục 1 — backend/tests/edge/test_merge_rules.py — DoD: test_merge_m01_scope_rejected, test_merge_m02_held_after_conflict, test_merge_m03_no_other_change_applies, test_merge_m04_commutative_applies, test_merge_m05_field_edit_disjoint_applies, test_merge_m06_field_edit_same_field_conflict, test_merge_m07_transition_from_matches_applies, test_merge_m08_same_result_evidence đỏ
- [ ] T049 [P] [US3] [GĐ2+] [Vai E] [~2.5h] Viết kiểm thử bảng phân loại phần 2 (đỏ): một ca cho mỗi dòng M9–M15 — backend/tests/edge/test_merge_rules.py — DoD: test_merge_m09_two_states, test_merge_m10_team_overlap, test_merge_m11_plan_on_moved_incident, test_merge_m12_suspected_duplicate, test_merge_m13_non_human_p1_downgrade_quarantines, test_merge_m14_field_action_uses_f29_table, test_merge_m15_team_unavailable đỏ
- [ ] T050 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử tiêu chí 3 của danh mục (đỏ): tỉnh tiếp quản và giao đội Z cho A, nút giao Z cho B trùng giờ; hợp nhất giữ cả hai bản ghi, một mục `doi_trung_gio` có `takeover_id`, lệnh của tỉnh còn nguyên, lệnh của nút giữ kèm — backend/tests/edge/test_sync_conflicts.py — DoD: test_takeover_team_overlap_both_kept đỏ
- [ ] T051 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử hai trạng thái (đỏ): nút chuyển A sang `RESOLVED`, máy chủ giao đội cho A; một mục `hai_trang_thai`; A coi là còn mở, giữ sàn P1, cảnh báo P1 chưa có người nhận vẫn chạy; bàn trực đọc được cả hai phiên bản — backend/tests/edge/test_sync_conflicts.py — DoD: test_two_states_keeps_incident_open đỏ
- [ ] T052 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử nghi trùng (đỏ): sự vụ `trung_tam` tạo lúc mất kết nối và sự vụ của nút cùng hộ; hai sự vụ cùng tồn tại, một mục `nghi_trung` kèm lý do của bộ gộp; chỉ gộp sau `gop` — backend/tests/edge/test_sync_conflicts.py — DoD: test_suspected_duplicate_needs_human đỏ
- [ ] T053 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử xử lý (đỏ): mỗi cách xử lý của data-model.md mục 2.6 thực hiện thao tác thật, ghi `EDGE:CONFLICT_RESOLVED` có `approver_id` sau bản ghi của thao tác; bên không chọn còn trong nhật ký; `truc_xa` và chỉ huy xã khác bị 403; chỉ huy tỉnh xử lý được mục có phía tỉnh; cách xử lý bị tắt trả 409 kèm lý do — backend/tests/edge/test_sync_conflicts.py — DoD: test_resolution_real_ops_roles_and_ledger đỏ
- [ ] T054 [P] [US3] [GĐ2+] [Vai E] [~3.5h] Viết kiểm thử thuộc tính có trạng thái (đỏ) với các quy tắc và bất biến P1–P8 của contracts/merge-rules.md mục 6; bỏ qua có thông báo khi chưa cài Hypothesis (Q8) — backend/tests/edge/test_sync_properties.py — DoD: test_sync_state_machine đỏ
- [ ] T055 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử phát lại (đỏ): kịch bản S1 với một lần mất kết nối 3 giờ của xã Hòa Thịnh, tỉnh tiếp quản giữa chừng; mọi vi phạm có mục, không thay đổi hợp lệ nào vào hàng — backend/tests/edge/test_sync_replay.py — DoD: test_replay_disconnect_conflicts_exact đỏ

### Cài đặt

- [ ] T056 [US3] [GĐ2+] [Vai B] [~2h] Phiên bản thực thể: `EntityRev` ở máy chủ, `base_rev` trên nút lấy từ lần hợp nhất trước — backend/src/cuunan/edge/revs.py — DoD: test_merge_m03_no_other_change_applies xanh
- [ ] T057 [US3] [GĐ2+] [Vai B] [~3h] Phân loại M1–M8 và M13 — backend/src/cuunan/edge/merge.py — DoD: T048 xanh
- [ ] T058 [US3] [GĐ2+] [Vai B] [~3.5h] Phân loại M9–M12, M14, M15: khung giờ lệnh giao đã chỉnh độ lệch, `Deduplicator.best_match` trên sự vụ của nguồn khác trong khoảng mất kết nối, bảng R-05 của F29 — backend/src/cuunan/edge/merge.py — DoD: T049 xanh
- [ ] T059 [US3] [GĐ2+] [Vai B] [~2.5h] Mở và gắn mục xung đột, giữ kèm sự kiện sau của cùng thực thể, `EDGE:CONFLICT_OPENED`, nguồn cấp, SSE `edge.conflict` — backend/src/cuunan/edge/conflicts.py — DoD: T050, T052 xanh
- [ ] T060 [US3] [GĐ2+] [Vai B] [~2h] Sự vụ có mục `mo` được coi là còn mở cho sàn P1 và cảnh báo P1 chưa có người nhận; điểm đọc sự vụ trả cả hai phiên bản — backend/src/cuunan/edge/conflicts.py — DoD: T051 xanh
- [ ] T061 [US3] [GĐ2+] [Vai B] [~3.5h] Xử lý mục xung đột theo contracts/merge-rules.md mục 4: kiểm vai, tính cách xử lý đang mở, thao tác thật qua tầng dịch vụ và luật chính sách, `EDGE:CONFLICT_RESOLVED`; điểm `GET /api/sync-conflicts`, `POST …:resolve` — backend/src/cuunan/edge/resolve.py — DoD: T053 xanh (trừ cách `giu_nut` của `doi_trung_gio` khi sự vụ kia `ASSIGNED`, xanh ở T062)
- [ ] T062 [US3] [GĐ2+] [Vai B] [~1.5h] Chuyển `ASSIGNED → TRIAGED` "thu hồi lệnh giao" cho người `chi_huy` có lý do vào bảng chuyển, sau khi chủ F01 đồng ý (câu hỏi Q6) — backend/src/cuunan/domain/state_machine.py — DoD: Q6 (b) đóng; kiểm thử bảng chuyển của F01 xanh với dòng mới; T053 xanh hết — Cập nhật 24/12 (Claude, Minh chưa rà): F01 T058 đã thêm dòng chuyển và Q6 (b) đã được Vai A quyết 24/12; còn T053 (kiểm thử xử lý mục xung đột của nút) chưa viết — bằng chứng: backend/tests/test_state_machine.py::test_commander_revokes_assignment_with_reason
- [ ] T063 [US3] [GĐ2+] [Vai B] [~1h] Nhắc mục `mo` quá `CUUNAN_EDGE_CONFLICT_REMIND_MIN` trên bàn trực xã và màn tỉnh, không tự đóng — backend/src/cuunan/edge/conflicts.py — DoD: backend/tests/edge/test_sync_conflicts.py::test_open_conflict_reminded_never_auto_closed xanh
- [ ] T064 [US3] [GĐ2+] [Vai E] [~2.5h] Kịch bản phát lại có mất kết nối: mở rộng trình phát lại để chạy hai vai, cắt kết nối của một xã theo lịch, tiếp quản theo lịch — backend/src/cuunan/replay/edge_scenario.py — DoD: T055 xanh
- [ ] T065 [US3] [GĐ2+] [Vai D] [~3h] Hàng xung đột trên bàn trực: gộp mục của F34 và xung đột hiện trường F29, cột nguồn, hai phía cạnh nhau, cách xử lý và lý do tắt, ô lý do, viền nhắc — web/src/components/edge/conflict-queue.tsx — DoD: `pnpm typecheck` 0 lỗi; ảnh chụp ở 390, 768, 1440 trong thư mục bằng chứng của PR
- [ ] T066 [US3] [GĐ2+] [Vai D] [~1.5h] Kiểm thử trình duyệt: dựng xung đột giao đội bằng bản mô phỏng, chỉ huy xã chọn giữ lệnh của tỉnh, mục đóng, sự vụ phía nút trở lại chờ đội — web/e2e/edge.spec.ts — DoD: ca "conflict resolution" xanh

---

## Phase 6: User Story 4 — Nút chỉ giữ đúng phần của xã mình [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: ảnh chụp, nguồn cấp, tài khoản và dữ liệu tham chiếu xuống nút đúng một xã; sự kiện của xã khác bị từ chối.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [ ] T067 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử phạm vi xuống nút (đỏ): máy chủ có ba xã; sau ghi danh và kéo nguồn cấp, mọi bản ghi trên nút thuộc xã của nút; sự vụ liên xã chỉ xuống nút của xã sở hữu — backend/tests/edge/test_edge_scope.py — DoD: test_node_receives_only_own_commune đỏ
- [ ] T068 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử sự kiện xã khác và dữ liệu tham chiếu (đỏ): sự kiện mang mã xã khác bị từ chối kèm `EDGE:SCOPE_REJECTED`, sự kiện khác trong lô vẫn áp; tập dữ liệu tham chiếu trên nút bằng đúng `EDGE_REFERENCE_SET` — backend/tests/edge/test_edge_scope.py — DoD: test_foreign_commune_event_rejected_and_reference_set đỏ
- [ ] T069 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử tài khoản (đỏ): nút chỉ có tài khoản của xã; khóa ở máy chủ thì nút khóa ở lần kéo kế tiếp; OFFLINE vẫn đăng nhập được bằng tài khoản đã đồng bộ; tài khoản đã khóa không đăng nhập được — backend/tests/edge/test_edge_accounts.py — DoD: test_accounts_scoped_lock_propagates_offline_login đỏ

### Cài đặt

- [ ] T070 [US4] [GĐ2+] [Vai B] [~2h] Chủ thể nút trong `ScopeResolver` của F33 (phạm vi đúng một xã); ảnh chụp và nguồn cấp lọc bằng cùng hàm; kiểm M1 dùng phạm vi này — backend/src/cuunan/edge/scope.py — DoD: T067, T068 xanh phần sự vụ
- [ ] T071 [US4] [GĐ2+] [Vai B] [~1.5h] `EDGE_REFERENCE_SET` và mục `reference.version` trong nguồn cấp khi một phiên bản đổi — backend/src/cuunan/edge/reference.py — DoD: T068 xanh
- [ ] T072 [US4] [GĐ2+] [Vai B] [~2.5h] Tài khoản của xã xuống nút (`account.upserted`, `account.locked`), đăng nhập tại nút bằng băm mật khẩu của F26 — backend/src/cuunan/edge/accounts.py — DoD: T069 xanh
- [ ] T073 [US4] [GĐ2+] [Vai B] [~1h] Dòng quyền `edge:enroll`, `edge:revoke`, `edge:import`, `edge:fleet_view`, `sync_conflict:resolve` và chủ thể loại nút vào bảng quyền của F26, sau khi chủ F26 đồng ý (câu hỏi Q5) — backend/src/cuunan/auth/permissions.py — DoD: Q5 đóng; kiểm thử ma trận quyền của F26 xanh với dòng mới

---

## Phase 7: User Story 5 — Cài mới, khôi phục và thu hồi khóa [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: mã ghi danh dùng một lần, khóa riêng của nút, thu hồi, nhập từ nút cũ có xác nhận, gói cài kiểm mã băm và mã hóa ổ.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T074 [P] [US5] [GĐ2+] [Vai E] [~2h] Viết kiểm thử khôi phục (đỏ): nút cũ có sự vụ đang mở; tạo mã có thay, ghi danh nút mới; nút mới có đủ sự vụ đang mở của xã; nút cũ `thu_hoi` và lô của nó bị 403; đo thời gian khôi phục trong tiến trình — backend/tests/edge/test_edge_enroll.py — DoD: test_restore_new_node_revokes_old đỏ
- [ ] T075 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử mã ghi danh (đỏ): dùng hai lần, hết hạn, sai xã, mã bịa cùng một thân 400; xã đã có nút hiệu lực mà mã không cho thay thì 409; chỉ `quan_tri` tạo được mã — backend/tests/edge/test_edge_enroll.py — DoD: test_enrollment_code_rules đỏ
- [ ] T076 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử nhập từ nút cũ (đỏ): nhập tệp xuất của nút đã thu hồi; chuỗi kiểm bằng khóa công khai cũ; chỉ chạy hợp nhất sau khi chỉ huy xã xác nhận; chuỗi hỏng thì 422 — backend/tests/edge/test_edge_enroll.py — DoD: test_revoked_node_rejected_and_import_path đỏ
- [ ] T077 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử trình cài (đỏ): gói có một thành phần sai mã băm thì dừng và in tên thành phần; ổ không mã hóa thì dừng; gói đúng thì gọi ghi danh với mã — backend/tests/edge/test_edge_install.py — DoD: test_install_stops_on_bad_hash_and_requires_encryption đỏ

### Cài đặt

- [ ] T078 [US5] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/edge/enrollment-codes`: mã 12 ký tự base32, lưu băm, hạn, `replace_node_id`; `EDGE:ENROLLMENT_ISSUED`; khi `CUUNAN_EDGE_SIM=1`, máy chủ tạo sẵn một mã cho Hòa Thịnh lúc khởi động và ghi vào `data/edge_sim/enrollment-code.txt` — backend/src/cuunan/api/edge_admin.py — DoD: T075 xanh phần tạo mã; khởi động bản mô phỏng sinh tệp mã
- [ ] T079 [US5] [GĐ2+] [Vai B] [~3h] Ghi danh: nút sinh khóa Ed25519 (quyền 0600), `POST /api/edge/enroll`, cấp `node_id` và `node_code`, thu hồi nút cũ khi mã cho thay, `EDGE:ENROLLED`; lệnh `cuunan-edge enroll` nạp ảnh chụp — backend/src/cuunan/edge/enroll.py — DoD: T075 xanh; phần ghi danh của T074 xanh
- [ ] T080 [US5] [GĐ2+] [Vai B] [~1h] Thu hồi nút: `POST /api/edge/nodes/{node_id}:revoke`, nơi ghi về máy chủ, mục cho quản trị, `EDGE:REVOKED` — backend/src/cuunan/api/edge_admin.py — DoD: T074 xanh
- [ ] T081 [US5] [GĐ2+] [Vai B] [~2.5h] Xuất nhật ký của nút (`cuunan-edge export-events`), nhập vào máy chủ, xác nhận của chỉ huy xã, hợp nhất với `origin` là nút cũ, `EDGE:IMPORTED` — backend/src/cuunan/edge/importer.py — DoD: T076 xanh
- [ ] T082 [US5] [GĐ2+] [Vai E] [~3h] Gói ngoại tuyến của F27 với tùy chọn `--edge`: profile `edge`, đồ thị đường và ma trận của tỉnh với loại `routing` mới trong bảng kê, bỏ kịch bản demo — infra/offline/build-bundle.sh — DoD: bảng kê sinh ra hợp lệ theo `bundle-manifest.schema.json` đã thêm `routing`; `tools/check_offline_bundle.py` đạt trên gói
- [ ] T083 [US5] [GĐ2+] [Vai E] [~2.5h] Trình cài của nút: bước kiểm gói của F27, kiểm ổ mã hóa toàn phần, hỏi mã, gọi `cuunan-edge enroll`; hướng dẫn mã hóa ổ khi cài hệ điều hành — infra/edge/install.sh — DoD: T077 xanh
- [ ] T084 [US5] [GĐ2+] [Vai E] [~2h] Đo khôi phục trên máy đích ở xã thí điểm: từ lúc cắm ổ cài tới lúc bàn trực có đủ sự vụ đang mở (SC-006) — specs/034-commune-edge-node/quickstart.md — DoD: bảng kết quả đo có số kèm mã commit, cấu hình máy và ngày

---

## Phase 8: User Story 6 — Tin nhắn qua modem cục bộ khi máy chủ không tới được [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: modem là bộ nối kênh của F05 có bản giả lập, tin vào hàng của nút, tin ra theo mẫu, đồng bộ lên đúng một lần.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T085 [P] [US6] [GĐ2+] [Vai E] [~2h] Viết bộ kiểm thử hợp đồng modem (đỏ) theo contracts/local-modem.md mục 4, tham số hóa `sim` và `real` (đánh dấu `real`) — backend/tests/edge/test_local_modem_contract.py — DoD: test_local_modem_contract đỏ; test_sim_modem_no_network_and_labelled đỏ
- [ ] T086 [P] [US6] [GĐ2+] [Vai E] [~1h] Viết kiểm thử bật modem thật (đỏ): đổi `sms_modem` sang `real` mà báo cáo chưa đạt hoặc khác mã commit thì 409 kèm ca; mất tín hiệu, hết tiền thì tin giữ ở hàng chờ và bàn trực có cảnh báo — backend/tests/edge/test_local_modem_contract.py — DoD: test_real_modem_requires_report_and_keeps_outbox đỏ
- [ ] T087 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử đồng bộ tin modem (đỏ): 20 tin SMS nhận lúc OFFLINE lên máy chủ mỗi tin đúng một lần; một người gửi cũng báo qua kênh web tới máy chủ, hai tin đi qua gộp trùng — backend/tests/edge/test_edge_modem_sync.py — DoD: test_modem_sms_synced_once_and_deduplicated đỏ
- [ ] T088 [P] [US6] [GĐ2+] [Vai E] [~1h] Viết kiểm thử trả lời qua modem (đỏ): tin trả lời cho tin đến qua modem đi ra từ modem ở mọi nơi ghi; khi nơi ghi là máy chủ, tin đi qua nguồn cấp `citizen_message.via_modem`; tin sai mẫu bị chặn bởi POL-002 và nằm ở hàng chờ kèm lý do — backend/tests/edge/test_edge_modem_sync.py — DoD: test_reply_to_modem_sms_goes_via_modem đỏ

### Cài đặt

- [ ] T089 [US6] [GĐ2+] [Vai B] [~2.5h] `SimModemAdapter` và vòng hỏi của bộ nối trên nút theo F05: khóa `update_id` bằng băm, che số gửi, ghép tin dài, cổng tiếp nhận của nút — backend/src/cuunan/edge/modem.py — DoD: T085 xanh với `sim`
- [ ] T090 [US6] [GĐ2+] [Vai B] [~3h] `LocalModemAdapter`: lệnh AT của contracts/local-modem.md mục 2 qua pyserial, đọc mức tín hiệu, ánh xạ lỗi `+CMS ERROR` sang `outcome` — backend/src/cuunan/edge/modem.py — DoD: T085 xanh với modem giả ở tầng cổng nối tiếp (vòng lặp lệnh AT ghi sẵn)
- [ ] T091 [US6] [GĐ2+] [Vai B] [~2.5h] Hàng `modem_outbox`: chỉ F16 đưa tin vào sau POL-002, thử lại có giới hạn, không xóa khi lỗi; nhận `citizen_message.via_modem` từ nguồn cấp; báo kết quả bằng sự kiện — backend/src/cuunan/edge/modem_outbox.py — DoD: T086 phần hàng chờ, T088 xanh
- [ ] T092 [US6] [GĐ2+] [Vai B] [~1h] Đăng ký `sms_modem` vào cơ chế bật kênh có điều kiện của F30 (`POST /api/channels/sms_modem:mode`) — backend/src/cuunan/edge/modem.py — DoD: T086 xanh
- [ ] T093 [US6] [GĐ2+] [Vai B] [~1h] Tin SMS của modem đi lên như sự kiện `raw_message.received` và qua gộp trùng ở máy chủ như mọi tin — backend/src/cuunan/edge/recorder.py — DoD: T087 xanh
- [ ] T094 [US6] [GĐ2+] [Vai E] [~2h] Chạy bộ kiểm thử hợp đồng với modem thật ở xã thí điểm và lưu báo cáo — infra/edge/modem-contract.json — DoD: báo cáo đạt mọi ca, trùng mã commit; không có số điện thoại trong báo cáo

---

## Phase 9: User Story 7 — Theo dõi đội máy trạm [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: trang sức khỏe trên nút, màn máy trạm ở máy chủ, xử lý phiên bản giao thức không tương thích.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T095 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử trang sức khỏe (đỏ): `GET /api/edge/health` có đủ trường của data-model.md mục 2.8; ổ không mã hóa và thành phần sai mã băm hiện đúng cờ; modem giả lập ghi `sim` — backend/tests/edge/test_edge_health.py — DoD: test_node_health_fields đỏ
- [ ] T096 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử màn máy trạm (đỏ): ba nút mô phỏng (bình thường, mất nhịp từ hôm qua, lệch đồng hồ 4 phút); cờ đúng; `chi_huy_tinh` xem được, không thu hồi được; `quan_tri` thu hồi được; nút ngoài tỉnh không hiện — backend/tests/edge/test_edge_fleet.py — DoD: test_fleet_view_flags_and_admin_only đỏ
- [ ] T097 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử phiên bản giao thức (đỏ): nút gửi lô với `protocol_version` dưới mức tối thiểu thì 426; sự kiện của nút còn nguyên; bàn trực của nút hiện "cần cập nhật phần mềm" và vẫn làm việc như OFFLINE — backend/tests/edge/test_edge_fleet.py — DoD: test_incompatible_protocol_rejected_events_kept đỏ

### Cài đặt

- [ ] T098 [US7] [GĐ2+] [Vai B] [~2.5h] Thu `NodeHealth` trên nút: đĩa còn, ổ mã hóa, kiểm bảng kê của F27 lúc khởi động, mô hình đã nạp, phiên bản bản đồ và đồ thị đường, modem, hàng chờ; điểm `GET /api/edge/health`, `GET /api/edge/status`; dọn tệp đã đồng bộ khi đĩa dưới ngưỡng — backend/src/cuunan/edge/health.py — DoD: T095 xanh
- [ ] T099 [US7] [GĐ2+] [Vai B] [~2h] Điểm `GET /api/edge/nodes`, `GET /api/edge/nodes/{node_id}`, `GET /api/edge/batches` theo contracts/edge-admin-api.md, cờ cảnh báo; cờ `chay_ban_thu_hoi` khi `running_release` là bản đã bị thu hồi — backend/src/cuunan/api/edge_admin.py — DoD: T096 xanh
- [ ] T100 [US7] [GĐ2+] [Vai B] [~1h] Kiểm phiên bản giao thức ở nhịp và lô; nút nhận 426 thì dừng gửi, giữ sự kiện, báo bàn trực — backend/src/cuunan/edge/client.py — DoD: T097 xanh
- [ ] T101 [US7] [GĐ2+] [Vai D] [~2.5h] Trang `/suc-khoe` trên nút theo nhóm của contracts/edge-admin-api.md mục 3, nhãn "mô phỏng" — web/src/app/suc-khoe/page.tsx — DoD: `pnpm typecheck` 0 lỗi; ảnh chụp ở 390, 768, 1440 trong thư mục bằng chứng của PR
- [ ] T102 [US7] [GĐ2+] [Vai D] [~3h] Trang `/may-tram` ở máy chủ: bảng nút, lọc theo cờ, tạo mã ghi danh (mã hiện một lần), thu hồi có lý do, lô cách ly; chỉ `quan_tri` thấy nút thao tác — web/src/app/may-tram/page.tsx — DoD: `pnpm typecheck` 0 lỗi; ảnh chụp ở 390, 768, 1440 trong thư mục bằng chứng của PR
- [ ] T103 [US7] [GĐ2+] [Vai D] [~1.5h] Kiểm thử trình duyệt: quản trị tạo mã, nút mô phỏng ghi danh, màn máy trạm hiện nút, trang sức khỏe của nút hiện đủ nhóm — web/e2e/edge.spec.ts — DoD: ca "fleet and health" xanh

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T104 [GĐ2+] [Vai B] [~2.5h] Bảng Postgres của máy chủ và của nút theo data-model.md mục 4, trình kích hoạt chỉ thêm cho `edge_event`, `edge_event_in`, `edge_ledger_entry` — infra/db/schema.sql — DoD: `backend/tests/test_schema_sql.py` xanh
- [ ] T105 [P] [GĐ2+] [Vai B] [~1.5h] Kiểm thử trên Postgres (đánh dấu `postgres`): sửa hay xóa sự kiện bị từ chối; hai nút hiệu lực cùng xã bị ràng buộc duy nhất chặn; áp dụng lô bị hủy giữa chừng không để lại dòng nào — backend/tests/edge/test_edge_schema_pg.py — DoD: test_edge_tables_append_only_and_unique_active xanh trên Postgres của `infra/docker-compose.yml`
- [ ] T106 [GĐ2+] [Vai E] [~2.5h] `cuunan-linksim --listen <host:cổng> --upstream <url>`: proxy HTTP giữa nút và máy chủ, trang điều khiển ghi "mô phỏng", `POST /control`, nạp lịch lỗi từ `data/edge_sim/faults/`, nhật ký đổi trạng thái — backend/src/cuunan/edge/linksim.py — DoD: backend/tests/edge/test_linksim.py::test_linksim_toggle_and_faults xanh; không mở cổng ra ngoài 127.0.0.1
- [ ] T107 [GĐ2+] [Vai B] [~0.5h] Thêm mười một loại bản ghi `EDGE:*` của data-model.md mục 7 vào bảng loại bản ghi của tài liệu tổng thể — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ mười một loại kèm "F34"
- [ ] T108 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F34 và ba phụ thuộc (`cryptography`, `pyserial`, `hypothesis`) kèm giấy phép và lý do — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F34 và dòng phụ thuộc
- [ ] T109 [GĐ2+] [Vai B] [~1.5h] Lệnh `cuunan-edge ledger-export` và `cuunan-edge verify` cho chuỗi của từng nút kèm các bản neo (dùng tới khi F02 xuất chung, câu hỏi Q4) — backend/src/cuunan/edge/cli.py — DoD: backend/tests/edge/test_edge_cli.py::test_node_ledger_export_and_verify xanh
- [x] T110 [P] [GĐ2+] [Vai E] [~3h] Kiểm tự chủ 72 giờ tăng tốc: đồng hồ tiêm vào, nút OFFLINE nhận tin theo nhịp kịch bản suốt 72 giờ, đo đĩa, bộ nhớ, độ dài hàng chờ; không sự kiện nào bị xóa; nối lại hợp nhất xong — backend/tests/edge/test_edge_autonomy.py — DoD: test_72h_accelerated_autonomy xanh; số đo ghi vào quickstart.md mục 8 — Cập nhật 24/12 (Claude, Minh chưa rà): viết lại cho một máy của xã, có một lần tắt ngang ở giữa. 72 giờ kịch bản, 879 tin, mất 0, 0 kết nối ra ngoài; ghi kho chậm dần từ 1,02 ms lên 88,38 ms. Phần nối lại và hợp nhất kiểm ở T113 — bằng chứng: backend/tests/test_offline_autonomy.py::test_72h_accelerated_autonomy; specs/034-commune-edge-node/quickstart.md (mục 8)
- [ ] T111 [P] [GĐ2+] [Vai E] [~2h] Kiểm tải đồng bộ: 5.000 sự kiện với mọi loại lỗi (SC-001); 500 sự kiện ở `bandwidth_kbps=1000` dưới 60 giây (SC-005) — backend/tests/edge/test_sync_load.py — DoD: test_5000_events_with_faults xanh; test_500_events_under_60s_at_1mbps xanh; số đo ghi vào quickstart.md mục 8 kèm cấu hình máy
- [ ] T112 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE với bản mô phỏng hai tiến trình, sửa lệnh sai — specs/034-commune-edge-node/quickstart.md — DoD: mọi lệnh chạy được, kết quả ghi kèm mã commit
- [ ] T113 [GĐ2+] [Vai E] [~3h] Diễn tập ở xã thí điểm: cắt đường lên thật, xã làm việc trên nút, nối lại, đo thời gian hợp nhất và tự chủ trên máy đích (SC-005, SC-007) — specs/034-commune-edge-node/quickstart.md — DoD: bảng mục 8 có số kèm mã commit và ngày diễn tập
- [ ] T114 [GĐ2+] [Vai C] [~2h] Đo thời gian trích xuất mỗi tin của mô hình cục bộ trên phần cứng của nút; chọn mô hình theo D5 của README và ngưỡng 60 giây của F19 — specs/034-commune-edge-node/quickstart.md — DoD: bảng mục 8 có thời gian trung vị và phân vị 95 kèm tên mô hình, cấu hình máy

---

## Phase 11: User Story 8 — Nút đang chạy nhận bản mô hình mới và quay về tại chỗ [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: bản phát hành mô hình của F37 đi xuống nút qua nguồn cấp, được kiểm chữ ký và băm rồi mới bật; nút quay về bản trước ngay tại chỗ; máy chủ biết nút nào đang chạy bản nào. Hợp đồng bên F37: F37-T101 (lệnh `cuunan-edge release`, kiểm gói theo contracts/release-manifest.md mục 4).

**Kiểm thử độc lập**: như spec User Story 8.

### Kiểm thử

- [ ] T115 [P] [US8] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử nguồn cấp và điểm tải (đỏ): máy chủ ghi `release.available`, `release.activated`, `release.revoked` đúng xã; tệp tải từng phần qua `FlakyTransport` cắt giữa chừng rồi tiếp tục được; nút ngoài xã bị 403; địa chỉ theo băm nội dung; tệp cắt giữa chừng chưa kiểm băm thì chưa được tính là một bản của nút — backend/tests/edge/test_edge_release_feed.py — DoD: test_release_download_resumable_and_scoped đỏ
- [ ] T116 [P] [US8] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử bật bản mới trên nút (đỏ): chỉ bật khi nhận `release.activated`; chữ ký sai hoặc băm sai thì giữ bản cũ và bàn trực báo; nút OFFLINE ở lại bản đang chạy; giữ đúng hai bản gần nhất; tệp tải dở hoặc sai băm không tính vào hai bản đang giữ và không đẩy mất bản dự phòng — backend/tests/edge/test_edge_release_apply.py — DoD: test_release_activates_only_on_signal_and_verified đỏ
- [ ] T117 [P] [US8] [GĐ2+] [Vai E] [~2h] Viết kiểm thử quay về (đỏ): lệnh tại chỗ chỉ chạy với `chi_huy` của xã, vai khác bị 403 kèm `AUTH:TU_CHOI`; `release.revoked` làm nút áp dụng bản trước nếu còn giữ, không còn thì giữ nguyên và báo; không bao giờ tới bản chưa ký; nối lại thì máy chủ nhận `release.rolled_back`, không đổi bản đang bật của máy chủ, không xung đột; `release.revoked` cho bản dự phòng chỉ xóa nó khỏi danh sách hai bản, không đổi gì khác; quay về, nối lại, đồng bộ hai lần thì nút vẫn chạy bản trước (giữ tại chỗ), và chỉ bỏ giữ khi có `release.activated` mới hơn hoặc `chi_huy` gỡ giữ — backend/tests/edge/test_edge_release_rollback.py — DoD: test_local_rollback_chi_huy_only_and_recorded và test_rolled_back_event_never_conflicts đỏ

### Cài đặt

- [ ] T118 [US8] [GĐ2+] [Vai B] [~2.5h] Máy chủ ghi ba loại mục `release.*` vào `commune_feed` khi F37 phát hành, kích hoạt hoặc thu hồi; điểm `GET /api/edge/releases/{sha256}` tải từng phần, chỉ cho nút của xã có `release.available` — backend/src/cuunan/api/edge_sync.py — DoD: T115 xanh
- [ ] T119 [US8] [GĐ2+] [Vai B] [~3h] Nút: tải từng phần khi ONLINE, kiểm chữ ký phát hành và băm bằng hàm kiểm gói của F37-T101, giữ hai bản, bật khi nhận `release.activated`, áp dụng `release.revoked` khi bản trước còn giữ; báo bàn trực khi từ chối; trạng thái giữ tại chỗ: bỏ qua `release.activated` không mới hơn lần quay về, lệnh `chi_huy` gỡ giữ — backend/src/cuunan/edge/release_sync.py — DoD: T116 xanh; phần `release.revoked` của T117 xanh
- [ ] T120 [US8] [GĐ2+] [Vai B] [~2h] Thêm loại sự kiện `release.rolled_back` vào danh sách đóng; nút ghi sự kiện khi lệnh quay về tại chỗ chạy; máy chủ phân loại "ghi bằng chứng" (bảng R-05, dòng mới) và đặt `running_release` của nút; nhịp báo mang `running_release` và `release_hold` — backend/src/cuunan/edge/merge.py — DoD: T117 xanh
- [ ] T121 [US8] [GĐ2+] [Vai D] [~1h] Thêm cột "Bản mô hình đang chạy" vào bảng nút ở `/may-tram` và vào kiểm thử của màn; đánh dấu nút đang chạy bản đã thu hồi — web/src/app/may-tram/page.tsx — DoD: `pnpm typecheck` 0 lỗi; T096 mở rộng một ca cho cột, xanh; ảnh chụp ở 390, 768, 1440 trong thư mục bằng chứng của PR
- [ ] T122 [US8] [GĐ2+] [Vai E] [~1.5h] Gói cài `--edge` mang khóa công khai kiểm chữ ký phát hành như một thành phần có băm trong bảng kê — infra/offline/build-bundle.sh — DoD: bảng kê hợp lệ theo `bundle-manifest.schema.json`; T077 mở rộng một ca "sai băm khóa công khai thì dừng cài", xanh

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F34 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết không có nút biên; laptop demo chạy OFFLINE là nguyên mẫu của nút (đề án mục 11).

### GĐ2+ (sau Chung kết)

Đợt 1 (làm và kiểm trên bản mô phỏng máy chủ và một nút qua bộ giả lập đường truyền, trước khi có xã thí điểm và máy thật):
nền tảng, chế độ và nơi ghi, đồng bộ đúng một lần, hợp nhất và hàng xung đột, phạm vi, ghi danh và trình cài, modem giả lập,
màn máy trạm, bản phát hành mô hình xuống nút, bảng Postgres, kiểm tự chủ và kiểm tải.

- T003 · Vai E · ~3h · bản mô phỏng máy chủ và một nút
- T004 · Vai B · ~1h · phụ thuộc mới
- T005 · Vai A · ~1h · gửi điểm chạm F01, F02, F19, F26
- T006 · Vai B · ~1.5h · kiểm thử hợp đồng (đỏ)
- T007 · Vai B · ~1h · kiểm thử chuỗi sự kiện (đỏ)
- T008 · Vai B · ~2.5h · hợp đồng
- T009 · Vai B · ~2.5h · nhật ký sự kiện của nút
- T010 · Vai B · ~1h · cấu hình
- T011 · Vai B · ~2h · vai của tiến trình, dòng lệnh
- T012 · Vai E · ~3h · khung kiểm thử hai vai
- T013 · Vai B · ~2h · kho của F34
- T014 · Vai E · ~1.5h · kiểm thử hạ chế độ (đỏ)
- T015 · Vai E · ~2.5h · kiểm thử bàn trực OFFLINE (đỏ)
- T016 · Vai E · ~1.5h · kiểm thử nâng chế độ, trả nơi ghi (đỏ)
- T017 · Vai E · ~1.5h · kiểm thử chuyển tiếp khi ONLINE (đỏ)
- T018 · Vai E · ~1.5h · kiểm thử nút là nơi ghi (đỏ)
- T019 · Vai B · ~2.5h · điểm nhịp
- T020 · Vai B · ~2h · nhịp của nút, dò khi OFFLINE
- T021 · Vai B · ~1h · độ lệch đồng hồ
- T022 · Vai B · ~2h · nơi ghi của xã
- T023 · Vai B · ~1.5h · chặn ghi 423
- T024 · Vai B · ~2h · định tuyến tin tới máy chủ
- T025 · Vai B · ~3h · chuyển tiếp thao tác ghi
- T026 · Vai B · ~1.5h · chủ thể chuyển tiếp ở máy chủ
- T027 · Vai B · ~2h · trả nơi ghi
- T028 · Vai B · ~2h · chặn kết nối khi OFFLINE
- T029 · Vai D · ~2.5h · dải trạng thái bàn trực
- T030 · Vai D · ~2h · e2e offline và trả nơi ghi
- T031 · Vai E · ~2h · kiểm thử 500 sự kiện (đỏ)
- T032 · Vai E · ~2h · kiểm thử lỗi đường truyền (đỏ)
- T033 · Vai E · ~1.5h · kiểm thử chuỗi hỏng (đỏ)
- T034 · Vai E · ~1h · kiểm thử bản neo (đỏ)
- T035 · Vai E · ~1.5h · kiểm thử băng thông thấp (đỏ)
- T036 · Vai B · ~2h · ký yêu cầu
- T037 · Vai B · ~4h · ghi sự kiện trên nút
- T038 · Vai B · ~2h · nhật ký riêng của nút
- T039 · Vai B · ~3h · nhận lô bước 1–4
- T040 · Vai B · ~3.5h · áp dụng lô
- T041 · Vai B · ~2.5h · đối chiếu nhật ký
- T042 · Vai B · ~1.5h · cách ly lô
- T043 · Vai B · ~2.5h · tác vụ gửi của nút
- T044 · Vai B · ~2.5h · nguồn cấp theo xã
- T045 · Vai B · ~3h · dựng lại trên nút
- T046 · Vai B · ~2h · ảnh chụp
- T047 · Vai B · ~2.5h · tệp đính kèm
- T048 · Vai E · ~2.5h · kiểm thử M1–M8 (đỏ)
- T049 · Vai E · ~2.5h · kiểm thử M9–M15 (đỏ)
- T050 · Vai E · ~1.5h · kiểm thử tiêu chí 3 (đỏ)
- T051 · Vai E · ~1.5h · kiểm thử hai trạng thái (đỏ)
- T052 · Vai E · ~1h · kiểm thử nghi trùng (đỏ)
- T053 · Vai E · ~2h · kiểm thử xử lý xung đột (đỏ)
- T054 · Vai E · ~3.5h · kiểm thử thuộc tính (đỏ)
- T055 · Vai E · ~2h · kiểm thử phát lại có mất kết nối (đỏ)
- T056 · Vai B · ~2h · phiên bản thực thể
- T057 · Vai B · ~3h · phân loại M1–M8, M13
- T058 · Vai B · ~3.5h · phân loại M9–M12, M14, M15
- T059 · Vai B · ~2.5h · mở mục xung đột
- T060 · Vai B · ~2h · sự vụ còn mở khi có xung đột
- T061 · Vai B · ~3.5h · xử lý mục xung đột
- T062 · Vai B · ~1.5h · chuyển thu hồi lệnh giao
- T063 · Vai B · ~1h · nhắc mục quá hạn
- T064 · Vai E · ~2.5h · phát lại hai vai
- T065 · Vai D · ~3h · hàng xung đột trên bàn trực
- T066 · Vai D · ~1.5h · e2e xử lý xung đột
- T067 · Vai E · ~1.5h · kiểm thử phạm vi xuống nút (đỏ)
- T068 · Vai E · ~1h · kiểm thử xã khác, tham chiếu (đỏ)
- T069 · Vai E · ~1.5h · kiểm thử tài khoản (đỏ)
- T070 · Vai B · ~2h · chủ thể nút trong phạm vi
- T071 · Vai B · ~1.5h · dữ liệu tham chiếu
- T072 · Vai B · ~2.5h · tài khoản xuống nút
- T073 · Vai B · ~1h · dòng quyền F26
- T074 · Vai E · ~2h · kiểm thử khôi phục (đỏ)
- T075 · Vai E · ~1h · kiểm thử mã ghi danh (đỏ)
- T076 · Vai E · ~1.5h · kiểm thử nhập từ nút cũ (đỏ)
- T077 · Vai E · ~1.5h · kiểm thử trình cài (đỏ)
- T078 · Vai B · ~2h · tạo mã ghi danh
- T079 · Vai B · ~3h · ghi danh
- T080 · Vai B · ~1h · thu hồi nút
- T081 · Vai B · ~2.5h · xuất và nhập nhật ký nút cũ
- T082 · Vai E · ~3h · gói ngoại tuyến --edge
- T083 · Vai E · ~2.5h · trình cài của nút
- T085 · Vai E · ~2h · kiểm thử hợp đồng modem (đỏ)
- T086 · Vai E · ~1h · kiểm thử bật modem thật (đỏ)
- T087 · Vai E · ~1.5h · kiểm thử đồng bộ tin modem (đỏ)
- T088 · Vai E · ~1h · kiểm thử trả lời qua modem (đỏ)
- T089 · Vai B · ~2.5h · modem giả lập, vòng hỏi
- T090 · Vai B · ~3h · modem thật, lệnh AT
- T091 · Vai B · ~2.5h · hàng tin ra qua modem
- T092 · Vai B · ~1h · bật modem qua F30
- T093 · Vai B · ~1h · tin modem lên máy chủ
- T095 · Vai E · ~1h · kiểm thử trang sức khỏe (đỏ)
- T096 · Vai E · ~1.5h · kiểm thử màn máy trạm (đỏ)
- T097 · Vai E · ~1h · kiểm thử phiên bản giao thức (đỏ)
- T098 · Vai B · ~2.5h · sức khỏe của nút
- T099 · Vai B · ~2h · điểm màn máy trạm
- T100 · Vai B · ~1h · kiểm phiên bản giao thức
- T101 · Vai D · ~2.5h · trang sức khỏe
- T102 · Vai D · ~3h · trang máy trạm
- T103 · Vai D · ~1.5h · e2e máy trạm và sức khỏe
- T104 · Vai B · ~2.5h · bảng Postgres
- T105 · Vai B · ~1.5h · kiểm thử Postgres
- T106 · Vai E · ~2.5h · bộ giả lập đường truyền
- T107 · Vai B · ~0.5h · loại bản ghi nhật ký
- T108 · Vai A · ~0.5h · khai báo AI
- T109 · Vai B · ~1.5h · xuất và kiểm chuỗi nút
- T110 · Vai E · ~3h · kiểm tự chủ 72 giờ
- T111 · Vai E · ~2h · kiểm tải đồng bộ
- T112 · Vai E · ~1h · quickstart
- T115 · Vai E · ~1.5h · kiểm thử nguồn cấp và điểm tải bản phát hành
- T116 · Vai E · ~1.5h · kiểm thử bật bản mới trên nút
- T117 · Vai E · ~2h · kiểm thử quay về tại chỗ
- T118 · Vai B · ~2.5h · nguồn cấp và điểm tải `release.*`
- T119 · Vai B · ~3h · nút tải, kiểm, bật bản phát hành
- T120 · Vai B · ~2h · sự kiện `release.rolled_back`
- T121 · Vai D · ~1h · cột bản mô hình ở màn máy trạm
- T122 · Vai E · ~1.5h · khóa công khai phát hành trong gói cài

Đợt 2 (khi có xã thí điểm, phần cứng và modem; mùa mưa lũ 2027, GĐ3): chốt xã và phần cứng, đo trên máy đích, modem thật,
diễn tập.

- T001 · Vai A · ~2h · xã thí điểm, quy chế giữ máy
- T002 · Vai A · ~2h · phần cứng nút, modem, SIM
- T084 · Vai E · ~2h · đo khôi phục trên máy đích
- T094 · Vai E · ~2h · báo cáo modem thật
- T113 · Vai E · ~3h · diễn tập ở xã thí điểm
- T114 · Vai C · ~2h · đo mô hình cục bộ trên nút

Tổng: 122 việc, ~240 giờ. Đợt 1: 116 việc, ~227 giờ. Đợt 2: 6 việc, ~13 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F34-01 | `backend/tests/edge/test_edge_mode.py::test_node_offline_after_three_failed_beats`, `backend/tests/test_offline_autonomy.py::test_offline_desk_full_flow_no_outbound` (một máy); `backend/tests/edge/test_edge_offline_flow.py` (ca trên nút, chưa có, T028), `web/e2e/edge.spec.ts` (ca "offline desk and handback") | T014, T015, T019, T020, T028, T029, T030 |
| AC-F34-02 | `backend/tests/edge/test_sync_exactly_once.py::test_500_events_exactly_once_in_order` | T031, T037, T038, T039, T040, T043 |
| AC-F34-03 | `backend/tests/edge/test_sync_conflicts.py::test_takeover_team_overlap_both_kept` | T050, T058, T059 |
| AC-F34-04 | `backend/tests/edge/test_edge_scope.py::test_node_receives_only_own_commune` | T067, T070 |
| AC-F34-05 | `backend/tests/edge/test_edge_enroll.py::test_restore_new_node_revokes_old` | T074, T079, T080, T084 |
| AC-F34-06 | `backend/tests/edge/test_local_modem_contract.py::test_local_modem_contract`, `backend/tests/edge/test_local_modem_contract.py::test_sim_modem_no_network_and_labelled` | T085, T089, T090 |
| AC-F34-07 | `backend/tests/test_offline_autonomy.py::test_offline_desk_full_flow_no_outbound` (một máy); `backend/tests/edge/test_edge_offline_flow.py` (ca trên nút, chưa có, T028), `backend/tests/edge/test_edge_clock.py::test_offset_median_and_kept_offline` | T015, T021, T028 |
| AC-F34-08 | `backend/tests/edge/test_edge_writer.py::test_upgrade_human_only_and_handback_after_drain`, `web/e2e/edge.spec.ts` (ca "offline desk and handback") | T016, T022, T027, T029, T030 |
| AC-F34-09 | `backend/tests/edge/test_edge_forward.py::test_online_writes_forwarded_not_written_locally` | T017, T025, T026 |
| AC-F34-10 | `backend/tests/edge/test_edge_writer.py::test_server_blocks_commune_writes_while_node_writes`, `backend/tests/edge/test_edge_writer.py::test_server_inbound_forwarded_or_central` | T018, T022, T023, T024 |
| AC-F34-11 | `backend/tests/edge/test_sync_exactly_once.py::test_faults_no_loss_no_duplicate`, `backend/tests/edge/test_edge_signing.py::test_signature_replay_and_revoked` | T032, T036, T039, T043 |
| AC-F34-12 | `backend/tests/edge/test_sync_chain.py::test_tampered_entry_quarantines_batch` | T033, T039, T041, T042 |
| AC-F34-13 | `backend/tests/edge/test_sync_chain.py::test_merged_anchor_fields`, `backend/tests/edge/test_edge_cli.py::test_node_ledger_export_and_verify` | T034, T040, T109 |
| AC-F34-14 | `backend/tests/edge/test_sync_blobs.py::test_events_not_blocked_by_blobs` | T035, T047 |
| AC-F34-15 | `backend/tests/edge/test_sync_conflicts.py::test_two_states_keeps_incident_open` | T051, T057, T058, T060 |
| AC-F34-16 | `backend/tests/edge/test_sync_conflicts.py::test_suspected_duplicate_needs_human` | T052, T058, T059 |
| AC-F34-17 | `backend/tests/edge/test_sync_conflicts.py::test_resolution_real_ops_roles_and_ledger`, `backend/tests/edge/test_sync_conflicts.py::test_open_conflict_reminded_never_auto_closed`, `web/e2e/edge.spec.ts` (ca "conflict resolution") | T053, T061, T062, T063, T065, T066 |
| AC-F34-18 | `backend/tests/edge/test_merge_rules.py::test_merge_m01_scope_rejected`, `backend/tests/edge/test_merge_rules.py::test_merge_m15_team_unavailable`, `backend/tests/edge/test_sync_properties.py::test_sync_state_machine`, `backend/tests/edge/test_sync_replay.py::test_replay_disconnect_conflicts_exact` | T048, T049, T054, T055, T056, T057, T058, T064 |
| AC-F34-19 | `backend/tests/edge/test_edge_scope.py::test_foreign_commune_event_rejected_and_reference_set` | T068, T070, T071 |
| AC-F34-20 | `backend/tests/edge/test_edge_accounts.py::test_accounts_scoped_lock_propagates_offline_login` | T069, T072, T073 |
| AC-F34-21 | `backend/tests/edge/test_edge_enroll.py::test_enrollment_code_rules` | T075, T078, T079 |
| AC-F34-22 | `backend/tests/edge/test_edge_enroll.py::test_revoked_node_rejected_and_import_path` | T076, T080, T081 |
| AC-F34-23 | `backend/tests/edge/test_edge_install.py::test_install_stops_on_bad_hash_and_requires_encryption` | T077, T082, T083 |
| AC-F34-24 | `backend/tests/edge/test_local_modem_contract.py::test_local_modem_contract`, `backend/tests/edge/test_edge_modem_sync.py::test_reply_to_modem_sms_goes_via_modem` | T085, T088, T091 |
| AC-F34-25 | `backend/tests/edge/test_local_modem_contract.py::test_real_modem_requires_report_and_keeps_outbox` | T086, T091, T092, T094 |
| AC-F34-26 | `backend/tests/edge/test_edge_modem_sync.py::test_modem_sms_synced_once_and_deduplicated` | T087, T093 |
| AC-F34-27 | `backend/tests/edge/test_edge_health.py::test_node_health_fields`, `web/e2e/edge.spec.ts` (ca "fleet and health") | T095, T098, T101, T103 |
| AC-F34-28 | `backend/tests/edge/test_edge_fleet.py::test_fleet_view_flags_and_admin_only`, `web/e2e/edge.spec.ts` (ca "fleet and health") | T096, T099, T102, T103 |
| AC-F34-29 | `backend/tests/edge/test_edge_fleet.py::test_incompatible_protocol_rejected_events_kept` | T097, T100 |
| AC-F34-30 | `backend/tests/edge/test_edge_release_feed.py::test_release_download_resumable_and_scoped`, `backend/tests/edge/test_edge_release_apply.py::test_release_activates_only_on_signal_and_verified` | T115, T116, T118, T119, T122 |
| AC-F34-31 | `backend/tests/edge/test_edge_release_rollback.py::test_local_rollback_chi_huy_only_and_recorded` | T117, T119 |
| AC-F34-32 | `backend/tests/edge/test_edge_release_rollback.py::test_rolled_back_event_never_conflicts` | T117, T120, T121 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F34**: chế độ và bộ theo dõi kết nối của F19 trước T020, T028; đồng ý của chủ F19 (Q3) trước khi T020 dùng bộ theo dõi chung;
  tài khoản, băm mật khẩu và bảng quyền của F26 trước T026, T072, T073; nhật ký của F02 (dạng chuẩn hóa, `verify`) trước T009, T038;
  bảng tác nhân và `transition()` của F01 trước T040; đồng ý của chủ F01 (Q6) trước T037 (phần nhận `actor`, `at`, nơi ghi) và T062;
  `ScopeResolver`, `CommuneLinkSource` và tiếp quản của F33 trước T019, T070; bộ nối kênh và cổng tiếp nhận của F05 trước T089; mẫu tin
  và hộp thư đi của F16, POL-002 của F18 trước T091; cơ chế bật kênh của F30 trước T092; bảng phân loại thao tác hiện trường của F29 trước
  phần M14 của T058; điểm gộp tay của F09 trước cách `gop` của T061; gói ngoại tuyến của F27 trước T082; hệ thiết kế của F41 trước T029,
  T065, T101, T102; kho Postgres của F27 trước T104.
- **Phase 1–2**: T003 trước T012, T030, T112; T004 trước T036, T054, T090; T006 trước T008; T007 trước T009; T008, T009, T010, T011,
  T012, T013 trước mọi việc cài đặt; T001, T002 trước T084, T094, T113, T114.
- **User Story 1**: T019 trước T020; T021 trước T019 (độ lệch trả trong nhịp); T022 trước T023, T024, T027; T025 trước T026; T020, T027,
  T028 trước T029; T029 trước T030; T106 trước T030.
- **User Story 2**: T036 trước T039; T037, T038 trước T040; T039 trước T040; T040 trước T041, T042, T044; T043 sau T039; T044 trước T045;
  T046 trước T045; T047 sau T043.
- **User Story 3**: T056 trước T057; T057 trước T058; T058 trước T059; T059 trước T060, T061, T063; T061 trước T062 (phần còn lại); T064
  sau T059; T061 trước T065; T065 trước T066.
- **User Story 4**: T070 trước T071, T072; T073 trước T072 (phần quyền).
- **User Story 5**: T078 trước T079; T079 trước T080, T081, T083; T082 trước T083; T083 trước T084.
- **User Story 6**: T089 trước T090, T091; T091 trước T092; T093 sau T037; T090, T092 trước T094.
- **User Story 7**: T098 trước T101; T099 trước T102; T100 sau T043; T101, T102 trước T103.
- **User Story 8**: cần User Story 2 (nguồn cấp, T044) và User Story 5 (T082, T083). T118 trước T119; T119 trước T120; T120 trước T121; T122 sau T082. Hàm kiểm gói của F37-T101 trước T119.
- **Phase 10**: T104 trước T105; mọi story (kể cả User Story 8) trước T110, T111, T112; T110, T111 trước T113.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T004, T006–T011, T013, T019–T028, T036–T047, T056–T063, T070–T073, T078–T081, T089–T093, T098–T100,
       T104, T105, T107, T109; Vai D làm T029, T030, T065, T066, T101–T103; Vai E làm T003, T012, T014–T018, T031–T035,
       T048–T055, T064, T067–T069, T074–T077, T082, T083, T085–T088, T095–T097, T106, T110–T112; Vai A làm T005, T108.
Đợt 2: Vai C làm T114; Vai E làm T084, T094, T113; Vai A làm T001, T002.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng, User Story 2 và User Story 1 trước: không có đồng bộ đúng một lần thì không bật nút ở đâu, kể cả bản mô phỏng có người dùng
   thật.
2. User Story 3 ngay sau: không bật chế độ nút là nơi ghi khi T048–T053 chưa xanh, vì khi đó vi phạm có thể bị áp dụng âm thầm.
3. User Story 4 trước mọi lần đặt máy thật: T067, T068, T069 phải xanh trước khi một nút nhận dữ liệu thật.
4. User Story 5, 6, 7 sau: ghi danh và khôi phục, modem, màn máy trạm.
5. Modem thật chỉ bật khi T094 có báo cáo đạt; nút thật chỉ đặt khi T001 có xã đồng ý và quy chế giữ máy đã ký.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/034-commune-edge-node` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).
