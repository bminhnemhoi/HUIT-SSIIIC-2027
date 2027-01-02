"""Bỏ các vế KHÔNG nói về một người đang nguy hiểm lúc này, trước khi dò dấu hiệu cấp cứu y tế (F07 T052).

Từ cấp cứu hay nằm trong những câu vô hại: "tháng trước ba em hôn mê, giờ khỏe rồi", "xin tờ rơi cách nhận biết đột quỵ", "chó
nhà em bị rắn cắn". Phần này bỏ đúng vế đó và giữ mọi vế còn lại, nên "ba em khỏe rồi, còn mẹ em khó thở" vẫn đọc ra người mẹ.

Nguyên tắc: chỉ bỏ khi câu nói rõ. Không chắc thì giữ, vì bỏ nhầm là mất một ca cấp cứu.

Lưới dưới các luật bỏ: ``doubtful`` trả lại các vế bị bỏ vì một lý do YẾU (câu có chữ của lời tuyên truyền, lời đùa, con vật gõ không
dấu). ``rules.analyse`` dò lại dấu hiệu nặng trên đúng các vế đó; thấy thì tin sang người trực, không im lặng thành P3.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum

from cuunan.extraction.drugs import OTHER_NAMES, VITAL_NAMES
from cuunan.nlp.normalize import normalize_for_match

_CLAUSE = re.compile(r"([.,;:!?…()\n]+|\s(?=(?:nhưng|nhung|còn thì|con thi|chứ|chu khong)\s))")
_SPACES = re.compile(r"\s+")

# Lời dặn hay nỗi lo về một tai nạn chưa có: "tránh ngộ độc sau lũ", "sợ rắn cắn". "Trong phòng ngộ độc hết rồi" thì không.
_ACCIDENT = (
    r"(?:rắn cắn|ran can|ngộ độc|ngo doc|đuối nước|duoi nuoc|điện giật|dien giat|giật điện|giat dien|đột quỵ|dot quy"
    r"|bị giật|bi giat|giật|tai nạn|tai nan|chấn thương|chan thuong|bị thương|bi thuong|bỏng|phỏng|sốc nhiệt|soc nhiet|nhiễm trùng|nhiem trung"
    r"|uốn ván|uon van|tự tử|tu tu|co giật|co giat|ngạt khí|ngat khi|ngạt)"
)
PREVENTED = re.compile(
    r"\b(?:(?<!trong )(?<!căn )(?<!can )(?<!ở )(?<!o )(?:phòng|phong)(?: (?:tránh|ngừa|chống|tranh|ngua|chong))?|đề phòng|de phong"
    r"|tránh|tranh|kẻo|keo|ngừa|ngua|khỏi|khoi|dễ|de|cách xử lý|cach xu ly|cách nhận biết|cach nhan biet|sơ cứu|so cuu|tiêm|tiem|chích|chich|mũi|mui)"
    rf"(?: (?:bị|bi))? {_ACCIDENT}\b(?! (?:rồi|roi|hết|nặng|nang)\b)"
    r"|\bsợ (?:để )?lâu(?: ngày| quá)?(?: \w+){0,2} (?:đột quỵ|tai biến|nhồi máu)\b"
    r"|\b(?:sợ|so)(?: (?:bị|bi))? (?:rắn cắn|ran can|điện giật|dien giat|đuối nước|duoi nuoc)\b(?! (?:rồi|roi)\b)"
)
# "Không có ai bị giật hay bị gì hết", "hiện không có ca nào"
_NOBODY = re.compile(
    r"\b0 (?:nguoi|ca|ai|ho)(?: \w+){1,4}$|\b(khong|chua|chang)( (co|thay))? ((ai|nguoi nao|ca nao)\b( (bi|sao|gi|het|ca)\b.*)?|ca (cap cuu|nang|benh|nguy kich)( nao)?)$"
)

# ---- chuyện đã qua
# "thằng trước nhà", "chị Lan trước cổng": chỉ chỗ đứng, không phải thời gian
NOT_A_PLACE = r"(?! (cua|mat|ngo|san|cong|cho|truong|xe|hien|duong|bai|dong|ruong|troi|vuon|song|bo|hanh lang|giua|mua|nen|dat|sau|tram|mieu)\b)(?! nha\b(?! (em|toi|tui|minh|con|chau)\b))"
_LONG_AGO = re.compile(
    rf"\b(truoc (day|gio|kia|hay|thuong)|hoi (truoc{NOT_A_PLACE}|do|nho|nam|xua)|ngay (xua|truoc{NOT_A_PLACE})|(dot|tran|con|mua)( (lut|lu|bao|mua|ngap))? truoc{NOT_A_PLACE}"
    rf"|(?<!chi )(?<!co )(?<!ba )(?<!em )(?<!me )(?<!be )lan truoc{NOT_A_PLACE}|(?<!mot )(?<!hai )(?<!ba )(?<!may )(?<!\d )(dau |cuoi |hoi |giua )?(thang|tuan) (truoc|roi|vua roi){NOT_A_PLACE}"
    rf"|(he |hoi |mua )?nam (ngoai|kia|truoc|roi){NOT_A_PLACE}|hoi( \w+)? (19|20)\d\d|(19\d\d|20[01]\d|202[0-3])"
    r"|(\d+|may|hai|ba|bon|muoi|chuc) (nam|thang|tuan) truoc|hoi (\w+ )?\d+ tuoi|lau roi|luc (con )?nho)\b"
)
# Gõ có dấu thì "năm ngoái" phải có chữ "năm": "ông cụ nằm ngoài sân" không phải chuyện cũ
_A_YEAR = re.compile(r"\bnam (ngoai|kia|truoc|roi)\b")
# "Hết insulin TỪ tuần trước", "từ 2 ngày trước tới giờ": mốc bắt đầu của chuyện đang xảy ra
_SINCE = re.compile(
    r"\btu( (dau|cuoi|giua|hoi|dot|lan|tran|\d+|may|hai|ba|bon|nam|muoi|chuc))* (thang|tuan|ngay|dot|nam|hoi|lan|tran|con|mua)( \w+)? ?(truoc|roi|ngoai|vua roi)$"
    r"|\b(\d+|may|hai|ba|bon|nam) ngay truoc$"
)
# Có dấu thì không lẫn với "nằm ngoài", "thằng trước nhà": không cần xét chữ đứng sau
_LONG_AGO_ACCENTED = re.compile(
    r"\bnăm (?:ngoái|kia|trước|rồi)\b|\b(?:tháng|tuần|đợt|trận|mùa|lần|hồi|ngày)(?: (?:lụt|lũ|bão|mưa|ngập))? (?:trước|xưa)\b(?! (?:nhà|cửa|mặt))"
)
# "nước cao hơn năm 2020", "y như đợt lũ trước": đem ra so, chuyện đang nói là chuyện bây giờ
_COMPARED = re.compile(r"\b(nhu|bang|hon|giong|qua|vuot|ky luc|so voi|chua tung)( \w+){0,3} $")
# "tiền sử hen, khó thở": chỉ mấy chữ ngay sau là tiền sử
_RECORD = re.compile(
    r"\b(tien su|di chung|(?<!lung )tung (bi|co|mac|len|dot|tai|trai|nam|phai))( (?!(gio|nay|dang|vua|kho tho|bat tinh|co giat luc)\b)\w+){0,4}"
)
_NOW_AGAIN = re.compile(
    r"\b(gio|bay gio|hom nay|(sang|trua|chieu|toi|dem|khuya) nay|hien|vua|dang|tu nhien|dot nhien|tu (sang|trua|chieu|toi|dem|khuya|hom)|moi (bi|day)|nay (lai|bi|dang|len|tai phat)|(nam|dot|lan|tran|con|thang|tuan) (nay|vua)|tai phat|lai (bi|len)|van con|(den|toi) (nay|gio)|(may|\d+|hai|ba) (bua|ngay|hom) nay)\b"
)
# ---- đã ổn
_FINE = re.compile(
    r"\b(khoe (re|manh|roi|lai|khoan|ca|ru|nhu|han)|(dang|van|deu|van con|gio|nay|cung|me con|rat)( \w+)? khoe|khoe$|binh thuong|on (dinh|roi|ca)|da on|van on|deu on|deu tot|do (roi|nhieu|hon)"
    r"|het (dau|sot|ngua|benh|sung|nhuc|kho tho|chong mat|non|oi|chay mau|co giat|han)( (roi|han))?|khong (len|bi|co|thay|tai phat)( \w+)? con( nao| gi)?$|khong can (ai|cuu|cap cuu|toi|den)\b|(?<!bat )tinh (lai roi|roi|queo|tao)|(hien|gio|nay|da) tinh$|da (khoi|qua khoi|tinh|do)|khong (sao|van de gi|nghiem trong|nguy hiem|dang ngai)(?! (keo|nhac|goi|ngu|tho|cuu))"
    r"|khong (bi|co) (gi|sao)( (?!(an|uong|chich|xai|dung|nau|mac|xit)\b)\w+)?$|khong bi lai|khong ai (bi )?(sao|gi|thuong)|(nhe|so) (thoi|so|ma|hoi)|bi nhe|tray (nhe|so|xuoc|da)|xuoc (nhe|da)"
    r"|da (bang|so cuu|xuat vien|ve nha|khau|ra vien)|(xuat|ra) vien( \w+){0,3}( roi)?$|(bang|dan bang|rua)( \w+){0,3} roi|len da non|lanh (roi|han)|an (ngon|ngu|uong) (tot|duoc|binh thuong)|an (het|to|duoc)( \w+){0,3} (chen|bat|to)"
    r"|cap cuu thanh cong|da( duoc)?( \w+){0,5} (dua|cho|chuyen|cang|khieng|vot|cong)( \w+){0,3} (len bo an toan|benh vien|tram y te|tram xa|nhap vien)|mau( da)? cam( duoc)? (roi|r)|chay (choi|nhay)|choi (binh thuong|nhu thuong)|bu (tot|manh|binh thuong)|thoang (roi|lai)|(xep|het nhuc|het sung)( \w+)?( roi)?|gap (ra )?duoc (lien|roi|ra)|lay ra duoc)\b"
)
# "không khỏe", "nói không sao mà mặt xanh": không phải đã ổn
_NOT_FINE = re.compile(
    r"\b(khong|chua|chang|ko|k)( (con|duoc|he|thay|may|that))* (khoe|on|binh thuong)\b|\b(noi|bao|keu|tuong|nghi|cu)( \w+)? (la )?(khong sao|on|khoe)\b"
)
_STILL_BAD = re.compile(
    r"\b(van|con|cu|lai|moi luc)( \w+){0,2} (chay mau|chay|ra mau|dau|kho|sot|xiu|ngat|lo mo|lo do|li bi|lu du|me|co giat|giat|non|oi|sung|tim|yeu|met|run)\b(?! (nhay|choi|tot|ngon|cau dao|dien))|\bkhong (cam|ngung|dung)( duoc)?\b"
    r"|\b(nang (hon|them|len)|tro nang|tro lai nang|xau (hon|di))\b"
)
# Vế "ổn" nói về nhà, nước, đường sá thì không phải người bệnh đã ổn
_ABOUT_PLACE = re.compile(
    r"\b(nuoc|duong|xom|khu|thon|ap|dien|mang|song|nha (em|toi|tui|minh|con|chau|chung|bac|chu|cua))\b"
)
# ---- hỏi để tuyên truyền, làm bài, in tờ rơi
_EDUCATION = re.compile(
    r"\b(muon biet de|to roi|tuyen truyen|thuyet trinh|tap huan|dau hieu nhan biet|cach nhan biet|bang (thong tin|tin)|ky nang( \w+)?|tai lieu|bai (bao|viet|giang|tap lam)|lich( kham|( \w+)? tiem|( \w+)? chich)|lop( \w+)? (hoc(?! (\w+ )?(truong|sap|do))|day|so cuu)|dang ky hoc|cam nang|poster|ap phich|loa (xa|phuong|phat thanh)(?! (hu|khong|bi|im|tat))|vi sao nguoi (?!ta\b)|lop so cap cuu|phat (them |lai )?(loa|cau))\b"
)
# "Chia sẻ để mọi người biết", "phòng khi cần", "dấu hiệu này là gì": hay đứng ngay trong tin có người bệnh thật, nên chỉ bỏ vế
# không nhắc ai cụ thể. Câu hỏi dấu hiệu thì chỉ bỏ đúng vế hỏi, phần sau là lời kể.
_SHARING = re.compile(r"\b((chia se|dang)( \w+)? (de|cho)( \w+){0,3} biet|phong khi can)\b")
_WHAT_SIGN = re.compile(r"\bdau hieu( \w+){1,4} la gi\b")
# "Đang diễn tập": cả tin. "Không phải diễn tập đâu, có người bất tỉnh": không
_DRILL_WORDS = re.compile(r"(?<!khong phai )(?<!khong phai la )(?<!chang phai )\bdien tap\b")
# "Nếu người bị nạn không thở thì hô hấp nhân tạo": lời chỉ dẫn, chưa có ai bị
_IF_SOMEBODY = re.compile(
    r"\b(nha ai|nha nao|ai|ba con nao)( co| can)?( nguoi)?( benh)?( \w+){1,8} thi (nhan|goi|alo|bao|lien he|den|ra|qua)\b|\b(neu|khi|gap)( (co|gap|thay))? (nguoi|ai|nan nhan)( \w+){1,8} thi\b"
)
_FOR_REAL = re.compile(
    r"(?<!ai bị )(?<!không bị )(?<!không phải )(?<!không có ca )(?<!không có gì )\b(?:thật|thiệt)\b(?! (?:là|ra|sự))"
)
_SOMEBODY_HAS_IT = re.compile(
    r"\b(ong|ba|bo|me|ma|cha|vo|chong|chu|bac|co|con|chau|be|anh|chi|em)( (toi|em|tui|minh|con|chau|noi|ngoai|nha|gai|trai|ut|hai))+( (dang|vua|moi|tu nhien|lai))* (bi|len con|kho|ngat|sot)\b"
)
_ADDRESSING = re.compile(
    r"\b(cho|xin|nho)( phep)? (em|chau|con|toi|tui|minh|chi|anh)( \w+)? (hoi|xin|biet)\b"
)
# ---- vật nuôi, máy móc, nói đùa
_ANIMAL = re.compile(
    r"\b(con (bo (cai|sua|me|vang|lai|duc)|cho|meo|bo|trau|heo|lon|ga|vit|de|ngua|cun|mu?c|vang)|(dan|bay|may con) (vit|ga|heo|lon|trau|bo|de|cho|meo|ngan|ngong)|(heo|lon|meo|cun)( (nha|cua))? (em|toi|tui|minh|con|chau)|con (ven|milu|mun) (nha|cua)|thu y)\b"
)
# "Bà con cho em xin", "ai còn cho mượn": gấp lại thành "con chó". Gõ có dấu thì chó thật đã có ``_DOG``
_CON_CHO = re.compile(r"\b(?:còn|con) (?:cho|bỏ|bó|để)\b")
_CON_CHO_PLAIN = re.compile(
    r"\b(ba|ai|me|noi|ngoai|ong) con (cho|bo)\b|\bcon cho (em|toi|tui|minh|con|chau|xin|muon)\b(?! (bi|an|sua|can))"
)
_DOG = re.compile(r"\bchó\b")  # "gọi cho em" gõ không dấu cũng thành "cho em": chỉ nhận khi có dấu
_ANIMAL_ATTACKS = re.compile(
    r"\bbi (con |may con )?(cho|meo|trau|bo|heo|lon)\b|\b(can|cao|huc|da|dop|tap|duoi) (\w+ )?(em|toi|tui|con|chau|be|nguoi|vao|trung|chan|tay|ong|ba)\b"
)
_ANIMAL_SICK = re.compile(
    r"\b(bo an|om|benh|an (trung|phai)|kho tho|co giat|sui bot|sot|bi (te|liet)|sap chet)\b"
)
_PERSON_OR_PLEA = re.compile(
    r"\b(?:em|tôi|toi(?! (?:qua|nay))|tui|mình|minh|nhà|nha|người|nguoi|cứu|cuu|giúp|giup|gấp|gap|khẩn|khan|khó thở|kho tho|tức ngực|tuc nguc|đau|dau|mệt|met)\b"
)
# "Dắt con bò đi tránh lũ ba em ngất xỉu": con vật chỉ là việc đang làm
_WITH_ANIMAL = re.compile(
    r"\b(dat|giu|lua|duoi|keo|cuu|nhot|bat|cuoi|om|buoc|vot|cho|di tim|tim)( \w+){0,2} (con|dan|bay|cho|bo|trau|heo|ga|vit|meo)\b"
)
_MACHINE = re.compile(
    r"\b(may (giat|bom|phat|no|tinh|cay|say|lanh)|tu lanh|quat|dien thoai|laptop|wifi|xe may)\b"
)
# "Tưởng nước cuốn mất túi thuốc, ai dè nó nằm dưới đáy ba lô": vế "tưởng" là chuyện không có thật
_THOUGHT = re.compile(r"\b(tuong|nghe la|nghe noi|nghe dau|cu ngo)\b")
_THOUGHT_FINE = re.compile(r"\b(?:còn|vẫn|ổn|khỏe|đủ|bình thường|không sao|van|binh thuong|khong sao)\b")
_TURNS_OUT = re.compile(r"\b(te ra|hoa ra|thi ra|ai de|ai ngo|ai dau|hoa ra la)\b")
_LIKE = re.compile(r"\bnhu( la)?( \w+)? (len con|bi|sap)( \w+){1,3}")
_FIGURE = re.compile(
    r"\bnh[àa](?: \w+)? b[ịi] ng[ắa]t\b(?= (?:từ|tu|điện|dien))|\btrên phim (?:hay |cũng |thường )?(?:có|kể|chiếu) (?:ông|bà|người|cảnh|anh|chị|cô|chú|thằng|nhân vật|mấy|đoạn)\b[^.!?\n]*"
    # "có giặt tay" gõ không dấu, không phải "co giật tay": phải có cả chuyện phơi hay máy giặt, và không ai bị điện giật
    r"|\bco giat (?:tay(?! chan)|do|ao|quan ao|chan men)\b(?=[^.!?\n]*\b(?:phoi|may giat)\b)(?![^.!?\n]*\b(?:dien|cham|cuu)\b)|"
    r"\bnhư thể (?:tui|tôi|mình|em|anh|chị|trời|ai|cả nhà)\b(?: \w+){1,9}"
    r"|\b(?:xem|coi) lại (?:clip|video|phim)\b(?=[^.!?\n]*\b(?:năm (?:ngoái|kia|trước|xưa|\d+)|(?:hồi|đợt|trận|lũ|bão) (?:trước|xưa|năm)|rớt nước mắt)\b)[^.!?\n]*"
    r"|\b(?<!không phải )(?<!không )(?:gửi|nhắn|bấm) bậy (?:câu|tin|chữ|lung tung|mấy|cái)\b[^,.;!?\n]*|"
    r"\b(?:muốn|muon) (?:ngất |ngat )?(?:xỉu|xiu|ngất|ngat)(?: (?:luôn|ngang|ngửa|luon|ngua|trời|troi|quá trời|đây))+\b"
    r"|\b(?:nóng|buồn|chán|thơm|ngon|cười|mắc cười|rét|cắn|ngứa|buồn ngủ|nong|buon|chan|cuoi|ret|ngua) (?:muốn |muon )?(?:chết|chet)(?: (?:đi|được|mất|luôn|di|duoc|mat|luon))*\b"
    r"|\b(?:lúa|lua|rau|vườn|vuon|cây|tôm|tom)(?: \w+){0,2} (?:ngộp|ngop|ngạt|ngat)\b|\b(?:đói|xót|buồn cười|thèm|nóng|doi|them|nong) (?:muốn )?(?:xỉu|xiu)\b"
    r"|\b(?:giá|tăng|đắt|đông|kẹt xe|gia|tang|dat|dong|ket xe)\b(?: \w+){0,6} (?:nghẹt|ngộp|nghet|ngop) (?:thở|tho)\b"
    r"|\b(?:đau|dau) tim (?:luôn|luon|vì|vi)\b"
)
# "Nhìn giá mà em muốn lên cơn đau tim"; "ba em muốn lên cơn đau tim" thì là người bệnh
_HEART_JOKE = re.compile(
    r"\b(?:muốn|muon) (?:lên cơn |len con |bị |bi )?(?:đau tim|dau tim|đột quỵ|dot quy)\b(?! (?:rồi|roi))"
)
# "Nước ngoài đường tới ngực nhưng nhà em nền cao, chưa vô giọt nào"
_HOUSE_DRY = re.compile(
    r"\b(chua|khong)( \w+)? (vo|vao)( \w+)? (giot|nha|toi nha|san|trong nha)\b|\bnha( \w+){0,4} (kho rao|kho queo|con kho|khong ngap|chua ngap)\b"
)
_DEEP_ROAD = re.compile(
    r"\b(?:nước|nuoc) (?:ngoài|dưới|trên|ngoai|duoi|tren) (?:đường|ngõ|hẻm|ruộng|đồng|duong|ngo|hem|ruong|dong)(?: \w+){0,4} (?:tới|đến|ngang|cao|sâu|toi|den|cao|sau) (?:\w+ )?(?:ngực|cổ|đầu|bụng|người|nguc|co|dau|bung|nguoi)\b"
)
# Chuyện trong phim, trên ti vi, trong bài tập, trong sổ sách: cả câu không phải lời báo nạn
_FICTION = re.compile(
    r"\b(?:(?:xem|coi) phim|(?:xem|coi|đọc|doc) (?:ti vi|tivi|truyện|truyen|báo|thời sự|thoi su))(?: (?!(?:thì|thi|mà|ma|ba|má|mẹ|me|bố|bo|ông|ong|bà|con|cháu|bé|be|chồng|vợ)\b)\w+){0,2} (?:thấy|thay|có|co)\b"
    r"(?! (?:ba|má|mẹ|me|bố|bo|ông|ong|bà|con|cháu|chau|bé|be|chồng|chong|vợ|em)\b(?! con))|\bphim\b(?: \w+){0,5} (?:(?<!tới )(?<!đến )đoạn|có cảnh|kể|co doan|co canh|ke)\b"
)
_PAPERWORK = re.compile(
    r"\b(?:tiểu thuyết|bài tập|bài văn|số liệu (?:cũ|này)|làm hồ sơ|bổ sung (?:sổ|hồ sơ)|tổng kết|báo cáo (?:bổ sung|tổng hợp)|tieu thuyet|bai tap|so lieu (?:cu|nay)|lam ho so|bo sung so|tong ket|bao cao (?:bo sung|tong hop))\b"
)
# "Nếu nước dâng tới mái thì gọi số nào": gõ có dấu nên không lẫn với "nếu ... đang"
# "Nếu không ai tới thì bà cụ chết mất" thì là lời kêu cứu, giữ nguyên
_WHAT_IF = re.compile(
    r"\b(?:nếu|giả sử|ví dụ|phòng khi|lỡ)\s+(?:(?!cứu|đang|không|chưa|ko|chẳng)\w+\s+){1,10}?thì\b(?:(?!\b(?:cứu|giúp|gấp)\b)[^.,;!?\n])*"
)
_ZODIAC_YEAR = re.compile(r"\bnăm (?:tý|sửu|dần|mão|mẹo|thìn|tỵ|tị|ngọ|mùi|dậu|tuất|hợi)\b")
# "Xin đính chính: ông chỉ ngủ say", "con em bị rắn cắn, coi kỹ lại là sợi dây chun": lời báo trước đó không đúng. Phải có cả lời
# rút lại lẫn chuyện thật ra là gì, và không kêu gấp; bỏ vì lý do yếu nên người trực vẫn đọc.
_RETRACTS = re.compile(
    r"\b(dinh chinh|rut lai tin|xin loi( \w+){0,3} (lam phien|lam hoang|hoang mang)|xin loi (ca nhom|ba con|moi nguoi)|lam phien( \w+){0,4} (nua dem|mat ngu)|(nhan|bao) nham(?! (thon|ap|xom|xa|dia chi|cho|duong|khu|nha))|nhin nham|hoang qua nhan|nghich dien thoai|nhan gion|gion voi|lon (qua )?so|khong phai cu nguoi|khoi cu nguoi)\b"
)
_CALLED_BEFORE = re.compile(r"\b(tin|loi) (cau cuu|keu cuu)\b|\b(so|cap) cuu\b")
_REALLY = re.compile(
    r"\b(chi (la|ngu|dau|tray)|(?<!co )(?<!khong )la do|hoa ra|coi( ky)? lai|khong co (vet )?gi|khong co ai benh|dang ngoi|di ngu|di hoc|an com roi|tinh queo|ngu (say|ngay|trua)|binh thuong)\b"
)
_JOKE = re.compile(
    r"[=:]\)|\b(?:haha|hihi|kkk|(?:deadline|bài tập|bai tap|(?<!còn )(?<!vẫn )(?<!đang )(?<!mỉm )cười(?! (?:với|nói|được|tươi|đùa))))\b"
)

_KIN = re.compile(
    r"\b(ong|ba|bo|cha|tia|me|ma|vo|chong|chu|bac|co|cau|di|mo|thim|anh|chi|em gai|em trai|con (?:em|toi|tui|minh|gai|trai)|chau|be|thang(?: \w+)?|dua|hang xom|nguoi)\b"
)
_KIN_ACCENTED = {
    "chú": "chu", "bác": "bac", "cô": "co", "cậu": "cau", "dì": "di", "cụ": "ong", "mợ": "mo", "thím": "thim", "mệ": "ba", "má": "me", "mạ": "me",
    "ổng": "ong", "bả": "ba", "ảnh": "anh", "chỉ": "chi", "nó": "",
}  # fmt: skip
_ANYONE = re.compile(r"\b(ai cung|ca nha|moi nguoi|khong ai|ca hai|me con|ai nay|deu)\b")
_SAME = {"bo": "bo", "cha": "bo", "tia": "bo", "ba": "ba", "me": "me", "ma": "me"}
# gõ không dấu "ba" là bố hay bà, "co", "di", "cau" thường không phải người
_VAGUE = {"co", "di", "cau", "mo", "bac", "chu", "chi", "anh"}


@dataclass(frozen=True)
class Clause:
    raw: str  # chữ thường, còn dấu
    said: str  # dạng gấp
    end: str  # dấu ngắt theo sau

    @property
    def marked(self) -> bool:
        """Gõ có dấu: phân biệt được "năm ngoái" với "nằm ngoài", "cô" với "có"."""
        return not self.raw.isascii()


# Vế báo hết thuốc đứng sau một vế kể chuyện cũ: "đặt stent năm ngoái, hết thuốc chống đông rồi" là chuyện bây giờ
_DRUG = rf"(thuoc(?! (la|lao|tru|xit muoi)\b)|xit|dich loc|oxy|oxi|o xy|{VITAL_NAMES}|{OTHER_NAMES})"
_RUN_OUT = re.compile(
    rf"\b(het|khong con|troi|uot|hu|cuon|mat)\b( \w+){{0,3}} {_DRUG}\b|\b{_DRUG}\b( \w+){{0,6}} (het|khong con|troi|uot|cuon|mat)\b"
)
_YES = re.compile(
    r"\bdạ\b(?! dày)"
)  # "dạ" gấp thành "da" như "đã": "dạ cho em hỏi trạm y tế" không phải "đã chở tới trạm"
_CU = re.compile(r"\bcụ\b")  # gấp lại thành "cu" như "cứ": "cụ bà khó thở" không phải "cứ khó thở"


# "Nhà không ai sao chỉ có bà nội bất tỉnh", "ông ngoại đỡ rồi mà bà lại khó thở": người ổn và người nguy nằm chung một vế
_BUT_ONE = re.compile(
    r"\b((?:không|chẳng|chả|chưa|khong|chang|chua)(?: có| co)? ai(?: (?:bị|hề|làm|bi|he|lam))?(?: (?:sao|gì|chi|hết|cả|gi|het|ca))+"
    r"|(?:không|khong) sao(?: (?:hết|cả|het|ca))?|(?:đỡ|ổn|khỏe|khoẻ|tỉnh|an toàn|do|on|khoe|tinh|an toan)(?: (?:lại|hẳn|hết|lai|han|het))? (?:rồi|roi))"
    r" (?=(?:chỉ|riêng|nhưng|mà|chi|rieng|nhung|ma)\b)"
)


def clauses(orig: str) -> list[Clause]:
    parts = _CLAUSE.split(_BUT_ONE.sub(r"\1, ", orig))
    out: list[Clause] = []
    for i in range(0, len(parts), 2):
        raw = _SPACES.sub(" ", parts[i]).strip()
        if raw:
            said = _YES.sub("qqq", _CU.sub("ông", raw))
            out.append(Clause(raw, normalize_for_match(said), parts[i + 1] if i + 1 < len(parts) else ""))
    return out


_CALLING = re.compile(r"\b(cuu|giup|gap|khan|sos|nguy)\b")


_LYING = re.compile(
    r"\bnằm (?=(?:ngoài|trước|rồi|kia)\b)|\bnam (?=(?:ngoai|truoc) (?:san|duong|hien|le|via he|dong|bai|ruong|vuon|cua|ngo|hem|cong|song|bo|mua|troi|hanh lang|cho|do|kia|nha|be|ao)\b)",
    re.IGNORECASE,
)


_ACCIDENT_WORD = re.compile(
    r"\b(?:cắn|can|độc|doc|nước|nuoc|giật|giat|quỵ|quy|nạn|nan|thương|thuong|bỏng|phỏng|nhiệt|nhiet|trùng|trung|ván|van|tử|tu|ngạt|ngat)\b"
)
_WARNED = re.compile(
    r"\b(?:phòng|phong|tránh|tranh|kẻo|keo|ngừa|ngua|khỏi|khoi|dễ|de|cách|cach|cứu|cuu|tiêm|tiem|chích|chich|mũi|mui|sợ|so)\b"
)


def without_prevention(orig: str) -> str:
    if _WARNED.search(orig) and _ACCIDENT_WORD.search(orig):  # dò rẻ trước: mẫu đầy đủ có vài chục nhánh
        return PREVENTED.sub(" qqq ", orig)
    return orig


def lying_outside(text: str) -> str:
    """ "Nằm ngoài sân bất tỉnh" gấp lại thành "năm ngoái": chèn "ở" để mọi luật về chuyện cũ không xóa nhầm."""
    return _LYING.sub(lambda m: m.group() + ("ở " if "ằ" in m.group().lower() else "o "), text)


def _past(c: Clause) -> bool:
    if _ZODIAC_YEAR.search(c.raw):
        return True
    for m in _LONG_AGO_ACCENTED.finditer(c.raw):
        before, after = normalize_for_match(c.raw[: m.start()]), normalize_for_match(c.raw[m.end() :])
        if _SINCE.search(f"{before} {normalize_for_match(m.group())}"):
            continue
        if not _COMPARED.search(before + " ") and not _NOW_AGAIN.search(after):
            return True
    for m in _LONG_AGO.finditer(c.said):
        if _A_YEAR.search(m.group()) and (("năm" not in c.raw) if c.marked else m.group().endswith("roi")):
            continue
        if (
            _SINCE.search(c.said[: m.end()])
            or _COMPARED.search(c.said[: m.start()])
            or _NOW_AGAIN.search(c.said[m.end() :])
        ):
            continue
        return True
    return False


# Người nhà của chính người gửi: "mẹ em", "ba tôi", "nhà em", "bé nhà em"
_OWN = re.compile(
    r"\b(ong|ba|bo|me|ma|cha|vo|chong|chu|bac|co|cau|di|con|chau|be|anh|chi|noi|ngoai|nha)( (noi|ngoai|gai|trai|ut|hai|nha|ba|tu))? (toi|em|tui|minh|chau)\b"
)
_OWN_ACCENTED = re.compile(
    r"\b(?:ông|bà|ba|bố|bo|mẹ|má|mạ|cha|tía|vợ|chồng|chú|bác|cô|cậu|dì|con|cháu|bé|anh|chị|nội|ngoại|nhà)(?: (?:nội|ngoại|gái|trai|út|hai|nhà|ba|tư))? (?:tôi|em|tui|mình|cháu)\b"
)
_DAYS_AGO = re.compile(r"\b(tuan|ngay|hom|bua) (truoc|roi|vua roi)\b")


def _since_then(i: int, said: Sequence[Clause]) -> bool:
    """ "Ba hết thuốc chống đông tuần trước, giờ tê chân": hết từ tuần trước tới giờ, không phải chuyện đã xong."""
    c = said[i]
    return bool(
        i + 1 < len(said)
        and _DAYS_AGO.search(c.said)
        and _RUN_OUT.search(c.said)
        and _NOW_AGAIN.search(said[i + 1].said)
    )


_SENTENCES = re.compile(r"((?<=[.!?\n])\s+)")


def _mentions_past(text: str) -> bool:
    """Dò một lần trên cả tin: tin dài không nhắc năm cũ thì khỏi dò lại từng vế."""
    return bool(
        _LONG_AGO.search(normalize_for_match(text))
        or _LONG_AGO_ACCENTED.search(text)
        or _ZODIAC_YEAR.search(text)
    )


_SOMEONE_THERE = re.compile(
    r"\b(co|\d+|mot|may) nguoi\b|\bco tai nan\b|\bnguoi (gay|ngat|xiu|nam|chet|bat tinh)\b"
)


_ASKING = re.compile(r"\b(?:cho|xin) (?:em|cháu|chau|con|tôi|toi|tui|mình|minh) (?:hỏi|hoi|xin|biết|biet)\b")


def _own(c: Clause) -> bool:
    if c.marked:
        return bool(_OWN_ACCENTED.search(_ASKING.sub(" ", c.raw)))
    return bool(_OWN.search(_ASKING.sub(" ", c.said)))


def _unless_a_patient(m: re.Match[str]) -> str:
    before = re.split(r"[.!?\n]", m.string[: m.start()])[-1]
    before = re.sub(r"\b(?:nhà|nha) (?:em|tôi|toi|tui|mình|minh|cháu|chau)\b", " ", before)
    return m.group() if _own(Clause(before, normalize_for_match(before), "")) else " qqq "


def _watcher_is_sick(c: Clause) -> bool:
    """ "Ba em coi phim có đoạn buồn rồi ngất xỉu": người xem phim là người nhà và chính người đó có dấu hiệu nặng."""
    watching = re.search(r"\b(?:coi|xem)(?: \w+)? phim\b", c.raw)
    if not watching or not re.search(rf"\b(?:roi|thi|ma|xong)\b(?: \w+){{0,4}} {_SIGNS}\b", c.said):
        return False
    before = c.raw[: watching.start()]
    return _own(Clause(before, normalize_for_match(before), ""))


def _without_story(sentence: str) -> str:
    """Bỏ từ vế "đọc báo thấy..." trở đi, dừng ở vế nói về nhà mình: "đọc báo thấy có đoàn cứu trợ, mẹ em hết insulin"."""
    out: list[str] = []
    in_story = False
    for c in clauses(sentence):
        in_story = (bool(_FICTION.search(c.raw)) and not _watcher_is_sick(c)) or (in_story and not _own(c))
        out.append(("qqq" if in_story else c.raw) + (c.end or " "))
    return " ".join(out)


# "Van tim thay năm 2019, uống thuốc chống đông hàng ngày": vế sau là việc đang làm, không theo vế "năm 2019"
_EVERY_DAY = re.compile(
    r"\b(?:hang|moi) (?:ngay|bua|toi|sang|tuan)\b|\bngay (?:nao cung|(?:\d+|mot|hai|ba) (?:lan|cu|vien))\b|\b(?:hien|dang|van|phai) (?:uong|chich|tiem|xit|tho|dung|xai|chay than|loc)\b"
)


def without_long_ago(orig: str) -> str:
    """Bỏ vế kể chuyện năm trước, đợt trước, và lời nói quá, trước khi dò MỌI dấu hiệu nguy hiểm."""
    text = _WHAT_IF.sub(" qqq ", _FIGURE.sub(" qqq ", _HEART_JOKE.sub(_unless_a_patient, orig)))
    if (_FICTION.search(text) or _PAPERWORK.search(text)) and not _CALLING.search(normalize_for_match(text)):
        text = "".join(
            " qqq. " if _PAPERWORK.search(s) else _without_story(s) if _FICTION.search(s) else s
            for s in _SENTENCES.split(text)
        )
    if _HOUSE_DRY.search(normalize_for_match(text)):
        text = _DEEP_ROAD.sub(" qqq ", text)
    if not _mentions_past(text):
        return text
    said = clauses(text)
    past = [_past(c) and not _since_then(i, said) for i, c in enumerate(said)]
    if not any(past):
        return text
    if not _CALLING.search(normalize_for_match(text)):
        # không kêu cứu: các vế sau trong cùng câu vẫn là chuyện cũ ("Năm 2020 nhà sập, bố tôi gãy chân")
        for i in range(1, len(said)):
            same_sentence = not re.search(r"[.!?\n]", said[i - 1].end)
            past[i] = past[i] or (
                past[i - 1]
                and same_sentence
                and not _NOW_AGAIN.search(said[i].said)
                and not _RUN_OUT.search(said[i].said)
                and not _EVERY_DAY.search(said[i].said)
            )
    return " ".join(("qqq" if gone else c.raw) + (c.end or " ") for gone, c in zip(past, said, strict=True))


def _who(c: Clause) -> set[str]:
    if "co giật" in c.raw:
        c = Clause(
            c.raw.replace("co giật", " "), c.said.replace("co giat", " "), c.end
        )  # "co" không phải "cô"
    words = {_KIN_ACCENTED[w] for w in c.raw.split() if w in _KIN_ACCENTED}
    plain = not c.marked
    for m in _KIN.finditer(c.said):
        head = m.group().split()[0]
        if head in _VAGUE and not plain and head not in c.raw.split() and head not in words:
            continue  # "có", "đi", "cầu" gõ có dấu
        if head == "ma" and not plain and not {"má", "mạ"} & set(c.raw.split()):
            continue  # "mà"
        words.add(_SAME.get(head, head))
    return {w for w in words if w}


# Một người cụ thể đi liền một dấu hiệu nặng trong cùng vế. "Bà con", "em" trong "nhà em", "của ba em" thì không phải người bệnh
_SIGNS = (
    r"(?:bat tinh|kho tho|ngop tho|ngung tho|khong tho|co giat|len con|ngat|xiu|hon me|dot quy|tai bien|nhoi mau|xuat huyet|meo mieng|tim (?:tai|moi|nguoi)|tai met"
    r"|chay mau|mat mau|nguy kich|lo mo|li bi|guc|nam im|bat dong|duoi nuoc|dien giat|giat dien|bi giat|liet|gay (?:chan|tay|co|xuong)|ran can|ngo doc|nuoc cuon)"
)
_GAP = r"(?: (?!(?:khong|chua|het|neu|nho|so|tranh|chang)\b)\w+){0,4}"
_HURT = re.compile(
    rf"\b(?<!nha )(?<!cua )(?:ong|ba(?! con)|bo|me|ma|cha|vo|chong|chu|bac|con|chau|be|anh|em|noi|ngoai|(?:dua|thang|con|tui)(?: (?:nho|be|nhoc))|dua|cu|(?:co|thay) giao|hoc sinh|(?:co|thay|\d+|mot|hai|may) nguoi|nguoi (?:nha|gia|em)){_GAP} {_SIGNS}\b"
)
_HURT_ACCENTED = re.compile(
    r"\b(?<!nhà )(?<!của )(?:ông|bà(?! con)|bố|mẹ|má|mạ|cha|ba|tía|vợ|chồng|chú|bác|cô|cậu|dì|con|cháu|bé|anh|chị|em|nội|ngoại|đứa|cụ|bạn|thầy|học sinh|(?:có|thấy|\d+|một|hai|mấy) người|người (?:nhà|già|em))\b"
)


def _hurt(c: Clause, said: str | None = None) -> bool:
    """Vế này (hay phần đầu ``said`` của nó) kể một người cụ thể đang có dấu hiệu nặng."""
    if not _HURT.search(_ASKING.sub(" ", c.said if said is None else said)):
        return False
    return not c.marked or bool(_HURT_ACCENTED.search(c.raw))


def _fine(c: Clause) -> bool:
    return bool(_FINE.search(_NOT_FINE.sub(" qqq ", c.said)))


def _about_animal(c: Clause) -> bool:
    if c.marked:
        said = normalize_for_match(_CON_CHO.sub(" qqq ", c.raw))
    else:
        said = _CON_CHO_PLAIN.sub(" qqq ", c.said)
    if not (_ANIMAL.search(said) or _DOG.search(c.raw)) or _ANIMAL_ATTACKS.search(c.said):
        return False
    if _WITH_ANIMAL.search(said) and _hurt(c):
        return False
    lost = _RUN_OUT.search(said)  # "mẹ hết insulin mà nhà còn mỗi con chó"
    animal = _ANIMAL.search(said)
    return not (lost and animal and lost.end() < animal.start())


_THE_ANIMAL = re.compile(
    r"\b(?:(?:đàn|bầy|con|mấy|hai|ba|\d+)(?: con)? )?(?:bò|chó|mèo|trâu|heo|lợn|gà|vịt|dê|ngựa|cún)\b(?: (?:con|mẹ|cái|sữa|mực|vàng|vện)\b)*"
    r"(?: (?:(?:nhà|của) )?(?:em|tôi|tui|mình)\b| (?:nhà|của) (?:ông|bà|chú|bác|cô|dì|cậu|anh|chị) \w+)?"
)


_CHILD_OR_JOB = re.compile(r"\b(?:đứa|tụi|thằng|nhóc|cháu|(?:cô|thầy) giáo|học sinh|người)\b")


def _someone_hurt_beside(c: Clause) -> bool:
    """Bỏ con vật và chủ của nó đi mà vế vẫn kể một người đang nguy: "nghe chó sủa em chạy ra thì thấy bà nội bất tỉnh"."""
    rest = _THE_ANIMAL.sub(" qqq ", c.raw)
    left = Clause(rest, normalize_for_match(rest), c.end)
    return _hurt(left) and bool(_who(left) or _CHILD_OR_JOB.search(left.raw))


# Báo cáo nhiều hộ: "bản còn 12 hộ khác không có gì", "bà con còn lại ổn" nói về người khác, không phải người vừa kể
_OTHERS = re.compile(
    r"\b(khac|con lai|kia|\d+ (ho|nha|khau|nguoi)|cac (ho|nha)|(may|nhung) (ho|nha|nguoi)|ca (thon|xom|ban|ap|lang|to|diem)|ba con)\b"
)
_GROUP_WORDS = re.compile(r"\b(?:bà con|ba con|người|nguoi|hộ|ho)\b")
_NEXT_HOUSE = re.compile(
    r"\b(so nha|nha so|can so|ho (so )?\d+|(ho|nha) (ong|ba|anh|chi|chu|bac|co|cu|di|em) (?!(em|toi|tui|minh|con|chau|noi|ngoai|da|dang|van|gio|nay|cung|deu)\b)\w+|(to|ap|thon|doi) \d+)\b"
)


def _about_others(c: Clause, sick: set[str]) -> bool:
    if not _OTHERS.search(c.said):
        return False
    raw = _GROUP_WORDS.sub(" ", c.raw)
    return not (_who(Clause(raw, normalize_for_match(raw), c.end)) & sick)


def _recovered_later(i: int, said: Sequence[Clause], fine: Sequence[bool], still_bad_from: int) -> bool:
    """``still_bad_from``: vế cuối cùng còn kể dấu hiệu nặng (-1 nếu không có); trước vế đó thì chưa ai khỏi."""
    if i < still_bad_from or not any(fine[i + 1 :]):
        return False
    sick = _who(said[i])
    for j in range(i + 1, len(said)):
        c = said[j]
        if _NEXT_HOUSE.search(c.said):  # sang nhà khác: "số nhà 19: ông Lý khỏe" không nói về ông ở số nhà 15
            return False
        if (
            not fine[j]
            or _about_others(c, sick)
            or (_ABOUT_PLACE.search(c.said) and not _ANYONE.search(c.said))
        ):
            continue
        well = _who(c)
        if (
            not well
            or well <= sick
            or _ANYONE.search(c.said)
            or well <= {"con", "chau", "be", "thang"} & sick
        ):
            return True
    return False


class _Why(StrEnum):
    """Vì sao một vế không nói về người đang nguy hiểm."""

    CHAC = "chac"  # chuyện cũ, đã ổn, câu "nếu ai...", con vật gõ có dấu
    YEU = "yeu"  # có thể đọc sai: câu mang chữ của lời tuyên truyền, lời đùa, "con bo me"


def _why_settled(
    i: int,
    said: Sequence[Clause],
    fine: Sequence[bool],
    *,
    still_bad_from: int,
    teaching: bool,
    sharing: bool,
    long_ago: bool,
    joking: bool,
    retracted: bool,
    sick_animal: bool,
    keep_recovered: bool,
) -> _Why | None:
    c = said[i]
    if (long_ago and _past(c) and not _since_then(i, said)) or _IF_SOMEBODY.search(c.said):
        return _Why.CHAC
    if fine[i] and not keep_recovered and not _STILL_BAD.search(c.said):
        return _Why.CHAC
    nobody = _NOBODY.search(c.said)
    if nobody:  # "bà bất tỉnh mà nhà không có ai", "hết insulin mà không có ai": không có ai GIÚP
        first = c.said[: nobody.start()]
        if not (_hurt(c, first) or _RUN_OUT.search(first)):
            return _Why.CHAC
    if teaching and not _SOMEBODY_HAS_IT.search(_ADDRESSING.sub(" ", c.said)):
        return _Why.CHAC if _DRILL_WORDS.match(said[0].said.lstrip("[( ")) else _Why.YEU
    if (sharing or _WHAT_SIGN.search(c.said)) and not (
        _hurt(c) or _own(c) or _SOMEONE_THERE.search(c.said) or _RUN_OUT.search(c.said)
    ):
        return _Why.YEU
    if _about_animal(c):
        return _Why.CHAC if c.marked and not _someone_hurt_beside(c) else _Why.YEU
    if joking and _JOKE.search(c.raw) and not _who(c):
        return _Why.YEU
    if retracted:
        return _Why.YEU
    if sick_animal and not _PERSON_OR_PLEA.search(c.raw) and not _who(c):
        return _Why.CHAC
    if not keep_recovered and _recovered_later(i, said, fine, still_bad_from):
        return _Why.CHAC
    return None


def _without_thought(i: int, said: Sequence[Clause]) -> str:
    """Cắt đúng đoạn "tưởng ... ai dè": "mẹ khó thở tưởng bị cảm ai dè nặng quá" còn "mẹ khó thở ... ai dè nặng quá"."""
    c = said[i]
    m = _THOUGHT.search(c.said)
    if not m or _THOUGHT_FINE.search(c.raw) or not any(_TURNS_OUT.search(d.said) for d in said[i : i + 3]):
        return c.raw
    end = _TURNS_OUT.search(c.said, m.end())
    words = c.raw.split()
    if len(words) != len(c.said.split()):
        return c.raw if _hurt(c) else "qqq"
    stop = len(c.said[: end.start()].split()) if end else len(words)
    return " ".join([*words[: len(c.said[: m.start()].split())], "qqq", *words[stop:]])


# Dò rẻ trước: mọi mẫu ở trên đều cần ít nhất một trong các từ này
_MAYBE_SETTLED = re.compile(
    r"\b(0|truoc|nam|xua|nho|roi|rut lai|dinh chinh|xin loi|lam phien|nham|gion|nghich|hoang|lon|ven|milu|mun|vi sao|phim|thi|hoi (\w+ )?\d+ tuoi|\d{4}|tien su|di chung|tung|khoe|on|binh|tot|do|het|tinh|khoi|khong|chua|chang|nhe|so|tray|xuoc|bang|cuu|vien|lanh|an|chay|choi|bu|thoang|gap|lay|xep"
    r"|tuong|nghe|ngo|phong khi|biet|to roi|dau hieu|muon biet|chia se|truyen|thuyet|tap|huan|nhan biet|ky nang|tai lieu|bai|lich|hoc|day|dang ky|cam nang|poster|ap phich|loa|phat|neu|khi|con|dan|bay|may|heo|lon|meo|cun|thu y|cho|haha|hihi|huhu|kkk|deadline|cuoi|qqq|khau|da non|(ve|vo|den|toi|qua) (nha|tram|truong)|tram|wifi|quat|laptop|dien thoai)\b|[=:]\)"
)


def without_settled(orig: str, *, keep_recovered: bool = False) -> str:
    """``orig``: bản NFC chữ thường. Trả về phần còn mở; không có gì để bỏ thì trả lại chính ``orig``.

    ``keep_recovered``: giữ các vế về người đã đỡ. Dùng cho chuyện hết thuốc: "vẫn khỏe", "vẫn tỉnh táo" không làm có thuốc trở lại.
    """
    return _split(orig, keep_recovered=keep_recovered)[0]


def doubtful(orig: str) -> bool:
    """``without_settled`` có bỏ vì lý do yếu một vế kể người cụ thể đang có dấu hiệu nặng không."""
    return any(_hurt(c) for c in _split(orig, keep_recovered=False)[1])


def _split(orig: str, *, keep_recovered: bool) -> tuple[str, list[Clause]]:
    """Phần còn mở, và các vế bị bỏ vì lý do yếu."""
    text = without_prevention(orig)
    if text == orig and not (_MAYBE_SETTLED.search(normalize_for_match(orig)) or _JOKE.search(orig)):
        return orig, []
    said = clauses(text)
    teaching = any(_EDUCATION.search(c.said) or _DRILL_WORDS.search(c.said) for c in said) and not (
        _FOR_REAL.search(text)
    )
    sharing = any(_SHARING.search(c.said) for c in said)
    fine = [_fine(c) for c in said]
    joking = bool(_JOKE.search(orig))
    joked = joking or bool(_JOKE.search(text))
    long_ago = _mentions_past(text)
    still_bad_from = max((i for i, c in enumerate(said) if _STILL_BAD.search(c.said)), default=-1)
    calling = bool(_CALLING.search(_CALLED_BEFORE.sub(" ", normalize_for_match(text))))
    whole = " , ".join(c.said for c in said)
    retracted = bool(_RETRACTS.search(whole) and _REALLY.search(whole)) and not calling
    sick_animal = False
    kept: list[str] = []
    weak: list[Clause] = []
    dropped = text != orig
    for i, c in enumerate(said):
        why = _why_settled(
            i,
            said,
            fine,
            still_bad_from=still_bad_from,
            teaching=teaching,
            sharing=sharing,
            long_ago=long_ago,
            joking=joked,
            retracted=retracted,
            sick_animal=sick_animal,
            keep_recovered=keep_recovered,
        )
        sick_animal = why is not None and (
            (_about_animal(c) and bool(_ANIMAL_SICK.search(c.said))) or (sick_animal and not _who(c))
        )
        if why is None and joking and (_MACHINE.search(c.said) or not _who(c)):
            why = _Why.YEU
        if why is not None:
            dropped = True
            kept.append("qqq" + (c.end or " "))
            if why is _Why.YEU:
                weak.append(c)
            continue
        raw = _without_thought(i, said)
        if raw != c.raw and calling:  # "nghe nói có người bất tỉnh, ai ngờ là bác Ba, cứu với"
            weak.append(c)
        if _MACHINE.search(c.said):
            raw = re.sub(r"\s(?:như|nhu)\s(?:lên|len)\s(?:cơn|con)\s.*$", " qqq", raw)
        if raw == c.raw and _RECORD.search(c.said):
            words = raw.split()
            folded = [normalize_for_match(w) for w in words]
            if len(folded) == len(c.said.split()):  # mỗi chữ gấp thành đúng một chữ: cắt theo vị trí
                m = _RECORD.search(c.said)
                assert m is not None
                start = len(c.said[: m.start()].split())
                raw = " ".join([*words[:start], "qqq", *words[start + len(m.group().split()) :]])
        dropped = dropped or raw != c.raw
        kept.append(raw + (c.end or " "))
    return (" ".join(kept) if dropped else orig), weak


__all__ = [
    "NOT_A_PLACE",
    "PREVENTED",
    "Clause",
    "clauses",
    "doubtful",
    "lying_outside",
    "without_long_ago",
    "without_prevention",
    "without_settled",
]
