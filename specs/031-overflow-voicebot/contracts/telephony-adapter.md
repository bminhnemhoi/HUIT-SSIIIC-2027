# Hợp đồng: bộ nối tổng đài và bộ kiểm thử hợp đồng (GĐ2+)

**Chủ spec**: Tiến (theo #2) | **Spec**: [../spec.md](../spec.md)

Theo luật kết nối kèm bản giả lập (`docs/tong-the/02-kien-truc.md` mục 8). Bản thật và bản giả lập cài cùng giao diện và qua cùng
bộ kiểm thử.

## Giao diện (`backend/src/cuunan/voice/telephony.py`)

```python
class TelephonyAdapter(Protocol):
    name: Literal["tong_dai"]
    simulated: bool

    # lệnh
    def answer(self, call_id: str) -> None: ...
    def play(self, call_id: str, clips: Sequence[str]) -> None: ...            # mã đoạn âm thanh đã duyệt, phát nối nhau
    def stop_playback(self, call_id: str) -> None: ...
    def record_utterance(self, call_id: str, max_s: float, silence_ms: int) -> None: ...
    def collect_dtmf(self, call_id: str, max_digits: int, timeout_s: float) -> None: ...
    def enqueue_human(self, call_id: str, position: Literal["dau", "cuoi"]) -> None: ...
    def transfer_to_agent(self, call_id: str, extension: str) -> None: ...

    # sự kiện, đẩy vào VoiceRuntime.on_event
    # CallOffered(call_id, line_id, caller_number | None, free_agents, queue_len)
    # AgentState(line_id, extension, state: "ranh" | "ban" | "vang")
    # Utterance(call_id, audio: bytes, mime, duration_s)   # hết lời theo silence_ms hoặc max_s
    # Dtmf(call_id, digits)                                 # rỗng khi hết thời gian chờ
    # Hangup(call_id, by: "nguoi_goi" | "tong_dai")
    # TransferResult(call_id, ok: bool, extension)
```

Số người gọi chỉ đi vào kho liên lạc của F05 ngay khi nhận `CallOffered`; mọi chỗ khác dùng băm.

## Bộ kiểm thử hợp đồng (`backend/tests/test_telephony_contract.py`)

Tham số `adapter ∈ {tong_dai_sim}`; khi có tài khoản thêm `tong_dai_real` chạy trên đường dây thử của nhà cung cấp (đánh dấu `real`,
không chạy trong CI thường).

| Ca | Kỳ vọng |
|---|---|
| Cuộc gọi đến khi có máy lẻ rảnh | `CallOffered.free_agents ≥ 1`; sau `enqueue_human` cuộc gọi tới máy lẻ rảnh |
| `play` hai đoạn rồi `stop_playback` giữa chừng | Đoạn thứ hai không phát; thời gian từ lệnh dừng tới lúc im ≤ 2 giây `[Mục tiêu]` |
| `record_utterance` với người gọi im lặng | Một `Utterance` rỗng hoặc ngắn hơn 0,3 giây sau `max_s` |
| `collect_dtmf` bấm 1 | `Dtmf("1")` |
| `enqueue_human("dau")` khi đã có hai cuộc chờ | Cuộc này tới máy lẻ rảnh tiếp theo trước hai cuộc kia |
| `transfer_to_agent` tới máy lẻ đang bận | `TransferResult(ok=False)`; cuộc gọi không bị ngắt |
| Người gọi gác máy | `Hangup(by="nguoi_goi")`; lệnh sau cho cuộc gọi đó không ném lỗi |
| Mất kết nối giữa tổng đài và hệ thống | Tổng đài đưa cuộc gọi về hàng chờ người theo cấu hình mặc định |

### Bản giả lập (`test_simulator_no_network_and_labelled`)

Chặn mọi ổ cắm ra ngoài trong kiểm thử: bản giả lập không mở kết nối nào. Phiên do bản giả lập tạo có `simulated = True`; bảng giám
sát và hồ sơ ghi "mô phỏng".

## Bản giả lập (`backend/src/cuunan/voice/sim.py`)

- Hàng chờ và máy lẻ giả; số máy lẻ rảnh đặt qua `POST /api/voice/sim/agents` (chỉ khi kênh ở chế độ `sim`).
- Hai cách đưa lời vào: WebSocket từ trang `/goi-thu` (đoạn âm thanh từ micro, hoặc chữ kèm độ tin cậy giả), và kịch bản đọc từ
  `data/voice/sim_calls.jsonl` cho kiểm thử.
- Phát: gửi mã đoạn âm thanh và câu chữ tương ứng về trang `/goi-thu`; trang phát âm thanh nếu có, hiện chữ nếu không.

## Báo cáo kiểm thử của bản thật

`uv run pytest -m real tests/test_telephony_contract.py --channel tong_dai --report ../infra/channels/tong_dai-contract.json`. Bật bản
thật bằng cơ chế bật kênh có điều kiện của F30: chỉ khi báo cáo đạt mọi ca và trùng mã commit đang chạy.
