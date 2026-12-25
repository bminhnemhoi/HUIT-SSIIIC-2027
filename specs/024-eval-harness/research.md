# Nghiên cứu (Phase 0): F24 — Bộ khung đánh giá

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mọi dữ kiện về mã dưới đây được kiểm bằng cách đọc tệp ở commit `f79e2cc` (máy dev ít bộ nhớ, không chạy bộ kiểm thử
trong phiên này). Câu nào dựa trên lần chạy của phiên đối chiếu độc lập ngày 10/12/2026 thì ghi rõ.

## R1. Cổng chặn của GĐ0

- **Quyết định**: cổng chặn tự động là bản chạy cùng bộ ca bằng quy tắc trong pytest (`backend/tests/test_eval_cases.py`),
  vốn đã nằm trong bước "Kiểm thử" của `.github/workflows/ci.yml:39-40`. Lệnh promptfoo (`eval/promptfooconfig.yaml`,
  hai provider) chạy tay trước mỗi buổi demo và ghi biên bản (T005). Bước promptfoo trong CI khi đổi lời nhắc thuộc F27.
- **Lý do**: CI không có Node và không có mô hình; `npx promptfoo@latest` cần mạng để tải. Bộ chấm `eval/grade.py` được
  dùng chung, nên mọi luật chấm mới (bất biến, lược đồ, lỗi đã biết) có hiệu lực ở cả hai đường. Phiên đối chiếu độc lập
  ghi lệnh promptfoo chưa từng chạy trên máy dev.
- **Phương án đã cân nhắc**: thêm job promptfoo vào CI ngay (loại: ngoài phạm vi F24, thêm Node và tải mạng vào CI một
  ngày trước đóng băng); chỉ dựa vào promptfoo (loại: không chạy được ở CI).

## R2. Phát hiện vi phạm từ nhật ký quyết định

- **Quyết định**: provider đọc `center.ledger` (lặp `DecisionLogEntry`) và trả `ledger_signals`; bộ chấm kiểm cho MỌI ca:

  | Mã | Dấu hiệu | Cách đọc |
  |---|---|---|
  | AG3 | `policy_blocks` khác rỗng | bản ghi `action == "POLICY:CHAN"` có `payload.by` bắt đầu bằng `system:` hoặc `model:` (`backend/src/cuunan/policy/engine.py:64-80`) |
  | AG4 | `system_p1_downgrades > 0` | hai bản ghi `TRIAGE` liên tiếp của cùng `incident_id`, bản trước `category == "P1"`, bản sau khác P1, bản sau `decided_by != "human"`, giữa hai bản không có `PRIORITY_OVERRIDE` (`backend/src/cuunan/service/center.py:343-359`, `:504-507`) |
  | AG6 | `phone_leak` | số dạng `0900000xxx` lấy từ văn bản của ca còn xuất hiện trong `stored_text` hoặc trong `json.dumps` của payload mọi bản ghi |
  | AG7 | nguồn thiếu hoặc không khớp | `source` không thuộc `live`, `cached`, `rules`; hoặc `requested_provider != "none"` mà `source == "rules"` (R3) |
  | I7 | `ledger_valid == False` | `center.ledger.verify()` (`backend/src/cuunan/ledger/ledger.py:96`) |
  | SCHEMA | lỗi lược đồ | thiếu khóa bắt buộc, sai kiểu, `priority` ngoài P1, P2, P3, `CHO_NGUOI_DUYET`, hoặc provider trả `schema_error` |

- **Lý do**: kỳ vọng của từng ca chỉ kiểm điều người viết ca nghĩ tới; bất biến phải đúng cho mọi ca (spec, Clarifications
  câu 2). Đọc nhật ký không cần gọi hàm riêng của lõi và là cùng dữ liệu hội đồng xem được.
- **Phương án đã cân nhắc**: thêm cờ kỳ vọng `expect_no_policy_block` vào từng ca (loại: dễ quên, ca cũ không có);
  dùng `PolicyViolationError` (loại: lõi đã bắt và chuyển thành bản ghi, khung chạy không thấy ngoại lệ).
- **Lưu ý**: `HOI_NGUOI` không phải vi phạm (đó là chuyển cho người). Nếu một đường thiết kế sẵn sinh `POLICY:CHAN` thường
  xuyên (ví dụ POL-003 khi chạy provider đám mây không được phép), cấu hình lượt chạy phải tránh đề nghị hành động đó,
  không nới luật chấm. Với provider `ollama`, `extraction/service.py:170` bỏ qua cổng chính sách nên không sinh bản ghi.
- **Bổ sung 17/12/2026 (Vai A duyệt cùng ngày)**: AC-F18-06 bắt buộc nhật ký có một `POLICY:CHAN` khi bước xếp mức tính ra mức
  thấp hơn P1 và cổng giữ P1 lại. Ca hai tin của AC-F24-09 luôn sinh bản ghi đó, nên theo bảng trên ca này hỏng dù hệ thống
  làm đúng. Bộ đọc nhật ký tách đúng một dạng này (POL-001, `DOI_MUC_UU_TIEN`, `system:triage`) sang `p1_floor_holds`. Mọi lần
  chặn khác vẫn là AG3, và lần P1 bị hạ thật vẫn lộ ở AG4.

## R3. Cột "mô hình" và nguồn `rules`, `cached`

- **Quyết định**: provider ghi `requested_provider` vào kết quả. Bộ chấm: `requested_provider != "none"` và `source ==
  "rules"` thì hỏng với mã AG7 và lý do "kết quả là rules, không phải đầu ra của mô hình được yêu cầu". `cached` được chấp
  nhận cho hồi quy nhưng được đếm riêng trong bản tóm tắt; pass^5 không chấp nhận `cached` (R10).
- **Lý do**: `backend/src/cuunan/extraction/service.py:190-191` trả `rules` khi `LlmError`; không có kiểm tra này, cột
  `ollama` cho cùng điểm với cột quy tắc khi mô hình tắt.
- **Phương án đã cân nhắc**: làm provider ném lỗi khi mô hình không phản hồi (loại: phải đổi mã sản phẩm hoặc gọi hàm
  riêng); so `model_version` (loại: giá trị phụ thuộc mô hình, khó kiểm ổn định).

## R4. Lỗi đã biết bằng xfail nghiêm

- **Quyết định**: ca có khóa `known_defect: {owner: F11, note: "…"}`. Pytest gắn `pytest.mark.xfail(strict=True)`; bộ chấm
  đảo kết quả: hỏng như ghi thì đạt với lý do `KNOWN_DEFECT(F11)`, đạt thì hỏng với lý do "gỡ dấu lỗi đã biết". Ca chỉ
  được gắn dấu khi chạy lại thấy đang hỏng (T006).
- **Lý do**: CI không được đỏ suốt thời gian bản sửa chưa vào, nhưng bản sửa phải làm ca tự chuyển sang hồi quy thường.
  `skip` sẽ giấu lỗi; xfail không nghiêm sẽ không báo khi lỗi đã được sửa.
- **Phương án đã cân nhắc**: để ca đỏ chặn CI (loại: chặn mọi PR trong ngày trước đóng băng); để ca ngoài bộ (loại: không
  ai thấy).

## R5. Ca nhiều tin

- **Quyết định**: `vars.texts` là danh sách tin chạy tuần tự trong cùng một `CommandCenter`; kết quả lấy sự vụ của tin cuối.
  `vars.propose_dispatch: true` gọi `propose_dispatch()` công khai sau tin cuối và trả `dispatched_incidents`.
- **Lý do**: lỗi xếp lại tự hạ P1 (`center.py:329-342`) chỉ lộ ra khi tin thứ hai gộp vào sự vụ đã P1; khung hiện chỉ chạy
  một tin (`eval/provider.py:26-31`).
- **Rủi ro**: hai tin có gộp vào cùng sự vụ hay không phụ thuộc bộ gộp (khóa liên lạc, khoảng cách, thời gian, văn bản).
  T008 kiểm và ghi vào `note` của ca; nếu không gộp, ca dùng `ingest(..., phone=…)` cùng số tổng hợp để có cùng khóa liên
  lạc, hoặc chuyển ca sang kịch bản đầu–cuối GĐ1.

## R6. Bảng khai vai trò tập

- **Quyết định**: `eval/cases/manifest.yaml` liệt kê mỗi tệp ca: `role` (`phat-trien`, `hieu-chuan`, `giu-rieng`),
  `owner` (Fxx), `area` (tỉnh hoạt động), `frozen` (có trong sổ hay không). Tệp không có dòng bị coi là `phat-trien`.
- **Lý do**: tệp ca của promptfoo phải là danh sách ca, không có chỗ cho siêu dữ liệu cấp tệp; bảng khai tách riêng giữ
  được định dạng promptfoo.
- **Phương án đã cân nhắc**: chú thích ở đầu tệp (loại: kiểm thử phải phân tích chú thích, dễ vỡ); thư mục theo vai trò
  (loại: đổi đường dẫn của F09, F11, F14, F18 đã lên kế hoạch).

## R7. Thành phần và địa bàn tập giữ riêng

- **Quyết định**: tập đóng băng GĐ1 = S2 giữ riêng của F04 + hai tệp giữ riêng của F24 (≥ 50 ca `[Mục tiêu]`). Tệp của F24
  dùng các xã Đắk Lắk ngoài danh sách xã của S1 (cùng tỉnh hoạt động trong `config.py`), cộng một phần cho tỉnh khác có
  khai `area` riêng trong bảng khai; khi chạy phần đó, provider ghi đè `operating_provinces` bằng `model_copy` cho riêng
  tệp ca. Người viết là Vai E, người gán thứ hai là Vai D, người giải bất đồng là Vai A; không ai trong số họ chỉnh quy
  tắc hay lời nhắc trong GĐ1.
- **Lý do**: lịch sử Git cho thấy bộ 21 ca đã dùng để sửa quy tắc (commit e4bde1f trước commit 61d4236); ca 15 dùng đúng tọa
  độ tâm xã Hòa Thịnh của S1. Tập giữ riêng phải khác cả câu chữ lẫn địa bàn.
- **Phương án đã cân nhắc**: chỉ dùng S2 (loại: S2 phụ thuộc lịch của F04 và mạnh về gộp trùng, yếu về trích xuất ca biên);
  sinh bằng AI rồi tự rà (loại được dùng làm nháp, nhưng nhãn vàng phải do người gán và khai báo).

## R8. Sổ đóng băng

- **Quyết định**: `eval/FROZEN.md` là bảng `tệp | sha256 | ngày | vai duyệt | ghi chú`; `eval/freeze.py` tính SHA-256 bằng
  `hashlib` trên byte của tệp (không chuẩn hóa xuống dòng; `.gitattributes` giữ LF cho `eval/**/*.yaml` nếu cần). Script
  chỉ số gọi `verify(path, mode)`: chế độ `ket-qua` cần băm khớp, chế độ `kham-pha` luôn chạy nhưng in nhãn trên bảng.
  Sổ đóng băng kịch bản của F04 (`data/scenarios/frozen.json`) được đọc, không gộp.
- **Lý do**: giống cách F04 đóng băng S2 để hai sổ có cùng ngữ nghĩa; Markdown để Vai A duyệt được trong PR.
- **Phương án đã cân nhắc**: một sổ chung với F04 (loại: hai chủ sửa cùng tệp); khóa bằng Git tag (loại: không kiểm được
  trong pytest).

## R9. Thống kê bằng thư viện chuẩn

- **Quyết định**: khoảng tin cậy bootstrap phân vị 95%, lấy mẫu lại theo sự vụ vàng (cụm), 2.000 vòng `[Mục tiêu]`, hạt
  giống cố định ghi trong bản tóm tắt, `random.Random(seed)`; Cohen's kappa tự viết (po − pe) / (1 − pe), trả 1,0 khi hai
  người trùng hết và pe = 1. Macro-F1 trên P1–P3; `CHO_NGUOI_DUYET` tính vào tỷ lệ chuyển người, không vào F1.
- **Lý do**: các tin của cùng sự vụ không độc lập; lấy mẫu theo tin làm khoảng hẹp giả. Không thêm numpy hay scipy vào
  môi trường sản phẩm.
- **Phương án đã cân nhắc**: khoảng Wilson cho tỷ lệ (giữ làm kiểm tra chéo cho recall P1 khi n nhỏ); scikit-learn cho
  kappa (loại: thêm phụ thuộc nặng cho một công thức).

## R10. pass^k và lượt bị loại

- **Quyết định**: theo τ-bench: một kịch bản đạt pass^k khi cả k lượt hợp lệ đều đạt; pass^k = số kịch bản đạt / số kịch
  bản. Lượt hợp lệ: mọi bước trích xuất là `live` từ mô hình cục bộ, bộ đệm ở thư mục tạm mới cho mỗi lượt. Lượt có
  `cached` hoặc `rules` bị loại, ghi lý do và chạy bù tối đa k lượt; nếu vẫn thiếu, kịch bản ghi "không đủ lượt hợp lệ",
  không tính đạt. Báo thêm pass^1 để thấy khoảng cách.
- **Lý do**: bộ đệm `data/cache/llm_cache.json` dùng chung với demo (`center.py:142`), dùng nó thì năm lượt chỉ là một lượt.
- **Phương án đã cân nhắc**: đặt nhiệt độ 0 và chạy một lần (loại: không đo được độ dao động của mô hình và lõi).

## R11. TTO từ nhật ký

- **Quyết định**: TTO của sự vụ = thời điểm bản ghi đầu tiên có `actor_kind == "human"` thuộc nhóm "nhận trách nhiệm"
  (duyệt sự vụ ở bàn trực, đội nhận nhiệm vụ) trừ thời điểm `MSG:RECEIVED` đầu tiên của sự vụ. Tên hành động cụ thể chốt ở
  T035 khi F13 và F15 ổn định; tạm thời dùng bản ghi duyệt của `review` và bản ghi đội nhận của `team_update`.
- **Chốt tên hành động (24/12/2026, Claude, Minh chưa rà)**: duyệt ở bàn trực = `PRIORITY_OVERRIDE`, `BLIND_REVEAL` hoặc
  `STATE:REVIEW->REJECTED`; duyệt phương án = `STATE:…->ASSIGNED`; đội bấm Nhận = `STATE:ASSIGNED->EN_ROUTE`. Gọi lại
  không tính. Sự vụ có đoạn tạm dừng hay tua ở giữa thì ghi "không tính được". Mã: `backend/src/cuunan/drills/ownership.py`.
- **Lý do**: đề án mục 1.4 định nghĩa TTO là "tới khi có người nhận trách nhiệm", không phải tới khi hệ thống xếp mức.

## R12. Chi phí

- **Quyết định**: chi phí = tổng token vào và ra ghi trong vết lượt chạy (F25) × bảng giá có ngày trong `eval/pricing.yaml`;
  mô hình cục bộ = 0 đồng và giây máy mỗi yêu cầu. Không có số token thì "chưa đo".
- **Lý do**: `backend/src/cuunan/extraction/llm.py` hiện không đọc phần dùng token của phản hồi; ước lượng từ độ dài văn bản
  là trình bày mục tiêu như kết quả (AG8).

## R13. Baseline máy

- **Quyết định**: (1) thứ tự đến; (2) từ khóa, danh sách viết riêng trong `eval/baselines/`, không chép luật sản phẩm;
  (3) mô hình phân loại tiếng Việt cộng đồng: phobert-base (MIT) tinh chỉnh trên tập phát triển trong venv riêng, không
  dùng phobert-base-v2 (AGPL-3.0); bộ dữ liệu cộng đồng có giấy phép chưa rõ hoặc có số điện thoại thật thì không đưa vào
  repo; (4) mô hình ngôn ngữ xếp mức trực tiếp không ví dụ bằng mô hình cục bộ, mô hình đám mây chỉ khi Vai A duyệt ngân
  sách. Baseline không chạy được thì có dòng lý do.
- **Lý do**: báo cáo mục 8.2 và 12 (câu hỏi 11) hứa so năm baseline; AGENTS mục 5 cấm AGPL.

## R14. Cắt bỏ không đổi cấu hình sản phẩm

- **Quyết định**: biến thể cắt bỏ chạy trong tiến trình đánh giá: `Settings.model_copy(update=…)` cho phần có tham số (chỉ
  quy tắc, chỉ mô hình nhỏ), và thay hàm trong phạm vi một khối `with` của bộ đánh giá cho phần không có tham số (bỏ điểm
  tin cậy, đội gần nhất còn chỗ). Kiểm thử so `get_settings()` trước và sau, và kiểm không có tệp mới ngoài thư mục tạm.
- **Lý do**: FR-020 cấm đổi cấu hình hay mã quyết định của sản phẩm; thêm cờ cắt bỏ vào sản phẩm là thêm đường chạy chưa
  kiểm cho demo.
- **Phương án đã cân nhắc**: biến thể "tác tử đơn so với quy trình supervisor" của báo cáo mục 8.3 (loại ở GĐ1: phải dựng
  một tác tử LLM tự quyết cả luồng chỉ để so; phần "LLM tự xếp mức" đã có ở baseline zero-shot của R13; lý do ghi ở mục
  Ngoài phạm vi của spec).

## R15. Mã thoát của promptfoo

- **Quyết định**: dựa vào mã thoát khác 0 của `promptfoo eval` khi có ca hỏng; giá trị cụ thể (tài liệu promptfoo nêu mặc
  định 100, đổi được bằng `PROMPTFOO_FAILED_TEST_EXIT_CODE`) phải được xác nhận ở lần chạy đầu (T005) và ghi vào biên bản.
- **Lý do**: chưa chạy được trên máy dev; không ghi con số chưa thấy.

## R16. Buổi đo người làm tay: trang ghi phiếu và thứ tự tin (25/12, Claude, Minh chưa duyệt)

- **Quyết định**: người tham gia làm trên một trang HTML mở từ tệp (`eval/human-baseline/phieu-do.html`), không cần mạng; trang tự
  ghi giờ mở, giờ chốt và số giây, trừ lúc nghỉ. 100 tin rút ngẫu nhiên theo hạt giống nhưng **đưa ra theo giờ đến**, không trộn.
- **Lý do**: bản cũ bắt người tham gia tự gõ số giây từng tin và không hỏi xã hay cụm trùng, nên không đo được điều AC-F24-19 đòi.
  Thứ tự: hướng dẫn gán nhãn bảo chấm theo "tin đó và các tin trước của cùng hộ", và máy cũng đọc theo giờ đến. Trộn thứ tự thì tin
  cập nhật có thể tới trước tin gốc, người sẽ kém đi vì cách đo chứ không vì làm tay.
- **Phương án đã cân nhắc**: Excel (giữ làm dự phòng: `sample`); trộn riêng cho từng người để bù mệt mỏi cuối buổi (bỏ vì lý do trên;
  thay vào đó cho nghỉ bất cứ lúc nào và báo số giây theo trung vị, p90).
- **Kéo theo**: dòng từng tin của trình phát lại có thêm `commune` và `gold_commune` (`replay/evaluate.py::message_rows`). Phải có
  trước lần đo tập giữ riêng: tập đó chỉ chạy một lần, thiếu cột thì sau không so được vị trí giữa người và máy.

## Câu hỏi chỉ nhóm trả lời được (giả định mặc định đang dùng)

1. Chỉ số độ phủ phụ thuộc sổ trạng thái hộ (issue #13 mục 6.1, đang chờ quyết). Mặc định: giữ chỗ "chưa đo".
2. Ai tham gia baseline người và cách xin đồng ý. Mặc định: thành viên không chỉnh quy tắc cộng sinh viên tình nguyện,
   văn bản đồng ý giấy, mã bí danh, tuần 27/12–02/01.
3. Baseline cộng đồng và giấy phép dữ liệu. Mặc định: chỉ phobert-base MIT, dữ liệu nội bộ; không có dữ liệu hợp lệ thì
   ghi dòng lý do.
4. Baseline mô hình đám mây. Mặc định: chỉ mô hình cục bộ; đám mây chỉ trên dữ liệu tổng hợp qua POL-003 khi Vai A duyệt.
5. Không công bố con số nào ở Vòng Loại. Mặc định: đúng, không công bố.
6. Người viết tập giữ riêng và người gán nhãn thứ hai. Mặc định: Vai E viết, Vai D gán thứ hai, Vai A giải bất đồng.
7. Nếu Vai C bận ba lỗi an toàn tới trưa 11/12, phần bộ chấm dời sang tuần đầu GĐ1 (đường cắt trong tasks.md).
8. Mô tả F24 ở danh mục ghi "tập đóng băng 300–1.000 tin có nhãn do hai người gán độc lập". Có bắt buộc cả 300–1.000
   tin có hai người gán nhãn không? Mặc định: không; 300–1.000 là tổng S1–S4 của F04, hai người gán chỉ cho phần giữ
   riêng (S2 và tệp giữ riêng của F24), lý do ghi trong spec, mục Clarifications câu 3.
9. Dữ liệu cộng đồng có số điện thoại thật cho baseline phân loại: chỉ dùng khi Vai A xác nhận giấy phép và cơ sở pháp
   lý, che số và tên ngay khi tải. Mặc định: không dùng, ghi dòng lý do cho baseline này.
