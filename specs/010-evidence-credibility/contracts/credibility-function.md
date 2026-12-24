# Hợp đồng hàm: sổ bằng chứng và điểm tin cậy (F10)

**Ngày**: 2026-12-10 | **Tệp**: `backend/src/cuunan/fusion/evidence.py` (GĐ1 thêm `backend/src/cuunan/fusion/sources.py` (mới))

Mọi hàm ở đây là hàm thuần hoặc chỉ trả về đối tượng mới. Các hàm tất định, không gọi mạng, không gọi mô hình ngôn ngữ.

## `evidence_for_report(inc, req, flood, now) -> list[EvidenceItem]` (đã có, GĐ0 sửa)

- **Vào**: sự vụ đang gộp, tin đã trích, lớp ngập đã nạp, đồng hồ.
- **Ra**: các bằng chứng mới cho tin này. Hàm không sửa `inc`.
- **Hậu điều kiện**:
  - Có đúng một `bao_cao_doc_lap`, trừ tin kênh `ra_soat` (sự vụ kiểm tra của F38) thì thay bằng đúng một `ho_so_ho`
    (issue #210). Nếu `req.is_reshare` thì `detail` có cụm "chia sẻ lại, không tính là nguồn độc
    lập" (GĐ0, T020).
  - Có `vung_ngap` khi tọa độ nằm trong một vùng và sự vụ chưa có `vung_ngap` còn hiệu lực. Với vùng có `source_type`
    khác `quan_trac`: `source` có cụm "lớp ngập tổng hợp, minh họa" và `weight` = 0. Với vùng quan trắc: `source` ghi
    "bản lưu", nguồn cấp và thời điểm ảnh, `weight` = 0,20 (GĐ0, T006).
  - Không bao giờ sinh bằng chứng phủ định khi điểm ở ngoài mọi vùng hay ngoài vùng phủ (AC-F10-16).
  - `nhat_quan_noi_tai.source` là lời nghiệp vụ ("công cụ vị trí, chuẩn hóa đơn vị hành chính"), không là tên thư viện.

## `credibility(inc) -> tuple[float, dict[str, float]]` (đã có, GĐ0 sửa)

- **Ra**: C trong [0; 1], làm tròn 3 chữ số, và dict 5 khóa `nguon_doc_lap`, `khop_hiem_hoa`, `nhat_quan`, `goi_lai`,
  `mau_thuan`.
- **Hậu điều kiện**:
  - `khop_hiem_hoa` = 1 chỉ khi có `vung_ngap` (GĐ1: hoặc `mua`) với `weight` > 0 (T006).
  - `goi_lai` lấy từ `latest_informative_callback(inc)` (T017).
  - Không đọc mức, U hay nhãn nguồn của tin. Kết quả giống nhau ở ba chế độ.

## `latest_informative_callback(inc) -> CallbackResult | None` (mới, GĐ0)

- Duyệt bằng chứng `goi_lai` theo `at` tăng dần, bỏ `chua_lien_lac_duoc`, trả kết quả cuối. Không có thì trả rỗng.

## `verification_status(inc) -> VerificationStatus` (mới, GĐ0)

- Ánh xạ theo data-model.md mục 4. `VERIFICATION_VI` cho nhãn tiếng Việt.
- **Bất biến**: `verification_status(inc) == da_xac_minh` thì `inc.has_successful_callback` đúng.

## `count_independent_sources(requests) -> int` (mới, GĐ0)

- Đếm số khóa khác nhau trong các tin không phải chia sẻ lại và không thuộc kênh `ra_soat`. Khóa là `contact_ref`,
  thiếu thì dùng `report_id`.
- Gọi từ `merge_into` (`backend/src/cuunan/fusion/dedup.py:217`) và từ `new_incident`. Có thể trả 0.

## `tally_sources(inc, history) -> SourceTally` (mới, GĐ1, `fusion/sources.py`)

- Theo research.md R-08. `history` là chỉ mục theo `contact_ref` của các tin và kết quả gọi lại trong đợt. Chỉ mục này
  dùng cho đồng loạt và cờ số từng báo sai.
- Hậu điều kiện: không bao giờ đổi `inc.triage` hay `inc.state`.

## Bất biến chung (kiểm bằng kiểm thử)

1. C không xuất hiện trong điều kiện của bất kỳ lần chuyển trạng thái nào (I2; `backend/src/cuunan/domain/state_machine.py:66-68`).
2. Sự vụ có luật tính mạng giữ P1 với mọi C (`backend/tests/test_triage.py::test_life_case_stays_p1_for_any_credibility`).
3. Thêm bằng chứng `chua_lien_lac_duoc` không làm C giảm (`backend/tests/test_evidence.py::test_unreachable_after_confirmed_keeps_credibility`).
