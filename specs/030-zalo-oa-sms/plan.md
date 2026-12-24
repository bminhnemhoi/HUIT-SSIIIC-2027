# Kế hoạch triển khai (Implementation Plan): F30 — Zalo OA, mẫu tin chủ động, Mini App, SMS hai chiều

**Nhánh**: `spec/F30-zalo-oa-sms` | **Ngày**: 2026-12-11 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/030-zalo-oa-sms/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mục 3.3 (M2, hạn mức và giá kênh) và rủi ro R4; luật "mỗi kết nối ra ngoài phải có bản
giả lập" ở `docs/tong-the/02-kien-truc.md` mục 8 (PR #22); spec F05 (PR #23), F16 (PR #24), F18 (PR #19), F02 (PR #18), F12 (PR #20),
F26 (PR #11), F19 (PR #10), F29 (PR #34), F32 (PR #26)

**Đối chiếu mã**: commit `dace1a6` ngày 11/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F30 nối ba kênh thật vào hai đường đã có của GĐ1: tin vào đi qua `accept` của cổng tiếp nhận F05, tin ra đi qua hàng tin ra của F16.
Có bốn phần:

1. **Nhận tin kiểu đẩy** ở `backend/src/cuunan/intake/channels/`: giao diện `PushChannelAdapter` (`verify`, `parse`) đặt cạnh bộ nối
   kiểu kéo của F05; một điểm nhận chung `POST /api/webhooks/{channel}` đọc thân thô, kiểm chữ ký và mốc thời gian, rồi gọi `accept`
   với khóa idempotency là mã tin của nhà cung cấp; lưu xong mới trả lời, xử lý ở tiến trình nền của F05. Ứng dụng nhỏ có điểm riêng
   `POST /api/channels/miniapp/report`, giải mã vị trí ở máy chủ, gắn vào phiếu cũ chỉ khi có mã ghim dùng một lần.
2. **Gửi tin** ở `backend/src/cuunan/comms/`: bộ chọn tuyến (tin trong cửa sổ 48 giờ, mẫu ZBS đã duyệt, SMS, gọi lại, chờ khung giờ)
   ghi tuyến và lý do; danh mục mẫu ZBS có vòng đời và liên kết tới phiên bản câu chữ của F16; luật tuyến ZBS mới (số do chủ F18 cấp)
   chặn mẫu chưa duyệt hay lệch phiên bản; hàng gửi của F16 thêm thùng thẻ theo kênh, lấy tin theo mức ưu tiên hiện tại của sự vụ và
   thay tin lỗi thời trước khi gửi.
3. **Bản giả lập và bộ kiểm thử hợp đồng** cho cả ba kênh: bản giả lập không mở kết nối mạng, mang nhãn "mô phỏng"; bản thật chỉ bật
   bằng cấu hình khi báo cáo kiểm thử hợp đồng đạt mọi ca và trùng mã commit đang chạy. Sức khỏe kênh (khóa truy cập, mất kết nối,
   xoay khóa có hạn chuyển giao) và rơi về SMS cho sự vụ P1.
4. **Bàn trực và ứng dụng nhỏ**: khung "Kênh" (sức khỏe, độ dài hàng, thời gian chờ), khung "Mẫu tin chủ động", nhãn kênh và "mô
   phỏng" trên hàng đợi sự vụ và hộp thư đi; gói `web/miniapp/` riêng với màn mục đích trước khi xin vị trí.

F30 không dùng mô hình ngôn ngữ và không đổi trạng thái sự vụ nào. Tổng: 78 việc, cả 78 ở GĐ2+, khoảng 115 giờ; đợt 1 (làm trên bản
giả lập, trước khi có tài khoản) 41 việc khoảng 60 giờ, đợt 2 (khi có tài khoản, mẫu và ứng dụng nhỏ được duyệt) 37 việc khoảng 55
giờ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`); gói ứng dụng nhỏ
`web/miniapp/` dùng React và công cụ dựng của nền tảng

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, `httpx` (đã có, `backend/pyproject.toml:14`) để gọi nhà cung cấp;
`hmac` và `hashlib` của thư viện chuẩn để kiểm chữ ký. `backend/` không thêm gói. `web/miniapp/` thêm `zmp-sdk` (MIT) và công cụ dựng
của nền tảng (T040). TanStack Query (đã có) cho khung bàn trực

**Lưu trữ (Storage)**: kho trong bộ nhớ cạnh kho của F05 và F16 ở GĐ2 bản demo; năm bảng Postgres và ba cột thêm vào `citizen_outbox`
khi F27 bật Postgres (data-model.md mục 3). Khóa bí mật ở biến môi trường `CUUNAN_*` hoặc kho bí mật, không bao giờ trong cơ sở dữ
liệu hay nhật ký

**Kiểm thử (Testing)**: pytest `backend/tests/test_channel_models.py`, `test_channel_contract.py`, `test_zalo_oa_inbound.py`,
`test_send_routing.py`, `test_zbs_catalog.py`, `test_miniapp_location.py`, `test_sms_twoway.py`, `test_channel_toggle.py`,
`test_send_queue.py`, `test_channel_health.py`, `test_webhook_load.py`, `backend/tests/policy/test_zbs_route.py` (đều mới);
Playwright `web/e2e/channels.spec.ts`, `web/e2e/miniapp.spec.ts` (mới); hồi quy `backend/tests/test_api.py`,
`backend/tests/policy/` (POL-002), `web/e2e/smoke.spec.ts`. Bộ kiểm thử hợp đồng chạy với bản thật đánh dấu `real`, không chạy trong
CI thường. Không cần ca promptfoo vì F30 không dùng LLM

**Nền tảng đích (Target Platform)**: máy chủ của xã hoặc tỉnh nhận webhook qua HTTPS công khai; người dân dùng ứng dụng nhắn tin trên
điện thoại và SMS trên máy cơ bản; bàn trực trên laptop của xã

**Loại dự án (Project Type)**: ứng dụng web: mở rộng `backend/src/cuunan/intake/channels/` và `backend/src/cuunan/comms/` (F05, F16
tạo ở GĐ1), router `api/webhooks.py` và `api/channels.py` (mới); khung bàn trực trên `web/`; gói `web/miniapp/` (mới)

**Mục tiêu hiệu năng (Performance Goals)**: điểm nhận trả lời ≤ 2 giây ở phân vị 95 với 100 sự kiện mỗi giây [Mục tiêu]; mã phiếu
tới người gửi SMS ≤ 60 giây ở phân vị 95 [Mục tiêu]; đợt 2.000 tin có giới hạn tốc độ không bỏ tin nào [Mục tiêu]

**Ràng buộc (Constraints)**: tin chủ động chỉ dùng mẫu đã duyệt ở F16 và mẫu ZBS đã duyệt khớp phiên bản, qua bộ luật chính sách (AG3);
số điện thoại và mã người dùng chỉ ở kho liên lạc, nhật ký chỉ có băm, khóa bí mật không lộ (AG6); OFFLINE thì kênh ngoài dừng, tin ra
nằm ở "chờ gửi", bản giả lập chạy không cần mạng (AG7); bản giả lập ghi "mô phỏng", ngưỡng và hạn mức gắn [Mục tiêu] (AG8); không đổi
enum kênh của F01 (ứng dụng nhỏ mang kênh `zalo`, nguồn trong `source_ref`); không bỏ tin vì quá giới hạn

**Quy mô/Phạm vi (Scale/Scope)**: một tài khoản chính thức và một đầu số SMS cho mỗi tỉnh thí điểm; hạn mức tài khoản chính thức
khoảng 2.000 yêu cầu mỗi phút, gói thấp hơn khoảng 100 [Mục tiêu, đề án mục 3.3]; đợt cao điểm vài nghìn tin trong một giờ

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/api/main.py:138-143` | `POST /api/messages`: đường nhận tin duy nhất hiện nay | Không kiểm chữ ký, không khóa idempotency; F05 thêm `accept` ở GĐ1, F30 thêm `api/webhooks.py` gọi `accept` (T009) |
| `backend/src/cuunan/service/center.py:203` | `ingest` | F05 bọc bằng `accept` có khóa idempotency; F30 không gọi thẳng `ingest` |
| `backend/src/cuunan/service/center.py:377-408` | `_send`: kiểm POL-002 rồi thêm vào hộp thư đi | F16 thay bằng hàng tin ra bền; F30 thêm tuyến và hạn mức vào tiến trình gửi của F16 (T028, T062) |
| `backend/src/cuunan/comms/templates.py:16-23` | Sáu mẫu tin đã duyệt, chỉ có câu chữ | F16 thêm phiên bản và trường `sms`; F30 liên kết mẫu ZBS tới (mã, phiên bản) của F16 (T026) |
| `backend/src/cuunan/policy/rules/pol_002_citizen_template.py:13-28` | POL-002 kiểm mã mẫu và dòng "tin tự động" | Không biết tuyến gửi; luật tuyến ZBS mới bổ sung, không sửa POL-002 (T029) |
| `backend/src/cuunan/store/memory.py:32` | `outbox` là danh sách trong bộ nhớ | Không thử lại, không hạn mức; F16 thay ở GĐ1 |
| `backend/src/cuunan/domain/enums.py:8-14` | Enum `Channel` có `zalo`, `sms` | Giữ nguyên; ứng dụng nhỏ dùng `zalo` |
| `backend/src/cuunan/api/main.py:242-244` | `GET /api/outbox` cho bàn trực | Thêm nhãn "mô phỏng" và tuyến (T055) |
| `backend/src/cuunan/config.py:33-35` | `Settings` với tiền tố `CUUNAN_` | Thêm chế độ kênh, hạn mức, khóa bí mật dạng bí mật (T008) |
| `web/tsconfig.json:25-33` | `include` gồm mọi `**/*.ts`, `**/*.tsx` | Phải loại `miniapp` để kiểm kiểu của web chính không đọc gói ứng dụng nhỏ (T040) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| zmp-sdk (chỉ `web/miniapp/`) | 2.54.0, ghim khi thêm (T040) | MIT | Gọi `getLocation` và giao diện của nền tảng ứng dụng nhỏ (research.md R-07, R-12) | Chưa — T075 |
| Công cụ dựng và công cụ dòng lệnh của nền tảng (chỉ `web/miniapp/`) | ghim khi thêm (T040) | kiểm khi thêm, phải thuộc nhóm cho phép | Dựng và đóng gói ứng dụng nhỏ | Chưa — T075 |

`backend/` không thêm gói: gọi nhà cung cấp bằng `httpx` đã có, kiểm chữ ký bằng thư viện chuẩn (research.md R-12).

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Tin gửi cho người dân chỉ dùng mẫu đã duyệt ở F16 và mẫu ZBS đã duyệt khớp phiên bản (`backend/tests/test_send_routing.py::test_outside_window_only_approved_zbs`, T020); bật kênh thật, xoay khóa chỉ `quan_tri`, kèm điều kiện báo cáo kiểm thử đạt (`backend/tests/test_channel_toggle.py::test_real_channel_requires_passing_contract_report`, T052) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `InboundEvent`, `ConversationWindow`, `ZbsTemplate`, `PinLink`, `ChannelHealth`, `SendRoute` có validator (data-model.md mục 2) ở `backend/src/cuunan/intake/channels/models.py`; `backend/tests/test_channel_models.py::test_channel_contracts_validate` (T004) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F30 không chuyển trạng thái sự vụ nào; tin vào đi qua `accept` của F05 rồi máy trạng thái như mọi kênh; vòng đời mẫu ZBS chỉ đổi qua hàm của danh mục (`backend/tests/test_zbs_catalog.py::test_rejected_or_revoked_template`, T024) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F30 không dùng LLM; bộ chọn tuyến là bảng quy tắc cố định (research.md R-05); hàng gửi đọc mức ưu tiên do F07 quyết, không tự xếp (`backend/tests/test_send_queue.py::test_rate_limited_burst_no_drop_p1_first`, T058) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Mọi tin ra qua `self.policy.check` với POL-002 và luật tuyến ZBS mới (`backend/tests/policy/test_zbs_route.py::test_zbs_route_requires_approved_matching_version`, T023); khóa idempotency là mã tin của nhà cung cấp (`backend/tests/test_zalo_oa_inbound.py::test_redelivery_one_message_one_ticket`, T011; `backend/tests/test_sms_twoway.py::test_sms_redelivery_one_message`, T044); tin ra dùng mẫu đã duyệt nên không cần `interrupt()` (AG3) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Chín loại bản ghi `CHANNEL:*`, `ZBS:*`, `PIN:USED` (data-model.md mục 5); mỗi lần chọn tuyến một `CHANNEL:ROUTE` (T028); gửi lại không thêm tin gốc (T011); tin lỗi thời có `CHANNEL:SUPERSEDED` (`backend/tests/test_send_queue.py::test_superseded_message_not_sent`, T059) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Ba bản giả lập không mở kết nối, tin ra mang nhãn "mô phỏng" (`backend/tests/test_channel_contract.py::test_simulators_no_network_and_labelled`, T053); đầu–cuối ba kênh giả lập (`web/e2e/channels.spec.ts`, T051); mọi ngưỡng, hạn mức gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Số và mã người dùng chỉ tới nhà cung cấp trong nước theo thỏa thuận xử lý dữ liệu (Q4, F28); nhật ký chỉ có băm, không khóa bí mật (`backend/tests/test_zalo_oa_inbound.py::test_bad_signature_rejected_and_logged`, T010; `backend/tests/test_channel_health.py::test_secret_rotation_grace_and_no_leak`, T066); `PIN:USED` không có tọa độ (T033) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/` không thêm gói; `web/miniapp/` thêm `zmp-sdk` MIT, công cụ dựng kiểm giấy phép khi thêm (bảng trên); `tools/check_licenses.py` trong CI (DoD của T040) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có kênh nhắn tin nội địa hay SMS; mã, câu chữ, sự kiện giả lập do đội viết; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T075) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/030-zalo-oa-sms/tasks.md` phủ 28/28 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Giao diện bàn trực và ứng dụng nhỏ tiếng Việt có dấu; tin SMS gửi đi không dấu, ≤ 160 ký tự theo luật SMS của F05 (`backend/tests/test_sms_twoway.py::test_sms_reply_unaccented_160`, T045); SMS tới nhận tin tự do không theo cú pháp, có dấu hay không dấu (`backend/tests/test_sms_twoway.py::test_free_text_sms_still_intaken`, T043); sự kiện giả lập có tin gõ vội, SMS chia phần (T003) |

**Kiểm lại sau Phase 1**: 11/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: một điểm nhận chung đọc thân thô cho mọi kênh
kiểu đẩy, nên kiểm chữ ký, idempotency và "lưu trước, trả lời sau" chỉ viết một lần (T009, T016); một bộ chọn tuyến duy nhất ghi lý do,
nên không tin nào rơi mà không ai thấy (T028); bản thật và bản giả lập qua cùng một bộ kiểm thử, và cổng bật kênh đọc báo cáo của bộ
kiểm thử đó (T005, T054).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/030-zalo-oa-sms/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-12, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, trường thêm vào hàng tin ra, bảng Postgres, vòng đời mẫu ZBS, nhật ký, tệp dữ liệu
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE trên bản giả lập và bảng kết quả đo
├── contracts/
│   ├── inbound-endpoints.md   # điểm nhận webhook và ứng dụng nhỏ, thứ tự xử lý, mã lỗi
│   ├── channel-contract.md    # giao diện bộ nối kiểu đẩy, bộ kiểm thử hợp đồng chung, báo cáo của bản thật
│   └── send-routing.md        # bộ chọn tuyến, hàng gửi theo hạn mức, sức khỏe kênh, điểm cho bàn trực
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/intake/channels/models.py          # (mới) sáu hợp đồng
backend/src/cuunan/intake/channels/push.py            # (mới) PushChannelAdapter, LocationResolver, sổ đăng ký kênh
backend/src/cuunan/intake/channels/zalo_oa.py         # (mới) bộ nối nhận của tài khoản chính thức
backend/src/cuunan/intake/channels/fake_zalo_oa.py    # (mới) bản giả lập tài khoản chính thức
backend/src/cuunan/intake/channels/zalo_miniapp.py    # (mới) điểm nhận và bộ giải vị trí của ứng dụng nhỏ, bản thật và giả lập
backend/src/cuunan/intake/channels/pin_links.py       # (mới) mã ghim dùng một lần
backend/src/cuunan/intake/channels/sms_twoway.py      # (mới) bộ nối SMS hai chiều, ghép phần, thứ tự đọc trên số chung
backend/src/cuunan/intake/channels/fake_sms.py        # bản giả lập SMS của F05: thêm độ trễ, gửi lại, chia phần, chỉ nhận số tổng hợp
backend/src/cuunan/intake/channels/health.py          # (mới) sức khỏe kênh, làm mới khóa truy cập
backend/src/cuunan/comms/window.py                    # (mới) cửa sổ trả lời 48 giờ
backend/src/cuunan/comms/routing.py                   # (mới) bộ chọn tuyến
backend/src/cuunan/comms/zbs_catalog.py               # (mới) danh mục mẫu ZBS, đồng bộ trạng thái
backend/src/cuunan/comms/outbound.py                  # hàng tin ra của F16: thùng thẻ theo kênh, lấy theo ưu tiên, thay tin lỗi thời
backend/src/cuunan/comms/channels/zalo_oa_send.py     # (mới) gửi tin trong cửa sổ và mẫu ZBS, nút "Ghim vị trí"
backend/src/cuunan/comms/channels/sms_send.py         # (mới) gửi SMS theo trường sms của mẫu F16
backend/src/cuunan/policy/rules/pol_zbs_route.py      # (mới) luật tuyến ZBS, số do chủ F18 cấp
backend/src/cuunan/api/webhooks.py                    # (mới) POST /api/webhooks/{channel}
backend/src/cuunan/api/channels.py                    # (mới) sức khỏe, bật tắt, xoay khóa, danh mục mẫu ZBS, ứng dụng nhỏ
backend/src/cuunan/config.py                          # chế độ kênh, hạn mức, khóa bí mật
infra/db/schema.sql                                   # năm bảng của F30, ba cột thêm vào citizen_outbox
infra/channels/                                       # (mới) báo cáo kiểm thử hợp đồng của bản thật
data/reference/zbs-mau.toml                           # (mới) danh mục mẫu ZBS ban đầu
data/reference/channel_sim.json                       # (mới) sự kiện tổng hợp cho ba bản giả lập
web/src/components/console/channel-health.tsx         # (mới) khung "Kênh"
web/src/components/console/zbs-templates.tsx          # (mới) khung "Mẫu tin chủ động"
web/src/components/console/channel-badge.tsx          # (mới) nhãn kênh và "mô phỏng"
web/miniapp/                                          # (mới) gói ứng dụng nhỏ riêng
web/e2e/channels.spec.ts, web/e2e/miniapp.spec.ts     # (mới)
```

**Quyết định cấu trúc**: phần nhận nằm trong `intake/channels/` của F05, phần gửi trong `comms/` của F16, để mỗi kênh thật chỉ là một
bộ nối cắm vào đường đã có, không có đường tin thứ hai. Điểm chạm vào mã của F05 và F16 là `accept`, `ChannelAdapter`, bản giả lập SMS,
`OutboundItem` và tiến trình gửi; mỗi chỗ có việc riêng và cùng chủ spec. Ứng dụng nhỏ là gói riêng `web/miniapp/` vì nền tảng ứng
dụng nhỏ có công cụ dựng riêng; loại khỏi kiểm kiểu và kiểm mã của web chính (T040). Đường dẫn khớp danh mục (`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Bộ nối kiểu đẩy đặt cạnh bộ nối kiểu kéo của F05, một điểm nhận chung đọc thân thô.
- R-02 Kiểm chữ ký bằng so sánh thời gian hằng, cửa sổ thời gian ±5 phút, khóa trước trong hạn chuyển giao; công thức xác nhận ở T002.
- R-03 Lưu trước, trả lời ngay, xử lý ở tiến trình nền; 503 khi không lưu được.
- R-04 Cửa sổ trả lời 48 giờ có biên an toàn 30 phút.
- R-05 Bộ chọn tuyến: trong cửa sổ, mẫu ZBS đã duyệt, SMS, gọi lại, chờ khung giờ; mỗi lần chọn ghi lý do.
- R-06 Danh mục mẫu ZBS có vòng đời, liên kết tới (mã, phiên bản) của F16; luật tuyến ZBS qua bộ luật chính sách.
- R-07 Ứng dụng nhỏ: màn mục đích trước khi xin quyền, giải vị trí ở máy chủ, mã ghim dùng một lần; không đổi enum kênh.
- R-08 SMS hai chiều: mọi tin vào cổng, bộ đọc `TT` của F29 đọc trước trên số chung, ghép tin chia phần.
- R-09 Hàng gửi theo hạn mức, lấy theo mức ưu tiên hiện tại, thay tin lỗi thời, không bao giờ bỏ tin vì quá giới hạn.
- R-10 Sức khỏe kênh, làm mới khóa truy cập chủ động, rơi về SMS cho sự vụ P1 sau 5 phút.
- R-11 Bật kênh thật bằng cấu hình, chỉ khi báo cáo kiểm thử hợp đồng đạt và trùng mã commit.
- R-12 Giấy phép: `backend/` không thêm gói; `web/miniapp/` thêm `zmp-sdk` MIT.
- Sáu câu hỏi chờ trả lời (gói và hạn mức, tài khoản của bot GĐ1, cửa sổ và khung giờ của mẫu ZBS, nhà cung cấp SMS và thỏa thuận xử
  lý dữ liệu, công thức chữ ký, điều kiện duyệt ứng dụng nhỏ), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F30 dùng (`RawMessage`, `ChannelUpdate` và `accept` của F05, `CitizenMessage` và `OutboundItem`
  của F16, `ProposedAction`, `PolicyVerdict`, `DecisionLogEntry`); sáu hợp đồng mới có validator; ba trường thêm vào `OutboundItem` của
  F16; năm bảng Postgres; vòng đời mẫu ZBS; chín bản ghi nhật ký `CHANNEL:*`, `ZBS:*`, `PIN:USED` (đề nghị chủ F02 thêm vào danh mục);
  bốn tệp dữ liệu.
- **contracts/**: `inbound-endpoints.md` (điểm nhận webhook và ứng dụng nhỏ, thứ tự xử lý, mã lỗi), `channel-contract.md` (giao diện
  bộ nối, bộ kiểm thử hợp đồng chung, báo cáo của bản thật), `send-routing.md` (mã lý do tuyến, hàng gửi theo hạn mức, sức khỏe kênh,
  điểm cho bàn trực, sự kiện SSE).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F30 ở OFFLINE, thử tay ba kênh trên bản giả lập (tin vào, gửi lại,
  chữ ký sai, tuyến gửi ngoài cửa sổ, ghim vị trí, SMS, đợt tin bị giới hạn tốc độ, kênh mất kết nối), và bảng kết quả đo.
