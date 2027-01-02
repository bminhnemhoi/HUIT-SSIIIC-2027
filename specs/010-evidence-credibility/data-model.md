# Mô hình dữ liệu (Phase 1): F10 — Sổ bằng chứng và điểm tin cậy

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Trường nào đã có trong mã thì ghi đúng tên trong mã. Trường hay kiểu mới được ghi "(mới)".

## 1. `EvidenceItem` (đã có, thuộc F01; `backend/src/cuunan/domain/models.py:148-161`)

| Trường | Kiểu | Ràng buộc | F10 dùng thế nào |
|---|---|---|---|
| `evidence_id` | chuỗi | tự sinh | trích trong lý do xếp mức (F11) |
| `type` | `EvidenceType` | một trong 8 giá trị (GĐ1: 9; GĐ2+: 10) | xem bảng 2 |
| `detail` | chuỗi tiếng Việt | — | mô tả cho người đọc; GĐ1 ghi "đã thay bởi vị trí ghim" khi bị thay |
| `source` | chuỗi tiếng Việt | — | nguồn; GĐ0 đổi "lớp ngập synthetic" và tên thư viện sang lời nghiệp vụ |
| `at` | thời điểm | — | thời điểm sinh, hoặc thời điểm nhận tin |
| `callback_result` | `CallbackResult` hoặc rỗng | bắt buộc khi và chỉ khi `type` = `goi_lai` (validator dòng 158) | nhãn xác minh, thành phần gọi lại |
| `weight` | số trong [−1; 1] | mặc định 0 | GĐ0 bắt đầu đặt giá trị: đóng góp của mục vào C, để giải trình |

## 2. Loại bằng chứng và trọng số

| `EvidenceType` | Sinh khi | Trọng số đặt vào `weight` | Thành phần C |
|---|---|---|---|
| `bao_cao_doc_lap` | mỗi tin gắn vào sự vụ | 0 (đóng góp tính theo số nguồn, không theo từng tin); tin chia sẻ lại ghi rõ "không tính là nguồn độc lập" | nguồn độc lập |
| `vung_ngap` | tọa độ nằm trong một vùng của lớp ngập | 0,20 nếu vùng là quan trắc và vị trí ở cấp tọa độ hoặc số nhà (GĐ1); 0 nếu là tổng hợp, vị trí gần đúng hoặc đã bị thay | khớp hiểm họa |
| `mua` (GĐ1) | lượng mưa 6 giờ lưu sẵn của xã vượt ngưỡng | 0,20 (không cộng dồn với vùng ngập) | khớp hiểm họa |
| `nhat_quan_noi_tai` | vị trí giải được (khác "không rõ") | 0,15 | nhất quán |
| `goi_lai` | cán bộ ghi kết quả gọi lại | +0,30 xác nhận; −0,30 sai thông tin; 0 với đã an toàn, chưa liên lạc được | gọi lại (lần có thông tin gần nhất) |
| `mau_thuan` | tin nói đã an toàn | −0,30 | mâu thuẫn |
| `anh` | ảnh (F21) | 0; không có máy dò nội dung do AI tạo | — |
| `doi_hien_truong` (GĐ1) | cán bộ ghi lời đội báo về, hoặc đội bấm "Đã đưa ra an toàn" trên thẻ (F15) | 0; tính là một nguồn trực tiếp, hai người ghi lời cùng một đội vẫn là một nguồn | nguồn độc lập |
| `ho_so_ho` (GĐ1) | sự vụ kiểm tra mở từ sổ hộ hay ô im lặng (F38, kênh `ra_soat`) | 0; không phải nguồn | không |
| `nguoi_tai_cho` (mới, GĐ1) | tổ trưởng, trưởng thôn xác nhận | 0; tính là một nguồn trực tiếp | nguồn độc lập |
| `ban_do_tinh_nguyen` (mới, GĐ2+) | một dòng bản đồ tình nguyện (F36) khớp sự vụ | 0; tính là một nguồn GIÁN TIẾP (`SourceTally.indirect`) | nguồn độc lập (trần 0,6 khi chỉ có nguồn gián tiếp) |

Ghi chú về `ban_do_tinh_nguyen` (Q7 trên PR #44):

- Khóa người quan sát là mã nguồn bản đồ, không kèm mã dòng, để nhiều dòng của cùng một bản đồ không thành nhiều nguồn.
- `detail` ghi tên nguồn và mức.
- KHÔNG gắn `is_reshare`: dòng bản đồ được tính là nguồn gián tiếp, không vào `SourceTally.excluded`.
- C thấp hơn không hạ P1; sàn P1 thuộc F01.

`weight` chỉ để giải trình trên bàn trực. C luôn tính theo công thức ở mục 3, không cộng `weight`.

## 3. Điểm tin cậy C (đã có; `backend/src/cuunan/fusion/evidence.py:81-108`)

```text
C = clamp(0,20 + 0,30·nguồn_độc_lập + 0,20·khớp_hiểm_họa + 0,15·nhất_quán + 0,30·gọi_lại − 0,30·mâu_thuẫn, 0, 1)

nguồn_độc_lập = 0 nếu n ≤ 1; 0,6 nếu n = 2; 1 nếu n ≥ 3
                (GĐ0: n không tính tin chia sẻ lại; GĐ1: n theo người quan sát gốc, tối đa 0,6 khi chỉ có nguồn gián tiếp)
khớp_hiểm_họa = 1 nếu có bằng chứng vung_ngap (GĐ1: hoặc mua) có weight > 0, ngược lại 0     ← GĐ0 đổi
nhất_quán     = 1 nếu có nhat_quan_noi_tai
gọi_lại       = theo lần gọi lại có thông tin gần nhất: +1 xác nhận, −1 sai thông tin, 0 khác  ← GĐ0 đổi
mâu_thuẫn     = 1 nếu có mau_thuan
```

Các thành phần được ghi vào bản ghi `TRIAGE` (khóa `credibility_parts`) như hiện nay. C làm tròn 3 chữ số.

## 4. `VerificationStatus` (mới; GĐ0 đặt ở `backend/src/cuunan/fusion/evidence.py`)

| Giá trị | Nhãn tiếng Việt | Điều kiện (xét bằng chứng `goi_lai` theo `at`, bỏ qua `chua_lien_lac_duoc`) |
|---|---|---|
| `chua_xac_minh` | chưa xác minh | không có lần gọi lại có thông tin |
| `da_xac_minh` | đã xác minh bằng gọi lại | lần có thông tin gần nhất là `xac_nhan` |
| `goi_lai_bao_sai` | gọi lại báo sai thông tin | lần có thông tin gần nhất là `sai_thong_tin` |
| `da_an_toan` | gọi lại: đã an toàn | lần có thông tin gần nhất là `da_an_toan` |

- Không ai đặt tay được nhãn này; nhãn chỉ tính từ sổ.
- `nguoi_tai_cho` và `doi_hien_truong` không đổi nhãn (I2).
- I2 ở hàm chuyển vẫn dùng `Incident.has_successful_callback` (`backend/src/cuunan/domain/models.py:218-223`). Hàm này
  lỏng hơn nhãn, vì chỉ cần từng có một lần xác nhận, kể cả khi lần sau báo sai thông tin. Vì vậy nhãn và I2 không mâu thuẫn: không thể có
  nhãn `da_xac_minh` mà I2 lại chặn.

## 5. Lớp ngập lưu sẵn (đã có `FloodLayer`, `FloodZone`; `backend/src/cuunan/geo/coords.py:58-93`)

| Thuộc tính trong tệp | Trường | GĐ | Mặc định khi thiếu |
|---|---|---|---|
| `zone_id` | `zone_id` | có | `zone-<i>` |
| `source` | `source` | có | `unknown` |
| `depth_class` | `depth_class` | có | rỗng |
| `source_type` | `source_type` (mới) | GĐ0 | `tong_hop` (không tính) |
| `provider` | `provider` (mới) | GĐ1 | rỗng |
| `captured_at` | `captured_at` (mới) | GĐ1 | rỗng |
| `attribution` | `attribution` (mới) | GĐ1 | rỗng |
| (cấp lớp) `coverage` | `coverage` (mới) | GĐ1 | rỗng, tức là không có vùng phủ: điểm ngoài mọi vùng thì không kết luận |

## 6. Trường nhãn kịch bản (mới, GĐ1; dùng ở S2–S4, F04 và F24)

Hai trường nằm trong dòng nhãn của tin (`labels.jsonl`), bộ kiểm `data/tools/check_scenario.py` chấp nhận và kiểm dạng.

| Trường trên mỗi tin | Giá trị | Ý nghĩa |
|---|---|---|
| `observer_id` | chuỗi bí danh, ví dụ `OBS-012` | người thực sự thấy sự việc; các tin cùng `observer_id` là một nguồn |
| `source_kind` | `truc_tiep`, `gian_tiep`, `chia_se_lai`, `dong_loat`, `bao_sai` | nhãn vàng cho cách đếm nguồn (SC-005, SC-006) |

Cả hai trường là tùy chọn; S1 không có hai trường này và vẫn hợp lệ.

## 7. Hợp đồng mới ở GĐ1

- **`SourceTally` (mới)**: `direct` (số nguồn trực tiếp), `indirect` (số nguồn gián tiếp), `excluded` (danh sách
  `report_id` kèm lý do `chia_se_lai`, `trung_chu` (gồm tin chép sửa vài chữ, AC-F10-22), `trung_anh` (F21 AC-F21-09), `dong_loat`, `bao_sai`). Validator: `direct + indirect` bằng số
  khóa người quan sát khác nhau; không tin chia sẻ lại nào nằm ngoài `excluded`.
- **`SourceFlag` (mới)**: `kind` (`dong_loat` hoặc `so_tung_bao_sai`), `report_ids`, `at`. Validator: không có trường mức
  hay trạng thái.
- **`CallbackAnswers` (mới)**: `who`, `where`, `people` (1–500), `danger`. Validator: bắt buộc khi kết quả là
  `xac_nhan` hoặc `sai_thong_tin`; số điện thoại trong chữ tự do được che trước khi ghi nhật ký.

## 8. Chuyển trạng thái F10 dựa vào (không thêm mới)

`CLUSTERED → UNCONFIRMED` (hệ thống) · `UNCONFIRMED → CONFIRMED` (người ghi gọi lại, I2) · `CONFIRMED → TRIAGED`
(hệ thống) · `TRIAGED → REVIEW` (gọi lại sai thông tin, F13) · `STALE → TRIAGED` (gọi lại xác nhận, F13).
