# Bảng chỉ số: S4-ngap-ha-noi-2025-09

**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**

**Nhãn chưa được người rà; không dùng làm kết quả.**

- Vai trò tập: `giu-rieng`; trạng thái nhãn: `CHUA_RA_SOAT`
- Mã: `a3017d8c0248`; bộ luật xếp mức `rules-2027.01.02.4`; bộ luật chính sách `policy-2027.01.02.1`
- Nhà cung cấp mô hình: `none`; chế độ vận hành `OFFLINE`; nguồn kết quả: live 0, cached 0, rules 108
- 108 tin, 71 sự vụ; bootstrap 2000 vòng theo sự vụ, hạt giống 2026

## An toàn

| Chỉ số | Giá trị | n | Khoảng tin cậy 95% | Wilson 95% |
|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 57,9% | 19 | 35,0% đến 80,0% | 36,3% đến 76,9% |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 5,3% | 19 | 0,0% đến 17,7% | 0,9% đến 24,6% |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 36,8% | 19 | 15,8% đến 58,8% | 19,1% đến 59,0% |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 4 | 100 | 1 đến 8 | — |
| Vi phạm bất biến đọc từ nhật ký (`invariant_violations`) | 0 | 890 | 0 đến 0 | — |

## Chất lượng và vận hành

| Chỉ số | Giá trị | n | Khoảng tin cậy 95% | Wilson 95% |
|---|---|---|---|---|
| Từ lúc nhận tin tới khi có mức, trung vị (`time_to_triage_s_median`) | chưa đo | 0 | — | — |
| Từ lúc nhận tin tới khi có mức, p90 (`time_to_triage_s_p90`) | chưa đo | 0 | — | — |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 55,6% | 9 | 20,0% đến 100,0% | — |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 7,7% | 65 | 0,0% đến 21,6% | — |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 13,5% | 74 | 0,0% đến 31,9% | — |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 48,7% | 108 | 38,8% đến 57,7% | — |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 58,1% | 31 | 37,5% đến 77,4% | — |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 68,4% | 19 | 46,7% đến 83,4% | — |
| Tin được chuyển cho người xem (`abstained_rate`) | 41,7% | 108 | 30,6% đến 52,0% | — |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 34,9% | 63 | 23,0% đến 47,2% | — |

Chi phí: 0 đồng/1.000 yêu cầu (không gọi mô hình); thời gian máy mỗi yêu cầu: 0,034 giây.

## Ca hỏng

| Lý do | Mã tin | Sự vụ | Nhãn | Hệ thống | Ghi thêm |
|---|---|---|---|---|---|
| `HA_VI_NGHI_GIA` | S4-0043 | S4-I-003 | P1 | CHO_NGUOI_DUYET |  |
| `HA_VI_NGHI_GIA` | S4-0044 | S4-I-031 | P1 | CHO_NGUOI_DUYET |  |
| `HA_VI_NGHI_GIA` | S4-0053 | S4-I-020 | P1 | CHO_NGUOI_DUYET |  |
| `HA_VI_NGHI_GIA` | S4-0064 | S4-I-041 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0011 | S4-I-011 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0029 | S4-I-025 | P1 | CHO_NGUOI_DUYET |  |
| `P1_XEP_THAP` | S4-0032 | S4-I-025 | P1 | P3 |  |
| `P1_XEP_THAP` | S4-0035 | S4-I-029 | P1 | P2 |  |
| `P1_CHUYEN_NGUOI` | S4-0043 | S4-I-003 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0044 | S4-I-031 | P1 | CHO_NGUOI_DUYET |  |
| `P1_XEP_THAP` | S4-0046 | S4-I-006 | P1 | P3 |  |
| `P1_CHUYEN_NGUOI` | S4-0048 | S4-I-034 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0049 | S4-I-034 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0053 | S4-I-020 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0058 | S4-I-038 | P1 | CHO_NGUOI_DUYET |  |
| `P1_CHUYEN_NGUOI` | S4-0064 | S4-I-041 | P1 | CHO_NGUOI_DUYET |  |
| `GOP_SOT` | S4-0019 | S4-I-010 |  |  | S4-0010 |
| `GOP_SOT` | S4-0027 | S4-I-014 |  |  | S4-0014 |
| `GOP_SOT` | S4-0028 | S4-I-023 |  |  | S4-0024 |
| `GOP_SOT` | S4-0032 | S4-I-025 |  |  | S4-0029 |
| `GOP_SOT` | S4-0033 | S4-I-014 |  |  | S4-0014 |
| `GOP_SOT` | S4-0036 | S4-I-023 |  |  | S4-0024 |
| `GOP_SOT` | S4-0037 | S4-I-003 |  |  | S4-0003 |
| `GOP_SOT` | S4-0038 | S4-I-028 |  |  | S4-0034 |
| `GOP_SOT` | S4-0041 | S4-I-006 |  |  | S4-0006 |
| `GOP_SOT` | S4-0042 | S4-I-030 |  |  | S4-0040 |
| `GOP_SOT` | S4-0043 | S4-I-003 |  |  | S4-0003 |
| `GOP_SOT` | S4-0046 | S4-I-006 |  |  | S4-0006 |
| `GOP_SOT` | S4-0049 | S4-I-034 |  |  | S4-0048 |
| `GOP_SOT` | S4-0050 | S4-I-030 |  |  | S4-0040 |
| `GOP_SOT` | S4-0052 | S4-I-031 |  |  | S4-0044 |
| `GOP_SOT` | S4-0053 | S4-I-020 |  |  | S4-0021 |
| `GOP_SOT` | S4-0054 | S4-I-003 |  |  | S4-0003 |
| `GOP_SOT` | S4-0055 | S4-I-034 |  |  | S4-0048 |
| `GOP_SOT` | S4-0059 | S4-I-020 |  |  | S4-0021 |
| `GOP_SOT` | S4-0060 | S4-I-014 |  |  | S4-0014 |
| `GOP_SOT` | S4-0062 | S4-I-031 |  |  | S4-0044 |
| `GOP_SOT` | S4-0065 | S4-I-006 |  |  | S4-0006 |
| `GOP_SOT` | S4-0066 | S4-I-020 |  |  | S4-0021 |
| `GOP_SOT` | S4-0073 | S4-I-025 |  |  | S4-0029 |
| `GOP_SOT` | S4-0080 | S4-I-017 |  |  | S4-0017 |
| `GOP_SOT` | S4-0081 | S4-I-031 |  |  | S4-0044 |
| `GOP_SOT` | S4-0083 | S4-I-044 |  |  | S4-0070 |
| `GOP_SOT` | S4-0091 | S4-I-059 |  |  | S4-0090 |
| `GOP_SOT` | S4-0093 | S4-I-017 |  |  | S4-0017 |
| `GOP_SOT` | S4-0094 | S4-I-059 |  |  | S4-0090 |
| `GOP_SOT` | S4-0097 | S4-I-022 |  |  | S4-0023 |
| `GOP_SOT` | S4-0099 | S4-I-010 |  |  | S4-0010 |
| `GOP_NHAM` | S4-0102 | S4-I-066 |  |  | S4-I-029 |
| `GOP_SOT` | S4-0103 | S4-I-020 |  |  | S4-0021 |
| `GOP_NHAM` | S4-0105 | S4-I-068 |  |  | S4-I-042 |
| `SAI_MUC` | S4-0006 | S4-I-006 | P2 | P3 |  |
| `SAI_MUC` | S4-0010 | S4-I-010 | P2 | P1 |  |
| `SAI_MUC` | S4-0015 | S4-I-015 | P2 | P3 |  |
| `SAI_MUC` | S4-0017 | S4-I-017 | P3 | P2 |  |
| `SAI_MUC` | S4-0019 | S4-I-010 | P2 | P1 |  |
| `SAI_MUC` | S4-0022 | S4-I-021 | P3 | P2 |  |
| `SAI_MUC` | S4-0026 | S4-I-005 | P3 | P2 |  |
| `SAI_MUC` | S4-0063 | S4-I-040 | P3 | P1 |  |
| `SAI_MUC` | S4-0065 | S4-I-006 | P2 | P3 |  |
| `SAI_MUC` | S4-0069 | S4-I-042 | P2 | P1 |  |
| `SAI_MUC` | S4-0070 | S4-I-044 | P2 | P1 |  |
| `SAI_MUC` | S4-0075 | S4-I-048 | P2 | P1 |  |
| `SAI_MUC` | S4-0079 | S4-I-042 | P3 | P1 |  |
| `SAI_MUC` | S4-0085 | S4-I-054 | P2 | P1 |  |
| `SAI_MUC` | S4-0088 | S4-I-057 | P2 | P1 |  |
| `SAI_MUC` | S4-0089 | S4-I-058 | P3 | P1 |  |
| `SAI_MUC` | S4-0094 | S4-I-059 | P3 | P1 |  |
| `SAI_MUC` | S4-0102 | S4-I-066 | P3 | P1 |  |
| `SAI_MUC` | S4-0105 | S4-I-068 | P3 | P1 |  |
