# F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

<!--
  Spec của F12 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/012-operator-console
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F12
**Mô-đun**: M3 (Bàn Điều hành đa cấp)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: L
**Vai phụ trách**: Vai D (giao diện bàn trực và bản đồ); phối hợp Vai B (điểm đọc, luồng sự kiện, phần nối lại ở giao diện), Vai E (nền bản đồ ngoại tuyến, kiểm thử trình duyệt, diễn tập rút mạng), Vai A (chốt hàng rà soát hộ, pháp lý nền bản đồ)
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/012-operator-console/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F12); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, VII, VIII, XII); `docs/kien-truc/README.md` mục 2 và 5; ADR-0006 (chạy ngoại tuyến, nhãn nguồn); bản idea thống nhất #13 (mục 6.1, 6.2, 6.3, 6.5, 8, 9, 10); báo cáo dự án mục 4.3 và 13

## Tóm tắt

F12 là màn hình chính của cán bộ trực xã (`truc_xa`) và người chỉ huy (`chi_huy`). Màn hình có ba vùng. Vùng thứ
nhất là hàng đợi sự vụ xếp theo P1 → chờ người duyệt → P2 → P3. Vùng thứ hai là bản đồ chạy được khi không có mạng,
có vùng ngập, sự vụ và đội. Vùng thứ ba là bảng bằng chứng của sự vụ đang chọn. Giám khảo xem cùng màn hình để thấy
"AI đề xuất, con người quyết định, hệ thống chứng minh". F12 chỉ đọc và hiển thị. Mọi thao tác của người trên sự vụ
(duyệt, đổi mức, gọi lại, ghim vị trí) thuộc F13; phê duyệt điều động thuộc F14.

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12): ba vùng, cập nhật trực tiếp, nhãn nguồn và nhãn chế độ đã
chạy. Việc còn lại là các chỗ hở thấy khi đối chiếu mã:

- chưa có tệp nền bản đồ ngoại tuyến nên bản đồ chỉ là lưới trơn, và khung nhìn chưa có giới hạn;
- 49 sự vụ của kịch bản S1 chồng lên 15 điểm mà chưa gom cụm, và vòng bất định vẽ nhỏ hơn thực tế;
- luồng cập nhật không tự phục hồi khi máy chủ khởi động lại;
- bảng bằng chứng chưa có tin gốc và chưa chỉ ra bằng chứng nào được lý do trích;
- chưa có bộ đếm "tin vào / sự vụ";
- nhãn "P1 quá hạn chưa có đội" không được gỡ khi sự vụ đã có đội;
- bốn tiêu chí của danh mục chưa có kiểm thử tự động đầy đủ.

GĐ1 (Chung kết 08/01/2027) thêm:

- lọc nhiều xã;
- hàng rà soát hộ chưa rõ tình trạng và ô độ phủ (#13 mục 6.1, đang chờ quyết);
- thẻ chuyển giao đến đúng nơi (#13 mục 6.5);
- phần hiển thị làm sau khi tính năng nguồn xong: nhãn trạng thái địa chỉ trên bảng chi tiết (#13 mục 10) gồm cờ
  "ngoài địa bàn" của F08 và vị trí ứng viên (đang làm — nhánh tích hợp bản đồ, tên nhánh ghi ở mục Hiện trạng), lớp
  ngập thật của F10.

## Clarifications

### Phiên 2026-12-10

- H: "Giao diện cập nhật trong ≤ 2 giây" (AC-F12-01) tính từ lúc nào tới lúc nào, đo ở đâu? → Đ: Tính từ lúc máy chủ
  đã ghi thay đổi trạng thái và trả kết quả cho lệnh hoặc tin gây ra thay đổi, tới lúc dòng hàng đợi hoặc bảng chi
  tiết tương ứng hiện trên màn hình bàn trực. Đo bằng kiểm thử trình duyệt tự động trên laptop demo ở chế độ OFFLINE,
  máy chủ và trình duyệt cùng một máy, trích xuất bằng bộ quy tắc. Thời gian mô hình ngôn ngữ chạy không tính vào ngưỡng
  này: tốc độ mô hình thuộc F07, việc máy chủ đứng khi chờ mô hình thuộc F03. Căn cứ: danh mục F12 (cập nhật qua luồng
  sự kiện đẩy), ADR-0006 (demo chạy cục bộ).
- H: Bộ đếm "tin vào / sự vụ" đếm những gì? → Đ: "Tin vào" là mọi tin máy chủ đã nhận từ đầu phiên chạy, mọi kênh,
  kể cả tin đã gộp, tin trùng và tin đang chờ người xem. "Sự vụ" là mọi sự vụ đã tạo, kèm số sự vụ đang mở (chưa
  `RESOLVED`, chưa `REJECTED`). Mục đích là cho người trực và giám khảo thấy việc gộp trùng đang làm việc: nhiều tin,
  ít sự vụ. Căn cứ: mô tả F12 ở danh mục mục 3; báo cáo mục 4.3 (một hàng đợi sự vụ thay cho đọc từng tin).
- H: Bản đồ khóa trong khung nào, và sự vụ có tọa độ nằm ngoài khung hiển thị ra sao? → Đ: Khung khóa là khung của
  địa bàn vận hành được cấu hình. Ở GĐ0 đó là khung Đông Đắk Lắk của kịch bản S1, trùng khung cắt nền bản đồ ngoại
  tuyến, nới một lề nhỏ; không cho thu nhỏ quá mức nhìn trọn khung. Sự vụ có tọa độ ngoài khung không được vẽ, bản đồ
  không tự bay tới; sự vụ đó được đếm vào nhóm "chưa có vị trí dùng được" và vẫn có mặt ở hàng đợi. Việc đưa sự vụ đó
  về `NEED_INFO` và hỏi lại người dân thuộc F08; việc chặn ghim ngoài địa bàn thuộc F13. Căn cứ: #13 mục 9
  (khóa khung nhìn trong Đắk Lắk; nền bản đồ mở có rủi ro hiển thị sai chủ quyền Hoàng Sa, Trường Sa; tọa độ ngoài
  địa bàn vẫn được giao đội).

### Phiên 2026-12-14

- H: Bản đồ bàn trực có khóa trong địa bàn không? → Đ: Không. Lâm Tiến (chủ F12) chốt: khung nhìn mở được ra cả nước,
  gồm trọn Hoàng Sa và Trường Sa. Câu này thay phần khóa khung của phiên 2026-12-10. Phần tọa độ ngoài địa bàn giữ
  nguyên: không vẽ, không tự bay tới, đếm vào "chưa có vị trí dùng được". Nền chi tiết chỉ có trong vùng chi tiết (tỉnh
  Đắk Lắk cộng lề); ngoài vùng đó chỉ vẽ ranh tỉnh và hai quần đảo từ dữ liệu của OCHA, Cục Thống kê, không dùng nền
  nước ngoài. Xác nhận pháp lý của nền bản đồ vẫn chờ Vai A.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F12-01 … AC-F12-04 là nguyên văn tiêu chí 1–4 của F12 ở `docs/FEATURES.md` mục 3. Chỉ tên công nghệ được thay bằng
lời nghiệp vụ: "kiểm thử trình duyệt tự động" thay cho tên công cụ kiểm thử, "luồng sự kiện đẩy" thay cho tên giao
thức. AC-F12-05 trở đi là kịch bản bổ sung từ phạm vi GĐ0 và GĐ1 của danh mục, từ bản idea #13 và từ các lỗi thấy khi
đối chiếu mã. Mọi tin, mã phiếu, tọa độ và số điện thoại trong kịch bản là dữ liệu tổng hợp.

### User Story 1 — Hàng đợi sự vụ cập nhật trực tiếp [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); giám khảo (chỉ xem)

Trong đêm lũ, tin đổ về từ nhiều kênh. Cán bộ trực nhìn một hàng đợi đã gộp: ca P1 ở trên cùng, rồi các ca hệ thống
không tự quyết, rồi P2, P3. Hàng đợi tự cập nhật khi có tin mới hay khi người khác vừa duyệt, không phải bấm tải lại.
Phía trên hàng đợi có bộ đếm cho thấy bao nhiêu tin đã vào và đã gộp thành bao nhiêu sự vụ. Nhãn "P1 quá hạn chưa có
đội" chỉ hiện khi đúng là chưa có đội. Khi máy chủ khởi động lại giữa buổi, bàn trực tự nối lại chứ không lặng lẽ
đứng yên.

**Vì sao ưu tiên này**: bản đồ và hàng đợi nằm trong năm thứ không bao giờ cắt khỏi GĐ0 (danh mục mục 2). Màn Diễn tập
đang hướng dẫn "khởi động lại máy chủ" để bắt đầu sạch, nên lỗi luồng không phục hồi sẽ lộ ngay trong demo.

**Kiểm thử độc lập**: gửi tin tổng hợp vào máy chủ chạy cục bộ rồi đo thời gian dòng mới hiện trên bàn trực; phát lại
kịch bản S1 để có cảnh báo P1 quá hạn rồi duyệt điều động; khởi động lại máy chủ rồi gửi tin mới. Không cần bản đồ.

**Kịch bản chấp nhận**:

1. **AC-F12-01** — **Given** một sự vụ đổi trạng thái ở máy chủ, **When** luồng sự kiện đẩy phát sự kiện, **Then** giao diện cập nhật trong ≤ 2 giây [Mục tiêu].
2. **AC-F12-08** — **Given** một sự vụ P1 có độ tin cậy 0,2 và một sự vụ P2 có độ tin cậy 0,9 với U cao hơn, **When** hàng đợi hiển thị, **Then** sự vụ P1 vẫn đứng trước sự vụ P2; độ tin cậy không làm sự vụ đổi vùng mức và không bộ lọc mặc định nào ẩn sự vụ vì độ tin cậy thấp.
3. **AC-F12-03** — **Given** hàng đợi có P1, P2, P3 và `CHO_NGUOI_DUYET`, **When** hiển thị, **Then** thứ tự là P1 → `CHO_NGUOI_DUYET` → P2 → P3, trong cùng mức sắp theo U giảm dần.
4. **AC-F12-05** — **Given** bàn trực đang mở và đã nhận sự kiện tới số thứ tự 300, **When** máy chủ khởi động lại (số thứ tự sự kiện bắt đầu lại từ đầu) rồi một tin mới được gửi vào, **Then** bàn trực tự nối lại, tải lại toàn bộ dữ liệu và hiện sự vụ của tin mới trong ≤ 10 giây [Mục tiêu] kể từ lúc máy chủ lên lại, không phải tải lại trang; trong lúc mất kết nối, thanh trạng thái không ghi "Cập nhật trực tiếp".
5. **AC-F12-06** — **Given** tin có dấu "Cứu với nước lên tới mái rồi, nhà ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa Phú Yên, có bà 85 tuổi nằm liệt" và tin không dấu viết tắt "Nha ba ngoai em o thon My Xuan, Hoa Thinh, Tay Hoa dang ket tren mai, ba 85 tuoi liet. Em o Sai Gon ko lien lac dc" của cùng một hộ đã được gộp vào một sự vụ, cùng tin "cứu với nước lên nhanh quá có em bé 2 tháng" thành sự vụ thứ hai, **When** bàn trực hiển thị trên máy chủ vừa khởi động, **Then** bộ đếm ở đầu hàng đợi ghi "3 tin vào · 2 sự vụ (2 đang mở)", và tăng trong ≤ 2 giây [Mục tiêu] khi có tin mới mà không phải tải lại trang.
6. **AC-F12-07** — **Given** bàn trực đã nhận cảnh báo "P1 quá hạn chưa có đội" cho một sự vụ P1, **When** người chỉ huy duyệt phương án và sự vụ chuyển sang `ASSIGNED`, **Then** trong ≤ 2 giây [Mục tiêu] nhãn "P1 quá hạn" biến mất khỏi dòng hàng đợi và bảng chi tiết, dải "n sự vụ P1 quá hạn chưa có đội" giảm một; sự vụ đang `ASSIGNED`, `EN_ROUTE` hoặc đã đóng không bao giờ được đếm là "chưa có đội".

---

### User Story 2 — Bảng bằng chứng của sự vụ đang chọn [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); giám khảo (chỉ xem)

Cán bộ chọn một sự vụ và thấy vì sao nó ở mức này. Bảng có nguyên văn các tin đã gộp (số điện thoại đã được che), địa
chỉ theo tên xã mới kèm tên cũ người dân dùng, lý do xếp mức với các bằng chứng được trích, phiên bản bộ luật và mô
hình, nhãn nguồn kết quả và nhãn chế độ vận hành. Người trực đọc tin gốc để tự đánh giá, không phải tin vào bản tóm
tắt của máy.

**Vì sao ưu tiên này**: "ưu tiên có lý do" là một trong năm thứ không bao giờ cắt. Giám khảo sẽ hỏi "vì sao ca này là
P1"; câu trả lời phải đọc được trên màn hình, kèm bằng chứng và nguồn.

**Kiểm thử độc lập**: tiếp nhận tin tổng hợp không dấu có tên đơn vị hành chính cũ, đọc chi tiết sự vụ qua điểm đọc
của máy chủ và trên bàn trực. Không cần bản đồ hay điều động.

**Kịch bản chấp nhận**:

4. **AC-F12-04** — **Given** cán bộ chọn một sự vụ, **When** mở bảng bằng chứng, **Then** thấy tin gốc, địa chỉ cũ và mới, lý do có trích bằng chứng, nhãn `cached`/`live` và nhãn chế độ vận hành.
5. **AC-F12-09** — **Given** sự vụ được tạo từ tin không dấu "Cuu voi nuoc len toi mai roi, nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, co ba 85 tuoi nam liet. SDT 0900000123" (tên đơn vị hành chính trước 1/7/2025), **When** cán bộ mở bảng bằng chứng, **Then** thấy nguyên văn tin với số điện thoại đã thay bằng "[SĐT]", tên xã mới và tỉnh mới cùng dòng "Tên cũ người dân dùng: …", nhãn độ phân giải vị trí, và không chỗ nào trên bảng hiện chuỗi "0900000123".
6. **AC-F12-10** — **Given** sự vụ P1 có ba bằng chứng, trong đó quyết định xếp mức trích hai, **When** mở bảng bằng chứng, **Then** đúng hai bằng chứng mang dấu "được trích trong lý do", và cạnh lý do có phiên bản bộ luật cùng phiên bản mô hình của chính quyết định đó.
7. **AC-F12-11** — **Given** tin gửi vào có số 0900000123, **When** bàn trực đọc chi tiết sự vụ từ máy chủ, **Then** nội dung chi tiết trả về không chứa chuỗi "0900000123".

---

### User Story 3 — Bản đồ ngoại tuyến, mở ra cả nước, trung thực về vị trí [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`); người điều khiển demo; giám khảo (chỉ xem)

Bản đồ cho người trực thấy sự vụ nằm ở đâu so với vùng ngập và đội. Nền bản đồ và mọi lớp phục vụ từ chính máy demo,
nên vẫn hiện khi rút mạng. Khung nhìn mở được ra cả nước, luôn có Hoàng Sa và Trường Sa; nền bản đồ mở chỉ hiện trong vùng chi tiết và
không bao giờ vẽ ranh giới quốc gia, ranh giới biển hay địa danh đảo của nó. Sự vụ chồng nhau ở tâm xã được gom thành cụm có số đếm. Vị trí ước lượng có vòng bất định
đúng cỡ, để không ai tưởng một điểm tâm xã là vị trí chính xác của một nhà. Lớp dữ liệu tổng hợp ghi rõ là tổng hợp.

**Vì sao ưu tiên này**: bản đồ nằm trong năm thứ không bao giờ cắt; #13 mục 9 xếp nền bản đồ, khung nhìn và gom
cụm vào việc phải xong trước đóng băng mã. Bản đồ chỉ có lưới trơn, hay bản đồ hiện sai chủ quyền, là rủi ro uy tín
lớn nhất của phần trình diễn.

**Kiểm thử độc lập**: mở bàn trực với máy chủ chạy cục bộ và mạng ngoài bị chặn, phát lại kịch bản S1, rồi đọc các
lớp và đối tượng đang vẽ trên bản đồ. Không cần điều động.

**Kịch bản chấp nhận**:

2. **AC-F12-02** — **Given** máy không có mạng, **When** mở bàn trực, **Then** nền bản đồ, lớp ngập và biểu tượng sự vụ vẫn hiển thị, và kiểm thử trình duyệt tự động chặn mạng ngoài không ghi nhận yêu cầu nào ra Internet.
3. **AC-F12-12** — **Given** bàn trực mở ở địa bàn Đông Đắk Lắk, **When** người dùng thu nhỏ hết mức, hoặc phóng to rồi kéo bản đồ ra biển hay sang tỉnh khác, **Then** khung nhìn dừng ở khung cả nước, thu nhỏ hết mức thì thấy trọn Việt Nam gồm Hoàng Sa và Trường Sa; ở mọi mức phóng, quần đảo nào nằm trong khung nhìn thì đều có hình và nhãn tiếng Việt; ngoài vùng chi tiết không hiện nền nước ngoài; bản đồ không vẽ đường ranh giới quốc gia, ranh giới biển, nhãn tên biển hay địa danh đảo của nền đó; và nút đưa về địa bàn luôn có sẵn.
4. **AC-F12-13** — **Given** 49 sự vụ có tọa độ nằm trên 15 điểm khác nhau, trong đó một điểm có 9 sự vụ (như khi phát lại S1), **When** bản đồ hiện ở mức nhìn trọn địa bàn, **Then** các sự vụ chồng nhau hiện thành cụm ghi số lượng, mang màu của mức cao nhất trong cụm; tổng các số đếm và chấm lẻ bằng 49; bấm vào cụm 9 sự vụ cùng một điểm thì mở danh sách 9 mã phiếu để chọn.
5. **AC-F12-14** — **Given** một sự vụ từ tin "nha so 12 thon 3 xa Hoa Thinh, nuoc ngap" có độ phân giải "số nhà" nhưng tọa độ là tâm xã, và một sự vụ có tọa độ do người trực ghim, **When** bản đồ vẽ hai sự vụ, **Then** sự vụ thứ nhất có vòng bất định đúng bằng uncertainty_m máy chủ gửi, cỡ cả xã (Hòa Thịnh 7119 m), và chú thích "vị trí ước lượng theo tâm xã"; sự vụ thứ hai có vòng đúng bằng uncertainty_m của điểm ghim (30 m); vòng trên bản đồ lệch không quá 5% so với số máy chủ.
6. **AC-F12-15** — **Given** sự vụ có tọa độ 21.0285, 105.8542 (Hà Nội) trong khi địa bàn vận hành là Đông Đắk Lắk, **When** bàn trực hiển thị, **Then** bản đồ không vẽ và không tự bay tới điểm đó, sự vụ được đếm vào "chưa có vị trí dùng được", và dòng hàng đợi của nó mang nhãn "thiếu vị trí".
7. **AC-F12-16** — **Given** lớp ngập đang dùng là dữ liệu tổng hợp, **When** bàn trực hiển thị lớp ngập và bằng chứng vùng ngập của một sự vụ, **Then** chú giải, ô thông tin khi rê chuột, dòng ghi nguồn của bản đồ và dòng nguồn của bằng chứng đều ghi "dữ liệu tổng hợp" bằng tiếng Việt.

---

### User Story 4 — Lọc nhiều xã [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) và cán bộ trực (`truc_xa`) phụ trách một cụm xã; giám khảo (chỉ xem)

Sau sắp xếp đơn vị hành chính, một xã mới gồm nhiều xã cũ, và một bàn trực có thể theo dõi vài xã lân cận. Người trực
chọn một hoặc nhiều xã; hàng đợi, bản đồ và bộ đếm chỉ còn sự vụ của các xã đó. Ô chọn xã nhận cả tên cũ không dấu và
gợi ý tên xã mới tương ứng.

**Vì sao ưu tiên này**: đây là phạm vi GĐ1 của danh mục ("Lọc nhiều xã"), cần có trước phạm vi xã trong phân quyền
(F26) và trung tâm tỉnh (F33). Mức Trung bình vì demo GĐ0 chỉ có một địa bàn.

**Kiểm thử độc lập**: dữ liệu giả lập có sự vụ ở ba xã; chọn hai xã rồi đối chiếu hàng đợi, bản đồ, bộ đếm.

**Kịch bản chấp nhận**:

1. **AC-F12-17** — **Given** hàng đợi có sự vụ ở ba xã, **When** người trực chọn hai xã trong bộ lọc, hoặc gõ tên cũ không dấu "hoa thinh" vào ô chọn xã, **Then** hàng đợi và bản đồ chỉ còn sự vụ của các xã đã chọn (tên cũ được gợi ý thành tên xã mới tương ứng), bộ đếm ghi số theo từng xã, sự vụ chưa gán được xã (ví dụ tin chỉ có tọa độ) vẫn hiện trong nhóm "Chưa rõ xã" chứ không bị ẩn, và lựa chọn được giữ khi tải lại trang.

---

### User Story 5 — Hàng rà soát hộ chưa rõ tình trạng và ô độ phủ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Người mất sóng không nhắn được tin. Bàn trực vì vậy có thêm một hàng riêng gồm các hộ trong vùng ngập mà xã chưa biết
tình trạng, lấy từ sổ trạng thái hộ (#13 mục 6.1). Hàng này không trộn với hàng đợi sự vụ và không tự sinh sự vụ P1;
người chỉ huy quyết định cử ai đi kiểm tra. Ô độ phủ cho biết xã đã rõ tình trạng bao nhiêu hộ trong vùng ngập. Quy
tắc: im lặng không được tính là an toàn. Nội dung story này **đang chờ quyết** ở #13 mục 11; giả định mặc định ghi ở
mục Giả định.

**Vì sao ưu tiên này**: story này trả lời câu hỏi "người không lên tiếng thì sao", điểm yếu lớn nhất của mọi hệ thống
chỉ đợi tin nhắn. Mức Trung bình vì nhóm chưa chốt phạm vi và chưa có sổ hộ thật.

**Kiểm thử độc lập**: sổ hộ tổng hợp có bốn hộ ở trạng thái khác nhau; đọc thứ tự hàng rà soát và ô độ phủ, rồi đổi
đồng hồ hệ thống để kiểm hết hạn.

**Kịch bản chấp nhận**:

1. **AC-F12-18** — **Given** sổ hộ tổng hợp có bốn hộ trong vùng ngập ở trạng thái "Chưa rõ" hoặc "Mất liên lạc": hộ A có người không tự di chuyển được, hộ B có người sống một mình, hộ C ở nhà một tầng, hộ D im lặng lâu nhất, **When** cán bộ mở thẻ "Rà soát hộ", **Then** thứ tự là A, B, C, D; hàng này tách riêng khỏi hàng đợi sự vụ, không hộ nào tự sinh sự vụ P1, và nút "Đề nghị cử người kiểm tra" chỉ tạo đề nghị chờ người chỉ huy quyết.
2. **AC-F12-19** — **Given** một hộ ở trạng thái "Ở lại, an toàn" đã quá 6 giờ [Mục tiêu] mà không có tin mới, **When** bàn trực làm mới, **Then** hộ chuyển sang "Mất liên lạc" và vào hàng rà soát; ô độ phủ ghi "Đã rõ X / Y hộ trong vùng ngập" đúng bằng phép đếm trên sổ hộ và đặt cạnh bộ đếm tin vào, sự vụ.

---

### User Story 6 — Thẻ chuyển giao đến đúng nơi [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Không phải nhu cầu nào cũng do đội cứu hộ của xã xử lý (#13 mục 6.5):

- cấp cứu y tế chuyển trạm y tế xã hoặc 115;
- cháy, sập nhà chuyển 114;
- an ninh chuyển 113;
- thiếu lương thực chuyển UBND xã và các đoàn thể.

Bảng chi tiết gợi ý nơi nhận theo loại nguy hiểm và dựng sẵn thẻ chuyển giao để cán bộ gọi. Hệ thống không tự gửi gì
ra ngoài; cán bộ bấm "Đã chuyển" và nhật ký ghi lại.

**Vì sao ưu tiên này**: thẻ chuyển giao giúp bàn trực không ôm ca ngoài thẩm quyền. Mức Thấp vì liên thông thật với
tổng đài khẩn cấp để GĐ2+ (F36), còn GĐ1 chỉ có thẻ và nhật ký.

**Kiểm thử độc lập**: tiếp nhận tin tổng hợp có nguy hiểm "cấp cứu y tế", mở chi tiết, bấm "Đã chuyển", đọc nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F12-20** — **Given** sự vụ có nguy hiểm "cấp cứu y tế" từ tin "ba e kho tho lam, can xe cap cuu gap o thon 2 Hoa Thinh", **When** cán bộ mở bảng chi tiết, **Then** bảng gợi ý "Trạm y tế xã; 115 nếu cần xe hoặc chuyển viện" và hiện thẻ chuyển giao gồm vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy kèm nút gọi; hệ thống không tự gửi gì; khi cán bộ bấm "Đã chuyển" kèm nơi nhận, nhật ký có đúng một bản ghi mang mã người đó và mức của sự vụ không đổi.

---

### User Story 7 — Thao tác nhanh bằng bàn phím, tiếp cận được, chịu tải đêm lũ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`), người chỉ huy (`chi_huy`)

Đêm lũ, cán bộ trực xử lý hàng trăm sự vụ liền tay trong nhiều giờ. Mỗi lần rời bàn phím để tìm chuột là chậm thêm và
mỏi thêm. Bàn trực đã có phím J/K (ca kế tiếp, ca trước), "/" (vào ô tìm), G (ghim vị trí) và Esc (hủy ghim), nhưng
chưa có kiểm thử và chưa có chỗ nào cho người dùng biết các phím này. Bàn trực cũng phải dùng được với người đọc màn
hình hay người phân biệt màu kém, và không được đơ khi kịch bản lớn của Chung kết (S3 bão Yagi, S4 ngập TP.HCM) đẩy
hàng nghìn sự vụ vào cùng lúc.

**Vì sao ưu tiên này**: hàng đợi đơ đúng lúc tin dồn về là hỏng đúng điều sản phẩm hứa: không để ca nào nằm chờ vì
không ai kịp đọc. Mức Trung bình vì S1 của Vòng Loại chỉ vài chục sự vụ; tải lớn chỉ có ở các kịch bản Chung kết.

**Kiểm thử độc lập**: kiểm thử trình duyệt với máy chủ giả lập: thao tác bằng phím, quét khả năng tiếp cận tự động,
nạp 2.000 sự vụ ở nhịp phát lại 60x rồi đo độ trễ tương tác.

**Kịch bản chấp nhận**:

1. **AC-F12-21** — **Given** bàn trực có dữ liệu và con trỏ không nằm trong ô nhập, **When** cán bộ bấm J hoặc K, **Then** ca kế tiếp hoặc ca trước theo đúng thứ tự đang hiển thị (kể cả khi đang lọc) được chọn và bảng bằng chứng đổi theo; bấm "/" thì con trỏ vào ô tìm; bấm Esc khi đang ghim thì hủy ghim; bấm "?" thì hiện bảng phím tắt bằng tiếng Việt, Esc đóng bảng và trả tiêu điểm về chỗ cũ; khi con trỏ ở ô nhập thì các phím này gõ chữ bình thường.
2. **AC-F12-22** — **Given** bàn trực có đủ P1, `CHO_NGUOI_DUYET`, P2, P3 và một ca P1 quá hạn, **When** chạy công cụ quét khả năng tiếp cận tự động trên cả ba vùng, **Then** không có vi phạm mức nghiêm trọng hoặc nặng; mỗi mức ưu tiên có nhãn chữ chứ không chỉ có màu, ở hàng đợi lẫn trên bản đồ; nhãn và ghim P1 trên bản đồ hiện ở mọi mức phóng to, không có ngưỡng mức phóng to nào (khớp quyết định A.1 của F41), và giữ cách vẽ nhãn trên canvas của PR #47 (lớp `inc-p1-tag`); hàng đợi là danh sách có tên đọc được; mọi nút và ô nhập tới được bằng phím Tab và có viền tiêu điểm nhìn thấy.
3. **AC-F12-23** — **Given** 2.000 sự vụ đang mở và máy chủ đẩy sự kiện ở nhịp tương đương phát lại 60x, **When** cán bộ cuộn hàng đợi, chọn ca bằng J/K và kéo bản đồ, **Then** độ trễ tương tác (INP) ≤ 200 ms và không tác vụ nào chặn luồng giao diện quá 200 ms `[Mục tiêu]`; mọi P1 vẫn đứng đầu hàng đợi, một ca P1 mới vẫn hiện trong ngưỡng của AC-F12-01, và bộ đếm khớp số của máy chủ.

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên đơn vị hành chính cũ**: bảng bằng chứng hiện nguyên văn và tên xã mới kèm "Tên cũ
  người dân dùng"; ô tìm trong hàng đợi bỏ dấu cả chuỗi gõ lẫn dữ liệu, nên "hoa thinh" tìm ra "Hòa Thịnh".
- **Máy chủ khởi động lại giữa buổi** (AC-F12-05): bàn trực phải nhận ra số thứ tự sự kiện đã bắt đầu lại và tải lại
  dữ liệu. Trong lúc chưa nối lại, nhãn kết nối ghi đúng là đang nối lại, không ghi "Cập nhật trực tiếp".
- **Máy chủ chậm vì đang chờ mô hình ngôn ngữ**: hiện tại một lời gọi mô hình giữ khóa của kho và làm luồng sự kiện
  đứng (lỗi đã ghi ở F03). Bàn trực phải báo trung thực ("Mất luồng, đang nối lại" hoặc "MẤT API"), không giả là đang
  cập nhật. Ngưỡng ≤ 2 giây chỉ áp cho đường trích xuất bằng bộ quy tắc (xem Clarifications).
- **Mất mạng ngoài**: không ảnh hưởng gì, vì mọi tài nguyên phục vụ từ máy demo (AC-F12-02).
- **Thiếu tệp nền bản đồ**: bản đồ dùng nền trơn có lưới, ghi rõ "Chưa có nền bản đồ ngoại tuyến"; sự vụ, đội và vùng
  ngập vẫn hiện. Kiểm thử của AC-F12-02 phải đỏ trong trường hợp này để danh sách chuẩn bị demo bắt được.
- **Thêm tệp nền khi máy chủ giao diện đang chạy bản phát hành**: phải khởi động lại máy chủ giao diện mới thấy nền.
- **Nhiều sự vụ cùng đúng một tọa độ** (tâm xã): phóng to không tách được cụm; bấm cụm mở danh sách mã phiếu (AC-F12-13).
- **Sự vụ chưa có tọa độ**: không vẽ; bản đồ báo số lượng; hàng đợi gắn "thiếu vị trí".
- **Tọa độ ngoài địa bàn** (AC-F12-15): không vẽ, không bay tới. Việc chuyển sự vụ sang `NEED_INFO` và hỏi lại thuộc F08.
- **Độ phân giải "số nhà" hay "thôn" mà tọa độ là tâm xã**: vòng bất định theo nguồn tọa độ, không theo nhãn độ phân
  giải (AC-F12-14).
- **Sự vụ P1 ở `ESCALATED` (dữ liệu cũ trước bản sửa của F01)**: vẫn tính là "P1 chưa có đội" trên bàn trực. Bàn trực
  và sitrep phải đếm cùng một tập; lỗi sitrep bỏ sót `ESCALATED` do F17 sửa (PR #9).
- **Sự vụ hệ thống từ chối tự quyết** (`CHO_NGUOI_DUYET`): đứng ngay sau P1 để không chìm (AC-F12-03).
- **Sự vụ chưa xếp mức**: đứng cuối hàng đợi với nhãn "Chưa xếp".
- **Phát lại kịch bản lần hai mà không làm sạch kho**: tin cộng dồn vào sự vụ cũ; lệnh làm sạch kho thuộc F04. Bộ đếm
  vẫn đếm đúng những gì có trong kho.
- **Lịch sử sự kiện vượt giới hạn lưu của máy chủ**: lần nối đầu không nhận lại được sự kiện quá cũ; bàn trực dựa vào
  lần tải lại hàng đợi, không dựa vào việc phát lại toàn bộ lịch sử.
- **Lớp ngập tổng hợp đặt quanh tâm xã tự sinh bằng chứng vùng ngập cho chính các sự vụ đó**: trọng số do F10 xử lý;
  F12 ghi rõ "dữ liệu tổng hợp" ở mọi chỗ lớp này xuất hiện (AC-F12-16).
- **Quyết định xếp mức trích mọi bằng chứng, hoặc trích mã không trỏ tới bằng chứng nào** (bộ xếp mức hiện làm vậy, xem
  Hiện trạng AC-F12-10): bảng chỉ đặt dấu "được trích trong lý do" lên bằng chứng có thật; mã không khớp bằng chứng nào
  bị bỏ qua, không hiện thành dòng lỗi. Việc trích đúng tập con thuộc F11.
- **Tin có số máy bàn hoặc họ tên**: cổng tiếp nhận hiện chỉ che số di động. Khi bảng chi tiết bắt đầu hiện nguyên văn
  tin (AC-F12-04), số máy bàn và họ tên trong tin sẽ hiện cho `truc_xa`, `chi_huy` trên máy cục bộ cho tới khi F06 che
  số máy bàn (GĐ1) và F18 che họ tên. Kịch bản S1 không có số máy bàn. Đây là giới hạn đã biết của FR-009, không phải
  ngoại lệ được chấp nhận lâu dài.
- **Lọc theo xã khi sự vụ chưa gán được xã** (tin chỉ có tọa độ, chưa có đa giác xã của F08): sự vụ hiện trong nhóm
  "Chưa rõ xã", không bị bộ lọc ẩn (AC-F12-17).
- **Màn hình hẹp hơn 1024 px**: ba vùng xếp dọc; bàn trực được thiết kế cho laptop từ 1366 px.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ0]: Bàn trực PHẢI nhận thay đổi của sự vụ qua luồng sự kiện đẩy và cập nhật hàng đợi, bản đồ và bảng
  chi tiết đang mở trong ≤ 2 giây [Mục tiêu] theo cách đo ở Clarifications (AC-F12-01).
- **FR-002** [GĐ0]: Bàn trực PHẢI hiển thị nền bản đồ, lớp ngập, sự vụ và đội từ tài nguyên phục vụ trên chính máy
  demo; KHÔNG ĐƯỢC phát sinh yêu cầu nào ra Internet khi mở bàn trực (AC-F12-02).
- **FR-003** [GĐ0]: Hàng đợi PHẢI xếp P1 → `CHO_NGUOI_DUYET` → P2 → P3 → chưa xếp mức; trong cùng mức xếp theo U giảm
  dần, cùng U thì giữ thứ tự tạo sự vụ; thứ tự PHẢI đúng sau mỗi lần nhận cập nhật trực tiếp (AC-F12-03).
- **FR-004** [GĐ0]: Bảng bằng chứng PHẢI có:
  - nguyên văn từng tin đã gộp, số điện thoại đã che;
  - địa chỉ theo tên mới kèm tên cũ người dân dùng, và độ phân giải vị trí;
  - lý do xếp mức, các bằng chứng kèm nguồn, và dấu "được trích trong lý do" trên bằng chứng được trích;
  - phiên bản bộ luật và phiên bản mô hình của quyết định;
  - nhãn nguồn `live`/`cached`/`rules` của từng kết quả trích xuất, và nhãn chế độ vận hành.

  Kịch bản: AC-F12-04, AC-F12-09, AC-F12-10.
- **FR-005** [GĐ0]: Khi máy chủ khởi động lại, bàn trực PHẢI tự nối lại luồng sự kiện, nhận ra số thứ tự đã bắt đầu
  lại và tải lại toàn bộ dữ liệu đang hiển thị mà không phải tải lại trang; KHÔNG ĐƯỢC hiện "Cập nhật trực tiếp" khi
  chưa nối lại (AC-F12-05).
- **FR-006** [GĐ0]: Bàn trực PHẢI có bộ đếm "tin vào · sự vụ" kèm số sự vụ đang mở, theo định nghĩa ở Clarifications,
  cập nhật trực tiếp (AC-F12-06).
- **FR-007** [GĐ0]: Nhãn và dải "P1 quá hạn chưa có đội" CHỈ được tính cho sự vụ P1 chưa có đội và chưa đóng; PHẢI gỡ
  khi sự vụ được giao đội, sang `EN_ROUTE` hoặc đóng (AC-F12-07).
- **FR-008** [GĐ0]: Độ tin cậy KHÔNG ĐƯỢC làm sự vụ đổi vùng mức trong hàng đợi; bàn trực KHÔNG ĐƯỢC có bộ lọc mặc định
  ẩn sự vụ vì độ tin cậy thấp (AC-F12-08).
- **FR-009** [GĐ0]: Dữ liệu máy chủ gửi cho bàn trực (danh sách, chi tiết, luồng sự kiện) KHÔNG ĐƯỢC chứa số điện thoại
  thô; bàn trực chỉ biết sự vụ "có liên lạc" hay không (AC-F12-11).
- **FR-010** [GĐ0]: Khung nhìn bản đồ PHẢI mở được ra cả nước, gồm trọn Hoàng Sa và Trường Sa, và dừng ở khung đó. Ở mọi
  mức phóng, quần đảo nằm trong khung nhìn PHẢI có hình và nhãn tiếng Việt. Ngoài vùng chi tiết, bản đồ KHÔNG ĐƯỢC hiện
  nền nước ngoài; ở mọi nơi KHÔNG ĐƯỢC vẽ ranh giới quốc gia, ranh giới biển, nhãn tên biển hay địa danh đảo lấy từ nền
  đó. Nút đưa về địa bàn PHẢI luôn có sẵn (AC-F12-12).
- **FR-011** [GĐ0]: Bản đồ PHẢI gom các sự vụ chồng nhau thành cụm có số đếm, màu theo mức cao nhất trong cụm; bấm cụm
  thì phóng to, hoặc mở danh sách mã phiếu khi các sự vụ trùng đúng một điểm (AC-F12-13).
- **FR-012** [GĐ0]: Vòng bất định PHẢI theo nguồn của tọa độ: tọa độ tâm xã dùng cỡ cấp xã, tọa độ người dân gửi hoặc
  người trực ghim dùng cỡ nhỏ. Từ GĐ1, cỡ vòng do máy chủ tính và gửi kèm vị trí (AC-F12-14). Giao diện không tự đặt cỡ cố định khi máy chủ đã gửi uncertainty_m (chốt 15/12/2026).
- **FR-013** [GĐ0]: Bản đồ KHÔNG ĐƯỢC vẽ hay tự bay tới tọa độ ngoài khung địa bàn; sự vụ đó PHẢI được đếm vào "chưa có
  vị trí dùng được" và vẫn có ở hàng đợi (AC-F12-15).
- **FR-014** [GĐ0]: Mọi lớp và bằng chứng lấy từ dữ liệu tổng hợp PHẢI ghi "dữ liệu tổng hợp" bằng tiếng Việt ở chú
  giải, ô thông tin, dòng ghi nguồn và bảng bằng chứng (AC-F12-16).
- **FR-015** [GĐ0]: Mọi chữ trên bàn trực, kể cả thông báo lỗi, PHẢI là tiếng Việt có dấu; mã trạng thái nghiệp vụ được
  giữ nguyên dạng mã (AC-F12-04, AC-F12-09).
- **FR-016** [GĐ0]: F12 KHÔNG ĐƯỢC tự tạo quyết định hay tác dụng phụ. Mọi nút ghi trên bàn trực gọi lệnh của F13, F14
  hoặc F15 ở máy chủ, và đi qua cổng chính sách của các tính năng đó (AC-F12-04).
- **FR-017** [GĐ1]: Bàn trực PHẢI cho chọn một hoặc nhiều xã, lọc đồng thời hàng đợi, bản đồ và bộ đếm; ô chọn xã nhận
  tên cũ không dấu và gợi ý tên xã mới. Bộ lọc KHÔNG ĐƯỢC ẩn sự vụ chưa gán được xã: các sự vụ này luôn hiện trong
  nhóm "Chưa rõ xã" (AC-F12-17).
- **FR-018** [GĐ1, chờ quyết]: Bàn trực PHẢI có hàng rà soát hộ riêng, xếp theo thứ tự của #13 mục 6.1, không trộn với
  hàng đợi sự vụ và không tự sinh sự vụ. Hộ hết hạn "an toàn" PHẢI chuyển sang "Mất liên lạc". Ô độ phủ bằng số hộ đã
  rõ chia số hộ trong vùng ngập (AC-F12-18, AC-F12-19).
- **FR-019** [GĐ1]: Bảng chi tiết PHẢI gợi ý nơi nhận theo loại nguy hiểm bằng bảng luật cố định và dựng thẻ chuyển
  giao có nút gọi. Khi cán bộ bấm "Đã chuyển", hệ thống PHẢI ghi đúng một bản ghi nhật ký mang mã người; hệ thống KHÔNG
  ĐƯỢC tự gửi (AC-F12-20).
- **FR-020** [GĐ1]: Bàn trực PHẢI có phím J/K (ca kế tiếp, ca trước theo thứ tự đang hiển thị), "/" (ô tìm), G (ghim
  vị trí ca đang chọn), Esc (hủy ghim, đóng bảng) và "?" (bảng phím tắt tiếng Việt). Phím tắt KHÔNG ĐƯỢC chạy khi con
  trỏ đang ở ô nhập (AC-F12-21).
- **FR-021** [GĐ1]: Bàn trực PHẢI đạt tương phản mức AA, có nhãn chữ cho mọi mức ưu tiên ở hàng đợi và trên bản đồ,
  dùng được hoàn toàn bằng bàn phím, và không có vi phạm khả năng tiếp cận mức nghiêm trọng hoặc nặng (AC-F12-22).
- **FR-022** [GĐ1]: Bàn trực PHẢI giữ độ trễ tương tác ở mục tiêu khi có 2.000 sự vụ mở và sự kiện đến dồn dập. Việc
  gộp các lần cập nhật để giữ độ mượt KHÔNG ĐƯỢC làm một ca P1 mới hiện chậm hơn ngưỡng của AC-F12-01, và KHÔNG ĐƯỢC
  làm sai thứ tự hay bộ đếm (AC-F12-23).

### Thực thể chính (Key Entities)

- **Dòng hàng đợi** (biểu diễn gọn của `Incident`), gồm:
  - mã sự vụ, mã phiếu, trạng thái, mức, U, C, A;
  - vị trí tóm tắt (kèm cỡ vòng bất định từ GĐ1), số người, nhóm dễ tổn thương, nguy hiểm;
  - số tin đã gộp, số nguồn độc lập, nhãn nguồn kết quả, đội được giao;
  - thời điểm tin đầu tiên và cập nhật cuối.
- **Chi tiết sự vụ**: dòng hàng đợi cộng thêm:
  - các tiêu chí của U, các `EvidenceItem`;
  - các tin đã gộp: nguyên văn đã che số, kênh, loại người gửi, nguồn kết quả, phiên bản mô hình;
  - mã bằng chứng được lý do trích, phiên bản bộ luật và mô hình, lý do của người duyệt;
  - các `DecisionLogEntry` của sự vụ, cờ đang chờ duyệt.
- **Sự kiện luồng**: số thứ tự, loại và dữ liệu kèm. Loại gồm: sự vụ cập nhật, phương án đề xuất, phương án đã quyết,
  tin tự động, cảnh báo, trình phát lại. Từ GĐ1 có thêm sự kiện chào phiên mang mã phiên máy chủ và số thứ tự cuối (mới).
- **Tình trạng hệ thống**: chế độ vận hành, nhà cung cấp mô hình, số tin vào (mới), số sự vụ, số bản ghi nhật ký và
  tình trạng chuỗi băm, đồng hồ hệ thống.
- **Trạng thái hộ** (mới, GĐ1, chờ quyết): hộ, trạng thái, nguồn, hạn hiệu lực, đặc điểm dùng để xếp hàng rà soát.
  Trạng thái là một trong: Chưa rõ, Đã sơ tán, Ở lại an toàn, Cần hỗ trợ, Mất liên lạc, Đã kiểm tra.
- **Thẻ chuyển giao** (mới, GĐ1): sự vụ, nơi nhận gợi ý, nơi nhận đã chọn, người ghi nhận, thời điểm.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Incident` (vai trò `VerifiedIncident`) | `incident_id`, `ticket_code`, `state`, `location`, `people_count`, `vulnerable`, `hazards`, `water_trend`, `report_ids`, `independent_sources`, `evidence`, `credibility`, `first_reported_at`, `last_update_at`, `triage`, `assigned_team_id` | Đã có ở F01; F12 chỉ đọc |
| Vào | `TriageDecision` | `category`, `urgency`, `credibility`, `actionability`, `criteria`, `abstained`, `rule_hits`, `rationale_vi`, `evidence_ids`, `ruleset_version`, `model_version`, `decided_by`, `override_reason` | `evidence_ids` khác rỗng và trỏ tới bằng chứng có thật (F11); P1 phải có luật tính mạng (F01) |
| Vào | `EvidenceItem` | `evidence_id`, `type`, `detail`, `source`, `at`, `callback_result`, `weight` | Đã có ở F10 |
| Vào | `ExtractedRequest` | `report_id`, `channel`, `received_at`, `sender_kind`, `people_count`, `vulnerable`, `hazards`, `says_already_safe`, `missing_fields`, `extraction_confidence`, `source`, `model_version`; chỉ cờ có hay không `contact_ref` | Đã có ở F07; bàn trực không nhận `contact_ref` |
| Vào | `RawMessage` | `text` (đã che số điện thoại), chỉ ở chi tiết sự vụ | Chỉ trả văn bản đã che; không trả `contact_ref` |
| Vào | `Location` | `lat`, `lon`, `resolution`, `confidence`, `commune_name`, `commune_code`, `province_name`, `old_admin_text`; cỡ vòng bất định là trường hiển thị do máy chủ tính từ GĐ1 (mới) | Cỡ vòng ≥ cỡ cấp xã khi tọa độ là tâm xã |
| Vào | `Team` | `team_id`, `name`, `mode`, `lat`, `lon`, `status`, `synthetic` | Đã có |
| Vào | `DecisionLogEntry` | `seq`, `at`, `actor_kind`, `actor_id`, `action`, `payload`, `hash`, `prev_hash` | Chuỗi băm kiểm ở F02 |
| Vào | Sự kiện luồng; sự kiện chào phiên từ GĐ1 (mới) | số thứ tự, loại, dữ liệu; mã phiên, số thứ tự cuối | Số thứ tự tăng ngặt trong một phiên chạy của máy chủ |
| Vào (GĐ1) | `HouseholdStatus` (mới) | hộ, trạng thái, nguồn, hạn hiệu lực, đặc điểm xếp hàng | Trạng thái "Ở lại, an toàn" phải có hạn; quá hạn thành "Mất liên lạc" |
| Ra (GĐ1) | `HandoverCard` (mới) của F14 và `DecisionLogEntry` | sự vụ, nơi nhận, mã người, thời điểm | Chỉ tác nhân là người; nơi nhận thuộc danh mục cố định |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Bàn trực chỉ đọc trạng thái và gom thành ba nhóm để lọc:

- "Chờ xử lý": `NEED_INFO`, `UNCONFIRMED`, `CONFIRMED`, `TRIAGED`, `REVIEW`, `STALE`, `BLOCKED`;
- "Điều động": `PROPOSED`, `ASSIGNED`, `EN_ROUTE`, `ESCALATED`;
- "Đã đóng": `RESOLVED`, `REJECTED`.

Mọi đổi trạng thái bấm từ bàn trực là lệnh của F13 (duyệt, gọi lại, ghim), F14 (phê duyệt điều động) hoặc F15 (đội
báo trạng thái), và đi qua hàm chuyển trạng thái của F01. Ở GĐ1, ghi nhận chuyển giao (AC-F12-20) và hàng rà soát hộ
(AC-F12-18) cũng không đổi trạng thái sự vụ.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG7 | Bàn trực chạy khi rút mạng: nền bản đồ, lớp ngập, sự vụ, đội và luồng sự kiện đều từ máy demo. Mỗi kết quả trích xuất mang nhãn `live`, `cached` hoặc `rules`; thanh trạng thái luôn có nhãn ONLINE, DEGRADED, OFFLINE (hoặc "MẤT API") | AC-F12-02, AC-F12-04 |
| AG2 | Thứ tự hàng đợi chỉ do mức (của quy tắc hoặc của người) và điểm U công khai quyết định; mô hình ngôn ngữ và độ tin cậy không đổi được thứ tự giữa các mức | AC-F12-03, AC-F12-08 |
| AG4 | Bàn trực hiện rõ mức "do người quyết" và lý do của người; F12 không có đường nào để hệ thống hạ P1 (lỗi tự hạ P1 khi xếp lại do F11 sửa) | AC-F12-04 |
| AG6 | Bàn trực không gửi yêu cầu nào ra Internet, nên không dữ liệu cá nhân nào rời máy qua giao diện; số điện thoại không có trong dữ liệu bàn trực nhận | AC-F12-02, AC-F12-11 |
| AG8 | Lớp và bằng chứng tổng hợp ghi "dữ liệu tổng hợp"; vị trí ước lượng có vòng bất định đúng cỡ; mọi ngưỡng thời gian trong spec gắn [Mục tiêu] | AC-F12-14, AC-F12-16 |
| I4 | Nhãn "P1 quá hạn chưa có đội" phản ánh đúng cảnh báo I4: hiện khi có cảnh báo, gỡ khi sự vụ đã có đội | AC-F12-07 |

Hiến pháp nguyên tắc XII (tiếng Việt trước) được giữ bằng FR-015 và các kịch bản dùng tin không dấu, viết tắt và tên
đơn vị hành chính cũ (AC-F12-06, AC-F12-09, AC-F12-17).

## Vai trò của LLM

Tính năng không dùng LLM.

- **LLM làm**: không có việc nào trong F12. Bàn trực chỉ hiển thị kết quả trích xuất do F07 tạo (kèm nhãn `live`,
  `cached`, `rules` và phiên bản mô hình) và lý do do F11 tạo (kèm bằng chứng được trích).
- **LLM không làm**: không sắp hàng đợi, không đếm tin hay sự vụ, không chọn màu, không gom cụm, không đặt vị trí, không
  gợi ý nơi chuyển giao (bảng luật cố định), không viết chữ nào trên giao diện.
- **Khi LLM hỏng hoặc vắng**: bàn trực chạy như thường và kết quả trích xuất mang nhãn `rules`. Nếu máy chủ đứng vì chờ
  mô hình (F03), thanh trạng thái báo mất luồng chứ không giả là đang cập nhật.

## Hành động có hậu quả và người phê duyệt

Ở GĐ0, F12 không sinh hành động có hậu quả: bàn trực chỉ đọc. Các nút ghi đặt trên bàn trực thuộc tính năng khác và
được ghi ở đây để người duyệt thấy đủ bức tranh.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Duyệt ca chờ, đổi mức, hạ P1, gọi lại, ghim vị trí (thuộc F13) | `truc_xa`, `chi_huy` | lệnh của người; đồ thị duyệt dừng chờ người (F13) | POL-001, POL-005 | do F13 ghi |
| Phê duyệt phương án điều động (thuộc F14) | `chi_huy` | trước khi gửi thẻ nhiệm vụ (F14) | POL-004 | do F14 ghi |
| Ghi nhận đã chuyển giao sự vụ cho cơ quan khác (GĐ1, AC-F12-20) | chính người trực bấm (`truc_xa`, `chi_huy`) | không có: hệ thống không gửi gì ra ngoài, người trực tự gọi | chưa có; F18 đặt mã luật kiểm vai trò ở GĐ1 | một bản ghi `HANDOVER` (của F14) mang mã người |
| Cử người đi kiểm tra một hộ trong hàng rà soát (GĐ1, AC-F12-18) | `chi_huy` | đề nghị chờ người chỉ huy quyết, rồi đi theo luồng giao nhiệm vụ của F14, F15 | POL-004 | do F14 ghi |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Bản đồ và luồng sự kiện chạy như OFFLINE (nền bản đồ GĐ0 vẫn phục vụ từ máy demo). Kết quả trích xuất có thể đến từ mô hình chạy trực tiếp. Từ GĐ1, khi nhánh tích hợp bản đồ được gộp, bảng chi tiết có thể hiện vị trí ứng viên do dịch vụ bản đồ trong nước gợi ý để người trực chọn (đang làm — nhánh tích hợp bản đồ; F12 không làm lại phần đó) | Nhãn chế độ "ONLINE"; nhãn nguồn `live`, `cached` hoặc `rules` trên từng kết quả |
| DEGRADED | Như ONLINE; dữ liệu môi trường và bản đồ là bản lưu sẵn; không tính năng nào của bàn trực bị tắt | Nhãn chế độ "DEGRADED"; nhãn nguồn trên từng kết quả |
| OFFLINE | Mọi thứ chạy từ máy demo: tệp nền bản đồ, lớp ngập, đội, luồng sự kiện. Không có yêu cầu nào ra Internet; vị trí ứng viên từ dịch vụ ngoài bị tắt | Nhãn chế độ "OFFLINE"; nhãn nguồn `cached`, `rules` hoặc `live` (mô hình cục bộ) |
| Mất kết nối tới máy chủ | Hàng đợi giữ dữ liệu cuối cùng; luồng tự nối lại; khi máy chủ lên lại thì tải lại toàn bộ (AC-F12-05) | Nhãn chế độ "MẤT API"; nhãn kết nối "Mất luồng, đang nối lại" |

Công tắc đổi chế độ và việc tự hạ chế độ thuộc F19 (PR #10); F12 chỉ hiển thị nhãn chế độ do máy chủ báo.

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Số điện thoại người báo | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | Bàn trực chỉ thấy "có liên lạc" hay không. Hiện số khi gọi lại (có ghi nhật ký truy cập) là việc của F13 và F26 ở GĐ1 | Không |
| Nguyên văn tin (đã che số điện thoại) | Có thể: họ tên, số máy bàn, địa chỉ nhà, tình trạng sức khỏe. Che số máy bàn (F06, GĐ1) và che họ tên (F06, F18) chưa có | Kho tin | `truc_xa`, `chi_huy`; chỉ ở bảng chi tiết, không ở danh sách hay luồng sự kiện | Không |
| Vị trí (tọa độ, địa chỉ) | Có; tọa độ thiết bị là dữ liệu nhạy cảm (#13 mục 6.3) | Kho sự vụ | `truc_xa`, `chi_huy`, đội được giao | Không qua bàn trực. Ở ONLINE, gợi ý địa chỉ dạng chữ qua dịch vụ trong nước (đang làm — nhánh tích hợp bản đồ, tên nhánh ghi ở mục Hiện trạng) cần hợp đồng xử lý dữ liệu trước khi dùng dữ liệu thật |
| Mã người trực trong nhật ký | Có (cán bộ) | Nhật ký quyết định | `truc_xa`, `chi_huy`, `quan_tri`, giám khảo khi xem demo | Không |
| Sổ trạng thái hộ (GĐ1, chờ quyết): người già, khuyết tật, sống một mình | Có, gồm dữ liệu sức khỏe nhạy cảm | Kho riêng của xã | `truc_xa`, `chi_huy` | Không |
| Nền bản đồ, lớp ngập, đội tổng hợp | Không | Tệp trên máy demo | Mọi vai trò | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trên laptop demo ở chế độ OFFLINE, trong 10 lần gửi tin liên tiếp, ít nhất 9 lần sự vụ hiện trên bàn
  trực trong ≤ 2 giây và không lần nào quá 5 giây [Mục tiêu].
- **SC-002**: Kiểm thử trình duyệt tự động mở bàn trực khi mạng ngoài bị chặn ghi nhận 0 yêu cầu ra Internet và tìm
  thấy đối tượng ở đủ 4 lớp: nền, vùng ngập, sự vụ, đội [Mục tiêu].
- **SC-003**: Khi phát lại S1, 100% sự vụ có tọa độ trong khung địa bàn được đại diện trên bản đồ (chấm riêng hoặc
  trong cụm có số đếm), và số trên bản đồ cộng số "chưa có vị trí dùng được" bằng tổng số sự vụ [Mục tiêu].
- **SC-004**: Sau khi máy chủ khởi động lại, bàn trực nhận lại cập nhật trực tiếp trong ≤ 10 giây mà không phải tải lại
  trang [Mục tiêu].
- **SC-005**: Khi phát lại S1, dữ liệu bàn trực nhận (danh sách, chi tiết, luồng sự kiện) chứa 0 chuỗi số điện thoại
  thô [Mục tiêu].
- **SC-006**: Buổi diễn tập rút mạng trước Vòng Loại chạy hết kịch bản S1 trên bàn trực với 0 thông báo lỗi bản đồ và
  0 yêu cầu ra Internet [Mục tiêu].
- **SC-007** [GĐ1]: Khi lọc hai xã trên dữ liệu giả lập ba xã, tập sự vụ ở hàng đợi và trên bản đồ trùng nhau 100%
  [Mục tiêu].
- **SC-008** [GĐ1, chờ quyết]: Ô độ phủ khớp 100% với phép đếm độc lập trên sổ hộ tổng hợp [Mục tiêu].
- **SC-009** [GĐ1]: Quét khả năng tiếp cận tự động trên bàn trực ghi 0 vi phạm mức nghiêm trọng hoặc nặng [Mục tiêu].
- **SC-010** [GĐ1]: Với 2.000 sự vụ mở và nhịp sự kiện tương đương phát lại 60x, INP đo trên laptop demo ≤ 200 ms
  [Mục tiêu].

## Phụ thuộc

- F03 — Supervisor có checkpoint và interrupt (bắt buộc; PR #7 là bản chính). F03 cung cấp:
  - nguồn của sự kiện "sự vụ cập nhật" và cảnh báo;
  - hàng "Cần người xem" (giao diện nằm ở việc của F03);
  - việc bỏ khóa của kho trong lúc gọi mô hình, để luồng sự kiện không đứng.
- F11 — Xếp ưu tiên (bắt buộc): mức, U, lý do, `evidence_ids`, khóa xếp hàng đợi; bản sửa lỗi hệ thống tự hạ P1 khi
  xếp lại.
- F01 — Lõi miền: trạng thái, hợp đồng; bản sửa P1 kẹt ở `ESCALATED` (F01, F13).
- F02 — Nhật ký chuỗi băm: dòng thời gian quyết định và tình trạng chuỗi trên thanh trạng thái.
- F07 — Trích xuất có kiểu: nhãn nguồn và phiên bản mô hình của từng tin.
- F08 — Vị trí: tên mới và tên cũ, độ phân giải, đưa tọa độ ngoài địa bàn về `NEED_INFO`, Plus Code cho tọa độ (GĐ0),
  đa giác xã (GĐ1). Phần gợi ý địa chỉ và vị trí ứng viên đang làm — nhánh tích hợp bản đồ.
- F09, F10 — Gộp trùng, sổ bằng chứng: số tin đã gộp, nguồn độc lập (đếm theo người quan sát gốc từ GĐ1), trọng số của
  lớp ngập tổng hợp, lớp ngập thật ở GĐ1.
- F13 — Duyệt, ghi đè (Vai D): bảng thao tác gắn vào bảng chi tiết; chặn ghim ngoài địa bàn; che đề xuất cho đánh giá
  độc lập ở GĐ1.
- F14 — Điều động: màn điều động, cảnh báo thiếu đội, sửa nhãn "ma trận tính sẵn" (việc của F14, không phải của F12).
- F15 — Thẻ nhiệm vụ (PR #8): luồng cử người kiểm tra hộ ở GĐ1.
- F17 — Sitrep (PR #9): đếm "P1 chưa có đội" cùng tập với bàn trực; vùng tròn của bản tin cảnh báo đang dùng cùng bảng
  bán kính sai cỡ với bản đồ, nên khi F12 có cỡ vòng do máy chủ tính (GĐ1) thì F17 dùng chung trường đó.
- F19 — Chế độ vận hành (PR #10): nhãn và công tắc chế độ.
- F22 — Lớp nguy cơ theo xã: lớp bổ sung trên bản đồ.
- F23 — Tuyến tránh ngập (GĐ1): vẽ tuyến từ đội tới sự vụ.
- F26 — Xác thực, phân quyền (PR #11): danh tính demo, phạm vi xã; quyết định các điểm đọc và luồng sự kiện có đòi danh
  tính hay không (câu hỏi đang mở ở spec F26).
- F27 — Triển khai, CI: chạy kiểm thử trình duyệt trong CI; gói ngoại tuyến có tệp nền.
- F05, F16 — Tiếp nhận, phản hồi người dân (đang làm, theo #2): vị trí do người dân tự gửi kèm độ chính xác (GĐ1).
- F04 — Trình phát lại: kịch bản S1 và lệnh làm sạch kho.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Khung mở rộng của tính năng khác

Một số tính năng GĐ2+ thêm khung hoặc nhãn vào bàn trực. Bảng dưới ghi chỗ gắn của từng khung. Nguồn: review của Minh
trên PR của từng tính năng (F40 #30, F29 #34, F30 #35, F31 #36, F36 #44). "Vai thấy được" lấy từ task hoặc spec của
tính năng đó; chỗ review không nêu riêng thì ghi vai của bàn trực.

| Tính năng | Khung | Tệp gắn | Vai thấy được | Task của tính năng đó |
|---|---|---|---|---|
| F40 (#30) | Lối vào sa bàn trên thanh trên | `web/src/components/app-header.tsx` | `truc_xa`, `chi_huy`; trang công khai không có liên kết | T027 |
| F40 (#30) | Nhãn "theo mô phỏng +X cm" và nhóm dòng mô phỏng trong thẻ "Rà soát hộ" | `web/src/components/console/household-review.tsx` | `truc_xa`, `chi_huy` (vai của thẻ "Rà soát hộ", User Story 5) | T044; cần F12-T048 |
| F29 (#34) | "Xung đột hiện trường": hai phía, ba nút xử lý, ô lý do. Dùng chung thành phần hàng xung đột với F34 T065 (`conflict-queue.tsx`) | `web/src/components/console/field-conflicts.tsx` | `truc_xa`, `chi_huy` (nút "Áp" chỉ `chi_huy`, theo review #34) | T027 |
| F29 (#34) | Dòng nhắc "đội im lặng" và lớp vệt đội trên bản đồ | `web/src/components/console/team-safety.tsx` | `truc_xa`, `chi_huy` | T035 |
| F29 (#34) | Nhãn kênh "SMS" và "mô phỏng" trên dòng thời gian sự vụ | `web/src/components/console/incident-detail.tsx` | `truc_xa`, `chi_huy` | T054 |
| F30 (#35) | "Mẫu tin chủ động": bảng mẫu, cảnh báo, danh sách "chờ khung giờ" và gọi lại | `web/src/components/console/zbs-templates.tsx` | `truc_xa`, `chi_huy`; nút "đã nộp" chỉ `quan_tri` | T032 |
| F30 (#35) | Nhãn kênh (tài khoản chính thức, ứng dụng nhỏ, SMS) và "mô phỏng" trên hàng đợi sự vụ và hộp thư đi | `web/src/components/console/channel-badge.tsx` | `truc_xa`, `chi_huy` | T056 |
| F30 (#35) | Khung "Kênh": độ dài hàng, thời gian chờ ước tính theo kênh, cập nhật qua sự kiện `outbox.queue` | `web/src/components/console/channel-health.tsx` | `truc_xa`, `chi_huy` | T064 |
| F30 (#35) | Dải cảnh báo sức khỏe kênh trong khung "Kênh" | `web/src/components/console/channel-health.tsx` | `truc_xa`, `chi_huy` | T072 |
| F31 (#36) | Bảng giám sát cuộc gọi: nhánh nguy hiểm trên cùng, bước, phiên âm, độ tin cậy, nút "Nhận cuộc gọi"; nhãn "mô phỏng" nhận qua `source_ref` có tiền tố `call-sim:`; cảnh báo `alert` loại `P1_CUOC_GOI_CHUA_NHAN` | `web/src/components/console/voice-monitor.tsx` | `truc_xa`, `chi_huy` | T067 |
| F31 (#36) | Thẻ tóm tắt khi nhận cuộc gọi và dòng gọi lại của cuộc gọi nguy hiểm | `web/src/components/console/voice-summary.tsx` | `truc_xa`, `chi_huy` | T068 |
| F36 (#44) | Thẻ chuyển giao dùng `HandoffCard.chosen` để chọn đối tác; ánh xạ mã nơi nhận sang `partner_id` do F36 giữ (xem data-model.md mục 7.2) | thẻ chuyển giao của User Story 6 | `truc_xa`, `chi_huy` | review #44 chưa gắn mã task |

Quy tắc chung của mục:

- Ca P1 luôn hiện trên mọi khung. Dải P1 của bàn trực là thành phần dùng chung cho mọi màn ngoài bàn trực (review #30).
- Nhãn "mô phỏng" dùng chung một thành phần cho mọi khung và mọi kênh.
- F12 không nhận task mới từ các khung này. Mỗi tính năng tự làm task của mình; bảng chỉ ghi chỗ gắn.
- Phần thiết kế giao diện của các khung do chủ F12 làm sau, khi tính năng nguồn tới lượt.

## Ngoài phạm vi

- Thao tác của người trên sự vụ: duyệt, sửa, đổi mức, bác bỏ, tách, gộp, gọi lại, ghim (F13); đánh giá độc lập trước và
  nút dừng tự động hóa (F13 GĐ1).
- Màn điều động và sửa nhãn ETA "ma trận tính sẵn" (F14); thẻ nhiệm vụ và màn hiện trường (F15); sitrep và CAP (F17);
  công tắc chế độ (F19); đăng nhập và phân quyền (F26).
- Chuyển sự vụ có tọa độ ngoài địa bàn về `NEED_INFO`, sinh Plus Code, đa giác xã (F08).
- Gợi ý địa chỉ, vị trí ứng viên và nền bản đồ của dịch vụ trong nước qua máy chủ: đang làm — nhánh tích hợp bản đồ,
  F12 không làm lại.
- Lớp ngập thật EMSR848 và trọng số của bằng chứng từ lớp tổng hợp (F10); lớp nguy cơ theo xã (F22); tuyến tránh ngập
  (F23); sa bàn 3D (F40).
- Bàn trực tỉnh và trung tâm tỉnh (F33); liên thông trực tiếp với tổng đài khẩn cấp (F36, GĐ2+).
- Sổ trạng thái hộ như một nguồn dữ liệu (thu thập, điểm danh sơ tán, nút "Ổn / Cần giúp" phía người dân) thuộc F05,
  F16 và F38. F12 chỉ hiển thị hàng rà soát và ô độ phủ.
- Lưu bền kho sự vụ và trạng thái luồng qua lần khởi động lại (F03 GĐ1). F12 chỉ tự nối lại và tải lại khi máy chủ
  lên lại.

## Giả định (Assumptions)

- **Hàng rà soát hộ (chờ quyết, #13 mục 6.1 và 11)**: mặc định theo phương án (A): ngày 12/12 chỉ trình bày trên
  slide, User Story 5 làm ở GĐ1. Nếu nhóm chọn (B), Vai A phải cắt việc khác của Vai B và Vai D trước 16:00 11/12.
- **Nguồn nền bản đồ (chờ Vai A xác nhận pháp lý)**: GĐ0 dùng bản cắt theo khung từ dữ liệu bản đồ mở, phục vụ từ máy
  demo, chỉ hiện trong vùng chi tiết và không vẽ ranh giới quốc gia, ranh giới biển, địa danh đảo của nền đó. Dùng nền của dịch vụ bản đồ
  trong nước qua máy chủ ở ONLINE là bước tiếp theo của nhánh tích hợp bản đồ, không làm ở F12.
- **Danh tính khi đọc (câu hỏi đang mở ở F26)**: mặc định ở GĐ0 các điểm đọc và luồng sự kiện không đòi danh tính, vì đây là
  máy demo cục bộ. Nếu F26 chọn đòi danh tính, luồng sự kiện phải mang danh tính theo cách trình duyệt cho phép. Việc
  này nằm ở GĐ1 của F12, trừ khi Vai A kéo lên GĐ0.
- **Tải nền bản đồ**: cần Internet và công cụ cắt nền một lần, làm tối 10/12, rồi chép sang USB (Vai E). Tệp nền không
  commit vào repo.
- **Vai D đang gánh F08, F12, F13 ở GĐ0**: tasks của F12 đã giao phần máy chủ, phần nối lại luồng và bộ đếm cho Vai B,
  giao phần tải nền và kiểm thử trình duyệt cho Vai E. Vai A phân người cụ thể.
- **Khung bản đồ**: khung nhìn mở đầu là Đông Đắk Lắk của kịch bản S1; vùng chi tiết là tỉnh Đắk Lắk cộng lề, trùng khung
  cắt nền; khung lùi xa nhất là cả nước (phiên 2026-12-14).
- **Lỗi của tính năng khác**: lỗi "hai P2 vượt một P1" ở bộ giải (F14), lỗi hệ thống tự hạ P1 (F11) và lỗi P1 kẹt ở
  `ESCALATED` (F01, F13) được sửa ở spec của chúng trước 16:00 11/12; F12 chỉ hiển thị đúng kết quả.
- **Phạm vi GĐ0 bị thu hẹp (chờ Vai A duyệt)**: phần đếm và ẩn tọa độ ngoài địa bàn (AC-F12-15) lùi sang GĐ1. Từ 14/12/2026 khung nhìn mở ra cả nước nên không còn ngăn bản đồ ra ngoài địa bàn; phần này phải làm cùng
  việc khung bản đồ (T032). Kiểm thử tự động của phần nối lại ở giao diện (AC-F12-05) cũng
  lùi sang GĐ1; ở GĐ0, phần này được kiểm tay theo quickstart.md.
- **Loại nguy hiểm cho thẻ chuyển giao**: danh mục nguy hiểm của trích xuất (F07) chưa có cháy, sập nhà, an ninh. Ở GĐ1,
  bảng gợi ý chỉ phủ các loại đã có (cấp cứu y tế, thiếu nhu yếu phẩm, nước dâng, mắc kẹt, sạt lở); với loại khác, cán
  bộ chọn nơi nhận bằng tay từ danh mục.
- Mọi dữ liệu ví dụ là dữ liệu tổng hợp; số điện thoại mẫu chỉ dùng dạng 0900000xxx.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F12-01 | Một phần | Luồng sự kiện quét kho mỗi 0,5 giây `backend/src/cuunan/api/main.py:295-309`; giao diện ghi đè dòng ngay khi nhận sự kiện `web/src/lib/live-stream.ts:140-150`; chưa có kiểm thử đo trễ trên trình duyệt | T014 |
| AC-F12-02 | Một phần | Kiểm thử khói chặn yêu cầu ra ngoài nhưng chỉ kiểm khung bản đồ và tự bỏ qua khi máy chủ tắt `web/e2e/smoke.spec.ts:17-19`, `web/e2e/smoke.spec.ts:25-61`; chưa có tệp nền, thư mục chỉ có `web/public/tiles/README.md`; bản đồ lui về lưới trơn `web/src/components/map/incident-map.tsx:144-155` | T001, T002, T028 |
| AC-F12-03 | Một phần | Khóa xếp ở máy chủ `backend/src/cuunan/triage/scoring.py:274-279`, `backend/src/cuunan/service/center.py:783-784`; giao diện chèn sự vụ mới đúng chỗ theo cùng khóa xếp `web/src/lib/api/incident-cache.ts:29-59`, rồi đọc lại sau 0,4 giây. 15/12/2026: ca "thu tu ngay khi co su kien" (máy chủ giả, PR #112, chưa gộp) chứng minh sự vụ mới vào hàng đợi đúng thứ tự ngay khi nhận sự kiện; khóa xếp của giao diện kiểm bằng kiểm thử script incident-cache.test.mjs trên cùng PR | T011, T016, T023 |
| AC-F12-04 | Một phần | Địa chỉ mới, tên cũ, nhãn nguồn `web/src/components/console/incident-detail.tsx:98-104`; lý do và luật `web/src/components/console/incident-detail.tsx:129-150`; bằng chứng kèm nguồn `web/src/components/console/incident-detail.tsx:197-219`; nhãn chế độ `web/src/components/shell/console-shell.tsx:219-241`; chi tiết không trả văn bản tin và mã bằng chứng được trích `backend/src/cuunan/service/views.py:47-68` | T024, T025, T026, T027 |
| AC-F12-05 | Một phần | Giao diện nối lại sau 3 giây `web/src/lib/live-stream.ts:41`; bản sửa giao diện (T019) đã gộp ở PR #47 (`feat/khung-du-an` commit d2cbf13, tối 10/12): mã phiên đổi hoặc nhận `stream.reset` thì đọc lại từ 0 và làm mới mọi truy vấn, khóa hồi quy bằng kiểm thử script `live-stream.test.mjs`, `stream.test.mjs` chạy trong CI; T019 còn kiểm tay quickstart.md bước 5 theo điều kiện của CC-11. Phía máy chủ đã sửa (T017, đối chiếu lại trên `feat/khung-du-an` commit 756a361): luồng sự kiện báo làm lại và gửi lại từ đầu khi since lớn hơn số cuối hoặc khác mã phiên (`MemoryStore.stream`, commit 427fbb4); kiểm bằng `test_event_stream.py::test_since_beyond_the_latest_seq_means_the_backend_restarted`, `test_event_stream.py::test_client_ahead_of_a_restarted_backend_gets_reset_then_everything`, `test_event_stream.py::test_client_from_another_boot_is_told_to_start_over`. 15/12/2026: quickstart.md bước 5 chạy bằng script Playwright với máy chủ thật, 3 lượt 0,5 / 0,6 / 0,8 giây, không tải lại trang, hàng đợi chỉ còn sự vụ của phiên mới; nhãn "Cập nhật trực tiếp" mất khi đứt luồng và trở lại sau khi nối lại; ca "noi lai sau khoi dong lai" trên máy chủ giả chạy trong CI (PR #112, chưa gộp) | T012, T019, T015, T016, T022 |
| AC-F12-06 | Chưa | — | T013, T014, T018, T020 |
| AC-F12-07 | Một phần | Bản f79e2cc: danh sách quá hạn chỉ thêm, không bớt; đếm cả sự vụ đã có đội `web/src/components/console/queue.tsx:105-110`, `web/src/components/console/queue.tsx:246`; chi tiết chỉ xét chưa đóng `web/src/components/console/incident-detail.tsx:117`. Đối chiếu lại trên `feat/khung-du-an` commit d2cbf13 (11/12): T021 đã gộp ở PR #47; cờ chỉ còn cho P1 chưa có đội và chưa đóng (`stillOverdue`, `activeOverdueIds` trong `overdue.ts`), dải đếm, nhãn hàng đợi và nhãn chi tiết dùng chung tập cờ này; kiểm bằng kiểm thử script `overdue.test.mjs` chạy trong CI. Ca trình duyệt "go nhan qua han" (T014) chưa viết ; T021 chờ Vai A chấp nhận kiểm thử script thay cho ca này. 15/12/2026: ca "go nhan qua han" (máy chủ thật) và "go nhan qua han tat dinh" (máy chủ giả, chạy trong CI) chứng minh nhãn quá hạn biến mất đúng dòng khi sự vụ có đội; PR #112, chưa gộp | T014, T016, T021 |
| AC-F12-08 | Một phần | Khóa xếp chỉ dùng mức và U, không dùng độ tin cậy `backend/src/cuunan/triage/scoring.py:274-279`; chưa có kiểm thử | T011 |
| AC-F12-09 | Một phần | Che số bằng "[SĐT]" ở cổng tiếp nhận `backend/src/cuunan/nlp/normalize.py:131-139`; tên mới và tên cũ `web/src/components/console/incident-detail.tsx:98-102`; mục "Tin đã gộp" chỉ có trường trích xuất, không có văn bản `backend/src/cuunan/service/views.py:50-66` | T024, T025, T026, T027 |
| AC-F12-10 | Một phần | Phiên bản bộ luật lấy từ siêu dữ liệu chung, không theo quyết định `web/src/components/console/incident-detail.tsx:324-327`; phiên bản mô hình theo từng tin `web/src/components/console/incident-detail.tsx:254-256`; chưa đánh dấu bằng chứng được trích; bộ xếp mức hiện trích MỌI bằng chứng của sự vụ, hoặc mã giả "ev-none" khi chưa có bằng chứng `backend/src/cuunan/triage/scoring.py:268`, nên trên dữ liệu S1 mọi bằng chứng sẽ mang dấu; kịch bản "trích hai trên ba" được dựng tay trong kiểm thử, việc trích tập con là của F11 | T024, T025, T026, T027 |
| AC-F12-11 | Đạt | `backend/tests/test_api.py::test_post_message_and_ticket`; chi tiết chỉ trả cờ có liên lạc `backend/src/cuunan/service/views.py:64` | — |
| AC-F12-12 | Một phần | Chỉ có mức thu nhỏ 7 và phóng to 17, không có giới hạn khung `web/src/components/map/incident-map.tsx:114-125`. Đối chiếu lại trên `feat/khung-du-an` commit d2cbf13 (11/12): PR #47 khóa khung bằng `maxBounds` kinh độ 107,2–109,8°, vĩ độ 11,9–14,0° (tỉnh Đắk Lắk cộng lề khoảng 0,3°) và mức thu nhỏ tối thiểu 7 trong `web/src/lib/config.ts`; nền ngoại tuyến cắt đúng khung này; khung cách Hoàng Sa, Trường Sa ít nhất 1° kinh (kiểm thử script `basemap.test.mjs`). Kiểu nền vẫn dùng đủ lớp của Protomaps "light", chưa tắt lớp ranh giới, nhãn tên biển và địa danh đảo, nên T032 chưa đạt DoD. Đối chiếu trên PR #105 (14/12): khung mở ra cả nước, ngoài vùng chi tiết chỉ vẽ ranh tỉnh và hai quần đảo. Còn thiếu: hình và nhãn hai quần đảo mất khi phóng to (hình mờ hết ở mức 8, nhãn tắt từ mức 7); chưa tắt lớp ranh giới, nhãn tên biển, địa danh đảo của nền | T028, T032 |
| AC-F12-13 | Một phần | Đối chiếu trên `feat/khung-du-an` commit d2cbf13 (11/12): T033 đã gộp ở PR #47. Sự vụ gom cụm bằng `cluster` của nguồn GeoJSON; dấu nhóm mang số đếm và màu của mức cao nhất còn mở; bấm nhóm thì phóng tới mức tách được, hoặc mở danh sách mã phiếu khi các sự vụ trùng tọa độ; hạng mức và cỡ dấu ở `web/src/components/map/geo.ts`, lớp và hành vi bấm ở `incident-layers.ts` (tệp mới). Kiểm bằng kiểm thử script `map-clusters.test.mjs` chạy trong CI; lần chạy thử S1 77 tin ngày 10/12 ghi trong mô tả PR #47 thấy các cụm. Chưa có ca trình duyệt "gom cum" (T028), nên chưa kiểm tổng số đếm trên dữ liệu S1 ; T033 chờ Vai A chấp nhận kiểm thử script thay cho ca này | T028, T033 |
| AC-F12-14 | Một phần | Bảng bán kính cố định theo độ phân giải `web/src/lib/vocab.ts:98-104`; chỉ vẽ vòng cho thôn và xã `web/src/components/map/geo.ts:38`, `web/src/components/map/geo.ts:68-74`; tọa độ của "thôn" và "số nhà" vẫn là tâm xã `backend/src/cuunan/geo/locate.py:61-72`; vùng tròn của bản tin cảnh báo dùng cùng bảng bán kính `backend/src/cuunan/reports/cap.py:18-23` (F17, PR #9, không sửa ở F12). Đối chiếu lại trên `feat/khung-du-an` commit d2cbf13 (11/12): PR #47 vẽ vòng theo `uncertainty_m` máy chủ gửi (hợp đồng C2; máy chủ lấy bán kính riêng của từng xã trong `backend/src/cuunan/geo/locate.py`, PR #46), nên số nhà và thôn gắn tâm xã cũng có vòng cỡ xã; bảng bán kính chỉ còn dùng khi máy chủ không gửi trường này (kiểm thử script `location.test.mjs`). Chú thích ghi "Vị trí ước lượng, sai số khoảng … (vòng nét đứt)", khác chữ "vị trí ước lượng theo tâm xã" của T034; ghi chú "khớp backend" ở bảng bán kính còn nguyên; chưa thấy lời báo cho F17 trên PR #9. T034 chưa đạt DoD; cách làm của PR #47 gần với T036. 15/12/2026: ca "vong bat dinh" của offline-map.spec.ts (web/e2e) xanh ở 5d17776 (PR #112); còn thiếu chú thích "vị trí ước lượng theo tâm xã". | T028, T034, T029, T036 |
| AC-F12-15 | Một phần | Sự vụ không tọa độ không được vẽ `web/src/components/map/geo.ts:46-48`; nhãn "thiếu vị trí" `web/src/components/console/queue.tsx:213`, `web/src/components/console/queue.tsx:247`; chưa xét tọa độ ngoài khung | T031, T038 |
| AC-F12-16 | Một phần | Ghi "dữ liệu tổng hợp" ở nguồn lớp, ô thông tin và chú giải `web/src/components/map/incident-map.tsx:159`, `web/src/components/map/incident-map.tsx:281`, `web/src/components/map/incident-map.tsx:465`; nguồn bằng chứng ghi "lớp ngập synthetic" `backend/src/cuunan/fusion/evidence.py:45`; chưa có kiểm thử | T028, T030 |
| AC-F12-17 | Chưa | — | T039, T040, T041, T042 |
| AC-F12-18 | Đạt | Thứ tự A, B, C, D và hàng tách riêng `backend/tests/test_household_review.py::test_review_queue_order_vulnerable_first`, `::test_household_never_creates_incident`; nút chỉ tạo đề nghị, cử đội phải có `chi_huy` duyệt `::test_commander_sees_waiting_requests_and_only_he_can_send_a_team` (24/12/2026); thẻ trên màn hình: ca "the ra soat ho" ở `web/e2e/household-review.spec.ts`, xanh ngày 19/12/2026 | — |
| AC-F12-19 | Đạt | Quá 6 giờ thành "Mất liên lạc" `backend/tests/test_household_review.py::test_safe_status_expires_to_lost_contact`; độ phủ đúng phép đếm `::test_coverage_counts_known_over_flood_zone` (24/12/2026); ô độ phủ trên màn hình: `web/e2e/household-review.spec.ts`, xanh ngày 19/12/2026 | — |
| AC-F12-20 | Một phần | 24/12/2026: phần máy chủ xong, dùng lệnh chuyển giao của F14 `backend/src/cuunan/dispatch/handover.py`; gợi ý 115 với đúng tin của tiêu chí, một bản ghi `HANDOVER` kể cả khi bấm hai lần, mức không đổi, không gửi gì `backend/tests/test_dispatch_handover.py`. Trạm y tế xã nằm ở lời dặn của dòng 115, chưa là nơi nhận riêng. Thẻ trên màn hình chưa có | T050, T052 |
| AC-F12-21 | Một phần | J/K, mũi tên trong hàng đợi, "/" và G `web/src/components/console/desk-view.tsx:74-88`; Esc hủy ghim `web/src/components/console/desk-view.tsx:66-70`; bỏ qua khi đang ở ô nhập `web/src/components/console/desk-view.tsx:71-72`; chưa có bảng phím tắt "?", chưa có kiểm thử | T061, T063 |
| AC-F12-22 | Một phần | Hàng đợi có vai danh sách và tên đọc được `web/src/components/console/queue.tsx:183-185`; nút lọc mức có trạng thái bấm `web/src/components/console/queue.tsx:128-136`; chưa quét tự động, chưa kiểm tương phản và nhãn chữ trên bản đồ | T062, T056 |
| AC-F12-23 | Chưa | Hàng đợi vẽ mọi dòng mỗi lần cập nhật `web/src/components/console/queue.tsx:209`; chưa đo với tải lớn | T064, T065, T066 |

Ghi chú đối chiếu:

- Đã đọc mã ở `backend/` và `web/` của nhánh này, giống commit f79e2cc. Không dựng máy chủ, không chạy kiểm thử (máy
  ít bộ nhớ). Lần đo trễ 0,47–0,52 giây từ lúc gửi tin tới lúc có sự kiện, ở một phiên đối chiếu trước, là đo phía máy
  chủ, chưa đo trên trình duyệt; vì vậy AC-F12-01 vẫn là "Một phần".
- `web/e2e/smoke.spec.ts` ở commit này đã chặn (không chỉ ghi lại) yêu cầu ra ngoài. Tuy vậy kiểm thử này tự bỏ qua khi
  không với tới máy chủ, không kiểm từng lớp bản đồ, và không có trong CI: `.github/workflows/ci.yml:83-98` chỉ chạy
  kiểm lỗi, kiểm kiểu và đóng gói giao diện.
- Nhánh tích hợp bản đồ nhắc ở các mục trên là `feat/goong-geo` (đang làm: điểm đọc vị trí ứng viên cho từng sự vụ, người
  trực chọn, chỉ chạy ở ONLINE). F12 không làm lại phần đó.
- Nhãn "ma trận tính sẵn" sai ở màn điều động (`web/src/components/console/dispatch-view.tsx:192`) thuộc F14.
- User Story 7 (AC-F12-21 đến AC-F12-23, FR-020 đến FR-022, SC-009, SC-010, T061 đến T066) do Tiến bổ sung ngày
  10/12/2026 khi đối chiếu với bản spec F12 của mình; đối chiếu mã cùng commit f79e2cc.
- Tối 10/12/2026, dòng AC-F12-05 được đối chiếu lại trên `feat/khung-du-an` ở merge commit 756a361 (PR #46 đã gộp),
  các dòng khác vẫn theo f79e2cc. Tệp `test_event_stream.py` có trên nhánh đó nhưng chưa có trên nhánh spec này (tách
  từ f79e2cc), nên bảng ghi tên tệp trần cùng commit thay cho đường dẫn đầy đủ. Kiểm thử và mã của phía máy chủ vào
  cùng một commit (427fbb4).
