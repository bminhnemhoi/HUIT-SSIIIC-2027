"""Một số điện thoại báo nhà mình rồi báo nhà người thân, hàng xóm (F09 research R3): nhà thứ hai không được chìm vào sự vụ
của nhà thứ nhất như một tin cập nhật. Dữ liệu tổng hợp."""

import pytest

from cuunan.domain.enums import Channel
from cuunan.fusion.dedup import FlagKind

PHONE = "0900000371"
MINE = "Nhà em 4 người kẹt trên mái, nước lên nhanh, xã Hòa Thịnh"


def _two(center, first: str, second: str):
    center.ingest(first, Channel.SMS, phone=PHONE)
    r = center.ingest(second, Channel.SMS, phone=PHONE)
    return r, center.store.incidents[r.incident_id]


@pytest.mark.parametrize(
    "second",
    [
        "Nhà chị gái em cũng kẹt trên mái, xã Hòa Thịnh, có 2 người",
        "nha chi gai em cung ket tren mai, cuu voi",
        "Còn nhà bác em nữa, 3 người trên gác, xã Hòa Thịnh",
        "Nhà cô em gần đó cũng đang kẹt 5 người",
        "Bên nhà ngoại em cũng ngập tới mái, ông bà ở một mình",
        "Báo giúp nhà anh trai em, 3 người trên mái",
        "Nhà cậu em ở xã Hòa Thịnh có 2 người bị nước cuốn",
        "Nhà bạn em cũng kẹt trong xóm",
        "Nhà đối diện có 2 đứa nhỏ kẹt trên mái",
        "Bà con nhà sau lưng nhà em cũng kẹt, 2 cụ già",
        "Thêm 1 nhà nữa: 6 người kẹt trên mái, xã Hòa Thịnh",
    ],
)
def test_second_house_from_the_same_phone_gets_its_own_flagged_incident(center, second):
    r, inc = _two(center, MINE, second)
    assert not r.merged
    assert len(center.store.incidents) == 2
    assert [d.kind for d in inc.possible_duplicates] == [FlagKind.CUNG_SO_KHAC_HO]


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (MINE, "Nhà em còn 4 người, nước lên nữa"),
        (MINE, "Nhà có em bé 3 tháng nữa, cứu với"),
        (MINE, "Chị gái em xỉu rồi"),
        (MINE, "Nhà em 4 người, có cô em bị bầu 8 tháng"),
        (MINE, "Hàng xóm qua giúp mà không được, nhà em vẫn kẹt"),
        (MINE, "Nhà em đối diện trường học, vẫn kẹt"),
        (MINE, "Nhà đối diện trường học, vẫn kẹt trên mái"),
        (MINE, "Nhà vợ chồng em vẫn kẹt trên mái"),
        (MINE, "Nhà mẹ con em lạnh lắm rồi"),
        ("Nhờ cứu nhà dì em ở xã Hòa Thịnh, 3 người trên mái", "Nhà dì em nước lên nữa rồi, cứu với"),
        ("Nhà bà ngoại em kẹt 2 người, xã Hòa Thịnh", "nha ba ngoai em nuoc toi co roi"),
        ("Kẹt trên mái 4 người, xã Hòa Thịnh", "Nhà bác em vẫn kẹt, có ai tới chưa"),
        ("Bà ngoại em kẹt trên mái, xã Hòa Thịnh", "Nhà bà ngoại em nước lên nữa rồi"),
    ],
)
def test_update_about_the_same_house_still_joins(center, first, second):
    r, _ = _two(center, first, second)
    assert r.merged
    assert len(center.store.incidents) == 1


def test_own_house_after_a_relatives_house(center):
    r, _ = _two(
        center, "Nhà dì em 3 người trên mái, xã Hòa Thịnh", "Nhà em cũng kẹt nữa, 5 người, nước tới cổ"
    )
    assert not r.merged


def test_house_of_a_relative_reported_twice_joins_its_own_incident_or_is_flagged(center):
    """Nhà mình và nhà bác đã là hai sự vụ: tin thứ ba về nhà bác không bao giờ vào sự vụ của nhà mình."""
    a = center.ingest(MINE, Channel.SMS, phone=PHONE)
    b = center.ingest("Nhà bác em cũng kẹt, 3 người, xã Hòa Thịnh", Channel.SMS, phone=PHONE)
    c = center.ingest("Nhà bác em nước tới cổ rồi", Channel.SMS, phone=PHONE)
    assert a.incident_id != b.incident_id
    assert c.incident_id != a.incident_id


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (
            "Nhà em 4 người chạy qua nhà nội, nước ngập tới mái, xã Hòa Thịnh",
            "nhà nội cũng ngập rồi, đang leo mái",
        ),
        (
            "Nhà em 4 người sang nhà chị gái em rồi, nước tới mái, xã Hòa Thịnh",
            "nhà chị gái em cũng ngập luôn",
        ),
    ],
)
def test_the_house_the_family_fled_to_is_the_same_household(center, first, second):
    """Cả nhà đã sang nhà nội thì "nhà nội cũng ngập" là tin về chính những người đó, không phải hộ thứ hai."""
    a = center.ingest(first, Channel.SMS, phone=PHONE)
    b = center.ingest(second, Channel.SMS, phone=PHONE)
    assert b.incident_id == a.incident_id
