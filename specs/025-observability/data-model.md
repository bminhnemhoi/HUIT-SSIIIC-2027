# Mô hình dữ liệu (Phase 1): F25 — Quan sát và truy vết

**Ngày**: 2026-12-10 | **Spec**: [spec.md](./spec.md) | **Nghiên cứu**: [research.md](./research.md)

F25 không thêm hợp đồng nghiệp vụ vào `backend/src/cuunan/domain/models.py`. Các cấu trúc dưới đây là siêu dữ liệu vận
hành, sống trong gói mới `backend/src/cuunan/obs/` (mới) và trong `data/reference/llm_pricing.json` (mới). Mọi cấu trúc có
kiểu (Pydantic v2 hoặc `dataclass(frozen=True)`) và có validator; không cấu trúc nào chứa dữ liệu cá nhân.

## 1. Cây vết

### 1.1 Luồng tiếp nhận (một vết cho một tin)

```text
Tiếp nhận tin                      gốc, mở trong CommandCenter.ingest
├── Trích xuất                     nút extract
│   ├── Tra bộ đệm                 có khi bộ đệm trúng; nhãn cached
│   └── Gọi mô hình                0, 1 hoặc 2 đoạn (nhỏ rồi lớn); nhãn live
├── Gộp                            nút fuse
├── Xếp mức                        nút triage
└── Phản hồi                       nút notify
```

### 1.2 Luồng duyệt và luồng điều động (một vết cho một lượt chạy của `thread_id`)

```text
Duyệt sự vụ                        gốc, thread `review:<incident_id>` (tên thread theo mã hiện có, `backend/src/cuunan/service/center.py:416`)
├── Hỏi người duyệt                nút ask; lần đầu dừng chờ người; lần sau là chạy lại sau điểm dừng
└── Áp quyết định                  nút apply

Điều động                          gốc, thread `dispatch:<mã ngẫu nhiên>` (`backend/src/cuunan/service/center.py:604`)
├── Đề xuất phương án              nút propose
├── Chờ người chỉ huy duyệt        nút await_approval (dừng chờ người, chạy lại)
└── Áp quyết định                  nút apply
```

Tên đoạn là tiếng Việt có dấu (hiến pháp nguyên tắc XII); mã nút giữ ở thuộc tính `cuunan.node`.

## 2. Danh sách thuộc tính cho phép (`ALLOWED_KEYS`)

Mọi khóa không có trong bảng bị bỏ khi ghi (FR-007). Giá trị chuỗi luôn qua bộ lọc ở mục 4.

| Khóa | Kiểu | Đoạn | Ví dụ (tổng hợp) | Ghi chú |
|---|---|---|---|---|
| `cuunan.node` | chuỗi | mọi đoạn bước | `extract` | mã nút ổn định của F03 |
| `cuunan.msg_id` | chuỗi | gốc tiếp nhận | `msg-7f3a…` | mã ngẫu nhiên, không suy ra người gửi |
| `cuunan.incident_id` | chuỗi | gốc, đoạn duyệt và điều động | `inc-19c2…` | |
| `cuunan.plan_id` | chuỗi | luồng điều động | `plan-…` | |
| `cuunan.channel` | enum `Channel` | gốc tiếp nhận | `zalo` | |
| `cuunan.mode` | `ONLINE` \| `DEGRADED` \| `OFFLINE` | mọi gốc | `OFFLINE` | đọc từ cấu hình hiện hành (F19) |
| `cuunan.source` | `live` \| `cached` \| `rules` | Trích xuất, Gọi mô hình, Tra bộ đệm | `cached` | `ResultSource` |
| `cuunan.is_new` | bool | gốc tiếp nhận | `false` | gộp vào sự vụ cũ thì `false` |
| `cuunan.state` | enum `IncidentState` | gốc, sau mỗi nút | `UNCONFIRMED` | chỉ đọc |
| `cuunan.priority` | enum `Priority` hoặc rỗng | gốc, Xếp mức | `P1` | chỉ đọc |
| `cuunan.abstained` | bool | Xếp mức | `false` | |
| `cuunan.ruleset_version` | chuỗi | Xếp mức | `rules-2026.12.09` | |
| `cuunan.location_resolution` | enum `LocationResolution` | Trích xuất | `thon_to` | thay cho tọa độ và địa chỉ |
| `cuunan.missing_count` | int ≥ 0 | Trích xuất | `1` | số trường thiếu, không ghi tên trường tự do |
| `cuunan.extraction_confidence` | float 0–1 | Trích xuất | `0.8` | |
| `cuunan.merged_reports` | int ≥ 1 | Gộp | `3` | |
| `cuunan.lock_wait_ms` | float ≥ 0 | gốc tiếp nhận | `12.5` | làm lộ lỗi giữ khóa của F03, F07 |
| `cuunan.scenario_time` | chuỗi ISO 8601 | mọi gốc | `2025-11-19T21:00:00+07:00` | giờ của đồng hồ hệ thống |
| `cuunan.paused_for_human` | bool | `ask`, `await_approval` | `true` | |
| `cuunan.rerun_after_pause` | bool | `ask`, `await_approval`, `apply` | `true` | |
| `cuunan.human_wait_s` | float ≥ 0 | lần chạy lại | `95.0` | |
| `cuunan.decider_role` | enum `Role` | `apply` | `chi_huy` | không ghi mã người dùng, lý do |
| `gen_ai.system` | chuỗi | Gọi mô hình | `ollama` | nhà cung cấp |
| `gen_ai.request.model` | chuỗi | Gọi mô hình | `gemma4:e4b` | |
| `gen_ai.usage.input_tokens` | int ≥ 0 | Gọi mô hình | `412` | chỉ khi đo được |
| `gen_ai.usage.output_tokens` | int ≥ 0 | Gọi mô hình | `96` | chỉ khi đo được |
| `gen_ai.usage.cost` | float ≥ 0 (USD) | Gọi mô hình, gốc | `0.0` | chỉ khi `cost_status` khác `chua_do` |
| `cuunan.cost_status` | `do_duoc` \| `mo_hinh_cuc_bo` \| `chua_do` \| `chua_du` | Gọi mô hình, gốc | `mo_hinh_cuc_bo` | `chua_du` chỉ ở gốc |
| `cuunan.calls_unmeasured` | int ≥ 0 | gốc | `0` | |
| `cuunan.price_as_of` | ngày ISO | Gọi mô hình | `2026-12-10` | ngày của bảng giá |
| `cuunan.escalated` | bool | Gọi mô hình | `true` | lên mô hình lớn |
| `cuunan.inner_retries` | `khong_do_duoc` | Gọi mô hình đám mây | `khong_do_duoc` | R5 |
| `error.type` | chuỗi | đoạn lỗi | `TimeoutException` | chỉ tên lớp, không thông điệp |

Không bao giờ ghi: `RawMessage.text`, `contact_ref`, `ExtractedRequest.location` (tọa độ, `address_text`), `LlmFields`,
`TriageDecision.rationale_vi`, `ReviewDecision.reason`, `PlanDecision.note`, mã người dùng, khóa truy cập.

## 3. Lần gọi mô hình và số token

```python
@dataclass(frozen=True, slots=True)
class LlmUsage:                     # backend/src/cuunan/obs/usage.py (mới)
    provider: str                   # "ollama" | "anthropic" | nhà cung cấp tương thích OpenAI (F07, GĐ1)
    model: str
    escalated: bool
    input_tokens: int | None        # None = chưa đo; validator: >= 0
    output_tokens: int | None
    duration_ms: float              # đồng hồ thật (time.perf_counter)
    cost_usd: float | None          # None khi cost_status == "chua_do"
    cost_status: Literal["do_duoc", "mo_hinh_cuc_bo", "chua_do"]
    price_as_of: date | None
    ok: bool                        # False khi lỗi; khi đó token và chi phí là None
```

Validator: token và chi phí không âm; `cost_status == "do_duoc"` thì `cost_usd` và `price_as_of` khác `None`;
`cost_status == "mo_hinh_cuc_bo"` thì `cost_usd == 0`.

## 4. Bộ lọc giá trị (`obs/scrub.py`, mới)

| Mẫu | Ví dụ khớp (tổng hợp) | Thay bằng |
|---|---|---|
| Di động: `(0|\+?84)` + `[35789]` + 8 chữ số, cho phép dấu cách, chấm, gạch giữa nhóm | `0900000123`, `0900 000 123`, `+84 900 000 125` | `[đã che]` |
| Máy bàn: `(0|\+?84)` + `2` + 9 chữ số, cho phép dấu phân cách | số máy bàn 11 chữ số đầu `02` | `[đã che]` |
| Dãy từ 9 chữ số liền trở lên | `123456789` | `[đã che]` |
| Email | `nguoibao@example.com` | `[đã che]` |
| Khóa liên hệ | chuỗi bắt đầu bằng `pii://` | `[đã che]` |

Bộ lọc chạy trên chuỗi; số nguyên và số thực không qua lọc (chúng là token, thời lượng, điểm).

## 5. Bảng giá (`data/reference/llm_pricing.json`, mới)

Lược đồ ở `contracts/llm-pricing.schema.json`. Mỗi mục: `provider`, `model`, `input_usd_per_mtok`, `output_usd_per_mtok`,
`as_of` (ngày), `source` (đường dẫn trang giá chính thức). Nhà cung cấp `ollama` không cần mục (luôn 0). Validator: giá
không âm; `as_of` không ở tương lai; không trùng cặp `provider` + `model`. Đổi bảng giá qua pull request có duyệt.

## 6. Trạng thái truy vết (điểm kiểm tra sức khỏe)

```python
class TracingStatus(BaseModel):     # backend/src/cuunan/obs/tracing.py (mới)
    state: Literal["tat", "dang_gui", "mat_ket_noi", "tu_choi_dich", "thieu_goi"]
    endpoint_kind: Literal["may_cuc_bo", "danh_sach_cho_phep", "khong_hop_le"] | None
    first_error_at: datetime | None
    dropped_spans: int = 0          # >= 0
    dropped_attrs: int = 0          # >= 0; khác 0 là lỗi lập trình (khóa ngoài danh sách)
```

`thieu_goi` = bật truy vết nhưng chưa cài nhóm phụ thuộc `obs`. Không có trường địa chỉ đầy đủ hay tiêu đề xác thực.

## 7. Bảng dùng mô hình của lượt chạy

Lược đồ ở `contracts/replay-llm-usage.schema.json`; thêm vào kết quả `cuunan-replay --json` dưới khóa `llm_usage`. Gom
từ các `LlmUsage` trong tiến trình (`obs/usage.py`), không đọc lại từ dịch vụ truy vết, nên có cả khi truy vết tắt.

## 8. Cấu hình (`backend/src/cuunan/config.py`)

| Biến môi trường | Kiểu | Mặc định | Ghi chú |
|---|---|---|---|
| `CUUNAN_TRACE_ENABLED` | bool | `false` | FR-010 |
| `CUUNAN_TRACE_ENDPOINT` | chuỗi | `http://127.0.0.1:3000/api/public/otel` | đường dẫn OTLP của dịch vụ tự cài đặt |
| `CUUNAN_TRACE_ALLOWED_HOSTS` | danh sách JSON | `[]` | thêm máy cần Vai A duyệt |
| `CUUNAN_TRACE_HEADERS` | bí mật | không đặt | chỉ trong `backend/.env`; không ghi nhật ký |
| `CUUNAN_LLM_PRICING_PATH` | đường dẫn | `data/reference/llm_pricing.json` | |

## 9. Chuyển trạng thái

F25 không chuyển trạng thái sự vụ. Trạng thái truy vết (mục 6) chuyển: `tat` → (`dang_gui` | `tu_choi_dich` |
`thieu_goi`) lúc khởi động; `dang_gui` ↔ `mat_ket_noi` theo kết quả gửi lô.
