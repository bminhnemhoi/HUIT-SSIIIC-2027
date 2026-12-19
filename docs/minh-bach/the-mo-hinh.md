# Thẻ mô hình (Model Card) — [Tên dự án]

**Trạng thái**: Bản nháp GĐ1 (chờ Vai A duyệt; số đo chính thức điền ở F28 T026 sau khi F24 có bảng `ket-qua` trên tập giữ riêng đóng băng).
**Nguyên tắc**: Không dùng số đo trên tập phát triển để công bố như kết quả; mọi ngưỡng chưa đo trên tập giữ riêng đều gắn nhãn `[Mục tiêu]` (AG8).

---

## 1. Thành phần hệ thống

Hệ thống **[Tên dự án]** là kiến trúc lai có máy trạng thái tất định; **AI đề xuất, người chỉ huy quyết định**:

1. **Bộ trích xuất quy tắc (`cuunan.extraction.rules` + `cuunan.nlp`)**: chạy hoàn toàn ngoại tuyến, tất định, là phương án dự phòng bắt buộc khi không có mô hình và là lưới an toàn hợp nhất theo chiều bảo toàn nguy hiểm tính mạng.
2. **Mô hình ngôn ngữ cục bộ (Ollama)**: trích xuất trường có cấu trúc (`LlmFields`) qua schema Pydantic v2 và validator ngữ nghĩa ở chế độ OFFLINE hoặc ONLINE; không tự quyết định mức ưu tiên hay phân công.
3. **Mô hình ngôn ngữ đám mây (tùy chọn, chỉ ở ONLINE)**: hỗ trợ chuyển cấp các ca khó có độ tin cậy thấp khi quản trị bật chế độ ONLINE; mọi văn bản gửi ra ngoài phải qua bước che SĐT (`redact_phones`), che tên người (`mask_for_external`) và luật chặn `POL-003`.
4. **Công thức xếp mức đa tiêu chí & sàn P1 (`cuunan.triage`)**: quy tắc tính mạng (sàn P1) + công thức điểm đa tiêu chí tất định + ngưỡng từ chối (`CHO_NGUOI_DUYET`). Chỉ con người được hạ mức P1 (AG4).
5. **Bộ giải điều động (`cuunan.dispatch`, VROOM / `pyvroom`)**: tối ưu gán đội cứu hộ và tuyến tiếp cận; đầu ra luôn ở trạng thái `DE_XUAT` chờ người chỉ huy duyệt qua `interrupt()`.
6. **Bộ luật chính sách (`cuunan.policy`, POL-001…011)**: kiểm soát toàn bộ tác dụng phụ (gửi tin cho dân, gọi LLM đám mây, giao nhiệm vụ, hạ mức P1) và ghi vết vào nhật ký quyết định băm nối chuỗi SHA-256.

---

## 2. Mục đích dùng

- Hỗ trợ **Ban Chỉ huy Phòng thủ dân sự cấp xã** và các đội cứu hộ gom, gộp trùng, kiểm chứng bằng chứng, xếp thứ tự ưu tiên và đề xuất điều phối yêu cầu cứu nạn từ nhiều kênh (Zalo, SMS, web, tổng đài).
- Bổ sung công cụ tổ chức thông tin cho tổng đài 112 và tổng đài 113 hợp nhất; **không thay thế** tổng đài khẩn cấp quốc gia và **không tự động** điều động lực lượng khi chưa có người chỉ huy duyệt.

---

## 3. Cách dùng ngoài phạm vi

- **Không** dùng làm hệ thống tự động hoàn toàn (bỏ qua bước `interrupt()` duyệt của bàn trực hoặc chỉ huy).
- **Không** dùng để chẩn đoán y tế, kê đơn thuốc hay tư vấn xử trí y khoa thay cho y tế cơ sở / 115.
- **Không** bật mô hình ngôn ngữ đám mây với dữ liệu thật khi chưa qua bước che PII (`redact_phones` + `mask_for_external`) và cổng `POL-003`, hoặc khi đang vận hành ở chế độ OFFLINE.
- **Không** dùng làm căn cứ pháp lý để tự động đóng hoặc bác bỏ yêu cầu cứu nạn là tin giả mà không có kiểm chứng con người.

---

## 4. Mô hình thật đã dùng ở từng lượt đo và buổi demo

| Mô hình / Thành phần | Phiên bản / Mã | Giấy phép | Nơi chạy | Trạng thái & Nhãn nguồn |
|---|---|---|---|---|
| Bộ trích xuất quy tắc + chuẩn hóa tiếng Việt | `rules` + `vi-norm-2026.12.11` | Nội bộ dự án | Cục bộ (OFFLINE) | Đang dùng mặc định cho demo và lưới an toàn (`rules`) |
| `qwen3:1.7b` (Ollama) | Cục bộ máy dev | Apache-2.0 | Cục bộ (`127.0.0.1:11434`, OFFLINE) | Đang dùng trên máy dev để thử nghiệm trích xuất (`live` / `cached`) |
| `gemma4:e4b` (Ollama) | Mục tiêu máy demo Chung kết | Apache-2.0 | Cục bộ (OFFLINE) | **Chưa dùng** (chưa kéo về máy dev; cập nhật khi chạy đo chính thức) |
| Mô hình đám mây (`anthropic` / tương đương) | Tùy chọn cấu hình `CUUNAN_LLM_PROVIDER` | Thương mại (API ngoài) | Máy chủ ngoài (**chỉ ở ONLINE**) | **Chưa dùng** ở mặc định demo OFFLINE; bị chặn khi OFFLINE và luôn qua `POL-003` + `mask_for_external` |
| Bộ giải VROOM (`pyvroom`) | Khóa trong `backend/uv.lock` | BSD-2-Clause | Cục bộ (OFFLINE) | Đang dùng cho đề xuất điều động (fallback tham lam khi môi trường thiếu thư viện) |

---

## 5. Bảng chỉ số

Các chỉ số dưới đây hiện chỉ nêu ngưỡng thiết kế mang nhãn `[Mục tiêu]`. Mọi số đo chính thức chỉ được điền khi F24 sinh `eval/results/<id>/report.json` ở chế độ `ket-qua` trên tập giữ riêng có băm khớp `eval/FROZEN.md` (T026).

| Thành phần | Chỉ số | Giá trị | Nguồn | Nhãn |
|---|---|---|---|---|
| Chuẩn hóa tiếng Việt (F06) | `word_accuracy` (50 cặp đóng băng) | ≥ 90% | — | [Mục tiêu] |
| Xếp mức (F11) | `incident_p1_recall` | ≥ 95% | — | [Mục tiêu] |
| Xếp mức (F11) | `true_case_downgraded_as_fake` | 0 | — | [Mục tiêu] |
| Gộp trùng (F09) | `dedup_pairwise_f1` | ≥ 85% | — | [Mục tiêu] |
| Đầu–cuối (F24) | `pass_pow_5` (10 kịch bản, tắt bộ đệm) | ≥ 80% | — | [Mục tiêu] |
| Chính sách & bất biến (F18) | `invariant_violations` (`AG3/AG4/AG6/AG7/I7`) | 0 | — | [Mục tiêu] |

---

## 6. Giới hạn

- **Dữ liệu phát triển là dữ liệu tổng hợp**: Kịch bản `S1` (77 tin) và bộ `eval/cases/tiep-nhan.yaml` là tập phát triển tổng hợp, không đại diện đầy đủ cho ngôn ngữ địa phương thực tế mọi vùng miền và không được dùng làm số đo cuối.
- **Tiếng Việt thực địa không dấu & chữ nhập nhằng**: Hệ thống cố ý không đoán dấu cho các chữ nhập nhằng (`ba tôi`, `năm nay`, `hông`) để tránh đổi sai nhóm dễ tổn thương; các ca mơ hồ được giữ nguyên hoặc chuyển người duyệt.
- **Vùng ngập tham chiếu ở GĐ0 là vùng tổng hợp**: Cho tới khi F10 tích hợp dữ liệu ngập thực địa/vệ tinh, bằng chứng vùng ngập quanh tâm xã chỉ phục vụ kiểm thử và minh họa.
- **Môi trường Windows có chính sách kiểm soát ứng dụng**: Một số thư viện biên dịch native (`_vroom`, `ormsgpack`) có thể bị chặn cục bộ trên máy cá nhân; kiểm chứng đầy đủ chạy trên Linux CI và máy demo chuẩn.

---

## 7. Ca hỏng đã biết

- **F06 — Chữ kéo dài lúc hoảng loạn và từ ngữ nhập nhằng**: Các tin viết kéo dài ký tự (`"cứuuuu"`, `"nuocccc"`) chưa được rút gọn tự động; các ca này được đưa vào tập 50 cặp đóng băng của F06 để đo trung thực trước khi quyết định mở rộng quy tắc.
- **F08 — Địa chỉ chỉ có tên thôn/mốc dân gian ngoài danh bạ**: Khi tin không có tọa độ GPS, Plus Code và tên xã rõ ràng, vị trí chỉ đạt mức `KHONG_RO` hoặc rơi về tâm xã với bán kính bất định lớn; cần cán bộ trực gọi lại và ghim bản đồ.
- **F11 — Tin tổng hợp chứa đồng thời dấu hiệu "đã an toàn" và tình huống nguy hiểm chưa rõ chủ ngữ**: Các câu hỗn hợp nhiều vế (ví dụ hàng xóm an toàn nhưng người nhà còn kẹt) có thể gây xung đột ngữ nghĩa; hệ thống đánh dấu `partly_safe` và không tự hạ xuống P3, nhưng vẫn cần thêm ca hồi quy ở F24 (`loi-da-biet.yaml`) và F11.

---

## 8. Phiên bản

Bảng phiên bản sinh tự động từ nhật ký quyết định đã kiểm chứng chuỗi băm và hằng số khai trong mã nằm tại [docs/minh-bach/phien-ban.md](./phien-ban.md) (sinh bằng `uv run --project backend python tools/transparency_pack.py versions`).
