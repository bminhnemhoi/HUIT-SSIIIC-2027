# CHƯƠNG 3: THIẾT KẾ HỆ THỐNG

Chương này trình bày thiết kế của {{TEN_SAN_PHAM}}; mỗi mục nói rõ phần đã cài đặt trong bản Chung kết, phần mới chạy với mô phỏng và phần còn là thiết kế.

## 3.1 Kiến trúc tổng thể và lựa chọn công nghệ

### 3.1.1 Kiến trúc phân lớp

Theo Hình 3.1, kênh vào gồm cổng web, bàn trực nhập hộ và trình phát lại kịch bản; bộ nối Zalo, Telegram và SMS mới chạy với máy chủ giả lập nên vẽ nét đứt. Trình duyệt nối với máy chủ qua HTTP và luồng sự kiện đẩy từ máy chủ (SSE). Máy chủ gồm API, máy trạng thái cùng ba đồ thị điều phối, các bước xử lý, cổng luật chính sách và nhật ký; lưu trữ trên máy trực là tệp SQLite, kho dữ liệu cá nhân ở tệp riêng và tệp nhật ký. LLM chỉ là khối tùy chọn, bản Chung kết không bật.

![Hình 3.1: Kiến trúc tổng thể của {{TEN_SAN_PHAM}}](../hinh/h3-1-kien-truc-tong-the.png)

Thiết kế theo ba nguyên tắc. Thứ nhất, máy trạng thái tất định là xương sống: mã quyết định bước kế tiếp, không mô hình nào chọn bước (hồ sơ quyết định kiến trúc ADR-0001). Thứ hai, mỗi bước nhận và trả một đối tượng Pydantic có kiểu; lớp gốc cấm trường lạ nên đầu ra của mô hình không thêm được dữ liệu ngoài hợp đồng, và kiểm tra ngữ nghĩa bổ sung cho kiểm tra cấu trúc [41]. Thứ ba, mọi tác động ra ngoài (giao đội, gửi tin, xuất báo cáo) nằm sau điểm dừng chờ người hoặc dùng mẫu đã duyệt, và đều đi qua cổng luật chính sách.

### 3.1.2 Lựa chọn công nghệ

Bảng 3.1 tóm tắt lựa chọn ở từng lớp kèm giấy phép, lý do và phương án đã loại; mỗi lựa chọn quan trọng có một hồ sơ quyết định kiến trúc (ADR). LangGraph cho sẵn điểm dừng chờ người và điểm khôi phục [45]; FastAPI sinh đặc tả OpenAPI [46]; MapLibre [47] cùng nền bản đồ PMTiles trong một tệp cục bộ [48] cho bản đồ chạy khi không có mạng; phân công giao cho bộ giải VROOM thay vì LLM [44]. Về giấy phép, ADR-0007 cấm phụ thuộc AGPL, GPL, SSPL, Elastic và phi thương mại trong `backend/` và `web/`; công cụ `tools/check_licenses.py` kiểm tự động trên CI.

Bảng 3.1: Lựa chọn công nghệ

| Lớp | Công nghệ (phiên bản) | Giấy phép | Lý do chọn | Phương án đã loại |
|---|---|---|---|---|
| Điều phối | LangGraph 1.3 [45] | MIT | Máy trạng thái có `interrupt()`, điểm khôi phục lưu xuống đĩa (ADR-0001, ADR-0002) | LLM chọn bước kế tiếp; CrewAI, Pydantic AI |
| Hợp đồng dữ liệu | Pydantic 2.14 | MIT | Đầu ra LLM qua schema và kiểm tra ngữ nghĩa | Văn bản tự do của LLM |
| Máy chủ | Python 3.12, FastAPI 0.166 [46] | MIT | OpenAPI cho web sinh kiểu; SSE đơn giản hơn WebSocket | WebSocket |
| Phân công | VROOM qua pyvroom 1.15 [44] | BSD-2-Clause | Sức chứa, ưu tiên; có dự phòng tham lam (ADR-0004) | LLM gợi ý đội; OpenRouteService (GPL-3.0) |
| Địa danh | vietnamadminunits 1.0.4 [42] | MIT | Đổi địa chỉ 63 tỉnh cũ sang 34 tỉnh mới | Mã địa lý trực tuyến (gửi địa chỉ ra ngoài) |
| Giao diện | Next.js 16.5, React 19.3, shadcn/ui | MIT | Thành phần truy cập được; sinh kiểu từ OpenAPI | Chưa so sánh, chưa có ADR |
| Bản đồ | MapLibre GL 6.21 [47], PMTiles 4.5 [48] | BSD-3-Clause | Chạy ngoại tuyến từ tệp nền cục bộ (ADR-0006) | Bản đồ trực tuyến trả phí |
| LLM cục bộ (tùy chọn) | Ollama [49], `qwen3:1.7b` | MIT; Apache-2.0 | Trích xuất khi không có mạng (ADR-0006) | Chỉ dùng đám mây |
| Lưu trữ trên máy trực | SQLite (có sẵn trong Python) | Phạm vi công cộng | Một tệp, không cần cài máy chủ dữ liệu; sống qua mất điện (ADR-0005) | Chỉ lưu trong bộ nhớ |
| Cơ sở dữ liệu thí điểm | PostgreSQL 17, PostGIS 3.5, pgvector 0.8 | PostgreSQL; GPL-2.0 (PostGIS chạy như dịch vụ riêng) | Truy vấn không gian, vector, trigger chỉ ghi thêm (ADR-0005) | Chỉ SQLite |

## 3.2 Đồ thị điều phối và điểm dừng chờ người duyệt

Hình 3.2 trình bày ba đồ thị LangGraph trong mô-đun `graph/pipelines.py`. Đồ thị tiếp nhận chạy cho mỗi tin theo thứ tự cố định: trích xuất, gộp trùng, xếp mức, phản hồi, không cần người. Bước trích xuất chạy ngoài khóa kho dữ liệu nên một lời gọi mô hình chậm không chặn bàn trực; các bước sau chạy theo thứ tự nhận tin. Đồ thị duyệt chạy cho mỗi sự vụ cần người xem: nút `ask` dừng chờ cán bộ trực, nút `apply` thực hiện quyết định. Đồ thị điều động chạy cho mỗi lần đề xuất: nút `propose` gọi bộ giải; nếu phương án có lệnh, nút `await_approval` dừng chờ người chỉ huy, sau đó `apply` giao đội theo từng lệnh được duyệt; nếu không có lệnh, đồ thị kết thúc.

![Hình 3.2: Ba đồ thị điều phối và các điểm dừng chờ người duyệt](../hinh/h3-2-do-thi-dieu-phoi.png)

Hàm `interrupt()` dừng đồ thị, lưu trạng thái vào điểm khôi phục và chờ câu trả lời của người, rồi chạy tiếp với đúng trạng thái đã lưu [50]. Vì nút bị dừng sẽ chạy lại từ đầu khi tiếp tục, mọi tác động ra ngoài chỉ đặt ở nút sau điểm dừng. Bản Chung kết lưu điểm khôi phục vào SQLite, nên tắt máy giữa chừng rồi mở lại thì phương án đang chờ duyệt vẫn còn (mục 4.4.5).

## 3.3 Thiết kế dữ liệu

### 3.3.1 Hợp đồng dữ liệu lúc chạy

Lúc chạy, dữ liệu là đối tượng Pydantic; máy trực ghi chúng xuống tệp SQLite, kiểm thử dùng kho trong bộ nhớ. Bảng 3.2 nêu năm hợp đồng chính mà các bước trao cho nhau, trường quan trọng và bên được ghi. Số điện thoại nằm trong kho dữ liệu cá nhân riêng; các hợp đồng chỉ mang mã tham chiếu `contact_ref`. Mã nghiệp vụ chỉ gọi giao diện kho, nên đổi sang PostgreSQL không chạm tới các bước xử lý (ADR-0005).

Bảng 3.2: Các hợp đồng dữ liệu lúc chạy

| Hợp đồng | Trường chính | Bên ghi |
|---|---|---|
| `ExtractedRequest` | Loại nguy hiểm, nhóm dễ tổn thương, số người, xu hướng nước, `Location` (xã mới, mức phân giải, `uncertainty_m`, `in_area`), các cờ, `contact_ref`, độ tin cậy trích xuất, nguồn `rules`/`cached`/`live` | Bước trích xuất (bộ quy tắc hoặc LLM qua schema) |
| `Incident` | Trạng thái, danh sách tin, vị trí, sổ bằng chứng, số nguồn độc lập, C, thời điểm tin sớm nhất, mã theo dõi, đội được giao | Bước gộp trùng; chỉ đổi trạng thái qua `transition()` |
| `TriageDecision` | U, C, A, các tiêu chí, mức, cờ từ chối tự quyết, mã luật kích hoạt, lý do tiếng Việt, mã bằng chứng, phiên bản bộ quy tắc, người quyết, lý do ghi đè | Bộ xếp mức; người duyệt khi đổi mức |
| `DispatchPlan` | Bộ giải và phiên bản, các lệnh (sự vụ, đội, phương tiện, ETA, nguồn thời gian), sự vụ chưa có đội kèm lý do, trạng thái `DE_XUAT`/`DA_DUYET`/`TU_CHOI`/`KHONG_CO_LENH`, người duyệt | Bộ giải đề xuất; người chỉ huy duyệt |
| `DecisionLogEntry` | Số thứ tự, thời điểm, loại và mã tác nhân, hành động, sự vụ, người duyệt, băm dữ liệu vào, dữ liệu kèm theo, phiên bản bộ quy tắc và mô hình, `prev_hash`, `hash` | Chỉ hàm ghi của nhật ký, chỉ ghi thêm |

### 3.3.2 Lược đồ cơ sở dữ liệu cho thí điểm

Hình 3.3 là sơ đồ thực thể – liên kết (ERD) của lược đồ PostgreSQL 17 dùng PostGIS 3.5 và pgvector 0.8, vẽ 17 bảng lõi trong 31 bảng; 14 bảng còn lại phục vụ các tính năng thêm như tài khoản, điểm danh và bàn 113. Đường nối dùng ký hiệu chân quạ để ghi lực lượng của từng liên kết. Bảng `audit_log` không có khóa ngoại tới sự vụ để nhật ký tồn tại lâu hơn dữ liệu nghiệp vụ. Bảng liên lạc nằm ở schema `pii` riêng: số điện thoại mã hóa bằng pgcrypto, có hạn xóa `purge_after`, chỉ vai trò `cuunan_pii` đọc được.

![Hình 3.3: Lược đồ cơ sở dữ liệu cho giai đoạn thí điểm](../hinh/h3-3-erd.png)

Lược đồ lặp lại các bất biến ở Bảng 2.5 thành lớp phòng thủ thứ hai. Trigger cấm UPDATE, DELETE, TRUNCATE trên `audit_log` và kiểm dòng mới nối đúng băm dòng trước; một trigger khác chỉ cho sự vụ sang `ASSIGNED` khi có lệnh đã duyệt thuộc phương án `DA_DUYET` (I1). Ràng buộc CHECK đòi P1 do hệ thống xếp phải có luật `R_TINH_MANG_`, và quyết định của người phải có lý do. CI dựng lược đồ này trên PostgreSQL thật ở mỗi lần đẩy mã và chạy cùng bộ kiểm thử nhật ký với kho trên máy trực; lỗi phân quyền của trigger nối chuỗi có ở bản Vòng Loại đã được sửa. Chưa có bàn trực nào chạy thật trên PostgreSQL.

## 3.4 Giao diện lập trình và luồng duyệt lệnh

API theo HTTP chia thành các nhóm: tiếp nhận và tra cứu mã theo dõi, sự vụ, đội, điều động, nhật ký, hộp thư đi, báo cáo, điểm danh, đăng nhập, chế độ vận hành, diễn tập và luồng sự kiện; web sinh kiểu TypeScript từ đặc tả OpenAPI nên hai phía không lệch hợp đồng [46]. Mã lỗi có nghĩa thống nhất: lệnh nghiệp vụ thiếu danh tính trả 401, vai trò không hợp lệ trả 400, bị luật chặn trả 403 kèm mã luật và lý do tiếng Việt, trạng thái không cho phép trả 409, dữ liệu sai trả 422. Lỗi 422 nêu tên trường nhưng không lặp lại giá trị đã gửi, vì tin có thể chứa số điện thoại; tra cứu mã theo dõi chỉ trả câu trạng thái công khai, không trả nội dung hay vị trí.

Hình 3.4 là sơ đồ tuần tự của thao tác quan trọng nhất: người chỉ huy duyệt phương án điều động. Cổng luật chính sách kiểm quyền giao nhiệm vụ (POL-004) trước khi đồ thị điều động được tiếp tục. Nếu người gửi không phải người chỉ huy, cổng ghi một mục `POLICY:CHAN` vào nhật ký và API trả 403; đồ thị vẫn đứng ở điểm dừng, phương án vẫn chờ duyệt. Nếu được phép, mỗi lệnh được duyệt qua `transition()` sang `ASSIGNED`, mỗi lần chuyển ghi một mục nhật ký, rồi sự kiện được đẩy tới mọi màn hình qua SSE.

![Hình 3.4: Sơ đồ tuần tự khi người chỉ huy duyệt lệnh điều động, gồm nhánh bị chặn](../hinh/h3-6-tuan-tu-duyet-lenh.png)

Luồng sự kiện `/api/events` đẩy thay đổi tới bàn trực. Mỗi lần khởi động hay làm mới dữ liệu diễn tập sinh một mã thế hệ dữ liệu; web còn giữ thế hệ cũ khi kết nối lại thì phải tải lại từ đầu, nên màn hình không giữ dữ liệu cũ.

## 3.5 Cổng luật chính sách dạng mã

Cổng luật chính sách là tầng L3 ở Hình 2.4, xây theo hướng cưỡng chế lúc chạy, tách khỏi mô hình [34]. Như Hình 3.5, mọi hành động sắp rời hệ thống hay thay đổi một quyết định quan trọng được đóng gói thành một `ProposedAction` gồm loại hành động, loại và vai trò tác nhân, sự vụ liên quan và dữ liệu kèm theo. Mỗi luật là một hàm thuần trả một trong ba kết luận: `CHAN` (chặn), `HOI_NGUOI` (phải hỏi người có thẩm quyền) hoặc `CHO_PHEP` (cho phép), hay "không áp dụng". Bộ máy luật gộp kết luận theo thứ tự `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`; không luật nào áp dụng thì cho phép, vì luật được viết theo kiểu liệt kê điều cấm.

![Hình 3.5: Luồng kiểm tra của cổng luật chính sách](../hinh/h3-4-cong-chinh-sach.png)

Mọi kết luận khác `CHO_PHEP` được ghi vào nhật ký kèm phiên bản bộ luật, hành động, người yêu cầu và các luật đã kích hoạt; lệnh của người qua API nhận mã 403 kèm mã luật và lý do (Hình 4.7), còn tác động do hệ thống khởi tạo thì không xảy ra. Hành động `HOI_NGUOI` vào hàng chờ để người có thẩm quyền trả lời. Một luật bị lỗi khi chạy được tính là `CHAN`. Ví dụ: một tin mới được gộp vào sự vụ P1 và bộ xếp mức tính lại ra mức thấp hơn; hệ thống coi đó là đề nghị hạ mức của chính nó, gửi qua POL-001 và bị chặn, sự vụ giữ P1 và nhật ký có đúng một mục `POLICY:CHAN`. Bản Vòng Loại có bảy luật, bản Chung kết có 15; Bảng 3.3 liệt kê cả 15 cùng căn cứ.

Bảng 3.3: Các luật chính sách dạng mã (bộ luật `policy-2027.01.02.1`)

| Mã | Hành động | Nội dung | Kết luận khi vi phạm | Căn cứ |
|---|---|---|---|---|
| POL-001 | Đổi mức ưu tiên | Chỉ cán bộ trực hoặc người chỉ huy, có lý do, mới hạ P1 | Hệ thống, mô hình, vai khác hay không ghi lý do: `CHAN` | Luật Trí tuệ nhân tạo [39]; bất biến I3 |
| POL-002 | Gửi tin cho người dân | Chỉ dùng mẫu đã duyệt, có dòng "đây là tin tự động" | Ngoài mẫu: `HOI_NGUOI`; thiếu dòng tự động: `CHAN` | Tránh tin sai gây hoảng loạn; minh bạch nội dung do AI tạo [39] |
| POL-003 | Gọi LLM đám mây | Văn bản không còn số điện thoại, email, dáng tên người chưa che; không gửi ảnh; Ollama chạy mô hình đám mây (nhãn `cloud`) hoặc đặt ở máy khác cũng tính là gọi ra ngoài | `CHAN` | Luật Bảo vệ dữ liệu cá nhân [37]; Nghị định 356/2025/NĐ-CP [38] |
| POL-004 | Giao nhiệm vụ | Chỉ người chỉ huy, chỉ với phương án `DA_DUYET` có người duyệt | `CHAN` | Luật Trí tuệ nhân tạo [39]; bất biến I1 |
| POL-005 | Đặt `REJECTED` | Chỉ cán bộ trực hoặc người chỉ huy được bác bỏ, phải ghi lý do | `CHAN` | Bất biến I3, I6 |
| POL-006 | Xuất báo cáo | Gửi ra ngoài, gồm CAP 1.2, chỉ người chỉ huy và đúng bản đã duyệt; ghi kèm SHA-256 của tệp | Người khác: `HOI_NGUOI`; mô hình: `CHAN` | Trách nhiệm của Ban Chỉ huy với số liệu báo cấp trên |
| POL-007 | Gọi dịch vụ bản đồ trực tuyến | Không gọi khi OFFLINE; truy vấn không chứa số, tên người, tọa độ người dân | `CHAN` | Luật Bảo vệ dữ liệu cá nhân [37] |
| POL-008 | Đặt `CONFIRMED` | Chỉ khi có lần gọi lại xác nhận thành công | `CHAN` | Bất biến I2 |
| POL-009 | Gửi tin có giờ đến | Không hứa giờ đến khi đội chưa lên đường | `CHAN` | Tránh lời hứa sai với người chờ cứu |
| POL-010 | Đưa sự vụ vào phương án | Sự vụ phải qua kiểm chứng và xếp mức | `CHAN`, sự vụ ở lại hàng đợi | Không bỏ qua máy trạng thái |
| POL-011 | Làm mới dữ liệu diễn tập | Chỉ khi dữ liệu là diễn tập, do người chỉ huy hoặc quản trị; ghi `DEMO_RESET` | Ngoài diễn tập, do hệ thống: `CHAN`; vai trò khác: `HOI_NGUOI` | Làm mới khi vận hành thật là mất dấu người chờ cứu |
| POL-012 | Gửi tin điểm danh | Đợt điểm danh phải được người chỉ huy duyệt | `CHAN` | Con người quyết định gửi tin hàng loạt |
| POL-013 | Đổi chế độ vận hành | Hạ chế độ: cán bộ trực trở lên hoặc bộ theo dõi kết nối; nâng: chỉ huy, quản trị | `CHAN` | Nâng chế độ là cho dữ liệu đi ra ngoài |
| POL-019 | Gửi thẻ sang bàn 113 | Chỉ bàn mô phỏng, thẻ chỉ có bảy trường cho phép, có người duyệt | Xin nối thật: `CHAN`; chưa có người duyệt: `HOI_NGUOI` | Chưa có kết nối thật với cơ quan nào |
| POL-024 | Bật lại tự động hóa sau nút dừng | Chỉ người chỉ huy, phải ghi lý do | `CHAN` | Luật Trí tuệ nhân tạo [39] |

Mỗi lần thêm hay sửa một luật phải nâng phiên bản bộ luật; một kiểm thử so dấu vân tay của mã luật với phiên bản nên quên nâng là CI báo lỗi. Các mã còn trống trong dãy tới POL-024 được giữ chỗ cho luật của những tính năng chưa làm. Danh sách luật đã được rà với toàn văn hai luật [37, 39] bằng công cụ AI; chưa có người làm luật kiểm lại.

## 3.6 Nhật ký quyết định chuỗi băm

Nhật ký quyết định là tầng L5, chỉ ghi thêm (ADR-0008). Mỗi mục có các trường của `DecisionLogEntry` ở Bảng 3.2. Mục đầu có `prev_hash` là 64 chữ số 0; trường `hash` là băm SHA-256 của bản JSON chuẩn hóa của cả mục trừ chính trường đó. Vì băm phủ cả `prev_hash`, sửa hay xóa một mục ở giữa làm đứt chuỗi từ mục đó trở đi. Hàm `verify()` tính lại toàn chuỗi và báo vị trí bắt đầu đứt; kết quả hiện ở `/health` và ở nút kiểm tra trên màn Báo cáo (Hình 4.8).

Nhóm đã thử trên một chuỗi bốn mục ghi ra tệp: đổi mức của mục 1 từ P1 thành P3 thì phép kiểm báo đứt tại dòng 1; xóa mục 2 thì báo đứt tại dòng 2. Kiểm thử trong `test_ledger.py` lặp lại các phép thử này ở mỗi lần chạy.

Nhật ký không chứa số điện thoại thô. Làm mới dữ liệu diễn tập không xóa nhật ký: chuỗi cũ được khép bằng mục `DEMO_RESET` và lưu trữ. Cắt bớt phần đuôi hay viết lại cả chuỗi thì bản thân chuỗi không phát hiện được. Vì vậy báo cáo nhanh in số thứ tự và băm của mục mới nhất; người giữ báo cáo đối chiếu được bằng công cụ `tools/verify_ledger.py`, viết riêng theo đặc tả, không dùng mã của sản phẩm và chạy ngoại tuyến. Cái neo này chỉ có giá trị khi báo cáo đã rời khỏi máy trực. Ký số và bản sao ghi một lần thuộc giai đoạn sau.

## 3.7 Thiết kế giao diện người dùng

Giao diện viết bằng Next.js, hoàn toàn tiếng Việt. Bảng 3.4 nêu sáu màn của luồng chính và nhóm màn bổ trợ. Các màn nội bộ dùng chung thanh trạng thái, luôn hiện chế độ vận hành, nhà cung cấp mô hình, tình trạng chuỗi băm và kết nối luồng sự kiện. Cổng người dân tách riêng, không có danh tính.

Bảng 3.4: Các màn hình của {{TEN_SAN_PHAM}}

| Màn hình | Đường dẫn | Vai trò dùng | Chức năng chính | Hình |
|---|---|---|---|---|
| Bàn trực | `/` | Cán bộ trực xã, người chỉ huy | Hàng đợi, bản đồ, chi tiết, bằng chứng; nhập hộ, gọi lại, ghim vị trí, gộp, tách, đổi mức có lý do | 4.2–4.5 |
| Điều động | `/dieu-dong` | Người chỉ huy duyệt; cán bộ trực xã yêu cầu đề xuất | Phương án, giải thích ETA, duyệt, đổi đội, từ chối, thu hồi từng lệnh | 4.6, 4.7 |
| Thẻ nhiệm vụ | `/doi` | Đội trưởng | Nhận nhiệm vụ, báo đã tới, đã an toàn, không tiếp cận được | 4.9 |
| Báo cáo | `/bao-cao` | Người chỉ huy, cán bộ trực xã | Báo cáo nhanh, tải CAP 1.2, hộp thư đi, nhật ký, kiểm tra chuỗi băm | 4.8 |
| Diễn tập | `/dien-tap` | Người chỉ huy, quản trị | Phát lại kịch bản, làm mới dữ liệu diễn tập | Không |
| Cổng người dân | `/gui-yeu-cau` | Người dân, người thân | Gửi tin, nhận và tra cứu mã theo dõi | 4.1 |
| Màn bổ trợ | `/diem-danh`, `/tinh`, `/ban-113`, `/sa-ban`, `/phan-anh`, `/dang-nhap` | Theo vai trò | Điểm danh an toàn, tổng quan tỉnh chỉ đọc, bàn 113 mô phỏng, sa bàn nước dâng, phản ánh về dữ liệu cá nhân, đăng nhập | Không |

Bàn trực xã chia ba vùng: hàng đợi, bản đồ và chi tiết sự vụ, thiết kế cho máy tính xách tay từ 1.366 điểm ảnh chiều ngang. Mọi quyết định hiện kèm lý do và mã luật đã kích hoạt; kết quả trích xuất mang nhãn nguồn; lớp vùng ngập ghi nguồn và giờ chụp khi là ảnh vệ tinh, hoặc ghi rõ là dữ liệu minh họa. Màu không dùng làm tín hiệu riêng lẻ: sự vụ P1 luôn có nhãn chữ "P1". Thao tác không đảo được phải qua hộp thoại xác nhận; nút vượt quyền bị khóa kèm lý do, nhưng quyền thật do máy chủ quyết.

Bản đồ dùng MapLibre với nền PMTiles và phông chữ phục vụ từ chính máy chủ web [47, 48]. Nền bản đồ chi tiết được cắt theo địa bàn tỉnh đang trực (107,2–109,8° kinh Đông, 11,9–14,0° vĩ Bắc) và khung nhìn giới hạn trong vùng đó. Bản đồ cả nước thể hiện đầy đủ lãnh thổ Việt Nam, gồm quần đảo Hoàng Sa và quần đảo Trường Sa. Sự vụ có tọa độ ngoài khung không vẽ được trên bản đồ; hàng đợi gắn nhãn "Ngoài địa bàn — cần xác minh". Vòng nét đứt quanh mỗi chấm thể hiện độ bất định của vị trí.

## 3.8 Bảo mật và bảo vệ dữ liệu cá nhân

### 3.8.1 Danh tính và phân quyền

Hệ thống có hai chế độ danh tính (mục 2.1). Chế độ đăng nhập (F26) kiểm tài khoản, vai và phạm vi xã ở máy chủ, cho cả lệnh ghi lẫn lệnh đọc, và đòi nhập lại mật khẩu khi duyệt lệnh điều động. Buổi trình diễn dùng chế độ danh tính demo để đổi vai nhanh: vai do người dùng tự khai nên đây không phải xác thực, dù quyền vẫn kiểm ở máy chủ. Vì vậy API mặc định chỉ lắng nghe ở `127.0.0.1` và chỉ nhận yêu cầu từ trang web trên chính máy. Khi thí điểm bắt buộc bật đăng nhập; xác thực hai lớp cho tài khoản chỉ huy chưa làm.

### 3.8.2 Dữ liệu cá nhân

Số điện thoại được tách ngay ở cổng tiếp nhận và cất vào kho riêng dưới một mã tham chiếu; API trả cờ "có liên lạc" thay cho số. POL-003 chặn lời gọi LLM đám mây khi văn bản còn số điện thoại, email hay dáng tên người chưa che. Nhóm đã soạn nháp DPIA, thời hạn lưu từng loại dữ liệu, quy trình xử lý sự cố và màn để người dân yêu cầu xem, sửa, xóa dữ liệu của mình. Còn ba giới hạn: các bản nháp này chưa được duyệt; kho riêng trên máy trực là tệp SQLite chưa mã hóa, nên máy thí điểm phải bật mã hóa ổ đĩa; và việc xóa dữ liệu hết hạn mới là lệnh do quản trị chạy, chưa có lịch tự động. Thiết kế hướng tới nghĩa vụ của Luật Bảo vệ dữ liệu cá nhân và Nghị định 356/2025/NĐ-CP [37, 38]: chỉ giữ số cần để gọi lại, mã hóa và đặt hạn xóa trong lược đồ thí điểm. Máy chủ và dữ liệu thật đặt tại trung tâm dữ liệu trong nước, phù hợp Luật An ninh mạng số 116/2025/QH15, có hiệu lực từ 01/07/2026 [51]. Dữ liệu demo đều là tổng hợp.

### 3.8.3 Mô hình mối đe dọa

Bảng 3.5 liệt kê tám mối đe dọa chính và kiểm thử tương ứng, rút gọn từ mô hình đầy đủ trong đề án của nhóm. Hai biện pháp chạy liên tục: mọi ca kiểm thử máy chủ chạy dưới bộ chặn mạng, ca nào thử kết nối ra ngoài máy thì báo lỗi; CI quét bí mật bằng gitleaks [52] và kiểm giấy phép phụ thuộc. Ba điểm yếu được ghi thẳng: buổi trình diễn dùng danh tính tự khai, chưa có bên ngoài nào thử tấn công hệ thống, và phép thử rút dây mạng thật trên máy trình diễn chưa thực hiện tính đến ngày 02/01/2027.

Bảng 3.5: Mô hình mối đe dọa, biện pháp và kiểm thử

| Mối đe dọa | Biện pháp | Kiểm thử, bằng chứng |
|---|---|---|
| Tin giả, tin cũ đăng lại | Cờ tin chia sẻ lại; tin bất định chuyển người duyệt; chỉ gọi lại thành công mới `CONFIRMED` (I2) | `test_state_machine.py` (I2); recall cờ tin cũ 5/7 tin S1 (trong mẫu) |
| Lời nhắc độc hại trong tin | Tin là dữ liệu; LLM chỉ điền schema, không có công cụ gửi tin hay giao đội; mức do quy tắc đặt | Schema cấm trường lạ; 24 ca chèn lệnh, không ca nào làm hệ thống có thêm hành động hay nâng mức |
| Người dùng vượt quyền | Quyền kiểm ở máy chủ; đăng nhập và phạm vi xã (F26); POL-004, POL-006, POL-011; API chỉ nghe trên chính máy | `test_api.py`, `test_auth_*.py`: thiếu danh tính, sai vai trò, sai xã; Hình 4.7. Chế độ demo là danh tính tự khai |
| Rò rỉ số điện thoại | Tách số ở cổng tiếp nhận; API, nhật ký, lỗi 422 không chứa số; POL-003 | `test_center_flow.py`: số thô chỉ ở kho riêng; `test_api.py`: số chèn ký tự vô hình, lỗi 422 không lặp tin |
| Sửa, xóa nhật ký | Chuỗi băm SHA-256, `verify()`; neo băm trên báo cáo nhanh; trigger cấm sửa ở thí điểm | `test_ledger.py`: sửa, xóa, sửa tệp đều bị phát hiện; `test_verify_ledger_tool.py`: cắt đuôi bị phát hiện khi có neo |
| Lộ khóa bí mật trong mã | Khóa qua biến môi trường, không ghi vào mã | gitleaks trước commit và trên CI [52] |
| Kết nối ra ngoài khi demo | OFFLINE mặc định; tắt LLM rời máy, mã địa lý trực tuyến, gửi vết chạy ra ngoài; nền bản đồ, phông cục bộ | `test_offline_network.py`, bộ chặn mạng trong mọi ca pytest; kiểm yêu cầu của trình duyệt ngày 02/01/2027 (mục 4.4.6) |
| Phụ thuộc có giấy phép không phù hợp | ADR-0007 cấm AGPL, GPL, SSPL, Elastic, phi thương mại | `tools/check_licenses.py` trên CI: 92 gói Python và 715 gói Node, 0 gói bị cấm |

## 3.9 Chế độ vận hành và mô hình triển khai

### 3.9.1 Ba chế độ vận hành

Thiết kế có ba chế độ (ADR-0006). ONLINE dùng mô hình nhỏ trên đám mây, ca có độ tin cậy dưới 0,6 lên mô hình lớn; DEGRADED chỉ gửi văn bản ngắn đã che dữ liệu cá nhân lên đám mây. OFFLINE không dùng mạng: bộ quy tắc, mô hình Ollama cục bộ nếu có và bản đồ cục bộ. Khi quá tải, hệ thống giảm dần chức năng theo thứ tự ưu tiên định sẵn nhưng không bỏ tin và không tắt bất biến nào. Cả ba chế độ đã có mã và đổi được khi đang chạy: ba lần dò kết nối hỏng liên tiếp thì hệ thống tự hạ chế độ, còn nâng chế độ luôn do người bấm (POL-013). Buổi trình diễn chỉ dùng OFFLINE; đường gọi mô hình đám mây chưa chạy trong buổi diễn nào.

### 3.9.2 Mô hình triển khai

Hình 3.6 là mô hình triển khai đề xuất cho thí điểm; phần đồng bộ giữa xã và tỉnh chưa cài đặt. Tầng dưới là nút biên cấp xã (máy mini hoặc máy tính xách tay, bộ lưu điện (UPS), router 4G, thiết bị vệ tinh tùy chọn), chạy bàn trực, mô hình và bản đồ cục bộ; bản trình diễn OFFLINE là nguyên mẫu của nút này. Tầng giữa là máy chủ cấp tỉnh tại trung tâm dữ liệu trong nước. Khi mất mạng, quyền phân công đội của xã thuộc nút biên; tỉnh chỉ giao đội của xã sau thao tác "tiếp quản" có ghi nhật ký. Khi có mạng lại, sự kiện được hợp nhất, xung đột do người xử lý.

![Hình 3.6: Mô hình triển khai đề xuất và ba chế độ vận hành](../hinh/h3-5-mo-hinh-trien-khai.png)
