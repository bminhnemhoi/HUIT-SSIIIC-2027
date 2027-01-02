# Nghiên cứu (Phase 0): F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Đối chiếu mã**: commit `f79e2cc`

Mỗi mục ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Bằng chứng là tệp và dòng đã đọc trực
tiếp ngày 10/12/2026; không chạy bộ kiểm thử vì máy thiếu bộ nhớ.

## R-01. Bảng chuyển tĩnh và một hàm chuyển trung tâm

- **Quyết định**: Giữ thiết kế hiện có: `ALLOWED` là `dict[IncidentState, frozenset[IncidentState]]` bất
  biến (`backend/src/cuunan/domain/state_machine.py:19-36`), mọi thay đổi đi qua `transition()` (74-97).
  Mọi kiểm tra mới (tác nhân cho `ESCALATED`, bảng tác nhân GĐ1) thêm vào `check_invariants()`, không
  rải ra các bước.
- **Lý do**: ADR-0001 chọn supervisor tất định với bàn giao có kiểu; một điểm kiểm duy nhất giúp kiểm thử
  thuộc tính chỉ cần gọi một hàm. Bảng tĩnh đọc được bằng mắt, khớp bảng 24 dòng của tài liệu kiến trúc.
- **Phương án đã cân nhắc**: thư viện máy trạng thái bên ngoài (thêm phụ thuộc, khó kiểm tác nhân theo vai
  trò); trạng thái nằm trong checkpoint của đồ thị LangGraph (trộn trạng thái nghiệp vụ với trạng thái
  thực thi, khó kiểm toán).

## R-02. Kiểm tra vùng hoạt động

- **Cập nhật (D7, PR #46, merge `756a361`)**: quyết định dưới đây bị thay. Mã đã gộp dựng một `OperatingArea` duy nhất ở
  `backend/src/cuunan/geo/area.py` từ `Settings.operating_provinces` (hợp các khung bao huyện cũ, không biên đệm),
  `Location` mang `in_area` thay vì ném lỗi, và `ExtractedRequest` tính vị trí ngoài vùng là thiếu `location`. Lý do
  chọn đánh dấu thay vì từ chối: giữ tọa độ gốc để người trực xác minh và không mất tin; không cần truyền ngữ cảnh ở
  từng nơi dựng `Location` (rủi ro đã biết của thiết kế cũ). Chi tiết ở data-model.md mục 1.1–1.3.
- **Quyết định (bản 10/12 sáng, đã thay)**:
  - Thêm giá trị bất biến `OperatingArea` trong `backend/src/cuunan/domain/models.py`: danh sách khung bao
    `(lat_min, lat_max, lon_min, lon_max)` của từng tỉnh hoạt động và biên đệm `buffer_km`. Phương thức
    `contains(lat, lon)` cộng biên đệm đổi ra độ (vĩ độ: km / 111,32; kinh độ: km / (111,32 · cos vĩ độ)).
  - `Settings` thêm `operating_bbox` (mặc định khung tỉnh Đắk Lắk sau sắp xếp: vĩ độ 12,15–13,75, kinh độ
    107,45–109,50 [Mục tiêu], lấy từ ranh giới tỉnh Đắk Lắk cũ và Phú Yên cũ; trước khi gộp mã, Vai D đối chiếu
    lại với `thanglequoc/vietnamese-provinces-database`) và `operating_buffer_km = 10` [Mục tiêu].
    `Settings.operating_area()` dựng `OperatingArea`.
  - Validator sau của `Location` và `ExtractedRequest` đọc `info.context.get("operating_area")`. Có vùng thì
    tọa độ ngoài vùng bị từ chối với thông điệp "tọa độ ngoài địa bàn hoạt động: hỏi lại người dân, không tự
    đoán"; không có ngữ cảnh thì giữ kiểm tra khung lãnh thổ như hiện nay (`models.py:92-100`).
  - Nơi dựng hợp đồng biết vùng thì dùng `Location.model_validate(data, context=ctx)`: bước định vị
    (`geo/locate.py`) và thao tác ghim của người trực (`CommandCenter.set_location()`, `center.py:570`).
  - Bước định vị không ném lỗi ra ngoài: thấy tọa độ ngoài vùng thì gạt tọa độ, giải tiếp bằng tên xã nếu
    có, không có thì `KHONG_RO`; ghi `out_of_area = true` và khoảng cách làm tròn tới km vào dữ liệu kèm của
    bản ghi `EXTRACT`, không chép lại tọa độ. Sự vụ đi tiếp `NORMALISED → NEED_INFO` như mọi tin thiếu vị
    trí, gửi mẫu `HOI_VI_TRI` (`center.py:373`).
  - Cập nhật 22/12/2026: mã chốt khác đoạn trên. Theo D7 (PR #46), tọa độ ngoài vùng được giữ với `in_area` sai,
    không bị gạt, và bản ghi `EXTRACT` không có khóa `out_of_area`; lý do "Vị trí ngoài địa bàn — cần xác minh" nằm ở
    bản ghi chuyển `NORMALISED → NEED_INFO`, không chép tọa độ. Vai A quyết ngày 22/12 không giải tiếp bằng tên xã
    (T018 đóng): tin còn tên xã cũng vào `NEED_INFO`, vị trí mang sẵn xã để người trực ghim tay.
  - Thao tác ghim của người trực với tọa độ ngoài vùng: lỗi kiểm tra Pydantic là `ValueError`, API trả 409
    với thông điệp tiếng Việt (`backend/src/cuunan/api/main.py:82-86`); sự vụ không đổi.
- **Lý do**: Lỗi giao đội cách 941,8 km [Đã đo: kiểm tra độc lập ngày 10/12/2026] đến từ việc chỉ so khung
  lãnh thổ. Ngữ cảnh kiểm tra là cơ chế chính thức của Pydantic v2, truyền tường minh theo từng lần dựng, nên
  kiểm thử đặt vùng khác nhau mà không đụng trạng thái toàn cục. Khung bao đủ cho một tỉnh ở GĐ0; đa giác
  ranh giới để GĐ1 (F08, F22) dùng lại `_in_polygon()` sẵn có ở `backend/src/cuunan/geo/coords.py:43`.
- **Phương án đã cân nhắc**:
  - Biến `ContextVar`: giá trị đặt trong `lifespan` của FastAPI không tự sang luồng xử lý yêu cầu đồng bộ,
    dễ quên đặt lại trong kiểm thử.
  - Biến toàn cục của mô-đun: kiểm thử song song đè lên nhau; khó thấy ai đang dùng vùng nào.
  - Chỉ lọc ở `geo/locate.py`: không chặn được đường ghim của người trực và đầu ra mô hình, trái AC-F01-03.
  - Rủi ro đã biết: nơi dựng `Location` mà quên truyền ngữ cảnh thì chỉ được kiểm khung lãnh thổ. Giảm rủi ro
    bằng kiểm thử luồng AC-F01-12 và ca ghim ngoài vùng ở `test_center_flow.py`; GĐ1 thêm kiểm thử tĩnh liệt kê
    mọi chỗ dựng `Location` trong `service/` và `geo/`.
- **Phối hợp**: phần gợi ý địa chỉ trực tuyến đang làm — nhánh feat/goong-geo cũng dựng `Location` từ kết
  quả của nhà cung cấp, và đã có khung bao địa bàn riêng: `AdminResolver.operating_bbox()` tính từ ranh giới
  các tỉnh cũ hợp thành địa bàn, nới 0,05°, dùng ở `GeoService._in_area()` để bỏ gợi ý ngoài địa bàn (đọc
  nhánh ngày 10/12/2026, chưa gộp). Không giữ hai định nghĩa địa bàn: nhánh nào gộp sau thì dựng
  `OperatingArea` từ nguồn của nhánh gộp trước (T016). F01 không sửa tệp nào của nhánh này. Bước định vị
  (`geo/locate.py`) thuộc F08; T018 là bản vá tối thiểu dự kiến, đã đóng không làm ngày 22/12/2026 (Vai A), vì validator theo D7 không làm mất tin.

## R-03. Kiểm thử thuộc tính không thêm phụ thuộc

- **Quyết định**: Viết bộ sinh bằng `random.Random(seed)` của thư viện chuẩn trong
  `backend/tests/test_state_machine_property.py` (mới). Hạt giống mặc định cố định, đổi được qua biến môi
  trường `CUUNAN_PROPERTY_SEED`; 1.000 chuỗi, mỗi chuỗi tối đa 30 bước [Mục tiêu]. Mỗi bước chọn ngẫu nhiên
  trạng thái đích trong toàn bộ 16 trạng thái (cả đích không hợp lệ, tỷ lệ khoảng 1/3 [Mục tiêu]), tác nhân
  ngẫu nhiên trong 7 dạng (người với từng vai trò trong 4 vai trò, người không vai trò, hệ thống, mô hình) và
  thỉnh thoảng thêm bằng chứng gọi lại. Bộ kiểm độc lập với `check_invariants()`: sau mỗi chuyển thành công
  thì kiểm I1, I2, I6 theo định nghĩa trong hiến pháp và đếm bản ghi; khi hỏng, in hạt giống, số chuỗi và
  chuỗi bước tới vi phạm đầu tiên.
- **Lý do**: hypothesis là MPL-2.0, thuộc nhóm "cần duyệt riêng" của ADR-0007; bộ sinh tự viết đủ cho không
  gian nhỏ (16 trạng thái, 7 dạng tác nhân). Kiểm độc lập (không gọi lại `check_invariants()`) mới phát hiện
  được lỗi ở chính hàm này (AC-F01-19).
- **Phương án đã cân nhắc**: hypothesis với `RuleBasedStateMachine` (thu nhỏ ca hỏng tự động, nhưng cần duyệt
  giấy phép, thêm thời gian CI); duyệt hết mọi chuỗi đến độ dài k (bùng nổ tổ hợp khi k > 6).

## R-04. Ai được vào `ESCALATED`

- **Quyết định**: GĐ0 thêm vào `check_invariants()`: đích `ESCALATED` cần `actor.is_commander`, thông điệp
  "chỉ người chỉ huy mới đề nghị cấp trên hỗ trợ". `step_propose()` không gọi `_walk(..., [S.ESCALATED], SYSTEM, ...)`
  nữa (`center.py:618-622`); với mỗi P1 trong `plan.unassigned` thì ghi một bản ghi
  `ALERT:P1_KHONG_DU_DOI` và phát sự kiện SSE `alert` loại `P1_KHONG_DU_DOI`, một lần cho mỗi sự vụ trong mỗi
  phương án (khóa `ALERT:P1_KHONG_DU_DOI:<plan_id>:<incident_id>`; tên này được đề nghị cho F03 trong góp ý duyệt PR #7).
  F01 làm cả hai phần (T009 điều kiện ở `check_invariants()`, T010 sửa `step_propose()`) trong một commit, nếu
  tách thì `step_propose()` ném `TransitionError`. Lý do F01 giữ phần sửa `step_propose()`: #13 mục 10 giao lỗi
  này cho F01 và F13; spec F03 chính (PR #7) xếp `ESCALATED` ngoài phạm vi; góp ý duyệt PR #7 (mục 1) đề nghị PR #7 dẫn
  chiếu AC-F01-10 và để phần sửa cho F01. Để ở giữa hai spec thì không ai làm. Sự vụ ở lại `TRIAGED`, nên I4 vẫn
  cảnh báo khi quá T phút. Bàn trực hiện cảnh báo bằng thông báo nổi tối thiểu ở `web/src/lib/events.tsx`;
  phần hiển thị đầy đủ trong bảng điều động thuộc F14.
  GĐ1 thêm `ESCALATED → TRIAGED` (người chỉ huy trả về hàng chờ) và `ESCALATED → RESOLVED` (người xác
  nhận an toàn), cùng thao tác và endpoint cho người chỉ huy (contracts/http-state-surface.md).
- **Cập nhật (D3, PR #46, merge `756a361`)**: phần GĐ0 đã làm đúng như trên, thông điệp lỗi mang mã I4. Nhánh sửa lỗi
  thêm luôn `ESCALATED → PROPOSED` (hệ thống) và `ESCALATED → RESOLVED` (chỉ người) ở GĐ0; Vai A giữ hai lối ra này cho
  12/12. `ESCALATED → TRIAGED` chưa có; T036 quyết ở GĐ1.
- **Lý do**: Tài liệu kiến trúc mục 5, chuyển số 19 ghi "người chỉ huy; hệ thống chỉ cảnh báo khi P1 quá
  hạn", và mục 6 dòng I4 ghi "sự vụ trong `unassigned` sinh cảnh báo". Mã hiện tại làm ngược lại, và vì
  `ESCALATED` chỉ có lối ra `ASSIGNED` nên sự vụ kẹt; `p1_overdue()` lại coi `ESCALATED` là đã xử lý
  (`state_machine.py:107`), nên cảnh báo I4 cũng tắt. Ở GĐ0 chưa có giao diện để người chỉ huy vào
  `ESCALATED`; người chỉ huy vẫn gọi cấp trên ngoài hệ thống như hiện nay, hệ thống không chặn việc đó.
- **Phương án đã cân nhắc**: giữ hệ thống tự leo thang nhưng thêm lối ra (đổi bảng chuyển trước giờ đóng
  băng, vẫn trái tài liệu kiến trúc); chuyển P1 thiếu đội sang `REVIEW` (rơi khỏi danh sách điều động).

## R-05. Giữ sàn P1 khi xếp lại

- **Quyết định**: Hàm thuần `keep_p1_floor(old: TriageDecision | None, new: TriageDecision) -> tuple[TriageDecision, bool]`
  trong `domain/state_machine.py`. Nếu `old` là P1, `new` không phải P1, và `new.decided_by` không phải
  `HUMAN`: trả về bản sao của `old` với `urgency`, `credibility`, `criteria`, `evidence_ids` lấy từ `new`,
  thêm câu "Hệ thống đề xuất hạ mức xuống {mức}, chờ người quyết." vào `rationale_vi` (cắt 800 ký tự), cờ
  `True`. Ngược lại trả về `new`, cờ `False`. `_retriage()` (`center.py:322-342`) gọi hàm này cho nhánh
  quyết định của hệ thống và ghi `kept_p1_floor` cùng `proposed` (mức hệ thống đề xuất) vào dữ liệu kèm
  của bản ghi `TRIAGE` sẵn có. Trạng thái sự vụ không đổi.
- **Lý do**: AG4 và I3: chỉ con người hạ P1. Hàm thuần kiểm thử được không cần `CommandCenter`, F11 dùng
  lại. Giữ nguyên trạng thái để P1 vẫn nằm trong danh sách điều động; chuyển sang `REVIEW` thì P1 rơi khỏi
  `step_propose()` (chỉ lấy `TRIAGED`).
- **Phương án đã cân nhắc**: gọi POL-001 trong `_retriage()` rồi bắt lỗi (dùng ngoại lệ cho luồng bình
  thường, ghi thêm bản ghi chặn mỗi lần có tin mới); đặt `abstained` để chuyển `REVIEW` (xem trên).
- **Phối hợp**: F11 (chủ: Tiến) sở hữu `triage/`; #13 mục 5 ghi lỗi tự hạ P1 cho F11. F01 làm hàm thuần và
  sửa điểm gọi trong `service/center.py` (T022, T023) để lỗi chắc chắn được sửa trước giờ đóng băng; spec F11
  tham chiếu T023, không sửa lần hai. Câu hỏi chủ sở hữu điểm gọi được ghi cho trưởng nhóm.
- **Bản đã gộp (D1, PR #46, merge `756a361`; đối chiếu ở `d2cbf13` ngày 11/12)**: hành vi theo quyết định trên, khác
  ba điểm. (a) Hàm thuần là `_hold_p1(old, computed)` ở `service/center.py` (dòng 226-246 ở `d2cbf13`), không ở lõi
  miền. (b) `_retriage()` giữ P1 cho mọi P1 cũ khi mức tính lại khác P1, kể cả P1 do người đặt (giữ cả người đã quyết
  và lý do), và cho đề nghị hạ của hệ thống đi qua cổng: POL-001 chặn, ghi một `POLICY:CHAN`. Lời gọi cổng là lớp
  chặn thứ hai theo AC-F18-06 của F18 và là nơi ghi lần chặn cùng dạng với mọi lần chặn khác; sàn P1 vẫn nằm ở
  `_retriage()` (giữ P1 dù cổng trả gì), cổng không ném ngoại lệ.
  (c) Bản ghi `TRIAGE` mang `p1_held: {"recomputed": <mức tính lại>}` thay cho `kept_p1_floor`, `proposed`. Kiểm
  thử: `test_center_flow.py::test_retriage_never_lowers_system_p1`, `test_p1_floor.py`, `test_state_machine.py::test_hold_p1_unit`.
  Tách `_hold_p1` vào lõi miền thành `keep_p1_floor()` là T020, T022 (GĐ1, không đổi hành vi).

## R-06. Trạng thái khởi đầu của sự vụ

- **Quyết định**: `Incident.state` mặc định `RECEIVED` (`models.py:200`); `new_incident()` không truyền
  `state=CLUSTERED` nữa (`fusion/dedup.py:236`); bỏ dòng `inc.state = S.RECEIVED` (`center.py:293`). Lúc tạo
  không ghi bản ghi đổi trạng thái (không có chuyển nào); bản ghi đầu tiên là `STATE:RECEIVED->NORMALISED`.
- **Lý do**: AG5 và CC-03: không gán thẳng trạng thái. Luồng hiện tại tạo ở `CLUSTERED` rồi gán lại
  `RECEIVED`, nên kết quả cuối giống nhau; sửa này không đổi chuỗi bản ghi của S1.
- **Phương án đã cân nhắc**: thêm chuyển giả "tạo → `RECEIVED`" có bản ghi (thêm một bản ghi mỗi sự vụ, đổi
  số đếm của các kiểm thử nhật ký hiện có).

## R-07. Giá trị mặc định của T (I4) — câu hỏi mở cho trưởng nhóm

- **Quyết định (Vai A chốt ngày 19/12/2026, T027)**: `p1_escalation_minutes = 30` (`backend/src/cuunan/config.py`)
  cho cả GĐ0 và GĐ1. Mọi kiểm thử đọc giá trị từ `Settings`, không ghi số cứng.
- **Lý do**: Kịch bản demo đã tập với 30 phút; đổi ngay trước giờ đóng băng làm lệch dòng thời gian cảnh báo
  khi phát lại S1. Đề án và tài liệu kiến trúc (mục 6, dòng I4) ghi mặc định 10 phút [Mục tiêu].
- **Phương án đã cân nhắc**: 10 phút ngay ở GĐ0 (cảnh báo dày khi phát lại tăng tốc); cấu hình theo xã (để
  GĐ2 cùng F33). Trưởng nhóm chốt cho GĐ1 (T027).

## R-08. Chặn gán thẳng trạng thái

- **Quyết định**: GĐ0: kiểm thử tĩnh `test_no_direct_state_assignment_outside_state_machine` duyệt cây cú pháp
  (`ast`) của mọi tệp trong `backend/src/cuunan/` và báo mọi phép gán có đích là thuộc tính `.state` ngoài
  `domain/state_machine.py`, cùng mọi lời gọi `Incident(...)` hay `model_copy(update=...)` có khóa `state`
  ngoài `domain/`. GĐ1: `Incident` từ chối gán `state` lúc chạy trừ khi đang ở trong `transition()` (cờ nội bộ
  đặt bằng trình quản lý ngữ cảnh riêng của `domain/state_machine.py`).
- **Lý do**: Kiểm thử tĩnh rẻ, chạy ngay ở GĐ0, chỉ ra đúng `center.py:293`. Khóa lúc chạy chặn cả mã mới
  viết sau này, nhưng chạm `validate_assignment` của Pydantic nên để GĐ1 có thời gian kiểm hồi quy.
- **Phương án đã cân nhắc**: chỉ dựa vào xem xét mã (không kiểm được); đổi `state` thành thuộc tính chỉ đọc
  (vỡ việc nạp lại sự vụ từ kho và lược đồ OpenAPI).

## R-09. Bảng tác nhân được phép (GĐ1)

- **Quyết định**: Hằng `ALLOWED_ACTORS: dict[tuple[IncidentState, IncidentState], frozenset[ActorRule]]`, trong đó
  `ActorRule` là cặp (loại tác nhân, vai trò hoặc "mọi vai trò"). Nội dung đúng như bảng "Trạng thái nghiệp vụ
  chạm tới" của spec và data-model.md. Tác nhân `MODEL` không có ở dòng nào. Các dòng mà luồng hiện có cho
  người làm thay hệ thống (ghim vị trí, ghi kết quả gọi lại, phân công lại) giữ cả hai loại để không vỡ luồng.
- **Lý do**: AC-F01-22; một bảng đọc được thay cho nhiều nhánh `if`.
- **Phương án đã cân nhắc**: chỉ dùng luật chính sách (F18) cho từng chuyển (trùng lặp, và hàm chuyển là
  chốt chặn cuối cùng theo hiến pháp nguyên tắc III).

## R-10. Đóng sự vụ khi gọi lại báo đã an toàn — câu hỏi mở cho trưởng nhóm

- **Quyết định tạm**: giữ luồng hiện tại ở GĐ0: kết quả gọi lại "đã an toàn" đưa sự vụ qua
  `TRIAGED → STALE → RESOLVED` do người ghi gọi lại làm (`backend/src/cuunan/service/center.py:550-559`). Sự vụ đang ở `ESCALATED` thì không có đường nào, nên GĐ1 thêm `ESCALATED → RESOLVED` (R-04). Bảng tác nhân GĐ1 cho phép người ở cả hai chuyển.
- **Lý do**: Không có chuyển trực tiếp `TRIAGED → RESOLVED` trong bảng 24 chuyển; thêm chuyển trước giờ đóng
  băng không cần thiết vì kết quả cuối và nhật ký vẫn đúng (hai bản ghi, đều mang tác nhân là người).
- **Phương án đã cân nhắc**: thêm `TRIAGED → RESOLVED` (thêm một chuyển nữa ngoài hai chuyển của R-04, cần
  sửa tài liệu kiến trúc); để GĐ1 quyết cùng R-04.

## R-11. Yêu cầu đổi hợp đồng của spec GĐ1 (F05, F19, F38)

- **Quyết định**:
  - F05 (PR #23, câu hỏi Q3, Q4): đồng ý nâng `RawMessage.text` lên 10.000 ký tự và thêm `reported_location`. Lớp
    `ReportedLocation` đặt trong `domain/models.py`, không ở gói tiếp nhận, vì `RawMessage` là hợp đồng của lõi miền và
    lõi miền không được nhập từ tầng ngoài. F01 làm phần này (T053) vì chưa việc nào của F05 nhận đổi `RawMessage`.
  - F19 (PR #10): đồng ý thêm `DOI_CHE_DO` vào `ProposedAction.action`; F19-T012 làm, F01 duyệt (T054).
  - F38 (PR #25, câu hỏi Q3): đồng ý thêm `Channel.RA_SOAT`; F38-T022 làm, F01 duyệt (T054). Loại bằng chứng "hồ sơ hộ"
    là câu hỏi cho chủ F10, F01 không trả lời thay.
- **Lý do**: mỗi thay đổi chỉ thêm giá trị hay trường tùy chọn; dữ liệu cũ và kịch bản S1 vẫn hợp lệ. Giữ việc sửa mã ở
  spec đã lên việc tránh hai người sửa cùng dòng.
- **Phương án đã cân nhắc**: F01 tự làm mọi thay đổi (trùng việc với F19-T012, F38-T022); để F05 định nghĩa
  `ReportedLocation` ở `intake/channels/base.py` (lõi miền phụ thuộc tầng tiếp nhận, ngược chiều phụ thuộc).

## R-12. Yêu cầu đổi hợp đồng của spec GĐ2+ (F29, F31, F33, F34, F35, F36)

- **Quyết định**:
  - F33 (PR #37, câu hỏi Q4): đồng ý đưa `chi_huy_tinh` vào tập vai I1, qua vị từ riêng `Actor.may_assign`. Không nới
    `Actor.is_commander`, vì vị từ đó cũng giữ quyền đề nghị cấp trên hỗ trợ (mã I4) mà F33 không xin; nới nó sẽ cho chỉ huy
    tỉnh tự leo thang lên chính mình. Đề nghị F33-T051 sửa mô tả theo hướng này.
  - F34 (PR #38, câu hỏi Q6 a): đồng ý. Thao tác ở tầng dịch vụ nhận `at` và `ledger` chỉ-từ-khóa, mặc định giữ hành vi cũ.
    F01 làm (T059) vì F34 ghi việc này cho F01 (data-model.md của F34, dòng "Tầng dịch vụ").
  - F34 (PR #38, câu hỏi Q6 b): đồng ý thêm `ASSIGNED → TRIAGED` với điều kiện I1 (người trong tập vai I1) và lý do không
    rỗng; thông điệp mang mã I1; một bản ghi `STATE:ASSIGNED->TRIAGED` có `reason`, `role`. Hàm dịch vụ `revoke_assignment()`
    bỏ đội khỏi sự vụ và trả đội về sẵn sàng khi hết việc, như nhánh đội báo không tiếp cận được đang làm. Sự vụ đã
    `EN_ROUTE` không thu hồi được; đường đó là `BLOCKED → TRIAGED` sẵn có. Xếp GĐ2+ theo F34; nếu Vai A duyệt sớm thì có
    thể vào cùng thay đổi với T036.
  - F31 (PR #36, câu hỏi Q6), F36 (PR #44, câu hỏi Q2), F35 (PR #39): đồng ý các giá trị từ vựng; việc làm mã ở F31-T033,
    F36-T020, F35-T084, F01 duyệt (T062; mối nguy của F31 tách sang T065 ngày 11/12, xem R-13). Tác nhân `partner` không có ở dòng nào của bảng tác nhân (T039 là danh sách cho
    phép), nên bị từ chối ở mọi chuyển mà không cần nhánh `if` riêng. Dữ liệu kèm của `GUI_DOI_TAC` đóng theo danh sách
    khóa của F36 research.md R-12.
  - Bốn loại hành động `GUI_TIN_DOI` (F29, PR #34), `PHAT_CAU_THOAI` (F31), `DUYET_DIEU_DONG_NGOAI_XA`,
    `XUAT_TONG_QUAN_QUOC_GIA` (F33), cùng `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` (F37, PR #51): mỗi giá trị vào
    `ProposedAction` trong cùng PR với luật đầu tiên của nó (F29-T068 POL-014, F31-T053 POL-016, F33-T052 POL-017,
    F33-T099 POL-018, F37-T094 POL-020). Người viết luật thêm giá trị, F01 duyệt (T061). Sổ mã luật của F18 ghi cùng
    cách.
- **Lý do**: giữ hàm chuyển là chốt chặn cuối (hiến pháp nguyên tắc III) và một chỗ sở hữu từ vựng, nhưng không làm lại
  việc đã giao cho spec khác.
- **Phương án đã cân nhắc**: F01 thêm trước bốn loại hành động chưa có luật (bản đầu của T061): làm kiểm thử bao phủ
  của F18 đỏ và để một loại hành động không có luật nào trong bộ luật; nới `is_commander` như F33-T051 ghi (mở cả I4); cho `chi_huy_tinh` một vị từ riêng ở cả I1 và
  I4 (F33 không xin, và cấp tỉnh không có cấp trên trong hệ thống); để F34 tự thêm tham số `at` vào từng hàm khi bọc (hai
  người sửa cùng chữ ký).

## R-13. Điểm chạm của #40 mục 4 (11/12/2026): POL-004, F31, F37, F43

- **Quyết định**:
  - F33 (PR #37, câu hỏi Q4) xin `chi_huy_tinh` ở cả I1 và POL-004. POL-004 hiện so vai riêng
    (`pol_004_dispatch_approval.py:15`), nên nếu chỉ sửa `may_assign` thì hàm chuyển và cổng chính sách sẽ lệch: chỉ huy
    tỉnh vào được `ASSIGNED` nhưng bị POL-004 chặn, hoặc ngược lại. Chọn một hằng tập vai ở lõi miền mà cả hai cùng đọc
    (T064), làm cùng F18-T059. Phạm vi tỉnh vẫn là POL-017.
  - F31 (PR #36, câu hỏi Q6): đồng ý `nguy_hiem_tinh_mang`. Tách thành việc riêng (T065) vì #40 ghi nó chặn việc bật tổng
    đài tự động trên đường dây thật; để chung trong T062 thì không thấy được việc nào chặn.
  - F37 (PR #51, câu hỏi Q1): đồng ý hai loại hành động với dữ liệu kèm đóng `{release_id, site, reason}` theo cách đã
    dùng cho `GUI_DOI_TAC` (khóa bộ nạp của POL-020 được phép, khóa khác bị từ chối), `release_id` tùy chọn trên
    `TriageDecision`, `ExtractedRequest` và ba vai quản trị mô hình (T066). `DecisionLogEntry.release_id` và `locale_pack`
    do F02-T053 thêm cùng phần băm, vì F02 giữ hàm băm của chuỗi; F01 chỉ duyệt.
  - F43 (PR #57, câu hỏi Q4, Q6): đồng ý `KICH_HOAT_GOI_VUNG` cùng PR với POL-022 (T067), `in_territory` đọc lãnh thổ do bộ
    nạp gói đặt qua `use_territory`, `domain/` không import `locale/`, giữ `in_vietnam` làm bí danh (T068), `CitizenMessage.language` mặc định `vi-VN` (T069). `PolicyVerdict.reason_code` thuộc chủ F18;
    F01 chỉ viết kiểm thử hợp đồng vì lớp nằm trong lõi miền. Hai luật tên tạm của F43 phải dùng số POL-022, POL-023:
    kiểm tra ngữ nghĩa ở T044 đòi `rule_id` dạng POL và ba chữ số.
  - F42 (PR #52): POL-021 áp trên `GUI_TIN_DAN`, không cần loại hành động mới. Theo trả lời của chủ F01 trên #52,
    `RawMessage.composed_at` (chỉ hiển thị và đối chiếu, không thay `received_at`) và `Channel.RELAY` vào hợp đồng ở
    GĐ2+ (F42-T015 làm, F01 duyệt ở T070); `companion_life_sign` không vào `RawMessage`, `ActorKind` không thêm giá trị.
- **Lý do**: mỗi điểm chạm có một việc F01 với kiểm thử hợp đồng viết trước, nên spec đề nghị biết khi nào phần của
  F01 xong; sổ đăng ký ở data-model.md mục 1.7 giữ một danh sách duy nhất.
- **Phương án đã cân nhắc**: gộp mọi điểm chạm GĐ2+ vào T061, T062 (khó thấy việc chặn F31, và hai việc đó đã 1–1,5h);
  để F43 giữ tên tạm của luật tới khi gộp (T044 sẽ từ chối); để POL-004 giữ danh sách vai riêng (hai nơi phải sửa cùng
  lúc mỗi khi thêm vai).
