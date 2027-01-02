"""Cấp cứu y tế mà người nhà kể bằng dấu hiệu, không dùng chữ "cấp cứu" (F07 T052).

``HAZARD_PATTERNS`` nhận các cụm rõ nghĩa ("khó thở", "bất tỉnh"). Phần này đọc hai cách kể còn lại:

* một dấu hiệu nói đủ nghĩa: đẻ rớt, hóc dị vật, máu không cầm, bị xe tông rồi không ngồi dậy được;
* nhiều dấu hiệu nhẹ KHÁC LOẠI cộng lại: "thở nhanh, ói hoài, hỏi không biết đang ở đâu". Không câu nào trong đó là "từ cấp
  cứu", nhưng bác sĩ nghe là biết nặng. Đếm loại dấu hiệu nên không phải liệt kê từng bệnh.

Ba câu trả lời: ``CO`` (đang xảy ra, thành P1), ``CHUA_RO`` (chưa biết nặng nhẹ: người trực đọc, không tự thành P3), ``KHONG``.
Tin đưa vào phải qua ``settled.without_settled`` trước: vế tiền sử, đã ổn, lời dặn đã được bỏ ở đó.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from enum import StrEnum
from functools import cache

from cuunan.extraction.scenes import BELONGINGS, NOT_SUBJECT, PERSON, PERSON_MODS
from cuunan.extraction.settled import Clause, clauses
from cuunan.nlp.normalize import normalize_for_match


class Medical(StrEnum):
    CO = "co"
    CHUA_RO = "chua_ro"
    KHONG = "khong"


# "cô", "dì", "cụ", "nó" gấp lại thành "có", "đi", "cứ", "no": chỉ nhận là người khi gõ có dấu
_KIN_ACCENTED = re.compile(r"\b(?:chú|bác|cô|cậu|dì|cụ|mợ|thím|dượng|mệ|má|mạ|tía|nó|bạn|khách|ổng|bả|ảnh)\b")
_NAMED_BI = re.compile(r"\bbi\b|\bxíu\b|\bxịu\b")  # "Bé Bi", "đứt tay xíu"
_WHO = rf"({NOT_SUBJECT}\b{PERSON}{PERSON_MODS}|\b(toi|tui|minh|cong nhan|hoc sinh|bo doi|tia|ma))"
_SOMEONE = re.compile(rf"{_WHO}\b")

# "Nhà không ngập": nói về chính chỗ người gửi. "Không ngập sâu", "không chỗ nào không ngập" thì vẫn là có nước.
_NOT_FLOODED = re.compile(
    r"\b(khong|chua|chang)( (bi|he|co|den noi))* ngap( (gi|nuoc))?\b(?! (sau|nang|lam|nhieu|cao|qua|nua|het|mai|noc|giuong|(toi|den) (mai|noc|giuong|goi|dau goi|nguc|bung|co|cua|gac|tang|lau|tran)))"
)
_NOWHERE_DRY = re.compile(r"\b(khong|chang)( \w+){0,2} (nao|dau|ai)( la)?( ma)? $")

# "nằm liệt 3 năm nay", "bệnh nền": người yếu từ trước, không phải cơn đột quỵ hôm nay
_CHRONIC = re.compile(
    r"\b(benh nen|man tinh|lau (nay|roi|nam)|(\d+|may|hai|ba|bon|muoi|gan|hon|chuc) nam( (nay|roi|lien))?|sau (con |khi |lan |dot )?(dot quy|tai bien|nhoi mau|mo)"
    r"|nam (liet|mot cho|1 cho)|nguoi (benh|bi) tai bien|nguoi benh dot quy|(?<!co )(?<!mot )(?<!hai )(?<!ba )(?<!\d )nguoi bi dot quy|tu (nho|be)|bam sinh|da mo)\b"
)
_NOW = re.compile(
    r"\b(tu (nhien|dung)|dot (nhien|ngot)|bong (dung|nhien)|vua( moi)?|moi (nay|day|bi)|dang|hoi nay|luc nay|nay gio|bay gio|gio|nua tieng|(sang|trua|chieu|toi|dem|khuya|hom) (nay|qua)|tu (sang|trua|chieu|toi|dem|khuya|hoi|nay|luc))\b"
)
_NOW_ACCENTED = re.compile(r"\b(?:chừ|nãy|hồi nãy|tự nhiên|đột ngột)\b")
_CALLS = re.compile(
    r"\b(cuu|giup|gap|khan( cap)?|sos|di vien|benh vien|nhap vien|cho di|dua di|cho( \w+){1,3} di|xe (cuu thuong|cap cuu)|bac si|115|lam sao|phai lam gi|lam gi (gio|day|bay gio)|voi a)\b"
)
_FLOOD = re.compile(r"\b(nuoc|ngap|lu|lut)\b")

# ---- nói đủ nghĩa ngay cả khi đứng một mình
_ALWAYS = re.compile(
    r"\b(dau( \w+){0,2} lan (ra|xuong|len|qua|sang)( \w+)? (tay|canh tay|vai|ham|co|lung)|om( \w+)? nguc( \w+){0,3} (mo hoi|nga|guc|la|ren)|nguc( \w+){0,4} lan (ra|xuong|len|sang)|soc (phan ve|nhiet|mat mau)|phan ve"
    r"|hoc (xuong|di vat|hat|keo|thit|com|dong xu|vien bi|cuc|mieng)|(mac|ket|nghen|ngang) (o |trong |ngay |cung )?(co hong|cuong hong)|di vat"
    r"|nuot( \w+){0,4} (mac|ket|nghen|vuong)( \w+){0,2} (co|hong)|(mat|moi) tim (tai|ngat|ren|den|lai)"
    r"|nuot( \w+){0,3} (dong xu|cuc pin|vien pin|pin|vien bi|cay dinh|cai dinh|kim|nam cham|manh kinh)"
    r"|mau( \w+){0,3} (khong|chua) (cam|ngung|dung|nin)|(khong|chua|kho) cam( duoc| noi)? mau|mau cam( \w+)? khong (duoc|noi)|khong con cam giac"
    r"|len con (co )?giat|uong( \w+){0,2} (hop|vi|lo|nam|dong|chuc vien|nhieu|qua lieu)( \w+)? thuoc|cham( phai| vao| trung)?( day)? dien( \w+){0,8} (nga|te|giat|guc|xiu|khong)|mau( \w+){0,3} uot( \w+)? (het|sung|dam|ca|quan|ao)|mau( \w+){0,2} (phut|phun|xit|tuon|lenh lang|be bet|chay dam dia)|mat( qua)? nhieu mau|dut (lia|gan lia|roi)( \w+)? (tay|chan|ngon)"
    r"|(tay|chan|ngon)( \w+){0,3} dut (lia|gan lia|roi)"
    r"|(dau|chan|mong|tay) (cua )?(em be|dua be|be|con|chau|thai)( \w+)? (ra|tho|loi|chui|lo)( ra)?( ngoai)?( roi)?|(em be|dua be|be|con) (sap|dang|gan) (ra|chui ra|lot long)( roi)?$"
    r"|(em be|dua be|be)( \w+){0,2} (tho|loi|chui) (dau|chan) ra|nhau( thai)? (chua|khong) (ra|bong)"
    r"|thai( \w+){0,3} (khong|het|ngung|it) (dap|may|cu dong)|sa day ron|san giat|tien san giat"
    r"|dung (mat|trong)|tron trung|mat( \w+)? (tron nguoc|dung trong|trong nguoc)|giat (dung dung|lien tuc|tung con|ca nguoi)|cung (ham|do|do ca nguoi)|(bi|nhiem|mac|len con) uon van"
    r"|(khong|het|chang) (bat duoc |thay |con )mach|(?<!hoc )(?<!day )(?<!tap )ep tim|ho hap nhan tao|ha hoi thoi ngat|xuat huyet nao|nhiem trung (mau|huyet)"
    r"|(nguoi|tay chan|minh|toan than)( \w+){0,2} (lanh (ngat|toat|tanh)|tim tai|tim ngat|tim lai)|moi( \w+)? (nhot|trang bech)|khong con run"
    r"|(nam|nga|guc) guc( \w+){0,3} khong|guc (xuong|tai cho)|mi mat( \w+){0,3} sup|(veo|lay|goi|keu|lac|danh|cau)( \w+){0,4} khong (u hu|hu he|ho he|u e|cua quay|mo mat|nhuc nhich|phan ung|biet gi|he hay)|khong mo (duoc )?mat"
    r"|(mieng|ham)( \w+)? (khong|kho)( the)? (ha|mo|khep)\b|(khong|kho)( the)? (ha|mo)( duoc)? (mieng|ham)|ham (bi )?cung( roi| lai| ngac| do|$)"
    r"|(?<!tiem )(?<!chich )(?<!mui )(?<!ngua )(?<!phong )uon van (roi|nang)|nghi( \w+)? uon van|(te|nga)( \w+){0,2} nam (im|bat dong)|co cung( \w+)? khong (cui|gap|quay)"
    r"|(doi|dinh|sap|muon|tinh|dang)( \w+)? nhay (xuong|cau|song|lau|gieng))\b"
)
_ALWAYS_ACCENTED = re.compile(
    r"\bcổ\s+(?:bị\s+|gáy\s+)?cứng\b|\bcứng\s+cổ\b|^co (?:bi |gay )?cung(?: (?:do|ngac|lai|roi|lam|qua))?$|\b(?:sắp|đang|chuẩn bị|mới|vừa|muốn)\s+(?:đẻ|đẻ rớt|đẻ rơi)\b|\bđẻ\s+(?:rớt|rơi)\b|\brặn\b|\b(?:mắc|kẹt|nghẹn|vướng)(?:\s+\w+){0,3}\s+(?:cổ|họng)\b(?!\s+áo)|\bhóc\b(?!\s+búa)"
    r"|\bsặc\s+(?:sữa|cháo|bột|nước)\b|\btreo cổ\b|\b(?:cắt|rạch|cứa)\s+(?:cổ )?(?:tay|mạch)(?:\s+\w+){0,3}\s+(?:tự tử|tự sát|tự vẫn|chết)\b|\bnhảy\s+(?:cầu|sông|lầu|giếng)\b"
    r"|\b(?:uống|nuốt)(?:\s+\w+){0,5}\s+(?:tự tử|tự sát|tự vẫn|quá liều)\b|\b(?:tự tử|tự sát|tự vẫn)(?:\s+\w+){0,4}\s+(?:máu|thuốc|bất|cứu|rồi)\b|\bđang\s+(?:tự tử|tự sát|tự vẫn)\b"
    r"|\bbị\s+(?:đâm|chém|bắn)\b|\bnói\s+(?:sảng|nhảm)\b|\b(?:mặt|môi|người)\s+(?:\w+\s+){0,2}tím\b|\btím\s+(?:tái|ngắt|lại|lịm|đen|mặt|rịm|môi)\b|\btrợn\s+(?:mắt|trừng|ngược)\b|\b[sx]ùi\s+bọt\b"
)
# Người sống nhờ máy: máy sắp hết pin là cấp cứu dù lúc này chưa sao
_LIFE_SUPPORT = re.compile(r"\bmay (tho|tao oxy|oxy|tro tho|loc oxy)\b")
_POWER_GOING = re.compile(
    r"\b(pin|ac quy|binh)( \w+){0,3} (con|het|sap|can|yeu)\b|\b(con|het|sap het)( \w+){0,2} pin\b|\b(cup|mat|khong co|het|cat) dien\b|\bmay phat\b|\bngung\b"
)
_STROKE = re.compile(r"\bdot quy\b")
_STROKE_OR_OLD = re.compile(
    r"\b(tai bien( mach mau nao)?|nhoi mau( co tim)?|suy tim cap|len con (dau )?tim)\b"
)
_FACE = re.compile(
    r"(?<!lo )(?<!met )(?<!cuoi )(?<!khoc )\bmeo( (han|xech|mot|ben|1|ca)){0,3} (mat|mom|mieng|han|xech)\b|\b(mat|mieng|mom)( \w+){0,2} (meo|xech|lech|xe (mot|1|han|xuong))\b"
    r"|\bnuoc (mieng|dai|bot)( \w+){0,2} (chay|trao)\b"
)
_SPEECH = re.compile(
    r"\bnói(?:\s+(?:chuyện|năng))?(?:\s+(?:cứ|bị|hơi))*\s+(?:đớ|ngọng|líu|lắp|khó|không rõ|không ra|không được|không thành)\b|\b(?:đớ|líu|cứng)\s+lưỡi\b|\bú ớ\b|\bấp úng\b"
    r"|\bnoi (?:ngong|liu|lap|khong ro|khong ra|khong thanh|khong duoc)\b|\bcung luoi\b|\bu o khong\b|\bhoi khong noi duoc\b|\bkhông (?:nói được|ra câu|tròn câu)\b|\bkhong (?:ra|tron) cau\b"
)
_SIDE = re.compile(
    r"\bcam (ly|chen|dua|muong|bat|coc)( \w+){0,2} (rot|roi)\b|\b(tay|chan) (trai|phai)( \w+){0,2} (te )?liet\b"
    r"|\btay( \w+){0,2} cam( \w+){1,3} (cung )?(roi|rot|khong (noi|duoc|chac))\b|\b(yeu|liet|te|te liet|te rep|xuoi)( \w+){0,2} (nua nguoi|mot ben|1 ben|ben (phai|trai))\b|\bnua nguoi( \w+){0,3} (mem|yeu|liet|te|xuoi|khong|cung)\b"
    r"|\b(tay|chan)( \w+){0,5} (khong|chang)( \w+)? (nhac|gio|co|cu dong|nhuc nhich|cam|dieu khien|cam giac)\b|\b(mot ben|1 ben)( \w+){0,3} (yeu|liet|te|xuoi|khong|mem)\b"
    r"|\b(tay|chan)( \w+){0,3} (nhac|gio|co|dua)( \w+)? khong (len|noi|duoc)\b|\bkhuyu( \w+)? (chan|goi)\b"
)
# ---- cần thêm một vế nữa mới đủ nặng
_ALLERGY = re.compile(
    r"\b(di ung|noi (man|me day|ban)|hai san|ong( \w+){0,2} (dot|chich)|kien( \w+)? (dot|can)|(uong|tiem|chich) thuoc|an trung)\b"
)
_SWELLING = re.compile(
    r"\bsung( \w+){0,3} (moi|mat|hong|luoi|co|mi mat|vu|phu|het)\b|\b(moi|mat|hong|luoi)( \w+){0,2} sung\b"
)
_MANY_STINGS = re.compile(
    r"\bong\b(?:\s+\w+){0,3}\s+(?:đốt|chích)(?:\s+\w+){0,5}\s+(?:mũi|vết|nốt|đầy|khắp|nhiều|sưng|quá)\b|\b(?:đàn|bầy|cả tổ)\s+ong\b(?:\s+\w+){0,3}\s+(?:đốt|chích)\b"
)
_SNAKE = re.compile(
    r"\bran (?:luc|ho|cap|bien|mai gam|cham quap|cuop)(?: (?:cuop|mang|chua|dat|nong|nia))? (?:\w+ ){0,2}(?:can|cap|mo)\b|\b(?:rắn|hổ\s+(?:đất|mang|chúa|mèo|bướm)|cạp\s+(?:nong|nia)|chàm\s+quạp|lục\s+đuôi)\b(?:\s+\w+){0,4}\s+(?:mổ|cắn|táp|đớp|phập|đốp)\b"
    r"|\b(?:ran|ho (?:dat|mang|chua)|cap (?:nong|nia))( \w+){0,2} (?:mo|tap|dop) (?:o|vao|vo|trung|ngay|chan|tay)\b"
)
_FELL = re.compile(
    r"\b(?<!y )(?<!tram y )(te(?! (de|liet|cong|nhi))|nga|rot|roi|lon|truot( chan)?)( \w+){0,6} (mai|mai ton|noc|lau|gac|thang|cau thang|cay|cay dua|gian giao|tang( \w+)?|xe|gieng|ho|cong|xuong|nha tam|san|dap dau)\b"
    r"|\b(te|nga)( \w+)? (xe|cau thang|lau|dap)\b"
)
_CANNOT_MOVE = re.compile(
    r"\bkhong( the)? (day|ngoi|dung|nhuc nhich|cu dong|di|nhac|cua quay|nhuc)( \w+){0,2} (duoc|noi)\b|\bkhong (nhuc nhich|cu dong|cua quay)\b"
    r"|\bnam (im|bat|luon|giua duong|quay|go|sap|vat)\b|\b((?<!chi )(?<!con )(?<!co )dau|gay|vo|bien dang)( \w+){0,3} (lung|chan|tay|co|dau|hong|suon|dui)\b|\bmau\b|\bbat day\b"
)
# Nằm im mà không kể vì sao: chưa biết nặng nhẹ. "Xe không nhúc nhích được" là chuyện xe
_STILL = re.compile(
    r"\bkhong( the| con)? (cu dong|dong day|cua quay)( \w+)?( duoc| noi)?\b|(?<!xe )\bkhong( the)? nhuc nhich( \w+)? (duoc|noi)\b"
)
_VEHICLE = re.compile(
    rf"{_WHO}( \w+){{0,3}} bi (xe|o ?to|oto|container|tau|cong nong|may cay|may cua)( \w+){{0,2}} (tong|dam|can|hat|dung|cuon|quet|cua|de|chen)\b"
    r"|\btai nan( giao thong| lao dong| xe)?\b"
)
_SHOCK = re.compile(r"\bbi giat\b(?! (minh|tui|do|day chuyen|dien thoai|mat|no|gan))")
_ELECTRIC = re.compile(r"\b(dien|day dien|o cam|ro dien|cau dao|ho dien)\b")
_BURN = re.compile(
    r"\b(?:bỏng|phỏng|phựt|nước sôi|axit|tạt|cháy)\b|\b(?:phong rop|bong (?:nang|rop|het|ca)|nuoc soi|axit)\b"
)
_BURN_AREA = re.compile(
    r"\b(het|ca|khap|toan|nhieu|day)( \w+){0,2} (mat|nguc|bung|lung|chan|tay|nguoi|than|dau|dui|co)\b|\b(rop|phong rop|tuot da|lot da|da( \w+)? (trang bech|den))\b|\b(mat|nguc|bung|lung)\b"
)
_CHILD = re.compile(
    r"\b(be|chau|em be|tre|so sinh|con (em|toi|tui|minh|gai|trai)|dua nho|thang be|\d+ (thang|tuan|ngay) tuoi|\d+ thang)\b"
)
_CHILD_BAD = re.compile(
    r"\bmắt\s+(?:trũng|hõm|lõm)\b|\bmat trung\b|\b(?:không|khong)(?: (?:chịu|chiu|thèm|them))? (?:bú|bu)\b|\b(?:bỏ|bo) (?:bú|bu)\b"
    r"|\bkhóc (?:không|khong) (?:ra|có) (?:nước mắt|tiếng)\b|\bthóp\b(?:\s+\w+){0,2}\s+(?:lõm|phồng)\b|\b(?:lừ đừ|lu du|li bì|li bi|ngủ gà|ngu ga|lả đi|la di|rũ|mềm nhũn|mem nhun)\b"
    r"|\b(?:không|khong|chưa|chua) (?:đi )?(?:tiểu|tieu|đái|dai)\b"
)
_SICK_CHILD = re.compile(r"\b(sot|tieu chay|ia chay|di ngoai|non|oi|mat nuoc|tim|kho|ho)\b")
# Ra máu khi mang thai hay sau sinh: "máu ra ướt mấy cái khăn", "ra máu nhiều lắm"
_PREGNANT = re.compile(
    r"\b(bau|mang thai|co thai|co bau|(moi |vua )?(sinh|de|sanh)( \w+){0,2} (xong|roi|\d+ (ngay|tuan|hom))|san phu|ba de|sau sinh|hau san)\b"
)
_BLEEDS = re.compile(
    r"\b(mau( \w+){0,2} ra|ra( \w+)? mau|bang huyet|ra( lai)?( \w+)? nhieu( \w+){0,2} uot|uot( \w+){0,3} khan|xuat huyet)\b"
)
_WOUND = re.compile(
    r"(?<!duong )(?<!day )(?<!cau )(?<!cap )\b(dut|dam|cua|chem|rach|thung|dap|nat|ket|cat (vao|vo|trung|phai|sau))( \w+){0,4} (tay|chan|dau|bung|dui|co|nguc|ngon|mat)\b|\bvet thuong\b"
)
_WOUND_BAD = re.compile(
    r"\b(sau( lam| qua| hoam)?|toi xuong|thay xuong|lo xuong|loi( \w+)? (xuong|ruot|thit)|dap nat|nat|toac|be bet|(chay|ra|mat) (qua |rat )?nhieu mau|mau( \w+)? (nhieu|chay)|mau( \w+){0,3} (uot|phun|dam|phut)|khong (cam|ngung))\b"
)
# Vết thương cũ đang nhiễm trùng: cần thuốc, cần đi khám (P2 theo ``needs_care``), không phải cấp cứu trong giờ
_INFECTED = re.compile(r"\b(nhiem trung|sung tay|mung mu|co mu|lam mu|lo loet)\b")
_BLEEDING_STOPPED = re.compile(r"\bmau( da)? cam( duoc)?( roi)?\b|\b(da|vua) cam( duoc)? mau\b")
_BELLY = re.compile(r"\bdau( \w+)? bung\b|\bbung( \w+){0,2} dau\b")
_BELLY_BAD = re.compile(
    r"\b(cung|go|gong|quan|quai|du doi|xe|khong chiu (noi|duoc)|vat va|toat mo hoi|va mo hoi|lan lon|oi ra|non ra|ho chau phai|ruot thua|tre kinh)\b"
)
_CHEST = re.compile(
    r"\b(nang|that|bop|nhoi|ep|buot)( \w+)? (nguc|tim)\b|\bnguc( \w+){0,2} (nang|that|bop|nhoi|de)\b"
)
_HARM = re.compile(
    r"\b(?:muốn|đòi|định|dọa|tính)(?:\s+\w+){0,3}\s+(?:tự tử|tự sát|tự vẫn)\b|\b(?:tự tử|tự sát|tự vẫn)\b|\b(?:doi|muon|dinh|doa) tu tu\b"
    r"|\bkhông\s+(?:còn\s+)?(?:muốn|thiết)\s+sống\b|\bkhong (?:con )?(?:muon|thiet) song\b|\bđừng tìm\b|\bvĩnh biệt\b"
)
_HARM_DONE = re.compile(
    r"\b(cat (tay|co tay|mach)|rach tay|uong( \w+){0,3} thuoc|mau( \w+)? chay|treo|nhay|tren (thanh cau|lan can|noc|san thuong))\b"
)
_FANGS = re.compile(r"\b(hai|2) (dau|lo|vet) (rang|nho|kim|xiu)\b")
_SWOLLEN = re.compile(r"\bsung\b(?! (rang|loi|nuou))|\bmi mat( \w+){0,3} sup")
_BITTEN = re.compile(
    r"\b(hai|2) (dau|lo) rang\b|\b(cho|meo|khi|rit|ret|bo cap|nhen|con gi)( \w+){0,2} (can|chich|dot|cao)\b(?! (nhau|do|day|rach|dep|giay|xe|ga|vit|meo|lon|heo))"
)

# ---- dấu hiệu cộng dồn. Loại nặng: đi kèm bất kỳ loại nào khác là đủ
_SERIOUS: dict[str, re.Pattern[str]] = {
    "nguc": re.compile(
        r"\b(dau|that|nang|bop|de|om|tuc cho|dau cho)( \w+)? (that )?nguc\b(?! xuong)|\bnguc( \w+)? dau\b"
    ),
    "lu_lan": re.compile(
        r"\btra loi( \w+)? (lung tung|lan lon|linh tinh|khong ra)|\bhoi gi( cung)?( \w+)? (u|um|o)\b|\bhoi (thi |gi |cung |ma )*(khong biet (gi|dang o dau|minh la ai)|khong( thay| con)? (thua|dap|tra loi|noi))"
        r"|\bkhong biet gi (het|nua|ca|roi)\b|\bnoi( chuyen)?( cu)? (nham|sang|lan|lam nham|bay ba)\b|\b(lo do|lu du|lu lan|lo ngo|mat dai|ngu ga|li bi|u o|nua tinh nua me)\b|\bkhong (nhan ra|con tinh tao|tinh tao)\b"
        r"|\b(keu|goi|lay|kiu|danh thuc)( \w+){0,2} khong( thay)? (tra loi|thua|dap|day|nhuc nhich|mo mat)\b"
    ),
    "tho": re.compile(
        r"\btho( \w+){0,2} (hut hoi|khe|rit|phi pho|nong|gap|ngap|nhanh|doc|hat|kho|yeu|khong)\b|\b(hut hoi|kho khe|ngop tho|nghet tho|hong hoc|ngoi (chom )?(toi truoc |moi )?tho)\b|\btho khong\b"
    ),
    "ngat": re.compile(
        r"\bxiu\b|\bnam guc\b(?! (mat|dau) (khoc|ngu))|\b(nga|guc)( \w+)? (quy|guc|xuong bat|qua mot ben)\b|\bguc( \w+)? (xuong|ngoai|giua|tren|ngay|trong)\b|\bcai nga\b"
    ),
    "co_rut": re.compile(r"\bco (rut|quap|that|giat)\b"),
    "nuot_noi": re.compile(
        r"\b(kho|khong) nuot\b|\bnuot( \w+)? khong\b|\bkhan dac\b|\bkhong( \w+){0,2} ra tieng\b|\bnoi khong (duoc|ra|tron)\b"
    ),
    "mach": re.compile(
        r"\bmach( \w+){0,2} (yeu|nhanh|cham|nhe|loan)\b|\btim dap( \w+){0,2} (nhanh|loan|yeu|cham|thinh thich)\b"
    ),
    "mau_da": re.compile(
        r"\bmat( \w+){0,2} (hoi )?xanh\b(?! (la|da troi))|\b(da|mat|nguoi|moi|mat mui)( \w+){0,2} (tai met|tai nhot|tai xanh|nhot|trang (bech|nhot|toat)|xanh (xao|met|le)|xam|(?<!hoi )(?<!di )(?<!ghe )(?<!qua )(?<!vieng )tham(?! (hoi|nha|vieng))( het| den)?)\b|\btai (met|nhot|xanh)\b|\bxanh (xao|met)\b"
    ),
    "mau": re.compile(
        r"\b(ho|oi|non|tieu|di ngoai|khac)( \w+)? ra( \w+)? (mau|bot hong)\b|\bbot hong\b|\bmau( \w+)? (dang )?chay\b|\bmau( \w+){0,4} ra( \w+)? nhieu\b"
    ),
}
_MILD: dict[str, re.Pattern[str]] = {
    "yeu": re.compile(
        r"\b(tay chan|chan tay|nguoi|minh may)( \w+){0,3} (mem (xeo|nhun|oat)|xuoi|ru)\b|\bkhong( \w+)? (ngoi|dung|nhac|day|buoc)( \w+){0,2} (noi|duoc|vung)\b|\b(la di|kiet suc|duoi suc|met la|met lu|xuong suc)\b"
    ),
    "non": re.compile(
        r"\b(non|oi)( \w+){0,2} (hoai|lien tuc|mai|suot|thao|thoc|ca dem|khong ngung|may lan|nhieu|mua)\b|\bnon thoc\b|\btieu chay( \w+){0,2} (lien tuc|hoai|nhieu|ca dem|suot|\d+ ngay)\b"
    ),
    "sung": re.compile(
        r"\bsung (tim|vu|phu|het|to|tay|den)\b|\b(mat|moi|hong|luoi|co|chan|tay|nguoi|bung)( \w+){0,3} (sung|phu)\b"
    ),
    "lanh_run": re.compile(
        r"\b(?<!troi )(run (cam cap|lay bay|bat|lien|lap cap)|lanh (ngat|toat|cong|run))\b|\b(va|toat|do) mo hoi\b"
    ),
    "dau": re.compile(
        r"\bdau( \w+){0,4} (xe|du doi|quan|khong chiu|nhu (dao|xe|cat)|thau troi|la het|khoc thet|lan lon)\b"
    ),
    "sot": re.compile(
        r"\bsot( \w+){0,3} (39|40|41|cao|run|ret)\b|\b(be|chau|con)( \w+){0,3} (nong|ham hap)\b"
    ),
    "quay_khoc": re.compile(r"\b(quay|khoc)( khoc)?( \w+){0,2} (dem|hoai|suot|mai|ngay)\b"),
    "met": re.compile(
        r"\bmet tu (sang|trua|chieu|toi|dem|hom)\b|\bnam( \w+)? (hoai|li|bep|suot)\b|\b(khong|bo) (chiu )?an\b"
    ),
}
# Hợp của mọi mẫu trong bảng: dò một lần thay cho cả chục lần khi tin không có dấu hiệu nào. Hợp nên không giấu được mẫu nào.
_ANY_SERIOUS = re.compile("|".join(f"(?:{rx.pattern})" for rx in _SERIOUS.values()))
_ANY_MILD = re.compile("|".join(f"(?:{rx.pattern})" for rx in _MILD.values()))

# Hoàn cảnh làm một dấu hiệu nặng trở thành đủ
_EXPOSED = re.compile(
    r"\b(loc mau|chay than|insulin|tieu duong|suy than|benh tim|suy tim|hen|copd|benh phoi|mang thai|co bau|bau \d+|nam rung|ca noc|thuoc (tru )?(sau|chuot|co)|may (phat|no)|di ung|ngam (nuoc|minh)|bi (ran|ong|can|dot|dien|de|dap)|(moi |vua )?sinh (xong|em|con|roi)|de xong)\b"
)

# ---- lưới chung: có người bị một chuyện mà hệ thống không đọc ra là chuyện gì
_NOT_HEALTH = (
    r"(ngap|mat|cat|cup|hu|uot|troi|co lap|thieu|doi|het|ket|mac ket|nuoc|lu|bao|gio|tre|cham|lac|lo|tu choi|chan|khoa|phat|bat|goi|hoi|chia cat|roi mat|treo|loi|nham"
    r"|sap|do|thiet hai|anh huong|cach ly|dong|lua|hack|muon|cuop|trom|boom|quen|gian doan|sut|tuot|ho|dien|sai|lam phien|la|mang|che|phan anh)"
)
_HAPPENED = re.compile(rf"{_WHO}( \w+){{0,2}} bi (?!{_NOT_HEALTH}\b)\w+")
_CUT_SHORT = re.compile(
    rf"^(?!.*\b(cam on|chao|cho|goi|nho|bao|la|cua|nhe|nha|a)\b).*{_WHO}( \w+){{0,2}} (bi|dang|dang bi)$|^{_WHO}$"
)
_SOMETHING_WRONG = re.compile(
    r"\b(co|hinh nhu)?( \w+)? ?bi (sao|gi) (do|roi|ay|a|day)\b|\bco (chuyen|viec)( gap)? roi\b|\b(be|chau|em be)( \w+){0,3} nong (qua|hoai|ran|hung huc)\b|\b(can|tim|xin|co)( \w+){0,3} bac si\b(?! (nao|khong ban|quen))"
)
# Kêu giúp mà không nói chuyện gì
_PLEA = re.compile(
    r"\b(cuu|giup)( \w+){0,3} (voi|gap|lien|di|a)\b|\b(qua|toi|den|ghe) (nha|cho) (em|toi|tui|minh|con|chau)( \w+){0,2} (lien|gap|ngay|di|voi)\b"
)
_UNWELL = re.compile(
    rf"{_WHO}( \w+){{0,6}} (kho chiu( trong nguoi)?|met (qua|lam|la|met)|kiet suc|yeu (lam|qua|dan)|khong (khoe|on)|nguy|la nguoi|xiu|choang|xay xam|hoa mat|bo an)\b|\bkhong (an|chiu an)( duoc| uong)?$"
    rf"|\bkhong (goi|lien lac)( duoc)?( \w+){{0,2}} {PERSON}\b"
)
# Đã nói rõ xin gì, hỏi gì: không phải lời kêu trống
_ASKS_FOR = re.compile(
    r"\b(xin|can|thieu|het|ho tro|mua|muon|hoi|so (dien thoai|may)|gao|mi|nuoc (uong|sach|ngot)|sua|ta|dien|pin|sac|chan|men|quan ao|ao phao|duong|tien|don|chuyen|cho o|cau|cay|heo|lon|trau|bo|ga|vit|xe|ghe|do|tin|bai|chia se|share|dang|nguyen|cam on)\b"
)


def without_denied_flood(t: str) -> str:
    """Bỏ "nhà không ngập" khỏi dạng gấp ``t``; "không chỗ nào không ngập" thì giữ."""
    return _NOT_FLOODED.sub(
        lambda m: m.group() if _NOWHERE_DRY.search(t[max(0, m.start() - 40) : m.start()]) else " ", t
    )


# "Cần Thơ ngập" gấp thành "thở ngạt", "nước có rút" thành "co rút"
_SOUNDS_LIKE_SIGN = re.compile(
    r"\b(?:cần thơ|phú thọ|có thật|(?<!tay )(?<!chân )(?<!ngực )(?<!người )(?<!ngực ba )(?<!ngực mẹ )(?<!ngực ông )(?<!ngực bà )(?<!ngực em )có (?:rút|thắt|quắp)"
    r"|thuyền thúng|thúng|đứt (?:dây|neo|cáp|xích)|trôi mất|(?<!gục tại )(?<!tức )(?<!đau )chỗ|cho)\b"
)
# "Gọi trạm không thấy trả lời": không phải người bệnh lơ mơ
_NO_ANSWER = re.compile(
    # "ông xã", "bà xã" là chồng, vợ; "anh đội trưởng", "con đội mũ" là người
    r"\b(?:goi|nhan)(?: \w+){0,2} (?:(?<!ong )(?<!ba )xa|phuong|tram|ubnd|uy ban|cong an|11[2345]|tong dai|benh vien|doi(?! (?:truong|mu|non))|so)(?: \w+){0,4}? khong(?: (?:thay|ai|co ai))* (?:tra loi|bat may|nghe)\b"
)


# "của" bỏ dấu thành "cứa"; "thuốc co giật" là tên thuốc, không phải ai đang co giật
_OF_AND_REMEDY = re.compile(r"\bcủa\b|(?<=thuốc )(?:chống )?co giật\b")


def _people(c: Clause) -> str:
    """Dạng gấp của vế, danh xưng gõ có dấu ("cô", "dì", "cụ") đổi thành "người", tên "Bi" không đọc là "bị"; bỏ đồ đạc của ai đó."""
    if not c.marked:
        return _NO_ANSWER.sub(" qqq ", BELONGINGS.sub(" qqq ", c.said))
    raw = _OF_AND_REMEDY.sub(" ", c.raw)
    raw = _NAMED_BI.sub("qqq", _KIN_ACCENTED.sub("người", _SOUNDS_LIKE_SIGN.sub("qqq", raw)))
    return _NO_ANSWER.sub(" qqq ", BELONGINGS.sub(" qqq ", normalize_for_match(raw)))


_DENIED_SIGN = re.compile(
    r"\b(khong|chua|het)( (bi|co|con|he|thay|dau hieu))* (dau( (dau|nguc|bung|nhuc|gi))?|kho tho|sot|non|oi|chong mat|chay mau|tuc nguc|co giat|tieu chay|sung|te|phu)\b(?! (len|dai|noi))"
)


def _stroke_signs(said: str, raw: str) -> int:
    return sum((bool(_FACE.search(said)), bool(_SPEECH.search(raw)), bool(_SIDE.search(said))))


def _added_up(whole: str) -> Medical:
    if not _ANY_SERIOUS.search(whole):
        if not _ANY_MILD.search(whole):
            return Medical.KHONG
        return Medical.CHUA_RO if sum(bool(rx.search(whole)) for rx in _MILD.values()) >= 2 else Medical.KHONG
    kinds = sum(bool(rx.search(whole)) for rx in _SERIOUS.values())
    if kinds >= 2 or _EXPOSED.search(whole) or _ANY_MILD.search(whole):
        return Medical.CO
    return Medical.CHUA_RO


def _clause(said: str, raw: str, has: Callable[[re.Pattern[str]], bool], strokes: int) -> Medical:
    """Một vế. ``has``: mẫu có trong CẢ phần còn mở của tin không. ``strokes``: số loại dấu hiệu đột quỵ có trong cả tin."""
    now = bool(_NOW.search(said) or _NOW_ACCENTED.search(raw))
    calls = bool(has(_CALLS))
    if _ALWAYS.search(said) or _ALWAYS_ACCENTED.search(raw) or _SNAKE.search(raw):
        return Medical.CO
    chronic = bool(_CHRONIC.search(said))
    signs = _stroke_signs(said, raw)
    if signs and not chronic and (now or calls or strokes >= 2):
        return Medical.CO
    if _STROKE.search(said) and not chronic:
        return Medical.CO if now or calls or not has(_FLOOD) else Medical.CHUA_RO
    if _STROKE_OR_OLD.search(said) and not chronic:
        # "nhà có mẹ bị tai biến, nước vào nhà": kể người yếu trong nhà ngập, luật ngập lo phần đó
        if has(_FLOOD) and not now:
            return Medical.KHONG
        return Medical.CO if now or calls else Medical.CHUA_RO
    if _SHOCK.search(said) and has(_ELECTRIC):
        return Medical.CO
    if _VEHICLE.search(said) or _FELL.search(said):
        if has(_CANNOT_MOVE):
            return Medical.CO
        return Medical.CHUA_RO if _SOMEONE.search(said) else Medical.KHONG
    if _MANY_STINGS.search(raw) or (_SWELLING.search(said) and has(_ALLERGY)):
        return Medical.CO
    if _BURN.search(raw) and has(_BURN_AREA) and has(_SOMEONE):
        return Medical.CO
    if _CHILD_BAD.search(raw) and has(_CHILD):
        return Medical.CO if has(_SICK_CHILD) else Medical.CHUA_RO
    if has(_LIFE_SUPPORT) and _POWER_GOING.search(said):
        return Medical.CO
    if _WOUND.search(said) and has(_SOMEONE) and not has(_BLEEDING_STOPPED):
        if _INFECTED.search(said) and not has(_WOUND_BAD):
            return Medical.KHONG
        return Medical.CO if has(_WOUND_BAD) else Medical.CHUA_RO
    if _BLEEDS.search(said) and has(_PREGNANT) and not has(_BLEEDING_STOPPED):
        return Medical.CO
    if _BELLY.search(said) and has(_BELLY_BAD):
        return Medical.CO
    if _CHEST.search(said):
        return Medical.CO if now or calls else Medical.CHUA_RO
    if _HARM.search(raw):
        return Medical.CO if has(_HARM_DONE) else Medical.CHUA_RO
    if _FANGS.search(said) and has(_SWOLLEN):
        return Medical.CO
    if _BITTEN.search(said) or _SWELLING.search(said) or (signs and not chronic):
        return Medical.CHUA_RO
    if _STILL.search(said) and has(_SOMEONE) and not chronic:
        return Medical.CHUA_RO
    return Medical.KHONG


def read_medical(open_text: str) -> Medical:
    """``open_text``: phần còn mở của tin (``without_settled``), bản NFC chữ thường. Dấu hiệu nặng nhất thắng."""
    parts = [(_DENIED_SIGN.sub(" ", _people(c)), c.raw) for c in clauses(open_text)]
    whole = " , ".join(said for said, _ in parts)
    strokes = _stroke_signs(whole, " , ".join(raw for _, raw in parts))
    has = cache(
        lambda rx: bool(rx.search(whole))
    )  # chỉ sống trong lần gọi này; tin dài lặp vế thì mỗi mẫu dò một lần
    levels = {_clause(said, raw, has, strokes) for said, raw in dict.fromkeys(parts)}
    levels.add(_added_up(whole))
    if Medical.CO in levels:
        return Medical.CO
    return Medical.CHUA_RO if Medical.CHUA_RO in levels else Medical.KHONG


# Dấu hiệu nhẹ hơn cấp cứu, đủ để biết người bệnh mạn tính đang trở nặng khi hết thuốc. "Mệt" gấp trùng "mét", "ói" trùng
# "ơi", "phù" trùng "Phú": gõ có dấu thì đọc trên bản gốc.
_WEAKENING_ACCENTED = re.compile(
    r"\b(?:người|rã|mệt)\s+lả\b|\bmới (?:hé|mở)(?: được| đc)? mắt\b|\bxiêu vẹo\b|\bmệt\b|\bnôn\b|\bói\b|\bphù\b|\bchoáng\b|\bchóng mặt\b|\bhoa mắt\b|\bxây xẩm\b|\bbủn rủn\b|\btức ngực\b|\bđau đầu\b|\bnhức đầu\b|\btê\s+(?:tay|chân|rần|hai)\b|\b(?:tay|chân)(?:\s+(?:tay|chân))?\s+(?:bị\s+)?tê\b|\bmắt\s+mờ\b|\bmờ\s+mắt\b|\brun\s+(?:tay|rẩy)\b|\bvã mồ hôi\b|\bhồi hộp\b"
)
_WEAKENING_PLAIN = re.compile(
    r"\b((nguoi|ca nguoi) la (di|ra|lai)|(dung|ngoi) day la (xieu|te|loang choang)|moi (he|mo)( duoc)? mat|chong mat|choang|hoa mat|xay xam|bun run|tuc nguc|dau dau|nhuc dau|te (tay|chan|ran)|mat mo|mo mat|run tay|va mo hoi|non oi|oi mua|(non|oi) (ra|hoai|nhieu|lien tuc)|phu (chan|ne|thung)|met (qua|lam|moi|la|nhieu)|(nguoi|hoi|rat|dang|thay|keu|than) met)\b|^met$|\bnoi kho$"
)


# Lời khai KHÔNG có dấu hiệu nào, và chữ trùng: "Phù Mỹ", "phù sa", "nôn nóng", "hồi hộp chờ"
_SIGN = r"(?:mệt(?: mỏi)?|nôn|ói|phù|choáng|chóng mặt|hoa mắt|xây xẩm|tức ngực|đau ngực|khó thở|đau đầu|nhức đầu|đau|tê(?: tay)?(?: chân)?|run(?: tay)?|vã mồ hôi|co giật|triệu chứng)"
_NO_SIGN = re.compile(
    rf"\b(?:không|chưa|chẳng|hết|ko|k|hổng|hông)(?: (?:bị|có|còn|hề|thấy|ai|hay|cảm thấy))* {_SIGN}\b(?:(?: hay| hoặc| với| và)? {_SIGN}\b)*"
    r"|\bphù (?:mỹ|cát|yên|cừ|sa|hợp|ninh|lưu|du|đổng|hộ|vân|đăng|lãng|dung|khê|liễn|linh|lỗ|tân|lộc)\b|\bnôn nóng\b|\bhồi hộp (?:chờ|đợi|theo|quá)\b"
    r"|\b(?:chạy|dọn|đi mua|thức|canh)\b(?:\s+(?!giờ\b)\w+){0,6}\s+mệt\b|\b(?:nhức|đau) đầu nhẹ\b"
)
_NO_SIGN_PLAIN = re.compile(
    r"\b(khong|chua|chang|het)( (bi|co|con|he|thay|ai|hay))* (met( moi)?|choang|hoa mat|te|run|nhuc dau|dau dau|chong mat|kho tho|dau nguc|trieu chung)\b"
)


def shows_symptoms(open_text: str) -> bool:
    """Người bệnh đang có dấu hiệu trở nặng, dù chưa đủ để tự nó là cấp cứu. Dùng cho ca hết thuốc (``medicine.py``)."""
    for c in clauses(open_text):
        raw = _NO_SIGN.sub(" qqq ", c.raw)
        said = _NO_SIGN_PLAIN.sub(
            " ", _DENIED_SIGN.sub(" ", _people(Clause(raw, normalize_for_match(raw), c.end)))
        )
        if _ANY_SERIOUS.search(said) or _SPEECH.search(raw) or _SIDE.search(said) or _FACE.search(said):
            return True
        if _WEAKENING_ACCENTED.search(raw) if c.marked else _WEAKENING_PLAIN.search(said):
            return True
    return False


def something_happened(open_text: str) -> bool:
    """Có người "bị" một chuyện, hay "không khỏe", mà không luật nào đọc ra. Chỉ gọi khi tin chưa có dấu hiệu nào khác."""
    parts = clauses(open_text)
    said = [_people(c) for c in parts]
    if said and _CUT_SHORT.search(said[-1]):
        return True
    if any(_SOMETHING_WRONG.search(t) for t in said):
        return True
    if any(_PLEA.search(t) for t in said) and not _ASKS_FOR.search(" , ".join(said)):
        return True
    return any((_HAPPENED.search(t) or _UNWELL.search(t)) and not _CHRONIC.search(t) for t in said)


__all__ = ["Medical", "read_medical", "shows_symptoms", "something_happened", "without_denied_flood"]
