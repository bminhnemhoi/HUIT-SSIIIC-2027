---
name: them-luat-chinh-sach
description: Thêm một luật policy-as-code (chặn, cho phép hoặc yêu cầu người duyệt) cho các hành động của hệ thống như gửi tin cho người dân, giao nhiệm vụ cho đội, hạ mức ưu tiên hay xuất báo cáo, kèm kiểm thử pytest và ghi nhật ký. Dùng khi cần "thêm luật", "thêm ràng buộc an toàn", "chặn hành động", "policy", "guardrail cho dispatch".
---

# Thêm luật policy-as-code

Policy-as-code là lớp cho phép "quyết định type-safe" được kiểm chứng: mọi hành động sắp rời hệ thống phải đi qua đây (xem bất biến 3 trong `AGENTS.md`). Bảng luật hiện có: `docs/POLICY.md`.

## Quy trình

1. **Viết luật bằng lời trước.** Hỏi người dùng nếu luật chưa rõ. Mỗi luật lấy mã trống tiếp theo trong sổ đăng ký mã luật ở cuối `docs/POLICY.md` (ví dụ `POL-012`; mã đã giữ chỗ cho nhánh hay spec khác thì không dùng) và một câu dạng: "Khi <điều kiện> thì <CHO_PHEP | CHAN | HOI_NGUOI> vì <lý do pháp lý hoặc an toàn>".
2. **Viết luật** ở `backend/src/cuunan/policy/rules/pol_0XX_<ten_ngan>.py`, theo mẫu các luật có sẵn:
   - docstring đầu file: mã luật, câu luật, căn cứ;
   - hằng `RULE_ID = "POL-0XX"`;
   - hàm thuần `evaluate(action: ProposedAction) -> PolicyVerdict | None`: không gọi mạng, không gọi LLM, không đọc đồng hồ hệ thống;
   - trả `None` khi luật **không áp dụng** cho hành động này; nếu áp dụng thì trả `PolicyVerdict(rule_id, verdict, reason_vi)`, trong đó `reason_vi` là câu tiếng Việt hiển thị cho người trực.
   - Hành động mới? Thêm giá trị vào `ProposedAction.action` (kiểu `Literal`) trong `backend/src/cuunan/domain/models.py`.
3. **Đăng ký** trong `backend/src/cuunan/policy/engine.py`:
   - import module và thêm `pol_0XX_….evaluate` vào tuple `RULES`;
   - nâng `POLICY_VERSION` (dạng `policy-YYYY.MM.DD`; nâng thêm lần nữa trong cùng ngày thì thêm `.2`, `.3`, …), cả khi chỉ đổi mã luật; phiên bản này được ghi vào nhật ký cùng mọi verdict.
   - ghi dấu vân tay của bộ luật mới vào `POLICY_FINGERPRINTS` dưới phiên bản mới (thêm dòng, không sửa dòng cũ). Chạy `uv run pytest tests/policy/test_policy_version.py -q`: kiểm thử đỏ in sẵn dấu cần ghi. Sửa luật, hoặc sửa bộ nạp ngữ cảnh `policy/context.py`, mà quên nâng phiên bản thì kiểm thử này đỏ (F18 AC-F18-18).
   - luật cần một khóa mà bên gọi có thể khai sai (trạng thái sự vụ, bằng chứng, phương án) thì đọc khóa đó từ `payload` như thường, nhưng thêm dòng nạp khóa đó từ kho vào `StoreContext._load` (F18 T036): luật không tự đọc kho.
   - Thứ tự ưu tiên do engine quyết: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`. Không luật nào áp dụng thì `CHO_PHEP`.
4. **Kiểm thử** ở `backend/tests/policy/test_pol_0XX_<ten_ngan>.py`, tối thiểu:
   - một ca bị chặn (hoặc phải hỏi người);
   - một ca được phép;
   - một ca biên;
   - một ca trả `None` cho hành động không liên quan.
   - `tests/policy/test_engine.py::test_hard_rules_still_hold_with_full_registry` bảo vệ hai luật cứng ("chỉ con người được hạ P1", "không gửi PII ra API nước ngoài"); nó phải vẫn qua.
5. **Nhật ký:** engine tự ghi mọi verdict khác `CHO_PHEP` vào nhật ký quyết định chuỗi băm, kèm `rule_id` và `POLICY_VERSION`. Không tự ghi thêm trong luật.
6. **Tài liệu:** trong `docs/POLICY.md`, thêm một dòng vào bảng luật, gồm mã, hành động, câu luật, căn cứ (ví dụ Luật AI 134/2025/QH15, Luật BVDLCN 91/2025/QH15) và ngày thêm; rồi ghi mã đó là "Đang dùng" trong sổ đăng ký mã luật.
7. **Chạy:**

   ```bash
   cd backend
   uv run pytest tests/policy -q
   uv run pytest -q            # toàn bộ, gồm luồng trung tâm điều hành
   ```

   Chỉ báo xong khi toàn bộ kiểm thử qua.
