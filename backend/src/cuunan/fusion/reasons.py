"""Lý do gộp và lý do gắn cờ: câu cho người trực, và loại lý do cho nhật ký (F02 T049, F09 T048).

Câu lý do nêu thôn, mốc gần nhà, tuổi, số người ("cùng thon my xuan, 80"). Mấy giá trị đó ghép lại có thể nhận ra một hộ,
mà nhật ký quyết định chỉ ghi thêm, không xóa được. Vì vậy nhật ký chỉ nhận LOẠI lý do; câu đầy đủ nằm ở kho sự vụ, nơi
xóa được khi có yêu cầu. Không ghi mã băm của giá trị: tên thôn trong một xã chỉ vài chục, thử hết là đoán ra.
"""

from __future__ import annotations

from collections.abc import Iterable
from enum import StrEnum


class ReasonCode(StrEnum):
    """Loại lý do. Nhãn tiếng Việt: ``MERGE_REASON_VI`` ở ``web/src/lib/vocab.ts``."""

    # Bằng chứng cùng một hộ
    CUNG_SO_LIEN_LAC = "cung_so_lien_lac"
    GAN_NHAU = "gan_nhau"
    CUNG_XA = "cung_xa"
    CUNG_THON = "cung_thon"
    CUNG_SO_NHA = "cung_so_nha"
    CUNG_HEM = "cung_hem"
    CUNG_MOC = "cung_moc"
    CUNG_NGUOI_DUOC_NEU = "cung_nguoi_duoc_neu"
    CUNG_TUOI = "cung_tuoi"
    CUNG_QUAN_HE = "cung_quan_he"
    CUNG_SO_NGUOI = "cung_so_nguoi"
    CUNG_NHOM_DE_TON_THUONG = "cung_nhom_de_ton_thuong"
    CUNG_HO_TRONG_SO = "cung_ho_trong_so"
    VAN_BAN_GIONG = "van_ban_giong"
    GIONG_NGHIA = "giong_nghia"
    # Vì sao gộp hay gắn cờ một tin cùng số liên lạc
    TIN_CAP_NHAT = "tin_cap_nhat"
    BO_SUNG_VI_TRI = "bo_sung_vi_tri"
    SUA_VI_TRI = "sua_vi_tri"
    BAO_TIEP = "bao_tiep"
    BAO_AN_TOAN = "bao_an_toan"
    NHIEU_SU_VU_CUNG_SO = "nhieu_su_vu_cung_so"
    THIEU_BANG_CHUNG = "thieu_bang_chung"
    # Điều làm hai bên khác nhau
    XA_NHAU = "xa_nhau"
    KHAC_XA = "khac_xa"
    KHAC_THON = "khac_thon"
    KHAC_SO_NHA = "khac_so_nha"
    KHAC_DUONG = "khac_duong"
    KHAC_NGUOI_DUOC_NEU = "khac_nguoi_duoc_neu"
    KHAC_TUOI = "khac_tuoi"
    KHAC_SO_NGUOI = "khac_so_nguoi"
    KHAC_PHAM_VI = "khac_pham_vi"
    NEU_HO_KHAC = "neu_ho_khac"
    TIN_TRUOC_DA_LAU = "tin_truoc_da_lau"
    # Ý kiến của mô hình phân xử, chỉ để người trực tham khảo (F09 Q2)
    MO_HINH_CUNG_HO = "mo_hinh_cung_ho"
    MO_HINH_KHAC_HO = "mo_hinh_khac_ho"
    MO_HINH_KHONG_CHAC = "mo_hinh_khong_chac"
    MO_HINH_LOI = "mo_hinh_loi"
    # Câu thường, không phải ``Reason``: lỗi lập trình, nhưng câu đó vẫn không được lọt vào nhật ký
    KHAC = "khac"


class Reason(str):
    """Câu lý do kèm loại của nó (ít nhất một loại). Vẫn là ``str`` nên nơi chỉ cần hiện câu không phải biết tới loại."""

    codes: tuple[ReasonCode, ...]

    def __new__(cls, text: str, code: ReasonCode, *more: ReasonCode) -> Reason:
        self = super().__new__(cls, text)
        self.codes = (code, *more)
        return self


def ledger_codes(reasons: Iterable[str]) -> list[str]:
    """Các loại lý do để ghi nhật ký: không trùng, giữ thứ tự, không bao giờ có câu lý do."""
    found = (c for r in reasons for c in (r.codes if isinstance(r, Reason) else (ReasonCode.KHAC,)))
    return [c.value for c in dict.fromkeys(found)]
