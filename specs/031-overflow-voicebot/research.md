# Nghiên cứu (Phase 0): F31 — Voicebot nhận cuộc gọi tràn

**Ngày**: 2026-12-11 | **Chủ spec**: Tiến (theo #2) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi câu hỏi, quyết định, lý do và phương án đã loại. Đọc mã ở commit dace1a6; đọc spec F20, F06, F09, F11 (PR #20), F05
(PR #23), F16 (PR #24), F30 (PR #35), F32 (PR #26) và đề án mục 3.3 (sáu quy tắc cứng), luồng 2.

## R-01 Bộ nối tổng đài kiểu điều khiển cuộc gọi

- **Quyết định**: giao diện `TelephonyAdapter` gồm sự kiện vào (`call_offered`, `agent_state`, `utterance`, `dtmf`, `hangup`,
  `transfer_result`) và lệnh ra (`answer`, `play`, `stop_playback`, `record_utterance(max_s, silence_ms)`, `collect_dtmf`,
  `enqueue_human(position)`, `transfer_to_agent(extension)`). Tổng đài của ban chỉ huy (hoặc tổng đài đám mây của nhà cung cấp
  trong nước) giữ đường dây, hàng chờ, máy lẻ và phát hiện hết lời; hệ thống chỉ điều khiển. Bản giả lập cài cùng giao diện.
- **Lý do**: đề án ghi phần đội phải tự viết là kịch bản an toàn và lớp tích hợp, không phải công nghệ thoại. Một giao diện hẹp
  cho phép đổi nhà cung cấp và chạy cùng bộ kiểm thử hợp đồng với bản giả lập.
- **Loại**: (a) tự dựng tổng đài mã nguồn mở trong sản phẩm (vận hành đường dây không phải việc của đội; giấy phép của một số tổng đài
  thuộc nhóm bị cấm); (b) nền tảng voicebot thương mại trọn gói (kịch bản sàng lọc và luật nằm ngoài hệ thống thì không kiểm thử, không
  ghi nhật ký được; nền tảng đó vẫn dùng được nếu nó chỉ làm phần điều khiển cuộc gọi).

## R-02 Cổng tràn: người trước, bot chỉ khi tràn

- **Quyết định**: `OverflowGate.decide(line, free_agents, queue_len, bot_sessions)` theo thứ tự: `free_agents ≥ 1` → người;
  `queue_len < threshold(line)` → hàng chờ người; `bot_sessions ≥ max_sessions` → hàng chờ người; còn lại → bot. Số cán bộ rảnh lấy
  từ trạng thái máy lẻ do tổng đài báo, không lấy từ việc cán bộ đang mở bàn trực. Quyết định chỉ chạy khi cuộc gọi đến. Mỗi quyết
  định một `OverflowDecision` và một `VOICE:ROUTED`.
- **Lý do**: cán bộ đang mở bàn trực vẫn có thể đang nghe máy; chỉ tổng đài biết máy lẻ rảnh thật. Quyết định lúc cuộc gọi đến là đủ
  cho quy tắc "chỉ nhận cuộc gọi tràn".
- **Loại**: chuyển cả cuộc gọi đã chờ lâu sang bot (có thể giúp sàng lọc sớm hơn, nhưng đề án không nêu; xét lại sau khi đo trong
  diễn tập, SC-006).

## R-03 Máy trạng thái hội thoại tất định

- **Quyết định**: bảng chuyển cố định, không mô hình ngôn ngữ:
  `GIOI_THIEU → SANG_LOC → {NGUY_HIEM_GIU | THU_THAP}`; `NGUY_HIEM_GIU → HOI_TRONG_LUC_CHO → TRAN_AN (lặp)`;
  `THU_THAP → DOC_LAI → XAC_NHAN → {DOC_LAI | KET_THUC_THUONG}`; từ mọi trạng thái: `CAN_BO_NHAN`, `NGUOI_GOI_GAC`, `DUT_KET_NOI`.
  Ở `THU_THAP`, từ chỉ nguy hiểm đưa sang `NGUY_HIEM_GIU`. Trạng thái `KET_THUC_THUONG` (bot chào và gác) chỉ tới được từ nhánh
  "không". Kiểm thử đi mọi chuyển của bảng và khẳng định không có đường nào từ `NGUY_HIEM_GIU` tới `KET_THUC_THUONG`.
- **Lý do**: quy tắc "không bao giờ tự kết thúc" trở thành tính chất của bảng chuyển, kiểm được bằng duyệt đồ thị, không phụ thuộc
  câu chữ hay mô hình.
- **Loại**: hội thoại do mô hình ngôn ngữ dẫn (không chứng minh được bot không tự kết thúc hay không nói ngoài kịch bản; trái AG2, AG3).

## R-04 Phân loại câu trả lời sàng lọc bất đối xứng

- **Quyết định**: thứ tự xét: (1) phím 1 → "có", phím 2 → "không", phím khác → "không rõ"; (2) lời: chuẩn hóa và bỏ dấu (F06), nếu có
  từ chỉ nguy hiểm (dùng chung từ điển dấu hiệu của F06) hoặc từ "có" ("co", "da co", "cuu", "giup") → "có"; nếu chỉ có từ "không"
  ("khong", "ko", "hong", "khum", "khong co ai") và độ tin cậy của đoạn ≥ 0,8 `[Mục tiêu]` → "không"; còn lại → "không rõ". Im lặng quá 6
  giây `[Mục tiêu]` → "không rõ". Không hỏi lại câu sàng lọc: "không rõ" chuyển người ngay.
- **Lý do**: sai về phía chuyển người là sai rẻ; sai về phía "không" có thể làm mất người. Bộ 200 cuộc gọi tổng hợp có nhãn (Vai C,
  Vai E) đo SC-001.
- **Loại**: hỏi lại câu sàng lọc khi không rõ (thêm 10–15 giây cho người có thể đang nguy hiểm); phân loại bằng mô hình ngôn ngữ (không
  tất định, trái AG2).

## R-05 Sự vụ P1 tạm trong 10 giây

- **Quyết định**: ngay khi sàng lọc ra "có" hoặc "không rõ", bot gửi **phần sàng lọc** vào `accept` của F05: văn bản cố định
  "[Cuộc gọi tổng đài] Câu sàng lọc tính mạng: có" (hoặc "không rõ") nối lời người gọi, đoạn âm thanh đính kèm, khóa idempotency
  (phiên, `sang_loc`), `process_rank = -1` (hạng khẩn mới, đứng trước hạng 0 của F05) và cờ "chỉ trích xuất bằng quy tắc". Sau trích
  xuất, điểm bổ sung của cuộc gọi thêm dấu hiệu mới "người báo xác nhận có nguy hiểm tính mạng, chưa rõ loại" (đề nghị chủ F01 thêm
  vào enum `Hazard`). Luật tính mạng mới `R_TINH_MANG_SANG_LOC_THOAI` của F11 đọc dấu hiệu này nên mức là P1; thiếu vị trí thì sự
  vụ ở `NEED_INFO` (F11 đã xếp P1 khi thiếu vị trí). Đo từ lúc phân loại xong tới lúc sự vụ có mức P1.
- **Lý do**: giữ một đường vào (cổng F05), một nơi xếp mức (F11) và sàn P1 bằng luật, như mọi tin. Hạng khẩn và trích xuất bằng quy
  tắc để giữa đợt tràn, khi hàng xử lý dài và mô hình ngôn ngữ chậm, phần sàng lọc vẫn kịp 10 giây.
- **Loại**: bot tự tạo sự vụ thẳng trong kho (bỏ qua cổng và máy trạng thái, trái AGENTS mục 4 bất biến 5); bot tự đặt mức P1 (trái
  AG2); dùng dấu hiệu "cần cấp cứu y tế" đã có (sai nghĩa, làm sai thống kê và lý do).

## R-06 Thu thập có cấu trúc và đọc lại bằng danh sách đóng

- **Quyết định**: năm câu hỏi theo thứ tự vị trí, số người, nhóm dễ tổn thương, nước lên hay đứng hay rút, số liên lạc tại chỗ. Mỗi câu
  hỏi tối đa hai lần; sau đó trường là "chưa rõ" kèm cờ "đọc lại" (dạng cờ của F20). Bộ đọc: số người bằng bộ đọc số nói của F20; vị
  trí bằng cách khớp tên đã bỏ dấu với danh mục địa danh của địa bàn (F08), chỉ nhận khi khớp một tên duy nhất; nhóm dễ tổn thương và
  mực nước bằng từ khóa; số liên lạc bằng chữ số. Đọc lại một lần cho mọi trường đã nhận; người gọi bấm 1 (đúng) hoặc 2 (sai, nói lại
  trường sai). Trường sửa giữ bản trước và bản sau trong `ConfirmedField`.
- **Lý do**: đọc lại chỉ có ích khi đọc đúng điều hệ thống hiểu; giới hạn hai lần để người lớn tuổi không bị kẹt trong vòng hỏi.
- **Loại**: đọc lại nguyên lời người gọi bằng cách phát lại đoạn ghi âm (không kiểm được hệ thống hiểu gì).

## R-07 Câu thoại ghi sẵn, đọc lại bằng ghép đoạn

- **Quyết định**: mọi câu cố định là âm thanh do người thật đọc (có văn bản đồng ý), lưu theo phiên bản kịch bản kèm mã băm. Phần đọc
  lại ghép từ đoạn ghi sẵn: 0–9, hàng chục, "người", tên thôn và xã của địa bàn, nhóm dễ tổn thương, mực nước, ký tự của mã phiếu.
  Đoạn tên địa danh được ghi hoặc tạo một lần trước mùa lũ, người nghe duyệt từng đoạn. Âm thanh giọng đọc không vào kho mã nguồn;
  kho mã chỉ giữ câu chữ và mã băm.
- **Lý do**: không địa chỉ nào phải gửi ra dịch vụ đọc giọng nói bên ngoài (AG6); chạy được khi mất mạng (AG7); câu chữ phát ra luôn
  là câu đã duyệt (AG3).
- **Loại**: đọc giọng nói tổng hợp lúc chạy (phải gửi địa chỉ ra dịch vụ, cần mạng, câu phát ra không duyệt trước được).

## R-08 Mọi phần của một cuộc gọi vào cùng một sự vụ

- **Quyết định**: một cuộc gọi gửi tối đa ba phần vào cổng: phần sàng lọc (chỉ ở nhánh nguy hiểm), phần thu thập (trường đã xác nhận),
  phần phiên âm đầy đủ (khi cuộc gọi kết thúc). Mỗi phần có khóa idempotency (phiên, tên phần), `source_ref = call:<mã phiên>`, kênh
  `hotline`. F09 thêm khóa gộp chắc chắn "cùng phiên cuộc gọi" (lý do gộp ghi rõ). Sau trích xuất, điểm bổ sung đọc bảng
  `call_message_link` và chỉ điền trường còn trống, như cách F32 bổ sung trường của hộ.
- **Lý do**: giữ gộp trùng minh bạch (một lý do có tên) thay vì gắn thẳng vào sự vụ; trường người gọi đã xác nhận không đè dữ kiện
  trích được từ lời nói.
- **Loại**: gắn thẳng tin vào sự vụ không qua gộp trùng (thêm đường đặc biệt cho một kênh); một tin duy nhất khi cuộc gọi kết thúc (sự
  vụ P1 tạm tới muộn, trái AC-F31-03).

## R-09 Luật phát câu thoại

- **Quyết định**: trước mỗi lần phát, bot gọi `self.policy.check(ProposedAction(action="PHAT_CAU_THOAI", payload={"script_version",
  "prompt_id", "slots"}))`. Luật mới (số do chủ F18 cấp) cho phép khi phiên bản ở trạng thái đã duyệt, mã câu có trong phiên bản và mọi
  chỗ điền thuộc danh sách đóng của nó; ngược lại `CHAN`, bot không phát, cuộc gọi vào hàng chuyển người, nhật ký có
  `VOICE:PROMPT_BLOCKED`. Câu cho phép không ghi nhật ký từng câu; phiên bản kịch bản ghi một lần trong `VOICE:CALL_CLOSED`.
- **Lý do**: bất biến 3 (tác dụng phụ ra ngoài qua luật) áp cho lời nói như cho tin nhắn; ghi mọi câu thì nhật ký phình mà không thêm
  quyết định nào.
- **Loại**: chỉ kiểm kịch bản một lần lúc kích hoạt (không chặn được lỗi mã ghép chỗ điền sai lúc chạy).

## R-10 Nhận dạng từng lượt và chế độ chỉ phím bấm

- **Quyết định**: tổng đài thu một đoạn lời tới khi im lặng 1,2 giây `[Mục tiêu]` hoặc tối đa 15 giây; hệ thống gọi bộ nhận dạng của
  F20 cho từng đoạn. Khi bộ nhận dạng lỗi, hoặc hàng chờ nhận dạng vượt 2 đoạn mỗi phiên `[Mục tiêu]`, phiên chuyển sang chế độ chỉ phím
  bấm: kịch bản có câu thay thế bằng phím cho mỗi câu hỏi; vị trí không hỏi được bằng phím nên bot nói cán bộ sẽ gọi lại hỏi địa chỉ.
- **Lý do**: nhận dạng là phần dễ quá tải nhất giữa đợt tràn; lỗi nhận dạng không được làm rơi cuộc gọi (AC-F31-29).
- **Loại**: nhận dạng luồng liên tục (cần máy mạnh hơn, F20 chưa có, không cần cho câu trả lời ngắn).

## R-11 Bảng giám sát và nhận cuộc gọi

- **Quyết định**: sự kiện SSE `voice.session` mỗi khi phiên đổi bước hoặc có lượt mới; bảng giám sát sắp cuộc gọi nhánh nguy hiểm lên
  trên. "Nhận cuộc gọi" gọi `POST /api/voice/sessions/{id}:take-over`: cập nhật phiên có điều kiện (chỉ khi chưa ai nhận), rồi
  `stop_playback` và `transfer_to_agent`. Người thứ hai nhận 409 kèm tên người đã nhận.
- **Lý do**: một người thắng nhờ cập nhật có điều kiện; dừng phát trước khi chuyển để bot im ngay (SC-005).

## R-12 Bản giả lập gọi qua trình duyệt và bộ kiểm thử hợp đồng

- **Quyết định**: trang `/goi-thu` của `web/` dùng micro của trình duyệt, gửi từng đoạn lời qua WebSocket tới bản giả lập ở máy chủ;
  có ô gõ chữ thay lời khi không có micro, kèm ô chọn độ tin cậy giả. Bản giả lập cài `TelephonyAdapter` với hàng chờ và máy lẻ giả
  (số cán bộ rảnh đặt được). Bộ kiểm thử hợp đồng chạy với bản giả lập trong CI; với bộ nối thật khi có tài khoản, như F30. Bật bộ nối
  thật dùng cơ chế bật kênh có điều kiện của F30 với kênh `tong_dai`.
- **Lý do**: luật kết nối kèm bản giả lập; dùng lại cơ chế của F30 thay vì viết cơ chế bật thứ hai.

## R-13 Hồ sơ cuộc gọi và hạn lưu

- **Quyết định**: mỗi đoạn lời của người gọi vào kho âm thanh của F20 (`pii://audio/…`) với hạn lưu của F20; nếu tổng đài có bản ghi
  cả cuộc gọi thì lưu thêm một khóa. Bản phiên âm lưu theo dạng của F20, số điện thoại đã che. Khi dọn, hồ sơ giữ dấu vết "đã xóa âm
  thanh" kèm ngày. Không gửi âm thanh hay phiên âm ra API nước ngoài: nhận dạng chạy trong hệ thống.

## R-14 Giấy phép và phụ thuộc

- `backend/`: không thêm gói. WebSocket có sẵn qua `uvicorn[standard]`; giải mã âm thanh điện thoại (8 kHz, mã hóa mu-law) bằng bảng
  tra tự viết; nhận dạng dùng gói của F20.
- `web/`: không thêm gói; micro và ghi âm dùng API có sẵn của trình duyệt.

## Câu hỏi chờ người khác trả lời

| Mã | Câu hỏi | Người trả lời | Giả định mặc định |
|---|---|---|---|
| Q1 | Tổng đài nào, có giao diện điều khiển cuộc gọi (báo trạng thái máy lẻ, phát, thu đoạn lời, đưa vào đầu hàng) không? | Vai A | Như mục Giả định của spec; chưa có thì chạy bản giả lập |
| Q2 | Máy chạy nhận dạng giọng nói cho bao nhiêu phiên đồng thời, có card đồ họa không? | Vai C, Vai A | 8 phiên `[Mục tiêu]`; đo ở T080 |
| Q3 | Ai đọc câu thoại, văn bản đồng ý, giọng nào dễ nghe với người lớn tuổi? | Vai A | Một người của đội, có đồng ý; thử nghe với người lớn tuổi trong diễn tập |
| Q4 | Câu báo ghi âm và hạn lưu âm thanh cuộc gọi | Vai A, chủ F28 | Theo hạn lưu của F20 |
| Q5 | Ngưỡng tràn từng đường dây | Ban chỉ huy thí điểm | Hàng chờ từ 3 cuộc gọi `[Mục tiêu]` |
| Q6 | Thêm giá trị "người báo xác nhận có nguy hiểm tính mạng, chưa rõ loại" vào enum `Hazard` | Chủ F01 (Minh Ngô) | Chưa có thì phần sàng lọc vẫn tạo sự vụ nhưng không có sàn P1: T024 giữ đỏ, không bật bot trên đường dây thật |
