# Nghiên cứu (Research): F07 — Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Căn cứ mã là commit `f79e2cc` (đọc mã, chưa chạy lại pytest
vì máy phát triển thiếu bộ nhớ).

## R-01. Hợp nhất kết quả mô hình với bộ quy tắc theo chiều an toàn

**Quyết định**: với mỗi trường, lấy giá trị nguy hiểm hơn giữa mô hình (M) và quy tắc (Q), ghi mọi bất đồng:

| Trường | Quy tắc hợp nhất | Mã hiện tại (`backend/src/cuunan/extraction/service.py`) |
|---|---|---|
| `vulnerable` | hợp M ∪ Q (giữ quy tắc bỏ `TRE_EM` khi đã có `TRE_SO_SINH`) | đã có, dòng 43-58 |
| `hazards` | M ∪ các nguy hiểm tính mạng của Q (`MAC_KET`, `CAP_CUU_Y_TE`, `SAT_LO`, `NUOC_DANG`) | đã có, dòng 43-58 |
| `contact_lost` | M OR Q | đã có, dòng 93 |
| `is_reshare` | M AND Q; M bật mà Q không thấy thì tắt và ghi bất đồng | đang OR (dòng 94): mô hình một mình bật được |
| `says_already_safe` | M AND Q; M bật mà Q không thấy thì tắt và ghi bất đồng | đang lấy M (dòng 91) |
| `water_trend` | giá trị nguy hiểm hơn theo thứ tự `DANG_LEN` > `KHONG_RO` > `DUNG` > `DANG_RUT` | đang lấy M (dòng 90) |
| `people_count` | M trống hoặc ngoài 1–500 thì lấy Q; cả hai có mà khác nhau thì lấy số lớn hơn và ghi bất đồng | đang lấy M, ngoài khoảng thì `None` (dòng 85-87) |
| `reporter_is_victim` | giữ M (không làm giảm mức trực tiếp); khác Q thì ghi bất đồng | lấy M |

**Lý do**: các luật tính mạng ở `backend/src/cuunan/triage/scoring.py:75-111` đọc `water_trend` (luật mắc kẹt cần khác
`DANG_RUT`, luật người già cần `DANG_LEN`); `_active_view` bỏ báo cáo "đã an toàn" (dòng 114-127); tin chỉ có báo cáo chia sẻ
lại thì về `CHO_NGUOI_DUYET` (dòng 221-224). Vì vậy một giá trị mô hình bịa ra có thể làm ca mắc kẹt mất P1, trái AG2, AG4 và
hiến pháp nguyên tắc IV. Thứ tự `KHONG_RO` > `DUNG` vì "không rõ" không phải bằng chứng an toàn. Phát lại S1 chỉ bằng quy
tắc không đổi (nhánh `_rules_only` không đi qua hợp nhất).

**Phương án đã cân nhắc**: (a) bỏ hẳn ba trường này khỏi lược đồ mô hình: mất thông tin khi quy tắc bỏ sót cách nói lạ,
nhưng giá trị mô hình vẫn có ích để hiện bất đồng cho cán bộ trực; (b) tin mô hình khi độ chắc cao: độ chắc do chính mô hình
tự báo, không kiểm được; (c) chuyển mọi bất đồng vào hàng "Cần người xem": làm đầy hàng ở GĐ0, để GĐ1 cân nhắc cùng F03.

## R-02. Khóa bộ đệm và dấu vân tay lời nhắc

**Quyết định**: khóa = sha256 của `provider | model | PROMPT_VERSION | fingerprint | text`, trong đó `fingerprint` là sha256
rút gọn của `SYSTEM_PROMPT` cộng lược đồ JSON của `LlmFields`. Thêm kiểm thử ghim: một hằng `PROMPT_FINGERPRINT` trong
kiểm thử phải bằng dấu vân tay tính được; ai sửa lời nhắc mà quên nâng `PROMPT_VERSION` sẽ thấy kiểm thử đỏ.

**Lý do**: khóa hiện tại (`backend/src/cuunan/extraction/llm.py:144-146`) chỉ có số phiên bản; sửa lời nhắc mà quên nâng số
thì kết quả cũ vẫn được trả với nhãn `cached` như thể đúng với lời nhắc mới (trái AG7 về trung thực). ADR-0006 đã nêu khóa
gồm phiên bản lời nhắc, đầu vào đã che và mã mô hình. Văn bản đã che dùng hằng `[SĐT]` (`backend/src/cuunan/nlp/normalize.py:131-139`)
nên khóa ổn định giữa các máy.

**Phương án đã cân nhắc**: chỉ dựa vào kỷ luật nâng số phiên bản: dễ quên, không kiểm được; đưa cả mã nguồn `llm.py` vào
khóa: đổi một dòng không liên quan cũng làm mất bộ đệm S1.

## R-03. Bộ đệm bền

**Quyết định**: khi khởi tạo, đọc tệp trong `try`; JSON hỏng thì ghi cảnh báo, giữ bản hỏng ở `<tên>.corrupt` và bắt đầu
rỗng. `get()` bắt `ValidationError` và coi là trượt. `put()` ghi ra tệp tạm cùng thư mục rồi `os.replace` (nguyên tử trên
Windows và Linux).

**Lý do**: `backend/src/cuunan/extraction/llm.py:141-142` gọi `json.loads` không bắt lỗi nên tệp ghi dở làm máy chủ không
khởi động được; `put()` (dòng 154-159) ghi đè cả tệp. Tắt laptop giữa lúc làm nóng là tình huống có thật.

**Phương án đã cân nhắc**: chuyển sang SQLite: thêm thay đổi lớn ngay trước đóng băng mã; định dạng JSON dễ duyệt bằng mắt
khi Vai A rà tệp trước khi đưa vào kho.

## R-04. Mô hình ghim và làm nóng bộ đệm S1

**Quyết định**: mô hình chính `gemma4:e4b`, dự phòng `gemma4:e2b` (ADR-0006); nếu laptop demo không chạy nổi cả hai thì dùng
`qwen3:1.7b` và nói đúng như vậy. Làm nóng bằng `CUUNAN_OLLAMA_MODEL=<mô hình> uv run cuunan-replay --provider ollama` trên
chính laptop demo, sau khi T007 xong (khóa cuối cùng). Ghi tên mô hình, digest (`ollama show <mô hình>` hoặc `ollama list`),
ngày, số mục vào bảng dưới; Vai A duyệt tệp trước khi đưa vào kho.

**Lý do**: khóa chứa tên mô hình nên làm nóng bằng mô hình A rồi chạy với mô hình B thì không trúng tin nào. Máy phát triển
thiếu bộ nhớ nên không làm việc này. Mỗi lời gọi `live` đều ghi bộ đệm (`backend/src/cuunan/extraction/service.py:192`) nên
cờ `--warm-cache` hiện không cần (và không có tác dụng, T047).

| Mục | Giá trị |
|---|---|
| Mô hình | `qwen3:1.7b` (dự phòng cuối của quyết định này; D5), Q4_K_M, 2,0B tham số. Laptop demo chưa chạy `gemma4` |
| Digest | `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`, Ollama 0.40.21 |
| Ngày làm nóng, máy | 11/12/2026, laptop demo (Vai E, PR #62, gộp ở `1914888`) |
| Số mục trong tệp | 77 (77 lời gọi `live`, 0 lỗi, tổng 2 phút 17 giây) [Đã đo: PR #62] |
| Thời gian một tin `live` | 4.912 ms (tin của AC-F07-09) và 1.255 ms (tin có dấu), gửi qua form ngày 11/12/2026, cùng mô hình [Đã đo: `eval/results/2026-12-11-mo-hinh-cuc-bo.md`, bản mã `1914888`]. Khi làm nóng bộ đệm: 2 phút 17 giây cho 77 tin, trung bình khoảng 1,8 giây một tin (tính từ hàng trên) |
| Bàn trực trong lúc mô hình trả lời | Hàng đợi trả lời chậm nhất 10 ms và 3 ms trong lúc hai tin đang xử lý [Đã đo: cùng tệp]. Đây là phép đo gián tiếp qua API, không phải bấm giờ trên màn hình. Tệp không ghi máy nào đã chạy, nên T020 chờ Vai E xác nhận đó là laptop demo hoặc chạy lại |

**Phương án đã cân nhắc**: làm nóng bằng mô hình đám mây: vi phạm điều kiện chỉ dùng mô hình cục bộ cho demo OFFLINE và
không trung thực về mô hình chạy trực tiếp.

## R-05. Đầu ra sai: thử lại, quy tắc, "cần người xem"

**Quyết định**: phương án C (đề xuất ở câu hỏi 1 của spec F03, PR #7). GĐ0: rơi về quy tắc, nhãn `rules`, lỗi vào payload
`EXTRACT` (đã có). GĐ1: thử lại tối đa 2 lần chỉ với lỗi lược đồ và lỗi validator (không thử lại khi máy chủ tắt hoặc quá
thời hạn, để không nhân thời gian chờ); hết lượt thì dùng quy tắc và trả `needs_review=True` kèm lý do và số lần thử.

**Lý do**: `AGENTS.md` mục 4 bất biến 1 yêu cầu thử lại có giới hạn rồi chuyển "Cần người xem"; bỏ tin là trái hiến pháp
nguyên tắc II; kết quả quy tắc vẫn cho sàn P1 của F11 hoạt động.

**Phương án đã cân nhắc**: (A) chỉ vào hàng "Cần người xem", không có phiếu: ca P1 bị trễ; (B) chỉ quy tắc, không báo: mất
dấu lỗi mô hình.

## R-06. Nhà cung cấp tương thích OpenAI, phân loại cục bộ

**Quyết định** (GĐ1): thêm `OpenAICompatibleClient` bằng httpx (`/v1/chat/completions`, `response_format` JSON schema), tạo
chỉ khi `CUUNAN_LLM_SYNTHETIC_ONLY=true`; mặc định tắt. "Cục bộ" xác định theo địa chỉ máy chủ (loopback hoặc dải riêng),
không theo tên nhà cung cấp; mọi nhà cung cấp khác đi đường nước ngoài (OFFLINE không gọi, che, POL-003).

**Lý do**: issue #13 mục 10 dòng F07; `backend/src/cuunan/extraction/service.py:170` hiện chỉ so tên `ollama`, nên một
`CUUNAN_OLLAMA_URL` trỏ ra máy ngoài sẽ được coi là cục bộ.

**Phương án đã cân nhắc**: dùng gói SDK của nhà cung cấp: thêm phụ thuộc, không cần vì httpx đủ.

## R-07. Mốc so sánh phát lại S1 chỉ bằng quy tắc

**Quyết định**: Vai E chạy `uv run cuunan-replay --json` trên máy đủ bộ nhớ ở commit hiện tại và ghi `p1_recall`,
`incident_p1_recall`, số tin theo nhãn nguồn vào bảng dưới (T001). S1 là tập phát triển: số này để kiểm hồi quy, không
trình bày như kết quả.

| Chỉ số | Chỉ quy tắc (T001) | Bộ đệm S1 (sau T010) |
|---|---|---|
| `p1_recall` | 1,0 | 1,0 |
| `incident_p1_recall` | 1,0 | 1,0 |
| Tin `rules` / `cached` / `live` | 77 / 0 / 0 | 0 / 77 / 0 |

[Đã đo: 23/12/2026, commit `f79e2cc` dựng lại ở một bản sao riêng, OFFLINE, `cuunan-replay --provider none --json`; S1 là
tập phát triển. Cột bộ đệm đo cùng ngày ở commit `6815f6e` với `data/cache/llm_cache.json` (`qwen3:1.7b`), khóa bằng
`test_s1_replay_all_cached_offline`.]

**Mô hình nhỏ làm kết quả S1 kém đi so với chỉ dùng quy tắc.** Cùng commit `6815f6e`, OFFLINE, cùng 77 tin:

| Chỉ số | Chỉ quy tắc | Bộ đệm `qwen3:1.7b` |
|---|---|---|
| `urgency_accuracy` | 0,545 | 0,312 |
| `abstained_rate` | 0,169 | 0,390 |
| `p1_precision` | 0,629 | 0,500 |
| `vulnerable_micro` F1 | 0,885 | 0,510 |

[Đã đo: 23/12/2026; S1 là tập phát triển và bộ quy tắc đã được chỉnh trên S1, nên phép so này có lợi cho quy tắc. Cần đo
trên tập giữ riêng trước khi kết luận chung.] Recall P1 bằng nhau. Kịch bản demo (`08-runbook-demo.md`) chạy
`CUUNAN_LLM_PROVIDER=none`. Vai A chọn ngày 24/12/2026: Chung kết cũng chạy chỉ quy tắc, nên `infra/offline/demo.env` đã
đổi sang `none`; mô hình được trình diễn riêng bằng `CUUNAN_LLM_PROVIDER=ollama bash infra/offline/start.sh`.

## R-08. Gọi mô hình ngoài khóa kho sự vụ

**Quyết định** (GĐ1, cùng F03): tách luồng tiếp nhận thành ba đoạn: (1) giữ khóa để lưu tin và che số; (2) nhả khóa, gọi
`ExtractionService.extract` (thuần, không đọc ghi kho); (3) giữ khóa lại để chạy phần còn lại của đồ thị.

**Lý do**: `backend/src/cuunan/service/center.py:214` giữ `self.store.lock` qua cả `intake_graph.invoke` (dòng 238).
`center.queue()` không lấy khóa, nhưng luồng SSE `/api/events` gọi `store.events_since()` (lấy khóa,
`backend/src/cuunan/store/memory.py:45-47`) ngay trong vòng lặp sự kiện (`backend/src/cuunan/api/main.py:295-307`); khi bàn trực
đang mở, vòng lặp sự kiện bị chặn nên mọi yêu cầu tới API đều chờ, kể cả đọc hàng đợi. Các thao tác ghi (`review`,
`decide_plan`, `tick`) cũng chờ khóa. Một lời gọi 20–40 s (mô hình chính trên CPU laptop, ADR-0006) vì vậy làm cả bàn trực
đứng 20–40 s. Ở GĐ0: S1 chạy từ bộ đệm nên chỉ 1–2 tin trực tiếp bị ảnh hưởng; T020 đo thời gian đứng khi diễn tập; không
phát lại cùng lúc với tin trực tiếp. Kiểm thử T039 phải đo luồng sự kiện và một thao tác ghi, không chỉ `center.queue()`
(hàm này không lấy khóa nên sẽ xanh ngay trên mã hiện tại). Spec F03 (PR #7) chưa có tiêu chí về việc này; AC-F07-20 do F07
đặt, phần tách khóa làm cùng chủ F03.

**Phương án đã cân nhắc**: hàng đợi nền cho trích xuất: đổi thứ tự sự kiện của supervisor, để F03 quyết.

## R-09. Tin gõ không dấu, viết tắt, dính chữ và cảnh nguy hiểm kể theo cách lạ (25/12/2026, Claude, Minh chưa rà)

**Vấn đề**: P1 không được mất chỉ vì người dân gõ không dấu hoặc viết tắt. Khi đo thì thấy lỗi lớn hơn: nhiều cảnh nguy hiểm
kể đủ dấu cũng thành P3, vì luật chỉ biết "mắc kẹt", "bị đè", "bị cuốn".

**Quyết định**:

1. `extraction/casual_typing.py`: trước khi dò luật, chữ tắt được viết lại và chữ dính được tách bằng một bộ từ đóng ("cuuvoi",
   "nuoclen"). Cụm có lời kêu cứu mà không tách được theo đúng một cách thì người trực đọc (`R_KEU_CUU`). Tin lưu, địa chỉ
   và bộ gộp trùng vẫn dùng nguyên văn.
2. `extraction/scenes.py`: ba cảnh thành P1 kể cả khi không có từ "kẹt" hay "cuốn trôi": ghe lật có người bám, người bị cột,
   tường, cây đè, người bị nước đưa về cống, đập, chân cầu.
3. Lưới cuối (`half_told`): tin kể ghe chìm, vật nặng đổ, đất vùi hay nước cuốn **và** có người ở đó, mà không cảnh nào khớp, thì
   sang người trực với mã `R_NGUY_HIEM_CHUA_RO`. Lưới này không tự dựng P1 và không bao giờ hạ P1.
4. `eval/robustness.py` phát lại một kịch bản theo bốn cách gõ, liệt kê từng P1 đổi mức, thoát mã 1 nếu có P1 rơi xuống P2, P3 chỉ vì
   cách gõ. Công cụ từ chối tập giữ riêng.

**Lý do**: danh sách cách nói không bao giờ đủ. Mỗi lượt tin mới viết đều lộ thêm câu lọt, nên câu lạ cần một chỗ đến là người trực,
như đã làm với "nguy hiểm tính mạng" (F11 R-15).

**Số đo** (chỉ quy tắc, OFFLINE; "trước" là `b1923219`, "sau" là `7f9bdbf9`; tập phát triển và hiệu chuẩn, nhãn chưa rà, dùng để tìm
lỗi, không dùng làm kết quả):

`python eval/robustness.py --scenario <mã>`:

| Kịch bản | Cách gõ | Tin thật sự đổi | P1 mất trước | P1 mất sau |
|---|---|---|---|---|
| S1 | bỏ dấu; teencode; cả hai | 57; 56; 57 trên 77 | 0; 0; 0 | 0; 0; 0 |
| S1 | tên xã cũ | 1 trên 77 | không đo được | không đo được |
| S3 | bỏ dấu; teencode; cả hai | 92; 89; 92 trên 120 | 1; 0; 1 (S3-0076) | 0; 0; 0 |
| S3 | tên xã cũ | 0 trên 120 | không đo được | không đo được |

`cuunan-replay`, cả hai lần: S1 recall P1 1,0, precision P1 0,667, đúng mức 0,675; S3 1,0, 0,761, 0,725. Không đổi.

`python eval/priority_levels.py` (120 tin của F11, không dùng để chỉnh luật ở đây): đúng mức 95/120 cả hai lần. P1 đúng 27 rồi 28 trên
30, P1 rơi xuống P3 từ 1 còn 0, thêm một P1 và một P2 sang người trực.

`python eval/robustness.py --cases eval/cases/chiu-loi-go.yaml` (115 tin viết trước khi sửa luật, **sau đó dùng để sửa** nên số sau là
lạc quan): P1 đúng 13/53 thành 53/53 khi viết đủ dấu, 12/53 thành 53/53 khi bỏ dấu; đúng mức 67/115 thành 109/115.

**Số gần với thực tế hơn**: 24 tin viết sau khi lưới cuối đã có và chấm ngay lần đầu, chưa sửa gì (bản mã `9386f232`). Trong 12 tin
nguy hiểm, 5 tin ra P1, 1 tin sang người trực, **6 tin vẫn rơi xuống P2, P3**; bản `b1923219` bỏ sót 9 trên 12. 12 tin vô hại đều đúng.
Sáu câu đó nay đã được đọc (`backend/tests/test_scenes_half_told.py`), nhưng câu lạ kế tiếp vẫn có thể lọt.

**Giới hạn**: tin và nhãn do một mô hình viết, không phải tin thật. Cách nói quá xa ("nón trôi mà không thấy người" có trong lưới, còn nhiều câu
khác thì không) vẫn có thể thành P3. "Dép em rớt xuống kênh" vẫn thành P1 do một luật có từ trước. Tin dài 4.000 ký tự viết lặp cố ý
các từ nặng mất 37 đến 75 ms, tùy tải máy, nên có thể vượt mức 50 ms của AC-F06-03; tin 4.000 ký tự của chính kiểm thử đó mất 24 đến 46 ms.

**Phương án đã cân nhắc**: cho mô hình ngôn ngữ đọc lại các tin P3 (không chạy được khi tắt mô hình, và mô hình không được quyết mức);
chuyển mọi tin có từ "ghe", "cây đổ" cho người trực (hàng chờ đầy tin vô hại, người trực bỏ sót tin thật).
