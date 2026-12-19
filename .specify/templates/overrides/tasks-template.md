---
description: "Mẫu danh sách việc (tasks) của dự án [Tên dự án]"
---

# Tasks: [[Fxx]] — [[Tên tính năng]]

**Đầu vào (Input)**: `specs/[[NNN-ten-ngan]]/` gồm spec.md, plan.md; research.md, data-model.md, contracts/ nếu có

**Kiểm thử (Tests)**: BẮT BUỘC (hiến pháp nguyên tắc XI, cổng CC-11). Kiểm thử viết TRƯỚC, phải đỏ trước khi cài đặt.

**Tổ chức (Organization)**: mỗi User Story của spec là một phase; trong phase, mục "### Kiểm thử" đứng trước "### Cài đặt".

## Định dạng dòng việc

<!--
  MẪU TASKS CỦA DỰ ÁN (ghi đè mẫu lõi Spec Kit). Định dạng này thay cho "[ID] [P?] [Story]" của mẫu lõi.
  Tự kiểm: python tools/check_specs.py specs/NNN-ten-ngan
-->

```text
- [ ] T012 [P] [US1] [GĐ0] [Vai C] [~2h] Viết kiểm thử AC-F11-03 cho ca U ≥ θ1 không có luật tính mạng — backend/tests/test_triage.py — DoD: kiểm thử đỏ trên mã hiện tại, xanh sau T013
- [x] T001 [US1] [GĐ0] [Vai C] [~1h] Luật R_TINH_MANG_* đặt sàn P1 — backend/src/cuunan/triage/rules.py — bằng chứng: backend/tests/test_triage.py::test_p1_floor
```

- Mã việc: chữ `T` và ba chữ số (T001, T002…), duy nhất trong tệp, tăng dần theo thứ tự làm; không đánh lại số.
- `[P]`: chạy song song được (khác tệp, không phụ thuộc việc chưa xong). Bỏ nếu không.
- `[USn]`: bắt buộc cho việc nằm trong phase của User Story n; không ghi ở phase Chuẩn bị, Nền tảng, Hoàn thiện.
- `[GĐ0]`, `[GĐ1]` hoặc `[GĐ2+]`: giai đoạn của việc. Việc không được ở giai đoạn sớm hơn story của nó
  (việc của story [GĐ1] không được là [GĐ0]; việc của story [GĐ2+] không được là [GĐ0] hay [GĐ1]).
- `[Vai X]`: một vai A–E theo báo cáo mục 13 (A trưởng nhóm, sản phẩm, pháp lý; B backend và điều phối;
  C AI/NLP và đánh giá; D frontend, GIS và định tuyến; E dữ liệu, QA, trình phát lại). Không ghi tên người.
- `[~Nh]`: ước lượng giờ, N > 0 và N ≤ 4 (được dùng 0.5). Việc lớn hơn thì tách.
- Sau mô tả là ` — <đường dẫn tệp>` rồi ` — DoD: <điều kiện xong kiểm được>`. Không dùng ` — ` trong mô tả.
- Việc xong: `- [x] … — <đường dẫn> — bằng chứng: <tệp, tên kiểm thử hoặc commit>`.
- Dòng do /speckit-converge nối thêm phải viết lại theo đúng định dạng này.

## Phase 1: Chuẩn bị (Setup)

**Mục đích**: [[việc chuẩn bị dùng chung; không có thì ghi "Không có việc chuẩn bị."]]

- [ ] T001 [GĐ0] [Vai [[B]]] [~[[1]]h] [[Mô tả]] — [[đường dẫn]] — DoD: [[…]]

---

## Phase 2: Nền tảng (Foundational)

**Mục đích**: [[việc chặn mọi story; không có thì ghi "Không có việc nền tảng."]]

---

## Phase 3: User Story 1 — [[Tên]] [GĐ0] (Ưu tiên story: Cao)

**Mục tiêu**: [[story mang lại gì]]

**Kiểm thử độc lập**: [[cách kiểm story chạy một mình]]

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T002 [P] [US1] [GĐ0] [Vai [[C]]] [~[[1]]h] Viết kiểm thử AC-[[Fxx]]-01 [[…]] — backend/tests/test_[[…]].py — DoD: [[kiểm thử đỏ trên mã hiện tại]]

### Cài đặt

- [ ] T003 [US1] [GĐ0] [Vai [[C]]] [~[[2]]h] [[Mô tả]] — backend/src/cuunan/[[…]].py — DoD: T002 xanh; [[…]]

**Điểm dừng**: User Story 1 chạy và kiểm thử được độc lập.

---

## Phase 4: User Story 2 — [[Tên]] [GĐ1] (Ưu tiên story: Trung bình)

**Mục tiêu**: [[…]]

**Kiểm thử độc lập**: [[…]]

### Kiểm thử (viết trước, phải đỏ trước khi cài đặt)

- [ ] T004 [US2] [GĐ1] [Vai [[C]]] [~[[1]]h] Viết kiểm thử AC-[[Fxx]]-03 [[…]] — backend/tests/test_[[…]].py — DoD: [[…]]

### Cài đặt

- [ ] T005 [US2] [GĐ1] [Vai [[C]]] [~[[3]]h] [[Mô tả]] — [[đường dẫn]] — DoD: T004 xanh; [[…]]

---

## Phase 5: Hoàn thiện và việc chung (Polish & Cross-Cutting Concerns)

- [ ] T006 [GĐ0] [Vai A] [~0.5h] Cập nhật khai báo dùng AI và phụ thuộc mới — docs/KHAI-BAO-SU-DUNG-AI.md — DoD: có dòng cho tính năng [[Fxx]]
- [ ] T007 [GĐ0] [Vai E] [~1h] Chạy kiểm chứng quickstart ở chế độ OFFLINE — specs/[[NNN-ten-ngan]]/quickstart.md — DoD: [[…]]

---

## Lịch theo mốc

<!-- Mỗi việc CÒN MỞ phải có mặt đúng khối của giai đoạn nó: [GĐ0] ở khối đầu, [GĐ1] ở khối sau.
     Có việc [GĐ2+] thì thêm khối thứ ba "### GĐ2+ (sau Chung kết)"; không có thì không cần khối này.
     Dòng lịch không có ô đánh dấu; dạng: "- T012 · Vai C · ~2h · <tóm tắt>". Việc trễ hạn đóng băng
     thì đổi nhãn sang [GĐ1] và chuyển khối, không để treo. -->

### Trước 16:00 11/12 (GĐ0, đóng băng mã)

- T001 · Vai [[B]] · ~[[1]]h · [[…]]
- T002 · Vai [[C]] · ~[[1]]h · [[…]]
- T003 · Vai [[C]] · ~[[2]]h · [[…]]
- T006 · Vai A · ~0.5h · khai báo AI
- T007 · Vai E · ~1h · quickstart OFFLINE

### GĐ1 (13/12 → 07/01)

- T004 · Vai [[C]] · ~[[1]]h · [[…]]
- T005 · Vai [[C]] · ~[[3]]h · [[…]]

## Ma trận kịch bản chấp nhận → kiểm thử (CC-11)

<!-- Mỗi AC-ID của spec có đúng một dòng. Cột Kiểm thử ghi ít nhất một kiểm thử dạng
     backend/tests/test_x.py::test_y, web/e2e/x.spec.ts, web/scripts/x.test.mjs (kiểm thử script chạy
     bằng node --test) hoặc eval/cases/x.yaml#ca (có thể là kiểm thử sẽ viết). AC "Đạt" ở mục Hiện trạng của spec phải có ít nhất một kiểm thử đang tồn tại trong repo. -->

| AC-ID | Kiểm thử | Task |
|---|---|---|
| AC-[[Fxx]]-01 | `backend/tests/test_[[…]].py::test_[[…]]` | T002 |
| AC-[[Fxx]]-03 | `backend/tests/test_[[…]].py::test_[[…]]` | T004 |

## Phụ thuộc và thứ tự thực hiện (Dependencies & Execution Order)

- **Phase 1–2**: [[…]]
- **User Story 1**: [[phụ thuộc gì; F-xx khác nếu có]]
- **Trong mỗi story**: kiểm thử (đỏ) → cài đặt → kiểm thử xanh → ghi bằng chứng.

## Ví dụ chạy song song (Parallel Example)

```text
[[T002 và T004 khác tệp, chạy cùng lúc được]]
```

## Chiến lược triển khai (Implementation Strategy)

1. Làm hết khối "Trước 16:00 11/12" theo thứ tự, mỗi việc ≤ 4h, commit nhỏ.
2. Sau 12/12: làm khối GĐ1 theo kế hoạch bốn tuần (báo cáo mục 10.2).
3. Mỗi lần tick `[x]`: ghi ` — bằng chứng: …` và cập nhật dòng tương ứng ở mục Hiện trạng của spec.
4. Việc kiểm thử có DoD "đỏ trước" mà kiểm thử vào cùng lúc hoặc sau mã (quyết định của Vai A ngày 17/12/2026): chỉ tick khi
   kiểm thử xanh trên nhánh chung **và** một lần cố ý làm hỏng đúng hành vi đó làm nó đỏ. Bằng chứng ghi "không đỏ trước",
   chỗ đã làm hỏng và kết quả đỏ; bản làm hỏng không được commit.

## Ghi chú (Notes)

- Không đổi số của việc đã có; việc mới nối tiếp số lớn nhất.
- Mỗi việc thuộc đúng một vai; người cụ thể do trưởng nhóm (Vai A) phân sau.
- Chạy `python tools/check_specs.py specs/[[NNN-ten-ngan]]` trước khi mở pull request.
