# Hợp đồng điểm sẵn sàng mà lệnh khởi động dựa vào (F27)

F27 không thêm endpoint. `infra/offline/start.sh` và `reset.sh` chỉ ĐỌC hai điểm có sẵn dưới đây; đổi tên hay bỏ trường nào
phải sửa cả hai lệnh.

## `GET /health` (máy chủ, `backend/src/cuunan/api/main.py:90-108`)

| Trường | Kiểu | F27 dùng thế nào |
|---|---|---|
| `status` | `"ok"` | bắt buộc bằng `ok` |
| `mode` | `ONLINE` \| `DEGRADED` \| `OFFLINE` | gói đòi `OFFLINE` |
| `ledger_valid` | bool | bắt buộc `true`; `false` → dừng, nhắc chạy `reset.sh` |
| `ledger_entries` | int | in ra để biết phiên có sạch không (0 sau `reset.sh`) |
| `llm_provider` | chuỗi | in ra; khớp `CUUNAN_LLM_PROVIDER` của `demo.env` |
| `llm_cache_entries` | int | in ra; `0` khi gói không phải "chỉ quy tắc" → cảnh báo "bộ đệm trống, tin sẽ chạy trực tiếp và chậm" |
| `incidents`, `teams`, `flood_layer`, `now`, `version` | | chỉ in |

Healthcheck của ảnh api (`backend/Dockerfile:30-31`) cũng gọi điểm này; dịch vụ `web` chờ `service_healthy` của `api`
(`infra/docker-compose.yml:37-39`).

## `GET /basemap-status` (bàn trực, `web/src/app/basemap-status/route.ts:16-22`)

```json
{ "tiles": true, "labels": true }
```

| Trường | Nghĩa | F27 dùng thế nào |
|---|---|---|
| `tiles` | có `public/tiles/vn-dak-lak.pmtiles` | bắt buộc `true` (AC-F27-06) |
| `labels` | có `public/basemaps-assets/fonts/Noto Sans Regular/0-255.pbf` | bắt buộc `true` (AC-F27-06) |

Ngoài ra diễn tập gọi `GET /tiles/vn-dak-lak.pmtiles` với header `Range: bytes=0-15` và đòi mã 206 (research R5), để chắc máy chủ
standalone phục vụ được tệp gắn lúc chạy.
