# Thẻ mô hình (Model Card) — Kairos

**Trạng thái**: Bản nháp GĐ1, đối chiếu lại với mã ngày 24/12/2026 (chờ Vai A duyệt; số đo chính thức điền ở F28 T026 sau khi F24 có bảng `ket-qua` trên tập giữ riêng đóng băng).

**Cấu hình Chung kết**: `CUUNAN_MODE=OFFLINE`, `CUUNAN_LLM_PROVIDER=none` (`infra/offline/demo.env`). Hệ thống chạy chỉ bộ quy tắc, không gọi mô hình ngôn ngữ nào; mọi tin mang nhãn nguồn `rules`. Vai A chọn ngày 24/12/2026 (`specs/007-typed-extraction/research.md` R-07).

**Nguyên tắc**: Không dùng số đo trên tập phát triển để công bố như kết quả; mọi ngưỡng chưa đo trên tập giữ riêng đều gắn nhãn `[Mục tiêu]` (AG8).

---

## 1. Thành phần hệ thống

Hệ thống **Kairos** là kiến trúc lai có máy trạng thái tất định; **AI đề xuất, người chỉ huy quyết định**:

1. **Bộ trích xuất quy tắc (`cuunan.extraction.rules` + `cuunan.nlp`)**: chạy hoàn toàn ngoại tuyến, tất định, là phương án dự phòng bắt buộc khi không có mô hình và là lưới an toàn hợp nhất theo chiều bảo toàn nguy hiểm tính mạng.
2. **Mô hình ngôn ngữ cục bộ (Ollama), tùy chọn, tắt trong buổi demo Chung kết**: trích xuất trường có cấu trúc (`LlmFields`) qua schema Pydantic v2 và validator ngữ nghĩa ở chế độ OFFLINE hoặc ONLINE; không tự quyết định mức ưu tiên hay phân công. Khi không có mô hình, bộ quy tắc làm toàn bộ phần này.
3. **Mô hình ngôn ngữ đám mây (tùy chọn, chỉ ở ONLINE, tắt trong demo)**: hỗ trợ chuyển cấp các ca khó có độ tin cậy thấp khi quản trị bật chế độ ONLINE; mọi văn bản gửi ra ngoài phải qua bước che SĐT (`redact_phones`), che tên người (`mask_for_external`) và luật chặn `POL-003`.
4. **Công thức xếp mức đa tiêu chí & sàn P1 (`cuunan.triage`)**: quy tắc tính mạng (sàn P1) + công thức điểm đa tiêu chí tất định + ngưỡng từ chối (`CHO_NGUOI_DUYET`). Chỉ con người được hạ mức P1 (AG4).
5. **Bộ giải điều động (`cuunan.dispatch`, VROOM / `pyvroom`)**: tối ưu gán đội cứu hộ và tuyến tiếp cận; đầu ra luôn ở trạng thái `DE_XUAT` chờ người chỉ huy duyệt qua `interrupt()`.
6. **Bộ luật chính sách (`cuunan.policy`)**: kiểm soát tác dụng phụ và ghi vết vào nhật ký quyết định băm nối chuỗi SHA-256. Đang chạy 15 luật, chi tiết ở `docs/POLICY.md`:
   - POL-001 hạ mức P1; POL-002 tin gửi người dân; POL-003 gọi mô hình đám mây; POL-004 giao nhiệm vụ; POL-005 bác bỏ sự vụ;
   - POL-006 gửi báo cáo ra ngoài; POL-007 gọi dịch vụ bản đồ; POL-008 đặt "đã xác minh"; POL-009 hứa giờ đến; POL-010 định tuyến sự vụ chưa kiểm chứng;
   - POL-011 làm mới dữ liệu demo; POL-012 tin điểm danh; POL-013 đổi chế độ vận hành; POL-019 gửi thẻ việc an ninh tới bàn 113 mô phỏng; POL-024 bật lại tự động hóa.
7. **Bộ phận tùy chọn khác, mặc định tắt và tắt trong demo**: mô tả ảnh (`CUUNAN_VISION_PROVIDER`), phiên âm tin thoại (`CUUNAN_ASR_ENGINE`), so khớp theo nghĩa để gắn cờ trùng (`CUUNAN_DEDUP_EMBED_PROVIDER`). Cả ba chỉ gọi mô hình trên chính máy này.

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
| Bộ trích xuất quy tắc + chuẩn hóa tiếng Việt | `rules` + `vi-norm-2026.12.11` | Nội bộ dự án | Cục bộ (OFFLINE) | **Dùng ở Chung kết** (`rules`); cũng là lưới an toàn khi bật mô hình |
| Người đọc thứ hai: hồi quy logistic trên n-gram ký tự và từ | `second-reader-1`, `backend/src/cuunan/extraction/second_reader.py` | Nội bộ dự án | Cục bộ (OFFLINE) | **Dùng ở Chung kết** (Vai A chốt ngày 25/12/2026). Đây là thống kê học máy, không phải quy tắc. Chỉ chuyển một tin P3 sang người trực, không đặt hay hạ mức. Học từ 420 tin do AI viết, nhãn do AI gán, chưa thử với tin thật (`specs/007-typed-extraction/research.md` R-10) |
| `qwen3:1.7b` (Ollama) | digest `8f68893c685c`…, Q4_K_M | Apache-2.0 | Cục bộ (OFFLINE) | **Tắt ở Chung kết.** Đã dùng trên máy dev để đo và làm nóng bộ đệm S1 (`live` / `cached`). Là mô hình khai ở `CUUNAN_OLLAMA_MODEL` |
| `gemma4:e4b` (Ollama) | Mô hình chính theo ADR-0006 | Apache-2.0 | Cục bộ | **Tắt ở Chung kết.** Chưa đo với văn bản. Đã đo phần đọc ảnh trên một máy dev ngày 02/01/2027, ảnh tổng hợp của bộ phát triển: chưa đủ tin về mực nước (`specs/021-image-intake/research.md` R-01) |
| Mô hình đám mây (`anthropic`, hoặc dịch vụ tương thích OpenAI) | Cấu hình `CUUNAN_LLM_PROVIDER` | Thương mại (API ngoài) | Máy chủ ngoài | **Chưa dùng**; tùy chọn, chỉ ở ONLINE, tắt trong demo; khi bật luôn qua `POL-003` + `mask_for_external` |
| Mô hình nhúng câu, phiên âm (`bge-m3`, faster-whisper) | Tên mặc định trong `backend/src/cuunan/config.py` | Vai A đối chiếu khi kéo về | Cục bộ | **Chưa dùng**: hai bộ phận tắt mặc định, chưa có lượt đo nào với mô hình thật |
| Bộ giải VROOM (`pyvroom`) | Khóa trong `backend/uv.lock` | BSD-2-Clause | Cục bộ (OFFLINE) | Dùng cho đề xuất điều động (fallback tham lam khi môi trường thiếu thư viện) |

**Khi nào được bật mô hình cục bộ.** Chỉ để trình diễn riêng, ngoài phần chấm chính, bằng `COMPOSE_PROFILES=web,ollama CUUNAN_LLM_PROVIDER=ollama bash infra/offline/start.sh`. Mô hình được gọi khi đó là `CUUNAN_OLLAMA_MODEL=qwen3:1.7b`. Lý do không bật trong buổi thi: trên tập phát triển S1, bật mô hình nhỏ này làm mức ưu tiên kém đúng hơn và nhiều tin phải chờ người hơn so với chỉ quy tắc; bộ quy tắc đã được chỉnh trên S1 nên phép so có lợi cho quy tắc (`specs/007-typed-extraction/research.md` R-07).

**Các lượt đo đã chạy.** Đều trên tập phát triển hoặc hiệu chuẩn nên không trích số ở đây; số và ca hỏng nằm trong tệp nguồn.

| Ngày | Phép đo | Mô hình thật | Nhãn nguồn | Tệp nguồn |
|---|---|---|---|---|
| 11/12/2026 | 21 ca tiếp nhận | `qwen3:1.7b` | `live` | `eval/results/2026-12-11-mo-hinh-cuc-bo.md` |
| 23/12/2026 | Phát lại S1, 77 tin | Không có | `rules` | `specs/007-typed-extraction/research.md` R-07 |
| 23/12/2026 | Phát lại S1, 77 tin | `qwen3:1.7b` | `cached` | `specs/007-typed-extraction/research.md` R-07 |
| 11, 22 và 23/12/2026 | 24 ca chèn lệnh | Không có; `qwen3:1.7b` | `rules`; `live` | `eval/README.md` |
| 11/12/2026 | 5 ca viết lại báo cáo | `qwen3:1.7b` | `live` | `eval/README.md` |
| 30/12/2026 | 119 ca bộ ca phát triển (F24 T005) | Không có | `rules` | `eval/README.md` |
| 30/12/2026 | 10 kịch bản đầu–cuối, `pass^5` (F24 T039) | `qwen3:1.7b` | `live` | `eval/results/2026-12-30-pass5/report.md` |
| 30/12/2026 | 5 ca viết lý do xếp mức (F11 T020) | Không có; `qwen3:1.7b` | `rules`; `live` / `rules` (rơi mẫu an toàn) | `eval/README.md` |
| 30/12/2026 | 8 cặp gộp trùng biên (F09 T041) và 8 ca diễn giải điều động (F14 T031) | Không có; `qwen3:1.7b` | `rules`; `live` / `rules` (rơi mẫu an toàn) | `eval/README.md` |
| 30/12/2026 | 2 tin gõ trực tiếp qua API đo thời gian hàng đợi (F07 T020) | `qwen3:1.7b` | `live` | `specs/007-typed-extraction/research.md` R-04 |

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
- **Không đạt ngưỡng an toàn trên tập giữ riêng**: đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà (02/01/2027, chế độ `kham-pha`, đã chạm điều kiện dừng của `eval/PROTOCOL.md` mục 6). Số, nguyên nhân và giới hạn ở `eval/results/2027-01-02-do-mot-lan.md`. Bảng ở mục 5 giữ nhãn `[Mục tiêu]` cho tới khi nhãn có người rà.
- **Chất lượng trên tiếng Việt thực địa chưa đo**: mọi tin đang có đều là tin tổng hợp. Chưa có số nào trên tin thật của người dân.
- **Tiếng Việt thực địa không dấu & chữ nhập nhằng**: Hệ thống cố ý không đoán dấu cho các chữ nhập nhằng (`ba tôi`, `năm nay`, `hông`) để tránh đổi sai nhóm dễ tổn thương; các ca mơ hồ được giữ nguyên hoặc chuyển người duyệt.
- **Vùng ngập của S1 là ảnh vệ tinh, nhưng chưa giúp được nhiều**: từ 31/12/2026, S1 dùng lớp ngập thật Copernicus EMSR848 (ảnh Sentinel-1). Tin thường chỉ cho biết vị trí tới cấp xã, nên lớp này chưa làm tăng độ tin cậy của sự vụ nào; hộ nằm ngoài vùng ngập trên ảnh không có nghĩa là hộ khô. Các kịch bản khác vẫn dùng vùng tổng hợp, chỉ để kiểm thử và minh họa.
- **Môi trường Windows có chính sách kiểm soát ứng dụng**: Một số thư viện biên dịch native (`_vroom`, `ormsgpack`) có thể bị chặn cục bộ trên máy cá nhân; kiểm chứng đầy đủ chạy trên Linux CI và máy demo chuẩn.

---

## 7. Ca hỏng đã biết

### 7.1 Ba lỗi an toàn biết ngày 10/12/2026

Cả ba đã sửa trong mã. Mỗi lỗi có kiểm thử chạy lại ở CI để không tái phát.

| Lỗi | Tính năng | Trạng thái | Kiểm thử giữ lại |
|---|---|---|---|
| Hệ thống tự hạ P1 khi xếp lại (tin sau báo nước rút nhưng người vẫn kẹt) | F11, F01 | Đã sửa ở PR #46: mức giữ P1, bàn trực thấy đề nghị hạ và người quyết (POL-001) | `backend/tests/test_center_flow.py::test_system_retriage_cannot_downgrade_p1`, `backend/tests/test_human_review.py::test_floor_hold_then_human_downgrade` |
| Sự vụ P1 kẹt sau khi leo thang | F01, F13 | Đã sửa ở PR #46: hệ thống không tự leo thang; người chỉ huy trả được sự vụ về hàng chờ | `backend/tests/test_center_flow.py::test_p1_without_team_stays_triaged_with_one_alert`, `backend/tests/test_human_review.py::test_commander_returns_escalated_to_commune_queue` |
| Khi thiếu đội, hai P2 chiếm chỗ một P1 | F14 | Đã sửa: P1 được giao trước, P2 chỉ nhận phần còn lại | `backend/tests/test_dispatch.py::test_two_p2_next_to_the_team_never_displace_one_far_p1`, `backend/tests/test_dispatch.py::test_many_p2_never_outweigh_one_p1` |

### 7.2 Chưa sửa

Hai ca chữ viết từng nằm ở đây đã sửa ngày 02/01/2027: chữ kéo dài ("cứuuuu với nuocccc dâng tới cổ rồi", `backend/tests/test_casual_typing.py`) và người già tự xưng "bà", chân yếu, không leo lên được (`backend/tests/test_rules_cannot_move.py`).

- **F07 — Mô hình nhỏ bịa chi tiết (chỉ khi bật mô hình)**: `qwen3:1.7b` từng gắn "trẻ sơ sinh", "5 người" cho tin không nói vậy (`eval/README.md`, lượt đo ngày 23/12/2026). Nhóm dễ tổn thương và nguy cơ được đối chiếu lại với chữ của tin (`backend/src/cuunan/extraction/grounding.py`). Số người mà chỉ mô hình nói ra, tin không có con số nào đếm người, thì sự vụ chờ người duyệt (từ `mcda-v8`).
- **F08 — Địa chỉ chỉ có tên thôn hoặc mốc dân gian ngoài danh bạ**: khi tin không có tọa độ GPS, Plus Code và tên xã rõ ràng, vị trí chỉ đạt mức `KHONG_RO` hoặc rơi về tâm xã với bán kính bất định lớn; cán bộ trực phải gọi lại và ghim bản đồ.
- **F11 — Tin vừa báo "đã an toàn" vừa báo nguy hiểm**: hệ thống đánh dấu `partly_safe` và không tự xếp là tin đã an toàn. Tin không rõ ai đang nói thì vẫn cần người đọc. Ca hàng xóm an toàn, nhà mình còn người trên mái đã có trong `eval/cases/loi-da-biet.yaml`.

---

## 8. Phiên bản

Bảng phiên bản sinh tự động từ nhật ký quyết định đã kiểm chứng chuỗi băm và hằng số khai trong mã nằm tại [docs/minh-bach/phien-ban.md](./phien-ban.md) (sinh bằng `uv run --project backend python tools/transparency_pack.py versions`).
