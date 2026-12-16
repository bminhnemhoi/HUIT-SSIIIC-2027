# Kế hoạch triển khai (Implementation Plan): F09 — Gộp trùng và gộp cụm sự vụ

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/009-dedup-clustering/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0001 (supervisor tất định), ADR-0003 (LLM không quyết ưu tiên và điều động), ADR-0006 (offline trước), ADR-0008 (nhật ký chuỗi băm); `docs/kien-truc/README.md` mục 3, 6; issue #13 mục 6.2

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: bản nháp, chủ spec dùng hoặc sửa (xem metadata của spec.md)

## Tóm tắt (Summary)

F09 đã có bộ gộp chạy bằng quy tắc (`backend/src/cuunan/fusion/dedup.py`) nối vào luồng tiếp nhận ở
`CommandCenter.step_fuse`. Bộ gộp gộp đúng tin người thân báo cùng hộ, kể cả tin không dấu dùng tên huyện cũ,
nhưng có năm lỗ hổng:

1. Khóa hộ mâu thuẫn không chặn gộp, nên hai hộ cùng thôn hoặc hai thôn cùng xã bị gộp.
2. Cùng số liên lạc là gộp chắc chắn với điểm 1,0, kể cả khác xã.
3. Chỉ có một ngưỡng, nên không có vùng biên và không có cờ "có thể trùng".
4. Không có lệnh tách hay gộp tay.
5. Khóa thôn lấy tối đa ba từ viết hoa và bỏ qua dấu phẩy, nên "thon My Xuan, Hoa Thinh" sinh `thon my xuan hoa`
   còn "thôn Mỹ Xuân xã Hòa Thịnh" sinh `thon my xuan`. Hai tin của AC-F09-05 vẫn gộp nhưng lý do chỉ có tuổi 85,
   không nêu thôn (T004, T011).

Hướng làm GĐ0 (trước 16:00 11/12), theo thứ tự rủi ro:

1. Thêm luật mâu thuẫn khóa hộ: khóa thôn trùng tiền tố là một khóa chung, thôn khác tên là chặn cứng; người được nêu khác nhau là
   mâu thuẫn mềm, đưa về vùng biên (US2).
2. Đổi luật cùng số liên lạc theo issue #13 mục 6.2: cùng số chỉ gộp khi có bằng chứng dương là cùng hộ hoặc
   gần nhau, trừ tin cập nhật khi số đó có đúng một sự vụ mở (US3).
3. Thêm ngưỡng gắn cờ và cờ "có thể trùng" hai chiều, ghi `DEDUP_FLAG`, hiện trên bàn trực (US4).
4. Bổ sung kiểm thử hồi quy cho phần đã chạy (US1).
5. Thêm lệnh tách một tin khỏi sự vụ ở lõi, điểm cuối và nút trên bàn trực (US5).

GĐ1 thêm gộp tay, đo trên kịch bản S2 giữ riêng có nhãn cụm do hai người rà, so khớp theo nghĩa cục bộ, phân
xử cặp biên bằng mô hình ngôn ngữ ở ONLINE và DEGRADED, chia khối để giữ thời gian xử lý, băm khóa hộ trong
nhật ký và lưu bền cờ, hồ sơ so khớp.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho nhãn "có thể trùng", nút tách (GĐ0) và nút gộp tay (GĐ1)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (`DuplicateCandidate`, `SplitIn`, `PairVerdict`), FastAPI (`ActorDep`, ánh xạ lỗi sẵn có); bộ gộp chỉ dùng mã của dự án (`cuunan.nlp.normalize`: `fold`, `tokens`, `jaccard`; `cuunan.geo.coords.haversine_m`) và thư viện chuẩn; GĐ1 dùng runtime mô hình cục bộ đã có trong stack để lấy vector nhúng bge-m3; không thêm gói Python mới

**Lưu trữ (Storage)**: kho bộ nhớ `backend/src/cuunan/store/` và hồ sơ so khớp trong `Deduplicator` (GĐ0); cột `merge_score`, `merge_reasons`, `embedding vector(1024)` đã giữ chỗ ở bảng `report` của `infra/db/schema.sql:163-183`; lưu bền cờ và hồ sơ so khớp ở GĐ1 cùng F27

**Kiểm thử (Testing)**: pytest `backend/tests/test_dedup.py`, `backend/tests/test_center_flow.py`, `backend/tests/test_split.py` (mới), `backend/tests/test_api.py`, `backend/tests/test_replay.py`, `backend/tests/test_models.py`; GĐ1 thêm `backend/tests/test_merge_manual.py`, `backend/tests/test_adjudicate.py` và promptfoo `eval/cases/gop-trung.yaml`; Playwright `web/e2e/dedup.spec.ts`

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE; CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: GĐ0 so tuyến tính với mọi sự vụ đang mở, đủ cho S1 (77 tin); GĐ1 chia khối theo xã, ô lưới và số liên lạc để giữ ≤ 50 ms mỗi tin khi có 2.000 sự vụ đang mở `[Mục tiêu]`; phân xử cặp biên có thời hạn 3 giây `[Mục tiêu]`, quá hạn thì giữ cờ

**Ràng buộc (Constraints)**: bộ gộp là mã tất định, không gọi mạng ở GĐ0; mọi chuyển trạng thái qua `transition()` (AG5); chỉ người được tách và gộp tay (vai `truc_xa`, `chi_huy`); không hạ P1 khi gộp hay tách (AG4); không gửi dữ liệu cá nhân ra ngoài (AG6); không đụng phần chuẩn hóa vị trí đang làm — nhánh feat/goong-geo (gợi ý địa chỉ, POL-007); bản sửa xếp lại mức tự hạ P1 thuộc F01 (`specs/001-domain-state-machine/` T022, T023), F11 kiểm lại; không sửa dòng đếm nguồn độc lập `backend/src/cuunan/fusion/dedup.py:217` (việc của F10); GĐ1: lời gọi phân xử không được chạy khi đang giữ `store.lock` (cùng lỗi khóa kho đã biết của F03, F07)

**Quy mô/Phạm vi (Scale/Scope)**: kịch bản S1 có 77 tin, 52 sự vụ vàng, 15 cụm nhiều tin; S2 (Thái Nguyên, 10/2025) là kịch bản giữ riêng cho GĐ1; một xã thí điểm, vài trăm tin mỗi đợt lũ

### Mã hiện có liên quan

| Tệp | Dòng | Vai trò trong F09 |
|---|---|---|
| `backend/src/cuunan/fusion/dedup.py` | 51-106 | Trọng số khóa hộ `KEY_WEIGHTS` và hàm `household_keys` (thôn, người, mốc, tuổi, quan hệ) |
| `backend/src/cuunan/fusion/dedup.py` | 127-194 | `Deduplicator`: `remember`, `best_match` (một ngưỡng), `_score` (cùng số = 1,0 ở dòng 153-154; chặn khác xã 156-157; chặn bán kính 160-163; cộng khóa chung 169-174) |
| `backend/src/cuunan/fusion/dedup.py` | 201-237 | `merge_into` (hợp nhóm, số người lớn nhất, xu hướng nước theo tin mới) và `new_incident` (tạo ở `CLUSTERED`) |
| `backend/src/cuunan/service/center.py` | 146 | Khởi tạo `Deduplicator` với ba tham số cấu hình |
| `backend/src/cuunan/service/center.py` | 274-315 | `step_fuse` (bản ghi `MERGE` ở 281-288; gán thẳng `RECEIVED` ở 293) và `_after_new_info` (I6 ở 308-315) |
| `backend/src/cuunan/service/center.py` | 377-409 | `_send`: mẫu đã duyệt, POL-002, bản ghi `OUTBOX` |
| `backend/src/cuunan/service/center.py` | 117 | Mẫu tập vai trò được phép (`_TEAM_UPDATE_ROLES`) để làm theo cho lệnh tách |
| `backend/src/cuunan/config.py` | 61-64 | `dedup_radius_m` 800, `dedup_window_min` 1440, `dedup_text_threshold` 0,55 |
| `backend/src/cuunan/replay/evaluate.py` | 78-89, 130 | Precision, recall, F1 gộp theo cặp |
| `backend/src/cuunan/api/main.py` | 166-191 | Chi tiết sự vụ kèm nhật ký; các lệnh của người theo mẫu `ActorDep` |
| `web/src/components/console/incident-detail.tsx` | 222 | Mục "Tin đã gộp" (chỗ đặt nút tách) |
| `web/src/components/console/queue.tsx` | 248 | Nhãn "đã gộp N tin" (chỗ đặt nhãn "có thể trùng") |
| `web/src/lib/vocab.ts` | 253-254 | Hiện lý do gộp đọc từ payload `MERGE` trong nhật ký |

### Tham số gộp

| Tham số | Hiện có | Sau GĐ0 | Ghi chú |
|---|---|---|---|
| Ngưỡng gộp `CUUNAN_DEDUP_TEXT_THRESHOLD` | 0,55 | 0,55 | Giữ; đặt tay |
| Ngưỡng gắn cờ `CUUNAN_DEDUP_FLAG_THRESHOLD` (mới) | không có | 0,35 `[Mục tiêu]` | Đặt tay; chỉnh trên S1 sao cho cờ ≤ 15% số sự vụ |
| Bán kính `CUUNAN_DEDUP_RADIUS_M` | 800 | 800 | Chỉ áp khi cả hai có tọa độ chính xác |
| Cửa sổ `CUUNAN_DEDUP_WINDOW_MIN` | 1440 | 1440 | Tin cập nhật về cùng hộ có thể đến sau cả ngày |

### Phụ thuộc mới và giấy phép (CC-09)

| Phụ thuộc | Giấy phép (SPDX) | Giai đoạn | Nơi dùng | Lý do |
|---|---|---|---|---|
| Không thêm gói nào ở GĐ0 | — | GĐ0 | — | Luật mâu thuẫn, vùng biên, tách cụm chỉ dùng thư viện chuẩn |
| Trọng số mô hình nhúng bge-m3 | MIT | GĐ1 | `backend/src/cuunan/fusion/semantic.py` (mới), gọi qua runtime mô hình cục bộ đã có | So khớp theo nghĩa chạy trên máy, không cần mạng; đã nằm trong stack ở AGENTS.md mục 6 |
| Độ giống theo chuỗi ký tự tự viết (thay cho thư viện băm tập con) | — | GĐ1 | `backend/src/cuunan/fusion/semantic.py` (mới) | Tránh thêm gói cho vài chục dòng mã; vẫn chạy khi tắt mô hình nhúng |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Tự gộp là thao tác nội bộ, đảo ngược được bằng lệnh tách, không đổi mức hay phân công; tách và gộp tay do chính người thực hiện; tin báo mã phiếu mới đi qua `_send` với mẫu đã duyệt và POL-002 (`backend/src/cuunan/service/center.py:377-409`, `backend/tests/policy/test_pol_002_citizen_template.py::test_free_text_needs_human`); kiểm thêm ở `backend/tests/test_split.py` (T019) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `Incident` cấm trường lạ và kiểm khi gán (`backend/src/cuunan/domain/models.py`); hợp đồng mới `DuplicateCandidate`, `SplitIn`, `MergeIncidentsIn`, `PairVerdict` có validator (data-model.md), kiểm bằng `backend/tests/test_models.py` (T002) và `backend/tests/test_adjudicate.py` (T040) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Sự vụ mới từ lệnh tách đi qua `_walk` (`backend/src/cuunan/service/center.py:198-200`); gộp tay đóng sự vụ bị gộp bằng `transition()` với tác nhân là người; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`. Điểm lệch nhỏ: sự vụ mới được gán thẳng `RECEIVED` lúc khởi tạo (`backend/src/cuunan/service/center.py:293`), không phải một lần chuyển; T049 sửa ở GĐ1 |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | GĐ0 bộ gộp không gọi mô hình (`backend/src/cuunan/fusion/dedup.py`); GĐ1 mô hình chỉ trả `PairVerdict` cho cặp vùng biên không bị chặn cứng, không đụng mức hay đội; kiểm bằng `backend/tests/test_adjudicate.py` (T040) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Tác dụng phụ duy nhất ra ngoài là tin báo mã phiếu mới, qua POL-002 ở `_send`; lệnh tách lặp lại cùng một tin bị từ chối (409) nên không gửi tin thứ hai; kiểm ở `backend/tests/test_split.py` (T019). Lệnh tách là lệnh của người nên không cần điểm dừng `interrupt()` riêng |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Bản ghi `MERGE` đã có (`backend/src/cuunan/service/center.py:281-288`); thêm `DEDUP_FLAG`, `SPLIT`, `MANUAL_MERGE`, mỗi quyết định một bản ghi; `backend/tests/test_ledger.py::test_chain_links_and_verifies`; kiểm số bản ghi ở `backend/tests/test_center_flow.py` (T014) và `backend/tests/test_split.py` (T019) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | GĐ0 chỉ quy tắc; GĐ1 vector nhúng tính cục bộ và có bộ đệm, phân xử chỉ ở ONLINE, DEGRADED; quickstart.md chạy OFFLINE; số đo S1 ghi `[Đã đo: …]`, ngưỡng khác `[Mục tiêu]`; kiểm `backend/tests/test_center_flow.py` (T014, chế độ OFFLINE) |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | VI PHẠM | Bộ gộp chỉ thấy `contact_ref` đã băm (`backend/tests/test_normalize.py::test_same_phone_same_ref_for_dedup`), không gọi API ngoài ở GĐ0. Nhưng lý do gộp ghi khóa hộ dạng đọc được (chữ cái đầu tên, tuổi, tên thôn) vào nhật ký chỉ ghi thêm (`backend/src/cuunan/service/center.py:286`), không xóa hay ẩn danh được, trái nguyên tắc VIII. GĐ0 giữ nguyên vì dữ liệu là tổng hợp; T048 đổi sang loại khóa và mã băm ở GĐ1. Ngoại lệ cho GĐ0 chờ Vai A duyệt, điều kiện đề xuất ở Theo dõi độ phức tạp |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | GĐ0 không thêm phụ thuộc; GĐ1 chỉ thêm trọng số bge-m3 (MIT) chạy qua runtime đã có; `tools/check_licenses.py`, `backend/tests/test_check_licenses.py` |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thuật ngữ do đội đặt ("có thể trùng", "tách cụm", khóa hộ); khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T046, T051) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử ở `specs/009-dedup-clustering/tasks.md`; mỗi story có "### Kiểm thử" đứng trước "### Cài đặt"; GĐ1 có ca promptfoo `eval/cases/gop-trung.yaml` (T041) vì dùng mô hình ngôn ngữ |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F09-05 dùng tin không dấu với tên huyện cũ (`backend/tests/test_center_flow.py::test_full_rescue_flow` đã có; T004 thêm kiểm lý do gộp nêu thôn vì khóa thôn của tin không dấu đang lệch); AC-F09-20 kiểm công bằng có dấu, không dấu, teencode; nhãn giao diện ở `web/src/lib/vocab.ts` |

**Kiểm lại sau Phase 1**: 10/12/2026, giữ nguyên kết luận. Thiết kế Phase 1 không thêm tác dụng phụ ra ngoài và
không thêm chuyển trạng thái ngoài bảng ALLOWED. Vi phạm CC-08 chờ Vai A duyệt; đề xuất duyệt chỉ cho GĐ0, kèm
điều kiện ghi dưới bảng Theo dõi độ phức tạp.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/009-dedup-clustering/
├── spec.md
├── plan.md               # tệp này
├── research.md           # Phase 0: R1…R9
├── data-model.md         # Phase 1: hợp đồng mới, quy tắc điểm và mâu thuẫn, bản ghi nhật ký
├── quickstart.md         # Phase 1: lệnh kiểm theo story, chạy OFFLINE
├── contracts/
│   └── dedup-api.md      # điểm cuối tách (GĐ0), gộp tay (GĐ1), trường mới của chi tiết sự vụ
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/
├── domain/models.py          # sửa: DuplicateCandidate, Incident.possible_duplicates, Incident.split_from (T003)
├── fusion/dedup.py           # sửa: mâu thuẫn khóa hộ (T011), luật cùng số (T013), vùng biên (T016),
│                             #      dựng lại hồ sơ và cặp không gắn cờ lại (T022), chia khối (T045)
├── fusion/semantic.py        # mới, GĐ1: vector nhúng cục bộ có bộ đệm, độ giống chuỗi ký tự (T043)
├── fusion/adjudicate.py      # mới, GĐ1: PairVerdict, kiểm trích dẫn, cổng theo chế độ (T044)
├── service/center.py         # sửa: cờ trong step_fuse (T017), split_report (T023), merge_incidents (T029)
├── service/views.py          # sửa: possible_duplicates, split_from trong chi tiết sự vụ (T017)
├── api/main.py, api/schemas.py  # sửa: POST /api/incidents/{id}/split (T024), /merge (T030)
├── config.py                 # sửa: dedup_flag_threshold (T016)
└── replay/evaluate.py        # sửa, GĐ1: hai cách làm cơ sở, tỉ lệ giảm hàng đợi, số cờ (T036)
backend/tests/
├── test_dedup.py, test_center_flow.py, test_replay.py, test_api.py, test_models.py   # thêm ca
├── test_split.py             # mới (T019)
├── test_merge_manual.py      # mới, GĐ1 (T026)
└── test_adjudicate.py        # mới, GĐ1 (T040)
web/src/components/console/
├── incident-detail.tsx       # sửa: nhãn "có thể trùng" (T018), nút tách (T025), nút gộp tay (T031)
└── queue.tsx                 # sửa: nhãn "có thể trùng" (T018)
web/e2e/dedup.spec.ts         # mới (T015, T021, T027)
eval/cases/gop-trung.yaml     # mới, GĐ1 (T041)
data/scenarios/S2-thai-nguyen-2025-10/   # mới, GĐ1: kịch bản giữ riêng có nhãn cụm (F04 T031, T032; F09 T032)
```

**Quyết định cấu trúc**: giữ bộ gộp trong `fusion/` như bố cục ở `docs/kien-truc/README.md` mục 2. Lệnh tách và
gộp tay đặt ở `CommandCenter` vì cần khóa kho, máy trạng thái, nhật ký và `_send`. Bộ gộp chỉ giữ hồ sơ so khớp,
không tự chuyển trạng thái.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| CC-08 | Ở GĐ0, lý do gộp và lý do cờ trong nhật ký chỉ ghi thêm vẫn chứa khóa hộ đọc được (chữ cái đầu tên, tuổi, tên thôn) | Bàn trực đang đọc lý do gộp từ payload nhật ký (`web/src/lib/vocab.ts:253-254`); đổi trước 16:00 11/12 phải sửa cả lõi lẫn web | Băm ngay ở GĐ0 làm mất lý do đọc được trên bàn trực trong buổi demo, thêm khoảng 2 giờ cho Vai C và Vai D; dữ liệu demo là tổng hợp nên rủi ro thật bằng không tới khi thí điểm. T048 sửa ở GĐ1, trước khi có dữ liệu thật | Vai A — chờ duyệt (đề xuất duyệt có điều kiện, xem dưới bảng) |

**Điều kiện đề xuất cho CC-08 (soạn 10/12/2026, chờ Vai A duyệt)**:

- Ngoại lệ chỉ áp dụng cho GĐ0 (demo 12/12) trên dữ liệu tổng hợp. Không nạp dữ liệu thật nào trước khi T048 xong ở GĐ1.
- T048 của F09 là việc sửa (bản ghi `MERGE`, `DEDUP_FLAG` chỉ giữ loại khóa và mã băm; bàn trực đọc lý do từ chi tiết
  sự vụ). T049 của F02 chỉ kiểm lại bằng kiểm thử của nó, không sửa riêng một lần nữa.
- Đối chiếu ngày 10/12 trên `feat/khung-du-an` ở merge commit 756a361 (PR #46): vi phạm vẫn còn. Lý do gộp do bộ gộp
  trong `fusion/dedup.py` dựng, rồi `center.py` ghi nguyên vào trường `reasons` của bản ghi `MERGE`. Phần che dữ liệu cá
  nhân trong nhật ký ở PR #27 chỉ che các trường lời tự do (`reason`, `note`, `resolution_note`), không che `reasons`,
  nên không đóng được vi phạm này.

## Phase 0: Nghiên cứu (research.md)

- R1 Định nghĩa vùng biên và hành vi theo chế độ ở GĐ0 → khoảng giữa ngưỡng cờ và ngưỡng gộp, cộng mâu thuẫn
  mềm; GĐ0 không phân xử ở chế độ nào.
- R2 Luật mâu thuẫn khóa hộ → thôn khác tên so theo tiền tố là chặn cứng; người được nêu khác nhau là mâu thuẫn
  mềm (vợ chồng cùng hộ có hai tên); tuổi và quan hệ không phải mâu thuẫn.
- R3 Luật cùng số liên lạc → gộp khi không mâu thuẫn; tin không vị trí chỉ gộp khi số đó có đúng một sự vụ mở.
- R4 Ngưỡng cờ ban đầu → 0,35, chỉnh trên S1 để cờ ≤ 15% số sự vụ.
- R5 Tách cụm: tính lại sự vụ gốc thế nào → dựng lại từ các tin còn lại, giữ P1, giữ vị trí khi đang điều động.
- R6 Đóng sự vụ bị gộp tay → `TRIAGED → REVIEW → REJECTED` do người, lý do "đã gộp vào"; chờ chủ F01 xác nhận.
- R7 So khớp theo nghĩa GĐ1 → vector bge-m3 cục bộ có bộ đệm và độ giống chuỗi ký tự tự viết; không thêm gói.
- R8 Phân xử cặp biên GĐ1 → `PairVerdict` có trích dẫn nguyên văn; mô hình cục bộ trước, đám mây chỉ khi đã che
  dữ liệu cá nhân.
- R9 Đo trên kịch bản giữ riêng → S2 Thái Nguyên 10/2025, nhãn cụm do hai người, báo hệ số đồng thuận, hai cách
  làm cơ sở.
- Sau phase này không còn điểm cần làm rõ trong spec và plan; câu hỏi cần trưởng nhóm quyết nằm ở research.md.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `DuplicateCandidate` và trường mới của `Incident`; `MatchDecision` nội bộ của bộ gộp (gộp,
  gắn cờ, sự vụ mới); bảng khóa hộ và luật mâu thuẫn; công thức điểm hiện có và phần thêm; bốn loại bản ghi nhật
  ký; `SplitIn`, `MergeIncidentsIn`, `PairVerdict`.
- **contracts/**: `dedup-api.md` (POST tách ở GĐ0, POST gộp tay ở GĐ1, trường mới trong chi tiết sự vụ và hàng
  đợi, mã lỗi 400, 401, 403, 404, 409, 422).
- **quickstart.md**: lệnh pytest theo story, phát lại S1 đọc chỉ số gộp, gọi lệnh tách bằng ba danh tính, lệnh
  kiểm cấu trúc spec.
