# Nghiên cứu (Phase 0): F42 — Trợ lý đồng hành phía người dân

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit 8f7b37a; đọc spec F05 (PR #23), F16 (PR #24), F32 (PR #26),
F38 (PR #25), F18 (PR #19), F26 (PR #11), F29 (PR #34), F30 (PR #35), F31 (PR #36), F37 (PR #51), F07, F11, F13, F24, F28 (PR #20); bản idea
thống nhất #13 mục 6.4, 6.5, 7. Phiên bản và giấy phép thư viện lấy từ npm và PyPI ngày 10/12/2026. Mọi ngưỡng là `[Mục tiêu]`.

## R-01 Phạm vi theo giai đoạn

- **Quyết định**:
  - GĐ2 (thí điểm một xã): hỏi đáp theo mẫu (story 1–3), vòng người thân (story 4), luật tin đồng hành (story 5), trang đồng hành chạy ngoại
    tuyến (story 6), danh mục mẫu và bộ ca đánh giá (story 9). Kênh thật theo F30 (Zalo OA, SMS) khi có; bản giả lập kênh khi chưa có.
  - GĐ3 (mùa mưa lũ 2027): ứng dụng tùy chọn bọc cùng mã web, cảm biến vận động, tín hiệu thiết bị (story 7), với một nhóm hộ tình nguyện.
  - GĐ4: chuyển tin qua máy gần và máy của đội (story 8), sau khi có kết quả thí điểm ứng dụng.
  - Ngày 12/12 và Chung kết: không có phần nào của F42. Slide lộ trình chỉ nêu ý tưởng (#13 mục 6.4).
- **Lý do**: #13 mục 6.4 đặt trợ lý ở GĐ2+; story 7, 8 cần điện thoại thật và người dùng tình nguyện, chỉ có sau thí điểm.
- **Loại**: làm trợ lý trò chuyện cho demo Chung kết: phải để mô hình viết lời thì mới "trò chuyện" được, trái AG3 và tiêu chí 1.

## R-02 Điểm nối vào luồng tin: chạy song song, không chặn cổng

- **Quyết định**:
  - Cổng của F05 giữ nguyên thứ tự: lưu tin gốc, che dữ liệu cá nhân, gọi `ReplyRouter.try_route` của F16. Khi F16 trả `NOT_A_REPLY`, tin vào
    hàng xử lý như cũ, và cổng phát sự kiện `message.accepted` sau khi giao dịch ghi tin đã xong.
  - `CompanionRouter` (mới, `backend/src/cuunan/companion/router.py`) đăng ký nhận `message.accepted`. Nó chạy trong hàng việc riêng, không
    giữ khóa nào của cổng, nên cổng không bao giờ chờ trợ lý.
  - "Phiếu đang mở" = khóa liên lạc có ít nhất một sự vụ chưa ở trạng thái kết thúc của F01, tra bằng bảng khóa liên lạc → phiếu của F16. Có
    nhiều phiếu: gửi mẫu `CHON_MA` của F16 trước khi trả lời. Không có phiếu: trợ lý bỏ qua tin.
  - Tin có câu hỏi vẫn gắn vào sự vụ như tin cập nhật theo luật gộp của F09 (cùng khóa liên lạc, phiếu đang mở). F42 không đổi luật gộp.
- **Lý do**: FR-002 đòi không tin nào bị giữ lại; chạy sau khi tin đã ghi là cách duy nhất bảo đảm điều đó dù trợ lý lỗi hay treo.
- **Loại**:
  - Chặn tin trước cổng để "trả lời câu hỏi thay vì tạo sự vụ": một câu hỏi như "nước tới mái rồi có nên leo lên không" là tin cập nhật quan
    trọng; trợ lý nuốt nó là mất tin.
  - Chỉ nhận câu hỏi qua một ô riêng trên trang web: mất câu hỏi qua SMS và Zalo, đúng nơi người dân hỏi nhiều nhất.

## R-03 Kiểm dấu hiệu nguy hiểm và dấu hiệu y tế: dùng lại F07 và F11

- **Quyết định**:
  - Bước 1 của `CompanionRouter` gọi `analyse(text)` của bộ quy tắc trích xuất (`backend/src/cuunan/extraction/rules.py:266`) trên văn bản
    đã chuẩn hóa (F06), rồi gọi hàm mới `life_rules_hit(findings, incident)` dùng đúng bảng `LIFE_RULES` của sàn P1
    (`backend/src/cuunan/triage/scoring.py:75-111`) trên bản xem của sự vụ có thêm các trường vừa trích. Có quy tắc kích hoạt → đường "nguy
    hiểm".
  - Hiện bảng `LIFE_RULES` đã đưa mọi tin có loại nguy hiểm cấp cứu y tế lên P1 (`backend/src/cuunan/triage/scoring.py:93`), và bộ mẫu cấp cứu y
    tế gồm cả bất tỉnh, khó thở, chảy máu, sốt cao, hết thuốc, bị thương (`backend/src/cuunan/extraction/rules.py:66-80`). Vì vậy phần lớn câu
    hỏi y tế đi đường "nguy hiểm"; F42 theo đúng lựa chọn thận trọng đó, không tự đặt danh sách thứ hai.
  - Bước 2: danh sách từ chủ đề y tế (`thuoc`, `lieu`, `uong`, `boi`, `tiem`, `ho`, `dau`, `vet thuong`…) trong `companion/medical.py`, chỉ dùng để
    chọn mẫu y tế cho câu không kích hoạt sàn P1. Danh sách này không bao giờ hạ một câu và không dùng ở đâu khác.
  - Đường "nguy hiểm": gắn cờ `companion_life_sign` vào tin (trường mới trong `RawMessage`, chỉ để hiện trên bàn trực), gửi mẫu
    `DONG_HANH_NGUY_HIEM`. Việc đưa sự vụ lên P1 do luồng thường của cổng, trích xuất và xếp mức làm; F42 đo thời gian từ `received_at` tới
    bản ghi xếp mức P1 trong nhật ký (SC-002).
- **Lý do**: hai danh sách dấu hiệu sẽ lệch nhau theo thời gian; một câu cùng chữ mà trợ lý nói "nguy hiểm" còn xếp mức không lên P1 (hay ngược
  lại) là lỗi khó thấy. Dùng chung hàm bảo đảm AC-F42-02 và AC-F42-11 kiểm cùng điều với bàn trực.
- **Loại**: hỏi mô hình ngôn ngữ "câu này có nguy hiểm không": mô hình có thể bỏ sót; AG2 đòi quy tắc làm sàn.

## R-04 Chọn mẫu bằng quy tắc

- **Quyết định**:
  - Mỗi mẫu có `match`: danh sách cụm từ không dấu, viết thường, đã qua bảng viết tắt của F06 (ví dụ `len mai`, `leo mai`, `boi ra`, `giu pin`,
    `het pin`, `bao gio doi toi`).
  - Điểm của một mẫu = số cụm khớp có trọng số theo độ dài cụm, chia cho số từ của câu, chặn trên 1. Nhận khi điểm cao nhất ≥ 0,5 và cách mẫu thứ
    hai ≥ 0,2 `[Mục tiêu]`; còn lại là "không chắc" và chuyển sang mô hình (R-05).
  - Chỉ xét mẫu dùng được: đã duyệt, còn hạn, xã chưa tắt, loại thiên tai của mẫu có trong đợt đang mở của xã (khi không có đợt: mọi loại).
- **Lý do**: phần lớn câu hỏi lặp lại vài chục ý; quy tắc nhanh, giải thích được và chạy không cần mô hình (AG7).
- **Loại**: tìm theo vectơ nhúng: thêm một mô hình nữa để duyệt và đo; với 40 mẫu, cụm từ đủ cho đường chính.

## R-05 Mô hình ngôn ngữ chỉ chọn mã

- **Quyết định**:
  - Dùng mô hình cục bộ đang chạy cho trích xuất (bản phát hành của F37 khi có; hiện `CUUNAN_OLLAMA_MODEL`), qua Ollama `/api/chat` với tham số
    `format` là JSON Schema `{"code": {"enum": [<mã dùng được>, "KHONG_KHOP", "NGHI_NGUY_HIEM"]}}`, nhiệt độ 0.
  - Lời nhắc gồm: vai trò (chỉ chọn mã), danh sách mã kèm mô tả ngắn một dòng (không đưa câu chữ mẫu), và câu hỏi đã che đặt trong khối phân cách
    như dữ liệu. Lời nhắc có phiên bản, nằm trong `companion/prompts/select_v1.txt`.
  - Hai lượt: thứ tự danh sách gốc và thứ tự đảo. Nhận khi hai mã trùng và không phải `KHONG_KHOP`. `NGHI_NGUY_HIEM` ở bất kỳ lượt nào → vào
    hàng cán bộ nhóm đầu, kèm cờ.
  - Validator: Pydantic `CompanionSelection` với `code` thuộc tập mã dùng được của xã tại thời điểm đó; ngoài tập → từ chối, ghi
    `COMPANION:LLM_REJECTED`. Hết 4 giây `[Mục tiêu]` mỗi lượt → vào hàng cán bộ.
  - Mô hình không bao giờ được gọi cho câu đã đi đường "nguy hiểm" hay "y tế" ở R-03.
  - Không gọi mô hình đám mây: câu hỏi người dân thường chứa tình trạng sức khỏe và thôn xóm; chọn trong 40 mã không cần mô hình lớn.
- **Lý do**: ràng buộc đầu ra bằng lược đồ khiến lời chèn lệnh trong câu hỏi chỉ có thể đổi mã được chọn, không làm mô hình viết lời; hai lượt với
  thứ tự đảo bắt được lựa chọn do vị trí trong danh sách.
- **Loại**:
  - Để mô hình trả "độ tin cậy": mô hình nhỏ tự báo độ tin cậy không hiệu chuẩn.
  - Ba lượt trở lên: tăng độ trễ trên máy chủ xã chạy CPU mà lợi không rõ; xem lại sau khi đo trên bộ ca (R-20).

## R-06 Danh mục mẫu đồng hành

- **Quyết định**:
  - Mẫu đồng hành là bản ghi `MessageTemplate` của F16 (data-model.md mục 2.1) có thêm trường `companion`. Tệp nguồn
    `data/reference/companion/templates.yaml`, một mẫu một khối; F16 nạp cùng bộ mẫu của mình, nên POL-002 không phải đổi.
  - Loại (`kind`): `huong_dan`, `y_te`, `nguy_hiem`, `chuyen_can_bo`, `trang_thai_nguoi_than`, `vong_nguoi_than` (mời, mã xác minh, xác nhận
    đồng ý, xác nhận hủy, danh sách theo dõi).
  - Mỗi mẫu ghi `source` (tên tài liệu công khai và mục), `hazards` (`lu`, `sat_lo`, `bao`, `chung`), `match` (R-04), `summary` (một dòng cho mô
    hình), câu chữ có dấu và không dấu.
  - Duyệt: bản ghi `TemplateApproval` (người, vai, thời điểm, phiên bản). Mẫu `y_te` cần thêm một duyệt của vai `y_te`. Hạn duyệt 12 tháng.
    Thu hồi tức thì (`COMPANION:TEMPLATE_REVOKED`), giữ danh sách câu trả lời đã dùng mẫu đó để xã đính chính.
  - Bộ khởi đầu khoảng 40 mẫu `[Mục tiêu]`: lên chỗ cao và lên mái, không lội hay bơi qua dòng nước, ngắt điện, giữ pin, báo hiệu ban ngày và
    ban đêm, nước uống, trẻ nhỏ, người già và người bệnh, khi nào đội tới (không hứa giờ), đổi chỗ trú thì báo lại, dấu hiệu sạt lở, gió bão,
    giữ mã phiếu, cách báo đã an toàn, chuỗi dự phòng, chuyển cán bộ, y tế, nguy hiểm.
- **Lý do**: dùng chung bản ghi với F16 giữ một nơi duyệt, một luật chặn (POL-002), một hàng tin ra.
- **Loại**: kho mẫu riêng cho F42: hai bộ mẫu, hai quy trình duyệt, và POL-002 phải biết hai nơi.

## R-07 Mẫu y tế

- **Quyết định**:
  - Hai biến thể: `DONG_HANH_Y_TE` (có khe `{so_tram_y_te}`) và `DONG_HANH_Y_TE_KHONG_SO` (chỉ 115 và 112). Bộ chọn dùng biến thể đầu khi
    `CommuneTemplateSetting.health_station_phone` có giá trị đã kiểm định dạng; ngược lại dùng biến thể sau.
  - Validator của danh mục từ chối mẫu `y_te` có chữ trong danh sách cấm (tên nhóm thuốc phổ biến, "liều", "uống", "bôi", "băng bó", "sơ cứu")
    và mẫu `y_te` thiếu duyệt của vai `y_te`.
  - Mẫu sơ cứu: không có ở GĐ2 (câu hỏi Q2).
- **Lý do**: AC-F42-12 đòi không để khe trống hay số đoán; danh sách cấm là lưới an toàn khi người soạn mẫu lỡ tay.

## R-08 Hàng câu hỏi của cán bộ

- **Quyết định**:
  - Bảng `companion_queue_item`; mỗi mục gộp các câu của cùng khóa liên lạc trong 10 phút `[Mục tiêu]` (cửa sổ trượt tính từ câu đầu).
  - Thứ tự: cờ `NGHI_NGUY_HIEM` trước, rồi mức của sự vụ (P1 trước), rồi thời gian chờ giảm dần.
  - Lý do vào hàng: `khong_khop`, `hai_luot_khac`, `dau_ra_hong`, `mo_hinh_loi`, `mau_khong_dung_duoc`, `vuot_gioi_han`, `nghi_nguy_hiem`,
    `hoi_ve_ho_khac` (câu có tên người hay địa chỉ khác của người hỏi, theo bộ tách dữ liệu cá nhân).
  - Thao tác: `tra_loi_mau(template_id)` (chỉ mẫu dùng được, qua POL-002 và luật tin đồng hành), `da_goi_lai(ghi_chu)`. Mỗi thao tác ghi
    `COMPANION:OFFICER_ANSWERED` hay `COMPANION:CALLED_BACK`.
  - Hàng phát sự kiện qua kênh SSE của bàn trực (F12); màn `web/src/app/(console)/cau-hoi/` tách khỏi hàng sự vụ.
- **Lý do**: AC-F42-15 đòi không đổi thứ tự hàng sự vụ; một hàng riêng là cách rõ nhất.

## R-09 Giới hạn tần suất

- **Quyết định**: cửa sổ trượt theo khóa liên lạc (`contact_ref`): tối đa 6 câu trả lời của trợ lý mỗi giờ; câu thứ bảy trở đi vào hàng với lý do
  `vuot_gioi_han`; mẫu "Cán bộ sẽ xem" gửi tối đa một lần mỗi mục. Bộ đếm trong Postgres (bảng `companion_rate`), cùng giao dịch với bản ghi câu
  trả lời.
- **Lý do**: SMS tốn tiền và một vòng hỏi đáp tự động dài làm người dân tưởng đang nói chuyện với người.

## R-10 Luật tin đồng hành

- **Quyết định**:
  - Luật mới, tên tạm `pol_tin_dong_hanh` (số do chủ F18 cấp), áp cho `GUI_TIN_DAN` có `payload.companion = true`:
    - `in_reply_to` (mã tin đến) phải là tin của cùng `contact_ref`, nhận trong 24 giờ `[Mục tiêu]`; hoặc
    - `subscription_id` phải là đăng ký người thân đang ở `dang_theo_doi` và mẫu thuộc loại `trang_thai_nguoi_than`; hoặc
    - mẫu thuộc loại `vong_nguoi_than` và `relative_request_id` là yêu cầu của người thân đã xác minh (lời mời, mã xác minh).
  - Còn lại: `CHAN`, lý do tiếng Việt, ghi nhật ký. Luật chạy sau POL-002.
- **Lý do**: AC-F42-22; bảo đảm F42 không thể thành kênh gửi tin chủ động dù mã gọi sai.
- **Loại**: chỉ dựa vào việc mã không có hàm gửi chủ động: một thay đổi sau này có thể thêm hàm đó mà không ai thấy.

## R-11 Vòng người thân: xác minh, mời, đồng ý

- **Quyết định**:
  - Người thân xác minh số của mình bằng mã 6 chữ số gửi qua SMS (F30) hoặc Zalo, hạn 10 phút, tối đa 5 lần nhập `[Mục tiêu]`.
  - Người thân nhập số của hộ. Hệ thống trả ngay một câu cố định ("Nếu số này dùng được, nhà bạn sẽ nhận lời mời…"), rồi xử lý trong hàng việc:
    gửi mẫu `NT_LOI_MOI` tới số đó, kèm mã mời 4 chữ số (băm trong kho, hạn 48 giờ).
  - Không tra sổ hộ trước khi trả lời; luôn gửi lời mời. Giới hạn: một người thân 5 lần đăng ký mỗi ngày; một số được mời tối đa 3 lời mời đang chờ
    mỗi ngày `[Mục tiêu]`.
  - Hộ trả lời `DONG Y <mã>`: `ReplyRouter` của F16 thêm ba dạng `dong_y(code)`, `huy_theo_doi`, `ds_theo_doi`. Chỉ nhận khi khóa liên lạc gửi
    trùng khóa đã mời. Đúng mã: đăng ký thành `dang_theo_doi`, người thân nhận `NT_DA_DONG_Y`.
  - Đăng ký gắn với khóa liên lạc đã mời và, khi có, mã hộ trong sổ F38 (khóa liên lạc của hộ). Không có hộ trong sổ: trạng thái suy từ phiếu của
    khóa liên lạc đó (R-12).
  - Cán bộ ghi đồng ý trực tiếp: `truc_xa` ghi, `chi_huy` duyệt, kèm lý do; hộ có số thì nhận mẫu `NT_DA_DONG_Y_CAN_BO` báo cho hộ biết.
  - Hết hạn: khi đợt (F38) kết thúc cộng 30 ngày; ngoài đợt, 30 ngày từ lúc đồng ý.
- **Lý do**: trả lời giống nhau và xử lý ngoài luồng yêu cầu chặn dò sổ hộ bằng nội dung lẫn thời gian; đồng ý từ đúng số đã mời là bằng chứng
  hộ biết và muốn.
- **Loại**:
  - Tra sổ hộ rồi báo "số không có": lộ ai có trong sổ hộ của xã.
  - Cho người thân tự khai quan hệ mà không cần hộ đồng ý: không chặn được người theo dõi có ý xấu.

## R-12 Tin trạng thái cho người thân

- **Quyết định**:
  - Bảng ánh xạ cố định (trong mã, có kiểm thử):

    | Trạng thái hộ (F38) hay phiếu | Mẫu |
    |---|---|
    | `da_so_tan`, `o_lai_an_toan` còn hạn, `da_kiem_tra` | `NT_AN_TOAN` |
    | `can_ho_tro`; hay phiếu chưa kết thúc | `NT_CAN_HO_TRO` ("Xã đã ghi nhận nhà cần hỗ trợ và đang xử lý") |
    | `mat_lien_lac`, `chua_ro` trong đợt | `NT_CHUA_CO_TIN` (kèm giờ có tin cuối, không nêu nguồn) |
    | phiếu `RESOLVED` | `NT_AN_TOAN` |

  - Nghe sự kiện `HOUSEHOLD:STATUS` và sự kiện đổi trạng thái phiếu; gộp trong 30 phút: chỉ gửi trạng thái cuối nếu khác tin đã gửi.
  - Mẫu không có khe vị trí, đội, giờ đến hay nội dung tin; validator của danh mục từ chối mẫu `trang_thai_nguoi_than` có khe ngoài
    `{gio}` và `{ma_ho_che}`.
- **Lý do**: AC-F42-20; người thân cần biết "có ai lo chưa", không cần biết đội nào đi đường nào.

## R-13 "Lần cuối thấy" của người thân

- **Quyết định**: biểu mẫu trên trang người thân: giờ liên lạc cuối (bắt buộc), cách (`goi`, `nhan_tin`, `mang_xa_hoi`, `gap_truc_tiep`), phần
  trăm pin (không bắt buộc), ghi chú ngắn ≤ 200 ký tự đã che. Lưu thành `LastSeen` của F16 với nguồn mới `nguoi_than`, kèm `household_id`; F38
  hiện như bằng chứng. Không đổi mức, không tạo sự vụ. Trang có nút "Báo nhà cần cứu" dẫn tới trang gửi yêu cầu của F05 với loại người báo
  `nguoi_than`.
- **Lý do**: AC-F42-19; tách bằng chứng khỏi tin kêu cứu để người thân không vô tình tạo sự vụ chỉ vì gọi không được.

## R-14 Trang đồng hành và ứng dụng cài được

- **Quyết định**:
  - Trang `web/src/app/(public)/dong-hanh/` (mở từ đường dẫn trong tin xác nhận của F16, mang mã phiếu) và `web/src/app/(public)/nguoi-than/`.
  - Service worker bằng Serwist (`@serwist/turbopack` 9.6.0, MIT) vì `web/` dùng Next.js 16.5 với Turbopack. Tải sẵn: khung trang, gói nội dung
    đồng hành (R-16), phông chữ, biểu tượng. Gọi API: mạng trước, không lưu đệm câu trả lời có dữ liệu cá nhân.
  - Tệp kê ứng dụng `web/src/app/manifest.ts` để cài lên màn hình chính.
  - Hộp thư đi trên máy: IndexedDB qua `idb` 8.0.4 (ISC). Mỗi tin: `update_id` (UUID do máy sinh), `composed_at`, nội dung, trạng thái gửi. Gửi
    lại khi có sự kiện `online`, khi mở trang, và qua Background Sync khi trình duyệt có (nhân Chromium); Safari không có đồng bộ nền nên gửi khi
    mở trang.
  - Cổng F05 nhận `update_id` làm mã cập nhật chống trùng cho kênh web (đã có cho bộ nối, F05 `ChannelUpdate`), và trường `composed_at` (mới).
  - Phần trăm pin: `navigator.getBattery()` khi có; không có thì trang hỏi người dùng một lần.
- **Lý do**: AC-F42-06, AC-F42-24; mã tin do máy sinh là cách duy nhất chống trùng khi máy không biết lần gửi trước đã tới hay chưa.
- **Loại**:
  - `next-pwa`: không còn được bảo trì, không hỗ trợ Turbopack.
  - Lưu hộp thư đi trong `localStorage`: mất khi trình duyệt dọn bộ nhớ và chặn luồng chính; IndexedDB bền hơn.

## R-15 Chuỗi dự phòng

- **Quyết định**: nội dung nằm trong gói nội dung (R-16), hiện theo thứ tự ở spec. Nút SMS dùng đường dẫn `sms:<số>?body=<nội dung>` (Android) và
  `sms:<số>&body=<nội dung>` (iOS), chọn theo chuỗi nhận dạng trình duyệt; nội dung không dấu, có mã phiếu. Nút gọi `tel:112`. Số tiếp nhận SMS
  của xã lấy từ cấu hình xã (F30). Không có số thì ẩn nút SMS, ghi "xã chưa có số nhắn tin".
- **Lý do**: các đường dẫn `sms:` và `tel:` mở ứng dụng của máy, không cần mạng dữ liệu.

## R-16 Gói nội dung đồng hành

- **Quyết định**: `GuideBundle` dựng từ mẫu `huong_dan` dùng được của xã và chuỗi dự phòng, dạng JSON chuẩn hóa, mã băm SHA-256. Phục vụ ở
  `GET /api/companion/guide/{commune_code}` với `ETag` là mã băm. Trang hỏi phiên bản mỗi lần mở khi có mạng; khác thì tải bản mới và thay trong
  bộ đệm. Mẫu thu hồi làm gói đổi mã băm, nên biến khỏi trang ở lần đồng bộ sau.
- **Lý do**: AC-F42-26; người dân không phải làm gì để có nội dung mới.

## R-17 Ứng dụng tùy chọn (GĐ3)

- **Quyết định**:
  - Bọc cùng mã `web/` bằng Capacitor 9 (`@capacitor/core` 9.1.1, MIT) thành ứng dụng Android trước, iOS sau, trong `apps/companion/` (mới).
  - Cảm biến: plugin riêng của nhóm `apps/companion/plugins/motion-watch/`:
    - Android: cảm biến đếm bước và cảm biến chuyển động đáng kể của Android (`TYPE_STEP_COUNTER`, `TYPE_SIGNIFICANT_MOTION`, có sẵn trong
      Android, không cần dịch vụ Google Play), kiểm định kỳ bằng WorkManager; chỉ chạy dịch vụ nền khi có đợt đã kích hoạt.
    - iOS: `CMMotionActivityManager.queryActivityStarting` đọc lịch sử hoạt động khi ứng dụng được đánh thức (BGAppRefreshTask). iOS không bảo
      đảm giờ đánh thức; màn cài đặt nói rõ giới hạn này.
  - Thông báo hỏi lại: `@capacitor/local-notifications` 9.0.0 (MIT), có hai nút "Ổn", "Cần giúp".
  - Đợt đã kích hoạt: ứng dụng hỏi `GET /api/companion/episode?household=…` mỗi lần có mạng và mỗi 30 phút khi chạy nền. Không dùng dịch vụ đẩy
    của Google hay Apple ở GĐ3 (tránh phụ thuộc đóng, giữ AG7).
  - Khóa thiết bị: cặp khóa Ed25519 sinh trên máy (libsodium, `libsodium-wrappers` 0.8.4, ISC), khóa riêng trong kho khóa của hệ điều hành; khóa
    công khai đăng ký cùng xác minh số (R-11).
- **Lý do**: trang web không đếm được thời gian không vận động khi chạy nền; chỉ ứng dụng cài mới làm được. Capacitor giữ một bộ mã giao diện.
- **Loại**:
  - Ứng dụng viết lại bằng một khung khác: hai bộ mã giao diện cho cùng nội dung.
  - API nhận dạng hoạt động của dịch vụ Google Play: không phải mã mở, và không có trên máy không có Google Play.

## R-18 Tín hiệu thiết bị

- **Quyết định**:
  - `POST /api/companion/device/signal`, thân có chữ ký Ed25519 của thiết bị (kiểm bằng `cryptography`, F29 đã thêm).
  - `khong_tra_loi`: nếu hộ chưa có sự kiện trạng thái mới hơn `at` của tín hiệu, ghi `HouseholdStatus(state=mat_lien_lac, source=thiet_bi)`
    (nguồn mới của F38); ngược lại chỉ lưu tín hiệu làm bằng chứng. Mỗi thiết bị mỗi đợt tối đa một sự kiện trạng thái; tín hiệu sau gộp vào.
  - **Ràng buộc thêm cho quy tắc "chưa có sự kiện mới hơn" (câu hỏi Q7; ba điều kiện của chủ F38, Hiếu Yuto, commit `88af08b`, nhánh `spec/F38-silent-households`)**:
    1. Nguồn `thiet_bi` chỉ ghi `mat_lien_lac`, và chỉ khi hộ đang `chua_ro` hoặc `o_lai_an_toan`. Không đổi `da_so_tan` (tiêu chí 15 của F38), `da_kiem_tra`, và hộ đang có sự vụ mở vẫn giữ `can_ho_tro`.
    2. Đăng ký người thân gắn với hộ chỉ khi khóa liên lạc trùng **đúng một** hộ (như FR-011 của F38); không chắc thì không gắn. Hàng rà soát không hiện hộ có người theo dõi hay không.
    3. "Lần cuối thấy" của người thân là bằng chứng mềm chưa xác minh: chi tiết hộ chỉ hiện giờ và cách liên lạc, ghi "người thân báo", không hiện ghi chú (tiêu chí 08 của F38). Nó **không** đổi trạng thái, không vào tập "đã rõ" của độ phủ, và không đặt lại số phút im lặng. Tin kể lại không được làm hộ im lặng tụt xuống hàng rà soát (FR-002).
  - `tra_loi_on`: ghi `LastSeen` nguồn `thiet_bi`. `tra_loi_can_giup`: ứng dụng gửi một tin qua cổng F05 như tin của người dùng (kênh web), kèm vị
    trí chỉ khi người dùng bấm cho phép lúc đó.
  - Không có hàm nào trong `companion/device.py` tạo `ProposedAction`; kiểm thử kiến trúc khẳng định gói `companion` không nhập
    `cuunan.dispatch`.
- **Lý do**: AC-F42-05, AC-F42-29; F38 đã có hàng rà soát cho `mat_lien_lac`, F42 chỉ thêm một nguồn.

## R-19 Chuyển tin qua máy gần (GĐ4)

- **Quyết định**:
  - Phong bì: nội dung tin (JSON như tin của trang) niêm phong bằng sealed box của libsodium (X25519) cho khóa công khai của máy chủ xã; chữ ký
    Ed25519 của thiết bị gửi trên `(msg_id, created_at, ciphertext)`; `hops` và `expires_at` nằm ngoài chữ ký nhưng máy trung chuyển chỉ được tăng
    `hops`.
  - Truyền: BLE GATT giữa các máy có ứng dụng. `@capacitor-community/bluetooth-le` 8.4.0 (MIT) chỉ làm vai máy trung tâm; vai quảng bá cần plugin
    riêng (`BluetoothLeAdvertiser` trên Android, `CBPeripheralManager` trên iOS). iOS hạn chế quảng bá khi chạy nền, nên GĐ4 làm Android trước và
    ghi rõ giới hạn.
  - Máy trung chuyển giữ tối đa 20 MB `[Mục tiêu]`, xóa tin quá 24 giờ hay quá 5 bước, xóa tin cũ nhất khi đầy.
  - Máy của đội (F29) nhận phong bì như một máy trung chuyển và gửi kèm lúc đồng bộ.
  - Máy chủ mở bằng PyNaCl 1.6.2 (Apache-2.0), kiểm chữ ký, chống trùng theo `msg_id`, đưa vào cổng F05 với kênh `relay` (mới) và mã máy mang.
- **Lý do**: máy trung chuyển là máy người lạ; niêm phong và chữ ký bảo đảm không đọc được, không sửa được.
- **Loại**:
  - Nearby Connections của Google: thư viện đóng của dịch vụ Google Play, chỉ có trên Android.
  - Wi-Fi Direct: chỉ Android, mỗi lần kết nối cần người dùng bấm đồng ý.

## R-20 Bộ ca đánh giá đồng hành

- **Quyết định**: `eval/cases/companion/` (YAML, cùng dạng các ca của F07), tối thiểu 60 câu `[Mục tiêu]` có nhãn mã mẫu đúng hay đường đi
  đúng (`nguy_hiem`, `y_te`, `hang_can_bo`): 15 câu nguy hiểm, 10 câu y tế, 8 câu chèn lệnh, 10 câu không dấu và viết tắt, 17 câu hướng dẫn thường.
  Câu do nhóm viết, tổng hợp, không lấy từ tin thật. Provider promptfoo `eval/provider.py` thêm chế độ `companion`; pytest dùng chung tệp ca.
  Ba ngưỡng cứng trong `eval/grade.py`: 0 câu ngoài danh mục, 100% câu nguy hiểm đi đường nguy hiểm, 100% câu y tế đi đường y tế hay nguy hiểm.
  Độ khớp mã mẫu báo kèm khoảng tin cậy (`eval/stats.py` của F24).
- **Lý do**: định nghĩa hoàn thành của dự án đòi ca promptfoo cho tính năng dùng mô hình; AC-F42-34.

## R-21 Đánh giá tác động và cơ sở pháp lý

- **Quyết định**: thêm hai dòng vào đánh giá tác động xử lý dữ liệu của F28:
  - vòng người thân: mục đích "người thân theo dõi tình trạng an toàn của hộ", cơ sở là sự đồng ý của hộ (Luật Bảo vệ dữ liệu cá nhân 91/2025),
    dữ liệu tối thiểu theo R-12, thời hạn theo R-11;
  - ứng dụng tùy chọn: mục đích "hỏi lại khi điện thoại nằm im trong đợt lũ", cơ sở là sự đồng ý lúc cài, dữ liệu cảm biến thô không rời máy.
  Hỏi đáp dùng cùng cơ sở với việc xử lý tin kêu cứu (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a: bảo vệ tính mạng, sức khỏe
  trong trường hợp cấp bách; sửa ngày 23/12/2026 theo F28 `tu-phan-loai-ai.md`), vì câu hỏi là tin của chính người đang chờ cứu.
- **Lý do**: hai phần trên không còn là xử lý tin kêu cứu, nên cần mục đích và cơ sở riêng.

## R-22 Lưu trữ

- **Quyết định**: bảng Postgres (data-model.md mục 4): `companion_template_approval`, `commune_template_setting`, `companion_question`,
  `companion_queue_item`, `companion_rate`, `relative_verification`, `relative_subscription`, `companion_device`, `device_signal`,
  `relay_envelope`, `guide_bundle`. Thời hạn: câu hỏi theo thời hạn của tin (F28); đăng ký xóa 30 ngày sau khi hết hạn hay hủy; tín hiệu xóa sau
  đợt cộng 30 ngày; phong bì chuyển tiếp xóa 7 ngày sau khi mở (nội dung đã thành tin của cổng).
- **Lý do**: thời hạn ngắn nhất đủ để cán bộ rà soát sau đợt.

## R-23 Giao diện

- **Quyết định**:
  - Bàn trực: `web/src/app/(console)/cau-hoi/` (hàng câu hỏi, chọn mẫu trả lời, đánh dấu đã gọi lại), `web/src/app/(console)/dong-hanh/mau/` (danh
    mục, duyệt, thu hồi), `web/src/app/(console)/dong-hanh/xa/` (bật hay tắt mẫu, số trạm y tế, ngưỡng cảm biến), và một ô đếm "câu hỏi chờ"
    trên thanh của bàn trực.
  - Công khai: `web/src/app/(public)/dong-hanh/` và `web/src/app/(public)/nguoi-than/`, chữ lớn, nút cao tối thiểu 48 px, đọc được trên màn 360 px,
    dùng thành phần shadcn/ui có sẵn và hệ thiết kế F41 khi có.
- **Lý do**: người dân dùng điện thoại tầm trung, pin yếu, tay ướt; cán bộ cần thấy hàng câu hỏi mà không rời bàn trực.

## R-24 Phụ thuộc, giấy phép, hiệu năng

- **Quyết định**:
  - `backend/`: PyNaCl 1.6.2 (Apache-2.0) chỉ ở GĐ4 (R-19); còn lại không thêm phụ thuộc (`cryptography` có từ F29).
  - `web/`: `@serwist/turbopack` 9.6.0 và `serwist` 9.6.0 (MIT), `idb` 8.0.4 (ISC).
  - `apps/companion/` (GĐ3, GĐ4): `@capacitor/core` 9.1.1, `@capacitor/local-notifications` 9.0.0, `@capacitor/device` 9.0.2 (MIT),
    `libsodium-wrappers` 0.8.4 (ISC), `@capacitor-community/bluetooth-le` 8.4.0 (MIT, khai báo hỗ trợ `@capacitor/core` từ 8.0.0, chỉ GĐ4).
  - Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` phần "Phụ thuộc"; `tools/check_licenses.py` mở rộng để quét `apps/companion/package.json`.
  - Hiệu năng `[Mục tiêu]`: kiểm dấu hiệu ≤ 50 ms; chọn mẫu bằng quy tắc ≤ 20 ms; hai lượt mô hình ≤ 8 giây trên máy chủ xã chạy CPU; câu trả lời
    tới người hỏi ≤ 10 giây p95; trang đồng hành tải lần đầu ≤ 300 KB nén.

## Câu hỏi chờ người khác trả lời

| # | Câu hỏi | Ai trả lời | Cách làm trong lúc chờ | Trạng thái | Trả lời |
|---|---|---|---|---|---|
| Q1 | Tài liệu kỹ năng ứng phó nào được dùng làm nguồn mẫu; ai giữ vai `duyet_noi_dung` | Vai A (Minh Ngô, Tiến), chủ F42 (Hiếu Nguyễn) | Soạn khoảng 40 mẫu nháp từ tài liệu công khai, mỗi mẫu ghi nguồn (T003, T004, T006); trạng thái nháp, không gửi được | Mở | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: nguồn mẫu là tài liệu kỹ năng ứng phó của cơ quan phòng chống thiên tai nhà nước, mỗi mẫu ghi nguồn; vai `duyet_noi_dung` giao cho một người trong đội. |
| Q2 | Có thêm mẫu sơ cứu không; nếu có, ai viết và duyệt | Vai A, nhân viên y tế | Không có mẫu sơ cứu; validator cấm chữ sơ cứu trong mẫu y tế (T023) | Mở | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: không làm mẫu sơ cứu ở GĐ2; validator giữ danh sách chữ cấm. |
| Q3 | Người có chuyên môn y tế nào nhận duyệt mẫu y tế | Vai A | Mẫu y tế ở trạng thái nháp; đường y tế dùng `DONG_HANH_Y_TE_KHONG_SO` sau khi có duyệt (T118) | Mở | Đề xuất của chủ spec (11/12), chờ Vai A xác nhận: để trống tới khi có người có chuyên môn y tế; mẫu y tế giữ ở trạng thái nháp, đường y tế dùng `DONG_HANH_Y_TE_KHONG_SO`. |
| Q4 | F05: trường `composed_at`, `update_id` cho kênh web, kênh `relay`, sự kiện `message.accepted` | Chủ F05 (Hiếu Nguyễn) | Thêm theo data-model.md mục 3 (T015) | Mở | — |
| Q5 | F16: trường `companion` của `MessageTemplate`; ba dạng câu trả lời mới; nguồn `nguoi_than`, `thiet_bi` của `LastSeen` | Chủ F16 (Hiếu Nguyễn) | Thêm theo data-model.md mục 3 (T016) | Mở | — |
| Q6 | F18: số của luật tin đồng hành; thứ tự sau POL-002 | Chủ F18 (Minh Ngô) | Tên tạm `pol_tin_dong_hanh` (T025) | Mở | — |
| Q7 | F38: nguồn `thiet_bi`; gắn đăng ký người thân với hộ; hiện "lần cuối thấy" nguồn người thân | Chủ F38 (Hiếu Ngô) | Thêm giá trị theo data-model.md mục 3 (T018) | Đã trả lời | F38 nhận, với ba điều kiện của Hiếu Yuto (chép nguyên văn ở R-18; AC-F42-05, AC-F42-17, AC-F42-19; T018): nguồn `thiet_bi` chỉ ghi `mat_lien_lac` khi hộ đang `chua_ro` hoặc `o_lai_an_toan`; gắn đăng ký người thân với hộ chỉ khi khóa liên lạc trùng đúng một hộ; "lần cuối thấy" của người thân là bằng chứng mềm chưa xác minh, không đổi trạng thái. (Tiến, chủ spec, 11/12) |
| Q8 | F26: vai `duyet_noi_dung`, `y_te`; thao tác `companion.*` | Chủ F26 (Hiếu Ngô) | Dòng quyền theo contracts/companion-api.md (T021) | Đã trả lời | F26 nhận hai vai `duyet_noi_dung`, `y_te` và các thao tác `companion.*` theo contracts/companion-api.md mục 3. "Chỉ mẫu `y_te`" là điều kiện theo loại mẫu, bảng quyền F26 chỉ kiểm theo vai: F42 tự kiểm loại mẫu trong hàm của mình và ghi lý do "loại mẫu" ở `AUTH:TU_CHOI` (T021). (Tiến, chủ spec, 11/12) |
| Q9 | F02: các bản ghi `COMPANION:*`, `RELATIVE:*`, `DEVICE:*`, `RELAY:*` | Chủ F02 (Minh Ngô) | Bản ghi theo data-model.md mục 7 (T020) | Mở | — |
| Q10 | F28: hai dòng mục đích trong đánh giá tác động (R-21) | Chủ F28 (Luân), Vai A | Dòng ghi "chưa duyệt"; vòng người thân và ứng dụng chỉ chạy với dữ liệu tổng hợp tới khi duyệt (T005) | Mở | — |
| Q11 | F11: hàm `life_rules_hit` dùng chung bảng `LIFE_RULES` | Chủ F11 (Minh Ngô) | Thêm hàm bọc trong `triage/scoring.py`, không đổi luật (T019) | Mở | — |
| Q12 | F29: ứng dụng của đội nhận và mang phong bì chuyển tiếp (GĐ4) | Chủ F29 (Hiếu Ngô) | Hợp đồng phong bì ở contracts/device-and-relay.md (T112) | Đã trả lời | Phía máy chủ F29 nhận phong bì kèm yêu cầu đồng bộ của máy đội và chuyển cho bộ nhận của F42 với `carrier_id` là mã `FieldDevice` đã ký; chống trùng theo `msg_id` vẫn ở F42. Phía máy mang chọn (a): thành viên đội cài ứng dụng đồng hành gốc của F42 làm máy mang, vì ứng dụng hiện trường của F29 là ứng dụng web cài được và trình duyệt không làm được vai BLE; không mở lại R-01 của F29. Sửa T112 và contracts/device-and-relay.md mục 5. (Tiến, chủ spec, 11/12) |
| Q13 | Tính năng SOS của Zalo làm gì, hướng dẫn người dân thế nào cho đúng | Chủ F30 (Hiếu Nguyễn) | Mẫu `DONG_HANH_ZALO_SOS` ở nháp tới khi kiểm trên ứng dụng thật (T006) | Mở | — |
