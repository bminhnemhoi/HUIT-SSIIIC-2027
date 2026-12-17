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

## Bản đồ mã

| Gói | Tầng | Vai trò |
|---|---|---|
| `domain/` | — | Từ vựng (`enums`), hợp đồng dữ liệu (`models`), máy trạng thái 16 trạng thái + bất biến I1–I7 (`state_machine`) |
| `nlp/` | L0 | Chuẩn hóa tiếng Việt: bỏ dấu để so khớp, teencode, tách SĐT sang kho PII |
| `geo/` | L0 | Địa chỉ cũ → mới (63 → 34 tỉnh) bằng `vietnamadminunits`, khoảng cách, đa giác ngập |
| `extraction/` | L0 | Trích xuất có kiểu: bộ quy tắc (offline) và LLM (Ollama, Anthropic, tương thích OpenAI) có bộ đệm, nhãn `cached`/`live` |
| `fusion/` | L1 | Gộp trùng theo không gian–thời gian–văn bản–khóa hộ. Cùng SĐT băm chỉ gộp khi có bằng chứng cùng hộ hoặc là tin cập nhật cho sự vụ duy nhất của số đó (luật R3), còn lại gắn cờ; khác xã, khác thôn thì không gộp; cờ `CUNG_SO_KHAC_HO`, `KHAC_NGUOI`, `VUNG_BIEN` (ngưỡng `CUUNAN_DEDUP_FLAG_THRESHOLD`) chưa lưu. Sổ bằng chứng (tin chia sẻ lại không là nguồn độc lập); điểm tin cậy C |
| `triage/` | L1 | Điểm khẩn cấp U, sàn P1 `R_TINH_MANG_*`, từ chối tự quyết khi bất định hoặc khi có lời kêu cứu mà chưa rõ nguy hiểm (`R_KEU_CUU`) |
| `dispatch/` | L2 | VROOM (pyvroom), dự phòng greedy; kế hoạch ra ở `DE_XUAT`, hoặc `KHONG_CO_LENH` khi không có lệnh nào (C7). ETA ước lượng: đường chim bay × 1,4 chia tốc độ giả định của phương tiện; chưa có ma trận đường thật và chưa tránh vùng ngập (tuyến tránh ngập là F23, GĐ1) |
| `policy/` | L3 | Policy-as-code: mọi `ProposedAction` sắp ra ngoài đều phải qua đây |
| `ledger/` | L5 | Nhật ký quyết định chuỗi băm chỉ ghi thêm |
| `reports/` | — | Sitrep tiếng Việt + CAP 1.2 XML |
| `graph/` | — | Supervisor = LangGraph `StateGraph` tất định với `interrupt()` trước điều động |
| `store/` | — | Repository (bộ nhớ) — giao diện để thay bằng Postgres/PostGIS (ADR-0005) |
| `replay/` | — | Trình phát lại thảm họa đọc `data/scenarios/*` |
| `api/` | — | FastAPI + SSE cho bàn điều hành |
