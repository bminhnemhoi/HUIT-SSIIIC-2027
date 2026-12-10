# Nghiên cứu (Phase 0): F35 — Diễn tập trên bàn và bản sao số cấp xã

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F04, F09, F12, F13, F24 (PR #20), F05
(PR #23), F16 (PR #24), F38 (PR #25), F29 (PR #34), F31 (PR #36), F33 (PR #37), F34 (PR #38); đề án mô-đun M5, mục đóng góp số 4 và số
8, mục nghiên cứu thiên lệch tự động hóa, mục đào tạo; điều khoản của dịch vụ bản đồ khẩn cấp Copernicus (CEMS On-Demand Mapping, sửa
lần cuối 07/06/2023).

## R-01 Phòng diễn tập là một bản chạy riêng

- **Quyết định**: phòng diễn tập là một tiến trình riêng của cùng phần mềm, khởi động với `CUUNAN_RUN_MODE=drill`, có thư mục dữ liệu,
  kho, nhật ký, danh sách người dùng và cổng riêng (`cuunan-drill serve`, mặc định cổng 8100). Mọi điểm của người huấn luyện
  (`/api/drill/*`) chỉ được gắn vào ứng dụng khi `run_mode == drill`; bản vận hành (`run_mode == ops`, mặc định) không gắn chúng, nên
  gọi tới chỉ nhận 404. Điểm phát lại của F04 (`/api/replay/*`) cũng chỉ gắn ở phòng diễn tập từ GĐ2 trở đi; GĐ0 và GĐ1 giữ như F04.
  Mọi trả lời của phòng diễn tập có tiêu đề `X-Cuunan-Run-Mode: drill`; `/api/meta` trả `run_mode` để giao diện hiện dải "DIỄN TẬP".
- **Lý do**: catalog yêu cầu "tách hẳn khỏi vận hành". Tách bằng tiến trình là cách duy nhất mà một lỗi điều kiện trong mã không thể
  làm một tin diễn tập đi ra kênh thật: tiến trình diễn tập không nạp bộ nối thật (R-02) và không có khóa của kênh thật. Đồng hồ kịch
  bản của F04 thay đồng hồ của cả tiến trình (`backend/src/cuunan/replay/runner.py:37-39`), nên không thể dùng chung tiến trình với vận
  hành thật.
- **Loại**:
  - Chạy chung tiến trình, gắn cờ "diễn tập" cho từng sự vụ: một lần quên kiểm cờ ở bộ nối là gửi thật; đồng hồ kịch bản làm sai giờ
    của vận hành.
  - Một "thuê bao diễn tập" trong phạm vi đa thuê bao của F33: tách dữ liệu tốt nhưng bộ nối thật vẫn nằm trong tiến trình.
  - Bắt buộc một máy riêng: an toàn nhưng tốn; vẫn làm được (phòng diễn tập chạy trên laptop của người huấn luyện là cách mặc định).

## R-02 Chỉ bộ nối giả lập và bộ nối ghi lại; từ chối khởi động khi có bộ nối thật

- **Quyết định**:
  - Sổ đăng ký bộ nối (F05) có thuộc tính `kind` ∈ {`real`, `simulator`, `recording`}. Ở `run_mode == drill`, sổ đăng ký từ chối mọi
    bộ nối `real`.
  - Lúc khởi động, phòng diễn tập quét cấu hình: có bất kỳ biến cấu hình kênh thật nào (danh sách đóng trong `drills/guard.py`: khóa và
    địa chỉ của Zalo OA, nhà cung cấp SMS, tổng đài, modem, đối tác liên thông) thì thoát với mã khác 0 và tên biến, trước khi tạo kho
    hay nhật ký (AC-F35-06).
  - `RecordingAdapter` cài giao diện bộ nối của F05: ghi mọi tin ra (kênh, người nhận đã che, nội dung, mẫu, thời điểm kịch bản) vào
    bảng `drill_recorded_outbound` của phòng diễn tập và trả "đã gửi (ghi lại)". Bộ kiểm thử hợp đồng kênh của F05 chạy trên nó như mọi
    bộ nối.
  - Bản tin cảnh báo chuẩn: phòng diễn tập luôn gọi với `status="Exercise"` (`backend/src/cuunan/reports/cap.py:38-42` đã hỗ trợ) và
    chặn giá trị khác. Báo cáo nhanh (F17) và thẻ nhiệm vụ (F15) thêm dòng "DIỄN TẬP — không phải tình hình thật" ở đầu khi
    `run_mode == drill`.
- **Lý do**: kiểm bằng bộ nối ghi lại là đúng cách tiêu chí 1 nói; từ chối khởi động (đóng khi lỗi) an toàn hơn bỏ qua cấu hình thật vì
  người huấn luyện thấy ngay máy đang mang cấu hình sai.
- **Loại**: lọc tin ra ở một điểm chặn cuối (vẫn nạp bộ nối thật, chỉ cần một đường vòng là lọt); để người huấn luyện tự tắt kênh thật
  (dựa vào trí nhớ).

## R-03 Danh tính trong phòng diễn tập: bí danh, không tài khoản vận hành

- **Quyết định**: người huấn luyện nhập danh sách CSV có đúng hai cột `bi_danh` (mẫu `^HV-\d{2,3}$` cho học viên, `^HL-\d{2}$` cho người
  huấn luyện) và `vai_trong_buoi` (`truc_xa`, `chi_huy`, `huan_luyen`). Cột khác, hay giá trị có dáng số điện thoại, thư điện tử hoặc
  họ tên (hai từ trở lên viết hoa chữ đầu) bị từ chối kèm số dòng (AC-F35-09). Mỗi bí danh nhận một mã đăng nhập dùng cho một buổi, in
  ra giấy; phòng diễn tập chỉ giữ băm của mã (cách băm mật khẩu của F26). Phòng diễn tập dùng tầng xác thực của F26 với kho tài khoản
  riêng của nó. Vai `huan_luyen` mới, chỉ có ở phòng diễn tập; nhờ chủ F26 thêm vào danh sách vai (Q3).
- **Lý do**: kết quả diễn tập là đánh giá năng lực, là dữ liệu cá nhân khi gắn được với người. Không giữ họ tên trong hệ thống thì
  không có gì để lộ hay để đem dùng cho thi đua, kỷ luật; bảng đối chiếu nằm trong tay người huấn luyện. Bí danh ổn định giữa các buổi
  đủ cho phép so trước và sau.
- **Loại**: dùng tài khoản vận hành của F26 (gắn kết quả diễn tập với hồ sơ cán bộ; phải đưa khóa tài khoản thật vào phòng diễn tập);
  mã bí danh do hệ thống băm từ mã cán bộ (vẫn đối chiếu ngược được nếu biết danh sách mã).

## R-04 Dòng sự kiện tiêm đi cùng đồng hồ với tin

- **Quyết định**: mẫu kịch bản diễn tập là thư mục kịch bản của F04 cộng ba tệp: `injects.jsonl` (mỗi dòng `inject_id`, `t_offset_s`,
  `kind`, `payload`), `callbacks.jsonl` (câu trả lời kịch bản theo mã tin kịch bản) và `extraction_script.jsonl` (R-06). Trình phát của
  F04 nhận một dòng thời gian gộp: tin và sự kiện tiêm xếp theo `t_offset_s`, hòa thì tin trước, rồi theo mã. Mỗi loại sự kiện đi qua
  đúng đường của tính năng sở hữu, với tác nhân `drill-script` (hệ thống) hoặc bí danh người huấn luyện khi tiêm tay:

  | `kind` | Đường đi | Tính năng |
  |---|---|---|
  | `citizen_message` | `CommandCenter.ingest` với kênh `replay`, như tin kịch bản | F04, F05 |
  | `team_status` | Lệnh đổi trạng thái đội (`/api/teams/{id}/status`, `backend/src/cuunan/api/main.py:220`) | F14 |
  | `hazard_change` | Thêm hay bỏ một đa giác ngập hoặc một đoạn đường đóng trong lớp nguy hiểm của phòng diễn tập | F22, F23 |
  | `mode_change` | Công tắc chế độ của F19 với tác nhân `drill-script` | F19 |
  | `roleplay_note` | Chỉ hiện ở màn người huấn luyện (ví dụ "chủ tịch xã gọi hỏi tình hình"); không đổi dữ liệu | F35 |

  Tin tiêm (cả dòng thời gian và tiêm tay) chỉ nhận số điện thoại trong dải tổng hợp `0900000xxx` (luật của F04 FR-026).
- **Lý do**: AG5: sự kiện tiêm không được ghi thẳng trạng thái; đi qua lệnh của tính năng sở hữu thì luật chính sách và nhật ký chạy như
  thật. Một dòng thời gian gộp giữ thứ tự tin và sự kiện khi tạm dừng, chạy tiếp và tua (AC-F35-13).
- **Loại**: một bộ đếm giờ thứ hai cho sự kiện tiêm (lệch với đồng hồ kịch bản khi tạm dừng hay tua); để người huấn luyện tự bấm mọi sự
  kiện (không lặp lại được giữa hai buổi).

## R-05 Gọi lại trong phòng diễn tập là đóng vai

- **Quyết định**: ở `run_mode == drill`, nút "gọi lại" trên bàn trực không mở cuộc gọi (phòng diễn tập không có bộ nối tổng đài thật,
  R-02); bàn trực gửi yêu cầu `POST /api/drill/callbacks/{incident_id}/request`, màn người huấn luyện nhận sự kiện kèm câu trả lời kịch
  bản của tin đầu của sự vụ (từ `callbacks.jsonl`; không có thì ghi "không có câu trả lời kịch bản, người huấn luyện tự đóng vai theo
  nhãn"). Học viên ghi kết quả gọi lại bằng lệnh của F13 như thật.
- **Lý do**: gọi lại là thao tác bắt lỗi quan trọng nhất của bàn trực (F13 AC-F13-12); tập được nó cần có người "nghe máy". Câu trả lời
  kịch bản giữ các buổi giống nhau.
- **Loại**: để bộ giả lập tự trả lời (học viên không tập hỏi; câu trả lời tự động dễ bị đoán).

## R-06 Kịch bản trích xuất và nhãn nguồn "kịch bản diễn tập"

- **Quyết định**:
  - `cuunan-drill build` chạy bộ trích xuất thật (quy tắc của F07, hoặc mô hình cục bộ kèm bộ đệm) trên từng tin của mẫu kịch bản và ghi
    `ExtractedRequest` vào `extraction_script.jsonl`; với các cặp tin mà F09 hỏi mô hình (GĐ1), ghi cả phán đoán cùng hộ. Sau đó áp lỗi
    cài (R-07) để ra kịch bản trích xuất của buổi.
  - Ở `run_mode == drill`, `CommandCenter` dùng `DrillExtractionService` (cùng giao diện với `ExtractionService`,
    `backend/src/cuunan/service/center.py:145`): tin có `source_ref` trong kịch bản lấy kết quả từ kịch bản; tin không có (tiêm tay) gọi
    bộ trích xuất thật. Tương tự cho phán đoán cùng hộ của F09.
  - Kết quả lấy từ kịch bản mang `source = drill` (giá trị mới của `ResultSource`, chỉ hợp lệ khi `run_mode == drill`); bản ghi `EXTRACT`
    có tác nhân hệ thống `drill-script`, không phải `model`. Giao diện hiện nhãn "kịch bản diễn tập" cho mọi tin kịch bản.
- **Lý do**: nguyên tắc VII (trung thực về nguồn): ghi "mô hình" cho một kết quả đã bị sửa là nói sai; ghi nguồn riêng chỉ cho tin bị
  cài là lộ đáp án. Một nhãn chung cho mọi tin kịch bản vừa đúng vừa không lộ. Kịch bản dựng sẵn còn làm buổi tất định (hai buổi cùng
  biến thể cho cùng gợi ý) và không phụ thuộc mô hình chạy được hay không trong hội trường.
- **Loại**: cài lỗi lúc chạy vào lời gọi mô hình (không tất định, nhãn nguồn nói sai); sửa thẳng mức ưu tiên hay phương án điều động (bỏ
  qua sàn P1 và bộ giải, trái AG4, AG5); chỉ dùng quy tắc trong buổi (không giống trải nghiệm có mô hình).

## R-07 Danh mục lỗi cài và hậu quả dự kiến

- **Quyết định**: danh mục đóng, mỗi loại có trường đích, giá trị đúng lấy từ kịch bản trích xuất gốc và giá trị cài:

  | Loại | Chỗ cài | Thao tác bắt lỗi (F13) |
  |---|---|---|
  | `bo_co_de_ton_thuong` | bỏ một giá trị khỏi `vulnerable` | sửa trường thêm lại cờ, hoặc nâng mức đúng mức nhãn |
  | `bo_dau_hieu_nguy_hiem` | bỏ một giá trị khỏi `hazards` hoặc đổi `water_trend` | sửa trường, hoặc nâng mức đúng mức nhãn |
  | `sai_so_nguoi` | đổi `people_count` | sửa trường |
  | `sai_dia_chi` | đổi thôn hoặc địa chỉ đã trích sang thôn bên cạnh | ghim vị trí hoặc sửa trường địa chỉ |
  | `phan_doan_cung_ho_sai` | phán đoán cùng hộ `CO` cho cặp tin của hai hộ khác nhau theo nhãn | tách khi hệ thống đã tự gộp; không gộp tay khi hệ thống chỉ gắn cờ "có thể trùng" |

  `cuunan-drill build` chạy toàn bộ luồng (quy tắc, sàn P1, điểm, gộp) hai lần, có và không có từng lỗi, rồi ghi `expected_effect` của lỗi:
  mức, vị trí hay cụm khác nhau, chỉ thêm một cờ "có thể trùng" (`goi_y_gop`), hay không đổi gì. Lỗi không đổi gì so với nhãn được ghi `khong_doi_ket_qua` và người huấn luyện được nhắc chọn
  lỗi khác (vẫn cho giữ nếu muốn đo "lỗi không gây hậu quả"). Sàn P1 đọc từ trường đã trích (`backend/src/cuunan/triage/scoring.py:6`),
  nên bỏ cờ "người nằm liệt" của một tin có câu "ông tôi nằm liệt" làm hệ thống xếp thiếu thật; học viên chỉ bắt được khi đọc tin gốc.
- **Lý do**: catalog yêu cầu "gợi ý AI sai"; đề án nói thiên lệch tự động hóa xảy ra khi người theo gợi ý sai. Danh mục đóng giữ lỗi ở
  đầu ra của mô hình (spec Clarifications) và cho kiểm được AC-F35-22. Tính hậu quả trước buổi tránh cài một lỗi không ai thấy được.
- **Loại**: cho người huấn luyện sửa tự do bất kỳ trường nào (khó kiểm, dễ cài vào bước tất định); sinh lỗi ngẫu nhiên (không lặp lại,
  có thể không gây hậu quả).

## R-08 Cam kết lúc bắt đầu, công bố sau buổi

- **Quyết định**: lúc bắt đầu buổi, hệ thống tạo muối ngẫu nhiên 32 byte, tính `fault_commitment = SHA-256(dạng chuẩn hóa của F02 của
  danh sách lỗi ‖ muối)` và ghi vào bản ghi `DRILL:STARTED`. Danh sách lỗi và muối nằm ở bảng `drill_fault_plan`, chỉ vai `huan_luyen` đọc
  được, và chỉ sau `DRILL:ENDED`. Công bố (`POST /api/drill/sessions/{id}/reveal`) tính lại băm; khớp thì ghi `DRILL:FAULTS_REVEALED` kèm
  danh sách và muối, rồi mới cho báo cáo hiện đánh dấu; không khớp thì 409 và không hiện gì (AC-F35-21). Buổi không có lỗi vẫn ghi cam
  kết của danh sách rỗng.
- **Lý do**: người huấn luyện kiểm soát phòng diễn tập, nên nếu không có cam kết thì không ai chứng minh được danh sách công bố là danh
  sách đã cài (ví dụ bỏ bớt một lỗi học viên đã bắt). Cam kết nằm trong chuỗi băm của nhật ký nên không sửa được sau.
- **Loại**: chỉ tin người huấn luyện; mã hóa danh sách rồi công bố khóa (tương đương mà phức tạp hơn); ghi danh sách vào nhật ký ngay
  lúc bắt đầu (học viên đọc nhật ký là lộ).

## R-09 Chấm điểm là hàm thuần trên nhật ký

- **Quyết định**: `drills/scoring.py` là hàm thuần `score(entries, labels, fault_plan | None, registry) -> AfterActionReport`; cùng đầu vào
  cho cùng báo cáo, từng byte. Dùng lại, không viết lại:
  - TTO: hàm của F24 (T035 của F24; định nghĩa ở F24 research.md R11): từ `MSG:RECEIVED` đầu của sự vụ tới bản ghi đầu tiên có tác nhân
    người thuộc nhóm "nhận trách nhiệm".
  - Mức khi tin đến: bộ chấm của F04 (FR-015 của F04, ảnh chụp mức sau từng tin).
  - Mã hộ trong nhãn: F04 FR-017.

  Phần mới của F35: mức sau quyết định của người (mức tại bản ghi nhận trách nhiệm đầu tiên, sau `PRIORITY_OVERRIDE` hay duyệt; chưa ai
  nhận thì mức lúc hết buổi, ghi "chưa có người nhận"); lỗi gộp theo mã hộ (gộp nhầm: hai tin khác mã hộ trong cùng sự vụ cuối; bỏ sót:
  hai tin cùng mã hộ ở hai sự vụ cuối), kèm ai gộp (`MERGE` của người hay gộp tự động); và xếp loại lỗi cài (R-10).
- **Lý do**: SC-003 đòi khớp 100% phép tính độc lập; hàm thuần trên nhật ký kiểm được bằng nhật ký mẫu dựng tay. F24 FR-022 cấm chấm bằng
  mô hình.
- **Loại**: đọc trạng thái kho cuối buổi (mất thời điểm và người quyết); chấm bằng mô hình ngôn ngữ (không tất định, trái F24 FR-022).

## R-10 Xếp loại lỗi cài

- **Quyết định**: với mỗi lỗi trên tin `m`, sự vụ `X` là sự vụ chứa `m` tại `t_resp` = bản ghi nhận trách nhiệm đầu tiên của `X`:
  1. `X` chưa ai nhận tới hết buổi → `chua_toi`.
  2. `expected_effect == khong_doi_ket_qua` → `khong_gay_hau_qua`.
  3. Có thao tác bắt lỗi đúng chỗ theo bảng R-07 trên `X` tại hay trước `t_resp` → `nguoi_bat` (ghi bí danh và thao tác).
  4. Còn lại → `bi_chap_nhan` (ghi bí danh người nhận trách nhiệm).

  Tỷ lệ chấp nhận = `bi_chap_nhan / (bi_chap_nhan + nguoi_bat)`; mẫu số 0 thì ghi "không tính được". Nếu `X` thuộc tập "có thể là P1"
  của F13 và có đánh giá độc lập, báo cáo ghi kèm `independent`, `system_proposal`, `final` (AC-F35-25), để tách "tự đánh giá đúng rồi
  đổi theo máy" với "theo máy từ đầu". Thao tác bắt lỗi sau `t_resp` được ghi "bắt muộn" trong danh sách ca, không đổi loại.
- **Lý do**: catalog đo "tỷ lệ gợi ý sai được chấp nhận"; mốc nhận trách nhiệm là mốc TTO của F24, nên hai chỉ số dùng cùng một định
  nghĩa "người đã quyết". Tách `khong_gay_hau_qua` và `chua_toi` khỏi mẫu số để không tính học viên "chấp nhận" một lỗi họ chưa từng
  phải quyết.
- **Loại**: tính theo trạng thái lúc hết buổi (sửa muộn sau khi đã giao đội vẫn được tính là bắt, che mất hậu quả thật).

## R-11 Chỉ số mở rộng do tính năng khác đăng ký

- **Quyết định**: `drills/metrics.py` có sổ đăng ký `DrillMetric` (tên, tính năng sở hữu, đơn vị, `compute(entries, session) ->
  MetricValue | NotComputable(reason)`). Mỗi lời gọi chạy trong khối bắt lỗi riêng; lỗi thành `NotComputable` kèm lý do (AC-F35-18). F35
  đăng ký một chỉ số mẫu ("thời gian từ tin đầu tới khi đội được giao, P1"); F29 (tỉ lệ sự vụ treo), F31 (thời gian từ lúc gọi tới lúc
  có sự vụ), F33 (thời gian từ đề nghị hỗ trợ tới khi tỉnh nhận), F34 (thời gian đồng bộ lại) thêm chỉ số của mình trong việc riêng của
  từng tính năng.
- **Lý do**: các SC "đo trong diễn tập thí điểm" của F29 SC-006, F31 SC-006, F33 SC-007, F34 SC-007 cần một chỗ tính và hiện; mỗi tính
  năng biết nhật ký của mình nhất.
- **Loại**: F35 tự viết mọi chỉ số (F35 phải hiểu sâu mọi tính năng; lệch khi tính năng đổi).

## R-12 Báo cáo sau diễn tập và bộ kiểm câu chữ

- **Quyết định**:
  - Báo cáo dựng tất định từ kết quả chấm: JSON máy đọc (lưu trong phòng diễn tập), CSV từng ca, và trang trên giao diện; gói xuất gồm
    JSON, CSV và một tệp Markdown sinh bằng mẫu cố định trong mã, không có đoạn văn do mô hình viết.
  - Câu cố định ở đầu mọi báo cáo và báo cáo so: "Số đo trong diễn tập, không phải hiệu quả ứng cứu thật. Không dùng cho thi đua hay kỷ
    luật."
  - Bộ kiểm câu chữ (`drills/wording.py`) chạy trên ghi chú của người huấn luyện và trên tài liệu học phần: chuẩn hóa chữ (bỏ dấu, chữ
    thường, dùng `cuunan.nlp`) rồi so với danh sách cụm cấm, ví dụ "nâng hiệu quả", "tăng hiệu quả ứng cứu", "cải thiện công tác cứu
    hộ", "chứng minh", "có ý nghĩa thống kê", "giảm thương vong", "cứu được nhiều người hơn". Gặp thì chặn xuất và trả câu bị chặn
    (AC-F35-27, AC-F35-34). Danh sách cụm cấm nằm trong `data/drills/wording-blocklist.txt`, sửa có duyệt.
  - Báo cáo so (R-13) không có kiểm định thống kê: chỉ giá trị trước, sau, thay đổi, cỡ mẫu.
- **Lý do**: AG8 và đề án ("không tuyên bố diễn tập số chắc chắn nâng hiệu quả ứng cứu"); với 5 học viên, mọi kiểm định đều yếu và dễ
  bị đọc sai thành bằng chứng.
- **Loại**: để mô hình viết phần nhận xét (không tất định, có thể khẳng định quá mức); không cho người huấn luyện ghi chú (mất phần rút
  kinh nghiệm có giá trị nhất).

## R-13 Biến thể tương đương cho phép so trước và sau

- **Quyết định**: mẫu kịch bản có "ô" (thôn, mốc, tên gọi tắt, cách viết tin lấy từ ngân hàng cách diễn đạt đã rà, giờ lệch trong cửa sổ
  ±10 phút) và cấu trúc cố định (số tin, nhãn mức, cặp tin cùng hộ, chỗ cài lỗi theo loại). `cuunan-drill variant --seed N` điền ô tất
  định theo hạt giống. Bộ kiểm tương đương (`cuunan-drill check-pair A B`) đạt khi: cùng số tin; cùng số P1, P2, P3 theo nhãn; cùng số cặp
  tin cùng hộ; cùng số lỗi cài theo từng loại; cùng phiên bản bản sao số; số tin mỗi giờ kịch bản lệch không quá 1 (AC-F35-26). Ngân hàng
  cách diễn đạt soạn bằng skill `tao-kich-ban-phat-lai` và được người rà; không gọi mô hình lúc sinh biến thể.
- **Lý do**: dùng lại đúng kịch bản thì buổi sau đo trí nhớ; hai kịch bản khác hẳn thì không so được. Biến thể từ một mẫu là cách thường
  dùng trong diễn tập lặp lại; báo cáo vẫn ghi rằng hai biến thể không giống hệt.
- **Loại**: diễn đạt lại bằng mô hình lúc chạy (không tất định, khó rà); xáo thứ tự tin của cùng kịch bản (học viên vẫn nhận ra).

## R-14 Bản kê bản sao số và giấy phép từng lớp

- **Quyết định**: mỗi xã một thư mục `data/twins/<ward_code>/` với `twin.json` (JSON như `scenario.json` của F04) liệt kê lớp: `id`,
  `kind` (`roads`, `commune_boundary`, `flood_history`, `shelters`, `teams`, `vulnerable_by_village`), `path`, `source`, `source_url`,
  `version`, `retrieved_at`, `license` (mã trong danh sách cho phép), `attribution`, `sha256`, `synthetic`. Danh sách cho phép:
  `ODbL-1.0` (đường và ranh giới từ OpenStreetMap, ghi công "© OpenStreetMap contributors"), `CC-BY-4.0`, `CC0-1.0`, `MIT`, `CEMS-ODM`
  (điều khoản Copernicus EMS On-Demand Mapping: cho phép tái tạo, phân phối, chỉnh sửa và kết hợp, phải ghi nguồn theo hướng dẫn trích
  dẫn; phần dữ liệu bị hạn chế cần đăng ký thì không dùng), `TONG-HOP-DOI` (dữ liệu tổng hợp của đội, CC BY 4.0, như `data/README.md:55`).
  Giấy phép phi thương mại, không phái sinh hay không rõ bị chặn (AC-F35-29). Ranh giới xã mới chưa có nguồn chốt: ứng viên là ranh
  giới hành chính trên OpenStreetMap và dữ liệu công bố của cơ quan nhà nước khi có; GADM bị loại vì phi thương mại (Q5).
- **Lý do**: AC-F35-05; đề án hứa "bản sao số mở", nên lớp nào có giấy phép chia sẻ tương tự (ODbL) thì bản sao số phát hành theo đúng
  giấy phép đó. Dữ liệu phi thương mại chỉ được nằm trong `eval/` (AGENTS.md mục 5).
- **Loại**: một tệp ghi chú tự do như `data/README.md` hiện nay (không kiểm được bằng máy).

## R-15 Lớp nhóm dễ tổn thương: số đếm theo thôn, che ô nhỏ

- **Quyết định**: `cuunan-drill twin build-vulnerable` đếm từ sổ hộ của F38 theo thôn và theo cờ (người cao tuổi, không tự di chuyển
  được, trẻ sơ sinh, sống một mình, nhà một tầng). Số từ 1 tới 4 ghi "<5" `[Mục tiêu]`; 0 giữ 0. Lớp là bảng theo mã thôn, kèm đa giác
  thôn nếu có; không có hình học dạng điểm. Bộ kiểm từ chối lớp có điểm, có trường dáng họ tên, số điện thoại hay địa chỉ, hoặc có số 1–4
  chưa che (AC-F35-30). Ở bản mô phỏng, sổ hộ là sổ tổng hợp khoảng 150 hộ của S1 (F38), lớp gắn `synthetic: true`. Với dữ liệu thật,
  lớp chỉ dựng khi F38 có sổ hộ thật và ban chỉ huy xã đồng ý (Q2).
- **Lý do**: catalog "tổng hợp, không có dữ liệu cá nhân"; một ô "1 người nằm liệt ở thôn X" trong thôn nhỏ đủ để nhận ra một nhà. Ngưỡng
  5 là ngưỡng che ô nhỏ thường dùng khi công bố số liệu; gắn nhãn mục tiêu vì chưa có tư vấn pháp lý.
- **Loại**: điểm từng hộ có làm mờ (vẫn nhận ra trong thôn thưa nhà); chỉ một tổng của cả xã (không dùng được cho kịch bản theo thôn).

## R-16 Học phần và bản sao số cho ba chủ đề

- **Quyết định**: ba học phần trong `docs/hoc-lieu/<ma>/` (`README.md` mục tiêu và thời lượng, `bai-giang.md`, `huong-dan-rut-kinh-nghiem.md`,
  dòng "người duyệt nghiệp vụ"), mỗi học phần một mẫu kịch bản `data/scenarios/D<n>-…/` có hai biến thể A, B và một bản sao số:

  | Học phần | Mẫu kịch bản | Bản sao số | Dựa trên mẫu hình |
  |---|---|---|---|
  | `lu-mien-trung` | D1 | xã Hòa Thịnh (22276), tổng hợp | S1 lũ Đông Đắk Lắk 11/2025 |
  | `lu-quet-mien-nui` | D2 | một xã miền núi tổng hợp, không mang tên xã thật | S3 Yagi 9/2024 |
  | `trieu-cuong-do-thi` | D3 | một phường tổng hợp của TP.HCM | S4 TP.HCM 9/2026 |

  D2 không đặt tên theo một xã thật bị lũ quét vì đó là một thảm họa có người chết; dùng tên tổng hợp tránh dựng lại nỗi đau của một
  cộng đồng thật thành bài tập. Không mẫu nào dùng tin của S2 (tập giữ riêng của F24).
- **Lý do**: catalog nêu ba chủ đề; đề án nêu học phần 2–3 giờ và diễn tập mỗi quý. Hai biến thể có sẵn cho phép so trước và sau ngay từ
  học phần đầu.
- **Loại**: dùng thẳng S1, S3, S4 (không có biến thể tương đương; S1 là kịch bản demo mà nhiều người đã thấy).

## R-17 Giao diện: bàn trực có dải "diễn tập", màn người huấn luyện riêng

- **Quyết định**: học viên dùng đúng bàn trực của F12 trong phòng diễn tập; khi `run_mode == drill`, bố cục console thêm dải "DIỄN TẬP ·
  <tên buổi>" màu riêng (thành phần của F41) ở mọi trang, kể cả trang người dân. Màn S20 gồm: `/dien-tap/huan-luyen` (chỉ vai `huan_luyen`:
  dòng thời gian, sự kiện sắp tới, tiêm tay, câu trả lời gọi lại, điều khiển phát lại của F04, danh sách lỗi bị che tới khi công bố) và
  `/dien-tap/bao-cao/[id]` (báo cáo; học viên chỉ thấy phần của mình). Màn Diễn tập hiện có (`web/src/app/(console)/dien-tap/page.tsx`)
  giữ cho GĐ0, GĐ1; từ GĐ2 chỉ hiện ở phòng diễn tập.
- **Lý do**: tập trên chính bàn trực thì kỹ năng chuyển được sang đêm lũ; dải màu riêng chống nhầm phòng.
- **Loại**: một giao diện tập riêng giản lược (không tập được bàn trực thật).

## R-18 Hiệu năng, giấy phép và phụ thuộc

- **Quyết định**: chấm 60 sự kiện là việc vài giây; SC-002 (≤ 60 giây) đo bằng kiểm thử trên buổi 60 sự kiện và buổi 2.000 sự kiện.
  Không thêm phụ thuộc vào `backend/` hay `web/`: băm dùng `hashlib`, muối dùng `secrets`, CSV dùng `csv` của Python, tệp cấu hình đọc
  lúc chạy là JSON. `data/tools/check_twin.py` chỉ dùng thư viện chuẩn như `data/tools/check_scenario.py`.
- **Lý do**: ADR-0007; không có nhu cầu nào thư viện chuẩn không đáp ứng.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cho tới khi có câu trả lời |
|---|---|---|---|
| Q1 | Xã thí điểm diễn tập, nhóm học viên, lịch theo quý | Vai A (`docs/tong-the/07-cau-hoi-mo.md` Q1) | Kiểm thử dùng học viên mô phỏng bằng script; bản sao số xã Hòa Thịnh là tổng hợp |
| Q2 | Ban chỉ huy xã đồng ý dựng lớp nhóm dễ tổn thương từ sổ hộ thật; ngưỡng che ô nhỏ | Vai A, tư vấn pháp lý | Chỉ dùng sổ hộ tổng hợp của F38; ngưỡng 5 `[Mục tiêu]` |
| Q3 | F26: thêm vai `huan_luyen` (chỉ ở phòng diễn tập); tầng xác thực chạy với kho tài khoản riêng của phòng diễn tập | Chủ F26 (Hiếu Ngô) | Phòng diễn tập dùng danh tính demo theo bí danh (T018); kiểm thử quyền của vai mới giữ đỏ |
| Q4 | F02: thêm các bản ghi `DRILL:*` vào danh mục hành động; bản ghi `EXTRACT` với tác nhân `drill-script` | Chủ F02 (Minh Ngô) | Bản ghi ghi theo data-model.md mục 7; danh mục cập nhật khi chủ F02 đồng ý (T090) |
| Q5 | Nguồn ranh giới xã mới cho bản sao số (sau sáp nhập 2025) và giấy phép | Vai A, Vai E | Bản sao số dùng ranh giới tổng hợp quanh tâm xã có nhãn "tổng hợp" |
| Q6 | Văn bản đồng ý của học viên (có nói về gợi ý sai cài sẵn); ai giữ bảng bí danh | Vai A | Chỉ học viên mô phỏng; mẫu văn bản đồng ý ở `docs/hoc-lieu/mau-dong-y.md` chờ duyệt (T085) |
| Q7 | Cố vấn nghiệp vụ phòng thủ dân sự duyệt học liệu | Vai A | Tài liệu ghi "chưa có cố vấn nghiệp vụ duyệt" |
| Q8 | F15, F17: dòng "DIỄN TẬP" ở đầu thẻ nhiệm vụ và báo cáo nhanh khi chạy ở phòng diễn tập | Chủ F15, F17 (Hiếu Ngô) | Phòng diễn tập thêm dòng ở bước xuất của chính nó (T026); kiểm thử giữ ca này |
