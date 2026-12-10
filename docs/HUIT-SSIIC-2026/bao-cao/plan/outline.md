# Dàn ý báo cáo Vòng Loại HUIT SSIIC 2026: {{TEN_DE_TAI}}

> Ghi chú ngày 11/12/2026: đây là dàn ý kế hoạch. Bản cuối nằm ở `src/` và đã đổi một số chỗ: Bảng 0.1 thành Bảng MĐ.1; bảng mục tiêu chuyển sang Bảng 4.5; bảng lộ trình và chi phí ở Kết luận đánh số KL.1, KL.2; thêm Hình 3.4 (sơ đồ tuần tự), các hình Chương 3 sau đó lùi một số; danh mục tài liệu còn 59 mục, đánh số theo lần trích đầu tiên.

Tệp kế hoạch nội bộ, lập ngày 10/12/2026 cho báo cáo nộp Vòng Loại (12/12/2026). Người viết mỗi chương đọc hết mục A–D
trước khi viết, rồi viết đúng phần của mình ở mục E. Hình và bảng ở mục F, G. Bốn tệp đi kèm trong cùng thư mục:

- `references.md`: danh mục 60 tài liệu, đánh số theo lần trích đầu tiên đã lên kế hoạch.
- `abbreviations.md`: danh mục ký hiệu và chữ viết tắt (ba cột theo biểu mẫu).
- `criteria-map.md`: ánh xạ 10 tiêu chí con của phiếu chấm sang các mục (Bảng 0.1 và bản chi tiết cho người rà).
- `outline.md` (tệp này).

Nguồn sự thật, theo thứ tự ưu tiên khi mâu thuẫn:

1. Mã và kết quả chạy thật trên nhánh `fix/gd0-an-toan` (HEAD 7756e52; đã gộp vào `feat/khung-du-an` ở 756a361) và
   `fix/gd0-ban-do-demo` (9f1b288) của kho `HUIT-fix` và `HUIT-demo`.
2. `docs/kien-truc/README.md`, `docs/POLICY.md`, `docs/adr/`, `docs/FEATURES.md`, `docs/KHAI-BAO-SU-DUNG-AI.md`,
   `infra/db/schema.sql`, `web/README.md`.
3. `docs/DE-AN-SAN-PHAM.md` (đề án sản phẩm) và bản mô tả dự án trong `reports/` (chỉ dùng cho bối cảnh, thiết kế
   đích và tài liệu tham khảo).
4. `docs/HUIT-SSIIC-2026/09-bao-cao-ngan.md`, `10-hoi-dap-van-dap.md` trong kho `HUIT-hoso`.

Cấu trúc tệp báo cáo (thư mục `bao-cao/src/`):

| Tệp | Dòng đầu | Ghi chú |
|---|---|---|
| `00-loi-cam-on.md` | `# LỜI CẢM ƠN` | |
| `01-mo-dau.md` | `# MỞ ĐẦU` | Mục dạng `## 1. Giới thiệu`; mục con `### 3.1 …` |
| `02-chuong-1.md` | `# CHƯƠNG 1: KHẢO SÁT HIỆN TRẠNG VÀ GIẢI PHÁP LIÊN QUAN` | |
| `03-chuong-2.md` | `# CHƯƠNG 2: PHÂN TÍCH HỆ THỐNG` | |
| `04-chuong-3.md` | `# CHƯƠNG 3: THIẾT KẾ HỆ THỐNG` | |
| `05-chuong-4.md` | `# CHƯƠNG 4: CÀI ĐẶT VÀ ĐÁNH GIÁ HỆ THỐNG` | Mẫu ghi "Cài đặt hệ thống"; thêm "và đánh giá" vì chương chứa số đo |
| `06-ket-luan.md` | `# KẾT LUẬN` | Mục dạng `## 1. Kết quả đạt được`; bảng đánh số 5.x |
| `07-tai-lieu-tham-khao.md` | `# TÀI LIỆU THAM KHẢO` | Chép từ `references.md`, bỏ ghi chú trong ngoặc vuông |

Phần không nằm trong `src/` (người dựng lo): hai trang bìa theo mẫu (tên đề tài `{{TEN_DE_TAI}}`, giảng viên hướng dẫn,
danh sách sinh viên: đây là chỗ DUY NHẤT có tên thành viên), mục lục tự động, danh mục ký hiệu (từ
`abbreviations.md`), danh mục hình và danh mục bảng tự động. Định dạng theo mẫu: A4, lề trái 3,5 cm, ba lề còn lại
2,5 cm, Times New Roman 13, giãn dòng 1,3; phần đầu đánh số trang La Mã, phần chính số Ả Rập.

---

## A. Quy tắc viết (bắt buộc)

### A.1 Tên và token

- Tên sản phẩm luôn viết là `{{TEN_SAN_PHAM}}`, tên đề tài là `{{TEN_DE_TAI}}`. Không tự đặt tên, không viết tắt tên.
- Ảnh chụp giao diện hiện còn tên tạm "[Tên dự án]" ở đầu trang. Mục 4.3 có một câu: "Ảnh chụp từ bản chạy ngày
  10/12/2026; tên sản phẩm trên giao diện là tên tạm, sẽ thay khi nhóm chốt tên." Không giải thích thêm ở chú thích.
- Gọi nhóm là "nhóm" (không "đội", vì "đội" dành cho đội cứu hộ). Ngôi thứ ba: "nhóm thiết kế…", "nhóm đo…".

### A.2 Văn phong

- Tiếng Việt có dấu đầy đủ, trang trọng, câu ngắn, mỗi câu một ý. Đoạn văn 3–7 câu.
- Không dùng tính từ quảng cáo: vượt trội, đột phá, hàng đầu, toàn diện, tiên tiến nhất, cách mạng, duy nhất, đầu
  tiên, hoàn hảo, thông minh vượt bậc. Không viết "AI quyết định", "tự động điều động", "tự hành".
- Danh sách gạch đầu dòng chỉ dùng cho mục tiêu, phạm vi, bước quy trình và liệt kê ngắn; lập luận viết thành đoạn.
- Mỗi chương mở bằng 1–2 câu nói chương làm gì; không có đoạn "tóm tắt chương" ở cuối (trừ khi ghi trong dàn ý).
- Thuật ngữ tiếng Anh chỉ giữ khi là tên riêng hay mã (LangGraph, `interrupt()`, VROOM, policy-as-code lần đầu kèm
  "luật chính sách dạng mã"). Lần đầu dùng chữ viết tắt thì viết đủ, ví dụ "mô hình ngôn ngữ lớn (LLM)".

### A.3 Ba loại con số

| Loại | Cách viết | Ví dụ |
|---|---|---|
| Số từ nguồn ngoài | Kèm [n] ngay sau câu | "484 người chết và mất tích [1]" |
| Số nhóm đã đo | Nêu điều kiện đo ở câu dẫn hoặc dòng ngay trước bảng: ngày 10/12/2026, chế độ OFFLINE, chỉ bộ quy tắc, trên kịch bản tổng hợp S1 do nhóm tự sinh và tự gán nhãn, nhãn chưa rà soát độc lập, nên là số **trong mẫu** | "Trên S1 (trong mẫu), hệ thống không bỏ sót tin P1 nào: 22/22 tin" |
| Số chưa đo, mục tiêu, ước tính | Gắn `[Mục tiêu]` ngay sau số | "khoảng 160 đồng mỗi yêu cầu [Mục tiêu]" |

- Dấu thập phân là dấu phẩy (0,955), dấu nghìn là dấu chấm (3.321), có khoảng trắng trước đơn vị (800 m, 30 phút).
- Tỷ lệ của nhóm luôn đi kèm tử số và mẫu số lần đầu xuất hiện ("0,519 (40/77)").
- Chỉ dùng số trong bảng số liệu chuẩn ở mục C. Thiếu số thì để `[cần số]` cho người dựng, không tự suy.

### A.4 Trích dẫn

- Trích theo số trong `references.md`: `[1]`, nhiều nguồn `[1, 3]`, khoảng `[28–31]`. Không trích nguồn ngoài danh mục.
- Nguồn có nhãn [S] trong `references.md`: viết "theo [n]" và không dựng lập luận chính chỉ trên nguồn đó. Nguồn có nhãn
  [NCC]: viết "theo công bố của nhà cung cấp [n]".
- Không trích tài liệu nội bộ (đề án, ADR, mã) bằng [n]; khi cần, nói "tài liệu thiết kế của nhóm (ADR-0004)" hoặc
  "mã nguồn, mô-đun `triage/scoring.py`".
- Giữ đúng thứ tự xuất hiện của số. Mở đầu chỉ dùng [1]–[12]; nếu cần nguồn số lớn hơn ở Mở đầu thì báo người dựng.

### A.5 Dự án truyền cảm hứng

- Nhắc **đúng một lần**, ở mục 1.3.3, với trích dẫn [27]. Trong thân bài không viết tên dự án đó; dùng "một bài dự
  thi đạt giải Nhì Gemini 3 Hackathon năm 2026 [27]". Tên chỉ xuất hiện trong mục [27] của danh mục tài liệu.
- Không dùng các thuật ngữ riêng của dự án đó liệt kê ở `AGENTS.md` mục 2, không dùng tính từ tiếng Anh nghĩa là "tự
  trị" có trong tên dự án đó, không dùng tên đó cho sản phẩm hay mô-đun. Không nhắc tên tệp bản mô tả trong `reports/`
  (tên tệp có chứa tên dự án đó); gọi là "đề án sản phẩm của nhóm".

### A.6 Dữ liệu cá nhân và con người

- Không tên người thật, không số điện thoại thật, không địa chỉ nhà thật. Ví dụ tin nhắn dùng số dạng 0900000xxx và
  tên thôn, xã cũ có thật nhưng hộ gia đình là hư cấu.
- Thành viên nhóm chỉ xuất hiện ở bìa. Trong thân bài, phân công ghi theo vai: Vai A (trưởng nhóm, pháp lý, khai báo
  AI), Vai B (backend, điều phối, cổng chính sách, CI), Vai C (AI, xử lý ngôn ngữ, xếp mức, đánh giá), Vai D (giao
  diện, bản đồ, bàn trực), Vai E (dữ liệu, kịch bản, kiểm thử, diễn tập). Giảng viên hướng dẫn không nêu tên trong thân
  bài.

### A.7 Văn bản pháp luật

Chỉ trích như sau, không thêm điều khoản ngoài nguồn:

| Văn bản | Trích | Cách dùng |
|---|---|---|
| Luật Phòng thủ dân sự 18/2023/QH15 | [13] | Cơ sở tổ chức PTDS |
| Quyết định 1899/QĐ-TTg | [14] (S) | Thành lập Ban Chỉ huy PTDS các cấp |
| Nghị định 200/2025/NĐ-CP | [8] | Chủ tịch UBND xã làm Trưởng Ban Chỉ huy PTDS cấp xã |
| Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 | [37], [36] | Xử lý dữ liệu trong tình huống khẩn cấp kèm nghĩa vụ; hiệu lực 01/01/2026 |
| Nghị định 356/2025/NĐ-CP | [38] | Hướng dẫn Luật BVDLCN |
| Luật Trí tuệ nhân tạo 134/2025/QH15 | [39], [10] | AI không thay thẩm quyền quyết định của con người trong cơ quan nhà nước |
| Luật An ninh mạng 116/2025/QH15 | [51] (S) | Lưu trữ trong nước, chỉ nhắc ở 3.8 và Kết luận 4.4 |
| Nghị định 142/2026/NĐ-CP | [60] (S, chưa xác minh) | Chỉ nhắc ở Kết luận 4.4, kèm "cần xác minh trên văn bản gốc" |
| Đạo luật AI của EU, Điều 14 | [40] | Tham chiếu thiết kế giám sát của con người, không phải quy định áp dụng |

Không viết "tuân thủ đầy đủ", "hợp pháp hoàn toàn". Viết "thiết kế hướng tới", "cần đánh giá tác động (DPIA) và ý
kiến pháp lý trước khi thí điểm".

### A.8 Thuật ngữ thống nhất

| Dùng | Không dùng | Ghi chú |
|---|---|---|
| tin, tin cầu cứu | yêu cầu thô, signal | Một lần gửi của một người |
| sự vụ | ca, incident, vụ việc | Một hộ hay một điểm cần cứu, gộp từ nhiều tin |
| bàn trực xã | dashboard, trung tâm chỉ huy | Màn hình làm việc của cán bộ trực |
| cán bộ trực xã, người chỉ huy, đội cứu hộ (đội trưởng), quản trị | dispatcher, commander | Bốn vai trò `truc_xa`, `chi_huy`, `doi_truong`, `quan_tri` |
| mức ưu tiên P1, P2, P3; "chờ người duyệt" | độ khẩn cấp đỏ, vàng | `CHO_NGUOI_DUYET` là kết quả, không phải lỗi |
| sàn P1 | ngưỡng cứng | Có một luật tính mạng là P1 |
| từ chối tự quyết | abstain | Hệ thống chuyển cho người |
| phương án điều động; lệnh điều động | kế hoạch, task | Phương án gồm nhiều lệnh |
| luật chính sách (POL-xxx), cổng chính sách | Policy Guardian | |
| nhật ký quyết định chuỗi băm | blockchain, sổ cái bất biến | Không gọi là blockchain |
| gộp trùng; giải địa danh; trích xuất | khử trùng, geocoding | |
| kịch bản phát lại S1 | dữ liệu thật, bộ dữ liệu | Luôn kèm "tổng hợp" lần đầu trong mỗi chương |
| bước xử lý, nút đồ thị | tác tử tự trị, bầy tác tử | Hệ thống không có tác tử tự chạy chuỗi dài |
| chế độ OFFLINE, DEGRADED, ONLINE | ngoại tuyến hoàn toàn (khi là tên chế độ) | Viết hoa như trên giao diện |

### A.9 Quy ước Markdown

- Tiêu đề: `## n.m Tên` và `### n.m.k Tên`; Mở đầu và Kết luận dùng `## 1. Tên` và `### 3.1 Tên`. Không sâu hơn `###`.
- Hình: một dòng riêng `![Hình n.k: Chú thích](../hinh/<tệp>.png)`. Văn bản phải nhắc "Hình n.k" trước dòng hình.
- Bảng: dòng chú thích `Bảng n.k: Tên bảng` ngay trên bảng pipe, văn bản nhắc "Bảng n.k" trước. Bảng tối đa 6 cột,
  ô ngắn; bảng dài hơn 20 dòng thì tách.
- Không HTML thô, không chú thích chân trang, không khối mã dài (tối đa 6 dòng, chỉ khi thật cần, ví dụ công thức U).
- Công thức viết trên một dòng riêng dạng văn bản: `U = 100 × (0,30·L + 0,20·V + 0,15·W + 0,15·R + 0,10·N + 0,10·I)`.
- Tên mã, tên trạng thái, tên tệp đặt trong dấu `` ` ``.

### A.10 Rà trước khi giao chương

1. Mọi số có [n], hoặc điều kiện đo, hoặc `[Mục tiêu]`.
2. Mọi Hình, Bảng được nhắc trước khi xuất hiện, đánh số liên tục trong chương.
3. Không có từ ở cột "Không dùng" (mục A.8) và danh sách "Không nói" (mục D).
4. Tìm không phân biệt hoa thường các chuỗi cấm ở `AGENTS.md` mục 2 và tên dự án truyền cảm hứng: chỉ được thấy trong
   danh mục tài liệu, mục [27].
5. Không số điện thoại nào ngoài dạng 0900000xxx; không tên người.
6. Số chữ trong khoảng ±10% ngân sách mục; tổng chương không vượt ngân sách chương quá 5%.

---

## B. Ngân sách chữ và trang

Số chữ đếm theo âm tiết tiếng Việt (tách bằng khoảng trắng), chỉ tính văn xuôi, không tính bảng, chú thích, tiêu đề.
Ước tính trang theo mẫu (Times New Roman 13, giãn dòng 1,3, vùng chữ 15 × 24,7 cm): khoảng 420 chữ một trang văn xuôi;
hình 0,4–0,8 trang; bảng 0,3–0,8 trang.

| Tệp | Phần | Văn xuôi (chữ) | Hình | Bảng | Trang ước tính |
|---|---|---|---|---|---|
| 00 | Lời cảm ơn | 180 | 0 | 0 | 1 |
| 01 | Mở đầu | 1.550 | 0 | 1 (0.1) | 4,5 |
| 02 | Chương 1 | 3.100 | 1 (1.1) | 2 (1.1, 1.2) | 9,5 |
| 03 | Chương 2 | 3.600 | 4 (2.1–2.4) | 7 (2.1–2.7) | 14,5 |
| 04 | Chương 3 | 3.400 | 5 (3.1–3.5) | 5 (3.1–3.5) | 13,5 |
| 05 | Chương 4 | 3.100 | 8 (4.1–4.8) | 4 (4.1–4.4) | 13 |
| 06 | Kết luận | 1.600 | 0 | 3 (5.1–5.3) | 5,5 |
| | **Phần chính (Mở đầu → Kết luận)** | **16.350** | **18** | **22** | **khoảng 60** |
| 07 | Tài liệu tham khảo | (60 mục) | | | 5 |
| | Phần đầu (2 bìa, lời cảm ơn, mục lục, ký hiệu, danh mục hình, danh mục bảng) | | | | khoảng 10 |
| | **Toàn báo cáo** | | | | **khoảng 75** |

Văn xuôi phần chính nằm trong khoảng yêu cầu 13.000–17.000 chữ. Nếu báo cáo dựng ra vượt 80 trang, cắt theo thứ tự:
1.3.2 (còn 250 chữ), 3.4 (còn 200), 4.2 (còn 250), 2.5 (còn 220); không cắt 2.8, 4.4, Kết luận 3.

---

## C. Bảng số liệu chuẩn (chỉ dùng các số này)

Điều kiện chung của mọi số đo dưới đây (viết một lần ở đầu 4.4 và nhắc lại ngắn ở Kết luận): đo ngày 10/12/2026 trên
cây mã đã gộp của hai nhánh `fix/gd0-an-toan` (7756e52) và `fix/gd0-ban-do-demo` (9f1b288); chế độ OFFLINE; trích xuất
chỉ bằng bộ quy tắc (không dùng LLM); kịch bản S1 do nhóm sinh và gán nhãn, nhãn ở trạng thái `CHUA_RA_SOAT`; vì nhóm
đã chỉnh quy tắc khi nhìn S1 nên mọi số trên S1 là số **trong mẫu**, không phải độ chính xác tổng quát.

| Nhóm | Chỉ số | Giá trị | Cách viết trong báo cáo |
|---|---|---|---|
| Kiểm thử | pytest backend | 721 ca đạt | "721 ca kiểm thử backend đều đạt, chạy dưới chốt chặn mạng" |
| | ruff, pyright | 0 lỗi | |
| | Kiểm thử đơn vị web | 142 ca đạt | |
| | Playwright đầu–cuối | 2 ca đạt; build web thành công | |
| | Bộ ca đánh giá dùng chung (eval) | tăng từ 21 lên 71 ca | "bộ ca hồi quy", không gọi là đo độ chính xác |
| Kịch bản S1 | Quy mô | 77 tin tổng hợp, 11 xã, phường cũ phía đông Đắk Lắk, 19–21/11/2025 | 52 sự vụ theo nhãn, hệ thống tạo 59 sự vụ |
| | Nhật ký sau phát lại | 568 mục, chuỗi hợp lệ | Số của bộ đo; giao diện cùng lượt ghi 570. Chỉ dùng 568, không giải thích chênh lệch khi chưa đối chiếu |
| Ưu tiên | Recall P1 theo tin | 1,0 (22/22) | "không bỏ sót tin P1 nào trên S1 (trong mẫu)" |
| | Recall P1 theo sự vụ | 1,0 (14/14) | |
| | Precision P1 theo tin / theo sự vụ | 0,55 / 0,667 | Giải thích: nhóm chủ ý chấp nhận xếp thừa P1 (sàn P1) |
| | Độ đúng mức ưu tiên | 0,519 (40/77) | Nói thẳng là thấp; nguyên nhân chính: P2/P3 và tin chờ người duyệt |
| | Tỷ lệ từ chối tự quyết | 0,143 (11/77); trước khi sửa 0,104 | Tăng có chủ đích sau khi thêm luật `R_KEU_CUU` |
| Gộp trùng | Precision / recall / F1 theo cặp | 0,958 / 0,59 / 0,73 (23/24 cặp đúng; nhãn có 39 cặp) | Thiết kế ưu tiên precision: gộp nhầm làm "mất" một hộ |
| Vị trí | Độ đúng xã | 0,955 (trên 67 tin có nhãn xã) | |
| | Tỷ lệ giải được xã | 0,87 | |
| Trích xuất | Nhóm dễ tổn thương (micro) P / R / F1 | 0,852 / 0,885 / 0,868 | |
| | Recall cờ tin cũ (STALE) | 0,714 (7 tin) | Mẫu số nhỏ, nói rõ |
| Điều động | Phương án 1 trong lượt chạy thật | 23 lệnh, đều là P1; 8 sự vụ chưa có đội (7 P2, 1 P1) | P1 thiếu đội sinh cảnh báo `ALERT:P1_KHONG_DU_DOI`, không tự leo thang |
| Thử đối kháng | Số tin thử | 139 (104 tin đơn, 35 bước trong chuỗi) | "đợt thử đối kháng nội bộ", không gọi là đánh giá độ chính xác |
| | Lần chạy đầu | 17/79 tin có mức kỳ vọng bị xếp khác; 5 lỗi gộp | |
| | Vấn đề phát hiện | 14 (9 an toàn, 1 gây khó xử, 4 nhỏ), đã sửa cả 14 | |
| OFFLINE | Kiểm toán socket (móc kiểm toán PEP 578) | 0 sự kiện kết nối ngoài loopback trên 698 yêu cầu HTTP; 106 lần thăm dò TCP, 0 ra ngoài | |
| | Trình duyệt | 0/522 và 0/533 yêu cầu ra ngoài ở hai lượt | |
| | Đối chứng dương | Chặn được yêu cầu tới `geocode.arcgis.com` | Bộ mã địa lý ArcGIS bị tắt ở mọi chế độ |
| | Thử rút dây mạng thật | Chưa làm; dự kiến tối 11/12/2026 | Nếu đã làm trước khi nộp, người dựng thay câu này bằng kết quả |
| Phụ thuộc | Gói Python kiểm giấy phép | 64 gói, 0 gói bị cấm, 2 gói MPL (certifi, tqdm) | PostGIS (GPL-2.0) chạy như dịch vụ riêng, không liên kết vào mã |
| Demo | Video dự phòng | `demo-du-phong-12-12.webm`, 2 phút 07 giây | |
| Chi phí | Mỗi yêu cầu, cấu hình lai B | khoảng 160 đồng [Mục tiêu] | Tỷ giá giả định 26.000 đồng/USD; khoảng 15% yêu cầu chuyển lên mô hình lớn |
| | Một năm thí điểm một tỉnh | 80–140 triệu đồng [Mục tiêu] | Chưa gồm nhân sự, thiết bị nút biên, kiểm thử xâm nhập |
| | Tin SMS | 650–900 đồng một tin [57] | |

Hằng số trong mã có thể trích (đã đối chiếu ngày 10/12/2026):

| Hằng số | Giá trị | Vị trí |
|---|---|---|
| Trọng số U | L 0,30; V 0,20; W 0,15; R 0,15; N 0,10; I 0,10 (minh họa, sẽ hiệu chỉnh với cán bộ) | `triage/scoring.py` |
| Ngưỡng P2 | U ≥ 40 thì P2, dưới 40 thì P3 (`P2_MIN_U`) | `triage/scoring.py` |
| Ngưỡng từ chối | độ tin cậy trích xuất < 0,5 hoặc C < 0,25 hoặc có mâu thuẫn → chờ người duyệt | `config.py`, `triage/scoring.py` |
| Phiên bản | bộ xếp mức `mcda-v2`; bộ luật chính sách `policy-2026.12.10.2` | |
| Gộp trùng | cửa sổ 24 giờ; ngưỡng 0,55; hai tọa độ chính xác cách nhau > 800 m thì không gộp | `fusion/dedup.py` |
| Điều động | tối đa 3 điểm một đội; ETA = khoảng cách đường chim bay × 1,4 / tốc độ (ca nô 12, đường bộ 20, đi bộ 3,5 km/h), cộng 15 phút xử lý ở mỗi điểm trước | `dispatch/solver.py` |
| Bất biến thời gian | P1 phải được giao hoặc leo thang trong T = 30 phút, quá thì cảnh báo; tin chỉ có mốc tương đối thành STALE sau X = 6 giờ (trừ P1) | `domain/state_machine.py` |
| Máy trạng thái | 16 trạng thái, 26 chuyển hợp lệ | `domain/state_machine.py` |

---

## D. Danh sách "Không nói" (và cách nói đúng)

| Không nói | Nói thay bằng |
|---|---|
| "Chính xác 100%", "không bao giờ bỏ sót P1" | "Trên S1 (trong mẫu), recall P1 là 1,0 (22/22 tin)" |
| "Thay thế tổng đài 112/113" | "Bổ sung cho 112 và 113, có thể là lớp tiền xử lý và bàn giao" |
| "AI quyết định", "tự động điều động" | "AI và bộ giải đề xuất, người chỉ huy duyệt từng lệnh" |
| "Đã thử nghiệm thực tế", "đã triển khai", "đã có khách hàng" | "Chạy trên kịch bản tổng hợp; thí điểm là kế hoạch GĐ2 [Mục tiêu]" |
| "Dùng dữ liệu thật" | "Dữ liệu tổng hợp dựng theo bối cảnh đợt lũ 19–21/11/2025" |
| "Đã phỏng vấn cán bộ xã" | "Quy trình hiện nay dựng lại từ văn bản và báo chí; phỏng vấn dự kiến ở GĐ1" |
| Số đo của LLM (độ chính xác trích xuất bằng LLM) | "Các số đo dùng bộ quy tắc; LLM là tùy chọn, chưa đo trên tập giữ riêng" |
| "Chịu được hàng nghìn tin mỗi phút", số tải | "Chưa đo tải; thiết kế chịu tràn ở đề án [Mục tiêu]" |
| "160 đồng mỗi yêu cầu" như kết quả | "khoảng 160 đồng [Mục tiêu], ước tính từ đơn giá công khai" |
| "Định tuyến tránh vùng ngập" | "ETA ước tính theo đường chim bay × 1,4; tuyến tránh ngập là kế hoạch GĐ1" |
| "Tuân thủ đầy đủ pháp luật" | "Thiết kế hướng tới …; cần DPIA và ý kiến pháp lý" |
| "Nhóm tự viết toàn bộ mã" | "Mã do nhóm viết với sự hỗ trợ của công cụ AI, đã khai báo" |
| "Đang chạy Postgres, Docker" | "Bản demo dùng kho trong bộ nhớ; lược đồ Postgres là hợp đồng cho thí điểm" |
| "Đã thử rút dây mạng" (khi chưa làm) | Kết quả kiểm toán socket và trình duyệt |
| Tên dự án truyền cảm hứng ngoài mục 1.3.3 | (không nhắc) |
| Con số không có điều kiện đo | Thêm điều kiện, hoặc bỏ |
| "Blockchain", "không thể sửa" | "Sửa hay xóa một mục giữa chuỗi bị phát hiện khi kiểm tra; cắt đuôi chưa phát hiện được cho tới khi neo đầu chuỗi ra ngoài" |
| "Có đăng nhập, bảo mật hoàn chỉnh" | "Danh tính ở GĐ0 là tiêu đề demo; quyền kiểm ở backend; đăng nhập là F26 GĐ1" |
| "Mô hình dự đoán lũ" | "Tiêu chí R lấy từ xu hướng nước trong tin; lớp nguy cơ theo xã là kế hoạch (F22)" |
| "Đầu tiên ở Việt Nam", "duy nhất" | So sánh cụ thể ở Bảng 1.2 |

---

## E. Dàn ý chi tiết

Ký hiệu trong mỗi mục: **TC** là tiêu chí con được phục vụ (xem `criteria-map.md`); **Nguồn** là [n] hoặc tệp nội bộ;
**H/B** là hình, bảng. Dòng in đậm đầu mỗi mục là đúng dòng tiêu đề phải viết trong tệp chương.

### E.0 Tệp `00-loi-cam-on.md` (180 chữ)

**`# LỜI CẢM ƠN`** · 180 chữ · TC 5.1

- Một đến hai đoạn, trang trọng, không tính từ sáo rỗng, không [n], không tên riêng của cá nhân.
- Cảm ơn: Ban Tổ chức cuộc thi và Khoa Công nghệ Thông tin, Trường Đại học Công Thương TP. Hồ Chí Minh; giảng viên
  hướng dẫn (không ghi tên); các cộng đồng mã nguồn mở và dữ liệu mở mà sản phẩm dựa vào (OpenStreetMap, Protomaps,
  MapLibre, LangGraph, VROOM, thư viện chuyển đổi đơn vị hành chính); các phóng viên đã ghi lại những lời cầu cứu
  trong mùa lũ 2025, giúp nhóm hiểu bài toán; lực lượng cứu nạn và tình nguyện viên.
- Câu kết: nhóm mong nhận góp ý của Hội đồng. Ký "Nhóm tác giả".

### E.1 Tệp `01-mo-dau.md` (1.550 chữ)

**`# MỞ ĐẦU`**

**`## 1. Giới thiệu`** · 700 chữ · TC 1.1 (chính), 1.2, 4.1 · Nguồn [1]–[12]

- Đoạn 1, thiệt hại: năm 2025 có 484 người chết và mất tích, thiệt hại 104.733 tỷ đồng [1]; năm 2026 đến 29/11 giảm
  còn 75 người [2]. Ý: thiệt hại giảm nhưng mỗi mùa lũ vẫn lặp lại một điểm nghẽn ở khâu xử lý tin.
- Đoạn 2, cảnh cụ thể: đợt lũ phía đông Đắk Lắk tháng 11/2025, hàng loạt lời cầu cứu trên mạng, có người ở trên mái
  nhà 16 tiếng; công an phải đăng số di động của từng cán bộ [3]. Chỉ đạo "không để người dân phải kêu cứu trên mái nhà
  trong đêm" [4]. Hạ tầng sập đúng lúc cần: gần 1,2 triệu khách hàng mất điện, 552 trạm BTS gián đoạn, 75/301 xã mất
  mạng truyền số liệu chuyên dùng [4]. Đây là lý do sản phẩm phải chạy được khi mất mạng.
- Đoạn 3, chỗ nghẽn là khâu xử lý tin: ở bão Harvey, 1.667 tweet có địa chỉ chỉ còn 824 vị trí sau khử trùng, khoảng 40%
  yêu cầu thiếu thông tin cần thiết [5]; ở Việt Nam, một nền tảng tình nguyện có gần 3.000 người dùng trong chưa đầy 24
  giờ nhưng chính nhóm làm thừa nhận dữ liệu trùng, lỗi thời, chưa xác minh [6]. Kết luận: thiếu không phải kênh nhận tin
  mà là lớp gộp, kiểm chứng, xếp ưu tiên và giao việc có người chịu trách nhiệm.
- Đoạn 4, vì sao bây giờ: từ 01/07/2025 cả nước còn 3.321 đơn vị cấp xã [7]; Chủ tịch UBND xã làm Trưởng Ban Chỉ huy
  PTDS cấp xã [8]; cán bộ nhiều nơi không chuyên trách, chưa có quy chế phối hợp liên xã, trong khi thiệt hại nền nhiều
  năm khoảng 240 người, 30.000 tỷ đồng mỗi năm [9]; người dân vẫn dùng tên xã, huyện cũ. Luật Trí tuệ nhân tạo xác định AI không thay thẩm quyền quyết định của con người trong cơ quan nhà nước
  [10]. Tổng đài 112 đã tiếp nhận toàn quốc [11] và tổng đài 113 hợp nhất đang được xây dựng [12].
- Đoạn 5, lý do chọn đề tài và hướng tiếp cận: nhóm chọn xây {{TEN_SAN_PHAM}}, trợ lý hỗ trợ ra quyết định cho bàn trực
  Ban Chỉ huy PTDS cấp xã. Một câu chuỗi xử lý: nhận tin → tách số điện thoại → trích xuất → giải địa danh → gộp trùng →
  xếp ưu tiên có lý do → người duyệt → đề xuất điều động → người chỉ huy duyệt → nhật ký. Nguyên tắc: AI và bộ giải đề
  xuất, con người quyết định; bổ sung cho 112, 113, không thay thế.

**`## 2. Mục tiêu đề tài`** · 380 chữ · TC 1.2 · Nguồn: `docs/FEATURES.md`, `docs/kien-truc/README.md`

- Câu dẫn mục tiêu tổng quát: xây và kiểm chứng một bàn trực xã chạy ngoại tuyến, rút ngắn thời gian từ lúc tin đến tới
  lúc có người chịu trách nhiệm, mà không để AI quyết định thay người.
- Danh sách đánh số, mỗi mục một câu "làm gì" và một câu "đo bằng gì":
  1. M1, tiếp nhận: nhận tin qua cổng web và trình phát lại kịch bản, tách số điện thoại ngay khi nhận, trả mã theo
     dõi cho người gửi. Đo: mọi tin có mã, văn bản lưu cho bước AI không còn số điện thoại.
  2. M2, xử lý thông minh: trích xuất trường có kiểu, đổi địa danh cũ sang mới, gộp trùng có lý do, xếp ưu tiên có giải
     thích. Đo: không bỏ sót tin P1 nào trên S1; precision gộp trùng ≥ 0,95 [Mục tiêu].
  3. M3, điều động có người duyệt: bộ giải đề xuất phương án, người chỉ huy duyệt từng lệnh; chỉ người hạ được P1. Đo:
     kiểm thử chứng minh không có đường nào giao việc khi chưa duyệt.
  4. M4, giải trình: mọi hành động có hệ quả qua cổng luật chính sách; mọi chuyển trạng thái có đúng một mục nhật ký
     chuỗi băm kiểm chứng được. Đo: số vi phạm chính sách bằng 0, chuỗi hợp lệ sau phát lại.
  5. M5, ngoại tuyến: toàn bộ demo chạy ở chế độ OFFLINE. Đo: 0 kết nối ra ngoài trong lượt demo.
  6. M6, trung thực về số đo: công bố số đo trong mẫu kèm giới hạn; lập kế hoạch đo trên tập giữ riêng S2 (trên 300 tin,
     hai người gán nhãn độc lập) [Mục tiêu].
- Một câu cuối: Kết luận mục 2, Bảng 5.1 đối chiếu kết quả với từng mục tiêu.

**`## 3. Đối tượng và phạm vi đề tài`** · 320 chữ · TC 1.2

**`### 3.1 Đối tượng nghiên cứu`** · 120 chữ

- Đối tượng nghiên cứu: quy trình tiếp nhận và xử lý tin cầu cứu ở cấp xã trong mùa lũ; tin văn bản tiếng Việt có dấu,
  không dấu, viết tắt; địa danh trước và sau sắp xếp đơn vị hành chính 2025.
- Người sử dụng: cán bộ trực xã, người chỉ huy (Trưởng, Phó Ban Chỉ huy PTDS xã), đội trưởng đội cứu hộ. Người hưởng
  lợi: người dân gửi tin và người thân ở xa.

**`### 3.2 Phạm vi`** · 200 chữ

- Làm ở Vòng Loại (danh sách ngắn): một bàn trực trên một máy tính xách tay ở chế độ OFFLINE; kênh vào là cổng web và
  trình phát lại; kịch bản tổng hợp S1 gồm 77 tin ở 11 xã, phường cũ phía đông Đắk Lắk, đợt lũ 19–21/11/2025; trích
  xuất bằng bộ quy tắc, LLM cục bộ là tùy chọn.
- Đã thiết kế, chưa cài đặt: kênh Zalo, SMS, bản ghi tổng đài, giọng nói; cơ sở dữ liệu Postgres; đăng nhập và phân
  quyền theo xã; định tuyến theo đường thật và tránh vùng ngập.
- Không làm (cố ý): thay 112, 113; tự giao nhiệm vụ không qua người; thu thập tin tự động từ mạng xã hội; phát cảnh báo
  đại chúng; dùng dữ liệu cá nhân thật.

**`## 4. Cấu trúc báo cáo`** · 150 chữ · TC 5.1 · H/B: Bảng 0.1

- Một đoạn nêu nội dung bốn chương và Kết luận (mỗi chương một câu).
- Câu dẫn bảng (lấy ở `criteria-map.md` phần 1) rồi chèn **Bảng 0.1** nguyên văn.

### E.2 Tệp `02-chuong-1.md` (3.100 chữ)

**`# CHƯƠNG 1: KHẢO SÁT HIỆN TRẠNG VÀ GIẢI PHÁP LIÊN QUAN`** · dẫn chương 40 chữ

- Chương khảo sát tổ chức và quy trình hiện nay ở cấp xã, các giải pháp trong và ngoài nước, các nghiên cứu liên quan,
  rồi rút ra khoảng trống mà sản phẩm nhắm tới.

**`## 1.1 Mục tiêu hệ thống`** · 240 chữ · TC 1.2, 4.1 · Nguồn: đề án mục 1.4

- Nói mục tiêu theo góc nhìn người dùng (khác M1–M6 ở Mở đầu là mục tiêu đề tài): hệ thống phải giúp bàn trực xã có
  một danh sách sự vụ đã gộp, đã xếp mức kèm lý do, biết sự vụ nào đã có người nhận; giúp người chỉ huy duyệt phương án
  điều động trong vài thao tác; giúp người dân biết tin đã được nhận; không thêm việc nhập liệu; chạy khi mất mạng.
- Chỉ số định hướng: thời gian từ tin đầu tiên của một sự vụ đến khi có người có tên, có vai trò nhận trách nhiệm (đề án
  gọi là "thời gian đến người chịu trách nhiệm"). Mục tiêu khi thí điểm: trung vị ≤ 10 phút, phân vị 90 ≤ 30 phút với
  P1 [Mục tiêu]; chưa đo ở GĐ0. Chỉ số bảo vệ: tỷ lệ xếp thiếu P1 ≤ 5% [Mục tiêu], vi phạm chính sách bằng 0 [Mục tiêu].

**`## 1.2 Hiện trạng`** · dẫn 30 chữ

- Một câu: nhóm chưa khảo sát thực địa; phần này dựng lại từ văn bản pháp luật và báo chí, phỏng vấn cán bộ xã dự kiến ở
  GĐ1.

**`### 1.2.1 Hiện trạng tổ chức`** · 400 chữ · TC 1.1, 1.2 · Nguồn [7], [8], [9], [11]–[14]

- Khung pháp lý: Luật Phòng thủ dân sự [13]; thành lập Ban Chỉ huy PTDS các cấp theo QĐ 1899 [14]; theo NĐ 200, Chủ
  tịch UBND xã làm Trưởng Ban Chỉ huy PTDS cấp xã, thành phần gồm quân sự, công an và phòng kinh tế xã [8].
- Sau sắp xếp: 3.321 xã, giảm gần 67% [7]; xã rộng hơn, nhận một phần việc của huyện cũ; cán bộ nhiều nơi không chuyên
  trách, thiếu quy chế phối hợp liên xã [9].
- Kênh chính thức: tổng đài 112 tiếp nhận sự cố, thiên tai toàn quốc [11]; tổng đài 113 hợp nhất đang được xây dựng
  [12]. Các tổng đài nhận cuộc gọi; tin qua mạng xã hội và nhóm chat không đi vào một hàng đợi chung.
- Nhận xét kết đoạn: cấp xã là nơi điều lực lượng tại chỗ nhanh nhất nhưng có ít công cụ nhất.

**`### 1.2.2 Quy trình tiếp nhận và xử lý tin cứu nạn hiện nay`** · 500 chữ · TC 1.1, 1.2 · Nguồn [3], [6], [15], [16] · H/B: **Hình 1.1**

- Nhắc Hình 1.1 trước khi chèn. Mô tả năm bước như hình: (1) người dân hoặc người thân ở xa gửi tin qua nhiều kênh: gọi
  số cán bộ, bình luận trang của cơ quan, nhóm Zalo, bản đồ tình nguyện [3, 15]; (2) cán bộ trực ghi chép thủ công vào
  sổ, bảng tính, nhóm chat; (3) gọi lại xác minh khi gọi được; (4) báo người chỉ huy, điều lực lượng tại chỗ bằng điện
  thoại; (5) tổng hợp báo cáo gửi cấp trên.
- Mỗi bước nêu điểm nghẽn: cùng một hộ được báo nhiều lần từ nhiều người; tin thiếu vị trí hoặc dùng tên xã cũ; tin cũ
  được đăng lại sau khi hộ đã an toàn (lũ 2020: hơn 2.500 tình nguyện viên gọi điện xác minh, hơn 60% yêu cầu sau đó
  đã an toàn [16]); quyết định không được ghi lại; người gửi không biết đã có ai nhận.
- Nói rõ: quy trình dựng lại từ báo chí, không phải quan sát trực tiếp.

**`### 1.2.3 Năm kiểu thất bại trong xử lý tin cầu cứu`** · 280 chữ · TC 1.1 · Nguồn [5], [16], [17], [3], [4] · H/B: **Bảng 1.1**

- Câu dẫn: từ quy trình trên, nhóm gom thành năm kiểu thất bại (Bảng 1.1); mỗi kiểu sinh ra một yêu cầu cho hệ thống,
  được dùng lại ở Chương 2.
- Năm kiểu: thiếu thông tin [5]; trùng lặp và lỗi thời [16]; chưa kiểm chứng (52 tài khoản đăng tin sai về mưa lũ bị xử
  lý [17]); không có người chịu trách nhiệm [3]; hạ tầng sập đúng lúc cần [4].
- Đoạn ngắn sau bảng: kiểu thứ tư là gốc của chỉ số định hướng ở 1.1.

**`## 1.3 Khảo sát các giải pháp hiện có`** · dẫn 30 chữ

- Một câu: khảo sát chia ba nhóm: trong nước, quốc tế, và các dự án cuộc thi.

**`### 1.3.1 Giải pháp trong nước`** · 380 chữ · TC 2.2 · Nguồn [11], [12], [18], [19], [6], [15], [16], [20]

- Tổng đài 112 [11]; tổng đài 113 hợp nhất [12]; TP. Hồ Chí Minh tích hợp 113, 114, 115 và xây trung tâm có định vị
  người gọi, bản đồ số [18]. Điểm mạnh: kênh chính thức. Giới hạn: nhận cuộc gọi, không gom tin mạng xã hội.
- Bản đồ cứu hộ khẩn cấp trên Zalo ra mắt 21/11/2025 [19]; nền tảng tình nguyện thongtincuuho.org [6, 15]; trang Cứu
  hộ miền Trung năm 2020 [16]. Điểm mạnh: lên nhanh, nhiều người dùng. Giới hạn do chính nhóm làm nêu: trùng, lỗi thời,
  chưa xác minh, chưa nối với chuỗi chỉ huy.
- Spectee vào Việt Nam năm 2026, giám sát mạng xã hội để cảnh báo, theo công bố của nhà cung cấp [20]. Đây là lớp phát
  hiện, không phải lớp tiếp nhận và điều phối cấp xã.

**`### 1.3.2 Giải pháp quốc tế`** · 360 chữ · TC 2.2 · Nguồn [21]–[26]

- PetaBencana.id (Indonesia): chatbot nhận báo cáo ngập qua mạng xã hội, bản đồ công khai [21]. SOCDA (Nhật Bản):
  chatbot thiên tai trên ứng dụng nhắn tin, theo [22].
- Trợ lý AI cho tổng đài 911 (Prepared ở Baltimore) theo công bố của nhà cung cấp [23]; báo cáo NTIA 2025 về chuyển đổi
  tổng đài 911 bằng AI ghi nhận còn thiếu số đo độc lập về thời gian tiết kiệm [24].
- Ushahidi: nền tảng mã nguồn mở gom báo cáo khủng hoảng, giấy phép AGPL-3.0 nên nhóm không dùng lại mã [25].
- Chuẩn CAP 1.2 cho trao đổi cảnh báo [26]: sản phẩm xuất báo cáo theo chuẩn này để nối với hệ thống khác.

**`### 1.3.3 Dự án cuộc thi và nguồn cảm hứng`** · 200 chữ · TC 2.2, 5.2 · Nguồn [27], `research_notes/…/01_…md`

- Đây là lần nhắc DUY NHẤT. Nội dung: ý tưởng ban đầu chịu ảnh hưởng của một bài dự thi đạt giải Nhì Gemini 3 Hackathon
  năm 2026 [27]: bảng điều hành khủng hoảng nhiều bước LLM trên một kịch bản 11 sự kiện dựng sẵn ở Mỹ.
- Khác biệt (viết thành đoạn, không bảng): kênh nhận tin thật bằng tiếng Việt và địa danh sau sắp xếp, thay vì kịch bản
  cố định; xếp ưu tiên bằng quy tắc và công thức, LLM không xếp mức; kiểm chứng bằng gọi lại, không bằng tìm kiếm web;
  nhật ký chuỗi băm kiểm chứng được, thay vì chữ ký rút gọn; chạy ngoại tuyến; có cơ sở dữ liệu thiết kế, kiểm thử tự
  động và số đo công bố.
- Câu cam kết: nhóm không dùng lại mã, giao diện, dữ liệu, tên thành phần hay thuật ngữ của dự án đó (kho mã của dự án
  không có giấy phép); việc này được ghi trong tệp khai báo sử dụng AI của nhóm (xem 4.6).

**`## 1.4 Các công trình nghiên cứu liên quan`** · 380 chữ · TC 2.1, 2.2, 5.2 · Nguồn [28]–[35]

- AI hỗ trợ điều phối viên: thử nghiệm ngẫu nhiên có đối chứng cho thấy cảnh báo học máy nhạy hơn nhưng không cải thiện
  kết quả vì phần lớn là báo động giả và người dùng bỏ qua [28]. Bài học: precision và cách giải thích quan trọng ngang
  độ nhạy.
- LLM phân loại thảm họa: áp quy trình START chỉ đúng 63,9%, phân loại thừa 32,9%, dao động khoảng 25 điểm theo cách
  viết lời nhắc [29]. Bài học: LLM không xếp mức ưu tiên cuối cùng.
- Tác tử LLM trong điều hành thảm họa: tác tử tốt nhất đạt 53,74% so với 80,48% của lộ trình chuẩn, khoảng cách tăng
  theo độ dài chuỗi [30]; hệ nhiều tác tử hỏng chủ yếu do thiết kế và kiểm chứng [31]. Bài học: chuỗi ngắn, có máy
  trạng thái tất định, kiểm chứng tập trung.
- Phân biệt "khẩn" và "hành động được" trong yêu cầu trên mạng xã hội [32]; máy dò văn bản do AI sinh gần như ngẫu nhiên
  trên văn bản thảm họa (AUROC 0,402–0,517) [33], nên sản phẩm không dựa vào máy dò mà dựa vào gọi lại. Cưỡng chế luật
  lúc chạy cho tác tử LLM [34] là cơ sở của cổng luật chính sách.
- Tiếng Việt: tài nguyên công khai gần nhất là bộ 1.492 bình luận gán nhãn tự động "cầu cứu/không" [35]; chưa có bộ
  dữ liệu điều phối cứu nạn có nhãn, nên nhóm tự sinh S1.

**`## 1.5 So sánh và khoảng trống`** · 260 chữ · TC 2.2 (chính), 1.2 · H/B: **Bảng 1.2**

- Nhắc Bảng 1.2; nói rõ cách điền: "Có", "Một phần", "Không", "Không công bố" (khi nguồn không nói, không suy là
  "Không").
- Đoạn sau bảng nêu khoảng trống: lớp điều hành giữa lời cầu cứu thô và mệnh lệnh, gồm gộp trùng xuyên kênh, kiểm chứng,
  theo dõi trạng thái có người chịu trách nhiệm, bàn giao vào chuỗi chính thức; cộng thêm hai điều kiện Việt Nam: địa
  danh sau sắp xếp và mất mạng diện rộng.
- Năm điểm khác biệt của {{TEN_SAN_PHAM}} (một câu mỗi điểm): sàn P1 tất định và từ chối tự quyết; gộp trùng giải thích
  được; giải địa danh cũ–mới; cổng luật chính sách và nhật ký chuỗi băm; chạy OFFLINE trên một máy.

### E.3 Tệp `03-chuong-2.md` (3.600 chữ)

**`# CHƯƠNG 2: PHÂN TÍCH HỆ THỐNG`** · dẫn chương 50 chữ

- Chương xác định tác nhân, ca sử dụng, yêu cầu, quy trình đề xuất, mô hình trạng thái, quy tắc nghiệp vụ, rồi phân
  tích các thuật toán xử lý thông minh.

**`## 2.1 Tác nhân và người sử dụng`** · 230 chữ · TC 3.1, 1.1, 4.1 · H/B: **Bảng 2.1** · Nguồn: `web/README.md` mục "Danh tính và vai trò"

- Sáu tác nhân: người dân hoặc người thân; cán bộ trực xã; người chỉ huy; đội trưởng đội cứu hộ; quản trị; người điều
  khiển diễn tập (là người chỉ huy hoặc quản trị ở chế độ diễn tập). Một hệ thống ngoài: cấp trên (Ban Chỉ huy PTDS
  tỉnh, tổng đài 112, 113) nhận báo cáo.
- Nhấn mạnh: quyền gắn với vai trò, kiểm ở backend; người chỉ huy là người duy nhất duyệt lệnh điều động và xuất báo cáo.

**`## 2.2 Mô hình ca sử dụng`** · 300 chữ · TC 3.1 · H/B: **Hình 2.1**, **Bảng 2.2**

- Nhắc Hình 2.1 (sơ đồ) và Bảng 2.2 (mô tả ngắn 14 ca sử dụng UC01–UC14). Giải thích quan hệ «include» "Kiểm tra chính
  sách" ở UC05, UC08, UC11, UC13; ca sử dụng nét đứt là thiết kế cho GĐ1.
- Danh sách UC (dùng đúng mã):
  UC01 Gửi tin cầu cứu (người dân); UC02 Tra cứu trạng thái bằng mã theo dõi (người dân); UC03 Theo dõi hàng đợi và bản
  đồ sự vụ (cán bộ trực); UC04 Xem bằng chứng và lý do xếp mức (cán bộ trực, người chỉ huy); UC05 Duyệt, sửa vị trí,
  đổi mức, bác bỏ sự vụ (cán bộ trực); UC06 Ghi kết quả gọi lại xác minh (cán bộ trực); UC07 Yêu cầu đề xuất phương án
  điều động (cán bộ trực, người chỉ huy); UC08 Duyệt từng lệnh điều động (người chỉ huy); UC09 Cập nhật trạng thái nhiệm
  vụ (đội trưởng); UC10 Xem và kiểm tra nhật ký quyết định (người chỉ huy, cán bộ trực); UC11 Lập báo cáo nhanh và xuất
  CAP 1.2 (người chỉ huy, gửi cấp trên); UC12 Phát lại kịch bản diễn tập (người điều khiển diễn tập); UC13 Đặt lại dữ
  liệu diễn tập (người điều khiển diễn tập); UC14 Gửi tin qua Zalo, SMS, tổng đài (người dân; thiết kế GĐ1, nét đứt).

**`## 2.3 Yêu cầu chức năng`** · 250 chữ · TC 3.1, 3.2 · H/B: **Bảng 2.3** · Nguồn: `docs/FEATURES.md`

- Nhắc Bảng 2.3: 14 yêu cầu CN01–CN14, mỗi yêu cầu gắn mã tính năng F và trạng thái ở GĐ0 ("Đã có", "Một phần", "Mô
  phỏng", "Thiết kế"). Đoạn văn nói 28 tính năng F01–F28 được đặc tả theo Spec Kit; bảng chỉ liệt kê phần lõi.
- Đoạn ngắn nêu các mục "Một phần" và "Mô phỏng" thẳng thắn: hiện trường là mô phỏng; phản hồi người dân nằm trong hộp
  thư đi, chưa gửi qua kênh thật; ETA là ước tính.

**`## 2.4 Yêu cầu phi chức năng`** · 320 chữ · TC 3.2 (bảo mật), 3.1 · H/B: **Bảng 2.4** · Nguồn [36]–[40], đề án mục 7

- Nhắc Bảng 2.4: PCN01–PCN10 (an toàn quyết định; giám sát của con người; bảo vệ dữ liệu cá nhân; phân quyền; truy vết
  và giải trình; hoạt động ngoại tuyến; ổn định khi đầu ra LLM lỗi; hiệu năng [Mục tiêu]; khả dụng giao diện; giấy
  phép và bảo trì).
- Văn xuôi giải thích ba yêu cầu chi phối thiết kế, trích theo đúng thứ tự số: (1) dữ liệu cá nhân: pháp luật cho phép
  xử lý dữ liệu cá nhân không cần đồng ý trong tình huống khẩn cấp, kèm nghĩa vụ [36], theo Luật 91/2025/QH15 [37] và
  NĐ 356/2025/NĐ-CP [38], nên số điện thoại tách khỏi văn bản ngay khi nhận, bước AI chỉ thấy mã tham chiếu; (2) giám
  sát của con người: Luật AI [39] và tham chiếu Điều 14 của Đạo luật AI EU [40] dẫn tới việc mọi tác động ra ngoài đặt
  sau điểm dừng chờ người duyệt; (3) ngoại tuyến: dữ liệu bản đồ, mô hình, quy tắc nằm trên máy.
- Hiệu năng: lấy mục tiêu độ trễ theo chặng ở đề án mục 7.1, gắn [Mục tiêu], nói chưa đo tải.

**`## 2.5 Quy trình nghiệp vụ đề xuất`** · 300 chữ · TC 1.2, 3.1 · H/B: **Hình 2.2**

- Nhắc Hình 2.2 (sơ đồ làn bơi so với Hình 1.1). Mô tả theo làn: người dân gửi tin và nhận mã; hệ thống xử lý tự động
  tới khi có quyết định xếp mức; cán bộ trực duyệt hoặc sửa (điểm dừng thứ nhất); hệ thống đề xuất phương án; người chỉ
  huy duyệt từng lệnh (điểm dừng thứ hai); đội nhận nhiệm vụ, báo trạng thái; người dân nhận phản hồi theo mẫu; cấp
  trên nhận báo cáo.
- Đối chiếu với Hình 1.1: điểm nghẽn nào được bỏ (ghi chép tay, trùng lặp, không biết ai nhận) và điểm nào vẫn cần
  người (gọi lại xác minh, quyết định điều động).

**`## 2.6 Mô hình trạng thái sự vụ`** · 300 chữ · TC 3.1, 3.2 · H/B: **Hình 2.3** · Nguồn: `domain/state_machine.py`

- Nhắc Hình 2.3: 16 trạng thái, 26 chuyển hợp lệ. Giải thích nhóm trạng thái: tiếp nhận (RECEIVED, NORMALISED,
  NEED_INFO), kiểm chứng (CLUSTERED, UNCONFIRMED, CONFIRMED), quyết định (TRIAGED, REVIEW, PROPOSED, ASSIGNED), hiện
  trường (EN_ROUTE, BLOCKED), kết thúc và ngoại lệ (ESCALATED, STALE, REJECTED, RESOLVED).
- Chuyển chỉ con người được làm (in đậm trong hình): sang ASSIGNED, CONFIRMED (sau gọi lại thành công), REJECTED, hạ P1.
- Trung thực: GĐ0 chưa có lệnh API cho chuyển TRIAGED → ESCALATED (nét đứt trong hình), dự kiến GĐ1.

**`## 2.7 Quy tắc nghiệp vụ và bất biến`** · 230 chữ · TC 3.1, 3.2 · H/B: **Bảng 2.5** · Nguồn: `docs/kien-truc/README.md`

- Nhắc Bảng 2.5: bảy bất biến I1–I7 (nội dung, nơi thực thi, kiểm thử). I1 giao việc phải có người duyệt; I2 chỉ gọi lại
  thành công mới thành CONFIRMED; I3 chỉ người hạ P1; I4 P1 phải được giao hoặc leo thang trong T = 30 phút, quá thì
  cảnh báo; I5 tin chỉ có mốc thời gian tương đối thành STALE sau X = 6 giờ, trừ P1; I6 chỉ người bác bỏ, tin mới mâu
  thuẫn thì mở lại; I7 mỗi chuyển trạng thái đúng một mục nhật ký.
- Một câu: các bất biến được kiểm ở ba lớp: mô hình dữ liệu, máy trạng thái và cổng luật chính sách; lược đồ CSDL thí
  điểm lặp lại một phần bằng ràng buộc CHECK và trigger (3.3).

**`## 2.8 Phân tích các thuật toán xử lý thông minh`** · dẫn 200 chữ · TC 2.1 (chính) · H/B: **Bảng 2.6**, **Hình 2.4**

- Mở bằng Bảng 2.6: sáu khả năng mà tiêu chí "tính thông minh" nêu (tự động hóa, phân tích, dự đoán, đề xuất, tối ưu
  hóa, hỗ trợ ra quyết định) và thành phần đáp ứng, kèm mức độ ở GĐ0. Khả năng "dự đoán" ghi đúng: GĐ0 chỉ có tiêu chí
  R theo xu hướng nước trong tin và cờ tin cũ; lớp nguy cơ theo xã là kế hoạch.
- Nhắc Hình 2.4: đường ống sáu tầng L0–L5 (trích xuất có kiểu, quy tắc tất định, bộ giải, luật chính sách, người duyệt,
  nhật ký). Nguyên tắc: mô hình ngôn ngữ chỉ ở L0 và để viết diễn giải; quyết định nằm ở L1–L4.

**`### 2.8.1 Chuẩn hóa và trích xuất có cấu trúc`** · 240 chữ · TC 2.1 · Nguồn [41], `nlp/`, `extraction/`

- Chuẩn hóa: bỏ dấu để so khớp, đổi viết tắt và kiểu chữ mạng, xóa ký tự vô hình, tách số điện thoại và email trước mọi
  bước khác.
- Trích xuất ra đối tượng `ExtractedRequest` (nguy hiểm, nhóm dễ tổn thương, số người, xu hướng nước, vị trí, cờ "đã an
  toàn", cờ chia sẻ lại, độ tin cậy từng trường). Hai đường: bộ quy tắc luôn chạy; LLM tùy chọn, đầu ra phải qua schema
  Pydantic và kiểm tra ngữ nghĩa, vì ràng buộc cấu trúc không bảo đảm đúng nghĩa [41]. Lỗi thì thử lại có giới hạn rồi
  chuyển "Cần người xem".
- Nhãn nguồn `rules`, `cached`, `live` hiện trên giao diện; demo dùng `rules` cho cả 77 tin.

**`### 2.8.2 Giải địa danh cũ – mới`** · 240 chữ · TC 2.1, 2.2 · Nguồn [42], `geo/`

- Đầu vào: tên thôn, xã, huyện, tỉnh cũ hoặc mới, có dấu hoặc không; tọa độ thập phân, độ phút giây, dấu phẩy thập phân;
  Plus Code. Thư viện chuyển đổi 63 tỉnh cũ sang 34 tỉnh mới [42] cộng bảng địa danh của nhóm.
- Đầu ra: xã mới, mức phân giải (tọa độ, số nhà, thôn, xã, không rõ), bán kính bất định `uncertainty_m`, cờ `in_area`.
- Giới hạn nêu thẳng: kiểm tra "trong địa bàn" dùng hợp các khung bao của huyện cũ, nên dải biên vài km (có nơi tới
  khoảng 20 km) ngoài tỉnh vẫn có thể bị coi là trong tỉnh; GĐ1 thay bằng ranh giới xã.

**`### 2.8.3 Gộp trùng giải thích được`** · 300 chữ · TC 2.1, 2.2 · Nguồn `fusion/dedup.py`

- Bài toán: nhiều người báo cùng một hộ; gộp nhầm làm "mất" một hộ, nên ưu tiên precision.
- Thứ tự quy tắc: khác xã đã giải được thì không bao giờ gộp, kể cả cùng số điện thoại; cùng mã liên lạc (số đã băm)
  thì gộp; hai tọa độ chính xác cách nhau hơn 800 m thì không gộp; còn lại tính điểm trong cửa sổ 24 giờ với ngưỡng 0,55.
- Điểm gồm khóa hộ (thôn 0,35; tên người 0,35; mốc nhận biết 0,3; tuổi 0,3; quan hệ thân nhân 0,15), trừ điểm khi
  lệch người (0,35), lệch nhóm (0,4), lệch số người (0,2); tương đồng văn bản chỉ được tính khi mỗi bên có đủ dấu hiệu
  phân biệt hộ; tin báo theo nhóm ("20 hộ") không gộp với sự vụ một hộ.
- Mỗi lần gộp ghi lý do đọc được ("cùng thôn, cùng tên người, cách 120 m") vào nhật ký và hiện ở bảng bằng chứng.

**`### 2.8.4 Xếp ưu tiên có sàn P1 và từ chối tự quyết`** · 390 chữ · TC 2.1 (chính) · Nguồn [29], [43], `triage/scoring.py` · H/B: **Bảng 2.7**

- Ba lớp quyết định theo thứ tự: (1) sàn P1: chỉ cần một luật `R_TINH_MANG_*` kích hoạt trên trường đã trích (ví dụ
  mắc kẹt khi nước chưa rút; trẻ sơ sinh trong vùng nước; người không tự di chuyển trong vùng nước; cần cấp cứu y tế;
  sạt lở có người) là P1; (2) từ chối tự quyết: tin chia sẻ lại có dấu hiệu tính mạng, tin mâu thuẫn "đã an toàn", độ
  tin cậy trích xuất < 0,5, điểm tin cậy C < 0,25, hay lời kêu cứu chưa nhận ra nguy hiểm cụ thể (`R_KEU_CUU`) đều thành
  "chờ người duyệt"; (3) còn lại tính điểm khẩn cấp U, U ≥ 40 là P2, dưới 40 là P3.
- Công thức U trên một dòng; nhắc Bảng 2.7 cho định nghĩa từng tiêu chí, trọng số và cách tính ở GĐ0. Trọng số là minh
  họa, sẽ hiệu chỉnh cùng cán bộ bằng phương pháp phân tích thứ bậc (AHP) [Mục tiêu].
- Hai điểm số phụ: A (khả thi hành động, theo mức phân giải vị trí và có liên lạc) và C (tin cậy, theo nguồn độc lập,
  khớp vùng ngập, nhất quán, gọi lại, mâu thuẫn). Lớp vùng ngập minh họa không bao giờ cộng vào C; nếu một luật tính mạng
  chỉ đứng được nhờ lớp minh họa thì quyết định mang thêm mã `R_VUNG_NGAP_MINH_HOA` và lý do yêu cầu gọi lại (thà xếp
  thừa còn hơn bỏ sót).
- Lý do không để LLM xếp mức: kết quả [29]. Hướng hiệu chuẩn ngưỡng từ chối bằng phương pháp conformal [43] [Mục tiêu].
- Công bằng: công thức không dùng văn phong, dấu, kênh hay việc người báo là người thân.

**`### 2.8.5 Đề xuất điều động theo tầng`** · 250 chữ · TC 2.1 · Nguồn [44], `dispatch/solver.py`

- Mô hình hóa thành bài toán định tuyến phương tiện (VRP) giải bằng VROOM [44]: đội là phương tiện, sự vụ là điểm cần
  tới, mỗi đội tối đa 3 điểm, kỹ năng phương tiện (ca nô, đường bộ, đi bộ).
- Giải theo tầng: mọi P1 trước, P2 trên phần năng lực còn lại, nên hai sự vụ P2 không thể đẩy một P1 ra ngoài. Có
  phương án dự phòng tham lam khi bộ giải lỗi.
- ETA ước tính: đường chim bay × 1,4 chia tốc độ giả định, cộng 15 phút xử lý ở mỗi điểm trước. Nêu rõ đây là ước tính.
- Không có lệnh: phương án lưu với trạng thái `KHONG_CO_LENH`, không cần duyệt. P1 không có đội phù hợp: giữ ở TRIAGED,
  sinh cảnh báo `ALERT:P1_KHONG_DU_DOI` cho người chỉ huy; hệ thống không tự leo thang.

### E.4 Tệp `04-chuong-3.md` (3.400 chữ)

**`# CHƯƠNG 3: THIẾT KẾ HỆ THỐNG`** · dẫn chương 50 chữ

**`## 3.1 Kiến trúc tổng thể và lựa chọn công nghệ`** · 480 chữ · TC 3.1 (chính) · H/B: **Hình 3.1**, **Bảng 3.1**

**`### 3.1.1 Kiến trúc phân lớp`** · 260 chữ · Nguồn: `docs/kien-truc/README.md`

- Nhắc Hình 3.1. Các khối: kênh vào (cổng web, trình phát lại; Zalo, SMS, tổng đài nét đứt); trình duyệt (bàn trực, cổng
  người dân); backend (API, máy trạng thái và đồ thị điều phối, các bước xử lý, cổng luật chính sách, nhật ký); lưu trữ
  (kho trong bộ nhớ ở GĐ0, kho PII tách riêng, tệp nhật ký JSONL tùy chọn; Postgres cho thí điểm); mô hình (LLM cục bộ
  tùy chọn, nét đứt); đích ngoài (tệp CAP, báo cáo nhanh).
- Nguyên tắc: máy trạng thái tất định là xương sống; mỗi bước nhận và trả đối tượng có kiểu; mọi tác động ra ngoài sau
  điểm dừng chờ người.

**`### 3.1.2 Lựa chọn công nghệ`** · 220 chữ · Nguồn [42], [44]–[49], ADR-0001…0008, `docs/KHAI-BAO-SU-DUNG-AI.md`

- Nhắc Bảng 3.1: lớp, công nghệ và phiên bản, giấy phép, lý do, phương án đã loại. Văn xuôi trích theo đúng thứ tự số:
  LangGraph cho máy trạng thái có điểm dừng [45]; FastAPI cho giao diện lập trình và luồng sự kiện [46]; MapLibre [47]
  với nền PMTiles cục bộ [48] để chạy ngoại tuyến; Ollama để chạy mô hình cục bộ khi cần [49]; VROOM thay vì để LLM phân
  công [44]. Mỗi quyết định gắn mã ADR tương ứng. Chính sách giấy phép: không AGPL, GPL, SSPL, Elastic, phi thương mại trong `backend/` và `web/`,
  CI kiểm tự động.

**`## 3.2 Đồ thị điều phối và điểm dừng chờ người duyệt`** · 380 chữ · TC 2.1, 3.1 · Nguồn [45], [50], `graph/pipelines.py` · H/B: **Hình 3.2**

- Nhắc Hình 3.2: ba đồ thị LangGraph. Tiếp nhận: extract → (dừng sau extract; trích xuất chạy ngoài khóa kho để không
  chặn bàn trực) → fuse → triage → notify. Duyệt: ask → `interrupt()` → apply. Điều động: propose → nếu có lệnh thì
  await_approval (`interrupt()`) → apply, không có lệnh thì kết thúc.
- Điểm khôi phục: GĐ0 dùng bộ lưu trong bộ nhớ (`InMemorySaver`); GĐ1 chuyển sang SQLite hoặc Postgres để khôi phục sau
  khi khởi động lại. Ghi đúng như vậy.
- Lý do dùng `interrupt()` [50]: dừng đồ thị, chờ quyết định của người, chạy tiếp với đúng trạng thái; mọi tác động ra
  ngoài nằm sau điểm dừng.

**`## 3.3 Thiết kế dữ liệu`** · 400 chữ · TC 3.1 · Nguồn: `domain/models.py`, `infra/db/schema.sql` · H/B: **Hình 3.3**

**`### 3.3.1 Mô hình dữ liệu trong bản demo`** · 150 chữ

- Bản demo dùng kho trong bộ nhớ với các đối tượng Pydantic (tin, sự vụ, quyết định xếp mức, phương án điều động, mục
  nhật ký); kho PII là kho riêng trong bộ nhớ. Nhật ký có thể ghi ra tệp JSONL để giữ chuỗi giữa các lần chạy.

**`### 3.3.2 Lược đồ cơ sở dữ liệu cho thí điểm`** · 250 chữ

- Nhắc Hình 3.3: lược đồ PostgreSQL 17, PostGIS 3.5, pgvector 0.8 gồm 17 bảng. Nêu ba nhóm: tham chiếu (đơn vị hành
  chính, bí danh địa danh, ảnh chụp nguy cơ, người dùng, đội); nghiệp vụ (sự vụ, người báo, tin có vector nhúng 1024
  chiều, tệp đính kèm, bằng chứng, quyết định xếp mức, phương án, lệnh, cập nhật trạng thái, thông báo); kiểm toán
  (`audit_log`, không khóa ngoại tới sự vụ để nhật ký sống lâu hơn dữ liệu nghiệp vụ). Bảng liên lạc nằm ở schema `pii`
  riêng, mã hóa bằng pgcrypto.
- Ràng buộc trong CSDL lặp lại bất biến: trigger cấm UPDATE, DELETE, TRUNCATE trên `audit_log` và kiểm chuỗi khi chèn;
  lệnh chỉ chèn được khi phương án đã duyệt; CHECK: P1 do hệ thống phải có luật `R_TINH_MANG_`, quyết định của người phải
  có lý do, quyết định từ chối tự quyết phải là "chờ người duyệt".
- Câu bắt buộc: bản demo chưa chạy Postgres; lược đồ là hợp đồng cho thí điểm.

**`## 3.4 Giao diện lập trình và luồng sự kiện`** · 280 chữ · TC 3.1 · Nguồn [46], `api/main.py` · H/B: **Bảng 3.2**

- Nhắc Bảng 3.2: nhóm điểm cuối (sức khỏe và siêu dữ liệu; tiếp nhận và tra cứu mã; sự vụ và duyệt; điều động; đội;
  nhật ký; hộp thư đi; báo cáo; diễn tập; luồng sự kiện SSE).
- Danh tính demo qua hai tiêu đề `X-Actor-Id`, `X-Actor-Role`: thiếu thì 401; bị luật chặn thì 403 kèm mã luật; trạng
  thái không cho phép thì 409. Luồng sự kiện đẩy một chiều (SSE) cập nhật bàn trực.

**`## 3.5 Cổng luật chính sách dạng mã`** · 400 chữ · TC 2.2, 3.2 (chính) · Nguồn [34], `docs/POLICY.md` · H/B: **Hình 3.4**, **Bảng 3.3**

- Nhắc Hình 3.4: mỗi hành động đề xuất (`ProposedAction`) đi qua bộ máy luật, nhận một trong ba kết luận CHO_PHEP,
  HOI_NGUOI, CHAN (CHAN thắng HOI_NGUOI), rồi được ghi vào nhật ký. Luật chạy ngoài mô hình, có phiên bản
  (`policy-2026.12.10.2`), mỗi luật có kiểm thử riêng; theo tinh thần cưỡng chế lúc chạy [34].
- Nhắc Bảng 3.3: bảy luật POL-001…006 và POL-011 (nội dung, kết luận khi vi phạm, ví dụ). Ví dụ minh họa: hệ thống đề
  xuất hạ một P1 thì bị chặn (`POLICY:CHAN`), P1 và trạng thái giữ nguyên.
- Mã POL-007…010 để dành; mã kế tiếp là POL-012.

**`## 3.6 Nhật ký quyết định chuỗi băm`** · 300 chữ · TC 2.2, 3.2, 5.2 · Nguồn: `ledger/ledger.py`

- Cấu trúc mục: thời điểm, tác nhân, vai trò, hành động, đối tượng, dữ liệu, `prev_hash`, `hash`. Mục gốc có
  `prev_hash` là 64 số 0; `hash` là SHA-256 của JSON chuẩn hóa (khóa sắp xếp, không thoát Unicode, dấu phân cách gọn) của
  cả mục kể cả `prev_hash`.
- `verify()` duyệt lại chuỗi, phát hiện sửa hay xóa một mục ở giữa. Giao diện có nút kiểm tra (Hình 4.8).
- Giới hạn nêu thẳng: cắt bớt phần đuôi hoặc viết lại cả chuỗi chưa phát hiện được cho tới khi đầu chuỗi được neo ra
  ngoài (ký số, bản sao ghi một lần) ở GĐ2. Không gọi là blockchain.

**`## 3.7 Thiết kế giao diện người dùng`** · 330 chữ · TC 3.2, 5.1 · Nguồn [47], [48], `web/README.md` · H/B: **Bảng 3.4**

- Nhắc Bảng 3.4: sáu màn hình (Bàn trực `/`, Điều động `/dieu-dong`, Hiện trường `/doi`, Báo cáo `/bao-cao`, Diễn tập
  `/dien-tap`, Cổng người dân `/gui-yeu-cau`), vai trò dùng, chức năng, hình minh họa ở Chương 4.
- Nguyên tắc: bàn trực ba vùng (hàng đợi, bản đồ, chi tiết) cho laptop từ 1366 px; mọi quyết định hiện lý do và mã luật;
  nhãn nguồn `rules`, `cached`, `live`; nhãn "dữ liệu minh họa" cho lớp vùng ngập; tiếng Việt toàn bộ.
- Bản đồ: MapLibre với nền PMTiles cục bộ [47, 48], khung nhìn khóa trong tỉnh demo (107,2–109,8° Đông, 11,9–14,0° Bắc,
  thu nhỏ tối thiểu mức 7), nên không hiện vùng biển xa với nhãn thiếu hoặc nhãn nước ngoài; sự vụ ngoài khung được đếm
  và chuyển người trực xác minh.

**`## 3.8 Bảo mật và bảo vệ dữ liệu cá nhân`** · 420 chữ · TC 3.2 (chính), 4.1 · Nguồn [36]–[38], [51], [52] · H/B: **Bảng 3.5**

**`### 3.8.1 Danh tính và phân quyền`** · 140 chữ

- GĐ0: danh tính demo qua tiêu đề, quyền kiểm ở backend theo vai trò và luật chính sách (không chỉ ẩn nút trên giao diện).
  Chưa có đăng nhập và phạm vi theo xã; GĐ1 làm tính năng F26 (phân quyền theo vai trò cơ bản, phạm vi xã).

**`### 3.8.2 Dữ liệu cá nhân`** · 140 chữ

- Tách số điện thoại, email khỏi văn bản ngay khi nhận; bước AI chỉ nhận mã tham chiếu; luật POL-003 chặn gửi dữ liệu
  chưa che tới LLM đám mây (máy chủ Ollama không phải localhost hoặc mô hình gắn `:cloud` cũng tính là đám mây). Dữ liệu
  demo là tổng hợp. Thí điểm: lưu trên máy chủ trong nước [51], DPIA trước khi xử lý dữ liệu thật [36–38].

**`### 3.8.3 Mô hình mối đe dọa`** · 140 chữ

- Nhắc Bảng 3.5: mối đe dọa → biện pháp → cách kiểm chứng (tin giả hay tin cũ đăng lại; lời nhắc độc hại trong tin;
  người dùng vượt quyền; rò rỉ số điện thoại; sửa nhật ký; lộ khóa bí mật trong mã [52]; kết nối ra ngoài khi demo; phụ
  thuộc giấy phép không phù hợp).

**`## 3.9 Chế độ vận hành và mô hình triển khai`** · 360 chữ · TC 4.1 (chính), 4.2 · Nguồn: đề án mục 4.4, 10.1 · H/B: **Hình 3.5**

**`### 3.9.1 Ba chế độ vận hành`** · 180 chữ

- ONLINE (đủ mạng, có thể gọi mô hình lớn sau khi che PII), DEGRADED (mạng yếu, chỉ mô hình cục bộ và hàng đợi gửi
  sau), OFFLINE (không mạng, bộ quy tắc và mô hình cục bộ, bản đồ cục bộ). GĐ0 chạy OFFLINE, giao diện chỉ hiển thị chế
  độ; công tắc và chuyển tự động là GĐ1 (F19).

**`### 3.9.2 Mô hình triển khai`** · 180 chữ

- Nhắc Hình 3.5: nút biên cấp xã (máy mini hoặc laptop, bộ lưu điện, router 4G, thiết bị vệ tinh tùy chọn); máy chủ cấp
  tỉnh đặt tại trung tâm dữ liệu trong nước; mặc định là dịch vụ phần mềm cho cơ quan nhà nước, phân vùng theo tỉnh;
  tỉnh có yêu cầu thì cài tại trung tâm dữ liệu của tỉnh. Đồng bộ khi có mạng lại.

### E.5 Tệp `05-chuong-4.md` (3.100 chữ)

**`# CHƯƠNG 4: CÀI ĐẶT VÀ ĐÁNH GIÁ HỆ THỐNG`** · dẫn chương 50 chữ

- Một câu nhắc ghi chú của biểu mẫu: Vòng 1 chưa bắt buộc cài đặt; nhóm đã cài đặt các chức năng chính để kiểm chứng
  thiết kế.

**`## 4.1 Môi trường và công cụ`** · 230 chữ · TC 3.1 · Nguồn [45]–[49], [53], `docs/KHAI-BAO-SU-DUNG-AI.md` · H/B: **Bảng 4.1**

- Nhắc Bảng 4.1: Python 3.12 quản lý bằng uv; FastAPI; Pydantic v2; LangGraph 1.3; pyvroom; Node và pnpm; Next.js 16.5,
  React 19.3, MapLibre 6.21, PMTiles 4.5, shadcn/ui; Ollama (gemma4:e4b, máy phát triển dùng qwen3:1.7b) tùy chọn;
  pytest, promptfoo, Playwright; máy demo là laptop chạy Windows (cấu hình lấy ở runbook, không ghi số sê-ri).

**`## 4.2 Tổ chức mã nguồn và quy trình phát triển`** · 350 chữ · TC 4.2, 5.2, 3.1 · Nguồn [52]–[54], `AGENTS.md` mục 7

- Thư mục chính: `backend/src/cuunan/` (domain, nlp, extraction, geo, fusion, triage, dispatch, policy, ledger, graph,
  service, store, comms, reports, api, replay), `web/`, `data/`, `eval/`, `infra/`, `tools/`, `docs/`. Một câu cho mỗi
  nhóm, không liệt kê tệp.
- Quy trình: đặc tả 28 tính năng F01–F28 theo Spec Kit [54] (21 thư mục đặc tả đã có plan và tasks); 8 hồ sơ quyết định
  kiến trúc ADR-0001…0008; CI chạy ruff, pyright, pytest, phát lại S1, kiểm giấy phép và quét bí mật bằng gitleaks [52];
  commit nhỏ, không gộp lịch sử, để lịch sử Git là bằng chứng nguyên gốc.
- Phân vai A–E (mục A.6 của dàn ý), không ghi tên.
- Định nghĩa hoàn thành một tính năng: có schema, có kiểm thử, có ca đánh giá nếu dùng LLM, có ghi nhật ký nếu ra quyết
  định, chạy OFFLINE, đã khai báo AI.

**`## 4.3 Các chức năng đã cài đặt`** · dẫn 50 chữ · TC 3.2 (chính), 5.1 · H/B: Hình 4.1–4.8

- Câu dẫn nêu ảnh chụp từ bản chạy ngày 10/12/2026 với kịch bản S1 và câu về tên tạm ở đầu trang (mục A.1).

**`### 4.3.1 Cổng người dân và tiếp nhận`** · 150 chữ · H/B: **Hình 4.1**

- Người dân gửi tin không dấu, dùng tên xã cũ; nhận mã theo dõi; số điện thoại tách ngay. Nhắc Hình 4.1.

**`### 4.3.2 Bàn trực xã`** · 330 chữ · H/B: **Hình 4.2**, **Hình 4.3**, **Hình 4.4**, **Hình 4.5**

- Hình 4.2: tổng quan ba vùng, cụm sự vụ trên bản đồ. Hình 4.3: tin dùng tên xã cũ được đổi sang xã mới; hai luật tính
  mạng kích hoạt; phân rã U = 78,5; C = 0,35; A = 0,3; nhãn `rules`. Hình 4.4: bảng bằng chứng của sự vụ đã gộp; vùng
  ngập minh họa có nhãn và không cộng vào C. Hình 4.5: tin ngoài địa bàn chuyển "chờ người duyệt".

**`### 4.3.3 Điều động và phê duyệt`** · 200 chữ · H/B: **Hình 4.6**, **Hình 4.7**

- Hình 4.6: phương án đề xuất với giải thích cách tính ETA và thứ tự điểm của đội. Hình 4.7: cán bộ trực xã bấm duyệt
  thì bị POL-004 chặn, giao diện hiện nguyên mã luật; chỉ người chỉ huy duyệt được.

**`### 4.3.4 Nhật ký, báo cáo và diễn tập`** · 120 chữ · H/B: **Hình 4.8**

- Hình 4.8: kiểm tra chuỗi băm báo hợp lệ. Nói ảnh chụp trong một phiên trình diễn nên số mục khác số đo ở Bảng 4.3.
  Nhắc thêm (không hình): xuất CAP 1.2 chỉ người chỉ huy, ghi `REPORT:XUAT_CAP` kèm SHA-256 của tệp; màn diễn tập phát
  lại S1 và đặt lại dữ liệu theo POL-011.

**`## 4.4 Kiểm thử và đánh giá`** · dẫn 50 chữ · TC 2.1, 3.2, 5.2

- Viết đoạn "Điều kiện đo" ở mục C (một lần, đầy đủ).

**`### 4.4.1 Kiểm thử tự động`** · 250 chữ · H/B: **Bảng 4.2**

- Nhắc Bảng 4.2: 721 ca pytest backend (gồm thanh an toàn trên S1, kiểm thử từng luật chính sách, bộ ca đánh giá dùng
  chung), ruff và pyright 0 lỗi, 142 ca web, 2 ca Playwright đầu–cuối, build thành công. Mọi ca backend chạy dưới chốt
  chặn mạng: ca nào mở kết nối ra ngoài thì thất bại.
- promptfoo [53] dùng chung bộ ca với pytest; bộ ca tăng từ 21 lên 71 sau đợt thử đối kháng.

**`### 4.4.2 Phát lại kịch bản S1`** · 450 chữ · TC 2.1 (chính), 5.2 · H/B: **Bảng 4.3**

- Nhắc Bảng 4.3 (chỉ số, giá trị, mẫu số, ghi chú). Văn xuôi đọc kết quả: không bỏ sót P1 (22/22 tin, 14/14 sự vụ);
  precision P1 0,55 theo tin vì sàn P1 chủ ý xếp thừa; độ đúng mức chung 0,519 là thấp, chủ yếu do phân biệt P2/P3 và
  tin chuyển "chờ người duyệt"; gộp trùng precision 0,958 nhưng recall 0,59 do thiết kế thà để hai thẻ còn hơn gộp nhầm;
  độ đúng xã 0,955.
- Đoạn giới hạn (bắt buộc): S1 do nhóm tự sinh và tự gán nhãn, chưa rà soát độc lập; nhóm đã chỉnh quy tắc khi nhìn S1;
  vì vậy đây là số trong mẫu, chỉ cho biết quy tắc nhất quán với ý định thiết kế, không cho biết độ chính xác trên tin
  thật. Kế hoạch: tập giữ riêng S2 trên 300 tin, hai người gán nhãn độc lập, đóng băng trước mọi lần chỉnh quy tắc [Mục
  tiêu].
- Lượt chạy điều động: phương án 1 có 23 lệnh đều P1; 8 sự vụ chưa có đội (7 P2, 1 P1) và hệ thống báo cảnh báo thay vì
  tự xử lý.

**`### 4.4.3 Thử nghiệm đối kháng nội bộ`** · 250 chữ

- 139 tin thử (104 tin đơn, 35 bước trong các chuỗi tin) nhắm vào ca khó: tin đã an toàn nhưng còn người kẹt, kêu cứu
  không nêu nguy hiểm, tin chia sẻ lại, sai chính tả, thêm tên xã vào lời kêu cứu. Lần chạy đầu: 17/79 tin có mức kỳ
  vọng bị xếp khác, 5 lỗi gộp. Phát hiện 14 vấn đề (9 về an toàn, 1 gây khó xử, 4 nhỏ), đã sửa cả 14, bổ sung thành ca
  hồi quy.
- Nói rõ: đây là kiểm thử hồi quy do chính nhóm soạn, không phải số đo độ chính xác.

**`### 4.4.4 Kiểm toán chế độ OFFLINE`** · 200 chữ

- Cách đo: móc kiểm toán của Python (PEP 578) ghi mọi lần mở socket trong khi chạy 698 yêu cầu HTTP: 0 kết nối ngoài
  loopback; 106 lần thăm dò TCP, 0 ra ngoài; trình duyệt 0/522 và 0/533 yêu cầu ra ngoài ở hai lượt. Đối chứng dương:
  yêu cầu tới `geocode.arcgis.com` bị chặn và ghi nhận, chứng tỏ móc hoạt động. Bộ mã địa lý trực tuyến bị tắt ở mọi
  chế độ.
- Chưa làm thử rút dây mạng thật; dự kiến tối 11/12/2026 (người dựng cập nhật nếu đã làm).

**`## 4.5 Kịch bản trình diễn`** · 200 chữ · TC 5.1 · Nguồn: `HUIT-demo/docs/HUIT-SSIIC-2026/08-runbook-demo.md` · H/B: **Bảng 4.4**

- Nhắc Bảng 4.4: kịch bản khoảng hai phút theo runbook (đặt lại dữ liệu diễn tập → phát lại S1 → tin không dấu tên xã
  cũ → sự vụ P1 có lý do → tin ngoài địa bàn chờ người → đề xuất điều động → cán bộ trực bị chặn, người chỉ huy duyệt →
  kiểm tra chuỗi băm → xuất CAP). Mỗi dòng ghi điều chứng minh và tiêu chí liên quan.
- Phương án dự phòng: video `demo-du-phong-12-12.webm` dài 2 phút 07 giây chạy không cần mạng.

**`## 4.6 Tính nguyên gốc, khai báo sử dụng AI và giấy phép`** · 220 chữ · TC 5.2, 2.2 · Nguồn [25], `docs/KHAI-BAO-SU-DUNG-AI.md`, `tools/check_licenses.py`

- Mã do nhóm viết với sự hỗ trợ của công cụ AI; mỗi lần dùng AI đáng kể được ghi vào tệp khai báo (ngày, công cụ, phạm
  vi, người duyệt, cách kiểm). Không dùng lại mã của dự án truyền cảm hứng (đã nêu ở 1.3.3, không nhắc lại tên).
- Giấy phép: 64 gói Python được kiểm, 0 gói bị cấm, 2 gói MPL; không dùng Ushahidi (AGPL) [25], không dùng các mô hình,
  thư viện có giấy phép AGPL hay phi thương mại; dữ liệu nghiên cứu có điều khoản phi thương mại chỉ dùng trong `eval/`.
- Dữ liệu: S1 là dữ liệu tổng hợp, số điện thoại dạng 0900000xxx; không có dữ liệu cá nhân thật trong kho mã.

### E.6 Tệp `06-ket-luan.md` (1.600 chữ)

**`# KẾT LUẬN`**

**`## 1. Kết quả đạt được`** · 300 chữ · TC 2.2, 3.2, 5.1

- Đoạn tổng hợp: đã cài đặt một bàn trực xã chạy OFFLINE trên một máy, đi trọn chuỗi từ tin đến lệnh điều động có người
  duyệt và nhật ký kiểm chứng được; sáu màn hình; ba đồ thị điều phối; bảy luật chính sách; 16 trạng thái, bảy bất biến.
- Đoạn đóng góp: sàn P1 tất định cùng từ chối tự quyết; gộp trùng giải thích được; giải địa danh cũ–mới; cổng luật chính
  sách và nhật ký chuỗi băm; kiểm toán ngoại tuyến có đối chứng dương. Không tính từ khen.

**`## 2. Đánh giá kết quả`** · 280 chữ · TC 1.2, 3.2 · H/B: **Bảng 5.1**

- Nhắc Bảng 5.1: M1–M6, kết quả, mức đạt ("Đạt", "Đạt trong mẫu", "Một phần", "Chưa"). Gợi ý: M1 Đạt (kênh web và phát
  lại; Zalo, SMS chưa); M2 Đạt trong mẫu (recall P1 1,0; precision gộp 0,958 ≥ 0,95 nhưng recall gộp 0,59); M3 Đạt; M4
  Đạt (0 vi phạm trên S1, chuỗi hợp lệ); M5 Đạt theo kiểm toán, chưa thử rút dây; M6 Một phần (số trong mẫu đã công
  bố; S2 chưa làm).
- Đoạn nhắc lại điều kiện đo ở mục C bằng một câu.

**`## 3. Hạn chế`** · 340 chữ · TC 5.2 (chính), 4.2 · Nguồn: `web/README.md` mục "Khoảng trống đã biết"

- Viết thành đoạn, nhóm theo ba loại:
  - Đánh giá: số đo trong mẫu trên dữ liệu tổng hợp; chưa có tập giữ riêng; độ đúng mức chung 0,519; chưa đo LLM; chưa
    đo tải; chưa phỏng vấn người dùng.
  - Chức năng: danh tính chỉ là demo, chưa đăng nhập; kho trong bộ nhớ; ETA đường chim bay × 1,4, chưa tránh ngập; hiện
    trường mô phỏng; phản hồi người dân chưa gửi qua kênh thật; chưa sửa từng lệnh điều động; chưa hiện tin gốc đã che
    PII trong bảng bằng chứng; chưa có công tắc chế độ; khung "trong địa bàn" là khung bao huyện cũ.
  - An toàn và giải trình: cắt đuôi nhật ký chưa phát hiện được cho tới khi neo đầu chuỗi ra ngoài; chưa có lệnh leo
    thang TRIAGED → ESCALATED; chưa thử rút dây mạng thật (nếu chưa làm).

**`## 4. Hướng phát triển`** · dẫn 30 chữ

**`### 4.1 Lộ trình đến Chung kết`** · 220 chữ · TC 4.2 (chính) · Nguồn: `HUIT-speckit` nhánh `spec/nhap-cho-tien`, `specs/README.md` mục 5 · H/B: **Bảng 5.2**

- Nhắc Bảng 5.2: bốn tuần 13/12/2026–07/01/2027, mỗi tuần một mục tiêu và một cổng cuối tuần; Chung kết 08/01/2027.
- Nói rõ: sức người khoảng 520–780 giờ so với khoảng 961,5 giờ việc đã lập, nên nhóm đã xếp sẵn thứ tự cắt (đầu vào hình
  ảnh, tuyến tránh ngập, giọng nói…) [Mục tiêu]. Không nêu tên người.

**`### 4.2 Thí điểm có kiểm soát`** · 150 chữ · TC 4.1, 4.2

- GĐ2: chạy bóng song song với quy trình thật tại một hoặc vài xã, hệ thống chỉ đề xuất, không ai làm theo; đo thời gian
  đến người chịu trách nhiệm và tỷ lệ xếp thiếu P1 [Mục tiêu]. GĐ3: dùng có người duyệt. Điều kiện dừng: xếp thiếu P1
  vượt 5% hoặc có vi phạm chính sách [Mục tiêu]. Cần cơ quan đồng ý, DPIA, đào tạo cán bộ.

**`### 4.3 Mô hình triển khai, người dùng và chi phí`** · 190 chữ · TC 4.1 (chính) · Nguồn [55]–[59], đề án mục 10 · H/B: **Bảng 5.3**

- Người dùng: Ban Chỉ huy PTDS cấp xã (3.321 xã [7]), cấp tỉnh; người chi trả tiềm năng (giả định của nhóm, chưa kiểm
  chứng): ngân sách tỉnh, nhiệm vụ khoa học và công nghệ. Nhóm chưa có khách hàng.
- Nhắc Bảng 5.3: chi phí AI mỗi yêu cầu khoảng 160 đồng với cấu hình lai [Mục tiêu] (đơn giá [55, 56], tỷ giá giả định
  26.000 đồng/USD); SMS 650–900 đồng một tin [57]; Zalo OA [58]; một năm thí điểm cho một tỉnh 80–140 triệu đồng [Mục
  tiêu], chưa gồm nhân sự và thiết bị. Đối chiếu: TP. Hồ Chí Minh dự kiến chi gần 664 tỷ đồng cho phòng, chống thiên tai
  năm 2026 [59], phần mềm chỉ là phần nhỏ.

**`### 4.4 Pháp lý và đạo đức`** · 90 chữ · TC 4.1 · Nguồn [37]–[39], [51], [60]

- Trước thí điểm: DPIA theo Luật 91 và NĐ 356 [37, 38]; tự phân loại rủi ro theo Luật AI [39] và văn bản hướng dẫn (theo
  [60], cần xác minh trên văn bản gốc); lưu trữ trong nước [51]. Gói minh bạch (thẻ mô hình, mô tả dữ liệu) là F28.

### E.7 Tệp `07-tai-lieu-tham-khao.md`

**`# TÀI LIỆU THAM KHẢO`**

- Chép phần "Danh mục" của `references.md`, bỏ dòng tiêu đề nhóm in đậm và ghi chú trong ngoặc vuông cuối dòng, giữ
  dấu † cho tới khi đã đối chiếu tiêu đề. Trước khi nộp: rà mỗi [n] trong `src/` có trong danh mục và ngược lại.

---

## F. Danh mục hình (18)

Quy ước chung cho hình Graphviz: nguồn `.dot` đặt ở `bao-cao/hinh/dot/<tên>.dot`, xuất PNG vào `bao-cao/hinh/<tên>.png`
bằng `dot -Tpng -Gdpi=200` (Graphviz 14.1.3 đã có trên máy). Phông `Times New Roman` (đủ dấu tiếng Việt), cỡ nút 12,
cỡ nhãn cạnh 10. Bảng màu: nền trắng; khối hệ thống xanh dương nhạt `#DCEBFA` viền `#2F5D8A`; bước có người quyết định
cam nhạt `#FDE7C8` viền `#B86E00`; điểm nghẽn hoặc chặn đỏ `#C0392B`; phần thiết kế chưa cài đặt nét đứt xám `#7F7F7F`.
Chiều rộng hình trong báo cáo tối đa 15 cm; chữ trong hình không nhỏ hơn 9 pt sau khi thu. Không chữ tiếng Anh trừ tên
mã, tên trạng thái.

Ảnh chụp: chép từ `D:\Huit_cuocthi02_duanmoi\demo-assets\shots\` sang `bao-cao/hinh/` với tên mới, không sửa nội dung
(được cắt viền trình duyệt). Kiểm lại mỗi ảnh không có số điện thoại ngoài dạng 0900000xxx. Nếu đã chốt tên sản phẩm
trước khi nộp, chụp lại để đầu trang có tên thật.

| Mã | Tệp | Loại | Mục | Đặc tả |
|---|---|---|---|---|
| Hình 1.1 | `hinh/h1-1-quy-trinh-hien-nay.png` | graphviz | 1.2.2 | Sơ đồ làn bơi trái sang phải, 5 làn (cluster): "Người dân, người thân", "Kênh tự phát (điện thoại cán bộ, trang mạng xã hội, nhóm Zalo, bản đồ tình nguyện)", "Cán bộ trực xã", "Người chỉ huy và lực lượng tại chỗ", "Cấp trên". Năm bước đánh số: Gửi tin → Ghi chép thủ công (sổ, bảng tính, nhóm chat) → Gọi lại xác minh (khi gọi được) → Điều lực lượng qua điện thoại → Tổng hợp báo cáo. Bốn ghi chú đỏ dạng nút `note`: "Một hộ được báo nhiều lần", "Thiếu vị trí, tên xã cũ", "Tin cũ đã an toàn vẫn đăng lại", "Không biết ai đã nhận; quyết định không được ghi". Dòng chú dưới: "Dựng lại từ báo chí [3, 6, 15, 16]". |
| Hình 2.1 | `hinh/h2-1-use-case.png` | graphviz | 2.2 | Sơ đồ ca sử dụng: tác nhân hình người (shape `plaintext` kèm nhãn) bên trái: Người dân; Cán bộ trực xã; Người chỉ huy (mũi tên tổng quát hóa tới Cán bộ trực xã); bên phải: Đội trưởng đội cứu hộ, Người điều khiển diễn tập, Cấp trên (hệ thống ngoài). Khung hệ thống `{{TEN_SAN_PHAM}}` chứa 14 hình elip UC01–UC14 với tên ngắn như dàn ý 2.2; elip "Kiểm tra chính sách" nối «include» từ UC05, UC08, UC11, UC13; UC14 nét đứt xám. Không quá 30 cạnh; nhóm UC theo cụm: Người dân (UC01, UC02, UC14), Bàn trực (UC03–UC07, UC10), Chỉ huy (UC08, UC11), Hiện trường (UC09), Diễn tập (UC12, UC13). |
| Hình 2.2 | `hinh/h2-2-quy-trinh-de-xuat.png` | graphviz | 2.5 | Làn bơi trên xuống, 6 làn: Người dân; Hệ thống {{TEN_SAN_PHAM}}; Cán bộ trực xã; Người chỉ huy; Đội cứu hộ; Cấp trên. Luồng: Gửi tin → Nhận, tách số điện thoại, cấp mã → Chuẩn hóa, trích xuất → Giải địa danh → Gộp trùng → Xếp mức (hình thoi: "Luật tính mạng?" có → P1; "Bất định?" có → Chờ người duyệt; không → tính U) → [điểm dừng 1, cam] Duyệt, sửa, gọi lại → Đề xuất phương án (VROOM) → hình thoi "Có lệnh?" không → Lưu KHONG_CO_LENH → [điểm dừng 2, cam] Duyệt từng lệnh → Thẻ nhiệm vụ → Báo trạng thái → Phản hồi theo mẫu tới người dân; Báo cáo nhanh, CAP 1.2 tới cấp trên. Ký hiệu cuốn sổ nhỏ "ghi nhật ký" cạnh mọi bước có quyết định. |
| Hình 2.3 | `hinh/h2-3-may-trang-thai.png` | graphviz | 2.6 | Máy trạng thái, `rankdir=LR`, 16 nút hình chữ nhật bo góc đúng tên mã: RECEIVED, NORMALISED, NEED_INFO, CLUSTERED, UNCONFIRMED, CONFIRMED, TRIAGED, REVIEW, PROPOSED, ASSIGNED, EN_ROUTE, BLOCKED, ESCALATED, STALE, REJECTED, RESOLVED; dưới mỗi tên một dòng tiếng Việt ngắn (ví dụ "đã giao"). Vẽ đúng 26 cạnh theo bảng `ALLOWED` trong `backend/src/cuunan/domain/state_machine.py` (người vẽ sinh cạnh bằng script đọc bảng, không chép tay). Cạnh chỉ người được làm: xanh đậm `#1F4E79`, nét dày 2; cạnh vào ESCALATED từ TRIAGED nét đứt kèm nhãn "chưa có lệnh API ở GĐ0". Nhãn bất biến I1–I7 dạng chú thích nhỏ cạnh cạnh liên quan (I1 vào ASSIGNED, I2 vào CONFIRMED, I5 vào STALE, I6 vào REJECTED). Gom cụm: tiếp nhận, kiểm chứng, quyết định, hiện trường, kết thúc. |
| Hình 2.4 | `hinh/h2-4-duong-ong-xu-ly.png` | graphviz | 2.8 | Đường ống ngang chia sáu băng dọc nhãn L0 "Trích xuất có kiểu", L1 "Quy tắc tất định", L2 "Bộ giải", L3 "Luật chính sách", L4 "Người duyệt", L5 "Nhật ký chuỗi băm". Các khối: Chuẩn hóa và tách PII, Trích xuất (quy tắc; LLM tùy chọn nét đứt, đi qua "Schema + kiểm tra ngữ nghĩa") ở L0; Giải địa danh, Gộp trùng, Sàn P1 và U, Từ chối tự quyết ở L1; VROOM theo tầng ở L2; Cổng chính sách ở L3; hai khối cam `interrupt()` "Duyệt sự vụ" và "Duyệt lệnh" ở L4; L5 là một thanh dài dưới cùng nhận mũi tên từ mọi khối. Ghi chú: "LLM không xếp mức, không phân công". |
| Hình 3.1 | `hinh/h3-1-kien-truc-tong-the.png` | graphviz | 3.1.1 | Sơ đồ khối nhiều cụm: "Kênh vào" (Cổng web; Trình phát lại kịch bản; Zalo, SMS, tổng đài nét đứt), "Trình duyệt" (Bàn trực Next.js + MapLibre; Cổng người dân), "Backend `cuunan`" (FastAPI + SSE; Máy trạng thái + đồ thị LangGraph; các bước nlp, extraction, geo, fusion, triage, dispatch; Cổng chính sách; Nhật ký), "Lưu trữ" (Kho trong bộ nhớ GĐ0; Kho PII riêng; Tệp nhật ký JSONL; Postgres + PostGIS + pgvector nét đứt "thí điểm"), "Mô hình" (Ollama cục bộ, nét đứt "tùy chọn"; LLM đám mây nét đứt "chỉ khi ONLINE, sau khi che PII"), "Tệp ra" (Báo cáo nhanh; CAP 1.2 XML). Tài nguyên cục bộ: "Nền bản đồ PMTiles", "Bảng đơn vị hành chính". Mũi tên có nhãn giao thức ngắn (HTTP, SSE). |
| Hình 3.2 | `hinh/h3-2-do-thi-dieu-phoi.png` | graphviz | 3.2 | Ba đồ thị con xếp dọc, nút tròn START/END, nút chữ nhật đúng tên trong `graph/pipelines.py`: (a) Tiếp nhận: START → extract → [dấu dừng `interrupt_after`] → fuse → triage → notify → END, chú thích "trích xuất chạy ngoài khóa kho"; (b) Duyệt: START → ask → [`interrupt()`, cam] → apply → END; (c) Điều động: START → propose → hình thoi "có lệnh?" → có: await_approval [`interrupt()`, cam] → apply → END; không: END. Bên phải một khối "Điểm khôi phục: InMemorySaver (GĐ0) → SQLite/Postgres (GĐ1)" nối nét chấm tới cả ba đồ thị. |
| Hình 3.3 | `hinh/h3-3-erd.png` | graphviz | 3.3.2 | ERD dạng bảng (`shape=plain` với nhãn HTML-like của Graphviz là cho phép, vì là mã nguồn hình, không phải HTML trong báo cáo) cho 17 bảng của `infra/db/schema.sql`: admin_unit, admin_alias, hazard_snapshot, app_user, team, pii.contact, incident, reporter, report, media, evidence, triage_decision, dispatch_plan, assignment, status_update, notification, audit_log. Mỗi bảng chỉ ghi khóa chính, khóa ngoại và 2–3 cột then chốt (ví dụ report.embedding vector(1024), incident.priority, audit_log.prev_hash, audit_log.hash). Cụm riêng viền đỏ cho schema `pii`. `audit_log` đặt riêng, không cạnh khóa ngoại, chú thích "không FK, trigger cấm sửa, xóa". Người vẽ đọc tên cột thật từ tệp SQL. |
| Hình 3.4 | `hinh/h3-4-cong-chinh-sach.png` | graphviz | 3.5 | Luồng trái sang phải: "Hành động đề xuất (tác nhân, vai trò, loại, đối tượng, dữ liệu)" → "Bộ máy luật `policy-2026.12.10.2`" chứa danh sách POL-001, 002, 003, 004, 005, 006, 011 → hình thoi kết luận ba nhánh: CHO_PHEP (xanh lá) → "Thực hiện"; HOI_NGUOI (cam) → "Chờ người có thẩm quyền"; CHAN (đỏ) → "Từ chối, trả 403 kèm mã luật". Cả ba nhánh nối xuống "Nhật ký chuỗi băm" vẽ ba ô liên tiếp có `prev_hash` → `hash`. Ghi chú: "CHAN thắng HOI_NGUOI". |
| Hình 3.5 | `hinh/h3-5-mo-hinh-trien-khai.png` | graphviz | 3.9.2 | Ba tầng: "Nút biên cấp xã" (máy mini hoặc laptop, bộ lưu điện, router 4G, vệ tinh tùy chọn; chạy bàn trực, mô hình cục bộ, bản đồ cục bộ) × 2 xã minh họa; "Máy chủ cấp tỉnh trong nước" (dịch vụ phần mềm phân vùng theo tỉnh, CSDL, đồng bộ); "Kết nối ngoài" (112/113, Ban Chỉ huy PTDS tỉnh, kênh Zalo và SMS) nét đứt. Bên phải ba ô chế độ ONLINE, DEGRADED, OFFLINE với một dòng mô tả mỗi chế độ; cạnh nút biên–tỉnh có nhãn "đồng bộ khi có mạng". |
| Hình 4.1 | `hinh/h4-1-cong-nguoi-dan.png` | screenshot | 4.3.1 | Nguồn `09-cong-nguoi-dan-tin-ten-xa-cu-khong-dau.png` (dọc 420 × 860): cổng người dân, tin không dấu dùng tên xã cũ. Chèn rộng khoảng 6 cm, căn giữa. Chú thích: "Cổng người dân: tin không dấu dùng tên xã cũ". Nếu cần thêm mã theo dõi, có thể ghép bên phải ảnh `10-cong-nguoi-dan-ma-theo-doi.png` thành một hình hai cột (người dựng quyết). |
| Hình 4.2 | `hinh/h4-2-ban-truc-tong-quan.png` | screenshot | 4.3.2 | Nguồn `03-ban-truc-cum-su-vu-chu-giai-mo.png`: bàn trực ba vùng, cụm sự vụ trên bản đồ, chú giải mở. Rộng 15 cm. |
| Hình 4.3 | `hinh/h4-3-su-vu-ten-xa-cu-luat-tinh-mang.png` | screenshot | 4.3.2 | Nguồn `11-ban-truc-tin-ten-xa-cu-da-doi-ten-moi.png`: tên xã cũ đã đổi sang xã mới; luật `R_TINH_MANG_MAC_KET_NUOC_LEN`, `R_TINH_MANG_TRE_SO_SINH_NUOC`; phân rã U = 78,5; C = 0,35; A = 0,3; nhãn `rules`. Nếu ảnh không đọc rõ mã luật ở 15 cm thì thay bằng `06-su-vu-p1-luat-tinh-mang-nhan-rules.png` và sửa văn bản 4.3.2 theo nội dung ảnh. |
| Hình 4.4 | `hinh/h4-4-bang-bang-chung.png` | screenshot | 4.3.2 | Nguồn `07-su-vu-p1-bang-chung-tin-da-gop.png`: bảng bằng chứng của sự vụ đã gộp nhiều tin; vùng ngập minh họa có nhãn và không cộng vào C. |
| Hình 4.5 | `hinh/h4-5-tin-ngoai-dia-ban.png` | screenshot | 4.3.2 | Nguồn `13-ban-truc-tin-ngoai-dia-ban-cho-nguoi-duyet.png`: tin ngoài địa bàn chuyển "chờ người duyệt" (đã có bản sao trong `HUIT-hoso/docs/HUIT-SSIIC-2026/hinh/`). |
| Hình 4.6 | `hinh/h4-6-phuong-an-dieu-dong.png` | screenshot | 4.3.3 | Nguồn `14-dieu-dong-phuong-an-de-xuat-giai-thich-eta.png`: phương án đề xuất, dòng giải thích cách tính ETA, "điểm 2/3 của đội". |
| Hình 4.7 | `hinh/h4-7-pol-004-chan.png` | screenshot | 4.3.3 | Nguồn `15-dieu-dong-pol-004-chan-can-bo-truc-xa.png`: cán bộ trực xã bấm duyệt, backend trả 403 với mã POL-004, giao diện hiện nguyên lời. |
| Hình 4.8 | `hinh/h4-8-kiem-tra-chuoi-bam.png` | screenshot | 4.3.4 | Nguồn `23-bao-cao-kiem-tra-chuoi-bam-hop-le.png`: kiểm tra chuỗi băm hợp lệ. Ảnh từ một phiên trình diễn (số mục khác 568 của Bảng 4.3); chú thích không ghi số mục. |

Ảnh dự phòng (không đánh số, chỉ dùng khi thay): `05-…hoang-sa-truong-sa.png` (khung bản đồ khóa), `16-dieu-dong-da-phe-duyet.png`,
`17-dieu-dong-phuong-an-khong-co-lenh-dau-trang.png`, `19-hien-truong-nhiem-vu-duoc-giao.png`, `22-bao-cao-tai-cap-1-2.png`,
`02-dien-tap-dang-phat-s1.png`.

---

## G. Danh mục bảng (22)

| Mã | Mục | Tên bảng (dùng làm chú thích) | Cột | Số dòng |
|---|---|---|---|---|
| Bảng 0.1 | Mở đầu 4 | Ánh xạ tiêu chí chấm Vòng Loại sang các mục của báo cáo | Tiêu chí, Nội dung được chấm, Mục chính, Mục bổ trợ | 10 (chép từ `criteria-map.md`) |
| Bảng 1.1 | 1.2.3 | Năm kiểu thất bại trong xử lý tin cầu cứu và yêu cầu rút ra | Kiểu thất bại, Biểu hiện, Dẫn chứng, Yêu cầu với hệ thống | 5 |
| Bảng 1.2 | 1.5 | So sánh các giải pháp liên quan | Giải pháp, Nhận tin, Gộp trùng và kiểm chứng, Xếp ưu tiên có lý do, Điều động có người duyệt, Nhật ký và chạy ngoại tuyến | 7: tổng đài 112, 113 [11, 12, 18]; bản đồ SOS Zalo [19]; nền tảng tình nguyện [6, 15]; PetaBencana, SOCDA [21, 22]; Spectee [20]; trợ lý AI tổng đài 911 [23, 24]; {{TEN_SAN_PHAM}} (không đưa dự án [27] vào bảng để giữ đúng một lần nhắc) |
| Bảng 2.1 | 2.1 | Tác nhân và vai trò trong hệ thống | Tác nhân, Mã vai trò, Trách nhiệm, Quyền đặc thù | 7 |
| Bảng 2.2 | 2.2 | Danh sách ca sử dụng | Mã, Tên ca sử dụng, Tác nhân, Trạng thái ở GĐ0 | 14 |
| Bảng 2.3 | 2.3 | Yêu cầu chức năng | Mã, Yêu cầu, Tính năng, Trạng thái ở GĐ0 | 14: CN01 nhận tin web và phát lại, cấp mã (F05, F16, F04); CN02 tách PII và chuẩn hóa tiếng Việt (F05, F06); CN03 trích xuất có kiểu (F07); CN04 giải địa danh cũ–mới (F08); CN05 gộp trùng (F09); CN06 sổ bằng chứng, điểm tin cậy, gọi lại (F10, Một phần); CN07 xếp ưu tiên, sàn P1, từ chối (F11); CN08 duyệt, sửa, đổi mức, bác bỏ (F13); CN09 đề xuất và duyệt điều động (F14); CN10 theo dõi hiện trường (F15, Mô phỏng); CN11 phản hồi người dân theo mẫu (F16, Một phần); CN12 báo cáo nhanh, CAP 1.2 (F17); CN13 luật chính sách và nhật ký chuỗi băm (F18, F02); CN14 phát lại và đặt lại diễn tập (F04) |
| Bảng 2.4 | 2.4 | Yêu cầu phi chức năng | Mã, Nhóm, Yêu cầu, Cách kiểm chứng | 10: PCN01 an toàn quyết định; PCN02 giám sát của con người; PCN03 bảo vệ dữ liệu cá nhân; PCN04 phân quyền theo vai trò; PCN05 truy vết và giải trình; PCN06 hoạt động ngoại tuyến; PCN07 ổn định khi đầu ra LLM lỗi; PCN08 hiệu năng [Mục tiêu]; PCN09 khả dụng giao diện; PCN10 giấy phép và bảo trì |
| Bảng 2.5 | 2.7 | Bất biến của máy trạng thái sự vụ | Mã, Nội dung, Nơi thực thi, Kiểm thử | 7 (I1–I7) |
| Bảng 2.6 | 2.8 | Sáu khả năng "thông minh" và thành phần đáp ứng | Khả năng, Thành phần, Cách làm, Mức độ ở GĐ0 | 6: tự động hóa (tiếp nhận, chuẩn hóa, trích xuất, gộp, mã theo dõi); phân tích (sổ bằng chứng, điểm C, phát hiện mâu thuẫn và tin chia sẻ lại); dự đoán (tiêu chí R theo xu hướng nước, cờ STALE; lớp nguy cơ theo xã là kế hoạch); đề xuất (phương án điều động kèm lý do); tối ưu hóa (VROOM theo tầng P1 rồi P2); hỗ trợ ra quyết định (điểm dừng chờ người, giải thích, luật chính sách, nhật ký) |
| Bảng 2.7 | 2.8.4 | Các tiêu chí của điểm khẩn cấp U | Ký hiệu, Tiêu chí, Trọng số, Cách tính ở GĐ0 | 6: L 0,30 (1,0 mắc kẹt, cấp cứu y tế, sạt lở; 0,8 nước đang lên; 0,5 có nước nhưng không lên; 0,2 chỉ thiếu nhu yếu phẩm; 0,3 khác); V 0,20 (1,0 trẻ sơ sinh, nằm liệt, thai phụ; 0,8 người già, khuyết tật, bệnh nền; 0,7 trẻ em; 0 không có); W 0,15 (phút chờ / 360, tối đa 1); R 0,15 (nước đang lên 1,0; đứng 0,4; đang rút 0,1; không rõ 0,5); N 0,10 (ln(1 + n) / ln 51, tối đa 1; không rõ 0,3); I 0,10 (mắc kẹt 1,0; nước đang lên 0,6; khác 0,2) |
| Bảng 3.1 | 3.1.2 | Lựa chọn công nghệ | Lớp, Công nghệ (phiên bản), Giấy phép, Lý do chọn, Phương án đã loại | 9: điều phối (LangGraph 1.3, MIT); schema (Pydantic v2); backend (Python 3.12, FastAPI); định tuyến (VROOM qua pyvroom, BSD-2; loại OpenRouteService vì GPL-3.0); địa danh (vietnamadminunits, MIT); giao diện (Next.js, React, shadcn/ui); bản đồ (MapLibre GL, BSD-3; PMTiles; loại bản đồ trực tuyến trả phí vì cần ngoại tuyến); LLM cục bộ (Ollama, gemma4:e4b); CSDL thí điểm (PostgreSQL + PostGIS + pgvector; PostGIS GPL-2.0 chạy như dịch vụ riêng). Phiên bản đối chiếu `docs/KHAI-BAO-SU-DUNG-AI.md` |
| Bảng 3.2 | 3.4 | Nhóm điểm cuối của giao diện lập trình | Nhóm, Điểm cuối chính, Vai trò được gọi, Ghi chú | 9: hệ thống (`/health`, `/api/meta`, `/api/reference/flood-zones`); tiếp nhận (`POST /api/messages`, `GET /api/tickets/{code}`); sự vụ (`/api/incidents`, `…/{id}/review`, `/priority`, `/callback`, `/location`, `/api/reviews`); đội (`/api/teams`, `/api/teams/{team_id}/status`); điều động (`/api/dispatch/propose`, `/plans`, `/{plan_id}/decision`); nhật ký (`/api/ledger`, `/api/ledger/verify`); hộp thư đi (`/api/outbox`); báo cáo (`/api/reports/sitrep`, `/api/reports/cap`); diễn tập và sự kiện (`/api/replay`, `/start`, `/stop`, `/api/demo/reset`, `/api/events` SSE) |
| Bảng 3.3 | 3.5 | Các luật chính sách dạng mã | Mã, Nội dung, Kết luận khi vi phạm, Mã nhật ký hoặc ví dụ | 7: POL-001 chỉ người có vai trò và lý do mới hạ P1; POL-002 tin gửi người dân dùng mẫu duyệt sẵn kèm dòng "tin tự động"; POL-003 không gửi số điện thoại, email chưa che tới LLM đám mây; POL-004 chỉ người chỉ huy giao việc, chỉ với phương án đã duyệt; POL-005 không tự động bác bỏ; POL-006 báo cáo ra ngoài và xuất CAP chỉ người chỉ huy, ghi `REPORT:XUAT_CAP` kèm SHA-256; POL-011 đặt lại dữ liệu chỉ ở chế độ diễn tập, bởi người chỉ huy hoặc quản trị, ghi `DEMO_RESET`, lưu chuỗi cũ và mở chuỗi mới. Đối chiếu nguyên văn `docs/POLICY.md` |
| Bảng 3.4 | 3.7 | Các màn hình của bàn trực | Màn hình, Đường dẫn, Vai trò dùng, Chức năng chính, Hình | 6 |
| Bảng 3.5 | 3.8.3 | Mô hình mối đe dọa và biện pháp | Mối đe dọa, Biện pháp, Cách kiểm chứng | 8 (như dàn ý 3.8.3) |
| Bảng 4.1 | 4.1 | Môi trường cài đặt | Thành phần, Công cụ và phiên bản, Vai trò | 8–10 |
| Bảng 4.2 | 4.4.1 | Kết quả kiểm thử tự động | Bộ kiểm thử, Số ca, Kết quả, Phạm vi | 6: pytest backend 721; ruff, pyright 0 lỗi; web đơn vị 142; Playwright 2; build web; bộ ca đánh giá 71 |
| Bảng 4.3 | 4.4.2 | Kết quả phát lại kịch bản S1 (trong mẫu) | Chỉ số, Giá trị, Tử số / mẫu số, Ghi chú | 12: lấy đúng từ mục C, dòng điều kiện đo đặt ngay trước bảng |
| Bảng 4.4 | 4.5 | Kịch bản trình diễn | Bước, Thao tác, Điều chứng minh, Tiêu chí | 8–9, theo `08-runbook-demo.md` |
| Bảng 5.1 | Kết luận 2 | Kết quả so với mục tiêu đề tài | Mục tiêu, Kết quả, Mức đạt | 6 (M1–M6) |
| Bảng 5.2 | Kết luận 4.1 | Lộ trình đến Chung kết | Tuần, Mục tiêu, Việc chính, Cổng cuối tuần | 4: 13–19/12 gộp nhánh, ổn định, chốt đặc tả còn lại (cổng: CI xanh, mọi đặc tả có tasks, sinh xong S2); 20–26/12 dữ liệu giữ riêng và đo (cổng: S2 đóng băng, có hệ số đồng thuận kappa); 27/12–02/01 đường chuẩn và mở rộng (cổng: số đo trên tập giữ riêng chạy đầu–cuối); 03–07/01 đóng băng số đo và diễn tập ba lượt rút mạng (cổng: slide chỉ có số từ tập đóng băng) [Mục tiêu]. Không ghi tên người |
| Bảng 5.3 | Kết luận 4.3 | Mô hình triển khai và chi phí ước tính [Mục tiêu] | Hạng mục, Thiết kế hoặc ước tính, Nguồn | 6: hình thức (dịch vụ phần mềm phân vùng tỉnh; cài tại tỉnh khi có yêu cầu); nút biên xã; chi phí AI mỗi yêu cầu (khoảng 160 đồng, cấu hình lai) [55, 56]; SMS (650–900 đồng một tin) [57]; Zalo OA [58]; một năm thí điểm một tỉnh (80–140 triệu đồng, chưa gồm nhân sự, thiết bị) |
