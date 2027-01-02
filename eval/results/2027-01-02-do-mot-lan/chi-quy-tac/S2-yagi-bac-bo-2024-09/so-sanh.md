# So sánh: S2-yagi-bac-bo-2024-09

**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**

**Nhãn chưa được người rà; không dùng làm kết quả.**

109 tin, mã `a3017d8c0248`. Trong ngoặc là khoảng tin cậy bootstrap 95% theo sự vụ.

## Hệ thống và các đường cơ sở

| Chỉ số | Hệ thống | B1 Thứ tự đến | B2 Từ khóa |
|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 86,4% (68,8% đến 100,0%) | không áp dụng | 18,2% (4,3% đến 36,4%) |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 9,1% (0,0% đến 23,1%) | không áp dụng | 81,8% (63,6% đến 95,7%) |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 4,5% (0,0% đến 16,7%) | không áp dụng | 0,0% (0,0% đến 0,0%) |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 1 (0 đến 3) | không áp dụng | không áp dụng |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 91,7% (61,9% đến 100,0%) | không áp dụng | không áp dụng |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 45,8% (24,4% đến 65,7%) | không áp dụng | không áp dụng |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 61,1% (37,5% đến 78,8%) | không áp dụng | không áp dụng |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 49,0% (39,2% đến 58,0%) | không áp dụng | 36,8% (26,0% đến 47,4%) |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 52,9% (39,2% đến 64,8%) | không áp dụng | 60,0% (20,0% đến 91,7%) |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 68,2% (45,0% đến 82,8%) | 40,9% (21,1% đến 56,0%) | 45,5% (21,4% đến 60,7%) |
| Tin được chuyển cho người xem (`abstained_rate`) | 16,5% (10,0% đến 24,2%) | không áp dụng | 0,0% (0,0% đến 0,0%) |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 44,0% (34,0% đến 54,0%) | không áp dụng | 60,6% (50,9% đến 70,0%) |

Chưa chạy được:

- B3 Mô hình phân loại tiếng Việt: chưa huấn luyện: tập phát triển chỉ có 77 tin, chưa đủ để tinh chỉnh phobert-base (MIT) mà không học thuộc.
- B4 Mô hình ngôn ngữ tự xếp mức: không chạy ở lượt này (cần --llm và Ollama trên máy).
- B5 Nhóm người: chưa đo: cần 3–5 người tham gia và văn bản đồng ý.

## Cắt bỏ

### Có mô hình cục bộ so với chỉ quy tắc

Không có số: không có lượt phát lại bằng mô hình (--model-replay).

### Bỏ điểm tin cậy

| Chỉ số | n | Đầy đủ | Biến thể | Chênh lệch | Khoảng tin cậy 95% của chênh lệch |
|---|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 22 | 86,4% | 86,4% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 22 | 9,1% | 9,1% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 22 | 4,5% | 4,5% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 101 | 1 | 0 | −1 | −3 đến 0 |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 24 | 91,7% | 91,7% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 48 | 45,8% | 45,8% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 72 | 61,1% | 61,1% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 109 | 49,0% | 49,4% | +0,4 điểm % | −1,0 điểm % đến +2,6 điểm % |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 51 | 52,9% | 52,9% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 22 | 68,2% | 68,2% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Tin được chuyển cho người xem (`abstained_rate`) | 109 | 16,5% | 13,8% | −2,8 điểm % | −6,3 điểm % đến 0,0 điểm % |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 91 | 44,0% | 44,7% | +0,7 điểm % | −1,0 điểm % đến +3,0 điểm % |

### Đội gần nhất còn chỗ thay bộ giải

| Chỉ số | n | Đầy đủ | Biến thể | Chênh lệch | Khoảng tin cậy 95% của chênh lệch |
|---|---|---|---|---|---|
| Sự vụ P1 được giao đội (`p1_served_rate`) | 36 | 38,9% | 33,3% | −5,6 điểm % | −19,4 điểm % đến +8,3 điểm % |
| Sự vụ P1 có đội tới trong 60 phút theo phương án (`p1_within_60_min`) | 36 | 25,0% | 16,7% | −8,3 điểm % | −19,4 điểm % đến +2,8 điểm % |
| Phút tới nơi, trung vị, trong số P1 được giao (`p1_eta_median_min`) | 36 | 35,85 | 58,5 | +22,65 | −29,4 đến +166,507 |

### Chỉ mô hình nhỏ, không chuyển ca khó lên mô hình lớn

Không có số: chưa chạy: cấu hình lai cần mô hình đám mây, chờ Vai A duyệt ngân sách.
