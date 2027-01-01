# CHƯƠNG 2: PHÂN TÍCH HỆ THỐNG

Chương này phân tích {{TEN_SAN_PHAM}} ở mức nghiệp vụ, rồi phân tích các thuật toán xử lý thông minh; mọi công thức và ngưỡng đều lấy từ mã nguồn của bản Chung kết (bộ luật xếp mức `rules-2027.01.02.2`).

Cách đọc các mã dùng trong chương: UC01–UC14 là ca sử dụng; CN01–CN14 là yêu cầu chức năng; PCN01–PCN10 là yêu cầu phi chức năng; F01–F43 là mã tính năng trong danh mục của nhóm; POL-001… là luật chính sách; I1–I7 là bất biến của máy trạng thái; mã bắt đầu bằng `R_` là luật xếp mức. Mã chữ in hoa như `TRIAGED` là tên trạng thái trong mã nguồn, có diễn giải tiếng Việt ở Hình 2.3.

## 2.1 Tác nhân và người sử dụng

Từ quy trình ở mục 1.2.2 và năm kiểu thất bại ở Bảng 1.2, nhóm xác định năm vai trò người dùng, một vai diễn tập và một hệ thống ngoài (Bảng 2.1). Cán bộ trực xã là người dùng chính; người chỉ huy làm được mọi việc của cán bộ trực xã, cộng thêm quyền duyệt lệnh điều động và xuất báo cáo ra ngoài.

Quyền gắn với vai trò và được kiểm ở phía máy chủ, trong giao diện lập trình ứng dụng (API), không chỉ bằng cách khóa nút trên giao diện. Chỉ người chỉ huy duyệt được lệnh điều động và xuất tệp CAP 1.2 cho cấp trên; cán bộ trực xã bấm duyệt thì bị luật POL-004 chặn. Có hai chế độ danh tính (F26). Chế độ đăng nhập lấy vai từ tài khoản cục bộ: nhập sai 5 lần thì khóa 15 phút, phiên dài 8 giờ, duyệt lệnh phải nhập lại mật khẩu, và mỗi người chỉ thấy sự vụ của xã mình cùng sự vụ chưa rõ xã. Chế độ demo, dùng khi trình diễn, lấy vai từ hai tiêu đề HTTP `X-Actor-Id` và `X-Actor-Role` do người dùng tự khai, nên không phải xác thực. Trong chế độ này, lệnh phát lại vẫn chạy khi thiếu danh tính và nhật ký ghi tác nhân `khong-ro-danh-tinh`; khai vai trò khác người chỉ huy hoặc quản trị thì bị chặn.

Bảng 2.1: Tác nhân và vai trò trong hệ thống

| Tác nhân | Mã vai trò | Trách nhiệm | Quyền đặc thù |
|---|---|---|---|
| Người dân, người thân ở xa | Không cần danh tính | Gửi tin cầu cứu, tra trạng thái bằng mã theo dõi | Chỉ thấy trạng thái tin của mình qua mã |
| Cán bộ trực xã | `truc_xa` | Theo dõi hàng đợi, nhập hộ tin từ điện thoại, gọi lại, ghim vị trí, gộp, tách, duyệt ca bất định, yêu cầu đề xuất điều động | Đổi mức có lý do; không duyệt được lệnh điều động |
| Người chỉ huy | `chi_huy` | Mọi việc của cán bộ trực xã; duyệt, đổi đội, từ chối hoặc thu hồi lệnh; đề nghị cấp trên hỗ trợ | Duyệt lệnh (I1, POL-004); xuất CAP 1.2 (POL-006); duyệt đợt điểm danh (POL-012) |
| Đội trưởng đội cứu hộ | `doi_truong` | Nhận nhiệm vụ, báo trạng thái tại hiện trường | Chỉ cập nhật sự vụ đã giao cho đội |
| Quản trị | `quan_tri` | Vận hành hệ thống, chuẩn bị buổi diễn tập | Phát lại, đặt lại dữ liệu diễn tập (POL-011) |
| Người điều khiển diễn tập (vai, không phải tài khoản riêng) | `chi_huy` hoặc `quan_tri`; chế độ demo chấp nhận cả lệnh phát lại thiếu danh tính | Phát lại kịch bản, đặt lại dữ liệu diễn tập | Chỉ khi dữ liệu ở trạng thái diễn tập |
| Cấp trên (hệ thống ngoài) | Không áp dụng | Ban Chỉ huy PTDS tỉnh, tổng đài 112, 113 | Nhận báo cáo nhanh và tệp CAP 1.2 do người chỉ huy xuất |

## 2.2 Mô hình ca sử dụng

Hình 2.1 là sơ đồ ca sử dụng; Bảng 2.2 mô tả 14 ca sử dụng cùng trạng thái ở bản Chung kết. Người chỉ huy nối với cán bộ trực xã bằng quan hệ tổng quát hóa: dùng được mọi ca của cán bộ trực xã, cộng thêm duyệt, thu hồi lệnh điều động và xuất báo cáo.

Ca "Kiểm tra chính sách" được bao hàm («include») trong bốn ca có hệ quả: UC05 (đổi mức, bác bỏ), UC08 (duyệt lệnh điều động), UC11 (xuất báo cáo ra ngoài) và UC13 (đặt lại dữ liệu diễn tập). Mỗi thao tác trong bốn ca này đi qua cổng luật chính sách trước khi có tác dụng; khi bị chặn, máy chủ trả mã luật để giao diện hiện nguyên văn. Nhờ vậy, quy định như "chỉ con người hạ mức P1" trở thành điều kiện kiểm được bằng kiểm thử tự động. UC14 vẽ nét đứt vì bộ nối Zalo, Telegram và SMS đã có mã nhưng mới chạy với máy chủ giả lập.

![Hình 2.1: Sơ đồ ca sử dụng của {{TEN_SAN_PHAM}}](../hinh/h2-1-use-case.png)

Bảng 2.2: Danh sách ca sử dụng

| Mã | Tên ca sử dụng | Tác nhân | Trạng thái ở bản Chung kết |
|---|---|---|---|
| UC01 | Gửi tin cầu cứu | Người dân | Đã có (cổng web) |
| UC02 | Tra cứu trạng thái bằng mã theo dõi | Người dân | Đã có |
| UC03 | Theo dõi hàng đợi và bản đồ sự vụ | Cán bộ trực xã | Đã có |
| UC04 | Xem bằng chứng và lý do xếp mức | Cán bộ trực xã, người chỉ huy | Đã có; hiện tin gốc đã che số |
| UC05 | Duyệt, sửa vị trí, đổi mức, gộp, tách, bác bỏ sự vụ | Cán bộ trực xã | Đã có |
| UC06 | Ghi kết quả gọi lại xác minh | Cán bộ trực xã | Đã có |
| UC07 | Yêu cầu đề xuất phương án điều động | Cán bộ trực xã, người chỉ huy | Đã có |
| UC08 | Duyệt từng lệnh, đổi đội, thu hồi lệnh | Người chỉ huy | Đã có |
| UC09 | Cập nhật trạng thái nhiệm vụ | Đội trưởng đội cứu hộ | Đã có trên web; đội trong demo là đội mô phỏng |
| UC10 | Xem và kiểm tra nhật ký quyết định | Cán bộ trực xã, người chỉ huy | Đã có |
| UC11 | Lập báo cáo nhanh, xuất CAP 1.2 | Người chỉ huy; cấp trên nhận | Đã có; chỉ xuất được bản người chỉ huy đã duyệt; tệp tải về máy |
| UC12 | Phát lại kịch bản diễn tập | Người điều khiển diễn tập | Đã có |
| UC13 | Đặt lại dữ liệu diễn tập | Người điều khiển diễn tập | Đã có |
| UC14 | Gửi tin qua Zalo, Telegram, SMS | Người dân | Có bộ nối, mới chạy với máy chủ giả lập |

## 2.3 Yêu cầu chức năng

Bảng 2.3 liệt kê 14 yêu cầu chức năng của phần lõi, mỗi yêu cầu gắn với mã tính năng trong danh mục của nhóm (mục 4.2). Cột trạng thái dùng bốn mức: "Đã có" là đã cài đặt và có kiểm thử tự động; "Một phần" là còn thiếu phần đã nêu; "Mô phỏng" là có giao diện nhưng dữ liệu chưa đến từ kênh thật.

Ba chỗ chưa đầy đủ: màn của đội (CN10) là trang web cần nối tới bàn trực, chưa phải ứng dụng chạy được khi mất sóng; phản hồi người dân (CN11) được soạn theo mẫu và nằm trong hộp thư đi, chưa gửi qua kênh thật; sổ bằng chứng (CN06) đã dùng ảnh vệ tinh và lượng mưa thật cho S1, nhưng vùng ngập chưa cộng được vào điểm tin cậy vì vị trí trong tin mới tới mức xã, còn các kịch bản khác vẫn dùng lớp minh họa. Ngoài 14 yêu cầu lõi, bản Chung kết có thêm điểm danh an toàn theo đợt (F32), sổ trạng thái hộ (F38), bảng tổng quan tỉnh chỉ đọc (F33) và bàn 113 mô phỏng (F36); mục 4.3.5 mô tả các phần này.

Bảng 2.3: Yêu cầu chức năng

| Mã | Yêu cầu | Tính năng | Trạng thái ở bản Chung kết |
|---|---|---|---|
| CN01 | Nhận tin qua cổng web, nhập hộ và trình phát lại, cấp mã theo dõi | F05, F16, F04 | Đã có |
| CN02 | Tách số điện thoại khi nhận; chuẩn hóa tiếng Việt không dấu, viết tắt | F05, F06 | Đã có |
| CN03 | Trích xuất trường có kiểu từ văn bản tin | F07 | Đã có (bộ quy tắc và bộ soát thống kê; LLM tùy chọn) |
| CN04 | Giải địa danh cũ sang đơn vị hành chính mới | F08 | Đã có |
| CN05 | Gộp trùng tin về cùng một hộ, kèm lý do; gộp, tách bằng tay | F09 | Đã có |
| CN06 | Sổ bằng chứng, điểm tin cậy, ghi kết quả gọi lại | F10 | Một phần (ảnh vệ tinh và lượng mưa mới có cho S1) |
| CN07 | Xếp ưu tiên có sàn P1 và từ chối tự quyết | F11 | Đã có |
| CN08 | Duyệt, sửa, đổi mức, bác bỏ có lý do | F13 | Đã có |
| CN09 | Đề xuất phương án, duyệt, đổi đội, thu hồi từng lệnh | F14 | Đã có |
| CN10 | Theo dõi trạng thái nhiệm vụ tại hiện trường | F15 | Đã có trên web; đội mô phỏng |
| CN11 | Phản hồi người dân theo mẫu đã duyệt | F16 | Một phần (chưa gửi qua kênh thật) |
| CN12 | Lập báo cáo nhanh, xuất CAP 1.2 | F17 | Đã có |
| CN13 | Kiểm tra luật chính sách, ghi nhật ký chuỗi băm | F18, F02 | Đã có |
| CN14 | Phát lại kịch bản và đặt lại dữ liệu diễn tập | F04 | Đã có |

## 2.4 Yêu cầu phi chức năng

Bảng 2.4 nêu mười yêu cầu phi chức năng và cách kiểm chứng. Ba yêu cầu chi phối thiết kế nhiều nhất là bảo vệ dữ liệu cá nhân, giám sát của con người và hoạt động ngoại tuyến.

Về dữ liệu cá nhân, pháp luật cho phép xử lý dữ liệu cá nhân không cần sự đồng ý của chủ thể để bảo vệ tính mạng trong tình huống khẩn cấp, kèm nghĩa vụ giám sát [36], theo Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 [37] và Nghị định 356/2025/NĐ-CP [38]. Vì vậy hệ thống chỉ thu trường cần cho cứu nạn và tách số điện thoại ngay khi nhận; các bước xử lý chỉ thấy mã tham chiếu đã băm. Bản nháp đánh giá tác động xử lý dữ liệu cá nhân (DPIA), quy định thời hạn lưu và quy trình xử lý sự cố đã có trong mã nguồn nhưng chưa được duyệt; phải duyệt xong mới dùng dữ liệu thật.

Về giám sát của con người, Luật Trí tuệ nhân tạo số 134/2025/QH15 xác định AI không thay thẩm quyền quyết định của con người trong cơ quan nhà nước [39]. Nhóm dùng thêm Điều 14 của Đạo luật AI của Liên minh châu Âu làm tham chiếu thiết kế, không phải quy định áp dụng [40]. Từ đó có PCN02: mọi tác động ra ngoài đặt sau một điểm dừng chờ người có thẩm quyền và đi qua cổng luật chính sách.

Bảng 2.4: Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu | Cách kiểm chứng |
|---|---|---|---|
| PCN01 | An toàn quyết định | LLM không xếp mức, không phân công; P1 do hệ thống đặt phải có luật tính mạng; hệ thống không tự hạ P1, không tự bác bỏ | Bộ kiểm của `TriageDecision`; POL-001, POL-005; kiểm thử sàn P1 |
| PCN02 | Giám sát của con người | Tác động ra ngoài đặt sau điểm dừng `interrupt()` và qua cổng luật chính sách | Kiểm thử: không có đường giao việc khi chưa duyệt (I1, POL-004) |
| PCN03 | Bảo vệ dữ liệu cá nhân | Tách số điện thoại khi nhận; bước xử lý chỉ thấy mã tham chiếu; không gửi số, email, tên người hay ảnh chưa che tới LLM đám mây | POL-003; kiểm thử che số, kể cả số bị chèn ký tự vô hình |
| PCN04 | Phân quyền | Quyền kiểm ở máy chủ theo vai trò: lệnh nghiệp vụ thiếu danh tính trả 401, bị luật chặn trả 403, sai trạng thái trả 409; lệnh phát lại ở chế độ demo là ngoại lệ (mục 2.1) | Kiểm thử API; cán bộ trực xã duyệt lệnh nhận 403 (Hình 4.7) |
| PCN05 | Truy vết, giải trình | Mỗi chuyển trạng thái đúng một mục nhật ký; quyết định ghi lý do, mã luật, phiên bản bộ luật | Kiểm tra chuỗi sau phát lại S1: 630 mục, hợp lệ |
| PCN06 | Hoạt động ngoại tuyến | Chạy trọn quy trình ở chế độ OFFLINE trên một máy | Bộ chặn mạng trong mọi ca kiểm thử; trình duyệt 0 yêu cầu ra ngoài trên 856 (mục 4.4.6) |
| PCN07 | Ổn định khi đầu ra LLM lỗi | Đầu ra LLM qua schema và kiểm tra ngữ nghĩa; lỗi thì dùng kết quả bộ quy tắc, không mất tin | Kiểm thử dịch vụ trích xuất |
| PCN08 | Hiệu năng | Cấp mã theo dõi ≤ 5 giây; có mức ưu tiên ≤ 90 giây (phân vị 90); lập phương án ≤ 10 giây với 200 sự vụ, 50 đội [Mục tiêu] | Số đo trong phòng và lượt dồn 50 tin ở mục 4.4.5; chưa đo cỡ 200 sự vụ, 50 đội |
| PCN09 | Khả dụng giao diện | Tiếng Việt; bàn trực ba vùng cho màn hình từ 1366 px; mọi quyết định hiện lý do, mã luật, nhãn nguồn | 1.000 kiểm thử web; 208 ca trình duyệt; ảnh ở mục 4.3 |
| PCN10 | Giấy phép, bảo trì | Không dùng phụ thuộc AGPL, GPL hay phi thương mại trong `backend/`, `web/`; mã đạt ruff, pyright | Kiểm giấy phép tự động trên hệ thống tích hợp liên tục (CI); ruff, pyright 0 lỗi |

## 2.5 Quy trình nghiệp vụ đề xuất

Hình 2.2 vẽ quy trình đề xuất dưới dạng sơ đồ làn bơi, cùng cách vẽ với Hình 1.1. Người dân gửi tin qua cổng web và nhận ngay mã theo dõi; hệ thống tách số điện thoại trước mọi bước khác, rồi tự chạy các bước xử lý. Cán bộ trực cũng nhập hộ được tin từ điện thoại; tin đó đi cùng một đường. Tin chưa có vị trí dùng được sang nhánh `NEED_INFO`: vẫn được xếp mức, nhưng chưa vào phương án điều động cho tới khi cán bộ trực gọi lại và ghim vị trí.

Hệ thống có hai điểm dừng chờ người (ô cam trong Hình 2.2). Điểm dừng thứ nhất chỉ dành cho ca hệ thống từ chối tự quyết, chờ cán bộ trực gọi lại, sửa vị trí, chọn mức hoặc bác bỏ có lý do; các ca đã có mức vào thẳng hàng đợi và vẫn sửa được bất cứ lúc nào. Phương án điều động do bộ giải lập dừng ở điểm dừng thứ hai, nơi người chỉ huy duyệt từng lệnh, có thể đổi đội trước khi duyệt; lệnh được duyệt sinh thẻ nhiệm vụ, tin phản hồi theo mẫu và mục nhật ký. Lệnh đã giao vẫn thu hồi được, kèm lý do, và sự vụ trở lại hàng đợi.

![Hình 2.2: Quy trình nghiệp vụ đề xuất với hai điểm dừng chờ người duyệt](../hinh/h2-2-quy-trinh-de-xuat.png)

So với Hình 1.1, ba điểm nghẽn được xử lý trực tiếp: ghi chép tay (hàng đợi chung có mã), một hộ được báo nhiều lần (gộp trùng có lý do) và không biết ai đã nhận (trạng thái sự vụ, nhật ký có tên người duyệt). Gọi lại xác minh và quyết định điều động vẫn thuộc về con người, vì đó là nơi trách nhiệm pháp lý nằm.

## 2.6 Mô hình trạng thái sự vụ

Mỗi sự vụ có vòng đời gồm 16 trạng thái và đúng 28 phép chuyển trạng thái hợp lệ, khai báo trong bảng `ALLOWED` của mô-đun `domain/state_machine.py` (Hình 2.3). Năm nhóm trạng thái là: tiếp nhận (`RECEIVED`, `NORMALISED`, và `NEED_INFO` khi thiếu vị trí dùng được); kiểm chứng (`CLUSTERED`, `UNCONFIRMED` chưa xác minh nhưng vẫn hiển thị, `CONFIRMED` đã xác minh bằng gọi lại); quyết định (`TRIAGED`, `REVIEW`, `PROPOSED`, `ASSIGNED`); hiện trường (`EN_ROUTE`, `BLOCKED`); kết thúc và ngoại lệ (`ESCALATED`, `STALE`, `REJECTED`, `RESOLVED`). `RESOLVED` là trạng thái kết thúc; `REJECTED` đóng sự vụ nhưng mở lại được khi có tin mới mâu thuẫn.

Mọi thay đổi trạng thái chỉ đi qua hàm `transition()`: hàm kiểm bảng chuyển và các bất biến trước, rồi ghi đúng một mục nhật ký; chuyển bị từ chối không sinh mục nào. Hình 2.3 tô đậm các chuyển chỉ con người được làm, đọc thẳng từ bảng `ALLOWED_ACTORS` trong mã, như vào `ASSIGNED`, `REJECTED` hay `CONFIRMED`. Hạ mức P1 là thay đổi mức, không phải chuyển trạng thái, và chỉ con người có vai trò, có lý do mới làm được (I3).

Khi P1 không có đội phù hợp hoặc quá hạn, hệ thống sinh cảnh báo `ALERT:P1_KHONG_DU_DOI` hay `ALERT:P1_QUA_HAN` và giữ sự vụ trong hàng chờ; hệ thống không tự đề nghị cấp trên. Người chỉ huy bấm đề nghị cấp trên hỗ trợ kèm lý do, sự vụ sang `ESCALATED`; lời đề nghị thật vẫn đi qua kênh chỉ huy, ngoài hệ thống. Hai phép chuyển thêm sau bản Vòng Loại là thu hồi lệnh đã giao (`ASSIGNED` → `TRIAGED`) và đưa sự vụ từ `ESCALATED` về lại hàng đợi.

![Hình 2.3: Máy trạng thái sự vụ với 16 trạng thái và 28 phép chuyển hợp lệ](../hinh/h2-3-may-trang-thai.png)

## 2.7 Quy tắc nghiệp vụ và bất biến

Bảy bất biến I1–I7 là các quy tắc nghiệp vụ không được phá trong mọi trường hợp (Bảng 2.5); chúng biến các yêu cầu ở mục 2.4 thành điều kiện máy kiểm được. Hai bất biến về thời gian dùng tham số cấu hình: thời hạn T = 30 phút cho I4 và X = 6 giờ cho I5; cả hai cấu hình được theo địa bàn và chờ cán bộ xác nhận [Mục tiêu]. Ngoài bảy bất biến, hệ thống nhắc khi đội chưa bấm nhận sau 10 phút hoặc im lặng quá 30 phút trên đường [Mục tiêu]. Một tác vụ nền kiểm I4 và I5 mỗi 30 giây, kể cả khi không phát lại kịch bản.

I5 có một ngoại lệ theo hướng an toàn: sự vụ P1 không tự sang `STALE`, vì trạng thái này đưa sự vụ ra khỏi hàng chờ điều động. Tương tự, I4 vẫn cảnh báo với P1 đang ở `ESCALATED`, vì đề nghị cấp trên hỗ trợ chưa có nghĩa là đã có đội tới. Các bất biến được kiểm ở ba lớp: mô hình dữ liệu, máy trạng thái và cổng luật chính sách; mỗi bất biến có kiểm thử tự động riêng (cột cuối Bảng 2.5), chạy trên CI ở mỗi lần thay đổi mã.

Bảng 2.5: Bất biến của máy trạng thái sự vụ

| Mã | Nội dung | Nơi thực thi | Kiểm thử |
|---|---|---|---|
| I1 | Sự vụ chỉ vào `ASSIGNED` từ `PROPOSED` hoặc `ESCALATED`, do người có vai trò chỉ huy duyệt | `check_invariants()`; bộ kiểm của `DispatchPlan`; POL-004 | `test_state_machine.py`; kiểm thử luật POL-004 |
| I2 | Sự vụ chỉ vào `CONFIRMED` khi có bằng chứng gọi lại thành công | `check_invariants()` | `test_state_machine.py` |
| I3 | Chỉ con người hạ P1, kèm lý do; sự vụ có dấu hiệu tính mạng không bị loại tự động | Sàn P1 trong `triage/`; bộ kiểm của `TriageDecision`; POL-001 | `test_p1_floor.py` |
| I4 | P1 phải được giao đội hoặc đề nghị cấp trên trong T phút; quá hạn thì cảnh báo | `p1_overdue()`; tác vụ nền | `test_state_machine.py`; `test_p1_no_team.py` |
| I5 | Sự vụ chỉ do người thân báo hộ, quá X giờ không có xác nhận mới thì sang `STALE`; P1 không tự sang | `should_go_stale()`; tác vụ nền | `test_state_machine.py` |
| I6 | Chỉ con người đưa sự vụ vào `REJECTED`; tin mới mâu thuẫn mở lại sự vụ | `check_invariants()`; POL-005 | `test_state_machine.py` |
| I7 | Mỗi chuyển trạng thái sinh đúng một mục nhật ký; chuỗi băm không đứt | `transition()`; hàm kiểm chuỗi `verify()` | `test_state_machine.py`; `test_ledger.py` |

## 2.8 Phân tích các thuật toán xử lý thông minh

Phần thông minh gồm bốn việc máy làm thay người, mỗi việc có số đo trên kịch bản S1 (số trong mẫu, mục 4.4): gom 77 tin thành 59 thẻ sự vụ không cần nhập tay; giải đúng xã mới cho 0,955 số tin có nhãn xã; đưa cả 22 tin P1 lên đầu hàng đợi kèm lý do và chuyển 14 tin bất định sang chờ người duyệt; lập phương án 18 lệnh cho 7 đội trong chưa tới một giây. Bộ giải chia tầng để thêm hay bớt sự vụ P2 không đổi được việc giao của P1 nào; tính chất này có hai kiểm thử tự động riêng.

Bảng 2.6 ánh xạ sáu khả năng "thông minh" của phiếu chấm sang thành phần của hệ thống và mức độ ở bản Chung kết. Số đo trên S1 chỉ cho thấy đường ống chạy đầu–cuối, không phải độ chính xác thực địa: S1 do nhóm tự sinh, tự gán nhãn, nhãn chưa rà soát độc lập, và quy tắc được chỉnh trên chính tập này.

Bảng 2.6: Sáu khả năng "thông minh" và thành phần đáp ứng

| Khả năng | Thành phần | Cách làm | Mức độ ở bản Chung kết |
|---|---|---|---|
| Tự động hóa | `nlp/`, `extraction/`, `geo/`, `fusion/` | Tách số điện thoại, cấp mã theo dõi, chuẩn hóa, trích xuất, giải địa danh, gộp trùng không cần nhập tay | Đã có; chạy cho 77/77 tin của S1 |
| Phân tích | `fusion/evidence.py`, `triage/`, `extraction/` | Sổ bằng chứng, điểm tin cậy C, phát hiện mâu thuẫn "đã an toàn" và tin chia sẻ lại; bộ soát thống kê đọc lại tin P3 | Đã có; vùng ngập minh họa hoặc vị trí gần đúng có trọng số 0 |
| Dự đoán | `triage/` (tiêu chí R, W); I4, I5 | Nguy cơ xấu đi theo xu hướng nước trong tin; cờ tin cũ; cảnh báo P1 quá hạn, đội im lặng | Một phần; điểm nguy cơ theo xã (F22) đã có mã, mặc định không dùng khi xếp mức |
| Đề xuất | `triage/`, `dispatch/`, `comms/` | Mức ưu tiên kèm lý do; phương án điều động kèm thời gian dự kiến đến nơi (ETA); tin phản hồi theo mẫu | Đã có; ETA là ước tính |
| Tối ưu hóa | `dispatch/` | VROOM lập phương án đầu theo tầng P1 rồi P2, sau đó sửa dần để người nguy hiểm nhất được tới sớm | Đã có; thời gian đi theo đường lưu sẵn hoặc ước tính |
| Hỗ trợ ra quyết định | `graph/`, `policy/`, `ledger/`, `web/` | Hai điểm dừng chờ người; lý do và mã luật trên giao diện; gợi ý nơi tìm trước; nhật ký kiểm được | Đã có |

Hình 2.4 trình bày đường ống sáu tầng L0–L5: trích xuất có kiểu, quy tắc tất định, bộ giải, luật chính sách, người duyệt và nhật ký chuỗi băm. Mô hình ngôn ngữ chỉ có mặt ở L0, là đường tùy chọn để điền trường, và bản Chung kết không bật; mọi quyết định có hệ quả nằm ở L1–L4, nơi kết quả tái lập và giải thích được. Lý do là chuỗi nhiều bước dựa vào LLM tích lũy lỗi theo độ dài chuỗi [30, 31], trong khi mức ưu tiên phải giải trình được trước người chỉ huy.

![Hình 2.4: Đường ống xử lý sáu tầng L0–L5](../hinh/h2-4-duong-ong-xu-ly.png)

### 2.8.1 Chuẩn hóa và trích xuất có cấu trúc

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, dán số điện thoại giữa câu. Bước chuẩn hóa xóa ký tự vô hình, tách số điện thoại thay bằng nhãn `[SĐT]` kèm mã tham chiếu đã băm, đổi văn bản sang chữ thường không dấu để so khớp và giải viết tắt như "ko", "dc". Vài mẫu cần dấu để khỏi nhầm, như "tới cổ" và "tôi có", nên chạy trên bản gốc.

Kết quả trích xuất là đối tượng `ExtractedRequest`: loại nguy hiểm, nhóm dễ tổn thương, số người, xu hướng nước, vị trí, các cờ "đã an toàn", chia sẻ lại, kêu cứu, mất liên lạc, và độ tin cậy trích xuất. Bộ quy tắc luôn chạy, tất định, không cần mạng; độ tin cậy trích xuất của bộ quy tắc thực chất là mức đầy đủ trường, tăng theo số trường điền được, từ 0,4 tới tối đa 0,8. LLM là đường tùy chọn: đầu ra phải qua schema Pydantic và kiểm tra ngữ nghĩa, vì giải mã có ràng buộc loại được lỗi cấu trúc nhưng không bảo đảm đúng nghĩa [41]. Dấu hiệu tính mạng do bộ quy tắc bắt được luôn được hợp vào kết quả LLM; đầu ra LLM không hợp lệ thì dùng kết quả bộ quy tắc. Mỗi kết quả mang nhãn nguồn `rules`, `cached` hoặc `live` trên giao diện; bản trình diễn dùng `rules` cho cả 77 tin của S1.

Bộ quy tắc chỉ hiểu những cách nói đã biết. Khi thử với lời kể thường ngày, nhiều tin cấp cứu bị xếp thấp vì người viết không dùng từ nào trong danh sách. Nhóm xử lý theo hai hướng: mở rộng quy tắc cho lời kể, và thêm bộ soát thứ hai (`extraction/second_reader.py`). Bộ soát là mô hình hồi quy logistic trên các cụm chữ ngắn đã băm vào 65.536 ô, nặng 118 KB, chạy bằng NumPy trên máy. Đây là học máy thống kê, không phải quy tắc và không phải mô hình ngôn ngữ. Nó chỉ có một quyền: khi quy tắc xếp P3 mà bộ soát thấy tin giống những tin kể người đang gặp nguy thì sự vụ chuyển sang chờ người trực đọc. Nó không đặt mức, không hạ mức. Mục 4.4.3 trình bày số đo.

### 2.8.2 Giải địa danh cũ – mới

Sau ngày 01/07/2025, nhiều người dân vẫn ghi tên xã, huyện, tỉnh cũ. Bộ giải địa danh nhận tên đơn vị cũ hoặc mới, có dấu hoặc không; tọa độ thập phân, độ–phút–giây hay dùng dấu phẩy thập phân; và mã Plus Code, theo thứ tự ưu tiên tọa độ, Plus Code, đơn vị hành chính. Phần đổi tên dùng thư viện chuyển đổi 63 tỉnh cũ sang 34 tỉnh mới [42], cộng bảng địa danh các xã cũ và mới của tỉnh đang trực, vì người dân thường chỉ ghi tên xã trơn. Bộ giải chấm điểm ứng viên theo bằng chứng trong câu, không đoán khi hai ứng viên ngang điểm, và không gọi dịch vụ trực tuyến nào.

Đầu ra `Location` gồm xã mới, mức phân giải (tọa độ, số nhà, thôn, xã, không rõ), bán kính bất định `uncertainty_m` và cờ `in_area`. Bán kính phản ánh đúng độ chính xác của vị trí: 50 m với ghim GPS, tối thiểu 15 m với Plus Code, bằng bán kính xấp xỉ của cả xã khi chỉ có tâm xã. Tọa độ ngoài lãnh thổ bị từ chối để hỏi lại; tọa độ ngoài địa bàn không bao giờ được đề xuất điều đội. Phép kiểm "trong địa bàn" của bản Vòng Loại dùng khung bao huyện cũ nên sai tới nhiều km ở biên; bản Chung kết dùng ranh giới từng xã, chỉ nới 300 m cho sai số của bản đồ và của điện thoại. Khi tin chỉ cho biết tới thôn hay xã, hệ thống gợi ý phần nên tìm trước dựa trên bản đồ nhà lưu sẵn, và nói rõ người cần cứu có thể ở ngoài phần đó. Trên S1 (trong mẫu), độ đúng xã là 0,955 trên 67 tin có nhãn xã.

### 2.8.3 Gộp trùng giải thích được

Trong lũ, một hộ thường được hai, ba người thân ở xa báo. Không gộp thì đội cứu hộ có thể chạy hai lần; gộp nhầm thì một hộ "biến mất" khỏi hàng đợi. Hai lỗi này không ngang nhau, nên bộ gộp ưu tiên precision. Tin mới chỉ được so với sự vụ còn mở, theo thứ tự:

1. Khác xã mới hoặc khác thôn (cả hai đã nêu rõ), hay hai tọa độ chính xác cách nhau hơn 800 m, thì không gộp, kể cả cùng số liên lạc.
2. Khác số nhà, khác tên người hoặc tuổi lệch xa thì không tự gộp, chỉ gắn cờ "có thể trùng" cho người trực.
3. Cùng số liên lạc (đã băm) tự nó không đủ để gộp, vì một tình nguyện viên có thể báo cho nhiều nhà; phải có thêm dấu hiệu cùng hộ, nếu không thì gắn cờ.
4. Khác số liên lạc thì cộng điểm theo các dấu hiệu có trọng số công khai: từ 0,55 và có một điều riêng của hộ thì gộp; từ 0,35 thì gắn cờ. Sự vụ quá 24 giờ chưa cập nhật chỉ được gắn cờ, trong vòng 7 ngày.

Điểm gồm các khóa hộ trong văn bản gốc: cùng thôn (0,35), cùng số nhà (0,35), cùng người dạng "bà H." (0,35), cùng mốc như "gần chợ" (0,3), cùng tuổi (0,3), cùng quan hệ như "ông bà ngoại" (0,15), cùng hẻm (0,15). Vị trí chính xác trong bán kính cộng 0,25, cùng xã cộng 0,15; cùng số người hay cùng nhóm dễ tổn thương cộng 0,1 mỗi loại. Độ giống văn bản đo bằng hệ số Jaccard trên các từ phân biệt hộ; khi hệ số vượt 0,12 thì cộng 0,6 × Jaccard, và chỉ tính khi mỗi bên có ít nhất bốn từ như vậy, vì hai tin "cứu với" giống hệt nhau không nói gì về hộ nào. Điểm bị trừ khi một bên là tin cả nhóm như "khoảng 20 hộ" (0,4), hay khi số người lệch nhiều (0,2). "Điều riêng của hộ" là cùng người, cùng số nhà, cùng tuổi, hai ghim cách nhau tối đa 100 m, hoặc hai dấu hiệu yếu hơn đi cùng nhau: hai nhà cạnh nhau tả cùng trận lũ thì câu chữ giống nhau là chuyện thường.

Mỗi lần gộp ghi điểm và lý do đọc được, như "cách nhau 120 m", vào nhật ký và hiện cho người trực. Trên S1 (trong mẫu), precision theo cặp là 0,958 (23/24 cặp), recall 0,59 (23/39 cặp): đúng chủ ý ưu tiên precision, nhưng còn nhiều cặp chưa gộp (mục 4.4.2). Người trực gộp tay hoặc tách một sự vụ gộp nhầm ngay trên bàn trực, mỗi lần đều ghi nhật ký. Mục 4.4.4 đo riêng trường hợp khó nhất: hai nhà cùng thôn kể cùng một chuyện.

### 2.8.4 Xếp ưu tiên có sàn P1 và từ chối tự quyết

Mức ưu tiên phải tái lập và giải thích được, nên LLM không xếp mức; mã tất định xếp mức trên các trường đã trích, theo ba bước. Bước thứ nhất là sàn P1: chỉ cần một trong tám luật tính mạng kích hoạt là sự vụ thành P1, bất kể điểm U hay C. Tám luật đó là:

1. `R_TINH_MANG_MAC_KET_NUOC_LEN`: mắc kẹt trong khi nước chưa rút;
2. `R_TINH_MANG_TRE_SO_SINH_NUOC`: có trẻ sơ sinh trong vùng nước;
3. `R_TINH_MANG_KHONG_TU_DI_CHUYEN`: người không tự di chuyển được (nằm liệt, khuyết tật) trong vùng nước;
4. `R_TINH_MANG_CAP_CUU_Y_TE`: cần cấp cứu y tế;
5. `R_TINH_MANG_SAT_LO`: sạt lở hoặc sập nhà có người ở hiện trường;
6. `R_TINH_MANG_NGUOI_GIA_NUOC_LEN`: người già khi nước đang lên;
7. `R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP`: mất liên lạc với người khó tự sơ tán trong vùng nước;
8. `R_TINH_MANG_NOI_THANG`: tin nói thẳng có người đang nguy hiểm tính mạng.

Dấu hiệu chỉ đến từ tin chia sẻ lại thì chuyển người xác minh nguồn. Bước thứ hai là từ chối tự quyết: sự vụ chỉ gồm tin "đã an toàn" xếp P3 để theo dõi, hoặc P2 nếu còn cần thuốc hay y tế; còn tin mâu thuẫn, nhắc tới nguy hiểm nhưng chưa rõ (`R_NGUY_HIEM_CHUA_RO`), độ tin cậy trích xuất dưới 0,5, C dưới 0,25, lời kêu cứu chưa rõ nguy hiểm (`R_KEU_CUU`), hay U từ 65 trở lên mà không có luật tính mạng nào đều thành "chờ người duyệt", kèm lý do.

Bước thứ ba áp cho các ca còn lại. Sáu sàn P2 giữ ở mức P2 các ca cần thuốc hoặc y tế, cần đưa đi, bị cắt đường ra, đang trú trên gác, có dấu hiệu sạt lở, hoặc mất liên lạc ở chỗ ngập. Ca chỉ thiếu nhu yếu phẩm, không có nhóm dễ tổn thương, là P3; các ca khác có U ≥ 40 là P2, dưới 40 là P3. Cuối cùng, P3 mà bộ soát thứ hai nghi ngờ thì chuyển người trực đọc. Hàng đợi xếp P1, chờ người duyệt, P2 rồi P3; trong cùng mức, xếp theo U giảm dần. Điểm khẩn cấp U tính theo công thức (2.1), với sáu tiêu chí ở Bảng 2.7; trọng số hiện là minh họa, sẽ hiệu chỉnh cùng cán bộ bằng phương pháp phân tích thứ bậc (AHP) [Mục tiêu].

U = 100 × (0,3L + 0,2V + 0,15W + 0,15R + 0,1N + 0,1I)     (2.1)

Bảng 2.7: Các tiêu chí của điểm khẩn cấp U

| Ký hiệu | Tiêu chí | Trọng số | Cách tính (thang 0–1) |
|---|---|---|---|
| L | Nguy hiểm tính mạng | 0,30 | 1,0 mắc kẹt, cấp cứu y tế, sạt lở; 0,8 nước đang lên; 0,5 có nước nhưng không lên; 0,2 chỉ thiếu nhu yếu phẩm; 0,3 trường hợp khác |
| V | Nhóm dễ tổn thương | 0,20 | 1,0 trẻ sơ sinh, người nằm liệt, thai phụ; 0,8 người già, khuyết tật, bệnh nền; 0,7 trẻ em; 0 không có |
| W | Thời gian chờ | 0,15 | Số phút từ tin sớm nhất chia cho 360, tối đa 1 |
| R | Nguy cơ xấu đi | 0,15 | Nước đang lên 1,0; đứng 0,4; đang rút 0,1; không rõ 0,5 |
| N | Số người | 0,10 | ln(1 + n) / ln 51, tối đa 1; không rõ 0,3 |
| I | Mức cô lập | 0,10 | Mắc kẹt 1,0; nước đang lên 0,6; trường hợp khác 0,2 |

Người trực thấy thêm hai điểm phụ, không dùng để xếp mức. Điểm tin cậy C tính theo công thức (2.2), kẹp trong khoảng 0–1; điểm khả thi hành động A cho biết sự vụ đã đủ vị trí và liên lạc để điều đội hay chưa. Bảng 2.8 định nghĩa từng thành phần và kiểm lại bằng hai sự vụ có ảnh ở Chương 4.

C = 0,20 + 0,30 × Đ + 0,20 × K + 0,15 × T + 0,30 × G − 0,30 × M     (2.2)

Bảng 2.8: Thành phần của điểm tin cậy C và điểm khả thi hành động A

| Điểm | Thành phần | Giá trị |
|---|---|---|
| C | Đ: nguồn độc lập | 0 với một nguồn; 0,6 với hai nguồn; 1 với từ ba nguồn |
| C | K: khớp mưa, vùng ngập | 1 khi mưa 6 giờ ở xã vượt 50 mm [Mục tiêu], hoặc vị trí chính xác tới 100 m nằm trong vùng ngập quan trắc; lớp minh họa và vị trí gần đúng tính 0 |
| C | T: nhất quán nội tại | 1 khi vị trí trong tin giải được sang xã mới |
| C | G: gọi lại | 1 khi kết quả gọi lại gần nhất là xác nhận; −1 khi sai thông tin; 0 khi chưa gọi |
| C | M: mâu thuẫn | 1 khi có tin báo "đã an toàn" mâu thuẫn với sự vụ |
| A | Mức phân giải vị trí | Tọa độ 0,7; số nhà 0,6; thôn, tổ 0,45; xã 0,3; không rõ hoặc ngoài địa bàn 0 |
| A | Có liên lạc | Cộng 0,3; A tối đa bằng 1 |
| Kiểm lại | Sự vụ ở Hình 4.3 | Một nguồn, vị trí giải tới xã: C = 0,20 + 0,15 = 0,35; A = 0,3 |
| Kiểm lại | Sự vụ ở Hình 4.4 | Ba nguồn độc lập, mưa vượt ngưỡng, vị trí giải được: C = 0,20 + 0,30 + 0,20 + 0,15 = 0,85 |

C không dùng để loại tin hay hạ P1. Vùng ngập minh họa hoặc vị trí gần đúng không cộng vào C, nhưng sàn P1 vẫn coi đó là dấu hiệu ở trong vùng nước, vì xếp thừa an toàn hơn bỏ sót; khi đó quyết định mang thêm mã `R_VUNG_NGAP_MINH_HOA` hoặc `R_VUNG_NGAP_GAN_DUNG` để người trực biết mức này dựa trên căn cứ yếu. Tin mới làm mức tính lại thấp hơn P1 thì đề nghị hạ bị POL-001 chặn. Công thức không dùng văn phong, dấu hay kênh gửi. Trên S1 (trong mẫu), hệ thống không bỏ sót tin P1 nào (22/22 tin), với precision P1 theo tin 0,688: đây là đánh đổi có chủ ý của sàn P1 (mục 4.4.2). Từ chối kiểu conformal theo [43] đã có mã nhưng để tắt, vì kịch bản hiệu chuẩn S3 chỉ cho 10 sự vụ dùng được trong khi cần ít nhất 19.

### 2.8.5 Đề xuất điều động theo tầng

Phân công được mô hình hóa thành bài toán định tuyến phương tiện (VRP) với phương án khởi đầu từ bộ giải mã nguồn mở VROOM [44]. Mỗi đội sẵn sàng có loại phương tiện (ca nô, đường bộ, đi bộ), kỹ năng, sức chứa và tối đa 3 điểm trong một phương án. Điểm cần tới là các sự vụ P1, P2 có vị trí dùng được, trong địa bàn và chưa có đội; P3 không được điều động.

VROOM tối đa hóa tổng điểm ưu tiên của các việc được giao, nên nếu giải một lần, hai sự vụ P2 gần đội có thể đẩy một P1 ở xa ra ngoài. Vì vậy tầng P1 được giải trước với mọi đội rảnh, tầng P2 giải sau trên phần năng lực còn lại, xuất phát từ điểm P1 sau cùng của đội. Nếu VROOM lỗi, hệ thống khởi đầu bằng phương án dự phòng tham lam: P1 trước, mỗi sự vụ nhận đội rảnh gần nhất.

Tổng quãng đường ngắn chưa chắc là người nguy hiểm nhất được tới sớm. Vì vậy mô-đun `arrival.py` sửa dần phương án khởi đầu của từng tầng theo danh sách mục tiêu có thứ tự: ít sự vụ không có đội nhất; nếu buộc phải để lại thì để lại ca có U thấp; sau đó mới tới tổng thời gian tới nơi có nhân với U. Kết quả không bao giờ kém phương án khởi đầu theo thứ tự này. Nhóm đông hơn sức chứa của một đội được tách thành lệnh chính và đội hỗ trợ.

Với đội đường bộ trên S1, thời gian đi lấy từ bảng tính sẵn theo mạng đường OpenStreetMap (OSM), lưu trên máy; bảng này chưa tránh vùng ngập. Đội ca nô và các chặng không có trong bảng dùng ước tính: khoảng cách đường chim bay nhân 1,4, chia tốc độ giả định (ca nô 12 km/h, đường bộ 20 km/h, đi bộ 3,5 km/h). Mỗi điểm trước cộng 15 phút xử lý. Bộ tìm đường tránh vùng ngập đã có mã, mới kiểm bằng dữ liệu thử, trình diễn không bật. Giao diện luôn ghi nguồn của thời gian. P1 không có đội phù hợp ở lại `TRIAGED` kèm cảnh báo `ALERT:P1_KHONG_DU_DOI` cho người chỉ huy, và màn điều động ghi lý do từng sự vụ chưa có đội; hệ thống không tự leo thang.
