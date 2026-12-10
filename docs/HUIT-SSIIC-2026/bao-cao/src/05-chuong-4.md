# CHƯƠNG 4: CÀI ĐẶT VÀ ĐÁNH GIÁ HỆ THỐNG

Vòng Loại chưa bắt buộc cài đặt; nhóm vẫn cài đặt các chức năng chính để kiểm chứng thiết kế ở Chương 2 và Chương 3. Mọi số đo đều kèm điều kiện đo, và số chưa đo được gắn nhãn [Mục tiêu].

## 4.1 Môi trường và công cụ

Bảng 4.1 liệt kê các thành phần chính của môi trường cài đặt; phiên bản đọc từ tệp khóa phụ thuộc `backend/uv.lock` và `web/pnpm-lock.yaml`. Ollama [49] là thành phần tùy chọn để chạy mô hình ngôn ngữ cục bộ, không được bật trong mọi phép đo của chương này. Số đo ở mục 4.4 và video dự phòng được thực hiện trên một máy tính xách tay Windows 11, chạy trực tiếp bằng uv và pnpm, không dùng Docker.

Bảng 4.1: Môi trường cài đặt

| Thành phần | Công cụ và phiên bản | Vai trò |
|---|---|---|
| Máy chủ | Python 3.12 (máy đo: 3.12.13), uv 0.10; FastAPI 0.166, Pydantic 2.14, LangGraph 1.3.0 | API, luồng sự kiện, schema, ba đồ thị có điểm dừng `interrupt()` |
| Bộ giải, địa danh | pyvroom 1.15.2 (VROOM); vietnamadminunits 1.0.4 | Đề xuất phân công; đổi đơn vị hành chính cũ sang mới |
| Giao diện, bản đồ | Node.js 24, Next.js 16.5.1, React 19.3.1, TypeScript 5.9.3, shadcn/ui; MapLibre GL JS 6.21.0, PMTiles 4.5.0 | Bàn trực, cổng người dân, bản đồ chạy không cần mạng |
| Kiểm thử, chất lượng mã | pytest 9.2, ruff 0.17.6, pyright 1.1.414, ESLint 10, Playwright 1.65.2, promptfoo [53] | Kiểm thử đơn vị, đầu–cuối, kiểu tĩnh, định dạng |
| LLM (tùy chọn) | Ollama; `gemma4:e4b` theo thiết kế, máy phát triển dùng `qwen3:1.7b` | Trích xuất có kiểu; không bật khi đo và khi trình diễn |
| Quy trình phát triển | Git, Spec Kit 1.4.9 [54], Claude Code | Quản lý mã, đặc tả, trợ lý lập trình (khai báo ở mục 4.6) |

## 4.2 Tổ chức mã nguồn và quy trình phát triển

Mã nguồn nộp kèm báo cáo nằm tại {{LINK_REPO}}, phiên bản trình diễn là commit {{MA_COMMIT}}. Mọi số đo trong chương này chạy trên cây mã tích hợp cuối ngày 10/12/2026 (gộp hai commit 7756e52 và 9f1b288, mã cây Git 9027731). Thư mục `backend/src/cuunan/` có 16 gói Python xếp theo các tầng L0–L5 ở Hình 2.4, mỗi gói ứng với một bước ở Chương 2 (`geo`, `fusion`, `triage`, `dispatch`, `policy`, `ledger`…); giao diện nằm ở `web/`, dữ liệu tổng hợp ở `data/`, ca đánh giá ở `eval/`.

Danh mục của dự án có 28 tính năng F01–F28; đến ngày 10/12/2026, 21 tính năng đã có bản nháp đặc tả, kế hoạch và danh sách việc theo Spec Kit, đang chờ duyệt. CI chạy ruff, pyright, pytest và phát lại S1 cho máy chủ; kiểm giấy phép; ESLint, kiểm kiểu và build cho web; quét bí mật bằng gitleaks [52]. Một tính năng chỉ xong khi có schema, kiểm thử, ghi nhật ký nếu ra quyết định, chạy được OFFLINE và đã khai báo sử dụng AI. Công việc chia theo năm vai như Bảng 4.2; mỗi vai chịu trách nhiệm đặc tả, mã và kiểm thử của các tính năng được giao.

Bảng 4.2: Phân vai và phạm vi chịu trách nhiệm

| Vai | Phạm vi | Tính năng phụ trách | Mô-đun, thư mục chính |
|---|---|---|---|
| Vai A | Trưởng nhóm, pháp lý, khai báo AI, duyệt đặc tả | F28 | `docs/`, `docs/POLICY.md`, tệp khai báo AI |
| Vai B | Máy chủ, điều phối, cổng luật chính sách, điều động | F01–F03, F05, F14–F19, F25, F26 | `domain/`, `ledger/`, `graph/`, `api/`, `policy/`, `dispatch/`, `comms/`, `reports/` |
| Vai C | AI, xử lý ngôn ngữ, gộp trùng, xếp mức, đánh giá | F06, F07, F09–F11, F20, F21, F24 | `nlp/`, `extraction/`, `fusion/`, `triage/`, `eval/` |
| Vai D | Giao diện, bàn trực, bản đồ, địa danh | F08, F12, F13, F23 | `web/`, `geo/` |
| Vai E | Dữ liệu, kịch bản, kiểm thử, triển khai | F04, F22, F27 | `data/`, `replay/`, `infra/`, CI |

## 4.3 Các chức năng đã cài đặt

Mục này đi theo đường của một tin cầu cứu, từ cổng người dân tới nhật ký. Ảnh chụp từ bản chạy ngày 10/12/2026; Hình 4.3–4.8 được cắt lấy vùng được bàn tới để chữ đọc được. Ảnh được chụp trước khi bản dựng gắn tên sản phẩm (biến `NEXT_PUBLIC_TEN_SAN_PHAM`), nên thanh tiêu đề trong ảnh còn hiển thị chỗ giữ tên "[Tên dự án]". Dữ liệu trong ảnh là dữ liệu tổng hợp.

### 4.3.1 Cổng người dân và tiếp nhận

Cổng người dân (`/gui-yeu-cau`) cho người gặp nạn hoặc người thân gõ nơi ở và chuyện đang xảy ra; vai người gửi và số điện thoại là không bắt buộc, còn nút "Khẩn cấp: gọi 112" luôn ở đầu trang. Hình 4.1 là một tin không dấu dùng tên xã cũ trước sắp xếp: "nuoc len toi mai roi, nha co 3 nguoi va 1 em be 6 thang, xa Hoa My Dong, cuu voi". Sau khi gửi, người dân nhận mã theo dõi (ví dụ `FG72BJ`) cùng dòng nhắc "Đây CHƯA phải xác nhận cứu hộ". Số điện thoại trong ô riêng hay trong văn bản được tách sang kho riêng ngay khi nhận; văn bản lưu lại thay số bằng "[SĐT]". Tin rỗng, dưới 3 ký tự hoặc dài quá 2.000 ký tự bị từ chối kèm lời giải thích tiếng Việt.

![Hình 4.1: Cổng người dân – (a) tin không dấu dùng tên xã cũ, (b) mã theo dõi được cấp](../hinh/h4-1-cong-nguoi-dan.png)

### 4.3.2 Bàn trực xã

Bàn trực (`/`) chia ba vùng: hàng đợi, bản đồ và chi tiết sự vụ (Hình 4.2). Sau khi phát lại hết S1, hàng đợi có 59 sự vụ: 24 P1 xếp trên cùng, 11 chờ người duyệt, 8 P2 và 16 P3. Bản đồ gom sự vụ thành cụm, vẽ vòng nét đứt thể hiện sai số vị trí; sự vụ chưa có tọa độ được đếm riêng, không bị đặt bừa. Dòng đỏ đầu hàng đợi đếm P1 quá 30 phút chưa có đội (bất biến I4); trong ảnh, cả 24 P1 đều quá hạn vì kịch bản phát nhanh 2.000 lần và chưa có phương án điều động.

![Hình 4.2: Bàn trực xã sau khi phát lại S1 – hàng đợi, bản đồ cụm sự vụ, chú giải](../hinh/h4-2-ban-truc-tong-quan.png)

Sự vụ tạo từ tin ở Hình 4.1 được đổi từ "Xã Hòa Mỹ Đông, Huyện Tây Hòa, Tỉnh Phú Yên" sang "Xã Hòa Mỹ, Tỉnh Đắk Lắk", tên cũ vẫn hiện để đối chiếu (Hình 4.3). Hai luật `R_TINH_MANG_MAC_KET_NUOC_LEN` và `R_TINH_MANG_TRE_SO_SINH_NUOC` đã khớp nên sự vụ là P1 theo sàn P1. Điểm U được phân rã công khai theo công thức (2.1), với số người n = 3 (em bé nằm trong ba người), nên N = ln 4 / ln 51 ≈ 0,35:

U = 100 × (0,30 × 1 + 0,20 × 1 + 0,15 × 0 + 0,15 × 1 + 0,10 × 0,35 + 0,10 × 1) = 78,5

Theo Bảng 2.8, A = 0,3 vì vị trí chỉ ở cấp xã và không có số gọi lại; C = 0,35 vì mới có một nguồn và chưa gọi lại xác minh. Câu lý do trên giao diện còn in số thập phân bằng dấu chấm (ví dụ "1.00"); việc đổi sang dấu phẩy theo cách viết tiếng Việt được xếp vào GĐ1. Để so sánh, Hình 4.4 là bảng bằng chứng của một sự vụ P1 ở xã Hòa Thịnh đã gộp ba tin, có C = 0,65. Kênh "Zalo" trong ảnh là thuộc tính mô phỏng của tin trong S1, vì kênh Zalo thật chưa được cài đặt.

![Hình 4.3: Khung chi tiết sự vụ từ tin dùng tên xã cũ – xã mới, điểm U, C, A và hai luật tính mạng](../hinh/h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png)

![Hình 4.4: Bảng bằng chứng của sự vụ P1 đã gộp nhiều tin](../hinh/h4-4-bang-bang-chung.png)

Hình 4.5 là khung chi tiết của tin gửi qua cổng người dân với địa chỉ ở Hà Nội, ngoài tỉnh đang trực. Hệ thống không giải được vị trí dùng được và không đoán: sự vụ chờ người duyệt, khung chi tiết nhắc gọi lại người báo rồi ghim vị trí trên bản đồ. Tọa độ ngoài tỉnh được gắn nhãn "Ngoài địa bàn — cần xác minh".

![Hình 4.5: Tin chưa có vị trí dùng được – hệ thống nhắc gọi lại và ghim vị trí, không tự đoán](../hinh/h4-5-tin-ngoai-dia-ban.png)

### 4.3.3 Điều động và phê duyệt

Màn Điều động (`/dieu-dong`) gọi VROOM lập phương án, xếp mọi P1 trước rồi mới tới P2 (Hình 4.6). Với riêng kịch bản S1, phương án có 23 lệnh cho 23 sự vụ P1 có vị trí dùng được, chia cho 8 đội tổng hợp, mỗi đội tối đa 3 điểm; 7 sự vụ P2 chưa có đội; sự vụ P1 còn lại chưa có vị trí dùng được nên chưa vào phương án. Dòng giải thích nói rõ ETA là đường chim bay × 1,4 chia tốc độ giả định, cộng 15 phút ở mỗi điểm trước. Hình 4.6 và Hình 4.7 chụp sau khi gửi thêm vài tin qua cổng người dân: lúc đó 8 sự vụ chưa có đội gồm 7 P2 và một P1 mới (mã `QH9EKA`); P1 thiếu đội sinh cảnh báo `ALERT:P1_KHONG_DU_DOI`, hệ thống không tự leo thang.

![Hình 4.6: Phương án điều động đề xuất kèm giải thích cách tính ETA](../hinh/h4-6-phuong-an-dieu-dong.png)

Với vai trò cán bộ trực xã, nút phê duyệt bị khóa; khi vẫn gửi thử lệnh, máy chủ trả 403 kèm lời "POL-004: Chỉ người chỉ huy mới được giao nhiệm vụ", không thay đổi gì và ghi lần chặn vào nhật ký (Hình 4.7). Người chỉ huy phê duyệt được cả 23 lệnh. Đề xuất lại khi hết đội sẵn sàng tạo phương án `KHONG_CO_LENH`, không cần duyệt. Ở màn Hiện trường (mô phỏng), đội trưởng nhận nhiệm vụ, báo "Đã an toàn" qua một bước xác nhận, và sự vụ chuyển sang `RESOLVED`.

![Hình 4.7: Cán bộ trực xã gửi lệnh phê duyệt bị luật POL-004 chặn](../hinh/h4-7-pol-004-chan.png)

### 4.3.4 Nhật ký, báo cáo và diễn tập

Màn Báo cáo (`/bao-cao`) hiện báo cáo nhanh, hộp thư "Tin tự động" gửi người dân theo mẫu, nhật ký quyết định và nút "Kiểm tra chuỗi băm" (Hình 4.8). Ảnh chụp ở cuối một phiên trình diễn nên số bản ghi (664) nhiều hơn 568 ở Bảng 4.4. Tệp CAP 1.2 chỉ người chỉ huy tải được (POL-006), mang trạng thái `Exercise` và chỉ tải về máy; mỗi lần xuất ghi `REPORT:XUAT_CAP` kèm SHA-256 của tệp. Màn Diễn tập phát lại S1 và đặt lại dữ liệu theo POL-011: chuỗi cũ được lưu trữ nguyên vẹn sau dòng `DEMO_RESET`, chuỗi mới mở bằng `LEDGER:CHUOI_MOI`.

![Hình 4.8: Nhật ký quyết định và kết quả kiểm tra chuỗi băm hợp lệ](../hinh/h4-8-kiem-tra-chuoi-bam.png)

Một số phần của thiết kế chưa có trong bản chạy: kênh Zalo, SMS, tổng đài, giọng nói; đăng nhập và phạm vi theo xã (F26); PostgreSQL; ETA theo đường thật, tránh vùng ngập (F23); ứng dụng thật cho đội; gửi tin trả lời người dân qua kênh thật; sửa từng lệnh điều động; công tắc chế độ (F19); lệnh chuyển `TRIAGED` → `ESCALATED`. Đường trích xuất bằng LLM có trong mã nhưng chưa được đo, nên không bật khi trình diễn.

## 4.4 Kiểm thử và đánh giá

Mọi số đo trong mục này được nhóm đo ngày 10/12/2026 trên cây mã tích hợp cuối, ở chế độ OFFLINE, chỉ bằng bộ quy tắc. Kịch bản S1 là dữ liệu tổng hợp do nhóm sinh với sự hỗ trợ của AI; nhãn do AI đề xuất, chưa có người rà độc lập (`CHUA_RA_SOAT`). Vì nhóm đã chỉnh quy tắc khi nhìn S1, mọi số trên S1 là số trong mẫu.

### 4.4.1 Kiểm thử tự động

Theo Bảng 4.3, cả 721 ca pytest của máy chủ đều đạt. Mỗi luật chính sách có tệp kiểm thử riêng, các bất biến của máy trạng thái có ca kiểm riêng, và một ca sinh 40 chuỗi thao tác ngẫu nhiên với hạt giống cố định để kiểm rằng P1 không rời mức khi không có người hạ. Ca "thanh an toàn" phát lại toàn bộ S1 và thất bại nếu có lỗi phát lại, chuỗi băm đứt, recall P1 dưới 0,9 hoặc có P1 rời mức mà không có người. Mọi ca máy chủ chạy dưới bộ chặn mạng: ca nào thử kết nối ra ngoài máy thì thất bại, kể cả khi thư viện bỏ qua lỗi mạng. Bộ ca đánh giá dùng chung với promptfoo tăng từ 21 lên 71 ca sau đợt thử đối kháng ở mục 4.4.5, nên đây là bộ ca hồi quy, không phải số đo độ chính xác.

Bảng 4.3: Kết quả kiểm thử tự động (lần kiểm tích hợp cuối, 10/12/2026)

| Bộ kiểm thử | Số ca | Kết quả | Phạm vi |
|---|---|---|---|
| pytest (máy chủ) | 721 | 721 đạt | Mô hình dữ liệu, máy trạng thái, luật chính sách, gộp trùng, xếp mức, điều động, API, nhật ký, phát lại S1; chạy dưới bộ chặn mạng |
| ruff, pyright (máy chủ); ESLint, TypeScript (web) | 101 tệp Python | 0 lỗi | Quy tắc viết mã, định dạng, kiểu tĩnh |
| Kiểm thử đơn vị web | 142 (37 nhóm) | 142 đạt | Khung bản đồ, gom cụm, vòng sai số, luồng sự kiện khi máy chủ khởi động lại, ETA, phương án không có lệnh |
| Playwright đầu–cuối | 2 | 2 đạt | Bàn trực và cổng người dân; thất bại nếu trang gọi ra ngoài máy |
| Bộ ca đánh giá dùng chung | 71 (trước đợt thử đối kháng: 21) | 71 đạt, tính trong 721 ca pytest | Kỳ vọng mức, nhóm dễ tổn thương, mã xã; ca 22–71 lấy từ đợt thử đối kháng |

### 4.4.2 Phát lại kịch bản S1

Kịch bản S1 gồm 77 tin tổng hợp dựng theo diễn biến lũ ngày 19–21/11/2025 ở 11 xã, phường, thị trấn cũ của tỉnh Phú Yên, nay thuộc tỉnh Đắk Lắk; theo nhãn, 77 tin thuộc 52 sự vụ. Bảng 4.4 ghi kết quả của lệnh `cuunan-replay --provider none --json`: 77/77 tin được xử lý không lỗi. Mỗi tỷ lệ kèm tử số, mẫu số và khoảng tin cậy Wilson 95% để thấy độ bất định khi mẫu số nhỏ.

Bảng 4.4: Kết quả phát lại kịch bản S1 (trong mẫu)

| Chỉ số | Giá trị | Tử số / mẫu số | Khoảng tin cậy 95% | Ghi chú |
|---|---|---|---|---|
| Sự vụ hệ thống tạo / theo nhãn | 59 / 52 | — | — | Gộp trùng còn sót |
| Recall P1 theo tin | 1,0 | 22/22 | 0,85–1,00 | Không bỏ sót tin P1 nào |
| Recall P1 theo sự vụ | 1,0 | 14/14 | 0,78–1,00 | |
| Precision P1 theo tin | 0,55 | 22/40 | 0,40–0,69 | Tin gộp vào sự vụ P1 cũng tính là P1 |
| Precision P1 theo sự vụ | 0,667 | 16/24 | 0,47–0,82 | Xem giải thích dưới bảng |
| Độ đúng mức ưu tiên | 0,519 | 40/77 | 0,41–0,63 | Tin chờ người duyệt tính là sai |
| Tỷ lệ từ chối tự quyết | 0,143 | 11/77 | 0,08–0,24 | Trước khi thêm `R_KEU_CUU`: 0,104 (8/77) |
| Gộp trùng theo cặp: precision | 0,958 | 23/24 | 0,80–0,99 | Ưu tiên tránh gộp nhầm |
| Gộp trùng theo cặp: recall | 0,59 | 23/39 | 0,43–0,73 | F1 = 0,73 |
| Độ đúng xã mới | 0,955 | 64/67 | 0,88–0,98 | Trên tin có nhãn xã |
| Tỷ lệ giải được mã xã | 0,87 | 67/77 | 0,78–0,93 | |
| Recall cờ tin sai hoặc lỗi thời | 0,714 | 5/7 | 0,36–0,92 | Mẫu số nhỏ |
| Nhật ký quyết định | 568 mục, chuỗi hợp lệ | — | — | Một mục cho mỗi chuyển trạng thái |

Trên S1 (trong mẫu), hệ thống không bỏ sót tin P1 nào. Precision P1 theo tin chỉ 0,55, vì sàn P1 bật ngay khi một luật tính mạng khớp và tin gộp vào sự vụ P1 cũng được tính là P1. Theo sự vụ, một thẻ P1 của hệ thống được tính đúng nếu chứa ít nhất một tin thuộc sự vụ P1 theo nhãn; 14 sự vụ P1 theo nhãn ứng với 16 thẻ đúng vì gộp trùng còn sót, nên chỉ số 16/24 cần đọc cùng con số 59 so với 52 sự vụ. Nhóm chủ ý chấp nhận xếp thừa: bỏ sót một P1 có thể mất người, còn một P1 thừa tốn thêm một cuộc gọi lại, và chỉ con người được hạ P1 kèm lý do.

Độ đúng mức chung 0,519 là thấp. Đối chiếu với nhãn (22 tin P1, 35 tin P2, 20 tin P3), 37 tin lệch mức gồm 18 tin bị xếp thừa lên P1, 11 tin chuyển "chờ người duyệt" và 8 tin lệch giữa P2 với P3, trong đó 6 tin P2 bị xếp xuống P3. Tỷ lệ từ chối tự quyết tăng từ 0,104 lên 0,143 có chủ đích, sau khi thêm luật `R_KEU_CUU` cho lời kêu cứu chưa nêu nguy hiểm cụ thể và cách đọc tin "đã an toàn nhưng…" để không bỏ sót người còn kẹt; đổi lại, số tin đúng mức giảm từ 41 xuống 40. Gộp trùng có precision 0,958 nhưng recall chỉ 0,59; trên S1 vẫn còn một cặp gộp nhầm, khi một tin nói về hai hộ bị gộp vào sự vụ của hộ bên cạnh.

Về khối lượng việc của bàn trực, 77 tin được gom thành 59 thẻ sự vụ đã có mức và lý do, và chỉ 11 tin cần người quyết; đây là bằng chứng nội bộ, chưa so với một bàn trực làm tay. Các số trên chỉ cho biết đường ống chạy đầu–cuối và nhất quán với ý định thiết kế, không cho biết độ chính xác trên tin thật; tập giữ riêng ở GĐ1 sẽ trả lời câu hỏi đó.

### 4.4.3 Thời gian xử lý đo trong phòng

Nhóm đo thời gian xử lý bằng cách gọi trực tiếp các bước trong một tiến trình, không qua HTTP và giao diện, ở chế độ OFFLINE, chỉ bộ quy tắc, trên máy tính xách tay Windows 11 với Python 3.12.13; hai lần chạy cho kết quả gần nhau. Cả 77 tin của S1 được xử lý xong trong 1,65–1,80 giây, tức khoảng 40 tin mỗi giây khi xử lý tuần tự. Thời gian từ khi nhận một tin tới khi sự vụ có mức ưu tiên có trung vị 19,6–19,7 ms và phân vị 90 là 32,5–34,0 ms; giá trị lớn nhất 66–104 ms rơi vào tin đầu tiên, khi các bảng tra được nạp. Lập phương án điều động bằng VROOM cho 30 sự vụ có vị trí dùng được (23 P1, 7 P2) và 8 đội mất 0,39–0,80 giây; ghi quyết định duyệt mất khoảng 6 ms. Các số này là đo trong phòng, không phải đo tải: chưa có nhiều người dùng đồng thời, chưa qua mạng và chưa đạt quy mô 200 sự vụ, 50 đội của mục tiêu PCN08.

Chỉ số thời gian đến người chịu trách nhiệm (mục 1.1) sẽ được đo trong diễn tập trên bàn ở GĐ1, vì giá trị khi phát lại không có ý nghĩa vận hành.

### 4.4.4 Kiểm toán chế độ OFFLINE

Trước khi sửa, mỗi lần phát lại S1 gọi bộ mã địa lý trực tuyến ArcGIS 3 lần qua thư viện đổi địa chỉ; đường này nay bị tắt ở mọi chế độ. Nhóm chạy API dưới hàm móc kiểm toán (audit hook) theo PEP 578 của Python, ghi và chặn mọi lần tra tên miền hay kết nối ra ngoài máy, trong khi máy vẫn nối mạng. Qua 698 yêu cầu HTTP, hàm móc ghi 0 sự kiện ra ngoài địa chỉ nội bộ; 106 lần quét kết nối TCP không thấy kết nối ra ngoài; trình duyệt ghi 0/522 và 0/533 yêu cầu ra ngoài ở hai lượt. Đối chứng dương: hàm móc chặn và ghi lần tra `geocode.arcgis.com`. Kiểm toán không bao phủ khâu cài gói và build: lần build tích hợp chạy khi chức năng gửi số liệu ẩn danh của Next.js còn bật; quy trình trình diễn nay tắt chức năng này. Phép thử rút dây mạng thật chưa thực hiện ở thời điểm nộp báo cáo. Một kiểm thử web kiểm rằng khung nhìn bản đồ luôn nằm trong vùng nền đã cắt, kể cả khi thu nhỏ hết cỡ, nên bản đồ không có ô nền trống khi không có mạng.

### 4.4.5 Thử nghiệm đối kháng nội bộ

Ngày 10/12/2026, nhóm dò thử máy chủ qua API bằng 139 lượt tin kiểu giám khảo tự gõ (104 tin đơn, 35 bước trong 17 chuỗi nối tiếp); tin và kết quả kỳ vọng do trợ lý AI viết trước khi chạy, chưa có người rà. Các tin nhắm vào tình huống khó: "đã an toàn" nhưng còn người kẹt, kêu cứu không nêu nguy hiểm, tin chia sẻ lại, chữ không dấu, tọa độ nhiều dạng, ký tự vô hình.

Lần chạy đầu không có lỗi máy chủ, không lộ số điện thoại, và sàn P1 giữ trong mọi chuỗi; nhưng 17/79 tin có kỳ vọng về mức bị xếp khác và 5 bước bị gộp nhầm hai hộ. Nhóm ghi nhận 14 vấn đề: 9 về an toàn (ví dụ tin đuối nước, người bị lũ cuốn, nhà sập đè người chỉ được P2 hoặc P3; hai hộ khác nhau bị gộp), 1 gây trở ngại cho người dùng (không đọc được tọa độ độ–phút–giây) và 4 vấn đề nhỏ. Nhóm đã sửa 12 vấn đề, gồm cả 9 vấn đề an toàn, và đưa 50 tin vào bộ ca hồi quy. Hai vấn đề nhỏ còn mở: bộ nhận diện thôn gắn nhầm nhãn mức thôn cho vài địa danh cấp xã và bỏ sót dạng "Khu phố 3," (chỉ sai nhãn, tọa độ vẫn ở tâm xã); hệ thống vẫn hỏi vị trí của người chỉ báo đã an toàn và chưa gắn cờ tin rút lại kiểu "nhắn nhầm". Vì luật đã được sửa theo chính các tin này, đây là kiểm hồi quy, không phải số đo độ chính xác.

### 4.4.6 Đối chiếu kết quả với mục tiêu

Bảng 4.5 đối chiếu kết quả với sáu mục tiêu M1–M6 nêu ở Mở đầu. Cột mức đạt dùng bốn nhãn: "Đạt" khi phép đo đã đặt được thỏa; "Đạt trong mẫu" khi phép đo mới thỏa trên S1; "Đạt theo kiểm thử" khi phép đo được thay bằng kiểm thử tự động tương đương; "Một phần" khi mới có một phần phép đo hoặc mới có kế hoạch đo.

Bảng 4.5: Kết quả so với mục tiêu đề tài

| Mục tiêu | Kết quả | Bằng chứng | Mức đạt |
|---|---|---|---|
| M1. Tiếp nhận | 77/77 tin S1 được nhận, 0 lỗi; mỗi tin có mã theo dõi; số điện thoại tách sang kho riêng ngay khi nhận. Zalo, SMS, tổng đài chưa cài đặt | Hình 4.1; `test_post_message_and_ticket`, `test_raw_phone_never_stored_outside_vault` | Đạt (hai kênh trong phạm vi) |
| M2. Xử lý thông minh | Recall P1 22/22 tin; precision gộp trùng 0,958 (23/24 cặp), đạt ngưỡng 0,95; recall gộp trùng 0,59; độ đúng xã 0,955 | Bảng 4.4 | Đạt trong mẫu |
| M3. Điều động có người duyệt | Chỉ người chỉ huy đưa được sự vụ vào trạng thái đã giao; cán bộ trực xã bấm duyệt nhận 403 kèm mã POL-004; chỉ người hạ được P1 | Hình 4.7; kiểm thử I1, POL-001, POL-004 | Đạt |
| M4. Giải trình | Bảy luật chạy ở máy chủ, mỗi luật có tệp kiểm thử riêng; mỗi chuyển trạng thái có đúng một mục nhật ký; sau phát lại S1: 568 mục, chuỗi hợp lệ | Hình 4.8; kiểm thử I7; thanh an toàn trên S1 | Đạt theo kiểm thử từng luật; chưa đếm vi phạm khi phát lại |
| M5. Ngoại tuyến | 0 sự kiện kết nối ra ngoài trên 698 yêu cầu HTTP; trình duyệt 0/522 và 0/533; đối chứng dương bị chặn | Mục 4.4.4 | Đạt (theo kiểm toán; chưa rút dây mạng thật) |
| M6. Trung thực về số đo | Mọi số đo công bố kèm điều kiện, tử số, mẫu số và khoảng tin cậy; kịch bản S2 và tập giữ riêng chưa có | Mục 4.4.2, 4.4.3 | Một phần |

## 4.5 Kịch bản trình diễn

Bảng 4.6 là kịch bản trình diễn khoảng hai phút. Ba người chia vai: người thao tác bấm, người trình bày nói và mời giám khảo tự gõ tin, người trực máy theo dõi máy chủ, web và đồng hồ. Trước khi giám khảo gõ, người trình bày đề nghị không nhập tên thật hay số điện thoại thật; khi cần số thì dùng dạng 0900000xxx. Cột cuối ghi mã tiêu chí con của phiếu chấm Vòng Loại mà bước đó minh chứng (xem Bảng MĐ.1); bước 6 và bước 7 để dành cho phần hỏi đáp.

Bảng 4.6: Kịch bản trình diễn

| Bước | Thời điểm | Thao tác | Điều chứng minh | Tiêu chí chấm |
|---|---|---|---|---|
| 0 | Trước giờ | Người chỉ huy làm mới dữ liệu diễn tập, chọn S1, tốc độ 2.000 lần | Dữ liệu sạch; chuỗi cũ được lưu trữ, chuỗi mới mở (POL-011) | 3.2 |
| 1 | 0:00–0:10 | Bắt đầu phát S1 | 77 tin tổng hợp; OFFLINE; nhãn `rules` | 5.1 |
| 2 | 0:10–0:45 | Mở một sự vụ P1 trên bàn trực | Luật tính mạng đã khớp, điểm U, vòng sai số, tin đã gộp | 2.1 |
| 3 | 0:45–1:15 | Giám khảo gõ tin ở cổng người dân (gợi ý: tin không dấu dùng tên xã cũ) | Mã theo dõi; tên xã cũ đổi sang xã mới; mức có lý do | 2.1, 2.2 |
| 4 | 1:15–1:45 | Đề xuất phương án, người chỉ huy phê duyệt | VROOM xếp P1 trước; ETA có giải thích; người quyết | 2.1, 3.2 |
| 5 | 1:45–2:00 | Kiểm tra chuỗi băm | Nhật ký chỉ ghi thêm, chuỗi hợp lệ | 3.2 |
| 6 | Hỏi đáp | Cán bộ trực xã gửi lệnh phê duyệt | 403 kèm mã POL-004 | 3.2 |
| 7 | Hỏi đáp | Gửi tin địa chỉ ngoài tỉnh; tải CAP 1.2 | Chờ người duyệt; CAP `Exercise`, chỉ người chỉ huy (POL-006) | 3.2, 4.1 |

Nếu máy gặp sự cố quá 30 giây, nhóm chiếu video dự phòng `demo-du-phong-12-12.webm` dài 2 phút 07 giây. Video được quay tự động bằng Playwright ngày 10/12/2026 trên cùng cây mã đã đo, khung 1.366 × 768, chế độ OFFLINE, chỉ bộ quy tắc, và trình duyệt ghi 0/533 yêu cầu ra ngoài. Mã SHA-256 của tệp video bắt đầu bằng `b79fe9f1a94b35d3`; giá trị đầy đủ ghi trong tệp `README.txt` đặt cùng thư mục với video. Video không thay phần giám khảo tự gõ tin.

## 4.6 Tính nguyên gốc, khai báo sử dụng AI và giấy phép

Nhóm dùng trợ lý lập trình Claude Code để nghiên cứu, soạn tài liệu và viết phần lớn mã nguồn; tin, nhãn của S1 và 71 ca đánh giá cũng do AI sinh. Mỗi lần dùng AI đáng kể được ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` với ngày, công cụ, phần việc, mức độ tham gia (gợi ý, viết nháp hay viết chính) và kiểm thử đi kèm; cột người rà soát đang được nhóm điền đủ cho từng mục. Khác biệt so với các giải pháp liên quan đã được nêu ở mục 1.3 và 1.5; nhóm không dùng lại mã, giao diện, dữ liệu hay thuật ngữ riêng của công trình nào trong số đó.

Chính sách giấy phép (ADR-0007) cấm phụ thuộc AGPL, GPL, SSPL, Elastic và phi thương mại trong máy chủ và giao diện. Lần kiểm ngày 10/12/2026 với 64 gói Python cho 0 gói bị cấm và 2 gói MPL-2.0 (certifi, tqdm), đều là phụ thuộc gián tiếp, dùng nguyên bản. Vì chính sách này, nhóm không dùng nền tảng Ushahidi, vốn có giấy phép AGPL-3.0 [25]. Giấy phép cho chính mã của nhóm chưa được chọn. Kịch bản S1, danh sách đội và vùng ngập đều là dữ liệu tổng hợp; số điện thoại chỉ có dạng 0900000xxx.
