# Kế hoạch triển khai (Implementation Plan): F06 — Chuẩn hóa văn bản tiếng Việt

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

**Đầu vào**: `specs/006-vi-text-normalise/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2 (dòng `nlp/`), mục 5; issue #13 mục 6.2, 8, 10

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; `backend/` ở nhánh
`docs/speckit-specs` giống hệt commit này)

## Tóm tắt (Summary)

F06 là bộ chuẩn hóa thuần quy tắc trong `backend/src/cuunan/nlp/normalize.py`. Mã hiện có gấp chữ (`fold`), giải teencode
(`expand_teencode`, từ điển `TEENCODE` 30 mục), tạo dạng so khớp (`normalize_for_match`) cho bộ quy tắc
`extraction/rules.py`, tập từ và Jaccard cho gộp trùng, và che số di động (`redact_phones`, `PiiVault`). GĐ0 thêm một bước
"số và đơn vị" chạy TRƯỚC bước giải teencode (tuổi và tháng viết tắt, chữ đơn sau số, số thập phân) và bước đổi số ghép
viết bằng chữ, kèm kiểm thử cho câu ví dụ, các ca thực địa và ngân sách thời gian khi không có mạng; tổng khoảng 5,5 giờ
của Vai C (kể cả kiểm thử rơi về đường cũ khi một bước mới lỗi). GĐ1 thêm: chuẩn hóa NFC và bỏ ký tự vô hình; mẫu số máy bàn, chữ O và số dính sau dấu chấm; che tên trước lời
gọi mô hình bên ngoài (dùng lại bộ nhận diện tên đang làm ở nhánh `feat/goong-geo`); tập 50 cặp đóng băng với bộ chấm;
hợp đồng `NormalizedText` có cụm từ khóa có dấu, đoạn địa chỉ, dấu vân tay; trả văn bản gốc và bản chuẩn hóa trong chi tiết
sự vụ. Không thêm phụ thuộc mới: chỉ thư viện chuẩn (`re`, `unicodedata`, `hashlib`, `difflib`).

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); không có mã giao diện trong F06 (phần hiển thị thuộc F12)

**Phụ thuộc chính (Primary Dependencies)**: thư viện chuẩn Python (`re`, `unicodedata`, `hashlib`, `difflib`); Pydantic v2 cho hợp đồng `NormalizedText` ở GĐ1 (đã có trong dự án); FastAPI chỉ ở phần trả chi tiết sự vụ của GĐ1 (đã có)

**Lưu trữ (Storage)**: không thêm lưu trữ. `RawMessage.text` trong kho bộ nhớ `backend/src/cuunan/store/` giữ văn bản gốc đã che số; bản chuẩn hóa tính lại khi cần; phiên bản bộ chuẩn hóa ghi vào payload bản ghi `EXTRACT` của nhật ký (`backend/src/cuunan/ledger/`)

**Kiểm thử (Testing)**: pytest `backend/tests/test_normalize.py`, `backend/tests/test_rules_extractor.py`, `backend/tests/test_extraction_service.py`, `backend/tests/test_api.py`, `backend/tests/test_center_flow.py`, `backend/tests/test_normalize_eval.py` (mới); hồi quy bằng `backend/tests/test_eval_cases.py`, `backend/tests/test_dedup.py`, `backend/tests/test_replay.py::test_s1_scenario_safety_bar`. Không cần ca promptfoo vì F06 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux); CI ubuntu-latest

**Loại dự án (Project Type)**: ứng dụng web: backend `backend/src/cuunan/` (F06 nằm ở `nlp/`) + bàn trực `web/` (không đổi trong F06)

**Mục tiêu hiệu năng (Performance Goals)**: ≤ 50 ms cho TỪNG tin (kể cả tin chậm nhất, không dùng phân vị) cho chuẩn hóa cộng phân tích quy tắc, khi không có mạng [Mục tiêu]; đo thử ngoài repo cho thấy dư nhiều lần, nên kiểm thử dùng ngưỡng này nguyên văn mà không lo chập chờn trên CI

**Ràng buộc (Constraints)**: chạy OFFLINE, không vào ra mạng hay đĩa trong bộ chuẩn hóa (AG7); không để số điện thoại hay tên đi ra mô hình bên ngoài (AG6); tất định (cùng đầu vào, cùng phiên bản, cùng đầu ra); không phá kết quả phát lại S1 và 21 ca tiếp nhận; không sửa dòng mẫu số di động `_PHONE` trước khi gộp `feat/goong-geo` (nhánh đó đã đổi mẫu này thành `PHONE` dùng chung)

**Quy mô/Phạm vi (Scale/Scope)**: S1 77 tin, bộ ca tiếp nhận 21 ca, tập chuẩn hóa 50 cặp (GĐ1); tin dài tối đa 4000 ký tự; từ điển teencode khoảng 30 mục, từ điển cụm từ khóa GĐ1 khoảng 100–150 cụm [Mục tiêu]

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/nlp/normalize.py:14` | Mẫu số di động `_PHONE` | Chỉ đầu 3/5/7/8/9; bỏ sót số máy bàn 02, chữ O thay 0, số dính sau "lh." (lookbehind `[\d.]`). Nhánh `feat/goong-geo` đã viết lại thành `PHONE` (có ngoặc, hai dấu cách, "+84 (0)"), chưa gộp |
| `backend/src/cuunan/nlp/normalize.py:19-50` | Từ điển `TEENCODE` | Mục chữ đơn `t`, `m`, `e`, `a`, `c` giải cả khi đứng sau số ("80 t" thành "80 toi", "1.5 m" thành "1 5 minh"); `hong` luôn thành "khong" |
| `backend/src/cuunan/nlp/normalize.py:53-73` | `fold`, `expand_teencode`, `fold_words`, `normalize_for_match` | `_NON_WORD` bỏ cả dấu chấm thập phân; ký tự vô hình (loại Cf) thành khoảng trắng, tách đôi từ; chưa NFC cho văn bản lưu |
| `backend/src/cuunan/nlp/normalize.py:80-89` | `tokens`, `jaccard` cho gộp trùng (F09) | Đổi dạng so khớp làm đổi tập từ; giữ `backend/tests/test_dedup.py` xanh |
| `backend/src/cuunan/nlp/normalize.py:107-139` | `PiiVault`, `redact_phones` | Kho trong bộ nhớ; che số di động |
| `backend/src/cuunan/extraction/rules.py:168-172` | `_AGE` đòi chữ "tuoi"; `_COUNT_WORD` số đơn | "80t" không ra tuổi; "muoi hai nguoi" ra 2 (bắt "hai nguoi") |
| `backend/src/cuunan/extraction/rules.py:266-310` | `analyse` gọi `normalize_for_match` một lần | Điểm dùng chính của dạng so khớp |
| `backend/src/cuunan/extraction/service.py:76-82,161-193` | Gọi `analyse`, gọi LLM với `msg.text` | Văn bản gửi mô hình đám mây chỉ đã che số; chưa che tên (GĐ1, phối hợp F07) |
| `backend/src/cuunan/service/center.py:203-249` | `ingest`: `redact_phones` rồi lưu `RawMessage` | Điểm che ở cổng tiếp nhận (F05 sở hữu luồng, F06 sở hữu hàm che) |
| `backend/src/cuunan/service/views.py:10-69` | `incident_view` | Chi tiết không trả văn bản tin hay bản chuẩn hóa (GĐ1, T035) |
| `backend/src/cuunan/geo/locate.py:18-24,64-69` | Nhận thôn, số nhà trên chữ đã gấp; nhận `hint` | Chỗ nhận đoạn địa chỉ của F06 ở GĐ1 (F08 sở hữu) |
| `backend/src/cuunan/fusion/dedup.py:217` | Đếm nguồn độc lập theo `contact_ref` | F10 sửa (đếm theo gốc); F06 chỉ cấp dấu vân tay |
| `backend/src/cuunan/policy/rules/pol_003_cloud_pii.py` | POL-003 dùng mẫu số di động riêng | Lớp chặn thứ hai (F18); mở rộng ở T038 của `specs/018-policy-guardian/tasks.md` |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới; chỉ thư viện chuẩn. Đã cân nhắc và loại thư viện NLP tiếng Việt có giấy phép GPL-3.0 (bị cấm) và mô hình khôi phục dấu (để GĐ2+), xem research.md R-09 | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | KHÔNG ÁP DỤNG | F06 không gửi tin, không giao việc, không xuất báo cáo, không đổi mức hay trạng thái; chỉ biến đổi văn bản trong máy |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | GĐ0 không thêm bàn giao mới (dạng so khớp là chuỗi nội bộ của `analyse`). GĐ1: `NormalizedText` là mô hình `Strict` có validator (văn bản gốc khớp nguyên văn, vị trí cụm trong văn bản, dạng so khớp không dấu) ở `backend/src/cuunan/nlp/schema.py` (mới, T031); kiểm thử `backend/tests/test_normalize.py::test_normalized_text_contract_validators` (T026) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | KHÔNG ÁP DỤNG | F06 không đổi trạng thái; `RECEIVED` sang `NORMALISED` do `service/center.py` gọi `_walk` qua `transition()` sau bước trích xuất |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F06 không dùng LLM và không quyết mức; chỉ cấp dạng văn bản cho luật ở `backend/src/cuunan/extraction/rules.py`; kiểm bằng `backend/tests/test_rules_extractor.py::test_diacritics_do_not_change_findings` |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | Không có tác dụng phụ ra ngoài. Bước che tên (GĐ1) chạy trước lời gọi mô hình bên ngoài của F07, lời gọi đó vẫn qua POL-003 |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | F06 không ra quyết định nên không thêm bản ghi; GĐ1 chỉ thêm khóa `normaliser_version` vào payload bản ghi `EXTRACT` đã có (T035); kiểm `backend/tests/test_center_flow.py::test_extract_ledger_records_normaliser_version` (T030) và `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` giữ xanh |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Thuần quy tắc; `backend/tests/test_normalize.py::test_offline_normalise_each_message_under_50ms` chặn mạng và đo thời gian (T010); cụm từ khóa mang nhãn `rules` (T035); mọi số trong spec gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Mã hiện tại bỏ sót số máy bàn, chữ O và tên; plan sửa ở T016 (kiểm `backend/tests/test_normalize.py::test_landline_letter_o_and_dotted_prefix_are_masked`, T013) và T019, T020 (kiểm `backend/tests/test_extraction_service.py::test_cloud_payload_has_no_names`, T018). Ở GĐ0 không có đường ra ngoài: mặc định `mode=OFFLINE`, `llm_provider=none` (`backend/src/cuunan/config.py:38,46`) |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Không thêm phụ thuộc; `tools/check_licenses.py` trong CI; dữ liệu phi thương mại (nếu dùng để tham khảo) chỉ ở `eval/`, không dùng cho con số chính |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Từ điển và tập 50 cặp do đội viết, dữ liệu tổng hợp; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T036, T038) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/006-vi-text-normalise/tasks.md`; mỗi phase có "Kiểm thử" trước "Cài đặt"; tập 50 cặp đóng băng không dùng để chỉnh (T023) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F06-01, AC-F06-04 đến AC-F06-08, AC-F06-16 dùng tin không dấu, teencode, tên huyện cũ; kiểm ở `backend/tests/test_normalize.py` và `backend/tests/test_rules_extractor.py` |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế `NormalizedText` không thêm bảng, không thêm bản ghi
nhật ký, không thêm đường ra ngoài; bước che tên đặt trong `nlp/` và được F07 gọi trước POL-003.

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/006-vi-text-normalise/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-09, câu hỏi chờ trưởng nhóm, bảng số đo trước và sau
├── data-model.md      # Phase 1: NormalizedText, cụm từ khóa, đoạn địa chỉ, tập cặp, báo cáo đo
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE
├── contracts/
│   ├── normalise-function.md      # hàm trong nlp/ (GĐ0 thay đổi, GĐ1 mới)
│   ├── incident-detail-text.md    # trường thêm vào GET /api/incidents/{incident_id} (GĐ1)
│   └── pair-set-format.md         # định dạng tập 50 cặp và báo cáo đo (GĐ1)
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/nlp/normalize.py          # GĐ0: bước số và đơn vị, số ghép bằng chữ; GĐ1: NFC, mẫu máy bàn, che tên, dấu vân tay
backend/src/cuunan/nlp/schema.py             # (mới, GĐ1) NormalizedText, KeyPhrase, AddressSegment
backend/src/cuunan/nlp/keyphrases.py         # (mới, GĐ1) từ điển đóng cụm từ khóa có dấu + luật ngữ cảnh
backend/src/cuunan/nlp/address.py            # (mới, GĐ1) tách đoạn địa chỉ
backend/src/cuunan/nlp/evaluate.py           # (mới, GĐ1) bộ chấm độ chính xác cấp từ + lệnh in báo cáo
backend/src/cuunan/nlp/__init__.py           # xuất thêm hàm mới
backend/src/cuunan/extraction/service.py     # GĐ1: gọi che tên trước lời gọi mô hình bên ngoài (phối hợp F07)
backend/src/cuunan/service/views.py          # GĐ1: trả văn bản gốc và bản chuẩn hóa trong chi tiết (phối hợp F12)
backend/src/cuunan/service/center.py         # GĐ1: thêm normaliser_version vào payload EXTRACT
backend/tests/test_normalize.py
backend/tests/test_rules_extractor.py
backend/tests/test_normalize_eval.py         # (mới, GĐ1)
backend/tests/test_extraction_service.py
backend/tests/test_api.py
backend/tests/test_center_flow.py
eval/normalise/cap-chuan-hoa.yaml            # (mới, GĐ1) 50 cặp tổng hợp, đóng băng
eval/normalise/README.md                     # (mới, GĐ1) băm, ngày đóng băng, báo cáo đo
```

**Quyết định cấu trúc**: giữ toàn bộ F06 trong `nlp/` đúng `docs/kien-truc/README.md` mục 2 (dòng `nlp/`: "`RawMessage` →
văn bản chuẩn hóa", F06). Hợp đồng `NormalizedText` đặt ở `nlp/schema.py` thay vì `domain/models.py` (của F01) vì nó là bàn
giao nội bộ giữa F06 và F07, F08, F10, không phải một trong 15 hợp đồng của hiến pháp nguyên tắc II; vẫn kế thừa `Strict`
để cấm trường lạ. Tập 50 cặp đặt ở `eval/` cạnh bộ ca tiếp nhận, theo quy định dữ liệu đánh giá của hiến pháp nguyên tắc IX.
GĐ0 chỉ sửa `normalize.py` và thêm kiểm thử, để ít đụng tệp của người khác trước giờ đóng băng.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Đầu ra của F06 và chỗ lưu (bản chuẩn hóa tính lại, không thêm bảng; phiên bản trong bản ghi `EXTRACT`).
- R-02 Phạm vi khôi phục dấu (từ điển đóng, luật ngữ cảnh, không đoán chữ nhập nhằng; mô hình để GĐ2+).
- R-03 Phép đo độ chính xác cấp từ (căn chỉnh chuỗi từ bằng `difflib.SequenceMatcher`, trên dạng so khớp; tập tổng hợp
  đóng băng; ai viết, ai đo).
- R-04 Thứ tự bước: số và đơn vị chạy trước giải teencode; danh sách đơn vị sau số.
- R-05 Ngữ pháp số viết bằng chữ (mười, mươi, mốt, lăm, tư; danh từ đếm; ước lượng không đổi).
- R-06 Che số máy bàn, chữ O, số dính sau dấu chấm; chỗ đặt mẫu, phối hợp T026 của F02, POL-003 của F18 và `PHONE` của
  nhánh `feat/goong-geo`; che tên chỉ ở bản gửi ra ngoài.
- R-07 Dấu vân tay văn bản (băm SHA-256 của dạng so khớp đã che, giữ thứ tự từ).
- R-08 Bảng số đo trước và sau GĐ0 (T001, T037).
- R-09 Phương án phụ thuộc đã cân nhắc và loại.
- Câu hỏi chờ trưởng nhóm, mỗi câu kèm giả định mặc định để không chặn GĐ0.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: `NormalizedText` và hai thành phần (cụm từ khóa, đoạn địa chỉ) với validator; tập cặp chuẩn hóa và
  báo cáo đo; khóa `normaliser_version` trong payload `EXTRACT`; quan hệ với `RawMessage`, `ExtractedRequest`, `Location`.
- **contracts/**: `normalise-function.md` (chữ ký hàm GĐ0 đổi và GĐ1 mới, hậu điều kiện), `incident-detail-text.md` (trường
  thêm vào `requests[]` của `GET /api/incidents/{incident_id}`, khớp `backend/src/cuunan/api/main.py:166-171` và
  `backend/src/cuunan/service/views.py:47-67`), `pair-set-format.md` (định dạng YAML của 50 cặp và báo cáo).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F06, phát lại S1 ở OFFLINE và so số trước, sau.
