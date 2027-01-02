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
| `incident.recall` (F01 T058, bổ sung 24/12/2026): thu hồi lệnh của đội chưa bấm "Nhận" | `chi_huy` | `xa_minh` |
| `team.contact` (F29, bổ sung 24/12/2026): ghi kết quả gọi một đội im lặng | `truc_xa`, `chi_huy` | `tat_ca` |
| `plan.propose` | `truc_xa`, `chi_huy` | `xa_minh` |
| `plan.decide` | `chi_huy` | `xa_minh` |
| `team.update` | `chi_huy`, `doi_truong` | `doi_minh` với `doi_truong` |
| `card.read` (F15 T007, bổ sung 23/12/2026): thẻ nhiệm vụ của một đội | `truc_xa`, `chi_huy`, `doi_truong` | `doi_minh` với `doi_truong`; còn lại `xa_minh` |
| `card.contact` (F15 T018, bổ sung 23/12/2026): xem số liên lạc trên thẻ; `doi_truong` phải đăng nhập | `truc_xa`, `chi_huy`, `doi_truong` | `doi_minh` với `doi_truong`; còn lại `xa_minh` |
| `ledger.read`, `outbox.read` | `truc_xa`, `chi_huy`, `quan_tri` | `tat_ca`; dòng gắn với sự vụ, tin hay phương án thì theo phạm vi của sự vụ đó (FR-012, sửa 31/12/2026) |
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
`POST /api/messages/audio` (F20, 24/12/2026), `GET /api/tickets/{code}`, `POST /api/auth/login`, `GET /docs`, `GET /openapi.json`.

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
| `telegram_id` | `str \| None` | chỉ chữ số; mã người dùng Telegram của đội trưởng để gửi thẻ và nhận nút bấm (F15 T025, 24/12/2026); không vào nhật ký, không ra API; hai đội trưởng chung một mã thì máy chủ không khởi động |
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
| `pw` | `str` | dấu của mật khẩu lúc đăng nhập: HMAC của mã băm bằng khóa phiên, 16 byte đầu (bổ sung 31/12/2026) |
| `v` | `int` | phiên bản định dạng; từ 31/12/2026 là 2, phiên bản cũ phải đăng nhập lại |

Cookie = base64url(JSON) + "." + base64url(HMAC-SHA256(khóa, JSON)). Sai chữ ký, hết hạn, tài khoản đã tắt, vai không
còn trong tài khoản hoặc mật khẩu đã đổi thì 401.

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
| `AUTH:TU_CHOI` (GĐ1) | người gọi (`human`, mã người, vai) | `op`, `required_roles`, `reason` (`vai`; `pham_vi_xa`, `pham_vi_doi` khi đúng vai mà sự vụ ngoài xã hoặc đội của tài khoản, T022, T010); nút "Đã kiểm tra" từng hộ ghi `pham_vi_doi` kèm `chi_tiet` (`sai_doi`, `the_thu_hoi`, `ho_khong_thuoc_su_vu`), đang dùng ở nút "Đã kiểm tra" từng hộ của F15/F38 kèm `household_id`, `team_id` | `require` từ chối |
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

## 8. Phạm vi xã và đội (`backend/src/cuunan/auth/scope.py`, GĐ1: T022, T010)

Chỉ áp ở chế độ đăng nhập. Ở chế độ demo, danh tính là tiêu đề tự khai, nên không có xã hay đội của người dùng để xét.

**Luật** (research R7):

- `truc_xa`, `chi_huy`, `quan_tri` thấy sự vụ có `commune_code` thuộc `Account.communes`. Sự vụ chưa có mã xã hiện cho mọi người.
- `doi_truong` thấy sự vụ có đội mình là đội chính (`assigned_team_id`) hoặc đội hỗ trợ (`support_team_ids`, F14 T027).
  Với vai này phạm vi đội thay cho phạm vi xã, vì đội có thể được điều sang xã bên cạnh.

**Cách áp**:

- **Mở hay thao tác trên một sự vụ.** Ngoài phạm vi thì 403 "Sự vụ này không thuộc xã (hoặc đội) bạn phụ trách".
  Nhật ký ghi một dòng `AUTH:TU_CHOI` mang mã sự vụ và lý do `pham_vi_xa` hoặc `pham_vi_doi`. Có hai chỗ xét:
  - phụ thuộc `require(op)` với mọi điểm có `{incident_id}` trên đường dẫn;
  - `CommandCenter.check_role` với mọi thao tác dịch vụ nhận mã sự vụ, kể cả mã nằm trong thân yêu cầu (cập nhật đội,
    hành động chờ người có thẩm quyền, sự vụ bị gộp vào sự vụ khác, tin cần xem lại, cờ ảnh).
  Phạm vi xét với mọi thao tác chạm vào sự vụ, không theo cột `scope` ở mục 1, vì FR-012 nói mọi điểm vào dữ liệu sự vụ.
  Sự vụ chưa có mã xã, hoặc vị trí mang câu báo `doubt_vi` (F08 mục 10), hiện cho cán bộ mọi xã: chưa biết là xã nào thì không
  được để rơi (I6).
  Sự vụ không tồn tại vẫn trả 404.
- **Danh sách** chỉ gồm sự vụ trong phạm vi:
  - `GET /api/incidents`, `/api/reviews`, `/api/callback-queue`, `/api/image-flags`, `/api/policy/pending`,
    `/api/needs-review`;
  - luồng `/api/events`, với sự kiện của sự vụ, phương án, hành động chờ và vòng điểm danh;
  - ảnh `/api/media/{image_id}`, xét theo sự vụ của tin kèm ảnh;
  - hộp thư đi `/api/outbox` và `/api/outbox/delivery` (24/12/2026), xét theo sự vụ của mã phiếu.
- **Báo cáo nhanh và CAP** (24/12/2026; trước đó đếm cả trạm chỉ huy, trong khi bản CAP mang tọa độ từng P1, P2):
  - bản xem, bản nháp và bản CAP chỉ đếm sự vụ trong phạm vi của người lập; tiêu đề ghi tên các xã được đếm;
  - báo cáo ghi `communes`. Xem, duyệt, tải, đối chiếu neo và tải bản do hàng chờ phát hành đòi mọi xã của báo cáo thuộc
    tài khoản: 403 "Báo cáo này không thuộc xã bạn phụ trách" và `AUTH:TU_CHOI` lý do `pham_vi_xa` mang `report_id`. Báo cáo
    không ghi xã (lập ở chế độ demo hoặc trước 24/12) coi là của cả trạm, tài khoản theo xã phải lập bản mới;
  - `GET /api/reports/cap` chỉ trả bản đã duyệt của đúng tập xã của người gọi. Chỉ huy ký một yêu cầu xuất đang chờ thì bản
    phát hành phủ đúng các xã của người yêu cầu;
  - mỗi tập xã có một đợt CAP riêng, vì `Update` của CAP 1.2 thay hẳn bản nó trỏ tới;
  - số đội trong báo cáo vẫn là của cả trạm, vì đội không gắn với xã. Sự vụ chưa rõ xã có trong báo cáo của mọi xã (I6),
    nên cộng số của nhiều xã lại có thể đếm trùng.
- **Điều động.**
  - Nút đề xuất chỉ đưa vào bộ giải các sự vụ trong phạm vi của người bấm.
  - Phương án chỉ hiện và chỉ được duyệt hay xem tuyến khi mọi sự vụ trong đó thuộc phạm vi. Duyệt một phần cũng trả
    các sự vụ còn lại về hàng chờ, nên xét cả phương án.
  - Danh sách đội không lọc, vì đội có thể được điều sang xã khác.

**Không lọc, có chủ ý**:

| Điểm | Vì sao |
|---|---|
| Nhật ký (`/api/ledger*`) | kiểm chuỗi băm cần cả chuỗi; bản ghi không chứa dữ liệu cá nhân |
| Danh sách đội (`/api/teams`) | đội không có xã, chỉ có vị trí; bàn trực cần thấy đội của xã bên để đề nghị điều sang |
| `/api/intake/failed` | tin chưa thành sự vụ nên chưa biết xã |

- **Sổ hộ (F38) và vòng điểm danh (F32)** theo `commune_code` của hộ và của vòng, với mọi vai kể cả đội trưởng
  (`CommandCenter.check_commune_scope`, `sees_commune`):
  - hàng rà soát hộ, bản đồ hộ, độ phủ và danh sách vòng chỉ gồm dữ liệu của xã mình;
  - ghi tình trạng hộ (cả theo lô, từ chối cả lô trước khi ghi), đề nghị kiểm tra, cử người kiểm tra, gắn và gỡ hộ
    khỏi sự vụ đòi hộ thuộc xã mình. Ngoài xã thì 403 "Hộ này không thuộc xã bạn phụ trách" và `AUTH:TU_CHOI`
    mang `household_id`;
  - mọi thao tác trên một vòng đòi vòng thuộc xã mình (403 "Vòng điểm danh này không thuộc xã bạn phụ trách",
    `AUTH:TU_CHOI` mang `round_id`). Soạn vòng chỉ xét hộ của xã người soạn.
- **Xem ô im lặng thì không lọc, có chủ ý**: ô lưới chỉ có số nhà và số tin, không có dữ liệu cá nhân. **Đề nghị khảo sát** một
  ô thì tạo ra sự vụ mang xã của tâm ô (từ 23/12/2026, F08 T027), nên đòi ô thuộc xã mình: 403 "Ô này không thuộc xã bạn phụ
  trách" và `AUTH:TU_CHOI` mang `cell`.
