# Mô hình dữ liệu (Phase 1): F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mã mới nằm ở `backend/src/cuunan/interop/`. Giao diện cho đối tác, tiến trình gửi và máy chủ công cụ là ứng dụng con của
`cuunan-api` ở đợt 1, dùng chung kho với bản vận hành; chỉ tách thành `cuunan-interop serve` khi có kho bền dùng chung (research.md R-10). Nhóm phụ thuộc `interop` là tùy chọn; bản demo GĐ0
không cần (research.md R-20).

## 1. Hợp đồng đã có mà F36 dùng

| Hợp đồng | Của | F36 dùng thế nào |
|---|---|---|
| `Incident`, `Location`, `TriageDecision`, `EvidenceItem` | F01, F08, F10, F11 | Nguồn của bộ chiếu (mục 6) và của thẻ `handoff/v1` |
| `ProposedAction`, `PolicyVerdict`, `check()` | F01, F18 | Mọi bản gửi và mọi lời đọc của đối tác; hành động mới `GUI_DOI_TAC` (mục 3) |
| `DecisionLogEntry`, hàm chuẩn hóa và băm, `verify` | F02 | Bản ghi `INTEROP:*` (mục 7); chuỗi riêng của sổ lời gọi dùng cùng hàm băm |
| `SitRep`, `SitRepNumbers`, `CAPAlert`, bản duyệt, `fingerprint` | F17 | Chỉ bản `da_duyet` có dấu vết khớp được ký, ánh xạ sang EDXL-SitRep, đóng gói |
| `NationalOverview` | F33 | Nội dung không phải XML trong gói gửi đối tác cấp quốc gia |
| Thẻ chuyển giao `HandoffCard`, `HANDOFF:GHI_NHAN` | F12 | Nguồn của `handoff/v1`; ghi nhận "đã gọi" giữ nguyên |
| `IntakeItem`, `accept()`, `IntakeReceipt`, khóa chống trùng, che số | F05 | Dòng bản đồ tình nguyện và ca đối tác chuyển về đi vào như mọi tin |
| Kho dữ liệu cá nhân, `contact_ref` | F05, `infra/db/schema.sql` | Lấy số liên lạc lúc gửi thẻ khi được phép; không chép số ra ngoài kho |
| Bảng quyền, `require(op)`, `AUTH:TU_CHOI` | F26 | Thao tác `interop.*` cho người; chủ thể loại đối tác (mục 3) |
| Chế độ vận hành | F19 | Bộ nối thật dừng khi OFFLINE, bộ nối giả lập trên `127.0.0.1` vẫn chạy; chỉ đọc chế độ |
| `run_mode`, `REAL_ADAPTER_VARS` | F35 | Bộ nối thật không chạy ở phòng diễn tập; biến mới vào danh sách (mục 3) |
| Ba đồ thị, checkpointer | F03 | Đồ thị mới `interop_handoff` có `interrupt()` (research.md R-13) |

## 2. Hợp đồng mới (`backend/src/cuunan/interop/models.py`)

Mọi model dùng Pydantic `extra="forbid"`, `strict=True`. Thời điểm có múi giờ.

### 2.1 `PartnerProfile` (một phiên bản)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `partner_id` | `str` | chữ thường, số, gạch nối, 3–64 ký tự; duy nhất; ví dụ `tong-dai-113-dak-lak` |
| `kind` | `Literal["tong_dai_113", "tong_dai_112", "vndms", "ioc_tinh"]` | |
| `display_name` | `str` | tên cơ quan, hiện trên giao diện và nhãn nguồn |
| `version` | `int` | ≥ 1, tăng mỗi lần đổi |
| `status` | `Literal["cho_kich_hoat", "hieu_luc", "tam_dung", "thu_hoi"]` | vòng đời ở mục 5.1 |
| `area` | `AreaScope` | `{province_code}` hoặc `{commune_codes: list[str]}` (mã xã mới); không rỗng |
| `scopes` | `frozenset[Scope]` | `Scope` ∈ {`incident.read`, `sitrep.read`, `cap.read`, `referral.write`, `handoff.status.write`, `calls.read_own`, `mcp.tools`} |
| `field_names` | `frozenset[str]` | mỗi tên có trong danh mục trường (mục 6) |
| `allow_contact` | `bool` | đúng chỉ khi `contact_phone` có trong `field_names` và thỏa thuận có cơ sở `khan_cap_tinh_mang_suc_khoe` |
| `location_precision_pull` | `Literal["chinh_xac", "luoi_100m", "tam_xa"]` | mức vị trí trong trả lời cho đối tác đọc (chiều kéo); mặc định `luoi_100m` |
| `location_precision_handoff` | `Literal["chinh_xac", "luoi_100m", "tam_xa"]` | mức vị trí trong thẻ chuyển giao (chiều đẩy); mặc định `chinh_xac` khi thỏa thuận có cơ sở `khan_cap_tinh_mang_suc_khoe`, không thì `luoi_100m`; `chinh_xac` chỉ hợp lệ khi thỏa thuận có cơ sở đó (validator). Thẻ "nhà sập có người kẹt" mất giá trị nếu làm tròn 100 m |
| `accepts` | `frozenset[Literal["handoff", "cap", "sitrep", "overview"]]` | loại nội dung đối tác nhận khi đẩy |
| `handoff_target_codes` | `list[str]` | mã nơi nhận của `HandoffCard.chosen` (F12) mà hồ sơ này nhận; ví dụ hồ sơ `tong_dai_113` có `["CONG_AN_113"]`; không rỗng khi `accepts` có `handoff`. F12 chưa có mã cho 112, nên hồ sơ `tong_dai_112` chờ mã `TONG_DAI_112` (việc nhờ F12, mục 3). Thẻ có mã không nằm trong hồ sơ hiệu lực nào thì không có nút gửi điện tử (nút gọi vẫn hiện) |
| `rate_limits` | `dict[Scope, int]` | lần mỗi phút; mặc định đọc 60, ghi 30 `[Mục tiêu]` |
| `adapter` | `Literal["simulator", "real"]` | `real` cần `delivery_url`; một cặp tên dùng ở mọi nơi, như `kind` của sổ bộ nối F35: `simulator`, `real` (cũng là `adapter_kind` của POL-019 và giá trị của `CUUNAN_INTEROP_MODE`, cộng `tat`) |
| `delivery_url` | `HttpUrl \| None` | địa chỉ nhận đẩy của đối tác thật; `https` bắt buộc |
| `agreement_id` | `str` | thỏa thuận đã ký (2.2) |
| `created_by`, `created_at` | `str`, `datetime` | `quan_tri` |
| `activated_by`, `activated_at` | `str \| None`, `datetime \| None` | vai chỉ huy của cấp đặt máy chủ (`chi_huy`; `chi_huy_tinh` khi máy chủ ở tỉnh), khác `created_by` |
| `narrowing` | `bool` | phiên bản này chỉ thu hẹp so với bản trước; tính tự động. Thu hẹp: bớt phạm vi, trường, vùng, loại nội dung nhận (`accepts`), rút ngắn hạn thỏa thuận, tắt `allow_contact`, hạ `location_precision_pull` hay `location_precision_handoff` về mức thô hơn. Mọi thay đổi khác là mở rộng và cần kích hoạt lại: thêm khóa (2.3), đổi `delivery_url` hay `adapter`, bật `allow_contact`, đổi `location_precision_pull` hay `location_precision_handoff` sang mức chính xác hơn, thêm phạm vi, trường, vùng hay loại nhận |

### 2.2 `DataSharingAgreement`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `agreement_id` | `str` | duy nhất |
| `parties` | `list[str]` | tên hai cơ quan |
| `purpose` | `str` | 20–2.000 ký tự |
| `legal_basis` | `list[Literal["khan_cap_tinh_mang_suc_khoe", "nhiem_vu_co_quan_nha_nuoc", "khong_co_du_lieu_ca_nhan"]]` | ít nhất một; câu chữ chờ duyệt pháp lý (research.md Q8) |
| `field_names` | `frozenset[str]` | trùng hoặc rộng hơn `PartnerProfile.field_names` của mọi phiên bản dùng thỏa thuận này |
| `retention_days` | `int` | 1–3.650 |
| `no_foreign_transfer` | `Literal[True]` | điều khoản bắt buộc: đối tác không chuyển tiếp dữ liệu ra nước ngoài và không đưa vào dịch vụ AI đặt ở nước ngoài (ví dụ tác tử AI của đối tác ở US9); mẫu thỏa thuận có điều khoản này; thiếu thì không lưu |
| `allow_cloud_extraction` | `bool` | mặc định `false`; `true` chỉ khi thỏa thuận ghi rõ cho phép trích xuất ca đối tác chuyển về bằng mô hình đám mây (mục 3, dòng POL-003); mô hình đám mây vẫn qua POL-003 và luật vùng của F18 |
| `security_measures`, `responsibilities` | `str` | không rỗng |
| `effective_from`, `effective_to` | `date` | `effective_to` > `effective_from` |
| `contacts` | `list[ContactPoint]` | vai, họ tên, thư điện tử, số máy của đầu mối hai bên (dữ liệu cá nhân của cán bộ; chỉ `quan_tri`, `chi_huy` xem) |
| `signed_sha256` | `str` | SHA-256 của bản thỏa thuận đã ký (tệp không lưu trong hệ thống) |
| `template_version` | `str` | phiên bản mẫu thỏa thuận đã dùng |

### 2.3 `PartnerKey`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `kid` | `str` | duy nhất trong đối tác |
| `partner_id` | `str` | |
| `alg` | `Literal["EdDSA", "ES256"]` | |
| `public_jwk` | `dict` | khóa công khai dạng JWK; không có thành phần riêng tư (validator) |
| `jkt` | `str` | dấu SHA-256 của JWK theo RFC 7638; so với `cnf.jkt` của mã |
| `not_before`, `not_after` | `datetime` | tối đa 2 năm `[Mục tiêu]` |
| `status` | `Literal["cho_kich_hoat", "hieu_luc", "thu_hoi"]` | khóa mới ở `cho_kich_hoat`, chưa dùng được (mục 5.5) |
| `created_by`, `created_at` | `str`, `datetime` | `quan_tri` thêm khóa |
| `activated_by`, `activated_at` | `str \| None`, `datetime \| None` | vai chỉ huy của cấp đặt máy chủ, khác `created_by`; ghi `INTEROP:PARTNER_KEY_ACTIVATED` |
| `revoked_at`, `revoked_by` | `datetime \| None`, `str \| None` | |

### 2.4 `AccessGrant` (nội dung mã truy cập, RFC 9068)

| Trường | Ràng buộc |
|---|---|
| `iss` | địa chỉ công khai của `cuunan-interop` |
| `sub`, `client_id` | `partner_id` |
| `aud` | `interop-v1` |
| `iat`, `exp` | `exp - iat` = 600 giây `[Mục tiêu]` |
| `jti` | ngẫu nhiên 128 bit |
| `scope` | các phạm vi cách nhau bằng khoảng trắng; tập con của `PartnerProfile.scopes` lúc cấp |
| `profile_version` | phiên bản hồ sơ lúc cấp |
| `partner_kid` | khóa đã ký lời khẳng định |
| `cnf.jkt` | đợt 2: bằng `PartnerKey.jkt`; mỗi yêu cầu phải có bằng chứng DPoP ký bằng đúng khóa đó; đợt 1 để trống (mã `Bearer`) |

### 2.5 `PartnerCallRecord` (một dòng sổ lời gọi)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `seq` | `int` | tăng liên tục trong chuỗi `interop` |
| `at` | `datetime` | giờ máy chủ |
| `partner_id`, `kid` | `str \| None` | rỗng khi chưa xác định được bên gọi (lời khẳng định hỏng) |
| `request_id` | `str` | trả lại cho đối tác trong tiêu đề và trong lỗi |
| `method`, `route` | `str` | `route` là khuôn đường dẫn (ví dụ `/interop/v1/incidents/{id}`) |
| `resource_id` | `str \| None` | mã sự vụ, mã thẻ, mã ca chuyển về |
| `scope` | `Scope \| None` | phạm vi điểm gọi đòi |
| `status_code` | `int` | |
| `problem_code` | `str \| None` | mã lỗi (mục 2.15) |
| `fields_hash` | `str \| None` | SHA-256 của danh sách tên trường đã trả, sắp thứ tự; rỗng khi lỗi |
| `response_bytes`, `latency_ms` | `int` | |
| `prev_hash`, `hash` | `str` | hàm băm của F02 trên dạng chuẩn hóa của mọi trường trên trừ `hash` |

### 2.6 `SigningKey`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `key_id` | `str` | duy nhất; đưa vào `KeyName` và `kid` |
| `label` | `Literal["that", "thi_diem", "dien_tap", "van_chuyen"]` | `that` chỉ ký bản CAP, vào lúc chỉ huy bấm ký, không ký yêu cầu HTTP; `van_chuyen` là khóa vận chuyển dạng phần mềm, chỉ ký chữ ký thông điệp HTTP (đợt 2), không có giá trị pháp lý và không ký được CAP. `that` chỉ khi chuỗi chứng thư kiểm được tới một mỏ neo tin cậy cấu hình sẵn (`CUUNAN_INTEROP_TRUST_ANCHORS`), còn hạn và chưa bị thu hồi; mỏ neo thật chờ Q9. Chuỗi tự dựng hai tầng (người cấp khác chủ thể nhưng không về mỏ neo) không được nhãn `that` |
| `alg` | `Literal["rsa-sha256", "ecdsa-sha256"]` | |
| `certificate_pem` | `str` | chứng thư X.509 |
| `subject`, `issuer` | `str` | đọc từ chứng thư |
| `not_before`, `not_after` | `datetime` | đọc từ chứng thư |
| `purpose` | `Literal["cap", "transport"]` | tính từ nhãn: `van_chuyen` → `transport`, ba nhãn còn lại → `cap`; công bố trong bộ khóa là `cuunan_purpose` |
| `status` | `Literal["cho_kich_hoat", "hieu_luc", "het_han", "thu_hoi"]` | đúng một khóa `hieu_luc` mỗi đơn vị và mỗi `purpose` tại một lúc |
| `revoked_at` | `datetime \| None` | |
| `added_by`, `activated_by` | `str`, `str \| None` | `quan_tri`, rồi vai chỉ huy của cấp đặt máy chủ |

Khóa riêng không nằm trong model: nằm ở tệp `CUUNAN_INTEROP_SIGNING_KEY_FILE` hay trên thiết bị (research.md R-03); khóa vận chuyển `van_chuyen` nằm ở `CUUNAN_INTEROP_TRANSPORT_KEY_FILE` (đợt 2), dùng cùng cổng hai người (thêm bởi `quan_tri`, kích hoạt bởi vai chỉ huy) như mọi khóa ký.

### 2.7 `SignedDocument`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `doc_id` | `str` | duy nhất |
| `kind` | `Literal["cap", "package"]` | |
| `report_id` | `str \| None` | bản đã duyệt nguồn (F17); bắt buộc khi `kind = cap` |
| `key_id` | `str` | khóa `hieu_luc` lúc ký |
| `doc_status` | `Literal["Actual", "Exercise"]` | `Actual` chỉ khi khóa `that` và điều kiện của F17 đủ; không có `Test` (research.md R-12) |
| `sha256` | `str` | băm tệp đã ký |
| `signed_at` | `datetime` | |
| `content` | `bytes` | tệp đã ký |

### 2.8 `DistributionPackage` và `PackageContent`

`DistributionPackage`:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `distribution_id` | `str` | `<sender_id>:<yyyymmddThhmmss>:<4 hex>` |
| `sender_id` | `str` | `CUUNAN_INTEROP_SENDER_ID` |
| `sent_at`, `expires_at` | `datetime` | `expires_at` theo loại (research.md R-05); cùng `distribution_id` và `dateTimeSent` trong XML, cố định lúc duyệt, không dựng lại ở lần thử lại |
| `status` | `Literal["Actual", "Exercise"]` | bằng `doc_status` của mọi nội dung (validator) |
| `kind` | `Literal["Report", "Update", "Request"]` | |
| `recipients` | `list[str]` | mã đối tác, ít nhất một |
| `contents` | `list[PackageContent]` | ít nhất một |
| `xml` | `bytes` | gói đã dựng, đã qua kiểm lược đồ, KHÔNG có `contact_phone`; số chỉ được `deliver()` chèn lúc gửi (contracts/handoff-v1.md mục 5) |
| `sha256` | `str` | tính trên `xml` không có số |

`PackageContent`:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `content_id` | `str` | |
| `kind` | `Literal["sitrep", "cap", "handoff", "overview"]` | |
| `mime_type` | `str` | `application/xml` cho `sitrep`, `cap`; `application/vnd.cuunan.handoff+json`, `application/vnd.cuunan.overview+json` cho hai loại còn lại |
| `sha256`, `size` | `str`, `int` | tính trên chuỗi byte gốc, với thẻ là bản không có `contact_phone` |
| `ref_id` | `str` | `report_id`, `handoff_id` hay mã bản tổng quan |
| `doc_status` | `Literal["Actual", "Exercise"]` | |

### 2.9 `HandoffV1`

Thân thẻ trung lập gửi đối tác; định nghĩa đầy đủ, lược đồ và ví dụ ở contracts/handoff-v1.md. Chỉ chứa các khóa có trong
`PartnerProfile.field_names` cùng các khóa bắt buộc của hợp đồng (`handoff_id`, `card_version`, `sent_at`, `doc_status`, `sender`).

### 2.10 `PartnerHandoff` và `PartnerHandoffStatus`

`PartnerHandoff`:

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `handoff_id` | `str` | duy nhất |
| `incident_id` | `str` | |
| `partner_id`, `profile_version` | `str`, `int` | hồ sơ `hieu_luc` lúc đề xuất và lúc duyệt |
| `card_version` | `int` | tăng khi dữ liệu thẻ đổi |
| `idempotency_key` | `str` | SHA-256 của (`incident_id`, `partner_id`, `card_version`) |
| `field_names` | `frozenset[str]` | các khóa thực sự có trong bản gửi |
| `includes_contact` | `bool` | đúng chỉ khi `allow_contact` của hồ sơ đúng và người duyệt đánh dấu |
| `contact_ref` | `str \| None` | khóa vào kho dữ liệu cá nhân; không bao giờ chứa số |
| `sensitive_ack` | `frozenset[str]` | trường nhạy cảm (mục 6) mà người duyệt đã đánh dấu cho thẻ này; mọi trường nhạy cảm của `field_names` phải nằm ở đây thì luật mới cho đi |
| `state` | `Literal["cho_duyet", "tu_choi_duyet", "da_duyet", "dang_gui", "da_gui", "that_bai"]` | vòng đời ở mục 5.2 |
| `proposed_by`, `proposed_at` | `str`, `datetime` | `truc_xa`, `chi_huy` |
| `approved_by`, `approved_role`, `approved_at` | `str \| None`, `Role \| None`, `datetime \| None` | `chi_huy` |
| `rejected_by`, `rejected_reason` | `str \| None`, `str \| None` | |
| `acceptance_code` | `str \| None` | mã của đối tác; mã của bản giả lập có tiền tố `MP-` |
| `simulated` | `bool` | theo bộ nối |
| `statuses` | `list[PartnerHandoffStatus]` | theo thứ tự nhận |
| `data_drift` | `bool` | dữ liệu sự vụ hiện tại khác bản đã gửi (tính lúc đọc) |

`PartnerHandoffStatus`: `status` ∈ {`da_nhan`, `da_dieu_luc_luong`, `da_dong`, `tu_choi`}, `at` (giờ của đối tác), `received_at` (giờ máy
chủ), `note_code` (mã ngắn trong danh sách đóng, không văn bản tự do).

**Bản chạy 24/12/2026** (`backend/src/cuunan/interop/models.py`): `HandoffBody` có bảy trường `incident_id`, `security_kind`, `priority`,
`people_count`, `location` (`lat`, `lon`, `resolution`, `uncertainty_m`), `commune_name`, `first_report_at`. `PartnerHandoff` giữ `handoff_id`,
`incident_id`, `partner_id`, `card_version`, `idempotency_key`, `body`, `proposed_*`, `approved_*`, `statuses`, `simulated`, và thêm `action_id` (mục ở
hàng chờ của F18), `attempts`, `next_attempt_at`, `last_error`, `receipt`, `replaced_by`. Bỏ `profile_version`, `includes_contact`, `contact_ref`,
`sensitive_ack`, `rejected_*`: không có hồ sơ đối tác, không gửi số liên lạc, và lần từ chối nằm ở hàng chờ. Trạng thái lưu là `cho_duyet`,
`da_duyet`, `da_gui`, `that_bai`; "từ chối duyệt" và "hết hạn" đọc từ hàng chờ, "đang gửi" là `da_duyet` đã thử ít nhất một lần.
`data_drift` là danh sách tên trường đã đổi. `simulated` luôn là `true`, không dựng được giá trị khác.

### 2.11 `InteropDelivery` (một dòng hộp thư đi liên thông)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `delivery_id` | `str` | |
| `partner_id` | `str` | |
| `content_kind` | `Literal["handoff", "cap", "sitrep", "package", "overview"]` | |
| `ref_id` | `str` | `handoff_id`, `doc_id` hay `distribution_id` |
| `idempotency_key` | `str` | duy nhất theo (`partner_id`, `idempotency_key`) |
| `priority` | `int` | 0 thẻ chuyển giao, 1 CAP, 2 báo cáo và gói, 3 bản tổng quan |
| `state` | `Literal["cho", "dang_gui", "xong", "that_bai"]` | |
| `attempts`, `max_attempts` | `int`, `int` | thẻ 8, còn lại theo hạn 24 giờ `[Mục tiêu]` |
| `next_attempt_at` | `datetime \| None` | |
| `last_error` | `str \| None` | mã lỗi ngắn, không nội dung; có `HO_SO_KHONG_HIEU_LUC` khi hồ sơ hay thỏa thuận không còn đủ điều kiện lúc gửi |
| `acceptance_code` | `str \| None` | |
| `simulated` | `bool` | |
| `approval_id` | `str` | bản duyệt đã cho phép việc gửi; dòng được ghi cùng giao dịch với bản duyệt |

### 2.12 `VolunteerMapSource` và `ColumnMap`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `source_id` | `str` | duy nhất |
| `name` | `str` | hiện trong nhãn nguồn và bảng bằng chứng |
| `terms` | `str` | điều khoản sử dụng đã đọc; bắt buộc, không rỗng |
| `terms_url` | `HttpUrl \| None` | |
| `columns` | `ColumnMap` | `text: list[str]` (ghép bằng " · "), `lat`, `lon`, `address`, `time`, `row_id`, `phone` (đều tùy chọn trừ `text` hoặc cặp `lat`, `lon`) |
| `reliability` | `Literal["chua_danh_gia", "thap", "vua"]` | mặc định `chua_danh_gia`; không có mức "cao" |
| `reliability_set_by` | `str \| None` | `quan_tri` |
| `pull_url` | `HttpUrl \| None` | GĐ3 |
| `pull_enabled` | `bool` | chỉ có tác dụng ở ONLINE |
| `etag` | `str \| None` | |

### 2.13 `VolunteerImport`

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `import_id` | `str` | |
| `source_id` | `str` | nguồn có `terms` |
| `file_sha256` | `str` | tệp gốc không lưu |
| `file_kind` | `Literal["csv", "geojson"]` | |
| `rows_total`, `accepted`, `duplicate`, `updated` | `int` | `updated`: dòng cùng mã dòng nhưng nội dung khác |
| `rejected` | `list[RowRejection]` | `{row: int, reason: Literal["thieu_noi_dung_va_vi_tri", "toa_do_sai", "dong_hong", "qua_dai", "ngoai_dia_ban"]}`; `ngoai_dia_ban`: dòng ngoài `OperatingArea`, tính riêng trong báo cáo nhập |
| `imported_by`, `started_at`, `finished_at` | `str`, `datetime`, `datetime \| None` | |

### 2.14 `ReferralIn` (thân yêu cầu của đối tác chuyển ca về)

| Trường | Kiểu | Ràng buộc |
|---|---|---|
| `partner_ref` | `str` | khóa chống trùng của đối tác, 1–128 ký tự |
| `commune_code` | `str` | thuộc `area` của hồ sơ |
| `text` | `str` | 1–2.000 ký tự |
| `location` | `{lat: float, lon: float} \| {address: str} \| None` | |
| `caller_phone` | `str \| None` | vào kho dữ liệu cá nhân qua cổng của F05 |
| `partner_received_at` | `datetime` | giờ đối tác nhận cuộc gọi; vào `source_time` của tin, còn `received_at` của tin là giờ máy chủ lúc F36 nhận |

Khóa lạ (ví dụ `priority`, `state`, `team_id`) bị mô hình từ chối, trả `FIELD_FORBIDDEN`.

### 2.15 `Problem` (thân lỗi, RFC 9457, `application/problem+json`)

`type` = `urn:cuunan:problem:<code>`, `code`, `title` (tiếng Việt), `status`, `detail`, `request_id`. Danh sách `code` đóng:
`ASSERTION_INVALID`, `ASSERTION_REPLAYED`, `CLOCK_SKEW`, `KEY_UNKNOWN`, `KEY_REVOKED`, `TOKEN_INVALID`, `TOKEN_EXPIRED`, `DPOP_INVALID`,
`PARTNER_SUSPENDED`, `PARTNER_REVOKED`, `AGREEMENT_EXPIRED`, `PROFILE_OUTDATED`, `SCOPE_MISSING`, `OUT_OF_AREA`, `FIELD_NOT_ALLOWED`,
`FIELD_FORBIDDEN`, `RATE_LIMITED`, `NOT_FOUND`, `CONFLICT`, `INVALID_BODY`. Câu tiếng Việt của từng mã ở contracts/partner-api.md mục 3.

## 3. Thay đổi ở hợp đồng của tính năng khác (mỗi dòng có việc riêng; cùng chủ spec trừ F01, F02, F17, F18, F26)

Hai cột cuối tách hai khái niệm: "Chủ spec" là người giữ spec của tính năng đó; "Người phụ trách" là người làm theo `docs/tong-the/06-phan-cong.md`.

| Chỗ | Thay đổi | Chủ spec | Người phụ trách (06-phan-cong) |
|---|---|---|---|
| `ActorKind` | thêm `partner` | F01 (Minh Ngô) | Minh Ngô |
| `Channel` | thêm `ban_do_tinh_nguyen`, `doi_tac` | F01 (Minh Ngô) | Minh Ngô |
| `ProposedAction.action` | thêm `GUI_DOI_TAC`, payload ở research.md R-12 | F01 (Minh Ngô) | Minh Ngô |
| `EvidenceType` | thêm `ban_do_tinh_nguyen`: `weight` 0, nguồn gián tiếp (`SourceTally.indirect`), khóa là mã nguồn bản đồ, không gắn `is_reshare`, không hạ P1; thêm một dòng vào bảng mục 2 của F10 data-model; kiểm thử `test_volunteer_row_counted_once` (T115) chứng minh dòng bản đồ chỉ vào `SourceTally.indirect` đúng một lần, không vào `excluded`, và không đếm hai lần khi cùng sự vụ có tin trực tiếp hay nhập lại cùng tệp | F01 (Minh Ngô) cho model; F10 (Tiến) cho cách tính | F01: Minh Ngô; F10: Hiếu Ngô |
| Luật chính sách | POL-019 `GUI_DOI_TAC` (dòng mới ở bảng 1.1 của F18 data-model, khóa ngữ cảnh do bộ nạp đặt), contracts/partner-adapters.md mục 6; nâng `POLICY_VERSION`; thêm dòng vào `docs/POLICY.md` | F18 (Minh Ngô) | Minh Ngô |
| Luật gọi mô hình đám mây POL-003 (việc nhờ F18) | thêm một dòng: `GOI_LLM_DAM_MAY` với `intake_channel` ∈ {`doi_tac`, `ban_do_tinh_nguyen`} và không `cloud_extraction_allowed` thì `CHAN` (tin rơi về trích xuất bằng quy tắc hoặc mô hình cục bộ, vẫn vào hàng bình thường); bộ nạp đặt `intake_channel` từ kênh của tin và `cloud_extraction_allowed` từ `DataSharingAgreement.allow_cloud_extraction` của đối tác (luôn `false` với `ban_do_tinh_nguyen`, vì nguồn bản đồ không có thỏa thuận chia sẻ). Lý do: POL-003 hiện chỉ che số điện thoại và email, nên họ tên, địa chỉ do cơ quan khác chuyển tới vẫn có thể tới mô hình đám mây. Trong lúc F18 chưa đồng ý, dòng này là giả định của F36 | F18 (Minh Ngô) | Minh Ngô |
| Danh mục bản ghi | các loại `INTEROP:*` ở mục 7; chuỗi `interop` của sổ lời gọi dùng hàm băm của F02; bản ghi neo | F02 (Minh Ngô) | Minh Ngô |
| Bảng quyền | chủ thể loại đối tác; thao tác `interop.*` (research.md R-08); `chi_huy_tinh` được kích hoạt hồ sơ, khóa đối tác và khóa ký khi máy chủ ở tỉnh (thêm `chi_huy_tinh` nếu F33 chưa thêm) | F26 (Hiếu Ngô) | Hiếu Ngô |
| Bản CAP gửi ra ngoài (việc nhờ F17) | bỏ mã phiếu (`ticket_code`) khỏi `areaDesc` của bản CAP gửi ra ngoài (mã phiếu là khóa tra cứu công khai `GET /api/tickets/{code}`), hoặc thêm một bản CAP cho đối tác theo mức làm tròn của hồ sơ; F36 chặn theo POL-019 dòng 6 trong lúc chờ. Đã làm ngày 24/12: `areaDesc` ghi mã sự vụ thay mã phiếu (`backend/tests/test_cap_structure.py::test_cap_never_carries_a_ticket_code`) | F17 (Hiếu Ngô) | Minh Ngô |
| Cổng tiếp nhận (việc nhờ F05) | `received_at` luôn là giờ máy chủ; thêm `source_time` cho giờ của nguồn; thêm `process_rank = 2` cho nhập hàng loạt để hàng chờ `(process_rank, received_at)` luôn xử lý tin trực tiếp trước dòng nhập; có thể cho dòng bản đồ chỉ dùng bộ trích xuất quy tắc, không gọi mô hình; khai báo hai kênh mới và F36 trong mục Phụ thuộc | F05 (Tiến) | Hiếu Nguyễn |
| Lược đồ CAP | một bản `CAP-v1.2.xsd` trong `backend/src/cuunan/interop/schemas/oasis/` dùng chung cho kiểm thử của F17; F36-T019 gỡ bản chép của F17 ở `backend/tests/data/cap/` | F17 (Hiếu Ngô) | Minh Ngô |
| Hàng chờ duyệt của chỉ huy | thẻ chuyển giao chờ duyệt hiện cạnh đề xuất điều động | F14 (Tiến) | Minh Ngô |
| Cổng vào đối tác | đường vào `/interop/v1` (của `cuunan-api`, hay `cuunan-interop serve` khi đã tách), tệp khóa ký và khóa cấp mã ngoài kho mã, quyền tệp | F27 (Tiến) | Hiếu Nguyễn |
| Thẻ chuyển giao | nút gửi điện tử, hộp xem trước, chip trạng thái, mã tiếp nhận, trạng thái "theo 113", huy hiệu "mô phỏng" | F12 (Tiến) | Tiến |
| Nơi nhận của thẻ (việc nhờ F12) | thêm mã nơi nhận `TONG_DAI_112` (F12 chưa có mã cho 112); F36 ánh xạ `HandoffCard.chosen` (`TRAM_Y_TE_XA`, `CAP_CUU_115`, `CUU_HOA_114`, `CONG_AN_113`, `UBND_XA`, và `TONG_DAI_112` khi có) sang `partner_id` qua `PartnerProfile.handoff_target_codes`; mã không ánh xạ được thì không hiện nút gửi điện tử, nút gọi vẫn hiện | F12 (Tiến) | Tiến |
| Bản ghi từ chối `AUTH:TU_CHOI` (việc nhờ F26) | thêm khóa tùy chọn `required_scope` và các giá trị `reason` mới (`pham_vi`, `vung`, `truong`, `xac_thuc`, `ho_so`), viết cùng kiểu với `op`, `required_roles`, `reason` của F26; F36 không định nghĩa lại bản ghi này, và trong lúc chờ F26 đồng ý thì phần thêm là giả định (mục 7) | F26 (Hiếu Ngô) | Hiếu Ngô |
| Màn báo cáo | nút tải CAP đã ký, tải gói EDXL, gửi cho đối tác | F17 (Hiếu Ngô); giao diện S09, phần F36 làm | Minh Ngô |
| Danh sách biến bộ nối thật | thêm các biến `CUUNAN_INTEROP_*` ở research.md R-15 | F35 (Tiến) | Luân |
| Trung tâm tỉnh | nút gửi bản tổng quan cho đối tác cấp quốc gia | F33 (Tiến) | Tiến |
| Hồ sơ đánh giá tác động DPIA (việc nhờ F28) | đưa luồng chia sẻ dữ liệu cho đối tác (đọc qua giao diện, thẻ chuyển giao, ca chuyển về, bản đồ tình nguyện) vào DPIA; việc của Vai A ở T144 | F28 (Tiến) | Luân |
| Ca chuyển về cho xã có nút biên | máy chủ nhận, chuyển theo đường đồng bộ | F34 (Tiến) | Hiếu Ngô |

## 4. Bảng Postgres (kho bền GĐ1 là Postgres theo quyết định F03 ngày 11/12; đợt 1 chạy trên kho trong bộ nhớ hay SQLite)

| Bảng | Cột chính | Ghi chú |
|---|---|---|
| `interop_agreement` | các trường của 2.2 (đầu mối ở cột `contacts_enc`, mã hóa như `pii.contact`) | |
| `interop_partner_version` | các trường của 2.1, khóa `(partner_id, version)` | Chỉ một phiên bản `hieu_luc` mỗi đối tác (chỉ mục duy nhất một phần) |
| `interop_partner_key` | các trường của 2.3 | Duy nhất `(partner_id, kid)` |
| `interop_jti` | `partner_id`, `jti`, `exp` | Khóa chính `(partner_id, jti)`; dọn dòng hết hạn mỗi giờ |
| `interop_rate_bucket` | `partner_id`, `scope`, `tokens`, `updated_at` | Cập nhật nguyên tử khi chạy nhiều tiến trình |
| `interop_call_log` | các trường của 2.5 | Trigger chặn `UPDATE`, `DELETE`; chỉ mục `(partner_id, at)` |
| `interop_signing_key` | các trường của 2.6 | Chỉ một khóa `hieu_luc` |
| `interop_signed_document` | các trường của 2.7 | |
| `interop_package` | các trường của 2.8, nội dung ở bảng con `interop_package_content` | |
| `interop_handoff` | các trường của 2.10 trừ `statuses` | Duy nhất `(partner_id, idempotency_key)` |
| `interop_handoff_status` | `handoff_id`, các trường của `PartnerHandoffStatus` | |
| `interop_delivery` | các trường của 2.11 | Chỉ mục một phần `(priority, next_attempt_at) WHERE state IN ('cho')`; duy nhất `(partner_id, idempotency_key)` |
| `interop_volunteer_source` | các trường của 2.12 | |
| `interop_volunteer_import` | các trường của 2.13 | |

Không bảng nào có cột số điện thoại; số của dòng bản đồ và ca chuyển về nằm ở `pii.contact` qua cổng của F05.

## 5. Vòng đời

### 5.1 Hồ sơ đối tác

```text
(nhập) → cho_kich_hoat ──(chi_huy khác người nhập kích hoạt)──► hieu_luc ⇄ tam_dung
                                                                   │
                                                                   └──► thu_hoi (kết thúc)
Phiên bản mới: tạo ở cho_kich_hoat; bản cũ vẫn hieu_luc tới khi bản mới được kích hoạt.
Ngoại lệ thu hẹp (narrowing = true): bản mới thay ngay, mã đang dùng bị từ chối với PROFILE_OUTDATED và đối tác lấy mã mới.
Thỏa thuận quá effective_to: mọi phiên bản dùng thỏa thuận đó coi như tam_dung (AGREEMENT_EXPIRED).
```

Người kích hoạt hồ sơ, khóa đối tác và khóa ký (mọi chỗ ghi `chi_huy` ở các vòng đời và mục 7 của tệp này) là vai chỉ huy của cấp đặt máy chủ: `chi_huy` khi máy chủ ở xã, `chi_huy_tinh` khi máy chủ ở tỉnh. Thỏa thuận với 113 hay với trung tâm tỉnh do cấp tỉnh hoặc Bộ Công an ký, nên chỉ huy xã không thể là người kích hoạt khi máy chủ đặt ở tỉnh.

Khóa mở rộng quyền đọc, nên đi qua cùng cổng hai người như hồ sơ: thêm khóa, đổi `delivery_url` hay `adapter`, bật `allow_contact` hay đổi
`location_precision_pull` hay `location_precision_handoff` sang mức chính xác hơn đều là mở rộng, tạo phiên bản mới ở `cho_kich_hoat` và chỉ có hiệu lực sau khi người thứ hai kích hoạt.

### 5.2 Thẻ chuyển giao gửi đối tác

```text
(đề xuất) → cho_duyet ──(chi_huy từ chối)──► tu_choi_duyet
               │
               └──(chi_huy duyệt; luật CHO_PHEP)──► da_duyet → dang_gui ──(2xx, 409)──► da_gui ──(trạng thái đối tác)──► da_gui
                                                                  │
                                                                  └──(hết lượt thử, 4xx khác)──► that_bai
```

Đề xuất lại sau `that_bai` hay khi `data_drift` tạo thẻ mới với `card_version` tăng.

Bản chạy 24/12/2026: `card_version` chỉ tăng khi nội dung thẻ đổi. Đề xuất lại đúng nội dung cũ sau `that_bai` thì vẫn phải duyệt lại, nhưng dùng
lại khóa chống trùng, vì có thể bàn kia đã nhận mà trả lời không về; như vậy bàn kia không có hai thẻ giống nhau.

### 5.3 Việc gửi liên thông

`cho → dang_gui → xong`, hoặc `dang_gui → cho` (lỗi tạm thời, `next_attempt_at` lùi dần), hoặc `→ that_bai` (hết lượt hay lỗi hẳn).

### 5.4 Khóa ký của đơn vị

`cho_kich_hoat → hieu_luc → het_han` theo `not_after`; `hieu_luc → thu_hoi` bất cứ lúc nào.

### 5.5 Khóa của đối tác

`cho_kich_hoat ──(chi_huy khác người thêm khóa kích hoạt)──► hieu_luc ──► thu_hoi`. Lời khẳng định ký bằng khóa `cho_kich_hoat` bị từ chối
(`KEY_UNKNOWN`). Một quản trị không tự đăng ký khóa cho đối tác đang hiệu lực rồi đọc dữ liệu.

## 6. Danh mục trường (`backend/src/cuunan/interop/fields.py`)

| Tên trường | Nguồn | Dữ liệu cá nhân | Văn bản tự do | Dùng cho |
|---|---|---|---|---|
| `incident_id` | `Incident.incident_id` | Không | Không | đọc, thẻ, công cụ |
| `ticket_code` | mã phiếu chính (F05) | Không | Không | đọc, thẻ |
| `commune_code`, `commune_name` | `Location` (F08) | Không | Không | đọc, thẻ, công cụ |
| `priority` | `TriageDecision.category` | Không | Không | đọc, thẻ, công cụ |
| `priority_rule_codes` | mã luật trúng (F11), không lời | Không | Không | đọc, thẻ, công cụ |
| `state` | `Incident.state` | Không | Không | đọc, thẻ, công cụ |
| `people_count` | `Incident.people_count` | Không | Không | đọc, thẻ, công cụ |
| `hazards` | `ExtractedRequest.hazards` | Không | Không | đọc, thẻ, công cụ |
| `vulnerable` | cờ nhóm dễ tổn thương (bệnh nền, khuyết tật, thai phụ, nằm liệt theo `domain/enums.py`) | Nhạy cảm (thông tin sức khỏe, Luật Bảo vệ dữ liệu cá nhân 91/2025) | Không | đọc, thẻ, công cụ |
| `water_trend` | `ExtractedRequest.water_trend` | Không | Không | đọc, thẻ |
| `location` | tọa độ làm tròn theo `location_precision_pull` (đọc, công cụ) hay `location_precision_handoff` (thẻ) | Có khi `chinh_xac` | Không | đọc, thẻ, công cụ |
| `location_uncertainty_m`, `location_resolution` | F08 | Không | Không | đọc, thẻ, công cụ |
| `verification_status`, `credibility` | F10 | Không | Không | đọc, thẻ, công cụ |
| `has_team` | có lệnh giao đã duyệt | Không | Không | đọc, công cụ |
| `first_report_at`, `updated_at` | thời điểm | Không | Không | đọc, thẻ, công cụ |
| `reporter_is_victim` | `ExtractedRequest` | Không | Không | thẻ |
| `callback_latest` | kết quả gọi lại gần nhất (F10) | Không | Không | thẻ |
| `message_text_redacted` | văn bản tin đã che số (F05) | Nhạy cảm (chỉ che số, vẫn có thể còn họ tên, địa chỉ, bệnh tình) | Có | thẻ (mặc định tắt) |
| `contact_phone` | kho dữ liệu cá nhân, lấy lúc gửi | Có | Không | thẻ (chỉ khi `allow_contact`) |

Trường nhạy cảm (`vulnerable`, `message_text_redacted`) đi trong thẻ như `contact_phone`: người duyệt phải đánh dấu riêng từng trường cho từng thẻ (`PartnerHandoff.sensitive_ack`); chưa đánh dấu thì POL-019 trả `HOI_NGUOI` (contracts/partner-adapters.md mục 6, dòng 13). Cờ "nhạy cảm" là một cột của danh mục, không viết tay ở chỗ khác.

Trường "văn bản tự do" không bao giờ dùng được cho công cụ của tác tử (research.md R-18). Danh mục là nguồn duy nhất cho bộ chiếu, cho
luật (kiểm `field_names`) và cho bảng trường của mẫu thỏa thuận.

## 7. Bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục)

| Hành động | Tác nhân | Payload (không nội dung bản tin, không số) | Khi nào |
|---|---|---|---|
| `INTEROP:PARTNER_REGISTERED` | `quan_tri` | `partner_id`, `version`, `agreement_id`, `signed_sha256` | nhập hồ sơ |
| `INTEROP:PARTNER_ACTIVATED` | `chi_huy` | `partner_id`, `version` | kích hoạt |
| `INTEROP:PARTNER_VERSIONED` | `quan_tri` | `partner_id`, `from_version`, `to_version`, `narrowing` | tạo phiên bản mới |
| `INTEROP:PARTNER_SUSPENDED`, `INTEROP:PARTNER_RESUMED`, `INTEROP:PARTNER_REVOKED` | `quan_tri`, `chi_huy` | `partner_id`, `reason` | tạm dừng, chạy lại, thu hồi |
| `INTEROP:PARTNER_KEY_ADDED`, `INTEROP:PARTNER_KEY_REVOKED` | `quan_tri`, `chi_huy` | `partner_id`, `kid`, `jkt` | thêm, thu hồi khóa đối tác |
| `INTEROP:PARTNER_KEY_ACTIVATED` | `chi_huy` | `partner_id`, `kid`, `jkt`, `created_by` | kích hoạt khóa đối tác |
| `INTEROP:SIGNING_KEY_ADDED`, `INTEROP:SIGNING_KEY_ACTIVATED`, `INTEROP:SIGNING_KEY_REVOKED` | `quan_tri`, `chi_huy` | `key_id`, `label`, `not_after` | khóa ký của đơn vị |
| `INTEROP:CAP_SIGNED` | `chi_huy` | `report_id`, `doc_id`, `key_id`, `sha256`, `doc_status` | ký bản CAP |
| `INTEROP:PACKAGE_BUILT` | `system` / `interop` | `distribution_id`, `kind`, `status`, `[content_kind, sha256]` (băm của bản không có số liên lạc) | dựng gói |
| `INTEROP:PACKAGE_REJECTED` | `system` / `interop` | `ref_id`, `schema`, `path`, `reason` | kiểm lược đồ hay trạng thái thất bại |
| `INTEROP:SENT` | người duyệt | `delivery_id`, `partner_id`, `content_kind`, `ref_id`, `approval_id` | duyệt gửi CAP, báo cáo, gói, bản tổng quan |
| `INTEROP:DELIVERY_ATTEMPT` | `system` / `interop` | `delivery_id`, `attempt`, `outcome` (`ok`, `retry`, `fail`), `http_status` | mỗi lần gửi |
| `INTEROP:DELIVERY_FAILED` | `system` / `interop` | `delivery_id`, `attempts`, `last_error` | hết lượt hay lỗi hẳn |
| `INTEROP:HANDOFF_PROPOSED` | người đề xuất | `handoff_id`, `incident_id`, `partner_id`, `card_version`, `field_names`, `includes_contact` | đề xuất gửi thẻ |
| `INTEROP:HANDOFF_APPROVED`, `INTEROP:HANDOFF_REJECTED` | `chi_huy` | `handoff_id`, `includes_contact`, `reason` | duyệt hay từ chối |
| `INTEROP:HANDOFF_SENT` | `system` / `interop` | `handoff_id`, `delivery_id`, `simulated` | đối tác nhận (2xx, 409) |
| `INTEROP:HANDOFF_ACK` | `system` (hộp thư đi ghi khi nhận mã tiếp nhận) | `handoff_id`, `partner_id`, `acceptance_code`, `simulated` | ghi mã tiếp nhận |
| `INTEROP:HANDOFF_STATUS` | `partner` | `handoff_id`, `status`, `note_code`, `at` | trạng thái đối tác gửi về |
| `INTEROP:CALL_LOG_ANCHOR` | `system` / `interop` | `seq`, `hash`, `at` | 00:00 mỗi ngày và mỗi lần xuất sổ |
| `INTEROP:VOLUNTEER_SOURCE_SET` | `quan_tri` | `source_id`, `reliability`, `terms_sha256` | tạo, sửa nguồn |
| `INTEROP:VOLUNTEER_IMPORTED` | người nhập | `import_id`, `source_id`, `file_sha256`, các số đếm | xong một lần nhập |
| `INTEROP:REFERRAL_RECEIVED` | `partner` | `partner_id`, `partner_ref`, `msg_id`, `ticket_code` | nhận ca chuyển về |
| `AUTH:TU_CHOI` (bản ghi do F26 sở hữu, F36 không định nghĩa lại) | `partner` | theo F26: `op`, `required_roles`, `reason`; phần F36 xin thêm (giả định, việc nhờ F26 ở mục 3): `required_scope`, và `reason` thêm `pham_vi`, `vung`, `truong`, `xac_thuc`, `ho_so` | đối tác bị từ chối |

**Bản chạy 24/12/2026** ghi bảy loại `INTEROP:HANDOFF_PROPOSED`, `INTEROP:HANDOFF_APPROVED`, `INTEROP:DELIVERY_ATTEMPT`, `INTEROP:DELIVERY_FAILED`,
`INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK`, `INTEROP:HANDOFF_STATUS`, và thêm `INTEROP:SIM_MODE` (`human`; `partner_id`, `mode`, `simulated`) khi
người chỉ huy hay quản trị đổi kiểu hỏng của bàn mô phỏng. Khác bảng trên: mọi bản ghi có `simulated: true` và `handoff_id`, không có
`delivery_id`; trạng thái của bàn kia do tác nhân hệ thống `interop` ghi (chưa có `ActorKind.partner`), giờ của bàn kia ở khóa `partner_at`; lần từ
chối là `POLICY_QUEUE:TU_CHOI` của F18.

## 8. Cấu hình và tệp dữ liệu

| Khóa (`CUUNAN_` …) | Mặc định | Ghi chú |
|---|---|---|
| `INTEROP_MODE` | `simulator` | `tat`, `simulator`, `real`; `real` chỉ ở `run_mode = ops` (research.md R-15) |
| `INTEROP_PORT` | `8010` | cổng của `cuunan-interop serve`, chỉ dùng khi đã tách tiến trình |
| `INTEROP_PUBLIC_BASE_URL` | `http://127.0.0.1:8000` | dùng cho `iss`, `aud` của lời khẳng định, `htu` của DPoP |
| `INTEROP_SENDER_ID` | `ban-truc.dien-tap` | `senderID` của gói, cùng giá trị mặc định với `cap_sender` của F17; khi có bản `Actual` mà biến này còn mặc định thì không khởi động và in tên biến |
| `INTEROP_INCIDENT_ID` | `dot-mo-phong` | `incidentID` của EDXL-SitRep (mã đợt thiên tai) |
| `INTEROP_SIGNING_KEY_FILE`, `INTEROP_SIGNING_CERT_FILE` | rỗng | khóa ký của đơn vị; rỗng thì sinh khóa `thi_diem` trong thư mục trạng thái lần đầu chạy ở `simulator` |
| `INTEROP_TOKEN_KEY_FILE` | rỗng | khóa cấp mã truy cập; rỗng thì sinh trong thư mục trạng thái |
| `INTEROP_TRANSPORT_KEY_FILE` | rỗng | khóa vận chuyển `van_chuyen` ký chữ ký thông điệp HTTP (đợt 2); rỗng thì sinh trong thư mục trạng thái; khác khóa ký bản tin |
| `INTEROP_TRUST_ANCHORS` | rỗng | tệp mỏ neo tin cậy cho nhãn khóa `that`; rỗng thì không khóa nào được nhãn `that` |
| `INTEROP_TOKEN_TTL_S` | `600` | `[Mục tiêu]` |
| `INTEROP_UNAUTH_RATE_PER_MIN` | `30` | thùng giới hạn lời gọi chưa xác thực, theo địa chỉ nguồn `[Mục tiêu]` |
| `INTEROP_MAX_CONCURRENCY` | `8` | trần số yêu cầu của đối tác xử lý cùng lúc trong `cuunan-api`; vượt thì 429 ngay `[Mục tiêu]` |
| `INTEROP_ASSERTION_MAX_AGE_S`, `INTEROP_CLOCK_SKEW_S` | `300`, `60` | `[Mục tiêu]` |
| `INTEROP_REGISTRY_CACHE_S` | `30` | `[Mục tiêu]` |
| `INTEROP_REAL_TONG_DAI_113_URL`, `…_TONG_DAI_112_URL`, `…_VNDMS_URL`, `…_IOC_TINH_URL` | rỗng | chỉ cho bộ kiểm thử hợp đồng bản thật |
| `INTEROP_SIM_PORT` | `8300` | bản giả lập |
| `INTEROP_VOLUNTEER_BATCH`, `INTEROP_VOLUNTEER_BATCH_S` | `50`, `10` | `[Mục tiêu]` |

| Tệp | Nội dung |
|---|---|
| `backend/src/cuunan/interop/schemas/oasis/` | lược đồ CAP 1.2, EDXL-DE 2.0 và các lược đồ nó nhập, EDXL-SitRep 1.0; `NOTICE.md` |
| `docs/lien-thong/openapi-interop-v1.json` | đặc tả công bố; kiểm thử so với bản sinh từ mã |
| `docs/lien-thong/handoff-v1.schema.json` | lược đồ JSON của thẻ trung lập |
| `docs/lien-thong/mau-thoa-thuan.md` | mẫu thỏa thuận; bảng trường sinh từ danh mục |
| `docs/lien-thong/huong-dan-doi-tac.md` | hướng dẫn cho kỹ sư của đối tác: sinh khóa, lấy mã, DPoP, kiểm chữ ký |
| `data/reference/interop/sim_partners.json` | bốn hồ sơ đối tác mô phỏng cho cấu hình phát triển |
| `data/reference/volunteer_sources/s1-ban-do-mau.json` | hồ sơ nguồn bản đồ tổng hợp |
| `data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.csv`, `volunteer_map.geojson` | tệp bản đồ tổng hợp, số trong dải 0900000xxx |
