# F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái sự vụ

<!--
  Spec của dự án [Tên dự án], viết theo mẫu .specify/templates/overrides/spec-template.md.
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: chạy tools/check_specs.py với đối số specs/001-domain-state-machine
-->

**Mã tính năng**: F01
**Mô-đun**: M2 (dùng chung cho mọi mô-đun)
**Giai đoạn**: GĐ0 + GĐ1 + GĐ2+
**Cỡ**: M
**Vai phụ trách**: Vai B (backend và điều phối); phối hợp Vai E (viết kiểm thử), Vai D (định vị và bàn trực), Vai C (điểm gọi xếp mức của F11)
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/001-domain-state-machine/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Minh (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F01); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, II, III, VI, XI); `docs/kien-truc/README.md` mục 5 và 6; ADR-0001, ADR-0003, ADR-0007, ADR-0008

## Tóm tắt

F01 là ngôn ngữ chung của cả hệ thống: từ vựng nghiệp vụ, 15 hợp đồng dữ liệu có kiểm tra ngữ nghĩa, và
máy trạng thái 16 trạng thái của sự vụ với một hàm chuyển trung tâm. Hàm này kiểm bất biến I1–I7 trước,
rồi ghi đúng một bản ghi nhật ký. Người dùng trực tiếp là lập trình viên của cả năm vai. Người hưởng lợi
gián tiếp là cán bộ trực xã, người chỉ huy và người dân, vì các bảo đảm an toàn quan trọng nhất được chặn
ở lớp dữ liệu chứ không dựa vào giao diện: chỉ người chỉ huy giao đội, chỉ người hạ P1, chỉ người bác bỏ.

GĐ0 (Vòng Loại 12/12/2026) chốt hợp đồng và máy trạng thái, đồng thời vá ba lỗ hổng đã được kiểm chứng
độc lập ngày 10/12/2026: hệ thống tự hạ P1 khi xếp lại, sự vụ P1 bị hệ thống tự đẩy vào `ESCALATED` rồi kẹt
ở đó, và tọa độ ngoài địa bàn vẫn được nhận rồi được giao đội. Hai lỗi đầu nằm trong ba lỗi an toàn phải sửa
trước 16:00 ngày 11/12 của bản ý tưởng chung (#13, mục 5 và mục 9); lỗi thứ ba là việc GĐ0 số 3 ở mục 9. GĐ1 (Chung kết 08/01/2027) thêm kiểm thử
thuộc tính trên 1.000 chuỗi chuyển ngẫu nhiên, bảng tác nhân cho từng chuyển, lối ra khỏi `ESCALATED`, ghi
nhật ký nguyên tử và đủ kiểm tra ngữ nghĩa cho cả 15 hợp đồng. GĐ1 cũng nhận yêu cầu đổi hợp đồng của F05, F19, F38
(User Story 8); GĐ2+ (sau Chung kết) nhận yêu cầu của F29, F31, F33, F34, F35, F36 (User Story 9, 10).

## Clarifications

### Phiên 2026-12-10

- H: Tiêu chí "P1 phải có luật `R_TINH_MANG_*`" (AC-F01-02) có áp cho mức P1 do người đặt không? → Đ: Không.
  Chỉ P1 do hệ thống đặt bắt buộc có ít nhất một luật tính mạng. P1 do người đặt (ghi đè) được phép không có
  luật, nhưng bắt buộc có lý do ghi đè (AC-F01-13). Căn cứ: hiến pháp nguyên tắc I (người quyết định) và
  kiểm tra hiện có của `TriageDecision`.
- H: Ai được đưa sự vụ vào `ESCALATED`, và sự vụ ra khỏi `ESCALATED` bằng đường nào? → Đ: Chỉ người chỉ huy
  (`chi_huy`); hệ thống chỉ phát cảnh báo khi thiếu đội hoặc khi P1 quá hạn (tài liệu kiến trúc mục 5, chuyển
  số 19). GĐ0 giữ nguyên 24 chuyển và chỉ thêm điều kiện về tác nhân, để không đổi bảng chuyển ngay trước giờ
  đóng băng mã. Lý do cách sửa này đủ cho lỗi "P1 kẹt sau leo thang" ở GĐ0: đối chiếu mã ngày 10/12/2026, nơi
  duy nhất đưa sự vụ vào `ESCALATED` là bước đề xuất điều động do hệ thống chạy, và chưa có thao tác nào của
  người dẫn vào trạng thái này. Khi hệ thống thôi tự leo thang, không sự vụ nào vào được `ESCALATED` trong
  demo, nên không còn ngõ cụt; sự vụ P1 thiếu đội ở lại hàng chờ xã và được xét lại ở lần đề xuất sau. GĐ1 thêm hai chuyển ra: `ESCALATED → TRIAGED` (người chỉ huy trả sự vụ về hàng chờ xã khi có
  đội) và `ESCALATED → RESOLVED` (người xác nhận đã an toàn), nâng bảng lên 26 chuyển. Danh mục tính năng và
  tài liệu kiến trúc được cập nhật trong cùng thay đổi, sau khi Vai A duyệt.
- H: "Tọa độ ngoài địa bàn" (AC-F01-03) được so với vùng nào? → Đ: Với khung bao của các tỉnh hoạt động đã
  cấu hình cho bản triển khai. GĐ0 là tỉnh Đắk Lắk sau sắp xếp ngày 1/7/2025, cộng biên đệm 10 km
  [Mục tiêu]. Khi bản triển khai chưa cấu hình vùng thì chỉ so với khung lãnh thổ Việt Nam. Tin có tọa độ
  ngoài địa bàn không bị bỏ: tọa độ bị gạt và sự vụ chờ hỏi lại vị trí. GĐ1 thay khung bao bằng đường ranh
  giới hành chính.

### Phiên 2026-12-10 (tối, sau khi PR #46 gộp vào nhánh tích hợp, merge `756a361`)

- H: Bảng chuyển hiện có bao nhiêu chuyển, và câu trả lời về lối ra khỏi `ESCALATED` ở phiên trên còn đúng không? → Đ: 26
  chuyển. Theo D3, Vai A giữ lối ra của nhánh sửa lỗi cho 12/12: ngoài 24 chuyển cũ có `ESCALATED → PROPOSED` (hệ thống:
  có đội xã rảnh thì bộ giải đề xuất như sự vụ ở hàng chờ) và `ESCALATED → RESOLVED` (chỉ người, khi người dân đã an
  toàn). Chỉ người chỉ huy đưa sự vụ vào `ESCALATED`, thông điệp lỗi mang mã I4, nên không còn sự vụ kẹt. Câu trả lời ở
  phiên trên được thay ở hai điểm: không còn "GĐ0 giữ nguyên 24 chuyển", và `ESCALATED → TRIAGED` chưa có. Tuần 13–19/12,
  T036 chốt bộ chuyển cuối khỏi `ESCALATED` (có thêm `ESCALATED → TRIAGED` hay không) và T042 sửa số chuyển trong tài
  liệu kiến trúc (tài liệu trên nhánh tích hợp đã ghi 26 chuyển).
- H: Vùng hoạt động lấy từ đâu, và hợp đồng làm gì với tọa độ ngoài địa bàn? → Đ: Theo D7, chỉ có một định nghĩa vùng,
  đúng như mã đã gộp ở PR #46: hợp các khung bao huyện cũ hợp thành tỉnh mới đã cấu hình (GĐ0: Đắk Lắk mới gồm Đắk Lắk
  cũ và Phú Yên cũ), dựng từ danh sách tỉnh hoạt động trong cấu hình. Không có khung tọa độ cấu hình riêng và không có
  biên đệm 10 km. Phép thử chỉ sai về phía "trong địa bàn": một dải sát biên ngoài tỉnh có thể bị tính là trong. Hợp đồng
  vị trí không ném lỗi với tọa độ ngoài địa bàn; nó giữ tọa độ kèm kết quả kiểm địa bàn (hợp đồng C2 với bàn trực) để
  người trực xác minh. Vị trí như vậy không dùng được để điều đội, yêu cầu đã trích ghi thiếu `location`, nên sự vụ vào
  `NEED_INFO` và người dân được hỏi lại vị trí. Tọa độ ngoài lãnh thổ Việt Nam vẫn bị từ chối như cũ. Chưa cấu hình tỉnh
  nào thì không kết luận "ngoài địa bàn". Nhánh tích hợp bản đồ dùng lại định nghĩa này khi gộp (F08-T001). Câu trả lời
  về khung bao và biên đệm ở phiên trên được thay bằng câu này.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

### User Story 1 — Chặn chuyển trạng thái sai và ghi đúng một bản ghi nhật ký [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: lập trình viên của mọi vai (trực tiếp); cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) (gián tiếp)

Mọi bước xử lý (tiếp nhận, gộp, xếp ưu tiên, điều động, đội hiện trường, người duyệt) chỉ đổi trạng thái sự
vụ qua hàm chuyển trung tâm. Hàm này kiểm chuyển có trong bảng chuyển hợp lệ, kiểm tác nhân đủ quyền theo
bất biến, rồi mới ghi đúng một bản ghi vào nhật ký quyết định. Chuyển bị từ chối không đổi trạng thái và
không để lại bản ghi nào.

**Vì sao ưu tiên này**: Đây là chỗ duy nhất bảo đảm "AI đề xuất, con người quyết định" ở tầng dữ liệu. Lớp
này mà hở thì mọi giao diện và luật chính sách phía trên đều có thể bị vượt qua.

**Kiểm thử độc lập**: Dựng sự vụ tổng hợp ở từng trạng thái, gọi hàm chuyển với từng loại tác nhân, đếm bản
ghi nhật ký và kiểm chuỗi băm. Không cần giao diện, mạng hay mô hình ngôn ngữ.

**Kịch bản chấp nhận**:

1. **AC-F01-01** — **Given** sự vụ ở `TRIAGED`, **When** gọi chuyển thẳng sang `ASSIGNED`, **Then** hệ thống từ chối với lỗi chuyển không hợp lệ và không ghi bản ghi nhật ký nào.
2. **AC-F01-05** — **Given** sự vụ ở `PROPOSED`, **When** tác nhân hệ thống hoặc cán bộ trực (`truc_xa`) chuyển sang `ASSIGNED`, **Then** bị từ chối với lỗi nêu I1; **When** người chỉ huy (`chi_huy`) chuyển, **Then** sự vụ vào `ASSIGNED`.
3. **AC-F01-06** — **Given** sự vụ ở `UNCONFIRMED` chưa có bằng chứng gọi lại thành công, **When** chuyển sang `CONFIRMED`, **Then** bị từ chối với lỗi nêu I2; **When** đã có bằng chứng loại `goi_lai` với kết quả `xac_nhan`, **Then** chuyển thành công.
4. **AC-F01-07** — **Given** sự vụ ở `REVIEW`, **When** tác nhân hệ thống chuyển sang `REJECTED`, **Then** bị từ chối với lỗi nêu I6.
5. **AC-F01-08** — **Given** một sự vụ mới đi hết chuỗi `RECEIVED → NORMALISED → CLUSTERED → UNCONFIRMED → TRIAGED`, **When** mỗi bước gọi hàm chuyển trung tâm, **Then** nhật ký có đúng bốn bản ghi đổi trạng thái theo đúng thứ tự và chuỗi băm kiểm chứng hợp lệ.
6. **AC-F01-09** — **Given** toàn bộ mã nghiệp vụ, **When** rà mọi chỗ đặt trạng thái sự vụ, **Then** không có chỗ nào gán trạng thái trực tiếp ngoài hàm chuyển trung tâm, và sự vụ mới luôn bắt đầu ở `RECEIVED`.
7. **AC-F01-10** — **Given** một sự vụ P1 ở `TRIAGED` và không còn đội xã phù hợp, **When** hệ thống lập đề xuất điều động, **Then** sự vụ vẫn ở `TRIAGED`, nằm trong danh sách chưa có đội, nhật ký có một bản ghi cảnh báo thiếu đội và bàn trực nhận cảnh báo; **When** tác nhân hệ thống tự chuyển sự vụ sang `ESCALATED`, **Then** bị từ chối, chỉ người chỉ huy (`chi_huy`) chuyển được.

---

### User Story 2 — Hợp đồng dữ liệu có kiểm tra ngữ nghĩa và vùng hoạt động [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: lập trình viên của mọi vai (trực tiếp); người dân gửi tin và cán bộ trực bàn xã (`truc_xa`) (gián tiếp)

Mọi bàn giao giữa các bước là một hợp đồng dữ liệu cấm trường lạ và có kiểm tra ngữ nghĩa, không chỉ kiểm
cấu trúc. Hai kiểm tra tối thiểu của hiến pháp nằm ở đây: P1 do hệ thống đặt phải có luật tính mạng; tọa độ
ngoài địa bàn thì hỏi lại người dân chứ không tự đoán. Tin thật thường viết không dấu, dùng tên huyện, tỉnh
cũ và có khi dán nhầm ghim vị trí. Hệ thống phải giữ tin, không dùng tọa độ sai và hỏi lại.

**Vì sao ưu tiên này**: Trong lần kiểm tra ngày 10/12/2026, một tin thử mang tọa độ Hà Nội vẫn được nhận và
được giao cho đội cách 941,8 km [Đã đo: kiểm tra độc lập lớp bản đồ ngày 10/12/2026]. Lỗi kiểu này làm hội
đồng mất niềm tin ngay trong buổi demo.

**Kiểm thử độc lập**: Khởi tạo từng hợp đồng với dữ liệu tổng hợp hợp lệ, sai cấu trúc và đúng cấu trúc
nhưng sai nghĩa; phát một tin thử qua bước tiếp nhận ở chế độ OFFLINE.

**Kịch bản chấp nhận**:

1. **AC-F01-13** — **Given** một `TriageDecision` mức P1 do người đặt (`decided_by = human`) mà không có luật tính mạng, **When** khởi tạo mà không có lý do ghi đè, **Then** bị từ chối; **When** có lý do ghi đè, **Then** hợp lệ.
2. **AC-F01-02** — **Given** một `TriageDecision` có `category = P1` mà `rule_hits` không chứa luật `R_TINH_MANG_*`, **When** khởi tạo đối tượng, **Then** validator từ chối.
   Phạm vi: áp cho P1 do hệ thống đặt; P1 do người đặt đi theo AC-F01-13 (lý do ở mục Clarifications, không đổi ngưỡng nào).
3. **AC-F01-03** — **Given** một `ExtractedRequest` có tọa độ ngoài địa bàn, **When** khởi tạo, **Then** vị trí bị từ chối cho việc điều đội (không dùng được) và `missing_fields` chứa `location` để hỏi lại người dân; **Given** `location.resolution = khong_ro`, **Then** `missing_fields` chứa `location`.
   Phạm vi: hợp đồng giữ tọa độ gốc kèm kết quả kiểm địa bàn để người trực xác minh, không ném lỗi (D7, lý do ở mục Clarifications phiên tối 10/12); tọa độ ngoài lãnh thổ Việt Nam vẫn bị từ chối khi khởi tạo, kèm thông báo "hỏi lại người dân".
4. **AC-F01-11** — **Given** tin không dấu dùng tên đơn vị hành chính cũ "cuu voi nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, ghim 21.0285, 105.8542" và vùng hoạt động là tỉnh Đắk Lắk (mới), **When** dựng vị trí và `ExtractedRequest` từ ghim đó, **Then** vị trí được đánh dấu ngoài địa bàn, không dùng được để điều đội, `missing_fields` chứa `location` và người dân được hỏi lại vị trí; **When** ghim là 12.8896, 109.2570 (trong địa bàn), **Then** vị trí được đánh dấu trong địa bàn và dùng được.
5. **AC-F01-12** — **Given** tin "cuu voi nuoc len toi noc, ghim 10.7769, 106.7009" (tọa độ ngoài địa bàn, không có tên xã), **When** tin đi qua bước tiếp nhận ở chế độ OFFLINE, **Then** tin được lưu và có mã phiếu, tọa độ được đánh dấu ngoài địa bàn và không được dùng, sự vụ vào `NEED_INFO`, người dân nhận mẫu tin hỏi lại vị trí và không đội nào được đề xuất cho sự vụ này.

---

### User Story 3 — Giữ sàn P1: chỉ con người được hạ mức [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`)

Khi tin mới gộp vào một sự vụ đang P1, hệ thống xếp lại để cập nhật điểm và bằng chứng. Nếu lần xếp lại cho
mức thấp hơn, hệ thống không được tự hạ: mức P1 được giữ, lý do ghi rõ "hệ thống đề xuất hạ mức, chờ người
quyết", và chỉ người có vai trò mới hạ được, kèm lý do, qua cổng chính sách.

**Vì sao ưu tiên này**: Đây là bất biến I3 và AG4. Kiểm tra ngày 10/12/2026 tái hiện được việc hệ thống tự hạ
P1 xuống P2 khi tin sau báo "nước đang rút nhưng vẫn còn kẹt", và nhật ký không có bản ghi ghi đè nào.

**Kiểm thử độc lập**: Gửi hai tin tổng hợp cùng số liên lạc 0900000456 và cùng thôn qua bước tiếp nhận ở chế độ OFFLINE,
kiểm mức, trạng thái và nhật ký của sự vụ sau tin thứ hai.

**Kịch bản chấp nhận**:

1. **AC-F01-14** — **Given** sự vụ đã được hệ thống xếp P1 nhờ một luật `R_TINH_MANG_*` về mắc kẹt khi nước lên, **When** gộp thêm tin không dấu cùng số liên lạc và cùng thôn "nuoc dang rut roi nhung ca nha van con ket tren mai o thon My Xuan" khiến lần xếp lại không còn luật tính mạng nào kích hoạt, **Then** mức vẫn là P1, trạng thái sự vụ không đổi, lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết", bản ghi xếp lại trong nhật ký có đánh dấu giữ sàn P1, và nhật ký không có bản ghi hạ mức nào mang tác nhân hệ thống.
2. **AC-F01-15** — **Given** một quyết định P1, **When** tác nhân hệ thống hoặc mô hình đề nghị hạ xuống P2 qua cổng chính sách, **Then** bị chặn; **When** người có vai trò hạ mức kèm lý do, **Then** được phép và nhật ký ghi tác nhân là người đó cùng mức cũ, mức mới và lý do.

---

### User Story 4 — Bất biến theo thời gian: P1 quá hạn và tin báo hộ cũ [GĐ0] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) nhận cảnh báo; cán bộ trực bàn xã (`truc_xa`)

Lõi miền cung cấp hai phép kiểm theo thời gian. I4: sự vụ P1 chưa có đội (chưa `ASSIGNED` hay `EN_ROUTE`, kể cả
khi đã `ESCALATED`) sau T phút thì phải cảnh báo lên trên; sự vụ đã đóng hoặc đã bị người bác bỏ thì không. I5: sự
vụ mức P2, P3 chỉ do người thân báo hộ, sau X giờ không có xác nhận mới thì chuyển `STALE` để hỏi lại; P1 không bao
giờ tự sang `STALE`, vì `STALE` rời hàng chờ điều đội (PR #46). T và X là tham số cấu hình theo địa bàn.

**Vì sao ưu tiên này**: Nhiều yêu cầu cứu hộ trên mạng sau đó được xác nhận là đã an toàn; P1 không ai nhận
là rủi ro tính mạng. Hai phép kiểm đã có và chạy được, chỉ cần khóa hành vi bằng kiểm thử.

**Kiểm thử độc lập**: Dùng đồng hồ điều khiển được, tiến thời gian qua ngưỡng, gọi vòng kiểm tra định kỳ,
đếm cảnh báo và kiểm trạng thái.

**Kịch bản chấp nhận**:

1. **AC-F01-16** — **Given** sự vụ P1 ở `TRIAGED`, **When** vòng kiểm tra định kỳ chạy sau quá T phút, **Then** sinh đúng một cảnh báo P1 quá hạn kèm một bản ghi nhật ký; lần kiểm tra sau không cảnh báo lại; sự vụ đã `ASSIGNED` không sinh cảnh báo; sự vụ đã `ESCALATED` vẫn sinh cảnh báo vì đề nghị cấp trên hỗ trợ chưa phải đã có đội; sự vụ người đã bác bỏ (`REJECTED`) không sinh cảnh báo (commit `3689313`, `4a1d394`, PR #46).
2. **AC-F01-17** — **Given** sự vụ mức P2 hoặc P3 ở `TRIAGED` mà mọi tin đều do người thân báo hộ, **When** quá X giờ không có xác nhận mới, **Then** sự vụ chuyển `STALE` qua hàm chuyển trung tâm; **When** sự vụ có tin của chính nạn nhân, **Then** không chuyển; **Given** sự vụ P1 cùng điều kiện, **When** quá X giờ, **Then** sự vụ ở lại `TRIAGED` trong hàng chờ điều đội và I4 vẫn cảnh báo; chỉ người hạ mức, bác bỏ hay đóng nó (commit `acac208`, PR #46).

---

### User Story 5 — Kiểm thử thuộc tính trên chuỗi chuyển ngẫu nhiên [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá nội bộ và lập trình viên Vai B; giám khảo (xem bằng chứng)

Một bộ sinh tạo ngẫu nhiên các chuỗi chuyển với tác nhân, vai trò và bằng chứng ngẫu nhiên, chạy qua hàm
chuyển trung tâm và kiểm bất biến sau mỗi bước. Hạt giống cố định để tái lập được ca hỏng.

**Vì sao ưu tiên này**: Hiến pháp nguyên tắc XI khuyến nghị kiểm thử thuộc tính cho máy trạng thái; danh
mục tính năng đặt việc này ở GĐ1. Các ca cố định hiện có không phủ được tổ hợp tác nhân và thứ tự chuyển.

**Kiểm thử độc lập**: Chạy riêng tệp kiểm thử thuộc tính; không cần dữ liệu ngoài.

**Kịch bản chấp nhận**:

1. **AC-F01-18** — **Given** bộ sinh chuỗi chuyển với hạt giống cố định, **When** sinh 1.000 chuỗi, **Then** mỗi chuyển trong bảng chuyển hợp lệ được thực hiện thành công ít nhất một lần, và ở mỗi chuyển, mỗi loại tác nhân (người có từng vai trò, người không có vai trò, hệ thống, mô hình) được thử ít nhất một lần [Mục tiêu].
2. **AC-F01-19** — **Given** trong lúc kiểm thử, kiểm tra I1 của hàm chuyển bị gỡ tạm, **When** chạy kiểm thử thuộc tính với cùng hạt giống, **Then** kiểm thử báo hỏng, in hạt giống và chuỗi chuyển dẫn tới vi phạm đầu tiên.
3. **AC-F01-20** — **Given** cùng một hạt giống ngẫu nhiên, **When** chạy lại kiểm thử thuộc tính, **Then** chuỗi sinh ra và kết quả giống hệt lần trước, và toàn bộ 1.000 chuỗi chạy xong trong ≤ 10 giây trên máy CI [Mục tiêu].
4. **AC-F01-04** — **Given** bảng chuyển hợp lệ, **When** chạy kiểm thử thuộc tính trên 1.000 chuỗi chuyển ngẫu nhiên, **Then** không chuỗi nào vi phạm I1, I2, I6 và số bản ghi nhật ký đúng bằng số chuyển thành công.

---

### User Story 6 — Siết máy trạng thái: lối ra khỏi leo thang, bảng tác nhân, khóa gán, ghi nguyên tử [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); lập trình viên Vai B

Người chỉ huy đã đề nghị cấp trên hỗ trợ phải có đường đưa sự vụ trở lại hàng chờ xã khi có đội rảnh, hoặc
đóng sự vụ khi người dân đã an toàn. Mỗi chuyển có danh sách loại tác nhân được phép, viết thành bảng. Không
mã nào gán thẳng được trạng thái lúc chạy. Ghi nhật ký thất bại thì trạng thái không đổi.

**Vì sao ưu tiên này**: Từ GĐ0 hệ thống không còn tự đẩy sự vụ vào `ESCALATED`, nên ngõ cụt không lộ ra trong
demo; phần còn lại là làm cứng cho Chung kết và thí điểm.

**Kiểm thử độc lập**: Kiểm thử tham số hóa trên mọi cặp (chuyển, loại tác nhân); kiểm thử giả lập kho nhật ký
ghi lỗi.

**Kịch bản chấp nhận**:

1. **AC-F01-21** — **Given** sự vụ ở `ESCALATED`, **When** người chỉ huy trả sự vụ về hàng chờ xã, **Then** sự vụ về `TRIAGED` và được xét trong lần đề xuất điều động kế tiếp; **When** người xác nhận người dân đã an toàn, **Then** sự vụ chuyển `RESOLVED`; **When** tác nhân hệ thống thử hai chuyển này, **Then** bị từ chối.
2. **AC-F01-22** — **Given** bảng tác nhân được phép cho từng chuyển, **When** thử mọi cặp (chuyển, loại tác nhân và vai trò), **Then** chỉ các cặp có trong bảng thành công; tác nhân loại mô hình không thực hiện được chuyển nào.
3. **AC-F01-23** — **Given** một đoạn mã ngoài hàm chuyển trung tâm, **When** gán thẳng trạng thái của sự vụ, **Then** bị từ chối lúc chạy và trạng thái không đổi.
4. **AC-F01-24** — **Given** kho nhật ký báo lỗi khi ghi, **When** gọi một chuyển hợp lệ, **Then** trạng thái và thời điểm cập nhật của sự vụ giữ nguyên như trước, lỗi được báo lên bên gọi, và không có chuyển nào thành công mà thiếu bản ghi.

---

### User Story 7 — Đủ 15 hợp đồng, hợp đồng nào cũng có kiểm tra ngữ nghĩa [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: lập trình viên của mọi vai

Bộ hợp đồng của hiến pháp có đủ 15 thành phần trong lõi miền; mỗi hợp đồng cấm trường lạ và có ít nhất một
kiểm tra ngữ nghĩa kèm kiểm thử cho đầu vào đúng cấu trúc nhưng sai nghĩa.

**Vì sao ưu tiên này**: Hiện có 13/15 hợp đồng [Đã đo: kiểm kê lớp ngày 10/12/2026]; hai hợp đồng còn thiếu
(`SitRep`, `CAPAlert`) được thêm khi làm F17. Một số hợp đồng mới chỉ có ràng buộc cấu trúc.

**Kiểm thử độc lập**: Một kiểm thử kiểm kê duyệt danh sách 15 tên và chạy ca sai nghĩa cho từng hợp đồng.

**Kịch bản chấp nhận**:

1. **AC-F01-25** — **Given** lõi miền, **When** kiểm kê hợp đồng dữ liệu, **Then** có đủ 15 hợp đồng của hiến pháp (vai trò `VerifiedIncident` do `Incident` đảm nhận), hợp đồng nào cũng cấm trường lạ, và mỗi hợp đồng có ít nhất một kiểm thử cho đầu vào đúng cấu trúc nhưng sai nghĩa.

---

### User Story 8 — Mở rộng hợp đồng cho tiếp nhận đa kênh, chế độ vận hành và rà soát hộ [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: lập trình viên Vai B của F05, F19, F38; chủ F01 duyệt thay đổi

Ba spec GĐ1 xin đổi hợp đồng do F01 giữ. F05 (PR #23) cần giữ nguyên văn tin dài tới 10.000 ký tự và chuyển vị trí
người dân tự gửi (ghim trên ứng dụng nhắn tin hoặc nút gửi vị trí của thiết bị) cho bước định vị. F19 (PR #10) cần loại
hành động đổi chế độ vận hành để thao tác này đi qua cổng chính sách. F38 (PR #25) cần kênh `ra_soat` cho yêu cầu kiểm
tra hộ chưa lên tiếng. F01 đặc tả hợp đồng và viết kiểm thử trước. Phần sửa mã đã có việc ở spec đề nghị (F19-T012,
F38-T022) thì làm ở đó, F01 duyệt; phần chưa spec nào nhận (giới hạn văn bản và lớp vị trí tự gửi trong lõi miền) do F01 làm.

**Vì sao ưu tiên này**: Không thay đổi nào chạm demo Vòng Loại; mỗi thay đổi chặn một story GĐ1 của spec đề nghị, nên
phải xong trước khi các spec đó gộp mã.

**Kiểm thử độc lập**: Kiểm thử hợp đồng trên tin gốc và đề xuất hành động, cộng phép đối chiếu từ vựng với lược đồ lưu
trữ; không cần chạy bộ điều phối.

**Kịch bản chấp nhận**:

1. **AC-F01-26** — **Given** văn bản tin gốc dài đúng 10.000 ký tự, **When** dựng `RawMessage`, **Then** được nhận nguyên văn; **Given** 10.001 ký tự, **Then** bị từ chối; **Given** vị trí người dân tự gửi có vĩ độ 12.8896, kinh độ 109.2570, độ chính xác 25 m, nguồn ghim, **When** dựng `RawMessage` mang vị trí đó, **Then** được nhận; **Given** độ chính xác 0 m hoặc nguồn không phải ghim hay thiết bị, **Then** bị từ chối; tin không có vị trí tự gửi vẫn hợp lệ như trước. Yêu cầu của F05 (PR #23).
2. **AC-F01-27** — **Given** đề xuất hành động loại `DOI_CHE_DO` của người `chi_huy`, **When** dựng `ProposedAction`, **Then** được nhận; **Given** một loại hành động không có trong danh sách, **Then** vẫn bị từ chối. Yêu cầu của F19 (PR #10).
3. **AC-F01-28** — **Given** tin kênh `ra_soat`, **When** dựng `RawMessage`, **Then** được nhận; **When** đối chiếu từ vựng kênh của lõi miền với lược đồ lưu trữ và kiểu dữ liệu của giao diện, **Then** cả ba có `ra_soat`. Yêu cầu của F38 (PR #25).

---

### User Story 9 — Máy trạng thái cho chỉ huy tỉnh và nút xã: tập vai I1, thu hồi lệnh giao, tác nhân và thời điểm gốc [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người chỉ huy tỉnh (`chi_huy_tinh`), người chỉ huy xã (`chi_huy`); lập trình viên Vai B của F33, F34

F33 (PR #37) cho người chỉ huy tỉnh duyệt điều động đội ngoài xã qua cùng đường duyệt của xã, nên tập vai được đưa sự vụ
vào `ASSIGNED` (I1), và được không duyệt cùng phương án đó, phải có `chi_huy_tinh`. Tiếp quản xã mất kết nối của F33
không đổi tập vai nào (data-model.md mục 2.5). Quyền đề nghị cấp trên hỗ trợ (mã I4) vẫn chỉ của `chi_huy`: F33 không xin
mở quyền này, và cấp tỉnh chính là nơi nhận đề nghị. F34 (PR #38) cho nút xã chạy ngoại tuyến rồi hợp nhất về máy chủ,
và xin hai điều. (a) Mọi thao tác ở tầng dịch vụ nhận tác nhân, thời điểm gốc và nơi ghi nhật ký do bên gọi truyền vào,
để bản ghi sau hợp nhất mang đúng người và giờ đã làm ở nút. (b) Có chuyển thu hồi lệnh giao `ASSIGNED → TRIAGED`
trước khi đội bấm "Nhận", bắt buộc lý do.

**Vì sao ưu tiên này**: Chỉ cần sau Chung kết; không spec GĐ0, GĐ1 nào dựa vào các thay đổi này.

**Kiểm thử độc lập**: Kiểm thử hàm chuyển với vai `chi_huy_tinh` và chuyển thu hồi; kiểm thử bộ điều phối gọi thao tác
với tác nhân, thời điểm và nơi ghi truyền vào, đọc lại nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F01-29** — **Given** sự vụ ở `PROPOSED`, **When** người vai `chi_huy_tinh` duyệt giao đội, **Then** sự vụ sang `ASSIGNED` và bản ghi mang vai `chi_huy_tinh`; **When** người `chi_huy_tinh` không duyệt phương án, **Then** sự vụ về `TRIAGED` với một bản ghi mang vai `chi_huy_tinh`; **When** người vai `truc_tinh` thử vào `ASSIGNED`, **Then** bị từ chối với mã I1; **Given** sự vụ ở `TRIAGED`, **When** người `chi_huy_tinh` đề nghị cấp trên hỗ trợ, **Then** bị từ chối với mã I4; **Given** đề xuất giao nhiệm vụ theo phương án đã duyệt có mã người duyệt, **When** người `chi_huy_tinh` gửi qua cổng chính sách, **Then** POL-004 cho phép, còn người `truc_tinh` thì bị POL-004 chặn: hàm chuyển và POL-004 đọc cùng một tập vai. Yêu cầu của F33 (PR #37, câu hỏi Q4).
2. **AC-F01-30** — **Given** sự vụ ở `ASSIGNED` và đội chưa bấm "Nhận", **When** người `chi_huy` thu hồi lệnh giao với lý do "đội báo hỏng xuồng", **Then** sự vụ về `TRIAGED`, có đúng một bản ghi `STATE:ASSIGNED->TRIAGED` mang lý do và vai trò, sự vụ không còn đội được giao, và đội về sẵn sàng nếu không còn việc nào khác; **When** tác nhân hệ thống, người `truc_xa`, hoặc người chỉ huy để trống lý do thử thu hồi, **Then** bị từ chối với mã I1, trạng thái không đổi và không có bản ghi. Yêu cầu của F34 (PR #38, mục b).
3. **AC-F01-31** — **Given** người `truc_xa` mã `tx-01` ghi kết quả gọi lại "xác nhận" ở nút xã lúc 08:15 ngày 20/3/2027, **When** máy chủ áp thao tác đó qua tầng dịch vụ với tác nhân, thời điểm gốc và nơi ghi đối chiếu truyền vào, **Then** mọi bản ghi do thao tác sinh ra (kết quả gọi lại và các chuyển trạng thái kéo theo) mang mã `tx-01`, vai `truc_xa`, thời điểm 08:15 và nằm ở nơi ghi đã truyền; **When** không truyền ba thứ đó, **Then** thao tác dùng tác nhân của phiên và đồng hồ máy chủ như trước. Yêu cầu của F34 (PR #38, mục a).

---

### User Story 10 — Từ vựng cho tổng đài tự động, chỉ huy tỉnh, liên thông đối tác, diễn tập, phát hành mô hình và gói vùng [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: lập trình viên Vai B, Vai C của F29, F31, F33, F35, F36, F37, F42, F43; chủ F01 duyệt thay đổi

Tám spec GĐ2+ xin thêm giá trị vào từ vựng và hợp đồng của F01 (danh sách đủ ở data-model.md mục 1.7; trưởng nhóm
gom ở #40 mục 4). F31 (PR #36) cần mối nguy `nguy_hiem_tinh_mang` cho
người báo xác nhận có nguy hiểm tính mạng nhưng chưa rõ loại, và loại hành động `PHAT_CAU_THOAI`; chưa có mối nguy này
thì F31 không được bật tổng đài tự động trên đường dây thật. F29 (PR #34) cần loại
hành động `GUI_TIN_DOI`. F33 (PR #37) cần hai loại hành động `DUYET_DIEU_DONG_NGOAI_XA`, `XUAT_TONG_QUAN_QUOC_GIA` và ba
vai cấp tỉnh, quốc gia. F36 (PR #44) cần loại tác nhân đối tác `partner`, hai kênh `ban_do_tinh_nguyen` và `doi_tac`, loại
bằng chứng `ban_do_tinh_nguyen`, và loại hành động `GUI_DOI_TAC` có dữ liệu kèm cố định. F35 (PR #39) cần nguồn kết quả
`drill`. F37 (PR #51) cần hai loại hành động bật và quay về bản phát hành mô hình, dữ liệu kèm cố định, mã bản phát
hành trên quyết định xếp mức, yêu cầu đã trích và bản ghi nhật ký, và ba vai quản trị mô hình. F43 (PR #57) cần loại hành động kích hoạt gói vùng, phép kiểm lãnh thổ đọc theo gói
vùng (gói Việt Nam cho đúng kết quả như hôm nay), ngôn ngữ của tin gửi người dân, và mã lý do trong kết luận chính
sách để giao diện dịch được. F42 (PR #52) cần thời điểm soạn tin trên máy người dân, chỉ để hiển thị, và kênh `relay`.
Tác nhân đối tác chỉ gọi giao diện liên thông, không được đổi trạng thái sự vụ.

**Vì sao ưu tiên này**: Chỉ cần sau Chung kết; mỗi giá trị chặn một story của spec đề nghị.

**Kiểm thử độc lập**: Kiểm thử hợp đồng trên yêu cầu đã trích, tin gốc và đề xuất hành động; kiểm thử hàm chuyển với tác
nhân đối tác; đối chiếu từ vựng với lược đồ lưu trữ.

**Kịch bản chấp nhận**:

1. **AC-F01-32** — **Given** yêu cầu đã trích có mối nguy `nguy_hiem_tinh_mang`, **When** khởi tạo, **Then** được nhận và giá trị có trong lược đồ lưu trữ; luật sàn P1 dùng giá trị này do F31 và F11 đặc tả. Yêu cầu của F31 (PR #36, câu hỏi Q6); chặn việc bật tổng đài tự động trên đường dây thật.
2. **AC-F01-33** — **Given** đề xuất hành động loại `GUI_TIN_DOI`, `PHAT_CAU_THOAI`, `DUYET_DIEU_DONG_NGOAI_XA` hoặc `XUAT_TONG_QUAN_QUOC_GIA`, **When** dựng `ProposedAction`, **Then** được nhận; **Given** loại không có trong danh sách, **Then** vẫn bị từ chối. Yêu cầu của F29 (PR #34), F31 (PR #36), F33 (PR #37).
3. **AC-F01-34** — **Given** tác nhân loại `partner`, **When** thử bất kỳ chuyển nào của bảng, **Then** bị từ chối và không có bản ghi; **Given** tin kênh `ban_do_tinh_nguyen` hoặc `doi_tac` và bằng chứng loại `ban_do_tinh_nguyen`, **When** khởi tạo, **Then** được nhận; **Given** đề xuất `GUI_DOI_TAC` có dữ liệu kèm thiếu `partner_id` hoặc có khóa ngoài danh sách của F36, **When** dựng `ProposedAction`, **Then** bị từ chối. Yêu cầu của F36 (PR #44).
4. **AC-F01-35** — **Given** yêu cầu đã trích có nguồn kết quả `drill`, **When** khởi tạo trong bản chạy ở chế độ diễn tập, **Then** được nhận; **When** khởi tạo trong bản chạy vận hành thật, **Then** bị từ chối. Yêu cầu của F35 (PR #39).
5. **AC-F01-36** — **Given** đề xuất hành động loại `BAT_BAN_PHAT_HANH` có đủ ba khóa bên gọi: mã bản phát hành "rel-20270915-1a2b3c4d", nơi chạy "server", lý do "đã qua cổng đánh giá", **When** dựng `ProposedAction`, **Then** được nhận, và vẫn được nhận khi có thêm khóa ngữ cảnh do bộ nạp của F18 đặt (ví dụ `gate_verdict`); **Given** cùng đề xuất thiếu nơi chạy hoặc có thêm một khóa không thuộc khóa bên gọi hay khóa bộ nạp của POL-020, **Then** bị từ chối; loại `QUAY_VE_BAN_PHAT_HANH` theo cùng quy tắc; **Given** quyết định xếp mức hay yêu cầu đã trích không có mã bản phát hành, **When** khởi tạo, **Then** được nhận với mã rỗng; **Given** người có vai `ky_su_ai` chuyển sự vụ từ `TRIAGED` sang `ASSIGNED`, **Then** bị từ chối (ba vai quản trị mô hình không có dòng nào trong bảng tác nhân); **Given** bản ghi nhật ký không có mã bản phát hành hay mã gói vùng, **When** dựng `DecisionLogEntry`, **Then** được nhận với hai mã rỗng; **Given** bản ghi có mã "rel-20270915-1a2b3c4d", **Then** giữ nguyên mã đó. Yêu cầu của F37 (PR #51, câu hỏi Q1, Q3); hai trường của nhật ký do F02-T053 thêm.
6. **AC-F01-37** — **Given** đề xuất hành động loại `KICH_HOAT_GOI_VUNG` của một người, có `operation` "activate", mã lần kích hoạt, mã băm gói 64 ký tự hex, chế độ "shadow" và lý do, **When** dựng `ProposedAction`, **Then** được nhận; **Given** cùng đề xuất thiếu mã băm gói, có khóa lạ, hoặc tác nhân là hệ thống, **Then** bị từ chối; **Given** gói vùng Việt Nam và tọa độ 1.3521, 103.8198, **When** dựng `Location`, **Then** bị từ chối với thông điệp có "hỏi lại người dân" như hôm nay, còn tọa độ 12.8896, 109.2570 được nhận; phép kiểm lãnh thổ tên cũ cho cùng kết quả với phép kiểm theo gói trên hai tọa độ đó; **Given** tin gửi người dân không ghi ngôn ngữ, **When** dựng `CitizenMessage`, **Then** ngôn ngữ là `vi-VN` và nội dung tiếng Việt vẫn đọc được qua tên trường cũ; **Given** kết luận chính sách có mã lý do, **When** dựng `PolicyVerdict`, **Then** được nhận, và kết luận không có mã lý do vẫn hợp lệ. Yêu cầu của F43 (PR #57, câu hỏi Q4, Q6).
7. **AC-F01-38** — **Given** tin vào có thời điểm soạn trên máy người dân sớm hơn thời điểm nhận 40 phút, **When** dựng `RawMessage`, **Then** giữ cả hai thời điểm, và thời điểm nhận vẫn là mốc để sắp thứ tự và tính hạn; **Given** tin không có thời điểm soạn, **Then** vẫn được nhận; **When** đối chiếu từ vựng kênh của lõi miền với lược đồ lưu trữ và kiểu dữ liệu của giao diện, **Then** cả ba có `relay`. Yêu cầu của F42 (PR #52).

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên cũ**: lõi miền không chuẩn hóa văn bản (F06 làm), nhưng kiểm tra ngữ nghĩa
  phải cho cùng kết quả với dữ liệu trích từ tin có dấu hay không dấu. AC-F01-11 và AC-F01-14 dùng tin không
  dấu với tên huyện, tỉnh trước 1/7/2025.
- **Ghim bị đảo vĩ độ và kinh độ** (ví dụ "109.257, 12.889"): bộ trích tọa độ không nhận; nếu vẫn lọt vào hợp
  đồng thì vị trí bị đánh dấu ngoài địa bàn và hệ thống hỏi lại.
- **Ghim trong địa bàn nhưng mâu thuẫn với tên xã trong tin**: lõi miền chỉ kiểm vùng; đối chiếu xã thuộc F08.
- **Ghim ngoài địa bàn nhưng tin có tên xã trong địa bàn**: tọa độ không được dùng; sự vụ đi tiếp ở cấp xã như mọi
  vị trí cấp xã (bàn trực gọi lại để chốt nhà). Mã sau PR #46 chưa làm điều này: ghim được xét trước tên xã nên sự vụ
  vào `NEED_INFO` chờ người (an toàn, nhưng chậm hơn); phần giải tiếp bằng tên xã còn ở T018.
- **Thu hồi lệnh giao khi đội đã bấm "Nhận"** (GĐ2+, AC-F01-30): sự vụ đã ở `EN_ROUTE`; chuyển thu hồi chỉ đi từ
  `ASSIGNED` nên bị từ chối; đội báo không tiếp cận được thì sự vụ đi đường `EN_ROUTE → BLOCKED → TRIAGED` sẵn có.
- **Hai thao tác cùng lúc trên một sự vụ** (người chỉ huy duyệt trong khi tin mới làm xếp lại): các chuyển chạy
  tuần tự dưới một khóa của kho; chuyển sau được kiểm trên trạng thái đã đổi, không còn hợp lệ thì bị từ chối
  và không ghi nhật ký.
- **Ghi nhật ký lỗi giữa chừng**: hiện trạng thái được đổi trước khi ghi; GĐ1 làm cho việc đổi trạng thái và
  ghi nhật ký thành một bước không tách rời (AC-F01-24).
- **Sự vụ đã `RESOLVED` nhận tin mới**: `RESOLVED` là trạng thái kết thúc; tin mới tạo sự vụ mới, không mở lại.
- **Tác nhân là người nhưng không có vai trò**: không vào được `ASSIGNED` hay `ESCALATED`; không hạ được P1.
- **Thời điểm không có múi giờ**: hợp đồng tin thô từ chối; mọi thời điểm theo giờ Việt Nam (+07:00).
- **Mất mạng, mô hình ngôn ngữ trả sai cấu trúc**: lõi miền không đổi hành vi; đầu ra sai bị hợp đồng chặn
  trước khi vào kho (AG1), bước trích xuất dùng bộ quy tắc thay thế (F07).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI định nghĩa đúng 16 trạng thái sự vụ và một bảng chuyển hợp lệ duy nhất: 26 chuyển từ GĐ0 (D3, mục Clarifications phiên tối 10/12); GĐ1 thêm `ESCALATED → TRIAGED` (T036, Vai A duyệt 18/12/2026), nên bộ chuyển cuối là 27 (AC-F01-01, AC-F01-21).
- **FR-002**: Mọi thay đổi trạng thái sự vụ PHẢI đi qua hàm chuyển trung tâm; hàm này kiểm chuyển hợp lệ và bất biến trước, rồi ghi đúng một bản ghi nhật ký có tác nhân, vai trò, lý do và thời điểm (AC-F01-08, AC-F01-09).
- **FR-003**: Hệ thống KHÔNG ĐƯỢC đổi trạng thái hay ghi nhật ký khi chuyển bị từ chối, và KHÔNG ĐƯỢC để một chuyển thành công mà thiếu bản ghi (AC-F01-01, AC-F01-24).
- **FR-004**: Chỉ người có vai trò `chi_huy` được đưa sự vụ vào `ASSIGNED` (I1) và vào `ESCALATED` (AC-F01-05, AC-F01-10).
- **FR-005**: Sự vụ chỉ vào `CONFIRMED` khi có bằng chứng gọi lại với kết quả xác nhận (I2) (AC-F01-06).
- **FR-006**: Chỉ con người được đưa sự vụ vào `REJECTED` (I6) (AC-F01-07).
- **FR-007**: Hệ thống KHÔNG ĐƯỢC tự hạ mức của sự vụ đang P1; lần xếp lại chỉ được giữ hoặc nâng mức, kể cả khi độ tin cậy giảm vì tin bị nghi sai hoặc tin chia sẻ lại (độ tin cậy không bao giờ làm rơi một ca nguy hiểm tính mạng, theo #13 mục 6.2 và mục 8), và mọi lần hạ P1 phải do người có vai trò làm, kèm lý do, được ghi nhật ký (I3, AG4) (AC-F01-14, AC-F01-15).
- **FR-008**: Mọi hợp đồng PHẢI cấm trường lạ và có kiểm tra ngữ nghĩa; P1 do hệ thống đặt phải có luật tính mạng; P1 do người đặt phải có lý do ghi đè (AC-F01-02, AC-F01-13, AC-F01-25).
- **FR-009**: Hợp đồng vị trí PHẢI mang kết quả kiểm vùng hoạt động đã cấu hình; vị trí ngoài vùng KHÔNG ĐƯỢC dùng để điều đội và yêu cầu đã trích PHẢI ghi thiếu `location` để hỏi lại người dân; chưa cấu hình vùng thì không kết luận "ngoài vùng"; tọa độ ngoài lãnh thổ Việt Nam bị từ chối với thông báo có cụm "hỏi lại người dân" (AC-F01-03, AC-F01-11).
- **FR-010**: Tin có tọa độ ngoài địa bàn KHÔNG ĐƯỢC bị bỏ và tọa độ đó KHÔNG ĐƯỢC dùng để điều đội hay đưa vào báo cáo ra ngoài; nếu tin không còn thông tin vị trí nào khác thì sự vụ vào `NEED_INFO` và người dân được hỏi lại vị trí; nếu tin còn tên xã hoặc thôn trong địa bàn thì sự vụ đi tiếp ở độ phân giải đó (AC-F01-12).
- **FR-011**: Khi vị trí không rõ, danh sách trường còn thiếu của yêu cầu PHẢI chứa `location` (AC-F01-03).
- **FR-012**: Lõi miền PHẢI cung cấp phép kiểm I4 (P1 quá T phút chưa có đội: chưa `ASSIGNED` hay `EN_ROUTE`, `ESCALATED` vẫn tính, `RESOLVED` và `REJECTED` không tính) và I5 (tin báo hộ quá X giờ chưa xác nhận thì `STALE`); I5 KHÔNG ĐƯỢC đưa sự vụ P1 sang `STALE` (PR #46); T và X là tham số cấu hình theo địa bàn; mỗi sự vụ quá hạn chỉ sinh một cảnh báo (AC-F01-16, AC-F01-17).
- **FR-013**: Sự vụ mới PHẢI bắt đầu ở `RECEIVED` (AC-F01-09).
- **FR-014**: Từ GĐ1, mỗi chuyển PHẢI có danh sách loại tác nhân và vai trò được phép; tác nhân loại mô hình không được thực hiện chuyển nào (AC-F01-22).
- **FR-015**: Từ GĐ1, kiểm thử thuộc tính PHẢI chạy trong mỗi lần kiểm tra tự động và phủ mọi chuyển, phát hiện được kiểm tra bị gỡ và tái lập được bằng hạt giống (AC-F01-04, AC-F01-18, AC-F01-19, AC-F01-20).
- **FR-016**: Từ GĐ1, việc gán thẳng trạng thái sự vụ ngoài hàm chuyển PHẢI bị từ chối lúc chạy (AC-F01-23).
- **FR-017**: Thông điệp lỗi khi chuyển bị từ chối PHẢI viết bằng tiếng Việt có dấu; lỗi do chuyển ngoài bảng nêu trạng thái nguồn và đích, lỗi do vi phạm bất biến nêu mã bất biến (AC-F01-01, AC-F01-05, AC-F01-06, AC-F01-07).
- **FR-018**: Từ GĐ1, tin gốc PHẢI giữ được văn bản tới 10.000 ký tự và CÓ THỂ mang vị trí người dân tự gửi (vĩ độ, kinh độ, độ chính xác dương, nguồn là ghim hoặc thiết bị); vị trí này chỉ là đầu vào cho bước định vị và vẫn qua kiểm tra vùng hoạt động như mọi tọa độ khác (AC-F01-26; F05, PR #23).
- **FR-019**: Từ GĐ1, từ vựng PHẢI có loại hành động `DOI_CHE_DO` (F19, PR #10) và kênh `ra_soat` (F38, PR #25); mỗi giá trị mới của từ vựng PHẢI vào lược đồ lưu trữ và kiểu dữ liệu của giao diện trong cùng thay đổi (AC-F01-27, AC-F01-28).
- **FR-020**: Từ GĐ2+, tập vai được đưa sự vụ vào `ASSIGNED` (I1) và được không duyệt phương án (`PROPOSED → TRIAGED`) PHẢI gồm `chi_huy` và `chi_huy_tinh`; tiếp quản xã của F33 KHÔNG ĐƯỢC đổi vai của tác nhân truyền vào hàm chuyển; quyền đề nghị cấp trên hỗ trợ (mã I4) KHÔNG ĐƯỢC mở rộng theo; luật duyệt giao nhiệm vụ POL-004 PHẢI đọc cùng tập vai I1, không giữ danh sách vai riêng (AC-F01-29; F33, PR #37).
- **FR-021**: Từ GĐ2+, bảng chuyển PHẢI có chuyển thu hồi lệnh giao `ASSIGNED → TRIAGED`, chỉ cho người có vai trong tập I1, bắt buộc lý do không rỗng, ghi đúng một bản ghi; thao tác thu hồi PHẢI bỏ đội được giao khỏi sự vụ và trả đội về sẵn sàng khi đội không còn việc (AC-F01-30; F34, PR #38).
- **FR-022**: Từ GĐ2+, mọi thao tác ở tầng dịch vụ có ghi nhật ký PHẢI nhận tác nhân, thời điểm gốc và nơi ghi nhật ký do bên gọi truyền vào; không truyền thì giữ hành vi hiện tại (AC-F01-31; F34, PR #38).
- **FR-023**: Từ GĐ2+, từ vựng PHẢI có các giá trị của User Story 10; mối nguy `nguy_hiem_tinh_mang` PHẢI có trước khi F31 bật tổng đài tự động trên đường dây thật; tác nhân loại đối tác KHÔNG ĐƯỢC thực hiện chuyển nào; dữ liệu kèm của `GUI_DOI_TAC` PHẢI đúng danh sách khóa của F36; nguồn kết quả `drill` chỉ hợp lệ ở chế độ diễn tập (AC-F01-32, AC-F01-33, AC-F01-34, AC-F01-35).
- **FR-024**: Từ GĐ2+, hai loại hành động bật và quay về bản phát hành mô hình PHẢI có đủ ba khóa bên gọi mã bản phát hành, nơi chạy, lý do; khóa ngữ cảnh do bộ nạp của F18 đặt được phép, mọi khóa khác bị từ chối; quyết định xếp mức và yêu cầu đã trích CÓ THỂ mang mã bản phát hành; ba vai quản trị mô hình KHÔNG ĐƯỢC thực hiện chuyển nào; bản ghi nhật ký CÓ THỂ mang mã bản phát hành và mã gói vùng, bản ghi không có vẫn hợp lệ; hai trường này và cách băm thuộc F02 (AC-F01-36; F37, PR #51).
- **FR-025**: Từ GĐ2+, từ vựng PHẢI có loại hành động kích hoạt gói vùng, vào mã cùng PR với luật POL-022, với dữ liệu kèm đóng và chỉ tác nhân người; phép kiểm lãnh thổ PHẢI đọc lãnh thổ do bộ nạp gói vùng đặt lúc khởi động (lõi miền không import mã gói vùng) và với gói Việt Nam cho cùng kết quả, cùng thông điệp như hiện nay, tên cũ giữ làm bí danh; tin gửi người dân PHẢI ghi ngôn ngữ, mặc định `vi-VN`; kết luận chính sách CÓ THỂ có mã lý do (AC-F01-37; F43, PR #57).
- **FR-026**: Từ GĐ2+, tin gốc CÓ THỂ mang thời điểm soạn trên máy người dân, chỉ để hiển thị và đối chiếu, KHÔNG ĐƯỢC dùng để sắp thứ tự, tính hạn hay làm thời điểm của bản ghi nhật ký; kênh `relay` PHẢI có ở lõi miền, lược đồ lưu trữ và kiểu dữ liệu của giao diện (AC-F01-38; F42, PR #52).

### Thực thể chính (Key Entities)

- **Sự vụ (`Incident`, vai trò `VerifiedIncident`)**: một hộ hoặc một điểm nguy hiểm sau khi gộp tin; trường chính là trạng thái, quyết định xếp mức, bằng chứng, các yêu cầu đã trích, thời điểm báo đầu tiên, cập nhật cuối, xác nhận cuối, đội được giao, mã phiếu.
- **Quyết định xếp mức (`TriageDecision`)**: mức (P1, P2, P3, chờ người duyệt), luật đã kích hoạt, điểm khẩn cấp, độ tin cậy, tính khả thi, tác nhân quyết định, lý do ghi đè, phiên bản bộ quy tắc và mô hình.
- **Yêu cầu đã trích (`ExtractedRequest`) và vị trí (`Location`)**: trường có kiểu lấy từ một tin, độ phân giải vị trí, trường còn thiếu, nhãn nguồn kết quả.
- **Bằng chứng (`EvidenceItem`)**: loại bằng chứng, kết quả gọi lại (chỉ có ở loại gọi lại).
- **Bản ghi nhật ký (`DecisionLogEntry`)**: số thứ tự, tác nhân, hành động (ví dụ đổi trạng thái từ A sang B), dữ liệu kèm, băm trước và băm của chính nó. GĐ2+ có thể mang mã bản phát hành mô hình đang chạy lúc quyết định (F37, PR #51).
- **Tác nhân**: loại (người, hệ thống, mô hình), mã, vai trò (`truc_xa`, `chi_huy`, `doi_truong`, `quan_tri`). GĐ2+ thêm loại đối tác (F36, PR #44) và các vai `truc_tinh`, `chi_huy_tinh`, `tong_hop_quoc_gia` (F33, PR #37).
- **Vùng hoạt động (mới)**: hợp các khung bao huyện cũ hợp thành những tỉnh mà bản triển khai phục vụ (D7); không có biên đệm riêng.
- **Vị trí người dân tự gửi (mới, GĐ1)**: tọa độ người dân gửi kèm tin qua ghim của ứng dụng nhắn tin hoặc nút gửi vị trí của thiết bị, kèm độ chính xác; tọa độ đọc được từ nội dung tin không đi qua trường này (F05, PR #23).

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào, ra | `Incident` (vai trò `VerifiedIncident`) | state, triage, evidence, requests, first_reported_at, last_update_at, last_confirmed_at, assigned_team_id | Có sẵn: cấm trường lạ, kiểm khi gán. GĐ1: thời điểm cập nhật cuối không trước thời điểm báo đầu tiên; trạng thái chỉ đổi qua hàm chuyển |
| Vào, ra | `TriageDecision` | category, rule_hits, decided_by, override_reason, abstained, evidence_ids | Có sẵn: P1 do hệ thống phải có luật tính mạng; người đặt phải có lý do; tự từ chối thì mức là chờ người duyệt; phải trích ít nhất một bằng chứng |
| Vào | `ExtractedRequest` | location, missing_fields, contact_ref, source, reporter_is_victim, says_already_safe | Có sẵn: vị trí không rõ thì thiếu `location`; nạn nhân không thể vừa mắc kẹt vừa an toàn. GĐ0 (có từ PR #46): vị trí ngoài vùng hoạt động cũng tính là thiếu `location`, để hỏi lại |
| Vào | `Location` | lat, lon, resolution, confidence, in_area, uncertainty_m | Có sẵn: vĩ độ và kinh độ đi cặp; có tọa độ thì độ phân giải không thể là không rõ; ngoài lãnh thổ thì từ chối. GĐ0 (có từ PR #46): chưa có tọa độ thì không có kết quả kiểm vùng hay bán kính bất định; ngoài vùng hoạt động thì không dùng được để điều đội. GĐ2+ (F43, PR #57): lãnh thổ đọc theo gói vùng; gói Việt Nam cho cùng kết quả và cùng thông điệp |
| Vào | `EvidenceItem` | type, callback_result | Có sẵn: chỉ bằng chứng gọi lại mới có kết quả gọi lại, và bắt buộc phải có |
| Ra | `DecisionLogEntry` | seq, actor_kind, actor_id, action, payload (lý do, vai trò), prev_hash, hash, release_id | GĐ1: băm trước và băm là chuỗi 64 ký tự thập lục phân; số thứ tự không âm. GĐ2+ (F37, PR #51): mã bản phát hành tùy chọn; bản ghi cũ không có vẫn hợp lệ |
| Vào | `IncidentState`, `Priority`, `ActorKind`, `Role`, `CallbackResult` | từ vựng nghiệp vụ | Giá trị khớp lược đồ lưu trữ và kiểu dữ liệu của giao diện. GĐ2+: `ActorKind` thêm `partner`, không được ở dòng nào của bảng tác nhân (F36, PR #44); `Role` thêm `truc_tinh`, `chi_huy_tinh`, `tong_hop_quoc_gia` (F33, PR #37) |
| Vào | `Hazard`, `Channel`, `EvidenceType`, `ResultSource` | từ vựng nghiệp vụ | GĐ2+: `Hazard` thêm `nguy_hiem_tinh_mang` (F31, PR #36); `Channel` thêm `ban_do_tinh_nguyen`, `doi_tac` và `EvidenceType` thêm `ban_do_tinh_nguyen` (F36, PR #44); `ResultSource` thêm `drill`, chỉ hợp lệ ở chế độ diễn tập (F35, PR #39) |
| Vào | `OperatingArea` (mới) | khung bao các huyện cũ của tỉnh hoạt động, bán kính cỡ xã | Có từ PR #46. Không có dữ liệu vùng thì không kết luận ngoài vùng; mọi tâm xã, vị trí đội và tọa độ trong kịch bản của tỉnh đều nằm trong vùng |
| Vào | `RawMessage` | text, channel, reported_location | GĐ1 (F05, PR #23): văn bản tới 10.000 ký tự; vị trí tự gửi là hợp đồng con, độ chính xác dương, nguồn ghim hoặc thiết bị. GĐ1 (F38, PR #25): kênh `ra_soat` |
| Vào | `ReportedLocation` (mới) | lat, lon, accuracy_m, source | GĐ1 (F05, PR #23): vĩ độ, kinh độ trong miền giá trị; độ chính xác lớn hơn 0 khi có; nguồn chỉ là ghim hoặc thiết bị; cấm trường lạ |
| Vào | `ProposedAction` | action, payload | GĐ1 (F19, PR #10): thêm loại `DOI_CHE_DO`; loại không có trong danh sách vẫn bị từ chối. GĐ2+: thêm `GUI_TIN_DOI` (F29, PR #34), `PHAT_CAU_THOAI` (F31, PR #36), `DUYET_DIEU_DONG_NGOAI_XA`, `XUAT_TONG_QUAN_QUOC_GIA` (F33, PR #37), `GUI_DOI_TAC` có dữ liệu kèm đóng theo danh sách khóa của F36 (PR #44), `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` có dữ liệu kèm đúng ba khóa (F37, PR #51), `KICH_HOAT_GOI_VUNG` (F43, PR #57) |
| Ra | `CitizenMessage` | channel, template_id, body_vi, language | GĐ2+ (F43, PR #57): ghi ngôn ngữ, mặc định `vi-VN`; nội dung tiếng Việt vẫn đọc được qua tên trường cũ |
| Ra | `PolicyVerdict` | rule_id, verdict, reason_vi, reason_code | GĐ2+ (F43, PR #57; chủ F18): mã lý do tùy chọn để giao diện dịch lý do; mã luật vẫn dạng POL và ba chữ số |
| Kiểm kê | `RawMessage`, `Team`, `DispatchPlan`, `Assignment`, `CitizenMessage`, `ProposedAction`, `PolicyVerdict` | toàn bộ | GĐ1: mỗi hợp đồng có ít nhất một kiểm tra ngữ nghĩa và một kiểm thử sai nghĩa (AC-F01-25) |
| Kiểm kê | `SitRep`, `CAPAlert` (mới, F17 thêm) | do F17 định nghĩa | F01 chỉ kiểm kê sự có mặt và việc cấm trường lạ |

## Trạng thái nghiệp vụ chạm tới

F01 sở hữu toàn bộ bảng chuyển. Dòng cuối của bảng là chuyển GĐ2+ chưa có trong mã (AC-F01-30). Cột "Tác nhân được phép" là bảng đích của GĐ1 (AC-F01-22). Ở GĐ0 hàm chuyển
chỉ kiểm tác nhân ở các dòng có I1 và I6, cộng điều kiện người chỉ huy cho `ESCALATED` (mã I4) và điều kiện chỉ người
đóng sự vụ từ `ESCALATED`; I2 là điều kiện về bằng chứng. Tác nhân loại mô hình không được phép ở dòng nào; GĐ2+ tác nhân
loại đối tác cũng vậy (F36, PR #44).

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `RECEIVED` | `NORMALISED` | hệ thống | trích xuất trả hợp đồng hợp lệ (AG1) |
| `NORMALISED` | `NEED_INFO` | hệ thống | thiếu vị trí dùng được |
| `NEED_INFO` | `NORMALISED` | hệ thống; người (ghim vị trí) | người dân bổ sung hoặc người trực ghim |
| `NORMALISED` | `CLUSTERED` | hệ thống; người (ghim vị trí) | đã gộp vào cụm |
| `CLUSTERED` | `UNCONFIRMED` | hệ thống; người (ghim vị trí) | đã dựng sổ bằng chứng |
| `UNCONFIRMED` | `CONFIRMED` | người ghi kết quả gọi lại | I2 |
| `UNCONFIRMED` | `TRIAGED` | hệ thống; người (gọi lại báo an toàn) | đã xếp mức |
| `CONFIRMED` | `TRIAGED` | hệ thống | đã xếp mức |
| `TRIAGED` | `REVIEW` | hệ thống; người (gọi lại báo sai thông tin) | từ chối tự quyết |
| `REVIEW` | `TRIAGED` | người | người duyệt quyết mức (I3) |
| `REVIEW` | `REJECTED` | người | I6, kèm lý do |
| `TRIAGED` | `PROPOSED` | hệ thống | bộ giải trả đề xuất |
| `PROPOSED` | `ASSIGNED` | người chỉ huy | I1 |
| `PROPOSED` | `TRIAGED` | người chỉ huy; GĐ2+ người có vai trong tập I1 | không duyệt phương án |
| `ASSIGNED` | `EN_ROUTE` | người (đội trưởng hoặc chỉ huy) | đội bấm "Nhận" |
| `EN_ROUTE` | `RESOLVED` | người (đội trưởng hoặc chỉ huy) | đội báo đã an toàn |
| `EN_ROUTE` | `BLOCKED` | người (đội trưởng hoặc chỉ huy) | không tiếp cận được |
| `BLOCKED` | `TRIAGED` | hệ thống hoặc người | phân công lại |
| `TRIAGED` | `ESCALATED` | người chỉ huy | I4; GĐ0: hệ thống chỉ cảnh báo `ALERT:P1_KHONG_DU_DOI`, không tự chuyển |
| `ESCALATED` | `ASSIGNED` | người chỉ huy | I1, cấp trên phê duyệt nguồn lực |
| `TRIAGED` | `STALE` | hệ thống (I5); người (gọi lại báo an toàn) | xem research.md về đường đóng khi gọi lại |
| `STALE` | `TRIAGED` | hệ thống (tin mới) hoặc người | xác nhận còn nguy hiểm |
| `STALE` | `RESOLVED` | người | người dân báo an toàn |
| `REJECTED` | `TRIAGED` | hệ thống | tin mới mâu thuẫn được gộp vào (I6) |
| `ESCALATED` | `PROPOSED` | hệ thống | GĐ0 (D3, PR #46): có đội xã rảnh thì bộ giải đề xuất như sự vụ ở hàng chờ |
| `ESCALATED` | `RESOLVED` | người | GĐ0 (D3, PR #46): người dân đã an toàn; tác nhân không phải người bị từ chối |
| `ESCALATED` | `TRIAGED` | người chỉ huy | GĐ1, đề xuất; T036 quyết có thêm hay không |
| `ASSIGNED` | `TRIAGED` | người có vai trong tập I1 | GĐ2+ (F34, PR #38): thu hồi lệnh giao trước khi đội bấm "Nhận", bắt buộc lý do; bị từ chối thì mang mã I1 |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I1 | Hàm chuyển chỉ cho người có vai trò chỉ huy đưa sự vụ vào `ASSIGNED`, và chỉ từ `PROPOSED` hoặc `ESCALATED`. GĐ2+: tập vai này gồm thêm `chi_huy_tinh`, POL-004 đọc cùng tập vai này, phạm vi tỉnh do luật điều động của F33 quyết (F33, PR #37); chuyển thu hồi `ASSIGNED → TRIAGED` cũng chỉ cho người trong tập này, kèm lý do (F34, PR #38) | AC-F01-01, AC-F01-05, AC-F01-04, AC-F01-29, AC-F01-30 |
| I2 | Hàm chuyển chỉ cho vào `CONFIRMED` khi sự vụ có bằng chứng gọi lại xác nhận | AC-F01-06, AC-F01-04 |
| I3 | Lần xếp lại không hạ được P1; kiểm tra của quyết định xếp mức buộc P1 của hệ thống có luật tính mạng; hạ P1 chỉ qua người có vai trò, có lý do | AC-F01-02, AC-F01-14, AC-F01-15 |
| I4 | Phép kiểm P1 quá hạn chạy định kỳ, mỗi sự vụ một cảnh báo; P1 thiếu đội được cảnh báo thay vì bị hệ thống đẩy sang trạng thái khác; chỉ `chi_huy` đề nghị cấp trên hỗ trợ (mã I4), GĐ2+ không mở cho `chi_huy_tinh` | AC-F01-10, AC-F01-16, AC-F01-29 |
| I5 | Phép kiểm tin báo hộ cũ đưa sự vụ vào `STALE` qua hàm chuyển; P1 không tự sang `STALE` mà ở lại hàng chờ điều đội (PR #46) | AC-F01-17 |
| I6 | Chỉ người vào được `REJECTED`; tin mới mâu thuẫn mở lại sự vụ (chuyển `REJECTED → TRIAGED`) | AC-F01-07, AC-F01-04 |
| I7 | Mỗi chuyển thành công sinh đúng một bản ghi; chuyển bị từ chối không sinh bản ghi; ghi lỗi thì không đổi trạng thái. GĐ2+: bản ghi mang tác nhân và thời điểm gốc mà thao tác ở tầng dịch vụ nhận vào, và nằm ở nơi ghi được truyền (F34, PR #38) | AC-F01-01, AC-F01-08, AC-F01-24, AC-F01-30, AC-F01-31 |
| AG1 | Đầu ra mô hình chỉ vào kho qua hợp đồng có kiểm tra ngữ nghĩa | AC-F01-02, AC-F01-03, AC-F01-25 |
| AG4 | Chỉ con người hạ được P1, mọi lần ghi đè có bản ghi | AC-F01-14, AC-F01-15 |
| AG5 | Không chỗ nào gán thẳng trạng thái; GĐ1 chặn cả lúc chạy | AC-F01-09, AC-F01-23 |

## Vai trò của LLM

- **LLM làm**: không làm gì trong lõi miền. Tính năng không gọi mô hình ngôn ngữ.
- **LLM không làm**: không đặt trạng thái, không đặt mức, không giao đội. Đầu ra của mô hình chỉ vào hệ thống
  dưới dạng `ExtractedRequest` sau khi qua kiểm tra ngữ nghĩa (AG1). Tác nhân loại mô hình bị hàm chuyển đối
  xử chặt như hệ thống: không vào được `ASSIGNED`, `REJECTED`, `ESCALATED`, không hạ được P1.
- **Khi LLM hỏng hoặc vắng**: lõi miền không đổi hành vi; bất biến I1–I7 vẫn được kiểm đầy đủ.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Giao đội (`PROPOSED` hoặc `ESCALATED` sang `ASSIGNED`) | `chi_huy` | sau khi bộ giải đề xuất, trước khi gửi thẻ nhiệm vụ (điểm dừng của F14) | POL-004 | `STATE:PROPOSED->ASSIGNED` mang mã người duyệt và vai trò; `PLAN:DA_DUYET` |
| Bác bỏ sự vụ (`REVIEW` sang `REJECTED`) | người (`truc_xa` hoặc `chi_huy`) | hàng chờ duyệt (F13) | POL-005 | `STATE:REVIEW->REJECTED` kèm lý do |
| Hạ mức P1 | người có vai trò, bắt buộc có lý do | thao tác đổi mức (F13) | POL-001 | `PRIORITY_OVERRIDE` ghi mức cũ, mức mới, lý do, vai trò |
| Đề nghị cấp trên hỗ trợ (`TRIAGED` sang `ESCALATED`) | `chi_huy` | thao tác leo thang (GĐ1, F14) | chặn ở hàm chuyển; luật chính sách riêng nếu F18 bổ sung | `STATE:TRIAGED->ESCALATED` |
| Xác nhận sự vụ (`UNCONFIRMED` sang `CONFIRMED`) | người ghi kết quả gọi lại | sau cuộc gọi lại (F10, F13) | chặn ở hàm chuyển (I2) | `CALLBACK` rồi `STATE:UNCONFIRMED->CONFIRMED` |
| Thu hồi lệnh giao (`ASSIGNED` sang `TRIAGED`, GĐ2+, F34 PR #38) | `chi_huy`; GĐ2+ cả `chi_huy_tinh` | thao tác thu hồi trên bảng điều động, trước khi đội bấm "Nhận" | chặn ở hàm chuyển (I1); luật chính sách riêng nếu F18 bổ sung | `STATE:ASSIGNED->TRIAGED` kèm lý do và vai trò |

Các loại hành động mới của User Story 8 và 10 đều là hành động có hậu quả; người phê duyệt, điểm dừng và luật chính
sách của từng loại do spec đề nghị đặc tả, số luật do chủ F18 cấp: `DOI_CHE_DO` (POL-013), `GOI_DICH_VU_BAN_DO`
(POL-007), `GUI_TIN_DOI` (POL-014), `PHAT_CAU_THOAI` (POL-016), `DUYET_DIEU_DONG_NGOAI_XA` (POL-017),
`XUAT_TONG_QUAN_QUOC_GIA` (POL-018), `GUI_DOI_TAC` (POL-019), `BAT_BAN_PHAT_HANH` và `QUAY_VE_BAN_PHAT_HANH` (POL-020),
`KICH_HOAT_GOI_VUNG` (POL-022). F01 chỉ thêm tên loại vào hợp đồng. POL-012, POL-015 và POL-021 (tin đồng hành của F42,
PR #52) áp trên `GUI_TIN_DAN` có sẵn, POL-023 (chuyển dữ liệu ra nước ngoài của F43) áp trên `GOI_LLM_DAM_MAY` có sẵn,
nên không thêm loại hành động.

Hệ thống chỉ tự làm các chuyển không có hậu quả ra ngoài (chuẩn hóa, gộp, xếp mức, đề xuất, đánh dấu cũ) và
phát cảnh báo nội bộ cho bàn trực; không chuyển nào của hệ thống gửi tin hay giao việc ra ngoài.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Mọi kiểm tra chạy như nhau; bất biến không bao giờ tắt. Đầu ra mô hình đám mây chỉ vào hệ thống qua hợp đồng có kiểm tra | nhãn nguồn `live`, `cached` hoặc `rules` đi kèm từng yêu cầu đã trích |
| DEGRADED | Như ONLINE; chậm hơn nhưng không bỏ tin. Vùng hoạt động đọc từ cấu hình cục bộ, không cần dịch vụ ngoài | như ONLINE |
| OFFLINE | Lõi miền không cần mạng; mọi kiểm tra chạy cục bộ; bộ kiểm thử chạy ở chế độ OFFLINE | `rules` hoặc `cached`; nhãn chế độ `OFFLINE` do F19 hiển thị |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| `contact_ref` của tin và yêu cầu | Không, là khóa tham chiếu; số thật nằm ở kho dữ liệu cá nhân (F05) | sự vụ, tin đã che | bàn trực; số thật chỉ bàn trực và đội được giao | Không |
| Văn bản tin gốc | Có thể có (số di động đã che; họ tên và số máy bàn chưa che, lỗi đã biết thuộc F05) | kho tin | bàn trực, người chỉ huy | ONLINE: chỉ sau khi che và qua cổng chính sách (F07, F18); OFFLINE: không |
| Vị trí (tọa độ, xã, thôn) | Có, là nơi ở của hộ | sự vụ | bàn trực, người chỉ huy, đội được giao | GĐ0: không. Gợi ý địa chỉ trực tuyến chỉ ở ONLINE, theo luật POL-007, đang làm — nhánh tích hợp bản đồ (tên nhánh ở plan.md) |
| Nhóm dễ tổn thương (người già, nằm liệt, thai phụ, bệnh nền) | Có, dữ liệu nhạy cảm về sức khỏe | sự vụ | bàn trực, người chỉ huy, đội được giao | Không |
| Mã và vai trò cán bộ trong nhật ký | Có (định danh cán bộ) | nhật ký quyết định | người chỉ huy, quản trị, giám khảo khi kiểm toán | Không |
| Lý do ghi đè do người nhập | Có thể có (nhập tự do) | quyết định xếp mức, nhật ký | như dòng trên | Không; GĐ1 rà dáng số điện thoại và họ tên trước khi ghi (F02) |
| Vị trí người dân tự gửi (GĐ1, F05) | Có, là nơi người dân đang ở | tin gốc, rồi vị trí của sự vụ | bàn trực, người chỉ huy, đội được giao | Như dòng vị trí ở trên |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% chuyển ngoài bảng chuyển hợp lệ trong bộ kiểm thử bị từ chối, không đổi trạng thái và không sinh bản ghi nhật ký [Mục tiêu].
- **SC-002**: 0 lần hệ thống hoặc mô hình tự hạ P1, tự giao đội, tự bác bỏ hay tự đẩy sự vụ vào `ESCALATED` khi phát lại kịch bản S1 và chạy toàn bộ kiểm thử [Mục tiêu].
- **SC-003**: 0 chỗ gán thẳng trạng thái sự vụ ngoài hàm chuyển trung tâm trong mã nghiệp vụ [Mục tiêu].
- **SC-004**: 0 tin bị mất vì tọa độ ngoài địa bàn; 0 lần tọa độ ngoài địa bàn được dùng để đề xuất giao đội; 100% tin như vậy mà không còn thông tin vị trí khác thành sự vụ chờ hỏi lại vị trí [Mục tiêu].
- **SC-005**: GĐ1: 1.000 chuỗi chuyển ngẫu nhiên không có vi phạm I1, I2, I6 nào, số bản ghi nhật ký bằng số chuyển thành công, chạy xong trong ≤ 10 giây trên máy CI [Mục tiêu].
- **SC-006**: GĐ1: 15/15 hợp đồng có trong lõi miền và có kiểm thử đầu vào sai nghĩa [Mục tiêu]; hiện có 13/15 [Đã đo: kiểm kê lớp ngày 10/12/2026].
- **SC-007**: Bảng chuyển có 16 trạng thái và 26 chuyển từ GĐ0 [Đã đo: đếm bảng chuyển ở merge `756a361` ngày 10/12/2026; trước PR #46 là 24 chuyển]; bộ chuyển cuối có 27 chuyển sau T036 [Đã đo: đếm `ALLOWED` ngày 18/12/2026, khớp bảng của tài liệu kiến trúc qua `backend/tests/test_architecture_doc.py`].

## Phụ thuộc

- Không phụ thuộc bắt buộc: F01 là gốc của đồ thị phụ thuộc (danh mục tính năng mục 1).
- Tính năng dùng trực tiếp F01: F02 (nhật ký quyết định), F03 (bộ điều phối), F05 (tiếp nhận), F06 (chuẩn hóa văn bản), F18 (lá chắn chính sách); mọi tính năng khác dùng gián tiếp.
- Phối hợp ở GĐ0:
  - F01 tự làm trọn việc bỏ tự leo thang ở bước đề xuất: điều kiện tác nhân ở hàm chuyển và sửa điểm gọi ở
    bước đề xuất, cùng một lần gộp (#13 mục 10 giao lỗi này cho F01 và F13). Spec chính của F03 (PR #7) không nhận phần
    này; góp ý duyệt PR #7 đề nghị F03 thêm dòng TRIAGED → ESCALATED (chỉ người chỉ huy) vào bảng trạng thái và dẫn chiếu AC-F01-10, không sửa lần hai.
  - F11 (chủ: Tiến): F01 làm hàm giữ sàn P1 và sửa điểm gọi khi xếp lại (#13 mục 5 ghi lỗi này cho F11); spec
    F11 tham chiếu việc này, không làm lại. Nếu trưởng nhóm giao điểm gọi cho F11 thì F01 chỉ giữ hàm thuần.
  - F08 (chủ: Tiến) sở hữu bước định vị; F01 chỉ thêm bản vá tối thiểu để kiểm tra vùng hoạt động không làm
    mất tin. Khung bao địa bàn dùng chung một nguồn với phần đang làm — nhánh tích hợp bản đồ (tên nhánh ở
    plan.md), không định nghĩa khung thứ hai: theo D7, nhánh đó dùng định nghĩa vùng đã gộp ở PR #46 khi gộp (F08-T001).
  - F14 (chủ: Tiến) hiển thị đầy đủ cảnh báo thiếu đội trong bảng điều động; F01 chỉ thêm thông báo nổi tối
    thiểu. F12 hiển thị lỗi chuyển bằng tiếng Việt.
  - F17 (PR #9): khi không còn sự vụ nào ở `ESCALATED`, lỗi "báo cáo tình hình bỏ sót P1 ở `ESCALATED`" không
    lộ ra trong demo; F01 không sửa báo cáo.
- Phối hợp ở GĐ1: F14 làm thao tác leo thang và trả về hàng chờ trên giao diện; F17 thêm hai hợp đồng `SitRep`, `CAPAlert`; F26 cung cấp danh tính và vai trò thật cho tác nhân.
- Yêu cầu đổi hợp đồng của spec GĐ1 (User Story 8): F05 (PR #23, câu hỏi Q3, Q4) giới hạn văn bản và vị trí tự gửi, F01 làm (T053) và đề nghị F05-T029 dùng lớp `ReportedLocation` của lõi miền thay vì định nghĩa lớp thứ hai; F19 (PR #10) loại hành động `DOI_CHE_DO`, F19-T012 làm, F01 duyệt (T054); F38 (PR #25, câu hỏi Q3) kênh `ra_soat`, F38-T022 làm, F01 duyệt (T054). Loại bằng chứng "hồ sơ hộ" của F38 do chủ F10 quyết (PR #20); khi thêm, giá trị vào từ vựng của lõi miền theo cùng quy tắc đối chiếu lược đồ.
- Yêu cầu đổi hợp đồng của spec GĐ2+ (User Story 9, 10). Spec đề nghị đã có việc làm mã thì làm ở đó, F01 viết kiểm thử
  trước và duyệt; phần chưa spec nào nhận thì F01 làm:
  - F33 (PR #37, câu hỏi Q4): `chi_huy_tinh` vào tập vai I1 và POL-004. F33-T051 làm, nhưng qua một vị từ riêng cho I1; vị từ chỉ huy
    của I4 giữ nguyên (T057); POL-004 đọc cùng tập vai đó, không giữ danh sách thứ hai (T064, cùng F18-T059). Các vai mới do F33-T019 thêm, sau khi chủ F26 đồng ý. Hai loại hành động mới của F33 vào mã cùng PR
    với luật của chúng (F33-T052, F33-T099), F01 duyệt (T061).
  - F34 (PR #38, câu hỏi Q6): (a) tác nhân, thời điểm gốc và nơi ghi nhật ký ở tầng dịch vụ, F01 làm (T059); (b) chuyển thu hồi
    lệnh giao, F34-T062 làm dòng bảng chuyển, F01 làm hàm dịch vụ trả đội và duyệt (T058). Nếu Vai A duyệt sớm, (b) có thể
    vào cùng thay đổi với T036 ở GĐ1.
  - F31 (PR #36, câu hỏi Q6): mối nguy `nguy_hiem_tinh_mang`, F31-T033 làm, F01 viết kiểm thử hợp đồng và duyệt (T065).
    Việc này chặn F31: chưa gộp thì không bật tổng đài tự động trên đường dây thật; loại hành động `PHAT_CAU_THOAI`
    vào mã cùng PR với luật POL-016 (F31-T053), F01 duyệt (T061).
  - F29 (PR #34): loại hành động `GUI_TIN_DOI` vào mã cùng PR với luật POL-014 (F29-T068), F01 duyệt (T061).
  - F37 (PR #51, câu hỏi Q1): loại hành động `BAT_BAN_PHAT_HANH`, `QUAY_VE_BAN_PHAT_HANH` vào mã cùng PR với luật
    POL-020 (F37-T018, F37-T094), F01 duyệt (T061); dữ liệu kèm đúng ba khóa và mã bản phát hành tùy chọn trong bản ghi
    nhật ký (F37-T018, F37-T019), F01 viết kiểm thử hợp đồng và duyệt (T066); phần băm của trường mới thuộc F02.
  - F43 (PR #57, câu hỏi Q4, Q6): loại hành động `KICH_HOAT_GOI_VUNG` cùng PR với POL-022 (F43-T081, F43-T082); mã lý do
    của kết luận chính sách, chủ F18 (F43-T060); phép kiểm lãnh thổ theo gói vùng, giữ tên cũ làm bí danh (F43-T030);
    ngôn ngữ của tin gửi người dân (F43-T054). F01 viết kiểm thử hợp đồng và duyệt (T067, T068, T069). Hai luật tên tạm
    của F43 dùng số POL-022, POL-023 do chủ F18 cấp, vì kiểm tra ngữ nghĩa của kết luận chính sách đòi mã dạng POL và
    ba chữ số (T044).
  - F42 (PR #52, câu hỏi Q6): luật tin đồng hành POL-021 áp trên `GUI_TIN_DAN` có sẵn, không cần loại hành động mới;
    F42 cần `RawMessage.composed_at` chỉ để hiển thị và kênh `relay` (F42-T015), F01 viết kiểm thử hợp đồng và duyệt (T070).
  - F36 (PR #44, câu hỏi Q2): loại tác nhân, hai kênh, loại bằng chứng và `GUI_DOI_TAC` kèm kiểm dữ liệu kèm, F36-T020 làm,
    F01 duyệt (T062); cách tính trọng số của bằng chứng mới thuộc F10.
  - F35 (PR #39): nguồn kết quả `drill` và điều kiện chế độ diễn tập, F35-T084 làm, F01 duyệt (T062).
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Kiểm chứng mô hình hình thức cho máy trạng thái (GĐ2+ theo danh mục tính năng mục 2).
- Định nghĩa trường của `SitRep` và `CAPAlert` (F17).
- Tác vụ chạy định kỳ gọi phép kiểm I4 và I5 khi không phát lại kịch bản (F03); F01 chỉ cung cấp phép kiểm.
- Giao diện duyệt, đổi mức, leo thang (F12, F13, F14).
- Che họ tên và số máy bàn trong tin gốc (F05).
- Ranh giới hành chính dạng đa giác cho vùng hoạt động (F08, F22 ở GĐ1).
- Gợi ý địa chỉ và tra địa điểm trực tuyến: đang làm — nhánh tích hợp bản đồ (thuộc F08, tên nhánh ở plan.md); F01 không làm lại.
- Nhiều tỉnh, nhiều đơn vị dùng chung một bản triển khai (F33, GĐ2+); F01 chỉ mở tập vai I1 cho `chi_huy_tinh` (User Story 9).
- Sổ trạng thái hộ và hàng rà soát người không lên tiếng (#13 mục 6.1, đang **Chờ quyết**): nếu nhóm chốt thì
  trạng thái của hộ là một vòng đời riêng, không thêm vào 16 trạng thái của sự vụ; việc gắn sự vụ với hộ do
  người chọn khi không chắc.

## Giả định (Assumptions)

- Mỗi bản triển khai GĐ0 phục vụ một tỉnh (Đắk Lắk sau sắp xếp), nên vùng hoạt động là hợp các khung bao huyện cũ của tỉnh đó (D7).
- T của I4 giữ giá trị cấu hình hiện tại là 30 phút cho GĐ0 [Mục tiêu], vì kịch bản demo đã tập với giá trị này; đề án ghi mặc định 10 phút. Trưởng nhóm quyết giá trị cho GĐ1 (xem research.md).
- X của I5 là 6 giờ [Mục tiêu].
- Danh tính và vai trò tác nhân do lớp xác thực cung cấp (F26); GĐ0 dùng tài khoản demo có vai trò.
- Ứng viên vị trí do người trực chọn (đang làm — nhánh tích hợp bản đồ) đi qua cùng kiểm tra vùng hoạt động của F01 khi được áp dụng.
- Mọi dữ liệu ví dụ và kiểm thử là dữ liệu tổng hợp; số điện thoại dạng 0900000xxx.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F01-01 | Một phần | `backend/src/cuunan/domain/state_machine.py:59-62` kiểm bảng chuyển trước khi đổi trạng thái và ghi ở dòng 84-96; `backend/tests/test_state_machine.py::test_illegal_transition_rejected` chỉ thử `RECEIVED → ASSIGNED` và không đếm bản ghi | T004 |
| AC-F01-02 | Đạt | `backend/src/cuunan/domain/models.py:182-191`; `backend/tests/test_models.py::TestTriageDecision::test_system_p1_requires_life_rule` | — |
| AC-F01-03 | Đạt | Đối chiếu lại ở merge `756a361` (PR #46): `backend/src/cuunan/domain/models.py` dòng 104-121 (trường `in_area`; `usable` sai khi ngoài vùng) và dòng 150-159 (ngoài vùng tính là thiếu `location`); `backend/tests/test_models.py::TestExtractedRequest::test_missing_location_and_contact_are_flagged`; `backend/tests/test_models.py::TestLocation::test_outside_vietnam_rejected`; kiểm thử mới nằm trên nhánh tích hợp, chưa có trên nhánh spec này nên ghi tên tệp trần: `test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing`, `test_models.py::TestLocation::test_out_of_area_coordinates_are_not_usable`, `test_location_area.py::test_operator_pin_outside_the_area_is_refused` | — |
| AC-F01-04 | Chưa | — | T028, T031 |
| AC-F01-05 | Đạt | `backend/src/cuunan/domain/state_machine.py:63-65`; `backend/tests/test_state_machine.py::test_i1_only_commander_assigns` | — |
| AC-F01-06 | Đạt | `backend/src/cuunan/domain/state_machine.py:66-68`; `backend/tests/test_state_machine.py::test_i2_confirmed_requires_successful_callback` | — |
| AC-F01-07 | Đạt | `backend/src/cuunan/domain/state_machine.py:69-71`; `backend/tests/test_state_machine.py::test_i6_only_humans_reject` | — |
| AC-F01-08 | Đạt | `backend/src/cuunan/domain/state_machine.py:84-96`; `backend/tests/test_state_machine.py::test_i7_one_ledger_entry_per_transition`; `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` | — |
| AC-F01-09 | Một phần | `backend/src/cuunan/service/center.py:198-200` mọi bước đi qua hàm chuyển, trừ phép gán thẳng ở `backend/src/cuunan/service/center.py:293`; sự vụ mới được tạo ở `CLUSTERED` tại `backend/src/cuunan/fusion/dedup.py:236` và `backend/src/cuunan/domain/models.py:200`. Đối chiếu lại ở `d2cbf13` (11/12): cả ba chỗ vẫn còn, ở `backend/src/cuunan/service/center.py` dòng 512 (`inc.state = S.RECEIVED`), `backend/src/cuunan/domain/models.py` dòng 222 và `backend/src/cuunan/fusion/dedup.py` dòng 678 | T005, T008 |
| AC-F01-10 | Một phần | Đối chiếu lại ở merge `756a361` (PR #46, nhánh `feat/khung-du-an`): `backend/src/cuunan/domain/state_machine.py` dòng 74-77 chặn mọi tác nhân không phải người chỉ huy vào `ESCALATED` với mã I4; `backend/src/cuunan/service/center.py` dòng 916-919 và 944-963 giữ P1 thiếu đội ở `TRIAGED`, ghi một bản ghi `ALERT:P1_KHONG_DU_DOI` và phát một sự kiện `alert`. Kiểm thử nằm trên `feat/khung-du-an`, chưa có trên nhánh spec này nên ghi tên tệp trần: `test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation`, `test_p1_no_team.py::test_p1_without_free_team_stays_queued_and_is_assigned_once_a_team_is_free`, `test_p1_no_team.py::test_system_never_escalates_on_its_own`. Đối chiếu lại ở `d2cbf13` (11/12, sau PR #27, #31, #28, #47): `test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert` (viết đỏ trước ở `84cea8d`, gộp ở PR #31) khẳng định đủ bốn ý của phần luồng (T007 xong); `test_state_machine.py::test_only_commander_escalates` (PR #31) thử cả tác nhân mô hình nhưng chỉ khẳng định bị từ chối, chưa khẳng định mã I4; thông báo nổi trên bàn trực đã gộp ở PR #47 (`live-stream.ts` dòng 173-178) nhưng chưa có kiểm thử, và trình phát lại S1 không gọi bước đề xuất nên cảnh báo này không phát khi phát lại. Cập nhật 11/12 ở `1914888`: `test_state_machine.py::test_only_a_commander_escalates_and_only_a_human_closes_an_escalation` (dòng 131-139) thử thêm `Actor(MODEL, "llm")` và `Actor(MODEL, "llm", Role.CHI_HUY)`, khẳng định từ chối với mã I4 và nhật ký rỗng (commit `9f777dd`, gộp ở PR #61 `f77f49d`; T006 xong). Còn thiếu: bằng chứng thông báo hiện trên bàn trực (T011) | T011 |
| AC-F01-11 | Một phần | Đối chiếu lại ở merge `756a361` (PR #46): `backend/src/cuunan/geo/locate.py` dòng 70-81 đặt kết quả kiểm vùng cho ghim; kiểm thử trên nhánh tích hợp, ghi tên tệp trần: `test_location_area.py::test_gps_inside_and_outside_the_area` (ghim 21.0285, 105.8542 ngoài vùng), `test_location_area.py::test_points_in_the_merged_province_are_in_area` (điểm 12.8896, 109.257 trong vùng), `test_models.py::TestExtractedRequest::test_out_of_area_location_counts_as_missing`. Đối chiếu lại ở `d2cbf13` (11/12): `test_models.py::test_out_of_area_coordinates_flagged_with_ask_back` (viết đỏ trước ở `84cea8d`, gộp ở PR #31) dùng đúng tin không dấu và hai ghim của tiêu chí, nhưng dựng khung vùng ngay trong kiểm thử thay vì vùng Đắk Lắk từ cấu hình | T013 |
| AC-F01-12 | Một phần | Đối chiếu lại ở merge `756a361` (PR #46): `backend/src/cuunan/service/center.py` đưa tin có ghim ngoài vùng vào `NEED_INFO` với lý do "Vị trí ngoài địa bàn — cần xác minh", gửi mẫu `HOI_VI_TRI` và không đưa sự vụ vào phương án nào; kiểm thử trên nhánh tích hợp, ghi tên tệp trần: `test_location_area.py::test_out_of_area_report_waits_for_a_human_and_is_never_proposed` (dùng ghim ở Hà Nội, chưa phải tin và ghim của tiêu chí). Đối chiếu lại ở `d2cbf13` (11/12): `test_center_flow.py::test_out_of_area_pin_becomes_need_info` (đúng tin và ghim của tiêu chí; viết đỏ trước ở `84cea8d`, gộp ở PR #31) đạt phần tin chỉ có ghim ngoài vùng (T014 xong); tọa độ được giữ kèm kết quả ngoài địa bàn thay vì bị gạt (D7). Tin có cả ghim ngoài vùng và tên xã trong địa bàn vẫn vào `NEED_INFO`, chưa đi tiếp ở cấp xã (`locate.py` dòng 69-81 ở `d2cbf13` trả ngay vị trí của ghim) | T018 |
| AC-F01-13 | Đạt | `backend/src/cuunan/domain/models.py:189-190`; `backend/tests/test_models.py::TestTriageDecision::test_human_p1_without_rule_needs_reason` | — |
| AC-F01-14 | Đạt | Đối chiếu ở `d2cbf13` (11/12): `backend/src/cuunan/service/center.py` dòng 541-586 ở `d2cbf13` (`_retriage`: P1 cũ mà mức tính lại khác P1 thì đề nghị hạ của hệ thống đi qua cổng, POL-001 chặn và ghi một `POLICY:CHAN`, sự vụ giữ P1 và giữ trạng thái, bản ghi TRIAGE mang `p1_held`), dòng 226-246 (`_hold_p1`); commit `372766a`, `beb12b2`, gộp ở PR #46 (merge `756a361`). Kiểm thử trên nhánh tích hợp, ghi tên tệp trần: `test_center_flow.py::test_retriage_never_lowers_system_p1` (đúng hai tin của tiêu chí; viết đỏ trước ở `84cea8d`, gộp ở PR #31, merge `6d3957b`), `test_p1_floor.py::test_spec_scenarios_keep_p1_and_state_with_one_pol001_block`, `test_state_machine.py::test_hold_p1_unit`. Lệch bản đặc tả: dấu giữ sàn là `p1_held` thay cho `kept_p1_floor` và `proposed`; hàm thuần nằm ở tầng dịch vụ | T020, T022 (GĐ1: tách hàm vào lõi miền, không đổi hành vi) |
| AC-F01-15 | Một phần | Cổng chính sách đạt: `backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py:13-27`; `backend/tests/policy/test_pol_001_p1_downgrade.py::test_system_cannot_downgrade_p1` (hệ thống và mô hình bị chặn); `backend/tests/policy/test_pol_001_p1_downgrade.py::test_human_with_reason_may_downgrade`; nhật ký: mã ghi `PRIORITY_OVERRIDE` có mã người, vai trò, mức cũ, mức mới, lý do ở `backend/src/cuunan/service/center.py:504-515`, nhưng `backend/tests/test_center_flow.py::test_human_cannot_be_silently_overridden_downward` chỉ khẳng định `from == "P1"`, chưa khẳng định tác nhân, mức mới và lý do | T050 |
| AC-F01-16 | Một phần | Ở `f79e2cc`: `backend/src/cuunan/domain/state_machine.py:103-109`; `backend/src/cuunan/service/center.py:763-775`; `backend/tests/test_state_machine.py::test_i4_p1_overdue`; đối chiếu lại ở merge `756a361` (PR #46): `p1_overdue` tính cả `ESCALATED` và bỏ `REJECTED` (commit `3689313`, `4a1d394`); kiểm thử trên nhánh tích hợp, ghi tên tệp trần: `test_state_machine.py::test_i4_escalated_p1_is_still_without_a_team`, `test_state_machine.py::test_i4_a_p1_a_human_rejected_is_not_overdue`, `test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued` (kiểm thử cũ `test_tick_raises_p1_alert_and_stale` đã bị thay). Đối chiếu lại ở `d2cbf13` (11/12): "đúng một cảnh báo" đã được khẳng định cho P1 ở `ESCALATED` (`test_p1_no_team.py::test_escalated_p1_still_raises_the_overdue_alert`, hai lần kiểm định kỳ, T đọc từ cấu hình) và qua vòng kiểm tra của API (`test_api.py::test_background_tick_raises_p1_overdue_alert_without_replay`). Còn thiếu ca P1 ở `TRIAGED` và ca `ASSIGNED` không cảnh báo | T025 |
| AC-F01-17 | Đạt | Đối chiếu lại ở merge `756a361` (PR #46): `backend/src/cuunan/domain/state_machine.py` dòng 125-134 ở `756a361` trả `False` cho P1 (commit `acac208`); `backend/tests/test_state_machine.py::test_i5_stale_only_for_relative_reports`; kiểm thử mới trên nhánh tích hợp, ghi tên tệp trần: `test_state_machine.py::test_i5_never_takes_a_p1_out_of_the_queue`, `test_center_flow.py::test_tick_raises_p1_alert_and_keeps_a_relative_reported_p1_queued`, `test_center_flow.py::test_tick_marks_a_relative_reported_p2_stale_and_asks_the_citizen`. Hai kiểm thử cuối thay `test_tick_raises_p1_alert_and_stale` của `f79e2cc` | — |
| AC-F01-18 | Chưa | — | T029 |
| AC-F01-19 | Chưa | — | T030 |
| AC-F01-20 | Chưa | — | T029, T031 |
| AC-F01-21 | Đạt | Bộ chuyển cuối khỏi `ESCALATED` (Vai A duyệt 18/12/2026): `ESCALATED → TRIAGED` chỉ cho người chỉ huy, `ESCALATED → RESOLVED` chỉ cho người, hệ thống bị từ chối ở cả hai — `backend/tests/test_state_machine.py::test_escalated_has_human_exits`; `backend/tests/test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue`; `backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue`; sự vụ trả về được đề xuất lại: `backend/tests/test_p1_no_team.py::test_escalated_p1_is_still_proposed_when_a_commune_team_frees_up` | T032, T036, T037, T038 |
| AC-F01-22 | Một phần | `backend/src/cuunan/domain/state_machine.py:59-71` mới kiểm tác nhân cho I1 và I6 | T033, T039 |
| AC-F01-23 | Chưa | — | T034, T040 |
| AC-F01-24 | Chưa | — | T035, T041 |
| AC-F01-25 | Một phần | `backend/src/cuunan/domain/models.py:51-54` gốc cấm trường lạ; 13/15 lớp hợp đồng trong `backend/src/cuunan/domain/models.py`; `backend/tests/test_models.py::TestExtractedRequest::test_extra_fields_forbidden` | T043, T044, T045 |
| AC-F01-26 | Chưa | `backend/src/cuunan/domain/models.py:66` giới hạn văn bản 4.000 ký tự; `RawMessage` chưa có vị trí tự gửi | T051, T053 |
| AC-F01-27 | Chưa | `backend/src/cuunan/domain/models.py:298-305` chưa có loại `DOI_CHE_DO` | T052, T054 |
| AC-F01-28 | Chưa | `backend/src/cuunan/domain/enums.py:8-14` chưa có kênh `ra_soat` | T052, T054 |
| AC-F01-29 | Chưa | `backend/src/cuunan/domain/state_machine.py:48-50` vị từ chỉ huy chỉ nhận `chi_huy`; `backend/src/cuunan/domain/enums.py:124-128` chưa có vai cấp tỉnh; `backend/src/cuunan/policy/rules/pol_004_dispatch_approval.py:15` POL-004 so vai riêng với `chi_huy`, không đọc vị từ của hàm chuyển | T055, T057, T064 |
| AC-F01-30 | Chưa | `backend/src/cuunan/domain/state_machine.py:29` từ `ASSIGNED` chỉ đi được `EN_ROUTE` | T055, T058 |
| AC-F01-31 | Chưa | `backend/src/cuunan/service/center.py:529-534` thao tác lấy giờ từ đồng hồ máy chủ và ghi vào nhật ký của bộ điều phối | T056, T059 |
| AC-F01-32 | Chưa | `backend/src/cuunan/domain/enums.py:24-30` chưa có `nguy_hiem_tinh_mang` | T060, T065 |
| AC-F01-33 | Chưa | `backend/src/cuunan/domain/models.py:298-305` chưa có bốn loại hành động | T060, T061 |
| AC-F01-34 | Chưa | `backend/src/cuunan/domain/enums.py:118-121` chỉ có ba loại tác nhân; `backend/src/cuunan/domain/enums.py:8-14` chưa có hai kênh | T060, T062 |
| AC-F01-35 | Chưa | `backend/src/cuunan/domain/enums.py:131-136` chỉ có `live`, `cached`, `rules` | T060, T062 |
| AC-F01-36 | Chưa | `backend/src/cuunan/domain/models.py:298-305` chưa có hai loại hành động phát hành, dữ liệu kèm là từ điển tự do; `backend/src/cuunan/domain/models.py:132` và `backend/src/cuunan/domain/models.py:178` yêu cầu đã trích và quyết định xếp mức chỉ có `model_version`; `backend/src/cuunan/domain/enums.py:124-128` chưa có ba vai quản trị mô hình; `backend/src/cuunan/domain/models.py:319-332` bản ghi nhật ký chưa có mã bản phát hành và mã gói vùng | T061, T066 |
| AC-F01-37 | Chưa | `backend/src/cuunan/domain/models.py:298-305` chưa có `KICH_HOAT_GOI_VUNG`; `backend/src/cuunan/domain/models.py:47-48` phép kiểm lãnh thổ là khung Việt Nam cố định; `backend/src/cuunan/domain/models.py:286-292` tin gửi người dân chưa có ngôn ngữ; `backend/src/cuunan/domain/models.py:313-316` kết luận chính sách chưa có mã lý do | T067, T068, T069 |
| AC-F01-38 | Chưa | `backend/src/cuunan/domain/models.py:60-65` tin gốc chỉ có `received_at`; `backend/src/cuunan/domain/enums.py:8-14` chưa có kênh `relay` | T070 |

Ghi chú đối chiếu (chỉ đọc mã, không chạy kiểm thử vì máy thiếu bộ nhớ; ngày 10/12/2026):

- Hệ thống tự hạ P1 khi xếp lại: `backend/src/cuunan/service/center.py:322-342` gán thẳng quyết định mới vào sự vụ, kể cả khi mức thấp hơn P1. Luật POL-001 (`backend/src/cuunan/policy/rules/pol_001_p1_downgrade.py:13-27`) chỉ được gọi ở thao tác đổi mức của người (`backend/src/cuunan/service/center.py:458-474`), không ở bước xếp lại.
- Hệ thống tự đẩy P1 thiếu đội vào `ESCALATED`: `backend/src/cuunan/service/center.py:618-622`. Đây là nơi duy nhất trong mã đưa sự vụ vào `ESCALATED` (không có endpoint nào dẫn tới). Bảng chuyển không có lối ra nào khỏi `ESCALATED` ngoài `ASSIGNED`, và `backend/src/cuunan/domain/state_machine.py:107` coi `ESCALATED` là đã xử lý nên I4 không cảnh báo nữa. F01 làm cả điều kiện ở hàm chuyển (T009) lẫn sửa bước đề xuất (T010), cùng một commit. Spec F03 chính (PR #7) không nhận phần này, và góp ý duyệt PR #7 cũng để phần sửa cho F01, nên không được để việc này giữa hai spec.
- Tọa độ ngoài địa bàn: `backend/src/cuunan/geo/locate.py:37-39` nhận mọi tọa độ trong khung lãnh thổ với độ tin cậy 0,9. `backend/src/cuunan/config.py:55` đã có danh sách tỉnh hoạt động nhưng chưa có khung tọa độ.
- Hàm chuyển đổi trạng thái ở `backend/src/cuunan/domain/state_machine.py:86` trước khi ghi nhật ký ở dòng 89, nên ghi lỗi thì trạng thái đã đổi mà không có bản ghi (AC-F01-24).
- T của I4 trong mã là 30 phút (`backend/src/cuunan/config.py:68`); X của I5 là 6 giờ (`backend/src/cuunan/config.py:69`).
- Gợi ý địa chỉ trực tuyến đang làm — nhánh feat/goong-geo (chưa gộp); F01 không sửa phần đó, chỉ cung cấp kiểm tra vùng hoạt động để nhánh này dùng lại.
- Ngày 11/12/2026 đối chiếu lại các dòng AC-F01-09, AC-F01-10, AC-F01-11, AC-F01-12, AC-F01-14, AC-F01-16 ở `d2cbf13` (nhánh tích hợp sau PR #46, #27, #31, #28, #47), cũng chỉ đọc mã và kết quả CI: CI xanh ở cả năm PR và ở `d2cbf13`. Số dòng viết sau dấu hai chấm trong bảng là số dòng ở `f79e2cc`, tức mã mà nhánh spec này mang; số dòng ở `d2cbf13` viết bằng chữ "dòng".
