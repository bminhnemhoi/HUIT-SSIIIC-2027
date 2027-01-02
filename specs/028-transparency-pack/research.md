# Nghiên cứu (Phase 0): F28 — Gói minh bạch và tuân thủ

**Ngày**: 2026-12-10 | **Đối chiếu mã**: commit `f79e2cc` | **Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

Mỗi mục: Quyết định, Lý do, Phương án đã cân nhắc, Bằng chứng (tệp đã mở). Văn bản pháp luật ghi mức chắc chắn: **gốc** (đã
đọc văn bản) hoặc **thứ cấp** (mới đọc bản tóm tắt; đánh dấu [S] trong báo cáo dự án). Ở lần soạn này mọi văn bản pháp luật
đều ở mức **thứ cấp**; Vai A đối chiếu bản gốc trước khi gửi gói ra ngoài đội.

## R1. Nguồn tên gói và giấy phép

- **Quyết định**: tập gói lấy từ tệp khóa, không từ môi trường cài đặt. Python: `tomllib` đọc `backend/uv.lock` (mảng
  `[[package]]`; nhóm suy từ `[package.metadata] requires-dist` của dự án `cuunan`, `optional-dependencies.cloud`,
  `dev-dependencies.dev` rồi lấy bao đóng bắc cầu; đánh dấu nền tảng lấy từ `marker` của cạnh phụ thuộc). Giấy phép lấy
  từ `importlib.metadata` của gói đã cài (`License-Expression`, rồi `Classifier: License ::`, rồi `License`). Node: tập gói
  từ `web/pnpm-lock.yaml` (tệp có **hai** tài liệu YAML phân cách bằng `---`; mục `packages` của tài liệu thứ hai), giấy
  phép từ đầu ra `pnpm licenses list --json` (không `--prod`, để có cả nhóm dev) được lưu thành tệp và truyền vào lệnh.
- **Lý do**: tệp khóa là nguồn sự thật mà CI cài (`uv sync --frozen`, `pnpm install --frozen-lockfile`); môi trường có thể
  có gói cài tay. Không tra mạng (AG7, FR-003).
- **Phương án đã cân nhắc**: `uv export` (chỉ in tên, phiên bản, không giấy phép, phải gọi tiến trình con); `pip-licenses`
  (phụ thuộc mới, vẫn đọc môi trường thay cho tệp khóa); tra registry trên mạng (vi phạm OFFLINE).
- **Bằng chứng**: `backend/uv.lock` có 79 gói, bao đóng sản phẩm 66 gói (đếm bằng thư viện chuẩn ngày 10/12/2026);
  `pyvroom` kéo `numpy`, `pandas`; `langgraph-checkpoint-sqlite` kéo `aiosqlite`, `sqlite-vec`; `anthropic` kéo `jiter`,
  `docstring-parser`. `web/pnpm-lock.yaml:1-13` (tài liệu thứ nhất, `lockfileVersion: '9.0'`), mục `packages` thứ hai bắt
  đầu ở dòng 249. `.github/workflows/ci.yml:57` xuất với `--no-dev` và không kèm `--extra cloud`.

## R2. Mã SPDX khi gói không khai biểu thức chuẩn

- **Quyết định**: thứ tự nguồn `License-Expression` (nguồn "siêu dữ liệu") → bảng ánh xạ viết tay
  `docs/minh-bach/giay-phep-anh-xa.json` cho nhãn phân loại (ví dụ "MIT License" → `MIT`, "BSD License" phải ánh xạ theo
  từng gói vì không rõ 2 hay 3 điều khoản) và cho văn bản tự do (khóa theo tên gói và phiên bản) (nguồn "ánh xạ") → "chưa
  xác định" (nguồn "không có"), xếp nhóm cần duyệt. Bảng ánh xạ có trường `vai_duyet` và `ngay_duyet`; dòng thiếu hai trường
  này không được dùng.
- **Lý do**: `tools/check_licenses.py:54-64` hiện đọc dòng đầu của văn bản tự do và `classify()` xếp mọi chuỗi không khớp
  nhóm cấm hay cần xem là `ok` (`tools/check_licenses.py:35-51`), nên gói có văn bản giấy phép dài bị coi là cho phép. Spec
  F27 đã ghi việc sửa bộ phân loại (BSL-1.0, văn bản tự do); F28 không sửa `classify()` mà thêm tầng ánh xạ phía trước.
- **Phương án đã cân nhắc**: tự đoán SPDX từ văn bản giấy phép bằng so khớp mẫu (dễ sai, vi phạm FR-002); bỏ qua gói không
  rõ (vi phạm AC-F28-01).
- **Bằng chứng**: `tools/check_licenses.py:22-64`; `backend/tests/test_check_licenses.py::test_classify`.

## R3. Phạm vi "mọi gói" và nhóm áp chặn

- **Quyết định**: theo clarify 1 của spec. Ba nhóm: `san-pham` (bao đóng của `dependencies` máy chủ và `dependencies` bàn
  trực), `tuy-chon` (bao đóng của nhóm `cloud` trừ gói đã ở `san-pham`), `phat-trien` (phần còn lại). Chặn gói cấm ở
  `san-pham` và `tuy-chon`; liệt kê `phat-trien` không chặn. Gói chỉ có trên một hệ điều hành (ví dụ `uvloop` không có trên
  Windows, `colorama` chỉ trên Windows) vẫn có dòng, cột `nen_tang` ghi điều kiện; máy sinh bảng không cài gói đó thì lấy
  giấy phép từ bảng ánh xạ.
- **Lý do**: ADR-0007 cấm theo nhóm đi vào sản phẩm; nhóm `cloud` đi vào bản chạy khi bật ONLINE nên phải kiểm.
- **Bằng chứng**: `backend/pyproject.toml:8-22` (phụ thuộc và nhóm `cloud`), `backend/pyproject.toml:29-35` (nhóm dev);
  `web/package.json` (`dependencies`, `devDependencies`; `shadcn` nằm ở `dependencies` dù là công cụ dòng lệnh, ghi chú
  trong bảng).

## R4. Bảng phiên bản từ nhật ký

- **Quyết định**: đọc từng dòng JSON của nhật ký, dựng `DecisionLogEntry`, gọi kiểm chuỗi của `Ledger` trước khi tổng hợp.
  Chỉ đọc `seq`, `at`, `action`, `actor_kind`, `ruleset_version`, `model_version`, `prev_hash`, `hash` và đúng một khóa của
  tải trọng là `policy_version`. Gom theo cặp (loại, giá trị): số bản ghi, `at` đầu, `at` cuối. Thêm các phiên bản khai trong
  mã (`RULESET_VERSION`, `POLICY_VERSION`, `RULES_VERSION`, `PROMPT_VERSION`, `TRIAGE_MODEL_VERSION`) mà không thấy trong
  nhật ký với nhãn "khai trong mã, chưa thấy trong nhật ký".
- **Lý do**: `policy_version` chỉ được ghi vào tải trọng khi phán quyết khác `CHO_PHEP` (`backend/src/cuunan/policy/engine.py:66-79`),
  nên một lượt toàn cho phép sẽ không có phiên bản bộ luật trong nhật ký; nhãn riêng tránh hiểu nhầm. Không đọc khóa khác
  vì tải trọng có thể chứa ghi chú tự do (`backend/src/cuunan/service/center.py:536-541`) và tọa độ (`backend/src/cuunan/service/center.py:587-592`).
- **Phương án đã cân nhắc**: gọi `/api/meta` (cần máy chủ chạy; chỉ cho phiên bản hiện tại, không cho phiên bản đã dùng
  trong lượt đo); đọc tải trọng rồi lọc (rủi ro lộ dữ liệu).
- **Bằng chứng**: `backend/src/cuunan/domain/models.py:319-332`; `backend/src/cuunan/ledger/ledger.py:40-49`, `:96-104`;
  `backend/tests/test_ledger.py::test_reload_detects_file_edit`; `backend/src/cuunan/api/main.py:111-126` (`/api/meta`).

## R5. Nguồn số đo của thẻ mô hình

- **Quyết định**: mỗi dòng chỉ số của thẻ có cột `nguon` dạng `eval/results/<id>/report.json#<tên chỉ số>`. Bước kiểm mở
  tệp, đòi `mode == "ket-qua"`, `summary.dataset_role` là `giu-rieng` hoặc `hieu-chuan`, băm các tệp trong `summary.files`
  khớp `eval/FROZEN.md`, và giá trị trong thẻ khớp `value` (làm tròn theo số chữ số thẻ ghi). Dòng không có nguồn phải mang
  `[Mục tiêu]`. Số mô tả (phiên bản, cỡ tập) không bị kiểm theo luật này nhưng phải có cột nguồn trỏ tới tệp.
- **Lý do**: clarify 3 của spec; F24 định nghĩa `MetricReport` với `mode` và `RunSummary.warning_vi` cho tập phát triển.
- **Bằng chứng**: `specs/024-eval-harness/data-model.md` (mục RunSummary, MetricReport, sổ đóng băng); issue #13 mục 8 (số
  hiện có chỉ trên tập phát triển S1); `data/scenarios/S1-dong-dak-lak-2025-11/datasheet.md` (nhãn chưa rà).
- **Ca hỏng đã biết đưa vào thẻ** (từ danh sách lỗi ngày 10/12/2026): tự hạ P1 khi xếp lại (F11; `backend/src/cuunan/service/center.py`
  hàm xếp lại); sự vụ P1 kẹt sau leo thang vì trạng thái leo thang chỉ chuyển sang giao đội (F01 máy trạng thái, F13 thao tác
  của người duyệt); hai ca P2 chiếm chỗ một ca P1 khi thiếu đội (F14, trọng số ưu tiên của bộ giải). Thẻ chỉ ghi trạng thái theo kiểm thử của tính năng đó.

## R6. Khung DPIA và căn cứ pháp lý

- **Quyết định**: DPIA theo các mục của hồ sơ đánh giá tác động (Nghị định 356/2025/NĐ-CP, mức thứ cấp): mô tả xử lý; bảng
  trường dữ liệu; mục đích; cơ sở pháp lý (Luật 91/2025/QH15 Điều 19 khoản 1 điểm a: xử lý không cần đồng ý để bảo vệ tính
  mạng, sức khỏe trong tình huống khẩn cấp; Điều 19 khoản 2: nghĩa vụ giám sát); thời hạn lưu; bên nhận và luồng ra ngoài;
  rủi ro và biện pháp; rủi ro mở. Vị trí chính xác của người là dữ liệu nhạy cảm (Nghị định 356/2025/NĐ-CP Điều 4 khoản 1
  điểm h theo issue #13 mục 6.3, mức thứ cấp); tình trạng sức khỏe và nhóm dễ tổn thương xếp nhạy cảm.
- **Lý do**: đề án mục 9.1 (`docs/DE-AN-SAN-PHAM.md:1207-1209`) và báo cáo dự án mục 9.6 hứa bản nháp DPIA; giám khảo hỏi
  cơ sở pháp lý.
- **Phân loại trường**: bước kiểm đọc `model_fields` của 13 lớp trong `backend/src/cuunan/domain/models.py` (dòng 60-332),
  không đọc dữ liệu. Các trường cá nhân đã thấy: `RawMessage.contact_ref` (dòng 68), văn bản tin; `ExtractedRequest.contact_ref`,
  `people_count`, `vulnerable`, `hazards`, `location`; `Location` (tọa độ); `CitizenMessage.contact_ref` (dòng 288).
  Chỉ đọc 13 hợp đồng miền thì sót trường cá nhân quan trọng nhất: số điện thoại thô chỉ có ở lược đồ đầu vào
  `MessageIn.phone` (`backend/src/cuunan/api/schemas.py:13-18`) và trong kho dữ liệu cá nhân
  (`backend/src/cuunan/nlp/normalize.py:107-128`); ô ghi chú tự do của người dùng nằm ở `PriorityIn`, `CallbackIn`,
  `LocationIn`, `TeamUpdateIn` (`backend/src/cuunan/api/schemas.py:30-49`) và `ReviewDecision`, `PlanDecision`
  (`backend/src/cuunan/service/center.py:80-88`). Vì vậy bước kiểm đọc thêm 9 lớp này và một dòng cho kho dữ liệu cá nhân
  (data-model.md mục 5).
- **Bằng chứng**: `docs/DE-AN-SAN-PHAM.md:1205-1209`; `infra/db/schema.sql:113-118` (`pii.contact` có `phone_hash`,
  `phone_enc`, `purge_after`); `backend/src/cuunan/nlp/normalize.py:107-128` (kho dữ liệu cá nhân trong bộ nhớ).

## R7. Kênh ra ngoài máy chủ

- **Quyết định**: bảng kênh trong DPIA có các dòng tối thiểu sau (ở f79e2cc):
  1. Mô hình ngôn ngữ cục bộ (`backend/src/cuunan/extraction/llm.py:68-95`, `httpx` tới `ollama_url`, mặc định
     `127.0.0.1`): không ra ngoài máy nếu giữ mặc định; validator cấu hình từ chối địa chỉ ngoài máy là việc của F07.
  2. Mô hình đám mây (`backend/src/cuunan/extraction/llm.py:98-131`, nhóm tùy chọn `cloud`): máy chủ nước ngoài; chỉ ở
     ONLINE và DEGRADED, qua POL-003 (`backend/src/cuunan/extraction/service.py:170-182`); khoảng hở số máy bàn và họ tên.
  3. Thư viện phụ trợ gửi vết chạy (`langsmith`, bắc cầu qua `langchain-core`): chỉ bật khi biến môi trường bật vết chạy là
     `true`; mặc định tắt; DPIA ghi "tắt mặc định", `infra/` và `backend/env.example` không đặt biến này.
  4. Dịch vụ bản đồ và địa chỉ trong nước: đang làm — nhánh feat/goong-geo; thêm dòng khi gộp (T061).
  Bước kiểm tự động dùng `ast` liệt kê mô-đun trong `backend/src/cuunan/` nhập `httpx`, `anthropic`, `urllib.request`,
  `socket`, `http.client`; mỗi mô-đun phải có ở cột "mô-đun" của bảng.
- **Lý do**: AC-F28-12; hiến pháp nguyên tắc VIII. Con số "0 luồng dữ liệu cá nhân thật ra nước ngoài" chỉ đúng khi bảng
  đủ kênh.
- **Bằng chứng**: grep `httpx`, `anthropic` trong `backend/src/cuunan/` ngày 10/12/2026 chỉ thấy `extraction/llm.py`;
  `backend/tests/test_extraction_service.py::test_cloud_llm_not_called_offline`; `backend/tests/policy/test_pol_003_cloud_pii.py::test_unmasked_phone_blocked`.
  Hành vi bật vết chạy của `langsmith` đọc trong mã nguồn gói đã cài ở bản checkout khác (chỉ đọc), cần đối chiếu lại khi
  nâng phiên bản.

## R8. Chính sách lưu giữ

- **Quyết định**: tám loại dữ liệu như AC-F28-16. Thời hạn mặc định `[Mục tiêu]` cho tới khi Vai A chốt (câu hỏi 1): dữ
  liệu cá nhân xóa 30 ngày sau khi đóng sự vụ; nhật ký giữ 12 tháng, chỉ băm và khóa tham chiếu (Nghị định 53/2022/NĐ-CP về
  lưu nhật ký hệ thống tối thiểu 12 tháng, mức thứ cấp); bộ đệm kết quả mô hình chỉ chứa dữ liệu tổng hợp trong cuộc thi.
  Chỗ thực thi: `pii.contact.purge_after` (`infra/db/schema.sql:113-118`) cho lược đồ thí điểm; bản demo dùng kho trong
  bộ nhớ nên ghi "mất khi tắt máy, chưa thực thi xóa theo hạn".
- **Lý do**: báo cáo dự án mục 9.6 (cơ sở khẩn cấp không bao gồm lưu vô thời hạn); `docs/DE-AN-SAN-PHAM.md:1256` (chu kỳ rà).

## R9. Kiểm khai báo AI với mã (GĐ0)

- **Quyết định**: `backend/tests/test_khai_bao.py` (mới) có ba kiểm thử: phụ thuộc trực tiếp nhóm sản phẩm và nhóm `cloud`
  trong `backend/pyproject.toml` và `dependencies` trong `web/package.json` có tên trong mục 4 của khai báo (nhóm dev thêm ở GĐ1,
  T060, vì sáu gói dev của web chưa có dòng: `@tailwindcss/turbopack`, `@types/geojson`, `@types/node`, `@types/react`,
  `@types/react-dom`, `eslint-config-next`); gói bên thứ ba mà `backend/src/cuunan/` nhập (dùng `ast`, bỏ
  `sys.stdlib_module_names` và `cuunan`) có dòng; dòng có cột "dùng ở" là đường dẫn `backend/src/…` thì thư mục đó phải nhập
  mô-đun của gói. Ánh xạ mô-đun → gói viết trong kiểm thử (`vroom` → `pyvroom`, `sse_starlette` → `sse-starlette`,
  `pydantic_settings` → `pydantic-settings`, `langgraph.checkpoint.sqlite` → `langgraph-checkpoint-sqlite`). Kiểm thử không
  cần cài gói.
- **Lý do**: khai báo có ba câu sai (spec, mục Hiện trạng). Việc sửa dòng điểm khôi phục làm chung với việc khai báo GĐ0 của
  F03 và F02 (cả hai spec đã có việc này), để chỉ sửa một lần; F28 thêm kiểm thử giữ cho câu sai không quay lại.
- **Bằng chứng**: `docs/KHAI-BAO-SU-DUNG-AI.md:21`, `:23`, `:40`; `backend/src/cuunan/graph/pipelines.py:15`;
  `backend/src/cuunan/dispatch/solver.py:71`; F03 (PR #7, việc khai báo GĐ0 do chủ spec F03 làm);
  `specs/002-decision-ledger/tasks.md` (việc khai báo GĐ0 của F02).

## Câu hỏi cho trưởng nhóm

1. **Thời hạn lưu**: dữ liệu cá nhân, nhật ký, bản ghi phát lại giữ bao lâu? Giả định mặc định: dữ liệu cá nhân xóa 30 ngày
   sau khi đóng sự vụ `[Mục tiêu]`; nhật ký 12 tháng với khóa tham chiếu `[Mục tiêu]`.
2. **Mức tự phân loại**: lập kế hoạch như rủi ro cao hay chờ đối chiếu phụ lục Nghị định 142/2026/NĐ-CP? Giả định mặc định:
   như rủi ro cao, ghi "chưa xác minh" cho phụ lục.
3. **Hợp đồng xử lý dữ liệu với nhà cung cấp dịch vụ bản đồ trong nước ở GĐ1**: có xin không? Giả định mặc định: không; chỉ
   dữ liệu tổng hợp, chỉ ONLINE; DPIA ghi điều kiện trước vận hành thật.
4. **Tên người rà soát trong khai báo AI**: ghi họ tên thành viên hay vai? Giả định mặc định: ghi vai, chỉ ghi tên khi thành
   viên đồng ý.
5. **Giấy phép của chính dự án**: `backend/pyproject.toml:7` ghi "chưa chọn giấy phép". Giả định mặc định: giữ nguyên tới
   khi có ADR riêng; gói ghi đúng như vậy.
6. **Người ký DPIA khi thí điểm**: Giả định mặc định: Trưởng Ban Chỉ huy Phòng thủ dân sự xã của đơn vị thí điểm là bên kiểm
   soát dữ liệu, ký ở GĐ2+; đội là bên xử lý.
7. **Cỡ của F28**: danh mục ghi cỡ M (2–3 ngày-người cho GĐ0 + GĐ1), nhưng `tasks.md` ước 54h cho GĐ1 để phủ 20 kịch bản
   chấp nhận có kiểm thử. Giả định mặc định: giữ cỡ M, làm trước ba tiêu chí của danh mục và cắt theo thứ tự ở `tasks.md`
   mục "Lịch theo mốc"; nâng lên L nếu Vai A muốn đủ hồ sơ tự phân loại và datasheet trước Chung kết.
