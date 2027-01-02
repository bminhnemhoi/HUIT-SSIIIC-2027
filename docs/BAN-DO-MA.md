# Bản đồ mã nguồn

Trang này trả lời hai câu: *một tin đi qua những tệp nào* và *muốn sửa một thứ thì mở tệp nào*. Kiến trúc và lý do thiết kế ở
[`kien-truc/README.md`](kien-truc/README.md). Đường dẫn trong trang được `backend/tests/test_code_map.py` kiểm: đổi tên hay thêm gói mà
quên sửa trang này thì kiểm thử đỏ.

## 1. Đường đi của một tin

| Bước | Tệp chính | Việc nó làm |
|---|---|---|
| 1. Nhận | `backend/src/cuunan/api/main.py`, `backend/src/cuunan/intake/channels/base.py` | Nhận tin từ web và các kênh, trả mã phiếu ngay, chưa đợi xử lý |
| 2. Tách dữ liệu cá nhân | `backend/src/cuunan/nlp/normalize.py`, `backend/src/cuunan/store/vault.py` | Số điện thoại đi vào kho riêng, phần còn lại chỉ thấy chữ đã che |
| 3. Đọc tin | `backend/src/cuunan/extraction/service.py`, `backend/src/cuunan/extraction/rules.py` | Quy tắc luôn chạy; mô hình cục bộ chạy thêm khi được bật, kết quả phải qua kiểm tra kiểu |
| 4. Định vị | `backend/src/cuunan/geo/locate.py`, `backend/src/cuunan/geo/admin.py` | Tên xã cũ ra xã mới, tọa độ kèm bán kính sai số |
| 5. Gộp trùng | `backend/src/cuunan/fusion/dedup.py` | Nhiều tin về một hộ thành một sự vụ; không chắc thì gắn cờ, không tự gộp |
| 6. Bằng chứng | `backend/src/cuunan/fusion/evidence.py` | Sổ bằng chứng và độ tin cậy |
| 7. Xếp mức | `backend/src/cuunan/triage/scoring.py` | Dấu hiệu nguy hiểm tính mạng thì P1; còn lại chấm điểm; không đủ căn cứ thì chờ người |
| 8. Đề xuất đội | `backend/src/cuunan/dispatch/solver.py`, `backend/src/cuunan/dispatch/arrival.py` | Bộ giải chọn đội, P1 trước, rồi rút ngắn giờ tới nơi |
| 9. Cổng chính sách | `backend/src/cuunan/policy/engine.py` | Mọi việc sắp ra ngoài phải qua luật POL-xxx: cho phép, chặn, hoặc hỏi người |
| 10. Người duyệt | `web/src/components/console/dispatch-view.tsx` | Chỉ huy duyệt, đổi đội hay bỏ từng lệnh |
| 11. Đội và người dân | `backend/src/cuunan/cards/builder.py`, `backend/src/cuunan/comms/templates.py` | Thẻ nhiệm vụ cho đội; tin cho người dân lấy từ bộ mẫu đã duyệt |
| 12. Báo cáo | `backend/src/cuunan/reports/service.py`, `backend/src/cuunan/reports/cap.py` | Báo cáo nhanh và bản tin CAP 1.2, chỉ xuất sau khi chỉ huy duyệt |

Hai tệp nối tất cả các bước:

- `backend/src/cuunan/graph/pipelines.py`: ba đồ thị LangGraph (tiếp nhận, duyệt, điều động) và các điểm dừng chờ người.
- `backend/src/cuunan/service/center.py`: lớp `CommandCenter`, nơi duy nhất giữ khóa, gọi từng bước và ghi kho. Tệp này dài khoảng 7.000
  dòng. Tìm theo tên hàm: `ingest` (nhận tin), `step_extract`, `step_fuse`, `step_triage`, `step_propose` (thân các nút đồ thị),
  `propose_dispatch`, `decide_plan` (điều động), `review`, `set_priority`, `split_report`, `merge_incidents` (việc của người trực), `tick`
  (việc định kỳ).

Mọi lần đổi trạng thái đi qua `backend/src/cuunan/domain/state_machine.py`, và để lại một dòng trong
`backend/src/cuunan/ledger/ledger.py`.

## 2. Muốn sửa gì thì mở đâu

| Việc | Tệp | Kiểm thử chạy lại |
|---|---|---|
| Thêm cách nói của một tình huống nguy hiểm | `backend/src/cuunan/extraction/rules.py` và các tệp dấu hiệu cạnh nó (`medical.py`, `medicine.py` cho chuyện hết thuốc, `scenes.py`, `in_danger.py`, `landslide_signs.py`) | `backend/tests/test_eval_cases.py`, rồi `eval/emergency_reading.py` |
| Đổi trọng số hay ngưỡng xếp mức | `backend/src/cuunan/triage/scoring.py`, `backend/src/cuunan/config.py` | `backend/tests/test_triage.py`, `backend/tests/test_replay.py` |
| Thêm từ viết tắt, teencode | `backend/src/cuunan/nlp/normalize.py`, `backend/src/cuunan/extraction/casual_typing.py` | `backend/tests/test_normalize.py`, `eval/robustness.py` |
| Thêm thói quen nhắn tin không đổi nghĩa (dấu ngắt, lời chào, trật tự từ) | `backend/src/cuunan/extraction/chat_layout.py`, `backend/src/cuunan/extraction/word_order.py` | `backend/tests/test_same_meaning.py`, `backend/tests/test_word_order.py`, `eval/robustness.py --habits` |
| Sửa cách gộp trùng | `backend/src/cuunan/fusion/dedup.py` | `backend/tests/test_dedup.py`, `eval/household_pairs.py` |
| Thêm tên thôn, tên xã cũ | `data/reference/thon.csv`, `data/reference/admin_aliases.csv` | `backend/tests/test_geo.py` |
| Sửa câu gửi người dân | `data/reference/mau-tin-nguoi-dan.toml` (cần trưởng nhóm duyệt) | `backend/tests/test_templates.py` |
| Thêm một luật chặn | `backend/src/cuunan/policy/rules/`, ghi mã vào `docs/POLICY.md` | `backend/tests/policy/` |
| Thêm trạng thái hay đường chuyển | `backend/src/cuunan/domain/state_machine.py`, `docs/kien-truc/README.md` mục 5 | `backend/tests/test_state_machine.py`, `backend/tests/test_architecture_doc.py` |
| Thêm một trường vào hợp đồng dữ liệu | `backend/src/cuunan/domain/models.py`, bảng ở `docs/minh-bach/dpia.md` | `backend/tests/test_transparency_pack.py` |
| Thêm một điểm API | `backend/src/cuunan/api/main.py` hoặc một tệp `routes_*.py`, quyền ở `backend/src/cuunan/auth/permissions.py` | `backend/tests/test_rbac_routes.py` |
| Sửa nhãn tiếng Việt trên màn hình | `web/src/lib/vocab.ts` | `npm test` trong `web/` |
| Sửa màu, cỡ chữ | `web/src/design/tokens.json`, đọc `DESIGN.md` trước | `node web/scripts/check-design.mjs` |

Sau khi đổi quy tắc đọc tin hay xếp mức: tăng `RULESET_VERSION`, chạy lại `cuunan-replay` cho S1 và S3, ghi số vào bảng của spec. Không mở
các tệp giữ riêng (`eval/cases/giu-rieng-*`, nhãn của S2 và S4).

## 3. Máy chủ: `backend/src/cuunan/`

| Gói | Trách nhiệm |
|---|---|
| `api/` | Các điểm API và luồng sự kiện SSE |
| `auth/` | Vai, quyền, phiên đăng nhập, phạm vi theo xã |
| `cards/` | Thẻ nhiệm vụ của đội và kênh gửi thẻ |
| `checkin/` | Đợt điểm danh an toàn: hỏi hàng loạt hộ, đếm ai đã trả lời |
| `comms/` | Mẫu tin cho người dân, hàng đợi gửi, nhịp gửi, đọc câu trả lời ngắn |
| `dispatch/` | Bộ giải phân công, giờ tới nơi, tránh vùng ngập, thẻ chuyển giao, lời diễn giải |
| `domain/` | Từ vựng, hợp đồng dữ liệu, máy trạng thái và bất biến I1–I7 |
| `drills/` | Báo cáo sau diễn tập, tính từ nhật ký |
| `extraction/` | Đọc tin bằng quy tắc, mô hình ngôn ngữ, giọng nói, ảnh; người đọc thứ hai |
| `fusion/` | Gộp trùng, sổ bằng chứng, độ tin cậy, đối chiếu ảnh |
| `geo/` | Địa chỉ cũ sang mới, thôn, tọa độ, Plus Code, vùng nên tìm, dịch vụ bản đồ tùy chọn |
| `graph/` | Ba đồ thị LangGraph và các điểm chờ người |
| `hazard/` | Lớp mưa, bão, ngập, sông trên bản đồ; chỉ để xem, không đổi mức |
| `intake/` | Bộ nối kênh (SMS, Telegram, Zalo và các bản giả lập), hàng đợi tiếp nhận |
| `interop/` | Chuyển việc an ninh sang bàn 113 mô phỏng |
| `ledger/` | Nhật ký chuỗi băm, che chữ tự do, kiểm toán |
| `modes/` | Chế độ mất mạng, có mạng, và bộ theo dõi kết nối |
| `nlp/` | Chuẩn hóa tiếng Việt, tên thôn, số đọc bằng lời |
| `obs/` | Vết xử lý và chi phí mô hình, mặc định tắt |
| `ops/` | Đặt lại phiên demo, xóa dữ liệu hết hạn |
| `policy/` | Cổng chính sách và từng luật POL-xxx |
| `province/` | Bảng đếm theo xã cho cấp tỉnh, chỉ đọc |
| `replay/` | Phát lại kịch bản, tính chỉ số, chạy 72 giờ tăng tốc |
| `reports/` | Báo cáo nhanh và CAP 1.2 |
| `sandbox/` | Sa bàn nước dâng: đọc gói HAND, đếm hộ ngập ở một mực giả định, danh sách theo dõi mô phỏng |
| `service/` | `CommandCenter` và các dịch vụ quanh nó: hộ dân, ảnh, giọng nói, thu hồi lệnh, đội im lặng, thời hạn lưu |
| `store/` | Kho trong bộ nhớ, SQLite, Postgres thí điểm, kho dữ liệu cá nhân |
| `triage/` | Luật tính mạng, điểm đa tiêu chí, ngưỡng chuyển người |

`backend/src/cuunan/config.py` giữ mọi cấu hình, tiền tố `CUUNAN_`; giải thích ở `backend/env.example`.

## 4. Giao diện: `web/src/`

| Màn | Đường dẫn | Thành phần |
|---|---|---|
| Bàn trực | `/` | `web/src/components/console/desk-view.tsx`, `queue.tsx`, `incident-detail.tsx`, `incident-actions.tsx` |
| Điều động | `/dieu-dong` | `web/src/components/console/dispatch-view.tsx` |
| Đội | `/doi` | `web/src/components/console/field-view.tsx` |
| Báo cáo, nhật ký, hộp thư | `/bao-cao` | `web/src/components/console/reports-view.tsx` |
| Diễn tập | `/dien-tap` | `web/src/components/console/replay-view.tsx` |
| Tổng quan tỉnh | `/tinh` | `web/src/components/atlas/province-view.tsx` |
| Toàn cảnh 3D | `/toan-canh`, `/toan-canh/ca-nuoc` | `web/src/components/province3d/province-3d-view.tsx`, `web/src/components/nation3d/nation-view.tsx` |
| Sa bàn nước dâng | `/sa-ban` | `web/src/components/sandbox/sandbox-view.tsx`; phép tính ở `web/src/lib/sandbox.ts` |
| Bản đồ cả nước | `/ca-nuoc` | `web/src/components/vnmap/national-map.tsx` |
| Sa bàn 3D | `/sa-ban-3d` | `web/src/components/map3d/sa-ban-3d.tsx` |
| Điểm danh an toàn | `/diem-danh` | `web/src/components/console/checkin-view.tsx` |
| Bàn 113 mô phỏng | `/ban-113` | `web/src/components/console/desk-113-view.tsx` |
| Phản ánh về dữ liệu cá nhân | `/phan-anh` | `web/src/components/console/data-requests-view.tsx` |
| Đăng nhập | `/dang-nhap` | `web/src/components/auth/login-form.tsx` |
| Người dân | `/gui-yeu-cau` | `web/src/components/citizen-portal.tsx` |

Chỗ dùng chung: `web/src/lib/api/queries.ts` (gọi API), `web/src/lib/api/schema.d.ts` (kiểu sinh từ máy chủ, không sửa tay),
`web/src/lib/events.tsx` (luồng sự kiện), `web/src/lib/vocab.ts` (từ vựng), `web/src/components/map/incident-map.tsx` (bản đồ bàn trực),
`web/src/components/shell/console-shell.tsx` (khung trang).

## 5. Dữ liệu, đánh giá, công cụ

- `data/scenarios/`: năm kịch bản tổng hợp. S1 và S5 để phát triển, S3 để hiệu chuẩn, S2 và S4 giữ riêng.
- `data/reference/`: danh bạ xã, thôn, đội, lớp ngập vệ tinh Copernicus của S1, vùng ngập minh họa, mẫu tin. `data/tools/`: công cụ sinh ra
  chúng, ví dụ `build_flood_layer.py` (lớp ngập) và `cache_rainfall.py` (lượng mưa lưu sẵn).
- `data/sandbox/`: mô tả nguồn và mã băm của gói địa hình sa bàn; `data/tools/sandbox/` tải và dựng gói đó.
- `eval/PROTOCOL.md`: cách đo chính thức. `eval/FROZEN.md`: băm của các tập giữ riêng. `eval/measure_once.py`: lần đo duy nhất.
- `eval/human-baseline/HUONG-DAN.md`: cách tổ chức buổi đo người làm tay; `eval/human_baseline.py`: sinh trang ghi phiếu và so người với máy.
- `tools/check_specs.py`: kiểm đặc tả. `tools/verify_ledger.py`: kiểm nhật ký không cần mã sản phẩm. `tools/check_licenses.py`: chặn giấy phép
  không hợp lệ. `tools/demo_buoc.py`: diễn các bước chưa có nút trên màn hình. `tools/chung_ket.py`: kiểm laptop
  rồi bật máy chủ bằng đúng cấu hình Chung kết.
- `infra/`: Docker Compose, `infra/db/schema.sql`, gói chạy ngoại tuyến.

## 6. Kiểm thử

| Loại | Ở đâu | Chạy |
|---|---|---|
| Máy chủ | `backend/tests/`, tên tệp theo chủ đề | `uv run pytest -q tests/test_dedup.py` trong `backend/` |
| Hàm thuần của web | `web/test/` | `npm test` trong `web/` |
| Trình duyệt, máy chủ thật | `web/e2e/` | Chạy `cuunan-api` rồi `pnpm test:e2e` trong `web/` |
| Diễn tập trọn buổi Chung kết | `web/e2e/final-rehearsal.spec.ts` | Như trên |

Mỗi `specs/<tính năng>/spec.md` có bảng Hiện trạng: tiêu chí đã làm thì trỏ tới ca kiểm thử hoặc mã làm bằng chứng, chưa làm thì ghi "Chưa".
