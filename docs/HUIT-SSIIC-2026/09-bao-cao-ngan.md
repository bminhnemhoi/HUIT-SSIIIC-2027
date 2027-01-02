Bản nháp do trợ lý AI soạn từ tài liệu trong repo; đội rà soát trước khi nộp.

# [Tên dự án]: trợ lý điều phối yêu cầu cứu nạn cấp xã

Báo cáo ngắn Vòng Loại HUIT SSIIC 2026 · Đội [Tên đội] · GVHD [GVHD] · Mã nguồn [Liên kết repo]

*Quy ước:* [nguồn] sau số liệu bên ngoài; [S]: nguồn thứ cấp; [Mục tiêu]: chỉ tiêu, ước tính chưa đo.

## 1. Vấn đề và người dùng

**Thiệt hại lớn, chỗ tắc ở khâu xử lý tin.** Năm 2025 thiên tai làm 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [Tiền Phong, 1/4/2026]. Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh, có người ngồi trên mái nhà 16 tiếng [24h/PLO, 20/11/2025]. Trong bão Harvey (Mỹ, 2017), 1.667 tweet xin cứu có địa chỉ chỉ còn 824 địa chỉ sau khi khử trùng và loại địa chỉ sai [Zou và cs., arXiv:2111.07187].

**Người dùng:** Ban Chỉ huy Phòng thủ dân sự cấp xã, trưởng ban là Chủ tịch UBND xã (Nghị định 200/2025/NĐ-CP) [Luật sư Việt Nam, 11/7/2025], cán bộ không chuyên trách [Tiền Phong, 12/8/2025].

**Hiện nay:** bàn trực đọc từng bình luận, gọi từng số; người thân ở xa báo hộ nên một hộ bị báo nhiều lần [VnExpress, 21/11/2025]. Bản đồ tình nguyện thongtincuuho.org (lũ Thái Nguyên, 10/2025) có gần 3.000 người dùng trong chưa đầy 24 giờ, nhưng nhóm làm tự nêu dữ liệu trùng, lỗi thời, chưa xác minh [Kenh14, 11/10/2025]. Kể cả 112 và bản đồ SOS của Zalo, chưa thấy công cụ nào làm đủ bốn việc: gộp trùng xuyên kênh, kiểm chứng, theo dõi trạng thái, bàn giao vào chuỗi chỉ huy (bản mô tả mục 2.2–2.3).

## 2. Giải pháp

[Tên dự án] là trợ lý AI giúp Ban Chỉ huy Phòng thủ dân sự cấp xã gom, gộp trùng, kiểm chứng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn; AI đề xuất, người chỉ huy quyết định, đúng với Luật Trí tuệ nhân tạo 134/2025/QH15 (AI không thay thẩm quyền quyết định trong cơ quan nhà nước) [Báo Lâm Đồng, 12/2/2026]; bổ sung, không thay thế tổng đài 112 và 113.

## 3. Kiến trúc và công nghệ

```text
Cổng web · trình phát lại · (thiết kế: Zalo, SMS, tổng đài)
  │ che số điện thoại, lưu tin đã che; số thật vào kho PII riêng (trong bộ nhớ ở GĐ0)
  ▼
Supervisor tất định: 3 đồ thị LangGraph 1.3 StateGraph (tiếp nhận, duyệt, điều động)
                     + máy trạng thái sự vụ 16 trạng thái, bất biến I1–I7
  ├─ Trích xuất: bộ quy tắc | LLM theo schema Pydantic (tùy chọn)
  ├─ Vị trí: tên xã cũ → mới, vòng sai số, kiểm ngoài địa bàn
  ├─ Gộp trùng + xếp mức: sàn P1 + điểm U + từ chối → interrupt(): bàn trực duyệt
  ├─ Điều động: VROOM theo tầng P1 → P2 → interrupt(): chỉ huy duyệt từng lệnh
  └─ Policy-as-code POL-001…006, POL-011: CHO_PHEP | HOI_NGUOI | CHAN
  ▼
Thẻ nhiệm vụ · tin theo mẫu · sitrep + CAP 1.2 · nhật ký chỉ ghi thêm, chuỗi băm SHA-256
Web Next.js 16 + MapLibre + PMTiles cục bộ ← SSE từ FastAPI (Python 3.12)
```

- **Xếp mức bằng quy tắc:** một luật tính mạng khớp là đủ P1 (mọi tin chỉ là chia sẻ lại thì chờ người xác minh nguồn); trong cùng mức xếp theo điểm U sáu tiêu chí, trọng số minh họa [Mục tiêu]. LLM không xếp mức vì khi áp phân loại START chỉ đúng 63,9% [Franc và cs., JMIR 2024].
- **Policy-as-code:** POL-001 chỉ cho người hạ P1, kèm lý do (hệ thống đề nghị hạ thì bị chặn, ghi `POLICY:CHAN`, sự vụ giữ P1 và trạng thái); POL-003 chặn gửi số điện thoại tới LLM đám mây; POL-004, POL-006 chỉ cho người chỉ huy giao nhiệm vụ và xuất CAP.
- **Nhật ký chuỗi băm SHA-256:** sửa hay xóa một dòng ở giữa làm gãy chuỗi; cắt đuôi thì chưa phát hiện được vì băm cuối chưa được neo ra ngoài. "Làm mới dữ liệu demo" (POL-011) không xóa nhật ký: ghi `DEMO_RESET`, cất chuỗi cũ, mở chuỗi mới.
- **LLM tùy chọn** (Ollama cục bộ, hoặc đám mây với văn bản đã che số) chỉ điền trường trích xuất qua schema Pydantic, kết quả mang nhãn `rules`, `cached` hoặc `live`; demo không dùng LLM.

## 4. Chức năng nổi bật

<!-- Ảnh chụp tự động 10/12/2026 bằng Playwright (1366×768, vai trò chỉ huy, OFFLINE, chỉ bộ quy tắc) trên bản gộp cuối fix/gd0-an-toan 7756e52 + fix/gd0-ban-do-demo 9f1b288 (cây 9027731); bản gốc ở demo-assets/shots. Mã đổi sau đó thì chụp lại. -->

**4.1. Hàng đợi sự vụ có lý do.** Phát S1 (77 tin tổng hợp theo lũ Đông Đắk Lắk 19–21/11/2025) ở 2000×: P1 lên đầu, bản đồ gom cụm; mở một P1 thấy luật đã khớp, nhãn `rules`, điểm U, số tin đã gộp, vòng sai số.

![Hình 1: Sự vụ P1 sau khi phát lại S1: bốn luật tính mạng đã khớp, nhãn rules](hinh/06-su-vu-p1-luat-tinh-mang-nhan-rules.png)

**4.2. Giám khảo tự gõ tin.** Tin gõ ở Cổng người dân nhận mã theo dõi, hiện trên bàn trực. Lần chạy thử cuối: tin không dấu dùng tên xã cũ ("xa Hoa My Dong") ra P1 ở xã mới Hòa Mỹ; tin ghi địa chỉ ở Hà Nội không giải được vị trí nên chờ người duyệt, không vào phương án (Hình 2). Theo kiểm thử (lần chạy này không thử), tọa độ ngoài tỉnh mang nhãn "Ngoài địa bàn — cần xác minh"; phép kiểm dùng khung bao các huyện cũ nên dải sát biên (vài km, có chỗ khoảng 20 km) vẫn tính là trong tỉnh.

![Hình 2: Tin ghi địa chỉ ở Hà Nội: chờ người duyệt, chưa có vị trí dùng được](hinh/13-ban-truc-tin-ngoai-dia-ban-cho-nguoi-duyet.png)

![Hình 3: Phương án điều động chờ chỉ huy duyệt, có dòng giải thích ETA](hinh/14-dieu-dong-phuong-an-de-xuat-giai-thich-eta.png)

**4.3. Máy đề xuất, người chỉ huy duyệt.** Mỗi lệnh ghi ETA và cách ước lượng (Hình 3); Cán bộ trực xã bấm duyệt bị POL-004 chặn. Lần chạy thử cuối trên S1: phương án 1 có 23 lệnh, đều cho P1; 8 sự vụ chưa có đội phù hợp (7 P2, 1 P1), P1 đó ở lại hàng chờ kèm cảnh báo `P1_KHONG_DU_DOI`. Đề xuất lại khi hết đội thì phương án 0 lệnh được lưu là `KHONG_CO_LENH`, không cần duyệt.

**4.4. Bản đồ khóa trong khung quanh tỉnh.** Khung 107,2–109,8° Đ, 11,9–14,0° B, thu nhỏ tối thiểu mức 7, nền PMTiles cục bộ. Chạy thử: thu nhỏ hết cỡ, kéo và nhảy về phía Hoàng Sa, Trường Sa, khung nhìn đọc bằng mã vẫn trong 108,15–109,8° Đ, 11,9–14,0° B; không hiện hai quần đảo với nhãn thiếu hay nhãn nước ngoài.

![Hình 4: Thu nhỏ tối đa: khung nhìn dừng trong khung quanh tỉnh, không tới Hoàng Sa, Trường Sa](hinh/05-ban-do-thu-nho-toi-da-khong-toi-hoang-sa-truong-sa.png)

## 5. Kết quả

**Đo trên gì:** `cuunan-replay --provider none --json` ngày 10/12/2026, bản gộp cuối `fix/gd0-an-toan` 7756e52 + `fix/gd0-ban-do-demo` 9f1b288, OFFLINE, chỉ bộ quy tắc, 77/77 tin không lỗi.

| Chỉ số trên S1 | Kết quả | Cách hiểu |
|---|---|---|
| Sự vụ hệ thống tạo / sự vụ vàng | 59 / 52 | Gộp còn thiếu |
| Recall P1 theo tin / theo sự vụ | 1,0 / 1,0 | Không sót P1 nào trên S1 |
| Precision P1 theo tin / theo sự vụ | 0,55 / 0,667 | Báo dư P1, thà thừa còn hơn sót |
| Đúng mức (ca chờ người tính là sai) | 0,519 | Gần một nửa chưa đúng mức |
| Tỷ lệ tin chuyển người duyệt | 0,143 | Không tự quyết khi bất định |
| Gộp trùng theo cặp: P / R / F1 | 0,958 / 0,59 / 0,73 | Ít gộp nhầm, sót nhiều cặp |
| Xã mới đúng / giải được mã xã | 0,955 / 0,87 | |
| Dễ tổn thương, micro P / R / F1 | 0,852 / 0,885 / 0,868 | |
| Tin sai hoặc lỗi thời được gắn cờ | 0,714 | |
| Nhật ký quyết định | 568 dòng, hợp lệ | |

**Lưu ý bắt buộc:** đây là số trong mẫu: S1 do đội tự làm, nhãn do AI đề xuất, chưa có người rà độc lập (`CHUA_RA_SOAT`), bộ quy tắc được chỉnh trên chính tập này và trên 71 ca eval; số chỉ cho thấy đường ống chạy đầu–cuối, không phải độ chính xác thực địa. Tỷ lệ chuyển người tăng từ 0,104 lên 0,143 (8 → 11 trên 77 tin) là có chủ ý: lời kêu cứu không nêu nguy hiểm nhận ra được, và tin "đã an toàn" nêu nguy hiểm trước câu an toàn, nay tới người duyệt chứ không tự xếp P2, P3.

**Giới hạn:** bộ quy tắc vẫn có thể xếp sai tin chưa gặp, nên mức máy đề xuất luôn có người xem lại; ETA là đường chim bay × 1,4; chưa có đăng nhập. Đã sửa: phương án 0 lệnh không kẹt ở chờ duyệt; "hàng xóm đã an toàn nhưng nhà tôi còn người kẹt" ra P1; bộ quy tắc nhận ra đuối nước, người bị lũ cuốn, nhà sập đè người, nước tới ngực hay cổ, lời kêu cứu tiếng Anh. Phần lớn các lỗi này tìm được khi dò thử 139 lượt tin tổng hợp kiểu giám khảo tự gõ (trợ lý AI viết tin và kỳ vọng trước khi chạy, gửi tự động qua API; không phải dữ liệu thực địa): lần đầu 17/79 tin lẻ có kỳ vọng mức bị xếp khác, trên mã cuối không còn tin nào; luật đã sửa theo chính các tin này nên đây là kiểm hồi quy, không phải số đo độ chính xác.

**Kiểm thử** (lần kiểm tích hợp cuối 10/12, cùng bản gộp): backend 721 ca pytest đạt, tất cả chạy dưới bộ chặn mạng, ruff và pyright 0 lỗi; web 142 ca kiểm thử đơn vị, 2 ca Playwright đầu–cuối đạt, build được.

**Lúc chạy demo không gửi gì ra ngoài máy.** Đường gọi geocoder ArcGIS của thư viện đổi địa chỉ (trước khi sửa, một lần phát lại S1 gọi `geocode.arcgis.com` 3 lần) bị chặn theo thiết kế ở mọi chế độ, giữ bằng bộ chặn mạng của pytest. Lần chạy thử cuối, máy vẫn nối mạng có chủ ý: móc kiểm toán socket ghi 0 lần backend kết nối hay tra tên miền ra ngoài máy qua 698 yêu cầu HTTP; 106 lần quét kết nối TCP của API và máy chủ web: 0 kết nối ra ngoài; trình duyệt ghi 0/522 (chạy thử) và 0/533 (quay video) yêu cầu ra ngoài. Chưa thử rút mạng thật (tối 11/12, runbook mục 2.4).

**Dự phòng:** máy demo hỏng quá 30 giây thì chiếu video `demo-du-phong-12-12.webm` (2 phút 07 giây, quay tự động cùng đường demo trên bản mã cuối, OFFLINE).

## 6. Tính khả thi và lộ trình

**Triển khai cấp xã (thiết kế).** Mỗi xã một nút biên (máy mini hoặc laptop, UPS, router 4G) chạy tiếp khi mất mạng; bản demo OFFLINE là nguyên mẫu; máy chủ tỉnh đặt trong nước (đề án, mục 10.1).

**Chi phí** (bản mô tả dự án mục 9, tỷ giá giả định 26.000 đ/USD). Cấu hình lai (mô hình nhỏ cho mọi tin, khoảng 15% ca khó lên mô hình lớn, giả định ở mục 9.1): khoảng 160 đồng mỗi yêu cầu [Mục tiêu]. Một năm thí điểm một tỉnh (11 tháng nhàn rỗi, 1 tháng cao điểm 25.000 yêu cầu): khoảng 80–140 triệu đồng cho hạ tầng và AI, chưa gồm nhân sự, kiểm thử xâm nhập và thiết bị nút biên [Mục tiêu]. Đòn bẩy lớn nhất là tỷ lệ SMS dự phòng, 650–900 đồng một tin [AMIS MISA, S]; Zalo OA không tính phí từng tin trả lời trong 48 giờ, nhưng API cần gói OA trả phí (đã tính vào chi phí cố định) [zalo.solutions].

**Pháp lý** (đọc qua trang luật sư; bản mô tả mục 9.3, 9.6). Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP cho xử lý không cần đồng ý để bảo vệ tính mạng khi cấp bách, nhưng buộc có quy trình, đánh giá rủi ro [Luật sư Việt Nam]. Dữ liệu thật sẽ lưu trong nước (Luật An ninh mạng 116/2025/QH15, hiệu lực 1/7/2026; NĐ 53/2022 còn áp dụng sau luật mới hay không chưa xác nhận [S]).

**Lộ trình** (bản mô tả mục 9.5; thí điểm ở một phường hay ngập của TP.HCM, một xã phía đông Đắk Lắk):

- **GĐ0 – Vòng Loại** (9–12/12/2026): S1 chạy đầu–cuối OFFLINE, 0 yêu cầu ra ngoài.
- **GĐ1 – Chung kết** (13/12/2026–08/01/2027): S2 giữ riêng 300+ tin, hai người gán nhãn; baseline người; nháp DPIA [Mục tiêu]; tập kiểm thử đóng băng trước khi chạy.
- **GĐ2 – Chế độ bóng** (quý I–II/2027): thư hợp tác; diễn tập, chạy bóng hai nơi; hồ sơ tuân thủ trước 1/3/2027 [S]. Đạt: 0 vi phạm chính sách, thiếu P1 dưới ngưỡng, người dùng không báo tăng việc, có DPIA.
- **GĐ3 – Có người duyệt** (mùa lũ 2027): xã đầu cầu một tỉnh; dừng nếu có sự cố nghiêm trọng.

## 7. Đội ngũ và phân công

[Họ tên – vai trò]: trưởng nhóm, thuyết trình, báo cáo, pháp lý. [Họ tên – vai trò]: backend, LangGraph, FastAPI, policy, nhật ký. [Họ tên – vai trò]: AI/NLP, trích xuất, gộp trùng, xếp mức, chỉ số. [Họ tên – vai trò]: frontend, Next.js, MapLibre. [Họ tên – vai trò]: dữ liệu, kịch bản, kiểm thử, demo. GVHD: [GVHD]. MSSV, lớp và email nộp qua form của BTC, không ghi trong repo.

## Tính nguyên gốc và khai báo AI (tóm tắt `docs/KHAI-BAO-SU-DUNG-AI.md`)

- Ý tưởng ban đầu lấy cảm hứng từ một dự án đạt giải Nhì Gemini 3 Hackathon; đội không dùng mã, giao diện, dữ liệu hay thuật ngữ riêng của dự án đó (mã gốc không có giấy phép). thongtincuuho.org, Cứu hộ miền Trung (2020), PetaBencana/CogniCity, SOCDA, Spectee chỉ để so sánh hoặc học mẫu hình.
- Claude Code (Opus 5.5; Fable 5.2 ở phần nghiên cứu) đã nghiên cứu, soạn bản mô tả dự án, ADR, runbook demo và nháp báo cáo này; viết chính mã `backend/`, `web/`, `infra/`, `eval/`; sinh kịch bản S1 và 71 ca eval. Cột người rà soát còn trống; đội điền trước khi nộp.
- Không dùng phụ thuộc AGPL, GPL, SSPL, Elastic hay phi thương mại trong `backend/` và `web/` (ADR-0007, kiểm trong CI); lần kiểm 10/12/2026: 64 gói Python, 0 gói bị cấm, 2 gói MPL-2.0 (certifi, tqdm) gián tiếp, dùng nguyên bản.
