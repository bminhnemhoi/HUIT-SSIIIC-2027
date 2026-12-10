# CHƯƠNG 2: PHÂN TÍCH HỆ THỐNG

Chương này phân tích {{TEN_SAN_PHAM}} ở mức nghiệp vụ, rồi phân tích các thuật toán xử lý thông minh; mọi công thức và ngưỡng đều lấy từ mã nguồn đang chạy ở GĐ0.

Cách đọc các mã dùng trong chương: UC01–UC14 là ca sử dụng; CN01–CN14 là yêu cầu chức năng; PCN01–PCN10 là yêu cầu phi chức năng; F01–F28 là mã tính năng trong danh mục của nhóm; POL-001… là luật chính sách; I1–I7 là bất biến của máy trạng thái; mã bắt đầu bằng `R_` là luật xếp mức. Mã chữ in hoa như `TRIAGED` là tên trạng thái trong mã nguồn, có diễn giải tiếng Việt ở Hình 2.3.

## 2.1 Tác nhân và người sử dụng

Từ quy trình ở mục 1.2.2 và năm kiểu thất bại ở Bảng 1.2, nhóm xác định năm vai trò người dùng, một vai diễn tập và một hệ thống ngoài (Bảng 2.1). Cán bộ trực xã là người dùng chính; người chỉ huy làm được mọi việc của cán bộ trực xã, cộng thêm quyền duyệt lệnh điều động và xuất báo cáo ra ngoài.

Quyền gắn với vai trò và được kiểm ở phía máy chủ, trong giao diện lập trình ứng dụng (API), không chỉ bằng cách khóa nút trên giao diện. Chỉ người chỉ huy duyệt được lệnh điều động và xuất tệp CAP 1.2 cho cấp trên; cán bộ trực xã bấm duyệt thì bị luật POL-004 chặn. Ở GĐ0, danh tính là danh tính demo gửi qua hai tiêu đề HTTP `X-Actor-Id` và `X-Actor-Role`; đăng nhập và phạm vi theo xã là tính năng F26 của GĐ1. Ngoại lệ: để buổi diễn tập không phụ thuộc đăng nhập, lệnh phát lại và đặt lại dữ liệu diễn tập ở GĐ0 vẫn chạy khi không kèm danh tính, nhật ký ghi tác nhân `khong-ro-danh-tinh`; khai vai trò khác người chỉ huy hoặc quản trị thì bị chặn. GĐ1 sẽ bắt buộc danh tính cho hai lệnh này.

Bảng 2.1: Tác nhân và vai trò trong hệ thống

| Tác nhân | Mã vai trò | Trách nhiệm | Quyền đặc thù |
|---|---|---|---|
| Người dân, người thân ở xa | Không cần danh tính | Gửi tin cầu cứu, tra trạng thái bằng mã theo dõi | Chỉ thấy trạng thái tin của mình qua mã |
| Cán bộ trực xã | `truc_xa` | Theo dõi hàng đợi, gọi lại, ghim vị trí, duyệt ca bất định, yêu cầu đề xuất điều động | Đổi mức có lý do; không duyệt được lệnh điều động |
| Người chỉ huy | `chi_huy` | Mọi việc của cán bộ trực xã; duyệt hoặc từ chối phương án điều động | Duyệt lệnh (I1, POL-004); xuất CAP 1.2 (POL-006) |
| Đội trưởng đội cứu hộ | `doi_truong` | Nhận nhiệm vụ, báo trạng thái tại hiện trường | Chỉ cập nhật sự vụ đã giao cho đội |
| Quản trị | `quan_tri` | Vận hành hệ thống, chuẩn bị buổi diễn tập | Phát lại, đặt lại dữ liệu diễn tập (POL-011) |
| Người điều khiển diễn tập (vai, không phải tài khoản riêng) | `chi_huy` hoặc `quan_tri`; GĐ0 chấp nhận cả yêu cầu không danh tính | Phát lại kịch bản, đặt lại dữ liệu diễn tập | Chỉ khi dữ liệu ở trạng thái diễn tập |
| Cấp trên (hệ thống ngoài) | Không áp dụng | Ban Chỉ huy PTDS tỉnh, tổng đài 112, 113 | Nhận báo cáo nhanh và tệp CAP 1.2 do người chỉ huy xuất |

## 2.2 Mô hình ca sử dụng

Hình 2.1 là sơ đồ ca sử dụng; Bảng 2.2 mô tả 14 ca sử dụng cùng trạng thái ở GĐ0. Người chỉ huy nối với cán bộ trực xã bằng quan hệ tổng quát hóa: dùng được mọi ca của cán bộ trực xã, cộng thêm duyệt lệnh điều động và xuất báo cáo.

Ca "Kiểm tra chính sách" được bao hàm («include») trong bốn ca có hệ quả: UC05 (đổi mức, bác bỏ), UC08 (duyệt lệnh điều động), UC11 (xuất báo cáo ra ngoài) và UC13 (đặt lại dữ liệu diễn tập). Mỗi thao tác trong bốn ca này đi qua cổng luật chính sách trước khi có tác dụng; khi bị chặn, máy chủ trả mã luật để giao diện hiện nguyên văn. Nhờ vậy, quy định như "chỉ con người hạ mức P1" trở thành điều kiện kiểm được bằng kiểm thử tự động. UC14 vẽ nét đứt vì kênh Zalo, SMS và bản ghi tổng đài mới là thiết kế cho GĐ1.

![Hình 2.1: Sơ đồ ca sử dụng của {{TEN_SAN_PHAM}}](../hinh/h2-1-use-case.png)

Bảng 2.2: Danh sách ca sử dụng

| Mã | Tên ca sử dụng | Tác nhân | Trạng thái ở GĐ0 |
|---|---|---|---|
| UC01 | Gửi tin cầu cứu | Người dân | Đã có (cổng web) |
| UC02 | Tra cứu trạng thái bằng mã theo dõi | Người dân | Đã có |
| UC03 | Theo dõi hàng đợi và bản đồ sự vụ | Cán bộ trực xã | Đã có |
| UC04 | Xem bằng chứng và lý do xếp mức | Cán bộ trực xã, người chỉ huy | Đã có; chưa hiện tin gốc đã che số |
| UC05 | Duyệt, sửa vị trí, đổi mức, bác bỏ sự vụ | Cán bộ trực xã | Đã có |
| UC06 | Ghi kết quả gọi lại xác minh | Cán bộ trực xã | Đã có |
| UC07 | Yêu cầu đề xuất phương án điều động | Cán bộ trực xã, người chỉ huy | Đã có |
| UC08 | Duyệt từng lệnh điều động | Người chỉ huy | Đã có; chưa đổi đội trong một lệnh |
| UC09 | Cập nhật trạng thái nhiệm vụ | Đội trưởng đội cứu hộ | Mô phỏng |
| UC10 | Xem và kiểm tra nhật ký quyết định | Cán bộ trực xã, người chỉ huy | Đã có |
| UC11 | Lập báo cáo nhanh, xuất CAP 1.2 | Người chỉ huy; cấp trên nhận | Đã có; tệp tải về máy |
| UC12 | Phát lại kịch bản diễn tập | Người điều khiển diễn tập | Đã có |
| UC13 | Đặt lại dữ liệu diễn tập | Người điều khiển diễn tập | Đã có |
| UC14 | Gửi tin qua Zalo, SMS, tổng đài | Người dân | Thiết kế (GĐ1) |

## 2.3 Yêu cầu chức năng

Bảng 2.3 liệt kê 14 yêu cầu chức năng của phần lõi, mỗi yêu cầu gắn với mã tính năng trong danh mục 28 tính năng của nhóm (mục 4.2). Cột trạng thái dùng bốn mức: "Đã có" là đã cài đặt và có kiểm thử tự động; "Một phần" là còn thiếu phần đã nêu; "Mô phỏng" là có giao diện nhưng dữ liệu chưa đến từ kênh thật; "Thiết kế" là mới có đặc tả.

Ba chỗ chưa đầy đủ: màn hiện trường (CN10) lấy dữ liệu từ hàng đợi chung, chưa phải ứng dụng riêng của đội; phản hồi người dân (CN11) mới nằm trong hộp thư đi, chưa gửi qua Zalo hay SMS; lớp vùng ngập của sổ bằng chứng (CN06) là dữ liệu minh họa nên không được cộng vào điểm tin cậy.

Bảng 2.3: Yêu cầu chức năng

| Mã | Yêu cầu | Tính năng | Trạng thái ở GĐ0 |
|---|---|---|---|
| CN01 | Nhận tin qua cổng web và trình phát lại, cấp mã theo dõi | F05, F16, F04 | Đã có |
| CN02 | Tách số điện thoại khi nhận; chuẩn hóa tiếng Việt không dấu, viết tắt | F05, F06 | Đã có |
| CN03 | Trích xuất trường có kiểu từ văn bản tin | F07 | Đã có (bộ quy tắc; LLM tùy chọn) |
| CN04 | Giải địa danh cũ sang đơn vị hành chính mới | F08 | Đã có |
| CN05 | Gộp trùng tin về cùng một hộ, kèm lý do | F09 | Đã có |
| CN06 | Sổ bằng chứng, điểm tin cậy, ghi kết quả gọi lại | F10 | Một phần |
| CN07 | Xếp ưu tiên có sàn P1 và từ chối tự quyết | F11 | Đã có |
| CN08 | Duyệt, sửa, đổi mức, bác bỏ có lý do | F13 | Đã có |
| CN09 | Đề xuất phương án và duyệt từng lệnh điều động | F14 | Đã có |
| CN10 | Theo dõi trạng thái nhiệm vụ tại hiện trường | F15 | Mô phỏng |
| CN11 | Phản hồi người dân theo mẫu đã duyệt | F16 | Một phần |
| CN12 | Lập báo cáo nhanh, xuất CAP 1.2 | F17 | Đã có |
| CN13 | Kiểm tra luật chính sách, ghi nhật ký chuỗi băm | F18, F02 | Đã có |
| CN14 | Phát lại kịch bản và đặt lại dữ liệu diễn tập | F04 | Đã có |

## 2.4 Yêu cầu phi chức năng

Bảng 2.4 nêu mười yêu cầu phi chức năng và cách kiểm chứng. Ba yêu cầu chi phối thiết kế nhiều nhất là bảo vệ dữ liệu cá nhân, giám sát của con người và hoạt động ngoại tuyến.

Về dữ liệu cá nhân, pháp luật cho phép xử lý dữ liệu cá nhân không cần sự đồng ý của chủ thể để bảo vệ tính mạng trong tình huống khẩn cấp, kèm nghĩa vụ giám sát [36], theo Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15 [37] và Nghị định 356/2025/NĐ-CP [38]. Vì vậy hệ thống chỉ thu trường cần cho cứu nạn và tách số điện thoại ngay khi nhận; các bước xử lý chỉ thấy mã tham chiếu đã băm. Trước khi dùng dữ liệu thật vẫn cần đánh giá tác động xử lý dữ liệu cá nhân (DPIA).

Về giám sát của con người, Luật Trí tuệ nhân tạo số 134/2025/QH15 xác định AI không thay thẩm quyền quyết định của con người trong cơ quan nhà nước [39]. Nhóm dùng thêm Điều 14 của Đạo luật AI của Liên minh châu Âu làm tham chiếu thiết kế, không phải quy định áp dụng [40]. Từ đó có PCN02: mọi tác động ra ngoài đặt sau một điểm dừng chờ người có thẩm quyền và đi qua cổng luật chính sách.

Bảng 2.4: Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu | Cách kiểm chứng |
|---|---|---|---|
| PCN01 | An toàn quyết định | LLM không xếp mức, không phân công; P1 do hệ thống đặt phải có luật tính mạng; hệ thống không tự hạ P1, không tự bác bỏ | Bộ kiểm của `TriageDecision`; POL-001, POL-005; kiểm thử sàn P1 |
| PCN02 | Giám sát của con người | Tác động ra ngoài đặt sau điểm dừng `interrupt()` và qua cổng luật chính sách | Kiểm thử: không có đường giao việc khi chưa duyệt (I1, POL-004) |
| PCN03 | Bảo vệ dữ liệu cá nhân | Tách số điện thoại khi nhận; bước xử lý chỉ thấy mã tham chiếu; không gửi dữ liệu chưa che tới LLM đám mây | POL-003; kiểm thử che số, kể cả số bị chèn ký tự vô hình |
| PCN04 | Phân quyền | Quyền kiểm ở máy chủ theo vai trò: lệnh nghiệp vụ thiếu danh tính trả 401, bị luật chặn trả 403, sai trạng thái trả 409; lệnh diễn tập ở GĐ0 là ngoại lệ (mục 2.1) | Kiểm thử API; cán bộ trực xã duyệt lệnh nhận 403 (Hình 4.7) |
| PCN05 | Truy vết, giải trình | Mỗi chuyển trạng thái đúng một mục nhật ký; quyết định ghi lý do, mã luật, phiên bản bộ luật | Kiểm tra chuỗi sau phát lại S1: 568 mục, hợp lệ |
| PCN06 | Hoạt động ngoại tuyến | Chạy trọn quy trình ở chế độ OFFLINE trên một máy | Kiểm toán socket: 0 kết nối ra ngoài qua 698 yêu cầu HTTP (mục 4.4.4) |
| PCN07 | Ổn định khi đầu ra LLM lỗi | Đầu ra LLM qua schema và kiểm tra ngữ nghĩa; lỗi thì dùng kết quả bộ quy tắc, không mất tin | Kiểm thử dịch vụ trích xuất |
| PCN08 | Hiệu năng | Cấp mã theo dõi ≤ 5 giây; có mức ưu tiên ≤ 90 giây (phân vị 90); lập phương án ≤ 10 giây với 200 sự vụ, 50 đội [Mục tiêu] | Số đo trong phòng ở mục 4.4.3; đo tải ở GĐ1 |
| PCN09 | Khả dụng giao diện | Tiếng Việt; bàn trực ba vùng cho màn hình từ 1366 px; mọi quyết định hiện lý do, mã luật, nhãn nguồn | 142 kiểm thử web, 2 kiểm thử đầu–cuối; ảnh ở mục 4.3 |
| PCN10 | Giấy phép, bảo trì | Không dùng phụ thuộc AGPL, GPL hay phi thương mại trong `backend/`, `web/`; mã đạt ruff, pyright | Kiểm giấy phép tự động trên hệ thống tích hợp liên tục (CI); ruff, pyright 0 lỗi |

## 2.5 Quy trình nghiệp vụ đề xuất

Hình 2.2 vẽ quy trình đề xuất dưới dạng sơ đồ làn bơi, cùng cách vẽ với Hình 1.1. Người dân gửi tin qua cổng web và nhận ngay mã theo dõi; hệ thống tách số điện thoại trước mọi bước khác, rồi tự chạy các bước xử lý. Tin chưa có vị trí dùng được sang nhánh `NEED_INFO`: vẫn được xếp mức, nhưng chưa vào phương án điều động cho tới khi cán bộ trực gọi lại và ghim vị trí.

![Hình 2.2: Quy trình nghiệp vụ đề xuất với hai điểm dừng chờ người duyệt](../hinh/h2-2-quy-trinh-de-xuat.png)

Hệ thống có hai điểm dừng chờ người (ô cam trong Hình 2.2). Điểm dừng thứ nhất chỉ dành cho ca hệ thống từ chối tự quyết, chờ cán bộ trực gọi lại, sửa vị trí, chọn mức hoặc bác bỏ có lý do; các ca đã có mức vào thẳng hàng đợi và vẫn sửa được bất cứ lúc nào. Phương án điều động do bộ giải lập dừng ở điểm dừng thứ hai, nơi người chỉ huy duyệt từng lệnh; lệnh được duyệt sinh thẻ nhiệm vụ, tin phản hồi theo mẫu và mục nhật ký.

So với Hình 1.1, ba điểm nghẽn được xử lý trực tiếp: ghi chép tay (hàng đợi chung có mã), một hộ được báo nhiều lần (gộp trùng có lý do) và không biết ai đã nhận (trạng thái sự vụ, nhật ký có tên người duyệt). Gọi lại xác minh và quyết định điều động vẫn thuộc về con người, vì đó là nơi trách nhiệm pháp lý nằm.

## 2.6 Mô hình trạng thái sự vụ

Mỗi sự vụ có vòng đời gồm 16 trạng thái và đúng 26 phép chuyển trạng thái hợp lệ, khai báo trong bảng `ALLOWED` của mô-đun `domain/state_machine.py` (Hình 2.3). Năm nhóm trạng thái là: tiếp nhận (`RECEIVED`, `NORMALISED`, và `NEED_INFO` khi thiếu vị trí dùng được); kiểm chứng (`CLUSTERED`, `UNCONFIRMED` chưa xác minh nhưng vẫn hiển thị, `CONFIRMED` đã xác minh bằng gọi lại); quyết định (`TRIAGED`, `REVIEW`, `PROPOSED`, `ASSIGNED`); hiện trường (`EN_ROUTE`, `BLOCKED`); kết thúc và ngoại lệ (`ESCALATED`, `STALE`, `REJECTED`, `RESOLVED`). `RESOLVED` là trạng thái kết thúc; `REJECTED` đóng sự vụ nhưng mở lại được khi có tin mới mâu thuẫn.

Mọi thay đổi trạng thái chỉ đi qua hàm `transition()`: hàm kiểm bảng chuyển và các bất biến trước, rồi ghi đúng một mục nhật ký; chuyển bị từ chối không sinh mục nào. Hình 2.3 tô đậm các chuyển chỉ con người được làm hoặc cần bằng chứng do người ghi, như vào `ASSIGNED`, `REJECTED` hay `CONFIRMED`. Hạ mức P1 là thay đổi mức, không phải chuyển trạng thái, và chỉ con người có vai trò, có lý do mới làm được (I3).

Chuyển `TRIAGED` → `ESCALATED` có trong máy trạng thái nhưng GĐ0 chưa có lệnh API tương ứng, nên Hình 2.3 vẽ nét đứt. Khi P1 không có đội phù hợp hoặc quá hạn, hệ thống sinh cảnh báo `ALERT:P1_KHONG_DU_DOI` hay `ALERT:P1_QUA_HAN` và giữ sự vụ trong hàng chờ; người chỉ huy đề nghị cấp trên hỗ trợ qua kênh chỉ huy, ngoài hệ thống. Lệnh leo thang được xếp vào GĐ1.

![Hình 2.3: Máy trạng thái sự vụ với 16 trạng thái và 26 phép chuyển hợp lệ](../hinh/h2-3-may-trang-thai.png)

## 2.7 Quy tắc nghiệp vụ và bất biến

Bảy bất biến I1–I7 là các quy tắc nghiệp vụ không được phá trong mọi trường hợp (Bảng 2.5); chúng biến các yêu cầu ở mục 2.4 thành điều kiện máy kiểm được. Hai bất biến về thời gian dùng tham số cấu hình: thời hạn T = 30 phút cho I4 và X = 6 giờ cho I5; đề án đặt mục tiêu T = 10 phút, cấu hình theo địa bàn [Mục tiêu]. Một tác vụ nền kiểm I4 và I5 mỗi 30 giây, kể cả khi không phát lại kịch bản.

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

Phần thông minh ở GĐ0 gồm bốn việc máy làm thay người, mỗi việc có số đo trên kịch bản S1 (số trong mẫu, mục 4.4): gom 77 tin thành 59 thẻ sự vụ không cần nhập tay; giải đúng xã mới cho 0,955 số tin có nhãn xã; đưa cả 22 tin P1 lên đầu hàng đợi kèm lý do và chuyển 11 tin bất định sang chờ người duyệt; lập phương án 23 lệnh cho 23 sự vụ P1 có vị trí dùng được trong chưa tới một giây. Bộ giải chia tầng để thêm hay bớt sự vụ P2 không đổi được việc giao của P1 nào; tính chất này có hai kiểm thử tự động riêng.

Bảng 2.6 ánh xạ sáu khả năng "thông minh" của phiếu chấm sang thành phần của hệ thống và mức độ ở GĐ0. Số đo trên S1 chỉ cho thấy đường ống chạy đầu–cuối, không phải độ chính xác thực địa: S1 do nhóm tự sinh, tự gán nhãn, nhãn chưa rà soát độc lập, và quy tắc được chỉnh trên chính tập này.

Bảng 2.6: Sáu khả năng "thông minh" và thành phần đáp ứng

| Khả năng | Thành phần | Cách làm | Mức độ ở GĐ0 |
|---|---|---|---|
| Tự động hóa | `nlp/`, `extraction/`, `geo/`, `fusion/` | Tách số điện thoại, cấp mã theo dõi, chuẩn hóa, trích xuất, giải địa danh, gộp trùng không cần nhập tay | Đã có; chạy cho 77/77 tin của S1 |
| Phân tích | `fusion/evidence.py`, `triage/` | Sổ bằng chứng, điểm tin cậy C, phát hiện mâu thuẫn "đã an toàn" và tin chia sẻ lại | Đã có; vùng ngập minh họa có trọng số 0 |
| Dự đoán | `triage/` (tiêu chí R, W); I4, I5 | Nguy cơ xấu đi theo xu hướng nước trong tin; cờ tin cũ; cảnh báo P1 quá hạn | Một phần; dự báo nguy cơ theo xã (F22) thuộc GĐ1 |
| Đề xuất | `triage/`, `dispatch/`, `comms/` | Mức ưu tiên kèm lý do; phương án điều động kèm thời gian dự kiến đến nơi (ETA); tin phản hồi theo mẫu | Đã có; ETA là ước tính |
| Tối ưu hóa | `dispatch/solver.py` | Bài toán định tuyến giải bằng VROOM theo tầng P1 rồi P2, có sức chứa và số điểm tối đa | Đã có; ma trận thời gian ước tính |
| Hỗ trợ ra quyết định | `graph/`, `policy/`, `ledger/`, `web/` | Hai điểm dừng chờ người; lý do và mã luật trên giao diện; nhật ký kiểm được | Đã có |

Hình 2.4 trình bày đường ống sáu tầng L0–L5: trích xuất có kiểu, quy tắc tất định, bộ giải, luật chính sách, người duyệt và nhật ký chuỗi băm. Mô hình ngôn ngữ chỉ có mặt ở L0, là đường tùy chọn để điền trường; mọi quyết định có hệ quả nằm ở L1–L4, nơi kết quả tái lập và giải thích được. Lý do là chuỗi nhiều bước dựa vào LLM tích lũy lỗi theo độ dài chuỗi [30, 31], trong khi mức ưu tiên phải giải trình được trước người chỉ huy.

![Hình 2.4: Đường ống xử lý sáu tầng L0–L5](../hinh/h2-4-duong-ong-xu-ly.png)

### 2.8.1 Chuẩn hóa và trích xuất có cấu trúc

Người dân nhắn tin lúc hoảng loạn: không dấu, viết tắt, dán số điện thoại giữa câu. Bước chuẩn hóa xóa ký tự vô hình, tách số điện thoại thay bằng nhãn `[SĐT]` kèm mã tham chiếu đã băm, đổi văn bản sang chữ thường không dấu để so khớp và giải viết tắt như "ko", "dc". Vài mẫu cần dấu để khỏi nhầm, như "tới cổ" và "tôi có", nên chạy trên bản gốc.

Kết quả trích xuất là đối tượng `ExtractedRequest`: loại nguy hiểm, nhóm dễ tổn thương, số người, xu hướng nước, vị trí, các cờ "đã an toàn", chia sẻ lại, kêu cứu, mất liên lạc, và độ tin cậy trích xuất. Bộ quy tắc luôn chạy, tất định, không cần mạng; độ tin cậy trích xuất của bộ quy tắc thực chất là mức đầy đủ trường, tăng theo số trường điền được, từ 0,4 tới tối đa 0,8. LLM là đường tùy chọn: đầu ra phải qua schema Pydantic và kiểm tra ngữ nghĩa, vì giải mã có ràng buộc loại được lỗi cấu trúc nhưng không bảo đảm đúng nghĩa [41]. Dấu hiệu tính mạng do bộ quy tắc bắt được luôn được hợp vào kết quả LLM; đầu ra LLM không hợp lệ thì dùng kết quả bộ quy tắc. Mỗi kết quả mang nhãn nguồn `rules`, `cached` hoặc `live` trên giao diện; bản demo dùng `rules` cho cả 77 tin của S1.

### 2.8.2 Giải địa danh cũ – mới

Sau ngày 01/07/2025, nhiều người dân vẫn ghi tên xã, huyện, tỉnh cũ. Bộ giải địa danh nhận tên đơn vị cũ hoặc mới, có dấu hoặc không; tọa độ thập phân, độ–phút–giây hay dùng dấu phẩy thập phân; và mã Plus Code, theo thứ tự ưu tiên tọa độ, Plus Code, đơn vị hành chính. Phần đổi tên dùng thư viện chuyển đổi 63 tỉnh cũ sang 34 tỉnh mới [42], cộng bảng địa danh các xã cũ và mới của tỉnh đang trực, vì người dân thường chỉ ghi tên xã trơn. Bộ giải chấm điểm ứng viên theo bằng chứng trong câu, không đoán khi hai ứng viên ngang điểm, và không gọi dịch vụ trực tuyến nào.

Đầu ra `Location` gồm xã mới, mức phân giải (tọa độ, số nhà, thôn, xã, không rõ), bán kính bất định `uncertainty_m` và cờ `in_area`. Bán kính phản ánh đúng độ chính xác của vị trí: 50 m với ghim GPS, tối thiểu 15 m với Plus Code, bằng bán kính xấp xỉ của cả xã khi chỉ có tâm xã. Tọa độ ngoài lãnh thổ bị từ chối để hỏi lại; tọa độ ngoài địa bàn không bao giờ được đề xuất điều đội. Giới hạn: phép kiểm "trong địa bàn" dùng hợp các khung bao huyện cũ, nên dải sát biên rộng vài km, có nơi khoảng 20 km, vẫn bị coi là trong tỉnh; GĐ1 thay bằng ranh giới xã. Trên S1 (trong mẫu), độ đúng xã là 0,955 trên 67 tin có nhãn xã.

### 2.8.3 Gộp trùng giải thích được

Trong lũ, một hộ thường được hai, ba người thân ở xa báo. Không gộp thì đội cứu hộ có thể chạy hai lần; gộp nhầm thì một hộ "biến mất" khỏi hàng đợi. Hai lỗi này không ngang nhau, nên bộ gộp ưu tiên precision. Tin mới chỉ được so với sự vụ còn mở, theo thứ tự:

1. Khác xã mới (cả hai đã giải được) thì không gộp, kể cả cùng số liên lạc.
2. Cùng số liên lạc (đã băm) thì gộp, kể cả khi sự vụ đã quá 24 giờ chưa cập nhật.
3. Khác số liên lạc thì chỉ xét sự vụ cập nhật trong 24 giờ; hai tọa độ chính xác cách nhau hơn 800 m thì không gộp.
4. Còn lại cộng điểm theo các dấu hiệu có trọng số công khai, gộp khi đạt 0,55.

Điểm gồm các khóa hộ trong văn bản gốc: cùng thôn (0,35), cùng người dạng "bà H." (0,35), cùng mốc như "gần chợ" (0,3), cùng tuổi (0,3), cùng quan hệ như "ông bà ngoại" (0,15). Vị trí chính xác trong bán kính cộng 0,25, cùng xã cộng 0,15; cùng số người hay cùng nhóm dễ tổn thương cộng 0,1 mỗi loại. Độ giống văn bản đo bằng hệ số Jaccard trên các từ phân biệt hộ; khi hệ số vượt 0,12 thì cộng 0,6 × Jaccard, và chỉ tính khi mỗi bên có ít nhất bốn từ như vậy, vì hai tin "cứu với" giống hệt nhau không nói gì về hộ nào. Điểm bị trừ khi hai tin nêu tên hai người khác nhau (0,35), khi một bên là tin cả nhóm như "khoảng 20 hộ" (0,4), hay khi số người lệch nhiều (0,2).

Mỗi lần gộp ghi điểm và lý do đọc được, như "cách nhau 120 m", vào nhật ký và hiện cho người trực. Trên S1 (trong mẫu), precision theo cặp là 0,958 (23/24 cặp), recall 0,59 (23/39 cặp): đúng chủ ý ưu tiên precision, nhưng còn nhiều cặp chưa gộp (mục 4.4.2). Nút tách cụm được xếp vào GĐ1.

### 2.8.4 Xếp ưu tiên có sàn P1 và từ chối tự quyết

Mức ưu tiên phải tái lập và giải thích được, nên LLM không xếp mức; mã tất định xếp mức trên các trường đã trích, theo ba bước. Bước thứ nhất là sàn P1: chỉ cần một trong bảy luật tính mạng kích hoạt là sự vụ thành P1, bất kể điểm U hay C. Bảy luật đó là:

1. `R_TINH_MANG_MAC_KET_NUOC_LEN`: mắc kẹt trong khi nước chưa rút;
2. `R_TINH_MANG_TRE_SO_SINH_NUOC`: có trẻ sơ sinh trong vùng nước;
3. `R_TINH_MANG_KHONG_TU_DI_CHUYEN`: người không tự di chuyển được (nằm liệt, khuyết tật) trong vùng nước;
4. `R_TINH_MANG_CAP_CUU_Y_TE`: cần cấp cứu y tế;
5. `R_TINH_MANG_SAT_LO`: sạt lở hoặc sập nhà có người ở hiện trường;
6. `R_TINH_MANG_NGUOI_GIA_NUOC_LEN`: người già khi nước đang lên;
7. `R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP`: mất liên lạc với người khó tự sơ tán trong vùng nước.

Dấu hiệu chỉ đến từ tin chia sẻ lại thì chuyển người xác minh nguồn. Bước thứ hai là từ chối tự quyết: sự vụ chỉ gồm tin "đã an toàn" xếp P3 để theo dõi; còn tin mâu thuẫn, độ tin cậy trích xuất dưới 0,5, C dưới 0,25, hay lời kêu cứu chưa rõ nguy hiểm (`R_KEU_CUU`) đều thành "chờ người duyệt", kèm lý do. Bước thứ ba áp cho các ca còn lại: ca chỉ thiếu nhu yếu phẩm, không có nhóm dễ tổn thương, là P3; các ca khác có U ≥ 40 là P2, dưới 40 là P3. Trong cùng mức, hàng đợi xếp theo U giảm dần. Điểm khẩn cấp U tính theo công thức (2.1), với sáu tiêu chí ở Bảng 2.7; trọng số hiện là minh họa, sẽ hiệu chỉnh cùng cán bộ bằng phương pháp phân tích thứ bậc (AHP) [Mục tiêu].

U = 100 × (0,30 × L + 0,20 × V + 0,15 × W + 0,15 × R + 0,10 × N + 0,10 × I)     (2.1)

Bảng 2.7: Các tiêu chí của điểm khẩn cấp U

| Ký hiệu | Tiêu chí | Trọng số | Cách tính ở GĐ0 (thang 0–1) |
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

| Điểm | Thành phần | Giá trị ở GĐ0 |
|---|---|---|
| C | Đ: nguồn độc lập | 0 với một nguồn; 0,6 với hai nguồn; 1 với từ ba nguồn |
| C | K: khớp vùng ngập | 1 khi có bằng chứng vùng ngập không phải dữ liệu minh họa; ở GĐ0 luôn bằng 0 |
| C | T: nhất quán nội tại | 1 khi vị trí trong tin giải được sang xã mới |
| C | G: gọi lại | 1 khi kết quả gọi lại gần nhất là xác nhận; −1 khi sai thông tin; 0 khi chưa gọi |
| C | M: mâu thuẫn | 1 khi có tin báo "đã an toàn" mâu thuẫn với sự vụ |
| A | Mức phân giải vị trí | Tọa độ 0,7; số nhà 0,6; thôn, tổ 0,45; xã 0,3; không rõ hoặc ngoài địa bàn 0 |
| A | Có liên lạc | Cộng 0,3; A tối đa bằng 1 |
| Kiểm lại | Sự vụ ở Hình 4.3 | Một nguồn, vị trí giải tới xã: C = 0,20 + 0,15 = 0,35; A = 0,3 |
| Kiểm lại | Sự vụ ở Hình 4.4 | Ba nguồn độc lập, vị trí giải được: C = 0,20 + 0,30 + 0,15 = 0,65 |

C không dùng để loại tin hay hạ P1. Lớp vùng ngập minh họa không cộng vào C, nhưng sàn P1 vẫn coi nó là dấu hiệu ở trong vùng nước, vì xếp thừa an toàn hơn bỏ sót; khi đó quyết định mang thêm mã `R_VUNG_NGAP_MINH_HOA`. Tin mới làm mức tính lại thấp hơn P1 thì đề nghị hạ bị POL-001 chặn. Công thức không dùng văn phong, dấu hay kênh gửi. Trên S1 (trong mẫu), hệ thống không bỏ sót tin P1 nào (22/22 tin), với precision P1 theo tin 0,55: đây là đánh đổi có chủ ý của sàn P1 (mục 4.4.2). Ngưỡng từ chối sẽ được hiệu chuẩn bằng từ chối kiểu conformal theo [43], trên tập giữ riêng [Mục tiêu].

### 2.8.5 Đề xuất điều động theo tầng

Phân công được mô hình hóa thành bài toán định tuyến phương tiện (VRP) và giải bằng bộ giải mã nguồn mở VROOM [44]. Mỗi đội sẵn sàng có loại phương tiện (ca nô, đường bộ, đi bộ), sức chứa và tối đa 3 điểm trong một phương án. Điểm cần tới là các sự vụ P1, P2 có vị trí dùng được, trong địa bàn và chưa có đội; P3 không được điều động.

VROOM tối đa hóa tổng điểm ưu tiên của các việc được giao, nên nếu giải một lần, hai sự vụ P2 gần đội có thể đẩy một P1 ở xa ra ngoài. Vì vậy tầng P1 được giải trước với mọi đội rảnh, tầng P2 giải sau trên phần năng lực còn lại, xuất phát từ điểm P1 sau cùng của đội. Trong một tầng, điểm ưu tiên của mỗi việc là U. Nếu VROOM lỗi, hệ thống dùng phương án dự phòng tham lam: P1 trước, mỗi sự vụ nhận đội rảnh gần nhất.

ETA ở GĐ0 là ước tính: khoảng cách đường chim bay nhân 1,4, chia tốc độ giả định (ca nô 12 km/h, đường bộ 20 km/h, đi bộ 3,5 km/h), cộng 15 phút xử lý ở mỗi điểm trước. Định tuyến theo đường thật, tránh vùng ngập là kế hoạch GĐ1. Phương án không có lệnh nào vẫn được lưu, với trạng thái `KHONG_CO_LENH`. P1 không có đội phù hợp ở lại `TRIAGED` kèm cảnh báo `ALERT:P1_KHONG_DU_DOI` cho người chỉ huy; hệ thống không tự leo thang.
