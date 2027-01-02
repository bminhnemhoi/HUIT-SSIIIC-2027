# Phương án ghép #276, #291 và main (31/12/2026)

Trạng thái đọc lúc làm: #291 `1986f6e7`, #276 `6f8a2910` (mô tả PR ghi "Bản nháp, chưa xin gộp"), main `f6b13b24`, khung `f9051a7e`.
Đây là phương án: chưa gộp PR nào, chưa đổi dấu hoàn thành nào.

## 1. Lỗi e2e của #276: không do #291

- Chỉ một ca đỏ: `web/e2e/citizen-form.spec.ts:148`, form người dân trên 3G giả lập. Ba lần đo 3165, 3165, 3163 ms, ngưỡng 3000 ms.
- #276 không chứa commit nào của #291. Cùng ca này đạt trên #291 (run 52896197824) và trên khung.
- Lượt trước của #276 (`1cd24f73`) đo 3313 ms; `6f8a2910` giảm còn 3163 ms, chưa đủ.
- Người sửa: Minh (bminhnemhoi). Trang người dân của #276 thêm ảnh, tin thoại và yêu cầu dữ liệu cá nhân; chưa đo phần nào nặng nhất.

## 2. Thứ tự đề xuất

1. Gộp #291 vào khung (không xung đột).
2. Đưa main vào khung: xung đột ba `tasks.md` (mục 5) và một dòng ở `web/playwright.config.ts` (mục 4).
3. Minh gộp khung vào #276 và giải xung đột một lần: 16 tệp của #291, thêm khoảng 10 tệp do main.

Làm #276 trước thì #291 và phần trên main đều phải giải lại cùng các màn hình đó.

Các tệp chỉ main xung đột với #276 (chưa kể `web/e2e/checkin.spec.ts`, đã đổi tên ở #291): `eval/asr/DONG-Y.md`, `web/e2e/households.spec.ts`, `web/e2e/policy.spec.ts`, `web/playwright.config.ts`,
`dispatch-view.tsx`, `incident-actions.tsx`, `needs-review.tsx`, `policy-queue.tsx` (trong `web/src/components/console/`),
`web/src/lib/api/keys.ts`, `web/src/lib/live-stream.ts`. main có các bản sửa lỗi 30/12 trên cùng màn hình (ví dụ `6c1a0a12`, `aa1e5184`,
`105f44a4`, `e1363611`, `d19e3946`), phải chuyển sang bản của #276 chứ không bỏ. Phần này chưa thử ghép.

## 3. 16 tệp xung đột #276 và #291

Hai bên tự làm cùng tính năng. Đề xuất lấy bản #276 cho 15 tệp `web/`, vì nó đầy đủ hơn và có nhiều ca kiểm hơn.

| Tệp | Tính năng | Người phụ trách tính năng |
|---|---|---|
| `web/src/components/citizen-portal.tsx` | F05 ảnh kèm tin | Hiếu Nguyễn |
| `web/src/components/console/field-view.tsx`, `web/src/lib/api/queries-field.ts`, `web/e2e/field-card.spec.ts` | F15 thẻ đội | Hiếu Nguyễn |
| `web/src/components/console/reports-view.tsx`, `web/e2e/outbox-delivery.spec.ts` | F16 trạng thái gửi | Hiếu Nguyễn |
| `web/src/components/console/incident-detail.tsx`, `web/e2e/voice-intake.spec.ts` | F16 pin yếu, F20 phiên âm | Hiếu Nguyễn |
| `web/src/components/console/checkin-panel.tsx`, `web/src/components/map/area-draw.tsx` | F32 điểm danh | Hiếu Nguyễn |
| `web/src/components/console/desk-view.tsx`, `web/src/components/map/incident-map.tsx` | F32 và F23 dùng chung bản đồ | Hiếu Nguyễn, Minh |
| `web/src/lib/identity.ts`, `web/src/lib/api/types.ts`, `web/test/live-stream.test.mjs` | Phiên đăng nhập, kiểu, luồng sự kiện | Minh |
| `specs/020-voice-intake/tasks.md` | Dấu hoàn thành, xem mục 5 | Hiếu Nguyễn |

## 4. Git không báo xung đột nhưng ghép vẫn hỏng

- `web/src/lib/vocab.ts` (trùng `SPEAKER_VI` và khóa), `web/src/lib/api/client.ts` (trùng thuộc tính), `web/src/app/(console)/doi/page.tsx`: lỗi kiểu. Lấy bản #276.
- `web/src/lib/live-stream.ts`: một ca kiểm đỏ. Lấy bản #276.
- `web/playwright.config.ts`: **đã sửa ở #291 (`1986f6e7`).** Trước đó hai bên cùng đặt tên `checkin.spec.ts`: bản của #291 cần máy chủ thật nên bị bỏ qua trong CI, và sau khi ghép thì bốn ca điểm danh của #276 cũng bị bỏ qua mà CI vẫn xanh. Bản của #291 nay là `checkin-live.spec.ts`. `web/test/e2e-mock-list.test.mjs` đỏ nếu một tệp viết cho máy chủ giả lại nằm trong danh sách bỏ qua.
- Khi đưa main vào khung, tệp này xung đột một dòng: giữ bốn dòng main thêm và dùng `**/checkin-live.spec.ts`, bỏ `**/checkin.spec.ts`. Chọn nhầm thì cùng bộ kiểm đó đỏ.
- `web/e2e/checkin-live.spec.ts` viết cho màn điểm danh cũ của #291. Khi lấy màn của #276 thì phải viết lại hoặc bỏ; CI không chạy tệp này nên không tự báo.
- `web/e2e/citizen-form.spec.ts`: các ca ảnh của #291 dựa vào trường `images`, còn #276 gửi `attachment_ids`. Lấy bản #276; ca ảnh đã có ở `citizen-media.spec.ts`.
- Không mang theo (bản #276 thay thế): `card-channel.tsx`, `card-contact.tsx`, `incident-last-seen.tsx`, `reread-flags.tsx`, `transcript-block.tsx`, `voice-transcript.ts`, `citizen-photos.ts` và ba tệp kiểm của chúng.

**Phải chuyển sang bản #276, nếu không sẽ mất tính năng (F15 T020):** đội trưởng đã đăng nhập, đúng đội, đang làm nhiệm vụ thì được xem số.
Máy chủ cho phép (`center.card_contact`), nhưng `contactAccess` ở `web/src/lib/task-card.ts` của #276 luôn trả "Gọi qua bàn trực" cho đội trưởng.
Mang theo cả ca kiểm "Đội trưởng đăng nhập xem rồi ẩn số trên thẻ được giao".

**Đã thử trên bản sao ngoài kho** (#276 + #291, chưa có main): kiểu 0 lỗi, lint 0 lỗi, 945/949 ca đơn vị đạt, 3 hỏng. Lấy thêm `live-stream.ts` của #276
thì ca của tệp đó đạt (23/23). Hai ca còn lại phải viết lại: `web/test/session-client.test.mjs` (gọi `fetchAudioBlob` đã bị thay) và
`web/test/citizen-feedback.test.mjs` (bộ nạp không tìm thấy `next/link`; đây là bằng chứng của F16 T048). **Chưa chạy Playwright, build hay pytest trên bản ghép.**

## 5. Dấu hoàn thành

Mọi `tasks.md` git tự ghép đều giữ đủ dấu của hai bên, đã kiểm từng việc. Chỉ ba tệp phải ghép tay:

| Việc | Đề xuất | Căn cứ |
|---|---|---|
| F15 T032 | `[x]`, lấy dòng của main | `claude-2-ket-qua.md`, `test_team_scope_support.py`, `field-card.spec.ts` |
| F20 T048 | `[x]`, lấy dòng của #276 | `docs/KHAI-BAO-SU-DUNG-AI.md` mục 4 và 4.1 |
| F15 T031; F20 T010, T026, T050; F25 T003, T028 | Giữ `[x]` của #291 và nối thêm ghi chú của main | Chỉ có xác nhận của Hiếu ngày 31/12; main ghi còn chờ (F20 T050 không có ghi chú) |

**Chín dấu chỉ có lời xác nhận:** sáu việc ở dòng cuối, cùng F27 T016, T017, T033. Hiếu đã xác nhận lại ngày 31/12 là các việc này xong, không kèm
số đo. Giữ dấu và giữ nguyên nhãn "Hiếu xác nhận; chưa bổ sung biên bản đo mới"; không dẫn chúng như kết quả đo. DoD của F20 T050, F25 T003 và T028
đòi số đo hoặc biên bản, nên vẫn cần bổ sung khi có.

15 dấu của #291 ở F05, F15, F16, F20, F32 có tên tệp kiểm vẫn còn sau khi ghép, nhưng nội dung là bản của #276. Phải chạy lại Playwright với máy chủ
thật rồi mới coi bằng chứng còn đúng, nhất là F15 T020 và F16 T048.
F32 T040, T044, T045 dẫn `checkin-live.spec.ts`; khi lấy màn điểm danh của #276 thì đổi bằng chứng sang `checkin.spec.ts` của #276.
