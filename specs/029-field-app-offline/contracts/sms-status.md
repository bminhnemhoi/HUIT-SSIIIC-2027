# Hợp đồng: SMS trạng thái của đội (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Bộ đọc ở `backend/src/cuunan/field/sms.py`. Tin SMS tới qua bộ nối SMS của F05 (`backend/src/cuunan/intake/channels/sms.py`,
bản giả lập `fake_sms.py`, spec F05 PR #23); bộ nối gọi bộ đọc này **trước** khi đưa tin vào luồng tin kêu cứu.

**Luật an toàn**: bộ đọc chỉ giữ lại tin từ **số đã đăng ký cho một đội**. Tin từ số chưa đăng ký luôn đi tiếp vào cổng tiếp nhận
như mọi tin của người dân, kể cả khi bắt đầu bằng `TT`: một tin kêu cứu tình cờ mở đầu bằng "TT" không bao giờ bị nuốt. Tin từ số
đã đăng ký mà không bắt đầu bằng `TT` cũng đi tiếp vào cổng tiếp nhận.

## Cú pháp

```text
TT <mã phiếu> <số nút> [ghi chú]
```

- Không phân biệt hoa thường; bỏ dấu trước khi đọc; khoảng trắng thừa bỏ qua.
- `<mã phiếu>`: mã phiếu của F16 (bảng chữ cái mã phiếu của F16).
- `<số nút>`: 1 Nhận, 2 Đã tới, 3 Đã đưa ra an toàn, 4 Không tiếp cận được.
- `[ghi chú]`: tối đa 160 ký tự, che số điện thoại trước khi lưu.

## Tin trả lời

Theo luật SMS của F05 (AC-F05-14): tin gửi đi là văn bản **không dấu**, tối đa 160 ký tự; `FakeSmsGateway` từ chối tin sai luật này.
Mọi tin trả lời dùng một trong ba mẫu cố định dưới đây và đi qua luật chính sách của hành động `GUI_TIN_DOI` (T068) trước khi vào
hộp thư đi. Ở bản giả lập, tin mang tiền tố `[MO PHONG]`; dòng thời gian sự vụ trên bàn trực ghi "mô phỏng" có dấu.

| Mã mẫu | Nội dung gửi đi |
|---|---|
| `TT_DA_GHI` | `DA GHI: <ten nut> - <ma phieu>` |
| `TT_CHO_XAC_NHAN` | `DA NHAN, BAN TRUC SE XAC NHAN - <ma phieu>` |
| `TT_HUONG_DAN` | `SAI CU PHAP. GUI: TT <ma phieu> <so nut>. 1 NHAN, 2 DA TOI, 3 DA AN TOAN, 4 KHONG TIEP CAN` |

## Xử lý

| Trường hợp | Kết quả | Mẫu trả lời |
|---|---|---|
| Đúng cú pháp, số gửi đã đăng ký cho đội đang được giao sự vụ | Dựng `FieldAction` kênh `sms`, đi qua dịch vụ đồng bộ | `TT_DA_GHI` |
| Đúng cú pháp, số gửi đã đăng ký nhưng đội không còn được giao | Như bảng phân loại (xung đột hoặc trùng kết quả) | `TT_CHO_XAC_NHAN` |
| Sai cú pháp hoặc số nút ngoài 1–4, từ số đã đăng ký | Không đổi gì | `TT_HUONG_DAN` |
| Đúng cú pháp, số gửi đã đăng ký cho một đội chưa từng được giao sự vụ đó | Không đổi gì; `FIELD:SECURITY` với băm của số | `TT_HUONG_DAN` (không nhắc tới sự vụ) |
| Mã phiếu không tồn tại, từ số đã đăng ký | Không đổi gì | `TT_HUONG_DAN` |
| Số gửi chưa đăng ký cho đội nào, bất kể nội dung | Không dựng thao tác, trạng thái sự vụ không đổi; tin đi tiếp vào cổng tiếp nhận của F05 như tin người dân; nếu tin đúng cú pháp và trỏ tới mã phiếu có thật thì ghi thêm `FIELD:SECURITY` với băm của số | Không có tin trả lời của F29; người gửi nhận biên nhận của F05 cho chính tin của mình, không có thông tin nào về sự vụ mang mã phiếu đó |

Mã thao tác của SMS = băm (mã tin của nhà cung cấp, số gửi), nên nhà cung cấp gửi lại không áp hai lần.
