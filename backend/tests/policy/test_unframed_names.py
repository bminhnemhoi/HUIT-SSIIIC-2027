"""F07 T051: tên người không có dấu hiệu nào quanh nó, và mặt ngược lại: địa danh, chữ thường không bị che nhầm.

Hai bộ câu dưới viết trước khi sửa luật, trừ phần cuối mỗi bộ (thêm sau khi đọc chỗ sai trên ``het-thuoc.yaml``). Tên người, số
nhà đều đặt ra.
"""

import json
import re
from pathlib import Path

import pytest
import yaml

from cuunan.domain.enums import ActorKind, Verdict
from cuunan.domain.models import ProposedAction
from cuunan.nlp.normalize import NAME_MASK, mask_for_external, replace_phones, to_nfc_clean
from cuunan.policy.rules.pol_003_cloud_pii import evaluate

ROOT = Path(__file__).resolve().parents[3]


def _verdict(text: str) -> Verdict:
    action = ProposedAction(
        action="GOI_LLM_DAM_MAY", actor_kind=ActorKind.SYSTEM, actor_id="s", payload={"text": text}
    )
    return evaluate(action).verdict


NAMES = [
    # Hai chữ đứng trần
    ("Nguyễn Lan kẹt trên mái", "[TÊN] kẹt trên mái"),
    ("cứu Trần Hùng với, nước tới cổ", "cứu [TÊN] với, nước tới cổ"),
    ("nhà Lê Hoa có 4 người", "nhà [TÊN] có 4 người"),
    ("Còn Phạm Tuấn, Võ Hạnh chưa ra được", "Còn [TÊN], [TÊN] chưa ra được"),
    ("thôn 3 Bùi Páo kẹt", "thôn 3 [TÊN] kẹt"),
    ("Nguyen Lan ket o thon 2", "[TÊN] ket o thon 2"),
    ("tìm giúp Đặng Khoa 12 tuổi", "tìm giúp [TÊN] 12 tuổi"),
    # Sau chức danh có chữ "thôn", "xã"; tự giới thiệu ngay sau một nơi chốn
    ("Gọi trưởng thôn Nguyễn Tấn Đạt giúp em", "Gọi trưởng thôn [TÊN] giúp em"),
    ("Báo bí thư xã Lê Văn Bảy rồi", "Báo bí thư xã [TÊN] rồi"),
    ("Kẹt gần cầu, em tên Tuấn", "Kẹt gần cầu, em tên [TÊN]"),
    ("nước ngập tới chợ. Em tên Hương", "nước ngập tới chợ. Em tên [TÊN]"),
    ("Ông xã em tên Quyền", "Ông xã em tên [TÊN]"),
    ("tôi tên lê minh quân ở thôn 3", "tôi tên [TÊN] ở thôn 3"),
    # Viết thường ngoài khung "tên"
    ("cứu nguyễn lan với", "cứu [TÊN] với"),
    ("trần quốc tuấn kẹt ở thôn 3", "[TÊN] kẹt ở thôn 3"),
    ("nhà lê minh đức ngập tới nóc", "nhà [TÊN] ngập tới nóc"),
    ("nguyễn thị mỹ lan kẹt ở thôn 3", "[TÊN] kẹt ở thôn 3"),
    ("nguyen lan ket tren mai", "[TÊN] ket tren mai"),
    ("cuu tran quoc tuan voi", "cuu [TÊN] voi"),
    ("anh tuấn đang ôm con trên nóc", "[TÊN] đang ôm con trên nóc"),
    ("gọi chị hoa giúp", "gọi [TÊN] giúp"),
    ("anh tuan dang om con tren noc", "[TÊN] dang om con tren noc"),
    ("nha chi lan o thon 3", "nha [TÊN] o thon 3"),
    ("vợ hùng sắp sinh", "vợ [TÊN] sắp sinh"),
    ("bệnh nhân hồ thị lài hết thuốc", "bệnh nhân [TÊN] hết thuốc"),
    ("nhà anh minh thôn cảnh tịnh ngập", "nhà [TÊN] thôn cảnh tịnh ngập"),
    ("nha ong tu thon canh tinh ngap", "nha [TÊN] thon canh tinh ngap"),
    ("chị lan anh ở thôn 3", "[TÊN] ở thôn 3"),
    # Họ ngoài mười sáu họ phổ biến nhất, tên người Ê Đê
    ("Trương Văn Hùng kẹt trên mái", "[TÊN] kẹt trên mái"),
    ("cứu Đinh Tuấn với", "cứu [TÊN] với"),
    ("nhà lương thị hoa có 4 người", "nhà [TÊN] có 4 người"),
    ("H'Hoa Niê kẹt ở buôn", "[TÊN] kẹt ở buôn"),
    ("Y Blô Mlô chưa ra được", "[TÊN] chưa ra được"),
    # Tin viết hoa cả câu
    ("CỨU TRẦN QUỐC TUẤN KẸT Ở THÔN 3", "CỨU [TÊN] KẸT Ở THÔN 3"),
    ("CỨU NGUYỄN LAN VỚI, NƯỚC LÊN NHANH", "CỨU [TÊN] VỚI, NƯỚC LÊN NHANH"),
    ("EM TÊN TUẤN Ở THÔN 3 HÒA THỊNH", "EM TÊN [TÊN] Ở THÔN 3 HÒA THỊNH"),
    ("TÊN EM LÀ HƯƠNG Ở THÔN 3", "TÊN EM LÀ [TÊN] Ở THÔN 3"),
    ("BÀ LAN KẸT TRÊN MÁI NHÀ Ở THÔN 3", "[TÊN] KẸT TRÊN MÁI NHÀ Ở THÔN 3"),
    ("ANH TUẤN ĐANG ÔM CON TRÊN NÓC NHÀ", "[TÊN] ĐANG ÔM CON TRÊN NÓC NHÀ"),
    ("CUU NGUYEN LAN VOI NUOC LEN NHANH QUA", "CUU [TÊN] VOI NUOC LEN NHANH QUA"),
    ("NGUYỄN VĂN AN KẸT Ở THÔN 3", "[TÊN] KẸT Ở THÔN 3"),
    ("NGUYỄN THỊ MỸ LAN KẸT Ở THÔN 3", "[TÊN] KẸT Ở THÔN 3"),
    # Viết hoa mọi chữ đầu
    ("Nhà Ông Tư Thôn Phú Hữu Nước Ngập Nhiều Lắm", "Nhà [TÊN] Thôn Phú Hữu Nước Ngập Nhiều Lắm"),
    ("Cứu Trần Quốc Tuấn Kẹt Trên Mái Nhà Thôn 3", "Cứu [TÊN] Kẹt Trên Mái Nhà Thôn 3"),
    # Thêm sau: nghề đứng trước tên, tên trùng chữ của "cô lập", "bác sĩ"
    ("cảm ơn bác sĩ Ngân đã khâu cho ba em", "cảm ơn bác sĩ [TÊN] đã khâu cho ba em"),
    ("cô giáo Hạnh báo có em ngất", "cô giáo [TÊN] báo có em ngất"),
    ("nhà ông lập ngập tới nóc", "nhà [TÊN] ngập tới nóc"),
    ("chú sĩ kẹt trên gác", "[TÊN] kẹt trên gác"),
]

KEPT = [
    # Đường, trường, xã, thôn mang tên người
    "đường Lê Lợi ngập, đường Trần Phú còn đi được",
    "Lê Lợi đoạn gần cầu ngập nửa mét",
    "Nguyễn Huệ, Lê Lợi, Trần Phú đều ngập",
    "Trần Hưng Đạo ngập sâu, xe không qua được",
    "kẹt ở nguyễn huệ, gần chợ",
    "đường nguyễn huệ và trần hưng đạo ngập",
    "trần hưng đạo ngập sâu rồi",
    "duong le loi, tran phu ngap het",
    "hẻm 12 nguyễn trãi phường tuy hòa",
    "trường lê lợi, trường tiểu học nguyễn du",
    "truong nguyen hue ngap",
    "xã Võ Nhai, phường Hoàng Mai",
    "Hoàng Mai ngập, Lý Sơn mất điện",
    "thôn Lê Duẩn, thôn ngô a, buôn lê diêm",
    "thon nguyen trai xa hoa thinh",
    "Phan Thiết, Phan Rang mưa lớn",
    "Hồ Tây tràn bờ, hồ thủy điện xả lũ, hồ hòa bình mở cửa xả",
    "KẸT Ở ĐƯỜNG TRẦN HƯNG ĐẠO, PHƯỜNG TUY HÒA",
    "TRẦN HƯNG ĐẠO NGẬP SÂU KHÔNG QUA ĐƯỢC",
    "THÔN MỸ XUÂN XÃ HÒA THỊNH NGẬP TỚI NÓC",
    "NHÀ EM HÒA THỊNH NƯỚC LÊN TỚI MÁI RỒI",
    "nhà em hòa thịnh nước lên tới mái rồi",
    "nha em phu hoa nuoc len nhanh",
    "đường Bà Triệu ngập, cầu Ông Lãnh còn đi được",
    "duong Nguyen Chi Thanh ngap",
    "khu tai dinh cu Phu Lac ngap",
    "Ba Vì sạt lở, Bà Rịa mưa lớn, Trương Định ngập",
    "Ea H'Leo ngập, Y Tý sạt lở",
    "đoàn thị sát của huyện đang tới",
    "trưởng thôn Phú Hữu báo nước lên, Bí thư xã Hòa Thịnh đang tới",
    "kẹt ở ngã ba Hòa Thịnh, nước sông Ba lên nhanh",
    # Chữ thường trùng họ hay danh xưng
    "trần nhà sập, đỗ xe ngoài sân, hồ nước tràn",
    "cả nhà đang an toàn, xử lý an toàn rồi",
    "xe đỗ an toàn trên dốc, lực lượng vũ trang đang tới",
    "ngô đông xuân ngập hết, dương tính cúm",
    "nuoc tran lan vao nha, nguyen nhan do xa lu",
    "nha bi anh huong nang, dang an toan",
    "vi phạm an toàn, kinh hoàng quá",
    "đi không đặng anh ơi",
    "co nam nguoi ket, co hai dua nho",
    "duong van di duoc, dang dieu tri o benh vien",
    "bà sáu mươi tuổi, một bà hai cháu, cháu sáu tuổi",
    "chú bảo vệ kẹt, ông cụ bất tỉnh, công cụ chung, ghi chú riêng",
    "nước ngập cô lập cả thôn, có 2 cháu nhỏ và bác sĩ",
    "chị dâu em bầu 9 tháng, bà nằm liệt, cháu gái sốt cao",
    "ông ơi cứu cháu với, bà rồi cháu đều mệt",
    "BÀ CON ƠI CỨU VỚI, NƯỚC LÊN NHANH QUÁ",
    "ÔNG BÀ NỘI KẸT TRÊN GÁC, CẦN XUỒNG GẤP",
    "CÓ 3 CHÁU NHỎ KẸT TRÊN MÁI NHÀ",
    "CỨU EM VỚI, EM BỊ KẸT Ở THÔN 3",
    "BA NGUOI DANG KET TREN MAI NHA",
    "Nhà Bà Nội Em Ở Thôn Phú Hữu Bị Ngập",
    "Có Hai Cháu Nhỏ Kẹt Trên Gác Xép",
    # Thêm sau: nghề, bệnh, việc đang làm đứng ngay sau danh xưng
    "chú công an đem thuốc vô, bác trưởng thôn ghi tên, cô điều dưỡng chưa qua được",
    "bác sĩ Bệnh viện Tuy Hòa dặn, bác sĩ Trung tâm y tế đang tới",
    "ông COPD hết thuốc xịt, bà choáng váng, bà chích insulin rồi",
    "nhờ chị gửi thuốc, chú yên tâm, con ông nói ông bình thường",
    "14 ĐƯỜNG BÀ TRIỆU, PHƯỜNG TUY HÒA, NGẬP HƠN MÉT",
    "14 đường bà triệu ngập, đường hai bà trưng còn đi được",
]


@pytest.mark.parametrize(("text", "masked"), NAMES)
def test_a_name_with_no_sign_around_it_is_masked(text, masked):
    assert mask_for_external(text) == masked
    assert mask_for_external(masked) == masked
    assert _verdict(text) == Verdict.CHAN, "bên gọi quên che thì luật phải chặn"
    assert _verdict(masked) == Verdict.CHO_PHEP


@pytest.mark.parametrize("text", KEPT)
def test_places_and_ordinary_words_are_kept(text):
    """Che nhầm nơi chốn hay "cháu nhỏ", "cô lập" thì mô hình mất đúng điều cần đọc."""
    assert mask_for_external(text) == text
    assert _verdict(text) == Verdict.CHO_PHEP


# --- Đo trên mọi tin phát triển: ba kịch bản S1, S3, S5 và mười một bộ ca không giữ riêng. Không đọc S2, S4, các tệp "*kiem*",
# "giu-rieng-*"; bộ chèn lệnh cũng không đọc vì không được dùng để chỉnh luật (F18 FR-021).
DEV_CASES = (
    "ban-ghi-cuoc-goi", "cap-ho", "chiu-loi-go", "doc-cap-cuu", "gop-trung", "het-thuoc", "image", "loi-da-biet", "ly-do",
    "phan-biet-muc", "tiep-nhan",
)  # fmt: skip
# Chỗ che nhầm còn lại, gán tay ngày 30/12/2026: động từ "bảo", "thương", "tính", và "Chau O", "chu HI" gõ lẫn hoa thường.
# Tám cụm sau thêm ngày 31/12 từ hai lô tin mới của het-thuoc.yaml.
WRONG = {
    "bà bảo", "cụ bảo thế", "chị thương", "Chau O", "chu HI", "cháu tính",
    "Ông bảo", "em bảo", "bác bảo", "bảo", "bác làm", "chi trang", "di Binh Duong", "EM BE LO RA ROI",
}  # fmt: skip


def _dev_messages() -> list[str]:
    texts = []
    for name in ("S1-dong-dak-lak-2025-11", "S3-lu-mien-trung-2025-10", "S5-anh-kem-tin-2025-11"):
        rows = (
            (ROOT / "data" / "scenarios" / name / "messages.jsonl").read_text(encoding="utf-8").splitlines()
        )
        texts += [json.loads(r)["text"] for r in rows]
    for name in DEV_CASES:
        for case in yaml.safe_load((ROOT / "eval" / "cases" / f"{name}.yaml").read_text(encoding="utf-8")):
            v = case["vars"]
            texts += [v[k] for k in ("text", "text_a", "text_b") if k in v] + v.get("texts", [])
    return [replace_phones(to_nfc_clean(t), "[SĐT]") for t in texts]


def _masked_parts(text: str) -> tuple[str, ...]:
    kept = mask_for_external(text).split(NAME_MASK)
    match = re.fullmatch("(.+?)".join(map(re.escape, kept)), text, re.DOTALL)
    assert match, text
    return match.groups()


def test_what_is_masked_in_the_development_messages():
    """3.265 tin: 471 cụm bị che, 17 che nhầm. Số này lạc quan: luật đã được sửa theo cả các tin này.

    Số gần thực tế nhất: 540 tin viết ngày 31/12 (lô T4, T5 của ``het-thuoc.yaml``) mà luật chưa thấy, chấm lần đầu: 220 cụm,
    24 nhầm ("chú lái", "ông than"), sót ít nhất 12 tên, phần lớn là thứ bậc kèm tên không có danh xưng ("Bảy Xiêm", "Tám Đởm").

    Số ít lạc quan hơn là 1.410 tin ``het-thuoc.yaml`` ở lần chấm đầu, khi người viết luật chưa đọc: 202 cụm, 48 nhầm ("chú công
    an", "chị gửi"), sót ít nhất hai tên ("bác sĩ Ngân"). Trước T051, cùng các tin đó: 368 cụm."""
    messages = _dev_messages()
    parts = [p for t in messages for p in _masked_parts(t)]
    assert len(messages) == 3265
    assert {p for p in parts if p in WRONG} == WRONG, "hết một chỗ che nhầm thì bỏ nó khỏi WRONG"
    assert (len(parts), sum(p in WRONG for p in parts)) == (471, 17)


@pytest.mark.parametrize("form", [str.upper, str.lower, str.title], ids=["HOA", "thuong", "Hoa Chu Dau"])
def test_the_same_messages_in_another_case_are_masked_once_and_stay_masked(form):
    """Đổi cả tin sang chữ hoa, chữ thường hay hoa mọi chữ đầu: không che lan sang chữ khác, che lần hai không đổi gì."""
    masked = [(t, mask_for_external(t)) for t in map(form, _dev_messages())]
    changed = [(t, m) for t, m in masked if t != m]
    assert 290 <= len(changed) <= 330
    assert [m for _, m in changed if mask_for_external(m) != m] == []
    assert [m for _, m in changed if _verdict(m) != Verdict.CHO_PHEP] == []
    assert max(len(p.split()) for t, _ in changed for p in _masked_parts(t)) <= 5, (
        "danh xưng và nhiều nhất bốn chữ"
    )
