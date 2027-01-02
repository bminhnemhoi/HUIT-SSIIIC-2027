# Kế hoạch triển khai (Implementation Plan): F26 — Xác thực và phân quyền theo vai trò

**Nhánh**: `spec/F26-auth-rbac` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/026-auth-rbac/spec.md`; hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, V, VI, VII, VIII,
XI, XII); ADR-0006 (chạy ngoại tuyến); bảng vai của F01, F02, F18 và hợp đồng điểm vào của F32, F38, F40

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

Mã có danh tính demo: hai tiêu đề `X-Actor-Id`, `X-Actor-Role` do người gọi tự khai, không có xác thực. Thao tác ghi đòi
danh tính, nhưng chỉ hai chỗ kiểm vai cụ thể: duyệt điều động (POL-004, chỉ `chi_huy`) và cập nhật đội
(`_TEAM_UPDATE_ROLES`). Các điểm đọc và điều khiển phát lại không đòi danh tính. `quan_tri` không có quyền riêng.

GĐ0 không đổi mã chạy demo. Có hai kiểm thử khóa: các ô đã đúng của ma trận, và quét nhật ký để chắc thao tác của người
không mang tác nhân `system`. Ô hạ P1 và bác bỏ do F18 sửa ở GĐ0 (POL-001, POL-005 chỉ cho `truc_xa`, `chi_huy`).

GĐ1 làm phần còn thiếu:

- bảng quyền duy nhất `PERMISSIONS` ở `backend/src/cuunan/auth/permissions.py` và phụ thuộc `require(op)` cho mọi điểm vào
  ngoài danh sách công khai; lần từ chối ghi `AUTH:TU_CHOI`;
- một kiểm thử duyệt mọi điểm vào của ứng dụng để không điểm nào lọt;
- lọc theo đội cho `doi_truong`, theo xã cho mọi người dùng;
- đăng nhập bằng tệp tài khoản cục bộ, mật khẩu băm scrypt, phiên ký HMAC trong cookie (thư viện chuẩn, chạy OFFLINE),
  khóa tạm khi sai nhiều lần, xác thực lại khi duyệt điều động.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript (`web/`) cho ô chọn danh tính và trang đăng
nhập

**Phụ thuộc chính (Primary Dependencies)**: FastAPI (phụ thuộc `Depends` cho `require(op)`, `CORSMiddleware`); Pydantic v2
cho hợp đồng tài khoản và phiên; thư viện chuẩn `hashlib.scrypt`, `hmac`, `secrets`, `json` cho mật khẩu và phiên;
Next.js + TanStack Query (đã có) cho trang đăng nhập

**Lưu trữ (Storage)**: GĐ0 không lưu gì mới. GĐ1: tệp tài khoản `<state_dir>/accounts.json` (mới, ngoài kho mã, chỉ chứa
mã băm); bộ đếm đăng nhập sai và mã xác thực lại giữ trong bộ nhớ; phiên nằm trong cookie đã ký, máy chủ không lưu.
Bản ghi từ chối, xác thực lại và cấp tài khoản nằm trong nhật ký của F02

**Kiểm thử (Testing)**: pytest `backend/tests/`: `test_rbac_matrix_gd0.py`, `test_ledger_actors.py` (GĐ0);
`test_rbac_matrix.py`, `test_rbac_routes.py`, `test_rbac_public.py`, `test_rbac_team_scope.py`, `test_rbac_admin.py`,
`test_auth_login.py`, `test_auth_scope.py`, `test_auth_reauth.py` (GĐ1). Playwright `web/e2e/identity.spec.ts`,
`web/e2e/login.spec.ts` (mới, GĐ1). Không dùng LLM nên không có ca promptfoo

**Nền tảng đích (Target Platform)**: laptop demo Windows 11 chạy OFFLINE; CI ubuntu-latest; GĐ1 thí điểm một xã trên một
máy chủ cục bộ

**Loại dự án (Project Type)**: ứng dụng web gồm backend `backend/src/cuunan/` và bàn trực `web/`

**Mục tiêu hiệu năng (Performance Goals)**: kiểm quyền thêm không quá 1 ms mỗi yêu cầu [Mục tiêu]; băm mật khẩu khi đăng
nhập dưới 0,5 giây trên laptop demo [Mục tiêu]; phiên hết hạn sau 8 giờ [Mục tiêu]; khóa tạm 15 phút sau 5 lần sai liên
tiếp [Mục tiêu]; mã xác thực lại còn hạn 5 phút [Mục tiêu]

**Ràng buộc (Constraints)**: chạy OFFLINE (AG7), không dịch vụ định danh ngoài; không mật khẩu, mã băm, cookie nào vào nhật
ký hay lời nhắc (CC-08); không thêm phụ thuộc; GĐ0 chỉ thêm kiểm thử (đóng băng mã 16:00 11/12); bàn trực ở cổng 3000 gọi
máy chủ ở cổng 8000 nên cookie cần CORS có `allow_credentials`

**Quy mô/Phạm vi (Scale/Scope)**: bốn vai; khoảng 30 điểm vào hiện có cộng các điểm vào mới của F19, F32, F38, F40; thí điểm
một xã, dưới 20 tài khoản

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/api/deps.py:27-37` | `get_actor` đọc `X-Actor-Id`, `X-Actor-Role`; thiếu thì 401, vai lạ thì 400 | Danh tính tự khai; ai gọi được máy chủ cũng tự xưng `chi_huy` được |
| `backend/src/cuunan/domain/enums.py:124-128` | `Role`: `truc_xa`, `chi_huy`, `doi_truong`, `quan_tri` | Đủ bốn vai, không cần thêm |
| `backend/src/cuunan/service/center.py:117` | `_TEAM_UPDATE_ROLES` = `doi_truong`, `chi_huy` | Chưa kiểm người gọi thuộc đúng đội |
| `backend/src/cuunan/service/center.py:734-735` | Kiểm vai khi cập nhật đội, lỗi `PermissionError` tiếng Việt | Chuyển vào bảng quyền ở T004 |
| `backend/src/cuunan/service/center.py:429-430` | Duyệt sự vụ chỉ đòi tác nhân là người | Mọi vai hợp lệ đều duyệt được, kể cả `doi_truong`, `quan_tri` |
| `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py` | Chỉ `chi_huy` giao nhiệm vụ | Đúng; giữ nguyên |
| `backend/src/cuunan/api/main.py:56-61` | CORS cho cổng 3000 | Chưa có `allow_credentials`, cần cho cookie phiên ở GĐ1 |
| `backend/src/cuunan/api/main.py:75-80` | `PermissionError` thành 403 kèm thông điệp | Thông điệp chưa nêu vai cần có |
| `backend/src/cuunan/api/main.py` | Điểm ghi có `ActorDep` (:174, :179, :184, :189, :205, :215, :220); điểm đọc không đòi danh tính (:152, :166, :194, :200, :210, :226, :234, :242, :247, :258, :273, :295); phát lại không đòi danh tính (:278, :288) | Công khai đúng nghĩa: `/health` (:90), `/api/meta` (:111), nền vùng ngập (:129), gửi tin (:138), tra cứu theo mã phiếu (:146) |
| `backend/src/cuunan/config.py:73` | `cap_status`; "Actual" chỉ khi vận hành thật | Dùng làm dấu hiệu vận hành thật cho FR-009 |
| `web/src/lib/identity.ts:14-18` | Ba danh tính demo, lưu ở bộ nhớ trình duyệt | Chưa có `quan_tri` |
| `web/src/lib/api/client.ts:74-78` | Gửi tiêu đề danh tính khi có `identity` | GĐ1 thay bằng cookie phiên |
| `web/src/lib/events.tsx:75` | `EventSource` tới `/api/events` | Không gửi được tiêu đề; GĐ1 cần cookie và `withCredentials` (F12-T059) |
| `backend/tests/test_api.py:41` | `test_actions_need_identity_and_role` | Đã khóa AC-F26-01 |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới: băm mật khẩu bằng `hashlib.scrypt`, ký phiên bằng `hmac` của thư viện chuẩn | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Ma trận giữ duyệt điều động cho `chi_huy` và thêm xác thực lại ở GĐ1: `backend/tests/test_auth_reauth.py::test_dispatch_approval_requires_reauth` (T017); GĐ0 khóa bằng `backend/tests/test_rbac_matrix_gd0.py::test_enforced_cells_gd0` (T001) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng `Account`, `Session`, `LoginRequest` strict ở data-model.md mục 2 đến 4; vai lấy từ tài khoản: `backend/tests/test_auth_login.py::test_role_from_account_not_header` (T015) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F26 không thêm chuyển trạng thái; lớp vai chạy trước, rồi thao tác vẫn gọi `transition()` như cũ: `backend/tests/test_rbac_matrix.py::test_every_cell` khẳng định ô từ chối không sinh chuyển nào (T002) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | KHÔNG ÁP DỤNG | F26 không dùng LLM và không chạm việc xếp mức hay phân công |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Lớp vai đứng trước, không thay cổng chính sách; POL-001, POL-004, POL-005 vẫn chạy sau: `backend/tests/test_api.py::test_actions_need_identity_and_role` vẫn xanh sau T004 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Mỗi lần từ chối đúng một `AUTH:TU_CHOI`, mỗi lần xác thực lại đúng một `AUTH:XAC_THUC_LAI`: `backend/tests/test_rbac_matrix.py::test_every_cell` (T002), `backend/tests/test_auth_reauth.py` (T017) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Đăng nhập chỉ dùng tệp cục bộ, không gọi dịch vụ ngoài: `backend/tests/test_auth_login.py` chạy OFFLINE (T015); mọi số trong plan gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Nhật ký chỉ ghi mã người và vai; không mật khẩu, mã băm, cookie (data-model.md mục 6); tra cứu theo mã phiếu không trả dữ liệu cá nhân: `backend/tests/test_rbac_public.py::test_ticket_lookup_has_no_personal_data` (T007) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | `backend/pyproject.toml` và `web/package.json` không đổi danh sách phụ thuộc (bảng trên) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Thiết kế từ mã của repo; khai báo AI ở T025 (`docs/KHAI-BAO-SU-DUNG-AI.md`) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận ở tasks.md có đủ 18 AC; mỗi story viết kiểm thử trước cài đặt |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Thông báo từ chối nêu vai cần có bằng tiếng Việt có dấu: `backend/tests/test_rbac_matrix.py::test_denial_message_names_roles` (T002); trang đăng nhập tiếng Việt (T024) |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế ở data-model.md và contracts/ không thêm phụ thuộc,
không đưa mật khẩu hay mã băm vào nhật ký, không đổi hợp đồng nhật ký của F02.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/026-auth-rbac/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1
│   └── auth-api.md
├── checklists/
│   └── requirements.md
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/auth/__init__.py               (mới, GĐ1)
backend/src/cuunan/auth/permissions.py            (mới, GĐ1) PERMISSIONS, is_allowed, require, PUBLIC_ROUTES
backend/src/cuunan/auth/accounts.py               (mới, GĐ1) tệp tài khoản, scrypt, lệnh thêm tài khoản
backend/src/cuunan/auth/sessions.py               (mới, GĐ1) cookie ký HMAC, khóa tạm, xác thực lại
backend/src/cuunan/api/deps.py                    get_actor đọc phiên khi auth_mode là login
backend/src/cuunan/api/main.py                    require trên mọi điểm vào; /api/auth/*; CORS
backend/src/cuunan/service/center.py              lọc theo đội và theo xã
backend/tests/test_rbac_*.py, test_auth_*.py, test_ledger_actors.py   (mới)
web/src/lib/identity.ts                           thêm quản trị viên
web/src/app/dang-nhap/page.tsx                    (mới, GĐ1)
web/e2e/identity.spec.ts, web/e2e/login.spec.ts   (mới, GĐ1)
```

**Quyết định cấu trúc**: phân quyền là mối quan tâm chung của mọi điểm vào nên đặt ở gói riêng `auth/`, tách khỏi
`policy/` (cổng chính sách xét nội dung hành động, bảng quyền xét vai), đúng cách `docs/kien-truc/README.md` mục 2 tách
mô-đun theo trách nhiệm.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R1: ba câu làm rõ và giả định mặc định (đọc cần danh tính từ GĐ1; quyền quản trị; nơi lưu tài khoản).
- R2: bảng quyền ở đâu, quan hệ với cổng chính sách.
- R3: cách bảo đảm không điểm vào nào lọt (duyệt danh sách điểm vào trong kiểm thử).
- R4: phiên đăng nhập không thêm phụ thuộc, chạy OFFLINE, dùng được với luồng sự kiện.
- R5: băm mật khẩu và khóa tạm.
- R6: xác thực lại khi duyệt điều động.
- R7: phạm vi theo xã và theo đội; sự vụ chưa có mã xã.
- R8: chặn danh tính demo khi vận hành thật.
- R9: story đọc và quản trị sang GĐ1; việc nào do spec khác làm.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: bảng quyền, tài khoản, phiên, lệnh đăng nhập, mã xác thực lại, bản ghi `AUTH:*`, khóa cấu hình.
- **contracts/**: `auth-api.md` gồm `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`, `/api/auth/reauth`, mã lỗi,
  danh sách điểm công khai và quy ước thông báo từ chối.
- **quickstart.md**: GĐ0 chạy hai kiểm thử khóa; GĐ1 thêm tài khoản, đăng nhập, thử vai sai, thử xã khác, xác thực lại.
