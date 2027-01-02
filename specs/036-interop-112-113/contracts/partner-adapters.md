# Hợp đồng: bộ nối đối tác, bản giả lập, hộp thư đi, chữ ký đường truyền, luật gửi đối tác (F36)

**Ngày**: 2026-12-10 | **Spec**: [../spec.md](../spec.md) | **Mã**: `backend/src/cuunan/interop/adapters/`, `outbox.py`, `httpsig.py`, `sim/`; luật ở `backend/src/cuunan/policy/rules/pol_019_gui_doi_tac.py`

## 1. Giao diện bộ nối

```text
class PartnerAdapter(Protocol):
    partner_kind: Literal["tong_dai_113", "tong_dai_112", "vndms", "ioc_tinh"]
    simulated: bool                                   # True với bản giả lập; giao diện hiện "mô phỏng"

    def deliver(self, delivery: InteropDelivery, body: bytes, headers: Mapping[str, str]) -> DeliveryReceipt
        # Gửi một lần; không tự thử lại (hộp thư đi lo việc thử lại).
    def health(self) -> AdapterHealth                 # {reachable, last_ok_at, simulated}
```

`DeliveryReceipt`: `outcome` ∈ {`ok`, `retry`, `fail`}, `http_status`, `acceptance_code`, `error_code`. Bộ nối thật của 113 có thêm bước chuyển
đổi `handoff/v1` → chuẩn của 113 khi có (research.md R-01); trước đó bộ nối thật gửi đúng `handoff/v1`.

Sổ bộ nối chọn theo `PartnerProfile.adapter` và `CUUNAN_INTEROP_MODE`:

| `INTEROP_MODE` | `adapter = simulator` | `adapter = real` |
|---|---|---|
| `tat` | không gửi; việc gửi ở `cho` | không gửi |
| `simulator` | bản giả lập | bản giả lập (giao diện ghi "mô phỏng"), kèm cảnh báo cấu hình |
| `real` | bản giả lập | bộ nối thật nếu đủ điều kiện mục 4; không thì không khởi động |

## 2. Hộp thư đi

```text
vòng lặp (luồng nền trong cuunan-api; trong cuunan-interop serve khi đã tách; bộ nối thật dừng khi chế độ OFFLINE, bộ nối giả lập trên 127.0.0.1 vẫn chạy):
    d = lấy một dòng state='cho' và next_attempt_at <= now, theo (priority, next_attempt_at), khóa dòng (Postgres: SKIP LOCKED; bộ nhớ, SQLite: UPDATE … WHERE state='cho' rồi kiểm số dòng bị đổi)
    nếu không delivery_preconditions(d): d.state = 'that_bai', last_error = 'HO_SO_KHONG_HIEU_LUC'; thẻ: that_bai; ghi INTEROP:DELIVERY_FAILED; tiếp
    d.state = 'dang_gui'; attempts += 1
    r = adapter.deliver(d, body, headers)                 # headers theo mục 3
    ghi INTEROP:DELIVERY_ATTEMPT
    ok    → d.state = 'xong', lưu acceptance_code; thẻ: da_gui + INTEROP:HANDOFF_SENT, INTEROP:HANDOFF_ACK
    retry → còn lượt: d.state = 'cho', next_attempt_at = now + min(2^attempts, 60) giây; hết lượt: như fail
    fail  → d.state = 'that_bai'; thẻ: that_bai; ghi INTEROP:DELIVERY_FAILED; phát sự kiện cho bàn trực
```

`delivery_preconditions(d)` chạy trước MỖI lần `deliver()`: hồ sơ ở `profile_version` (hoặc bản thu hẹp mới hơn) vẫn `hieu_luc` và vẫn nhận
`content_kind` cùng mọi trường của bản gửi; thỏa thuận còn hạn; các điều kiện ở mục 4 vẫn đủ. Một việc gửi có thể nằm trong hộp thư đi nhiều giờ
(OFFLINE, hoặc báo cáo thử lại trong 24 giờ), nên đối tác bị tạm dừng, bị thu hồi hay thỏa thuận hết hạn trong lúc đó thì gói không đi. Thiếu
một điều thì chuyển `that_bai` với `last_error = HO_SO_KHONG_HIEU_LUC`, ghi `INTEROP:DELIVERY_FAILED`, thẻ hiện "chưa gửi được, hãy gọi". Đây là
bước kiểm điều kiện thực thi cho một việc người đã duyệt, nên là hàm thuần riêng, không đi qua POL-019 với tác nhân `system` (dòng 2 của
POL-019 chặn tác nhân không phải người ở chiều đẩy).

Khóa chống trùng `(partner_id, idempotency_key)` duy nhất, nên hai lần đề xuất trùng không tạo hai dòng (AC-F36-25).

## 3. Mã băm thân (RFC 9530) ở đợt 1 và chữ ký đường truyền (RFC 9421) ở đợt 2

Đợt 1: yêu cầu đẩy đi trên TLS và chỉ có `Content-Type`, `Content-Digest`, `Idempotency-Key`; bản CAP đã ký trong gói đã có chữ ký của chính nó. Đợt 2 (T085, khi có đối tác thật) thêm hai tiêu đề chữ ký, ký bằng khóa vận chuyển `van_chuyen` (khóa phần mềm, công bố trong cùng bộ khóa với `cuunan_purpose = "transport"`), không ký bằng khóa `that`.

Mọi yêu cầu đẩy tới đối tác có:

| Tiêu đề | Giá trị |
|---|---|
| `Content-Type` | `application/xml` (gói EDXL-DE) |
| `Content-Digest` | `sha-256=:<base64>:` |
| `Idempotency-Key` | `InteropDelivery.idempotency_key` |
| `Signature-Input` (đợt 2) | `sig1=("@method" "@target-uri" "content-digest" "content-type" "idempotency-key");created=…;keyid="<key_id>";alg="rsa-v1_5-sha256"` (hoặc `ecdsa-p256-sha256`) |
| `Signature` (đợt 2) | `sig1=:<base64>:` ký bằng khóa vận chuyển `van_chuyen` |

Bản giả lập kiểm `Content-Digest` với thân, sai thì trả 400; từ đợt 2 còn kiểm chữ ký bằng bộ khóa công bố, sai thì trả 401. Bộ kiểm thử hợp đồng có ca sửa một byte của thân.

## 4. Điều kiện chạy bộ nối thật

Bộ nối thật của một đối tác chỉ được tạo khi đủ cả bốn: `CUUNAN_INTEROP_MODE = real`; `run_mode = ops` (F35); hồ sơ đối tác `hieu_luc` với
`adapter = real` và `delivery_url` dùng `https`; khóa ký `hieu_luc` có nhãn `that` (ký CAP). Từ đợt 2 (có chữ ký đường truyền) cần thêm khóa `van_chuyen` `hieu_luc`. Thiếu điều nào thì tiến trình in
"không khởi động bộ nối thật của <đối tác>: thiếu <điều kiện>" và dùng trạng thái `tat` cho đối tác đó (AC-F36-28).

Biến thêm vào `REAL_ADAPTER_VARS` của F35 (phòng diễn tập từ chối khởi động):

| Biến | Vi phạm khi |
|---|---|
| `CUUNAN_INTEROP_SIGNING_KEY_FILE`, `CUUNAN_INTEROP_SIGNING_CERT_FILE`, `CUUNAN_INTEROP_TOKEN_KEY_FILE`, `CUUNAN_INTEROP_TRANSPORT_KEY_FILE` | có giá trị |
| `CUUNAN_INTEROP_REAL_TONG_DAI_113_URL`, `…_TONG_DAI_112_URL`, `…_VNDMS_URL`, `…_IOC_TINH_URL` | có giá trị |
| `CUUNAN_INTEROP_MODE` | bằng `real` (`simulator`, `tat` được phép) |

## 5. Bản giả lập (`cuunan-interop sim`)

```text
cuunan-interop sim --partner tong_dai_113|tong_dai_112|vndms|ioc_tinh [--port 8300] [--fault delay=5|reject|duplicate|down|malformed]
```

- Nhận `POST /deliver`: kiểm `Content-Digest` (đợt 2: cả chữ ký đường truyền), lược đồ gói; trả mã tiếp nhận `MP-<113|112|VNDMS|IOC>-<6 số>`; nhận lại
  cùng `Idempotency-Key` và cùng `Content-Digest` thì 409 với mã cũ; cùng `Idempotency-Key` mà khác `Content-Digest` thì 422.
- Với thẻ: sau 30, 120, 300 giây `[Mục tiêu]` (chia theo tốc độ khi chạy cùng trình phát lại) gửi `da_nhan`, `da_dieu_luc_luong`, `da_dong`
  về `callback.status_url`, ký mã truy cập bằng khóa riêng của bản giả lập (hồ sơ mô phỏng trong `data/reference/interop/sim_partners.json`).
- Điểm điều khiển cục bộ `POST /_sim/fault` (chỉ nghe `127.0.0.1`) đổi chế độ lỗi lúc chạy; `GET /_sim/received` trả các gói đã nhận cho
  kiểm thử.
- Mọi trả lời có tiêu đề `X-Cuunan-Simulated: true`.

**Bản chạy 24/12/2026** (`backend/src/cuunan/interop/sim.py`): một bàn 113 mô phỏng trong tiến trình sau giao diện `PartnerDesk` (`deliver`,
`statuses`), không máy chủ, không cổng mạng. Mã `MP-113-000001` trở đi, các mốc trạng thái 30, 120, 300 giây như trên. Trạng thái do bên gửi hỏi, bàn
kia không gọi về. Kiểu hỏng: `het_gio` (= `delay`), `tu_choi` (= `reject`), `trung` (= `duplicate`), `mat_ket_noi` (= `down`), `sai_khuon` (= `malformed`),
đổi bằng `PUT /api/interop/desk`. Thử lại lùi dần như mục 2.

## 6. Luật gửi đối tác POL-019 (`GUI_DOI_TAC`)

**Bản chạy 24/12/2026** (`backend/src/cuunan/policy/rules/pol_019_gui_doi_tac.py`, docs/POLICY.md): có các dòng 2, 8, 9, 11, 12, 14 của bảng dưới, cộng ba
điều kiện mới: chỉ bàn mô phỏng (xin kết nối thật thì `CHAN`), chỉ việc an ninh, không còn số điện thoại hay thư điện tử trong chữ. Danh sách trường
nằm trong luật thay cho hồ sơ đối tác. Các dòng về hồ sơ, thỏa thuận, vùng, kênh lấy theo yêu cầu và CAP chưa có.

Số POL-019 do sổ cấp mã ngày 10/12 của F18 cấp cho `GUI_DOI_TAC` (F36, T081). Luật là hàm thuần theo khuôn của F18: không đọc đồng hồ,
không gọi kho; mọi giá trị luật dựa vào do bộ nạp ngữ cảnh đặt từ kho rồi ghi đè lên khóa bên gọi gửi (F18 FR-016, data-model mục 1.2).
Luật viết kiểu danh sách cho phép: chỉ loại tác nhân và chiều đã liệt kê mới đi tiếp; loại tác nhân mới (kể cả chủ thể nút của F34) rơi vào
`CHAN` cho tới khi có người thêm vào luật.

Khóa của `payload`:

| Khóa | Ai đặt | Ý nghĩa |
|---|---|---|
| `partner_id`, `profile_version`, `direction` (`day` hay `keo`), `content_kind`, `field_names`, `includes_contact`, `approval_id`, `doc_status` | bên gọi | Điều bên gọi đề nghị; luật chỉ coi là đề nghị, không là bằng chứng |
| `profile_status` | bộ nạp | Trạng thái hồ sơ ở `profile_version` (hoặc bản thu hẹp mới hơn) trong kho |
| `agreement_valid` | bộ nạp | `bool`: thỏa thuận còn hạn; bộ nạp so với đồng hồ chung, luật chỉ đọc giá trị |
| `allowed_field_names`, `free_text_field_names` | bộ nạp | Tên trường hồ sơ cho phép; trong đó, trường văn bản tự do (theo danh mục trường) |
| `allow_contact` | bộ nạp | Hồ sơ có cho gửi số liên lạc |
| `accepts` | bộ nạp | Các `content_kind` hồ sơ nhận |
| `sensitive_field_names` | bộ nạp | Các tên trường nhạy cảm theo danh mục trường (`vulnerable`, `message_text_redacted`) |
| `sensitive_ack` | bộ nạp | Các trường nhạy cảm người duyệt đã đánh dấu, lấy từ bản duyệt `approval_id` trong kho; không có bản duyệt thì rỗng |
| `incident_in_area` | bộ nạp | `bool`: sự vụ (hay báo cáo) nằm trong `area` của hồ sơ; với CAP, đúng khi mọi `area` của bản tin nằm trong vùng của hồ sơ |
| `location_precision` | bộ nạp | Mức làm tròn vị trí áp cho hành động này (`chinh_xac`, `luoi_100m`, `tam_xa`): chiều kéo lấy `location_precision_pull`, chiều đẩy lấy `location_precision_handoff` của hồ sơ |
| `approver_role` | bộ nạp | Vai của người duyệt, lấy từ bản duyệt `approval_id` trong kho; người duyệt là `Actor` đã xác thực của F26. Không có bản duyệt thì rỗng |
| `adapter_kind` (`real`, `simulator`), `run_mode`, `key_label` | bộ nạp | Từ hồ sơ, cấu hình chạy (F35) và khóa ký đã chọn |

Áp cho `ProposedAction.action == "GUI_DOI_TAC"`. Kiểm theo thứ tự, gặp kết luận đầu tiên thì dừng:

| # | Điều kiện | Kết luận |
|---|---|---|
| 1 | `direction` ∉ {`day`, `keo`} | `CHAN` |
| 2 | `direction == "day"` và `actor_kind != human` | `CHAN` |
| 3 | `direction == "keo"` và `actor_kind != partner` | `CHAN` |
| 4 | `profile_status != hieu_luc` hoặc không `agreement_valid` | `CHAN` |
| 5 | `content_kind` ∉ `accepts` | `CHAN` |
| 6 | `content_kind == "cap"` và `location_precision != chinh_xac` | `CHAN` |
| 7 | không `incident_in_area` | `CHAN` |
| 8 | `field_names` có tên ngoài `allowed_field_names` | `CHAN` |
| 9 | `includes_contact` và không `allow_contact` | `CHAN` |
| 10 | `content_kind == "mcp_tool"` và `field_names` có tên thuộc `free_text_field_names` | `CHAN` |
| 11 | `doc_status == "Actual"` và (`adapter_kind == "simulator"` hoặc `run_mode == "drill"` hoặc `key_label != "that"`) | `CHAN` |
| 12 | `direction == "day"` và `approver_role` ∉ {`chi_huy`, `chi_huy_tinh`} (kể cả không có bản duyệt) | `HOI_NGUOI` |
| 13 | `direction == "day"` và `field_names` có tên thuộc `sensitive_field_names` mà chưa thuộc `sensitive_ack` | `HOI_NGUOI` |
| 14 | còn lại | `CHO_PHEP` |

Dòng 6: bản CAP mang tọa độ từng sự vụ cỡ 1 m, bản đã ký không chiếu lại được, nên đối tác chỉ ở mức `luoi_100m` hay `tam_xa` (của chiều đang xét: `location_precision_handoff` khi đẩy, `location_precision_pull` khi kéo) không nhận
CAP. Gói `package` có nhúng CAP được xét như `cap`. Không muốn vậy thì dựng bản CAP riêng cho đối tác theo mức làm tròn của hồ sơ, và bản
đó cũng phải được duyệt.

Kiểm thử `backend/tests/policy/test_pol_019_gui_doi_tac.py` có một ca cho mỗi dòng và ca biên cho thứ tự (ví dụ thiếu duyệt và có trường
lạ thì `CHAN`, không phải `HOI_NGUOI`). Thêm hai ca:

- `actor_kind = partner`, `direction = day` ra `CHAN` (dòng 2); `content_kind = cap` với hồ sơ có mức vị trí của chiều đó là `luoi_100m` ra `CHAN` (dòng 6); một loại tác nhân chưa biết cũng ra `CHAN`.
- Payload tự khai `approver_role = chi_huy` mà kho không có bản duyệt cho `approval_id`: bộ nạp ghi đè thành rỗng, kết luận `HOI_NGUOI`.
- Thẻ có `vulnerable` hay `message_text_redacted` trong `field_names` mà bản duyệt chưa đánh dấu trường đó (`sensitive_ack`): `HOI_NGUOI` (dòng 13); đã đánh dấu đủ: `CHO_PHEP`; payload tự khai `sensitive_ack` bị bộ nạp ghi đè.

POL-019 không thay POL-006: nội dung báo cáo vẫn qua `XUAT_BAO_CAO` và POL-006 trước khi ký và đóng gói (research.md Q3).

## 7. Bộ kiểm thử hợp đồng (`backend/tests/interop/contract/`)

Tham số `adapter` ∈ {`simulator`, `real`}; `real` cần `CUUNAN_INTEROP_REAL_<LOẠI>_URL` và khóa thật, thiếu thì `pytest.skip("chưa có kết nối thật")`.
Ca cho mỗi đối tác: gửi gói hợp lệ nhận mã; gửi lại cùng khóa nhận cùng mã; thân bị sửa bị từ chối; gói hết hạn bị từ chối; chế độ `delay`
(bộ nối hết giờ rồi thử lại), `reject` (thất bại hẳn), `duplicate`, `down` (thử lại tới hết lượt), `malformed` (trả lời sai khuôn là `retry`
một lần rồi `fail`). Kết quả bản thật khi chưa có kết nối là "bỏ qua", không bao giờ là "đạt" (AC-F36-26).
