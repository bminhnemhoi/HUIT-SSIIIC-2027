"""Ba cảnh nguy hiểm tính mạng mà người kể chỉ tả lại, không dùng từ "kẹt", "bị đè" hay "bị cuốn" (F07 T036):

* ghe, bè lật mà có người đang bám vào hoặc bơi quanh đó;
* người hay một phần thân người nằm dưới cột, xà, tường, cây, tủ;
* người bị nước đưa về phía cống, cầu, đập, sông.

Đọc trên dạng gấp vì phần lớn tin gõ không dấu. Tin gõ có dấu thì bỏ trước các từ chỉ giống chữ chỉ người ở dạng gấp
("chậu", "ống", "còn", "bè"). Mỗi cảnh cần đủ hai vế: vật nguy hiểm và NGƯỜI; đồ đạc, vật nuôi thì không tính.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection
from enum import StrEnum

from cuunan.domain.enums import Hazard
from cuunan.nlp.normalize import fold, normalize_for_match


class Scene(StrEnum):
    LAT_GHE = "lat_ghe"
    BI_DE = "bi_de"
    TROI_VE = "troi_ve"


# Chủ ngữ là NGƯỜI (dạng gấp). "con" theo sau là tên con vật thì là loại từ ("con chó"), không phải con cái.
PERSON = (
    r"(nguoi|ong ba|ba me|bo me|cha me|ong|ba|anh|chi|em be|em|chau|con(?! (bo|cho|meo|heo|lon|ga|vit|trau|de|ca|ngua"
    r"|chim)\b)|be nho|be|dua nho|dua be|me|bo|cha|vo|chong|thang|hang xom)"
)
# Đứng sau các từ này thì danh xưng là chủ sở hữu hoặc nửa từ ghép, không phải người gặp nạn: "đồ đạc nhà chị",
# "chuồng heo nhà anh", "hoa màu của bà con"
# "\b" đứng trước cho nhanh: các điều kiện sau nó chỉ được thử ở đầu từ, không phải ở mọi ký tự
NOT_SUBJECT = r"\b(?<!cua )(?<!con )(?<!nha )(?<!ba )(?<!chuong )(?<!dac )"
PERSON_MODS = (
    r"( (toi|em|tui|minh|noi|ngoai|nho|gai|trai|lon|be|ta|nha (toi|em|tui|minh|chung toi|chung em))){0,4}"
)

# Danh xưng mà dạng gấp trùng từ khác ("đi", "cứ", "có", "mà", "cầu"): gõ có dấu thì đọc là "người"
# "ôn", "mệ", "o": ông, bà, cô ở Huế, Quảng Trị
KIN_ACCENTED = re.compile(
    r"\b(?:chú|bác|cô|cậu|dì|cụ|mợ|thím|dượng|mệ|má|ổng|bả|ảnh|khách|ôn(?! (?:tập|bài|thi|lại|hòa))|o(?= (?:hàng xóm|em|tui|tôi|nớ|ni|nhà|út)\b))\b"
)
_NOT_ME = re.compile(r"\b(trúng|đè|lên|xuống) (tối|túi|tới)\b")  # cùng dạng gấp với "tôi", "tui"
_INTO_SOUTHERN = re.compile(r"\bvô\b")  # "vô" cùng dạng gấp với "vợ"
# Từ có dấu mà gấp lại trùng với danh xưng ("còn", "chậu", "ống", "bè", "chỉ", "tháng", "bờ") thì không phải người
_PEOPLE_ACCENTED = re.compile(
    r"người|ngừơi|ngưòi|ông|bà|bá|bố|mẹ|cháu|chaú|chị|bé|vợ|chồng|thằng|bê"
)  # "bê" của "bê tông"
_PEOPLE_PLAIN = re.compile(r"nguoi|ong|ba|anh|chi|em|chau|con|be|me|bo|cha|vo|chong|thang")
_ACCENTED_WORD = re.compile(r"(?<!\w)[0-9A-Za-z_]*[^\W\x00-\x7f]\w*")


def only_real_people(orig: str) -> str:
    read: dict[str, str] = {}  # mỗi từ gấp một lần: tin dài lặp từ nhiều

    def one(m: re.Match[str]) -> str:
        word = m.group()
        if word not in read:
            person = _PEOPLE_ACCENTED.fullmatch(word) or not _PEOPLE_PLAIN.fullmatch(fold(word))
            read[word] = word if person else " qqq "
        return read[word]

    return _ACCENTED_WORD.sub(one, orig)


# "cột điện sắp ngã": chưa ngã. Gõ không dấu thì "sap" cũng là "sập", nên chỉ bỏ khi có dấu; "kẻo", "sợ" cũng vậy
_NOT_YET = re.compile(
    r"\bsắp\s+(?:đổ|ngã|sập|rơi|rớt|lật)\b|\b(?:kẻo|sợ|lỡ)(?!\s+(?:quá|lắm|hãi))(?:\s+\w+){1,6}"
)

# "Coi chừng tường sập đè lên người", "cây suýt ngã trúng em": bỏ tới hết vế. Vế nói chuyện đã xảy ra ("rồi", "đang",
# "cứu") thì giữ; vế sau dấu phẩy luôn được đọc ("cẩn thận nha, tường đè lên ba em").
_WARNING = re.compile(
    r"\b(?:coi chừng|cẩn thận|đề phòng|phòng khi|cảnh báo|tránh xa|suýt|nguy cơ|coi chung|can than|de phong|phong khi|canh bao|tranh xa|suyt"
    r"|nguy co)\b(?![^.,;!?\n]*\b(?:rồi|đang|cứu|kẹt|roi|dang|cuu|ket)\b)[^.,;!?\n]*"
    r"|\blo(?: \w+){1,7} thi (?:goi|bao|nho|keu)\b"
)

# Gõ không dấu: "ba căn nhà", "con đường", "bờ sông", "mé sông", "bể nước", "ống cống", "chậu hoa" cũng bắt đầu như người
_NOT_A_PERSON = (
    r"(?!(con (duong|muong|kenh|song|hem|de|lo|pho|lach|rach|dap|doc|ho|ngo|suoi|nuoc|lu)|ba (can|cay|cai|chiec|nha|ho|xe|phong|cot|tru|gian"
    r"|mai|lan|tang|ngoi|quan|bon|gio|ngay)|bo (song|kenh|ao|ho|muong|de|rao|ruong|bien|vai|tuong|ke|suoi)|me (song|nuoc|duong|ruong|kenh|bien)"
    r"|chau (hoa|cay|kieng|canh|nhua|rua)|thang (may|nay|truoc|bo|nhom|\d+)|ong (nuoc|cong|khoi|dan|nhua|xa|ga)|be (nuoc|ca|boi|tong|phot|chua))\b)"
)
_OWNED = r"(?<!xe )(?<!ghe )(?<!xuong )(?<!quan )(?<!vuon )(?<!dep )"
_GROUP = (
    r"(\d+|hai|ba|bon|nam|nhieu|may|mot|co) (nguoi|dua|chau|em|chi|anh|ong|ba con|ba|cu|hoc sinh|hanh khach|cong nhan)"
    r"|dua (nho|be)|con nho|hoc sinh|chu (tu|ba|hai|nam|sau|bay|tam|chin|ut|em|toi|tui)|bac (tu|ba|hai|nam|sau|bay|tam|chin|ut|em|toi|tui)"
    r"|cu (ong|ba|gia)|(chu|bac|co|cau|di|mo|thim) (bao ve|xe om|tai xe|ban (ve so|rau|ca|hang)|hang xom|kia|ay)|(co|thay) giao|dan quan|(ca|nguyen) nha(?! (kho|bep|xe|tam|kinh|ton|cua|hang|van hoa)\b)|me con|vo chong"
)
# Người bị vật nặng rơi trúng còn được gọi là "tui", "tụi em", "tụi nó", "cả nhà"; không phải "túi gạo", "tối qua"
_US = (
    r"(tui(?! (xach|gao|do|ao|ni ?lon|lua|quan|thuoc|hang|rac|phan|cat))|toi(?! (qua|nay|hom|hoi|khuya|san|duong|gio|ca|mai|noi|nen|hang|cho|nha|cua|vach|ngay|luc))"
    r"|bon (em|no|toi|tui|minh|chau|con))"
)
WHO = rf"({NOT_SUBJECT}{_OWNED}\b{_NOT_A_PERSON}{PERSON}{PERSON_MODS}|(?<!cua )(?<!nha )\b({_GROUP}))"

# ---- lật ghe
_BOAT = r"(ghe|xuong|thuyen( thung)?|do( ngang| may)?|ca ?no|thung( chai)?|vo lai|mung(?= (bi )?(up|lat|chim))|be (chuoi|tre|mang|go|luoi)|pha|tau|sa lan)"
_TURNED = r"(up|lat|lon (nhao|nguoc|vong|co)|chong (vo|gong)|chim|tan (ra|tanh)|ra tan|gay (doi|ngang)|be doi|vo doi|phoi bung)"
_CAPSIZED = re.compile(rf"\b{_BOAT}( \w+){{0,8}} {_TURNED}\b|\b(up|lat|chim|lon)( \w+)? {_BOAT}\b")
_HULL = (
    r"(luon|man|be|than|vanh|thanh|day|mui|duoi|hong|mep|mai cheo|cheo|(can |ao )?phao|((tam|manh) )?van|khuc go|(khuc )?cay (chuoi|go|tre|sao)"
    r"|can( nhua)?|thung (xop|nhua|phuy)|binh nuoc|ghe|xuong|thuyen|do|ca ?no|vo lai|be)"
)
_CLINGING = re.compile(
    rf"\b(bam|om|niu|vin|du|nam|ghi|bau|quo|giu|deo)( (chat|vao|vo|lay|duoc|theo|tam|do|mot|cai|chiec|may|hai|tung|cung|len|chung|1|2))* {_HULL}\b"
    rf"|\b(leo|treo|ngoi|nam|dung)( \w+)? (len|tren) (bung|lung|day|song) {_BOAT}\b"  # thuyền úp, người trên đáy thuyền
)
_AROUND_THE_BOAT = re.compile(
    r"\b(boi|nhap nho|lop ngop|choi voi|ngop|duoi (nuoc|song)|ngam (minh |nguoi )?(trong|duoi) nuoc|cho( \w+){0,2} vot"
    r"|vot (nguoi|giup|ho|dum|gium|voi)|(moi|chi)( \w+)? (vot|cuu|keo|thay)( \w+)? duoc (\d+|mot|hai|ba|bon)|(keo|vot|cuu)( \w+){0,2} (nguoi|ho|tui em|anh em)( \w+)? (len|vo|vao)"
    r"|(nguoi|chau|be|em|khach)( \w+){0,2} (roi|rot|te|nga|van|hat|vang)( \w+)? (xuong|ra))\b(?! (duoc|len bo))"
)
# "xuống" cùng dạng gấp với "xuồng"; "đỡ", "đồ", "đó" với "đò"; "ốm" với "ôm"; "năm", "nằm" với "nắm"
_NOT_A_BOAT = re.compile(r"\b(?:xuống|đỡ|đồ|đổ|độ|đó|bé|bể|ghé|ghế|ốm|năm|nằm|đủ|dù|dữ)\b")
# Tập lật thuyền, đua thuyền: không ai gặp nạn
AT_PLAY = re.compile(r"\b(tap|hoc|hoi thi|cuoc thi|tro choi)( \w+){0,2} (lat|boi|cheo|dua)\b|\b(ho|be) boi\b")
# Ghe úp trên bờ để phơi, để trét: không có người dưới nước
_LAID_UP = re.compile(
    r"\b(up|lat)( \w+){0,3} ((tren|trong|ngoai) (bo|bai|cat|san|kho|nha)|(lai )?de (phoi|tret|son|sua|va|che|rua|tat)|(len|lai) (de )?(kiem tra|coi|xem|sua|tret|phoi|rua))\b"
    rf"|\b(up|lat) (chiec |cai )?{_BOAT} (len|vao|vo) (bo|bai|san|ke|gia|nha)\b"
)
_NOBODY_ABOARD = re.compile(r"\b(khong|chua)( co)? (ai|nguoi)( nao)? (tren|o tren|trong)\b")

# ---- vật nặng đè, kẹp
# "tấm bê tông" ở dạng gấp thành "8 be tong" ("tám bé")
_HEAVY = (
    r"(cot(?! song)( (nha|dien|buom|go|be tong|co|tru))?|tru (dien|cong|cau|an ?ten)|thap( nuoc| chuong)?|(?<=bi )tru|((thanh|cay) )?xa (nha|ngang|go)|(thanh|cay) xa|dam|ken"
    r"|(buc |vach )?tuong( rao)?|(buc |mang )?vach|tran( nha| thach cao)?(?! (lu|lut|mua|bao|nuoc|ngap))|mai (ton|ngoi|nha|hien)|ton"
    r"|(canh |cai )?cong (sat|rao|nha|go|truong)|(canh |cai )?cong(?! (ty|an|viec|vien|nhan|truong|nghe|tac|dong))"
    r"|(than |goc |nhanh |canh )?cay( (dua|mit|keo|xoai|cau|me|da|bang|phuong|tre|go|bach dan|xa cu|sung|gon|cot|rung|to|co thu))?|nhanh"
    r"|tu( lanh| go| sat| quan ao| tho| chen| kinh| bep)?|be tong|gach( da)?|(tam|8) (dan|be tong|van|ton|go|bat|kinh)|van go|go|khuc go"
    r"|(tang|hon|cuc) da|xe (may|tai|hoi|o to|dien|keo)|may (giat|cay|phat( dien)?)|cua (sat|cuon|go)|(thanh )?sat|gian giao|ban tho"
    r"|giuong|bon nuoc|dong (gach|do|da|go|cui|lua|do nat|ngoi)|do nat|dat da)"
)
_FELL = r"(bat goc|do|nga|sap|sup|roi|rot|chup|ap|ep|kep|lan|quat|truot|troi|lat|de|gay|bung|bay)"
_ONTO = r"(trung|len|vao|vo|xuong|ngang|chan|sat|ngay|de|cheo|kin)"
# "chân cầu", "đầu ngõ", "lưng đồi", "mặt đường", "đầu xe" không phải thân người
_BODY = (
    r"(nua nguoi|nguoi|chan|tay|lung|dau|bung|nguc|vai|co|dui|hong|mat|minh)"
    r"(?! (cau|de|nui|doi|deo|doc|tuong|cot|ngo|duong|hem|xom|lang|thon|cho|ho|song|truong|nha\b(?! (toi|em|tui))|giuong|cong|kenh"
    r"|muong|bo|chung|hoi|may|xe|ghe|gieng|lai|tien|tru|ruong|ban|tu|san|he|dap|khac duong))"
)
_PART = r"( (ca|hai|2|nua|mot|ben|phan|ngay|luon|cai))*"
_FELL_ON = re.compile(
    rf"\b{_HEAVY}( \w+)?( {_FELL}){{1,2}}( {_ONTO})+{_PART} ({_BODY}|{_NOT_A_PERSON}{PERSON}|{_GROUP}|{_US})\b"
)
_NOT_A_HOUSE = r"(?!(nha|xe|ghe|chuong|quan|truong|duong|vuon|khong|chua)\b)"
_HIT_BY = re.compile(
    rf"{WHO}( {_NOT_A_HOUSE}\w+){{0,4}} bi {_HEAVY}( {_FELL}){{1,2}}\b"
    r"(?! (chan|ngang|sat|gan|truoc|sau|canh|kin|qua|sang|bit|lap|(vao|len|xuong) (nha|san|xe|cua|cong|vach|mai|chuong|duong))\b)"
)
_HELD_UNDER = re.compile(
    rf"(\b{_BODY}|{WHO})( {_NOT_A_HOUSE}\w+){{0,4}} (ket|mac|kep|lot|vuong)( (cung|lai|chat|ca|hai|mot|chan|tay|nguoi|luon)){{0,2}}"
    rf" (duoi|giua|trong)( (ben|phia|duoi|giua|trong|mot|hai|2|cac|may|cai|chiec|dong|khe)){{0,2}} {_HEAVY}\b"
    r"|\b(ket|kep|mac)( (cai|cung|ca|mot|hai|2|luon|het)){0,2} (chan|tay|nguoi|dau|dui|lung|co)( \w+)? (duoi|giua|trong)"  # "kẹt cái chân trong"
    rf"( (ben|phia|duoi|giua|trong|mot|hai|2|cac|may|cai|chiec|dong|khe)){{0,2}} {_HEAVY}\b"
)
_LYING_UNDER = re.compile(
    rf"(\b{_BODY}|{WHO})( (?!(ngu|nghi|tranh|nup|tron|choi)\b){_NOT_A_HOUSE}\w+){{0,3}} nam( \w+)? (duoi|ben duoi)( (mot|may|cai|cac))?"
    r" (gach|be tong|buc tuong|tuong|cot|dam|xa nha|vach|do nat|dong (gach|do|da|go|do nat)|(tam|8) (dan|be tong|ton|van))\b"
)
# "không sao" thì thôi; "không sao kéo ra được" là đang kẹt
_UNHURT = re.compile(
    r"^( \w+){0,8} (khong sao(?! (keo|loi|nhac|khieng|dich|ra|thoat|go))|khong (bi )?(gi|he) (ca|het|han|dau)|khong ai bi|chi (bi )?(tray|xuoc|bam)"
    r"|tray (nhe|xuoc|so)|may (qua|ma|la) (khong|chi|thoat))\b"
)
_DENIED = re.compile(r"\b(khong|chua|chang)( co)?( ai| nguoi( nao)?)?( bi)?$")

# ---- nước đưa đi
_FLOW = r"(nuoc|lu|dong|dong nuoc|dong lu|con nuoc|song)"
_PUSH = r"(day|keo|cuon|lua|dua|xo|hut|dun|danh|cuop|loi|tong|quat|boc)"
_TOWARDS = r"(ve|ra|xuong|lot|toi|den|vao|vo|xuoi|theo|sat|gan|qua|phia|huong|tuot|di|mat|thang|luon)"
# "tấp vô bờ sông" là đã vào được bờ, nên trước các chỗ này không được có chữ "bờ"
_DANGER_AHEAD = (
    r"((mieng |nap |cua |ong |lo |ho )?cong(?! (ty|an|vien|viec|truong|nhan))|(mieng |nap )?ho (ga|thoat nuoc)|(chan |mong |gam |duoi |thanh |mo |tru )?cau"
    r"(?! (duong|thang|lam|cuu|nguyen|be|long|mong|chuc))|dap( tran)?|cua (xa|song|bien)|xa lu|bo ke|ke|muong|kenh|song|bien"
    r"|tran\b|ngam|vuc|ha luu|(giua )?dong (nuoc|song|lu|xiet|chay)|giua dong|thac|xoay nuoc)"
)
_THING = (
    r"(cai|chiec|bao|do|rac|beo|cui|go|xe|ghe|xuong|thuyen|dep|giay|non|heo|lon|bo|cho|ga|vit|trau|nha|cay|khuc|thung|may|con|mat|roi|de"
    r"|thay|nhin|hoa|canh|kieng|cho|xem|coi|phat|vot)"
)
_BETWEEN = rf"( ((di|chay|dap|day|lai|cho) xe( dap| may| lan)?|bao ve|(?!{_THING}\b)\w+))"
_CARRIED = re.compile(
    rf"{WHO}{_BETWEEN}{{0,7}} (bi|(truot|hut|say|sut|te|nga)( chan)?) ((dong |con )?(nuoc|lu|song)( \w+)? {_PUSH}|{_PUSH})( {_TOWARDS}){{1,5}}( (?!bo\b)\w+)? {_DANGER_AHEAD}\b"
)
_WATER_TOOK = re.compile(
    rf"\b{_FLOW}( (dang|da|lai|van|cu|xiet|manh|lu))* {_PUSH} (mat |luon |ca )?({WHO}|no|ho)( (?!{_THING}\b)\w+){{0,3}}?"
    rf"( {_TOWARDS}){{1,5}}( (?!bo\b)\w+)? {_DANGER_AHEAD}\b"
)
# "trời tối", "trời mưa" gõ không dấu cùng dạng với "trôi tới"
_DRIFTS = (
    r"((dang |cu |bi |van )troi|troi(?! (toi|mua|nang|bao|gio|sang|lanh|oi|dat|sap|chua))|(dat|tap)(?= (ve|toi|ra|vao (chan|mo|gam|tru|mieng|cong|cau)) )|dap denh|lenh denh|bong benh|noi (lenh benh|bap benh)"
    r"|tuot|lan hup|chim noi)"
)
# "có người trôi ngang nhà", "thấy hai người trôi sông": không cần nói trôi về đâu
_FLOATING_PERSON = r"\b(co|thay|\d+|hai|ba|mot|may) ((mot|1|hai|2|may) )?nguoi( (dang|bi|vua|ta))? troi (song|ngang|qua|noi|lo lung|tren|giua)\b"
_DRIFTING = re.compile(
    rf"{WHO}{_BETWEEN}{{0,7}} {_DRIFTS}( (?!{_THING}\b)\w+)?( {_TOWARDS}){{1,4}}( (?!bo\b)\w+)? {_DANGER_AHEAD}\b"
    rf"|{WHO}{_BETWEEN}{{0,7}} (troi|dap denh|lenh denh|bong benh)( \w+)? theo dong\b(?! (ho|nguoi|xe|tien|su|chu|thoi))"
    rf"|{WHO}( \w+){{0,3}} boi khong (lai|noi) (dong|nuoc|nua|song)\b"
    rf"|{_FLOATING_PERSON}"
)
# "Đàn vịt mấy trăm con bị nước cuốn": "con" ở đây đếm con vật
FLOCK = re.compile(r"\b(dan|bay) (heo|lon|ga|vit|trau|bo|de|cho|ngan|ngong)( \w+){0,4} con\b")
_CATTLE = re.compile(r"\b(con |trau |dan |bay )(bo|cho|meo|heo|lon|ga|vit|trau|de|ca|ngua)\b")

_TOOK_IT = re.compile(rf" {_PUSH} (mat |luon |ca )?no\b")
_A_PERSON = re.compile(WHO)
_A_THING = re.compile(r"\b(ghe|xuong|thuyen|xe|bao|thung|chiec|cai|ban|tu|dep|qqq)\b")

# Phần giữa của các mẫu nặng ở trên, bỏ vế chỉ người đứng đầu: tin không có phần này thì khỏi dò các mẫu nặng
_HEAVY_WORD = re.compile(
    rf"\b{_FELL}( {_ONTO})+{_PART} ({_BODY}|{PERSON}|chu|bac|co|cau|di|cu|mo|thim|duong|ma|khach|\d+|tui|toi|bon|ca|nguyen|may|nhieu|hai|ba|nam|mot|dua|hoc|cong|dan|thay)\b|\bbi {_HEAVY} {_FELL}\b"
    r"|\b(ket|mac|kep|lot|vuong|nam)( \w+){0,4} (duoi|giua|trong)\b"
)
_AHEAD_WORD = re.compile(
    rf"\b{_PUSH}( \w+){{1,15}} {_DANGER_AHEAD}\b|\b{_DRIFTS}( \w+){{1,7}} {_DANGER_AHEAD}\b|\btheo dong\b|\bboi khong (lai|noi)\b|\btroi (song|ngang|qua|noi|lo lung|tren|giua)\b"
)


def without_warnings(orig: str) -> str:
    """Bỏ lời dặn "coi chừng tường sập đè lên người": chuyện chưa xảy ra."""
    return _WARNING.sub(" qqq ", orig)


def _just_before(t: str, m: re.Match[str]) -> str:
    return t[max(0, m.start() - 60) : m.start()].rstrip()


def _hurts_someone(t: str) -> bool:
    return any(
        not _UNHURT.match(t[m.end() : m.end() + 80]) and not _DENIED.search(_just_before(t, m))
        for rx in (_FELL_ON, _HIT_BY, _HELD_UNDER, _LYING_UNDER)
        for m in rx.finditer(t)
    )


def _carried_away(t: str) -> bool:
    t = _CATTLE.sub(" qqq ", FLOCK.sub(" qqq ", t))
    for rx in (_CARRIED, _WATER_TOOK, _DRIFTING):
        for m in rx.finditer(t):
            before = _just_before(t, m)
            if _DENIED.search(before):
                continue
            # "nước đưa nó đi về phía cầu": "nó" là người chỉ khi tin vừa nói tới một người, không phải chiếc xuồng
            if _TOOK_IT.search(m.group()) and (not _A_PERSON.search(before) or _A_THING.search(before)):
                continue
            return True
    return False


_IF_IT_CAPSIZES = re.compile(
    rf"\b(neu|phong khi|truong hop|lo)( \w+){{0,3}} {_BOAT}( \w+){{0,4}} (up|lat|chim)( \w+){{0,2}} thi\b"
)


def laid_up(t: str) -> bool:
    """Ghe úp mà không phải tai nạn: tập lật, câu "nếu lật thì", úp trên bờ. Có người dưới nước thì vẫn là tai nạn."""
    if AT_PLAY.search(t) or _IF_IT_CAPSIZES.search(t):
        return True
    return bool(_LAID_UP.search(t) and not _AROUND_THE_BOAT.search(t))


def _boat_people(t: str) -> bool:
    return bool(
        _CAPSIZED.search(t)
        and (_CLINGING.search(t) or _AROUND_THE_BOAT.search(t))
        and not laid_up(t)
        and not _NOBODY_ABOARD.search(t)
    )


# ---- cảnh kể dở: có người và có chuyện nguy hiểm, nhưng câu không theo cách nói nào đã biết
_ANYONE_LEFT = re.compile(
    rf"\b(con|thay) (\w+ )?(nguoi|ai do)\b|\bco (\w+ )?nguoi( \w+)? (duoi|trong|ket|nam|o trong|ben (duoi|trong))\b|\btieng (la|keu|ren|khoc|cuu)\b|\bcon( \w+)? (trong do|o duoi|ben duoi|o trong)\b|\bdang( \w+){{1,3}} (trong do|o trong)\b|\bbi ket\b|\bvui\b|\bngay cho ({_NOT_A_PERSON}{PERSON}|{_GROUP})\b|\b(chua|khong) (ra|len|lay|keo|rut|go|thoat|boi|thay) (duoc|noi|bo|ra|dau)\b"
    r"|\b(keu|la|ren|khoc)( \w+)? (cuu|hoai|qua|lam|ben duoi|o duoi|trong do|ben trong|trong nha)\b|\bmat tich\b"
)
_SOMEBODY = re.compile(rf"{WHO}\b")
_TELL_ME = re.compile(
    r"\b(bao|nhan|goi|alo|cho|giup|tra|gui) (lai )?(cho )?(em|anh|chi|chau|con|ong|ba)\b"
)  # "ai thấy thì báo em"
_ALL_WELL = re.compile(
    r"\b(nguoi|ai|em|deu|ca nha) (deu )?(khong sao|khong bi (gi|sao)|binh an|an toan)\b|\bkhong ai (bi|sao|tren)\b"
    r"|\b(duoc (vot|cuu|keo)( len)?( bo)?|vo bo|vao bo|len bo) (het|du|ca)\b"
)
# "ba tôi đi vớt củi bị nước cuốn": củi là việc đang làm, không phải vật bị cuốn
_ERRAND = r"(vot|bat|luom|hai|don|tha|giang|keo|cat|coi|xem|tim|cuu|cho) (cui|ca|luoi|rau|bong|do|hang|xe|nguoi|tom|oc|cay|ghe|xuong|heo|ga|vit|bo|trau)"
# "nước cuốn dép" thì không, "nước cuốn xuống dưới" thì có ("xuống" cùng dạng gấp với "xuồng")
_NOT_CARGO = rf"(?! (?!xuong (duoi|song|kenh|muong|cong|ho|ha luu|xa|phia|tuot)\b){_THING}\b)"
_WATER_ON_SOMEBODY = re.compile(
    rf"{WHO}( (bao ve|ban ve so|{_ERRAND}|noi(?= (bi|em|toi|tui|chau|con) )|(?!({_THING}|noi|ke|bao|coi|so|lo|canh|giu|nha|vuon|ruong)\b)\w+)){{0,5}} (bi )?((dong |con )?(nuoc|lu|song)( \w+)? )"
    rf"(day|keo|cuon|lua|dua|xo|hut|cuop|loi|tong|quat|boc)\b{_NOT_CARGO}"
    # "lội qua đường bị nước hút": ai lội, chạy, bơi thì là người, dù không nêu danh xưng
    rf"|\b(loi|chay|bang|boi|dung) (\w+ ){{1,3}}bi (dong |con )?nuoc( \w+)? {_PUSH}\b{_NOT_CARGO}"
    rf"|\b(truot( chan| te)?|te|tuot tay|say (chan|tay))( \w+){{0,2}} (nuoc( \w+)? {_PUSH}|troi (di|mat|ra|xuong|theo))\b{_NOT_CARGO}"
    rf"|\b(nguoi|chu|bac|thim|mo|cu|ngoai) bi (dong |con )?nuoc( \w+)? {_PUSH}\b"
)
_INTO_WATER = re.compile(
    rf"{WHO}( (?!({_THING}|noi|ke|bao)\b)\w+){{0,3}} (roi|rot|te|nga|truot( chan)?|lot|hut chan|sut chan|tuot tay)( (xuong|ra|vo|vao)){{1,2}}"
    r" ((mieng |giua |long )?(nuoc|lut|lu|song|kenh|muong|suoi|ao|ho|cong|gieng|dong nuoc|bien|rach|lach|dap))\b"
)
_FELL_NEARBY = re.compile(
    rf"\b{_HEAVY}( \w+)? ({_FELL}|bat goc)\b|\b(nha|san|gac|hien|cau|chuong)( \w+){{0,2}} (sap|sup|do)\b"
    r"|\b(dat|da|bun|doi|nui)( \w+)? (chuoi|truot|tran|ap|do) (vo|vao|xuong)\b"
)
# "có người mắc ở trụ cầu", "chị ấy ôm khúc chuối trôi qua": đang ở giữa nước
_STRANDED = re.compile(
    rf"{WHO}( (?!({_THING}|noi|ke|bao)\b)\w+){{0,2}} (mac|ket|bam|om|du|niu|vin)( \w+){{0,2}} ((tru|chan|gam|mong|thanh|lan can) cau|ngon cay|cot dien"
    r"|giua (dong|song|lu|nuoc))\b"
    rf"|{WHO}( \w+){{0,2}} (om|bam|niu|vin|du|ngoi)( \w+){{1,4}} (?<!qua )troi\b"
)
_ON_BOARD = re.compile(
    r"\b(\d+|may|hai|ba|bon|nam|con) (nguoi|dua|chau|em|anh|chi|me con|cha con|ong|ba)\b|\btren (do|ghe|xuong|thuyen|tau|ca ?no)\b"
)
# "điện thoại ba em rơi xuống nước": đồ rơi, không phải người
BELONGINGS = re.compile(
    r"\b(dien thoai|dep|giay|non|ao|quan|tui|bop|vi|dong ho|chia khoa|mat kinh|xe( dap| may)?)( cua)?( (ba|me|ong|anh|chi|em|chau|con|toi|tui|no|be))+\b"
)
# "xuồng đứt chân vịt xoay vòng giữa lũ, 6 người trên đó"
_ADRIFT = re.compile(
    rf"\b{_BOAT}( \w+){{0,5}} (chet may|tat may|hu may|dut (chan vit|neo|day)|tuot neo|xoay (vong|tron)|mat lai)( \w+){{0,6}} "
    r"(giua (song|lu|dong|bien|ho|dam|pha)|(dang |bi )?troi|xoay (vong|tron))\b"
)
# "thấy áo đỏ trôi, hình như có người"
_SEEMS_A_PERSON = re.compile(r"\btroi( \w+){0,6} (hinh nhu|nghi|giong|y nhu)( la)?( co)? (nguoi|xac)\b")
_BURIED = re.compile(
    rf"\b(dat|da|bun|vach|doi|nui|ta luy|cat)\b( \w+){{0,4}} (lap|vui|chon|phu|ap (xuong|vao|vo)|(do|tran) (xuong|vao|vo))"
    rf"( (mat|nua|len|trung|ca|ngay|cho|het|luon|cai|mot)){{0,2}} ((nua |ca )?nguoi|chan|tay|lung|dau|bung|nguc|{_NOT_A_PERSON}{PERSON}|{_GROUP}|ngoai|noi|giuong)\b(?! (duong|dat|nha|cay|gieng))"
)
# Dò rẻ trước: chỉ có động từ, không đòi người, vì "chú", "bác" chỉ nhận ra được khi còn dấu
_MAYBE = re.compile(
    rf"\b{_FLOW}( \w+)? {_PUSH}\b|\b(roi|rot|te|nga|truot|lot|tuot|(hut|sut) chan)( \w+){{0,3}} (xuong|ra|vo|vao|troi|nuoc)\b"
    rf"|\b(lap|vui|chon|phu|ap|do|tran)\b( \w+){{0,3}} \w+|\b(chet may|tat may|hu may|dut|tuot neo|xoay|mat lai)\b"
)


def half_told(orig: str, folded: str, happening_now: Callable[[str], str]) -> bool:
    """Tin kể ghe chìm, vật nặng đổ hay nước cuốn và có người ở đó, mà không cảnh nào ở trên khớp: người trực đọc."""
    if _SEEMS_A_PERSON.search(folded):
        return True
    boat = _CAPSIZED.search(folded)
    if not boat and not any(rx.search(folded) for rx in (_MAYBE, _FELL_NEARBY, _STRANDED)):
        return False
    left = _ANYONE_LEFT.search(normalize_for_match(orig))
    if _ALL_WELL.search(folded) and not left:
        return False
    people = _INTO_SOUTHERN.sub("vào", KIN_ACCENTED.sub("người", without_warnings(orig)))
    t = BELONGINGS.sub(" qqq ", happening_now(normalize_for_match(only_real_people(people))))
    if boat:
        boats = happening_now(normalize_for_match(_NOT_A_BOAT.sub(" qqq ", orig)))
        if _CAPSIZED.search(boats) and not laid_up(boats) and not _NOBODY_ABOARD.search(folded):
            return bool(left or _SOMEBODY.search(_TELL_ME.sub(" ", t)))
    if any(rx.search(t) for rx in (_WATER_ON_SOMEBODY, _INTO_WATER, _BURIED, _STRANDED)):
        return True
    if _ADRIFT.search(t) and _ON_BOARD.search(t):
        return True
    return bool(left and _FELL_NEARBY.search(t))


def read_scenes(
    orig: str, folded: str, happening_now: Callable[[str], str], known: Collection[Hazard] = ()
) -> set[Scene]:
    """``orig``: bản NFC chữ thường. ``folded``: dạng gấp của nó. ``happening_now``: bỏ vế phủ định, giả định, chuyện đã qua.

    ``known``: dấu hiệu các luật khác đã đọc ra. Cảnh không thêm được gì thì khỏi dò."""
    in_water = {Hazard.NUOC_DANG, Hazard.MAC_KET} <= set(known)
    pinned = {Hazard.SAT_LO, Hazard.MAC_KET} <= set(known)
    found: set[Scene] = set()
    if (
        not in_water
        and _CAPSIZED.search(folded)
        and _boat_people(happening_now(normalize_for_match(_NOT_A_BOAT.sub(" qqq ", orig))))
    ):
        found.add(Scene.LAT_GHE)
        in_water = True
    heavy = not pinned and _HEAVY_WORD.search(folded)
    ahead = not in_water and _AHEAD_WORD.search(folded)
    if not heavy and not ahead:
        return found
    people = _INTO_SOUTHERN.sub(
        "vào", KIN_ACCENTED.sub("người", _NOT_YET.sub(" qqq ", without_warnings(orig)))
    )
    people = _NOT_ME.sub(r"\1 lúc \2", people)
    t = happening_now(normalize_for_match(only_real_people(people)))
    if heavy and _HEAVY_WORD.search(t) and _hurts_someone(t):
        found.add(Scene.BI_DE)
    if ahead and _AHEAD_WORD.search(t) and _carried_away(t):
        found.add(Scene.TROI_VE)
    return found
