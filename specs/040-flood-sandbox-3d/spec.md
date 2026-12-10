# F40 — Sa bàn 3D nước dâng

<!--
  Spec của F40 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/040-flood-sandbox-3d
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F40
**Mô-đun**: M3 (Bàn điều hành đa cấp)
**Giai đoạn**: GĐ1 (User Story 7 ở GĐ2+)
**Cỡ**: L
**Vai phụ trách**: Vai D (sa bàn, bản 2D, bàn phím, hiệu năng); phối hợp Vai B (tính kết quả mô phỏng, mực nền, danh sách theo dõi, nối hàng rà soát của F38), Vai E (dựng dữ liệu sa bàn, kiểm thử, đo), Vai A (giấy phép dữ liệu độ cao, câu chữ giới hạn mô hình)
**Nhánh spec**: `spec/F40-flood-sandbox-3d`
**Thư mục**: `specs/040-flood-sandbox-3d/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Chủ spec**: Tiến (theo #2)
**Đầu vào**: `docs/FEATURES.md` mục 3 (F40, kéo lên GĐ1 theo #2); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, III, V, VI, VII, VIII); màn S13 và mục 5 của `docs/tong-the/03-giao-dien.md`; spec F38 (PR #25) cho sổ hộ, trạng thái hộ và hàng rà soát; spec F22 (PR #20) cho lớp vùng ngập theo xã; spec F12 (PR #20) cho bản đồ bàn trực; câu hỏi Q4 ở `docs/tong-the/07-cau-hoi-mo.md`

## Tóm tắt

Người chỉ huy thường hỏi: "Nếu nước lên thêm nửa mét nữa thì những nhà nào bị ngập?". F40 trả lời câu đó bằng một **sa bàn
3D** của khu vực demo: địa hình dựng từ mô hình độ cao lưu sẵn, nhà lấy từ sổ hộ của F38, và một **thanh mực nước** tính bằng
xăng-ti-mét so với mực hiện tại. Kéo thanh lên thì mặt nước dâng, các nhà bị ảnh hưởng nổi lên, và bốn con số tính lại ngay:
diện tích ngập, số nóc nhà, số hộ, số hộ có người yếu thế.

- **Trung thực trước, đẹp sau**: mọi con số mang nhãn **"mô phỏng ước tính"**, ghi nguồn và độ phân giải của mô hình độ cao,
  và đi kèm **khoảng sai số** tính từ sai số độ cao của mô hình. Mô hình không mô phỏng dòng chảy, đê hay cống, và sa bàn nói
  rõ điều đó.
- **Mực hiện tại có căn cứ**: mực nền là mực mô phỏng khớp nhất với lớp vùng ngập hiện hành (F22); chỉ số trùng khớp hiện
  cạnh thanh trượt.
- **Chỉ hiển thị, không quyết định**: không sự vụ, mức ưu tiên hay lệnh điều đội nào được tạo từ sa bàn. Người chỉ huy có
  thể bấm **"đưa các hộ này vào rà soát"**: các hộ còn "chưa rõ" mà mô phỏng cho là sẽ ngập được thêm vào hàng rà soát của F38
  dưới nhãn "theo mô phỏng", xếp sau các hộ đang ở trong vùng ngập thật.
- **Chạy được ở mọi máy**: dữ liệu nằm trên máy nên chạy ngoại tuyến; máy yếu, máy không dựng được 3D, hoặc người dùng bật
  giảm chuyển động thì sa bàn hạ xuống bản 2D có cùng con số; không dựng được bản đồ thì vẫn còn thanh trượt và bảng số.

## Clarifications

### Phiên 2026-12-10

- H: "Mực hiện tại" là gì, khi xã không có trạm đo? → Đ: Mực nền là mực mô phỏng cho vùng nước trùng nhất với lớp vùng ngập
  hiện hành của F22 (cùng phiên bản lớp mà bàn trực đang dùng). Sa bàn ghi chỉ số trùng khớp; dưới ngưỡng thì ghi "mực nền
  chưa tin cậy". Không có lớp vùng ngập thì mực nền là mực lòng sông và ghi "chưa hiệu chỉnh". Mực nền theo trạm đo thật để
  GĐ2+ (User Story 7).
- H: Nước dâng theo cách nào? → Đ: Theo độ cao của mỗi điểm so với lòng sông gần nhất mà nước chảy về. Mực +X nghĩa là mọi
  điểm thấp hơn lòng sông gần nhất của nó cộng X đều ngập. Cách này giữ được độ dốc của sông (không coi cả xã là một chậu
  nước phẳng) và bảo đảm mực cao hơn luôn phủ vùng của mực thấp hơn. Không mô phỏng dòng chảy, thời gian lũ truyền tới, đê,
  cống hay nước biển dâng.
- H: Sai số độ cao của mô hình lớn hơn bước 10 cm của thanh trượt thì con số còn ý nghĩa không? → Đ: Có, nếu đọc đúng: con số
  cho biết **xu hướng** (nước lên thêm thì thêm khoảng bao nhiêu hộ) chứ không khẳng định một nhà cụ thể sẽ ngập. Vì vậy mỗi số
  đi kèm khoảng `[số ở mực − sai số; số ở mực + sai số]`, thẻ một nhà chỉ ghi lớp độ sâu (dưới 0,5 m, 0,5–1 m, 1–2 m, trên
  2 m) chứ không ghi số xăng-ti-mét, và sa bàn không phải căn cứ sơ tán từng hộ.
- H: Ai được dùng? → Đ: Cán bộ trực và người chỉ huy được xem và kéo thanh. Chỉ người chỉ huy được đưa hộ vào rà soát. Vị trí
  nhà là vị trí của người yếu thế nên không có trang công khai; giám khảo xem qua màn hình của người trình bày.
- H: Phóng đại độ cao có làm sai con số không? → Đ: Không. Phóng đại chỉ đổi hình vẽ; số tính trên độ cao thật. Khi phóng đại
  khác 1 lần, nhãn "Độ cao phóng đại ×N" luôn hiện.
- H: Hộ vào rà soát theo mô phỏng có làm đổi độ phủ của F38 không? → Đ: Không. Độ phủ tính trên vùng ngập thật; đưa hộ giả
  định vào mẫu số sẽ làm con số chính của xã sai đi.
- H: Đưa nhiều lần ở nhiều mực thì sao? → Đ: Mỗi xã chỉ có một danh sách theo dõi mô phỏng đang hiệu lực. Đưa lần mới thay danh
  sách cũ (ghi nhật ký); người chỉ huy xóa được; đóng đợt của F38 thì danh sách hết hiệu lực.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

Story 1–6 ở GĐ1 (Chung kết 08/01/2027). Story 7 ở GĐ2+. Ngày 12/12 không có phần nào của F40.

### User Story 1 — Kéo thanh mực nước, thấy nước dâng và số đếm tức thì [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy, cán bộ trực

22h đêm 19/11, nước đang ở mực của lớp vùng ngập lúc 21h. Người chỉ huy mở sa bàn, nghiêng góc nhìn theo dòng sông, kéo thanh
lên +50 cm. Mặt nước lan vào hai xóm ven sông; 38 nóc nhà mới tô nổi; bảng số ghi "khoảng 41 hộ (32–55), trong đó 9 hộ có người
yếu thế". Một nhà một tầng nổi viền đỏ "có thể ngập tới mái".

**Vì sao ưu tiên này**: đây là câu hỏi chỉ huy cần trả lời trước khi nước tới; bản đồ phẳng không cho thấy chỗ trũng.

**Kiểm thử độc lập (Independent Test)**: nạp dữ liệu sa bàn mẫu và sổ hộ mẫu; đặt thanh ở 0, +50, +100 cm; đọc kết quả và thời
gian tính; so tập nhà giữa các mực.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-01** (tiêu chí 1 của danh mục) — **Given** mô hình độ cao lưu sẵn của xã demo, **When** kéo thanh mực nước thêm
   50 cm, **Then** vùng ngập ước tính và số nóc nhà bị ảnh hưởng được tính lại trong ≤ 1 giây `[Mục tiêu]` và mọi con số có
   nhãn "mô phỏng ước tính".
2. **AC-F40-02** (tiêu chí 2 của danh mục) — **Given** hai mực nước h1 thấp hơn h2, **When** so kết quả, **Then** tập nhà bị
   ảnh hưởng ở h1 là tập con của tập ở h2.
3. **AC-F40-07** — **Given** lớp vùng ngập hiện hành có phiên bản V, **When** mở sa bàn, **Then** thanh ở 0 cm là mực nền
   hiệu chỉnh theo V, cạnh thanh ghi "mực nền theo lớp ngập V, khớp N%", và khi N dưới ngưỡng thì ghi thêm "mực nền chưa tin
   cậy".
4. **AC-F40-08** — **Given** sa bàn đang mở, **When** dùng thanh, **Then** thanh đi theo bước 10 cm trong khoảng −100 cm tới
   +300 cm `[Mục tiêu]`, và nhãn ghi giá trị có dấu (ví dụ "+50 cm so với mực hiện tại").
5. **AC-F40-09** — **Given** một nhà trên sa bàn, **When** bấm vào nhà, **Then** thẻ chỉ hiện mã hộ, thôn, các cờ, trạng thái
   hộ của F38 và lớp độ sâu ước tính ở mực đang chọn (dưới 0,5 m, 0,5–1 m, 1–2 m, trên 2 m), không có tên người hay số điện
   thoại, không có số xăng-ti-mét.
6. **AC-F40-35** — **Given** sổ hộ mẫu và mực đang chọn, **When** bảng số hiển thị, **Then** bảng có đủ diện tích ngập, số
   nóc nhà, số hộ, số hộ có người yếu thế và số hộ còn "chưa rõ", và diện tích, số nóc nhà, số hộ ở mực thấp hơn không lớn hơn ở
   mực cao hơn.
7. **AC-F40-10** — **Given** một nhà một tầng có độ sâu ước tính từ 1,5 m trở lên `[Mục tiêu]` ở mực đang chọn, **When** hiển
   thị, **Then** nhà được tô "có thể ngập tới mái" và bảng số có dòng đếm riêng các nhà này.

---

### User Story 2 — Con số trung thực: nguồn, độ phân giải, khoảng sai số [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy, cán bộ trực, giám khảo (xem)

Giám khảo hỏi: "Mô hình 30 m mà các bạn cho kéo từng 10 cm, có tin được không?". Người trình bày chỉ vào bảng: mỗi số có khoảng
đi kèm, có dòng nguồn, độ phân giải, sai số độ cao, và câu "chỉ để hình dung xu hướng, không mô phỏng đê, cống, dòng chảy".

**Vì sao ưu tiên này**: một sa bàn đẹp mà con số không rõ nguồn làm người chỉ huy tin sai; hiến pháp cấm trình bày mục tiêu như
kết quả (AG8).

**Kiểm thử độc lập (Independent Test)**: dựng dữ liệu sa bàn mẫu có sai số độ cao cấu hình; đọc bảng số và dòng ghi nguồn ở ba
mực; đổi phóng đại; tắt sổ hộ.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-11** — **Given** sai số độ cao của mô hình là u, **When** hiển thị số ở mực s, **Then** mỗi số đếm và diện tích
   ghi giá trị ở s kèm khoảng từ giá trị ở s − u tới giá trị ở s + u (ví dụ "khoảng 41 hộ (32–55)").
2. **AC-F40-12** — **Given** sa bàn đang mở, **When** xem bảng số, **Then** bảng ghi nguồn mô hình độ cao, năm, độ phân giải,
   sai số độ cao, phiên bản dữ liệu sa bàn và câu giới hạn "không mô phỏng dòng chảy, đê, cống, nước biển dâng; chỉ để hình
   dung xu hướng, không phải căn cứ sơ tán từng hộ".
3. **AC-F40-13** — **Given** phóng đại độ cao khác 1 lần, **When** hiển thị, **Then** nhãn "Độ cao phóng đại ×N" luôn hiện và
   mọi con số giống hệt khi phóng đại bằng 1.
4. **AC-F40-14** — **Given** xã chưa có sổ hộ, **When** mở sa bàn, **Then** dòng số hộ ghi "Chưa có sổ hộ", còn diện tích và
   số nóc nhà vẫn hiện với ghi chú "ước tính theo ô 200 m".
5. **AC-F40-15** — **Given** thanh mực nước đổi giữa hai mực bất kỳ, **When** đọc mức ưu tiên và đề xuất điều động của mọi sự
   vụ, **Then** không gì thay đổi: kết quả sa bàn không phải đầu vào của xếp ưu tiên hay điều động.

---

### User Story 3 — Đưa hộ bị ảnh hưởng vào hàng rà soát, chỉ là gợi ý [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy

Ở +50 cm, sa bàn cho thấy 23 hộ ở hai xóm chưa ngập nhưng sẽ ngập, 14 hộ trong số đó chưa rõ tình trạng. Người chỉ huy bấm
"đưa các hộ này vào rà soát". Bản xem trước ghi: "thêm 14 hộ; bỏ qua 7 hộ đã rõ tình trạng; 2 hộ đã ở trong hàng rà soát". Người
chỉ huy xác nhận; cán bộ trực thấy 14 dòng mới, nhãn "theo mô phỏng +50 cm", nằm sau các hộ đang ngập thật, để gọi trước khi
nước tới.

**Vì sao ưu tiên này**: biến câu "nếu" thành việc làm sớm mà không phá luật: hàng rà soát chỉ gợi ý gọi hoặc đi kiểm tra, người
quyết vẫn là cán bộ.

**Kiểm thử độc lập (Independent Test)**: sổ hộ mẫu có hộ ở các trạng thái khác nhau, trong và ngoài vùng ngập thật; đưa vào rà
soát ở +50 cm bằng hai vai; đọc hàng rà soát, độ phủ, hàng sự vụ, nhật ký.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-05** (tiêu chí 5 của danh mục) — **Given** một kết quả mô phỏng, **When** người chỉ huy bấm "đưa các hộ này vào
   rà soát", **Then** các hộ chưa rõ được thêm vào hàng rà soát kèm lý do "mô phỏng mực nước" và không sự vụ hay lệnh điều đội
   nào được tạo tự động.
2. **AC-F40-16** — **Given** người dùng vai `truc_xa`, **When** gọi thao tác đưa vào rà soát, **Then** bị từ chối, nút không
   hiện trên giao diện và không có bản ghi danh sách theo dõi nào.
3. **AC-F40-17** — **Given** người chỉ huy mở bản xem trước, **When** đọc, **Then** bản xem trước ghi số hộ sẽ thêm, số hộ bỏ
   qua vì đã rõ tình trạng, số hộ đã ở trong hàng rà soát, mực đã chọn và phiên bản dữ liệu; chỉ khi xác nhận mới ghi.
4. **AC-F40-18** — **Given** hàng rà soát có cả hộ trong vùng ngập thật và hộ theo mô phỏng, **When** hiển thị, **Then** hộ
   theo mô phỏng có nhãn "theo mô phỏng +X cm", nằm sau mọi hộ trong vùng ngập thật, mỗi hộ chỉ có một dòng, và độ phủ của xã
   không đổi so với trước khi đưa.
5. **AC-F40-19** — **Given** đã có một danh sách theo dõi mô phỏng, **When** người chỉ huy đưa ở mực khác, xóa danh sách, hoặc
   đóng đợt của F38, **Then** chỉ còn nhiều nhất một danh sách hiệu lực, danh sách cũ hết hiệu lực, và mỗi thao tác có một bản
   ghi nhật ký không chứa tên người hay số điện thoại.
6. **AC-F40-20** — **Given** một hộ trong danh sách theo dõi mô phỏng rơi vào vùng ngập thật khi lớp vùng ngập đổi, **When**
   hiển thị hàng rà soát, **Then** hộ chuyển sang dòng của vùng ngập thật, không còn dòng "theo mô phỏng".

---

### User Story 4 — Chạy ngoại tuyến, hạ cấp 2D và dùng được bằng bàn phím [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực, người chỉ huy

Laptop văn phòng xã không có card đồ họa rời, mạng đã mất. Cán bộ mở sa bàn: máy dựng được bản đồ nhưng không đủ sức cho 3D, nên
sa bàn mở ở bản 2D; thanh trượt và con số y như trên máy chỉ huy. Một cán bộ khác dùng bàn phím: phím mũi tên tăng giảm 10 cm.

**Vì sao ưu tiên này**: hiến pháp đòi demo chạy ngoại tuyến (AG7); sa bàn mà chỉ chạy trên máy mạnh thì không phải tính năng
của xã.

**Kiểm thử độc lập (Independent Test)**: chặn mọi yêu cầu ra Internet; mở sa bàn ở ba cấu hình: đủ 3D, tắt 3D, không dựng được
bản đồ; bật giảm chuyển động; điều khiển chỉ bằng bàn phím.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-03** (tiêu chí 3 của danh mục) — **Given** máy không có mạng, **When** mở sa bàn, **Then** địa hình, mặt nước và
   nhà vẫn hiển thị từ dữ liệu trên máy.
2. **AC-F40-04** (tiêu chí 4 của danh mục) — **Given** người dùng bật giảm chuyển động hoặc máy không dựng được 3D, **When** mở
   sa bàn, **Then** hiển thị bản 2D có cùng các con số.
3. **AC-F40-21** — **Given** máy không dựng được bản đồ, **When** mở sa bàn, **Then** thanh trượt và bảng số vẫn dùng được, kèm
   dòng "Máy này không vẽ được bản đồ; các con số vẫn đúng".
4. **AC-F40-22** — **Given** thanh mực nước đang được chọn bằng bàn phím, **When** bấm mũi tên, Page Up hoặc Page Down, Home
   hoặc End, **Then** mực đổi 10 cm, 50 cm, hoặc tới hai đầu thang; nút "Về mực hiện tại" đưa thanh về 0; và trình đọc màn
   hình đọc được giá trị kèm số hộ (ví dụ "cộng 50 xăng-ti-mét, khoảng 41 hộ bị ảnh hưởng").
5. **AC-F40-23** — **Given** người dùng bật giảm chuyển động, **When** đổi mực nước hoặc chọn một nhà, **Then** mặt nước nhảy
   thẳng tới mực mới và góc nhìn không bay, không xoay tự động.
6. **AC-F40-24** — **Given** màn hình rộng dưới 768 px, **When** mở sa bàn, **Then** sa bàn ở bản 2D, bảng số nằm trên bản đồ và
   thanh trượt có vùng chạm từ 44 px trở lên.

---

### User Story 5 — Mượt trên laptop demo [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người trình bày, người chỉ huy

**Vì sao ưu tiên này**: sa bàn giật làm giám khảo nghi chất lượng kỹ thuật; hiến pháp coi hiệu năng là một tính năng
(`docs/tong-the/03-giao-dien.md` nguyên tắc 7).

**Kiểm thử độc lập (Independent Test)**: kịch bản tự động xoay, zoom, kéo thanh liên tục trên laptop demo; đếm khung hình và đo
thời gian; ghi cấu hình máy.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-06** (tiêu chí 6 của danh mục) — **Given** laptop demo, **When** xoay và zoom sa bàn liên tục 30 giây, **Then** tốc
   độ khung hình trung vị ≥ 45 khung/giây `[Mục tiêu]`.
2. **AC-F40-25** — **Given** laptop demo và dữ liệu đã trên máy, **When** mở sa bàn từ bàn trực, **Then** địa hình, mặt nước, nhà
   và bảng số hiện đủ trong ≤ 3 giây `[Mục tiêu]`.
3. **AC-F40-26** — **Given** kéo thanh mực nước liên tục 10 giây, **When** đo, **Then** tốc độ khung hình trung vị ≥ 45
   khung/giây và bảng số không trễ quá 1 giây so với vị trí thanh `[Mục tiêu]`.
4. **AC-F40-27** — **Given** 5 giây đầu ở 3D có tốc độ khung hình trung vị dưới 30 khung/giây `[Mục tiêu]`, **When** đo xong,
   **Then** sa bàn đề nghị chuyển sang 2D (không tự ép) và nhớ lựa chọn trên máy đó.

---

### User Story 6 — Dữ liệu sa bàn dựng lại được và đúng giấy phép [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: nhóm phát triển, Vai A

**Vì sao ưu tiên này**: Ban tổ chức có quyền kiểm tra mã và dữ liệu; một tệp độ cao không rõ nguồn, hoặc mang giấy phép cấm
dùng cho sản phẩm, là rủi ro bị loại.

**Kiểm thử độc lập (Independent Test)**: chạy script dựng hai lần trên cùng đầu vào; so mã kiểm; thử đầu vào mang giấy phép
không nằm trong danh sách cho phép; so độ cao lưu cho từng hộ với giá trị đọc trực tiếp từ dữ liệu.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-28** — **Given** cùng tệp độ cao đầu vào và cùng tham số, **When** chạy script dựng hai lần, **Then** mọi tệp kết
   quả có cùng mã kiểm.
2. **AC-F40-29** — **Given** tệp mô tả dữ liệu đầu vào ghi một giấy phép không nằm trong danh sách cho phép (ví dụ một giấy phép
   phi thương mại), **When** chạy script dựng, **Then** script dừng, báo lý do và không ghi tệp kết quả.
3. **AC-F40-30** — **Given** dữ liệu sa bàn đã dựng, **When** mở sa bàn, **Then** dòng ghi nguồn bắt buộc của nhà cung cấp dữ
   liệu độ cao hiện trên bản đồ.
4. **AC-F40-31** — **Given** sổ hộ mẫu, **When** máy chủ nạp dữ liệu sa bàn, **Then** độ cao so với lòng sông gán cho mỗi hộ
   bằng giá trị đọc trực tiếp từ dữ liệu tại vị trí nhà (hoặc tâm thôn với hộ chỉ có thôn).
5. **AC-F40-32** — **Given** dữ liệu sa bàn được dựng lại thành phiên bản mới, **When** mở sa bàn và đọc danh sách theo dõi cũ,
   **Then** sa bàn ghi phiên bản mới, còn danh sách theo dõi giữ phiên bản và mực mà nó được tạo.

---

### User Story 7 — Thay nguồn độ cao và mực nền qua bộ nối có bản giả lập [GĐ2+] (Ưu tiên story: Thấp)

**Vai trò người dùng**: Vai B, người chỉ huy

Khi có dữ liệu độ cao chi tiết hơn (đo bằng tia laser từ máy bay, hoặc dữ liệu của ngành đo đạc) và trạm đo mực nước của
tỉnh, sa bàn dùng chúng mà không sửa mã.

**Vì sao ưu tiên này**: luật dự án đòi mọi kết nối ra ngoài có bộ nối và bản giả lập; độ phân giải là giới hạn lớn nhất của sa
bàn GĐ1.

**Kiểm thử độc lập (Independent Test)**: đăng ký một nguồn độ cao mẫu chi tiết hơn qua cấu hình; dựng lại; bật bản giả lập
trạm đo; đổi mực đo.

**Kịch bản chấp nhận (Acceptance Scenarios)**:

1. **AC-F40-33** — **Given** một nguồn độ cao mới được khai báo trong cấu hình nguồn (đường dẫn, giấy phép, câu ghi nguồn, độ
   phân giải, sai số), **When** chạy script dựng, **Then** dữ liệu sa bàn mới được tạo mà không sửa mã và sa bàn ghi độ phân
   giải, sai số mới.
2. **AC-F40-34** — **Given** bản giả lập trạm đo mực nước đang bật và báo mực tăng 40 cm, **When** sa bàn cập nhật, **Then** mực
   nền dịch theo, dòng mực nền ghi "theo trạm đo (mô phỏng)", và không gì khác ngoài hiển thị thay đổi.

---

### Trường hợp biên (Edge Cases)

- **Hộ nằm ngoài khu vực có dữ liệu độ cao**: không tính vào số đếm; bảng số ghi riêng "N hộ ngoài khu vực mô hình".
- **Hộ chỉ có tâm thôn**: tính theo tâm thôn như F38; vẽ là điểm thôn, không vẽ nhà; thẻ ghi "vị trí theo thôn".
- **Ô thiếu độ cao trong dữ liệu** (vùng nước, mây che khi đo): không bao giờ tính là ngập; diện tích ghi riêng phần "không có dữ
  liệu".
- **Vùng ven biển, cửa sông**: mô hình theo lòng sông không mô phỏng nước biển hay triều cường; khu vực này mang ghi chú riêng
  trên sa bàn.
- **Lớp vùng ngập đổi phiên bản** khi sa bàn đang mở: mực nền hiệu chỉnh lại, thanh giữ độ lệch đang chọn, nhãn đổi; danh sách
  theo dõi lưu mực tuyệt đối của mô hình nên tập hộ của nó không đổi theo mực nền.
- **Lớp vùng ngập trống**: mực nền là mực lòng sông, nhãn "chưa hiệu chỉnh".
- **Kéo thanh rất nhanh**: chỉ kết quả của vị trí cuối được dùng; không có yêu cầu dồn lại.
- **Hai người cùng xem**: thanh trượt là của riêng mỗi người; chỉ danh sách theo dõi là dùng chung.
- **Sổ hộ đổi khi sa bàn đang mở** (thêm hộ, đổi trạng thái): bảng số và màu nhà cập nhật trong lần làm mới kế tiếp.
- **Người chỉ huy đưa vào rà soát mà không có hộ nào chưa rõ**: bản xem trước ghi "không có hộ nào để thêm"; không ghi danh sách.
- **Dữ liệu sa bàn chưa được dựng trên máy**: sa bàn ghi "chưa có dữ liệu sa bàn" kèm lệnh dựng; bàn trực không bị ảnh hưởng.

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001** [GĐ1]: Sa bàn PHẢI dựng địa hình của khu vực demo từ dữ liệu độ cao lưu sẵn trên máy, vẽ nhà từ sổ hộ của F38, và
  có thanh mực nước tính bằng xăng-ti-mét so với mực hiện tại (AC-F40-01, AC-F40-08).
- **FR-002** [GĐ1]: Vùng ngập ở mực s PHẢI gồm đúng các điểm có độ cao so với lòng sông gần nhất không lớn hơn s; mực cao hơn
  PHẢI phủ vùng của mực thấp hơn (AC-F40-02).
- **FR-003** [GĐ1]: Diện tích ngập, số nóc nhà, số hộ, số hộ có người yếu thế, số nhà một tầng có thể ngập tới mái PHẢI tính
  lại khi thanh đổi, trong thời hạn ở SC-001 (AC-F40-01, AC-F40-10, AC-F40-35).
- **FR-004** [GĐ1]: Mực nền PHẢI là mực có vùng nước trùng nhất với lớp vùng ngập hiện hành; sa bàn PHẢI ghi phiên bản lớp,
  chỉ số trùng khớp và cảnh báo khi dưới ngưỡng (AC-F40-07).
- **FR-005** [GĐ1]: Mọi con số PHẢI có nhãn "mô phỏng ước tính" và khoảng sai số theo sai số độ cao; bảng số PHẢI ghi nguồn,
  năm, độ phân giải, sai số, phiên bản dữ liệu và câu giới hạn mô hình (AC-F40-11, AC-F40-12).
- **FR-006** [GĐ1]: Thẻ một nhà PHẢI chỉ hiện mã hộ, thôn, cờ, trạng thái hộ và lớp độ sâu; KHÔNG ĐƯỢC hiện tên, số điện thoại
  hay độ sâu tính bằng xăng-ti-mét (AC-F40-09).
- **FR-007** [GĐ1]: Phóng đại độ cao KHÔNG ĐƯỢC đổi con số; nhãn phóng đại PHẢI hiện khi khác 1 lần (AC-F40-13).
- **FR-008** [GĐ1]: Khi chưa có sổ hộ, sa bàn PHẢI vẫn ghi diện tích và số nóc nhà ước tính theo ô (AC-F40-14).
- **FR-009** [GĐ1]: Kết quả sa bàn KHÔNG ĐƯỢC là đầu vào của xếp ưu tiên, gộp trùng, kiểm chứng hay điều động (AC-F40-15).
- **FR-010** [GĐ1]: Chỉ vai `chi_huy` được tạo, thay hoặc xóa danh sách theo dõi mô phỏng; thao tác PHẢI qua bản xem trước và
  xác nhận; KHÔNG ĐƯỢC tạo sự vụ, gửi tin hay điều đội (AC-F40-05, AC-F40-16, AC-F40-17).
- **FR-011** [GĐ1]: Hàng rà soát của F38 PHẢI gồm thêm các hộ ở "chưa rõ" hoặc "mất liên lạc" của danh sách theo dõi đang hiệu
  lực, nhãn "theo mô phỏng +X cm", xếp sau mọi hộ của vùng ngập thật, mỗi hộ một dòng; độ phủ KHÔNG ĐƯỢC đổi
  (AC-F40-18, AC-F40-20).
- **FR-012** [GĐ1]: Mỗi xã PHẢI có nhiều nhất một danh sách theo dõi hiệu lực; tạo, thay, xóa và hết hiệu lực khi đóng đợt PHẢI
  ghi nhật ký (AC-F40-19).
- **FR-013** [GĐ1]: Sa bàn PHẢI chạy khi không có mạng, với mọi dữ liệu trên máy (AC-F40-03).
- **FR-014** [GĐ1]: Sa bàn PHẢI có bản 2D cùng con số khi bật giảm chuyển động, khi máy không dựng được 3D hoặc màn hình hẹp, và
  PHẢI giữ thanh trượt và bảng số khi không dựng được bản đồ (AC-F40-04, AC-F40-21, AC-F40-24).
- **FR-015** [GĐ1]: Thanh mực nước PHẢI điều khiển được bằng bàn phím và đọc được bằng trình đọc màn hình; giảm chuyển động PHẢI
  tắt mọi chuyển động tự động (AC-F40-22, AC-F40-23).
- **FR-016** [GĐ1]: Sa bàn PHẢI đạt các ngưỡng hiệu năng ở SC-003, SC-004 và đề nghị chuyển 2D khi máy yếu (AC-F40-06, AC-F40-25,
  AC-F40-26, AC-F40-27).
- **FR-017** [GĐ1]: Script dựng dữ liệu sa bàn PHẢI cho kết quả giống hệt nhau trên cùng đầu vào, PHẢI từ chối đầu vào có giấy
  phép ngoài danh sách cho phép, và PHẢI ghi tệp mô tả gồm nguồn, giấy phép, câu ghi nguồn, độ phân giải, sai số, mã kiểm
  (AC-F40-28, AC-F40-29).
- **FR-018** [GĐ1]: Bản đồ PHẢI hiện câu ghi nguồn bắt buộc của dữ liệu độ cao (AC-F40-30).
- **FR-019** [GĐ1]: Độ cao gán cho từng hộ PHẢI do máy chủ đọc từ dữ liệu sa bàn; vị trí hộ KHÔNG ĐƯỢC nằm trong tệp tĩnh công
  khai (AC-F40-31).
- **FR-020** [GĐ1]: Danh sách theo dõi PHẢI lưu mực tuyệt đối và phiên bản dữ liệu sa bàn mà nó được tạo (AC-F40-32).
- **FR-021** [GĐ2+]: Nguồn độ cao và nguồn mực nền PHẢI thay được qua cấu hình bộ nối, mỗi bộ nối có bản giả lập ghi nhãn
  "mô phỏng" (AC-F40-33, AC-F40-34).

### Thực thể chính (Key Entities)

- **Dữ liệu sa bàn (`SandboxDataset`) (mới)**: phiên bản, khung khu vực, nguồn độ cao, năm, giấy phép, câu ghi nguồn, độ phân
  giải, sai số độ cao, ngưỡng dòng sông, mã kiểm của từng tệp.
- **Mực nền (`StageBaseline`) (mới)**: mực tuyệt đối của mô hình, phiên bản lớp vùng ngập, chỉ số trùng khớp, nguồn (lớp ngập,
  chưa hiệu chỉnh, trạm đo mô phỏng), thời điểm tính.
- **Kết quả mô phỏng mực nước (`FloodStageResult`) (mới)**: mực tuyệt đối, độ lệch so với mực nền, diện tích, số nóc nhà, số
  hộ, số hộ có người yếu thế, số nhà có thể ngập tới mái, số hộ chưa rõ, giá trị dưới và trên của khoảng sai số, số hộ ngoài
  khu vực, phiên bản dữ liệu, thời điểm.
- **Danh sách theo dõi mô phỏng (`SimulatedWatch`) (mới)**: mã, xã, mực tuyệt đối, độ lệch lúc tạo, phiên bản dữ liệu, mã các
  hộ, người tạo, thời điểm, hiệu lực, lý do hết hiệu lực.
- **Độ cao của hộ (`HouseholdStage`) (mới)**: mã hộ, độ cao so với lòng sông gần nhất (xăng-ti-mét), cách lấy (vị trí nhà, tâm
  thôn, ngoài khu vực).

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng | Kiểm tra ngữ nghĩa |
|---|---|---|---|
| Vào | `Household` (mới) của F38 | mã hộ, thôn, vị trí, độ phân giải vị trí, cờ | Hộ chỉ có thôn tính theo tâm thôn |
| Vào | `HouseholdStatus` (mới) của F38 | trạng thái hiện tại | Chỉ "chưa rõ", "mất liên lạc" vào danh sách theo dõi |
| Vào | Lớp vùng ngập theo xã của F22 | đa giác, phiên bản | Chỉ dùng để hiệu chỉnh mực nền và loại hộ đã trong vùng ngập thật |
| Vào | Lớp số nhà theo ô của F38 | mã ô, số nhà | Ước tính số nóc nhà khi chưa có sổ hộ |
| Ra | `SandboxDataset`, `StageBaseline`, `FloodStageResult`, `HouseholdStage` (mới) | như mục Thực thể chính | Mọi số có giá trị dưới ≤ giữa ≤ trên; mực cao hơn không cho số nhỏ hơn |
| Ra | `SimulatedWatch` (mới) | như mục Thực thể chính | Một danh sách hiệu lực mỗi xã; người tạo vai `chi_huy` |
| Ra | Dòng rà soát `ReviewRow` (mới) của F38 | thêm trường cơ sở (vùng ngập thật hoặc mô phỏng) và mực | Hộ theo mô phỏng xếp sau; một dòng mỗi hộ |
| Ra | `DecisionLogEntry` | `SANDBOX:WATCH_CREATED`, `SANDBOX:WATCH_REPLACED`, `SANDBOX:WATCH_CLEARED`, `SANDBOX:WATCH_EXPIRED` (mới) | Không tên, không số điện thoại, không tọa độ |

## Trạng thái nghiệp vụ chạm tới

F40 không thêm, không đổi trạng thái sự vụ nào và không ghi trạng thái hộ. Danh sách theo dõi có vòng đời riêng: hiệu lực → hết
hiệu lực (bị thay, bị xóa, hoặc đợt F38 đóng); xem data-model.md.

## Bất biến liên quan

| Mã | Cách F40 giữ | Kịch bản kiểm |
|---|---|---|
| AG2 | Không mô hình ngôn ngữ nào tham gia; kết quả sa bàn không vào xếp ưu tiên hay điều động | AC-F40-15 |
| AG3 | Không hành động nào ra ngoài hệ thống; danh sách theo dõi chỉ là gợi ý trong hàng rà soát, do người chỉ huy xác nhận | AC-F40-05, AC-F40-16, AC-F40-17 |
| AG6 | Vị trí hộ chỉ đi qua điểm có xác thực; tệp tĩnh chỉ chứa địa hình và độ cao so với lòng sông, là dữ liệu công cộng | AC-F40-31 |
| AG7 | Mọi dữ liệu và phép tính trên máy; chạy được khi rút mạng | AC-F40-03 |
| AG8 | Nhãn "mô phỏng ước tính", khoảng sai số, nguồn, độ phân giải, câu giới hạn; ngưỡng chưa đo mang nhãn mục tiêu | AC-F40-11, AC-F40-12 |

## Vai trò của LLM

- **LLM làm gì**: không gì trong F40. Mọi phép tính là quy tắc xác định trên dữ liệu độ cao.
- **LLM KHÔNG làm gì**: không chọn hộ, không viết lý do, không đoán mực nước.
- **Khi LLM lỗi hoặc chậm**: F40 không bị ảnh hưởng.

## Hành động có hậu quả và người phê duyệt

| Hành động | Ai đề xuất | Ai phê duyệt | Luật chính sách | Ghi nhật ký |
|---|---|---|---|---|
| Tạo hoặc thay danh sách theo dõi mô phỏng | `chi_huy` (qua bản xem trước) | Chính `chi_huy` khi xác nhận | Kiểm vai của F26; không có tác dụng ra ngoài nên không qua luật chặn | `SANDBOX:WATCH_CREATED`, `SANDBOX:WATCH_REPLACED` |
| Xóa danh sách theo dõi | `chi_huy` | `chi_huy` | Kiểm vai của F26 | `SANDBOX:WATCH_CLEARED` |
| Danh sách hết hiệu lực khi đóng đợt F38 | hệ thống, theo thao tác đóng đợt của `chi_huy` | Không cần | — | `SANDBOX:WATCH_EXPIRED` |
| Kéo thanh mực nước, xoay, đổi phóng đại | `truc_xa`, `chi_huy` | Không cần (chỉ hiển thị cục bộ) | — | Không ghi |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi |
|---|---|
| ONLINE | Đầy đủ. Không tải gì từ Internet khi mở sa bàn. |
| DEGRADED | Như ONLINE. |
| OFFLINE | Như ONLINE, vì dữ liệu sa bàn, sổ hộ và máy chủ đều chạy trên máy cục bộ. |

## Dữ liệu cá nhân

| Trường | Có phải dữ liệu cá nhân? | Lưu ở đâu | Ai được xem | Gửi ra nước ngoài? |
|---|---|---|---|---|
| Vị trí nhà, cờ người yếu thế của hộ | Có (nơi ở của người khó tự sơ tán) | Sổ hộ của F38; trả qua điểm có xác thực | `truc_xa`, `chi_huy` | Không |
| Độ cao so với lòng sông của hộ | Có, khi gắn với mã hộ | Bộ nhớ máy chủ, tính lại lúc nạp | `truc_xa`, `chi_huy` | Không |
| Danh sách theo dõi mô phỏng | Có (danh sách mã hộ) | Kho của máy chủ | `truc_xa`, `chi_huy` | Không |
| Địa hình, độ cao so với lòng sông theo ô | Không (dữ liệu công cộng) | Tệp tĩnh trên máy | Mọi người | Không áp dụng |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: Bảng số tính lại trong ≤ 1 giây ở phân vị 95 khi đổi mực trên laptop demo, với sổ 2.000 hộ [Mục tiêu].
- **SC-002**: 100% cặp mực trong lưới kiểm thử thỏa tính bao hàm của tập nhà và tính không giảm của mọi số đếm [Mục tiêu].
- **SC-003**: Tốc độ khung hình trung vị ≥ 45 khung/giây khi xoay, zoom 30 giây và khi kéo thanh 10 giây trên laptop demo; cấu
  hình máy ghi kèm kết quả [Mục tiêu].
- **SC-004**: Mở sa bàn tới khi hiện đủ trong ≤ 3 giây trên laptop demo; dữ liệu sa bàn trên máy ≤ 80 MB [Mục tiêu].
- **SC-005**: Chỉ số trùng khớp của mực nền với lớp vùng ngập dùng trong demo được đo và ghi kèm mã commit; không có con số
  nào được nói như kết quả trước khi đo [Mục tiêu].
- **SC-006**: 0 sự vụ, 0 tin gửi đi, 0 lệnh điều đội phát sinh từ thao tác trên sa bàn trong mọi kiểm thử [Mục tiêu].
- **SC-007**: Script dựng cho cùng mã kiểm qua hai lần chạy, và 0 tệp kết quả được ghi khi giấy phép đầu vào ngoài danh sách cho
  phép [Mục tiêu].

## Phụ thuộc

- F38 — Người không lên tiếng: sổ hộ, trạng thái hộ, hàng rà soát, đóng đợt, lớp số nhà theo ô (PR #25, nhánh
  `spec/F38-silent-households`). F40 thêm cho hàng rà soát nguồn "danh sách theo dõi mô phỏng" (xem
  `contracts/review-queue-extension.md`).
- F22 — Lớp nguy cơ theo xã: lớp vùng ngập và phiên bản (PR #20).
- F12 — Bàn trực: lối vào sa bàn, nền bản đồ ngoại tuyến (PR #20).
- F02 — Nhật ký quyết định: thêm các bản ghi `SANDBOX:*` (PR #18, nhánh `spec/F02-decision-ledger`).
- F26 — Phân quyền theo vai (PR #11, nhánh `spec/F26-auth-rbac`).
- F41 — Hệ thiết kế: màu mặt nước, màu trạng thái hộ, cỡ chữ của bảng số.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F26 — PR #11 (nhánh `spec/F26-auth-rbac`).

## Ngoài phạm vi

- Mô phỏng thủy lực (dòng chảy, vận tốc, thời gian lũ truyền tới, vỡ đê, xả hồ): cần dữ liệu đo và công cụ chuyên ngành; không
  có trong lộ trình hiện tại.
- Nước biển dâng, triều cường, sóng bão: GĐ2+ qua một nguồn mực nước riêng.
- Dự báo mực nước theo giờ: sa bàn chỉ trả lời "nếu", không dự báo "khi nào".
- Trang sa bàn công khai cho người dân: không làm, vì vị trí hộ là dữ liệu nhạy cảm.
- Xuất ảnh hay báo cáo từ sa bàn: không làm ở GĐ1.

## Giả định (Assumptions)

- Khu vực sa bàn là khung bàn trực GĐ0 (Đông Đắk Lắk, `108.6,12.6,109.5,13.8`); góc nhìn mặc định đặt ở hạ lưu sông Đà Rằng.
- Mô hình độ cao GĐ1 là mô hình toàn cầu độ phân giải khoảng 30 m, có giấy phép cho phép dùng miễn phí kèm ghi nguồn; giấy phép
  được Vai A xác nhận trước khi gộp (research.md R-02). Sai số độ cao cấu hình mặc định 1,5 m `[Mục tiêu]`, chốt sau khi đọc tài
  liệu của nhà cung cấp.
- Mô hình độ cao toàn cầu đo cả mái nhà và tán cây nên độ cao ở xóm đông nhà cao hơn mặt đất; khoảng sai số và câu giới hạn nói
  rõ điều này.
- Ngưỡng trùng khớp của mực nền: 50% `[Mục tiêu]`. Ngưỡng "có thể ngập tới mái": nhà một tầng, độ sâu ước tính từ 1,5 m
  `[Mục tiêu]`. Vai A chốt sau khi hỏi cán bộ xã.
- Một hộ trong sổ ứng với một nhà; số nóc nhà khi có sổ hộ là số nhà có tọa độ, khi chưa có sổ là ước tính theo ô.
- Lớp vùng ngập trong demo là lớp tổng hợp của S1; chỉ số trùng khớp trên lớp tổng hợp chỉ minh họa cách hiệu chỉnh.
- Tên sản phẩm đổi theo PR sửa hiến pháp; F40 không tự đổi.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit 3b461f6)

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F40-01 | Chưa | Bản đồ hiện tại phẳng, tắt xoay và nghiêng `web/src/components/map/incident-map.tsx:114-125` | T020, T022, T023, T024 |
| AC-F40-02 | Chưa | — | T009, T017 |
| AC-F40-03 | Chưa | Nền bản đồ ngoại tuyến của F12 dùng cùng cách tệp tĩnh trên máy `web/scripts/fetch-tiles.mjs:1-14` | T045, T054 |
| AC-F40-04 | Chưa | — | T046, T048, T049 |
| AC-F40-05 | Chưa | — | T035, T040, T041, T042 |
| AC-F40-06 | Chưa | — | T055, T058, T059 |
| AC-F40-07 | Chưa | Lớp vùng ngập có phiên bản `backend/src/cuunan/geo/coords.py:58-90`; nạp ở `backend/src/cuunan/service/center.py:141` | T010, T018, T026 |
| AC-F40-08 | Chưa | — | T020, T024 |
| AC-F40-09 | Chưa | — | T021, T025 |
| AC-F40-10 | Chưa | — | T017, T021, T025 |
| AC-F40-11 | Chưa | — | T028, T032, T033 |
| AC-F40-12 | Chưa | — | T031, T033 |
| AC-F40-13 | Chưa | — | T031, T034 |
| AC-F40-14 | Chưa | — | T029, T032, T033 |
| AC-F40-15 | Chưa | — | T030 |
| AC-F40-16 | Chưa | — | T036, T041, T043 |
| AC-F40-17 | Chưa | — | T035, T040, T043 |
| AC-F40-18 | Chưa | — | T038, T042, T044 |
| AC-F40-19 | Chưa | — | T037, T040 |
| AC-F40-20 | Chưa | — | T038, T042 |
| AC-F40-21 | Chưa | — | T046, T050 |
| AC-F40-22 | Chưa | — | T047, T051 |
| AC-F40-23 | Chưa | — | T047, T052 |
| AC-F40-24 | Chưa | — | T046, T053 |
| AC-F40-25 | Chưa | — | T055, T058 |
| AC-F40-26 | Chưa | — | T055, T058 |
| AC-F40-27 | Chưa | — | T056, T057 |
| AC-F40-28 | Chưa | — | T006, T012, T013 |
| AC-F40-29 | Chưa | — | T005, T011 |
| AC-F40-30 | Chưa | — | T060, T062 |
| AC-F40-31 | Chưa | — | T008, T016 |
| AC-F40-32 | Chưa | — | T037, T040, T060, T062 |
| AC-F40-33 | Chưa | — | T064, T066 |
| AC-F40-34 | Chưa | — | T065, T067, T069 |
| AC-F40-35 | Chưa | — | T009, T017, T033 |

Ghi chú đối chiếu:

- Đọc mã ở `backend/` và `web/` của commit 3b461f6 (nền của nhánh `docs/tong-the`). Không có mã nào về sa bàn, dữ liệu độ
  cao hay danh sách theo dõi; mọi AC là "Chưa".
- Lớp vùng ngập hiện có (`data/reference/flood_zones.geojson`) là 10 đa giác tổng hợp quanh tâm đơn vị cũ, không phải ranh ngập
  thật; mực nền hiệu chỉnh trên lớp này chỉ để minh họa cách làm (mục Giả định).
- Bản đồ bàn trực tắt xoay (`dragRotate: false`, `pitchWithRotate: false`) ở `web/src/components/map/incident-map.tsx:121-124`;
  sa bàn là một màn riêng nên không đổi hành vi của bản đồ bàn trực.
