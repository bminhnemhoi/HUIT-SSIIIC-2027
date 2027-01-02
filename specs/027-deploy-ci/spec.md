# F27 — Đóng gói, triển khai và CI

<!--
  Spec của F27 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/027-deploy-ci
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F27
**Mô-đun**: M7 (Lớp Tin cậy — vận hành)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai E (dữ liệu, QA, trình phát lại; vận hành demo); phối hợp Vai B (tệp khởi động dịch vụ, bộ đệm, lệnh đặt lại, CI), Vai C (kiểm thử tin thực địa, bộ ca đánh giá trong CI), Vai D (nền bản đồ trong gói), Vai A (bảo vệ nhánh, ngoại lệ giấy phép, khai báo AI, các câu hỏi mở)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/027-deploy-ci/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (F03, F12 → F27), mục 2 (dòng F27), mục 3 (F27); hiến pháp `.specify/memory/constitution.md` (nguyên tắc VII, VIII, IX, XI và "Cổng chất lượng khi gộp mã"); ADR-0005, ADR-0006, ADR-0007; `docs/kien-truc/README.md` mục 2 và 7; báo cáo mô tả dự án mục 5.8, 10.1 và 13; bản idea thống nhất (issue #13) mục 5, 8, 9 và 10 (dòng F27); danh sách lỗi đã biết ngày 10/12/2026; phiên đối chiếu độc lập ngày 10/12/2026

## Tóm tắt

F27 làm cho [Tên dự án] **mang đi được và kiểm được**: một gói demo chép ra USB dựng được bàn trực trên một máy
sạch không có Internet bằng một lệnh; và một quy trình tích hợp liên tục (CI) chặn mã hỏng, phụ thuộc có giấy
phép bị cấm và bí mật lọt vào kho trước khi gộp mã. Người dùng là nhóm phát triển (mọi vai), người điều khiển demo
và gián tiếp là giám khảo (thấy hệ thống chạy khi rút mạng). F27 là nơi chứng minh điều kiện hoàn thành GĐ0 "lát
cắt chạy đầu–cuối 3 lần liên tiếp không lỗi".

Đối chiếu mã ngày 10/12/2026: CI đã có và lượt gần nhất qua cả bốn bước (kiểm mã tĩnh, kiểu, kiểm thử, phát lại S1;
giấy phép; giao diện; quét bí mật); bước kiểm cấu trúc spec mới thêm ở nhánh spec, chưa chạy lần nào trên CI; bộ kiểm giấy phép phân loại đúng các ca GPL, AGPL, NC; đã có tệp khởi động dịch vụ và
hai ảnh dịch vụ chạy bằng người dùng không phải quản trị. Còn thiếu cho GĐ0 (Vòng Loại 12/12/2026): gói ngoại
tuyến (dựng ảnh hiện cần Internet, ảnh mô hình chưa ghim phiên bản, chưa có tệp nền bản đồ, bàn trực trong gói
không gắn thư mục nền); hai lỗi đã biết (lệnh khởi động mặc định đòi mật khẩu CSDL thí điểm; máy chủ trong ảnh
không ghi được bộ đệm kết quả mô hình nên tin mới bị từ chối quyền); lệnh đặt lại giữa hai lượt demo mà không mất
mô hình; kiểm thử tự động cho lát cắt ba lượt có cả bước điều động; chưa nhánh nào bắt buộc CI phải qua, kể cả nhánh
tích hợp mà mọi yêu cầu gộp mã đang mở nhắm tới. GĐ1
(Chung kết 08/01/2027): lệnh kiểm gói đầy đủ, ảnh ghim theo mã băm, bước đánh giá khi đổi lời nhắc, kiểm thử trình
duyệt bắt buộc, sửa hai chỗ phân loại giấy phép, dịch vụ truy vết cục bộ và CSDL thí điểm chạy thật trong CI. Giá
trị đo được: thời gian khởi động trên máy sạch, số yêu cầu ra Internet (phải bằng 0), số lượt đầu–cuối liên tiếp
không lỗi, và tỷ lệ yêu cầu gộp mã đi qua đủ bước bắt buộc; mọi ngưỡng gắn `[Mục tiêu]`.

## Clarifications

### Phiên 2026-12-10

- H: Tiêu chí 1 nói "máy sạch", "một lệnh khởi động" và "≤ 10 phút". Máy sạch có gì sẵn, lệnh gồm những bước nào, và
  đồng hồ chạy từ đâu đến đâu? → Đ: Máy sạch là máy của đội đã cài và đã bật trình chạy vùng chứa, chưa có mã nguồn,
  ảnh dịch vụ, mô hình hay dữ liệu nào của [Tên dự án]; gói demo đã được chép vào ổ đĩa của máy (thời gian chép USB
  ghi riêng, không tính vào ngưỡng); mạng ngoài bị ngắt trước khi gõ lệnh. "Một lệnh" là một lệnh duy nhất tự làm
  hết: kiểm mã băm của gói, nạp ảnh dịch vụ và mô hình từ gói, khởi động không dựng lại mã và không kéo gì từ mạng.
  Đồng hồ chạy từ lúc gõ lệnh đến khi đồng thời (a) điểm kiểm sức khỏe của máy chủ báo "ok" với nhật ký hợp lệ và
  (b) trang bàn trực hiện hàng đợi, nhãn chế độ OFFLINE và nền bản đồ. Căn cứ: câu chữ tiêu chí ("máy sạch có
  [trình chạy vùng chứa] và gói demo"); ADR-0006 (gói lớn, chép USB, diễn tập rút mạng); kiểm thử khói trình duyệt
  hiện có đã chặn và đếm mọi yêu cầu ra ngoài máy (mục Hiện trạng).
- H: Tiêu chí 3 "chạy đầu–cuối 3 lần liên tiếp, không lần nào lỗi": một lần gồm những gì, "lỗi" là gì, và chứng minh
  bằng cách nào? → Đ: Một lượt = đặt lại trạng thái phiên → phát hết kịch bản S1 → đề xuất điều động → người chỉ huy
  duyệt ít nhất một lệnh → đội báo nhận và báo an toàn → sinh báo cáo nhanh và bản tin CAP mang trạng thái diễn tập
  → kiểm chứng nhật ký hợp lệ; trên máy demo, sau lượt phát còn gửi một tin thực địa qua biểu mẫu. Lượt bị coi là
  lỗi khi: dừng giữa chừng; trình phát báo lỗi tin; máy chủ trả lỗi máy chủ hoặc từ chối quyền không đúng vai; nhật
  ký không hợp lệ; có sự vụ P1 bị kẹt (không vào đề xuất, không có đội); hoặc phải sửa tay (sửa tệp, khởi động lại
  dịch vụ ngoài lệnh đặt lại) giữa hai lượt. Chứng minh hai lớp: kiểm thử tự động chạy ba lượt lát cắt bằng bộ quy
  tắc ở mỗi lượt CI (AC-F27-12), và diễn tập ba lượt trên laptop demo khi rút mạng, có biên bản (AC-F27-03). Căn cứ:
  báo cáo mục 10.1 (thành phần lát cắt) và mục 13 (danh sách kiểm tra trước 12/12); phiên đối chiếu độc lập ngày
  10/12/2026 (lệnh phát lại chạy ba lần đều qua nhưng không đi qua bước điều động); ba lỗi an toàn ở issue #13 mục 5.
- H: Tiêu chí 2 "kiểm giấy phép phải qua; thêm phụ thuộc AGPL, GPL hoặc NC làm CI thất bại": xét những phụ thuộc
  nào, gói "cần xem" thì sao, và "phải qua" được bảo đảm bằng gì? → Đ: Xét phụ thuộc sản phẩm của máy chủ (không gồm
  nhóm công cụ phát triển) và của bàn trực (chỉ nhóm chạy thật), kể cả phụ thuộc bắc cầu; công cụ phát triển không
  xét (ADR-0007). Nhóm cấm làm bước thất bại; nhóm cần duyệt riêng (MPL, LGPL, EPL, không khai báo) chỉ in cảnh báo,
  muốn miễn thì trưởng nhóm (Vai A) duyệt trong yêu cầu gộp mã và ghi vào khai báo AI. Ảnh nền và dịch vụ hạ tầng
  (CSDL thí điểm, mô hình cục bộ, dịch vụ truy vết) kiểm tay theo bảng giấy phép hạ tầng ở GĐ0, có bảng sinh tự động
  ở GĐ1 (AC-F27-15). "Phải qua" nghĩa là các bước CI là bước bắt buộc của quy tắc bảo vệ nhánh; ngày 10/12/2026 chưa
  nhánh nào được bảo vệ (mục Hiện trạng), nên đây là việc GĐ0 (AC-F27-09). Trước giờ đóng băng mã, mã chỉ được gộp vào nhánh
  tích hợp của lát cắt GĐ0 (issue #13 mục 9), còn nhánh chính chưa có tệp cấu hình CI; vì vậy bảo vệ nhánh ở GĐ0 áp cho nhánh
  tích hợp trước, nhánh chính áp sau khi chuỗi yêu cầu gộp đưa cấu hình CI vào nhánh chính (tên nhánh ở plan.md).

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F27-01 … AC-F27-03 là nguyên văn tiêu chí 1–3 của F27 ở `docs/FEATURES.md` mục 3; chỉ thay tên công nghệ bằng lời
nghiệp vụ (trình chạy vùng chứa; bước kiểm mã tĩnh và bộ kiểm thử tự động). AC-F27-04 trở đi là kịch bản bổ sung từ
mô tả F27 (gói ngoại tuyến gồm mô hình, nền bản đồ, ma trận, bộ đệm; CI chạy đánh giá khi đổi lời nhắc, kiểm giấy
phép, quét bí mật; dịch vụ truy vết ở GĐ1), từ danh sách lỗi đã biết ngày 10/12/2026 và từ issue #13 mục 10 (dòng F27:
luật quét khóa dịch vụ bản đồ trong nước và tệp mẫu biến môi trường, đang làm — nhánh tích hợp bản đồ, tên nhánh ở
plan.md). Mô tả F27 còn ghi "ma trận" trong gói; ngày 10/12/2026 không có ma trận thời gian di chuyển tính sẵn nào để đóng gói
(thời gian di chuyển đang ước bằng đường chim bay nhân hệ số 1,4; sửa nhãn "ma trận tính sẵn" thuộc F12, F14; ma trận thật
thuộc F23 ở GĐ1), nên ma trận chỉ vào bảng kê gói GĐ1 (AC-F27-13) khi F23 đã sinh ra nó.

### User Story 1 — Dựng bàn trực từ gói demo trên máy sạch, không cần Internet [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo (`quan_tri`); giám khảo xem bàn trực khi rút mạng

Tối trước buổi thi, người điều khiển dựng gói demo trên máy chuẩn bị có Internet rồi chép ra USB. Sáng 12/12, nếu
laptop chính hỏng hoặc phải đổi máy, người điều khiển chép gói sang máy khác đã có trình chạy vùng chứa, rút mạng và
gõ một lệnh. Lệnh kiểm gói, nạp mọi thứ từ gói, khởi động máy chủ, bàn trực và mô hình cục bộ, rồi báo "sẵn sàng"
kèm thời gian đã mất. Bàn trực hiện nền bản đồ khung Đông Đắk Lắk từ tệp trong gói, nhãn chế độ OFFLINE và nhãn nguồn
trên từng kết quả. Không bước nào đòi mật khẩu, khóa dịch vụ hay Internet.

**Vì sao ưu tiên này**: "Demo phải chạy OFFLINE, không cần mạng hội trường" là bất biến AG7, và mô tả F27 ở GĐ0 ghi
rõ "gói ngoại tuyến". Laptop dự phòng chỉ có giá trị khi dựng được trong vài phút mà không cần mạng.

**Kiểm thử độc lập**: kiểm thử cấu hình đọc tệp khởi động và tệp ảnh (không cần trình chạy vùng chứa); kiểm thử bộ
đệm và tin thực địa chạy bằng bộ quy tắc trong bộ kiểm thử tự động; diễn tập trên máy thứ hai khi tắt mạng, bấm giờ,
dùng kiểm thử khói trình duyệt chặn mọi yêu cầu ra ngoài.

**Kịch bản chấp nhận**:

1. **AC-F27-01** — **Given** một máy sạch có sẵn trình chạy vùng chứa và gói demo, **When** chạy một lệnh khởi
   động, **Then** bàn trực mở được trong ≤ 10 phút `[Mục tiêu]` mà không tải gì từ Internet.
2. **AC-F27-04** — **Given** máy không có tệp biến môi trường cục bộ nào (không có mật khẩu CSDL thí điểm, không có
   khóa dịch vụ), **When** chạy lệnh khởi động demo mặc định, **Then** máy chủ và bàn trực khởi động bình thường,
   CSDL thí điểm không chạy và không bước nào đòi mật khẩu; chỉ khi người vận hành chủ động bật CSDL thí điểm mà
   thiếu mật khẩu thì lệnh mới dừng, với lời nhắc tiếng Việt nêu đúng biến cần đặt. Mọi cổng dịch vụ chỉ mở trên địa
   chỉ nội bộ của máy. (Lỗi đã biết ngày 10/12/2026: lệnh mặc định đang đòi mật khẩu CSDL thí điểm.)
3. **AC-F27-05** — **Given** máy chủ chạy trong gói bằng tài khoản không phải quản trị, mô hình cục bộ đang bật và
   bộ đệm đi kèm gói đã được nạp, **When** một tin chưa có trong bộ đệm được trích xuất trực tiếp, **Then** người
   gửi nhận mã phiếu như thường, kết quả mang nhãn `live` và được ghi vào bộ đệm ở vùng ghi được của máy chủ, lần
   gửi lại cùng tin mang nhãn `cached`; nếu vì lý do nào đó không ghi được bộ đệm thì tin vẫn được nhận, máy chủ ghi
   một cảnh báo vận hành, và không bao giờ trả lỗi "từ chối quyền" cho người gửi. (Lỗi đã biết ngày 10/12/2026.)
4. **AC-F27-06** — **Given** bàn trực chạy từ gói và mạng ngoài bị chặn, **When** mở trang bàn trực, **Then** nền bản
   đồ được vẽ từ tệp nền trong gói kèm phông chữ cho nhãn địa danh tiếng Việt (điểm báo tình trạng nền trả "có nền"
   và "có nhãn"), không phải lưới trơn, và không có yêu cầu nào ra ngoài máy. Khóa khung nhìn trong địa bàn và ẩn lớp
   ranh giới thuộc F12.
5. **AC-F27-07** — **Given** gói đã khởi động ở chế độ OFFLINE và đã phát xong kịch bản S1, **When** người điều khiển
   gửi qua biểu mẫu người dân tin thực địa "nuoc len toi mai roi, 3 nguoi ket tren noc nha o thon My Xuan xa Hoa Thinh
   huyen Tay Hoa" (không dấu, tên huyện trước 1/7/2025), **Then** trong ≤ 60 giây `[Mục tiêu]` sự vụ hiện trong hàng
   đợi với vị trí thuộc tỉnh Đắk Lắk, một nhãn nguồn (`rules`, `cached` hoặc `live`) và nhãn chế độ OFFLINE. Lệnh khởi
   động tự nó không gửi tin nào vào phiên, để kho còn sạch cho lượt phát (F04).

---

### User Story 2 — CI chặn mã hỏng, giấy phép bị cấm và bí mật trước khi gộp mã [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: thành viên nhóm phát triển mở yêu cầu gộp mã; người duyệt; trưởng nhóm (Vai A) quản trị kho

Mỗi yêu cầu gộp mã chạy các bước kiểm mã tĩnh, kiểu, kiểm thử tự động, phát lại S1 bằng bộ quy tắc, kiểm giấy phép
phụ thuộc sản phẩm, kiểm giao diện, quét bí mật và kiểm cấu trúc spec. Không bước nào cần khóa dịch vụ ngoài. Bước nào
đỏ thì nút gộp bị khóa. Thêm một thư viện có giấy phép AGPL, GPL hay phi thương mại vào máy chủ hoặc bàn trực làm bước
giấy phép đỏ và nêu tên gói. Dán nhầm khóa dịch vụ vào tệp mẫu biến môi trường làm bước quét bí mật đỏ.

**Vì sao ưu tiên này**: hiến pháp ("Cổng chất lượng khi gộp mã") đòi mọi yêu cầu gộp vào nhánh chính qua kiểm thử, kiểm
mã tĩnh và quét bí mật; BTC có quyền kiểm tra mã nguồn và vi phạm giấy phép là rủi ro bị loại (ADR-0007). Trong 24 giờ
trước giờ đóng băng mã, nhiều người gộp mã song song nên cổng tự động là lưới an toàn duy nhất.

**Kiểm thử độc lập**: kiểm thử mã thoát của bộ kiểm giấy phép với danh sách phụ thuộc giả; kiểm thử danh sách bước bắt
buộc khớp các job của CI; một yêu cầu gộp thử có bước đỏ phải hiện "không gộp được".

**Kịch bản chấp nhận**:

1. **AC-F27-02** — **Given** một yêu cầu gộp mã (pull request), **When** CI chạy, **Then** bước kiểm mã tĩnh, bộ kiểm
   thử tự động và bước kiểm giấy phép đều phải qua; thêm phụ thuộc AGPL, GPL hoặc NC làm CI thất bại. (Tiêu chí 2 của F27 ở danh mục.)
2. **AC-F27-08** — **Given** bộ kiểm giấy phép nhận danh sách phụ thuộc của máy chủ có một gói "GPL-3.0-only", hoặc danh
   sách của bàn trực có một gói "CC-BY-NC-4.0", **When** chạy bước kiểm giấy phép, **Then** lệnh thoát mã khác 0 và in
   dòng "CẤM" nêu tên gói; danh sách chỉ gồm MIT, Apache-2.0, BSD-3-Clause thì thoát mã 0; gói MPL-2.0 chỉ in "CẦN XEM"
   và không làm thất bại.
3. **AC-F27-09** — **Given** nhánh chính và nhánh tích hợp của đội, **When** một yêu cầu gộp mã có một bước CI bắt buộc
   bị đỏ (kiểm mã và kiểm thử máy chủ, giấy phép, giao diện, quét bí mật; thêm cấu trúc spec khi lệnh kiểm spec toàn kho đã
   sạch), **Then** không gộp được qua
   giao diện thông thường cho tới khi bước đó qua và có ít nhất một người khác duyệt; danh sách bước bắt buộc nằm
   trong kho và khớp tên các job của CI.
4. **AC-F27-10** — **Given** một commit dán khóa thật dạng 40 ký tự của dịch vụ bản đồ và địa chỉ trực tuyến trong nước
   vào tệp mẫu biến môi trường, **When** bước quét bí mật của CI chạy, **Then** CI thất bại và chỉ ra tệp, dòng (khóa
   đã che); khóa giả dùng trong kiểm thử vẫn qua. Luật quét khóa này và tệp mẫu biến môi trường đang làm — nhánh
   tích hợp bản đồ (tên nhánh ở plan.md); F27 chỉ bảo đảm bước quét của CI dùng cấu hình của kho sau khi nhánh đó được gộp.

---

### User Story 3 — Lát cắt GĐ0 chạy đầu–cuối ba lần liên tiếp, lặp lại được [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người điều khiển demo (`quan_tri`); người kiểm thử đầu–cuối (Vai E)

Trước giờ đóng băng mã, người điều khiển chạy lát cắt ba lần liên tiếp trên laptop demo khi rút mạng: đặt lại phiên,
phát S1, duyệt điều động, đội báo nhận và an toàn, xuất báo cáo nhanh và CAP, kiểm nhật ký. Giữa hai lượt chỉ dùng
lệnh đặt lại: lệnh này lưu trữ nguyên vẹn nhật ký của lượt trước (không xóa, không sửa), làm trống kho phiên nhưng
giữ mô hình cục bộ, nền bản đồ và bộ đệm, nên lượt sau không cần Internet và không bị trình phát từ chối vì "đồng hồ
lùi". Cùng lát cắt đó chạy ba lượt trong bộ kiểm thử tự động ở mỗi lượt CI, để lỗi của bất kỳ tính năng nào làm vỡ
lát cắt bị phát hiện ngay khi gộp mã.

**Vì sao ưu tiên này**: đây là điều kiện hoàn thành GĐ0 (tiêu chí 3 của F27; báo cáo mục 13). Ba lỗi an toàn đã biết
(tự hạ P1, P1 kẹt sau leo thang, hai P2 chiếm chỗ một P1) đều chỉ lộ ra khi chạy cả chuỗi từ tiếp nhận tới điều động.

**Kiểm thử độc lập**: kiểm thử lát cắt và kiểm thử lệnh đặt lại chạy bằng bộ quy tắc, không cần bàn trực, không cần
mạng; diễn tập ba lượt trên laptop demo có biên bản.

**Kịch bản chấp nhận**:

1. **AC-F27-03** — **Given** lát cắt GĐ0, **When** chạy đầu–cuối 3 lần liên tiếp, **Then** không lần nào lỗi (điều kiện
   hoàn thành GĐ0).
2. **AC-F27-11** — **Given** lượt demo trước đã chạy xong (nhật ký có bản ghi, kho có sự vụ, nhật ký được lưu bền trên
   máy), **When** người điều khiển chạy lệnh đặt lại và xác nhận, **Then** mọi tệp trạng thái phiên được chuyển nguyên
   vẹn vào một thư mục lưu trữ có ghi thời điểm, mã băm từng tệp, số bản ghi nhật ký và kết quả kiểm chuỗi; mô hình cục
   bộ, nền bản đồ và bộ đệm được giữ; lượt phát S1 tiếp theo bắt đầu được ngay, không cần Internet. Chạy lệnh mà không
   xác nhận thì không có gì thay đổi.
3. **AC-F27-12** — **Given** bộ kiểm thử tự động, **When** chạy kiểm thử lát cắt GĐ0 bằng bộ quy tắc (không mô hình),
   **Then** lát cắt chạy ba lượt, mỗi lượt từ kho trống: phát hết S1, đề xuất điều động, người chỉ huy duyệt ít nhất
   một lệnh, đội báo nhận và an toàn, sinh báo cáo nhanh và bản tin CAP trạng thái diễn tập, nhật ký hợp lệ; ba lượt
   cho cùng số tin, số sự vụ và số P1; không lượt nào có lỗi tin; không sự vụ P1 nào bị kẹt (mỗi P1 hoặc đã có đội hoặc
   nằm trong đề xuất đang chờ duyệt). Kiểm thử chạy ở mỗi lượt CI.

---

### User Story 4 — Gói demo kiểm được và an toàn khi mang đi [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chuẩn bị gói (Vai E); trưởng nhóm (Vai A) duyệt bảng giấy phép thành phần

Từ GĐ1, gói không chỉ có danh sách mã băm mà có bảng kê đầy đủ: mỗi thành phần (ảnh dịch vụ, mô hình, nền bản đồ,
bộ đệm, kịch bản) có loại, phiên bản ghim, mã băm, kích thước và giấy phép. Lệnh kiểm gói nêu đúng mục thiếu hay hỏng,
chặn gói có tệp bí mật hoặc trạng thái của máy chuẩn bị, chặn bộ đệm làm cho mô hình khác. Ảnh dịch vụ được ghim theo
mã băm nội dung để dựng lại gói ra đúng các thành phần cũ.

**Vì sao ưu tiên này**: GĐ0 chỉ cần gói chạy được trên một máy dự phòng; từ GĐ1, gói đi qua nhiều máy và nhiều tay
(diễn tập, thí điểm), nên mọi sai lệch và mọi tệp nhạy cảm phải bị chặn tự động thay vì dựa vào người chép.

**Kiểm thử độc lập**: lệnh kiểm gói chạy trên các thư mục gói giả trong bộ kiểm thử tự động, không cần trình chạy
vùng chứa.

**Kịch bản chấp nhận**:

1. **AC-F27-13** — **Given** gói demo vừa chép từ USB, **When** chạy lệnh kiểm gói (bước đầu của lệnh khởi động),
   **Then** bảng kê liệt kê đủ: ảnh máy chủ, ảnh bàn trực, ảnh mô hình cục bộ kèm trọng số mô hình, tệp nền bản đồ khung
   Đông Đắk Lắk kèm phông chữ, bộ đệm kết quả mô hình làm cho đúng mô hình và phiên bản lời nhắc trong gói, kịch bản S1,
   và ma trận thời gian di chuyển khi F23 đã sinh ra nó;
   mỗi mục có mã băm khớp, không ảnh nào mang thẻ "mới nhất"; thiếu hay lệch một mục thì lệnh dừng trước khi khởi động
   và nêu đúng tên mục. Gói khai rõ "chỉ quy tắc" thì được thiếu mô hình và bộ đệm, và bàn trực hiện nhãn `rules`.
2. **AC-F27-14** — **Given** gói demo do máy chuẩn bị tạo ra, **When** kiểm gói, **Then** trong gói không có tệp biến
   môi trường, tệp khóa, tệp trạng thái của máy chuẩn bị (nhật ký, kho liên lạc, bộ đệm ngoài kịch bản) và không có số
   điện thoại ngoài dải tổng hợp 0900000xxx trong tệp văn bản; có một mục như vậy thì lệnh kiểm thất bại và nêu tên tệp.
3. **AC-F27-15** — **Given** gói GĐ1, **When** dựng lại gói từ cùng mã nguồn và tệp khóa phụ thuộc, **Then** mọi ảnh
   được ghim theo mã băm nội dung (không chỉ theo thẻ), bảng kê ghi giấy phép của từng ảnh nền và dịch vụ hạ tầng, và
   không có thành phần nhóm cấm nhúng vào mã sản phẩm (thành phần GPL chỉ chạy như dịch vụ tách rời, theo ADR-0007).

---

### User Story 5 — CI đầy đủ cho Chung kết [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: thành viên nhóm phát triển; người đánh giá (Vai C)

Từ GĐ1, yêu cầu gộp mã đổi lời nhắc trích xuất hoặc bộ ca đánh giá tự chạy lệnh đánh giá bộ ca (bằng bộ quy tắc, không
cần mô hình) và đỏ khi một ca an toàn hỏng. Kiểm thử trình duyệt khói chạy với máy chủ thật dựng trong CI và là bước
bắt buộc. Bộ kiểm giấy phép bớt chặn nhầm và bớt bỏ lọt.

**Vì sao ưu tiên này**: hiến pháp đòi qua bộ đánh giá khi đổi lời nhắc hoặc mô hình; ở GĐ0 cổng này do bộ kiểm thử tự
động chạy cùng bộ ca bằng bộ quy tắc đảm nhận (F24), nên phần còn lại để GĐ1 mà không hở an toàn cho Vòng Loại.

**Kiểm thử độc lập**: yêu cầu gộp thử sửa một ca P1 cho sai làm bước đánh giá đỏ; yêu cầu chỉ sửa tài liệu thì bước
đánh giá báo bỏ qua mà job vẫn xanh.

**Kịch bản chấp nhận**:

1. **AC-F27-16** — **Given** yêu cầu gộp mã sửa lời nhắc trích xuất, phiên bản lời nhắc hoặc bộ ca đánh giá, **When**
   CI chạy, **Then** lệnh đánh giá bộ ca chạy trên toàn bộ ca bằng nhà cung cấp không cần mô hình, kết quả được đính
   kèm, một ca an toàn hỏng (bỏ sót P1, mất che số điện thoại, thiếu nhãn nguồn) làm CI thất bại; yêu cầu không đụng các
   tệp đó thì bước nặng được bỏ qua nhưng job vẫn báo xanh để dùng được làm bước bắt buộc. Bộ ca và bộ chấm thuộc F24.
2. **AC-F27-17** — **Given** yêu cầu gộp mã sửa bàn trực hoặc máy chủ, **When** CI chạy, **Then** kiểm thử trình duyệt
   chạy với máy chủ dựng ngay trong CI (máy chủ thật hoặc giả lập, theo F12), chặn mọi yêu cầu ra Internet, đính kèm ảnh
   chụp khi hỏng, báo đỏ khi không ca nào thực sự chạy (mọi ca bị bỏ qua vì không với tới máy chủ), và là bước bắt buộc
   của nhánh tích hợp và nhánh chính. Nội dung kiểm thử trình duyệt và job chạy nó thuộc F12; F27 đặt nó thành bước bắt
   buộc. Lý do sửa câu chữ: bản trước đòi "máy chủ thật" trong khi kế hoạch của F12 chạy kiểm thử trình duyệt trong CI
   bằng máy chủ giả lập; còn kiểm thử khói hiện có tự bỏ qua mọi ca khi không với tới máy chủ, nên một bước bắt buộc chỉ
   gồm ca bị bỏ qua vẫn xanh mà không kiểm gì.
3. **AC-F27-18** — **Given** một gói khai giấy phép "BSL-1.0" (giấy phép phần mềm Boost, dễ dãi) hoặc khai giấy phép
   bằng văn bản tự do không có mã chuẩn SPDX, **When** chạy bước kiểm giấy phép, **Then** gói "BSL-1.0" được xếp "cho
   phép" (không bị nhầm với giấy phép nguồn có điều kiện BUSL), còn gói văn bản tự do được xếp "cần xem", không bao giờ
   được xếp "cho phép"; biểu thức "MIT AND GPL-2.0" vẫn bị xếp "cấm".

---

### User Story 6 — Dịch vụ GĐ1 trong gói: truy vết cục bộ và CSDL thí điểm [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: nhóm phát triển; người điều khiển demo Chung kết (mở vết của một yêu cầu, báo cáo mục 10.2)

Ở Chung kết, demo có bước mở vết của một yêu cầu để thấy từng bước và từng lần gọi mô hình. Dịch vụ truy vết phải chạy
ngay trên máy demo, bật bằng một hồ sơ của lệnh khởi động, không gửi gì ra ngoài. CSDL thí điểm (lược đồ đã viết, chưa
từng chạy trên CSDL thật) được dựng tạm trong CI để kiểm thử phép chặn sửa nhật ký và phép chặn giao đội chưa duyệt.

**Vì sao ưu tiên này**: cả hai chỉ phục vụ GĐ1 trở đi; demo Vòng Loại chạy kho trong bộ nhớ (ADR-0005) và không có
bước truy vết.

**Kiểm thử độc lập**: kiểm thử cấu hình hồ sơ quan sát; kiểm thử lược đồ trên CSDL thật tự bỏ qua khi không có CSDL và
chạy trong job riêng của CI.

**Kịch bản chấp nhận**:

1. **AC-F27-19** — **Given** gói GĐ1, **When** bật hồ sơ quan sát trong lệnh khởi động, **Then** dịch vụ truy vết và mọi
   thành phần phụ trợ của nó chạy trên cùng máy, chỉ mở cổng trên địa chỉ nội bộ, được ghim phiên bản, có giấy phép
   ngoài nhóm cấm, không gửi dữ liệu ra ngoài máy; tắt hồ sơ này thì hệ thống chạy như GĐ0. Nội dung vết thuộc F25.
2. **AC-F27-20** — **Given** CSDL thí điểm dựng tạm với mật khẩu lấy từ biến bí mật của CI hoặc tệp biến môi trường cục
   bộ, **When** nạp lược đồ và chạy bộ kiểm thử lược đồ, **Then** lược đồ nạp không lỗi, lệnh sửa hoặc xóa bản ghi nhật
   ký bị CSDL từ chối, chuyển sự vụ sang `ASSIGNED` khi chưa có phân công đã duyệt bị CSDL từ chối; CI có một job chạy
   bộ kiểm thử này. Kho lưu bền của nhật ký và của đồ thị điều phối thuộc F02, F03.

---

### Trường hợp biên (Edge Cases)

- Tin thực địa không dấu, teencode hoặc dùng tên huyện, tỉnh trước 1/7/2025 (ví dụ "nuoc len toi mai roi … xa Hoa Thinh
  huyen Tay Hoa"): gói không xử lý văn bản; tin đi qua cổng tiếp nhận như mọi kênh và được kiểm ở AC-F27-07.
- USB chép hỏng một tệp: mã băm lệch, lệnh khởi động dừng trước khi nạp và nêu tên tệp (GĐ0 bằng danh sách mã băm,
  GĐ1 bằng bảng kê đầy đủ, AC-F27-13).
- Ổ đĩa máy dự phòng thiếu chỗ (gói chứa mô hình nặng vài GB): lệnh khởi động kiểm chỗ trống trước khi nạp và báo
  số GB cần thêm.
- Cổng dịch vụ của máy chủ hoặc bàn trực đang bị chương trình khác chiếm: lệnh dừng và nêu số cổng, không im lặng
  chạy dở.
- Trình chạy vùng chứa chưa bật: lệnh dừng ngay với lời nhắc bật nó, không treo.
- Máy yếu (thiếu bộ nhớ) không nạp nổi mô hình cục bộ: máy chủ vẫn chạy bằng bộ đệm và bộ quy tắc, nhãn nguồn hiện
  `cached` hoặc `rules`; không chặn khởi động.
- Bộ đệm làm cho mô hình khác, hoặc lời nhắc đã đổi phiên bản sau khi làm nóng: mọi tin thành trích xuất trực tiếp và
  chậm. GĐ0: lệnh dựng gói làm nóng bộ đệm bằng đúng ảnh máy chủ và mô hình của gói; GĐ1: lệnh kiểm gói chặn
  (AC-F27-13).
- Người điều khiển lỡ chạy lệnh dọn sạch cả vùng lưu: mô hình trong vùng lưu mất; lệnh khởi động nạp lại mô hình từ
  gói, không cần mạng. Lệnh đặt lại không bao giờ đụng vùng lưu của mô hình.
- Máy chủ khởi động lại giữa buổi trong khi nhật ký được lưu bền: nhật ký còn, kho sự vụ trong bộ nhớ mất; trình phát
  sẽ từ chối lượt mới vì đồng hồ lùi (F04); người điều khiển chạy lệnh đặt lại rồi phát lại.
- Gửi tin thử qua biểu mẫu trước khi phát S1: trình phát từ chối (F04); vì vậy lệnh khởi động không tự gửi tin, và quy
  trình diễn tập gửi tin thực địa sau lượt phát.
- Máy demo chạy hệ điều hành Windows: lệnh khởi động, đặt lại và dựng gói chạy được trong dòng lệnh kiểu Unix có sẵn
  trên máy của đội; tệp lệnh giữ ký tự xuống dòng kiểu Unix.
- Yêu cầu gộp mã từ nhánh của người ngoài (không có biến bí mật): mọi bước bắt buộc vẫn chạy được vì không bước nào cần
  khóa dịch vụ (AG7).
- Biểu thức giấy phép kép "MIT OR GPL-2.0": chọn nhánh cho phép; "MIT AND GPL-2.0": cấm; gói không khai báo: cần xem.
- Kiểm thử lát cắt đỏ vì lỗi của tính năng khác (P1 kẹt sau leo thang ở F01, F13; tự hạ P1 ở F11; điểm ưu tiên trong
  bộ giải ở F14): kiểm thử giữ đỏ ở phần đó dưới dạng "lỗi đã biết, phải hết khi sửa xong" để CI không chặn mọi người
  nhưng cũng không giấu lỗi; khi tính năng kia sửa xong, kiểm thử tự đòi gỡ đánh dấu.
- Một bước CI cần chạy lâu (kiểm thử trình duyệt, CSDL tạm): không làm chậm vòng phản hồi dưới mức đã đặt ở SC-004.
- Bước CI chuyển kết quả của một lệnh sang lệnh ghi tệp kết quả: nếu lệnh đầu lỗi mà bước vẫn xanh vì chỉ lấy mã thoát
  của lệnh cuối, lỗi bị che; mọi bước như vậy PHẢI lấy mã thoát lỗi của bất kỳ lệnh nào trong chuỗi (lỗi đã biết ngày
  10/12/2026 ở bước phát lại S1, xem Hiện trạng AC-F27-02).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Lệnh khởi động demo PHẢI dựng máy chủ, bàn trực và mô hình cục bộ chỉ từ nội dung của gói, không dựng lại
  mã, không kéo gì từ mạng, và in thời gian đã mất khi bàn trực sẵn sàng (AC-F27-01).
- **FR-002**: Lệnh khởi động PHẢI kiểm mã băm của gói trước khi nạp và dừng với lời nhắc tiếng Việt nêu đúng mục hỏng
  (AC-F27-01, AC-F27-13).
- **FR-003**: Cấu hình khởi động mặc định KHÔNG ĐƯỢC đòi biến bí mật nào; CSDL thí điểm nằm ở cấu hình riêng, chỉ chạy khi
  được gọi rõ; mọi cổng dịch vụ chỉ mở trên địa chỉ nội bộ của máy (AC-F27-04).
- **FR-004**: Máy chủ trong gói PHẢI nạp sẵn bộ đệm đi kèm gói (chỉ đọc) và ghi kết quả mới vào vùng ghi được; lỗi ghi bộ
  đệm KHÔNG ĐƯỢC làm hỏng việc nhận tin, chỉ sinh cảnh báo vận hành (AC-F27-05).
- **FR-005**: Bàn trực trong gói PHẢI phục vụ tệp nền bản đồ và phông nhãn từ thư mục của gói, gắn chỉ đọc (AC-F27-06).
- **FR-006**: Lệnh khởi động chỉ kiểm sức khỏe máy chủ và tình trạng nền; KHÔNG ĐƯỢC tự gửi tin vào phiên (AC-F27-07).
- **FR-007**: CI PHẢI chạy trên mọi yêu cầu gộp mã: kiểm mã tĩnh, kiểu, bộ kiểm thử tự động (gồm kiểm thử lát cắt ba
  lượt), phát lại S1 bằng bộ quy tắc, kiểm giấy phép phụ thuộc sản phẩm của máy chủ và bàn trực, kiểm giao diện, quét bí
  mật, kiểm cấu trúc spec; KHÔNG ĐƯỢC có bước nào cần khóa dịch vụ ngoài (AC-F27-02, AC-F27-12).
- **FR-008**: Bước kiểm giấy phép PHẢI thoát mã khác 0 khi có gói nhóm cấm và in tên gói; gói nhóm cần duyệt chỉ cảnh báo
  (AC-F27-02, AC-F27-08).
- **FR-009**: Nhánh tích hợp (từ GĐ0) và nhánh chính (khi đã có cấu hình CI) PHẢI đặt các bước CI ở FR-007 đã chạy trên CI
  thành bước bắt buộc kèm một người duyệt; danh sách bước bắt buộc nằm trong kho và được kiểm tự động là khớp tên job
  (AC-F27-09).
- **FR-010**: Bước quét bí mật PHẢI dùng cấu hình của kho, gồm luật mặc định và luật cho khóa dịch vụ trực tuyến trong
  nước (AC-F27-10).
- **FR-011**: Lệnh đặt lại PHẢI đòi xác nhận, lưu trữ (không xóa, không sửa) mọi tệp trạng thái phiên kèm mã băm và kết
  quả kiểm chuỗi nhật ký, giữ bộ đệm; KHÔNG ĐƯỢC đụng vùng lưu của mô hình hay thư mục nền bản đồ (AC-F27-11).
- **FR-012**: Bộ kiểm thử tự động PHẢI có kiểm thử lát cắt ba lượt từ kho trống, kiểm đủ chuỗi tiếp nhận → điều động →
  báo cáo → nhật ký và kiểm không P1 nào kẹt (AC-F27-03, AC-F27-12).
- **FR-013**: Từ GĐ1, gói PHẢI có bảng kê đầy đủ và lệnh kiểm gói chặn mục thiếu, mục lệch, ảnh thẻ "mới nhất", bộ đệm
  sai mô hình, tệp bí mật, tệp trạng thái và số điện thoại ngoài dải tổng hợp (AC-F27-13, AC-F27-14).
- **FR-014**: Từ GĐ1, mọi ảnh PHẢI ghim theo mã băm nội dung và có bảng giấy phép ảnh nền, dịch vụ hạ tầng (AC-F27-15).
- **FR-015**: Từ GĐ1, CI PHẢI chạy lệnh đánh giá bộ ca khi đổi lời nhắc, phiên bản lời nhắc hoặc bộ ca (AC-F27-16).
- **FR-016**: Từ GĐ1, kiểm thử trình duyệt khói PHẢI là bước bắt buộc (AC-F27-17).
- **FR-017**: Từ GĐ1, bộ phân loại giấy phép PHẢI xếp "BSL-1.0" là cho phép và văn bản tự do không mã chuẩn là cần xem
  (AC-F27-18).
- **FR-018**: Từ GĐ1, hồ sơ quan sát PHẢI chạy hoàn toàn cục bộ, ghim phiên bản, ngoài nhóm giấy phép cấm (AC-F27-19).
- **FR-019**: Từ GĐ1, CI PHẢI có job dựng CSDL thí điểm tạm và chạy kiểm thử lược đồ trên CSDL thật (AC-F27-20).

### Thực thể chính (Key Entities)

- **Gói demo ngoại tuyến**: thư mục chép được ra USB gồm ảnh dịch vụ đã lưu, mô hình cục bộ, tệp nền bản đồ và phông
  nhãn, bộ đệm kết quả mô hình, tệp biến môi trường demo không chứa bí mật, lệnh khởi động, lệnh đặt lại, danh sách mã
  băm (GĐ0) và bảng kê (GĐ1).
- **Bảng kê gói** (mới, GĐ1): mỗi mục có tên, loại, phiên bản hoặc mã băm ghim, kích thước, mã băm tệp, giấy phép; thêm
  mô hình, phiên bản lời nhắc của bộ đệm và cờ "chỉ quy tắc".
- **Biên bản lưu trữ phiên** (mới): thư mục lưu trữ do lệnh đặt lại tạo, có thời điểm, danh sách tệp, mã băm từng tệp,
  số bản ghi nhật ký, kết quả kiểm chuỗi.
- **Danh sách bước bắt buộc** (mới): tên các job CI phải qua trước khi gộp mã, nằm trong kho, khớp với cài đặt bảo vệ nhánh.
- **Biên bản diễn tập** (mới): thời gian khởi động trên máy sạch, kết quả ba lượt đầu–cuối, lỗi nếu có; ghi ở
  `specs/027-deploy-ci/quickstart.md`.

## Hợp đồng dữ liệu vào/ra

F27 không định nghĩa hợp đồng miền mới (danh mục ghi "Hợp đồng dữ liệu: Không"). Tính năng chỉ đọc hợp đồng có sẵn
và sinh các tệp vận hành dưới đây.

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `DecisionLogEntry` | đọc tệp nhật ký khi đặt lại: số bản ghi, chuỗi băm (`seq`, `prev_hash`, `hash`) | không sửa; chuỗi đứt thì vẫn lưu trữ nguyên trạng và ghi "chuỗi đứt tại dòng n" vào biên bản |
| Vào | `RawMessage` | tin thực địa của kiểm thử và diễn tập, đi qua cổng tiếp nhận như mọi kênh | do cổng tiếp nhận kiểm (F05); F27 không tạo tin trực tiếp |
| Ra | Bảng kê gói (mới; tệp vận hành, không phải hợp đồng miền) | tên, loại, phiên bản ghim, mã băm, kích thước, giấy phép, mô hình và phiên bản lời nhắc của bộ đệm | lệnh kiểm gói (GĐ1); GĐ0 kiểm bằng danh sách mã băm |
| Ra | Biên bản lưu trữ phiên (mới) | thời điểm, tệp, mã băm, số bản ghi, kết quả kiểm chuỗi | kiểm thử lệnh đặt lại |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Kiểm thử lát cắt (AC-F27-12) chỉ đi qua các chuyển trạng thái có sẵn bằng đúng
cổng của hệ thống (tiếp nhận, đề xuất, duyệt của người chỉ huy, cập nhật của đội); không gọi thẳng bước nào và không
đặt trạng thái bằng tay.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG7 | Gói chứa mọi thứ cần cho bàn trực (ảnh, mô hình, nền, bộ đệm, kịch bản); lệnh khởi động không kéo gì từ mạng; nhãn nguồn và nhãn chế độ hiện trên bàn trực; CI chạy không cần khóa dịch vụ | AC-F27-01, AC-F27-06, AC-F27-07, AC-F27-02 |
| AG6 | Gói, kết quả CI và USB không chứa khóa dịch vụ, tệp biến môi trường hay trạng thái phiên (có số liên lạc); quét bí mật chặn khóa lọt vào kho | AC-F27-10, AC-F27-14 |
| AG8 | Ngưỡng 10 phút, 60 giây, thời lượng CI và dung lượng gói gắn `[Mục tiêu]` cho tới khi có biên bản diễn tập ghi `[Đã đo: …]` | AC-F27-01, AC-F27-07 |
| I7 | Lệnh đặt lại không xóa hay sửa bản ghi nhật ký nào: chuỗi cũ được lưu trữ nguyên vẹn, kiểm chứng lại được; chuỗi mới bắt đầu từ đầu | AC-F27-11 |
| AG4 | Kiểm thử lát cắt đòi không sự vụ P1 nào bị kẹt (không có đội, không nằm trong đề xuất) trong ba lượt; bắt được lỗi P1 kẹt sau leo thang (F01, F13) và lỗi hai P2 chiếm chỗ một P1 (F14). Thanh "hệ thống không tự hạ P1" thuộc F04 và F11; F27 chỉ bảo đảm nó chạy ở mỗi lượt CI | AC-F27-12 |

Hiến pháp nguyên tắc IX (chính sách giấy phép) được giữ bằng AC-F27-02, AC-F27-08, AC-F27-15 và AC-F27-18.

## Vai trò của LLM

Tính năng không dùng LLM. F27 chỉ đóng gói trọng số mô hình cục bộ và bộ đệm kết quả mô hình đã làm sẵn (việc trích xuất
và làm nóng bộ đệm thuộc F07). CI không gọi mô hình nào: mọi bước chạy bằng bộ quy tắc, nên không cần khóa và không gửi
dữ liệu ra ngoài.

## Hành động có hậu quả và người phê duyệt

Tính năng không sinh tác dụng phụ ra người dân hay đội cứu hộ, nên không có điểm dừng chờ duyệt trong đồ thị và không đi
qua cổng chính sách nghiệp vụ. Các hành động dưới đây là hành động vận hành của nhóm, có hậu quả với kho mã hoặc buổi demo.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Gộp mã vào nhánh chính hoặc nhánh tích hợp | một thành viên khác duyệt; mọi bước CI bắt buộc phải qua | quy tắc bảo vệ nhánh | Không áp dụng (cổng chất lượng khi gộp mã của hiến pháp) | lịch sử yêu cầu gộp mã và lượt CI |
| Miễn một gói khỏi nhóm "cấm" hoặc "cần xem" | trưởng nhóm (Vai A) | duyệt trong yêu cầu gộp mã thêm ngoại lệ | Không áp dụng (ADR-0007) | dòng trong mục phụ thuộc của khai báo AI |
| Đặt lại trạng thái phiên demo | người điều khiển demo (`quan_tri`) | lệnh đòi cờ xác nhận rõ | Không áp dụng | biên bản lưu trữ phiên kèm mã băm từng tệp |
| Mang gói demo ra khỏi máy chuẩn bị (USB) | Vai E chuẩn bị; Vai A được báo | kiểm mã băm (GĐ0) hoặc lệnh kiểm gói (GĐ1) trước khi chép | Không áp dụng | danh sách mã băm hoặc bảng kê gói |
| Đổi cài đặt bảo vệ nhánh | trưởng nhóm (Vai A) | không có (quyền quản trị kho) | Không áp dụng | nhật ký kiểm toán của kho; danh sách bước bắt buộc trong kho |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Gói không bật ONLINE. Muốn bật thì người vận hành đặt khóa ở tệp biến môi trường cục bộ của máy (không nằm trong gói, không nằm trong kho, không có trong CI). CI không bao giờ chạy ONLINE | nhãn chế độ ONLINE trên thanh trạng thái; nhãn nguồn `live` cho kết quả trực tuyến |
| DEGRADED | Như ONLINE nhưng qua mạng yếu; gói vẫn đủ để chạy tiếp khi mất hẳn mạng | DEGRADED; `live`, `cached` hoặc `rules` |
| OFFLINE | Mặc định của gói và của CI. Mọi thứ cần cho bàn trực có trong gói; không lệnh nào kéo từ mạng; mô hình cục bộ chạy trong gói, thiếu mô hình thì dùng bộ đệm và bộ quy tắc | OFFLINE luôn hiện; `cached`, `live` (mô hình cục bộ) hoặc `rules` trên từng kết quả |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Văn bản tin và số liên lạc trong trạng thái phiên của máy demo (nhật ký, kho liên lạc) | Có (dữ liệu demo là tổng hợp nhưng xử lý như thật) | vùng trạng thái của máy chủ trên máy demo; khi đặt lại thì chuyển vào thư mục lưu trữ trên cùng máy | bàn trực, đội được giao; quản trị viên máy | Không; không bao giờ vào gói, USB hay kết quả CI |
| Khóa dịch vụ trực tuyến (mô hình đám mây, bản đồ và địa chỉ trong nước) | Không (là bí mật) | tệp biến môi trường cục bộ, không commit | người vận hành máy | Không; quét bí mật chặn |
| Mật khẩu CSDL thí điểm | Không (là bí mật) | tệp biến môi trường cục bộ hoặc biến bí mật của CI | quản trị viên | Không |
| Kịch bản S1 và bộ đệm kết quả mô hình của S1 | Không (tổng hợp, số 0900000xxx) | gói demo | nhóm, giám khảo | Có (USB), được phép |
| Kết quả CI (chỉ số phát lại S1, ảnh chụp kiểm thử trình duyệt) | Không (chỉ dữ liệu tổng hợp) | dịch vụ CI | nhóm | Có, chỉ dữ liệu tổng hợp |
| Nhật ký vận hành của dịch vụ trên máy demo | Có thể (nếu ghi văn bản tin) | trên máy demo | quản trị viên | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên máy sạch, thời gian từ lúc gõ lệnh khởi động tới khi bàn trực mở được ≤ 10 phút và số yêu cầu ra
  Internet trong lúc khởi động và mở bàn trực bằng 0 `[Mục tiêu]`.
- **SC-002**: Diễn tập trên laptop demo trước 16:00 ngày 11/12/2026 đạt 3/3 lượt đầu–cuối liên tiếp không lỗi, và kiểm thử
  lát cắt đạt 3/3 lượt ở mỗi lượt CI `[Mục tiêu]`.
- **SC-003**: 100% yêu cầu gộp vào nhánh được bảo vệ đi qua đủ bước bắt buộc `[Mục tiêu]`; số phụ thuộc sản phẩm nhóm cấm
  bằng 0 [Đã đo: bộ kiểm giấy phép ngày 10/12/2026, 64 gói của máy chủ, 0 bị cấm, 2 cần xem].
- **SC-004**: Một lượt CI đủ bước bắt buộc xong trong ≤ 10 phút `[Mục tiêu]` [Đã đo: lượt CI ngày 10/12/2026 của yêu cầu
  gộp #5: kiểm mã và kiểm thử máy chủ 40 giây, giấy phép 19 giây, giao diện 37 giây, quét bí mật 6 giây].
- **SC-005**: Lệnh đặt lại giữa hai lượt xong trong ≤ 1 phút, không cần Internet, và không làm mất mô hình `[Mục tiêu]`.
- **SC-006**: Gói demo vừa một USB 32 GB và không chứa tệp bí mật hay trạng thái máy chuẩn bị nào `[Mục tiêu]`.

## Phụ thuộc

- F03 — Đồ thị điều phối có điểm khôi phục: chạy trong máy chủ được đóng gói; điểm khôi phục bền ở GĐ1 quyết định vùng
  trạng thái cần lưu trữ khi đặt lại (spec chính là PR #7; chỉ tham chiếu, không đặc tả lại).
- F12 — Bàn trực xã: tệp nền bản đồ và phông nhãn (việc tải nền thuộc F12), khóa khung nhìn trong địa bàn, điểm báo tình
  trạng nền, kiểm thử trình duyệt và job chạy nó trong CI (GĐ1; kế hoạch của F12 dùng máy chủ giả lập trong CI).
- F02 — Nhật ký quyết định: định dạng kho lưu bền; lệnh đặt lại lưu trữ chứ không xóa, theo quy trình "lưu trữ kho cũ
  rồi bắt đầu chuỗi mới" của F02.
- F04 — Trình phát lại: từ chối phát trên kho đã dùng (kịch bản "phát trên kho đã dùng" của spec F04); F27 cung cấp lệnh đặt lại ở mức tệp, dừng máy chủ, cho GĐ0
  và cho máy chạy gói có lưu bền nhật ký (khởi động lại máy chủ không làm sạch nhật ký). Lệnh "phiên diễn tập mới" trong ứng
  dụng, không cần khởi động lại (kịch bản GĐ1 của spec F04), thuộc F04; khi có lệnh đó, lệnh đặt lại của F27 vẫn giữ cho trường hợp phải
  dừng máy chủ, không làm lại phần của F04.
- F07 — Trích xuất có bộ đệm: làm nóng bộ đệm cho S1 với đúng mô hình trong gói.
- F01, F11, F13, F14 — ba lỗi an toàn phải sửa trước 16:00 11/12; kiểm thử lát cắt (AC-F27-12) là cổng tích hợp phát hiện
  chúng.
- F15, F17 — thẻ nhiệm vụ, báo cáo nhanh và CAP trong lát cắt (PR #8, PR #9; báo cáo nhanh bỏ sót sự vụ
  `ESCALATED` khỏi dòng "P1 chưa có đội" do PR #9 sửa).
- F19 — Chế độ vận hành (PR #10): nhãn chế độ; gói mặc định OFFLINE.
- F24 — Bộ khung đánh giá: bộ ca và bộ chấm cho bước đánh giá của CI (GĐ1).
- F25 — Quan sát và truy vết: chọn dịch vụ truy vết và nội dung vết (GĐ1).
- F26 — Xác thực và phân quyền (PR #11): tài khoản demo dùng trong lát cắt.
- F28 — Gói minh bạch: bảng giấy phép phụ thuộc và khai báo AI (lỗi ghi sai điểm khôi phục trong khai báo AI thuộc F28).
- F05, F16 — kênh tiếp nhận và phản hồi người dân (Tiến đang làm, chưa có trên kho chung): biểu mẫu dùng cho tin thực địa.
- Nhánh tích hợp bản đồ (đang làm — nhánh tích hợp bản đồ, tên nhánh ở plan.md): luật quét khóa dịch vụ bản đồ trong nước, tệp mẫu biến môi
  trường, cổng địa lý chỉ chạy ở ONLINE; F27 không làm lại phần này.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Ảnh cài đặt cho nút biên xã và chạy trên phần cứng tại xã (GĐ2+, F34).
- Triển khai lên máy chủ thật hoặc đám mây, tên miền, chứng chỉ bảo mật đường truyền, tự cập nhật; triển khai tự động
  sau khi gộp mã.
- Nội dung kiểm thử trình duyệt (F12), bộ ca đánh giá và bộ chấm (F24), nội dung vết (F25), kho lưu bền của nhật ký và
  của đồ thị điều phối (F02, F03), khóa khung nhìn bản đồ (F12).
- Cổng địa lý trực tuyến và luật quét khóa của nó (đang làm — nhánh tích hợp bản đồ, tên nhánh ở plan.md).
- Ký số ảnh dịch vụ và danh mục thành phần phần mềm có chữ ký (GĐ2+).
- Bảng giấy phép phụ thuộc đầy đủ cho hồ sơ tuân thủ (F28); F27 chỉ chạy bước kiểm tự động.
- Lệnh "phiên diễn tập mới" trong ứng dụng, không dừng máy chủ (kịch bản GĐ1 của spec F04); ma trận thời gian di chuyển (F23).

## Giả định (Assumptions)

- Laptop demo và máy dự phòng đã cài sẵn trình chạy vùng chứa; nếu laptop demo không có, đường demo GĐ0 là chạy trực
  tiếp theo hướng dẫn lệnh của kho, còn gói dùng cho máy dự phòng.
- Máy chuẩn bị có Internet vào tối 10/12 để dựng ảnh, kéo ảnh mô hình, kéo mô hình và tải nền bản đồ.
- USB ≥ 32 GB; dung lượng thật của gói ghi vào biên bản sau khi dựng.
- Mô hình cục bộ đóng gói là mô hình máy chủ đang cấu hình (máy dev hiện dùng mô hình nhỏ); đổi sang mô hình demo lớn hơn
  là câu hỏi cho trưởng nhóm (xem danh sách câu hỏi mở).
- Dữ liệu trong gói chỉ là dữ liệu tổng hợp; số điện thoại chỉ dạng 0900000xxx.
- Kho hiện chạy trong bộ nhớ ở GĐ0 (ADR-0005); nhật ký có thể được lưu bền trên máy demo theo cấu hình của F02.
- Tên sản phẩm chưa chốt; mọi chỗ ghi "[Tên dự án]".

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đọc mã và kiểm thử ở nhánh `docs/speckit-specs` (mã `backend/`, `web/`, `infra/` giống hệt f79e2cc; riêng
`.github/workflows/ci.yml` có thêm job `specs` sau f79e2cc nên số dòng theo bản trên nhánh). Docker không chạy trên máy
đối chiếu nên không dựng thử được ảnh; các kết luận về ảnh dựa trên đọc `backend/Dockerfile`, `web/Dockerfile`,
`infra/docker-compose.yml`. Trạng thái CI lấy từ lượt 48367108507 của PR #5 (4/4 job qua: backend, giấy phép, giao diện, quét
bí mật; job `specs` chưa có trong lượt đó). Chưa nhánh nào được bảo vệ: `gh api …/branches/<nhánh>/protection` trả 404
"Branch not protected" cho `main`, `du-an/mo-ta-va-harness` và `feat/khung-du-an`, và kho không có ruleset.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F27-01 | Chưa | — (không có gói ngoại tuyến; `backend/Dockerfile:5` và `web/Dockerfile:21-24` cần Internet khi dựng; ảnh Ollama thẻ `latest`; `web/public/tiles/` chỉ có README) | T015, T016, T017 |
| AC-F27-02 | Một phần | `.github/workflows/ci.yml:19-46` (ruff, pyright, pytest, phát lại S1), `.github/workflows/ci.yml:48-69` (giấy phép Python và Node); `backend/tests/test_check_licenses.py::test_classify` (GPL, AGPL, NC, Elastic xếp cấm); `tools/check_licenses.py:110-123` (thoát mã 1 khi có gói cấm, chưa có kiểm thử); nhánh `main` chưa bắt buộc CI; lỗi đã biết: `.github/workflows/ci.yml:41-42` chuyển `cuunan-replay` qua `tee` trong shell mặc định của bước (`bash -e`, không `pipefail`) nên lệnh phát lại thoát 1 khi có lỗi phát lại (`backend/src/cuunan/replay/cli.py:59`) mà bước vẫn xanh | T020, T021, T022 |
| AC-F27-03 | Một phần | `backend/tests/test_center_flow.py::test_full_rescue_flow` (một lượt tiếp nhận → điều động → đội trên hai tin); `backend/tests/test_replay.py::test_s1_scenario_safety_bar` (S1 một lượt, không qua điều động); `.github/workflows/ci.yml:41-42` (phát lại S1 trong CI); phiên đối chiếu độc lập chạy lệnh phát lại 3 lần đều qua nhưng không có bước điều động, không có bàn trực | T030, T033 |
| AC-F27-04 | Một phần | Cập nhật 25/12 (Claude, Minh chưa rà): tệp khởi động mặc định không còn biến bắt buộc, CSDL thí điểm ở tệp riêng, mọi cổng ở 127.0.0.1: `backend/tests/test_infra_config.py::test_default_start_needs_no_secret`, `backend/tests/test_infra_config.py::test_ports_bound_to_loopback`; chưa khởi động thử trên máy sạch có Docker Desktop | T017 |
| AC-F27-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_llm_cache.py::test_post_message_survives_unwritable_cache`, `backend/tests/test_llm_cache.py::test_cache_seeds_from_readonly_copy`, `backend/tests/test_extraction_service.py::test_live_then_cached`; `backend/Dockerfile` đặt bộ đệm ở `/state/cache` | — |
| AC-F27-06 | Một phần | `web/src/app/basemap-status/route.ts:16-22` (điểm báo có nền, có nhãn); `web/e2e/smoke.spec.ts:25-36` (chặn và đếm yêu cầu ra ngoài); `infra/docker-compose.yml:29-40` (dịch vụ web không gắn `public/tiles` hay `public/basemaps-assets`, mà cả hai bị loại khỏi ảnh); `web/public/tiles/README.md` (chưa có tệp nền) | T010, T013, T016 |
| AC-F27-07 | Một phần | `backend/tests/test_center_flow.py::test_full_rescue_flow` (tin không dấu với tên huyện cũ Tây Hòa được gộp đúng, ngoài gói); `web/e2e/smoke.spec.ts:38-50` (gửi tin tổng hợp, kiểm nhãn chế độ); chưa có kiểm thử tin thực địa sau lượt phát S1 ở OFFLINE | T012, T017 |
| AC-F27-08 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_check_licenses.py::test_main_exit_code_node_forbidden`, `backend/tests/test_check_licenses.py::test_main_ok_and_review`, `backend/tests/test_check_licenses.py::test_classify` | — |
| AC-F27-09 | Một phần | Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): danh sách bảy bước và quy tắc để nhập vào GitHub: `backend/tests/test_infra_config.py::test_required_checks_match_ci_jobs`, `backend/tests/test_infra_config.py::test_ruleset_requires_the_listed_checks`, `backend/tests/test_infra_config.py::test_required_jobs_always_report_a_real_result`; GitHub chưa bật bảo vệ cho nhánh nào, chỉ quản trị kho bật được | T022, T054 |
| AC-F27-10 | Đạt | Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): `backend/tests/test_infra_config.py::test_secret_scan_uses_repo_config`, `backend/tests/test_infra_config.py::test_goong_key_in_env_example_turns_the_scan_red`; [lượt CI đỏ](https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/actions/runs/52895161961) trên nhánh nháp có khóa giả, đúng một phát hiện, luật `goong-api-key-env`, tệp `backend/env.example`; nhánh đã xóa | — |
| AC-F27-11 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_reset_state.py::test_reset_archives_session_and_keeps_cache`, `backend/tests/test_reset_state.py::test_reset_requires_confirmation`; đã chạy thật trên máy chủ OFFLINE rồi mở lại (`docs/HUIT-SSIIC-2026/11-runbook-chung-ket.md` mục 10) | — |
| AC-F27-12 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_e2e_slice.py::test_gd0_slice_three_consecutive_runs`, `backend/tests/test_e2e_slice.py::test_gd0_slice_no_p1_stuck` (ba lượt trên laptop rút mạng là AC-F27-03, T033) | — |
| AC-F27-13 | Đạt | `backend/tests/test_offline_bundle.py` (thiếu, lệch, sai mô hình, ảnh không ghim, gói chỉ quy tắc); `backend/tests/test_offline_start.py::test_one_changed_byte_stops_and_names_the_file` (start.sh dừng, nêu tên tệp, chưa nạp và chưa bật gì, có hay không có Python); `backend/tests/test_offline_start.py::test_wrong_image_pin_stops` (docker giả); F23 chưa sinh ma trận thời gian nên gói chưa có tệp đó | — |
| AC-F27-14 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_offline_bundle.py::test_secret_and_state_files_rejected`, `backend/tests/test_offline_bundle.py::test_real_looking_phone_rejected` | — |
| AC-F27-15 | Một phần | Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): `backend/tests/test_infra_config.py::test_images_pinned_by_digest`, `backend/tests/test_infra_config.py::test_image_license_table_complete`, `backend/tests/test_infra_config.py::test_image_license_review_is_complete`; bảng ở `infra/README.md` chờ Vai A duyệt | T045 |
| AC-F27-16 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): job `eval` ở `.github/workflows/ci.yml` chạy `eval/promptfooconfig.ci.yaml`, tự bỏ bước nặng khi yêu cầu gộp không đụng trích xuất hay `eval/`; mã thoát khác 0 khi một ca sai và lượt CI đầu theo ghi chép của T051, T053 (lần này không chạy lại); `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` | — |
| AC-F27-17 | Một phần | Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): job `e2e` chạy Playwright với máy chủ giả và đỏ khi có ca bị bỏ qua: `backend/tests/test_infra_config.py::test_e2e_job_turns_red_when_tests_are_skipped`; đã có trong danh sách bắt buộc, chờ bật trên GitHub | T054 |
| AC-F27-18 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_check_licenses.py::test_classify_boost_and_free_text` | — |
| AC-F27-19 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_infra_config.py::test_observability_profile_local_and_licensed`; hồ sơ nằm ở tệp riêng `infra/docker-compose.observability.yml`, lần nhận vết thử trên Docker ngày 11/12 ghi ở T062 | — |
| AC-F27-20 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_f27_pilot_db.py::test_schema_applies_on_real_db`, `backend/tests/test_f27_pilot_db.py::test_audit_log_rejects_update_on_real_db`, `backend/tests/test_f27_pilot_db.py::test_assignment_requires_approval_on_real_db` chạy ở job `pilot-db-schema` của `.github/workflows/ci.yml` (trên máy không có CSDL thì bỏ qua) | — |
