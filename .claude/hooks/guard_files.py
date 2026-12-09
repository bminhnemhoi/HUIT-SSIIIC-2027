"""PreToolUse hook: chặn agent sửa file bí mật, file PII của đội và lockfile.

Thoát mã 2 = chặn lệnh; nội dung stderr được gửi lại cho agent.
Lưu ý: hook không chặn được lệnh shell; phần đó do permissions.deny trong settings.json lo.
"""

import json
import sys
from pathlib import PurePosixPath

# File bí mật / khóa
SECRET_PATTERNS = (".env", ".env.*", "*.pem", "*.key", "id_rsa*", "id_ed25519*", "*.p12", "*.pfx")

# File PII của đội (đã bị .gitignore loại trừ) — không cho agent ghi đè
PII_FILES = {
    "metadata.txt",
    "mailxacnhancuabantochuc.txt",
    "docs/HUIT-SSIIC-2026/05-email-hoi-btc.md",
    "docs/HUIT-SSIIC-2026/06-email-moi-gvhd.md",
}

# Lockfile phải do công cụ sinh ra (uv lock, npm install), không sửa tay
LOCKFILES = {"uv.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "poetry.lock"}


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    tool_input = data.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if not raw:
        return 0
    path = PurePosixPath(raw.replace("\\", "/"))
    name = path.name
    as_text = str(path)

    if any(path.match(p) for p in SECRET_PATTERNS) and not name.endswith((".example", ".sample", ".template")):
        print(f"Chặn: '{name}' là file bí mật/khóa. Không sửa file này; nếu cần mẫu thì tạo file đuôi .example.", file=sys.stderr)
        return 2
    if any(as_text.endswith(p) for p in PII_FILES):
        print(f"Chặn: '{name}' chứa thông tin cá nhân của đội và chỉ lưu local. Không sửa bằng agent.", file=sys.stderr)
        return 2
    if name in LOCKFILES:
        print(f"Chặn: '{name}' là lockfile. Hãy chạy công cụ (uv lock / npm install) thay vì sửa tay.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
