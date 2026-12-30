# Hợp đồng: API thẻ nhiệm vụ và thao tác đội

**Chủ spec**: Hiếu Yuto (theo #13 mục 10) | **Spec**: [../spec.md](../spec.md) | **Mô hình**: [../data-model.md](../data-model.md)

Danh tính: GĐ0 theo hai tiêu đề demo `X-Actor-Id`, `X-Actor-Role` (`backend/src/cuunan/api/deps.py:27-37`); GĐ1 theo phiên
đăng nhập và phạm vi đội của F26. Mọi điểm vào dưới đây có dòng trong bảng quyền của F26 (T033). Mọi thông báo lỗi là
tiếng Việt có dấu, câu ngắn, nêu việc cần làm (FR-009).

## 1. `POST /api/teams/{team_id}/status` (đã có; GĐ1 mở rộng)

Thân yêu cầu `TeamAction` (data-model.md mục 2).

| Mã | Khi nào | Thân trả về |
|---|---|---|
| 200 | hợp lệ | `incident_view(detail=True)` như hiện nay, thêm `arrived_at` |
| 200 | gửi lại cùng `client_action_id` cho cùng nút (từ 24/12/2026 không giới hạn 3 giây, giữ qua lần khởi động lại) | đã ghi; không thêm bản ghi. Đội còn việc: số liệu sự vụ lúc trả lời. Sự vụ đã ra khỏi phạm vi của đội: chỉ `incident_id`, `ticket_code`, `state` |
| 409 | `TEAM:BAO_MUON`: lệnh của đội đã bị rút (từ 24/12/2026) | sự vụ không đổi; lần bấm được giữ và báo bàn trực (`specs/001-domain-state-machine/contracts/http-state-surface.md` mục 6) |
| 403 | không phải đội trưởng của đúng đội và không phải `chi_huy` | `{"code": "TEAM:KHONG_DUNG_DOI", "message_vi": "Nhiệm vụ này đã giao cho đội khác. Liên hệ bàn trực nếu cần."}` |
| 403 | đội hỗ trợ bấm nút, kể cả khi khai mã đội chính trên đường dẫn: đội lấy từ tài khoản đăng nhập, lần khai sai đội ghi `AUTH:TU_CHOI` (từ 30/12/2026) | `{"code": "TEAM:DOI_HO_TRO", "message_vi": …}` |
| 409 | thao tác không hợp lệ với trạng thái sự vụ | `{"code": "TEAM:SAI_BUOC", "message_vi": …}` theo bảng dưới |
| 422 | `khong_tiep_can` thiếu ghi chú (GĐ1) | `{"code": "TEAM:THIEU_GHI_CHU", "message_vi": "Ghi ngắn lý do không tiếp cận được để bàn trực phân công lại."}` |

| Thao tác bấm sai lúc | `message_vi` |
|---|---|
| `da_toi`, `da_an_toan`, `khong_tiep_can` khi chưa `nhan` | "Bấm Nhận trước khi báo tiến độ." |
| `da_toi` khi đã có giờ tới | "Đã ghi giờ tới lúc {giờ:phút}." |
| bất kỳ khi sự vụ đã xong hoặc đã chuyển đội | "Nhiệm vụ này đã kết thúc hoặc đã chuyển đội khác." |

## 2. `GET /api/teams/{team_id}/cards` (mới, GĐ1)

Trả danh sách `TaskCard` có `status = hieu_luc` của đội, mới nhất trước; tham số `include_revoked=true` thêm thẻ đã thu
hồi trong 24 giờ [Mục tiêu] để đội cũ thấy thông báo thu hồi. Không thẻ nào chứa số điện thoại.

Quyền: đội trưởng của đúng đội; `truc_xa`, `chi_huy` xem mọi đội, trong xã của tài khoản. Đội khác: 403
`TEAM:KHONG_DUNG_DOI`, ghi `AUTH:TU_CHOI`. Đội không có trong danh sách: 404. Ở chế độ demo điểm đọc này không xét vai, như
`GET /api/incidents`.

Thẻ đã thu hồi trả cho đội trưởng chỉ còn mã phiếu, mức, lý do và giờ; vị trí, địa chỉ, số người, nhóm dễ tổn thương, loại
nguy hiểm và danh sách hộ để trống, vì đội không còn việc ở đó (FR-007). Bàn trực thấy thẻ đầy đủ.

## 3. `GET /api/cards/{card_id}/contact` (mới, GĐ1)

Trả `ContactReveal` (data-model.md mục 5) và ghi một bản ghi `CONTACT:XEM`.

| Mã | Khi nào |
|---|---|
| 200 | được phép và sự vụ có số gọi được; kèm `Cache-Control: no-store` |
| 401 | chưa có danh tính |
| 403 `CONTACT:CAN_DANG_NHAP` | đội trưởng ở chế độ demo: đội là do người gọi tự khai nên không trả số; ghi `AUTH:TU_CHOI` |
| 403 `CONTACT:SAI_DOI` | đội trưởng của đội khác, kể cả đội hỗ trợ; ghi `AUTH:TU_CHOI` |
| 403 `CONTACT:THE_THU_HOI` | đội cũ sau phân công lại, hoặc sự vụ không còn ở `ASSIGNED`, `EN_ROUTE`; ghi `AUTH:TU_CHOI` |
| 404 `CONTACT:KHONG_CO_SO` | sự vụ không có số: `message_vi` "Người báo không để lại số. Gọi bàn trực để được hỗ trợ." |
| 404 | không có thẻ này |

Hai giới hạn "đúng đội" và "đang làm" áp cho đội trưởng; `truc_xa`, `chi_huy` xem được trong phạm vi xã. `quan_tri` không xem
được. Sự vụ có nhiều người báo thì trả số của chính người gặp nạn trước, rồi tới tin mới nhất; `sender_kind` nói số đó của ai.

Trang hiện trường hiện nút "Xem số" khi đội trưởng đã đăng nhập; ở chế độ demo hiện "Gọi qua bàn trực" (T020).

## 4. `POST /api/cards/{card_id}/households/{household_id}/checked` (mới, GĐ1)

Thân: `{"note": str}` tùy chọn, tối đa 200 ký tự. Ghi trạng thái hộ qua dịch vụ sổ hộ của F38 (data-model.md mục 8).

| Mã | Khi nào |
|---|---|
| 200 | ghi xong; trả trạng thái hộ mới của F38 |
| 200 | hộ đã `da_kiem_tra` bởi chính thẻ này; không ghi thêm |
| 403 | người bấm không thuộc đội được giao; ghi `AUTH:TU_CHOI` |
| 404 | hộ không nằm trong `households` của thẻ |
| 409 | thẻ đã thu hồi: "Nhiệm vụ đã chuyển đội khác, không đánh dấu được." |

## 5. Cổng `TeamChannel` (GĐ1)

Chữ ký ở data-model.md mục 7. Yêu cầu:

1. `send_card` chỉ gọi sau khi thẻ `hieu_luc` đã lưu và bản ghi `CARD:TAO` đã ghi; thất bại thì đặt
   `channel_delivered = False`, không thử lại vô hạn (tối đa 3 lần cách nhau 30 giây [Mục tiêu]).
2. Nội dung gửi qua kênh: mã phiếu, mức ưu tiên, tọa độ, Plus Code, địa chỉ, số người, nhóm dễ tổn thương, nguy hiểm,
   phương tiện, đường dẫn tới thẻ. Không có số điện thoại, không có địa chỉ thô ngoài trường địa chỉ của thẻ. Tọa độ chỉ là tâm xã hay
   điểm của thôn thì có dòng "LƯU Ý" nói điều đó, kèm tên thôn tin nêu (FR-015).
3. Nút bấm trên kênh đi qua `CommandCenter.team_channel_reply(card_id, status, sender_ref, note)`: gọi đúng hàm thao tác
   đội ở mục 1 với danh tính ánh xạ từ `sender_ref`. Không ánh xạ được thì bỏ qua và ghi `AUTH:TU_CHOI`
   (`chi_tiet = chua_lien_ket`, mã người gửi đã băm có khóa). Nút trên tin của thẻ đã thu hồi bị từ chối, kể cả khi sự vụ
   vừa được giao lại cho đúng đội đó.
4. Bản mô phỏng là mặc định; giao diện hiện nhãn "mô phỏng" khi `channel_simulated = True`. Bản mô phỏng chỉ bật khi dữ
   liệu là tổng hợp (`CUUNAN_DATA_SYNTHETIC=true`): với tin thật, cờ "đã nhận" của nó sẽ báo sai cho bàn trực.
5. Thẻ đổi nội dung thì gửi lại phiên bản mới. Thẻ thu hồi thì gửi tin thu hồi nếu đội đã nhận ít nhất một phiên bản
   (`channel_version`), kể cả khi phiên bản mới nhất chưa tới.
6. Kênh được gọi ngoài khóa kho; kênh chậm hay hỏng không giữ bàn trực và không làm hỏng việc duyệt điều động. Sự kiện
   `card.upserted` mang `channel_delivered` và `channel_simulated`.
7. Kênh thật (T025) là một bot Telegram riêng, bật bằng `CUUNAN_TEAM_CHANNEL=telegram`. Máy chủ từ chối khởi động khi thiếu
   khóa bot, khi khóa trùng với bot nhận tin của người dân, hoặc khi chưa bật đăng nhập. Bot chỉ gọi ra ngoài ở ONLINE;
   ở DEGRADED cũng không gọi, chặt hơn dòng DEGRADED của spec (Vai A chọn có nới hay không).
8. Người nhận là các đội trưởng có `telegram_id` trong tài khoản F26 còn dùng được. Telegram nhận tin cho một người là
   `channel_delivered = True`; cờ này không có nghĩa là người đó đã đọc.
9. Dữ liệu tổng hợp thì tin mở đầu bằng "DIỄN TẬP: không phải tình hình thật".
10. "Không tiếp cận được": bot hỏi lý do, đội trưởng trả lời đúng câu hỏi đó thì thao tác mới được ghi. Chữ hay ảnh gửi ở
    chỗ khác không đổi gì, và bot nói rõ là bàn trực không đọc.
11. Mỗi lần bấm có lời báo lại: đã ghi, hay lý do bị từ chối. Người chưa liên kết không được trả lời.
