# [[Fxx]] — [[Tên tính năng, không chứa tên công nghệ]]

<!--
  MẪU SPEC CỦA DỰ ÁN [Tên dự án]. Ghi đè mẫu lõi Spec Kit qua .specify/templates/overrides/.
  Quy ước đầy đủ: docs/FEATURES.md mục 5. Tự kiểm: python tools/check_specs.py specs/NNN-ten-ngan
  - Thay mọi chỗ [[...]]; không để sót [[ ]], Fxx, Txxx, NNN, [DATE] hay NEEDS CLARIFICATION.
  - Spec KHÔNG chứa tên công nghệ (thư viện, khung, CSDL, dịch vụ bản đồ, ngôn ngữ lập trình).
    Chỉ dùng tên hợp đồng dữ liệu (`TriageDecision`…) và trạng thái nghiệp vụ (`TRIAGED`…).
    Công nghệ thuộc plan.md. Ngoại lệ duy nhất: mục "Hiện trạng" được trích đường dẫn mã.
  - P1/P2/P3 chỉ là mức ưu tiên SỰ VỤ. Mức ưu tiên user story viết "Ưu tiên story: Cao/Trung bình/Thấp".
  - Mọi con số chưa đo gắn [Mục tiêu]; số đã đo ghi [Đã đo: <nguồn>].
  - Dữ liệu ví dụ là dữ liệu tổng hợp: số điện thoại 0900000xxx, email ...@example.com.
  - Tên sản phẩm luôn viết "[Tên dự án]". Không dùng thuật ngữ bị cấm ở hiến pháp nguyên tắc X.
-->

**Mã tính năng**: [[Fxx]]
**Mô-đun**: [[M2]]
**Giai đoạn**: [[GĐ0 + GĐ1]]
**Cỡ**: [[M]]
**Vai phụ trách**: [[Vai C (AI/NLP và đánh giá)]]
**Nhánh spec**: `[[docs/speckit-specs]]`
**Thư mục**: `specs/[[NNN-ten-ngan]]/`
**Ngày tạo**: [DATE]
**Trạng thái**: Nháp
**Đầu vào**: `docs/FEATURES.md` mục 3, [[Fxx]]; hiến pháp `.specify/memory/constitution.md`; [[ADR liên quan]]

## Tóm tắt

[[Hai đến bốn câu: tính năng giải quyết việc gì, cho ai, ở giai đoạn nào, giá trị đo được là gì.]]

## Clarifications

<!-- /speckit-clarify ghi vào đây: "### Session YYYY-MM-DD" rồi "- Q: … → A: …". Chưa có thì giữ dòng dưới. -->

Chưa có câu hỏi làm rõ.

## Kịch bản người dùng và kiểm thử (User Scenarios & Testing) *(bắt buộc)*

<!--
  - Mỗi story là một lát độc lập, kiểm thử được riêng. Tiêu đề đúng dạng:
      ### User Story N — <tên ngắn> [GĐ0|GĐ1|GĐ2+] (Ưu tiên story: Cao|Trung bình|Thấp)
    N đánh số liên tục từ 1. [GĐ0] = trước Vòng Loại 12/12/2026; [GĐ1] = Chung kết 08/01/2027;
    [GĐ2+] = sau Chung kết (thí điểm trở đi, docs/FEATURES.md cột GĐ2+).
  - Mỗi story có dòng "**Vai trò người dùng**:" (người dân, truc_xa, chi_huy, doi_truong, quan_tri,
    người đánh giá, người điều khiển demo…).
  - Kịch bản chấp nhận có mã ổn định AC-Fxx-NN:
      * AC-Fxx-01 … AC-Fxx-0k là NGUYÊN VĂN tiêu chí 1…k của Fxx ở docs/FEATURES.md mục 3 (giữ đủ con số,
        ngưỡng và nhãn [Mục tiêu]). Chỉ được bỏ tên công nghệ, thay bằng lời nghiệp vụ.
      * Kịch bản bổ sung đánh số tiếp k+1, k+2…; không đổi số của kịch bản đã có.
      * Muốn đổi một ngưỡng: viết "Lý do đổi ngưỡng: …" ngay trong kịch bản đó.
  - Ít nhất một kịch bản dùng đầu vào thực địa: không dấu, teencode hoặc tên đơn vị hành chính cũ (CC-12).
-->

### User Story 1 — [[Tên hành trình]] [GĐ0] (Ưu tiên story: Cao)

**Vai trò người dùng**: [[cán bộ trực bàn xã (`truc_xa`)]]

[[Mô tả hành trình bằng lời thường.]]

**Vì sao ưu tiên này**: [[Giá trị, và vì sao đứng ở mức này.]]

**Kiểm thử độc lập**: [[Cách chứng minh story chạy được một mình.]]

**Kịch bản chấp nhận**:

1. **AC-[[Fxx]]-01** — **Given** [[trạng thái đầu]], **When** [[hành động]], **Then** [[kết quả kiểm được]]
2. **AC-[[Fxx]]-02** — **Given** [[…]], **When** [[…]], **Then** [[…]]

---

### User Story 2 — [[Tên hành trình]] [GĐ1] (Ưu tiên story: Trung bình)

**Vai trò người dùng**: [[người chỉ huy (`chi_huy`)]]

[[Mô tả hành trình.]]

**Vì sao ưu tiên này**: [[…]]

**Kiểm thử độc lập**: [[…]]

**Kịch bản chấp nhận**:

1. **AC-[[Fxx]]-03** — **Given** [[…]], **When** [[…]], **Then** [[…]]

---

### Trường hợp biên (Edge Cases)

- [[Tin không dấu, teencode hoặc dùng tên huyện, tỉnh trước 1/7/2025 thì sao?]]
- [[Mất mạng giữa chừng, đầu ra sai cấu trúc, dữ liệu mâu thuẫn thì sao?]]

## Yêu cầu (Requirements) *(bắt buộc)*

### Yêu cầu chức năng (Functional Requirements)

- **FR-001**: Hệ thống PHẢI [[năng lực cụ thể, kiểm thử được]] (AC-[[Fxx]]-01)
- **FR-002**: Hệ thống KHÔNG ĐƯỢC [[điều bị cấm]] (AC-[[Fxx]]-02)

### Thực thể chính (Key Entities)

- **[[Tên hợp đồng]]**: [[đại diện cho gì; trường chính; quan hệ]]

## Hợp đồng dữ liệu vào/ra

<!-- Chỉ dùng tên trong backend/src/cuunan/domain/models.py (15 hợp đồng của hiến pháp nguyên tắc II và Incident).
     Hợp đồng chưa có trong mã: ghi "(mới)" trên cùng dòng. -->

| Hướng | Hợp đồng | Trường dùng tới | Validator ngữ nghĩa cần có |
|---|---|---|---|
| Vào | `[[ExtractedRequest]]` | [[…]] | [[…]] |
| Ra | `[[TriageDecision]]` | [[…]] | [[…]] |

## Trạng thái nghiệp vụ chạm tới

| Từ | Sang | Tác nhân được phép | Ghi chú |
|---|---|---|---|
| `[[TRIAGED]]` | `[[REVIEW]]` | [[hệ thống / người có vai trò …]] | [[…]] |

<!-- Không chạm trạng thái sự vụ thì thay bảng bằng câu "Tính năng không đổi trạng thái sự vụ." -->

## Bất biến liên quan

<!-- Phải chứa mọi mã ở dòng "Bất biến" của Fxx trong docs/FEATURES.md mục 3; được thêm mã khác. -->

| Mã | Tính năng giữ bất biến thế nào | Kịch bản chứng minh |
|---|---|---|
| [[I3]] | [[…]] | AC-[[Fxx]]-01 |
| [[AG2]] | [[…]] | AC-[[Fxx]]-02 |

## Vai trò của LLM

- **LLM làm**: [[trích xuất trường có kiểu / viết lý do có trích bằng chứng / …]]
- **LLM không làm**: [[không quyết định mức ưu tiên, không phân công, không đếm số liệu, không gửi tin]]
- **Khi LLM hỏng hoặc vắng**: [[đầu ra sai bị thử lại có giới hạn rồi vào hàng "Cần người xem"; dùng mẫu lý do theo luật]]

<!-- Tính năng không dùng LLM: thay ba dòng trên bằng "Tính năng không dùng LLM." -->

## Hành động có hậu quả và người phê duyệt

| Hành động | Vai trò phê duyệt | Điểm dừng chờ duyệt | Mã luật chính sách | Bản ghi nhật ký |
|---|---|---|---|---|
| [[Giao nhiệm vụ cho đội]] | [[`chi_huy`]] | [[trước khi gửi thẻ nhiệm vụ]] | [[POL-004]] | [[…]] |

<!-- Không có: thay bảng bằng "Tính năng không sinh hành động có hậu quả." kèm lý do. -->

## Hành vi theo chế độ vận hành

| Chế độ | Hành vi | Nhãn hiển thị |
|---|---|---|
| ONLINE | [[…]] | [[`live` / `cached` / `rules`]] |
| DEGRADED | [[…]] | [[…]] |
| OFFLINE | [[…]] | [[…]] |

## Dữ liệu cá nhân

| Trường | Là dữ liệu cá nhân? | Nơi lưu | Ai được xem | Có đi ra ngoài hệ thống? |
|---|---|---|---|---|
| [[số liên lạc]] | Có | [[kho dữ liệu cá nhân, tham chiếu bằng `contact_ref`]] | [[bàn trực, đội được giao]] | Không |

## Tiêu chí thành công (Success Criteria) *(bắt buộc)*

### Kết quả đo được (Measurable Outcomes)

<!-- Dòng nào có con số thì phải có [Mục tiêu] (chưa đo) hoặc [Đã đo: <nguồn>]. Không tên công nghệ. -->

- **SC-001**: [[kết quả đo được, ví dụ: 100% sự vụ P1 trong tập kiểm thử có ít nhất một luật tính mạng]] [Mục tiêu]

## Phụ thuộc

<!-- Phải chứa mọi Fxx ở dòng "Phụ thuộc" của tính năng trong docs/FEATURES.md mục 3. -->

- [[F01 — Lõi miền: hợp đồng dữ liệu và máy trạng thái]]

## Ngoài phạm vi

- [[Phần thuộc GĐ2+ hoặc thuộc tính năng khác, ghi rõ Fxx.]]

## Giả định (Assumptions)

- [[Giả định về người dùng, dữ liệu, môi trường; phần đang làm ở nhánh khác ghi "đang làm — nhánh …".]]

## Hiện trạng (đối chiếu mã ngày [[dd/mm/yyyy]], commit [[sha]])

<!--
  Đối chiếu từng kịch bản chấp nhận với mã THẬT ở commit ghi trên tiêu đề (đọc mã và kiểm thử, không đoán).
  - Trạng thái: Đạt | Một phần | Chưa.
  - Đạt: Bằng chứng có đường dẫn trong repo VÀ tên kiểm thử chứng minh, ví dụ
    `backend/tests/test_triage.py::test_p1_floor`; `backend/src/cuunan/triage/rules.py:40-58`.
  - Một phần / Chưa: cột Việc còn lại trỏ tới việc Txxx trong tasks.md.
  - Mục này được trích đường dẫn và tên mã; phần còn lại của spec thì không.
-->

| AC-ID | Trạng thái | Bằng chứng (tệp:dòng, tên kiểm thử) | Việc còn lại |
|---|---|---|---|
| AC-[[Fxx]]-01 | [[Đạt]] | [[`backend/tests/test_x.py::test_y`; `backend/src/cuunan/x/y.py:10-20`]] | — |
| AC-[[Fxx]]-02 | [[Một phần]] | [[`backend/src/cuunan/x/y.py:30`]] | [[T012]] |
| AC-[[Fxx]]-03 | [[Chưa]] | — | [[T020]] |
