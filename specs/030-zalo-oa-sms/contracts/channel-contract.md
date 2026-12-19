# Hợp đồng: bộ nối kênh thật và bộ kiểm thử hợp đồng chung (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Mở rộng hợp đồng `ChannelAdapter` của F05 (spec F05, `contracts/channel-adapter.md`) và `TemplateMessageAdapter` của F16, theo luật
kết nối kèm bản giả lập (`docs/tong-the/02-kien-truc.md` mục 8).

## Giao diện (`backend/src/cuunan/intake/channels/push.py`)

```python
class PushChannelAdapter(Protocol):
    name: Literal["zalo_oa", "sms_twoway"]
    simulated: bool                                   # True: mọi màn hình liên quan ghi "mô phỏng"

    def verify(self, headers: Mapping[str, str], raw_body: bytes) -> VerifyResult: ...   # ok | bad_signature | clock_skew
    def parse(self, raw_body: bytes) -> list[ChannelUpdate]: ...                          # theo bảng ánh xạ của F05
    def send(self, message: CitizenMessage) -> SendResult: ...                            # tin trong cửa sổ hoặc SMS

class LocationResolver(Protocol):                     # ứng dụng nhỏ
    simulated: bool
    def resolve(self, location_token: str) -> tuple[float, float] | None: ...

class TemplateMessageAdapter(Protocol):               # của F16; F30 cài bản thật cho mẫu ZBS
    def send_template(self, template_ref: str, slots: Mapping[str, str], contact_ref: str) -> SendResult: ...
```

`SendResult` có `outcome ∈ {sent, rate_limited, auth_failed, rejected, transient_error}`, `retry_after_s` (tùy chọn) và mã yêu cầu của
nhà cung cấp. Bản thật và bản giả lập của cùng kênh dùng chung lớp này.

## Bộ kiểm thử hợp đồng (`backend/tests/test_channel_contract.py`)

Tham số `adapter ∈ {zalo_oa_sim, sms_sim, miniapp_sim}`; khi có tài khoản thêm `zalo_oa_real`, `sms_real`, `miniapp_real` chạy với môi
trường thử của nhà cung cấp (đánh dấu `real`, không chạy trong CI thường).

### Nhận (`test_inbound_contract`)

| Ca | Kỳ vọng |
|---|---|
| Sự kiện văn bản hợp lệ | `verify = ok`; `parse` ra một `ChannelUpdate` có mã tin; `accept` tạo một tin gốc |
| Gửi lại cùng mã tin | Tin gốc thứ hai không được tạo |
| Chữ ký sai | `verify = bad_signature` |
| Mốc thời gian lệch 6 phút | `verify = clock_skew` |
| Vị trí, ảnh, tin thoại | Theo bảng ánh xạ của F05 |
| Loại sự kiện không biết | `parse` không ra cập nhật tạo tin |

### Gửi (`test_outbound_contract`)

| Ca | Kỳ vọng |
|---|---|
| Gửi một tin hợp lệ | `outcome = sent`, có mã yêu cầu |
| Nhà cung cấp quá giới hạn | `outcome = rate_limited`, có `retry_after_s` hoặc để trống |
| Khóa truy cập hết hạn | `outcome = auth_failed` |
| SMS có dấu hoặc dài hơn 160 ký tự | Bị từ chối trước khi gọi nhà cung cấp |
| Mẫu ZBS chưa duyệt | `outcome = rejected` |

### Bản giả lập (`test_simulators_no_network_and_labelled`)

Chặn mọi ổ cắm ra ngoài trong kiểm thử: bản giả lập không mở kết nối nào. Tin ra của bản giả lập có nhãn "mô phỏng" trong hộp thư đi;
SMS mang tiền tố `[MO PHONG]`.

## Báo cáo kiểm thử của bản thật

Chạy `uv run pytest -m real tests/test_channel_contract.py --channel <kênh> --report infra/channels/<kênh>-contract.json` khi có tài
khoản thử. Báo cáo ghi kênh, mã commit, ngày, danh sách ca và kết quả. Chuyển kênh sang `thật` chỉ được khi báo cáo đạt mọi ca và trùng
mã commit đang chạy (research.md R-11). Không ca nào được sửa để bản thật qua.
