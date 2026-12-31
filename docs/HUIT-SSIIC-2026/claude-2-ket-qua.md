# Kết quả Claude 2: F15 T031, T032 và hồi quy quyền, trạng thái đội

Ngày 30/12/2026, nhánh `hieuhcod0904/kairos-claude-2`, gốc `bccde856`. Dữ liệu tổng hợp, `CUUNAN_MODE=OFFLINE`, thư mục trạng
thái tạm riêng. API ở cổng 8102, web ở cổng 3102 (`next dev`). Không ngắt mạng máy, không chạy S2, S4, không push hay merge.

## Kết luận

- **T032 (bước 3 đến 7): đạt**, sau khi sửa ba lỗi nêu dưới.
- **T031 (bước 1, 2): chưa đánh dấu.** Bước 1 đạt. Luồng bước 2 đạt trên trình duyệt với máy chủ thật, mọi yêu cầu ra ngoài
  bị chặn. Còn thiếu một lần làm tay khi rút mạng thật.

## Lỗi đã sửa

1. **Đội hỗ trợ bấm nút thay đội chính được** (quyền, chế độ đăng nhập). Đội trưởng đội hỗ trợ qua được phạm vi đội; máy chủ
   sau đó so với `team_id` do người gọi tự gửi. Khai mã đội chính thì `POST /api/teams/{team_id}/status` trả 200, kể cả "Đã an
   toàn" (đóng hẳn sự vụ). Danh sách hộ và dấu "Đã kiểm tra" dùng cùng cách so đó. Nay đội lấy từ tài khoản, trả 403 và ghi
   `AUTH:TU_CHOI`. Bốn ca bấm nút đỏ trước khi sửa (nhận 200 thay vì 403). Ca danh sách hộ và dấu hộ viết cùng lúc với bản
   sửa: lần chạy đầu đỏ vì thiếu dữ liệu hộ, nên chưa có bằng chứng đỏ riêng cho hai điểm vào này.
2. **Mất ghi chú đang gõ** (`field-view.tsx`). Gõ ghi chú trong lúc lượt "Nhận" chưa trả lời thì ghi chú bị xóa, "Không tiếp
   cận được" bị từ chối vì thiếu lý do. Đỏ trước khi sửa. Ô nhập trước đây ghi "tùy chọn", nay nói rõ khi nào bắt buộc.
3. **Mất lời xác nhận "Đã báo không tiếp cận được"** khi thẻ rời màn trước lúc có câu trả lời. Đỏ trước khi sửa, khi cho câu
   trả lời về chậm.

Quickstart cũng được sửa: bước 4 gọi `tests/test_team_button_errors.py`, tệp không tồn tại (pytest thoát mã 4); bước 2 và 4
mô tả sai vài chỗ so với giao diện.

## Kiểm thử theo bước

| Bước | Lệnh hoặc cách kiểm | Kết quả |
|---|---|---|
| 1 | `pytest` ba tệp khóa, `test_center_flow.py`, `test_pol_009_no_eta_before_en_route.py` | 8 + 91 + 5 đạt |
| 2 | `field-card.spec.ts`, ca "Giao đội trọn vòng": trực xã bị chặn duyệt (POL-004), chỉ huy duyệt, đúng một tin đang đến sau Nhận, "Không tiếp cận được" kèm ghi chú, quét số trên sáu màn, chuỗi nhật ký | đạt |
| 2 | `final-rehearsal.spec.ts`, ca đường chính: phát S1 bằng nút trên màn Diễn tập | đạt, 1,4 phút |
| 3 | `test_task_cards.py`, `test_task_card_idempotency.py`, `test_task_card_updates.py`; đọc `GET /api/teams/{id}/cards` | 11 đạt; một thẻ `hieu_luc`, không có số |
| 4 | `test_team_arrived.py`; `field-card.spec.ts` | 5 đạt; bàn trực thấy giờ tới |
| 5 | `test_contact_assigned_team.py`, `test_team_scope_buttons.py`, `test_team_cards_api.py` | 19 đạt |
| 5 | `test_team_scope_support.py` (mới) | 10 đạt |
| 5 | Trình duyệt, chế độ `login`, ba tài khoản tổng hợp: đội A xem số, đội B không thấy thẻ và bị 403 khi đọc thẻ, xem số, bấm Nhận; `CONTACT:XEM` chỉ có `card_id`, `report_id`; nhật ký không có số | 2 ca đạt, lặp 2 lần |
| 6 | `test_team_channel.py`, `test_card_household_check.py`; nhãn mô phỏng, dấu hộ và cờ "Đội chưa nhận qua kênh nhắn tin" trên trình duyệt | 21 đạt; trình duyệt đạt |
| 7 | `field-card.spec.ts` với máy chủ thật và với máy chủ giả (`E2E_MOCK=1`) | 2 đạt; 1 đạt |

Cờ kênh lỗi trên trình duyệt dùng phản hồi đọc thẻ đã thay `channel_delivered=false`. Luật phía máy chủ do
`test_channel_down_flags_console` kiểm.

Toàn bộ backend, chạy 5 phần song song: 8.386 đạt, 53 bỏ qua, 13 xfail, 1 đỏ. Ca đỏ là
`test_normalize.py::test_offline_normalise_each_message_under_50ms`, đo thời gian lúc máy đang tải nặng; chạy riêng tệp đó thì
đạt. Năm ca `perf` chạy riêng: đạt. `ruff`, `pyright src`, `pnpm lint` (0 lỗi, 1 cảnh báo), `pnpm typecheck`,
`check_specs.py --strict` của F15: đạt.

## Hồi quy hàng rà soát hộ (F12, F38), đã sửa

Ca "ghi tinh trang mot ho thi ho roi hang ra soat" của `web/e2e/households.spec.ts` đỏ 2/2 lần khi máy đang chạy nhiều bộ kiểm
thử, xanh 3/3 lần khi máy rảnh. Máy chủ luôn ghi đúng; chỉ lời "Đã ghi tình trạng hộ" bị mất.

- **Nguyên nhân:** sau khi ghi, trang tải lại hàng rà soát, độ phủ và nhật ký rồi mới gọi `onSuccess` của `mutate()`. Hàng rà
  soát về trước thì dòng của hộ, cùng biểu mẫu, đã rời màn, và React Query không gọi `onSuccess` của biểu mẫu đã gỡ.
- **Cùng lỗi ở form gắn hộ** (`household-link.tsx`): mất lời "Đã gắn hộ". Ca cũ không thấy, vì câu đó cũng nằm trong khối hộ đã gắn.
- **Sửa:** hai form báo kết quả theo lời hứa của `mutateAsync`. Câu trả lời về muộn chỉ đóng biểu mẫu của đúng hộ vừa ghi, không
  đóng biểu mẫu người trực vừa mở cho hộ khác (điểm này chưa có ca kiểm riêng).
- **Kiểm thử:** hai ca giữ câu trả lời tải lại tới khi biểu mẫu rời màn, nên đỏ chắc chắn trước khi sửa. Sau khi sửa: đạt, lặp 3
  lần. Thêm bước gỡ hộ, trước đây chưa có. Form gỡ không tái hiện được lỗi nên giữ nguyên mã.
- **Ca liên quan:** `households.spec.ts` 4/4 và `field-card.spec.ts` 2/2 với máy chủ thật; `household-review.spec.ts` và
  `field-card.spec.ts` 2/2 với máy chủ giả; `pnpm lint` 0 lỗi, `tsc` đạt. Không đổi mã backend nên không chạy lại pytest.

## Câu trả lời về muộn ở các biểu mẫu cứu hộ (F09, F12, F13, F14, F38), đã sửa

Đã rà mọi chỗ gọi `mutate()` trong `web/src`. Phiếu chi tiết dựng lại theo từng sự vụ, nên người trực bấm gửi rồi sang sự vụ khác
là biểu mẫu rời màn khi máy chủ chưa trả lời. Tìm thấy bốn lỗi; dữ liệu máy chủ ghi vẫn đúng ở cả bốn:

1. **Mất lời xác nhận:** gọi lại, ghim vị trí, sửa thông tin, chuyển giao, gộp, tách, trả về hàng chờ, chọn mức độc lập, gỡ hộ.
2. **Đóng nhầm biểu mẫu của sự vụ kế tiếp:** đổi mức và duyệt. Ghi chú người trực đang gõ ở sự vụ sau bị mất.
3. **Bị từ chối mà không báo:** máy chủ từ chối sau khi biểu mẫu đã rời màn thì màn hình không hiện gì, người trực dễ tưởng đã ghi.
4. **Hai hộ liên tiếp:** đề nghị kiểm tra hộ thứ hai khi hộ thứ nhất chưa xong thì mất một lời xác nhận.

**Sửa:** hàm chung `web/src/lib/late-reply.ts`. Lời xác nhận luôn hiện; chỉ đóng biểu mẫu khi nó còn trên màn; bị từ chối khi
biểu mẫu đã rời màn thì hiện "Chưa ghi được" kèm lý do.

**Kiểm thử:** `web/e2e/late-reply.spec.ts`, 13 ca. Trên mã cũ (`5d9e7859`) đỏ 13/13, trên mã mới đạt 13/13. Các bộ liên quan với máy
chủ thật: `human-review` 5/5, `blind-first` 1/1, `dispatch` 4/4, `households` 4/4, `field-card` 2/2; với máy chủ giả: `household-review` 1/1, `operator-console-mock` 8/8. `pnpm test` 786 đạt, 0 hỏng, 2 ca ghi sẵn "todo"; `pnpm lint` 0 lỗi; `pnpm typecheck` đạt. Không đổi backend.

**Sửa theo cùng cơ chế, chưa có ca riêng:** chuyển lên cấp trên, vị trí theo gợi ý, chốt mức cuối, dán nhiều mã hộ, đọc lại tin.

**Đã xem, không đổi:** đề xuất phương án, công tắc tự động hóa, nhập cuộc gọi, phát lại, báo cáo, khảo sát trên bản đồ và nút "Đã kiểm
tra" trên thẻ đội. Dữ liệu mới về không gỡ các phần này; chỉ mất lời báo nếu người dùng tự rời trang khi đang gửi.

## F18 T025: tải bản tin CAP có gửi danh tính, đạt

Mã đã có sẵn và đúng, nên không sửa mã sản phẩm. Phần thiếu là bằng chứng, và hai ca kiểm cũ còn lỏng: ca trình duyệt vẫn xanh nếu
máy chủ trả `CHAN`, ca đơn vị giả lập sai phán quyết của vai `truc_xa`.

- **`truc_xa`:** yêu cầu mang đúng danh tính, nhận 403 `HOI_NGUOI`. Màn hình hiện "Lá chắn chính sách: cần người có thẩm quyền" và
  "POL-006: Gửi báo cáo ra ngoài cần chỉ huy ký duyệt". Không có tệp tải về; nhật ký có một bản ghi `POLICY:HOI_NGUOI`.
- **`chi_huy`:** chưa duyệt báo cáo thì cũng bị hỏi; duyệt xong thì tải được, yêu cầu mang danh tính người chỉ huy.
- **Thử phá mã:** đổi cách đọc `HOI_NGUOI` hoặc gửi sai danh tính thì ca mới đỏ.
- **Kết quả:** `reports.spec.ts` 5/5 với máy chủ thật; bốn tệp pytest về báo cáo và chính sách 106 đạt; `pnpm test` 786 đạt;
  `pnpm lint` 0 lỗi; `pnpm typecheck` đạt.
- **Còn nên làm:** một người trong đội tự bấm lại một lần với vai cán bộ trực xã (màn Báo cáo, "Gửi thử để xem lá chắn chính sách").

## F18 T042 và T045: hàng "Chờ người có thẩm quyền", đạt

T042 (`7f706f6c`) viết kiểm thử trước, ca bảng trên màn hình đỏ vì chưa có bảng. T045 (`7887edf4`) làm bảng, ca đó xanh.

- **Người chỉ huy** thấy việc đang chờ ở bàn trực (`/`), dưới hàng đợi sự vụ: loại việc, mã luật, lý do, người yêu cầu, giờ hết hạn. Nút
  "Duyệt" và "Từ chối" luôn mở hộp xác nhận, có ô ghi chú. Duyệt thì bản tin phát hành đúng một lần; từ chối thì không có tệp.
- **Vai khác** thấy trạng thái, không có nút quyết. Người yêu cầu thấy kết quả và ghi chú của yêu cầu mình trong 30 phút, không phải
  tải lại trang.
- **Hai người cùng quyết:** người bấm sau thấy lỗi "không còn chờ quyết định" trong hộp, không có gì được phát hành.
- **Màn hẹp:** bảng gọn thành một dòng ở chân, bấm vào mới mở. Bản đầu đè lên hàng đợi ở bề ngang 390 px, đã sửa và có ca kiểm.
- **Kết quả:** `policy.spec.ts` 6/6 trên cả `next dev` lẫn bản build. Với máy chủ thật: `reports` 5/5, `human-review` 5/5,
  `blind-first` 1/1, `operator-console` 5/5, `households` 4/4, `late-reply` 13/13, `design-honesty` 2/2 trên bản build; với máy chủ giả:
  `household-review` 1/1, `operator-console-mock` 8/8. `pnpm test` 793 đạt, 0 hỏng, 2 ca ghi sẵn "todo"; `pnpm lint` 0 lỗi;
  `pnpm typecheck` và `pnpm build` đạt; `test_policy_queue.py` 9 đạt.
- **Lỗi có sẵn, chưa sửa:** `dispatch-view.tsx:651` đặt `<details>` trong `<p>`. Với `next dev`, lớp phủ báo lỗi gửi thêm một POST và làm
  ca "consequential actions confirm" của `design-honesty` đỏ; trên bản build ca này xanh.

## F18 T063: đọc đủ nội dung trước khi duyệt, đạt

- **Hộp duyệt** hiện nguyên văn tin gửi người báo, gồm bản SMS không dấu khi có thể dùng, hoặc từng trường của thẻ gửi bàn 113 mô
  phỏng. Kiểm thử xác nhận nội dung đã đọc trùng với thứ được gửi.
- **Quyền đọc giữ như cũ:** đội trưởng không đọc được tin của người báo; người chưa đánh giá độc lập thấy mức đang che. Không có số
  điện thoại hay khóa liên lạc.
- **Khóa nút duyệt** khi chưa có nội dung, còn trường đang che, hoặc dữ liệu sự vụ đã đổi.
- **Cách chạy ca tin dân:** mọi mẫu trong repo đã duyệt, nên cần bản chép `data/` với mẫu `TIEP_NHAN` chưa duyệt; xem đầu
  `web/e2e/policy-preview.spec.ts`. Kênh SMS và Zalo trên trình duyệt dùng câu trả lời đã đổi kênh; nội dung từng kênh do pytest kiểm.
- **Chờ quyết định:** máy chủ chưa tự từ chối duyệt thẻ khi mức còn che với người duyệt; hiện chỉ giao diện chặn.

## Điểm cần biết, chưa đổi

- Hộ rời hàng rà soát ngay khi được gắn vào sự vụ, trước cả khi đội đánh dấu. Vì vậy câu "hàng rà soát không còn hộ đó" ở bước
  6 không tự nó chứng minh dấu của đội; bằng chứng là trạng thái `da_kiem_tra` trong sổ hộ.
- `web/playwright.config.ts` cố định cổng 3000. Lần này dùng một cấu hình tạm không commit, trỏ tới 3102.

## Bước cần thử tay

1. Rút cáp mạng hoặc tắt Wi-Fi, làm đủ sáu mục của bước 2 trong `specs/015-team-task-cards/quickstart.md`, rồi mới đánh dấu T031.
2. Mở trang Đội trên điện thoại thật: chọn đội, bấm nút, gõ ghi chú, đọc nhãn "mô phỏng".
3. Kênh nhắn tin thật của đội (T025) chưa thử với Telegram thật; cần ONLINE và được duyệt trước.

Bản sửa chờ người trong đội rà.
