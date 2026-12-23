# Nghiên cứu (Phase 0): F06 — Chuẩn hóa văn bản tiếng Việt

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa
**Đối chiếu mã**: commit `f79e2cc` (đọc mã; script thử chạy ngoài repo, không sửa repo; chưa chạy lại bộ pytest vì máy thiếu
bộ nhớ)

Mỗi mục theo dạng Quyết định / Lý do / Phương án đã cân nhắc.

## R-01 Đầu ra của F06 và chỗ lưu

- **Quyết định**: `RawMessage.text` giữ nguyên văn người dân gửi, chỉ thay số bằng "[SĐT]" (như hiện nay ở
  `backend/src/cuunan/service/center.py:215-224`). F06 có hai đầu ra tính lại được: dạng so khớp (chuỗi, GĐ0) và
  `NormalizedText` (GĐ1). Không thêm bảng. Phiên bản bộ chuẩn hóa `NORMALISER_VERSION` ghi vào payload bản ghi `EXTRACT`
  đã có (`backend/src/cuunan/service/center.py:252-272`).
- **Lý do**: FEATURES mục 3 đòi "giữ nguyên văn gốc bên cạnh bản chuẩn hóa"; bộ chuẩn hóa tất định nên lưu thêm chỉ tốn chỗ
  và tạo hai nguồn sự thật. Ghi phiên bản đủ để chạy lại ra đúng kết quả (hiến pháp nguyên tắc VI).
- **Đã cân nhắc**: (a) lưu bản chuẩn hóa vào `RawMessage`: phải sửa hợp đồng của F01 và lược đồ `infra/db/schema.sql`, lợi
  ích nhỏ; (b) thay văn bản gốc bằng bản chuẩn hóa: trái FEATURES và làm mất bằng chứng gốc, loại.

## R-02 Phạm vi khôi phục dấu

- **Quyết định**: GĐ1 khôi phục dấu cho cụm trong từ điển đóng khoảng 100–150 cụm [Mục tiêu] (nguy hiểm, nhóm dễ tổn
  thương, số lượng, xu hướng nước, từ chỉ cấp hành chính). Mỗi cụm có luật ngữ cảnh; chữ nhập nhằng ("ba", "nam", "hong")
  chỉ khôi phục khi ngữ cảnh rõ, không thì giữ nguyên. Không khôi phục toàn câu.
- **Lý do**: luật đã chạy trên dạng không dấu nên khôi phục dấu không làm luật tốt hơn; giá trị nằm ở hiển thị cho cán bộ
  và văn bản dễ đọc hơn cho bước trích xuất. Đoán sai dấu ("ba toi" thành "bà tôi" thay vì "ba tôi") đổi nghĩa và có thể
  đổi nhóm dễ tổn thương, nên không đoán.
- **Đã cân nhắc**: mô hình khôi phục dấu tinh chỉnh (FEATURES mục 2 đặt ở GĐ2+; nặng, cần dữ liệu, khó chạy OFFLINE trên
  laptop cùng mô hình trích xuất); dùng mô hình ngôn ngữ của F07 để thêm dấu (trái FEATURES "LLM chỉ là đường nâng cao ở
  F07", và không tất định).

## R-03 Phép đo độ chính xác cấp từ (AC-F06-02, AC-F06-14)

- **Quyết định**:
  - Tập: 50 cặp tổng hợp ở `eval/normalise/cap-chuan-hoa.yaml` (mới), định dạng ở `contracts/pair-set-format.md`. Phân bố
    gợi ý: 15 không dấu, 15 teencode và viết tắt, 8 tuổi, tháng, đơn vị sau số, 6 số viết bằng chữ, 3 tên hành chính cũ, 3
    nhập nhằng ("ba", "nam", "hông") [Mục tiêu].
  - Người viết: Vai E. Vai C (người chỉnh từ điển) không xem nội dung trước khi đóng băng. Đóng băng bằng băm SHA-256 của
    tệp và ngày, ghi ở `eval/normalise/README.md`.
  - Phép đo: tách từ theo khoảng trắng; bản chuẩn được gấp chữ bằng cùng hàm `fold`; căn chỉnh hai chuỗi từ bằng
    `difflib.SequenceMatcher` (thư viện chuẩn); độ chính xác = số từ khớp trong các khối "equal" / số từ của bản chuẩn đã
    gấp. Báo riêng độ đúng cụm từ khóa có dấu (GĐ1) = số cụm đúng / số cụm kỳ vọng.
  - Báo cáo: con số, phiên bản bộ chuẩn hóa, băm tập, ngày, danh sách ca sai (đầu vào, kỳ vọng, đầu ra), nhãn "đo trên tập
    tổng hợp".
- **Lý do**: dạng so khớp là thứ luật thật sự dùng; đo trên dạng có dấu sẽ phạt việc F06 cố ý không làm (khôi phục toàn
  câu). Đóng băng và tách người viết với người chỉnh để con số không bị "học thuộc" (hiến pháp nguyên tắc XI; issue #13 mục
  8 ghi rõ S1 đã dùng để chỉnh quy tắc).
- **Đã cân nhắc**: đo trên S1 (đã dùng để chỉnh, loại); dùng bộ dữ liệu chuẩn hóa tiếng Việt có sẵn mang giấy phép phi
  thương mại (chỉ được nằm trong `eval/` theo hiến pháp nguyên tắc IX; có thể dùng làm số tham khảo phụ ở GĐ1 nếu Vai A
  đồng ý, không dùng cho con số chính vì khác miền: mạng xã hội, không phải tin kêu cứu); đo tỷ lệ lỗi theo ký tự (khó đọc
  với cán bộ, loại).

## R-04 Thứ tự bước và đơn vị sau số (AC-F06-05, AC-F06-06)

- **Quyết định**: `normalize_for_match` = `fold` → bước "số và đơn vị" → bỏ dấu câu (giữ dấu chấm, phẩy nằm giữa hai chữ số)
  → giải teencode → số ghép bằng chữ (R-05). Bước "số và đơn vị":
  - chữ số dính đơn vị: `(\d+)(t|tuoi)` → `\1 tuoi`; `(\d+)(th|thg)` → `\1 thang`; `(\d+)(m)` khi sau số thập phân hoặc
    trước "nuoc", "sau", "cao" → `\1 met`;
  - chữ đơn sau số tách bằng khoảng trắng: `\d+ t` → "tuoi", `\d+ m` → "met", `\d+ th` → "thang"; các chữ này không còn đi
    qua `TEENCODE`.
  - "2t" luôn là 2 tuổi; không suy "2t" là tháng (trường hợp biên của spec).
- **Lý do**: lỗi hiện tại do teencode chữ đơn chạy trên mọi từ; chạy bước số trước thì không cần đụng từ điển. Dấu chấm
  thập phân bị `_NON_WORD` xóa làm "1.5" thành "1 5", khiến luật `\d+([.,]\d+)?` của nhóm trẻ sơ sinh không khớp "1.5 thang".
- **Đã cân nhắc**: bỏ hẳn mục chữ đơn khỏi `TEENCODE` (mất "e" = em, "a" = anh dùng trong luật người báo là nạn nhân, loại);
  sửa `_AGE` ở `rules.py` để chấp nhận "t" (chỉ sửa được tuổi, không sửa được "1.5 m", và đặt chuẩn hóa sai chỗ).

## R-05 Số viết bằng chữ (AC-F06-07)

- **Quyết định**: đổi trong `normalize.py` một ngữ pháp đóng: đơn vị `mot hai ba bon tu nam lam sau bay tam chin`, chục
  `muoi` (10–19: "muoi", "muoi mot"…"muoi chin", "muoi lam"), `X muoi [Y]` (20–99, "mot" sau chục đọc "mốt" → `mot`,
  "tu" → 4, "lam" → 5). Chỉ đổi khi cụm số đứng ngay trước danh từ đếm: `nguoi`, `nhan khau`, `mang`, `chau`, `dua`, `be`,
  `tre`, `thang`, `tuoi`, `ngay`, `tuan`, `ho`. "vai", "may", "chuc" đứng một mình (ước lượng) không đổi.
  `_COUNT_WORD` ở `rules.py` giữ làm lưới dự phòng nhưng không còn khớp sau khi đã đổi.
- **Lý do**: "mười hai người" đang ra 2, "hai mươi người" ra 10; thiếu người là thiếu chỗ trên ghe. Giới hạn theo danh từ đếm
  tránh đổi nhầm "ba ngoai", "nam liet", "nam nay".
- **Đã cân nhắc**: đổi mọi chữ số bằng chữ (đổi nhầm "ba", "nam" rất nhiều, loại); thư viện đổi số tiếng Việt bên ngoài
  (thêm phụ thuộc cho 30 dòng mã, loại).

## R-06 Che số máy bàn, chữ O, số dính sau dấu chấm; che tên (AC-F06-11, AC-F06-12, AC-F06-13)

- **Quyết định**:
  - Thêm mẫu `LANDLINE` (đầu 02, tổng 11 chữ số, cho phép tách nhóm bằng dấu cách, chấm, gạch, ngoặc) đặt một lần cạnh mẫu
    số di động trong `nlp/normalize.py`. T026 của `specs/002-decision-ledger/tasks.md` (bộ che chữ tự do của nhật ký) và
    luật POL-003 dùng lại đúng mẫu này. Việc nào gộp trước thì định nghĩa mẫu, việc sau chỉ import.
  - Chữ O/o đứng giữa các chữ số của một cụm có dáng số điện thoại được đọc là 0 trước khi khớp (chỉ trong cụm có ≥ 9 chữ số
    tính cả O, để không đụng chữ "o" của tiếng Việt).
  - Số dính sau chữ viết tắt có dấu chấm ("lh.", "sdt.", "dt.") được che; số đứng sau chữ số và dấu chấm (phần thập phân của
    tọa độ) vẫn không che.
  - Không sửa dòng mẫu số di động trước khi gộp nhánh `feat/goong-geo` (nhánh này đã đổi `_PHONE` thành `PHONE` dùng chung cho
    bước che và POL-003, POL-007). Sau khi gộp, hợp nhất `LANDLINE` vào cùng chỗ.
  - Che tên: hàm `mask_for_external(text) -> str` trong `nlp/normalize.py` thay cụm danh xưng kèm tên riêng bằng "[TÊN]";
    dùng lại bộ nhận diện tên (`name_follows`, `has_person_name`, danh sách danh xưng và từ không phải tên) ở
    `backend/src/cuunan/policy/pii_patterns.py` của nhánh `feat/goong-geo` sau khi gộp, không viết bộ thứ hai. Chỉ áp vào
    bản gửi ra mô hình bên ngoài; văn bản lưu không đổi.
- **Lý do**: hiến pháp nguyên tắc VIII; một định nghĩa số điện thoại cho cả cổng tiếp nhận, nhật ký và luật chặn tránh lệch
  nhau (`specs/002-decision-ledger/plan.md` ghi cùng yêu cầu). Che tên ở văn bản lưu sẽ làm hỏng khóa hộ của F09 (chữ cái
  đầu tên sau danh xưng) và làm cán bộ không biết gọi ai.
- **Vì sao dời sang GĐ1**: S1 chỉ có số tổng hợp dạng di động (`data/tools/check_scenario.py` quét PII trên `data/`); demo
  chạy OFFLINE và mặc định không gọi mô hình bên ngoài (`backend/src/cuunan/config.py:38,46`); giờ của Vai C trước 16:00
  11/12 ưu tiên cho lỗi đọc sai tuổi và số người (User Story 1) và các lỗi an toàn của F11, F14. Nếu T026 của F02 gộp trước
  giờ đóng băng và Vai C còn giờ, T013 và T016 có thể kéo lên GĐ0 (đổi nhãn trong tasks.md).
- **Đã cân nhắc**: che tên ngay ở cổng tiếp nhận (an toàn hơn nhưng phá gộp hộ và bàn trực; chờ trưởng nhóm quyết, câu hỏi
  Q1); dựa hoàn toàn vào POL-003 chặn (chặn cả lời gọi thay vì che rồi gọi; mất kết quả mô hình cho mọi tin có tên, loại).

## R-07 Dấu vân tay văn bản (AC-F06-18)

- **Quyết định**: `fingerprint(text) = sha256(normalize_for_match(text) sau khi bỏ "sdt" của "[SĐT]" và gộp khoảng
  trắng)[:16]`, giữ thứ tự từ. F10 dùng để gom tin trùng chữ thành một nguồn và gắn nhãn "đồng loạt"; F06 không đếm.
- **Lý do**: issue #13 mục 6.2 ("các tin trùng chữ gộp thành một nguồn"); băm của dạng so khớp tự bỏ qua khác biệt dấu, hoa
  thường, dấu câu, teencode và số đã che, nhưng vẫn phân biệt số người và tên thôn.
- **Đã cân nhắc**: băm gần đúng theo tập từ (MinHash) để bắt tin sửa vài chữ: hợp với gộp trùng của F09 hơn, để F09, F10
  quyết; sắp xếp từ trước khi băm (làm "4 nguoi o thon 2" trùng "2 nguoi o thon 4", loại).

## R-08 Số đo trước và sau GĐ0

Điền bởi T001 (trước) và T037 (sau). Chỉ chạy lệnh ở `quickstart.md` bước 2. Số là số trên tập phát triển S1, không phải
số giữ riêng.

| Lần đo | Commit | p1_recall | incident_p1_recall | vulnerable_micro F1 | dedup_pairwise F1 | Ghi chú |
|---|---|---|---|---|---|---|
| Trước sửa GĐ0 (T001) | f79e2cc | 1,0 | 1,0 | 0,868 | 0,73 | [Đã đo: 23/12/2026, dựng lại commit này ở một bản sao riêng, OFFLINE, chỉ quy tắc] |
| Sau sửa GĐ0 (T037) | chờ | chờ T037 | chờ T037 | chờ T037 | chờ T037 | Kỳ vọng không đổi: S1 không có tin chứa "80t", chữ đơn tách sau số hay số ghép bằng chữ; chỉ có "1m6" ở S1-0009 và số điện thoại có dấu chấm ở S1-0047, đã bị che trước khi chuẩn hóa (bản quét lại 10/12/2026) |

Đo thử ngoài repo ngày 10/12/2026 trên máy dev (script đọc mã ở commit f79e2cc, không phải kiểm thử của repo): dạng so khớp
khoảng 0,02 ms mỗi tin, phân tích quy tắc khoảng 0,15 ms mỗi tin cho câu ví dụ của tiêu chí 1; "nha co muoi hai nguoi" ra
2 người; "hai muoi nguoi" ra 10; "nha co ong 80t, nuoc dang len nhanh" không ra người già (cùng câu viết "80 tuoi" thì
ra), nên luật `R_TINH_MANG_NGUOI_GIA_NUOC_LEN` ở `backend/src/cuunan/triage/scoring.py:99-104` không có dữ kiện; "be 2th"
ra trẻ em chứ không ra trẻ sơ sinh, nên `R_TINH_MANG_TRE_SO_SINH_NUOC` cũng không có dữ kiện; "be 2 thang, nuoc cao 1.5 m" cho dạng "be 2 thang nuoc cao 1 5 minh"; số dạng
"O900000123" và "lh.0900000123" không bị che.

## R-09 Phụ thuộc đã cân nhắc và loại

- Thư viện NLP tiếng Việt phổ biến có tách từ, chuẩn hóa: bản chính có giấy phép GPL-3.0, bị cấm trong `backend/` (hiến
  pháp nguyên tắc IX, ADR-0007).
- Thư viện tách từ khác giấy phép mở: không cần, vì luật chạy trên chuỗi đã gấp theo khoảng trắng; thêm phụ thuộc không đổi
  kết quả.
- Mô hình khôi phục dấu tinh chỉnh: GĐ2+ (R-02).
- Bộ dữ liệu chuẩn hóa tiếng Việt có giấy phép phi thương mại: chỉ trong `eval/`, không vào sản phẩm (R-03).

## Câu hỏi chờ trưởng nhóm (kèm giả định mặc định)

- **Q1 (Vai A, Tiến)**: che tên người ngay ở cổng tiếp nhận cho mọi bước AI, hay chỉ ở bản gửi ra mô hình bên ngoài?
  Mặc định: chỉ ở bản gửi ra ngoài (GĐ1), vì bàn trực cần tên để gọi đúng người và gộp hộ của F09 dùng chữ cái đầu.
- **Q2 (Tiến, Vai A)**: che số máy bàn và chữ O (User Story 3, phần còn lại) làm trước 16:00 11/12 hay để GĐ1? Mặc định:
  GĐ1, kéo lên GĐ0 chỉ khi T026 của F02 đã gộp và Vai C còn giờ sau User Story 1.
- **Q3 (Vai A)**: định nghĩa "độ chính xác cấp từ" đo trên dạng so khớp (R-03) có được chấp nhận để đưa lên slide không?
  Mặc định: có, kèm câu "đo trên dạng không dấu, 50 cặp tổng hợp" và số độ đúng cụm từ khóa có dấu đặt cạnh.
- **Q4 (Tiến)**: ai là Vai C và Vai E cho F06 trước giờ đóng băng? Mặc định: người đang làm F07 nhận T002–T010 (cùng tệp
  `rules.py`, `normalize.py`); Vai E chạy T001 và T037 cùng lúc đo cho F11.
- **Q5 (Minh, chủ nhánh `feat/goong-geo`)**: thứ tự gộp `normalize.py` giữa nhánh `feat/goong-geo` (đổi `PHONE`) và GĐ0 của F06
  (chỉ thêm hàm mới, không sửa dòng mẫu). Mặc định: F06 GĐ0 không đụng dòng mẫu nên gộp theo thứ tự nào cũng được; phần mẫu
  máy bàn của GĐ1 làm sau khi nhánh đó gộp.
