# Hợp đồng: thao tác hiện trường dùng chung cho mọi bộ nối (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Ứng dụng web, ứng dụng nhỏ trong ứng dụng nhắn tin (bộ nối thay thế) và SMS đều tạo cùng một `FieldAction` (data-model.md mục 2)
và đi qua cùng dịch vụ đồng bộ `backend/src/cuunan/field/sync.py`. Bộ nối chỉ khác cách lấy danh tính và cách gửi; luật phân loại,
chống trùng và nhật ký là một.

## Giao diện bộ nối (`backend/src/cuunan/field/adapters/base.py`)

```python
class FieldChannel(Protocol):
    name: Literal["app", "miniapp", "sms"]
    simulated: bool                       # True: mọi màn hình liên quan ghi "mô phỏng"

    def to_actions(self, inbound: object) -> list[FieldAction]: ...   # dựng thao tác, chưa phân loại
    def identity(self, inbound: object) -> FieldIdentity: ...         # máy, thành viên, đội; hoặc số đã đăng ký với SMS
    def reply(self, identity: FieldIdentity, results: list[ActionResult]) -> None: ...  # xác nhận cho đội qua đúng kênh
```

Bộ nối thật và bộ giả lập của cùng kênh dùng chung lớp này; bộ giả lập đặt `simulated = True` và không gọi mạng.

## Bộ kiểm thử hợp đồng (`backend/tests/test_field_contract.py`)

Mỗi ca chạy với tham số `channel ∈ {app, miniapp_sim, sms_sim}`:

| Ca | Kỳ vọng |
|---|---|
| Thao tác hợp lệ | `outcome = applied`, một `FIELD:ACTION`, sự vụ đổi trạng thái đúng bảng của F15 |
| Gửi lại cùng thao tác | Kết quả cũ, không bản ghi mới |
| Đội không còn được giao, kết quả khác | `outcome = conflict`, một `FieldConflict` mở, sự vụ không đổi |
| Trùng kết quả đã có | `outcome = same_outcome`, một `EvidenceItem` loại `doi_hien_truong` |
| Danh tính không hợp lệ (chữ ký sai, máy thu hồi, đội chưa từng được giao sự vụ) | `outcome = rejected`, `FIELD:SECURITY`, không gì đổi |
| SMS từ số chưa đăng ký (chỉ kênh `sms_sim`) | Không dựng thao tác; tin được trả về cho cổng tiếp nhận như tin người dân |
| Bộ giả lập | Phản hồi cho đội mang nhãn mô phỏng (`[MO PHONG]` với SMS); không lời gọi mạng nào (kiểm bằng chặn ổ cắm trong kiểm thử) |

Bộ nối thật của ứng dụng nhỏ và của SMS thêm vào tham số khi F30 có tài khoản; không ca nào được sửa để bộ nối thật qua.
