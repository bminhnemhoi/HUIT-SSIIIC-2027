# Đặc tả theo Spec Kit: cách dùng, mục lục và bảng điều phối

**Cập nhật**: 10/12/2026, 09:30. **Nhánh**: `docs/speckit-specs` (tách từ `feat/khung-du-an`, PR #5).
**Đối chiếu mã**: commit `f79e2cc`, đọc mã và kiểm thử, không chạy bộ kiểm thử (máy thiếu bộ nhớ). Hai nhánh sửa lỗi
GĐ0 được đối chiếu riêng ở mục 4.2 (`fix/gd0-an-toan` đã gộp ở `756a361`, PR #46; `fix/gd0-ban-do-demo` đã gộp ở
`d2cbf13`, PR #47).
**Mốc**: đóng băng mã 16:00 ngày 11/12/2026; Vòng Loại 12/12/2026 (demo OFFLINE); GĐ1 từ 13/12/2026 tới 07/01/2027;
Chung kết 08/01/2027.

Thư mục này chứa spec của Kairos theo GitHub Spec Kit (tệp viết trước ngày 22/12/2026 còn ghi `[Tên dự án]`, hiểu là Kairos). Mỗi thư mục `specs/NNN-ten-ngan/` là một tính năng của
`docs/FEATURES.md` (NNN là số của tính năng, ví dụ F11 → `011`). Tệp này không phải spec; bộ kiểm cấu trúc chỉ đọc
các thư mục con nên bỏ qua nó.

## 1. Cách dùng

### 1.1 Lệnh Spec Kit

- Spec Kit v1.4.9, tích hợp Claude Code, script `sh` (Git Bash trên Windows). Lệnh dùng dấu gạch nối:
  `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze`,
  `/speckit-checklist`, `/speckit-implement`, `/speckit-converge`. Spec Kit không tự tạo nhánh Git.
- Khi nhiều người hoặc agent làm song song, **không** dùng `/speckit-specify` và **không** dùng
  `create-new-feature.sh --number` (script lặng lẽ lấy số kế tiếp khi số đã có thư mục). Tạo thư mục bằng các lệnh
  không tương tác, chạy lại an toàn, từ gốc repo:

  ```bash
  export SPECIFY_FEATURE_NO_PERSIST=1                  # không script nào ghi .specify/feature.json
  export SPECIFY_FEATURE_DIRECTORY=specs/011-triage-scoring
  D="$SPECIFY_FEATURE_DIRECTORY"; mkdir -p "$D"
  [ -f "$D/spec.md" ] || bash .specify/scripts/bash/resolve-template.sh spec-template \
    | sed "s/\[DATE\]/$(date +%Y-%m-%d)/" > "$D/spec.md"
  bash .specify/scripts/bash/setup-plan.sh --json      # plan.md từ overrides/, bỏ qua nếu đã có
  [ -f "$D/tasks.md" ] || bash .specify/scripts/bash/resolve-template.sh tasks-template > "$D/tasks.md"
  python tools/check_specs.py "$D"
  ```

- Với tính năng đã có mã (như F01, F02, F18), viết spec để chốt hợp đồng, rồi dùng `/speckit-converge` để đối chiếu
  với mã và nối phần còn thiếu vào `tasks.md`.
- Trình tự cho một spec theo `docs/FEATURES.md` mục 5.4: specify → clarify (tối đa ba điểm cần làm rõ) → mở PR nháp
  chỉ có `spec.md` để duyệt → plan (đủ 12 cổng CC-01 … CC-12; cổng `VI PHẠM` cần biện minh và trưởng nhóm duyệt) →
  tasks → analyze → implement. Bảng ánh xạ ở `docs/FEATURES.md` mục 5.5 do PR #12 giữ; nhánh này không sửa bảng đó.

### 1.2 Mẫu riêng của dự án

Mẫu ở `.specify/templates/overrides/` (`spec-template.md`, `plan-template.md`, `tasks-template.md`,
`checklist-template.md`). Bộ phân giải mẫu của Spec Kit đọc `overrides/` trước mẫu lõi. Ba chỗ skill lệch với mẫu
dự án, và **mẫu dự án thắng**:

- `/speckit-checklist` nhắc mẫu lõi: dùng bản trong `overrides/`.
- `/speckit-tasks` coi kiểm thử là tùy chọn và dùng "P1/P2/P3" cho story: theo hiến pháp nguyên tắc XI, kiểm thử là bắt
  buộc và viết trước; ưu tiên story viết "Ưu tiên story: Cao/Trung bình/Thấp" (P1, P2, P3 chỉ dành cho mức ưu tiên
  sự vụ).
- `/speckit-specify` tự ghi `.specify/feature.json` và sinh checklist tiếng Anh: dùng lệnh ở mục 1.1.

Quy ước viết: tiếng Việt có dấu; spec không chứa tên công nghệ, trừ mục "Hiện trạng" (trỏ tới tệp mã); mọi con số
chưa đo mang nhãn `[Mục tiêu]`; chỉ dùng dữ liệu tổng hợp (số điện thoại dạng `0900000xxx`); tên sản phẩm viết
"[Tên dự án]"; thân spec không ghi tên người, chỉ ghi Vai A–E (A trưởng nhóm và pháp lý, B backend và điều phối,
C AI và xử lý ngôn ngữ, D frontend và bản đồ, E dữ liệu và kiểm thử).

Dòng việc trong `tasks.md`:

```text
- [ ] T012 [P] [US1] [GĐ0] [Vai C] [~2h] Mô tả — đường/dẫn/tệp — DoD: điều kiện xong
```

Mỗi việc không quá 4h. Khối "Lịch theo mốc" có một dòng cho mỗi việc còn mở, dạng `- T012 · Vai C · ~2h · tóm tắt`,
đặt trong khối đúng giai đoạn. Việc xong thì đánh `[x]` kèm bằng chứng (tệp:dòng hoặc tên kiểm thử) và sửa dòng tương
ứng ở mục "Hiện trạng" của spec.

### 1.3 Bộ kiểm cấu trúc `tools/check_specs.py`

Chỉ cần Python 3.12, không cài thêm gì. Trên Windows đặt `PYTHONIOENCODING=utf-8`.

```bash
python tools/check_specs.py                           # mọi thư mục spec và bảng FEATURES mục 5.5
python tools/check_specs.py specs/011-triage-scoring  # một thư mục
python tools/check_specs.py --strict                  # kiểm mọi thư mục như gói đầy đủ, kể cả bản nháp
python tools/check_specs.py --summary                 # thêm giờ việc còn mở theo vai và giai đoạn
python tools/check_specs.py --no-evidence             # bỏ kiểm đường dẫn bằng chứng có tồn tại không
```

- **Hai giai đoạn của một thư mục.** *Nháp*: mới có `spec.md` (có thể kèm `checklists/`); chỉ luật cứng là LỖI
  (thuật ngữ cấm X-BANNED, số điện thoại hoặc email có dáng thật X-PII, ưu tiên story kiểu "Priority: P1"
  S-PRIORITY), còn lại là CẢNH BÁO. *Đầy đủ*: đã có `plan.md` hoặc `tasks.md`; mọi luật là LỖI.
- `--strict` coi mọi thư mục là đầy đủ. Kiểm bảng 5.5 (F-MAP) luôn chỉ là CẢNH BÁO.
- Mã thoát 1 khi có LỖI. CI chạy lệnh mặc định (không `--strict`) ở bước "Kiểm tra cấu trúc spec".
- Trạng thái ngày 10/12: 21 thư mục, cả 21 là gói đầy đủ; lệnh mặc định 0 LỖI; `--strict` từng thư mục 0 LỖI.
  21 CẢNH BÁO còn lại đều là F-MAP (bảng 5.5 chưa ghi các thư mục đã tạo; PR #12 sửa bảng đó).

## 2. Ai giữ spec nào (theo issue #2)

| Mã | Tính năng | Nơi để spec | Chủ spec | Ghi chú |
|---|---|---|---|---|
| F01 | Lõi miền: hợp đồng dữ liệu và máy trạng thái | `specs/001-domain-state-machine/` | Minh | Spec, plan, tasks đã đối chiếu mã |
| F02 | Nhật ký quyết định chuỗi băm | `specs/002-decision-ledger/` | Minh | Spec, plan, tasks đã đối chiếu mã |
| F03 | Bộ điều phối có điểm khôi phục và điểm dừng chờ người | PR #7 (`spec/F03-supervisor-graph`) | Hiếu Yuto | Bản nháp F03 cũ của nhánh này đã gỡ để không trùng PR #7 |
| F04 | Trình phát lại kịch bản thảm họa | `specs/004-replay-simulator/` | Tiến | Bản nháp cho Tiến |
| F05 | Cổng tiếp nhận đa kênh | Chưa có trên GitHub | Tiến | Đang làm |
| F06 | Chuẩn hóa văn bản tiếng Việt | `specs/006-vi-text-normalise/` | Tiến | Bản nháp cho Tiến |
| F07 | Trích xuất có kiểu bằng mô hình ngôn ngữ, có bộ đệm | `specs/007-typed-extraction/` | Tiến | Bản nháp cho Tiến |
| F08 | Vị trí: đơn vị hành chính cũ sang mới | `specs/008-admin-unit-location/` | Tiến | Bản nháp cho Tiến; phần tích hợp dịch vụ bản đồ trong nước: đang làm — nhánh `feat/goong-geo` |
| F09 | Gộp trùng và gộp cụm | `specs/009-dedup-clustering/` | Tiến | Bản nháp cho Tiến |
| F10 | Sổ bằng chứng và điểm tin cậy | `specs/010-evidence-credibility/` | Tiến | Bản nháp cho Tiến |
| F11 | Xếp ưu tiên: quy tắc, đa tiêu chí, sàn P1, từ chối | `specs/011-triage-scoring/` | Tiến | Bản nháp cho Tiến |
| F12 | Bàn trực xã: hàng đợi, bản đồ, bằng chứng | `specs/012-operator-console/` | Tiến | Bản nháp cho Tiến |
| F13 | Duyệt, sửa và ghi đè của con người | `specs/013-human-review-override/` | Tiến | Bản nháp cho Tiến |
| F14 | Đề xuất điều động và cổng phê duyệt | `specs/014-dispatch-proposal/` | Tiến | Bản nháp cho Tiến |
| F15 | Thẻ nhiệm vụ cho đội | PR #8 (`spec/F15-team-task-cards`) | Hiếu Yuto | |
| F16 | Phản hồi người dân: mã phiếu, trạng thái | Chưa có trên GitHub | Tiến | Đang làm |
| F17 | Báo cáo tình hình và xuất CAP 1.2 | PR #9 (`spec/F17-sitrep-cap-export`) | Hiếu Yuto | |
| F18 | Luật chính sách dạng mã | `specs/018-policy-guardian/` | Minh | Spec, plan, tasks đã đối chiếu mã |
| F19 | Chế độ ONLINE, DEGRADED, OFFLINE | PR #10 (`spec/F19-operating-modes`) | Hiếu Yuto | |
| F20 | Đầu vào giọng nói | `specs/020-voice-intake/` | Tiến | Bản nháp cho Tiến |
| F21 | Đầu vào hình ảnh | `specs/021-image-intake/` | Tiến | Bản nháp cho Tiến |
| F22 | Lớp dự báo nguy cơ theo xã | `specs/022-commune-risk-layer/` | Tiến | Bản nháp cho Tiến |
| F23 | Định tuyến tránh đa giác ngập | `specs/023-flood-aware-routing/` | Tiến | Bản nháp cho Tiến |
| F24 | Bộ khung đánh giá | `specs/024-eval-harness/` | Tiến | Bản nháp cho Tiến |
| F25 | Quan sát và truy vết | `specs/025-observability/` | Tiến | Bản nháp cho Tiến |
| F26 | Xác thực và phân quyền theo vai trò | PR #11 (`spec/F26-auth-rbac`) | Hiếu Yuto | |
| F27 | Đóng gói, triển khai và CI | `specs/027-deploy-ci/` | Tiến | Bản nháp cho Tiến |
| F28 | Gói minh bạch và tuân thủ | `specs/028-transparency-pack/` | Tiến | Bản nháp cho Tiến |

"Bản nháp cho Tiến" nghĩa là Minh chuẩn bị để Tiến dùng hoặc sửa; dòng siêu dữ liệu của các spec đó ghi
"Chủ spec: Tiến (theo #2) — bản nháp do Minh chuẩn bị để Tiến dùng hoặc sửa". Spec ở nhánh này chỉ tham chiếu
F03, F15, F17, F19, F26 (theo PR) và F05, F16 (Tiến đang làm), không đặc tả lại; mỗi `spec.md` có một dòng như vậy ở
cuối mục "Phụ thuộc".

## 3. Mục lục

Số AC lấy từ bảng "Hiện trạng" của từng spec (F03, F15, F17, F19, F26 lấy ở commit đầu PR ngày 10/12). Giờ là ước
lượng trong `tasks.md`, chỉ tính việc chưa đánh `[x]`. "Đạt" chỉ ghi khi có kiểm thử xanh làm bằng chứng; vì phiên
này không chạy bộ kiểm thử, nhiều AC đã có mã vẫn ghi "Một phần".

| Mã | Thư mục hoặc PR | Giai đoạn | AC Đạt / Một phần / Chưa | Việc GĐ0 còn mở (giờ) | Việc GĐ1 còn mở (giờ) | Trạng thái rà |
|---|---|---|---|---|---|---|
| F01 | `001-domain-state-machine/` | GĐ0 + GĐ1 | 7 / 7 / 11 | 22 (14h) | 20 (23,5h) | Rà độc lập: đạt sau khi sửa; checklist chờ Vai A |
| F02 | `002-decision-ledger/` | GĐ0 + GĐ1 | 1 / 10 / 8 | 22 (17h) | 18 (24,5h) | Rà độc lập: đạt sau khi sửa; checklist chờ Vai A |
| F03 | PR #7 | GĐ0 + GĐ1 | 4 / 4 / 6 | Chưa có tasks.md | Chưa có tasks.md | Góp ý PR: cần sửa trước khi duyệt |
| F04 | `004-replay-simulator/` | GĐ0 + GĐ1 | 1 / 11 / 13 | 17 (18,5h) | 30 (66,5h) | Đã rà, xem `checklists/requirements.md`; chờ Vai A |
| F05 | Chưa có trên GitHub | GĐ0 + GĐ1 | — | — | — | Tiến đang làm |
| F06 | `006-vi-text-normalise/` | GĐ0 + GĐ1 | 3 / 8 / 7 | 9 (7h) | 25 (29,5h) | Đã rà, xem checklist; chờ Vai A |
| F07 | `007-typed-extraction/` | GĐ0 + GĐ1 | 1 / 13 / 8 | 20 (17,5h) | 24 (34h) | Rà độc lập: đạt sau khi sửa |
| F08 | `008-admin-unit-location/` | GĐ0 + GĐ1 | 4 / 8 / 13 | 21 (12h) | 12 (18,5h) | Rà độc lập: đạt sau khi sửa |
| F09 | `009-dedup-clustering/` | GĐ0 + GĐ1 | 0 / 8 / 15 | 26 (24h) | 24 (32h) | Rà độc lập: cần trưởng nhóm xem (Q1–Q7); cổng CC-08 `VI PHẠM` chờ Vai A duyệt (đề xuất: chỉ cho GĐ0) |
| F10 | `010-evidence-credibility/` | GĐ0 + GĐ1 | 1 / 8 / 12 | 20 (13,5h) | 29 (45,5h) | Đã rà, xem checklist; chờ Vai A |
| F11 | `011-triage-scoring/` | GĐ0 + GĐ1 | 2 / 6 / 7 | 14 (9h) | 19 (28h) | Rà độc lập: cần trưởng nhóm xem (θ1, tin chia sẻ lại) |
| F12 | `012-operator-console/` | GĐ0 + GĐ1 | 1 / 15 / 7 | 20 (19h) | 35 (48,5h) | Rà độc lập: đạt sau khi sửa; cổng CC-11 `VI PHẠM` chờ Vai A duyệt (có điều kiện đề xuất); Tiến thêm User Story 7 (phím tắt, khả năng tiếp cận, chịu tải) |
| F13 | `013-human-review-override/` | GĐ0 + GĐ1 | 4 / 8 / 16 | 13 (8,5h) | 36 (50h) | Đã rà, xem checklist; chờ Vai A |
| F14 | `014-dispatch-proposal/` | GĐ0 + GĐ1 | 1 / 9 / 10 | 13 (10,75h) | 26 (40,5h) | Đã rà, xem checklist; chờ Vai A |
| F15 | PR #8 | GĐ0 + GĐ1 | 2 / 6 / 11 | Chưa có tasks.md | Chưa có tasks.md | Góp ý PR: cần sửa trước khi duyệt |
| F16 | Chưa có trên GitHub | GĐ0 + GĐ1 | — | — | — | Tiến đang làm |
| F17 | PR #9 | GĐ0 + GĐ1 | 0 / 11 / 6 | Chưa có tasks.md | Chưa có tasks.md | Góp ý PR: cần sửa trước khi duyệt |
| F18 | `018-policy-guardian/` | GĐ0 + GĐ1 | 1 / 10 / 9 | 21 (16,5h) | 27 (39h) | Rà độc lập: đạt sau khi sửa; checklist chờ Vai A |
| F19 | PR #10 | GĐ0 + GĐ1 | 3 / 3 / 12 | Chưa có tasks.md | Chưa có tasks.md | Góp ý PR: duyệt sau khi sửa nhỏ |
| F20 | `020-voice-intake/` | GĐ0 + GĐ1 | 0 / 4 / 17 | 7 (4,5h) | 42 (82,5h) | Đã rà, xem checklist; chờ Vai A |
| F21 | `021-image-intake/` | GĐ1 | 0 / 5 / 13 | 2 (1,5h) | 41 (110h) | Rà độc lập: đạt sau khi sửa; cỡ việc chờ quyết (D10) |
| F22 | `022-commune-risk-layer/` | GĐ0 + GĐ1 | 0 / 6 / 18 | 11 (10,5h) | 18 (28,5h) | Đã rà, xem checklist; chờ Vai A |
| F23 | `023-flood-aware-routing/` | GĐ0 + GĐ1 | 0 / 4 / 11 | 3 (1,5h) | 40 (86,5h) | Rà độc lập chưa trọn; cỡ việc chờ quyết (D10) |
| F24 | `024-eval-harness/` | GĐ0 + GĐ1 | 0 / 6 / 17 | 14 (13,5h) | 34 (76,5h) | Đã rà, xem checklist; chờ Vai A |
| F25 | `025-observability/` | GĐ1 | 0 / 3 / 14 | 1 (0,5h) | 28 (34h) | Đã rà, xem checklist; cỡ việc chờ quyết (D10) |
| F26 | PR #11 | GĐ0 + GĐ1 | 1 / 4 / 13 | Chưa có tasks.md | Chưa có tasks.md | Góp ý PR: cần sửa trước khi duyệt |
| F27 | `027-deploy-ci/` | GĐ0 + GĐ1 | 0 / 12 / 8 | 16 (16h) | 17 (20h) | Rà độc lập: đạt sau khi sửa |
| F28 | `028-transparency-pack/` | GĐ1 | 0 / 8 / 12 | 3 (2,5h) | 39 (54h) | Đã rà, xem checklist; chờ Vai A |
| **21 thư mục ở nhánh này** | | | **26 / 169 / 247** | **296 (238,5h)** | **584 (972h)** | |

Giờ việc còn mở theo vai (lệnh `--summary`, 21 thư mục ở nhánh này):

| Vai | GĐ0 | GĐ1 |
|---|---|---|
| Vai A | 13h | 39h |
| Vai B | 59h | 288h |
| Vai C | 48h | 277,5h |
| Vai D | 29,5h | 130h |
| Vai E | 89h | 237,5h |
| **Tổng** | **238,5h** | **961,5h** |

## 4. Bảng việc trước 16:00 ngày 11/12

**Giả định về sức người** `[Mục tiêu]`: từ 09:30 ngày 10/12 tới 16:00 ngày 11/12, mỗi vai có khoảng 16 giờ làm việc,
tức khoảng 80 giờ cho năm vai. Việc GĐ0 còn mở là 238,5 giờ, gấp ba lần. Khoảng 29 giờ trong số đó đã có mã ứng viên
trên hai nhánh sửa GĐ0 (mục 4.2). Vì vậy bảng dưới chia việc của mỗi vai thành ba phần: **Bắt buộc** (khoảng
58 giờ cho cả năm vai, chừa chỗ cho trục trặc), **Nếu còn giờ**, và **Dời sang tuần 13–19/12** theo đường cắt đã ghi
trong `tasks.md` của từng spec. Ba lỗi an toàn luôn đi trước mọi việc khác.

### 4.1 Đường găng (làm theo thứ tự)

1. **10:30 ngày 10/12, Vai A (0,5h).** Chốt D1, D2, D3, D4 ở mục 8.1, vì nhánh sửa lỗi đang lệch spec ở đúng ba lỗi
   an toàn.
2. **Lỗi an toàn 1: hệ thống tự hạ P1 khi xếp lại.** Vai B sửa `_retriage` trên `fix/gd0-an-toan` để P1 được giữ **ở
   lại `TRIAGED`** kèm bản ghi `POLICY:CHAN` POL-001 và lý do "hệ thống đề xuất hạ mức, chờ người quyết" (F01 T022,
   T023; 1,5h). Hiện nhánh đưa sự vụ sang `REVIEW`, mà bước đề xuất điều động chỉ đọc `TRIAGED` và `ESCALATED`, nên P1
   rơi khỏi điều động. Vai C nối cổng chính sách (F18 T016, 1h). Kiểm: F01 T020, T021 (Vai E, 1h); F18 T011, F11 T009,
   F04 T017 (Vai C, 2h); F13 T009 (Vai D, 0,5h).
3. **Lỗi an toàn 2: P1 kẹt ở `ESCALATED`.** Mã sửa đã có trên nhánh (F01 T009, T010: hệ thống không tự leo thang; P1
   thiếu đội ở lại `TRIAGED` kèm cảnh báo). Vai B đổi tên cảnh báo theo D2 (0,25h). Kiểm: F01 T006, T007 và F13 T023
   (Vai E, 2h). Bàn trực hiện cảnh báo: F01 T011, F14 T014 (Vai D, 1,5h).
4. **Lỗi an toàn 3: hai P2 chiếm chỗ một P1 trong bộ giải.** Mã sửa đã có trên nhánh (F14 T009, T012). Vai B xác nhận
   F14 T013 (0,5h). Kiểm: F14 T006, T008 (Vai E, 2,5h).
5. **Lỗi cùng nhóm: mô hình một mình làm mất P1** (cờ đã an toàn, chia sẻ lại, nước rút). F07 T014, T017 (Vai C, 2,5h).
6. **Trước 22:00 ngày 10/12, Vai B (2h).** Đổi mã luật đặt lại demo sang POL-011 (D4), đẩy `fix/gd0-an-toan`, mở PR
   vào `feat/khung-du-an`, gộp khi CI xanh và có một người duyệt khác tác giả (Vai A bật bảo vệ nhánh ở F27 T022).
7. **Sáng 11/12.** Vai D đẩy và gộp `fix/gd0-ban-do-demo` sau bước 6 (2,5h, gồm đối chiếu). Vai B sửa bước phát lại
   S1 trong CI để lỗi thì đỏ (F27 T021, 0,5h). Vai E viết kiểm thử lát cắt ba lượt (F27 T030, 1,5h).
8. **Bộ đệm và nền bản đồ.** Vai C đưa dấu vân tay lời nhắc vào khóa bộ đệm (F07 T007) **trước**; sau khi mọi thay
   đổi lời nhắc đã gộp, Vai E làm nóng bộ đệm 77 tin S1 trên laptop demo bằng mô hình Vai A chốt ở D5 (F07 T010, 2h) và
   tải nền bản đồ ngoại tuyến (F12 T001, 1h). Làm nóng trước khi khóa đổi thì bộ đệm vô dụng ở OFFLINE.
9. **10:00 ngày 11/12, Vai A.** Quyết đường cắt: demo chạy trực tiếp hay bằng gói (D8, cùng D9). **12:00**: cổng
   phạm vi F22 (F22 T001). Mặc định đề xuất ghi ở mục 8: chạy trực tiếp trên laptop chính; cắt lớp F22 sang GĐ1.
10. **13:00–16:00 ngày 11/12, Vai E (3h).** Một buổi diễn tập rút mạng duy nhất trên laptop demo, gộp bước kiểm
    chứng của nhiều spec (F04 T051, F27 T033, F12 T054, F01 T047, F07 T049, F08 T031, F09 T047, F14 T042, F18 T053,
    F20 T010, F22 T027, F24 T045, F02 T048, F10 T047, F11 T037, F13 T052). Ghi số đo vào mục "Hiện trạng".
11. **16:00 ngày 11/12.** Đóng băng mã. Sau mốc này chỉ sửa tài liệu, mục "Hiện trạng" và khai báo AI.

### 4.2 Việc đã có mã trên hai nhánh sửa GĐ0

Hai nhánh tách từ `f79e2cc`, cả hai đã gộp vào `feat/khung-du-an` tối 10/12: `fix/gd0-an-toan` ở merge commit `756a361`
(PR #46), `fix/gd0-ban-do-demo` ở merge commit `d2cbf13` (PR #47). Cùng tối gộp thêm:

- PR #27 (`ece166c`): việc Vai C của Luân;
- PR #31 (`6d3957b`): kiểm thử Vai E, mang theo PR #50 (`bf15af0`) của Hiếu Yuto cho F13 T008, T009;
- PR #28 (`b7f7eb8`): nhà cung cấp LLM tương thích OpenAI cho F07.

Rạng sáng 11/12 (00:42–01:27) gộp thêm:

- PR #54 (`9d17e6f`): bước phát lại S1 trong CI chạy bằng `shell: bash` để lỗi làm bước đỏ (một phần F27 T021);
- PR #61 (`f77f49d`): kiểm vai phía máy chủ (F18 T017), lý do chưa có đội và tầm với (F14 T007–T013), nhật ký không
  tọa độ (F02 T027, T028), bộ đệm và trình phát chịu lỗi (F07 T008, F04 T014, F27 T013, T014), khối vị trí (F08 T017),
  ca mô hình của F01 T006;
- PR #60 (`c4fa129`): tên sản phẩm đặt lúc dựng web, mã vẫn giữ chỗ `[Tên dự án]`;
- PR #62 (`1914888`): bộ đệm 77 tin S1 làm nóng trên laptop demo (dữ liệu cho F07 T010).

`feat/khung-du-an` đang ở `1914888`; CI xanh ở `f77f49d`, `c4fa129` và `1914888`. PR #49 (Vai D trước đóng băng mã)
chưa gộp. Cột cuối ghi trạng thái quyết định theo mục 8.1. Cột giữa là việc có thể đóng **sau khi chủ việc đối
chiếu DoD** (chạy đúng kiểm thử ghi trong dòng việc), không đóng tự động. Kết quả đối chiếu ngày 11/12 ghi dưới bảng.

| Nhánh và commit | Việc trong spec | Lệch spec, cần quyết |
|---|---|---|
| `fix/gd0-an-toan` 372766a, 5dc1e4a, 4fec7ce | F01 T022, T023; F18 T016, T017 (một phần) | D1: Xong (giữ ở `TRIAGED`, cổng chặn bằng POL-001; không đưa sang `REVIEW`) |
| `fix/gd0-an-toan` 3689313, 5db4f4d, 5a81287 | F01 T009, T010, T025 (nhịp kiểm I4, I5 chạy nền); F14 T013 | D2: Xong; D3: lối ra GĐ0 đã kiểm, bộ chuyển cuối chốt ở F01 T036 (GĐ1) |
| `fix/gd0-an-toan` ab3e2da, 20fa3e5, c6227a3 | F14 T009, T012 | Không |
| `fix/gd0-an-toan` 761e9ac, b195421, 0022d70, 0df41fe, 7fba18e, 7b5b490, f328b50 | F01 T016, T017, T018; F08 T008, T016, T017; F14 T010 (một phần); vòng CAP trung thực của F17 (PR #9) | D7: một `OperatingArea`; phần điều chỉnh so với phương án mặc định chờ Minh xác nhận (mục 8.1) |
| `fix/gd0-an-toan` eaf2d2c, 501fc90, 4c0c4b2, afb6bad, b32829d, a168c19 | F02 T029, F18 T018 (đồng hồ chung; chưa đạt DoD; Vai A chọn (a) hoặc (b), xem mục Hiện trạng của spec F02 (nhánh `spec/F02-decision-ledger`) và ghi chú dưới T018 trong `tasks.md` của F18); F18 T024 (CAP qua POL-006, đã đánh `[x]` trên nhánh `spec/F18-policy-guardian`); F07 T023 (một phần); danh tính khi phát lại (AC-F04-23, một phần) | Không |
| `fix/gd0-an-toan` 427fbb4, 9617c44, 86149ae, bc4daaa, f53717d, 5250fb1, f2d8ee1, 18edf76 | F12 T017; F04 T014; F27 T031, T032 dưới dạng điểm cuối API | D4: Xong; D6: Xong |
| `fix/gd0-an-toan` 320d0a4, 7c22ea0 | Trích xuất chạy ngoài khóa kho (ghi vào "Hiện trạng" của F07, F12) | Không |
| `fix/gd0-an-toan` 406298f, 27284e5, beafbd5, 0efa1e7, 1b98c48 | F10 T006; lý do của F11 khi luật tính mạng chỉ dựa vào vùng ngập minh họa | Không |
| `fix/gd0-ban-do-demo` c2b7acc, ecbe670, 6b53e80, af46703 | F12 T032; lệnh tải nền cho F12 T001 (vẫn phải chạy) | Không (cổng CC-11 của F12 chờ Vai A duyệt) |
| `fix/gd0-ban-do-demo` 7ecfe4c, 2504bdc, ba16145, 86b141c, bd265a8 | F12 T033 | Không |
| `fix/gd0-ban-do-demo` 47fa535, 2e1c470, 818a0e0 | F12 T034; F08 T018; F14 T017 | Không |
| `fix/gd0-ban-do-demo` a96c5f4, 461ea68, 51421b9, 610b4d5, bc3a8ac, fc8d80e, 2dbda12, 6c8266d, e1658dd | F12 T019, T021; F18 T025; F04 T015 (một phần); xác nhận phiếu trước "Đã an toàn" của F15 (PR #8) | D6: Xong (nút ở PR #47) |
| `fix/gd0-ban-do-demo` 4d9b144, 2dc678a, 569a5fb, a093343 | F27 T013, T014 (một phần) | Không |
| `fix/gd0-ban-do-demo` 8c2dfce | Sổ tay demo 12/12, dùng cho buổi diễn tập ở bước 10 | Không |

**Kết quả đối chiếu DoD trên `1914888` (11/12, đọc mã và kiểm thử, đối chiếu CI; không chạy lại bộ kiểm thử).** Chỉ
gồm các gói trên nhánh này; việc của F01, F02, F18 ghi trên nhánh spec của gói đó (F01 T006, F02 T027, T028, F18 T017
đã đánh ở đó ngày 11/12).

- Đã đánh `[x]`:
  - F12 T017, F14 T012 (từ 10/12); F13 T008, T009 (PR #50, T009 chạy thường).
  - Từ PR #61: F14 T007, T008 (kiểm thử viết đỏ ở `aed8ed5`, trước mã), F14 T010, T011, T013; F04 T014; F27 T013,
    T014; F07 T008.
- Chờ Vai A, vì kiểm thử vào cùng commit với mã nên chưa từng đỏ trước (như F18 T022, F01 T007, F12 T012): F04 T013
  (`a590093`), F27 T010 (`1a6867a`), F27 T011 và F07 T004 (`010830a`), F08 T014 (`82cea1b`). Kiểm thử có và xanh.
- Chờ Vai A, vì bằng chứng khác DoD: F12 T021, T033 bỏ `[x]` ngày 11/12. Mã và kiểm thử script
  (`web/test/overdue.test.mjs`, `web/test/map-clusters.test.mjs`) đã gộp ở PR #47, nhưng DoD đòi ca trình duyệt của
  T014, T028, chưa viết. Vai A chấp nhận kiểm thử script hoặc sửa DoD rồi mới đánh.
- Chưa đạt DoD, giữ mở:
  - F12 T019: còn kiểm tay quickstart.md bước 5 trong buổi diễn tập. Đây là điều kiện của cổng CC-11.
    `web/test/live-stream.test.mjs` khóa hồi quy.
  - F12 T032: đã khóa khung và mức thu nhỏ; nền cắt đúng khung (`web/test/basemap.test.mjs`). Chưa tắt lớp ranh giới,
    nhãn tên biển và địa danh đảo của nền.
  - F12 T034: PR #47 vẽ vòng theo `uncertainty_m` máy chủ gửi, là bán kính riêng của từng xã chứ không cố định 3 km.
    Chú thích khác chữ của việc, chú thích "khớp backend" ở `web/src/lib/vocab.ts` còn nguyên, và chưa thấy lời báo
    cho F17 trên PR #9. Chủ F12 quyết viết lại T034 theo hợp đồng C2 hay giữ mở.
  - F14 T017: còn kiểm tay quickstart.md bước 5, làm trong buổi diễn tập.
  - F14 T009: còn thiếu ghi chép tra tài liệu bộ giải; chữ của việc còn tả trọng số, trong khi mã giải theo tầng.
  - F08 T017: khối vị trí có `plus_code`, `uncertainty_m`, `precise` (PR #61), nhưng lệch hợp đồng
    `contracts/location-api.md` mục 2: tâm xã trả `plus_code` rỗng, và đầu ra có thêm `in_area`.
  - F27 T021: PR #54 đặt `shell: bash`, nhưng chưa có `test_ci_pipelines_fail_on_first_error` và chưa có lượt CI đỏ
    trên nhánh nháp.
  - F27 T022: `.github/required-checks.txt` đã gộp (PR #61), nhưng `feat/khung-du-an` vẫn "Branch not protected".
  - F08 T018, F04 T015, F14 T014: phần giao diện còn lại nằm ở PR #49.
- Có mã hoặc dữ liệu trên `feat` nhưng không thuộc danh sách đối chiếu lần này: phần Vai C của PR #27; F13 T023,
  F14 T006 của PR #31; F07 T010 của PR #62. Chủ việc đối chiếu DoD rồi đánh `[x]`. F14 T006 vướng cùng điều kiện
  "đỏ trên mã hiện tại" như F01 T007, nên Vai A quyết.

Tích hợp dịch vụ bản đồ trong nước: đang làm — nhánh `feat/goong-geo`; spec không đặc tả lại phần đó. Mặc định gộp sau
12/12 (D8).

### 4.3 Theo vai

**Vai A: trưởng nhóm, pháp lý** (việc mở 13h; bắt buộc khoảng 9,5h)

- Bắt buộc:
  - Chốt D1–D4 trước 10:30 ngày 10/12, D5–D9 trước giờ ghi ở mục 8.1 (1,5h).
  - Duyệt hai cổng `VI PHẠM`; điều kiện đề xuất đã soạn ngày 10/12 ở `plan.md` của từng spec: F09 CC-08 (khóa hộ đọc được
    trong nhật ký) và F12 CC-11 (giao diện nối lại, T019, sửa khi chưa có kiểm thử viết trước).
  - Bật bảo vệ nhánh `feat/khung-du-an`: F27 T022 (0,5h). Chưa làm: ngày 11/12 nhánh vẫn "Branch not protected".
  - Quyết các việc kiểm thử vào cùng commit với mã (mục 4.2): F04 T013, F07 T004, F08 T014, F27 T010, T011, F02 T021,
    F18 T012, T022; và F12 T021, T033 (kiểm thử script thay ca trình duyệt).
  - Khai báo AI gộp **một lượt, một PR**, thay cho 19 lần sửa rời cùng tệp `docs/KHAI-BAO-SU-DUNG-AI.md`: F01 T046,
    F02 T046, F04 T050, F06 T036, F07 T048, F08 T030, F09 T046, F10 T046, F11 T036, F12 T053, F13 T051, F14 T041,
    F18 T052, F20 T009, F21 T001, F22 T026, F23 T001, F27 T070, F28 T003 (9,5h nếu làm rời; khoảng 3h nếu gộp). Vai A
    nhận luôn F11 T036 và F20 T009 của Vai C.
  - Sửa câu sai về điểm khôi phục trong khai báo AI: F28 T002 (1h). Sửa lời về bộ ca: F24 T011, T012 (1h).
  - Rà lời demo để không hứa điều chưa có (tuyến tránh ngập, vết theo yêu cầu, chi phí đo thật): F23 T003, F25 T001 (1h).
  - Cập nhật ADR-0008: F02 T047 (0,5h). Cổng phạm vi F22 lúc 12:00 ngày 11/12: F22 T001 (0,5h).
- Nếu còn giờ: không còn việc GĐ0 khác.

**Vai B: backend, điều phối** (việc mở 59h; khoảng 17,5h có mã ứng viên ở mục 4.2; bắt buộc khoảng 10h)

- Bắt buộc:
  - Sửa `_retriage` theo D1: F01 T022, T023 (1,5h). Đổi tên cảnh báo (D2, 0,25h). Đổi POL-007 sang POL-011 (D4, 0,5h).
    Xong 10/12 trong PR #46 (`756a361`); F01 T022, T023 còn chờ đối chiếu DoD.
  - Đẩy, mở PR, gộp `fix/gd0-an-toan` (1,5h). Xong 10/12: PR #46, merge commit `756a361`.
  - Đối chiếu DoD rồi đánh `[x]` kèm bằng chứng cho việc đã có trên nhánh: F01 T009, T010, T016, T017; F02 T029;
    F04 T014; F08 T017; F12 T017; F14 T009, T010, T012; F18 T018, T024; F27 T013, T014 (2h). F02 T029 và F18 T018:
    chưa đạt DoD; Vai A chọn (a) hoặc (b), xem mục Hiện trạng của spec F02 (nhánh `spec/F02-decision-ledger`) và ghi chú dưới T018 trong `tasks.md` của F18.
    Đã đối chiếu 10/12 (bình luận trên #40), 11/12 trên `d2cbf13` và lại trên `1914888` (dưới bảng mục 4.2): đã đánh
    F01 T009, T010, T016, T017, F12 T017, F14 T010, T012, T013, F18 T017, T024, F04 T014, F27 T013, T014; F08 T017
    lệch hợp đồng, F02 T029 và F18 T018 chờ Vai A chốt (b) (phép kiểm của (b) đã gộp ở PR #61, commit `728ae85`).
  - F14 T011, T013 (1h). F27 T021 (0,5h). F07 T008, bộ đệm chịu được tệp hỏng (1h). F18 T017, vai trò của POL-001 và
    POL-005 (1h). Xong ở PR #61 (`f77f49d`), trừ F27 T021 (còn kiểm thử có tên và lượt CI đỏ thử).
- Nếu còn giờ: F02 T003, T004, T024, T025 (người duyệt trong nhật ký, 3h); F12 T018, T026 (1,5h); F10 T010 (0,5h);
  F07 T009, T018 (1h); F04 T010, T011 (2h); F01 T008 (0,5h); F09 T003, T017, T023, T024 (tách khỏi sự vụ, 5h; theo
  câu hỏi Q6 của F09 đây là phần cắt đầu tiên nếu trễ).
- Dời sang tuần 13–19/12: F18 T015, T023 (luật POL-008, POL-009, 3h); F22 T003, T007 (2h, theo cổng F22 T001);
  F24 T008 (1h); F27 T010, T011, T031, T032 (3,5h; xem D6); F02 T015 (1h); F04 T013 (1,5h).

**Vai C: AI, xử lý ngôn ngữ** (việc mở 48h; bắt buộc khoảng 13,5h)

- Bắt buộc:
  - PR #27 (`ece166c`) đã gộp tối 10/12 với phần mã của nhóm việc dưới; việc nào đã làm, việc nào chưa ghi ở mô tả
    PR #27. Commit `994ceeb` (F07 T003, T007) đã có trên `feat/khung-du-an`, nên vế "F07 T007 và `994ceeb` đã gộp" trong
    điều kiện làm nóng bộ đệm của D5 đã đạt. Chủ từng việc đối chiếu DoD rồi đánh `[x]`; trên nhánh này chưa việc nào
    trong nhóm được đánh.
  - F07 T014, T017: mô hình một mình không làm mất P1 (2,5h).
  - F18 T011, T016 (1,5h); F11 T009 (0,5h); F04 T017 (1h): khóa lỗi an toàn 1 ở ba tầng.
  - F07 T003, T005, T007: khóa bộ đệm theo lời nhắc và lược đồ, phát lại S1 khi chặn mạng (3h). T007 phải gộp trước
    lúc Vai E làm nóng bộ đệm.
  - F02 T021, T026: che số và tên trong lý do ghi vào nhật ký (1,5h). T026 đã đánh; T021 chờ Vai A (kiểm thử cùng
    commit với mã).
  - F11 T006, T008: P1 có độ tin cậy thấp vẫn giữ P1, xác minh song song (1h).
  - F09 T012, T013: cùng số liên lạc không còn tự gộp hai hộ (2,5h).
- Nếu còn giờ: F06 T002, T003, T004, T008, T009 (4,5h); F09 T004, T009, T011, T016 (5h); F10 T003, T017, T020 (2h);
  F11 T015, T016 (θ1, 2h); F08 T015, T019, T036 (1,5h); F07 T015 (1h).
- Dời sang tuần 13–19/12: F20 T004–T008 (3,5h; GĐ0 của F20 đã có 8 bản ghi phiên âm sẵn); F24 T003, T004, T009 (4,5h,
  theo đường cắt của F24); F27 T012, T020 (1,5h); F06 T010 (1h). F10 T006 đã có mã ứng viên trên nhánh.

**Vai D: frontend, bản đồ** (việc mở 29,5h; khoảng 10h có mã ứng viên; bắt buộc khoảng 9h)

- Bắt buộc:
  - Đẩy, gộp `fix/gd0-ban-do-demo` và đối chiếu: F12 T019, T021, T032, T033, T034; F14 T017; F18 T025; F08 T018;
    F04 T015 (một phần); F01 T018 (2,5h). Gộp xong tối 10/12: PR #47, `d2cbf13`. Đối chiếu 11/12: F12 T021, T033 chờ
    Vai A (kiểm thử script thay ca trình duyệt); F12 T019, T032, T034 và F14 T017 chưa đạt DoD (lý do dưới bảng mục 4.2); F08 T018, F04 T015 còn phần ở
    PR #49; F18 T025, F01 T018 đối chiếu trên nhánh spec của F18, F01.
  - Cảnh báo P1 thiếu đội trên bàn trực: F01 T011, F14 T014 (1,5h). Đang ở PR #49, chưa gộp.
  - Ẩn "Đổi mức", "Duyệt" với vai ngoài `truc_xa`, `chi_huy` (giám khảo sẽ thử): F13 T011, T013 (2h). Đang ở PR #49,
    chưa gộp.
  - Kiểm phía người của sàn P1: F13 T008, T009 (1h). Xong: PR #50 (`bf15af0`), vào `feat/khung-du-an` qua PR #31;
    đã đánh `[x]` ngày 11/12. Móc kiểm thử bản đồ: F12 T002 (0,5h). Bảng bằng chứng: F12 T027 (1,5h). Hai việc này
    đang ở PR #49, chưa gộp.
- Nếu còn giờ: F10 T011, T018 (2h); F09 T015, T018 (1,5h); F08 T012, T034 (1,5h; F08 T008, T016 có mã ứng viên trên
  nhánh an toàn); F02 T005, T028 (1h); F13 T017, T020 (1h).
- Dời sang tuần 13–19/12: F22 T008, T009 (3h, theo cổng F22 T001); F09 T021, T025 (1,5h, đi cùng tách khỏi sự vụ).

**Vai E: dữ liệu, kiểm thử** (việc mở 89h; bắt buộc khoảng 16,5h; quá tải nặng nhất)

- Bắt buộc:
  - Kiểm thử ba lỗi an toàn: F01 T006, T007, T020, T021; F13 T023; F14 T006, T008 (5,5h). PR #31 (`6d3957b`) đã gộp
    tối 10/12 với kiểm thử cho F01 T006, T007, T013, T014, T020, T021, F13 T023, F14 T006 và F27 T030; chủ việc đối
    chiếu DoD rồi đánh `[x]`. F14 T007, T008 đã đánh: kiểm thử viết đỏ ở `aed8ed5`, gộp ở PR #61; PR #53 (F14 T008) nay
    thừa. F01 T006 đã đánh trên nhánh spec của F01 (PR #61, `9f777dd`).
  - Tọa độ ngoài địa bàn: F01 T013, T014 (1h). Tải bản tin cảnh báo khi không có danh tính hoặc sai vai: F18 T022 (1h).
  - Làm nóng bộ đệm S1: F07 T010 (2h). Tải nền ngoại tuyến: F12 T001 (1h).
  - Kiểm thử lát cắt ba lượt: F27 T030 (1,5h). Chạy bộ ca và hai tin gõ trực tiếp: F07 T019, T020 (1,5h).
  - Buổi diễn tập rút mạng gộp ở bước 10 của mục 4.1 (3h, thay cho khoảng 9h nếu chạy riêng từng spec).
- Nếu còn giờ: F18 T026 (câu chèn lệnh, 1h); F14 T007, T016 (2h); số đo mốc trên `f79e2cc` trước khi gộp nhánh sửa:
  F06 T001, F07 T001, F09 T001, F10 T001, F11 T001 (2,5h; chạy trên commit cũ nên làm được bất cứ lúc nào).
- Dời sang tuần 13–19/12: F02 T002, T009, T010, T011, T016 (6h; demo giữ cách lưu hiện tại, D9); F04 T006, T007,
  T008, T012, T018, T020 (6h); kiểm thử còn lại của F08, F09, F10, F11, F13 (khoảng 20h); F12 T014, T025, T028 (4,5h);
  F18 T007–T010, T012, T013 (4h); F21 T002; F22 T002, T004, T005, T006; F23 T002; F24 T001, T002, T005, T006, T007,
  T010; F27 T015, T016, T017 (theo D8); F28 T001.
- Đề xuất: kiểm thử viết trước là việc của người làm phần cài đặt (hiến pháp nguyên tắc XI). Vai B và Vai C xong
  phần bắt buộc thì nhận kiểm thử của chính việc mình từ danh sách dời của Vai E.

## 5. Kế hoạch GĐ1 (13/12/2026 – 07/01/2027)

**Sức người** `[Mục tiêu]`: năm người × 4 tuần × 26–39 giờ, khoảng 520–780 giờ. Việc GĐ1 đã có trong `tasks.md` là
961,5 giờ, chưa tính GĐ1 của F03, F05, F15, F16, F17, F19, F26 (chưa có tasks.md). Phải cắt ít nhất 200–450 giờ; thứ
tự cắt đề xuất ở cuối mục.

| Tuần | Mục tiêu | Việc chính | Cổng cuối tuần |
|---|---|---|---|
| 13–19/12 | Gộp nhánh, ổn định, chốt spec còn lại | Gộp `feat/goong-geo` theo D7, D8; làm hết việc GĐ0 đã dời ở mục 4.3; sửa và duyệt PR #7–#11, rồi plan và tasks của F03, F15, F17, F19, F26; Tiến đưa F05, F16 lên GitHub; F01 T036–T038 (lối ra `ESCALATED`, sau khi Vai A duyệt D3); F26 phân quyền cơ bản vì F04, F12, F18 cần; F04 T031 sinh S2; F08 chọn nguồn ranh giới xã (trước 20/12); F20 chọn bộ nhận dạng giọng nói; F23 dựng thử bộ định tuyến cục bộ trên laptop demo | CI xanh trên `feat/khung-du-an` sau khi gộp đủ ba nhánh; mọi spec có tasks.md; S2 sinh xong |
| 20–26/12 | Dữ liệu giữ riêng và đo | F04 T032 gán nhãn S2 lần hai (Vai D, độc lập với người sinh), F04 T033 đóng băng S2 trước mọi lần chỉnh quy tắc; F11 hiệu chuẩn chỉ trên phần hiệu chuẩn của S2 (AC-F11-12); F06, F07, F09 đo trên tập phát triển; F10 mưa và gọi lại; F22 điểm nguy cơ; F14 kỹ năng, sức chứa; F13 đánh giá độc lập trước và nút dừng; F12 lọc nhiều xã; F19 chuyển chế độ tự động; F15 bốn nút qua bot thật; F17 đối chiếu mẫu báo cáo nhanh | S2 đóng băng, có kappa; nhãn cụm S2 xong trước 27/12 |
| 27/12–02/01 | Đường chuẩn và mở rộng | F24 đường chuẩn người (27/12–02/01), pass^5, đường chuẩn mô hình cục bộ; F20 đo lỗi từ theo giọng; F21 phần đã chốt ở D10; F23 tuyến tránh đa giác ngập; F25 vết và chi phí; F28 thẻ mô hình, datasheet, nháp DPIA; F03 thử lại và hàng "Cần người xem" (PR #7). Lưu ý nghỉ ngày 01/01 | Số đo trên tập giữ riêng chạy được đầu–cuối |
| 03–07/01 | Đóng băng số đo và diễn tập | F24 chạy tập đóng băng một lần, chỉ số này được lên slide; F28 hoàn tất gói minh bạch; F27 kiểm giấy phép trong CI, gói ngoại tuyến cho máy dự phòng; diễn tập ba lượt rút mạng; đóng băng mã Chung kết ngày 05/01 `[Mục tiêu]` | Slide chỉ có số từ tập đóng băng; 08/01 Chung kết |

Giờ GĐ1 còn mở theo spec và vai (21 thư mục ở nhánh này, sau khi F04 T032 chuyển sang Vai D):

| Spec | Vai A | Vai B | Vai C | Vai D | Vai E | Tổng |
|---|---|---|---|---|---|---|
| F01 | 0,5 | 15 | 0 | 0 | 8 | 23,5 |
| F02 | 0 | 10,5 | 0,5 | 3 | 10,5 | 24,5 |
| F04 | 0,5 | 17,5 | 15 | 10 | 23,5 | 66,5 |
| F06 | 0 | 2,5 | 23,5 | 0 | 3,5 | 29,5 |
| F07 | 0,5 | 12,5 | 12,5 | 2 | 6,5 | 34 |
| F08 | 2,5 | 2 | 4 | 5 | 5 | 18,5 |
| F09 | 1 | 7 | 18,5 | 1,5 | 4 | 32 |
| F10 | 1,5 | 14 | 9,5 | 8 | 12,5 | 45,5 |
| F11 | 1 | 2 | 15 | 1 | 9 | 28 |
| F12 | 0,5 | 14 | 0 | 14 | 9,5 | 38 |
| F13 | 1 | 17 | 6,5 | 12,5 | 13 | 50 |
| F14 | 1,5 | 14,5 | 5,5 | 10 | 9 | 40,5 |
| F18 | 1,5 | 16 | 10,5 | 4 | 7 | 39 |
| F20 | 4 | 17 | 36,5 | 7 | 18 | 82,5 |
| F21 | 3 | 36 | 46,5 | 10 | 14,5 | 110 |
| F22 | 1,5 | 5,5 | 5 | 4,5 | 12 | 28,5 |
| F23 | 0,5 | 30 | 6,5 | 27,5 | 22 | 86,5 |
| F24 | 0,5 | 2 | 49 | 3 | 22 | 76,5 |
| F25 | 0,5 | 24,5 | 4,5 | 0 | 4,5 | 34 |
| F27 | 1,5 | 13,5 | 1 | 0 | 4 | 20 |
| F28 | 15,5 | 15 | 7,5 | 1 | 15 | 54 |
| **Tổng** | **39** | **288** | **277,5** | **124** | **233** | **961,5** |

**Thứ tự cắt đề xuất** (giờ tiết kiệm là ước lượng):

1. F21 (110h, danh mục ghi cỡ M): giữ cờ "cần người xem" và mô tả ảnh của danh mục, cắt tập giữ riêng ảnh, ô chọn ảnh
   trên form và kết luận cờ; hoặc dời cả F21 sang GĐ2+ (D10). Tiết kiệm 60–110h.
2. F23 (86,5h, vượt cỡ L): cắt T028, T027, T038, rồi chỉ giữ chặn đa giác ngập cho xe; ca nô tính đường chim bay.
   Khoảng 40h.
3. F20 (82,5h): một bộ nhận dạng, đo lỗi từ trên ba giọng. Khoảng 35h.
4. F28 (54h): làm trước ba tiêu chí của danh mục. Khoảng 20h.
5. F04 (66,5h): S3, S4 nhỏ hơn; S2 bắt buộc. Khoảng 20h.
6. F25 (34h): giữ lõi khoảng 28h theo câu hỏi Q2 của F25. Khoảng 6h.

## 6. Rủi ro

| Rủi ro | Ảnh hưởng | Cách giảm | Vai theo dõi |
|---|---|---|---|
| Việc GĐ0 gấp ba sức người; Vai E 89h | Phần bắt buộc không xong trước 16:00 11/12 | Bảng mục 4.3; Vai A rà tiến độ lúc 22:00 ngày 10/12, 10:00 và 12:00 ngày 11/12 | A |
| Hai nhánh sửa lỗi chỉ nằm trên một máy, chưa đẩy | Hỏng máy là mất ba bản sửa lỗi an toàn và toàn bộ phần bản đồ demo | Đẩy cả hai nhánh lên GitHub ngay sau D1–D4, kể cả khi chưa gộp | B, D |
| Bản sửa giữ P1 trên nhánh đưa sự vụ sang `REVIEW` | P1 rơi khỏi điều động, ngược AC-F01-14 và AC-F18-06 | D1; kiểm thử F01 T021 và F04 T017 | B |
| POL-007 trùng mã giữa `fix/gd0-an-toan` và `feat/goong-geo` | Nhật ký ghi một mã cho hai luật | D4; `docs/POLICY.md` là sổ đăng ký mã luật | B |
| Ba định nghĩa vùng hoạt động (cấu hình của F01, hàm của `feat/goong-geo`, `OperatingArea` trên nhánh) | Tin được nhận ở chỗ này nhưng bị chặn ở chỗ khác | D7 | B, D |
| Làm nóng bộ đệm trước khi khóa bộ đệm đổi theo lời nhắc | Demo OFFLINE gọi mô hình và treo | Thứ tự ở bước 8 mục 4.1; F07 T049 trong buổi diễn tập | C, E |
| Bước phát lại S1 trong CI không đỏ khi lỗi | Hồi quy lọt vào nhánh tích hợp | F27 T021 trước khi gộp nhánh | B |
| Người gán nhãn S2 lần hai cùng vai với người sinh | Số đo Chung kết mất tính độc lập | Đã chuyển F04 T032 sang Vai D; Vai A giải bất đồng | A, E |
| Lời demo hứa điều chưa có (tuyến tránh ngập, vết theo yêu cầu, chi phí đo thật) | Giám khảo hỏi và không có bằng chứng | F23 T003, F25 T001 | A |
| Hai cổng `VI PHẠM` chờ Vai A duyệt, điều kiện đề xuất soạn ngày 10/12: F09 CC-08, F12 CC-11 | Khóa hộ đọc được nằm trong nhật ký; phần nối lại ở giao diện chỉ được kiểm tay ở GĐ0 | Không nạp dữ liệu thật trước F09 T048; kiểm tay F12 quickstart.md bước 5 trong buổi diễn tập; kiểm thử của PR #47 khóa hồi quy khi gộp | A |
| Khai báo AI có câu sai về điểm khôi phục | Hồ sơ mâu thuẫn với mã | F28 T002 | A |
| Spec PR #7–#11 chưa duyệt; F05 và F16 chưa có trên GitHub | F04, F07, F12, F14, F18, F20, F21 đang dựa vào giả định về các spec đó | Duyệt trong tuần 13–19/12; đổi tham chiếu khi spec gộp | A |
| Máy phát triển thiếu bộ nhớ | Không chạy được bộ kiểm thử; mục "Hiện trạng" thiếu chữ "Đạt" | Chạy kiểm thử trên laptop demo trong buổi diễn tập | E |
| GĐ1 961,5h so với 520–780h | Chung kết thiếu số đo | Thứ tự cắt ở mục 5; D10 | A |

## 7. Vai và người (trưởng nhóm điền)

| Vai | Phạm vi | Người chính | Người dự phòng | Giờ có trước 16:00 11/12 | Giờ mỗi tuần ở GĐ1 |
|---|---|---|---|---|---|
| Vai A | Trưởng nhóm, pháp lý, duyệt cổng CC, khai báo AI | | | | |
| Vai B | Backend, điều phối, cổng chính sách, CI | | | | |
| Vai C | AI, xử lý ngôn ngữ, xếp mức, đánh giá | | | | |
| Vai D | Frontend, bản đồ, bàn trực | | | | |
| Vai E | Dữ liệu, kịch bản, kiểm thử, diễn tập | | | | |

## 8. Câu hỏi mở và giả định mặc định

Mỗi câu có giả định mặc định; đội làm theo mặc định cho tới khi trưởng nhóm trả lời.

### 8.1 Cần quyết trước giờ đóng băng mã

| Mã | Câu hỏi | Mặc định | Hạn |
|---|---|---|---|
| D1 | Bản sửa giữ P1 khi xếp lại: giữ sự vụ ở `TRIAGED` (AC-F01-14, AC-F18-06) hay đưa sang `REVIEW` như `fix/gd0-an-toan`? | **Đã áp dụng 10/12** (`fix/gd0-an-toan`, commit `beb12b2`, `b28f013`): giữ nguyên trạng thái, cổng chặn đề nghị hạ mức của hệ thống bằng POL-001 (một bản ghi `POLICY:CHAN`), lý do ghi "hệ thống đề xuất hạ mức, chờ người quyết"; P1 giữ ở `TRIAGED` vẫn vào phương án sau | Xong |
| D2 | Tên cảnh báo P1 thiếu đội: `P1_KHONG_DU_DOI` (9 tệp spec, PR #7) hay `P1_CHUA_CO_DOI` (nhánh)? | **Đã áp dụng 10/12**: `P1_KHONG_DU_DOI` trên cả hai nhánh (`01fba90` backend, `daddcaa` web) | Xong |
| D3 | Lối ra của `ESCALATED`: nhánh thêm sang `ASSIGNED`, `PROPOSED`, `RESOLVED` ở GĐ0; F01 dự kiến sang `TRIAGED`, `RESOLVED` ở GĐ1 (T036) sau khi Vai A duyệt; tài liệu kiến trúc ghi 24 chuyển | Giữ lối ra của nhánh cho 12/12 (chỉ người chỉ huy đưa sự vụ vào `ESCALATED`, nên không còn sự vụ kẹt); tuần 13–19/12, F01 T036 chốt bộ chuyển cuối và sửa số chuyển trong tài liệu kiến trúc | Đã kiểm 10/12: tài liệu kiến trúc ghi đúng 26 chuyển, chỉ người chỉ huy vào `ESCALATED`, lối ra `ASSIGNED`, `PROPOSED`, `RESOLVED` |
| D4 | Hai luật cùng mã POL-007 (đặt lại demo trên nhánh; dữ liệu cá nhân gửi dịch vụ bản đồ ở `feat/goong-geo`) | **Đã áp dụng 10/12**: luật làm mới demo thành POL-011 (`a1b220d`), `POLICY_VERSION` lên `policy-2026.12.10.2` (`e9d9928`); `docs/POLICY.md` có "Sổ đăng ký mã luật", số kế tiếp POL-012. Spec F18 (PR #19, mục "Sổ mã luật") đã cấp POL-012 đến POL-020 cho các PR spec đang mở; số trống kế tiếp POL-021; F18 T051 chép sổ vào `docs/POLICY.md` | Xong |
| D5 | Mô hình ghim để làm nóng bộ đệm S1 | **Chốt theo phương án mặc định, 10/12 (Minh)**: `qwen3:1.7b` (câu hỏi 1 của F27; đã là mặc định trong `backend/src/cuunan/config.py` trên `feat/khung-du-an`); `gemma4:e4b` chỉ khi laptop demo có ít nhất 16 GB RAM và kịp làm nóng lại; Vai A duyệt tệp bộ đệm trước khi đưa vào kho. Chỉ làm nóng sau khi F07 T007 (dấu vân tay lời nhắc trong khóa bộ đệm) và commit `994ceeb` của PR #27 (bộ đệm rỗng vẫn được ghi ra tệp) đã gộp | Xong |
| D6 | Đặt lại demo: lệnh dòng lệnh lưu trữ tệp (F27 T031, T032) hay điểm cuối API có xoay chuỗi nhật ký (nhánh) | **Chốt theo phương án mặc định, 10/12 (Minh)**: dùng điểm cuối API và nút "Làm mới dữ liệu demo" cho 12/12. Phần máy chủ đã có trên `feat/khung-du-an` (`756a361`, PR #46): `POST /api/demo/reset` qua POL-011 (chỉ người chỉ huy hoặc quản trị); bản ghi `DEMO_RESET` đóng chuỗi cũ và cất vào `ledger-archive/`, `LEDGER:CHUOI_MOI` mở chuỗi mới mang băm cuối của chuỗi cũ. Nút ở màn Diễn tập nằm trên PR #47, chờ gộp. GĐ1 viết lại F27 T031, T032 thành lệnh bọc cùng hàm đó, không có đường đặt lại thứ hai | Xong |
| D7 | Một định nghĩa vùng hoạt động | **Chốt, điều chỉnh so với phương án mặc định; Minh xác nhận trước khi đẩy.** Phương án mặc định giữ tham số cấu hình của F01 T016 (`operating_bbox`, `operating_buffer_km`); bản chốt bỏ hai tham số đó cho khớp mã: nguồn duy nhất là `OperatingArea` (`backend/src/cuunan/geo/area.py` trên `feat/khung-du-an`), dựng bằng `operating_area()` từ `Settings.operating_provinces` (mặc định Đắk Lắk). Mã không có tham số `operating_bbox`, `operating_buffer_km`, nên F01 T016 bỏ hai tham số này khỏi mô tả việc. Khi gộp `feat/goong-geo` (F08 T001), `AdminResolver.operating_bbox()` lấy khung từ `OperatingArea`, không giữ khung riêng | Chờ Minh xác nhận trước khi đẩy |
| D8 | Thứ tự gộp và đường demo | **Mặc định đề xuất, Vai A xác nhận lúc 10:00 11/12**: `fix/gd0-an-toan` (đã gộp, `756a361`, PR #46) → `fix/gd0-ban-do-demo` (PR #47, CI xanh, chờ Hiếu Yuto đối chiếu phần Vai D ở #41) → `feat/goong-geo` sau 12/12 (demo chạy OFFLINE nên không cần nhánh đó). Laptop chính chạy trực tiếp; gói chỉ cho máy dự phòng nếu F27 T015 xong trước 10:00 11/12. Tối 10/12, F27 T015 chưa bắt đầu, nên đề xuất chạy trực tiếp, không dùng gói | 10:00 11/12 |
| D9 | Nhật ký có lưu bền trên máy demo không (AC-F02-06 so với quy trình demo của F04) | **Mặc định đề xuất, Vai A xác nhận lúc 10:00 11/12 cùng D8** (cách lưu theo máy và đường demo D8 chọn): giữ cách lưu của tệp khởi động hiện tại, tức `CUUNAN_PERSIST_LEDGER=true` trên vùng lưu `api-state` (`infra/docker-compose.yml`); chạy cục bộ thì mặc định không lưu bền (`persist_ledger=False`). Khởi động lại API vẫn giữ chuỗi cũ nhưng kho sự vụ rỗng, nên bấm làm mới dữ liệu demo (D6) trước mỗi lượt. Kho lưu bền một tệp (F02 T016) dời sang tuần 13–19/12 | 10:00 11/12 |
| D10 | Cỡ việc của F21, F23, F25, F28 vượt cỡ ở danh mục | F21 giữ cờ "cần người xem" và mô tả ảnh, cắt phần còn lại (mục 5); F23 cắt theo danh sách của nó; F25 giữ lõi 28h; F28 làm trước ba tiêu chí | 13/12 |

### 8.2 Theo từng spec

**F01**
- Giá trị T của I4: giữ 30 phút ở GĐ0 (kịch bản demo đã tập theo 30 phút); trưởng nhóm chốt cho GĐ1 ở T027.
- Đóng sự vụ khi gọi lại báo đã an toàn: giữ `TRIAGED → STALE → RESOLVED` do người làm ở GĐ0; quyết cùng D3 ở GĐ1.

**F04**
- Thứ tự demo: khởi động lại máy chủ, phát S1 trước, tin của giám khảo sau, không gửi tin thử qua form trước khi
  phát. Mặc định: đồng ý, ghi trong `quickstart.md`.
- Tốc độ trên sân khấu: phát 600x (khoảng 57 tin trong 2 phút); AC-F04-01 vẫn đo ở 60x.
- Kênh của tin phát lại: hiển thị "Phát lại (mô phỏng Zalo…)", giữ kênh gốc trong tệp kịch bản.
- Người gán nhãn S2 lần hai: Vai D, độc lập với người sinh; Vai A giải bất đồng; đóng băng trong tuần 20–26/12.
- Tạm dừng, tua, đồng hồ chạy tiếp, cờ làm nóng bộ đệm: dời GĐ1.
- Chỉ `quan_tri` điều khiển phát lại ở chế độ diễn tập (AC-F04-23, cần F26): làm ở GĐ1.
- Tổng cỡ S1–S4: khoảng 300 tin `[Mục tiêu]`.
- Trường "người quan sát gốc" cho F10: F10 chốt định nghĩa ở GĐ1, F04 thêm vào nhãn S2–S4.
- Kiểm thử AC-F04-14 chạy dạng xfail nghiêm cho tới khi lỗi xếp lại được sửa.

**F06**
- Che tên ở cổng tiếp nhận cho mọi bước AI hay chỉ ở bản gửi ra ngoài: chỉ ở bản gửi ra ngoài (GĐ1).
- Che số máy bàn và chữ O: GĐ1; kéo lên GĐ0 chỉ khi F02 T026 đã gộp và Vai C còn giờ.
- "Độ chính xác cấp từ" đo trên dạng so khớp có được lên slide: có, kèm câu ghi cách đo.
- Ai làm Vai C, Vai E cho F06 trước giờ đóng băng: người làm F07 nhận T002–T010; Vai E chạy T001, T037 cùng lúc đo F11.
- Thứ tự gộp `normalize.py` với `feat/goong-geo`: thứ tự nào cũng được ở GĐ0; mẫu số máy bàn làm sau khi nhánh đó gộp.

**F07**
- Dự phòng khi mô hình lỗi: phương án C (câu hỏi 1 của spec F03, PR #7): GĐ0 rơi về quy tắc; GĐ1 thử lại tối đa 2
  lần, chỉ với lỗi lược đồ. Trưởng nhóm xác nhận cùng PR #7.
- Mô hình ghim: theo D5. Bàn trực đứng trong lúc gọi mô hình trực tiếp ở GĐ0: chấp nhận cho 12/12, hoặc chọn mô hình
  nhỏ hơn.
- AC-F07-11 (mô hình một mình không làm mất P1): là lỗi an toàn, làm đầu tiên (T014, T017).

**F08**
- Nguồn ranh giới xã cho GĐ1: kiểm hai nguồn trước 20/12, chọn nguồn có ranh giới sau sắp xếp và giấy phép không cấm
  dùng thương mại; không có thì để trống xã cho tin chỉ có tọa độ.
- Vòng bất định: F08 tính bán kính, cờ chính xác và Plus Code ở máy chủ; F12 vẽ (đã xử lý ngày 10/12).
- Hỏi lại thừa khi người ở phường Phú Yên chỉ viết "Phú Yên": chấp nhận.
- Ngưỡng 15 km, sàn 3 km, 100 m: dùng ở GĐ0, hiệu chuẩn ở GĐ1.
- Bản vá tọa độ ngoài địa bàn: F01 T018 (Vai D); F08 chỉ viết kiểm thử T006.

**F09**
- Q1, luật "cùng số và cùng hộ hoặc gần": cần bằng chứng dương; ngoại lệ là tin cập nhật khi số đó có đúng một sự vụ
  đang mở.
- Q2, mô hình ngôn ngữ tự gộp cặp biên ở GĐ1: theo AC-F09-22, chỉ ở ONLINE và DEGRADED, có công tắc "chỉ gợi ý".
- Q3, đóng sự vụ bị gộp tay: `REVIEW → REJECTED` do người. Lệnh tách và gộp tay chỉ cài ở F09 (đã chốt ngày 10/12).
- Q4, gắn với sổ trạng thái hộ (#13 mục 6.1): không thuộc F09.
- Q5, nhãn cụm S2: do hai người gán của F04 làm cùng nhãn mức khẩn, trước 27/12.
- Q6, giữ lệnh tách ở GĐ0: giữ, là phần cắt đầu tiên nếu trễ.
- Q7, khóa hộ đọc được trong nhật ký ở GĐ0 (cổng CC-08 `VI PHẠM`): chấp nhận vì là dữ liệu tổng hợp, băm ở GĐ1. Chờ Vai A
  duyệt; điều kiện đề xuất, chỉ cho GĐ0: không nạp dữ liệu thật trước khi F09 T048 xong; T048 sửa, F02 T049 chỉ kiểm lại.

**F10**
- Thêm chuyển `TRIAGED → CONFIRMED` hay dùng nhãn xác minh riêng: nhãn riêng, không thêm chuyển.
- Chỉ có người thân báo thì thành phần nguồn giới hạn ở hai nguồn: có.
- Ngưỡng "đồng loạt": từ 3 số mới, cùng dấu vân tay, trong 10 phút.
- Giữ bằng chứng vùng ngập tổng hợp trong luật tính mạng ở demo: giữ, người thuyết trình nói rõ lớp là tổng hợp (nhánh
  an toàn đã đặt trọng số 0 và gắn cờ cho vùng minh họa).
- Cờ "số từng báo sai": chỉ trong đợt, chỉ người duyệt xem; Vai A rà căn cứ pháp lý.
- Sản phẩm vùng ngập từ vệ tinh: chỉ sản phẩm từ ảnh radar mở ngày 20/11/2025, có ghi công.
- Dữ liệu khách quan có cộng vào số nguồn không: không cộng hai lần.

**F11**
- Tin chia sẻ lại có dấu hiệu tính mạng: giữ `CHO_NGUOI_DUYET` (khớp nhãn S1 và ca 10).
- θ1 = 65, θ2 = 40; Vai A duyệt giá trị trình bày ở Chung kết.
- Ai sửa `_retriage`: F01 (mặc định); F11 chỉ kiểm lại (T009).

**F12**
- Pháp lý nền bản đồ: nền cắt từ dữ liệu bản đồ mở, phục vụ từ máy demo, khóa khung nhìn, không vẽ ranh giới quốc
  gia, ranh giới biển, địa danh đảo; Vai A xác nhận. (Cổng CC-09 của F12 ghi ĐẠT cho phần giấy phép dữ liệu nền.)
- Cổng CC-11 `VI PHẠM` (T019 sửa phần nối lại ở giao diện khi chưa có kiểm thử viết trước): chờ Vai A duyệt; điều
  kiện đề xuất: ở GĐ0 kiểm tay theo quickstart.md bước 5; kiểm thử script của PR #47 là khóa hồi quy khi gộp.
- Danh tính khi đọc: không đòi ở GĐ0 (máy demo cục bộ); theo F26 ở GĐ1.
- Hàng rà soát hộ (#13 mục 6.1): hàng riêng, không trộn với hàng đợi sự vụ, không tự sinh P1.
- Thu hẹp GĐ0: đếm và ẩn tọa độ ngoài địa bàn (AC-F12-15) và kiểm thử tự động phần nối lại (AC-F12-05) dời GĐ1.

**F13**
- Phạm vi nút dừng (GĐ1): trích xuất chỉ dùng quy tắc; xếp mức ghi `CHO_NGUOI_DUYET` với lý do "tự động hóa đang
  dừng"; không sinh phương án điều động; tiếp nhận và che dữ liệu vẫn chạy.
- Sửa trường ngoài ghim vị trí, tách, gộp: dời GĐ1 (tách, gộp dùng lệnh của F09).

**F14**
- Lệnh trả sự vụ từ `ESCALATED` về hàng chờ xã: F01 làm thao tác và điểm cuối (T036–T038), F13 làm nút (đã chốt ngày
  10/12).
- AC-F14-03 (đổi đội trước khi duyệt) dời GĐ1: chấp nhận.
- Ngưỡng tầm với: 80 km `[Mục tiêu]`, cấu hình được.
- Bảng kỹ năng và bảng chuyển đúng nơi (115, 114, 113, UBND xã): không dùng tới khi Vai A duyệt.
- Sổ trạng thái hộ: không đưa vào phương án điều động.
- Ma trận thời gian trực tuyến với dữ liệu thật: tắt; demo chỉ dùng dữ liệu tổng hợp.

**F20**
- Đưa đoạn âm thanh tổng hợp có đồng ý vào buổi 12/12: không; chỉ 8 bản ghi đã phiên âm.
- Ghi giọng: thành viên và tình nguyện viên đọc kịch bản tổng hợp, ký mẫu đồng ý; âm thanh để ngoài kho mã; xóa sau
  Chung kết trừ khi người ghi đồng ý giữ.
- Bộ nhận dạng và thư viện giải mã LGPL: chọn theo R3; chấp nhận liên kết động; Vai A ghi ngoại lệ.
- Tin thoại thật từ bot: không thuộc GĐ1 của F20 (thuộc F05).
- Lỗi S1-0046 thành P1 giả: không sửa trước giờ đóng băng (lỗi lệch về phía an toàn); không dùng sự vụ đó làm ví dụ demo.

**F21**
- Ảnh có dấu hiệu tính mạng có tự nâng mức không: không, chỉ gắn cờ đứng đầu danh sách.
- Nguồn ảnh thử: ảnh dàn dựng có đồng ý và ảnh do AI tạo có nhãn "ảnh tổng hợp".
- GPS trong ảnh: giữ làm gợi ý trong kho dữ liệu cá nhân, không tự áp dụng; Vai A kiểm căn cứ.
- Cỡ việc: theo D10.
- Luật chính sách cho ảnh: mở rộng POL-003, không thêm mã mới.
- Ô chọn ảnh trên form người dân (chủ F05): tùy chọn, tối đa 3 ảnh.
- Đối chiếu thời tiết: để GĐ2+.

**F22**
- Lớp minh họa có vào demo 12/12 không (cổng phạm vi, F22 T001): **mặc định đề xuất là cắt, Vai A xác nhận lúc 12:00
  ngày 11/12.** Chỉ giữ khi khối bản đồ GĐ0 của F12 đã xong: T032, T033, T034 (cả ba đã gộp ở PR #47, `d2cbf13`; đối
  chiếu DoD 11/12 mới đạt T033, xem dưới bảng mục 4.2) và
  F12 T001 (nền ngoại tuyến trên laptop demo). Kể cả khi xong, User Story 1 của F22 (T004–T009) cần khoảng 7h trong lúc
  Vai E chạy buổi diễn tập 13:00–16:00. Khi cắt: User Story 1, T004–T009 và T027 đổi nhãn sang GĐ1; T002, T003 chuyển
  sang tuần đầu GĐ1.
- Nguồn p ở GĐ1: bảng mưa lưu sẵn của F10; không đăng ký nguồn dự báo lũ có danh sách chờ trừ khi Vai A quyết.
- Ba bậc hiển thị: dưới 0,33; từ 0,33 tới dưới 0,66; từ 0,66 `[Mục tiêu]`, Vai A duyệt.

**F23**
- Phạm vi GĐ1 vượt cỡ L: theo D10.
- Laptop demo Chung kết có chạy bộ định tuyến cục bộ: có, bật riêng; thiếu bộ nhớ thì dùng tuyến tính sẵn và nói rõ.
- Ai thay lớp vùng ngập tổng hợp bằng lớp ngập thật: F10.
- Sửa lời "tuyến tránh ngập tính sẵn": Vai A, ở F23 T003.
- Ai được gỡ vùng chặn do người khác vẽ: `truc_xa` và `chi_huy`, có ghi nhật ký.
- Lưới lục giác cho ca nô ở GĐ1: không, dùng đường chim bay.

**F24**
- Chỉ số độ phủ phụ thuộc sổ trạng thái hộ: giữ chỗ "chưa đo".
- Người tham gia đường chuẩn người: thành viên không chỉnh quy tắc cộng sinh viên tình nguyện, đồng ý bằng giấy, mã bí
  danh, tuần 27/12–02/01.
- Đường chuẩn cộng đồng: chỉ phobert-base (MIT) trên dữ liệu nội bộ.
- Đường chuẩn mô hình đám mây: chỉ mô hình cục bộ; đám mây chỉ trên dữ liệu tổng hợp qua POL-003 khi Vai A duyệt.
- Không công bố con số nào ở Vòng Loại.
- Người viết tập giữ riêng: Vai E; người gán thứ hai: Vai D; Vai A giải bất đồng.
- Vai C bận ba lỗi an toàn tới trưa 11/12: phần bộ chấm dời sang tuần đầu GĐ1.
- 300–1.000 tin có hai người gán: không bắt buộc cho cả bộ; hai người gán chỉ cho phần giữ riêng.
- Dữ liệu cộng đồng có số điện thoại thật: không dùng.

**F25**
- Q1, bảng giá chung: `data/reference/llm_pricing.json`, F24 đọc cùng tệp.
- Q2, phạm vi 34h vượt cỡ S: giữ lõi khoảng 28h, đề nghị sửa cỡ F25 thành M.
- Q3, máy demo có chạy nổi dịch vụ truy vết: đo ở T003; không đủ thì dùng công cụ xem nhẹ, sau đó là video có nhãn.
- Q4, cho vết rời máy demo ở GĐ1: không.

**F27**
- Mô hình đóng gói: theo D5.
- Đường demo 12/12: theo D8.
- Nhật ký lưu bền trên máy demo: theo D9.
- Bảo vệ nhánh: áp cho `feat/khung-du-an` ngay, bốn job bắt buộc, một người duyệt khác tác giả; quản trị kho được vượt
  khi khẩn cấp và phải ghi lý do.
- Máy sạch để diễn tập: laptop của thành viên không làm phát triển, đã cài Docker Desktop, tắt Wi-Fi.
- Đường cắt lúc 10:00 ngày 11/12: Vai A quyết; nếu lệnh dựng gói chưa xong thì phần gói sang GĐ1.

**F28**
- Thời hạn lưu: dữ liệu cá nhân xóa 30 ngày sau khi đóng sự vụ `[Mục tiêu]`; nhật ký 12 tháng `[Mục tiêu]`.
- Mức tự phân loại: lập kế hoạch như rủi ro cao, ghi "chưa xác minh" cho phụ lục.
- Hợp đồng xử lý dữ liệu với dịch vụ bản đồ trong nước ở GĐ1: không; chỉ dữ liệu tổng hợp, chỉ ONLINE.
- Tên người rà soát trong khai báo AI: ghi vai, chỉ ghi tên khi thành viên đồng ý.
- Giấy phép của dự án: giữ "chưa chọn giấy phép" tới khi có ADR riêng.
- Người ký DPIA khi thí điểm: Trưởng Ban Chỉ huy Phòng thủ dân sự xã của đơn vị thí điểm, ở GĐ2+.
- Cỡ F28: theo D10.

**F02, F18**: không có câu hỏi mở riêng ngoài D1, D4, D9.

**F03, F15, F17, F19, F26**: câu hỏi mở nằm trong PR #7–#11 và trong góp ý duyệt PR. Câu hỏi 1 của F03 (phương án C)
quyết định cách F07 dự phòng ở GĐ1.
