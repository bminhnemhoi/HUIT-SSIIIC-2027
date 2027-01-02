"""Phần chữ do chính người gửi viết, bỏ chữ do máy hay nút bấm viết hộ.

Bước gộp trùng và đếm nguồn so chữ của hai tin để đoán có phải cùng một hộ. Hai hộ khác nhau cùng bấm nút "Mắc kẹt,
không ra được", hoặc cùng gửi tin thoại mà hệ thống ghi "[Tin thoại không tải được]", có chữ giống hệt nhau mà không nói
gì về hộ. Tính các chữ đó là bằng chứng thì hai hộ thành một sự vụ và một hộ bị bỏ sót.
"""

from __future__ import annotations

import re

# Nút "thêm nhanh tình huống" của biểu mẫu người dân (``QUICK`` trong web/src/components/citizen-portal.tsx)
QUICK_PHRASES = (
    "Nước lên tới mái",
    "Mắc kẹt, không ra được",
    "Có người già, trẻ nhỏ",
    "Có người bị thương",
)
# Câu máy ghi hộ khi người dân chỉ gửi vị trí hay ảnh (``CALL_VI`` trong web/src/lib/citizen-message.ts)
WORDLESS_PHRASE = "Cần cứu hộ"
# Nhãn máy ghi: "[SĐT]", "[Vị trí ghim]", "[Tin thoại không tải được]"
_LABEL = re.compile(r"\[[^\[\]]*\]")
# Chỉ bỏ khi cụm từ đứng thành một câu riêng, như nút bấm viết ra; "Nước lên tới mái nhà ông Tư" là lời người gửi
_QUICK = re.compile(
    rf"(?:^|(?<=[.!?\n])|(?<=[.!?\n]\s))(?:{'|'.join(map(re.escape, (*QUICK_PHRASES, WORDLESS_PHRASE)))})\s*(?:[.!?\n]|$)"
)


def own_words(text: str) -> str:
    """Lời của chính người gửi trong tin; rỗng khi tin chỉ có nhãn của hệ thống hay câu bấm sẵn."""
    said, n = _LABEL.sub(" ", text).strip(), 1
    while n:  # bỏ một câu bấm sẵn xong thì câu ngay sau nó mới đứng đầu câu
        said, n = _QUICK.subn(" ", said)
        said = said.strip()
    return said
