# Nghiên cứu (Phase 0): F26 — Xác thực và phân quyền theo vai trò

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Đối chiếu mã**: commit `f79e2cc` (đọc mã); bảng vai của các gói F01, F02, F04, F12, F18, F32, F38, F40 trên các PR đang mở

Mỗi mục có câu hỏi, quyết định, lý do và phương án đã loại.

## R1. Ba câu làm rõ của spec

- **Hiện trạng**: spec nháp có ba câu hỏi chờ trả lời. Tiến chỉ định ở #2 (10/12) làm plan ngay, chỗ spec cần sửa thì sửa
  trong cùng PR; README của bộ spec mục 8 dùng cách "câu hỏi mở kèm giả định mặc định".
- **Quyết định** (ghi ở mục Clarifications của spec, phiên 2026-12-10):
  1. Điểm đọc đòi danh tính từ GĐ1, không ở GĐ0. User Story 3 sang GĐ1.
  2. Quyền của `quan_tri` theo phương án A (xem nhật ký, hộp thư đi, kiểm chứng và xuất nhật ký nội bộ, nháp báo cáo,
     phát lại, đổi chế độ; không duyệt điều động, không hạ P1, không bác bỏ, không duyệt xuất báo cáo ra ngoài). User
     Story 4 sang GĐ1 vì ở GĐ0 `quan_tri` chưa có thao tác nào để dùng.
  3. Tài khoản GĐ1 ở tệp cục bộ (phương án A).
- **Lý do**: (1) luồng sự kiện dùng `EventSource` (`web/src/lib/events.tsx:75`), không gửi được tiêu đề, nên đòi danh tính
  ở luồng này cần cookie phiên, tức là cần đăng nhập; làm nửa vời ở GĐ0 thì điểm đọc thường đòi danh tính mà luồng sự
  kiện vẫn mở. F12-T059 đã chờ đúng câu trả lời này ở GĐ1. (2) Phương án A khớp các gói khác: F02 cho `quan_tri` kiểm
  chứng và xuất nội bộ; F04-T046 cho `quan_tri` điều khiển phát lại; F18 cho `quan_tri` đề xuất phát hành luật; F19 làm rõ
  1 cho `quan_tri` đổi chế độ. Phương án B (quản trị không xem dữ liệu sự vụ) mâu thuẫn với F02. (3) AG7, ADR-0006.
- **Đã loại**: (1) đòi danh tính ở GĐ0 rồi truyền danh tính qua tham số trên đường dẫn của luồng sự kiện: danh tính lọt
  vào nhật ký truy cập, và vẫn là tự khai.
- **Nếu Tiến hoặc Minh đổi**: sửa mục Clarifications và các dòng của ma trận trong spec; sửa T011, T013 hoặc chuyển T006,
  T007, T009 về GĐ0.

## R2. Bảng quyền ở đâu, quan hệ với cổng chính sách

- **Quyết định**: `backend/src/cuunan/auth/permissions.py` (mới) giữ `PERMISSIONS: dict[str, Permission]`. Mỗi thao tác
  có một mã (ví dụ `incident.review`, `plan.decide`, `mode.raise`) gắn tập vai và phạm vi (`tat_ca`, `doi_minh`,
  `xa_minh`). Phụ thuộc FastAPI `require(op)` lấy danh tính, kiểm vai và phạm vi, ghi `AUTH:TU_CHOI` khi từ chối, rồi trả
  403. Cổng chính sách (F18) vẫn chạy sau, trong `CommandCenter`.
- **Lý do**: một nguồn duy nhất cho kiểm thử mọi ô (AC-F26-04). Bảng quyền trả lời "vai này có được gọi thao tác này
  không"; cổng chính sách trả lời "hành động cụ thể này có hợp lệ không" (có lý do không, kế hoạch đã duyệt chưa). Hai
  lớp không thay nhau. POL-001 và POL-005 sau khi F18 sửa cũng giới hạn vai; lớp vai đứng trước nên lần thử sai vai bị
  chặn sớm, lớp chính sách vẫn là chốt chặn cuối.
- **Đã loại**: (a) kiểm vai trong từng hàm của `CommandCenter` như `_TEAM_UPDATE_ROLES`: rải rác, không kiểm thử được theo
  bảng; (b) đưa kiểm vai vào luật chính sách cho mọi thao tác: cổng chính sách chỉ nhận `ProposedAction` cho hành động
  sắp ra ngoài, không phủ được điểm đọc.

## R3. Không điểm vào nào lọt

- **Quyết định**: kiểm thử T006 duyệt `app.routes`. Điểm vào nào không nằm trong `PUBLIC_ROUTES` (`/health`, `/api/meta`,
  `/api/reference/flood-zones`, `POST /api/messages`, `GET /api/tickets/{code}`, `/docs`, `/openapi.json`) thì phải có
  phụ thuộc `require`. Spec khác (F19, F32, F38, F40) thêm điểm vào thì kiểm thử này đỏ cho tới khi họ thêm dòng vào bảng
  quyền.
- **Lý do**: chống quên khi mã lớn dần; không cần sửa kiểm thử mỗi lần có điểm vào mới.
- **Đã loại**: liệt kê tay từng điểm vào trong kiểm thử: lạc hậu ngay khi có điểm vào mới.

## R4. Phiên đăng nhập

- **Quyết định**: cookie `cuunan_phien` chứa mã người dùng, vai hiệu lực, giờ hết hạn, ký HMAC-SHA256 bằng khóa
  `CUUNAN_SESSION_SECRET` (đặt trong `backend/.env`, không trong kho mã). Cookie `HttpOnly`, `SameSite=Lax`. CORS bật
  `allow_credentials` cho hai nguồn hiện có; giao diện gửi `credentials: "include"` và luồng sự kiện mở với
  `withCredentials`. Máy chủ không lưu phiên (chỉ giữ trong bộ nhớ danh sách phiên đã đăng xuất mà chưa hết hạn, bổ sung 19/12/2026). Đăng xuất xóa cookie; phiên hết hạn thì 401 với thông báo "Phiên đăng nhập
  đã hết hạn, vui lòng đăng nhập lại".
- **Lý do**: chạy OFFLINE, không thêm phụ thuộc, dùng được với `EventSource` (trình duyệt tự gửi cookie).
- **Đã loại**: (a) chuẩn mã thông báo có thư viện riêng: thêm phụ thuộc cho việc `hmac` làm được; (b) dịch vụ định danh
  ngoài: không chạy OFFLINE, và hệ thống định danh đầy đủ thuộc GĐ2+.
- **Rủi ro**: cookie không mã hóa, chỉ ký; nội dung (mã người, vai) không bí mật nên chấp nhận được.

## R5. Mật khẩu và khóa tạm

- **Quyết định**: `hashlib.scrypt` với muối ngẫu nhiên 16 byte mỗi tài khoản; tham số `n=2**14, r=8, p=1`, chỉnh để một lần
  băm dưới 0,5 giây trên laptop demo [Mục tiêu]. So sánh bằng `hmac.compare_digest`. Sai 5 lần liên tiếp thì khóa 15 phút
  [Mục tiêu]; mỗi lần khóa ghi `AUTH:KHOA_TAM`. Bộ đếm giữ trong bộ nhớ, khởi động lại thì về 0.
- **Lý do**: thư viện chuẩn, đủ mạnh cho thí điểm một xã.
- **Đã loại**: lưu bộ đếm vào tệp: thêm trạng thái bền cho một cơ chế chỉ cần trong một phiên chạy.

## R6. Xác thực lại khi duyệt điều động

- **Quyết định**: `POST /api/auth/reauth` nhận mật khẩu và `plan_id`, trả mã xác thực lại ngẫu nhiên còn hạn 5 phút
  [Mục tiêu], dùng một lần, gắn với `plan_id` và người dùng. Khi `auth_mode` là login, `POST /api/dispatch/{plan_id}/decision`
  đòi mã đó; thiếu hoặc hết hạn thì 403. Ghi `AUTH:XAC_THUC_LAI` khi cấp mã.
- **Lý do**: AC-F26-16; tách khỏi phiên nên không kéo dài phiên, không cần lưu mật khẩu ở giao diện.
- **Đã loại**: gửi mật khẩu kèm lệnh duyệt: lệnh duyệt mang theo mật khẩu và dễ lọt vào nhật ký nếu ai đó ghi thân lệnh.

## R7. Phạm vi theo xã và theo đội

- **Hiện trạng**: vị trí sự vụ có `commune_code` (mã phường xã sau 1/7/2025) trong `Location`
  (`backend/src/cuunan/domain/models.py`); sự vụ có `assigned_team_id`.
- **Quyết định**: tài khoản có `communes: list[str]` (mã xã) và `team_id` cho đội trưởng. Sự vụ có `commune_code` ngoài danh
  sách thì 403. Sự vụ chưa có `commune_code` (đang `NEED_INFO`) hiện cho mọi người dùng của địa bàn, vì chưa biết thuộc xã
  nào và không được để rơi khỏi hàng đợi. Sự vụ mà vị trí mang câu báo `doubt_vi` (xã nêu trong tin và tọa độ không khớp, hoặc
  xã cũ đã chia cho nhiều xã; F08, 23/12/2026) theo cùng lẽ đó. `doi_truong` chỉ thấy sự vụ có `assigned_team_id` bằng đội của mình (GĐ0 và GĐ1
  dùng `X-Actor-Id` hoặc tài khoản để tra đội; danh sách thành viên đội do F15 dùng chung).
- **Lý do**: không cần bản đồ hành chính mới (giả định của spec); không làm mất sự vụ chưa định vị (I6).
- **Đã loại**: ẩn sự vụ chưa có mã xã: trái bất biến không bỏ sót ca nguy hiểm.

## R8. Chặn danh tính demo khi vận hành thật

- **Quyết định**: thêm khóa `auth_mode: Literal["demo", "login"]`, mặc định `demo`. Khi khởi động, nếu `cap_status` là
  `Actual` (cấu hình chỉ đặt khi vận hành thật với dữ liệu thật, `backend/src/cuunan/config.py:73`) mà `auth_mode` còn
  `demo` thì máy chủ từ chối khởi động với thông báo tiếng Việt. Tài khoản có cờ `is_demo` cũng bị từ chối đăng nhập trong
  trường hợp đó.
- **Lý do**: FR-009; dùng lại dấu hiệu "vận hành thật" đã có, không thêm cờ trùng nghĩa.
- **Đã loại**: chỉ hiện cảnh báo: dễ bị bỏ qua.

## R9. Story sang GĐ1 và việc do spec khác làm

- **Quyết định**: User Story 3 và 4 sang GĐ1; GĐ0 của F26 chỉ có hai kiểm thử khóa (T001, T005) cộng khai báo AI và
  quickstart. Việc thuộc spec khác chỉ được trỏ tới, không làm lại:
  - hạ P1 và bác bỏ chỉ `truc_xa`, `chi_huy`: F18-T012, F18-T017 (GĐ0);
  - điều khiển phát lại đòi `quan_tri`: F04-T039, F04-T046 (GĐ1);
  - danh tính trên luồng sự kiện và phía giao diện của điểm đọc: F12-T059 (GĐ1);
  - giao diện ẩn thẻ thao tác với đội trưởng: F13-T011 (GĐ0);
  - quyền đổi chế độ: F19 (POL-013).
- **Lý do**: README mục 4.1 không có việc F26 trước giờ đóng băng; demo dùng danh tính demo. Các phần trên đã có chủ ở spec
  khác.
