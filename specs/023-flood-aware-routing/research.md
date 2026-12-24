# Nghiên cứu (Phase 0): F23 — Định tuyến tránh đa giác ngập

**Ngày**: 2026-12-10 · **Đối chiếu mã**: commit `f79e2cc` · **Spec**: [spec.md](./spec.md)

Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Mục nào ghi "cần kiểm ở T004" là điều chưa được
xác nhận bằng chạy thử; không được trình bày như sự thật trước khi spike xong.

## R1. Bộ định tuyến tránh đa giác

- **Quyết định**: Valhalla (MIT) chạy như dịch vụ riêng trong `infra/` (profile `routing`), gọi qua HTTP bằng `httpx`
  đã có. Yêu cầu `/route` mang `exclude_polygons` là lớp chặn đường của phiên bản đang áp dụng.
- **Lý do**: ADR-0004 đã chọn cho GĐ1. `exclude_polygons` nhận đa giác tùy ý lúc gửi yêu cầu, nên lớp chặn đổi thì
  không phải dựng lại đồ thị. Chạy cục bộ được, giấy phép dễ dãi, không nhúng vào mã `backend/`.
- **Phương án đã cân nhắc**:
  - OSRM: chỉ loại được lớp đường định nghĩa lúc tiền xử lý; muốn tránh đa giác mới phải dựng lại đồ thị (phút), không
    hợp với vùng chặn do người vẽ. Issue #13 mục 9 ghi "Valhalla hoặc OSRM"; plan chọn Valhalla vì lý do này.
  - GraphHopper (`areas` trong custom model, Apache-2.0): dự phòng nếu spike T004 cho thấy Valhalla không đáp ứng; thêm
    một thành phần Java.
  - openrouteservice (`avoid_polygons`): GPL-3.0, bị cấm (ADR-0007).
  - Dịch vụ bản đồ trực tuyến trong nước (Goong, đang làm — nhánh feat/goong-geo): không có tham số tránh vùng (ADR-0009
    trên nhánh đó ghi rõ), chỉ chạy ONLINE. Không dùng cho tránh ngập.

## R2. Ma trận thời gian có tránh đa giác

- **Quyết định**: thử `/sources_to_targets` với `exclude_polygons` ở spike T004. Nếu dịch vụ không áp dụng đa giác cho
  ma trận, tính từng cặp bằng `/route` nhưng chỉ cho các ô bộ giải thực sự dùng (hàm `matrix_needs` của cổng ma trận,
  đang làm — nhánh feat/goong-geo). Với S1: tối đa 3 đội đường bộ × khoảng 60 sự vụ, cộng sự vụ → sự vụ cho chuyến nối
  tiếp, nên số lượt gọi cỡ vài nghìn; mỗi lượt cục bộ ≤ 2 giây [Mục tiêu], gọi song song có giới hạn.
- **Lý do**: ADR-0004 ghi `exclude_polygons` "mới xác nhận qua mã nguồn, chưa đối chiếu tài liệu"; không được giả định
  nó áp dụng cho ma trận. Cách tính từng cặp chậm hơn nhưng chắc đúng.
- **Phương án đã cân nhắc**: dựng lại đồ thị mỗi khi lớp chặn đổi (chậm, mất vùng chặn do người vẽ); dùng ma trận
  không tránh rồi phạt cặp có đường thẳng cắt vùng ngập (sai với đường vòng thật; chỉ dùng làm dự phòng, R6).
- **Cần kiểm ở T004**: ma trận có tôn trọng `exclude_polygons` không; thời gian cho 3 × 60 ô.

## R3. Sự vụ hoặc căn cứ nằm trong đa giác bị loại

- **Quyết định**: không để bộ định tuyến tự xử lý. `geo/closures.py` tự tính **điểm tiếp cận**: giao điểm đầu tiên
  của đoạn thẳng từ căn cứ đội tới sự vụ với biên đa giác chứa sự vụ, lùi ra ngoài 30 m [Mục tiêu]. Tuyến đường bộ đi
  tới điểm đó; lệnh có `access_point_only = true`; thời gian chỉ tính chặng đường bộ. Căn cứ đội đường bộ nằm trong
  đa giác thì mọi cặp của đội là "không tới được bằng đường bộ".
- **Lý do**: hành vi bám đường của bộ định tuyến khi điểm nằm trong vùng bị loại chưa được xác nhận (có thể báo lỗi
  không tìm thấy cạnh, có thể bám sang cạnh xa). Tự tính thì tất định và kiểm được. Với lớp tổng hợp của S1, 44/59 sự
  vụ nằm trong vùng ngập, nên đây là đường đi chính.
- **Phương án đã cân nhắc**: để bộ định tuyến bám cạnh gần nhất ngoài vùng (không kiểm được khoảng cách bám); tính
  chặng trong vùng ngập như đi xe (sai, nguy hiểm).
- **Cần kiểm ở T004**: phản hồi của dịch vụ khi điểm đầu hoặc cuối nằm trong `exclude_polygons`.

## R4. `closures_snapshot` và phiên bản lớp chặn

- **Quyết định**: `closures_snapshot = "<layer_id>@<content_hash[:12]>"` khi áp dụng; `content_hash = sha256` của JSON
  chuẩn hóa (đa giác sắp theo `closure_id`, tọa độ làm tròn 6 chữ số, kèm `source` và `depth_class`). Khi không áp dụng:
  chuỗi bắt đầu bằng `chưa áp dụng vùng ngập` rồi tới lý do (`chưa có bộ định tuyến`, `bộ định tuyến không trả lời`,
  `lớp chặn rỗng`). Ghi chú nguồn thời gian nằm ở trường `travel_time_source` mà F14 thêm ở GĐ1 (data-model của F14
  đã dành `closures_snapshot` cho phiên bản lớp ngập của F23). F23 không nối hai thứ vào một chuỗi; T015 chờ trường
  của F14. Chuỗi `closures_text()` của nhánh feat/goong-geo (nối bằng ` · `) chỉ còn dùng khi `CUUNAN_ROUTER=none`.
- **Lý do**: `FloodLayer.version` hiện là `f"{path.name}:{len(zones)}"` (`backend/src/cuunan/geo/coords.py:90`), nên
  sửa một đỉnh mà giữ số đa giác thì phiên bản không đổi; trái AC-F23-02. Chú thích của trường
  (`backend/src/cuunan/domain/models.py:266`) nói đây là "phiên bản lớp đường ngập đã dùng", nhưng mã hiện gán ghi chú
  ma trận vào (`backend/src/cuunan/dispatch/solver.py:25,61,130,161`).
- **Phương án đã cân nhắc**: thời điểm sửa đổi tệp (không tất định, đổi khi chép tệp); số thứ tự tăng dần (không chứng
  minh được nội dung).

## R5. Nơi lưu hình học tuyến

- **Quyết định**: `Assignment.route_ref` là mã tham chiếu `route:<plan_id>:<incident_id>:<team_id>`. Hình học nằm
  trong kho tuyến (`MemoryStore.routes`), phục vụ qua `GET /api/dispatch/{plan_id}/routes` cho vai trò bàn trực. Bản ghi
  `PLAN:DE_XUAT` chỉ mang `route_ref` và `geometry_hash`.
- **Lý do**: hiến pháp nguyên tắc VI cấm dữ liệu cá nhân thô trong nhật ký. Nhật ký hiện ghi nguyên lệnh
  (`backend/src/cuunan/service/center.py:635`); nếu `route_ref` chứa hình học như chú thích ở
  `backend/src/cuunan/domain/models.py:256` gợi ý, tọa độ người bị nạn sẽ vào nhật ký.
- **Phương án đã cân nhắc**: nhét hình học vào `route_ref` (vi phạm nguyên tắc VI, làm phình nhật ký).

## R6. Dự phòng bằng phép giao hình học

- **Quyết định**: viết bằng thư viện chuẩn trong `geo/closures.py`: chiếu phẳng cục bộ (equirectangular quanh tâm
  tỉnh), giao đoạn–đoạn cho mọi cạnh, điểm trong đa giác dùng lại `_in_polygon` của `geo/coords.py`, dung sai chạm mép
  5 m [Mục tiêu]. Dùng ở hai chỗ: kiểm lại mọi tuyến bộ định tuyến trả về trước khi nhận (FR-001), và gắn cờ
  `crosses_closure` cho đường thẳng khi bộ định tuyến vắng (FR-014).
- **Lý do**: không thêm phụ thuộc (CC-09); ở quy mô tỉnh, sai số chiếu phẳng nhỏ hơn dung sai. Phép kiểm độc lập với
  bộ định tuyến thì một lỗi của bộ định tuyến không lọt qua.
- **Phương án đã cân nhắc**: shapely (BSD-3, được phép nhưng thêm phụ thuộc nhị phân cho một phép giao); PostGIS
  `ST_Intersects` (chỉ có ở kho thí điểm, không có ở demo OFFLINE).

## R7. Ca nô

- **Quyết định**: GĐ1 dùng đường chim bay ở 12 km/h [Mục tiêu], không hệ số đường vòng, không gọi bộ định tuyến;
  `route_source = mat_nuoc`; hình học là đoạn thẳng. Không dùng lưới ô lục giác ở GĐ1.
- **Lý do**: AC-F23-03 cho phép đường chim bay. Lưới cần thêm thư viện và dữ liệu mặt nước; để GĐ2+.
- **Phương án đã cân nhắc**: giữ hệ số 1,4 như hiện nay (`backend/src/cuunan/dispatch/solver.py:22-31`; hệ số này mô
  phỏng đường vòng của đường bộ, không hợp cho mặt nước); lưới ô lục giác (thêm phụ thuộc).
- **Chờ quyết**: bỏ hệ số 1,4 cho ca nô làm đổi số của bài hồi quy S1 trên nhánh feat/goong-geo
  (`test_dispatch_baseline.py`). Cần chủ spec F14 đồng ý; nếu không, giữ 1,4 và ghi trong nhãn.

## R8. Nguồn thời gian trực tuyến (đang làm — nhánh feat/goong-geo)

- **Quyết định**: khi lớp chặn có đa giác giao vùng hoạt động, `GoongMatrix` không được chọn cho đội đường bộ; dùng
  nguồn tránh ngập cục bộ, hoặc dự phòng R6 nếu nguồn đó vắng. Khi lớp chặn rỗng, nhánh tích hợp giữ cách làm của nó và
  nhãn vẫn ghi "chưa tính vùng ngập".
- **Lý do**: thời gian trực tuyến là thời gian đường bình thường, không biết vùng ngập (ADR-0009 trên nhánh đó). Dùng
  nó khi đang có vùng ngập là trình bày sai.

## R9. Phương pháp so sánh với luật "đội gần nhất"

- **Quyết định**: trên mỗi kịch bản đường ngập mẫu, chạy hai phương án: (a) bộ giải với thời gian tránh ngập; (b) luật
  "đội gần nhất còn chỗ" chọn đội theo đường chim bay (như `_solve_greedy` hiện nay). **Thời gian tiếp cận** của mỗi sự
  vụ được phục vụ, ở cả hai phương án, đo trên tuyến tránh ngập của đúng đội được chọn, vì đó là thời gian đội thật sự
  mất. Cặp không tới được tính riêng ("không tới được") và không bỏ khỏi báo cáo. Báo cáo: p95 trên sự vụ tới được,
  số sự vụ không tới được, p95 khi coi sự vụ không tới được bằng trần 240 phút [Mục tiêu], khoảng tin cậy bootstrap 95%
  nếu đủ ca.
- **Lý do**: nếu đo phương án (b) bằng chính ước lượng đường chim bay của nó thì so sánh thiên lệch. Issue #13 mục 8:
  số đo phải ghi rõ tập nào.
- **Phương án đã cân nhắc**: so tổng thời gian (che mất đuôi phân phối); chỉ so ca tới được (giấu đúng lỗi mà F23 muốn
  sửa).

## R10. Dữ liệu đường và dựng đồ thị

- **Quyết định**: bản trích Việt Nam của Geofabrik (dữ liệu OSM, ODbL 1.0), cắt theo khung của nền bản đồ
  `108.6,12.6,109.5,13.8` (`web/scripts/fetch-tiles.mjs:32`), dựng ô định tuyến bằng công cụ dựng của Valhalla trong
  container. Ô dựng xong để ở `infra/routing/tiles/` (bị `.gitignore` loại), chép sang USB cùng nền bản đồ. Ghi công
  OSM trên bàn trực đã có (F12).
- **Lý do**: chạy OFFLINE (AG7); cùng vùng với nền bản đồ.
- **Cần kiểm ở T004**: bộ nhớ khi chạy, thời gian dựng, dung lượng ô [Mục tiêu: ≤ 1 GB RAM khi chạy].
- **Lưu ý giấy phép**: ô định tuyến là cơ sở dữ liệu phái sinh của OSM; nếu phát hành công khai thì theo ODbL (ghi
  công, chia sẻ tương tự). Không nằm trong `backend/` hay `web/`, nên không vướng chính sách mã (ADR-0007).

## R11. Không giữ khóa kho khi gọi bộ định tuyến

- **Quyết định**: theo mẫu `PrefetchedMatrix` (đang làm — nhánh feat/goong-geo): chụp đội, sự vụ và lớp chặn dưới
  `store.lock`, gọi bộ định tuyến ngoài khóa, rồi giải và ghi dưới khóa. Nếu lớp chặn đổi giữa hai bước thì phương án
  vẫn dùng phiên bản đã chụp và mang cờ "lớp chặn đã đổi" (FR-004).
- **Lý do**: `propose_dispatch` hiện chạy luồng điều động trong `store.lock`
  (`backend/src/cuunan/service/center.py:603`); giữ khóa trong lúc chờ mạng là lỗi đã biết (F03, F07).

## R12. Phạm vi GĐ0

- **Quyết định**: GĐ0 không làm tuyến; chỉ có T001 (khai báo AI cho bản nháp), T002 (kiểm thử khóa lời nói thật của
  `closures_snapshot`, chạy được cả trên nhánh feat/goong-geo) và T003 (Vai A sửa lời trình bày).
- **Lý do**: xem phần làm rõ thứ nhất của spec. Giờ công Vai D trước 16:00 11/12 dành cho nền bản đồ (F12), một trong
  năm thứ không bao giờ cắt.

## R13. Thiết kế phép so sánh, chốt trước khi có số (T033 đến T036)

Mục này viết ngày 24/12/2026, trước khi lệnh so sánh chạy lần đầu trên bộ kịch bản. Commit chứa mục này đứng trước
commit chứa số đo. Sau khi có số, kịch bản, luật đối chứng và chỉ số không đổi. Nếu một kịch bản có lỗi phải sửa thì ghi ở
"Nhật ký thay đổi" cuối mục, kèm lý do và số trước khi sửa.

**Câu hỏi.** Trên cùng đội, cùng sự vụ, cùng vùng ngập, phương án của hệ thống có đưa đội tới nơi sớm hơn và tới được
nhiều nơi hơn luật "đội gần nhất theo đường thẳng" không? Phần hơn (hoặc kém) đến từ bộ giải hay từ tuyến tránh ngập?

**Dữ liệu.** Tất cả là dữ liệu tổng hợp, sinh một lần bằng `data/tools/build_routing_scenarios.py` (hạt giống 20261224):

- Mạng đường: lưới 8 × 8 nút xê dịch ngẫu nhiên, cách nhau khoảng 2,5 km; một con sông chảy ngang với ba cây cầu; bỏ khoảng
  15% số đoạn còn lại mà mạng vẫn liền. Đây không phải đường thật.
- Thư viện vùng chặn: ba khúc sông tràn bờ (mỗi khúc phủ một cầu), năm cánh đồng ngập, sáu đoạn đường đứt, và các vùng
  dựng riêng cho nhóm dựng tay. Không lấy từ lớp vùng ngập của S1.
- **Nhóm rút ngẫu nhiên**, 40 kịch bản: mỗi vùng chặn của thư viện có mặt với xác suất 0,4; 3 đến 5 đội xe và 1 đến 3
  ca nô ở nút đường (đội xe không đặt ở nút ngập); 4 đến 10 sự vụ, không nhiều hơn tổng số điểm các đội nhận được; sự vụ
  cách đường không quá 300 m; 40% là P1. Sự vụ trong vùng ngập: 70% cần đội đường thủy (nước dâng và mắc kẹt), 30%
  chỉ ghi mắc kẹt. **Số chính lấy từ nhóm này**, vì người viết không chọn được ca có lợi.
- **Nhóm dựng tay**, 13 kịch bản: mỗi kịch bản một tình huống có tên (đường chưa bị cắt, cầu gần nhất ngập, thôn bị cô lập
  không có ca nô, sự vụ trong vùng ngập, căn cứ đội bị ngập, chỉ có ca nô, nhiều sự vụ ít đội...). Nhóm này để xem hệ thống
  làm gì trong từng tình huống, không để tính số chung.

**Bốn cách chọn đội.** Mọi cách nhận cùng đội, sức chở, kỹ năng (bảng `dispatch_skills.json`), cùng giới hạn điểm: đội xe
một điểm, ca nô tối đa ba điểm, 15 phút ở mỗi điểm.

| Mã | Chọn đội | Biết gì về đường |
|---|---|---|
| A | Luật đội gần nhất | Đường thẳng × 1,4 chia tốc độ của từng loại phương tiện |
| B | Luật đội gần nhất | Tuyến tránh ngập |
| C | Bộ giải | Tuyến trên mạng đường, bỏ qua vùng ngập |
| D | Bộ giải (`plan_dispatch`) | Tuyến tránh ngập: đúng cách hệ thống chạy khi có bộ định tuyến |

A là luật đối chứng. Luật đội gần nhất xét P1 trước P2, U cao trước, và mỗi lần chọn đội còn chỗ sẽ tới sớm nhất theo
đường thẳng, có tính thời gian đội còn bận ở điểm trước. Đây là bản mạnh của luật: bản đơn giản hơn (chỉ nhìn khoảng cách,
không nhìn tốc độ và việc đang làm) có thể thua nhiều hơn, nên không dùng để khỏi thổi phồng phần hơn. So C với D cho phần do
tránh ngập. So B với D cho phần do bộ giải.

**Cách đo.** Mọi phương án được đo lại bằng cùng một thước, không dùng thời gian mà phương án tự ước lượng: đội xe đo trên
tuyến tránh ngập từ căn cứ của đúng đội được chọn; ca nô đo theo đường thẳng × 1,4 ở 12 km/h như bộ giải (R7), cộng thời
gian ở các điểm trước. Mỗi sự vụ rơi vào đúng một loại:

- *tới tận nơi*: có thời gian tới;
- *chỉ tới mép nước*: xe dừng ở mép vùng ngập, chặng cuối cần đường thủy (R3), chưa tới người bị nạn;
- *đội được giao không tới được*: không có đường khô từ căn cứ đội;
- *chưa giao đội nào*.

Sự vụ mà không đội nào trong kịch bản tới tận nơi được (không cách chọn nào đổi được) đếm riêng, không vào p95. Đây là chỗ
làm rõ thêm so với R9.

**Chỉ số.**

1. Số chính: p95 thời gian tới tận nơi, sự vụ chưa tới tận nơi tính trần 240 phút [Mục tiêu].
2. Số sự vụ tới tận nơi, và số của ba loại còn lại.
3. Trung bình có trần 240 phút, dùng để tách phần do bộ giải và phần do tránh ngập.
4. p95 và trung vị trên các sự vụ tới tận nơi. Số này nhẹ tay với cách chọn bỏ sót ca khó, nên luôn đi cùng số 2.
5. Danh sách mọi sự vụ mà D chậm hơn A hơn 0,5 phút hoặc không tới được trong khi A tới được.

Khoảng tin cậy 95% của chênh lệch D − A: lấy mẫu lại 2.000 lần theo kịch bản (sự vụ trong một kịch bản phụ thuộc nhau).
Chỉ nói "hơn" hay "kém" khi khoảng đó không chứa 0.

**Tham số giữ cố định.** Xe 20 km/h, ca nô 12 km/h, hệ số 1,4, 15 phút mỗi điểm: như `dispatch/solver.py`. Nhà cách đoạn
đường còn đi được quá 1.000 m, hoặc đường nối cắt vùng ngập, thì coi là không có đường. Ngưỡng này có thể làm lợi cho B
và D: ngưỡng càng nhỏ thì càng nhiều cặp bị coi là không tới được, và hai cách đó càng hay chuyển sang ca nô. Vì vậy chạy
thêm với 500 m và 2.000 m để xem kết luận có đổi không.

**Không trả lời được bằng phép đo này.** Đường thật, tốc độ thật trên đường ngập, ca nô phải chở bằng xe tới mép nước, vùng
ngập lan theo giờ, và người chỉ huy có theo phương án hay không. Số đo ở đây không phải hiệu quả ngoài thực địa; mục tiêu
ngoài thực địa vẫn mang nhãn [Mục tiêu].

**Nhật ký thay đổi.** Từ đây trở xuống viết sau khi đã có số. Kịch bản, luật đối chứng, chỉ số và số chính không đổi.

- 24/12/2026, sau lần chạy đầu: báo cáo thêm bảng "Xem thêm" (tách P1 với P2, và đếm sự vụ mà một đội không có lệnh nào tới
  được sớm hơn). Hai phép này nghĩ ra sau khi thấy số, nên không dùng để kết luận.
- 24/12/2026: phép kiểm tuyến cắt vùng ngập (`geo/closures.py`) được sửa cho nhanh (T038). Tuyến tránh ngập của 40 kịch bản
  rút ngẫu nhiên giống hệt trước khi sửa.
- 24/12/2026: chạy lại lệnh thì danh sách ca chậm hơn lệch một dòng. Nguyên nhân: với cùng đầu vào, VROOM trả về một trong
  hai phương án có cùng tổng chi phí. Giải 25 lần thì thấy ở năm kịch bản (R14, R22, R25, R28, R34); đặt một luồng (`nb_threads=1`) vẫn bị. Báo cáo nay giải lại mười lần và nêu tên kịch
  bản bị đổi. Chưa sửa bộ giải; việc này thuộc F14.
- 24/12/2026, sau các mục trên: bộ giải đổi sang mục tiêu theo giờ tới nơi và cho một phương án duy nhất (T044, F14 `research.md`
  quyết định 6). `eval/routing/BAO-CAO.md` được sinh lại ở commit 7059b0ca với bộ giải mới; các số ở mục "Kết quả" ngay dưới là của
  bộ giải cũ. Bộ giải mới được làm trên chính bộ kịch bản này, nên số mới của D trên bộ này không phải bằng chứng độc lập. So bộ
  giải mới với bộ giải cũ trên 60 kịch bản chưa xem: `eval/routing/BAO-CAO-GIO-TOI.md`. Số chính D trừ A vẫn **chưa kết luận
  được**: -77,8 phút (-112,0 tới 0,0).

**Kết quả ngày 24/12/2026** (dữ liệu tổng hợp, máy phát triển, commit dd621f7f, lệnh
`python -m cuunan.replay.routing_compare`; bảng đầy đủ ở `eval/routing/BAO-CAO.md`):

- Số chính **chưa kết luận được**: p95 có trần của D là 174,7 phút, của A là 240,0 phút, nhưng khoảng tin cậy của chênh lệch
  từ −105,1 tới 0,0 phút.
- Trung bình có trần: D 54,0 phút, A 68,5 phút; chênh −14,5 phút (−20,5 tới −9,0). Phần do tránh ngập −4,8 (−7,8 tới
  −2,1). Phần do bộ giải −8,0 (−12,5 tới −3,6).
- Tới tận nơi: D 252, A 240 trên 264 sự vụ.
- D chậm hơn A ở 55 trên 264 sự vụ, có cả P1. Báo cáo liệt kê từng ca.
- Giải lại 30 lần: p95, trung bình và số sự vụ tới tận nơi của D không đổi; trung vị có trần từ 32,1 tới 32,8 phút.

Ngưỡng nối nhà với đường (commit 57c142fc, thêm `--snap-m 500` và `--snap-m 2000`):

| Ngưỡng | p95 có trần, D − A | Trung bình có trần, D − A | Tới tận nơi, A và D |
|---|---|---|---|
| 500 m | −65,3 (−105,1 tới 0,0) | −14,5 (−20,5 tới −9,0) | 240 và 252 |
| 1.000 m | −65,3 (−105,1 tới 0,0) | −14,5 (−20,5 tới −9,0) | 240 và 252 |
| 2.000 m | −65,3 (−102,0 tới 0,0) | −12,9 (−18,5 tới −7,7) | 242 và 253 |

Kết luận về số chính không đổi theo ngưỡng.

Sau phase này không còn điểm cần làm rõ trong spec và plan; các điểm "cần kiểm ở T004" là việc đo, không phải câu
hỏi phạm vi.
