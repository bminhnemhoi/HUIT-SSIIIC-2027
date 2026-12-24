"""Che chữ tự do trước khi ghi nhật ký quyết định (F02 research D6, AC-F02-09, AG6).

Nhật ký chỉ ghi thêm và không xóa được: số điện thoại hay tên người lọt vào lý do của người trực sẽ nằm đó mãi và đi
theo mọi bản xuất. Hàm che chạy TRƯỚC khi băm nên chuỗi băm vẫn hợp lệ. Hàm không bao giờ ném lỗi: lỗi bất ngờ thì thay
cả chuỗi bằng ``[ĐÃ CHE]``, vì từ chối ghi một quyết định còn tệ hơn mất nội dung lý do.

* Ký tự vô hình (``strip_invisible``) bị bỏ trước, rồi mọi dạng số điện thoại mà cổng tiếp nhận
  nhận ra (``redact_phones``) → ``[SĐT]``.
* Tọa độ thô (FR-010 của F02) → ``[TỌA ĐỘ]``: cặp số thập phân vĩ độ, kinh độ có ít nhất ba chữ số sau dấu thập phân
  (dấu chấm hoặc dấu phẩy kiểu Việt), cách nhau bằng dấu phẩy, chấm phẩy hoặc khoảng trắng, kể cả trong đường dẫn bản
  đồ ("?q=12.88912,109.25734", "@12.889,109.257,17z") và kèm "°", chữ bán cầu; và từng thành phần độ-phút-giây
  ("12°53'20.8\"N"). Một số thập phân lẻ ("2.5 m", "1,5m"), giờ, ngày và số có nhóm nghìn ("1.500.000") giữ nguyên.
  Cặp số có đúng ba chữ số sau dấu ("12.500, 15.000") bị che như tọa độ: che thừa trong lý do an toàn hơn để lọt vị trí.
* Tên người: các từ viết hoa chữ đầu đứng liền sau một danh xưng → ``[TÊN]``; giữ danh xưng. "ba Lan" → "ba [TÊN]";
  "ba nguoi" (số ba) giữ nguyên vì chữ sau viết thường. Danh xưng so theo dấu (``is_title``): từ có dấu phải đúng dạng
  có dấu, nên "đi Bệnh viện", "cầu Đà Rằng", "có Lũ", "cũ Tân", "Chủ Tịch" không bị che như tên; từ không dấu ("ba",
  "di", "cau") vẫn tính là danh xưng, vì che thừa trong lý do không dấu an toàn hơn để lọt tên.

Danh sách danh xưng dưới đây rộng hơn danh sách dùng chung ``HONORIFICS_VI`` của ``cuunan.policy.pii_patterns`` một từ
("cậu") và nằm riêng vì gói ``policy`` nạp ``ledger``, nạp ngược lại sẽ thành vòng. ``tests/test_pii_patterns.py`` đỏ khi
danh sách dùng chung có một danh xưng mà nhật ký không che.
"""

from __future__ import annotations

import logging
import re
import unicodedata

from cuunan.nlp.normalize import PiiVault, fold, is_title, redact_phones, strip_invisible

log = logging.getLogger(__name__)

FREE_TEXT_KEYS = ("reason", "note", "resolution_note")
COORD_MASK = "[TỌA ĐỘ]"
NAME_MASK = "[TÊN]"
FAILED_MASK = "[ĐÃ CHE]"

# Một số tọa độ thập phân: 1–3 chữ số, dấu thập phân, ít nhất 3 chữ số; không phải một phần của số lớn hơn: sau nó
# không có CÙNG dấu đó và một chữ số (nhóm nghìn "1.500.000", ngày "19.11.2025"), còn dấu khác thì được (dấu phẩy giữa
# hai số của "12.88912,109.25734"). Có thể kèm "°" và một chữ bán cầu đứng riêng (N, S, E, W, B, Đ, T).
_HEMI = r"(?:\s*°)?(?:\s*[NSEWBĐT](?![^\W\d_]))?"


def _coord_num(sep: str) -> str:
    return rf"-?\d{{1,3}}(?P<{sep}>[.,])\d{{3,}}(?!\d)(?!(?P={sep})\d){_HEMI}"


_COORD_PAIR = re.compile(
    rf"(?<!\d)(?<!\d[.,]){_coord_num('lat_sep')}(?:\s*[,;]\s*|\s+){_coord_num('lon_sep')}"
)
# Một thành phần độ-phút(-giây): "12°53'20.8\"N", "109° 15′ 26″ E". Có phút nên không lẫn với nhiệt độ "30°C".
_COORD_DMS = re.compile(
    r"(?<!\d)\d{1,3}\s*°\s*\d{1,2}(?:[.,]\d+)?\s*['′’](?:\s*\d{1,2}(?:[.,]\d+)?\s*(?:[\"″”]|'')?)?"
    r"(?:\s*[NSEWBĐT](?![^\W\d_]))?"
)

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
    s = _COORD_PAIR.sub(COORD_MASK, s)
    s = _COORD_DMS.sub(COORD_MASK, s)
    s, _ = redact_phones(s, PiiVault())  # cùng bộ nhận số với cổng tiếp nhận; kho tạm, không giữ số nào
    return _redact_names(s)


def redact_free_text(s: str) -> str:
    """Che số điện thoại, tọa độ thô và tên người trong một chuỗi chữ tự do. Không bao giờ ném lỗi."""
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
