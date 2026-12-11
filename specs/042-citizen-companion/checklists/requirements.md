# Danh sách kiểm chất lượng đặc tả (Checklist): F42 — Trợ lý đồng hành phía người dân

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F42 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Thư viện cho trang chạy ngoại tuyến, khung ứng dụng di động, định dạng đầu ra của mô hình,
    thuật toán niêm phong và chữ ký, tên bảng, biến cấu hình, lệnh `cuunan-companion` và đường dẫn màn hình chỉ nằm ở plan.md, research.md,
    data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho người dân đang chờ cứu, người thân ở xa, cán bộ trực, chỉ huy xã, người duyệt nội dung và người
  duyệt y tế, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (01:40 cháu bà Sáu hỏi có nên leo lên mái và mười giây sau nhận mẫu đã duyệt; cháu hỏi "ba toi kho
    tho, uong thuoc gi" và không nhận tên thuốc nào mà sự vụ lên P1; 02:15 chị Hạnh trả lời hàng câu hỏi bằng mẫu; anh Tùng ở Bình Dương theo
    dõi mẹ ở thôn 5 sau khi mẹ đồng ý; chỉ huy kích hoạt đợt điểm danh và trang chỉ có một nút an toàn; 03:05 trạm phát sóng mất điện mà trang
    vẫn mở, tin soạn tới đúng một lần; ông Bảy 78 tuổi nằm im ba giờ thì được hỏi lại; xóm Bãi mất sóng hai ngày, tin đi qua máy hàng xóm tới
    ca nô; chị Mai duyệt 36 mẫu, bốn mẫu y tế chờ bác sĩ) và "Vì sao ưu tiên này" nói bằng hậu quả (câu trả lời tự viết khuyên bơi ra có thể
    giết người; dấu hiệu nguy hiểm lọt vào hàng câu hỏi là bỏ sót người; tin trạng thái lọt tới người hộ không cho phép là rủi ro theo dõi,
    quấy rối; cảm biến sai rất thường nên không bao giờ điều đội).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; mười bốn câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; câu hỏi đi đường nào và trợ lý có giữ lại tin kêu cứu không; mô hình làm gì; thế nào là dấu hiệu nguy hiểm tính mạng; "không
    tư vấn y tế" chặt tới đâu; ai viết và duyệt danh mục; câu không khớp đi đâu; hộ đồng ý thế nào; người thân nhận gì; hỏi han chủ động; giữ
    tin khi mất sóng; chuỗi dự phòng; cảm biến; chuyển tin qua máy gần; quan hệ với SOS của Zalo và mạng xã hội.
- [ ] CHK005 Sáu tiêu chí của F42 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F42-01…06?
  - Tự rà: đạt; chép nguyên văn (bộ kiểm so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…029 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 35 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 gắn `[Mục tiêu]`; SC-004 đo tay trên laptop demo với mô hình cục bộ (T129), SC-008 đo sau bốn tuần thí điểm kèm cỡ
    mẫu (T132), các số khác có kiểm thử ứng với từng chỉ số (quickstart.md mục 11).
- [ ] CHK008 Trường hợp biên có tin vừa là câu trả lời ngắn vừa là câu hỏi, hai phiếu đang mở, phiếu đóng giữa lúc chọn mẫu, câu hỏi bằng
  giọng nói, câu hỏi về người khác, câu hỏi về giờ đội tới, người thân là người hộ không muốn cho theo dõi, số của hộ đổi chủ, mẫu bị thu hồi
  giữa mùa lũ, tiết kiệm pin chặn chạy nền, đợt kết thúc khi ứng dụng đang đếm, phòng diễn tập, mất mạng ở máy chủ xã?
  - Tự rà: đạt; 13 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: mô hình tự viết lời, câu hỏi bị trợ lý giữ lại không vào sự vụ, trả lời người không có phiếu,
  bị dội câu hỏi, dấu hiệu nguy hiểm bị mô hình bỏ qua, chỉ thuốc hay chẩn đoán, chèn lệnh, câu không khớp không ai xem, hàng câu hỏi trộn với
  hàng sự vụ, cờ của mô hình làm đổi mức, lộ thông tin hộ trước khi đồng ý, dò sổ hộ qua câu trả lời, hộ không hủy được, lời người thân làm
  đổi mức, tin trạng thái lộ vị trí hay đội, đồng ý không hết hạn, gửi chủ động, nút an toàn thứ hai, trang không mở được khi mất sóng, tin
  soạn khi mất sóng bị mất hay trùng, nội dung cũ trên máy sau khi thu hồi, cảm biến chạy ngoài đợt hay không đồng ý, tín hiệu thiết bị sinh
  điều động, tin chuyển tiếp bị đọc hay sửa, mẫu chưa duyệt được gửi, nhật ký mang văn bản câu hỏi?
  - Tự rà: đạt; AC-F42-01, AC-F42-08, AC-F42-09, AC-F42-10, AC-F42-02 với AC-F42-11, AC-F42-12, AC-F42-13, AC-F42-03 với AC-F42-14,
    AC-F42-15, AC-F42-16, AC-F42-04, AC-F42-17, AC-F42-18, AC-F42-19, AC-F42-20, AC-F42-21, AC-F42-22, AC-F42-23, AC-F42-06, AC-F42-24,
    AC-F42-26, AC-F42-27, AC-F42-05 với AC-F42-29, AC-F42-30 với AC-F42-31, AC-F42-33, AC-F42-35.
- [ ] CHK010 Phạm vi có ranh giới rõ với F16 (mẫu tin, nút "Tôi đã an toàn", "lần cuối thấy"), F32 (đợt điểm danh), F38 (sổ hộ, hàng rà soát),
  F05 (cổng tiếp nhận), F30 và F31 (kênh dự phòng, giọng nói), F29 (máy của đội), F37 (bản phát hành mô hình), F43 (ngôn ngữ khác)?
  - Tự rà: đạt; Tóm tắt ghi trợ lý không thay cổng, không có nút an toàn riêng, không quyết mức; mục "Ngoài phạm vi" liệt kê trò chuyện tự do,
    tư vấn y tế và sơ cứu (câu hỏi Q2), tin chủ động ngoài đợt của F32, mạng xã hội và danh bạ, trả lời bằng giọng nói (F31), theo dõi vị trí
    liên tục, bản địa hóa ngôn ngữ khác (F43).

## Nhất quán với tính năng khác

- [ ] CHK011 Không có đường thứ hai vào sự vụ hay ra người dân: câu hỏi vẫn đi qua cổng của F05 và máy trạng thái; mọi tin ra là `ProposedAction`
  qua POL-002 và luật tin đồng hành của F18; tín hiệu thiết bị và lời người thân chỉ ghi bằng chứng qua giao diện của F38?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-02, R-10, R-13, R-18; contracts/companion-router.md mục 2 và mục 6;
    contracts/device-and-relay.md mục 4; T011 (gói không nhập `dispatch`), T025, T027, T076, T089.
- [ ] CHK012 Các điểm chạm chờ chủ tính năng khác có câu hỏi và giả định mặc định: trường mới của tin và sự kiện chờ chủ F05; khối `companion`,
  ba dạng trả lời, nguồn mới của `LastSeen` chờ chủ F16; số luật tin đồng hành chờ chủ F18; nguồn `thiet_bi` chờ chủ F38; hai vai mới và thao
  tác `companion.*` chờ chủ F26; bản ghi `COMPANION:*`, `RELATIVE:*`, `DEVICE:*`, `RELAY:*` chờ chủ F02; hai dòng DPIA chờ chủ F28 và Vai A;
  hàm `life_rules_hit` chờ chủ F11; máy của đội mang phong bì chờ chủ F29; SOS của Zalo chờ chủ F30?
  - Tự rà: đạt; data-model.md mục 3 (17 dòng) và mục 7; research.md Q4 (T015), Q5 (T016), Q6 (T025), Q7 (T018), Q8 (T021), Q9 (T020), Q10
    (T005), Q11 (T019), Q12 (T112), Q13 (T006); mỗi câu ghi cách làm trong lúc chờ: tên luật tạm `pol_tin_dong_hanh`, kiểm thử quyền giữ đỏ tới
    khi chủ F26 đồng ý, dòng DPIA "chưa duyệt" nên vòng người thân và ứng dụng chỉ chạy với dữ liệu tổng hợp, mẫu SOS Zalo ở nháp tới khi kiểm
    trên ứng dụng thật.
- [ ] CHK013 F42 dùng lại, không viết lại: bộ mẫu dữ liệu, `ReplyRouter`, hàng tin ra và `LastSeen` của F16; mã cập nhật chống trùng của F05; sổ
  hộ và hàng rà soát của F38; đợt điểm danh của F32; bộ quy tắc `analyse` của F07 và bảng `LIFE_RULES` của F11; chuẩn hóa và che số của F06;
  bảng quyền của F26; bộ chạy đánh giá của F24; bản giả lập kênh của F35?
  - Tự rà: đạt; plan.md "Phụ thuộc chính" và bảng "Mã hiện có liên quan"; mỗi chỗ sửa vào mã của tính năng khác là một việc riêng ghi "thay
    đổi ở Fxx" (T015–T021, T103, T112, T123, T128). Bước kiểm dấu hiệu dùng đúng bảng luật của xếp mức, không có định nghĩa thứ hai
    (`test_life_rules_hit_matches_triage`, T038).
- [ ] CHK014 Gộp mã F42 không đổi hành vi của tính năng đã có: mọi khóa bật mặc định tắt; khi tắt, tin vẫn vào sự vụ như cũ và phát lại S1 cho
  cùng chỉ số; hàm bọc luật tính mạng không đổi luật?
  - Tự rà: đạt; data-model.md mục 8 (mọi khóa `*_ENABLED` mặc định `false`); research.md R-02; quickstart.md mục 1; T019, T038.
- [ ] CHK015 Phòng diễn tập (F35) chỉ dùng bản giả lập kênh; vòng người thân, tín hiệu thiết bị và chuyển tiếp tắt?
  - Tự rà: đạt; trường hợp biên "phòng diễn tập"; data-model.md mục 3 dòng "Diễn tập" và mục 8; T128.

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Câu hỏi không ra mô hình đám mây; văn bản câu hỏi được che trước khi lưu; nhật ký chỉ có mã câu hỏi, mã mẫu, phiên bản, không có văn
  bản câu hỏi hay số liên lạc?
  - Tự rà: đạt; Clarifications (câu thứ hai); bảng "Dữ liệu cá nhân" (6 dòng); AC-F42-35; research.md R-05, R-22; T008, T011, T116.
- [ ] CHK017 Vòng người thân không lộ hộ: câu trả lời cố định khi số có hay không có trong sổ; không thông tin nào trước khi hộ đồng ý; đồng ý chỉ
  từ đúng số được mời; hộ hủy được bằng một tin; đồng ý hết hạn; tin trạng thái không có vị trí, đội, giờ đến; chỉ bật ở xã thí điểm khi dòng
  DPIA đã duyệt?
  - Tự rà: đạt; Clarifications (câu thứ bảy, thứ tám); AC-F42-04, AC-F42-17, AC-F42-18, AC-F42-20, AC-F42-21; SC-005; research.md R-11, R-12,
    R-21; T005 ghi dòng "chưa duyệt".
- [ ] CHK018 Ứng dụng tùy chọn chỉ dùng cảm biến khi người dùng bật và trong đợt xã kích hoạt, không gửi dữ liệu cảm biến thô hay vị trí liên tục;
  tin chuyển tiếp không đọc được và không sửa được trên máy trung chuyển?
  - Tự rà: đạt; Clarifications (câu thứ mười hai, mười ba); AC-F42-27, AC-F42-28, AC-F42-31; research.md R-17, R-19; contracts/device-and-relay.md
    mục 1, 3 và 5; T097, T098, T107.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn điểm nối vào luồng tin, cách kiểm dấu hiệu, cách chọn mẫu bằng quy tắc và mô hình, luật tin đồng hành, cách xác
  minh và mời người thân, cách làm trang chạy ngoại tuyến và hộp thư đi, cách đóng gói ứng dụng, cách niêm phong và ký phong bì, bộ ca đánh giá,
  cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-24 trả lời; nguồn nội dung, người duyệt nội dung và y tế, mẫu sơ cứu và các điểm chạm là câu hỏi Q1…Q13,
    không đổi spec; khi chưa có câu trả lời, mỗi câu có cách làm trong lúc chờ.
- [ ] CHK020 Mọi story ở GĐ2+, chạy được trên một máy không mạng?
  - Tự rà: đạt; chín story gắn `[GĐ2+]`; mục "Hành vi theo chế độ vận hành"; trường hợp biên "mất mạng ở máy chủ xã"; mô hình cục bộ, không đám
    mây (T011); AC-F42-06, AC-F42-24, AC-F42-25; quickstart.md mục 3.

## Ghi chú (Notes)

- Spec được viết ngày 10/12/2026 sau khi đọc mã ở commit 8f7b37a, bản idea thống nhất #13 mục 6.4 và mục 7, `docs/tong-the/05-lo-trinh.md`,
  `docs/tong-the/06-phan-cong.md` (PR #22), spec F05 (PR #23), F16 (PR #24), F38 (PR #25), F32 (PR #26), F01, F02, F18 (PR #17, #18, #19), F06,
  F07, F11, F13, F24, F25, F28 (PR #20), F26 (PR #11), F29, F30, F31 (PR #34, #35, #36), F34 (PR #38), F35 (PR #39), F37 (PR #51), và tài liệu
  hiện hành của Serwist, Capacitor, Ollama.
- Bộ kiểm `python tools/check_specs.py --strict specs/042-citizen-companion` cần bản có nhãn `[GĐ2+]` (PR #29).
