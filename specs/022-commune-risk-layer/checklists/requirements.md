# Danh sách kiểm chất lượng đặc tả (Checklist): F22 — Lớp dự báo nguy cơ theo xã

**Mục đích (Purpose)**: kiểm spec đủ, rõ, đo được và nhất quán trước khi lập plan và tasks
**Ngày tạo (Created)**: 2026-12-10
**Tính năng (Feature)**: [spec.md](../spec.md)

**Người sở hữu (Review Ownership)**: chủ spec F22 (theo #2) rà, Vai A duyệt. Chỉ đánh `[x]` khi người duyệt xác nhận.
**Ý nghĩa ô đánh dấu (Marker Semantics)**: `[x]` nghĩa là yêu cầu đã được rà và đạt chất lượng; KHÔNG có nghĩa là mã đã làm xong.

Mọi ô để trống chờ người duyệt. Dưới mỗi mục là ghi chú tự rà của người viết bản nháp (10/12/2026).

## Chất lượng nội dung

- [ ] CHK001 Spec không nêu tên công nghệ, khung phần mềm hay đường dẫn mã ngoài mục "Hiện trạng"?
  - Tự rà: đạt; bộ kiểm `--strict` không báo S-TECH. Tên nguồn dữ liệu cụ thể và nhánh tích hợp địa chỉ trực tuyến chỉ nằm
    ở plan.md và research.md.
- [ ] CHK002 Spec tập trung vào giá trị cho người chỉ huy và cán bộ trực, đọc được bởi người không làm kỹ thuật?
  - Tự rà: đạt; mỗi story có "Vì sao ưu tiên này" nói bằng rủi ro nghiệp vụ (đọc nhầm minh họa thành dự báo, P2 vượt P1,
    tưởng hệ thống tự hành động).
- [ ] CHK003 Đủ mọi mục bắt buộc của mẫu dự án (16 mục cấp 2)?
  - Tự rà: đạt; bộ kiểm không báo thiếu mục.

## Đầy đủ yêu cầu

- [ ] CHK004 Không còn điểm đánh dấu cần làm rõ; ba câu hỏi đã trả lời ở "Phiên 2026-12-10"?
  - Tự rà: đạt; ba câu: điểm xã vào R thế nào (max, chỉ nâng); điểm vượt 1 (cắt ở 1, giữ thô); lớp GĐ0 gồm gì và có vào
    demo không (minh họa, không ảnh hưởng xếp mức, cắt được).
- [ ] CHK005 Ba tiêu chí của F22 ở `docs/FEATURES.md` mục 3 có mặt nguyên văn với mã AC-F22-01…03?
  - Tự rà: đạt; chép nguyên văn, đặt đúng số thứ tự trong danh sách của story.
- [ ] CHK006 Mỗi yêu cầu chức năng FR-001…022 kiểm được và dẫn tới ít nhất một AC?
  - Tự rà: đạt; mỗi FR ghi AC trong ngoặc.
- [ ] CHK007 Tiêu chí thành công đo được, không nêu công nghệ, con số chưa đo có `[Mục tiêu]`?
  - Tự rà: đạt; SC-001…006 đều gắn `[Mục tiêu]`. SC-004 cần bảng R-12 của research.md mới đo được.
- [ ] CHK008 Trường hợp biên có tin không dấu, tên đơn vị hành chính cũ, mất mạng, dữ liệu thiếu, tệp hỏng, đồng hồ lệch?
  - Tự rà: đạt; 16 trường hợp biên, gồm xã chưa rõ, đợt chia sẻ lại hàng loạt, lớp hết hạn, vùng ngập tổng hợp.
- [ ] CHK009 Kịch bản cho các lỗi đã biết chạm F22 (issue #13 mục 5)?
  - Tự rà: đạt; AC-F22-12 (lỗi tự hạ P1 khi xếp lại, F01 sửa) và AC-F22-17 (nhiều P2 vượt một P1, F14 sửa), vì lớp nâng U
    của P2 làm lỗi thứ hai nặng hơn. Vùng ngập tổng hợp tự khẳng định bằng chứng: F22 không dùng làm e, không cộng vào C.
- [ ] CHK010 Phạm vi có ranh giới rõ với F01, F08, F10, F11, F12, F14, F17, F26, F38?
  - Tự rà: đạt; mục "Ngoài phạm vi" và "Phụ thuộc". Cảnh báo và bố trí đội trước theo điểm xã nằm ngoài phạm vi.

## Hiến pháp và cổng CC

- [ ] CHK011 Bảng "Hành động có hậu quả" có vai trò phê duyệt, điểm dừng và mã luật cho mọi hành động (CC-01, CC-05)?
  - Tự rà: đạt; F22 không có hành động có hậu quả; bảng ghi năm hành động dễ bị gắn nhầm và ai làm.
- [ ] CHK012 Mục "Vai trò của LLM" nói rõ LLM không tính điểm, không quyết mức (CC-04)?
  - Tự rà: đạt; F22 không dùng mô hình ngôn ngữ.
- [ ] CHK013 Mọi trường dữ liệu có ghi là dữ liệu cá nhân hay không, nơi lưu, người được xem (CC-08)?
  - Tự rà: đạt; n được ghi là số nghiệp vụ nhạy cảm dù không là dữ liệu cá nhân; phân quyền đọc chờ F26.
- [ ] CHK014 Hành vi ở ONLINE, DEGRADED, OFFLINE được mô tả và kiểm được (CC-07)?
  - Tự rà: đạt; lớp luôn đọc tệp lưu sẵn, nhãn `cached` ở cả ba chế độ (AC-F22-03, AC-F22-23).
- [ ] CHK015 Bất biến AG2, AG3, AG7 (theo danh mục) cùng AG1, AG4, AG8, I3, I7 có kịch bản chứng minh?
  - Tự rà: đạt; bảng "Bất biến liên quan" có 8 dòng.

## Sẵn sàng triển khai

- [ ] CHK016 Mục "Hiện trạng" có trạng thái và bằng chứng cho từng AC, "Đạt" chỉ khi đã đọc kiểm thử khẳng định đúng kịch
  bản?
  - Tự rà: đạt; 0 Đạt, 6 Một phần, 18 Chưa (24 AC; bản phản biện 10/12 thêm AC-F22-24 và sửa dẫn chứng dòng của bộ giải). Đối chiếu bằng đọc mã, chưa chạy bộ kiểm thử (máy thiếu bộ nhớ).
- [ ] CHK017 Khối GĐ0 trong tasks.md vừa sức trước 16:00 11/12 và có thứ tự cắt?
  - Tự rà: đạt theo ước lượng (10,5h chia cho bốn vai), có cổng phạm vi lúc 12:00 ngày 11/12; cần chủ spec và Vai A xác nhận người
    làm, nhất là Vai D đang gánh khối bản đồ của F12.
- [ ] CHK018 Câu hỏi mở cho trưởng nhóm có mặc định để không chặn việc?
  - Tự rà: đạt; bốn câu (lớp minh họa vào demo, danh sách chờ nguồn dự báo lũ, nguồn mức phơi nhiễm, cờ xã im lặng), mỗi câu
    có mặc định trong "Giả định" hoặc research.md.
