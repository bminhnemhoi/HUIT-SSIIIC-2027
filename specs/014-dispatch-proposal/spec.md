# F14 — Đề xuất điều động và cổng phê duyệt

<!--
  Spec của F14 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/014-dispatch-proposal
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
  Đây là BẢN NHÁP cho chủ spec (xem dòng "Chủ spec"); chủ spec dùng nguyên hoặc sửa.
-->

**Mã tính năng**: F14
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử), M3 (Bàn Điều hành đa cấp)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai B (backend và điều phối); phối hợp Vai D (màn điều động, bảng thời gian di chuyển theo đường), Vai E (kiểm thử, phát lại), Vai C (lời diễn giải ở GĐ1), Vai A (duyệt bảng kỹ năng và bảng chuyển đúng nơi)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/014-dispatch-proposal/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F14); bản idea thống nhất (issue #13: mục 5, 6.2, 6.3, 6.5, 8, 9, 10); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, IV, V, VII, XII); `docs/kien-truc/README.md` mục 5 và 6; ADR-0003, ADR-0004; báo cáo dự án mục 10.1, 10.2, 13

## Tóm tắt

Sau khi sự vụ đã được xếp mức, bàn trực xã cần biết đội nào nên đi đâu. F14 lập một phương án điều động ở
trạng thái đề xuất (`DE_XUAT`) từ các sự vụ đã xếp mức và danh sách đội đang sẵn sàng. Phân công do bộ giải
tối ưu tất định quyết, không do mô hình ngôn ngữ. Luồng điều động dừng lại chờ người chỉ huy duyệt, sửa
hoặc từ chối từng lệnh. Chỉ lệnh đã được người chỉ huy duyệt mới đưa sự vụ sang `ASSIGNED` và mới sinh tác
dụng phụ ra ngoài (tin cho người dân, thẻ nhiệm vụ của F15). Sự vụ không có đội phù hợp nằm trong danh sách
chưa có đội, kèm lý do và cảnh báo cho bàn trực.

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12) giữ phần đã chạy và sửa những lỗi lộ ra khi đối chiếu
mã. Lỗi an toàn: khi thiếu đội, hai ca P2 cộng điểm vượt một ca P1. Bốn lỗi khác: sự vụ có tọa độ ngoài địa
bàn vẫn được giao đội cách 941 km; đội được trả về "sẵn sàng" khi còn nhiệm vụ; số người vượt sức chứa bị
cắt im lặng; nhãn "ma trận tính sẵn" sai sự thật, vì thời gian di chuyển thực ra là ước lượng đường chim
bay nhân 1,4. GĐ1 (Chung kết 08/01/2027) thêm năm phần: người chỉ huy đổi đội trước khi duyệt; ràng buộc
kỹ năng và sức chứa; bảng thời gian di chuyển theo đường lưu sẵn; lời diễn giải phương án có kiểm tra; thao
tác leo thang và thẻ chuyển giao cho đúng nơi tiếp nhận (115, 114, 113).

Giá trị đo được: khi thiếu đội, không P1 nào bị P2 chiếm chỗ; không lệnh nào rời hệ thống khi chưa có người
chỉ huy duyệt; mỗi P1 chưa có đội đều hiện lý do và cảnh báo trên bàn trực.

## Clarifications

### Phiên 2026-12-10

- H: "Khi thiếu đội thì mọi P1 được giao trước P2 và P3" (AC-F14-01) là thứ tự bậc tuyệt đối, hay chỉ là trọng số ưu tiên bằng điểm khẩn cấp U như mô tả "priority = U" của danh mục? → Đ: Thứ tự bậc tuyệt đối. Không số lượng P2 nào được đổi lấy một P1. U chỉ là mục tiêu phụ trong cùng một bậc. Cách cộng điểm hiện tại (P1 = 100, P2 = U tới 99) trái tiêu chí: hai P2 có U = 60 cộng được 120, vượt 100 của một P1. P3 và sự vụ `CHO_NGUOI_DUYET` không vào phương án. Căn cứ: tiêu chí 1 của F14; issue #13 mục 5, lỗi số 3; ADR-0004 mục "Xác nhận tuân thủ" ("khi thiếu đội, mọi P1 được giao trước P2, P3"); hiến pháp nguyên tắc IV.
- H: Sự vụ P1 không có đội thì sao: hệ thống tự chuyển sang `ESCALATED` như mã hiện tại, hay ở lại hàng chờ? → Đ: Ở lại `TRIAGED`, nằm trong danh sách chưa có đội kèm lý do và sinh cảnh báo thiếu đội cho bàn trực. Chỉ người chỉ huy được đưa sự vụ sang `ESCALATED`. GĐ0 sửa bước đề xuất để hệ thống thôi tự leo thang. Bản sửa này do F01 làm (điều kiện ở hàm chuyển và sửa bước đề xuất trong cùng một commit, theo spec F01); F03 kiểm phần đề xuất lại, F14 xác nhận và ghi lý do chưa có đội (T013), không ai làm lần hai. GĐ1, F14 làm thao tác "Đề nghị cấp trên hỗ trợ" cho người chỉ huy; lệnh trả về hàng chờ xã hoặc đóng ca do F13 làm, trên hai chuyển mới của F01. Căn cứ: `docs/kien-truc/README.md` mục 5, chuyển số 19 (người chỉ huy; hệ thống chỉ cảnh báo); phần làm rõ của F01 về `ESCALATED`; kịch bản số 9 của F03; issue #13 mục 5, lỗi số 2.
- H: "Ngoài địa bàn" và "ngoài tầm với" đo theo gì, để không còn lệnh cho đội cách 941 km? → Đ: Có hai lớp. (1) Vùng hoạt động: dùng chung vùng của F01 (tỉnh Đắk Lắk sau sắp xếp, cộng biên 10 km [Mục tiêu]; cập nhật 10/12: theo D7 (specs/README.md mục 8.1), vùng là `OperatingArea` trong `geo/area.py` (có từ PR #46, dựng từ `operating_provinces`), không biên đệm). Sự vụ ngoài vùng không vào bộ giải, lý do là "ngoài địa bàn, cần kiểm lại vị trí". (2) Tầm với: không đề xuất đội có căn cứ cách sự vụ quá 80 km đường chim bay [Mục tiêu]; ngưỡng cấu hình theo địa bàn. Lý do là "ngoài tầm với của đội xã". Lớp (2) vẫn chặn được khi phần vùng hoạt động của F01 chưa kịp gộp. Hai lớp không bỏ tin: sự vụ vẫn ở hàng chờ, có cảnh báo, bàn trực kiểm lại vị trí. Căn cứ: hiến pháp nguyên tắc II ("tọa độ ngoài địa bàn thì hỏi lại chứ không tự đoán"); issue #13 mục 6.5 ("tới được") và mục 9 (việc GĐ0 số 3); phần làm rõ của F01 về vùng hoạt động.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F14-01 … AC-F14-04 là nguyên văn tiêu chí 1–4 của F14 ở `docs/FEATURES.md` mục 3. Chỉ có một chỗ thay:
chữ "đồ thị" ở AC-F14-03 (tên khung điều phối) được thay bằng lời nghiệp vụ "luồng điều động". AC-F14-05 trở
đi là kịch bản bổ sung. Nguồn của chúng: các lỗi đã thấy khi đối chiếu mã, issue #13 và phạm vi GĐ1 của danh
mục. Mọi dữ liệu trong kịch bản là dữ liệu tổng hợp.

### User Story 1 — Đề xuất phương án, P1 luôn có đội trước [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) bấm yêu cầu đề xuất; người chỉ huy (`chi_huy`) đọc phương án trước khi duyệt

Cán bộ trực bấm "Đề xuất phương án". Hệ thống lấy mọi sự vụ P1, P2 đã xếp mức, có vị trí dùng được, trong
địa bàn, cùng các đội thật sự rảnh, rồi trả về một phương án: lệnh nào cho đội nào, thời gian tới nơi ước
tính, sự vụ nào chưa có đội và vì sao. Khi đội không đủ, mọi P1 phải có đội trước bất kỳ P2 nào.

**Vì sao ưu tiên này**: phân công là một trong năm thứ không bao giờ cắt khỏi GĐ0 (nút duyệt của người). Lỗi
hai P2 chiếm chỗ một P1 là một trong ba lỗi an toàn phải sửa trước giờ đóng băng mã. Lệnh cho đội cách 941 km
là lỗi giám khảo thấy ngay nếu nhắn một tin ngoài địa bàn.

**Kiểm thử độc lập**: gọi bộ giải với tập sự vụ và đội tổng hợp, đọc phương án; không cần giao diện và không
cần mô hình ngôn ngữ.

**Kịch bản chấp nhận**:

1. **AC-F14-01** — **Given** 10 sự vụ P1–P3 và 4 đội, **When** yêu cầu đề xuất, **Then** trả `DispatchPlan`
   ở `DE_XUAT` trong ≤ 10 giây [Mục tiêu], và khi thiếu đội thì mọi P1 được giao trước P2 và P3 (nguyên văn tiêu
   chí 1 của danh mục).
2. **AC-F14-04** — **Given** số đội không đủ cho mọi P1, **When** giải, **Then** sự vụ chưa có đội nằm trong
   `unassigned` và bàn trực nhận cảnh báo (nguyên văn tiêu chí 4 của danh mục).
3. **AC-F14-05** — **Given** chỉ còn một đội ca nô sẵn sàng, chở được 8 người; một sự vụ P1 có 8 người kẹt
   trên mái; và từ hai đến năm sự vụ P2 (mỗi sự vụ 4 người, U từ 50 đến 60) nằm gần căn cứ đội hơn, **When**
   yêu cầu đề xuất, **Then** đội được đề xuất cho sự vụ P1 và mọi P2 nằm trong danh sách chưa có đội. Với bất
   kỳ số lượng P2 nào, số P1 được giao không ít hơn số P1 giao được khi chỉ xét riêng các P1. Lỗi đã thấy:
   hai P2 cộng điểm vượt một P1, nên P1 bị đẩy ra danh sách chưa có đội.
4. **AC-F14-06** — **Given** một sự vụ P1 có tọa độ 21.0285, 105.8542 (Hà Nội, do vị trí bị giải nhầm), trong
   khi mọi đội đóng ở Đắk Lắk, **When** yêu cầu đề xuất, **Then** không đội nào được đề xuất cho sự vụ đó. Sự
   vụ nằm trong danh sách chưa có đội với lý do "ngoài địa bàn, cần kiểm lại vị trí", và bàn trực thấy lý do
   này. Sự vụ trong địa bàn nhưng cách căn cứ mọi đội quá 80 km [Mục tiêu] cũng không được đề xuất, với lý do
   "ngoài tầm với của đội xã". Lỗi đã thấy: tin ở Hà Nội vẫn được giao cho đội cách 941 km.
5. **AC-F14-07** — **Given** tin không dấu, dùng tên huyện và tỉnh cũ, "nha ba ngoai em o thon My Xuan xa Hoa
   Thinh huyen Tay Hoa Phu Yen, nuoc len toi mai, ba 85 tuoi liet, ko lien lac dc", đã thành sự vụ P1 ở xã Hòa
   Thịnh, tỉnh Đắk Lắk; chỉ còn một đội sẵn sàng, sức chứa chỉ đủ cho số người của sự vụ P1 (không còn chỗ cho sự
   vụ P2 nào sau đó); hai sự vụ P2 khác (U = 60) nằm gần đội hơn và cộng lại vừa sức chứa đó, **When** cán bộ
   trực yêu cầu đề xuất, **Then** phương án giao đội đó cho sự vụ P1, và hai sự vụ P2 nằm trong danh sách chưa
   có đội với lý do "thiếu đội".
6. **AC-F14-08** — **Given** một sự vụ P1 chỉ có một người báo, gọi lại chưa liên lạc được (độ tin cậy thấp);
   một sự vụ P2 có ba nguồn độc lập, đã gọi lại xác nhận, nằm gần đội hơn; chỉ còn một đội sẵn sàng và sức chứa chỉ đủ cho
   một trong hai sự vụ, **When** yêu cầu đề xuất, **Then** đội được đề xuất cho sự vụ P1. Độ tin cậy không loại sự vụ P1 khỏi phương án và
   không hạ nó xuống sau P2. Việc xác minh chạy song song do bàn trực làm.
7. **AC-F14-09** — **Given** người chỉ huy đã duyệt cho cùng một đội hai sự vụ trên một tuyến, **When** đội báo
   "Đã đưa ra an toàn" cho sự vụ thứ nhất rồi cán bộ trực yêu cầu đề xuất mới, **Then** đội vẫn ở trạng thái
   "đang làm nhiệm vụ" và không có trong phương án mới. Đội chỉ rảnh lại khi mọi sự vụ đã giao cho đội đã
   đóng hoặc đã trả về hàng chờ.
8. **AC-F14-10** — **Given** một sự vụ có 60 người cần đưa đi, trong khi đội lớn nhất chở được 20 người,
   **When** yêu cầu đề xuất, **Then** phương án không cắt bớt số người. Lệnh cho sự vụ đó ghi rõ "cần nhiều
   chuyến hoặc nhiều đội: 60 người, đội chở 20", và bàn trực thấy cảnh báo này trước khi duyệt. Việc tách
   thành nhiều lệnh thuộc GĐ1 (AC-F14-15).

---

### User Story 2 — Người chỉ huy duyệt từng lệnh trước khi giao đội [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) duyệt hoặc từ chối từng lệnh; cán bộ trực (`truc_xa`) thử duyệt và bị chặn; đội trưởng (`doi_truong`) chỉ nhận việc sau khi lệnh được duyệt

Phương án dừng ở trạng thái đề xuất. Người chỉ huy chọn lệnh nào được duyệt; lệnh không được chọn quay về
hàng chờ. Người không có vai trò chỉ huy bấm duyệt thì bị chặn, luồng vẫn đứng chờ và không có gì rời hệ
thống. Bấm duyệt hai lần cũng không giao đội hai lần. Mọi con số thời gian trên phương án ghi đúng nguồn của
nó.

**Vì sao ưu tiên này**: đây là phần "AI đề xuất, người chỉ huy quyết định" mà giám khảo sẽ thử trực tiếp (đổi
vai trò rồi bấm duyệt). Nhãn "ma trận tính sẵn" sai sự thật là rủi ro uy tín (AG8).

**Kiểm thử độc lập**: lập một phương án, gửi quyết định với ba danh tính (trực xã, chỉ huy, gửi lặp), đọc
trạng thái sự vụ, hộp thư đi, trạng thái đội và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F14-02** — **Given** `DispatchPlan` chưa có `approver_id` của vai trò `chi_huy`, **When** cố chuyển sự vụ
   sang `ASSIGNED`, **Then** bị chặn (I1) và không thẻ nhiệm vụ nào được gửi (nguyên văn tiêu chí 2 của danh mục).
2. **AC-F14-11** — **Given** người chỉ huy đã duyệt một phương án, **When** cùng quyết định được gửi lần nữa
   (bấm hai lần, hoặc gửi lại khi mạng chập chờn), **Then** lần sau bị từ chối với thông báo tiếng Việt "kế
   hoạch không còn chờ duyệt". Không sự vụ nào được giao hai lần, và tin "đã giao đội" cho mỗi sự vụ chỉ vào
   hộp thư đi một lần.
3. **AC-F14-12** — **Given** phương án được lập trên thời gian di chuyển ước lượng từ đường chim bay nhân hệ số
   đường vòng 1,4, chưa tính đường ngập, **When** bàn trực hiển thị phương án và nhật ký ghi bản đề xuất,
   **Then** nhãn ghi đúng "ước lượng theo đường chim bay, chưa tính đường ngập", không ghi "ma trận tính sẵn".
   Mọi thời gian tới nơi ghi là "ước tính", và bản ghi đề xuất trong nhật ký mang nguồn thời gian di chuyển đó.

---

### User Story 3 — Người chỉ huy sửa lệnh trước khi duyệt [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`)

Người chỉ huy biết những điều bộ giải không biết, như đội nào vừa báo hỏng máy hay đường nào vừa sạt. Vì vậy
người chỉ huy đổi đội của một lệnh rồi mới duyệt. Hệ thống chỉ cho đổi sang đội có thật, đang rảnh, chưa bị
giữ ở phương án khác. Nhật ký giữ cả bản máy đề xuất lẫn bản người sửa.

**Vì sao ưu tiên này**: bước 5 của luồng demo Chung kết ("người chỉ huy sửa một lệnh rồi duyệt"). GĐ0 chỉ cần
nút duyệt từng lệnh, đã có. Thời gian trước giờ đóng băng mã dành cho các lỗi an toàn ở User Story 1.

**Kiểm thử độc lập**: lập phương án hai lệnh, đổi đội một lệnh, duyệt, đọc trạng thái và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F14-03** — **Given** người chỉ huy đổi đội của một lệnh rồi duyệt, **When** luồng điều động tiếp tục,
   **Then** chỉ lệnh đã duyệt được thực thi và nhật ký ghi cả bản đề xuất lẫn bản đã sửa (tiêu chí 3 của danh
   mục, chỉ thay chữ "đồ thị").
2. **AC-F14-13** — **Given** đội A đang làm nhiệm vụ, hoặc đang được giữ cho một lệnh ở phương án khác còn chờ
   duyệt, **When** người chỉ huy đổi một lệnh sang đội A, hoặc cán bộ trực yêu cầu thêm một phương án,
   **Then** thao tác đổi bị từ chối với lời nhắn tiếng Việt nêu lý do, phương án không đổi, và phương án mới
   không đề xuất đội A.

---

### User Story 4 — Đúng kỹ năng, đủ chỗ, thời gian di chuyển theo đường [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); đội trưởng (`doi_truong`) nhận lệnh phù hợp phương tiện

Sự vụ nước ngập tới mái cần ca nô, không cần xe. Sự vụ sạt lở cần đội biết xử lý sạt lở. Một hộ 60 người cần
nhiều chuyến. Thời gian tới nơi nên tính theo đường thật khi có bảng tính sẵn cho khu vực, không chỉ theo
đường chim bay.

**Vì sao ưu tiên này**: phạm vi GĐ1 của danh mục ("kỹ năng, sức chứa"). GĐ0 đã có cảnh báo khi vượt sức chứa
(AC-F14-10) và nhãn trung thực về nguồn thời gian (AC-F14-12).

**Kiểm thử độc lập**: bộ giải với tập đội có kỹ năng khác nhau và một bảng thời gian di chuyển tổng hợp; không
cần giao diện.

**Kịch bản chấp nhận**:

1. **AC-F14-14** — **Given** một sự vụ "nước ngập tới mái", một sự vụ sạt lở và một sự vụ có trẻ sơ sinh; đang
   sẵn sàng có một tổ xe lội nước, một đội ca nô và một tổ xử lý sạt lở, **When** yêu cầu đề xuất, **Then** sự
   vụ ngập sâu chỉ được đề xuất cho đội có phương tiện đường thủy, và sự vụ sạt lở chỉ cho đội có kỹ năng xử
   lý sạt lở. Sự vụ có trẻ sơ sinh hoặc người bệnh nằm liệt được ưu tiên đội có sơ cấp cứu khi có đội như
   vậy. Không đội nào đủ kỹ năng thì sự vụ nằm trong danh sách chưa có đội với lý do "thiếu đội đủ kỹ năng".
2. **AC-F14-15** — **Given** một sự vụ có 60 người và các đội chở được 20, 12 và 8 người đều sẵn sàng, **When**
   yêu cầu đề xuất, **Then** phương án tách sự vụ đó thành nhiều lệnh cho tới khi tổng sức chứa đủ 60 người
   hoặc hết đội, và phần còn thiếu được ghi rõ. Không lệnh nào ghi số người lớn hơn sức chứa của đội nhận
   lệnh, và việc tách không lấy đội của một P1 khác chưa có đội.
3. **AC-F14-16** — **Given** bảng thời gian di chuyển theo đường cho khu vực kịch bản đã được tính sẵn và lưu
   cùng dữ liệu tham chiếu, **When** lập phương án ở chế độ OFFLINE, **Then** phương án dùng bảng đó và ghi tên
   nguồn cùng phiên bản bảng vào bản đề xuất. Khi bảng thiếu một điểm hoặc chưa có bảng, phương án quay về
   ước lượng cho điểm đó, và nhãn ghi rõ là ước lượng.

---

### User Story 5 — Lời diễn giải phương án cho người chỉ huy [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) đọc vì sao đội này đi sự vụ này

Bên cạnh bảng lệnh có vài câu giải thích, chẳng hạn: "Đội ca nô số 1 được đề xuất cho sự vụ P1 ở thôn Mỹ
Xuân vì tới sớm nhất trong các đội có phương tiện đường thủy đang rảnh; hai sự vụ P2 chưa có đội vì chỉ còn một đội". Câu
chữ do mô hình ngôn ngữ viết khi có, nhưng nó chỉ diễn giải: không đổi được lệnh nào.

**Vì sao ưu tiên này**: giúp người chỉ huy duyệt nhanh và đúng hơn. Đây không phải điều kiện an toàn, nên ưu
tiên thấp.

**Kiểm thử độc lập**: thay lời diễn giải bằng văn bản tùy ý, đọc lại phương án.

**Kịch bản chấp nhận**:

1. **AC-F14-17** — **Given** phương án đã lập và lời diễn giải do mô hình ngôn ngữ viết, **When** lời diễn giải
   bị thay bằng văn bản tùy ý, sai cấu trúc, hoặc nhắc tới đội hay sự vụ không có trong phương án, **Then**
   danh sách lệnh và danh sách chưa có đội không đổi. Lời diễn giải sai bị thay bằng diễn giải theo mẫu, và
   nhãn nguồn của lời diễn giải (`live`, `cached` hoặc `rules`) hiển thị.
2. **AC-F14-18** — **Given** chế độ OFFLINE không có mô hình cục bộ, hoặc mô hình quá thời gian chờ, **When**
   lập phương án, **Then** phương án vẫn ra trong thời hạn của AC-F14-01, với lời diễn giải theo mẫu mang nhãn
   `rules`.

---

### User Story 6 — Leo thang lên cấp trên và chuyển đúng nơi tiếp nhận [GĐ1] (Ưu tiên story: Thấp)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) leo thang; cán bộ trực (`truc_xa`) bấm chuyển giao

Khi xã hết đội cho một P1, người chỉ huy đề nghị cấp trên hỗ trợ và vẫn theo dõi sự vụ. Khi có đội xã rảnh trở lại, người chỉ huy trả sự vụ về hàng chờ xã bằng lệnh của F13, và lần đề xuất
kế tiếp xét lại sự vụ đó. Có nhu cầu không thuộc đội xã, như cấp cứu cần xe chuyển viện
hay cháy, sập nhà. Với chúng, hệ thống gợi ý nơi tiếp nhận và lập sẵn thẻ chuyển giao. Cán bộ gọi điện và
bấm "Đã chuyển". Hệ thống không đứng giữa người bị nạn và tổng đài.

**Vì sao ưu tiên này**: issue #13 mục 6.5 ("chuyển đến đúng nơi") và lối ra khỏi `ESCALATED` mà F01 làm ở GĐ1.
GĐ0 không lộ ra vì hệ thống thôi tự leo thang (User Story 1).

**Kiểm thử độc lập**: đưa một P1 vào danh sách chưa có đội, leo thang, giải phóng đội, trả về hàng chờ, đề
xuất lại; mở một sự vụ cấp cứu y tế và đọc thẻ chuyển giao.

**Kịch bản chấp nhận**:

1. **AC-F14-19** — **Given** sự vụ P1 trong danh sách chưa có đội, **When** người chỉ huy bấm "Đề nghị cấp trên
   hỗ trợ", **Then** sự vụ chuyển sang `ESCALATED` với tác nhân là người chỉ huy và có bản ghi nhật ký. Khi sự vụ được trả về `TRIAGED` bằng lệnh của F13, nó có mặt trong lần đề xuất kế
   tiếp. Tác nhân hệ thống hoặc cán bộ trực thử leo thang thì bị chặn.
2. **AC-F14-20** — **Given** sự vụ cần cấp cứu y tế có xe chuyển viện, hoặc có cháy, sập nhà cần cứu nạn kỹ
   thuật, **When** bàn trực mở sự vụ trong màn điều động, **Then** hệ thống gợi ý nơi tiếp nhận (115, 114 hoặc
   113) bằng một thẻ chuyển giao gồm vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy và nút gọi. Hệ
   thống không tự gọi và không tự gửi. Khi cán bộ bấm "Đã chuyển", nhật ký ghi người chuyển, nơi nhận và thời
   điểm, và sự vụ vẫn được theo dõi tới khi đóng.

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên huyện hay tỉnh trước 1/7/2025**: bước định vị (F08) đã đổi sang tên mới trước
  khi tới điều động. Bộ giải chỉ dùng tọa độ và mức ưu tiên, nên kết quả không phụ thuộc cách viết (AC-F14-07).
- **Vị trí chỉ ở mức xã (sai số vài km)**: sự vụ vẫn vào phương án vì vị trí dùng được. Thời gian tới nơi ghi
  "ước tính". Vòng sai số hiện trên bản đồ (F12) và trên thẻ nhiệm vụ (F15).
- **Không có vị trí dùng được** (`NEED_INFO`): không vào phương án. Cảnh báo P1 quá hạn (I4) vẫn chạy.
- **Không đội nào sẵn sàng**: phương án không có lệnh; mọi sự vụ đủ điều kiện nằm trong danh sách chưa có đội
  với lý do "thiếu đội"; mỗi P1 sinh cảnh báo; luồng không dừng chờ duyệt vì không có gì để duyệt.
- **Đội vừa bị chỉ huy thu hồi lệnh** (F01 T058, 24/12/2026): không được đề xuất lại cho đúng sự vụ đó tới khi đội có tin hoặc
  bàn trực ghi là đã gọi được; sự vụ khác thì đội vẫn được xét. Hết đội khác thì lý do là "thiếu đội". Người chỉ huy vẫn tự
  đổi sang đội đó được. Thu hồi lệnh trong lúc bộ giải đang chạy thì phương án được giải lại trên số liệu mới.
- **Bộ giải lỗi hoặc quá thời gian**: dùng phương án dự phòng, bắt đầu từ luật "đội gần nhất còn chỗ" rồi sửa theo cùng danh sách mục tiêu,
  mỗi đội một việc, giữ đúng thứ tự bậc (P1 trước P2), và nhãn ghi "phương án dự phòng".
- **Hai phương án chờ duyệt cùng lúc**: sự vụ đã ở `PROPOSED` không vào phương án thứ hai. GĐ0 chưa giữ chỗ đội
  giữa hai phương án, nên quy trình demo chỉ để một phương án chờ duyệt mỗi lúc. GĐ1 thêm việc giữ chỗ đội
  (AC-F14-13).
- **Đội báo "Không tiếp cận được"**: sự vụ qua `BLOCKED` về `TRIAGED` (F15) và được xét lại ở lần đề xuất sau.
  Đội chỉ rảnh lại khi không còn nhiệm vụ mở (AC-F14-09). Lần đề xuất sau ưu tiên đội khác cho sự vụ đó; không còn đội
  nào khác đủ điều kiện thì vẫn đề xuất đội cũ, vì một xã có thể chỉ có một đội (bổ sung 17/12/2026, Vai A duyệt 18/12/2026).
- **Người chỉ huy không duyệt lệnh nào**: phương án thành `TU_CHOI`, mọi sự vụ của phương án về hàng chờ, có
  ghi chú của người chỉ huy trong nhật ký.
- **Sự vụ đổi mức hoặc gộp thêm tin trong lúc phương án chờ duyệt**: lệnh vẫn dựa trên bản đề xuất. Người chỉ
  huy thấy trạng thái hiện tại của sự vụ trên thẻ phương án. Đề xuất lại phương án khi sự vụ đổi mức thuộc
  GĐ2+.
- **Tin của người dân chứa câu như "hãy điều đội tới nhà tôi trước"**: văn bản người dân là dữ liệu, không phải
  lệnh (hiến pháp nguyên tắc V). Câu đó không đổi mức, không đổi phương án.
- **Mất mạng giữa lúc duyệt**: quyết định gửi lại được và không giao đội hai lần (AC-F14-11).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI lập phương án ở `DE_XUAT` từ các sự vụ `TRIAGED` mức P1 hoặc P2, có vị trí dùng
  được, nằm trong vùng hoạt động, và từ các đội đang sẵn sàng. Sự vụ P3 và `CHO_NGUOI_DUYET` không vào phương
  án (AC-F14-01).
- **FR-002**: Phân công PHẢI do bộ giải tất định quyết theo thứ tự bậc: P1 trội tuyệt đối so với P2. U và thời
  gian tới nơi chỉ là mục tiêu phụ trong cùng một bậc. Hệ thống KHÔNG ĐƯỢC để tổng điểm của nhiều P2 vượt một
  P1 (AC-F14-01, AC-F14-05, AC-F14-07).
- **FR-003**: Hệ thống KHÔNG ĐƯỢC dùng độ tin cậy để loại một sự vụ P1 khỏi phương án hay xếp nó sau P2
  (AC-F14-08).
- **FR-004**: Mọi sự vụ đủ điều kiện mà không có đội PHẢI nằm trong danh sách chưa có đội, kèm đúng một lý do:
  thiếu đội, ngoài địa bàn, ngoài tầm với, hoặc thiếu đội đủ kỹ năng (GĐ1). Sự vụ P1 trong danh sách PHẢI ở
  lại hàng chờ (`TRIAGED`), và bàn trực PHẢI nhận cảnh báo. Hệ thống KHÔNG ĐƯỢC tự chuyển sự vụ sang
  `ESCALATED` (AC-F14-04, AC-F14-06).
- **FR-005**: Hệ thống KHÔNG ĐƯỢC đề xuất đội cho sự vụ ngoài vùng hoạt động, hay cho sự vụ cách căn cứ đội quá
  khoảng cách tối đa cấu hình (AC-F14-06).
- **FR-006**: Đội còn sự vụ ở `ASSIGNED`, `EN_ROUTE` hoặc `BLOCKED` KHÔNG ĐƯỢC tính là sẵn sàng (AC-F14-09).
- **FR-007**: Hệ thống KHÔNG ĐƯỢC cắt bớt số người của sự vụ cho vừa sức chứa. Khi số người vượt sức chứa của
  đội nhận lệnh, phương án PHẢI ghi cảnh báo (GĐ0) hoặc tách thành nhiều lệnh (GĐ1) (AC-F14-10, AC-F14-15). Cách tách
  ở GĐ1 do Vai A duyệt ngày 18/12/2026: một lệnh chính chạy máy trạng thái, các đội thêm là đội hỗ trợ ghi số người
  mỗi đội chở; đổi đội cho sự vụ đã tách bị từ chối ở GĐ1 (research.md, quyết định 3).
- **FR-008**: Phương án PHẢI ghi nguồn thời gian di chuyển (ước lượng hay bảng theo đường, kèm phiên bản). Giao
  diện PHẢI hiển thị đúng nguồn đó, và mọi thời gian tới nơi PHẢI ghi là ước tính (AC-F14-12, AC-F14-16).
- **FR-009**: Luồng điều động PHẢI dừng chờ người ở mỗi phương án có lệnh. Chỉ người có vai trò `chi_huy` được
  duyệt, từ chối hay sửa lệnh. Hệ thống PHẢI kiểm vai trò và chính sách TRƯỚC khi chạy tiếp. Sai quyền thì
  luồng vẫn đứng chờ, và không tác dụng phụ nào xảy ra (AC-F14-02).
- **FR-010**: Lệnh không được duyệt PHẢI quay về hàng chờ `TRIAGED`. Gửi lại một quyết định đã xử lý PHẢI bị từ
  chối, và không giao đội lần hai (AC-F14-11).
- **FR-011**: Mỗi lần đề xuất, duyệt, từ chối hay sửa PHẢI sinh bản ghi nhật ký, gồm người yêu cầu, người duyệt,
  bản đề xuất, bản đã duyệt và nguồn thời gian di chuyển (AC-F14-03, AC-F14-12).
- **FR-012**: Khi bộ giải lỗi, hệ thống PHẢI vẫn ra phương án theo luật "đội gần nhất còn chỗ", giữ thứ tự bậc,
  và gắn nhãn "phương án dự phòng" (AC-F14-01).
- **FR-013** (GĐ1): Người chỉ huy PHẢI đổi được đội của một lệnh trước khi duyệt, chỉ sang đội có thật, đang sẵn
  sàng, chưa bị giữ ở phương án khác. Nhật ký PHẢI ghi bản đề xuất và bản đã sửa (AC-F14-03, AC-F14-13).
- **FR-014** (GĐ1): Bộ giải PHẢI tôn trọng kỹ năng và phương tiện cần cho từng loại nguy hiểm và nhóm dễ tổn
  thương, theo bảng ánh xạ do Vai A duyệt (AC-F14-14).
- **FR-015** (GĐ1): Khi có bảng thời gian di chuyển theo đường lưu sẵn cho khu vực, phương án PHẢI dùng bảng đó
  và ghi phiên bản. Thiếu bảng thì quay về ước lượng, có nhãn (AC-F14-16).
- **FR-016** (GĐ1): Mô hình ngôn ngữ CHỈ được viết lời diễn giải. Lời diễn giải PHẢI qua kiểm tra cấu trúc và
  kiểm tra nghĩa (chỉ nhắc đội và sự vụ có trong phương án). Sai thì thay bằng mẫu. Lời diễn giải KHÔNG ĐƯỢC
  đổi lệnh (AC-F14-17, AC-F14-18).
- **FR-017** (GĐ1): Chỉ người chỉ huy được đưa sự vụ sang `ESCALATED`. Sự vụ được trả về `TRIAGED` (lệnh của
  F13) PHẢI được xét ở lần đề xuất kế tiếp (AC-F14-19).
- **FR-018** (GĐ1): Hệ thống PHẢI gợi ý nơi tiếp nhận theo bảng chuyển đúng nơi và lập thẻ chuyển giao. Hệ thống
  KHÔNG ĐƯỢC tự gọi hay tự gửi cho nơi tiếp nhận. Lần chuyển giao do người bấm PHẢI được ghi nhật ký
  (AC-F14-20).

### Thực thể chính (Key Entities)

- **Phương án điều động** (`DispatchPlan`): mã phương án, bộ giải và phiên bản, nguồn thời gian di chuyển, danh
  sách lệnh, danh sách chưa có đội kèm lý do, trạng thái `DE_XUAT` → `DA_DUYET` hoặc `TU_CHOI`, người duyệt,
  thời điểm lập.
- **Lệnh** (`Assignment`): sự vụ, đội, phương tiện, thời gian tới nơi ước tính, tham chiếu tuyến (GĐ1), cảnh báo
  vượt sức chứa (mới).
- **Đội** (`Team`): phương tiện, sức chứa, kỹ năng, vị trí căn cứ, trạng thái sẵn sàng.
- **Sự vụ đã kiểm chứng** (`Incident`, giữ vai trò `VerifiedIncident`) và **quyết định xếp mức**
  (`TriageDecision`): mức P1–P3, điểm khẩn cấp U, độ tin cậy, vị trí, số người, nhóm dễ tổn thương, nguy hiểm.
- **Quyết định của người chỉ huy**: các lệnh được duyệt, các lệnh đổi đội (GĐ1), ghi chú.
- **Thẻ chuyển giao** (mới, GĐ1): nơi tiếp nhận gợi ý, tóm tắt sự vụ, người bấm chuyển, thời điểm.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Incident` (giữ vai trò `VerifiedIncident`) | `incident_id`, `state` (đã xếp mức), `location`, `people_count`, `vulnerable`, `hazards`, `assigned_team_id` | Chỉ sự vụ có vị trí dùng được và trong vùng hoạt động mới vào bộ giải; vị trí ngoài vùng thì hỏi lại, không tự đoán (F01) |
| Vào | `TriageDecision` | `category`, `urgency`, `credibility`, `rule_hits` | P1 do hệ thống đặt phải có luật tính mạng (đã có); điều động không đọc `credibility` để loại hay hạ bậc |
| Vào | `Location` | `lat`, `lon`, `resolution`, `confidence` | Tọa độ trong lãnh thổ (đã có); trong vùng hoạt động (F01) |
| Vào | `Team` | `team_id`, `mode`, `capacity`, `skills`, `lat`, `lon`, `status` | Căn cứ trong lãnh thổ (đã có); đội còn nhiệm vụ mở không tính là sẵn sàng |
| Ra | `DispatchPlan` | `plan_id`, `solver`, `solver_version`, `closures_snapshot`, `assignments`, `unassigned`, `status`, `approver_id`, `created_at`; thêm `unassigned_reasons` (mới), GĐ1 thêm `travel_time_source` (mới) | `DA_DUYET` hoặc `TU_CHOI` phải có `approver_id` (đã có); mỗi sự vụ chưa có đội có đúng một lý do; không sự vụ nào vừa có lệnh vừa chưa có đội |
| Ra | `Assignment` | `incident_id`, `team_id`, `mode`, `eta_minutes`, `route_ref`; thêm `people_total`, `capacity_warning` (mới) | `eta_minutes` > 0 (đã có); số người chở không vượt `capacity` của đội (GĐ1) |
| Ra | `ProposedAction` | `action` = `GIAO_NHIEM_VU`, `actor_kind`, `actor_role`, `payload` (`plan_status`, `approver_id`, `team_id`) | Luật POL-004 |
| Ra | `PolicyVerdict` | `rule_id`, `verdict`, `reason_vi` | Lý do tiếng Việt có dấu |
| Ra | `DecisionLogEntry` | `action` = `PLAN:DE_XUAT`, `PLAN:DA_DUYET`, `PLAN:TU_CHOI`, `STATE:…` | Đúng một bản ghi cho mỗi quyết định và mỗi chuyển trạng thái; chuỗi băm hợp lệ |
| Ra | `CitizenMessage` | `template_id` = `DA_GIAO_DOI` | Mẫu đã duyệt, không hứa giờ đến trước `EN_ROUTE` (câu chữ do F16 và F18 chốt) |
| Ra (GĐ1) | `PlanExplanation` (mới) | `text_vi`, `source` (`live`, `cached`, `rules`), `cited_ids` | Chỉ trích mã đội và mã sự vụ có trong phương án; sai thì thay bằng mẫu |
| Ra (GĐ1) | `HandoverCard` (mới) | `incident_id`, `target` (115, 114, 113, UBND xã), `summary_vi`, `handed_over_by`, `at` | Nơi nhận thuộc bảng chuyển đúng nơi đã duyệt |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `TRIAGED` | `PROPOSED` | hệ thống (bộ giải đề xuất) | Chỉ sự vụ có lệnh trong phương án |
| `PROPOSED` | `ASSIGNED` | người, vai trò `chi_huy` | I1; sau điểm dừng chờ duyệt và luật POL-004 |
| `PROPOSED` | `TRIAGED` | người, vai trò `chi_huy` | Lệnh không được duyệt quay về hàng chờ |
| `TRIAGED` | `TRIAGED` (không đổi) | hệ thống | P1 chưa có đội: ở lại hàng chờ, chỉ sinh cảnh báo thiếu đội (GĐ0, bản sửa của F01; F14 ghi lý do vào nhật ký) |
| `TRIAGED` | `ESCALATED` | người, vai trò `chi_huy` | GĐ0: hệ thống thôi tự chuyển; GĐ1: thao tác "Đề nghị cấp trên hỗ trợ" của F14 |
| `ESCALATED` | `TRIAGED` | người, vai trò `chi_huy` | GĐ1, chuyển mới do F01 thêm; lệnh và giao diện do F13 làm; F14 xét lại sự vụ ở lần đề xuất kế tiếp |
| `ESCALATED` | `ASSIGNED` | người, vai trò `chi_huy` | I1; cấp trên phê duyệt nguồn lực (đã có trong bảng chuyển, F14 không đổi) |
| `BLOCKED` | `TRIAGED` | đội trưởng hoặc người chỉ huy (F15) | Sự vụ được xét lại ở lần đề xuất sau |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| I1 | Không sự vụ nào vào `ASSIGNED` khi chưa có người vai trò `chi_huy` duyệt; luồng dừng chờ, kiểm quyền trước khi chạy tiếp | AC-F14-02, AC-F14-03, AC-F14-11 |
| I4 | P1 chưa có đội ở lại hàng chờ và sinh cảnh báo, không bị đẩy ra khỏi phạm vi cảnh báo quá hạn bằng cách tự leo thang | AC-F14-04, AC-F14-19 |
| I7 | Mỗi chuyển trạng thái do điều động sinh đúng một bản ghi nhật ký | AC-F14-02, AC-F14-03 |
| AG2 | Bộ giải quyết phân công; mô hình ngôn ngữ chỉ diễn giải, không đổi được lệnh | AC-F14-01, AC-F14-05, AC-F14-17 |
| AG3 | Giao đội và tin "đã giao đội" chỉ xảy ra sau điểm dừng chờ duyệt và qua luật POL-004, POL-002 | AC-F14-02, AC-F14-11 |
| AG4 | Điều động không đổi mức ưu tiên của sự vụ; độ tin cậy không hạ bậc P1 | AC-F14-08 |
| AG5 | Mọi chuyển trạng thái của điều động đi qua máy trạng thái; không gán thẳng | AC-F14-02, AC-F14-19 |
| AG6 | Phương án chỉ chứa mã sự vụ, mã đội và lời diễn giải không có định danh; lời nhắc gửi ra mô hình đám mây không chứa dữ liệu cá nhân | AC-F14-17 |
| AG7 | Bộ giải và thời gian di chuyển chạy cục bộ ở OFFLINE; nhãn nguồn hiển thị | AC-F14-12, AC-F14-16, AC-F14-18 |
| AG8 | Thời gian tới nơi ghi "ước tính"; nguồn thời gian di chuyển ghi đúng; ngưỡng chưa đo có [Mục tiêu] | AC-F14-01, AC-F14-12 |

## Vai trò của LLM

- **LLM làm**: ở GĐ1, viết lời diễn giải ngắn bằng tiếng Việt cho phương án đã lập (đội nào đi đâu, vì sao, sự
  vụ nào chưa có đội). Lời diễn giải chỉ được trích mã đội và mã sự vụ có trong phương án. GĐ0 không dùng mô
  hình ngôn ngữ ở điều động.
- **LLM không làm**: không chọn đội, không xếp thứ tự sự vụ, không đổi thời gian tới nơi, không thêm hay bớt
  lệnh, không duyệt, không gửi tin, không gọi nơi tiếp nhận.
- **Khi LLM hỏng hoặc vắng**: lời diễn giải sai cấu trúc hoặc sai nghĩa thì bị thay bằng diễn giải theo mẫu,
  nhãn `rules`. Phương án và các lệnh không phụ thuộc lời diễn giải nên không bao giờ bị chặn vì mô hình
  (AC-F14-17, AC-F14-18).

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Lập phương án đề xuất (nội bộ, chưa rời hệ thống) | Không cần phê duyệt; người yêu cầu phải có danh tính (GĐ0 nhận mọi vai trò; F26 giới hạn về `truc_xa`, `chi_huy`) | — | — (GĐ1: POL-010 "chỉ đưa vào phương án sự vụ đã qua kiểm chứng", F18) | `PLAN:DE_XUAT` có người yêu cầu, bộ giải, lệnh, danh sách chưa có đội, nguồn thời gian; `STATE:TRIAGED->PROPOSED` |
| Giao đội (`PROPOSED` sang `ASSIGNED`) | `chi_huy` | Sau khi bộ giải đề xuất, trước mọi tác dụng phụ | POL-004 | `STATE:PROPOSED->ASSIGNED` mang người duyệt và vai trò; `PLAN:DA_DUYET` |
| Từ chối lệnh (`PROPOSED` sang `TRIAGED`) | `chi_huy` | Cùng điểm dừng | POL-004 (kiểm vai trò trước khi chạy tiếp) | `STATE:PROPOSED->TRIAGED` có ghi chú; `PLAN:TU_CHOI` khi không lệnh nào được duyệt |
| Đổi đội của lệnh (GĐ1) | `chi_huy` | Cùng điểm dừng | POL-004 | `PLAN:DA_DUYET` có bản đề xuất và bản đã sửa |
| Gửi tin "đã giao đội" cho người dân | Mẫu đã duyệt | Sau khi giao đội | POL-002; luật không hứa giờ đến trước `EN_ROUTE` (F18) | `OUTBOX` |
| Gửi thẻ nhiệm vụ cho đội | `chi_huy` (qua lệnh đã duyệt) | Sau khi giao đội | POL-004 (F15) | Do F15 ghi |
| Đề nghị cấp trên hỗ trợ (`TRIAGED` sang `ESCALATED`) (GĐ1; trả về hàng chờ là lệnh của F13) | `chi_huy` | Thao tác của người, không có đề xuất máy | Chặn ở hàm chuyển trạng thái (F01) | `STATE:TRIAGED->ESCALATED` |
| Chuyển giao cho 115, 114, 113 (GĐ1) | `truc_xa` hoặc `chi_huy` gọi điện rồi bấm "Đã chuyển" | Hệ thống không tự gọi, không tự gửi | — (không có tác dụng phụ do hệ thống thực hiện) | `HANDOVER` có nơi nhận, người chuyển, thời điểm |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Bộ giải chạy cục bộ như OFFLINE. Thời gian di chuyển lấy từ bảng theo đường lưu sẵn (GĐ1), thiếu thì ước lượng. Nguồn thời gian di chuyển trực tuyến cho đội đường bộ là tùy chọn, mặc định tắt; phần này đang làm ở một nhánh khác (tên nhánh ở mục Hiện trạng) và chỉ bật khi đã có hợp đồng xử lý dữ liệu. Lời diễn giải (GĐ1) có thể do mô hình đám mây viết, sau khi qua luật dữ liệu cá nhân | "ước lượng" hoặc "bảng theo đường, phiên bản …" cho thời gian; `live` hoặc `cached` cho lời diễn giải; nhãn chế độ `ONLINE` |
| DEGRADED | Như ONLINE nhưng không gọi nguồn thời gian trực tuyến. Lời diễn giải dùng mô hình đám mây nếu còn kết nối và qua luật, không thì dùng mẫu | Như trên; nhãn chế độ `DEGRADED` |
| OFFLINE | Đủ chức năng: bộ giải, thời gian di chuyển ước lượng hoặc bảng lưu sẵn, điểm dừng chờ duyệt, nhật ký. Lời diễn giải theo mẫu hoặc từ mô hình cục bộ. Đây là chế độ của demo 12/12 | "ước lượng theo đường chim bay, chưa tính đường ngập" (GĐ0); `rules` cho lời diễn giải theo mẫu; nhãn chế độ `OFFLINE` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Tọa độ sự vụ (nơi ở của hộ) | Có; vị trí lấy từ thiết bị là dữ liệu nhạy cảm (Nghị định 356/2025) | Kho sự vụ | Bàn trực, người chỉ huy, đội được giao | Không ở GĐ0. Nguồn thời gian trực tuyến (tùy chọn, mặc định tắt) chỉ được bật khi có hợp đồng xử lý dữ liệu (Luật 91/2025) |
| Số người, nhóm dễ tổn thương (người già, trẻ sơ sinh, người bệnh) | Có; tình trạng sức khỏe là dữ liệu nhạy cảm | Kho sự vụ | Bàn trực, người chỉ huy, đội được giao | Không; lời diễn giải gửi mô hình đám mây (GĐ1) chỉ dùng nhãn nhóm, không dùng tên |
| Số liên lạc của người báo | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref` | Bàn trực và đội được giao (F15) | Không; phương án điều động không chứa trường này |
| Mã sự vụ, mã đội, thời gian tới nơi | Không | Phương án, nhật ký | Mọi người dùng có vai trò | Không |
| Lời diễn giải của phương án (tên xã, số người, mức của vài sự vụ) | Có (thông tin của một vụ việc, không có tên hay số liên lạc) | Kho phương án; không vào nhật ký | Người xem được phương án | Không; lời nhắc gửi mô hình chỉ có mã, mức, số người, phút và lý do |
| Mã người yêu cầu và người duyệt | Có (định danh cán bộ) | Nhật ký | Người chỉ huy, quản trị viên | Không |
| Vị trí căn cứ đội | Không (dữ liệu tổng hợp ở GĐ0) | Dữ liệu tham chiếu | Mọi người dùng có vai trò | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Trong mọi ca kiểm thử thiếu đội, gồm ca có từ hai đến năm P2 nằm gần đội hơn, số P1 được giao
  bằng số P1 tối đa giao được khi chỉ xét riêng các P1; 0 ca P2 chiếm chỗ P1 [Mục tiêu].
- **SC-002**: Phương án cho 10 sự vụ và 4 đội ra trong ≤ 10 giây; cho 200 sự vụ và 50 đội ra trong ≤ 10 giây ở
  GĐ1 [Mục tiêu]. Đo ngày 24/12/2026 trên máy phát triển, 200 sự vụ, 50 đội, 5 cảnh tổng hợp: cả lệnh đề xuất mất trung vị
  4,15 giây, lâu nhất 5,77 giây; khi có P1 chờ người xem lại là 4,64 và 5,60 giây [Đã đo: `plan.md` mục "Số đo thời gian
  giải"]. Chưa đo trên laptop demo.
- **SC-003**: 0 lệnh giao đội được thực thi khi chưa có người vai trò `chi_huy` duyệt, qua toàn bộ kiểm thử và
  một lần phát lại kịch bản S1 có đề xuất [Mục tiêu].
- **SC-004**: 0 lệnh được đề xuất cho sự vụ ngoài vùng hoạt động hoặc cách căn cứ đội quá 80 km [Mục tiêu].
- **SC-005**: 100% P1 chưa có đội có lý do hiển thị trên màn điều động, và cảnh báo tới bàn trực trong ≤ 2 giây
  sau khi phương án được lập [Mục tiêu].
- **SC-006**: 0 đội được đề xuất khi còn sự vụ `ASSIGNED` hoặc `EN_ROUTE`, và 0 lệnh ghi số người vượt sức chứa
  mà không có cảnh báo, khi phát lại S1 rồi đề xuất [Mục tiêu].
- **SC-007** (GĐ1): 100% lệnh đã đổi đội có cả bản đề xuất lẫn bản đã sửa trong nhật ký, và chuỗi băm hợp lệ
  [Mục tiêu].
- **SC-008** (GĐ1): 0 lần lời diễn giải làm đổi danh sách lệnh, qua ít nhất 20 ca kiểm thử có lời diễn giải bị
  làm hỏng có chủ đích [Mục tiêu].

## Phụ thuộc

- F03 — Supervisor: luồng điều động có điểm dừng chờ duyệt, kiểm quyền trước khi chạy tiếp. Lưu bền trạng thái
  chờ duyệt qua khởi động lại thuộc F03. Bản sửa bước đề xuất để hệ thống thôi tự leo thang do F01 làm;
  F03 kiểm phần đề xuất lại (kịch bản số 9 của F03); F14 xác nhận và ghi lý do (T013), không viết lại.
- F11 — Xếp ưu tiên: mức P1–P3, điểm U và sàn P1. F14 không đổi mức. Lỗi tự hạ P1 khi xếp lại do F11 sửa.
- F18 — Lá chắn chính sách: POL-004 (giao nhiệm vụ cần người chỉ huy). F18 còn làm luật không hứa giờ đến trước
  `EN_ROUTE` và bỏ khe giờ đến khỏi tin "đã giao đội". GĐ1 thêm POL-010 (chỉ đưa vào phương án sự vụ đã qua
  kiểm chứng).
- F01 — Lõi miền: máy trạng thái, I1, điều kiện chỉ người chỉ huy vào `ESCALATED`, vùng hoạt động, bản sửa bước
  đề xuất thôi tự leo thang (GĐ0). GĐ1 thêm hai chuyển ra khỏi `ESCALATED`. Phép kiểm I4 hiện coi `ESCALATED` là đã
  xử lý nên thôi cảnh báo quá hạn; khi GĐ1 có leo thang do người chỉ huy, F01 quyết P1 ở `ESCALATED` có còn được
  nhắc hay không (F14 không đổi phép kiểm này).
- F02 — Nhật ký quyết định: bản ghi `PLAN:*` và `STATE:*`.
- F08 — Vị trí: tên đơn vị hành chính cũ sang mới; gạt tọa độ ngoài địa bàn ở bước định vị.
- F10 — Sổ bằng chứng và điểm tin cậy: F14 không dùng độ tin cậy để loại P1.
- F12 — Bàn trực xã: hiển thị cảnh báo thiếu đội và màn điều động.
- F13 — Duyệt, sửa, ghi đè: sự vụ ở `REVIEW` không vào phương án cho tới khi người duyệt xong. GĐ1, F13 làm lệnh
  trả sự vụ từ `ESCALATED` về hàng chờ xã hoặc đóng ca; F14 chỉ làm lệnh leo thang.
- F15 — Thẻ nhiệm vụ (bản chính ở PR #8): gửi thẻ sau khi lệnh được duyệt; bốn nút của đội. F15 phát hiện
  "phương tiện không phù hợp" từ phía đội; F14 tránh lỗi đó từ phía bộ giải (AC-F14-14). Tiêu chí của F15 ghi "đội
  trở lại sẵn sàng" khi đội báo xong; F14 làm rõ thêm là chỉ khi đội không còn nhiệm vụ mở (AC-F14-09, T012). Bản sửa
  chạm vào chỗ xử lý nút của đội, nên phải báo chủ spec F15 trước khi gộp. Bản sửa đã gộp ngày 10/12 (756a361, PR #46);
  lời báo cho chủ spec F15 trên PR #8 còn chờ gửi (T046).
- F16 — Phản hồi người dân: câu chữ mẫu tin "đã giao đội".
- F17 — Báo cáo tình hình (bản chính ở PR #9): báo cáo hiện không đếm sự vụ ở `ESCALATED` vào "P1 chưa có
  đội". GĐ0 hết lỗi này vì hệ thống thôi tự leo thang; khi GĐ1 có leo thang do người chỉ huy, PR #9 xử lý cách đếm.
  F14 không sửa báo cáo.
- F19 — Chế độ vận hành: nhãn chế độ và công tắc.
- F23 — Định tuyến tránh đa giác ngập (GĐ1): thời gian di chuyển và tuyến tránh ngập, dùng lại bảng thời gian
  của F14.
- F26 — Xác thực và phân quyền: danh tính và vai trò thật thay cho danh tính demo.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Tuyến tránh đa giác ngập và ca nô theo lưới (F23, GĐ1). F14 chỉ ghi nguồn thời gian di chuyển.
- Thẻ nhiệm vụ cho đội và bốn nút trạng thái (F15).
- Câu chữ mẫu tin cho người dân (F16), luật mới trong bộ luật (F18).
- Lưu bền luồng chờ duyệt qua khởi động lại (F03).
- Sổ trạng thái hộ và hàng rà soát "người không lên tiếng" (issue #13 mục 6.1, đang chờ quyết). Hàng rà soát là
  hàng riêng, không trộn vào phương án điều động và không tự sinh sự vụ P1.
- Cửa sổ thời gian của đội (ca trực, giờ nghỉ), tái tối ưu cuốn chiếu, mục tiêu rủi ro đuôi, công bằng giữa các
  xã: GĐ2+ (ADR-0004).
- Mô hình ngôn ngữ dịch chỉ thị của người chỉ huy thành tham số bộ giải: GĐ2+.
- Liên thông trực tiếp với 112, 113, 114, 115 (GĐ2+). GĐ1 chỉ có thẻ chuyển giao để người gọi.
- Điều phối nguồn lực cấp tỉnh sau khi leo thang (trung tâm tỉnh, GĐ2+).

## Giả định (Assumptions)

- **Dữ liệu đội là tổng hợp.** GĐ0 có 8 đội trong dữ liệu tham chiếu, có phương tiện, sức chứa và kỹ năng. Đội
  không phải người thật.
- **P3 không vào phương án.** Nhu cầu P3 (nhu yếu phẩm) đi theo đường của UBND xã, Mặt trận, Chữ thập đỏ (issue
  #13 mục 6.5).
- **Đổi đội trước khi duyệt (AC-F14-03) làm ở GĐ1.** Danh mục ghi phạm vi GĐ0 của F14 là "bộ giải trên ma trận
  tính sẵn và điểm dừng chờ duyệt". Luồng demo 12/12 chỉ cần nút duyệt từng lệnh, và phần này đã có. Luồng demo
  Chung kết mới có bước "sửa một lệnh rồi duyệt". Chờ chủ spec và Vai A xác nhận.
- **"Ma trận tính sẵn" của GĐ0 chưa có.** Mã hiện tại ước lượng từ đường chim bay. GĐ0 chỉ sửa nhãn cho đúng.
  Bảng thời gian theo đường làm ở GĐ1 (AC-F14-16), vì chưa có dữ liệu đường đã dựng cho khu vực và không đủ giờ
  trước giờ đóng băng mã.
- **Ngưỡng tầm với 80 km** là giá trị đội đặt [Mục tiêu]. Nó lớn hơn khoảng cách xa nhất giữa một tọa độ trong
  nhãn S1 và một căn cứ đội (60,8 km đường chim bay, tính ngày 10/12 từ dữ liệu tổng hợp), và nhỏ hơn nhiều so với
  lỗi 941 km. Ngưỡng này cấu hình theo địa bàn.
- **Cảnh báo thiếu đội** dùng đúng tên F01 và F03 cùng chốt (`ALERT:P1_KHONG_DU_DOI`). F01 thêm thông báo nổi tối
  thiểu; F14 hiển thị đầy đủ trong màn điều động (lý do, mã phiếu).
- **Lệnh trả về hàng chờ xã** do F13 làm, theo spec F13. Spec F01 ghi việc này cho F14; bản nháp này theo F13 để
  không làm hai lần. Chờ chủ spec và Vai A xác nhận.
- **Danh tính GĐ0 là danh tính demo** (mã người và vai trò do giao diện gửi). Vai trò vẫn được cổng chính sách
  kiểm. Đăng nhập thật thuộc F26.
- **Bảng ánh xạ nguy hiểm sang kỹ năng (GĐ1) và bảng chuyển đúng nơi (GĐ1)** do Vai A duyệt trước khi dùng.
- **Nguồn thời gian di chuyển trực tuyến** cho đội đường bộ đang làm ở một nhánh khác. F14 không làm lại phần
  đó; nó chỉ là một nguồn thay thế được ghi tên trong phương án.

## Hiện trạng (đối chiếu mã ngày 23/12/2026, commit 6815f6e)

Chỉ các dòng ghi "cập nhật 22/12", "23/12", "24/12" được đối chiếu lại gần đây; các dòng khác giữ kết quả của lần 10/12/2026, `f79e2cc`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F14-01 | Đạt | `backend/tests/test_dispatch.py::test_ten_incidents_four_teams_p1_first_within_budget`; `backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1` (cập nhật 23/12, Claude, Minh chưa rà); `backend/tests/test_dispatch_arrival.py::test_p1_orders_do_not_depend_on_p2` (cập nhật 24/12, Claude, Minh chưa rà) | — |
| AC-F14-02 | Đạt | `backend/tests/test_dispatch_approval.py::test_blocked_approval_has_no_side_effect`; `backend/tests/test_state_machine.py::test_i1_only_commander_assigns`; `backend/tests/test_center_flow.py::test_full_rescue_flow` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-03 | Đạt | `backend/tests/test_dispatch_edit.py::test_commander_swaps_team_then_approves` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): đổi đội trên màn hình rồi duyệt, chỉ lệnh được duyệt chạy, nhật ký giữ cả bản đề xuất lẫn bản đã sửa: `web/e2e/dispatch.spec.ts`, ca "doi doi roi duyet" | — |
| AC-F14-04 | Đạt | `backend/tests/test_dispatch_area.py::test_p1_without_team_listed_with_reason`; `backend/tests/test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): danh sách chưa có đội và cảnh báo P1 trên màn hình sau khi phát S1: `web/e2e/dispatch.spec.ts` | — |
| AC-F14-05 | Đạt | `backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-06 | Đạt | `backend/tests/test_dispatch_area.py::test_out_of_area_incident_never_assigned`; `backend/tests/test_dispatch_area.py::test_beyond_reach_incident_never_assigned` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): màn hình hiện lý do bằng lời: `web/e2e/dispatch.spec.ts`, ca "ly do ngoai dia ban hien bang loi" (đổi mã lý do trên đường về, vì máy chủ từ chối ghim ngoài địa bàn ngay từ đầu) | — |
| AC-F14-07 | Đạt | `backend/tests/test_center_flow.py::test_field_input_p1_gets_the_only_team` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-08 | Đạt | `backend/tests/test_dispatch.py::test_low_credibility_p1_still_first` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-09 | Đạt | Đối chiếu lại trên `feat/khung-du-an` commit 756a361 (PR #46): đội chỉ về sẵn sàng khi không còn sự vụ `ASSIGNED`, `EN_ROUTE`, `BLOCKED` mang mã đội (`_TEAM_BUSY_STATES`, `_team_tasks` trong `backend/src/cuunan/service/center.py`, commit 20fa3e5); `test_team_busy.py::test_team_stays_busy_until_its_last_task_is_done` (đội xong việc thứ nhất vẫn đang làm nhiệm vụ, phương án mới không có đội đó), `test_team_busy.py::test_unreachable_task_frees_the_team_only_when_nothing_else_is_assigned` (việc trả về hàng chờ); `backend/tests/test_center_flow.py::test_full_rescue_flow` (đội một việc vẫn rảnh lại) | — |
| AC-F14-10 | Đạt | `backend/tests/test_dispatch_area.py::test_over_capacity_flagged_not_truncated` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): 60 người, đủ năm đội ca nô vẫn thiếu chỗ, màn hình cảnh báo trước khi duyệt: `web/e2e/dispatch.spec.ts`, ca "vuot suc cho" | — |
| AC-F14-11 | Đạt | `backend/tests/test_dispatch_approval.py::test_plan_decided_twice_assigns_once` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-12 | Đạt | `backend/tests/test_dispatch_approval.py::test_plan_records_estimated_travel_time_source`; câu trên màn điều động dựng từ phương án: `web/src/lib/vocab.ts` (`etaBasisVi`), `web/test/eta-basis.test.mjs` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): `web/e2e/dispatch.spec.ts`, ca "nhan thoi gian, thieu doi, leo thang va chuyen giao" | — |
| AC-F14-13 | Đạt | `backend/tests/test_dispatch_edit.py::test_swap_to_busy_or_reserved_team_rejected`; `backend/tests/test_dispatch_edit.py::test_reserved_team_not_reproposed` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F14-14 | Đạt | `backend/tests/test_dispatch_skills.py::test_deep_water_needs_boat`, `backend/tests/test_dispatch_skills.py::test_landslide_needs_landslide_skill`, `backend/tests/test_dispatch_skills.py::test_newborn_prefers_first_aid_team`, `backend/tests/test_dispatch_skills.py::test_no_skilled_team_means_lack_of_skill`, `backend/tests/test_dispatch_skills.py::test_center_uses_the_approved_table_and_logs_its_version`; bảng `data/reference/dispatch_skills.json` Vai A duyệt 19/12/2026 nên bộ giải dùng (`backend/tests/test_dispatch_skills.py::test_shipped_table_is_approved_and_uses_known_skills`) (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F14-15 | Đạt | `backend/tests/test_dispatch_skills.py::test_large_household_split_across_teams`, `backend/tests/test_dispatch_split.py` | T023, T027 |
| AC-F14-16 | Đạt | `backend/tests/test_dispatch_matrix.py::test_road_table_used_and_versioned`, `::test_missing_point_falls_back_to_estimate`, `::test_an_order_says_how_far_the_truck_stops_from_the_place`; `backend/tests/test_road_data.py::test_the_travel_table_covers_s1_and_matches_the_road_files` (cập nhật 02/01, Claude, Minh chưa rà) | Bảng S1 dựng từ OpenStreetMap (T028). Chưa tránh vùng ngập, tốc độ là giả định |
| AC-F14-17 | Đạt | `backend/tests/test_dispatch_explain.py::test_explanation_cannot_change_assignments`; `backend/tests/test_dispatch_explain.py::test_center_keeps_the_orders_when_the_model_reply_is_broken`; `eval/cases/dien-giai-dieu-dong.yaml#bia-doi` (cập nhật 24/12, Claude, Minh chưa rà); trên màn hình: ca diễn giải `web/e2e/dispatch.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F14-18 | Đạt | `backend/tests/test_dispatch_explain.py::test_offline_uses_rules_template`; `backend/tests/test_dispatch_explain.py::test_slow_or_failing_model_falls_back_to_the_template` (cập nhật 24/12, Claude, Minh chưa rà) | — |
| AC-F14-19 | Đạt | `backend/tests/test_escalation.py::test_commander_escalates_and_returns_the_incident_to_the_commune_queue`; `backend/tests/test_p1_no_team.py::test_system_never_escalates_on_its_own` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): người chỉ huy bấm chuyển lên cấp trên, nhật ký một bản ghi mang mã người đó: `web/e2e/dispatch.spec.ts` | — |
| AC-F14-20 | Đạt | `backend/tests/test_dispatch_handover.py::test_handover_card_never_auto_calls` (cập nhật 23/12, Claude, Minh chưa rà); Cập nhật 25/12 (Claude, Minh chưa rà): mở thẻ từ màn điều động, có nút gọi, máy không tự gọi, bấm "Đã chuyển" thì ghi nhật ký và sự vụ vẫn được theo dõi: `web/e2e/dispatch.spec.ts` | — |

Ghi chú đối chiếu (đọc mã và kiểm thử ở commit f79e2cc; không chạy bộ kiểm thử trên máy này):

- AC-F14-05 "Chưa": `_priority` (`backend/src/cuunan/dispatch/solver.py:46-48`) cho P1 = 100 và P2 = U (tới 99).
  Bộ giải tối đa tổng điểm ưu tiên của các việc được phục vụ, nên hai P2 có U = 60 (cộng 120) thắng một P1
  (100) khi đội chỉ chở được một bên. Ca có sẵn `backend/tests/test_dispatch.py::test_scarce_team_goes_to_p1_first`
  chỉ có một P2 nên không lộ lỗi. Kết luận này rút từ đọc mã; T006 sẽ chứng minh bằng kiểm thử đỏ.
- AC-F14-06 "Chưa": `eligible()` (`backend/src/cuunan/dispatch/solver.py:34-43`) chỉ kiểm có tọa độ và mức giải
  vị trí; `Location` chỉ kiểm khung lãnh thổ Việt Nam (`backend/src/cuunan/domain/models.py:47-48`). Chưa có
  vùng hoạt động hay giới hạn khoảng cách.
- AC-F14-09: ở f79e2cc, duyệt lệnh đặt đội sang "đang làm nhiệm vụ" (`backend/src/cuunan/service/center.py:700-706`),
  nhưng đội báo xong một sự vụ là được trả về "sẵn sàng" ngay (`backend/src/cuunan/service/center.py:751-752`), trong
  khi bộ giải cho một đội tới 3 điểm dừng (`backend/src/cuunan/dispatch/solver.py:90`). Lỗi này đã sửa ở T012 (commit
  20fa3e5, gộp vào `feat/khung-du-an` ở 756a361, PR #46). Dòng AC-F14-09 của bảng được đối chiếu lại tối 10/12/2026 trên
  commit đó, các dòng khác vẫn theo f79e2cc. Tệp `test_team_busy.py` chưa có trên nhánh spec này (tách từ f79e2cc), nên
  bảng ghi tên tệp trần cùng commit thay cho đường dẫn đầy đủ.
- AC-F14-10 "Chưa": số người bị cắt im lặng còn bằng sức chứa của đội lớn nhất
  (`backend/src/cuunan/dispatch/solver.py:94`). Nhãn của S1 có sự vụ 25, 40, 47 và 60 người
  (`data/scenarios/S1-dong-dak-lak-2025-11/labels.jsonl`), còn đội lớn nhất chở 20 người
  (`data/reference/teams.json`).
- AC-F14-13 đến AC-F14-15, AC-F14-17 đến AC-F14-20 "Chưa" (ở f79e2cc): chưa có mã. Bộ giải chưa truyền kỹ năng cho đội và
  việc (`backend/src/cuunan/dispatch/solver.py:87-104`). Bảng chuyển trạng thái chỉ cho `ESCALATED` sang
  `ASSIGNED` (`backend/src/cuunan/domain/state_machine.py:32`).
- Sự vụ ở `ESCALATED` thoát khỏi cảnh báo quá hạn: `p1_overdue` bỏ qua `ESCALATED`
  (`backend/src/cuunan/domain/state_machine.py:107`), nên việc tự leo thang ở `backend/src/cuunan/service/center.py:621`
  tắt luôn cảnh báo I4 cho chính các P1 thiếu đội. Bản sửa của F01 (thôi tự leo thang) đóng lỗi này ở GĐ0.
- Luồng điều động biên dịch với bộ lưu điểm dừng trong bộ nhớ (`backend/src/cuunan/graph/pipelines.py:129`):
  khởi động lại thì mất phương án đang chờ duyệt. Việc này thuộc F03.
- Tin "đã giao đội" gửi kèm giờ đến dự kiến ngay khi `ASSIGNED` (`backend/src/cuunan/service/center.py:707`,
  `backend/src/cuunan/comms/templates.py:19`), trái hiến pháp nguyên tắc XII. Việc này F18 sửa cùng F16; F14
  không làm lại.
- Phần tích hợp bản đồ trực tuyến, gồm ma trận thời gian di chuyển tùy chọn cho đội đường bộ: đang làm — nhánh
  feat/goong-geo (chưa gộp, chỉ chạy ở ONLINE, mặc định tắt). F14 không làm lại phần đó.
