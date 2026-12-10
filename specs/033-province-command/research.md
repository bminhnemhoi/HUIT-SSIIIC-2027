# Nghiên cứu (Phase 0): F33 — Trung tâm điều hành tỉnh

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F01 (PR #17), F26 (PR #11), F19 (PR
#10), F12, F13, F14, F08, F23 (PR #20), F40 (PR #30) và đề án mục 3.3 (M3), mục 4.3 (A7), mục 4.4 (quy tắc đồng bộ), luồng 1, luồng 3.

## R-01 Cây hành chính có phiên bản

- **Quyết định**: bảng `org_unit(code, level, parent_code, name, tree_version, boundary)` với ba cấp `quoc_gia`, `tinh`, `xa`, sinh từ
  cùng nguồn dữ liệu đơn vị hành chính mà F08 dùng (`vietnamadminunits`, MIT) bằng `data/tools/build_org_units.py`. Mã xã trùng
  `commune_code` đã có trong vị trí sự vụ; mã tỉnh là mã mới sau 1/7/2025. Mỗi lần sáp nhập hay đổi mã tăng `tree_version` và thêm
  dòng vào bảng ánh xạ mã cũ sang mã mới; sự vụ giữ mã xã lúc tạo kèm phiên bản.
- **Lý do**: phạm vi đọc, bản đồ tỉnh, quá tải và bản tổng quan đều cần biết "xã này thuộc tỉnh nào" một cách chắc chắn. Mã hiện chỉ
  có tên tỉnh dạng chữ (`Location.province_name`, `admin_unit.province_new`), không đủ để lọc.
- **Loại**: suy tỉnh từ tên tỉnh dạng chữ (sai khi viết khác nhau, không có phiên bản); một bảng phẳng xã–tỉnh không có cấp quốc gia
  (không biểu diễn được tài khoản cấp quốc gia và tỉnh thứ hai của bản mô phỏng).

## R-02 Lọc phạm vi hai lớp, từ chối đồng nhất

- **Quyết định**: một `ScopeResolver` duy nhất lấy phạm vi từ tài khoản đã đăng nhập (F26, GĐ1), mở rộng mã tỉnh thành tập mã xã theo
  cây. Mọi điểm đọc dùng `scope_filter(query, scope)` cho danh sách và `require_in_scope(obj, scope)` cho một đối tượng. Ngoài phạm vi
  thì trả 403 với cùng một thân trả lời, kể cả khi mã không tồn tại, để không lộ sự tồn tại của sự vụ. Mỗi lần từ chối ghi
  `ACCESS:CROSS_SCOPE_DENIED` với mã người dùng, phạm vi, loại dữ liệu và băm HMAC của mã bị đọc. Khi F27 bật Postgres, thêm lớp thứ
  hai: chính sách hàng (row-level security) trên `incident`, `team_owner`, `support_request`, `takeover` đọc biến phiên
  `app.scope_communes`.
- **Lý do**: một điểm quên lọc là một lần lộ dữ liệu của cả tỉnh. Một hàm dùng chung cộng bộ kiểm thử ma trận (mọi điểm × mọi vai ×
  trong và ngoài phạm vi) bắt được điểm quên lọc; chính sách hàng chặn cả truy vấn viết tay sau này.
- **Loại**: tách cơ sở dữ liệu theo tỉnh (tỉnh không đọc được liên xã giữa hai tỉnh giáp ranh khi cần sau này, vận hành nặng); trả 404
  cho ngoài phạm vi (tiêu chí của danh mục yêu cầu "bị từ chối").

## R-03 Vai riêng cho tỉnh và cấp quốc gia

- **Quyết định**: thêm ba vai vào bảng quyền của F26: `truc_tinh` (cán bộ trực tỉnh), `chi_huy_tinh` (chỉ huy tỉnh),
  `tong_hop_quoc_gia` (tài khoản chỉ tải bản tổng quan). Phạm vi của người dùng là danh sách mã đơn vị (xã hoặc tỉnh); vai tỉnh phải
  có phạm vi cấp tỉnh. Tập "vai chỉ huy" của I1 ở F01 gồm `chi_huy` và `chi_huy_tinh`; luật phạm vi điều động (R-08) quyết chỉ huy nào
  được duyệt lệnh nào.
- **Lý do**: bảng quyền "vai × thao tác" của F26 là nguồn duy nhất để kiểm thử; vai tỉnh có tập quyền khác hẳn vai xã (đọc rộng, ghi
  hẹp). Tách vai làm bảng rõ và giao diện biết đang là màn nào.
- **Loại**: dùng lại `truc_xa`, `chi_huy` với phạm vi cấp tỉnh (tên vai gây nhầm; một chỉ huy xã được giao thêm tỉnh sẽ vô tình có
  quyền đọc cả tỉnh).

## R-04 Bản đồ nhiệt theo ô lục giác

- **Quyết định**: ô lục giác H3, độ phân giải 7 khi xem cả tỉnh và 8 khi phóng tới cấp xã `[Mục tiêu]`. Máy chủ gom sự vụ mở có tọa độ
  theo ô bằng gói `h3` 4.5.1 (Apache-2.0), trả GeoJSON gồm ranh ô và số sự vụ theo từng mức, cộng số `unlocated` cho sự vụ chưa có
  tọa độ. Web vẽ bằng lớp tô của thư viện bản đồ đã có, không thêm gói.
- **Lý do**: lưới đều cho phép so mật độ giữa xã to và xã nhỏ; tính ở máy chủ giữ trình duyệt nhẹ và áp được phạm vi trước khi gom.
- **Loại**: bản đồ nhiệt mật độ điểm (che mất ranh, khó đếm); tô theo xã (đã có ở lớp xã, không cho thấy cụm trong xã lớn); vẽ ô ở
  trình duyệt (phải gửi mọi điểm về trình duyệt, thêm gói).

## R-05 Quy tắc quá tải có ngưỡng thả

- **Quyết định**: với mỗi xã, `p1_unassigned` = số P1 đang mở có trạng thái khác `ASSIGNED`, `EN_ROUTE`, `RESOLVED`, `REJECTED`
  (gồm `ESCALATED`); `p1_open` = số P1 đang mở. Đánh dấu khi `p1_unassigned ≥ 3` và `p1_unassigned / p1_open ≥ 0,5` `[Mục tiêu]`. Bỏ
  dấu khi điều kiện sai liên tục 5 phút `[Mục tiêu]`. Tính lại mỗi khi một sự vụ của xã đổi trạng thái hoặc mức, và một đồng hồ quét
  10 giây `[Mục tiêu]` xét ngưỡng thả. Mỗi lần đổi dấu ghi một `PROVINCE:OVERLOAD_FLAG` và phát `province.overload`.
- **Lý do**: ngưỡng số lượng tối thiểu tránh một xã có 1/1 P1 bị coi là quá tải; ngưỡng thả tránh nhấp nháy khi số liệu dao động quanh
  ngưỡng. Tính theo sự kiện đáp ứng ≤ 30 giây với dư nhiều.
- **Loại**: chỉ dùng tỷ lệ (xã ít sự vụ nhấp nháy); dùng điểm do mô hình học (không tất định, trái AG2).

## R-06 Sự vụ liên xã và hàng chưa rõ xã

- **Quyết định**: sự vụ là "liên xã" khi các tin gốc của nó (sau gộp trùng của F09) mang mã xã ứng viên của từ hai xã trở lên; sự vụ
  vẫn thuộc xã của vị trí đã chốt. Sự vụ có độ phân giải vị trí chỉ tới tỉnh vào hàng "chưa rõ xã" của tỉnh; bước định vị của F08 trả
  thêm danh sách xã ứng viên (ví dụ tên huyện cũ "Tây Hòa" → các xã mới thuộc huyện cũ). Cán bộ tỉnh chọn một xã trong danh sách;
  `PROVINCE:OWNER_SET` ghi người chọn và các xã ứng viên.
- **Lý do**: sau sắp xếp hành chính, tin dùng tên huyện cũ rất thường gặp; phạm vi theo xã làm sự vụ không có xã biến mất khỏi mọi bàn
  trực xã. Tỉnh là cấp duy nhất thấy được sự vụ đó.
- **Loại**: hệ thống tự chọn xã gần tâm nhất (đoán sai thì sự vụ nằm ở bàn trực của xã không liên quan, không ai thấy là sai).

## R-07 Đề nghị hỗ trợ sinh từ thao tác leo thang

- **Quyết định**: khi chuyển `TRIAGED → ESCALATED` do chỉ huy xã thực hiện qua điểm leo thang của F14 thành công, cùng giao dịch tạo
  một `SupportRequest(status="cho")` gắn tỉnh cha của xã. Vòng đời ở data-model.md mục 5. Lệnh trả về hàng chờ xã của F13 đóng đề nghị
  với `xa_rut_lai` và hủy phương án của tỉnh đang chờ cho sự vụ đó. Bàn trực xã nhận trạng thái qua sự kiện `support.status` đã lọc theo
  phạm vi. Đề nghị chưa nhận quá 5 phút `[Mục tiêu]` sinh `province.support_alert` một lần.
- **Lý do**: không có thao tác thứ hai cho người chỉ huy xã giữa lúc bận; một đề nghị luôn khớp đúng một lần leo thang.
- **Loại**: đọc thẳng danh sách sự vụ `ESCALATED` (không có "tỉnh đã nhận", không có lý do trả lại, không biết ai đang xử lý).

## R-08 Tỉnh điều đội bằng bộ giải và cổng duyệt của F14

- **Quyết định**: `POST /api/province/dispatch/propose` gọi hàm thuần của bộ giải F14 với tập sự vụ = sự vụ có đề nghị ở `tinh_da_nhan`
  thuộc tỉnh, cộng (trong lúc tiếp quản) sự vụ đã xếp ưu tiên của xã bị tiếp quản; tập đội = đội của tỉnh đang rảnh, cộng đội của xã
  bị tiếp quản cho riêng sự vụ của xã đó. Phương án ở `DE_XUAT` đi qua điểm dừng duyệt của đồ thị điều động như cấp xã. Luật phạm vi
  điều động mới (số do chủ F18 cấp) chặn khi người duyệt không có phạm vi chứa xã của sự vụ, khi đội của xã được giao mà không có tiếp
  quản hiệu lực, hoặc khi người duyệt không phải `chi_huy_tinh` với đội của tỉnh.
- **Lý do**: tiêu chí 4 của danh mục đòi "đi qua solver và cổng duyệt như cấp xã"; dùng lại một đường duy nhất giữ I1, AG3 và nhật ký
  điều động như cũ.
- **Loại**: bộ giải riêng cho tỉnh (hai cách tính thời gian tới, hai bộ kiểm thử); cho cán bộ tỉnh chọn đội bằng tay không qua bộ giải
  (trái AG2).

## R-09 Trạng thái kết nối của xã

- **Quyết định**: giao diện `CommuneLinkSource` phát `Heartbeat(commune_code, node_id, seq, sent_at)`. Bản thật đọc nhịp của nút biên
  F34; bản mô phỏng phát nhịp theo kịch bản và bật tắt được từng xã, ghi "mô phỏng". Trình theo dõi: nhịp mỗi 30 giây `[Mục tiêu]`; lỡ
  1–2 nhịp là `chap_chon`; lỡ 3 nhịp liên tiếp là `mat_ket_noi` (cùng luật F19); về `ket_noi` sau 3 nhịp đúng hạn liên tiếp. Mỗi lần
  đổi trạng thái phát `province.link`.
- **Lý do**: tỉnh không đoán được xã mất kết nối từ việc không có sự vụ mới; chỉ nhịp của nút biên cho biết. Chung luật với F19 để bàn
  trực xã và màn tỉnh không nói hai điều khác nhau.
- **Loại**: suy từ phiên trình duyệt của bàn trực xã (xã dùng bàn trực trên nút biên khi OFFLINE, không qua hệ thống chung).

## R-10 Tiếp quản: một tiếp quản hiệu lực mỗi xã, không tự kết thúc

- **Quyết định**: bắt đầu bằng cập nhật có điều kiện: chỉ khi xã ở `mat_ket_noi` và chưa có tiếp quản hiệu lực (ràng buộc duy nhất
  `(commune_code) WHERE ended_at IS NULL`); lý do từ 10 ký tự. Trong lúc tiếp quản, kiểm quyền coi `truc_tinh` như `truc_xa` và
  `chi_huy_tinh` như `chi_huy` cho riêng sự vụ và đội của xã đó; mọi bản ghi của các thao tác này mang `takeover_id`. Kết thúc chỉ
  bằng thao tác của người: chỉ huy xã (khi xã đã `ket_noi`) hoặc chỉ huy tỉnh. Màn tỉnh cảnh báo khi xã đã có kết nối mà tiếp quản
  còn hiệu lực quá 15 phút `[Mục tiêu]`.
- **Lý do**: đề án mục 4.4 quy tắc 2 cho tỉnh giao đội của xã chỉ sau thao tác "tiếp quản" có ghi nhật ký; tự trả quyền theo đường
  truyền làm quyền đổi qua lại trong lúc mạng chập chờn.
- **Loại**: tự tiếp quản khi xã mất kết nối quá N phút (máy tự giành quyền chỉ huy, trái nguyên tắc I); tự trả quyền khi có kết nối.

## R-11 Xung đột khi xã có kết nối lại

- **Quyết định**: mọi sự kiện giao đội do tỉnh tạo trong lúc tiếp quản mang `takeover_id` và nguồn `tinh`. Khi nút biên đồng bộ lại,
  bộ hợp nhất của F34 so sự kiện theo đội và khung thời gian; một đội được giao hai sự vụ trùng giờ từ hai nguồn là một mục trong hàng
  xung đột của F34 cho người xử lý. F33 không viết bộ hợp nhất.
- **Lý do**: đề án mục 4.4 quy tắc 3: hệ thống không tự chọn bên thắng. Một bộ hợp nhất duy nhất ở F34 cho mọi loại xung đột.
- **Loại**: ưu tiên quyết định của tỉnh (người ở hiện trường xã có thể biết điều tỉnh không biết); ưu tiên quyết định sau cùng theo
  đồng hồ (đồng hồ hai nơi lệch nhau khi mất kết nối).

## R-12 What-if trên ảnh chụp bất biến

- **Quyết định**: ảnh chụp gồm bản sao sâu của sự vụ đang mở, đội, lớp đường bị cắt và lớp ngập ở thời điểm bấm, cùng mã băm SHA-256
  của trạng thái chuẩn hóa. Ba loại câu hỏi: `doi_rut` (bỏ đội khỏi tập đội); `muc_nuoc` (tính vùng ngập ở mực nước mới bằng phép tính
  của F40, suy ra đường bị cắt thêm); `dong_tuyen` (vùng đóng gửi bộ định tuyến tránh vùng của F23 để có ma trận thời gian mới). Mỗi
  loại gọi hàm thuần của bộ giải F14 trên ảnh chụp đã đổi, so với phương án gốc tính trên cùng ảnh chụp. Kết quả là `SimulatedPlan`,
  một kiểu khác `DispatchPlan`, không có trường duyệt. Chạy ở tiến trình nền, hạn 60 giây `[Mục tiêu]`, hủy được; lần chạy lưu ở bảng
  `whatif_run`, không ghi nhật ký quyết định. Khi trạng thái thật đổi (mã băm khác) kết quả mang `stale=True`.
- **Lý do**: tiêu chí 5 của danh mục đòi không trạng thái thật nào đổi; một kiểu riêng không có trường duyệt làm việc "duyệt nhầm phương
  án mô phỏng" không biểu diễn được.
- **Loại**: chạy bộ giải trên kho thật rồi hoàn tác (một lỗi giữa chừng là đổi dữ liệu thật); ước lượng đóng tuyến bằng đường chim bay
  khi không có bộ định tuyến (kết quả sai mà trông như thật; AC-F33-26 tắt câu hỏi đó).

## R-13 Bàn giao ca soạn từ một ảnh chụp đọc

- **Quyết định**: mọi mục của bản bàn giao đọc trong một ảnh chụp (một giao dịch chỉ đọc), theo thứ tự cố định của AC-F33-28; nội dung
  là bảng và danh sách theo mẫu, không có đoạn văn tự do. Mã băm SHA-256 của nội dung chuẩn hóa ghi trong `PROVINCE:SHIFT_HANDOVER` khi
  người nhận ca bấm "Đã nhận ca". Chưa ai nhận sau 15 phút `[Mục tiêu]` thì phát `province.handover_reminder`.
- **Lý do**: số liệu phải khớp đúng một thời điểm; mã băm chứng minh người nhận đã nhận đúng bản đó.
- **Loại**: tóm tắt bằng mô hình ngôn ngữ (có thể bỏ sót hay bịa đúng việc quan trọng nhất; spec cấm).

## R-14 Bản tổng quan quốc gia: danh sách cho phép, trường cấm, quét giá trị

- **Quyết định**: ba lớp. (1) `NationalOverview` là mô hình danh sách cho phép, `extra="forbid"`, chỉ có số đếm, mã và tên đơn vị. (2)
  Danh sách trường cấm `data/reference/national_forbidden_fields.txt` (số điện thoại, tên người, địa chỉ, tọa độ, mã sự vụ, mã phiếu,
  văn bản tin, …) kiểm trên khóa của tệp xuất. (3) Quét mọi giá trị chữ bằng bộ nhận dạng dữ liệu cá nhân của `backend/src/cuunan/nlp/`
  (dáng số điện thoại, thư điện tử, mã phiếu, cặp tọa độ). Lớp 2 và 3 là luật xuất tổng quan mới (số do chủ F18 cấp) chạy trước khi xuất,
  sau khi chỉ huy tỉnh duyệt. Xuất ra JSON và CSV; gửi qua bộ nối của F36 khi có.
- **Lý do**: tiêu chí 6 của danh mục đòi kiểm bằng danh sách trường cấm; danh sách cho phép chặn trường lạ ngay từ lúc dựng, quét giá
  trị chặn dữ liệu cá nhân lọt vào trường hợp lệ (ví dụ tên đơn vị bị nhập sai).
- **Loại**: chỉ danh sách trường cấm (trường mới chưa có trong danh sách sẽ lọt); ẩn danh hóa dữ liệu sự vụ rồi gửi (vẫn là dữ liệu từng
  sự vụ, cấp quốc gia không cần).

## R-15 Hiệu năng màn tỉnh

- **Quyết định**: mọi số liệu tổng hợp tính ở máy chủ; sự kiện trực tiếp của màn tỉnh gộp mỗi 2 giây `[Mục tiêu]`; khi thu nhỏ, bản đồ
  chỉ vẽ lớp xã và lớp ô, từng sự vụ chỉ hiện khi phóng tới cấp xã; danh sách dài phân trang. Kiểm tải với 100 xã và 5.000 sự vụ mở.
- **Lý do**: một tỉnh thí điểm có khoảng một trăm xã; một đêm lũ có thể có hàng nghìn sự vụ mở. Vẽ 5.000 điểm cùng lúc làm máy của
  trung tâm tỉnh chậm đúng lúc cần.
- **Loại**: gửi mọi sự vụ về trình duyệt rồi lọc ở đó (chậm, và lộ dữ liệu ra ngoài phạm vi nếu lọc sai).

## R-16 Giấy phép và phụ thuộc

- `backend/`: thêm `h3` 4.5.1 (Apache-2.0) cho ô lục giác. Gọi bộ giải của F14, bộ định tuyến của F23 và phép tính mực nước của F40 qua
  mã đã có.
- `web/`: không thêm gói; bản đồ dùng thư viện bản đồ và thành phần đã có của F12, F41.

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Người trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Danh sách đội của tỉnh thí điểm: loại, sức chứa, nơi đóng quân, ai điều | Vai A | Danh sách tổng hợp trong bản mô phỏng; đội thật nạp ở T001 |
| Q2 | Quy chế tiếp quản: ai là chỉ huy tỉnh, lý do nào chấp nhận, báo xã bằng kênh nào | Vai A, ban chỉ huy tỉnh | Như mục Clarifications của spec; chỉ bật trên tỉnh thật khi quy chế được ký |
| Q3 | Thêm vai `truc_tinh`, `chi_huy_tinh`, `tong_hop_quoc_gia` và phạm vi cấp tỉnh vào F26 | Chủ F26 (Hiếu Ngô) | Chưa có thì T019 chờ; màn tỉnh chỉ chạy trên bản mô phỏng với danh tính demo; T012 giữ đỏ ở các dòng của vai tỉnh |
| Q4 | Tập vai chỉ huy của I1 và POL-004 gồm `chi_huy_tinh` | Chủ F01, F18 (Minh Ngô) | Chưa có thì T051 chờ; chỉ huy tỉnh không duyệt được; T043, T046 giữ đỏ ở bước duyệt, tỉnh chỉ xem |
| Q5 | Văn phòng thường trực cần trường nào trong bản tổng quan, bao lâu một lần | Vai A | Số đếm như spec; xuất khi chỉ huy tỉnh bấm |
| Q6 | Ngưỡng quá tải của tỉnh thí điểm | Ban chỉ huy tỉnh | Từ 3 P1 chưa có đội và tỷ lệ từ 50% `[Mục tiêu]` |
| Q7 | Định dạng nhịp và hàng xung đột của nút biên | Chủ F34 (GĐ2+, chưa có spec) | Hợp đồng ở contracts/commune-link.md; spec F34 làm theo |
