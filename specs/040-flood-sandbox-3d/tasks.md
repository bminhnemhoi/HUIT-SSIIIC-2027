---
description: "Danh sách việc của F40 — Sa bàn 3D nước dâng"
---

# Tasks: F40 — Sa bàn 3D nước dâng

**Đầu vào (Input)**: `specs/040-flood-sandbox-3d/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2). Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt. Riêng T030 là hàng rào: xanh ngay từ đầu và phải giữ xanh.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F40 ở commit 3b461f6, nên không có việc `[x]`.

**Đối chiếu mã**: commit `3b461f6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi hộ trong kiểm thử là tổng hợp. Kiểm thử của máy chủ dùng mô hình độ cao tổng
  hợp nhỏ dựng trong kiểm thử, không cần tải dữ liệu thật.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: giấy phép, dữ liệu nguồn và một phép thử kỹ thuật phải có trước mọi việc khác.

- [ ] T001 [GĐ1] [Vai A] [~1h] Đọc nguyên văn giấy phép Copernicus DEM GLO-30, chép câu ghi nguồn bắt buộc; chốt sai số độ cao u, ngưỡng "ngập tới mái" 150 cm, ngưỡng trùng khớp 50% và danh sách giấy phép cho phép — data/sandbox/sources.toml — DoD: mục "Câu hỏi chờ người khác trả lời" của research.md có câu trả lời, người chốt và ngày; `attribution` không còn chỗ trống
- [ ] T002 [GĐ1] [Vai E] [~2h] Script tải 4 ô GLO-30 của khung S1 từ kho dữ liệu mở, đối chiếu mã kiểm, bỏ qua ô đã có — data/tools/sandbox/fetch_dem.py — DoD: chạy hai lần chỉ tải một lần; mã kiểm khớp `sources.toml`; thư mục tải nằm trong `.gitignore`
- [ ] T003 [GĐ1] [Vai D] [~3h] Phép thử R-05: lớp `color-relief` trên nguồn HAND khác nguồn địa hình, đổi biểu thức liên tục bằng `setPaintProperty`, đo tốc độ khung hình trên laptop demo với ô mẫu — specs/040-flood-sandbox-3d/research.md — DoD: R-05 ghi "đạt" hoặc "không đạt", số khung/giây, cấu hình máy, và phương án được chọn (A hoặc B)
- [ ] T004 [GĐ1] [Vai B] [~0.5h] Khai báo numpy trực tiếp cho `backend/` và nhóm phụ thuộc dựng `sandbox-build` (rasterio, whitebox, pillow) — backend/pyproject.toml — DoD: `uv lock` cập nhật; `python tools/check_licenses.py` xanh

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: script dựng dữ liệu sa bàn, hợp đồng và bộ tính dùng chung cho mọi story.

- [ ] T005 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử dựng (đỏ): giấy phép ngoài danh sách cho phép, câu ghi nguồn rỗng, định dạng ô có mất dữ liệu đều làm script dừng và không ghi tệp kết quả — backend/tests/test_sandbox_build.py — DoD: test_build_refuses_unlisted_licence đỏ
- [ ] T006 [P] [GĐ1] [Vai E] [~1h] Viết kiểm thử tái lập (đỏ): mô hình độ cao tổng hợp 64 × 64 ô hình thung lũng có sông; dựng hai lần so mã kiểm mọi tệp; HAND bằng 0 trên lòng sông và tăng dần lên sườn — backend/tests/test_sandbox_build.py — DoD: test_build_is_reproducible, test_hand_zero_on_stream đỏ
- [ ] T007 [P] [GĐ1] [Vai B] [~1h] Viết kiểm thử hợp đồng (đỏ): `Band` thấp ≤ giữa ≤ cao; mực là bội 10; `StageBaseline` bắt buộc phiên bản lớp và chỉ số khi nguồn là lớp ngập; `SimulatedWatch` hết hiệu lực phải có lý do và thời điểm — backend/tests/test_sandbox_models.py — DoD: test_sandbox_contracts_validate đỏ
- [ ] T008 [P] [GĐ1] [Vai B] [~1h] Viết kiểm thử gán HAND cho hộ (đỏ): hộ có tọa độ nhà, hộ chỉ có tâm thôn, hộ ngoài khu vực, hộ ở ô thiếu dữ liệu; giá trị gán bằng giá trị đọc trực tiếp từ lưới — backend/tests/test_sandbox_engine.py — DoD: test_household_hand_matches_grid đỏ
- [ ] T009 [P] [GĐ1] [Vai B] [~1h] Viết kiểm thử bộ tính (đỏ): mọi cặp mực h1 < h2 trên lưới 0–600 cm có tập nhà ở h1 nằm trong tập ở h2 và diện tích, số nóc nhà, số hộ không giảm; kết quả có đủ diện tích, nóc nhà, hộ, hộ yếu thế, nhà có thể ngập tới mái, hộ chưa rõ — backend/tests/test_sandbox_engine.py — DoD: test_stage_monotone, test_stage_result_has_all_counts đỏ
- [ ] T010 [P] [GĐ1] [Vai B] [~1h] Viết kiểm thử mực nền (đỏ): lưới tổng hợp và đa giác dựng sẵn cho mực đúng là 120 cm; lớp trống cho 0 cm nhãn "chưa hiệu chỉnh"; chỉ số dưới ngưỡng cho `trusted = false` — backend/tests/test_sandbox_baseline.py — DoD: test_baseline_fit_known_stage, test_baseline_empty_layer đỏ
- [ ] T011 [GĐ1] [Vai E] [~2h] Đọc `sources.toml`, kiểm giấy phép, câu ghi nguồn, định dạng ô, mã kiểm ô nguồn; ghi `manifest.json` — data/tools/sandbox/build.py — DoD: T005 xanh
- [ ] T012 [GĐ1] [Vai E] [~4h] Chuỗi dựng HAND theo research.md R-03: ghép, cắt có vùng đệm, chiếu UTM 49N, xả trũng, hướng dòng chảy, tích lũy, tách sông, HAND, cắt vùng đệm; ghi `hand_cm.npy` và `hand_transform.json` — data/tools/sandbox/build.py — DoD: T006 phần HAND xanh; chạy trên khung S1 xong, thời gian chạy ghi vào quickstart.md
- [ ] T013 [GĐ1] [Vai E] [~3h] Ô Terrarium PNG zoom 8–12 cho độ cao và HAND, đóng gói PMTiles, bản sao manifest cho web, `CHECKSUMS.txt`; cố định thứ tự ghi, bỏ dấu thời gian — data/tools/sandbox/tiles.py — DoD: T006 xanh toàn bộ; tổng dung lượng ghi vào quickstart.md
- [ ] T014 [GĐ1] [Vai E] [~1.5h] Biểu đồ tích lũy HAND theo ô 200 m trùng lưới ô của F38 — data/tools/sandbox/build.py — DoD: tổng số ô có dữ liệu bằng số ô có dữ liệu của lưới trong khung; tệp `cells_hist.npz` có trong `CHECKSUMS.txt`
- [ ] T015 [GĐ1] [Vai B] [~1.5h] Hợp đồng `SandboxDataset`, `StageBaseline`, `FloodStageResult`, `Band`, `HouseholdStage`, `SimulatedWatch`, `WatchPreview` — backend/src/cuunan/sandbox/models.py — DoD: T007 xanh; pyright 0 lỗi
- [ ] T016 [GĐ1] [Vai B] [~2h] Nạp dữ liệu sa bàn ở chế độ ánh xạ bộ nhớ, đối chiếu mã kiểm với manifest, gán HAND cho từng hộ của sổ F38 — backend/src/cuunan/sandbox/dataset.py — DoD: T008 xanh
- [ ] T017 [GĐ1] [Vai B] [~3h] Bộ tính: đường cong theo bước 10 cm (diện tích, nóc nhà theo ô), danh sách hộ sắp theo HAND, đếm hộ, hộ yếu thế, nhà có thể ngập tới mái, hộ chưa rõ, hộ ngoài khu vực — backend/src/cuunan/sandbox/engine.py — DoD: T009 xanh
- [ ] T018 [GĐ1] [Vai B] [~2h] Mực nền: phủ đa giác lớp ngập lên lưới trong cửa sổ đánh giá, chọn mực theo chỉ số trùng khớp, tính lại khi phiên bản lớp đổi — backend/src/cuunan/sandbox/baseline.py — DoD: T010 xanh

---

## Phase 3: User Story 1 — Kéo thanh mực nước, thấy nước dâng và số đếm tức thì [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: sa bàn 3D có thanh mực nước, mặt nước, nhà nổi khối và bảng số tính lại tức thì.

**Kiểm thử độc lập**: nạp dữ liệu mẫu và sổ hộ mẫu; đặt 0, +50, +100 cm; đọc số và thời gian; so tập nhà.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T019 [P] [US1] [GĐ1] [Vai B] [~1h] Viết kiểm thử API (đỏ): `meta`, `households` sắp theo HAND, `curves`, `stage` khớp bộ tính; độ lệch ngoài khoảng hoặc không chia hết cho 10 trả 422; chưa có dữ liệu trả 503 — backend/tests/test_sandbox_api.py — DoD: test_sandbox_endpoints, test_stage_rejects_bad_delta, test_missing_data_503 đỏ
- [ ] T020 [P] [US1] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử đầu–cuối (đỏ): mở sa bàn, đặt +50 cm, bảng số đổi trong ≤ 1 giây, có nhãn "mô phỏng ước tính", thanh đi bước 10 cm trong −100…+300; số trên giao diện khớp `GET /api/sandbox/stage` ở 0, +50, +100; dòng mực nền ghi phiên bản lớp và chỉ số — web/e2e/sandbox.spec.ts — DoD: ca "slider updates numbers and matches API" đỏ
- [ ] T021 [P] [US1] [GĐ1] [Vai D] [~1h] Viết kiểm thử thẻ nhà (đỏ): thẻ chỉ có mã hộ, thôn, cờ, trạng thái, lớp độ sâu; không có số xăng-ti-mét, tên hay số điện thoại; nhà một tầng sâu từ 1,5 m có nhãn "có thể ngập tới mái" và dòng đếm riêng — web/e2e/sandbox.spec.ts — DoD: ca "house card shows depth class only" đỏ

### Cài đặt

- [ ] T022 [US1] [GĐ1] [Vai B] [~2h] Router `/api/sandbox`: `meta`, `households`, `curves`, `stage`; kiểm vai theo F26; 422 và 503 theo contracts/sandbox-api.md — backend/src/cuunan/api/sandbox.py — DoD: T019 xanh
- [ ] T023 [US1] [GĐ1] [Vai D] [~3h] Màn sa bàn: bản đồ có địa hình, bóng đổ, nguồn HAND, lớp mặt nước (phương án chọn ở T003), giới hạn khung S1 — web/src/app/(console)/sa-ban/page.tsx — DoD: trang mở được; mặt nước hiện ở mực nền
- [ ] T024 [US1] [GĐ1] [Vai D] [~3h] Thanh mực nước −100…+300 cm bước 10, nhãn có dấu, đổi biểu thức mặt nước; bảng số tra đường cong và tìm nhị phân trên danh sách hộ — web/src/components/sandbox/stage-slider.tsx — DoD: phần thanh trượt và thời gian của T020 xanh
- [ ] T025 [US1] [GĐ1] [Vai D] [~2.5h] Nhà nổi khối (ô 8 m, cao 3,5 m hoặc 7 m), màu theo lớp độ sâu và trạng thái hộ, viền "ngập tới mái"; hộ theo thôn vẽ bằng điểm; thẻ khi bấm — web/src/components/sandbox/houses-layer.tsx — DoD: T021 xanh
- [ ] T026 [US1] [GĐ1] [Vai D] [~1.5h] Dòng mực nền "theo lớp ngập V, khớp N%", cảnh báo "mực nền chưa tin cậy", nhãn "chưa hiệu chỉnh" — web/src/components/sandbox/baseline-note.tsx — DoD: phần mực nền của T020 xanh
- [ ] T027 [US1] [GĐ1] [Vai D] [~1h] Lối vào sa bàn từ thanh trên của bàn trực, chỉ hiện với `truc_xa` và `chi_huy`; trang công khai không có liên kết — web/src/components/app-header.tsx — DoD: kiểm thử khói của bàn trực vẫn xanh; nút hiện đúng vai

---

## Phase 4: User Story 2 — Con số trung thực: nguồn, độ phân giải, khoảng sai số [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: mỗi số có khoảng sai số, nguồn và câu giới hạn; phóng đại không đổi số; sa bàn không là đầu vào của quyết định.

**Kiểm thử độc lập**: dữ liệu mẫu có sai số cấu hình; đọc bảng số ở ba mực; đổi phóng đại; tắt sổ hộ.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T028 [P] [US2] [GĐ1] [Vai B] [~1h] Viết kiểm thử khoảng sai số (đỏ): giá trị thấp tính ở mực − u, cao ở mực + u, kẹp ở 0, làm tròn xuống bước 10 cm — backend/tests/test_sandbox_engine.py — DoD: test_band_uses_vertical_error đỏ
- [ ] T029 [P] [US2] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử chưa có sổ hộ (đỏ): số hộ là rỗng, diện tích và số nóc nhà ước tính theo ô vẫn có — backend/tests/test_sandbox_engine.py — DoD: test_no_registry_keeps_area_and_roofs đỏ
- [ ] T030 [P] [US2] [GĐ1] [Vai E] [~1h] Viết hàng rào cô lập: không mô-đun nào của `triage/`, `fusion/`, `dispatch/`, `graph/` nhập `cuunan.sandbox`; đổi mực sa bàn không đổi kết quả xếp ưu tiên và đề xuất điều động khi phát lại S1 — backend/tests/test_sandbox_isolation.py — DoD: test_sandbox_not_imported_by_decision_path, test_stage_change_keeps_triage xanh và chạy trong CI
- [ ] T031 [P] [US2] [GĐ1] [Vai D] [~1h] Viết kiểm thử đầu–cuối bảng số (đỏ): có nguồn, năm, độ phân giải, sai số, phiên bản, câu giới hạn; phóng đại ×2 hiện nhãn và số không đổi; xã không có sổ hộ hiện "Chưa có sổ hộ" — web/e2e/sandbox.spec.ts — DoD: ca "numbers panel is honest" đỏ

### Cài đặt

- [ ] T032 [US2] [GĐ1] [Vai B] [~1h] Khoảng sai số và nhánh chưa có sổ hộ trong bộ tính — backend/src/cuunan/sandbox/engine.py — DoD: T028, T029 xanh
- [ ] T033 [US2] [GĐ1] [Vai D] [~2.5h] Bảng số: giá trị giữa và khoảng, nhãn "mô phỏng ước tính", nguồn, câu giới hạn, dòng "ngoài khu vực mô hình", ghi chú "ước tính theo ô 200 m", "Chưa có sổ hộ" — web/src/components/sandbox/numbers-panel.tsx — DoD: phần bảng số của T031 xanh
- [ ] T034 [US2] [GĐ1] [Vai D] [~1h] Điều khiển phóng đại 1×, 2×, 3× và nhãn "Độ cao phóng đại ×N" — web/src/components/sandbox/exaggeration-control.tsx — DoD: phần phóng đại của T031 xanh

---

## Phase 5: User Story 3 — Đưa hộ bị ảnh hưởng vào hàng rà soát, chỉ là gợi ý [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: người chỉ huy chốt danh sách theo dõi mô phỏng qua bản xem trước; hàng rà soát của F38 hiện các hộ đó sau hộ
đang ngập; không sự vụ hay tin nào được tạo.

**Kiểm thử độc lập**: sổ hộ mẫu nhiều trạng thái, trong và ngoài vùng ngập thật; chốt ở +50 cm bằng hai vai; đọc hàng rà
soát, độ phủ, hàng sự vụ, nhật ký.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T035 [P] [US3] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử bản xem trước và ghi (đỏ): đếm hộ sẽ thêm, bỏ qua vì đã rõ, đã ở hàng rà soát; mã xem trước lệch cho 409; sau khi ghi không có sự vụ, tin gửi hay lệnh điều đội mới; bản ghi nhật ký không có tọa độ, tên, số điện thoại — backend/tests/test_sandbox_watch.py — DoD: test_preview_counts, test_watch_creates_no_incident_or_message, test_stale_token_409 đỏ
- [ ] T036 [P] [US3] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử vai (đỏ): `truc_xa` gọi tạo hoặc xóa danh sách nhận 403 và không có bản ghi nào — backend/tests/test_sandbox_watch.py — DoD: test_duty_officer_cannot_watch đỏ
- [ ] T037 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử vòng đời (đỏ): chỉ một danh sách hiệu lực mỗi xã; thay, xóa, đóng đợt cho đúng lý do và bản ghi nhật ký; danh sách giữ phiên bản dữ liệu và mực tuyệt đối khi dữ liệu dựng lại — backend/tests/test_sandbox_watch.py — DoD: test_single_active_watch, test_episode_close_expires_watch, test_watch_keeps_dataset_version đỏ
- [ ] T038 [P] [US3] [GĐ1] [Vai E] [~1h] Viết kiểm thử hàng rà soát (đỏ) theo contracts/review-queue-extension.md mục 4: dòng mô phỏng sau dòng vùng ngập, một dòng mỗi hộ, độ phủ không đổi, hộ đã rõ mất dòng — backend/tests/test_sandbox_review.py — DoD: test_simulated_rows_after_flood_rows, test_coverage_unchanged_by_watch, test_household_in_both_sources_has_one_flood_row, test_known_status_drops_simulated_row đỏ
- [ ] T039 [P] [US3] [GĐ1] [Vai D] [~1h] Viết kiểm thử đầu–cuối (đỏ): `chi_huy` thấy nút, xem trước, xác nhận, hàng rà soát có nhãn "theo mô phỏng +50 cm"; `truc_xa` không thấy nút — web/e2e/sandbox.spec.ts — DoD: ca "commander pins households" đỏ

### Cài đặt

- [ ] T040 [US3] [GĐ1] [Vai B] [~2.5h] Dịch vụ danh sách theo dõi: bản xem trước, mã xem trước, ghi, thay, xóa, hết hiệu lực; kho trong bộ nhớ; bản ghi `SANDBOX:*` — backend/src/cuunan/sandbox/watch.py — DoD: T035, T037 xanh
- [ ] T041 [US3] [GĐ1] [Vai B] [~1h] Điểm `watch:preview`, `watch` (POST, GET, DELETE), kiểm vai `chi_huy` — backend/src/cuunan/api/sandbox.py — DoD: T036 xanh
- [ ] T042 [US3] [GĐ1] [Vai B] [~2h] Mở rộng hàng rà soát của F38: hai trường mới của `ReviewRow`, hợp hai nguồn, thứ tự; đóng đợt gọi hết hiệu lực danh sách (phối hợp chủ F38) — backend/src/cuunan/households/review.py — DoD: T038 xanh; kiểm thử của F38 vẫn xanh
- [ ] T043 [US3] [GĐ1] [Vai D] [~2h] Nút "đưa các hộ này vào rà soát" chỉ cho `chi_huy`, hộp xem trước, xác nhận, hiện danh sách đang hiệu lực và nút xóa — web/src/components/sandbox/watch-dialog.tsx — DoD: phần sa bàn của T039 xanh
- [ ] T044 [US3] [GĐ1] [Vai D] [~1h] Nhãn "theo mô phỏng +X cm" và nhóm dòng mô phỏng sau dòng vùng ngập trong thẻ "Rà soát hộ" của bàn trực (phối hợp chủ F12) — web/src/components/console/household-review.tsx — DoD: T039 xanh toàn bộ

---

## Phase 6: User Story 4 — Chạy ngoại tuyến, hạ cấp 2D và dùng được bằng bàn phím [GĐ1] (Ưu tiên story: Cao)

**Mục tiêu**: sa bàn chạy khi rút mạng, có bản 2D và chế độ không bản đồ cùng con số, điều khiển được bằng bàn phím.

**Kiểm thử độc lập**: chặn mọi yêu cầu ra Internet; ba cấu hình dựng hình; giảm chuyển động; chỉ dùng bàn phím.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T045 [P] [US4] [GĐ1] [Vai D] [~1h] Viết kiểm thử ngoại tuyến (đỏ): chặn mọi yêu cầu ngoài máy cục bộ; địa hình, mặt nước, nhà và bảng số vẫn hiện; không yêu cầu nào bị chặn được gửi — web/e2e/sandbox-offline.spec.ts — DoD: ca "sandbox works offline" đỏ
- [ ] T046 [P] [US4] [GĐ1] [Vai D] [~1.5h] Viết kiểm thử hạ cấp (đỏ): giảm chuyển động cho bản 2D cùng số; trình duyệt tắt WebGL cho chế độ không bản đồ còn thanh trượt và bảng số; khung 390 px cho bản 2D, bảng số ở trên, vùng chạm của thanh từ 44 px — web/e2e/sandbox-fallback.spec.ts — DoD: ba ca đỏ
- [ ] T047 [P] [US4] [GĐ1] [Vai D] [~1h] Viết kiểm thử bàn phím và trợ năng (đỏ): mũi tên ±10, Page Up/Page Down ±50, Home/End tới hai đầu, nút "Về mực hiện tại"; `aria-valuetext` có số hộ; giảm chuyển động thì chọn nhà không làm bản đồ chuyển động — web/e2e/sandbox-a11y.spec.ts — DoD: hai ca đỏ

### Cài đặt

- [ ] T048 [US4] [GĐ1] [Vai D] [~1.5h] Chọn chế độ khi mở (3D, 2D, không bản đồ) theo research.md R-09; đổi tay và nhớ lựa chọn trên máy — web/src/components/sandbox/render-mode.ts — DoD: ca giảm chuyển động của T046 xanh
- [ ] T049 [US4] [GĐ1] [Vai D] [~1.5h] Bản 2D: tắt địa hình, góc nghiêng 0, nhà vẽ phẳng; mặt nước và số giữ nguyên — web/src/components/sandbox/sandbox-map.tsx — DoD: số ở 2D bằng số ở 3D trong T046
- [ ] T050 [US4] [GĐ1] [Vai D] [~1h] Chế độ không bản đồ: thanh trượt, bảng số và dòng "Máy này không vẽ được bản đồ; các con số vẫn đúng" — web/src/app/(console)/sa-ban/page.tsx — DoD: ca WebGL tắt của T046 xanh
- [ ] T051 [US4] [GĐ1] [Vai D] [~1h] Bàn phím, `aria-valuetext`, nút "Về mực hiện tại" — web/src/components/sandbox/stage-slider.tsx — DoD: ca bàn phím của T047 xanh
- [ ] T052 [US4] [GĐ1] [Vai D] [~1h] Giảm chuyển động: mặt nước đổi ngay, không bay góc nhìn, không xoay tự động — web/src/components/sandbox/sandbox-map.tsx — DoD: ca giảm chuyển động của T047 xanh
- [ ] T053 [US4] [GĐ1] [Vai D] [~1h] Bố cục màn hẹp: bảng số trên bản đồ, thanh trượt vùng chạm từ 44 px — web/src/app/(console)/sa-ban/page.tsx — DoD: ca 390 px của T046 xanh
- [ ] T054 [US4] [GĐ1] [Vai E] [~1.5h] Dữ liệu sa bàn đọc từ `web/public/sandbox/` qua giao thức PMTiles, không URL ngoài; script tải gói đã dựng và đối chiếu mã kiểm — data/tools/sandbox/fetch.py — DoD: T045 xanh trên máy vừa chạy script

---

## Phase 7: User Story 5 — Mượt trên laptop demo [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: đạt ngưỡng khung hình và thời gian mở; máy yếu được đề nghị chuyển 2D.

**Kiểm thử độc lập**: kịch bản tự động xoay, zoom, kéo thanh trên laptop demo; ghi cấu hình máy.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T055 [P] [US5] [GĐ1] [Vai E] [~2h] Viết kịch bản đo (đỏ cho tới khi đạt): đếm khung hình khi xoay, zoom 30 giây và khi kéo thanh 10 giây, đo thời gian từ mở tới khi đủ lớp và bảng số, ghi trung vị và cấu hình máy — web/e2e/sandbox-perf.spec.ts — DoD: ca "median fps at least 45" và "opens within 3s" chạy được và in số đo
- [ ] T056 [P] [US5] [GĐ1] [Vai D] [~0.5h] Viết kiểm thử đề nghị chuyển 2D (đỏ): giả lập tốc độ khung hình thấp trong 5 giây đầu thì hiện đề nghị, không tự chuyển, lựa chọn được nhớ — web/e2e/sandbox-fallback.spec.ts — DoD: ca "slow machine gets 2D suggestion" đỏ

### Cài đặt

- [ ] T057 [US5] [GĐ1] [Vai D] [~1.5h] Bộ đo tốc độ khung hình 5 giây đầu, đề nghị chuyển 2D, nhớ lựa chọn — web/src/components/sandbox/fps-probe.ts — DoD: T056 xanh
- [ ] T058 [US5] [GĐ1] [Vai D] [~3h] Tối ưu theo research.md R-10: giới hạn mức zoom ô, gộp cập nhật thanh theo khung hình, bớt lớp khi nghiêng sát, không dựng lại nguồn khi đổi mực — web/src/components/sandbox/sandbox-map.tsx — DoD: T055 đạt trên laptop demo hoặc số đo thật ghi rõ phần chưa đạt
- [ ] T059 [US5] [GĐ1] [Vai E] [~1h] Chạy T055 trên laptop demo, ghi kết quả, cấu hình máy và mã commit — specs/040-flood-sandbox-3d/quickstart.md — DoD: bảng kết quả đo ở quickstart.md bước 5 có số thật

---

## Phase 8: User Story 6 — Dữ liệu sa bàn dựng lại được và đúng giấy phép [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: câu ghi nguồn hiện trên bản đồ; phiên bản dữ liệu hiển thị; gói dữ liệu tải về được kiểm mã kiểm.

**Kiểm thử độc lập**: mở sa bàn đọc dòng ghi nguồn và phiên bản; sửa một byte của gói đã tải rồi chạy script tải.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T060 [P] [US6] [GĐ1] [Vai D] [~0.5h] Viết kiểm thử đầu–cuối (đỏ): dòng ghi nguồn nguyên văn từ manifest hiện trên bản đồ; bảng số ghi phiên bản dữ liệu; danh sách theo dõi cũ hiện phiên bản và mực của nó — web/e2e/sandbox.spec.ts — DoD: ca "attribution and dataset version shown" đỏ
- [ ] T061 [P] [US6] [GĐ1] [Vai E] [~0.5h] Viết kiểm thử script tải (đỏ): tệp bị sửa một byte làm script dừng và không chép vào `web/public/sandbox/` — backend/tests/test_sandbox_build.py — DoD: test_fetch_rejects_tampered_file đỏ

### Cài đặt

- [ ] T062 [US6] [GĐ1] [Vai D] [~1h] Điều khiển ghi nguồn đọc câu ghi nguồn từ manifest; hiện phiên bản dữ liệu và phiên bản của danh sách theo dõi — web/src/components/sandbox/sandbox-map.tsx — DoD: T060 xanh
- [ ] T063 [US6] [GĐ1] [Vai E] [~1.5h] Đối chiếu mã kiểm trong script tải; hướng dẫn dựng, tải, ghi nguồn; đăng gói đã dựng làm tệp đính kèm của một bản phát hành — data/sandbox/README.md — DoD: T061 xanh; người khác trong đội tải và mở được sa bàn theo README

---

## Phase 9: User Story 7 — Thay nguồn độ cao và mực nền qua bộ nối có bản giả lập [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: thêm nguồn độ cao chi tiết hơn và nguồn mực trạm đo mà không sửa mã; bản giả lập ghi nhãn "mô phỏng".

**Kiểm thử độc lập**: khai báo nguồn mẫu thứ hai; bật bản giả lập trạm đo; đổi mực đo.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T064 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử nguồn thứ hai (đỏ): khai báo nguồn tổng hợp độ phân giải 10 m trong `sources.toml` mẫu, dựng không sửa mã, manifest ghi độ phân giải và sai số mới — backend/tests/test_sandbox_build.py — DoD: test_second_source_builds_without_code_change đỏ
- [ ] T065 [P] [US7] [GĐ2+] [Vai B] [~1h] Viết kiểm thử trạm đo mô phỏng (đỏ): bản giả lập báo tăng 40 cm làm mực nền dịch 40 cm, nguồn là "trạm đo mô phỏng"; xếp ưu tiên, sự vụ và danh sách theo dõi không đổi — backend/tests/test_sandbox_baseline.py — DoD: test_simulated_gauge_shifts_baseline_only đỏ

### Cài đặt

- [ ] T066 [US7] [GĐ2+] [Vai E] [~3h] Bộ nối nguồn độ cao: nhiều nguồn trong `sources.toml` (tệp trên máy, danh sách ô từ xa), chọn nguồn bằng tham số dòng lệnh — data/tools/sandbox/sources.py — DoD: T064 xanh
- [ ] T067 [US7] [GĐ2+] [Vai B] [~2.5h] Giao diện `StageSource` với hai cài đặt `FloodLayerCalibration` và `SimulatedGauge`; chọn bằng cấu hình — backend/src/cuunan/sandbox/stage_source.py — DoD: T065 xanh
- [ ] T068 [US7] [GĐ2+] [Vai E] [~1h] Mực trạm đo mô phỏng theo giờ cho S1, dữ liệu tổng hợp có nhãn — data/scenarios/S1-dong-dak-lak-2025-11/gauge.json — DoD: `python data/tools/check_scenario.py` vẫn xanh
- [ ] T069 [US7] [GĐ2+] [Vai D] [~0.5h] Nhãn "theo trạm đo (mô phỏng)" ở dòng mực nền — web/src/components/sandbox/baseline-note.tsx — DoD: kiểm thử đầu–cuối có ca trạm đo mô phỏng xanh
- [ ] T070 [US7] [GĐ2+] [Vai B] [~3h] Hiệu chỉnh mực nền theo từng đoạn sông (mỗi đoạn một mực) khi có nhiều vùng ngập ở các lưu vực khác nhau — backend/src/cuunan/sandbox/baseline.py — DoD: kiểm thử có hai lưu vực với hai mực đúng khác nhau xanh
- [ ] T071 [US7] [GĐ2+] [Vai E] [~3h] Đo độ lệch HAND của mô hình bề mặt so với bản đã gỡ nhà và cây (chỉ trong `eval/`, giấy phép phi thương mại không vào sản phẩm) ở các xóm đông nhà — eval/sandbox/compare_dem.py — DoD: bảng độ lệch theo ô ghi vào research.md, đề xuất có nên tăng sai số u ở vùng đông nhà

---

## Phase 10: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T072 [GĐ1] [Vai B] [~1h] Bảng `sandbox_watch` và chỉ mục duy nhất có điều kiện khi F27 bật Postgres — infra/db/schema.sql — DoD: kiểm thử của F40 xanh khi chạy với Postgres trên CI
- [ ] T073 [GĐ1] [Vai A] [~0.5h] Khai báo AI cho F40 và phụ thuộc mới (numpy khai báo trực tiếp, rasterio, whitebox, pillow) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F40 và bốn dòng phụ thuộc kèm giấy phép
- [ ] T074 [GĐ1] [Vai E] [~1h] Chạy quickstart ở chế độ ngoại tuyến từ máy sạch, ghi kết quả từng bước — specs/040-flood-sandbox-3d/quickstart.md — DoD: mọi bước có kết quả và mã commit
- [ ] T075 [GĐ1] [Vai D] [~1h] Màu mặt nước theo bốn lớp độ sâu và màu trạng thái hộ lấy từ token của F41; kiểm độ tương phản trên nền địa hình sáng và tối — web/src/components/sandbox/houses-layer.tsx — DoD: tỉ lệ tương phản của mỗi màu nhà trên nền địa hình ≥ 3:1 ghi trong quickstart.md

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F40 thuộc GĐ1 theo quyết định ở #2.

### GĐ1 (13/12 → 07/01)

Tuần 1 (13–19/12): giấy phép, dữ liệu, phép thử, script dựng. F40 bắt đầu được ngay; chỉ phần sổ hộ cần F38 có sổ (F38-T006).

- T001 · Vai A · ~1h · giấy phép, câu ghi nguồn, ngưỡng
- T002 · Vai E · ~2h · tải ô độ cao
- T003 · Vai D · ~3h · phép thử mặt nước
- T004 · Vai B · ~0.5h · phụ thuộc
- T005 · Vai E · ~1h · kiểm thử dựng (đỏ)
- T006 · Vai E · ~1h · kiểm thử tái lập (đỏ)
- T011 · Vai E · ~2h · kiểm giấy phép, manifest
- T012 · Vai E · ~4h · chuỗi dựng HAND
- T013 · Vai E · ~3h · ô và PMTiles
- T014 · Vai E · ~1.5h · biểu đồ theo ô

Tuần 2 (20–26/12): hợp đồng, bộ tính, API, màn sa bàn.

- T007 · Vai B · ~1h · kiểm thử hợp đồng (đỏ)
- T008 · Vai B · ~1h · kiểm thử gán HAND (đỏ)
- T009 · Vai B · ~1h · kiểm thử bộ tính (đỏ)
- T010 · Vai B · ~1h · kiểm thử mực nền (đỏ)
- T015 · Vai B · ~1.5h · hợp đồng
- T016 · Vai B · ~2h · nạp dữ liệu
- T017 · Vai B · ~3h · bộ tính
- T018 · Vai B · ~2h · mực nền
- T019 · Vai B · ~1h · kiểm thử API (đỏ)
- T022 · Vai B · ~2h · router
- T020 · Vai D · ~1.5h · kiểm thử thanh trượt (đỏ)
- T021 · Vai D · ~1h · kiểm thử thẻ nhà (đỏ)
- T023 · Vai D · ~3h · màn sa bàn
- T024 · Vai D · ~3h · thanh trượt và bảng số
- T025 · Vai D · ~2.5h · nhà nổi khối
- T026 · Vai D · ~1.5h · dòng mực nền
- T027 · Vai D · ~1h · lối vào từ bàn trực

Tuần 3 (27/12–02/01): trung thực, danh sách theo dõi, hạ cấp.

- T028 · Vai B · ~1h · kiểm thử khoảng sai số (đỏ)
- T029 · Vai B · ~0.5h · kiểm thử không sổ hộ (đỏ)
- T030 · Vai E · ~1h · hàng rào cô lập
- T031 · Vai D · ~1h · kiểm thử bảng số (đỏ)
- T032 · Vai B · ~1h · khoảng sai số
- T033 · Vai D · ~2.5h · bảng số
- T034 · Vai D · ~1h · phóng đại
- T035 · Vai E · ~1.5h · kiểm thử bản xem trước (đỏ)
- T036 · Vai E · ~0.5h · kiểm thử vai (đỏ)
- T037 · Vai E · ~1h · kiểm thử vòng đời (đỏ)
- T038 · Vai E · ~1h · kiểm thử hàng rà soát (đỏ)
- T039 · Vai D · ~1h · kiểm thử chốt danh sách (đỏ)
- T040 · Vai B · ~2.5h · dịch vụ danh sách theo dõi
- T041 · Vai B · ~1h · điểm API danh sách
- T042 · Vai B · ~2h · mở rộng hàng rà soát
- T043 · Vai D · ~2h · hộp chốt danh sách
- T044 · Vai D · ~1h · nhãn trong hàng rà soát
- T045 · Vai D · ~1h · kiểm thử ngoại tuyến (đỏ)
- T046 · Vai D · ~1.5h · kiểm thử hạ cấp (đỏ)
- T047 · Vai D · ~1h · kiểm thử bàn phím (đỏ)
- T048 · Vai D · ~1.5h · chọn chế độ
- T049 · Vai D · ~1.5h · bản 2D
- T050 · Vai D · ~1h · chế độ không bản đồ
- T051 · Vai D · ~1h · bàn phím
- T052 · Vai D · ~1h · giảm chuyển động
- T053 · Vai D · ~1h · màn hẹp
- T054 · Vai E · ~1.5h · dữ liệu trên máy, script tải

Tuần 4 (03–07/01): hiệu năng, giấy phép trên giao diện, hoàn thiện.

- T055 · Vai E · ~2h · kịch bản đo
- T056 · Vai D · ~0.5h · kiểm thử đề nghị 2D (đỏ)
- T057 · Vai D · ~1.5h · bộ đo khung hình
- T058 · Vai D · ~3h · tối ưu
- T059 · Vai E · ~1h · đo trên laptop demo
- T060 · Vai D · ~0.5h · kiểm thử ghi nguồn (đỏ)
- T061 · Vai E · ~0.5h · kiểm thử script tải (đỏ)
- T062 · Vai D · ~1h · ghi nguồn, phiên bản
- T063 · Vai E · ~1.5h · README, bản phát hành
- T072 · Vai B · ~1h · bảng Postgres
- T073 · Vai A · ~0.5h · khai báo AI
- T074 · Vai E · ~1h · quickstart ngoại tuyến
- T075 · Vai D · ~1h · màu, tương phản

### GĐ2+ (sau Chung kết)

Làm khi có nguồn độ cao chi tiết hơn hoặc quyền truy cập trạm đo (câu hỏi Q4); bản giả lập làm trước để luồng chạy đủ.

- T064 · Vai E · ~1h · kiểm thử nguồn thứ hai (đỏ)
- T065 · Vai B · ~1h · kiểm thử trạm đo mô phỏng (đỏ)
- T066 · Vai E · ~3h · bộ nối nguồn độ cao
- T067 · Vai B · ~2.5h · nguồn mực nền
- T068 · Vai E · ~1h · mực trạm đo mô phỏng S1
- T069 · Vai D · ~0.5h · nhãn trạm đo
- T070 · Vai B · ~3h · mực nền theo đoạn sông
- T071 · Vai E · ~3h · đo độ lệch mô hình bề mặt

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F40-01 | `web/e2e/sandbox.spec.ts` (ca "slider updates numbers and matches API") | T020, T022, T023, T024 |
| AC-F40-02 | `backend/tests/test_sandbox_engine.py::test_stage_monotone` | T009, T017 |
| AC-F40-03 | `web/e2e/sandbox-offline.spec.ts` | T045, T054 |
| AC-F40-04 | `web/e2e/sandbox-fallback.spec.ts` (ca giảm chuyển động) | T046, T048, T049 |
| AC-F40-05 | `backend/tests/test_sandbox_watch.py::test_watch_creates_no_incident_or_message` | T035, T040, T041, T042 |
| AC-F40-06 | `web/e2e/sandbox-perf.spec.ts` (ca "median fps at least 45") | T055, T058, T059 |
| AC-F40-07 | `backend/tests/test_sandbox_baseline.py::test_baseline_fit_known_stage` | T010, T018, T026 |
| AC-F40-08 | `web/e2e/sandbox.spec.ts` (ca "slider updates numbers and matches API") | T020, T024 |
| AC-F40-09 | `web/e2e/sandbox.spec.ts` (ca "house card shows depth class only") | T021, T025 |
| AC-F40-10 | `web/e2e/sandbox.spec.ts` (ca "house card shows depth class only") | T021, T017, T025 |
| AC-F40-11 | `backend/tests/test_sandbox_engine.py::test_band_uses_vertical_error` | T028, T032, T033 |
| AC-F40-12 | `web/e2e/sandbox.spec.ts` (ca "numbers panel is honest") | T031, T033 |
| AC-F40-13 | `web/e2e/sandbox.spec.ts` (ca "numbers panel is honest") | T031, T034 |
| AC-F40-14 | `backend/tests/test_sandbox_engine.py::test_no_registry_keeps_area_and_roofs` | T029, T032, T033 |
| AC-F40-15 | `backend/tests/test_sandbox_isolation.py::test_stage_change_keeps_triage` | T030 |
| AC-F40-16 | `backend/tests/test_sandbox_watch.py::test_duty_officer_cannot_watch` | T036, T041, T043 |
| AC-F40-17 | `backend/tests/test_sandbox_watch.py::test_preview_counts` | T035, T040, T043 |
| AC-F40-18 | `backend/tests/test_sandbox_review.py::test_simulated_rows_after_flood_rows` | T038, T042, T044 |
| AC-F40-19 | `backend/tests/test_sandbox_watch.py::test_single_active_watch` | T037, T040 |
| AC-F40-20 | `backend/tests/test_sandbox_review.py::test_household_in_both_sources_has_one_flood_row` | T038, T042 |
| AC-F40-21 | `web/e2e/sandbox-fallback.spec.ts` (ca WebGL tắt) | T046, T050 |
| AC-F40-22 | `web/e2e/sandbox-a11y.spec.ts` (ca bàn phím) | T047, T051 |
| AC-F40-23 | `web/e2e/sandbox-a11y.spec.ts` (ca giảm chuyển động) | T047, T052 |
| AC-F40-24 | `web/e2e/sandbox-fallback.spec.ts` (ca 390 px) | T046, T053 |
| AC-F40-25 | `web/e2e/sandbox-perf.spec.ts` (ca "opens within 3s") | T055, T058 |
| AC-F40-26 | `web/e2e/sandbox-perf.spec.ts` (ca kéo thanh) | T055, T058 |
| AC-F40-27 | `web/e2e/sandbox-fallback.spec.ts` (ca "slow machine gets 2D suggestion") | T056, T057 |
| AC-F40-28 | `backend/tests/test_sandbox_build.py::test_build_is_reproducible` | T006, T012, T013 |
| AC-F40-29 | `backend/tests/test_sandbox_build.py::test_build_refuses_unlisted_licence` | T005, T011 |
| AC-F40-30 | `web/e2e/sandbox.spec.ts` (ca "attribution and dataset version shown") | T060, T062 |
| AC-F40-31 | `backend/tests/test_sandbox_engine.py::test_household_hand_matches_grid` | T008, T016 |
| AC-F40-32 | `backend/tests/test_sandbox_watch.py::test_watch_keeps_dataset_version` | T037, T040, T060, T062 |
| AC-F40-33 | `backend/tests/test_sandbox_build.py::test_second_source_builds_without_code_change` | T064, T066 |
| AC-F40-34 | `backend/tests/test_sandbox_baseline.py::test_simulated_gauge_shifts_baseline_only` | T065, T067, T069 |
| AC-F40-35 | `backend/tests/test_sandbox_engine.py::test_stage_result_has_all_counts` | T009, T017, T033 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F40**: sổ hộ và trạng thái hộ của F38 (F38-T006, F38-T010); hàng rà soát của F38 (F38-T015) trước T042; lớp vùng ngập
  có phiên bản (đã có ở mã hiện tại, F22 giữ); phân quyền của F26 trước T022, T041 (trước đó dùng cách truyền tác nhân hiện có).
- **Phase 1–2**: T001 trước T013 (không đóng gói ô khi giấy phép chưa được xác nhận); T002 trước T012; T003 trước T023; T005,
  T006 trước T011–T013; T007 trước T015; T008, T009 trước T016, T017; T010 trước T018.
- **User Story 1**: cần T013 (ô), T016–T018; T024 cần T022 (đường cong, danh sách hộ).
- **User Story 2**: T030 viết ngay khi có T017; T033 cần T024.
- **User Story 3**: T042 phối hợp chủ F38; T043 cần T041; T044 cần thẻ "Rà soát hộ" mà F12 dựng trên điểm hàng rà soát của F38.
- **User Story 4**: T049, T052 cần T023; T054 cần T063 nếu dùng gói tải về thay vì tự dựng.
- **User Story 5**: T058, T059 cần mọi lớp của User Story 1–4.
- **User Story 6**: T062 cần T013 (câu ghi nguồn trong manifest).
- **User Story 7**: sau Chung kết; T067 trước T069; T070 cần T018.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Tuần 1: Vai E làm T002, T005, T006 rồi T011–T014; Vai D làm T003; Vai A làm T001; Vai B làm T004.
Tuần 2: Vai B làm T007–T010 rồi T015–T019, T022; Vai D làm T020, T021 rồi T023–T027 trên dữ liệu của T013.
Tuần 3: Vai E làm T030, T035–T038; Vai B làm T028, T029, T032, T040–T042; Vai D làm T031, T033, T034, T039, T043–T053.
Tuần 4: Vai E làm T055, T059, T061, T063, T074; Vai D làm T056–T058, T060, T062, T075; Vai B làm T072; Vai A làm T073.
```

## Chiến lược triển khai (Implementation Strategy)

1. Dữ liệu và bộ tính trước (Phase 1–2): không có dữ liệu sa bàn thì không có gì để vẽ.
2. User Story 1, 2: một sa bàn có số đúng và trung thực là đủ để demo tiêu chí 1, 2.
3. User Story 3, 4: biến sa bàn thành việc làm của xã và chạy được mọi máy.
4. User Story 5, 6: đo thật, ghi nguồn, phân phối dữ liệu cho cả đội.
5. User Story 7 sau Chung kết.
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/040-flood-sandbox-3d` trước khi mở pull request (cần bản bộ kiểm có nhãn
  `[GĐ2+]`, PR #29).
