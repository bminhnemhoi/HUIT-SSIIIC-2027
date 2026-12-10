# Hợp đồng: SMS trạng thái của đội (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Bộ đọc ở `backend/src/cuunan/field/sms.py`. Tin SMS tới qua bộ nối SMS của F05 (kèm bản giả lập); bộ nối gọi bộ đọc này **trước**
khi đưa tin vào luồng tin kêu cứu. Tin không bắt đầu bằng `TT` đi tiếp vào cổng tiếp nhận như mọi tin.

## Cú pháp

```text
TT <mã phiếu> <số nút> [ghi chú]
```

- Không phân biệt hoa thường; bỏ dấu trước khi đọc; khoảng trắng thừa bỏ qua.
- `<mã phiếu>`: mã phiếu của F16 (bảng chữ cái mã phiếu của F16).
- `<số nút>`: 1 Nhận, 2 Đã tới, 3 Đã đưa ra an toàn, 4 Không tiếp cận được.
- `[ghi chú]`: tối đa 160 ký tự, che số điện thoại trước khi lưu.

## Xử lý

| Trường hợp | Kết quả | Trả lời qua SMS |
|---|---|---|
| Đúng cú pháp, số gửi đã đăng ký cho đội đang được giao sự vụ | Dựng `FieldAction` kênh `sms`, đi qua dịch vụ đồng bộ | "Đã ghi: <nút> cho <mã phiếu>" |
| Đúng cú pháp, số gửi đã đăng ký nhưng đội không còn được giao | Như bảng phân loại (xung đột hoặc trùng kết quả) | "Đã nhận, bàn trực sẽ xác nhận" |
| Sai cú pháp hoặc số nút ngoài 1–4 | Không đổi gì | Tin hướng dẫn cú pháp |
| Số gửi không đăng ký cho đội nào | Không đổi gì; `FIELD:SECURITY` với băm của số | Tin hướng dẫn chung, không nhắc tới sự vụ |
| Mã phiếu không tồn tại | Không đổi gì | Tin hướng dẫn cú pháp |

Mã thao tác của SMS = băm (mã tin của nhà cung cấp, số gửi), nên nhà cung cấp gửi lại không áp hai lần. Ở bản giả lập, mọi tin trả
lời mang tiền tố "[mô phỏng]".
