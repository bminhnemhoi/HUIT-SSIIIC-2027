"""Dấu vân tay ảnh 64 bit để tìm ảnh đăng lại (F21 T012; research.md R-05).

Cách tính (pHash cổ điển):

1. Ảnh xám 32×32 qua Pillow (lọc LANCZOS).
2. DCT-II hai chiều bằng Python thuần, chỉ tính khối 8×8 tần số thấp.
3. So từng hệ số với trung vị của 64 hệ số (bỏ hệ số DC khi tính trung vị): lớn hơn thì bit 1.

Không dùng thư viện tính toán ngoài Pillow để giữ phụ thuộc gọn. Dấu vân tay là số nguyên không dấu 0 … 2⁶⁴−1; khoảng cách là số bit khác nhau
(Hamming). Đây là gợi ý cho người xem, không phải kết luận: hai ảnh gần nhau chỉ sinh cờ "có thể là ảnh đăng lại".

pHash cổ điển chịu được nén lại, đổi cỡ và chèn chữ, nhưng không chịu được cắt viền (cắt 10% mỗi cạnh cho khoảng cách
khoảng 20 trên ảnh thử). Vì thế mỗi ảnh có thêm hai dấu vân tay phụ của phần giữa ảnh (90% và 80% mỗi chiều), và
``match_distance`` lấy khoảng cách nhỏ nhất giữa dấu chính của ảnh này với mọi dấu của ảnh kia. Dấu chính là thứ lưu
vào ``ImageAttachment.fingerprint`` và cột ``media.phash``; dấu phụ tính lại được từ tệp. Ảnh chụp màn hình một bài đăng
có thêm dấu của vùng ảnh nằm giữa các dải nền trơn (``_photo_area``). Giới hạn đã biết: cắt lệch một bên (ví dụ chỉ cắt
10% bên trái) vẫn có thể vượt ngưỡng.
"""

from __future__ import annotations

import io
import math
from collections.abc import Mapping, Sequence
from statistics import pstdev

from PIL import Image, ImageOps

SIZE = 32
LOW = 8
CENTER_SCALES = (0.9, 0.8)
PLAIN_SHARE = 0.55  # [Mục tiêu] hàng có từng này điểm ảnh trùng màu nền là hàng của giao diện (chữ, nút), không phải ảnh
PLAIN_TOLERANCE = 6  # mức xám
# [Mục tiêu] mép khung thẳng và sắc: qua mép, từng này điểm ảnh của hàng cùng lúc thôi là màu nền. Đo trên ảnh dựng:
# 256/256 ảnh chụp màn hình đạt; 0/576 ảnh soi đèn pin, cháy sáng, thiếu sáng đạt (cao nhất 0,32).
FRAME_EDGE = 0.5
# So lại từng ô khi cần biết hai tệp có phải cùng một bức (đếm nguồn): dấu vân tay chỉ giữ bố cục thô, nên hai cảnh khác
# nhau cùng "trời trên, nước dưới" cũng gần nhau. [Mục tiêu] đo trên ảnh dựng: bản sao qua ứng dụng nhắn tin lệch không
# quá 2,3 mức xám ở ô lệch nhất, hai cảnh khác nhau lệch từ 32.
SIGNATURE_SIZE = 64
BLOCK = 4
MAX_BLOCK_DIFF = 12.0
# Ảnh quá trơn (đêm tối, mặt nước đục) thì phép so nào cũng không nói được gì
MIN_DETAIL_STDDEV = 16.0
_COS = [[math.cos((2 * x + 1) * u * math.pi / (2 * SIZE)) for x in range(SIZE)] for u in range(LOW)]


def fingerprint(data: bytes | Image.Image) -> int:
    """Dấu vân tay 64 bit của một ảnh (byte của tệp ảnh hoặc ảnh Pillow đã mở)."""
    return _phash(_open(data))


def fingerprints(data: bytes | Image.Image) -> tuple[int, ...]:
    """Dấu chính, rồi dấu của phần giữa ảnh theo ``CENTER_SCALES``."""
    img = _open(data)
    w, h = img.size
    out = [_phash(img)]
    for scale in CENTER_SCALES:
        dx, dy = round(w * (1 - scale) / 2), round(h * (1 - scale) / 2)
        out.append(_phash(img.crop((dx, dy, w - dx, h - dy))))
    if (area := _photo_area(img)) is not None:
        out.append(_phash(img.crop(area)))
    return tuple(out)


def _photo_area(gray: Image.Image) -> tuple[int, int, int, int] | None:
    """Dải hàng liền nhau dài nhất không phải nền trơn; ``None`` khi ảnh không nằm trong khung nào.

    Màu nền lấy ở hàng trên cùng và dưới cùng: ảnh chụp bình thường hiếm khi có cả hai hàng đó trơn và cùng một màu."""
    w, h = gray.size
    px = gray.tobytes()
    page = px[0]

    def plain(y: int) -> bool:
        row = px[y * w : (y + 1) * w]
        return sum(abs(v - page) <= PLAIN_TOLERANCE for v in row) >= PLAIN_SHARE * w

    flags = [plain(y) for y in range(h)]
    if not (flags[0] and flags[-1]):
        return None
    best = start = end = 0
    for y, is_plain in enumerate([*flags, True]):
        if not is_plain:
            continue
        if y - start > best:
            best, end = y - start, y
        start = y + 1
    return (0, end - best, w, end) if h * 0.2 <= best else None


def in_plain_frame(data: bytes | Image.Image) -> bool:
    """Ảnh nằm trong một khung nền trơn: ảnh chụp màn hình bài đăng, ảnh thêm viền.

    ``_photo_area`` một mình không đủ để nói vậy: ảnh đêm soi đèn pin và ảnh cháy sáng cũng có mép trên, mép dưới trơn.
    Ở hai loại đó màu nền loang dần vào hình; khung thật thì cả hàng đổi màu cùng lúc, ở cả hai mép."""
    gray = _open(data)
    if (area := _photo_area(gray)) is None:
        return False
    w, h = gray.size
    px = gray.tobytes()
    page = px[0]
    _, top, _, bottom = area

    def share(y: int) -> float:
        return sum(abs(v - page) <= PLAIN_TOLERANCE for v in px[y * w : (y + 1) * w]) / w

    # Lùi hai hàng mỗi bên vì nén JPEG và thu nhỏ làm nhòe đúng hàng ở mép
    above = share(max(top - 2, 0)) - share(top + 2)
    below = share(min(bottom + 1, h - 1)) - share(bottom - 3)
    return min(above, below) >= FRAME_EDGE


def signature(data: bytes | Image.Image) -> bytes:
    """Ảnh xám thu nhỏ ``SIGNATURE_SIZE`` mỗi chiều, để so từng ô."""
    gray = _open(data).resize((SIGNATURE_SIZE, SIGNATURE_SIZE), Image.Resampling.LANCZOS)
    return gray.tobytes()


def same_content(a: bytes, b: bytes) -> bool:
    """Hai ảnh thu nhỏ có cùng nội dung không: cả hai đủ chi tiết và không ô nào lệch quá ``MAX_BLOCK_DIFF``."""
    if min(pstdev(a), pstdev(b)) < MIN_DETAIL_STDDEV:
        return False
    for top in range(0, SIGNATURE_SIZE, BLOCK):
        for left in range(0, SIGNATURE_SIZE, BLOCK):
            cells = [
                r * SIGNATURE_SIZE + c for r in range(top, top + BLOCK) for c in range(left, left + BLOCK)
            ]
            if sum(abs(a[i] - b[i]) for i in cells) > MAX_BLOCK_DIFF * len(cells):
                return False
    return True


def match_distance(a: Sequence[int], b: Sequence[int]) -> int:
    """Khoảng cách giữa hai ảnh theo bộ dấu của ``fingerprints``: dấu chính của bên này với mọi dấu của bên kia."""
    return min([hamming(a[0], y) for y in b] + [hamming(x, b[0]) for x in a])


def _open(data: bytes | Image.Image) -> Image.Image:
    img = data if isinstance(data, Image.Image) else Image.open(io.BytesIO(data))
    if img.format == "JPEG":
        img.draft("L", (SIZE * 8, SIZE * 8))  # giải mã JPEG ở cỡ nhỏ: dấu chỉ cần ảnh 32×32
    gray = ImageOps.exif_transpose(img).convert("L")
    shrink = min(gray.size) // (
        SIZE * 8
    )  # PNG, WebP không có bước trên: thu nhỏ để ``_photo_area`` không quét cả ảnh
    return gray.reduce(shrink) if shrink > 1 else gray


def _phash(gray_img: Image.Image) -> int:
    gray = gray_img.resize((SIZE, SIZE), Image.Resampling.LANCZOS)
    px = list(gray.tobytes())
    rows = [px[r * SIZE : (r + 1) * SIZE] for r in range(SIZE)]
    # DCT theo hàng: mỗi hàng chỉ giữ LOW hệ số đầu
    row_dct = [[sum(c * v for c, v in zip(_COS[u], row, strict=True)) for u in range(LOW)] for row in rows]
    # DCT theo cột trên LOW cột đó
    coeffs = [sum(_COS[v][y] * row_dct[y][u] for y in range(SIZE)) for v in range(LOW) for u in range(LOW)]
    ac = sorted(coeffs[1:])
    median = (ac[len(ac) // 2 - 1] + ac[len(ac) // 2]) / 2
    bits = 0
    for c in coeffs:
        bits = (bits << 1) | (1 if c > median else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def nearest(
    probe: Sequence[int], known: Mapping[str, Sequence[int]], *, max_distance: int
) -> tuple[str, int] | None:
    """Ảnh gần nhất trong ``known`` (mã ảnh → bộ dấu của ``fingerprints``) với khoảng cách ≤ ``max_distance``.

    Quét tuyến tính (T022): đủ nhanh cho vài nghìn ảnh của một đợt thiên tai. Cùng khoảng cách thì lấy mã nhỏ hơn
    để kết quả tất định.
    """
    best: tuple[str, int] | None = None
    for key in sorted(known):
        d = match_distance(probe, known[key])
        if d <= max_distance and (best is None or d < best[1]):
            best = (key, d)
    return best


def to_signed(value: int) -> int:
    """Đổi dấu vân tay không dấu sang ``bigint`` của Postgres (bù hai), như ghi chú ở ``infra/db/schema.sql``."""
    return value - (1 << 64) if value >= (1 << 63) else value


def from_signed(value: int) -> int:
    return value + (1 << 64) if value < 0 else value
