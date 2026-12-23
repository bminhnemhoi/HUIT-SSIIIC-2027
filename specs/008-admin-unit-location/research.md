# Nghiên cứu (Phase 0): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

**Đối chiếu mã**: commit `f79e2cc`, ngày 10/12/2026. Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc.
Số "thử trong phiên soạn spec" là kết quả gọi `locate()` trên 9 chuỗi tổng hợp bằng môi trường ảo sẵn có, không ghi
tệp nào trong repo.

## R-01. Plus Code: độ dài, nguồn tọa độ, mã lưu

- **Quyết định**: mọi `Location` có tọa độ đều có `plus_code` là mã đầy đủ 10 ký tự (`pluscode.encode(lat, lon)`,
  ô khoảng 14 m × 14 m ở vĩ độ 13°), sinh từ chính tọa độ cuối cùng, bất kể nguồn: cặp số, đường link, Plus Code đầy
  đủ, mã ngắn đã khôi phục, ghim của cán bộ trực. Mã ngắn người dân gõ vẫn nằm trong `raw_text` và tin gốc. Hàm sinh
  mã đặt ở một chỗ trong `locate()` (sau khi chọn tọa độ) và trong `set_location()` (GĐ1, cùng lúc tính lại xã).
- **Lý do**: AC-F08-03 và issue #13 mục 10 đòi Plus Code cho tọa độ GPS. Đội cứu hộ tra được mã đầy đủ mà không cần
  biết xã. Hiện `locate.py:38-40` bỏ trống, còn `locate.py:53` lưu mã ngắn, nên cùng một trường có hai nghĩa.
- **Phương án đã cân nhắc**: lưu nguyên mã người dân gõ (như hiện nay): bị loại vì mã ngắn vô nghĩa khi thiếu xã;
  mã 11 ký tự (ô khoảng 3 m): bị loại vì độ chính xác của ghim GPS điện thoại kém hơn nhiều; sinh mã ở web: bị loại vì
  CAP, sitrep và thẻ nhiệm vụ cũng cần mã.

## R-02. Ngưỡng khôi phục Plus Code ngắn

> **Vai A quyết ngày 23/12/2026**: giữ ngưỡng đang chạy, tối đa 3 lần bán kính cỡ xã của xã nêu trong tin, ít nhất
> 5 km, không quá 33 km (đầu tệp `backend/src/cuunan/geo/locate.py`), thay cho 15 km cố định ở dưới. Lý do: xã có cỡ
> rất khác nhau, một số cố định vừa quá rộng cho phường nhỏ vừa quá hẹp cho xã miền núi. Không thêm tham số
> `plus_code_max_recover_km`. Mã lưu là mã đầy đủ (`pluscode.expand`), giữ đúng số ký tự người gửi đã cho.

- **Quyết định**: sau `pluscode.recover(code, ref_lat, ref_lon)`, nếu khoảng cách từ điểm khôi phục tới điểm tham
  chiếu (tâm xã giải từ cùng tin) lớn hơn `plus_code_max_recover_km = 15` [Mục tiêu] thì bỏ mã: không dùng làm tọa
  độ, `Location` đi tiếp nhánh địa chỉ hành chính (cấp xã, độ tin cậy theo điểm bằng chứng, ≤ 0,7). Sửa ví dụ trong
  chú thích `pluscode.py:3` thành một mã khôi phục đúng quanh Hòa Thịnh (sinh bằng `encode()` trong kiểm thử, không
  chép tay).
- **Lý do**: mã ngắn bỏ 4 ký tự đầu chỉ xác định vị trí trong ô 1° × 1°; thuật toán khôi phục chọn ô gần điểm tham
  chiếu nhất, nên nếu người dân ghi nhầm xã thì điểm có thể lệch tới khoảng nửa ô (khoảng 55 km). Thử trong phiên soạn
  spec: "8X2V+QH Hoa Thinh" ra điểm cách tâm xã 55,3 km với độ tin cậy 0,85. Bán kính tương đương của Xã Hòa Thịnh là
  5–9 km theo kiểm thử `test_operating_bbox_and_commune_radius` của nhánh feat/goong-geo, nên 15 km bao được mọi điểm
  trong một xã cộng biên.
- **Phương án đã cân nhắc**: không kiểm (như hiện nay): bị loại; kiểm điểm nằm trong ranh giới xã: đúng hơn nhưng cần
  lớp ranh giới (GĐ1), sẽ thay ngưỡng khoảng cách khi T027 xong; hỏi lại người dân mỗi khi mã ngắn: bị loại vì mã
  ngắn đúng là trường hợp thường gặp.

## R-03. Tên tỉnh trùng tên phường mới

- **Quyết định**: dựng một tập tên tỉnh đã gấp dấu (63 tỉnh cũ và 34 tỉnh mới, đọc từ dữ liệu đi kèm thư viện, cùng
  nguồn với danh bạ địa danh). (a) Ở danh bạ địa danh, tên trơn của một xã, phường thuộc tập này không được thêm làm
  "needle" trơn (`admin.py:349`); chỉ dạng có chữ chỉ loại đơn vị ("phuong phu yen", "p phu yen") được nhận. (b) Ở
  nhánh phân tích của thư viện (`admin.py:313-332`), ứng viên có tên xã thuộc tập này mà trong câu không có chữ chỉ
  loại đơn vị đứng trước bị trừ điểm như bẫy tên huyện (`admin.py:317-320`). Tin chỉ có tên tỉnh vì vậy ra "không rõ".
- **Lý do**: thử trong phiên soạn spec: "nha toi o Phu Yen nuoc ngap toi co" ra phường Phú Yên (22240), cấp xã, độ
  tin cậy 0,6, nên sự vụ không vào `NEED_INFO` và không ai hỏi lại. "nhà tôi ở tỉnh Phú Yên" thì đúng là "không rõ" vì
  `_HIGHER_LEVEL_BEFORE` loại tên đứng sau chữ "tỉnh". Người dân ở phường Phú Yên mới vẫn được nhận nếu viết "phường
  Phú Yên"; nếu chỉ viết "Phú Yên" thì bị hỏi lại một lần, chấp nhận được (phần làm rõ của spec).
- **Phương án đã cân nhắc**: xử lý riêng chuỗi "phu yen": bị loại vì còn tên tỉnh khác trùng tên xã, phường trong các
  tỉnh hoạt động khác; bỏ hẳn khớp tên trơn: bị loại vì "ở Hòa Thịnh", "La Hai" là dạng thường gặp nhất
  (`test_bare_old_commune_names`).
- **Cập nhật 23/12/2026 (T012, `46629c6d`)**: làm đúng quyết định trên. Danh bạ của tỉnh hoạt động có hai tên trùng tên
  tỉnh: phường Phú Yên (mới) và xã Bình Thuận (thị xã Buôn Hồ cũ). Lỗi thật rộng hơn R-03 mô tả: danh bạ ưu tiên tên
  dài, nên tên xã cũ ngắn hơn "phu yen" cũng thua ("thị trấn La Hai, Phú Yên", "An Mỹ, Phú Yên" ra phường Phú Yên).
  Phát lại S1 chỉ bằng quy tắc, trước và sau [Đã đo: S1, tập phát triển, 77 tin]: `location_commune_accuracy` 0,955 và
  0,955; F1 `ward_code` 0,955 và 0,962; tỉ lệ tin có vị trí 0,870 và 0,857. Đúng một tin đổi, "nha toi ngap het roi o
  phu yen ai cuu voi": từ phường Phú Yên thành "không rõ", khớp nhãn vàng (không có mã xã).

**Đã làm ngày 23/12/2026 (T012; Claude, Minh chưa rà).** Quy tắc rộng hơn dự kiến, vì phép thử cho thấy lỗi không chỉ
ở tên tỉnh đứng một mình:

- Tin được đọc thành từng tên nguyên vẹn (`_Reading` trong `backend/src/cuunan/geo/admin.py`). Hai tên đứng cạnh nhau
  không được ghép thành tên thứ ba: "TP Tuy Hòa, Phú Yên" từng ra Xã Sơn Thành vì đoạn "Hòa, Phú" khớp xã cũ Hòa Phú.
- Tên tỉnh đứng một mình là tỉnh, trừ khi huyện của chính xã trùng tên đứng ngay sau nó ("Yên Bái" khác "Yên Bài, Ba
  Vì"). Có chữ chỉ loại đơn vị ("phường Phú Yên") thì vẫn là phường.
- Tên huyện, tỉnh cũ đi kèm nhau không chỉ ra xã nào.
- Chữ kết thúc bằng "h" hay "t" ("ngập hết Hòa Hiệp Trung") không phải chữ viết tắt của "huyện", "thị".

| Phép đo (OFFLINE, `eval/old_addresses.py`, 23/12/2026) | Trước | Sau |
|---|---|---|
| Địa chỉ cũ ghi đủ xã, huyện, tỉnh ra sai xã, 34 tỉnh | 872/19.843 | 17/19.843 |
| Tin chỉ nêu huyện và tỉnh cũ bị gắn vào một xã | 289/691 | 0/691 |

[Đã đo: đáp án là bảng đổi chính thức của `vietnamadminunits`, cũng là dữ liệu bộ giải dùng. Đây là phép kiểm luật đọc
tên, không phải độ đúng trên tin thật.] 17 câu còn lại là tên một âm tiết và các cặp trùng tên trong cùng tỉnh. Không
địa chỉ nào đang đúng thành sai.

Phát lại, trước → sau: S1 `location_commune_accuracy` 0,955 → 0,955, `location_resolved_rate` 0,870 → 0,857 (một tin
chỉ nêu cấp trên xã, nhãn vàng cũng không có xã, nay được hỏi lại); S2 và S3 không đổi; S4 `location_commune_accuracy`
0,570 → 0,581. `p1_recall` không đổi ở cả bốn. [Đã đo: S1 là tập phát triển; S2, S4 chỉ so số tổng, không chỉnh theo
từng tin.]

## R-04. Bán kính bất định theo nguồn tọa độ, không đổi hợp đồng ở GĐ0

> **Đã thay bằng hợp đồng C2 (Vai A quyết ngày 23/12/2026).** `Location` mang sẵn `uncertainty_m` và `in_area`: bán kính
> ghi lúc định vị theo nguồn tọa độ, không tính lại theo độ phân giải. GPS, cặp số, link bản đồ 50 m; Plus Code nửa
> đường chéo ô, ít nhất 15 m; cán bộ trực ghim 30 m; vị trí thiết bị báo đúng độ chính xác của nó; tâm xã bằng bán kính
> tương đương của xã (`OperatingArea.radius_of`, Xã Hòa Thịnh 7.119 m). Câu hỏi "điểm này có đủ chính xác không" nằm ở một
> chỗ, `is_precise(loc, radius_m)` của `geo/precision.py` (PR #226): so bán kính, không xét nhãn, vì sự vụ mở từ sổ hộ mang
> nhãn số nhà với tọa độ thật của căn nhà (30 m). Cờ `precise` gửi web dùng ngưỡng `PRECISE_MAX_M` = 100 m. Vòng 3 km cố định bỏ, vì F12 đã vẽ theo `uncertainty_m`. Các gạch đầu
> dòng dưới đây giữ lại làm lịch sử.
>
> Bước gộp (T019) và bằng chứng vùng ngập (F10) trước đó vẫn hỏi nhãn độ phân giải, nên sai theo hai hướng: hai vị trí
> điện thoại sai 3 km vẫn bị coi là "cách nhau 1.500 m", và "số nhà 12 xã Hòa Thịnh" (tọa độ là tâm xã) vẫn được tính là
> khớp vùng ngập. Nay cả hai hỏi `is_precise`. Phát lại S1–S4 không đổi số gộp nào vì trong bốn kịch bản không
> tin nào kèm vị trí thiết bị có sai số lớn.
>
> Vòng chứa điểm hộ thật của S1 (SC-004), tính trên từng tin giải được vị trí, bỏ các tin có nhãn chỉ là tâm xã: bán kính
> theo xã chứa 61/61 điểm, vòng 3 km cố định chứa 59/61 [Đã đo: OFFLINE, 23/12/2026; S1 là tập phát triển; khóa bằng
> `test_location_area.py::test_s1_households_lie_inside_their_circle`].

- **Quyết định**: thêm `backend/src/cuunan/geo/precision.py` (mới) với hai hàm thuần:
  - `uncertainty_m(loc, commune_radius_m=None) -> int | None`: `None` khi không có tọa độ; `point_uncertainty_m = 100`
    [Mục tiêu] khi `resolution = toa_do`; khi độ phân giải là số nhà, thôn hoặc xã (tọa độ là tâm xã, `locate.py:61-72`)
    thì đúng `centroid_uncertainty_floor_m = 3000` [Mục tiêu] ở GĐ0. Tham số `commune_radius_m` để sẵn cho GĐ1: khi
    đã bật (T033), giá trị là `max(3000, commune_radius_m(commune_code))` với hàm bán kính xã của nhánh feat/goong-geo.
    GĐ0 không bật vì bàn trực của F12 vẽ vòng cố định 3 km cho tọa độ tâm xã (T034 của F12); dữ liệu và bản đồ phải
    nói cùng một bán kính.
  - `is_precise(loc, radius_m) -> bool`: `uncertainty_m(loc) is not None and uncertainty_m(loc) <= radius_m`; bước gộp
    gọi với `dedup_radius_m` (800 m, `config.py:62`).
  `incident_view` trả thêm `plus_code`, `uncertainty_m`, `precise`. Cách vẽ vòng thuộc F12: GĐ0 vòng 3 km cho mọi tọa
  độ tâm xã (T034 của F12), GĐ1 vẽ theo `uncertainty_m` và bỏ bảng `RESOLUTION_RADIUS_KM` (T036 của F12). Ở GĐ1, `Location` có trường độ chính xác thiết bị (qua F01) và
  `uncertainty_m` ưu tiên trường đó.
- **Lý do**: hiện có ba bảng bán kính lệch nhau và đều theo độ phân giải mô tả (web `vocab.ts:97-104`, CAP
  `cap.py:18-23`, bước gộp `dedup.py:25`), trong khi tọa độ của số nhà, thôn là tâm xã. Đo trên S1: vòng 1 km chỉ chứa
  12/27 điểm hộ thật, vòng 3 km chứa 36/37 [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026]. Ở GĐ0, bất biến "độ phân
  giải khác tọa độ thì tọa độ là tâm xã" đúng với mọi `Location` do `locate()` dựng, nên tính được bán kính mà không
  thêm trường vào hợp đồng; đổi hợp đồng trước giờ đóng băng là rủi ro không cần.
- **Hạn chế đã biết**: ứng viên "gợi ý địa chỉ" của nhánh feat/goong-geo có thể đặt độ phân giải thôn với tọa độ thôn
  thật; hàm trên sẽ báo bán kính cấp xã, tức là nói quá độ bất định. Đó là phía an toàn; GĐ1 lưu bán kính tường minh.
- **Phương án đã cân nhắc**: thêm trường `uncertainty_m` vào `Location` ngay (đổi hợp đồng qua F01 trước giờ đóng
  băng): để GĐ1; chỉ sửa bảng ở web: bị loại vì bước gộp và CAP vẫn sai.
- **Cập nhật 23/12/2026 (T016, T019, `aae14a09`)**: `Location.uncertainty_m` đã có từ khi gộp nhánh địa chỉ, nên hai hàm
  đọc trường đó trước; 100 m và 3000 m chỉ là số dự phòng cho vị trí không ghi bán kính. Lỗi thật được sửa: vị trí thiết
  bị sai số tới 5 km (F08 T029) vẫn là `toa_do`, nên bước gộp từng coi là điểm chính xác, vừa cộng điểm "cách nhau 0 m"
  vừa loại cặp cùng hộ vì xa quá 800 m. Phát lại S1 chỉ bằng quy tắc, trước và sau giống hệt nhau [Đã đo: S1, tập phát
  triển, 77 tin]: gộp theo cặp precision 0,958, recall 0,590, F1 0,730. S1 không có ghim sai số lớn, nên số này chỉ
  chứng minh không hồi quy; tác dụng của bản sửa nằm ở kiểm thử.

## R-05. Tọa độ ngoài địa bàn: chia việc

- **Quyết định**: F01 sở hữu `OperatingArea` (dựng từ `operating_provinces`, không biên đệm, theo D7), validator (`specs/001-domain-state-machine/tasks.md`
  T016) và bản vá ở bước định vị (T018, Vai D; đóng không làm ngày 22/12/2026, xem cập nhật cuối mục): `locate()` nhận vùng, gạt tọa độ ngoài vùng, giải tiếp bằng tên xã,
  không có thì `khong_ro`, ghi `out_of_area` và khoảng cách làm tròn km vào bản ghi `EXTRACT`, không chép tọa độ. F14
  chặn sự vụ ngoài địa bàn và đội ngoài tầm với ở bước đề xuất. F08 viết kiểm thử mức bước định vị (T006) cho hai ca
  AC-F08-10 và AC-F08-11; kiểm thử luồng đầy đủ là `test_out_of_area_pin_becomes_need_info` của F01 (T014 của F01).
- **Lý do**: một định nghĩa địa bàn, một chỗ sửa, không làm hai lần. Lỗi 941,8 km [Đã đo: phiên đối chiếu độc lập
  ngày 10/12/2026] có hai lớp chặn (F08 ở đầu vào, F14 ở bước đề xuất).
- **Phương án đã cân nhắc**: F08 tự thêm khung bao vào `locate()`: bị loại vì sinh định nghĩa thứ hai, trái DoD của
  F01 T016 ("chỉ còn một nguồn khung bao địa bàn trong mã").
- **Cập nhật 22/12/2026**: mã chốt theo D7 (PR #46) khác đoạn trên: tọa độ ngoài vùng được giữ với `in_area` sai, không
  bị gạt; `EXTRACT` không có khóa `out_of_area`, lý do "Vị trí ngoài địa bàn — cần xác minh" nằm ở bản ghi chuyển
  `NORMALISED → NEED_INFO`. Vai A quyết ngày 22/12 không giải tiếp bằng tên xã (F01 T018 đóng): tin còn tên xã cũng vào
  `NEED_INFO`, vị trí mang sẵn xã để người trực ghim tay. AC-F08-10, AC-F08-11 và FR-007 đã sửa theo.

## R-06. Nguồn ranh giới xã cho GĐ1

- **Quyết định**: trước 20/12/2026 [Mục tiêu], Vai D kiểm hai nguồn theo thứ tự: (a) `thanglequoc/vietnamese-provinces-database`
  (AGENTS.md mục 6 ghi MIT; cần xác nhận có ranh giới xã sau 1/7/2025 và giấy phép của phần dữ liệu ranh giới); (b)
  HDX COD-AB của Việt Nam (issue #13 mục 9 ghi CC BY-IGO; cần xác nhận đã cập nhật theo sắp xếp năm 2025). Chọn nguồn
  đầu tiên có ranh giới xã mới của tỉnh hoạt động và giấy phép không NC; cắt theo tỉnh, lưu
  `data/reference/communes.geojson` với `commune_code`, `name`, `source`, `license`, `retrieved_at`; khai báo nguồn
  (T032). Tra xã theo điểm bằng `_in_polygon()` sẵn có (`coords.py:43-44`), không thêm thư viện. Không nguồn nào đạt
  thì giữ xã rỗng cho tin chỉ có tọa độ và ghi lại quyết định; không dùng "tâm xã gần nhất" làm mã xã vì sai ở vùng
  giáp ranh mà nhìn như chắc chắn.
- **Lý do**: hai tài liệu của đội nêu hai nguồn khác nhau (FEATURES.md F08 và AGENTS.md nêu (a); issue #13 nêu (b));
  chưa ai kiểm nguồn nào có ranh giới sau sắp xếp. Ranh giới OSM bị loại vì giấy phép chia sẻ tương tự cho cơ sở dữ
  liệu dẫn xuất và rủi ro hiển thị sai chủ quyền.
- **Phương án đã cân nhắc**: tâm xã gần nhất ở GĐ0 (phiên đối chiếu độc lập gợi ý, khoảng 1 giờ): để lại vì cần thêm
  trường đánh dấu cách gán vào `Location` (đổi hợp đồng), không kịp trước giờ đóng băng; GĐ0 bàn trực đã có tọa độ và
  Plus Code.

## R-07. Phối hợp với nhánh feat/goong-geo

> **Đã xác nhận ngày 23/12/2026 (T001).** Nhánh đã gộp vào `feat/khung-du-an` ngày 18/12/2026 qua PR #162 (thay PR #16),
> trước phần còn lại của F08. Khung và bán kính xã nằm ở `geo/area.py` (`OperatingArea.radius_of`), không có khung
> riêng ở `geo/admin.py`, đúng D7. T008, T012, T013 và T019 viết trên nền đã gộp.

- **Quyết định**: (1) Dùng lại, không viết lại: `AdminResolver.operating_bbox()` (khi gộp, hàm này lấy khung từ
  `OperatingArea` của `geo/area.py`, không giữ khung riêng, theo D7 ở specs/README.md mục 8.1), `commune_radius_m()`
  (từ GĐ1, T033 của F08), `search()`, `lookup()`. (2) Tệp chạm chung: `geo/admin.py` (nhánh thêm 178 dòng; T012 của F08 sửa
  `_place()` và `_candidates()`), `service/center.py` (nhánh viết lại `set_location()`; T028 GĐ1), `api/schemas.py`
  (F08 không sửa). (3) Thứ tự gộp: nếu nhánh gộp vào `feat/khung-du-an` trước 12:00 11/12, T008, T012, T016 làm trên
  nhánh đã gộp; nếu không, F08 gộp trước và chủ nhánh rebase. T001 ghi quyết định thực tế vào mục này.
- **Lý do**: tránh hai cài đặt khung bao, hai cách tính bán kính xã, và xung đột ở `set_location()`.
- **Phương án đã cân nhắc**: chờ nhánh gộp rồi mới làm F08: bị loại vì nhánh chỉ chạy ở ONLINE, demo 12/12 tắt nó,
  còn các lỗi của F08 xảy ra ở OFFLINE.

## R-08. Danh sách tên cũ giữ riêng (GĐ1)

- **Quyết định**: `eval/geo/old_admin_names.csv` (mới), ≥ 50 dòng, cột `id`, `text`, `expected_commune_code`,
  `expected_commune_name`, `form` (co_dau, khong_dau, viet_tat, ten_tron), `source_note`, `reviewer_1`, `reviewer_2`,
  `note`. Văn bản viết mới, phủ cả Phú Yên cũ và Đắk Lắk cũ, ≥ 30% không dấu hoặc viết tắt [Mục tiêu]. Mã xã đúng lấy
  từ văn bản sắp xếp đơn vị hành chính cấp xã của tỉnh năm 2025 (văn bản chính thức), không lấy từ thư viện mà bộ giải
  dùng. Kiểm thử chặn trùng với `data/reference/admin_aliases.csv` và `messages.jsonl` của S1 sau khi gấp dấu. Mã xã
  kỳ vọng của `eval/cases/tiep-nhan.yaml` lấy từ chính thư viện (`docs/KHAI-BAO-SU-DUNG-AI.md:31`), nên không dùng làm
  nhãn đúng cho F08.
- **Lý do**: số 0,955 trên S1 vừa là tập đã dùng chỉnh quy tắc vừa có nhãn do AI đề xuất (`data/README.md`); nhãn
  lấy từ cùng thư viện với bộ giải thì chỉ đo được độ khớp của bộ giải với chính nó.
- **Phương án đã cân nhắc**: đo trên S1 (đang làm): giữ làm số tập phát triển; sinh danh sách tự động từ thư viện: bị
  loại vì tự xác nhận.

## R-09. Kịch bản hỏi lại cố định

- **Quyết định**: GĐ0 giữ hành vi hiện tại: một mẫu `HOI_VI_TRI` khi sự vụ mới ở `NEED_INFO`
  (`center.py:368-374`), không gửi lặp; tin trả lời của người dân đi qua bước gộp như tin cập nhật (luật tin cập nhật
  của F09). Hỏi lại lần hai, giờ gửi, và câu hỏi theo kênh thuộc F16.
- **Lý do**: "theo kịch bản cố định" ở AC-F08-04 là mẫu đã duyệt (POL-002), không phải hội thoại tự do.
- **Phương án đã cân nhắc**: để mô hình ngôn ngữ soạn câu hỏi theo ngữ cảnh: bị loại vì AG3 và POL-002.

## Câu hỏi cho trưởng nhóm (giả định mặc định đang dùng)

1. Nguồn ranh giới xã cho GĐ1 (R-06). Mặc định: kiểm (a) rồi (b) trước 20/12, chọn nguồn có ranh giới sau sắp xếp và
   giấy phép không NC; không có thì giữ xã rỗng cho tin chỉ có tọa độ.
2. Vòng bất định trên web: spec F12 (`specs/012-operator-console/tasks.md`) đã có T034 (GĐ0, vòng 3 km cho tọa độ tâm
   xã) và T036 (GĐ1, vẽ theo `uncertainty_m`). Phiên rà ngày 10/12/2026 đã bỏ phần vẽ vòng khỏi T018 của F08 để không
   làm hai lần. F12 còn T029 và T035 (GĐ1) tính `uncertainty_m` ở máy chủ, trùng T013, T014, T016, T017 của F08 (GĐ0).
   Mặc định: F08 tính bán kính, cờ chính xác và Plus Code ở máy chủ; F12 vẽ. Đã xử lý khi tích hợp ngày 10/12: F12 bỏ
   T035 và đổi T029 thành kiểm thử đọc kết quả hàm của F08.
3. Hỏi lại thừa khi người ở phường Phú Yên chỉ viết "Phú Yên" (R-03). Mặc định: chấp nhận hỏi lại.
4. Ngưỡng 15 km, sàn 3 km, 100 m. **Đã trả lời 23/12/2026**: dùng ngưỡng theo cỡ xã và bán kính C2 (R-02, R-04). T033
   còn việc hiệu chuẩn trên danh sách giữ riêng.
5. Bản vá ở bước định vị cho tọa độ ngoài địa bàn là T018 của F01 (Vai D); F08 chỉ viết kiểm thử (T006). Mặc định:
   giữ cách chia này.
