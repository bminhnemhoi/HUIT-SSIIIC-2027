# Nghiên cứu (Phase 0): F13 — Duyệt, sửa và ghi đè của con người

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Đối chiếu mã**: commit `f79e2cc` (đọc mã, không chạy bộ kiểm thử vì máy thiếu bộ nhớ)

Mỗi mục: câu hỏi, quyết định, lý do, phương án đã loại. Các câu hỏi cần trưởng nhóm chốt có giả định mặc định ở
spec mục "Giả định" và không chặn GĐ0.

## R1. Bác bỏ một sự vụ đã xếp mức bằng đường nào?

- **Quyết định**: dùng đường đã có. Người trực ghi kết quả gọi lại "sai thông tin" trên sự vụ `TRIAGED`
  (`backend/src/cuunan/service/center.py:561-562`), sự vụ chuyển `TRIAGED` → `REVIEW` với tác nhân là người đó,
  lần xếp lại sau đó mở luồng duyệt (`center.py:364-365`), rồi người duyệt bác bỏ kèm lý do.
- **Lý do**: không thêm lệnh, không thêm chuyển trạng thái, đúng thứ tự "gọi lại để kiểm chứng rồi mới bác bỏ".
  Tin trùng với một sự vụ khác thì gộp (GĐ1), không bác bỏ, để không mất tin.
- **Đã loại**: (a) lệnh mới "Đưa vào hàng duyệt" (khoảng 3,5h gồm điểm cuối, kiểm vai trò, nút): không cần cho kịch
  bản demo, để dành nếu thực tế cho thấy cần; (b) cho phép `TRIAGED` → `REJECTED`: đổi bảng chuyển của F01 và bỏ
  qua bước duyệt mà I6 dựa vào.

## R2. Kiểm lý do toàn khoảng trắng ở đâu?

- **Quyết định**: ở lớp dịch vụ (`CommandCenter.review` và `set_priority`), đặt SAU lời gọi cổng chính sách.
- **Lý do**: lý do "   " dài 3 ký tự nên qua lược đồ `PriorityIn` và `ReviewDecision` (`min_length=3`). Với hạ P1,
  POL-001 đã cắt khoảng trắng và trả 403 kèm "POL-001: Hạ mức P1 phải ghi lý do" (AC-F13-05 dựa vào mã luật này).
  Nếu chặn ở lược đồ, lệnh bị trả 422 không có mã luật. Đặt ở lớp dịch vụ còn bắt được lời gọi trực tiếp từ trình
  phát lại và kiểm thử. Cùng chỗ này chặn đổi sang đúng mức hiện tại qua `set_priority` (409); lệnh duyệt "giữ mức"
  vẫn đi qua `_check_priority_change` với mức hiện tại và không bị chặn.
- **Đã loại**: validator lược đồ (mất mã luật); sửa POL-005 để xét lý do (luật của F18, và bác bỏ không có lý do là
  lỗi nhập liệu chứ không phải vi phạm chính sách).

## R3. Lọc thao tác theo vai trò ở đâu?

- **Quyết định**: giao diện ẩn thẻ "Đổi mức" và "Duyệt" với vai ngoài `truc_xa`, `chi_huy`
  (`web/src/components/console/incident-actions.tsx`, đọc vai trò từ `web/src/lib/identity.ts`); máy chủ chặn bằng
  POL-001 và POL-005 sau khi F18 giới hạn vai trò. Thẻ "Gọi lại" và "Ghim vị trí" vẫn hiện cho đội trưởng (đội trưởng
  ở hiện trường có thể ghi kết quả liên lạc).
- **Lý do**: giao diện chỉ là tiện dụng; quyền thật nằm ở máy chủ. Không làm lại phần của F18.
- **Đã loại**: kiểm vai trò riêng trong `CommandCenter` (trùng với luật, hai nơi định nghĩa quyền sẽ lệch nhau).

## R4. Giữ mức của người khi có tin mới

- **Hiện trạng**: `_retriage` (`center.py:328-341`) giữ quyết định của người, trừ khi lần xếp lại cho P1 thì nâng lên
  P1 kèm ghi chú. Luật tính mạng xét trên mọi tin chưa báo an toàn (`backend/src/cuunan/triage/scoring.py:114-127`),
  nên với ca có dấu hiệu tính mạng từ tin đầu, mọi tin gộp sau đều nâng lại P1, kể cả khi người đã hạ có lý do.
- **Quyết định**: GĐ0 giữ nguyên (sai về phía an toàn, và hàm `_retriage` đang được F01 sửa để giữ sàn P1). GĐ1 chỉ
  nâng khi tập luật `R_TINH_MANG_*` của lần xếp lại có luật chưa có trong `rule_hits` của quyết định người. Không cần
  trường mới: nhánh giữ quyết định của người chỉ làm mới điểm, độ tin cậy, tiêu chí và bằng chứng, không làm mới
  `rule_hits`, nên `old.rule_hits` chính là tập luật lúc người quyết.
- **Đã loại**: không bao giờ nâng mức của người (bỏ sót ca xấu đi thật); luôn đưa vào hàng chờ duyệt (người trực bị
  ngập trong yêu cầu duyệt lại).

## R5. Che đề xuất của máy khi đánh giá độc lập (GĐ1)

- **Quyết định**: che ở mọi đường ra tới bàn trực cho ca thuộc tập "có thể là P1" chưa có mức độc lập của người đang
  xem: danh sách sự vụ, chi tiết (mức, điểm, độ tin cậy dạng số, lý do, danh sách luật đã kích hoạt), các bản ghi
  `TRIAGE` và `PRIORITY_OVERRIDE` trong nhật ký kèm chi tiết (`backend/src/cuunan/api/main.py:166-171`), sự kiện SSE,
  payload `interrupt()` của đồ thị duyệt (`backend/src/cuunan/graph/pipelines.py:78-85`). Vẫn hiện tin gốc đã che,
  vị trí, bằng chứng, nguy hiểm và nhóm dễ tổn thương đã trích. Hàng đợi đặt nhóm "Chờ bạn đánh giá" trên cùng, sắp
  theo thời gian chờ.
- **Tập "có thể là P1"** tính từ tín hiệu không phụ thuộc mức cuối: có luật `R_TINH_MANG_*` (kể cả từ tin chia sẻ
  lại), hoặc nguy hiểm thuộc mắc kẹt, sạt lở, cấp cứu y tế, hoặc mức là `CHO_NGUOI_DUYET`.
- **Không làm chậm điều động**: chế độ này chỉ đổi những gì bàn trực thấy; mức P1 của hệ thống vẫn đi vào đề xuất
  điều động cho người chỉ huy. Giới hạn đã biết: người trực mở màn hình điều động thì thấy mức; ghi ở báo cáo diễn tập.
- **Đã loại**: chỉ ẩn ở giao diện (dữ liệu vẫn tới trình duyệt, không chứng minh được với giám khảo); ẩn cho mọi ca
  (tốn thời gian người trực với ca P3 rõ ràng).

## R6. Tách và gộp mà không thêm trạng thái (GĐ1)

- **Quyết định**: thêm trường `merged_into` và `split_from` cho sự vụ. Gộp: chuyển tin sang sự vụ đích, mức đích
  không thấp hơn mức cao hơn của hai sự vụ, sự vụ nguồn giữ trạng thái nhưng mang `merged_into`; mọi chỗ đọc sự vụ mở
  (`_OPEN` ở `backend/src/cuunan/fusion/dedup.py:26`, danh sách sẵn sàng của `step_propose`, `tick`, hàng đợi) bỏ qua
  sự vụ có `merged_into`; tra mã phiếu nguồn trả trạng thái của sự vụ đích. Chỉ gộp khi sự vụ nguồn chưa có phương án
  điều động. Tách: sự vụ mới đi đường tạo sự vụ thường qua `transition()` với tác nhân là người, lý do "tách từ <mã
  phiếu>"; bước gộp trùng không ghép lại cặp có quan hệ tách.
- **Đã loại**: trạng thái mới `MERGED` (đổi máy trạng thái 16 trạng thái của F01 và mọi nơi dùng); đưa sự vụ nguồn
  sang `RESOLVED` (không có chuyển hợp lệ từ `TRIAGED`, và làm sai chỉ số "đã an toàn").

## R7. Phạm vi và cách cài nút dừng (GĐ1)

- **Quyết định** (giả định mặc định chờ Vai A chốt): công tắc `AutomationSwitch` trong kho. Khi dừng: (a) trích xuất
  chỉ dùng bộ quy tắc, không gọi LLM; (b) xếp mức tính luật tất định nhưng ghi quyết định là `CHO_NGUOI_DUYET` với
  lý do "tự động hóa đang dừng", giữ cờ luật tính mạng, đưa sự vụ vào hàng chờ duyệt (đây chính là hàng đợi thủ công
  có cấu trúc, sắp theo giờ đến); sự vụ đã có mức trước khi dừng giữ nguyên mức, tin mới gộp vào không xếp lại;
  (c) `step_propose` không sinh phương án. Tiếp nhận, che dữ liệu cá nhân, mẫu `TIEP_NHAN` vẫn chạy. Cảnh báo I4 đổi
  thành "dấu hiệu tính mạng chưa có người xếp mức quá T phút" cho ca có cờ tính mạng.
- **Bật lại**: chỉ `chi_huy`, có lý do; xếp lại các sự vụ đang chờ duyệt vì dừng; quyết định của người không bị
  ghi đè (nhánh giữ quyết định của người ở `_retriage` đã lo); ca hệ thống xếp được mức thì rời hàng chờ duyệt.
- **Đã loại**: dừng cả tiếp nhận (bỏ tin, trái nguyên tắc không bỏ tin); dừng theo từng mô-đun (khó giải thích trong
  4 phút demo, khó kiểm).

## R8. Độ chính xác nền cho màu độ tin cậy (GĐ1)

- **Quyết định**: máy chủ đọc tệp kết quả do bộ đánh giá F24 sinh trên tập giữ riêng (độ chính xác theo mức, ngày
  đo, cỡ mẫu, phiên bản quy tắc và mô hình). Không có tệp hoặc phiên bản lệch thì hiện "chưa đo". Tệp do
  `eval/base_accuracy.py` xuất từ lần đo một lần (`eval/PROTOCOL.md` mục 2.1): một con số gộp S2 và S4, là phần mức hệ
  thống tự xếp trùng với nhãn, kèm `notice_vi`. Nơi nào hiện số thì phải hiện cả câu `notice_vi`. Ba bậc màu theo
  độ tin cậy của sự vụ, ngưỡng đặt trong cấu hình và ghi [Mục tiêu] cho tới khi hiệu chỉnh trên tập giữ riêng.
- **Đã loại**: dùng số đo trên S1 (tập phát triển, sẽ thổi phồng độ chính xác; trái AG8).
