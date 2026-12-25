# ADR-0001: Dùng supervisor tất định và bàn giao có kiểu thay vì bầy tác tử tự do

- **Trạng thái:** Chấp nhận
- **Ngày:** 2026-12-09
- **Người quyết định:** Trưởng nhóm; Backend/điều phối; AI/dữ liệu
- **Liên quan:** hiến pháp nguyên tắc II, III; ADR-0002, ADR-0003; đề án mục 4.1 (A1–A3), 5.1; báo cáo mục 5.2

## Bối cảnh và vấn đề

[Tên dự án] phải biến hàng trăm tin kêu cứu tiếng Việt thành hàng đợi sự vụ đã gộp, đã kiểm chứng, có
ưu tiên và đề xuất điều động, dưới sự phê duyệt của người chỉ huy. Ý tưởng gốc mà đội tham khảo trình bày
một nhóm tác tử LLM "tự trị" trò chuyện với nhau qua một trung tâm. Câu hỏi: kiến trúc điều phối nào cho
kết quả đúng, kiểm thử được và giải trình được trước pháp luật, với đội 2–5 người trong vài tuần?

Quy trình cứu nạn chủ yếu là **tuần tự** (tiếp nhận → chuẩn hóa → gộp → kiểm chứng → ưu tiên → điều động)
và mỗi bước có trách nhiệm pháp lý. Chỉ một phần nhỏ là **song song được**: trích xuất từng tin, đối chứng
từng nguồn, tóm tắt từng khu vực.

## Yếu tố quyết định

- Độ đúng và khả năng tái lập trên việc tuần tự; lỗi không được lan truyền giữa các bước.
- Kiểm thử tự động được các bất biến I1–I7.
- Giải trình được từng quyết định (Luật AI 134/2025, Điều 14 Đạo luật AI EU).
- Chi phí token và độ trễ thấp, chạy được trên laptop khi OFFLINE.
- Khối lượng mã phù hợp đội nhỏ; khác biệt rõ với công trình tham khảo.

## Các phương án đã xem xét

1. **Bầy tác tử LLM tự trò chuyện** qua một trung tâm hoặc theo kiểu swarm.
2. **LLM "quản lý"**: một LLM supervisor quyết định gọi tác tử nào tiếp theo.
3. **Supervisor tất định + bàn giao có kiểu**: máy trạng thái viết bằng mã quyết định bước kế tiếp; mỗi
   bước nhận và trả đối tượng Pydantic có validator ngữ nghĩa; chỉ phần song song được mới chia worker.
4. **Tác tử đơn một prompt lớn** làm toàn bộ việc.

## Quyết định

Chọn **phương án 3**. Supervisor là máy trạng thái 16 trạng thái (`cuunan.domain.state_machine`), hiện
thực bằng một `StateGraph` có cạnh điều kiện tất định (`cuunan.graph`, xem ADR-0002). Năm nguyên tắc:

1. Supervisor biết sự vụ đang ở trạng thái nào và bước kế tiếp nào hợp lệ; không LLM nào chọn bước.
2. Chỉ phần song song được mới chia cho nhiều worker.
3. Quyết định tuần tự, gắn chặt nhau (ưu tiên, phân công, tuyến) đặt ở quy tắc và solver (ADR-0003, 0004).
4. Kiểm chứng là một trạm riêng dùng bằng chứng độc lập (mưa, vùng ngập, gọi lại), không phải một "tác tử
   phê bình" đọc lại cùng văn bản.
5. Mọi bàn giao là đối tượng có kiểu thuộc 15 hợp đồng dữ liệu; đối tượng không hợp lệ bị thử lại có giới
   hạn rồi chuyển hàng "Cần người xem". Kho sự vụ dùng chung đóng vai "bảng đen".

Tác tử trong dự án được hiểu là **một bước có công cụ, có đầu vào và đầu ra có kiểu, có giới hạn thẩm
quyền**, không phải một nhân vật LLM tự do.

## Hệ quả

**Tích cực**

- Hành vi tái lập được; phát lại cùng kịch bản cho cùng chuỗi trạng thái.
- Bất biến kiểm được bằng pytest và kiểm thử thuộc tính; về sau có thể kiểm chứng mô hình bằng TLA+.
- Ít lần gọi LLM hơn, rẻ hơn và nhanh hơn kiến trúc nhiều tác tử trò chuyện.
- Khác biệt rõ ràng với công trình tham khảo về cả kiến trúc lẫn thuật ngữ.

**Tiêu cực**

- Đội phải tự viết máy trạng thái, schema và validator; không có hệ "đa tác tử" làm sẵn để kế thừa.
- Đầu vào lạ không có nhánh xử lý sẵn; bù bằng hàng "Cần người xem" và người trực.
- Câu chuyện thuyết trình bớt "tự trị"; bù bằng số đo (pass^5, cắt bỏ tác tử đơn so với supervisor).

## Xác nhận tuân thủ

- Kiểm thử cho mọi chuyển trong bảng chuyển hợp lệ và mọi chuyển không hợp lệ.
- Rà soát mã: hàm định tuyến cạnh trong `cuunan.graph` là hàm thuần trên trạng thái, không gọi LLM.
- Mọi thay đổi trạng thái đi qua `transition()`; không gán trực tiếp trường trạng thái ngoài `domain/`.
- GĐ1: chạy cắt bỏ "tác tử đơn một prompt so với supervisor" trên tập đóng băng, báo cáo pass^5.

## Ưu và nhược điểm của các phương án

| Phương án | Ưu | Nhược |
|---|---|---|
| 1. Bầy tác tử | Linh hoạt; trình diễn ấn tượng | Hại tới −70% trên việc tuần tự; lỗi lan truyền khi không có kiểm chứng tập trung; tốn khoảng 15 lần token so với chat; khó kiểm thử; dễ bị coi là sao chép ý tưởng gốc |
| 2. LLM quản lý | Ít mã điều phối | Bước kế tiếp không tất định; không chứng minh được bất biến; LLM quyết định luồng nghiệp vụ có trách nhiệm pháp lý |
| 3. Supervisor tất định | Đúng, tái lập, kiểm thử được, rẻ | Phải tự viết nhiều mã; kém linh hoạt với đầu vào lạ |
| 4. Tác tử đơn | Đơn giản nhất | Lập luận dài có thể phá vỡ đầu ra có cấu trúc; không tách được trách nhiệm từng bước |

## Bằng chứng và tham khảo

- Kim và cs., *Towards a science of scaling agent systems*: 260 cấu hình; đa tác tử lợi tới +80,8% trên
  việc song song được, hại tới −70,0% trên lập kế hoạch tuần tự —
  [arXiv:2512.08296](https://arxiv.org/abs/2512.08296).
- Anthropic Engineering, *How we built our multi-agent research system* (13/6/2025): orchestrator–worker
  tốn khoảng 15 lần token, khuyến nghị checkpoint và rào chắn tất định —
  [anthropic.com](https://www.anthropic.com/engineering/multi-agent-research-system).
- Cemri và cs., MAST: lỗi đa tác tử chủ yếu ở thiết kế hệ thống và kiểm chứng —
  [arXiv:2503.13657](https://arxiv.org/html/2503.13657v3).
- DORA: nút thắt là nối công cụ và tham số — [arXiv:2605.11633](https://arxiv.org/html/2605.11633v2).
- DisasterBench: lập luận trung gian dài dòng phá vỡ đầu ra có cấu trúc —
  [arXiv:2605.27957](https://arxiv.org/abs/2605.27957).
- Zhang và cs.: tranh luận đa tác tử không vượt ổn định chain-of-thought hay self-consistency [S] —
  [arXiv:2502.08788](https://arxiv.org/abs/2502.08788).
- Chavan: ràng buộc schema không bảo đảm đúng nghĩa — [arXiv:2609.23742](https://arxiv.org/abs/2609.23742).
