# Kế hoạch triển khai (Implementation Plan): F22 — Lớp dự báo nguy cơ theo xã

**Nhánh**: `docs/speckit-specs` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/022-commune-risk-layer/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0003 (LLM không quyết ưu tiên), ADR-0006 (offline-first, dữ liệu mưa lưu sẵn trong `data/`), ADR-0007 (giấy phép, ghi công trên giao diện), ADR-0008 (nhật ký); `docs/DE-AN-SAN-PHAM.md` mục 5.1, 5.6; issue #13 mục 5, 6.1, 6.2, 8, 9

**Đối chiếu mã**: commit `f79e2cc` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec)

**Chủ spec**: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa

## Tóm tắt (Summary)

F22 thêm một lớp dữ liệu tham chiếu theo xã, đọc từ tệp lưu sẵn, theo đúng khuôn của lớp vùng ngập hiện có (bộ nạp
`FloodLayer.load` ở `backend/src/cuunan/geo/coords.py`, điểm đọc `/api/reference/flood-zones` ở
`backend/src/cuunan/api/main.py:129-135`, nguồn `flood` trên bản đồ ở `web/src/components/map/incident-map.tsx:156`).
Khác lớp vùng ngập ở hai điểm: tệp lớp phải qua hợp đồng có validator trước khi dùng (lớp vùng ngập hiện chỉ đọc
thẳng tệp), và lớp minh họa không bao giờ được đọc bởi `triage/`.

GĐ0 (trước 16:00 ngày 11/12, cắt được): hợp đồng `CommuneRiskSnapshot` và `CommuneRiskEntry`, tệp tĩnh
`data/reference/commune_risk_static.json` cho 11 xã của S1, bộ nạp có kiểm, điểm đọc `/api/reference/commune-risk`,
lớp dấu tâm xã dưới chấm sự vụ trên bản đồ, chú giải "minh họa", nút bật tắt, cửa sổ chi tiết dựng bằng DOM. Cổng phạm
vi: chỉ làm khi khối bản đồ GĐ0 của F12 đã xong (research R-01).

GĐ1: công cụ tính sẵn `data/tools/build_commune_risk.py` (thư viện chuẩn, không mạng) đọc bảng mưa của F10 và bảng phơi
nhiễm tổng hợp, ghi `data/reference/commune_risk_s1.json`; hàm `score_for()` ghép p, e với n đếm từ kho; bản ghi nạp lớp
trong nhật ký; `triage()` nhận điểm xã tùy chọn và đặt R = max(R theo xu hướng nước, điểm xã) khi lớp còn hạn; bước
`_retriage` truyền điểm vào và ghi nguồn của R; bản đồ hiện đủ thành phần, nhãn thời hạn, tô theo đa giác khi F08 có
ranh giới. Không có gói phụ thuộc mới.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`; công cụ `data/tools/` chỉ dùng thư viện chuẩn); TypeScript (`web/`, Next.js)

**Phụ thuộc chính (Primary Dependencies)**: Pydantic v2 (ba hợp đồng mới trong `backend/src/cuunan/domain/models.py`), FastAPI (điểm đọc `/api/reference/commune-risk`), MapLibre GL (một nguồn và hai lớp mới trên bản đồ bàn trực), `@tanstack/react-query` đã có ở `web/src/lib/api/queries.ts`; không thêm gói nào

**Lưu trữ (Storage)**: tệp trong `data/reference/` (đọc lúc khởi động bộ điều phối và mỗi lần gọi điểm đọc, như vùng ngập); bản ghi nạp lớp và bản ghi xếp mức trong nhật ký chuỗi băm `backend/src/cuunan/ledger/`; không thêm bảng CSDL ở GĐ0, GĐ1 (bảng `hazard_snapshot` ở `infra/db/schema.sql:74-84` để dành cho thí điểm)

**Kiểm thử (Testing)**: pytest, tệp mới `backend/tests/test_commune_risk.py` dùng fixture `center`, `client`, `clock`, `data_dir`, `settings` của `backend/tests/conftest.py`; Playwright, tệp mới `web/e2e/commune-risk.spec.ts` chặn mọi yêu cầu ra ngoài như `web/e2e/smoke.spec.ts` và đọc bản đồ qua móc kiểm thử của F12

**Nền tảng đích (Target Platform)**: laptop demo chạy OFFLINE (Windows hoặc Linux), trình duyệt Chromium cục bộ

**Loại dự án (Project Type)**: web (backend + web), cộng một công cụ dữ liệu chạy tay ở `data/tools/`

**Mục tiêu hiệu năng (Performance Goals)**: lớp hiện ≤ 3 giây sau khi bàn trực tải xong ở OFFLINE; tra điểm một xã khi chấm ≤ 1 ms trên laptop demo; công cụ tính sẵn chạy ≤ 10 giây cho một tỉnh [Mục tiêu]

**Ràng buộc (Constraints)**: không gọi mạng lúc chạy ở mọi chế độ; `triage/` không được import bộ nạp lớp minh họa; không đổi trọng số U, không thêm khóa tiêu chí; R chỉ nâng; cửa sổ chi tiết dựng bằng `textContent`, không dùng nhãn chữ trên bản đồ (bản đồ chưa có bộ glyph khi thiếu gói nền); số hiển thị dấu phẩy thập phân; không màu xanh lá, không chữ "an toàn"

**Quy mô/Phạm vi (Scale/Scope)**: 11 xã của S1 ở GĐ0; mọi xã của tỉnh hoạt động có trong bảng đơn vị hành chính ở GĐ1; 49 sự vụ của S1

### Mã hiện có liên quan

| Chỗ | Vai trò với F22 |
|---|---|
| `backend/src/cuunan/triage/scoring.py:39` | Trọng số R = 0,15, giữ nguyên; trần ảnh hưởng của lớp lên U là 15 điểm |
| `backend/src/cuunan/triage/scoring.py:150-152` | `_worsening()` lấy R theo xu hướng nước; chú thích ghi "GĐ1: thay bằng CommuneRiskScore". F22 chọn max thay vì thay hẳn (research R-02) |
| `backend/src/cuunan/triage/scoring.py:167-176`, `:192-271` | `criteria()` và `triage()`; thêm tham số tùy chọn `commune_risk` (GĐ1) |
| `backend/src/cuunan/service/center.py:125-159` | Khởi tạo bộ điều phối; đã nạp vùng ngập ở dòng 141, nạp lớp nguy cơ cạnh đó |
| `backend/src/cuunan/service/center.py:322-366` | `_retriage()`: chỗ truyền điểm xã vào `triage()` và ghi nguồn R vào bản ghi `TRIAGE`. Lỗi tự hạ P1 ở đây do F01 sửa (T020–T023 của `specs/001-domain-state-machine/tasks.md`) |
| `backend/src/cuunan/reports/sitrep.py:16-22` | Định nghĩa "đang mở" dùng lại cho n |
| `backend/src/cuunan/api/main.py:129-135` | Khuôn điểm đọc dữ liệu tham chiếu |
| `backend/src/cuunan/dispatch/solver.py:46-48` | Ưu tiên P2 theo U tới 99; F14 sửa (T009 của `specs/014-dispatch-proposal/tasks.md`). Lớp nâng U của P2 nên làm lỗi này nặng hơn nếu F14 chưa gộp |
| `backend/src/cuunan/config.py` | `mode`, `data_dir`, `operating_provinces`; thêm `commune_risk_file`, `commune_risk_in_triage` (GĐ1) |
| `backend/src/cuunan/geo/admin.py:103-192` | `AdminResolver` dựng danh bạ địa danh của tỉnh hoạt động (`_build_gazetteer`); bộ nạp lớp kiểm mã xã theo danh bạ này, cần thêm một hàm đọc công khai thay vì đọc `_places` |
| `data/reference/admin_aliases.csv` | `ward_code`, `new_lat`, `new_lon`, `old_ward`, `old_district` cho 11 xã của S1 |
| `web/src/components/map/incident-map.tsx:144-220`, `:431-469` | Nguồn và lớp hiện có; chú giải. Lớp mới chèn trước lớp sự vụ đầu tiên (hiện là `inc-points` ở dòng 213-226; sau khi F12 thêm gom cụm và vòng bất định thì trước các lớp đó) |
| `web/src/lib/api/queries.ts:139-146`, `web/src/components/console/desk-view.tsx:18`, `:117` | Khuôn `useFloodZones()` và chỗ truyền lớp vào bản đồ |

### Phụ thuộc mới và giấy phép (CC-09)

| Thành phần | Loại | Giấy phép (SPDX) | Ghi chú |
|---|---|---|---|
| Không có gói mới ở `backend/` hay `web/` | — | — | Công cụ `data/tools/build_commune_risk.py` chỉ dùng thư viện chuẩn |
| `data/reference/commune_risk_static.json` (GĐ0) | Dữ liệu tổng hợp do đội tạo | CC-BY-4.0 (dữ liệu của dự án) | Ghi "tổng hợp, minh họa" trong tệp và trên giao diện |
| `data/reference/commune_exposure_s1.csv` (GĐ1) | Dữ liệu tổng hợp do đội tạo | CC-BY-4.0 | Ghi "tổng hợp" cho tới khi có dữ liệu thật |
| `data/reference/rainfall_s1.json` (F10, GĐ1) | Mưa theo xã lưu sẵn, nguồn ứng viên Open-Meteo | CC-BY-4.0, bắt buộc ghi công trên giao diện (ADR-0007) | F10 kiểm điều khoản; F22 chép câu ghi công vào lớp (T011) |
| `data/reference/communes.geojson` (F08, GĐ1) | Ranh giới xã | Theo research R-06 của F08 (issue #13 mục 9 nêu đa giác xã HDX COD-AB, CC BY-IGO; F08 chốt) | F22 chỉ đọc |
| Google Flood Forecasting | Không dùng trừ khi Vai A quyết | CC-BY-4.0, có danh sách chờ | Câu hỏi mở |
| Copernicus GFM, EMSR848 | Chỉ đối chứng, không làm đầu vào p | Điều khoản Copernicus, phải ghi công | GFM có sau khoảng 8 giờ nên không dùng kích hoạt |

Tích hợp địa chỉ trực tuyến (Goong) đang làm — nhánh `feat/goong-geo`; F22 không dùng và không lặp lại phần đó. Lớp chỉ
khóa bằng mã xã mới đã có sau bước chuẩn hóa của F08.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | F22 không có hành động có hậu quả (bảng ở spec). Kiểm thử `backend/tests/test_commune_risk.py::test_risk_change_triggers_no_action` (T017) đếm đề nghị hành động, kế hoạch điều động, tin gửi đi trước và sau khi đổi lớp. Giao đội vẫn cần người: `backend/tests/policy/test_pol_004_dispatch_approval.py::test_system_cannot_assign`. Phần nâng U chỉ bật khi bộ giải đã chia tầng P1 của F14; chưa gộp thì cờ `commune_risk_in_triage` để tắt (T019) |
| CC-02 | II | Mọi bàn giao là hợp đồng Pydantic có validator ngữ nghĩa? | ĐẠT | `CommuneRiskSnapshot`, `CommuneRiskEntry`, `CommuneRiskScore` (mới) trong `backend/src/cuunan/domain/models.py`, chi tiết ở `data-model.md`; kiểm thử `backend/tests/test_commune_risk.py::test_snapshot_rejects_score_outside_unit_interval`, `test_snapshot_rejects_commune_outside_province`, `test_snapshot_requires_version_and_data_time` (T002) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F22 không thêm chuyển trạng thái, không gọi `transition()`; luồng chấm sẵn có giữ nguyên. Khóa bằng `backend/tests/test_center_flow.py::test_ledger_has_one_entry_per_transition` và `backend/tests/test_commune_risk.py::test_static_layer_never_touches_triage` (T004) |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM không quyết? | ĐẠT | Không có LLM trong F22. R tính bằng công thức (`backend/tests/test_commune_risk.py::test_worsening_is_max_of_trend_and_commune_score`, T016); P1 chỉ từ luật tính mạng (`backend/tests/test_triage.py::test_life_rules_set_p1_floor`); P1 đi trước P2 được nâng (`backend/tests/test_commune_risk.py::test_risk_boost_never_lets_p2_outrank_p1`, T017) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | KHÔNG ÁP DỤNG | F22 không tạo tác dụng phụ ra ngoài và không sinh `ProposedAction`: chỉ hiển thị và đổi một tiêu chí nội bộ. Cảnh báo, bố trí đội trước theo điểm xã nằm ngoài phạm vi và thuộc F17, F14 |
| CC-06 | VI | Mọi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Một bản ghi `RISK_SNAPSHOT_LOADED` mỗi lần nạp lớp đã tính; bản ghi `TRIAGE` thêm trường, không thêm bản ghi. Kiểm thử `backend/tests/test_commune_risk.py::test_snapshot_load_writes_one_ledger_entry` (T010), `test_triage_ledger_records_risk_source` (T017); chuỗi băm `backend/tests/test_ledger.py::test_chain_links_and_verifies` |
| CC-07 | VII | Chạy được OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có `[Mục tiêu]`? | ĐẠT | Lớp chỉ đọc tệp ở mọi chế độ; `web/e2e/commune-risk.spec.ts` (T005, T021) chặn mạng ngoài và kiểm nhãn `cached`; `backend/tests/test_commune_risk.py::test_online_mode_reads_cached_file_only` (T022). Ngưỡng, bậc hiển thị, thời gian đều gắn [Mục tiêu] |
| CC-08 | VIII | Không có dữ liệu cá nhân thô đi ra API nước ngoài hay vào nhật ký? | ĐẠT | Lớp chỉ có mã xã, tâm xã công khai và số; bản ghi `TRIAGE` thêm mã lớp, điểm, nguồn R. `backend/tests/test_commune_risk.py::test_triage_ledger_records_risk_source` khẳng định dữ liệu kèm không có `contact_ref` hay văn bản tin. Công cụ tính sẵn chạy ngoại tuyến (`data/tools/build_commune_risk.py`) |
| CC-09 | IX | Không phụ thuộc mới nào thuộc nhóm giấy phép bị cấm? | ĐẠT | Không có gói mới; dữ liệu mới là CC-BY-4.0 hoặc tổng hợp (bảng ở trên). Bộ kiểm `tools/check_licenses.py`, `backend/tests/test_check_licenses.py::test_classify`; câu ghi công nguồn mưa hiện trên cửa sổ chi tiết (AC-F22-19) |
| CC-10 | X | Không dùng mã, dữ liệu hay thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Không dùng thuật ngữ hay dữ liệu của công trình tham khảo; dòng khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T026 cho GĐ0, T028 cho GĐ1) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `tasks.md`; mỗi phase có "Kiểm thử (viết trước)" trước "Cài đặt"; tệp `backend/tests/test_commune_risk.py`, `web/e2e/commune-risk.spec.ts` |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | AC-F22-15 dùng tin không dấu với tên huyện cũ; kiểm thử `backend/tests/test_commune_risk.py::test_field_text_without_diacritics_gets_same_boost` (T017), dựa trên `backend/tests/test_geo.py::test_bare_old_commune_names`. Chuỗi giao diện mới nằm trong `web/src/lib/vocab.ts` |

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/022-commune-risk-layer/
├── spec.md
├── plan.md                  # tệp này
├── research.md              # Phase 0: R-01 … R-12
├── data-model.md            # Phase 1: hợp đồng, tệp lớp, bản ghi nhật ký
├── quickstart.md            # Phase 1: lệnh chạy và kiểm tay
├── contracts/
│   ├── commune-risk-api.md       # điểm đọc GET /api/reference/commune-risk
│   └── commune-risk-function.md  # score_for(), móc vào triage(), bản ghi nhật ký
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/
├── domain/models.py              # sửa: CommuneRiskSnapshot, CommuneRiskEntry (GĐ0); CommuneRiskScore (GĐ1)
├── geo/risk_layer.py             # mới (GĐ0): đọc tệp lớp, kiểm qua hợp đồng, trả lớp hoặc lý do từ chối
├── triage/commune_risk.py        # mới (GĐ1): score_for(), đếm n, kiểm khoảng hiệu lực
├── triage/scoring.py             # sửa (GĐ1): tham số commune_risk tùy chọn, R = max, câu lý do
├── service/center.py             # sửa: nạp lớp lúc khởi tạo; GĐ1 bản ghi RISK_SNAPSHOT_LOADED, truyền điểm trong _retriage
├── api/main.py                   # sửa: GET /api/reference/commune-risk
└── config.py                     # sửa (GĐ1): commune_risk_file, commune_risk_in_triage
backend/tests/test_commune_risk.py  # mới
data/reference/commune_risk_static.json   # mới (GĐ0)
data/reference/commune_exposure_s1.csv    # mới (GĐ1)
data/reference/commune_risk_s1.json       # mới (GĐ1, sinh bởi công cụ)
data/tools/build_commune_risk.py          # mới (GĐ1)
web/src/components/map/risk-layer.ts      # mới: nguồn, lớp, cửa sổ chi tiết dựng DOM
web/src/components/map/incident-map.tsx   # sửa: gắn lớp trước lớp incidents, chú giải, nút bật tắt
web/src/components/console/desk-view.tsx  # sửa: truyền lớp vào bản đồ, dòng báo lỗi lớp
web/src/lib/api/queries.ts                # sửa: useCommuneRisk()
web/src/lib/api/types.ts                  # sửa: kiểu viết tay của điểm đọc, theo khuôn FloodZoneProps (GeoJSON thô, không có trong OpenAPI)
web/src/lib/vocab.ts                      # sửa: chuỗi tiếng Việt của lớp
web/e2e/commune-risk.spec.ts              # mới
```

**Quyết định cấu trúc**: bộ nạp lớp nằm ở `geo/` cạnh lớp vùng ngập vì cả hai là dữ liệu tham chiếu theo không gian;
phần tính điểm dùng cho chấm nằm ở `triage/` vì chỉ `triage()` đọc nó. Như vậy GĐ0 không chạm `triage/`, và kiểm thử
`test_static_layer_never_touches_triage` có thể khẳng định điều đó bằng cách so kết quả phát lại.

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

Ghi chú cỡ: tổng ước lượng ở `tasks.md` khoảng 39 giờ (10,5 giờ GĐ0, 28,5 giờ GĐ1), lớn hơn cỡ M (2–3 ngày-người) của
`docs/FEATURES.md`. Phần vượt chủ yếu là kiểm thử viết trước và lớp đa giác. Nếu thiếu người ở GĐ1, cắt T024, T025 (giữ
lớp tâm xã) trước, rồi T020 (đo trước và sau) cuối cùng.

## Phase 0: Nghiên cứu (research.md)

Mười hai quyết định, mỗi quyết định có phương án bị loại và lý do:

- R-01 Phạm vi GĐ0 và điều kiện cắt (cổng theo khối bản đồ của F12, giờ quyết 12:00 ngày 11/12).
- R-02 Cách điểm xã vào R: max, không thay hẳn, không cộng.
- R-03 Điểm vượt 1: cắt ở 1, giữ giá trị thô và thành phần.
- R-04 Nguồn p và kiểu p (tập dự báo hay xấp xỉ theo đường dốc).
- R-05 Mức phơi nhiễm e ở GĐ1.
- R-06 Định nghĩa n.
- R-07 Khoảng hiệu lực và đồng hồ.
- R-08 Không chấm lại hàng loạt khi nạp lớp.
- R-09 Giấy phép và ghi công dữ liệu.
- R-10 Bậc hiển thị, màu, vị trí lớp.
- R-11 Quan hệ với F08, F10, F11, F12, F14, F38.
- R-12 Đo trước và sau trên S1.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- `data-model.md`: ba hợp đồng mới, định dạng hai tệp lớp, bảng phơi nhiễm, bản ghi `RISK_SNAPSHOT_LOADED`, trường thêm
  vào bản ghi `TRIAGE`.
- `contracts/commune-risk-api.md`: điểm đọc `GET /api/reference/commune-risk`, mã trả về, trường hợp lớp bị từ chối.
- `contracts/commune-risk-function.md`: `load_risk_layer()`, `score_for()`, móc `triage(..., commune_risk=…)`, bất biến của
  hàm và cách kiểm.
- `quickstart.md`: lệnh ở `AGENTS.md` mục 8 để chạy kiểm thử, phát lại OFFLINE, mở bàn trực và kiểm tay.

Kiểm lại cổng sau Phase 1: không đổi kết luận. CC-01 và CC-04 phụ thuộc phần chia tầng P1 của F14 cho story 3; điều kiện
đã ghi vào T019 (cờ cấu hình tắt khi F14 chưa gộp).
