# F22 — Lớp dự báo nguy cơ theo xã

<!--
  Spec của F22 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/022-commune-risk-layer
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F22
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử), M3 (Bàn Điều hành đa cấp)
**Giai đoạn**: GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai E (dữ liệu, QA, phát lại); phối hợp Vai B (hợp đồng, bộ nạp lớp, điểm đọc, nối vào bước xếp lại), Vai C (tiêu chí "nguy cơ xấu đi" trong công thức U, đo trước và sau), Vai D (lớp trên bản đồ, chú giải, cửa sổ chi tiết), Vai A (giấy phép dữ liệu, cổng phạm vi GĐ0, các câu hỏi mở)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/022-commune-risk-layer/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1 (phụ thuộc), mục 2 (dòng F22), mục 3 (F22), mục 5.3; hiến pháp `.specify/memory/constitution.md` (nguyên tắc IV, VI, VII, VIII); ADR-0003, ADR-0006, ADR-0007; đề án `docs/DE-AN-SAN-PHAM.md` mục 5.1 (tác tử "Dự báo nguy cơ") và mục 5.6; bản idea thống nhất (issue #13) mục 5, 6.1, 6.2, 8, 9

## Tóm tắt

F22 cho người chỉ huy và cán bộ trực một lớp trên bản đồ trả lời câu hỏi "xã nào sắp xấu đi". Ở GĐ1, mỗi xã có
một điểm nguy cơ trong khoảng 0 tới 1 tính bằng công thức công khai: xác suất vượt ngưỡng mưa hoặc lũ × mức phơi
nhiễm × (1 + số sự vụ đang mở), từ dữ liệu mưa, lũ lưu sẵn có phiên bản và thời điểm. Điểm chỉ làm hai việc: hiển
thị trên bản đồ, và nâng tiêu chí "nguy cơ xấu đi" (R) khi chấm U của các sự vụ trong xã. Điểm không tự kích hoạt
hành động nào: không gửi cảnh báo, không đề xuất điều động, không chấm lại hàng loạt, không đổi độ tin cậy C, không
hạ mức P1. Vì R là một phần của U, điểm xã có thể đưa một ca P3 lên P2; khi đó lý do nêu rõ điểm xã và số ca như vậy
được đo trước khi bật. Gửi cảnh báo hay bố trí đội trước theo điểm xã luôn do người quyết, ở tính năng khác.

Ở GĐ0 (Vòng Loại 12/12/2026) chỉ có lớp tĩnh minh họa: mức nguy cơ minh họa tại tâm 11 xã của kịch bản S1, từ dữ
liệu tổng hợp, nhãn `cached` và chú giải "minh họa, không phải dự báo"; lớp này không ảnh hưởng xếp mức. Story GĐ0
cắt được: chỉ làm sau khối bản đồ GĐ0 của F12, và chuyển sang GĐ1 nếu tới 12:00 ngày 11/12 khối đó chưa xong. Ở GĐ1
(Chung kết 08/01/2027) thêm công cụ tính sẵn điểm theo xã, nối điểm vào tiêu chí R, và lớp đã tính trên bản đồ với
đủ thành phần, nhãn thời hạn và ghi công nguồn. Dữ liệu trực tiếp thuộc giai đoạn sau. Mọi ngưỡng và chỉ tiêu trong
spec là [Mục tiêu] cho tới khi đo.

## Clarifications

### Phiên 2026-12-10

- H: Điểm của xã đi vào tiêu chí "nguy cơ xấu đi" (R) thế nào, khi tin của người dân cũng cho R theo xu hướng nước
  (đang lên, đứng, đang rút)? → Đ: R = giá trị lớn hơn giữa R theo xu hướng nước và điểm của xã, chỉ khi lớp là lớp
  đã tính (không phải minh họa) và đồng hồ nằm trong khoảng hiệu lực của lớp. Điểm xã chỉ nâng R, không bao giờ kéo
  R xuống: một xã điểm thấp không được xóa tín hiệu "nước đang lên" do chính người trong cuộc báo. Trọng số của R
  giữ nguyên nên ảnh hưởng của lớp lên U có trần cấu trúc. Không có lớp hợp lệ thì R như hiện nay.
- H: Công thức "xác suất × phơi nhiễm × (1 + số sự vụ đang mở)" vượt 1 ngay khi xã có sự vụ mở, vậy điểm "trong
  [0, 1]" lấy thế nào? → Đ: điểm = min(1, p × e × (1 + n)); lưu cả giá trị thô, cờ "chạm trần" và ba thành phần p,
  e, n để người xem biết vì sao điểm bằng 1. Không chuẩn hóa theo xã cao nhất, vì như vậy điểm của một xã sẽ đổi chỉ
  vì xã khác đổi.
- H: "Lớp tĩnh minh họa" của GĐ0 gồm gì, có ảnh hưởng xếp mức không, có vào buổi demo 12/12 không? → Đ: là các
  điểm tâm của 11 xã trong S1 mang mức minh họa từ dữ liệu tổng hợp, nhãn `cached`, chú giải "minh họa, không phải
  dự báo"; không là đầu vào của bất kỳ quyết định nào. Chỉ làm sau khối bản đồ GĐ0 của F12; tới 12:00 ngày 11/12 mà
  khối đó chưa xong thì cả User Story 1 chuyển sang GĐ1 và buổi demo nói F22 là "kế hoạch Chung kết" (Vai A quyết,
  xem "Giả định").

### Phiên 2026-12-24 (Claude ghi, Minh chưa rà)

- H: Câu ví dụ cũ của AC-F22-15 có "ngập tới ngực". Bộ quy tắc nay hiểu câu đó là nước đang lên, nên R là 1,0 chứ không phải
  0,8. Sửa mã hay sửa ví dụ? → Đ: sửa ví dụ. Theo FR-010, R là giá trị lớn hơn, nên 1,0 mới đúng. Câu ví dụ nay chỉ nói "nhà bị
  ngập", không nói nước lên hay xuống (R theo xu hướng nước là 0,5), và điểm xã 0,8 nâng R lên 0,8. Ca "ngập tới ngực" vẫn
  được kiểm riêng: điểm xã không kéo R xuống.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Bốn story. Cả bốn thuộc GĐ1: Vai A cắt story 1 khỏi demo 12/12 (research.md R-01). Ví dụ dùng 11 xã của kịch bản S1 (lũ Đông Đắk Lắk
19–21/11/2025, vùng Phú Yên cũ), tên xã mới sau sáp nhập và tên đơn vị cũ. Mọi dữ liệu là tổng hợp.

### User Story 1 — Lớp nguy cơ minh họa trên bản đồ khi mất mạng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: Người chỉ huy; cán bộ trực bàn xã

Khi mở bàn trực ở chế độ OFFLINE, người chỉ huy thấy dưới các chấm sự vụ một lớp nhạt đánh dấu mức nguy cơ minh họa
của từng xã trong S1. Bấm vào một xã thì thấy tên xã mới, tên đơn vị cũ, mức minh họa, phiên bản, thời điểm dữ liệu
và nhãn `cached`. Chú giải nói rõ đây là minh họa từ dữ liệu tổng hợp, không phải dự báo. Lớp bật tắt được và không
làm đổi gì trong hàng đợi.

**Vì sao ưu tiên này**: Trung bình. Lớp không có trong bảng demo bắt buộc của báo cáo mục 10.1 và không giúp cứu
thêm ai ở GĐ0; nó cho hội đồng thấy hướng "nơi sắp xấu đi". Nếu bị đọc nhầm thành dự báo thật thì có hại, nên nhãn
và chú giải là phần bắt buộc, không phải trang trí.

**Kiểm thử độc lập**: chạy bàn trực OFFLINE, chặn mọi yêu cầu ra ngoài máy, mở bản đồ: thấy lớp, nhãn, chú giải, cửa
sổ chi tiết; chạy bộ phát lại S1 hai lần (có và không có tệp lớp) rồi so kết quả xếp mức.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F22-04** — **Given** lớp minh họa đang bật, **When** cán bộ trực nhìn bản đồ và bấm vào xã Hòa Thịnh,
   **Then** chú giải ghi "Lớp nguy cơ minh họa · dữ liệu tổng hợp, không phải dự báo"; cửa sổ chi tiết ghi "Xã Hòa
   Thịnh (cũ: xã Hòa Thịnh, huyện Tây Hòa)", mức minh họa, phiên bản, thời điểm dữ liệu và `cached`; thang màu chỉ
   một sắc độ, không có màu xanh lá và không có chữ "an toàn"; lớp nằm dưới chấm sự vụ, không che chấm nào.
2. **AC-F22-05** — **Given** bộ phát lại S1 chạy OFFLINE hai lần, một lần có tệp lớp minh họa và một lần không,
   **When** so kết quả, **Then** U, mức, sáu tiêu chí của mọi sự vụ và số bản ghi nhật ký giống hệt nhau; bật hoặc
   tắt lớp trên bản đồ không gửi yêu cầu ghi nào lên máy chủ.
3. **AC-F22-03** — **Given** chế độ OFFLINE, **When** mở bản đồ, **Then** lớp nguy cơ hiển thị từ dữ liệu lưu sẵn với nhãn `cached`.
4. **AC-F22-06** — **Given** tệp lớp có một xã điểm 1,4, hoặc một mã xã ngoài tỉnh hoạt động, hoặc thiếu thời điểm
   dữ liệu, **When** hệ thống khởi động và bàn trực mở bản đồ, **Then** cả tệp bị từ chối (không vẽ một phần), bàn
   trực hiện dòng "Lớp nguy cơ không dùng được: <lý do>", phần còn lại của bàn trực chạy bình thường.

---

### User Story 2 — Tính điểm nguy cơ theo xã từ dữ liệu lưu sẵn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: Người chỉ huy (đọc điểm); cán bộ dữ liệu của đội chạy công cụ tính sẵn trước buổi trình diễn

Từ dữ liệu mưa lưu sẵn theo xã cho cửa sổ 19–21/11/2025 và bảng phơi nhiễm theo xã, công cụ tính sẵn cho mỗi xã p
(xác suất vượt ngưỡng, hoặc xấp xỉ khi nguồn không có tập dự báo nhiều thành viên) và e (mức phơi nhiễm), ghi vào một
tệp lớp có phiên bản, thời điểm dữ liệu và khoảng hiệu lực. Khi chạy, hệ thống ghép p, e với n là số sự vụ đang mở
của xã lúc đó để ra điểm.

**Vì sao ưu tiên này**: Cao. Đây là lõi của F22 ở GĐ1. Công thức sai hay thiếu phiên bản thì mọi thứ phía sau (R,
bản đồ) sai theo mà không ai truy lại được.

**Kiểm thử độc lập**: chạy công cụ tính trên dữ liệu mưa lưu sẵn của S1, kiểm tệp kết quả; khởi động hệ thống với tệp
đó và kiểm bản ghi nhật ký nạp lớp; đặt sự vụ giả ở một xã rồi đọc điểm.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F22-01** — **Given** dữ liệu mưa lưu sẵn cho S1, **When** tính, **Then** mỗi xã có điểm trong [0, 1] kèm phiên bản dữ liệu và thời điểm.
2. **AC-F22-07** — **Given** một xã có p = 0,6, e = 0,5 và n = 2 sự vụ đang mở, **When** tính, **Then** giá trị thô
   là 0,9 và điểm là 0,9; khi n = 3 thì giá trị thô là 1,2, điểm là 1,0, cờ "chạm trần" bật và vẫn lưu đủ p, e, n.
3. **AC-F22-08** — **Given** một xã của tỉnh hoạt động không có dữ liệu mưa trong tệp, **When** tính và hiển thị,
   **Then** xã đó mang trạng thái "chưa có dữ liệu" chứ không mang điểm 0, và tiêu chí R của sự vụ trong xã đó lấy
   theo xu hướng nước như khi không có lớp.
4. **AC-F22-09** — **Given** một xã có bốn sự vụ: một đã xong (`RESOLVED`), một đã bác bỏ (`REJECTED`), một chỉ gồm
   tin chia sẻ lại, một đã xếp mức (`TRIAGED`), **When** đếm số sự vụ đang mở của xã, **Then** n = 1.
5. **AC-F22-10** — **Given** một tệp lớp đã tính hợp lệ, **When** hệ thống khởi động và nạp lớp, **Then** nhật ký
   quyết định có đúng một bản ghi nạp lớp ghi phiên bản, băm nội dung tệp, thời điểm dữ liệu, khoảng hiệu lực và số
   xã có điểm; chuỗi băm vẫn kiểm đúng; khởi động lại với cùng tệp thì thêm đúng một bản ghi nữa.
6. **AC-F22-11** — **Given** nguồn mưa chỉ có một giá trị dự báo cho mỗi xã (không có tập dự báo nhiều thành viên),
   **When** tính p, **Then** p lấy theo đường dốc tuyến tính giữa hai ngưỡng mưa, mang kiểu "xấp xỉ" trong tệp và
   trên cửa sổ chi tiết, và không được gọi là "xác suất".

---

### User Story 3 — Điểm xã nâng tiêu chí "nguy cơ xấu đi", không tự kích hoạt gì [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: Cán bộ trực bàn xã; người chỉ huy

Khi một sự vụ được chấm (tin mới, gọi lại, ghim vị trí, duyệt, hay vòng chấm lại định kỳ của F11), hệ thống tra điểm
của xã chứa sự vụ. Nếu lớp hợp lệ và còn hạn, R của sự vụ là giá trị lớn hơn giữa R theo xu hướng nước và điểm xã.
Lý do tiếng Việt và nhật ký ghi rõ R lấy từ đâu. Mọi thứ khác giữ nguyên.

**Vì sao ưu tiên này**: Cao. Đây là chỗ duy nhất F22 chạm vào quyết định. Cài sai thì điểm xã có thể đẩy hai ca P2
vượt một ca P1 khi điều động, làm rơi một ca P1, hoặc làm người dùng tưởng hệ thống tự hành động.

**Kiểm thử độc lập**: chấm cùng một sự vụ ở cùng thời điểm với lớp có điểm khác nhau rồi so tiêu chí, U, mức, C,
bằng chứng và số hành động đề xuất; chạy bộ phát lại S1 với lớp bật và tắt.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F22-13** — **Given** tin "nước đang rút" (R theo xu hướng nước là 0,1) ở xã có điểm 0,8, **When** chấm,
   **Then** R = 0,8 và U cao hơn 10,5 điểm so với khi không có lớp; với tin "nước đang lên" (R = 1,0) ở xã có điểm
   0,2 thì R vẫn là 1,0; ở mọi ca, chênh lệch U do lớp không vượt 15 điểm.
2. **AC-F22-02** — **Given** điểm nguy cơ của một xã tăng, **When** chấm lại sự vụ của xã đó, **Then** chỉ tiêu chí "nguy cơ xấu đi" thay đổi và không hành động nào được tự kích hoạt.
3. **AC-F22-12** — **Given** một sự vụ P1 do luật tính mạng ở xã đang có điểm 0,9, **When** lớp mới cho xã đó điểm
   0,1 và sự vụ được chấm lại, **Then** sự vụ vẫn là P1 với cùng luật tính mạng; chỉ R và U đổi.
4. **AC-F22-14** — **Given** điểm của xã tăng từ 0,1 lên 0,9, **When** chấm lại sự vụ trong xã, **Then** độ tin cậy
   C, các thành phần của C và danh sách bằng chứng của sự vụ không đổi; lớp nguy cơ không sinh bằng chứng nào.
5. **AC-F22-15** — **Given** tin không dấu "nha bi ngap, o xa Hoa Thinh, huyen Tay Hoa, Phu Yen, co 4
   nguoi, chua ai toi" và cùng nội dung viết có dấu, xã Hòa Thịnh có điểm 0,8, **When** tiếp nhận và chấm, **Then** cả hai
   tin được gán Xã Hòa Thịnh (mã 22276) theo tên mới, có R = 0,8 và U bằng nhau.
6. **AC-F22-16** — **Given** lớp đã tính có khoảng hiệu lực từ 18:00 ngày 19/11/2025 tới 06:00 ngày 21/11/2025 và
   đồng hồ hệ thống ở ngày 12/12/2026, **When** chấm một sự vụ trong xã có điểm 0,9, **Then** R lấy theo xu hướng
   nước như khi không có lớp và lý do ghi "lớp nguy cơ ngoài thời hạn, không dùng".
7. **AC-F22-17** — **Given** một đội rảnh chở được 6 người, một sự vụ P1 có 6 người và hai sự vụ P2 mỗi ca 3 người,
   gần đội hơn, đã được lớp nâng U lên 60, **When** lập đề xuất điều động, **Then** đội được đề xuất cho sự vụ P1 (đội
   không chở được cả ba ca, nên đây đúng là ca hai P2 cộng lại 120 điểm vượt một P1 100 điểm).
8. **AC-F22-18** — **Given** một sự vụ được chấm khi có lớp hợp lệ, **When** mở nhật ký quyết định và lý do, **Then**
   bản ghi xếp mức có phiên bản lớp, điểm xã và nguồn của R ("điểm xã" hoặc "xu hướng nước"), và lý do tiếng Việt
   nêu điểm xã cùng thời điểm dữ liệu.
9. **AC-F22-24** — **Given** một sự vụ không có luật tính mạng, tin báo "nuoc dang rut" (R theo xu hướng nước là 0,1),
   U = 35 nên đang là P3, ở xã có điểm 0,9, **When** chấm, **Then** U = 47 và mức thành P2 theo ngưỡng P2 của F11, lý
   do tiếng Việt nêu "nguy cơ xấu đi theo lớp nguy cơ xã"; không có đề xuất điều động, tin gửi đi hay đề nghị hành động
   nào được tạo cho tới khi người bấm lập đề xuất.

---

### User Story 4 — Lớp nguy cơ đã tính trên bản đồ, đủ thành phần và nhãn [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: Người chỉ huy; cán bộ trực

Lớp đã tính thay lớp minh họa trên bản đồ. Cửa sổ chi tiết của mỗi xã cho thấy đủ thành phần để người xem tự kiểm:
p và kiểu của p, e, n, giá trị thô, điểm, phiên bản, thời điểm dữ liệu, ghi công nguồn. Lớp hết hạn thì vẽ mờ. Khi
F08 có ranh giới xã thì tô theo đa giác xã, chưa có thì vẽ tại tâm xã.

**Vì sao ưu tiên này**: Trung bình. Giúp người chỉ huy nhìn "nơi sắp xấu đi" và hiểu vì sao; không đổi quyết định
nào ngoài phần đã có ở story 3.

**Kiểm thử độc lập**: mở bản đồ với lớp đã tính, lớp hết hạn, có và không có tệp ranh giới xã, ở ONLINE và OFFLINE,
với mọi yêu cầu ra ngoài máy bị chặn.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F22-19** — **Given** lớp đã tính đang bật, **When** bấm vào một xã, **Then** cửa sổ chi tiết có p và kiểu
   của p, e, n, giá trị thô, điểm, phiên bản, thời điểm dữ liệu, câu ghi công nguồn dữ liệu và nhãn `cached`.
2. **AC-F22-20** — **Given** một xã không có sự vụ đang mở (n = 0), **When** bấm vào xã đó, **Then** cửa sổ chi tiết
   có câu "Chưa có tin báo — không có nghĩa là an toàn" và xã không được tô bằng màu mang nghĩa an toàn.
3. **AC-F22-21** — **Given** đồng hồ nằm ngoài khoảng hiệu lực của lớp, **When** mở bản đồ, **Then** lớp vẽ mờ, chú
   giải và cửa sổ chi tiết ghi "ngoài thời hạn" kèm thời điểm dữ liệu.
4. **AC-F22-22** — **Given** đã có tệp ranh giới xã của F08, **When** mở bản đồ, **Then** lớp tô theo đa giác xã; khi
   chưa có tệp ranh giới thì lớp vẽ tại tâm xã và chú giải ghi "vị trí theo tâm xã".
5. **AC-F22-23** — **Given** chế độ ONLINE, **When** mở bản đồ và chấm sự vụ, **Then** lớp vẫn đọc từ dữ liệu lưu
   sẵn, nhãn vẫn là `cached` và không có yêu cầu nào ra Internet để lấy dữ liệu mưa hay lũ.

---

### Trường hợp biên (Edge Cases)

- Sự vụ chưa xác định được xã (vị trí chỉ ở cấp tỉnh, hay đang `NEED_INFO`): không tra lớp, R theo xu hướng nước, lý
  do ghi "chưa rõ xã". Lớp không bao giờ đoán xã từ tâm gần nhất.
- Tin dùng tên đơn vị cũ ("xa Hoa My Dong, Tay Hoa"), không dấu hay viết tắt: chuẩn hóa sang mã xã mới qua F08 trước,
  rồi mới tra lớp. Lớp chỉ khóa bằng mã xã mới, không khóa bằng tên.
- Xã của tỉnh hoạt động không có dữ liệu: "chưa có dữ liệu", không phải 0 (AC-F22-08).
- Đợt tin chia sẻ lại hàng loạt cùng một xã: không làm tăng n (AC-F22-09). Khi F10 có cờ "đồng loạt" thì sự vụ mang cờ
  đó cũng không được tính vào n.
- Điểm xã nâng U của một ca không có luật tính mạng vượt ngưỡng P2 (U ≥ 40): ca P3 thành P2 và từ đó có tên trong danh
  sách được xét khi người bấm lập đề xuất điều động. Đây là hệ quả của công thức U, không phải hành động tự kích hoạt;
  lý do phải nêu điểm xã (AC-F22-24) và số ca P3 lên P2 được đo ở bảng đo trước và sau.
- Điểm xã nâng U của một ca không có luật tính mạng vượt ngưỡng chờ người θ1 của F11 (F11 thêm ngưỡng này; mã ở
  f79e2cc chưa có): ca đi vào hàng chờ duyệt theo luồng của F11. Đó là đòi người xem, không phải hành động; F22 không
  thêm nhánh nào.
- Điểm xã nâng U của nhiều ca P2: điều động vẫn phải ưu tiên ca P1 (AC-F22-17); việc chia tầng thuộc F14.
- Lớp đổi khi sự vụ đã có quyết định của người: mức do người đặt giữ nguyên; điểm mới chỉ làm mới số liệu và lý do.
- Nạp lớp mới không gây chấm lại hàng loạt. Điểm mới có hiệu lực ở lần chấm lại tự nhiên tiếp theo của từng sự vụ.
- Hai tệp cùng phiên bản nhưng khác nội dung: từ chối tệp nạp sau và báo trùng phiên bản.
- Đồng hồ của bộ phát lại nằm trong 19–21/11/2025 nhưng đồng hồ thật là 12/2026: lớp chỉ được dùng cho chấm khi đồng
  hồ đang chạy nằm trong khoảng hiệu lực (AC-F22-16); bản đồ vẫn vẽ lớp và ghi "ngoài thời hạn" (AC-F22-21).
- Lớp vùng ngập hiện là dữ liệu tổng hợp và tự khẳng định bằng chứng cho phần lớn sự vụ S1: F22 không dùng lớp đó làm
  mức phơi nhiễm và không cộng gì vào C.
- Tâm xã gần nhau (Phường Tuy Hòa và Phường Phú Yên cách khoảng 5 km): dấu của lớp nằm dưới chấm sự vụ, kích thước cố
  định, không che chấm; thông tin đọc trong cửa sổ chi tiết.
- Mất mạng giữa buổi: không đổi gì, vì lớp không bao giờ lấy dữ liệu trực tiếp ở GĐ0 và GĐ1.
- Tệp lớp hỏng (sai định dạng, điểm ngoài [0, 1], xã ngoài tỉnh): từ chối cả tệp, bàn trực báo lý do, hệ thống vẫn chạy
  (AC-F22-06).
- Số thập phân viết bằng dấu phẩy trên giao diện (0,8) và dấu chấm trong tệp: giao diện luôn hiển thị dấu phẩy.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI hiển thị lớp nguy cơ theo xã trên bản đồ bàn trực từ dữ liệu lưu sẵn, ở cả ba chế độ, với
  nhãn nguồn `cached` (AC-F22-03, AC-F22-23).
- **FR-002**: Lớp minh họa PHẢI có chú giải "minh họa · dữ liệu tổng hợp, không phải dự báo", thang màu một sắc độ,
  không dùng màu xanh lá, không có chữ "an toàn", nằm dưới chấm sự vụ, bật tắt được và mặc định bật (AC-F22-04).
- **FR-003**: Lớp minh họa KHÔNG ĐƯỢC là đầu vào của xếp mức hay quyết định nào; bật tắt lớp không ghi gì lên máy chủ
  (AC-F22-05).
- **FR-004**: Tệp lớp PHẢI qua hợp đồng và kiểm ngữ nghĩa trước khi dùng: điểm trong [0, 1], mã xã thuộc tỉnh hoạt
  động, có phiên bản, thời điểm dữ liệu có múi giờ, khoảng hiệu lực, kiểu lớp (minh họa hay đã tính); một dòng sai thì
  từ chối cả tệp và báo lý do bằng tiếng Việt (AC-F22-06).
- **FR-005**: Điểm PHẢI bằng min(1, p × e × (1 + n)); lưu giá trị thô, cờ chạm trần và ba thành phần (AC-F22-01,
  AC-F22-07).
- **FR-006**: Xã không có dữ liệu PHẢI mang trạng thái "chưa có dữ liệu", không mang điểm 0 (AC-F22-08).
- **FR-007**: n PHẢI là số sự vụ đang mở của xã (mọi trạng thái trừ đã xong và đã bác bỏ, cùng định nghĩa với báo cáo
  tình hình), không tính sự vụ chỉ gồm tin chia sẻ lại, đếm tại lúc chấm (AC-F22-09).
- **FR-008**: Nạp một lớp đã tính PHẢI sinh đúng một bản ghi nhật ký nạp lớp (AC-F22-10).
- **FR-009**: p PHẢI mang kiểu "tập dự báo" hoặc "xấp xỉ"; p xấp xỉ không được gọi là xác suất ở bất kỳ đâu
  (AC-F22-11).
- **FR-010**: Khi lớp đã tính hợp lệ và còn hạn, R PHẢI bằng giá trị lớn hơn giữa R theo xu hướng nước và điểm xã;
  ngoài trường hợp đó R giữ như hiện nay (AC-F22-02, AC-F22-13, AC-F22-16).
- **FR-011**: Lớp KHÔNG ĐƯỢC đổi năm tiêu chí còn lại, luật tính mạng, độ tin cậy C hay danh sách bằng chứng
  (AC-F22-02, AC-F22-14).
- **FR-012**: Lớp KHÔNG ĐƯỢC tự kích hoạt hành động: không gửi tin, không đề xuất điều động, không chấm lại hàng loạt,
  không tạo đề nghị hành động nào (AC-F22-02).
- **FR-013**: Đổi điểm xã KHÔNG ĐƯỢC làm hạ mức P1 (AC-F22-12).
- **FR-014**: Bản ghi xếp mức và lý do PHẢI ghi phiên bản lớp, điểm xã, nguồn của R và thời điểm dữ liệu (AC-F22-18).
- **FR-015**: Tra lớp PHẢI dùng mã xã mới sau chuẩn hóa địa danh của F08, cho cùng kết quả với tin có dấu, không dấu
  hay dùng tên đơn vị cũ (AC-F22-15).
- **FR-016**: Đề xuất điều động PHẢI giữ ca P1 trước mọi ca P2, kể cả khi U của P2 được lớp nâng (AC-F22-17; phần chia
  tầng do F14 làm).
- **FR-017**: Cửa sổ chi tiết của lớp đã tính PHẢI có đủ thành phần, phiên bản, thời điểm dữ liệu, ghi công nguồn và
  nhãn `cached` (AC-F22-19).
- **FR-018**: Xã có n = 0 PHẢI có câu "Chưa có tin báo — không có nghĩa là an toàn" (AC-F22-20).
- **FR-019**: Lớp ngoài khoảng hiệu lực PHẢI vẽ mờ và ghi "ngoài thời hạn" (AC-F22-21).
- **FR-020**: Lớp PHẢI tô theo đa giác xã khi có ranh giới của F08, ngược lại vẽ tại tâm xã kèm chú giải (AC-F22-22).
- **FR-021**: Ở GĐ0 và GĐ1, F22 KHÔNG ĐƯỢC lấy dữ liệu mưa, lũ trực tiếp ở bất kỳ chế độ nào (AC-F22-23).
- **FR-022**: Khi điểm xã làm mức đổi (P3 lên P2, hay vào hàng chờ duyệt), lý do tiếng Việt PHẢI nêu điểm xã là nguyên
  nhân, và việc đổi mức KHÔNG ĐƯỢC tự sinh đề xuất điều động hay tin gửi đi (AC-F22-24).

### Thực thể chính (Key Entities)

- **Lớp nguy cơ (bản chụp)**: một tệp có phiên bản, kiểu (minh họa hay đã tính), nguồn, giấy phép, câu ghi công, thời
  điểm dữ liệu, khoảng hiệu lực, băm nội dung, danh sách dòng theo xã.
- **Dòng của một xã**: mã xã mới, tên xã mới, tên đơn vị cũ, tọa độ tâm xã; với lớp minh họa là mức minh họa; với lớp
  đã tính là p, kiểu của p và e.
- **Điểm nguy cơ của xã lúc chấm**: p, e, n, giá trị thô, điểm, cờ chạm trần, phiên bản lớp, thời điểm dữ liệu, thời
  điểm tính. Sinh lúc đọc, không lưu thành trạng thái riêng.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Location` | commune_code (mã xã mới), commune_name, resolution | Đã qua chuẩn hóa địa danh của F08; không tra lớp khi chưa có mã xã |
| Vào | `Incident` | state, location, requests (cờ chia sẻ lại), triage | Đếm n theo định nghĩa "đang mở" của báo cáo tình hình (FR-007) |
| Vào (GĐ1) | Bảng mưa lưu sẵn theo xã của F10; bảng phơi nhiễm theo xã | mã xã, lượng mưa theo khung giờ, nguồn, giấy phép, thời điểm lưu; mức phơi nhiễm | Chỉ đọc lúc chạy công cụ tính sẵn, không đọc lúc chấm |
| Ra | `CommuneRiskSnapshot` (mới) | version, kind (minh họa hoặc đã tính), source, license, attribution, data_time, valid_from, valid_to, content_hash, entries | Phiên bản khác rỗng; thời điểm có múi giờ; valid_from trước valid_to; mã xã không trùng; mọi mã xã thuộc tỉnh hoạt động; lỗi một dòng thì từ chối cả tệp |
| Ra | `CommuneRiskEntry` (mới) | commune_code, commune_name, old_names, lat, lon, level (minh họa), p, p_kind, e | p, e, level trong [0, 1]; lớp đã tính phải có p và e, lớp minh họa không có p; tọa độ trong Việt Nam |
| Ra (GĐ1) | `CommuneRiskScore` (mới) | commune_code, p, p_kind, e, n, raw, score, capped, snapshot_version, data_time, computed_at | score = min(1, raw); raw = p × e × (1 + n); n ≥ 0 |
| Ra (GĐ1) | `TriageDecision` | criteria (khóa R), rationale_vi, model_version | Mở rộng nghĩa của khóa R, không thêm khóa mới; giá trị vẫn trong [0, 1] (đã có) |
| Ra (GĐ1) | `DecisionLogEntry` | bản ghi nạp lớp; bản ghi xếp mức thêm risk_snapshot, commune_score, r_source | Dữ liệu kèm không chứa dữ liệu cá nhân |
| Không sinh | `EvidenceItem`, `ProposedAction` | — | Kiểm thử AC-F22-14 và AC-F22-02 khẳng định lớp không sinh hai loại này |

## Trạng thái nghiệp vụ chạm tới

F22 không thêm chuyển trạng thái nào và không gọi hàm chuyển trạng thái. Lớp chỉ đổi giá trị R trong lần chấm do luồng
sẵn có gọi.

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `UNCONFIRMED` hoặc `CONFIRMED` | `TRIAGED` | hệ thống (bộ điều phối, sau khi chấm) | Không đổi so với hiện nay; F22 chỉ đổi R trong quyết định |
| `TRIAGED` | `REVIEW` | hệ thống, khi lần chấm từ chối tự quyết | Ở f79e2cc chỉ xảy ra do bất định, R không gây ra được; khi F11 thêm ngưỡng θ1 thì R nâng U vượt θ1 cũng dẫn tới đây; luồng của F11, không phải hành động của F22 |
| mọi trạng thái | không đổi | — | Nạp lớp, đổi lớp, bật tắt lớp không đổi trạng thái sự vụ nào và không chấm lại hàng loạt |

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG2 | Điểm do công thức tất định; mô hình ngôn ngữ không tính, không đọc, không giải thích lớp. Điểm chỉ là một đầu vào của R; mức và phân công vẫn do luật và bộ giải quyết | AC-F22-02, AC-F22-13, AC-F22-17 |
| AG3 | Lớp không sinh tác dụng phụ nào: không gửi tin, không đề xuất điều động, không tạo đề nghị hành động; cảnh báo theo điểm xã luôn do người bấm ở tính năng khác; ca P3 được nâng lên P2 không tự sinh đề xuất | AC-F22-02, AC-F22-05, AC-F22-24 |
| AG7 | Lớp đọc từ dữ liệu lưu sẵn ở cả ba chế độ, luôn có nhãn `cached`, phiên bản và thời điểm dữ liệu | AC-F22-03, AC-F22-23 |
| AG4 | Đổi điểm xã không hạ được P1; mức P1 chỉ đến từ luật tính mạng | AC-F22-12 |
| AG1 | Tệp lớp qua hợp đồng và kiểm ngữ nghĩa trước khi dùng; sai thì từ chối cả tệp | AC-F22-06 |
| AG8 | Lớp minh họa ghi "không phải dự báo"; p xấp xỉ không gọi là xác suất; ngưỡng và trọng số là [Mục tiêu] | AC-F22-04, AC-F22-11 |
| I3 | Sự vụ tính mạng không bị lớp làm rơi khỏi P1, kể cả khi điểm xã thấp | AC-F22-12 |
| I7 | Nạp lớp đã tính sinh đúng một bản ghi; mỗi lần chấm vẫn đúng một bản ghi xếp mức, nay có thêm nguồn của R | AC-F22-10, AC-F22-18 |

## Vai trò của LLM

- **LLM làm**: không có. p, e, n, điểm và R đều tính bằng công thức tất định, chạy như nhau ở ba chế độ.
- **LLM không làm**: không tính điểm, không chọn ngưỡng, không đọc lớp để quyết gì, không viết lý do về lớp (lý do theo
  mẫu), không soạn cảnh báo theo điểm xã.
- Gián tiếp: mã xã của sự vụ có thể đến từ bước trích xuất (F07), có thể dùng mô hình, nhưng đã qua hợp đồng, validator
  và chuẩn hóa địa danh (F08) trước khi F22 dùng.

## Hành động có hậu quả và người phê duyệt

F22 không có hành động có hậu quả. Bảng dưới ghi các hành động dễ bị gắn nhầm vào lớp và ai làm.

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Hiển thị lớp trên bản đồ | Không cần duyệt: chỉ hiển thị | — | — | Không với lớp minh họa; bản ghi nạp lớp với lớp đã tính (GĐ1) |
| Nâng R khi chấm | Không cần duyệt: là đề xuất nội bộ, người trực xem và sửa qua F13 | — | — | Bản ghi xếp mức có nguồn của R |
| Gửi cảnh báo cho người dân theo điểm xã | Ngoài phạm vi F22; luôn do người bấm (F17) | Trước khi gửi | POL-002 | Thuộc F17 |
| Bố trí đội trước theo điểm xã | Ngoài phạm vi F22; `chi_huy` qua F14 | Trước khi giao đội | POL-004 | Thuộc F14 |
| Hạ mức P1 | F22 không bao giờ làm; chỉ `truc_xa` hoặc `chi_huy`, có lý do | Trước khi đổi mức | POL-001 | Bản ghi ghi đè mức |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Lớp vẫn đọc từ tệp lưu sẵn; không gọi nguồn mưa, lũ trực tiếp ở GĐ0 và GĐ1. Chấm và R giống hệt OFFLINE | Lớp: `cached`, phiên bản, thời điểm dữ liệu; lớp minh họa thêm "minh họa"; nhãn chế độ `ONLINE` |
| DEGRADED | Giống ONLINE; lớp không nằm trong danh sách việc bị tắt khi xuống cấp vì không tốn tài nguyên mạng | Như trên; nhãn chế độ `DEGRADED` |
| OFFLINE | Giống hệt; đây là chế độ của demo Vòng Loại. Lớp ngoài thời hạn vẫn vẽ (mờ) nhưng không dùng cho chấm | Như trên; nhãn chế độ `OFFLINE`; "ngoài thời hạn" khi hết hạn |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Mã, tên, tâm xã; lượng mưa, mức phơi nhiễm theo xã | Không (dữ liệu công khai, tổng hợp theo xã) | Tệp lớp trong thư mục dữ liệu tham chiếu | Mọi người dùng bàn trực | Không. Công cụ tính sẵn chạy ngoại tuyến bởi Vai E; lần lấy dữ liệu mưa của F10 chỉ gửi tọa độ tâm xã công khai |
| n (số sự vụ đang mở của xã) | Không là dữ liệu cá nhân, nhưng là số nghiệp vụ nhạy cảm: xã có n = 1 cho biết có một hộ đang cần cứu | Tính lúc đọc, không lưu riêng; có trong bản ghi xếp mức | Bàn trực, chỉ huy; điểm đọc sẽ được phân quyền khi F26 có | Không |
| Điểm, R, nguồn của R trong bản ghi xếp mức | Không | Nhật ký quyết định | Bàn trực, chỉ huy, kiểm toán | Không |
| Tin gốc, số liên lạc, tọa độ chi tiết của sự vụ | Có | Kho riêng của F05 và trường sự vụ | F22 không đọc | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Ở OFFLINE, lớp hiện trên bản đồ trong ≤ 3 giây sau khi bàn trực tải xong và có 0 yêu cầu ra ngoài máy
  [Mục tiêu].
- **SC-002**: 100% xã của S1 có dữ liệu mưa có điểm trong [0, 1] kèm phiên bản và thời điểm; 100% xã thiếu dữ liệu
  ghi "chưa có dữ liệu" [Mục tiêu].
- **SC-003**: Trên S1, bật lớp đã tính làm đổi 0 tiêu chí ngoài R, 0 luật tính mạng, 0 giá trị C và sinh 0 hành động
  đề xuất [Mục tiêu]; số đo 24/12 trên S1 ở R-12.
- **SC-004**: 0 sự vụ P1 bị hạ khi lớp đổi; recall P1 theo sự vụ trên S1 khi bật lớp không thấp hơn khi tắt lớp
  [Mục tiêu]; số đo 24/12 trên S1 ở R-12.
- **SC-005**: Chênh lệch U do lớp ≤ 15 điểm ở mọi sự vụ, đúng bằng trọng số 0,15 của R nhân 100 [Mục tiêu]; số đo 24/12 trên S1 ở R-12.
- **SC-006**: 100% lần hiển thị lớp có nhãn `cached`, phiên bản và thời điểm dữ liệu; 100% lần hiển thị lớp minh họa có
  chữ "minh họa" [Mục tiêu].

## Phụ thuộc

- **F08** (bắt buộc): mã xã mới, tên đơn vị cũ và tâm xã để khóa lớp và tra xã của sự vụ; ranh giới xã ở GĐ1 để tô
  theo đa giác (AC-F22-22). F22 không tự định nghĩa ranh giới.
- **F12** (bắt buộc): bản đồ bàn trực, móc kiểm thử bản đồ, khối bản đồ GĐ0 (nền ngoại tuyến, khóa khung nhìn, gom
  cụm, vòng bất định). Lớp GĐ0 của F22 chỉ làm sau khối đó.
- **F10**: bảng mưa lưu sẵn theo xã cho 19–21/11/2025 và kiểm giấy phép nguồn mưa (GĐ1); quy ước lớp tổng hợp có trọng
  số bằng 0.
- **F11**: công thức U, trọng số, ngưỡng chờ người và phiên bản mô hình xếp mức; vòng chấm lại định kỳ GĐ1.
- **F01**: hợp đồng chung, hàm giữ sàn P1 khi xếp lại (lỗi tự hạ P1 khi xếp lại do F01 sửa, F22 không sửa lại).
- **F02**: nhật ký quyết định chuỗi băm cho bản ghi nạp lớp.
- **F14**: chia tầng ưu tiên trong bộ giải để nhiều ca P2 không vượt một ca P1 (AC-F22-17).
- **F04**: bộ phát lại và đồng hồ kịch bản cho phép đo trước và sau.
- **F26**: phân quyền điểm đọc lớp; tham chiếu, không đặc tả lại.
- **F17**: cảnh báo cho người dân, luôn do người bấm; F22 không gửi gì.
- **F38** (chờ quyết): đánh dấu "vùng im lặng" cấp xã; F22 chỉ có câu "chưa có tin không có nghĩa là an toàn".
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Dữ liệu mưa, lũ trực tiếp ở bất kỳ chế độ nào (giai đoạn sau GĐ1).
- Gợi ý bố trí đội trước và đề xuất mẫu cảnh báo theo điểm xã (đề án mục 5.1): giai đoạn sau, qua F14 và F17, luôn có
  người duyệt.
- Dùng sản phẩm ngập từ ảnh vệ tinh làm tín hiệu kích hoạt; ở GĐ1 chỉ để đối chứng.
- Mức phơi nhiễm theo hộ hay theo danh sách hộ dễ tổn thương (phụ thuộc quyết định về sổ hộ, issue #13 mục 6.1).
- Hàng đợi, cảnh báo hay cờ "xã im lặng" (F38, chờ quyết).
- Mô hình học máy dự báo ngập; mọi thứ ở F22 là công thức minh bạch.
- Xã ngoài tỉnh hoạt động.
- Lời giải thích lớp do mô hình ngôn ngữ viết.

## Giả định (Assumptions)

- Vai A quyết lúc 12:00 ngày 11/12 lớp minh họa có vào buổi demo 12/12 không. Mặc định: chỉ khi khối bản đồ GĐ0 của F12
  đã xong; không thì cả User Story 1 chuyển sang GĐ1 và demo nói F22 là kế hoạch Chung kết (docs/FEATURES.md mục 2 xếp
  F22 vào GĐ0, mục 5.3 xếp sau 12/12; báo cáo mục 10.1 không có F22).
- Nguồn p ở GĐ1 là bảng mưa lưu sẵn của F10; không đăng ký nguồn dự báo lũ có danh sách chờ trừ khi Vai A quyết khác.
  Khi chỉ có một giá trị dự báo, p là xấp xỉ theo đường dốc tuyến tính giữa hai ngưỡng mưa [Mục tiêu].
- Mức phơi nhiễm e ở GĐ1 là bảng tổng hợp theo xã của S1, ghi rõ "tổng hợp", cho tới khi có ranh giới xã và dữ liệu ngập
  thật.
- Khoảng hiệu lực mặc định của lớp đã tính là cửa sổ dữ liệu của kịch bản (19/11/2025 18:00 tới 21/11/2025 06:00).
- Ba bậc hiển thị: thấp dưới 0,33; trung bình từ 0,33 tới dưới 0,66; cao từ 0,66 [Mục tiêu], Vai A duyệt.
- Lớp minh họa GĐ0 dùng tâm xã mới đã có trong bảng đơn vị hành chính của F08 cho 11 xã của S1.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng cách đọc mã và kiểm thử, chưa chạy bộ kiểm thử (máy thiếu bộ nhớ). Giữa f79e2cc và đầu nhánh
`docs/speckit-specs`, `backend/` chỉ thêm `backend/tests/test_check_specs.py` (kiểm thử của bộ kiểm spec), `web/` không đổi;
mọi dẫn chứng dưới đây đúng cho cả hai. Chưa có mã nào cho lớp nguy cơ theo xã: `data/reference/` chỉ có
admin_aliases.csv, flood_zones.geojson, teams.json; bản đồ chỉ có năm nguồn (lưới, vùng ngập, khu vực, đội, sự vụ) ở
`web/src/components/map/incident-map.tsx:144-220`; điểm đọc dữ liệu tham chiếu duy nhất là vùng ngập ở
`backend/src/cuunan/api/main.py:129-135`.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F22-01 | Đạt | Cập nhật 24/12, với mưa do đội dựng (mưa thật chờ T029 của F10): `backend/tests/test_commune_risk.py::test_every_s1_commune_scored_with_version_and_time` | — |
| AC-F22-02 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_risk_rise_changes_only_worsening_criterion`, `backend/tests/test_commune_risk.py::test_risk_change_triggers_no_action` | — |
| AC-F22-03 | Đạt | Trên màn hình: ca "lop nguy co minh hoa" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-04 | Đạt | Trên màn hình: ca "lop nguy co minh hoa" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-05 | Đạt | Cập nhật 25/12 (Claude, Minh chưa rà): `backend/tests/test_commune_risk.py::test_static_layer_never_touches_triage` (ba tin, cả khi điểm xã bật); trọn S1 hai lần, 77 tin: `backend/tests/test_commune_risk.py::test_static_layer_leaves_the_whole_s1_replay_unchanged`; trên màn hình: ca "lop nguy co minh hoa" (bật tắt không ghi gì) `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-06 | Đạt | Backend đủ: `backend/tests/test_commune_risk.py::test_snapshot_rejects_score_outside_unit_interval`, `backend/tests/test_commune_risk.py::test_snapshot_rejects_commune_outside_province`, `backend/tests/test_commune_risk.py::test_snapshot_requires_version_and_data_time`, `backend/tests/test_commune_risk.py::test_invalid_snapshot_is_rejected_not_crashing` (điểm đọc trả `tu_choi` kèm lý do, không vẽ một phần); trên màn hình: ca "lop bi tu choi" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-07 | Đạt | Cập nhật 24/12: `backend/tests/test_commune_risk.py::test_formula_clips_and_keeps_components`, `backend/tests/test_commune_risk.py::test_score_validator_checks_the_formula` | — |
| AC-F22-08 | Đạt | Cập nhật 24/12: `backend/tests/test_commune_risk.py::test_uncovered_commune_in_built_layer_is_no_data`, `backend/tests/test_commune_risk.py::test_uncovered_commune_is_no_data_not_zero`, `backend/tests/test_commune_risk.py::test_no_data_commune_scores_by_water_trend`; điểm đọc trả bậc `chua_co_du_lieu`: `backend/tests/test_commune_risk.py::test_computed_layer_exposes_components` | — |
| AC-F22-09 | Đạt | Cập nhật 24/12: `backend/tests/test_commune_risk.py::test_resolved_rejected_and_reshare_leave_one_open_case`, `backend/tests/test_commune_risk.py::test_open_count_excludes_closed_and_reshare` | — |
| AC-F22-10 | Đạt | Cập nhật 24/12: `backend/tests/test_commune_risk.py::test_snapshot_load_writes_one_ledger_entry` (gồm khởi động lại), `backend/tests/test_commune_risk.py::test_same_version_with_other_content_is_refused_after_restart` | — |
| AC-F22-11 | Đạt | Cập nhật 24/12, phần tính và phần ghi trong tệp đủ: `backend/tests/test_commune_risk.py::test_p_kind_marked_approx_without_ensemble`, `backend/tests/test_commune_risk.py::test_ensemble_p_is_the_share_of_members_over_threshold`; trên màn hình: ca "lop da tinh" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-12 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_risk_drop_never_lowers_p1` | — |
| AC-F22-13 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_worsening_is_max_of_trend_and_commune_score`, `backend/tests/test_commune_risk.py::test_rising_water_keeps_its_own_r`; chênh U không quá 15 vì trọng số R là 0,15: `backend/tests/test_commune_risk.py::test_risk_rise_changes_only_worsening_criterion` | — |
| AC-F22-14 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_risk_never_touches_credibility_or_evidence` | — |
| AC-F22-15 | Đạt | Cập nhật 24/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_field_text_without_diacritics_gets_same_boost` | — |
| AC-F22-16 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_expired_snapshot_falls_back_to_water_trend` | — |
| AC-F22-17 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_risk_boost_never_lets_p2_outrank_p1`, nhờ phần chia tầng P1 của F14 | — |
| AC-F22-18 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_triage_ledger_records_risk_source`, `backend/tests/test_commune_risk.py::test_risk_can_lift_p3_to_p2_with_reason` | — |
| AC-F22-19 | Đạt | Trên màn hình: ca "lop da tinh" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-20 | Đạt | Trên màn hình: ca "xa chua co tin bao" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-21 | Đạt | Trên màn hình: ca "ngoai thoi han" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-22 | Đạt | Trên màn hình: ca "lop da tinh", "chua co ranh gioi xa" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-23 | Đạt | Trên màn hình: ca "o ONLINE lop van doc tu tep luu san" `web/e2e/commune-risk.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F22-24 | Đạt | Cập nhật 23/12 (cờ `commune_risk_in_triage` mặc định tắt): `backend/tests/test_commune_risk.py::test_risk_can_lift_p3_to_p2_with_reason`, `backend/tests/test_commune_risk.py::test_risk_change_triggers_no_action` | — |
