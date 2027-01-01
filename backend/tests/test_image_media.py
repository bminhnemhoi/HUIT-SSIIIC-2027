"""F21 T009: kho ảnh (``MediaStore``). Xóa EXIF và ICC trước mọi bước AI, GPS vào kho dữ liệu cá nhân, giữ giờ chụp.

research.md R-04 (định dạng, cỡ, số ảnh) và R-06 (EXIF, GPS, thời điểm chụp). Ảnh dựng bằng Pillow ngay trong kiểm thử:
không có ảnh thật nào của người dân.
"""

from __future__ import annotations

import base64
import io
from datetime import datetime, timedelta, timezone

import pytest
from PIL import Image

from cuunan.nlp.normalize import PiiVault
from cuunan.store.media import MediaStore

VN = timezone(timedelta(hours=7))
RECEIVED = datetime(2025, 11, 20, 7, 0, tzinfo=VN)
FAKE_ICC = b"ho so mau gia".ljust(128, b"\0")


def _jpeg(
    *, gps: bool = True, taken: str | None = "2025:11:20 06:30:00", orientation: int | None = 6, size=(40, 20)
):
    img = Image.new("RGB", size, (30, 90, 160))
    img.putpixel((0, 0), (255, 0, 0))  # góc trên trái đỏ: kiểm được hướng xoay
    exif = Image.Exif()
    if orientation is not None:
        exif[0x0112] = orientation
    if taken is not None:
        exif.get_ifd(0x8769)[0x9003] = taken  # DateTimeOriginal
    if gps:
        g = exif.get_ifd(0x8825)
        g[1], g[2] = "N", (12.0, 53.0, 24.0)  # 12,89 độ Bắc
        g[3], g[4] = "E", (109.0, 15.0, 0.0)  # 109,25 độ Đông
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif.tobytes(), icc_profile=FAKE_ICC, quality=90)
    return buf.getvalue()


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(buf, "PNG", icc_profile=FAKE_ICC)
    return buf.getvalue()


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


@pytest.fixture
def vault() -> PiiVault:
    return PiiVault(salt=b"muoi-kiem-thu")


@pytest.fixture
def store(tmp_path, vault) -> MediaStore:
    return MediaStore(tmp_path / "media", vault)


def _put(store: MediaStore, data: bytes, mime: str = "image/jpeg", position: int = 0):
    return store.put(_b64(data), mime, msg_id="msg-1", position=position, received_at=RECEIVED)


def test_gps_metadata_moved_to_vault_as_suggestion(store, vault):
    img = _put(store, _jpeg())
    assert img.geo_ref is not None
    assert img.geo_ref.startswith("pii://geo/")
    lat, lon = vault.reveal_geo(img.geo_ref)
    assert lat == pytest.approx(12.89, abs=1e-4)
    assert lon == pytest.approx(109.25, abs=1e-4)
    assert "12.89" not in repr(img)
    assert "109.25" not in repr(img)

    with Image.open(store.path_of(img)) as saved:
        assert len(saved.getexif()) == 0  # không còn EXIF nào, kể cả GPS
        assert "icc_profile" not in saved.info
        assert "exif" not in saved.info
        assert saved.size == (20, 40)  # thẻ xoay 6 đã được áp trước khi xóa
    assert img.exif_stripped is True
    assert (img.width, img.height) == (20, 40)


def test_capture_time_kept_as_vietnam_time(store):
    img = _put(store, _jpeg())
    assert img.captured_at == datetime(2025, 11, 20, 6, 30, tzinfo=VN)
    assert img.captured_at_invalid is False


def test_capture_time_after_receipt_is_invalid(store):
    img = _put(store, _jpeg(taken="2025:11:20 07:30:00"))  # chụp sau lúc nhận 30 phút: đồng hồ máy sai
    assert img.captured_at is None
    assert img.captured_at_invalid is True


def test_corrupt_image_kept_and_flagged(store):
    data = b"\xff\xd8\xff\xe0 day khong phai anh"
    img = _put(store, data)
    assert img.mime == "khac"
    assert img.problem == "dinh_dang_khong_doc_duoc"
    assert img.describable is False
    assert (img.width, img.height, img.geo_ref, img.captured_at) == (None, None, None, None)
    assert img.exif_stripped is False
    assert store.path_of(img).read_bytes() == data  # vẫn giữ làm tệp đính kèm (FR-001)
    assert img.size_bytes == len(data)


def test_oversized_image_not_described(tmp_path, vault):
    small = MediaStore(tmp_path / "media", vault, max_bytes=500)
    img = _put(small, _jpeg(size=(200, 200)))
    assert img.size_bytes > 500
    assert img.problem == "anh_vuot_co"
    assert img.describable is False
    assert img.exif_stripped is True  # vẫn được xóa EXIF và lưu
    with Image.open(small.path_of(img)) as saved:
        assert len(saved.getexif()) == 0


def test_only_the_first_images_are_described(store):
    imgs = [_put(store, _jpeg(size=(10 + i, 10)), position=i) for i in range(4)]
    assert [i.describable for i in imgs] == [True, True, True, False]  # mô tả 3 ảnh đầu [Mục tiêu]
    assert all(i.problem is None for i in imgs)


def test_declared_mime_does_not_decide_the_format(store):
    img = _put(store, _png(), mime="image/jpeg")  # khai sai: đọc theo nội dung tệp
    assert img.mime == "image/png"
    assert img.stored_ref.endswith(".png")
    with Image.open(store.path_of(img)) as saved:
        assert "icc_profile" not in saved.info


def test_same_file_stored_once_by_sha256(store):
    a = _put(store, _jpeg())
    b = _put(store, _jpeg(), position=1)
    assert a.sha256 == b.sha256
    assert a.stored_ref == b.stored_ref == f"{a.sha256}.jpg"
    assert b.duplicate is True
    assert a.duplicate is False
    assert a.image_id != b.image_id
    assert len(list(store.root.iterdir())) == 1


def test_stored_ref_is_a_plain_relative_name(store):
    img = _put(store, _jpeg())
    assert "://" not in img.stored_ref
    assert ".." not in img.stored_ref
    assert "/" not in img.stored_ref
    assert store.path_of(img).parent == store.root


def test_invalid_base64_is_kept_as_unreadable(store):
    img = store.put("khong-phai-base64!!", "image/jpeg", msg_id="m", position=0, received_at=RECEIVED)
    assert img.problem == "dinh_dang_khong_doc_duoc"
    assert img.describable is False


def test_image_without_metadata_has_no_geo_or_time(store):
    img = _put(store, _jpeg(gps=False, taken=None, orientation=None))
    assert (img.geo_ref, img.captured_at, img.captured_at_invalid) == (None, None, False)
    assert img.problem is None
    assert img.describable is True


def test_webp_is_rotated_and_stripped(store, vault):
    exif = Image.Exif()
    exif[0x0112] = 8
    g = exif.get_ifd(0x8825)
    g[1], g[2], g[3], g[4] = "N", (10.0, 0.0, 0.0), "E", (106.0, 30.0, 0.0)
    buf = io.BytesIO()
    Image.new("RGB", (12, 7), (1, 2, 3)).save(buf, "WEBP", exif=exif.tobytes(), icc_profile=FAKE_ICC)
    img = _put(store, buf.getvalue(), mime="image/webp")
    assert (img.mime, img.width, img.height) == ("image/webp", 7, 12)
    assert vault.reveal_geo(img.geo_ref or "") == pytest.approx((10.0, 106.5))
    with Image.open(store.path_of(img)) as saved:
        assert len(saved.getexif()) == 0
        assert "icc_profile" not in saved.info


def _with_broken_gps_tag(data: bytes) -> bytes:
    """Thẻ ``GPSLatitudeRef`` khai kiểu SHORT thay vì ASCII: máy ảnh hay ứng dụng sửa ảnh ghi lệch chuẩn là gặp."""
    good = b"\x00\x01\x00\x02\x00\x00\x00\x02N\x00"
    assert data.count(good) == 1
    return data.replace(good, b"\x00\x01\x00\x03\x00\x00\x00\x02N\x00")


def test_a_photo_with_a_malformed_exif_tag_is_still_readable(store):
    """Thẻ EXIF hỏng không được làm mất tin hay che ảnh: ảnh vẫn xoay đúng, vẫn xóa EXIF, chỉ bỏ dữ liệu của thẻ hỏng."""
    img = _put(store, _with_broken_gps_tag(_jpeg()))
    assert (img.mime, img.problem) == ("image/jpeg", None)
    assert (img.width, img.height) == (20, 40)  # đã xoay theo thẻ Orientation = 6
    with Image.open(store.path_of(img)) as kept:
        assert not kept.getexif()
        assert "icc_profile" not in kept.info


def test_a_phone_jpeg_with_an_extra_picture_inside_is_a_normal_photo(store):
    """iPhone ghi thêm một ảnh phụ vào tệp JPEG; Pillow gọi loại đó là MPO. Bàn trực phải xem được ảnh chính."""
    buf = io.BytesIO()
    first = Image.new("RGB", (40, 20), (200, 30, 30))
    first.save(buf, "MPO", save_all=True, append_images=[Image.new("RGB", (10, 5))])
    with Image.open(io.BytesIO(buf.getvalue())) as opened:
        assert opened.format == "MPO"
    img = _put(store, buf.getvalue())
    assert (img.mime, img.problem, img.width, img.height) == ("image/jpeg", None, 40, 20)
    with Image.open(store.path_of(img)) as kept:
        assert (kept.format, kept.getpixel((5, 5))[0] > 150) == ("JPEG", True)


@pytest.mark.parametrize("step", ["getexif", "transpose", "save"])
def test_no_image_content_can_raise_out_of_the_store(store, monkeypatch, step):
    """Bộ giải mã ném lỗi ở bước nào thì ảnh cũng chỉ thành tệp đính kèm, không thành lỗi 500 của tin cầu cứu."""

    def fail(*args, **kwargs):
        raise TypeError("lỗi lạ của thư viện ảnh")

    data = _jpeg()
    monkeypatch.setattr(Image.Image, step, fail)
    img = _put(store, data)
    assert img.mime in ("image/jpeg", "khac")
    assert store.path_of(img).exists()
