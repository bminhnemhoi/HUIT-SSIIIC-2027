# Nghiên cứu (Phase 0): F12 — Bàn trực xã: hàng đợi, bản đồ và bảng bằng chứng

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Đối chiếu mã**: commit `f79e2cc` (đọc mã, không chạy bộ kiểm thử vì máy thiếu bộ nhớ)

Mỗi mục có câu hỏi, quyết định, lý do và phương án đã loại. Các câu hỏi cần trưởng nhóm chốt có giả định mặc định ở
spec mục "Giả định" và không chặn GĐ0.

## R1. Bàn trực nối lại thế nào khi máy chủ khởi động lại?

- **Hiện trạng**: giao diện giữ `lastSeq` và chỉ tăng (`web/src/lib/events.tsx:41`, `track`). Khi mất kết nối, giao
  diện nối lại sau 3 giây với `since=lastSeq` (`events.tsx:129-136`). Máy chủ mới có `_seq` bắt đầu từ 0
  (`backend/src/cuunan/store/memory.py:35`) và `events_since(since)` chỉ trả sự kiện có số lớn hơn `since`
  (`memory.py:45-47`). Kết quả là bàn trực báo "Cập nhật trực tiếp" mà không nhận gì cho tới khi máy chủ mới có hơn
  `lastSeq` sự kiện. Màn Diễn tập lại hướng dẫn khởi động lại máy chủ (`web/src/components/console/replay-view.tsx:167`).
- **Quyết định GĐ0**:
  - máy chủ: `events_since` trả từ đầu khi `since > last_seq`;
  - giao diện: khi luồng mở lại (`onopen` không phải lần đầu) thì `invalidateQueries()` cho mọi truy vấn;
  - `lastSeq` lấy theo số máy chủ gửi, kể cả khi nhỏ hơn số đã thấy;
  - nhãn "Cập nhật trực tiếp" chỉ hiện khi luồng đang mở.
- **Quyết định GĐ1**: thêm mã phiên máy chủ (`boot_id`, sinh mỗi lần khởi động) và sự kiện `hello` đầu mỗi kết nối
  (mã phiên, số cuối). Giao diện so mã phiên để biết phải đồng bộ lại. Kết nối đầu bắt đầu từ số cuối, không phát lại
  tới 5000 sự kiện.
- **Lý do**: bản GĐ0 tốn khoảng 1h, đủ cho demo. Việc làm mới mọi truy vấn khi nối lại xử lý cả trường hợp máy chủ mới
  đã vượt `lastSeq` trước khi giao diện kịp nối.
- **Đã loại**: (a) lưu `_seq` qua lần khởi động: kho đang ở bộ nhớ, lưu bền là việc của F03 GĐ1; (b) tải lại trang khi
  mất luồng: mất bộ lọc và sự vụ đang chọn.

## R2. Đo trễ "≤ 2 giây" của AC-F12-01 ra sao?

- **Quyết định**: Playwright với máy chủ thật trên laptop demo, OFFLINE, trích xuất bằng quy tắc. Mốc bắt đầu là lúc
  `POST /api/messages` trả về (máy chủ đã ghi). Mốc kết thúc là lúc mã phiếu của sự vụ hiện trong hàng đợi. Chạy 10
  lần; đạt khi ít nhất 9 lần ≤ 2 giây và không lần nào quá 5 giây.
- **Lý do**: đúng điều kiện demo. Lần đo phía máy chủ trước đây (0,47–0,52 giây tới lúc có sự kiện) chưa gồm thời gian
  giao diện vẽ lại.
- **Đã loại**: đo trong CI. Máy CI không giống laptop demo, và kiểm thử trình duyệt chưa chạy trong CI (T055 ở GĐ1).

## R3. Thứ tự hàng đợi sau khi nhận cập nhật trực tiếp

- **Hiện trạng**: sự vụ mới được nối vào cuối danh sách đã lưu (`events.tsx:87`), và danh sách được tải lại sau 0,4
  giây (`events.tsx:49-57`). Máy chủ trả danh sách đã xếp theo `sort_key`.
- **Quyết định**: GĐ0 giữ cơ chế này. Thứ tự đúng trở lại trong dưới 1 giây, nằm trong ngưỡng của AC-F12-01; kiểm thử
  T011 khóa khóa xếp ở máy chủ. GĐ1 (T023) sắp lại ngay ở giao diện bằng cùng khóa (hạng mức, rồi `-urgency`, rồi thứ
  tự tạo).
- **Đã loại**: chép khóa xếp sang giao diện ngay ở GĐ0. Khóa xếp có hai nơi giữ, dễ lệch, mà giám khảo khó thấy lợi ích
  trong 0,4 giây.

## R4. Gom cụm sự vụ trên bản đồ

- **Quyết định**:
  - nguồn GeoJSON `incidents` đặt `cluster: true`, `clusterRadius` 40, `clusterMaxZoom` 15;
  - `clusterProperties` tính `minRank` là hạng mức nhỏ nhất (P1 0, chờ duyệt 1, P2 2, P3 3, chưa xếp 4) để tô màu cụm
    theo mức cao nhất;
  - lớp vòng tròn cụm có số đếm `point_count`;
  - bấm cụm thì gọi `getClusterExpansionZoom`. Nếu mức đó vượt `clusterMaxZoom` (các sự vụ trùng một điểm, như 9 sự vụ
    ở tâm xã của S1) thì gọi `getClusterLeaves` và mở danh sách mã phiếu để chọn.
- **Lý do**: có sẵn trong MapLibre GL, không thêm gói. Trường hợp trùng điểm là trường hợp phổ biến nhất trong dữ liệu
  hiện tại, vì tọa độ dưới cấp xã đều là tâm xã.
- **Đã loại**: (a) lệch điểm ngẫu nhiên: tạo vị trí giả, trái AG8; (b) thư viện gom cụm riêng: thêm gói, trùng chức năng.

## R5. Khung nhìn và rủi ro chủ quyền

- **Quyết định**:
  - `maxBounds` bằng khung cả nước `VN_VIEW_BOUNDS`; `minZoom` đủ nhỏ để thấy trọn khung đó; nền chi tiết chỉ cắt và
    chỉ hiện trong `MAP_MAX_BOUNDS`; ngoài đó vẽ ranh tỉnh và hai quần đảo từ dữ liệu OCHA, Cục Thống kê;
  - bỏ khỏi kiểu nền mọi lớp có mã bắt đầu `boundaries`, cùng nhãn tên biển, địa danh đảo và nhãn quốc gia.
- **Lý do**: #13 mục 9 nêu nền bản đồ mở có thể hiển thị sai chủ quyền Hoàng Sa, Trường Sa. Lùi ra cả nước mà thiếu hai
  quần đảo cũng là sai chủ quyền, nên hai quần đảo phải có hình và nhãn ở mọi mức phóng; dữ liệu ranh tỉnh là của ta
  nên không mang đường tranh chấp của nền nước ngoài.
- Đã đổi ngày 14/12/2026: trước đó khóa khung trong địa bàn cộng lề 0,3 độ; Lâm Tiến chốt mở cả nước.
- **Câu hỏi mở cho Vai A**: xác nhận pháp lý của nền dữ liệu mở cho buổi thi; phương án nền của dịch vụ bản đồ trong
  nước qua máy chủ ở ONLINE là bước tiếp theo của nhánh `feat/goong-geo`, không làm ở F12.

## R6. Cỡ vòng bất định

- **Hiện trạng**: giao diện dùng bảng cố định theo độ phân giải (`web/src/lib/vocab.ts:98-104`: `so_nha` 0,2 km,
  `thon_to` 1 km, `xa` 3 km) và chỉ vẽ vòng cho `thon_to`, `xa` (`web/src/components/map/geo.ts:38`). Tuy vậy tọa độ của
  `so_nha` và `thon_to` vẫn là tâm xã (`backend/src/cuunan/geo/locate.py:61-72`), nên vòng 0,2 km quanh tâm xã nói sai
  độ chính xác.
- **Quyết định**: GĐ0 (T034): mọi độ phân giải dưới `toa_do` (`so_nha`, `thon_to`, `xa`) có vòng 3 km và chú thích "vị
  trí ước lượng theo tâm xã"; `toa_do` giữ 0,1 km. Máy chủ tính `uncertainty_m` theo nguồn tọa độ ở F08 (T016, T017,
  GĐ0); GĐ1 (T029, T036) bàn trực kiểm trường đó và vẽ theo nó, giao diện bỏ bảng của mình. Khi F08 hoặc nhánh tích hợp bản đồ cho tọa độ thật dưới cấp xã, chỉ cần
  sửa ở máy chủ.
- **Đổi ngày 15/12/2026** (Claude chốt, Lâm Tiến giao quyền): vòng trên bản đồ vẽ đúng `uncertainty_m` máy chủ gửi; máy
  chủ tính cỡ từng xã theo diện tích (`backend/src/cuunan/geo/area.py`, `OperatingArea.radius_of`), ghim của người trực
  30 m, tọa độ trong tin 50 m, Plus Code nửa đường chéo ô tối thiểu 15 m. Lý do: máy chủ đã có diện tích từng xã, vòng
  3 km nhỏ hơn thực tế ở Hòa Thịnh (7119 m) nên dễ làm người trực tin vị trí chính xác hơn thật; bảng cố định chỉ còn là
  dự phòng khi máy chủ không gửi.
- **Đã loại**: giữ bảng theo độ phân giải. Bảng này đúng về nhãn nhưng sai về vị trí, trái AG8.

## R7. Đưa nguyên văn tin lên bảng bằng chứng

- **Quyết định**: `incident_view(detail=True)` nhận thêm bảng tra `report_id → text` từ `store.messages` (khóa tin là
  `msg_id`, `backend/src/cuunan/extraction/service.py:120`). Văn bản đã được che số ở cổng tiếp nhận
  (`backend/src/cuunan/nlp/normalize.py:131-139`). Chỉ chi tiết sự vụ có văn bản; danh sách và SSE không có.
- **Lý do**: tiêu chí AC-F12-04 đòi "tin gốc". Giữ văn bản ngoài danh sách và luồng làm giảm chỗ dữ liệu cá nhân đi qua.
- **Giới hạn**: họ tên, số máy bàn và địa chỉ nhà trong văn bản chưa được che (cổng tiếp nhận chỉ che số di động; che số
  máy bàn là việc GĐ1 của F06, che họ tên thuộc F06 và F18). Kịch bản S1 không có số máy bàn. Văn bản chỉ hiện cho `truc_xa`, `chi_huy`
  sau khi F26 có phạm vi vai trò.
- **Đã loại**: trả văn bản thô chưa che từ kho dữ liệu cá nhân. Văn bản thô không bao giờ rời kho đó.

## R8. Bộ đếm "tin vào · sự vụ"

- **Quyết định**: `/health` thêm `messages = len(store.messages)`. Số sự vụ và số đang mở đếm từ danh sách sự vụ đã có ở
  giao diện. `/health` đã được hỏi lại mỗi 5 giây (`web/src/lib/api/queries.ts:52`), và mỗi sự kiện `incident.upserted`
  làm mới nó.
- **Đã loại**: điểm đọc riêng cho bộ đếm, vì thêm một truy vấn nữa mà không thêm thông tin.

## R9. Kiểm thử trình duyệt: máy chủ thật hay giả lập?

- **Quyết định**: GĐ0 dùng máy chủ thật (như `web/e2e/smoke.spec.ts`), tự bỏ qua khi máy chủ không chạy. GĐ1 dựng máy
  chủ giả lập trong `web/e2e/fixtures/console.ts`:
  - `page.route` trả dữ liệu tổng hợp cho `/health`, `/api/meta`, `/api/incidents`, `/api/teams`,
    `/api/reference/flood-zones`;
  - `page.addInitScript` thay `EventSource` bằng luồng giả do kiểm thử phát sự kiện, nhờ đó giả được khởi động lại,
    cảnh báo quá hạn và tọa độ ngoài địa bàn một cách tất định.
- **Lý do**: GĐ0 cần kiểm đúng điều kiện demo và ít thời gian dựng; GĐ1 cần chạy trong CI (T055).

## R10. Đọc trạng thái bản đồ trong kiểm thử

- **Quyết định**: khi `NEXT_PUBLIC_E2E=1`, `incident-map.tsx` gắn đối tượng bản đồ vào `window.__cuunanMap`. Kiểm thử
  dùng `getStyle().layers`, `querySourceFeatures`, `getBounds()`, `getZoom()` để kiểm lớp, cụm, khung nhìn.
- **Đã loại**: so ảnh chụp màn hình. Cách này dễ vỡ theo phông chữ và kích thước màn hình, và không đếm được đối tượng.

## R11. Hàng rà soát hộ (GĐ1, chờ quyết)

- **Quyết định**: mô-đun riêng `backend/src/cuunan/service/households.py`, đọc sổ hộ tổng hợp, không đi qua hàng đợi sự
  vụ. Xếp theo: không tự di chuyển, sống một mình, nhà một tầng, thời gian im lặng giảm dần. Trạng thái "Ở lại, an
  toàn" có hạn 6 giờ (mục tiêu, #13 mục 6.1) theo đồng hồ hệ thống; quá hạn thì thành "Mất liên lạc". Độ phủ là số hộ
  có trạng thái khác "Chưa rõ" và "Mất liên lạc" chia số hộ trong vùng ngập.
- **Lý do**: quy tắc "im lặng không được tính là an toàn" và "không tự sinh P1" ở #13 mục 6.1.
- **Đã loại**: biến hộ chưa rõ thành sự vụ P3. Cách này trộn hàng đợi, làm loãng P1 và trái quyết định của nhóm.

## R12. Thẻ chuyển giao (GĐ1)

- **Quyết định**: bảng luật cố định theo `Hazard` (`backend/src/cuunan/domain/enums.py:23-29`):
  - `cap_cuu_y_te`: trạm y tế xã; 115 khi cần xe hoặc chuyển viện;
  - `thieu_nhu_yeu_pham`: UBND xã, Mặt trận và đoàn thể;
  - `nuoc_dang`, `mac_ket`, `sat_lo`: đội cứu hộ của xã (không chuyển giao);
  - cháy, sập nhà (114) và an ninh (113): `Hazard` chưa có giá trị này. Thêm giá trị là việc của F07; tới lúc đó cán bộ
    chọn nơi nhận bằng tay từ danh mục.

  Thẻ hiện vị trí, số người, mức nguy hiểm, bằng chứng, độ tin cậy, kèm nút gọi (liên kết `tel:` mở trên điện thoại của
  cán bộ). Lệnh "Đã chuyển" là lệnh của F14, ghi một bản ghi `HANDOVER`, có khóa idempotency theo (sự vụ,
  nơi nhận).
- **Lý do**: #13 mục 6.5; hệ thống không gửi gì ra ngoài nên không cần điểm dừng chờ duyệt.
- **Đã loại**: gửi tự động tới tổng đài khẩn cấp. Việc này cần thỏa thuận liên thông (F36, GĐ2+) và là hành động có hậu
  quả.
