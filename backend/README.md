# backend: lõi xử lý `cuunan`

Python 3.12 · FastAPI · LangGraph 1.3 · Pydantic v2 · VROOM · vietnamadminunits

> Nguyên tắc: **AI đề xuất – con người quyết định – hệ thống chứng minh.** Hãy đọc `../AGENTS.md` trước khi sửa mã.

## Chạy nhanh

```bash
cd backend
uv sync                      # tạo .venv và cài phụ thuộc (gồm nhóm dev)
uv run pytest                # toàn bộ kiểm thử, không cần mạng hay LLM; báo lỗi nếu có kết nối ra ngoài máy
uv run cuunan-replay --scenario S1-dong-dak-lak-2025-11 --limit 20   # chạy pipeline trên kịch bản
uv run cuunan-api            # API tại http://127.0.0.1:8000, tài liệu tại /docs
```

Biến môi trường dùng tiền tố `CUUNAN_`. Mẫu đầy đủ có chú thích nằm ở `env.example`: sao chép thành `backend/.env` rồi sửa. Mặc định `CUUNAN_MODE=OFFLINE` và `CUUNAN_LLM_PROVIDER=none`: hệ thống chạy hoàn toàn bằng quy tắc, không gọi mạng. Muốn dùng LLM cục bộ: `CUUNAN_LLM_PROVIDER=ollama`, `CUUNAN_OLLAMA_MODEL=gemma4:e4b`. Muốn dùng API tương thích OpenAI (đám mây, chỉ ở `CUUNAN_MODE=ONLINE`): `CUUNAN_LLM_PROVIDER=openai`, đặt `CUUNAN_OPENAI_API_KEY` và `CUUNAN_OPENAI_MODEL_SMALL` trong `backend/.env`.

## OFFLINE: không kết nối nào ra ngoài máy

Với `CUUNAN_MODE=OFFLINE` và `CUUNAN_LLM_PROVIDER=none`, backend không mở kết nối nào ra ngoài máy, kể cả khi máy
đang có mạng (bất biến 6 và 7). Mọi đường có thể ra mạng trong `src/cuunan` và trong phụ thuộc đã được rà:

| Đường ra mạng | Ở đâu | Khi nào được đi |
|---|---|---|
| Geocoder ArcGIS (geopy → `geocode.arcgis.com`) mà `vietnamadminunits` gọi khi xã cũ bị chia cho nhiều đơn vị mới và địa chỉ có phần đứng trước tên xã | `geo/admin.py`, `disable_online_geocoder()` | Không bao giờ, ở mọi chế độ. Móc geocode của thư viện bị thay bằng hàm trả `None` khi nạp module, nên thư viện dùng đơn vị mới mặc định |
| Ollama (`httpx.post` tới `/api/chat`) | `extraction/llm.py`, `OllamaClient.extract` | Chỉ khi `CUUNAN_LLM_PROVIDER=ollama`. OFFLINE chỉ gọi máy chủ trên chính máy này (`localhost`, IP loopback, `host.docker.internal`, dịch vụ `ollama` của compose) với mô hình không mang nhãn `cloud` |
| Anthropic (SDK, gói tùy chọn `--extra cloud`) | `extraction/llm.py`, `AnthropicClient` | Chỉ khi `CUUNAN_LLM_PROVIDER=anthropic` và không ở OFFLINE; phải qua POL-003 |
| API tương thích OpenAI (`httpx.post` tới `{CUUNAN_OPENAI_BASE_URL}/chat/completions`) | `extraction/llm.py`, `OpenAICompatibleClient` | Chỉ khi `CUUNAN_LLM_PROVIDER=openai` và không ở OFFLINE; phải qua POL-003. Luôn coi là đám mây, kể cả khi `base_url` trỏ về máy này. Máy khác phải dùng `https`; URL có khóa, tên đăng nhập hay truy vấn bị từ chối. Tối đa ba lượt cho một lời gọi |
| Vết chạy LangSmith của LangGraph (bật bằng biến môi trường `LANGSMITH_TRACING=true`) | `graph/pipelines.py`, `disable_remote_tracing()` | `CommandCenter` tắt ở OFFLINE, bất kể biến môi trường, và xóa hai biến của vết chạy v1 đã bỏ (`LANGCHAIN_TRACING`, `LANGCHAIN_HANDLER`): còn chúng thì langchain-core báo lỗi ở mọi lần chạy đồ thị. Dự án không dùng LangSmith |

`cuunan-api` chỉ **lắng nghe** (mặc định `127.0.0.1:8000`), không gọi ra ngoài.

Cách kiểm: `tests/conftest.py` cài bộ chặn `tests/netguard.py` cho cả tiến trình pytest. Bộ chặn có ba lớp: thay hàm
`socket.getaddrinfo`, `socket.create_connection`, `socket.socket.connect` và `connect_ex`; móc kiểm toán của Python
(PEP 578) cho các sự kiện `socket.getaddrinfo`, `gethostbyname`, `gethostbyaddr`, `getnameinfo`, `connect`, `sendto`,
`sendmsg`, bắt cả lời gọi thẳng vào module C `_socket`; và trên Windows, `IocpProactor.connect` và `sendto` của
asyncio (vòng lặp Proactor nối bằng `ConnectEx`, không qua hai lớp kia). Lần thử tới địa chỉ ngoài máy bị ghi lại và
ném lỗi trước khi gói tin rời máy; loopback vẫn đi. Kiểm thử nào có một lần thử như vậy thì báo lỗi, kể cả khi thư viện
nuốt lỗi mạng. Lần thử của luồng nền giữa hai kiểm thử làm kiểm thử kế tiếp báo lỗi, sau kiểm thử cuối thì cả phiên
thất bại; lúc tiến trình thoát thì vẫn bị chặn và được in ra stderr. Bộ chặn không thấy mã C của thư viện tự mở
socket mà không qua module `socket` của Python; đường OFFLINE không có phụ thuộc nào như vậy. `tests/test_offline_network.py` kiểm riêng bốn đường: giải địa chỉ xã cũ bị chia, phát lại toàn bộ S1 OFFLINE
trong tiến trình, gửi tin qua cổng người dân bằng `TestClient`, và tắt vết LangSmith. Vì vậy `uv run pytest` vừa
không cần mạng vừa chứng minh pipeline không gọi mạng khi máy có mạng.

## Diễn tập và demo

- **Luồng sự kiện SSE** (`GET /api/events?since=N`, hợp đồng C1). Mỗi lần nối, sự kiện đầu là `stream.hello`
  (không có id) với `{"boot_id", "last_seq"}`; `GET /health` cũng trả `boot_id`. Nếu `N` không thuộc thế hệ dữ liệu
  hiện tại thì backend gửi `stream.reset` (cùng dữ liệu, không có id) rồi phát lại từ 0. Các trường hợp: backend đã
  khởi động lại (`N` lớn hơn seq mới nhất), dữ liệu demo vừa được làm mới, sự kiện sau `N` đã rơi khỏi bộ đệm 5000
  sự kiện, hoặc tham số tùy chọn `boot_id` khác thế hệ hiện tại. Luồng đang mở cũng nhận `stream.reset` khi làm mới.
- **Cảnh báo** (sự kiện SSE `alert`). Mọi cảnh báo có `kind`, `incident_id` và `message_vi` (tiếng Việt, hiện
  thẳng cho người trực được), và được ghi nhật ký `ALERT:<kind>`. `P1_QUA_HAN`: P1 quá T phút chưa có đội (I4).
  `P1_KHONG_DU_DOI` (thêm `plan_id`, `unassigned_reason`; `message_vi` kết thúc bằng nhãn lý do): phương án không có đội
  cho một P1; sự vụ ở lại hàng chờ. `P1_CHO_DUYET` (thêm
  `plan_id`, `team_id`): P1 đang chờ người trực xem lại (ở `REVIEW`, ví dụ sau cuộc gọi lại báo thông tin sai); đội
  solver chọn cho nó được giữ và không nhận thêm điểm nào, phương án ghi sự vụ trong `held_for_review`; sự vụ khác được
  xếp lại trên các đội còn lại, không còn đội thì vào `unassigned` (P1 thì có `P1_KHONG_DU_DOI`); xem lại xong thì đề
  xuất lại. Tin mới làm
  mức tính lại thấp hơn P1 không đưa sự vụ sang `REVIEW`: sự vụ giữ P1, giữ trạng thái và vẫn được đề xuất điều động;
  POL-001 ghi lần chặn đề nghị hạ mức của hệ thống.
- **Trạng thái phương án điều động** (`DispatchPlan.status`, hợp đồng C7). `DE_XUAT`: có ít nhất một lệnh, chờ
  người chỉ huy duyệt (`POST /api/dispatch/{plan_id}/decision`). `DA_DUYET`: chỉ huy duyệt ít nhất một lệnh.
  `TU_CHOI`: chỉ huy không duyệt lệnh nào. `KHONG_CO_LENH`: solver không giao được lệnh nào (không còn đội sẵn sàng
  phù hợp, hoặc không có sự vụ nào để điều); là trạng thái kết thúc, không có người duyệt, duyệt nó thì nhận 409.
  Nhật ký vẫn ghi `PLAN:DE_XUAT` kèm `unassigned` như mọi lần đề xuất, P1 chưa có đội vẫn có `P1_KHONG_DU_DOI`, và
  sự vụ ở lại hàng chờ cho lần đề xuất sau.
- **Sự vụ chưa có đội và số người** (F14, trường thêm vào, không đổi trường cũ). `DispatchPlan.unassigned_reasons` cho
  mỗi sự vụ trong `unassigned` đúng một lý do: `THIEU_DOI` ("thiếu đội"), `NGOAI_DIA_BAN` ("ngoài địa bàn, cần kiểm lại
  vị trí"), `NGOAI_TAM_VOI` ("ngoài tầm với của đội xã": không đội nào có căn cứ trong `CUUNAN_DISPATCH_MAX_KM`, mặc
  định 80 km [Mục tiêu], đường chim bay). Bộ giải không bao giờ giao đội ngoài tầm với. Mỗi lệnh (`Assignment`) ghi
  `people_total` (số người thật, `null` khi chưa biết) và `capacity_warning` khi số đó vượt sức chứa của đội, ví dụ
  "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20". `PLAN:DE_XUAT` ghi cả `unassigned_reasons`.
- **Làm mới dữ liệu demo** (`POST /api/demo/reset`, hợp đồng C4). Cần header `X-Actor-Id` và `X-Actor-Role`, vai
  trò `chi_huy` hoặc `quan_tri`, và dữ liệu ở trạng thái diễn tập (POL-011; người khác nhận 403, kể cả khi đang phát lại).
  Trả 409 khi đang phát lại. Lệnh này xóa sự vụ, tin, kế hoạch, hộp thư đi và kho PII, nạp lại đội và trả đồng hồ về giờ thật.
  Nhật ký không bị xóa: dòng `DEMO_RESET` khép chuỗi, chuỗi được cất vào `.state/ledger-archive/`, chuỗi mới mở
  bằng `LEDGER:CHUOI_MOI` ghi băm cuối của chuỗi cũ. Trả `{"ok": true, "boot_id": "..."}`. Không cất được tệp
  nhật ký (ví dụ tệp đang bị chương trình khác mở) thì trả 409 với lời nhắn tiếng Việt, không có gì thay đổi, và
  nhật ký ghi `DEMO_RESET:THAT_BAI`.

  ```bash
  curl -X POST http://127.0.0.1:8000/api/demo/reset -H "X-Actor-Id: chi-huy-demo" -H "X-Actor-Role: chi_huy"
  ```

- **Nhật ký quyết định** (F02, ADR-0008). Bật `CUUNAN_PERSIST_LEDGER=true` thì nhật ký lưu ở `.state/ledger.sqlite3`.
  Kho chỉ ghi thêm: trigger chặn sửa, xóa và bản ghi nối sai đầu chuỗi. Mở kho thì kiểm cả chuỗi trước khi nhận ghi
  mới.
  - `GET /api/ledger/verify` đọc lại kho. Chuỗi đứt thì trả `broken_seq` và `reason`.
  - `GET /api/ledger/export?audience=noi_bo|ben_ngoai` trả toàn bộ chuỗi, mỗi dòng một bản ghi, dòng đầu là tóm tắt.
    Cần chỉ huy hoặc quản trị; xuất ra ngoài cần chỉ huy (POL-006). Lần xuất ghi `EXPORT`.
  - Báo cáo nhanh in neo `#N · <băm>`; `GET /api/ledger/anchor?seq=N&hash=…` đối chiếu neo với nhật ký hiện tại.
  - `cuunan-replay --json` in `ledger_violations`: số vi phạm AG4, I1, I6 tìm thấy khi kiểm toán nhật ký.

  Kiểm chứng tệp xuất trên máy khác, không cần mã của sản phẩm:

  ```bash
  python tools/verify_ledger.py nhat-ky-<head>.jsonl            # hợp lệ · N bản ghi · đầu chuỗi <hash>
  python tools/verify_ledger.py nhat-ky-<head>.jsonl --anchor 120:<hash>
  ```

- **Lưu bền** (F03 T016, T017; ADR-0005). `CUUNAN_STORE_BACKEND=sqlite` và `CUUNAN_CHECKPOINT_BACKEND=sqlite` (cần
  `CUUNAN_PERSIST_LEDGER=true`) thì tắt ngang rồi mở lại, phiên còn nguyên: tin, sự vụ, phương án đang chờ duyệt, tình
  trạng đội, hộp thư đi, công tắc dừng tự động hóa. Mặc định trong mã là `memory` (kiểm thử, `cuunan-replay`, `eval/`);
  `env.example` và tệp compose bật `sqlite`.
  - Một lần giữ khóa kho là một giao dịch: chết giữa một thao tác thì kho ở đúng trạng thái trước thao tác. Bản ghi nhật
    ký của thao tác dở được đếm trong `STORE:KHOI_PHUC`, và sự vụ liên quan vào hàng "Cần người xem".
  - Tin đã nhận mà chưa kịp dựng sự vụ được chạy lại ngay khi mở máy chủ, theo thứ tự nhận.
  - Phương án có điểm lưu không đọc được chỉ được **không duyệt** (trả sự vụ về hàng chờ), rồi đề xuất lại.
  - Nhật ký bị thay hay bị xóa trong khi kho còn: máy chủ từ chối khởi động và nêu cách xử lý, không dựng sự vụ thiếu
    dấu vết quyết định.
  - Một thư mục trạng thái chỉ phục vụ một tiến trình. `/health` có `store_durable`, `store_write_ok` (`false`: đĩa
    không ghi được, dữ liệu mới chỉ còn trong bộ nhớ).
  - `vault.sqlite` có số điện thoại thật và không mã hóa. `python -m cuunan.ops.reset` xóa tệp này, không lưu trữ.

- **Phát lại** (`POST /api/replay/start`). Mỗi lúc chỉ một buổi phát lại. Bàn trực phải trống: còn sự vụ hay tin cũ
  (của lần phát trước hoặc gửi tay) thì API trả 409 và nhắc làm mới dữ liệu demo trước, để tin của kịch bản không
  bị gộp vào sự vụ cũ. Sau khi dừng, nếu một tin còn đang xử lý (LLM chậm) thì `running` vẫn là `true` tới khi xử lý
  xong, và lệnh bắt đầu mới nhận 409.

### Demo trong mạng LAN (điện thoại gửi tin qua cổng người dân)

Mặc định API chỉ nghe ở `127.0.0.1:8000` và chỉ nhận web ở `localhost:3000`. Danh tính demo không phải xác thực, nên
chỉ mở ra mạng trong một mạng riêng của buổi demo:

1. Bật điểm phát Wi-Fi trên máy demo (Windows: *Mobile hotspot*, máy thường có IP `192.168.137.1`; kiểm bằng
   `ipconfig`). Điện thoại nối vào điểm phát này, không dùng Wi-Fi của hội trường.
2. Chạy backend mở cho mạng đó (thay IP cho đúng):

   ```bash
   CUUNAN_API_HOST=0.0.0.0 \
   CUUNAN_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000,http://192.168.137.1:3000 \
   uv run cuunan-api
   ```

   Lần đầu Windows Firewall hỏi quyền cho Python: chỉ cho phép *Private networks*. Log in cảnh báo khi API mở ra
   ngoài máy.
3. Web phải được build với `NEXT_PUBLIC_API_BASE=http://192.168.137.1:8000` (giá trị nhúng lúc build) và nghe trên
   mạng (`next start -H 0.0.0.0`). Phần này thuộc `web/`.
4. Từ điện thoại, mở `http://192.168.137.1:8000/health` (phải thấy JSON), rồi mở cổng người dân ở
   `http://192.168.137.1:3000`.
5. Xong buổi demo, bỏ hai biến trên để API trở về chỉ nghe trên chính máy.

Docker compose vẫn chỉ mở cổng trên `127.0.0.1` (`infra/docker-compose.yml`).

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
| `extraction/` | L0 | Trích xuất có kiểu: bộ quy tắc (offline) và LLM (Ollama, Anthropic, tương thích OpenAI) có bộ đệm, nhãn `cached`/`live` |
| `fusion/` | L1 | Gộp trùng theo không gian–thời gian–văn bản–khóa hộ. Cùng SĐT băm chỉ gộp khi có bằng chứng cùng hộ hoặc là tin cập nhật cho sự vụ duy nhất của số đó (luật R3), còn lại gắn cờ; khác xã, khác thôn thì không gộp; cờ `CUNG_SO_KHAC_HO`, `KHAC_NGUOI`, `VUNG_BIEN` (ngưỡng `CUUNAN_DEDUP_FLAG_THRESHOLD`) chưa lưu. Tắt mặc định: so khớp theo nghĩa bằng mô hình nhúng trên máy (`semantic.py`, chỉ gắn cờ) và mô hình phân xử cặp vùng biên có trích dẫn (`adjudicate.py`). Sổ bằng chứng (tin chia sẻ lại không là nguồn độc lập); điểm tin cậy C |
| `triage/` | L1 | Điểm khẩn cấp U, sàn P1 `R_TINH_MANG_*`, từ chối tự quyết khi bất định hoặc khi có lời kêu cứu mà chưa rõ nguy hiểm (`R_KEU_CUU`) |
| `dispatch/` | L2 | VROOM (pyvroom), dự phòng greedy; kế hoạch ra ở `DE_XUAT`, hoặc `KHONG_CO_LENH` khi không có lệnh nào (C7). ETA ước lượng: đường chim bay × 1,4 chia tốc độ giả định của phương tiện; chưa có ma trận đường thật và chưa tránh vùng ngập (tuyến tránh ngập là F23, GĐ1) |
| `policy/` | L3 | Policy-as-code: mọi `ProposedAction` sắp ra ngoài đều phải qua đây |
| `ledger/` | L5 | Nhật ký quyết định chuỗi băm chỉ ghi thêm |
| `reports/` | — | Sitrep tiếng Việt + CAP 1.2 XML |
| `graph/` | — | Supervisor = LangGraph `StateGraph` tất định với `interrupt()` trước điều động |
| `store/` | — | Repository (bộ nhớ) — giao diện để thay bằng Postgres/PostGIS (ADR-0005) |
| `replay/` | — | Trình phát lại thảm họa đọc `data/scenarios/*` |
| `api/` | — | FastAPI + SSE cho bàn điều hành |
