"""Tin nói thẳng "có người nguy hiểm tính mạng", không kể vì sao (kẹt, chảy máu, nước cuốn...).

Ba câu trả lời: ``CO`` (đang nguy hiểm: sàn P1), ``CHUA_RO`` (có nhắc mà không chắc là thật hay đang xảy ra: người trực đọc),
``KHONG``. Không tính: phủ định, giả định, chuyện đã qua, cảnh báo chung, nói quá ("đói sắp chết"), đồ vật, vật nuôi, hoa màu.

Đọc từng câu trên dạng gấp, dấu phẩy giữ lại thành một từ riêng để vế này không lẫn sang vế kia.
"""

from __future__ import annotations

import re
from enum import StrEnum

from cuunan.nlp.normalize import normalize_for_match


class LifeThreat(StrEnum):
    KHONG = "khong"
    CHUA_RO = "chua_ro"
    CO = "co"


_SENTENCE = re.compile(r"[.;!?…\n]+(?=\s|$)")
_KIN = r"(ba|bo|cha|me|ma|ong|cu|noi|ngoai|vo|chong|con|chau|anh|chi|em|be|co|chu|bac|di|cau|mo|thim|toi|tui|minh)"
_WHO = rf"(nguoi|ca nha|nha (em|toi|tui|minh)|gia dinh|dua (nho|be)|hoc sinh|benh nhan|{_KIN})"

# Nói về tính mạng, sự sống: không cần biết là ai
_GRAVE = (
    r"(nguy hiem( (den|toi|ve|cho))? (tinh mang|mang song)"
    r"|(tinh mang|mang song|tinh menh)( \w+){0,6} (de doa|nguy kich|nguy cap|nguy hiem|nguy ngap|lam nguy|mong manh|nhu treo soi toc)"
    r"|mang nguoi( \w+){0,3} (de doa|nguy hiem|nguy cap)|nguy hiem chet nguoi"
    r"|de doa( (den|toi))? (tinh mang|mang song)|nguy kich|nguy cap|thap tu nhat sinh"
    r"|(can ke|ke ben|can|doi mat voi)( voi)? cai chet|cai chet (can ke|den gan)"
    r"|(life|lives)( \w+){0,2} in danger|life threatening|fighting for (his|her|their|my) life|critical condition)"
)
# Nói về cái chết: nhiều câu nói quá, nên còn phải xem chủ ngữ và từ đứng quanh
_DYING = (
    r"((sap|gan|sap sua|toi luc|cho) chet( (het|ca nha|ca lu|toi noi|mat))?|(sap|gan) (bo mang|tat tho|mat mang)"
    r"|(khong|kho|chang)( (con|the|co|ai))* song (noi|sot|duoc|qua)|song khong (noi|duoc)|khong (con )?qua khoi"
    r"|(khong|kho)( (biet|the|co))? qua (noi|duoc|khoi) (dem|toi|con|sang|hom) (nay|mai|nguy)"
    r"|(khong|het)( (con|the))* (cam cu|tru|cam cu)( (noi|duoc))( nua)?"
    r"|(la|chac|se|coi chung|thi|khong|khong kip)( (?!(may|dien|doi|cay|lua|ai)\b)\w+){0,4}"
    r" (chet (het|mat|nguoi|ca nha|ca lu|ca dam)|mat mang|bo mang)|se chet"
    r"|(going|about) to die|(is|are|am) dying|will die)"
)

_NEGATED = re.compile(
    # "chưa qua cơn nguy kịch" là vẫn nguy kịch; "trôi hết nguy hiểm tính mạng" là hai vế gõ liền
    r"(\b(khong|chua|chang|dau co)|(?<!chua )(?<!khong )\b(thoat|thoat khoi|qua con|qua giai doan|qua khoi con|khoi con)"
    r"|(^|, |\b(da|gio|cung|nay|em|me|ba|ong|con|may qua) )het)"
    rf"( (con|co|bi|he|ai|gi|phai|may|cam thay|den muc|toi muc|den noi|toi noi|gay|nguoi nao|nguoi|con nao))* {_GRAVE}"
)
# "Không ai tới thì chết hết", "chậm chút nữa là chết người": điều kiện là không được cứu, tức là đang nguy hiểm
_IF = re.compile(
    r"\b(neu|ngo nho|gia su|gia dinh la|truong hop|mot khi|phong khi|de phong|luc do|khi do|sau nay)\b|\blo( \w+){1,6} thi\b"
)
_IF_ACCENTED = re.compile(r"\blỡ\b")
_IF_NOT_RESCUED = re.compile(
    r"\bkhong( co)?( ai| nguoi| doi| ghe| duoc)?( \w+)? (toi|den|cuu|giup|vo|kip)\b"
    r"|\bkhong (co|duoc)( \w+)? (ai|ghe|doi|thuoc|oxy|oxi|y te|bac si|cap cuu|di vien)\b|\b(cham|tre|lau)( \w+){0,3} (nua|la|thi)\b"
)
_LONG_AGO = re.compile(
    r"\b(nam (ngoai|truoc|kia|roi|(19|20)?\d\d)|(19|20)\d\d|hoi (nam|nho|xua)|ngay xua|tung|suyt|dot lu truoc|tran lu)\b"
)
_EARLIER = re.compile(
    r"(?<!tu )\b(hom (qua|kia|truoc|no)|toi qua|dem qua|luc (nay|truoc|dau|sang|trua|toi)|khi (nay|hoi|sang|trua|toi)|hoi (nay|sang|trua|chieu|toi|hom)"
    r"|ban nay|ban dau|truoc do|bua (truoc|kia|qua))\b(?! (toi|den) (gio|nay))"
)
_NOW_FINE = re.compile(
    r"\b(gio|nay|chu|hien|bay gio|hien tai)( (da|thi|duoc|cung|moi|tam|deu|het|ca nha))* (an toan|on|khoe|do|duoc cuu|cuu|qua con|binh phuc|binh thuong|tinh lai|hoi phuc)\b"
)
_DOUBT = re.compile(
    r"\b(nghe (noi|dau|bao|don|ke)|hinh nhu|co le|khong biet|chua biet|khong ro|chua ro|khong chac|nghi la|so la|e la|co the|de bi|nguoi ta noi|don la)\b"
)
_ASKED = re.compile(
    rf"\b({_GRAVE}|{_DYING})( (gi|lam|nhieu))? khong( (a|vay|ta|nhi|ha|da|the|moi nguoi))*( ,|$)"
)
# "Mưa nữa là nguy hiểm tính mạng", "nước lên chút nữa là chết hết": chưa tới, nhưng có thể đã sát
_A_LITTLE_MORE = re.compile(r"\b(mua|len|dang|ngap)( \w+){0,3} nua (la|thi)\b")
# Lời khuyên, dự báo: không nói ai đang gặp nạn
_WARNING = re.compile(
    r"\b(canh bao|khuyen cao|can than|dung( \w+)? (di|qua|lai|ra|cho|vo|co)|khong nen|tranh xa|rat nguy hiem|gay nguy hiem|co nguy co|de phong"
    r"|cam( \w+)? (leo|di|qua|lai|vao|vo|tam|boi|cau|cham))\b"
)
# Lời mở đầu gửi nhiều người: tự nó chưa nói đây là cảnh báo chung hay có người đang gặp nạn
_ADDRESS = re.compile(r"\b(thong bao|chu y|luu y)\b")
_PUBLIC = re.compile(
    r"\b(tinh mang|mang song)( \w+){0,3} (nguoi dan|ba con|moi nguoi|con nguoi|nguoi di duong|cac ho|cua dan|nhan dan)\b|\b(nguoi dan|ba con|ho dan)( \w+){0,5} (tinh mang|mang song)\b"
)
_URGENT = re.compile(r"\b(roi|cuu|giup|gap|khan|sos|dang)\b")
_SOMEONE = re.compile(
    rf"\b(someone|somebody|people|person|we|he|she|they|i)\b|\bco( \w+)? (nguoi|em be|be|cu|ba|ong|dua|chau)\b|\b(\d+|hai|ba|bon|may) (nguoi|em|chau|me con|ong ba)\b|\bca nha\b"
    rf"|\b{_KIN} (em|toi|tui|minh|noi|ngoai|con|chau)\b|\b(nha|gia dinh|tui|bon|chung|dam) (em|toi|tui|minh|con)\b"
)

# Nói quá, đồ vật, vật nuôi, hoa màu
# "Đau", "lạnh" không nằm ở đây: đau sắp chết giữa vùng lũ có thể là thật
_FEELING = r"(doi|khat|met|nong|buon|cuoi|chan|nho|lo|so|tuc|ngu|them|xau ho|mac co|oai|on ao|ban)"
_TO_DEATH = r"((sap|gan|muon|toi|den|suyt)( \w+)? chet)"
_THING = (
    r"(heo|lon|ga|vit|trau|meo|tom|cay|lua|ruong|rau|hoa mau|vuon|pin|dien thoai|xe|may bom|may no|may phat|gia suc|gia cam|vat nuoi"
    r"|(con|dan|bay) (bo|cho|ca|de|ngua|chim|ong|vat)|wifi|phone|car|battery|dog|cat|cow|pig)"
)
# giữa đồ vật và "sắp chết" chỉ nhận từ đệm: "heo gà trôi hết nhà em sắp chết" gõ liền là nói về người
_FILLER = r"( nha (em|toi|tui|minh|no|ho))?( (bi|dang|cung|deu|no|nay|het|se|da|cua (em|toi|tui)))*"
# "Sắp chết đói", "đau sắp chết", "lạnh gần chết": có thể nói quá, có thể là thật
_HARDSHIP = re.compile(
    rf"\b(dau|lanh|ret)( (qua|lam|toi|den|muon|nhu|dien))? {_TO_DEATH}|\b{_TO_DEATH} (doi|khat|ret|lanh|cong)\b"
)
_STARVING = re.compile(
    r"\b(\d+|hai|ba|bon|nam|may) (ngay|bua|hom)\b|\bnhin doi\b|\bkhong (co|con) gi (an|bo bung)\b"
)
_FIGURE = re.compile(
    rf"\b{_FEELING}( (qua|lam|toi|den|muon|nhu|dien))? {_TO_DEATH}"
    rf"|\b(dien thoai|laptop|pin)( cua)? (em|toi|tui|minh)( (cung|dang|bi))* {_DYING}|\b{_THING}{_FILLER} {_DYING}|\b{_DYING} (met|nong|cuoi|chim|may|pin|nguon|cay|lua|ruong|rau|hoa|ca|ga|vit|heo|trau|voi)\b"
    r"|\b(loai|dong vat|thuc vat)( \w+){0,3} nguy cap\b|\bkhong song noi voi\b"
)
# "Cây mai của ba tôi úng nước, rụng lá, sắp chết tới nơi", "điện thoại em sắp tắt thở": cả câu nói về đồ vật, cây cối
_THING_SENTENCE = re.compile(
    rf"^(?!.*\b(de trung|do|nga|sap (nha|xuong)|cuon|lat|de|tong|dam|trung|lun|dien giat|bi giat|can|huc|kho tho|bat tinh)\b)(?:\w+ ){{0,3}}?(cay|vuon|lua|ruong|rau|hoa|dien thoai|xe|may bom|may no|pin|thuoc (tru sau|oc))\b"
    rf"(?!.*\b(nguoi|dua|benh nhan)\b)(?!.*\b{_KIN} (sap|gan|dang|cung sap)\b)(?!.*, {_KIN} (em|toi|tui|minh)\b)"
)
_NETWORK = re.compile(r"\b(internet|wifi|3g|4g|song|viettel|vina|mobi|data)\b")
_DEAD = re.compile(
    rf"\b((co|\d+|hai|ba|may)( \w+)? (nguoi|em be|cu|ba|ong)|{_KIN} (em|toi|tui|minh|noi|ngoai))( (da|bi|vua))* chet\b(?! (may|doi|khat|met|cuoi))"
)

# Có chữ nói về sự sống, cái chết của người mà không khớp cách nói nào ở trên: người trực đọc, không tự thành P3
_MENTION = re.compile(
    r"\b(tinh mang|mang song|mang nguoi|chet(?! (cha|me|roi (em|toi) quen|may|tiet|that|tien|nguon|pin)\b)|mat mang|bo mang"
    r"|song (noi|sot|duoc) (qua|toi|den)|nguy (lam|qua) roi|sap khong xong)\b"
)
_THING_DIED = re.compile(
    rf"\b({_THING}( {_THING})*( nha (em|toi|tui|minh|no|ho))?|ca (trong|ngoai|duoi|nuoi|long|be))( (?!{_WHO}\b)\w+){{0,3}} (chet|mat mang)\b"
    r"|\b(thuong|yeu|nho|ghet|me)( \w+){0,2} chet( (mat|di duoc))?\b|\bchet (chim|dam) trong (cong viec|deadline|no|bai)\b"
)
_NOBODY_DIED = re.compile(
    r"\b(khong|chua)( (co|ai|nguoi nao|nguoi|he|bi))+ (nao )?(bi )?(chet|mat mang|thiet mang)\b"
)
_THREAT = re.compile(rf"\b({_GRAVE}|{_DYING})\b")


# Mẫu nào nói về sống chết trong file này cũng cần một trong các chữ này: câu không có thì khỏi dò
_LIFE_WORD = re.compile(
    r"mang|menh|chet|nguy|thap tu|tat tho|song|qua|cam cu|tru|xong|danger|threaten|fighting|critical|dying|die"
)


def _read(sentence: str, whole: str, raw: str) -> LifeThreat:
    if not _LIFE_WORD.search(sentence):
        return LifeThreat.KHONG
    if _THING_SENTENCE.search(sentence):
        return LifeThreat.KHONG
    s = _FIGURE.sub(" qqq ", _NOBODY_DIED.sub(" qqq ", _NEGATED.sub(" qqq ", sentence)))
    hardship = _HARDSHIP.search(s)
    s = _HARDSHIP.sub(" qqq ", s)
    if _NETWORK.search(s):
        s = re.sub(r"\b(sap|gan) mat mang\b", " qqq ", s)
    said = _THREAT.search(s)
    if said is None:
        # người đã chết, đói nhiều ngày giữa vùng lũ: không phải câu nói thẳng, nhưng người trực phải đọc
        starving = _FIGURE.search(sentence) and _STARVING.search(whole)
        if _LONG_AGO.search(s):
            return LifeThreat.KHONG
        if _DEAD.search(s) or starving or hardship:
            return LifeThreat.CHUA_RO
        said = _MENTION.search(_THING_DIED.sub(" ", s))
        general = _WARNING.search(whole) or _PUBLIC.search(s) or _IF.search(s) or _NOW_FINE.search(whole)
        return LifeThreat.CHUA_RO if said and not general else LifeThreat.KHONG
    if (_IF.search(s) or _IF_ACCENTED.search(raw)) and not _IF_NOT_RESCUED.search(s):
        return LifeThreat.KHONG
    if _LONG_AGO.search(s) or _NOW_FINE.search(s[said.end() :]):
        return LifeThreat.KHONG
    if _EARLIER.search(s[: said.start()]) and not re.search(r"\b(gio|nay|chu|hien|van)\b", s[: said.start()]):
        rest = whole[whole.find(said.group(0)) :]
        return LifeThreat.KHONG if _NOW_FINE.search(rest) else LifeThreat.CHUA_RO
    someone = bool(_SOMEONE.search(s))
    urgent = bool(_URGENT.search(s))
    if _A_LITTLE_MORE.search(s) and not _IF_NOT_RESCUED.search(s):
        return LifeThreat.CHUA_RO
    if _DOUBT.search(s[: said.start()]) or _ASKED.search(s):
        return LifeThreat.CHUA_RO
    if not someone and not urgent and not _IF_NOT_RESCUED.search(s):
        warned, addressed, public = _WARNING.search(whole), _ADDRESS.search(whole), _PUBLIC.search(s)
        if warned or (addressed and public):
            return LifeThreat.KHONG
        if addressed or public:
            return LifeThreat.CHUA_RO
    if (
        _PUBLIC.search(s)
        and (_WARNING.search(s) or _ADDRESS.search(s))
        and not re.search(r"\b(cuu|giup|sos)\b", s)
    ):
        return LifeThreat.KHONG
    return LifeThreat.CO


# "Bà con" là người nghe, không phải "bà" và "con" của người gửi
_NEIGHBOURLY = re.compile(r"\bba con\b(?! (em|toi|tui|minh)\b)")


def _fold_keeping_commas(sentence: str) -> str:
    """Gấp từng vế: phần lớn vế đã được ``settled.clauses`` gấp trong cùng lượt đọc nên lấy lại được, khỏi gấp lần nữa."""
    folded = (normalize_for_match(" ".join(part.split())) for part in sentence.split(","))
    return " , ".join(part for part in folded if part)


def life_threat(orig: str) -> LifeThreat:
    """``orig``: bản NFC chữ thường của tin. Câu nặng nhất thắng: một người đã qua nguy hiểm không che người khác."""
    sentences = [
        (_NEIGHBOURLY.sub("moi nguoi", _fold_keeping_commas(s)), s)
        for s in _SENTENCE.split(orig)
        if s.strip()
    ]
    whole = " . ".join(t for t, _ in sentences)
    said = {_read(t, whole, raw) for t, raw in sentences}
    if LifeThreat.CO in said:
        return LifeThreat.CO
    return LifeThreat.CHUA_RO if LifeThreat.CHUA_RO in said else LifeThreat.KHONG


# "Hết nguy kịch rồi", "hôm qua nguy kịch, giờ khỏe rồi": từ cấp cứu "nguy kịch" trong bộ từ vựng nguy hiểm không tính nữa
def without_past_crisis(t: str) -> str:
    """Bỏ "nguy kịch" bị phủ định hoặc đã qua khỏi văn bản dạng gấp ``t`` trước khi dò từ cấp cứu."""
    if "nguy kich" not in t:
        return t
    t = _NEGATED.sub(" ", t)
    said = t.find("nguy kich")
    if said >= 0 and _EARLIER.search(t[:said]) and _NOW_FINE.search(t[said:]):
        t = t.replace("nguy kich", " ", 1)
    return t
