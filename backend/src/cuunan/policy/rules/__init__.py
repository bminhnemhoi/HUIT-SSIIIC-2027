"""Mỗi luật là một module có ``RULE_ID`` và hàm thuần ``evaluate(action) -> PolicyVerdict | None``.

Trả ``None`` nghĩa là luật không áp dụng cho hành động này. Thêm luật mới bằng skill
``them-luat-chinh-sach`` rồi đăng ký trong ``cuunan.policy.engine.RULES``.
"""
