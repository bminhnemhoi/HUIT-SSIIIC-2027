---
name: them-luat-chinh-sach
description: Thêm một luật policy-as-code (chặn, cho phép hoặc yêu cầu người duyệt) cho các hành động của hệ thống như gửi tin cho người dân, giao nhiệm vụ cho đội, hạ mức ưu tiên hay xuất báo cáo, kèm kiểm thử pytest và ghi nhật ký. Dùng khi cần "thêm luật", "thêm ràng buộc an toàn", "chặn hành động", "policy", "guardrail cho dispatch".
---

# Thêm luật policy-as-code

Policy-as-code là lớp cho phép "quyết định type-safe" được kiểm chứng: mọi hành động sắp rời hệ thống phải đi qua đây (xem bất biến 3 trong `AGENTS.md`).

## Quy trình

1. **Viết luật bằng lời trước.** Hỏi người dùng nếu luật chưa rõ. Mỗi luật gồm một mã ngắn, ví dụ `POL-007`, và một câu dạng: "Khi <điều kiện> thì <CHO_PHEP | CHAN | HOI_NGUOI> vì <lý do pháp lý hoặc an toàn>".
2. **Vị trí trong mã:** `app/policy/rules/<ma_luat>.py`.
   - Mỗi luật là một hàm thuần, không gọi mạng, không gọi LLM.
   - Đầu vào là đối tượng Pydantic của hành động (`ProposedAction`), đầu ra là `PolicyVerdict(rule_id, verdict, reason_vi)`.
   - Đăng ký luật trong `app/policy/registry.py`. Thứ tự đánh giá: `CHAN` thắng `HOI_NGUOI`, `HOI_NGUOI` thắng `CHO_PHEP`.
3. **Kiểm thử:** `tests/policy/test_<ma_luat>.py`, tối thiểu có:
   - một ca bị chặn;
   - một ca được phép;
   - một ca biên;
   - một ca chứng minh luật không làm hỏng các luật cứng có sẵn, đặc biệt "chỉ con người được hạ P1" và "không gửi PII ra API nước ngoài".
4. **Nhật ký:** mọi verdict khác `CHO_PHEP` phải ghi vào nhật ký quyết định chỉ ghi thêm, kèm `rule_id` và phiên bản bộ luật.
5. **Tài liệu:** thêm một dòng vào bảng luật trong `docs/POLICY.md` (tạo file nếu chưa có), gồm mã, mô tả, căn cứ pháp lý (ví dụ Luật AI 134/2025, Luật BVDLCN 91/2025) và ngày thêm.
6. Chạy `uv run pytest tests/policy -q`. Chỉ báo xong khi toàn bộ kiểm thử qua.

## Các luật nền nên có từ MVP

| Mã | Luật |
|---|---|
| POL-001 | Hạ mức ưu tiên từ P1 → `CHAN` nếu người thực hiện không phải con người đã đăng nhập |
| POL-002 | Gửi tin cho người dân không theo mẫu đã duyệt → `HOI_NGUOI` |
| POL-003 | Payload gọi LLM đám mây chứa SĐT hoặc tên chưa che → `CHAN` |
| POL-004 | Giao nhiệm vụ khi `DispatchPlan` chưa được người duyệt → `CHAN` |
