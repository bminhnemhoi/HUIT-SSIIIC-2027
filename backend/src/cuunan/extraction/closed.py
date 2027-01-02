"""Ca đã xong hay còn mở: chuyện đã qua, lời nhờ đã rút lại, tin đồn, diễn tập.

Hai việc:

- ``open_part``: bỏ các câu không kể nguy hiểm của lúc này ("bài 6 người trên mái là chuyện hôm 27, xong lâu rồi", "Diễn tập:
  ...", "ai cần di dời người già thì nhắn nhóm") trước khi bộ quy tắc dò nguy hiểm. Trong câu có dấu hiệu còn đang gặp nạn
  ("vẫn", "còn 2 người", "chưa ai tới") thì giữ nguyên câu.
- ``closing_signals``, ``someone_still_in_danger``: tin vừa có từ nguy hiểm vừa báo đã xong thì đọc xem ai đã xong. Không tách được
  hai phần thì giữ mức cao hơn (eval/HUONG-DAN-GAN-NHAN.md). Sự vụ đã là P1 vẫn chỉ người trực mới hạ (I3), ở đây không đụng.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Callable

from cuunan.nlp.normalize import normalize_for_match

_SENTENCE = re.compile(r"(?<=[.;!?…])\s+|\n+")
_HAS_ACCENT = re.compile(r"[^\W\x00-\x7f]")

# Còn đang gặp nạn, còn người: câu có các từ này không bao giờ bị bỏ
_STILL = re.compile(
    r"\b(van|dang|chua|gio lai|nay lai|lai bi|(?<!bai )(?<!tin )(?<!vu )(?<!ca )cuu)\b"
    r"|\bcon (ket|mac ket|nguoi|so|o|\d+|mot|hai|ba|bon|nam|may|nhieu|vai|ai)\b"
)
_TOPIC = re.compile(
    r"\b(bai|tin|vu|chuyen|video|clip|hinh|hinh anh|anh nay|ca(?! (nha|no|lang|xom|thon|ap|hai|ba|dem|ngay|bon|may)))\b"
)
_OVER = re.compile(
    r"\bla (chuyen|tin|bai|hinh|anh|video|clip)( cua)? (hom|bua|tuan|thang|nam|dot|hoi|dem|tran)( \w+)? "
    r"(\d+|truoc|qua|kia|roi|ngoai|nao|xua)\b"
    r"|\b(xong|giai quyet|cuu)( \w+)? lau roi\b"
)
# "xong rồi" một mình chỉ nói về bài hay ca khi có chữ đó ở trước ("bài 3 người kẹt... giải quyết xong rồi")
_DONE_TOPIC = re.compile(r"\b(xong|xong xuoi|giai quyet|xu ly|ket thuc)( \w+)? roi\b")
_OLD = re.compile(
    r"\b(?:bài|tin|video|clip|hình|ảnh)(?:\s+\w+){0,5}\s+(?:cũ|năm\s+ngoái|năm\s+trước)\b"
    r"|\btin\s+(?:đồn|giả|vịt|bịa|sai)\b|\bđồn\s+(?:bậy|nhảm|thổi)\b|\bkhông\s+có\s+thật\b|\btin (?:don|vit) (?:bay|nham|thoi)\b"
)
_DRILL = re.compile(
    r"\bdiễn\s+tập\b|\bdien tap\b|\bgiả\s+định\b|\btin\s+(?:thử|test)\b|\btập\s+huấn\b|\bkịch\s+bản\s+(?:tập|diễn)\b"
)
# "Đang diễn tập thì có người bất tỉnh": chuyện xảy ra giữa buổi tập là chuyện thật
_DURING_DRILL = re.compile(
    r"\b(?:đang|giữa|lúc|dang|giua|luc)(?: \w+)? (?:diễn tập|dien tap|tập huấn)(?: \w+){0,3} (?:thì|thi|mà)\b"
)
# "không điều xe thật", "không có người bệnh thật": nói rõ là không thật
_NOTHING_REAL = re.compile(r"\bkhông (?:có|điều|đưa|gọi|dùng)(?: (?!tập|diễn)\w+){1,3} (?:thật|thiệt)\b")
_REAL = re.compile(
    r"(?<!có )(?<!phải )(?<!có ca )\b(?:thật|thiệt)\b|\b(?:khong|không|chẳng|đâu)\s+(?:phải|phai|co phai|có\s+phải|la|là)\b|\bxay ra that\b"
)
# Mọi mẫu của ``_OVER`` và ``_DONE_TOPIC`` đều cần một trong các từ này: câu không có thì khỏi gấp từng từ (bước chậm nhất)
_MAYBE_OVER = re.compile(r"\b(la|xong|giai quyet|cuu|xu ly|ket thuc)\b")
# "Ai cần di dời người già thì nhắn vị trí cho nhóm": lời mời của người đi giúp, không phải ca của người gửi
_OFFER = re.compile(
    r"\b(ai|nha nao|ho nao|nguoi nao|ba con nao|ba con|nha ai)( \w+){0,2} (can|muon|co nhu cau|gap kho)( \w+){0,14}"
    r" (nhan|goi|lien he|inbox|ib|bao|dang ky|de lai|cmt|comment|alo)\b"
)
_OWN_CASE = re.compile(
    r"\b(nha|gia dinh|ba|me|ma|con|vo|chong|ong|xom) (em|toi|tui|minh|con|chau)\b|\b\d+ (nguoi|ho|chau|cu|em)\b|\b(cuu (voi|em|toi|tui))\b"
)


def _fold_by_word(raw: str) -> tuple[list[re.Match[str]], str, list[int]]:
    """Các từ của ``raw``, dạng gấp ghép lại từ các từ đó, và vị trí ký tự trong dạng gấp -> thứ tự từ."""
    words = list(re.finditer(r"\w+", raw))
    at: list[int] = []
    t = ""
    for k, w in enumerate(words):
        f = normalize_for_match(w.group(0)) or "_"
        at += [k] * (len(f) + 1)
        t += f + " "
    return words, t, at


def _without_old_story(raw: str) -> str:
    """Bỏ trong một câu đoạn từ chữ "bài", "tin", "vụ"... tới chỗ nói chuyện đó đã xong. Phần đứng trước và sau giữ nguyên.

    "bài 6 người trên mái là chuyện hôm 27" mất cả đoạn; "nhà em 5 người trên mái bài hôm qua xong rồi" (gõ liền không dấu câu)
    chỉ mất bốn chữ cuối."""
    folded = normalize_for_match(raw)
    if not _MAYBE_OVER.search(folded) and not _OLD.search(raw):
        return raw
    if _STILL.search(folded) or _REAL.search(raw):
        return raw
    words, t, at = _fold_by_word(raw)
    topics = [at[m.start()] for m in _TOPIC.finditer(t)]
    ends: list[tuple[int, int, bool]] = [
        (at[m.start()], at[m.end() - 1], rx is _DONE_TOPIC)
        for rx in (_OVER, _DONE_TOPIC)
        for m in rx.finditer(t)
    ]
    for m in _OLD.finditer(raw):
        inside = [k for k, w in enumerate(words) if w.start() >= m.start() and w.end() <= m.end()]
        ends.append((inside[0], inside[-1], False))
    gone: set[int] = set()
    for first, last, needs_topic in ends:
        topic = max((k for k in topics if k < first), default=None)
        if topic is None and needs_topic:
            continue
        gone |= set(range(first if topic is None else topic, last + 1))
    if not gone:
        return raw
    out, pos = "", 0
    for k in sorted(gone):
        out += raw[pos : words[k].start()]
        pos = words[k].end()
    return out + raw[pos:]


def open_part(orig: str) -> str:
    """``orig`` (NFC chữ thường) đã bỏ các vế chuyện đã xong, tin cũ, tin đồn, và các câu diễn tập, lời mời giúp."""
    parts = [p for p in _SENTENCE.split(orig) if p.strip()]
    kept: list[str] = []
    drill = False
    for k, raw in enumerate(parts):
        if (
            _DRILL.search(raw)
            and not _REAL.search(_NOTHING_REAL.sub(" ", orig))
            and not _DURING_DRILL.search(raw)
        ):
            drill = drill or k == 0  # "Diễn tập: ..." ở đầu tin là nói về cả tin
            continue
        t = normalize_for_match(raw)
        if drill or (_OFFER.search(t) and not _OWN_CASE.search(t)):
            continue
        kept.append(_without_old_story(raw))
    return orig if kept == parts else "\n".join(k for k in kept if k.strip())


# Ba loại dấu hiệu đã xong, dò trên dạng gấp đã bỏ các cụm "không an toàn" (rules._safe_text). "Đã báo lên uỷ ban", "đã nhắn
# tới trưởng thôn" không phải người đã được đưa đi, nên giữa "đã" và hướng đi chỉ nhận động từ đưa đi và người.
_CARRY = r"(dua|cho|cong|khieng|cang|ruoc|don|bong|be|diu|chuyen|di|chay|boi|loi|so tan|di doi|doi|cuu)"
_WHO = r"(ca nha|ca|het|ba|me|ma|bo|cha|ong|cu|noi|ngoai|em|chau|con|vo|chong|anh|chi|co|chu|bac|di|be|nguoi|toi|tui|\d+|hai|bon)"
_PLACE = (
    r"(benh vien|phong benh|phong cap cuu|vien|tram y te|tram xa|truong(?! (thon|ban|ap|nhom|xom|to|cong an|phong|doan|doi))"
    r"|nha van hoa|hoi truong|uy ban|tru so|nha tho|nha cong dong|diem (tranh|so tan|tru)|cho cao|cho kho|noi kho"
    r"|nha (hang xom|ba con|hai tang|cao tang|nguoi quen)|doanh trai)"
)
_TO = r"(vao|vo|len|qua|ra|toi|den|sang|xuong|ve)"
_SIGNALS: dict[str, re.Pattern[str]] = {
    "da_dua_di": re.compile(
        rf"\b(da|vua|moi)( (duoc|{_CARRY}|{_WHO}))* {_TO}( \w+)? {_PLACE}\b"
        rf"|\b(da|vua|moi)( (duoc|{_CARRY}|{_WHO}))* (len|xuong) (ghe|xuong|thuyen|ca no|xe)\b"
        rf"|\b(da|vua|moi)( (duoc|{_CARRY}|{_WHO}))* (vao|vo|len) bo\b"
        rf"|\b{_CARRY}( \w+){{0,6}} {_TO}( \w+){{0,2}} {_PLACE}( \w+){{0,6}} roi\b"
        rf"|\b(dua|cho|cong|khieng|cang)( \w+){{0,6}} (vien|cap cuu|benh vien) (roi|xong)\b"
    ),
    "khong_can_nua": re.compile(
        r"\bkhong can( \w+){0,4} (ghe|xuong|thuyen|ca no|xe|doi|cuu ho|ai|toi|den|vo|vao|cuu|giup|ho tro)( \w+){0,4} nua\b"
        r"|\b(khoi|dung)( can| phai)? (vo|vao|toi|den|qua|cuu|dua|ghe|xe|ca no)( \w+){0,4} nua\b"
        r"|\bkhoi( can| phai)? (vo|vao|toi|den|qua|cuu)( \w+){0,2} (nghe|nha|nghen)\b"
        r"|\b(hủy|huỷ|rut|rut lai)( \w+){0,2} (yeu cau|loi nho|loi keu|cau cuu|bao tin|tin bao|tin nho)\b"
        r"|\b(?<!anh )(?<!chu )(?<!em )(?<!bac )(?<!ong )(?<!ban )(?<!thang )huy (yeu cau|loi nho|cau cuu|bao tin|tin bao)\b"
        r"|\bquay (dau|xe|ghe)( \w+){0,4} nhuong\b|\bnhuong( ghe| xe| doi)?( cho| qua)? (ca|nha|ho|nguoi|cho) khac\b"
    ),
    "da_on": re.compile(
        r"\b(?<!lam )(?<!cam )(?<!doi )(?<!mang )on( (dinh|ca|het))? (roi|lai|ca|thoi|a|nha|nghe)\b"
        r"|\b(ba|ong|me|ma|be|chau|cu|no|bon em|tui em) on\b(?!( \w+)? (ao|dinh))"
        r"|\b(an toan|binh an|khong sao|khoe)( ca| het| lai)? (roi|ca|het)\b|\bngu ngon\b"
    ),
}


def closing_signals(t_safe: str) -> set[str]:
    """Các loại dấu hiệu đã xong có trong tin: đã được đưa đi, không cần nữa, đã ổn. "Cảm ơn" không phải dấu hiệu."""
    return {name for name, rx in _SIGNALS.items() if rx.search(t_safe)}


_PRESENT = re.compile(r"\b(van|hien|dang|chua|con (ket|mac ket|\d+|mot|hai|ba|bon|nam|may))\b")
_EARLIER = re.compile(
    r"\b(hom (qua|kia|truoc|no|bua)|toi (qua|hom qua)|dem (qua|hom qua)|khi (nay|hoi|toi|chieu|sang|khuya)|hoi (nay|sang|trua|chieu|toi|hom|dem|khuya|do)"
    r"|luc (nay|truoc|do|dau)|bua (truoc|kia|qua)|truoc do|hom \d+|sang (nay|ni|som)|trua (nay|ni)|ban nay|ban dau|tu (khuya|sang|dem))\b"
)
_NOW_DIFFERENT = re.compile(r"\b(gio|chu|nay|hien|bay gio)( \w+){0,3} (da|duoc|on|an toan|khoe|xong)\b")
_EVERYONE = re.compile(
    r"\b(ca nha|ca hai|ca ba|moi nguoi|tat ca|ai cung|(du|het) (ca )?(\d+|nguoi|roi)|toan bo|het roi|ca roi|ca \d+)\b"
)
# Người được nhắc tới, đọc trên bản có dấu ("ba" không dấu còn là "bà"). Bỏ người đi giúp và danh xưng chỉ chủ sở hữu.
_HELPERS = re.compile(
    r"\b(?:mấy|các|hai|may|cac)\s+(?:anh|chú|bác|chu|bac)\b(?:\s+em)?|\banh\s+(?:em|dân\s+quân|bộ\s+đội|công\s+an)\b"
)
_KIN = re.compile(
    r"(?<!nhà )(?<!nha )(?<!của )(?<!cua )(?<!nuoc )\b(bố|ba|cha|tía|bo|tia|mẹ|má|mạ|me|ông|ong|bà|chồng|chong|vợ|vo|con|cháu|chau|anh|chị|chi"
    r"|bé|be|dì|chú|bác|cậu|mợ|thím)\b(?:\s+(?:của\s+)?(?:tôi|tui|em|con|cháu|mình|anh|chị|nội|ngoại|toi|minh|noi|ngoai))?"
)
_SAME_KIN = {
    "ba": "bo",
    "bố": "bo",
    "cha": "bo",
    "tía": "bo",
    "tia": "bo",
    "mẹ": "me",
    "má": "me",
    "mạ": "me",
    "bé": "con",
}
_SPEAKER = re.compile(
    r"\b(?:em|tôi|tui|mình|toi|minh)\s+(?:đã|da|được|duoc|ổn|on|khỏe|khoe|an|vô|vo|lên|len|đang|dang|kẹt|ket|bị|bi|ngồi|ngoi|trên|tren)\b"
)
_ANYONE = re.compile(
    r"\b(nguoi|dua|em be|be|hoc sinh|benh nhan|cu|ho|hang xom|me con|cha con|ba chau|vo chong|sinh vien|cong nhan)\b"
)
# Câu báo xong nói về hàng xóm, đội khác: không phải người trong tin
_NEIGHBOURS = re.compile(
    r"(?<!qua nha )(?<!sang nha )(?<!den nha )(?<!toi nha )(?<!\bo nha )(?<!ve nha )\b(hang xom|xom (ben|duoi|tren)|(may )?nha (kia|ben canh|ben|khac)|nguoi ta|(may |cac )?(doi|doan|nhom) (khac|kia|ban|cuu ho|cuu tro|cuu nan|tu thien))\b"
    r"(?!( \w+)? (da |vua |moi )?(cho|dua|cong|khieng|don|ruoc|truoc)\b)"
)
_GROUP = re.compile(
    r"\b(ca nha|moi nguoi|(vo chong|me con|cha con|ba chau|ong ba|anh em|chi em)|tui (em|toi)|bon (em|toi))\b"
)
_NEIGHBOURLY = re.compile(r"\b(?:bà|ba)\s+con\b(?!\s+(?:em|tôi|tui|mình|toi|minh)\b)")


# Người mở đầu một vế báo xong gõ liền, không dấu phẩy: "... trên mái | hàng xóm đã an toàn", "... cuốn trôi | má em đã vào viện"
_WHO_THEN_DONE = re.compile(
    r"\b(?<!qua nha )(?<!sang nha )(?<!den nha )(?<!toi nha )(?<!\bo nha )(hang xom|(may |cac )?(doi|doan|nhom|nha) (khac|kia|ban)|nguoi ta"
    r"|(ba|bo|cha|me|ma|ong|cu|vo|chong|con|chau|anh|chi|em|be|co|chu|bac|di|cau)( (em|toi|tui|minh|noi|ngoai|con|chau))?|\d+ (nguoi|dua|be|em|cu))"
    r"(?=( \w+)? (da|vua|moi|duoc|on|an toan|khoe|binh an|khong sao)\b)"
)
_TRAILING = 3  # "rồi", "hết rồi", "cả rồi" đi sau câu báo xong


def clauses_without_commas(raw: str, says_done: Callable[[str], bool]) -> list[str]:
    """Tách một vế gõ liền thành phần kể nguy hiểm và phần báo xong, cắt ngay trước người mà phần báo xong nói tới.

    Không tìm thấy người nào đứng ngay trước câu báo xong thì trả nguyên vế: cùng một chủ ngữ."""
    words, t, at = _fold_by_word(raw)
    cuts: set[int] = set()
    limit = len(words)
    # từ cuối tin ngược lên: người đứng gần câu báo xong nhất là chủ ngữ, không phải "em bé" ở đầu tin
    for m in reversed(list(_WHO_THEN_DONE.finditer(t))):
        k = at[m.start()]
        end = next(
            (
                e
                for e in range(k + 2, min(k + 14, limit) + 1)
                if says_done(raw[words[k].start() : words[e - 1].end()])
            ),
            None,
        )
        if end is None:
            continue
        for _ in range(_TRAILING):
            if end < limit and normalize_for_match(words[end].group(0)) in ("roi", "het", "ca"):
                end += 1
        cuts |= {k, end}
        limit = k
    edges = [0, *(words[c].start() for c in sorted(cuts) if 0 < c < len(words)), len(raw)]
    return [p for a, b in itertools.pairwise(edges) if (p := raw[a:b]).strip()]


# Gõ không dấu thì "ba" là bố hay bà, "ma em" là má em hay mà em, "di em" là dì em hay đi em: không biết được
_UNSURE_KIN = re.compile(r"\b(ma|di|co|chu|bac|cau|mo|thim|cu) (em|toi|tui|minh)\b")


def _kin(orig: str) -> set[str]:
    orig = _HELPERS.sub(" ", _NEIGHBOURLY.sub(" ", orig))
    who: set[str] = {_SAME_KIN.get(k, k) for k in map(str, _KIN.findall(orig))}
    return who | ({"toi"} if _SPEAKER.search(_KIN.sub(" , ", orig)) else set())


def someone_still_in_danger(
    danger: str, closing: str, count_danger: int | None, count_closing: int | None
) -> bool:
    """``danger``: các vế kể nguy hiểm; ``closing``: các vế báo đã xong. Còn ai đang gặp nạn mà câu báo xong không nói tới không?

    "Bố vẫn kẹt trên mái, mẹ đã được cứu", "3 đứa nhỏ kẹt trong nhà, bà đã lên trạm y tế", "6 người trên mái, mới đưa 4 người vào
    bờ": còn. "Hôm qua kẹt trên mái, giờ đã an toàn", "bà 92 tuổi đã được cáng xuống thuyền": không."""
    t_danger, t_closing = normalize_for_match(danger), normalize_for_match(closing)
    if count_danger and count_closing and count_closing < count_danger:
        return True
    if _NEIGHBOURS.search(t_closing):
        return True
    who, whom = _kin(danger), _kin(closing)
    if who and whom and not who & whom:
        return True
    if _EVERYONE.search(t_closing):
        return False
    if whom and not who:
        return True
    present = bool(_PRESENT.search(t_danger)) and not _EARLIER.search(t_danger)
    return present and not _NOW_DIFFERENT.search(t_closing)


def closing_covers(danger: str, closing: str, count_danger: int | None) -> bool:
    """Có căn cứ rằng câu báo xong nói về chính những người đang gặp nạn: cùng một người, cả nhà, hoặc lúc trước và bây giờ.

    Không có căn cứ thì không đóng ca, kể cả khi không thấy điều gì trái lại."""
    t_danger, t_closing = normalize_for_match(danger), normalize_for_match(closing)
    if _NEIGHBOURS.search(t_closing):
        return False
    who, whom = _kin(danger), _kin(closing)
    if not _HAS_ACCENT.search(danger + closing) and (
        "bo" in who | whom or _UNSURE_KIN.search(f"{t_danger} . {t_closing}")
    ):
        return False
    if who - whom - {"toi"} and not _EVERYONE.search(t_closing):
        return False  # "ông với mẹ kẹt trong nhà, mẹ đã ra được rồi"
    if ((count_danger or 0) >= 2 or _GROUP.search(t_danger)) and whom and not _EVERYONE.search(t_closing):
        return False  # "cả nhà 4 người trên gác", chỉ nói mẹ đã vào viện
    earlier_then_now = bool(_EARLIER.search(t_danger) and _NOW_DIFFERENT.search(t_closing))
    return bool(who & whom) or bool(_EVERYONE.search(t_closing)) or (earlier_then_now and not whom)
