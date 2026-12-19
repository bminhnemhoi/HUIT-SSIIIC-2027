# Mô hình dữ liệu (Phase 1): F26 — Xác thực và phân quyền theo vai trò

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Nghiên cứu**: [research.md](./research.md)

Mọi thứ trong tệp này là GĐ1, trừ khi ghi khác. GĐ0 không đổi mô hình dữ liệu; danh tính vẫn là `Actor(kind, actor_id,
role)` của `backend/src/cuunan/domain/state_machine.py`.

## 1. Bảng quyền (`backend/src/cuunan/auth/permissions.py`)

`Permission` (dataclass bất biến):

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `op` | `str` | mã thao tác dạng `nhom.viec`, duy nhất |
| `roles` | `frozenset[Role]` | vai được phép |
| `scope` | `Literal["tat_ca", "doi_minh", "xa_minh"]` | `doi_minh` chỉ áp cho `doi_truong`; `xa_minh` áp cho mọi vai khi `auth_mode` là login |
| `label_vi` | `str` | tên thao tác tiếng Việt, dùng trong thông báo từ chối |
| `spec` | `str` | spec chủ của thao tác (F01, F13, F19…) |

Các dòng của F26 (theo ma trận ở spec):

| `op` | Vai | Phạm vi |
|---|---|---|
| `incident.read` | `truc_xa`, `chi_huy`, `doi_truong`, `quan_tri` | `doi_minh` với `doi_truong`; còn lại `xa_minh` |
| `incident.review` (duyệt, đổi mức, gọi lại, ghim vị trí) | `truc_xa`, `chi_huy` | `xa_minh` |
| `incident.escalate` (F01) | `chi_huy` | `xa_minh` |
| `plan.propose` | `truc_xa`, `chi_huy` | `xa_minh` |
| `plan.decide` | `chi_huy` | `xa_minh` |
| `team.update` | `chi_huy`, `doi_truong` | `doi_minh` với `doi_truong` |
| `ledger.read`, `outbox.read` | `truc_xa`, `chi_huy`, `quan_tri` | `tat_ca` |
| `ledger.verify_export` (F02, nội bộ) | `chi_huy`, `quan_tri` | `tat_ca` |
| `report.draft` | `truc_xa`, `chi_huy`, `quan_tri` | `xa_minh` |
| `report.release` (F17) | `chi_huy` | `xa_minh` |
| `mode.lower` (F19) | `truc_xa`, `chi_huy`, `quan_tri` | `tat_ca` |
| `mode.raise` (F19) | `chi_huy`, `quan_tri` | `tat_ca` |
| `replay.control` (F04) | `chi_huy`, `quan_tri` (quyết định Vai A 16/12/2026) | `tat_ca` |
| `team.read`, `review.read`, `plan.read`, `replay.read`, `events.read` | bốn vai | như `incident.read` |
| `console.read` (bổ sung 19/12/2026, T009): trạng thái chung của bàn trực: chế độ vận hành, trạng thái tự động hóa và đánh giá độc lập, danh mục xã, rủi ro theo xã, vùng chặn đường, trạng thái bản đồ và định tuyến | bốn vai | `tat_ca` |
| `geo.live` (F08, gộp từ #16 ngày 18/12/2026): gợi ý địa chỉ gọi Goong trực tiếp; thiếu vai thì `/api/geo/suggest` chỉ trả danh bạ cục bộ, `/api/geo/place` chỉ đọc cục bộ và bộ đệm | `truc_xa`, `chi_huy` | `tat_ca` |

Spec F32, F38, F40 thêm dòng theo hợp đồng điểm vào của họ khi làm điểm vào.

`PUBLIC_ROUTES`: `GET /health`, `GET /api/meta`, `GET /api/reference/flood-zones`, `POST /api/messages`,
`GET /api/tickets/{code}`, `POST /api/auth/login`, `GET /docs`, `GET /openapi.json`.

`require(op)`: phụ thuộc FastAPI trả `Actor` khi được phép. Từ chối thì ghi `AUTH:TU_CHOI` (mục 6) rồi ném lỗi 403 với
thông báo "Cần vai <danh sách vai tiếng Việt> để <label_vi>".

## 2. Tài khoản `Account` (tệp `<state_dir>/accounts.json`, ngoài kho mã)

| Trường | Kiểu | Validator |
|---|---|---|
| `user_id` | `str` | 3 đến 64 ký tự `[a-z0-9-]`; duy nhất |
| `display_name` | `str` | chỉ hiện trên giao diện; không ghi vào nhật ký |
| `roles` | `list[Role]` | ít nhất một |
| `communes` | `list[str]` | mã xã; ít nhất một |
| `team_id` | `str \| None` | bắt buộc khi `roles` có `doi_truong` |
| `password_hash` | `str` | dạng `scrypt$n$r$p$<muối base64>$<băm base64>` |
| `is_demo` | `bool` | mặc định `False` |
| `disabled` | `bool` | mặc định `False` |
| `updated_by` | `str \| None` | mã người quản trị chạy lệnh `cuunan-account` lần cuối (bổ sung 19/12/2026, T019) |
| `updated_at` | `datetime \| None` | giờ sửa lần cuối, có múi giờ (bổ sung 19/12/2026, T019) |

Hợp đồng strict, `extra=forbid`. Tệp chỉ đọc khi khởi động và khi lệnh dòng lệnh thêm tài khoản ghi lại.

Lệnh dòng lệnh không ghi nhật ký quyết định (bổ sung 19/12/2026): kho nhật ký SQLite chỉ có một người ghi là máy chủ,
tiến trình khác ghi chen sẽ giành số thứ tự của chuỗi băm. Lúc khởi động, máy chủ ghi `AUTH:TAI_KHOAN` cho mỗi cặp
(`user_id`, `updated_at`) chưa có trong nhật ký, tức đúng lúc thay đổi có hiệu lực.

## 3. Lệnh đăng nhập `LoginRequest`

| Trường | Kiểu | Validator |
|---|---|---|
| `user_id` | `str` | như trên |
| `password` | `SecretStr` | 1 đến 256 ký tự; không bao giờ ghi ra nhật ký hay thông báo lỗi |
| `role` | `Role \| None` | bắt buộc khi tài khoản có hơn một vai; phải thuộc `roles` của tài khoản |

## 4. Phiên `Session` (nội dung cookie đã ký)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `uid` | `str` | `user_id` |
| `role` | `Role` | vai hiệu lực của phiên (một vai) |
| `exp` | `int` | giờ hết hạn, giây kể từ mốc Unix; mặc định 8 giờ [Mục tiêu] |
| `v` | `int` | phiên bản định dạng, bắt đầu từ 1 |

Cookie = base64url(JSON) + "." + base64url(HMAC-SHA256(khóa, JSON)). Sai chữ ký, hết hạn, tài khoản đã tắt hoặc vai không
còn trong tài khoản thì 401.

## 5. Mã xác thực lại `ReauthGrant` (trong bộ nhớ)

| Trường | Kiểu | Ghi chú |
|---|---|---|
| `token` | `str` | `secrets.token_urlsafe(24)` |
| `uid` | `str` | |
| `plan_id` | `str` | chỉ dùng cho đúng phương án này |
| `expires_at` | `datetime` | 5 phút [Mục tiêu] |
| `used` | `bool` | dùng một lần |

## 6. Bản ghi nhật ký (`DecisionLogEntry`, không đổi hợp đồng)

| `action` | Tác nhân | `payload` | Khi nào |
|---|---|---|---|
| `AUTH:TU_CHOI` (GĐ1) | người gọi (`human`, mã người, vai) | `op`, `required_roles`, `reason` ("vai", "phạm vi đội", "phạm vi xã"); phạm vi đội có mã `pham_vi_doi` và `chi_tiet` (`sai_doi`, `the_thu_hoi`, `ho_khong_thuoc_su_vu`), đang dùng ở nút "Đã kiểm tra" từng hộ của F15/F38 kèm `household_id`, `team_id` | `require` từ chối |
| `AUTH:DANG_NHAP_SAI` (GĐ1) | `system` / `auth` | `user_id`, `so_lan`; mã không có thật ghi `user_id` rỗng và `tai_khoan_co_that` sai (người dùng hay gõ nhầm mật khẩu vào ô mã, mà nhật ký không xóa được) | mỗi lần sai mật khẩu, kể cả khi xác thực lại |
| `AUTH:KHOA_TAM` (GĐ1) | `system` / `auth` | `user_id` (như trên), `het_khoa_luc` | đủ số lần sai |
| `AUTH:XAC_THUC_LAI` (GĐ1) | người | `plan_id` | cấp mã xác thực lại |
| `AUTH:TAI_KHOAN` (GĐ1) | người chạy lệnh (`human`, mã người, `quan_tri`); `system` / `auth` khi tệp sửa tay không có `updated_by` | `user_id`, `roles`, `communes`, `team_id`, `is_demo`, `disabled`, `cap_nhat_luc`, `role` | lần khởi động đầu tiên sau khi thêm hoặc sửa tài khoản (mục 2) |

Không bản ghi nào chứa mật khẩu, mã băm, cookie, mã xác thực lại hay họ tên hiển thị. Đăng nhập thành công không ghi
nhật ký quyết định (không phải quyết định); số lần đăng nhập thuộc nhật ký truy cập của F25.

## 7. Khóa cấu hình mới (`backend/src/cuunan/config.py`, tiền tố `CUUNAN_`)

| Khóa | Kiểu | Mặc định |
|---|---|---|
| `auth_mode` | `Literal["demo", "login"]` | `demo` |
| `session_secret` | `SecretStr \| None` | `None`; bắt buộc khi `auth_mode` là login |
| `session_ttl_h` | `float` | 8 [Mục tiêu] |
| `login_max_failures` | `int` | 5 [Mục tiêu] |
| `login_lock_min` | `int` | 15 [Mục tiêu] |
| `reauth_ttl_min` | `int` | 5 [Mục tiêu] |
| `accounts_path` | `Path \| None` | `None` nghĩa là `<state_dir>/accounts.json` |
