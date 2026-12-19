# Nghiên cứu (Phase 0): F27 — Đóng gói, triển khai và CI

**Ngày**: 10/12/2026 · **Đối chiếu mã**: commit `f79e2cc` (CI đọc ở nhánh `docs/speckit-specs`) · **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Máy đối chiếu không chạy được Docker daemon (phiên đối chiếu độc lập ghi `docker info` lỗi kết nối), nên mọi kết luận về
Compose và ảnh dưới đây dựa trên đọc tệp và tài liệu công cụ, chưa dựng thử. Việc dựng thử nằm ở T015–T017 và T033.

## R1. Biến bắt buộc của CSDL thí điểm chặn lệnh khởi động mặc định

- **Quyết định**: chuyển dịch vụ `db` (và vùng lưu `pgdata`) từ `infra/docker-compose.yml` sang `infra/docker-compose.pilot.yml`
  (mới). Lệnh thí điểm: `docker compose -f infra/docker-compose.yml -f infra/docker-compose.pilot.yml --profile pilot up db`.
  Giữ cú pháp `${CUUNAN_DB_PASSWORD:?…}` trong tệp pilot để thiếu mật khẩu thì dừng rõ ràng (AC-F27-04 vế sau).
- **Lý do**: Compose nội suy biến môi trường cho toàn bộ tệp khi nạp mô hình dự án, trước khi lọc dịch vụ theo profile; biến
  dạng `:?` ở dịch vụ `db` (dòng 58) vì vậy làm lệnh mặc định dừng trên máy không có `infra/.env`. Đây là lỗi đã biết trong
  danh sách ngày 10/12/2026; chưa tái hiện tại máy đối chiếu. Tách tệp loại bỏ lỗi bất kể hành vi nội suy của từng phiên bản
  Compose.
- **Phương án đã cân nhắc**: (a) đổi thành `${CUUNAN_DB_PASSWORD:-}`: Postgres khởi động với mật khẩu rỗng nếu ai đó quên,
  trái tinh thần "không có mặc định không an toàn"; (b) giữ nguyên và yêu cầu `infra/.env` trên máy demo: trái AC-F27-04 và
  thêm một bước dễ quên.
- **Kiểm thử**: `backend/tests/test_infra_config.py::test_default_start_needs_no_secret` đọc YAML của tệp mặc định, khẳng định
  không giá trị nào chứa `:?` và không có dịch vụ `db`.

## R2. Bộ đệm kết quả LLM trong ảnh API

- **Quyết định**: hai đường dẫn. `CUUNAN_LLM_CACHE_SEED_PATH=/data/cache/llm_cache.json` (hạt chỉ đọc, nằm trong ảnh vì
  `COPY data /data` chạy sau khi máy chuẩn bị đã làm nóng bộ đệm) và `CUUNAN_LLM_CACHE_PATH=/state/cache/llm_cache.json` (ghi
  được, trong vùng lưu `api-state` đã `chown app`). `JsonCache(path, seed=…)`: nếu `path` chưa có mà `seed` có thì nạp từ `seed`;
  `put()` bắt `OSError`, ghi cảnh báo qua `logging`, vẫn giữ kết quả trong bộ nhớ. Mặc định ngoài vùng chứa không đổi
  (`seed=None`).
- **Lý do**: `backend/Dockerfile:20-27` cho `/data` thuộc root và trỏ bộ đệm vào `/data/cache`; thư mục `data/cache/` không có
  trong kho, nên `put()` gọi `mkdir` trên `/data` và gặp `PermissionError`; `service.py:192` không bắt lỗi; `api/main.py:75-79`
  biến `PermissionError` thành HTTP 403. Kết quả: trong ảnh, mọi tin chưa có trong bộ đệm trả 403 khi bật Ollama. Lỗi ghi bộ
  đệm là lỗi phụ, không được làm mất tin (hiến pháp VII: "không được bỏ tin").
- **Phương án đã cân nhắc**: (a) `chown -R app /data`: sửa nhanh nhưng ghi vào lớp ghi của vùng chứa, mất khi dựng lại vùng chứa,
  và để mã ghi đè dữ liệu kịch bản; (b) gắn thư mục bộ đệm của gói vào vùng chứa (bind mount): trên Linux uid 10001 không ghi
  được thư mục của người dùng máy; (c) bắt lỗi ở `api/main.py`: che lỗi chung, không đúng tầng.
- **Kiểm thử**: `backend/tests/test_llm_cache.py` (T011). Đường không ghi được tạo bằng cách đặt bộ đệm dưới một **tệp** (không
  phải thư mục), nên `mkdir` ném `OSError` trên cả Windows và Linux, không phụ thuộc `chmod`.

## R3. Định dạng gói ngoại tuyến

- **Quyết định GĐ0**: thư mục `cuunan-demo-<ngày>/` gồm `images/*.tar` (`docker save` của ảnh api, web và ảnh Ollama đã ghim
  thẻ), `models/ollama-models.tar` (xuất từ vùng lưu `ollama` bằng một vùng chứa tạm `tar`), `tiles/vn-dak-lak.pmtiles`,
  `tiles/basemaps-assets/`, `infra/` (tệp compose, `demo.env`, các lệnh `.sh`), `SHA256SUMS`, `BUNDLE.txt` (ngày, commit, thẻ
  ảnh, mô hình, `PROMPT_VERSION`, cờ "chỉ quy tắc"). `start.sh` chạy `sha256sum -c SHA256SUMS` trước mọi việc.
  **GĐ1**: thay `BUNDLE.txt` bằng `manifest.json` theo `contracts/bundle-manifest.schema.json`, kiểm bằng `tools/check_offline_bundle.py`.
- **Lý do**: `docker save`/`docker load` là cách chuẩn mang ảnh không qua registry; `sha256sum` có sẵn trong Git Bash và Linux nên
  GĐ0 không cần viết công cụ; bảng kê đầy đủ và quét tệp nhạy cảm đáng làm nhưng không kịp trước 16:00 11/12 (xem lịch).
- **Bộ đệm và ảnh phải khớp**: khóa bộ đệm là `sha256(provider|model|PROMPT_VERSION|text)` (`extraction/llm.py:145-146`). Lệnh
  dựng gói làm nóng bộ đệm bằng chính ảnh api vừa dựng và mô hình vừa kéo (`docker compose run --rm api cuunan-replay --provider
  ollama --json`), chép `/state/cache/llm_cache.json` ra `data/cache/llm_cache.json` (dữ liệu tổng hợp của S1, theo chú thích ở
  `config.py:42`), rồi dựng lại ảnh api để `COPY data /data` mang bộ đệm vào làm hạt. Nếu không kịp làm nóng thì gói đặt
  `CUUNAN_LLM_PROVIDER=none` và ghi "chỉ quy tắc" (bàn trực hiện `rules`), đúng danh sách cắt giảm của báo cáo mục 10.1.
- **Phương án đã cân nhắc**: registry cục bộ trong gói (phức tạp hơn, thêm một dịch vụ); dựng ảnh trên máy demo (cần Internet,
  trái AC-F27-01).

## R4. Mô hình cục bộ trên máy sạch

- **Quyết định (giả định mặc định, chờ trưởng nhóm)**: gói dùng Ollama **trong vùng chứa** (profile `ollama`, CPU) với
  `CUUNAN_OLLAMA_URL=http://ollama:11434`, mô hình là mô hình đang cấu hình (`qwen3:1.7b`, `config.py:48`). Laptop chính có GPU vẫn
  có thể dùng Ollama trên máy chủ như hiện nay (`host.docker.internal`, `infra/docker-compose.yml:18`).
- **Lý do**: máy sạch theo định nghĩa ở Clarifications chỉ có trình chạy vùng chứa; Ollama trên máy chủ cần cài thêm. Mô hình
  `gemma4:e4b` nặng 6,6–9,5 GB (ADR-0006) làm gói và thời gian nạp tăng mạnh; mô hình nhỏ đủ cho "1–2 tin chạy trực tiếp".
- **Rủi ro**: trên CPU một lần trích xuất mất 20–40 giây (ADR-0006, [S]; số của mô hình 8B lượng tử, mô hình 1,7B nhanh hơn nhưng
  chưa đo); AC-F27-07 vì vậy đặt ≤ 60 giây `[Mục tiêu]`.

## R5. Bàn trực phục vụ tệp nền gắn lúc chạy

- **Quyết định**: gắn `../web/public/tiles` → `/app/public/tiles:ro` và `../web/public/basemaps-assets` → `/app/public/basemaps-assets:ro`
  vào dịch vụ `web`; trong gói, đường gắn trỏ vào `tiles/` của gói. Gắn **trước** khi vùng chứa web khởi động.
- **Lý do**: `web/.dockerignore` loại `public/tiles/*.pmtiles` và `public/basemaps-assets`; `web/Dockerfile:5` đã gợi ý gắn khi
  chạy. Tài liệu Next.js nói chỉ tệp có trong `public/` "lúc build" mới được phục vụ; theo cách máy chủ standalone quét thư mục
  `public` khi khởi động, tệp đã có lúc vùng chứa khởi động nhiều khả năng được phục vụ, nhưng **chưa kiểm**. Diễn tập T017 kiểm
  bằng `/basemap-status` và một yêu cầu thẳng `GET /tiles/vn-dak-lak.pmtiles` có header `Range`.
- **Dự phòng nếu không phục vụ được**: lệnh dựng gói chép nền vào `web/public/` trước khi dựng ảnh web bằng một tệp
  `.dockerignore` riêng cho gói, tức là nền nằm trong ảnh web của gói (ảnh lớn hơn khoảng dung lượng tệp nền).

## R6. Lệnh đặt lại giữa hai lượt demo

- **Quyết định**: `python -m cuunan.ops.reset --state-dir /state --yes`, chạy trong vùng chứa api qua `infra/offline/reset.sh`
  (`docker compose stop api` → `docker compose run --rm --no-deps api python -m cuunan.ops.reset --yes` → `docker compose up -d api`).
  Lệnh chuyển mọi tệp và thư mục con của `/state` **trừ** `cache/` và `archive/` vào `/state/archive/<YYYYMMDDTHHMMSS>/`, ghi
  `SHA256SUMS` và `LUU-TRU.txt` (thời điểm, số bản ghi `ledger.jsonl` nếu có, kết quả `DecisionLedger.verify()` hoặc "chuỗi đứt tại
  dòng n"). Không có `--yes` thì in kế hoạch và thoát mã 2, không làm gì.
- **Lý do**: tệp khởi động bật `CUUNAN_PERSIST_LEDGER=true` (dòng 20) nên khởi động lại không làm sạch nhật ký; F04 từ chối phát
  khi giờ gốc kịch bản sớm hơn bản ghi nhật ký mới nhất (spec F04, trường hợp biên). F02 quy định "không xóa nhật ký, hãy lưu trữ
  rồi bắt đầu chuỗi mới" (`specs/002-decision-ledger/quickstart.md`). Lưu trữ theo tệp (không theo định dạng) nên vẫn đúng khi F02
  đổi kho sang tệp khác ở GĐ0 hay GĐ1. Chạy trong vùng chứa api thì không thể chạm vùng lưu `ollama` (FR-011, FR-012).
- **Phương án đã cân nhắc**: `docker compose down -v` (xóa cả mô hình, lượt sau cần Internet); tắt lưu nhật ký trong demo (mâu thuẫn
  với AC-F02-06 về kho lưu bền trên máy demo; để trưởng nhóm quyết, xem câu hỏi 3); xóa tệp (trái I7 và quy trình F02).

## R7. Kiểm thử lát cắt ba lượt trong CI

- **Quyết định**: `backend/tests/test_e2e_slice.py` dựng `CommandCenter` mới cho mỗi lượt (`llm_provider=none`, `persist_ledger=False`,
  đồng hồ kịch bản), phát S1 bằng `ReplayRunner.run_sync`, gọi `propose_dispatch()`, `decide_plan(..., commander)` duyệt mọi dòng đề
  xuất, `team_update(..., "nhan")` rồi `"da_an_toan"` cho một sự vụ đã giao, sinh `sitrep_numbers`/`sitrep_text` và `build_cap`, kiểm
  `ledger.verify()`; so số tin, số sự vụ, số P1 giữa ba lượt. Kiểm "không P1 kẹt" tách thành `test_gd0_slice_no_p1_stuck` đánh dấu
  `pytest.mark.xfail(strict=True, reason="P1 kẹt sau ESCALATED: F01/F13")` cho tới khi lỗi của F01, F13 được sửa; khi sửa xong
  kiểm thử XPASS và `strict` buộc gỡ đánh dấu.
- **Lý do**: phiên đối chiếu chạy `cuunan-replay` ba lần đều qua nhưng lệnh phát lại không đi qua điều động; kiểm thử đầu–cuối có sẵn
  (`test_full_rescue_flow`) chỉ có hai tin. Ba lỗi an toàn ở issue #13 mục 5 chỉ lộ khi chạy cả chuỗi. `xfail(strict=True)` giữ CI xanh
  cho người khác mà không giấu lỗi (cùng cách F04 làm với lỗi của F11).
- **Thời gian**: `test_s1_scenario_safety_bar` hiện chạy một lượt S1 trong bộ kiểm thử; job `backend` (ruff, pyright, pytest,
  phát lại S1) mất 40 giây ở lượt CI 48367108507. Ba lượt S1 có điều động ước ≤ 60 giây `[Mục tiêu]`.

## R8. Bước bắt buộc với job có lọc đường dẫn; hồ sơ quan sát

- **Quyết định**: job đánh giá (GĐ1) **luôn chạy** trên mọi PR; bước đầu tự xác định PR có đổi `backend/src/cuunan/extraction/**`,
  `eval/**` hay không (bằng `git diff --name-only` với nhánh đích); không đổi thì in "bỏ qua" và job xanh. Không dùng `on.pull_request.paths`.
- **Lý do**: một workflow lọc theo `paths` sẽ không chạy trên PR không đụng tệp, và nếu nó là bước bắt buộc thì PR đứng mãi ở trạng
  thái chờ (giới hạn đã biết của GitHub khi kết hợp bước bắt buộc với lọc đường dẫn). Không thêm action bên thứ ba để lọc.
- **Nhà cung cấp**: `eval/promptfooconfig.ci.yaml` chỉ giữ nhà cung cấp "quy-tac" (bộ quy tắc); CI không có Ollama (AG7, không bí mật).
- **Hồ sơ quan sát (GĐ1)**: bản tự cài Langfuse hiện hành cần Postgres, ClickHouse, một bộ nhớ đệm kiểu Redis và kho đối tượng S3;
  bản compose mẫu dùng MinIO (AGPL) và Redis (Redis 8 có AGPL). ADR-0007 ghi phương án thay: Redis 8 → Valkey hoặc NATS; MinIO →
  kho tương thích S3 của nhà cung cấp trong nước. Kho đám mây không chạy được OFFLINE, nên hồ sơ quan sát trong gói cần một kho
  tương thích S3 chạy cục bộ có giấy phép dễ dãi (chưa chọn, cần tra cứu) hoặc tắt hẳn truy vết khi OFFLINE. Lựa chọn cụ thể thuộc F25; F27 chỉ đóng gói và kiểm giấy phép (AC-F27-19, T045, T062). Phiên bản Langfuse cần xác minh lại
  trước khi làm (không dựa vào trí nhớ, theo `CLAUDE.md`: tra tài liệu hiện hành).

## R9. Bảo vệ nhánh

- **Quyết định**: GĐ0 (T022): Vai A bật ruleset hoặc bảo vệ nhánh cho nhánh tích hợp `feat/khung-du-an`, nơi mọi PR của lát cắt GĐ0
  nhắm tới (#7–#12, #14, #16; issue #13 mục 9): bắt buộc bốn job đã chạy trên CI `backend`, `licenses`, `web`, `secrets` (tên hiển thị
  theo `.github/workflows/ci.yml`), một người duyệt khác tác giả, cấm đẩy thẳng. `main` và `du-an/mo-ta-va-harness` chưa có
  `.github/workflows/ci.yml`; nếu bật bước bắt buộc trên `main` ngay thì PR #1 (`du-an/mo-ta-va-harness` → `main`) không bao giờ có
  lượt CI và bị chặn mãi, nên `main` chỉ bật bước bắt buộc sau khi PR #5 đã gộp vào `du-an/mo-ta-va-harness`. Job `specs` thêm vào
  danh sách ở GĐ1 (T054), khi nó đã có trên nhánh được bảo vệ và `python tools/check_specs.py` toàn kho thoát 0 (ngày 10/12/2026 ở
  nhánh `docs/speckit-specs` lệnh này thoát 1 vì lỗi ở spec của tính năng khác). Danh sách nằm ở `.github/required-checks.txt` (mới); `test_required_checks_match_ci_jobs` khẳng định mỗi dòng là một job
  có thật trong `ci.yml`.
- **Lý do**: ngày 10/12/2026 `gh api repos/bminhnemhoi/HUIT-SSIIIC-2027/branches/<nhánh>/protection` trả 404 "Branch not protected" cho
  `main`, `du-an/mo-ta-va-harness` và `feat/khung-du-an`, danh sách ruleset rỗng; hiến pháp đòi PR qua pytest, ruff, gitleaks. Bảo vệ
  chỉ `main` không che được 24 giờ trước giờ đóng băng mã, vì trong khoảng đó không PR nào gộp vào `main`.
- **Lưu ý**: job `specs` chạy `tools/check_specs.py` ở chế độ mặc định (không `--strict`), nên spec nháp không làm đỏ CI.

## R10. Bộ phân loại giấy phép

- **Quyết định (GĐ1)**: bỏ `BSL-1` khỏi `FORBIDDEN`, giữ `BUSL` và `Business Source`; trong `_python_license`, nếu chỉ có trường
  `License` dạng văn bản tự do (không khớp mã SPDX nào trong danh sách cho phép hay cấm) thì trả về chuỗi để `classify` xếp `review`
  thay vì `ok`. Thêm ca kiểm thử `MIT AND GPL-2.0` → `forbidden` để khóa hành vi đang đúng.
- **Lý do**: SPDX `BSL-1.0` là Boost Software License (dễ dãi), còn Business Source License là `BUSL-1.1`; mẫu `\bBSL-1` chặn nhầm.
  `tools/check_licenses.py:63-64` lấy dòng đầu của trường `License`; gói ghi "Copyright (c) …" ở dòng đầu bị xếp `ok` dù phần sau có thể
  là GPL. ADR-0007 xếp "mọi giấy phép không có mã SPDX chuẩn" vào nhóm cần duyệt riêng.
- **Vì sao GĐ1**: lần chạy ngày 10/12/2026 cho 0 gói cấm, 2 gói cần xem (certifi, tqdm MPL-2.0); không gói nào của sản phẩm hiện dùng
  BSL-1.0 hay văn bản tự do bị lọt (theo khai báo AI mục phụ thuộc), nên rủi ro cho Vòng Loại thấp.

## Câu hỏi cho trưởng nhóm (kèm giả định mặc định)

1. **Mô hình nào vào gói, Ollama chạy ở đâu?** Mặc định: `qwen3:1.7b` trong vùng chứa (profile `ollama`, CPU), bộ đệm S1 làm nóng bằng
   chính mô hình đó; `gemma4:e4b` chỉ khi laptop demo có ≥ 16 GB RAM và kịp làm nóng lại bộ đệm.
2. **Đường demo 12/12 là gói (Docker) hay chạy trực tiếp (`uv run cuunan-api` + `pnpm`)?** Mặc định: laptop chính chạy trực tiếp như các
   phiên phát triển; gói dùng cho máy dự phòng. Diễn tập ba lượt (T033) chạy theo đường đã chốt.
3. **Nhật ký có lưu bền trên máy demo không?** F02 muốn kho lưu bền (AC-F02-06); F04 ghi quy trình demo giữ chế độ không ghi tệp. Mặc định:
   giữ lưu bền như tệp khởi động hiện tại và dùng lệnh đặt lại có lưu trữ giữa các lượt (R6).
4. **Bảo vệ nhánh có áp cho cả quản trị kho không, và đòi bao nhiêu người duyệt trước giờ đóng băng?** Mặc định (sửa ngày 10/12/2026
   sau phiên rà độc lập): áp cho `feat/khung-du-an` ngay, vì đây là nhánh duy nhất nhận mã trước 16:00 11/12; bắt buộc bốn job và một
   người duyệt khác tác giả; quản trị kho được vượt khi khẩn cấp và phải ghi lý do trong PR; `main` bật bước bắt buộc sau khi PR #5 gộp
   vào `du-an/mo-ta-va-harness`. Bản trước đề xuất áp cho `main` ngay và cho `feat/khung-du-an` sau giờ đóng băng, tức là không có cổng
   nào trong 24 giờ gộp mã dày nhất.
5. **Máy sạch để diễn tập AC-F27-01 là máy nào?** Mặc định: laptop của một thành viên không làm phát triển, đã cài Docker Desktop, tắt Wi-Fi.
6. **Ngân sách giờ GĐ0 của Vai E và Vai B, và ai quyết đường cắt lúc 10:00 ngày 11/12?** Khối GĐ0 của F27 cần khoảng 16 giờ
   (Vai E ~7,5h, Vai B ~6h) trong khi cùng các vai còn sửa ba lỗi an toàn. Mặc định: Vai A quyết lúc 10:00 ngày 11/12; nếu lệnh
   dựng gói (T015) chưa xong thì chuyển phần gói sang GĐ1 như mục "Lịch theo mốc" của `tasks.md`, giữ kiểm thử lát cắt, sửa bước
   phát lại trong CI và bảo vệ nhánh.
