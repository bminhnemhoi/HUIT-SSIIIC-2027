# backend: lõi xử lý `cuunan`

Python 3.12 · FastAPI · LangGraph 1.3 · Pydantic v2 · VROOM · vietnamadminunits

> Nguyên tắc: **AI đề xuất – con người quyết định – hệ thống chứng minh.** Hãy đọc `../AGENTS.md` trước khi sửa mã.

## Chạy nhanh

```bash
cd backend
uv sync                      # tạo .venv và cài phụ thuộc (gồm nhóm dev)
uv run pytest                # toàn bộ kiểm thử, không cần mạng hay LLM
uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11 --limit 20   # chạy pipeline trên kịch bản
uv run cuunan-api            # API tại http://127.0.0.1:8000, tài liệu tại /docs
```

Biến môi trường dùng tiền tố `CUUNAN_`. Mẫu đầy đủ có chú thích nằm ở `env.example`: sao chép thành `backend/.env` rồi sửa. Mặc định `CUUNAN_MODE=OFFLINE` và `CUUNAN_LLM_PROVIDER=none`: hệ thống chạy hoàn toàn bằng quy tắc, không gọi mạng. Muốn dùng LLM cục bộ: `CUUNAN_LLM_PROVIDER=ollama`, `CUUNAN_OLLAMA_MODEL=gemma4:e4b`.

## Bản đồ trực tuyến Goong (tùy chọn)

Mặc định tắt: gợi ý địa danh và tâm xã lấy từ danh bạ cục bộ, không gọi mạng. Muốn dùng Goong (REST API v2) để có thêm cấp thôn/xóm, thêm vào `backend/.env` (file này bị `.gitignore` loại trừ, **không commit khóa**):

```bash
CUUNAN_MODE=ONLINE
CUUNAN_GEO_PROVIDER=goong
CUUNAN_GOONG_API_KEY=<khóa REST lấy ở account.goong.io>
```

Rồi kiểm tra bằng `uv run cuunan-geo-check` (gọi thật 2 lượt, thêm `--matrix` thì 3 lượt; mã thoát 0 là khóa dùng được). Lệnh chỉ in "đã đặt (N ký tự)", không in khóa.

- Chỉ gọi trực tiếp khi `CUUNAN_MODE=ONLINE`, hoặc `DEGRADED` kèm `CUUNAN_GEO_LIVE_IN_DEGRADED=true`. Ở `OFFLINE`, hệ thống dùng danh bạ cục bộ và bộ đệm còn hạn (`backend/.state/geo_cache.json`, nhãn `cached`).
- Mỗi lượt gọi phải qua trần lượt/ngày (`CUUNAN_GEO_DAILY_LIMIT`, mặc định 800, dưới hạn mức 1000/ngày của khóa), bộ ngắt mạch và luật POL-007. Chỉ gửi tên thôn, xã, tỉnh. Không gửi nguyên văn tin, tên người hay SĐT. Tọa độ chỉ được gửi khi `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true`.
- Khóa này không mở được bản đồ nền Goong. Bản đồ nền vẫn dùng PMTiles cục bộ.

### Thời gian di chuyển thật cho đội đường bộ (tùy chọn)

Mặc định (`CUUNAN_ROUTING_PROVIDER=haversine`) bộ giải ước lượng thời gian bằng khoảng cách đường chim bay × 1,4 ÷ tốc độ (ca nô 12, đường bộ 20, đi bộ 3,5 km/h), chạy hoàn toàn cục bộ. Kế hoạch giữ nguyên như trước, kể cả chuỗi `closures_snapshot`.

Muốn đội **đường bộ** dùng thời gian đi ô tô của Goong Distance Matrix (ca nô và đi bộ vẫn dùng đường chim bay), cần bật cả ba biến sau, cùng với cấu hình Goong ở trên:

```bash
CUUNAN_ROUTING_PROVIDER=goong
CUUNAN_GEO_ALLOW_COORDS_ONLINE=true   # ma trận buộc phải gửi tọa độ sự vụ (làm tròn 4 chữ số, ~11 m)
CUUNAN_MODE=ONLINE
```

- Mỗi lượt gọi ma trận qua đủ các cổng: chế độ vận hành, trần lượt/ngày, bộ ngắt mạch và POL-007 (`has_coords=true`). Nếu chưa cho gửi tọa độ, POL-007 chặn và nhật ký ghi một dòng `POLICY:CHAN`.
- Lấy ma trận diễn ra **ngoài** khóa kho. Bộ giải chạy trong khóa và chỉ đọc kết quả đã lấy.
- Tài liệu Goong không công bố số điểm tối đa mỗi lượt, nên ma trận được chia khối 10 × 10. Mỗi lần đề xuất dùng tối đa 10 lượt gọi, và các lượt cách nhau ít nhất 0,25 giây vì Goong giới hạn khoảng 5 lượt/giây.
- Kết quả từng cặp điểm nằm trong bộ đệm `backend/.state/geo_cache.json`. Khóa đệm là mã băm, giá trị chỉ là số giây. Lần đề xuất sau chỉ hỏi những cặp còn thiếu.
- Gặp lỗi bất kỳ (chế độ, hết lượt, ngắt mạch, POL-007, Goong lỗi): cả nhóm đội đường bộ quay về đường chim bay và lý do được ghi lại. Riêng cặp điểm Goong báo không có đường (`NOT_FOUND`, `ZERO_RESULTS`) thì chỉ cặp đó dùng đường chim bay.
- `closures_snapshot` ghi nguồn của từng phương tiện, ví dụ `duong_bo: Goong car (live) · ca_no: ước lượng đường chim bay ×1,4 ở 12 km/h · chưa tính vùng ngập`. Dòng nhật ký `PLAN:DE_XUAT` có thêm mục `routing` gồm số lượt gọi, số cặp và các phương tiện phải quay về đường chim bay. Mục này không chứa tọa độ.
- Thời gian của Goong là thời gian đi trên đường bình thường. Chúng **chưa** tính đường ngập.

## Bản đồ mã

| Gói | Tầng | Vai trò |
|---|---|---|
| `domain/` | — | Từ vựng (`enums`), hợp đồng dữ liệu (`models`), máy trạng thái 16 trạng thái + bất biến I1–I7 (`state_machine`) |
| `nlp/` | L0 | Chuẩn hóa tiếng Việt: bỏ dấu để so khớp, teencode, tách SĐT sang kho PII |
| `geo/` | L0 | Địa chỉ cũ → mới (63 → 34 tỉnh) bằng `vietnamadminunits`, khoảng cách, đa giác ngập; Goong tùy chọn (`service.py`); ma trận thời gian di chuyển (`matrix.py`) |
| `extraction/` | L0 | Trích xuất có kiểu: bộ quy tắc (offline) và LLM (Ollama/Anthropic) có bộ đệm, nhãn `cached`/`live` |
| `fusion/` | L1 | Gộp trùng theo không gian–thời gian–văn bản–SĐT băm; sổ bằng chứng; điểm tin cậy C |
| `triage/` | L1 | Điểm khẩn cấp U, sàn P1 `R_TINH_MANG_*`, từ chối tự quyết khi bất định |
| `dispatch/` | L2 | VROOM (pyvroom), dự phòng greedy, trên ma trận từ `geo/matrix.py`; kế hoạch luôn ở trạng thái `DE_XUAT` |
| `policy/` | L3 | Policy-as-code: mọi `ProposedAction` sắp ra ngoài đều phải qua đây |
| `ledger/` | L5 | Nhật ký quyết định chuỗi băm chỉ ghi thêm |
| `reports/` | — | Sitrep tiếng Việt + CAP 1.2 XML |
| `graph/` | — | Supervisor = LangGraph `StateGraph` tất định với `interrupt()` trước điều động |
| `store/` | — | Repository (bộ nhớ) — giao diện để thay bằng Postgres/PostGIS (ADR-0005) |
| `replay/` | — | Trình phát lại thảm họa đọc `data/scenarios/*` |
| `api/` | — | FastAPI + SSE cho bàn điều hành |
