# Kế hoạch triển khai (Implementation Plan): [[Fxx]] — [[Tên tính năng]]

**Nhánh**: `[[docs/speckit-specs]]` | **Ngày**: [DATE] | **Spec**: [spec.md](./spec.md)

**Đầu vào**: `specs/[[NNN-ten-ngan]]/spec.md`; hiến pháp `.specify/memory/constitution.md`; [[ADR liên quan]]

**Đối chiếu mã**: commit `[[sha]]` ngày [[dd/mm/yyyy]] (cùng commit với mục "Hiện trạng" của spec)

<!--
  MẪU PLAN CỦA DỰ ÁN [Tên dự án] (ghi đè mẫu lõi qua .specify/templates/overrides/). /speckit-plan và
  setup-plan.sh chép mẫu này thành plan.md. Plan ĐƯỢC dùng tên công nghệ và đường dẫn mã thật.
  Tự kiểm: python tools/check_specs.py specs/NNN-ten-ngan
-->

## Tóm tắt (Summary)

[[Yêu cầu chính của spec và cách làm kỹ thuật, ba đến năm câu. Nêu rõ phần nào đã có trong mã, phần nào còn làm.]]

## Bối cảnh kỹ thuật (Technical Context)

**Ngôn ngữ/Phiên bản (Language/Version)**: [[Python 3.12 (`backend/`); TypeScript (`web/`) nếu có giao diện]]

**Phụ thuộc chính (Primary Dependencies)**: [[chỉ những gì tính năng dùng: LangGraph 1.3, FastAPI + SSE, Pydantic v2, pyvroom, Next.js + MapLibre GL…]]

**Lưu trữ (Storage)**: [[kho bộ nhớ `backend/src/cuunan/store/` (GĐ0); Postgres + PostGIS theo `infra/db/schema.sql` (GĐ1)…]]

**Kiểm thử (Testing)**: [[pytest `backend/tests/`; promptfoo `eval/` nếu dùng LLM; Playwright `web/e2e/` nếu có giao diện]]

**Nền tảng đích (Target Platform)**: [[laptop demo chạy OFFLINE; CI ubuntu-latest]]

**Loại dự án (Project Type)**: [[ứng dụng web: backend `backend/src/cuunan/` + bàn trực `web/`]]

**Mục tiêu hiệu năng (Performance Goals)**: [[con số kèm [Mục tiêu], hoặc "Không có mục tiêu hiệu năng riêng"]]

**Ràng buộc (Constraints)**: [[chạy OFFLINE (AG7); không gửi dữ liệu cá nhân ra ngoài (AG6); …]]

**Quy mô/Phạm vi (Scale/Scope)**: [[kịch bản S1 (77 tin), số đội, số xã…]]

### Mã hiện có liên quan

| Đường dẫn | Vai trò | Ghi chú (lỗi đã biết, việc còn thiếu) |
|---|---|---|
| `[[backend/src/cuunan/…]]` | [[…]] | [[…]] |

### Phụ thuộc mới và giấy phép (CC-09)

| Gói | Phiên bản | Giấy phép (SPDX) | Lý do | Đã ghi vào `docs/KHAI-BAO-SU-DUNG-AI.md` |
|---|---|---|---|---|
| — | — | — | Không thêm phụ thuộc mới | — |

## Kiểm tra hiến pháp (Constitution Check)

*CỔNG: phải qua trước Phase 0 và kiểm lại sau Phase 1.*

<!--
  Đủ 12 dòng CC-01 … CC-12, mỗi cổng đúng một dòng. Kết luận là một trong: ĐẠT | VI PHẠM | KHÔNG ÁP DỤNG.
  - Kết luận đánh giá THIẾT KẾ của plan này. Mã hiện tại đang vi phạm mà plan có việc sửa trong giai đoạn
    → ghi ĐẠT và nêu việc sửa (Txxx) cùng kiểm thử ở cột cuối. Plan chấp nhận vi phạm → VI PHẠM.
  - ĐẠT: cột cuối dẫn tệp hoặc kiểm thử (đường dẫn thật hoặc dự kiến), ví dụ `backend/tests/test_x.py::test_y`.
  - KHÔNG ÁP DỤNG: cột cuối ghi lý do.
  - VI PHẠM: thêm một dòng ở "Theo dõi độ phức tạp", Người duyệt ghi "Vai A — chờ duyệt" hoặc
    "Vai A — đã duyệt dd/mm".
-->

| Cổng | Nguyên tắc | Câu hỏi | Kết luận | Bằng chứng (tệp, kiểm thử) hoặc lý do |
|---|---|---|---|---|
| CC-01 | I | Hành động có hậu quả đều có người phê duyệt hoặc mẫu đã duyệt? | [[ĐẠT]] | [[…]] |
| CC-02 | II | Mọi bàn giao là hợp đồng có validator ngữ nghĩa? | [[ĐẠT]] | [[…]] |
| CC-03 | III | Mọi chuyển trạng thái đi qua `transition()`? | [[ĐẠT]] | [[…]] |
| CC-04 | IV | Ưu tiên và phân công do quy tắc hoặc solver quyết, LLM chỉ trích xuất và diễn giải? | [[ĐẠT]] | [[…]] |
| CC-05 | V | Tác dụng phụ qua Policy Guardian, sau `interrupt()`, có khóa idempotency? | [[ĐẠT]] | [[…]] |
| CC-06 | VI | Mỗi quyết định sinh đúng một bản ghi nhật ký, chuỗi băm không đứt? | [[ĐẠT]] | [[…]] |
| CC-07 | VII | Chạy OFFLINE, có nhãn nguồn và nhãn chế độ, số chưa đo có [Mục tiêu]? | [[ĐẠT]] | [[…]] |
| CC-08 | VIII | Không dữ liệu cá nhân thô ra API nước ngoài hay vào nhật ký? | [[ĐẠT]] | [[…]] |
| CC-09 | IX | Không phụ thuộc mới thuộc nhóm giấy phép bị cấm? | [[ĐẠT]] | [[…]] |
| CC-10 | X | Không dùng mã, dữ liệu, thuật ngữ của công trình tham khảo; đã khai báo AI? | [[ĐẠT]] | [[…]] |
| CC-11 | XI | Kịch bản chấp nhận có kiểm thử viết trước, đủ định nghĩa hoàn thành? | [[ĐẠT]] | [[…]] |
| CC-12 | XII | Chuỗi giao diện tiếng Việt có dấu; đầu vào thực địa có trong kịch bản? | [[ĐẠT]] | [[…]] |

**Kiểm lại sau Phase 1**: [[dd/mm/yyyy — giữ nguyên kết luận / thay đổi gì và vì sao]]

## Cấu trúc dự án (Project Structure)

### Tài liệu (tính năng này)

```text
specs/[[NNN-ten-ngan]]/
├── spec.md          # /speckit-specify
├── plan.md          # tệp này
├── research.md      # Phase 0
├── data-model.md    # Phase 1
├── quickstart.md    # Phase 1
├── contracts/       # Phase 1 (nếu tính năng có giao diện ra ngoài)
└── tasks.md         # /speckit-tasks
```

### Mã nguồn (gốc repo)

<!-- Chỉ ghi đường dẫn thật hoặc tệp sẽ tạo; đánh dấu (mới) cho tệp chưa có. -->

```text
backend/src/cuunan/[[mo-dun]]/[[tep]].py
backend/tests/test_[[…]].py
[[web/src/…]]
```

**Quyết định cấu trúc**: [[Vì sao đặt mã ở các thư mục trên, khớp docs/kien-truc/README.md mục 2.]]

## Theo dõi độ phức tạp (Complexity Tracking)

> Chỉ điền khi có cổng VI PHẠM; mỗi cổng VI PHẠM một dòng.

| Cổng | Vi phạm | Vì sao cần | Phương án đơn giản hơn bị loại vì | Người duyệt |
|---|---|---|---|---|
| — | Không có vi phạm | — | — | — |

## Phase 0: Nghiên cứu (research.md)

- [[Câu hỏi mở → ghi vào research.md theo dạng Quyết định / Lý do / Phương án đã cân nhắc.]]
- Sau phase này không còn điểm cần làm rõ trong spec và plan.

## Phase 1: Thiết kế (data-model.md, contracts/, quickstart.md)

- **data-model.md**: [[hợp đồng, trường, ràng buộc, validator ngữ nghĩa, chuyển trạng thái]]
- **contracts/**: [[endpoint, sự kiện hoặc lệnh dòng lệnh; bỏ qua nếu không có giao diện ra ngoài]]
- **quickstart.md**: [[lệnh kiểm chứng đầu–cuối ở chế độ OFFLINE và kết quả mong đợi]]
