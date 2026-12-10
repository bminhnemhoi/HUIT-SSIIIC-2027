# Kế hoạch triển khai (Implementation Plan): F34 — Nút biên cấp xã

**Nhánh**: `spec/F34-commune-edge-node` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/034-commune-edge-node/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 4.1 (A4, A7, A8), mục 4.4 (ba tầng, ba chế độ, quy tắc đồng bộ và xung đột), mục 7.3;
`docs/tong-the/02-kien-truc.md` mục 7, 8 và `docs/tong-the/04-ha-tang.md` mục 4 (PR #22); spec F01 (PR #17), F02 (PR #18), F18 (PR #19),
F19 (PR #10), F26 (PR #11), F05 (PR #23), F16 (PR #24), F06, F07, F09, F12, F13, F14, F27 (PR #20), F29 (PR #34), F30 (PR #35), F33 (PR
#37), F41 (PR #33)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F34 thêm gói `backend/src/cuunan/edge/` và cho cùng một phần mềm chạy ở hai vai (`CUUNAN_ROLE=server` hoặc `edge`). Không có kho, máy
trạng thái, bộ giải hay bàn trực thứ hai: nút chạy đúng phần mềm của máy chủ cho một xã. Có năm phần:

1. **Chế độ và nơi ghi**: nhịp của nút là nhịp dò của F19 và nhịp kết nối của F33 trong một yêu cầu; ba nhịp lỡ thì nút tự hạ OFFLINE
   và thành nơi ghi của xã; máy chủ chặn ghi của vai xã (423), định tuyến tin của xã xuống nút hoặc xử lý với nguồn "trung tâm"; khi
   ONLINE, bàn trực trên nút chuyển thao tác ghi lên máy chủ nhân danh cán bộ; trả nơi ghi có bắt tay sau khi đẩy hết, kéo hết.
2. **Đồng bộ đúng một lần**: mỗi thao tác miền trên nút là một `SyncEvent` ghi cùng giao dịch, có `seq` liền và chuỗi băm theo dạng
   chuẩn hóa của F02; lô ký Ed25519; máy chủ nhận lô nối tiếp, kiểm chuỗi, áp dụng qua tầng dịch vụ với tác nhân và thời điểm gốc trong
   một giao dịch, đối chiếu bản ghi áp dụng lại với bản ghi của nút, neo bằng một `EDGE:MERGED`; luồng xuống là nguồn cấp bền theo xã,
   nút dựng lại từ bản đã hợp nhất; tệp đính kèm đi riêng theo băm nội dung.
3. **Hợp nhất và hàng xung đột**: bảng phân loại đóng M1–M15 trên phiên bản thực thể; ba loại xung đột (`doi_trung_gio`,
   `hai_trang_thai`, `nghi_trung`) vào hàng cho người, sự vụ còn mở trong lúc chờ; xử lý bằng thao tác thật qua máy trạng thái và luật
   chính sách; không bao giờ tự chọn bên thắng.
4. **Phạm vi và danh tính**: nút là chủ thể có phạm vi một xã trong `ScopeResolver` của F33; mã ghi danh dùng một lần; khóa riêng của
   nút; thu hồi; nhập từ nút cũ có xác nhận của chỉ huy xã; gói cài là gói ngoại tuyến của F27 với tùy chọn `--edge`, ổ dữ liệu mã hóa.
5. **Modem và vận hành**: modem USB qua lệnh AT là bộ nối kênh của F05 có bản giả lập, bật bản thật qua cơ chế của F30; trang sức khỏe
   trên nút, màn máy trạm ở máy chủ; bộ giả lập đường truyền trong kiểm thử (`FlakyTransport`) và trong demo (`cuunan-linksim`).

F34 không gọi mô hình ngôn ngữ ngoài trích xuất sẵn có của F06, F07 chạy cục bộ; không thêm trạng thái sự vụ; xin chủ F01 thêm một chuyển
"thu hồi lệnh giao". Tổng: 122 việc, cả 122 ở GĐ2+, khoảng 240 giờ; đợt 1 (làm trên bản mô phỏng máy chủ và một nút qua bộ giả lập
đường truyền, trước khi có xã thí điểm) 116 việc khoảng 227 giờ, đợt 2 (khi có xã thí điểm, phần cứng và modem) 6 việc khoảng 13 giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`); bash cho trình cài

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, `sse-starlette`, httpx đã có (`backend/pyproject.toml:8-19`);
`cryptography` (Apache-2.0 OR BSD-3-Clause, F29 thêm; F34 thêm nếu làm trước) cho Ed25519; `pyserial` 3.5 (BSD-3-Clause, mới, nhóm tùy
chọn `edge`) cho modem; `hypothesis` 6.170.40 (MPL-2.0, mới, chỉ nhóm `dev`, chờ duyệt Q8) cho kiểm thử thuộc tính có trạng thái; dạng
chuẩn hóa và `DecisionLedger` của F02; `transition()` của F01; `Deduplicator` của F09; `ScopeResolver`, `CommuneLinkSource` của F33;
gói ngoại tuyến của F27; mô hình cục bộ qua Ollama theo cấu hình đã có. `web/` không thêm gói

**Lưu trữ (Storage)**: kho trong bộ nhớ ở GĐ0 và trong kiểm thử; khi F27 bật Postgres, mười một bảng ở máy chủ và bốn bảng ở nút (data-model.md
mục 4), bảng sự kiện và chuỗi của nút chỉ thêm bằng trình kích hoạt. Nút dùng cùng lược đồ nghiệp vụ với máy chủ cho dữ liệu của xã.
Khóa riêng của nút là tệp quyền 0600 trên ổ mã hóa

**Kiểm thử (Testing)**: pytest trong `backend/tests/edge/`: `test_edge_models.py`, `test_event_chain.py`, `test_edge_mode.py`,
`test_edge_offline_flow.py`, `test_edge_writer.py`, `test_edge_forward.py`, `test_edge_clock.py`, `test_sync_exactly_once.py`,
`test_sync_chain.py`, `test_sync_blobs.py`, `test_edge_signing.py`, `test_edge_recorder.py`, `test_edge_feed.py`, `test_edge_projection.py`,
`test_merge_rules.py`, `test_sync_conflicts.py`, `test_sync_properties.py`, `test_sync_replay.py`, `test_edge_scope.py`,
`test_edge_accounts.py`, `test_edge_enroll.py`, `test_edge_install.py`, `test_local_modem_contract.py`, `test_edge_modem_sync.py`,
`test_edge_health.py`, `test_edge_fleet.py`, `test_edge_schema_pg.py` (đánh dấu `postgres`), `test_linksim.py`, `test_edge_cli.py`,
`test_edge_autonomy.py`, `test_sync_load.py` (đều mới); Playwright `web/e2e/edge.spec.ts` (mới); hồi quy `test_state_machine.py`,
`test_ledger.py`, `test_api.py`, `test_schema_sql.py`, kiểm thử của F19, F26, F29, F33, `web/e2e/smoke.spec.ts`. Kiểm thử hai vai chạy máy
chủ và nút trong cùng tiến trình qua `FlakyTransport`, chặn mọi socket ra ngoài. Bộ kiểm thử hợp đồng với modem thật đánh dấu `real`,
không chạy trong CI thường. Không cần ca promptfoo mới: F34 không thêm lời nhắc hay đầu ra mô hình

**Nền tảng đích (Target Platform)**: máy chủ của hệ thống chung; nút là máy mini hoặc laptop RAM 32 GB [Giả định] chạy Linux có ổ mã hóa
toàn phần, bộ lưu điện, bộ định tuyến 4G, modem USB tùy chọn, đặt ở trụ sở xã; bàn trực mở trên trình duyệt trong mạng của xã

**Loại dự án (Project Type)**: ứng dụng web chạy hai vai: gói mới `backend/src/cuunan/edge/`, router mới `backend/src/cuunan/api/edge_sync.py`,
`backend/src/cuunan/api/edge_admin.py`, sửa nhỏ ở mã của F01, F19, F26, F33, F27, F12; trang `/suc-khoe`, `/may-tram` và thành phần trên
`web/`

**Mục tiêu hiệu năng (Performance Goals)**: hạ OFFLINE ≤ 3 chu kỳ nhịp 15 giây sau khi mất đường lên [Mục tiêu]; bản sao trên nút cập nhật
≤ 10 giây sau thao tác ONLINE [Mục tiêu]; hợp nhất 500 sự kiện ≤ 60 giây ở 1 Mb/giây [Mục tiêu]; khôi phục nút mới ≤ 30 phút [Mục tiêu]; tự
chủ ≥ 72 giờ không Internet [Mục tiêu]

**Ràng buộc (Constraints)**: máy chủ là nơi hợp nhất duy nhất, không tự chọn bên thắng (đề án mục 4.4, `04-ha-tang.md` mục 4); mọi sự kiện
áp dụng qua máy trạng thái với tác nhân gốc (AG5); một quyết định một bản ghi, ở chuỗi nơi quyết định ra, máy chủ chỉ neo (AG/I7); nút chỉ
giữ dữ liệu của xã mình, ổ mã hóa (AG6); OFFLINE không kết nối ra ngoài ngoài nhịp (AG7); tin ra qua modem chỉ theo mẫu và POL-002 (AG3);
sàn P1 giữ khi có xung đột (AG4); mọi bản mô phỏng ghi "mô phỏng", ngưỡng gắn [Mục tiêu] (AG8); không thêm hàng đợi tin nhắn riêng
(`04-ha-tang.md` mục 4)

**Quy mô/Phạm vi (Scale/Scope)**: một nút mỗi xã, khoảng 100 xã một tỉnh khi mở rộng; một đêm mất mạng 500 sự kiện mỗi xã, kiểm tới 5.000
[Mục tiêu]; bản mô phỏng là máy chủ và một nút của xã Hòa Thịnh, hai xã còn lại của S1 chỉ ở máy chủ

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/config.py:38` | `mode` là cấu hình lúc khởi động | F19 thêm bộ theo dõi ở GĐ1; F34 dùng bộ theo dõi đó làm nhịp (T020) |
| `backend/src/cuunan/config.py:47-48` | Địa chỉ và mô hình Ollama cục bộ | Nút dùng mô hình cục bộ khi OFFLINE (T028); đo trên phần cứng của nút (T114) |
| `backend/src/cuunan/store/memory.py:17-36` | Kho trong bộ nhớ, luồng sự kiện giữ 5.000 sự kiện gần nhất (dòng 34) | Mất khi khởi động lại, không làm nguồn cấp được; nguồn cấp bền theo xã (T044) |
| `backend/src/cuunan/ledger/ledger.py:22,37,61,96` | `GENESIS`, `DecisionLedger`, `append`, `verify` một chuỗi | Nút có chuỗi riêng cùng lớp (T038); máy chủ lưu chuỗi của nút và neo (T040) |
| `backend/src/cuunan/domain/models.py:319-332` | `DecisionLogEntry` | Không có mã nút; chuỗi của nút tách bảng, không đổi lược đồ |
| `backend/src/cuunan/domain/models.py:44` | Mã thực thể `prefix-<10 hex>` | Mã tạo trên nút thêm đoạn mã nút (T037) |
| `backend/src/cuunan/domain/models.py:287` | Mẫu mã phiếu `^[A-Z0-9]{6,10}$` | Mã của nút 8 ký tự có tiền tố `node_code`, vẫn khớp mẫu |
| `backend/src/cuunan/service/center.py:194` | Mã phiếu 6 ký tự ngẫu nhiên, chỉ kiểm trùng trong kho cục bộ | Không gian mã riêng cho nút (T037) |
| `backend/src/cuunan/service/center.py:131,152` | `CommandCenter(clock=...)` | Đồng hồ tiêm vào cho kiểm thử hai vai (T012) và kiểm 72 giờ (T110) |
| `backend/src/cuunan/service/center.py:203,422,646` | `ingest`, `review`, `decide_plan` | Bọc để ghi `SyncEvent` (T037); nhận `actor`, `at`, nơi ghi truyền vào khi hợp nhất (Q6, T040) |
| `backend/src/cuunan/domain/state_machine.py:74-97` | `transition(..., actor, ledger, reason, at)` | Đã nhận `at` và `ledger` truyền vào: máy chủ áp dụng chuyển của nút với thời điểm gốc và nơi ghi đối chiếu (T040, T041) |
| `backend/src/cuunan/fusion/dedup.py:127-140` | `Deduplicator.best_match` | Phát hiện `nghi_trung` khi hợp nhất, không gộp (T058) |
| `backend/src/cuunan/domain/enums.py:10` | Kênh `sms` | Tin modem mang kênh này; khóa bộ nối `sms_modem` (T089) |
| `backend/src/cuunan/api/main.py:90,295` | `/health`, `GET /api/events` (SSE) | Thêm sự kiện `edge.merged`, `edge.conflict`; gắn router theo vai (T011) |
| `backend/src/cuunan/api/deps.py:27-37` | Danh tính từ tiêu đề người gọi tự khai | F26 thay bằng phiên; F34 thêm chủ thể chuyển tiếp nhân danh cán bộ (T026) |
| `infra/docker-compose.yml:30,43,52` | Ba profile `web`, `ollama`, `pilot` | Thêm profile `edge` (T082) |
| `infra/db/schema.sql:89,98,124,163,261` | `app_user`, `team`, `incident`, `report`, `assignment` | Nút dùng cùng lược đồ; thêm bảng của F34 (T104) |
| `web/src/components/app-header.tsx:46-51` | Thanh trạng thái hiện chế độ từ `/health` | Dải nơi ghi và đồng bộ đặt cạnh nhãn chế độ (T029) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `cryptography` | ghim khi thêm (F29 T008) | Apache-2.0 OR BSD-3-Clause | `backend/` | Khóa và chữ ký Ed25519 của nút (research.md R-10); dùng chung với F29 |
| `pyserial` | 3.5 | BSD-3-Clause | `backend/`, nhóm tùy chọn `edge` | Lệnh AT tới modem USB (R-14); phần mềm cổng SMS phổ biến là GPL, bị cấm |
| `hypothesis` | 6.170.40 | MPL-2.0 | `backend/`, chỉ nhóm `dev` | Kiểm thử thuộc tính có trạng thái cho đồng bộ (R-16); `tools/check_licenses.py` xếp MPL vào "cần duyệt riêng", chờ Q8 |

`web/` không thêm gói. Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` ở T108; `tools/check_licenses.py` kiểm ở T004.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Nâng chế độ và trả nơi ghi chỉ do người (`backend/tests/edge/test_edge_writer.py::test_upgrade_human_only_and_handback_after_drain`, T016); xử lý xung đột chỉ do chỉ huy có quyền, bằng thao tác thật (`backend/tests/edge/test_sync_conflicts.py::test_resolution_real_ops_roles_and_ledger`, T053); mã ghi danh chỉ quản trị tạo (`backend/tests/edge/test_edge_enroll.py::test_enrollment_code_rules`, T075); nhập từ nút cũ cần chỉ huy xã xác nhận (`test_revoked_node_rejected_and_import_path`, T076) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới ở `backend/src/cuunan/edge/models.py`, `SyncEvent` có lược đồ theo `kind` và cấm trường lạ (`backend/tests/edge/test_edge_models.py::test_edge_contracts_validate`, T006); lô không nối tiếp hay sai chuỗi bị từ chối (`backend/tests/edge/test_sync_exactly_once.py::test_faults_no_loss_no_duplicate`, T032; `backend/tests/edge/test_sync_chain.py::test_tampered_entry_quarantines_batch`, T033) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Máy chủ áp dụng chuyển của nút bằng `transition()` với tác nhân gốc (`backend/tests/edge/test_merge_rules.py::test_merge_m07_transition_from_matches_applies`, T048); áp dụng lại được đối chiếu với bản ghi của nút (T033, T041); bất biến P6 của kiểm thử thuộc tính (`backend/tests/edge/test_sync_properties.py::test_sync_state_machine`, T054); F34 không thêm trạng thái, chuyển "thu hồi lệnh giao" do chủ F01 thêm vào bảng (T062) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Hợp nhất là hàm tất định theo bảng M1–M15 (contracts/merge-rules.md; T048, T049); giao đội trên nút dùng cùng bộ giải và cổng duyệt của F14 (`backend/tests/edge/test_edge_offline_flow.py::test_offline_desk_full_flow_no_outbound`, T015); xung đột do người xử lý; mô hình chỉ trích xuất (F06, F07) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Tin ra qua modem chỉ theo mẫu và POL-002 (`backend/tests/edge/test_edge_modem_sync.py::test_reply_to_modem_sms_goes_via_modem`, T088); thao tác xử lý xung đột qua luật chính sách như thao tác thường (T053); lô đúng một lần theo `(node_id, seq)` (T032); tin modem có `update_id` băm (`backend/tests/edge/test_local_modem_contract.py::test_local_modem_contract`, T085) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Quyết định trên nút có một bản ghi ở chuỗi của nút; máy chủ neo bằng một `EDGE:MERGED` mỗi lô, không ghi lần hai (`backend/tests/edge/test_sync_chain.py::test_merged_anchor_fields`, T034); chuỗi hỏng cách ly cả lô (T033); mười một loại bản ghi `EDGE:*` (data-model.md mục 7, T107) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Nút chạy đủ bàn trực khi OFFLINE, chỉ có nhịp ra ngoài (T015); modem giả lập và bộ giả lập đường truyền ghi "mô phỏng", không mở mạng (`backend/tests/edge/test_local_modem_contract.py::test_sim_modem_no_network_and_labelled`, T085; `backend/tests/edge/test_linksim.py::test_linksim_toggle_and_faults`, T106); dải chế độ và nơi ghi trên bàn trực (`web/e2e/edge.spec.ts` ca "offline desk and handback", T030); mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Nút chỉ nhận dữ liệu của xã mình (`backend/tests/edge/test_edge_scope.py::test_node_receives_only_own_commune`, T067); ổ dữ liệu của nút phải mã hóa (`backend/tests/edge/test_edge_install.py::test_install_stops_on_bad_hash_and_requires_encryption`, T077); payload `EDGE:*` không có dữ liệu cá nhân của người dân (data-model.md mục 7); báo cáo modem không có số điện thoại (T094); F34 không gọi API nước ngoài |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Ba gói ở bảng trên, không gói nào thuộc nhóm bị cấm; `hypothesis` (MPL-2.0) thuộc nhóm "cần duyệt riêng", chỉ ở `dev`, chờ Q8; `tools/check_licenses.py` trong CI (T004) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có nút biên, đồng bộ hay hàng xung đột; bản mô phỏng và lịch lỗi do đội viết (T003); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T108) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/034-commune-edge-node/tasks.md` phủ 29/29 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Thông báo chặn ghi, dải trạng thái, hàng xung đột và trang sức khỏe tiếng Việt có dấu (`backend/tests/edge/test_edge_writer.py::test_server_blocks_commune_writes_while_node_writes`, T018); tin SMS không dấu, viết tắt qua modem đi qua trích xuất và gộp trùng như mọi tin (`backend/tests/edge/test_edge_modem_sync.py::test_modem_sms_synced_once_and_deduplicated`, T087); phát lại kịch bản S1 với một lần mất kết nối (`backend/tests/edge/test_sync_replay.py::test_replay_disconnect_conflicts_exact`, T055) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: chỉ có một nơi hợp nhất và nó là hàm tất định
của một bảng đóng, nên "vi phạm" có định nghĩa kiểm được và kiểm thử thuộc tính so được hai chiều (mọi vi phạm có mục, không thay đổi hợp
lệ nào vào hàng; T054); máy chủ không ghi lại quyết định của nút mà áp dụng lại để đối chiếu rồi neo chuỗi của nút, nên vừa đúng "một quyết
định một bản ghi" vừa bắt được nút chạy sai bộ luật (T034, T041); nơi ghi của xã đổi theo chế độ do F19 quyết, có bắt tay khi trả về, nên
cán bộ xã không bao giờ phải chọn "ghi ở đâu" (T022, T027).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/034-commune-edge-node/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-18, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, thay đổi ở hợp đồng khác, bảng Postgres, vòng đời, nhật ký, cấu hình
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE hai tiến trình và bảng kết quả đo
├── contracts/
│   ├── sync-api.md        # chữ ký, điểm đồng bộ, thứ tự xử lý lô, phía nút, chuyển tiếp khi ONLINE, bộ giả lập đường truyền
│   ├── merge-rules.md     # bảng phân loại M1–M15, mở mục, đối chiếu nhật ký, xử lý, bộ kiểm thử, bất biến thuộc tính
│   ├── edge-admin-api.md  # ghi danh, thu hồi, nhập, màn máy trạm, hàng xung đột, trang sức khỏe, dòng lệnh
│   └── local-modem.md     # bộ nối modem, lệnh AT, tin ra, bộ kiểm thử hợp đồng, báo cáo
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/edge/models.py         # (mới) hợp đồng của data-model.md mục 2
backend/src/cuunan/edge/eventlog.py       # (mới) nhật ký sự kiện của nút, chuỗi băm
backend/src/cuunan/edge/recorder.py       # (mới) bọc tầng dịch vụ để ghi SyncEvent
backend/src/cuunan/edge/node_ledger.py    # (mới) chuỗi nhật ký riêng của nút
backend/src/cuunan/edge/signing.py        # (mới) khóa và chữ ký Ed25519, chống phát lại
backend/src/cuunan/edge/heartbeat.py      # (mới) nhịp của nút = nhịp dò F19
backend/src/cuunan/edge/clock.py          # (mới) độ lệch đồng hồ
backend/src/cuunan/edge/writer.py         # (mới) nơi ghi của xã
backend/src/cuunan/edge/inbound.py        # (mới) định tuyến tin tới máy chủ cho xã đang ghi tại nút
backend/src/cuunan/edge/forward.py        # (mới) chuyển tiếp thao tác ghi khi ONLINE
backend/src/cuunan/edge/handback.py       # (mới) trả nơi ghi
backend/src/cuunan/edge/offline_guard.py  # (mới) chặn kết nối ra ngoài khi OFFLINE
backend/src/cuunan/edge/client.py         # (mới) tác vụ gửi lô, kiểm phiên bản giao thức
backend/src/cuunan/edge/merge.py          # (mới) áp dụng lô, bảng phân loại
backend/src/cuunan/edge/mirror.py         # (mới) MirrorLedger, đối chiếu
backend/src/cuunan/edge/quarantine.py     # (mới) cách ly lô
backend/src/cuunan/edge/revs.py           # (mới) phiên bản thực thể
backend/src/cuunan/edge/conflicts.py      # (mới) mở mục, sự vụ còn mở, nhắc
backend/src/cuunan/edge/resolve.py        # (mới) xử lý mục xung đột
backend/src/cuunan/edge/feed.py, snapshot.py, projection.py, blobs.py   # (mới) luồng xuống, dựng lại, tệp đính kèm
backend/src/cuunan/edge/scope.py, reference.py, accounts.py             # (mới) phạm vi, dữ liệu tham chiếu, tài khoản
backend/src/cuunan/edge/enroll.py, importer.py                          # (mới) ghi danh, nhập từ nút cũ
backend/src/cuunan/edge/modem.py, modem_outbox.py                       # (mới) modem giả lập và thật, hàng tin ra
backend/src/cuunan/edge/health.py         # (mới) sức khỏe của nút
backend/src/cuunan/edge/linksim.py        # (mới) bộ giả lập đường truyền cho demo
backend/src/cuunan/edge/cli.py            # (mới) cuunan-edge
backend/src/cuunan/api/edge_sync.py       # (mới) điểm đồng bộ
backend/src/cuunan/api/edge_admin.py      # (mới) điểm quản trị, hàng xung đột
backend/src/cuunan/api/edge_guard.py      # (mới) chặn ghi khi nút là nơi ghi
backend/src/cuunan/auth/edge_principal.py # (mới) chủ thể chuyển tiếp nhân danh cán bộ (F26)
backend/src/cuunan/store/edge_store.py    # (mới) kho trong bộ nhớ cho thực thể của F34
backend/src/cuunan/replay/edge_scenario.py  # (mới) phát lại hai vai có mất kết nối
backend/src/cuunan/api/main.py            # gắn router theo vai, sự kiện SSE mới
backend/src/cuunan/domain/state_machine.py  # chuyển thu hồi lệnh giao (F01)
backend/src/cuunan/auth/permissions.py    # dòng quyền mới (F26)
backend/src/cuunan/config.py              # biến CUUNAN_ROLE, CUUNAN_EDGE_*
backend/pyproject.toml                    # cryptography, pyserial (edge), hypothesis (dev), điểm vào cuunan-edge, cuunan-linksim
backend/tests/edge/                       # (mới) kiểm thử của F34, conftest hai vai, flaky.py
infra/db/schema.sql                       # bảng của F34
infra/docker-compose.yml                  # profile edge
infra/offline/build-bundle.sh             # tùy chọn --edge (F27)
infra/edge/install.sh, edge.env.example, modem-contract.json   # (mới)
data/edge_sim/                            # (mới) bản mô phỏng
web/src/components/edge/edge-status-band.tsx, conflict-queue.tsx   # (mới)
web/src/app/suc-khoe/page.tsx, web/src/app/may-tram/page.tsx       # (mới)
web/e2e/edge.spec.ts                      # (mới)
```

**Quyết định cấu trúc**: một gói `edge/` cho cả hai vai vì nút và máy chủ dùng chung hợp đồng sự kiện, chuỗi băm và luật phân loại; vai chỉ
quyết định router nào được gắn và tác vụ nền nào chạy. Không có đường áp dụng thứ hai: hợp nhất gọi tầng dịch vụ và `transition()` như API.
Mỗi chỗ sửa vào mã của F01, F19, F26, F33, F27, F12 là một việc riêng có DoD "kiểm thử của tính năng đó vẫn xanh" (data-model.md mục 3);
chuyển thu hồi chờ chủ F01, dòng quyền và chủ thể chuyển tiếp chờ chủ F26, dò khi OFFLINE chờ chủ F19. Đường dẫn khớp danh mục
(`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Nhật ký sự kiện theo nút, máy chủ là nơi hợp nhất duy nhất; loại tự hợp nhất, sao chép logic, kho đồng bộ sẵn, hàng đợi có nút lá.
- R-02 Đơn vị đồng bộ là thao tác miền, áp dụng lại qua máy trạng thái.
- R-03 Đúng một lần, đúng thứ tự: `seq` liền, vạch đã áp dụng, áp dụng và nâng vạch trong một giao dịch; không gian mã của nút.
- R-04 Chuỗi sự kiện và chuỗi nhật ký của nút; đối chiếu khi áp dụng lại; neo `EDGE:MERGED`.
- R-05 Bảng phân loại trên phiên bản thực thể; giữ kèm sự kiện sau xung đột.
- R-06 Nơi ghi của xã theo chế độ; trả nơi ghi có bắt tay; loại hợp đồng thuê có hạn.
- R-07 Một yêu cầu cho nhịp dò F19, nhịp kết nối F33 và đo đồng hồ; dò khi OFFLINE do bộ theo dõi hạ.
- R-08 Nguồn cấp bền theo xã, ảnh chụp, dựng lại trên nút.
- R-09 Tin tới máy chủ cho xã đang ghi tại nút.
- R-10 Danh tính nút: mã ghi danh, Ed25519, ký yêu cầu, thu hồi, nhập từ nút cũ.
- R-11 Phạm vi dữ liệu xuống nút, danh sách tham chiếu cố định, tài khoản của xã.
- R-12 Sự kiện nhỏ trước, tệp đính kèm theo băm nội dung.
- R-13 Độ lệch đồng hồ đo ở mỗi nhịp.
- R-14 Modem USB qua lệnh AT, bản giả lập, bật có điều kiện.
- R-15 Gói cài là gói ngoại tuyến của F27; mã hóa ổ; khôi phục từ máy chủ.
- R-16 Bộ giả lập đường truyền; kiểm thử thuộc tính có trạng thái.
- R-17 Hiệu năng và tự chủ 72 giờ bằng đồng hồ tiêm vào.
- R-18 Giấy phép: ba gói, một gói cần duyệt riêng.
- Chín câu hỏi chờ trả lời (xã thí điểm, phần cứng, dò khi OFFLINE của F19, danh mục và xuất chuỗi của F02, quyền và chủ thể nút của F26,
  hàm dịch vụ và chuyển thu hồi của F01, modem, duyệt Hypothesis, quy chế giữ máy), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F34 dùng; mười một hợp đồng mới có validator (gồm danh sách loại sự kiện đóng và bảng cách xử lý
  xung đột); mười một thay đổi ở hợp đồng của tính năng khác (bộ theo dõi kết nối, bảng chuyển, tầng dịch vụ, danh mục bản ghi, bảng quyền,
  điểm ghi của API, nhịp của xã, gói ngoại tuyến, bàn trực xã, ứng dụng hiện trường, mã phiếu); bảng Postgres của máy chủ và của nút; vòng
  đời mục xung đột, nút và nơi ghi; mười một bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục); cấu hình và tệp dữ liệu.
- **contracts/**: `sync-api.md` (chữ ký, điểm đồng bộ, thứ tự xử lý lô, phía nút, chuyển tiếp khi ONLINE, bộ giả lập đường truyền),
  `merge-rules.md` (bảng M1–M15, mở mục, đối chiếu nhật ký, xử lý, tên kiểm thử, bất biến P1–P8), `edge-admin-api.md` (điểm quản trị và
  hàng xung đột, điểm trên nút, giao diện, dòng lệnh), `local-modem.md` (hai bản cài đặt, lệnh AT, tin ra, bộ kiểm thử hợp đồng, báo cáo).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F34 ở OFFLINE, thử tay hai tiến trình qua `cuunan-linksim` (mất đường
  lên, làm việc trên nút, nối lại và trả nơi ghi, xung đột giao đội trong lúc tiếp quản, chuỗi hỏng, nút bị thu hồi, tin modem giả lập), và
  bảng kết quả đo.
