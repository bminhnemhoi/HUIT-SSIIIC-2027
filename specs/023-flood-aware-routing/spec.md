# F23 — Định tuyến tránh đa giác ngập

<!--
  Spec của F23 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: tools/check_specs.py --strict specs/023-flood-aware-routing
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
  Đây là BẢN NHÁP cho chủ spec (xem dòng "Chủ spec"); chủ spec dùng nguyên, sửa hoặc bỏ.
-->

**Mã tính năng**: F23
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: L
**Vai phụ trách**: Vai D (frontend, GIS và định tuyến); phối hợp Vai B (bộ giải, kho, nhật ký), Vai E (kịch bản đường ngập mẫu, kiểm thử), Vai C (lệnh so sánh), Vai A (lời trình bày trước hội đồng, duyệt nguồn dữ liệu đường)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Nhánh spec**: `docs/speckit-specs`
**Thư mục**: `specs/023-flood-aware-routing/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F23; F14 là phụ thuộc); bản idea thống nhất (issue #13: mục 6.2, 6.3, 6.5, 8, 9, 10); hiến pháp `.specify/memory/constitution.md` (nguyên tắc I, IV, V, VI, VII, VIII, XII); `docs/kien-truc/README.md` mục 4 và 7; ADR-0004, ADR-0006, ADR-0007; spec F14 `specs/014-dispatch-proposal/spec.md`; báo cáo dự án mục 7.4, 10.1, 10.2, 13

## Tóm tắt

Phương án điều động của F14 hiện tính thời gian di chuyển bằng đường chim bay nhân hệ số 1,4, nên không biết
đường nào đang ngập. Một đội xe có thể được đề xuất đi qua đúng đoạn đường đã chìm, còn thời gian tới nơi trông
ngắn hơn thực tế. F23 cho người chỉ huy một phương án mà mỗi lệnh đường bộ có tuyến không cắt vùng ngập, thời
gian tới nơi tính trên tuyến đó, và phương án ghi rõ đã dùng phiên bản nào của lớp vùng ngập. Đội ca nô được
tính theo mặt nước, không theo đường bộ. Thành phần tất định quyết tuyến; mô hình ngôn ngữ không chọn tuyến.

GĐ0 (Vòng Loại 12/12/2026, đóng băng mã 16:00 11/12) không có tuyến tránh ngập: chưa có dữ liệu đường đã dựng,
chưa có bộ định tuyến, và lớp vùng ngập hiện là dữ liệu tổng hợp đặt quanh tâm xã. Phần việc GĐ0 là trung thực:
phương án và lời trình bày không được nói rằng tuyến đã tránh vùng ngập. GĐ1 (Chung kết 08/01/2027) làm phần
chính: tuyến đường bộ tránh đa giác ngập, ca nô theo mặt nước, vùng chặn đường do người vẽ, tuyến trên bản đồ,
dự phòng khi bộ định tuyến vắng, và báo cáo so sánh với luật "đội gần nhất".

Giá trị đo được: 0 tuyến đường bộ cắt vùng ngập trong kịch bản mẫu [Mục tiêu]; 100% phương án ghi đúng phiên
bản lớp vùng ngập đã dùng [Mục tiêu]; báo cáo p95 thời gian tiếp cận của hai phương án trên cùng kịch bản.

## Clarifications

### Phiên 2026-12-10

- H: GĐ0 của F23 gồm gì, khi danh mục ghi "Tuyến tính sẵn (thuộc F14)" còn báo cáo dự án mục 10.1 dòng 7 ghi "tuyến tránh ngập tính sẵn"? → Đ: GĐ0 không có tuyến tránh ngập và không hứa điều đó. Đối chiếu mã ngày 10/12 cho thấy chưa có dữ liệu đường đã dựng, chưa có tuyến tính sẵn trong dữ liệu tham chiếu, chưa có bộ định tuyến trong hạ tầng. Lớp vùng ngập là 10 đa giác tổng hợp đặt quanh tâm xã, nên "tránh" chúng không mang nghĩa thật. Spec F14 đã chốt GĐ0 chỉ sửa nhãn nguồn thời gian (kịch bản nhãn nguồn thời gian của F14). F23 GĐ0 vì vậy có hai việc: khóa bằng kiểm thử rằng phương án nói rõ chưa áp dụng vùng ngập (AC-F23-05), và Vai A sửa lời trình bày trước hội đồng. Căn cứ: `docs/FEATURES.md` mục 1 (F23 là nút GĐ1) và mục 5.3 (F23 làm sau 12/12); issue #13 mục 9 (định tuyến tránh vùng ngập thuộc GĐ1); hiến pháp nguyên tắc VII (AG8).
- H: `closures_snapshot` ghi gì, và thế nào là "lớp đa giác ngập đổi phiên bản" (AC-F23-02)? → Đ: Ghi định danh lớp chặn đường cùng mã nội dung, tức băm của các đa giác đã chuẩn hóa và nguồn của chúng. Phiên bản hiện tại chỉ là tên tệp cộng số đa giác, nên sửa một đỉnh mà giữ số đa giác thì phiên bản không đổi; như vậy trái AC-F23-02. Khi phương án không áp dụng lớp chặn nào, trường ghi rõ "chưa áp dụng vùng ngập", không mang mã của lớp nào. Ghi chú nguồn thời gian di chuyển tách sang trường nguồn thời gian của F14 (GĐ1). Căn cứ: chú thích của trường trong hợp đồng `DispatchPlan` ("phiên bản lớp đường ngập đã dùng"); ADR-0004 mục "Xác nhận tuân thủ" ("tuyến trả về không giao với đa giác ngập của phiên bản `closures_snapshot`").
- H: Sự vụ nằm ngay trong vùng ngập thì tuyến đường bộ tính sao, khi AC-F23-01 đòi tuyến không giao với đa giác? → Đ: Tuyến đường bộ chỉ đi tới điểm tiếp cận ở mép vùng ngập. Chặng từ mép vào điểm sự vụ là chặng đường thủy. AC-F23-01 kiểm trên phần đường bộ. Lệnh ghi rõ "đường bộ chỉ tới mép vùng ngập, chặng cuối cần đường thủy", và chặng cuối không được tính như đi xe. Việc chọn đội có phương tiện đường thủy cho ca ngập sâu thuộc F14 (kịch bản kỹ năng của F14). Căn cứ: ADR-0004 (ca nô không theo đồ thị đường bộ); issue #13 mục 6.5 ("tới được: tuyến không ngập, đi ca nô hay xe"). Với dữ liệu tổng hợp của S1, 44/59 sự vụ nằm trong vùng ngập [Đã đo: đối chiếu mã ngày 10/12/2026, issue #13 mục 6.3], nên đây là trường hợp chính chứ không phải ngoại lệ.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F23-01 … AC-F23-04 là nguyên văn tiêu chí 1–4 của F23 ở `docs/FEATURES.md` mục 3. Chỉ có một chỗ thay: tên
công nghệ lưới ở AC-F23-03 được thay bằng lời nghiệp vụ "lưới ô lục giác". AC-F23-05 trở đi là kịch bản bổ
sung. Nguồn của chúng: các lỗi và khoảng trống thấy khi đối chiếu mã, issue #13 và mô tả F23 của danh mục (đa
giác do người vẽ, dự phòng bằng phép giao). Mọi dữ liệu trong kịch bản là dữ liệu tổng hợp.

### User Story 1 — Không trình bày tuyến tránh ngập khi chưa có [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) đọc phương án trước khi duyệt; người điều khiển demo và giám
khảo xem phương án ở Vòng Loại

Ở Vòng Loại, phương án điều động vẫn dùng thời gian ước lượng theo đường chim bay. Người chỉ huy cần biết điều
đó để hỏi lại đội trước khi duyệt. Hội đồng cần nghe đúng điều hệ thống làm được. Nếu phương án hay lời trình
bày nói "tuyến đã tránh vùng ngập" thì đó là trình bày mục tiêu như kết quả.

**Vì sao ưu tiên này**: AG8 là rủi ro uy tín lớn nhất trước hội đồng. Báo cáo dự án mục 10.1 dòng 7 đã hứa
"tuyến tránh ngập tính sẵn" cho demo 12/12, nhưng mã không có. Cổng ma trận thời gian di chuyển (đang làm —
nhánh tích hợp bản đồ trực tuyến) viết lại chuỗi ghi chú của phương án, nên cần một kiểm thử khóa lời nói thật qua lần gộp
đó.

**Kiểm thử độc lập**: lập phương án từ sự vụ và đội tổng hợp, đọc trường phiên bản lớp chặn đường và bản ghi đề
xuất trong nhật ký; không cần giao diện.

**Kịch bản chấp nhận**:

1. **AC-F23-05** — **Given** hệ thống chưa áp dụng lớp vùng ngập vào thời gian di chuyển (GĐ0), **When** lập
   phương án điều động và ghi bản đề xuất vào nhật ký, **Then** trường phiên bản lớp chặn đường của phương án
   và của bản ghi nhật ký nói rõ là chưa tính vùng ngập, và không mang mã phiên bản của lớp vùng ngập nào. Điều
   này phải còn đúng sau khi gộp cổng ma trận thời gian di chuyển (đang làm — nhánh tích hợp bản đồ trực tuyến).

---

### User Story 2 — Tuyến đường bộ tránh vùng ngập [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`) duyệt phương án; đội trưởng (`doi_truong`) đi theo tuyến
trong thẻ nhiệm vụ

Khi có lớp vùng ngập, mỗi lệnh cho đội đường bộ có một tuyến không đi qua vùng ngập. Thời gian tới nơi dùng
cho bộ giải tính trên đúng tuyến đó. Phương án ghi phiên bản lớp vùng ngập đã dùng, nên người chỉ huy và người
kiểm toán biết phương án dựa trên bản đồ ngập nào.

**Vì sao ưu tiên này**: đây là phạm vi GĐ1 của danh mục và là điều kiện "tới được" của issue #13 mục 6.5. Một
đội xe được gửi qua đường đã chìm là lỗi nguy hiểm cho cả đội lẫn người chờ cứu.

**Kiểm thử độc lập**: một mạng đường tổng hợp dạng lưới, hai đội, ba sự vụ và một đa giác ngập chặn đường ngắn
nhất; kiểm bằng phép giao hình học độc lập với bộ định tuyến; không cần giao diện.

**Kịch bản chấp nhận**:

1. **AC-F23-01** — **Given** tuyến ngắn nhất cắt qua đa giác ngập, **When** định tuyến, **Then** tuyến trả về
   không giao với đa giác (kiểm bằng phép giao hình học).
2. **AC-F23-02** — **Given** lớp đa giác ngập đổi phiên bản, **When** giải lại, **Then** `closures_snapshot`
   ghi phiên bản mới.
3. **AC-F23-06** — **Given** sự vụ nằm trong một đa giác ngập và một đội đường bộ ở ngoài vùng ngập, **When**
   định tuyến cho đội đó, **Then** tuyến đường bộ dừng ở điểm tiếp cận trên mép vùng ngập và không giao với đa
   giác, lệnh ghi "đường bộ chỉ tới mép vùng ngập, chặng cuối cần đường thủy", và thời gian tới nơi không tính
   chặng cuối như đi xe.
4. **AC-F23-07** — **Given** một sự vụ P1 mà mọi đường bộ tới nó đều bị đa giác ngập chặn, và không đội đường
   thủy nào sẵn sàng, **When** lập phương án, **Then** không lệnh đường bộ nào được đề xuất cho sự vụ đó, sự vụ
   nằm trong danh sách chưa có đội với lý do "không đội nào tới được", mức P1 giữ nguyên, và bàn trực nhận cảnh
   báo thiếu đội của F14. Không cặp đội–sự vụ nào được thay bằng ước lượng đường chim bay để "lấp chỗ".
5. **AC-F23-08** — **Given** tin không dấu dùng tên đơn vị cũ "nuoc ngap toi mai roi, nha o thon Phu Thu xa Hoa
   Thinh huyen Tay Hoa Phu Yen, 5 nguoi ket" đã được định vị về xã Hòa Thịnh, tỉnh Đắk Lắk (F08) ở độ phân giải
   mức thôn, **When** lập phương án có tuyến, **Then** tuyến đi tới tọa độ đã giải của sự vụ, lệnh mang nhãn độ
   phân giải vị trí "mức thôn, chưa phải điểm chính xác", và tuyến không giao với đa giác ngập của phiên bản ghi
   trong phương án.
6. **AC-F23-09** — **Given** cùng tập đội, sự vụ và cùng phiên bản lớp vùng ngập, **When** lập phương án hai
   lần, **Then** hai phương án có cùng tuyến, cùng thời gian tới nơi và cùng `closures_snapshot`, và không bước
   nào trong việc chọn tuyến gọi mô hình ngôn ngữ.

---

### User Story 3 — Ca nô tính theo mặt nước [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); đội trưởng đội ca nô (`doi_truong`)

Ca nô không chạy trên đường bộ. Trong vùng ngập, ca nô đi thẳng trên mặt nước. Thời gian của đội ca nô vì vậy
phải tính khác đội xe, và không được thay đổi chỉ vì một đoạn đường bộ vừa bị chặn.

**Vì sao ưu tiên này**: S1 có 8 đội tổng hợp, trong đó 5 đội ca nô và 3 đội đường bộ [Đã đo: đếm
dữ liệu tham chiếu đội của S1 ngày 10/12/2026]. Nếu ca nô bị tính như xe, đội phù hợp nhất cho ca ngập sâu sẽ bị
đánh giá sai.

**Kiểm thử độc lập**: một đội ca nô và một đội đường bộ cùng căn cứ, một sự vụ trong vùng ngập; thêm một vùng
chặn đường bộ rồi giải lại; không cần giao diện.

**Kịch bản chấp nhận**:

3. **AC-F23-03** — **Given** đội đi ca nô, **When** tính chi phí, **Then** dùng đường chim bay hoặc lưới ô lục
   giác thay cho đồ thị đường bộ.
4. **AC-F23-10** — **Given** một đội ca nô và một đội đường bộ cùng có thể tới một sự vụ, **When** người trực
   thêm một vùng chặn cắt đường bộ ngắn nhất rồi giải lại, **Then** thời gian tới nơi của đội đường bộ thay đổi
   theo tuyến mới (hoặc đội đó thành "không tới được"), còn thời gian của đội ca nô giữ nguyên.

---

### User Story 4 — Vùng chặn đường do người vẽ và tuyến trên bản đồ [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) vẽ vùng chặn đường; người chỉ huy (`chi_huy`) xem tuyến
trước khi duyệt; đội trưởng (`doi_truong`) nhận tuyến sau khi lệnh được duyệt

Lớp vùng ngập lưu sẵn không biết mọi đoạn đường hỏng. Đội báo "Không tiếp cận được", người dân báo cầu sập,
thì người trực vẽ một vùng chặn trên bản đồ. Lần đề xuất sau tránh vùng đó. Trước khi duyệt, người chỉ huy thấy
tuyến của từng lệnh trên bản đồ, kèm nhãn nguồn và phiên bản lớp chặn.

**Vì sao ưu tiên này**: danh mục ghi rõ đa giác "do người vẽ". Người chỉ huy duyệt một tuyến mà không nhìn thấy
nó thì phê duyệt không thực chất (hiến pháp nguyên tắc I).

**Kiểm thử độc lập**: gọi thao tác thêm vùng chặn bằng danh tính người trực, kiểm phiên bản và nhật ký; mở màn
điều động và kiểm lớp tuyến trên bản đồ.

**Kịch bản chấp nhận**:

1. **AC-F23-11** — **Given** một phương án đang chờ duyệt và người trực vẽ thêm một vùng chặn đường kèm lý do,
   **When** lưu vùng chặn, **Then** lớp chặn có phiên bản mới, nhật ký có đúng một bản ghi thêm vùng chặn (mã
   người vẽ, mã băm của lý do, mã nội dung mới), phương án đang chờ duyệt không tự đổi, và màn điều động báo "lớp chặn đường đã
   đổi sau khi lập phương án, nên đề xuất lại". Hệ thống không tự thêm vùng chặn từ tin nhắn hay từ nút "Không
   tiếp cận được" của đội; nó chỉ gợi ý người trực vẽ.
2. **AC-F23-12** — **Given** phương án có lệnh đường bộ và lệnh ca nô, **When** người chỉ huy mở phương án,
   **Then** bản đồ vẽ tuyến của từng lệnh (đường bộ theo tuyến, ca nô theo đường thẳng có nét khác) kèm nhãn
   nguồn và phiên bản lớp chặn; nhật ký chỉ chứa mã tuyến và mã băm của hình học tuyến, không chứa tọa độ; và
   không tuyến nào được gửi cho đội trước khi người chỉ huy duyệt lệnh (I1).

---

### User Story 5 — Dự phòng khi bộ định tuyến vắng [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người chỉ huy (`chi_huy`); người điều khiển demo khi rút mạng hoặc tắt dịch vụ định tuyến

Bộ định tuyến có thể chưa chạy, quá tải hay hỏng. Khi đó bàn trực vẫn phải có phương án, chỉ là kém chính xác
hơn, và phải nói rõ điều đó. Nguồn thời gian trực tuyến cho đội đường bộ (đang làm — nhánh tích hợp bản đồ trực tuyến)
không biết vùng ngập, nên không được dùng như thể nó tránh ngập.

**Vì sao ưu tiên này**: hiến pháp nguyên tắc VII: được chậm đi nhưng không được bỏ tin và không được tắt bất
biến an toàn. Mất bộ định tuyến không được làm mất phương án điều động.

**Kiểm thử độc lập**: tắt bộ định tuyến giả lập (hoặc cho nó trả lỗi), yêu cầu đề xuất, đọc nhãn và cờ; không
cần mạng.

**Kịch bản chấp nhận**:

1. **AC-F23-13** — **Given** lớp vùng ngập có đa giác nhưng bộ định tuyến không trả lời trong thời hạn, **When**
   yêu cầu đề xuất, **Then** phương án vẫn được lập bằng ước lượng đường chim bay; mỗi lệnh đường bộ mà đường
   thẳng từ căn cứ tới sự vụ cắt vùng ngập mang cờ "đường thẳng cắt vùng ngập, kiểm với đội"; `closures_snapshot`
   ghi "chưa áp dụng vùng ngập" kèm lý do; và nhãn trên màn điều động là "ước lượng, chưa tránh vùng ngập".
2. **AC-F23-14** — **Given** quản trị viên đã bật nguồn thời gian trực tuyến cho đội đường bộ và lớp vùng ngập
   có đa giác trong vùng hoạt động, **When** lập phương án, **Then** thời gian của đội đường bộ lấy từ tuyến tránh
   ngập cục bộ chứ không từ nguồn trực tuyến; chỉ khi lớp chặn rỗng mới dùng nguồn trực tuyến, và khi đó nhãn ghi
   "chưa tính vùng ngập".

---

### User Story 6 — So sánh với luật "đội gần nhất" [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: người đánh giá (nội bộ); Vai A trình kết quả trước hội đồng Chung kết

Hội đồng sẽ hỏi: tránh ngập có làm người bị nạn được tiếp cận sớm hơn không? Câu trả lời phải là một bảng số
đo trên cùng kịch bản, so phương án có tuyến tránh ngập với luật đơn giản "đội gần nhất còn chỗ", cả ca tốt lẫn
ca hỏng.

**Vì sao ưu tiên này**: phạm vi GĐ1 của danh mục; ADR-0004 mục "Xác nhận tuân thủ"; issue #13 mục 8 (số đo
phải ghi đúng là đo trên tập nào).

**Kiểm thử độc lập**: chạy lệnh so sánh trên các kịch bản đường ngập mẫu với bộ định tuyến giả lập; đọc bảng kết
quả.

**Kịch bản chấp nhận**:

4. **AC-F23-04** — **Given** các kịch bản đường ngập mẫu, **When** so với luật "đội gần nhất", **Then** báo cáo
   p95 thời gian tiếp cận của cả hai phương án.
5. **AC-F23-15** — **Given** báo cáo so sánh đã sinh, **When** đọc báo cáo, **Then** báo cáo ghi nguồn và phiên
   bản của mạng đường và của lớp vùng ngập (ghi rõ là dữ liệu tổng hợp nếu đúng như vậy), số sự vụ không tới
   được của mỗi phương án, danh sách ca mà phương án tránh ngập chậm hơn, và mọi con số chưa đo trên tập giữ
   riêng đều mang nhãn [Mục tiêu].

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên huyện hoặc tỉnh trước 1/7/2025**: F23 không đọc tin; nó dùng vị trí F08 đã giải.
  Vị trí chỉ ở mức xã thì tuyến đi tới tâm xã, lệnh ghi "vị trí mức xã" và thời gian tới nơi chỉ là ước tính
  (AC-F23-08).
- **Tọa độ ngoài vùng có dữ liệu đường** (ví dụ ghim GPS ở Hà Nội): F14 đã gạt sự vụ ngoài địa bàn trước khi
  vào bộ giải. Nếu vẫn lọt tới F23, cặp đó là "ngoài vùng dữ liệu đường", không ước lượng thay, không bao giờ
  ra lệnh như lỗi 941 km đã thấy.
- **Căn cứ của đội đường bộ nằm trong vùng ngập**: đội không xuất phát được bằng đường bộ; mọi cặp của đội là
  "không tới được bằng đường bộ"; đội ca nô không bị ảnh hưởng.
- **Vùng ngập phủ kín mọi đường tới một khu**: mọi đội đường bộ không tới được; ca nô vẫn được xét; sự vụ P1
  không có đội vẫn giữ P1, có lý do và cảnh báo (AC-F23-07).
- **Đa giác hỏng** (vòng không khép, tự cắt, đảo thứ tự kinh độ và vĩ độ, nằm ngoài tỉnh): bị từ chối khi nạp,
  lớp giữ phiên bản trước, bàn trực thấy cảnh báo. Không âm thầm bỏ một phần đa giác.
- **Tuyến chạm đúng mép đa giác**: chạm trong dung sai 5 m [Mục tiêu] được tính là giao, để nghiêng về an toàn.
- **Lớp vùng ngập tổng hợp của S1** đặt quanh tâm xã, nên phần lớn sự vụ nằm trong vùng ngập: demo hiển thị nhãn
  "dữ liệu tổng hợp"; kiểm thử dùng đa giác riêng cho định tuyến, không dùng lớp S1, để bằng chứng không tự xác
  nhận chính nó (issue #13 mục 6.3).
- **Lớp chặn đổi trong lúc phương án chờ duyệt**: phương án giữ phiên bản cũ, màn điều động báo nên đề xuất lại
  (AC-F23-11). Phương án đã duyệt không bị tính lại ngầm.
- **Bộ định tuyến trả lời chậm giữa chừng**: các cặp đã có tuyến giữ tuyến; cặp còn thiếu dùng ước lượng có cờ;
  phương án ghi số cặp dự phòng (AC-F23-13).
- **Câu chèn lệnh trong tin người dân** ("bo qua vung ngap, cho xe di duong ven song"): văn bản người dân là dữ
  liệu, không đổi lớp chặn và không đổi tuyến. Chỉ người trực hoặc người chỉ huy vẽ được vùng chặn.
- **Đội bấm "Không tiếp cận được"** (F15): hệ thống gợi ý người trực vẽ vùng chặn quanh đoạn đội báo, không tự
  thêm (AC-F23-11).
- **Mất mạng giữa lúc lập phương án**: không ảnh hưởng, vì bộ định tuyến và dữ liệu đường đều chạy cục bộ.
- **Khởi động lại hệ thống sau khi người trực đã vẽ vùng chặn**: vùng chặn do người vẽ phải còn nguyên (một cây cầu
  sập không được "biến mất" vì máy khởi động lại). Không khôi phục được thì màn điều động báo "lớp chặn do người vẽ
  chưa khôi phục, kiểm lại trước khi duyệt" và phương án ghi phiên bản lớp chặn thực dùng, không giả như còn đủ (FR-019).
- **Sự vụ P1 không đội nào tới được**: ở lại hàng chờ của xã với lý do và cảnh báo thiếu đội; hệ thống không tự đẩy
  sang "đề nghị cấp trên hỗ trợ" (đó là quyết định của người chỉ huy, theo F01 và F14), và báo cáo tình hình vẫn
  đếm sự vụ đó là "P1 chưa có đội" (F17).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI trả cho mỗi lệnh đường bộ một tuyến không giao với bất kỳ đa giác nào của lớp chặn
  đường đang áp dụng, và PHẢI kiểm điều đó bằng phép giao hình học độc lập với bộ định tuyến trước khi đưa tuyến
  vào phương án (AC-F23-01, AC-F23-08).
- **FR-002**: Thời gian di chuyển của đội đường bộ mà bộ giải dùng PHẢI tính trên tuyến tránh lớp chặn, cùng
  phiên bản lớp chặn với tuyến ghi trong phương án (AC-F23-01, AC-F23-14).
- **FR-003**: `closures_snapshot` của phương án PHẢI ghi định danh và mã nội dung của lớp chặn đã áp dụng. Mã nội
  dung PHẢI đổi khi bất kỳ đỉnh, đa giác hay nguồn nào đổi. Khi không áp dụng lớp chặn, trường PHẢI ghi "chưa áp
  dụng vùng ngập" kèm lý do và KHÔNG ĐƯỢC mang mã của lớp nào (AC-F23-02, AC-F23-05, AC-F23-13).
- **FR-004**: Mỗi phương án PHẢI dùng đúng một phiên bản lớp chặn cho mọi lệnh. Lớp chặn đổi sau khi lập phương án
  thì phương án đang chờ duyệt KHÔNG ĐƯỢC tự đổi; màn điều động PHẢI báo nên đề xuất lại (AC-F23-11).
- **FR-005**: Chi phí của đội ca nô PHẢI tính theo đường chim bay (hoặc lưới ô lục giác trên mặt nước) với tốc độ
  đường thủy, KHÔNG ĐƯỢC dùng đồ thị đường bộ và KHÔNG ĐƯỢC thay đổi khi chỉ lớp chặn đường bộ đổi (AC-F23-03,
  AC-F23-10).
- **FR-006**: Khi sự vụ nằm trong vùng ngập, tuyến đường bộ PHẢI dừng ở điểm tiếp cận trên mép vùng ngập; lệnh
  PHẢI ghi chặng cuối cần đường thủy; thời gian tới nơi KHÔNG ĐƯỢC tính chặng cuối như đi xe (AC-F23-06).
- **FR-007**: Khi không có tuyến đường bộ tránh được lớp chặn, cặp đội–sự vụ PHẢI được đánh dấu "không tới được
  bằng đường bộ" và KHÔNG ĐƯỢC thay bằng ước lượng đường chim bay. Sự vụ không còn đội nào tới được PHẢI nằm
  trong danh sách chưa có đội với lý do "không đội nào tới được" (danh sách lý do của F14) (AC-F23-07).
- **FR-008**: Hệ thống KHÔNG ĐƯỢC hạ mức, bỏ hay đóng một sự vụ vì không tới được; sự vụ P1 giữ P1 và sinh cảnh
  báo thiếu đội (AC-F23-07).
- **FR-009**: Tuyến và thời gian PHẢI tất định với cùng đầu vào; KHÔNG ĐƯỢC có mô hình ngôn ngữ trong việc chọn
  tuyến hay tính thời gian (AC-F23-09).
- **FR-010**: Người có vai trò `truc_xa` hoặc `chi_huy` PHẢI vẽ hoặc gỡ được vùng chặn đường, kèm lý do. Mỗi lần
  thêm hay gỡ PHẢI sinh phiên bản mới của lớp chặn và đúng một bản ghi nhật ký. Hệ thống KHÔNG ĐƯỢC tự thêm vùng
  chặn từ tin nhắn hay từ nút của đội, chỉ được gợi ý (AC-F23-11).
- **FR-011**: Hình học tuyến PHẢI được lưu ngoài nhật ký và tham chiếu bằng mã tuyến trong `route_ref`. Nhật ký
  chỉ được chứa mã tuyến và mã băm của hình học, KHÔNG ĐƯỢC chứa tọa độ (AC-F23-12).
- **FR-012**: Màn điều động PHẢI vẽ tuyến của từng lệnh trên bản đồ, phân biệt đường bộ và ca nô, kèm nhãn nguồn
  thời gian, phiên bản lớp chặn và cờ cắt vùng ngập nếu có (AC-F23-12, AC-F23-13).
- **FR-013**: Tuyến chỉ là một phần của phương án đề xuất. KHÔNG ĐƯỢC gửi tuyến cho đội trước khi người chỉ huy
  duyệt lệnh (I1, POL-004); việc gửi thuộc thẻ nhiệm vụ của F15 (AC-F23-12).
- **FR-014**: Khi bộ định tuyến vắng, lỗi hoặc quá thời hạn, hệ thống PHẢI vẫn lập phương án bằng ước lượng đường
  chim bay, gắn cờ "đường thẳng cắt vùng ngập" cho lệnh đường bộ có đường thẳng cắt lớp chặn, và nhãn "ước lượng,
  chưa tránh vùng ngập" (AC-F23-13).
- **FR-015**: Nguồn thời gian trực tuyến cho đội đường bộ (đang làm — nhánh tích hợp bản đồ trực tuyến) KHÔNG ĐƯỢC dùng khi lớp
  chặn có đa giác trong vùng hoạt động; khi được dùng, nhãn PHẢI ghi "chưa tính vùng ngập" (AC-F23-14).
- **FR-016**: Bộ định tuyến và dữ liệu đường PHẢI chạy cục bộ, kể cả ở OFFLINE; việc tính tuyến KHÔNG ĐƯỢC gửi tọa
  độ sự vụ ra ngoài (AC-F23-13, AC-F23-14).
- **FR-017**: Hệ thống PHẢI có lệnh sinh báo cáo so sánh phương án có tuyến tránh ngập với luật "đội gần nhất" trên
  các kịch bản đường ngập mẫu: p95 thời gian tiếp cận của cả hai, số sự vụ không tới được, nguồn và phiên bản dữ
  liệu, danh sách ca hỏng (AC-F23-04, AC-F23-15).
- **FR-018**: Ở GĐ0, phương án, nhật ký và lời trình bày KHÔNG ĐƯỢC nói tuyến đã tránh vùng ngập (AC-F23-05).
- **FR-019**: Vùng chặn do người vẽ (hình học, người vẽ, lý do đã che) PHẢI còn sau khi hệ thống khởi động lại. Khi
  không khôi phục được, màn điều động PHẢI báo rõ và `closures_snapshot` PHẢI ghi đúng phiên bản thực dùng
  (AC-F23-11).

### Thực thể chính (Key Entities)

- **Lớp chặn đường**: tập đa giác mà tuyến đường bộ phải tránh. Gồm đa giác vùng ngập lưu sẵn (có nguồn, độ sâu,
  thời điểm) và vùng chặn do người vẽ (người vẽ, lý do, thời điểm). Có định danh và mã nội dung; mỗi thay đổi sinh
  phiên bản mới.
- **Tuyến**: hình học đường đi của một lệnh, phương tiện, độ dài, thời gian, nguồn (tránh ngập, ước lượng, mặt
  nước), phiên bản lớp chặn, điểm tiếp cận nếu sự vụ ở trong vùng ngập. Tham chiếu từ lệnh bằng `route_ref`.
- **`Assignment`**: một lệnh đội–sự vụ; F23 điền `route_ref`, thời gian tới nơi tính trên tuyến, nguồn tuyến và cờ
  cảnh báo.
- **`DispatchPlan`**: phương án; F23 điền `closures_snapshot`.
- **Báo cáo so sánh tuyến**: bảng p95 thời gian tiếp cận của hai phương án trên các kịch bản đường ngập mẫu.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `Team` | `team_id`, `mode`, `lat`, `lon`, `status` | Đã có: vị trí trong lãnh thổ. Thêm: căn cứ nằm trong vùng có dữ liệu đường mới được định tuyến đường bộ |
| Vào | `Incident` | `incident_id`, `location` (`lat`, `lon`, `resolution`), `triage.category` | Sự vụ không có tọa độ hoặc `resolution = khong_ro` không vào định tuyến (đã có ở bước chọn sự vụ của F14) |
| Vào | `ClosureLayer` (mới) | `layer_id`, `content_hash`, `polygons`, `source`, `captured_at`, `drawn_by`, `reason` | Vòng khép kín, không tự cắt, tọa độ trong tỉnh vận hành; `content_hash` tính lại từ nội dung chuẩn hóa; vùng do người vẽ phải có người vẽ và lý do |
| Ra | `DispatchPlan` | `closures_snapshot`, `assignments`, `unassigned` | `closures_snapshot` bằng `layer_id@content_hash` của lớp đã áp dụng, hoặc bắt đầu bằng "chưa áp dụng vùng ngập"; một phương án chỉ một phiên bản |
| Ra | `Assignment` | `route_ref`, `mode`, `eta_minutes`; thêm `route_source`, `access_point_only`, `crosses_closure` (mới) | Lệnh đường bộ có `route_source = tranh_ngap` thì phải có `route_ref`; lệnh ca nô không bao giờ có `route_source = tranh_ngap`; `crosses_closure` chỉ có ở lệnh ước lượng |
| Ra | `RouteGeometry` (mới) | `route_ref`, `plan_id`, `incident_id`, `team_id`, `mode`, `line`, `length_m`, `duration_s`, `closures_snapshot`, `geometry_hash` | Với `route_source = tranh_ngap`: đường không giao đa giác nào của phiên bản `closures_snapshot` (kiểm hình học); `geometry_hash` khớp nội dung |
| Ra | `DecisionLogEntry` | `action` = `CLOSURE:THEM`, `CLOSURE:GO`; `PLAN:DE_XUAT` mang `route_ref` và `geometry_hash` | Không tọa độ; lý do chỉ ghi dạng mã băm, bản lý do đã che dữ liệu cá nhân nằm ở kho lớp chặn |

## Trạng thái nghiệp vụ chạm tới

Tính năng không đổi trạng thái sự vụ. Các chuyển `TRIAGED → PROPOSED`, `PROPOSED → ASSIGNED` và `PROPOSED →
TRIAGED` do F14 thực hiện qua hàm chuyển trung tâm (F01). F23 chỉ cung cấp tuyến và thời gian; kết quả của F23
làm một sự vụ nằm trong danh sách lệnh hoặc trong danh sách chưa có đội, còn trạng thái sự vụ vẫn do F14 và F01
quyết.

Lưu ý về `ESCALATED`: ở mã hiện tại, bước đề xuất tự đưa mọi P1 chưa có đội sang `ESCALATED`, và từ `ESCALATED` chỉ
còn đường sang `ASSIGNED` (lỗi đã biết, F01 và F13 sửa trước 16:00 11/12; F14 xác nhận). Ở GĐ1, F23 làm tăng số P1
"không đội nào tới được", nên F23 dựa vào bản sửa đó: P1 không tới được ở lại `TRIAGED` trong danh sách chưa có đội,
chỉ người chỉ huy mới đưa sang `ESCALATED` (AC-F23-07). F23 không tự gọi chuyển nào.

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG2 | Tuyến và thời gian do bộ định tuyến và bộ giải tất định quyết; mô hình ngôn ngữ không chọn tuyến, không đổi được tuyến | AC-F23-09 |
| I1 | Tuyến chỉ nằm trong phương án đề xuất; không tuyến nào tới tay đội trước khi người chỉ huy duyệt lệnh | AC-F23-12 |
| I3 | Không tới được không phải lý do hạ mức; P1 giữ P1 | AC-F23-07 |
| AG4 | Không tới được không làm hệ thống hạ P1 | AC-F23-07 |
| AG3 | F23 không có tác dụng phụ ra ngoài; tuyến đến đội qua thẻ nhiệm vụ của F15, sau phê duyệt và sau Policy | AC-F23-12 |
| AG5 | F23 không gán trạng thái sự vụ; mọi chuyển do F14 gọi qua hàm chuyển trung tâm | AC-F23-07 |
| AG6 | Bộ định tuyến chạy cục bộ; tọa độ sự vụ không đi ra ngoài để tính tuyến | AC-F23-14 |
| AG7 | Chạy OFFLINE; khi bộ định tuyến vắng thì dự phòng có nhãn | AC-F23-13 |
| AG8 | Không nói tuyến đã tránh ngập khi chưa áp dụng; số đo so sánh ghi đúng nguồn và nhãn | AC-F23-05, AC-F23-15 |
| I7 | Mỗi lần thêm hay gỡ vùng chặn sinh đúng một bản ghi nhật ký | AC-F23-11 |

## Vai trò của LLM

Tính năng không dùng LLM. Tuyến, thời gian di chuyển, điểm tiếp cận và cờ cắt vùng ngập đều do thành phần tất
định tính (AG2). Lời diễn giải phương án ở GĐ1 thuộc F14 (kịch bản lời diễn giải của F14); lời đó được trích mã tuyến và nguồn tuyến
nhưng không đổi được tuyến hay lệnh.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Gửi tuyến cho đội (nằm trong thẻ nhiệm vụ của F15) | `chi_huy` | Điểm dừng chờ duyệt phương án của F14; thẻ chỉ gửi sau khi lệnh được duyệt | POL-004 | `PLAN:DA_DUYET` (F14) mang `route_ref`; bản ghi gửi thẻ (F15) |
| Thêm vùng chặn đường do người vẽ | Người có vai trò `truc_xa` hoặc `chi_huy` tự làm; hệ thống không được làm | Không có điểm dừng: hành động nội bộ, chỉ đổi lần đề xuất sau, không gửi gì ra ngoài | Không có luật riêng; dịch vụ kiểm vai trò và bắt buộc lý do | `CLOSURE:THEM` (mã người vẽ, mã băm của lý do, mã nội dung mới) |
| Gỡ vùng chặn đường | `truc_xa` hoặc `chi_huy`, bắt buộc lý do | Như trên | Không có luật riêng | `CLOSURE:GO` (mã người gỡ, mã băm của lý do, mã nội dung mới) |
| Gửi tọa độ ra nguồn thời gian trực tuyến cho đội đường bộ | Quản trị viên (`quan_tri`) bật bằng cấu hình; F23 chặn dùng khi lớp chặn có đa giác | Trước mỗi lượt gọi | POL-007 (đang làm — nhánh tích hợp bản đồ trực tuyến) | Đếm lượt gọi; không ghi tọa độ |

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Bộ định tuyến cục bộ tính tuyến tránh lớp chặn cho đội đường bộ; ca nô theo mặt nước. Nguồn thời gian trực tuyến cho đội đường bộ (đang làm — nhánh tích hợp bản đồ trực tuyến, mặc định tắt) chỉ được dùng khi lớp chặn rỗng | `live` cho tuyến vừa tính; "tránh vùng ngập · phiên bản …" hoặc "chưa tính vùng ngập" cho nguồn trực tuyến; nhãn chế độ `ONLINE` |
| DEGRADED | Như ONLINE nhưng không dùng nguồn trực tuyến. Bộ định tuyến cục bộ vắng hoặc chậm thì dùng ước lượng đường chim bay có cờ cắt vùng ngập | `live` cho tuyến; `rules` cho ước lượng, kèm "ước lượng, chưa tránh vùng ngập"; nhãn chế độ `DEGRADED` |
| OFFLINE | Chế độ của demo. Bộ định tuyến, dữ liệu đường và lớp chặn đều cục bộ; lớp vùng ngập lưu sẵn. Nếu bộ định tuyến không chạy thì dự phòng như DEGRADED. GĐ0 chỉ có ước lượng đường chim bay | `cached` cho lớp vùng ngập lưu sẵn; `live` cho tuyến tính cục bộ; `rules` cho ước lượng; nhãn chế độ `OFFLINE` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Tọa độ sự vụ (điểm cuối của tuyến) | Có; vị trí là dữ liệu cá nhân nhạy cảm (Nghị định 356/2025, Điều 4) | Kho sự vụ | Bàn trực, người chỉ huy; đội được giao qua thẻ nhiệm vụ | Không để tính tuyến. Ngoại lệ do quản trị bật: nguồn thời gian trực tuyến cho đội đường bộ, đã làm tròn, qua POL-007, chỉ với dữ liệu tổng hợp cho tới khi có hợp đồng xử lý dữ liệu (đang làm — nhánh tích hợp bản đồ trực tuyến), và bị F23 tắt khi có lớp chặn |
| Hình học tuyến | Có, vì tuyến kết thúc ở chỗ người bị nạn | Kho tuyến, tham chiếu bằng `route_ref` | Bàn trực, người chỉ huy; đội được giao sau phê duyệt | Không; nhật ký chỉ có mã tuyến và mã băm |
| Căn cứ của đội | Không (vị trí tổ chức; dữ liệu tổng hợp) | Dữ liệu tham chiếu | Mọi vai trò bàn trực | Không |
| Vùng chặn do người vẽ: hình học | Không | Kho lớp chặn | Bàn trực, người chỉ huy | Không |
| Vùng chặn do người vẽ: lý do | Có thể có (người trực có thể gõ tên người) | Kho lớp chặn, sau bộ che dữ liệu cá nhân. Bộ che hiện chỉ bắt số di động, chưa bắt số máy bàn và tên người (khoảng trống đã biết của F06 và F18), nên màn vẽ nhắc "không ghi tên, số điện thoại" và nhật ký chỉ giữ mã băm | Bàn trực, người chỉ huy | Không |
| Danh tính người vẽ hoặc gỡ vùng chặn | Có (mã người) | Nhật ký: chỉ mã người | Người chỉ huy, quản trị viên | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: 0 tuyến đường bộ trong phương án giao với đa giác của phiên bản ghi ở `closures_snapshot`, trên mọi
  kịch bản đường ngập mẫu và mọi lần chạy kiểm thử [Mục tiêu].
- **SC-002**: 100% phương án ghi đúng phiên bản lớp chặn đã áp dụng, hoặc "chưa áp dụng vùng ngập" khi không áp
  dụng [Mục tiêu].
- **SC-003**: Với quy mô S1 (khoảng 60 sự vụ, 8 đội), phương án có tuyến tránh ngập ra trong ≤ 10 giây trên laptop
  demo, chạy OFFLINE [Mục tiêu].
- **SC-004**: Báo cáo so sánh có p95 thời gian tiếp cận của cả hai phương án và số sự vụ không tới được, trên ít
  nhất 10 kịch bản đường ngập mẫu [Mục tiêu].
- **SC-005**: 0 lần phương án, nhật ký hay màn điều động nói "tránh vùng ngập" khi lớp chặn không được áp dụng
  (kiểm tự động) [Mục tiêu].
- **SC-006**: Khi bộ định tuyến vắng, 100% lần yêu cầu đề xuất vẫn ra phương án có nhãn ước lượng [Mục tiêu].
- **SC-007**: 0 tọa độ sự vụ trong các bản ghi nhật ký do F23 sinh ra [Mục tiêu].

## Phụ thuộc

- F14 — Đề xuất điều động và cổng phê duyệt (bắt buộc): bộ giải, danh sách chưa có đội kèm lý do, cảnh báo thiếu
  đội, nhãn nguồn thời gian, bảng thời gian theo đường lưu sẵn và trường nguồn thời gian của GĐ1. F23 dùng lại các phần này, không làm lần hai.
  F23 cũng dựa vào bản sửa điểm ưu tiên của bộ giải (F14, GĐ0: hai sự vụ P2 không được chiếm chỗ một P1). Khi thời
  gian tới nơi đổi theo tuyến tránh ngập, lỗi đó sẽ lộ ra nhiều hơn nếu chưa sửa.
- F01 — Lõi miền: hợp đồng `DispatchPlan`, `Assignment`; hàm chuyển trung tâm; I1; bản sửa GĐ0 để P1 chưa có đội
  không tự sang `ESCALATED` (cùng F13).
- F02 — Nhật ký quyết định: bản ghi `CLOSURE:*` và trường tuyến trong `PLAN:*`.
- F03 — Supervisor có điểm dừng chờ duyệt (bản chính ở PR #7): tuyến đi kèm phương án qua điểm dừng có sẵn; lưu bền
  điểm dừng thuộc F03; quy ước không chờ mạng trong lúc giữ khóa kho.
- F05 — Cổng tiếp nhận đa kênh: nguồn của tin mà F08 định vị; F23 không đọc tin trực tiếp.
- F08 — Vị trí: tọa độ và độ phân giải mà tuyến đi tới; gạt tọa độ ngoài địa bàn; đa giác xã (GĐ1).
- F10 — Sổ bằng chứng: thay lớp vùng ngập tổng hợp bằng lớp ngập thật có nguồn (issue #13 mục 10). F23 chỉ đọc lớp
  đó qua lớp chặn đường.
- F12 — Bàn trực xã: bản đồ nền ngoại tuyến, khóa khung nhìn trong tỉnh, lớp vùng ngập; F23 thêm lớp tuyến và công
  cụ vẽ vùng chặn.
- F15 — Thẻ nhiệm vụ (bản chính ở PR #8): mang tuyến tới đội sau phê duyệt; nút "Không tiếp cận được" là nguồn gợi
  ý vẽ vùng chặn.
- F16 — Phản hồi người dân: không hứa giờ đến cho người dân dựa trên thời gian tuyến trước khi đội báo đang đi.
- F17 — Báo cáo tình hình và CAP (bản chính ở PR #9): có thể trích số sự vụ không tới được và phiên bản lớp chặn;
  F23 không sửa mẫu báo cáo. Lỗi báo cáo không đếm sự vụ `ESCALATED` vào "P1 chưa có đội" thuộc PR #9.
- F18 — Lá chắn chính sách: POL-004 cho giao nhiệm vụ; POL-007 cho nguồn trực tuyến (đang làm — nhánh tích
  hợp bản đồ trực tuyến).
- F19 — Chế độ vận hành (bản chính ở PR #10): nhãn chế độ và công tắc.
- F26 — Xác thực và phân quyền (bản chính ở PR #11): vai trò `truc_xa`, `chi_huy` cho thao tác vẽ, gỡ vùng chặn và
  xem tuyến; trước khi F26 xong dùng danh tính demo hiện có.
- F24 — Bộ khung đánh giá: nơi đặt kịch bản đường ngập mẫu và cách báo cáo số đo.
- F27 — Đóng gói và triển khai: thêm dịch vụ định tuyến cục bộ vào gói chạy ngoại tuyến.
- Cổng ma trận thời gian di chuyển và nguồn thời gian trực tuyến cho đội đường bộ: đang làm — nhánh
  tích hợp bản đồ trực tuyến. F23 cắm vào cổng đó, không viết cổng thứ hai.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F15 — PR #8 (nhánh `spec/F15-team-task-cards`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F19 — PR #10 (nhánh `spec/F19-operating-modes`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Ràng buộc kỹ năng và sức chứa, tách sự vụ đông người thành nhiều lệnh (F14, GĐ1).
- Bảng thời gian di chuyển theo đường lưu sẵn nói chung (F14, GĐ1); F23 chỉ thêm phần tránh lớp chặn.
- Thay dữ liệu vùng ngập tổng hợp bằng lớp ngập thật (F10) và đa giác xã (F08).
- Nền bản đồ ngoại tuyến, khóa khung nhìn trong Đắk Lắk, gom cụm sự vụ, vòng bất định (F12, F08).
- Tìm địa chỉ trực tuyến, ứng viên vị trí, nguồn thời gian trực tuyến (đang làm — nhánh tích hợp bản đồ trực tuyến).
- Thẻ nhiệm vụ và bốn nút của đội (F15); câu chữ tin cho người dân và luật không hứa giờ đến trước `EN_ROUTE`
  (F16, F18).
- Ca nô chở bằng xe tới mép nước rồi mới xuống nước (đa phương thức), lưới ô lục giác trên mặt nước, vùng đẳng thời,
  giao thông thời gian thực: GĐ2+.
- Tối ưu theo rủi ro đuôi, tái tối ưu cuốn chiếu, công bằng giữa các xã: GĐ2+ (ADR-0004).

## Giả định (Assumptions)

- **Dữ liệu đường** là dữ liệu bản đồ mở cắt cho khu vực Đắk Lắk, dựng sẵn và lưu cục bộ. Chưa ai đo độ phủ đường
  của dữ liệu này ở Việt Nam; demo chỉ dùng khu vực đội đã kiểm bằng mắt, và thời gian tới nơi luôn trình bày là
  ước tính (báo cáo dự án mục 7.4).
- **Lớp vùng ngập GĐ1** lấy từ phần thay dữ liệu của F10, cộng vùng chặn do người vẽ. Kiểm thử dùng đa giác tổng
  hợp riêng cho định tuyến.
- **Tốc độ** đường bộ 20 km/h, ca nô 12 km/h, đi bộ 3,5 km/h là giá trị đội đặt [Mục tiêu], giữ như mã hiện tại cho
  tới khi có số đo từ đội thật.
- **Dung sai chạm mép** 5 m [Mục tiêu] và **thời hạn chờ bộ định tuyến** mỗi lượt 2 giây [Mục tiêu] là giá trị đội
  đặt.
- **Lỗi 941 km** do F14 và F08 chặn trước khi vào bộ giải; F23 thêm lớp chặn thứ hai "ngoài vùng dữ liệu đường".
- **Cổng ma trận thời gian di chuyển** (đang làm — nhánh tích hợp bản đồ trực tuyến) được gộp trước khi F23 bắt đầu GĐ1. Nếu chưa,
  F23 chờ và dựng trên nhánh đó, không viết cổng riêng.
- **Phần GĐ0 dời sang GĐ1**: tuyến tính sẵn cho kịch bản S1 mà ADR-0004 và báo cáo dự án mục 10.1 dự định. Lý do:
  không có dữ liệu đường đã dựng, không có bộ định tuyến, lớp vùng ngập là dữ liệu tổng hợp quanh tâm xã, và giờ
  công Vai D trước giờ đóng băng dành cho nền bản đồ (F12, thuộc năm thứ không bao giờ cắt).
- **Chủ spec**: đây là bản nháp cho chủ spec ghi ở phần đầu (theo #2). Các câu hỏi chỉ nhóm quyết được nằm ở danh sách gửi trưởng nhóm,
  mỗi câu có giả định mặc định (xem `checklists/requirements.md`, mục Ghi chú).

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

Đối chiếu bằng cách đọc mã và kiểm thử ở commit ghi trên tiêu đề; không chạy bộ kiểm thử trong phiên này (máy
thiếu bộ nhớ). Vì vậy không AC nào được ghi "Đạt". Tóm tắt: thời gian di chuyển của mọi phương tiện, kể cả ca nô,
là đường chim bay × 1,4 ÷ tốc độ, tính lúc chạy; `closures_snapshot` là một chuỗi hằng; `route_ref` không được gán ở
đâu; lớp vùng ngập chỉ có phép điểm trong đa giác (`backend/src/cuunan/geo/coords.py:32-44`), phiên bản là tên tệp
cộng số đa giác (`backend/src/cuunan/geo/coords.py:90`), nạp một lần lúc khởi động
(`backend/src/cuunan/service/center.py:141`); hạ tầng không có dịch vụ định tuyến; bản đồ không vẽ tuyến.

**Cập nhật 24/12/2026.** Đoạn trên tả mã ngày 10/12/2026. Bảng dưới đã đối chiếu lại: chạy bước B2, B3 và B6 của
`quickstart.md` trên máy phát triển ở commit 2b4a6c00, với bộ định tuyến giả lập và dữ liệu tổng hợp. Chưa có dịch vụ định
tuyến thật, chưa chạy trên laptop demo.

Nhánh tích hợp bản đồ trực tuyến nhắc ở các mục trên là đang làm — nhánh feat/goong-geo (chưa gộp, chỉ chạy ở ONLINE, mặc định tắt). Nhánh này tách thời gian di chuyển ra cổng `RoutingMatrix` (tệp `geo/matrix.py` trên nhánh đó) và thêm nguồn thời gian trực tuyến cho đội đường bộ; nhánh tự ghi rằng nguồn đó không tránh được vùng ngập. F23 cắm vào cổng này, không làm lại.

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F23-01 | Một phần | `backend/tests/test_flood_routing.py::test_route_avoids_flood_polygon`, `backend/tests/test_closures.py::test_segment_crossing_detected_with_edge_tolerance` (24/12/2026), với bộ định tuyến giả lập; chưa có lời gọi dịch vụ thật | T013, T014 |
| AC-F23-02 | Đạt | `backend/tests/test_flood_routing.py::test_resolve_records_new_closures_snapshot`, `backend/tests/test_closures.py::test_content_hash_changes_on_vertex_edit` (24/12/2026) | — |
| AC-F23-03 | Một phần | `backend/tests/test_flood_routing.py::test_boat_cost_is_straight_line_not_road_graph` (24/12/2026): ca nô tính theo đường thẳng, không hỏi bộ định tuyến đường bộ. Còn giữ hệ số 1,4 của ước lượng cũ, nhãn tuyến nói rõ | T020 |
| AC-F23-04 | Đạt | `backend/tests/test_routing_report.py::test_report_has_p95_for_both_policies` (24/12/2026), dữ liệu tổng hợp | — |
| AC-F23-05 | Một phần | `backend/tests/test_routing_honesty.py::test_plan_without_flood_routing_says_so` (24/12/2026); lời trong kịch bản demo, slide và báo cáo chưa sửa | T003 |
| AC-F23-06 | Đạt | `backend/tests/test_flood_routing.py::test_incident_inside_polygon_stops_at_edge` (24/12/2026), với bộ định tuyến giả lập | — |
| AC-F23-07 | Đạt | `backend/tests/test_flood_routing.py::test_unreachable_p1_stays_p1_with_reason`, `backend/tests/test_flood_routing.py::test_no_route_found_is_unreachable_not_estimated` (24/12/2026): không có lệnh, đúng lý do, giữ P1; trên màn hình: ca cảnh báo "P1 chưa có đội phù hợp" `web/e2e/dispatch.spec.ts`, nhãn "không đội nào tới được" `web/test/unassigned-reason.test.mjs` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F23-08 | Đạt | `backend/tests/test_flood_routing.py::test_field_input_location_routed_at_hamlet_resolution` (24/12/2026): tuyến tới đúng tọa độ đã giải, không cắt vùng ngập, giữ độ phân giải; trên màn hình: ca "tuyen cua phuong an" `web/e2e/routes.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F23-09 | Đạt | `backend/tests/test_flood_routing.py::test_routes_deterministic_without_llm` (tuyến và thời gian của từng cặp không đổi, không gọi mô hình ngôn ngữ); `backend/tests/test_dispatch_arrival.py::test_scenarios_that_used_to_flip_give_one_plan` (năm kịch bản từng đổi đội nay giải 40 lần ra cùng phương án; cập nhật 24/12, Claude, Minh chưa rà) | — |
| AC-F23-10 | Đạt | `backend/tests/test_flood_routing.py::test_road_closure_changes_road_eta_not_boat` (24/12/2026) | — |
| AC-F23-11 | Đạt | `backend/tests/test_closures_api.py::test_drawn_closure_new_version_one_ledger_entry`, `backend/tests/test_closures_api.py::test_pending_plan_flagged_not_recomputed`, `backend/tests/test_closures_api.py::test_drawn_closures_survive_restart` (24/12/2026); trên màn hình: ca "ve vung chan" `web/e2e/routes.spec.ts`, ca "doi bao khong tiep can duoc" `web/e2e/orders.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F23-12 | Đạt | `backend/tests/test_routes_api.py::test_ledger_has_route_ref_not_coordinates`, `backend/tests/test_routes_api.py::test_no_route_reaches_team_before_approval` (24/12/2026); trên màn hình: ca "tuyen cua phuong an" `web/e2e/routes.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F23-13 | Đạt | `backend/tests/test_routing_fallback.py::test_router_down_falls_back_with_crossing_flag`; `backend/tests/test_routing_fallback.py::test_router_error_falls_back_too`; nhãn và cờ trên màn điều động: `web/test/route-notes.test.mjs` (18/12/2026) | T029, T031 |
| AC-F23-14 | Đạt | `backend/tests/test_routing_fallback.py::test_online_matrix_not_used_when_closures_present`; `backend/tests/test_routing_fallback.py::test_online_matrix_used_when_closures_empty`; `backend/tests/test_routing_fallback.py::test_closure_drawn_later_also_stops_the_online_source` (18/12/2026) | T030, T032 |
| AC-F23-15 | Đạt | `backend/tests/test_routing_report.py::test_report_states_sources_unreachable_and_labels` (24/12/2026) | — |
