# Hướng dẫn nhanh (Quickstart): kiểm chứng F05 ở chế độ OFFLINE

**Ngày**: 2026-12-10 | **Chủ spec**: Tiến (theo #2)

Mọi lệnh lấy từ `AGENTS.md` mục 8 (chỉ thu hẹp `pytest` về các tệp của F05). Không cần mạng, không cần mô hình ngôn ngữ:
mặc định `mode=OFFLINE`, `llm_provider=none`. Trên Windows đặt `PYTHONIOENCODING=utf-8` trước khi chạy lệnh in tiếng Việt.

## 1. Cài và chạy kiểm thử (trong `backend/`)

```bash
uv sync
uv run pytest -q tests/test_center_flow.py tests/test_api.py tests/policy/test_pol_002_citizen_template.py
uv run pytest -q                          # toàn bộ, gồm thanh an toàn trên S1 và bộ ca eval/
uv run ruff check --fix . && uv run ruff format .
uv run pyright src                        # phải 0 lỗi
```

Mong đợi sau khi xong các việc GĐ0 (T005–T012):

- `test_ack_says_not_a_rescue_confirmation`, `test_phone_field_goes_to_vault_only`, `test_repeated_update_creates_one_message`,
  `test_same_update_id_other_channel_is_new`, `test_replay_twice_is_not_deduplicated` (trong `tests/test_center_flow.py`) xanh.
- `test_ticket_p95_under_5s_offline`, `test_idempotency_header_returns_first_result` (trong `tests/test_api.py`) xanh.
- Kiểm thử đã có vẫn xanh: `test_raw_phone_never_stored_outside_vault`, `test_post_message_and_ticket`,
  `test_tick_raises_p1_alert_and_stale`, toàn bộ `tests/policy/`, `tests/test_replay.py::test_s1_scenario_safety_bar`.

## 2. Đo trước và sau (trong `backend/`)

Chạy API ở một cửa sổ (`uv run cuunan-api`), rồi ở cửa sổ khác:

```bash
# p95 thời gian trả mã phiếu của 20 lần gửi (tin tổng hợp)
uv run python - <<'EOF'
import statistics, time, httpx
t = []
for i in range(20):
    s = time.perf_counter()
    r = httpx.post("http://127.0.0.1:8000/api/messages",
                   json={"text": f"Kiem thu {i}: nuoc len toi mai, 3 nguoi o thon 2 xa Hoa Thinh"})
    t.append(time.perf_counter() - s)
    assert r.status_code == 201 and r.json()["ticket_code"]
print("p95 =", round(statistics.quantiles(t, n=20)[18], 3), "s")
EOF

# gửi cùng một tin hai lần với cùng khóa (trước T012 không có khóa: đếm số msg_id khác nhau)
uv run python - <<'EOF'
import httpx
h = {"Idempotency-Key": "kiem-thu-0001"}
a = httpx.post("http://127.0.0.1:8000/api/messages", json={"text": "Kiem thu lap: nuoc len toi mai"}, headers=h).json()
b = httpx.post("http://127.0.0.1:8000/api/messages", json={"text": "Kiem thu lap: nuoc len toi mai"}, headers=h).json()
print("so tin =", len({a["msg_id"], b["msg_id"]}))
EOF
```

Ghi ba số (p95, số tin, có câu "chưa phải xác nhận cứu hộ" hay không) vào bảng R-08 của `research.md`: dòng "Trước sửa GĐ0"
(T001) và "Sau sửa GĐ0" (T044). Mong đợi sau sửa: p95 ≤ 5 giây, số tin = 1, câu xác nhận "Có". Dừng API khi đo xong.

## 3. Thử tay form khi không có mạng ngoài (trong `web/`, cần API đang chạy)

```bash
pnpm install && pnpm dev                  # http://localhost:3000/gui-yeu-cau
CUUNAN_E2E_REQUIRE_BACKEND=1 pnpm test:e2e e2e/citizen-offline.spec.ts
```

Mong đợi: gửi một tin tổng hợp thì thấy mã phiếu 6 ký tự, câu "Đã ghi nhận, chưa phải xác nhận cứu hộ" và dòng tin tự
động; kiểm thử ghi nhận 0 yêu cầu ra ngoài máy. Dừng máy chủ dev khi xong.

## 4. GĐ1 (sau khi làm T013–T042)

```bash
uv run pytest -q tests/test_intake_queue.py tests/test_channel_bot.py tests/test_channel_sms.py
CUUNAN_REQUIRE_PG=1 uv run pytest -q tests/test_intake_queue_pg.py     # cần Postgres cục bộ
pnpm test:e2e e2e/citizen-form.spec.ts                                  # trong web/
```

Đo tải SC-004 và SC-005 theo T046, ghi vào bảng R-08.
