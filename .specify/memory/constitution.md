# Hiến pháp [Tên dự án]

> Tên sản phẩm chưa chốt. `[Tên dự án]` là placeholder có chủ đích, không phải token mẫu bị bỏ sót:
> mọi spec, plan, tài liệu và giao diện giữ nguyên chuỗi này cho đến khi đội chốt tên.
> Không dùng chữ "Aegis" trong tên sản phẩm, tên mô-đun hay giao diện.

Hiến pháp này là bộ nguyên tắc bắt buộc cho mọi spec, plan, tasks và mã trong repo. Nó được rút ra từ
`AGENTS.md` (mục 2, 4, 5, 9), đề án `docs/DE-AN-SAN-PHAM.md` (mục 4, 5, 7, 11) và bản mô tả
`reports/Nâng cấp Aegis cho SSIIC 2026.md` (mục 5, 6, 7). Khi có mâu thuẫn, hiến pháp thắng spec và
plan. `AGENTS.md` là hướng dẫn thao tác cho agent và phải được giữ khớp với hiến pháp.

Quy ước từ khóa: **PHẢI** và **KHÔNG ĐƯỢC** là bắt buộc. **NÊN** là khuyến nghị mạnh; lệch khỏi nó
thì plan phải ghi lý do ở mục *Complexity Tracking*.

Ký hiệu dùng trong toàn bộ tài liệu đặc tả:

- **I1–I7**: bất biến của máy trạng thái sự vụ (đề án mục 4.6; `docs/kien-truc/README.md` mục 6).
- **AG1–AG8**: tám bất biến ở `AGENTS.md` mục 4, theo đúng thứ tự trong file đó.
- **CC-01 … CC-12**: các cổng của *Constitution Check* (mục "Quy trình phát triển" bên dưới).

## Nguyên tắc cốt lõi

### I. AI đề xuất – con người quyết định – hệ thống chứng minh

- Mọi hành động có hậu quả ngoài thực địa hoặc với người dân (giao đội, gửi tin cho người dân, xuất
  báo cáo hay bản tin CAP ra ngoài, hạ mức P1, bác bỏ sự vụ, kích hoạt kiểm tra an toàn) PHẢI do một
  người có vai trò phù hợp phê duyệt, hoặc PHẢI dùng mẫu tin đã được duyệt sẵn.
- Hệ thống bổ sung cho tổng đài 112 và tổng đài 113 hợp nhất. Hệ thống KHÔNG ĐƯỢC tự ra lệnh điều
  động, tự kích hoạt cảnh báo đại chúng, hay tự loại một yêu cầu có dấu hiệu nguy hiểm tính mạng.
- Chỉ con người được hạ mức P1 (I3) và được đưa sự vụ vào `REJECTED` (I6). Mọi lần ghi đè PHẢI có
  lý do và PHẢI được ghi vào nhật ký quyết định.
- Từ GĐ1, giao diện PHẢI có nút dừng toàn bộ đề xuất AI, đưa hệ thống về hàng đợi thủ công có cấu
  trúc; với ca có thể là P1, người trực PHẢI chọn mức của mình trước khi thấy đề xuất AI.

**Lý do.** Luật Trí tuệ nhân tạo 134/2025/QH15 và Điều 14 Đạo luật AI EU đòi hỏi giám sát thực chất
của con người. Bằng chứng ở báo cáo mục 3.1 và 6.4 cho thấy mô hình giỏi hơn chưa chắc làm đội
người–máy giỏi hơn, và người có thể làm theo gợi ý sai. Trách nhiệm vì vậy phải nằm ở người có tên,
còn hệ thống phải chứng minh được ai đã quyết điều gì, dựa trên bằng chứng nào.

**Spec và plan chứng minh bằng:** bảng "Hành động có hậu quả" liệt kê từng hành động, vai trò phê
duyệt, điểm `interrupt()` và mã luật chính sách tương ứng; kịch bản chấp nhận khẳng định hành động
không xảy ra khi thiếu `approver_id`.

### II. Bàn giao có kiểu và kiểm tra ngữ nghĩa

- Mọi bàn giao giữa các bước PHẢI là một đối tượng Pydantic v2 thuộc bộ hợp đồng dữ liệu
  (`RawMessage`, `ExtractedRequest`, `Location`, `EvidenceItem`, `VerifiedIncident`, `TriageDecision`,
  `Team`, `DispatchPlan`, `Assignment`, `CitizenMessage`, `ProposedAction`, `PolicyVerdict`,
  `DecisionLogEntry`, `SitRep`, `CAPAlert`), định nghĩa tập trung ở `backend/src/cuunan/domain/`.
- Mỗi hợp đồng PHẢI có validator ngữ nghĩa, không chỉ kiểm cấu trúc. Hai validator tối thiểu: tọa độ
  ngoài địa bàn thì hỏi lại chứ không tự đoán; `P1` phải có ít nhất một luật `R_TINH_MANG_*` kích hoạt.
- Không đầu ra LLM nào được rời hệ thống hoặc ghi vào kho dữ liệu khi chưa qua schema và validator
  ngữ nghĩa (AG1). Đầu ra không hợp lệ được thử lại có giới hạn, sau đó chuyển sang hàng
  "Cần người xem"; KHÔNG ĐƯỢC âm thầm bỏ qua hay điền giá trị mặc định thay cho nội dung bị thiếu.
- Thay đổi hợp đồng dữ liệu là thay đổi giao diện công khai: PHẢI cập nhật kiểm thử hợp đồng và mọi
  bên tiêu thụ trong cùng thay đổi.

**Lý do.** Ràng buộc schema đưa tính hợp lệ cấu trúc lên gần 100% nhưng không bảo đảm đúng nghĩa
(Chavan, arXiv:2609.23742). Phần lớn lỗi của hệ đa tác tử nằm ở chỗ nối công cụ vào sai đầu ra
(DORA, arXiv:2605.11633), nên chỗ nối phải có kiểu.

**Spec và plan chứng minh bằng:** spec nêu tên hợp đồng vào và ra; `data-model.md` của plan nêu từng
trường, ràng buộc và validator ngữ nghĩa; có kiểm thử cho đầu ra hợp lệ, đầu ra sai cấu trúc và đầu
ra đúng cấu trúc nhưng sai nghĩa.

### III. Supervisor tất định, không bỏ qua máy trạng thái

- Bộ điều phối PHẢI là máy trạng thái tất định (LangGraph `StateGraph` với cạnh điều kiện viết bằng
  mã), không phải một LLM "quản lý" quyết định bước kế tiếp.
- Mọi thay đổi trạng thái sự vụ PHẢI đi qua hàm chuyển trạng thái trung tâm của
  `cuunan.domain.state_machine`, nơi kiểm tra danh sách chuyển hợp lệ và bất biến I1–I7. KHÔNG ĐƯỢC
  gọi thẳng một bước hay gán trực tiếp trường trạng thái (AG5).
- Chỉ phần việc song song được (trích xuất từng tin, đối chứng từng nguồn) mới được tách thành worker;
  quyết định gắn chặt nhau (ưu tiên, phân công, tuyến) đặt ở quy tắc và solver.
- Trạng thái đồ thị PHẢI được lưu qua checkpointer (SQLite cho demo, Postgres cho thí điểm) để chạy
  tiếp được sau `interrupt()` hoặc sau lỗi.

**Lý do.** Hệ đa tác tử lợi tới +80,8% trên việc song song được nhưng hại tới −70% trên việc tuần tự
(Kim và cs., arXiv:2512.08296); khoảng 44% lỗi đa tác tử thuộc thiết kế hệ thống (MAST,
arXiv:2503.13657). Quy trình cứu nạn là chuỗi tuần tự có trách nhiệm pháp lý. Xem ADR-0001.

**Spec và plan chứng minh bằng:** spec liệt kê các trạng thái và chuyển trạng thái mà tính năng chạm
tới; plan chỉ rõ nút đồ thị nào gọi `transition()` và có kiểm thử cho chuyển không hợp lệ.

### IV. LLM không quyết định ưu tiên hay điều động

- Mức ưu tiên cuối cùng PHẢI do quy tắc tất định và công thức đa tiêu chí công khai quyết định, có
  sàn P1 và ngưỡng từ chối; phân công và tuyến PHẢI do solver quyết định (VROOM ở MVP, OR-Tools hoặc
  Valhalla sau đó) (AG2).
- LLM chỉ được: trích xuất trường có kiểu; phân xử cặp gộp ở vùng biên; dịch chỉ thị của chỉ huy thành
  tham số solver; viết lý do có trích `evidence_ids`; viết văn sitrep từ số liệu đã tính sẵn.
- Số liệu trong báo cáo PHẢI lấy từ kho dữ liệu; KHÔNG ĐƯỢC để LLM đếm hay ước lượng số liệu.
- Trọng số, ngưỡng và phiên bản bộ quy tắc PHẢI được ghi kèm mỗi `TriageDecision`
  (`ruleset_version`, `model_version`).

**Lý do.** LLM áp phân loại START chỉ đúng 63,9%, phân loại thừa 32,9% và dao động 25 điểm theo prompt
(Franc và cs., JMIR 2024). Chỉ kiểm tra giá trị hàm mục tiêu sẽ bỏ sót ràng buộc bị thêm hoặc bị
thiếu (VRPCoder, arXiv:2606.04816). Xem ADR-0003 và ADR-0004.

**Spec và plan chứng minh bằng:** spec có mục "Vai trò của LLM" nói rõ LLM làm gì và không làm gì;
plan chỉ ra thành phần tất định quyết định; có kiểm thử khẳng định thay đổi văn bản lý do của LLM không
làm đổi `category` hay `assignments`.

### V. Cổng chính sách dạng mã trước mọi tác dụng phụ

- Mọi tác dụng phụ ra bên ngoài (gửi tin, giao nhiệm vụ, xuất sitrep hay CAP) PHẢI được biểu diễn
  thành `ProposedAction`, đi qua Policy Guardian (`cuunan.policy`) để nhận `PolicyVerdict`
  (`CHO_PHEP`, `HOI_NGUOI`, `CHAN`) kèm mã luật, và PHẢI đặt **sau** `interrupt()` hoặc dùng mẫu tin
  đã duyệt (AG3).
- Tác dụng phụ PHẢI có khóa idempotency, vì khi tiếp tục sau `interrupt()` nút LangGraph chạy lại từ
  đầu.
- Luật chính sách là mã Python có phiên bản, có kiểm thử pytest cho cả ba kết quả, và chỉ thay đổi
  qua pull request có duyệt. Văn bản người dân luôn là dữ liệu, KHÔNG BAO GIỜ là chỉ thị; LLM không
  được cấp công cụ gửi tin hay ra lệnh trực tiếp.

**Lý do.** Lá chắn quy tắc chạy ngoài mô hình ngăn phần lớn thực thi không an toàn với chi phí
mili-giây (AgentSpec, arXiv:2503.18666; Agent-C, arXiv:2512.23738). Tài liệu LangGraph ghi rõ nút chạy
lại sau khi tiếp tục, nên tác dụng phụ trước `interrupt()` sẽ bị lặp.

**Spec và plan chứng minh bằng:** danh sách loại `ProposedAction` mà tính năng sinh ra; mã luật áp
dụng; kiểm thử cho phép, chặn và hỏi người; kiểm thử chạy lại nút sau `interrupt()` không gửi hai lần.
Luật mới thêm theo skill `them-luat-chinh-sach`.

### VI. Nhật ký quyết định chỉ ghi thêm, nối chuỗi băm

- Mọi chuyển trạng thái và mọi quyết định (đề xuất của hệ thống, phê duyệt, ghi đè, kết quả chính
  sách) PHẢI sinh đúng một `DecisionLogEntry` (I7), chứa tác nhân, thời điểm, băm đầu vào, phiên bản mô
  hình và bộ quy tắc, `approver_id` khi có, `prev_hash` và `hash`.
- Nhật ký KHÔNG ĐƯỢC sửa hay xóa. Kho lưu PHẢI chặn cập nhật và xóa; hàm kiểm chứng chuỗi PHẢI phát
  hiện được mọi bản ghi bị sửa, chèn hoặc xóa.
- Nhật ký KHÔNG ĐƯỢC chứa dữ liệu cá nhân thô; chỉ chứa băm hoặc khóa tham chiếu.

**Lý do.** Đây là phần "hệ thống chứng minh" của nguyên tắc I, là nghĩa vụ ghi log với AI rủi ro cao,
và là nền cho phát lại, kiểm toán và đánh giá. Xem ADR-0008.

**Spec và plan chứng minh bằng:** bảng quyết định mà tính năng ghi (`action`, tác nhân, trường bắt
buộc); kiểm thử khẳng định số bản ghi đúng bằng số chuyển trạng thái và chuỗi vẫn hợp lệ sau thao tác.

### VII. Offline-first và trung thực về nguồn kết quả

- Lát cắt demo PHẢI chạy đầu–cuối khi không có mạng (AG7): LLM cục bộ qua Ollama (`gemma4:e4b`), bản đồ
  PMTiles phục vụ cục bộ, ma trận thời gian và tuyến tính sẵn, kết quả mô hình được đệm theo băm của
  prompt và đầu vào.
- Mọi kết quả hiển thị PHẢI mang nhãn nguồn `live`, `cached` hoặc `rules`, và nhãn chế độ vận hành
  `ONLINE`, `DEGRADED` hoặc `OFFLINE`, nhìn thấy được trên giao diện.
- Khi quá tải hoặc mất mạng, hệ thống được phép chậm đi nhưng KHÔNG ĐƯỢC bỏ tin và KHÔNG ĐƯỢC tắt bất
  biến an toàn. Thứ tự xuống cấp được định sẵn (đề án mục 4.5).
- Con số chưa đo PHẢI gắn nhãn `[Mục tiêu]` (AG8). Không công bố số đo hiệu năng khi chưa có tập kiểm
  thử đóng băng.

**Lý do.** Lũ cắt điện và mạng đúng lúc cần hệ thống nhất; mạng hội trường không đáng tin. Trình bày
mục tiêu như kết quả là rủi ro uy tín lớn nhất trước hội đồng. Xem ADR-0006.

**Spec và plan chứng minh bằng:** mục "Hành vi theo chế độ" mô tả tính năng ở ONLINE, DEGRADED và
OFFLINE; kiểm thử OFFLINE chạy với mạng bị chặn; mọi chỉ tiêu trong spec ghi rõ là `[Mục tiêu]`.

### VIII. Quyền riêng tư và tách dữ liệu cá nhân

- Tin gốc và dữ liệu cá nhân (số điện thoại, họ tên, địa chỉ, tình trạng sức khỏe) PHẢI được tách
  vào kho riêng ngay ở cổng tiếp nhận. Các bước AI chỉ thấy `contact_ref`.
- KHÔNG ĐƯỢC gửi dữ liệu cá nhân thật ra API nước ngoài (AG6); phải che hoặc tách trước khi gọi LLM
  đám mây. Số liên lạc chỉ hiện cho bàn trực và đội được giao.
- Dữ liệu trong repo (`data/`, `eval/`) PHẢI là dữ liệu tổng hợp hoặc đã có văn bản đồng ý. Không
  commit `.env*`, khóa bí mật hay các file PII bị `.gitignore` loại trừ.
- Thiết kế lưu giữ PHẢI cho phép xóa hoặc ẩn danh dữ liệu cá nhân sau thời hạn cấu hình.

**Lý do.** Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và NĐ 356/2025 về chuyển dữ liệu ra nước ngoài;
API Claude chỉ có tùy chọn lưu trú suy luận ở Mỹ. Hook `scan_pii.py` cảnh báo khi dữ liệu có dáng PII.

**Spec và plan chứng minh bằng:** bảng trường dữ liệu có đánh dấu PII; đường đi của dữ liệu cá nhân;
kiểm thử khẳng định payload gửi ra LLM đám mây không chứa số điện thoại hay họ tên.

### IX. Chính sách giấy phép

- Mã sản phẩm (`backend/`, `web/`) chỉ dùng phụ thuộc MIT, Apache-2.0, BSD hoặc PostgreSQL License.
  KHÔNG ĐƯỢC thêm phụ thuộc AGPL, GPL, SSPL, BSL, Elastic License hay phi thương mại (NC).
- Thành phần GPL như PostGIS chỉ chạy nguyên bản như phần mở rộng hoặc dịch vụ riêng, không sửa và
  không nhúng vào mã sản phẩm.
- Dữ liệu CC BY-NC-SA (CrisisMMD, HumAID, CrisisBench, MEDIC, ViLexNorm) chỉ nằm trong `eval/`.
- Mỗi phụ thuộc mới PHẢI được ghi tên, phiên bản, giấy phép và lý do vào `docs/KHAI-BAO-SU-DUNG-AI.md`.

**Lý do.** BTC có quyền kiểm tra mã nguồn; vi phạm giấy phép là rủi ro loại khỏi cuộc thi và rủi ro
thương mại hóa sau này. Danh sách không dùng ở báo cáo mục 7.5. Xem ADR-0007.

**Spec và plan chứng minh bằng:** plan có bảng phụ thuộc mới kèm giấy phép SPDX; không dòng nào thuộc
nhóm bị cấm trong `backend/` hoặc `web/`.

### X. Tính nguyên gốc

- Dự án chỉ tham khảo **ý tưởng** của dự án "Aegis: Autonomous Multi-Agent Crisis Command" (đã đoạt
  giải, của người khác, mã không có giấy phép). KHÔNG ĐƯỢC sao chép, dịch hay viết lại sát mã, giao
  diện, kịch bản dữ liệu, tên tác tử hoặc thuật ngữ riêng của dự án đó, kể cả "Protocol Zero",
  "Spotlight Protocol" và "Civilian-to-Command".
- Mọi mã trong repo do đội viết, có thể với hỗ trợ của AI. Mỗi lần dùng AI đáng kể PHẢI được ghi vào
  `docs/KHAI-BAO-SU-DUNG-AI.md`.
- Lịch sử Git là bằng chứng nguyên gốc: commit nhỏ, thường xuyên; không squash toàn bộ lịch sử.

**Lý do.** Thể lệ HUIT SSIIC 2026 cấm sản phẩm đã đoạt giải và cấm đạo văn (báo cáo mục 3.5).

**Spec và plan chứng minh bằng:** spec không dùng thuật ngữ cấm; tasks có bước cập nhật khai báo AI.

### XI. Kiểm thử trước và định nghĩa hoàn thành

- Kịch bản chấp nhận (Given/When/Then) trong spec PHẢI được chuyển thành kiểm thử trước khi viết mã
  hiện thực; kiểm thử phải thất bại trước khi mã được viết.
- Một tính năng chỉ được coi là hoàn thành khi: có schema; có kiểm thử pytest (và Playwright nếu có
  giao diện); có ít nhất một ca promptfoo nếu dùng LLM; có ghi nhật ký quyết định nếu ra quyết định;
  chạy được ở chế độ OFFLINE; đã cập nhật `docs/KHAI-BAO-SU-DUNG-AI.md`.
- Bất biến I1–I7 PHẢI có kiểm thử tự động, NÊN có kiểm thử thuộc tính cho máy trạng thái.
- Ca hỏng PHẢI được báo cáo cạnh kết quả tốt; tập kiểm thử đóng băng không được dùng để chỉnh prompt.

**Lý do.** Kiểm thử, đặc tả và nhật ký là thứ phân biệt sản phẩm với bản "vibe coding" vài giờ
(báo cáo mục 7.7); khoảng 20 ca kiểm thử từ ngày đầu là thực hành được khuyến nghị cho hệ tác tử.

**Spec và plan chứng minh bằng:** mỗi kịch bản chấp nhận có mã kiểm thử tương ứng trong `tasks.md`;
tasks đặt việc viết kiểm thử trước việc hiện thực.

### XII. Tiếng Việt trước

- Giao diện, thông điệp lỗi hiển thị cho người dùng và tài liệu PHẢI viết bằng tiếng Việt có dấu,
  câu ngắn, dễ hiểu. Mã, tên biến và commit message viết bằng tiếng Anh; mã trạng thái nghiệp vụ có
  thể giữ tiếng Việt không dấu (`DE_XUAT`, `DA_DUYET`, `CHO_NGUOI_DUYET`).
- Đầu vào tiếng Việt thực địa (không dấu, teencode, giọng ba miền, tên đơn vị hành chính trước và sau
  1/7/2025) là trường hợp chính, không phải ngoại lệ.
- Tin gửi người dân PHẢI dùng mẫu đã duyệt, mang nhãn "tin tự động" và không hứa giờ đến khi đội chưa
  lên đường. Giao diện công dân NÊN đạt WCAG 2.2 mức AA.

**Lý do.** Người dùng chính là cán bộ xã và người dân, nhiều người lớn tuổi; người dân sẽ còn dùng tên
huyện, tỉnh cũ nhiều năm. Luật AI yêu cầu minh bạch khi người dân tương tác với hệ thống tự động.

**Spec và plan chứng minh bằng:** spec có ví dụ đầu vào không dấu, teencode hoặc tên cũ trong kịch bản
chấp nhận; mọi chuỗi giao diện trong spec viết bằng tiếng Việt có dấu.

## Ràng buộc kỹ thuật và phạm vi

**Ngăn xếp đã chốt cho GĐ0 và GĐ1** (chi tiết và lý do ở `docs/adr/`):

| Lớp | Lựa chọn |
|---|---|
| Điều phối | LangGraph 1.3 (`StateGraph`, `interrupt()`, checkpointer SQLite, sau đó Postgres). Chỉ một khung điều phối |
| Backend | Python 3.12, uv, gói `cuunan` ở `backend/src/cuunan/`, FastAPI + SSE, Pydantic v2 |
| Lưu trữ | Giao diện repository; bộ nhớ và SQLite cho demo; Postgres + PostGIS + pgvector cho thí điểm |
| Frontend | Next.js + TypeScript + shadcn/ui + MapLibre GL + PMTiles cục bộ, ở `web/` |
| Địa chỉ | `vietnamadminunits` và `vietnamese-provinces-database` (MIT) |
| Phân công | VROOM (pyvroom) trên ma trận OSRM tính sẵn; Valhalla `exclude_polygons` từ GĐ1 |
| LLM | Mô hình nhỏ đám mây khi ONLINE; Ollama `gemma4:e4b` khi OFFLINE |
| Kiểm thử | pytest, promptfoo (`eval/`), Playwright |

**Bố cục mã.** `backend/src/cuunan/` gồm `domain/` (enums, models, state_machine), `nlp/`, `geo/`,
`extraction/`, `fusion/`, `triage/`, `dispatch/`, `policy/`, `ledger/`, `reports/` (sitrep, CAP 1.2),
`graph/` (pipeline LangGraph có interrupt), `store/`, `replay/`, `api/` (FastAPI + SSE); `web/` là bàn
trực xã; `data/` chứa kịch bản phát lại và dữ liệu tham chiếu; `eval/` chứa promptfoo và tập đóng băng;
`infra/` chứa docker-compose và SQL; `.github/` chứa CI. Bản đồ mô-đun ở `docs/kien-truc/README.md`.

**Giai đoạn.** GĐ0 là lát cắt dọc cho Vòng Loại ngày 12/12/2026; GĐ1 là nguyên mẫu có đo đạc cho Chung
kết ngày 08/01/2027; GĐ2 trở đi là thí điểm sau cuộc thi. Spec PHẢI ghi rõ phần nào thuộc giai đoạn nào.
Năm thứ không bao giờ cắt khỏi GĐ0: gộp trùng, ưu tiên có lý do, nút duyệt của người, nhật ký, bản đồ.
Danh mục tính năng ở `docs/FEATURES.md`.

## Quy trình phát triển và cổng kiểm tra hiến pháp

**Luồng Spec Kit.** Mỗi tính năng trong `docs/FEATURES.md` thành một spec:
`/speckit-specify` → `/speckit-clarify` → duyệt spec → `/speckit-plan` → `/speckit-tasks` →
`/speckit-analyze` → `/speckit-implement`. Spec nằm ở `specs/NNN-ten-ngan/`.

**Constitution Check.** Mục "Constitution Check" trong `plan.md` PHẢI liệt kê đủ 12 cổng dưới đây, mỗi
cổng ghi `ĐẠT`, `KHÔNG ÁP DỤNG` (kèm lý do) hoặc `VI PHẠM` (kèm biện minh ở *Complexity Tracking* và
người duyệt). Plan có cổng `VI PHẠM` chưa được trưởng nhóm duyệt thì không được chuyển sang tasks.
Cổng được kiểm lại sau khi thiết kế xong (Phase 1).

| Cổng | Nguyên tắc | Câu hỏi phải trả lời "có" | Bằng chứng tối thiểu trong spec/plan |
|---|---|---|---|
| CC-01 | I | Mọi hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | Bảng hành động, vai trò, điểm `interrupt()`; kiểm thử thiếu `approver_id` |
| CC-02 | II | Mọi bàn giao là hợp đồng Pydantic có validator ngữ nghĩa? | Tên hợp đồng vào/ra; `data-model.md`; kiểm thử đầu ra sai nghĩa |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()` của máy trạng thái? | Danh sách chuyển trạng thái chạm tới; kiểm thử chuyển không hợp lệ |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | Mục "Vai trò của LLM"; kiểm thử LLM không đổi được quyết định |
| CC-05 | V | Mọi tác dụng phụ đi qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | Loại `ProposedAction`, mã luật; kiểm thử ba kết quả và chạy lại |
| CC-06 | VI | Mọi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | Bảng `action` được ghi; kiểm thử đếm bản ghi và `verify()` |
| CC-07 | VII | Chạy được OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có `[Mục tiêu]`? | Mục "Hành vi theo chế độ"; kiểm thử không mạng |
| CC-08 | VIII | Không có dữ liệu cá nhân thô đi ra API nước ngoài hay vào nhật ký? | Bảng trường PII; kiểm thử payload LLM |
| CC-09 | IX | Không phụ thuộc mới nào thuộc nhóm giấy phép bị cấm? | Bảng phụ thuộc kèm SPDX; dòng mới trong khai báo AI |
| CC-10 | X | Không dùng mã, dữ liệu hay thuật ngữ của công trình tham khảo; đã khai báo AI? | Rà thuật ngữ; task cập nhật khai báo |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | Ánh xạ kịch bản → kiểm thử trong `tasks.md` |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | Ví dụ không dấu, teencode, tên cũ trong spec |

**Cổng chất lượng khi gộp mã.** Pull request vào nhánh chính PHẢI: qua `uv run pytest`, `ruff`,
`pre-commit` (gitleaks); qua promptfoo nếu đổi prompt hoặc mô hình; không làm vỡ bất biến nào; được ít
nhất một thành viên khác duyệt. Không có thay đổi "nóng" prompt, mô hình hay bộ luật ngoài quy trình này.

## Quản trị

- Hiến pháp có hiệu lực cao nhất đối với spec, plan, tasks và mã. `AGENTS.md`, `CLAUDE.md` và các skill
  dự án là hướng dẫn thao tác, PHẢI được cập nhật khi hiến pháp đổi.
- Sửa đổi PHẢI đi qua pull request chỉ sửa file này (và các file cần đồng bộ), kèm *Sync Impact Report*
  ở đầu file trong lúc duyệt, và được trưởng nhóm cùng ít nhất một thành viên khác chấp thuận. Sync
  Impact Report được xóa trước khi gộp.
- Phiên bản theo semver: MAJOR khi bỏ hoặc định nghĩa lại một nguyên tắc; MINOR khi thêm nguyên tắc,
  thêm cổng hoặc mở rộng đáng kể; PATCH khi sửa câu chữ, không đổi nghĩa.
- Rà soát tuân thủ: mỗi spec được duyệt theo bảng Constitution Check trước khi giao việc; toàn bộ hiến
  pháp được rà lại trước mỗi mốc giai đoạn (12/12/2026 và 08/01/2027).
- Quyết định kiến trúc có tác động dài hạn PHẢI được ghi thành ADR ở `docs/adr/`; ADR không được mâu
  thuẫn với hiến pháp, nếu cần thì sửa hiến pháp trước.

**Phiên bản (Version)**: 1.0.0 | **Phê chuẩn (Ratified)**: 2026-12-09 | **Sửa đổi lần cuối (Last Amended)**: 2026-12-09
