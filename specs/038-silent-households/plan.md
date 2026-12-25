# Kế hoạch triển khai (Implementation Plan): F38 — Người không lên tiếng: sổ trạng thái hộ, hàng rà soát, bản đồ im lặng

**Nhánh**: `spec/F38-silent-households` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/038-silent-households/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2; issue #6, bản idea thống nhất #13 mục 6.1 và mục 8; spec F12
(PR #20) User Story 5; spec F16 (PR #24); tài liệu tổng thể `docs/tong-the/` (PR #22)

**Đối chiếu mã**: commit `c100e01` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F38 thêm một gói mới `backend/src/cuunan/households/`: sổ hộ (nạp từ tệp tổng hợp, chỉ mục lưới), sổ trạng thái chỉ ghi
thêm có hạn hiệu lực, hàng rà soát xếp theo #13 mục 6.1, độ phủ, tầng vùng im lặng trên lưới vuông 200 m, gắn sự vụ với hộ,
và sự vụ kiểm tra đi qua đúng đường tạo sự vụ chung của `CommandCenter`. Các điểm HTTP nằm ở
`backend/src/cuunan/api/households.py`; lớp bản đồ ở `web/src/components/map/silence-layers.tsx`; thẻ "Rà soát hộ" và ô độ
phủ là giao diện của F12 dựng trên các điểm này. Toàn bộ ở GĐ1 (khoảng 58 giờ, 53 việc). Không bước nào dùng mô hình ngôn
ngữ; mọi quyết định là quy tắc và phép tính hình học, chạy được OFFLINE.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); thư viện chuẩn `math`, `json`, `bisect`; phép
kiểm điểm trong đa giác và khoảng cách dùng lại `FloodLayer.zone_at` và `haversine_m` của `backend/src/cuunan/geo/coords.py`; MapLibre GL đã có trong `web/`
cho hai lớp bản đồ. Không thêm thư viện lưới lục giác (research.md Q4)

**Lưu trữ (Storage)**: GĐ1 kho trong bộ nhớ (sổ hộ, sự kiện trạng thái, liên kết) đặt cạnh `backend/src/cuunan/store/memory.py`;
khi F27 bật Postgres thì thêm ba bảng `household`, `household_status_event`, `household_link` vào `infra/db/schema.sql`
(data-model.md mục 3). Tệp dữ liệu `data/scenarios/S1-dong-dak-lak-2025-11/households.json` và `building_cells.json`

**Kiểm thử (Testing)**: pytest `backend/tests/test_households_models.py`, `test_households_registry.py`,
`test_households_status.py`, `test_households_review.py`, `test_households_check.py`, `test_households_sync.py`,
`test_households_coverage.py`, `test_households_silence.py`, `test_households_link.py`, `test_households_api.py`,
`test_households_perf.py` (đều mới); Playwright `web/e2e/silence-map.spec.ts` (mới); hồi quy
`backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition`,
`backend/tests/test_center_flow.py::test_tick_raises_p1_alert_and_stale`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`.
Không cần ca promptfoo vì F38 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux); VPS bản công khai (Linux, Docker Compose)

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/households/` (mới) + lớp bản đồ trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: hàng rà soát, độ phủ và tầng vùng cho 2.000 hộ và 500 ô ≤ 1 giây trên laptop demo [Mục tiêu]; gắn hộ cho một sự vụ mới ≤ 10 ms nhờ chỉ mục lưới [Mục tiêu]

**Ràng buộc (Constraints)**: im lặng không bao giờ là an toàn; hàng rà soát không tự tạo hành động (AG3); sự vụ kiểm tra đi
qua `transition()` và bộ quy tắc của F11 (AG2, I7); không tên, không số thô trên giao diện và nhật ký (AG6); chạy OFFLINE
(AG7); không sửa enum của F01 khi chủ F01 chưa đồng ý (research.md Q3; chủ F01 đồng ý ngày 22/12/2026); không đặt hộ vào hàng sự vụ (#13 mục 6.1)

**Quy mô/Phạm vi (Scale/Scope)**: một xã; sổ hộ mẫu S1 khoảng 150 hộ; đo hiệu năng trên 2.000 hộ và 500 ô tổng hợp

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py:203-250` | `ingest`: lưu tin, chạy đồ thị tiếp nhận | Sự vụ kiểm tra không có tin nhắn nên không đi qua đây |
| `backend/src/cuunan/service/center.py:274-306` | `step_fuse`: gộp trùng, hoặc tạo sự vụ mới (nhánh `new_incident` ở dòng 291-302: mã phiếu, `_walk` qua `NORMALISED → CLUSTERED → UNCONFIRMED`) | T021 tách nhánh tạo sự vụ mới thành hàm dùng chung để sự vụ kiểm tra gọi lại mà không qua gộp trùng; kiểm thử của F01 phải giữ xanh |
| `backend/src/cuunan/triage/scoring.py:106-110` | Luật mất liên lạc với người khó tự sơ tán trong vùng nước | Dùng lại để xếp sự vụ kiểm tra (T018) |
| `backend/src/cuunan/service/center.py` (`tick`) | Quét định kỳ: cảnh báo P1, sang `STALE` | Thêm hết hạn hộ (T027) |
| `data/reference/flood_zones.geojson` | Lớp vùng ngập tổng hợp của S1 | Mẫu số của độ phủ và lọc hàng rà soát (T010, T032) |
| `backend/src/cuunan/geo/coords.py:58-93` | `FloodLayer` (nạp GeoJSON, `zone_at`, `version`) và `haversine_m` | Dùng lại cho "trong vùng ngập", phiên bản lớp ngập của độ phủ và bán kính gắn hộ (T010, T032, T042) |
| `backend/src/cuunan/service/center.py:141` | `CommandCenter` nạp lớp vùng ngập lúc khởi tạo | Nạp sổ hộ cùng chỗ (T006) |
| `web/src/components/map/incident-map.tsx` | Bản đồ bàn trực | Thêm hai lớp im lặng qua tệp riêng (T037) |
| `web/src/components/console/incident-detail.tsx` | Chi tiết sự vụ | Hộp chọn hộ khi gắn không chắc (T044) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc; lưới vuông và phép đếm dùng thư viện chuẩn | Không cần |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Hàng rà soát chỉ gợi ý (`backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only`, T014); sự vụ kiểm tra do người bấm, điều đội cần người chỉ huy qua F14 (`backend/tests/test_households_check.py::test_check_incident_goes_through_gates`, T017) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `Household`, `HouseholdStatus`, `ReviewRow`, `Coverage`, `SilenceCell`, `HouseholdLink` có validator (data-model.md mục 2) ở `backend/src/cuunan/households/models.py`; kiểm ở `backend/tests/test_households_models.py::test_household_contracts_validate` (T003) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Sự vụ kiểm tra đi đường tạo sự vụ chung, mỗi bước qua `transition()` (T021); `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` giữ xanh; trạng thái hộ là vòng đời riêng, không thuộc máy trạng thái sự vụ (research.md R-01) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F38 không dùng LLM; mức của sự vụ kiểm tra do bộ quy tắc của F11 (`backend/tests/test_households_check.py::test_check_incident_priority_from_rules`, T018); thứ tự hàng rà soát là khóa xếp tất định (T013) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | F38 không gửi tin; điều đội cho sự vụ kiểm tra đi qua cổng duyệt và POL-004 của F14; bấm kiểm tra hai lần không tạo trùng (`backend/tests/test_households_check.py::test_second_check_reuses_open_incident`, T019) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi sự kiện trạng thái hộ một `HOUSEHOLD:STATUS`; gắn, gỡ, yêu cầu kiểm tra, đóng đợt mỗi việc một bản ghi (data-model.md mục 5); `backend/tests/test_households_status.py::test_status_event_append_only_and_logged` (T008) kiểm chuỗi băm |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Sổ hộ nạp từ tệp cục bộ; kiểm bằng `web/e2e/silence-map.spec.ts` (T034) chặn mạng ngoài; lớp số nhà và sổ hộ mang nhãn "tổng hợp"; mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Sổ hộ không có tên, số thô; điểm hàng rà soát và bản đồ chỉ trả trường cho phép (`backend/tests/test_households_api.py::test_household_views_hide_identity`, T009); cờ sức khỏe chỉ cho `truc_xa`, `chi_huy` và đội được giao |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` trong CI |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã, dữ liệu hộ tổng hợp và câu chữ do đội viết; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T053) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/038-silent-households/tasks.md` phủ 25/25 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Lý do trong hàng rà soát và thông báo lỗi bằng tiếng Việt có dấu (`backend/tests/test_households_review.py::test_review_row_has_reason_and_suggestion_only`, T014); sổ hộ mẫu theo thôn sau sáp nhập của S1 (T001) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế thêm một gói `households/`, sáu hợp đồng, ba bảng
Postgres không chứa tên hay số thô; sự vụ kiểm tra không có đường tắt nào quanh máy trạng thái.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/038-silent-households/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-08, câu hỏi chờ trả lời Q1–Q5
├── data-model.md      # Phase 1: hợp đồng mới, bảng Postgres, tệp dữ liệu, bản ghi nhật ký
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── household-api.md       # điểm HTTP của sổ hộ, hàng rà soát, độ phủ, tầng vùng, gắn hộ
│   └── check-incident.md      # tạo sự vụ kiểm tra từ một hộ hoặc một ô
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/households/__init__.py      # (mới)
backend/src/cuunan/households/models.py        # (mới) Household, HouseholdStatus, ReviewRow, Coverage, SilenceCell, HouseholdLink
backend/src/cuunan/households/registry.py      # (mới) nạp sổ hộ, đợt, chỉ mục lưới 200 m
backend/src/cuunan/households/status.py        # (mới) record_status, current_state, tập "đã rõ"
backend/src/cuunan/households/review.py        # (mới) hàng rà soát
backend/src/cuunan/households/checks.py        # (mới) create_check_incident
backend/src/cuunan/households/sync.py          # (mới) trạng thái hộ theo sự vụ gắn kèm, đóng đợt
backend/src/cuunan/households/coverage.py      # (mới) độ phủ
backend/src/cuunan/households/silence.py       # (mới) tầng vùng
backend/src/cuunan/households/linking.py       # (mới) gắn sự vụ với hộ
backend/src/cuunan/api/households.py           # (mới) router các điểm HTTP
backend/src/cuunan/service/center.py           # thuộc tính households, nhật ký HOUSEHOLD:*, hết hạn trong tick
backend/src/cuunan/domain/enums.py             # kênh ra_soat (có từ 22/12/2026); loại bằng chứng hồ sơ hộ chờ chủ F10 (#210)
infra/db/schema.sql                            # ba bảng của F38 (khi F27 bật Postgres)
data/tools/gen_households.py                   # (mới) sinh sổ hộ mẫu S1 và lớp số nhà
data/scenarios/S1-dong-dak-lak-2025-11/households.json, building_cells.json  # (mới) dữ liệu tổng hợp
web/src/components/map/silence-layers.tsx      # (mới) lớp vùng im lặng, tầng hộ
web/src/components/console/household-status-form.tsx  # (mới) biểu mẫu ghi tình trạng hộ
web/src/components/console/incident-detail.tsx # hộp chọn hộ khi gắn không chắc
web/e2e/silence-map.spec.ts                    # (mới)
```

**Bố cục thực tế (cập nhật 18/12/2026, Claude, Minh chưa rà)**: F12 (T043, T046, T047) đã dựng sổ hộ trước F38, ở
`backend/src/cuunan/domain/households.py` (hợp đồng) và `backend/src/cuunan/service/households.py` (dịch vụ `HouseholdService`,
thuộc tính `CommandCenter.households`), cùng router `backend/src/cuunan/api/routes_households.py`. F38 xây tiếp trên các tệp đó
thay vì tạo gói `households/`; lưới 200 m dùng chung ở `backend/src/cuunan/geo/grid.py`. Phép kiểm của F12 "mô-đun sổ hộ không
có đường tạo sự vụ" vẫn giữ: sự vụ kiểm tra (US3) đi qua `CommandCenter`, đúng như R-03.

US3, US4, US7 và đường thẻ (cập nhật 18/12/2026, Claude, Minh chưa rà):

- `CommandCenter.create_check_incident` không tách nhánh tạo sự vụ của `step_fuse` mà dùng lại đúng các khối của nhánh đó
  (`new_incident`, `_walk` do hệ thống đi, bằng chứng vùng ngập `evidence_for_report`, `_retriage`), bỏ bước gộp trùng. Lý do:
  nhánh của `step_fuse` gắn chặt với tin nhắn (mã tin, bộ đệm trích xuất, gộp trùng), tách ra sẽ đụng nhiều kiểm thử F01, F05.
- Điểm chạm mới trong `service/center.py`: `_walk` gọi `households.on_incident_closed` khi sự vụ sang `RESOLVED` hoặc
  `REJECTED`; `step_fuse` và `set_location` gọi `households.auto_link`; `merge_incidents` gọi `households.move_links` trước
  khi đóng sự vụ bị gộp; `_view` thêm nhãn `household_check`. Gộp và tách tin chấp nhận yêu cầu không có tin gốc (sự vụ kiểm tra).
- US6: tầng vùng ở `service/silence.py` (`SilenceLayer`, thuộc tính `CommandCenter.silence`, chỉ đọc); khảo sát vùng là
  `CommandCenter.create_area_check`, cùng đường tạo `_open_check` với sự vụ kiểm tra hộ. US8: `HouseholdService.write_status`
  và `bulk_status`, điểm ở `api/routes_households.py`.
- Đường thẻ của F15: `CommandCenter.mark_household_from_card` và `card_households`, điểm `/api/cards/...` ở
  `api/routes_households.py`; mã `cards/` không nhập dịch vụ sổ hộ (kiểm bằng `test_card_mark_uses_record_status_only`).

**Quyết định cấu trúc**: gom toàn bộ logic hộ vào một gói riêng `households/`, vì đây là một vòng đời khác máy trạng thái
sự vụ (research.md R-01) và một người có thể nhận trọn. `service/center.py` chỉ thêm ba điểm chạm: thuộc tính `households`,
ghi nhật ký qua cùng khóa và đồng hồ, hết hạn trong `tick`. Sự vụ kiểm tra không có hàm tạo sự vụ riêng mà đi đường chung,
để mọi bất biến của F01 tự áp dụng. Hợp đồng ở `households/models.py`, không ở `domain/models.py` của F01.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Sổ trạng thái hộ là vòng đời riêng, không thêm trạng thái vào máy trạng thái sự vụ của F01.
- R-02 Thứ tự hàng rà soát theo #13 mục 6.1, khóa xếp tất định.
- R-03 Sự vụ kiểm tra không xuất phát từ tin nhắn: dựng yêu cầu từ hộ, đi đường tạo sự vụ chung, bỏ qua gộp trùng.
- R-04 Gắn sự vụ với hộ: chỉ khi khớp đúng một hộ, còn lại để người chọn.
- R-05 Lớp số nhà cho tầng vùng: tổng hợp ở GĐ1, lớp nhà thật chỉ khi đã kiểm giấy phép.
- R-06 Độ phủ khi vùng ngập đổi: tính theo phiên bản lớp ngập.
- R-07 Sổ hộ mẫu S1: hạt giống cố định, có hộ dựng sẵn cho kịch bản #6.
- R-08 Hết hạn áp khi đọc và ghi sự kiện trong `tick`.
- Câu hỏi chờ trả lời Q1–Q5, mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng của F01 mà F38 dùng; sáu hợp đồng mới có validator; ba bảng Postgres; tệp dữ liệu; bản ghi
  nhật ký mới (đề nghị chủ F02 thêm vào danh mục).
- **contracts/**: `household-api.md` (các điểm HTTP, vai được phép, mã lỗi, trường được trả), `check-incident.md` (dựng yêu
  cầu từ hộ hoặc ô, đường đi qua máy trạng thái, chống tạo trùng, cách nhận diện sự vụ kiểm tra).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F38 ở OFFLINE, sinh sổ hộ mẫu, thử tay trên bàn trực.
