"""Hết thuốc: khi nào là cấp cứu, khi nào là cần thuốc trong vài giờ (F07 T055, Vai A quyết ngày 25/12 và 30/12/2026).

``LIFE`` (P1): đã hết một thứ mà thiếu nó vài giờ tới vài ngày là nguy tới tính mạng (insulin và thuốc chích tiểu đường, thuốc hen,
động kinh, tim, chống đông, chống thải ghép, dịch lọc, ôxy); lỡ buổi chạy thận; hoặc hết thuốc điều trị bệnh mạn tính mà người bệnh
ĐANG có triệu chứng. Riêng ôxy thì sắp hết cũng là cấp cứu, vì hết bình là hết thở.
``UNSURE`` (người trực đọc): tin nhắc thuốc sống còn và có lời báo hết, nhưng không chắc chữ "hết" nói về thuốc đó.
``SHORT`` (P2): hết thuốc khác, sắp hết, để quên ở chỗ còn quay lại lấy được, trạm hay nhà thuốc hết hàng.

Cách đọc: đổi các chữ mà bỏ dấu là lẫn nhau ("còn" và "con", "cạn" và "cần", "chợ" và "cho") thành ký hiệu riêng TRƯỚC khi bỏ dấu,
gắn nhãn từng tên thuốc và từng chữ báo hết, rồi hỏi: chữ "hết" này nói về thuốc nào, của ai, sau đó đã có người đưa tới chưa.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from enum import IntEnum

from cuunan.extraction.chat_layout import typed_runs
from cuunan.extraction.drugs import COMMON, HEART_OR_PRESSURE, INSULIN, LONG_TERM, OTHER_NAMES, VITAL_NAMES
from cuunan.extraction.medical import shows_symptoms
from cuunan.nlp.normalize import normalize_for_match


class Supply(IntEnum):
    NONE = 0
    SHORT = 1
    UNSURE = 2
    LIFE = 3


_MAYBE = re.compile(
    rf"\b(?:thuoc|lieu|vien|mui|nhan tao|ngam duoi luoi|loc bung|dich loc|dich tham phan|tui dich|tiem|chich|xit|hit|inhaler|meds?|medicines?|medication|pills|ox[yi]\w*|o x[yi]|o2|duong khi|chay than|loc (?:mau|than|mang bung)|tham phan|{VITAL_NAMES}|{OTHER_NAMES})\b"
)

# ---- chữ có dấu mà bỏ dấu là lẫn với chữ khác: đổi trước khi gấp
_KIN = "mẹ má mạ mệ bầm bà ông bố tía vợ chồng cháu bé chị cô chú bác dì cụ cậu mợ thím dượng nội ngoại ổng bả ảnh nó"
_SWAP = {
    "còn": "qcon", "số": "qnum", "dù": "qthough", "bán": "qsell", "bạn": "qai", "quà": "qgoods", "khăn": "qkhan", "hồng": "qai", "khô": "qdry", "cạn": "hết", "chợ": "qcho", "mát": "qmat", "tìm": "qkiem", "tím": "qtim", "hẹn": "qhen", "sập": "qsap", "đã": "qda",
    "hỏng": "hư", "hét": "qqq", "trời": "qqq", "thuộc": "qqq", "họng": "qqq", "chữa": "qchua", "sợ": "qso", "lỡ": "qlo", "họp": "qhop",
    "gan": "qgan", "cá": "qca", "áo": "qao", "gà": "qga", "cỏ": "qgrass", "đồ": "qdo", "dữ": "qdu", "dự": "qdu", "lào": "qlao", "nhớ": "qnho", "dư": "nhieu", "chó": "qdog", "tôi": "qai", "túi": "qtui", "một": "1", "đừng": "qdont", "đúng": "qdung", "dùng": "xai", "chót": "cuối", "chai": "lọ", "bịch": "túi", "chỉ": "qchi",
    "mà": "qma", "trữ": "san", "cứ": "qcu", "cũ": "qcu", "nói": "qnoi", "nơi": "qnoi", "ngoài": "qngoai", "vô": "vào", "vỡ": "hư", "bể": "hư", "bò": "qbo", "òi": "rồi", "rùi": "rồi", "hk": "không", "hok": "không", "hem": "không", "hông": "không",
    "hổng": "không", "nỏ": "không", "chẳng": "không", "chả": "không", "ôxy": "oxy", "ôxi": "oxy", "oxi": "oxy", "o2": "oxy",
    "asthma": "suyễn", "diabetic": "tiểu đường", "oxygen": "oxy", "thận": "qthan", "bốn": "4", "năm": "nam", "mỗi": "moi",
    **dict.fromkeys(_KIN.split(), "qai"),
}  # fmt: skip
_WORD = re.compile(r"\w+")
_ACCENTED_WORD = re.compile(r"(?<!\w)[0-9A-Za-z_]*[^\W\x00-\x7f]\w*")
_PHRASES: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(rx), to)
    for rx, to in (
        (r"\bô x[yi]\b|\bo x[yi]\b", "oxy"),
        (r"\brunning out of\b", "sắp hết"),
        (r"\b(?:ran |run )?out of(?: (?:his|her|my|the))?\b|\bno more\b", "hết"),
        (r"\b(?:without|has no|have no)(?: (?:his|her|my|the))?\b", "không có"),
        (r"\bheart (?:meds?|medicines?|medication|pills)\b", "thuốc tim"),
        (r"\b(?:seizure|epilepsy) (?:meds?|medicines?|medication|pills)\b", "thuốc động kinh"),
        (r"\b(?:meds?|medicines?|medication|pills)\b", "thuốc"),
        (r"\bdạ dày\b", "da day"),
        (r"\bgiả định\b", "qifso"),
        (r"\bsố không\b", "so 0"),
        (r"\bphác đồ\b", "phacdo"),
        (r"\bdạ\b", "qqq"),
    )
)
# Tin gõ không dấu: đoán theo chữ đứng cạnh
_PLAIN: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(rx), to)
    for rx, to in (
        (r"\b(?:khong|chang|cha) con\b(?! (?:em|toi|tui|minh|trai|gai|nho)\b)", "khong qcon"),
        (
            r"\bcon (?=(?:\d+(?! tuoi)|mot|hai|may|vai|it|nhieu|day|du|nguyen|khoang|chung|co|duoc|dung|xai|lai|nua|chut|thuoc)\b)",
            "qcon ",
        ),
        (r"\b(ai|van|chi) con\b", r"\1 qcon"),
        (r"\bcan (?=(?:kiet|sach|roi|queo|ro)\b)|\bcan$", "het "),
        (r"\bkho khan\b", "qkho khan"),
        (r"\b(?:so nha|nha so|so (?=[1-9]))\b", "nha qnum "),
        (r"\b(so|lo) (?=(?:het|hu)\b)", "qso "),
        (r"\blo (?=(?:lich|buoi|\d+|may|chay|loc)\b)", "qlo "),
        (
            r"\b((?:thuoc|benh|suy|van|mo|bi|co|yeu|dau|that|tro|tri|chua)(?: (?:tro|uong|tri|chua|benh))?) tim\b(?! (?:mua|khong|hoai|khap|giup|duoc|thay|nguoi|o|xu ly|rua|nhuom)\b)",
            r"\1 qheart",
        ),
        (r"\btim (?=(?:mach|bam sinh)\b)", "qheart "),
        (
            r"\b(benh|len con|bi|con|me|ma|ba|ong|be|chau|noi|ngoai|em|toi|xit|con em|dot) hen\b(?! (?:gap|mai|chieu|nhau|voi|lai|toi|ngay|gio|luc|sang|tuan)\b)",
            r"\1 suyen",
        ),
        (r"\bhen (?=(?:suyen|nang|phe quan|man)\b)|\b(?<=thuoc )hen\b", "suyen "),
        (r"\bao (?=(?:ca|tom)\b)|\bho ca\b", "qca "),
        (r"\bco (?=cung het\b)", "qgrass "),
        (r"\bga (?=bi\b)", "qga "),
        (r"\bchay than\b", "chay qthan"),
        (r"\blo (?=(?:hai|ba|mot) (?:buoi|ca|cu|lan)\b)", "qlo "),
        (r"\bcon (?=(?:moi |cai )*vo (?:hop|khong|rong|thuoc)\b)", "qcon "),
        (r"\bloc than\b", "loc qthan"),
        (r"\b(suy|benh|ghep) than\b", r"\1 qthan"),
    )
)

_BREAK = re.compile(r"[^\w\s/%]+|\n+|\s(?=(?:nhưng|nhung|chứ)\s)")
_SENTENCE_END = re.compile(r"[.!?…\n]")
_SOMEONE = (
    r"(?:qai|em|me|ma|ong(?! (?:nao|xit|thuoc|cuoi|D[A-Z])\b)|noi|ngoai(?! (?:cho|duong|san|pho|xa|huyen)\b)|bo|cha|tia|vo(?= (?:em|toi|tui|chong|minh)\b)|chong|chau|be|cu|toi|tui|minh|anh|chi"
    r"|ba(?! (?:ngay|bua|hom|lan|vien|lo|ong|con)\b)"
    r"|con(?: (?:em|toi|tui|minh|gai|trai|nho|be))|thang (?:be|nho|cu)|benh nhan)"
)

# ---- nhãn thuốc. Thứ tự quan trọng: thứ không phải thuốc chữa bệnh, rồi nơi cung cấp, rồi tên dài trước tên ngắn
_OF = r"(?: (?:chong|qchua|chua|tri|dieu tri|benh|cat|con|uong|ngua|phong|du phong|dac tri|tro|xit|phun|hang ngay|cho|cua|nguoi|suy)){0,4}"
_BUGS = r"(?:muoi|con trung|ruoi|kien|gian|phong|mui|hong|qqq|toc|thom|khu)"
_NOT_DRUG = re.compile(
    r"\bthuoc tim (?:xu ly|rua|khu)\b|\bthuoc (?:la|qlao|re|no(?! (?:het|troi|uot|mat|hu)\b)|nhuom|tru sau|tru|diet|sau(?! (?:khi |tran |dot |con |may |\d+ |hom |ngay |qmot ){0,4}(?:lu|bao|lut|ngap|hom|ngay|tuan|\d+|khi|tran|dot)\b)|chuot|tay (?:trang|giun|rua|be|vet)|khu(?: \w+)?|cloramin|thu y|qtim|qga|nao (?:qchua|tri)|qqq)\b"
    rf"|\b(?:thuoc )?(?:xit|duoi|diet) {_BUGS}\b|\boxy gia\b|\bdieu thuoc\b"
    # "đúng là hết thuốc chữa" là lời than; "hết thuốc chữa tiểu đường" là hết thuốc
    r"|\bthuoc (?:qchua|tri cai)\b(?! (?:benh|tieu|dai thao|suyen|hen|dong kinh|suy|qheart|cao|huyet|ung|lao|viem|roi loan|loan|mau|gout|gut|qthan|than|gan|tam|dau|khop|phoi|co giat)\b)"
)
_PLACE = re.compile(
    r"\b(?:tram(?: (?:y te|xa(?! (?:qua|lam|nha)\b)|qqq|phuong|ap|huyen)){0,4}|trung tam y te(?: huyen)?|phong kham|benh (?:xa|vien)|tu thuoc(?! (?:(?:nha|cua|gia dinh) ){0,4}(?:qai|em|toi|tui|minh|gia dinh|nha)\b)|pharmacity|long chau|(?:nha|tiem|hieu|quay|kho|cua hang) thuoc|(?<!van )(?<!con )kho(?! (?:nha|khan|qkhan|tho|qua|chiu|luong|luong thuc|lam|coi|noi|di|ve|kiem|mua|ma|qma|do)))\b"
)
_TAGS: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(rf"\b(?:{rx})\b"), f" {tag} ")
    for rx, tag in (
        (r"may (?:(?:tao|tho|loc) )?oxy", "DM"),
        (r"(?:(?:binh|chai|khi|ong|tho) ){0,4}(?:oxy|duong khi)", "DO"),
        (
            rf"(?:(?:lo|ong|but|cay|vi|hop|thuoc|vien|binh) ){{0,4}}(?:{VITAL_NAMES}|foster)(?: (?:{INSULIN})){{0,4}}",
            "DV",
        ),
        (r"(?:tiem|chich) thuoc (?:tieu )?duong|thuoc (?:tiem|chich) (?:tieu )?duong", "DV"),
        (rf"thuoc{_OF} (?:dong kinh|co giat|giat kinh phong|kinh phong)", "DV"),
        (rf"thuoc{_OF} (?:qheart(?: mach)?|mach vanh|(?:roi )?loan nhip|rung nhi|dau that nguc)", "DV"),
        (r"(?:thuoc |vien ){0,4}(?:ngam|xit)(?: \w+)? duoi luoi", "DV"),
        (
            r"thuoc (?:chong|khang) dong(?: mau)?|thuoc loang mau|thuoc (?:chong|ngua) (?:thai ghep|dao thai)",
            "DV",
        ),
        (
            r"(?:(?:bich|qtui|tui|binh|thung|loai) ){0,4}nuoc(?: de)? loc (?:mang )?bung|(?:q?tui )?dich (?:loc|tham phan)(?: (?:mang bung|phuc mac|mau))?|thuoc loc (?:mang )?(?:bung|mau)|q?tui dich",
            "DV",
        ),
        (rf"thuoc{_OF} (?:suyen(?: suyen)?|gian phe quan)", "DV"),
        (r"(?:thuoc |ong |binh |lo |chai |cay ){0,4}(?:xit|hit)(?: cat con)? (?:suyen|phoi|copd)", "DV"),
        (
            r"(?:thuoc|but|ong|mui|cay)(?: (?:tiem|chich|but))+(?: \w+)? tieu duong|thuoc tieu duong (?:tiem|chich)|but (?:tiem|chich)",
            "DV",
        ),
        (r"thuoc (?:tiem|chich)|mui(?= nao)|(?<=duoc )mui", "DT"),
        (
            r"(?:(?:thuoc|binh|ong|lo|chai|cay|hop) )+(?:xit|hit)|inhaler|thuoc khi dung|(?<=\bhet )(?:xit|hit)|xit(?= het (?:ong|binh|lo|cay)\b)",
            "DP",
        ),
        (
            r"thuoc(?: (?:uong|vien|tri|benh|dieu tri|ha)){0,4} (?:(?:cao |tang )?huyet ap|(?:cao|len|mo) mau|tang xong|tieu duong|dai thao duong|loi tieu|tuyen giap|lao|tam than|tram cam|parkinson|hiv|viem gan|corticoid)"
            r"|(?:vien|vi|hop)(?: thuoc)? (?:cao )?(?:huyet ap|tieu duong|mo mau)"
            rf"|{LONG_TERM}",
            "DL",
        ),
        (
            r"thuoc(?: (?:tri|boi|uong|benh)){0,4} (?:cam|ho|bo|giam dau|ha sot|sot|nho \w+|muoi|dau \w+|tieu chay|khang (?:sinh|viem)|ngoai da|boi|xuc mieng|say \w+|ngu|bao tu|da day|trao nguoc|xuong khop|khop|gout|gut|viem \w+|xoang|nhuc \w+|ngua|tranh thai|so (?:giun|mui)|di ung|ghe|sat trung|rang|mat)"
            rf"|{COMMON}",
            "DC",
        ),
        (rf"thuoc(?: (?:men|uong|vien|hang ngay|thang|dieu tri)){{0,4}}|{HEART_OR_PRESSURE}", "DU"),
        (
            r"(?:chay|loc) qthan(?: nhan tao)?|(?:khoa |tren ){0,4}(?:qthan|than) nhan tao|loc mau|loc mang bung|tham phan(?: phuc mac)?",
            "LOC",
        ),
    )
)

# ---- chữ "hết" không phải hết thuốc
_IF = re.compile(
    r"\bkhong ai(?: \w+){0,2} het(?: \w+){1,3} het\b|\bba con het(?: \w+){1,4} (?:qcu|cu|thi)\b|\bhet(?: roi)? chua(?: (?:a|anh|chi|em|vay|the|nhi|ha|con|may \w+))?$|\bphat(?! hien)(?: (?!(?:qma|ma|nha|qai|em|roi)\b)\w+){0,8}? het\b(?! D[A-Z] roi$)"
    r"|\b(?:neu|phong khi|qlo ma|dien tap|qifso|(?:ba con|nguoi|nha|benh nhan) nao)(?: (?!qkiem)\w+){0,3}? (?:het|khong qcon|bo quen|de quen)\b"
    # "khi nào hết thì nhắn", nhưng "bao giờ tới, mẹ hết insulin rồi" và "khi lũ tới thì hết insulin" là đã hết
    r"|\b(?:khi nao|bao gio|luc nao|(?<!tu )khi)(?: (?!(?:qkiem|toi|den|len|qua|vao|qai|me|ba|ong|nuoc|lu)\b)\w+){0,2}? (?:het|khong qcon|bo quen|de quen)\b"
    r"|\bai(?: (?:bi|dang|ma|nha|qcon|can|nao|vua|sap|qlo|co|o nha|trong nha|benh|uong|xai|dung|D[A-Z])){0,2} (?:het|khong qcon|bo quen|de quen)\b"
)
_NOT_GONE = re.compile(
    r"\b(?:chua|khong)(?: (?:bi|he|phai|dung))* het\b"
    r"|\b(?:keo|qdont(?! (?:co )?hoi)|dung (?:de|co|quen)|tuong|tranh(?! (?:lu|bao|lut|ngap|nuoc|tru|o)\b)|qnho(?! (?:giup|gium|cho))|nho dung)(?: (?!qkiem)\w+){0,3}? (?:het|bo quen|de quen|quen)\b"
    r"|\b(?:khong|chua)(?: (?:bi|he|co|phai))+ (?:uot|hu|mat|troi|cuon|vo)\b"
    r"|\bhet (?:duong|han|suat|san xuat|bao nhieu|tien|met|qheart|hoi hop|kho khe|phai(?! D(?!O)[A-Z])|can|hon(?! \w* ?(?:ngay|nua))|sot|ho|dau|gio lam|mua(?! o dau)|qhop|lanh|benh|co giat|qlo|qso|qtim|lo$|lo roi|chua$|xom|thon|ap|dien thoai|\d+ (?:ngan|nghin|k|tram|dong|trieu|cu)|(?:cu|lieu|dot)(?! D[A-Z])|pin|chay)\b"
    r"|\b(?:mua|phat|tang|giao|cat|goi|theo|qtui|ban|chuan bi|don|gom|chay|tra|gac|xong|(?:qai|ba|me|ma|ong|noi|ngoai|em) uong|ngap|cua|du|on|khoe|sao|gi|sung|tiem|dep|khong|nao|vay|rut|dong cua) het\b"
    r"|\bhet (?:mua(?! o dau)|qhop)\b|\buong het\b(?= (?!roi|tu)\w)"
)
# "uống hết thuốc tim rồi", "thuốc tim ba uống hết từ hôm kia", "nước ngập hết insulin": hết thật
_USE = r"(?:uong|tiem|chich|xai|dung|xit|hit)"
_USED_UP = re.compile(
    rf"(?P<drug>\b(?!DC)D[A-Z](?: (?!(?:khong|chua|nho|phai|cho|qdont|moi|neu|HET)\b)\w+){{0,3}}) (?:{_USE}|ngap|uot) het\b(?! (?:di|nhe|nha|dung|cho)\b)"
    rf"|(?<!phai )(?<!nho )(?<!chua )(?<!khong )(?<!cho )(?<!qdont )\b(?:{_USE}|ngap) het(?: (?:sach|ca|cai|lo|hop|vi))*(?= (?!DC)D[A-Z]\b(?! (?:cam|bo)))"
)
# "Insulin của dì Khỏe hết rồi", "của bà An hết": chữ đứng trước "hết" là tên người
_OWNER_NAME = re.compile(
    rf"(\bD[A-Z] cua (?:{_SOMEONE}|di|co|bac|chu)(?: (?:hai|ba|tu|nam|sau|bay|tam|chin|muoi|ut|noi|ngoai|qai))?) (?!(?:sap|gan|sat|se|cung|da|qda|bi|van|deu|khong|chua|vua|moi|qcon|con|em|toi|tui|minh|thi|lai|uong|tiem|chich|xit|xai|dung|gio|nay|qma|ma)\b)\w+ (?=het(?: (?:roi|sach|tu|hom|may|\d+)\b|$))"
)
_MUST_USE = re.compile(rf"\b(?:qnho|nho|phai|qdont|de|cho)(?: \w+){{0,3}} {_USE} het\b|\broi hay\b")
_WILL_BE = re.compile(
    # "còn viên cuối cùng để mai uống": chưa hết
    r"\bqcon(?: \w+){0,2} (?:D[A-Z]|vien|lieu|lo|ong|tui|goi|mui|but|binh)(?: D[A-Z])? (?:cuoi|chot)(?: cung)?\b(?! (?:qda|da|vua|moi|dung|xai|uong|tiem|chich))|"
    # "sợ quá mẹ hết insulin rồi", "em sợ lắm ba hết thuốc từ hôm qua": sợ vì đã hết
    rf"\b(?:qso|lo ngai|so)(?! (?:qua|lam)\b)(?: (?!(?:qma|nen|roi|vi)\b)\w+){{0,7}}? (?:het|hu|mat|troi|uot)\b(?!(?: \w+){{0,2}} (?:roi|sach|tron|\d|tu (?:hom|sang|trua|chieu|toi|dem|khuya|tuan)|may (?:hom|ngay|bua))\b)|\b(?:sap|gan|sat|se)(?: (?:bi|la|con|{_SOMEONE}|D[A-Z]))*? (?:het|hu|mat|troi|uot)\b|\b(?:chac|co le)(?: (?:bi|la|con|{_SOMEONE}|D[A-Z]))*? (?:het(?! roi)|hu|mat|troi|uot)\b"
    rf"|(?<!hoi )\bnua(?: (?:la|thi|moi|se))* het\b|\b(?:mai|mot|tuan sau|cuoi tuan(?: nay)?)(?: (?:la|thi|se|moi|{_SOMEONE}))+? het\b|\b(?:toi nay|hom nay)(?: {_SOMEONE})? (?:la|se|moi) het\b(?!(?: \w+)? roi)|\bhet (?:mot|1) nua\b|\b(?:vien|goi|ong|lo|lieu|tui) la het\b|\bla het (?:ngay (?:mai|kia|mot)|mai|mot|tuan)\b"
)
# ---- báo hết, mất, hỏng, để quên
_VERY = r"(?: (?:sach|ca|nhan|tron|trui|rao|bach|nhen|veo|mat|luon|tieu|troi|kiet|queo|tron trui|ro|hoi|sach bach|trong)){0,6}"
_GONE = re.compile(
    rf"\bhet{_VERY}\b|\bkhong qcon\b(?! (?:can|phai|qso)\b)|\bqcon (?:co )?dau\b|\b(?:qcon(?: q?dung)?|(?:ve|nhay|xuong|chi|toi)(?: ve)?(?: (?:so|qnum))?) 0\b|\bqcon (?:(?:moi|qchi|tro|1) ){{0,6}}(?:cai |qdung ){{0,6}}vo(?: (?:hop|khong|rong|thuoc|chai|lo))?\b(?! (?:chong|em|toi|tui|con|minh))|\b(?:mat|troi|uot|cuon) (?:nguyen|sach|luon)(?: ca| cai)? (?:boc|tui|hop|lo|goi|bich|thung|bi)\b|\b(?:nha \w+ |da |het )?sach (?:bach|tron|banh|queo)\b|\b(?:xit|dung|uong|chich|tiem|xai)(?: \w+)? (?:not|nhat)(?: \w+){{0,2}} cuoi\b|\bdut(?= (?:thuoc|D[A-Z]))|\b(?:xit|bam|nhan)(?: \w+)? khong ra\b(?: (?:gi|hoi|thuoc))?|\bkhong ra (?:giot|hoi|thuoc)\b(?: nao)?|\bnhe tenh\b|\broi (?:o )?dau mat\b|\b(?:tim|qkiem)(?: \w+){0, 2} khong (?:ra|thay)\b|\bxi ra(?: \w+)? hoi(?: khong)?\b"
    r"|\bcuoi(?: cung)?(?: (?:qda|da|vua|moi|cung)){0,6} (?:dung|xai|uong|chich|tiem|xit|thay|rut)\b"
    # "uống liều chót hồi sáng", "tối qua là viên cuối": đã dùng. "Còn viên cuối" thì chưa
    r"|(?<!qcon )(?<!qcon 1 )(?<!qcon qdung )(?:(?<!\w)(?:lieu|vien|lo|qtui|tui|ong|cu|goi|vi|mui|binh|but|cay) (?:cuoi|chot)(?: cung)?|(?<=D[A-Z] )(?:cuoi|chot)(?: cung)?)\b(?! (?:tuan|thang|nam|cung qcon))"
    r"|\b(?:rong|trong) (?:tron|khong|hoac)\b|\bvet (?:toi )?day\b|\bcan day\b"
    # hỏng tới mức không dùng được nữa
    r"|\bduc (?:ngau|nhu|len)\b|\bnhao(?: nhoet)?\b|\btan het\b|\bkhong (?:dam|duoc)(?: \w+)? (?:tiem|chich|uong|dung|xai)(?: nua)?$|\bkhong (?:uong|tiem|chich|dung|xai|xit)(?: duoc)? nua\b"
    rf"|\b(?:(?:bi|lam|danh|nuoc|lu|lut) ){{0,6}}(?:cuon|troi|that lac|bay dau)(?! (?:vao|vo|toi|den)\b){_VERY}(?: (?:het|roi))?\b"
    rf"|\b(?:(?:bi|lam|danh|rot|roi) )+(?:mat|uot|hu|vo|xuong (?:nuoc|song)){_VERY}(?: (?:het|roi|xuong (?:nuoc|song))){{0,6}}\b"
    rf"|\b(?:uot|hu|vo|be)(?: (?:nhep|mat|luon|sach|tieu)){{0,6}} (?:het|roi|sach|ca|tron|nat|tan|vun|tung){_VERY}\b|\bmat(?: (?:tieu|luon|sach|het|roi|ca))+\b"
    rf"|\bmat(?: (?:boc|bich|hop|tui|lo|bao|goi|may|cay|ong|binh|tu)){{0,6}}(?= (?:D[A-Z]|PLACE))"
)
_LAST_DOSE = re.compile(r"(?:lieu|vien|mui) (?:cuoi|chot)")
_MISSING = re.compile(
    r"\bthieu(?= DV\b)|\b(?:khong|chua) co\b(?! (?:dung|xai|gi|ca|benh|trieu|ai|xe|ghe|xuong|dien|nuoc|gao))"
)
_LEFT_BEHIND = re.compile(
    r"\bkhong kip (?:cam|lay|mang|dem|vo)\b|\b(?:bo|de) (?:quen|lai)\b|\b(?:de|nam|qcon) o nha (?:qcu|kia|duoi|ben|que)\b|\bquen(?: (?:mang|dem|lay|cam))?(?: theo)?\b(?= (?:(?:tui|boc|bich|hop|goi|bi) )?(?:D[A-Z]|theo|o))"
)
_WENT_BACK = re.compile(
    r"\bai(?: \w+){0,3} (?:lay|dem|mang|cho)\b|\b(?:qua|ghe|ve|quay lai) lay\b|\blay (?:gium|dum|giup|ho)\b"
)
_CANNOT_RETURN = re.compile(
    r"\bnha(?: (?:qai|em|toi|tui))? (?:bi |qda )?(?:qsap|troi|cuon)\b|\b(?:khong|chua|het duong)(?: \w+){0,3} (?:ve|quay ve|quay lai|qua)(?: nha)?(?: (?:lay|duoc|do|noi))+\b|\bhet duong (?:ve|quay)\b|\bkhong (?:ai )?(?:\w+ )?lay duoc\b|\bve sao (?:duoc|noi)\b|\bsao(?: ma)? ve (?:duoc|noi)\b"
)
_CANNOT_GO_BACK = re.compile(r"\b(?:ngap|ket|lut|lu|so tan|co lap|ma (?:xit|uong|chich|tiem|dung))\b")

# ---- vật khác đứng ngay trước "hết": hết thứ đó, không phải hết thuốc
_THINGS = frozenset(
    [
        "gao",
        "mi",
        "nuoc",
        "dien",
        "pin",
        "tien",
        "xang",
        "gas",
        "cam",
        "an",
        "ruong",
        "lua",
        "ngap",
        "du",
        "cua",
        "on",
        "khoe",
        "sao",
        "gi",
        "sung",
        "sua",
        "nen",
        "com",
        "rau",
        "xuong",
        "ghe",
        "duong",
        "nong",
        "hang",
        "han",
        "tho",
        "met",
        "uong",
        "ta",
        "bim",
        "qao",
        "quan",
        "chan",
        "men",
        "dac",
        "hong",
        "rom",
        "chay",
        "qgrass",
        "qdo",
        "rut",
    ]
)
_ADVERBS = frozenset(["cung", "deu", "thi", "da", "qda", "lai", "bi", "vua", "moi", "da", "luon"])
_STOPS = frozenset(
    [
        "ai",
        "nguoi",
        "gao",
        "mi",
        "nuoc",
        "dien",
        "pin",
        "tien",
        "xang",
        "gas",
        "qdo",
        "nen",
        "vi",
        "thi",
        "ma",
        "qma",
        "ra",
        "lay",
        "mua",
        "qcon",
        "qda",
        "qkiem",
        "cam",
        "rau",
        "sua",
        "cho",
        "hang",
    ]
)
_STILL_HAS = frozenset(["qcon", "van", "du", "day", "nhieu", "nguyen", "thua", "kho", "qdry"])
_STILL_DRY = re.compile(
    r"(?:\w+ ){0,3}(?:van|qcon) (?:kho|qdry|nguyen|du|day|nhieu|tot|xai|dung|uong|qcon(?! (?:khoe|tinh|song|on)\b))\b"
)
_VITAL_THEN_GONE = re.compile(r"\bD[VO]\b(?! (?:\w+ ){0,4}(?:van|qcon|du)\b)(?: \w+){0,6} HET\b")
_HET = re.compile(r"\bh[ếe]t\b")
_BARE_LOSS = re.compile(
    r"^(?:(?:gio|nay|bay gio|hom nay|ma|qma|thi|qda|da|cung|lai) )*HET(?: (?:roi|sach|nua|ma|qma))*$"
)
_BARE_AFTER = re.compile(
    r"^(?:$|(?:roi|nua|tu|hom|toi|may|luc|hoi|ma|qma|co|\d+|sang|trua|chieu|dem|khuya|bua|ngay|nay|a|qua|huhu|hai|ai|nha|o|cach|va|giup|cuu|thi|binh|ong|lo|vien|cay|but|vi|hop|tui|cai|dau|nao|sach|don|may)\b)"
)
_LIST_REST = re.compile(r"^(?:(?:voi|va|ca|lan|nua|luon)\b ?)*(?:$|(?:tu|hom|sang|\d+) )")

# ---- đã có người đưa tới, đã mua được
_GIVEN = re.compile(
    r"\b(?<!khan )(?<!nguy )(?<!chua )(?<!khong )(?<!\bai )(?:dua|mang|cap|phat|chuyen|dem|cho(?! nha)|giao|tiep te)(?! (?:qai|em|me|ma|ong|noi|ngoai|be|chau|vo|chong|bo|ba)\b)(?: (?:D[A-Z]|qua|toi|den|len|vo|vao|ve|cho|nha|duoc|em|moi|xuong|du|binh|them|hop|noi|qnoi|tan|tay|\d+|lo|vi|tui|cay|but|hai|ba|vien|thuoc|thang|tuan)){0,7} roi\b"
    r"|\bqda (?:dua|mang|cho|dem|giao|chuyen|cap)(?: \w+){0,4} (?:toi|den|vao|len)(?: (?:noi|qnoi|nha|tan))?(?: (?:luc|hoi|roi)\b|$)|\bdong phieu\b"
    r"|\b(?<!chua )(?<!khong )duoc(?: \w+){0,2} (?:dua|mang|cap|phat|cho|dem|giao)(?: (?:D[A-Z]|toi|vo|vao|qua))+(?! (?:truong|diem|noi|tram|benh vien|vien|nha van hoa|cho|uy ban|chua|hoi truong|PLACE)\b)"
    r"|\bqda (?:mang|dem|mua)(?: (?!qai\b)\w+){0,2} ve(?: (?:\d+|D[A-Z]|lo|vi|cay|but|du|them))+|\b(?:qda|da|moi|vua)(?: (?:duoc|moi|vua))? (?:nhan|lanh)(?: (?:du|duoc|them|\d+))*(?: D[A-Z]| \w+ D[A-Z]| roi|$)"
    r"|\b(?<!chua )(?<!khong )(?:mua|xin|nhan|kiem|qkiem|lanh) (?:duoc|du)(?: D[A-Z])?(?: (?!(?:ghe|xuong|pin|qnum|so|tin|xe|gao|mi|qao|ao|phao|den|nuoc|sim|the|tien|qgoods|sua|com|mot|cho)\b)\w+){0,2}? (?:roi|$)|\b(?<!chua )(?<!khong )(?:mua|xin|nhan|kiem|qkiem|lanh) duoc(?: roi)?$"
    r"|\b(?:nay|gio)(?: thi)? co(?: D[A-Z])?(?: lai)? roi\b|\b(?<!khong )(?<!chua )co D[A-Z](?: \w+)? roi\b|\bco nguoi (?:dem|dua|mang|cho)(?: \w+){0,2} roi\b"
)
_NOT_YET = re.compile(r"\b(?:khong|chua|KO|ai|nho|neu|de|mai|hay|di dau)\b")
_GOODS = re.compile(
    r"\b(?:gao|mi|nuoc uong|do an|com|banh|sua|chan|men|quan|qgoods|qdo|qao|ao phao|phao|ghe|xuong|pin|den pin|tien)\b"
)
# "đưa thuốc tới rồi mà không phải insulin", "đưa nhầm thuốc huyết áp", "đưa xuồng tới rồi mà không có thuốc"
_WRONG_ONE = re.compile(
    r"\b(?:qma|ma|nhung|lai)(?: (?:lai|la|thi|toan))* (?:khong phai|khong co|thieu|nham|chua co)\b|\b(?:dua|mang|phat|cap|giao) nham\b|\bqqq (?:toi|den) roi\b"
)
# "nhà bác Tư được cấp rồi", "cháu được phát thuốc rồi": người khác được, không chắc người hết đã được
_OTHER_GOT_IT = re.compile(
    r"\bnha (?:qai|bac|chu|co|anh|chi|ong|ba) (?!nha\b|qai\b|em\b|toi\b)\w+ duoc\b|^(?:qai|chau|be|ong|noi) duoc (?:phat|cap|cho)\b"
)
_ENOUGH = re.compile(
    r"\bD(?!C)[A-Z](?: \w+){0,6}? (?:qcon|van)(?: (?!(?:khong|chua)\b)\w+){0,2} (?:nhieu|day|du|nguyen|ca thang)\b|\bD(?!C)[A-Z](?: (?!(?:khong|chua|het)\b)\w+){0,3} du\b"
)

# ---- bệnh, đọc trên cả tin: "đặt stent năm ngoái" vẫn là người đang phải uống thuốc
_BREATHING = re.compile(
    r"\b(?:suyen|copd|phe quan|tac nghen|(?:benh|xo|xit) phoi|phoi man|(?:xit|DP)(?: \w+){0,4} de tho)\b"
)
_VITAL_ILLNESS = re.compile(
    r"\b(?:dong kinh|khoi (?:co )?giat|len con giat|mach vanh|kinh phong|(?:benh|binh|bi|suy|van|mo|yeu|dau|that|thong|co) qheart|qheart (?:mach|bam sinh|yeu)|stent|mach vanh|nhoi mau|loan nhip|rung nhi|van hai la|(?:hep|ho|thay) van"
    r"|ghep (?:qthan|qgan|gan)|suy (?:qthan|than)|LOC|(?:qthan|than) man|benh qthan|tac mach|(?:tiem|chich|xai|dung|uong|phai)(?: \w+)? DV|(?:tuyp|tip|typ|type|loai) (?:1|mot))\b"
)
_DIABETES = re.compile(
    r"\b(?:tieu duong|(?:chich|tiem|thuoc) duong|dai thao duong|duong huyet|DV|(?:tuyp|tip|typ|type) (?:1|2))\b"
)
_LONG_TERM_ILLNESS = re.compile(
    r"\b(?:benh nen|tieu duong|dai thao duong|huyet ap|cao mau|len mau|tang xong|suy \w+|xo gan|ung thu|tai bien|dot quy|tuyen giap|basedow|hiv|lupus|nhuoc co|parkinson|thuong qthan|hemophilia|mau kho dong|benh man tinh|benh phoi)\b"
)

# ---- ôxy, chạy thận, mũi tiêm
_NEEDS_OXYGEN = re.compile(
    r"(?<!khong )(?<!\bai )(?<!khoi )(?<!chua )(?<!doan )(?<!xa )(?<!PLACE )\bcan(?: (?:gap|them|xin|mot|1))* DO\b(?! q?du (?:phong|tru))"
)
_LITTLE_OXYGEN = re.compile(
    r"\btho(?: \w+)? binh cuoi\b|\bmay (?:bi )?(?:cup|mat) dien\b|\bvach (?:do|cuoi)\b|\b(?:qchi|chac|khoang|chung)(?: \w+){0,4} (?:tieng|gio|phut)(?: \w+)? nua\b|\b(?:DO|binh)(?: \w+){0,10} qcon(?: \w+){0,3} (?:\d+|mot|vai|may|it|nua)(?: \w+)? (?:tieng|gio|phut|vach)\b|\bsap (?:het|can)(?: \w+){0,2} DO\b|\bDO(?: \w+){0,7} (?:sap|gan) (?:het|can)\b"
)
_NEW_BOTTLE = re.compile(r"\b(?:DO|binh)\b")
# "Thở oxy bằng máy ở nhà, cái máy kêu tít tít rồi tắt luôn"
_ON_MACHINE = re.compile(r"\bDO bang may\b|\btho may\b|\bDM(?: \w+){0,6} tho\b")
_THE_MACHINE_DOWN = re.compile(
    r"^(?:cai |con |ma |qma )*may(?: \w+){0,8} (?:hu|tat|ngung|chap|khong (?:chay|len|hoat dong))\b|^(?:bi )?chap (?:dien|mach|chay)\b"
)
# Mất điện, đá sắp tan: insulin chưa hỏng nhưng cần chỗ lạnh trong vài giờ
_KEEP_COLD = re.compile(
    r"\b(?:giu lanh|tu mat|tu qmat|tu lanh nho|da (?:sap |gan )?tan|khong giu (?:duoc )?lau|gui (?:nho )?(?:tu|qtu))\b"
)
_MACHINE_DOWN = re.compile(
    r"\bDM(?: \w+){0,4} (?:hu|tat|ngung|chap|chay (?!duoc|tot|on)|khong (?:chay|len|hoat dong))|\bDM(?: \w+){0,2} (?:hu|tat|ngung)$"
)
_NOT_A_PATIENT = re.compile(
    r"\b(?:mien phi|qca|ao|tom|ho ca|tho lan|mini|gia re|thanh ly|si le)\b|\b(?:qsell|ban)(?: (?:re|gap|lai|si|le|1|\d+|cai|may))* (?:DO|DM|binh|si)\b|\b(?:gia|mua) si\b"
)
_IN_RESERVE = re.compile(r"\bq?du (?:phong|tru)\b")
# "còn xài được 1 tuần nữa", "chỉ còn 4 hôm": chưa hết nhưng phải lo trước
_RUNNING_LOW = re.compile(
    r"\bqcon(?: (?!(?:nhieu|day|nguyen|hon)\b)\w+){0,4}? (?:1|2|3|4|5|6|7|\d ?\d?|may|vai|nua)(?: \w+)? ?(?:ngay|bua|hom|tuan|lan|vien|ong|lieu|mui|nhat|vi|lo|binh)\b"
)
_NO_MORE_NEEDED = re.compile(r"\bkhong can(?: \w+)? (?:gui|them|cap)\b|\bqdont (?:gui|cap)\b")
_LASTS = re.compile(
    r"\b(?:xai|uong|chich|tiem|xit)(?: \w+)? (?:duoc|dc)(?: \w+){0,2} (?:\d+|hai|ba|bon|may|vai)(?: \w+)? (?:bua|ngay|hom|cu|tuan)\b"
    r"|\b(?:qcon|con|xai|uong|chich|tiem)(?: \w+){0,2} (?:du|duoc|dc)(?: (?:uong|xai|dung|tiem|chich))? (?:toi|den)\b"
)
_MISSED_DIALYSIS = re.compile(
    r"\bLOC(?: [\w,]+){0,24}? (?:qlo|hut|tre|bo lo|tre lich)(?: (?:mat|lich|hen))?(?: (?:\d+|mot|hai|ba|may|vai))? (?:buoi|lan|bua|ngay|hom|lich|cu|ca)\b"
    r"|\bLOC(?: [\w,]+){0,20}? (?:khong|chua)(?: \w+){0,4}? (?:di (?:duoc|vien|dau)|(?:qua|toi|den|ra|vao|len)(?: \w+)? (?:duoc|noi|cau)|(?:qua|toi|den|ra) noi|duoc(?: (?:chay|loc|di))?|co (?:xe|ghe|xuong)|chay|loc|LOC)\b"
    r"|\bLOC(?: [\w,]+){0,10}? ket duong\b|\bLOC(?: [\w,]+){0,22}? qlo (?:roi|mat)\b|\bLOC(?: \w+){0,4} (?:dong cua|ngung hoat dong|bi ngap)\b"
    r"|\b(?:qlo|tre|bo|bo lo|qua)(?: (?:lich|buoi|ca|cu|hen|lan|ngay|bua|ky|dot|mat|\d+|may))* LOC\b"
    r"|\b(?:khong|chua)(?: (?:di|duoc|the|den|toi|len|ra|kip|dua|cho|co|vien|ai))* LOC\b|\b\d+ (?:ngay|bua|hom)(?: (?:nay|roi))? (?:chua|khong)(?: duoc)? (?:LOC|loc|chay)\b"
)
_DIALYSIS_FINE = re.compile(
    r"\b(?:van|deu|binh thuong|xong)\b(?!.*\b(?:khong|chua(?! qlo)|(?<!chua )qlo|tre|bo lo|ket)\b)"
)
_MISSED_SHOT = re.compile(
    r"\b(?:khong|chua)(?: (?:duoc|co|the|ai))* (?:(?:tiem|chich)(?: DV)?\b(?! (?:ngua|thuoc|nua))|DT nao\b)"
    # "cô y tá hay tới chích bốn hôm nay không qua được"
    r"|\b(?:tiem|chich)(?: \w+){0,3} (?:\d+|may|hai|ba) (?:hom|bua|ngay)(?: \w+){0,2} (?:khong|chua)(?: \w+)? (?:qua|toi|den|ghe|vo|vao)\b"
)


@dataclass
class _Clause:
    said: str  # dạng gấp đã gắn nhãn
    sentence: int
    supplier: bool = False  # chủ ngữ là trạm, nhà thuốc


def _canonical(text: str) -> str:
    """Đổi các chữ dễ lẫn thành ký hiệu riêng. Chưa bỏ dấu, chưa cắt vế."""
    return "".join(map(_canonical_run, typed_runs(text)))


def _canonical_run(text: str) -> str:
    for rx, to in _PHRASES:
        text = rx.sub(to, text)
    words = _WORD.findall(text)
    marked = len(_ACCENTED_WORD.findall(text)) >= max(2, len(words) // 4)

    def swap(m: re.Match[str]) -> str:
        w = m.group()
        if marked and w in ("tim", "hen", "lo"):  # gõ có dấu nên đúng là "tim", "hen", "lo"
            return {"tim": "qheart", "hen": "suyễn", "lo": "qso"}[w]
        return _SWAP.get(w, w)

    text = _WORD.sub(swap, text)
    return text if marked else _guess(text)


def _guess(text: str) -> str:
    parts = re.split(r"([^\w\s]+|\n+)", text)
    for i in range(0, len(parts), 2):
        if parts[i].strip():
            said = normalize_for_match(parts[i])
            for rx, to in _PLAIN:
                said = rx.sub(to, said)
            parts[i] = f" {said} "
    return "".join(parts)


def _tagged(said: str) -> str:
    said = _PLACE.sub(" PLACE ", _NOT_DRUG.sub(" qqq ", said))
    for rx, tag in _TAGS:
        said = rx.sub(tag, said)
    return " ".join(said.split())


def _clauses(text: str) -> list[_Clause]:
    out: list[_Clause] = []
    sentence, at = 0, 0
    canonical = _canonical(text)
    for m in [*_BREAK.finditer(canonical), None]:
        piece = canonical[at : m.start() if m else len(canonical)]
        if piece.strip():
            out.append(_Clause(_tagged(normalize_for_match(piece)), sentence))
        if m:
            at = m.end()
            sentence += bool(_SENTENCE_END.search(m.group()))
    return out


_NOTHING_TO = re.compile(
    r"\b(?:khong|chang|chua)(?: (?:qcon|co|con|biet lay))+ (?:gi|cai gi|thuoc|DU|chi)(?: nua)?(?: (?:de|ma|cho|\w+ de))* (uong|tiem|chich|xit|thay|xai)\b"
    r"|\b(?:khong|chua) co(?: \w+)? (?:ma|qma) (uong|tiem|chich|xit|thay|xai)\b"
)
# "chưa có viên nào", "không còn viên nào": hết, tin không gọi lại tên thuốc
_NOT_ONE = re.compile(
    r"\b(?:khong|chua|chang|ko|k)(?: (?:qcon|co|con|duoc))+ (?:1 |lay )?(?:vien|lieu|goi|ong|lo|vi) nao\b"
)
_BY_VERB = {"tiem": "DT", "chich": "DT", "xit": "DP"}


def _gone(m: re.Match[str]) -> str:
    """ "Viên cuối", "liều chót" mà vế không gọi tên thuốc: hết một thứ thuốc chưa rõ tên."""
    unnamed = _LAST_DOSE.match(m.group()) and not re.search(r"\bD[A-Z]\b", m.string)
    return " HET DX " if unnamed else " HET "


def _with_losses(said: str) -> str:
    """Gắn nhãn chữ báo hết: ``HET`` (hết, mất, hỏng), ``KO`` (không có), ``QUEN`` (để quên), ``SAP`` (sắp hết, sợ hết)."""
    said = _NOTHING_TO.sub(lambda m: f" HET {_BY_VERB.get(m[1] or m[2], 'DX')} ", said)
    said = _NOT_ONE.sub(" HET DX " if not re.search(r"\bD[A-Z]\b", said) else " HET ", said)
    said = _OWNER_NAME.sub(r"\1 qai ", _IF.sub(" qqq ", said))
    if not _MUST_USE.search(said):
        said = _USED_UP.sub(lambda m: f"{m['drug'] or ''} HET ", said)
    said = _WILL_BE.sub(lambda m: " ".join([*re.findall(r"D[A-Z]", m.group()), "SAP"]), said)
    said = _NOT_GONE.sub(" qqq ", said)
    said = _GONE.sub(_gone, said)
    said = _LEFT_BEHIND.sub(" QUEN ", said)
    return " ".join(_MISSING.sub(" KO ", said).split())


def _is_drug(w: str) -> bool:
    return len(w) == 2 and w[0] == "D" and w[1].isupper()


def _objects(words: list[str], i: int) -> list[str]:
    """Chữ báo hết ở vị trí ``i`` nói về thuốc nào trong cùng vế: "hết <thuốc> với <thuốc>" hoặc "<thuốc> của mẹ hết"."""
    found: list[str] = []
    j = i + 1
    while j < len(words) and j <= i + 6:
        w = words[j]
        if _is_drug(w):
            # "hết insulin vẫn chưa ai tới": chữ hết đứng sát tên thuốc thì hết thật, trừ khi nói thẳng là thuốc vẫn khô, vẫn còn
            if _STILL_DRY.match(" ".join(words[j + 1 :])) or (j > i + 1 and _still_there(words, j)):
                break
            found.append(w)
            i, j = j, j + 1  # đọc tiếp danh sách
            continue
        if w in _STOPS or (found and w not in ("voi", "va", "lan", "ca", "hay", "luon", "qqq")):
            break
        j += 1
    return found


def _still_there(words: list[str], j: int) -> bool:
    """ "<thuốc> của nội vẫn khô", "<thuốc> thì còn đủ": thuốc đó không hết."""
    for w in words[j + 1 : j + 6]:
        if w in _STILL_HAS:
            return True
        if w in ("roi", "ai", "co", "cho", "HET", "KO"):
            return False
    return False


def _something_else(words: list[str], i: int) -> bool:
    """Chữ đứng ngay trước "hết" (bỏ qua "cũng", "đều") là gạo, nước, điện..."""
    k = i - 1
    while k >= 0 and words[k] in _ADVERBS:
        k -= 1
    if k >= 0 and words[k] == "uong":  # "nước uống hết", không phải "uống liều cuối"
        return k > 0 and words[k - 1] == "nuoc"
    return k >= 0 and words[k] in _THINGS


def _objects_before(words: list[str], i: int) -> list[str]:
    if _something_else(words, i):
        return []
    found: list[str] = []
    for j in range(i - 1, max(-1, i - 11), -1):
        if _is_drug(words[j]):
            found.append(words[j])
            if j and words[j - 1] in ("voi", "va", "lan"):
                continue
            if j and _is_drug(words[j - 1]):
                continue
            break
        if words[j] in _STILL_HAS or words[j] in ("HET", "KO"):
            break
        if found and words[j] not in ("voi", "va", "lan"):
            break
    return found


@dataclass
class _Loss:
    drug: str
    at: int
    how: str  # HET, KO, QUEN, SAP; NGO là không chắc hết thứ gì; RE là hết bình dự phòng, chưa ai đang thở bằng bình đó
    supplier: bool


_ANIMALS = re.compile(r"\b(?:thu y|qga|(?:con|dan) (?:meo|qdog|heo|lon|qbo|trau|vit|qga))\b")
_NOT_REAL = re.compile(
    r"\bnam (?:\d{4}|ngoai|kia|xua|truoc)\b.*\bke lai\b|\bkhong (?:can|phai) (?:uong|tiem|chich|dung|xai)(?: \w+)? nua\b|"
    r"\btuong\b(?: \w+){0,8} (?:mat|het|cuon|troi|hu|uot)\b.*\b(?:ai de|ai ngo|hoa ra|te ra)\b(?!.*\b(?:mat|het|hu|uot|troi|cuon|nat|vo|khong qcon|sach)\b)|\bgui bay (?:cau|tin|chu)\b"
    r"|\b(?:tren|coi|xem) phim\b|(?<!khong phai )(?<!khong phai la )\btin (?:gia|don)\b|\b(?:day|do|nay) la (?:anh|hinh)(?: \w+){0,2} qcu\b|\b(?:anh|hinh) qcu\b"
)
# Con vật chỉ là người bệnh khi tin nói thuốc của nó hay nó ốm: "đàn heo cũng trôi hết" là mất của
_ANIMAL_PATIENT = re.compile(
    r"\bthu y\b|\b(?:qga|(?:con|dan) (?:meo|qdog|heo|lon|qbo|trau|vit|qga))\b(?: \w+){0,5} (?:benh|om|sot|bo an|ho|hen|suyen|de|dau|tiem|chich|uong|D[A-Z])\b|\bD[A-Z](?: \w+){0,3} (?:cho|cua) (?:con |dan )?(?:meo|qdog|heo|lon|qbo|trau|vit|qga)\b"
)
_PATIENT = re.compile(
    r"\b(?:qai|me|ba (?:em|toi|tui|minh|xa)|ong|noi|ngoai|(?:con|vo|chong|em) (?:em|toi|tui|gai|trai)|benh nhan)\b"
)


# "Nhà thuốc đóng cửa mà hết insulin rồi", "ở gần trạm mà hết insulin", "ghé trạm mua mà không có": nơi đó là lý do không mua được,
# người hết thuốc là người gửi
_NOT_THE_SUPPLIER = re.compile(
    r"\bPLACE(?: \w+){0,4} (?:dong cua|nghi|xa(?= (?:qua|lam|nha))|o xa|cach|khong mo|chua mo|cho ve|xuat vien|hen|co lap)\b|\b(?:gan|canh|sat|ke|cach|xa|ghe|ra|len|xuong)(?: \w+)? PLACE\b(?!.*\bPLACE\b)|\bPLACE(?: \w+){0,4} (?:qma|ma)\b"
    r"|\bPLACE (?:qnoi|bao|chan doan|ket luan)(?: \w+){0,3} (?:suy|benh|qheart|tieu duong|huyet ap|qthan)\b"  # "bệnh viện nói suy thận"
)
_FLOODED_PLACE = re.compile(r"\bPLACE(?: \w+){0,4} ngap\b")
_RESTOCK = re.compile(r"\b(?:cap|bo sung|tiep te|nhap|chi vien|dieu|cho vo|qkho|kho)\b")
_ON_OXYGEN = re.compile(r"\b(?:benh nhan|nguoi benh)(?: \w+){0,4} (?:tho|DM|DO|nang|nguy)\b")


def _of_supplier(words: list[str], i: int, clause: _Clause) -> bool:
    before, after = " ".join(words[:i]), " ".join(words[i:])
    if _NOT_THE_SUPPLIER.search(before):
        return False
    if re.search(r"\b(?:o|tai|trong|ngoai) PLACE\b", after):
        return True
    if "PLACE" in words[:i]:
        return not _PATIENT.search(before.rsplit("PLACE", 1)[1])
    return clause.supplier and not re.search(rf"\b(?:{_SOMEONE}|nha)\b", before)


def _last_named(clauses: list[_Clause], n: int, *, of_other: bool) -> list[str]:
    """Thuốc được nhắc gần nhất trước vế ``n``: "xin insulin cho ba em, nhà hết từ hôm qua rồi"."""
    for k in range(n - 1, max(-1, n - 4), -1):
        words = clauses[k].said.split()
        drugs = [w for w in words if _is_drug(w)]
        if drugs:
            return [] if _ENOUGH.search(clauses[k].said) and not of_other else drugs[-1:]
    return []


def _named_before(clauses: list[_Clause], n: int, words: list[str], i: int) -> list[str]:
    """Các thuốc đã nhắc trước chữ báo hết mà chưa nói là còn."""
    if any(_is_drug(w) for w in words[:i]):
        return []  # cùng vế mà không nối được thì chữ "hết" nói chuyện khác
    said = [c.said for c in clauses[:n] if not re.search(r"\bqcon\b|\bdu\b|\bqqq\b", c.said)]
    return [w for s in said for w in s.split() if _is_drug(w)]


def _losses(clauses: list[_Clause]) -> list[_Loss]:
    lost: list[_Loss] = []
    for n, c in enumerate(clauses):
        before = clauses[n - 1] if n else None
        if before and not c.supplier:
            c.supplier = (
                before.said.startswith("PLACE") and not _NOT_THE_SUPPLIER.search(before.said)
            ) or before.supplier
            if re.search(rf"\b(?:{_SOMEONE}|nha)\b", c.said):
                c.supplier = False
        said = _with_losses(c.said)
        words = said.split()
        marks = [i for i, w in enumerate(words) if w in ("HET", "KO", "QUEN", "SAP")]
        for i in marks:
            drugs = _objects(words, i) or _objects_before(words, i)
            if drugs and i and _is_drug(words[i - 1]):
                drugs = [*drugs, words[i - 1]]
            rest = " ".join(words[i + 1 :])
            named = bool(drugs)
            if (
                not named
                and words[i] in ("HET", "SAP", "QUEN")
                and not _something_else(words, i)
                and _BARE_AFTER.match(rest)
            ):
                same = [w for w in words[:i] if _is_drug(w)]
                drugs = same[-1:] or _last_named(clauses, n, of_other=words[0] == "cua")
            elif (
                named
                and before
                and before.sentence == c.sentence
                and _is_list(before.said)
                and _is_drug(words[0])
            ):
                drugs = [*drugs, *(w for w in before.said.split() if _is_drug(w))]
            how = words[i]
            if (
                how == "KO" and not rest and not drugs and _PATIENT.search(c.said)
            ):  # "trạm có phát insulin, mẹ em không có"
                drugs = [d for d in _last_named(clauses, n, of_other=True) if d == "DV"]
            if not drugs and how != "KO" and not _something_else(words, i):
                drugs, how = _named_before(clauses, n, words, i), "NGO"
            supplier = _of_supplier(words, i, c)
            c.supplier = c.supplier or supplier
            lost.extend(_Loss(d, n, how, supplier) for d in dict.fromkeys(drugs))
        if (
            not marks
            and before
            and before.sentence == c.sentence
            and _is_list(c.said)
            and lost
            and lost[-1].at == n - 1
        ):
            lost.extend(_Loss(w, n, lost[-1].how, lost[-1].supplier) for w in words if _is_drug(w))
        at = _given_at(said)
        if at >= 0:
            given = {w for w in words if _is_drug(w)} - {x.drug for x in lost if x.at == n}
            still = any(said.rfind(w) > at for w in ("HET", "KO"))
            lost = [
                x
                for x in lost
                if any(_NEXT_HOUSE.search(d.said) for d in clauses[x.at + 1 : n + 1])
                or (still and x.at == n)
                or (given and x.drug not in given and "DU" not in given)
            ]
    return lost


# Báo cáo nhiều hộ: "số nhà 19 đã được cấp insulin" không có nghĩa là số nhà 15 cũng có
_NEXT_HOUSE = re.compile(
    r"\b(?:qnum nha|(?:nha|ho) (?:qnum )?\d+|(?:nha|ho) qai (?!(?:qai|qda|da|dang|van|gio|nay|cung|deu|thi|duoc|co)\b)\w+|(?:to|ap|thon|doi) \d+)\b"
)


def _given_at(said: str) -> int:
    """Vị trí lời "đã có người đưa tới", -1 nếu không có. "Không ra tiệm mua được" thì chưa có."""
    if _WRONG_ONE.search(said) or _OTHER_GOT_IT.search(said):
        return -1
    for m in _GIVEN.finditer(said):
        # "phát mì tôm cho rồi", "mì thì xin được rồi": đọc cả thứ đứng trước
        before = [
            w for w in said[: m.start()].split()[-4:] if w not in ("ghe", "xuong", "quan")
        ]  # "đội xuồng đã đưa tới"
        given = " ".join([*before, m.group()])
        if _GOODS.search(given) and not re.search(r"\bD[A-Z]\b", given):
            continue
        if not _NOT_YET.search(" ".join(said[: m.start()].split()[-6:])):
            return m.start()
    return -1


def _is_list(said: str) -> bool:
    words = said.split()
    drugs = [w for w in words if _is_drug(w)]
    rest = " ".join(w for w in words if not _is_drug(w))
    return (
        bool(drugs)
        and _is_drug(next((w for w in words if w not in ("voi", "va", "ca", "lan")), ""))
        and bool(_LIST_REST.match(rest))
    )


# "Tủ thuốc hết insulin rồi, mẹ em chích ngày 2 lần": có người đang phải dùng đúng thứ đó
_USES_IT = re.compile(rf"\b(?:{_SOMEONE})(?: \w+){{0,3}} (?:chich|tiem|uong|xit|xai|dung)\b")


def _severity(x: _Loss, whole: str, stuck: bool, covered: bool, weakening: bool) -> Supply:
    if x.drug == "DO" and x.how != "NGO":
        if x.supplier and _ON_OXYGEN.search(whole):  # trạm hết ôxy mà đang có bệnh nhân thở máy
            return Supply.LIFE
        return Supply.SHORT if x.supplier or x.how == "RE" else Supply.LIFE
    if x.supplier and x.drug == "DV" and _FLOODED_PLACE.search(whole) and not _RESTOCK.search(whole):
        return Supply.UNSURE  # "trạm y tế ngập, hết insulin rồi": trạm hết hay người gửi hết?
    if x.how == "NGO":
        return Supply.UNSURE if x.drug in ("DV", "DO", "DT") and not x.supplier else Supply.SHORT
    if x.supplier and x.drug == "DV" and _USES_IT.search(whole):
        return Supply.UNSURE
    if x.drug == "DM" or x.supplier or x.how == "SAP" or x.drug == "DC" or (x.how == "QUEN" and not stuck):
        return Supply.SHORT
    breathing = bool(_BREATHING.search(whole))
    if (
        x.drug == "DV"
        or (x.drug in ("DP", "DX") and (breathing or "DV" in whole))
        or (x.drug == "DT" and _DIABETES.search(whole))
        or (x.drug in ("DU", "DT", "DX") and not covered and (breathing or _VITAL_ILLNESS.search(whole)))
    ):
        return Supply.LIFE
    long_term = x.drug == "DL" or bool(_LONG_TERM_ILLNESS.search(whole) or _VITAL_ILLNESS.search(whole))
    return Supply.LIFE if long_term and weakening else Supply.SHORT


def _oxygen(clauses: list[_Clause]) -> bool:
    """Đang cần ôxy, bình sắp cạn, máy tạo ôxy hỏng. Hết hẳn thì ``_losses`` đã đọc."""
    here = any("DO" in c.said.split() for c in clauses)
    on_machine = any(_ON_MACHINE.search(c.said) for c in clauses)
    refilled = max(
        (n for n, c in enumerate(clauses) if _NEW_BOTTLE.search(c.said) and _given_at(c.said) >= 0),
        default=-1,
    )
    for n, c in enumerate(clauses):
        if (
            c.supplier
            or n < refilled
            or c.said.startswith("PLACE")
            or _NOT_A_PATIENT.search(c.said)
            or _IN_RESERVE.search(c.said)
        ):
            continue
        if on_machine and _THE_MACHINE_DOWN.search(c.said):
            return True
        if _NEEDS_OXYGEN.search(c.said) or _MACHINE_DOWN.search(c.said):
            return True
        if here and _LITTLE_OXYGEN.search(c.said) and "DV" not in c.said:
            return True
    return False


def _missed_treatment(clauses: list[_Clause], whole: str) -> bool:
    if "LOC" in whole:
        joined = " , ".join(c.said for c in clauses)
        m = _MISSED_DIALYSIS.search(joined)
        if m and not _DIALYSIS_FINE.search(m.group()):
            return True
    injects = "DV" in whole or (_DIABETES.search(whole) and re.search(r"\b(?:tiem|chich|DT)\b", whole))
    return bool(injects) and any(_MISSED_SHOT.search(c.said) for c in clauses)


# Xuống dòng giữa câu: "hết thuốc huyết áp,\nthuốc tim". Sau dấu hết câu, dòng trống, trước gạch đầu dòng thì là câu mới
_SOFT_BREAK = re.compile(r"(?<![.!?…:;\n])[^\S\n]*\n(?!\s*(?:[-*•+\n]|\d+[.)]))")


def read_supply(text: str, whole_text: str | None = None, *, open_text: str | None = None) -> Supply:
    """``text``: tin đã bỏ chuyện cũ, đùa, thú nuôi (``without_settled(..., keep_recovered=True)``), bản NFC chữ thường.

    ``whole_text``: cả tin, chỉ để biết người bệnh bị gì ("đặt stent năm ngoái"). ``open_text``: phần còn mở, để tìm triệu chứng của
    lúc này. Không đưa hai bản đó thì dùng ``text``.
    """
    level = _read(text, whole_text, open_text)
    joined = _SOFT_BREAK.sub(" ", text)
    # không biết chỗ xuống dòng là hết câu hay ngắt giữa câu: đọc cả hai cách, lấy mức nặng hơn
    return level if joined == text else max(level, _read(joined, whole_text, open_text))


def _read(text: str, whole_text: str | None, open_text: str | None) -> Supply:
    if not _MAYBE.search(normalize_for_match(text)) and not (
        whole_text is not None and _HET.search(text) and _MAYBE.search(normalize_for_match(whole_text))
    ):
        return Supply.NONE
    clauses = _clauses(text)
    whole = " , ".join(c.said for c in clauses)
    if whole_text is not None and whole_text != text:
        whole = " , ".join((whole, *(c.said for c in _clauses(whole_text))))
    lost = _losses(clauses)
    if _oxygen(clauses) or _missed_treatment(clauses, whole):
        return Supply.LIFE
    lost = [x for x in lost if x.drug != "DO" or not _NOT_A_PATIENT.search(clauses[x.at].said)]
    for x in lost:
        if x.drug == "DO" and _IN_RESERVE.search(clauses[x.at].said):
            x.how = "RE"
    if any(x.how == "NGO" for x in lost) and _NOT_A_PATIENT.search(whole):
        lost = [x for x in lost if x.how != "NGO"]
    if _NOT_REAL.search(whole) or (
        _ANIMALS.search(whole) and _ANIMAL_PATIENT.search(whole) and not _PATIENT.search(whole)
    ):
        return Supply.NONE
    if not lost:
        if "DV" in whole and _loss_unaccounted_for(clauses):
            return Supply.UNSURE
        return Supply.SHORT if _running_low(clauses) else Supply.NONE
    stuck = bool(_CANNOT_RETURN.search(whole)) or (
        bool(_CANNOT_GO_BACK.search(whole)) and not _WENT_BACK.search(whole)
    )
    covered = bool(_ENOUGH.search(whole))
    weakening = shows_symptoms(text if open_text is None else open_text)
    unique = {(x.drug, x.how, x.supplier): x for x in lost}  # tin lặp một câu thì chỉ xét một lần
    return _worst(_severity(x, whole, stuck, covered, weakening) for x in unique.values())


def _loss_unaccounted_for(clauses: list[_Clause]) -> bool:
    """Lưới dưới các luật ở trên: có lời báo hết cạnh tên thuốc sống còn mà không luật nào nối được hai thứ.

    "Mới nhận insulin tuần trước, giờ hết sạch rồi" (tên thuốc nằm ở vế kể chuyện cũ), "insulin để tủ lạnh mất điện hết rồi".
    Đã có người đưa tới, hay nói thẳng là còn, thì thôi.
    """
    if any(_given_at(c.said) >= 0 or _ENOUGH.search(c.said) or "PLACE" in c.said for c in clauses):
        return False
    for c in clauses:
        said = _with_losses(c.said)
        if _BARE_LOSS.search(said):
            return True
        m = _VITAL_THEN_GONE.search(said)
        if m and (
            not _something_else(m.group().split(), len(m.group().split()) - 1) or "mat dien HET" in said
        ):
            return True
    return False


def _running_low(clauses: list[_Clause]) -> bool:
    if any(_NO_MORE_NEEDED.search(c.said) and not _GOODS.search(c.said) for c in clauses):
        return False
    named = False
    for c in clauses:
        named = named or any(_is_drug(w) and w != "DC" for w in c.said.split())
        if _KEEP_COLD.search(c.said) and any("DV" in d.said.split() for d in clauses):
            return True
        if named and "PLACE" not in c.said and (_RUNNING_LOW.search(c.said) or _LASTS.search(c.said)):
            return True
        if "PLACE" in c.said and "DO" in c.said and re.search(r"\bcan\b", c.said):
            return True
    return False


def _worst(levels: Iterable[Supply]) -> Supply:
    return max(levels, default=Supply.NONE)


__all__ = ["Supply", "read_supply"]
