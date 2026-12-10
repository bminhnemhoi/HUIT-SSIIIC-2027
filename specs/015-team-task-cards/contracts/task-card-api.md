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
| 200 | chạm đúp (`client_action_id` trùng trong 3 giây) | kết quả lần trước; không thêm bản ghi |
| 403 | không phải đội trưởng của đúng đội và không phải `chi_huy` | `{"code": "TEAM:KHONG_DUNG_DOI", "message_vi": "Nhiệm vụ này đã giao cho đội khác. Liên hệ bàn trực nếu cần."}` |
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

Quyền: đội trưởng của đúng đội; `truc_xa`, `chi_huy` xem mọi đội. Đội khác: 403 `TEAM:KHONG_DUNG_DOI`.

## 3. `GET /api/cards/{card_id}/contact` (mới, GĐ1)

Trả `ContactReveal` (data-model.md mục 5) và ghi một bản ghi `CONTACT:XEM`.

| Mã | Khi nào |
|---|---|
| 200 | được phép và sự vụ có liên lạc |
| 403 | đội khác, đội cũ sau phân công lại, hoặc sự vụ không ở `ASSIGNED`, `EN_ROUTE`; ghi `AUTH:TU_CHOI` |
| 404 | sự vụ không có liên lạc: `message_vi` "Người báo không để lại số. Gọi bàn trực để được hỗ trợ." |

Ở GĐ0 điểm vào này không tồn tại; trang hiện trường ghi "Gọi qua bàn trực".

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
   phương tiện, đường dẫn tới thẻ. Không có số điện thoại, không có địa chỉ thô ngoài trường địa chỉ của thẻ.
3. `on_reply` gọi đúng hàm thao tác đội ở mục 1 với danh tính ánh xạ từ `sender_ref`; không ánh xạ được thì bỏ qua và ghi
   `AUTH:TU_CHOI`.
4. Bản mô phỏng là mặc định; giao diện hiện nhãn "mô phỏng" khi `channel_simulated = True`.
