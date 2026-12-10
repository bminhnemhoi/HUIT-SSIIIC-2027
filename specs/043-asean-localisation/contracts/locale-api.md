# Hợp đồng: điểm HTTP của bản địa hóa (F43)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/locale/api.py` (gắn vào `cuunan-api`)

Thân lỗi theo RFC 9457 (`application/problem+json`, trường `code` như mục 5). Không điểm nào trả văn bản tin, số liên lạc hay câu của mẫu chưa
duyệt cho người không có quyền. Điểm công khai (mục 1) không cần đăng nhập; điểm quản trị (mục 3) đòi danh tính và thao tác theo bảng ở mục 2, từ
chối thì 403 và `AUTH:TU_CHOI`.

## 1. Công khai

| Điểm | Kết quả |
|---|---|
| `GET /api/locale` | `{short_id, sha256, kind, default_language, languages, emergency: {primary, others}, channels: [channel], simulated: bool, drill: bool}`. `simulated` đúng khi gói là `simulated`; `drill` đúng khi `run_mode == drill`. Trang công khai và bàn trực dùng để hiện dải "Mô phỏng", nút gọi và bộ chọn ngôn ngữ |
| `GET /api/locale/messages/{thẻ}` | Tệp chuỗi giao diện của ngôn ngữ (chỉ phần công khai, khóa bắt đầu `public.`), kèm `ETag` là mã băm thành phần; dùng khi trang dựng sẵn lệch mã băm |
| `PUT /api/locale/contact-language` | Thân `{ticket, language}` từ trang công khai (mã phiếu của F16 xác định khóa liên lạc); `language` phải thuộc `languages`; lưu `ContactLanguage` nguồn `public_page`; trả 204. Sai mã phiếu trả 404 như F16 |
| `GET /api/locale/privacy-notice?lang=<thẻ>` | Văn bản `legal_basis` theo ngôn ngữ, nơi lưu, quy tắc chuyển ra ngoài của gói đang chạy (AC-F43-25) |

Giới hạn: 30 yêu cầu mỗi phút mỗi địa chỉ `[Mục tiêu]`; vượt thì 429 `RATE_LIMITED`.

Việc nhờ F26 (Q8, đã trả lời; F43 không sửa spec F26): bốn điểm trên PHẢI vào danh sách điểm vào công khai của FR-006 và qua kiểm thử AC-F26-09
(gọi không kèm danh tính vẫn dùng được, không trả dữ liệu cá nhân). Việc phía F43 ở T018.

## 2. Thao tác và vai (F26 đã nhận, T018)

| Thao tác | `truc_xa` | `chi_huy` | `quan_tri` | `quan_tri_trien_khai` (mới) | `doi_tac_ban_dia` (mới) |
|---|---|---|---|---|---|
| `locale.read` (gói, thành phần, trạng thái duyệt, cổng) | — | — | có | có | có (gói được giao) |
| `locale.upload` (nạp gói mới để kiểm) | — | — | — | có | — |
| `locale.component.approve` | — | — | — | — | có (thành phần có cờ đối tác, khác người soạn) |
| `locale.component.revoke` | — | — | — | — | có |
| `locale.gate.run` | — | — | — | có | — |
| `locale.activation.propose` | — | — | — | có | — |
| `locale.activation.approve` (dùng chung cho `.../approve` và `.../reject`) | — | — | — | có (khác người đề nghị) | — |
| `locale.activation.sign` (thí điểm) | — | — | — | — | có |
| `locale.activation.rollback` | — | — | — | có | — |
| `locale.contact_language.set` (lọc theo xã của sự vụ, như mọi thao tác theo xã) | có | có | — | — | — |

Điều kiện F26 đã nhận cho hai vai mới (Hiếu Yuto, chủ F26, PR #57):

1. `quan_tri_trien_khai` và `doi_tac_ban_dia` không gắn phạm vi xã; chỉ `quan_tri` cấp bằng `cuunan-accounts add`; chỉ làm việc ở máy chủ.
   `doi_tac_ban_dia` bắt buộc có `organization` không rỗng; `pack_codes` chỉ hợp lệ ở vai này; thiếu một trong hai thì lệnh từ chối cấp
   (cờ `--org`, `--pack`).
2. Hai vai không có thao tác nào ngoài các dòng `locale.*` ở bảng trên; mọi thao tác khác, kể cả đọc sự vụ hay nhật ký, bị từ chối mặc định
   (AC-F26-04). `quan_tri` chỉ có `locale.read`, nên không nạp, duyệt hay kích hoạt gói được.
3. `doi_tac_ban_dia` là người thật có tài khoản: tác nhân trong nhật ký là mã người dùng (AC-F26-03), kèm tên tổ chức ở bản ghi của F43. Không nhầm
   với tác nhân loại `partner` của F36 (Q4), dành cho hệ thống đối tác gọi vào.
4. Bảng quyền của F26 chỉ kiểm theo vai. F43 tự kiểm trong hàm của mình, theo mã người dùng thật, và từ chối kèm lý do trong `AUTH:TU_CHOI`:
   gói nằm trong `pack_codes` của người duyệt (`PACK_NOT_ASSIGNED`); thành phần có cờ đối tác (`NOT_PARTNER_COMPONENT`); người duyệt khác người
   soạn (`SELF_APPROVAL`); người duyệt kích hoạt khác người đề nghị (`SAME_PERSON`).
5. `POST /api/admin/locale/activations/{id}/reject` dùng chung thao tác `locale.activation.approve`: từ chối cũng là quyết định của người duyệt,
   và người đề nghị không tự từ chối để xóa dấu vết (mục 3).

## 3. Quản trị

| Điểm | Kết quả |
|---|---|
| `GET /api/admin/locale/packs` | Danh sách gói đã nạp: `short_id`, `kind`, `languages`, số thành phần cần duyệt và đã duyệt, kết quả cổng theo ngôn ngữ, kích hoạt hiện hành theo `mode` |
| `POST /api/admin/locale/packs` | Thân: tệp nén `.zip` của thư mục gói (tối đa 50 MB `[Mục tiêu]`); giải nén vào `data/locales/<mã>/<phiên bản>/`, chạy `validate`; trả 201 kèm `short_id` hay 422 kèm danh sách lỗi (contracts/locale-pack.md mục 6). Phiên bản đã có thì 409 `PACK_EXISTS` |
| `GET /api/admin/locale/packs/{sha256}` | Bảng kê, từng thành phần (cờ đối tác, người soạn, trạng thái duyệt hiện hành, mã băm bản đã duyệt trước) |
| `GET /api/admin/locale/packs/{sha256}/components/{component}` | Nội dung thành phần và nội dung cùng loại ở ngôn ngữ mặc định (cho màn duyệt hai cột); `?against=<sha256>` trả khác biệt so với bản đó |
| `POST /api/admin/locale/packs/{sha256}/components/{component}/approve` | Thân `{sha256}` (mã băm người duyệt đã xem; khác bản hiện tại thì 409 `STALE`); người duyệt trùng `authored_by` thì 403 `SELF_APPROVAL`; tạo `PartnerApproval`, ghi `LOCALE:COMPONENT_APPROVED` |
| `POST /api/admin/locale/approvals/{approval_id}/revoke` | Thân `{reason}` (bắt buộc); thực hiện research.md R-22; trả `{fallback_sha256 \| kept_life_keywords}` |
| `POST /api/admin/locale/packs/{sha256}/gate` | Thân `{language, release_id?}`; chạy cổng trong hàng việc; trả 202 `{job_id}`; kết quả đọc ở `GET /api/admin/locale/packs/{sha256}` |
| `POST /api/admin/locale/activations` | Thân `{pack_sha256, mode}`; tạo `ProposedAction` `KICH_HOAT_GOI_VUNG`; luật chặn trả `blocking` khác rỗng thì 422 `ACTIVATION_BLOCKED` kèm danh sách (contracts/activation-and-approval.md mục 2); không thì 201 `{activation_id, status: "proposed"}` |
| `POST /api/admin/locale/activations/{id}/approve` | Người duyệt khác người đề nghị (403 `SAME_PERSON`); thiếu chữ ký đối tác khi cần (409 `PARTNER_SIGNATURE_REQUIRED`); chạy hai pha; trả `{status}` |
| `POST /api/admin/locale/activations/{id}/sign` | Vai `doi_tac_ban_dia` của `pack_code`; ghi `PartnerSignature` |
| `POST /api/admin/locale/activations/{id}/reject` | Thân `{reason}`; thao tác `locale.activation.approve`; người gọi là người đề nghị thì 403 `SAME_PERSON` |
| `POST /api/admin/locale/rollback` | Thân `{mode}`; về kích hoạt trước của `mode`; không có thì 409 `NO_PREVIOUS` |
| `PUT /api/incidents/{id}/contact-language` | Thân `{language}`; cán bộ trực ghi ngôn ngữ của người báo; `ContactLanguage` nguồn `staff` |

## 4. Sự kiện SSE

| Sự kiện | Khi nào | Dữ liệu |
|---|---|---|
| `locale.activated` | Chuyển con trỏ xong | `{short_id, mode}`; trang so mã băm chuỗi, lệch thì hiện dải "Tải lại để dùng gói mới" |
| `locale.approval_revoked` | Thu hồi duyệt | `{component, kept_life_keywords}`; chỉ gửi cho `quan_tri_trien_khai`, `doi_tac_ban_dia` |

## 5. Mã lỗi

| Mã | HTTP | Khi nào |
|---|---|---|
| `RATE_LIMITED` | 429 | Vượt giới hạn |
| `LANGUAGE_NOT_IN_PACK` | 422 | Ngôn ngữ không thuộc gói |
| `PACK_INVALID` | 422 | Gói nạp lên không qua `validate`; kèm `errors` |
| `PACK_EXISTS` | 409 | Đã có `(code, version)` |
| `STALE` | 409 | Mã băm người duyệt đã xem khác bản hiện tại |
| `SELF_APPROVAL` | 403 | Người duyệt là người soạn |
| `PACK_NOT_ASSIGNED` | 403 | `pack_code` không nằm trong `pack_codes` của người duyệt |
| `NOT_PARTNER_COMPONENT` | 422 | Thành phần không có cờ đối tác |
| `ACTIVATION_BLOCKED` | 422 | Còn điều kiện thiếu; kèm `blocking` |
| `SAME_PERSON` | 403 | Người duyệt kích hoạt là người đề nghị |
| `PARTNER_SIGNATURE_REQUIRED` | 409 | Thí điểm cần chữ ký đối tác |
| `NO_PREVIOUS` | 409 | Không có kích hoạt trước để quay về |
| `KIND_NOT_ALLOWED` | 422 | `operational` với gói `simulated`, `test` |
