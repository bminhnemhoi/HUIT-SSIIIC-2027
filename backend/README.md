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

## Cấu hình Goong (tùy chọn)

Mặc định tắt. Khi tắt, gợi ý địa danh và tâm xã lấy từ danh bạ cục bộ, bộ giải điều động dùng đường chim bay, và không có lượt gọi mạng nào. Bật Goong (REST API V2) để có thêm:

- ứng viên vị trí cấp thôn/xóm, kèm tên đơn vị hành chính cũ và mới;
- gợi ý địa danh khi gõ;
- thời gian đi ô tô thật cho đội đường bộ.

Lý do chọn, giới hạn và các điểm pháp lý nằm ở [ADR-0009](../docs/adr/0009-cong-dich-vu-ban-do-goong-tuy-chon.md).

### Đặt khóa

Khóa cần dùng là **API Key** (khóa REST) tạo ở <https://account.goong.io>. Không cần Map Key: bản đồ nền vẫn là PMTiles cục bộ, và khóa REST không mở được bản đồ nền của Goong.

Mở `backend/.env` (chưa có thì tạo từ mẫu: `cp env.example .env`) rồi đặt hai biến. File tạo từ mẫu đã có dòng `CUUNAN_GEO_PROVIDER=none`: sửa dòng đó thành `goong`.

```bash
CUUNAN_GEO_PROVIDER=goong
CUUNAN_GOONG_API_KEY=<khóa REST của bạn>
```

Hai biến này đủ để chạy `uv run cuunan-geo-check`. Muốn hệ thống thật sự gọi Goong khi chạy API thì đặt thêm `CUUNAN_MODE=ONLINE` (xem mục "Khi nào hệ thống gọi Goong"). Khi demo 12/12, giữ `CUUNAN_MODE=OFFLINE`.

- `backend/.env` bị `.gitignore` loại trừ. **Không commit khóa.** Không dán khóa vào chat, issue hay ảnh chụp màn hình. gitleaks (pre-commit và CI, cấu hình ở `../.gitleaks.toml`) chặn commit có dáng khóa Goong.
- Cấu hình đọc file `.env` của thư mục đang chạy lệnh, nên hãy chạy lệnh trong `backend/`. Đặt bằng biến môi trường cũng được; biến môi trường được ưu tiên hơn `.env`.
- File `.env` lưu bằng Notepad hay PowerShell (có BOM) vẫn được đọc đúng.
- Khóa chỉ nằm ở backend. Trình duyệt không bao giờ thấy khóa vì giao diện gọi `/api/geo/*` của backend.

### Kiểm tra khóa

```bash
uv run cuunan-geo-check                              # 2 lượt gọi thật: gợi ý "hoa thinh tay hoa" và chi tiết kết quả đầu
uv run cuunan-geo-check --matrix                     # thêm 1 ma trận 1×1 giữa hai tâm xã công khai (3 lượt)
uv run cuunan-geo-check --query "my xuan hoa thinh"  # đổi truy vấn gợi ý
```

- Lệnh in ra: chế độ, nhà cung cấp, khóa ở dạng "đã đặt (N ký tự)", khi chạy hệ thống có gọi Goong không và vì sao, kết quả từng lượt, và số lượt khóa còn dùng được hôm nay (`X-RateLimit-Remaining`). Lệnh không bao giờ in khóa.
- Lệnh luôn gọi Goong, kể cả khi `CUUNAN_MODE=OFFLINE`, vì bạn chủ động chạy nó. Truy vấn vẫn đi qua POL-007. Các lượt này tính vào hạn mức của khóa.
- Mã thoát 0 nghĩa là khóa dùng được. Mã thoát 1 nghĩa là thiếu khóa, truy vấn bị chặn hoặc Goong báo lỗi. Với `API_KEY_INVALID`, `API_KEY_UNAUTHORIZED`, `RATE_LIMITED`, `TIMEOUT` và `NETWORK`, lệnh in kèm gợi ý cách sửa.

### Khi nào hệ thống gọi Goong

Phải đủ cả ba điều kiện: `CUUNAN_GEO_PROVIDER=goong`, đã đặt khóa, và `CUUNAN_MODE=ONLINE` (hoặc `DEGRADED` kèm `CUUNAN_GEO_LIVE_IN_DEGRADED=true`).

| Chế độ | Goong | Kết quả trả về |
|---|---|---|
| `OFFLINE` (mặc định) | Không gọi; máy khách Goong không được tạo | Danh bạ cục bộ và bộ đệm còn hạn (nhãn `cached`) |
| `DEGRADED` | Chỉ gọi khi `CUUNAN_GEO_LIVE_IN_DEGRADED=true` | Như `OFFLINE` nếu chưa bật |
| `ONLINE` | Gọi, sau các cổng bên dưới | Nhãn `local`, `cached` hoặc `live` |

**Demo 12/12 giữ `CUUNAN_MODE=OFFLINE`.** Trước buổi demo, mở `http://127.0.0.1:8000/api/geo/status` và kiểm tra `"active": false`.

Ở `ONLINE`, mỗi lượt gọi còn phải qua bộ ngắt mạch, trần lượt gọi trong ngày và luật POL-007 (`../docs/POLICY.md`). Không qua được thì hệ thống trả kết quả cục bộ và nói lý do. Lượt gọi không bao giờ diễn ra khi đang giữ khóa kho, nên không chặn tiếp nhận tin.

### Gửi gì ra ngoài

- **Ứng viên vị trí của sự vụ:** chỉ tên thôn/xóm (bắt từ tin hoặc ô địa chỉ người dân gõ), xã và tỉnh đã giải bằng danh bạ cục bộ, có thể thêm xã và huyện cũ. Không gửi nguyên văn tin, tên người hay số điện thoại. Tin không nêu tên thôn thì không gọi. Tối đa 4 lượt gọi cho mỗi lần lấy ứng viên.
- **Ô tìm địa chỉ của bàn trực:** chuỗi người trực gõ, từ 3 ký tự trở lên. POL-007 chặn chuỗi có số điện thoại, email hay cụm "danh xưng + Tên". Người trực chỉ nên gõ địa danh.
- **Tọa độ:** mặc định **không** gửi. Tọa độ người dân là dữ liệu cá nhân nhạy cảm (NĐ 356/2025/NĐ-CP Đ4 k1 đ.h). Chỉ đặt `CUUNAN_GEO_ALLOW_COORDS_ONLINE=true` khi đã có căn cứ xử lý; với dữ liệu thật, đó là hợp đồng xử lý dữ liệu với Goong. Khi bật, tọa độ được làm tròn 4 chữ số thập phân (khoảng 11 m) và dùng cho reverse geocode và ma trận thời gian.

Goong không tự sửa vị trí sự vụ. Người trực xem ứng viên (cờ `in_commune`, khoảng cách, bán kính bất định) rồi chọn; nhật ký ghi lại nguồn gốc.

### API

| Endpoint | Việc |
|---|---|
| `GET /api/geo/status` | Nhà cung cấp; `active` và lý do (`reason_vi`); lượt đã gọi hôm nay; hạn mức còn lại của khóa; số mục bộ đệm; bộ ngắt mạch; lỗi gần nhất; khóa ở dạng che |
| `GET /api/geo/suggest?q=&limit=&live=` | Gợi ý địa danh. Danh bạ cục bộ đứng trước (tên xã cũ và mới, gõ không dấu cũng được), sau đó là gợi ý Goong. Gợi ý Goong không có tọa độ. Mặc định `live=false`: chỉ danh bạ cục bộ, biểu mẫu người dân dùng cách này. `live=true` chỉ gọi Goong khi yêu cầu có `X-Actor-Id`/`X-Actor-Role`; thiếu thì trả gợi ý cục bộ kèm `note_vi`. Truy vấn bị POL-007 chặn (SĐT, tên người, tọa độ) không ghi nhật ký mà đếm ở `metrics.blocked_policy` |
| `GET /api/geo/place?ref=` | Tọa độ của một gợi ý: `local:<mã xã>` hoặc `goong:<place_id>`. Mã sai dạng trả 404 và không tốn lượt. Trả 503 `GEO_UNAVAILABLE` nếu cần gọi Goong mà đang không được gọi, hoặc yêu cầu thiếu danh tính người trực và mã chưa có trong bộ đệm |
| `POST /api/incidents/{id}/location-candidates` | Cần `X-Actor-Id`/`X-Actor-Role`. Ứng viên vị trí: tâm xã cục bộ, cộng thôn/xóm từ Goong hoặc bộ đệm. Mỗi lần gọi ghi một dòng `GEO:CANDIDATES` đứng tên người yêu cầu vào nhật ký, chỉ gồm băm truy vấn và số đếm |
| `POST /api/incidents/{id}/location` | Người trực đặt vị trí. `source` là `ghim` (kéo ghim) hoặc `goi_y_dia_chi` (chọn gợi ý, kèm `provider`, `label`, `place_ref`, `resolution`). Nguồn gốc được ghi vào nhật ký |
| `POST /api/messages` | Thêm trường tùy chọn `address` (tối đa 200 ký tự) cho địa chỉ người dân tự gõ. Trường này được che số điện thoại và dùng làm gợi ý giải vị trí cục bộ |
| `GET /health` | Khối `geo`: `provider`, `active`, `reason`, `quota_remaining`, `calls_today`, `cache_entries`. Không có khóa |

### Hạn mức

- Khóa của đội có hạn mức 1.000 lượt/ngày (`X-RateLimit-Limit`, đo ngày 10/12/2026). Trang giá của Goong ghi gói miễn phí 30.000 lượt/tháng, khoảng 5 lượt/giây. Vượt hạn mức thì Goong trả HTTP 429.
- Hệ thống tự đặt trần `CUUNAN_GEO_DAILY_LIMIT=800` lượt/ngày. Bộ đếm về 0 lúc 0 giờ giờ Việt Nam. Bộ đếm nằm trong bộ nhớ nên khởi động lại API thì đếm lại từ đầu, nhưng hệ thống vẫn dừng khi `X-RateLimit-Remaining` của Goong báo hết.
- `cuunan-geo-check` chạy ngoài API nên không tính vào trần 800, nhưng vẫn tính vào hạn mức 1.000 của khóa.
- Mỗi truy vấn gợi ý chưa có trong bộ đệm tốn 1 lượt. Mỗi lần lấy ứng viên vị trí tốn tối đa 4 lượt. Tập dượt nhiều lần dễ chạm trần, nên hãy theo dõi `calls_today` và `quota_remaining` ở `/api/geo/status`.
- Khi `X-RateLimit-*` của khóa báo đã dùng tới trần (dù bộ đếm riêng còn), hệ thống ngừng gọi nhưng cứ 15 phút cho một lượt thử lại để làm mới header, vì Goong không công bố giờ đặt lại hạn mức. Sang ngày mới (giờ Việt Nam), số hạn mức của khóa từ hôm qua bị xóa.
- Bộ ngắt mạch: sau 3 lỗi liên tiếp phía Goong (mất mạng, quá giờ, HTTP 5xx, dữ liệu hỏng) thì ngừng gọi 300 giây; khóa sai hoặc HTTP 429 thì ngừng ngay. Lỗi của riêng một yêu cầu (mã địa điểm lạ, HTTP 400/404) không tính. Trong lúc ngừng, hệ thống dùng danh bạ cục bộ và bộ đệm.
- Giá khi vượt gói miễn phí và các điểm điều khoản: xem ADR-0009.

### Bộ đệm

- File `backend/.state/geo_cache.json` (đổi bằng `CUUNAN_GEO_CACHE_PATH`), bị `.gitignore` loại trừ. Không commit file này, không chép vào `data/`.
- Khóa của mỗi mục là băm SHA-256 của loại truy vấn, nhà cung cấp và truy vấn đã chuẩn hóa, nên không chứa khóa API hay truy vấn thô. Giá trị là kết quả Goong (nhãn, tọa độ địa điểm), hoặc số giây với ma trận.
- Mục hết hạn sau `CUUNAN_GEO_CACHE_TTL_H=24` giờ; đặt `0` để tắt bộ đệm. Ở `OFFLINE`, mục còn hạn vẫn được dùng với nhãn `cached`.
- Muốn xóa bộ đệm: dừng API rồi xóa file.
- Điều khoản công khai của Goong không nói gì về lưu đệm. Không tải trước dữ liệu Goong hàng loạt cho demo OFFLINE khi Goong chưa đồng ý bằng văn bản (ADR-0009).

### Khi khóa bị lộ

1. Vào <https://account.goong.io>, thu hồi khóa cũ và tạo khóa mới. Chỉ thu hồi mới chắc chắn: xóa khóa khỏi git không đủ, vì khóa vẫn còn trong lịch sử và trong các bản sao.
2. Thay khóa trong `backend/.env`, khởi động lại API, rồi chạy `uv run cuunan-geo-check`.
3. Goong cho giới hạn khóa theo URL hoặc IP. Nên giới hạn theo IP của máy chạy backend.
4. Xem danh sách lượt gọi trong trang hóa đơn của Goong để tìm lượt gọi lạ.
5. Nếu khóa đã vào một commit, báo trưởng nhóm. Không tự viết lại lịch sử đã đẩy lên.

### Các biến cấu hình

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `CUUNAN_GEO_PROVIDER` | `none` | `goong` để bật |
| `CUUNAN_GOONG_API_KEY` | (trống) | Khóa REST; chỉ đặt trong `backend/.env` |
| `CUUNAN_GOONG_BASE_URL` | `https://rsapi.goong.io` | Chỉ đổi khi kiểm thử với máy chủ giả |
| `CUUNAN_GEO_TIMEOUT_S` | `3` | Thời gian chờ mỗi lượt gọi, tính bằng giây (tối đa 30) |
| `CUUNAN_GEO_DAILY_LIMIT` | `800` | Trần lượt gọi mỗi ngày của hệ thống |
| `CUUNAN_GEO_CACHE_TTL_H` | `24` | Hạn bộ đệm, tính bằng giờ; `0` là tắt |
| `CUUNAN_GEO_CACHE_PATH` | `backend/.state/geo_cache.json` | Vị trí file bộ đệm |
| `CUUNAN_GEO_LIVE_IN_DEGRADED` | `false` | Cho gọi trực tiếp ở chế độ `DEGRADED` |
| `CUUNAN_GEO_ALLOW_COORDS_ONLINE` | `false` | Cho gửi tọa độ người dân (reverse geocode, ma trận) |
| `CUUNAN_GEO_BREAKER_FAILS` | `3` | Số lỗi liên tiếp trước khi ngắt mạch |
| `CUUNAN_GEO_BREAKER_COOLDOWN_S` | `300` | Thời gian ngắt mạch, tính bằng giây |
| `CUUNAN_ROUTING_PROVIDER` | `haversine` | `goong` để đội đường bộ dùng ma trận Goong (xem mục sau) |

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
- Thời gian của Goong là thời gian đi trên đường bình thường. Chúng **chưa** tính đường ngập. Directions V2 của Goong cũng không có tham số tránh vùng, nên tuyến tránh ngập vẫn chờ Valhalla (F23, ADR-0004).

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
