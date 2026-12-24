"""Bản ghi cuộc gọi tổng hợp đã phiên âm sẵn (F20, GĐ0).

Chú thích của tổng đài mô tả cuộc gọi, không phải lời người gọi: "[Cuộc gọi bị ngắt sau 37 giây]" hay "(ngắt quãng)"
gấp thành "ngat" và từng sinh ``cap_cuu_y_te`` cho S1-0008, S1-0022. Bộ quy tắc bỏ các chú thích này trước khi so khớp;
văn bản lưu không đổi.

Danh sách ĐÓNG theo ``specs/020-voice-intake/contracts/transcript-format.md`` mục 2. Không thuộc danh sách thì giữ
nguyên: "[Cuộc gọi kéo dài …; gọi lại không liên lạc được]" mang thông tin mất liên lạc, "[Tổng đài viên giữ máy …]",
"[Cuộc gọi tiếp tục …]", "(giọng người lớn tuổi)", mọi lời "TĐV:" và "NG:". Thêm một mục vào danh sách cần kiểm thử
chứng minh không tin nào khác của S1 đổi kết quả trích xuất (``tests/test_voice_intake.py``).

GĐ1 (T020, research R10): ``read_turns`` đọc câu hỏi có/không của tổng đài viên cùng câu trả lời của người gọi. "Có ai bị
thương không?" chỉ là báo nguy hiểm khi người gọi xác nhận.
"""

from __future__ import annotations

import re
import unicodedata

from cuunan.domain.models import Speaker

# So khớp trên dạng NFC, không phân biệt hoa thường. Dấu nhiễu phải đứng riêng trong ngoặc: "(mất tín hiệu từ sáng)" là
# lời người gửi, không bị bỏ.
_NOISE_MARK = r"\(\s*(?:ngắt quãng|tiếng ồn|nhiễu|mất tín hiệu|tín hiệu chập chờn)\s*\)"
NOISE_MARK = re.compile(_NOISE_MARK, re.IGNORECASE)
_CALL_ANNOTATION = re.compile(
    rf"\[(?:bản ghi cuộc gọi|cuộc gọi bị ngắt|cuộc gọi kết thúc)\b[^\]\n]*\]|{_NOISE_MARK}",
    re.IGNORECASE,
)


def strip_call_annotations(text: str) -> str:
    """Bỏ chú thích cuộc gọi thuộc danh sách đóng; không có chú thích nào thì trả lại đúng chuỗi đầu vào."""
    nfc = unicodedata.normalize("NFC", text)
    if not _CALL_ANNOTATION.search(nfc):
        return text
    return _CALL_ANNOTATION.sub(" ", nfc)


_TURN = re.compile(r"[ \t]*(TĐV|NG)\b[ \t]*(?:\([^)\n]*\))?[ \t]*:", re.IGNORECASE)
_SENTENCE = re.compile(r"[^.?!…\n]+[.?!…]*\s*")
# Câu hỏi có/không: "không" hoặc "chưa" ở cuối câu, có thể thêm tiếng thưa gọi hay một vế dặn ("…, chị nói rõ giúp em")
_YES_NO = re.compile(
    r"[\s,]{1,3}(?:không|chưa)"
    r"(?:\s+(?:ạ|vậy|hả|ha|nghe|nè|hen|ơi|mấy|anh|chị|em|ông|bà|cô|chú|bác|cụ|con)){0,3}"
    r"(?:\s*,(?:(?!không|chưa)[^,.?!…]){1,40})?\s?[?.!…]*$"
)
_SUGGESTED = re.compile(r"\b(?:phải|đúng)$")  # "… phải không?", "… đúng không?"
# Câu trả lời, sau khi bỏ tiếng thưa ("dạ", "anh ơi")
_LEAD = re.compile(r"^(?:(?:dạ|à|alo|thưa|anh|chị|em|con|cô|chú|bác|ơi|thì|mà)\b[\s,.…]*)+")
_NO = re.compile(
    r"^(?:(?:không|hông|hổng|nỏ|ko|chưa)\b(?! (?:biết|rõ|nghe))|hết\b(?! cả)"
    r"|(?:chẳng|chả|khỏi|đâu có|mô có|làm (?:gì|chi) có)\b|có (?:đâu|mô)\b(?! đó)"
    r"|có (?:ai|gì|chi|bị)\b[^.?!]{0,20}(?<!ở )\b(?:đâu|mô)\b)"
)
# "Không phải là không", "Không... à có": lời sau cùng là có. "Không, mà có bà già" thì vẫn là không.
_YES_AFTER_NO = re.compile(
    r"^(?:không|hông|hổng|đâu) phải (?:là )?(?:không|hông|hổng)\b"
    r"|\b(?:à|ủa|quên|nhầm)\b[\s,.…]*(?:mà )?có(?=\s*(?:[.,!…]|$)| (?:một|hai|\d+) người)"
)
_YES = re.compile(r"^(?:có|rồi|phải|đúng|vâng|ừa?|ừm|ờ|được)\b")
# Đáp bằng chính động từ của câu hỏi: "Bị kẹt không? – Dạ bị", "Tới cổ chưa? – Tới rồi"
_ECHO = re.compile(
    r"^(bị|tới|đến|lên|vô|vào)(?: (?:rồi|đó|nè|luôn|á|hết|anh|chị|em|cô|chú|bác|ơi|ạ))*\s*(?:[.,!…]|$)"
)
_SOMEONE = re.compile(
    r"^(?:(?:\d+|một|hai|ba|bốn|năm|sáu|bảy|tám) (?:người|đứa|cháu|em)|(?:hết )?cả (?:nhà|gia đình|xóm))\b"
)
_ANYONE = re.compile(r"\b(?:ai|người nào)\b")
_HOW_MANY = re.compile(r"\b(?:mấy|bao nhiêu)\b")
_STILL_ALIVE = re.compile(
    r"\b(?:còn|có) (thở|tỉnh)\b(?! (?:oxy|ô xy|máy|dốc|gấp|rít|mệt))|(?<!khó )(?<!ngộp )\b(thở|tỉnh)$"
)
_GET_OUT = re.compile(r"\b(?:ra|thoát)\b[^,.]{0,20}\bđược\b")
# Chưa phải câu trả lời: im lặng, hỏi lại, nghe không ra
_NO_ANSWER = re.compile(r"^\W*$|^[^.!…]*\?|\bkhông nghe\b|\bnói lại\b")
_LESS = re.compile(r"^(?:mới|chỉ) (?:tới|đến|ngang|vô|lên)\b")  # "Nước tới cổ rồi hả? – Mới tới gối"
# Hỏi tin lành ("đã an toàn chưa", "nước rút chưa"): chỉ tính khi người gọi xác nhận trọn vẹn, vì tin lành làm thấp mức
_GOOD_NEWS = re.compile(
    r"\b(?:an toàn|ổn|khỏe|không sao|rút|nước (?:\w+ )?(?:giảm|xuống)|sơ tán|được cứu|cứu được|thoát|ra ngoài"
    r"|(?<!không )(?:ra|lên) được)\b"
)
_BUT = re.compile(r"\b(?:không|chưa|còn|mà|nhưng|kẹt)\b")
_EVERYDAY = re.compile(
    r"\b(?:có|ai|bị|cần|hay|hoặc|nhà|trong|người|nào|mình|được|đã|đang|còn|đến|tới|lên|nước|ông|bà|anh|chị|em|con|mọi"
    r"|các|ở|thì|là|chỗ)\b"
)


def _confirmed(question: str, answer: str, turn: str) -> bool | None:
    """Người gọi xác nhận (True), phủ định (False) hay chưa trả lời rõ (None) một câu hỏi của tổng đài viên."""
    said = _LEAD.sub("", answer.lower().strip())
    after_no = _YES_AFTER_NO.search(said) is not None
    if _NO.search(said) and not after_no:
        return False
    echo = _ECHO.search(said)
    yes = (
        after_no
        or _YES.search(said) is not None
        or (said.startswith("còn") and "còn" in question)
        or (echo is not None and re.search(rf"\b{echo[1]}\b", question) is not None)
    )
    if _GOOD_NEWS.search(question) and not _STILL_ALIVE.search(question):
        return True if yes and not _BUT.search(said) else None
    repeated = set(re.findall(r"\w+", _EVERYDAY.sub(" ", question))) & set(re.findall(r"\w+", said))
    counted = _SOMEONE.search(said) and _ANYONE.search(question) and not _HOW_MANY.search(turn.lower())
    return True if yes or counted or (repeated and not _BUT.search(said)) else None


def _heard_question(sentence: str, answer: str, turn: str) -> str:
    """Câu hỏi của tổng đài viên sau khi đã nghe câu trả lời; câu không phải câu hỏi thì giữ nguyên.

    Câu nêu sẵn sự việc ("Nước tới cổ rồi hả?", "Mấy người bị thương?") được giữ, trừ khi người gọi phủ định hay chưa đáp."""
    asked = sentence.rstrip()
    m = _YES_NO.search(asked.lower())
    if m is None and not asked.endswith("?"):
        return sentence
    question = asked.lower()[: m.start() if m else None]
    said_yes = _confirmed(question, answer, turn)
    if (m is None or _SUGGESTED.search(question)) and said_yes is None and not _GOOD_NEWS.search(question):
        heard = answer.lower().strip()
        said_yes = not (_NO_ANSWER.search(heard) or _LESS.search(_LEAD.sub("", heard)))
    if said_yes:
        return f"{asked[: m.start()]}. " if m else sentence
    if m and said_yes is False:
        if alive := _STILL_ALIVE.search(question):
            return "không còn thở. " if "thở" in alive.groups() else "bất tỉnh. "
        if _GET_OUT.search(question):
            return "không ra được. "
    return " "


def call_lines(text: str) -> list[tuple[Speaker, str]] | None:
    """Các lượt lời (người nói, lời nói) của một bản ghi cuộc gọi; ``None`` khi văn bản không phải bản ghi cuộc gọi."""
    lines = [ln for ln in unicodedata.normalize("NFC", text).split("\n") if ln.strip()]
    heads = [_TURN.match(ln) for ln in lines]
    if not any(heads):
        return None
    out: list[tuple[Speaker, str]] = []
    for ln, head in zip(lines, heads, strict=True):
        if head:
            out.append(("tong_dai_vien" if head[1].upper() == "TĐV" else "nguoi_goi", ln[head.end() :]))
        elif not ln.lstrip().startswith("["):  # dòng trong ngoặc vuông là chú thích của tổng đài
            out.append(("khong_ro", ln))
    return out


def read_turns(text: str) -> str:
    """Bản ghi có lượt "TĐV:": câu hỏi có/không chỉ được giữ, dưới dạng câu kể, khi lượt kế tiếp của người gọi xác nhận;
    câu hỏi nêu sẵn sự việc bị bỏ khi người gọi phủ định hay chưa đáp. Mọi câu khác và mọi lời người gọi giữ nguyên. Không
    có lượt tổng đài viên thì trả đúng chuỗi đầu vào.
    """
    lines = unicodedata.normalize("NFC", text).split("\n")
    heads = [_TURN.match(line) for line in lines]
    if not any(h and h[1].upper() == "TĐV" for h in heads):
        return text
    out: list[str] = []
    answer = ""  # lượt kế tiếp không phải của tổng đài viên; đi từ dưới lên nên lúc nào cũng có sẵn
    for line, head in zip(reversed(lines), reversed(heads), strict=True):
        if head and head[1].upper() == "TĐV":
            turn = line[head.end() :]
            said = "".join(_heard_question(m.group(), answer, turn) for m in _SENTENCE.finditer(turn))
            line = line[: head.end()] + said
        elif line.strip() and not line.lstrip().startswith("["):  # chú thích trong ngoặc vuông thì bỏ qua
            answer = line[head.end() :] if head else line
        out.append(line)
    return "\n".join(reversed(out))
