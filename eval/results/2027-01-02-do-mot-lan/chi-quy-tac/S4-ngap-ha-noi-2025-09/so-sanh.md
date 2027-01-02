# So sánh: S4-ngap-ha-noi-2025-09

**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**

**Nhãn chưa được người rà; không dùng làm kết quả.**

108 tin, mã `a3017d8c0248`. Trong ngoặc là khoảng tin cậy bootstrap 95% theo sự vụ.

## Hệ thống và các đường cơ sở

| Chỉ số | Hệ thống | B1 Thứ tự đến | B2 Từ khóa |
|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 57,9% (35,0% đến 80,0%) | không áp dụng | 26,3% (6,7% đến 47,4%) |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 21,1% (5,0% đến 42,1%) | không áp dụng | 73,7% (52,6% đến 93,3%) |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 21,1% (4,8% đến 41,2%) | không áp dụng | 0,0% (0,0% đến 0,0%) |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 4 (1 đến 8) | không áp dụng | không áp dụng |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 55,6% (20,0% đến 100,0%) | không áp dụng | không áp dụng |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 7,7% (0,0% đến 21,6%) | không áp dụng | không áp dụng |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 13,5% (0,0% đến 31,9%) | không áp dụng | không áp dụng |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 49,5% (39,3% đến 58,7%) | không áp dụng | 31,3% (22,5% đến 39,5%) |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 58,1% (37,5% đến 77,4%) | không áp dụng | 50,0% (15,4% đến 77,8%) |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 68,4% (46,7% đến 83,4%) | 21,1% (5,3% đến 45,5%) | 31,6% (12,5% đến 54,2%) |
| Tin được chuyển cho người xem (`abstained_rate`) | 36,1% (25,5% đến 46,6%) | không áp dụng | 0,0% (0,0% đến 0,0%) |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 37,7% (26,0% đến 49,2%) | không áp dụng | 61,1% (52,8% đến 69,6%) |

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
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 19 | 57,9% | 57,9% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 19 | 21,1% | 31,6% | +10,5 điểm % | 0,0 điểm % đến +26,3 điểm % |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 19 | 21,1% | 10,5% | −10,5 điểm % | −26,3 điểm % đến 0,0 điểm % |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 100 | 4 | 0 | −4 | −8 đến −1 |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 9 | 55,6% | 55,6% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 65 | 7,7% | 7,7% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 74 | 13,5% | 13,5% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 108 | 49,5% | 57,1% | +7,6 điểm % | +2,5 điểm % đến +13,7 điểm % |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 31 | 58,1% | 58,1% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 19 | 68,4% | 68,4% | 0,0 điểm % | 0,0 điểm % đến 0,0 điểm % |
| Tin được chuyển cho người xem (`abstained_rate`) | 108 | 36,1% | 21,3% | −14,8 điểm % | −22,2 điểm % đến −8,3 điểm % |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 69 | 37,7% | 35,3% | −2,4 điểm % | −7,1 điểm % đến +2,2 điểm % |

### Đội gần nhất còn chỗ thay bộ giải

| Chỉ số | n | Đầy đủ | Biến thể | Chênh lệch | Khoảng tin cậy 95% của chênh lệch |
|---|---|---|---|---|---|
| Sự vụ P1 được giao đội (`p1_served_rate`) | 23 | 95,7% | 65,2% | −30,4 điểm % | −52,2 điểm % đến −13,0 điểm % |
| Sự vụ P1 có đội tới trong 60 phút theo phương án (`p1_within_60_min`) | 23 | 60,9% | 43,5% | −17,4 điểm % | −39,1 điểm % đến +4,3 điểm % |
| Phút tới nơi, trung vị, trong số P1 được giao (`p1_eta_median_min`) | 23 | 45,15 | 42,4 | −2,75 | −29,85 đến +56,6 |

### Chỉ mô hình nhỏ, không chuyển ca khó lên mô hình lớn

Không có số: chưa chạy: cấu hình lai cần mô hình đám mây, chờ Vai A duyệt ngân sách.
