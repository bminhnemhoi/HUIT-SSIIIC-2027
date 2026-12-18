# ADR-0009: Cổng dịch vụ bản đồ; Goong REST V2 là nguồn trực tuyến tùy chọn

- **Trạng thái:** Đề xuất
- **Ngày:** 2026-12-10
- **Người quyết định:** Trưởng nhóm; Backend/điều phối; Frontend/bản đồ; AI/dữ liệu (chờ duyệt trong pull request)
- **Liên quan:** hiến pháp nguyên tắc V, VI, VII, VIII, IX; ADR-0004, ADR-0006, ADR-0007, ADR-0008; luật
  POL-007 (`docs/POLICY.md`); bản mô tả dự án mục 7.4 và 9.1

## Bối cảnh và vấn đề

Vị trí là chỗ yếu nhất của tin kêu cứu. Bộ giải cục bộ (`geo/admin.py`: `vietnamadminunits` cộng danh bạ
xã cũ và mới) đổi được tên đơn vị cũ sang xã mới và trả về tâm xã, nhưng không biết thôn, xóm hay số nhà. Bán
kính tương đương của một xã mới ở Đắk Lắk có trung vị khoảng 6,65 km, lớn nhất 18,9 km (tính từ diện tích xã
trong dữ liệu của `vietnamadminunits`, ngày 10/12/2026). Bộ giải điều động ước lượng thời gian bằng đường chim
bay × 1,4 ÷ tốc độ; ma trận OSRM tính sẵn ở ADR-0004 chưa có.

Goong (goong.io) là dịch vụ bản đồ trong nước. REST API V2 trả kết quả theo địa giới mới hai cấp, và trả kèm
tên đơn vị cũ khi xin `has_deprecated_administrative_unit=true`. Đội đã gọi thử bằng khóa của đội ngày
10/12/2026. Gợi ý cho "hoa thinh tay hoa" trả về xã Hòa Thịnh và bốn thôn của xã (Canh Tịnh, Mỹ Hoà, Mỹ Cảnh,
Phú Hữu); mỗi kết quả có cả xã mới lẫn xã, huyện, tỉnh cũ. Distance Matrix trả thời gian đi ô tô. Đây là ba
thứ dữ liệu cục bộ không có: tên thôn, gợi ý khi gõ, và thời gian đi đường bộ thật.

Đổi lại, Goong cần mạng, trong khi demo phải chạy OFFLINE (bất biến 7). Tọa độ người kêu cứu là dữ liệu cá
nhân nhạy cảm. Khóa REST truyền qua tham số URL. Khóa của đội có hạn mức 1.000 lượt/ngày. Điều khoản công khai
của Goong không nói gì về API hay bộ đệm.

Câu hỏi: có dùng Goong không, dùng ở chỗ nào, và cần rào chắn nào để không phá các bất biến 3, 6, 7 và 8?

## Yếu tố quyết định

- Demo 12/12 vẫn chạy OFFLINE với kết quả như cũ; dịch vụ ngoài tắt theo mặc định.
- Không gửi dữ liệu cá nhân (tên, số điện thoại, nội dung tin, tọa độ) ra ngoài khi chưa có căn cứ pháp lý.
- Mọi lượt gọi ra ngoài đi qua policy-as-code và để lại dấu vết trong nhật ký, không ghi dữ liệu thô.
- Nhãn nguồn trung thực: `local`, `cached` hoặc `live`.
- Khóa không lộ ở log, thông báo lỗi, phản hồi API, nhật ký, bộ đệm hay lịch sử git.
- Không trói vào một nhà cung cấp; không thêm phụ thuộc mới.
- Không chặn tiếp nhận: không gọi mạng khi đang giữ khóa kho.
- Kiểm soát được chi phí và hạn mức.

## Các phương án đã xem xét

1. **Chỉ dữ liệu cục bộ** (hiện trạng): tâm xã từ `vietnamadminunits`, thời gian theo đường chim bay.
2. **Gọi Goong ngay trong bước giải vị trí** (`locate()` trong đồ thị tiếp nhận).
3. **Một cổng (port) trong `geo/`, Goong REST V2 là adapter tùy chọn chỉ dùng khi ONLINE.** Mỗi lượt gọi qua
   các cổng an toàn và diễn ra ngoài khóa kho. Kết quả là ứng viên để người trực chọn. Bộ đệm chỉ tồn tại lúc
   chạy.
4. **Dùng cả nền bản đồ Goong** (style, tiles) trên giao diện web.
5. **Nhà cung cấp khác hoặc tự host:** Vietmap, TrackAsia; Nominatim hoặc Photon chạy trên dữ liệu OSM.

## Quyết định

Chọn **phương án 3**. Phương án 5 là đường thay thế, cắm vào cùng một cổng.

**Cổng và adapter** (`backend/src/cuunan/geo/`):

- `ports.py`: kiểu dữ liệu không phụ thuộc nhà cung cấp (`GeoCandidate`, `Suggestion`, `GeoStatus`) và các
  Protocol geocode, gợi ý, reverse. Mọi kết quả mang `source` (`local`, `cached`, `live`), `provider`,
  `resolution` và `uncertainty_m`.
- `online/goong.py`: `GoongClient` gọi `/v2/geocode`, `/v2/place/autocomplete`, `/v2/place/detail` và
  `/v2/distancematrix` bằng `httpx` đã có. Luôn xin `has_deprecated_administrative_unit=true`. Bỏ qua
  `plus_code` của Goong vì đó không phải Open Location Code chuẩn và vẫn mang tên đơn vị cũ.
- `cache.py`: `GeoCache`, bộ đệm lúc chạy.
- `service.py`: `GeoService`, nơi duy nhất quyết định có gọi ra ngoài hay không.
- `matrix.py`: cổng `RoutingMatrix` gồm `HaversineMatrix` (mặc định, số y hệt bộ giải cũ), `GoongMatrix`
  (chỉ đội đường bộ) và `PrefetchedMatrix` (kết quả lấy sẵn ngoài khóa kho).

**Khi nào gọi trực tiếp.** Phải đủ cả ba điều kiện:

- `CUUNAN_GEO_PROVIDER=goong`;
- đã đặt `CUUNAN_GOONG_API_KEY`;
- `CUUNAN_MODE=ONLINE`, hoặc `DEGRADED` kèm `CUUNAN_GEO_LIVE_IN_DEGRADED=true`.

Ở OFFLINE, máy khách Goong không được tạo. Giá trị mặc định là `none`, nên demo 12/12 không đổi.

**Mỗi lượt gọi qua đủ các cổng, theo thứ tự:** cấu hình và chế độ → bộ ngắt mạch → trần lượt gọi trong ngày →
`PolicyEngine.check` với hành động `GOI_DICH_VU_BAN_DO` (POL-007). Không gọi mạng khi đang giữ
`center.store.lock`: chụp dữ liệu dưới khóa, gọi ngoài khóa, ghi kết quả dưới khóa.

**Những gì được gửi ra ngoài:**

- *Ứng viên vị trí của một sự vụ.* Truy vấn dựng từ thẻ địa danh có cấu trúc: tên thôn (bắt bằng mẫu sau
  "thôn", "xóm", "buôn", "khu phố"…), xã mới và tỉnh do danh bạ cục bộ giải, có thể thêm xã và huyện cũ.
  Trước khi tách thẻ, số điện thoại và email bị che, cụm "danh xưng + tên" và họ tên đầy đủ bị gỡ. Tên thôn
  dừng ở họ phổ biến, ở tên đệm Văn/Thị, ở tên xã đã biết, tối đa 2 tiếng (+ một số); thôn đánh số giữ từ chỉ
  loại ("Thôn 2") và chỉ nhận kết quả Goong trùng nguyên từ. Không gửi nguyên văn tin. Tin không có tên thôn
  thì không gọi. Tối đa 4 lượt gọi cho mỗi lần lấy ứng viên, do người trực bấm (`POST`, ghi tên người yêu cầu).
- *Ô tìm địa chỉ của bàn trực* (`GET /api/geo/suggest?live=true`). Chuỗi người trực gõ, từ 3 ký tự trở lên,
  được gửi sau khi qua POL-007; POL-007 chặn cả tọa độ hay Plus Code dán vào ô này khi chưa cho phép gửi tọa
  độ. Gợi ý Goong chỉ chạy khi yêu cầu có danh tính người trực. Mặc định `live=false`: chỉ danh bạ cục bộ,
  biểu mẫu của người dân luôn dùng cách này.
- *Tọa độ*, chỉ khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` (mặc định tắt), làm tròn 4 chữ số thập phân (khoảng
  11 m). Có hai chỗ dùng: reverse geocode cho sự vụ đã có tọa độ, và ma trận cho đội đường bộ.

**Goong đề xuất, người trực quyết định.** Kết quả Goong là ứng viên, kèm:

- cờ `in_commune`: có khớp xã đã giải từ tin không (so tên đã bỏ dấu, cả tên mới lẫn tên cũ);
- khoảng cách tới điểm hiện tại của sự vụ;
- bán kính bất định theo độ phân giải: số nhà hoặc đường 100 m; thôn 1.000 m; xã bằng bán kính tương đương
  của xã.

Kết quả nằm ngoài khung địa bàn hoạt động bị loại. Mã xã vẫn lấy từ bộ giải cục bộ. Goong không bao giờ cho
độ phân giải `toa_do` và không tự sửa vị trí sự vụ. Người trực chọn một ứng viên qua `POST
/api/incidents/{id}/location` với `source=goi_y_dia_chi`, và nhật ký ghi lại nguồn gốc.

**Chuỗi dự phòng.** Danh bạ cục bộ luôn chạy. Sau đó lần lượt: bộ đệm còn hạn (nhãn `cached`, dùng được cả ở
OFFLINE) → Goong (nhãn `live`) nếu qua đủ cổng → nếu không được thì trả kết quả cục bộ kèm lý do (`note_vi`).
Với ma trận: lỗi bất kỳ thì cả nhóm đội đường bộ quay về đường chim bay, một cách tất định, và lý do được ghi
trong `closures_snapshot`. Cặp điểm Goong báo không có đường thì riêng cặp đó dùng ước lượng. Ca nô và đi bộ
luôn dùng đường chim bay.

**Bộ đệm chỉ lúc chạy.** Tệp `backend/.state/geo_cache.json` (bị `.gitignore` loại trừ), hạn 24 giờ, khóa là
`sha256(loại|nhà cung cấp|truy vấn đã chuẩn hóa)`, ghi nguyên tử. Tệp không chứa khóa API hay truy vấn thô.
Không đưa kết quả Goong vào `data/` hay git, và không tải trước hàng loạt để chạy OFFLINE cho tới khi Goong
đồng ý bằng văn bản (xem mục pháp lý bên dưới).

**Hạn mức và ngắt mạch:**

- Trần riêng của hệ thống: `CUUNAN_GEO_DAILY_LIMIT=800` lượt/ngày, dưới hạn mức 1.000 lượt/ngày của khóa
  (`X-RateLimit-Limit` đo ngày 10/12/2026). Bộ đếm về 0 lúc 0 giờ giờ Việt Nam. Hệ thống cũng dừng khi
  `X-RateLimit-Remaining` báo đã hết.
- Ngắt mạch: sau 3 lỗi liên tiếp (`CUUNAN_GEO_BREAKER_FAILS`) thì ngừng gọi 300 giây
  (`CUUNAN_GEO_BREAKER_COOLDOWN_S`). Lỗi khóa (`API_KEY_INVALID`, `API_KEY_UNAUTHORIZED`, `API_KEY_MISSING`,
  `REQUEST_DENIED`) và vượt hạn mức (HTTP 429) làm ngắt ngay.
- Thời gian chờ mỗi lượt: 3 giây (`CUUNAN_GEO_TIMEOUT_S`).
- Ma trận: chia khối 10 × 10 vì tài liệu Goong không công bố kích thước tối đa; tối đa 10 lượt gọi cho mỗi
  lần đề xuất; các lượt cách nhau ít nhất 0,25 giây vì Goong giới hạn khoảng 5 lượt/giây.

**Khóa:**

- Kiểu `SecretStr`, chỉ đặt trong `backend/.env`. Trình duyệt không bao giờ giữ khóa; web gọi qua backend.
- `GoongError` chỉ chứa mã lỗi và câu tiếng Việt, không chứa URL. Bộ lọc log xóa `api_key=` khỏi bản ghi của
  httpx.
- `/health` và `/api/geo/status` chỉ hiện "đã đặt (N ký tự)".
- `.gitleaks.toml` thêm ba luật bắt khóa Goong.
- Lộ khóa thì thu hồi và cấp khóa mới ở account.goong.io.

**Nhật ký quyết định:**

- `GEO:CANDIDATES`, mỗi lần lấy ứng viên cho một sự vụ: nhà cung cấp, các nguồn, băm SHA-256 của từng truy
  vấn, số kết quả, số lượt gọi, số lần trúng bộ đệm. Không ghi truy vấn thô. Không ghi từng lần gõ trong ô
  gợi ý.
- `POLICY:CHAN` khi POL-007 chặn: mã luật và lý do, không có truy vấn.
- `SET_LOCATION` ghi nguồn gốc vị trí: `ghim` hoặc `goi_y_dia_chi`, nhà cung cấp, nhãn, mã địa điểm.
- `PLAN:DE_XUAT` ghi `closures_snapshot` theo từng phương tiện, và mục `routing` chỉ gồm số đếm, không có tọa
  độ.

**Không dùng nền bản đồ Goong.** Khóa của đội là "API Key" cho REST. Gọi style `tiles.goong.io` bằng khóa này
trả 403 `API_KEY_UNAUTHORIZED` (thử ngày 10/12/2026). Tiles cần một "Map Key" riêng, cần mạng, làm lộ khóa
trong trình duyệt, và điều khoản chưa cho tải trước. Nền bản đồ vẫn là PMTiles cục bộ (ADR-0006).

**Không phải phụ thuộc mới.** Goong là dịch vụ; mã gọi bằng `httpx` đã có. `tools/check_licenses.py` không
kiểm được điều khoản của một dịch vụ, nên điều khoản được duyệt tay trong ADR này và ghi vào
`docs/KHAI-BAO-SU-DUNG-AI.md`.

## Hệ quả

**Tích cực**

- Khi có mạng: ứng viên vị trí cấp thôn kèm tên đơn vị cũ và mới, gợi ý địa danh khi gõ, thời gian đi ô tô
  thật cho đội đường bộ.
- Khi không có mạng: hành vi và kế hoạch điều động y như trước. Điều này được kiểm bằng bộ kế hoạch S1 đóng
  băng.
- Đổi nhà cung cấp (Vietmap, TrackAsia, Photon tự host) chỉ cần viết một adapter mới.
- Mọi lượt gọi qua POL-007 và để lại dấu vết kiểm toán được mà không lưu dữ liệu thô.

**Tiêu cực và rủi ro**

- Hạn mức 1.000 lượt/ngày dễ bị chạm khi tập dượt. Mỗi truy vấn chưa có trong bộ đệm tốn 1 lượt, kể cả khi
  người trực gõ trong ô gợi ý. Vượt hạn mức phía Goong trả HTTP 429. Tài khoản trả trước bị tự vô hiệu hóa khi
  số tiền tạm tính vượt 25% số dư.
- Chi phí khi vượt gói miễn phí, tính bằng USD cho 1.000 lượt ở bậc dưới 100.000 lượt/tháng: Autocomplete
  1,40; Place Detail 7,00; Forward Geocoding 3,50; Reverse Geocoding 1,50; Distance Matrix 2,50 (đọc ngày
  10/12/2026). Mỗi lần tìm một thôn tốn 1 lượt gợi ý và tối đa 2 lượt Place Detail.
- Thời gian của Goong là thời gian đi trên đường bình thường, không biết vùng ngập. Directions V2 không có
  tham số tránh vùng. F23 vẫn cần Valhalla.
  - Cập nhật 18/12/2026 (F23 T032, AC-F23-14, FR-015): khi lớp chặn có đa giác trong vùng hoạt động, đội đường bộ
    không dùng ma trận Goong. Hệ thống không gọi mạng và dùng ước lượng đường chim bay; nhãn ghi "không dùng Goong:
    lớp chặn có vùng ngập trong vùng hoạt động, Goong chưa tránh vùng ngập". Goong chỉ được dùng khi lớp chặn rỗng.
- Độ phủ và độ chính xác cấp thôn ở vùng Phú Yên cũ **chưa được đo**; mới có một truy vấn thử. Mọi con số
  độ chính xác phải gắn `[Mục tiêu]` cho tới khi đo trên tập địa danh công khai thật.
- Khi ONLINE, chuỗi người trực gõ vào ô tìm địa chỉ rời khỏi máy. POL-007 chặn số điện thoại, email và cụm
  "danh xưng + Tên", nhưng không bắt được tên viết trơn không kèm danh xưng. Người trực cần được hướng dẫn chỉ
  gõ địa danh.
- POL-007 cố ý bắt rộng nên có thể chặn nhầm một địa danh bắt đầu bằng danh xưng, ví dụ "Bà Rịa".
- Khóa REST đi trong URL. TLS bảo vệ trên đường truyền, nhưng máy chủ Goong lưu chi tiết từng lượt gọi (trang
  hóa đơn cho xuất danh sách lượt gọi).
- Điều 3.8 của EULA cấm tạo điều kiện cho người khác trong cùng mạng hay hệ thống nhiều người dùng sử dụng phần
  mềm; điều 3.9 cho Goong chấm dứt thỏa thuận không cần báo trước. **Chưa rõ** điều này có áp dụng cho API
  không. Nếu có, một trung tâm dùng chung một khóa là có rủi ro.
- Pháp lý: xem mục dưới. Trước khi dùng dữ liệu thật phải có hợp đồng xử lý dữ liệu.

## Pháp lý và điều khoản của Goong

Mọi nguồn đọc ngày 10/12/2026. Văn bản luật đọc từ hethongphapluat.com và luatvietnam.vn, **chưa đối chiếu
Công báo**; phải đối chiếu trước khi trích vào hồ sơ thi. Đây là ghi chép của đội, không phải tư vấn pháp lý.

| Dữ kiện | Hệ quả cho dự án | Nguồn |
|---|---|---|
| Goong do Công ty CP Công nghệ và Dịch vụ IMAP (trụ sở Hà Nội) vận hành | Nhà cung cấp trong nước; có thể ký hợp đồng theo luật Việt Nam | [goong.io/bang-gia](https://goong.io/bang-gia/) |
| Máy chủ "được đặt tại Việt Nam và Singapore"; bản tiếng Anh ghi "DC & DR located in Vietnam and Singapore". Chính sách bảo mật không nói lượt gọi nào được xử lý ở đâu | Có thể phát sinh chuyển dữ liệu xuyên biên giới (Luật 91/2025 Đ20 k1). **Chưa kiểm chứng** lượt gọi của đội được xử lý ở đâu | [goong.io](https://goong.io/), [goong.io/en](https://goong.io/en/) |
| Trang "Điều khoản" là EULA cho phần mềm dẫn đường GOONG MAPS, không phải điều khoản API. Điều 2.2: mục đích cá nhân phi thương mại. Điều 3.7: một bản sao dự phòng. Điều 3.8: cấm truy cập trực tiếp dữ liệu và cấm dùng dữ liệu ngoài Hệ thống Định vị. Điều 6.1: Goong được dùng thông tin kỹ thuật cho tiếp thị. Điều 9.4: dữ liệu chỉ mang tính tham khảo. Không có điều nào về khóa API, bộ đệm, dùng ngoại tuyến hay ghi công | Không có căn cứ công khai để tải trước tiles hay kết quả geocode cho chạy OFFLINE. **Phải hỏi Goong bằng văn bản trước mọi việc tải trước.** Câu hỏi cũng nêu bộ đệm 24 giờ lúc chạy | [goong.io/dieu-khoan](https://goong.io/dieu-khoan/), [goong.io/en/terms](https://goong.io/en/terms/) |
| Chính sách bảo mật là mẫu chung cho ứng dụng (sửa ngày 28/09/2024): có thể lưu "bất kỳ thông tin nào bạn nhập", không cam kết thời hạn xóa, không nhắc Luật 91/2025 hay NĐ 356/2025 | Không thay được thỏa thuận xử lý dữ liệu | [goong.io/chinh-sach-bao-mat](https://goong.io/chinh-sach-bao-mat/) |
| NĐ 356/2025/NĐ-CP Đ4 k1 đ.h: "vị trí của cá nhân được xác định qua dịch vụ định vị" là dữ liệu cá nhân **nhạy cảm**. Đ3 k4, k7: nơi ở hiện tại, địa chỉ liên hệ và số điện thoại là dữ liệu cơ bản | Tọa độ người kêu cứu mặc định không được gửi ra ngoài (`CUUNAN_GEO_ALLOW_COORDS_ONLINE=false`) | [luatvietnam.vn](https://luatvietnam.vn/dan-su/nghi-dinh-356-2025-nd-cp-quy-dinh-chi-tiet-luat-bao-ve-du-lieu-ca-nhan-422896-d1.html) |
| Luật 91/2025/QH15 Đ2 k8 và Đ37 k2 đ.a: bên xử lý chỉ được tiếp nhận dữ liệu cá nhân sau khi có thỏa thuận hoặc hợp đồng xử lý. NĐ 356 Đ7 k1: thỏa thuận phải có 7 nội dung bắt buộc. Đ7 k2: chuyển dữ liệu nhạy cảm phải có bảo mật vật lý, mã hóa và ẩn danh | Gửi địa chỉ hay tọa độ của người dân thật cho Goong cần hợp đồng xử lý dữ liệu ký **trước**. Chưa biết Goong có ký loại thỏa thuận này không | [Luật 91 Đ37](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-37), [NĐ 356](https://luatvietnam.vn/dan-su/nghi-dinh-356-2025-nd-cp-quy-dinh-chi-tiet-luat-bao-ve-du-lieu-ca-nhan-422896-d1.html) |
| Luật 91 Đ20 k1 đ.c: dùng nền tảng ngoài lãnh thổ để xử lý dữ liệu thu thập ở Việt Nam là chuyển xuyên biên giới. Đ20 k2: phải gửi hồ sơ đánh giá tác động cho cơ quan chuyên trách trong 60 ngày. Đ20 k6 đ.a: miễn cho cơ quan nhà nước có thẩm quyền. NĐ 356 Đ17 k3 đ.c: miễn hồ sơ trong tình huống khẩn cấp, khi thực sự cần để bảo vệ tính mạng | Ngoại lệ khẩn cấp hẹp, khó áp cho việc gửi mọi truy vấn một cách thường xuyên | [Luật 91 Đ20](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-20) |
| Luật 91 Đ19 k1 đ.a và đ.c: được xử lý không cần đồng ý để bảo vệ tính mạng trong trường hợp cấp bách, hoặc để phục vụ hoạt động của cơ quan nhà nước. Đ19 k2 vẫn đòi cơ chế giám sát gồm 4 nội dung | Là căn cứ cho hệ thống cứu nạn khi thí điểm. Điểm đ.c chỉ áp dụng khi bên xử lý là cơ quan nhà nước | [Luật 91 Đ19](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-19) |
| Luật 91 Đ2 k1: dữ liệu đã khử nhận dạng không còn là dữ liệu cá nhân. Luật 91 và NĐ 356 có hiệu lực từ 01/01/2026 | Demo bằng dữ liệu tổng hợp nằm ngoài phạm vi luật | [Luật 91 Đ2](https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-2) |

**Việc phải làm trước khi bật Goong với dữ liệu thật:**

1. Hỏi Goong bằng văn bản:
   - có được lưu đệm kết quả, tải trước kết quả hay tiles để chạy ngoại tuyến không;
   - lượt gọi được xử lý ở Việt Nam hay Singapore;
   - Goong có ký thỏa thuận xử lý dữ liệu đủ 7 nội dung của NĐ 356 Đ7 k1 không;
   - điều 3.8 của EULA có áp dụng cho API không.
2. Ký hợp đồng xử lý dữ liệu. Đội đề xuất UBND xã là bên kiểm soát, nhà vận hành hệ thống và Goong là bên xử
   lý. Đây là suy luận, chưa có ý kiến pháp lý.
3. Đo độ phủ cấp thôn trên 20–30 địa danh công khai thật ở vùng Phú Yên cũ trước khi đưa con số nào lên slide.

## Xác nhận tuân thủ

- `tests/test_geo_service.py`:
  - OFFLINE không bao giờ tạo máy khách; DEGRADED chỉ dùng bộ đệm nếu chưa bật;
  - chỉ gửi thẻ địa danh có cấu trúc, đã gỡ tên và che số điện thoại;
  - tối đa 4 lượt gọi mỗi lần lấy ứng viên; tin không có tên thôn thì không gọi;
  - reverse geocode cần bật gửi tọa độ;
  - trần lượt gọi trong ngày và mốc 0 giờ giờ Việt Nam; ngắt mạch; khóa sai không bị lộ.
- `tests/test_api_geo.py`: khóa không có trong bất kỳ phản hồi nào; gọi mạng diễn ra ngoài khóa kho; dòng
  nhật ký `GEO:CANDIDATES` chỉ chứa băm; `SET_LOCATION` có nguồn gốc.
- `tests/policy/test_pol_007_geo_service_pii.py`: POL-007 chặn đúng; dòng nhật ký `POLICY:CHAN` không chứa
  truy vấn.
- `tests/test_geo_goong.py`, `tests/test_geo_cache.py`: thông báo lỗi không chứa URL hay khóa; log của httpx
  đã xóa khóa; bộ đệm không chứa khóa hay truy vấn thô.
- `tests/test_dispatch_baseline.py`: với cấu hình mặc định, kế hoạch S1 giống hệt bộ giải trước khi tách cổng
  ma trận. `tests/test_geo_matrix.py`, `tests/test_center_routing.py`: ma trận Goong được lấy ngoài khóa kho
  và quay về đường chim bay khi lỗi.
- Mọi kiểm thử dùng `httpx.MockTransport` và khóa giả. Không kiểm thử nào gọi `rsapi.goong.io`.
- `uv run cuunan-geo-check`: người vận hành tự kiểm khóa bằng 2–3 lượt gọi thật.
- gitleaks chạy ở pre-commit và CI với `.gitleaks.toml`.
- Trước mỗi buổi demo OFFLINE: `GET /api/geo/status` phải trả `"active": false`.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Chỉ cục bộ | Chạy OFFLINE; không chi phí; không rủi ro pháp lý | Chỉ tới tâm xã; không gợi ý được thôn; thời gian theo đường chim bay |
| 2. Goong trong `locate()` | Đơn giản | Gọi mạng khi giữ khóa kho, chặn tiếp nhận và SSE; mất mạng là tê liệt (trái bất biến 7); gửi nhiều hơn mức cần |
| 3. Cổng + Goong tùy chọn | Thêm thôn và thời gian đi thật khi có mạng; OFFLINE không đổi; đổi nhà cung cấp dễ; có POL-007 và nhật ký | Thêm mã và cấu hình; còn việc pháp lý trước khi dùng dữ liệu thật |
| 4. Nền bản đồ Goong | Nền chi tiết của nhà cung cấp trong nước | Cần Map Key riêng và cần mạng; lộ khóa trong trình duyệt; điều khoản chưa cho tải trước |
| 5a. Vietmap | Có API chuyển đổi địa chỉ cũ sang mới; 60.000 giao dịch miễn phí | Ma trận tính n × m giao dịch; trang chủ không nêu nơi đặt máy chủ |
| 5b. TrackAsia | Có tham số `new_admin`, `include_old_admin`; có bản on-premise | Máy chủ ở Việt Nam và Singapore; giá on-premise phải liên hệ |
| 5c. Nominatim hoặc Photon tự host | Chạy cục bộ, không gửi dữ liệu ra ngoài | Nominatim dùng GPL-3.0, chỉ được chạy như dịch vụ riêng (ADR-0007); Photon tốn tài nguyên; dữ liệu thôn trong OSM còn thiếu |

## Bằng chứng và tham khảo

- Gọi thử bằng khóa của đội ngày 10/12/2026:
  - phản hồi thành công có `X-RateLimit-Limit: 1000` và `X-RateLimit-Remaining`;
  - lỗi khóa trả HTTP 403 dạng `{"error": {"code": "API_KEY_INVALID" | "API_KEY_UNAUTHORIZED" | "API_KEY_MISSING"}}`;
  - style `tiles.goong.io` trả 403 `API_KEY_UNAUTHORIZED` với khóa REST;
  - gợi ý (autocomplete) không có tọa độ, phải gọi Place Detail;
  - Distance Matrix không có trường `status` ở cấp trên cùng.
- Tài liệu REST API V2:
  [Geocode V2](https://help.goong.io/kb/rest-api-v2/geocode-rest-api-v2/geocode-v2/) (cập nhật 16/03/2026);
  [Autocomplete V2](https://help.goong.io/kb/rest-api-v2/autocomplete-rest-api-v2/autocomplete-v2/) (24/02/2026);
  [Distance Matrix V2](https://help.goong.io/kb/rest-api-v2/distance-matrix-rest-api-v2/distance-matrix-v2/)
  (không công bố kích thước tối đa; phương tiện car, bike, motorcycle, truck);
  [Directions V2](https://help.goong.io/kb/rest-api-v2/directions-rest-api-v2/directions-v2/) (06/10/2025;
  không có tham số tránh vùng).
- Hai loại khóa, Map Key cho tiles và API Key cho REST:
  [hướng dẫn MapLibre](https://help.goong.io/kb/website-javascrip-api/maplibre/tich-hop-goong-map-sdk-vao-trang-web/).
- Hạn mức và giá:
  - [goong.io/bang-gia](https://goong.io/bang-gia/): gói miễn phí 30.000 lượt/tháng; cùng trang ghi cả "180
    truy vấn/phút" lẫn "5 truy vấn/s";
  - [các gói dịch vụ](https://help.goong.io/kb/tai-lieu-bo-sung/luu-y/goong-bao-gom-nhung-goi-dich-vu-nhu-the-nao/):
    khoảng 1.000 lượt/ngày, 5 lượt/giây;
  - [bảng giá API](https://help.goong.io/kb/tai-lieu-bo-sung/bang-gia/bang-gia-dich-vu-apis-ban-do/);
  - [câu hỏi thường gặp](https://help.goong.io/kb/qa/question/nhung-cau-hoi-thuong-gap-trong-qua-trinh-tich-hop-goong-map-api/):
    lỗi 429; tự vô hiệu hóa khi tạm tính vượt 25% số dư.
- Goong lưu chi tiết lượt gọi (cho xuất tối đa 10.000 bản ghi):
  [một số lưu ý khi sử dụng Goong](https://help.goong.io/kb/tai-lieu-bo-sung/luu-y/mot-so-luu-y-khi-su-dung-goong/).
- Địa giới mới:
  [thông báo API V2 ngày 26/06/2025](https://goong.io/goong-thong-bao-cap-nhat-du-lieu-ban-do-theo-sap-nhap-dia-gioi-hanh-chinh-2/);
  [tuyên bố cập nhật toàn bộ địa giới mới ngày 11/07/2025](https://goong.io/thay-doi-dia-gioi-hanh-chinh-va-bai-toan-du-lieu-van-hanh/)
  (văn bản tiếp thị, chưa phải bằng chứng về dữ liệu).
- Điều khoản, chính sách bảo mật và văn bản luật: xem bảng ở mục "Pháp lý và điều khoản của Goong".
- Phương án khác: [Vietmap](https://maps.vietmap.vn/docs/); [TrackAsia](https://docs.track-asia.com/);
  [Nominatim](https://nominatim.org/release-docs/latest/admin/Installation/) (GPL-3.0);
  [Photon](https://github.com/komoot/photon) (Apache-2.0).
- Bản mô tả dự án mục 7.4 đã ghi "Geocoder thương mại (Goong, VietMap, TrackAsia) làm dự phòng khi ONLINE".
