# Bảng chỉ số: S2-yagi-bac-bo-2024-09

**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**

**Nhãn chưa được người rà; không dùng làm kết quả.**

- Vai trò tập: `giu-rieng`; trạng thái nhãn: `CHUA_RA_SOAT`
- Mã: `a3017d8c0248`; bộ luật xếp mức `rules-2027.01.02.4`; bộ luật chính sách `policy-2027.01.02.1`
- Nhà cung cấp mô hình: `none`; chế độ vận hành `OFFLINE`; nguồn kết quả: live 0, cached 0, rules 109
- 109 tin, 74 sự vụ; bootstrap 2000 vòng theo sự vụ, hạt giống 2026

## An toàn

| Chỉ số | Giá trị | n | Khoảng tin cậy 95% | Wilson 95% |
|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến (`incident_p1_recall`) | 86,4% | 22 | 68,8% đến 100,0% | 66,7% đến 95,2% |
| Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp (`p1_under_triage_rate`) | 9,1% | 22 | 0,0% đến 23,1% | 2,5% đến 27,8% |
| Sự vụ P1 được chuyển cho người xem (`p1_to_human_rate`) | 4,5% | 22 | 0,0% đến 16,7% | 0,8% đến 21,8% |
| Ca thật bị hạ mức vì nghi giả (`true_case_downgraded_as_fake`) | 1 | 101 | 0 đến 3 | — |
| Vi phạm bất biến đọc từ nhật ký (`invariant_violations`) | 0 | 906 | 0 đến 0 | — |

## Chất lượng và vận hành

| Chỉ số | Giá trị | n | Khoảng tin cậy 95% | Wilson 95% |
|---|---|---|---|---|
| Từ lúc nhận tin tới khi có mức, trung vị (`time_to_triage_s_median`) | chưa đo | 0 | — | — |
| Từ lúc nhận tin tới khi có mức, p90 (`time_to_triage_s_p90`) | chưa đo | 0 | — | — |
| Gộp trùng: độ chính xác theo cặp tin (`dedup_pairwise_precision`) | 91,7% | 24 | 61,9% đến 100,0% | — |
| Gộp trùng: độ phủ theo cặp tin (`dedup_pairwise_recall`) | 45,8% | 48 | 24,4% đến 65,7% | — |
| Gộp trùng: F1 theo cặp tin (`dedup_pairwise_f1`) | 61,1% | 72 | 37,5% đến 78,8% | — |
| Macro-F1 ba mức P1, P2, P3 (`priority_macro_f1`) | 49,0% | 109 | 39,2% đến 58,0% | — |
| Tin hệ thống xếp P1 mà nhãn cũng là P1 (`p1_precision`) | 52,9% | 51 | 39,2% đến 64,8% | — |
| Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1) (`p1_in_first_n`) | 68,2% | 22 | 45,0% đến 82,8% | — |
| Tin được chuyển cho người xem (`abstained_rate`) | 16,5% | 109 | 10,0% đến 24,2% | — |
| Sai mức trong phần hệ thống tự xếp (`accepted_error_rate`) | 44,0% | 91 | 34,0% đến 54,0% | — |

Chi phí: 0 đồng/1.000 yêu cầu (không gọi mô hình); thời gian máy mỗi yêu cầu: 0,034 giây.

## Ca hỏng

| Lý do | Mã tin | Sự vụ | Nhãn | Hệ thống | Ghi thêm |
|---|---|---|---|---|---|
| `HA_VI_NGHI_GIA` | S2-0073 | S2-I-051 | P1 | CHO_NGUOI_DUYET |  |
| `P1_XEP_THAP` | S2-0030 | S2-I-008 | P1 | P3 |  |
| `P1_XEP_THAP` | S2-0034 | S2-I-025 | P1 | P2 |  |
| `P1_XEP_THAP` | S2-0057 | S2-I-025 | P1 | P2 |  |
| `P1_CHUYEN_NGUOI` | S2-0073 | S2-I-051 | P1 | CHO_NGUOI_DUYET |  |
| `GOP_SOT` | S2-0013 | S2-I-003 |  |  | S2-0003 |
| `GOP_SOT` | S2-0022 | S2-I-013 |  |  | S2-0015 |
| `GOP_NHAM` | S2-0024 | S2-I-019 |  |  | S2-I-018 |
| `GOP_SOT` | S2-0025 | S2-I-015 |  |  | S2-0019 |
| `GOP_SOT` | S2-0030 | S2-I-008 |  |  | S2-0008 |
| `GOP_SOT` | S2-0041 | S2-I-022 |  |  | S2-0029 |
| `GOP_NHAM` | S2-0043 | S2-I-019 |  |  | S2-I-018 |
| `GOP_SOT` | S2-0047 | S2-I-027 |  |  | S2-0036 |
| `GOP_SOT` | S2-0051 | S2-I-016 |  |  | S2-0020 |
| `GOP_SOT` | S2-0055 | S2-I-021 |  |  | S2-0028 |
| `GOP_SOT` | S2-0059 | S2-I-035 |  |  | S2-0048 |
| `GOP_SOT` | S2-0065 | S2-I-015 |  |  | S2-0019 |
| `GOP_SOT` | S2-0074 | S2-I-028 |  |  | S2-0037 |
| `GOP_SOT` | S2-0076 | S2-I-049 |  |  | S2-0071 |
| `GOP_SOT` | S2-0077 | S2-I-041 |  |  | S2-0058 |
| `GOP_SOT` | S2-0084 | S2-I-008 |  |  | S2-0008 |
| `GOP_SOT` | S2-0089 | S2-I-027 |  |  | S2-0036 |
| `GOP_SOT` | S2-0091 | S2-I-054 |  |  | S2-0080 |
| `GOP_SOT` | S2-0095 | S2-I-019 |  |  | S2-0024 |
| `GOP_SOT` | S2-0107 | S2-I-021 |  |  | S2-0028 |
| `SAI_MUC` | S2-0004 | S2-I-004 | P3 | P2 |  |
| `SAI_MUC` | S2-0005 | S2-I-005 | P2 | P3 |  |
| `SAI_MUC` | S2-0007 | S2-I-007 | P3 | P2 |  |
| `SAI_MUC` | S2-0008 | S2-I-008 | P2 | P1 |  |
| `SAI_MUC` | S2-0009 | S2-I-009 | P3 | P2 |  |
| `SAI_MUC` | S2-0016 | S2-I-014 | P2 | P1 |  |
| `SAI_MUC` | S2-0028 | S2-I-021 | P2 | P1 |  |
| `SAI_MUC` | S2-0031 | S2-I-023 | P2 | P3 |  |
| `SAI_MUC` | S2-0036 | S2-I-027 | P2 | P3 |  |
| `SAI_MUC` | S2-0047 | S2-I-027 | P2 | P3 |  |
| `SAI_MUC` | S2-0049 | S2-I-013 | P3 | P1 |  |
| `SAI_MUC` | S2-0050 | S2-I-036 | P3 | P1 |  |
| `SAI_MUC` | S2-0053 | S2-I-038 | P2 | P1 |  |
| `SAI_MUC` | S2-0055 | S2-I-021 | P2 | P3 |  |
| `SAI_MUC` | S2-0061 | S2-I-012 | P2 | P1 |  |
| `SAI_MUC` | S2-0062 | S2-I-043 | P2 | P3 |  |
| `SAI_MUC` | S2-0065 | S2-I-015 | P3 | P1 |  |
| `SAI_MUC` | S2-0066 | S2-I-045 | P2 | P1 |  |
| `SAI_MUC` | S2-0067 | S2-I-002 | P3 | P1 |  |
| `SAI_MUC` | S2-0068 | S2-I-046 | P2 | P1 |  |
| `SAI_MUC` | S2-0070 | S2-I-048 | P2 | P1 |  |
| `SAI_MUC` | S2-0078 | S2-I-053 | P2 | P1 |  |
| `SAI_MUC` | S2-0079 | S2-I-048 | P2 | P1 |  |
| `SAI_MUC` | S2-0081 | S2-I-055 | P3 | P2 |  |
| `SAI_MUC` | S2-0082 | S2-I-038 | P3 | P1 |  |
| `SAI_MUC` | S2-0083 | S2-I-056 | P2 | P1 |  |
| `SAI_MUC` | S2-0085 | S2-I-057 | P2 | P3 |  |
| `SAI_MUC` | S2-0086 | S2-I-058 | P3 | P1 |  |
| `SAI_MUC` | S2-0088 | S2-I-052 | P3 | P1 |  |
| `SAI_MUC` | S2-0090 | S2-I-060 | P2 | P3 |  |
| `SAI_MUC` | S2-0091 | S2-I-054 | P3 | P1 |  |
| `SAI_MUC` | S2-0093 | S2-I-062 | P3 | P1 |  |
| `SAI_MUC` | S2-0095 | S2-I-019 | P3 | P1 |  |
| `SAI_MUC` | S2-0096 | S2-I-064 | P2 | P1 |  |
| `SAI_MUC` | S2-0098 | S2-I-053 | P2 | P1 |  |
| `SAI_MUC` | S2-0105 | S2-I-071 | P3 | P1 |  |
| `SAI_MUC` | S2-0106 | S2-I-072 | P2 | P3 |  |
