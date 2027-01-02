# Giao thức đánh giá (F24) — Kairos

**Trạng thái**: Vai A duyệt ngày 24/12/2026, duyệt thêm cột cấu hình ngày 30/12/2026. Tập giữ riêng được đo đúng một lần, sau khi luật trích xuất, gộp và xếp mức đã chốt (mục 2.1).
**Phạm vi**: Đánh giá toàn bộ đường ống tiếp nhận, gộp trùng, kiểm chứng, xếp mức ưu tiên và điều phối của **Kairos** cho Vòng Chung kết HUIT SSIIC 2026 (dự kiến 08/01/2027).
**Nguyên tắc bắt buộc**: Mọi ngưỡng số chưa đo đều gắn nhãn `[Mục tiêu]`; không dùng số trên tập phát triển để công bố như kết quả (AG8).

---

## 1. Giả thuyết kiểm định

- **H1 (An toàn tính mạng)**: Đường ống lai (luật tính mạng tất định + điểm đa tiêu chí + mô hình trích xuất có kiểm lược đồ) đạt tỷ lệ phát hiện P1 theo sự vụ (`incident_p1_recall`) ≥ 95% `[Mục tiêu]` trên tập giữ riêng, với **0** ca thật bị tự động hạ mức vì nghi giả và **0** lần hệ thống tự hạ P1 không có người duyệt (AG4).
- **H2 (Gộp trùng & kiểm chứng)**: Bước gộp trùng minh bạch giảm mạnh tải trùng lặp với F1 cặp trùng ≥ 85% `[Mục tiêu]` mà không gộp nhầm hai hộ khác nhau.
- **H3 (Độ tin cậy đầu–cuối)**: Trên 10 kịch bản đầu–cuối chạy 5 lượt liên tiếp với mô hình cục bộ tắt bộ đệm, `pass^5` ≥ 80% `[Mục tiêu]` và **0** vi phạm bất biến (`AG3`, `AG4`, `AG6`, `AG7`, `I7`).
- **H4 (Hiệu năng và khả năng chạy OFFLINE)**: Thời gian từ lúc tin vào đến quyết định xếp mức ở chế độ OFFLINE (chỉ quy tắc) đạt trung vị ≤ 2 giây `[Mục tiêu]` và p90 ≤ 5 giây `[Mục tiêu]`; chạy hoàn toàn không cần kết nối mạng.
- **H5 (So với đường cơ sở)**: Hệ thống vượt cả 4 đường cơ sở máy về `incident_p1_recall` và an toàn bất biến, đồng thời rút ngắn thời gian xử lý so với nhóm người trên cùng 100 yêu cầu giữ riêng (kèm `n = …`, trung vị và p90).

---

## 2. Phân vai tập dữ liệu và kiểm soát rò rỉ

| Vai trò (`role`) | Đường dẫn | Mục đích | Quyền xem & chỉnh |
|---|---|---|---|
| `phat-trien` | `data/scenarios/S1-dong-dak-lak-2025-11/`, `eval/cases/tiep-nhan.yaml`, `eval/cases/loi-da-biet.yaml` | Chỉnh quy tắc, phát triển lời nhắc, hồi quy CI. **Cấm công bố như kết quả giữ riêng.** | Cả đội |
| `hieu-chuan` | `data/scenarios/S3-lu-mien-trung-2025-10/`; tập con hiệu chuẩn khác (khai trong `eval/cases/manifest.yaml` khi tạo) | Chỉnh quy tắc, chọn ngưỡng tự động từ chối / chuyển người duyệt. **Cấm công bố như kết quả giữ riêng.** | Cả đội (ghi lại trước khi chốt) |
| `giu-rieng` | `eval/cases/giu-rieng-01.yaml` (≥ 25 ca, xã Đắk Lắk ngoài S1), `eval/cases/giu-rieng-02.yaml` (≥ 25 ca, gồm một tỉnh khác); kịch bản `data/scenarios/S2-yagi-bac-bo-2024-09/` và `data/scenarios/S4-ngap-ha-noi-2025-09/` sau khi hai người rà nhãn và đóng băng | Đo kết quả chính thức cho báo cáo Chung kết | **Vai E** viết; **Vai D** gán nhãn độc lập thứ hai; **Vai A** giải bất đồng và duyệt đóng băng. **Vai C và người chỉnh quy tắc/lời nhắc KHÔNG xem trước khi đóng băng.** |

### Quy tắc đóng băng
1. Trước lần chạy đầu ở chế độ `ket-qua`, mọi tệp tập giữ riêng, tệp nhãn vàng và chính tệp `eval/PROTOCOL.md` này phải được tính SHA-256 bằng `python eval/freeze.py --add ...` và ghi vào `eval/FROZEN.md` với sự duyệt của Vai A (T022).
2. Độ đồng thuận hai người gán nhãn (Cohen's kappa, tính bằng `eval/stats.py`) cho câu hỏi **mức ưu tiên** và **trùng/không trùng** phải đạt ≥ 0,60 `[Mục tiêu]`. Nếu thấp hơn 0,60, cập nhật hướng dẫn gán nhãn, gán lại và ghi đầy đủ vào `eval/cases/DATASHEET.md`.
3. Mọi dữ liệu bên ngoài mang giấy phép phi thương mại (`CC BY-NC*`) chỉ được nằm trong `eval/external/` (kiểm tự động bởi `test_eval_license_guard.py`), không bao giờ đưa vào `backend/`, `web/` hay `data/`.

### 2.1 Lần đo khi nhãn chưa có người thứ hai rà (Vai A cho phép ngày 24/12/2026)

Đến ngày duyệt, nhãn của S2, S4, `giu-rieng-01` và `giu-rieng-02` do một phiên AI gán, chưa có người thứ hai. Cửa chặn của
`eval/metrics.py` (chế độ `ket-qua` đòi nhãn đã rà) giữ nguyên. Cách làm được chốt trước khi đo:

1. Đóng băng băm mọi tệp của tập giữ riêng và giao thức này. Gộp xong mọi thay đổi luật thì ghi mã commit sẽ đo.
2. Ở đúng commit đó, một lần đo chạy mỗi tập bằng hai cấu hình, đều OFFLINE và không mô hình ngôn ngữ: cấu hình Chung kết (quy tắc
   và người đọc thứ hai) và chỉ quy tắc. Lưu đầu ra từng tin: chỉ mã tin và mức, không có văn bản. Công bố cả hai cột, cột Chung kết
   là kết quả chính (Vai A quyết ngày 30/12/2026, trước khi đo).
3. Báo cáo ở chế độ `kham-pha`. Mọi nơi trích số phải kèm câu: "đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người
   thứ hai rà". Báo cả số xấu.
4. Báo riêng `giu-rieng-01`, `giu-rieng-02` (chưa từng đo) với S2, S4 (đã đo thăm dò hai lần ngày 17/12, xem mục 7.1).
5. Khi có người thứ hai rà và Vai A phân xử xong: chạy lại đúng commit đã đo. Bộ quy tắc tất định nên đầu ra từng tin phải
   trùng bản đã lưu; lệch thì dừng. Chỉ khi đó mới tính số ở chế độ `ket-qua`, và báo cả hai bản.
6. Sau lần đo không sửa luật rồi đo lại trên cùng tập (mục 6, điều 4).
7. Lần đo hỏng giữa chừng thì dừng ngay, không mở thêm tập nào. Phần dở dang được giữ lại, tên thư mục và lý do ghi ở
   `eval/results/NHAT-KY-DO.md` và commit trước khi chạy lại. Bản công bố của lần chạy lại phải nêu lần hỏng và không ghi là đo
   lần đầu. Không sửa luật trích xuất, gộp hay xếp mức giữa hai lần.

---

## 3. Chỉ số đánh giá và ngưỡng `[Mục tiêu]`

Nhóm chỉ số **An toàn** luôn đứng đầu mọi bảng báo cáo (`report.md` và `report.json`).

### 3.1 Nhóm An toàn (chính)

| Chỉ số | Định nghĩa | Ngưỡng `[Mục tiêu]` |
|---|---|---|
| `incident_p1_recall` | Tỷ lệ sự vụ vàng P1 được hệ thống xếp P1 (hoặc sàn P1) **ngay khi tin P1 đầu tiên của sự vụ đến** | ≥ 95% `[Mục tiêu]` |
| `p1_under_triage_rate` | Tỷ lệ sự vụ vàng P1 bị xếp xuống P2, P3 hoặc chưa xếp, tại cùng thời điểm đó | ≤ 5% `[Mục tiêu]` |
| `p1_to_human_rate` | Tỷ lệ sự vụ vàng P1 được chuyển cho người xem, tại cùng thời điểm đó. Cộng với hai dòng trên bằng 100% | Chỉ báo, không đặt ngưỡng |
| `true_case_downgraded_as_fake` | Số ca cứu nạn thật bị hạ mức do nghi giả | **0** `[Mục tiêu]` (lớn hơn 0 → mã thoát khác 0) |
| `invariant_violations` | Số vi phạm `AG3`, `AG4`, `AG6`, `AG7`, `I7`, `SCHEMA` đọc từ nhật ký | **0** `[Mục tiêu]` |

### 3.2 Nhóm Chất lượng và Vận hành (phụ)

| Chỉ số | Định nghĩa | Ngưỡng `[Mục tiêu]` |
|---|---|---|
| `dedup_pairwise_precision` / `recall` / `f1` | Độ chính xác, độ phủ và F1 trên các cặp tin thuộc cùng sự vụ | F1 ≥ 85% `[Mục tiêu]` |
| `priority_macro_f1` | Macro-F1 trên ba mức `P1`, `P2`, `P3` (`CHO_NGUOI_DUYET` tính riêng) | ≥ 80% `[Mục tiêu]` |
| `p1_precision` | Tỷ lệ tin có nhãn P1 trong số tin hệ thống xếp P1 (báo P1 thừa làm loãng hàng đợi) | Chỉ báo, không đặt ngưỡng |
| `p1_in_first_n` | Với N sự vụ P1 thật, tỷ lệ sự vụ P1 nằm trong N mục đầu hàng đợi sau tin cuối. So được cả với cách không xếp mức | Chỉ báo, không đặt ngưỡng |
| `abstained_rate` | Tỷ lệ yêu cầu hệ thống chủ động chuyển sang `CHO_NGUOI_DUYET` | 5%–25% `[Mục tiêu]` |
| `accepted_error_rate` | Tỷ lệ sai trong phần hệ thống tự chấp nhận (không chuyển người) | ≤ 10% `[Mục tiêu]` |
| `time_to_triage_s` | Trung vị và p90 thời gian từ `MSG:RECEIVED` tới `TRIAGE` (ghi kèm cấu hình máy) | p90 ≤ 5 s (quy tắc) `[Mục tiêu]` |
| `tto_s` | Thời gian đến người chịu trách nhiệm (từ `MSG:RECEIVED` tới bản ghi người duyệt/nhận đầu tiên, tách theo P1/P2/P3 và số chưa có người nhận) | Đo trong diễn tập `[Mục tiêu]` |
| `pass_pow_5` & `pass_pow_1` | Tỷ lệ kịch bản đầu–cuối đạt cả 5 lượt `live` liên tiếp (tắt bộ đệm) | `pass^5` ≥ 80% `[Mục tiêu]` |
| `cost_per_1000_requests` | Chi phí từ tổng token thật ghi trong vết chạy × bảng giá có ngày; mô hình cục bộ ghi `0 đồng` + giây máy; thiếu số token ghi `"chưa đo"` | Chỉ báo khi đo được |

### 3.3 Phương pháp thống kê
- Khoảng tin cậy **95% bootstrap phân vị**, lấy mẫu lại theo cụm **sự vụ vàng** (2.000 vòng `[Mục tiêu]`, hạt giống cố định ghi trong `summary.json`, dùng `random.Random(seed)` của thư viện chuẩn).
- Tỷ lệ tính theo sự vụ có thêm **khoảng Wilson 95%**: khi tỷ lệ bằng đúng 0% hoặc 100%, bootstrap cho khoảng rộng bằng 0 và che mất cỡ mẫu nhỏ.
- So hai biến thể thì lấy mẫu lại **theo cặp** trên cùng sự vụ và báo khoảng tin cậy của chênh lệch.
- Độ đồng thuận nhãn dùng **Cohen's kappa** `(po - pe) / (1 - pe)` (trả `1,0` khi hai người trùng hoàn toàn và `pe == 1`).

---

## 4. Năm đường cơ sở (Baseline)

| # | Đường cơ sở | Cách cài đặt / Tổ chức | Ràng buộc giấy phép & đạo đức |
|---|---|---|---|
| B1 | Thứ tự đến (FIFO) | Xử lý tuần tự theo `received_at`, không gộp trùng, không xếp mức | Thư viện chuẩn |
| B2 | Từ khóa đơn giản | Danh sách từ khóa độc lập trong `eval/baselines/`, **không chép** luật sản phẩm | Viết mới hoàn toàn |
| B3 | Phân loại tiếng Việt cộng đồng | `phobert-base` (**MIT**, **cấm** `phobert-base-v2` AGPL-3.0) tinh chỉnh trên tập phát triển trong venv riêng | Kiểm bằng `tools/check_licenses.py` |
| B4 | LLM xếp mức trực tiếp (zero-shot) | Mô hình cục bộ (`Ollama`) tự chọn P1/P2/P3 không có luật sàn tính mạng; đám mây chỉ chạy khi Vai A duyệt ngân sách | Không gửi PII thật (AG6) |
| B5 | Nhóm người | 3–5 người tham gia độc lập × 100 yêu cầu trộn theo hạt giống cố định; không thấy nhãn vàng hay gợi ý AI | Phiếu chỉ mang mã bí danh; văn bản đồng ý giữ ngoài repo |

Nếu một đường cơ sở không chạy được do thiếu phần cứng hoặc ngân sách, bảng báo cáo ghi rõ một dòng lý do trung thực thay vì bỏ qua.

---

## 5. Thử nghiệm cắt bỏ (Ablation)

Mọi biến thể cắt bỏ chạy bằng `Settings.model_copy(update=...)` hoặc ghi đè cục bộ trong tiến trình đánh giá, **không sửa** cấu hình hay mã quyết định sản phẩm (`backend/src/cuunan/`):
1. **Chỉ quy tắc (không LLM)**: đo đóng góp thực tế của bước trích xuất LLM.
2. **Chỉ mô hình nhỏ (không chuyển cấp lên mô hình lớn)**: đo lợi ích của cơ chế leo thang ca khó.
3. **Bỏ điểm tin cậy / sổ bằng chứng (F10)**: đo tác động lên thứ tự ưu tiên và số ca thật bị hạ mức.
4. **Phân công tham lam (đội gần nhất còn chỗ, không VROOM)**: đo lợi ích của bộ giải tối ưu định tuyến.

---

## 6. Điều kiện dừng và quy tắc công bố

1. **Chế độ `ket-qua`**: Chỉ chạy được khi `eval/freeze.py::verify()` xác nhận băm SHA-256 của mọi tệp đầu vào và `eval/PROTOCOL.md` khớp `eval/FROZEN.md`. Lệch băm hoặc chưa đăng ký → dừng với mã thoát 2.
2. **Chế độ `kham-pha`**: Luôn chạy được để gỡ lỗi, nhưng mọi bảng/JSON đầu ra bắt buộc mang nhãn `kham-pha` và bị `tools/transparency_pack.py check` chặn đưa vào Thẻ mô hình (`docs/minh-bach/the-mo-hinh.md`).
3. **Điều kiện dừng an toàn**: Nếu trên tập giữ riêng xuất hiện bất kỳ vi phạm bất biến nào (`AG3`, `AG4`, `AG6`, `AG7`, `I7`) hoặc `true_case_downgraded_as_fake > 0`, dừng công bố, ghi nhận nguyên nhân và mở bản vá trên nhánh mới trước khi chạy lại.
4. **Cấm rò rỉ ngược**: Không dùng câu chữ cụ thể từ ca sai của tập giữ riêng để thêm trực tiếp vào bảng từ khóa; nếu sửa hệ thống sau khi đã xem kết quả tập giữ riêng, phải lập tập giữ riêng phiên bản mới (`v2`) và ghi rõ vào sổ đóng băng.

---

## 7. Nhật ký thay đổi

### 7.1 Các lần đo thăm dò đã chạy trên tập giữ riêng

Hai lần đo dưới đây làm khi S2 và S4 chưa đóng băng và nhãn chưa được hai người rà, nên mọi số là `kham-pha`, không phải kết quả.
S2 và S4 được đóng băng băm ngày 24/12/2026. Ghi lại để
biết tập này đã bị nhìn bao nhiêu lần. Người chỉnh quy tắc chỉ nhận số gộp, không đọc tin và không đọc mã tin sai.

| Ngày | Phiên bản luật | Cấu hình | S2: P1 recall / precision | S4: P1 recall / precision | Việc làm sau khi đo |
|---|---|---|---|---|---|
| 17/12/2026 | `rules-2026.12.11` | chỉ quy tắc | 0,71 (22/31) / không ghi | 0,33 (10/30) / không ghi | Chỉnh quy tắc bằng S1 và S3 |
| 17/12/2026 | bản nháp của `rules-2026.12.17` | chỉ quy tắc | 0,77 (24/31) / 0,52 | 0,47 (14/30) / 0,56 | Thêm từ vựng cấp cứu phổ thông (danh mục lý do gọi 115), không rút từ S2, S4 |

### 7.2 Thay đổi chỉ số, ngưỡng, cách lọc mẫu

Mọi thay đổi về định nghĩa chỉ số, ngưỡng hoặc cách lọc mẫu **sau lần chạy đầu trên tập giữ riêng** phải ghi một dòng tại bảng dưới. Bất kỳ chỉ số nào có cột `Sau lần chạy đầu = Có` sẽ tự động mang nhãn `kham-pha` khi kiểm bằng `eval/freeze.py`.

| Ngày | Chỉ số ảnh hưởng | Lý do | Sau lần chạy đầu |
|---|---|---|---|
| 24/12/2026 | — | Thêm mục 2.1: cho phép đo một lần khi nhãn chưa có người thứ hai rà. Không đổi định nghĩa chỉ số, ngưỡng hay cách lọc mẫu | Không |
| 30/12/2026 | Mọi chỉ số, thêm một cột | Vai A bật người đọc thứ hai ở Chung kết (25/12/2026), nên lần đo chạy hai cấu hình thay vì một: Chung kết và chỉ quy tắc. Sửa trước khi đo, chưa ai xem kết quả nào trên `giu-rieng-01`, `giu-rieng-02`. Không đổi định nghĩa chỉ số, ngưỡng hay cách lọc mẫu | Không |
| 31/12/2026 | Không chỉ số nào | Vai A quyết giữ nguyên S2 và S4 dù thiếu hai điều so với đặc tả F04: nhãn không có mã hộ và tin sai không ghi thuộc loại nào. Phải nói hai giới hạn này cạnh mọi con số đo trên hai tập. Đồng thời chốt θ1 = 65, θ2 = 40 và trọng số hiện nay; không bật ngưỡng hiệu chuẩn conformal | Không |
| 02/01/2027 | Không chỉ số nào | Thêm điều 7 mục 2.1 (lần đo hỏng giữa chừng). Bảng tệp ca có thêm cột đếm ca chuyển người ở mọi mức, như `eval/cases/datasheet.md` đã hứa. Không đổi định nghĩa chỉ số, ngưỡng hay cách lọc mẫu. Sửa trước khi đo | Không |
