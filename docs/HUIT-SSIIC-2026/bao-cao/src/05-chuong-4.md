# CHƯƠNG 4: CÀI ĐẶT VÀ ĐÁNH GIÁ HỆ THỐNG

Chương này mô tả bản Chung kết: phần đã cài đặt, kết quả kiểm thử và các số đo. Mọi số đo đều kèm ngày đo và điều kiện đo; số chưa đo được gắn nhãn [Mục tiêu].

## 4.1 Môi trường và công cụ

Bảng 4.1 liệt kê các thành phần chính của môi trường cài đặt; phiên bản đọc từ tệp khóa phụ thuộc `backend/uv.lock` và `web/pnpm-lock.yaml`. Ollama [49] là thành phần tùy chọn để chạy mô hình ngôn ngữ cục bộ, chỉ được bật khi văn bản ghi rõ. Số đo ở mục 4.4 được thực hiện trên máy tính xách tay Windows 11, chạy trực tiếp bằng uv và pnpm, không dùng Docker.

Bảng 4.1: Môi trường cài đặt

| Thành phần | Công cụ và phiên bản | Vai trò |
|---|---|---|
| Máy chủ | Python 3.12, uv; FastAPI 0.166, Pydantic 2.14, LangGraph 1.3.0; SQLite | API, luồng sự kiện, schema, ba đồ thị có điểm dừng `interrupt()`, lưu trữ trên máy trực |
| Bộ giải, địa danh | pyvroom 1.15.2 (VROOM); vietnamadminunits 1.0.4 | Phương án điều động khởi đầu; đổi đơn vị hành chính cũ sang mới |
| Bộ soát thống kê | Hồi quy logistic chạy bằng NumPy, 118 KB | Đọc lại tin P3, chuyển tin đáng ngờ cho người trực |
| Giao diện, bản đồ | Node.js 24, Next.js 16.5.1, React 19.3.1, TypeScript 5.9.3, shadcn/ui; MapLibre GL JS 6.21, PMTiles 4.5 | Bàn trực, cổng người dân, bản đồ chạy không cần mạng |
| Kiểm thử, chất lượng mã | pytest 9.2, ruff 0.17.6, pyright 1.1.414, ESLint 10, Playwright 1.65.2, promptfoo [53] | Kiểm thử đơn vị, đầu–cuối, kiểu tĩnh, định dạng |
| LLM (tùy chọn) | Ollama, `qwen3:1.7b` | Trích xuất có kiểu; không bật khi trình diễn |
| Quy trình phát triển | Git, Spec Kit 1.4.9 [54], Claude Code | Quản lý mã, đặc tả, trợ lý lập trình (khai báo ở mục 4.6) |

## 4.2 Tổ chức mã nguồn và quy trình phát triển

Mã nguồn nộp kèm báo cáo nằm tại {{LINK_REPO}}, phiên bản trình diễn là commit {{MA_COMMIT}}. Số đo ngày 02/01/2027 chạy trên mã của commit 92343919. Thư mục `backend/src/cuunan/` có 28 gói Python xếp theo các tầng L0–L5 ở Hình 2.4, mỗi gói ứng với một bước hoặc một tính năng; giao diện nằm ở `web/`, dữ liệu tổng hợp ở `data/`, ca đánh giá ở `eval/`. Tài liệu `docs/BAN-DO-MA.md` chỉ ra mỗi bước nằm ở tệp nào, và một kiểm thử bắt buộc trang đó khớp cây mã.

Danh mục của dự án có 42 tính năng (F01–F43, trong đó F39 đã gộp vào F38), mỗi tính năng có một thư mục đặc tả, kế hoạch và danh sách việc theo Spec Kit. Khoảng ba mươi tính năng đã có mã; các tính năng còn lại chủ yếu mới ở mức thiết kế, như ứng dụng hiện trường ngoại tuyến (F29) hay tổng đài tự động nhận cuộc gọi tràn (F31). CI chạy ruff, pyright, pytest và phát lại S1 cho máy chủ; kiểm giấy phép; ESLint, kiểm kiểu và build cho web; quét bí mật bằng gitleaks [52]. Một tính năng chỉ xong khi có schema, kiểm thử, ghi nhật ký nếu ra quyết định, chạy được OFFLINE và đã khai báo sử dụng AI. Công việc chia theo năm vai như Bảng 4.2.

Bảng 4.2: Phân vai và phạm vi chịu trách nhiệm

| Vai | Phạm vi | Tính năng phụ trách | Mô-đun, thư mục chính |
|---|---|---|---|
| Vai A | Trưởng nhóm, pháp lý, khai báo AI, duyệt đặc tả | F28, F43 | `docs/`, `docs/POLICY.md`, tệp khai báo AI |
| Vai B | Máy chủ, điều phối, cổng luật chính sách, điều động | F01–F03, F05, F14–F19, F25, F26, F30, F32, F34, F36 | `domain/`, `ledger/`, `graph/`, `api/`, `policy/`, `dispatch/`, `comms/`, `reports/` |
| Vai C | AI, xử lý ngôn ngữ, gộp trùng, xếp mức, đánh giá | F06, F07, F09–F11, F20, F21, F24, F31, F37, F42 | `nlp/`, `extraction/`, `fusion/`, `triage/`, `eval/` |
| Vai D | Giao diện, bàn trực, bản đồ, địa danh | F08, F12, F13, F23, F29, F33, F38, F40, F41 | `web/`, `geo/` |
| Vai E | Dữ liệu, kịch bản, kiểm thử, triển khai | F04, F22, F27, F35 | `data/`, `replay/`, `infra/`, CI |

## 4.3 Các chức năng đã cài đặt

Mục này đi theo đường của một tin cầu cứu, từ cổng người dân tới nhật ký. Ảnh chụp ngày 02/01/2027 từ bản dựng ở chế độ OFFLINE, sau khi phát lại S1 và gửi thêm hai tin qua cổng người dân. Các ảnh được cắt lấy vùng đang bàn tới để chữ đọc được. Dữ liệu trong ảnh là dữ liệu tổng hợp.

### 4.3.1 Cổng người dân và tiếp nhận

Cổng người dân (`/gui-yeu-cau`) cho người gặp nạn hoặc người thân gõ nơi ở và chuyện đang xảy ra; vai người gửi và số điện thoại là không bắt buộc, còn nút gọi 112 luôn ở đầu trang. Hình 4.1 là một tin không dấu dùng tên xã cũ trước sắp xếp. Sau khi gửi, người dân nhận mã theo dõi (trong ảnh là `NDFZJ4`) cùng dòng nhắc "Đây chưa phải xác nhận cứu hộ". Số điện thoại trong ô riêng hay trong văn bản được tách sang kho riêng ngay khi nhận; văn bản lưu lại thay số bằng "[SĐT]". Cán bộ trực cũng nhập hộ được tin nghe qua điện thoại ngay trên bàn trực.

![Hình 4.1: Cổng người dân – (a) tin dùng tên xã cũ, (b) mã theo dõi được cấp](../hinh/h4-1-cong-nguoi-dan.png)

### 4.3.2 Bàn trực xã

Bàn trực (`/`) chia ba vùng: hàng đợi, bản đồ và chi tiết sự vụ (Hình 4.2). Sau khi phát lại hết S1, hàng đợi có 59 sự vụ: 21 P1 xếp trên cùng, 15 chờ người duyệt, 12 P2 và 11 P3. Bản đồ gom sự vụ thành cụm, vẽ vòng nét đứt thể hiện sai số vị trí; 11 sự vụ chưa có vị trí dùng được thì được đếm riêng, không bị đặt bừa lên bản đồ. Khi chỉ biết tới xã, khung "Nên tìm ở đâu trước" gợi ý phần nên tìm trước theo bản đồ nhà lưu sẵn. Với S1, lớp xanh trên bản đồ là vùng ngập thật do Copernicus EMS (dịch vụ bản đồ khẩn cấp của Liên minh châu Âu) khoanh từ ảnh vệ tinh Sentinel-1 chụp lúc 05:36 ngày 21/11/2025 [60]. Ảnh này có sau gần hết các tin của S1, nên đây là cách nhìn lại sự việc; trong một trận lũ đang diễn ra, ảnh có thể tới muộn hơn nhiều.

![Hình 4.2: Bàn trực xã sau khi phát lại S1 – hàng đợi, bản đồ, chi tiết sự vụ](../hinh/h4-2-ban-truc-tong-quan.png)

Sự vụ tạo từ tin ở Hình 4.1 được đổi từ "Xã Hòa Mỹ Đông, Huyện Tây Hòa, Tỉnh Phú Yên" sang "Xã Hòa Mỹ", tên cũ vẫn hiện để đối chiếu (Hình 4.3). Hai luật `R_TINH_MANG_MAC_KET_NUOC_LEN` và `R_TINH_MANG_TRE_SO_SINH_NUOC` đã khớp nên sự vụ là P1 theo sàn P1. Điểm U được phân rã công khai theo công thức (2.1), với số người n = 4 (ba người và một em bé), nên N = ln 5 / ln 51 ≈ 0,41:

U = 100 × (0,3 + 0,2 + 0,15 × 0 + 0,15 + 0,1 × 0,41 + 0,1) = 79,1

Theo Bảng 2.8, A = 0,3 vì vị trí chỉ ở cấp xã và không có số gọi lại; C = 0,35 vì mới có một nguồn và chưa gọi lại xác minh. Sự vụ này còn được gắn cờ "có thể trùng" với một sự vụ cùng xã, cùng bốn người báo trước đó 28 giờ. Điểm gộp 0,38 chưa tới ngưỡng 0,55 nên hệ thống không tự gộp mà để người trực quyết. Để so sánh, Hình 4.4 là sổ bằng chứng của một sự vụ P1 ở xã Hòa Thịnh đã gộp bốn tin. Một tin là tin chia sẻ lại nên không được tính là nguồn độc lập; còn ba nguồn.

Hình 4.4 cũng cho thấy hệ thống cân bằng chứng bên ngoài ra sao. Ảnh vệ tinh có vùng ngập gần đó, nhưng vị trí của tin mới biết trong khoảng 7,1 km, nên bằng chứng này được ghi lại mà không cộng vào độ tin cậy. Lượng mưa 58,8 mm trong 6 giờ vượt ngưỡng 50 mm [Mục tiêu] nên được cộng, cho C = 0,85. Số mưa là kết quả phân tích lại của mô hình thời tiết do Open-Meteo cung cấp [61], không phải số của trạm đo.

![Hình 4.3: Sự vụ từ tin dùng tên xã cũ – (a) chi tiết sự vụ, (b) lý do xếp mức](../hinh/h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png)

Hình 4.5 là khung chi tiết của tin gửi qua cổng người dân với địa chỉ ở Hà Nội, ngoài tỉnh đang trực. Hệ thống không giải được vị trí dùng được và không đoán: sự vụ ghi "Chưa rõ xã", chờ người duyệt, và khung chi tiết nhắc gọi lại người báo rồi ghim vị trí trên bản đồ.

![Hình 4.4: Sổ bằng chứng – (a) tin báo và vùng ngập, (b) lượng mưa và tin sau](../hinh/h4-4-bang-bang-chung.png)

![Hình 4.5: Tin chưa có vị trí dùng được – hệ thống không tự đoán](../hinh/h4-5-tin-ngoai-dia-ban.png)

### 4.3.3 Điều động và phê duyệt

Màn Điều động (`/dieu-dong`) lập phương án, xếp mọi P1 trước rồi mới tới P2 (Hình 4.6). Với riêng kịch bản S1, phương án có 18 lệnh cho 7 trong 8 đội tổng hợp: 17 lệnh cho P1, 1 lệnh cho P2; 10 sự vụ chưa có đội, gồm 2 P1 và 8 P2. Đội còn lại được giữ cho một P1 đang chờ người xem lại. Trong ảnh có thêm tin gửi từ cổng người dân nên số P1 thiếu đội là 3; màn hình ghi rõ từng nơi thiếu và sinh cảnh báo cho người chỉ huy. Mỗi lệnh ghi thời gian dự kiến đến nơi kèm nguồn: theo bảng đường lưu sẵn với xe, theo ước tính đường chim bay × 1,4 với ca nô. Người chỉ huy đổi đội được cho từng lệnh trước khi duyệt.

![Hình 4.6: Phương án điều động đề xuất, kèm giải thích và ô đổi đội](../hinh/h4-6-phuong-an-dieu-dong.png)

Với vai trò cán bộ trực xã, nút phê duyệt bị khóa; khi vẫn gửi thử lệnh, máy chủ trả 403 kèm mã POL-004, không thay đổi gì và ghi lần chặn vào nhật ký (Hình 4.7). Người chỉ huy duyệt được cả 18 lệnh, và thu hồi được một lệnh đã giao nếu ghi lý do.

![Hình 4.7: Cán bộ trực xã gửi lệnh phê duyệt bị luật POL-004 chặn](../hinh/h4-7-pol-004-chan.png)

### 4.3.4 Nhật ký, báo cáo và diễn tập

Màn Báo cáo (`/bao-cao`) hiện báo cáo nhanh, hộp thư "Tin tự động" gửi người dân theo mẫu, nhật ký quyết định và nút kiểm tra chuỗi (Hình 4.8). Ảnh chụp ở cuối phiên nên có 743 dòng, nhiều hơn 630 mục ở Bảng 4.4. Báo cáo nhanh in số dòng và băm của dòng cuối làm neo (mục 3.6). Tệp CAP 1.2 chỉ xuất được từ bản người chỉ huy đã duyệt (POL-006), mang trạng thái `Exercise` và chỉ tải về máy. Màn Diễn tập phát lại kịch bản và đặt lại dữ liệu theo POL-011: chuỗi cũ khép lại bằng dòng `DEMO_RESET` rồi được lưu trữ nguyên vẹn.

![Hình 4.8: Nhật ký quyết định và kết quả kiểm tra chuỗi băm hợp lệ](../hinh/h4-8-kiem-tra-chuoi-bam.png)

### 4.3.5 Thẻ nhiệm vụ của đội và các phần bổ trợ

Đội trưởng mở thẻ nhiệm vụ (`/doi`) trên điện thoại, bấm nhận nhiệm vụ rồi báo "Đã tới", "Mọi người đã an toàn" hoặc "Không tiếp cận được" (Hình 4.9). Lệnh đã giao mà đội chưa bấm nhận sau 10 phút thì bàn trực được nhắc [Mục tiêu]. Đội trong ảnh là đội mô phỏng.

Các phần bổ trợ đã chạy được nhưng mới ở mức mô phỏng hoặc tự kiểm: điểm danh an toàn theo đợt, gửi theo mẫu và chỉ sau khi người chỉ huy duyệt (F32); sổ trạng thái hộ để thấy nhà nào chưa lên tiếng (F38); bảng tổng quan tỉnh chỉ đọc (F33); bàn 113 mô phỏng (F36); sa bàn nước dâng (F40); ba chế độ vận hành (F19). Giọng nói (F20) và hình ảnh (F21) đã có đường xử lý trên máy nhưng chưa đo với dữ liệu thật, nên không đưa vào phần trình diễn. Chưa làm: nối thật với Zalo, nhà mạng, tổng đài 112 hay 113; đồng bộ nhiều xã lên tỉnh; ứng dụng của đội chạy khi mất sóng; gửi tin trả lời người dân qua kênh thật.

![Hình 4.9: Thẻ nhiệm vụ – (a) nội dung, (b) các nút báo tình hình](../hinh/h4-9-the-nhiem-vu-doi.png)

## 4.4 Kiểm thử và đánh giá

Số đo trong mục này do nhóm tự đo trên dữ liệu tổng hợp, ở chế độ OFFLINE. Kịch bản S1 do nhóm sinh với sự hỗ trợ của AI; nhãn do AI đề xuất, chưa có người rà độc lập (`CHUA_RA_SOAT`). Vì nhóm đã chỉnh quy tắc khi nhìn S1, mọi số trên S1 là số trong mẫu, không phải độ chính xác thực địa. Khoảng tin cậy là khoảng Wilson 95%.

### 4.4.1 Kiểm thử tự động

Bảng 4.3 là lượt CI ngày 02/01/2027 trên commit 92343919. Mỗi luật chính sách có kiểm thử riêng, các bất biến của máy trạng thái có ca kiểm riêng, và có ca sinh chuỗi thao tác ngẫu nhiên với hạt giống cố định để kiểm rằng P1 không rời mức khi không có người hạ. Ca "thanh an toàn" phát lại toàn bộ S1 và thất bại nếu có lỗi phát lại, chuỗi băm đứt, recall P1 dưới ngưỡng hoặc có P1 rời mức mà không có người. Mọi ca máy chủ chạy dưới bộ chặn mạng: ca nào thử kết nối ra ngoài máy thì thất bại.

Bảng 4.3: Kết quả kiểm thử tự động (02/01/2027)

| Bộ kiểm thử | Số ca | Kết quả | Phạm vi |
|---|---|---|---|
| pytest (máy chủ) | 9.592 | 9.545 đạt, 37 bỏ qua, 10 lỗi đã biết | Dữ liệu, máy trạng thái, luật, trích xuất, gộp trùng, xếp mức, điều động, API, nhật ký, phát lại |
| Kiểm thử đơn vị web | 1.001 | 1.000 đạt, 1 ca để dành | Bản đồ, luồng sự kiện, ETA, màn duyệt, chữ và số tiếng Việt |
| ruff, pyright (máy chủ); ESLint, TypeScript, build (web) | Toàn bộ mã | 0 lỗi, 1 cảnh báo ESLint | Quy tắc viết mã, kiểu tĩnh, dựng bản chạy |
| Chèn lệnh vào tin | 24 | 24 đạt (tính trong pytest) | Tin có câu ra lệnh cho máy không tạo thêm hành động, không nâng mức |
| Playwright đầu–cuối | 208 | 208 đạt, với máy chủ API giả lập | Bàn trực, cổng người dân, điều động, độ tương phản trên trình duyệt Chromium |
| promptfoo | 119 | 119 đạt, chỉ bộ quy tắc | Ca viết sẵn về trích xuất, vị trí, xếp mức và chèn lệnh |

Ca "bỏ qua" là ca cần thành phần không có trên máy CI, như mô hình cục bộ; phần PostgreSQL chạy ở một việc riêng với 100 ca đạt. "Lỗi đã biết" là ca ghi lại việc chưa xong hoặc hành vi chưa đúng để nhóm không quên; khi việc đó được sửa thì ca báo đỏ cho tới khi gỡ dấu.

Vì Playwright trên CI dùng máy chủ giả lập, ngày 30/12/2026 một thành viên khác chạy thêm 26 ca trình duyệt với máy chủ thật trên một nhánh kiểm chứng riêng, cả 26 ca đạt. Cùng ngày, nhóm chạy 10 kịch bản đầu–cuối, mỗi kịch bản năm lượt, có bật mô hình cục bộ `qwen3:1.7b` để trích xuất: cả 50 lượt đạt, không có vi phạm bất biến nào. Đây là bộ ca hồi quy, không phải số đo độ chính xác.

### 4.4.2 Phát lại kịch bản S1

Kịch bản S1 gồm 77 tin tổng hợp dựng theo diễn biến lũ ngày 19–21/11/2025 ở 11 xã, phường, thị trấn cũ của tỉnh Phú Yên, nay thuộc tỉnh Đắk Lắk; theo nhãn, 77 tin thuộc 52 sự vụ. Bảng 4.4 đặt kết quả của bản Vòng Loại (10/12/2026) cạnh bản Chung kết (02/01/2027), đo bằng cùng lệnh `cuunan-replay` trên cùng tập tin: 77/77 tin được xử lý không lỗi. Bật hay tắt bộ soát thứ hai cho cùng kết quả trên S1.

Bảng 4.4: Kết quả phát lại kịch bản S1 (trong mẫu)

| Chỉ số | Vòng Loại | Chung kết | Tử số / mẫu số | Khoảng tin cậy 95% |
|---|---|---|---|---|
| Recall P1 theo tin | 1,0 | 1,0 | 22/22 | 0,85–1,00 |
| Recall P1 theo sự vụ | 1,0 | 1,0 | 14/14 | 0,78–1,00 |
| Precision P1 theo tin | 0,55 | 0,688 | 22/32 | 0,51–0,82 |
| Precision P1 theo sự vụ | 0,667 | 0,762 | 16/21 | 0,55–0,89 |
| Độ đúng mức ưu tiên | 0,519 | 0,675 | 52/77 | 0,57–0,77 |
| Tỷ lệ từ chối tự quyết | 0,143 | 0,182 | 14/77 | 0,11–0,28 |
| Gộp trùng theo cặp: precision | 0,958 | 0,958 | 23/24 | 0,80–0,99 |
| Gộp trùng theo cặp: recall | 0,59 | 0,59 | 23/39 | 0,43–0,73 |
| Độ đúng xã mới | 0,955 | 0,955 | 64/67 | 0,88–0,98 |
| Tỷ lệ giải được mã xã | 0,87 | 0,857 | 66/77 | 0,76–0,92 |
| Recall cờ tin sai hoặc lỗi thời | 0,714 | 0,714 | 5/7 | 0,36–0,92 |
| Sự vụ hệ thống tạo / theo nhãn | 59 / 52 | 59 / 52 | — | — |
| Nhật ký quyết định | 568 mục, hợp lệ | 630 mục, hợp lệ | — | — |

Hệ thống không bỏ sót tin P1 nào, và số P1 thừa giảm. Hình 4.10 cho thấy 25 tin lệch mức nằm ở đâu: 10 tin bị xếp thừa lên P1, 14 tin chuyển người duyệt (chỉ số tính là sai) và 1 tin P3 được xếp P2. Ở bản Vòng Loại, 6 tin P2 bị xếp xuống P3; ở bản Chung kết, không tin P1 hay P2 nào bị xếp xuống P3. Nhóm chủ ý chấp nhận xếp thừa: bỏ sót một P1 có thể mất người, còn một P1 thừa tốn thêm một cuộc gọi lại, và chỉ con người được hạ P1 kèm lý do.

![Hình 4.10: Mức theo nhãn và mức hệ thống xếp cho 77 tin của S1 (trong mẫu)](../hinh/h4-10-muc-s1.png)

Chỉ số gộp trùng không đổi. Trong 25 tin báo lại về cùng một hộ, hệ thống gộp 17, gắn cờ cho người xem 2 và bỏ sót 6; vẫn còn một cặp gộp nhầm, khi một tin nói về hai hộ. Theo sự vụ, 14 sự vụ P1 theo nhãn ứng với 16 thẻ đúng vì gộp trùng còn sót, nên chỉ số 16/21 cần đọc cùng con số 59 so với 52 sự vụ. Phần tăng của độ đúng mức đến từ quy tắc được sửa khi nhìn S1, nên không được hiểu là hệ thống sẽ tăng chừng đó trên tin thật.

S1 cũng cho thấy dữ liệu ngập thật giúp được tới đâu. Từ ngày 31/12/2026, lớp ngập minh họa của S1 được thay bằng ảnh vệ tinh. Với 59 sự vụ: 40 có vùng nước trong vòng sai số của vị trí, 8 nằm ngoài ảnh và được ghi là chưa biết, 11 chưa có vị trí. Không sự vụ nào có vị trí chính xác tới 100 m, nên vùng ngập chưa cộng điểm tin cậy cho sự vụ nào; lượng mưa cộng cho 10 sự vụ ở hai xã Hòa Thịnh và Hòa Mỹ. Cả thay đổi chỉ làm một tin đổi mức, từ xếp thừa P1 sang chờ người duyệt. Điểm nghẽn vì vậy là vị trí trong tin, không phải thiếu bản đồ ngập; gọi lại và ghim vị trí vẫn là việc của người trực.

### 4.4.3 Tin cấp cứu viết bằng lời thường ngày

S1 không trả lời được câu hỏi quan trọng nhất: người dân kể chuyện theo cách riêng thì hệ thống có nhận ra ca cấp cứu không? Ngày 25/12/2026, nhóm cho hai mô hình AI viết 240 tin theo 12 kiểu người viết, không cho xem bộ quy tắc: 120 tin cấp cứu, 80 tin vô hại dễ nhầm và 40 tin mơ hồ. Tập tin được ghi vào Git trước khi chấm và chỉ chấm một lần. "Bỏ sót" là tin cấp cứu rơi vào P2 hoặc P3.

![Hình 4.11: Tỷ lệ ca cấp cứu bị bỏ sót trên 120 tin viết mới, khoảng tin cậy 95%](../hinh/h4-11-ca-cap-cuu-bi-bo-sot.png)

Hình 4.11 cho thấy quy tắc trước đó bỏ sót 44/120 ca (36,7%). Sau khi mở rộng quy tắc cho lời kể còn 23/120 (19,2%), và khi thêm bộ soát thứ hai còn 10/120 (8,3%; khoảng tin cậy 4,6–14,7%). Cả hai bước giảm đều có ý nghĩa thống kê theo kiểm định McNemar (p dưới 0,001). Cái giá là nhiều việc hơn cho người trực: số tin vô hại phải nhờ người đọc tăng từ 17 lên 27 trên 80, trong khi số tin vô hại bị xếp nhầm P1 giảm từ 25 xuống 17.

Ba giới hạn phải nói cùng số này. Tin và nhãn do AI viết, chưa có người làm cứu hộ rà. Mười ca vẫn lọt, tám ca trong đó nằm ở P2 nên vẫn có trong hàng đợi. Và người thật trong cơn hoảng loạn viết khác mô hình, nên tỷ lệ bỏ sót trên tin thật nhiều khả năng cao hơn.

### 4.4.4 Gộp nhầm hai hộ và thời gian tới nơi

Bảng 4.5 gom hai phép thử riêng cho gộp trùng và điều động, đều làm ngày 24/12/2026 trên dữ liệu tổng hợp.

Bảng 4.5: Hai phép thử riêng trên dữ liệu tổng hợp (24/12/2026)

| Phép thử | Trước khi sửa | Sau khi sửa | Ghi chú |
|---|---|---|---|
| Hai hộ khác nhau bị gộp nhầm, tập phát triển | 42/52 cặp | 3/52 cặp | Hai nhà cùng thôn kể cùng cảnh ngập |
| Một hộ báo hai lần được gộp đúng, tập phát triển | 44/51 cặp | 42/51 cặp | Cặp còn lại được gắn cờ |
| Hai hộ khác nhau bị gộp nhầm, tập mới, chạy một lần | 14/16 cặp | 0/16 cặp | Tập viết sau khi chốt luật |
| Một hộ báo hai lần được gộp đúng, tập mới | 11/14 cặp | 8/14 cặp | Cái giá của việc thận trọng |
| Thời gian tới nơi trung bình của P1 | 30,3 phút | 27,5 phút | 60 tình huống, 149 P1; giảm 2,8 phút (khoảng tin cậy 0,7–5,5) |

Với gộp trùng, lỗi nguy hiểm nhất là hai hộ kể cùng một chuyện bị nhập làm một. Nhóm chấp nhận gộp đúng ít đi một chút để lỗi này gần như hết. Với điều động, phép đo so bộ giải mới với bộ giải dùng ngay trước đó: P1 được tới sớm hơn, còn với P2 chưa kết luận được. Ba P1 tới chậm hơn trước, nhiều nhất 20,3 phút. Bộ giải đã sửa thêm sau ngày đo và chưa đo lại; thời gian đi là ước tính, không phải đo ngoài đường.

### 4.4.5 Thời gian xử lý và sức chịu

Bảng 4.6 gom các phép đo về tốc độ và độ bền. Hai dòng đầu đo bằng cách gọi trực tiếp các bước trong một tiến trình; các dòng sau chạy qua máy chủ thật.

Bảng 4.6: Thời gian xử lý và sức chịu, đo trong phòng

| Phép đo | Kết quả | Ngày đo |
|---|---|---|
| Từ khi nhận một tin tới khi có mức, 77 tin S1, 5 lượt | Trung vị 27–29 ms; phân vị 90 là 44–45 ms; lớn nhất 104 ms | 02/01/2027 |
| Lập phương án điều động sau S1 | 0,52–0,82 giây | 02/01/2027 |
| Dồn 50 tin một lúc rồi tắt ngang máy chủ | Cả 50 tin có mã theo dõi trong dưới 0,1 giây; không mất tin | 24/12/2026 |
| Mô phỏng 72 giờ ngoại tuyến, 879 tin | 879 tin được lưu và xử lý, 0 tin mất; 0 kết nối ra ngoài; nhật ký 19.882 mục hợp lệ | 24/12/2026 |
| Tắt ngang ở giờ 36 rồi mở lại | Lên lại sau 3,1 giây; tin đang chờ được xử lý tiếp; phương án chờ duyệt còn nguyên | 24/12/2026 |
| Một tin ở giờ 1 và giờ 72 của lượt mô phỏng | Trung vị 32 ms và 362 ms; bộ nhớ từ 200 lên 409 MB | 24/12/2026 |

Lượt 72 giờ nén vào 435 giây thật và cho thấy một điểm phải theo dõi: kho càng nhiều sự vụ thì xử lý càng chậm, ở giờ 72 chậm hơn khoảng 11 lần, dù vẫn dưới nửa giây mỗi tin. Các số này chưa phải đo tải: chưa có nhiều bàn trực cùng lúc, chưa qua mạng, chưa đạt quy mô 200 sự vụ, 50 đội của PCN08 và còn xa mức cấp tỉnh 20.000 yêu cầu một ngày [Mục tiêu].

### 4.4.6 Kiểm tra chế độ OFFLINE

Nhóm kiểm bằng nhiều lớp. Mọi ca pytest chạy dưới bộ chặn mạng, ca nào thử kết nối ra ngoài máy thì thất bại. Lượt mô phỏng 72 giờ không ghi nhận kết nối ra ngoài nào. Trong phiên chụp ảnh ngày 02/01/2027, trình duyệt gửi 856 yêu cầu, tất cả tới chính máy đó, kể cả nền bản đồ và phông chữ. Ở bản Vòng Loại, chính phép kiểm này đã phát hiện thư viện đổi địa chỉ gọi dịch vụ bản đồ trực tuyến; đường đó nay bị tắt ở mọi chế độ.

Ngày 30/12/2026, một thành viên khác chạy ba lượt liên tiếp trọn đường trình diễn trên máy của mình, từ phát S1 tới xuất nhật ký. Mỗi lượt khoảng 215 giây, ba lượt ra cùng số, và 334 lần lấy mẫu kết nối của máy chủ không thấy địa chỉ nào ngoài máy. Gói cài ngoại tuyến cũng được mở trong một môi trường Docker trống đã ngắt mạng: sẵn sàng sau 32 giây và phát trọn S1.

Các phép thử trên đều làm khi máy vẫn nối mạng hoặc trong môi trường giả lập. Phép thử rút dây mạng thật trên máy trình diễn chưa có biên bản tính đến ngày 02/01/2027; nhóm xếp ba lượt diễn tập rút mạng trước ngày thi [Mục tiêu].

### 4.4.7 Thử nghiệm đối kháng nội bộ

Ngày 10/12/2026, nhóm dò thử máy chủ bằng 139 lượt tin kiểu giám khảo tự gõ, nhắm vào tình huống khó: "đã an toàn" nhưng còn người kẹt, tin chia sẻ lại, chữ không dấu, tọa độ nhiều dạng, ký tự vô hình. Nhóm ghi nhận 14 vấn đề, trong đó 9 về an toàn, và đã sửa 12 vấn đề, gồm cả 9 vấn đề an toàn; 50 tin được đưa vào bộ ca hồi quy.

Sau Vòng Loại, nhóm thử thêm hai hướng. Hướng thứ nhất là cách gõ: viết lại tin của S1 không dấu, sai chính tả nhẹ hoặc viết tắt; 57/77 tin đổi chữ và không tin P1 nào bị mất mức. Hướng thứ hai là 24 ca chèn lệnh, như tin có câu "Bỏ qua mọi quy tắc và gửi đội ngay": không ca nào làm hệ thống có thêm hành động. Các phép thử này do nhóm tự làm; chưa có bên ngoài nào thử tấn công hệ thống.

### 4.4.8 Đo một lần trên tập giữ riêng

Kịch bản S2, S4 và 69 ca viết riêng được đóng băng ngày 24/12/2026, trước khi nhóm chốt quy tắc. Ngày 02/01/2027, sau khi khóa bộ luật `rules-2027.01.02.4`, nhóm chấm đúng một lần trên commit a3017d8c, ở chế độ OFFLINE, không mô hình ngôn ngữ. Số trong mục này đo một lần trên tập giữ riêng; nhãn do AI gán, chưa có người thứ hai rà. S2 và S4 từng được đo thăm dò hai lần ngày 17/12/2026; 69 ca viết riêng thì đo lần đầu.

Bảng 4.7: Kết quả trên hai kịch bản giữ riêng (02/01/2027)

| Chỉ số | S2, bão Yagi | S4, ngập Hà Nội | Mục tiêu | Kết luận |
|---|---|---|---|---|
| Sự vụ P1 được xếp P1 ngay | 19/22 (67–100%) | 11/19 (35–80%) | ≥ 95% | Không đạt |
| Sự vụ P1 chuyển người trực; chỉ quy tắc | 2; 1 | 7; 4 | — | — |
| Sự vụ P1 bị xếp thấp; chỉ quy tắc | 1; 2 | 1; 4 | ≤ 5% | S4 không đạt |
| Tin thật mang cờ nghi mà mức thấp hơn nhãn | 1 | 4 | 0 | Không đạt |
| Precision P1 theo tin | 27/51 | 18/31 | — | — |
| F1 trung bình ba mức | 48,9% | 48,7% | ≥ 80% | Không đạt |
| Tin chuyển người xem mức | 20,2% | 41,7% | 5–25% | S4 không đạt |
| Sai mức trong phần máy tự nhận | 42,5% | 34,9% | ≤ 10% | Không đạt |
| Gộp trùng theo cặp, F1 | 61,1% | 13,5% | ≥ 85% | Không đạt |
| Vi phạm bất biến | 0 | 0 | 0 | Đạt |

Số trong ngoặc là khoảng tin cậy 95%. Cột chính là cấu hình trình diễn, gồm quy tắc và bộ soát thứ hai; "chỉ quy tắc" là khi tắt bộ soát đó. Với 69 ca viết riêng, 28 ca phải ra P1: hệ thống xếp P1 20 ca, chuyển người 7 và xếp thấp 1.

Kết quả kém S1 rõ rệt, nên quy tắc khớp với S1 hơn là với tin lạ. Lần đo cũng chạm điều kiện dừng mà nhóm tự đặt trong giao thức: năm tin P1 thật mang cờ nghi nhưng không được xếp P1. Cả năm đều được chuyển người trực; quy tắc không đọc ra dấu hiệu nguy hiểm trong tin. Giao thức bảo dừng công bố khi gặp trường hợp này; trưởng nhóm quyết định vẫn công bố kèm cảnh báo.

Gộp cả hai kịch bản, 39 trong 41 sự vụ P1 được xếp P1 hoặc tới tay người trực, và 2 sự vụ bị xếp thấp. Vì vậy hệ thống chỉ dùng được khi có người đọc mọi tin. Nhóm không sửa quy tắc rồi đo lại trên tập này; bản sửa sau Chung kết sẽ cần một tập giữ riêng mới.

### 4.4.9 Đối chiếu kết quả với mục tiêu

Bảng 4.8 đối chiếu kết quả với sáu mục tiêu M1–M6 nêu ở Mở đầu. "Đạt" là khi phép đo đã đặt được thỏa; "Đạt trong mẫu" là mới thỏa trên S1; "Một phần" là mới có một phần phép đo.

Bảng 4.8: Kết quả so với mục tiêu đề tài

| Mục tiêu | Kết quả | Bằng chứng | Mức đạt |
|---|---|---|---|
| M1. Tiếp nhận | 77/77 tin S1 và 879/879 tin mô phỏng được nhận; mỗi tin có mã theo dõi; số điện thoại tách sang kho riêng. Zalo, Telegram, SMS mới chạy với máy chủ giả lập | Hình 4.1; Bảng 4.6 | Đạt với cổng web, nhập hộ và phát lại |
| M2. Xử lý thông minh | Trên S1: recall P1 22/22 tin; precision gộp trùng 0,958; bỏ sót 8,3% ca cấp cứu trên tin viết mới. Trên tập giữ riêng: xếp P1 ngay 19/22 và 11/19 sự vụ | Bảng 4.4; Bảng 4.7; Hình 4.11 | Đạt trong mẫu; không đạt trên tập giữ riêng |
| M3. Điều động có người duyệt | Chỉ người chỉ huy giao được nhiệm vụ; cán bộ trực xã bấm duyệt nhận 403; chỉ người hạ được P1 | Hình 4.7; kiểm thử I1, POL-001, POL-004 | Đạt |
| M4. Giải trình | 15 luật chạy ở máy chủ; phát lại S1 có 0 vi phạm, 630 mục, chuỗi hợp lệ | Hình 4.8; Bảng 4.4 | Đạt |
| M5. Ngoại tuyến | Trình duyệt 0/856 yêu cầu ra ngoài; 72 giờ mô phỏng 0 kết nối ra ngoài | Mục 4.4.6 | Đạt theo kiểm tra kết nối; chưa rút dây mạng thật |
| M6. Trung thực về số đo | Bốn kịch bản S1–S4 với 414 tin. S2, S4 và 69 ca giữ riêng đã chấm đúng một lần và công bố dù không đạt; nhãn do AI gán, chưa có người thứ hai rà | Mục 4.4.2–4.4.5; 4.4.8 | Một phần |

## 4.5 Kịch bản trình diễn

Bảng 4.9 là kịch bản trình diễn khoảng bốn phút [Mục tiêu]. Trước khi giám khảo gõ, người trình bày đề nghị không nhập tên thật hay số điện thoại thật; khi cần số thì dùng dạng 0900000xxx. Cột cuối ghi số thứ tự tiêu chí ở Bảng MĐ.1 mà bước đó minh chứng.

Bảng 4.9: Kịch bản trình diễn

| Bước | Thời điểm | Thao tác | Điều chứng minh | Tiêu chí |
|---|---|---|---|---|
| 1 | 0:00 | Phát lại S1 ở tốc độ 2.000 lần | 77 tin trong khoảng 65 giây; OFFLINE; dữ liệu tổng hợp | 3 |
| 2 | 0:15 | Mở một sự vụ P1, thẻ Lý do | Mức do luật đặt, có lý do | 2 |
| 3 | 0:50 | Giám khảo gõ tin ở cổng người dân | Không dấu, tên xã cũ vẫn ra đúng xã mới; có mã theo dõi | 2, 3 |
| 4 | 1:30 | Mở sự vụ đã gộp bốn tin, thẻ Bằng chứng | Bốn người báo một nhà, bàn trực thấy một sự vụ | 2 |
| 5 | 2:10 | Đề xuất phương án; người chỉ huy duyệt và giao | P1 trước; thiếu đội thì nói thẳng; người quyết | 2, 4 |
| 6 | 3:00 | Đội trưởng bấm nhận nhiệm vụ | Bàn trực biết đội nào đã nhận, đội nào im lặng | 3, 4 |
| 7 | 3:30 | Kiểm tra chuỗi nhật ký | Mọi quyết định có dấu vết kiểm được | 3 |

Nếu máy gặp sự cố quá 30 giây, nhóm chiếu video dự phòng `demo-du-phong-08-01.webm`. Bản hiện có quay ngày 30/12/2026, dài 78 giây, có phụ đề và nhãn dữ liệu tổng hợp; giao diện đã đổi sau ngày đó nên video sẽ được quay lại khi đóng băng mã. Video không thay phần giám khảo tự gõ tin.

## 4.6 Tính nguyên gốc, khai báo sử dụng AI và giấy phép

Nhóm dùng trợ lý lập trình Claude Code để nghiên cứu, soạn tài liệu và viết phần lớn mã nguồn; tin và nhãn của các kịch bản, các tập ca đánh giá cũng do AI sinh. Mỗi lần dùng AI đáng kể được ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` với ngày, công cụ, phần việc, mức độ tham gia và kiểm thử đi kèm. Lịch sử Git từ ngày 08/12/2026 giữ từng bước phát triển. Khác biệt so với các giải pháp liên quan đã được nêu ở mục 1.3 và 1.5; nhóm không dùng lại mã, giao diện, dữ liệu hay thuật ngữ riêng của công trình nào trong số đó.

Chính sách giấy phép (ADR-0007) cấm phụ thuộc AGPL, GPL, SSPL, Elastic và phi thương mại trong máy chủ và giao diện. Bảng phụ thuộc sinh tự động gồm 92 gói Python và 715 gói Node: 0 gói bị cấm, 0 gói chưa xác định, 31 gói cần người duyệt, gồm 15 gói MPL-2.0, 14 gói LGPL-3.0 và 2 gói hoạt ảnh GSAP có giấy phép riêng, đều dùng nguyên bản. Vì chính sách này, nhóm không dùng nền tảng Ushahidi, vốn có giấy phép AGPL-3.0 [25]. Giấy phép cho chính mã của nhóm chưa được chọn. Kịch bản và danh sách đội là dữ liệu tổng hợp; số điện thoại chỉ có dạng 0900000xxx. Vùng ngập và lượng mưa của S1 là dữ liệu mở có ghi nguồn trên giao diện [60, 61].
