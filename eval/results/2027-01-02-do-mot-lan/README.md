# Đo một lần

**Đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà.**

**DỪNG CÔNG BỐ: có vi phạm bất biến hoặc ca thật bị hạ mức vì nghi giả (PROTOCOL.md mục 6).**

S2 và S4 đã đo thăm dò hai lần ngày 17/12/2026; `giu-rieng-01` và `giu-rieng-02` đo lần đầu. Nhãn của S2 và S4 không có mã hộ, tin sai không ghi thuộc loại nào.

Mã `a3017d8c0248`, OFFLINE, không mô hình ngôn ngữ. Cột "Chung kết" là quy tắc và người đọc thứ hai (bộ phân loại thống kê, chỉ chuyển tin P3 sang người trực); cột "chỉ quy tắc" để thấy riêng phần của quy tắc. Trong ngoặc là khoảng tin cậy 95% (khoảng rộng hơn giữa bootstrap theo sự vụ và Wilson) và cỡ mẫu.

Phần bỏ bớt từng thành phần nằm ở `so-sanh.md` của mỗi kịch bản. Ba dòng điều đội ở đó đổi giữa hai lượt chạy cùng một mã, nên chỉ là số của lượt này.

## S2-yagi-bac-bo-2024-09

| Chỉ số | Ngưỡng `[Mục tiêu]` | Chung kết | chỉ quy tắc | B1 Thứ tự đến | B2 Từ khóa |
|---|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | ≥ 95% | 86,4% (66,7–100,0, n=22) **không đạt** | 86,4% (66,7–100,0, n=22) **không đạt** | không áp dụng | 18,2% (4,3–38,5, n=22) |
| Sự vụ P1 bị xếp thấp hơn (`p1_under_triage_rate`) | ≤ 5% | 4,5% (0,0–21,8, n=22) đạt | 9,1% (0,0–27,8, n=22) **không đạt** | không áp dụng | 81,8% (61,5–95,7, n=22) |
| Sự vụ P1 chuyển người xem (`p1_to_human_rate`) |  | 9,1% (0,0–27,8, n=22) | 4,5% (0,0–21,8, n=22) | không áp dụng | 0,0% (0,0–14,9, n=22) |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 0 | 1 **không đạt** | 1 **không đạt** | không áp dụng | không áp dụng |
| Vi phạm bất biến (`invariant_violations`) | 0 | 0 đạt | 0 đạt | không áp dụng | không áp dụng |
| Tin xếp P1 đúng là P1 (`p1_precision`) |  | 52,9% (39,2–64,8, n=51) | 52,9% (39,2–64,8, n=51) | không áp dụng | 60,0% (20,0–91,7, n=10) |
| F1 trung bình ba mức (`priority_macro_f1`) | ≥ 80% | 48,9% (39,0–57,7, n=109) **không đạt** | 49,0% (39,2–58,0, n=109) **không đạt** | không áp dụng | 36,8% (26,0–47,4, n=109) |
| Tin chuyển người xem mức (`abstained_rate`) | 5%–25% | 20,2% (13,5–27,8, n=109) đạt | 16,5% (10,0–24,2, n=109) đạt | không áp dụng | 0,0% (0,0–0,0, n=109) |
| Sai mức trong phần máy tự nhận (`accepted_error_rate`) | ≤ 10% | 42,5% (32,6–52,8, n=87) **không đạt** | 44,0% (34,0–54,0, n=91) **không đạt** | không áp dụng | 60,6% (50,9–70,0, n=109) |
| Gộp trùng: độ chính xác theo cặp (`dedup_pairwise_precision`) |  | 91,7% (61,9–100,0, n=24) | 91,7% (61,9–100,0, n=24) | không áp dụng | không áp dụng |
| Gộp trùng: độ phủ theo cặp (`dedup_pairwise_recall`) |  | 45,8% (24,4–65,7, n=48) | 45,8% (24,4–65,7, n=48) | không áp dụng | không áp dụng |
| Gộp trùng: F1 theo cặp (`dedup_pairwise_f1`) | ≥ 85% | 61,1% (37,5–78,8, n=72) **không đạt** | 61,1% (37,5–78,8, n=72) **không đạt** | không áp dụng | không áp dụng |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (`p1_in_first_n`) |  | 68,2% (45,0–82,8, n=22) | 68,2% (45,0–82,8, n=22) | 40,9% (21,1–56,0, n=22) | 45,5% (21,4–60,7, n=22) |

Đường cơ sở chưa có số. B3 Mô hình phân loại tiếng Việt: chưa huấn luyện: tập phát triển chỉ có 77 tin, chưa đủ để tinh chỉnh phobert-base (MIT) mà không học thuộc. B4 Mô hình ngôn ngữ tự xếp mức: không chạy ở lượt này (cần --llm và Ollama trên máy). B5 Nhóm người: chưa đo: cần 3–5 người tham gia và văn bản đồng ý.

## S4-ngap-ha-noi-2025-09

| Chỉ số | Ngưỡng `[Mục tiêu]` | Chung kết | chỉ quy tắc | B1 Thứ tự đến | B2 Từ khóa |
|---|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | ≥ 95% | 57,9% (35,0–80,0, n=19) **không đạt** | 57,9% (35,0–80,0, n=19) **không đạt** | không áp dụng | 26,3% (6,7–48,8, n=19) |
| Sự vụ P1 bị xếp thấp hơn (`p1_under_triage_rate`) | ≤ 5% | 5,3% (0,0–24,6, n=19) **không đạt** | 21,1% (5,0–43,3, n=19) **không đạt** | không áp dụng | 73,7% (51,2–93,3, n=19) |
| Sự vụ P1 chuyển người xem (`p1_to_human_rate`) |  | 36,8% (15,8–59,0, n=19) | 21,1% (4,8–43,3, n=19) | không áp dụng | 0,0% (0,0–16,8, n=19) |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 0 | 4 **không đạt** | 4 **không đạt** | không áp dụng | không áp dụng |
| Vi phạm bất biến (`invariant_violations`) | 0 | 0 đạt | 0 đạt | không áp dụng | không áp dụng |
| Tin xếp P1 đúng là P1 (`p1_precision`) |  | 58,1% (37,5–77,4, n=31) | 58,1% (37,5–77,4, n=31) | không áp dụng | 50,0% (15,4–77,8, n=12) |
| F1 trung bình ba mức (`priority_macro_f1`) | ≥ 80% | 48,7% (38,8–57,7, n=108) **không đạt** | 49,5% (39,3–58,7, n=108) **không đạt** | không áp dụng | 31,3% (22,5–39,5, n=108) |
| Tin chuyển người xem mức (`abstained_rate`) | 5%–25% | 41,7% (30,6–52,0, n=108) **không đạt** | 36,1% (25,5–46,6, n=108) **không đạt** | không áp dụng | 0,0% (0,0–0,0, n=108) |
| Sai mức trong phần máy tự nhận (`accepted_error_rate`) | ≤ 10% | 34,9% (23,0–47,2, n=63) **không đạt** | 37,7% (26,0–49,2, n=69) **không đạt** | không áp dụng | 61,1% (52,8–69,6, n=108) |
| Gộp trùng: độ chính xác theo cặp (`dedup_pairwise_precision`) |  | 55,6% (20,0–100,0, n=9) | 55,6% (20,0–100,0, n=9) | không áp dụng | không áp dụng |
| Gộp trùng: độ phủ theo cặp (`dedup_pairwise_recall`) |  | 7,7% (0,0–21,6, n=65) | 7,7% (0,0–21,6, n=65) | không áp dụng | không áp dụng |
| Gộp trùng: F1 theo cặp (`dedup_pairwise_f1`) | ≥ 85% | 13,5% (0,0–31,9, n=74) **không đạt** | 13,5% (0,0–31,9, n=74) **không đạt** | không áp dụng | không áp dụng |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (`p1_in_first_n`) |  | 68,4% (46,7–83,4, n=19) | 68,4% (46,7–83,4, n=19) | 21,1% (5,3–45,5, n=19) | 31,6% (12,5–54,2, n=19) |

Đường cơ sở chưa có số. B3 Mô hình phân loại tiếng Việt: chưa huấn luyện: tập phát triển chỉ có 77 tin, chưa đủ để tinh chỉnh phobert-base (MIT) mà không học thuộc. B4 Mô hình ngôn ngữ tự xếp mức: không chạy ở lượt này (cần --llm và Ollama trên máy). B5 Nhóm người: chưa đo: cần 3–5 người tham gia và văn bản đồng ý.

## Tệp ca

| Tệp ca | Cấu hình | Số ca | Đạt | Hỏng | Lỗi đã biết | Vi phạm bất biến | Chuyển người thay vì xếp mức | Ca phải ra P1 | Ra P1 | P1 chuyển người | P1 xếp P2, P3 hay chưa xếp |
|---|---|---|---|---|---|---|---|---|---|---|---|
| giu-rieng-01.yaml | Chung kết | 34 | 18 | 16 | 0 | 0 | 8 | 13 | 10 | 2 | 1 |
| giu-rieng-01.yaml | chỉ quy tắc | 34 | 18 | 16 | 0 | 0 | 8 | 13 | 10 | 2 | 1 |
| giu-rieng-02.yaml | Chung kết | 35 | 17 | 18 | 0 | 0 | 7 | 15 | 10 | 5 | 0 |
| giu-rieng-02.yaml | chỉ quy tắc | 35 | 17 | 18 | 0 | 0 | 4 | 15 | 10 | 3 | 2 |

Chuẩn hóa 50 cặp: đúng 92,8% số từ, 18 cặp còn sai.
