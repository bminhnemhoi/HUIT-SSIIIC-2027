Bản nháp do trợ lý AI soạn từ tài liệu trong repo; đội rà soát trước khi nộp.

# [Tên dự án]: trợ lý điều phối yêu cầu cứu nạn cấp xã

Báo cáo ngắn Vòng Loại HUIT SSIIC 2026 · Đội: [Tên đội] · GVHD: [GVHD] · Mã nguồn: [Liên kết repo]

*Quy ước:* [nguồn] đi sau số liệu bên ngoài; [S]: nguồn thứ cấp, cần đối chiếu; [Mục tiêu]: chỉ tiêu hoặc ước tính chưa đo.

## 1. Vấn đề và người dùng

**Thiệt hại lớn, chỗ tắc ở khâu xử lý tin.** Năm 2025 thiên tai làm 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [Tiền Phong, 1/4/2026]. Trong lũ phía đông Đắk Lắk tháng 11/2025, hàng trăm người để lại lời cầu cứu kèm số điện thoại dưới fanpage Công an tỉnh, có người ngồi trên mái nhà 16 tiếng; công an tỉnh phải đăng số di động của từng cán bộ [24h/PLO, 20/11/2025]. Bản đồ cứu hộ tình nguyện có gần 3.000 người dùng trong chưa đầy 24 giờ, nhưng nhóm làm thừa nhận dữ liệu trùng, lỗi thời, chưa xác minh, không nối với 112 hay ban chỉ huy [Kenh14, 11/10/2025]. Trong bão Harvey (Mỹ, 2017), 1.667 tweet xin cứu có địa chỉ chỉ còn 824 địa chỉ sau khi khử trùng và loại địa chỉ sai [Zou và cs., arXiv:2111.07187].

**Người dùng.** Ban Chỉ huy Phòng thủ dân sự cấp xã, trưởng ban là Chủ tịch UBND xã (Nghị định 200/2025/NĐ-CP) [Luật sư Việt Nam, 11/7/2025]; cán bộ không chuyên trách, thiếu kinh nghiệm [Tiền Phong, 12/8/2025]. Người chịu thiệt là người bị cô lập ban đêm; nhiều yêu cầu do người thân ở xa báo hộ [VnExpress, 21/11/2025], nên một hộ bị báo nhiều lần.

**Hiện nay và cái giá.** Bàn trực đọc từng bình luận, gọi từng số, ghi tay. Tổng đài 112 và bản đồ SOS của Zalo có nhận tin, nhưng chưa thấy công cụ nào gộp trùng, kiểm chứng, theo dõi trạng thái và bàn giao vào chuỗi chỉ huy (bản mô tả dự án, mục 2.2). Cái giá: giờ công đọc tin trùng, tin cũ vẫn nằm trong danh sách cứu, người báo không biết đã có ai nhận nên đăng lại.

## 2. Giải pháp

**Định vị.** [Tên dự án] là trợ lý AI giúp Ban Chỉ huy Phòng thủ dân sự cấp xã gom, gộp trùng, kiểm chứng, xếp ưu tiên và đề xuất điều động yêu cầu cứu nạn; AI đề xuất, người chỉ huy quyết định; bổ sung, không thay thế tổng đài 112 và 113.

AI không tự quyết vì tác tử tốt nhất trên bộ nhiệm vụ điều hành thảm họa DORA đạt 53,74% so với 80,48% của lộ trình chuẩn [DORA, arXiv:2605.11633], và Luật Trí tuệ nhân tạo 134/2025/QH15 không cho AI thay thẩm quyền quyết định của con người trong cơ quan nhà nước [Báo Lâm Đồng, 12/2/2026].

1. **Tiếp nhận** tin từ cổng web hoặc trình phát lại; tách số điện thoại, trả mã theo dõi.
2. **Trích xuất:** nơi ở theo tên xã mới, số người, nhóm dễ tổn thương, nguy hiểm; thiếu vị trí thì chờ bổ sung.
3. **Gộp trùng, xếp mức:** tin cùng hộ thành một sự vụ; luật tính mạng đặt sàn P1; ca bất định chờ người duyệt.
4. **Đề xuất điều động:** bộ giải VROOM phân công, P1 trước P2; người chỉ huy duyệt từng lệnh.
5. **Thi hành, ghi vết:** thẻ nhiệm vụ, tin theo mẫu, sitrep và CAP 1.2; mọi quyết định vào nhật ký chuỗi băm.

## 3. Kiến trúc và công nghệ

```text
Cổng web · trình phát lại · (thiết kế: Zalo, SMS, tổng đài)
  │ lưu bản gốc, tách số điện thoại sang kho PII
  ▼
Supervisor tất định: LangGraph 1.3 StateGraph, 16 trạng thái, bất biến I1–I7
  ├─ Trích xuất: bộ quy tắc | LLM cục bộ theo schema Pydantic (tùy chọn)
  ├─ Vị trí: tên xã cũ → mới, vòng sai số, kiểm ngoài địa bàn
  ├─ Gộp trùng + xếp mức: luật tính mạng (sàn P1) + điểm U + từ chối
  │    └─ interrupt(): bàn trực duyệt, sửa mức
  ├─ Điều động: VROOM giải theo tầng P1 → P2, phương án DE_XUAT
  │    └─ interrupt(): người chỉ huy phê duyệt từng lệnh
  └─ Policy-as-code POL-001…007: CHO_PHEP | HOI_NGUOI | CHAN
  ▼
Thẻ nhiệm vụ · tin theo mẫu · sitrep + CAP 1.2
Nhật ký quyết định chỉ ghi thêm, chuỗi băm SHA-256
Web Next.js 16 + MapLibre + PMTiles cục bộ ← SSE từ FastAPI (Python 3.12)
```

- **Máy trạng thái tất định, `interrupt()` trước bước có hậu quả:** bước kế tiếp do mã quyết; đồ thị dừng chờ người trước khi duyệt mức và giao đội. Khoảng 44% lỗi của hệ đa tác tử nằm ở thiết kế hệ thống [Cemri và cs., NeurIPS 2025].
- **Quy tắc và điểm đa tiêu chí, có sàn P1:** một luật tính mạng khớp là đủ P1; trong cùng mức xếp theo U = 100·(0,30·L + 0,20·V + 0,15·W + 0,15·R + 0,10·N + 0,10·I) (tính mạng, dễ tổn thương, thời gian chờ, nguy cơ xấu đi, số người, cô lập), trọng số minh họa, sẽ hiệu chỉnh cùng cán bộ xã [Mục tiêu]. LLM không xếp mức vì khi áp phân loại START chỉ đúng 63,9% [Franc và cs., JMIR 2024].
- **VROOM giải theo tầng:** VROOM cộng dồn điểm nên hai P2 có thể thắng một P1; vì vậy mọi P1 được xếp trước.
- **Policy-as-code:** POL-001 chỉ cho người hạ P1, kèm lý do; POL-003 chặn gửi số điện thoại tới LLM đám mây; POL-004 chỉ cho người chỉ huy giao nhiệm vụ.
- **Nhật ký chuỗi băm SHA-256:** sửa hay xóa một dòng làm gãy chuỗi. **Bản đồ ngoại tuyến:** PMTiles cắt theo khung tỉnh, phục vụ từ máy demo.
- **LLM chỉ trích xuất và giải thích:** đầu ra qua schema Pydantic, kết quả mang nhãn `rules`, `cached` hoặc `live`. Demo Vòng Loại không dùng LLM.

## 4. Chức năng nổi bật

**4.1. Hàng đợi sự vụ có lý do.** Phát kịch bản S1 (77 tin tổng hợp theo lũ Đông Đắk Lắk 19–21/11/2025) ở 2000×: hàng đợi tự đầy, P1 nổi lên đầu, bản đồ gom cụm. Mở một P1 thấy luật tính mạng đã khớp, điểm U theo tiêu chí, số tin đã gộp, vòng sai số vị trí.

[Hình 1: Bàn trực sau khi phát lại S1 — ảnh 02-ban-truc-s1-ban-do-cum.png]

**4.2. Giám khảo tự gõ tin.** Tin gõ ở Cổng người dân nhận mã theo dõi và hiện trên bàn trực như tin phát lại. Tên xã cũ viết không dấu được đổi sang tên mới; tọa độ ngoài tỉnh mang nhãn "Ngoài địa bàn — cần xác minh" và không vào phương án điều động.

[Hình 2: Sự vụ ngoài địa bàn — ảnh 04-tin-ngoai-dia-ban-chip.png]

**4.3. Máy đề xuất, người chỉ huy duyệt.** Mỗi lệnh ghi ETA và cách ước lượng; vai trò khác bấm duyệt bị POL-004 chặn. Lần chạy thử trên S1 ngày 10/12/2026 (cây mã đã gộp, OFFLINE): phương án 1 có 23 lệnh, 7 sự vụ chưa có đội; P1 gửi sau đó ở lại hàng chờ kèm cảnh báo, được đề xuất ngay khi có đội rảnh.

[Hình 3: Phương án điều động chờ chỉ huy duyệt — ảnh 05-phuong-an-1.png]

**4.4. Nhật ký kiểm chứng được.** Màn Báo cáo kiểm chuỗi băm, xuất sitrep và CAP 1.2; chỉ người chỉ huy xuất được CAP (POL-006). "Làm mới dữ liệu demo" không xóa nhật ký: hệ thống ghi `DEMO_RESET`, cất chuỗi cũ, mở chuỗi mới.

[Hình 4: Màn Diễn tập sau khi phát 77/77 tin — ảnh 01-dien-tap-s1-xong.png]

## 5. Kết quả

**Đo trên gì:** `cuunan-replay --provider none --json` ngày 10/12/2026, cây mã đã gộp `fix/gd0-an-toan` và `fix/gd0-ban-do-demo`, OFFLINE, chỉ bộ quy tắc (77/77 tin, phát lại không lỗi).

| Chỉ số trên S1 (77 tin, 52 sự vụ vàng) | Kết quả | Cách hiểu |
|---|---|---|
| Sự vụ hệ thống tạo / sự vụ vàng | 59 / 52 | Gộp còn thiếu |
| Recall P1 theo tin / theo sự vụ | 1,0 / 1,0 | Không sót P1 nào trên S1 |
| Precision P1 theo tin / theo sự vụ | 0,55 / 0,667 | Báo dư P1, thà thừa còn hơn sót |
| Đúng mức ưu tiên (ca chờ người tính là sai) | 0,532 | Gần một nửa chưa đúng mức |
| Tỷ lệ tin chuyển người duyệt | 0,104 | Không tự quyết khi bất định |
| Gộp trùng theo cặp: P / R / F1 | 0,958 / 0,59 / 0,73 | Ít gộp nhầm, sót nhiều cặp |
| Xã mới khớp nhãn / tin giải được mã xã | 0,955 / 0,87 | |
| Nhóm dễ tổn thương, micro P / R / F1 | 0,852 / 0,885 / 0,868 | |
| Tin sai hoặc lỗi thời được gắn cờ | 0,714 | |
| Nhật ký quyết định | 565 dòng, hợp lệ | |

**Lưu ý bắt buộc:** đây là số trong mẫu. S1 do đội tự làm, nhãn do AI đề xuất, chưa có người rà độc lập (`CHUA_RA_SOAT`), bộ quy tắc được chỉnh trên chính tập nhỏ này. Các số chỉ cho thấy đường ống chạy đầu–cuối và chỉ ra chỗ yếu, không phải độ chính xác thực địa; đánh giá thật cần kịch bản S2 giữ riêng.

**Kiểm thử:** backend 424 ca pytest đạt; web 85 ca kiểm thử đơn vị và 2 ca Playwright đầu–cuối đạt; build thành công (tại lần kiểm tích hợp 10/12; cập nhật lúc chốt mã).

**Chạy OFFLINE:** ngày 10/12, trên cùng cây mã, mọi yêu cầu trình duyệt không tới máy cục bộ đều bị chặn và ghi lại: 0 yêu cầu ra ngoài ở 2 ca e2e và hai lượt chạy Playwright (ghi 454 và 68 yêu cầu).

**Bản đồ khóa trong địa bàn:** khung 107,2–109,8° kinh Đông, 11,9–14,0° vĩ Bắc, thu nhỏ tối thiểu mức 7, tệp nền cắt đúng khung. Thu nhỏ hết cỡ rồi kéo về đông bắc, khung nhìn dừng ở bờ biển Quy Nhơn – Tuy Hòa, nên bản đồ không bao giờ hiện Hoàng Sa, Trường Sa với nhãn thiếu hay nhãn nước ngoài (kiểm bằng mắt và kiểm cấu hình, chưa đọc khung bằng mã).

[Hình 5: Thu nhỏ tối đa, kéo về đông bắc — ảnh 03-thu-nho-toi-da-keo-dong-bac.png]

## 6. Tính khả thi và lộ trình

**Triển khai cấp xã.** Mỗi xã một nút biên (máy mini hoặc laptop, UPS, router 4G) chạy được khi mất mạng, như bản demo; máy chủ chung đặt trong nước theo tỉnh (đề án sản phẩm, mục 10.1; đồng bộ xã–tỉnh mới là thiết kế).

**Chi phí** (ước tính theo ghi chú nghiên cứu 06, tỷ giá giả định 26.000 đ/USD):

- Lớp AI cấu hình lai (mô hình nhỏ cho mọi tin, khoảng 15% ca khó lên mô hình lớn): khoảng 160 đồng mỗi yêu cầu [Mục tiêu]; chạy cục bộ thì chi phí biên bằng 0 nhưng cần GPU.
- Đòn bẩy lớn nhất là tỷ lệ SMS dự phòng, 650–900 đồng một tin [AMIS MISA, S]; trả lời Zalo OA trong 48 giờ thì miễn phí [zalo.solutions].
- Một năm thí điểm một tỉnh khoảng 80–140 triệu đồng, chưa gồm nhân sự [Mục tiêu].

**Dữ liệu cá nhân** (đọc qua trang luật sư, chưa đọc toàn văn). Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP cho xử lý không cần đồng ý để bảo vệ tính mạng khi cấp bách (Điều 19), nhưng buộc có quy trình, đánh giá rủi ro, kênh khiếu nại [Luật sư Việt Nam]. Đội hiểu ngoại lệ này không gồm lưu vô thời hạn, nên cần chính sách lưu và xóa, phân quyền, DPIA. Mã hiện tách số điện thoại sang kho riêng và áp POL-003. Dữ liệu thật sẽ lưu trong nước (Nghị định 53/2022, Luật An ninh mạng 116/2025/QH15). Danh mục rủi ro cao (Nghị định 142/2026/NĐ-CP, Quyết định 33/2026/QĐ-TTg) mới đọc qua bản tóm tắt [S]; đội lập kế hoạch như hệ thống rủi ro cao.

**Thí điểm** (bản mô tả dự án, mục 9.5) ở một phường hay ngập của TP.HCM và một xã phía đông Đắk Lắk: diễn tập trên bàn, chế độ bóng (chạy song song, không ảnh hưởng quyết định), rồi có người duyệt một mùa lũ; chỉ chuyển bước khi vi phạm chính sách bằng 0, phân loại thiếu P1 dưới ngưỡng, người dùng không báo tăng tải.

| Giai đoạn | Thời gian | Việc chính | Điều kiện đi tiếp |
|---|---|---|---|
| GĐ0 – Vòng Loại | 9–12/12/2026 | Lát cắt dọc OFFLINE trên S1 | Chạy đầu–cuối, 0 yêu cầu ra ngoài |
| GĐ1 – Chung kết | 13/12/2026–08/01/2027 | Kịch bản S2 giữ riêng; 300+ tin, hai người gán nhãn; baseline người; đánh giá trên tập đóng băng; tránh vùng ngập; đo chi phí thật; nháp DPIA [Mục tiêu] | Tập kiểm thử đóng băng trước khi chạy |
| GĐ2 – Chế độ bóng | Quý I–II/2027 | Diễn tập, chế độ bóng ở hai địa điểm; hồ sơ tuân thủ trước 1/3/2027 | Có thư đồng ý hợp tác |
| GĐ3 – Có người duyệt | Mùa lũ 2027 | Các xã đầu cầu của một tỉnh | Không có sự cố an toàn nghiêm trọng |

## 7. Đội ngũ và phân công

| Vai trò | Người đảm nhận | Phụ trách |
|---|---|---|
| Trưởng nhóm, thuyết trình | [Họ tên – vai trò] | Phạm vi, báo cáo, slide, pháp lý |
| Backend, điều phối | [Họ tên – vai trò] | LangGraph, FastAPI, policy, nhật ký |
| AI/NLP, đánh giá | [Họ tên – vai trò] | Trích xuất, gộp trùng, xếp mức, chỉ số |
| Frontend, bản đồ | [Họ tên – vai trò] | Next.js, MapLibre, màn điều động |
| Dữ liệu, kiểm thử, demo | [Họ tên – vai trò] | Kịch bản, nhãn, e2e, video dự phòng |

GVHD: [GVHD]. Tại buổi thi: [Họ tên – vai trò] thao tác, [Họ tên – vai trò] trình bày, [Họ tên – vai trò] trực máy. MSSV, lớp và email nộp qua form của BTC, không ghi trong repo.

## Giới hạn hiện tại

- Dữ liệu tổng hợp; số đo trong mẫu (mục 5); 21 ca eval cũng đã dùng để sửa quy tắc.
- Lỗi quy tắc đã biết: tin có cụm "đã an toàn" bị xếp P3 dù còn người trên mái; "nước tới cổ" chỉ được P2. Người trực sửa mức.
- Vùng ngập là 10 đa giác minh họa; ETA là đường chim bay × 1,4, chưa có đường thật.
- Demo không dùng LLM, chưa có số đo LLM; danh tính demo qua header, chưa đăng nhập.
- Docker, schema Postgres chưa chạy thử trên máy thật.
- Phương án 0 lệnh (hết đội rảnh) kẹt ở chờ duyệt.
- Nền bản đồ (47 MB) không nằm trong git, phải tải trước. Zalo, SMS, tổng đài, giọng nói mới là thiết kế.

## Tính nguyên gốc và khai báo sử dụng AI

Tóm tắt từ `docs/KHAI-BAO-SU-DUNG-AI.md`:

- Ý tưởng ban đầu lấy cảm hứng từ một dự án đạt giải Nhì Gemini 3 Hackathon; đội không dùng mã, giao diện, dữ liệu hay thuật ngữ riêng của dự án đó (mã gốc không có giấy phép). thongtincuuho.org, Cứu hộ miền Trung (2020), PetaBencana/CogniCity, SOCDA và Spectee chỉ dùng để so sánh hoặc học mẫu hình.
- Claude Code (Opus 5.5; Fable 5.2 ở phần nghiên cứu) đã nghiên cứu, tổng hợp bản mô tả dự án, soạn ADR và runbook demo; viết chính mã `backend/`, `web/`, `infra/`, `eval/`; sinh kịch bản S1 và 21 ca eval. Báo cáo này cũng do trợ lý AI soạn nháp. Cột người rà soát còn ô trống; đội điền trước khi nộp.
- Chỉ dùng giấy phép dễ dãi trong `backend/` và `web/`; lần kiểm 10/12/2026 với 64 gói Python: 0 gói bị cấm, 2 gói MPL-2.0 dùng nguyên bản.
