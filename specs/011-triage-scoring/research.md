# Nghiên cứu (Phase 0): F11 — Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1 và từ chối

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc. Mọi số chưa đo gắn [Mục tiêu]; số tham khảo ghi rõ
nguồn và tập dữ liệu.

## R-01. Giá trị và chỗ đặt θ1, θ2

- **Quyết định**: thêm hai tham số cấu hình `triage_theta1` (mặc định 65) và `triage_theta2` (mặc định 40) vào nhóm
  "Triage" của `backend/src/cuunan/config.py`, đọc từ biến môi trường `CUUNAN_TRIAGE_THETA1`, `CUUNAN_TRIAGE_THETA2`.
  Kiểm khi khởi tạo: `0 ≤ θ2 < θ1 ≤ 100`, sai thì lỗi tiếng Việt. `triage()` nhận hai giá trị này qua tham số từ khóa
  như `abstain_below_confidence` hiện nay; `P2_MIN_U` được thay bằng `θ2`.
- **Lý do**:
  - θ2 = 40 đúng ngưỡng P2 đang dùng (`scoring.py:48`), nên biên P2/P3 và các kiểm thử hiện có không đổi.
  - θ1 = 65 tính theo công thức thật trong mã. Không có luật tính mạng thì tiêu chí L chỉ đạt 1,0 khi có mắc kẹt hoặc
    sạt lở mà luật không khớp đủ điều kiện, còn lại tối đa 0,8 (nước đang lên). Một số ca điển hình ở thời điểm tin
    đến (thời gian chờ 0):
    - nước đang lên, không nhóm dễ tổn thương, không rõ số người: U = 24 + 0 + 0 + 15 + 3 + 6 = 48 → P2;
    - nước đang lên, có trẻ em, 12 người: U = 24 + 14 + 0 + 15 + 6,5 + 6 = 65,5 → chờ người (ca của lần đối chiếu);
    - mắc kẹt không nói nước, có trẻ em: U = 30 + 14 + 0 + 7,5 + 3 + 10 = 64,5 → P2;
    - nước đang lên, có người bệnh nền, 4 người: U ≈ 65,1 → chờ người.
    Vùng U ≥ 65 vì vậy là "gần P1": nguy hiểm cao cộng nhóm dễ tổn thương hoặc nhiều người, đúng ý đề án mục 5.3.
  - Để ở cấu hình theo địa bàn vì `docs/kien-truc/README.md` mục 3 đặt θ1, θ2 ở `config.py`, và đề án ghi "hiệu chuẩn
    ở thí điểm".
- **Phương án đã cân nhắc**: θ1 = 60 (bắt thêm ca "nước đang lên + trẻ em + ít người", U khoảng 62–64, nhưng tăng tải
  hàng chờ duyệt khi chưa đo được); θ1 = 70 (gần như không ca nào không có luật tính mạng chạm tới ở lúc tin đến, nên
  tiêu chí 3 gần như vô hiệu); ngưỡng theo phân vị của U trên S1 (phụ thuộc tập phát triển, không ổn định giữa kịch
  bản). Giá trị cuối do Vai A duyệt sau phân tích độ nhạy và hiệu chuẩn (T033).

## R-02. Vị trí nhánh θ1 trong thứ tự quyết định

- **Quyết định**: thứ tự nhánh của `triage()` sau khi sửa:
  1. có luật tính mạng và mọi tin còn hiệu lực đều là tin chia sẻ lại → `CHO_NGUOI_DUYET` (giữ nguyên);
  2. có luật tính mạng → P1 (giữ nguyên);
  3. mọi tin đều báo đã an toàn → P3 (giữ nguyên);
  4. tin mâu thuẫn, độ tin cậy trích xuất thấp, hoặc C < 0,25 → `CHO_NGUOI_DUYET` (giữ nguyên);
  5. **U ≥ θ1 → `CHO_NGUOI_DUYET`, lý do "U cao nhưng không có luật tính mạng: xem xét P1", mã phụ `R_U_VUOT_NGUONG`**;
  6. chỉ xin nhu yếu phẩm và không có nhóm dễ tổn thương → P3 (giữ nguyên);
  7. U ≥ θ2 → P2, ngược lại P3.
- **Lý do**: sàn P1 và các nhánh an toàn đứng trước nên θ1 không bao giờ làm mất P1 hay biến tin "đã an toàn" thành
  hàng chờ. Nhánh nhu yếu phẩm chỉ áp cho ca không có nhóm dễ tổn thương, U tối đa khoảng 48 (6 + 15 + 15 + 10 + 2),
  nên với θ1 mặc định thứ tự giữa hai nhánh không đổi kết quả; ca xin nhu yếu phẩm có trẻ sơ sinh và chờ lâu (U có thể
  tới khoảng 68) đi tới nhánh θ1 dù đặt ở đâu. Đặt θ1 trước để khi một địa bàn cấu hình θ1 dưới 48 thì sai lệch nghiêng
  về phía an toàn (chờ người thay vì P3).
  Mã phụ `R_U_VUOT_NGUONG` để người duyệt và bộ đánh giá phân biệt lý do từ chối.
- **Phương án đã cân nhắc**: đặt θ1 ngay sau sàn P1 (khi đó tin "đã an toàn" có U cao cũng vào hàng chờ, trái kiểm thử
  `test_single_already_safe_report_is_p3_not_dispatched`); đặt θ1 sau nhánh nhu yếu phẩm (kết quả như nhau với θ1 mặc
  định; khi θ1 cấu hình dưới 48 thì ca chỉ xin nhu yếu phẩm ra P3 thay vì chờ người).

## R-03. Ghi ngưỡng ở đâu để tái lập được quyết định

- **Quyết định**: (a) đổi `TRIAGE_MODEL_VERSION` từ `mcda-v2` sang `mcda-v3` khi thêm nhánh θ1; (b) dữ liệu kèm của bản
  ghi `TRIAGE` thêm `theta1`, `theta2`; (c) `/api/meta` thêm `triage_thresholds` và `triage_model_version`. Không đổi
  `RULESET_VERSION` (bảy luật tính mạng không đổi) và không thêm trường vào `TriageDecision`.
- **Lý do**: hiến pháp nguyên tắc IV đòi ngưỡng và phiên bản ghi kèm mỗi quyết định. θ là cấu hình nên cùng một phiên
  bản mã có thể chạy với θ khác nhau; chỉ phiên bản mô hình chấm là chưa đủ, nên ngưỡng phải nằm trong bản ghi nhật ký.
  `TriageDecision` thuộc F01 và đang được dựng với `criteria={}` trong ba tệp kiểm thử, nên thêm trường bắt buộc ngay
  trước giờ đóng băng có rủi ro làm đỏ kiểm thử của tính năng khác. `RULESET_VERSION` dùng chung với nhật ký và lá chắn
  chính sách, đổi nó là việc của người tích hợp.
- **Phương án đã cân nhắc**: thêm `thresholds: dict` vào `TriageDecision` (GĐ1, nếu F01 đồng ý, kèm cập nhật mọi bên
  tiêu thụ theo hiến pháp nguyên tắc II); mã hóa θ vào chuỗi `model_version` (khó đọc, khó truy vấn).

## R-04. Sửa lỗi "xếp lại tự hạ P1": ai làm gì

- **Quyết định**: F11 không sửa `_retriage`. F01 làm hàm thuần `keep_p1_floor` trong `domain/state_machine.py` và gọi
  nó trong `_retriage` cho quyết định của hệ thống (`specs/001-domain-state-machine/research.md` mục R-05); F18 gửi đề
  nghị hạ mức của tác nhân hệ thống qua POL-001 để có bản ghi chặn (`specs/018-policy-guardian/tasks.md`). F11 kiểm lại
  sau khi hai phần đó gộp (T009): chạy `test_retriage_never_lowers_system_p1` và `test_system_retriage_cannot_downgrade_p1`,
  rà câu lý do tiếng Việt, cập nhật dòng AC-F11-06 ở mục Hiện trạng.
- **Lý do**: issue #13 mục 10 ghi lỗi này cho F11, nhưng F01 đã nhận làm để chắc chắn sửa trước giờ đóng băng; sửa hai
  lần ở cùng hàm dễ xung đột. Tách hàm thuần còn cho F11 dùng lại ở GĐ1 (chấm lại theo thời gian chờ, R-11).
- **Phương án đã cân nhắc**: F11 tự sửa trong `triage()` bằng cách truyền quyết định cũ vào (trộn trạng thái vào hàm
  thuần, khó kiểm thử); chuyển P1 bị đề xuất hạ sang `REVIEW` (P1 rơi khỏi danh sách đề xuất điều động).

## R-05. Tin chia sẻ lại có dấu hiệu tính mạng

- **Quyết định**: giữ hành vi hiện tại ở GĐ0: sự vụ chỉ có tin chia sẻ lại mà có luật tính mạng → `CHO_NGUOI_DUYET`,
  `abstained = true`, giữ mã luật tính mạng và mã `R_TIN_LAN_TRUYEN`, đứng ngay sau P1 trong hàng đợi, vào `REVIEW`;
  hệ thống không bao giờ tự bác bỏ (POL-005). Chuyển câu hỏi "có nên xếp P1 và xác minh song song" cho trưởng nhóm.
- **Lý do**:
  - Nhãn vàng của S1: cả 7 tin gắn `is_false_or_stale` đều là P3, trong đó có các tin chia sẻ lại về người ngồi trên
    mái nhà (sự vụ vàng S1-I-034, S1-I-042, S1-I-006, S1-I-008, S1-I-021, S1-I-014; S1-I-035 là tin đồn vỡ đập).
  - Ca 10 của `eval/cases/tiep-nhan.yaml` ("Share gấp!!! Clip này có 2 bà cháu ngồi trên mái nhà…") kỳ vọng
    `CHO_NGUOI_DUYET`; kịch bản demo đang dùng luồng này để trình diễn điểm dừng chờ người
    (`backend/tests/test_center_flow.py::test_review_flow_human_decides`).
  - Bảng ở issue #13 mục 6.2 ghi "Nguy hiểm tính mạng + tin cậy thấp: vẫn P1, xác minh song song". Nếu áp cho tin chia sẻ
    lại thì hệ thống sẽ đề xuất đội cho video cũ; đổi trước giờ đóng băng làm đổi nhãn kỳ vọng và kịch bản demo. Đây
    là quyết định sản phẩm, không thuộc quyền tác giả spec.
- **Phương án đã cân nhắc**: P1 kèm cờ "cần xác minh nguồn" (khớp bảng #13 nhưng trái nhãn S1 và ca 10, tăng P1 giả);
  P2 (làm chìm ca có thể là thật, trái tinh thần I3).

## R-06. Câu lý do cho P1 có độ tin cậy thấp

- **Quyết định**: khi mức là P1 và C < 0,25 (cùng ngưỡng "độ tin cậy thấp" đang dùng ở `scoring.py:230`, đặt tên hằng
  `LOW_CREDIBILITY`), thêm câu "Độ tin cậy thấp: giữ P1, xác minh song song (gọi lại, hỏi tổ trưởng), không chờ xác minh
  xong mới đề xuất đội." Lý do vẫn ≤ 800 ký tự.
- **Lý do**: issue #13 mục 6.2 tách hai trục nguy hiểm và tin cậy; người trực cần thấy ngay vì sao ca có C thấp vẫn ở
  đầu hàng đợi. Không đổi mức, không đổi trạng thái.
- **Phương án đã cân nhắc**: hiển thị riêng trên giao diện (thuộc F12, chậm hơn); dùng ngưỡng C khác (thêm một tham số
  chưa có căn cứ).

## R-07. Đo trước và sau khi bật θ1

- **Quyết định**: Vai E chạy hai lần (trước T015 và sau T015): phát lại S1 bằng bộ quy tắc
  (`uv run cuunan-replay --json`) và bộ ca tiếp nhận (`uv run pytest -q tests/test_eval_cases.py`); ghi bốn số
  `p1_recall`, `incident_p1_recall`, `urgency_accuracy`, `abstained_rate` cùng commit vào bảng dưới (T001, T017).
  Nếu `abstained_rate` tăng hơn 0,10 [Mục tiêu] thì báo Vai A trước khi gộp.
- **Lý do**: θ1 chuyển một phần P2 sang hàng chờ; nhãn vàng của S1 không có `CHO_NGUOI_DUYET` nên `urgency_accuracy`
  sẽ giảm theo cách đo hiện tại. Đội cần biết trước khi lên slide. S1 là tập phát triển (đã dùng để chỉnh luật, nhãn
  chưa có người rà), nên số này chỉ để kiểm hồi quy, không trình bày như kết quả (issue #13 mục 8).
- **Số tham khảo**: lần đối chiếu độc lập ngày 10/12/2026 ghi `incident_p1_recall` 1,0, `incident_p1_precision` 0,667,
  `urgency_accuracy` 0,532 trên S1 với bộ quy tắc. Đây là tập phát triển; T001 đo lại trên commit hiện hành.

| Lần đo | Commit | `p1_recall` | `incident_p1_recall` | `urgency_accuracy` | `abstained_rate` | Bộ ca tiếp nhận |
|---|---|---|---|---|---|---|
| Trước θ1 (T001) | 4c28710 | 1,0 | 1,0 | 0,519 | 0,143 | 72 qua |
| Sau θ1 (T017) | 7a50496 | 1,0 | 1,0 | 0,494 | 0,169 | 72 qua |

Hai dòng trên là số đo trên nhánh #56, chưa gộp (nguồn: mô tả PR #56; `cuunan-replay --json`, chỉ quy tắc, OFFLINE).
Chỉ một sự vụ S1 (2 tin) đổi từ P2 sang chờ người; `abstained_rate` tăng 0,026, dưới ngưỡng 0,10 [Mục tiêu] phải
báo Vai A. `urgency_accuracy` giảm vì nhãn vàng của S1 không có `CHO_NGUOI_DUYET`, đúng như dự báo ở trên.

## R-08. Bước viết lý do bằng mô hình (GĐ1)

- **Quyết định**: `triage/rationale.py` (mới) gồm hai phần. (a) Cổng thuần: nhận `TriageDecision`, danh sách mã bằng
  chứng của sự vụ và đề xuất lý do (`TriageRationale`, mới); hợp lệ khi văn bản ≤ 800 ký tự, trích ít nhất một mã bằng
  chứng, mọi mã thuộc sự vụ, không có dáng số điện thoại; sai thì trả lý do theo mẫu và ghi `RATIONALE_FALLBACK`.
  (b) Bước gọi mô hình: đầu vào chỉ gồm trường đã trích, mã luật, sáu tiêu chí, mã và loại bằng chứng, không có văn bản
  thô; chạy sau khi quyết định đã ghi, ngoài khóa kho; ONLINE mới bật; gọi đám mây phải qua POL-003; bộ đệm theo băm đầu
  vào, nhãn `live` hoặc `cached`; quá hạn 5 giây [Mục tiêu] thì dùng mẫu. DEGRADED tắt bước này đầu tiên.
- **Lý do**: ADR-0003 (lý do bắt buộc trích `evidence_ids`); hiến pháp nguyên tắc IV (kiểm thử đổi văn bản lý do không
  đổi `category`); lỗi đã biết "giữ khóa kho trong lúc gọi mô hình" (F03, F07) không được lặp lại ở bước này.
- **Phương án đã cân nhắc**: cho mô hình đọc văn bản gốc đã che (lý do sát tin hơn nhưng tăng rủi ro dữ liệu cá nhân và
  chèn lệnh); thử lại có giới hạn rồi đưa vào "Cần người xem" (không cần: quyết định mức vẫn hợp lệ, chỉ lý do hỏng).

## R-09. Từ chối có hiệu chuẩn (GĐ1)

- **Quyết định**: conformal tách dấu (split conformal) viết bằng thư viện chuẩn. Điểm không phù hợp của một mức là
  khoảng cách từ U tới dải U của mức đó (P2: [θ2, θ1), P3: [0, θ2)), chuẩn hóa theo độ lệch chuẩn trên phần hiệu
  chuẩn; chỉ áp cho sự vụ không có luật tính mạng. Ngưỡng ở mức sai cho phép 5% [Mục tiêu] ghi vào
  `data/reference/conformal_thresholds.json` (mới) kèm phiên bản, tập hiệu chuẩn, ngày. Tập dự đoán có từ hai mức trở
  lên → `CHO_NGUOI_DUYET`, mã phụ `R_CONFORMAL_NHIEU_MUC`. Không có tệp ngưỡng thì giữ θ1, θ2.
- **Lý do**: đề án mục 5.4 và báo cáo mục 6.3; bảo đảm chỉ đúng khi dữ liệu mới giống dữ liệu hiệu chuẩn, nên luôn báo
  cáo tỷ lệ chuyển cho người cạnh độ chính xác. Viết bằng thư viện chuẩn để không thêm phụ thuộc vào `backend/`.
- **Phương án đã cân nhắc**: hồi quy logistic đa lớp rồi conformal trên xác suất (cần thư viện học máy, thêm phụ thuộc;
  có thể làm trong `eval/` nếu cần so sánh); bỏ conformal, chỉ dùng θ1 (không có bảo đảm tỷ lệ sai).
- **Quyết định ngày 31/12/2026 (Vai A)**: không tách S2, vì S2 nay là tập giữ riêng chỉ đo một lần (`eval/PROTOCOL.md` mục 2). Hiệu chuẩn chạy trên S3,
  tách theo sự vụ thành hai nửa, chỉ để báo cáo; Chung kết không có tệp ngưỡng nên hệ thống giữ θ1, θ2. Tỷ lệ sai trong phần tự chấp nhận và tỷ lệ chuyển cho
  người trên tập giữ riêng lấy từ lần đo duy nhất. Đoạn giao thức ngày 19/12 dưới đây được thay bằng câu này ở chỗ nào nói tách S2.
- **Kết quả trên S3 (02/01/2027, T027)**: commit `53ff0c3d`, `rules-2027.01.02.1`, tệp `eval/results/2027-01-02-conformal-s3.json`, lệnh `eval/conformal_report.py`.
  - Chỉ 19 trong 107 sự vụ có mức do điểm U quyết; các sự vụ còn lại đã được luật tính mạng, sàn mức hay luật chờ người quyết trước nên conformal không được hỏi tới.
  - Nửa hiệu chuẩn có 10 sự vụ. Muốn bảo đảm mức sai 5% cần ít nhất 19, nên ngưỡng `q_hat` = 0,38 chỉ là điểm lệch lớn nhất đã thấy và **không bảo đảm được mức sai nào**.
  - Trên 9 sự vụ của nửa còn lại: chuyển cho người 2 (22%, khoảng Wilson 95%: 6–55%), tự chấp nhận 7 và sai 2 (29%, 8–64%). Cách đang chạy (θ2 = 40) tự xếp cả 9 và cũng sai 2: ở lần tách này conformal không bớt được ca sai nào.
  - Một lần tách mười sự vụ không nói được gì chắc: qua 500 cách chia, tỷ lệ chuyển người trung bình 31% (0–67%), tỷ lệ sai trong phần tự nhận trung bình 12% (0–44%).
  - Kết luận: dữ liệu quá ít để hiệu chuẩn có nghĩa. Khớp với quyết định không bật ở Chung kết.
  - **Đính chính**: bản 31/12 (commit `f14b1b50`) ghi chuyển người 78%, tự nhận không sai ca nào. Số đó sai vì điểm U được chấm lại ở giờ cuối kịch bản, khi phần thời gian chờ đã kịch trần, cao hơn điểm hệ thống đã ghi khoảng 15. Nay báo cáo lấy đúng điểm ghi lúc xếp mức.
- **Áp lên lần đo duy nhất (02/01/2027, T029)**: đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà. Commit đo `a3017d8c`, `rules-2027.01.02.4`, ngưỡng từ `eval/results/2027-01-02-conformal-s3.json`; tệp kết quả `eval/results/2027-01-02-conformal-giu-rieng.json` và `eval/results/2027-01-02-conformal-giu-rieng-chi-quy-tac.json`.

  | Cấu hình | Tập | Sự vụ do điểm U quyết | Chuyển người | Tự nhận, sai | Cách đang chạy (θ2 = 40), sai |
  |---|---|---|---|---|---|
  | Chung kết | S2 | 11 trên 91 | 4 (36%, 15–65%) | 7, sai 3 (43%, 16–75%) | 3/11 |
  | Chung kết | S4 | 12 trên 102 | 5 (42%, 19–68%) | 7, sai 2 (29%, 8–64%) | 7/12 |
  | Chung kết | Gộp | 23 trên 193 | 9 (39%, 22–59%) | 14, sai 5 (36%, 16–61%) | 10/23 |
  | Chỉ quy tắc | Gộp | 30 trên 193 | 13 (43%, 27–61%) | 17, sai 7 (41%, 22–64%) | 12/30 |

  Ngưỡng hiệu chuẩn bớt được ít ca sai và trả giá bằng nhiều ca chuyển người; mẫu quá nhỏ để nói chắc. Mức sai 5% của SC-006 không đạt, nên tính năng vẫn tắt.
- **Giao thức ngày 19/12/2026**: viết trước khi chạy (T026): tách S2 theo sự vụ thành phần hiệu chuẩn và phần kiểm thử đóng băng; không
  ai chỉnh luật hay ngưỡng trên phần kiểm thử; Vai A duyệt giao thức.
  - **Ngày viết giao thức**: 19/12/2026 (Vai C — Luân; **chờ Vai A duyệt** trước khi chạy đo trên S2).
  - **Cách tách tập**: tách tập sự vụ không trúng luật tính mạng (`P2`, `P3`) của S2 theo `incident_id` bằng `split_by_incident(..., cal_ratio=0.5, seed=2026)` — bảo đảm 0 sự vụ chung giữa phần hiệu chuẩn và phần kiểm thử đóng băng.
  - **Mức sai cho phép**: `alpha = 0,05` `[Mục tiêu]` (bảo đảm phủ ≥ 95% `[Mục tiêu]` dưới giả định trao đổi được).
  - **Quy tắc chống rò rỉ**: không chỉnh trọng số, luật tính mạng hay `q_hat` sau khi đã xem phần kiểm thử; nếu cần đổi luật phải lập tập kiểm thử phiên bản mới và ghi lại trong `eval/FROZEN.md`.
  - **Cách báo cáo**: ghi rõ cỡ mẫu `n`, tỷ lệ chuyển cho người (`handoff_rate`), tỷ lệ sai trong phần tự chấp nhận (`accepted_error_rate`), khoảng tin cậy Wilson 95%, phiên bản `ConformalThresholds`, commit và ngày đo; không bỏ nhãn `[Mục tiêu]` ở SC-006 cho tới khi có số đo thật trên phần kiểm thử đóng băng.

## R-10. Phân tích độ nhạy trọng số (GĐ1)

- **Quyết định**: đổi từng trọng số một (one-at-a-time) ±10% và ±20% [Mục tiêu], chuẩn hóa lại tổng bằng 1, chấm lại
  S1 và S3, đếm sự vụ đổi mức theo hướng (P2↔P3, P2↔`CHO_NGUOI_DUYET`, P3↔`CHO_NGUOI_DUYET`). Thêm một phương án có yếu tố
  "ban đêm" trong tiêu chí tính mạng để đội quyết có đưa vào công thức không. Khẳng định bằng kiểm thử: không sự vụ P1
  nào mất P1 khi đổi trọng số, vì sàn P1 chỉ phụ thuộc luật.
- **Lý do**: ADR-0003 mục Hệ quả ("trọng số minh họa, phải chạy phân tích độ nhạy ở GĐ1"); đề án mục 5.3.
- **Phương án đã cân nhắc**: lấy mẫu Monte Carlo trên đơn hình trọng số (khó trình bày trước hội đồng trong thời gian
  ngắn; để GĐ2+ cùng AHP).

**Đo ngày 23/12/2026 trên S1** (tập phát triển, không phải số giữ riêng): 59 sự vụ sau khi phát hết 77 tin, chỉ quy tắc, chấm
tại giờ của tin cuối (05:20 ngày 21/11/2025, nên phương án ban đêm có hiệu lực), θ1 = 65, θ2 = 40. Mức của mốc chuẩn: 24 P1,
14 chờ người, 11 P2, 10 P3.

| Cấu hình | P1 giữ | P1 mất | Tổng ca đổi mức | P2→P3 | P3→P2 | Chờ người |
|---|---|---|---|---|---|---|
| Mốc chuẩn | 24 | 0 | 0 | 0 | 0 | 14 |
| L -20% | 24 | 0 | 2 | 0 | 1 | 13 |
| L -10% | 24 | 0 | 1 | 0 | 1 | 14 |
| L +10% | 24 | 0 | 0 | 0 | 0 | 14 |
| L +20% | 24 | 0 | 0 | 0 | 0 | 14 |
| V -20% | 24 | 0 | 0 | 0 | 0 | 14 |
| V -10% | 24 | 0 | 0 | 0 | 0 | 14 |
| V +10% | 24 | 0 | 1 | 0 | 1 | 14 |
| V +20% | 24 | 0 | 2 | 0 | 1 | 13 |
| W -20% | 24 | 0 | 1 | 0 | 1 | 14 |
| W -10% | 24 | 0 | 1 | 0 | 1 | 14 |
| W +10% | 24 | 0 | 0 | 0 | 0 | 14 |
| W +20% | 24 | 0 | 0 | 0 | 0 | 14 |
| R -20% | 24 | 0 | 0 | 0 | 0 | 14 |
| R -10% | 24 | 0 | 0 | 0 | 0 | 14 |
| R +10% | 24 | 0 | 1 | 0 | 1 | 14 |
| R +20% | 24 | 0 | 2 | 0 | 1 | 13 |
| N -20% | 24 | 0 | 0 | 0 | 0 | 14 |
| N -10% | 24 | 0 | 0 | 0 | 0 | 14 |
| N +10% | 24 | 0 | 1 | 0 | 1 | 14 |
| N +20% | 24 | 0 | 1 | 0 | 1 | 14 |
| I -20% | 24 | 0 | 1 | 0 | 1 | 14 |
| I -10% | 24 | 0 | 1 | 0 | 1 | 14 |
| I +10% | 24 | 0 | 0 | 0 | 0 | 14 |
| I +20% | 24 | 0 | 0 | 0 | 0 | 14 |
| Ban đêm (+0.1 L) | 24 | 0 | 2 | 0 | 1 | 15 |

- Không cấu hình nào làm mất P1. Mỗi hướng đổi làm đổi mức nhiều nhất 2 trong 59 sự vụ.
- Phương án ban đêm đổi 2 sự vụ, trong đó 1 sự vụ sang chờ người. Chưa đủ căn cứ để đưa vào công thức. Vai A quyết ngày 31/12/2026 (T033): giữ trọng số và ngưỡng 65/40 hiện nay.
- S2, S4 là tập giữ riêng nên lệnh từ chối chạy; bảng thứ hai dưới đây dùng S3.
- Công cụ gộp ở #182 tự chép lại một phần luật nên mốc chuẩn lệch bộ chấm thật ở 13/59 sự vụ (thiếu vị trí, đã an toàn, kêu
  cứu chưa rõ). Từ 23/12 nó gọi thẳng `triage()`; bảng trên là số sau khi sửa.

**Đo lại ngày 31/12/2026**, commit `f14b1b50`, bộ luật `rules-2026.12.31.3`, chỉ quy tắc, θ1 = 65, θ2 = 40, chấm tại giờ của tin cuối. Lệnh, chạy ở
gốc repo: `backend/.venv/Scripts/python.exe eval/weight_sensitivity.py --scenario <mã kịch bản>`. Cả hai tập đã dùng để chỉnh luật hoặc chọn ngưỡng nên đây
không phải kết quả công bố.

S3-lu-mien-trung-2025-10 (tập hiệu chuẩn): 107 sự vụ, gồm 35 P1, 27 P2, 23 P3, 22 chờ người.

| Cấu hình | P1 giữ | P1 mất | Tổng ca đổi mức | P2→P3 | P3→P2 | Chờ người |
|---|---|---|---|---|---|---|
| Mốc chuẩn | 35 | 0 | 0 | 0 | 0 | 22 |
| L -20% | 35 | 0 | 1 | 0 | 0 | 23 |
| L -10% | 35 | 0 | 1 | 0 | 0 | 23 |
| L +10% | 35 | 0 | 0 | 0 | 0 | 22 |
| L +20% | 35 | 0 | 0 | 0 | 0 | 22 |
| V -20% | 35 | 0 | 1 | 0 | 0 | 23 |
| V -10% | 35 | 0 | 0 | 0 | 0 | 22 |
| V +10% | 35 | 0 | 1 | 0 | 0 | 23 |
| V +20% | 35 | 0 | 1 | 0 | 0 | 23 |
| W -20% | 35 | 0 | 0 | 0 | 0 | 22 |
| W -10% | 35 | 0 | 0 | 0 | 0 | 22 |
| W +10% | 35 | 0 | 1 | 0 | 0 | 23 |
| W +20% | 35 | 0 | 1 | 0 | 0 | 23 |
| R -20% | 35 | 0 | 1 | 0 | 0 | 23 |
| R -10% | 35 | 0 | 1 | 0 | 0 | 23 |
| R +10% | 35 | 0 | 0 | 0 | 0 | 22 |
| R +20% | 35 | 0 | 0 | 0 | 0 | 22 |
| N -20% | 35 | 0 | 1 | 0 | 0 | 23 |
| N -10% | 35 | 0 | 0 | 0 | 0 | 22 |
| N +10% | 35 | 0 | 0 | 0 | 0 | 22 |
| N +20% | 35 | 0 | 0 | 0 | 0 | 22 |
| I -20% | 35 | 0 | 1 | 0 | 0 | 23 |
| I -10% | 35 | 0 | 1 | 0 | 0 | 23 |
| I +10% | 35 | 0 | 0 | 0 | 0 | 22 |
| I +20% | 35 | 0 | 0 | 0 | 0 | 22 |
| Ban đêm (+0.1 L) | 35 | 0 | 8 | 0 | 6 | 24 |

S1-dong-dak-lak-2025-11 (tập phát triển): 59 sự vụ, gồm 22 P1, 12 P2, 11 P3, 14 chờ người. Bảng 23/12 có 24 P1 vì bộ luật khi đó khác.

| Cấu hình | P1 giữ | P1 mất | Tổng ca đổi mức | P2→P3 | P3→P2 | Chờ người |
|---|---|---|---|---|---|---|
| Mốc chuẩn | 22 | 0 | 0 | 0 | 0 | 14 |
| L -20% | 22 | 0 | 2 | 0 | 1 | 13 |
| L -10% | 22 | 0 | 1 | 0 | 1 | 14 |
| L +10% | 22 | 0 | 0 | 0 | 0 | 14 |
| L +20% | 22 | 0 | 1 | 0 | 0 | 15 |
| V -20% | 22 | 0 | 1 | 0 | 0 | 15 |
| V -10% | 22 | 0 | 1 | 0 | 0 | 15 |
| V +10% | 22 | 0 | 1 | 0 | 1 | 14 |
| V +20% | 22 | 0 | 2 | 0 | 1 | 13 |
| W -20% | 22 | 0 | 1 | 0 | 1 | 14 |
| W -10% | 22 | 0 | 1 | 0 | 1 | 14 |
| W +10% | 22 | 0 | 0 | 0 | 0 | 14 |
| W +20% | 22 | 0 | 1 | 0 | 0 | 15 |
| R -20% | 22 | 0 | 0 | 0 | 0 | 14 |
| R -10% | 22 | 0 | 0 | 0 | 0 | 14 |
| R +10% | 22 | 0 | 1 | 0 | 1 | 14 |
| R +20% | 22 | 0 | 3 | 0 | 1 | 14 |
| N -20% | 22 | 0 | 0 | 0 | 0 | 14 |
| N -10% | 22 | 0 | 0 | 0 | 0 | 14 |
| N +10% | 22 | 0 | 1 | 0 | 1 | 14 |
| N +20% | 22 | 0 | 1 | 0 | 1 | 14 |
| I -20% | 22 | 0 | 1 | 0 | 1 | 14 |
| I -10% | 22 | 0 | 1 | 0 | 1 | 14 |
| I +10% | 22 | 0 | 0 | 0 | 0 | 14 |
| I +20% | 22 | 0 | 0 | 0 | 0 | 14 |
| Ban đêm (+0.1 L) | 22 | 0 | 2 | 0 | 1 | 15 |

- Không cấu hình nào làm mất P1 ở cả hai tập.
- Đổi một trọng số ±10% hay ±20% làm đổi mức nhiều nhất 1 trong 107 sự vụ của S3, luôn là sang chờ người, và nhiều nhất 3 trong 59 sự vụ của S1 (R +20%).
- Phương án ban đêm đổi 8 sự vụ trên S3: 6 từ P3 lên P2, 2 sang chờ người. Theo quyết định ngày 31/12/2026 (T033), phương án này không đưa vào công thức.

**Trước và sau khi S1 dùng lớp ngập vệ tinh thật (T032)**, đo 02/01/2027, commit `06e1274b`, `rules-2027.01.02.2`, người đọc thứ hai
bật ở bảng đầu; cùng một mã nguồn, chỉ đổi tệp lớp ngập và tệp mưa (Claude đo, Minh chưa rà):

| | Trước: lớp minh họa | Sau: ảnh EMSR848 và mưa |
|---|---|---|
| Mức (P1, P2, P3, chờ người duyệt) | 22, 12, 11, 14 | 21, 12, 11, 15 |
| Sự vụ nhãn P1 được xếp P1 | tất cả | tất cả |
| Precision P1 theo sự vụ | 0,727 | 0,762 |
| `R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP` | 8 | 7 |
| Sáu luật tính mạng khác kích hoạt (nước lên 12, người già 6, cấp cứu 5, sạt lở 4, không tự đi được 3, trẻ sơ sinh 2) | 32 | 32 |
| P1 chỉ đứng nhờ căn cứ ngập yếu | 3, mã `R_VUNG_NGAP_MINH_HOA` | 2, mã `R_VUNG_NGAP_GAN_DUNG` |

- Sự vụ duy nhất đổi mức là S1-0024 (nhãn P2): từ P1 sang chờ người duyệt, vì nơi đó không có ảnh.
- Độ nhạy trọng số (`eval/weight_sensitivity.py`, 26 cấu hình): số ca đổi mức của từng cấu hình giống hệt nhau ở hai lớp, nhiều nhất 3 sự
  vụ (R +20%). Không cấu hình nào làm mất P1 ở lớp nào. Đổi lớp ngập không làm kết luận của R-10 thay đổi.

## R-11. Chấm lại theo thời gian chờ (GĐ1)

- **Quyết định**: vòng kiểm tra định kỳ (`tick()`) chấm lại sự vụ `TRIAGED` có quyết định của hệ thống; chỉ nhận mức mới
  nếu cao hơn (dùng `keep_p1_floor` của F01 cho P1 và phép so thứ tự P3 < P2 < `CHO_NGUOI_DUYET`); không đụng quyết
  định của người; chỉ ghi bản ghi `TRIAGE` và chuyển `REVIEW` khi mức đổi.
- **Lý do**: đề án mục 5.3 điểm 3 ("sự vụ P3 không bị bỏ quên"); hiện U chỉ tính lại khi có tin mới.
- **Phương án đã cân nhắc**: tính U động khi hiển thị (hàng đợi đổi thứ tự liên tục mà nhật ký không ghi); chấm lại mọi
  sự vụ mỗi lần (nhật ký phình to).

## R-12. Phân biệt P2 với P3 bằng dấu hiệu có tên (24/12/2026, Claude, Minh chưa rà)

- **Vấn đề**: trên S1 và S3 (chỉ quy tắc, mức lúc tin đến) có 13 tin nhãn P2 bị xếp P3: S1 4 tin, S3 9 tin. Các tin này nói
  rất ít nên điểm U thấp ("hết insulin, nước vây bốn bề"), dù hướng dẫn gán nhãn xếp chúng là "cần giúp trong vài giờ".
- **Quyết định** (`mcda-v7`, `rules-2026.12.24.2`): không đổi trọng số và ngưỡng. Thêm ba dấu hiệu do bộ quy tắc đọc
  (`extraction/needs.py`) và ba sàn P2 vào cùng một bảng `P2_FLOORS` với các sàn đã có: cần thuốc hay y tế, cần được đưa đi, bị
  cắt đường ra. Mỗi sàn có mã và một câu trong lý do. Mọi sàn đã kích hoạt đều được ghi, trước đây chỉ ghi sàn đầu tiên.
  Người đã tới chỗ an toàn mà cần thuốc hay y tế là P2 (hướng dẫn gán nhãn, mục "chưa chắc giữa hai mức").
- **Lý do**: sàn theo dấu hiệu thì người trực đọc được vì sao, và không kéo theo tin khác như khi hạ θ2 hay tăng trọng số.
  Sàn không đụng nhánh P1 và nhánh chuyển người: chỉ nâng tin mà trước đây rơi xuống P3 hoặc đã là P2.
- **Phương án đã cân nhắc**: hạ θ2 từ 40 xuống (nhiều tin "nước lên" không có ai cần giúp cũng thành P2, và người trực không biết
  vì sao); tăng trọng số nhóm dễ tổn thương (đổi thứ tự của mọi sự vụ, phải làm lại phân tích độ nhạy R-10).
- **Số đo phát triển** (S1, S3 đã được đọc khi viết luật nên không dùng để kết luận; chỉ quy tắc, mức lúc tin đến; "trước" là
  commit 709d9517):

  | Kịch bản | Bước | Recall P1 | Precision P1 | Recall P2 | Precision P2 | Precision P3 | Đúng mức |
  |---|---|---|---|---|---|---|---|
  | S1 | trước | 22/22 | 22/35 | 13/35 | 13/15 | 10/14 | 45/77 |
  | S1 | ba sàn P2 | 22/22 | 22/35 | 17/35 | 17/19 | 10/10 | 49/77 |
  | S1 | thêm ca đã xong (R-13) | 22/22 | 22/34 | 17/35 | 17/20 | 10/10 | 49/77 |
  | S1 | thêm tin tình hình, nói thẳng nguy hiểm (R-14, R-15) | 22/22 | 22/33 | 18/35 | 18/19 | 12/12 | 52/77 |
  | S3 | trước | 34/35 | 34/49 | 14/38 | 14/19 | 24/33 | 72/120 |
  | S3 | ba sàn P2 | 34/35 | 34/49 | 23/38 | 23/28 | 24/24 | 81/120 |
  | S3 | thêm ca đã xong (R-13) | 34/35 | 34/48 | 23/38 | 23/27 | 26/26 | 83/120 |
  | S3 | thêm tin tình hình, nói thẳng nguy hiểm (R-14, R-15) | 35/35 | 35/46 | 24/38 | 24/24 | 28/28 | 87/120 |

## R-13. Ca đã xong và ca còn mở (24/12/2026, Claude, Minh chưa rà)

- **Vấn đề**: tin báo đã xong vẫn mang từ nguy hiểm của lúc trước ("cụ 92 tuổi đã được cáng xuống thuyền, nhường ca khác"), tin
  kể chuyện cũ hoặc diễn tập có từ "mắc kẹt trên mái". Đọc từng từ thì các tin này tự mở một P1.
- **Quyết định** (`extraction/closed.py`):
  - câu kể chuyện đã xong, tin cũ, tin đồn, diễn tập, lời mời giúp bị bỏ trước khi dò nguy hiểm. Câu có "vẫn", "chưa", "còn 2
    người", "cứu", "thật" thì giữ nguyên. Khi việc bỏ câu làm mất từ nguy hiểm, quyết định ghi `R_KE_CHUYEN_DA_XONG` kèm một câu
    trong lý do;
  - có từ nguy hiểm mà cũng báo đã xong: chỉ thành P3 khi có hai loại dấu hiệu khác nhau (đã được đưa đi, không cần nữa, đã
    ổn) và cùng nói về một ca. "Cảm ơn" không phải dấu hiệu;
  - muốn đóng ca thì phải có căn cứ rằng câu báo xong nói về chính người đang gặp nạn (`closing_covers`): cùng một người, "cả
    nhà", hoặc "lúc nãy ... giờ đã". Không có căn cứ thì không đóng, kể cả khi không thấy điều gì trái lại;
  - câu báo xong nói về người khác, ít người hơn, hoặc phần nguy hiểm có "vẫn", "đang": P1. Trước đây "bố vẫn kẹt trên mái, mẹ đã
    được cứu" sang người trực;
  - không tách được thì giữ mức cao hơn: P1 hoặc người trực, không bao giờ P3.
- **Lỗi của chính luật này, sửa cùng ngày**: bản đầu (commit 09e2a35b, c12d6179) chỉ hỏi "có gì trái lại không". Ghép tự động một
  câu vô can vào các tin P1 thì tin tụt xuống P3: "Con tôi mất tích từ chiều. Má em đã vào viện rồi, má ổn". Bản sửa đòi căn cứ như
  trên và cắt vế gõ liền không dấu câu ngay trước người được nhắc tới. `test_priority_meaning.py` giữ một bộ ghép nhỏ để lỗi
  này không quay lại. Cùng lần đó sửa một lỗi có từ trước: "Không, có người bị thương nặng" bị đọc thành "không có người bị thương".
- **Giới hạn giữ nguyên**: sự vụ đã là P1 thì tin báo xong đến sau không hạ mức (I3), chỉ người trực hạ. Vì vậy các tin "đã xong"
  của S1, S3 gộp vào sự vụ P1 vẫn tính là P3 bị xếp P1.
- **Phương án đã cân nhắc**: coi mọi tin có "không cần ghe nữa" là đã xong (bỏ sót "không cần xe nữa mà cần ghe"); chuyển mọi
  tin có cả hai loại từ cho người trực (đúng nhưng người trực phải đọc lại từng tin cảm ơn).

## R-14. Tin tình hình không phải tin gặp nạn (24/12/2026, Claude, Minh chưa rà)

- **Vấn đề**: tin về điểm sơ tán, cảnh báo và báo đường nhắc "nước lên", "người già, trẻ nhỏ" nên kích hoạt các luật "người yếu
  trong vùng nước" và thành P1, dù không ai trong tin đang ở trong nước.
- **Quyết định** (`extraction/situation.py`): bộ quy tắc đọc thêm hai dấu hiệu.
  - `at_shelter`: nhóm người đang ở trường học, nhà văn hóa, điểm sơ tán, nước chưa vào hoặc còn tầng trên. Bốn luật dựa vào "ở trong
    vùng nước" không áp dụng; luật dựa vào một nguy hiểm được kể ra (mắc kẹt, cấp cứu, sạt lở) vẫn áp dụng. Thiếu ăn uống, tã sữa là
    P3; có người ốm, cần thuốc, hoặc nước tới gần là P2.
  - `general_notice`: không có người, nhà, số người hay lời "chưa đi được" nào trong tin: P3.
  - Nước đã vào chỗ trú chung mà không có tầng trên: P1, vì cả nhóm mất chỗ trú.
- **Tin chép lại**: thêm các cách nói "thấy bên nhóm khác", "chép lại, không biết ai đăng" vào dấu hiệu tin chia sẻ lại. Tin như vậy có
  dấu hiệu tính mạng thì sang người trực, đúng quyết định R-05, không thành P3.
- **Phương án đã cân nhắc**: hạ mọi tin có chữ "thông báo" (bỏ sót "thông báo khẩn: thôn Đông, người già chưa đi được"); giữ P1
  cho mọi điểm sơ tán có người già (nhiều P1 giả, đội bị chia ra khỏi nhà đang ngập).

## R-15. Tin nói thẳng có người nguy hiểm tính mạng (24/12/2026, Claude, Minh chưa rà)

- **Vấn đề**: "Có người nguy hiểm tính mạng ở thôn Phú Lợi" không nêu lý do (kẹt, chảy máu, nước cuốn) nên không khớp luật nào và
  thành P3. "Sắp chết rồi cứu em với" chỉ dừng ở `R_KEU_CUU`.
- **Quyết định** (`extraction/life_threat.py`, đọc từng câu, có dấu và không dấu):
  - nói thẳng, đang xảy ra: luật tính mạng thứ tám `R_TINH_MANG_NOI_THANG`, sàn P1. Điều kiện "không ai tới cứu", "không có thuốc"
    không phải giả định: người đó đang nguy hiểm;
  - không tính: phủ định, giả định ("nếu nước lên nữa thì"), chuyện đã qua và nay đã ổn, cảnh báo chung, nói quá ("đói sắp chết"),
    máy móc, vật nuôi, hoa màu;
  - có nhắc tính mạng hay cái chết mà không chắc (nghe nói, hỏi, đã qua mà chưa biết nay ra sao, cách nói chưa gặp):
    `R_NGUY_HIEM_CHUA_RO`, người trực đọc. Đây là mặc định khi không khớp cách nói nào đã biết, nên câu lạ không rơi xuống P3.
- **Lý do**: người đang hoảng thường chỉ kịp nói một câu như vậy. Đọc nhầm một câu nói quá tốn một cuộc gọi lại; bỏ sót thì mất người.
- **Phương án đã cân nhắc**: thêm các cụm từ vào danh sách từ cấp cứu (không phân biệt được "không nguy hiểm tính mạng" và "nếu ...
  thì"); chuyển mọi tin có các từ này cho người trực (tin rõ ràng phải chờ người đọc rồi mới thành P1).
- **Giới hạn**: danh sách cách nói quá và đồ vật là hữu hạn; cách nói lạ sẽ sang người trực chứ không tự đóng.

## Câu hỏi cho trưởng nhóm (kèm giả định mặc định)

1. Tin chia sẻ lại có dấu hiệu tính mạng: giữ `CHO_NGUOI_DUYET` (mặc định, khớp nhãn S1 và ca 10) hay đổi sang "vẫn P1,
   xác minh song song" theo bảng issue #13 mục 6.2? Nếu đổi thì phải sửa nhãn vàng và kịch bản demo cùng lúc.
2. θ1 mặc định 65 (đề xuất) hay 60? Ai duyệt giá trị trình bày ở Chung kết (mặc định: Vai A, sau T031 và T029)?
3. Điểm gọi xếp lại do F01 sửa (mặc định); nếu trưởng nhóm giao cho F11 thì F11 nhận phần sửa `_retriage` và F01 chỉ giữ
   hàm thuần.
4. (Thêm 12/12 sau khi Luân rà PR #103.) Khi chấm lại định kỳ, U của một sự vụ P2 có thể vượt θ1 chỉ vì chờ lâu. Lấy ví
   dụ U ban đầu 50 trở lên, cộng thêm 15 điểm W sau 6 giờ. Theo AC-F11-03, sự vụ khi đó sang `CHO_NGUOI_DUYET` và từ
   TRIAGED chuyển sang REVIEW, nên rời hàng chờ điều động: sự vụ càng chờ lâu càng xa đội. Khi gộp thử #56 với #103,
   phát lại S1 có 3 sự vụ P2 rơi vào trường hợp này (U 65,2; 65,3; 67,5), và `abstained_rate` tăng từ 0,169 lên 0,195.
   Có hai hướng:
   - **(a)** Lần chấm lại định kỳ vượt θ1 thì sự vụ vẫn ở TRIAGED, chỉ đổi mức hiển thị, giống cách FR-004 xử lý sự vụ
     đã PROPOSED. Vai B và Vai C đề xuất hướng này.
   - **(b)** So θ1 với U không tính phần W.

   Giả định mặc định cho tới khi Vai A quyết: giữ hành vi theo AC-F11-03, vì PR #103 chưa gộp trước 12/12. Đi kèm câu
   hỏi này, Vai E đề xuất `urgency_accuracy` dùng quyết định `TRIAGE` cuối cùng không do `cham_lai_dinh_ky` tạo ra, và
   báo riêng `rescored_incidents`, để số đo không phụ thuộc độ dài kịch bản.
