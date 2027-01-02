# F25 — Quan sát và truy vết

<!--
  Spec của F25 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/025-observability
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
  Tên dịch vụ truy vết ở FEATURES.md mục 2 và 3 được thay bằng "dịch vụ truy vết" và "công cụ xem vết".
-->

**Mã tính năng**: F25
**Mô-đun**: M7 (Lớp Tin cậy)
**Giai đoạn**: GĐ1
**Cỡ**: S
**Vai phụ trách**: Vai B (backend và điều phối: ghi vết theo bước, đo token, đích gửi vết, trạng thái truy vết); phối hợp Vai C (bảng giá, tổng hợp token và chi phí cho bộ đánh giá F24), Vai E (phát lại S1 bật và tắt truy vết, diễn tập bước "mở vết" của demo Chung kết), Vai A (đích gửi vết, dữ liệu cá nhân, khai báo AI, các câu hỏi mở)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/025-observability/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F03 → F25, F07 → F25), mục 2 (dòng F25: GĐ0 "Không", GĐ1 "Vết từng yêu cầu, chi phí", GĐ2+ "Cảnh báo trôi dạt"), mục 3 (F25); hiến pháp `.specify/memory/constitution.md` (nguyên tắc III, IV, VI, VII, VIII, IX, XI, XII); `docs/kien-truc/README.md` mục 2 (sơ đồ container, dòng `graph/`) và mục 7; ADR-0006, ADR-0007; báo cáo mô tả dự án mục 5.8, 7 (bảng lớp "Quan sát"), 9.1 (chi phí trên 1.000 yêu cầu), 10.2 (tuần 2 và 3; luồng demo Chung kết bước 9) và 13; bản idea thống nhất (issue #13) mục 4, 5, 8, 9 và 10 (dòng F07: nhà cung cấp mô hình mới phải qua cùng cổng chính sách); spec F24 (`specs/024-eval-harness/`, kịch bản chi phí trên 1.000 yêu cầu), spec F27 (`specs/027-deploy-ci/`, kịch bản hồ sơ quan sát); bản đối chiếu mã ngày 10/12/2026

## Tóm tắt

F25 cho nhóm phát triển và giám khảo **nhìn thấy một tin đi qua hệ thống như thế nào**: mỗi tin có một vết gồm một
đoạn cho mỗi bước của luồng tiếp nhận (trích xuất, gộp, xếp mức, phản hồi), một đoạn cho mỗi lần gọi mô hình kèm số
token và chi phí, và đoạn cho từng nút của luồng duyệt và luồng điều động. Vết dùng để gỡ lỗi, để đo chi phí thật thay
cho ước tính ở báo cáo mô tả dự án mục 9.1 (F24 đọc số này), và để trình chiếu ở bước 9 của demo Chung kết ("mở vết của
một yêu cầu để thấy từng bước, từng lần gọi mô hình và chi phí").

Ba ràng buộc định hình tính năng: vết **không mang dữ liệu cá nhân** (AG6, hiến pháp nguyên tắc VIII); vết **chỉ đi tới
máy cục bộ hoặc máy trong danh sách cho phép** và tắt được khi OFFLINE (AG7); và truy vết **không bao giờ làm hỏng hay
đổi kết quả xử lý tin** — dịch vụ truy vết tắt, treo hay đầy thì xử lý tin vẫn như cũ, chỉ có một cảnh báo. Vết là siêu
dữ liệu vận hành, không phải nhật ký quyết định: nhật ký chuỗi băm (F02) vẫn là nguồn chứng minh duy nhất.

F25 chỉ có phạm vi GĐ1 (`docs/FEATURES.md` mục 2), nên không có story [GĐ0]. Đối chiếu mã ngày 10/12/2026: chưa có
truy vết nào; mã chưa đọc số token của phản hồi mô hình; dịch vụ truy vết chưa có trong tệp khởi động dịch vụ. Phần đã
có và F25 dựa vào: che số di động ở cổng tiếp nhận, bản ghi nhật ký `EXTRACT` cho mỗi tin (nguồn kết quả, phiên bản mô
hình, lỗi mô hình, có lên mô hình lớn hay không), điểm kiểm tra sức khỏe có chế độ vận hành.

## Clarifications

### Phiên 2026-12-10

- H: Vết được gửi tới đâu, và có được dùng dịch vụ truy vết dạng thuê bao đặt ở nước ngoài không? → Đ: Không. Vết chỉ
  đi tới một dịch vụ truy vết **tự cài đặt**, mặc định trên chính máy chạy hệ thống; máy khác chỉ được nhận vết khi địa
  chỉ của nó nằm trong danh sách cho phép do quản trị viên đặt, và việc thêm một máy ngoài máy cục bộ cần Vai A duyệt
  về pháp lý (đích phải đặt trong nước, có hợp đồng xử lý dữ liệu nếu là bên thứ ba). Đích không hợp lệ thì không gửi vết
  nào và ghi một cảnh báo (AC-F25-12). Căn cứ: `docs/FEATURES.md` mục 3 ("tự host"), AG6, hiến pháp nguyên tắc VIII, báo
  cáo mô tả dự án mục 9.3 (triển khai trên máy trong nước), issue #13 mục 6.3 (pháp lý khi gửi dữ liệu cho bên thứ ba).
- H: Vết có ghi nội dung tin, đầu vào và đầu ra của mô hình không? → Đ: Không, ở mọi chế độ của GĐ1. Vết chỉ mang các
  thuộc tính trong một danh sách cho phép cố định: mã tin, mã sự vụ, tên bước, thời gian, chế độ, nhãn nguồn, nhà cung cấp
  và phiên bản mô hình, số token, chi phí, loại lỗi, các số đếm và mức (AC-F25-11). Lý do: bộ che ở cổng tiếp nhận hiện chỉ
  nhận ra số di động, chưa nhận ra số máy bàn và họ tên (lỗi đã biết của F06, F18); nội dung tin, cụm địa chỉ và đầu ra mô
  hình (có cụm địa chỉ chép nguyên văn) vì vậy có thể còn dữ liệu cá nhân. Ghi nội dung vào vết để ở Ngoài phạm vi.
- H: Chi phí tính thế nào, nhất là với mô hình cục bộ và khi phản hồi không có số token? → Đ: Chi phí = số token vào và
  ra **đo được trong phản hồi** của lần gọi × bảng giá có ngày lưu trong repo. Mô hình chạy cục bộ ghi 0 đồng tiền gọi mô
  hình kèm nhãn "mô hình cục bộ" và thời gian chạy. Phản hồi không có số token, hoặc mô hình không có trong bảng giá, thì
  ghi "chưa đo", không ước lượng từ độ dài văn bản (AG8; khớp quyết định R12 ở `specs/024-eval-harness/research.md`).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Mọi tin trong kịch bản là dữ liệu tổng hợp; số điện thoại chỉ dùng dải 0900000xxx, email chỉ dùng `@example.com`.
"Vết" là một cây các "đoạn" (span); mỗi đoạn có tên bước bằng tiếng Việt có dấu, thời điểm bắt đầu, thời lượng và các
thuộc tính trong danh sách cho phép. "Công cụ xem vết" là giao diện của dịch vụ truy vết tự cài đặt.

### User Story 1 — Xem vết đầu–cuối của một tin, kèm token và chi phí [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: nhóm phát triển (Vai B, Vai C) khi gỡ lỗi; người điều khiển demo; giám khảo (xem vết ở bước 9
của demo Chung kết)

Một tin vào hệ thống, đi qua luồng tiếp nhận rồi có thể qua luồng duyệt và luồng điều động. Người xem mở công cụ xem
vết, tìm theo mã tin hay mã sự vụ, và thấy từng bước theo đúng thứ tự, bước nào chậm, bước nào gọi mô hình, mô hình nào,
mấy token, tốn bao nhiêu, kết quả lấy từ đâu (`live`, `cached`, `rules`). Khi mô hình hỏng và hệ thống rơi về bộ quy tắc,
vết cho thấy chỗ hỏng mà không lộ nội dung.

**Vì sao ưu tiên này**: đây là phạm vi chính của F25 ở `docs/FEATURES.md` và là bước 9 của luồng demo Chung kết. Không
có vết thì số chi phí trên 1.000 yêu cầu vẫn chỉ là ước tính (báo cáo mô tả dự án mục 9.1).

**Kiểm thử độc lập**: chạy một tin qua trung tâm điều phối với bộ nhận vết trong bộ nhớ thay cho dịch vụ truy vết, rồi
kiểm cây đoạn, thuộc tính, số token và chi phí; không cần dịch vụ truy vết thật.

**Kịch bản chấp nhận**:

1. **AC-F25-01** — **Given** một tin đi hết pipeline, **When** mở công cụ xem vết, **Then** thấy một vết có span cho mỗi
   nút và mỗi lần gọi mô hình, kèm token và chi phí. (Tiêu chí 1 ở `docs/FEATURES.md` mục 3, chỉ thay tên dịch vụ truy
   vết bằng "công cụ xem vết".)
2. **AC-F25-04** — **Given** chế độ OFFLINE với mô hình chạy cục bộ và tin tổng hợp không dấu, viết tắt, dùng tên đơn vị
   hành chính cũ "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc, sdt 0900000123",
   **When** tin đi hết luồng tiếp nhận và mở vết của tin đó, **Then** vết có đúng một gốc mang mã tin, mã sự vụ, chế độ
   `OFFLINE`, và bốn đoạn con theo đúng thứ tự Trích xuất → Gộp → Xếp mức → Phản hồi; đoạn Trích xuất có một đoạn con cho
   lần gọi mô hình ghi nhà cung cấp, phiên bản mô hình, số token vào, số token ra, thời lượng, chi phí 0 kèm nhãn "mô hình
   cục bộ" và nhãn nguồn `live`; không thuộc tính nào chứa "0900000123".
3. **AC-F25-05** — **Given** tin ở AC-F25-04 được gửi lần thứ hai (kết quả lấy từ bộ đệm) và một tin khác được xử lý khi
   không có mô hình nào, **When** mở hai vết, **Then** vết thứ nhất có đoạn "Tra bộ đệm" nhãn `cached`, không có đoạn gọi
   mô hình, token và chi phí của tin bằng 0; vết thứ hai không có đoạn gọi mô hình và đoạn Trích xuất mang nhãn `rules`.
4. **AC-F25-06** — **Given** chế độ ONLINE, dữ liệu tổng hợp, mô hình nhỏ trả độ chắc dưới ngưỡng nên hệ thống gọi thêm
   mô hình lớn, **When** mở vết, **Then** đoạn Trích xuất có hai đoạn gọi mô hình theo thứ tự nhỏ rồi lớn, mỗi đoạn có số
   token và chi phí riêng theo bảng giá kèm ngày của bảng giá, đoạn thứ hai có cờ "lên mô hình lớn", và tổng chi phí ở gốc
   bằng tổng hai đoạn.
5. **AC-F25-07** — **Given** một lần gọi mô hình mà phản hồi không có số token, hoặc mô hình không có trong bảng giá,
   **When** ghi vết, **Then** số token hay chi phí của đoạn đó ghi "chưa đo", gốc ghi tổng chi phí là "chưa đủ" kèm số lần
   gọi chưa đo, và không có con số nào được ước lượng từ độ dài văn bản (AG8).
6. **AC-F25-08** — **Given** lần gọi mô hình hết thời gian chờ và hệ thống rơi về bộ quy tắc, **When** mở vết, **Then**
   đoạn gọi mô hình có trạng thái lỗi và chỉ ghi loại lỗi (ví dụ "hết thời gian chờ"), không ghi thông điệp lỗi gốc; đoạn
   Trích xuất mang nhãn `rules`; mức ưu tiên và số bản ghi nhật ký quyết định giống hệt khi không bật truy vết.
7. **AC-F25-09** — **Given** một sự vụ hệ thống không tự xếp mức (mức "chờ người duyệt", ví dụ tin chia sẻ lại có dấu
   hiệu nguy hiểm tính mạng) đi qua luồng duyệt (có điểm dừng chờ cán bộ trực, cán bộ xếp P1) rồi qua luồng điều động (có
   điểm dừng chờ người chỉ huy), **When** mở vết theo mã sự vụ, **Then** thấy đoạn cho từng nút của hai luồng; thời gian chờ
   người được ghi thành thuộc tính của nút chờ; nút chạy lại sau khi tiếp tục được ghi là "chạy lại sau điểm dừng", không
   thành bước mới; vết chỉ ghi vai của người quyết (`truc_xa`, `chi_huy`), không ghi mã người dùng hay lý do họ nhập.

---

### User Story 2 — Vết không mang dữ liệu cá nhân và không rời khỏi máy được phép [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: quản trị viên (`quan_tri`) đặt cấu hình truy vết; Vai A (pháp lý) duyệt đích gửi vết

Quản trị viên bật truy vết mà không phải lo vết thành một kho dữ liệu cá nhân thứ hai: vết không có số điện thoại ở bất
kỳ dạng nào, không có khóa liên hệ (băm số điện thoại không muối, đoán ngược được), không có nội dung tin, cụm địa chỉ hay
đầu ra mô hình. Nếu ai đó cấu hình đích gửi vết là một dịch vụ ngoài máy cục bộ chưa được cho phép, hệ thống không gửi gì.

**Vì sao ưu tiên này**: AG6 và hiến pháp nguyên tắc VIII là luật cứng; một kho vết chứa số điện thoại là vi phạm dù tin
gốc đã được tách đúng. Bộ che ở cổng tiếp nhận còn bỏ sót số máy bàn và họ tên (lỗi đã biết của F06, F18), nên vết phải
tự an toàn mà không dựa vào bộ che đó.

**Kiểm thử độc lập**: gửi bộ tin tổng hợp có số điện thoại ở nhiều dạng qua trung tâm điều phối với bộ nhận vết trong bộ
nhớ, rồi quét mọi thuộc tính của mọi đoạn; khởi động với đích gửi vết không hợp lệ và kiểm không có kết nối nào.

**Kịch bản chấp nhận**:

1. **AC-F25-02** — **Given** tin chứa số điện thoại, **When** ghi vết, **Then** vết không chứa số đó. (Tiêu chí 2 ở `docs/FEATURES.md` mục 3, giữ nguyên văn.)
2. **AC-F25-10** — **Given** tin tổng hợp chứa số di động viết "0900 000 123", số "+84 900 000 125", email
   "nguoibao@example.com" và một số máy bàn mười một chữ số bắt đầu bằng 02 (bộ che ở cổng tiếp nhận hiện chưa nhận ra số
   máy bàn), **When** tin đi hết luồng tiếp nhận và ghi vết, **Then** không thuộc tính nào của đoạn nào chứa dãy chữ số
   của bất kỳ số nào trong đó (bỏ dấu cách, dấu chấm), không chứa email, và không chứa khóa liên hệ của người gửi.
3. **AC-F25-11** — **Given** cấu hình mặc định, **When** ghi vết cho mọi tin của kịch bản S1, **Then** mọi thuộc tính của
   mọi đoạn đều nằm trong danh sách thuộc tính cho phép; vết không chứa nội dung tin, cụm địa chỉ, tọa độ, đầu ra mô hình,
   lý do do người nhập hay mã người dùng; vị trí chỉ xuất hiện dưới dạng nhãn cấp phân giải (có tọa độ, số nhà, thôn tổ, xã, không rõ), không có giá trị tọa độ.
4. **AC-F25-12** — **Given** đích gửi vết được đặt là một máy không phải máy cục bộ và không có trong danh sách cho phép
   (ví dụ dịch vụ truy vết thuê bao đặt ở nước ngoài), **When** khởi động hệ thống, **Then** không vết nào được gửi đi,
   không kết nối nào tới máy đó được mở, hệ thống ghi một cảnh báo nêu lý do và vẫn xử lý tin bình thường.

---

### User Story 3 — Truy vết tắt, hỏng hay chậm không làm hỏng xử lý tin [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo; quản trị viên (`quan_tri`)

Trong lũ hay trên sân khấu, dịch vụ truy vết có thể chưa bật, bị tắt để tiết kiệm bộ nhớ máy demo, khởi động lại giữa
chừng hoặc treo. Người điều khiển cần chắc rằng mọi tin vẫn được xử lý như cũ, kết quả không đổi, và chỉ có một cảnh báo
dễ thấy, không phải một dòng lỗi cho mỗi tin. Quản trị viên xem được truy vết đang ở trạng thái nào.

**Vì sao ưu tiên này**: hiến pháp nguyên tắc VII cấm bỏ tin và cấm tắt bất biến an toàn khi xuống cấp; truy vết là
tính năng phụ trợ, nên không được thành điểm hỏng mới của luồng cứu nạn.

**Kiểm thử độc lập**: phát lại S1 hai lần (bật và tắt truy vết) với đích gửi vết trỏ tới một cổng không có dịch vụ hoặc
một dịch vụ giả treo, rồi so kết quả và đếm cảnh báo.

**Kịch bản chấp nhận**:

1. **AC-F25-03** — **Given** dịch vụ truy vết không chạy, **When** pipeline chạy, **Then** pipeline không lỗi và chỉ ghi
   một cảnh báo. (Tiêu chí 3 ở `docs/FEATURES.md` mục 3, chỉ thay tên dịch vụ truy vết.)
2. **AC-F25-13** — **Given** kịch bản S1 (77 tin) được phát lại hai lần trên cùng đồng hồ kịch bản, một lần bật truy vết
   và một lần tắt, **When** so hai kết quả, **Then** mức ưu tiên và trạng thái của mọi sự vụ trùng nhau, dãy hành động
   trong nhật ký quyết định trùng nhau và số bản ghi nhật ký bằng nhau (truy vết không ghi vào nhật ký quyết định).
3. **AC-F25-14** — **Given** chế độ OFFLINE và truy vết tắt, **When** xử lý tin, **Then** truy vết không mở kết nối mạng
   nào; **Given** chế độ OFFLINE, truy vết bật và đích là dịch vụ truy vết trên chính máy đó, **When** xử lý tin, **Then**
   vết vẫn được ghi và xem được.
4. **AC-F25-15** — **Given** dịch vụ truy vết nhận kết nối nhưng không trả lời, **When** phát lại S1, **Then** thời gian
   xử lý trung vị mỗi tin tăng không quá 5% so với khi tắt truy vết `[Mục tiêu]`, vết bị bỏ được đếm, và tắt hệ thống
   xong trong vòng 5 giây `[Mục tiêu]` thay vì chờ gửi hết vết.
5. **AC-F25-16** — **Given** quản trị viên mở điểm kiểm tra sức khỏe, **When** truy vết đang tắt, đang gửi được, hoặc
   đang mất kết nối, **Then** thấy đúng trạng thái đó, thời điểm lỗi đầu tiên nếu mất kết nối, số đoạn vết đã bỏ, và loại
   đích ("máy cục bộ" hay "trong danh sách cho phép"), không thấy khóa truy cập của dịch vụ truy vết.

---

### User Story 4 — Tổng hợp token và chi phí theo lượt chạy cho bộ đánh giá [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (Vai C) chạy bộ đánh giá F24; Vai A khi trình bày chi phí ở Chung kết

Sau một lượt phát lại, người đánh giá cần con số token và chi phí **đo thật** theo từng mô hình để F24 tính chi phí trên
1.000 yêu cầu (kịch bản chi phí của F24), kể cả khi dịch vụ truy vết không chạy.

**Vì sao ưu tiên này**: báo cáo mô tả dự án mục 10.2 tuần 3 yêu cầu "log usage thật" và bảng chi phí đo thật; nhưng
F24 tự ghép được số này từ vết nếu cần, nên đứng sau ba story trên.

**Kiểm thử độc lập**: phát lại một kịch bản nhỏ với mô hình giả trả số token cố định, đọc kết quả lượt chạy dạng máy
đọc, kiểm từng con số.

**Kịch bản chấp nhận**:

1. **AC-F25-17** — **Given** một lượt phát lại có mô hình (cục bộ, hoặc đám mây với dữ liệu tổng hợp ở chế độ ONLINE) và
   dịch vụ truy vết đang tắt, **When** lấy kết quả lượt chạy dạng máy đọc, **Then** có bảng theo từng nhà cung cấp và mô
   hình: số lần gọi, số lần gọi chưa đo token, tổng token vào, tổng token ra, chi phí theo bảng giá kèm ngày của bảng giá
   (mô hình cục bộ ghi 0 kèm "mô hình cục bộ"), số tin lấy từ bộ đệm và số tin chỉ dùng quy tắc.

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên đơn vị hành chính cũ**: vết không chứa văn bản tin nên không phụ thuộc cách viết; tên
  bước và nhãn trong vết là tiếng Việt có dấu cố định (AC-F25-04).
- **Phát lại ở tốc độ 600x**: thời lượng đoạn đo bằng đồng hồ thật của máy; giờ kịch bản (đồng hồ hệ thống khi phát lại)
  ghi thành thuộc tính riêng, để vết không trông như mỗi bước mất hàng phút.
- **Hai tin xử lý đồng thời** (trình phát lại và form người dân cùng lúc): mỗi tin có vết riêng, đoạn không lẫn sang vết
  khác.
- **Tin gộp vào sự vụ đã có**: gốc vết ghi mã sự vụ đích và cờ "gộp vào sự vụ cũ"; không ghi điểm tương đồng văn bản kèm
  đoạn văn bản.
- **Chờ khóa kho**: mã hiện tại giữ khóa kho trong suốt lần gọi mô hình (lỗi đã biết của F03, F07). Vết ghi thời gian chờ
  khóa của mỗi tin để thấy lỗi này; F25 không sửa lỗi đó.
- **Thư viện gọi mô hình tự thử lại bên trong**: chỉ thấy được phản hồi cuối; vết ghi một lần gọi với số token của phản
  hồi cuối và ghi rõ "số lần thử lại bên trong: không đo được".
- **Dịch vụ truy vết khởi động lại giữa lượt**: đoạn bị bỏ trong lúc mất kết nối được đếm; chỉ một cảnh báo lúc lỗi đầu
  và một dòng thông tin khi gửi lại được; không thử lại dồn dập.
- **Bộ đệm vết đầy**: bỏ đoạn mới, tăng bộ đếm đoạn bị bỏ; không chặn luồng xử lý tin.
- **Tiến trình dừng đột ngột giữa vết**: các đoạn chưa gửi bị mất; nhật ký quyết định vẫn đủ (vết không phải nguồn
  chứng minh).
- **Ngoại lệ có thông điệp chứa nội dung** (ví dụ lỗi kiểm schema trích một phần đầu ra mô hình): vết chỉ ghi tên loại
  lỗi, không ghi thông điệp.
- **Nhà cung cấp mô hình mới** (nhà cung cấp tương thích chuẩn phổ biến mà F07 thêm ở GĐ1): phải báo số token qua cùng
  một chỗ; nhà cung cấp nào chưa báo thì token và chi phí là "chưa đo" (AC-F25-07).
- **Đổi bảng giá giữa hai lượt chạy**: mỗi đoạn và mỗi bảng tổng hợp ghi ngày của bảng giá đã dùng; không tính lại vết cũ.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI tạo đúng một vết cho mỗi tin vào luồng tiếp nhận, với một đoạn gốc mang mã tin, mã sự vụ,
  kênh, chế độ vận hành, và một đoạn con cho mỗi nút của luồng theo đúng thứ tự chạy (AC-F25-01, AC-F25-04).
- **FR-002**: Hệ thống PHẢI tạo một đoạn cho mỗi lần gọi mô hình, ghi nhà cung cấp, phiên bản mô hình, cờ "lên mô hình
  lớn", số token vào, số token ra, thời lượng, chi phí và nhãn nguồn (AC-F25-01, AC-F25-04, AC-F25-06).
- **FR-003**: Kết quả lấy từ bộ đệm PHẢI có đoạn "Tra bộ đệm" nhãn `cached` và không có đoạn gọi mô hình; kết quả chỉ
  dùng quy tắc PHẢI mang nhãn `rules` (AC-F25-05).
- **FR-004**: Chi phí PHẢI bằng số token đo được trong phản hồi nhân bảng giá có ngày; mô hình cục bộ ghi 0 kèm nhãn "mô
  hình cục bộ"; thiếu số token hoặc thiếu giá thì ghi "chưa đo" và KHÔNG ĐƯỢC ước lượng (AC-F25-06, AC-F25-07).
- **FR-005**: Lần gọi mô hình lỗi PHẢI có đoạn trạng thái lỗi chỉ ghi loại lỗi; vết KHÔNG ĐƯỢC ghi thông điệp lỗi gốc
  hay vết ngăn xếp có giá trị biến (AC-F25-08).
- **FR-006**: Hệ thống PHẢI tạo đoạn cho từng nút của luồng duyệt và luồng điều động, ghi thời gian chờ người ở nút có
  điểm dừng, đánh dấu lần chạy lại sau điểm dừng, chỉ ghi vai của người quyết (AC-F25-09).
- **FR-007**: Mọi thuộc tính ghi vào vết PHẢI thuộc danh sách thuộc tính cho phép cố định; giá trị chuỗi PHẢI qua bộ lọc
  xóa mọi dãy có dáng số điện thoại (di động, máy bàn, có hoặc không có mã quốc gia) và email trước khi ghi (AC-F25-02,
  AC-F25-10, AC-F25-11).
- **FR-008**: Vết KHÔNG ĐƯỢC chứa nội dung tin, cụm địa chỉ, tọa độ, đầu ra mô hình, khóa liên hệ, mã người dùng hay lý do
  do người nhập (AC-F25-10, AC-F25-11).
- **FR-009**: Hệ thống PHẢI chỉ gửi vết tới máy cục bộ hoặc máy có trong danh sách cho phép; đích khác thì không gửi gì,
  không mở kết nối, ghi một cảnh báo (AC-F25-12).
- **FR-010**: Truy vết PHẢI tắt được bằng cấu hình và mặc định tắt; khi tắt, truy vết KHÔNG ĐƯỢC mở kết nối mạng nào
  (AC-F25-14).
- **FR-011**: Gửi vết PHẢI chạy nền, có giới hạn bộ đệm và thời gian chờ; lỗi gửi KHÔNG ĐƯỢC làm lỗi, chậm đáng kể hay đổi
  kết quả xử lý tin; cả lượt chạy chỉ có một cảnh báo khi lỗi đầu và một dòng thông tin khi gửi lại được (AC-F25-03,
  AC-F25-15).
- **FR-012**: Truy vết KHÔNG ĐƯỢC đổi mức ưu tiên, trạng thái, phân công, hay số và loại bản ghi nhật ký quyết định
  (AC-F25-08, AC-F25-13).
- **FR-013**: Điểm kiểm tra sức khỏe PHẢI cho thấy trạng thái truy vết (tắt, đang gửi, mất kết nối, đích bị từ chối, thiếu thành phần ghi vết), thời điểm lỗi đầu,
  số đoạn bị bỏ, loại đích; KHÔNG ĐƯỢC lộ khóa truy cập (AC-F25-16).
- **FR-014**: Kết quả lượt phát lại dạng máy đọc PHẢI có bảng token và chi phí theo nhà cung cấp và mô hình, đo trong tiến
  trình nên có cả khi dịch vụ truy vết tắt (AC-F25-17).
- **FR-015**: Đoạn gốc PHẢI ghi thời gian chờ khóa kho của tin, thời lượng đo bằng đồng hồ thật và giờ kịch bản thành
  thuộc tính riêng (Trường hợp biên).

### Thực thể chính (Key Entities)

- **Vết**: một cây đoạn cho một tin (luồng tiếp nhận) hoặc một lượt chạy của luồng duyệt hay điều động; khóa tra cứu là
  mã tin hoặc mã sự vụ.
- **Đoạn**: một bước hoặc một lần gọi mô hình; có tên tiếng Việt có dấu, mã bước, thời điểm, thời lượng, trạng thái và
  các thuộc tính cho phép.
- **Danh sách thuộc tính cho phép**: tập khóa cố định được ghi vào vết; thêm khóa mới phải qua duyệt mã (plan, data-model).
- **Bảng giá**: giá theo nhà cung cấp và mô hình, có ngày hiệu lực và nguồn; nằm trong repo, đổi qua duyệt mã.
- **Bảng dùng mô hình của lượt chạy**: tổng hợp số lần gọi, token và chi phí theo mô hình cho một lượt phát lại.

## Hợp đồng dữ liệu vào/ra

F25 không thêm hợp đồng nghiệp vụ (`docs/FEATURES.md` mục 3: "Không (metadata)"). Nó chỉ đọc một số trường của các hợp
đồng đã có và sinh hai loại bản ghi siêu dữ liệu vận hành, không phải bàn giao giữa các bước.

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào (chỉ đọc) | `RawMessage` | `msg_id`, `channel`, `received_at`; KHÔNG đọc `text`, `contact_ref` | Đã có ở F01 và F05; F25 không thêm |
| Vào (chỉ đọc) | `ExtractedRequest` | `source`, `model_version`, `extraction_confidence`, số phần tử của `missing_fields`, `location.resolution` | Đã có ở F07; F25 không thêm |
| Vào (chỉ đọc) | `Incident` | `incident_id`, `state`, số tin gộp | Đã có ở F01 |
| Vào (chỉ đọc) | `TriageDecision` | `category`, `abstained`, `ruleset_version` | Đã có ở F11 |
| Vào (chỉ đọc) | `DecisionLogEntry` | không đọc; chỉ dùng trong kiểm thử để so số bản ghi khi bật và tắt truy vết | — |
| Ra | Đoạn vết (mới, siêu dữ liệu) | xem data-model.md của plan | Khóa thuộc danh sách cho phép; giá trị chuỗi qua bộ lọc số điện thoại và email; token là số nguyên không âm hoặc "chưa đo" |
| Ra | Bảng dùng mô hình của lượt chạy (mới, siêu dữ liệu) | xem `contracts/` của plan | Tổng token bằng tổng các lần gọi đã đo; có ngày bảng giá |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Vết chỉ đọc trạng thái sau mỗi nút để ghi thành thuộc tính; mọi chuyển trạng thái
vẫn đi qua hàm chuyển trạng thái trung tâm của F01, và AC-F25-13 chứng minh bật hay tắt truy vết không đổi dãy chuyển.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG6 | Vết không mang số điện thoại ở mọi dạng, email, khóa liên hệ, nội dung tin, địa chỉ, đầu ra mô hình; vết chỉ đi tới máy cục bộ hoặc máy trong danh sách cho phép, không tới dịch vụ ở nước ngoài | AC-F25-02, AC-F25-10, AC-F25-11, AC-F25-12 |
| AG7 | Truy vết mặc định tắt, tắt được khi OFFLINE và không mở kết nối nào; bật khi OFFLINE thì chỉ gửi tới chính máy đó; nhãn nguồn `live`, `cached`, `rules` có trên đoạn | AC-F25-04, AC-F25-05, AC-F25-14 |
| AG2 | Truy vết chỉ quan sát: không đổi mức ưu tiên hay phân công | AC-F25-08, AC-F25-13 |
| AG5 | Đoạn bọc quanh nút của đồ thị đã có, không gọi thẳng một bước hay đi vòng máy trạng thái | AC-F25-01, AC-F25-13 |
| AG8 | Token và chi phí chỉ lấy từ số đo; thiếu thì "chưa đo"; ngưỡng chi phí truy vết có [Mục tiêu] | AC-F25-07, AC-F25-15, AC-F25-17 |
| I7 | Truy vết không ghi bản ghi nhật ký quyết định nào; số bản ghi bằng nhau khi bật và tắt | AC-F25-13 |

## Vai trò của LLM

Tính năng không dùng LLM. F25 chỉ quan sát các lần gọi mô hình của bước trích xuất (F07): ghi nhà cung cấp, phiên bản,
số token, thời lượng và chi phí, không đọc và không sửa đầu vào hay đầu ra của mô hình, không đổi thứ tự hay số lần gọi.

## Hành động có hậu quả và người phê duyệt

Tính năng không sinh hành động có hậu quả. Truy vết không gửi gì cho người dân hay đội, không đổi trạng thái sự vụ, không
xuất báo cáo. Việc gần nhất với một hành động có hậu quả là **chọn đích gửi vết**: đây là cấu hình do quản trị viên
(`quan_tri`) đặt trước khi chạy, không phải hành động lúc chạy; mặc định chỉ máy cục bộ; thêm một máy khác vào danh sách
cho phép cần Vai A duyệt về pháp lý (Clarifications, câu 1). Hệ thống kiểm đích lúc khởi động (FR-009) và ghi một dòng nhật
ký vận hành; không ghi vào nhật ký quyết định vì đây không phải quyết định nghiệp vụ.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Truy vết bật hoặc tắt theo cấu hình; nếu bật, gửi vết tới dịch vụ truy vết tự cài đặt ở máy cục bộ hoặc máy trong danh sách cho phép; ghi token và chi phí cho cả mô hình đám mây (chỉ dữ liệu đã che, sau cổng chính sách của F07, F18) và mô hình cục bộ | Nhãn nguồn `live`, `cached`, `rules` trên đoạn; thuộc tính chế độ `ONLINE` ở gốc |
| DEGRADED | Như ONLINE; mạng chập chờn làm gửi vết lỗi thì bỏ đoạn và đếm, chỉ một cảnh báo; xử lý tin không chậm thêm đáng kể (AC-F25-15) | Như trên; chế độ `DEGRADED`; điểm sức khỏe báo "mất kết nối" nếu có |
| OFFLINE | Mặc định tắt và không mở kết nối nào; được bật nếu đích là dịch vụ truy vết trên chính máy đó (dùng cho bước 9 của demo Chung kết sau khi rút mạng); không có lần gọi mô hình đám mây nào để ghi | Chế độ `OFFLINE`; mô hình cục bộ ghi chi phí 0 kèm "mô hình cục bộ" |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Nội dung tin, cụm địa chỉ chép từ tin, tọa độ | Có | kho tin gốc và kho sự vụ (F05, F07, F08) | bàn trực, đội được giao | Không vào vết (FR-008) |
| Số điện thoại, email | Có | kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | bàn trực, đội được giao | Không vào vết (FR-007, FR-008) |
| Khóa liên hệ (`contact_ref`, băm số điện thoại không muối) | Có, vì đoán ngược được | kho tin gốc, kho sự vụ | các bước xử lý | Không vào vết (AC-F25-10) |
| Mã người dùng và lý do do cán bộ nhập | Có (của cán bộ) | nhật ký quyết định (F02) | người chỉ huy, giám khảo, quản trị viên | Không vào vết; vết chỉ ghi vai (AC-F25-09) |
| Mã tin, mã sự vụ, tên bước, thời lượng, chế độ, nhãn nguồn, nhà cung cấp và phiên bản mô hình, token, chi phí, loại lỗi, cấp phân giải vị trí, mức ưu tiên | Không | dịch vụ truy vết tự cài đặt (mặc định trên máy cục bộ); bảng dùng mô hình của lượt chạy | nhóm phát triển, quản trị viên, giám khảo khi demo | Chỉ tới đích trong danh sách cho phép (FR-009) |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 100% trong 77 tin của S1 khi phát lại có đúng một vết với đủ bốn đoạn bước của luồng tiếp nhận [Mục tiêu].
- **SC-002**: 0 dãy có dáng số điện thoại hay email trong toàn bộ vết của S1 và của bộ tin kiểm dữ liệu cá nhân [Mục tiêu].
- **SC-003**: Khi dịch vụ truy vết tắt hoặc treo: 0 tin bị lỗi hay mất, đúng 1 cảnh báo cho cả lượt chạy [Mục tiêu].
- **SC-004**: Bật truy vết làm thời gian xử lý trung vị mỗi tin của S1 tăng không quá 5% [Mục tiêu].
- **SC-005**: 100% lần gọi mô hình có token đo được hoặc ghi rõ "chưa đo"; 0 con số token hay chi phí do ước lượng [Mục tiêu].
- **SC-006**: Ở buổi diễn tập demo Chung kết, người điều khiển mở được vết của tin giám khảo vừa gửi trong không quá 30 giây
  kể từ khi tin hiện trên bàn trực [Mục tiêu].

## Phụ thuộc

- F03 — Supervisor có checkpoint và điểm dừng (PR nháp #7): F25 bọc đoạn vết quanh các nút của ba
  luồng tiếp nhận, duyệt, điều động; mọi thay đổi cấu trúc đồ thị ở F03 phải giữ tên nút ổn định. F25 chỉ tham chiếu,
  không đặc tả lại F03.
- F07 — Trích xuất có kiểu, có bộ đệm: F25 cần mỗi nhà cung cấp mô hình báo số token vào và ra; nhà cung cấp mới F07 thêm
  ở GĐ1 phải báo qua cùng một chỗ.
- F02 — Nhật ký quyết định: vẫn là nguồn chứng minh; F25 không ghi vào đó (AC-F25-13).
- F04 — Trình phát lại: lượt phát lại là đơn vị của bảng dùng mô hình (AC-F25-17).
- F06, F18 — Chuẩn hóa và cổng chính sách: bộ che số máy bàn và họ tên còn thiếu (lỗi đã biết); F25 không dựa vào bộ che
  đó mà tự lọc ở vết (AC-F25-10).
- F19 — Chế độ vận hành (PR nháp #10): F25 đọc chế độ hiện hành, không đặc tả việc chuyển chế độ.
- F24 — Bộ khung đánh giá: dùng bảng dùng mô hình của lượt chạy cho kịch bản chi phí trên 1.000 yêu cầu (quyết định R12
  ở `specs/024-eval-harness/research.md`).
- F27 — Đóng gói, triển khai và CI: đóng gói dịch vụ truy vết thành hồ sơ chạy cục bộ (kịch bản và việc "hồ sơ quan sát" của F27); F25 chỉ
  chọn dịch vụ và quy định nội dung vết.
- F28 — Gói minh bạch: ghi việc xử lý siêu dữ liệu vết vào bản nháp đánh giá tác động dữ liệu cá nhân.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Cảnh báo trôi dạt chất lượng mô hình (GĐ2+ ở `docs/FEATURES.md` mục 2).
- Ghi nội dung tin, đầu vào hay đầu ra mô hình vào vết, kể cả với dữ liệu tổng hợp (Clarifications, câu 2).
- Xem vết ngay trên bàn trực xã; truy vết phía giao diện web (F12).
- Đóng gói và chạy dịch vụ truy vết trong gói demo (F27, kịch bản hồ sơ quan sát).
- Bảng chỉ số nghiệp vụ như thời gian tới khi có người nhận trách nhiệm, độ phủ, recall P1 (F24, F12).
- Đổi chi phí sang đồng và bảng chi phí theo tháng (F24, F28).
- Sửa lỗi giữ khóa kho khi gọi mô hình (F03, F07) và lỗi che thiếu số máy bàn, họ tên (F06, F18): F25 chỉ làm lộ ra.
- Ba lỗi an toàn phải sửa trước 16:00 11/12 (tự hạ P1 ở F11; P1 kẹt sau `ESCALATED` ở F01, F13; hai P2 chiếm chỗ một P1 ở
  F14) không thuộc F25.

## Giả định (Assumptions)

- Dịch vụ truy vết là phần mềm tự cài đặt có giấy phép ngoài nhóm cấm của hiến pháp nguyên tắc IX, nhận vết theo một
  chuẩn mở; lựa chọn cụ thể, phiên bản và các thành phần phụ trợ ghi ở plan.md và research.md.
- Theo tài liệu tự cài đặt hiện hành (tra ngày 10/12/2026), dịch vụ truy vết cần khoảng 4 nhân và 16 GiB bộ nhớ; máy demo
  còn chạy mô hình cục bộ, nên có thể không chạy được cả hai cùng lúc. Vì vết được ghi theo một chuẩn mở, máy demo có thể
  dùng một công cụ xem vết nhẹ hơn nhận cùng chuẩn (không có bảng chi phí riêng, nhưng vẫn thấy token và chi phí trong
  thuộc tính đoạn); nếu cả hai đều không chạy được thì bước 9 của demo Chung kết dùng video dự phòng có ghi rõ là ghi hình
  trước (AG8). Câu hỏi này đã gửi trưởng nhóm.
- Bảng giá lấy từ trang giá chính thức của nhà cung cấp tại ngày ghi trong bảng; đội cập nhật bảng giá trước Chung kết
  (báo cáo mô tả dự án mục 10.2 tuần 3: giá đổi từ 1/1/2027).
- Thời hạn giữ vết trong dịch vụ truy vết là 30 ngày [Mục tiêu]; vì vết không có dữ liệu cá nhân nên thời hạn này chỉ để
  tiết kiệm đĩa.
- Lời gọi dịch vụ địa chỉ bên ngoài ở chế độ ONLINE đang làm ở nhánh tích hợp địa chỉ trực tuyến (ghi ở mục Hiện trạng);
  khi nhánh đó gộp, thêm đoạn vết cho lời gọi đó theo cùng danh sách thuộc tính cho phép (không ghi chuỗi địa chỉ).
- Chủ spec là Tiến (issue #2); bản này là nháp để Tiến dùng hoặc sửa, chưa qua duyệt.

## Hiện trạng (đối chiếu mã ngày 19/12/2026, commit d93ddf6)

<!--
  Đối chiếu 19/12/2026: chạy các tệp kiểm thử tests/test_obs_*.py và test_eval_metrics.py (xanh), rồi kiểm từng ca bằng
  cách cố ý làm hỏng đúng một chỗ trong mã và xem ca đỏ (danh sách ở tasks.md). Mã F25 của hieuhcod0904 (#100–#102)
  vào feat/khung-du-an qua #173; tổng chi phí ở gốc vết và F24 đọc llm_usage làm thêm trên nhánh docs/tick-f25-f05.
  Bản 10/12 (commit f79e2cc) chưa có mã truy vết nào.
-->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F25-01 | Một phần | `backend/tests/test_obs_intake.py::test_intake_trace_has_root_and_four_nodes`; `backend/tests/test_obs_extraction.py::test_local_model_call_has_tokens_and_zero_cost`; `backend/tests/test_obs_cost.py::test_root_total_is_sum_of_model_spans`; vết xuất qua OTLP tới bộ nhận cục bộ: `backend/tests/test_obs_export.py::test_local_collector_receives_traces_offline` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | Mở vết trên công cụ xem thật ở máy demo (T003, T028) |
| AC-F25-02 | Đạt | `backend/tests/test_obs_privacy.py::test_trace_has_no_phone_number` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-03 | Đạt | `backend/tests/test_obs_export.py::test_trace_service_down_pipeline_ok_one_warning`; `backend/tests/test_obs_export.py::test_guarded_exporter_recovers_with_one_info_line` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-04 | Đạt | `backend/tests/test_obs_intake.py::test_intake_trace_has_root_and_four_nodes` (một gốc, mã tin, mã sự vụ, OFFLINE, bốn đoạn theo thứ tự, không có 0900000123); `backend/tests/test_obs_extraction.py::test_local_model_call_has_tokens_and_zero_cost` (nhà cung cấp, mô hình, token, chi phí 0, `mo_hinh_cuc_bo`, `live`) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-05 | Đạt | `backend/tests/test_obs_extraction.py::test_cache_hit_has_lookup_span_and_no_model_call`; `backend/tests/test_obs_extraction.py::test_rules_only_has_no_model_spans`; `backend/tests/test_obs_cost.py::test_root_without_model_call_costs_zero` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-06 | Đạt | `backend/tests/test_obs_cost.py::test_escalation_two_model_spans_cost_sum`; `backend/tests/test_obs_cost.py::test_root_total_is_sum_of_model_spans` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-07 | Đạt | `backend/tests/test_obs_cost.py::test_missing_usage_or_price_is_chua_do`; `backend/tests/test_obs_cost.py::test_root_total_is_chua_du_with_count_of_unmeasured_calls` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-08 | Đạt | `backend/tests/test_obs_extraction.py::test_model_error_span_has_only_error_type`; `backend/tests/test_obs_extraction.py::test_model_error_outcome_is_the_same_with_tracing_off` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-09 | Đạt | `backend/tests/test_obs_flows.py::test_review_flow_pause_then_rerun`; `backend/tests/test_obs_flows.py::test_dispatch_flow_pause_then_rerun`; `backend/tests/test_obs_flows.py::test_pause_marks_are_per_desk_and_cleared_on_demo_reset` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-10 | Đạt | `backend/tests/test_obs_privacy.py::test_trace_scrubs_all_phone_forms_email_contact_ref`; `backend/tests/test_obs_privacy.py::test_scrub_masks_each_form` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-11 | Đạt | `backend/tests/test_obs_privacy.py::test_s1_trace_attributes_allowlisted` (S1 đủ 77 tin, bộ đếm thuộc tính bị bỏ bằng 0) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | Đo lại SC-002 với mô hình cục bộ thật (T016) |
| AC-F25-12 | Đạt | `backend/tests/test_obs_export.py::test_disallowed_endpoint_no_connection_one_warning`; `backend/tests/test_obs_export.py::test_offline_refuses_allowed_remote_host` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-13 | Đạt | `backend/tests/test_obs_replay.py::test_s1_same_outcome_with_and_without_tracing`; `backend/tests/test_obs_replay.py::test_replay_comparison_rejects_one_extra_trace_ledger_entry` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-14 | Đạt | `backend/tests/test_obs_export.py::test_offline_tracing_off_opens_no_socket`; `backend/tests/test_obs_export.py::test_local_collector_receives_traces_offline` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-15 | Một phần | `backend/tests/test_obs_export.py::test_hung_service_does_not_slow_intake_and_shutdown_is_bounded` (ngưỡng nới cho CI, tắt máy có hạn, vết bỏ được đếm); quickstart.md mục 6 dòng SC-004: dịch vụ treo 16,31 ms so với tắt 15,14 ms mỗi tin, tức tăng 7,7% (đối chiếu 19/12/2026, Claude, Minh chưa rà) | Trung vị tăng 7,7%, vượt [Mục tiêu] 5%; đo lại trên máy demo với Langfuse thật (T003, T027) |
| AC-F25-16 | Đạt | `backend/tests/test_obs_export.py::test_health_reports_tracing_state` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F25-17 | Đạt | `backend/tests/test_obs_usage.py::test_replay_json_has_llm_usage_table`; `backend/tests/test_obs_usage.py::test_replay_without_model_counts_rules_only`; F24 đọc bảng: `backend/tests/test_eval_metrics.py::test_cost_reads_the_llm_usage_table_of_the_run` (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |

Ghi chú đối chiếu:

- Đồ thị có ba luồng với tên nút ổn định: tiếp nhận `extract`, `fuse`, `triage`, `notify`; duyệt `ask`, `apply`; điều
  động `propose`, `await_approval`, `apply` (`backend/src/cuunan/graph/pipelines.py:43-129`). Đây là chỗ F25 bọc đoạn vết.
- `ingest` giữ khóa kho trong suốt lần chạy đồ thị tiếp nhận, kể cả lần gọi mô hình
  (`backend/src/cuunan/service/center.py:214-250`); lỗi đã biết của F03, F07.
- Mã chưa đọc số token của phản hồi mô hình (`backend/src/cuunan/extraction/llm.py:81-95` cho mô hình cục bộ,
  `backend/src/cuunan/extraction/llm.py:115-131` cho mô hình đám mây); kết quả lượt phát lại dạng máy đọc chỉ có nhà cung
  cấp và số mục bộ đệm (`backend/src/cuunan/replay/cli.py:41-45`), là chỗ AC-F25-17 thêm bảng dùng mô hình.
- AC-F25-10 ghi "Chưa" (rà phản biện 10/12/2026 hạ từ "Một phần"): mã hiện có chỉ cho thấy khoảng trống, không cho thấy
  phần nào của tiêu chí đã làm. Bộ che ở cổng tiếp nhận chỉ nhận số di động, không nhận số máy bàn
  (`backend/src/cuunan/nlp/normalize.py:14`, lỗi đã biết của F06, F18); khóa liên hệ là băm 16 ký tự không muối, đoán
  ngược được (`backend/src/cuunan/nlp/normalize.py:102-104`); `backend/tests/test_normalize.py::test_phone_redaction_formats`
  chỉ có dạng di động. Chưa có bộ lọc nào trên vết.
- Luồng duyệt chỉ mở khi bước xếp mức không tự quyết (`abstained`, `backend/src/cuunan/service/center.py:362-365`) hoặc
  khi đội gọi lại báo sai thông tin (`backend/src/cuunan/service/center.py:561-562`); vì vậy AC-F25-09 dùng sự vụ "chờ
  người duyệt" được cán bộ xếp P1, không dùng sự vụ đã là P1 từ đầu.
- Bộ đệm kết quả mô hình đã có nhãn `cached` (`backend/src/cuunan/extraction/llm.py:134-162`,
  `backend/tests/test_extraction_service.py::test_live_then_cached`).
- Gợi ý địa chỉ và vị trí ứng viên qua dịch vụ địa chỉ bên ngoài ở chế độ ONLINE: đang làm — nhánh feat/goong-geo
  (chưa gộp). F25 không làm lại phần đó; chỉ thêm đoạn vết cho lời gọi đó sau khi nhánh gộp.
