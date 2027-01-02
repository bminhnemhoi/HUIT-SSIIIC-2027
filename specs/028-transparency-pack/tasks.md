---
description: "Danh sách việc của F28 — Gói minh bạch và tuân thủ"
---

# Tasks: F28 — Gói minh bạch và tuân thủ

**Đầu vào (Input)**: `specs/028-transparency-pack/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa. Vai và giờ chỉ là đề xuất; Vai A phân
người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC.

- Kiểm thử ghi "(đỏ)" phải đỏ trên mã hoặc tài liệu hiện tại trước khi cài đặt.
- Kiểm thử ghi "(khóa hành vi)" kiểm một hành vi đã đúng: nó xanh ngay và giữ hành vi đó khỏi bị phá.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase. Trong mỗi phase, "### Kiểm thử" đứng trước
"### Cài đặt". F28 không có phạm vi GĐ0 (`docs/FEATURES.md` mục 2), nên mọi story là [GĐ1]; ba việc [GĐ0] nằm ở phase
Chuẩn bị và chỉ sửa khai báo AI (spec, mục Tóm tắt). Việc đánh `[x]` là phần nền đã có ở commit f79e2cc mà F28 dùng lại.

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A là trưởng nhóm, sản phẩm, pháp lý; B là backend và điều phối; C là AI/NLP và đánh giá;
  D là frontend, GIS và định tuyến; E là dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số.
- Kiểm thử dùng tệp mẫu nhỏ trong `backend/tests/fixtures/minh_bach/` (T004): tệp khóa, nhật ký, bảng chỉ số tổng hợp.
  Số liên lạc chỉ ở dạng 0900000xxx; số máy bàn trong kiểm thử theo quy ước kiểm thử của F18, không ghi số thật.
- Kiểm thử chặn mạng bằng cách thay `socket.socket` bằng hàm ném lỗi trong phạm vi kiểm thử.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: ở GĐ0, sửa các câu sai của khai báo AI và thêm kiểm thử giữ cho chúng không quay lại; ghi trang mục lục
trung thực. Ở GĐ1, dựng tệp mẫu cho kiểm thử của gói.

- [x] T007 [GĐ0] [Vai B] [~1h] Bộ phân loại giấy phép theo ADR-0007 có kiểm thử, dùng lại cho bảng phụ thuộc — tools/check_licenses.py — bằng chứng: backend/tests/test_check_licenses.py::test_classify
- [x] T008 [GĐ0] [Vai B] [~1h] Nhật ký ghi phiên bản bộ quy tắc trên mọi bản ghi và phiên bản mô hình trên bản ghi trích xuất và xếp mức, kiểm chuỗi khi nạp lại — backend/src/cuunan/ledger/ledger.py — bằng chứng: backend/tests/test_ledger.py::test_reload_detects_file_edit
- [x] T009 [GĐ0] [Vai E] [~1h] Datasheet của kịch bản S1 đủ mục, làm khung cho các datasheet khác — data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md — bằng chứng: data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md (mục 1 đến 11, commit f79e2cc)
- [x] T001 [GĐ0] [Vai E] [~1h] Viết kiểm thử đối chiếu khai báo AI với mã (đỏ): test_direct_dependencies_are_declared đọc phụ thuộc sản phẩm và nhóm cloud của backend/pyproject.toml và dependencies của web/package.json (nhóm dev để T060); test_imported_packages_are_declared dùng ast trên backend/src/cuunan, bỏ sys.stdlib_module_names và cuunan; test_declared_usage_matches_imports kiểm cột dùng ở theo ánh xạ mô-đun sang gói ở research.md R9 — backend/tests/test_khai_bao.py (mới) — DoD: đỏ trên khai báo hiện tại ở đúng hai chỗ đã biết (gói numpy chưa khai; dòng gói điểm khôi phục SQLite khai dùng ở thư mục đồ thị); chỉ dùng thư viện chuẩn và tomllib; chạy dưới 1 giây — Cập nhật 23/12 (Claude, Minh chưa rà): ba kiểm thử ở `backend/tests/test_khai_bao.py`, chỉ thư viện chuẩn và tomllib, mỗi bước kiểm là hàm thuần chạy được trên cây giả; đỏ ở e8dcc89 trên khai báo lúc đó (gói `three` và bảy gói dev của web chưa khai; sáu gói mã máy chủ nhập trực tiếp chưa có dòng). Hai chỗ sai đã biết ngày 10/12 đã được sửa trước, nên kiểm thử dòng "dùng ở" xanh ngay; cố ý trỏ dòng numpy sang `graph/pipelines.py` thì đỏ. Ba kiểm thử chạy khoảng 0,6 giây — bằng chứng: backend/tests/test_khai_bao.py::test_direct_dependencies_are_declared, backend/tests/test_khai_bao.py::test_imported_packages_are_declared, backend/tests/test_khai_bao.py::test_declared_usage_matches_imports
- [x] T002 [GĐ0] [Vai A] [~1h] Sửa câu sai của khai báo AI: dòng gói điểm khôi phục SQLite ghi đúng điểm khôi phục trong bộ nhớ (một commit chung với việc khai báo GĐ0 của F03 và F02, không sửa hai lần); số ca kiểm thử ghi kèm commit đã chạy; bỏ câu kiểm cú pháp lược đồ bằng thư viện không có trong tệp khóa; thêm dòng numpy, pandas; ghi mô hình cục bộ đang dùng là qwen3:1.7b, gemma4:e4b chưa kéo về, mô hình đám mây là tùy chọn chỉ ở ONLINE — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: backend/tests/test_khai_bao.py xanh; grep pglast trong docs/KHAI-BAO-SU-DUNG-AI.md trả 0 dòng; không xóa dòng nào của người khác — Cập nhật 23/12 (Claude, Minh chưa rà): các câu sai đã sửa: dòng gói điểm khôi phục SQLite khai đúng `store/checkpoints.py` (kiểm thử dòng "dùng ở" xanh); chín chỗ ghi số ca kiểm thử nay kèm commit đã ghi số đó (chỉ thêm commit, không xóa dòng của ai); grep pglast trả 0 dòng; có dòng numpy, pandas; mục 4.1 ghi qwen3:1.7b, gemma4:e4b chưa kéo về, mô hình đám mây tùy chọn — bằng chứng: backend/tests/test_khai_bao.py::test_test_count_tied_to_commit, backend/tests/test_khai_bao.py::test_declared_usage_matches_imports
- [x] T003 [GĐ0] [Vai A] [~0.5h] Khai báo AI cho bản nháp spec, plan, tasks của F28 (công cụ, phần việc, vai rà); tạo trang mục lục gói minh bạch ghi trung thực phần đã có (khai báo AI, bộ kiểm giấy phép, datasheet S1) và phần để GĐ1 — docs/KHAI-BAO-SU-DUNG-AI.md, docs/minh-bach/README.md (mới) — DoD: có dòng ngày 10/12 hoặc 11/12 cho F28; mục lục không ghi phần nào là có khi chưa có tệp — Cập nhật 23/12 (Claude, Minh chưa rà): có dòng 10/12/2026 của khai báo cho bản nháp spec, plan, tasks của F28 (cùng 17 tính năng khác); mục lục `docs/minh-bach/README.md` tạo 11/12 ở 4f68e14, làm mới 23/12 theo tệp có thật (PR #212) — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md dòng 10/12 "Soạn bản nháp spec, plan, tasks"; docs/minh-bach/README.md
- [x] T004 [GĐ1] [Vai E] [~1h] Dựng tệp mẫu: uv.lock 6 gói (một gói chỉ Linux, một gói nhóm cloud có giấy phép cấm giả lập, một gói dev, một gói chỉ có văn bản giấy phép tự do), pnpm-lock hai tài liệu YAML, đầu ra giấy phép Node, nhật ký 6 bản ghi tổng hợp có một ghi chú gọi lại chứa 0900000123, report.json chế độ ket-qua và kham-pha, sổ đóng băng mẫu — backend/tests/fixtures/minh_bach/ (mới) — DoD: mọi tệp là dữ liệu tổng hợp; nhật ký mẫu qua kiểm chuỗi của Ledger; hook kiểm dữ liệu cá nhân không cảnh báo Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): tệp mẫu ở backend/tests/fixtures/f28/, PR #121 (1044421). — Cập nhật 24/12 (Claude, Minh chưa rà): thư mục mẫu là `backend/tests/fixtures/f28/`; nhật ký và sổ đóng băng mẫu dựng trong kiểm thử — bằng chứng: backend/tests/fixtures/f28/, `backend/tests/test_transparency_pack.py`

**Điểm kiểm (Checkpoint)**: khai báo AI không còn câu sai đã biết; tệp mẫu sẵn sàng.

---

## Phase 2: User Story 1 — Bảng phụ thuộc kèm giấy phép SPDX, sinh tự động [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu (Goal)**: một lệnh sinh bảng đủ mọi gói của hai tệp khóa với mã SPDX, nhóm, phân loại; bước kiểm trong CI.

**Kiểm thử độc lập (Independent Test)**: chạy `deps` trên tệp mẫu khi chặn mạng; đổi một phiên bản rồi chạy `check`.

### Kiểm thử (viết trước)

- [x] T010 [P] [US1] [GĐ1] [Vai E] [~1.5h] Kiểm bảng phủ mọi gói của tệp khóa mẫu với đúng nhóm, ghi chú nền tảng cho gói chỉ Linux, mã thoát 1 khi gói cấm nằm ở nhóm cloud; kiểm chạy khi socket bị chặn và hai lần chạy cho cùng byte (test_dependency_table_covers_lockfiles, test_deps_offline_deterministic, đỏ) — backend/tests/test_transparency_pack.py (mới) — DoD: hai kiểm thử đỏ vì chưa có lệnh deps Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_dependency_table_covers_lockfiles, test_deps_offline_deterministic ở PR #121, đỏ ở 1044421. — bằng chứng: đỏ trước ở 1044421 (chưa có `tools/transparency_pack.py`; mã vào ở 4086c09 hai giây sau, nên còn thử làm hỏng thêm); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: gói cấm không bị chặn (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles` đỏ; bảng phụ thuộc mang thêm thời điểm sinh (hai lần chạy khác byte) (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_deps_offline_deterministic` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T011 [P] [US1] [GĐ1] [Vai E] [~1h] Kiểm nhãn BSD License không có ánh xạ và văn bản tự do thành chưa xác định, xếp cần duyệt; gói MPL-2.0 không có ngoại lệ làm mã thoát 2; ngoại lệ thiếu vai duyệt bị bỏ qua (test_unknown_license_not_guessed, test_review_packages_need_reason, đỏ) — backend/tests/test_transparency_pack.py — DoD: hai kiểm thử đỏ Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_unknown_license_not_guessed, test_review_packages_need_reason ở PR #121 (1044421). — bằng chứng: đỏ trước ở 1044421 (chưa có `tools/transparency_pack.py`; mã vào ở 4086c09 hai giây sau, nên còn thử làm hỏng thêm); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: gói cần lý do mà thiếu lý do vẫn qua (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_review_packages_need_reason` đỏ; giấy phép không xác định được đoán là MIT (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_unknown_license_not_guessed` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T012 [P] [US1] [GĐ1] [Vai E] [~0.5h] Kiểm đổi phiên bản một gói trong tệp khóa mẫu làm lệnh check thoát 5, thông điệp tiếng Việt có tên gói, phiên bản cũ, mới và lệnh sinh lại (test_table_drift_detected, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_table_drift_detected ở PR #121 (1044421); thêm test_crlf_checkout_is_not_drift (9ee1765). — bằng chứng: `test_table_drift_detected` đỏ trước ở 1044421; `test_crlf_checkout_is_not_drift` không đỏ trước (vào cùng bản sửa 9ee1765); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bước kiểm không so bảng đã cam kết với bản sinh lại (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_table_drift_detected` đỏ; băm tệp khóa trên byte gốc, không đổi CRLF về LF (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_crlf_checkout_is_not_drift` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T013 [US1] [GĐ1] [Vai B] [~4h] Viết lệnh deps: đọc uv.lock bằng tomllib, tính bao đóng theo nhóm sản phẩm, tùy chọn, phát triển, đánh dấu nền tảng; đọc giấy phép bằng importlib.metadata; đọc pnpm-lock hai tài liệu và đầu ra giấy phép Node; nhập classify của tools/check_licenses.py; ghi phu-thuoc.json và phu-thuoc.md theo data-model.md mục 1 — tools/transparency_pack.py (mới) — DoD: test_dependency_table_covers_lockfiles xanh; chạy trên repo sinh docs/minh-bach/phu-thuoc.md có số dòng bằng số gói của hai tệp khóa — bằng chứng: lệnh deps ở PR #121 (4086c09). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T014 [US1] [GĐ1] [Vai B] [~1h] Thêm lệnh build, tùy chọn --out, ghi JSON và Markdown tất định theo data-model.md mục 10 — tools/transparency_pack.py — DoD: test_deps_offline_deterministic xanh — bằng chứng: lệnh build ở PR #121 (4086c09); hai lần chạy cho byte giống nhau. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T015 [US1] [GĐ1] [Vai B] [~1.5h] Thêm tầng ánh xạ SPDX và danh sách ngoại lệ đọc từ giay-phep-anh-xa.json, bỏ dòng thiếu vai duyệt hay ngày duyệt, mã thoát 2 khi thiếu lý do — tools/transparency_pack.py, docs/minh-bach/giay-phep-anh-xa.json (mới) — DoD: test_unknown_license_not_guessed và test_review_packages_need_reason xanh — bằng chứng: làm ở PR #121 (4086c09). Bảng ánh xạ docs/minh-bach/giay-phep-anh-xa.json là bản đề xuất, chờ T018. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T016 [US1] [GĐ1] [Vai B] [~1h] Thêm lệnh check bước so bảng đã cam kết với tệp khóa, thông điệp theo contracts/transparency-pack-cli.md — tools/transparency_pack.py — DoD: test_table_drift_detected xanh — bằng chứng: làm ở PR #121 (4086c09); băm tệp khóa theo LF để bản checkout CRLF không bị coi là lệch (9ee1765). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T017 [US1] [GĐ1] [Vai B] [~1h] Thêm bước kiểm bảng phụ thuộc vào job licenses: cài kèm nhóm cloud, lưu đầu ra giấy phép Node, chạy deps rồi check; phối hợp chủ F27 để không trùng bước chặn giấy phép — .github/workflows/ci.yml — DoD: trên nhánh thử, CI đỏ khi bảng lệch và xanh khi khớp; gói của nhóm cloud có trong bảng — Cập nhật 23/12 (Claude, Minh chưa rà): job "giấy phép phụ thuộc" có bước "Bảng phụ thuộc của gói minh bạch (F28)": lưu danh sách giấy phép Node đầy đủ rồi chạy check --only deps với --all-extras. Bước chặn gói cấm của F27 (check_licenses.py) giữ nguyên, bước mới không lặp nó. Bảng có nhóm cloud (anthropic) và pilot (pg8000). Bảng sinh trên Windows khớp từng byte với bản CI tự sinh trên Linux — bằng chứng: PR #216, commit c3e9fa0 cố ý để dòng pyyaml cũ thì run 51167317553 đỏ với "LỆCH: pyyaml 6.0.3 → 6.0.4" (mã 5); commit 7866e57 trả lại dòng thì run 51167628275 xanh (Cập nhật 16/12 (Minh): chưa thêm vào CI vì bảng ánh xạ chưa ký.)
- [x] T018 [US1] [GĐ1] [Vai A] [~1.5h] Điền bảng ánh xạ cho mọi gói chưa xác định ở nhóm sản phẩm và tùy chọn bằng cách đọc tệp giấy phép trong gói đã cài; duyệt ngoại lệ cho certifi và tqdm (MPL-2.0, gián tiếp) với lý do — docs/minh-bach/giay-phep-anh-xa.json — DoD: lệnh deps trên repo thoát 0; docs/minh-bach/phu-thuoc.md được cam kết; không gói nhóm sản phẩm nào chưa xác định mà thiếu ngoại lệ — Cập nhật 23/12 (Claude, Vai A duyệt qua câu hỏi, chưa tự đọc tệp giấy phép): Vai A ký 118 dòng ánh xạ (17 nhãn và gói đầu, 101 gói có điều kiện nền tảng) và 18 ngoại lệ (certifi, tqdm, 14 gói sharp có LGPL-3.0-or-later, gsap, @gsap/react). Mỗi dòng ghi nơi đọc giấy phép: gói đã cài, trang PyPI, hay trường license trên registry npm. Bảng: 0 cấm, 31 cần duyệt đều có lý do, 0 chưa xác định — bằng chứng: lệnh deps thoát 0, chạy hai lần khi socket bị chặn cho cùng byte (phu-thuoc.md 565ae24f…, phu-thuoc.json ba566a56…); check thoát 0; đề xuất ở 691807e, ký ở commit kế tiếp trên nhánh feat/f28-giay-phep-de-xuat

**Điểm kiểm (Checkpoint)**: AC-F28-01, AC-F28-04 … AC-F28-07 kiểm được độc lập.

---

## Phase 3: User Story 2 — Thẻ mô hình có số đo dẫn nguồn và phiên bản lấy từ nhật ký [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu (Goal)**: bảng phiên bản sinh từ nhật ký đã kiểm chuỗi; thẻ mô hình chỉ có số đo dẫn nguồn chế độ kết quả.

**Kiểm thử độc lập (Independent Test)**: `versions` trên nhật ký mẫu; bước kiểm thẻ trên thẻ mẫu có nguồn sai.

### Kiểm thử (viết trước)

- [x] T020 [P] [US2] [GĐ1] [Vai E] [~1.5h] Kiểm bảng phiên bản từ nhật ký mẫu có đủ bộ quy tắc, mô hình, bộ luật, nhãn khai trong mã cho phiên bản không thấy trong nhật ký, đầu ra không chứa 0900000123; nhật ký bị sửa một dòng làm mã thoát 4, báo seq và không ghi tệp (test_versions_from_ledger_no_payload, test_broken_ledger_stops, đỏ) — backend/tests/test_transparency_pack.py — DoD: hai kiểm thử đỏ Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_versions_from_ledger_no_payload, test_versions_without_ledger_lists_code_versions, test_broken_ledger_stops ở PR #121 (1044421). — bằng chứng: đỏ trước ở 1044421 (chưa có `tools/transparency_pack.py`; mã vào ở 4086c09 hai giây sau, nên còn thử làm hỏng thêm); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: đọc nhật ký không kiểm chuỗi băm (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_broken_ledger_stops` đỏ; bảng phiên bản chép cả tải trọng nhật ký (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_versions_from_ledger_no_payload` đỏ; không có nhật ký thì bảng không nói rõ chưa có nhật ký lưu bền (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_versions_without_ledger_lists_code_versions` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T021 [P] [US2] [GĐ1] [Vai C] [~1h] Kiểm thẻ mẫu: nguồn là bảng chỉ số tập phát triển, bảng chế độ khám phá, băm lệch sổ đóng băng, giá trị lệch đều làm lỗi kèm số dòng; dòng mang nhãn mục tiêu không có nguồn được chấp nhận (test_model_card_numbers_sourced, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ — bằng chứng: đỏ trước ở b83bd38 (chưa có bước kiểm thẻ mô hình; mã vào ở 3a9fb5d), còn thử làm hỏng thêm; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: thẻ mô hình nhận nguồn có băm lệch eval/FROZEN.md (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_model_card_numbers_sourced` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T022 [P] [US2] [GĐ1] [Vai C] [~0.5h] Kiểm thẻ có đủ mục bắt buộc, mô hình chưa dùng ghi chưa dùng, mô hình đám mây ghi chỉ ở ONLINE, có ba ca hỏng đã biết kèm tính năng sửa (test_model_card_sections, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ vì chưa có thẻ — bằng chứng: đỏ trước ở b83bd38 (chưa có bước kiểm thẻ mô hình; mã vào ở 3a9fb5d), còn thử làm hỏng thêm; xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: thẻ mô hình mất mục bắt buộc "Giới hạn" (sửa tiêu đề ở docs/minh-bach/the-mo-hinh.md) (ở docs/minh-bach/the-mo-hinh.md) thì `tests/test_transparency_pack.py::test_model_card_sections` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T023 [US2] [GĐ1] [Vai B] [~2h] Viết lệnh versions: dựng DecisionLogEntry từng dòng, gọi kiểm chuỗi của Ledger, chỉ đọc các khóa ở contracts/transparency-pack-cli.md, gom theo loại và giá trị, thêm phiên bản khai trong mã — tools/transparency_pack.py — DoD: T020 xanh; chạy theo quickstart.md bước 4 sinh docs/minh-bach/phien-ban.md và grep 0900000 trả 0 — bằng chứng: lệnh versions ở PR #121 (4086c09). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T024 [US2] [GĐ1] [Vai C] [~2h] Thêm bước kiểm thẻ mô hình vào lệnh check theo data-model.md mục 4 (đọc report.json của F24, sổ đóng băng) — tools/transparency_pack.py — DoD: test_model_card_numbers_sourced xanh; mã thoát 6 khi lỗi — bằng chứng: tools/transparency_pack.py (model_card_problems, 3a9fb5d2), backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced xanh và kiểm mã thoát 6
- [ ] T025 [US2] [GĐ1] [Vai C] [~3h] Viết thẻ mô hình: thành phần, mục đích, cách dùng ngoài phạm vi, mô hình thật ở từng lượt đo và buổi demo kèm nhãn nguồn, giới hạn, ba ca hỏng đã biết; bảng chỉ số chỉ có ngưỡng mang nhãn mục tiêu cho tới khi F24 có bảng chế độ kết quả; Vai A duyệt — docs/minh-bach/the-mo-hinh.md (mới) — DoD: test_model_card_sections xanh; lệnh check không báo lỗi thẻ — Cập nhật 24/12 (Claude, Minh chưa rà): thẻ đã viết đủ và khớp cấu hình Chung kết, còn phần Vai A duyệt nên chưa đánh dấu — bằng chứng: backend/tests/test_transparency_pack.py
- [ ] T026 [US2] [GĐ1] [Vai C] [~1h] Khi F24 có bảng chỉ số chế độ kết quả trên tập giữ riêng: điền số đo kèm nguồn; Vai A duyệt từng số — docs/minh-bach/the-mo-hinh.md — DoD: lệnh check xanh; mỗi số đo trỏ tới report.json có băm trong eval/FROZEN.md — Cập nhật 02/01/2027 (Claude, Minh chưa rà): có số đo một lần ở chế độ kham-pha, đã ghi ở mục Giới hạn của thẻ; còn mở vì bảng chỉ số chỉ nhận chế độ ket-qua, tức nhãn đã có người thứ hai rà

**Điểm kiểm (Checkpoint)**: AC-F28-02, AC-F28-08, AC-F28-09, AC-F28-10 kiểm được độc lập.

---

## Phase 4: User Story 3 — Bản nháp DPIA: trường dữ liệu cá nhân, cơ sở pháp lý, thời hạn lưu, luồng ra nước ngoài [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu (Goal)**: DPIA có bảng mọi trường của 13 hợp đồng miền, 9 lược đồ đầu vào và kho dữ liệu cá nhân, bảng mọi kênh ra ngoài với 0 luồng dữ liệu cá nhân thật ra
nước ngoài, rủi ro mở trung thực; bước kiểm tự động cho trường và kênh.

**Kiểm thử độc lập (Independent Test)**: bước kiểm DPIA trên DPIA mẫu thiếu một trường và thiếu một kênh.

### Kiểm thử (viết trước)

- [x] T030 [P] [US3] [GĐ1] [Vai E] [~1h] Kiểm tập cặp lớp và trường từ model_fields của 13 hợp đồng miền và 9 lược đồ đầu vào (data-model.md mục 5), cộng dòng kho dữ liệu cá nhân, bằng tập cặp trong bảng DPIA; trường vị trí, sức khỏe, nhóm dễ tổn thương là cá nhân nhạy cảm; số điện thoại thô và ô ghi chú tự do không được xếp không phải cá nhân; lớp con có thêm một trường giả làm lỗi (test_dpia_covers_every_contract_field, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ vì chưa có DPIA Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_dpia_covers_every_contract_field, test_dpia_field_check_reports_missing_and_misclassified ở PR #121 (1044421). — bằng chứng: đỏ trước ở 1044421 (chưa có `tools/transparency_pack.py`; mã vào ở 4086c09 hai giây sau, nên còn thử làm hỏng thêm); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: DPIA mất dòng của trường MessageIn.phone (ở docs/minh-bach/dpia.md) thì `tests/test_transparency_pack.py::test_dpia_covers_every_contract_field` đỏ; bước kiểm DPIA không báo trường thiếu dòng (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_dpia_field_check_reports_missing_and_misclassified` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T031 [P] [US3] [GĐ1] [Vai E] [~1.5h] Kiểm mọi mô-đun của backend/src/cuunan nhập thư viện gọi mạng có dòng ở bảng kênh, cột cuối bằng 0, dòng thư viện gửi vết chạy ghi tắt mặc định; mô-đun giả gọi httpx trong thư mục tạm làm lỗi (test_dpia_outbound_channels_zero_real_pii, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_dpia_outbound_channels_zero_real_pii ở PR #121 (1044421). — bằng chứng: đỏ trước ở 1044421 (chưa có `tools/transparency_pack.py`; mã vào ở 4086c09 hai giây sau, nên còn thử làm hỏng thêm); xanh trên nhánh chung (fe1e9d8); thử làm hỏng ngày 17/12, không commit: bước kiểm DPIA không báo kênh gọi ra ngoài chưa có dòng (ở tools/transparency_pack.py) thì `tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T032 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm rủi ro ghi đóng mà kiểm thử đóng rủi ro không có trong repo làm lỗi; DPIA không có cụm đã che hết khi rủi ro che số máy bàn và họ tên còn mở; tin mẫu không dấu của AC-F28-13 được trích trong mục rủi ro (test_dpia_open_risks_not_closed_without_test, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ — Cập nhật 23/12 (Claude, Minh chưa rà): hàm `dpia_risk_problems` ở tools/transparency_pack.py; kiểm thử đỏ ở e07a51f vì DPIA chưa trích tin mẫu của AC-F28-13, nay R1 trích nguyên văn; ngoài yêu cầu của việc, mọi kiểm thử được dẫn ở bảng rủi ro (mở hay đóng) phải có trong repo. Ba lần cố ý làm hỏng DPIA đều đỏ: R4 ghi đóng mà không có kiểm thử; thêm câu "đã che hết"; dẫn tên kiểm thử không có — bằng chứng: backend/tests/test_transparency_pack.py::test_dpia_open_risks_not_closed_without_test, backend/tests/test_transparency_pack.py::test_dpia_risk_check_catches_gaps
- [x] T033 [P] [US3] [GĐ1] [Vai E] [~0.5h] Kiểm DPIA và chính sách lưu giữ đều có dòng nhật ký quyết định với thời hạn, và có rủi ro mở cho ghi chú tự do khi gọi lại, ghi chú khi duyệt phương án, lý do tự do khi đổi mức, tọa độ khi ghim vị trí kèm F02 (test_retention_and_ledger_risks_listed, đỏ) — backend/tests/test_transparency_pack.py — DoD: kiểm thử đỏ — Cập nhật 23/12 (Claude, Minh chưa rà): test_retention_and_ledger_risks_listed đỏ ở 3b86221 (chưa có chính sách lưu giữ); ý dòng nhật ký quyết định của DPIA phải có thời hạn thêm sau, cố ý xóa thời hạn của dòng `CallbackIn.note` thì đỏ — bằng chứng: backend/tests/test_transparency_pack.py::test_retention_and_ledger_risks_listed

### Cài đặt

- [ ] T034 [US3] [GĐ1] [Vai A] [~4h] Viết bản nháp DPIA theo research.md R6: mô tả xử lý, bảng trường của 13 hợp đồng miền, 9 lược đồ đầu vào và kho dữ liệu cá nhân, cơ sở pháp lý xử lý khẩn cấp kèm mức chắc chắn, thời hạn lưu, ai được xem, rủi ro mở (che số máy bàn và họ tên của F06 và F18; ghi chú và tọa độ trong nhật ký của F02; kho dữ liệu cá nhân trong bộ nhớ không xóa theo hạn) — docs/minh-bach/dpia.md (mới) — DoD: T030, T032, T033 xanh; mọi văn bản pháp luật có điều khoản và mức chắc chắn Cập nhật 16/12 (Minh): bản nháp docs/minh-bach/dpia.md ở PR #121 (06fac8e), 253 dòng trường, 5 kênh ra ngoài, rủi ro R1–R6 đều mở; chưa duyệt. Cập nhật 23/12 (Claude, chưa đánh dấu vì còn chờ Vai A duyệt DPIA, việc còn lại của AC-F28-03 và AC-F28-13): phần kỹ thuật của DoD đã có bằng chứng. T030, T032, T033 xanh. Cột cơ sở pháp lý ghi điều khoản theo toàn văn Luật 91/2025/QH15: 88 dòng Điều 19 khoản 1 điểm a, 34 dòng điểm c; Vai A duyệt cách ghi qua câu hỏi. Kiểm thử test_dpia_legal_basis_cites_articles_from_read_sources (đỏ trước ở 2d50f52) buộc mỗi ô nêu Điều có ở mục Căn cứ của tu-phan-loai-ai.md kèm mức chắc chắn. Lệnh check --only dpia chạy cả kiểm này và kiểm rủi ro T032.
- [x] T035 [US3] [GĐ1] [Vai B] [~1.5h] Thêm bước kiểm trường DPIA vào lệnh check (nhập cuunan.domain.models, cuunan.api.schemas và hai lớp quyết định của cuunan.service.center, đọc model_fields, không khởi tạo dịch vụ) — tools/transparency_pack.py — DoD: test_dpia_covers_every_contract_field xanh; mã thoát 7 khi thiếu trường — bằng chứng: làm ở PR #121 (4086c09); trên repo 0 lỗi DPIA. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T036 [US3] [GĐ1] [Vai B] [~2h] Thêm bước kiểm kênh ra ngoài bằng ast vào lệnh check; viết mục luồng dữ liệu ra ngoài của DPIA với mô hình cục bộ, mô hình đám mây qua POL-003, thư viện gửi vết chạy tắt mặc định — tools/transparency_pack.py, docs/minh-bach/dpia.md — DoD: test_dpia_outbound_channels_zero_real_pii xanh; backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline vẫn xanh — bằng chứng: làm ở PR #121 (4086c09, 06fac8e). Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T037 [US3] [GĐ1] [Vai A] [~0.5h] Sau khi phần dịch vụ bản đồ và địa chỉ trong nước của nhánh feat/goong-geo được gộp: thêm dòng kênh (máy chủ ở Việt Nam và Singapore, chỉ ONLINE, POL-007, chỉ dữ liệu tổng hợp tới khi có hợp đồng xử lý dữ liệu) và điều kiện hợp đồng vào DPIA — docs/minh-bach/dpia.md — DoD: test_dpia_outbound_channels_zero_real_pii xanh với mô-đun mới của nhánh đó — Cập nhật 23/12 (Claude, Minh chưa rà): dòng kênh Goong vào DPIA khi gộp #16 ngày 18/12; thêm điều kiện hợp đồng xử lý dữ liệu theo Luật 91/2025/QH15 Điều 37 khoản 2 điểm a (đã đọc bản gốc) và giữ "chưa xác minh vị trí máy chủ" thay cho câu Việt Nam và Singapore của việc; bỏ `cuunan/geo/online/goong.py` khỏi dòng kênh thì kiểm thử đỏ — bằng chứng: backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii

**Điểm kiểm (Checkpoint)**: AC-F28-03, AC-F28-11 … AC-F28-14 kiểm được độc lập.

---

## Phase 5: User Story 4 — Bản nháp hồ sơ tự phân loại AI và chính sách lưu giữ [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu (Goal)**: hồ sơ tự phân loại và chính sách lưu giữ đủ mục, căn cứ có mức chắc chắn.

**Kiểm thử độc lập (Independent Test)**: kiểm cấu trúc hai tài liệu.

### Kiểm thử (viết trước)

- [x] T040 [P] [US4] [GĐ1] [Vai E] [~1h] Kiểm hồ sơ tự phân loại có mức rủi ro, lý do, căn cứ kèm mức chắc chắn, biện pháp giám sát mỗi dòng dẫn tới mã kịch bản chấp nhận hoặc tên kiểm thử có trong repo, mục chưa xác minh; chính sách lưu giữ có đủ tám loại dữ liệu, mỗi dòng có thời hạn mang nhãn mục tiêu hoặc căn cứ, chỗ thực thi, trạng thái (test_self_classification_sections, test_retention_policy_covers_data_classes, đỏ) — backend/tests/test_transparency_pack.py — DoD: hai kiểm thử đỏ — Cập nhật 23/12 (Claude, Minh chưa rà): hai kiểm thử đỏ ở 3b86221, kèm ca kiểm từng quy tắc trên bản mẫu (test_self_classification_check_catches_gaps, test_retention_check_catches_gaps); hàm kiểm `self_classification_problems`, `retention_problems` ở tools/transparency_pack.py — bằng chứng: backend/tests/test_transparency_pack.py::test_self_classification_sections, backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes

### Cài đặt

- [x] T041 [US4] [GĐ1] [Vai A] [~2h] Đối chiếu bản gốc Luật 134/2025/QH15, Nghị định 142/2026/NĐ-CP, Quyết định 33/2026/QĐ-TTg, Luật 91/2025/QH15, Nghị định 356/2025/NĐ-CP, Nghị định 53/2022/NĐ-CP; ghi điều khoản và mức chắc chắn (gốc hay thứ cấp) — docs/minh-bach/tu-phan-loai-ai.md (mới) — DoD: mục căn cứ có đủ sáu văn bản; văn bản chưa đọc bản gốc ghi thứ cấp — Cập nhật 23/12 (Claude, Minh chưa rà): Claude đọc toàn văn Luật 134/2025/QH15 (hai bản trùng nguyên văn) và Luật 91/2025/QH15 từ tệp Word, ghi 23 dòng mức gốc; Nghị định 142/2026, Quyết định 33/2026, Nghị định 356/2025, Nghị định 53/2022 ghi thứ cấp vì chưa đọc được bản gốc; Minh chưa rà — bằng chứng: docs/minh-bach/tu-phan-loai-ai.md mục Căn cứ; backend/tests/test_transparency_pack.py::test_self_classification_sections
- [x] T042 [US4] [GĐ1] [Vai A] [~2.5h] Viết bản nháp hồ sơ tự phân loại: mức như rủi ro cao, lý do, biện pháp giám sát của con người dẫn tới kiểm thử đang có, phụ lục ngành ghi chưa xác minh — docs/minh-bach/tu-phan-loai-ai.md — DoD: test_self_classification_sections xanh — Cập nhật 23/12 (Claude, Minh chưa rà): bản nháp lập kế hoạch như rủi ro cao, ghi lý do kèm việc danh mục sáu lĩnh vực (thứ cấp) chưa thấy mục phòng thủ dân sự; 8 biện pháp giám sát dẫn tới AC hoặc kiểm thử có thật; Minh chưa rà mức tự xếp — bằng chứng: backend/tests/test_transparency_pack.py::test_self_classification_sections
- [x] T043 [US4] [GĐ1] [Vai A] [~2h] Viết chính sách lưu giữ cho tám loại dữ liệu theo research.md R8, thời hạn mặc định mang nhãn mục tiêu tới khi đội chốt, chỗ thực thi purge_after ở lược đồ thí điểm, chưa thực thi cho kho trong bộ nhớ — docs/minh-bach/chinh-sach-luu-giu.md (mới) — DoD: test_retention_policy_covers_data_classes và test_retention_and_ledger_risks_listed xanh — Cập nhật 23/12 (Claude, Minh chưa rà): tám loại dữ liệu cộng âm thanh và phiên đăng nhập; thời hạn mang [Mục tiêu] chờ Vai A; bảy loại ghi chưa thực thi hoặc thực thi một phần kèm tính năng — bằng chứng: backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes, backend/tests/test_transparency_pack.py::test_retention_and_ledger_risks_listed

**Điểm kiểm (Checkpoint)**: AC-F28-15, AC-F28-16 kiểm được độc lập.

---

## Phase 6: User Story 5 — Datasheet cho mọi bộ dữ liệu và ghi công nguồn bên thứ ba [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu (Goal)**: mỗi bộ dữ liệu có datasheet đủ mục; mỗi nguồn bên thứ ba có ghi công.

**Kiểm thử độc lập (Independent Test)**: bước kiểm datasheet báo bộ thiếu.

### Kiểm thử (viết trước)

- [x] T050 [P] [US5] [GĐ1] [Vai E] [~1h] Kiểm mỗi thư mục con của data/scenarios, mỗi tệp của data/reference, mỗi tệp yaml của eval/cases có datasheet đủ chín mục; datasheet vùng ngập có câu tự sinh bằng chứng; datasheet bí danh có ví dụ không dấu tên cũ; mục ghi công có ODbL, câu ghi công, nơi hiển thị, rủi ro chủ quyền (test_datasheet_for_every_dataset, test_attribution_sources_listed, đỏ) — backend/tests/test_transparency_pack.py — DoD: hai kiểm thử đỏ ở data/reference và eval/cases Cập nhật 16/12 (Minh, Vai B viết thay Vai E, mời rà): test_datasheet_for_every_dataset ở PR #121, xfail(strict) chờ T051, T052; test_missing_datasheet_is_reported xanh. — Cập nhật 23/12 (Claude, Minh chưa rà): test_datasheet_for_every_dataset đã bỏ xfail từ 77ad7f6 (19/12); test_attribution_sources_listed đỏ ở e07a51f vì chưa có trang ghi công. Hàm `attribution_problems` đòi tệp hiển thị trong web/ có thật và chứa đúng chuỗi ghi công — bằng chứng: backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset, backend/tests/test_transparency_pack.py::test_attribution_sources_listed, backend/tests/test_transparency_pack.py::test_attribution_check_catches_gaps

### Cài đặt

- [x] T051 [US5] [GĐ1] [Vai E] [~2h] Viết datasheet dữ liệu tham chiếu: danh sách đội tổng hợp, đa giác vùng ngập tổng hợp quanh tâm xã tự sinh bằng chứng cho 44/59 sự vụ S1 tới khi F10 thay, bảng bí danh địa danh có biến thể không dấu và tên cũ — data/reference/datasheet.md (mới) — DoD: test_datasheet_for_every_dataset không còn báo data/reference — Cập nhật 23/12 (Claude, Minh chưa rà): data/reference/datasheet.md có từ 77ad7f6 (19/12), gồm mục bí danh và vùng ngập; xóa dòng giấy phép đầu tiên thì kiểm thử đỏ — bằng chứng: backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset
- [x] T052 [US5] [GĐ1] [Vai E] [~1h] Viết datasheet tệp ca đánh giá: số ca, nhãn chưa rà, vai trò phát triển, giấy phép; phối hợp chủ F24 về sổ đóng băng — eval/cases/datasheet.md (mới) — DoD: test_datasheet_for_every_dataset xanh — Cập nhật 23/12 (Claude, Minh chưa rà): eval/cases/datasheet.md có từ 77ad7f6 (19/12); xóa dòng giấy phép đầu tiên thì kiểm thử đỏ — bằng chứng: backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset
- [x] T053 [US5] [GĐ1] [Vai D] [~1h] Viết mục ghi công: dữ liệu bản đồ mở cộng đồng ODbL và nơi hiển thị trên bàn trực; lớp ngập vệ tinh EMSR848 và đa giác xã CC BY-IGO khi F10, F08 thay; rủi ro chủ quyền Hoàng Sa, Trường Sa và biện pháp khóa khung nhìn của F12 — docs/minh-bach/ghi-cong.md (mới) — DoD: test_attribution_sources_listed xanh — Cập nhật 23/12 (Claude, Minh chưa rà): docs/minh-bach/ghi-cong.md: tám nguồn (OSM ODbL cho nền và ranh xã, OCHA CC BY-IGO, ảnh Wikimedia, NASA GIBS, Open-Meteo, EMSR848, ranh xã COD-AB), mục rủi ro chủ quyền trỏ tới mã. Phát hiện khi đối chiếu: trang Toàn quốc chưa ghi công Open-Meteo (CC BY 4.0 đòi liên kết cạnh chỗ hiển thị), chưa ghi ảnh đã cắt, chưa ghi nguồn hình tỉnh; cả ba giao F41 (Vai D). Năm lần cố ý làm hỏng đều đỏ; Vai D chưa rà — bằng chứng: backend/tests/test_transparency_pack.py::test_attribution_sources_listed
- [x] T054 [US5] [GĐ1] [Vai B] [~1h] Thêm bước kiểm datasheet vào lệnh check, dùng chung hàm với kiểm thử — tools/transparency_pack.py — DoD: mã thoát 8 khi thiếu datasheet; test_datasheet_for_every_dataset gọi cùng hàm — bằng chứng: làm ở PR #121 (4086c09); trên repo báo 9 tập thiếu datasheet hoặc thiếu mục. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T055 [US5] [GĐ1] [Vai D] [~1h] Đóng ba khoảng hở ghi công của trang Toàn quốc mà T053 tìm ra: câu "Weather data by Open-Meteo.com" kèm liên kết cạnh lớp thời tiết và cột mưa (CC BY 4.0 đòi liên kết cạnh mọi chỗ hiển thị); câu ghi công ảnh tỉnh nói ảnh đã cắt và thu nhỏ (trường `edit` của photos.json); ghi nguồn hình tỉnh của vn-map-data.json; rồi đổi dòng Open-Meteo ở docs/minh-bach/ghi-cong.md thành đang dùng kèm tệp và chuỗi trong mã — web/src/components/vnmap/, docs/minh-bach/ghi-cong.md — DoD: test_attribution_sources_listed xanh với dòng Open-Meteo ghi đang dùng — bằng chứng: `web/src/components/vnmap/credits.tsx`, `backend/tests/test_transparency_pack.py::test_attribution_sources_listed`
- [ ] T074 [US5] [GĐ1] [Vai D] [~1h] Đóng các khoảng hở ghi công của hai màn 3D tìm ra ngày 24/12/2026: câu của ESA WorldCover trên màn Đông Hòa; liên kết "Weather data by Open-Meteo.com" và câu "Contains modified Copernicus Emergency Management Service information 2026" ở bảng thiên tai; nguồn ranh giới tỉnh, xã ở hộp Nguồn dữ liệu của màn cả nước; thẻ danh thắng nói ảnh đã thu nhỏ và cắt; rồi đổi ba dòng "thiếu ghi công" của bảng 3D ở docs/minh-bach/ghi-cong.md thành đang dùng kèm tệp và chuỗi trong mã — web/src/components/province3d/, web/src/components/nation3d/, docs/minh-bach/ghi-cong.md — DoD: test_attribution_sources_listed và test_every_source_on_screen_has_an_attribution_row xanh, bảng 3D không còn dòng "thiếu ghi công"

**Điểm kiểm (Checkpoint)**: AC-F28-17, AC-F28-18 kiểm được độc lập.

---

## Phase 7: User Story 6 — Khai báo sử dụng AI và phụ thuộc khớp với mã [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu (Goal)**: kiểm thử của T001 mở rộng cho dịch vụ bên thứ ba; khai báo cập nhật cho F28 và cho dịch vụ bản đồ
trong nước (đang làm — nhánh feat/goong-geo) khi được gộp.

**Kiểm thử độc lập (Independent Test)**: thêm mô-đun giả gọi một dịch vụ mới; kiểm thử khai báo đỏ.

### Kiểm thử (viết trước)

- [x] T060 [P] [US6] [GĐ1] [Vai E] [~1h] Kiểm mỗi mô-đun gọi dịch vụ bên thứ ba có dòng ở khai báo; khai báo không ghi cứng số ca kiểm thử mà không kèm commit; mở rộng test_direct_dependencies_are_declared cho nhóm dev của cả hai bên (test_outbound_services_declared, test_test_count_tied_to_commit, đỏ khi có mô-đun giả và ở sáu gói dev của web chưa khai) — backend/tests/test_khai_bao.py — DoD: hai kiểm thử đỏ với mô-đun giả trong thư mục tạm, xanh trên repo — Cập nhật 23/12 (Claude, Minh chưa rà): hai kiểm thử mới đỏ ở e8dcc89 trên repo (ba mô-đun gọi mạng chưa có ở mục 4; chín số ca kiểm thử không kèm commit); kiểm thử trên cây giả bắt mô-đun gọi `Session()`, mô-đun kế thừa `Session`, bỏ qua mô-đun chỉ nhập `httpx` để bắt lỗi; nhóm dev của hai phía đã vào kiểm thử phụ thuộc trực tiếp. Sáu lần cố ý làm hỏng đều đỏ — bằng chứng: backend/tests/test_khai_bao.py::test_outbound_services_declared, backend/tests/test_khai_bao.py::test_test_count_tied_to_commit, backend/tests/test_khai_bao.py::test_fake_tree_outbound_module_flagged

### Cài đặt

- [x] T061 [US6] [GĐ1] [Vai A] [~0.5h] Sau khi phần dịch vụ bản đồ và địa chỉ trong nước của nhánh feat/goong-geo được gộp: thêm dòng khai báo (điều khoản sử dụng, máy chủ ở Việt Nam và Singapore, dữ liệu gửi đi, chỉ ONLINE, POL-007) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: test_outbound_services_declared xanh với mô-đun mới — Cập nhật 23/12 (Claude, Minh chưa rà): dòng Goong ở mục 4 ghi điều khoản (đọc 10/12), máy chủ Việt Nam và Singapore theo issue #13 mục 6.3 (đội chưa xác minh với Goong), dữ liệu gửi đi, chỉ ONLINE (DEGRADED khi bật thêm cờ), POL-007 và điều kiện hợp đồng xử lý dữ liệu — bằng chứng: backend/tests/test_khai_bao.py::test_outbound_services_declared
- [x] T062 [US6] [GĐ1] [Vai A] [~0.5h] Khai báo AI cho mã và tài liệu F28 ở GĐ1; mục phụ thuộc giữ dòng lý do cho mọi phụ thuộc trực tiếp (thêm sáu gói dev của web còn thiếu ngày 10/12/2026) và trỏ tới docs/minh-bach/phu-thuoc.md cho danh sách đủ — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: test_khai_bao.py xanh; có dòng cho tools/transparency_pack.py và docs/minh-bach — Cập nhật 23/12 (Claude, Minh chưa rà): mục 4 thêm dòng `three`, sáu gói dev của web cộng `@types/three`, sáu gói mã máy chủ nhập trực tiếp (opentelemetry-api, opentelemetry-proto, requests, langchain-core, langsmith, starlette), đường dẫn các mô-đun gọi mạng, ghi chú pyyaml được `nlp/evaluate.py` nhập; câu dẫn tới `docs/minh-bach/phu-thuoc.md`; dòng 16/12 cho `tools/transparency_pack.py`, dòng 23/12 cho `docs/minh-bach` — bằng chứng: backend/tests/test_khai_bao.py::test_direct_dependencies_are_declared, backend/tests/test_khai_bao.py::test_imported_packages_are_declared, backend/tests/test_khai_bao.py::test_outbound_services_declared

**Điểm kiểm (Checkpoint)**: AC-F28-19, AC-F28-20 kiểm được độc lập.

---

## Phase 8: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T070 [GĐ1] [Vai A] [~1h] Chạy quickstart.md bước 1 đến 5 khi chặn mạng; đo thời gian lệnh build (SC-004) và ghi kết quả có nhãn đã đo; cập nhật trạng thái từng phần trong mục lục và cột Hiện trạng của spec — docs/minh-bach/README.md, specs/028-transparency-pack/spec.md — DoD: lệnh check thoát 0; mục lục khớp tệp có thật Cập nhật 23/12 (Claude, chưa đủ DoD nên chưa đánh dấu): bước 1, 3, 4, 5 đã chạy. Socket bị chặn trong tiến trình Python, không tắt mạng cả máy. `build` 1,16 và 1,13 giây, hai lần cho ba tệp giống nhau từng byte (SC-004, mục tiêu ≤ 60 giây). Bước 4 hỏng vì lệnh versions chỉ đọc JSONL trong khi nhật ký lưu bền đã là SQLite từ F02 T016; đã sửa kèm kiểm thử đỏ trước (d557e8c), quickstart sửa theo. `check` thoát 2 vì T018 chờ Vai A duyệt, nên DoD chưa đạt; bảng phụ thuộc và bảng phiên bản đã sinh lại. — Cập nhật 23/12 lần hai (Claude, Minh chưa rà): chạy lại bước 1 đến 6 trên `becbe71` khi socket bị chặn; `check` thoát 0 (1,65 giây), `build` 1,87 và 1,90 giây cho cùng byte (SC-004); mục lục đối chiếu lại, 26 đường dẫn đều có thật; cột Hiện trạng của spec ghi lại AC-F28-02, AC-F28-08, AC-F28-09, AC-F28-10 — bằng chứng: specs/028-transparency-pack/quickstart.md mục 5, lần chạy lại ngày 23/12/2026; docs/minh-bach/README.md; specs/028-transparency-pack/spec.md mục Hiện trạng
- [ ] T071 [GĐ1] [Vai A] [~1h] Tập trả lời bộ câu hỏi pháp lý của báo cáo dự án mục 12 bằng cách chỉ tới mục của gói; ghi biên bản (SC-007) — docs/minh-bach/README.md — DoD: biên bản có mọi câu hỏi pháp lý, mỗi câu chỉ tới một mục; câu chưa trả lời được thành việc mới Cập nhật 23/12 (Claude, chưa đánh dấu vì Vai A chưa tập): bản chuẩn bị docs/minh-bach/bien-ban-hoi-dap-phap-ly.md. Bản này có 6 câu pháp lý của mục 12 (câu 1, 2, 3 tách hai, 4, 15) và 7 câu của bộ hỏi đáp vấn đáp; mỗi câu chỉ tới một mục của gói. Hai khoảng hở thành việc mới T072, T073.
- [x] T072 [GĐ1] [Vai A] [~1.5h] Viết quy trình xử lý sự cố AI và sự cố dữ liệu cá nhân: ai phát hiện, ai bấm dừng tự động hóa (POL-024), ai báo ai; thông báo cơ quan có thẩm quyền theo Luật 134/2025/QH15 Điều 12 khoản 2; thông báo vi phạm trong 72 giờ theo Luật 91/2025/QH15 Điều 23 khoản 1 — docs/minh-bach/ (tệp mới), docs/minh-bach/README.md — DoD: mỗi bước chỉ tới vai, kênh và mốc thời gian; bước dựa vào chức năng có thật dẫn tới kiểm thử của chức năng đó; biên bản hỏi đáp pháp lý câu 3a không còn khoảng hở — Cập nhật 23/12 (Claude, Minh chưa rà): docs/minh-bach/quy-trinh-su-co.md có 13 bước, mỗi bước nêu ai làm, kênh, mốc thời gian; 5 bước dựa vào chức năng có thật dẫn 6 kiểm thử (nút dừng, hạ OFFLINE, hạ P1 có lý do, kiểm chứng nhật ký, chỉ chỉ huy bật lại); lệnh check --only dpia kiểm quy trình. Mốc nội bộ là đề xuất, Vai A chưa duyệt; tên cơ quan chuyên trách và kênh nộp chưa xác minh — bằng chứng: backend/tests/test_transparency_pack.py::test_incident_procedure_steps_are_actionable, ::test_incident_check_catches_gaps, ::test_check_dpia_reports_incident_step_without_deadline đỏ trước ở 615b03f, eb647fa; 5 lần cố ý phá bộ kiểm (bỏ nối vào check, chấp nhận thiếu tệp, bỏ kiểm kiểm thử có thật, bỏ kiểm căn cứ, bỏ kiểm ô kiểm thử) đều làm kiểm thử đỏ — Cập nhật 23/12 lần hai (Claude): Vai A duyệt quy trình như bản nháp qua câu hỏi, gồm các mốc nội bộ và mốc 72 giờ báo sự cố AI nghiêm trọng; ngưỡng "sự cố nghiêm trọng" vẫn chờ Chính phủ quy định — bằng chứng: docs/minh-bach/quy-trinh-su-co.md đầu tệp
- [x] T073 [GĐ1] [Vai A] [~1h] Viết cơ chế tiếp nhận và xử lý phản ánh, kiến nghị của người có dữ liệu bị xử lý theo Luật 91/2025/QH15 Điều 19 khoản 2 điểm d: kênh nhận, ai trả lời, trong bao lâu; chưa có kênh thì ghi chưa có và giao tính năng, không viết như đã có — docs/minh-bach/dpia.md, docs/minh-bach/README.md — DoD: DPIA có mục phản ánh chỉ tới kênh có thật hoặc việc đã giao; biên bản hỏi đáp pháp lý câu 3b không còn khoảng hở — Cập nhật 23/12 (Claude, Minh chưa rà): Vai A chọn làm kênh trong hệ thống; hợp đồng contracts/kenh-phan-anh.md; tin bắt đầu bằng "phản ánh" không có dấu hiệu cứu nạn vào hàng riêng, chỉ huy và quản trị phản hồi, đóng; chỉ chỉ huy xem số; DPIA có mục phản ánh (40 dòng trường mới) chỉ tới kênh có thật. Câu chữ PHAN_ANH_DA_NHAN và thời hạn lưu 12 tháng chờ Vai A duyệt; màn hình hàng phản ánh là việc của Vai D — bằng chứng: backend/tests/test_data_requests.py (41 ca) đỏ trước ở 076f6b3, xanh ở e25cd9f; 7 ca từ ngữ kêu cứu đỏ khi chỉ bỏ nhãn khac; 8 lần cố ý phá mã (bỏ từ kêu cứu, bỏ che số, bỏ kiểm vai ở hàng và ở phản hồi, cho quản trị xem số, cho Điều 19 mọi loại, bỏ lưu bền, bỏ xử lý ở cổng web) đều làm kiểm thử đỏ — Cập nhật 23/12 lần hai (Claude): Vai A duyệt qua câu hỏi câu chữ PHAN_ANH_DA_NHAN bản 2 (bỏ lời hứa trả lời qua số vì form web không bắt buộc số), hạn 10 ngày cho phan_anh và thời hạn giữ phản ánh 12 tháng — bằng chứng: backend/tests/test_templates.py::test_complaint_ack_carries_the_wording_vai_a_approved, backend/tests/test_data_requests.py::test_ack_uses_the_complaint_wording_vai_a_approved đỏ trước ở 4ddffe8

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

F28 không có phạm vi GĐ0, nên khối này chỉ có 3 việc, tổng 2,5h: Vai A 1,5h, Vai E 1h. Lý do làm trước đóng băng: khai
báo AI là tài liệu BTC có quyền kiểm, và ba câu sai đã biết (spec, mục Hiện trạng) là rủi ro uy tín. T002 làm chung một
commit với việc khai báo GĐ0 của F03 và F02 (cả hai spec đã có việc này), để dòng gói điểm khôi phục chỉ bị sửa một lần.
Cả ba việc cắt được mà không ảnh hưởng buổi demo; nếu cắt thì đổi nhãn sang [GĐ1] và chuyển khối. T001 và T002 vào
cùng một yêu cầu gộp mã: không gộp T001 khi kiểm thử còn đỏ, để bộ kiểm thử ở commit đóng băng không đỏ vì F28. Buổi demo 12/12 không
trình bày thẻ mô hình hay DPIA như đã có (AG8).

- T001 · Vai E · ~1h · kiểm thử đối chiếu khai báo AI với mã (đỏ trước T002)
- T002 · Vai A · ~1h · sửa câu sai của khai báo AI, chung commit với F03 và F02
- T003 · Vai A · ~0.5h · khai báo AI cho bản nháp F28, mục lục gói ghi trung thực

### GĐ1 (13/12 → 07/01)

Tuần theo báo cáo mục 10.2; đóng băng mã Chung kết ngày 05/01/2027. Tổng GĐ1 54h: Vai A 15,5h, Vai B 15h, Vai C 7,5h,
Vai D 1h, Vai E 15h. Con số này vượt cỡ M của danh mục (2–3 ngày-người, câu hỏi số 7 ở research.md). Nếu giữ cỡ M, làm
trước ba tiêu chí của danh mục (AC-F28-01, AC-F28-02, AC-F28-03) và cắt theo thứ tự:

1. T060, T061 (kiểm thử dịch vụ bên thứ ba trong khai báo; T037 vẫn giữ dòng DPIA), T054 (bước kiểm datasheet trong lệnh; kiểm thử T050 vẫn chạy).
2. T040, T041, T042 (hồ sơ tự phân loại; giữ T043 vì AC-F28-14 cần chính sách lưu giữ).
3. T016, T017 (bước kiểm lệch bảng trong CI; sinh bảng bằng tay trước khi nộp).

- T004 · Vai E · ~1h · tệp mẫu cho kiểm thử của gói
- T010 · Vai E · ~1.5h · kiểm thử bảng phủ mọi gói, chạy khi chặn mạng
- T011 · Vai E · ~1h · kiểm thử không đoán giấy phép, ngoại lệ cần lý do
- T012 · Vai E · ~0.5h · kiểm thử lệch bảng
- T013 · Vai B · ~4h · lệnh deps
- T014 · Vai B · ~1h · lệnh build, đầu ra tất định
- T015 · Vai B · ~1.5h · tầng ánh xạ và ngoại lệ
- T016 · Vai B · ~1h · bước kiểm lệch bảng
- T017 · Vai B · ~1h · bước CI, phối hợp F27
- T018 · Vai A · ~1.5h · điền bảng ánh xạ, duyệt ngoại lệ
- T020 · Vai E · ~1.5h · kiểm thử bảng phiên bản, nhật ký đứt chuỗi
- T021 · Vai C · ~1h · kiểm thử nguồn số đo của thẻ
- T022 · Vai C · ~0.5h · kiểm thử mục bắt buộc của thẻ
- T023 · Vai B · ~2h · lệnh versions
- T024 · Vai C · ~2h · bước kiểm thẻ mô hình
- T025 · Vai C · ~3h · viết thẻ mô hình
- T026 · Vai C · ~1h · điền số đo khi F24 có bảng kết quả
- T030 · Vai E · ~1h · kiểm thử trường DPIA
- T031 · Vai E · ~1.5h · kiểm thử kênh ra ngoài
- T032 · Vai E · ~0.5h · kiểm thử rủi ro mở
- T033 · Vai E · ~0.5h · kiểm thử thời hạn nhật ký và rủi ro nhật ký
- T034 · Vai A · ~4h · viết bản nháp DPIA
- T035 · Vai B · ~1.5h · bước kiểm trường DPIA
- T036 · Vai B · ~2h · bước kiểm kênh ra ngoài, mục luồng dữ liệu
- T037 · Vai A · ~0.5h · dòng DPIA cho dịch vụ bản đồ trong nước khi gộp
- T040 · Vai E · ~1h · kiểm thử hồ sơ tự phân loại và chính sách lưu giữ
- T041 · Vai A · ~2h · đối chiếu văn bản pháp luật gốc
- T042 · Vai A · ~2.5h · viết hồ sơ tự phân loại
- T043 · Vai A · ~2h · viết chính sách lưu giữ
- T050 · Vai E · ~1h · kiểm thử datasheet và ghi công
- T051 · Vai E · ~2h · datasheet dữ liệu tham chiếu
- T052 · Vai E · ~1h · datasheet tệp ca đánh giá
- T053 · Vai D · ~1h · mục ghi công
- T054 · Vai B · ~1h · bước kiểm datasheet
- T055 · Vai D · ~1h · ghi công Open-Meteo, ảnh đã cắt, nguồn hình tỉnh trên trang Toàn quốc
- T074 · Vai D · ~1h · ghi công WorldCover, Open-Meteo, GFM, nguồn ranh giới trên hai màn 3D
- T060 · Vai E · ~1h · kiểm thử khai báo dịch vụ bên thứ ba
- T061 · Vai A · ~0.5h · khai báo dịch vụ bản đồ trong nước khi gộp
- T062 · Vai A · ~0.5h · khai báo AI cho F28 GĐ1
- T070 · Vai A · ~1h · chạy quickstart, đo SC-004, cập nhật Hiện trạng
- T071 · Vai A · ~1h · tập hỏi–đáp pháp lý
- T072 · Vai A · ~1.5h · quy trình xử lý sự cố AI và dữ liệu cá nhân
- T073 · Vai A · ~1h · cơ chế tiếp nhận phản ánh của chủ thể dữ liệu

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F28-01 | `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles` (sẽ viết); `backend/tests/test_check_licenses.py::test_classify` (có sẵn) | T010, T013, T017, T018 |
| AC-F28-02 | `backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced` (sẽ viết) | T021, T024, T025, T026 |
| AC-F28-03 | `backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field`, `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` (sẽ viết) | T030, T031, T034, T035, T036 |
| AC-F28-04 | `backend/tests/test_transparency_pack.py::test_dependency_table_covers_lockfiles`, `backend/tests/test_transparency_pack.py::test_deps_offline_deterministic` (sẽ viết) | T010, T013, T014 |
| AC-F28-05 | `backend/tests/test_transparency_pack.py::test_unknown_license_not_guessed` (sẽ viết) | T011, T015, T018 |
| AC-F28-06 | `backend/tests/test_transparency_pack.py::test_table_drift_detected` (sẽ viết) | T012, T016, T017 |
| AC-F28-07 | `backend/tests/test_transparency_pack.py::test_review_packages_need_reason` (sẽ viết) | T011, T015, T018 |
| AC-F28-08 | `backend/tests/test_transparency_pack.py::test_versions_from_ledger_no_payload`, `backend/tests/test_transparency_pack.py::test_broken_ledger_stops` (sẽ viết); `backend/tests/test_ledger.py::test_reload_detects_file_edit` (có sẵn) | T020, T023 |
| AC-F28-09 | `backend/tests/test_transparency_pack.py::test_model_card_numbers_sourced` (sẽ viết) | T021, T024 |
| AC-F28-10 | `backend/tests/test_transparency_pack.py::test_model_card_sections`, `::test_model_card_matches_final_config_rules_and_tests`, `::test_model_card_repo_problems_are_reported` | T022, T025 |
| AC-F28-11 | `backend/tests/test_transparency_pack.py::test_dpia_covers_every_contract_field` (sẽ viết) | T030, T034, T035 |
| AC-F28-12 | `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` (sẽ viết); `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline` (có sẵn) | T031, T036 |
| AC-F28-13 | `backend/tests/test_transparency_pack.py::test_dpia_open_risks_not_closed_without_test`; `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked` (có sẵn, phần đã che) | T032, T034 |
| AC-F28-14 | `backend/tests/test_transparency_pack.py::test_retention_and_ledger_risks_listed` | T033, T034, T043 |
| AC-F28-15 | `backend/tests/test_transparency_pack.py::test_self_classification_sections` | T040, T041, T042 |
| AC-F28-16 | `backend/tests/test_transparency_pack.py::test_retention_policy_covers_data_classes` | T040, T043 |
| AC-F28-17 | `backend/tests/test_transparency_pack.py::test_datasheet_for_every_dataset` | T050, T051, T052, T054 |
| AC-F28-18 | `backend/tests/test_transparency_pack.py::test_attribution_sources_listed`, `::test_every_source_on_screen_has_an_attribution_row`, `::test_geo3d_notice_names_every_file` | T050, T053, T055, T074 |
| AC-F28-19 | `backend/tests/test_khai_bao.py::test_direct_dependencies_are_declared`, `backend/tests/test_khai_bao.py::test_imported_packages_are_declared`, `backend/tests/test_khai_bao.py::test_declared_usage_matches_imports` | T001, T002, T060, T062 |
| AC-F28-20 | `backend/tests/test_khai_bao.py::test_outbound_services_declared`; `backend/tests/test_transparency_pack.py::test_dpia_outbound_channels_zero_real_pii` | T060, T061, T037 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phụ thuộc ngoài F28** (không làm trùng, chỉ chờ hoặc phối hợp):
  - F02: tệp xuất nhật ký (GĐ1) làm đầu vào của lệnh versions; sửa ghi chú tự do và tọa độ trong nhật ký đóng rủi ro mở của
    DPIA (T033 chỉ kiểm rủi ro được ghi, không sửa nhật ký).
  - F03 (spec chính ở PR #7) và F02: việc khai báo GĐ0 của hai spec sửa dòng gói điểm khôi phục; T002 làm chung commit.
    Khi F03 dùng điểm khôi phục SQLite thật ở GĐ1, dòng khai báo đổi theo và T001 vẫn phải xanh.
  - F06, F18: che số máy bàn và họ tên trước khi gọi mô hình đám mây; DPIA ghi rủi ro mở tới khi kiểm thử của F18 xanh.
    Bảng luật và phiên bản bộ luật lấy từ F18.
  - F24: bảng chỉ số chế độ kết quả và sổ đóng băng (T026 chờ); vai trò tập trong datasheet tệp ca (T052).
  - F27: bước chặn giấy phép, sửa bộ phân loại (BSL-1.0, văn bản tự do), bảng giấy phép ảnh dịch vụ; T017 thêm bước vào
    cùng job, không thay bước của F27.
  - F10, F08, F12: thay lớp ngập và đa giác xã, ghi công trên giao diện, khóa khung nhìn (T051, T053 chỉ ghi lại).
  - F15, F17, F19, F26 (spec chính ở PR #8, #9, #10, #11) và F05, F16 (đang làm): kênh và trường dữ liệu mới của các tính
    năng này vào DPIA qua bước kiểm tự động (T030, T031), không cần sửa tay F28.
  - Phần dịch vụ bản đồ và địa chỉ trong nước: đang làm — nhánh feat/goong-geo; T037 và T061 chờ nhánh được gộp.
- **Trong F28**:
  - T001 trước T002; T004 trước mọi kiểm thử GĐ1.
  - T010, T011, T012 trước T013 … T016; T013 trước T014, T015, T016, T018; T016 trước T017.
  - T020 trước T023; T021, T022 trước T024, T025; T025 trước T026.
  - T030 … T033 trước T034, T035, T036; T036 trước T037.
  - T040 trước T042, T043; T041 trước T042.
  - T050 trước T051, T052, T053, T054.
  - T060 trước T061; T013 trước T062.
  - Mọi việc trước T070; T070 trước T071.
- **Song song**: các việc có `[P]` trong cùng phase chỉ thêm hàm kiểm thử mới vào cùng tệp (thêm hàm, không sửa hàm của
  người khác).

## Ví dụ chạy song song (Parallel Example)

```text
11/12 (trước 16:00): Vai E làm T001; Vai A làm T002 sau khi T001 đỏ, rồi T003.
Tuần 1 GĐ1: Vai E làm T004, T010, T011, T012, T020; Vai B làm T013, T014; Vai C viết T021, T022; Vai A làm T041.
Tuần 2 GĐ1: Vai B làm T015, T016, T023, T035; Vai A làm T018, T034; Vai E viết T030 … T033, T040, T050; Vai C làm T024, T025.
Tuần 3 GĐ1: Vai B làm T017, T036, T054; Vai A làm T042, T043, T062; Vai E làm T051, T052, T060; Vai D làm T053.
Tuần 4 GĐ1: T026 khi F24 có bảng kết quả; T037, T061 khi nhánh bản đồ được gộp; Vai A làm T070, T071.
```

## Chiến lược triển khai (Implementation Strategy)

1. GĐ0: chỉ sửa khai báo AI và thêm kiểm thử giữ nó đúng (T001, T002, T003). Không viết lệnh sinh gói.
2. GĐ1 tuần 1–2: ba tiêu chí của danh mục trước (bảng phụ thuộc, thẻ mô hình có bước kiểm nguồn, DPIA có bước kiểm trường
   và kênh). Đây là phần tối thiểu nếu giữ cỡ M.
3. GĐ1 tuần 3: hồ sơ tự phân loại, chính sách lưu giữ, datasheet, ghi công.
4. Trước 05/01/2027: T070 chạy toàn bộ gói khi chặn mạng; Vai A rà và duyệt từng phần trước khi nộp.
