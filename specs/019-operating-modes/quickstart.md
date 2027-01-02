# Quickstart: F19 — Chế độ vận hành ONLINE, DEGRADED, OFFLINE

Các lệnh chạy trong `backend/` (trừ khi ghi khác), ở chế độ OFFLINE, không cần mô hình đám mây.

## GĐ0 (trước 16:00 11/12)

### Bước 1 — S1 chạy hết khi chặn mạng (AC-F19-01, AC-F19-04, AC-F19-05)

```bash
uv run pytest -q tests/test_mode_offline_s1.py tests/test_mode_cloud_failure.py
```

Mong đợi: tất cả xanh; kiểm thử báo 0 lần thử kết nối ra ngoài loopback; mọi bản ghi EXTRACT có `source` thuộc `live`,
`cached`, `rules`.

### Bước 2 — Tin không dấu và tin chưa có trong bộ đệm (AC-F19-13, AC-F19-02)

```bash
uv run pytest -q tests/test_mode_unaccented.py
uv run pytest -q -s tests/test_mode_local_model.py   # chỉ có kết quả trên laptop demo có mô hình cục bộ
```

Mong đợi: tệp đầu xanh. Trên laptop demo, tệp sau in số giây trích xuất một tin với nhãn `live`; ghi số đo vào dòng
AC-F19-02 của mục Hiện trạng. Máy không có mô hình cục bộ thì tệp sau báo "bỏ qua".

### Bước 3 — Buổi diễn tập rút mạng

> Hiếu Ngô quyết 03/01/2027: bỏ buổi rút mạng trên laptop demo, theo đề nghị ở F12 T054. Số đo trên laptop demo vẫn là "chưa đo".

1. Rút cáp mạng hoặc tắt Wi-Fi của laptop demo.
2. `uv run cuunan-api`, rồi trong `web/`: `pnpm dev`; mở `http://localhost:3000`.
3. Thanh trạng thái hiện `OFFLINE`. Phát S1 từ màn Diễn tập; nhãn nguồn của mỗi sự vụ là `cached`, `live` hoặc `rules`.
4. Gửi một tin chưa có trong bộ đệm từ biểu mẫu; ghi thời gian tới khi sự vụ có nhãn `live`.
5. `curl -s http://127.0.0.1:8000/api/ledger/verify` trả chuỗi hợp lệ.

## GĐ1 (sau User Story 3 và 4)

### Bước 4 — Đổi chế độ bằng tay

```bash
curl -s -X POST http://127.0.0.1:8000/api/mode \
  -H "X-Actor-Id: cb-chihuy-01" -H "X-Actor-Role: chi_huy" -H "Content-Type: application/json" \
  -d '{"from_mode":"OFFLINE","to_mode":"DEGRADED","reason":"Chỉ còn 4G, thử dùng mô hình đám mây cho tin ngắn"}'
```

Mong đợi: 200; nhãn trên bàn trực đổi trong 2 giây; `/api/ledger` có đúng một bản ghi `MODE:DOI` mới.

### Bước 5 — Vai không được nâng

Lặp bước 4 với `X-Actor-Role: truc_xa` và `to_mode` là `ONLINE`. Mong đợi: 403, chế độ không đổi, có bản ghi
`POLICY:CHAN` của POL-013.

### Bước 6 — Hai lệnh cùng lúc

Gửi hai lệnh cùng `from_mode` gần như đồng thời. Mong đợi: một 200, một 409; nhật ký có một `MODE:DOI` và một
`MODE:XUNG_DOT`.

### Bước 7 — Mô phỏng mất mạng

Bật "mô phỏng mất mạng" ở màn Diễn tập khi đang ONLINE. Mong đợi: sau ba nhịp dò, chế độ về OFFLINE; thanh trạng thái
hiện lý do "tự phát hiện mất kết nối" và giờ đổi; giao diện ghi "mô phỏng". Tắt mô phỏng: bộ theo dõi vẫn dò
vì chính nó đã hạ chế độ; chế độ không tự nâng; sau khoảng ổn định mới hiện đề nghị nâng lại. Cuối cùng `/api/ledger/verify` vẫn hợp lệ.
