# Nghiên cứu (Phase 0): F22 — Lớp dự báo nguy cơ theo xã

**Ngày**: 2026-12-10 · **Đối chiếu mã**: commit `f79e2cc` · **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mỗi mục: quyết định, lý do, phương án bị loại. Mọi con số là [Mục tiêu] cho tới khi đo.

## R-01 Phạm vi GĐ0 và điều kiện cắt

**Quyết định**: GĐ0 chỉ có lớp tĩnh minh họa cho 11 xã của S1 (User Story 1). Làm sau khối bản đồ GĐ0 của F12 (nền
ngoại tuyến, móc kiểm thử, khóa khung nhìn, gom cụm, vòng bất định: T001, T002, T032, T033, T034 của
`specs/012-operator-console/tasks.md`). Lúc 12:00 ngày 11/12, Vai A xem khối đó: xong thì làm tiếp T004–T009 của F22;
chưa xong thì đổi nhãn User Story 1 và các việc của nó sang GĐ1, và buổi demo 12/12 nói F22 là kế hoạch Chung kết.
Hợp đồng và bộ nạp (T002, T003) vẫn nên làm ở GĐ0 vì là phần backend nhỏ, không chạm bản đồ.

**Lý do**: `docs/FEATURES.md` mục 2 xếp F22 vào GĐ0 ("Lớp tĩnh minh họa") nhưng mục 5.3 xếp F22 "sau 12/12, cho GĐ1",
và bảng demo của báo cáo mục 10.1 không có F22. Đối chiếu bản đồ ngày 10/12 ghi lớp nguy cơ "không bắt buộc cho 12/12".
Vai D đang gánh khối bản đồ GĐ0 của F12; thêm lớp trước khi khối đó xong là lấy giờ của phần bắt buộc.

**Phương án bị loại**: (a) bỏ hẳn GĐ0: mất cơ hội cho hội đồng thấy hướng "nơi sắp xấu đi" khi chi phí chỉ vài giờ;
(b) tính điểm thật ở GĐ0: chưa có dữ liệu mưa lưu sẵn (F10 làm ở GĐ1), điểm sẽ là số bịa trình bày như dự báo, trái
nguyên tắc "không trình bày mục tiêu như kết quả".

**Quyết định của Vai A** (ghi bù ngày 23/12/2026, vì dòng này bị bỏ trống lúc 12:00 ngày 11/12): cắt khỏi buổi demo 12/12.
Phần máy chủ đã gộp sau đó ở PR #127 (16/12). Phần web (T005, T008, T009) chuyển sang GĐ1, giao Vai D (`Towfienes`) làm
trước giờ đóng băng mã 05/01/2027; T027 chạy sau đó.

**Mức minh họa đặt thế nào** (T006): số đặt tay cho demo, không phải số đo hay dự báo, ghi trong
`data/tools/build_commune_risk_static.py`. Vùng trũng Tây Hòa, Đông Hòa mà S1 có nhiều tin ngập đặt cao (Xã Hòa Thịnh 0,8;
Xã Hòa Mỹ và Phường Hòa Hiệp 0,7); vùng giáp ranh ở giữa (Xã Sơn Thành, Xã Phú Hòa 1 0,5; Phường Tuy Hòa, Phường Phú Yên
0,4; Xã Ô Loan 0,3); trung du thấp (Xã Xuân Phước, Xã Đồng Xuân 0,2; Xã Sơn Hòa 0,1). Lớp này không bao giờ được chấm.

## R-02 Cách điểm xã vào tiêu chí R

**Quyết định**: R = max(R theo xu hướng nước, điểm xã), chỉ khi lớp có kiểu "đã tính", hợp lệ và đồng hồ nằm trong khoảng
hiệu lực. Ngoài ra R như hiện nay (`backend/src/cuunan/triage/scoring.py:150-152`).

**Lý do**: đề án mục 5.1 nói điểm "nâng tiêu chí nguy cơ xấu đi". Tin "nước đang lên" từ người trong cuộc là tín hiệu
trực tiếp hơn dữ liệu mưa theo xã; thay hẳn R bằng điểm xã (như chú thích ở `scoring.py:151`) sẽ để một xã điểm thấp kéo
R của ca đó từ 1,0 xuống, tức là lớp dự báo làm giảm khẩn cấp của một ca có người báo nước lên. Issue #13 mục 6.1:
"im lặng không được tính là an toàn"; tương tự, dự báo thấp không được tính là an toàn. Với max, trọng số R = 0,15 cho trần
cấu trúc: chênh lệch U do lớp ≤ 15 điểm.

**Phương án bị loại**: (a) thay hẳn: như trên; (b) cộng thêm vào U ngoài công thức: phá tổng trọng số bằng 1
(`backend/tests/test_triage.py::test_weights_sum_to_one`) và khó giải thích; (c) trung bình của hai giá trị: vẫn kéo R
xuống khi xã điểm thấp.

## R-03 Điểm vượt 1

**Quyết định**: điểm = min(1, p × e × (1 + n)); lưu `raw`, `capped`, p, e, n.

**Lý do**: công thức của danh mục vượt 1 ngay khi n ≥ 1 và p × e > 0,5. Cắt ở 1 giữ được nghĩa "trong [0, 1]" của
AC-F22-01 và vẫn đơn điệu theo từng thành phần. Lưu giá trị thô để người xem thấy hai xã cùng điểm 1,0 khác nhau thế nào.

**Phương án bị loại**: (a) chuẩn hóa theo xã cao nhất: điểm một xã đổi khi xã khác đổi, không ổn định giữa hai lần xem;
(b) hàm mũ 1 − e^(−x): khó giải thích cho cán bộ xã, khó kiểm bằng tay; (c) đổi công thức thành p × e × min(1, n/k): đổi
nghĩa của danh mục mà không cần thiết.

## R-04 Nguồn p và kiểu p

**Quyết định**: p lấy từ bảng mưa lưu sẵn theo xã của F10 (`data/reference/rainfall_s1.json`, T032 của
`specs/010-evidence-credibility/tasks.md`, nguồn ứng viên Open-Meteo). Hai kiểu:

- `tap_du_bao`: khi nguồn có tập dự báo nhiều thành viên, p = tỷ lệ thành viên có lượng mưa 6 giờ lớn nhất trong khoảng
  hiệu lực đạt ngưỡng T_cao.
- `xap_xi`: khi chỉ có một giá trị, p = min(1, max(0, (R6 − T_thap) / (T_cao − T_thap))) với R6 là lượng mưa 6 giờ lớn
  nhất trong khoảng hiệu lực; T_cao = 50 mm trong 6 giờ (cùng ngưỡng mưa của F10), T_thap = 25 mm trong 6 giờ
  [Mục tiêu]; giao diện ghi "mức vượt ngưỡng (xấp xỉ)", không ghi "xác suất".

Google Flood Forecasting chỉ dùng nếu Vai A quyết đăng ký danh sách chờ (câu hỏi mở). Sản phẩm ngập từ ảnh vệ tinh
(GFM, EMSR848) có sau khoảng 8 giờ, chỉ dùng để đối chứng sau sự kiện, không làm đầu vào p (đề án mục 5.6).

**Chốt khi làm T013** (24/12/2026, Claude, Minh chưa rà), ở `data/tools/build_commune_risk.py`:

- Khung 6 giờ nào giao với khoảng hiệu lực đều được tính, kể cả giao một phần. Còn đoạn nào của khoảng hiệu lực không có
  số mưa thì cả xã là "chưa có dữ liệu": lấy các khung còn lại sẽ ra một mức thấp mà không ai biết là thiếu số.
- Tập dự báo ghi ở khóa `mm_members` của từng khung (một số cho mỗi thành viên). Mỗi thành viên lấy khung lớn nhất của
  chính nó rồi mới so với T_cao.
- `data_time` của lớp là lúc bắt đầu khoảng hiệu lực. Phiên bản mang ngày lưu bảng mưa và tám ký tự băm nội dung, nên đổi số
  thì phiên bản tự đổi.
- Giấy phép nguồn mưa thật còn chờ (T029 của F10). Trong lúc chờ có bảng mưa do đội dựng,
  `data/reference/rainfall_s1_tong_hop.json`, và lớp tính từ bảng đó, `commune_risk_s1_tong_hop.json`. Lớp dựng mang tên riêng
  nên hệ thống không tự nạp; muốn xem thì đặt `CUUNAN_COMMUNE_RISK_FILE`. Công cụ từ chối ghi mưa dựng vào
  `commune_risk_s1.json`, tên mà hệ thống tự nạp lúc khởi động: số dựng không được hiện lên bàn trực như lớp đã tính khi chưa có
  người quyết.

**Lý do**: F10 đã có việc lưu sẵn mưa theo xã; dùng lại tránh hai công cụ lấy cùng dữ liệu. Ghi rõ kiểu p để không trình
bày một đường dốc tự đặt như xác suất thống kê.

**Phương án bị loại**: (a) gọi nguồn mưa trực tiếp lúc chạy: trái chế độ OFFLINE và FR-021; (b) mô hình học máy dự báo
ngập (kể cả hướng nghiên cứu JEPA ở báo cáo): ngoài phạm vi, không kiểm chứng kịp; (c) bản tin khí tượng thủy văn nhập
tay: giữ cho thí điểm, không có trong S1.

## R-05 Mức phơi nhiễm e

**Quyết định**: GĐ1 dùng bảng tổng hợp `data/reference/commune_exposure_s1.csv` (mã xã, e trong [0, 1], ghi chú cách đặt,
nhãn "tổng hợp"), do Vai E đặt theo vị trí tương đối với sông Đà Rằng và vùng trũng ven biển trong bối cảnh S1, ghi rõ
là giả định. Khi F08 có ranh giới xã và F10 có lớp ngập thật, e = tỷ lệ diện tích xã nằm trong vùng ngập lịch sử (việc
sau GĐ1).

**Lý do**: chưa có ranh giới xã, chưa có lớp ngập thật (lớp hiện có là tổng hợp và tự khẳng định bằng chứng cho phần lớn
sự vụ S1). Không dùng lớp ngập tổng hợp để tính e, tránh vòng tự khẳng định thứ hai.

**Phương án bị loại**: (a) e theo số hộ dễ tổn thương: phụ thuộc quyết định về sổ hộ (issue #13 mục 6.1, đang chờ
quyết), và đụng dữ liệu cá nhân; (b) e = 1 cho mọi xã: điểm chỉ còn p × (1 + n), mất ý nghĩa "phơi nhiễm".

## R-06 Định nghĩa n

**Quyết định**: n = số sự vụ của xã ở trạng thái "đang mở" theo định nghĩa của báo cáo tình hình
(`backend/src/cuunan/reports/sitrep.py:16`: mọi trạng thái trừ `RESOLVED`, `REJECTED`), bỏ sự vụ mà mọi tin đều là tin
chia sẻ lại; khi F10 có cờ "đồng loạt" thì bỏ cả sự vụ mang cờ đó. Đếm tại lúc chấm, theo mã xã mới, gồm cả sự vụ đang
được chấm.

**Lý do**: dùng chung một định nghĩa với báo cáo để con số trên bản đồ và trong báo cáo khớp nhau. Bỏ tin chia sẻ lại vì
một đợt dán lại hàng loạt có thể đẩy điểm một xã lên trần (một đường thao túng). Không có gì bị "loại": sự vụ chia sẻ lại
vẫn ở hàng đợi, chỉ không được tính vào n.

**Phương án bị loại**: (a) chỉ đếm `TRIAGED`, `ASSIGNED`: bỏ sót ca đang chờ thông tin hay chờ duyệt; (b) đếm số tin thay
vì số sự vụ: tin trùng làm phồng n.

## R-07 Khoảng hiệu lực và đồng hồ

**Quyết định**: tệp lớp đã tính có `valid_from`, `valid_to`; mặc định bằng cửa sổ dữ liệu của S1 (18:00 ngày 19/11/2025
tới 06:00 ngày 21/11/2025, `data/scenarios/S1-dong-dak-lak-2025-11/scenario.json`). Chấm chỉ dùng điểm khi đồng hồ của bộ
điều phối (`CommandCenter.now()`, bộ phát lại đặt qua `set_clock`) nằm trong khoảng đó. Bản đồ vẫn vẽ lớp ngoài thời hạn,
mờ, ghi "ngoài thời hạn".

**Lý do**: buổi demo dùng đồng hồ của bộ phát lại (năm 2025) nên lớp có hiệu lực trong phát lại; tin gửi trực tiếp ở hội
trường mang đồng hồ thật (năm 2026) nên không bị nâng R bởi dữ liệu mưa của một năm trước. Đây là hành vi trung thực.

**Phương án bị loại**: (a) không có khoảng hiệu lực: dữ liệu cũ một năm vẫn nâng R; (b) ẩn lớp khi hết hạn: người xem
không biết vì sao lớp biến mất.

## R-08 Không chấm lại hàng loạt khi nạp lớp

**Quyết định**: nạp lớp (lúc khởi động) không gọi `_retriage` cho sự vụ nào. Điểm mới có hiệu lực ở lần chấm lại tự nhiên
tiếp theo (tin mới, gọi lại, ghim vị trí, duyệt, vòng chấm lại định kỳ GĐ1 của F11).

**Lý do**: chấm lại hàng loạt là một hành động do lớp kích hoạt, trái AC-F22-02; nó còn sinh hàng loạt bản ghi `TRIAGE`
không gắn với thông tin mới nào.

**Phương án bị loại**: chấm lại mọi sự vụ mở khi nạp: như trên.

## R-09 Giấy phép và ghi công dữ liệu

**Quyết định**: tệp lớp mang `source`, `license`, `attribution`. Cửa sổ chi tiết hiện câu ghi công (AC-F22-19). Lớp minh họa
ghi `source = "tổng hợp của đội"`, `license = "CC-BY-4.0"`. Vai A kiểm lại điều khoản của nguồn mưa F10 chọn và chép câu ghi
công đúng nguyên văn (T011).

**Lý do**: ADR-0007 yêu cầu ghi công trên giao diện với dữ liệu CC BY 4.0; đề án mục 5.6 liệt kê điều khoản của các nguồn.

**Bảng nguồn** (cập nhật 02/01/2027, Claude, Minh chưa rà). Kết luận giấy phép lấy từ F10 T029 và
`docs/minh-bach/ghi-cong.md`, không kiểm lại ở đây:

| Nguồn | Dùng ở F22 | Điều khoản | Câu ghi công | Kết luận |
|---|---|---|---|---|
| Open-Meteo (qua F10) | p | CC BY 4.0, API miễn phí chỉ cho dùng phi thương mại (F10 T029; `specs/010-evidence-credibility/research.md` R-05) | "Weather data by Open-Meteo.com" kèm liên kết https://open-meteo.com/ | **Được dùng.** Lớp đang chạy lấy mưa dựng (`rainfall_s1_tong_hop.json`), ghi "tổng hợp của đội"; đổi sang mưa thật thì trường `attribution` của tệp phải mang đúng câu này |
| Google Flood Forecasting | Không | CC BY 4.0; có danh sách chờ | Không cần | **Không dùng ở Chung kết**: chưa xin quyền truy cập và mã không gọi nguồn này. Muốn dùng khi thí điểm thì Vai A quyết lại |
| Copernicus EMSR848 (Sentinel-1) | Đối chứng sau sự kiện | Điều khoản Copernicus EMS bản sửa 07/06/2023, đọc 31/12/2026 | "Ngập: Copernicus EMSR848" ở ô ghi công của bản đồ | **Không làm đầu vào** của điểm nguy cơ |
| Ranh giới xã COD-AB của OCHA | Hình đa giác của lớp | CC BY-IGO 3.0 | "Ranh giới: OCHA, Cục Đo đạc, Bản đồ và Thông tin địa lý Việt Nam (CC BY-IGO 3.0)" | **Đang dùng**, câu hiện khi lớp bật |
| Bản tin khí tượng thủy văn | Không ở GĐ1 | Nhập tay | Không áp dụng | Để thí điểm |

## R-10 Bậc hiển thị, màu, vị trí lớp

**Quyết định**: ba bậc: thấp < 0,33; trung bình 0,33–0,66; cao ≥ 0,66 [Mục tiêu]. Một sắc độ (cam đậm dần), không dùng xanh
lá, không chữ "an toàn"; xã "chưa có dữ liệu" vẽ viền xám đứt, không tô. Ở GĐ0 và khi chưa có ranh giới: vòng tròn bán kính
cố định tại tâm xã, độ trong suốt cao, chèn trước lớp sự vụ đầu tiên (hiện là `inc-points`) để nằm dưới chấm sự vụ. Có ranh giới (GĐ1): tô đa giác,
cùng thang màu. Ngoài thời hạn: độ mờ giảm một nửa. Không dùng nhãn chữ trên bản đồ; thông tin đọc qua cửa sổ chi tiết dựng
bằng `textContent`.

**Lý do**: màu xanh lá đọc thành "an toàn", trái issue #13 mục 6.1. Bản đồ hiện không có bộ glyph khi thiếu gói nền nên
nhãn chữ có thể không hiện. Lớp đặt dưới chấm để không che sự vụ.

**Phương án bị loại**: (a) thang xanh–vàng–đỏ: xanh đọc là an toàn; (b) bản đồ nhiệt nội suy: tạo cảm giác chính xác giả
giữa các tâm xã.

## R-11 Quan hệ với tính năng khác

- **F08**: lớp khóa bằng mã xã mới; F22 không đoán xã từ tâm gần nhất (R-06 của F08: không dùng tâm gần nhất làm mã xã).
  Ranh giới `data/reference/communes.geojson` do F08 chọn (T025–T028 của `specs/008-admin-unit-location/tasks.md`).
- **F10**: bảng mưa lưu sẵn (T032 của F10), kiểm giấy phép (T029 của F10); lớp ngập tổng hợp có trọng số bằng 0. F22 không
  sinh bằng chứng và không đổi C (issue #13 mục 6.2: hai trục nguy hiểm và tin cậy tách nhau).
- **F11**: trọng số, ngưỡng chờ người θ1 và phiên bản mô hình xếp mức. F11 nâng phiên bản lên `mcda-v3` (T015 của F11); F22
  ghi thêm hậu tố cho phiên bản khi lớp được dùng, phối hợp với chủ F11 để không đụng nhau. Vòng chấm lại định kỳ GĐ1 của
  F11 (T034, T035 của F11) là lúc điểm mới có hiệu lực cho sự vụ không có tin mới.
- **F12**: bản đồ, móc kiểm thử `window.__cuunanMap` (T002 của F12), khối bản đồ GĐ0, nhãn nguồn lớp ngập (T058 của F12).
- **F14**: chia tầng P1 trong bộ giải (T009 của F14, kiểm thử `test_many_p2_never_outweigh_one_p1`). Vì lớp nâng U của
  P2, story 3 chỉ bật khi phần này đã gộp; chưa gộp thì cờ `commune_risk_in_triage` để tắt.
- **F01**: hàm giữ sàn P1 khi xếp lại (T020–T023 của F01). F22 không sửa lại.
- **F38** (chờ quyết): cờ "xã im lặng" cấp vùng. F22 chỉ có câu nhắc trong cửa sổ chi tiết.
- **Tích hợp địa chỉ trực tuyến** đang làm — nhánh `feat/goong-geo`: F22 không dùng.

## R-12 Đo trước và sau trên S1

**Quyết định**: phát lại S1 ở OFFLINE, chỉ quy tắc, lớp đã tính tắt rồi bật, cùng commit, và ghi bảng dưới. Không chạy khi
máy thiếu bộ nhớ; ghi "chưa đo" thay vì đoán.

Lệnh: `backend/.venv/Scripts/python.exe -X utf8 eval/commune_risk_effect.py`, chạy ngày 24/12/2026 ở commit `2958f532`, 77 tin,
59 sự vụ. S1 là tập phát triển, nhãn chưa có người rà, bảng mưa là số dựng: đây là số để kiểm cách công thức chạy, không phải
kết quả của hệ thống.

| Lần đo | Commit | recall P1 theo sự vụ | Đúng mức lúc tin đến | Số ca P3 lên P2 | Số ca chờ người duyệt | Chênh U lớn nhất | Số hành động đề xuất thêm |
|---|---|---|---|---|---|---|---|
| Tắt lớp | `2958f532` | 1,0 | 0,584 | — | 14 | — | — |
| Bật lớp | `2958f532` | 1,0 | 0,571 | 3 | 17 | 13,6 | 0 |
| Trần: mọi xã p = e = 1 | `2958f532` | 1,0 | 0,571 | 3 | 17 | 13,6 | 0 |

- **Đạt điều cấm**: không ca nào rời P1, U không giảm lần nào và tăng nhiều nhất 13,6 điểm (dưới 15), năm tiêu chí kia, độ tin
  cậy và luật tính mạng giữ nguyên ở mọi lần chấm. Dòng "Trần" không phụ thuộc số mưa: với bảng mưa khác, U trên S1 cũng không tăng quá mức này.
- **Không thấy lợi trên S1**: 6 sự vụ đổi mức. Ba ca P3 lên P2, trong đó nhãn của hai ca là P3. Ba ca P2 chuyển sang chờ người
  duyệt, nhãn là P2, P2 và P3. Đúng mức lúc tin đến giảm từ 0,584 xuống 0,571; đúng mức sau tin cuối giảm từ 0,532 xuống
  0,494 (`cuunan-replay --provider none --json`, tắt lớp ở `097310a9`, bật lớp ở `737f74f4`). Người trực có thêm 3 ca phải xem.
- **Đo lại ngày 02/01/2027** ở commit `0915a53c` (bộ luật `rules-2027.01.02.2`, lớp ngập vệ tinh thật), cùng lệnh: đúng mức lúc tin
  đến 0,675 khi tắt, 0,636 khi bật, 0,623 ở trần; ca chờ người duyệt 15, 17, 17; recall P1 theo sự vụ vẫn 1,0, U tăng nhiều nhất
  13,6, không hành động nào sinh thêm. Bốn sự vụ đổi mức: hai ca P2 sang chờ người duyệt (nhãn P2), hai ca P3 lên P2 (nhãn P3). Lớp
  vẫn không có lợi trên S1, nên `commune_risk_in_triage` giữ mặc định tắt.
- **Điểm xã thường chạm trần**: 540 trong 680 lần chấm (gồm cả chấm lại định kỳ) có điểm xã đúng bằng 1, vì (1 + n) tăng
  nhanh theo số sự vụ đang mở trong xã. Khi đã chạm trần, điểm không còn phân biệt được xã nặng với xã nhẹ. Công thức ở R-03
  giữ nguyên trong lần này; có đổi dạng của n hay không là việc của Vai A.
- Từ ba điểm trên, cờ `commune_risk_in_triage` **giữ tắt**. Bật cho buổi Chung kết hay không là quyết định của Vai A.
