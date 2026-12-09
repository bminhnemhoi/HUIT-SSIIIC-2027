"""PostToolUse hook: cảnh báo khi file trong data/ hoặc eval/ có dáng PII thật.

Dữ liệu demo phải là dữ liệu TỔNG HỢP. Quy ước cho dữ liệu tổng hợp:
- Số điện thoại giả bắt đầu bằng 0900000 (ví dụ 0900000123) hoặc +84900000...
- Email giả dùng tên miền example.com / example.org / example.vn
Mọi số di động/email khác bị coi là có thể là PII thật → báo lại cho agent (mã 2) để thay.
"""

import json
import re
import sys
from pathlib import Path

WATCHED_DIRS = ("data", "eval")
TEXT_SUFFIXES = {".json", ".jsonl", ".csv", ".tsv", ".txt", ".md", ".yaml", ".yml", ".py"}

PHONE = re.compile(r"(?<![\d.])(?:\+?84|0)[\s.-]?(?:3|5|7|8|9)(?:[\s.-]?\d){8}(?!\d)")
EMAIL = re.compile(r"[\w.+-]+@([\w-]+\.)+[A-Za-z]{2,}")
SYNTHETIC_PHONE = re.compile(r"^(?:\+?84|0)900000")
SYNTHETIC_EMAIL_DOMAINS = ("example.com", "example.org", "example.vn")


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    raw = (data.get("tool_input") or {}).get("file_path") or ""
    if not raw:
        return 0
    file = Path(raw)
    parts = {p.lower() for p in file.parts}
    if not any(d in parts for d in WATCHED_DIRS) or file.suffix.lower() not in TEXT_SUFFIXES or not file.exists():
        return 0
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return 0

    hits = []
    for m in PHONE.finditer(text):
        digits = re.sub(r"[\s.-]", "", m.group())
        if not SYNTHETIC_PHONE.match(digits):
            hits.append(m.group())
    for m in EMAIL.finditer(text):
        if not m.group().lower().endswith(SYNTHETIC_EMAIL_DOMAINS):
            hits.append(m.group())
    if hits:
        sample = ", ".join(sorted(set(hits))[:5])
        print(
            f"Cảnh báo PII trong {file.name}: {len(hits)} chuỗi giống SĐT/email thật ({sample}...). "
            "Dữ liệu demo phải tổng hợp: dùng SĐT 0900000xxx và email @example.com.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
