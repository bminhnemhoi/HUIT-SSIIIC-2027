# Nghiên cứu (Phase 0): F20 — Đầu vào giọng nói tiếng Việt

**Ngày**: 2026-12-10 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Mỗi mục ghi theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Số đọc thử ghi rõ "đọc thử ngoài kho mã": chạy bộ quy tắc
bằng thư viện chuẩn trên 77 tin S1 ngày 10/12/2026, không chạy pytest, không lưu kết quả vào kho mã. Mọi ngưỡng chưa đo là
[Mục tiêu].

## R1. Phạm vi GĐ0: bản ghi đã phiên âm sẵn, không âm thanh

- **Quyết định**: GĐ0 dùng 8 bản ghi cuộc gọi tổng hợp có sẵn trong S1 (`S1-0008`, `S1-0019`, `S1-0022`, `S1-0026`,
  `S1-0030`, `S1-0043`, `S1-0046`, `S1-0061`). Không thêm tệp âm thanh, không thêm phụ thuộc. Việc GĐ0 là kiểm thử luồng và
  sửa lỗi chú thích.
- **Lý do**: báo cáo nâng cấp mục 10.1 loại giọng nói trực tiếp khỏi demo 12/12 ("chỉ một đoạn đã phiên âm"); mục 10.2 đặt
  ghi âm có đồng ý và luồng giọng nói ở tuần 13–19/12. `docs/FEATURES.md` mục 5.3 đặt F20 sau 12/12. Máy phát triển thiếu
  bộ nhớ; Vai B và Vai D đang gánh các lỗi an toàn và bản đồ trước giờ đóng băng.
- **Phương án đã cân nhắc**: (a) thêm một tệp âm thanh tổng hợp có đồng ý và trình nghe trên bàn trực ngay ở GĐ0: cần thu
  âm, mẫu đồng ý, đường tải tệp, giao diện; khoảng 6–8 giờ, rủi ro cao trước giờ đóng băng; để trưởng nhóm quyết, mặc định
  không. (b) phát âm thanh qua trình phát lại: `ScenarioMessage` hiện không mang tệp đính kèm
  (`backend/src/cuunan/replay/scenario.py:29-35`), phải sửa F04.

## R2. Chú thích của bản ghi cuộc gọi

- **Quyết định**: thêm `strip_call_annotations(text)` ở `backend/src/cuunan/extraction/transcript.py` (mới), gọi ở dòng đầu
  `analyse` (`backend/src/cuunan/extraction/rules.py:266-267`): `t = normalize_for_match(strip_call_annotations(text))`.
  Hàm thay bằng một khoảng trắng các đoạn khớp danh sách đóng sau (so khớp trên bản NFC, không phân biệt hoa thường):
  - `\[(?:Bản ghi cuộc gọi|Cuộc gọi bị ngắt|Cuộc gọi kết thúc)[^\]\n]*\]`
  - `\((?:ngắt quãng|tiếng ồn|nhiễu|mất tín hiệu|tín hiệu chập chờn)\)`

  Văn bản lưu (`RawMessage.text`) không đổi; chỉ văn bản đem so khớp đổi. Không phụ thuộc kênh, nên vẫn đúng khi F04 đổi tin
  phát lại sang kênh `replay`.
- **Lý do**: mẫu `CAP_CUU_Y_TE` bắt từ `ngat` (`backend/src/cuunan/extraction/rules.py:73`) nên "(ngắt quãng)" và "[Cuộc gọi
  bị ngắt …]" thành "cấp cứu y tế". Đọc thử ngoài kho mã: bộ quy tắc gắn "cấp cứu y tế" cho 6/8 bản ghi, nhãn chỉ có ở 2
  (S1-0019 chuyển dạ, S1-0061 chảy máu). Với danh sách đóng, chỉ 2 trong 77 tin đổi kết quả: S1-0008 (còn nước dâng, nằm
  liệt; vẫn P1 nhờ `R_TINH_MANG_KHONG_TU_DI_CHUYEN`) và S1-0022 (còn sạt lở, trẻ em, 6 người; vẫn P1 nhờ `R_TINH_MANG_SAT_LO`).
  Không tin nào khác đổi loại nguy hiểm, nhóm dễ tổn thương, số người, xu hướng nước, cờ mất liên lạc, cờ đã an toàn.
- **Phương án đã cân nhắc**: (a) bỏ mọi đoạn trong ngoặc vuông: sẽ bỏ cả "[Cuộc gọi kéo dài 19 giây; … gọi lại không liên lạc
  được]" của S1-0026, làm mất cờ mất liên lạc vốn đúng; loại. (b) bỏ mọi đoạn trong ngoặc tròn: có thể bỏ lời người gọi như
  "(giọng người lớn tuổi)" hay ghi chú có nghĩa; loại. Rà lại cho thấy chính mô tả này là nguồn duy nhất của nhóm người già
  ở S1-0043 (lời "cứu bà với", "chân bà yếu" không ra người già), nên bỏ nó làm S1-0043 mất P1. (c) bỏ chữ "ngat" khỏi mẫu: mất "ngất xỉu" thật; loại. (d) bỏ lời tổng
  đài viên ("TĐV:"): đọc thử cho thấy sẽ sửa được S1-0030 và S1-0046, nhưng mất thông tin khi người gọi chỉ đáp "Có"; để GĐ1
  (R10).

## R3. Chọn bộ nhận dạng giọng nói

- **Quyết định**: chạy bằng faster-whisper (CTranslate2, int8 trên CPU). Hai ứng viên, chọn trên phần chọn của tập ghi âm
  (R9) theo thứ tự: (1) tỉ lệ sai ở trường quan trọng, (2) WER trung bình ba giọng, (3) thời gian trên laptop demo:
  - whisper-large-v3-turbo (MIT), bản đã đổi sang CTranslate2;
  - PhoWhisper (BSD-3-Clause, VinAI), cỡ small hoặc medium nếu laptop yếu, đổi sang CTranslate2 bằng công cụ của ctranslate2
    trên máy dev.

  Ghi tên và mã băm trọng số đã dùng vào `/health` và vào báo cáo.
- **Lý do**: đề án và `AGENTS.md` mục 6 chọn sẵn hai ứng viên này cho Chung kết. PhoWhisper được huấn luyện thêm trên tiếng
  Việt nhiều giọng; thẻ mô hình PhoWhisper-large công bố WER 4,67 trên VIVOS và 13,75 trên VLSP (số của tác giả, không phải
  số của đội, không dùng trên slide như số của sản phẩm). whisper-large-v3-turbo nhanh hơn bản large đầy đủ nhờ ít lớp giải
  mã hơn. Cả hai cùng chạy trên một bộ chạy nên đổi ứng viên chỉ là đổi thư mục mô hình.
- **Phương án đã cân nhắc**: các mô hình so sánh mà đề án nêu (gipformer, Qwen3-ASR, giấy phép Apache-2.0) để dành, chỉ chạy nếu
  còn thời gian ở tuần 3; mô hình có giấy phép phi thương mại hoặc không rõ bị loại (plan.md, CC-09); dịch vụ nhận dạng trên
  đám mây bị loại vì âm thanh không được rời máy (AG6) và vì demo chạy OFFLINE (AG7).

## R4. Độ tin cậy từng đoạn

- **Quyết định**: độ tin cậy đoạn = trung bình nhân xác suất các từ trong đoạn (bằng `exp` của trung bình log xác suất từ, lấy
  từ `word_timestamps=True`), nhân với `1 - no_speech_prob`. Độ tin cậy của một trường quan trọng = nhỏ nhất của các từ tạo
  nên trường đó. Ngưỡng gắn cờ `asr_reread_below` mặc định 0,6 [Mục tiêu], chọn lại trên phần chọn của tập ghi âm bằng bảng
  độ tin cậy so với tỉ lệ sai thật.
- **Lý do**: số này chưa hiệu chuẩn; nó chỉ được dùng theo hướng an toàn (gắn cờ, chặn trên độ chắc của phiếu) nên sai lệch
  của nó không thể làm mất P1 (spec, câu hỏi làm rõ 2).
- **Phương án đã cân nhắc**: dùng `avg_logprob` của cả đoạn: quá thô, một từ sai trong đoạn dài bị che; hiệu chuẩn bằng hồi
  quy trên tập ghi âm: tập quá nhỏ ở GĐ1, để GĐ2+.

## R5. Chống "bịa" câu

- **Quyết định**: bật lọc khoảng lặng (`vad_filter=True`), `condition_on_previous_text=False`, `temperature=0` không lùi
  nhiệt độ, giữ ngưỡng `no_speech_threshold` và `compression_ratio_threshold` mặc định; đoạn có `no_speech_prob` cao hoặc
  tỉ lệ nén bất thường bị bỏ và ghi vào bản phiên âm là "khoảng không rõ lời". Nếu bản phiên âm rỗng sau lọc: văn bản giữ chỗ
  "[Không nhận dạng được tin thoại, cần nghe lại]" và hàng "Cần người xem" (AC-F20-10).
- **Lý do**: đề án mục "Đa phương thức" nêu rủi ro bộ nhận dạng "bịa" câu (nghiên cứu "Careless Whisper", 2024: câu bịa xuất
  hiện nhiều hơn ở đoạn im lặng dài). Với tin cứu nạn, câu bịa có từ nguy hiểm chỉ gây gắn thừa và có cờ; câu bịa xóa mất từ
  nguy hiểm thật là rủi ro lớn hơn, nên luôn giữ âm thanh để người nghe lại.
- **Phương án đã cân nhắc**: chạy thêm một bộ nhận dạng thứ hai để đối chiếu: gấp đôi thời gian và bộ nhớ trên laptop; để
  GĐ2+.

## R6. Bộ đệm và nhãn nguồn

- **Quyết định**: khóa bộ đệm `sha256(âm thanh)|tên mô hình|phiên bản tham số`; tệp `asr_cache_path` riêng, không chung với bộ
  đệm mô hình ngôn ngữ. Lần đầu `live`, lần sau `cached`. Bộ đệm chứa văn bản phiên âm nên là dữ liệu cá nhân: nằm trong thư
  mục trạng thái, bị `.gitignore` loại, chỉ bộ đệm của âm thanh tổng hợp mới được làm nóng sẵn trên laptop demo.
- **Lý do**: AG7 (kết quả lưu sẵn phải có nhãn); cùng một tin thoại gửi lại hai lần không được ra hai bản phiên âm khác nhau.
- **Phương án đã cân nhắc**: khóa theo `msg_id`: tin gửi lại có mã mới nên không trúng bộ đệm; loại.

## R7. Số đọc bằng lời

- **Quyết định**: `backend/src/cuunan/nlp/spoken_numbers.py` (mới) chỉ làm một việc: tìm dãy từ 9 tới 11 chữ số đọc liền
  ("không chín không … sáu") có dáng số điện thoại và đổi thành chữ số, ngay trước `redact_phones` của F06, để số đọc bằng
  lời bị che như số viết. Chữ số nói liền trước hay sau số điện thoại ("… năm sáu, ba người") giữ nguyên. Dãy chín chữ số
  bắt đầu bằng 3, 5, 7, 8, 9 được thêm số 0 ở đầu (bộ nhận dạng hay làm mất tiếng "không" đầu tiên). Chưa nhận cách đọc gộp
  ("năm số không", "chín mươi").
  Số đếm và tuổi đọc bằng chữ ("tám mươi", "mười hai người") thuộc F06 (bước đổi số ghép bằng chữ của bộ chuẩn hóa).
- **Lý do**: bộ nhận dạng thường viết số đọc liền thành chữ; `_PHONE` chỉ bắt chữ số (`backend/src/cuunan/nlp/normalize.py:14`)
  nên số sẽ lọt vào văn bản lưu và nội dung gửi ra ngoài.
- **Phương án đã cân nhắc**: nhờ bộ nhận dạng tự viết số (chuẩn hóa văn bản đầu ra): không ổn định giữa hai ứng viên; vẫn giữ
  bước này làm lưới an toàn.

## R8. Kho âm thanh và quyền

- **Quyết định**: `AudioVault` (mới) giữ âm thanh trong bộ nhớ ở bản demo, trong bảng `pii.audio` ở Postgres (mã hóa như
  `pii.contact`); khóa `pii://audio/<sha256[:16]>`; `purge_after` 30 ngày sau khi sự vụ đóng [Mục tiêu], Vai A
  duyệt ngày 23/12/2026 (`docs/minh-bach/chinh-sach-luu-giu.md`). Nghe lại: `truc_xa`, `chi_huy`. Xóa: `quan_tri`, có lý do, bản ghi `AUDIO_PURGED`.
- **Lý do**: nguyên tắc VIII; tách quyền đọc âm thanh khỏi quyền đọc sự vụ. Đội cứu hộ (`doi_truong`) cần vị trí và nguy hiểm,
  không cần giọng người gọi.
- **Phương án đã cân nhắc**: lưu âm thanh trong thư mục tĩnh của web: lộ qua đường dẫn đoán được; loại.

**Thời hạn lưu và căn cứ xử lý (T047), soạn ngày 31/12/2026.** Chỉ dòng đầu đã có quyết định. Các dòng ghi "đề xuất" **chưa được
duyệt**; T047 còn mở tới khi Vai A ghi quyết định, ngày và tên vai vào cột cuối.

| Âm thanh | Căn cứ xử lý (Luật 91/2025/QH15) | Thời hạn | Quyết định |
|---|---|---|---|
| Tin thoại của người dân qua hệ thống | Điều 19 khoản 1: cấp bách, bảo vệ tính mạng; Điều 3 khoản 3: lưu vừa với mục đích | 30 ngày sau khi đóng sự vụ | Vai A duyệt 23/12/2026 |
| Tập đánh giá: đoạn gốc, đoạn trộn tiếng nền, bản sao, bộ đệm phiên âm | Điều 9 và Điều 11 khoản 1: đồng ý trước khi ghi, dòng "đo nhận dạng giọng nói" | đề xuất: hết 07/02/2027 | chờ Vai A |
| Đoạn phát trong buổi trình diễn, kể cả bản đã tải lên bàn trực demo | Điều 9 khoản 4 điểm a: dòng đồng ý riêng "phát đoạn ghi âm" | đề xuất: gỡ khỏi máy demo ngay sau Chung kết, muộn nhất hết 10/01/2027; bản gốc theo dòng trên | chờ Vai A |
| Bản ký và bảng nối mã với tên | Điều 9 khoản 3: đồng ý phải kiểm chứng được | đề xuất: hết 09/03/2027 | chờ Vai A |

- **Vì sao 07/02/2027**: 30 ngày sau Chung kết dự kiến 08/01/2027, cùng nhịp 30 ngày Vai A đã duyệt cho tin thoại. Chung kết là lúc
  mục đích đo và trình diễn hoàn thành (Điều 14 khoản 1 điểm b); 30 ngày đủ để trả lời BTC khi cần dựng lại số đo. Văn bản đồng ý
  ghi ngày cụ thể, nên Chung kết dời thì phải hỏi lại người đọc, không tự kéo dài.
- **Vì sao bản ký giữ thêm 30 ngày**: để chứng minh đã có đồng ý và đã xóa đúng hạn; sau đó không còn lý do giữ tên.
- **Phương án khác cho Vai A chọn**: (a) xóa âm thanh ngay 15/01/2027: ít dữ liệu nhất, không còn 30 ngày để dựng lại số đo;
  (b) giữ 12 tháng để đo mô hình mới: phải thêm một dòng đồng ý riêng vào `eval/asr/DONG-Y.md`, vì đó là mục đích khác.
- **Lưu ý khi làm**: sự vụ demo có thể không được đóng, khi đó hạn 30 ngày không bao giờ tới. Đoạn ghi âm đã tải lên máy demo phải do
  `quan_tri` xóa tay (`POST /api/messages/{msg_id}/audio/purge`, lý do `khac` kèm ghi chú, hoặc `rut_dong_y`).
- **Giới hạn**: chưa đọc bản gốc Nghị định 356/2025/NĐ-CP. Đây không phải tư vấn pháp lý.

## R9. Tập ghi âm và cách tính WER

- **Quyết định**:
  - 50–100 đoạn 20–40 giây, ba giọng (Bắc, Trung, Nam), mỗi giọng ít nhất 3 người đọc [Mục tiêu]; người đọc là thành viên
    và tình nguyện viên, đọc kịch bản cuộc gọi tổng hợp do đội viết (có tên đơn vị cũ, số đọc bằng chữ, người gọi tự sửa);
    một phần trộn tiếng mưa, gió, máy nổ ở mức tín hiệu trên nhiễu ghi trong bảng khai.
  - Chia theo người đọc: phần chọn (chọn bộ nhận dạng, chọn ngưỡng) và phần kiểm (chỉ chạy một lần để báo cáo); không người
    đọc nào ở cả hai phần.
  - Bản chép chuẩn: hai người chép độc lập, đối chiếu và thống nhất; trường quan trọng đánh dấu trong kịch bản.
  - Chuẩn hóa trước khi tính: chữ thường, NFC, bỏ dấu câu, giữ dấu thanh; số viết thành chữ theo cùng một quy tắc ở cả bản
    chép và bản nhận dạng. Báo thêm WER khi bỏ dấu thanh để thấy lỗi nằm ở dấu hay ở từ.
  - WER = (thay thế + xóa + chèn) / số từ bản chép, tính bằng khoảng cách sửa theo từ (thư viện chuẩn); tổng theo giọng là
    tổng lỗi chia tổng số từ. Khoảng tin cậy 95% bằng lấy mẫu lại theo đoạn (bootstrap 2000 lần, hạt giống cố định).
  - Lỗi trường quan trọng: một đoạn sai nếu số người, tên thôn hoặc xã hoặc huyện, hoặc từ chỉ nguy hiểm tính mạng trong bản
    chép không xuất hiện đúng trong bản nhận dạng sau chuẩn hóa.
  - Đóng băng: mã băm sha256 từng tệp và mã băm của bảng khai ghi vào sổ đóng băng của F24; lệch thì bộ tính từ chối chạy ở
    chế độ ra kết quả.
- **Lý do**: danh mục yêu cầu WER theo giọng, không đặt mục tiêu; đề án mục D2 mô tả đúng cách ghi này. Chia theo người đọc
  để số trên phần kiểm không bị thổi phồng vì bộ nhận dạng đã quen giọng.
- **Phương án đã cân nhắc**: dùng tập công khai (VIVOS, Common Voice tiếng Việt): không có giọng gọi cứu nạn, không có tên
  đơn vị cũ; có thể báo thêm như số tham chiếu nếu giấy phép cho phép, không thay tập của đội. Dùng gói tính WER có sẵn:
  thêm phụ thuộc cho 30 dòng mã; loại.

## R10. Đọc theo lượt lời (GĐ1)

- **Quyết định**: với văn bản có tiền tố "TĐV:" và "NG:" (bản ghi cuộc gọi) hoặc đoạn có người nói, `transcript.py` tách
  lượt. Câu hỏi của tổng đài viên (kết thúc bằng "không?", "chưa?") chỉ được ghép với lượt kế tiếp của người gọi: người gọi
  đáp khẳng định ("có", "dạ có", hoặc nhắc lại từ nguy hiểm) thì giữ; đáp phủ định ("không", "chưa", "dạ không") thì bỏ từ
  nguy hiểm của câu hỏi. Mọi câu khác của tổng đài viên giữ nguyên. Tin thoại một người nói (tin nhắn thoại) không qua bước
  này. Hai chỗ chặt hơn vì an toàn: câu hỏi tin lành ("đã an toàn chưa?", "nước rút chưa?") chỉ được tính khi người gọi xác
  nhận trọn vẹn, không kèm "mà", "còn", "chưa"; và đáp "không" cho "còn thở không?", "còn tỉnh không?" được đọc là báo ngừng
  thở, bất tỉnh. Bổ sung sau rà soát ngày 24/12/2026 (Claude, Minh chưa rà): câu hỏi nêu sẵn sự việc ("Nước tới cổ rồi hả?",
  "Mấy người bị thương?", "… phải không?") bị bỏ khi người gọi phủ định, hỏi lại hay chưa đáp; đáp "không" cho "có thở không?",
  "có tỉnh không?", "ra ngoài được không?" cũng là báo nguy hiểm; nhận thêm "nỏ", "ừa", "có mô", phủ định kép và lời tự sửa
  ("Không... à có"). Chỉ đáp "Dạ" cho câu "có … không?" thì vẫn coi là chưa trả lời rõ.
- **Lý do**: sửa hai ca gắn thừa S1-0030 và S1-0046 (đọc thử ngoài kho mã) mà không mất thông tin khi người gọi chỉ đáp "Có".
- **Phương án đã cân nhắc**: tách người nói tự động trên âm thanh một kênh: chưa đủ tin cậy với cuộc gọi nhiễu; GĐ2+.

## Câu hỏi gửi trưởng nhóm (kèm mặc định)

1. Buổi 12/12 có đưa một đoạn âm thanh tổng hợp có đồng ý không? Mặc định: không; chỉ dùng 8 bản ghi đã phiên âm.
2. Ai ghi ba giọng, mẫu đồng ý và thời hạn lưu? Mặc định: thành viên và tình nguyện viên đọc kịch bản tổng hợp, ký mẫu của
   Vai A; âm thanh để ngoài kho mã công khai; kho mã chỉ giữ bản chép chuẩn, nhãn, mã băm và bản ghi đồng ý đã ẩn danh; xóa
   âm thanh sau Chung kết trừ khi người ghi đồng ý giữ.
3. Chọn bộ nhận dạng nào, và chấp nhận thư viện giải mã LGPL đóng kèm không? Mặc định: chọn theo R3 trên phần chọn; chấp nhận
   liên kết động; Vai A ghi ngoại lệ.
4. Tin thoại thật từ bot nhắn tin có thuộc GĐ1 không? Mặc định: không; GĐ1 chỉ có phát lại và tải tệp trên web; tin thoại từ
   bot thuộc F05.
5. S1-0046 (nhãn P3, chỉ xin gạo) đang thành P1 giả vì "cấp cứu y tế" lấy từ câu hỏi của tổng đài viên; GĐ0 có kéo bản sửa
   đọc theo lượt lời (R10, khoảng 2 giờ của Vai C) lên trước 16:00 11/12 không? Mặc định: không; lỗi lệch về phía an toàn,
   người điều khiển demo không mở sự vụ đó làm ví dụ, và ghi vào PR của T010.

   **Đối chiếu ngày 11/12.** Cảnh báo trên xuất phát từ lượt đọc thử ngoài kho mã. Phát lại S1 bằng bộ quy tắc ở cả
   `1914888` và `ee1a8cb` cho S1-0046 ở P3, tin có `nuoc_dang` và không có `cap_cuu_y_te`. T020 vẫn giữ ca
   kiểm thử theo lượt lời. Xem kết quả T010 trong [quickstart](./quickstart.md#kết-quả-kiểm-chứng-ngày-11122026).
