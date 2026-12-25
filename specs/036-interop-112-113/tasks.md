---
description: "Danh sách việc của F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113"
---

# Tasks: F36 — Liên thông: OpenAPI, EDXL, CAP ký số, kết nối 112/113

**Đầu vào (Input)**: `specs/036-interop-112-113/` gồm spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md

**Chủ spec**: Tiến (theo #2); người làm GĐ2+ theo #2: Minh Ngô. Vai và giờ là đề xuất; Vai A phân người.

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC và phải đỏ trên mã hiện tại trước
khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, "### Kiểm thử" đứng trước "### Cài đặt". Chưa
có mã nào của F36 ở commit dace1a6. Từ 24/12/2026 có một lát nhỏ chạy thật (một bàn 113 mô phỏng trong tiến trình, spec.md mục "Bản
chạy 24/12/2026"): việc nào đủ DoD thì `[x]`, việc mới làm một phần ghi rõ ở cuối dòng.

**Đối chiếu mã**: commit `dace1a6` ngày 10/12/2026 (cùng commit với mục "Hiện trạng" của spec; ghi chú dưới bảng đó nêu số dòng đã đối chiếu lại ở `756a361` ngày 11/12/2026).

## Định dạng dòng việc

Dạng mỗi dòng: mã việc, `[P]` nếu có, story, giai đoạn, vai, số giờ, mô tả, đường dẫn, DoD. Dòng mẫu ở `specs/README.md`.

- `[P]`: chạy song song được (khác tệp, hoặc chỉ thêm hàm kiểm thử mới vào cùng tệp).
- Vai theo báo cáo mục 13: A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối; C AI/NLP và đánh giá;
  D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại.
- Mỗi việc ≤ 4h. Mã việc không đánh lại số. Mọi đối tác, khóa, chứng thư, xã, sự vụ, số liên lạc và tệp bản đồ trong kiểm thử
  là tổng hợp, trừ cây đơn vị hành chính; số liên lạc trong dải `0900000xxx`.
- Kiểm thử chạy `cuunan-interop` và `cuunan-api` trong cùng tiến trình qua khung kiểm thử (T023); khóa đối tác và khóa ký
  sinh mới mỗi lần chạy; mọi socket ra ngoài bị chặn, trừ bản giả lập chạy trên `127.0.0.1`.
- Mọi việc đều ở GĐ2+; US9 (máy chủ công cụ) dựng trên bản giả lập ở GĐ2 nhưng chỉ bật cho đối tác ở GĐ4.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: gửi điểm chạm, hỏi các câu chờ người khác, chốt chi tiết lược đồ trước khi viết mã.

- [ ] T001 [GĐ2+] [Vai A] [~1h] Gửi điểm chạm cho chủ F01, F02, F10, F17, F18, F26 (câu hỏi Q2 đến Q7; với F05 là việc nhờ ở data-model.md mục 3 về `received_at`, `source_time`, `process_rank = 2`; với F17 kèm việc nhờ bỏ mã phiếu khỏi `areaDesc` của bản CAP gửi ra ngoài) trên PR của từng spec, kèm đường dẫn data-model.md mục 3 và mục 7 — specs/036-interop-112-113/research.md — DoD: mỗi câu hỏi Q2 đến Q7 có đường dẫn bình luận trong bảng câu hỏi
- [ ] T002 [GĐ2+] [Vai A] [~1h] Hỏi và theo dõi chuẩn kết nối của tổng đài 113 hợp nhất (câu hỏi Q1, Q5 của tổng thể): đầu mối, kênh hỏi, mốc khai trương dự kiến — specs/036-interop-112-113/research.md — DoD: Q1 có câu trả lời ghi ngày, hoặc "chưa có" kèm ngày hỏi lại
- [ ] T003 [GĐ2+] [Vai A] [~2h] Chứng thư số cho đơn vị vận hành (câu hỏi Q9): tổ chức chứng thực, thuật toán, khóa trên thiết bị hay tệp, dịch vụ dấu thời gian — specs/036-interop-112-113/research.md — DoD: Q9 có câu trả lời, hoặc "chưa có" và khóa thí điểm giữ nguyên
- [ ] T004 [GĐ2+] [Vai A] [~3h] Nhờ tư vấn pháp lý duyệt mẫu thỏa thuận chia sẻ dữ liệu và cơ sở pháp lý cho số liên lạc theo Luật Bảo vệ dữ liệu cá nhân 91/2025 (câu hỏi Q8) — docs/lien-thong/mau-thoa-thuan.md — DoD: mẫu bỏ dòng "chưa duyệt pháp lý" và ghi người, ngày duyệt; hoặc Q8 ghi "chưa duyệt" kèm ngày hỏi lại
- [ ] T005 [GĐ2+] [Vai A] [~1h] Chọn nguồn bản đồ cứu hộ tình nguyện thật và đọc điều khoản sử dụng (câu hỏi Q10) — specs/036-interop-112-113/research.md — DoD: Q10 có tên nguồn và điều khoản, hoặc "chưa có" và chỉ dùng nguồn tổng hợp
- [ ] T006 [GĐ2+] [Vai E] [~4h] Spike đầu đợt (T006 và T151, 4–6 giờ): ký một CAP mẫu bằng khóa thí điểm, nhúng vào gói EDXL-DE, kiểm lược đồ ngoại tuyến bằng `xmlschema` (giờ của đợt 1 là ước lượng chưa qua spike). Đọc lược đồ chính thức của OASIS: lực lượng của phần tử `report` và phần đầu của EDXL-SitRep 1.0, danh sách giá trị của `distributionStatus`, `distributionKind`, cách khai nội dung không phải XML của EDXL-DE 2.0, và gốc gói có điểm mở cho phần tử thuộc không gian tên khác ở cuối hay không (quyết định chữ ký cả gói) — specs/036-interop-112-113/contracts/edxl-mapping.md — DoD: research.md R-04, R-05 và contracts/edxl-mapping.md không còn chỗ "chốt theo lược đồ"; ghi tên tệp lược đồ và dòng đã đọc; một CAP mẫu đã ký, nhúng trong gói DE, kiểm lược đồ ngoại tuyến đạt (ghi kết quả vào research.md R-20)
- [ ] T151 [GĐ2+] [Vai E] [~2h] Đo thời gian nạp bộ lược đồ OASIS và ký, kiểm một gói trên laptop demo (sau T006), rồi chốt lại giờ của T019, T033, T047, T048 và của cả đợt 1 — specs/036-interop-112-113/research.md — DoD: R-20 ghi số đo, ngày, máy; giờ các việc trên đã sửa theo số đo (số chưa đo giữ nhãn `[Mục tiêu]`)

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: hợp đồng, danh mục trường, tiến trình riêng, lược đồ, kho, dòng lệnh, thay đổi ở F01 và F26, khung kiểm thử.

- [ ] T007 [P] [GĐ2+] [Vai B] [~2h] Viết kiểm thử hợp đồng (đỏ): `PartnerProfile` (mẫu `partner_id`, `handoff_target_codes` không rỗng khi `accepts` có `handoff`, `allow_contact` chỉ khi có `contact_phone` và cơ sở `khan_cap_tinh_mang_suc_khoe`, `adapter = real` cần `delivery_url` dùng `https`), `DataSharingAgreement` (ít nhất một cơ sở pháp lý, `effective_to` sau `effective_from`, `retention_days` 1–3.650, thiếu `no_foreign_transfer` bị từ chối), `PartnerKey` (JWK có thành phần riêng tư bị từ chối), `SigningKey` (nhãn `that` với chứng thư tự cấp hay chuỗi tự dựng hai tầng không về mỏ neo bị từ chối), `DistributionPackage` (trạng thái lệch nội dung bị từ chối), `PartnerHandoff`, `InteropDelivery`, `VolunteerMapSource` (thiếu `terms` hay mức `cao` bị từ chối), `ReferralIn` (khóa lạ bị từ chối), `Problem` (mã ngoài danh sách đóng bị từ chối); mọi model `extra="forbid"` — backend/tests/interop/test_interop_models.py — DoD: `test_models_validate_agreement_fields` đỏ (ImportError) trên dace1a6 — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; chỉ có hợp đồng của thẻ, mã tiếp nhận và trạng thái (`HandoffBody`, `PartnerHandoff`, `DeskReceipt`, `DeskStatus`); hồ sơ đối tác, thỏa thuận, khóa, gói chưa làm vì bản cắt gọn không có sổ đối tác
- [ ] T008 [P] [GĐ2+] [Vai B] [~1h] Viết kiểm thử danh mục trường (đỏ): mỗi trường có nguồn, cờ dữ liệu cá nhân (`vulnerable`, `message_text_redacted` là "nhạy cảm"), cờ văn bản tự do, loại nội dung dùng được; trường văn bản tự do không dùng được cho công cụ; `contact_phone` chỉ dùng cho thẻ — backend/tests/interop/test_fields.py — DoD: `test_field_catalog_complete` đỏ
- [ ] T009 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử ranh giới ứng dụng đối tác (đỏ): ứng dụng đối tác chỉ có đường `/interop/v1/*` và `/.well-known/*`; `cuunan-api` chỉ có đường đối tác khi đã gắn nhóm `interop` (không cài thì không có `/interop/v1`); mã của đối tác gửi tới `/api/*` bị từ chối; phiên của người gửi tới `/interop/v1/*` bị từ chối — backend/tests/interop/test_process_split.py — DoD: `test_interop_app_routes_isolated` đỏ
- [ ] T010 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử lược đồ (đỏ): bản CAP mẫu của F17 hợp lệ; bản hỏng trả lỗi có đường dẫn phần tử; bộ nạp chạy khi mạng bị chặn và không mở tệp ngoài thư mục lược đồ; mọi tệp lược đồ trong gói trùng băm SHA-256 ghi ở `NOTICE.md` (câu hỏi Q6) — backend/tests/interop/test_schemas.py — DoD: `test_schema_loader_offline`, `test_oasis_schema_hashes_match_notice` đỏ
- [ ] T011 [P] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử quyền (đỏ): mỗi thao tác `interop.*` của research.md R-08 cho đúng vai, vai khác 403 kèm `AUTH:TU_CHOI`; chủ thể loại đối tác không có thao tác nội bộ nào — backend/tests/interop/test_interop_permissions.py — DoD: `test_interop_ops_by_role`, `test_partner_subject_has_no_internal_ops` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; có hai thao tác `interop.send.propose`, `interop.simulator` và kiểm thử theo vai (backend/tests/interop/test_interop_api.py); duyệt dùng `policy.decide` sẵn có; chưa có chủ thể đối tác
- [ ] T012 [GĐ2+] [Vai B] [~2.5h] Hợp đồng mới có validator theo data-model.md mục 2 — backend/src/cuunan/interop/models.py — DoD: T007 xanh; pyright 0 lỗi
- [ ] T013 [GĐ2+] [Vai B] [~1.5h] Danh mục trường theo data-model.md mục 6: tên, mô tả tiếng Việt, hàm lấy giá trị từ mô hình miền, cờ dữ liệu cá nhân, cờ văn bản tự do, loại nội dung dùng được — backend/src/cuunan/interop/fields.py — DoD: T008 xanh
- [ ] T014 [GĐ2+] [Vai B] [~1h] Cấu hình theo data-model.md mục 8 (`CUUNAN_INTEROP_*`) — backend/src/cuunan/config.py — DoD: `backend/env.example` có biến mới; giá trị mặc định có ngưỡng ghi "[Mục tiêu]" trong chú thích
- [ ] T015 [GĐ2+] [Vai B] [~1h] Nhóm phụ thuộc tùy chọn `interop` theo research.md R-20 (`signxml`, `lxml`, `xmlschema`, `PyJWT[crypto]`, `cryptography`, `cffi`, `pycparser`; `http-message-signatures` thêm ở T085, đợt 2); mã `cuunan.interop` nhập trễ và báo "cần `uv sync --extra interop`" khi thiếu — backend/pyproject.toml, backend/src/cuunan/interop/__init__.py — DoD: `uv sync --extra interop` chạy được; test_check_licenses.py xanh; `uv run pytest -q` không cài nhóm này vẫn xanh (kiểm thử F36 bỏ qua có lý do)
- [ ] T016 [GĐ2+] [Vai B] [~1.5h] Điểm vào dòng lệnh `cuunan-interop` với các lệnh con `serve`, `sim`, `keys export`, `verify`, `openapi`, `agreement-template`, `calls verify` (khung; lệnh chưa cài trả mã 2 kèm "chưa có") — backend/src/cuunan/interop/cli.py, backend/pyproject.toml — DoD: `uv run cuunan-interop --help` liệt kê bảy lệnh
- [ ] T017 [GĐ2+] [Vai B] [~2.5h] `create_interop_app(settings)` gốc `/interop/v1`, bộ xử lý lỗi trả `application/problem+json`, tiêu đề `X-Request-Id`; `cuunan-api` gắn ứng dụng bằng `mount` (nhập trễ, chỉ khi có nhóm `interop`) với `anyio.CapacityLimiter` riêng (`CUUNAN_INTEROP_MAX_CONCURRENCY`); `cuunan-interop serve` nghe `CUUNAN_INTEROP_PORT` và từ chối khởi động khi kho không phải kho bền dùng chung (research.md R-10) — backend/src/cuunan/interop/app.py, backend/src/cuunan/interop/problem.py — DoD: T009 xanh
- [ ] T018 [GĐ2+] [Vai B] [~2.5h] Kho của F36: các bảng ở data-model.md mục 4 trên kho trong bộ nhớ và SQLite cho cấu hình phát triển (Postgres ở T134); sổ lời gọi chỉ ghi thêm ở cả hai bản — backend/src/cuunan/interop/store.py — DoD: kiểm thử lưu, khởi động lại, đọc lại xanh; sửa dòng sổ lời gọi ném lỗi
- [ ] T019 [GĐ2+] [Vai B] [~2h] Chép lược đồ chính thức (CAP 1.2, EDXL-DE 2.0 cùng các lược đồ nó nhập, EDXL-SitRep 1.0) giữ thông báo bản quyền, thêm `NOTICE.md`; `validate(kind, xml_bytes) -> list[SchemaError]` chỉ đọc tệp cục bộ; gỡ bản chép lược đồ CAP của F17 ở `backend/tests/data/cap/` và đổi kiểm thử của F17 (F17-T007) sang đọc lược đồ từ gói (thay đổi ở F17, câu hỏi Q6) — backend/src/cuunan/interop/schemas/oasis/, backend/src/cuunan/interop/schemas.py — DoD: T010 xanh; `backend/tests/data/cap/` không còn bản `CAP-v1.2.xsd`; kiểm thử của F17 vẫn xanh khi đọc lược đồ từ gói
- [ ] T020 [GĐ2+] [Vai B] [~1.5h] Thêm `ActorKind.partner`, kênh `ban_do_tinh_nguyen` và `doi_tac`, hành động `GUI_DOI_TAC` với payload của research.md R-12, loại bằng chứng `ban_do_tinh_nguyen` (thay đổi ở F01, câu hỏi Q2) — backend/src/cuunan/domain/enums.py, backend/src/cuunan/domain/models.py — DoD: kiểm thử payload `GUI_DOI_TAC` (khóa lạ bị từ chối) xanh; kiểm thử của F01 vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; đã thêm hành động `GUI_DOI_TAC` và khóa ngữ cảnh bắt buộc; chưa thêm `ActorKind.partner`, hai kênh và loại bằng chứng vì bản cắt gọn không nhận gì từ đối tác
- [ ] T021 [GĐ2+] [Vai B] [~1.5h] Chủ thể loại đối tác và các thao tác `interop.*` của research.md R-08 trong bảng quyền (thay đổi ở F26, câu hỏi Q4) — backend/src/cuunan/auth/permissions.py — DoD: T011 xanh; test_rbac_matrix.py của F26 vẫn xanh
- [ ] T022 [GĐ2+] [Vai B] [~1h] Phát sự kiện `handoff.state`, `handoff.status`, `interop.delivery` qua luồng sự kiện hiện có (chỉ mã, không thân thẻ); đọc chế độ của F19 cho tiến trình gửi — backend/src/cuunan/interop/events.py — DoD: kiểm thử: sự kiện không có khóa nào ngoài mã và trạng thái
- [ ] T023 [GĐ2+] [Vai E] [~2.5h] Khung kiểm thử: `cuunan-api` đã gắn ứng dụng đối tác trong cùng tiến trình, đồng hồ tiêm vào, sinh khóa Ed25519 và ES256 cho đối tác, hàm dựng lời khẳng định và bằng chứng DPoP, chặn socket ra ngoài trừ `127.0.0.1` — backend/tests/interop/conftest.py, backend/tests/interop/partner_client.py — DoD: kiểm thử mẫu dựng hai ứng dụng, sinh khóa, 0 socket ra ngoài
- [ ] T024 [GĐ2+] [Vai E] [~1.5h] Bốn hồ sơ đối tác mô phỏng (113, 112, VNDMS, trung tâm điều hành tỉnh) và thỏa thuận tổng hợp cho cấu hình phát triển; khóa của bản giả lập sinh lúc khởi động — data/reference/interop/sim_partners.json — DoD: khung kiểm thử nạp được; mọi hồ sơ `allow_contact = false` (câu hỏi Q8); hồ sơ 113 có `handoff_target_codes = ["CONG_AN_113"]`, hồ sơ 112 chờ mã `TONG_DAI_112` của F12; thỏa thuận ghi "tổng hợp, không phải thỏa thuận thật"

---

## Phase 3: User Story 1 — Bản tin cảnh báo chuẩn có chữ ký số [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: ký bản CAP đã duyệt theo đúng CAP 1.2, công bố bộ khóa có xoay và thu hồi, công cụ kiểm chạy không cần mạng.

**Kiểm thử độc lập**: như spec User Story 1.

### Kiểm thử

- [ ] T025 [P] [US1] [GĐ2+] [Vai E] [~2h] Bộ ca kiểm chữ ký (SC-001) theo contracts/cap-signing.md mục 5: một bản ký đúng, 30 bản sửa một ký tự ở các vị trí khác nhau, bản thêm `Signature` thứ hai, bản bọc chữ ký, bản có DTD, một CAP lấy ra từ gói EDXL-DE, mỗi bản kèm kết luận mong đợi — backend/tests/interop/signing_cases.py — DoD: fixture sinh đủ 34 bản với khóa thí điểm của lần chạy
- [ ] T026 [P] [US1] [GĐ2+] [Vai B] [~2h] Viết kiểm thử ký và kiểm (đỏ): bản ký đúng ra `hop_le`; mọi bản sửa ra `bi_sua`; `Signature` thứ hai, bọc chữ ký, DTD ra `cau_truc_sai`; CAP lấy ra từ gói EDXL-DE ra `hop_le`; `Signature` là con cuối của `alert`, đúng hồ sơ chữ ký; bản đã ký vẫn hợp lệ theo lược đồ CAP 1.2 — backend/tests/interop/test_cap_signing.py — DoD: `test_signed_cap_verifies_and_tamper_fails`, `test_signature_profile_matches_cap12` đỏ
- [ ] T027 [P] [US1] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử chỉ ký bản đã duyệt (đỏ): bản nháp 409; dấu vết lệch 409 `REPORT:DAU_VET_LECH`; `truc_xa` bị POL-006 chặn; `INTEROP:CAP_SIGNED` có `key_id`, `sha256`, không có nội dung bản tin — backend/tests/interop/test_cap_signing.py — DoD: `test_sign_only_approved_matching_fingerprint` đỏ
- [ ] T028 [P] [US1] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử bộ khóa và xoay khóa (đỏ): bộ khóa có khóa đang dùng và khóa trước kèm thời hạn, không có thành phần riêng tư; mỗi tệp đã ký có `KeyName`; sau khi xoay, tệp ký bằng khóa trước vẫn `hop_le` tới `not_after` — backend/tests/interop/test_signing_keys.py — DoD: `test_key_rotation_old_files_verify` đỏ
- [ ] T029 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử thu hồi (đỏ): khóa thu hồi lúc T, tệp `sent` trước T ra `khoa_thu_hoi_truoc` kèm câu của contracts/cap-signing.md mục 4, tệp `sent` từ T ra `khoa_thu_hoi_sau`; `khoa_het_han`, `khoa_la` — backend/tests/interop/test_verify.py — DoD: `test_revoked_key_before_after` đỏ
- [ ] T030 [P] [US1] [GĐ2+] [Vai B] [~1h] Viết kiểm thử nhãn khóa (đỏ): khóa `thi_diem`, `dien_tap` cho bản `Exercise` và kết quả kiểm có nhãn; bản CAP `Actual` gặp khóa thí điểm bị từ chối, không bị sửa; chứng thư tự dựng hai tầng (người cấp khác chủ thể, không về mỏ neo) không được nhãn `that` và bản `Actual` bị từ chối; chuỗi về mỏ neo thử đạt nhãn `that`, chứng thư hết hạn hay thu hồi thì không; `cuunan-interop verify --keys <tệp>` chạy khi mạng bị chặn, mã thoát 0 với `hop_le`, 1 với kết luận khác — backend/tests/interop/test_verify.py — DoD: `test_pilot_key_rejects_actual_offline_verify`, `test_self_built_two_tier_chain_not_that` đỏ
- [ ] T031 [P] [US1] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): nút "Tải CAP đã ký" chỉ có với bản đã duyệt, tên tệp có "thi-diem" khi khóa thí điểm, nhãn khóa hiện cạnh nút; quản trị thêm khóa ký, chỉ huy kích hoạt — web/e2e/interop.spec.ts (ca "download signed cap", ca "signing key activation") — DoD: đỏ

### Cài đặt

- [ ] T032 [US1] [GĐ2+] [Vai B] [~2.5h] Giao diện `Signer` và bản cài đọc khóa PKCS#8, chứng thư PEM từ tệp ngoài kho mã; lần đầu chạy ở `simulator` không có tệp thì sinh khóa `thi_diem` với chứng thư tự cấp trong thư mục trạng thái — backend/src/cuunan/interop/signing.py — DoD: kiểm thử: khóa thí điểm sinh một lần, khởi động lại dùng lại; nhãn `that` chỉ khi chuỗi chứng thư kiểm được tới `CUUNAN_INTEROP_TRUST_ANCHORS`, khóa tự cấp không nhận nhãn `that`
- [ ] T033 [US1] [GĐ2+] [Vai B] [~2.5h] `sign_cap` theo contracts/cap-signing.md mục 2: chữ ký enveloped, exc-c14n, SHA-256, `KeyName` và chứng thư; kiểm ngay và kiểm lược đồ trước khi lưu `SignedDocument`; ghi `INTEROP:CAP_SIGNED` — backend/src/cuunan/interop/signing.py — DoD: T026, T027 xanh
- [ ] T034 [US1] [GĐ2+] [Vai B] [~2.5h] `verify.py` với bảng kết luận của contracts/cap-signing.md mục 4; bộ phân tích tắt DTD, thực thể ngoài và tải mạng; chỉ dùng phần đã ký mà hàm kiểm trả lại; lệnh `cuunan-interop verify` — backend/src/cuunan/interop/verify.py — DoD: T029, T030 xanh; phần bản sửa của T026 xanh
- [ ] T035 [US1] [GĐ2+] [Vai B] [~2h] Vòng đời `SigningKey` theo data-model.md mục 5.4, một khóa `hieu_luc`; `GET /interop/v1/keys` dạng JWK Set; `cuunan-interop keys export`; bản ghi `INTEROP:SIGNING_KEY_*` — backend/src/cuunan/interop/keys.py — DoD: T028 xanh
- [ ] T036 [US1] [GĐ2+] [Vai B] [~1.5h] Điểm `POST /api/interop/reports/{report_id}/sign-cap`, `GET /api/interop/documents/{doc_id}`, `/api/interop/signing-keys` theo contracts/console-api.md mục 2, mục 3, gắn vào `cuunan-api` — backend/src/cuunan/interop/console_api.py, backend/src/cuunan/api/main.py — DoD: phần điểm vào của T027 xanh
- [ ] T037 [US1] [GĐ2+] [Vai D] [~1.5h] Màn báo cáo: nút "Tải CAP đã ký" và nhãn khóa (thay đổi ở màn của F17) — web/src/components/console/reports-view.tsx, web/src/components/interop/signed-badge.tsx — DoD: ca "download signed cap" của T031 xanh
- [ ] T038 [US1] [GĐ2+] [Vai D] [~1.5h] Thẻ "Khóa ký của đơn vị" trong màn quản trị liên thông: thêm, kích hoạt (chỉ huy), thu hồi, nhãn và hạn — web/src/components/interop/signing-keys.tsx — DoD: ca "signing key activation" của T031 xanh

---

## Phase 4: User Story 2 — Báo cáo tình hình theo chuẩn trao đổi, đóng gói để phân phối [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: EDXL-SitRep từ đúng bảng số của bản đã duyệt, gói EDXL-DE có trạng thái thống nhất và mã băm từng nội dung, mọi tệp
qua kiểm lược đồ trước khi rời hệ thống.

**Kiểm thử độc lập**: như spec User Story 2.

### Kiểm thử

- [ ] T039 [P] [US2] [GĐ2+] [Vai E] [~2h] Bộ ca EDXL (SC-008) theo contracts/edxl-mapping.md mục 5: báo cáo của kho trống, của S1 lúc 03:00, của kho 200 sự vụ; gói một, hai nội dung; gói có thẻ; gói bản tổng quan; các bản hỏng kèm kết quả mong đợi — backend/tests/interop/edxl_cases.py — DoD: fixture sinh đủ các bản
- [ ] T040 [P] [US2] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử EDXL-SitRep (đỏ): mọi bản báo cáo của bộ ca hợp lệ theo lược đồ và đóng gói được — backend/tests/interop/test_edxl_sitrep.py — DoD: `test_sitrep_edxl_valid_and_packable` đỏ
- [ ] T041 [P] [US2] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử số liệu (đỏ): đọc lại tệp, duyệt mọi khóa của `SitRepNumbers` (lấy từ mô hình của F17), mọi số bằng số tương ứng trong `SitRep.numbers` của bản đã duyệt, khóa chưa có ánh xạ thì đỏ; tệp không có giá trị dáng số điện thoại, họ tên hay nguyên văn tin (bộ nhận dạng của `backend/src/cuunan/nlp/`); trạng thái theo điều kiện của F17 — backend/tests/interop/test_edxl_sitrep.py — DoD: `test_sitrep_numbers_roundtrip`, `test_sitrep_edxl_no_personal_data` đỏ
- [ ] T042 [P] [US2] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử gói (đỏ): đủ mã gói, đơn vị gửi, giờ gửi, hạn dùng theo loại, trạng thái, đích nhận; mỗi nội dung có mã băm đúng; nội dung lệch trạng thái bị từ chối — backend/tests/interop/test_edxl_de.py — DoD: `test_package_header_and_hashes`, `test_package_status_mismatch_rejected` đỏ
- [ ] T043 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử bản tổng quan (đỏ): nội dung trong gói đúng từng byte bản đã duyệt của F33 kèm mã băm, không thêm trường; luật xuất tổng quan của F33 chạy trước khi dựng gói — backend/tests/interop/test_edxl_de.py — DoD: `test_overview_packaged_as_approved` đỏ
- [ ] T044 [P] [US2] [GĐ2+] [Vai B] [~1h] Viết kiểm thử nội dung sai (đỏ): gói không được dựng, hộp thư đi không có dòng mới, lỗi chỉ đúng phần tử, có `INTEROP:PACKAGE_REJECTED` — backend/tests/interop/test_packages.py — DoD: `test_invalid_content_blocks_package` đỏ
- [ ] T045 [P] [US2] [GĐ2+] [Vai E] [~1h] Viết kiểm thử gửi báo cáo (đỏ): đề xuất gửi gói cho trung tâm tỉnh mô phỏng chưa có duyệt thì bản giả lập không nhận gì; `truc_xa` duyệt bị 403; chỉ huy duyệt thì có `INTEROP:SENT` và một dòng hộp thư đi trong cùng giao dịch — backend/tests/interop/test_sends.py — DoD: `test_report_send_needs_commander_approval` đỏ
- [ ] T046 [P] [US2] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): nút "Tải gói EDXL", hộp "Gửi cho đối tác" chỉ liệt kê đối tác nhận báo cáo, lỗi lược đồ hiện bằng tiếng Việt; nút "Gửi bản tổng quan" ở màn tỉnh — web/e2e/interop.spec.ts (ca "download edxl package", ca "send report to partner", ca "send national overview") — DoD: đỏ

### Cài đặt

- [ ] T047 [US2] [GĐ2+] [Vai B] [~3h] Dựng EDXL-SitRep theo bảng ánh xạ của contracts/edxl-mapping.md mục 2, chỉ từ `SitRep.numbers` của bản đã duyệt — backend/src/cuunan/interop/edxl_sitrep.py — DoD: T040, T041 xanh
- [ ] T048 [US2] [GĐ2+] [Vai B] [~3h] Dựng gói EDXL-DE theo contracts/edxl-mapping.md mục 3: phần đầu, `explicitAddress`, nội dung XML nhúng, nội dung không phải XML kèm loại, kích thước, mã băm, base64; chữ ký cả gói theo kết luận của T006 — backend/src/cuunan/interop/edxl_de.py — DoD: T042, T043 xanh
- [ ] T049 [US2] [GĐ2+] [Vai B] [~2h] Dịch vụ đóng gói: gói báo cáo (EDXL-SitRep rồi CAP đã ký của cùng bản duyệt), gói bản tổng quan sau luật xuất của F33; kiểm lược đồ mọi phần; bản ghi `INTEROP:PACKAGE_BUILT`, `INTEROP:PACKAGE_REJECTED` — backend/src/cuunan/interop/packages.py — DoD: T044 xanh
- [ ] T050 [US2] [GĐ2+] [Vai B] [~2h] Điểm `POST /api/interop/sends`, `/sends/{id}/approve`, `/reports/{report_id}/package`, `/overviews/{overview_id}/package` theo contracts/console-api.md mục 2: POL-006 và luật gửi đối tác, `INTEROP:SENT`, dòng hộp thư đi cùng giao dịch với bản duyệt — backend/src/cuunan/interop/console_api.py — DoD: T045 xanh
- [ ] T051 [US2] [GĐ2+] [Vai D] [~2h] Màn báo cáo: nút "Tải gói EDXL", hộp "Gửi cho đối tác", kết quả kiểm lược đồ (thay đổi ở màn của F17) — web/src/components/console/reports-view.tsx, web/src/components/interop/send-dialog.tsx — DoD: ca "download edxl package", "send report to partner" của T046 xanh
- [ ] T052 [US2] [GĐ2+] [Vai D] [~1h] Nút "Gửi bản tổng quan" ở màn tổng quan quốc gia khi có hồ sơ đối tác cấp quốc gia (thay đổi ở F33) — web/src/components/province/national-view.tsx — DoD: ca "send national overview" của T046 xanh

---

## Phase 5: User Story 3 — Đối tác gọi giao diện lập trình trong phạm vi được cấp [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: xác thực máy với máy bằng khóa riêng và mã gắn khóa, bộ chiếu chỉ trường của thỏa thuận, giới hạn tốc độ tách khỏi
bàn trực, sổ lời gọi nối chuỗi, đặc tả công bố, thu hồi có hiệu lực nhanh.

**Kiểm thử độc lập**: như spec User Story 3.

### Kiểm thử

- [ ] T053 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử thiếu phạm vi (đỏ): đối tác không có `incident.read` gọi danh sách sự vụ nhận 403 `SCOPE_MISSING` dạng `application/problem+json`; có đúng một dòng sổ lời gọi và một `AUTH:TU_CHOI` (cộng `count` bằng số lần từ chối), không có `POLICY:CHAN` cho cùng lần đó; lời gọi qua xác thực mà bị POL-019 chặn thì chỉ có `POLICY:CHAN`, không có `AUTH:TU_CHOI` — backend/tests/interop/test_partner_api.py — DoD: `test_no_scope_denied_with_log`, `test_one_ledger_record_per_denial` đỏ
- [ ] T054 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử mã truy cập (đỏ): mã sống 600 giây, mang phạm vi là tập con của hồ sơ; lời khẳng định dùng lại, hết hạn, ký bằng khóa lạ, đồng hồ lệch quá biên (phần DPoP ở T147, đợt 2): mỗi ca đúng mã lỗi của contracts/partner-api.md mục 1 và một dòng sổ lời gọi — backend/tests/interop/test_partner_auth.py — DoD: `test_token_flow_rejections` đỏ
- [ ] T055 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết kiểm thử bộ chiếu (đỏ): trả lời chỉ có khóa trong danh sách trường của hồ sơ, không có khóa `null` thừa; sự vụ ngoài vùng trả 404 ở điểm một sự vụ và 403 `OUT_OF_AREA` khi lọc theo xã; `fields=` có tên ngoài danh sách trả 403 `FIELD_NOT_ALLOWED`; vị trí làm tròn theo `location_precision_pull`; thẻ làm tròn theo `location_precision_handoff` — backend/tests/interop/test_projection.py — DoD: `test_projection_only_agreed_fields_in_area`, `test_location_rounding_by_profile` đỏ
- [ ] T056 [P] [US3] [GĐ2+] [Vai E] [~2h] Viết bộ quét SC-002 (đỏ): chạy S1, gọi mọi điểm đọc với từng hồ sơ mẫu, khẳng định không khóa nào ngoài danh sách và không giá trị nào dáng số điện thoại, thư điện tử, họ tên; ca CAP: hồ sơ có `location_precision_pull` là `tam_xa` hay `luoi_100m` không nhận `cap/latest` (403), bản CAP có `area` ngoài vùng của đối tác trả 404 — backend/tests/interop/test_field_scan.py — DoD: `test_no_field_outside_agreement_on_s1` đỏ
- [ ] T057 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử giới hạn tốc độ (đỏ): vượt giới hạn nhận 429 `RATE_LIMITED` kèm `Retry-After`, `RateLimit`, `RateLimit-Policy`; đối tác khác vẫn được phục vụ; điểm của bàn trực trên `cuunan-api` không đổi kết quả, và một đối tác gọi dồn 200 yêu cầu cùng lúc (trần `CUUNAN_INTEROP_MAX_CONCURRENCY`, vượt thì 429 ngay) không làm độ trễ p95 của một điểm bàn trực quá 1,5 lần lúc không có tải `[Mục tiêu]`; lần vượt chỉ có dòng sổ lời gọi, không có bản ghi nhật ký quyết định — backend/tests/interop/test_ratelimit.py — DoD: `test_rate_limit_isolated` đỏ
- [ ] T058 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử sổ lời gọi (đỏ): mọi lời gọi, kể cả bị từ chối ở bước đọc lời khẳng định, có đúng một dòng; chuỗi nối liền; neo lúc 00:00 và lúc xuất; sửa một dòng thì `cuunan-interop calls verify` báo đúng dòng; ghi sổ lỗi thì trả 503 và không trả dữ liệu; ca hồi quy: giả lập kho ghi sổ thất bại, kiểm từ phía máy khách (gọi qua socket `127.0.0.1`, đọc phản hồi đầu tiên) là 503 `application/problem+json` và thân không có khóa nào của bộ chiếu, không có dữ liệu đối tác — backend/tests/interop/test_calllog.py — DoD: `test_call_log_one_row_chain_anchor`, `test_call_log_write_failure_returns_503` đỏ
- [ ] T059 [P] [US3] [GĐ2+] [Vai B] [~1h] Viết kiểm thử đặc tả (đỏ): đặc tả sinh từ mã trùng `docs/lien-thong/openapi-interop-v1.json`; mọi lỗi theo khuôn `Problem` với mã trong danh sách đóng và `title` tiếng Việt có dấu — backend/tests/interop/test_openapi.py — DoD: `test_published_openapi_matches_generated`, `test_errors_problem_json_vietnamese` đỏ
- [ ] T060 [P] [US3] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử thu hồi (đỏ), với đồng hồ tiêm vào: tạm dừng, thu hồi đối tác, thu hồi khóa, thỏa thuận hết hạn, phiên bản thu hẹp; mã còn hạn bị từ chối với đúng mã lỗi trong `CUUNAN_INTEROP_REGISTRY_CACHE_S` — backend/tests/interop/test_revocation.py — DoD: `test_revocation_effective_within_cache` đỏ
- [ ] T061 [P] [US3] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): màn sổ lời gọi lọc theo đối tác, khóa, mã lỗi; nút "Kiểm chuỗi" hiện kết quả — web/e2e/interop.spec.ts (ca "call log filter and verify") — DoD: đỏ

### Cài đặt

- [ ] T062 [US3] [GĐ2+] [Vai B] [~2h] `POST /interop/v1/oauth/token` theo contracts/partner-api.md mục 1: lời khẳng định `private_key_jwt`, kho `jti`, cấp mã `Bearer` (phần DPoP ở T148, đợt 2), cấp mã `at+jwt` ký bằng khóa cấp mã Ed25519 (sinh trong thư mục trạng thái khi chưa có tệp) — backend/src/cuunan/interop/auth.py — DoD: T054 xanh
- [ ] T063 [US3] [GĐ2+] [Vai B] [~1.5h] Phụ thuộc kiểm mã (phần bằng chứng DPoP, `ath`, ở T149, đợt 2), sổ đối tác trong bộ nhớ đệm, `PROFILE_OUTDATED`, kiểm phạm vi, luật gửi đối tác chiều kéo — backend/src/cuunan/interop/auth.py, backend/src/cuunan/interop/registry.py — DoD: T053, T060 xanh
- [ ] T064 [US3] [GĐ2+] [Vai B] [~2.5h] Bộ chiếu dựng trả lời chỉ từ danh sách cho phép, làm tròn vị trí (`luoi_100m` lưới 0,001°, `tam_xa` tâm xã của F08), kiểm bằng mô hình cấm trường lạ — backend/src/cuunan/interop/projection.py — DoD: T055 xanh
- [ ] T065 [US3] [GĐ2+] [Vai B] [~2h] Điểm `GET /interop/v1/incidents` (trang theo con trỏ), `/incidents/{id}`, `/sitreps/latest`, `/cap/latest`, `/calls` theo contracts/partner-api.md mục 2 — backend/src/cuunan/interop/api.py — DoD: T056 xanh; phần điểm vào của T055 xanh
- [ ] T066 [US3] [GĐ2+] [Vai B] [~2h] Thùng thẻ theo (đối tác, phạm vi) trong bộ nhớ, bản Postgres cập nhật nguyên tử; tiêu đề `Retry-After`, `RateLimit`, `RateLimit-Policy` — backend/src/cuunan/interop/ratelimit.py — DoD: T057 xanh
- [ ] T067 [US3] [GĐ2+] [Vai B] [~2.5h] Dựng xong trả lời rồi ghi một dòng, ghi thành công mới gửi mã trạng thái và thân (chuỗi `interop`, hàm băm của F02 ở `backend/src/cuunan/ledger/ledger.py`), 503 không có dữ liệu đối tác khi ghi lỗi, neo `INTEROP:CALL_LOG_ANCHOR` lúc 00:00 và lúc xuất, lệnh `cuunan-interop calls verify`, điểm `GET /api/interop/calls`, `POST /api/interop/calls/verify` — backend/src/cuunan/interop/calllog.py, backend/src/cuunan/interop/console_api.py — DoD: T058 xanh, gồm ca hồi quy kho ghi sổ thất bại thì phản hồi đầu tiên phía khách là 503
- [ ] T068 [US3] [GĐ2+] [Vai B] [~1.5h] Danh sách mã lỗi đóng với câu tiếng Việt của contracts/partner-api.md mục 3; lỗi 401, 403 (trừ `RATE_LIMITED`) ghi `AUTH:TU_CHOI` với tác nhân đối tác — backend/src/cuunan/interop/problem.py — DoD: phần khuôn lỗi của T059 xanh
- [ ] T069 [US3] [GĐ2+] [Vai B] [~1.5h] `cuunan-interop openapi` ghi đặc tả của riêng giao diện cho đối tác; tệp công bố đầu tiên; khung tiêu đề `Deprecation`, `Sunset` cho phiên bản sau — docs/lien-thong/openapi-interop-v1.json, backend/src/cuunan/interop/cli.py — DoD: T059 xanh
- [ ] T070 [US3] [GĐ2+] [Vai B] [~2h] Hướng dẫn cho kỹ sư của đối tác (sinh khóa, đăng ký khóa công khai, lấy mã, DPoP, kiểm chữ ký bản tin, gồm cách tách từng `alert` ra khỏi gói EDXL-DE trước khi kiểm, và chữ ký đường truyền) kèm tệp ví dụ chạy được với bản giả lập — docs/lien-thong/huong-dan-doi-tac.md, docs/lien-thong/vi-du-doi-tac.py — DoD: `test_partner_guide_example_runs` (backend/tests/interop/test_partner_guide.py) xanh
- [ ] T071 [US3] [GĐ2+] [Vai D] [~2h] Thẻ "Sổ lời gọi" trong màn quản trị liên thông: lọc theo đối tác, khóa, mã lỗi, khoảng thời gian; nút "Kiểm chuỗi" — web/src/components/interop/call-log.tsx — DoD: T061 xanh

---

## Phase 6: User Story 4 — Thẻ chuyển giao gửi tổng đài 113 sau người duyệt [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: thẻ trung lập `handoff/v1` qua đồ thị có điểm dừng chờ chỉ huy duyệt, luật gửi đối tác, hộp thư đi có khóa chống
trùng và chữ ký đường truyền; nút gọi 113 không bao giờ chờ.

**Kiểm thử độc lập**: như spec User Story 4.

### Kiểm thử

- [x] T072 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử luồng thẻ trên bản giả lập 113 (đỏ): chưa duyệt thì bản giả lập không nhận gì; `truc_xa` duyệt bị 403; chỉ huy duyệt thì thẻ tới; khóa trong thân thẻ chỉ gồm khóa bắt buộc và trường của hồ sơ; chạy lại đồ thị sau `interrupt()` (kể cả tiến trình chết trước khi lưu điểm khôi phục) với cùng `Idempotency-Key` thì bản giả lập nhận đúng một gói — backend/tests/interop/test_handoff_flow.py — DoD: `test_handoff_sent_only_after_approval_and_policy`, `test_resume_after_interrupt_sends_once` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): chạy trên bản giả lập trong tiến trình; người chỉ huy duyệt ở hàng chờ của F18 thay cho đồ thị riêng, tắt máy giữa lúc duyệt và lúc gửi vẫn chỉ một thẻ — bằng chứng: backend/tests/interop/test_handoff_flow.py, backend/tests/interop/test_handoff_restart.py, backend/tests/interop/test_interop_api.py
- [ ] T073 [P] [US4] [GĐ2+] [Vai B] [~1.5h] Viết kiểm thử POL-019 (đỏ): một ca cho mỗi dòng của contracts/partner-adapters.md mục 6, ca biên về thứ tự (thiếu duyệt kèm trường lạ ra `CHAN`, không phải `HOI_NGUOI`), `actor_kind = partner` với `direction = day` ra `CHAN`, payload tự khai `approver_role = chi_huy` mà kho không có bản duyệt ra `HOI_NGUOI`, và thẻ có trường nhạy cảm (`vulnerable`, `message_text_redacted`) mà người duyệt chưa đánh dấu ra `HOI_NGUOI` (dòng 13) — backend/tests/policy/test_pol_019_gui_doi_tac.py — DoD: `test_rule_rows_in_order` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; có kiểm thử cho các dòng mà bản cắt gọn dùng (backend/tests/policy/test_pol_019_gui_doi_tac.py); các dòng về hồ sơ, thỏa thuận, kênh lấy theo yêu cầu chưa có
- [ ] T074 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử xem trước (đỏ): danh sách trường của bản xem trước bằng khóa của bản bản giả lập nhận (trừ số liên lạc); gửi khi chưa duyệt bị luật trả `HOI_NGUOI`; người duyệt là mô hình hay hệ thống bị `CHAN`; thẻ có mã nơi nhận không có trong `handoff_target_codes` của hồ sơ hiệu lực nào (ví dụ `UBND_XA`) thì `handoff-targets` trả danh sách rỗng, còn `CONG_AN_113` ánh xạ sang hồ sơ `tong_dai_113` — backend/tests/interop/test_handoff_flow.py — DoD: `test_preview_lists_exact_fields_and_needs_approver`, `test_unmapped_target_code_has_no_send_target` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; phần xem trước và người duyệt đã có (`test_preview_lists_exact_fields_and_needs_approver`); phần ánh xạ mã nơi nhận sang hồ sơ đối tác chưa có vì không có sổ đối tác
- [ ] T075 [P] [US4] [GĐ2+] [Vai E] [~2h] Viết kiểm thử số liên lạc (đỏ): hồ sơ cho phép và người duyệt đánh dấu thì số có trong bản bản giả lập nhận; quét `PartnerHandoff`, checkpoint của đồ thị, `interop_package`, `interop_package_content`, nhật ký và sổ lời gọi không thấy dáng số điện thoại, chỉ cờ `includes_contact`; `sha256` đã lưu và đã ghi nhật ký bằng băm của bản không có số; hồ sơ không cho thì điểm nơi nhận trả `allow_contact = false` và luật chặn bản gửi có số — backend/tests/interop/test_handoff_contact.py — DoD: `test_contact_only_with_agreement_and_flag` đỏ
- [ ] T076 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử trạng thái gửi về (đỏ): mã tiếp nhận và từng trạng thái lưu kèm giờ và nhãn nguồn; trạng thái và mức của sự vụ không đổi; trạng thái lùi trả 409 `CONFLICT` — backend/tests/interop/test_handoff_status.py — DoD: `test_partner_status_shown_not_applied` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; trạng thái có giờ, có nguồn, không đổi sự vụ, không đi lùi (backend/tests/interop/contract/test_partner_contract.py::test_partner_status_shown_not_applied); mã 409 cho đối tác gọi về chưa có vì không có cổng HTTP
- [ ] T077 [P] [US4] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử gửi lại (đỏ): bản giả lập ở chế độ `delay`, `down`; mọi lần gửi cùng `Idempotency-Key`; bản giả lập nhận một thẻ; hết 8 lượt thì thẻ `that_bai` kèm "chưa gửi được, hãy gọi", mỗi lần thử có một `INTEROP:DELIVERY_ATTEMPT`; thu hồi hay tạm dừng đối tác (hay thỏa thuận hết hạn) khi việc gửi đang chờ thì bản giả lập không nhận gói nào, việc gửi `that_bai` với `HO_SO_KHONG_HIEU_LUC` — backend/tests/interop/test_outbox.py — DoD: `test_retry_same_idempotency_key_then_call_hint` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; phần gửi lại cùng khóa, tám lượt rồi "Chưa gửi được, hãy gọi 113" đã có (backend/tests/interop/contract/test_partner_contract.py); phần thu hồi, tạm dừng đối tác chưa có
- [ ] T078 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử theo chế độ (đỏ), hai ca: OFFLINE thì bộ nối thật giữ việc gửi, giữ thứ tự, có mạng thì gửi tiếp; OFFLINE thì bộ nối giả lập trên `127.0.0.1` vẫn gửi; DEGRADED thì thẻ chuyển giao đi trước báo cáo — backend/tests/interop/test_outbox.py — DoD: `test_outbox_holds_offline_and_orders_degraded`, `test_outbox_simulator_still_sends_offline` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; bản giả lập vẫn gửi ở OFFLINE (mọi kiểm thử của thư mục chạy OFFLINE); bộ nối thật và thứ tự ở DEGRADED chưa có
- [x] T079 [P] [US4] [GĐ2+] [Vai E] [~1h] Viết kiểm thử trùng (đỏ): hai cán bộ cùng đề xuất một thẻ thì chỉ có một đề xuất chờ duyệt; sự vụ đổi vị trí sau khi gửi thì thẻ có `data_drift`, không tự gửi lại — backend/tests/interop/test_handoff_flow.py — DoD: `test_double_submit_one_proposal`, `test_data_drift_flag` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): hai người cùng đề xuất thì một thẻ; vị trí đổi sau khi gửi thì có `data_drift` và không tự gửi lại — bằng chứng: backend/tests/interop/test_handoff_flow.py
- [ ] T080 [P] [US4] [GĐ2+] [Vai D] [~1.5h] Viết kiểm thử giao diện (đỏ): nút gọi 113 hiện và bấm được khi đang gửi, gửi lỗi, chờ duyệt, và cả khi thẻ có mã nơi nhận không ánh xạ được (khi đó không có nút gửi điện tử); ghi nhận "đã gọi" độc lập; hộp xem trước có nhãn "theo thỏa thuận", mã tiếp nhận và trạng thái "theo 113"; chỉ huy duyệt thẻ trong hàng chờ cạnh đề xuất điều động — web/e2e/interop.spec.ts (ca "call button always visible", ca "handoff preview and status", ca "approve handoff in queue") — DoD: đỏ

### Cài đặt

- [ ] T081 [US4] [GĐ2+] [Vai B] [~2h] Luật POL-019 `GUI_DOI_TAC` theo contracts/partner-adapters.md mục 6 (số do sổ cấp mã ngày 10/12 của F18, câu hỏi Q3); bộ nạp ngữ cảnh đặt các khóa `profile_status`, `agreement_valid`, `allowed_field_names`, `allow_contact`, `accepts`, `incident_in_area`, `approver_role`, `sensitive_field_names`, `sensitive_ack` từ kho; đăng ký vào bộ máy luật; thêm dòng POL-019 vào `docs/POLICY.md` — backend/src/cuunan/policy/rules/pol_019_gui_doi_tac.py, docs/POLICY.md — DoD: T073 xanh; nâng `POLICY_VERSION`; `tests/policy/test_engine.py::test_hard_rules_still_hold_with_full_registry` vẫn xanh; kiểm thử của F18 vẫn xanh — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; luật đã chạy, `POLICY_VERSION` đã nâng, docs/POLICY.md có dòng mới; bộ nạp ngữ cảnh mới đặt nội dung thẻ và người duyệt, còn các khóa về hồ sơ và thỏa thuận chờ sổ đối tác
- [x] T082 [US4] [GĐ2+] [Vai B] [~2h] Dựng thân `handoff/v1` từ thẻ của F12 và sự vụ qua bộ chiếu; lược đồ JSON công bố với `additionalProperties: false` — backend/src/cuunan/interop/handoff.py, docs/lien-thong/handoff-v1.schema.json — DoD: phần danh sách trường của T074 xanh; thân mẫu hợp lệ theo lược đồ — Cập nhật 24/12 (Claude, Minh chưa rà): thân thẻ là bản cắt gọn bảy trường Vai A chọn ngày 24/12, dựng thẳng từ sự vụ; lược đồ sinh từ mã và được kiểm khớp — bằng chứng: docs/lien-thong/handoff-v1.schema.json, backend/tests/interop/test_handoff_schema.py, backend/tests/interop/test_handoff_flow.py
- [ ] T083 [US4] [GĐ2+] [Vai B] [~3h] Đồ thị `interop_handoff` theo contracts/handoff-v1.md mục 5 (`build`, `propose`, `interrupt()`, `approve`, `enqueue`) với checkpointer của F03; trạng thái chỉ giữ `contact_ref` và `includes_contact`; `interrupt()` ở nút riêng `await_approval`; `approve`, `enqueue` dùng khóa chống trùng cho bản ghi nhật ký (`handoff_id:approved`) và `INSERT … ON CONFLICT DO NOTHING` cho hộp thư đi — backend/src/cuunan/interop/graph_handoff.py — DoD: T072 xanh, gồm `test_resume_after_interrupt_sends_once`; phần checkpoint của T075 xanh
- [ ] T084 [US4] [GĐ2+] [Vai B] [~2.5h] Hộp thư đi theo contracts/partner-adapters.md mục 2: lấy dòng theo ưu tiên (`SKIP LOCKED` ở Postgres; `UPDATE … WHERE state='cho'` rồi kiểm số dòng bị đổi ở kho trong bộ nhớ và SQLite), lùi dần tối đa 60 giây, thẻ 8 lượt, báo cáo 24 giờ; `delivery_preconditions` (hàm thuần) trước mỗi lần gửi; bản ghi `INTEROP:DELIVERY_*`, `INTEROP:HANDOFF_SENT`, `INTEROP:HANDOFF_ACK`; bộ nối thật dừng khi OFFLINE, bộ nối giả lập vẫn chạy — backend/src/cuunan/interop/outbox.py — DoD: T077, T078 xanh
- [ ] T085 [US4] [GĐ2+] [Vai B] [~1h] Chữ ký thông điệp HTTP (RFC 9421, đợt 2, khi có đối tác thật) ký bằng khóa vận chuyển `van_chuyen` (không dùng khóa `that`) theo contracts/partner-adapters.md mục 3; thêm `http-message-signatures` vào nhóm `interop` — backend/src/cuunan/interop/httpsig.py, backend/pyproject.toml — DoD: ca chữ ký sai của T091 xanh; test_check_licenses.py xanh
- [ ] T086 [US4] [GĐ2+] [Vai B] [~1.5h] Bộ nối lấy số từ kho dữ liệu cá nhân trong `deliver()` khi `includes_contact`, điền `contact_phone` vào bản gửi rồi bỏ khỏi bộ nhớ; không ghi số ra nhật ký tiến trình — backend/src/cuunan/interop/adapters/base.py — DoD: T075 xanh
- [ ] T087 [US4] [GĐ2+] [Vai B] [~1.5h] `POST /interop/v1/handoffs/{handoff_id}/status`: chỉ đi tới, lưu `PartnerHandoffStatus`, sự kiện `handoff.status`, `INTEROP:HANDOFF_STATUS`; không gọi hàm chuyển trạng thái của F01 — backend/src/cuunan/interop/api.py — DoD: T076 xanh
- [ ] T088 [US4] [GĐ2+] [Vai B] [~1.5h] Điểm `/api/interop/handoff-targets`, `/handoffs/preview`, `/handoffs`, `/handoffs/{id}/approve`, `/reject`, `GET /handoffs/{id}` theo contracts/console-api.md mục 1 — backend/src/cuunan/interop/console_api.py — DoD: T074, T079 xanh
- [ ] T089 [US4] [GĐ2+] [Vai D] [~2.5h] Trong thẻ chuyển giao: nút "Gửi điện tử tới 113" cạnh nút gọi, chỉ hiện khi có hồ sơ hiệu lực mà mã nơi nhận của thẻ ánh xạ được (`handoff_target_codes`); hộp xem trước từng trường; ô "gửi kèm số liên lạc" chỉ khi thỏa thuận cho; ô đánh dấu riêng cho từng trường nhạy cảm (`vulnerable`, `message_text_redacted`) khi trường đó nằm trong bản gửi; chip trạng thái gửi, mã tiếp nhận, trạng thái "theo 113", dòng "thẻ đã gửi khác dữ liệu hiện tại" (thay đổi ở F12) — web/src/components/console/handoff-card.tsx, web/src/components/interop/handoff-send.tsx — DoD: ca "call button always visible", "handoff preview and status" của T080 xanh
- [ ] T090 [US4] [GĐ2+] [Vai D] [~1.5h] Thẻ chuyển giao chờ duyệt hiện cạnh đề xuất điều động, duyệt hay từ chối từng thẻ, ô số liên lạc khi được phép và ô đánh dấu trường nhạy cảm (thay đổi ở F14) — web/src/components/console/dispatch-view.tsx — DoD: ca "approve handoff in queue" của T080 xanh

---

## Phase 7: User Story 5 — Bản giả lập từng đối tác và kiểm thử hợp đồng [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: bốn bản giả lập cài phía đối tác của hợp đồng, có chế độ lỗi; một bộ kiểm thử hợp đồng chạy với bản giả lập và bản
thật; mọi dữ liệu mô phỏng mang nhãn; bộ nối thật chỉ chạy khi đủ điều kiện.

**Kiểm thử độc lập**: như spec User Story 5.

### Kiểm thử

- [ ] T091 [P] [US5] [GĐ2+] [Vai E] [~2h] Viết bộ kiểm thử hợp đồng theo contracts/partner-adapters.md mục 7, tham số `adapter` ∈ {`simulator`, `real`} cho bốn đối tác (đỏ): gói hợp lệ nhận mã; gửi lại cùng khóa nhận cùng mã; cùng `Idempotency-Key` mà khác `Content-Digest` nhận 422; các lần gửi lại giống nhau từng byte (kể cả khi có số liên lạc); thân bị sửa bị 401; gói hết hạn bị từ chối; `real` thiếu thông tin kết nối thì "bỏ qua" kèm lý do — backend/tests/interop/contract/test_partner_contract.py — DoD: `test_contract_sim_and_real_skip` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; có ca gửi lại cùng khóa, cùng khóa khác nội dung, thân bị sửa (backend/tests/interop/contract/test_partner_contract.py) cho một bàn trong tiến trình; chưa có bốn đối tác, HTTP và bản thật
- [x] T092 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử chế độ lỗi (đỏ): `delay` (hết giờ rồi thử lại), `reject` (thất bại hẳn), `duplicate`, `down` (thử tới hết lượt), `malformed` (thử lại một lần rồi thất bại) — backend/tests/interop/contract/test_partner_contract.py — DoD: `test_adapter_handles_each_fault` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): năm chế độ lỗi chạy trên bản giả lập trong tiến trình, không qua HTTP — bằng chứng: backend/tests/interop/contract/test_partner_contract.py
- [ ] T093 [P] [US5] [GĐ2+] [Vai E] [~1h] Viết kiểm thử nhãn (đỏ): mã tiếp nhận của bản giả lập có tiền tố `MP-`; trả lời có `X-Cuunan-Simulated: true`; bộ nối thật từ chối mã `MP-`; tệp xuất và thẻ ghi `simulated` — backend/tests/interop/test_simulated_labels.py — DoD: `test_simulated_labels_and_prefix` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; mọi mã, trạng thái, bản ghi, trả lời API có cờ `simulated`, mã có tiền tố `MP-113-`; phần tiêu đề HTTP và tệp xuất chưa có
- [ ] T094 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử điều kiện (đỏ): thiếu từng điều kiện của contracts/partner-adapters.md mục 4 thì bộ nối thật không tạo, thông báo có tên điều kiện, đối tác ở trạng thái `tat` — backend/tests/interop/test_real_adapter_guard.py — DoD: `test_real_adapter_start_conditions` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; chưa có bộ nối thật; xin kết nối thật thì POL-019 từ chối kèm lý do (backend/tests/interop/test_handoff_flow.py::test_real_mode_is_refused_with_a_clear_reason)
- [ ] T095 [P] [US5] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử đầu cuối (đỏ): chưa có kết nối thật, chạy bản giả lập 113 trên cổng ngẫu nhiên, luồng chuyển giao trả mã tiếp nhận `MP-113-` và trạng thái `da_nhan` về sau thời gian đã chia theo tốc độ — backend/tests/interop/test_sim113_flow.py — DoD: `test_handoff_flow_on_sim113` đỏ — Cập nhật 24/12 (Claude, Minh chưa rà): một phần; luồng đầu cuối chạy trên bản giả lập trong tiến trình (backend/tests/interop/test_interop_api.py), chưa chạy trên cổng riêng
- [ ] T096 [P] [US5] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): dải "Liên thông 113: mô phỏng" trên bàn trực; nhãn "mô phỏng" ở thẻ chuyển giao, màn đối tác, màn báo cáo khi bộ nối là bản giả lập — web/e2e/interop.spec.ts (ca "simulated band") — DoD: đỏ

### Cài đặt

- [ ] T097 [US5] [GĐ2+] [Vai B] [~2h] `PartnerAdapter`, `DeliveryReceipt`, `AdapterHealth`; sổ bộ nối chọn theo bảng `INTEROP_MODE` của contracts/partner-adapters.md mục 1; bộ nối thật gửi `handoff/v1` qua HTTPS — backend/src/cuunan/interop/adapters/base.py, backend/src/cuunan/interop/adapters/registry.py — DoD: kiểm thử chọn bộ nối theo từng ô của bảng xanh
- [ ] T098 [US5] [GĐ2+] [Vai E] [~3h] Bản giả lập 113 theo contracts/partner-adapters.md mục 5: kiểm chữ ký đường truyền, `Content-Digest`, lược đồ gói; mã `MP-113-`; 409 với cùng `Idempotency-Key` và cùng `Content-Digest`, 422 khi khác `Content-Digest`; gửi trạng thái về bằng khóa của chính nó sau 30, 120, 300 giây chia theo tốc độ — backend/src/cuunan/interop/sim/app.py — DoD: T095 xanh
- [ ] T099 [US5] [GĐ2+] [Vai E] [~2h] Bản giả lập 112, VNDMS, trung tâm điều hành tỉnh: tiền tố mã riêng, loại nội dung nhận theo hồ sơ (VNDMS và tỉnh chỉ nhận báo cáo, CAP, bản tổng quan) — backend/src/cuunan/interop/sim/partners.py — DoD: phần `sim` của T091 xanh cho cả bốn đối tác
- [ ] T100 [US5] [GĐ2+] [Vai E] [~1.5h] Chế độ lỗi `delay`, `reject`, `duplicate`, `down`, `malformed` bằng tham số `--fault` và điểm `POST /_sim/fault`; `GET /_sim/received`; hai điểm chỉ nghe `127.0.0.1` — backend/src/cuunan/interop/sim/app.py — DoD: T092 xanh
- [ ] T101 [US5] [GĐ2+] [Vai B] [~1.5h] Kiểm bốn điều kiện trước khi tạo bộ nối thật và in điều kiện thiếu; thêm biến `CUUNAN_INTEROP_*` của contracts/partner-adapters.md mục 4 vào `REAL_ADAPTER_VARS` (thay đổi ở F35) — backend/src/cuunan/interop/adapters/registry.py, backend/src/cuunan/drills/guard.py — DoD: T094, T093 xanh; test_guard.py của F35 xanh với biến mới
- [ ] T102 [US5] [GĐ2+] [Vai B] [~1h] Điểm `GET /api/interop/health`: mỗi đối tác có `reachable`, `last_ok_at`, `simulated` cho dải trên bàn trực — backend/src/cuunan/interop/console_api.py — DoD: kiểm thử: bản giả lập tắt thì `reachable = false`, `simulated = true`
- [ ] T103 [US5] [GĐ2+] [Vai D] [~1.5h] Dải "Liên thông 113: mô phỏng" và nhãn "mô phỏng" dùng `SimulatedLabel` của F41 ở thẻ, màn đối tác, màn báo cáo — web/src/components/interop/interop-band.tsx — DoD: T096 xanh

---

## Phase 8: User Story 6 — Hồ sơ đối tác gắn với thỏa thuận chia sẻ dữ liệu [GĐ2+] (Ưu tiên story: Cao)

**Mục tiêu**: hồ sơ đối tác đủ mục của thỏa thuận, kích hoạt bởi người thứ hai, phiên bản hóa, thu hẹp có hiệu lực ngay; mẫu
thỏa thuận sinh bảng trường từ danh mục của mã.

**Kiểm thử độc lập**: như spec User Story 6.

### Kiểm thử

- [ ] T104 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử hồ sơ (đỏ): thiếu từng mục bắt buộc (gồm điều khoản không chuyển ra nước ngoài) thì 422 kèm tên mục; hồ sơ mới ở `cho_kich_hoat` và mọi lời gọi của đối tác bị từ chối — backend/tests/interop/test_partner_registry.py — DoD: `test_profile_requires_all_agreement_items` đỏ
- [ ] T105 [P] [US6] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử kích hoạt (đỏ): người nhập tự kích hoạt bị 403; chỉ huy khác kích hoạt được; đổi phạm vi, trường, vùng hay hiệu lực tạo phiên bản mới; thu hẹp có hiệu lực ngay, mở rộng chỉ sau kích hoạt; khóa đối tác mới ở `cho_kich_hoat` bị từ chối cho tới khi chỉ huy khác kích hoạt, người thêm khóa tự kích hoạt bị 403; đổi `delivery_url` (hay `adapter`, `allow_contact`) phải kích hoạt lại — backend/tests/interop/test_partner_registry.py — DoD: `test_second_person_activation_and_versioning` đỏ
- [ ] T106 [P] [US6] [GĐ2+] [Vai E] [~1h] Viết kiểm thử mẫu thỏa thuận (đỏ): tệp đã commit trùng bản sinh từ danh mục trường; mẫu có đủ mục bắt buộc của hồ sơ — backend/tests/interop/test_agreement_template.py — DoD: `test_template_fields_generated_from_catalog` đỏ
- [ ] T107 [P] [US6] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): quản trị nhập hồ sơ, nút kích hoạt bị khóa với chính người nhập, chỉ huy khác kích hoạt, phiên bản mới hiện "chờ kích hoạt" — web/e2e/interop.spec.ts (ca "partner admin two-person activation") — DoD: đỏ

### Cài đặt

- [ ] T108 [US6] [GĐ2+] [Vai B] [~2.5h] Thỏa thuận, hồ sơ và phiên bản, tính `narrowing` (data-model.md mục 2.1), quy tắc kích hoạt hồ sơ và khóa đối tác (`cho_kich_hoat`), tạm dừng, thu hồi; bản ghi `INTEROP:PARTNER_*` gồm `INTEROP:PARTNER_KEY_ACTIVATED` — backend/src/cuunan/interop/registry.py — DoD: T104, T105 xanh
- [ ] T109 [US6] [GĐ2+] [Vai B] [~1.5h] Điểm quản trị theo contracts/console-api.md mục 3 (thỏa thuận, hồ sơ, phiên bản, kích hoạt, tạm dừng, thu hồi, khóa của đối tác và kích hoạt khóa) — backend/src/cuunan/interop/console_api.py — DoD: phần điểm vào của T104, T105 xanh
- [ ] T110 [US6] [GĐ2+] [Vai B] [~2h] `cuunan-interop agreement-template` và mẫu thỏa thuận: mục đích, cơ sở pháp lý, bảng trường sinh từ danh mục, thời hạn lưu, điều khoản không chuyển tiếp ra nước ngoài và không đưa vào dịch vụ AI đặt ở nước ngoài, an ninh, trách nhiệm, đầu mối; dòng "chưa duyệt pháp lý" — docs/lien-thong/mau-thoa-thuan.md, backend/src/cuunan/interop/cli.py — DoD: T106 xanh
- [ ] T111 [US6] [GĐ2+] [Vai D] [~3h] Màn "Đối tác liên thông": hồ sơ và phiên bản, kích hoạt người thứ hai, khóa của đối tác, tạm dừng, thu hồi; nơi đặt các thẻ khóa ký, sổ lời gọi, bản đồ tình nguyện — web/src/app/(console)/quan-tri/lien-thong/page.tsx, web/src/components/interop/partner-admin.tsx — DoD: T107 xanh

---

## Phase 9: User Story 7 — Nhập bản đồ cứu hộ tình nguyện [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: mỗi dòng của tệp bản đồ thành tin gốc qua cổng tiếp nhận, nhập lại không tạo tin mới, dòng bản đồ là nguồn gián tiếp,
che số và đi theo đợt.

**Kiểm thử độc lập**: như spec User Story 7.

### Kiểm thử

- [ ] T112 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử nhập (đỏ): mỗi dòng của tệp mẫu thành một tin gốc kênh `ban_do_tinh_nguyen` có nhãn nguồn; dòng trùng một tin trực tiếp của S1 được gộp — backend/tests/interop/test_volunteer_import.py — DoD: `test_csv_rows_become_raw_messages_and_fuse` đỏ
- [ ] T113 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử báo cáo nhập (đỏ): dòng thiếu cả nội dung lẫn vị trí, tọa độ sai, hình khác điểm trong GeoJSON bị từ chối kèm lý do; số nhận, trùng, từ chối đúng; nguồn chưa có điều khoản trả 422 — backend/tests/interop/test_volunteer_import.py — DoD: `test_import_report_rejections_and_terms` đỏ
- [ ] T114 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử nhập lại (đỏ): nhập lại cùng tệp không tạo tin mới; bản sửa vài dòng tạo tin mới có `source_ref` trỏ tin cũ — backend/tests/interop/test_volunteer_import.py — DoD: `test_reimport_idempotent_and_updates` đỏ
- [ ] T115 [P] [US7] [GĐ2+] [Vai C] [~1.5h] Viết kiểm thử độ tin cậy (đỏ): dòng bản đồ tính là nguồn gián tiếp, bảng bằng chứng ghi tên nguồn và mức; mức `thap` không hạ mức hay loại ca P1 có dòng bản đồ; một dòng bản đồ chỉ vào `SourceTally.indirect` đúng một lần (không vào `excluded`), không đếm hai lần khi cùng sự vụ có tin trực tiếp hay khi nhập lại cùng tệp — backend/tests/interop/test_volunteer_credibility.py — DoD: `test_volunteer_row_indirect_source_not_lowering_p1`, `test_volunteer_row_counted_once` đỏ
- [ ] T116 [P] [US7] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử dữ liệu cá nhân và nhịp (đỏ): số trong dòng bị che như mọi kênh; thư mục trạng thái không có tệp gốc, chỉ mã băm; với đồng hồ tiêm vào, dòng vào hàng theo đợt 50 dòng mỗi 10 giây và tin trực tiếp gửi giữa hai đợt được xử lý trước đợt sau; dòng bản đồ không bao giờ tới mô hình đám mây (`test_volunteer_rows_never_reach_cloud_llm`); `received_at` của dòng là giờ máy chủ và giờ trong tệp nằm ở `source_time`; dòng ngoài `OperatingArea` bị từ chối `ngoai_dia_ban`; tin trực tiếp đến giữa lúc nhập 1.000 dòng có thời gian từ lúc nhận tới lúc xếp mức tăng không quá 10 giây so với khi không nhập `[Mục tiêu]` — backend/tests/interop/test_volunteer_import.py — DoD: `test_volunteer_pii_masked_file_not_stored_batched`, `test_live_message_not_delayed_by_import`, `test_volunteer_rows_never_reach_cloud_llm` đỏ
- [ ] T117 [P] [US7] [GĐ2+] [Vai E] [~1h] Viết kiểm thử SC-006 (đỏ, đánh dấu `slow`): nhập tệp 1.000 dòng xong trong ≤ 5 phút `[Mục tiêu]` theo nhịp mặc định; nhập lại cùng tệp cho 0 tin mới — backend/tests/interop/test_volunteer_perf.py — DoD: `test_import_1000_rows_under_5_min` đỏ
- [ ] T118 [P] [US7] [GĐ2+] [Vai D] [~1h] Viết kiểm thử giao diện (đỏ): chọn nguồn, tải tệp, thấy tiến độ và báo cáo nhập; sự vụ có dòng bản đồ hiện nhãn "Bản đồ tình nguyện" kèm mức — web/e2e/interop.spec.ts (ca "volunteer import report") — DoD: đỏ

### Cài đặt

- [ ] T119 [US7] [GĐ2+] [Vai C] [~1.5h] Loại bằng chứng `ban_do_tinh_nguyen` của F10: `weight` 0, tính một nguồn gián tiếp (`SourceTally.indirect`) với khóa là mã nguồn bản đồ, không gắn `is_reshare`; `detail` ghi tên nguồn và mức; điểm C thấp hơn không hạ P1 (thay đổi ở F10, câu hỏi Q7; giữ loại bằng chứng mới, không dùng `is_reshare`) — backend/src/cuunan/fusion/evidence.py — DoD: T115 xanh, gồm `test_volunteer_row_counted_once`; dòng bản đồ không vào `SourceTally.excluded`; kiểm thử của F10 vẫn xanh
- [ ] T120 [US7] [GĐ2+] [Vai B] [~2.5h] Bộ đọc CSV (có hoặc không BOM, đoán dấu phân cách) và GeoJSON điểm, ánh xạ cột, chuẩn hóa dòng, khóa chống trùng, lý do từ chối — backend/src/cuunan/interop/volunteer.py — DoD: T113 xanh
- [ ] T121 [US7] [GĐ2+] [Vai B] [~2h] Chạy nhập: lọc theo `OperatingArea` (`ngoai_dia_ban`), gửi `IntakeItem` (`received_at` giờ máy chủ, `source_time` từ tệp, `process_rank = 2` theo việc nhờ F05) vào `accept()` của F05 theo đợt, báo cáo nhập, `INTEROP:VOLUNTEER_IMPORTED`, chỉ giữ mã băm tệp — backend/src/cuunan/interop/volunteer.py — DoD: T112, T114, T116 xanh
- [ ] T122 [US7] [GĐ2+] [Vai B] [~1h] Điểm `/api/interop/volunteer-sources`, `/volunteer-imports` theo contracts/console-api.md mục 4; chỉ `quan_tri` đặt mức; `INTEROP:VOLUNTEER_SOURCE_SET` — backend/src/cuunan/interop/console_api.py — DoD: phần điểm vào của T113 xanh
- [ ] T123 [US7] [GĐ2+] [Vai E] [~2h] Tệp bản đồ tổng hợp cho S1 (CSV và GeoJSON, 120 dòng: dòng chép lại tin của S1, dòng thiếu dữ liệu, dòng có số trong dải `0900000xxx`) và hồ sơ nguồn ghi "tổng hợp cho kịch bản S1" — data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.csv, data/scenarios/S1-dong-dak-lak-2025-11/volunteer_map.geojson, data/reference/volunteer_sources/s1-ban-do-mau.json — DoD: `python data/tools/check_scenario.py data/scenarios/S1-dong-dak-lak-2025-11` đạt; hook dữ liệu không cảnh báo
- [ ] T124 [US7] [GĐ2+] [Vai B] [~1.5h] Kéo tệp từ địa chỉ của nguồn mỗi 10 phút khi `quan_tri` bật, chỉ ở ONLINE, dùng `ETag` (GĐ3) — backend/src/cuunan/interop/volunteer.py — DoD: kiểm thử: không kéo ở DEGRADED, OFFLINE; trả 304 thì không nhập
- [ ] T125 [US7] [GĐ2+] [Vai D] [~2h] Thẻ "Bản đồ tình nguyện": hồ sơ nguồn, tải tệp, tiến độ, báo cáo nhập; nhãn nguồn trong bảng bằng chứng — web/src/components/interop/volunteer-import.tsx — DoD: T118 xanh

---

## Phase 10: User Story 8 — Nhận ca đối tác chuyển về xã [GĐ2+] (Ưu tiên story: Trung bình)

**Mục tiêu**: ca của tổng đài thành tin gốc kênh đối tác qua cổng tiếp nhận, có mã phiếu và chống trùng; đối tác không đặt mức,
trạng thái hay đội.

**Kiểm thử độc lập**: như spec User Story 8.

### Kiểm thử

- [ ] T126 [P] [US8] [GĐ2+] [Vai E] [~1.5h] Viết kiểm thử ca chuyển về (đỏ): bản giả lập 112 gửi ca trong vùng; ca thành tin gốc kênh `doi_tac` có nhãn tên đối tác, qua trích xuất, gộp với tin Zalo của S1, xếp mức; trả `ticket_code`; gửi lại cùng `partner_ref` trả `duplicate: true` và mã cũ — backend/tests/interop/test_referrals.py — DoD: `test_referral_becomes_raw_message_with_ticket` đỏ
- [ ] T127 [P] [US8] [GĐ2+] [Vai E] [~1h] Viết kiểm thử từ chối (đỏ): ca ngoài vùng 403 `OUT_OF_AREA`; không có phạm vi 403 `SCOPE_MISSING`; có `priority`, `state` hay `team_id` thì 422 `FIELD_FORBIDDEN`; ca có dấu hiệu tính mạng vẫn lên P1 theo sàn; ca đối tác chuyển về không tới mô hình đám mây khi thỏa thuận không cho (`allow_cloud_extraction = false`) — backend/tests/interop/test_referrals.py — DoD: `test_referral_rejections_and_p1_floor`, `test_referral_not_sent_to_cloud_llm_by_default` đỏ
- [ ] T128 [P] [US8] [GĐ2+] [Vai D] [~0.5h] Viết kiểm thử giao diện (đỏ): ca chuyển về hiện nhãn kênh "112 chuyển" trên hàng đợi sự vụ — web/e2e/interop.spec.ts (ca "partner referral badge") — DoD: đỏ

### Cài đặt

- [ ] T129 [US8] [GĐ2+] [Vai B] [~2h] `POST /interop/v1/referrals`: `ReferralIn` vào `accept()` của F05 kênh `doi_tac`, số vào kho dữ liệu cá nhân qua F05, trả mã phiếu, `INTEROP:REFERRAL_RECEIVED`; xã có nút biên thì chuyển theo đường đồng bộ của F34 — backend/src/cuunan/interop/referrals.py — DoD: T126, T127 xanh
- [ ] T130 [US8] [GĐ2+] [Vai D] [~1h] Nhãn kênh đối tác (tên đối tác) trên hàng đợi và chi tiết sự vụ (thay đổi ở F12) — web/src/components/console/channel-badge.tsx — DoD: T128 xanh

---

## Phase 11: User Story 9 — Công cụ chỉ đọc cho tác tử của đối tác [GĐ2+] (Ưu tiên story: Thấp)

**Mục tiêu**: máy chủ công cụ dùng lại mã truy cập, bộ chiếu, luật và sổ lời gọi; chỉ công cụ đọc, không văn bản tự do. Dựng và
kiểm trên bản giả lập ở GĐ2, bật cho đối tác ở GĐ4.

**Kiểm thử độc lập**: như spec User Story 9.

### Kiểm thử

- [ ] T131 [P] [US9] [GĐ2+] [Vai E] [~2h] Viết kiểm thử máy chủ công cụ (đỏ): mã không có `mcp.tools` bị từ chối; liệt kê đúng ba công cụ đọc; kết quả chỉ có trường của hồ sơ; mỗi lần gọi có một dòng sổ lời gọi `route = mcp:<tên công cụ>`; siêu dữ liệu tài nguyên được bảo vệ trỏ về điểm cấp mã — backend/tests/interop/test_mcp.py — DoD: `test_mcp_tools_read_only_in_scope` đỏ
- [ ] T132 [P] [US9] [GĐ2+] [Vai C] [~1h] Viết kiểm thử kết quả (đỏ): kết quả của ba công cụ trên S1 không chứa chuỗi nào của văn bản tin gốc dài từ 12 ký tự; mọi kết quả có `notice` cố định — backend/tests/interop/test_mcp.py — DoD: `test_mcp_results_structured_with_notice` đỏ

### Cài đặt

- [ ] T133 [US9] [GĐ2+] [Vai B] [~3h] Máy chủ công cụ theo contracts/partner-api.md mục 5, truyền qua HTTP có luồng ở `/interop/v1/mcp`, dùng lại xác thực, bộ chiếu, luật chiều kéo và sổ lời gọi; thêm `mcp` vào nhóm riêng `interop-mcp`, liệt kê các gói nó kéo theo (httpx, starlette, uvicorn, jsonschema…) kèm giấy phép và chạy `tools/check_licenses.py` trên cây phụ thuộc đầy đủ trước khi bật — backend/src/cuunan/interop/mcp.py, backend/pyproject.toml — DoD: T131, T132 xanh; test_check_licenses.py xanh trên cây đầy đủ

---

## Phase 12: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T134 [GĐ2+] [Vai B] [~2.5h] Các bảng `interop_*` của data-model.md mục 4 (gồm bảng con `interop_package_content`), trình kích hoạt chặn sửa, xóa `interop_call_log`, chỉ mục một phần cho hộp thư đi và hồ sơ hiệu lực — infra/db/schema.sql — DoD: test_schema_sql.py xanh với bảng mới
- [ ] T135 [P] [GĐ2+] [Vai B] [~1.5h] Kiểm thử trên Postgres (đánh dấu `postgres`): sửa hay xóa dòng sổ lời gọi bị từ chối; hai tiến trình (subprocess thật) gửi cùng lúc không gửi trùng một dòng, nhật ký quyết định chỉ có một chuỗi băm và `handoff.status` nhận ở tiến trình đối tác tới được bàn trực — điều kiện để tách tiến trình (research.md R-10); thùng giới hạn tốc độ đúng khi hai tiến trình cùng trừ — backend/tests/interop/test_interop_postgres.py — DoD: xanh khi có Postgres, bỏ qua khi không
- [ ] T136 [GĐ2+] [Vai B] [~1.5h] Profile `interop` của gói triển khai: `cuunan-api` (đã gắn ứng dụng đối tác) và một bản giả lập (`cuunan-interop serve` chỉ khi đã tách tiến trình), tệp khóa gắn từ ngoài kho mã với quyền chỉ đọc (thay đổi ở F27) — infra/docker-compose.yml — DoD: `docker compose -f infra/docker-compose.yml --profile interop config` hợp lệ
- [x] T137 [GĐ2+] [Vai B] [~0.5h] Thêm các loại bản ghi `INTEROP:*` của data-model.md mục 7 vào bảng loại bản ghi của tài liệu tổng thể, tới khi chủ F02 đưa vào danh mục (câu hỏi Q5) — docs/tong-the/02-kien-truc.md — DoD: bảng mục 6.1 có đủ các dòng `INTEROP:*` — Cập nhật 24/12 (Claude, Minh chưa rà): bảng mục 6.1 có đủ các dòng, ghi rõ loại nào mã đã ghi — bằng chứng: docs/tong-the/02-kien-truc.md
- [ ] T138 [GĐ2+] [Vai A] [~0.5h] Khai báo sử dụng AI cho F36; phần "Phụ thuộc" ghi các gói của nhóm `interop` kèm giấy phép và thông báo bản quyền của lược đồ OASIS — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng F36 và đủ các gói
- [ ] T139 [P] [GĐ2+] [Vai E] [~1.5h] Kiểm hiệu năng: ký một bản CAP ≤ 200 ms, kiểm lược đồ một gói ≤ 1 giây, chiếu 100 sự vụ ≤ 100 ms `[Mục tiêu]`; thẻ đã duyệt có mã tiếp nhận trong ≤ 10 giây ở p95 trên bản giả lập (SC-005) — backend/tests/interop/test_interop_perf.py — DoD: `test_handoff_ack_p95_under_10s` xanh; số đo ghi vào quickstart.md
- [ ] T140 [GĐ2+] [Vai E] [~1h] Chạy lại toàn bộ quickstart.md ở chế độ OFFLINE, sửa lệnh sai — specs/036-interop-112-113/quickstart.md — DoD: mọi lệnh chạy được, kết quả khớp mô tả
- [ ] T141 [GĐ2+] [Vai A] [~2h] Thỏa thuận đầu tiên với trung tâm điều hành tỉnh thí điểm (GĐ3): ký theo mẫu đã duyệt, nhập hồ sơ thật, người thứ hai kích hoạt — specs/036-interop-112-113/quickstart.md — DoD: hồ sơ `hieu_luc` với mã băm bản đã ký; quickstart ghi ngày
- [ ] T142 [GĐ2+] [Vai E] [~2h] Chạy bộ kiểm thử hợp đồng với môi trường thử của đối tác thật đầu tiên — backend/tests/interop/contract/test_partner_contract.py — DoD: phần `real` của T091 chạy (không "bỏ qua") và xanh; kết quả ghi vào quickstart.md
- [ ] T143 [GĐ2+] [Vai B] [~4h] Bộ chuyển đổi `handoff/v1` sang chuẩn kết nối của tổng đài 113 khi Q1 có câu trả lời (GĐ4); luồng duyệt, luật, nhật ký, bộ lọc trường không đổi — backend/src/cuunan/interop/adapters/tong_dai_113.py — DoD: phần `real` của T091 cho 113 xanh với môi trường thử của 113
- [ ] T144 [GĐ2+] [Vai A] [~1h] Đưa luồng chia sẻ dữ liệu cho đối tác (đọc qua giao diện, thẻ chuyển giao có trường nhạy cảm và vị trí chính xác, ca chuyển về, bản đồ tình nguyện, điều khoản không chuyển ra nước ngoài) vào hồ sơ đánh giá tác động (DPIA) của F28 (việc nhờ F28) — specs/036-interop-112-113/data-model.md — DoD: DPIA của F28 có mục luồng chia sẻ với đối tác kèm đường dẫn bình luận trên PR của F28, hoặc ghi "chưa có" kèm ngày hỏi lại
- [ ] T145 [GĐ2+] [Vai A] [~3h] Lập hồ sơ đề xuất cấp độ an toàn hệ thống thông tin (Nghị định 85/2016/NĐ-CP, TCVN 11930:2017; đề án ghi "cấp độ 3") trước khi kích hoạt đối tác thật — docs/lien-thong/ho-so-cap-do-an-toan.md — DoD: tệp có phạm vi hệ thống, cấp độ đề xuất và danh sách biện pháp kèm người duyệt, hoặc ghi "chưa lập" và không kích hoạt đối tác thật (T141)
- [ ] T146 [GĐ2+] [Vai A] [~1h] Hỏi đơn vị vận hành LGSP của tỉnh về kết nối trực tiếp hay qua LGSP/NDXP (Q11), và hỏi đơn vị vận hành VNDMS có nhận EDXL-SitRep không — specs/036-interop-112-113/research.md — DoD: Q11 có câu trả lời ghi ngày, hoặc "chưa có" kèm ngày hỏi lại; giả định mặc định giữ nguyên tới khi có
- [ ] T147 [P] [US3] [GĐ2+] [Vai E] [~1h] Viết kiểm thử DPoP (đỏ; đợt 2, khi có đối tác thật): `cnf.jkt` bằng dấu khóa; bằng chứng DPoP ký bằng khóa khác, mã dùng không kèm DPoP bị từ chối đúng mã lỗi `DPOP_INVALID` và vào sổ lời gọi — backend/tests/interop/test_partner_auth.py — DoD: `test_token_bound_to_key` đỏ
- [ ] T148 [US3] [GĐ2+] [Vai B] [~1h] Kiểm bằng chứng DPoP ở `POST /interop/v1/oauth/token` (bước 5 của contracts/partner-api.md mục 1), cấp mã `token_type = DPoP` có `cnf.jkt` (đợt 2) — backend/src/cuunan/interop/auth.py — DoD: phần cấp mã của T147 xanh
- [ ] T149 [US3] [GĐ2+] [Vai B] [~1h] Kiểm bằng bằng chứng DPoP (`ath`) mỗi yêu cầu ở phụ thuộc kiểm mã (đợt 2) — backend/src/cuunan/interop/auth.py — DoD: T147 xanh
- [ ] T150 [US4] [GĐ2+] [Vai B] [~1h] `Content-Digest` (RFC 9530) và `Idempotency-Key` cho mọi yêu cầu đẩy tới đối tác, đi trên TLS, theo contracts/partner-adapters.md mục 3 (đợt 1; chữ ký thông điệp HTTP ở T085, đợt 2) — backend/src/cuunan/interop/digest.py — DoD: ca thân bị sửa của T091 xanh

---

## Lịch theo mốc

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

Không có việc GĐ0: F36 thuộc GĐ2+.

### GĐ1 (13/12 → 07/01)

Không có việc GĐ1: Chung kết chỉ có thẻ chuyển giao gọi tay của F12 và bản CAP chưa ký của F17.

### GĐ2+ (sau Chung kết)

Đợt 1 (GĐ2, mọi đối tác là bản giả lập, khóa ký thí điểm, chạy trên một máy; đã gồm spike T006 4–6 giờ ở đầu đợt, giờ của đợt 1 là
ước lượng chưa qua spike): nền tảng, ký số và kiểm chữ ký, EDXL-SitRep và gói EDXL-DE, giao diện cho đối tác (mã `Bearer` ngắn hạn
trên TLS, chưa DPoP), thẻ chuyển giao có duyệt (`Content-Digest`, `Idempotency-Key`, chưa chữ ký thông điệp HTTP), bản giả lập 113 và kiểm
thử hợp đồng, hồ sơ đối tác và mẫu thỏa thuận, nhập bản đồ tình nguyện từ tệp, kiểm hiệu năng.

F36 có việc ở GĐ2 dù `docs/tong-the/07-cau-hoi-mo.md` (dòng 28) đặt F36 ở GĐ4 với điều kiện chuẩn kết nối được công bố (Q5): phần đợt 1 chỉ
cần bản giả lập, bản CAP ký thí điểm và giao diện cho đối tác dựng trên laptop, không cần chuẩn của 113; phần cần đối tác hay chuẩn thật ở
đợt 2. Nhờ Minh sửa dòng đó thành "đợt 1 từ GĐ2 (bản giả lập), đợt 2 từ GĐ4 khi có chuẩn kết nối" (việc nhờ Minh, chủ tài liệu tổng thể; không sửa ở gói này).

- T001 · Vai A · ~1h · gửi điểm chạm F01, F02, F10, F17, F18, F26
- T002 · Vai A · ~1h · hỏi chuẩn kết nối 113
- T006 · Vai E · ~4h · spike: ký, nhúng, kiểm lược đồ ngoại tuyến; đọc lược đồ chính thức, chốt lực lượng
- T151 · Vai E · ~2h · đo thời gian nạp lược đồ, chốt lại giờ
- T007 · Vai B · ~2h · kiểm thử hợp đồng (đỏ)
- T008 · Vai B · ~1h · kiểm thử danh mục trường (đỏ)
- T009 · Vai B · ~1.5h · kiểm thử tách tiến trình (đỏ)
- T010 · Vai B · ~1.5h · kiểm thử lược đồ (đỏ)
- T011 · Vai B · ~1.5h · kiểm thử quyền liên thông (đỏ)
- T012 · Vai B · ~2.5h · hợp đồng
- T013 · Vai B · ~1.5h · danh mục trường
- T014 · Vai B · ~1h · cấu hình
- T015 · Vai B · ~1h · nhóm phụ thuộc interop
- T016 · Vai B · ~1.5h · dòng lệnh cuunan-interop
- T017 · Vai B · ~2.5h · ứng dụng cuunan-interop
- T018 · Vai B · ~2.5h · kho liên thông
- T019 · Vai B · ~2h · chép lược đồ OASIS, bộ kiểm
- T020 · Vai B · ~1.5h · thay đổi F01: tác nhân, kênh, hành động
- T021 · Vai B · ~1.5h · dòng quyền F26
- T022 · Vai B · ~1h · sự kiện cho bàn trực
- T023 · Vai E · ~2.5h · khung kiểm thử liên thông
- T024 · Vai E · ~1.5h · hồ sơ đối tác mô phỏng
- T025 · Vai E · ~2h · bộ ca kiểm chữ ký
- T026 · Vai B · ~2h · kiểm thử ký và kiểm (đỏ)
- T027 · Vai B · ~1.5h · kiểm thử chỉ ký bản đã duyệt (đỏ)
- T028 · Vai B · ~1.5h · kiểm thử xoay khóa (đỏ)
- T029 · Vai B · ~1h · kiểm thử thu hồi khóa ký (đỏ)
- T030 · Vai B · ~1h · kiểm thử khóa thí điểm, kiểm không mạng (đỏ)
- T031 · Vai D · ~1h · kiểm thử giao diện ký số (đỏ)
- T032 · Vai B · ~2.5h · giao diện Signer, khóa thí điểm
- T033 · Vai B · ~2.5h · ký bản CAP
- T034 · Vai B · ~2.5h · công cụ kiểm chữ ký
- T035 · Vai B · ~2h · vòng đời khóa ký, bộ khóa công bố
- T036 · Vai B · ~1.5h · điểm nội bộ ký số
- T037 · Vai D · ~1.5h · nút tải CAP đã ký (F17)
- T038 · Vai D · ~1.5h · màn khóa ký của đơn vị
- T039 · Vai E · ~2h · bộ ca EDXL
- T040 · Vai B · ~1.5h · kiểm thử EDXL-SitRep hợp lệ (đỏ)
- T041 · Vai B · ~1.5h · kiểm thử số khớp bản duyệt (đỏ)
- T042 · Vai B · ~1.5h · kiểm thử phần đầu gói (đỏ)
- T043 · Vai B · ~1h · kiểm thử gói bản tổng quan (đỏ)
- T044 · Vai B · ~1h · kiểm thử nội dung sai lược đồ (đỏ)
- T045 · Vai E · ~1h · kiểm thử gửi báo cáo cần duyệt (đỏ)
- T046 · Vai D · ~1h · kiểm thử giao diện gói và gửi (đỏ)
- T047 · Vai B · ~3h · dựng EDXL-SitRep
- T048 · Vai B · ~3h · dựng gói EDXL-DE
- T049 · Vai B · ~2h · dịch vụ đóng gói
- T050 · Vai B · ~2h · đề xuất và duyệt gửi báo cáo
- T051 · Vai D · ~2h · màn báo cáo: gói và gửi (F17)
- T052 · Vai D · ~1h · nút gửi bản tổng quan (F33)
- T053 · Vai E · ~1.5h · kiểm thử thiếu phạm vi (đỏ)
- T054 · Vai E · ~1.5h · kiểm thử lấy mã truy cập (đỏ)
- T055 · Vai E · ~2h · kiểm thử bộ chiếu (đỏ)
- T056 · Vai E · ~2h · bộ quét trường trên S1 (đỏ)
- T057 · Vai E · ~1.5h · kiểm thử giới hạn tốc độ (đỏ)
- T058 · Vai E · ~1.5h · kiểm thử sổ lời gọi (đỏ)
- T059 · Vai B · ~1h · kiểm thử đặc tả và khuôn lỗi (đỏ)
- T060 · Vai E · ~1.5h · kiểm thử thu hồi đối tác (đỏ)
- T061 · Vai D · ~1h · kiểm thử giao diện sổ lời gọi (đỏ)
- T062 · Vai B · ~2h · điểm cấp mã truy cập
- T063 · Vai B · ~1.5h · kiểm mã mỗi yêu cầu, sổ đối tác
- T064 · Vai B · ~2.5h · bộ chiếu
- T065 · Vai B · ~2h · điểm đọc của đối tác
- T066 · Vai B · ~2h · giới hạn tốc độ
- T067 · Vai B · ~2.5h · sổ lời gọi, neo, kiểm chuỗi
- T068 · Vai B · ~1.5h · mã lỗi và bản ghi từ chối
- T069 · Vai B · ~1.5h · đặc tả công bố
- T070 · Vai B · ~2h · hướng dẫn cho kỹ sư đối tác
- T071 · Vai D · ~2h · màn sổ lời gọi
- T072 · Vai E · ~2h · kiểm thử thẻ chỉ đi sau duyệt (đỏ)
- T073 · Vai B · ~1.5h · kiểm thử luật gửi đối tác (đỏ)
- T074 · Vai E · ~1.5h · kiểm thử xem trước, người duyệt (đỏ)
- T075 · Vai E · ~2h · kiểm thử số liên lạc (đỏ)
- T076 · Vai E · ~1.5h · kiểm thử trạng thái từ đối tác (đỏ)
- T077 · Vai E · ~1.5h · kiểm thử gửi lại cùng khóa (đỏ)
- T078 · Vai E · ~1h · kiểm thử hộp thư đi theo chế độ (đỏ)
- T079 · Vai E · ~1h · kiểm thử bấm gửi hai lần, dữ liệu đổi (đỏ)
- T080 · Vai D · ~1.5h · kiểm thử giao diện thẻ chuyển giao (đỏ)
- T081 · Vai B · ~2h · luật gửi đối tác
- T082 · Vai B · ~2h · thân thẻ handoff/v1
- T083 · Vai B · ~3h · đồ thị interop_handoff
- T084 · Vai B · ~2.5h · hộp thư đi liên thông
- T086 · Vai B · ~1.5h · điền số lúc gửi
- T087 · Vai B · ~1.5h · nhận trạng thái từ đối tác
- T088 · Vai B · ~1.5h · điểm nội bộ thẻ chuyển giao
- T089 · Vai D · ~2.5h · thẻ chuyển giao: gửi điện tử (F12)
- T090 · Vai D · ~1.5h · hàng chờ duyệt thẻ (F14)
- T091 · Vai E · ~2h · bộ kiểm thử hợp đồng (đỏ)
- T092 · Vai E · ~1.5h · kiểm thử chế độ lỗi (đỏ)
- T093 · Vai E · ~1h · kiểm thử nhãn mô phỏng (đỏ)
- T094 · Vai E · ~1.5h · kiểm thử điều kiện bộ nối thật (đỏ)
- T095 · Vai E · ~1.5h · kiểm thử luồng trên bản giả lập 113 (đỏ)
- T096 · Vai D · ~1h · kiểm thử dải mô phỏng (đỏ)
- T097 · Vai B · ~2h · giao diện bộ nối, sổ bộ nối
- T098 · Vai E · ~3h · bản giả lập 113
- T100 · Vai E · ~1.5h · chế độ lỗi của bản giả lập
- T101 · Vai B · ~1.5h · điều kiện bộ nối thật, biến cho F35
- T102 · Vai B · ~1h · tình trạng bộ nối
- T103 · Vai D · ~1.5h · nhãn và dải mô phỏng
- T104 · Vai E · ~1.5h · kiểm thử hồ sơ đủ mục (đỏ)
- T105 · Vai E · ~1.5h · kiểm thử kích hoạt người thứ hai (đỏ)
- T106 · Vai E · ~1h · kiểm thử mẫu thỏa thuận (đỏ)
- T107 · Vai D · ~1h · kiểm thử giao diện hồ sơ đối tác (đỏ)
- T108 · Vai B · ~2.5h · sổ đối tác, phiên bản, kích hoạt
- T109 · Vai B · ~1.5h · điểm quản trị đối tác
- T110 · Vai B · ~2h · mẫu thỏa thuận sinh từ danh mục
- T111 · Vai D · ~3h · màn quản trị đối tác
- T112 · Vai E · ~1.5h · kiểm thử dòng thành tin gốc (đỏ)
- T113 · Vai E · ~1.5h · kiểm thử báo cáo nhập, điều khoản (đỏ)
- T114 · Vai E · ~1h · kiểm thử nhập lại (đỏ)
- T115 · Vai C · ~1.5h · kiểm thử nguồn gián tiếp, sàn P1 (đỏ)
- T116 · Vai E · ~1.5h · kiểm thử che số, không lưu tệp, theo đợt (đỏ)
- T117 · Vai E · ~1h · kiểm thử 1.000 dòng (đỏ)
- T118 · Vai D · ~1h · kiểm thử giao diện nhập bản đồ (đỏ)
- T119 · Vai C · ~1.5h · thay đổi F10: nguồn gián tiếp
- T120 · Vai B · ~2.5h · đọc CSV, GeoJSON
- T121 · Vai B · ~2h · chạy nhập theo đợt
- T122 · Vai B · ~1h · điểm nguồn và nhập bản đồ
- T123 · Vai E · ~2h · tệp bản đồ tổng hợp S1
- T125 · Vai D · ~2h · màn nhập bản đồ
- T136 · Vai B · ~1.5h · profile interop (F27)
- T137 · Vai B · ~0.5h · loại bản ghi INTEROP:*
- T138 · Vai A · ~0.5h · khai báo AI, phụ thuộc
- T139 · Vai E · ~1.5h · kiểm hiệu năng
- T140 · Vai E · ~1h · chạy lại quickstart
- T144 · Vai A · ~1h · đưa luồng chia sẻ vào DPIA của F28
- T146 · Vai A · ~1h · hỏi LGSP/NDXP và VNDMS (Q11)
- T150 · Vai B · ~1h · Content-Digest và Idempotency-Key

Đợt 2 (GĐ3–GĐ4, điều kiện "có đối tác thật": khi có thỏa thuận, chứng thư số, ý kiến pháp lý hay chuẩn kết nối của 113): chứng thư số,
duyệt pháp lý, nguồn bản đồ thật, đối tác thật đầu tiên, bộ chuyển đổi sang chuẩn của 113, chữ ký thông điệp HTTP và DPoP, bản giả lập 112,
VNDMS và tỉnh, ca đối tác chuyển về (User Story 8), máy chủ công cụ (User Story 9), kéo bản đồ theo lịch, bảng Postgres.

- T003 · Vai A · ~2h · chứng thư số của đơn vị
- T004 · Vai A · ~3h · duyệt pháp lý mẫu thỏa thuận
- T005 · Vai A · ~1h · nguồn bản đồ tình nguyện thật
- T085 · Vai B · ~1h · chữ ký đường truyền (RFC 9421)
- T099 · Vai E · ~2h · bản giả lập 112, VNDMS, tỉnh
- T124 · Vai B · ~1.5h · kéo bản đồ theo lịch
- T126 · Vai E · ~1.5h · kiểm thử ca chuyển về (đỏ)
- T127 · Vai E · ~1h · kiểm thử từ chối ca chuyển về (đỏ)
- T128 · Vai D · ~0.5h · kiểm thử nhãn ca chuyển về (đỏ)
- T129 · Vai B · ~2h · nhận ca chuyển về
- T130 · Vai D · ~1h · nhãn kênh đối tác (F12)
- T131 · Vai E · ~2h · kiểm thử công cụ chỉ đọc (đỏ)
- T132 · Vai C · ~1h · kiểm thử kết quả có cấu trúc (đỏ)
- T133 · Vai B · ~3h · máy chủ công cụ
- T134 · Vai B · ~2.5h · bảng Postgres
- T135 · Vai B · ~1.5h · kiểm thử Postgres
- T141 · Vai A · ~2h · đối tác thật đầu tiên (tỉnh)
- T142 · Vai E · ~2h · kiểm thử hợp đồng với đối tác thật
- T143 · Vai B · ~4h · bộ chuyển đổi sang chuẩn 113
- T145 · Vai A · ~3h · hồ sơ đề xuất cấp độ an toàn hệ thống thông tin
- T147 · Vai E · ~1h · kiểm thử DPoP (đỏ)
- T148 · Vai B · ~1h · kiểm DPoP khi cấp mã
- T149 · Vai B · ~1h · kiểm DPoP mỗi yêu cầu

Tổng: 151 việc, ~251,5 giờ. Đợt 1: 128 việc, ~211 giờ (ước lượng chưa qua spike T006). Đợt 2: 23 việc, ~40,5 giờ.

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-F36-01 | `backend/tests/interop/test_cap_signing.py::test_signed_cap_verifies_and_tamper_fails` | T025, T026, T032, T033, T034 |
| AC-F36-02 | `backend/tests/interop/test_edxl_sitrep.py::test_sitrep_edxl_valid_and_packable` | T006, T019, T039, T040, T047, T048 |
| AC-F36-03 | `backend/tests/interop/test_partner_api.py::test_no_scope_denied_with_log`, `backend/tests/interop/test_partner_api.py::test_one_ledger_record_per_denial` | T053, T063, T068 |
| AC-F36-04 | `backend/tests/interop/test_handoff_flow.py::test_handoff_sent_only_after_approval_and_policy`, `backend/tests/policy/test_pol_019_gui_doi_tac.py::test_rule_rows_in_order`, `backend/tests/interop/test_handoff_payload.py::test_every_s1_incident_sends_only_the_allowed_fields` | T020, T072, T073, T081, T083 |
| AC-F36-05 | `backend/tests/interop/test_volunteer_import.py::test_csv_rows_become_raw_messages_and_fuse` | T112, T121, T123 |
| AC-F36-06 | `backend/tests/interop/test_sim113_flow.py::test_handoff_flow_on_sim113`, `backend/tests/interop/test_interop_api.py::test_whole_flow_over_http`, `web/e2e/interop.spec.ts` (ca "simulated band") | T095, T096, T098, T103 |
| AC-F36-07 | `backend/tests/interop/test_cap_signing.py::test_sign_only_approved_matching_fingerprint`, `backend/tests/interop/test_cap_signing.py::test_signature_profile_matches_cap12` | T027, T026, T033, T036 |
| AC-F36-08 | `backend/tests/interop/test_signing_keys.py::test_key_rotation_old_files_verify`, `web/e2e/interop.spec.ts` (ca "signing key activation") | T028, T031, T035, T038 |
| AC-F36-09 | `backend/tests/interop/test_verify.py::test_revoked_key_before_after` | T029, T034 |
| AC-F36-10 | `backend/tests/interop/test_verify.py::test_pilot_key_rejects_actual_offline_verify`, `backend/tests/interop/test_verify.py::test_self_built_two_tier_chain_not_that`, `web/e2e/interop.spec.ts` (ca "download signed cap") | T030, T031, T032, T034, T037 |
| AC-F36-11 | `backend/tests/interop/test_edxl_sitrep.py::test_sitrep_numbers_roundtrip`, `backend/tests/interop/test_edxl_sitrep.py::test_sitrep_edxl_no_personal_data` | T041, T047 |
| AC-F36-12 | `backend/tests/interop/test_edxl_de.py::test_package_header_and_hashes`, `backend/tests/interop/test_edxl_de.py::test_package_status_mismatch_rejected`, `backend/tests/interop/test_sends.py::test_report_send_needs_commander_approval`, `web/e2e/interop.spec.ts` (ca "download edxl package"), `web/e2e/interop.spec.ts` (ca "send report to partner") | T042, T045, T046, T048, T050, T051 |
| AC-F36-13 | `backend/tests/interop/test_edxl_de.py::test_overview_packaged_as_approved`, `web/e2e/interop.spec.ts` (ca "send national overview") | T043, T046, T048, T049, T052 |
| AC-F36-14 | `backend/tests/interop/test_packages.py::test_invalid_content_blocks_package`, `backend/tests/interop/test_schemas.py::test_schema_loader_offline` | T010, T019, T044, T049 |
| AC-F36-15 | `backend/tests/interop/test_partner_auth.py::test_token_flow_rejections`, `backend/tests/interop/test_partner_auth.py::test_token_bound_to_key` | T023, T054, T062, T147, T148 |
| AC-F36-16 | `backend/tests/interop/test_projection.py::test_projection_only_agreed_fields_in_area`, `backend/tests/interop/test_projection.py::test_location_rounding_by_profile`, `backend/tests/interop/test_field_scan.py::test_no_field_outside_agreement_on_s1` | T008, T013, T055, T056, T064, T065 |
| AC-F36-17 | `backend/tests/interop/test_ratelimit.py::test_rate_limit_isolated`, `backend/tests/interop/test_process_split.py::test_interop_app_routes_isolated` | T009, T017, T057, T066 |
| AC-F36-18 | `backend/tests/interop/test_calllog.py::test_call_log_one_row_chain_anchor`, `backend/tests/interop/test_calllog.py::test_call_log_write_failure_returns_503`, `web/e2e/interop.spec.ts` (ca "call log filter and verify") | T058, T061, T067, T071 |
| AC-F36-19 | `backend/tests/interop/test_openapi.py::test_published_openapi_matches_generated`, `backend/tests/interop/test_openapi.py::test_errors_problem_json_vietnamese`, `backend/tests/interop/test_partner_guide.py::test_partner_guide_example_runs` | T059, T068, T069, T070 |
| AC-F36-20 | `backend/tests/interop/test_revocation.py::test_revocation_effective_within_cache` | T060, T063 |
| AC-F36-21 | `backend/tests/interop/test_handoff_flow.py::test_preview_lists_exact_fields_and_needs_approver`, `backend/tests/interop/test_handoff_flow.py::test_unmapped_target_code_has_no_send_target`, `web/e2e/interop.spec.ts` (ca "handoff preview and status") | T074, T080, T082, T088, T089 |
| AC-F36-22 | `web/e2e/interop.spec.ts` (ca "call button always visible"), `web/e2e/interop.spec.ts` (ca "approve handoff in queue") | T080, T089, T090 |
| AC-F36-23 | `backend/tests/interop/test_handoff_contact.py::test_contact_only_with_agreement_and_flag` | T075, T083, T086 |
| AC-F36-24 | `backend/tests/interop/contract/test_partner_contract.py::test_partner_status_shown_not_applied` | T076, T087 |
| AC-F36-25 | `backend/tests/interop/test_outbox.py::test_retry_same_idempotency_key_then_call_hint`, `backend/tests/interop/test_outbox.py::test_outbox_holds_offline_and_orders_degraded`, `backend/tests/interop/test_outbox.py::test_outbox_simulator_still_sends_offline`, `backend/tests/interop/test_handoff_flow.py::test_double_submit_one_proposal`, `backend/tests/interop/test_handoff_flow.py::test_data_drift_flag`, `backend/tests/interop/test_handoff_restart.py::test_resume_after_interrupt_sends_once`, `backend/tests/interop/contract/test_partner_contract.py::test_adapter_handles_each_fault` | T022, T072, T077, T078, T079, T083, T084, T088 |
| AC-F36-26 | `backend/tests/interop/contract/test_partner_contract.py::test_contract_sim_and_real_skip`, `backend/tests/interop/contract/test_partner_contract.py::test_adapter_handles_each_fault` | T091, T092, T085, T097, T099, T100, T142 |
| AC-F36-27 | `backend/tests/interop/test_simulated_labels.py::test_simulated_labels_and_prefix` | T093, T101, T102 |
| AC-F36-28 | `backend/tests/interop/test_real_adapter_guard.py::test_real_adapter_start_conditions`, `backend/tests/interop/test_handoff_flow.py::test_real_mode_is_refused_with_a_clear_reason` | T094, T101 |
| AC-F36-29 | `backend/tests/interop/test_partner_registry.py::test_profile_requires_all_agreement_items`, `backend/tests/interop/test_interop_models.py::test_models_validate_agreement_fields` | T007, T012, T104, T108, T109 |
| AC-F36-30 | `backend/tests/interop/test_partner_registry.py::test_second_person_activation_and_versioning`, `backend/tests/interop/test_interop_permissions.py::test_interop_ops_by_role`, `web/e2e/interop.spec.ts` (ca "partner admin two-person activation") | T011, T021, T105, T107, T108, T111 |
| AC-F36-31 | `backend/tests/interop/test_agreement_template.py::test_template_fields_generated_from_catalog` | T106, T110 |
| AC-F36-32 | `backend/tests/interop/test_volunteer_import.py::test_import_report_rejections_and_terms` | T113, T120, T122 |
| AC-F36-33 | `backend/tests/interop/test_volunteer_import.py::test_reimport_idempotent_and_updates`, `backend/tests/interop/test_volunteer_perf.py::test_import_1000_rows_under_5_min` | T114, T117, T121 |
| AC-F36-34 | `backend/tests/interop/test_volunteer_credibility.py::test_volunteer_row_indirect_source_not_lowering_p1`, `backend/tests/interop/test_volunteer_credibility.py::test_volunteer_row_counted_once`, `web/e2e/interop.spec.ts` (ca "volunteer import report") | T115, T118, T119, T125 |
| AC-F36-35 | `backend/tests/interop/test_volunteer_import.py::test_volunteer_pii_masked_file_not_stored_batched`, `backend/tests/interop/test_volunteer_import.py::test_live_message_not_delayed_by_import`, `backend/tests/interop/test_volunteer_import.py::test_volunteer_rows_never_reach_cloud_llm` | T116, T121 |
| AC-F36-36 | `backend/tests/interop/test_referrals.py::test_referral_becomes_raw_message_with_ticket`, `web/e2e/interop.spec.ts` (ca "partner referral badge") | T126, T128, T129, T130 |
| AC-F36-37 | `backend/tests/interop/test_referrals.py::test_referral_rejections_and_p1_floor`, `backend/tests/interop/test_referrals.py::test_referral_not_sent_to_cloud_llm_by_default` | T127, T129 |
| AC-F36-38 | `backend/tests/interop/test_mcp.py::test_mcp_tools_read_only_in_scope`, `backend/tests/interop/test_interop_permissions.py::test_partner_subject_has_no_internal_ops` | T011, T021, T131, T133 |
| AC-F36-39 | `backend/tests/interop/test_mcp.py::test_mcp_results_structured_with_notice` | T132, T133 |

Kiểm thử ngoài ma trận: `test_field_catalog_complete` (T008) và `test_oasis_schema_hashes_match_notice` (T010) giữ nền
cho AC-F36-16 và AC-F36-14; `test_handoff_ack_p95_under_10s` (T139) đo SC-005; kiểm thử Postgres (T135) giữ ở kho thật
các bảo đảm mà AC-F36-18 và AC-F36-25 đã kiểm trên kho trong bộ nhớ.

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Trước F36**: bản báo cáo đã duyệt, dấu vết và bản CAP của F17 (T014, T015 của F17) trước T033, T047; thẻ chuyển giao
  và nút gọi của F12 (T051, T052 của F12) trước T082, T089; `accept()`, `ChannelAdapter` và kho dữ liệu cá nhân của
  F05 (T029 của F05) trước T121, T129, T086; bảng quyền và `require(op)` của F26 (T003 của F26) trước
  T021; hàm băm của F02 trước T067; checkpointer của F03 trước T083; công tắc chế độ của F19 trước T084, T124;
  bản tổng quan và luật xuất của F33 (T098, T099 của F33) trước T049, T052; `REAL_ADAPTER_VARS` của F35 (T029 của
  F35) trước T101; `SimulatedLabel` của F41 (T050 của F41) trước T103; đường đồng bộ của F34 trước phần nút biên của
  T129; gói triển khai và Postgres của F27 trước T134, T136.
- **Phase 1–2**: T007 trước T012; T008 trước T013; T009 trước T017; T010 trước T019;
  T011 trước T021; T006 trước T019, T047, T048, T151; T151 trước chốt giờ của T019, T033, T047, T048; T012, T014, T015 trước mọi việc cài đặt; T016
  trước T034, T035, T069, T110, T098; T017, T018, T023 trước mọi kiểm thử của US3 đến US9;
  T024 trước T098; T001 trước T020, T021, T119, T081, T137.
- **User Story 1**: T032 trước T033; T033, T034 trước T035; T035 trước T036; T036 trước
  T037, T038; T025 trước T026.
- **User Story 2**: T047, T048 trước T049; T049 trước T050; T050 trước T051, T052;
  T033 trước phần CAP của T049.
- **User Story 3**: T062 trước T063; đợt 2: T147 trước T148, T149; T148 trước T149; T063, T064 trước T065; T068 trước T063;
  T067 trước T065 xanh; T065 trước T069, T070; T067 trước T071.
- **User Story 4**: T081, T082 trước T083; T083 trước T088; T097, T150 trước T084 (T085 là chữ ký đợt 2, sau T084);
  T084 trước T086; T088 trước T089, T090; T063 trước T087.
- **User Story 5**: T097 trước T098, T101; T098 trước T099, T100; T102 trước T103;
  T098 trước T072 xanh.
- **User Story 6**: T108 trước T109, T063 xanh; T013 trước T110; T109 trước T111;
  T111 trước T038, T071, T125.
- **User Story 7**: T119 trước T115 xanh; T120 trước T121; T123 trước T112; T121 trước
  T122, T124; T122 trước T125.
- **User Story 8** (đợt 2): T063, T099 trước T129; T129 trước T130.
- **User Story 9** (đợt 2): T065, T067 trước T133.
- **Phase 12**: T134 (đợt 2) trước T135 (đợt 2); mọi story trước T139, T140; T004, T003 trước T141;
  T141 trước T142; T002 trước T143.
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng vào dòng việc và mục Hiện trạng của spec.

## Ví dụ chạy song song (Parallel Example)

```text
Đợt 1: Vai B làm T007–T022, T026–T030, T032–T036, T040–T044, T047–T050, T059, T062–T070, T073, T081–T084, T086–T088, T097, T101, T102,
       T108–T110, T120–T122, T136, T137, T150; Vai C làm T115, T119; Vai D làm T031, T037, T038, T046, T051, T052, T061,
       T071, T080, T089, T090, T096, T103, T107, T111, T118, T125; Vai E làm T006, T151, T023–T025, T039, T045, T053, T055–T058,
       T060, T072, T074–T079, T091–T095, T098, T100, T104–T106, T112–T114, T116, T117, T123, T139, T140; Vai A làm
       T001, T002, T138, T144, T146.
Đợt 2: Vai B làm T085, T124, T129, T133–T135, T143, T148, T149; Vai C làm T132; Vai D làm T128, T130; Vai E làm T099, T126, T127,
       T131, T142, T147; Vai A làm T003–T005, T141, T145.
```

## Chiến lược triển khai (Implementation Strategy)

1. Nền tảng, User Story 1 và User Story 6 trước: chưa có ký số và hồ sơ đối tác thì không phần liên thông nào có nghĩa.
2. User Story 3 và User Story 5 sau: giao diện cho đối tác chạy với bản giả lập, bộ kiểm thử hợp đồng xanh ở phần `simulator`.
3. User Story 4 không bật trên bàn trực khi T080 chưa xanh: nút gọi 113 phải luôn hiện trước khi có nút gửi điện tử.
4. User Story 2 và 7 sau. User Story 8, User Story 9, chữ ký thông điệp HTTP (T085), DPoP (T147–T149), bản giả lập 112, VNDMS và tỉnh (T099), kéo bản đồ theo lịch (T124) và bảng Postgres (T134, T135) ở đợt 2, khi có đối tác thật; phạm vi `mcp.tools` chỉ cấp cho đối tác ở GĐ4.
   Đợt 1 dùng mã `Bearer` ngắn hạn trên TLS và vẫn giữ `Content-Digest`, `Idempotency-Key` và CAP đã ký (T150).
   Spike T006 (4–6 giờ) chạy đầu đợt 1; sau spike, chốt lại giờ của T019, T033, T047, T048 và của cả đợt (T019 và T033 dễ bị ước thấp).
5. Không đối tác thật nào được kích hoạt khi T004 chưa có ý kiến pháp lý hay T145 chưa lập hồ sơ đề xuất cấp độ an toàn hệ thống thông tin; không bản tin `Actual` nào khi T003 chưa có chứng thư số. Người kích hoạt là vai chỉ huy của cấp đặt máy chủ (`chi_huy_tinh` khi máy chủ ở tỉnh).
6. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Không sửa `docs/FEATURES.md` (người tích hợp đổi bảng 5.5).
- Chạy `python tools/check_specs.py --strict specs/036-interop-112-113` trước khi mở pull request (cần bản bộ kiểm có nhãn `[GĐ2+]`,
  PR #29).
