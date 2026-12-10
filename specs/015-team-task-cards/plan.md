# Kế hoạch triển khai (Implementation Plan): F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Nhánh**: `spec/F15-team-task-cards` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/015-team-task-cards/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, V, VI, VIII,
XI, XII); hợp đồng sổ trạng thái hộ của F38 (PR #25); bảng quyền của F26 (PR #11); luật POL-009 của F18 (PR #19)

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Mã đã có phần lõi của luồng đội: chỉ huy duyệt thì sự vụ sang `ASSIGNED` và đội sang "đang làm nhiệm vụ"; trang hiện
trường có ba nút Nhận, Đã đưa ra an toàn, Không tiếp cận được, mỗi nút đi qua hàm chuyển trạng thái trung tâm và ghi nhật
ký; tin "đội đang trên đường" chỉ gửi khi đội bấm Nhận. Chưa có thẻ như một đối tượng riêng, chưa có "Đã tới", chưa kiểm
người bấm thuộc đúng đội, chưa có đường cho đội được giao xem số liên lạc.

GĐ0 không đổi mã chạy demo. Có ba kiểm thử khóa hành vi đã có: ba nút, không ai ngoài bàn trực thấy số, và thời điểm gửi
tin "đội đang trên đường". Việc bỏ giờ đến khỏi tin lúc giao đội do F18 làm ở GĐ0 (F18-T021, F18-T023); F15 ghi bằng
chứng.

GĐ1 làm phần còn thiếu:

- hợp đồng `TaskCard` dựng từ sự vụ, phân công, vị trí, kết quả xếp mức; sinh trong `apply_plan_decision` ngay sau khi
  `GIAO_NHIEM_VU` được phép, khóa chống lặp băm từ phương án, sự vụ và đội; cập nhật khi sự vụ đổi, thu hồi khi phân công lại;
- thao tác "Đã tới" là mốc thời gian `arrived_at` trên sự vụ, không thêm trạng thái (làm rõ 1);
- phạm vi đội lấy từ bảng quyền của F26; đội được giao xem số qua `PiiVault.reveal()`, mỗi lần xem một bản ghi (làm rõ 2);
- cổng kênh đội `TeamChannel` có bản mô phỏng ghi "mô phỏng" và bộ chuyển đổi kênh nhắn tin thật dùng bộ kết nối của F05;
- dấu "đã kiểm tra" từng nhà ghi vào sổ trạng thái hộ của F38 với nguồn `doi_danh_dau`.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho trang hiện trường

**Phụ thuộc chính (Primary Dependencies)**: FastAPI cho các điểm vào mới; Pydantic v2 cho hợp đồng `TaskCard`,
`TeamAction`; `geo/pluscode.encode` (đã có) cho Plus Code; thư viện chuẩn `hashlib` cho khóa chống lặp; Next.js +
TanStack Query (đã có) cho trang hiện trường

**Lưu trữ (Storage)**: GĐ0 không lưu gì mới. GĐ1: thẻ giữ trong kho bộ nhớ `store/memory.py` cạnh sự vụ (`store.cards`,
khóa theo `card_id`, chỉ mục theo cặp sự vụ và đội); `arrived_at` là trường mới của `Incident`; số liên lạc vẫn chỉ nằm
trong `PiiVault`; dấu "đã kiểm tra" nằm trong sổ hộ của F38. Bản ghi `CARD:*`, `TEAM:DA_TOI`, `CONTACT:XEM` nằm trong nhật
ký của F02

**Kiểm thử (Testing)**: pytest `backend/tests/`: `test_team_buttons.py`, `test_contact_visibility.py`,
`test_team_citizen_messages.py` (GĐ0); `test_task_cards.py`, `test_task_card_idempotency.py`, `test_task_card_updates.py`,
`test_team_arrived.py`, `test_team_button_errors.py`, `test_contact_assigned_team.py`, `test_team_scope_buttons.py`,
`test_team_channel.py`, `test_card_household_check.py` (GĐ1). Playwright `web/e2e/field-card.spec.ts` (mới, GĐ1). Không
dùng LLM nên không có ca promptfoo

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest; GĐ1 thí điểm một xã

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: từ lúc đội bấm nút tới lúc bàn trực thấy trạng thái mới không quá 2 giây
(SC-005) [Mục tiêu]; dựng một thẻ dưới 50 ms [Mục tiêu]; cửa sổ bỏ qua chạm đúp 3 giây [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (FR-011), thẻ không gọi mô hình ngôn ngữ; số điện thoại và địa chỉ thô không vào
nhật ký, sự kiện hay thẻ gửi qua kênh ngoài (CC-08); không thêm phụ thuộc; GĐ0 chỉ thêm kiểm thử (đóng băng mã 16:00
11/12); không đổi bảng chuyển của F01

**Quy mô/Phạm vi (Scale/Scope)**: 5 đội trong `data/reference/teams.json`; mỗi lần diễn tập dưới 50 sự vụ; một đội có tối
đa vài thẻ hiệu lực cùng lúc

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py:675-723` | `apply_plan_decision`: POL-004 cho `GIAO_NHIEM_VU`, sang `ASSIGNED`, gán `assigned_team_id`, đội "đang làm nhiệm vụ", gửi `DA_GIAO_DOI` | Chưa sinh thẻ; chỗ sinh thẻ ở T005 là ngay sau `_walk` dòng 700 |
| `backend/src/cuunan/service/center.py:707` | Gửi `DA_GIAO_DOI` kèm `eta` | Hứa giờ đến trước EN_ROUTE; F18-T023 sửa |
| `backend/src/cuunan/service/center.py:726-754` | `team_update`: ba thao tác, kiểm vai và kiểm đội của sự vụ | Không kiểm người bấm thuộc đội (`:734-739`); chưa có `da_toi` |
| `backend/src/cuunan/service/center.py:743` | Gửi `DOI_DANG_DEN` khi Nhận | Đúng thời điểm; khóa ở T021 |
| `backend/src/cuunan/service/center.py:746-750` | Không tiếp cận được: `BLOCKED` rồi `TRIAGED`, bỏ đội được giao | Ghi chú đi vào lý do của bản ghi chuyển trạng thái |
| `backend/src/cuunan/service/center.py:117` | `_TEAM_UPDATE_ROLES` | T019 thay bằng phạm vi đội của F26 |
| `backend/src/cuunan/service/views.py:10-60` | `incident_view` trả vị trí, số người, nhóm dễ tổn thương | Không có Plus Code, không có liên lạc |
| `backend/src/cuunan/domain/models.py:80-100` | `Location` có `plus_code`, `old_admin_text`, `commune_name` | Đủ trường cho thẻ |
| `backend/src/cuunan/domain/models.py:194-216` | `Incident` có `assigned_team_id`, `ticket_code` | Chưa có `arrived_at` |
| `backend/src/cuunan/domain/models.py:251-278` | `Assignment` (đội, phương tiện, `eta_minutes`, `route_ref`), `DispatchPlan` (`approver_id`) | Thời điểm duyệt lấy từ bản ghi `PLAN:DA_DUYET` của nhật ký |
| `backend/src/cuunan/geo/pluscode.py:27` | `encode(lat, lon, length=10)` | Chưa được dùng để đưa Plus Code lên giao diện |
| `backend/src/cuunan/nlp/normalize.py:107-127` | `PiiVault` với `store`, `reveal` | `reveal` chưa có nơi gọi; ghi chú ở dòng 111 đã dự kiến "đội được giao … có ghi nhật ký" |
| `backend/src/cuunan/comms/templates.py:19-20` | Mẫu `DA_GIAO_DOI`, `DOI_DANG_DEN` | Nội dung thuộc F16, luật POL-009 thuộc F18 |
| `backend/src/cuunan/api/main.py:221-222` | `POST /api/teams/{team_id}/status` | Lỗi chuyển trạng thái trả thông điệp kỹ thuật |
| `backend/src/cuunan/api/schemas.py:46-49` | `TeamUpdateIn` chỉ có `nhan`, `da_an_toan`, `khong_tiep_can` | T012 thêm `da_toi` |
| `web/src/components/console/field-view.tsx:25-30, 99-170` | Trang hiện trường: chọn đội, lọc nhiệm vụ, ba nút | Đội tự chọn ở ô chọn; chưa có thẻ, "Đã tới", "Xem số" |
| `backend/tests/test_center_flow.py:15` | `test_full_rescue_flow` | Đã khóa Nhận, Đã đưa ra an toàn, chặn cán bộ trực tự duyệt |
| `backend/tests/test_center_flow.py:52` | `test_raw_phone_never_stored_outside_vault` | Đã khóa AC-F15-13 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới: thẻ dựng bằng Pydantic đã có, khóa chống lặp bằng `hashlib`, bộ chuyển đổi kênh dùng bộ kết nối của F05 | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Thẻ chỉ sinh sau khi chỉ huy duyệt và POL-004 cho phép: `backend/tests/test_task_cards.py::test_no_card_when_blocked` (T001); tin cho người dân dùng mẫu đã duyệt: `backend/tests/test_team_citizen_messages.py::test_on_the_way_only_after_accept` (T021) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `TaskCard`, `TeamAction` strict, validator ở data-model.md mục 1 và 2 (thẻ thu hồi phải có lý do, đội trên thẻ trùng đội được giao); kiểm ở `backend/tests/test_task_cards.py` (T001) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Ba nút vẫn đi qua `_walk`; "Đã tới" không chuyển trạng thái: `backend/tests/test_team_arrived.py::test_arrived_records_time_without_state_change` (T010); GĐ0 khóa bằng `backend/tests/test_team_buttons.py::test_accept_resolve_block_paths` (T009) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | F15 không dùng LLM; chọn đội và tuyến thuộc F14 |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Thẻ sinh sau `interrupt()` của đồ thị điều động và sau POL-004; khóa chống lặp: `backend/tests/test_task_card_idempotency.py::test_rerun_keeps_one_card` (T002); kênh ngoài chỉ gửi qua cổng `TeamChannel` (T024) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi thao tác đúng một bản ghi; chạm đúp không sinh bản ghi thứ hai: `backend/tests/test_team_button_errors.py::test_double_tap_once` (T011); `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` vẫn xanh |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Thẻ lắp từ dữ liệu có sẵn, không gọi mạng; bản mô phỏng kênh ghi "mô phỏng": `backend/tests/test_team_channel.py::test_channel_down_flags_console` (T023); mọi số trong plan gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Thẻ chỉ mang `contact_ref`; số chỉ lộ qua điểm vào xem số cho đúng đội: `backend/tests/test_contact_assigned_team.py::test_old_team_loses_contact` (T016); GĐ0 khóa bằng `backend/tests/test_contact_visibility.py::test_other_team_never_sees_contact` (T015) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/pyproject.toml` và `web/package.json` không đổi danh sách phụ thuộc (bảng trên) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế từ mã của repo; khai báo AI ở T030 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận ở tasks.md có đủ 19 AC; mỗi story viết kiểm thử trước cài đặt |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Thông báo bấm sai lúc bằng tiếng Việt: `backend/tests/test_team_button_errors.py::test_wrong_state_message_vi` (T011); thẻ hiện cả địa chỉ mới và tên cũ người dân dùng (data-model.md mục 1); không hứa giờ đến khi đội chưa lên đường (T021, F18-T021) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm phụ thuộc,
không thêm trạng thái vào bảng chuyển của F01, không đưa số điện thoại vào thẻ, nhật ký hay sự kiện.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/015-team-task-cards/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1
│   └── task-card-api.md
├── checklists/
│   └── requirements.md
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/cards/__init__.py              (mới, GĐ1)
backend/src/cuunan/cards/builder.py               (mới, GĐ1) TaskCard, build_card, diff, khóa chống lặp
backend/src/cuunan/cards/channel.py               (mới, GĐ1) cổng TeamChannel, bản mô phỏng
backend/src/cuunan/cards/channel_adapter.py       (mới, GĐ1) bộ chuyển đổi kênh nhắn tin thật, mặc định tắt
backend/src/cuunan/cards/households.py            (mới, GĐ1) đánh dấu hộ qua sổ hộ của F38
backend/src/cuunan/domain/models.py               Incident.arrived_at
backend/src/cuunan/service/center.py              sinh, cập nhật, thu hồi thẻ; thao tác da_toi
backend/src/cuunan/api/main.py, api/schemas.py    điểm vào thẻ, xem số, đánh dấu hộ; thông báo lỗi tiếng Việt
backend/tests/test_team_*.py, test_task_card*.py, test_contact_*.py, test_card_household_check.py   (mới)
web/src/components/console/field-view.tsx         thẻ, "Đã tới", "Xem số", danh sách hộ, nhãn "mô phỏng"
web/e2e/field-card.spec.ts                        (mới, GĐ1)
```

**Quyết định cấu trúc**: thẻ có hợp đồng, vòng đời và kênh gửi riêng nên đặt ở gói `cards/`, tách khỏi `dispatch/` (chọn
đội và tuyến, thuộc F14) và `comms/` (tin cho người dân, thuộc F16), theo cách `docs/kien-truc/README.md` mục 2 tách mô-đun
theo trách nhiệm.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: hai câu làm rõ và giả định mặc định ("Đã tới" là mốc thời gian; số liên lạc từ GĐ1 cho đúng đội).
- R2: thẻ là đối tượng riêng hay chỉ là một góc nhìn của sự vụ.
- R3: khóa chống lặp và chỗ sinh thẻ trong luồng duyệt.
- R4: cập nhật thẻ và cách cho đội biết phần vừa đổi.
- R5: phạm vi đội và xem số liên lạc.
- R6: thời điểm gửi tin cho người dân; phần nào do F18 và F16 làm.
- R7: kênh nhắn tin cho đội ở GĐ1; bản mô phỏng.
- R8: dấu "đã kiểm tra" và sổ hộ của F38.
- R9: story nào để GĐ1 và vì sao.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `TaskCard`, `CardChange`, `TeamAction`, trường `Incident.arrived_at`, bản ghi `CARD:*`, `TEAM:DA_TOI`,
  `CONTACT:XEM`, sự kiện `card.upserted`, `card.revoked`, ánh xạ dấu hộ sang sổ hộ của F38.
- **contracts/**: `task-card-api.md` gồm danh sách thẻ của đội, thao tác đội (thêm `da_toi`), xem số, đánh dấu hộ, mã lỗi
  và thông báo tiếng Việt, cổng `TeamChannel`.
- **quickstart.md**: GĐ0 chạy ba kiểm thử khóa và luồng giao đội ở OFFLINE; GĐ1 duyệt hai đội, đọc thẻ, bấm "Đã tới", thử
  đội khác, xem số, đánh dấu hộ.
