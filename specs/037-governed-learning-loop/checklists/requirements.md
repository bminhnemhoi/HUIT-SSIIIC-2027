# Danh sách kiểm chất lượng đặc tả (Checklist): F37 — Vòng học có quản trị

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: Tiến (chủ F37 theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Thư viện huấn luyện, định dạng tệp mô hình, cách nạp vào máy chạy mô hình, tên bảng,
    biến cấu hình, dòng lệnh `cuunan-learning` và đường dẫn màn hình chỉ nằm ở plan.md, research.md, data-model.md và contracts/.
- [ ] CHK002 Spec tập trung vào giá trị cho cán bộ trực, chỉ huy, người rà nhãn, kỹ sư AI, hội đồng mô hình và an toàn và cơ quan kiểm tra,
  đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story mở bằng một cảnh (02:10 chị Hạnh sửa "3 người" thành 4 và thêm "người già" mà không làm gì thêm; anh Quân rà 64
    nhãn của tuần 2 và thấy hai chỗ gõ nhầm; ứng viên tốt hơn ở hầu hết trường nhưng bỏ sót "nằm liệt" và bị cổng chặn; bảy ngày, 412 tin
    chạy bóng; 23:40 anh Phúc quay về bản trước khi tỷ lệ rơi về quy tắc tăng từ 4% lên 19%; thanh tra hỏi bản nào đang chạy và học từ dữ
    liệu gì; báo cáo tuần thấy tin không dấu bị phân loại thiếu nhiều hơn) và "Vì sao ưu tiên này" nói bằng hậu quả (mô hình học sai hay vi
    phạm pháp luật không sửa được sau khi đã huấn luyện, một ca P1 bị phân loại thiếu không bù được bằng cải thiện khác, quay về phải nhanh
    hơn gọi kỹ sư lúc nửa đêm, không đo theo nhóm thì bỏ quên đúng nhóm yếu nhất).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; mười câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; phiên bản mô hình gồm những gì; thế nào là thay đổi lớn; ai duyệt và có ai bỏ qua được một bước cổng; nhãn sinh lúc nào và
    ghi nhãn lỗi có chặn người không; cơ sở pháp lý để huấn luyện trên nhãn thật; che dữ liệu cá nhân đến mức nào; rà mẫu người thứ hai làm
    thế nào; chạy bóng ứng viên khác chế độ bóng của thí điểm thế nào; ai quay về và có cần duyệt không; nhóm công bằng xác định thế nào.
- [ ] CHK005 Sáu tiêu chí của F37 ở `docs/FEATURES.md` mục 3 có mặt với mã AC-F37-01…06?
  - Tự rà: đạt; chép nguyên văn (bộ kiểm so khớp sau khi gộp khoảng trắng); chỉ thêm ghi chú "tiêu chí N của danh mục".
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…025 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc; 38 AC đều được ít nhất một FR dẫn tới (đã kiểm bằng script; AC-F37-20 thêm vào FR-010 khi rà).
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…008 gắn `[Mục tiêu]`; SC-005 đo tay trên laptop demo với mô hình 4B thật (T097), các số khác có kiểm thử ứng với từng
    chỉ số (quickstart.md mục 11).
- [ ] CHK008 Trường hợp biên có sửa rồi sửa lại, sửa đúng giá trị máy, hai người sửa khác nhau, gộp rồi tách lại, người dân phản đối sau khi
  đã huấn luyện, hết hạn lưu nhãn, nhà cung cấp đám mây đổi mô hình sau cùng một mã, ứng viên chạy bóng treo, ngoài mùa lũ không đủ tin,
  mất điện giữa lúc bật, quay về ngay sau lần bật đầu tiên, nút dừng tự động hóa đang bật, phòng diễn tập, mất mạng?
  - Tự rà: đạt; 14 trường hợp biên.
- [ ] CHK009 Có kịch bản cho các rủi ro chính: nhãn mang dữ liệu cá nhân thô, ghi nhãn làm chậm hay hỏng thao tác của người, nhãn từ phát lại
  hay diễn tập lọt vào tập, lần sửa nhầm vào tập, rò tập đóng băng, huấn luyện trên nhãn thật khi chưa có cơ sở pháp lý, mô hình học mức hay
  phân công, ứng viên hạ một ca P1, kết quả cổng áp cho bản đã bị sửa, tự duyệt, có đường miễn bước cổng, thành phần đám mây qua cổng khi mất
  mạng, thay đổi lớn bật khi chưa chạy bóng đủ, chạy bóng gây tác dụng phụ hay làm chậm bàn trực, bật không qua luật, quay về không được khi
  mất mạng hay về bản đã thu hồi, nút biên chạy bản không khớp chữ ký, thành phần giấy phép cấm, thẻ mô hình dùng số trên tập phát triển, ô
  nhóm nhỏ làm lộ người, cảnh báo trôi dạt tự hành động, huấn luyện khi còn mạng, mô hình tinh chỉnh lên thẳng vận hành?
  - Tự rà: đạt; AC-F37-01, AC-F37-08, AC-F37-09, AC-F37-11, AC-F37-12, AC-F37-13, AC-F37-15, AC-F37-03 với AC-F37-16, AC-F37-17,
    AC-F37-18, AC-F37-19, AC-F37-20, AC-F37-21, AC-F37-22 với AC-F37-23, AC-F37-32, AC-F37-25 với AC-F37-26, AC-F37-27, AC-F37-31,
    AC-F37-30, AC-F37-33, AC-F37-34, AC-F37-36 với AC-F37-37, AC-F37-38.
- [ ] CHK010 Phạm vi có ranh giới rõ với F13 (nhãn ghi đè, nút dừng tự động hóa), F24 (bộ khung đánh giá, tập đóng băng), F28 (thẻ, DPIA),
  F18 (quy trình phát hành luật), F25 (truy vết), F34 (nút biên), F35 (phòng diễn tập), F20 và F21 (giọng nói, ảnh)?
  - Tự rà: đạt; Tóm tắt ghi F37 không thêm trạng thái sự vụ và không học mức hay phân công; mục "Ngoài phạm vi" liệt kê học trực tuyến trên
    máy vận hành, học để quyết mức hay phân công (ADR-0003), công bố tập nhãn, tự chọn tham số huấn luyện, thay quy trình duyệt mã hay phát
    hành luật của F18, thích nghi giọng địa phương và mô hình ảnh (F20, F21 tự làm, chỉ đăng ký thành phần qua cổng của F37).

## Nhất quán với tính năng khác

- [ ] CHK011 Không có đường thứ hai để ghi nhãn hay đổi hành vi: nhãn là bản chiếu của nhật ký F02, bật và quay về là `ProposedAction` qua
  luật chính sách của F18, chạy bóng chỉ gọi hàm thuần, không thao tác nào miễn bước cổng?
  - Tự rà: đạt; mục "Trạng thái nghiệp vụ chạm tới"; research.md R-04, R-14, R-15; contracts/gate-and-shadow.md mục 3 (danh sách nhập bị
    cấm, T077); contracts/activation-and-policy.md; T026, T076, T086, T087.
- [ ] CHK012 Các điểm chạm chờ chủ tính năng khác có câu hỏi và giả định mặc định: hành động và `release_id` chờ chủ F01; số luật phát hành
  mô hình chờ chủ F18; ba vai mới và thao tác `learning.*` chờ chủ F26; bản ghi `LABEL:*`, `MODEL:*`… chờ chủ F02; mở rộng nhãn ghi đè chờ
  chủ F13; dòng DPIA chờ chủ F28 và Vai A; chỉ mục tập đóng băng chờ chủ F24; gói cho nút chờ chủ F34?
  - Tự rà: đạt; data-model.md mục 3 và mục 7; research.md Q1 (T018), Q2 (T094), Q3 (T020), Q4 (T019), Q5 (T021), Q7 (T003), Q8 (T049,
    T065), Q10 (T101); mỗi câu ghi cách làm trong lúc chờ: tên luật tạm `pol_phat_hanh_mo_hinh`, kiểm thử quyền giữ đỏ tới khi chủ F26 đồng
    ý, dòng DPIA "chưa duyệt" nên bộ dựng tập loại mọi nhãn thật, F37 tự dựng chỉ mục từ tệp đóng băng.
- [ ] CHK013 F37 dùng lại, không viết lại: bộ khung đánh giá và sổ đóng băng của F24, luật và bộ ca chèn lệnh của F18, hàm băm của F02, bảng
  quyền của F26, khuôn thẻ và bước kiểm của F28, kho dữ liệu cá nhân và bộ che của F06, đồng bộ và kênh cập nhật của F34, chế độ diễn tập của
  F35?
  - Tự rà: đạt; plan.md "Phụ thuộc chính" và bảng "Mã hiện có liên quan"; mỗi chỗ sửa vào mã của tính năng khác là một việc riêng ghi "thay
    đổi ở Fxx" (T015, T020, T021, T065, T084, T098, T101, T103, T123).
- [ ] CHK014 Gộp mã F37 không đổi hành vi của tính năng đã có: khi chưa có bản nào, bản khởi đầu bằng đúng hằng số và nhà cung cấp đang cấu
  hình; sàn P1 và luật tính mạng giữ trong mã, không thuộc bản phát hành?
  - Tự rà: đạt; data-model.md mục 6; research.md R-02, R-03; AC-F37-28; T008 (`test_bootstrap_matches_code_constants`), T015, T091.
- [ ] CHK015 Phòng diễn tập (F35) không sinh nhãn, không chạy ứng viên, chỉ dùng bản đã duyệt; dữ liệu phát lại có nguồn riêng và không vào
  tập huấn luyện?
  - Tự rà: đạt; trường hợp biên "phòng diễn tập"; AC-F37-09, AC-F37-12, AC-F37-37; contracts/activation-and-policy.md mục 3 dòng 8;
    contracts/learning-cli.md (lệnh ghi thoát mã 4 ở chế độ diễn tập).

## An toàn và dữ liệu cá nhân

- [ ] CHK016 Nhãn và tập huấn luyện không chứa dữ liệu cá nhân thô: nhãn ghi mã người sửa, không số liên lạc hay họ tên; tập qua bộ che và bộ
  quét độc lập; còn một chuỗi có dáng dữ liệu cá nhân thì tập không được dựng?
  - Tự rà: đạt; Clarifications (câu thứ sáu); bảng "Dữ liệu cá nhân" (7 dòng); AC-F37-01, AC-F37-05; SC-002; research.md R-06;
    contracts/training-dataset.md mục 2, 3.
- [ ] CHK017 Nhãn từ dữ liệu thật chỉ vào tập huấn luyện khi có dòng mục đích "cải thiện mô hình" trong DPIA do Vai A duyệt; kho vẫn thu nhãn
  cho đánh giá; người dân phản đối thì nhãn của tin đó bị loại khỏi tập sau?
  - Tự rà: đạt; Clarifications (câu thứ năm); AC-F37-13; trường hợp biên "người dân phản đối"; research.md R-09; T003 ghi dòng "chưa duyệt"
    và nhờ tư vấn pháp lý.
- [ ] CHK018 Huấn luyện chỉ chạy trên máy không nối mạng, dừng trước bước đầu khi còn mạng hay tập có tin đóng băng; mô hình tinh chỉnh chỉ
  vào hệ thống như ứng viên, qua cổng và chạy bóng như mọi bản?
  - Tự rà: đạt; User Story 8; AC-F37-36, AC-F37-37, AC-F37-38; contracts/training-dataset.md mục 5 (`preflight.py` chạy trước khi nạp thư
    viện huấn luyện); T118, T119.

## Sẵn sàng cho plan

- [ ] CHK019 Đủ thông tin để chọn cách định danh bản phát hành, cách lấy bộ thành phần mỗi tin, cách chiếu nhãn, cách rút mẫu, cách che và
  quét, cách loại trừ, cách chạy cổng và so ca P1, cách chạy bóng, luật bật và quay về, cách ký gói cho nút, cách đo trôi dạt và công bằng,
  cách huấn luyện và đưa mô hình vào máy chạy, cách kiểm thử mà không phải hỏi lại?
  - Tự rà: đạt; research.md R-01…R-22 trả lời; máy huấn luyện, danh sách hội đồng, tháng mùa lũ và các điểm chạm là câu hỏi Q1…Q11, không
    đổi spec; khi chưa có câu trả lời, mỗi câu có cách làm trong lúc chờ.
- [ ] CHK020 Mọi story ở GĐ2+, chạy được trên một máy không mạng trừ thành phần đám mây?
  - Tự rà: đạt; tám story gắn `[GĐ2+]`; mục "Hành vi theo chế độ vận hành"; trường hợp biên "mất mạng trên máy chủ"; AC-F37-20, AC-F37-25;
    quickstart.md mục 3.

## Ghi chú (Notes)

- Spec được viết ngày 10/12/2026 sau khi đọc mã ở commit dace1a6, đề án `docs/DE-AN-SAN-PHAM.md` mục 5.1, 5.6, 5.7, 8, 9.2, 9.3, 10, 11, spec
  F13, F24, F25, F28, F07, F09, F11 (PR #20), F01, F02, F18 (PR #17, #18, #19), F26 (PR #11), F34 (PR #38), F35 (PR #39), F36 (PR #44), và
  tài liệu Ollama hiện hành về nạp mô hình (qua Context7).
- Bộ kiểm `python tools/check_specs.py --strict specs/037-governed-learning-loop` cần bản có nhãn `[GĐ2+]` (PR #29).
