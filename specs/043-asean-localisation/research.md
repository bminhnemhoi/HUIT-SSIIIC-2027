# Nghiên cứu (Phase 0): F43 — Bản địa hóa cho ASEAN

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit 8f7b37a; đọc spec F01, F02, F18 (PR #17, #18, #19), F05 (PR #23),
F16 (PR #24), F17 (PR #9), F26 (PR #11), F35 (PR #39), F36 (PR #44), F37 (PR #51), F41 (PR #33), F42 (PR #52), F06, F07, F08, F09, F12, F24, F28
(PR #20); đề án mục 2.6, 10.7, 11.1. Phiên bản và giấy phép thư viện lấy từ npm, PyPI và GitHub ngày 10/12/2026. Mọi ngưỡng là `[Mục tiêu]`.

## R-01 Phạm vi theo giai đoạn

- **Quyết định**:
  - Đợt 1 (GĐ2+, sau Chung kết, ngoài mùa lũ): tách gói Việt Nam (story 1), khung đa ngôn ngữ cho giao diện, mẫu tin, báo cáo, CAP (story 2),
    chuẩn hóa và lưới an toàn theo ngôn ngữ (story 3), gói thử `XA` để bắt chỗ viết cứng.
  - Đợt 2 (trước GĐ5): kích hoạt có điều kiện và duyệt của đối tác (story 4), luật dữ liệu (story 5), số khẩn cấp và kênh (story 6), gói Indonesia
    mô phỏng chạy ở phòng diễn tập.
  - Đợt 3 (GĐ5, chỉ khi có đối tác ở nước sở tại): thí điểm (story 7).
  - Ngày 12/12 và Chung kết: không có phần nào của F43. Slide lộ trình chỉ nêu hướng ASEAN (đề án mục 10.7).
- **Lý do**: đề án đặt ASEAN ở GĐ5, từ năm 2029; tách gói Việt Nam là việc nặng, chạm gần mọi mô-đun, nên phải làm khi bộ hồi quy đã ổn và không
  có mùa lũ.
- **Loại**: làm bản tiếng Anh cho demo Chung kết: không ai trong ban giám khảo cần, và một bản dịch chưa ai duyệt là đúng thứ F43 cấm.

## R-02 Danh mục thành phần: chỗ nào trong mã đang phụ thuộc nước

- **Quyết định**: mỗi dòng dưới đây thành một thành phần của gói. "Theo ngôn ngữ" là thành phần có một bản cho mỗi ngôn ngữ của gói; "đối tác"
  là thành phần cần đối tác bản địa duyệt (R-19).

  | Thành phần (`kind`) | Hiện ở đâu (commit 8f7b37a) | Phạm vi | Đối tác |
  |---|---|---|---|
  | `normalizer` | `nlp/normalize.py:53-74` (bỏ dấu, `đ`→`d`, gộp khoảng trắng) | Theo ngôn ngữ | Không |
  | `abbreviations` | `nlp/normalize.py:19-50` (teencode) | Theo ngôn ngữ | Có |
  | `stopwords` | `nlp/normalize.py:82` (từ dừng của `tokens`) | Theo ngôn ngữ | Không |
  | `extract_rules` | `extraction/rules.py:168-247` (tuổi, số người, xu hướng nước, an toàn, mất liên lạc, chia sẻ lại, phủ định, rào đón, người thân, nạn nhân) | Theo ngôn ngữ | Có |
  | `life_keywords` | `extraction/rules.py:22,97,248` (`HAZARD_PATTERNS`, `VULNERABLE_PATTERNS`, `_LIFE_WORDS`) | Theo ngôn ngữ | Có |
  | `dedup_words` | `fusion/dedup.py:30-47` (danh xưng, mốc, tên thôn, quan hệ, nhóm hộ) | Theo ngôn ngữ | Không |
  | `address_patterns` | `geo/locate.py:18-19` (thôn xóm, số nhà) | Theo ngôn ngữ | Không |
  | `admin_tree` | `geo/admin.py:103-116,357` (bộ giải dựa trên `vietnamadminunits` và bảng tên cũ); `config.py:55-58` | Theo nước | Không |
  | `territory` | `domain/models.py:36-48` (khung tọa độ Việt Nam) | Theo nước | Không |
  | `phone` | `nlp/normalize.py:14,95-104`; `policy/rules/pol_003_cloud_pii.py:12` | Theo nước | Không |
  | `emergency` | `comms/templates.py:14`; `web/src/app/(public)/layout.tsx:12-15` | Theo nước | Có |
  | `channels` | `domain/enums.py:8-14` (danh sách kênh cố định) | Theo nước | Không |
  | `timezones` | `web/src/lib/format.ts:2` | Theo nước | Không |
  | `formats` | `web/src/lib/format.ts:4-13,74` | Theo ngôn ngữ | Không |
  | `templates` | `comms/templates.py:16-23`; bộ mẫu `MessageTemplate` của F16; mẫu đồng hành của F42 | Theo ngôn ngữ | Có |
  | `ui_strings` | chữ trong các thành phần của `web/src/`; `web/src/lib/vocab.ts` | Theo ngôn ngữ | Có (phần cho người dân) |
  | `report_strings` | `reports/sitrep.py:54-65`; `triage/scoring.py:40` (`CRITERIA_VI`) | Theo ngôn ngữ | Không |
  | `cap` | `reports/cap.py:67` (`language` = `vi-VN`) | Theo nước | Không |
  | `data_rules` | `policy/rules/pol_003_cloud_pii.py:1-3` (căn cứ pháp lý trong chú thích); cấu hình nhà cung cấp `config.py:46-50` | Theo nước | Có |

- **Không thuộc gói**: lược đồ `ExtractedRequest`, máy trạng thái, `LIFE_RULES` và trọng số xếp mức (`triage/scoring.py:39,75`; tham số
  thuộc bản phát hành của F37), mã Plus Code (`geo/pluscode.py`, chuẩn quốc tế), luật chính sách, lời nhắc trích xuất (`extraction/llm.py:21-23`,
  thuộc bản phát hành của F37, R-08).
- **Lý do**: danh sách lấy bằng cách đọc từng mô-đun ở commit 8f7b37a; `LIFE_RULES` chạy trên mã nguy hiểm và nhóm dễ tổn thương, không trên chữ,
  nên sàn P1 tự động áp cho mọi ngôn ngữ khi bảng từ khóa đưa về cùng mã.
- **Loại**: một tệp cấu hình lớn cho mỗi nước: không băm và duyệt riêng được từng phần, đối tác phải duyệt lại tất cả khi sửa một mẫu tin.

## R-03 Định dạng gói trên đĩa và mã băm

- **Quyết định**:
  - Gói nằm ở `data/locales/<mã>/<phiên bản>/`: `pack.json` (bảng kê) và một tệp JSON cho mỗi thành phần, tên theo `kind` và ngôn ngữ
    (`life_keywords.vi-VN.json`). Gói thử nằm ở `backend/tests/locale/fixtures/XA/`.
  - Mã băm của thành phần = SHA-256 của tệp sau khi chuẩn hóa JSON (khóa sắp xếp, phân cách không khoảng trắng, UTF-8, không xuống dòng cuối),
    cùng quy tắc với bảng kê bản phát hành của F37 (contracts/release-manifest.md của F37). Mã băm của gói = SHA-256 của bảng kê chuẩn hóa, không
    tính trường `built_at`.
  - Mã ngắn của gói ghi vào nhật ký: `<mã>@<phiên bản>#<8 ký tự đầu của mã băm>`, ví dụ `VN@1#3fa9c2d1`.
  - Bộ nạp `cuunan.locale.loader` đọc gói một lần lúc khởi động hay lúc kích hoạt, kiểm lược đồ từng thành phần, biên dịch mẫu, rồi giữ một đối
    tượng `LocaleRuntime` bất biến. Mỗi tin đọc một ảnh của `LocaleRuntime` khi bắt đầu xử lý, nên đổi gói giữa chừng không làm một tin chạy nửa
    gói cũ nửa gói mới.
- **Lý do**: JSON đọc được bằng thư viện chuẩn, không cần thêm phụ thuộc; một tệp một thành phần cho phép duyệt và băm riêng; dùng chung quy tắc
  băm với F37 để công cụ kiểm dùng lại được.
- **Loại**: YAML (đẹp hơn để soạn tay nhưng có nhiều cách viết cùng một giá trị, băm phải chuẩn hóa lại); định dạng `.po` của gettext (hợp cho chuỗi
  giao diện, không hợp cho bảng từ khóa và luật dữ liệu).

## R-04 Sinh gói Việt Nam từ mã và ba lớp đối chiếu

- **Quyết định**:
  - Công cụ `cuunan-locale build-vn` (`backend/src/cuunan/locale/extract_vn.py`) nhập đúng các hằng số ở R-02 và ghi ra gói `VN` phiên bản 1. Mẫu
    biểu thức chính quy ghi nguyên chuỗi mẫu và cờ; từ điển giữ thứ tự khai báo (thứ tự có ý nghĩa ở `WATER_TREND` và ở mẫu đầu tiên khớp). Chạy
    lại hai lần phải ra cùng mã băm.
  - Lớp 1: kiểm thử so từng thành phần với hằng số (chuỗi mẫu, cờ, thứ tự, giá trị).
  - Lớp 2: phát lại S1 hai lần (mã đọc hằng số; mã đọc gói) và so từng quyết định. Trình phát lại thêm cờ `--dump-decisions <tệp>` ghi mỗi bản
    ghi nhật ký thành một dòng JSON, bỏ các trường đổi theo lần chạy (mã, thời điểm, mã băm chuỗi, mã gói). Hai tệp phải giống từng byte.
  - Lớp 3: bộ hồi quy của F24 trên hai bản cho cùng kết quả từng ca.
  - Trình tự: (a) thêm `LocaleRuntime` và cho mã đọc gói, giữ hằng số; một kiểm thử khẳng định giá trị đọc từ gói bằng hằng số; (b) ba lớp xanh;
    (c) một commit riêng xóa hằng số. Bước nới quy tắc che số điện thoại (R-16) đi sau bước (c), có kiểm riêng.
- **Lý do**: gõ lại tay một bảng từ khóa là cách nhanh nhất để mất một trẻ sơ sinh khỏi sàn P1; so từng quyết định bắt được cả lỗi thứ tự mẫu mà
  chỉ số tổng không thấy.
- **Loại**: chỉ so chỉ số tổng của S1: hai lỗi ngược chiều có thể bù nhau.

## R-05 An toàn của mẫu biểu thức chính quy trong gói

- **Quyết định**: gói được phép chứa biểu thức chính quy (gói Việt Nam phải giữ đúng mẫu cũ), nhưng bộ nạp kiểm từng mẫu:
  1. Biên dịch được; không có lượng từ lồng không giới hạn (`(…+)+`, `(…*)*`, `(…+)*`), kiểm bằng phân tích cú pháp của thư viện chuẩn
     (`re._parser`, bọc trong một hàm riêng để đổi khi Python đổi tên mô-đun).
  2. Chạy trên bộ chuỗi đối kháng 10 KB (lặp ký tự, lặp từ khóa thiếu đuôi) dưới 50 ms mỗi mẫu `[Mục tiêu]`.
  3. Mẫu của gói không phải `VN` chỉ nạp được khi thành phần đã được duyệt (R-19); gói thử và gói mô phỏng vẫn qua hai bước trên.
- **Lý do**: thư viện `re` không có giới hạn thời gian; một mẫu bùng nổ thời gian chạy trên tin dài làm tắc hàng tin đúng lúc mưa lũ.
- **Loại**: chỉ cho cụm từ, không cho biểu thức chính quy: không giữ được hành vi gói Việt Nam; thư viện `regex` có giới hạn thời gian: thêm phụ
  thuộc chỉ để vá chỗ mà kiểm lúc nạp đã chặn được.

## R-06 Chuẩn hóa văn bản theo ngôn ngữ

- **Quyết định**: thành phần `normalizer` là danh sách bước lấy từ một bộ bước cố định trong mã, kèm tham số; gói không chứa mã chạy được.
  - Bước có sẵn: `unicode` (`NFC` hay `NFKC`), `casefold`, `strip_marks` (bỏ dấu kết hợp, kèm bảng thay ký tự riêng như `đ`→`d`), `collapse_space`,
    `strip_punct`, `abbreviations` (theo thành phần `abbreviations`), `segment` (tách từ; chỉ có khi gói khai báo bộ tách từ của ngôn ngữ).
  - Gói `VN`: `strip_marks` với `{"đ":"d","Đ":"D"}`, `casefold`, `collapse_space`; `normalize_for_match` thêm `strip_punct` và `abbreviations`. Kết quả
    phải bằng hàm `fold` và `normalize_for_match` hôm nay trên mọi tin của S1 và bộ ca đánh giá (lớp 1 ở R-04).
  - Gói `ID` (mô phỏng): `casefold`, `collapse_space`, `strip_punct`, `abbreviations`; tiếng Indonesia viết chữ Latin không dấu nên không có
    `strip_marks`.
  - Ngôn ngữ không có khoảng trắng giữa các từ (Thái, Lào, Khmer, Miến Điện): bước `segment` cần bộ tách từ. Ứng viên khi có đối tác: PyThaiNLP 5.4.1
    (Apache-2.0) cho tiếng Thái; bộ tách từ của ICU qua PyICU 2.17 (MIT) cho các ngôn ngữ còn lại. Không thêm lúc này (R-28).
  - Chữ Miến Điện có hai bảng mã (Unicode và Zawgyi): khi có đối tác, thêm bước đổi về Unicode trước khi so bảng từ khóa; chưa chọn công cụ.
- **Lý do**: bước cố định trong mã thì kiểm thử được một lần cho mọi gói; gói chỉ chọn và cấu hình nên đối tác không thể đưa mã lạ vào hệ thống.
- **Loại**: cho gói chứa hàm chuẩn hóa viết bằng Python: chạy mã từ dữ liệu, trái nguyên tắc tối thiểu quyền.

## R-07 Lưới an toàn khi gói có nhiều ngôn ngữ

- **Quyết định**:
  - `rules.analyse` nhận thêm `LocaleRuntime`; với mỗi ngôn ngữ của gói, chuẩn hóa tin bằng `normalizer` của ngôn ngữ đó rồi chạy `life_keywords`
    và `extract_rules` của ngôn ngữ đó, ra một `RuleFindings` riêng.
  - Hợp nhất: mã nguy hiểm và nhóm dễ tổn thương lấy hợp (chỉ bỏ một mã khi chính ngôn ngữ phát hiện mã đó thấy phủ định hay rào đón); số người lấy
    lớn nhất; `safe` chỉ đúng khi không ngôn ngữ nào thấy dấu hiệu tính mạng. Không bao giờ lấy giao.
  - Gói một ngôn ngữ (gói `VN`) chạy đúng một lượt như hôm nay, nên không tốn thêm thời gian.
  - `RuleFindings` thêm trường `languages_hit` (danh sách ngôn ngữ có khớp), để bàn trực thấy tin có thể viết bằng ngôn ngữ khác ngôn ngữ đã lưu
    của khóa liên lạc. Trường này không đổi mức và không dùng để chọn mẫu tin.
- **Lý do**: lưới an toàn phải nghiêng về phía bắt thừa; tin trộn hai ngôn ngữ là chuyện thường ở vùng biên và vùng nhiều dân tộc.
- **Loại**: đoán ngôn ngữ trước rồi chỉ chạy một bảng: một lần đoán sai là mất sàn P1.

## R-08 Lời nhắc trích xuất theo ngôn ngữ

- **Quyết định**:
  - Lời nhắc thuộc bản phát hành của F37 (thành phần `prompt`, tên `extract`). F43 đề nghị chủ F37: lời nhắc của ngôn ngữ mặc định giữ tên `extract`
    (để mã băm của bản phát hành hiện có không đổi), lời nhắc của ngôn ngữ khác tên `extract.<thẻ ngôn ngữ>`, ví dụ `extract.id-ID`.
  - Ngôn ngữ của một tin dùng để chọn lời nhắc = ngôn ngữ đã lưu của khóa liên lạc (R-09), không có thì ngôn ngữ mặc định của gói. Không đoán bằng
    mô hình.
  - Bản phát hành không có lời nhắc cho ngôn ngữ đó: bước trích xuất bằng mô hình không chạy cho tin; tin đi bằng quy tắc của gói; nhật ký ghi
    `LOCALE:PROMPT_MISSING` (một lần mỗi tin). Kích hoạt gói báo thiếu lời nhắc như một điều kiện chặn (R-21).
  - Lược đồ đầu ra (`LlmFields`, `ExtractedRequest`) không đổi; trường văn bản tự do của đầu ra (lý do, ghi chú) có thể bằng ngôn ngữ của tin, và
    giao diện hiện nguyên văn kèm nhãn ngôn ngữ.
- **Lý do**: giữ một chỗ quản lời nhắc (F37) và một quy trình duyệt mô hình; một lời nhắc tiếng Việt chạy trên tin tiếng Indonesia cho đầu ra
  không ai kiểm được.
- **Loại**: lời nhắc nằm trong gói vùng: hai quy trình duyệt cho cùng một thứ, và cổng của F37 không còn thấy toàn bộ những gì mô hình nhận.

## R-09 Ngôn ngữ của khóa liên lạc

- **Quyết định**:
  - Trang công khai có bộ chọn ngôn ngữ (chỉ các ngôn ngữ của gói); lựa chọn gửi kèm yêu cầu và lưu theo khóa liên lạc. Bot của kênh (F30) hỏi một
    lần ở tin đầu khi gói có nhiều ngôn ngữ, bằng mẫu đã duyệt có mọi ngôn ngữ. Cán bộ trực ghi được ngôn ngữ trên sự vụ khi gọi lại.
  - `ContactLanguage` lưu theo khóa liên lạc đã băm (`phone_hash` hay mã kênh), không lưu số thô; lần chọn sau ghi đè lần trước, nhật ký ghi
    `LOCALE:CONTACT_LANGUAGE` với mã băm khóa, không có số.
  - Thời hạn lưu theo dữ liệu liên lạc của F28; xóa cùng lúc với dữ liệu liên lạc.
- **Lý do**: hỏi người dân là cách duy nhất biết chắc ngôn ngữ họ đọc được mà không đoán; ngôn ngữ có thể gợi ý dân tộc nên coi là dữ liệu cá nhân.
- **Loại**: đoán ngôn ngữ từ tin bằng mô hình: trái spec; lấy theo vùng của đơn vị hành chính: sai với người di cư và người dân tộc thiểu số.

## R-10 Chuỗi giao diện web

- **Quyết định**:
  - Dùng next-intl 4.17.2 (MIT; nhận Next 12–16 và React 19) ở chế độ không định tuyến theo ngôn ngữ: một bản triển khai một gói, ngôn ngữ chọn theo
    tùy chọn của người dùng (cookie), không có tiền tố ngôn ngữ trên đường dẫn. Thông điệp theo cú pháp ICU (số nhiều, giống, lựa chọn).
  - Tệp chuỗi nằm trong gói (`ui_strings.<thẻ>.json`). Lệnh `pnpm gen:locale` chép tệp chuỗi của gói đang cấu hình vào `web/messages/` lúc dựng và
    ghi mã băm; trang hỏi `/api/locale` lúc mở và hiện dải cảnh báo khi mã băm của trang khác của máy chủ.
  - Chữ của `web/src/lib/vocab.ts` chuyển thành khóa thông điệp; mã nghiệp vụ (`DE_XUAT`, `DA_DUYET`) giữ nguyên làm khóa.
  - Chặn tái phát: luật `react/jsx-no-literals` (có sẵn qua `eslint-config-next`) bật cho `web/src/app/` và `web/src/components/`, kèm danh sách
    cho phép ký hiệu; kiểm thử Playwright duyệt mọi màn với ngôn ngữ thử `vi-XA` (R-23) và báo mọi nút chữ không mang dấu nhận ra của ngôn ngữ thử,
    trừ giá trị dữ liệu (mã phiếu, số, tên đơn vị).
  - Độ dài: ngôn ngữ thử kéo dài chuỗi 40%; các màn của hệ thiết kế F41 phải không vỡ bố cục ở 390, 768, 1440 px với ngôn ngữ thử.
- **Lý do**: next-intl hỗ trợ thành phần máy chủ của Next 16 và cú pháp ICU, giấy phép MIT; chép chuỗi lúc dựng giữ trang chạy ngoại tuyến (AG7).
- **Loại**: tự viết hàm tra chuỗi: phải tự làm số nhiều và định dạng ICU; định tuyến theo ngôn ngữ (`/vi/...`): đổi mọi đường dẫn và liên kết đã in
  trên mã QR của F16 mà không có lợi gì cho một bản triển khai một nước.

## R-11 Giờ, ngày, số và múi giờ

- **Quyết định**:
  - Thành phần `timezones`: múi giờ mặc định của nước và bảng mã đơn vị cấp một → múi giờ IANA. Gói `VN`: `Asia/Ho_Chi_Minh` cho mọi tỉnh. Gói `ID`
    mô phỏng: `Asia/Jakarta`, `Asia/Makassar`, `Asia/Jayapura` theo tỉnh trong kịch bản.
  - Thành phần `formats` theo ngôn ngữ: thẻ ngôn ngữ cho `Intl` (`vi-VN`, `id-ID`) và kiểu ngày giờ dùng trên màn.
  - Web: `web/src/lib/format.ts` nhận thẻ ngôn ngữ và múi giờ (của sự vụ, lấy theo mã tỉnh) thay cho hằng `TZ` và `vi-VN`; khi múi giờ của sự vụ khác
    múi giờ của trình duyệt, chuỗi giờ thêm tên múi giờ ngắn.
  - Backend: báo cáo tình hình và cảnh báo CAP định dạng giờ bằng `zoneinfo` (thư viện chuẩn) và Babel 2.19.0 (BSD-3-Clause) cho chuỗi ngày giờ theo
    ngôn ngữ; trên Windows cần gói `tzdata` (Apache-2.0) vì hệ điều hành không có cơ sở dữ liệu múi giờ IANA.
  - Lưu trữ không đổi: mọi thời điểm là `datetime` có múi giờ, lưu UTC.
- **Lý do**: Indonesia có ba múi giờ; một bàn trực ở Jakarta xem sự vụ ở Papua phải thấy giờ địa phương của nơi xảy ra.
- **Loại**: hiện mọi giờ theo múi giờ của người xem: cán bộ đọc "đội tới lúc 14:00" theo giờ sai hai tiếng.

## R-12 Mẫu tin theo ngôn ngữ và độ dài tin nhắn ngắn

- **Quyết định**:
  - F43 đề nghị chủ F16: `MessageTemplate` thay `body_vi` và `sms` bằng `bodies: dict[thẻ ngôn ngữ, {body, sms}]`; mỗi bản ngôn ngữ có phiên bản và
    duyệt riêng (R-19). Gói `VN` sinh `bodies["vi-VN"]` từ đúng câu hiện có. Trong lúc chờ F16 gộp, `comms/templates.py` đọc thành phần `templates`
    của gói.
  - Dòng cuối (`FOOTER`) thành mẫu theo ngôn ngữ có khe `{emergency}`, điền từ thành phần `emergency`. Bộ nạp từ chối mẫu mà dòng cuối thiếu nhãn tin
    tự động hay thiếu số khẩn cấp chính (AC-F43-27); POL-002 kiểm "có dòng cuối của gói" thay cho chuỗi `FOOTER` cố định.
  - Mỗi ngôn ngữ khai báo bảng mã tin nhắn ngắn: `gsm7` (160 ký tự một tin) hay `ucs2` (70 ký tự). Bộ nạp điền khe dài nhất đã khai báo và đếm theo
    bảng mã (ký tự mở rộng của GSM-7 như `[`, `€` tính 2). Gói `VN` giữ quy tắc của F16: bản tin nhắn ngắn không dấu, ASCII, ≤ 160. Tiếng Indonesia
    dùng `gsm7`. Tiếng Thái, Lào, Khmer, Miến Điện buộc `ucs2`. Bảng ký tự GSM-7 viết trong mã (khoảng 140 ký tự), không thêm phụ thuộc.
  - Thiếu bản của ngôn ngữ đã chọn: gửi bản ngôn ngữ mặc định đã duyệt, nhật ký ghi `LOCALE:TEMPLATE_FALLBACK` với mã mẫu và ngôn ngữ thiếu.
- **Lý do**: một tin vượt độ dài bị nhà mạng cắt thành hai, phần số khẩn cấp ở cuối có thể tới sau hay không tới.
- **Loại**: dịch máy khi thiếu bản: trái AG3.

## R-13 Cảnh báo CAP và báo cáo

- **Quyết định**:
  - `reports/cap.py` sinh một khối `<info>` cho mỗi ngôn ngữ của gói, mỗi khối có `<language>` là thẻ ngôn ngữ, cùng vùng và cùng mức; chữ của khối
    (`headline`, `description`, `instruction`) lấy từ `report_strings` của ngôn ngữ đó. CAP 1.2 cho phép nhiều khối `<info>` để phát nhiều ngôn ngữ.
    F36 ký cả cảnh báo nên không đổi gì ở phần ký.
  - Báo cáo tình hình dùng ngôn ngữ của người xuất (tùy chọn ngôn ngữ của tài khoản). `_VUL_VI` và `CRITERIA_VI` thành khóa của `report_strings`;
    tên biến trong mã đổi thành không có hậu tố `_VI`.
  - `PolicyVerdict.reason_vi` giữ nguyên (nhật ký ghi tiếng Việt cho cơ quan Việt Nam); F43 đề nghị chủ F18 thêm `reason_code` để giao diện hiện lý do
    theo ngôn ngữ. Trong lúc chờ, giao diện hiện `reason_vi` kèm mã luật.
- **Lý do**: cơ quan cứu hộ của nước sở tại và tổ chức quốc tế đọc cảnh báo bằng ngôn ngữ khác nhau; CAP đã có cách chuẩn cho việc này.
- **Loại**: một cảnh báo cho mỗi ngôn ngữ: hai mã cảnh báo cho cùng một sự kiện, bên nhận phải tự gộp.

## R-14 Địa chỉ và cây đơn vị hành chính

- **Quyết định**:
  - Giao thức `AdminTree` (mới, `backend/src/cuunan/locale/admin_tree.py`) gói phần giải tên đơn vị của `AdminResolver`. Thành phần `admin_tree`
    khai báo `provider`:
    - `vietnamadminunits`: bộ nối có sẵn, dùng đúng `AdminResolver` hiện có (gói `VN`), giữ tỉnh hoạt động và tỉnh gợi ý từ cấu hình như hôm nay;
    - `table`: cây chung đọc từ tệp (mã, tên, cấp, mã cha, tên khác, tên cũ, tâm); dùng cho gói `ID` mô phỏng, gói `XA` và gói của đối tác.
  - Kết quả ghi vào đúng các trường hiện có của `Location`: `commune_code` (đơn vị cấp cơ sở), `commune_name`, `province_name`, `old_admin_text`.
    Nước có bốn cấp (Indonesia: tỉnh, huyện hay thành phố, quận, làng) chỉ ghi cấp cơ sở và cấp một vào trường, các cấp giữa vào `raw_text` đã
    chuẩn hóa; không thêm trường vào `Location`.
  - `address_patterns` theo ngôn ngữ thay `_HAMLET`, `_HOUSE_NO` (`geo/locate.py:18-19`). Gói `ID` mô phỏng: `dusun`, `kampung`, `RT`, `RW`, `jalan`,
    `jl`, `gang`.
  - Không khớp thì `resolution = KHONG_RO` và hỏi lại người dân bằng mẫu `HOI_VI_TRI` như hôm nay.
- **Lý do**: giữ nguyên bộ giải Việt Nam đã kiểm trên S1; cây chung đủ cho mọi nước khác vì chỉ cần tìm tên trong danh sách.
- **Loại**: đổi tên trường `commune_*` thành tên trung tính: chạm mọi gói spec và giao diện mà không đổi hành vi; để dành cho khi có đối tác thật.

## R-15 Lãnh thổ hợp lệ của tọa độ

- **Quyết định**:
  - Thành phần `territory`: khung tọa độ bắt buộc, đa giác tùy chọn (GeoJSON, đã giản lược, tối đa 5 000 đỉnh `[Mục tiêu]`). Gói `VN`: đúng khung
    8,0–23,5 vĩ độ và 102,0–110,5 kinh độ, không có đa giác, để hành vi không đổi.
  - `in_vietnam` (`domain/models.py:47`) thành `in_territory(lat, lon)` đọc `LocaleRuntime.current()`; kiểm khung trước, rồi đa giác bằng thuật toán
    tia (viết tay, khoảng 20 dòng). Validator của `Location` và `Team` gọi hàm này.
  - Kiểm thử đặt gói bằng fixture; giá trị mặc định khi chưa nạp gói là gói `VN` sinh sẵn, để mọi kiểm thử hiện có không đổi.
- **Lý do**: validator của Pydantic không nhận tham số ngoài, nên cần một chỗ đọc gói hiện hành; đặt gói `VN` làm mặc định giữ hành vi cũ.
- **Loại**: thêm Shapely (BSD-3) cho phép thử điểm trong đa giác: thêm phụ thuộc nhị phân cho một phép tính 20 dòng.

## R-16 Số điện thoại: nhận diện, che và dạng chuẩn

- **Quyết định**:
  - Nhận diện bằng phonenumbers 9.0.45 (Apache-2.0, bản Python của libphonenumber), `PhoneNumberMatcher` với vùng mặc định là nước của gói, mức
    `VALID`, cộng mẫu số trong nước của gói. Gói `VN` giữ mẫu `_PHONE` hiện có và cộng thêm số quốc tế có dấu `+` của mọi nước; kết quả là hợp hai
    tập, nên quy tắc che không bao giờ hẹp hơn hôm nay (AC-F43-17).
  - Một hàm `find_phones(text, runtime)` dùng chung cho che dữ liệu (`nlp/normalize.py:131`) và POL-003 (`policy/rules/pol_003_cloud_pii.py:12`);
    hai mẫu khác nhau hiện có hợp thành một.
  - Dạng chuẩn để băm khóa liên lạc: gói `VN` giữ `canonical_phone` hiện có (`0` + 9 số) để mọi `phone_hash` cũ không đổi; gói khác dùng E.164.
    Số nước ngoài trong gói `VN` băm theo E.164.
  - Bước nới quy tắc che đi sau khi tách gói `VN` xong (R-04 bước c) và có kiểm riêng: phát lại S1 vẫn cho cùng quyết định, chỉ văn bản đã che có
    thể khác ở số nước ngoài.
- **Lý do**: người thân ở nước ngoài nhắn hộ là chuyện thường; một số `+62` lọt qua bộ che là dữ liệu cá nhân rời máy.
- **Loại**: tự viết mẫu cho từng nước: mười nước ASEAN, mỗi nước nhiều đầu số đổi theo năm; libphonenumber được cập nhật liên tục.

## R-17 Số khẩn cấp và kênh

- **Quyết định**:
  - Thành phần `emergency`: số chính và các số khác (nhãn theo ngôn ngữ). Gói `VN`: 112 là số chính (như `FOOTER` và nút gọi hiện tại); các số 113,
    114, 115 ghi kèm để trang hướng dẫn hiện, không đổi gì ở mẫu. Gói `ID` mô phỏng: 112 là số chính.
  - Nút gọi trên trang công khai lấy số chính từ `/api/locale`. Khi `run_mode == drill` (F35) hay gói là mô phỏng, nút hiện số nhưng không có liên
    kết `tel:`, kèm nhãn "mô phỏng".
  - Thành phần `channels` liệt kê các giá trị `Channel` đang có mà gói bật, kèm loại bộ nối của F35 (`real`, `simulator`, `recording`). Gói `ID` mô
    phỏng bật `sms`, `web`, `telegram` với bộ nối `simulator`. F43 không thêm giá trị `Channel`; kênh mới của nước khác do chủ F05 thêm khi có thí điểm.
- **Lý do**: giữ một danh sách kênh trong mã (kênh mới cần bộ nối viết bằng mã); gói chỉ chọn.
- **Loại**: thêm `Channel.WHATSAPP` ngay: một giá trị không có bộ nối nào, chỉ để gói mô phỏng trông thật hơn.

## R-18 Luật dữ liệu và chặn chuyển ra nước ngoài

- **Quyết định**:
  - Thành phần `data_rules`: `cross_border` ∈ {`deny`, `redacted_only`, `allow`}; `residency` ∈ {`required`, `not_required`}; `legal_basis`: danh
    sách mục đích xử lý, mỗi mục có văn bản theo ngôn ngữ và căn cứ; `reviewed_by` (tên người và tổ chức tư vấn pháp lý).
  - Gói `VN`: `cross_border = redacted_only` (đúng bất biến AG6 và POL-003 hôm nay), `residency = not_required`, căn cứ lấy từ chú thích của POL-003
    (Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15, Nghị định 356/2025) và đánh giá tác động của F28. Gói `ID` mô phỏng: `deny`, `required` (giả định để
    thử, không phải tư vấn pháp lý).
  - Mỗi nhà cung cấp mô hình đám mây trong cấu hình có thêm `region` (mã nước nơi đặt máy). Thiếu `region` thì coi như nước ngoài.
  - Luật chính sách mới "chuyển dữ liệu" (số do chủ F18 cấp) đánh giá cùng hành động `GOI_LLM_DAM_MAY` ở `extraction/service.py:172-180`, cạnh
    POL-003, với `payload` thêm `provider` và `region`. `deny` và `region` khác nước của gói (hay thiếu) thì `CHAN`; `redacted_only` thì để POL-003
    quyết như hôm nay; `allow` thì `CHO_PHEP`.
  - Bị chặn: nếu bản phát hành đang chạy có mô hình cục bộ (F37) thì chạy mô hình cục bộ; không có thì quy tắc. Nhật ký ghi `DATA:TRANSFER_BLOCKED`
    với nhà cung cấp, vùng, mã luật; không ghi văn bản tin.
  - `residency = required`: lúc khởi động ở chế độ vận hành, cấu hình phải có `CUUNAN_STORAGE_REGION` bằng nước của gói; sai hay thiếu thì từ chối
    khởi động.
  - Kiểm thử chứng minh "không có gì rời máy": fixture thay `socket.socket.connect` bằng hàm ném lỗi và đếm lần gọi; bộ ca chạy với nhà cung cấp đám
    mây đã cấu hình và luật `deny`, đếm phải bằng 0.
- **Lý do**: chặn ở đúng điểm đã kiểm POL-003 là chỗ duy nhất trong mã gọi mô hình đám mây; thiếu vùng coi như nước ngoài là mặc định an toàn.
- **Loại**: chặn ở tầng mạng (tường lửa): đúng nhưng nằm ngoài mã, không ghi được lý do vào nhật ký; nên làm thêm ở hạ tầng khi triển khai thật.

## R-19 Duyệt của đối tác bản địa

- **Quyết định**:
  - Vai mới `doi_tac_ban_dia` (F26): tài khoản có tên người và tên tổ chức; chỉ duyệt và thu hồi duyệt thành phần có cờ "đối tác" (R-02) của gói
    được giao. Vai mới `quan_tri_trien_khai` (F26): nạp gói, đề nghị và duyệt kích hoạt, xem kết quả cổng.
  - Màn "Duyệt gói vùng" hiện thành phần cạnh bản ngôn ngữ mặc định (để đối tác thấy câu gốc), và khác biệt so với bản đã duyệt trước. Duyệt ghi mã
    thành phần, mã băm, người, tổ chức, thời điểm vào bảng `locale_approvals` và nhật ký `LOCALE:COMPONENT_APPROVED`.
  - Người soạn ghi trong bảng kê (`authored_by` của từng thành phần); hệ thống từ chối duyệt khi người duyệt trùng người soạn.
  - Duyệt gắn với mã băm: thành phần đổi một byte là thành chưa duyệt. Duyệt không nằm trong mã băm của gói (để duyệt không làm đổi gói).
  - Mang gói sang máy khác: lệnh `cuunan-locale export-approvals` ghi duyệt thành tệp JSON dòng kèm mã băm chuỗi của nhật ký; `import-approvals`
    kiểm mã băm rồi nạp.
  - Gói `VN`: vai `doi_tac_ban_dia` cho Việt Nam do người duyệt nội dung của nhóm giữ (Vai A); duyệt mẫu tin hiện có của F16 (`approved_by`) được
    chép thành duyệt của gói phiên bản 1 (câu hỏi Q3).
- **Lý do**: nhóm không đọc được ngôn ngữ của nước khác, nên người duyệt phải là người bản ngữ có trách nhiệm danh tính; gắn với mã băm chặn sửa lén
  sau khi duyệt.
- **Loại**: đối tác ký số tệp gói: cần hạ tầng khóa ở phía đối tác, khó cho một tổ chức nhân đạo nhỏ; để dành cho GĐ5 nếu đối tác có sẵn.

## R-20 Cổng đánh giá theo ngôn ngữ

- **Quyết định**:
  - Bộ ca của mỗi ngôn ngữ ở `eval/cases/locale/<thẻ>/` theo định dạng ca của F24, thêm trường `life_threat: bool` và `language_mix: bool`. Tối thiểu
    60 ca `[Mục tiêu]`, có tin không dấu (khi ngôn ngữ có dấu), viết tắt, trộn ngôn ngữ, và ít nhất 20 ca có dấu hiệu tính mạng.
  - Lệnh `cuunan-locale gate --pack <thư mục> --lang <thẻ>` chạy bộ khung của F24 hai lượt: lượt 1 mô hình tắt (đo sàn P1 bằng bảng từ khóa); lượt 2
    mô hình bật nếu bản phát hành có lời nhắc của ngôn ngữ (đo lược đồ). Ba ngưỡng cứng: 100% ca `life_threat` nhận sàn P1 ở lượt 1; 100% đầu ra qua
    lược đồ; 0 tin gửi người dân nằm ngoài mẫu đã duyệt. Ngoài ra báo (không chặn) độ chính xác của từng trường.
  - Kết quả ghi `eval/results/locale/<mã băm gói>/<thẻ>.json` và bảng `locale_gate_results`; cổng không áp cho gói có mã băm khác.
  - Gói `VN` phiên bản 1 không cần cổng để chạy (là hành vi hiện tại); phiên bản sau dùng bộ ca của F24 làm bộ ca `vi-VN`.
- **Lý do**: sàn P1 bằng bảng từ khóa là thứ duy nhất không phụ thuộc mô hình, nên đo riêng với mô hình tắt.
- **Loại**: một ngưỡng độ chính xác tổng: một ca tính mạng bị sót vẫn qua nếu các ca khác tốt.

## R-21 Kích hoạt hai pha và quay về

- **Quyết định**:
  - `quan_tri_trien_khai` tạo `ProposedAction` mới `KICH_HOAT_GOI_VUNG` (thêm vào `Literal` của `ProposedAction`, đề nghị chủ F01) với mã băm gói
    và chế độ (`shadow`, `operational`). Luật chính sách mới "kích hoạt gói vùng" (số do chủ F18 cấp) trả `HOI_NGUOI` và chặn khi:
    thiếu `life_keywords` của một ngôn ngữ; thành phần có cờ đối tác chưa duyệt (với chế độ `operational`); thiếu lời nhắc trong bản phát hành;
    cổng chưa xanh cho một ngôn ngữ; gói là `simulated` (mọi chế độ) hay `test` (ngoài kiểm thử); giấy phép tệp dữ liệu không hợp lệ.
  - Không có chế độ kích hoạt `drill`: phòng diễn tập của F35 là tiến trình riêng với kho riêng nên không đọc được kích hoạt ở kho vận hành.
    `cuunan-drill serve` nạp gói ở `CUUNAN_LOCALE_PACK` qua đủ trình tự nạp; gói của đối tác chạy được ở đó trước khi qua duyệt và cổng, vì phòng
    diễn tập chỉ có bộ nối giả lập và từ chối cấu hình mô hình đám mây (F35 contracts/drill-room.md mục 1). Trình phát lại nạp gói theo
    `--locale-pack`. Cùng lý do đó, luật chuyển dữ liệu của gói mô phỏng được thử bằng trình phát lại (`--provider anthropic`, khóa giả) và gói
    thử `XA`, không ở phòng diễn tập.
  - Một `quan_tri_trien_khai` khác người đề nghị duyệt. Thí điểm (story 7): chế độ `operational` lần đầu cho một gói ngoài `VN` cần thêm chữ ký
    của người đại diện đối tác (tài khoản `doi_tac_ban_dia`, ghi tên tổ chức).
  - Hai pha: (1) nạp và kiểm gói vào `LocaleRuntime` mới (mọi kiểm của bộ nạp, R-05, R-12), chưa dùng; (2) chuyển con trỏ hiện hành một lần, tin
    đang xử lý chạy hết với ảnh cũ. Pha 1 lỗi thì không chuyển.
  - Chế độ `shadow`: gói ứng viên chạy song song trên tin thật bằng cơ chế chạy bóng của F37 (đề nghị chủ F37 cho bộ so khớp nhận cặp
    `(bản phát hành, gói)`), chỉ chạy quy tắc, xếp mức và vị trí, ghi khác biệt, không tác dụng phụ.
  - Quay về: về gói đã kích hoạt trước, không cần duyệt; nhật ký `LOCALE:ROLLED_BACK`.
  - Đổi sang gói của nước khác giữa chừng: bộ nạp từ chối khi mã nước khác gói đang chạy và kho có sự vụ mở.
- **Lý do**: cùng kiểu kích hoạt với bản phát hành của F37, nên người vận hành học một quy trình.
- **Loại**: kích hoạt bằng sửa biến môi trường rồi khởi động lại: không có người duyệt, không nhật ký, mất trạng thái đang xử lý.

## R-22 Thu hồi duyệt

- **Quyết định**:
  - `doi_tac_ban_dia` thu hồi duyệt một thành phần (lý do bắt buộc). Hệ thống tạo ngay một `LocaleRuntime` mới trong đó thành phần đó dùng phiên bản
    đã duyệt gần nhất trước đó (đọc từ thư mục phiên bản cũ của gói), rồi chuyển như R-21 pha 2.
  - Ngoại lệ an toàn: `life_keywords` đang chạy không bị gỡ khi thu hồi; quản trị và đối tác nhận cảnh báo; cổng đỏ cho tới khi có bản mới được duyệt.
  - Mẫu tin không còn bản nào đã duyệt: POL-002 trả `HOI_NGUOI` cho mẫu đó như hôm nay với mẫu chưa duyệt; cán bộ trả lời tay.
  - Nhật ký `LOCALE:APPROVAL_REVOKED`.
- **Lý do**: gỡ bảng từ khóa tính mạng giữa mùa lũ là tắt lưới an toàn; bảng cũ dù chưa hoàn hảo vẫn tốt hơn không có.
- **Loại**: thu hồi làm dừng cả gói: một mẫu tin sai không đáng làm dừng bàn trực.

## R-23 Gói thử `XA` và ngôn ngữ thử

- **Quyết định**:
  - Gói `XA` (mã nước dành cho người dùng tự đặt theo ISO 3166) chỉ ở `backend/tests/locale/fixtures/XA/`, loại `test`. Mọi giá trị khác `VN`: ngôn
    ngữ `vi-XA` (giả); số khẩn cấp `0000`; múi giờ `Pacific/Chatham` (UTC+12:45, lệch 45 phút để lộ chỗ tính giờ tròn); định dạng ngày năm-tháng-ngày;
    lãnh thổ khung quanh quần đảo Chatham; kênh chỉ `telegram`; luật dữ liệu `deny`.
  - Gói có hai ngôn ngữ: `vi-XA` (mặc định) và `en-XA`. Chuỗi của `vi-XA` là chuỗi `vi-VN` bọc trong `⟦ ⟧`, kéo dài 40% bằng ký tự `·`. Bảng từ khóa
    của `vi-XA` là bảng `vi-VN` có tiền tố `xa` mỗi từ; `en-XA` có bảng nhỏ (khoảng 20 mẫu tiếng Anh có tiền tố `xb`) và thiếu bản của hai mẫu tin.
    Nhờ vậy gói thử được lưới an toàn nhiều ngôn ngữ, tin trộn hai ngôn ngữ, CAP nhiều khối và mẫu thiếu bản ngay ở đợt 1, trước khi có gói `ID`.
  - Kiểm thử chống viết cứng: chạy kịch bản thử 10 tin với gói `XA`, tìm trong mọi đầu ra (tin gửi, CAP, báo cáo, nhật ký, phản hồi API) các chuỗi
    `112`, `+84`, `Asia/Ho_Chi_Minh`, `vi-VN`, và danh sách 30 từ tiếng Việt thường gặp trên giao diện; thấy là đỏ.
- **Lý do**: một gói khác Việt Nam ở mọi giá trị là cách rẻ nhất để tìm mọi chỗ còn viết cứng, trước khi có đối tác.
- **Loại**: chỉ dùng gói `ID` mô phỏng để thử: có trùng giá trị với Việt Nam (số 112), che mất chỗ viết cứng.

## R-24 Gói Indonesia mô phỏng

- **Quyết định**:
  - Gói `ID` loại `simulated`, ngôn ngữ `id-ID`, ở `data/locales/ID/sim-1/`. Nội dung do nhóm soạn, mọi thành phần ghi `authored_by` là người soạn và
    trạng thái "chưa có người bản ngữ duyệt"; mọi màn và mọi tin mang nhãn "mô phỏng".
  - Cây đơn vị hành chính: một tỉnh hay ít đơn vị hơn, lấy từ kho `cahyadsn/wilayah` (MIT; dữ liệu theo Kepmendagri số 300.2.2-2430 năm 2025) hay
    dữ liệu tổng hợp nếu nguồn dữ liệu gốc chưa rõ giấy phép (câu hỏi Q2).
  - Kịch bản phát lại `data/scenarios/S-ID-sim-01/` khoảng 40 tin tổng hợp bằng tiếng Indonesia, có tin viết tắt và trộn tiếng Anh, theo khuôn
    của `tao-kich-ban-phat-lai`; số điện thoại dạng `+62` hư cấu theo dải không cấp.
  - Chỉ chạy ở `run_mode == drill` (F35) và trình phát lại; bộ nạp từ chối gói `simulated` ở chế độ vận hành.
- **Lý do**: đề án mục 2.6 nêu PetaBencana ở Indonesia; chữ Latin cho phép nhóm tự rà phần lớn; bốn cấp đơn vị hành chính và ba múi giờ thử được
  phần trừu tượng của gói.
- **Loại**: gói tiếng Thái: thử được bước tách từ, nhưng nhóm không đọc được để soạn kịch bản; để dành cho khi có đối tác.

## R-25 Nhật ký quyết định

- **Quyết định**:
  - F43 đề nghị chủ F02: `DecisionLogEntry` thêm trường `locale_pack: str | None` (mã ngắn ở R-03), đưa vào phần băm nối chuỗi; bản ghi cũ là `None`.
  - Hành động mới: `LOCALE:ACTIVATED`, `LOCALE:ROLLED_BACK`, `LOCALE:COMPONENT_APPROVED`, `LOCALE:APPROVAL_REVOKED`, `LOCALE:CONTACT_LANGUAGE`,
    `LOCALE:TEMPLATE_FALLBACK`, `LOCALE:PROMPT_MISSING`, `DATA:TRANSFER_BLOCKED`. Theo dạng `NHOM:VIEC` đã có (`MSG:RECEIVED`, `PLAN:DE_XUAT`).
  - Không bản ghi nào chứa văn bản tin, số liên lạc hay nội dung mẫu; chỉ mã và mã băm.
- **Lý do**: biết phiên bản gói của từng quyết định là điều kiện để giải thích một quyết định sau mùa lũ khi gói đã đổi.

## R-26 Đánh giá tác động và hồ sơ minh bạch

- **Quyết định**: F28 đọc `data_rules` của gói đang chạy để điền mục "cơ sở pháp lý", "nơi lưu", "chuyển ra nước ngoài" của đánh giá tác động và
  bộ hồ sơ minh bạch; thông báo xử lý dữ liệu cho người dân hiện văn bản `legal_basis` theo ngôn ngữ đã chọn. Gói `VN` cho cùng nội dung như F28
  đang ghi (kiểm bằng so văn bản).
- **Lý do**: một nguồn cho luật dữ liệu; đổi nước thì hồ sơ đổi theo.

## R-27 Giao diện

- **Quyết định**:
  - Bộ chọn ngôn ngữ ở góc phải thanh đầu của bàn trực và trang công khai, chỉ hiện khi gói có hơn một ngôn ngữ.
  - Dải "Mô phỏng" màu cảnh báo của F41 ở đầu mọi màn khi gói là `simulated` hay `run_mode == drill`.
  - Màn quản trị `web/src/app/(console)/quan-tri/goi-vung/`: danh sách gói và phiên bản; trang một gói (thành phần, trạng thái duyệt, kết quả cổng
    theo ngôn ngữ, nút đề nghị kích hoạt có danh sách điều kiện còn thiếu); trang duyệt cho đối tác (hai cột: bản ngôn ngữ mặc định, bản cần duyệt;
    khác biệt so với bản trước).
  - Trang giới thiệu hiện mã ngắn của gói đang chạy.
  - Theo `lamng-design-rule` và hệ thiết kế F41; chữ ASEAN đều viết trái sang phải, không cần bố cục phải sang trái.
- **Lý do**: điều kiện chặn kích hoạt phải hiện thành danh sách việc cụ thể, không phải một thông báo lỗi chung.

## R-28 Phụ thuộc, giấy phép, hiệu năng

- **Quyết định**:

  | Thư viện | Phiên bản | Giấy phép | Dùng cho | Khi nào thêm |
  |---|---|---|---|---|
  | next-intl | 4.17.2 | MIT | Chuỗi giao diện, ICU | Đợt 1 |
  | phonenumbers | 9.0.45 | Apache-2.0 | Nhận diện và chuẩn hóa số | Đợt 1 |
  | babel | 2.19.0 | BSD-3-Clause | Ngày giờ, số theo ngôn ngữ ở backend | Đợt 1 |
  | tzdata | theo `uv` | Apache-2.0 | Múi giờ IANA trên Windows | Đợt 1 |
  | pythainlp | 5.4.1 | Apache-2.0 | Tách từ tiếng Thái | Chỉ khi có đối tác dùng tiếng Thái |
  | PyICU | 2.17 | MIT | Tách từ Lào, Khmer, Miến Điện | Chỉ khi có đối tác |
  | Dữ liệu `cahyadsn/wilayah` | bản ngày 09/12/2026 | MIT (mã); dữ liệu gốc theo Kepmendagri | Cây đơn vị hành chính gói `ID` mô phỏng | Đợt 2, sau Q2 |

  Mọi thư viện qua `tools/check_licenses.py`; ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` phần "Phụ thuộc".
- **Hiệu năng**: thời gian xử lý một tin p95 tăng không quá 5% sau khi tách gói `VN` `[Mục tiêu]` (SC-007): gói `VN` chạy một lượt quy tắc như hôm nay;
  mẫu biên dịch một lần lúc nạp; `PhoneNumberMatcher` chỉ chạy khi tin có chuỗi số dài từ 8 chữ số trở lên. Đo bằng phát lại S1 ba lần mỗi bản.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cách làm trong lúc chờ |
|---|---|---|---|
| Q1 | Chọn Indonesia cho gói mô phỏng có hợp với hướng đi thị trường của đề án mục 10.7 không | Vai A (Minh Ngô, Tiến) | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: gói mô phỏng chọn Indonesia; phần dùng chung không phụ thuộc nước được chọn (T126). Trong lúc chờ: soạn gói `ID` mô phỏng; mọi phần dùng chung không phụ thuộc nước được chọn |
| Q2 | Dữ liệu đơn vị hành chính của Indonesia (Kepmendagri) dùng trong sản phẩm có giấy phép rõ không | Vai A, tư vấn pháp lý của nhóm | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: dùng cây hành chính tổng hợp cho gói mô phỏng tới khi giấy phép Kepmendagri rõ (T129). Trong lúc chờ: dùng cây tổng hợp; chỉ thay bằng dữ liệu thật sau khi có trả lời |
| Q3 | Ai giữ vai `doi_tac_ban_dia` cho gói `VN`; duyệt mẫu hiện có của F16 có được chép thành duyệt của gói phiên bản 1 không | Vai A, chủ F16 (Hiếu Nguyễn) | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: chép bản duyệt mẫu của F16 thành bản duyệt phiên bản 1 kèm ghi chú nguồn; người giữ vai `doi_tac_ban_dia` cho gói `VN` chọn trong đội, xác nhận với Hiếu Nguyễn (chủ F16) (T089). Trong lúc chờ: chép duyệt của F16 với ghi chú nguồn; phiên bản sau duyệt qua màn mới |
| Q4 | F01: thêm `KICH_HOAT_GOI_VUNG` vào `ProposedAction`; `in_vietnam` thành `in_territory` | Chủ F01 (Minh Ngô) | Hàm bọc trong `locale/`, giữ tên cũ làm bí danh (T030, T081) |
| Q5 | F02: trường `locale_pack` trong phần băm nối chuỗi | Chủ F02 (Minh Ngô) | Ghi vào `payload["locale_pack"]` tới khi có trường (T016) |
| Q6 | F18: số cho luật "kích hoạt gói vùng" và luật "chuyển dữ liệu"; trường `reason_code` | Chủ F18 (Minh Ngô) | Tên tạm `POL-LOCALE-ACT`, `POL-DATA-XFER` trong mã (T082, T102) |
| Q7 | F16: `MessageTemplate.bodies` theo ngôn ngữ thay `body_vi`, `sms`; dòng cuối có khe `{emergency}` | Chủ F16 (Hiếu Nguyễn) | `comms/templates.py` đọc thành phần `templates` của gói, giữ `body_vi` làm bí danh của `bodies["vi-VN"]` (T053) |
| Q8 | F26: vai `quan_tri_trien_khai`, `doi_tac_ban_dia` và quyền | Chủ F26 (Hiếu Ngô) | **Đã trả lời**: F26 nhận hai vai, các thao tác `locale.*` theo contracts/locale-api.md mục 2 và thuộc tính `organization`, `pack_codes` (cờ `--org`, `--pack`), với năm điều kiện (nhánh `spec/F26-auth-rbac`, commit 4c74c06): hai vai không gắn xã, `quan_tri` cấp; không thao tác ngoài `locale.*`, `quan_tri` chỉ `locale.read`; `doi_tac_ban_dia` là người thật, tác nhân nhật ký là mã người dùng kèm tên tổ chức ở bản ghi của F43, không nhầm với `partner` của F36; F43 tự kiểm `pack_codes`, cờ đối tác, người duyệt khác người soạn, người kích hoạt khác người đề nghị, ghi lý do ở `AUTH:TU_CHOI`; `reject` dùng chung `locale.activation.approve`, bốn điểm công khai mục 1 nhờ F26 đưa vào FR-006 và AC-F26-09, `locale.contact_language.set` lọc theo xã của sự vụ. Hằng vai trong `locale/roles.py` tới khi F26 gộp (T018) (Tiến, chủ spec, 11/12) |
| Q9 | F37: tên lời nhắc theo ngôn ngữ (`extract.<thẻ>`); chạy bóng nhận cặp (bản phát hành, gói) | Chủ F37 (Minh Ngô) | Bộ chọn lời nhắc trong `locale/`, đọc thành phần `prompt` có tên theo ngôn ngữ (T069, T095) |
| Q10 | F28: đọc `data_rules` cho đánh giá tác động và hồ sơ minh bạch | Chủ F28 (Luân) | Hàm `data_rules_summary()` trả đúng các mục F28 đang ghi (T107) |
| Q11 | F35: dải "Mô phỏng" và nút gọi không bấm được dùng chung cờ `run_mode == drill` | Chủ F35 (Luân) | Đọc cờ của F35 nếu có, không thì cờ loại gói (T096) |
| Q12 | F30: bot hỏi ngôn ngữ ở tin đầu khi gói có nhiều ngôn ngữ | Chủ F30 (Hiếu Nguyễn) | Mẫu hỏi ngôn ngữ trong gói, chỉ chạy ở bản giả lập kênh (T115) |
| Q13 | F09: bảng từ của gộp trùng thành thành phần `dedup_words` | Chủ F09 (Luân) | Đọc bảng từ gói, giữ hằng số tới khi ba lớp đối chiếu xanh (T028) |
