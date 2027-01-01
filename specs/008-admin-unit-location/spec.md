# F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

<!--
  Spec của F08 theo mẫu dự án (.specify/templates/overrides/spec-template.md).
  Quy ước: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py --strict specs/008-admin-unit-location
  Spec không chứa tên công nghệ; công nghệ và đường dẫn mã nằm ở plan.md (trừ mục "Hiện trạng").
-->

**Mã tính năng**: F08
**Mô-đun**: M2 (Lõi Trí tuệ đa tác tử)
**Giai đoạn**: GĐ0 + GĐ1
**Cỡ**: M
**Vai phụ trách**: Vai D (GIS: bước định vị, Plus Code, vòng bất định trên bản đồ); phối hợp Vai E (kiểm thử, danh sách tên cũ giữ riêng), Vai C (bước gộp dùng độ chính xác tọa độ, lệnh đo), Vai B (dữ liệu sự vụ gửi bàn trực, ghim của cán bộ trực), Vai A (khai báo, rà nhãn, chốt câu hỏi mở)
**Nhánh spec**: `docs/speckit-specs`
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Thư mục**: `specs/008-admin-unit-location/`
**Ngày tạo**: 2026-12-10
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 1, 2 và 3 (F08); idea thống nhất ở issue #13 mục 6.1, 6.2, 6.3, 8, 9, 10; hiến pháp `.specify/memory/constitution.md` (nguyên tắc II, III, IV, VII, VIII, XII); `docs/kien-truc/README.md` mục 2, 6; ADR-0004, ADR-0006, ADR-0007; spec F01 (`specs/001-domain-state-machine/`) phần vùng hoạt động; `data/README.md`

## Tóm tắt

Người dân trong lũ vẫn viết "thôn 3 xã Xuân Phước, huyện Đồng Xuân, Phú Yên" dù từ ngày 1/7/2025 Phú Yên đã nhập
vào Đắk Lắk và cấp huyện không còn. Tin thường không dấu, viết tắt, chỉ ghi tên xã trơn, hoặc kèm ghim GPS, đường
link bản đồ, Plus Code. F08 biến đoạn địa chỉ đó thành một `Location` có mã xã mới, giữ nguyên tên cũ người dân dùng,
luôn kèm độ phân giải và độ tin cậy trung thực. Không giải được thì hỏi lại người dân, không đoán.

Ở GĐ0 (Vòng Loại 12/12/2026), phần đổi tên cũ sang mới cho toàn tỉnh demo đã chạy. Việc còn lại trước giờ đóng
băng mã là các lỗi đã thấy khi đối chiếu mã: tọa độ GPS và đường link không sinh Plus Code; Plus Code ngắn khôi
phục sai vẫn được tin; tọa độ ngoài địa bàn (ví dụ ở Hà Nội) vẫn được nhận rồi được giao đội cách 941,8 km [Đã đo:
phiên đối chiếu độc lập ngày 10/12/2026]; tên tỉnh cũ đứng một mình bị hiểu thành một phường mới trùng tên; tin chỉ
ghi tên huyện cũ ra "không rõ" nhưng vẫn mang mã một xã trùng tên; vòng
bất định trên bản đồ vẽ 1 km hoặc không vẽ cho tin ở cấp thôn, số nhà, trong khi tọa độ thật ra là tâm xã. Ở GĐ1
(Chung kết 08/01/2027), độ chính xác ánh xạ được đo trên danh sách tên cũ giữ riêng (mục tiêu ≥ 95% [Mục tiêu]),
tọa độ được gán xã theo ranh giới xã, và vị trí gửi từ thiết bị mang theo độ chính xác của chính nó.

Số đo hiện có chỉ là số trên tập phát triển: đúng mã xã mới 64/67 tin có nhãn của kịch bản S1 (95,5%), 106/106 xã
cũ của Phú Yên ánh xạ đúng [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026; S1 đã dùng để chỉnh quy tắc và nhãn
do AI đề xuất, chưa có người rà, nên không công bố như kết quả].

## Clarifications

### Phiên 2026-12-10

- H: "Tọa độ ngoài địa bàn thì hỏi lại" của F08 so với vùng nào, và F08 có định nghĩa vùng riêng không? → Đ: Không có định nghĩa riêng. F08 dùng đúng vùng hoạt động của F01: các tỉnh hoạt động của bản triển khai (GĐ0 là tỉnh Đắk Lắk sau sắp xếp) cộng biên đệm 10 km [Mục tiêu]; chưa cấu hình vùng thì chỉ so khung lãnh thổ Việt Nam. (Cập nhật 10/12: theo D7 (specs/README.md mục 8.1), vùng là `OperatingArea` trong `geo/area.py` (có từ PR #46, dựng từ `operating_provinces`), không biên đệm.) Bước định vị gạt tọa độ ngoài vùng, giải tiếp bằng tên xã nếu tin có, không có thì để "không rõ" và sự vụ chờ hỏi lại. Tọa độ bị gạt không được chép vào nhật ký. GĐ1 thay khung bao bằng ranh giới tỉnh (AC-F08-24). Căn cứ: phần làm rõ của F01 (`specs/001-domain-state-machine/spec.md`, mục Clarifications); hiến pháp nguyên tắc II; issue #13 mục 9, việc GĐ0 số 3.
- H: AC-F08-03 đòi "có Plus Code": mã dài bao nhiêu, và áp cho nguồn tọa độ nào? → Đ: Mã đầy đủ 10 ký tự (ô khoảng 14 m × 14 m), sinh từ chính tọa độ cho mọi nguồn tọa độ: cặp số trong tin, đường link bản đồ, Plus Code người dân gõ và ghim của cán bộ trực. Người dân gõ mã ngắn ("8X2V+QH Hòa Thịnh") thì mã ngắn vẫn nằm trong văn bản gốc, còn trường Plus Code lưu mã đầy đủ sau khôi phục, để đội tra được mà không cần biết xã. Mã ngắn khôi phục ra điểm cách điểm tham chiếu quá 15 km [Mục tiêu] thì bị bỏ. Căn cứ: `docs/FEATURES.md` mục 2 (GĐ0: "Plus Code"); issue #13 mục 10 ("Plus Code cho tọa độ GPS").
- H: AC-F08-04 nói "địa chỉ chỉ có tên tỉnh". Có tính tên tỉnh cũ viết trơn không có chữ "tỉnh", và trường hợp tên tỉnh trùng tên một phường mới không? → Đ: Có. Tên tỉnh cũ hoặc mới đứng một mình, có hay không có chữ "tỉnh", có dấu hay không dấu, đều là "chỉ có tên tỉnh": vị trí "không rõ", sự vụ vào `NEED_INFO` và người dân được hỏi lại. Một xã, phường mới trùng tên tỉnh (ví dụ phường Phú Yên) chỉ được nhận khi trong tin có chữ chỉ loại đơn vị ("phường Phú Yên", "p. Phu Yen"). Hỏi lại thừa một lần rẻ hơn đặt sự vụ sai chỗ. Căn cứ: hiến pháp nguyên tắc II ("hỏi lại chứ không tự đoán"); thử trong phiên soạn spec: tin "nha toi o Phu Yen nuoc ngap toi co" hiện được giải thành phường Phú Yên ở cấp xã, độ tin cậy 0,6 [Đã đo: thử bước định vị trong phiên soạn spec ngày 10/12/2026].

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

AC-F08-01 … AC-F08-04 là nguyên văn tiêu chí 1–4 của F08 ở `docs/FEATURES.md` mục 3; ở AC-F08-03 tên dịch vụ bản
đồ được thay bằng lời nghiệp vụ. AC-F08-05 trở đi là kịch bản bổ sung từ phạm vi GĐ0 và GĐ1 của danh mục, từ issue
#13 mục 6.2, 6.3, 9 và từ các lỗi đã thấy khi đối chiếu mã. Mọi tin, tọa độ hộ và số điện thoại là dữ liệu tổng hợp.

### User Story 1 — Đổi địa chỉ dùng tên cũ sang xã mới và giữ tên cũ [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân và người thân báo hộ (viết địa chỉ theo tên cũ); cán bộ trực bàn xã (`truc_xa`)
đọc tên xã mới cạnh tên cũ người dân dùng

Người thân ở xa nhắn "thon 3 xa Xuan Phuoc h.Dong Xuan Phu Yen". Cán bộ trực thấy "Xã Xuân Phước, tỉnh Đắk Lắk",
dòng "tên cũ người dân dùng: Xã Xuân Phước, Huyện Đồng Xuân, Tỉnh Phú Yên", và biết vị trí chỉ ở mức thôn, chưa phải
tọa độ nhà.

**Vì sao ưu tiên này**: sau sắp xếp đơn vị hành chính, hầu hết tin thật vẫn dùng tên cũ. Không đổi được thì sự vụ
không có xã, không gộp được (F09), không xếp được vào bàn trực đúng xã.

**Kiểm thử độc lập**: gọi bước định vị với chuỗi địa chỉ, đọc `Location`; không cần lõi điều phối hay giao diện.

**Kịch bản chấp nhận**:

1. **AC-F08-01** (tiêu chí 1 của danh mục) — **Given** địa chỉ "thôn 3 xã X huyện Đồng Xuân Phú Yên", **When** chuẩn hóa, **Then** trả
   `commune_code` của xã mới thuộc tỉnh Đắk Lắk và giữ `old_admin_text`.
2. **AC-F08-05** — **Given** tin không dấu, viết tắt tên huyện cũ "thon 3 xa Xuan Phuoc h.Dong Xuan Phu Yen",
   **When** chuẩn hóa, **Then** `commune_code` là 22111 (Xã Xuân Phước, tỉnh Đắk Lắk), `old_admin_text` là "Xã Xuân
   Phước, Huyện Đồng Xuân, Tỉnh Phú Yên", độ phân giải là cấp thôn và độ tin cậy ≤ 0,5 vì tọa độ chỉ là tâm xã.
3. **AC-F08-06** — **Given** tin "Nhà em ở Hòa Thịnh, Tây Hòa nước lên tới nóc rồi" (tên huyện cũ Tây Hòa trùng tên
   một xã mới), **When** chuẩn hóa, **Then** xã là Xã Hòa Thịnh, không phải Xã Tây Hòa; và tin chỉ ghi "nhà ở huyện
   Tây Hòa" thì không được giải thành xã nào.
4. **AC-F08-07** — **Given** tin dùng tên xã cũ đã sáp nhập và đổi tên "xa An Ninh Dong, Tuy An", hoặc tên thị trấn
   cũ viết trơn "La Hai nuoc song Ky Lo len", **When** chuẩn hóa, **Then** lần lượt ra Xã Tuy An Đông và mã xã 22081
   (xã Đồng Xuân), đều thuộc tỉnh Đắk Lắk.

---

### User Story 2 — Tọa độ, đường link bản đồ và Plus Code [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân (gửi ghim GPS, đường link bản đồ hoặc Plus Code); cán bộ trực bàn xã (`truc_xa`)
và đội trưởng (`doi_truong`) đọc Plus Code để tra vị trí

Người dân dán đường link bản đồ có tọa độ, hoặc gõ "nha o 13.0712, 109.2156". Hệ thống nhận tọa độ, sinh Plus Code
đầy đủ cho đội tra. Tọa độ nằm ngoài địa bàn (ví dụ ghim ở Hà Nội) thì bị gạt và người dân được hỏi lại, để không
đội nào bị giao tới một điểm cách hàng trăm km.

**Vì sao ưu tiên này**: tọa độ là vị trí tốt nhất hệ thống có thể nhận, nhưng cũng là nơi lỗi gây hậu quả lớn nhất:
tọa độ sai đưa đội đi sai chỗ. Plus Code là mục GĐ0 của danh mục; tọa độ ngoài địa bàn là việc GĐ0 số 3 của issue
#13 mục 9.

**Kiểm thử độc lập**: gọi bước định vị với tin có tọa độ, đường link hoặc Plus Code; với tọa độ ngoài địa bàn, đưa
tin qua lõi điều phối và đọc trạng thái, hộp thư đi, nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F08-03** (tiêu chí 3 của danh mục) — **Given** đường link bản đồ trực tuyến có tọa độ, **When** phân tích, **Then** `resolution = toa_do`
   và có Plus Code.
2. **AC-F08-08** — **Given** tin "nha o 13.0712, 109.2156 co 4 nguoi", **When** định vị, **Then** độ phân giải là tọa
   độ, Plus Code là mã đầy đủ 10 ký tự mà điểm giải ngược cách điểm vào dưới 15 m [Mục tiêu], và dữ liệu sự vụ gửi bàn
   trực có Plus Code đó.
3. **AC-F08-09** — **Given** tin "nha em 8X2V+QH Hoa Thinh" mà mã ngắn khôi phục quanh tâm xã Hòa Thịnh ra một điểm
   cách tâm xã 55,3 km [Đã đo: thử bước định vị trong phiên soạn spec ngày 10/12/2026], **When** định vị, **Then** mã
   bị bỏ vì xa điểm tham chiếu quá 3 lần bán kính cỡ xã (Vai A quyết 23/12/2026; bản trước ghi 15 km), vị trí về cấp xã Hòa Thịnh, độ tin cậy ≤ 0,7, không phải độ
   phân giải tọa độ.
4. **AC-F08-10** — **Given** tin "cuu voi nuoc len toi noc, ghim 21.0285, 105.8542" (tọa độ ở Hà Nội, không có tên
   xã) và vùng hoạt động là tỉnh Đắk Lắk, **When** định vị, **Then** tọa độ được giữ kèm cờ ngoài địa bàn để người
   trực xác minh và không dùng được cho việc gì, sự vụ vào `NEED_INFO`, người dân nhận mẫu tin hỏi lại vị trí, nhật ký
   ghi lý do "ngoài địa bàn" mà không chép tọa độ, và sự vụ không có trong đề xuất điều động. (Cập nhật 22/12/2026
   theo D7 của F01: bản trước ghi "tọa độ bị gạt, độ phân giải không rõ".) Lỗi đã thấy: tin như vậy được giao cho đội cách 941,8 km [Đã đo: phiên
   đối chiếu độc lập ngày 10/12/2026].
5. **AC-F08-11** — **Given** tin không dấu dùng tên cũ "cuu voi nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen,
   ghim 21.0285, 105.8542", **When** định vị, **Then** tọa độ được giữ kèm cờ ngoài địa bàn và không dùng được, vị trí
   mang sẵn Xã Hòa Thịnh đã giải, sự vụ vào `NEED_INFO` như AC-F08-10 để người trực ghim tay hoặc người dân gửi lại vị
   trí, và bàn trực thấy lý do "Vị trí ngoài địa bàn — cần xác minh". (Cập nhật 22/12/2026, Vai A duyệt: bản trước
   cho sự vụ đi tiếp ở mức thôn với tọa độ tâm xã.)

---

### User Story 3 — Không rõ vị trí thì hỏi lại, không đoán [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: người dân (nhận câu hỏi lại và trả lời); cán bộ trực bàn xã (`truc_xa`) thấy sự vụ chờ vị
trí và ghim tay trên bản đồ

Tin chỉ ghi "o Phu Yen" hoặc "nhà tôi ở tỉnh Phú Yên". Hệ thống không đặt sự vụ vào một phường trùng tên mà chuyển
sang chờ vị trí, gửi mẫu tin hỏi lại "thôn/xóm, tên xã và một mốc gần nhà, hoặc gửi ghim vị trí". Người dân trả lời,
hoặc cán bộ trực ghim tay, thì sự vụ đi tiếp. Sự vụ có dấu hiệu tính mạng vẫn giữ P1 trong lúc chờ.

**Vì sao ưu tiên này**: đặt sự vụ sai chỗ nguy hiểm hơn hỏi lại, vì đội tới sai chỗ và tin không còn ai hỏi lại.

**Kiểm thử độc lập**: đưa tin qua lõi điều phối; đọc trạng thái, mức ưu tiên, hộp thư đi và nhật ký.

**Kịch bản chấp nhận**:

1. **AC-F08-04** (tiêu chí 4 của danh mục) — **Given** địa chỉ chỉ có tên tỉnh, **When** chuẩn hóa, **Then** `resolution = khong_ro`, sự vụ vào
   `NEED_INFO` và bot hỏi lại theo kịch bản cố định.
2. **AC-F08-12** — **Given** tin không dấu chỉ có tên tỉnh cũ, không có chữ "tỉnh": "nha toi o Phu Yen nuoc ngap toi
   co", **When** định vị, **Then** độ phân giải là "không rõ", sự vụ vào `NEED_INFO` và người dân nhận đúng một mẫu tin
   hỏi lại vị trí; vị trí không được giải thành phường Phú Yên. Tin "phường Phú Yên, nước ngập tới cổ" vẫn giải được
   thành phường Phú Yên.
3. **AC-F08-13** — **Given** tin "gần trường mẫu giáo xã Hòa Thắng" (tên xã có ở hai vùng của tỉnh mới) và không có
   tên huyện hay gợi ý địa bàn, **When** định vị, **Then** bước định vị không chọn một trong hai theo danh bạ địa
   danh; tin "Hòa Thắng, h.Phu Hoa" thì ra mã xã 22319.
4. **AC-F08-14** — **Given** sự vụ đang `NEED_INFO` từ tin "cuu voi nuoc len nhanh qua co em be 2 thang" của số
   0900000101, **When** cùng số đó nhắn tiếp "thon 3 xa Xuan Phuoc huyen Dong Xuan", **Then** tin mới vào cùng sự vụ,
   vị trí thành cấp thôn của mã xã 22111, sự vụ rời `NEED_INFO` qua `NORMALISED`, `CLUSTERED`, `UNCONFIRMED` rồi được
   xếp mức, không sinh sự vụ thứ hai và không gửi lại mẫu hỏi vị trí.
5. **AC-F08-15** — **Given** tin không có vị trí nhưng có dấu hiệu tính mạng "cứu với nước lên nhanh quá có em bé 2
   tháng", **When** xử lý, **Then** sự vụ ở `NEED_INFO` và vẫn mang mức P1; người dân nhận lần lượt mẫu báo đã nhận rồi
   mẫu hỏi vị trí.
6. **AC-F08-16** — **Given** sự vụ đang `NEED_INFO`, **When** cán bộ trực ghim vị trí 12.889, 109.257 trên bản đồ,
   **Then** sự vụ rời `NEED_INFO` và được xếp mức (`TRIAGED`).

---

### User Story 4 — Độ chính xác của tọa độ được nói thật [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) và người chỉ huy (`chi_huy`) đọc vòng bất định trên bản đồ;
bước gộp sự vụ (F09) hỏi "hai tọa độ này có đủ chính xác để so khoảng cách không"

Tin ghi "số nhà 12, thôn Mỹ Xuân, xã Hòa Thịnh". Độ phân giải mô tả là số nhà, nhưng khi không có mạng, hệ thống chỉ
biết tâm xã. Bản đồ phải vẽ vòng bất định cỡ cả xã quanh chấm, không phải vòng 200 m hay không vòng. Hai tin số nhà
khác nhau cùng xã không được coi là "cách nhau 0 m".

**Vì sao ưu tiên này**: độ phân giải mô tả (người dân viết tới đâu) khác độ chính xác tọa độ (hệ thống biết điểm
nào). Vẽ vòng nhỏ quanh tâm xã làm vị trí trông chính xác hơn thật trước hội đồng; đo trên S1, vòng 1 km chỉ chứa
12/27 điểm hộ thật [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026]. Bước gộp còn dùng khoảng cách giữa hai tâm xã
làm bằng chứng gộp, góp vào lỗi gộp nhầm hai hộ cùng thôn.

**Kiểm thử độc lập**: gọi hàm độ chính xác với các `Location` mẫu; đọc dữ liệu sự vụ qua giao diện lập trình; so
điểm gộp của hai tin mẫu.

**Kịch bản chấp nhận**:

1. **AC-F08-17** — **Given** tin "nha o thon My Xuan xa Hoa Thinh so nha 12", **When** định vị và gửi dữ liệu sự vụ cho
   bàn trực, **Then** độ phân giải mô tả là số nhà, độ tin cậy ≤ 0,5, bán kính bất định bằng cỡ cả xã (Xã Hòa Thịnh khoảng 7,1 km;
   không phải 0,2 km), tọa độ được đánh dấu là không chính xác, và bản đồ vẽ vòng theo đúng bán kính đó.
2. **AC-F08-18** — **Given** sự vụ có tọa độ từ ghim GPS trong tin, từ đường link, từ Plus Code đầy đủ hoặc do cán bộ
   trực ghim, **When** gửi dữ liệu sự vụ cho bàn trực, **Then** bán kính bất định theo nguồn (GPS và link 50 m, Plus Code
   10 ký tự 15 m, cán bộ trực ghim 30 m; hợp đồng C2, Vai A quyết 23/12/2026) và tọa độ được đánh dấu là chính xác.
3. **AC-F08-19** — **Given** hai tin khác hộ "so nha 12 thon My Xuan xa Hoa Thinh" và "so nha 40 thon Phu Thu xa Hoa
   Thinh", cả hai có tọa độ là tâm xã, **When** bước gộp so hai tin, **Then** khoảng cách giữa hai tâm xã không được
   dùng làm bằng chứng gộp: lý do gộp không có "cách nhau 0 m" và không được cộng điểm khoảng cách.

---

### User Story 5 — Đo độ chính xác ánh xạ tên cũ trên danh sách giữ riêng [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: người đánh giá và người gán nhãn (nội bộ); giám khảo đọc số đo trong báo cáo

Đội soạn một danh sách địa chỉ dùng tên cũ trong tỉnh demo, viết riêng, không lấy từ bảng bí danh mà bộ giải dùng,
không lấy từ tin của S1. Hai người rà mã xã đúng theo văn bản sắp xếp đơn vị hành chính chính thức. Lệnh đo in tỉ lệ
đúng kèm cỡ danh sách, phiên bản bộ giải và ngày đo; con số vào báo cáo đúng nhãn.

**Vì sao ưu tiên này**: số 95,5% hiện có đo trên tập phát triển với nhãn chưa rà, không được trình bày như kết quả
(AG8). Chung kết cần một con số đo được và bảo vệ được.

**Kiểm thử độc lập**: chạy lệnh đo trên danh sách; kiểm danh sách không trùng nguồn chỉnh quy tắc.

**Kịch bản chấp nhận**:

1. **AC-F08-02** (tiêu chí 2 của danh mục) — **Given** danh sách kiểm thử ≥ 50 tên đơn vị cũ, **When** ánh xạ, **Then** ≥ 95% đúng xã mới
   [Mục tiêu] và con số đo được ghi vào báo cáo.
2. **AC-F08-20** — **Given** danh sách tên cũ dùng để đo, **When** kiểm nguồn gốc, **Then** không dòng nào trùng một
   biến thể trong bảng bí danh của bộ giải hay một tin của kịch bản S1; mã xã đúng của mỗi dòng có hai người rà đối
   chiếu với văn bản sắp xếp đơn vị hành chính chính thức, không lấy từ chính nguồn dữ liệu mà bộ giải dùng; ít nhất
   30% dòng viết không dấu hoặc viết tắt [Mục tiêu].
3. **AC-F08-21** — **Given** một lần đo xong, **When** ghi con số vào báo cáo đánh giá, **Then** con số đi kèm cỡ
   danh sách, phiên bản bộ giải, ngày đo và nhãn [Đã đo: …]; số trên S1 chỉ được ghi là số trên tập phát triển.

---

### User Story 6 — Tọa độ thật được gán đúng xã và đúng độ chính xác [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực bàn xã (`truc_xa`) ghim vị trí; người chỉ huy (`chi_huy`) đọc báo cáo theo xã;
người dân gửi vị trí từ điện thoại (nút gửi vị trí của F05, F16)

Tin chỉ có ghim GPS hiện không có tên xã, nên báo cáo theo xã và thẻ nhiệm vụ thiếu xã. Cán bộ trực ghim lại sự vụ
sang chỗ khác thì xã cũ vẫn giữ nguyên. Ở GĐ1, tọa độ được gán xã theo ranh giới xã; vùng hoạt động so theo ranh
giới tỉnh thay cho khung bao; vị trí gửi từ thiết bị mang theo độ chính xác tính bằng mét.

**Vì sao ưu tiên này**: cần cho báo cáo theo xã và lớp nguy cơ theo xã (F22) ở GĐ1, nhưng không chặn lát cắt demo:
ở GĐ0 bàn trực đã có tọa độ và Plus Code.

**Kiểm thử độc lập**: gọi bước định vị và thao tác ghim với tọa độ mẫu trên lớp ranh giới xã đã nạp.

**Kịch bản chấp nhận**:

1. **AC-F08-22** — **Given** tin chỉ có tọa độ "ghim 12.8896, 109.2570 cuu voi", **When** định vị, **Then** `commune_code`
   là mã của xã có ranh giới chứa điểm (Xã Hòa Thịnh, 22276) và độ phân giải vẫn là tọa độ.
2. **AC-F08-23** — **Given** sự vụ đang ghi Xã Hòa Thịnh, **When** cán bộ trực ghim lại sang điểm 13.2886, 109.0691 thuộc
   Xã Xuân Phước, **Then** xã của sự vụ thành Xã Xuân Phước (22111) và bản ghi đặt vị trí trong nhật ký nêu xã cũ.
3. **AC-F08-24** — **Given** tọa độ "ghim 13.4094, 108.4350" nằm trong khung bao của vùng hoạt động nhưng thuộc tỉnh
   khác (Phường Ayun Pa, Gia Lai), **When** định vị với vùng hoạt động theo ranh giới tỉnh, **Then** tọa độ bị coi là ngoài
   địa bàn như AC-F08-10. (Ví dụ cũ, 12.7000, 109.2200 ở Khánh Hòa, thật ra đã nằm ngoài khung bao; đổi ngày 23/12/2026.)
4. **AC-F08-25** — **Given** vị trí người dân gửi từ thiết bị kèm độ chính xác 350 m, **When** định vị, **Then** độ phân
   giải là tọa độ và bán kính bất định là 350 m, không phải 50 m mặc định.
5. **AC-F08-26** (thêm 23/12/2026) — **Given** tin nêu Xã Hòa Thịnh mà tọa độ ghi trong tin ở Xã Xuân Phước, cách hơn 2 km,
   **When** định vị, **Then** tọa độ được giữ, độ tin cậy là 0,5 và câu báo nêu tên hai xã cùng khoảng cách làm tròn; nếu
   tọa độ là của máy gửi tin (người báo hộ ở xa) thì lấy xã nêu trong tin, độ tin cậy ≤ 0,3, và câu báo bảo gọi lại.
6. **AC-F08-27** (thêm 23/12/2026) — **Given** tin nêu một xã cũ đã bị chia cho nhiều xã mới ("xã Hòa Trị, huyện Phú Hòa"),
   **When** định vị mà tin không có tọa độ, **Then** câu báo nêu đủ các xã mới đã nhận và bảo hỏi tên thôn, độ tin cậy ≤ 0,5,
   và xã ghi vào sự vụ là xã đang chứa điểm trên bản đồ.

---

### User Story 7 — Tên thôn đưa điểm lại gần nhà hơn [GĐ1] (Ưu tiên story: Cao)

**Vai trò người dùng**: cán bộ trực ban xã; đội cứu hộ.

Người gặp nạn thường ghi tên thôn chứ không gửi tọa độ. Khi danh bạ có đúng một thôn mang tên đó trong xã đã nêu, bàn trực
thấy điểm của thôn với vòng 2 km thay cho tâm xã với vòng cỡ cả xã.

**Vì sao ưu tiên này**: trên địa chỉ thật ở các tỉnh giữ riêng, điểm thôn cách nhà 424 m, tâm xã cách 1.625 m (trung vị, 72
thôn; `eval/geo/README.md`). Đội tìm một vòng 2 km thay vì cả xã.

**Kiểm thử độc lập**: gọi bước định vị với danh bạ thôn đã nạp, không cần mạng.

**Kịch bản chấp nhận**:

1. **AC-F08-28** (thêm 24/12/2026) — **Given** tin nêu một thôn có tên và xã của nó, danh bạ có đúng một thôn tên đó trong xã,
   **When** định vị, **Then** tọa độ là điểm của thôn, độ phân giải là cấp thôn, bán kính bất định là 2.000 m. Gõ không dấu cho
   cùng kết quả; tọa độ hay Plus Code trong tin vẫn đứng trước.
2. **AC-F08-29** (thêm 24/12/2026) — **Given** tin nêu thôn chỉ có số ("thôn 2"), thôn không có trong danh bạ, hoặc xã có hai nơi
   cùng tên cách nhau trên 1 km, **When** định vị, **Then** vị trí giống hệt khi chưa có danh bạ: tâm xã và bán kính cỡ xã.
3. **AC-F08-30** (thêm 24/12/2026) — **Given** tin nêu một xã cũ đã chia cho hai xã mới và tên một thôn chỉ có ở một phần, **When**
   định vị, **Then** xã của sự vụ là phần chứa thôn, độ tin cậy ≤ 0,5, và câu báo vẫn nêu cả hai xã.
4. **AC-F08-35** (thêm 25/12/2026) — **Given** tin nêu thôn hay số nhà mà tọa độ mới là tâm xã, **When** bàn trực, đội hay bàn 113 mô
   phỏng xem vị trí, **Then** nơi nào cũng nói đó là tâm xã, sai số bao nhiêu, và nhắc lại tên thôn người gửi nêu; điểm lấy từ
   danh bạ thôn không bị gọi là tâm xã; tọa độ đo hay ghim không có câu này. Tên thôn là lời của
   người gửi: chỉ bàn trực thấy, và đội khi đã được giao; nó bị xóa cùng nội dung tin khi hết hạn lưu. Khi gộp tin, tọa độ tâm xã
   không được thay một điểm có căn cứ, dù tin mang nó có ghi số nhà.

---

### User Story 8 — Chỉ biết xã thì chỉ ra nơi có nhà nên tìm trước [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: cán bộ trực ban xã; đội cứu hộ.

Tin chỉ nêu tên xã thì bản đồ có một vòng rộng bằng cả xã, trong đó phần lớn là ruộng và rừng. Hệ thống chỉ ra các ô có nhà nên
tìm trước, để đội có chỗ bắt đầu trong khi người trực gọi lại hỏi thêm.

**Vì sao ưu tiên này**: trên địa chỉ thật ở các tỉnh giữ riêng, tin chỉ nêu xã mới thì tìm theo thứ tự này gặp nhà sau 6,6 km²,
tìm từ tâm xã ra ngoài sau 20,4 km² (trung vị, 218 xã; `eval/geo/README.md`). Gọi lại hỏi vị trí vẫn là việc đầu tiên.

**Kiểm thử độc lập**: gọi `GET /api/incidents/{incident_id}/search-area` với một tin tổng hợp, không cần mạng.

**Kịch bản chấp nhận**:

1. **AC-F08-31** (thêm 24/12/2026) — **Given** tin chỉ nêu tên xã, cũ hay mới, và xã có bán kính trên 3 km, **When** hỏi vùng nên
   tìm trước, **Then** trả phần tìm trước và phần tìm tiếp gồm các ô 200 m có nhà, tối đa năm nơi kèm số nhà và Plus Code, câu
   nên hỏi thêm, và câu nói rõ đây là gợi ý chưa xác minh kèm tỉ lệ nhà nằm ngoài vùng đã đo được. Xã cũ đã chia cho hai xã mới
   thì tính cả hai phần.
2. **AC-F08-32** (thêm 24/12/2026) — **Given** tin đã có tọa độ, đã có điểm của thôn, chưa biết xã, hoặc xã nhỏ, **When** hỏi vùng
   nên tìm trước, **Then** không trả vùng nào và nói lý do bằng một câu.
3. **AC-F08-33** (thêm 24/12/2026) — **Given** một sự vụ bất kỳ, **When** hỏi vùng nên tìm trước, **Then** vị trí, mức ưu tiên và
   nhật ký của sự vụ không đổi.
4. **AC-F08-34** (thêm 24/12/2026) — **Given** sự vụ có vùng nên tìm trước, **When** bàn trực mở sự vụ, **Then** bản đồ vẽ hai phần
   khác nhau rõ, kèm nguyên văn câu báo giới hạn và nguồn số nhà.

---

### Trường hợp biên (Edge Cases)

- **Tin không dấu, teencode, tên huyện hay tỉnh trước 1/7/2025**: là trường hợp chính, không phải ngoại lệ
  (AC-F08-05, AC-F08-07, AC-F08-11, AC-F08-12). Teencode như "o hoa thinh nc ngap" được chuẩn hóa chữ (F06) trước khi
  giải; bước định vị so trên chữ đã gấp dấu.
- **Tên huyện cũ trùng tên xã mới** ("huyện Tây Hòa" và Xã Tây Hòa): tên đứng sau chữ chỉ cấp huyện, tỉnh không được
  lấy làm tên xã (AC-F08-06).
- **Tên tỉnh trùng tên phường mới** ("Phú Yên" và phường Phú Yên): chỉ nhận là phường khi có chữ chỉ loại đơn vị
  (AC-F08-12).
- **Tên xã trùng giữa hai vùng của tỉnh mới** ("Hòa Thắng"): phân xử bằng tên huyện, tỉnh cũ trong câu rồi bằng gợi ý
  địa bàn; vẫn hòa thì không đoán (AC-F08-13).
- **Tọa độ ngoài lãnh thổ Việt Nam** ("48.85, 2.35"): không được nhận là tọa độ; tin được giải tiếp bằng tên xã nếu có.
- **Tọa độ đảo thứ tự kinh độ, vĩ độ** ("109.257, 12.889"): không tự đảo lại; coi như không có tọa độ và giải bằng
  tên xã hoặc hỏi lại.
- **Nhiều tọa độ trong một tin**: lấy tọa độ đầu tiên nằm trong vùng hoạt động; tọa độ ngoài vùng bị gạt như
  AC-F08-10.
- **Ghim ngoài địa bàn nhưng tin có tên xã trong địa bàn**: tọa độ giữ kèm cờ và không dùng; sự vụ vào `NEED_INFO`,
  vị trí mang sẵn xã đã giải để người trực ghim tay (AC-F08-11; Vai A duyệt 22/12/2026).
- **Plus Code ngắn mà tin không có tên xã**: không có điểm tham chiếu, nên không khôi phục và không đoán; tin được giải
  tiếp bằng tên xã nếu có, không thì hỏi lại.
- **Chuỗi trông như Plus Code trong văn bản thường**: chỉ nhận mã đúng bảng chữ của Plus Code và có dấu "+"; khôi phục
  ra điểm xa thì bỏ (AC-F08-09).
- **Bước trích xuất gợi ý đoạn địa chỉ mâu thuẫn với toàn văn tin**: bước định vị giải cả hai và lấy kết quả có nhiều
  bằng chứng hơn; gợi ý không bao giờ là tọa độ.
- **Tin sau của cùng hộ có vị trí kém hơn tin trước**: sự vụ giữ vị trí tốt hơn; tin sau có tọa độ ngoài địa bàn
  không được thay vị trí đang có.
- **Người dân không trả lời câu hỏi vị trí**: sự vụ ở lại `NEED_INFO`, vẫn trong hàng đợi của bàn trực; sự vụ P1 vẫn
  giữ P1 (AC-F08-15). Hệ thống không gửi lặp câu hỏi.
- **Mất mạng giữa chừng**: bước định vị không gọi mạng; ở mọi chế độ, kết quả như nhau (mục Hành vi theo chế độ).

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI đổi địa chỉ viết theo đơn vị hành chính cũ (có huyện, tên tỉnh trước 1/7/2025, không dấu,
  viết tắt, tên xã trơn) sang mã xã mới thuộc vùng hoạt động, và giữ chuỗi tên cũ đầy đủ người dân dùng
  (AC-F08-01, AC-F08-05, AC-F08-07).
- **FR-002**: Hệ thống KHÔNG ĐƯỢC lấy tên đứng sau chữ chỉ cấp huyện hoặc tỉnh làm tên xã (AC-F08-06).
- **FR-003**: Tên xã có ở nhiều nơi mà văn bản không đủ bằng chứng phân xử thì hệ thống KHÔNG ĐƯỢC chọn một nơi
  (AC-F08-13).
- **FR-004**: Tên tỉnh cũ hoặc mới đứng một mình, có hay không có chữ "tỉnh", PHẢI cho vị trí "không rõ"; một xã,
  phường trùng tên tỉnh chỉ được nhận khi tin có chữ chỉ loại đơn vị (AC-F08-04, AC-F08-12).
- **FR-005**: Tọa độ trong tin (cặp số, đường link bản đồ, Plus Code đầy đủ) PHẢI cho độ phân giải tọa độ và Plus Code
  đầy đủ 10 ký tự sinh từ chính tọa độ; dữ liệu sự vụ gửi bàn trực PHẢI có Plus Code (AC-F08-03, AC-F08-08).
- **FR-006**: Plus Code ngắn chỉ được khôi phục quanh tâm xã giải được từ cùng tin; điểm khôi phục cách điểm tham chiếu
  quá 3 lần bán kính cỡ xã (ít nhất 5 km, không quá 33 km) PHẢI bị bỏ, và mã lưu PHẢI là mã đầy đủ (AC-F08-09).
- **FR-007**: Tọa độ ngoài vùng hoạt động KHÔNG ĐƯỢC dùng cho việc gì; tọa độ được giữ kèm cờ ngoài địa bàn để người
  trực xác minh (D7 của F01) và sự vụ chờ người ở `NEED_INFO`, kể cả khi tin có tên xã, khi đó vị trí mang sẵn xã đã
  giải (Vai A duyệt 22/12/2026); nhật ký ghi lý do "ngoài địa bàn" mà không chép tọa độ. Vùng hoạt động là vùng của F01, F08 không định nghĩa
  vùng thứ hai (AC-F08-10, AC-F08-11).
- **FR-008**: Không giải được vị trí dùng được thì `Location` PHẢI có độ phân giải "không rõ", sự vụ PHẢI vào
  `NEED_INFO` qua máy trạng thái và người dân PHẢI nhận mẫu tin hỏi lại vị trí đã duyệt, một lần (AC-F08-04,
  AC-F08-12, AC-F08-15).
- **FR-009**: Sự vụ ở `NEED_INFO` KHÔNG ĐƯỢC mất mức ưu tiên đã xếp; sự vụ có dấu hiệu tính mạng giữ P1 (AC-F08-15).
- **FR-010**: Người dân bổ sung vị trí, hoặc cán bộ trực ghim vị trí, PHẢI đưa sự vụ rời `NEED_INFO` qua máy trạng
  thái, không sinh sự vụ mới (AC-F08-14, AC-F08-16).
- **FR-011**: Mọi `Location` PHẢI mang độ phân giải và độ tin cậy. Khi tọa độ chỉ là tâm xã mà mô tả ở mức thôn hoặc
  số nhà, độ tin cậy PHẢI ≤ 0,5 (AC-F08-05, AC-F08-17).
- **FR-012**: Hệ thống PHẢI tính bán kính bất định theo nguồn tọa độ, không theo độ phân giải mô tả: tâm xã cho bán
  kính tương đương của xã; cặp số, ghim GPS và đường link 50 m; Plus Code nửa đường chéo ô, ít nhất 15 m; ghim của cán
  bộ trực 30 m; vị trí từ thiết bị cho đúng độ chính xác thiết bị báo (hợp đồng C2, Vai A quyết 23/12/2026). Dữ liệu sự vụ gửi bàn trực PHẢI có
  bán kính này và bản đồ PHẢI vẽ vòng theo nó (AC-F08-17, AC-F08-18, AC-F08-25).
- **FR-013**: Hệ thống PHẢI cho biết một tọa độ có "chính xác" hay không (điểm thật, bán kính bất định ≤ 100 m).
  Bước gộp KHÔNG ĐƯỢC dùng khoảng cách khi một trong hai tọa độ có bán kính bất định vượt bán kính so sánh, để gộp hay
  để chặn gộp (AC-F08-19).
- **FR-014**: Độ chính xác ánh xạ tên cũ PHẢI được đo trên danh sách giữ riêng ≥ 50 dòng, có hai người rà, và ghi vào
  báo cáo kèm nguồn gốc (AC-F08-02, AC-F08-20, AC-F08-21).
- **FR-015**: Ở GĐ1, tọa độ trong tin và ghim của cán bộ trực PHẢI được gán xã theo ranh giới xã; ghim lại PHẢI tính
  lại xã và nêu xã cũ trong nhật ký (AC-F08-22, AC-F08-23). Khi vòng bất định của tọa độ còn chạm xã người gửi nêu thì giữ xã
  đó; vòng rộng trên 1 km mà tin không nêu xã thì để xã rỗng, không đoán (research.md R-06).
- **FR-016**: Ở GĐ1, vùng hoạt động PHẢI so theo ranh giới tỉnh thay cho khung bao (AC-F08-24).
- **FR-017**: Bước định vị PHẢI tất định và chạy không cần mạng ở mọi chế độ; cùng đầu vào cho cùng `Location` (AG7).
- **FR-018**: Bước trích xuất bằng mô hình ngôn ngữ chỉ được gợi ý đoạn địa chỉ; tọa độ, mã xã, Plus Code, độ phân
  giải, độ tin cậy và bán kính bất định PHẢI do bước định vị tất định tính (AG2).
- **FR-020**: Vị trí còn điều chưa chắc (tọa độ cách xã nêu trong tin quá 2 km, xã cũ đã bị chia, hoặc tên xã có ở hai nơi) PHẢI mang một câu báo
  người trực nói rõ các nơi có thể và điều cần hỏi; hệ thống KHÔNG ĐƯỢC im lặng chọn một nơi (AC-F08-26, AC-F08-27).
- **FR-021**: Ở GĐ1, khi tin không có tọa độ và danh bạ có đúng một thôn CÓ TÊN trùng tên trong tin, trong các xã đã nêu,
  tọa độ PHẢI là điểm của thôn với bán kính 2.000 m; tên thôn chỉ có số KHÔNG ĐƯỢC dùng để đặt điểm (AC-F08-28 tới AC-F08-30).
- **FR-022**: Ở GĐ1, khi tin mới chỉ biết xã, hệ thống PHẢI chỉ ra được các ô có nhà nên tìm trước theo thứ tự tất định, chạy không
  cần mạng; vùng này KHÔNG ĐƯỢC đổi vị trí, mức ưu tiên hay đề xuất điều đội, và PHẢI kèm giới hạn đã đo (AC-F08-31 tới
  AC-F08-34).
- **FR-023**: Độ phân giải là tin nêu tới đâu, không phải tọa độ đúng tới đâu. Khi tọa độ mới là tâm xã, hệ thống PHẢI nói rõ điều đó ở
  mọi nơi hiện vị trí, kể cả khi tin có tên thôn hay số nhà (AC-F08-35).
- **FR-019**: Một ứng viên xã không đủ bằng chứng KHÔNG ĐƯỢC ghi vào `Location`: vị trí "không rõ" không mang mã xã,
  tên xã, tên tỉnh hay tên cũ, và tọa độ trong tin không được gắn kèm một xã đoán (AC-F08-06, AC-F08-12).

### Thực thể chính (Key Entities)

- **`Location`**: vị trí của một tin hoặc một sự vụ: đoạn địa chỉ gốc, vĩ độ, kinh độ, Plus Code, mã xã mới, tên xã
  mới, tên tỉnh mới, tên cũ người dân dùng, độ phân giải, độ tin cậy. Nằm trong `ExtractedRequest` và `Incident`.
- **Bán kính bất định và cờ "tọa độ chính xác"**: giá trị tính từ `Location` theo nguồn tọa độ (GĐ0 tính, không lưu;
  GĐ1 lưu khi có độ chính xác từ thiết bị).
- **Vùng hoạt động** `OperatingArea` (mới) của F01, có từ PR #46: hợp khung bao các huyện cũ của các tỉnh hoạt động,
  không biên đệm (D7); GĐ1 là ranh giới tỉnh.
- **Danh bạ địa danh**: các xã, phường cũ và mới của tỉnh hoạt động, mỗi mục có mã xã mới, tâm xã và tên huyện, tỉnh
  cũ để chấm bằng chứng.
- **Bảng bí danh**: các cách viết tên cũ, không dấu, viết tắt mà đội đã gặp, mỗi dòng trỏ tới một xã mới.
- **Danh sách tên cũ giữ riêng** (mới, GĐ1): địa chỉ tên cũ dùng để đo, có mã xã đúng do hai người rà.
- **Lớp ranh giới xã** (mới, GĐ1): ranh giới các xã, phường sau 1/7/2025 của tỉnh hoạt động, có nguồn và giấy phép.

## Hợp đồng dữ liệu vào/ra

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `RawMessage` | `text` (đã che số điện thoại), `channel` | Có sẵn: có múi giờ; văn bản không rỗng |
| Vào | Đoạn địa chỉ do bước trích xuất gợi ý | chuỗi, có thể rỗng | Chỉ là gợi ý; không bao giờ mang tọa độ |
| Vào | `OperatingArea` (mới) của F01, có từ PR #46 | các khung bao huyện cũ của tỉnh hoạt động | Của F01: khung nằm trong lãnh thổ; không biên đệm (D7) |
| Ra | `Location` | `raw_text`, `lat`, `lon`, `plus_code`, `commune_code`, `commune_name`, `province_name`, `old_admin_text`, `resolution`, `confidence` | Có sẵn: vĩ độ, kinh độ đi cặp; ngoài lãnh thổ thì từ chối; có tọa độ thì độ phân giải không là "không rõ". Thêm (F01 làm, F08 dùng): ngoài vùng hoạt động thì từ chối với lời hỏi lại. Thêm (F08): có tọa độ thì có Plus Code đầy đủ |
| Ra | `ExtractedRequest` | `location`, `missing_fields` | Có sẵn: vị trí "không rõ" thì `missing_fields` có `location` |
| Vào, ra | `Incident` | `location`, `state` | Ghim của cán bộ trực dựng lại `Location` qua cùng validator; GĐ1 tính lại xã |
| Ra | `CitizenMessage` | mẫu `HOI_VI_TRI` | Mẫu đã duyệt, qua luật mẫu tin |
| Ra | `DecisionLogEntry` | bản ghi trích xuất (cờ ngoài địa bàn, không chép tọa độ); bản ghi đặt vị trí của cán bộ trực | Mỗi quyết định một bản ghi; chuỗi băm không đứt |
| Ra | Dữ liệu sự vụ gửi bàn trực (thêm Plus Code, bán kính bất định, cờ tọa độ chính xác) | xem `contracts/` của plan | Bán kính > 0 khi có tọa độ; cờ chính xác khớp bán kính |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `NORMALISED` | `NEED_INFO` | hệ thống | vị trí "không rõ": không có địa chỉ, chỉ có tên tỉnh, hoặc chỉ có tọa độ ngoài địa bàn (AC-F08-04, AC-F08-10, AC-F08-12) |
| `NORMALISED` | `CLUSTERED` | hệ thống | có vị trí dùng được (từ cấp xã trở lên) |
| `NEED_INFO` | `NORMALISED` (rồi `CLUSTERED`, `UNCONFIRMED`) | hệ thống, khi người dân bổ sung vị trí | AC-F08-14; một bản ghi nhật ký mỗi lần chuyển (I7) |
| `NEED_INFO` | `NORMALISED` (rồi `CLUSTERED`, `UNCONFIRMED`) | cán bộ trực (`truc_xa`) hoặc người chỉ huy, khi ghim vị trí | AC-F08-16; người ghim được ghi vào nhật ký |

F08 không tự gọi chuyển trạng thái: bước định vị trả `Location`, lõi điều phối (F03) gọi máy trạng thái (F01).

## Bất biến liên quan

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| AG7 | Bước định vị không gọi mạng ở mọi chế độ: danh bạ địa danh, bảng bí danh, Plus Code, khôi phục mã ngắn và (GĐ1) ranh giới xã đều ở máy; kết quả là kết quả tất định của quy tắc | AC-F08-01, AC-F08-03, AC-F08-12, AC-F08-22 |
| AG1 | `Location` chỉ được ghi sau khi qua validator; tọa độ ngoài vùng không làm hỏng tin mà bị gạt trước khi dựng | AC-F08-10, AC-F08-11 |
| AG2 | Mô hình ngôn ngữ chỉ gợi ý đoạn địa chỉ; không sinh tọa độ, mã xã, độ tin cậy | AC-F08-05, AC-F08-08 |
| AG4 | Thiếu vị trí không làm hạ mức P1 | AC-F08-15 |
| AG5 | Vào và rời `NEED_INFO` chỉ qua máy trạng thái | AC-F08-14, AC-F08-16 |
| AG6 | Ở GĐ0 không có dữ liệu vị trí nào rời máy; tra địa chỉ trực tuyến (đang làm ở nhánh riêng) chỉ gửi đoạn địa chỉ đã che số điện thoại và tên người | AC-F08-10 |
| AG8 | Số đo độ chính xác chỉ công bố khi đo trên danh sách giữ riêng; số trên S1 ghi là tập phát triển | AC-F08-02, AC-F08-21 |
| I7 | Mỗi lần chuyển vào, ra `NEED_INFO` và mỗi lần ghim vị trí sinh đúng một bản ghi nhật ký | AC-F08-14, AC-F08-16 |

## Vai trò của LLM

- **LLM làm**: ở bước trích xuất (F07), chép nguyên văn đoạn địa chỉ trong tin để bước định vị dùng làm một nguồn giải
  thêm.
- **LLM không làm**: không sinh tọa độ, mã xã, Plus Code, độ phân giải, độ tin cậy hay bán kính bất định; không quyết
  định hỏi lại; không chọn giữa hai xã trùng tên.
- **Khi LLM hỏng hoặc vắng**: bước định vị chạy trên toàn văn tin bằng quy tắc, cho cùng loại kết quả; nhãn nguồn của
  kết quả trích xuất là `rules`.

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| Gửi tin hỏi lại vị trí cho người dân | Mẫu `HOI_VI_TRI` đã duyệt sẵn | Không dừng: mẫu cố định, không chèn nội dung tự do | POL-002 | bản ghi hộp thư đi (mã mẫu, có hay không số liên lạc) |
| Ghim hoặc sửa vị trí sự vụ | Chính cán bộ trực (`truc_xa`) hoặc người chỉ huy (`chi_huy`) thao tác | Thao tác của người, không cần người thứ hai | Chưa có luật riêng; quyền theo vai do F26 | bản ghi đặt vị trí: người thao tác, độ phân giải cũ (GĐ1: xã cũ) |
| Gạt tọa độ ngoài địa bàn | Không cần duyệt: hành động an toàn, không gửi gì ra ngoài | — | — | cờ "ngoài địa bàn" trong bản ghi trích xuất, không có tọa độ |

Đề xuất điều đội dựa trên vị trí thuộc F14 và cần người chỉ huy duyệt (POL-004); F08 chỉ bảo đảm vị trí đưa vào là
vị trí trong địa bàn, có bán kính bất định trung thực.

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | Bước định vị chạy như OFFLINE. Phần gợi ý địa chỉ và vị trí ứng viên từ dịch vụ tra địa chỉ trực tuyến trong nước là phần đang làm ở nhánh riêng (xem plan.md): cán bộ trực chọn, hệ thống không tự áp | Vị trí: `rules`; ứng viên trực tuyến: `live` hoặc `cached` |
| DEGRADED | Như OFFLINE; không gọi tra cứu trực tuyến | `rules` |
| OFFLINE | Toàn bộ ở máy: danh bạ địa danh, bảng bí danh, Plus Code, (GĐ1) ranh giới xã. Tin không giải được thì hỏi lại; câu hỏi nằm trong hộp thư đi chờ kênh gửi | `rules` |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| Đoạn địa chỉ trong tin (thôn, số nhà, mốc) | Có | Tin gốc và `Location.raw_text` trong kho sự vụ | Bàn trực, đội được giao | Không (GĐ0). Tra địa chỉ trực tuyến (nhánh riêng) chỉ gửi đoạn địa chỉ đã che số điện thoại và tên người, cần hợp đồng xử lý dữ liệu trước khi dùng dữ liệu thật |
| Tọa độ hộ (ghim GPS, đường link, ghim của cán bộ trực) | Có, nhạy cảm (vị trí) | `Location` trong kho sự vụ. Nhật ký không chép tọa độ thô: bản ghi đặt vị trí chỉ có mức phân giải, mã xã và băm vị trí (việc T027 của F02, `specs/002-decision-ledger/tasks.md`) | Bàn trực, đội được giao | Không |
| Tọa độ ngoài địa bàn bị gạt | Có | Không lưu ngoài tin gốc; nhật ký chỉ ghi cờ và khoảng cách làm tròn tới km | Bàn trực (qua tin gốc) | Không |
| Số liên lạc | Có | Kho dữ liệu cá nhân, tham chiếu bằng `contact_ref`; bước định vị không thấy | Bàn trực, đội được giao | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

- **SC-001**: ≥ 95% địa chỉ tên cũ trong danh sách giữ riêng ≥ 50 dòng ánh xạ đúng xã mới [Mục tiêu] (GĐ1). Lần chạy đầu:
  115/120 = 95,8%, khoảng tin cậy 95% từ 90,6% tới 98,2%, 1 câu sai xã, 4 câu không gắn xã [Đã đo: 23/12/2026,
  vietnamadminunits 1.0.4, chưa có người rà thứ hai; `eval/geo/README.md`]. Số 0,955 trên S1 là số của tập phát triển.
- **SC-002**: 0 sự vụ có tọa độ ngoài địa bàn được đưa vào đề xuất điều động trong bộ kiểm thử và khi phát lại S1
  [Mục tiêu].
- **SC-003**: 100% tin có tọa độ trong địa bàn có Plus Code đầy đủ [Mục tiêu].
- **SC-004**: ≥ 95% điểm hộ thật của S1 nằm trong vòng bất định của sự vụ tương ứng [Mục tiêu]; trước khi sửa, vòng
  cấp thôn chứa 12/27 và vòng cấp xã chứa 36/37 điểm [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026]; nay 61/61 tin
  giải được vị trí [Đã đo: 23/12/2026, S1 là tập phát triển]. **Con số này không nói gì về nhà thật**: điểm nhãn của S1 được
  sinh trong vòng 1,5 km quanh tâm xã. Trên công trình thật của tỉnh, vòng của xã chứa 75,1% số nhà (research.md R-04).
- **SC-005**: 100% tin chỉ có tên tỉnh (cũ hoặc mới, có hay không chữ "tỉnh") trong bộ kiểm thử vào `NEED_INFO` và
  nhận đúng một tin hỏi lại [Mục tiêu].
- **SC-006**: 0 lý do gộp dựa trên khoảng cách giữa hai tọa độ không chính xác khi phát lại S1 [Mục tiêu].

## Phụ thuộc

- F01 — Lõi miền: hợp đồng `Location`, validator vùng hoạt động `OperatingArea` (mới), máy trạng thái. Bản vá tối
  thiểu gạt tọa độ ngoài vùng ở bước định vị là việc T018 của F01 (Vai D); F08 không làm lại, chỉ viết kiểm thử mức
  bước định vị (T006 ở tasks.md).
- F07 — Trích xuất có kiểu: cung cấp đoạn địa chỉ gợi ý; khi mô hình vắng, bước định vị chạy trên toàn văn.
- F06 — Chuẩn hóa văn bản: chữ đã gấp dấu, teencode; GĐ1 tách đoạn địa chỉ làm gợi ý.
- F09 — Gộp trùng (tiêu thụ): dùng mã xã và cờ "tọa độ chính xác" của F08; việc đổi bước gộp (T019) làm cùng nhánh với
  luật cùng số liên lạc và luật khóa hộ của F09.
- F12 — Bàn trực xã (tiêu thụ): vẽ chấm và vòng bất định; nền bản đồ, khóa khung nhìn trong tỉnh, gom cụm chấm chồng là
  việc của F12, F08 không làm. Cách vẽ vòng cũng thuộc F12: F12 vẽ theo bán kính bất định mà F08 tính (T036 trong
  `specs/012-operator-console/tasks.md`). F08
  tính bán kính, cờ chính xác và Plus Code, gửi trong dữ liệu sự vụ.
- F14 — Đề xuất điều động (tiêu thụ): chặn sự vụ ngoài địa bàn và đội ngoài tầm với ở bước đề xuất; F08 bảo đảm tọa độ
  ngoài địa bàn đã bị gạt trước đó.
- F17 — Báo cáo tình hình và CAP (tiêu thụ, PR #9): vùng tròn của bản tin CAP nên dùng cùng bán kính bất định (lỗi cùng
  gốc); chỉ tham chiếu, không đặc tả lại.
- F05, F16 — Tiếp nhận và phản hồi người dân (tiêu thụ): kênh gửi mẫu hỏi lại vị trí; nút "Gửi vị trí của tôi" kèm độ
  chính xác (GĐ1) dùng AC-F08-25. Chỉ tham chiếu.
- F22 — Lớp nguy cơ theo xã (tiêu thụ, GĐ1): dùng lớp ranh giới xã của AC-F08-22.
- Spec do người khác giữ (chỉ tham chiếu, không đặc tả lại ở đây; theo #2): F03 — PR #7 (nhánh `spec/F03-supervisor-graph`); F17 — PR #9 (nhánh `spec/F17-sitrep-cap-export`); F26 — PR #11 (nhánh `spec/F26-auth-rbac`); F05, F16 — spec do Tiến làm, chưa có trên GitHub.

## Ngoài phạm vi

- Gợi ý địa chỉ khi gõ, vị trí ứng viên từ tra cứu trực tuyến cho cán bộ chọn, ma trận thời gian di chuyển đường bộ:
  đang làm ở một nhánh riêng (xem plan.md); F08 không đặc tả lại.
- Tra số nhà, tên đường khi không có mạng: GĐ2+. Thôn có tên đã tra được từ 24/12/2026 (User Story 7).
- Toàn quốc và bộ tra địa chỉ tự dựng: GĐ2+ (`docs/FEATURES.md` mục 2).
- Nền bản đồ, khóa khung nhìn, gom cụm chấm, cách vẽ vòng bất định: F12. Tuyến tránh ngập: F23. Chặn đề xuất ngoài
  địa bàn: F14.
- Sổ trạng thái hộ và việc gắn sự vụ với hộ (issue #13 mục 6.1, đang chờ quyết): F08 chỉ cung cấp cờ "tọa độ chính
  xác" để việc gắn "cách nhà dưới 100 m" không dựa vào tâm xã.
- Nút gửi vị trí và "lần cuối thấy" của người dân: F05, F16.

## Giả định (Assumptions)

- Mỗi bản triển khai GĐ0 phục vụ một tỉnh sau sắp xếp (Đắk Lắk, gồm Đắk Lắk cũ và Phú Yên cũ); gợi ý địa bàn mặc
  định là Phú Yên cũ vì kịch bản S1 ở đó.
- Dữ liệu đơn vị hành chính mới và tâm xã đi kèm phần mềm, có sẵn khi không có mạng.
- Tọa độ của tin cấp xã, thôn, số nhà ở GĐ0 là tâm xã cũ (giải từ tên cũ) hoặc tâm xã mới (giải từ tên mới).
  Hộ dân trong S1 nằm trong 1,5 km quanh tâm xã cũ (`data/README.md`), tin thật có thể xa hơn, nên bán
  kính tính từ diện tích xã và bản đồ vẽ vòng theo bán kính do hệ thống gửi (F12).
- Vùng hoạt động, tầm khôi phục Plus Code ngắn, các bán kính theo nguồn và ngưỡng 100 m là số đặt tay, chưa hiệu chuẩn
  (T033).
- Phần tra địa chỉ trực tuyến đang làm ở nhánh riêng cũng thêm hàm khung bao địa bàn, bán kính xã theo diện tích và
  tra danh bạ cục bộ; nếu nhánh đó gộp trước, F08 dùng lại các hàm này thay vì viết lại (plan.md, research.md R-07).
- Người dân có thể không trả lời câu hỏi vị trí; khi đó cán bộ trực gọi lại hoặc ghim tay.

## Hiện trạng (đối chiếu mã ngày 10/12/2026, commit f79e2cc)

<!-- Đối chiếu bằng cách đọc mã và kiểm thử ở commit f79e2cc (backend/ và web/ của nhánh docs/speckit-specs giống
     hệt commit này). Không chạy bộ kiểm thử trong phiên soạn spec (máy thiếu bộ nhớ). Có chạy thử bước định vị trên
     9 chuỗi tổng hợp trong phiên soạn spec; các số "phiên đối chiếu độc lập" là của lần kiểm tra ngày 10/12/2026.
     Nhánh feat/goong-geo (chưa gộp) chỉ được đọc để tránh làm trùng. -->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-F08-01 | Đạt | `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan`; `backend/tests/test_geo.py::test_old_and_new_names_resolve` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-02 | Một phần | `backend/tests/test_geo_accuracy.py::test_old_name_list_accuracy`; lần chạy đầu trên danh sách giữ riêng 120 câu: 95,8% đúng xã (`eval/geo/README.md`; 23/12, Claude, Minh chưa rà) | Người thứ hai rà mã đúng: T022 |
| AC-F08-03 | Đạt | `backend/tests/test_geo.py::test_locate_coordinates_give_full_plus_code`; `backend/tests/test_geo.py::test_locate_prefers_coordinates` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-04 | Đạt | `backend/tests/test_center_flow.py::test_province_only_needs_info` (có và không có chữ "tỉnh", có dấu và không dấu); `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-05 | Đạt | `backend/tests/test_geo.py::test_locate_old_admin_hamlet_dong_xuan` (ca "h.Dong Xuan") (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-06 | Đạt | Vế đầu: `backend/tests/test_geo.py::test_district_name_trap_is_avoided`; vế sau, cập nhật 23/12: `backend/tests/test_geo.py::test_locate_district_only_has_no_commune` (có và không có gợi ý vùng, có và không có tọa độ) | — |
| AC-F08-07 | Đạt | `backend/tests/test_geo.py::test_old_and_new_names_resolve` (ca "xa An Ninh Dong, Tuy An"); `backend/tests/test_geo.py::test_bare_old_commune_names` (ca "La Hai nuoc song Ky Lo len" ra 22081) | — |
| AC-F08-08 | Đạt | `backend/tests/test_geo.py::test_locate_coordinates_give_full_plus_code`; dữ liệu sự vụ: `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-09 | Đạt | `backend/tests/test_geo.py::test_short_plus_code_far_from_commune_rejected`; `backend/tests/test_geo.py::test_short_plus_code_is_stored_in_full` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-10 | Đạt | `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator` (đúng tin của tiêu chí qua cả luồng; cập nhật 22/12, Claude, Minh chưa rà); `backend/tests/test_location_area.py::test_old_names_with_out_of_area_pin_asks_again` (mức bước định vị) | — |
| AC-F08-11 | Đạt | `backend/tests/test_center_flow.py::test_out_of_area_pin_with_in_area_commune_waits_for_operator` (đúng tin của tiêu chí qua cả luồng; cập nhật 22/12, Claude, Minh chưa rà); trên màn hình: `web/test/ledger-vocab.test.mjs`, `web/test/location.test.mjs` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F08-12 | Đạt | `backend/tests/test_center_flow.py::test_province_only_needs_info`; `backend/tests/test_geo.py::test_ward_named_like_province_needs_unit_word`; `backend/tests/test_geo.py::test_province_name_alone_names_no_commune` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-13 | Đạt | `backend/tests/test_geo.py::test_ambiguous_bare_name_needs_evidence_or_hint`; hòa điểm thì không đoán: `backend/src/cuunan/geo/admin.py:217-219` | — |
| AC-F08-14 | Đạt | `backend/tests/test_center_flow.py::test_citizen_reply_unblocks_need_info` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-15 | Đạt | `backend/tests/test_center_flow.py::test_unlocated_life_case_is_need_info_but_still_p1` (trạng thái `NEED_INFO`, mức P1, hộp thư đi đúng hai mẫu) | — |
| AC-F08-16 | Đạt | `backend/tests/test_center_flow.py::test_operator_pin_unblocks_need_info`; `backend/src/cuunan/service/center.py:570-598` | — |
| AC-F08-17 | Một phần | Dữ liệu: `backend/tests/test_geo.py::test_commune_centroid_is_never_a_known_point`; `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code`; bàn trực vẽ vòng theo `uncertainty_m`: `web/src/components/map/geo.ts` (cập nhật 23/12, Claude, Minh chưa rà) | Nhìn trên màn hình: T018, T031 |
| AC-F08-18 | Đạt | `backend/tests/test_geo.py::test_uncertainty_follows_coordinate_source`; `backend/tests/test_location_area.py::test_operator_pin_inside_the_area_has_a_pin_radius`; cờ gửi bàn trực: `backend/tests/test_api.py::test_incident_view_has_precision_and_plus_code` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-19 | Đạt | `backend/tests/test_dedup.py::test_centroid_house_numbers_not_near`; `backend/tests/test_dedup.py::test_vague_phone_fixes_neither_block_nor_support_a_merge` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-20 | Một phần | `backend/tests/test_geo_accuracy.py::test_old_name_list_is_held_out`, `::test_expected_communes_follow_the_resolution` (23/12, Claude, Minh chưa rà) | Người thứ hai rà mã đúng: T022 |
| AC-F08-21 | Đạt | `backend/tests/test_geo_accuracy.py::test_accuracy_report_has_provenance`; số đo ở `eval/geo/README.md` (23/12, Claude, Minh chưa rà) | — |
| AC-F08-22 | Đạt | `backend/tests/test_geo_boundaries.py::test_gps_gets_commune_from_boundary` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-23 | Đạt | `backend/tests/test_geo_boundaries.py::test_pin_recomputes_commune` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-24 | Đạt | `backend/tests/test_geo_boundaries.py::test_bbox_point_outside_province_is_out_of_area` (cập nhật 23/12, Claude, Minh chưa rà) | — |
| AC-F08-25 | Đạt | `backend/tests/test_geo_boundaries.py::test_device_accuracy_sets_uncertainty` (độ chính xác 350 m cho độ phân giải tọa độ và bán kính 350 m); hợp đồng `Location.accuracy_m` chủ F01 duyệt 19/12/2026 (đối chiếu 19/12/2026, Claude, Minh chưa rà) | — |
| AC-F08-26 | Đạt | `backend/tests/test_geo_boundaries.py::test_pin_far_from_the_commune_named_is_flagged`, `::test_phone_far_away_does_not_replace_the_commune_in_the_message` (23/12, Claude, Minh chưa rà); trên màn hình: ca "cau bao vi tri con chua chac" `web/e2e/detail-marks.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F08-27 | Đạt | `backend/tests/test_geo_split_communes.py` (23/12, Claude, Minh chưa rà); trên màn hình: ca "cau bao vi tri con chua chac" `web/e2e/detail-marks.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F08-28 | Đạt | `backend/tests/test_geo_hamlets.py::test_named_hamlet_moves_the_point_and_narrows_the_circle`, `::test_a_pin_still_beats_the_hamlet` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-29 | Đạt | `backend/tests/test_geo_hamlets.py::test_numbered_hamlet_keeps_the_commune_centre`, `::test_two_places_with_the_name_keep_the_commune_centre`, `::test_a_name_the_map_does_not_have_says_nothing` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-30 | Đạt | `backend/tests/test_geo_hamlets.py::test_hamlet_tells_which_half_of_a_split_commune` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-31 | Đạt | `backend/tests/test_search_area.py::test_api_returns_places_and_shapes`, `::test_first_part_is_a_small_piece_of_the_commune`, `::test_split_commune_searches_both_halves` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-32 | Đạt | `backend/tests/test_search_area.py::test_api_says_why_there_is_no_area`, `::test_small_commune_keeps_the_circle` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-33 | Đạt | `backend/tests/test_search_area.py::test_asking_changes_nothing` (24/12, Claude, Minh chưa rà) | — |
| AC-F08-34 | Đạt | Máy chủ đã trả đủ dữ liệu để vẽ; trên màn hình: `web/e2e/vung-tim.spec.ts` (02/01/2027, Claude, Minh chưa rà) | — |
| AC-F08-35 | Đạt | `backend/tests/test_place_note.py`, `web/test/location.test.mjs`, `web/e2e/final-rehearsal.spec.ts` bước 6 (25/12, Claude, Minh chưa rà) | — |

Ghi chú đối chiếu:

- AC-F08-06 (**đã sửa 23/12/2026 ở T036**; phiên rà độc lập ngày 10/12/2026 hạ từ "Đạt" xuống "Một phần"): `locate()` dựng các trường xã từ ứng
  viên của bộ giải trước khi xét điểm (`backend/src/cuunan/geo/locate.py:30-36`), rồi trả "không rõ" khi điểm < 1
  (`backend/src/cuunan/geo/locate.py:58-59`) mà không xóa các trường đó. Bộ giải trả ứng viên Xã Tây Hòa điểm âm từ nhánh
  phân tích (`backend/src/cuunan/geo/admin.py:313-332`), nên `Location` mang mã 22255. Bàn trực hiện tên xã
  (`web/src/components/console/incident-detail.tsx:99`) và bước gộp chặn gộp khi khác mã xã
  (`backend/src/cuunan/fusion/dedup.py:156-157`) dựa trên một mã xã sai. Cùng lỗi sẽ làm AC-F08-12 trượt sau T012 nếu
  không có T036: ứng viên phường Phú Yên bị trừ điểm nhưng vẫn nằm trong `Location`.
- AC-F08-09 (**đã sửa 23/12/2026 ở T008**): khôi phục mã ngắn ở `backend/src/cuunan/geo/pluscode.py:70-87` không kiểm khoảng cách; chính ví dụ
  "8X2V+QH Hòa Thịnh" trong chú thích `backend/src/cuunan/geo/pluscode.py:3` khôi phục ra điểm cách tâm xã 55,3 km mà
  vẫn được độ tin cậy 0,85 (`backend/src/cuunan/geo/locate.py:42-56`), và trường Plus Code lưu mã ngắn chứ không lưu mã
  đầy đủ (`backend/src/cuunan/geo/locate.py:53`).
- AC-F08-10, AC-F08-11: `backend/src/cuunan/geo/coords.py:17-22` chỉ chặn tọa độ ngoài khung lãnh thổ; thử "ghim 21.0285,
  105.8542" cho độ phân giải tọa độ, độ tin cậy 0,9. Validator vùng hoạt động là T016 của F01; bản vá ở bước định vị là
  T018 của F01 (`specs/001-domain-state-machine/tasks.md`). Nhánh feat/goong-geo (chưa gộp) thêm hàm khung bao
  `operating_bbox()` trong `geo/admin.py`; theo D7 (specs/README.md mục 8.1), khi gộp hàm này lấy khung từ
  `OperatingArea` trong `geo/area.py` (có từ PR #46), không giữ khung riêng.
- AC-F08-12 (**đã sửa 23/12/2026 ở T012**): thử "nha toi o Phu Yen nuoc ngap toi co" cho phường Phú Yên (22240), cấp xã, độ tin cậy 0,6. Nguyên nhân
  đọc từ mã: danh bạ nhận tên trơn hai từ (`backend/src/cuunan/geo/admin.py:349`) và chỉ loại tên đứng sau chữ chỉ cấp
  huyện, tỉnh (`backend/src/cuunan/geo/admin.py:84`), nên "o Phu Yen" khớp phường Phú Yên; nhánh phân tích của thư viện
  cũng có thể cho cùng kết quả (`backend/src/cuunan/geo/admin.py:313-332`).
- AC-F08-19 (**đã sửa ở T015 và T019, 23/12/2026**): bước gộp coi cấp số nhà là tọa độ chính xác (`backend/src/cuunan/fusion/dedup.py:25`) và cộng điểm khi hai
  tọa độ trong bán kính (`backend/src/cuunan/fusion/dedup.py:160-165`), trong khi tọa độ cấp số nhà là tâm xã.
- AC-F08-22, AC-F08-23 (**đã sửa 23/12/2026 ở T027, T028**): tin chỉ có tọa độ ra xã rỗng (`backend/src/cuunan/geo/locate.py:38-40`); ghim giữ xã cũ
  (`backend/src/cuunan/service/center.py:576-585`). Bảng `admin_unit` có cột ranh giới nhưng chưa dùng
  (`infra/db/schema.sql:51-60`). Trên nhánh feat/goong-geo, thao tác ghim vẫn giữ xã cũ.
