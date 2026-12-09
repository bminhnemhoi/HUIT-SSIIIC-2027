@AGENTS.md

## Riêng cho Claude Code

- Plugin của dự án được khai báo trong `.claude/settings.json`: context7, playwright, pyright-lsp, typescript-lsp, code-review, security-guidance, frontend-design. Lần đầu mở repo, Claude Code sẽ hỏi cài; hãy đồng ý.
  - Trước khi viết mã dùng LangGraph, FastAPI, MapLibre hay VROOM, tra tài liệu hiện hành bằng context7. Không dựa vào trí nhớ.
- Hook nằm ở `.claude/hooks/` và chỉ dùng Python chuẩn:
  - chặn sửa file bí mật và file PII;
  - tự chạy ruff cho file `.py`;
  - cảnh báo khi file trong `data/` hoặc `eval/` có dáng số điện thoại hoặc email thật.
- Skill riêng của dự án nằm ở `.claude/skills/`:
  - `tao-kich-ban-phat-lai`: tạo kịch bản tin kêu cứu tổng hợp có nhãn;
  - `them-luat-chinh-sach`: thêm một luật policy-as-code kèm kiểm thử.
