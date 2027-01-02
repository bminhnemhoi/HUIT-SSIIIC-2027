# Nghiên cứu (Research): F15 — Thẻ nhiệm vụ cho đội cứu hộ

**Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Ngày**: 2026-12-10

Mỗi mục ghi: quyết định, lý do, phương án đã cân nhắc. Số dòng mã theo commit `f79e2cc`.

## R1. Hai câu làm rõ và giả định mặc định

**Quyết định**: (1) "Đã tới" là mốc thời gian `arrived_at` trên sự vụ, ghi một lần ở `EN_ROUTE`, có bản ghi `TEAM:DA_TOI`,
không đổi trạng thái. (2) Ở GĐ0 không ai ngoài bàn trực thấy số; từ GĐ1 đội trưởng của đúng đội được giao xem được số ở
`ASSIGNED` và `EN_ROUTE`, mỗi lần xem một bản ghi `CONTACT:XEM`.

**Lý do**: Tiến chỉ định ở #2 làm plan ngay và sửa spec trong cùng PR; Minh chưa trả lời hai câu, nên đây là giả định mặc
định, đổi được bằng góp ý trên PR #8.

- Câu 1: F01 giữ 16 trạng thái và bảng chuyển đã có kiểm thử. F18 dùng `EN_ROUTE` làm mốc của POL-009; một trạng thái mới
  sau `EN_ROUTE` sẽ buộc F18 xét lại luật. Thời gian tiếp cận đo được từ `arrived_at` trừ thời điểm sang `EN_ROUTE`.
- Câu 2: ở GĐ0 danh tính là tự khai qua hai tiêu đề (F26), ai cũng chọn được vai đội trưởng của bất kỳ đội nào trên trang
  hiện trường (`web/src/components/console/field-view.tsx:25-30`). Hiện số lúc này là lộ số cho mọi người gọi được máy chủ.
  `PiiVault.reveal()` đã có (`backend/src/cuunan/nlp/normalize.py:124`), ghi chú ở dòng 111 dự kiến đúng cách này.

**Phương án đã cân nhắc**: thêm trạng thái `ARRIVED` (phương án B của câu 1), loại vì phải sửa F01, F18 và mọi chỗ dùng bảng
chuyển; chỉ nút "Gọi qua bàn trực" vĩnh viễn (phương án B của câu 2), loại vì đội ngoài hiện trường hay mất liên lạc với bàn
trực, và spec đã nêu số là trường của thẻ.

## R2. Thẻ là đối tượng riêng hay một góc nhìn của sự vụ

**Quyết định**: đối tượng riêng `TaskCard` có `card_id`, phiên bản, trạng thái hiệu lực hoặc đã thu hồi, lưu trong kho bộ
nhớ cạnh sự vụ.

**Lý do**: spec cần ba điều mà một góc nhìn không có: mỗi cặp sự vụ và đội tối đa một thẻ hiệu lực (FR-002), thu hồi thẻ của
đội cũ khi phân công lại (FR-007, trường hợp biên 2), và cho đội biết phần vừa đổi (FR-008), tức là phải so với bản đội đã
thấy. Kênh nhắn tin ở GĐ1 cũng cần một mã thẻ ổn định để câu trả lời bấm nút trỏ về.

**Phương án đã cân nhắc**: dựng thẻ mỗi lần đọc từ `incident_view` (`backend/src/cuunan/service/views.py:10`), loại vì không
giữ được phiên bản và trạng thái thu hồi; lưu thẻ vào nhật ký F02, loại vì nhật ký chỉ ghi quyết định, không phải nơi đọc
trạng thái.

## R3. Khóa chống lặp và chỗ sinh thẻ

**Quyết định**: sinh thẻ trong `apply_plan_decision` (`backend/src/cuunan/service/center.py:675-723`), ngay sau `_walk` sang
`ASSIGNED` (dòng 700), tức là sau `interrupt()` của đồ thị điều động và sau khi POL-004 cho phép. Khóa chống lặp là băm
SHA-256 của `plan_id`, `incident_id`, `team_id`. Đã có thẻ hiệu lực cùng khóa thì trả thẻ đó, không ghi bản ghi mới.

**Lý do**: đây là chỗ duy nhất `GIAO_NHIEM_VU` được phép, nên thẻ không thể sinh khi chưa duyệt hoặc bị chặn (I1, AG3).
Khóa từ ba mã giúp chạy lại bước áp dụng (tiếp tục đồ thị lần hai, phát lại kịch bản) không sinh thẻ thứ hai. Phân công
lại sang phương án khác có `plan_id` khác nên có khóa khác, đúng ý "thẻ mới chỉ sinh khi phương án mới được duyệt".

**Phương án đã cân nhắc**: sinh thẻ ở nút riêng của đồ thị điều động, loại vì F03 đang giữ đồ thị và việc tách nút không cần
cho F15; khóa theo cặp sự vụ và đội không kèm phương án, loại vì phân công lại cùng đội sau khi đội báo "không tiếp cận
được" sẽ trùng khóa với thẻ đã thu hồi.

## R4. Cập nhật thẻ và phần vừa đổi

**Quyết định**: khi `_emit(inc)` chạy cho sự vụ có thẻ hiệu lực, dựng lại thẻ và so với phiên bản trước theo danh sách
trường quan trọng (vị trí, Plus Code, số người, nhóm dễ tổn thương, nguy hiểm). Khác thì tăng `version`, ghi
`changed_fields` và một bản ghi `CARD:CAP_NHAT`. Thẻ thu hồi khi sự vụ rời đội (Không tiếp cận được, phân công lại, chỉ huy
hủy), ghi `CARD:THU_HOI` kèm lý do.

**Lý do**: `_emit` (`center.py:189`) đã chạy sau mọi thay đổi của sự vụ nên là điểm móc duy nhất; so theo danh sách trường cố
định tránh tăng phiên bản vì trường không liên quan như `last_update_at`.

**Phương án đã cân nhắc**: gửi toàn bộ thẻ mỗi lần sự vụ đổi, loại vì đội không biết phần nào mới (FR-008).

## R5. Phạm vi đội và xem số liên lạc

**Quyết định**: GĐ1 dùng phạm vi đội của bảng quyền F26 (F26-T003, F26-T010): danh tính đội trưởng mang `team_id` từ tài
khoản. Thao tác đội và xem số chỉ cho đội trưởng có `team_id` trùng `assigned_team_id` của sự vụ, hoặc `chi_huy`. Lần từ
chối ghi `AUTH:TU_CHOI` theo F26. Điểm vào xem số tra `PiiVault.reveal(contact_ref)`, trả số kèm thời điểm hết hiệu lực,
ghi `CONTACT:XEM` chỉ mang `card_id`, `report_id`, mã người (bản 10/12 ghi `contact_ref`; đổi 23/12/2026 theo F02).

**Lý do**: kiểm đội ở `center.py:734-739` chỉ so `team_id` trên đường dẫn với `assigned_team_id`, mà `team_id` do người gọi
tự gửi. Phải lấy đội từ danh tính mới chặn được đội B. Phạm vi đội đã là việc của F26, F15 không làm lại.

**Phương án đã cân nhắc**: thêm danh sách đội vào tiêu đề demo ở GĐ0, loại vì vẫn là tự khai và đổi mã demo sau đóng băng;
trả số trong thẻ, loại vì thẻ còn đi qua kênh nhắn tin ngoài và sự kiện thời gian thực.

## R6. Thời điểm gửi tin cho người dân

**Quyết định**: F15 không sửa mẫu hay luật. F18 thêm POL-009 (không hứa giờ đến trước `EN_ROUTE`) và bỏ khe giờ đến khỏi
`DA_GIAO_DOI` ở GĐ0 (F18-T021, F18-T023); F16 giữ nội dung mẫu. F15 khóa thời điểm gửi `DOI_DANG_DEN` (chỉ sau Nhận) bằng
T021 và ghi bằng chứng AC-F15-14 sau khi F18 gộp (T022).

**Lý do**: tránh hai gói cùng sửa `center.py:707` và `comms/templates.py:19` trước đóng băng mã. Mã hiện tại đã gửi
`DOI_DANG_DEN` đúng lúc (`center.py:743`), mọi tin kết thúc bằng dòng tin tự động (`comms/templates.py:40`).

**Phương án đã cân nhắc**: F15 tự bỏ khe `eta`, loại vì trùng việc với F18-T023.

## R7. Kênh nhắn tin cho đội ở GĐ1

**Quyết định**: cổng `TeamChannel` với hai cài đặt: bản mô phỏng (mặc định, ghi "mô phỏng" trên giao diện, theo luật A5 ở
#2) và bộ chuyển đổi kênh nhắn tin thật dùng bộ kết nối của F05, mặc định tắt, chỉ chạy ở ONLINE. Câu trả lời bấm nút từ
kênh đi qua cùng hàm thao tác đội, cùng kiểm phạm vi. Kênh hỏng thì thẻ có cờ `channel_delivered = False`, bàn trực thấy
"đội chưa nhận qua kênh nhắn tin".

**Lý do**: F05 chỉ đặc tả kênh vào từ người dân; chưa gói nào lo kênh ra cho đội. Cổng tách giúp kiểm thử không cần tài
khoản nhắn tin thật và giữ OFFLINE.

**Phương án đã cân nhắc**: gửi thẻ bằng tin nhắn văn bản tự do, loại vì không có nút và khó gắn câu trả lời về thẻ.

## R8. Dấu "đã kiểm tra" và sổ hộ của F38

**Quyết định**: F15 thêm điểm vào đánh dấu hộ từ thẻ; điểm vào gọi dịch vụ sổ hộ của F38 ghi sự kiện `HouseholdStatus` với
`state = da_kiem_tra`, `source = doi_danh_dau`, `actor_id`, `incident_id`. Hộ trên thẻ là các hộ F38 liên kết với sự vụ.
F15 không giữ bản sao trạng thái hộ.

**Lý do**: hợp đồng của F38 (PR #25, `data-model.md` mục 2.2) đã có trạng thái `da_kiem_tra` và nguồn `doi_danh_dau`;
`contracts/check-incident.md` của F38 nêu sự vụ kiểm tra đóng khi "đội đánh dấu đã kiểm tra". Tập "đã rõ" cho độ phủ có
`da_kiem_tra`, nên hộ đã đánh dấu tự rời hàng rà soát (AC-F15-18).

**Phương án đã cân nhắc**: ghi dấu lên sự vụ rồi để F38 đọc lại, loại vì tạo hai nguồn sự thật cho trạng thái hộ.

## R9. Story nào để GĐ1

**Quyết định**: User Story 1 (thẻ như đối tượng riêng) chuyển sang GĐ1. User Story 2, 3, 4 giữ GĐ0 cho phần khóa hành vi đã
có; phần mới của chúng ("Đã tới", xem số, phạm vi đội) là GĐ1. User Story 5, 6 vốn là GĐ1.

**Lý do**: đóng băng mã 16:00 11/12; README của bộ spec mục 4.1 đã kín việc trước giờ đó. Ở 12/12 trang hiện trường đọc
thẳng dữ liệu sự vụ và ba nút đã chạy, đủ cho lát cắt dọc của demo. Phạm vi đội và xem số cần đăng nhập của F26, vốn ở GĐ1.

**Phương án đã cân nhắc**: dựng thẻ tối thiểu trước 12/12, loại vì thêm mã mới vào luồng duyệt ngay trước đóng băng.
