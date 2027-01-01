# Nghiên cứu (Phase 0): F10 — Sổ bằng chứng và điểm tin cậy

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi kết luận ở đây dựa trên việc đọc mã, kiểm thử và tài liệu trong repo. Máy soạn bản nháp thiếu bộ nhớ nên không chạy
bộ kiểm thử. Số "đã đo" lấy từ phiên đối chiếu độc lập ngày 10/12/2026.

## R-01. Luồng thật không vào được `CONFIRMED`: thêm chuyển mới hay dùng nhãn xác minh

- **Hiện trạng**:
  - Đồ thị tiếp nhận chạy gộp rồi xếp mức ngay (`backend/src/cuunan/graph/pipelines.py:57-65`).
  - `_retriage` chuyển `UNCONFIRMED` sang `TRIAGED` (`backend/src/cuunan/service/center.py:360-361`).
  - `record_callback` chỉ chuyển sang `CONFIRMED` khi sự vụ còn ở `UNCONFIRMED`
    (`backend/src/cuunan/service/center.py:546-547`).
  - Vì vậy trong luồng thật, gọi lại thành công chỉ làm C tăng (0,55 lên 0,85 trong phiên đối chiếu), trạng thái giữ
    `TRIAGED`.
  - Bàn trực chỉ hiện "Chưa xác minh" cho trạng thái `UNCONFIRMED` (`web/src/lib/vocab.ts:39`).
- **Phương án**:
  1. Thêm `TRIAGED → CONFIRMED` vào bảng chuyển. Bị loại ở GĐ0, vì ba lý do. Bảng chuyển thuộc F01. Kiến trúc mục 5
     có 24 chuyển đã chốt. Sau `CONFIRMED` hệ thống phải quay lại `TRIAGED`, nên mỗi lần gọi lại sinh hai bản ghi
     chuyển và làm rối trạng thái của sự vụ đang điều động.
  2. Chạy gọi lại trước bước xếp mức. Bị loại, vì vi phạm "xác minh song song, không chờ" của issue #13 mục 6.2.
  3. **Chọn**: thêm nhãn xác minh là trục riêng, tính từ sổ, hiện ở mọi trạng thái. Báo cáo mục 5 đã tả đúng cách này:
     "trạng thái xác minh" đặt cạnh điểm tin cậy. Issue #13 mục 6.2 cũng tách hai trục. Lần chuyển
     `UNCONFIRMED → CONFIRMED` vẫn giữ và được kiểm (AC-F10-03, T013).
- **Đặt mã ở đâu**: hàm thuần `verification_status(inc)` trong `backend/src/cuunan/fusion/evidence.py`, kiểu
  `VerificationStatus` cùng tệp. Không sửa `domain/` trước giờ đóng băng.

## R-02. Thành phần gọi lại của C và lần "chưa liên lạc được"

- **Hiện trạng**: `credibility()` lấy lần gọi lại cuối cùng (`backend/src/cuunan/fusion/evidence.py:87-91`). Lần
  "chưa liên lạc được" cho 0, nên xóa phần 0,30 của lần xác nhận trước.
- **Chọn**: dùng "lần gọi lại có thông tin gần nhất", tức là bỏ qua "chưa liên lạc được". Bảng giá trị: xác nhận cho
  +1, sai thông tin cho −1, đã an toàn cho 0, không có lần nào cho 0. Căn cứ: issue #13 mục 6.2 ("không nghe máy không
  có nghĩa là tin giả"); spec F13 để câu hỏi này cho F10.
- **Hệ quả**: `test_callback_confirms_then_safe_resolves` không đổi, vì "đã an toàn" vẫn là lần có thông tin. GĐ1 hiện
  số lần gọi không được ở bàn trực (T041).

## R-03. Lớp tổng hợp: bỏ, giữ nguyên, hay giữ mà không tính

- **Hiện trạng**:
  - `data/reference/flood_zones.geojson` có 10 đa giác S1-FZ-01…10, mỗi đa giác 13 đỉnh, đặt quanh tâm xã cũ, thuộc
    tính `source` là `synthetic`.
  - Phiên đối chiếu thấy 44/59 sự vụ của S1 có bằng chứng vùng ngập từ lớp này. Mỗi sự vụ được cộng 0,20 vào C
    (`backend/src/cuunan/fusion/evidence.py:85`).
  - Bằng chứng này còn được luật tính mạng dùng làm "đang ở trong vùng nước" (`backend/src/cuunan/triage/scoring.py:58-66`)
    và được kiểm bằng `backend/tests/test_triage.py::test_flood_zone_evidence_counts_as_exposure_for_bedridden`.
- **Phương án**:
  1. Bỏ lớp: mất luật tính mạng "trong vùng nước" ở demo. Có thể làm sót P1 trước giờ đóng băng. Bị loại.
  2. Giữ nguyên: vi phạm AG8. Bị loại.
  3. **Chọn**: giữ bằng chứng, nguồn tiếng Việt "lớp ngập tổng hợp, minh họa — không phải ranh ngập thật", trọng số 0,
     không vào khớp hiểm họa. Luật tính mạng không đổi (F11). Người thuyết trình nói rõ lớp là tổng hợp.
- **Rủi ro**: bỏ 0,20 có thể đẩy sự vụ có bằng chứng mâu thuẫn ("đã an toàn") xuống dưới 0,25. Nếu sự vụ đó không có luật
  tính mạng, nó chuyển sang chờ người duyệt (`backend/src/cuunan/triage/scoring.py:230`). Đây là hướng an toàn. T005 liệt
  kê các ca này vào R-07. Sự vụ có vị trí nhưng không mâu thuẫn vẫn có C ≥ 0,35 (nền 0,20 + nhất quán 0,15).

## R-04. Phân loại vùng ngập

- **Chọn**: thuộc tính `source_type` của từng vùng trong tệp lớp. Giá trị `quan_trac` thì được tính; mọi giá trị khác,
  hoặc thiếu thuộc tính, coi là tổng hợp. Mặc định an toàn: một tệp mới mà quên ghi loại thì không được cộng điểm.
- **Trọng số**: lớp quan trắc 0,20 (bằng W_HAZARD), lớp tổng hợp 0. Khớp hiểm họa bằng 1 khi có ít nhất một bằng chứng
  vùng ngập (hoặc mưa, GĐ1) có trọng số dương.
- **Chỗ sửa**: `FloodZone` và `FloodLayer.load` ở `backend/src/cuunan/geo/coords.py:58-93` đọc thêm `source_type`.

## R-05. Sản phẩm EMSR848 (GĐ1)

- Theo siêu dữ liệu đọc ngày 10/12/2026, kích hoạt EMSR848 của dịch vụ bản đồ khẩn cấp châu Âu có vùng quan sát Tuy Hòa,
  phủ Hòa Thịnh, Tuy Hòa, Hòa Hiệp. Sản phẩm phân định ngập lấy từ ảnh radar vệ tinh mở ngày 20/11/2025. Các sản phẩm
  khác của cùng kích hoạt lấy từ ảnh thương mại. Phiên phản biện ngày 10/12/2026 đọc lại bảng kích hoạt công khai của
  dịch vụ và thấy: vùng quan sát AOI17 "Tuy Hoa"; sản phẩm 2098 (phân định ngập, Sentinel-1, ảnh 20/11/2025 22:36 theo
  giờ ghi trên trang); hai sản phẩm theo dõi sau đó dùng ảnh ICEYE (22/11) và TerraSAR-X (26/11), là ảnh thương mại.
  Trang không ghi giấy phép; Vai A kiểm ở T029. Mặc định chỉ dùng sản phẩm từ ảnh mở; sản phẩm từ ảnh thương mại cần
  Vai A kiểm giấy phép riêng.
- **Cách chuyển** (T030, `data/tools/build_flood_layer.py` (mới)): đọc lớp ngập quan sát của sản phẩm, cắt theo khung
  S1, đơn giản hóa để mỗi đa giác dưới vài trăm đỉnh, ghi `source_type` = `quan_trac`, nguồn cấp, thời điểm ảnh, câu ghi
  công, và một đa giác vùng phủ là ranh vùng quan sát. Chỉ chạy một lần khi có mạng. Hệ thống chỉ đọc tệp kết quả.
- **Thư viện**: ưu tiên thư viện chuẩn. Nếu cần thư viện hình học ngoài, gói đó phải có giấy phép MIT, Apache-2.0 hoặc
  BSD và chỉ dùng trong `data/tools/`.
- **Giấy phép, ghi công**: Vai A kiểm trước khi đưa tệp vào repo (T029); câu ghi công hiện ở sổ bằng chứng và ở chú
  giải bản đồ (F12).

**Đã làm ngày 31/12/2026** (Vai A quyết dùng ở Chung kết; phần chữ do Claude soạn, Minh chưa rà):

- **Lớp dùng**: `observedEventA`, `areaOfInterestA` làm vùng phủ. Gói không có lớp nước thường ngày; nơi cấp ghi vùng
  ngập đã loại nước đó, nên không trừ thêm. Lớp mô hình (`modelledEventA`, `floodDepthA`) và hai sản phẩm ảnh thương mại
  bị công cụ từ chối.
- **Kết quả**: 584 vùng, 26 861 đỉnh (gốc 87 160), 800 KB. Đường bờ lệch nhiều nhất 37,6 m, nhỏ hơn sai số vị trí 40 m nơi
  cấp công bố. Sáu vùng còn trên 500 đỉnh (lớn nhất 4 161): dùng chỉ mục không gian thay vì cắt nhỏ, vì cắt sẽ để lại
  đường nối giả trên bản đồ.
- **Ba câu trả lời của lớp**: trong nước, không thấy nước trên ảnh, và không có ảnh. Hai câu sau không sinh bằng chứng,
  chỉ hiện lời ghi ở chi tiết sự vụ ("Không có ảnh vệ tinh ở vị trí này"); không câu nào nói là không ngập.
- **Vị trí gần đúng**: hỏi cả vòng sai số quanh điểm đang ghim. Có nước trong vòng đó thì ghi bằng chứng trọng số 0, kèm
  khoảng cách. Chỉ hỏi đúng điểm thì sai: tâm xã Hòa Thịnh khô trên ảnh, và S1-0020 (nhãn P1) tụt xuống P2.
- **Thời hạn**: ảnh cách giờ nhận tin quá 48 giờ (trước hay sau) thì không làm bằng chứng [Mục tiêu]. Ảnh chụp 05:36 ngày
  21/11/2025 giờ Việt Nam, 24 phút trước khi S1 kết thúc, và sản phẩm chỉ có nhiều giờ sau đó. Vì vậy dùng lớp này khi phát
  lại S1 là nhìn lại sau sự việc; mỗi bằng chứng ghi ảnh chụp trước hay sau tin bao nhiêu giờ.
- **Chỉ S1 dùng**: khai trong `suggested_env` của `scenario.json`, giá trị đặt tay thắng. S3 và S5 vẫn dùng lớp tổng hợp.

## R-06. Dữ liệu mưa lưu sẵn (GĐ1)

- **Nguồn**: dữ liệu mưa lịch sử theo giờ từ một dịch vụ thời tiết mở có giấy phép ghi công (ứng viên: Open-Meteo,
  CC BY 4.0, cần Vai A xác nhận). Lấy theo tâm xã mới của vùng S1, cho cửa sổ 19–21/11/2025.
- **Dạng lưu** (T032, `data/reference/rainfall_s1.json` (mới)): theo mã xã, mỗi khoảng 6 giờ một giá trị mm, kèm nguồn
  cấp, thời điểm lưu, giấy phép.
- **Ngưỡng**: tham số cấu hình, mặc định 50 mm trong 6 giờ [Mục tiêu]. Đây là ngưỡng đặt tay, công khai, chưa hiệu chỉnh.
- **Đóng góp vào C**: góp vào thành phần khớp hiểm họa, không cộng dồn với vùng ngập. Công thức giữ năm thành phần.
- **Khóa của tệp** (bộ nạp `backend/src/cuunan/fusion/rain.py`): `provider`, `licence`, `attribution`, `cached_at`,
  `synthetic`, `communes.<mã xã>[].{start, end, mm}`. Mỗi khoảng dài đúng 6 giờ, thời điểm kèm múi giờ. Chỉ khi tệp ghi
  `"synthetic": false` thì bằng chứng mới được tính; thiếu khóa này là số minh họa, trọng số 0.

- **Đã làm ngày 31/12/2026**: 11 xã, 12 khoảng 6 giờ, lấy từ Open-Meteo, là số của mô hình chứ không phải trạm đo. Lớn nhất
  61,1 mm. Với ngưỡng 50 mm chỉ Hòa Thịnh và Hòa Mỹ có bằng chứng mưa. Không chỉnh ngưỡng sau khi xem số.

## R-07. Giao thức đo trước và sau trên S1

- **Lệnh**: `uv run cuunan-replay --json` (quickstart.md bước 2), chỉ dùng bộ quy tắc.
- **Ghi**: số sự vụ có bằng chứng vùng ngập; số sự vụ có khớp hiểm họa > 0; phân bố C; mức của từng sự vụ theo mã;
  p1_recall; danh sách sự vụ đổi mức.
- S1 là tập phát triển, nhãn chưa rà. Số đo dùng để kiểm hồi quy, không trình bày như kết quả.

| Lần đo | Commit | Sự vụ có bằng chứng vùng ngập | Sự vụ có khớp hiểm họa > 0 | p1_recall | Sự vụ đổi mức |
|---|---|---|---|---|---|
| Phiên đối chiếu độc lập | f79e2cc | 44/59 [Đã đo: phiên đối chiếu độc lập ngày 10/12/2026] | 44/59 | chưa ghi | — |
| Trước (T001) | 7c22ea06 (cha của 406298f8) | 44/59 [Đã đo: 22/12/2026] | 44/59 [Đã đo: 22/12/2026] | 1,0 (precision 0,55) [Đã đo: 22/12/2026] | — |
| Sau (T047) | 24a6b1a1 | 46/59 [Đã đo: 22/12/2026] | 0/59 [Đã đo: 22/12/2026] | 1,0 (precision 0,629) [Đã đo: 22/12/2026] | 10 sự vụ, không có P1: 6 từ P3 lên P2, 3 từ P2 và 1 từ P3 sang chờ người duyệt; không do F10 (xem dưới) |
| Chạy lại 24/12 (T047) | 9937839b | 45/59 [Đã đo: 24/12/2026] | 0/59 [Đã đo: 24/12/2026] | 1,0 (precision 0,629) [Đã đo: 24/12/2026] | chưa so từng mã |
| Lớp thật (T035) | f296cd93 | 40/59 [Đã đo: 31/12/2026] | 0/59; kèm mưa 10/59 [Đã đo: 31/12/2026] | 1,0 (precision 0,688) [Đã đo: 31/12/2026] | S1-0024 (nhãn P2) từ P1 sang chờ người duyệt |

**Kết quả đo ngày 31/12/2026** (chỉ bộ quy tắc, bật người đọc thứ hai như cấu hình Chung kết; cùng một commit, chỉ đổi tệp lớp;
lớp tổng hợp cho cùng số trên mã trước khi sửa, `e64c6809`; Claude đo, Minh chưa rà):

| Lớp | Có bằng chứng vùng ngập | Khớp hiểm họa > 0 | Mức (P1, P2, P3, chờ người duyệt) | p1_recall, precision | Sự vụ theo C |
|---|---|---|---|---|---|
| Tổng hợp | 45/59 | 0/59 | 22, 12, 11, 14 | 1,0; 0,667 | 0: 2; 0,05: 7; 0,20: 9; 0,23: 1; 0,35: 29; 0,53: 9; 0,65: 2 |
| Vệ tinh | 40/59 | 0/59 | 21, 12, 11, 15 | 1,0; 0,688 | như trên |
| Vệ tinh và mưa | 40/59 | 10/59, đều do mưa | 21, 12, 11, 15 | 1,0; 0,688 | 0,35: 24; 0,53: 6; 0,55: 5; 0,73: 3; 0,85: 2; còn lại như trên |

- **Không sự vụ nhãn P1 nào mất P1.** Một sự vụ thật đổi mức: S1-0024 (La Hai, nhãn P2) từ P1 sang chờ người duyệt. Nơi đó ngoài
  ảnh nên không còn căn cứ ngập, và tin đầu nói hàng xóm đã cõng bà cụ sang nhà lầu. Lớp tổng hợp trước đây đẩy ca này lên P1.
- **Ngập vệ tinh không cộng điểm tin cậy cho sự vụ nào của S1**: không sự vụ nào có vị trí rõ tới 100 m. Trong 59 sự vụ, 40 có
  nước trong vòng sai số, 8 nằm ngoài ảnh, 11 chưa có vị trí. Vòng sai số rộng 3 đến 9 km nên mọi vị trí trong vùng ảnh đều "gần
  nước": bằng chứng này yếu, và mức P1 chỉ dựa vào nó mang mã `R_VUNG_NGAP_GAN_DUNG` để người trực gọi lại (S1-0020, S1-0072).
- Theo vị trí trong nhãn (42 sự vụ có tọa độ): 35 trong vùng ảnh, 7 ngoài, 2 nằm trong đa giác gốc, 4 trong đa giác đã đơn giản hóa.
  Không sự vụ nhãn P1 nào nằm trong nước trên ảnh. Tọa độ nhãn cũng chỉ là tâm xã hay thôn, nên số này không nói ảnh sai.
- Mưa cộng 0,20 vào C của 10 sự vụ ở Hòa Thịnh và Hòa Mỹ, không đổi mức sự vụ nào.
- **Sổ hộ (F38) đổi nhiều hơn sự vụ**: số hộ trong vùng ngập từ 92/132 xuống 24/132, 30 hộ nằm ngoài ảnh. Hòa Thịnh có 24 hộ mà
  không hộ nào trong nước: 18 hộ khô trên ảnh, 6 hộ ngoài ảnh. Từ 02/01/2027 hộ ngoài ảnh đứng cuối hàng rà soát với nhãn "Ngoài
  ảnh vệ tinh, chưa biết có ngập" (FR-002 của F38: thiếu bằng chứng không phải là an toàn; Claude làm, Minh chưa rà). Hộ khô trên ảnh
  thì không vào hàng, dù ảnh loại này hay sót nước trong khu nhà: có đưa họ vào hay không là câu hỏi cho Minh.
  Đợt điểm danh mở ở xã 22015 nâng độ phủ từ 11/24 lên 14/24 sau 20 phút; mở ở Hòa Thịnh thì độ phủ không đổi.
- Phương án điều động (18 lệnh mỗi lần): bỏ S1-0024, thêm S1-0023. Bộ định tuyến đang tắt (`CUUNAN_ROUTER=none`) nên vùng chặn chưa
  đổi đường đi; giờ đến vẫn là đường chim bay nhân 1,4.

**Kết quả đo ngày 22/12/2026** (`cuunan-replay --json` và một bản chụp mức theo ngày giờ tin đầu, tọa độ, số người của sự vụ; chỉ bộ quy tắc, không LLM; ba commit):

| Commit | Có bằng chứng vùng ngập | Khớp hiểm họa > 0 | Mức (P1, P2, P3, chờ người duyệt) |
|---|---|---|---|
| 7c22ea06 (cha của bản sửa) | 44/59 | 44/59 | 24, 8, 19, 8 |
| 406298f8 (bản sửa F10: lớp minh họa không cộng điểm) | 44/59 | 0/59 | 24, 8, 19, 8 |
| 24a6b1a1 (nhánh chung hôm nay) | 46/59 | 0/59 | 24, 11, 10, 14 |

- Chỉ bản sửa F10 thì **không sự vụ nào đổi mức** và p1_recall giữ 1,0: lớp tổng hợp chỉ mất phần cộng điểm tin cậy.
- Từ 406298f8 đến nay có 10 sự vụ đổi mức (không có P1) (số sự vụ có bằng chứng ngập cũng tăng từ 44 lên 46), không phải do bản sửa F10. Chưa truy ra từng commit.
- Phát hiện: quy tắc "đang ở trong nước" của xếp mức (`triage/scoring.py`, `_in_flood_zone`) vẫn đọc bằng chứng vùng ngập minh họa. Bỏ hẳn lớp minh họa thì 3 sự vụ S1 từ P1 xuống P2 hoặc chờ người duyệt. Đó là hướng an toàn (chỉ lên mức), nên không sửa; `test_s1_synthetic_flood_layer_never_lowers_a_level_and_only_raises_to_p1` khóa hướng đó. Spec chỉ nói lớp tổng hợp không cộng điểm tin cậy; có nên để nó làm sự vụ lên P1 hay không là câu hỏi cho chủ spec.

## R-08. Đếm nguồn theo người quan sát gốc (GĐ1)

- **GĐ0** (T020): `count_independent_sources(requests)` đếm số khóa khác nhau, khóa là `contact_ref`, thiếu thì dùng
  `report_id`. Hàm bỏ tin `is_reshare`. Kết quả có thể là 0 khi sự vụ chỉ có tin chia sẻ lại; khi đó thành phần nguồn
  bằng 0, giống trường hợp một nguồn.
- **GĐ1** (T023):
  - Khóa người quan sát gốc là `contact_ref`, nhưng các tin có cùng dấu vân tay văn bản (F06) được gộp thành một khóa.
  - Loại nguồn lấy từ `sender_kind` và `reporter_is_victim`. Nạn nhân, người tại chỗ, đội là nguồn trực tiếp; người
    thân là nguồn gián tiếp.
  - Khi chỉ có nguồn gián tiếp, thành phần nguồn tối đa 0,6, tức mức của hai nguồn.
- **Đồng loạt** (T024): từ 3 số chưa từng gửi tin trong đợt, cùng dấu vân tay, trong 10 phút [Mục tiêu]. Đây là ngưỡng
  đặt tay. Tin mang nhãn không cộng nguồn, nhưng vẫn ở hàng đợi.
  - Dấu vân tay chỉ lấy từ lời của người gửi (F09 research.md R2b): ba hộ cùng bấm các nút của biểu mẫu là ba nguồn thật.
  - Câu trả lời điểm danh (F32) không tính vào đợt: chính hệ thống đã hỏi các số đó.

## R-09. Cờ "số từng báo sai" và dữ liệu cá nhân (GĐ1)

- Cờ gắn theo `contact_ref` khi số đó từng có kết quả gọi lại "sai thông tin" trong đợt. Cờ chỉ hiện cho `truc_xa`,
  `chi_huy`.
- Không chặn số, không bỏ tin, không hạ mức, không tự bác bỏ (I6, POL-005).
- Đây là hồ sơ hành vi của một số liên lạc. Cờ chỉ lưu trong đợt và xóa cùng dữ liệu đợt. Vai A rà căn cứ xử lý theo
  Luật Bảo vệ dữ liệu cá nhân (Luật 91/2025/QH15) và Nghị định 356/2025/NĐ-CP trước khi bật.

## R-10. Thứ tự danh sách cần gọi lại (GĐ1)

- Gồm sự vụ mở có nhãn chưa xác minh.
- Khóa sắp: mức (P1, chờ người duyệt, P2, P3), rồi C tăng dần, rồi thời gian chờ giảm dần.
- Hàng đợi chính giữ `sort_key` của F11 (`backend/src/cuunan/triage/scoring.py:274-279`). Danh sách cần gọi lại là điểm
  cuối riêng `GET /api/callback-queue` (mới).

## R-11. Tin chép sửa vài chữ (01/01/2027)

- **Hiện trạng trước khi sửa**: dấu vân tay (R-08) chỉ bắt tin trùng từng chữ. Một người có ba SIM gửi một bài, mỗi lần đổi
  hai ba chữ, được tính là ba người quan sát độc lập và không có nhãn đồng loạt.
- **Cơ sở**: Dong, Berti-Équille và Srivastava (2009) chỉ ra rằng đếm số nguồn để tìm điều đúng sẽ sai khi nguồn chép của
  nhau, nên phải xét sự phụ thuộc giữa các nguồn trước khi đếm. Broder (1997) định nghĩa độ giống của hai văn bản là tỷ lệ
  chung giữa hai tập cụm từ liền nhau; định nghĩa này chịu được đổi chữ, thêm đầu đuôi và đảo đoạn.
- **Chọn**: trong CÙNG một sự vụ, hai tin là một bài chép khi đủ bốn điều: mỗi tin từ 20 từ (bằng `COPY_WORDS` của F09);
  cùng mọi con số; không nêu hai người khác nhau; độ giống trên các cặp từ liền nhau từ 0,6. Tin chép mang dấu vân tay của
  tin gốc, nên cách đếm, lý do `trung_chu` và nhãn đồng loạt giữ nguyên, không thêm trường nào.
- **Vì sao không chỉ dùng ngưỡng giống nhau**: hai hộ cạnh nhau tả cùng cảnh ngập bằng câu ngắn giống nhau tới 0,81
  (`eval/cases/cap-ho.yaml`). Chỉ dùng ngưỡng 0,6 thì 32 trên 52 cặp hai hộ của tập này bị coi là chép; đủ bốn điều thì 0 trên 52.
- **Số đo** (quy tắc, không mô hình; tin tổng hợp; S2 và S4 không mở):

| Đo gì | Trước | Sau |
|---|---|---|
| Nhận ra bản sửa 1 chữ, 2 chữ, 3 chữ (216 tin dài của S1, S3, S5) | 3%, 0%, 0% | 100%, 99%, 92% |
| Nhận ra bản thêm đầu đuôi, đảo vế câu | 0%, 0% | 100%, 99% |
| Số nguồn trung bình khi một tin thật bị chép ba lần từ ba số lạ (27 sự vụ S1) | 3,48 | 0,48 |
| C tăng trung bình trong 27 sự vụ đó | 0,287 | 0,031 |
| Trong đó có nhãn đồng loạt | 0 | 21 |
| Sự vụ đổi C, số nguồn hay mức khi phát lại S1, S3, S5 (187 sự vụ) | – | 0 |

- **Tập viết sau, đo một lần sau khi chốt ngưỡng** (`cap-ho-kiem.yaml`, `cap-ho-kiem-2.yaml`): 0 trên 40 cặp hai hộ bị coi
  là chép; với 0 lỗi trên 40, cận trên 95% là khoảng 7,5% (quy tắc số ba, Hanley và Lippman-Hand 1983). Hai cặp chia sẻ lại
  trong hai tập đều được nhận ra.
- **Giá phải trả**: một phép so khoảng 0,6 ms; mỗi tin so tối đa 50 nội dung khác nhau trong sự vụ.
- **Nhầm thì sao**: hai nhân chứng thật viết gần giống hệt nhau bị tính là một. C thấp đi tối đa 0,30, mức không bị hạ
  (POL-005), và C thấp chỉ đẩy ca về người duyệt.
- **Chưa bắt được**: bản chép viết lại hẳn bằng lời khác, đổi số người, đổi tên người, hoặc tin dưới 20 từ.

## R-12. Trọng số đặt tay của C có bền không (01/01/2027)

- **Câu hỏi**: sáu trọng số của C do người đặt, chưa học từ dữ liệu. Lệch một chút thì kết quả có đổi nhiều không?
- **Cơ sở**: Dawes (1979) cho thấy mô hình tuyến tính có trọng số đặt tay hoặc bằng nhau vẫn dự đoán bền, với điều kiện các
  biến đầu vào được chọn đúng. Bài đó nói về dự đoán nói chung, không chứng minh C đúng; phần dưới đo riêng cho C.
- **Cách đo**: nhân mỗi trọng số với một số ngẫu nhiên đều trong khoảng ±q, 4.000 lần cho mỗi q, trên 187 sự vụ của S1, S3, S5.

| Lay mỗi trọng số | Sự vụ đổi phía ngưỡng 0,25 | Đổi bậc Thấp, Vừa, Cao trên màn hình | Kendall tau với thứ tự gốc |
|---|---|---|---|
| ±10% | 0,48% | 1,06% | 0,993 |
| ±20% | 0,76% | 1,32% | 0,980 |
| ±30% | 2,35% | 3,65% | 0,973 |
| ±50% | 11,34% | 12,71% | 0,944 |

- **Kết luận**: lệch tới 20% gần như không đổi gì. C chỉ tác động tới mức qua một ngưỡng 0,25 và chỉ theo hướng đưa ca về
  người duyệt; 8 ca P1 có C dưới ngưỡng vẫn là P1. Không đổi trọng số nào.
- **Điểm nằm sát ngưỡng**: có vùng ngập quan trắc, tin nhất quán, gọi lại được trả lời "sai thông tin" thì C đúng bằng 0,25. Ca này
  không lọt: kết quả gọi lại đó tự đưa sự vụ đang chờ điều động về `REVIEW`.
- **Giới hạn**: ba kịch bản đều tổng hợp và chỉ có 8 tổ hợp thành phần khác nhau. Phép đo nói C bền, không nói C đúng.

### Nguồn của R-11 và R-12

- X. L. Dong, L. Berti-Équille, D. Srivastava. Integrating conflicting data: the role of source dependence. PVLDB 2(1), 550–561, 2009. https://doi.org/10.14778/1687627.1687690
- A. Z. Broder. On the resemblance and containment of documents. Compression and Complexity of Sequences, 21–29, 1997. https://doi.org/10.1109/SEQUEN.1997.666900
- R. M. Dawes. The robust beauty of improper linear models in decision making. American Psychologist 34(7), 571–582, 1979. https://doi.org/10.1037/0003-066X.34.7.571
- J. A. Hanley, A. Lippman-Hand. If nothing goes wrong, is everything all right? Interpreting zero numerators. JAMA 249(13), 1743–1745, 1983. https://doi.org/10.1001/jama.1983.03330370053031

## Câu hỏi cho trưởng nhóm (kèm giả định mặc định)

1. Có thêm đường chuyển `TRIAGED → CONFIRMED` (F01) hay dùng nhãn xác minh tách riêng? Mặc định: nhãn tách riêng, không
   thêm chuyển.
2. Khi chỉ có người thân báo, thành phần nguồn có bị giới hạn ở mức hai nguồn không? Mặc định: có.
3. Ngưỡng "đồng loạt" là bao nhiêu? Mặc định: từ 3 số mới, cùng dấu vân tay, trong 10 phút.
4. Ở demo GĐ0, có giữ bằng chứng vùng ngập tổng hợp trong luật tính mạng không? Mặc định: giữ, và người thuyết trình nói
   rõ lớp là tổng hợp.
5. Cờ "số từng báo sai" được lưu bao lâu, ai xem? Mặc định: chỉ trong đợt, chỉ người duyệt; Vai A rà căn cứ theo Luật
   91/2025.
6. Dùng sản phẩm EMSR848 nào? Mặc định: chỉ sản phẩm phân định ngập từ ảnh radar mở ngày 20/11/2025, có ghi công; sản
   phẩm từ ảnh thương mại cần kiểm giấy phép riêng.
7. Issue #13 mục 6.2 tính dữ liệu khách quan (vùng ngập, trạm đo) là một nguồn độc lập. Có cộng thêm vào số nguồn ngoài
   thành phần khớp hiểm họa không? Mặc định: không cộng hai lần; dữ liệu khách quan chỉ góp qua thành phần khớp hiểm họa
   (0,20), số nguồn hiển thị chỉ đếm người báo.
