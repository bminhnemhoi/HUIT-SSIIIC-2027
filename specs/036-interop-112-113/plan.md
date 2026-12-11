# Kế hoạch triển khai (Implementation Plan): F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

**Nhánh**: `spec/F36-interop-112-113` | **Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md)

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô

**Đầu vào**: `specs/036-interop-112-113/spec.md`; hiến pháp `.specify/memory/constitution.md`; ADR-0006 (offline-first), ADR-0007
(giấy phép); đề án `docs/DE-AN-SAN-PHAM.md` mô-đun M6, mục bối cảnh tổng đài 112 và 113 hợp nhất, lộ trình GĐ4; `docs/tong-the/01-tam-nhin.md`,
`docs/tong-the/02-kien-truc.md` mục 6.1, 8, `docs/tong-the/03-giao-dien.md` (màn S05, S09, S17, S18), `docs/tong-the/07-cau-hoi-mo.md` (Q5)
(PR #22); spec F10, F12, F14, F27 (PR #20), F05 (PR #23), F41 (PR #33), F33 (PR #37), F34 (PR #38), F35 (PR #39); spec F01, F02, F18
(PR #17, #18, #19), F03, F17, F19, F26 (PR #7, #9, #10, #11); đặc tả OASIS CAP 1.2, EDXL-DE 2.0, EDXL-SitRep 1.0

**Đối chiếu mã**: commit `dace1a6` ngày 10/12/2026 (số dòng ở các bảng vẫn ghim commit này; số dòng đã đối chiếu lại ở `756a361` ngày 11/12/2026 nằm ở ghi chú dưới bảng "Hiện trạng" của spec)

## Tóm tắt (Summary)

F36 thêm gói `backend/src/cuunan/interop/`. Ở đợt 1, ứng dụng cho đối tác là ứng dụng con của `cuunan-api` (mount `/interop/v1`, có bộ giới hạn
đồng thời riêng); chỉ tách thành tiến trình `cuunan-interop serve` khi đã có kho bền dùng chung (research.md R-10). Bàn trực
không đổi cách làm việc: cán bộ vẫn gọi tổng đài, nút gọi luôn hiện; F36 chỉ thêm đường gửi có duyệt và đường nhận có thỏa thuận. Có năm
phần:

1. **Ký số và chuẩn trao đổi**: bản CAP đã duyệt của F17 được ký bằng chữ ký XML enveloped đúng mục 3.3.4.1 của CAP 1.2 (exc-c14n,
   SHA-256, khóa trong bộ khóa công bố); EDXL-SitRep 1.0 dựng từ đúng bảng số của bản đã duyệt; gói EDXL-DE 2.0 có trạng thái thống nhất
   và mã băm từng nội dung; mọi tệp qua kiểm lược đồ chính thức chép trong kho mã trước khi rời hệ thống; công cụ kiểm chạy không mạng.
2. **Giao diện cho đối tác**: ứng dụng con của `cuunan-api` ở đợt 1 (hướng A, research.md R-10), gốc `/interop/v1`; xác thực bằng lời khẳng định ký bằng khóa riêng của đối tác, mã truy
   cập ngắn hạn (đợt 1 là `Bearer` trên TLS, từ đợt 2 gắn khóa bằng DPoP); bộ chiếu dựng trả lời chỉ từ danh sách trường của thỏa thuận; thùng thẻ theo đối tác và phạm vi; sổ
   lời gọi chỉ ghi thêm, nối chuỗi bằng hàm băm của F02, neo vào nhật ký quyết định; đặc tả công bố khớp mã.
3. **Thẻ chuyển giao có duyệt**: hợp đồng trung lập `handoff/v1`; đồ thị `interop_handoff` dừng ở `interrupt()` chờ chỉ huy; luật gửi đối
   tác mới (POL-019); hộp thư đi ghi cùng giao dịch với bản duyệt, khóa chống trùng, lùi dần, chữ ký đường truyền; số liên lạc
   chỉ lấy lúc gửi và không nằm trong bản lưu, checkpoint hay nhật ký.
4. **Bộ nối kèm bản giả lập**: bốn bản giả lập (113, 112, VNDMS, trung tâm điều hành tỉnh) cài phía đối tác của hợp đồng, có chế độ lỗi;
   một bộ kiểm thử hợp đồng chạy với cả bản giả lập và bản thật ("bỏ qua" khi chưa có kết nối); nhãn "mô phỏng" và tiền tố `MP-`; bộ nối
   thật chỉ chạy khi đủ bốn điều kiện; biến cấu hình thật vào danh sách phòng diễn tập của F35 từ chối.
5. **Nguồn ngoài vào như tin khác**: dòng của tệp bản đồ tình nguyện và ca đối tác chuyển về thành tin gốc qua `accept()` của F05, đi qua
   gộp trùng, xếp mức và sàn P1; dòng bản đồ là nguồn gián tiếp trong điểm tin cậy của F10; hồ sơ đối tác gắn với thỏa thuận, kích hoạt
   bởi người thứ hai; mẫu thỏa thuận sinh bảng trường từ danh mục của mã. Máy chủ công cụ chỉ đọc cho tác tử của đối tác dựng ở GĐ2, bật ở
   GĐ4.

F36 không dùng mô hình ngôn ngữ, không thêm trạng thái sự vụ, không đổi cách xếp mức hay công thức tin cậy. Tổng: 151 việc, cả 151 ở GĐ2+,
khoảng 251,5 giờ; đợt 1 (GĐ2, mọi đối tác là bản giả lập, khóa thí điểm, một máy, mã `Bearer` trên TLS) 128 việc khoảng 211 giờ, ước lượng chưa
qua spike T006 và T151 (4–6 giờ ở đầu đợt, sau đó chốt lại giờ); đợt 2 (GĐ3–GĐ4, điều kiện "có đối tác thật": thỏa thuận, chứng thư số, ý kiến pháp lý
hay chuẩn kết nối của 113) 23 việc khoảng 40,5 giờ, gồm khoảng 24 giờ dời từ đợt 1: User Story 8 và 9, chữ ký thông điệp HTTP, DPoP, bản giả
lập 112, VNDMS và tỉnh, kéo bản đồ theo lịch, bảng Postgres. F36 có việc ở GĐ2 vì phần đợt 1 chạy trên bản giả lập, không cần chuẩn của 113 (tasks.md
"Lịch theo mốc"); dòng của F36 ở `docs/tong-the/07-cau-hoi-mo.md` đặt GĐ4, nhờ Minh sửa.

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: Python 3.12 (`backend/`); TypeScript với Next.js 16.5 (`web/`)

**Phụ thuộc chính (Primary Dependencies)**: FastAPI, Pydantic v2, `sse-starlette`, LangGraph đã có (`backend/pyproject.toml:8-19`); nhóm tùy
chọn mới `interop`: `signxml`, `lxml`, `xmlschema`, `PyJWT[crypto]` (bảng CC-09; `http-message-signatures` thêm ở đợt 2); `cryptography` chưa có trong `backend/uv.lock` ở `756a361` (F29, F34 chưa gộp) nên F36 tự khai báo cùng `cffi`, `pycparser`; GĐ4
thêm `mcp` trong nhóm riêng `interop-mcp`. Dùng lại: hàm chuẩn hóa và băm của F02, `PolicyEngine` của F18, checkpointer của F03, `accept()` và kho dữ liệu cá nhân của F05,
bảng quyền của F26, bản đã duyệt và dấu vết của F17, bản tổng quan của F33, `REAL_ADAPTER_VARS` của F35, `SimulatedLabel` của F41. `web/`
không thêm gói

**Lưu trữ (Storage)**: đợt 1 dùng chung kho sự vụ, nhật ký quyết định và luồng sự kiện trong tiến trình của `cuunan-api` (kho trong bộ nhớ ở
`756a361`), cộng SQLite trong thư mục trạng thái cho các bảng `interop_*` khi chạy trên laptop. Kho bền GĐ1 là Postgres (quyết định F03 của
chủ spec ngày 11/12, chờ Minh cập nhật ADR-0005); khi có, các bảng `interop_*` của data-model.md mục 4 nằm trong cùng cơ sở dữ liệu với bản
vận hành. `interop_call_log` chỉ thêm bằng trình kích hoạt. Hộp thư đi lấy dòng bằng `UPDATE … WHERE state='cho'` rồi kiểm số dòng bị đổi ở
kho trong bộ nhớ và SQLite, bằng `SKIP LOCKED` ở Postgres. Chỉ tách tiến trình khi đủ bốn điều kiện của research.md R-10. Không bảng nào có
cột số điện thoại. Khóa ký của đơn vị và khóa cấp mã nằm ở tệp ngoài kho mã (F27 đặt quyền)

**Kiểm thử (Testing)**: pytest trong `backend/tests/interop/`: `test_interop_models.py`, `test_fields.py`, `test_process_split.py`,
`test_schemas.py`, `test_interop_permissions.py`, `test_cap_signing.py`, `test_signing_keys.py`, `test_verify.py`, `test_edxl_sitrep.py`,
`test_edxl_de.py`, `test_packages.py`, `test_sends.py`, `test_partner_api.py`, `test_partner_auth.py`, `test_projection.py`, `test_field_scan.py`,
`test_ratelimit.py`, `test_calllog.py`, `test_openapi.py`, `test_revocation.py`, `test_partner_guide.py`, `test_handoff_flow.py`,
`test_handoff_contact.py`, `test_handoff_status.py`, `test_outbox.py`, `test_simulated_labels.py`, `test_real_adapter_guard.py`,
`test_sim113_flow.py`, `test_partner_registry.py`, `test_agreement_template.py`, `test_volunteer_import.py`, `test_volunteer_credibility.py`,
`test_volunteer_perf.py` (đánh dấu `slow`), `test_referrals.py`, `test_mcp.py`, `test_interop_postgres.py` (đánh dấu `postgres`),
`test_interop_perf.py`, `contract/test_partner_contract.py` (đều mới), cùng `conftest.py`, `partner_client.py`, `signing_cases.py`,
`edxl_cases.py`; `backend/tests/policy/test_pol_019_gui_doi_tac.py` (mới); Playwright `web/e2e/interop.spec.ts` (mới); hồi quy `test_api.py`,
`test_ledger.py`, `policy/test_*.py`, `test_center_flow.py`, `test_schema_sql.py`, `test_check_licenses.py`, kiểm thử của F05, F10, F17,
F26, F35 (`test_guard.py`), `web/e2e/smoke.spec.ts`. Mọi kiểm thử chặn socket ra ngoài, trừ bản giả lập trên `127.0.0.1`; khóa sinh mới mỗi
lần chạy. Không cần ca promptfoo mới: F36 không thêm lời nhắc hay đầu ra mô hình

**Nền tảng đích (Target Platform)**: máy chủ của tỉnh hay của đơn vị vận hành đặt tại Việt Nam, sau cổng vào do tỉnh dựng (F27);
ứng dụng đối tác chạy trong `cuunan-api` (đợt 1). Bản giả lập và công cụ kiểm chạy được trên laptop không Internet. Nút biên xã (F34) không
chạy `cuunan-interop`

**Loại dự án (Project Type)**: dịch vụ web: gói mới `backend/src/cuunan/interop/`, dòng lệnh `cuunan-interop`, luật chính sách mới, sửa nhỏ
ở mã của F01, F10, F12, F14, F17, F26, F27, F33, F35; màn quản trị "Đối tác liên thông", phần thêm trong thẻ chuyển giao, màn báo cáo, màn
tổng quan quốc gia; tài liệu cho đối tác trong `docs/lien-thong/`

**Mục tiêu hiệu năng (Performance Goals)**: ký một bản CAP ≤ 200 ms, kiểm lược đồ một gói ≤ 1 giây, chiếu 100 sự vụ ≤ 100 ms [Mục tiêu];
thẻ đã duyệt có mã tiếp nhận trong ≤ 10 giây ở p95 trên bản giả lập (SC-005) [Mục tiêu]; nhập 1.000 dòng bản đồ ≤ 5 phút (SC-006)
[Mục tiêu]; thu hồi có hiệu lực ≤ 60 giây (SC-007) [Mục tiêu]

**Ràng buộc (Constraints)**: mọi bản gửi là đề xuất qua luật và chỉ đi sau người duyệt (AG3); trạng thái đối tác và mức nguồn không đổi
trạng thái hay mức của sự vụ (AG4, AG5); chỉ trường của thỏa thuận, số liên lạc chỉ khi thỏa thuận và người duyệt cho phép, mọi đối tác
trong nước (AG6); ký số, kiểm, xuất tệp và bản giả lập chạy không mạng (AG7); nhãn "mô phỏng", khóa thí điểm luôn kèm trạng thái diễn
tập, EDXL ghi đúng là đặc tả ủy ban (AG8); không dùng mô hình ngôn ngữ (FR-026); không Redis (`AGENTS.md` mục 5)

**Quy mô/Phạm vi (Scale/Scope)**: một đơn vị vận hành với 1–20 đối tác [Mục tiêu]; vài nghìn lời gọi mỗi ngày mỗi đối tác; thẻ chuyển giao
vài chục mỗi đêm lũ; tệp bản đồ tới 10.000 dòng; bốn loại đối tác, ba loại khóa (thật, thí điểm, diễn tập)

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `backend/src/cuunan/reports/cap.py:31-91` | Dựng bản CAP 1.2 bằng thư viện chuẩn | Không có chữ ký; F36 ký đúng chuỗi byte bản CAP của bản đã duyệt (T033) |
| `backend/src/cuunan/reports/cap.py:38-42` | Trạng thái mặc định `Exercise` | Khóa không phải `that` thì giữ `Exercise`; gặp `Actual` thì từ chối, không sửa (T030, T033) |
| `backend/src/cuunan/reports/sitrep.py:19-51` | Bảng số của báo cáo tình hình | Nguồn duy nhất của EDXL-SitRep, qua `SitRep.numbers` của F17 (T047) |
| `backend/src/cuunan/api/main.py:50-55` | `app` FastAPI và đặc tả tự sinh cho giao diện nội bộ | Giao diện cho đối tác là ứng dụng riêng với đặc tả riêng (T017, T069) |
| `backend/src/cuunan/api/main.py:152-172` | Danh sách sự vụ trả mọi trường cho bàn trực | Đối tác không gọi điểm này; bộ chiếu riêng (T064) |
| `backend/src/cuunan/api/main.py:247-255,258-269` | Báo cáo nhanh, xuất CAP (ở `756a361` đã qua POL-006, chỉ `chi_huy`, có `REPORT:XUAT_CAP` kèm sha256) | F17 thêm bản duyệt và dấu vết; F36 gắn điểm ký và đóng gói ở `/api/interop/*` (T036, T050) |
| `backend/src/cuunan/api/deps.py:1,32` | Danh tính từ tiêu đề tự khai (demo GĐ0) | Không có chủ thể đối tác; F26 thêm, F36 dùng (T021) |
| `backend/src/cuunan/domain/enums.py:8,88,118` | `Channel`, `EvidenceType`, `ActorKind` {`human`, `system`, `model`} | Thêm `ban_do_tinh_nguyen`, `doi_tac`, `partner` (T020) |
| `backend/src/cuunan/domain/models.py:295-305` | `ProposedAction.action` | Thêm `GUI_DOI_TAC` với payload của research.md R-12 (T020) |
| `backend/src/cuunan/policy/engine.py:27,64` | `RULES`, `check()` | Đăng ký luật gửi đối tác (T081) |
| `backend/src/cuunan/policy/rules/pol_006_report_release.py:12-15` | POL-006 xuất báo cáo cho bên ngoài | Vẫn chạy trước khi ký và đóng gói (T033, T050) |
| `backend/src/cuunan/graph/pipelines.py:66,98,129` | Ba đồ thị với `InMemorySaver`, `interrupt()` | Đồ thị thứ tư `interop_handoff` cùng kiểu, checkpointer của F03 (T083) |
| `backend/src/cuunan/ledger/ledger.py:61,96` | `append`, `verify` | Sổ lời gọi dùng hàm chuẩn hóa và băm theo hợp đồng công khai của F02 (`specs/002-decision-ledger/contracts/ledger-canonical-form.md`), không gọi hàm riêng `_digest`; chuỗi riêng `interop`, neo vào nhật ký (T067) |
| `backend/src/cuunan/fusion/evidence.py:81-108` | Điểm tin cậy đếm nguồn độc lập theo số tin | Dòng bản đồ là nguồn gián tiếp, trọng số 0 (T119) |
| `backend/src/cuunan/service/center.py:203-240` | Cổng tiếp nhận nhận văn bản và kênh | F05 thay bằng `accept()`; dòng bản đồ và ca chuyển về đi qua đó (T121, T129) |
| `backend/src/cuunan/config.py:33,40` | `Settings`, `state_dir` | Thêm `CUUNAN_INTEROP_*`; khóa thí điểm và khóa cấp mã sinh trong thư mục trạng thái (T014, T032, T062) |
| `backend/pyproject.toml:21-26` | Nhóm tùy chọn `cloud`, điểm vào `cuunan-api`, `cuunan-replay` | Thêm nhóm `interop` và điểm vào `cuunan-interop` (T015, T016) |
| `infra/db/schema.sql:113-119` | Số liên lạc trong lược đồ riêng có mã hóa | Bộ nối lấy số từ đây lúc gửi; bảng `interop_*` không có cột số (T086, T134) |
| `infra/docker-compose.yml:30,43,52` | Ba profile `web`, `ollama`, `pilot` | Thêm profile `interop` (T136) |
| `web/src/components/console/reports-view.tsx:77-81,113` | Nút tải CAP 1.2 | Thêm "Tải CAP đã ký", "Tải gói EDXL", "Gửi cho đối tác" (T037, T051) |
| `web/src/components/console/dispatch-view.tsx` | Hàng đề xuất điều động chờ chỉ huy | Thẻ chuyển giao chờ duyệt hiện cạnh đây (T090) |
| `web/src/components/console/incident-detail.tsx` | Chi tiết sự vụ | F12 thêm `handoff-card.tsx` (T052 của F12); F36 thêm phần gửi điện tử (T089) |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép | Nơi dùng | Lý do |
|---|---|---|---|---|
| `signxml` | 5.4.0 | Apache-2.0 | nhóm tùy chọn `interop` | Chữ ký XML enveloped và kiểm đúng chuẩn (research.md R-02) |
| `lxml` | 6.2.1 | BSD-3-Clause | nhóm tùy chọn `interop` | Cây XML cho `signxml`, phân tích an toàn |
| `xmlschema` | 4.3.2 (kéo `elementpath` 5.1.4, MIT) | MIT | nhóm tùy chọn `interop` | Kiểm lược đồ CAP, EDXL lúc chạy, cùng thư viện F17 dùng trong kiểm thử (R-06) |
| `PyJWT[crypto]` | 2.15.1 | MIT | nhóm tùy chọn `interop` | Lời khẳng định, mã truy cập, bằng chứng DPoP (R-07); extra `crypto` cần để dùng EdDSA và ES256 |
| `cryptography` | theo `uv.lock` | Apache-2.0 OR BSD-3-Clause | nhóm tùy chọn `interop` | Thuật toán EdDSA, ES256, RSA cho `signxml` và `PyJWT`; chưa có trong `uv.lock` ở `756a361` |
| `cffi` | theo `uv.lock` | MIT | nhóm tùy chọn `interop` | Do `cryptography` kéo theo |
| `pycparser` | theo `uv.lock` | BSD-3-Clause | nhóm tùy chọn `interop` | Do `cffi` kéo theo |
| `http-message-signatures` | 3.1.0 (kéo `http-sf` 1.5.0, MIT) | Apache-2.0 | nhóm tùy chọn `interop`, thêm ở T085 (đợt 2) | Chữ ký đường truyền RFC 9421 (R-14) |
| `mcp` | 2.3.0 | MIT | nhóm tùy chọn riêng `interop-mcp`, đi cùng US9, GĐ4 | Máy chủ công cụ cho tác tử của đối tác (R-18); kéo thêm nhiều gói (httpx, starlette, uvicorn, jsonschema…), liệt kê kèm giấy phép ở T133 |

`signxml` kéo `certifi` (MPL-2.0), đã có trong `backend/uv.lock` qua `httpx`, nên bộ kiểm giấy phép không có cảnh báo mới. Lược đồ chính
thức của OASIS chép kèm thông báo bản quyền và `NOTICE.md` (R-06). Ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` ở T138; `tools/check_licenses.py`
kiểm ở T015 và T133.

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | ĐẠT | Thẻ chỉ đi sau chỉ huy duyệt và luật cho phép (`backend/tests/interop/test_handoff_flow.py::test_handoff_sent_only_after_approval_and_policy`, T072); gửi báo cáo cần duyệt (`backend/tests/interop/test_sends.py::test_report_send_needs_commander_approval`, T045); hồ sơ đối tác cần người thứ hai kích hoạt (`backend/tests/interop/test_partner_registry.py::test_second_person_activation_and_versioning`, T105) |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | ĐẠT | Hợp đồng mới `extra="forbid"` (`backend/tests/interop/test_interop_models.py::test_models_validate_agreement_fields`, T007); thân `handoff/v1` có lược đồ `additionalProperties: false` (T082); mọi tệp XML qua lược đồ chính thức trước khi rời hệ thống (`backend/tests/interop/test_packages.py::test_invalid_content_blocks_package`, T044); ca chuyển về có khóa lạ trả `FIELD_FORBIDDEN` (`backend/tests/interop/test_referrals.py::test_referral_rejections_and_p1_floor`, T127) |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | ĐẠT | F36 không thêm trạng thái sự vụ; tin ngoài vào qua `accept()` rồi máy trạng thái (T121, T129); trạng thái đối tác gửi về không gọi hàm chuyển của F01 (`backend/tests/interop/test_handoff_status.py::test_partner_status_shown_not_applied`, T076); vòng đời thẻ, hồ sơ, khóa có bảng chuyển riêng ở data-model.md mục 5 |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | ĐẠT | Đối tác không đặt được mức, trạng thái hay đội; sàn P1 chạy như mọi tin (T127); mức nguồn bản đồ không hạ ca P1 (`backend/tests/interop/test_volunteer_credibility.py::test_volunteer_row_indirect_source_not_lowering_p1`, T115); F36 không dùng mô hình ngôn ngữ (FR-026) |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | VI PHẠM | Thẻ chuyển giao đạt: POL-019 qua `backend/tests/policy/test_pol_019_gui_doi_tac.py::test_rule_rows_in_order` (T073); đồ thị `interop_handoff` dừng ở `interrupt()` trong nút riêng, chạy lại không gửi hai lần (`backend/tests/interop/test_handoff_flow.py::test_resume_after_interrupt_sends_once`, T083); hộp thư đi có khóa chống trùng (T077). Chưa đạt: việc gửi CAP, báo cáo, gói, bản tổng quan duyệt qua `POST /api/interop/sends/{id}/approve` rồi ghi thẳng hộp thư đi, chưa có `interrupt()` (`AGENTS.md` bất biến 3); ghi ở Complexity Tracking, chờ Vai A chọn |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | ĐẠT | Bản ghi `INTEROP:*` ở data-model.md mục 7 (T137); sổ lời gọi riêng nối chuỗi bằng hàm băm của F02, neo vào nhật ký quyết định (`backend/tests/interop/test_calllog.py::test_call_log_one_row_chain_anchor`, T058); mỗi lần từ chối chỉ một bản ghi: trượt xác thực, phạm vi, vùng thì `AUTH:TU_CHOI`, qua rồi bị luật chặn thì `POLICY:CHAN` (`backend/tests/interop/test_partner_api.py::test_one_ledger_record_per_denial`, T053); đợt 1 chỉ có một tiến trình ghi nên chuỗi không rẽ nhánh, tách tiến trình phải đủ bốn điều kiện của research.md R-10 |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | ĐẠT | Ký, kiểm, kiểm lược đồ chạy không mạng (`backend/tests/interop/test_verify.py::test_pilot_key_forces_exercise_offline_verify`, T030; `backend/tests/interop/test_schemas.py::test_schema_loader_offline`, T010); hộp thư đi giữ khi OFFLINE (`backend/tests/interop/test_outbox.py::test_outbox_holds_offline_and_orders_degraded`, T078); nhãn "mô phỏng" (`backend/tests/interop/test_simulated_labels.py::test_simulated_labels_and_prefix`, T093; `web/e2e/interop.spec.ts` ca "simulated band", T096); mọi ngưỡng gắn [Mục tiêu] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | ĐẠT | Chỉ trường của thỏa thuận (`backend/tests/interop/test_field_scan.py::test_no_field_outside_agreement_on_s1`, T056); số liên lạc không có trong bản lưu, checkpoint, nhật ký (`backend/tests/interop/test_handoff_contact.py::test_contact_only_with_agreement_and_flag`, T075); dòng bản đồ che số, tệp gốc không lưu (`backend/tests/interop/test_volunteer_import.py::test_volunteer_pii_masked_file_not_stored_batched`, T116); mọi đối tác là cơ quan trong nước, không gọi API nước ngoài |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | ĐẠT | Các gói ở bảng trên đều Apache-2.0, BSD-3-Clause hay MIT (`cryptography` Apache-2.0 OR BSD-3-Clause), trong nhóm tùy chọn `interop` hay `interop-mcp`; `test_check_licenses.py` xanh (T015, T133); lược đồ OASIS chép kèm thông báo bản quyền (T019) |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | ĐẠT | Công trình tham khảo không có liên thông chuẩn, ký số hay giao diện cho đối tác; hợp đồng `handoff/v1`, bảng ánh xạ EDXL và luật do đội viết theo đặc tả OASIS và RFC; khai báo ở `docs/KHAI-BAO-SU-DUNG-AI.md` (T138) |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | ĐẠT | Ma trận AC → kiểm thử trong `specs/036-interop-112-113/tasks.md` phủ 39/39 AC; mỗi phase có "Kiểm thử" trước "Cài đặt"; bộ ca chữ ký 34 bản (`backend/tests/interop/test_cap_signing.py::test_signed_cap_verifies_and_tamper_fails`, T026) |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | ĐẠT | Mọi lỗi cho đối tác có `title` tiếng Việt có dấu (`backend/tests/interop/test_openapi.py::test_errors_problem_json_vietnamese`, T059); thẻ chuyển giao, màn quản trị, màn báo cáo tiếng Việt (T089, T111); tệp bản đồ tổng hợp có tin viết tắt, không dấu, địa danh cũ như S1 (T123) |

**Kiểm lại sau Phase 1**: 10/12/2026; sửa theo nhận xét của Minh trên PR #44 ngày 11/12: CC-05 đổi từ ĐẠT sang VI PHẠM (việc gửi ngoài thẻ chuyển giao chưa có `interrupt()`), CC-06 giữ ĐẠT sau khi sửa thứ tự ghi nhật ký và chọn một tiến trình ghi. Thiết kế cuối giữ bốn điểm: giao diện cho đối tác là ứng dụng con có bộ giới hạn đồng thời riêng, nên
đối tác gọi dồn không làm chậm bàn trực và không đường nội bộ nào lộ ra cổng của đối tác (T009, T057); mọi thứ rời hệ thống đi qua một luật thuần
và một hộp thư đi ghi cùng giao dịch với bản duyệt, nên không có đường gửi nào bỏ qua người duyệt (T073, T077); danh mục trường là nguồn duy
nhất cho bộ chiếu, cho luật và cho bảng trường của mẫu thỏa thuận, nên mã và thỏa thuận không lệch nhau (T056, T106); hợp đồng trung lập
`handoff/v1` cho phép viết kiểm thử hợp đồng ngay mà không đoán định dạng của 113 (T091).

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/036-interop-112-113/
├── spec.md
├── plan.md            # tệp này
├── research.md        # Phase 0: R-01 … R-20, câu hỏi chờ trả lời
├── data-model.md      # Phase 1: hợp đồng mới, thay đổi ở hợp đồng khác, bảng, vòng đời, danh mục trường, nhật ký, cấu hình
├── quickstart.md      # Phase 1: lệnh kiểm chứng OFFLINE, thử tay trên bản giả lập, bảng kết quả đo
├── contracts/
│   ├── cap-signing.md         # hồ sơ chữ ký, ký, bộ khóa công bố, công cụ kiểm, bộ ca
│   ├── edxl-mapping.md        # ánh xạ bảng số sang EDXL-SitRep, gói EDXL-DE, kiểm lược đồ, bộ ca
│   ├── partner-api.md         # lấy mã, điểm gọi, khuôn lỗi, giới hạn tốc độ, sổ lời gọi, máy chủ công cụ
│   ├── handoff-v1.md          # thân thẻ trung lập, gói và đường truyền, trả lời, trạng thái gửi về, đồ thị
│   ├── partner-adapters.md    # giao diện bộ nối, hộp thư đi, chữ ký đường truyền, điều kiện bộ nối thật, bản giả lập, luật
│   └── console-api.md         # điểm nội bộ cho bàn trực, chỉ huy, quản trị; định dạng tệp bản đồ
├── checklists/requirements.md
└── tasks.md
```

### Mã nguồn (gốc repo)

```text
backend/src/cuunan/interop/__init__.py    # (mới) nhập trễ, báo khi thiếu nhóm interop
backend/src/cuunan/interop/models.py      # (mới) hợp đồng của data-model.md mục 2
backend/src/cuunan/interop/fields.py      # (mới) danh mục trường
backend/src/cuunan/interop/app.py, problem.py, cli.py   # (mới) ứng dụng /interop/v1, khuôn lỗi, cuunan-interop
backend/src/cuunan/interop/store.py, registry.py        # (mới) kho, sổ đối tác và phiên bản
backend/src/cuunan/interop/schemas.py, schemas/oasis/   # (mới) bộ kiểm lược đồ, lược đồ chính thức và NOTICE.md
backend/src/cuunan/interop/signing.py, keys.py, verify.py   # (mới) ký, khóa ký và bộ khóa công bố, kiểm
backend/src/cuunan/interop/edxl_sitrep.py, edxl_de.py, packages.py   # (mới) EDXL-SitRep, gói EDXL-DE, dịch vụ đóng gói
backend/src/cuunan/interop/auth.py, projection.py, api.py, ratelimit.py, calllog.py   # (mới) giao diện cho đối tác
backend/src/cuunan/interop/handoff.py, graph_handoff.py, outbox.py, httpsig.py   # (mới) thẻ chuyển giao, hộp thư đi, chữ ký đường truyền
backend/src/cuunan/interop/adapters/base.py, registry.py, tong_dai_113.py   # (mới) bộ nối; bộ chuyển đổi 113 ở GĐ4
backend/src/cuunan/interop/sim/app.py, partners.py      # (mới) bốn bản giả lập
backend/src/cuunan/interop/volunteer.py, referrals.py, mcp.py, events.py, console_api.py   # (mới)
backend/src/cuunan/policy/rules/pol_019_gui_doi_tac.py  # (mới) luật gửi đối tác POL-019 (F18)
backend/src/cuunan/domain/enums.py, models.py           # ActorKind.partner, kênh mới, GUI_DOI_TAC, loại bằng chứng (F01)
backend/src/cuunan/fusion/evidence.py                   # nguồn gián tiếp ban_do_tinh_nguyen (F10)
backend/src/cuunan/auth/permissions.py                  # chủ thể đối tác, thao tác interop.* (F26)
backend/src/cuunan/drills/guard.py                      # biến CUUNAN_INTEROP_* vào REAL_ADAPTER_VARS (F35)
backend/src/cuunan/api/main.py                          # gắn console_api vào cuunan-api
backend/src/cuunan/config.py                            # CUUNAN_INTEROP_*
backend/pyproject.toml                                  # nhóm interop, điểm vào cuunan-interop
backend/tests/interop/, backend/tests/policy/test_pol_019_gui_doi_tac.py   # (mới)
infra/db/schema.sql                                     # bảng interop_*
infra/docker-compose.yml                                # profile interop
data/reference/interop/sim_partners.json, data/reference/volunteer_sources/s1-ban-do-mau.json   # (mới)
data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.csv, volunteer_map.geojson   # (mới) tổng hợp
docs/lien-thong/openapi-interop-v1.json, handoff-v1.schema.json, mau-thoa-thuan.md, huong-dan-doi-tac.md, vi-du-doi-tac.py   # (mới)
web/src/components/interop/                             # (mới) gửi thẻ, gửi báo cáo, nhãn, khóa ký, sổ lời gọi, đối tác, bản đồ
web/src/components/console/handoff-card.tsx, reports-view.tsx, dispatch-view.tsx, channel-badge.tsx   # (F12, F17, F14)
web/src/components/province/national-view.tsx           # nút gửi bản tổng quan (F33)
web/src/app/(console)/quan-tri/lien-thong/page.tsx      # (mới) màn quản trị liên thông
web/e2e/interop.spec.ts                                 # (mới)
```

**Quyết định cấu trúc**: một gói `interop/` vì mọi phần của F36 dùng chung danh mục trường, luật gửi đối tác, sổ lời gọi và hộp thư đi;
`cuunan-api` nhập `console_api.py` và gắn ứng dụng cho đối tác (nhập trễ, chỉ khi có nhóm `interop`), nên ranh giới đường dẫn, mã truy cập và phiên kiểm được bằng một kiểm thử (T009).
Không có cổng tiếp nhận, máy trạng thái hay luật thứ hai: dòng bản đồ và ca chuyển về đi qua `accept()` của F05, sự vụ qua máy trạng thái
của F01, mọi bản gửi qua `PolicyEngine` của F18. Mỗi chỗ sửa vào mã của F01, F10, F12, F14, F17, F26, F27, F33, F35 là một việc riêng có DoD
"kiểm thử của tính năng đó vẫn xanh" (data-model.md mục 3); bản ghi `INTEROP:*` chờ chủ F02 (số luật đã cấp: POL-019). Đường dẫn khớp danh mục
(`docs/FEATURES.md` mục 3).

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| CC-05 | Việc gửi CAP, báo cáo, gói và bản tổng quan duyệt bằng `POST /api/interop/sends/{id}/approve` rồi ghi thẳng hộp thư đi, không có `interrupt()` | Đề xuất `cho_duyet` lưu bền cộng hộp thư đi ghi cùng giao dịch với bản duyệt cho cùng bảo đảm với điểm dừng: không gửi khi chưa duyệt, chạy lại không gửi hai lần nhờ khóa chống trùng | Gộp thành một đồ thị `interop_send` có tham số `content_kind`, dùng chung nút `interrupt()` với thẻ chuyển giao; chưa chọn, chờ Vai A (nếu chọn thì CC-05 thành ĐẠT) | Vai A — chờ duyệt |

## Phase 0: Nghiên cứu (research.md)

- R-01 Phạm vi theo giai đoạn; hợp đồng trung lập `handoff/v1` cho 113; không đoán định dạng của 113.
- R-02 Chữ ký XML enveloped đúng CAP 1.2 mục 3.3.4.1; exc-c14n, SHA-256; chống bọc chữ ký.
- R-03 Giao diện `Signer`; nhãn khóa thật, thí điểm, diễn tập; bộ khóa công bố, xoay và thu hồi.
- R-04 EDXL-SitRep từ đúng bảng số của bản đã duyệt; hai loại báo cáo.
- R-05 Gói EDXL-DE: phần đầu, trạng thái thống nhất, nội dung XML và không phải XML, hạn dùng theo loại.
- R-06 Lược đồ chính thức chép trong kho mã, kiểm không mạng bằng `xmlschema`.
- R-07 Lời khẳng định ký bằng khóa riêng, mã `at+jwt` ngắn hạn gắn khóa bằng DPoP; loại khóa bí mật dùng chung và TLS hai chiều.
- R-08 Chủ thể đối tác, phạm vi, vùng; thao tác `interop.*` cho người.
- R-09 Danh mục trường là nguồn duy nhất cho bộ chiếu, luật và mẫu thỏa thuận; vị trí làm tròn theo hồ sơ.
- R-10 Tiến trình riêng và thùng thẻ theo đối tác, phạm vi; không Redis.
- R-11 Sổ lời gọi chỉ ghi thêm, chuỗi riêng, neo vào nhật ký quyết định.
- R-12 Hành động `GUI_DOI_TAC` và luật POL-019 kiểu danh sách cho phép.
- R-13 Đồ thị thẻ chuyển giao có điểm dừng chờ duyệt; số liên lạc chỉ lấy lúc gửi.
- R-14 Hộp thư đi ghi cùng giao dịch với bản duyệt; chữ ký đường truyền RFC 9421.
- R-15 Bốn bản giả lập, chế độ lỗi, bộ kiểm thử hợp đồng hai bản; điều kiện bộ nối thật; biến cho F35.
- R-16 Nhập bản đồ tình nguyện qua `accept()`, nguồn gián tiếp, theo đợt 50 dòng mỗi 10 giây [Mục tiêu].
- R-17 Ca chuyển về qua `accept()`, mã phiếu, không đặt mức hay trạng thái.
- R-18 Máy chủ công cụ chỉ đọc, dùng lại toàn bộ lớp bảo vệ, GĐ4.
- R-19 Giao diện trong thẻ chuyển giao, hàng chờ chỉ huy, màn báo cáo, màn quản trị, màn tỉnh.
- R-20 Hiệu năng, nhóm phụ thuộc tùy chọn, giấy phép.
- Mười một câu hỏi chờ trả lời (chuẩn 113, bốn điểm chạm F01, F18, F26, F02, lược đồ CAP dùng chung với F17, nguồn gián tiếp của F10, duyệt pháp
  lý mẫu thỏa thuận, chứng thư số, nguồn bản đồ thật, kết nối qua LGSP/NDXP), mỗi câu kèm giả định mặc định.
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: hợp đồng đã có mà F36 dùng; mười lăm hợp đồng mới có validator (hồ sơ đối tác, thỏa thuận, khóa của đối tác, mã truy
  cập, dòng sổ lời gọi, khóa ký, bản tin đã ký, gói và nội dung gói, thẻ `handoff/v1`, thẻ gửi đối tác và trạng thái, việc gửi, nguồn và
  lần nhập bản đồ, ca chuyển về, khuôn lỗi); mười lăm thay đổi ở hợp đồng của tính năng khác; bảng Postgres; bốn vòng đời; danh mục trường;
  bản ghi nhật ký mới (đề nghị chủ F02 thêm vào danh mục); cấu hình và tệp dữ liệu.
- **contracts/**: `cap-signing.md`, `edxl-mapping.md`, `partner-api.md`, `handoff-v1.md`, `partner-adapters.md`, `console-api.md` (như cây ở
  trên).
- **quickstart.md**: lệnh từ `AGENTS.md` mục 8 để chạy kiểm thử F36 ở OFFLINE, thử tay trên một máy (chạy `cuunan-api` và bản giả
  lập 113, ký và kiểm một bản CAP, dựng gói, đối tác mô phỏng lấy mã và đọc sự vụ, gửi thẻ có duyệt, nhập tệp bản đồ, ca chuyển về, kiểm sổ
  lời gọi), và bảng kết quả đo.
