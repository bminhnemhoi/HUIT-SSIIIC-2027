# Nghiên cứu (Research): F32 — Điểm danh an toàn do người kích hoạt

**Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đối chiếu mã ở commit `3b461f6` ngày 10/12/2026.

## R-01 Không tự kích hoạt và luật chặn

**Câu hỏi**: làm sao bảo đảm không đường nào gửi được một đợt mà thiếu người chỉ huy duyệt?

**Quyết định**: ba lớp. (1) Không có mã nào tạo đợt ngoài điểm HTTP soạn nháp do người gọi; `tick`, bộ nghe cảnh báo và bộ
nghe sự vụ không gọi tới gói `checkin/`. (2) Hàm duyệt kiểm vai `chi_huy` (F26) trước mọi việc khác. (3) Mỗi tin của đợt là
một `ProposedAction` hành động `GUI_TIN_DAN` có `payload.kind = "diem_danh"`, `round_id`, `approver_id`, `approver_role`;
một luật mới của F18 trả `CHAN` khi `kind = "diem_danh"` mà thiếu người duyệt vai `chi_huy` hoặc đợt không ở trạng thái đã
duyệt. Số luật lấy ở sổ đăng ký `docs/POLICY.md` khi gộp; POL-011 đã được giữ cho luật đặt lại demo (nghiên cứu R1 của F18),
nên số dự kiến là POL-012 và tên tệp tạm là `pol_012_checkin_approval.py`.

**Lý do**: lớp (3) chặn cả khi ai đó gọi thẳng hàm xếp tin vào hàng đợi; dùng lại `GUI_TIN_DAN` để không đổi hợp đồng
`ProposedAction` của F01, và POL-002 (mẫu đã duyệt, dòng tin tự động) tự áp dụng.

**Đã loại**: thêm hành động mới `GUI_DIEM_DANH` vào `ProposedAction` (đổi hợp đồng của F01, không thêm được gì mà payload
không làm được); chỉ kiểm vai ở điểm HTTP (không chặn được lời gọi nội bộ).

## R-02 Danh sách nhận tin

**Quyết định**: từ sổ hộ của F38, lấy hộ trong vùng (điểm trong đa giác, hoặc thôn thuộc danh sách; hộ chỉ có tâm thôn tính
theo thôn), rồi xếp mỗi hộ vào đúng một trong năm loại theo thứ tự: đang trong đợt khác chưa đóng → đang có sự vụ mở (liên
kết hộ–sự vụ còn hiệu lực, sự vụ chưa đóng) → không có liên hệ → liên hệ dùng chung (cùng `contact_ref` với hộ khác trong sổ)
→ liên hệ riêng. Chỉ loại cuối nhận tin.

**Lý do**: một câu "Ổn" từ liên hệ dùng chung không biết thuộc hộ nào; ghép đoán là trái quy tắc "không tự ghép khi không
chắc" của F38. Hộ có sự vụ mở đã có luồng tin của F16.

**Đã loại**: gửi cho liên hệ dùng chung một tin liệt kê nhiều hộ và đòi trả lời kèm mã hộ (người dân khó trả lời đúng lúc khẩn
cấp; câu sai lại phải người xử lý).

## R-03 Gửi tin qua hàng đợi tin ra của F16

**Câu hỏi**: tin điểm danh không thuộc sự vụ nào, không có mã phiếu, trong khi `CitizenMessage` bắt buộc `ticket_code`.

**Quyết định**: thêm hợp đồng `CheckInMessage` (mã đợt thay mã phiếu, khóa liên lạc, kênh, mã mẫu, phiên bản, bản đầy đủ, bản
SMS, `automated = True`) ở `comms/models.py`; hàng đợi tin ra của F16 nhận `CitizenMessage | CheckInMessage`. Khóa chống gửi
trùng: `sha256(contact_ref | round_id | template_id | 0)`. Bộ nối kênh của F05 gửi bản SMS khi kênh là SMS.

**Lý do**: không giả mã phiếu (tra cứu mã phiếu của F16 sẽ nhầm); khóa chống gửi trùng theo đợt bảo đảm AC-F32-02 khi tiến
trình gửi khởi động lại.

**Đã loại**: gửi thẳng qua bộ nối, không qua hàng đợi (mất thử lại, mất rơi về SMS, mất chống trùng).

## R-04 Định tuyến câu trả lời

**Quyết định**: mở rộng định tuyến câu trả lời ngắn của F16: bảng `reply_prompt` thêm cột `kind` (`su_vu` hoặc `diem_danh`)
và `round_id`. Với một liên hệ, câu trả lời ngắn thuộc **câu hỏi gần nhất** còn trong cửa sổ hiệu lực. Câu hỏi gần nhất là
điểm danh thì F32 nhận dạng: bỏ dấu, viết thường, gộp khoảng trắng, so nguyên câu với danh sách từ khóa (spec mục Giả định);
câu dài hơn 40 ký tự không bao giờ khớp. Không khớp thì trả `NOT_A_REPLY` để cổng xử lý như tin mới, và F32 ghi kết quả "trả
lời khác" cho người nhận.

**Lý do**: tránh "1" bị đọc thành "pin 1%" của F16 khi liên hệ vừa được hỏi điểm danh; một câu cứu không bao giờ bị nuốt.

**Đã loại**: chữ cái A/B/C thay cho số (dễ gõ nhầm trên bàn phím phím số của điện thoại cũ); hỏi lại "bạn trả lời câu nào"
(thêm một vòng trong lúc khẩn cấp).

## R-05 "Cần giúp" vào cổng kèm gợi ý của hộ

**Câu hỏi**: câu "2" không có vị trí hay số người. Đi qua cổng như tin thường thì sự vụ thiếu vị trí và bị xếp thấp.

**Quyết định**: F32 gọi hàm nhận tin của F05 với nguyên văn câu trả lời và kênh của nó, rồi ghi bảng `checkin_message_link`
(mã tin, mã hộ, mã đợt). Sau bước trích xuất, hàm `apply_household_hint` đọc bảng này và **chỉ điền trường còn trống**: vị trí
(khi độ phân giải là không rõ) lấy từ nhà hoặc tâm thôn với nguồn `so_ho`; `people_count` khi rỗng; `vulnerable` hợp với cờ
của hộ; `contact_lost` giữ nguyên. Không bao giờ xóa hay đè dữ kiện người dân đã nêu. Sau đó tin đi tiếp gộp trùng (F09), xếp
ưu tiên (F11), duyệt như mọi tin; F38 gắn sự vụ với hộ theo mã hộ (cách gắn mới `diem_danh`).

**Lý do**: giữ một đường vào duy nhất (cổng F05) nên có biên nhận, mã phiếu, gộp trùng với tin người thân đã báo
(AC-F32-13); dữ kiện của hộ là thông tin xã đã có, có nguồn, nên xếp ưu tiên đúng (AC-F32-11).

**Đã loại**: tạo sự vụ thẳng từ hộ như sự vụ kiểm tra của F38 (bỏ qua gộp trùng, mất mã phiếu cho người trả lời); thêm trường
`household_ref` vào `RawMessage` (đổi hợp đồng của F01; bảng liên kết làm được cùng việc). Nếu chủ F01 và chủ F05 muốn trường
riêng, đổi sau mà không đổi hành vi (câu hỏi Q4).

## R-06 Ghi sổ hộ từ câu trả lời

**Quyết định**: "Ổn" gọi `record_status` của F38 với `o_lai_an_toan`, nguồn `dan_tra_loi`, hạn theo F38; "Đã sơ tán" với
`da_so_tan`. Hộ có sự vụ mở (F38 từ chối ghi "an toàn") thì F32 thêm bằng chứng "người dân báo ổn qua điểm danh" vào sự vụ và
đưa vào hàng chờ duyệt của F13, giống cách F16 xử lý câu "an toàn" tới sự vụ đang xử lý. Câu sau thay câu trước; mỗi câu một
`CHECKIN:REPLY`.

**Đã loại**: F32 tự giữ trạng thái hộ riêng (hai nguồn sự thật cho cùng một hộ).

## R-07 Thời hạn và đồng hồ

**Quyết định**: đợt sang `dang_cho` và đặt `first_delivered_at` khi hàng đợi tin ra báo tin đầu tiên `da_gui`. `tick` của
`CommandCenter` đóng đợt có `first_delivered_at + thời hạn ≤ bây giờ`. Đồng hồ là đồng hồ hệ thống (giờ kịch bản khi phát lại).

**Lý do**: ở chế độ mất mạng, đếm từ lúc duyệt sẽ đóng đợt trước khi ai nhận được tin, rồi coi như "không trả lời".

## R-08 Bộ giả lập trả lời

**Quyết định**: `CheckInSimulator(seed, distribution, delay_range)` tạo câu trả lời cho mọi người nhận trên kênh giả lập, theo
hạt giống, gửi qua hàm nhận tin của F05 với bộ nối giả lập, mang cờ `simulated`. Tỉ lệ mặc định: 55% "1", 15% "3", 8% "2",
5% câu dài khác, 17% im lặng; độ trễ 1–15 phút theo giờ kịch bản. Đây là giả định để diễn tập, gắn nhãn "mô phỏng". Từ chối
chạy khi đợt có bất kỳ người nhận nào trên bộ nối kênh thật.

**Lý do**: luật "mỗi kết nối ra ngoài phải có bản giả lập" (`docs/tong-the/02-kien-truc.md` mục 8); demo Chung kết cần đủ luồng
mà không có điện thoại thật.

## R-09 Hiệu năng bản xem trước

**Quyết định**: dùng chỉ mục lưới 200 m của sổ hộ (F38) để lọc ô giao với hộp bao của đa giác, rồi kiểm điểm trong đa giác
cho hộ trong các ô đó; đếm liên hệ dùng chung bằng một bảng đếm theo `contact_ref` dựng khi nạp sổ.

**Lý do**: SC-006 (2.000 hộ trong ≤ 1 giây) không cần thư viện mới.

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Ai trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Số chính thức của luật "điểm danh cần người chỉ huy" | Chủ F18 (sổ `docs/POLICY.md`) | **Đã chốt**: POL-012 (sổ mã luật của `docs/POLICY.md` giữ số này cho F32; dùng từ `policy-2026.12.18.2`) |
| Q2 | Thời hạn mặc định, cửa sổ trả lời muộn | Vai A, sau khi hỏi cán bộ xã | **Đã chốt 19/12/2026 (Minh, Vai A): giữ mặc định** 60 phút (30/60/120), 24 giờ |
| Q3 | Danh sách từ khóa và câu chữ mẫu `DIEM_DANH` | Vai A (duyệt cùng bộ mẫu của F16) | **Đã chốt 19/12/2026 (Minh, Vai A)**: giữ từ khóa mặc định (1, on, ok, van on; 2, can giup, cuu, giup; 3, da so tan, so tan roi); duyệt nguyên văn câu chữ phiên bản `2026.12.18.1` |
| Q4 | Chủ F01, F05 có muốn trường gợi ý hộ trong tin thay cho bảng liên kết? | Minh (F01), Tiến (F05) | Không; dùng `checkin_message_link` |
| Q5 | Cách gắn mới `diem_danh` trong `HouseholdLink` của F38 | Tiến (F38) | **Đã có** trong `LinkMethod` của F38; F32 dùng từ 18/12/2026 |

Q2, Q3 chốt ngày 19/12/2026: mẫu `DIEM_DANH` ghi người duyệt `vai_a`, ngày `2026-12-19`
(`backend/tests/test_checkin_models.py::test_shipped_template_approved_by_vai_a`). Đổi câu chữ thì nâng phiên bản và để
trống người duyệt: POL-002 trả "hỏi người" cho tới khi duyệt lại (AC-F32-10). Đồ gá `checkin_template` cố định mẫu đã duyệt
trong phạm vi một kiểm thử để kiểm thử không phụ thuộc lần duyệt thật.

## Ghi chú cài đặt (18/12/2026, Claude, Minh chưa rà)

- **R-03**: hàng đợi tin ra của F16 hiện chỉ là danh sách `store.outbox`, không thử lại, không chống trùng, nên đợt có hàng đợi
  riêng (`OutboxItem` trong `checkin/models.py`) với đúng khóa chống gửi trùng của R-03. Mỗi tin vẫn có một bản ghi `OUTBOX`
  mang dấu vết của cổng (`policy`, `policy_version`) và khóa chống lặp của nhật ký. Kênh nhận tin rồi mà tiến trình tắt trước
  khi ghi "đã gửi" thì lần chạy sau gửi lại đúng tin đó: bảo đảm "ít nhất một lần", không mất tin; trùng chỉ xảy ra trong
  khoảng hở đó (AC-F32-02 đo trên trường hợp dừng giữa hai tin).
- **R-04**: bảng `reply_prompt` và bộ định tuyến của F16 chưa nối vào `CommandCenter` (PR #99 còn nháp, dựng trên kiến trúc
  tiếp nhận cũ). Bộ nối kênh gọi `CommandCenter.receive(text, channel, at, contact_ref=...)`; câu hỏi gần nhất là tin điểm
  danh mới nhất đã giao tới liên hệ mà đợt còn chờ, hoặc đã đóng chưa quá 24 giờ. Khi PR #99 vào, so "câu hỏi gần nhất" giữa
  tin sự vụ của F16 và tin điểm danh theo lúc gửi.
- **R-08, luật diễn tập**: ngoài phát lại, CAP `Exercise` hoặc `Test` (mặc định GĐ1) cũng ép cả đợt sang bộ nối giả lập,
  kể cả khi bộ nối thật đã đăng ký (`backend/tests/test_checkin_rounds.py::test_exercise_never_reaches_real_connector`). Bộ
  giả lập đếm "số hộ đặt dưới bộ giả lập" (cả hộ được giả lập im lặng), không phải số câu trả lời.
- **R-09**: chưa cần chỉ mục lưới: vòng lặp thẳng trên 2.000 hộ đo được 2 ms (mục Số đo bên dưới).
- **AC-F32-13**: không tự gộp; sự vụ mới nhận cờ "có thể trùng" loại `CUNG_HO` (thêm vào F09) tới mọi sự vụ mở đang gắn với
  hộ, người trực chọn gộp hay tách.

## Số đo (18/12/2026, Claude, Minh chưa rà)

Máy dev của đội (Windows 11), chỉ bộ quy tắc, không mô hình, không mạng; mã commit 8b91df3. Chưa đo trên laptop demo.

| SC | Cách đo | Kết quả |
|---|---|---|
| SC-001 | Mọi kiểm thử của F32 và POL-012; `backend/tests/policy/test_pol_012_checkin_approval.py::test_checkin_needs_commander` | 0 tin điểm danh ra khi thiếu người duyệt `chi_huy` |
| SC-002 | `backend/tests/test_checkin_rounds.py::test_each_contact_gets_one_message`: 200 hộ, dừng sau 80 tin, dựng lại dịch vụ từ kho, gửi tiếp | 200/200 hộ nhận đúng một tin, 0 trùng |
| SC-003 | `backend/tests/test_checkin_perf.py::test_checkin_latency_and_preview`: 40 câu "2" | p95 12 ms, trung vị 9 ms từ lúc nhận tới lúc sự vụ vào hàng đợi |
| SC-004 | `backend/tests/test_checkin_rounds.py::test_silence_is_not_safety` và phát lại S1 | 0 hộ thành "an toàn" vì im lặng; S1: 14 hộ im lặng vẫn "chưa trả lời" |
| SC-005 | `backend/tests/test_checkin_s1_replay.py::test_s1_checkin_raises_coverage` | Độ phủ 34/92 → 61/92 sau 20 phút trên lớp ngập minh họa (18/12); 11/24 → 14/24 trên ảnh vệ tinh (02/01/2027) (hai bảng ở quickstart.md bước 4) |
| SC-006 | `backend/tests/test_checkin_perf.py::test_checkin_latency_and_preview`: 2.000 hộ | Bản xem trước 2 ms |
