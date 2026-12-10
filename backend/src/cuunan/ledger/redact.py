"""Che chữ tự do trước khi ghi nhật ký quyết định (F02 research D6, AC-F02-09, AG6).

Nhật ký chỉ ghi thêm và không xóa được: số điện thoại hay tên người lọt vào lý do của người trực sẽ nằm đó mãi và đi
theo mọi bản xuất. Hàm che chạy TRƯỚC khi băm nên chuỗi băm vẫn hợp lệ. Hàm không bao giờ ném lỗi: lỗi bất ngờ thì thay
cả chuỗi bằng ``[ĐÃ CHE]``, vì từ chối ghi một quyết định còn tệ hơn mất nội dung lý do.

* Ký tự vô hình (``strip_invisible``) bị bỏ trước, rồi số di động (mẫu ``PHONE`` của ``cuunan.nlp.normalize``) và
  số máy bàn (``LANDLINE``) → ``[SĐT]``.
* Tên người: các từ viết hoa chữ đầu đứng liền sau một danh xưng → ``[TÊN]``; giữ danh xưng. "ba Lan" → "ba [TÊN]";
  "ba nguoi" (số ba) giữ nguyên vì chữ sau viết thường. Danh xưng so theo dấu (``is_title``): từ có dấu phải đúng dạng
  có dấu, nên "đi Bệnh viện", "cầu Đà Rằng", "có Lũ", "cũ Tân", "Chủ Tịch" không bị che như tên; từ không dấu ("ba",
  "di", "cau") vẫn tính là danh xưng, vì che thừa trong lý do không dấu an toàn hơn để lọt tên.

Danh sách danh xưng của ``cuunan.policy.pii_patterns`` (nhánh ``feat/goong-geo``) nên thay danh sách dưới khi nhánh
đó đã gộp, để cả hệ thống dùng một định nghĩa.
"""

from __future__ import annotations

import logging
import re
import unicodedata

from cuunan.nlp.normalize import LANDLINE, PHONE, fold, is_title, strip_invisible

log = logging.getLogger(__name__)

FREE_TEXT_KEYS = ("reason", "note", "resolution_note")
PHONE_MASK = "[SĐT]"
NAME_MASK = "[TÊN]"
FAILED_MASK = "[ĐÃ CHE]"

_HONORIFICS = frozenset(
    unicodedata.normalize("NFC", w)
    for w in ("ông", "bà", "anh", "chị", "cô", "chú", "bác", "em", "cháu", "cụ", "dì", "mợ", "thím", "cậu")
)
_HONORIFICS_PLAIN = frozenset(fold(w) for w in _HONORIFICS)
_WORD = re.compile(r"\w+", re.UNICODE)
_MAX_NAME_WORDS = 4  # họ, tên đệm, tên: "bà Nguyễn Thị Lan"


def _redact_names(s: str) -> str:
    words = list(_WORD.finditer(s))
    spans: list[tuple[int, int]] = []
    i = 0
    while i < len(words):
        if not is_title(words[i].group(), _HONORIFICS, _HONORIFICS_PLAIN):
            i += 1
            continue
        j = i + 1
        while (
            j < len(words)
            and j - i <= _MAX_NAME_WORDS
            and words[j].group()[0].isupper()
            and s[words[j - 1].end() : words[j].start()].isspace()  # cùng cụm, không qua dấu câu hay "[SĐT]"
        ):
            j += 1
        if j > i + 1:
            spans.append((words[i + 1].start(), words[j - 1].end()))
        i = max(j, i + 1)
    for start, end in reversed(spans):
        s = s[:start] + NAME_MASK + s[end:]
    return s


def _redact(s: str) -> str:
    # Bỏ ký tự vô hình TRƯỚC khi che, cùng thứ tự với cổng tiếp nhận và POL-003: "0900\u200b000123" hay số gõ bằng
    # emoji phím số (chữ số + U+FE0F + U+20E3) không còn lọt qua mẫu SĐT vào nhật ký không xóa được.
    s = strip_invisible(s)
    s = PHONE.sub(PHONE_MASK, s)
    s = LANDLINE.sub(PHONE_MASK, s)
    return _redact_names(s)


def redact_free_text(s: str) -> str:
    """Che số điện thoại và tên người trong một chuỗi chữ tự do. Không bao giờ ném lỗi."""
    try:
        return _redact(s)
    except Exception:
        log.exception("che chữ tự do lỗi; thay cả chuỗi")
        return FAILED_MASK


def redact_payload(payload: dict) -> dict:
    """Bản sao payload với các khóa chữ tự do (``FREE_TEXT_KEYS``) đã che; khóa khác giữ nguyên."""
    out = dict(payload)
    for key in FREE_TEXT_KEYS:
        value = out.get(key)
        if isinstance(value, str) and value:
            out[key] = redact_free_text(value)
    return out
