---
description: "Danh sách việc (tasks) của F27 — Đóng gói, triển khai và CI"
---

# Tasks: F27 — Đóng gói, triển khai và CI

**Đầu vào (Input)**: `specs/027-deploy-ci/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

**Chủ spec**: xem metadata của spec.md. Vai ghi theo báo cáo mục 13; người cụ thể do
trưởng nhóm (Vai A) phân.

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- Mã việc tăng dần theo thứ tự trong tệp; không đánh lại số. Việc mới nối tiếp số lớn nhất (sau T071).
- `[USn]` chỉ ghi trong phase của User Story n. `[GĐ0]` là việc phải xong trước 16:00 ngày 11/12/2026.
- Mỗi việc ≤ 4h, một vai, có DoD kiểm được. Việc xong ghi ` — bằng chứng: …` và cập nhật mục Hiện trạng của spec.
- Việc của tính năng khác chỉ nhắc bằng lời (ví dụ "việc tải nền của F12"), không nhắc mã việc của tệp khác.

---

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: hạ tầng và CI đã có trước khi viết spec (đối chiếu ngày 10/12/2026). Không việc nào ở đây còn mở.

- [x] T001 [GĐ0] [Vai B] [~2h] Tệp khởi động dịch vụ có máy chủ, bàn trực (profile web), mô hình cục bộ (profile ollama), CSDL thí điểm (profile pilot); mọi cổng chỉ mở trên 127.0.0.1 — infra/docker-compose.yml — bằng chứng: infra/docker-compose.yml:9-72
- [x] T002 [GĐ0] [Vai B] [~1h] Ảnh máy chủ chạy bằng người dùng không phải root, có kiểm sức khỏe gọi /health — backend/Dockerfile — bằng chứng: backend/Dockerfile:22-31
- [x] T003 [GĐ0] [Vai D] [~1h] Ảnh bàn trực dạng standalone chạy bằng người dùng node, nền bản đồ để ngoài ảnh — web/Dockerfile — bằng chứng: web/Dockerfile:34-45
- [x] T004 [GĐ0] [Vai B] [~2h] CI gồm job backend (ruff, pyright, pytest, phát lại S1), licenses, web, secrets; không dùng bí mật — .github/workflows/ci.yml — bằng chứng: lượt CI 48367108507 của PR #5 qua 4/4 job (job specs ở .github/workflows/ci.yml:71-81 thuộc bộ kiểm spec, chỉ có ở nhánh docs/speckit-specs, chưa chạy trên CI)
- [x] T005 [GĐ0] [Vai B] [~1.5h] Bộ kiểm giấy phép theo ADR-0007, thoát mã 1 khi có gói cấm — tools/check_licenses.py — bằng chứng: backend/tests/test_check_licenses.py::test_classify
- [x] T006 [GĐ0] [Vai D] [~1h] Kiểm thử khói trình duyệt chặn và đếm mọi yêu cầu ra Internet, kiểm ba vùng và nhãn chế độ — web/e2e/smoke.spec.ts — bằng chứng: web/e2e/smoke.spec.ts:25-61 (commit f79e2cc)

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: Không có việc nền tảng mở; phần nền đã có ở Phase 1. Ba story GĐ0 dưới đây làm song song được theo vai.

---

## Phase 3: User Story 1 — Dựng bàn trực từ gói demo trên máy sạch, không cần Internet [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: một lệnh dựng bàn trực từ gói, không mạng, không bí mật; máy chủ trong ảnh nhận tin mới khi bật mô hình cục bộ;
nền bản đồ phục vụ từ gói.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_infra_config.py tests/test_llm_cache.py tests/test_deploy_smoke.py` (không cần
Docker); diễn tập máy sạch theo `quickstart.md` mục 4.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T010 [P] [US1] [GĐ0] [Vai B] [~1h] Viết kiểm thử cấu hình đóng gói đọc YAML và Dockerfile: tệp khởi động mặc định không có giá trị chứa ":?" và không có dịch vụ db; không ảnh nào thẻ latest hay thiếu thẻ; dịch vụ web gắn public/tiles và public/basemaps-assets chỉ đọc; ảnh api trỏ bộ đệm vào /state/cache và hạt vào /data/cache; mọi cổng bắt đầu bằng 127.0.0.1 — backend/tests/test_infra_config.py (mới) — DoD: test_default_start_needs_no_secret, test_images_pinned, test_web_serves_basemap_from_bundle, test_api_cache_in_writable_state đỏ trên mã hiện tại; test_ports_bound_to_loopback xanh ngay. Trước ngày 17/12 chưa đánh: kiểm thử vào cùng commit 1a6867a với mã nên chưa từng đỏ trước; như F18 T022 và quy ước ở #40 (F01 T007, F12 T012), Vai A quyết; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh ở 1914888: test_infra_config.py::test_default_start_needs_no_secret (:60), ::test_images_pinned (:181), ::test_web_serves_basemap_from_bundle (:203), ::test_api_cache_in_writable_state (:190), ::test_ports_bound_to_loopback (:79), gộp ở PR #61 f77f49d — bằng chứng: không đỏ trước; `test_ports_bound_to_loopback` là kiểm thử khóa hành vi theo DoD (xanh ngay); xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: tệp khởi động mặc định đòi một biến bằng `:?` (ở infra/docker-compose.yml) thì `tests/test_infra_config.py::test_default_start_needs_no_secret` đỏ; ảnh ollama dùng thẻ latest (ở infra/docker-compose.yml) thì `tests/test_infra_config.py::test_images_pinned` đỏ; thư mục nền bản đồ gắn vào dịch vụ web không còn chỉ đọc (ở infra/docker-compose.yml) thì `tests/test_infra_config.py::test_web_serves_basemap_from_bundle` đỏ; ảnh api ghi bộ đệm vào /data (ở backend/Dockerfile) thì `tests/test_infra_config.py::test_api_cache_in_writable_state` đỏ; cổng api mở trên mọi địa chỉ (ở infra/docker-compose.yml) thì `tests/test_infra_config.py::test_ports_bound_to_loopback` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T011 [P] [US1] [GĐ0] [Vai B] [~1h] Viết kiểm thử bộ đệm: nạp hạt từ bản chỉ đọc khi bộ đệm ghi được chưa có; ghi vào đường dẫn nằm dưới một tệp (mkdir ném OSError) không ném lỗi và kết quả vẫn dùng được từ bộ nhớ; gửi tin qua API với mô hình giả và bộ đệm không ghi được trả 201, nhãn live, lần sau nhãn cached — backend/tests/test_llm_cache.py (mới) — DoD: test_cache_seeds_from_readonly_copy, test_put_on_unwritable_path_keeps_result, test_post_message_survives_unwritable_cache đỏ (hiện trả 403). Trước ngày 17/12 chưa đánh: kiểm thử vào cùng commit 010830a với mã nên chưa từng đỏ trước; như F18 T022 và quy ước ở #40 (F01 T007, F12 T012), Vai A quyết; ngày 17/12 Vai A chọn đánh khi cố ý làm hỏng mã thì kiểm thử đỏ. Kiểm thử có và xanh ở 1914888: test_llm_cache.py::test_cache_seeds_from_readonly_copy (:217), ::test_put_on_unwritable_path_keeps_result (:264), ::test_post_message_survives_unwritable_cache (:296), gộp ở PR #61 f77f49d — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bộ đệm không nạp bản hạt chỉ đọc (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_cache_seeds_from_readonly_copy` đỏ; ghi bộ đệm chỉ bắt lỗi quyền, lỗi tạo thư mục ném ra ngoài (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_put_on_unwritable_path_keeps_result` đỏ; ghi bộ đệm chỉ bắt lỗi quyền, lỗi tạo thư mục ném ra ngoài (ở extraction/llm.py) thì `tests/test_llm_cache.py::test_post_message_survives_unwritable_cache` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)
- [x] T012 [P] [US1] [GĐ0] [Vai C] [~0.5h] Viết kiểm thử tin thực địa sau lượt phát: OFFLINE, bộ quy tắc, phát S1 rồi gửi qua API tin không dấu có tên huyện cũ "nuoc len toi mai roi, 3 nguoi ket tren noc nha o thon My Xuan xa Hoa Thinh huyen Tay Hoa"; sự vụ vào hàng đợi, vị trí thuộc Đắk Lắk, có nhãn nguồn; /health báo OFFLINE — backend/tests/test_deploy_smoke.py (mới) — DoD: test_field_message_after_replay_reaches_queue_offline chạy trong job backend; nếu đỏ vì bước vị trí hay trình phát thì ghi lý do và báo chủ F08 hoặc F04, không đánh dấu bỏ qua — Cập nhật 12/12 (Hiếu Nguyễn): test_field_message_after_replay_reaches_queue_offline ở PR #89 (45ada9a), xanh; vị trí tỉnh Đắk Lắk, độ phân giải thôn, nguồn rules. Đánh [x] khi #89 gộp. — bằng chứng: #89 đã gộp (45ada9a); `backend/tests/test_deploy_smoke.py::test_field_message_after_replay_reaches_queue_offline` xanh trên máy ngày 17/12 (không bỏ qua) và chạy trong bước `uv run pytest` của job backend, CI xanh ở 67355f0 (lượt 50021930540).

### Cài đặt

- [x] T013 [US1] [GĐ0] [Vai B] [~1h] Sửa tệp khởi động: chuyển db và vùng lưu pgdata sang tệp pilot riêng; ghim thẻ ảnh ollama đúng bản đã kéo; gắn nền và phông chỉ đọc vào web; tệp demo.env không bí mật (OFFLINE, nhà cung cấp, địa chỉ ollama trong vùng chứa, COMPOSE_PROFILES); cập nhật hướng dẫn hạ tầng, cấm down -v — infra/docker-compose.yml, infra/docker-compose.pilot.yml (mới), infra/offline/demo.env (mới), infra/README.md — DoD: T010 xanh; `docker compose -f infra/docker-compose.yml config` chạy được khi không có infra/.env — bằng chứng: năm kiểm thử của T010 xanh (backend/tests/test_infra_config.py:60, :79, :181, :190, :203 ở 1914888); infra/docker-compose.pilot.yml và infra/offline/demo.env (mới, commit 1a6867a); test_demo_env_starts_web_and_ollama_offline (:142) và test_pilot_db_needs_password_only_when_its_file_is_used (:127) chạy docker compose config với tệp env rỗng, không cần infra/.env (bỏ qua khi máy không có docker); infra/README.md:27 cấm down -v; gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888. T010 chờ Vai A vì kiểm thử vào cùng commit
- [x] T014 [US1] [GĐ0] [Vai B] [~1h] Bộ đệm có hạt chỉ đọc và ghi an toàn: thêm Settings.llm_cache_seed_path; JsonCache nạp hạt khi chưa có tệp ghi được; put() bắt OSError, ghi cảnh báo, giữ kết quả trong bộ nhớ; ảnh api đặt CUUNAN_LLM_CACHE_PATH=/state/cache/llm_cache.json và CUUNAN_LLM_CACHE_SEED_PATH=/data/cache/llm_cache.json — backend/src/cuunan/extraction/llm.py, backend/src/cuunan/config.py, backend/Dockerfile — DoD: T011 xanh; test_extraction_service.py vẫn xanh; ruff và pyright 0 lỗi — bằng chứng: ba kiểm thử của T011 xanh (backend/tests/test_llm_cache.py:217, :264, :296 ở 1914888); Settings.llm_cache_seed_path ở backend/src/cuunan/config.py:54; JsonCache nạp hạt (backend/src/cuunan/extraction/llm.py:373-374), bắt OSError và giữ kết quả trong bộ nhớ (:360-361, :390); backend/Dockerfile:32-33 đặt hai biến bộ đệm; commit 010830a, gộp ở PR #61 f77f49d; CI backend xanh ở f77f49d, c4fa129 và 1914888 (gồm ruff, pyright). T011 chờ Vai A vì kiểm thử vào cùng commit
- [x] T015 [US1] [GĐ0] [Vai E] [~2.5h] Viết lệnh dựng gói (dựng ảnh, kéo ảnh và mô hình ollama, làm nóng bộ đệm bằng chính ảnh api, docker save, xuất vùng lưu mô hình, chép nền và phông theo danh sách cho phép, BUNDLE.txt, SHA256SUMS) và lệnh khởi động (docker info, sha256sum -c, chỗ trống, cổng, docker load, nạp mô hình, up --no-build --pull never, chờ /health và /basemap-status, in thời gian) theo contracts/cli-offline-bundle.md — infra/offline/build-bundle.sh (mới), infra/offline/start.sh (mới), infra/offline/README.md (mới) — DoD: trên máy chuẩn bị tạo được thư mục gói; start.sh trên cùng máy khi tắt mạng in SẴN SÀNG; grep không thấy "down -v", "volume rm", "prune" trong hai tệp. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #89 (infra/offline/build-bundle.sh, start.sh, compose.offline.yml, README.md). Gói --rules-only 0,29 GB; gói kèm qwen3:1.7b 4,79 GB, 810 tệp, dựng khoảng 8 phút, qua sha256sum -c và check_offline_bundle.py. Chưa chạy làm nóng thật (bước 4), mới dùng --skip-warm với bộ đệm 77 mục sẵn có; đánh [x] khi #89 gộp — Cập nhật 23/12 (Claude, Minh chưa rà): #89 đã gộp ngày 16/12 (`81a2f76`); lượt chạy 11/12 trên máy ảo chặn mạng sẵn sàng sau 53 giây — bằng chứng: `infra/offline/build-bundle.sh`, `infra/offline/start.sh`, `infra/offline/README.md`
- [ ] T016 [US1] [GĐ0] [Vai E] [~1.5h] Dựng gói thật trên máy chuẩn bị (cần tệp nền từ việc tải nền của F12; bộ đệm từ làm nóng, nếu không kịp thì --rules-only), chép ra USB, ghi dung lượng và thẻ ảnh — infra/offline/README.md — DoD: sha256sum -c qua trên USB; BUNDLE.txt ghi mô hình, PROMPT_VERSION, thẻ ảnh; dung lượng ghi vào biên bản quickstart — Cập nhật 31/12: Hiếu xác nhận đã làm, chưa kèm biên bản mà DoD đòi, nên để mở chờ bổ sung vào mục 7 của quickstart.md
- [ ] T017 [US1] [GĐ0] [Vai E] [~1h] Diễn tập máy sạch: máy thứ hai có Docker Desktop, tắt mạng, chạy start.sh, bấm giờ tới khi bàn trực có hàng đợi, OFFLINE và nền; kiểm /basemap-status và Range 206; phát S1 rồi gửi tin thực địa; ghi biên bản — specs/027-deploy-ci/quickstart.md — DoD: biên bản mục 7 có thời gian (≤ 10 phút [Mục tiêu]) hoặc lý do không đạt; 0 yêu cầu ra ngoài theo kiểm thử khói; nếu nền không phục vụ được thì áp phương án dự phòng ở research.md R5. Cập nhật 11/12 (Hiếu Nguyễn): chạy một phần ngày 11/12 trên VM Ubuntu sạch (Docker 29.10), không phải máy thứ hai có Docker Desktop: chặn mạng ra bằng iptables, start.sh nạp ba ảnh và vùng lưu mô hình, SẴN SÀNG sau 00:53, /basemap-status tiles và labels true, Range 206. Chưa bấm giờ tới khi bàn trực có hàng đợi, chưa phát S1, chưa ghi biên bản quickstart mục 7 — Cập nhật 31/12: Hiếu xác nhận đã làm, chưa kèm biên bản mà DoD đòi, nên để mở chờ bổ sung vào mục 7 của quickstart.md

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — CI chặn mã hỏng, giấy phép bị cấm và bí mật trước khi gộp mã [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: bước kiểm giấy phép có kiểm thử mã thoát; các job CI là bước bắt buộc của nhánh chính; quét bí mật dùng cấu hình
của kho sau khi nhánh tích hợp bản đồ được gộp.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_check_licenses.py tests/test_infra_config.py::test_required_checks_match_ci_jobs`;
`gh api …/branches/feat%2Fkhung-du-an/protection` theo `quickstart.md` mục 6.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T020 [P] [US2] [GĐ0] [Vai C] [~1h] Viết kiểm thử mã thoát của bộ kiểm giấy phép (thay python_rows bằng danh sách giả, đưa JSON giả vào stdin cho node): GPL-3.0-only thoát 1 và in CẤM kèm tên gói; CC-BY-NC-4.0 ở node thoát 1; chỉ MIT, Apache-2.0, BSD-3-Clause thoát 0; MPL-2.0 thoát 0 và in CẦN XEM; thêm kiểm thử danh sách bước bắt buộc khớp tên job của ci.yml và kiểm thử mọi bước CI có đường ống lấy mã thoát lỗi của mọi lệnh — backend/tests/test_check_licenses.py, backend/tests/test_infra_config.py — DoD: test_main_exit_code_python_forbidden, test_main_exit_code_node_forbidden, test_main_ok_and_review xanh ngay (khóa hành vi đang có); test_required_checks_match_ci_jobs đỏ vì chưa có .github/required-checks.txt; test_ci_pipelines_fail_on_first_error (mọi bước run có dấu "|" phải đặt shell: bash hoặc set -o pipefail) đỏ ở bước phát lại S1 — Cập nhật 12/12 (Hiếu Nguyễn): ba kiểm thử mã thoát ở PR #89 (11bc052), xanh; test_required_checks_match_ci_jobs ở #89, test_ci_pipelines_fail_on_first_error ở #68. Đánh [x] khi gộp. — bằng chứng: không đỏ trước; xanh trên nhánh chung (67355f0); thử làm hỏng ngày 17/12, không commit: bộ kiểm giấy phép luôn thoát 0 (ở tools/check_licenses.py) thì `tests/test_check_licenses.py::test_main_exit_code_python_forbidden`, `tests/test_check_licenses.py::test_main_exit_code_node_forbidden` đỏ; bộ kiểm giấy phép không in gói cần xem (ở tools/check_licenses.py) thì `tests/test_check_licenses.py::test_main_ok_and_review` đỏ; tên job web trong danh sách bước bắt buộc lệch với ci.yml (ở .github/required-checks.txt) thì `tests/test_infra_config.py::test_required_checks_match_ci_jobs` đỏ; bước phát lại S1 có đường ống mà bỏ `shell: bash` (ở .github/workflows/ci.yml) thì `tests/test_infra_config.py::test_ci_pipelines_fail_on_first_error` đỏ (quy tắc đánh dấu của Vai A ngày 17/12)

### Cài đặt

- [x] T021 [US2] [GĐ0] [Vai B] [~0.5h] Sửa bước phát lại S1 trong CI để lệnh phát lại thoát 1 thì bước đỏ (đặt shell: bash cho job backend hoặc set -o pipefail trong bước), rồi đẩy một nhánh nháp làm lệnh phát lại lỗi để thấy bước đỏ, xóa nhánh — .github/workflows/ci.yml — DoD: test_ci_pipelines_fail_on_first_error xanh; lượt CI trên nhánh nháp đỏ ở bước "Chỉ số phát lại S1"; lượt CI thường vẫn xanh. Cập nhật 11/12 ở 1914888: PR #54 (9d17e6f) đặt shell: bash cho bước phát lại (.github/workflows/ci.yml:42), nhưng chưa có test_ci_pipelines_fail_on_first_error và chưa có ghi chép lượt CI đỏ trên nhánh nháp, nên chưa đạt DoD. Cập nhật 11/12 (Hiếu Nguyễn): PR #68 thêm test_ci_pipelines_fail_on_first_error (và shell: bash cho hai bước có đường ống còn thiếu: Node giấy phép, tải gitleaks); lượt CI nhánh nháp đỏ đúng ở bước "Chỉ số phát lại S1" (run 48721188658, exit code 2, PR #69 đã đóng, nhánh đã xóa); lượt CI thường của #68 xanh 4/4. Đánh [x] khi #68 gộp — Cập nhật 19/12 (Claude, Minh chưa rà): đối chiếu ngày 19/12: kiểm thử có trên khung và xanh; lượt CI 48721188658 trên nhánh nháp `test/hieu-nguyen-ci-do-thu` kết thúc failure đúng ở bước "Chỉ số phát lại S1 (chỉ quy tắc, không LLM)" (xem bằng `gh run view`); CI thường vẫn xanh, ví dụ cả 9 kiểm tra của PR #187 — bằng chứng: backend/tests/test_infra_config.py::test_ci_pipelines_fail_on_first_error; .github/workflows/ci.yml
- [ ] T022 [US2] [GĐ0] [Vai A] [~0.5h] Tạo .github/required-checks.txt với tên bốn job đã chạy trên CI (backend, licenses, web, secrets); bật bảo vệ nhánh hoặc ruleset cho feat/khung-du-an (nhánh mọi PR của lát cắt GĐ0 nhắm tới): bắt buộc bốn job, một người duyệt khác tác giả, cấm đẩy thẳng, quản trị kho chỉ vượt khi khẩn cấp và ghi lý do trong PR; main chỉ bật bước bắt buộc sau khi PR #5 đã gộp vào du-an/mo-ta-va-harness (main chưa có ci.yml); ghi lệnh kiểm vào quickstart — .github/required-checks.txt (mới), specs/027-deploy-ci/quickstart.md — DoD: test_required_checks_match_ci_jobs xanh; `gh api repos/bminhnemhoi/HUIT-SSIIIC-2027/branches/feat%2Fkhung-du-an/protection` liệt kê đủ bốn bước; một PR thử vào feat/khung-du-an có bước đỏ hiện không gộp được. Cập nhật 11/12: .github/required-checks.txt và test_required_checks_match_ci_jobs (test_infra_config.py:216) đã gộp ở PR #61 (aaff544), nhưng gh api .../branches/feat%2Fkhung-du-an/protection vẫn trả "Branch not protected", nên chưa đạt DoD — Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): đã soạn .github/ruleset-bao-ve-nhanh.json, có kiểm thử; tài khoản quyền ghi không bật được. Chờ Vai A nhập theo quickstart mục 6 rồi thử một PR có bước đỏ
- [x] T023 [US2] [GĐ1] [Vai B] [~0.5h] Sau khi nhánh feat/goong-geo được gộp: viết kiểm thử khẳng định .gitleaks.toml có useDefault và luật khóa Goong, job secrets chạy ở gốc kho không ghi đè cấu hình; thử một nhánh nháp có khóa dạng thật trong backend/env.example làm CI đỏ rồi xóa nhánh — backend/tests/test_infra_config.py, .github/workflows/ci.yml — DoD: test_secret_scan_uses_repo_config xanh; lượt CI đỏ có mã luật goong-api-key-env; thêm --config .gitleaks.toml vào lệnh nếu nhật ký job cho thấy không nạp. Lý do GĐ1: phụ thuộc thời điểm gộp nhánh tích hợp bản đồ, phần đó chỉ chạy ONLINE và tắt trong demo 12/12 — Cập nhật 24/12 (Claude, Minh chưa rà): đã có test_secret_scan_uses_repo_config và ca chạy đúng gitleaks 8.30.1 trên một kho tạm có khóa giả trong backend/env.example (thoát 1, mã luật goong-api-key-env); còn lượt CI đỏ trên nhánh nháp, cần người đẩy nhánh đó — bằng chứng: backend/tests/test_infra_config.py — Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): lượt CI trên nhánh nháp có khóa giả đỏ đúng luật goong-api-key-env, một phát hiện; nhánh đã xóa — bằng chứng: https://github.com/bminhnemhoi/HUIT-SSIIIC-2027/actions/runs/52895161961

**Điểm dừng**: User Story 2 chạy và kiểm thử được độc lập.

---

## Phase 5: User Story 3 — Lát cắt GĐ0 chạy đầu–cuối ba lần liên tiếp, lặp lại được [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: kiểm thử lát cắt ba lượt trong mỗi lượt CI; lệnh đặt lại lưu trữ phiên mà giữ mô hình; diễn tập ba lượt có biên bản.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_e2e_slice.py tests/test_reset_state.py`; diễn tập theo `quickstart.md` mục 5.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T030 [P] [US3] [GĐ0] [Vai E] [~1.5h] Viết kiểm thử lát cắt ba lượt bằng bộ quy tắc: mỗi lượt CommandCenter mới (persist_ledger tắt), phát hết S1, propose_dispatch, decide_plan bởi chỉ huy duyệt mọi dòng, team_update nhận rồi đã an toàn cho một sự vụ, sitrep và CAP trạng thái Exercise, ledger.verify(); so số tin, sự vụ, P1 giữa ba lượt; tách kiểm "không P1 kẹt" thành kiểm thử riêng đánh dấu xfail strict trỏ lỗi P1 kẹt sau ESCALATED của F01 và F13 và lỗi hai P2 chiếm chỗ một P1 của F14 — backend/tests/test_e2e_slice.py (mới) — DoD: test_gd0_slice_three_consecutive_runs xanh trong job backend (≤ 60 giây [Mục tiêu]); test_gd0_slice_no_p1_stuck báo xfail cho tới khi F01, F13 sửa, rồi XPASS buộc gỡ đánh dấu; nếu lượt đầu đỏ vì lỗi khác thì báo chủ tính năng, không bỏ qua — bằng chứng: backend/tests/test_e2e_slice.py (Luân, PR #31) trên feat/khung-du-an 1914888: test_gd0_slice_three_consecutive_runs xanh trong job backend, test_gd0_slice_no_p1_stuck báo xfail; toàn bộ uv run pytest trên laptop demo 1126 passed, 3 xfailed (11/12)
- [x] T031 [P] [US3] [GĐ0] [Vai B] [~0.5h] Viết kiểm thử lệnh đặt lại: không --yes thì thoát 2 và không đổi gì; có --yes thì chuyển mọi tệp phiên vào archive/<thời điểm>/ kèm SHA256SUMS và LUU-TRU.txt (số bản ghi, kết quả kiểm chuỗi, cả trường hợp chuỗi đứt); giữ cache/; CommandCenter mới trên state_dir đó có nhật ký rỗng hợp lệ và phát S1 được — backend/tests/test_reset_state.py (mới) — DoD: test_reset_requires_confirmation, test_reset_archives_session_and_keeps_cache, test_reset_records_broken_chain, test_replay_after_reset_starts_clean đỏ (chưa có mô-đun). Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #79 (test_reset_state.py, commit đỏ 2ee0d85 trước mô-đun; thêm 3 ca); đánh [x] khi #79 gộp — bằng chứng: `backend/tests/test_reset_state.py`, commit đỏ 2ee0d85 trước mô-đun, có trên feat/khung-du-an; PR #79 đã gộp ngày 16/12; xanh trên CI của PR #152 (a24aca6)

### Cài đặt

- [x] T032 [US3] [GĐ0] [Vai B] [~1h] Mô-đun đặt lại (archive_session, main với --state-dir và --yes) và lệnh bọc dừng api, chạy mô-đun trong vùng chứa api bằng docker compose run --rm --no-deps, khởi động lại api, chờ /health — backend/src/cuunan/ops/__init__.py (mới), backend/src/cuunan/ops/reset.py (mới), infra/offline/reset.sh (mới) — DoD: T031 xanh; reset.sh không chứa "down -v", "volume rm", "prune"; ruff và pyright 0 lỗi. Cập nhật 11/12 (Hiếu Nguyễn): làm ở PR #79 (cuunan/ops/reset.py, infra/offline/reset.sh; 7 kiểm thử xanh, bash -n đạt). Nhánh docker compose chưa chạy được vì laptop demo không bật Docker; cần một lượt trên máy có Docker trước khi đánh [x] — bằng chứng: backend/tests/test_reset_state.py::test_replay_after_reset_starts_clean, backend/tests/test_reset_state.py::test_reset_archives_session_and_keeps_cache, backend/tests/test_reset_state.py::test_reset_records_broken_chain, backend/tests/test_reset_state.py::test_reset_requires_confirmation; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [ ] T033 [US3] [GĐ0] [Vai E] [~1h] Diễn tập ba lượt liên tiếp trên laptop demo theo đường demo đã chốt (gói hoặc chạy trực tiếp), rút mạng: đặt lại, phát S1 600x, đề xuất và duyệt điều động, đội nhận và an toàn, báo cáo nhanh và CAP, kiểm nhật ký, kiểm thử khói trình duyệt; ghi biên bản — specs/027-deploy-ci/quickstart.md — DoD: biên bản mục 7 có 3/3 lượt không lỗi theo định nghĩa ở spec; lượt lỗi thì ghi lỗi, báo chủ tính năng và chạy lại sau khi sửa — Cập nhật 31/12: Hiếu xác nhận đã làm, chưa kèm biên bản mà DoD đòi, nên để mở chờ bổ sung vào mục 7 của quickstart.md

**Điểm dừng**: User Story 3 chạy và kiểm thử được độc lập.

---

## Phase 6: User Story 4 — Gói demo kiểm được và an toàn khi mang đi [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bảng kê đầy đủ và lệnh kiểm gói chặn mục thiếu, lệch, ảnh chưa ghim, tệp nhạy cảm, bộ đệm sai mô hình; ảnh ghim theo digest.

**Kiểm thử độc lập**: `uv run pytest -q tests/test_offline_bundle.py` trên các thư mục gói giả, không cần Docker.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T040 [P] [US4] [GĐ1] [Vai E] [~1.5h] Viết kiểm thử lệnh kiểm gói trên thư mục giả: gói đủ thì qua; thiếu mục nêu đúng tên; lệch mã băm nêu đường dẫn; ảnh thẻ latest bị chặn; .env, *.key, ledger.jsonl, thư mục state bị chặn; số điện thoại ngoài dải 0900000xxx bị chặn; bộ đệm có model khác llm.model bị chặn; gói rules_only thiếu mô hình vẫn qua — backend/tests/test_offline_bundle.py (mới) — DoD: test_complete_bundle_passes, test_missing_item_is_named, test_hash_mismatch_is_named, test_latest_tag_rejected, test_secret_and_state_files_rejected, test_real_looking_phone_rejected, test_cache_model_mismatch_rejected, test_rules_only_bundle_passes đỏ (chưa có công cụ) — bằng chứng: bộ kiểm thử gói giả trong test_offline_bundle.py đạt; test_image_tag_without_digest_rejected thay tên kiểm thử latest và kiểm cả thẻ phiên bản thiếu digest. PR #89, đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T041 [P] [US4] [GĐ1] [Vai B] [~1h] Viết kiểm thử ghim ảnh theo digest và bảng giấy phép ảnh: mọi image và FROM trong tệp khởi động, backend/Dockerfile, web/Dockerfile, infra/db/Dockerfile có @sha256; bảng giấy phép hạ tầng có dòng cho từng ảnh — backend/tests/test_infra_config.py — DoD: test_images_pinned_by_digest, test_image_license_table_complete đỏ — bằng chứng: đã làm ở PR #89 của Hiếu (test_images_pinned_by_digest, test_image_license_table_complete). | Cập nhật 11/12 (Hiếu Nguyễn): test_images_pinned_by_digest và test_image_license_table_complete đạt. PR #89. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T042 [US4] [GĐ1] [Vai E] [~2h] Lệnh kiểm gói bằng thư viện chuẩn theo data-model.md mục 2 và lệnh dựng gói ghi manifest.json theo contracts/bundle-manifest.schema.json — tools/check_offline_bundle.py (mới), infra/offline/build-bundle.sh — DoD: T040 xanh; thông điệp tiếng Việt có dấu — bằng chứng: tools/check_offline_bundle.py đọc và kiểm manifest; build-bundle.sh ghi manifest.json và tự kiểm gói vừa dựng (gói 808 mục qua). PR #89, đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T043 [US4] [GĐ1] [Vai E] [~0.5h] Lệnh khởi động gọi lệnh kiểm gói trước khi nạp (dùng sha256sum khi máy không có Python) — infra/offline/start.sh — DoD: sửa một byte trong images/cuunan-web.tar thì start.sh dừng và nêu đúng tệp — Cập nhật 11/12 (Hiếu Nguyễn): chờ infra/offline/start.sh của T015; lệnh kiểm gói đã sẵn để tích hợp tại PR #89, chưa gộp. — Cập nhật 24/12 (Claude, Minh chưa rà): đổi một byte trong images/cuunan-web.tar thì start.sh dừng, nêu đúng tệp, chưa nạp và chưa bật gì, cả khi có Python lẫn khi chỉ có sha256sum; sửa thêm lỗi trên Windows khiến gói tốt bị báo sai mã ghim — bằng chứng: backend/tests/test_offline_start.py
- [x] T044 [US4] [GĐ1] [Vai B] [~2h] Ghim mọi ảnh nền và ảnh dịch vụ theo digest; sinh bảng giấy phép ảnh nền và dịch vụ hạ tầng — infra/docker-compose.yml, backend/Dockerfile, web/Dockerfile, infra/db/Dockerfile, infra/README.md — DoD: T041 xanh; dựng lại gói hai lần cho cùng digest ảnh nền Cập nhật 16/12 (Minh): đã làm ở PR #89 của Hiếu (68586e2; digest khớp registry ngày 16/12); chờ gộp, Vai B không làm trùng. | Cập nhật 11/12 (Hiếu Nguyễn): đã ghim ảnh theo digest, có bảng giấy phép và ca kiểm ảnh/mô hình trong manifest; chưa dựng lại gói hai lượt. PR #89, chưa gộp — bằng chứng: backend/tests/test_infra_config.py::test_image_license_table_complete, backend/tests/test_infra_config.py::test_images_pinned_by_digest; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T045 [US4] [GĐ1] [Vai A] [~0.5h] Duyệt bảng giấy phép ảnh và dịch vụ (PostGIS GPL chạy như dịch vụ tách rời, Ollama MIT, thành phần của hồ sơ quan sát) — infra/README.md — DoD: bảng ghi người duyệt (vai) và ngày; không thành phần nhóm cấm nhúng vào mã sản phẩm — Cập nhật 31/12 (Hiếu Nguyễn): đã soạn bảng duyệt và ba điều cần quyết ở infra/README.md; mọi ô duyệt còn ghi Chờ Vai A — bằng chứng: `infra/README.md`, bảng duyệt 13 dòng và ba quyết định (Vai A, 02/01/2027)

---

## Phase 7: User Story 5 — CI đầy đủ cho Chung kết [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: bước đánh giá khi đổi lời nhắc; kiểm thử trình duyệt là bước bắt buộc; bộ phân loại giấy phép bớt chặn nhầm và bỏ lọt.

**Kiểm thử độc lập**: PR thử đổi PROMPT_VERSION làm job đánh giá chạy; PR chỉ sửa tài liệu báo bỏ qua mà job vẫn xanh.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T050 [P] [US5] [GĐ1] [Vai B] [~0.5h] Viết kiểm thử phân loại: "BSL-1.0" là ok; chuỗi giấy phép tự do không mã SPDX (ví dụ dòng đầu "Copyright (c) 2020 Tác giả tổng hợp") là review; "MIT AND GPL-2.0" là forbidden; trường License nhiều dòng chỉ có văn bản tự do là review — backend/tests/test_check_licenses.py — DoD: test_classify_boost_and_free_text đỏ ở hai ca đầu, ca AND xanh ngay — bằng chứng: test_classify_boost_and_free_text và kiểm thử metadata nhiều dòng đạt. PR #89, đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T051 [US5] [GĐ1] [Vai C] [~1h] Cấu hình đánh giá cho CI chỉ giữ nhà cung cấp bộ quy tắc, cùng bộ ca và bộ chấm của F24; chạy tay thấy mã thoát khác 0 khi sửa sai kỳ vọng một ca P1 — eval/promptfooconfig.ci.yaml (mới) — DoD: lệnh promptfoo với cấu hình này thoát 0 trên bộ ca hiện tại và khác 0 khi ca 02 bị sửa sai — bằng chứng: 71/71 ca quy tắc đạt; ca 02 với kỳ vọng sửa trên bản tạm thoát 100 và báo đúng một thất bại. PR #89, đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T052 [US5] [GĐ1] [Vai B] [~1h] Sửa bộ phân loại: bỏ BSL-1 khỏi mẫu cấm (giữ BUSL, Business Source); dòng License tự do không có mã SPDX trả về để xếp review — tools/check_licenses.py — DoD: T050 xanh; job licenses vẫn 0 bị cấm — bằng chứng: một lỗi khác của bộ phân loại ("GPLv2 or later" bị tách thành hai lựa chọn nên lọt) sửa ở PR #120; sau sửa unidecode (GPL-2.0-or-later, do vietnamadminunits kéo theo) bị chặn; đã loại khỏi phụ thuộc cài đặt ở PR #137. | Cập nhật 11/12 (Hiếu Nguyễn): bộ phân loại đạt kiểm thử, quét 64 phụ thuộc Python sản phẩm không có gói bị cấm. PR #89. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T053 [US5] [GĐ1] [Vai B] [~1.5h] Job eval luôn chạy, tự bỏ bước nặng khi PR không đổi backend/src/cuunan/extraction hay eval (git diff với nhánh đích), đính kèm kết quả; không dùng lọc paths ở mức workflow — .github/workflows/ci.yml — DoD: PR thử đổi PROMPT_VERSION chạy promptfoo; PR chỉ sửa tài liệu in "bỏ qua" và job xanh; actionlint 0 lỗi — bằng chứng: job eval đã chạy trên #89; kiểm cục bộ nhánh chỉ đổi README bỏ qua, đổi trích xuất chạy; actionlint sạch. PR #89, đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [ ] T054 [US5] [GĐ1] [Vai A] [~0.5h] Thêm job eval, job kiểm thử trình duyệt (do F12 thêm vào CI) và job specs (khi đã có trên nhánh được bảo vệ và lệnh kiểm spec toàn kho thoát 0) vào danh sách và cài đặt bước bắt buộc cho feat/khung-du-an và main — .github/required-checks.txt, specs/027-deploy-ci/quickstart.md — DoD: test_required_checks_match_ci_jobs xanh; gh api liệt kê bảy bước trên cả hai nhánh; job kiểm thử trình duyệt đỏ khi mọi ca bị bỏ qua — Cập nhật 31/12 (Hiếu Nguyễn, Minh chưa rà): danh sách có đủ bảy bước, kiểm thử xanh. Chờ Vai A bật ruleset cho hai nhánh; PR #276 cần job gộp giữ tên bước e2e trước đó (quickstart mục 6)

---

## Phase 8: User Story 6 — Dịch vụ GĐ1 trong gói: truy vết cục bộ và CSDL thí điểm [GĐ1] (Ưu tiên story: Thấp)

**Mục tiêu**: hồ sơ quan sát chạy cục bộ, giấy phép hợp lệ; lược đồ CSDL thí điểm chạy thật trong CI.

**Kiểm thử độc lập**: kiểm thử cấu hình hồ sơ quan sát; kiểm thử lược đồ tự bỏ qua khi không có CSDL, chạy trong job pilot-db.

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [x] T060 [P] [US6] [GĐ1] [Vai B] [~1h] Viết kiểm thử cấu hình hồ sơ quan sát: mọi dịch vụ chỉ mở cổng 127.0.0.1, ảnh ghim, có dòng giấy phép trong bảng hạ tầng, không ảnh nào thuộc danh sách không dùng của ADR-0007 (MinIO, Redis 8) — backend/tests/test_infra_config.py — DoD: test_observability_profile_local_and_licensed đỏ (chưa có tệp) — bằng chứng: đã làm ở PR #89 của Hiếu (test_observability_profile_local_and_licensed). | Cập nhật 11/12 (Hiếu Nguyễn): test_observability_profile_local_and_licensed đạt. PR #89. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).
- [x] T061 [P] [US6] [GĐ1] [Vai B] [~1h] Viết kiểm thử lược đồ trên CSDL thật qua psql khi có CUUNAN_TEST_DB_URL: nạp schema.sql không lỗi; UPDATE, DELETE, TRUNCATE trên audit_log bị từ chối; chuyển sự vụ sang ASSIGNED khi chưa có phân công duyệt bị trigger chặn — backend/tests/test_schema_sql.py — DoD: test_schema_applies_on_real_db, test_audit_log_rejects_update_on_real_db, test_assignment_requires_approval_on_real_db bỏ qua cục bộ, đỏ hoặc xanh trong job pilot-db — bằng chứng: đã làm ở PR #89 của Hiếu (backend/tests/test_f27_pilot_db.py, ba kiểm thử) | Cập nhật 11/12 (Hiếu Nguyễn): đặt các ca psql vào backend/tests/test_f27_pilot_db.py; mặc định bỏ qua nếu thiếu CUUNAN_TEST_DB_URL. PR #89. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

### Cài đặt

- [x] T062 [US6] [GĐ1] [Vai B] [~3h] Thêm hồ sơ quan sát theo lựa chọn của F25, thay kho đối tượng AGPL và Redis 8 bằng thành phần giấy phép dễ dãi; tra tài liệu hiện hành trước khi viết — infra/docker-compose.observability.yml (mới) — DoD: T060 xanh; tắt hồ sơ thì bàn trực chạy như GĐ0 Cập nhật 16/12 (Minh): đã làm ở PR #89 của Hiếu (infra/docker-compose.observability.yml); chờ gộp, Vai B không làm trùng. | Cập nhật 11/12 (Hiếu Nguyễn): hồ sơ Langfuse, Valkey và SeaweedFS đã qua docker compose config -q; còn thử nhận vết OTLP trên máy có Docker. PR #89, chưa gộp.. Cập nhật 11/12 (Hiếu Nguyễn): đã thử nhận vết OTLP trên máy Docker (VirtualBox, 2 vCPU, 3,8 GiB RAM) ngày 11/12: 20 tin, 20 vết, 100 span, 0 rơi. Sửa SeaweedFS không tạo được ổ khi đĩa trống dưới khoảng 210 GB (ổ 256 MB, tối đa 40 ổ), thêm biến CUUNAN_OBS_INIT_* tạo sẵn khóa. RAM hồ sơ khoảng 1,9 GiB khi không chạy mô hình — bằng chứng: backend/tests/test_infra_config.py::test_observability_profile_local_and_licensed; xanh trên CI của feat/khung-du-an ở 9a32c5b
- [x] T063 [US6] [GĐ1] [Vai B] [~2h] Job pilot-db dựng PostGIS tạm có pgvector, mật khẩu sinh ngẫu nhiên trong job, chạy kiểm thử lược đồ — .github/workflows/ci.yml — DoD: T061 chạy (không bỏ qua) và xanh trong CI; actionlint 0 lỗi — bằng chứng: job pilot-db đã có trong CI từ F02 T044 (dựng infra/db, mật khẩu ngẫu nhiên); PR #89 thêm kiểm thử lược đồ | Cập nhật 11/12 (Hiếu Nguyễn): job pilot-db dùng ảnh thí điểm, CSDL tạm và mật khẩu sinh lúc chạy; actionlint sạch. PR #89. Đã gộp vào feat/khung-du-an ở PR #137 (đối chiếu 17/12/2026).

---

## Phase 9: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [x] T070 [GĐ0] [Vai A] [~0.5h] Khai báo AI cho bản nháp spec F27 và mã GĐ0 có AI hỗ trợ (kiểm thử cấu hình, bộ đệm, đặt lại, lệnh gói); ghi thẻ ghim ảnh ollama vào bảng phụ thuộc hạ tầng — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho specs/027-deploy-ci và các tệp mới của T010–T032 — Cập nhật 24/12 (Claude, Minh chưa rà): dòng F27 ở mục 2.1 nêu từng tệp mới của T010–T032, ảnh ollama ghim ở mục 4; công cụ AI của PR #79, #89 còn chờ tác giả điền — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md
- [x] T071 [GĐ1] [Vai A] [~0.5h] Khai báo AI và phụ thuộc cho phần GĐ1 (lệnh kiểm gói, hồ sơ quan sát, job eval, job pilot-db) — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho từng tệp mới GĐ1 và giấy phép từng thành phần hồ sơ quan sát — Cập nhật 24/12 (Claude, Minh chưa rà): dòng F27 ở mục 2.1 nêu tệp mới GĐ1, mục 4 có Langfuse và bốn dịch vụ đi kèm với phiên bản, giấy phép; công cụ AI của PR #89 còn chờ tác giả điền — bằng chứng: docs/KHAI-BAO-SU-DUNG-AI.md

---

## Lịch theo mốc

<!-- Mỗi việc CÒN MỞ phải có mặt đúng khối của giai đoạn nó. Dạng: "- T012 · Vai C · ~2h · <tóm tắt>". -->

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Thứ tự theo rủi ro cho buổi demo. Tổng ~16h: Vai E ~7.5h, Vai B ~6h, Vai C ~1.5h, Vai A ~1h. Đường cắt: nếu 10:00 ngày
11/12 chưa xong T015, chuyển T015, T016, T017 sang GĐ1 (đổi nhãn), AC-F27-01 giữ "Chưa", đường demo là chạy trực tiếp trên
laptop chính với bản sao kho và video dự phòng trên USB (báo cáo mục 10.1). Nếu đường demo đã chốt là chạy trực tiếp và thiếu
giờ, T013, T014, T031, T032 được chuyển GĐ1 kế tiếp. Không cắt T030, T033, T020, T021, T022.

- T010 · Vai B · ~1h · kiểm thử cấu hình đóng gói (đỏ)
- T013 · Vai B · ~1h · tách CSDL thí điểm, ghim ollama, gắn nền, demo.env
- T011 · Vai B · ~1h · kiểm thử bộ đệm và tin 201 (đỏ)
- T014 · Vai B · ~1h · bộ đệm có hạt, ghi an toàn, đường dẫn trong ảnh
- T030 · Vai E · ~1.5h · kiểm thử lát cắt ba lượt, xfail strict cho P1 kẹt
- T031 · Vai B · ~0.5h · kiểm thử lệnh đặt lại (đỏ)
- T032 · Vai B · ~1h · mô-đun đặt lại và reset.sh
- T020 · Vai C · ~1h · kiểm thử mã thoát giấy phép và danh sách bước bắt buộc
- T021 · Vai B · ~0.5h · bước phát lại S1 trong CI đỏ khi lệnh phát lại lỗi (pipefail)
- T022 · Vai A · ~0.5h · bảo vệ nhánh feat/khung-du-an (bốn bước bắt buộc)
- T012 · Vai C · ~0.5h · kiểm thử tin thực địa sau lượt phát
- T015 · Vai E · ~2.5h · build-bundle.sh và start.sh
- T016 · Vai E · ~1.5h · dựng gói thật, chép USB (tối 10/12, cần Internet và tệp nền của F12)
- T017 · Vai E · ~1h · diễn tập máy sạch, bấm giờ
- T033 · Vai E · ~1h · diễn tập ba lượt liên tiếp trên laptop demo
- T070 · Vai A · ~0.5h · khai báo AI cho F27

### GĐ1 (13/12 → 07/01)

- T023 · Vai B · ~0.5h · quét bí mật dùng cấu hình kho sau khi gộp nhánh tích hợp bản đồ
- T040 · Vai E · ~1.5h · kiểm thử lệnh kiểm gói
- T041 · Vai B · ~1h · kiểm thử ghim digest và bảng giấy phép ảnh
- T042 · Vai E · ~2h · lệnh kiểm gói và manifest.json
- T043 · Vai E · ~0.5h · start.sh gọi lệnh kiểm gói
- T044 · Vai B · ~2h · ghim digest, bảng giấy phép ảnh
- T045 · Vai A · ~0.5h · duyệt bảng giấy phép ảnh và dịch vụ
- T050 · Vai B · ~0.5h · kiểm thử BSL-1.0 và văn bản tự do
- T051 · Vai C · ~1h · cấu hình đánh giá cho CI
- T052 · Vai B · ~1h · sửa bộ phân loại giấy phép
- T053 · Vai B · ~1.5h · job eval luôn chạy, tự bỏ bước nặng
- T054 · Vai A · ~0.5h · thêm eval, kiểm thử trình duyệt và specs vào bước bắt buộc
- T060 · Vai B · ~1h · kiểm thử hồ sơ quan sát
- T061 · Vai B · ~1h · kiểm thử lược đồ trên CSDL thật
- T062 · Vai B · ~3h · hồ sơ quan sát theo F25
- T063 · Vai B · ~2h · job pilot-db
- T071 · Vai A · ~0.5h · khai báo AI phần GĐ1

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F27-01 | `web/e2e/smoke.spec.ts` (chạy trên bàn trực của gói, chặn mạng ngoài); `backend/tests/test_infra_config.py::test_images_pinned` (sẽ viết); biên bản diễn tập ở quickstart mục 4 | T015, T016, T017 |
| AC-F27-02 | `backend/tests/test_check_licenses.py::test_classify`; `backend/tests/test_check_licenses.py::test_main_exit_code_python_forbidden`, `backend/tests/test_infra_config.py::test_ci_pipelines_fail_on_first_error` (sẽ viết) | T020, T021, T022 |
| AC-F27-03 | `backend/tests/test_e2e_slice.py::test_gd0_slice_three_consecutive_runs` (sẽ viết); biên bản ba lượt ở quickstart mục 5 | T030, T033 |
| AC-F27-04 | `backend/tests/test_infra_config.py::test_default_start_needs_no_secret`, `backend/tests/test_infra_config.py::test_ports_bound_to_loopback` | T010, T013 |
| AC-F27-05 | `backend/tests/test_llm_cache.py::test_post_message_survives_unwritable_cache`, `backend/tests/test_llm_cache.py::test_cache_seeds_from_readonly_copy`; `backend/tests/test_extraction_service.py::test_live_then_cached` | T011, T014 |
| AC-F27-06 | `backend/tests/test_infra_config.py::test_web_serves_basemap_from_bundle` (sẽ viết); `web/e2e/smoke.spec.ts` | T010, T013, T016 |
| AC-F27-07 | `backend/tests/test_deploy_smoke.py::test_field_message_after_replay_reaches_queue_offline` (sẽ viết) | T012, T017 |
| AC-F27-08 | `backend/tests/test_check_licenses.py::test_main_exit_code_node_forbidden`, `backend/tests/test_check_licenses.py::test_main_ok_and_review` | T020 |
| AC-F27-09 | `backend/tests/test_infra_config.py::test_required_checks_match_ci_jobs` (sẽ viết) | T020, T022 |
| AC-F27-10 | `backend/tests/test_infra_config.py::test_secret_scan_uses_repo_config`, `backend/tests/test_infra_config.py::test_goong_key_in_env_example_turns_the_scan_red` | T023 |
| AC-F27-11 | `backend/tests/test_reset_state.py::test_reset_archives_session_and_keeps_cache`, `backend/tests/test_reset_state.py::test_reset_requires_confirmation` | T031, T032 |
| AC-F27-12 | `backend/tests/test_e2e_slice.py::test_gd0_slice_three_consecutive_runs`, `backend/tests/test_e2e_slice.py::test_gd0_slice_no_p1_stuck` | T030 |
| AC-F27-13 | `backend/tests/test_offline_bundle.py::test_missing_item_is_named`, `backend/tests/test_offline_bundle.py::test_cache_model_mismatch_rejected`, `backend/tests/test_offline_start.py::test_one_changed_byte_stops_and_names_the_file`, `backend/tests/test_offline_start.py::test_wrong_image_pin_stops` | T040, T042, T043 |
| AC-F27-14 | `backend/tests/test_offline_bundle.py::test_secret_and_state_files_rejected`, `backend/tests/test_offline_bundle.py::test_real_looking_phone_rejected` | T040, T042 |
| AC-F27-15 | `backend/tests/test_infra_config.py::test_images_pinned_by_digest`, `backend/tests/test_infra_config.py::test_image_license_table_complete` (sẽ viết) | T041, T044, T045 |
| AC-F27-16 | `eval/cases/tiep-nhan.yaml#02`; `backend/tests/test_eval_cases.py::test_rules_pipeline_on_eval_case` | T051, T053 |
| AC-F27-17 | `web/e2e/smoke.spec.ts` (job do F12 thêm, F27 đặt bắt buộc) | T054 |
| AC-F27-18 | `backend/tests/test_check_licenses.py::test_classify_boost_and_free_text` | T050, T052 |
| AC-F27-19 | `backend/tests/test_infra_config.py::test_observability_profile_local_and_licensed` | T060, T062 |
| AC-F27-20 | `backend/tests/test_f27_pilot_db.py::test_schema_applies_on_real_db`; `backend/tests/test_schema_sql.py::test_ledger_is_append_only_in_sql` | T061, T063 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: đã xong; không chặn gì.
- **User Story 1**: T010 trước T013; T011 trước T014; T013 và T014 trước T015 (lệnh dựng gói dùng tệp khởi động và Dockerfile đã
  sửa); T015 trước T016; T016 cần tệp nền từ việc tải nền của F12 (tối 10/12) và, nếu không dùng --rules-only, mô hình đã kéo; T016
  trước T017. T012 độc lập.
- **User Story 2**: T020 trước T021 và T022; T023 chờ nhánh `feat/goong-geo` được gộp (GĐ1).
- **User Story 3**: T030 độc lập, nên làm sớm vì là cổng tích hợp phát hiện ba lỗi an toàn của F01, F11, F13, F14; T031 trước T032;
  T033 sau T032 (đường gói) hoặc sau khi chốt đường chạy trực tiếp; T033 nên chạy sau khi ba lỗi an toàn đã được sửa.
- **User Story 4–6 (GĐ1)**: T040 trước T042, T043; T041 trước T044, T045; T050 trước T052; T051 trước T053; T053 trước T054; T060
  trước T062; T061 trước T063.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng → cập nhật mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Sáng 10/12, ba người cùng lúc (khác tệp):
  Vai B: T010 rồi T013 (backend/tests/test_infra_config.py, infra/docker-compose.yml)
  Vai E: T030 (backend/tests/test_e2e_slice.py)
  Vai C: T020 rồi T012 (backend/tests/test_check_licenses.py, backend/tests/test_deploy_smoke.py)
Chiều 10/12: Vai B T011 → T014 → T031 → T032 → T021; Vai E T015; Vai A T022.
Tối 10/12: Vai E T016 (máy có Internet). Sáng 11/12: Vai E T017 rồi T033; Vai A T070.
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự, mỗi việc ≤ 4h, commit nhỏ; áp đường cắt lúc 10:00 ngày 11/12.
2. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2); hồ sơ quan sát làm sau khi F25 chốt dịch vụ truy vết.
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `.gitleaks.toml`, `backend/env.example` hay cổng geo: đang làm ở nhánh `feat/goong-geo`.
- Không chạy `docker compose down -v` trên máy demo (xóa vùng lưu mô hình).
- Chạy `python tools/check_specs.py --strict specs/027-deploy-ci` trước khi mở pull request.
