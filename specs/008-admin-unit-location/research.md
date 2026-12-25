# Nghiên cứu (Phase 0): F08 — Chuẩn hóa vị trí: đơn vị hành chính cũ sang mới

Bản kể lại cho người chưa đọc mã, kèm so sánh với công trình đã công bố: [`docs/nghien-cuu/dinh-vi-cuu-nan.md`](../../docs/nghien-cuu/dinh-vi-cuu-nan.md).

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
>
> **Đo lại trên nhà thật (T033, 23/12/2026).** Người ở trong xã thì mã đúng phải lọt ngưỡng. Tỉ lệ trong 1.081.648 công
> trình thật của Đắk Lắk nằm trong tầm, tính từ tâm xã:
>
> | Hệ số | Từ tâm xã mới | Từ tâm các xã cũ đã nhập vào xã đó |
> |---|---|---|
> | 1 lần | 80,5% | 68,9% |
> | 2 lần | 99,7% | 97,8% |
> | **3 lần** | **99,9%** | **99,9%** |
>
> [Đã đo: Microsoft Building Footprints, tỉnh phát triển.] Giữ hệ số 3: với tên xã cũ, 2 lần bỏ nhầm khoảng 1 trên 45 nhà.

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
  lớp ranh giới (GĐ1); khi T027 xong (23/12/2026) thì ngưỡng 3 lần bán kính vẫn giữ theo quyết định của Vai A, còn điểm
  lọt ngưỡng mà cách xã trên 2 km thì mang câu báo mâu thuẫn; hỏi lại người dân mỗi khi mã ngắn: bị loại vì mã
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

- Tin được đọc thành từng tên nguyên vẹn (`Reading` trong `backend/src/cuunan/geo/reading.py`). Hai tên đứng cạnh nhau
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
> Vòng chứa điểm nhãn của S1 (SC-004), tính trên từng tin giải được vị trí, bỏ các tin có nhãn chỉ là tâm xã: bán kính
> theo xã chứa 61/61 điểm, vòng 3 km cố định chứa 59/61 [Đã đo: OFFLINE, 23/12/2026; S1 là tập phát triển; khóa bằng
> `test_location_area.py::test_s1_households_lie_inside_their_circle`].
>
> **Đính chính cùng ngày: con số 61/61 không cho biết gì về nhà thật.** Điểm nhãn của S1 là tâm xã cũ cộng nhiễu trong
> vòng 1,5 km (`data/tools/build_s1.py`), nên đương nhiên nằm trong vòng cỡ xã. Đo trên 1.081.648 công trình thật của
> tỉnh (Microsoft Building Footprints), vòng của xã chỉ chứa 75,1% số nhà; muốn chứa 90% phải nhân bán kính với 1,29, muốn
> chứa 95% phải nhân với 1,51 [Đã đo: 23/12/2026]. Vòng này là thang đo cỡ xã, không phải cam kết "người cần cứu ở trong
> vòng".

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

## R-06. Ranh giới xã: nguồn, và cách dùng khi tọa độ có sai số

**Quyết định (23/12/2026, T026).** Dùng ranh giới COD-AB Việt Nam: gói `cod-ab-vnm` của OCHA trên Humanitarian Data Exchange,
gốc của Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (Bộ Nông nghiệp và Môi trường), đơn vị sau sắp xếp 01/7/2025, bản
ngày 18/02/2026, CC BY-IGO 3.0. `data/tools/build_communes.py` dựng hai tệp trong `data/reference/`:

- `communes.geojson`: 102 xã, phường của Đắk Lắk, đơn giản hóa 60 m, 747 KB;
- `communes-giap-ranh.geojson`: 47 xã của Gia Lai, Lâm Đồng, Khánh Hòa nằm quanh địa bàn, đơn giản hóa 200 m, 128 KB.

Công cụ khớp từng xã với danh bạ theo tên và dừng nếu lệch một xã. Đã kiểm: 102/102 xã khớp mã, và tâm xã của danh bạ nằm
trong đa giác cùng mã ở cả 102 xã (`test_boundary_file_matches_the_address_library`).

**Vì sao nguồn này.** `thanglequoc/vietnamese-provinces-database` ghi MIT, nhưng đa giác của gói lấy từ
`sapnhap.bando.com.vn`, trang không ghi điều khoản dùng lại; giấy phép MIT của gói không phủ được dữ liệu của bên khác. COD-AB
có giấy phép rõ ràng và đã dùng cho ranh tỉnh trên web. Ranh OSM vẫn loại cho phía máy chủ vì điều kiện chia sẻ tương tự.

**Vì sao cần xã của tỉnh bên.** Khung bao (hợp khung các huyện cũ) phủ 22.552 km² cho một tỉnh 18.188 km², trong đó
3.299 km² là đất tỉnh khác. Tâm Phường Ayun Pa (Gia Lai), cách ranh 12 km, từng được coi là trong địa bàn. Chỉ có đa giác
của Đắk Lắk thì không phân biệt được "ở Gia Lai" với "trên thuyền ngoài khơi Tuy Hòa".

**Vì sao đơn giản hóa 60 m** [Đã đo: 23/12/2026, 1.081.648 công trình thật]:

| Dung sai | Công trình đổi xã | Cỡ tệp |
|---|---|---|
| 40 m | 0,08% | 1.025 KB |
| **60 m** | **0,13%** | **747 KB** |
| 100 m | 0,22% | 461 KB |

Tra một điểm mất 0,04 ms ở trung vị, tối đa 2 ms; nạp cả hai tệp mất 89 ms [Đã đo: máy phát triển, 23/12/2026; đích của
T027 là ≤ 20 ms một điểm].

**Tọa độ có sai số thì không được tin tuyệt đối vào ranh giới.** Đo trên 7.720 địa chỉ thật của OpenStreetMap ở 10 tỉnh phát
triển (2.223 tên đơn vị, mỗi tên một giá trị), cộng sai số GPS giả lập; "đúng" là ra đúng xã có đa giác chứa điểm gốc:

| Sai số máy báo | Lấy xã chứa điểm đo | Giữ xã người gửi nêu khi vòng sai số còn chạm xã đó |
|---|---|---|
| 50 m | 97,6% | **98,7%** |
| 150 m | 94,1% | **97,7%** |
| 350 m | 86,9% | **96,2%** |
| 1 km | 65,8% | **92,9%** |
| 3 km | 34,0% | **87,4%** |

Vì vậy `locate()` giữ xã nêu trong tin khi vòng bất định của điểm còn chạm xã đó, ngoài ra mới lấy xã theo ranh giới. Tin
không nêu xã thì điểm sai trên 1 km không được gán xã (FR-019): trên nhà thật ở Đắk Lắk, xã của tâm vòng đúng 96,8% khi máy
sai 350 m, 90,0% ở 1 km, 70,1% ở 3 km.

**Tin nêu một xã, tọa độ ở xa xã đó** (`Location.doubt_vi`, data-model mục 10). Địa chỉ thật và điểm của chính nó vốn
cùng một chỗ, nên tỉ lệ vượt ngưỡng dưới đây là tỉ lệ báo nhầm:

| Ngưỡng | Theo tên đơn vị (10 tỉnh) | Đắk Lắk (59 tên) |
|---|---|---|
| 500 m | 3,1% | 0% |
| 1 km | 1,9% | 0% |
| **2 km** | **1,0%** | **0%** |
| 5 km | 0,4% | 0% |

Báo nhầm không về 0 vì một xã cũ có thể bị chia cho nhiều xã mới, và người ở sát ranh hay nêu xã bên cạnh. Chọn 2 km.

**So trùng ở sát ranh.** Khác mã xã từng là chốt chặn cứng của bước gộp. Khi tọa độ mang xã theo ranh giới, hai lần đo của
một nhà sát ranh có thể rơi vào hai xã. Vì vậy khi có tọa độ, bước gộp so khoảng cách cùng độ bất định của hai bên
(`_apart` trong `fusion/dedup.py`). Vị trí chỉ biết tới xã được tính tầm 3 lần bán kính xã: trong các địa chỉ thật nêu nhầm
xã bên cạnh, 59% cách tâm xã đó dưới 1 lần bán kính, 85% dưới 2 lần, 92% dưới 3 lần.

[Các bảng trên: đã đo, 23/12/2026, thăm dò trên tỉnh phát triển; lệnh `eval/geo/point_rules.py`, nguồn ở
`eval/geo/README.md`. Tin của S1 và S3 không kèm tọa độ nào, nên phát lại kịch bản không nói gì về phần này.]

**Phương án đã loại.** Tâm xã gần nhất: sai ở vùng giáp ranh mà nhìn như chắc chắn. Khoảng đệm cố định quanh ranh thay cho
vòng bất định: không phân biệt máy sai 20 m với máy sai 2 km.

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

## R-10. Đọc tên xã trong câu, và khi nào không được đoán

**Bối cảnh (23/12/2026).** `eval/old_addresses.py` lấy đáp án từ chính thư viện địa chỉ, nên không cho biết bộ giải đúng tới
đâu ngoài đời. Lần này đo trên địa chỉ thật của OpenStreetMap: phần chữ là tên người vẽ bản đồ ghi, đáp án là xã có đa giác
chính thức chứa điểm đó. Quy tắc chỉ được chỉnh trên 10 tỉnh phát triển; các tỉnh khác giữ riêng (`eval/geo/README.md`).

**Quy tắc.**

1. **Đọc câu trước, tra danh bạ sau.** `geo/reading.py` tách câu thành từng tên nguyên vẹn: dấu phẩy, chữ "xã", "huyện",
   dấu thanh, tên đường, danh sách ("Hòa Thịnh, Hòa Mỹ và Sơn Thành"). `geo/admin.py` chỉ cho điểm những tên đọc được.
2. **Câu tự nói ngược thì trừ điểm, không loại thẳng.** Câu nêu một huyện khác, hay gọi "phường" một nơi mà danh bạ chỉ có
   "xã": người dân hay gọi lẫn, nên các xã khác vẫn còn cơ hội.
3. **Hai xã ngang điểm thì hỏi.** Trên tỉnh phát triển, chọn xã mới còn giữ tên đúng 8 lần, sai 13 lần.
4. **Tên huyện cũ đứng sau tên nhỏ hơn là huyện.** "Bàu Cá, Long Thành, Đồng Nai" không phải xã Long Thành mới: đọc như vậy
   từng đúng 42, sai 80.
5. **Nhận cả tên đã mất trước 1/7/2025** ("phường Thắng Lợi", "xã An Hải"), lấy từ cột tên gọi khác của thư viện
   (`geo/former_units.py`). Tên trơn loại này chỉ được nhận khi câu nêu cả huyện của nó.
6. **Xã cũ bị chia thì nói rõ là chưa biết phần nào.** Cả nước có 471 trên 10.035 xã cũ bị chia cho nhiều xã mới; tỉnh hoạt
   động có 8, đúng tám xã ghi "một phần" trong Điều 1 Nghị quyết 1660/NQ-UBTVQH15 (`test_geo_split_communes.py`). Thư viện
   luôn trả một xã. Trên 57 xã cũ bị chia có địa chỉ thật, xã đó chỉ đúng 66%, còn nơi ở thật nằm trong các xã đã nhận tới
   97%. Nay `Location.doubt_vi` nêu đủ các xã và bảo hỏi tên thôn; xã ghi vào sự vụ là xã đang chứa tâm xã cũ (đúng 69%), để
   tên xã và điểm trên bản đồ không nói hai nơi. Trước đó "Hòa Trị, Phú Hòa" ra Phường Tuy Hòa với điểm nằm ở Xã Phú Hòa 2.
7. **Tên Tây Nguyên gõ liền hay thiếu dấu nháy được viết lại trước khi đọc** ("Cư Mgar", "Cưmgar", "EASUP", "Ban Mê Thuột",
   `geo/spelling.py`). Kiểm thử quét mọi tên của tỉnh (`test_geo_spelling.py`). Không áp dụng cho tên Việt, vì "hoaan" có thể là
   hai tên.
8. **Tin nêu hai xã thì lấy xã của người gặp nạn và nói ra** — Cập nhật 24/12 (Claude, Minh chưa rà). "Tôi ở xã Hòa Mỹ, nhà
   chị tôi ở xã Sơn Thành kẹt trên mái" trước đó ra Xã Hòa Mỹ, không một lời báo. Nay chọn xã nằm trong vế kể về người gặp
   nạn (`geo/two_places.py`), độ tin cậy ≤ 0,5 và câu báo nêu cả hai xã; không đủ dấu hiệu thì giữ cách chọn cũ, vẫn báo. Tên
   cũ và tên mới của một nơi ("Duy Tân, giờ là xã Thu Bồn") là một xã. Bằng chứng: `backend/tests/test_two_communes.py`.
9. **Tên xã có ở hai nửa của tỉnh thì nêu cả hai nơi** — Cập nhật 24/12 (Claude, Minh chưa rà). Bản triển khai ưu tiên nửa Phú
   Yên cũ. Sáu tên xã cũ chỉ nhờ ưu tiên đó mới chọn được (Ea Bar, Hòa An, Hòa Phong, Hòa Phú, Hòa Thắng, Hòa Thành), trước đây
   không một lời báo. Vị trí gửi kèm thì phân xử được: trước đây người ở xã Hòa Thắng cũ của Buôn Ma Thuột gửi vị trí máy lại
   bị bỏ vị trí đó và đặt vào Xã Phú Hòa 1, cách hơn 100 km. S1 và S3 không đổi số nào. Bằng chứng:
   `backend/tests/test_geo_twin_names.py`.

**Kết quả trên tỉnh phát triển** [Đã đo: 23/12/2026, 2.538 tên đơn vị từ 8.273 địa chỉ thật, thăm dò]:

| | Trước (`144e7d9c`) | Nay |
|---|---|---|
| Đúng xã | 83,3% | 83,2% |
| Trả một phần của xã bị chia, câu báo có xã đúng | 0 | 2,5% |
| **Sai xã mà không báo** | **8,4%** | **1,9%** |
| Không gắn xã, hỏi lại | 8,3% | 12,4% |

**Kết quả trên các tỉnh giữ riêng** [Đã đo: 24/12/2026, `67a098ba`, 2.672 tên từ 25.005 địa chỉ thật]: đúng xã 87,1% → 88,4%; sai
mà không báo 10,2% → 2,4%; có báo 4,5%; không gắn xã 2,7% → 4,8% (`eval/geo/README.md`).

Hỏi lại nhiều hơn vài điểm phần trăm, đổi lấy số lần trả sai mà im lặng giảm hơn bốn lần. Với cứu nạn, hỏi thêm một câu rẻ hơn cho đội
chạy nhầm xã. Gõ không dấu cho kết quả gần như nhau (sai 2,4%).

**Còn lại.** Phần lớn ca hỏi lại ở Đắk Lắk là tin chỉ nêu thôn và huyện cũ ("Ngân Điền, Sơn Hòa, Phú Yên"): cần danh bạ cấp
thôn. Danh sách tên cũ (T020–T024) ghi ở `eval/geo/README.md`.

**Phương án đã loại.** Mô hình ngôn ngữ chọn xã: trái AG2, và không giải thích được cho người trực. Học trọng số từ địa chỉ
OSM: địa chỉ bản đồ không giống tin nhắn lúc nguy cấp, và luật viết tay đọc được bằng mắt.

## R-11. Tên thôn: khi nào giúp, khi nào không

**Câu hỏi.** Tin nêu "thôn X, xã Y" thì lấy điểm thôn X trên bản đồ có gần nhà hơn tâm xã không?

**Đo** [Đã đo: 24/12/2026, OpenStreetMap 22/12/2026, `eval/geo/hamlet_points.py`; mỗi thôn tính một lần, số là trung vị]:

| | Số thôn | Điểm thôn cách nhà | Tâm xã cách nhà | Điểm thôn gần hơn |
|---|---|---|---|---|
| Thôn có tên, 10 tỉnh phát triển | 83 | 474 m | 2.338 m | 81% (71–88%) |
| Thôn có tên, các tỉnh giữ riêng | 72 | **424 m** | **1.625 m** | **88% (78–93%)** |
| Thôn chỉ có số, 10 tỉnh phát triển | 123 | 1.470 m | 2.053 m | 46% (38–55%) |

**Quyết định.**

1. Chỉ dùng thôn có tên. Điểm "Thôn 2" không hơn gì tâm xã: mỗi xã mới gộp vài xã cũ, xã nào cũng có "Thôn 2", và năm 2026 các tỉnh
   còn sắp xếp lại thôn nên số cũ và số mới chỉ hai nơi khác nhau. Dùng nó chỉ làm vòng nhỏ lại một cách giả tạo.
2. Bán kính 2.000 m: chứa 94% nhà ở tỉnh phát triển, 96% ở tỉnh giữ riêng.
3. Tên lặp lại trong xã ở hai nơi cách nhau trên 1 km thì giữ tâm xã. Tên dài hơn tên trong danh bạ ("Mỹ Xuân Đông") cũng vậy.
4. Danh bạ chỉ phủ khoảng một nửa số thôn. Không thấy tên thì không kết luận gì, không bảo người dân ghi sai.

**Phương án đã loại.** Dùng mọi thôn rồi lấy bán kính lớn hơn cho thôn đánh số: vòng phải rộng bằng cả xã, tức là không thêm thông tin.

**Giới hạn.** Địa chỉ và điểm thôn đều do người vẽ OpenStreetMap ghi, nên có thể khớp nhau hơn thực tế. Phát lại S1 và S3 không đổi
chỉ số nào, nên hai kịch bản này chưa cho thấy lợi ích của danh bạ.

## R-12. Tin chỉ nêu xã: tìm ở đâu trước

**Câu hỏi.** Tin chỉ có tên xã thì vòng trên bản đồ rộng bằng cả xã (Xã Hòa Thịnh: 159 km²). Dùng số nhà theo ô có giúp đội gặp nhà
người gọi sớm hơn so với đi từ tâm xã ra ngoài không?

**Cách tính.** Mỗi ô 200 m có công trình trên ảnh vệ tinh được trọng số `số công trình^0,75 × exp(-khoảng cách tới tâm xã / thang)`.
Thang là 1.500 m khi tin nêu tên xã cũ, 0,9 lần bán kính xã khi chỉ nêu xã mới. Đủ một nửa tổng trọng số là phần tìm trước, đủ chín
phần mười là phần tìm tiếp. Số mũ và hai thang chọn trên 10 tỉnh phát triển.

**Đo** [Đã đo: 24/12/2026, `eval/geo/search_order.py`, xã bán kính trên 3 km; diện tích phải tìm tới khi gặp ô có nhà thật, trung vị
theo tên xã; ô không có công trình nào trên ảnh xếp cuối cùng]:

| | Số tên | Từ tâm xã ra ngoài | Theo số nhà | Tìm ít hơn ở |
|---|---|---|---|---|
| Tên xã mới, tỉnh phát triển | 136 | 26,4 km² | 6,0 km² | 87% số tên |
| Tên xã mới, tỉnh giữ riêng | 218 | **20,4 km²** | **6,6 km²** | **72% số tên** |
| Tên xã cũ, tỉnh phát triển | 520 | 7,6 km² | 3,5 km² | 69% số tên |
| Tên xã cũ, tỉnh giữ riêng | 643 | **4,0 km²** | **2,6 km²** | **57% số tên** |
| Tên thôn, tỉnh phát triển | 41 | 1,4 km² | 1,1 km² | 68% số tên |
| Tên thôn, tỉnh giữ riêng | 49 | 0,7 km² | 0,5 km² | 45% số tên |

**Quyết định.**

1. Dùng cho tin chỉ nêu tên xã, mới hay cũ. Lợi rõ nhất khi tin chỉ có tên xã mới, vì xã mới rộng và tâm của nó thường không phải
   nơi đông dân.
2. **Bỏ phần tên thôn sau khi mở tỉnh giữ riêng.** Bản đầu có dùng; ở tỉnh giữ riêng nó chỉ hơn ở 45% số thôn, tức không hơn vòng 2 km
   của R-11.
3. Không dùng ở xã bán kính tới 3 km, vì ở tỉnh phát triển nó không hơn vòng tròn (2,1 so với 2,2 km²). Ở tỉnh giữ riêng nó lại hơn với
   tên xã mới (3,7 so với 8,6 km²); chưa đổi quyết định theo số này, vì đổi theo dữ liệu giữ riêng thì số đo không còn giá trị. Chỉ
   1 trong 102 xã của Đắk Lắk thuộc loại này.
4. Câu báo nói rõ khoảng 3 trong 10 nhà nằm ngoài cả hai phần. Ở tỉnh phát triển hai phần chứa 84% tới 86% nhà, nhưng ở tỉnh giữ riêng chỉ
   68% tới 71%, nên lấy số thấp.

**Phương án đã loại.** Gọi kết quả là xác suất: hai con số ở mục 4 cho thấy nó chưa được hiệu chuẩn qua các tỉnh. Dùng lớp ngập để
thu hẹp vùng: lớp ngập trong repo là minh họa, và người gọi ở ngoài vùng ngập vẽ sẵn sẽ bị bỏ sót.

**Giới hạn.** Địa chỉ thật trên OpenStreetMap thường ở nơi đông dân, nên số đo nghiêng về phía có lợi. Người ở rẫy, trên thuyền, trên
đường không được tính. Ảnh vệ tinh thiếu nhà bị cây che và có cả nhà kho. Phép đo coi mọi nhà như nhau, không xét nhà nào ngập.

## Câu hỏi cho trưởng nhóm (giả định mặc định đang dùng)

1. Nguồn ranh giới xã cho GĐ1 (R-06). **Đã chốt 23/12/2026**: COD-AB của OCHA, CC BY-IGO 3.0, cùng nguồn với ranh tỉnh trên
   web.
2. Vòng bất định trên web: spec F12 (`specs/012-operator-console/tasks.md`) đã có T034 (GĐ0, vòng 3 km cho tọa độ tâm
   xã) và T036 (GĐ1, vẽ theo `uncertainty_m`). Phiên rà ngày 10/12/2026 đã bỏ phần vẽ vòng khỏi T018 của F08 để không
   làm hai lần. F12 còn T029 và T035 (GĐ1) tính `uncertainty_m` ở máy chủ, trùng T013, T014, T016, T017 của F08 (GĐ0).
   Mặc định: F08 tính bán kính, cờ chính xác và Plus Code ở máy chủ; F12 vẽ. Đã xử lý khi tích hợp ngày 10/12: F12 bỏ
   T035 và đổi T029 thành kiểm thử đọc kết quả hàm của F08.
3. Hỏi lại thừa khi người ở phường Phú Yên chỉ viết "Phú Yên" (R-03). Mặc định: chấp nhận hỏi lại.
4. Ngưỡng 15 km, sàn 3 km, 100 m. **Đã trả lời 23/12/2026**: dùng ngưỡng theo cỡ xã và bán kính C2 (R-02, R-04). T033
   đã đo hai ngưỡng này trên nhà thật (R-02, R-04) và giữ nguyên; danh sách tên cũ không có tọa độ nên không dùng được
   cho việc này. 100 m chỉ quyết định cờ `precise` gửi bàn trực, không gán xã hay gộp sự vụ, nên giữ.
5. Bản vá ở bước định vị cho tọa độ ngoài địa bàn là T018 của F01 (Vai D); F08 chỉ viết kiểm thử (T006). Mặc định:
   giữ cách chia này.
