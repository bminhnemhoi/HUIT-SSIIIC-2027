# Kiến trúc Kairos: tổng quan cho lập trình viên

Tài liệu này tóm tắt kiến trúc ở mức đủ để viết mã và viết spec cho GĐ0 (Vòng Loại 12/12/2026) và GĐ1
(Chung kết 08/01/2027). Muốn biết từng bước nằm ở tệp nào thì xem [`docs/BAN-DO-MA.md`](../BAN-DO-MA.md). Kiến trúc đầy đủ, đa cấp và đa thuê bao ở đề án `docs/DE-AN-SAN-PHAM.md` mục 4–5
và báo cáo `reports/Nâng cấp Aegis cho SSIIC 2026.md` mục 5. Nguyên tắc bắt buộc ở hiến pháp
`.specify/memory/constitution.md`; lý do từng lựa chọn ở `docs/adr/`; danh mục tính năng ở
`docs/FEATURES.md`.

Ý tưởng cốt lõi: **AI đề xuất – con người quyết định – hệ thống chứng minh.** Một supervisor tất định
(máy trạng thái) điều phối các bước có đầu vào và đầu ra có kiểu. LLM chỉ trích xuất và diễn giải; quy tắc
và solver quyết định; mọi tác dụng phụ ra ngoài đi sau người duyệt và Policy Guardian; mọi quyết định được
ghi vào nhật ký chuỗi băm.

## 1. Ngữ cảnh hệ thống (C4, mức 1)

Phạm vi GĐ0–GĐ1: một xã, chạy trên một laptop, có thể không có Internet.

```mermaid
flowchart TB
  CD["Người dân,<br/>người thân báo hộ"]
  TX["Cán bộ trực bàn xã"]
  CH["Người chỉ huy<br/>Ban Chỉ huy PTDS xã"]
  DOI["Đội cứu hộ"]
  DEMO["Người điều khiển demo,<br/>người đánh giá"]
  SYS["Kairos<br/>trợ lý điều phối cứu nạn cấp xã"]
  BOT["Telegram, Zalo Bot, SMS<br/>mặc định tắt;<br/>diễn tập dùng bản giả lập"]
  LLMC["LLM đám mây<br/>chỉ nhận văn bản đã che PII"]
  ENV["Dữ liệu môi trường lưu sẵn<br/>Copernicus EMS, Open-Meteo"]
  GEO["Dữ liệu địa lý mở<br/>OSM, PMTiles, đơn vị hành chính"]
  UP["Cấp tỉnh, 112, 113<br/>nhận sitrep và CAP 1.2"]
  CD -->|"tin kêu cứu, vị trí"| BOT
  CD -->|"form web"| SYS
  BOT <-->|"tin vào, mã phiếu, trạng thái"| SYS
  TX <-->|"duyệt, sửa, gọi lại"| SYS
  CH <-->|"phê duyệt điều động, báo cáo"| SYS
  SYS <-->|"thẻ nhiệm vụ, bốn nút trạng thái"| DOI
  DEMO -->|"kịch bản phát lại"| SYS
  SYS -->|"chỉ khi ONLINE"| LLMC
  ENV --> SYS
  GEO --> SYS
  SYS -->|"sau khi người duyệt"| UP
```

Những gì hệ thống **không** làm: không thay thế 112 hay 113; không tự ra lệnh điều động; không cào dữ
liệu mạng xã hội; không tự kích hoạt cảnh báo đại chúng (chỉ soạn CAP để người có thẩm quyền phát).

## 2. Container (C4, mức 2) và ánh xạ sang mã

```mermaid
flowchart LR
  subgraph KENH["Kênh vào"]
    FORM["Form web công dân<br/>web/"]
    BOTW["Bộ nối kênh<br/>intake/channels/, cards/, comms/"]
    RP["Trình phát lại<br/>replay/"]
  end
  subgraph BE["Backend Python, gói cuunan"]
    API["API FastAPI, SSE<br/>api/"]
    GRAPH["Supervisor LangGraph<br/>graph/"]
    DOM["Hợp đồng, máy trạng thái<br/>domain/"]
    STEPS["Các bước xử lý<br/>nlp/, extraction/, geo/,<br/>fusion/, triage/"]
    DISP["Điều động<br/>dispatch/"]
    POL["Policy Guardian<br/>policy/"]
    REP["Sitrep, CAP 1.2<br/>reports/"]
    LED["Nhật ký chuỗi băm<br/>ledger/"]
    STORE["Repository<br/>store/"]
  end
  subgraph LUU["Lưu trữ cục bộ"]
    DB[("SQLite trên máy trực;<br/>bộ nhớ cho kiểm thử, phát lại;<br/>Postgres cho thí điểm")]
    PII[("Kho PII tách riêng")]
    REF[("data/: kịch bản, ánh xạ hành chính,<br/>vùng ngập, bộ đệm LLM")]
  end
  subgraph MH["Mô hình và công cụ"]
    OLL["Ollama cục bộ, tùy chọn<br/>qwen3:1.7b;<br/>tắt ở Chung kết"]
    CLOUD["LLM đám mây<br/>ONLINE"]
    VR["VROOM. Xe: bảng đường OSM lưu sẵn;<br/>ca nô: đường chim bay × 1,4;<br/>tránh ngập khi bật bộ tìm đường"]
  end
  WEB["Bàn trực xã<br/>web/: Next.js, shadcn/ui,<br/>MapLibre GL, PMTiles"]
  EVAL["eval/: promptfoo,<br/>tập phát triển, chỉ số"]
  LF["Vết OpenTelemetry<br/>obs/, mặc định tắt"]
  FORM --> API
  BOTW --> API
  RP --> API
  API --> GRAPH
  GRAPH --> STEPS
  GRAPH --> DISP
  GRAPH --> POL
  GRAPH --> REP
  GRAPH --> DOM
  DOM --> LED
  GRAPH --> STORE
  STORE --> DB
  STORE --> PII
  LED --> DB
  STEPS --> REF
  STEPS --> OLL
  STEPS --> CLOUD
  DISP --> VR
  API <-->|"REST, SSE"| WEB
  POL -->|"tác dụng phụ đã duyệt"| BOTW
  EVAL -.-> STEPS
  GRAPH -.-> LF
```

### Bản đồ mô-đun sang thư mục mã

Gói backend là `cuunan` ở `backend/src/cuunan/` (Python 3.12, uv). Cột "Vào → ra" dùng tên 15 hợp đồng
dữ liệu định nghĩa ở `domain/models.py`. Trong mã, vai trò `VerifiedIncident` do mô hình `Incident` đảm nhận. Bảng dưới
nêu các gói của luồng chính; danh sách đủ mọi gói ở `docs/BAN-DO-MA.md` mục 3.

| Thư mục | Trách nhiệm | Vào → ra | Mô-đun đề án | Tính năng | ADR |
|---|---|---|---|---|---|
| `domain/` | Enum, 15 hợp đồng có validator ngữ nghĩa, `Incident`, máy trạng thái, I1–I7 | Không (thư viện dùng chung) | M2, M7 | F01 | 0001 |
| `nlp/` | Chuẩn hóa tiếng Việt: NFC, teencode, không dấu, số | `RawMessage` → văn bản chuẩn hóa | M2 | F06 | — |
| `extraction/` | Trích xuất có kiểu, cổng mô hình, che PII, bộ đệm, nhãn nguồn; ASR và ảnh từ GĐ1 | `RawMessage` → `ExtractedRequest` | M1, M2 | F07, F19, F20, F21 | 0003, 0006 |
| `geo/` | Đơn vị hành chính cũ sang mới, geocode, Plus Code, đa giác xã và vùng ngập. Mỗi tọa độ mang `uncertainty_m` (bán kính trung thực: GPS hay link 50 m, Plus Code 15 m, ghim của người trực 30 m, tâm xã thì cỡ cả xã dù nhãn là thôn hay số nhà) và `in_area` (có trong địa bàn không, theo hợp các khung bao huyện cũ của tỉnh, `geo/area.py`). Mã Plus Code ngắn giải ra xa xã người dân nêu thì không dùng (`tests/test_location_area.py`). Tọa độ trong tin đọc được dạng thập phân, độ-phút-giây (`12°53'22.6"N 109°15'25.2"E`) và dấu phẩy thập phân (`12,8896 109,2570`). Các cách định vị, số đo và chỗ chưa được: [nghiên cứu định vị](../nghien-cuu/dinh-vi-cuu-nan.md) | văn bản địa chỉ → `Location` | M2 | F08, F23 | 0004 |
| `fusion/` | Gộp trùng, gộp cụm, sổ bằng chứng, điểm tin cậy C. Bằng chứng từ dữ liệu minh họa mang cờ `illustrative` và có trọng số 0 trong C: không phải nguồn độc lập, không phải xác nhận. Lớp ngập demo (`source = minh_hoa_tong_hop`) hiện là "Vùng ngập minh họa (dữ liệu tổng hợp)" (`tests/test_evidence.py`). S1 dùng ảnh vệ tinh thật EMSR848 (`flood_zones_emsr848.geojson`, khai trong `scenario.json`): chỉ vị trí rõ tới 100 m nằm trong vùng nước mới cộng điểm; vị trí gần đúng thì hỏi cả vòng sai số và ghi trọng số 0; ngoài ảnh thì nói là chưa biết, không nói là không ngập; ảnh cách tin quá 48 giờ thì không dùng (`tests/test_observed_flood_layer.py`). Gộp trùng trả điểm và lý do; lý do vào nhật ký nên không ghi tên người ("cùng người được nêu"). Cùng số liên lạc tự nó không là lý do gộp (luật R3): gộp khi có bằng chứng dương là cùng hộ (thôn, tên gọi, mốc, tuổi, quan hệ chung; hai ghim chính xác cách nhau trong cỡ một hộ, 100 m), khi số đó chỉ có một sự vụ đang mở và tin mới không nêu thôn hay tên người (tin cập nhật, kể cả "bà nội vẫn còn kẹt"), hoặc khi sự vụ chưa nêu hộ mà chưa điều đội được hay tin mới nói rõ là sửa vị trí. Tin nêu một hộ khác ("nhà hàng xóm", "nhà thứ hai"), tin cả nhóm hộ, hai ghim xa nhau thì gắn cờ `CUNG_SO_KHAC_HO`. Khác xã thì không gộp, kể cả cùng số; khác thôn thì không gộp, không cờ (so tên thôn, bỏ chữ chỉ loại đơn vị: "làng Mỹ Xuân" là "thôn Mỹ Xuân"; "tổ 5" không so với thôn có tên). Hai bên nêu tên người khác nhau ("ông Tư", "bà Năm") hoặc tuổi người cùng lứa lệch nhau thì không tự gộp mà gắn cờ `KHAC_NGUOI`; điểm từ ngưỡng cờ (`CUUNAN_DEDUP_FLAG_THRESHOLD`, 0,35) tới dưới ngưỡng gộp thì gắn cờ `VUNG_BIEN`. Cờ đã tính nhưng chưa lưu, nên hai tin bị gắn cờ hiện là hai sự vụ (F09 T003, T017). Chỉ tọa độ thật (`toa_do`) trong địa bàn là bằng chứng khoảng cách: số nhà mang tọa độ tâm xã và ghim ngoài địa bàn thì không. Ô SĐT không có dáng số ("không có") không thành `contact_ref`; độ giống văn bản chỉ tính khi mỗi bên có ít nhất 4 từ phân biệt hộ ("cứu với" thì không); tên đơn vị hành chính ("Buôn Ma Thuột") không là tên thôn. Tin chia sẻ lại không tính là nguồn độc lập trong C (`tests/test_dedup.py`, `tests/test_evidence.py`) | `ExtractedRequest[]` → `VerifiedIncident`, `EvidenceItem` | M2 | F09, F10, F21 | 0003 |
| `triage/` | Luật `R_TINH_MANG_*`, điểm U, A, sàn P1, từ chối, lý do. Vùng ngập minh họa vẫn là dấu hiệu ở trong vùng nước cho sàn P1 (thà xếp thừa còn hơn bỏ sót); luật nào chỉ đứng được nhờ nó thì quyết định mang thêm `R_VUNG_NGAP_MINH_HOA` và lý do ghi cần gọi lại xác minh. Với ảnh vệ tinh thật mà vị trí mới là gần đúng thì cũng vậy, mã `R_VUNG_NGAP_GAN_DUNG`. Lời kêu cứu (`asks_for_help`: "cứu với", "SOS", "khẩn cấp", "help") mà không có luật tính mạng thì `CHO_NGUOI_DUYET` kèm `R_KEU_CUU` và lý do cần gọi lại, không bao giờ tự xếp P2/P3. Tin "đã an toàn" mà vế sau "nhưng"/"riêng" còn nguy hiểm (`partly_safe`) vẫn được luật tính mạng đọc và mang `R_BAO_DA_AN_TOAN` để người trực thấy câu mâu thuẫn | `VerifiedIncident` → `TriageDecision` | M2 | F11, F22 | 0003 |
| `dispatch/` | Bài toán VROOM giải theo tầng mức: P1 trước với mọi đội rảnh, P2 sau và chỉ dùng phần đội còn lại (sức chứa, số việc, ETA tính tiếp sau P1), nên P2 không bao giờ chiếm chỗ hay làm chậm P1 (`tests/test_dispatch.py`); VROOM cho phương án khởi đầu, `arrival.py` sửa để ít sự vụ bị bỏ lại rồi tới sớm (F14 `research.md` quyết định 6); phương án cắt giảm; thẻ nhiệm vụ. Một đội nhận tới 3 việc và chỉ rảnh lại khi không còn việc ở `ASSIGNED`, `EN_ROUTE` hoặc `BLOCKED` (`tests/test_team_busy.py`) | `VerifiedIncident`, `TriageDecision`, `Team` → `DispatchPlan`, `Assignment` | M2, M4 | F14, F15, F23 | 0004 |
| `policy/` | Policy Guardian, bộ luật có phiên bản | `ProposedAction` → `PolicyVerdict` | M7 | F18 | 0001 |
| `ledger/` | Nhật ký chỉ ghi thêm, chuỗi băm, `verify()` | → `DecisionLogEntry` | M7 | F02 | 0008 |
| `obs/` | Truy vết OpenTelemetry tùy chọn, mặc định tắt: gốc "Tiếp nhận tin" với bốn đoạn nút và tổng chi phí của tin; đoạn gọi mô hình có token và chi phí theo bảng giá có ngày (`data/reference/llm_pricing.json`); nút luồng duyệt và điều động có cờ dừng chờ người, chạy lại, vai người quyết. Mọi thuộc tính qua danh sách cho phép và bộ lọc dữ liệu cá nhân (`obs/scrub.py`); bộ gửi có rào chắn chỉ tới máy cục bộ, hoặc máy trong danh sách cho phép khi không ở OFFLINE; lỗi gửi không chạm tới xử lý tin và không ghi gì vào nhật ký quyết định; bảng `llm_usage` của lượt phát lại cho F24 | đoạn từ `graph/`, `extraction/`, `service/` → OTLP; `llm_usage` | M7 | F25 | 0002, 0007 |
| `reports/` | Sitrep tiếng Việt, CAP 1.2 XML | kho → `SitRep`, `CAPAlert` | M6 | F17 | 0003 |
| `graph/` | `StateGraph`, cạnh điều kiện tất định, checkpointer, `interrupt()`, tác vụ định kỳ I4 và I5 | điều phối mọi bước | M2 | F03, F25 | 0001, 0002 |
| `store/` | Giao diện repository: tin gốc, PII, sự vụ, đội, nhật ký; bản bộ nhớ (`memory.py`), bản SQLite (`sqlite.py`), Postgres cho thí điểm | — | M2, M7 | F03, F05 | 0005 |
| `replay/` | Trình phát lại kịch bản JSONL, đồng hồ 1x–600x | tệp kịch bản → `RawMessage` | M5 | F04 | — |
| `api/` | FastAPI REST + SSE, form công dân, phê duyệt, tra cứu mã phiếu. Dữ liệu vào sai trả 422 với lý do tiếng Việt và không lặp lại giá trị đã gửi (tin có thể chứa SĐT) | `CitizenMessage` ra kênh | M1, M3 | F05, F12, F13, F16, F26 | 0002 |
| `service/` | Lớp dịch vụ ứng dụng `CommandCenter`: tiếp nhận, duyệt, quyết định phương án; mặt tiền mà `api/` gọi vào supervisor | lệnh từ `api/` → `graph/` | M2, M3 | F03, F13, F14 | 0001 |
| `comms/` | Mẫu tin đã duyệt cho người dân và đội, chân tin tự động | → `CitizenMessage` | M1 | F16, F18 | — |
| `config.py` | Chế độ vận hành, ngưỡng θ1, θ2, thời hạn T (I4), X (I5) | — | — | F19 | 0006 |
| `web/` | Bàn trực xã, form công dân | — | M1, M3 | F05, F12, F13 | 0006 |
| `data/` | `scenarios/` (kịch bản tổng hợp), `reference/` (bí danh hành chính `admin_aliases.csv`, đội `teams.json`, vùng ngập tổng hợp `flood_zones.geojson` và vùng ngập vệ tinh của S1 `flood_zones_emsr848.geojson`, mưa của S1 `rainfall_s1.json`, mạng đường `road_graph/` và bảng thời gian `travel_time/`) | — | M5 | F04, F08, F22 | 0007 |
| `eval/` | promptfoo, tập phát triển (tập giữ riêng: GĐ1, F24), script chỉ số; nơi duy nhất được chứa dữ liệu NC | — | M5 | F24 | 0007 |
| `infra/` | docker-compose, `db/` SQL (gồm trigger chặn sửa nhật ký) | — | M7 | F27 | 0005 |
| `.github/` | CI: ruff, pytest, promptfoo, kiểm giấy phép, gitleaks | — | M7 | F27 | 0007 |

Quy tắc phụ thuộc giữa các gói: `domain/` không nhập gói nào khác của `cuunan` ngoài `ledger/` (để
`transition()` ghi nhật ký); các bước xử lý chỉ nhập `domain/` và giao diện của `store/`; chỉ `graph/` được
nối các bước với nhau; chỉ `api/` và các nút sau `interrupt()` trong `graph/` được gây tác dụng phụ ra ngoài.

## 3. Vòng đời một yêu cầu

Luồng chính của demo: tin không dấu dùng tên huyện cũ → sự vụ P1 → đề xuất điều động → người chỉ huy
duyệt → thẻ nhiệm vụ → phản hồi người dân. Bàn trực gọi `graph/` thông qua `api/`.

```mermaid
sequenceDiagram
  autonumber
  actor ND as Người thân báo hộ
  participant BOT as Bot long polling
  participant API as api
  participant ST as store
  participant G as graph, supervisor
  participant P as nlp, extraction, geo
  participant F as fusion, triage
  participant L as ledger
  participant W as Bàn trực, web
  actor CH as Người chỉ huy
  participant D as dispatch
  participant PO as policy
  actor DOI as Đội cứu hộ
  ND->>BOT: Tin không dấu, tên huyện và tỉnh cũ
  BOT->>API: Cập nhật mới kèm update_id
  API->>ST: Lưu bản gốc, tách PII, khóa idempotency
  API-->>BOT: Mã phiếu, nhãn tin tự động
  BOT-->>ND: Đã ghi nhận, chưa phải xác nhận cứu hộ
  API->>G: RawMessage ở RECEIVED
  G->>P: Chuẩn hóa, trích xuất, chuẩn hóa vị trí
  P-->>G: ExtractedRequest kèm Location và nhãn nguồn
  G->>L: RECEIVED → NORMALISED
  G->>F: Gộp cụm, sổ bằng chứng, chấm ưu tiên
  F-->>G: VerifiedIncident và TriageDecision P1 có rule_hits
  G->>L: NORMALISED → CLUSTERED → UNCONFIRMED → TRIAGED
  G-->>W: SSE đưa sự vụ P1 lên đầu hàng đợi
  W->>G: Yêu cầu đề xuất điều động
  G->>D: Sự vụ đã duyệt và danh sách Team
  D-->>G: DispatchPlan ở DE_XUAT (không có lệnh nào: KHONG_CO_LENH, dừng ở đây)
  G->>L: TRIAGED → PROPOSED
  G-->>W: interrupt chờ phê duyệt
  CH->>W: Duyệt, có thể sửa từng lệnh
  W->>G: Tiếp tục với approver_id
  G->>PO: ProposedAction gửi thẻ và gửi tin
  PO-->>G: PolicyVerdict CHO_PHEP kèm mã luật
  G->>L: PROPOSED → ASSIGNED kèm approver_id
  G->>BOT: Thẻ nhiệm vụ cho đội được giao
  DOI->>BOT: Bấm Nhận
  BOT->>G: Yêu cầu ASSIGNED → EN_ROUTE
  G->>L: ASSIGNED → EN_ROUTE
  G->>BOT: CitizenMessage theo mẫu, đội đang tới
  BOT-->>ND: Cập nhật trạng thái theo mã phiếu
  DOI->>BOT: Đã đưa ra an toàn
  BOT->>G: Yêu cầu EN_ROUTE → RESOLVED
  G->>L: EN_ROUTE → RESOLVED
```

Các nhánh phụ không vẽ ở trên: thiếu vị trí hay liên lạc thì `NORMALISED → NEED_INFO` và bot hỏi lại theo
kịch bản cố định; tọa độ nằm ngoài địa bàn cũng vào `NEED_INFO` với lý do "Vị trí ngoài địa bàn — cần xác
minh", không bao giờ được đề xuất điều đội, và chỉ đi tiếp khi có vị trí trong địa bàn (tin mới hoặc người
trực ghim; ghim ngoài địa bàn bị từ chối); bất định vượt ngưỡng thì `TRIAGED → REVIEW`; đầu ra LLM không hợp lệ sau tối đa hai lần
thử lại thì vào hàng "Cần người xem"; Policy trả `CHAN` hoặc `HOI_NGUOI` thì tác dụng phụ không xảy ra và
bàn trực được báo.

## 4. Chuỗi quyết định sáu tầng

| Tầng | Làm gì | Ở đâu trong mã | Ai quyết |
|---|---|---|---|
| L0 Trích xuất có kiểu | LLM điền schema; validator ngữ nghĩa chặn đầu ra sai | `extraction/`, `domain/models.py` | LLM điền, validator chặn |
| L1 Quy tắc tất định | Luật, điểm U, A, C, sàn P1, ngưỡng từ chối | `triage/`, `fusion/` | Mã tất định |
| L2 Solver | Phân công, tuyến dưới ràng buộc cứng | `dispatch/` | VROOM (sau này OR-Tools, Valhalla) |
| L3 Lá chắn chính sách | Cho phép, chặn hoặc hỏi người với mọi `ProposedAction` | `policy/` | Bộ luật có phiên bản |
| L4 Người phê duyệt | Duyệt, sửa, ghi đè với bằng chứng hiển thị | `web/`, `api/`, `interrupt()` trong `graph/` | Cán bộ trực, người chỉ huy |
| L5 Nhật ký | Ghi đầu vào, phiên bản, kết quả, người duyệt | `ledger/` | Không ai sửa được |

## 5. Máy trạng thái sự vụ

Mười sáu trạng thái, đúng như đề án mục 4.6 và `domain/enums.py` (`IncidentState`).

```mermaid
stateDiagram-v2
  state "Đã tiếp nhận" as RECEIVED
  state "Đã chuẩn hóa" as NORMALISED
  state "Thiếu thông tin, đang hỏi lại" as NEED_INFO
  state "Đã gộp cụm" as CLUSTERED
  state "Chưa xác minh, vẫn hiển thị" as UNCONFIRMED
  state "Đã xác minh bằng gọi lại" as CONFIRMED
  state "Đã xếp ưu tiên" as TRIAGED
  state "Chờ người duyệt" as REVIEW
  state "Đề xuất điều động" as PROPOSED
  state "Đã giao đội" as ASSIGNED
  state "Đang tiếp cận" as EN_ROUTE
  state "Không tiếp cận được" as BLOCKED
  state "Leo thang lên tỉnh" as ESCALATED
  state "Quá hạn, cần xác nhận lại" as STALE
  state "Người bác bỏ, có lý do" as REJECTED
  state "Đã an toàn, đóng" as RESOLVED
  [*] --> RECEIVED
  RECEIVED --> NORMALISED
  NORMALISED --> NEED_INFO: thiếu vị trí hoặc liên lạc
  NEED_INFO --> NORMALISED: người dân bổ sung
  NORMALISED --> CLUSTERED
  CLUSTERED --> UNCONFIRMED
  UNCONFIRMED --> CONFIRMED: gọi lại thành công
  UNCONFIRMED --> TRIAGED
  CONFIRMED --> TRIAGED
  TRIAGED --> REVIEW: bất định vượt ngưỡng
  REVIEW --> TRIAGED: người duyệt quyết
  REVIEW --> REJECTED: người bác bỏ
  TRIAGED --> PROPOSED: solver đề xuất
  PROPOSED --> ASSIGNED: chỉ huy phê duyệt
  PROPOSED --> TRIAGED: chỉ huy từ chối phương án
  ASSIGNED --> EN_ROUTE: đội bấm Nhận
  ASSIGNED --> TRIAGED: chỉ huy thu hồi lệnh, có lý do
  EN_ROUTE --> RESOLVED: đội báo đã an toàn
  EN_ROUTE --> BLOCKED: không tiếp cận được
  BLOCKED --> TRIAGED: phân công lại
  TRIAGED --> ESCALATED: chỉ huy đề nghị cấp trên hỗ trợ
  ESCALATED --> ASSIGNED: tỉnh phê duyệt nguồn lực
  ESCALATED --> PROPOSED: có đội xã rảnh
  ESCALATED --> RESOLVED: người xác nhận đã an toàn
  ESCALATED --> TRIAGED: chỉ huy trả về hàng chờ xã
  TRIAGED --> STALE: quá hạn không cập nhật
  STALE --> TRIAGED: xác nhận còn nguy hiểm
  STALE --> RESOLVED: người dân báo an toàn
  REJECTED --> TRIAGED: có tin mới mâu thuẫn
  RESOLVED --> [*]
  REJECTED --> [*]
```

### Danh sách chuyển hợp lệ

Hai mươi tám chuyển giữa các trạng thái, khớp bảng `ALLOWED_ACTORS` trong `domain/state_machine.py` (cột tác nhân cũng lấy từ bảng đó; `backend/tests/test_architecture_doc.py` kiểm cả hai). Mọi chuyển
khác bị `transition()` từ chối và không sinh bản ghi nhật ký. `RESOLVED` là trạng thái kết thúc;
`REJECTED` là trạng thái đóng nhưng mở lại được khi có tin mới mâu thuẫn (I6). Giữ P1 khi xếp lại mức (AC-F01-14,
AC-F18-06) không phải một chuyển: sự vụ ở nguyên trạng thái (dòng `TRIAGED → TRIAGED (không đổi)` trong bảng chuyển
của spec F18), nên bảng dưới không có dòng cho nó; xem I3 ở mục 6.

| # | Từ | Sang | Điều kiện | Tác nhân được phép | Bất biến kiểm |
|---|---|---|---|---|---|
| 1 | `RECEIVED` | `NORMALISED` | Trích xuất trả đối tượng hợp lệ | Hệ thống | AG1 |
| 2 | `NORMALISED` | `NEED_INFO` | Thiếu vị trí dùng được (không có vị trí, hoặc tọa độ ngoài địa bàn) hoặc liên lạc | Hệ thống | — |
| 3 | `NEED_INFO` | `NORMALISED` | Người dân bổ sung thông tin | Hệ thống hoặc người (tin mới của người dân, hoặc người trực bổ sung) | — |
| 4 | `NORMALISED` | `CLUSTERED` | Đã gộp vào cụm mới hoặc cụm có sẵn | Hệ thống hoặc người | — |
| 5 | `CLUSTERED` | `UNCONFIRMED` | Đã dựng sổ bằng chứng | Hệ thống hoặc người | — |
| 6 | `UNCONFIRMED` | `CONFIRMED` | Có bằng chứng gọi lại thành công | Người (cán bộ ghi kết quả gọi lại) | I2 |
| 7 | `UNCONFIRMED` | `TRIAGED` | Đã chấm ưu tiên | Hệ thống hoặc người | I3 |
| 8 | `CONFIRMED` | `TRIAGED` | Đã chấm ưu tiên | Hệ thống | I3 |
| 9 | `TRIAGED` | `REVIEW` | Từ chối tự động hoặc `CHO_NGUOI_DUYET`; hoặc gọi lại cho kết quả "thông tin sai". Tin mới làm mức tính lại thấp hơn P1 không đi dòng này: sự vụ giữ P1 và ở lại `TRIAGED` (I3) | Hệ thống hoặc người (người ghi kết quả gọi lại) | I3 |
| 10 | `REVIEW` | `TRIAGED` | Người duyệt quyết mức | Người | I3 |
| 11 | `REVIEW` | `REJECTED` | Người bác bỏ, có lý do | Người, vai trò `truc_xa` hoặc `chi_huy` | I6 |
| 12 | `TRIAGED` | `PROPOSED` | Solver trả `DispatchPlan` ở `DE_XUAT` có lệnh cho sự vụ này. Phương án không có lệnh nào được lưu thẳng ở `KHONG_CO_LENH` (trạng thái kết thúc, không có người duyệt, hợp đồng C7): không sự vụ nào rời `TRIAGED`, nhật ký vẫn ghi `PLAN:DE_XUAT` kèm `unassigned` | Hệ thống | — |
| 13 | `PROPOSED` | `ASSIGNED` | Phê duyệt có `approver_id` | Người, vai trò `chi_huy` | I1 |
| 14 | `PROPOSED` | `TRIAGED` | Chỉ huy từ chối phương án | Người, vai trò `chi_huy` | — |
| 15 | `ASSIGNED` | `EN_ROUTE` | Đội bấm "Nhận" | Người, vai trò `doi_truong` hoặc `chi_huy` | — |
| 16 | `EN_ROUTE` | `RESOLVED` | Đội báo "Đã đưa ra an toàn" | Người, vai trò `doi_truong` hoặc `chi_huy` | — |
| 17 | `EN_ROUTE` | `BLOCKED` | Đội báo "Không tiếp cận được" | Người, vai trò `doi_truong` hoặc `chi_huy` | — |
| 18 | `BLOCKED` | `TRIAGED` | Phân công lại | Hệ thống hoặc người | — |
| 19 | `TRIAGED` | `ESCALATED` | Vượt năng lực xã hoặc liên xã, có lý do: `POST /api/incidents/{incident_id}/escalate` gọi `CommandCenter.escalate()`. Hệ thống không tự chuyển, chỉ cảnh báo: `ALERT:P1_KHONG_DU_DOI` khi phương án không có đội cho P1 (sự vụ ở lại `TRIAGED`, lần đề xuất sau vẫn xét), `ALERT:P1_QUA_HAN` khi quá T phút | Người, vai trò `chi_huy` (`check_invariants()` chặn mọi tác nhân khác) | I4 |
| 20 | `ESCALATED` | `ASSIGNED` | Tỉnh phê duyệt nguồn lực, có `approver_id` | Người, vai trò `chi_huy` | I1 |
| 21 | `TRIAGED` | `STALE` | Sự vụ do người thân báo hộ quá X giờ không có xác nhận mới | Hệ thống hoặc người (tác vụ định kỳ) | I5 |
| 22 | `STALE` | `TRIAGED` | Xác nhận còn nguy hiểm | Hệ thống hoặc người (người dân hoặc cán bộ xác nhận) | — |
| 23 | `STALE` | `RESOLVED` | Người dân báo an toàn | Người (người dân qua kênh, hoặc cán bộ ghi lại) | — |
| 24 | `REJECTED` | `TRIAGED` | Có tin mới mâu thuẫn được gộp vào | Hệ thống | I6 |
| 25 | `ESCALATED` | `PROPOSED` | Đang chờ cấp trên thì có đội xã rảnh: solver đề xuất như sự vụ ở hàng chờ | Hệ thống | — |
| 26 | `ESCALATED` | `RESOLVED` | Người dân đã an toàn (gọi lại) hoặc cấp trên báo đã cứu | Người | — |
| 27 | `ESCALATED` | `TRIAGED` | Chỉ huy trả sự vụ về hàng chờ xã, có lý do: `POST /api/incidents/{incident_id}/return-to-queue` gọi `CommandCenter.return_to_queue()` | Người, vai trò `chi_huy` | I4 |
| 28 | `ASSIGNED` | `TRIAGED` | Chỉ huy thu hồi lệnh của đội chưa bấm "Nhận", có lý do: `POST /api/incidents/{incident_id}/recall` gọi `RecallService.recall()` (`service/recall.py`). Hệ thống chỉ báo đội im lặng, không tự thu hồi. Đội đã bấm "Nhận" thì đi dòng 17 và 18 | Người, vai trò `chi_huy` | I1 |

### Trạng thái phương án điều động

`DispatchPlan.status` (`domain/models.py`, enum `plan_status` trong `infra/db/schema.sql`):

| Trạng thái | Nghĩa | Ai đặt | Có người duyệt |
|---|---|---|---|
| `DE_XUAT` | Có ít nhất một lệnh; đồ thị điều động dừng ở `interrupt()` chờ chỉ huy | Hệ thống (`step_propose`) | Chưa |
| `DA_DUYET` | Chỉ huy duyệt ít nhất một lệnh | Người, vai trò `chi_huy` | Có (`approver_id`) |
| `TU_CHOI` | Chỉ huy không duyệt lệnh nào; sự vụ về `TRIAGED` | Người, vai trò `chi_huy` | Có (`approver_id`) |
| `KHONG_CO_LENH` | Solver không giao được lệnh nào: không còn đội sẵn sàng phù hợp, hoặc không có sự vụ để điều (hợp đồng C7). Trạng thái kết thúc: không đăng ký chờ quyết định, duyệt thì nhận 409. Nhật ký vẫn ghi `PLAN:DE_XUAT` kèm `unassigned`, P1 chưa có đội vẫn có `ALERT:P1_KHONG_DU_DOI` | Hệ thống (`step_propose`) | Không |

## 6. Bất biến và nơi thực thi

Bất biến I1–I7 được phát biểu nguyên văn như đề án mục 4.6. Mỗi bất biến có một điểm thực thi chính (nơi
vi phạm bị chặn) và các lớp phòng thủ chiều sâu. Mọi bất biến phải có kiểm thử tự động (hiến pháp nguyên
tắc XI).

| Mã | Bất biến | Thực thi chính | Phòng thủ chiều sâu | Kiểm thử bắt buộc |
|---|---|---|---|---|
| I1 | Không sự vụ nào vào `ASSIGNED` nếu chưa qua `PROPOSED` hoặc `ESCALATED` có `approver_id` của người có vai trò chỉ huy | `domain/state_machine.py`: bảng `ALLOWED` chỉ cho vào `ASSIGNED` từ `PROPOSED` hoặc `ESCALATED`; `check_invariants()` đòi tác nhân là người có vai trò `chi_huy` | `domain/models.py`: validator của `DispatchPlan` (chỉ người duyệt mới chuyển `DE_XUAT` sang `DA_DUYET`); `graph/`: `interrupt()` trước điều động; `policy/`: luật giao nhiệm vụ cần `approver_id`; `api/`: kiểm vai trò ở endpoint phê duyệt (F26) | Chuyển sang `ASSIGNED` bởi hệ thống hoặc bởi `truc_xa` bị từ chối; không thẻ nào được gửi khi thiếu `approver_id` |
| I2 | Không sự vụ nào vào `CONFIRMED` nếu không có bằng chứng loại `goi_lai` thành công | `domain/state_machine.py`: `check_invariants()` dùng `Incident.has_successful_callback` | `domain/models.py`: validator của `EvidenceItem` kiểm kết quả gọi lại nhất quán; `fusion/`: điểm C không bao giờ đặt trạng thái; `policy/`: luật `CONFIRMED` | C = 0,95 mà chưa gọi lại thì không vào được `CONFIRMED` |
| I3 | Mức P1 chỉ được hạ bởi người, kèm lý do. Sự vụ có dấu hiệu nguy hiểm tính mạng không bao giờ bị loại tự động | `triage/`: sàn P1 từ luật `R_TINH_MANG_*`, không có nhánh tự hạ; `service/center.py`: khi xếp lại (tin gộp, gọi lại, ghim vị trí), P1 cũ (ai đặt cũng vậy) mà mức tính lại thấp hơn thì giữ P1 và giữ nguyên trạng thái, nên sự vụ ở `TRIAGED` vẫn trong hàng chờ điều động; đề nghị hạ mức của hệ thống đi qua `policy.check` và POL-001 ghi đúng một dòng `POLICY:CHAN`; dòng `TRIAGE` ghi `p1_held`, lý do của lần xếp mức ghi "hệ thống đề xuất hạ mức, chờ người quyết" (AC-F01-14, AC-F18-06); P1 ở `REVIEW` vì lý do khác (ví dụ gọi lại báo thông tin sai) vẫn được solver xếp trước mọi P2 (`step_propose`): đội nó nhận được giữ và không nhận thêm điểm nào, phương án ghi `held_for_review`, sự vụ khác được xếp lại trên các đội còn lại (không còn đội thì vào `unassigned`, P1 có `ALERT:P1_KHONG_DU_DOI`), người chỉ huy nhận `ALERT:P1_CHO_DUYET`, duyệt xong thì đề xuất lại; mọi lần người đổi mức đi qua POL-001 trong `_human_priority`; `domain/models.py`: validator `TriageDecision` buộc P1 có luật tính mạng | `policy/`: luật hạ P1 (chỉ người, có lý do); `api/`: endpoint đổi mức bắt buộc lý do; `fusion/` và `triage/` không có đường loại yêu cầu; `REJECTED` chỉ do người (I6) | Hạ P1 không lý do bị từ chối; tác nhân hệ thống không hạ được P1; tin tính mạng có C thấp vẫn ở hàng đợi; tin "nước đang rút" gộp vào không hạ P1, không đổi trạng thái và sinh đúng một `POLICY:CHAN` POL-001; P1 được giữ ở `TRIAGED` có trong phương án đề xuất sau; mọi thứ tự gộp tin không làm P1 rời mức nếu không có dòng `PRIORITY_OVERRIDE` của người; P1 chờ duyệt không để P2 lấy mất đội rảnh duy nhất; P1 được giữ ở `TRIAGED` cạnh một P1 chờ duyệt nhận đội rảnh khác, hoặc vào `unassigned` kèm cảnh báo, không rơi khỏi phương án (`tests/test_p1_floor.py`) |
| I4 | Mọi sự vụ P1 phải `ASSIGNED` hoặc `ESCALATED` trong T phút (cấu hình theo địa bàn); quá hạn thì cảnh báo lên cấp trên | `domain/state_machine.py`: `p1_overdue()`. Bản GĐ0 chặt hơn câu chữ, theo hướng an toàn: P1 ở `ESCALATED` vẫn tính là chưa có đội nên vẫn được cảnh báo; báo cáo nhanh cũng đếm nó trong "P1 chưa có đội"; P1 người trực đã bác bỏ (`REJECTED`) không tính, khớp với báo cáo nhanh; chỉ người chỉ huy mới đưa sự vụ vào `ESCALATED` | `api/main.py`: tác vụ nền trong lifespan gọi `center.tick()` mỗi `tick_interval_s` giây (mặc định 30), cả khi không phát lại; trình phát lại gọi thêm sau mỗi tin; `tick()` dùng đồng hồ hệ thống và không cảnh báo trùng. Cảnh báo phát qua SSE và ghi nhật ký; `config.py`: T (`p1_escalation_minutes`, hiện 30 phút; mục tiêu 10 phút theo xã `[Mục tiêu]`); `service/center.py`: P1 trong `unassigned` sinh `ALERT:P1_KHONG_DU_DOI` và ở lại hàng chờ | P1 quá T phút ở `TRIAGED` sinh đúng một cảnh báo; P1 đã `ASSIGNED` không sinh cảnh báo; P1 ở `ESCALATED` vẫn sinh cảnh báo; P1 đã bị người bác bỏ không sinh cảnh báo; P1 không có đội ở lại `TRIAGED` và được giao khi đội rảnh (`tests/test_p1_no_team.py`); tác vụ nền của API sinh cảnh báo khi không phát lại (`tests/test_api.py`) |
| I5 | Sự vụ do người thân báo hộ phải qua `STALE` nếu sau X giờ không có xác nhận mới | `domain/state_machine.py`: `should_go_stale()` cùng `Incident.reported_only_by_relatives`. Ngoại lệ theo hướng an toàn: P1 không tự sang `STALE` (STALE rời hàng chờ điều đội); nó ở lại `TRIAGED`, I4 vẫn cảnh báo, chỉ người hạ mức hay đóng | `api/main.py`: tác vụ nền (cùng lượt với I4) chuyển `TRIAGED → STALE` qua `transition()`; `service/center.py` `tick()`: còn tin đã nhận mà đang trích xuất thì hoãn I5 sang lượt sau (tin đó có thể là xác nhận mới); `config.py`: X; `api/` (F16): hỏi người dân xác nhận | Sự vụ chỉ có tin người thân, quá X giờ, chuyển `STALE`; sự vụ có tin nạn nhân thì không; P1 chỉ do người thân báo không sang `STALE` (`tests/test_state_machine.py`); tick chạy giữa lúc tin của nạn nhân đang trích xuất không đưa sự vụ sang `STALE` (`tests/test_intake_concurrency.py`) |
| I6 | Chỉ người mới đưa được sự vụ vào `REJECTED`; tin mới mâu thuẫn sẽ mở lại sự vụ | `domain/state_machine.py`: `check_invariants()` chỉ cho tác nhân người vào `REJECTED` | `fusion/`: khi gộp tin mới mâu thuẫn vào sự vụ `REJECTED` thì chuyển `REJECTED → TRIAGED`; `policy/` | Tác nhân hệ thống hoặc mô hình không vào được `REJECTED`; tin mới mâu thuẫn mở lại sự vụ |
| I7 | Mọi chuyển trạng thái đều sinh đúng một bản ghi trong nhật ký quyết định; chuỗi băm không bị đứt | `domain/state_machine.py`: `transition()` kiểm bất biến trước, rồi gọi `ledger.append()` đúng một lần; chuyển bị từ chối không ghi | `ledger/`: `DecisionLedger.verify()`; `store/` và `infra/db/`: trigger chặn UPDATE, DELETE; `graph/` không gán trạng thái trực tiếp | Số bản ghi bằng số chuyển thành công; sửa một bản ghi thì `verify()` báo đúng vị trí |

### Bất biến của `AGENTS.md` (AG1–AG8) và nơi thực thi

| Mã | Bất biến | Nơi thực thi |
|---|---|---|
| AG1 | Không đầu ra LLM nào rời hệ thống hay ghi CSDL khi chưa qua schema và validator ngữ nghĩa | `domain/models.py` (mô hình nghiêm ngặt, validator); `extraction/` (thử lại tối đa hai lần khi đầu ra sai cấu trúc hoặc tự mâu thuẫn; hết lượt thì dùng bộ quy tắc và tin vào hàng "Cần người xem", `service/needs_review.py`); `graph/` |
| AG2 | LLM không quyết định ưu tiên cuối cùng hay phân công | `triage/`, `dispatch/`; `extraction/` chỉ trả `ExtractedRequest` |
| AG3 | Tác dụng phụ đặt sau `interrupt()` hoặc dùng mẫu đã duyệt, và đi qua policy-as-code | `graph/` (thứ tự nút, khóa idempotency), `policy/`, worker kênh trong `api/`; xuất CAP qua POL-006 trong `CommandCenter.export_cap` |
| AG4 | Chỉ con người được hạ P1; mọi lần ghi đè được ghi nhật ký | I3 ở trên; `ledger/` |
| AG5 | Không bỏ qua máy trạng thái | `domain/state_machine.transition()`; `graph/` |
| AG6 | Không gửi PII thật ra API nước ngoài | `api/` và `store/` (tách PII ở cổng tiếp nhận, bỏ ký tự vô hình trước khi che SĐT; che cả máy bàn và các dạng "0900 - 000 - 125", "0084 …", "+84 (0) …"); không địa chỉ nào gửi đi geocode (AG7); `extraction/` (che PII và POL-003 trước khi gọi đám mây, POL-003 chặn thêm chuỗi chữ số dáng SĐT còn sót; Ollama mô hình `:cloud`/`-cloud` hay máy chủ khác máy cũng tính là đám mây; nhà cung cấp tương thích OpenAI luôn là đám mây, chỉ nhận `https` tới máy khác và không nhận khóa trong URL); `ledger/` (che SĐT di động, máy bàn và tên người sau danh xưng trong chữ tự do trước khi băm; lý do gộp không ghi tên người; lỗi LLM chỉ ghi loại lỗi); hook `.claude/hooks/scan_pii.py` cho `data/`, `eval/` |
| AG7 | Demo chạy OFFLINE; kết quả lưu sẵn có nhãn `cached` hoặc `live` | `config.py` (chế độ); `extraction/` (bộ đệm, `ResultSource`; OFFLINE không gọi LLM nào làm văn bản rời máy); `geo/admin.py` (`disable_online_geocoder`: tắt geocoder ArcGIS của `vietnamadminunits` ở mọi chế độ); `graph/` (`disable_remote_tracing`: tắt vết chạy LangSmith khi OFFLINE); `web/` (nhãn); `data/` (tài nguyên tính sẵn). Kiểm bằng bộ chặn kết nối ra ngoài máy cho cả phiên pytest (`backend/tests/netguard.py`, `backend/tests/test_offline_network.py`) |
| AG8 | Không trình bày mục tiêu như kết quả | `eval/` (chỉ số đo thật); tài liệu và giao diện gắn nhãn `[Mục tiêu]` |

## 7. Chế độ vận hành và nhãn nguồn

| Chế độ | Mô hình trích xuất | Dữ liệu môi trường | Kênh | Ghi chú |
|---|---|---|---|---|
| ONLINE | Mô hình nhỏ đám mây; ca khó lên mô hình lớn | Trực tiếp hoặc lưu sẵn | Mọi kênh | Che PII trước khi gọi đám mây |
| DEGRADED | Đám mây cho văn bản ngắn; phần còn lại cục bộ | Lưu sẵn | Bot nếu có, form cục bộ | Chậm hơn, không bỏ tin |
| OFFLINE | Bộ trích xuất quy tắc (bản demo Vòng Loại chỉ dùng phần này); Ollama trên chính máy demo khi bật (`qwen3:1.7b` trên máy dev, đích `gemma4:e4b` chưa kéo về); bộ đệm | Lưu sẵn | Form cục bộ, trình phát lại | Nhãn `OFFLINE` luôn hiển thị; mô hình Ollama `:cloud` không được gọi |

Mỗi kết quả của mô hình mang `ResultSource` (`live`, `cached`, `rules`, định nghĩa ở `domain/enums.py`). Khi
quá tải hay xuống cấp, thứ tự hy sinh là: tắt bước viết lý do dài; giảm tỷ lệ lên mô hình lớn; gộp lô
trích xuất; dùng mô hình cục bộ cho phần vượt trần. Bất biến I1–I7 không bao giờ bị tắt. Chi tiết ở ADR-0006.

## 8. Lưu trữ và checkpoint

- Mã nghiệp vụ chỉ dùng giao diện repository trong `store/`. Bản bộ nhớ dùng cho kiểm thử, phát lại và đánh
  giá; bản SQLite dùng cho máy trực, tắt máy mở lại dữ liệu còn nguyên; thí điểm chuyển sang Postgres + PostGIS +
  pgvector (ADR-0005).
- Tin gốc (`REPORT`) tách khỏi sự vụ (`INCIDENT`); dữ liệu cá nhân nằm ở kho riêng, các bước AI chỉ thấy
  `contact_ref`.
- Kho có một khóa. Mọi lệnh ghi giữ khóa; mọi API đọc kho cũng dựng bản chụp dưới khóa, nên không
  thấy sự vụ sửa dở và không lỗi khi luồng khác thêm phần tử. Riêng `/health` không chờ khóa.
- Tiếp nhận tin không giữ khóa trong lúc trích xuất. Đồ thị `intake` dừng sau nút `extract` (quy tắc, rồi LLM tới
  `llm_timeout_s`); nút này chạy ngoài khóa và không ghi gì vào kho. Phần `fuse → triage → notify` (cùng dòng
  `EXTRACT` trong nhật ký) chạy tiếp dưới khóa, theo thứ tự nhận tin, nên gộp trùng cho kết quả như khi xử lý lần
  lượt. Nếu một tin trước trích xuất quá 6 lần `llm_timeout_s`, tin sau thôi chờ nó và hệ thống ghi cảnh báo. Nếu
  dữ liệu demo được làm mới giữa chừng, tin bị bỏ và API trả 409.
- Lệnh của người qua API mang danh tính demo (`X-Actor-Id`, `X-Actor-Role`) và được ghi nhật ký. Bắt đầu
  phát lại: người xưng vai trò phải là `chi_huy` hoặc `quan_tri`; thiếu header
  vẫn được và nhật ký ghi `khong-ro-danh-tinh`. Dừng phát lại không bao giờ bị từ chối vì danh tính
  (hướng an toàn). Xuất CAP cần `chi_huy` (POL-006).
- Mỗi lúc chỉ một buổi phát lại (một khóa điều khiển, cờ dừng riêng cho mỗi lần chạy), và phát lại cần bàn trực
  trống. Làm mới dữ liệu demo (`POST /api/demo/reset`, POL-011, hợp đồng C4) xóa dữ liệu vận hành trong bộ nhớ,
  nạp lại đội và mở thế hệ dữ liệu mới (`boot_id`). Nó không xóa nhật ký: dòng `DEMO_RESET` khép chuỗi, chuỗi được
  cất vào `ledger-archive/`, chuỗi mới ghi băm cuối của chuỗi cũ. Bước có thể lỗi (chuyển tệp nhật ký, ví dụ
  Windows khi tệp đang bị mở) đi trước mọi thay đổi, và `DEMO_RESET` chỉ được ghi vào tệp lưu trữ sau khi chuyển
  xong. Lỗi thì không có gì bị xóa, đồng hồ giữ nguyên, chuỗi đang dùng ghi `DEMO_RESET:THAT_BAI` và API trả 409.
- Luồng SSE đọc bộ đệm sự kiện bằng khóa riêng, không chờ khóa kho. Mỗi lần nối có `stream.hello`; client có vị
  trí không thuộc thế hệ dữ liệu hiện tại nhận `stream.reset` rồi được phát lại từ 0 (hợp đồng C1).
- Kho và checkpointer của LangGraph có hai bản (F03 T016, T017): bộ nhớ cho kiểm thử, phát lại, đánh giá; SQLite cho
  máy trực (`CUUNAN_STORE_BACKEND`, `CUUNAN_CHECKPOINT_BACKEND`). Với bản SQLite, tiến trình tắt ngang trong lúc chờ
  người chỉ huy duyệt thì lần mở sau duyệt tiếp được, tác dụng phụ xảy ra đúng một lần
  (`backend/tests/test_restart_resume.py`). Thao tác bị cắt ngang không tự chạy tiếp: sự vụ vào hàng "Cần người xem".
- Nhật ký quyết định nằm trong bộ nhớ, hoặc ở kho SQLite chỉ ghi thêm `ledger.sqlite3` khi bật `CUUNAN_PERSIST_LEDGER`
  (trigger chặn UPDATE và DELETE, ADR-0008). Kho bền bắt buộc bật nhật ký bền.

## 9. Quy ước khi mở rộng

- **Thêm một bước xử lý:** định nghĩa hợp đồng vào và ra trong `domain/models.py` trước; viết bước như hàm
  thuần nhận hợp đồng và trả hợp đồng; nối vào `graph/` bằng cạnh điều kiện tất định; mọi đổi trạng thái gọi
  `transition()`.
- **Thêm một tác dụng phụ:** biểu diễn thành `ProposedAction`, đặt sau `interrupt()` hoặc dùng mẫu đã duyệt,
  qua `policy/`, có khóa idempotency, có kiểm thử chạy lại nút.
- **Thêm một luật chính sách:** dùng skill `them-luat-chinh-sach`; có kiểm thử cho `CHO_PHEP`, `CHAN` và
  `HOI_NGUOI` nếu áp dụng.
- **Thêm một kịch bản phát lại:** dùng skill `tao-kich-ban-phat-lai`; chỉ dữ liệu tổng hợp.
- **Thêm phụ thuộc:** kiểm giấy phép theo ADR-0007, ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md`.
- **Quyết định kiến trúc mới:** viết ADR trong `docs/adr/`.
