Bản nháp do trợ lý AI soạn từ tài liệu trong repo; đội rà soát trước khi nộp.

# [Tên dự án]: trợ lý điều phối yêu cầu cứu nạn cấp xã

Báo cáo ngắn Vòng Loại HUIT SSIIC 2026 · Đội: [Tên đội] · GVHD: [GVHD] · Mã nguồn: [Liên kết repo]

*Quy ước:* [nguồn] đi sau số liệu bên ngoài; [S]: nguồn thứ cấp, cần đối chiếu; [Mục tiêu]: chỉ tiêu hoặc ước tính chưa đo.

## 1. Vấn đề và người dùng

**Thiệt hại lớn, chỗ tắc ở khâu xử lý tin.** Năm 2025 thiên tai làm 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [Tiền Phong, 1/4/2026]. Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh, có người ngồi trên mái nhà 16 tiếng [24h/PLO, 20/11/2025]. Trong bão Harvey (Mỹ, 2017), 1.667 tweet xin cứu có địa chỉ chỉ còn 824 địa chỉ sau khi khử trùng và loại địa chỉ sai [Zou và cs., arXiv:2111.07187].

**Người dùng:** Ban Chỉ huy Phòng thủ dân sự cấp xã, trưởng ban là Chủ tịch UBND xã (Nghị định 200/2025/NĐ-CP) [Luật sư Việt Nam, 11/7/2025], cán bộ không chuyên trách [Tiền Phong, 12/8/2025].

**Hiện nay:** bàn trực đọc từng bình luận, gọi từng số; người thân ở xa báo hộ nên một hộ bị báo nhiều lần [VnExpress, 21/11/2025]. Trong lũ Thái Nguyên sau bão Matmo (10/2025), bản đồ cứu hộ tình nguyện thongtincuuho.org có gần 3.000 người dùng trong chưa đầy 24 giờ, nhưng nhóm làm tự nêu dữ liệu trùng, lỗi thời, chưa xác minh [Kenh14, 11/10/2025]. Cùng với 112 và bản đồ SOS của Zalo, chưa thấy công cụ nào làm đủ cả bốn việc: gộp trùng xuyên kênh, kiểm chứng, theo dõi trạng thái và bàn giao vào chuỗi chỉ huy (bản mô tả dự án, mục 2.2–2.3).

## 2. Giải pháp

[Tên dự án] là trợ lý AI giúp Ban Chỉ huy Phòng thủ dân sự cấp xã gom, gộp trùng, kiểm chứng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn; AI đề xuất, người chỉ huy quyết định, đúng với Luật Trí tuệ nhân tạo 134/2025/QH15 (AI không thay thẩm quyền quyết định trong cơ quan nhà nước) [Báo Lâm Đồng, 12/2/2026]; bổ sung, không thay thế tổng đài 112 và 113.

**Luồng chính:** (1) tiếp nhận từ cổng web hoặc trình phát lại, che số điện thoại, trả mã theo dõi → (2) trích xuất xã mới, số người, nhóm dễ tổn thương, nguy hiểm → (3) gộp tin cùng hộ thành một sự vụ, xếp mức có sàn P1, ca bất định chờ người duyệt → (4) VROOM đề xuất điều động, người chỉ huy duyệt từng lệnh → (5) thẻ nhiệm vụ, tin theo mẫu, sitrep, CAP 1.2, nhật ký chuỗi băm.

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

- **Xếp mức bằng quy tắc:** một luật tính mạng khớp là đủ P1 (trừ khi mọi tin chỉ là chia sẻ lại: khi đó chờ người xác minh nguồn); trong cùng mức xếp theo điểm U sáu tiêu chí, trọng số minh họa [Mục tiêu]. LLM không xếp mức vì khi áp phân loại START chỉ đúng 63,9% [Franc và cs., JMIR 2024].
- **Policy-as-code:** POL-001 chỉ cho người hạ P1, kèm lý do; tin mới làm hệ thống tính ra mức thấp hơn thì đề nghị hạ bị chặn, ghi một dòng `POLICY:CHAN`, sự vụ giữ P1 và giữ trạng thái; POL-003 chặn gửi số điện thoại tới LLM đám mây; POL-004 và POL-006 chỉ cho người chỉ huy giao nhiệm vụ và xuất CAP.
- **Nhật ký chuỗi băm SHA-256:** sửa một dòng hay xóa một dòng ở giữa làm gãy chuỗi; cắt bớt các dòng cuối thì chưa phát hiện được vì băm cuối chưa được ký hay gửi ra ngoài (thiết kế). "Làm mới dữ liệu demo" (POL-011: chỉ chỉ huy hoặc quản trị, chỉ khi dữ liệu ở trạng thái diễn tập) không xóa nhật ký: hệ thống ghi `DEMO_RESET`, cất chuỗi cũ, mở chuỗi mới.
- **LLM (tùy chọn: Ollama cục bộ, hoặc mô hình đám mây với văn bản đã che số điện thoại) chỉ điền trường trích xuất:** đầu ra qua schema Pydantic, kết quả mang nhãn `rules`, `cached` hoặc `live`; lý do xếp mức do bộ quy tắc viết. Demo Vòng Loại không dùng LLM.

## 4. Chức năng nổi bật

<!-- Ảnh chụp 10/12 trên cây mã gộp 521a8ce + 31a0b5f, trước các sửa sau đó trên fix/gd0-an-toan: chụp lại lúc chốt mã. -->

**4.1. Hàng đợi sự vụ có lý do.** Phát S1 (77 tin tổng hợp theo lũ Đông Đắk Lắk 19–21/11/2025) ở 2000×: P1 nổi lên đầu, bản đồ gom cụm; mở một P1 thấy luật đã khớp, điểm U, số tin đã gộp, vòng sai số vị trí.

![Hình 1: Bàn trực sau khi phát lại S1](hinh/02-ban-truc-s1-ban-do-cum.png)

**4.2. Giám khảo tự gõ tin.** Tin gõ ở Cổng người dân nhận mã theo dõi và hiện trên bàn trực; tên xã cũ viết không dấu được đổi sang tên mới. Tọa độ rõ ràng ngoài tỉnh (kiểm theo khung bao các huyện cũ, nên dải sát biên vài km vẫn tính là trong địa bàn) mang nhãn "Ngoài địa bàn — cần xác minh" và không vào phương án điều động; lần chạy thử 10/12, một tọa độ ở Hà Nội không nằm trong phương án nào trong 4 phương án.

**4.3. Máy đề xuất, người chỉ huy duyệt.** Mỗi lệnh ghi ETA và cách ước lượng; vai trò khác bấm duyệt bị POL-004 chặn. Lần chạy thử 10/12 trên S1: phương án 1 có 23 lệnh, 7 sự vụ chưa có đội. Một P1 gửi sau đó, khi không còn đội rảnh, ở lại hàng chờ (TRIAGED) kèm cảnh báo P1_KHONG_DU_DOI; sau khi một đội báo xong việc và người chỉ huy bấm đề xuất lại, phương án kế tiếp xếp P1 này làm điểm 1/3 của đội, trước 2 P2.

![Hình 2: Phương án điều động chờ chỉ huy duyệt](hinh/05-phuong-an-1.png)

## 5. Kết quả

**Đo trên gì:** `cuunan-replay --provider none --json` ngày 10/12/2026, cây mã đã gộp `fix/gd0-an-toan` (521a8ce) và `fix/gd0-ban-do-demo` (31a0b5f), OFFLINE, chỉ bộ quy tắc, 77/77 tin không lỗi; chạy lại trên `fix/gd0-an-toan` ở e9d9928, sau các sửa cùng ngày, cho cùng số.

| Chỉ số trên S1 (77 tin, 52 sự vụ vàng) | Kết quả | Cách hiểu |
|---|---|---|
| Sự vụ hệ thống tạo / sự vụ vàng | 59 / 52 | Gộp còn thiếu |
| Recall P1 theo tin / theo sự vụ | 1,0 / 1,0 | Không sót P1 nào trên S1 |
| Precision P1 theo tin / theo sự vụ | 0,55 / 0,667 | Báo dư P1, thà thừa còn hơn sót |
| Đúng mức (ca chờ người tính là sai) | 0,532 | Gần một nửa chưa đúng mức |
| Tỷ lệ tin chuyển người duyệt | 0,104 | Không tự quyết khi bất định |
| Gộp trùng theo cặp: P / R / F1 | 0,958 / 0,59 / 0,73 | Ít gộp nhầm, sót nhiều cặp |
| Xã mới đúng / giải được mã xã | 0,955 / 0,87 | |
| Dễ tổn thương, micro P / R / F1 | 0,852 / 0,885 / 0,868 | |
| Tin sai hoặc lỗi thời được gắn cờ | 0,714 | |
| Nhật ký quyết định | 565 dòng, hợp lệ | |

**Lưu ý bắt buộc:** đây là số trong mẫu. S1 do đội tự làm, nhãn do AI đề xuất, chưa có người rà độc lập (`CHUA_RA_SOAT`), bộ quy tắc được chỉnh trên chính tập nhỏ này và trên 71 ca eval. Các số chỉ cho thấy đường ống chạy đầu–cuối và chỉ ra chỗ yếu, không phải độ chính xác thực địa; đánh giá thật cần kịch bản S2 giữ riêng. Giới hạn khác: bộ quy tắc vẫn có thể xếp sai tin chưa gặp, nên mức máy đề xuất luôn có người trực xem lại; ETA là đường chim bay × 1,4; chưa có đăng nhập.

**Kiểm thử:** backend 424 ca pytest đạt; web 85 ca kiểm thử đơn vị và 2 ca Playwright đầu–cuối đạt; build thành công (tại lần kiểm tích hợp 10/12; cập nhật lúc chốt mã).

**Chạy OFFLINE:** ngày 10/12, trên cùng cây mã, backend ở chế độ `OFFLINE`, không dùng mô hình ngôn ngữ; mọi yêu cầu trình duyệt không tới máy cục bộ đều bị chặn và ghi lại: 0 yêu cầu ra ngoài ở 2 ca e2e và hai lượt chạy Playwright (ghi 454 và 68 yêu cầu). Chưa thử rút mạng thật; việc này làm tối 11/12 (runbook mục 2.4).

**Bản đồ khóa trong tỉnh:** khung 107,2–109,8° Đ, 11,9–14,0° B, thu nhỏ tối thiểu mức 7, nền PMTiles cục bộ; kéo về đông bắc thì dừng ở bờ biển Quy Nhơn – Tuy Hòa, không hiện Hoàng Sa, Trường Sa với nhãn thiếu hay nhãn nước ngoài (kiểm bằng mắt và cấu hình, chưa kiểm bằng mã).

![Hình 3: Thu nhỏ tối đa, kéo về đông bắc](hinh/03-thu-nho-toi-da-keo-dong-bac.png)

## 6. Tính khả thi và lộ trình

**Triển khai cấp xã (thiết kế).** Mỗi xã một nút biên (máy mini hoặc laptop, UPS, router 4G) chạy tiếp khi mất mạng; bản demo một laptop OFFLINE là nguyên mẫu của nút này, nút biên phiên bản 1 làm ở GĐ2; máy chủ tỉnh đặt trong nước (đề án sản phẩm, mục 10.1).

**Chi phí** (bản mô tả dự án mục 9, tỷ giá giả định 26.000 đ/USD):

- Lớp AI cấu hình lai (mô hình nhỏ cho mọi tin, khoảng 15% ca khó lên mô hình lớn; giả định của bản mô tả mục 9.1: LLM ở 4 bước, 25% tin thoại qua STT đám mây): khoảng 160 đồng mỗi yêu cầu [Mục tiêu].
- Đòn bẩy lớn nhất là tỷ lệ SMS dự phòng, 650–900 đồng một tin [AMIS MISA, S]; tin trả lời trong 48 giờ qua Zalo OA không tính phí từng tin, nhưng dùng API cần gói OA trả phí (đã tính trong chi phí cố định) [zalo.solutions].
- Một năm thí điểm một tỉnh, cấu hình lai (11 tháng nhàn rỗi, 1 tháng cao điểm 25.000 yêu cầu): khoảng 80–140 triệu đồng cho hạ tầng và AI, chưa gồm nhân sự, kiểm thử xâm nhập và thiết bị nút biên [Mục tiêu].

**Pháp lý** (đọc qua trang luật sư; chi tiết ở bản mô tả mục 9.3, 9.6). Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP cho xử lý không cần đồng ý để bảo vệ tính mạng khi cấp bách, nhưng buộc có quy trình, đánh giá rủi ro [Luật sư Việt Nam]; mã hiện che số điện thoại, giữ số thật ở kho PII riêng (trong bộ nhớ ở GĐ0). Dữ liệu thật sẽ lưu trong nước (Nghị định 53/2022; Luật An ninh mạng 116/2025/QH15, hiệu lực 1/7/2026; NĐ 53/2022 còn áp dụng sau luật mới hay không chưa xác nhận [S]).

**Lộ trình** (bản mô tả, mục 9.5); thí điểm ở một phường hay ngập của TP.HCM và một xã phía đông Đắk Lắk:

| Giai đoạn | Thời gian | Việc chính | Điều kiện đi tiếp |
|---|---|---|---|
| GĐ0 – Vòng Loại | 9–12/12/2026 | Lát cắt dọc OFFLINE trên S1 | Chạy đầu–cuối, 0 yêu cầu ra ngoài |
| GĐ1 – Chung kết | 13/12/2026–08/01/2027 | S2 giữ riêng, 300+ tin, hai người gán nhãn; baseline người; nháp DPIA [Mục tiêu] | Tập kiểm thử đóng băng trước khi chạy |
| GĐ2 – Chế độ bóng | Quý I–II/2027 | Thư đồng ý hợp tác; diễn tập, chế độ bóng ở hai địa điểm; hồ sơ tuân thủ trước 1/3/2027 [S] | Vi phạm chính sách = 0; thiếu P1 dưới ngưỡng; người dùng không báo tăng tải; DPIA xong |
| GĐ3 – Có người duyệt | Mùa lũ 2027 | Các xã đầu cầu của một tỉnh | Không có sự cố an toàn nghiêm trọng |

## 7. Đội ngũ và phân công

[Họ tên – vai trò]: trưởng nhóm, thuyết trình, báo cáo, pháp lý. [Họ tên – vai trò]: backend, LangGraph, FastAPI, policy, nhật ký. [Họ tên – vai trò]: AI/NLP, trích xuất, gộp trùng, xếp mức, chỉ số. [Họ tên – vai trò]: frontend, Next.js, MapLibre. [Họ tên – vai trò]: dữ liệu, kịch bản, kiểm thử, demo. GVHD: [GVHD]. MSSV, lớp và email nộp qua form của BTC, không ghi trong repo.

## Tính nguyên gốc và khai báo AI (tóm tắt `docs/KHAI-BAO-SU-DUNG-AI.md`)

- Ý tưởng ban đầu lấy cảm hứng từ một dự án đạt giải Nhì Gemini 3 Hackathon; đội không dùng mã, giao diện, dữ liệu hay thuật ngữ riêng của dự án đó (mã gốc không có giấy phép). thongtincuuho.org, Cứu hộ miền Trung (2020), PetaBencana/CogniCity, SOCDA và Spectee chỉ dùng để so sánh hoặc học mẫu hình.
- Claude Code (Opus 5.5; Fable 5.2 ở phần nghiên cứu) đã nghiên cứu, tổng hợp bản mô tả dự án, soạn ADR và runbook demo; viết chính mã `backend/`, `web/`, `infra/`, `eval/`; sinh kịch bản S1 và 71 ca eval. Báo cáo này cũng do trợ lý AI soạn nháp. Cột người rà soát còn ô trống; đội điền trước khi nộp.
- Không dùng phụ thuộc AGPL, GPL, SSPL, Elastic hay phi thương mại trong `backend/` và `web/` (ADR-0007, kiểm trong CI); lần kiểm 10/12/2026 với 64 gói Python: 0 gói bị cấm, 2 gói MPL-2.0 (certifi, tqdm) là phụ thuộc gián tiếp, dùng nguyên bản.
