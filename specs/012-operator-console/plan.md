# Kế hoạch triển khai (Implementation Plan): F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/012-operator-console/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, IV, VII, VIII, XI, XII); ADR-0006 (chạy ngoại tuyến, nhãn nguồn); `docs/kien-truc/README.md` mục 2 và 5; spec F13, F14 trên cùng nhánh và PR #7 (F03), #9 (F17), #10 (F19), #11 (F26) để không làm trùng

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

<!--
  Plan của F12 theo mẫu dự án. Plan được dùng tên công nghệ và đường dẫn mã thật.
  Tự kiểm: python tools/check_specs.py --strict specs/012-operator-console
-->

## Tóm tắt (Summary)

Khung bàn trực đã chạy ở commit f79e2cc:

- ba vùng ở `desk-view.tsx`;
- luồng SSE `/api/events` quét kho mỗi 0,5 giây, giao diện nhận ở `events.tsx`;
- khóa xếp `sort_key` ở máy chủ;
- bản đồ MapLibre có lớp vùng ngập, vòng vị trí, đội, sự vụ và nền lưới khi thiếu tệp PMTiles;
- nhãn nguồn `live`/`cached`/`rules` và nhãn chế độ;
- kiểm thử khói Playwright chặn mạng ngoài.

Việc GĐ0 (trước 16:00 11/12) là bịt các chỗ hở giám khảo nhìn thấy ngay:

- tải tệp PMTiles khung Đông Đắk Lắk;
- khung cả nước cho `maxBounds`, nền chi tiết chỉ trong vùng chi tiết, tắt lớp ranh giới của nền Protomaps;
- gom cụm sự vụ bằng `cluster` của nguồn GeoJSON;
- vòng cỡ cấp xã cho tọa độ tâm xã;
- sửa luồng không nối lại sau khi máy chủ khởi động lại (`events_since` trả từ đầu khi `since` vượt số cuối; giao diện
  làm mới mọi truy vấn khi mở lại luồng);
- gỡ nhãn "P1 quá hạn" khi sự vụ đã có đội;
- trả văn bản tin đã che số, `evidence_ids`, `ruleset_version`, `model_version` ở chi tiết sự vụ;
- thêm bộ đếm "tin vào · sự vụ";
- viết kiểm thử pytest và Playwright cho bốn tiêu chí của danh mục.

GĐ1 thêm khung máy chủ giả lập cho Playwright (chạy được trong CI), mã phiên máy chủ trên luồng SSE, cỡ vòng do máy chủ
tính, lọc nhiều xã, hàng rà soát hộ và ô độ phủ (chờ quyết), thẻ chuyển giao, và khả năng tiếp cận.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript 5.9 với Next.js 16 và React 19 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI + sse-starlette (`EventSourceResponse`), Pydantic v2 ở `backend/`; MapLibre GL 6 (nguồn GeoJSON có `cluster`), pmtiles 4, @protomaps/basemaps 5, TanStack Query 5 ở `web/`; Playwright 1.65 cho kiểm thử trình duyệt; không thêm phụ thuộc mới

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/memory.py` (sự kiện trong `deque(maxlen=5000)`, số thứ tự `_seq` bắt đầu lại từ 0 mỗi lần khởi động); tệp nền `web/public/tiles/vn-dak-lak.pmtiles` cùng phông chữ và biểu tượng phục vụ tĩnh, không commit; sổ hộ tổng hợp GĐ1 trong `data/scenarios/S1-dong-dak-lak-2025-11/`

**Kiểm thử (Testing)**: pytest `backend/tests/test_operator_console.py` (mới, GĐ0), `backend/tests/test_household_review.py` (mới, GĐ1) và `backend/tests/test_dispatch_handover.py` (của F14); Playwright `web/e2e/operator-console.spec.ts` và `web/e2e/offline-map.spec.ts` (mới, GĐ0, cần máy chủ thật), `web/e2e/operator-console-mock.spec.ts`, `web/e2e/household-review.spec.ts` và `web/e2e/fixtures/console.ts` (mới, GĐ1, máy chủ giả lập)

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows, Chrome hoặc Edge, màn hình từ 1366 px); CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: cập nhật hiện trên bàn trực ≤ 2 giây sau khi máy chủ ghi thay đổi `[Mục tiêu]`; nối lại sau khi máy chủ khởi động lại ≤ 10 giây `[Mục tiêu]`; bản đồ giữ thao tác mượt với 200 sự vụ khi gom cụm `[Mục tiêu]`; GĐ1: INP ≤ 200 ms với 2.000 sự vụ mở và nhịp sự kiện phát lại 60x `[Mục tiêu]`

**Ràng buộc (Constraints)**: không yêu cầu nào ra Internet từ bàn trực (AG7, AG6); không gọi LLM; không trả số điện thoại thô ở danh sách, chi tiết hay SSE; văn bản tin chỉ trả ở chi tiết sự vụ; không gọi dịch vụ bản đồ ngoài từ trình duyệt (gợi ý địa chỉ đang làm — nhánh feat/goong-geo, qua máy chủ, chỉ ONLINE); tệp nền không vào git (`web/.gitignore` dòng 32)

**Quy mô/Phạm vi (Scale/Scope)**: 20 kịch bản chấp nhận (16 GĐ0, 4 GĐ1); kịch bản S1 có 77 tin, 49 sự vụ có tọa độ trên 15 điểm; 1 địa bàn ở GĐ0, nhiều xã ở GĐ1

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/api/main.py` | `/health` (90-108), `/api/meta` (111-126), `/api/incidents` (152-163), chi tiết (166-171), SSE `/api/events` (295-309), CORS chỉ `localhost:3000` (56-61) | `/health` chưa có số tin; SSE lọc theo `since` cũ nên đứng sau khi máy chủ khởi động lại |
| `backend/src/cuunan/store/memory.py` | `_events` (34), `_seq` (35), `emit` (38-43), `events_since` (45-47), `last_seq` (49-51) | `events_since` giữ khóa kho; khóa kho bị giữ suốt lời gọi LLM ở `ingest` (lỗi ghi ở F03) |
| `backend/src/cuunan/service/views.py` | `incident_view` (10-69): vị trí (25-34), `result_sources` (42), chi tiết (47-68) | Chi tiết thiếu văn bản tin, `evidence_ids`, `ruleset_version`; vị trí chưa có cỡ vòng |
| `backend/src/cuunan/service/center.py` | `queue()` (783-784), `tick` phát `ALERT:P1_QUA_HAN` (757-781) | Không đổi ở F12 |
| `backend/src/cuunan/triage/scoring.py` | `sort_key` (274-279): P1 0, `CHO_NGUOI_DUYET` 1, P2 2, P3 3, chưa xếp 4; rồi `-urgency` | Đúng; chưa có kiểm thử |
| `backend/src/cuunan/geo/locate.py` | `so_nha`, `thon_to` giữ tọa độ tâm xã (61-72) | Lý do vòng bất định phải theo nguồn tọa độ |
| `backend/src/cuunan/fusion/evidence.py` | Bằng chứng vùng ngập ghi `lớp ngập {source}` (45) | Ghi "synthetic" bằng tiếng Anh (F10 giữ tệp này) |
| `web/src/lib/events.tsx` | `lastSeq` (41), URL SSE (75), `incident.upserted` (80-95), cảnh báo quá hạn (112-128), nối lại (129-136) | Danh sách quá hạn chỉ thêm; `lastSeq` chỉ tăng; mở lại luồng không làm mới truy vấn |
| `web/src/components/console/queue.tsx` | Lọc chữ bỏ dấu (40-57), đếm quá hạn (105-110), tiêu đề "{rows}/{all} sự vụ" (124-126), chip (244-249) | Đếm quá hạn cả sự vụ đã có đội; chưa có bộ đếm tin vào |
| `web/src/components/console/incident-detail.tsx` | Địa chỉ mới và tên cũ (98-102), nhãn nguồn (104), lý do (129-150), bằng chứng (197-219), tin đã gộp (221-261), bảng tiêu chí và `ruleset_version` lấy từ meta (280-329) | Không có văn bản tin; không đánh dấu bằng chứng được trích; phiên bản bộ luật không theo quyết định |
| `web/src/components/map/incident-map.tsx` | Nền Protomaps khi có tệp (96-111), tùy chọn bản đồ (114-125), nền lưới (144-155), lớp ngập (159-172), vòng (173-185), đội (186-196), sự vụ (213-226), ô thông tin (240-284), chú giải (431-471) | Không có `maxBounds`; không gom cụm; lớp ranh giới của nền đang bật |
| `web/src/components/map/geo.ts` | `IMPRECISE` (38), `incidentFeatures` (40-80) | Không vẽ vòng cho `so_nha`; không xét tọa độ ngoài khung |
| `web/src/lib/vocab.ts` | `RESOLUTION_RADIUS_KM` (98-104) | `so_nha` 0,2 km, `thon_to` 1 km dù tọa độ là tâm xã |
| `web/src/lib/config.ts` | `TILES_URL`, `DEFAULT_BOUNDS` (1-14) | Dùng làm khung địa bàn GĐ0 |
| `web/scripts/fetch-tiles.mjs` | Cắt nền theo khung `108.6,12.6,109.5,13.8`, mức 15 (32) | Cần Internet và công cụ `pmtiles` |
| `web/e2e/smoke.spec.ts` | Ba vùng, nhãn chế độ, chặn mạng ngoài (25-61) | Tự bỏ qua khi máy chủ tắt; không kiểm từng lớp; không chạy trong CI |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm gói mới. Gom cụm dùng sẵn của MapLibre GL; khung giả lập dùng sẵn của Playwright | — |
| Dữ liệu nền (không phải gói): bản cắt OpenStreetMap qua bản dựng Protomaps | bản tải ngày 10/12/2026 | ODbL-1.0 | Nền bản đồ ngoại tuyến; dòng ghi nguồn "© OpenStreetMap contributors · Protomaps" đã có ở `web/src/components/map/incident-map.tsx` | Không cần (không do AI tạo); ghi nguồn dữ liệu ở `web/public/tiles/README.md` (T001) |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F12 ở GĐ0 chỉ đọc. Các nút ghi trên bàn trực là lệnh của F13, F14 (`web/src/components/console/incident-actions.tsx`, `backend/tests/test_api.py::test_actions_need_identity_and_role`). GĐ1: ghi nhận chuyển giao chỉ nhận tác nhân là người và không gửi gì ra ngoài (`backend/tests/test_dispatch_handover.py::test_a_machine_cannot_record_a_handover`, `::test_pressing_handed_over_twice_for_the_same_target_logs_once`, T049); "Đề nghị cử người kiểm tra" chỉ tạo đề nghị chờ `chi_huy` qua POL-004 (T047) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | F12 đọc hợp đồng đã có (`backend/src/cuunan/domain/models.py`: `Incident`, `TriageDecision` có `evidence_ids` khác rỗng). Trường mới ở điểm đọc (`text`, `evidence_ids`, `uncertainty_m`, `messages`) có kiểu trong lược đồ OpenAPI và sinh lại kiểu ở web bằng `pnpm gen:api`. Hợp đồng GĐ1 `HouseholdStatus` và thẻ `HandoverCard` của F14 kế thừa `Strict` (data-model.md), kiểm ở `backend/tests/test_household_review.py`, `backend/tests/test_dispatch_handover.py` |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F12 không đổi trạng thái sự vụ nào, kể cả ở GĐ1: ghi nhận chuyển giao và hàng rà soát hộ chỉ ghi nhật ký hoặc tạo đề nghị; mọi đổi trạng thái bấm từ bàn trực là lệnh của F13, F14, F15 |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Thứ tự hàng đợi chỉ do `sort_key` (`backend/src/cuunan/triage/scoring.py:274-279`), không dùng độ tin cậy; F12 không gọi LLM; khóa bằng `backend/tests/test_operator_console.py::test_queue_order_priority_then_urgency` và `test_low_credibility_p1_stays_above_p2` (T011) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | GĐ0 không có tác dụng phụ. GĐ1: ghi nhận chuyển giao có khóa idempotency (sự vụ, nơi nhận), bấm hai lần vẫn một bản ghi (`backend/tests/test_dispatch_handover.py::test_a_machine_cannot_record_a_handover`, `::test_pressing_handed_over_twice_for_the_same_target_logs_once`, T049); cử người kiểm tra hộ đi qua POL-004 của F14 (T047) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | F12 đọc nhật ký; bản ghi `HANDOVER` (của F14, GĐ1) là một bản ghi cho mỗi lần ghi nhận (T049); luật một bản ghi mỗi chuyển trạng thái giữ ở `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Mã hiện tại chưa có tệp nền nên bản đồ chỉ là lưới (`web/src/components/map/incident-map.tsx:144-155`). T001 tải nền; T028 kiểm đủ bốn lớp khi chặn mạng ngoài (`web/e2e/offline-map.spec.ts`); T054 diễn tập rút mạng. Nhãn nguồn và nhãn chế độ đã có (`web/e2e/smoke.spec.ts`). Mọi ngưỡng ở spec và plan gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Bàn trực không gọi ra ngoài (chặn ở `web/e2e/smoke.spec.ts`). Văn bản tin trả ở chi tiết là bản đã che số (`backend/src/cuunan/nlp/normalize.py:131-139`); `backend/tests/test_api.py::test_post_message_and_ticket` và `backend/tests/test_operator_console.py::test_detail_has_masked_original_text` (T024) khóa lại. Giới hạn đã biết: họ tên và số máy bàn trong văn bản chưa được che (F06 GĐ1, F18); S1 không có số máy bàn |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm gói (bảng trên); dữ liệu nền ODbL có dòng ghi nguồn; `tools/check_licenses.py`, `backend/tests/test_check_licenses.py` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Tên vùng, nhãn và chú thích do đội đặt bằng tiếng Việt; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T053, T060) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | VI PHẠM | Ma trận AC → kiểm thử ở `specs/012-operator-console/tasks.md`. Một việc GĐ0 sửa mã khi chưa có kiểm thử tự động viết trước: T019 (giao diện nối lại sau khi máy chủ khởi động lại), chỉ kiểm tay theo quickstart.md bước 5; kiểm thử tự động `web/e2e/operator-console-mock.spec.ts` (T016) ở GĐ1. Ngoại lệ chờ Vai A duyệt, điều kiện đề xuất ở Theo dõi độ phức tạp |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Nhãn, chú giải, thông báo trong `web/src/components/console/` và `web/src/components/map/` là tiếng Việt có dấu; ô tìm bỏ dấu (`web/src/components/console/queue.tsx:40-57`). AC-F12-06 dùng tin không dấu viết tắt, AC-F12-09 dùng tin không dấu có tên đơn vị hành chính cũ, AC-F12-17 dùng tên cũ không dấu |

**Kiểm lại sau Phase 1**: 10/12/2026, giữ nguyên kết luận. Thiết kế Phase 1 không thêm gói, không thêm chuyển trạng
thái, không đưa LLM vào bàn trực. Trường mới ở điểm đọc không chứa số điện thoại thô. Hai hợp đồng GĐ1 đều đóng (cấm
trường lạ) và có validator. CC-11 vẫn VI PHẠM cho một việc GĐ0, chờ Vai A duyệt; điều kiện đề xuất ghi dưới
bảng Theo dõi độ phức tạp.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/012-operator-console/
├── spec.md                       # đặc tả, 20 kịch bản chấp nhận
├── plan.md                       # tệp này
├── research.md                   # Phase 0: 12 quyết định
├── data-model.md                 # Phase 1: dòng hàng đợi, chi tiết, sự kiện, tình trạng; hợp đồng GĐ1
├── quickstart.md                 # Phase 1: kiểm chứng đầu–cuối OFFLINE, diễn tập rút mạng
├── contracts/
│   └── operator-console-api.md   # điểm đọc GĐ0 (đã có và trường mới), luồng sự kiện, điểm đọc GĐ1
├── checklists/
│   └── requirements.md           # tự kiểm chất lượng spec
└── tasks.md                      # danh sách việc
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/store/memory.py                 # events_since trả từ đầu khi since vượt số cuối (GĐ0); mã phiên (GĐ1)
backend/src/cuunan/api/main.py                     # /health thêm messages (GĐ0); sự kiện chào phiên, danh mục xã, hàng rà soát, chuyển giao (GĐ1)
backend/src/cuunan/service/views.py                # chi tiết trả text, evidence_ids, ruleset_version, model_version (GĐ0); uncertainty_m (GĐ1)
backend/src/cuunan/fusion/evidence.py              # nguồn bằng chứng lớp tổng hợp ghi tiếng Việt (GĐ1, báo F10)
backend/src/cuunan/service/households.py           # hàng rà soát hộ, độ phủ (mới, GĐ1, chờ quyết)
backend/src/cuunan/dispatch/handover.py            # bảng luật nơi nhận, thẻ chuyển giao (của F14, F12 dùng lại)
backend/src/cuunan/domain/models.py                # HouseholdStatus (GĐ1)
backend/tests/test_operator_console.py             # kiểm thử F12 (mới, GĐ0)
backend/tests/test_household_review.py             # (mới, GĐ1)
backend/tests/test_dispatch_handover.py            # (của F14, có ca của AC-F12-20)
web/src/lib/events.tsx                             # nối lại làm mới truy vấn; gỡ nhãn quá hạn (GĐ0); mã phiên, sắp lại ngay (GĐ1)
web/src/lib/config.ts                              # khung địa bàn và lề khóa (GĐ0)
web/src/lib/vocab.ts                               # vòng cỡ cấp xã cho tọa độ tâm xã (GĐ0)
web/src/components/map/incident-map.tsx            # maxBounds cả nước, nền chi tiết trong vùng chi tiết, tắt lớp ranh giới, gom cụm, móc kiểm thử (GĐ0)
web/src/components/map/geo.ts                      # vòng theo nguồn tọa độ (GĐ0); bỏ tọa độ ngoài khung (GĐ1)
web/src/components/console/queue.tsx               # bộ đếm, đếm quá hạn đúng (GĐ0)
web/src/components/console/incident-detail.tsx     # tin gốc, dấu trích, phiên bản của quyết định (GĐ0)
web/src/components/console/commune-filter.tsx      # (mới, GĐ1)
web/src/components/console/household-review.tsx    # (mới, GĐ1)
web/src/components/console/handoff-card.tsx        # (mới, GĐ1)
web/src/components/console/shortcut-help.tsx       # bảng phím tắt "?" (mới, GĐ1)
web/e2e/operator-console.spec.ts                   # (mới, GĐ0, máy chủ thật)
web/e2e/offline-map.spec.ts                        # (mới, GĐ0, máy chủ thật, cần tệp nền)
web/e2e/fixtures/console.ts                        # máy chủ giả lập (mới, GĐ1)
web/e2e/operator-console-mock.spec.ts              # (mới, GĐ1)
web/e2e/household-review.spec.ts                   # (mới, GĐ1)
web/e2e/accessibility.spec.ts                      # quét khả năng tiếp cận tự động (mới, GĐ1)
web/e2e/console-load.spec.ts                       # chịu tải 2.000 sự vụ (mới, GĐ1)
web/public/tiles/README.md                         # ghi nguồn, ngày tải, kích thước tệp nền (GĐ0)
```

**Quyết định cấu trúc**: F12 không thêm mô-đun máy chủ ở GĐ0; mọi trường mới đi qua `views.py` để danh sách, chi tiết
và SSE dùng chung một chỗ lọc dữ liệu cá nhân. Kiểm thử máy chủ của F12 gom vào một tệp mới `test_operator_console.py`
để không đụng tệp kiểm thử F01, F03, F13 đang sửa song song. Kiểm thử trình duyệt GĐ0 chạy với máy chủ thật trên laptop
demo (nhanh viết, đúng điều kiện demo); GĐ1 thêm máy chủ giả lập để chạy được trong CI.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| CC-11 | T019 sửa phần nối lại ở giao diện trong GĐ0 khi chưa có kiểm thử tự động viết trước; chỉ kiểm tay theo quickstart.md bước 5 | Màn Diễn tập hướng dẫn khởi động lại máy chủ trước khi phát lại S1; không sửa thì bàn trực đứng yên trước giám khảo ngày 12/12 | Kiểm thử trình duyệt không khởi động lại được máy chủ thật trên laptop demo; dựng máy chủ giả lập (T016, khoảng 2h) trước đóng băng mã sẽ đẩy lùi nền bản đồ và gom cụm. Phần máy chủ của bản sửa có kiểm thử tự động vào cùng commit với mã (`test_event_stream.py`, commit 427fbb4, gộp vào `feat/khung-du-an` ở 756a361) | Vai A — chờ duyệt (đề xuất duyệt có điều kiện, xem dưới bảng) |

**Điều kiện đề xuất cho CC-11 (soạn 10/12/2026, chờ Vai A duyệt)**:

- Ngoại lệ chỉ áp dụng cho T019 ở GĐ0. Ở GĐ0, phần nối lại ở giao diện vẫn phải đạt khi kiểm tay theo quickstart.md
  bước 5 trong buổi diễn tập rút mạng chiều 11/12.
- PR #47 (`fix/gd0-ban-do-demo`, gộp vào `feat/khung-du-an` ở `d2cbf13` tối 10/12) có kiểm thử script cho phần nối
  lại, chạy bằng `node --test` với EventSource và đồng hồ giả: `web/test/stream.test.mjs` (mã phiên đổi thì đòi đọc lại
  từ 0) vào cùng commit với mã (461ea68), `web/test/live-stream.test.mjs` (since cũ lớn hơn kho mới thì nối lại từ 0 và
  đọc lại mọi truy vấn) viết sau mã (6c8266d). Từ `d2cbf13`, hai tệp này là kiểm thử khóa hồi quy của T019 và chạy
  trong CI (`pnpm test` ở job web). Vì không viết trước mã nên cổng vẫn ghi VI PHẠM, không đổi sang ĐẠT.
- Bộ kiểm cấu trúc hiện chỉ nhận kiểm thử script ở `web/scripts/` và `web/src/` (`*.test.mjs`). #47 đã gộp, nên muốn
  đưa hai tệp trên (và các tệp khác ở `web/test/`) vào ma trận AC thì phải chuyển tệp hoặc mở rộng mẫu của bộ kiểm;
  việc này chưa làm.
- Kiểm thử trình duyệt với máy chủ giả lập (T016) vẫn ở GĐ1.

## Phase 0: Nghiên cứu (research.md)

- R1 Luồng SSE sau khi máy chủ khởi động lại → GĐ0 trả từ đầu khi `since` vượt số cuối và giao diện làm mới mọi truy
  vấn khi mở lại luồng; GĐ1 thêm mã phiên và sự kiện chào phiên.
- R2 Đo trễ AC-F12-01 → Playwright với máy chủ thật, OFFLINE, trích xuất bằng quy tắc, mốc là lúc `POST /api/messages` trả về.
- R3 Thứ tự sau cập nhật trực tiếp → GĐ0 dựa vào lần tải lại sau 0,4 giây; GĐ1 sắp lại ngay ở giao diện bằng cùng khóa.
- R4 Gom cụm → `cluster` của nguồn GeoJSON MapLibre, `clusterProperties` lấy hạng mức nhỏ nhất; cụm trùng điểm mở danh sách.
- R5 Khung cả nước và chủ quyền → `maxBounds` bằng khung cả nước `VN_VIEW_BOUNDS`, `minZoom` đủ nhỏ để thấy trọn khung,
  nền chi tiết chỉ trong `MAP_MAX_BOUNDS`, bỏ lớp `boundaries*` và nhãn biển, nhãn quốc gia của nền.
- R6 Vòng bất định → GĐ0 ở giao diện theo độ phân giải (mọi độ phân giải dưới `toa_do` là tâm xã); GĐ1 máy chủ tính `uncertainty_m`.
- R7 Văn bản tin ở chi tiết → lấy `store.messages[report_id].text` (đã che số ở cổng tiếp nhận), chỉ ở chi tiết.
- R8 Bộ đếm → `messages` ở `/health` cộng đếm sự vụ từ danh sách.
- R9 Kiểm thử trình duyệt → GĐ0 máy chủ thật, GĐ1 máy chủ giả lập bằng `page.route` và luồng SSE giả qua `addInitScript`.
- R10 Đọc bản đồ trong kiểm thử → móc `window.__cuunanMap` khi `NEXT_PUBLIC_E2E=1`.
- R11 Hàng rà soát hộ → mô-đun riêng, không đi qua hàng đợi sự vụ, hết hạn theo đồng hồ hệ thống (chờ quyết).
- R12 Thẻ chuyển giao → bảng luật cố định theo `Hazard`, ghi nhận một bản ghi nhật ký, không gửi gì ra ngoài.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; các câu hỏi chờ trưởng nhóm có giả định mặc định ghi ở
  spec mục "Giả định".

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: dòng hàng đợi, chi tiết sự vụ (trường mới `text`, `evidence_ids`, `ruleset_version`,
  `model_version`), vị trí (`uncertainty_m` ở GĐ1), sự kiện SSE và sự kiện chào phiên, tình trạng hệ thống (`messages`),
  khóa xếp hàng đợi, quy tắc gom cụm và khung cả nước, nền chi tiết chỉ trong vùng chi tiết; hợp đồng GĐ1 `HouseholdStatus`; thẻ chuyển giao dùng `HandoverCard` của F14.
- **contracts/**: `operator-console-api.md` gồm các điểm đọc GĐ0 đã có và trường mới, luồng `/api/events` (loại sự kiện,
  hành vi khi `since` vượt số cuối), điểm đọc GĐ1 cho danh mục xã, hàng rà soát hộ, độ phủ, chuyển giao.
- **quickstart.md**: lệnh pytest, tải nền, chạy máy chủ và bàn trực OFFLINE, Playwright, kiểm tay khung cả nước và nối lại,
  diễn tập rút mạng, lệnh kiểm cấu trúc spec.
