# ADR-0007: Chính sách giấy phép — không AGPL, GPL hay NC trong sản phẩm

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; Backend/điều phối; AI/dữ liệu; Frontend/bản đồ
- **Liên quan:** hiến pháp nguyên tắc IX, X; `AGENTS.md` mục 5; báo cáo mục 7.1, 7.5; đề án mục 4.1 (A10)

## Bối cảnh và vấn đề

BTC HUIT SSIIC 2026 có quyền kiểm tra mã nguồn. Sau cuộc thi, sản phẩm hướng tới thí điểm với cơ quan nhà
nước và có thể thương mại hóa. Nhiều thành phần hấp dẫn cho bài toán (phobert-base-v2, Ultralytics YOLO,
openrouteservice, Ushahidi, Redis 8, Arize Phoenix, các bộ dữ liệu khủng hoảng) dùng giấy phép copyleft
mạnh, giấy phép nguồn có điều kiện hoặc phi thương mại. Câu hỏi: được dùng giấy phép nào, ở đâu?

## Yếu tố quyết định

- An toàn khi BTC kiểm tra mã nguồn; không vi phạm điều khoản của bên thứ ba.
- Giữ quyền chọn giấy phép cho mã của đội về sau.
- Không phải mở mã của dịch vụ khi chạy qua mạng (AGPL).
- Quy tắc đơn giản để mọi thành viên và agent áp dụng được.

## Các phương án đã xem xét

1. Không có chính sách, xét từng trường hợp.
2. **Danh sách cho phép trong mã sản phẩm, danh sách cấm, và vùng cách ly** cho công cụ phát triển và dữ liệu
   đánh giá.
3. Cho phép mọi giấy phép mã nguồn mở, kể cả copyleft.

## Quyết định

Chọn **phương án 2**.

**Trong mã sản phẩm (`backend/`, `web/`, ảnh container phát hành):**

| Nhóm | Giấy phép | Quy tắc |
|---|---|---|
| Cho phép | MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause, PostgreSQL, ISC, 0BSD, Python-2.0 | Dùng tự do, ghi vào khai báo phụ thuộc |
| Cần duyệt riêng | MPL-2.0, LGPL, EPL, mọi giấy phép không có mã SPDX chuẩn | Chỉ dùng khi không sửa mã và có lý do; trưởng nhóm duyệt trong pull request |
| Cấm | AGPL, GPL (nhúng vào mã), SSPL, BSL, Elastic License, RSAL, Commons Clause, mọi giấy phép NC hoặc ND, kho không có giấy phép | Không dùng; CI thất bại khi phát hiện |

**Ngoại lệ có điều kiện:**

- Thành phần GPL chạy nguyên bản như phần mở rộng hoặc dịch vụ riêng, không sửa, không liên kết vào mã
  sản phẩm: PostGIS (phần mở rộng Postgres); Nominatim nếu dùng. Đây là suy luận chung, không phải tư vấn
  pháp lý.
- Công cụ phát triển không đi vào sản phẩm (ví dụ serena dùng GPL) được phép trên máy lập trình viên.

**Dữ liệu và mô hình:**

- Dữ liệu CC BY-NC-SA (CrisisMMD, HumAID, CrisisBench, MEDIC, ViLexNorm) chỉ nằm trong `eval/`: đánh giá,
  ví dụ few-shot, mượn hệ nhãn; không huấn luyện mô hình sản phẩm, không phân phối lại.
- Dữ liệu OSM theo ODbL và Open-Meteo theo CC BY 4.0: dùng được, phải ghi công trên giao diện.
- Dữ liệu theo CDLA-Permissive-2.0 (số công trình theo ô 200 m, rút từ Microsoft Building Footprints): dùng, sửa và
  phân phối lại được trong sản phẩm, với điều kiện luôn kèm nguyên văn giấy phép
  (`data/reference/nha-theo-o.LICENSE.txt`). Trưởng nhóm duyệt ngày 24/12/2026 (PR #251).
- Trọng số mô hình phải có giấy phép dễ dãi: phobert-base hoặc phobert-large (MIT), **không** phobert-base-v2
  (AGPL-3.0); Gemma 4 và Qwen3.5 (Apache-2.0); Qwen3Guard thay cho Llama Guard 4 (giấy phép riêng).
- Mã, giao diện, dữ liệu và thuật ngữ của dự án tham khảo ban đầu (không có giấy phép) **không** được dùng
  (hiến pháp nguyên tắc X).

**Thay thế đã chốt** (báo cáo mục 7.5): Ultralytics YOLO → VLM zero-shot cộng bộ phân loại tự huấn luyện;
openrouteservice → Valhalla hoặc GraphHopper; VnCoreNLP, dvhcvn → underthesea, `vietnamadminunits` +
`vietnamese-provinces-database`; Redis 8 → Valkey hoặc NATS; Arize Phoenix → Langfuse; Restate → checkpointer
LangGraph, Temporal hoặc DBOS; MinIO → kho tương thích S3 của nhà cung cấp trong nước; Ushahidi, HOT
Field-TM, KoboToolbox, CogniCity, AIDR → chỉ đọc để học mô hình dữ liệu.

**Giấy phép của chính mã nguồn dự án** chưa chọn (`backend/pyproject.toml` ghi "Proprietary — chưa chọn
giấy phép"). Quyết định sẽ được ghi ở một ADR riêng trước khi công bố mã nguồn (dự kiến 1–2/2027).

## Hệ quả

**Tích cực**

- Trả lời trước câu hỏi "có vi phạm giấy phép không" khi BTC kiểm tra mã nguồn.
- Giữ mở mọi lựa chọn giấy phép và mô hình kinh doanh về sau.
- Quy tắc rõ để agent lập trình tự kiểm.

**Tiêu cực và rủi ro**

- Bỏ một số thành phần tốt (phobert-base-v2, YOLO, ORS); phải tự làm hoặc dùng phương án yếu hơn.
- Phụ thuộc bắc cầu trong hệ npm và PyPI có thể lẫn giấy phép bị cấm; cần công cụ kiểm tự động.
- Nhãn giấy phép trên thẻ mô hình Hugging Face đôi khi khác giấy phép trong kho mã; phải đối chiếu cả hai.

## Xác nhận tuân thủ

- Mỗi phụ thuộc mới được ghi tên, phiên bản, giấy phép SPDX và lý do vào `docs/KHAI-BAO-SU-DUNG-AI.md`, mục 4.
- CI (F27) chạy công cụ liệt kê giấy phép cho Python và npm (ví dụ pip-licenses, license-checker; giấy phép
  của chính các công cụ này phải được kiểm trước khi đưa vào CI) và thất bại khi gặp nhóm "Cấm".
- Plan của mọi spec có bảng phụ thuộc mới (cổng CC-09).
- Kiểm tra trước mỗi mốc: không tệp dữ liệu NC nào nằm ngoài `eval/`.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Xét từng trường hợp | Linh hoạt | Không nhất quán; agent không tự kiểm được; dễ lọt AGPL |
| 2. Cho phép, cấm, cách ly | Rõ ràng, kiểm tự động được | Bỏ một số thành phần tốt |
| 3. Mọi giấy phép mở | Nhiều lựa chọn nhất | Rủi ro buộc mở mã dịch vụ; khó thương mại hóa; rủi ro khi BTC kiểm tra |

## Bằng chứng và tham khảo

- [PhoBERT README](https://github.com/VinAIResearch/PhoBERT): phobert-base-v2 dùng AGPL-3.0.
- [ultralytics](https://github.com/ultralytics/ultralytics) (AGPL-3.0);
  [openrouteservice](https://github.com/GIScience/openrouteservice) (GPL-3.0);
  [ushahidi/platform](https://github.com/ushahidi/platform) (AGPL).
- [Redis LICENSE](https://github.com/redis/redis/blob/unstable/LICENSE.txt);
  [Arize Phoenix LICENSE](https://github.com/Arize-ai/phoenix/blob/main/LICENSE);
  [Restate LICENSE](https://github.com/restatedev/restate/blob/main/LICENSE);
  [Langfuse LICENSE](https://github.com/langfuse/langfuse/blob/main/LICENSE) (MIT trừ thư mục `ee/`).
- [CrisisMMD](https://huggingface.co/datasets/QCRI/CrisisMMD) (CC BY-NC-SA 4.0);
  [ViLexNorm](https://aclanthology.org/2024.eacl-long.85).
- [Llama-Guard-4](https://huggingface.co/meta-llama/Llama-Guard-4-12B);
  [Qwen3Guard-Gen-4B](https://huggingface.co/Qwen/Qwen3Guard-Gen-4B) (Apache-2.0).
- [Cuuhomientrung](https://github.com/Cuuhomientrung/cuuhomientrung): không có giấy phép, chỉ học quy trình.
