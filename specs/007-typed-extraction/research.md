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
| Đo lại trực tiếp qua API (30/12/2026, máy phát triển) | Máy Intel i7-11850H, 31,7 GB RAM, NVIDIA T1200 4 GB, Windows 11, commit `476823ef`, `uvicorn` `OFFLINE` + `qwen3:1.7b`, bộ đệm rỗng: tin AC-F07-09 biên nhận 23,7 ms, xong toàn luồng 3.948,4 ms (`P1`, `live`), 55 lượt `GET /api/incidents` song song trả trung vị 19,1 ms, tối đa 89,5 ms (0 lỗi); tin có dấu biên nhận 69,4 ms, xong toàn luồng 3.410,6 ms (`P1`, `live`), 47 lượt `GET /api/incidents` song song trả trung vị 20,4 ms, tối đa 142,5 ms (0 lỗi); nhật ký hợp lệ 20/20 dòng. Xác nhận tách trích xuất ngoài khóa kho không làm đứng bàn trực; T020 và T049 vẫn giữ mở cho buổi diễn tập rút mạng vật lý trên laptop thi sân khấu |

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
`CUUNAN_LLM_PROVIDER=none`. Vai A chọn ngày 24/12/2026: Chung kết cũng không bật mô hình ngôn ngữ (từ 25/12 có thêm người đọc thứ hai, R-10), nên `infra/offline/demo.env` đã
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

**Bổ sung 02/01/2027 (`rules-2027.01.02.3`, Claude, Minh chưa rà).** Ba chỗ lọt, thấy khi thử lại các ca ghi ở `docs/minh-bach/the-mo-hinh.md` mục 7.2:

- Một từ bị giữ phím ("nướcccc tới cổ") trước đây chỉ được rút khi nó dính với từ khác, nên mất luôn dấu hiệu nước dâng. Nay rút về từ thường nếu ra đúng một từ của bộ từ đóng về lũ. Bộ từ đó không có từ làm nhẹ tin, nên "an toànnnn", "rúttttt" vẫn để nguyên cho người đọc.
- Độ sâu gõ nửa có dấu nửa không ("nuoc dang tới cổ", "ngap toi cổ") trước đây chỉ ra P2 hoặc sang người trực; nay là P1 như bản gõ đủ dấu. "nuoc tới đầu thôn", "qua miệng cống" vẫn không phải nước sâu.
- Người không tự leo, tự đi được kể theo trật tự "đi không nổi", "leo lên gác không được" trước đây không khớp luật nào (luật cũ chỉ có "không đi được"): "má tui chân yếu, leo không nổi, nước lên" ra P2, "ông bà ở nhà có một mình, chân yếu, nước vô nhà" ra P3. Nay câu đầu là P1, câu sau là P2 và có dấu người già. Xe, ghe, con vật và "bỏ đi không nói gì" không tính (`backend/src/cuunan/extraction/cannot_move.py`).

So mã cũ và mới trên 3.669 tin phát triển (16 bộ ca cùng S1, S3, S5; không mở tập giữ riêng hay các tập kiểm chấm một lần): **một tin đổi mức**, từ chờ người lên P1, đúng nhãn: lời người gọi của S1-0043 kể trong tin thoại (`eval/cases/ban-ghi-cuoc-goi.yaml`, trước đó ghi là lỗi đã biết). Các tập hiện có gần như không có tin kể kiểu này, nên chưa có số nào về tần suất của nó. Kiểm thử: `backend/tests/test_casual_typing.py`, `backend/tests/test_rules_cannot_move.py`.

**Bổ sung lần hai 02/01/2027 (`rules-2027.01.02.4`, Claude, Minh chưa rà).** Thử mỗi câu theo hai trật tự từ thì lộ ra một lỗ hổng chung: "không thoát ra được" là P1 mà "thoát ra không được" chỉ P2, "không ra ngoài được" là P1 mà "ra ngoài không được" là P3. 12 trong 25 cặp câu cho hai mức khác nhau.

- Nay tin được đưa về trật tự "không … được" một lần trước khi các luật đọc (`backend/src/cuunan/extraction/word_order.py`): "ra không được", "thoát không nổi", "không thể thoát ra", "không cách nào ra", "ra không kịp", "hết thở được". Chỉ áp cho chuyện thoát thân, đi viện, liên lạc và thở; chủ ngữ là xe, ghe, con vật thì để nguyên. Mỗi tin tốn thêm khoảng 0,4 ms.
- Thêm các cách kể "nước phủ nóc", "mấp mé mái", "cháu không thấy đâu, nước cuốn", "thở khó lắm", "phải có người cõng", "dậy không nổi".
- Bớt báo động giả do trùng dạng gấp: "nước cuốn chậu cây" (chậu, cháu), "bè cá" (bè, bé), "bờ kè" (bờ, bố), và việc chằng chống nhà ("phủ bạt lên mái", "chất bao cát lên mái").

So trên cùng 3.669 tin phát triển, tính cả lần bổ sung trước: hai tin đổi mức, đều từ chờ người lên P1 (một tin có nhãn và đúng nhãn; một tin không có nhãn, kể cụ bà 70 tuổi một mình, "dậy không nổi"). Trên S1 các chỉ số mức ưu tiên giữ nguyên; độ chính xác của nhóm dễ tổn thương giảm từ 0,908 xuống 0,896 vì S1-0030 ("ông già 81 tuổi đi không nổi") nay có thêm dấu không tự di chuyển, trong khi nhãn chỉ ghi người già. Giữ cách đọc mới vì dấu này quyết định việc cử người khiêng. Kiểm thử: `backend/tests/test_word_order.py`, `backend/tests/test_rules_cannot_move.py`, `backend/tests/test_rules_swept_and_roof.py`; các câu trong đó do Claude viết cùng lúc với luật nên không đo được độ chính xác trên tin thật.

**Cách gõ không đổi nghĩa thì mức không được đổi.** Từ lỗ hổng trật tự từ, đội viết lại mọi tin phát triển theo 11 thói quen nhắn tin rồi so mức của tin với chính nó lúc chưa viết lại (`eval/robustness.py --habits`, 24 tệp ca, 3.426 tin, chỉ quy tắc). Trước và sau khi sửa:

| Thói quen | Tin P1 rơi xuống P2, P3: trước → sau | Tin không P1 bị đẩy lên P1: trước → sau |
|---|---|---|
| Gạch ngang thay dấu câu | 52 → 1 (trên 1.553) | 19 → 1 (trên 1.400) |
| Địa chỉ có dấu đứng trước lời không dấu | 94 → 39 (trên 1.918) | 59 → 58 (trên 1.508) |
| Thêm lời cảm ơn viết liền | 17 → 1 (trên 1.918) | 14 → 5 (trên 1.508) |
| "Chẳng" thay "không" | 13 → 2 (trên 488) | 7 → 0 (trên 376) |
| Thêm lời chào | 10 → 1 (trên 1.918) | 7 → 6 (trên 1.508) |
| Thêm biểu tượng | 6 → 0 (trên 1.918) | 3 → 0 (trên 1.508) |
| Thêm số điện thoại viết liền | 4 → 1 (trên 1.918) | 0 → 0 (trên 1.508) |
| Xuống dòng thay dấu câu | 3 → 1 (trên 1.555) | 12 → 0 (trên 1.405) |
| Bỏ hết dấu câu, chữ thường | 69 → 54 (trên 1.755) | 25 → 25 (trên 1.461) |

- `backend/src/cuunan/extraction/chat_layout.py` đưa dấu ngắt kiểu nhắn tin về dấu câu thường, đọc "chẳng" như "không", và xét "gõ có dấu hay không" theo từng vế thay vì cả tin. 39 tin còn rơi ở dòng địa chỉ có dấu là những tin đã rơi khi gõ không dấu.
- Tin dài không có dấu câu nào được đọc thêm một lượt với dấu ngắt đoán. Lượt này không tự xếp P1, chỉ chuyển người trực: thử cho nó tự xếp thì 1.062 tin thường có thêm 8 tin lên P1 sai.
- Còn yếu: 54 trên 1.755 tin P1 (3,1%) rơi khi viết liền không dấu câu, phần lớn là tin hết thuốc; 39 trên 1.918 (2,0%) rơi khi gõ không dấu.
- Thời gian đọc: bản đầu chậm hơn 23% (chuỗi 4.000 ký tự từ 34 lên 42 ms) và làm đỏ ca 50 ms mỗi tin (AC-F06-03) trên CI. Đã sửa bằng cách gấp dấu một lần cho mỗi vế và kiểm đầu từ trước các điều kiện lùi: còn 34,5 ms, kết quả đọc giống hệt ở 9.707 lượt so sánh. Hạn 50 ms giữ nguyên.
- Đây là tập phát triển và các phép viết lại do máy làm, nên số này chỉ để tìm lỗi, không phải kết quả đánh giá. Kiểm thử: `backend/tests/test_same_meaning.py`, `backend/tests/test_robustness.py`.

## R-10. Ca cấp cứu kể bằng lời thường ngày và người đọc thứ hai (25/12/2026, Claude, Minh chưa rà)

**Vấn đề**: người dân ít khi viết "cấp cứu". Họ viết "bố em méo miệng, tay phải nhấc không lên", "vợ em vỡ ối rồi". Với 58 câu như vậy, bản
`dce46987` xếp phần lớn vào P3. Khi soát còn thấy một lỗi nặng hơn: dạng bỏ dấu của "nằm ngoài sân" và "năm ngoái" trùng nhau ("nam ngoai"), nên
"Ông cụ nằm ngoài sân bất tỉnh" bị đọc thành chuyện năm ngoái và không được tính là cấp cứu.

**Quyết định, phần quy tắc** (T052, `rules-2026.12.25.2`):

1. `extraction/settled.py` cắt tin thành vế và bỏ các vế không nói về người đang nguy lúc này: chuyện năm trước, người đã khỏi, lời dặn phòng tránh,
   xin tài liệu, con vật, máy móc, nói đùa, chuyện trong phim. Một người đã khỏi không che người khác còn nguy trong cùng tin.
2. `extraction/medical.py` có hai tầng. Dấu hiệu rõ (đột quỵ, sốc phản vệ, rắn cắn, chuyển dạ, ngạt, bỏng, tự hại, máy thở mất điện) đủ thành
   P1. Dấu hiệu nặng nhưng một mình chưa đủ (nói lẫn, tái mét, thở rít) thì đếm số **loại** khác nhau: hai loại trở lên, hoặc một loại kèm
   hoàn cảnh nguy hiểm, là P1; chỉ một loại thì người trực đọc.
3. `extraction/in_danger.py` đọc người dưới nước, xe trong nước có người, người bị vùi, tiếng kêu không rõ từ đâu, cháy có người và cháy chưa rõ có người.
4. Bộ lọc sơ bộ chỉ để chạy nhanh. Kiểm thử tự sinh chuỗi từ chính từng mẫu và đòi mọi chuỗi phải lọt qua bộ lọc đứng trước nó; cách này đã bắt được bộ lọc
   giấu "thắt ngực", "xuất huyết não", "lũ cuốn nhà".

**Quyết định, phần người đọc thứ hai** (T053): mỗi lần đưa cho người viết mới, quy tắc vẫn sót một phần, vì danh sách từ không bao giờ đủ. Nên thêm một bộ đọc
**sai theo kiểu khác**: hồi quy logistic trên n-gram ký tự và từ đã băm (65.536 ô, khoảng 25.000 ô khác 0, 118 KB), chỉ dùng numpy, chạy tại chỗ. Nó không
được quyết mức. Việc duy nhất: khi quy tắc nói P3 mà nó nghi có người đang nguy thì tin sang người trực, mã `R_NGUOI_DOC_THU_HAI`. Bất biến 2 và 4 giữ
nguyên. Mặc định trong mã là tắt (`CUUNAN_SECOND_READER=false`). Vai A quyết ngày 25/12/2026: bật ở Chung kết (`infra/offline/demo.env`) và nói rõ đây là
thống kê học máy, không phải quy tắc.

**Số đo trên người viết mới** (`eval/cases/doc-cap-cuu-kiem.yaml`: 240 tin, hai mô hình AI khác nhau viết theo 12 kiểu người viết, không được xem luật; mã commit ở
`941ee0b5` trước khi chấm; chấm đúng một lần, chưa ai đọc nội dung để sửa luật). "Bỏ sót" là ca cấp cứu ra P2 hoặc P3; khoảng tin cậy Wilson 95%:

| Bản | Bỏ sót trên 120 ca cấp cứu | Vô hại (80) ra P1 | Vô hại sang người trực | Mơ hồ (40) còn ở P2, P3 |
|---|---|---|---|---|
| Khung `dce46987` | 44 (36,7%; 28,6–45,6) | 25 | 17 | 35 |
| Quy tắc mới | 23 (19,2%; 13,1–27,1) | 17 | 26 | 28 |
| Quy tắc mới và người đọc thứ hai | 10 (8,3%; 4,6–14,7) | 17 | 27 | 18 |

So từng cặp trên 120 ca cấp cứu (McNemar chính xác): quy tắc mới cứu 23 ca và làm hỏng 2 ca (p = 0,00002); người đọc thứ hai cứu thêm 13 ca, không làm hỏng ca nào
(p = 0,0002), đổi lại 1 tin vô hại và 10 tin mơ hồ vào hàng chờ. Trong 10 ca còn sót, 8 ca ở P2.

Ba lượt viết trước đó cũng chấm một lần khi còn mới, rồi thành tập phát triển (`eval/cases/doc-cap-cuu.yaml`): quy tắc bắt đúng P1 từ 40 lên 51 trên 70, từ 66 lên 77 trên 90, từ
64 lên 69 trên 90. Trên tập phát triển hiện nay: 249 trên 250 ca ra P1, 0 trên 170 tin vô hại ra P1; số này lạc quan vì luật đã sửa theo chính các tin đó.

**Tải thêm cho người trực** trên S1 và S3 (197 tin, từng tin đọc riêng): quy tắc mới đưa thêm 3 tin sang người trực (27 thành 30), số P1 bắt được không đổi (51 trên 57).
Nếu bật, người đọc thứ hai đưa thêm 8 trong 53 tin P3, trong đó 3 tin nhãn P1 hoặc P2.

**Cách chọn cấu hình** (trước khi chấm tập kiểm): kiểm chứng chéo theo lượt người viết trên 420 tin phát triển, học hai lượt chấm lượt thứ ba: AUC 0,982; ở ngưỡng 0,6
nghi đúng 239 trên 250 ca cấp cứu và nghi nhầm 16 trên 170 tin vô hại. Thêm S1, S3 vào tập học làm kém đi (AUC 0,968), nên không thêm.

**Giới hạn**: tin và nhãn đều do AI viết, chưa có người chuyên môn rà. Người đọc thứ hai học từ tin của cùng một họ mô hình nên số đo với người thật chắc chắn thấp hơn.
Quy tắc vẫn đưa 17 trên 80 tin vô hại lên P1. Điểm nghi không phải xác suất đã hiệu chuẩn nên không hiện ra màn hình.

**Phương án đã cân nhắc**: để người đọc thứ hai soát cả tin P2 (thêm 30 trên 106 tin của S1, S3 vào hàng chờ, quá nhiều); cho nó nâng thẳng lên P1 (trái bất biến 2); dùng mô hình
ngôn ngữ (cần máy khỏe hoặc mạng, chậm, khó lặp lại đúng kết quả). Ý tưởng hai người đọc độc lập, bất đồng thì chuyển người, lấy từ cách đọc phim X-quang tuyến vú hai người và từ
"học cách từ chối" trong phân loại; ở đây một bên là luật đọc được, một bên là thống kê.

## R-11. Đếm người kể theo quan hệ (T054, 25/12/2026)

**Vì sao**: bộ đề xuất đội giữ chỗ trên xuồng theo số người; chưa rõ thì giữ một chỗ. Quy tắc cũ chỉ đọc "N người", nên "8 sinh viên trên
gác" hay "3 mẹ con" đều thành chưa rõ.

**Quyết định**: đọc số đứng trước nhóm quan hệ ("mẹ con", "ông bà", "vợ chồng", "chị em") và "đứa", "sinh viên"; cộng nhóm nối bằng "với", "và",
"cùng" khi nhóm sau cũng nói số. "4 người với bé 9 tháng" giữ là 4, vì có thể đã tính bé. "Nhà có 2 cháu nhỏ" để trống, vì chưa nói mấy
người lớn: một con số thiếu mà trông như đủ thì hại hơn chữ "chưa rõ". Chữ số viết không dấu mà có nghĩa khác ("bon", "sau", "nam") không
được nhận.

**Số đo trên các bộ dùng để viết luật** (không phải số giữ riêng), tin có nhãn số người:

| Bộ | Đúng, trước → sau | Để trống | Đọc thiếu | Đọc thừa | F1 trường số người |
|---|---|---|---|---|---|
| S1 (64 tin) | 39 → 45 | 25 → 17 | 0 → 2 | 0 → 0 | 0,757 → 0,811 |
| S3 (99 tin) | 56 → 72 | 42 → 27 | 1 → 0 | 0 → 0 | 0,718 → 0,842 |
| S5 (18 tin) | 10 → 16 | 8 → 2 | 0 → 0 | 0 → 0 | 0,714 → 0,941 |

Hai tin đọc thiếu ở S1 là cùng một nhà: "hai ông bà" được đếm, người em trai ở cùng nhà kể ở câu sau thì không. Không sự vụ nào của ba bộ đổi
mức ưu tiên.

## R-12. Đọc tin hết thuốc (T055, 25 đến 30/12/2026, Claude, Minh chưa rà)

**Vấn đề**: "má em hết insulin từ hôm qua" là ca cấp cứu, "nhà hết thuốc cảm" thì không. Bản `rules-2026.12.25.3` không phân biệt hai loại, và đọc theo từ khóa
nên bỏ sót người kể bằng hình ảnh ("còn cái vỏ không", "bấm không ra hơi nữa").

**Quy ước mức** (Vai A quyết ngày 25/12 và 30/12/2026): P1 khi thứ hết là thuốc sống còn (insulin, thuốc tim, chống đông, động kinh, xịt hen, chống thải ghép, ôxy, chạy thận,
lọc bụng) hoặc người bệnh đang có triệu chứng; thuốc mơ hồ mà nghe nặng (suy thận, thuốc chích tiểu đường) cũng P1; còn lại P2. Để quên ở nhà mà còn quay lại lấy được
là P2. Không chắc thứ gì đã mất thì người trực đọc.

**Cách làm**: `extraction/drugs.py` đổi tên thuốc, bệnh và cách gọi thường ngày thành nhãn loại thuốc. `extraction/medicine.py` đọc từng vế: hết, sắp hết, bỏ quên, đã có lại, rồi mới xét ai
đang cần. `extraction/settled.py` bỏ trước các vế không nói về người đang cần (chuyện cũ, con vật, nói ví von, "tưởng mất, ai dè còn").

**Số đo trên người viết mới**. Bốn tập, mỗi tập 270 tin, do ba người viết AI khác nhau viết mà không được xem luật, hai người khác gán nhãn độc lập; mã commit trước khi chấm, mỗi bản
chấm đúng một lần. "Rơi thấp" là ca cấp cứu ra P2 hoặc P3. Khoảng tin cậy Wilson 95%.

Tập thứ hai (105 cấp cứu, 67 cần thuốc trong vài giờ, 98 không có nhu cầu; bản mới ở `6c3ba0ac`, `rules-2026.12.30.2`):

| | Bản cũ `rules-2026.12.25.3` | Bản mới, chỉ quy tắc | Bản mới và người đọc thứ hai |
|---|---|---|---|
| Cấp cứu ra P1 | 57 (44,8–63,5%) | 84 (71,4–86,5%) | 84 |
| Cấp cứu rơi thấp | 39 (28,5–46,7%) | 17 (10,4–24,4%) | 10 (5,3–16,6%) |
| Cấp cứu sang người trực | 9 | 4 | 11 |
| Không có nhu cầu mà ra P1 | 13 | 11 | 11 |
| Không có nhu cầu mà sang người trực | 5 | 5 | 12 |
| Mức P2 mà rơi P3 | 30 | 17 | 14 |

So từng cặp trên 105 ca cấp cứu (McNemar chính xác): quy tắc mới cứu 22 ca, không làm hỏng ca nào (p = 4,8 × 10⁻⁷); người đọc thứ hai cứu thêm 7 ca, không làm hỏng ca nào
(p = 0,016). Trong 17 ca rơi thấp có 12 ca do một người viết kiểu trẻ em và cụ già.

Tập thứ nhất (100 cấp cứu; bản mới ở `67d3c9ac`): ra P1 từ 61 lên 76, rơi thấp từ 33 xuống 22, tin không có nhu cầu mà ra P1 từ 14 xuống 12 trên 97. Phải khai: 25 tin đầu của tập này đã
bị nhìn thấy trước khi chốt luật. Trên 90 ca cấp cứu của phần chưa nhìn thấy: từ 56 lên 69.

**Lỗi nặng tìm ra khi soát: luật bỏ qua nuốt ca thật.** Các luật ở `settled.py` bỏ vế kể chuyện cũ, đùa, hỏi kiến thức, thú nuôi, đã khỏi. Ngày 31/12/2026 ba lượt soát độc lập đọc luật rồi cố ý
viết 607 tin cấp cứu để luật sai: nhiều tin bị bỏ qua trong im lặng, có cả lỗi đã nằm sẵn trong khung ("con em trôi mất rồi"; báo cáo nhiều hộ kiểu "số nhà 15 ông Khiết co giật, số nhà 19 ông Lý khỏe"
mất luôn ca ở nhà 15). Cách sửa: mỗi vế bị bỏ phải nêu lý do chắc hay yếu (`_Why`); bỏ vì lý do yếu mà vế đó kể một người cụ thể có dấu hiệu nặng thì tin sang người trực (`doubtful`); người khỏe ở nhà này không
xóa người nguy ở nhà kia. 607 tin nằm ở `eval/cases/bo-qua.yaml`: 563 tin ra P1, 37 sang người trực, 7 tin vẫn bị đọc thấp.

**Hai tập mới sau lần sửa này**, cùng cách làm: 270 tin, ba người viết mới, commit luật trước, chấm đúng một lần, chấm xong mới đọc.

| | Tập thứ ba: 113 cấp cứu, 57 mức P2, 100 vô hại | Tập thứ tư: 112 cấp cứu, 61 mức P2, 97 vô hại |
|---|---|---|
| Bản luật được chấm | `rules-2026.12.31.1` (`88eeea49`) | `rules-2026.12.31.2` (`a820b8ed`) |
| Cấp cứu ra P1, bản cũ `rules-2026.12.25.3` | 70 (52,7–70,4%) | 74 (56,9–74,2%) |
| Cấp cứu ra P1, bản mới | 97 (78,2–91,1%) | 98 (80,1–92,4%) |
| Cấp cứu rơi P2 hoặc P3, bản cũ | 35 | 34 (22,6–39,4%) |
| Cấp cứu rơi P2 hoặc P3, bản mới | 9 (4,2–14,4%) | 11 (5,6–16,7%) |
| Như trên, thêm người đọc thứ hai | 9 | 8 (3,7–13,5%) |
| Vô hại mà ra P1, bản cũ → bản mới | 26 → 23 | 22 → 18 (12,1–27,4%) |
| Vô hại mà sang người trực, bản cũ → bản mới | 15 → 14 | 10 → 8 |

So từng cặp với bản cũ: tập thứ ba cứu 27 ca, làm hỏng 1 (p = 2,2 × 10⁻⁷); tập thứ tư cứu 23, không làm hỏng ca nào (p = 2,4 × 10⁻⁷). Người đọc thứ hai không thêm được gì có ý nghĩa thống kê ở hai tập này (0 và 3 ca).

**Số công bố là cột tập thứ tư.** Sau khi đọc các tin sai của nó, luật được sửa một lần cuối thành `rules-2026.12.31.3` (uống thuốc cỏ, ngạt khí máy phát, máy ôxy chập, báo cáo nhiều hộ). Bản cuối chưa được chấm trên
người viết mới nào. Cả bốn tập nằm trong `eval/cases/het-thuoc.yaml` (1.950 tin): 892 trên 894 ca cấp cứu ra P1, 2 ca sang người trực, 25 trên 1.056 tin còn lại bị đẩy lên P1; đây là số phát triển, lạc quan, không dùng để kết luận.

**Không học lại người đọc thứ hai** với tin thuốc. Kiểm chứng chéo theo lượt người viết: thêm tin thuốc làm AUC trên ba lượt tin cấp cứu giảm (0,994 còn 0,983; 0,978 còn 0,941; 0,980 còn
0,972), dù trên tin thuốc thì tăng (0,771 lên 0,857; 0,868 lên 0,947). Quy tắc đã lo phần thuốc, nên giữ người đọc thứ hai ở chỗ nó mạnh.

**Giới hạn**:

- Báo động giả còn cao: khoảng một phần năm tin vô hại viết cho giống cấp cứu vẫn ra P1 (thú nuôi ốm, phim, lời mời dự lớp sơ cứu). Tin vô hại thường ngày không như vậy; tập này cố ý chọn tin khó.
- Tin và nhãn đều do AI viết, chưa có người chuyên môn y rà. Hai người gán nhãn giống nhau cả 270 tin của tập thứ hai, thứ ba và thứ tư vì cùng một họ mô hình; đó không phải độ đồng thuận giữa người với người.
- Ngày 25/12, lúc tìm trong thư mục ca, người viết luật lỡ thấy một dòng của `doc-cap-cuu-kiem.yaml` và hai dòng của `cap-ho-kiem.yaml`. Không luật nào viết theo ba dòng đó.
- Danh sách thuốc sống còn chưa được bác sĩ duyệt. Suy thượng thận, nhược cơ, máu khó đông khi chưa có triệu chứng đang là P2; thuốc tim gọi bằng tên thương mại chỉ là P1 khi tin nói bệnh tim.
