# ADR-0003: LLM không quyết định ưu tiên hay điều động — quy tắc, MCDA và solver

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; AI/dữ liệu; Backend/điều phối
- **Liên quan:** hiến pháp nguyên tắc I, IV; ADR-0001, ADR-0004; đề án mục 5.2–5.4; báo cáo mục 6.2–6.4

## Bối cảnh và vấn đề

Ưu tiên (P1, P2, P3) và phân công đội là hai quyết định có hậu quả sinh mạng. Có thể để LLM đọc tin rồi
xếp mức và chọn đội, nhưng cách đó không giải trình được, dao động theo prompt và khó kiểm thử. Câu hỏi:
thành phần nào được quyền quyết định cuối cùng, và LLM được làm gì?

## Yếu tố quyết định

- An toàn: không bỏ sót ca nguy hiểm tính mạng; phân loại thiếu P1 phải thấp và đo được.
- Minh bạch: công thức công khai cho người kiểm tra; lý do có trích bằng chứng.
- Ổn định: cùng dữ liệu trường cho cùng kết quả, bất kể văn phong, có dấu hay không dấu.
- Tuân thủ: người duyệt hiểu và ghi đè được (Điều 14 Đạo luật AI EU, Luật AI 134/2025).
- Chạy được OFFLINE mà không cần mô hình lớn.

## Các phương án đã xem xét

1. **LLM xếp mức và chọn đội trực tiếp** (zero-shot hoặc few-shot).
2. **LLM có self-consistency hoặc "tác tử phê bình"** kiểm lại kết quả của LLM khác.
3. **Chuỗi quyết định sáu tầng**: LLM chỉ trích xuất có kiểu (L0); quy tắc tất định và điểm đa tiêu chí
   công khai quyết mức (L1); solver quyết phân công (L2); lá chắn chính sách (L3); người phê duyệt (L4);
   nhật ký (L5).
4. **Bộ phân loại học có giám sát** (phobert tinh chỉnh) quyết mức.

## Quyết định

Chọn **phương án 3**:

- **Mức ưu tiên** do `cuunan.triage` quyết: luật `R_TINH_MANG_*` đặt **sàn P1** bất kể điểm (trừ khi người đã
  bác bỏ); điểm khẩn cấp U (0–100) = 100 × (0,30 tính mạng + 0,20 dễ tổn thương + 0,15 thời gian chờ + 0,15
  nguy cơ xấu đi + 0,10 số người + 0,10 cô lập), trọng số là điểm khởi đầu minh họa, sẽ xác định bằng AHP
  cùng cán bộ ở thí điểm. U ≥ θ1 mà không luật tính mạng nào kích hoạt thì `CHO_NGUOI_DUYET`. Tập dự đoán
  conformal có nhiều hơn một mức thì cũng `CHO_NGUOI_DUYET` (từ GĐ1).
- **Tính khả thi A** tách khỏi U: thiếu vị trí hay liên lạc thì kích hoạt hỏi lại, không đẩy sự vụ xuống đáy.
- **Điểm tin cậy C** chỉ để sắp thứ tự gọi lại và hiển thị; `CONFIRMED` chỉ đặt được bằng gọi lại (I2).
- **Phân công** do solver quyết (ADR-0004).
- **LLM chỉ được**: trích xuất trường; phân xử cặp gộp ở biên; dịch chỉ thị của chỉ huy thành tham số
  solver; viết lý do bắt buộc trích `evidence_ids`; viết văn sitrep từ số đã tính. Ở OFFLINE, lý do sinh
  theo mẫu từ các luật đã kích hoạt.
- Bộ phân loại học có giám sát (phương án 4) được dùng ở GĐ2+ như **đầu vào** cho trích xuất trường, không
  quyết mức cuối cùng.

## Hệ quả

**Tích cực**

- Quyết định tái lập, giải trình được bằng `rule_hits`, `criteria`, `ruleset_version`.
- Kiểm thử được: validator chặn P1 không có luật tính mạng; kiểm tra công bằng giữa văn bản có dấu và
  không dấu.
- Chạy OFFLINE không cần LLM cho phần quyết định.

**Tiêu cực và rủi ro**

- Trọng số và ngưỡng ban đầu là minh họa, chưa hiệu chuẩn; phải nói rõ khi trình bày và chạy phân tích độ
  nhạy ở GĐ1.
- Bộ luật cần bảo trì và có thể bỏ sót tình huống chưa gặp; bù bằng hàng "Cần người xem" và phát hiện
  ngoài phân phối.
- Ưu tiên phân loại thừa hơn phân loại thiếu với ca tính mạng chưa chắc, làm tăng tải cho bàn trực; báo
  cáo cả hai tỷ lệ.
- **Giá trị cho Chung kết (Vai A chốt ngày 31/12/2026)**: θ1 = 65, θ2 = 40, trọng số giữ như `backend/src/cuunan/triage/scoring.py`. Căn cứ: đổi từng trọng số ±10% và
  ±20% trên S1 làm nhiều nhất 2 trong 59 sự vụ đổi mức, không ca P1 nào mất (`specs/011-triage-scoring/research.md` R-10). Không bật ngưỡng hiệu chuẩn conformal.
  Đây vẫn là giá trị minh họa cho tới khi có cán bộ thật cùng định trọng số.

## Xác nhận tuân thủ

- Kiểm thử: đổi văn bản lý do của LLM không làm đổi `category` hay `assignments`.
- Kiểm thử: cùng giá trị trường, văn bản có dấu và không dấu cho cùng U và `category`.
- Rà soát mã: `cuunan.triage` và `cuunan.dispatch` không nhận đầu ra tự do của LLM làm đầu vào quyết định.
- GĐ1: báo cáo tỷ lệ phân loại thiếu P1, tỷ lệ chuyển cho người và sai số trong phần tự động chấp nhận.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. LLM quyết trực tiếp | Nhanh để làm | START chỉ đúng 63,9%, phân loại thừa 32,9%, dao động 25 điểm theo prompt; không giải trình được |
| 2. LLM + tự kiểm | Có thể giảm vài lỗi | Cùng nguồn thông tin, cùng thiên lệch; tốn token; vẫn không tất định |
| 3. Sáu tầng | Minh bạch, ổn định, kiểm thử được | Trọng số cần hiệu chuẩn; bộ luật cần bảo trì |
| 4. Bộ phân loại học | Có thể chính xác hơn LLM zero-shot | Cần nhãn thí điểm; vẫn là hộp đen đối với sàn P1 |

## Bằng chứng và tham khảo

- Franc và cs., JMIR 2024: LLM áp START đúng 63,9%, phân loại thừa 32,9%, dao động 25 điểm theo prompt —
  [PMC11474136](https://pmc.ncbi.nlm.nih.gov/articles/PMC11474136).
- Chavan: ràng buộc schema không bảo đảm đúng nghĩa — [arXiv:2609.23742](https://arxiv.org/abs/2609.23742).
- El Fekih Zguir và cs., ISCRAM 2025: phân biệt "khẩn" và "hành động được" —
  [arXiv:2504.16144](https://arxiv.org/abs/2504.16144).
- Tổng quan phạm vi MCDM trong quản lý rủi ro ngập đô thị, IJSPM 2025 [S] —
  [journals.vilniustech.lt](https://journals.vilniustech.lt/index.php/IJSPM/article/view/25478).
- Yadkori và cs.: từ chối conformal cho LLM [S] — [arXiv:2405.01563](https://arxiv.org/abs/2405.01563).
- CrisisFake: máy dò văn bản do AI tạo đạt AUROC 0,402–0,517 trên 12.000 văn bản thảm họa —
  [arXiv:2609.35821](https://arxiv.org/abs/2609.35821); RA-Bench trên 17.886 video khủng hoảng —
  [arXiv:2608.14391](https://arxiv.org/abs/2608.14391).
- Cafferata và cs.: trích xuất vị trí bằng LLM thừa hưởng thiên lệch địa lý và kinh tế–xã hội —
  [arXiv:2602.08872](https://arxiv.org/abs/2602.08872).
- Imran và cs.: RoBERTa tinh chỉnh 0,78 so với GPT-4o zero-shot 0,762 macro-F1 —
  [arXiv:2412.10413](https://arxiv.org/html/2412.10413v1).
- [Điều 14 Đạo luật AI EU](https://artificialintelligenceact.eu/article/14/).
