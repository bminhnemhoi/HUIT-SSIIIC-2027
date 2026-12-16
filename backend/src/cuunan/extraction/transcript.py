"""Bản ghi cuộc gọi tổng hợp đã phiên âm sẵn (F20, GĐ0).

Chú thích của tổng đài mô tả cuộc gọi, không phải lời người gọi: "[Cuộc gọi bị ngắt sau 37 giây]" hay "(ngắt quãng)"
gấp thành "ngat" và từng sinh ``cap_cuu_y_te`` cho S1-0008, S1-0022. Bộ quy tắc bỏ các chú thích này trước khi so khớp;
văn bản lưu không đổi.

Danh sách ĐÓNG theo ``specs/020-voice-intake/contracts/transcript-format.md`` mục 2. Không thuộc danh sách thì giữ
nguyên: "[Cuộc gọi kéo dài …; gọi lại không liên lạc được]" mang thông tin mất liên lạc, "[Tổng đài viên giữ máy …]",
"[Cuộc gọi tiếp tục …]", "(giọng người lớn tuổi)", mọi lời "TĐV:" và "NG:". Thêm một mục vào danh sách cần kiểm thử
chứng minh không tin nào khác của S1 đổi kết quả trích xuất (``tests/test_voice_intake.py``).
"""

from __future__ import annotations

import re
import unicodedata

# So khớp trên dạng NFC, không phân biệt hoa thường. Dấu nhiễu phải đứng riêng trong ngoặc: "(mất tín hiệu từ sáng)" là
# lời người gửi, không bị bỏ.
_CALL_ANNOTATION = re.compile(
    r"\[(?:bản ghi cuộc gọi|cuộc gọi bị ngắt|cuộc gọi kết thúc)\b[^\]\n]*\]"
    r"|\(\s*(?:ngắt quãng|tiếng ồn|nhiễu|mất tín hiệu|tín hiệu chập chờn)\s*\)",
    re.IGNORECASE,
)


def strip_call_annotations(text: str) -> str:
    """Bỏ chú thích cuộc gọi thuộc danh sách đóng; không có chú thích nào thì trả lại đúng chuỗi đầu vào."""
    nfc = unicodedata.normalize("NFC", text)
    if not _CALL_ANNOTATION.search(nfc):
        return text
    return _CALL_ANNOTATION.sub(" ", nfc)
