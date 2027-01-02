# Kế hoạch triển khai (Implementation Plan): F29 — Ứng dụng hiện trường ngoại tuyến

**Nhánh**: `spec/F29-field-app-offline` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/029-field-app-offline/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M4) và mục 4.4 (đồng bộ và xung đột); luật "mỗi kết nối ra ngoài phải
có bản giả lập" ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F15 (PR #8), F10 và F12 (PR #20), F19 (PR #10), F26
(PR #11), F05 (PR #23), F18 (PR #19), F02 (PR #18)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F29 có ba phần:

1. **Ứng dụng trên máy đội** ở tuyến `/hien-truong` của `web/`: ứng dụng web cài được, có tệp kê khai và tiến trình nền riêng cho
   phạm vi này (bàn trực không đổi). Thẻ nhiệm vụ của F15 được tải trước mỗi khi có mạng và lưu trong IndexedDB; số liên lạc và địa
   chỉ chi tiết được mã hóa bằng khóa không xuất được. Mỗi lần bấm sinh một thao tác có mã riêng, số thứ tự của máy và chữ ký của
   máy, rồi xếp hàng; hàng gửi thao tác trạng thái trước, ảnh sau. Vệt vị trí chỉ ghi khi thành viên bật chia sẻ và đội có nhiệm vụ.
2. **Gói máy chủ** `backend/src/cuunan/field/`: đăng ký và thu hồi máy, kiểm chữ ký; dịch vụ đồng bộ nhận lô, chống trùng theo mã
   thao tác, đo độ lệch đồng hồ, phân loại từng thao tác theo một bảng duy nhất (áp, trùng kết quả, xung đột, từ chối) và áp thao
   tác qua `team_update` của `CommandCenter`, nên mọi chuyển trạng thái vẫn đi qua hàm chuyển trung tâm. Thêm hàng xung đột, theo
   dõi im lặng chạy trong `tick`, nhận ảnh vào sổ bằng chứng, bộ đọc SMS trạng thái và giao diện bộ nối dùng chung cho ứng dụng, SMS
   và ứng dụng nhỏ trong ứng dụng nhắn tin (bản giả lập). Router `backend/src/cuunan/api/field.py`.
3. **Bàn trực**: khung "Xung đột hiện trường" với ba cách xử lý, dòng nhắc "đội im lặng" kèm lớp vệt đội trên bản đồ, danh sách máy
   và nút "báo mất máy", nhãn kênh SMS và "mô phỏng" trên dòng thời gian sự vụ.

Hệ thống **không tự chọn bên thắng**: thao tác không hợp lệ và khác kết quả đã có thành mục xung đột cho `truc_xa` hoặc `chi_huy`
(research.md R-05). Cảnh báo im lặng chỉ nhắc gọi, không đổi trạng thái nào. F29 không dùng mô hình ngôn ngữ. Tổng: 68 việc,
cả 68 ở GĐ2+, khoảng 112 giờ; đợt 1 (thí điểm, trước mùa lũ 2027) 34 việc khoảng 58 giờ, đợt 2 (mùa lũ 2027) 34 việc khoảng 54
giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); `cryptography` để kiểm chữ ký ECDSA P-256 của máy
(mới, T008); `python-multipart` để nhận tệp ảnh (mới, T039). Phía máy chỉ dùng API sẵn có của trình duyệt, không thêm gói: tiến
trình nền và Cache Storage cho vỏ ứng dụng, IndexedDB cho thẻ và hàng thao tác, Web Crypto (ECDSA P-256 để ký, AES-GCM để mã hóa
trường liên lạc), API vị trí, phần tử chọn tệp có gợi ý máy ảnh và canvas để nén ảnh. TanStack Query (đã có) cho màn bàn trực

**Lưu trữ (Storage)**: phía máy chủ là kho trong bộ nhớ nằm trong `CommandCenter` như các kho khác; năm bảng Postgres khi F27 bật
Postgres (data-model.md mục 4). Phía máy là bốn kho IndexedDB (data-model.md mục 6). Ảnh vào kho bằng chứng của F10

**Kiểm thử (Testing)**: pytest `backend/tests/test_field_models.py`, `test_field_devices.py`, `test_field_sync.py`,
`test_field_conflicts.py`, `test_team_safety.py`, `test_field_photos.py`, `test_field_sms.py`, `test_field_contract.py`,
`test_field_chaos.py`, `backend/tests/policy/test_team_sms_reply.py` (đều mới); Playwright `web/e2e/field-offline.spec.ts`,
`field-conflicts.spec.ts`, `team-safety.spec.ts`, `field-privacy.spec.ts`, `field-install.spec.ts` (đều mới, dùng công cụ cắt mạng
và khởi động lại trình duyệt ở `web/e2e/fixtures/network.ts`); hồi quy `backend/tests/test_center_flow.py::test_full_rescue_flow`,
`backend/tests/test_api.py::test_team_status_requires_team_lead_or_commander`, `web/e2e/smoke.spec.ts`. Không cần ca promptfoo vì
F29 không dùng LLM

**Nền tảng đích (Target Platform)**: điện thoại Android tầm trung với trình duyệt nhân Chromium (đường chính); iPhone với Safari dùng
được trừ đồng bộ nền; bàn trực trên laptop của xã; máy chủ của xã hoặc nút biên của F34 khi xã OFFLINE

**Loại dự án (Project Type)**: ứng dụng web: gói `backend/src/cuunan/field/` (mới) + ứng dụng `/hien-truong` và ba khung bàn trực
trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: hàng 50 thao tác gửi hết trong ≤ 10 giây sau khi có mạng, phân vị 95 [Mục tiêu]; mở lạnh khi mất mạng ≤ 3 giây trên điện thoại tầm trung [Mục tiêu]; ảnh sau nén ≤ 1 MB, cạnh dài 1.600 điểm ảnh [Mục tiêu]

**Ràng buộc (Constraints)**: F29 không gửi tin cho người dân (tin sau thao tác của đội vẫn do F15, F16 gửi theo mẫu đã duyệt, AG3);
mọi chuyển trạng thái đi qua `team_update` và hàm chuyển trung tâm, kể cả khi áp thao tác lúc xử lý xung đột (AG5, I7); ảnh, vệt vị
trí, số liên lạc không ra API nước ngoài, nhật ký không có số thô hay tọa độ thành viên (AG6); ứng dụng chạy và lưu thao tác khi mất
mạng, nhãn "mất mạng", "chờ đồng bộ" hiện rõ (AG7); bộ nối giả lập ghi "mô phỏng" (AG8); không đổi hợp đồng của F01; tin SMS trả
lời đội đi qua bộ luật chính sách (T068)

**Quy mô/Phạm vi (Scale/Scope)**: mỗi xã khoảng 10–30 đội, mỗi đội 1–5 máy [Mục tiêu]; hàng tới 50 thao tác mỗi máy khi mất mạng
lâu; tối đa 20 ảnh chờ mỗi sự vụ

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/service/center.py:726-754` | `team_update`: ba trạng thái, kiểm đội được giao, đi qua `_walk` | Nhận thêm `action_id`, giờ bấm hiệu chỉnh, kênh (T016); lỗi "đội này không được giao" (dòng 738-739) được tầng đồng bộ phân loại trước, thành xung đột (T024) |
| `backend/src/cuunan/service/center.py:757-780` | `tick`: cảnh báo P1 quá hạn (I4), chuyển `STALE` (I5) | Gọi thêm theo dõi im lặng của đội (T033) |
| `backend/src/cuunan/service/center.py:387-397` | `_send` kiểm `self.policy.check` trước khi đưa tin vào hộp thư đi | Mẫu cho tin SMS trả lời đội qua luật mới (T068) |
| `backend/src/cuunan/api/main.py:220-222` | `POST /api/teams/{team_id}/status` | Giữ nguyên cho trang cần mạng của F15; F29 thêm router `field.py` (T015) |
| `backend/src/cuunan/api/schemas.py:46-49` | `TeamUpdateIn` với `nhan`, `da_an_toan`, `khong_tiep_can` | Nút "Đã tới" do F15 thêm; F29 dùng bốn loại của F15 |
| `backend/src/cuunan/domain/enums.py:94-95` | Loại bằng chứng `anh`, `doi_hien_truong` | Dùng cho ảnh và thao tác trùng kết quả (T024, T039) |
| `web/src/components/console/field-view.tsx:99-177` | `TaskCard`: thẻ và nút cần mạng, lỗi chỉ báo | Tách sang `web/src/components/field/task-card.tsx` dùng chung (T018) |
| `web/src/app/(console)/doi/page.tsx` | Trang "Hiện trường" trong nhóm màn bàn trực | Giữ cho bản cần mạng; ứng dụng ngoại tuyến ở `/hien-truong` (T018) |
| `web/src/components/console/incident-detail.tsx:334` | `LedgerTimeline` của chi tiết sự vụ | Thêm nhãn kênh SMS và "mô phỏng" (T054) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| cryptography | ghim khi thêm (T008) | Apache-2.0 OR BSD-3-Clause | Kiểm chữ ký ECDSA P-256 của máy đội (research.md R-06) | Chưa — T065 |
| python-multipart | ghim khi thêm (T039) | Apache-2.0 | FastAPI cần gói này để nhận tệp ảnh dạng biểu mẫu | Chưa — T065 |

Phía `web/` không thêm gói nào: tiến trình nền tự viết vài chục dòng (research.md R-01), IndexedDB và Web Crypto là API của trình
duyệt.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Thao tác của đội là quyết định của đội trưởng được giao (quyền theo F15, F26, kiểm tại giờ bấm); thao tác mâu thuẫn chỉ được áp khi `truc_xa` hoặc `chi_huy` chọn, kèm lý do (`backend/tests/test_field_conflicts.py::test_resolve_apply_goes_through_transition`, T021); thu hồi máy chỉ `chi_huy`, `quan_tri` (`backend/tests/test_field_devices.py::test_revoked_device_rejected_and_told_to_wipe`, T044) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `FieldAction`, `FieldConflict`, `TeamTrackPoint`, `TeamSilenceAlert`, `FieldDevice` có validator (data-model.md mục 2) ở `backend/src/cuunan/field/models.py`; `backend/tests/test_field_models.py::test_field_contracts_validate` (T004) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | Đồng bộ, SMS và "áp thao tác của đội" đều gọi `team_update`, vốn đi qua `_walk` và hàm chuyển trung tâm (`backend/tests/test_field_sync.py::test_offline_actions_applied_in_order_once`, T010; `backend/tests/test_field_conflicts.py::test_resolve_apply_goes_through_transition`, T021); hồi quy `backend/tests/test_center_flow.py::test_full_rescue_flow` |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F29 không dùng LLM, không chạm xếp ưu tiên hay điều động; SMS trạng thái đọc bằng cú pháp cố định, không hiểu tự do (`backend/tests/test_field_sms.py::test_sms_bad_syntax_and_stranger_change_nothing`, T050) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Khóa chống trùng là mã thao tác do máy sinh, gửi lại trả kết quả cũ (`backend/tests/test_field_sync.py::test_resend_is_idempotent`, T011); tác dụng phụ ra ngoài duy nhất của F29 là tin SMS trả lời đội, dùng mẫu cố định và đi qua luật mới (`backend/tests/policy/test_team_sms_reply.py::test_team_sms_reply_rule`, T067); tin cho người dân vẫn qua `_send` và POL-002 như hiện nay |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Bảy loại bản ghi `FIELD:*`, `TEAM:SILENT*` (data-model.md mục 5); gửi lại không thêm bản ghi (`backend/tests/test_field_sync.py::test_resend_is_idempotent`, T011); đóng nhắc ghi người gọi và kết quả (`backend/tests/test_team_safety.py::test_checked_alert_logged_and_rearmed`, T030); dòng an ninh không chứa số thô (T050) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Thao tác giữ qua mất mạng và khởi động lại (`web/e2e/field-offline.spec.ts`, T013); mở lạnh khi mất mạng (`web/e2e/field-install.spec.ts`, T055); nhãn "mất mạng", "chờ đồng bộ", "mô phỏng"; mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Ảnh không ra ngoài (`backend/tests/test_field_photos.py::test_photo_goes_to_incident_evidence_no_egress`, T036); trường liên lạc trên máy mã hóa và bị xóa khi không còn cần (`web/e2e/field-privacy.spec.ts`, T043; `backend/tests/test_field_sync.py::test_sync_response_purges_closed_and_reassigned`, T042); nhật ký không có số thô hay tọa độ thành viên |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Hai gói Apache-2.0 OR BSD-3-Clause và Apache-2.0 (bảng trên); phía web không thêm gói; `tools/check_licenses.py` trong CI (DoD của T008, T039) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã, câu chữ và kịch bản SMS tổng hợp do đội viết; công trình tham khảo không có ứng dụng hiện trường; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T065) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/029-field-app-offline/tasks.md` phủ 26/26 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Nhãn và thông báo lỗi tiếng Việt có dấu; tin SMS gửi đi không dấu, ≤ 160 ký tự theo luật SMS của F05 (contracts/sms-status.md); SMS tới nhận cả chữ có dấu, không dấu, hoa thường, khoảng trắng thừa (`backend/tests/test_field_sms.py::test_sms_status_like_button`, T049); kịch bản SMS tổng hợp có tin gõ vội (T053) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: một bảng phân loại duy nhất cho đồng bộ,
SMS và bộ nối thay thế, kiểm bằng bảng đủ mọi cặp (T019) và bộ kiểm thử hợp đồng chạy với ba kênh (T056); chữ ký của máy độc lập
với phiên đăng nhập, nên thao tác tới sau nhiều giờ vẫn kiểm được quyền tại giờ bấm (T005); tệp kê khai và tiến trình nền chỉ gắn
vào phạm vi `/hien-truong`, bàn trực không đổi (T058).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/029-field-app-offline/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-11, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, dạng trao đổi đồng bộ, bảng Postgres, nhật ký, kho trên máy
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE và bảng kết quả đo
├── contracts/
│   ├── field-api.md               # điểm HTTP, vai, mã lỗi, sự kiện SSE, thứ tự xử lý một lô
│   ├── field-action-contract.md   # giao diện bộ nối và bộ kiểm thử hợp đồng cho ba kênh
│   └── sms-status.md              # cú pháp SMS trạng thái, cách xử lý, tin trả lời
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/field/__init__.py               # (mới)
backend/src/cuunan/field/models.py                 # (mới) năm hợp đồng
backend/src/cuunan/field/store.py                  # (mới) kho trong bộ nhớ, nằm trong CommandCenter
backend/src/cuunan/field/devices.py                # (mới) đăng ký, thu hồi máy, kiểm chữ ký
backend/src/cuunan/field/sync.py                   # (mới) nhận lô, chống trùng, độ lệch đồng hồ, danh sách xóa
backend/src/cuunan/field/conflicts.py              # (mới) bảng phân loại, hàng xung đột, xử lý
backend/src/cuunan/field/tracking.py               # (mới) nhận vệt, điều kiện ghi, hạn lưu
backend/src/cuunan/field/safety.py                 # (mới) theo dõi im lặng, gọi từ tick
backend/src/cuunan/field/photos.py                 # (mới) nhận ảnh vào kho bằng chứng
backend/src/cuunan/field/sms.py                    # (mới) bộ đọc SMS trạng thái
backend/src/cuunan/field/adapters/base.py          # (mới) giao diện FieldChannel
backend/src/cuunan/field/adapters/miniapp_sim.py   # (mới) bộ giả lập ứng dụng nhỏ trong ứng dụng nhắn tin
backend/src/cuunan/policy/rules/pol_team_sms_reply.py  # (mới) luật tin trả lời đội, số do chủ F18 cấp
backend/src/cuunan/api/field.py                    # (mới) router /api/field
backend/src/cuunan/service/center.py               # team_update nhận mã thao tác, giờ bấm, kênh; tick gọi theo dõi im lặng
infra/db/schema.sql                                # năm bảng của F29
data/reference/field_sms_sim.json                  # (mới) kịch bản SMS tổng hợp cho bộ giả lập
web/public/hien-truong/manifest.webmanifest        # (mới) tệp kê khai, chỉ gắn ở layout /hien-truong
web/public/sw-hien-truong.js                       # (mới) tiến trình nền, phạm vi /hien-truong
web/src/app/(field)/hien-truong/layout.tsx         # (mới) gắn tệp kê khai, đăng ký tiến trình nền, bố cục di động
web/src/app/(field)/hien-truong/page.tsx           # (mới) danh sách thẻ, bốn nút, nhãn chế độ
web/src/lib/field/                                 # (mới) store.ts, queue.ts, tracking.ts, photos.ts, update.ts
web/src/components/field/task-card.tsx             # (mới) tách từ console/field-view.tsx, dùng chung
web/src/components/console/field-conflicts.tsx     # (mới) khung "Xung đột hiện trường"
web/src/components/console/team-safety.tsx         # (mới) dòng nhắc "đội im lặng", lớp vệt đội
web/src/components/console/field-devices.tsx       # (mới) danh sách máy, "báo mất máy"
web/src/components/console/incident-detail.tsx     # nhãn kênh SMS và "mô phỏng" trên dòng thời gian
web/e2e/fixtures/network.ts                        # (mới) cắt, bật mạng, khởi động lại trình duyệt, lệch đồng hồ
web/e2e/field-*.spec.ts, web/e2e/team-safety.spec.ts  # (mới) năm tệp kiểm thử đầu–cuối
```

**Quyết định cấu trúc**: gói `field/` riêng để `center.py` không phình thêm và để một người nhận trọn phần máy chủ; điểm chạm vào
`CommandCenter` chỉ là `team_update` (T016) và `tick` (T033). Ứng dụng hiện trường là nhóm tuyến `(field)` riêng, không dùng
thanh trên của bàn trực, có tệp kê khai và tiến trình nền riêng, nên cài ứng dụng không biến cả bàn trực thành ứng dụng cài được
và lỗi của tiến trình nền không ảnh hưởng bàn trực. Đường dẫn khớp danh mục (`docs/FEATURES.md` mục 3: tuyến `/hien-truong`,
`backend/src/cuunan/field/`). Chỗ chạm tệp của tính năng khác (`TaskCard` của F15, chi tiết sự vụ của F12, bộ luật của F18) là điểm
nối nhỏ có việc riêng.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Ứng dụng web cài được là đường chính; ứng dụng nhỏ trong ứng dụng nhắn tin là bộ nối thay thế; loại ứng dụng gốc.
- R-02 Vỏ ứng dụng lưu theo phiên bản, dữ liệu trong IndexedDB; tệp kê khai tĩnh và tiến trình nền chỉ cho phạm vi `/hien-truong`;
  phép thử T002.
- R-03 Mã thao tác và số thứ tự do máy sinh; máy chủ giữ bảng mã đã thấy.
- R-04 Hai mốc giờ, độ lệch đồng hồ đo lúc đồng bộ, cờ "đồng hồ máy không tin được".
- R-05 Bảng phân loại: áp, trùng kết quả, xung đột, từ chối; thao tác sau của cùng sự vụ dừng theo xung đột.
- R-06 Cặp khóa không xuất được trên máy, chữ ký từng thao tác, kiểm quyền tại giờ bấm, thu hồi.
- R-07 Vệt vị trí khi ứng dụng mở; giới hạn của trình duyệt ghi rõ; cảnh báo im lặng chỉ nhắc gọi.
- R-08 Ảnh nén trên máy, bỏ siêu dữ liệu gốc, gửi sau thao tác.
- R-09 SMS cú pháp cố định, chỉ từ số đã đăng ký, mã thao tác từ băm.
- R-10 Mã hóa trường liên lạc bằng khóa không xuất được; giới hạn trung thực.
- R-11 Nâng cấp chỉ kích hoạt khi hàng rỗng hoặc đã chuyển lược đồ.
- Năm câu hỏi chờ trả lời (ngưỡng im lặng, hạn lưu vệt, số SMS và nhà cung cấp, đời máy của đội, tài khoản chính thức), mỗi câu kèm
  giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F29 dùng (`Incident`, `Assignment`, `EvidenceItem`, `DecisionLogEntry`, thẻ nhiệm vụ của F15);
  năm hợp đồng mới có validator; dạng trao đổi của đồng bộ; năm bảng Postgres; bảy bản ghi nhật ký `FIELD:*`, `TEAM:SILENT*` (đề
  nghị chủ F02 thêm vào danh mục); bốn kho IndexedDB.
- **contracts/**: `field-api.md` (điểm HTTP, vai, mã lỗi, sự kiện SSE, thứ tự xử lý một lô), `field-action-contract.md` (giao diện
  bộ nối, bộ kiểm thử hợp đồng cho ba kênh), `sms-status.md` (cú pháp, bảng xử lý, tin trả lời).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F29 ở OFFLINE, thử tay ứng dụng khi cắt mạng, xung đột, an toàn đội,
  ảnh, xóa dữ liệu, SMS giả lập, và bảng kết quả đo trên điện thoại thật.
