# Kế hoạch triển khai (Implementation Plan): F40 — Sa bàn 3D nước dâng

**Nhánh**: `spec/F40-flood-sandbox-3d` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2)

**Đầu vào**: `specs/040-flood-sandbox-3d/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first),
ADR-0007 (giấy phép); `docs/kien-truc/README.md` mục 2; luật "mỗi kết nối ra ngoài phải có bản giả lập" ở
`docs/tong-the/02-kien-truc.md` (PR #22); màn S13 ở `docs/tong-the/03-giao-dien.md`; spec F38 (PR #25), F22 và F12 (PR #20),
F02 (PR #18), F26 (PR #11)

**Đối chiếu mã**: commit `3b461f6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

## Tóm tắt (Summary)

F40 có ba phần tách rời:

1. **Script dựng dữ liệu** `data/tools/sandbox/` (chạy một lần trên máy dev, không chạy lúc demo): tải mô hình độ cao
   Copernicus GLO-30 của khung S1, dựng lưới **HAND** (độ cao so với lòng sông gần nhất) bằng WhiteboxTools, xuất ô địa hình
   và ô HAND dạng Terrarium PNG đóng gói PMTiles, lưới HAND `.npy` cho máy chủ, biểu đồ HAND theo ô 200 m của F38, và
   `manifest.json` ghi nguồn, giấy phép, câu ghi nguồn, sai số, mã kiểm.
2. **Gói máy chủ** `backend/src/cuunan/sandbox/`: nạp lưới HAND ánh xạ bộ nhớ, gán HAND cho từng hộ của sổ F38, tính đường cong
   theo bước 10 cm (diện tích, số nóc nhà), mực nền khớp lớp vùng ngập của F22, khoảng sai số, và **danh sách theo dõi mô
   phỏng** nối vào hàng rà soát của F38. Router `backend/src/cuunan/api/sandbox.py`.
3. **Màn sa bàn** `web/src/app/(console)/sa-ban/` trên chính MapLibre GL của bàn trực: địa hình 3D, mặt nước tô theo HAND
   ≤ mực (đổi bằng biểu thức, không tải lại dữ liệu), nhà nổi khối, thanh mực nước, bảng số, bản 2D và chế độ không bản đồ.

Vùng ngập là "ô có HAND ≤ mực mô phỏng": phép so sánh đơn điệu nên tập nhà ở mực thấp luôn nằm trong tập ở mực cao (SC-002),
và trình duyệt chỉ cần tìm nhị phân trên danh sách hộ đã sắp theo HAND để tính lại tức thì (SC-001). Sa bàn **không là đầu
vào** của xếp ưu tiên, gộp trùng hay điều động; một hàng rào kiểm thử nhập khẩu giữ điều này (T030). Tổng: 75 việc, GĐ1 67
việc khoảng 96,5 giờ, GĐ2+ 8 việc khoảng 15 giờ. Không bước nào dùng mô hình ngôn ngữ.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`, `data/tools/sandbox/`); TypeScript với Next.js 16 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI và Pydantic v2 (đã có); numpy (đã có trong `uv.lock` qua pyvroom, nay khai
báo trực tiếp) cho lưới HAND ánh xạ bộ nhớ; MapLibre GL `^6.21.0` và giao thức PMTiles (đã có trong `web/`) cho địa hình
`raster-dem` mã hóa Terrarium, lớp `color-relief`/`raster` cho mặt nước và `fill-extrusion` cho nhà. Chỉ cho script dựng (nhóm
phụ thuộc `sandbox-build`, không cài lúc chạy): rasterio, whitebox (gọi WhiteboxTools), Pillow; CLI `pmtiles` đã dùng ở F12

**Lưu trữ (Storage)**: dữ liệu sa bàn là tệp tĩnh: `web/public/sandbox/` (ô PMTiles, bản sao manifest) và
`data/sandbox/build/` (lưới HAND, biểu đồ theo ô), cả hai ngoài git, tải bằng script có kiểm mã kiểm. Danh sách theo dõi: kho
trong bộ nhớ ở GĐ1; bảng `sandbox_watch` khi F27 bật Postgres (data-model.md mục 3)

**Kiểm thử (Testing)**: pytest `backend/tests/test_sandbox_build.py`, `test_sandbox_models.py`, `test_sandbox_engine.py`,
`test_sandbox_baseline.py`, `test_sandbox_api.py`, `test_sandbox_watch.py`, `test_sandbox_review.py`,
`test_sandbox_isolation.py` (đều mới, dùng mô hình độ cao tổng hợp 64 × 64 ô dựng trong kiểm thử); Playwright
`web/e2e/sandbox.spec.ts`, `sandbox-offline.spec.ts`, `sandbox-fallback.spec.ts`, `sandbox-a11y.spec.ts`,
`sandbox-perf.spec.ts` (đều mới); hồi quy `backend/tests/test_replay.py::test_s1_scenario_safety_bar` và kiểm thử của F38. Không
cần ca promptfoo vì F40 không dùng LLM

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows và Linux, trình duyệt có WebGL2); VPS bản công khai
(Linux, Docker Compose) chỉ phục vụ màn sa bàn cho vai đã đăng nhập

**Loại dự án (Project Type)**: ứng dụng web: script dựng `data/tools/sandbox/` + gói `backend/src/cuunan/sandbox/` (mới) + màn
sa bàn trên `web/`

**Mục tiêu hiệu năng (Performance Goals)**: bảng số tính lại ≤ 1 giây phân vị 95 với 2.000 hộ [Mục tiêu]; trung vị ≥ 45 khung/giây khi xoay, zoom và kéo thanh trên laptop demo [Mục tiêu]; mở sa bàn ≤ 3 giây [Mục tiêu]; dữ liệu sa bàn trên máy ≤ 80 MB [Mục tiêu]

**Ràng buộc (Constraints)**: sa bàn chỉ hiển thị và gợi ý, không tạo sự vụ, tin hay lệnh điều đội (AG3, SC-006); mọi số có
nhãn "mô phỏng ước tính" và khoảng sai số (AG8); vị trí hộ chỉ đi qua điểm có xác thực, thẻ nhà không lộ danh tính (AG6); chạy
đủ khi rút mạng (AG7); không đổi hợp đồng của F01; ô độ cao chỉ mã hóa không mất dữ liệu; giấy phép dữ liệu được Vai A xác
nhận trước khi đóng gói (T001 trước T013)

**Quy mô/Phạm vi (Scale/Scope)**: khung S1 `108.6,12.6,109.5,13.8` (khoảng 14,5 triệu ô 30 m); sổ đo hiệu năng 2.000 hộ tổng
hợp; một danh sách theo dõi hiệu lực mỗi xã

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `web/src/components/map/incident-map.tsx:114-125` | Bản đồ bàn trực, tắt xoay và nghiêng | Sa bàn là màn riêng, không đổi bản đồ này (T023) |
| `web/scripts/fetch-tiles.mjs:1-14` | Script tải nền bản đồ ngoại tuyến của F12 | Mẫu cho script tải dữ liệu sa bàn có mã kiểm (T054) |
| `web/src/components/app-header.tsx:17-21` | Thanh điều hướng của bàn trực | Thêm lối vào "Sa bàn" theo vai (T027) |
| `backend/src/cuunan/geo/coords.py:58-90` | Lớp vùng ngập có phiên bản | Đầu vào của mực nền (T018) |
| `backend/src/cuunan/service/center.py:141` | Nạp lớp vùng ngập vào `CommandCenter` | Nơi nạp dữ liệu sa bàn và sổ hộ cho bộ tính (T016) |
| `data/reference/flood_zones.geojson` | 10 đa giác ngập tổng hợp của S1 | Mực nền trên lớp này chỉ minh họa cách hiệu chỉnh (spec mục Giả định) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| numpy | theo `uv.lock` hiện có | BSD-3-Clause | Lưới HAND ánh xạ bộ nhớ ở `backend/`; đã có gián tiếp qua pyvroom, nay khai báo trực tiếp | Chưa — T073 |
| rasterio | ghim khi thêm (T004) | BSD-3-Clause | Đọc, ghép, chiếu ô độ cao trong script dựng | Chưa — T073 |
| whitebox | ghim khi thêm (T004) | MIT | Xả trũng, hướng dòng chảy, tích lũy, HAND trong script dựng | Chưa — T073 |
| Pillow | ghim khi thêm (T004) | MIT-CMU | Ghi ô Terrarium PNG không mất dữ liệu | Chưa — T073 |

Ba gói của script dựng nằm trong nhóm phụ thuộc tùy chọn `sandbox-build`, không cài cho máy chủ hay web lúc chạy. Dữ liệu
Copernicus GLO-30 không phải gói; giấy phép và câu ghi nguồn do Vai A xác nhận ở T001.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Hành động duy nhất có hậu quả là chốt danh sách theo dõi: chỉ `chi_huy`, qua bản xem trước và xác nhận (`backend/tests/test_sandbox_watch.py::test_duty_officer_cannot_watch`, T036); danh sách chỉ thêm dòng gợi ý vào hàng rà soát, không tạo sự vụ, tin hay lệnh điều đội (`backend/tests/test_sandbox_watch.py::test_watch_creates_no_incident_or_message`, T035) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | `SandboxDataset`, `StageBaseline`, `FloodStageResult`, `Band`, `HouseholdStage`, `SimulatedWatch`, `WatchPreview` có validator (data-model.md mục 2) ở `backend/src/cuunan/sandbox/models.py`; `backend/tests/test_sandbox_models.py::test_sandbox_contracts_validate` (T007) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F40 không chạm trạng thái sự vụ; vòng đời danh sách theo dõi (hiệu lực → hết hiệu lực) có hàm riêng và mỗi lần đổi một bản ghi nhật ký (`backend/tests/test_sandbox_watch.py::test_single_active_watch`, T037) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | F40 không dùng LLM và không là đầu vào của xếp ưu tiên hay điều động; hàng rào nhập khẩu và phép thử đổi mực không đổi kết quả phát lại S1 (`backend/tests/test_sandbox_isolation.py::test_stage_change_keeps_triage`, T030) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | ĐẠT | Không có tác dụng phụ ra ngoài; thao tác ghi danh sách dùng mã xem trước làm khóa chống ghi lệch, mã cũ trả 409 (`backend/tests/test_sandbox_watch.py::test_stale_token_409`, T035) |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | `SANDBOX:WATCH_CREATED`, `SANDBOX:WATCH_REPLACED`, `SANDBOX:WATCH_CLEARED`, `SANDBOX:WATCH_EXPIRED` mỗi việc một bản ghi, không có tọa độ, tên, số điện thoại (data-model.md mục 5; `backend/tests/test_sandbox_watch.py::test_episode_close_expires_watch`, T037) |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Dữ liệu sa bàn đọc từ máy, không URL ngoài (`web/e2e/sandbox-offline.spec.ts`, T045); mọi số có nhãn "mô phỏng ước tính", nguồn, độ phân giải, khoảng sai số (`web/e2e/sandbox.spec.ts`, T031); mọi ngưỡng có [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Không gọi API ngoài; thẻ nhà chỉ có mã hộ, thôn, cờ, trạng thái, lớp độ sâu (`web/e2e/sandbox.spec.ts`, T021); điểm `households` chỉ cho vai đã đăng nhập; nhật ký chỉ có mã hộ |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Bốn gói BSD-3-Clause, MIT, MIT-CMU (bảng trên); loại pysheds, RichDEM, TauDEM vì GPL (research.md R-11); FABDEM (phi thương mại) chỉ ở `eval/`; `tools/check_licenses.py` trong CI; script dựng từ chối giấy phép dữ liệu ngoài danh sách (`backend/tests/test_sandbox_build.py::test_build_refuses_unlisted_licence`, T005) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Mã, câu chữ và dữ liệu tổng hợp do đội viết; sa bàn không có trong công trình tham khảo; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T073) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/040-flood-sandbox-3d/tasks.md` phủ 35/35 AC; mỗi phase có "Kiểm thử" trước "Cài đặt" |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Nhãn, câu giới hạn, thông báo lỗi tiếng Việt có dấu; `aria-valuetext` đọc tiếng Việt (`web/e2e/sandbox-a11y.spec.ts`, T047); đầu vào là thao tác kéo thanh, không có văn bản thực địa |

**Kiểm lại sau Phase 1**: 10/12/2026 — giữ nguyên kết luận. Thiết kế cuối giữ ba điểm: một quy tắc tính duy nhất (HAND ≤ mực)
cho cả máy chủ và trình duyệt, kiểm bằng so giao diện với API (T020); danh sách theo dõi lưu mực tuyệt đối và phiên bản dữ liệu
nên tập hộ không trôi khi mực nền tính lại (T037); hàng rà soát xếp dòng mô phỏng sau dòng vùng ngập thật và độ phủ không đổi
(T038).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/040-flood-sandbox-3d/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-12, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, bảng Postgres, tệp dữ liệu, bản ghi nhật ký
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE và bảng kết quả đo
├── contracts/
│   ├── sandbox-api.md              # điểm HTTP, vai, mã lỗi
│   ├── sandbox-dataset.md          # sources.toml, manifest.json, bố cục tệp, mã kiểm
│   └── review-queue-extension.md   # nguồn "danh sách theo dõi mô phỏng" trong hàng rà soát của F38
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
data/sandbox/sources.toml                      # (mới) nguồn độ cao, giấy phép, câu ghi nguồn, danh sách giấy phép cho phép
data/sandbox/README.md                         # (mới) cách dựng, tải, ghi nguồn
data/tools/sandbox/fetch_dem.py                # (mới) tải ô GLO-30, kiểm mã kiểm
data/tools/sandbox/build.py                    # (mới) chuỗi dựng HAND, biểu đồ theo ô, manifest
data/tools/sandbox/tiles.py                    # (mới) ô Terrarium PNG, PMTiles, CHECKSUMS.txt
data/tools/sandbox/fetch.py                    # (mới) tải gói đã dựng về máy, kiểm mã kiểm
data/tools/sandbox/sources.py                  # (mới, GĐ2+) bộ nối nhiều nguồn độ cao
backend/src/cuunan/sandbox/__init__.py         # (mới)
backend/src/cuunan/sandbox/models.py           # (mới) hợp đồng
backend/src/cuunan/sandbox/dataset.py          # (mới) nạp dữ liệu, gán HAND cho hộ
backend/src/cuunan/sandbox/engine.py           # (mới) đường cong, số đếm, khoảng sai số
backend/src/cuunan/sandbox/baseline.py         # (mới) mực nền theo lớp vùng ngập
backend/src/cuunan/sandbox/watch.py            # (mới) danh sách theo dõi mô phỏng
backend/src/cuunan/sandbox/stage_source.py     # (mới, GĐ2+) nguồn mực nền và trạm đo mô phỏng
backend/src/cuunan/households/review.py        # hợp hai nguồn hàng rà soát (tệp của F38)
backend/src/cuunan/api/sandbox.py              # (mới) router /api/sandbox
infra/db/schema.sql                            # bảng sandbox_watch
web/src/app/(console)/sa-ban/page.tsx          # (mới) màn sa bàn, chế độ không bản đồ, bố cục màn hẹp
web/src/components/sandbox/                    # (mới) sandbox-map, stage-slider, houses-layer, numbers-panel, baseline-note,
                                               #       exaggeration-control, watch-dialog, render-mode, fps-probe
web/src/components/app-header.tsx              # lối vào "Sa bàn" theo vai
web/src/components/console/household-review.tsx  # nhãn dòng mô phỏng trong thẻ "Rà soát hộ" (giao diện của F12)
web/e2e/sandbox*.spec.ts                       # (mới) năm tệp kiểm thử đầu–cuối
```

**Quyết định cấu trúc**: tách script dựng khỏi máy chủ vì dựng HAND tốn RAM và chỉ chạy một lần; máy chủ chỉ đọc kết quả ánh xạ
bộ nhớ nên chạy được trên laptop demo và VPS 2 nhân. Gói `sandbox/` riêng để một người nhận trọn và để hàng rào nhập khẩu (T030)
kiểm được. Danh mục (`docs/FEATURES.md` mục 3) ghi phần tính ở `backend/src/cuunan/geo/` và dữ liệu độ cao ở `data/reference/`; plan
đổi sang `sandbox/` và `data/sandbox/` vì hai lý do trên và vì dữ liệu dựng không vào git; `geo/` vẫn giữ lớp vùng ngập. Chỗ chạm
tệp của tính năng khác (hàng rà soát của F38, thẻ "Rà soát hộ" của F12, thanh điều hướng) là điểm nối nhỏ có
việc riêng và ghi người phối hợp.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- R-01 Vùng ngập theo HAND ≤ mực; loại mô phỏng thủy lực và "san phẳng" theo độ cao tuyệt đối.
- R-02 Nguồn độ cao Copernicus GLO-30 ghim phiên bản; FABDEM chỉ ở `eval/`.
- R-03 Chuỗi dựng HAND bằng WhiteboxTools, chiếu UTM 49N, vùng đệm.
- R-04 Mực nền là mực khớp nhất (giao chia hợp) với lớp vùng ngập trong cửa sổ 2 km; dưới ngưỡng thì cảnh báo.
- R-05 Một thư viện bản đồ duy nhất; mặt nước bằng biểu thức trên nguồn HAND; phép thử T003 quyết phương án A hoặc B.
- R-06 Máy chủ là nguồn đúng, trình duyệt tra đường cong và tìm nhị phân; một quy tắc, kiểm bằng T020.
- R-07 Số nóc nhà khi chưa có sổ hộ ước tính theo ô 200 m của F38.
- R-08 Danh sách theo dõi lưu mực tuyệt đối, một bản hiệu lực mỗi xã, dòng mô phỏng sau dòng vùng ngập.
- R-09 Ba chế độ dựng hình, đề nghị chuyển 2D, thanh trượt theo mẫu ARIA, giảm chuyển động.
- R-10 Ngân sách: ô mức 8–12 PNG, ≤ 80 MB, lưới HAND ánh xạ bộ nhớ.
- R-11 Giấy phép công cụ và dữ liệu; loại công cụ GPL.
- R-12 Bộ nối nguồn độ cao và nguồn mực nền có bản giả lập (GĐ2+).
- Bốn câu hỏi chờ trả lời (giấy phép, sai số u, hai ngưỡng, ranh ngập thật), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F40 dùng (sổ hộ, trạng thái hộ, `ReviewRow` của F38, lớp vùng ngập của F22); bảy hợp
  đồng mới có validator; hai trường thêm vào `ReviewRow`; bảng `sandbox_watch`; tệp dữ liệu; bản ghi nhật ký `SANDBOX:*` (đề
  nghị chủ F02 thêm vào danh mục).
- **contracts/**: `sandbox-api.md` (điểm HTTP, vai, mã lỗi), `sandbox-dataset.md` (`sources.toml`, `manifest.json`, bố cục,
  mã kiểm, quy tắc tái lập), `review-queue-extension.md` (hợp hai nguồn, thứ tự, độ phủ, bốn kiểm thử).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F40 ở OFFLINE, dựng hoặc tải dữ liệu sa bàn, thử tay sa bàn và
  bảng kết quả đo cho laptop demo.
