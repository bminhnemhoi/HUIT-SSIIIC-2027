"""Từ vựng miền nghiệp vụ. Giá trị là mã tiếng Việt không dấu để khớp dữ liệu và giao diện."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal


class Channel(StrEnum):
    ZALO = "zalo"
    SMS = "sms"
    WEB = "web"
    HOTLINE = "hotline"  # bản ghi/phiên âm cuộc gọi
    TELEGRAM = "telegram"
    REPLAY = "replay"  # trình phát lại thảm họa
    # Sự vụ do người trực mở từ rà soát hộ hoặc khảo sát ô im lặng (F38); không có người gửi nên không trả lời được.
    # Vai A duyệt ngày 22/12/2026 (F38 câu hỏi Q3).
    RA_SOAT = "ra_soat"


class SenderKind(StrEnum):
    NAN_NHAN = "nan_nhan"  # chính người gặp nạn
    NGUOI_THAN = "nguoi_than"  # báo hộ, thường ở xa
    TINH_NGUYEN = "tinh_nguyen"
    KHONG_RO = "khong_ro"


class Hazard(StrEnum):
    NUOC_DANG = "nuoc_dang"
    MAC_KET = "mac_ket"
    SAT_LO = "sat_lo"
    CAP_CUU_Y_TE = "cap_cuu_y_te"
    THIEU_NHU_YEU_PHAM = "thieu_nhu_yeu_pham"
    KHAC = "khac"


class Vulnerable(StrEnum):
    TRE_SO_SINH = "tre_so_sinh"
    TRE_EM = "tre_em"
    NGUOI_GIA = "nguoi_gia"
    THAI_PHU = "thai_phu"
    KHUYET_TAT = "khuyet_tat"
    BENH_NEN = "benh_nen"
    NAM_LIET = "nam_liet"


class WaterTrend(StrEnum):
    DANG_LEN = "dang_len"
    DUNG = "dung"
    DANG_RUT = "dang_rut"
    KHONG_RO = "khong_ro"


class LocationResolution(StrEnum):
    """Độ phân giải vị trí, từ chính xác nhất đến kém nhất."""

    TOA_DO = "toa_do"
    SO_NHA = "so_nha"
    THON_TO = "thon_to"
    XA = "xa"
    KHONG_RO = "khong_ro"


class Priority(StrEnum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    CHO_NGUOI_DUYET = "CHO_NGUOI_DUYET"


class IncidentState(StrEnum):
    """16 trạng thái của vòng đời sự vụ (đề án mục 4.6, báo cáo mục 5.5)."""

    RECEIVED = "RECEIVED"
    NORMALISED = "NORMALISED"
    NEED_INFO = "NEED_INFO"
    CLUSTERED = "CLUSTERED"
    UNCONFIRMED = "UNCONFIRMED"
    CONFIRMED = "CONFIRMED"
    TRIAGED = "TRIAGED"
    REVIEW = "REVIEW"
    PROPOSED = "PROPOSED"
    ASSIGNED = "ASSIGNED"
    EN_ROUTE = "EN_ROUTE"
    BLOCKED = "BLOCKED"
    ESCALATED = "ESCALATED"
    STALE = "STALE"
    REJECTED = "REJECTED"
    RESOLVED = "RESOLVED"


class EvidenceType(StrEnum):
    BAO_CAO_DOC_LAP = "bao_cao_doc_lap"  # nhiều nguồn độc lập báo cùng sự vụ
    VUNG_NGAP = "vung_ngap"  # điểm nằm trong đa giác ngập quan trắc/dự báo
    MUA = "mua"  # lượng mưa vượt ngưỡng
    GOI_LAI = "goi_lai"  # kết quả gọi lại xác nhận — duy nhất được đặt CONFIRMED (I2)
    NHAT_QUAN_NOI_TAI = "nhat_quan_noi_tai"  # địa chỉ giải được, thời điểm hợp lý
    ANH = "anh"
    DOI_HIEN_TRUONG = "doi_hien_truong"  # đội cứu hộ báo về
    MAU_THUAN = "mau_thuan"  # tin mới mâu thuẫn (ví dụ "đã được cứu")
    NGUOI_TAI_CHO = (
        "nguoi_tai_cho"  # F10 GĐ1: tổ trưởng, trưởng thôn xác nhận; nguồn trực tiếp, không phải gọi lại
    )
    HO_SO_HO = "ho_so_ho"  # F38: theo sổ hộ của xã, không phải người báo tin (F10, issue #210)


class CallbackResult(StrEnum):
    XAC_NHAN = "xac_nhan"  # liên lạc được, xác nhận còn nguy hiểm
    DA_AN_TOAN = "da_an_toan"
    CHUA_LIEN_LAC_DUOC = "chua_lien_lac_duoc"
    SAI_THONG_TIN = "sai_thong_tin"


class SourceExclusion(StrEnum):
    """Vì sao một tin không cộng nguồn (F10 data-model mục 7)."""

    CHIA_SE_LAI = "chia_se_lai"
    TRUNG_CHU = "trung_chu"
    TRUNG_ANH = "trung_anh"  # F21 AC-F21-09: cùng bức ảnh với một tin sớm hơn
    DONG_LOAT = "dong_loat"
    BAO_SAI = "bao_sai"


class SourceFlagKind(StrEnum):
    DONG_LOAT = "dong_loat"
    SO_TUNG_BAO_SAI = "so_tung_bao_sai"


class TeamMode(StrEnum):
    DUONG_BO = "duong_bo"
    CA_NO = "ca_no"
    DI_BO = "di_bo"


type TeamActionStatus = Literal["nhan", "da_toi", "da_an_toan", "khong_tiep_can"]


class TeamStatus(StrEnum):
    SAN_SANG = "san_sang"
    DANG_LAM_NHIEM_VU = "dang_lam_nhiem_vu"
    NGHI = "nghi"


class UnassignedReason(StrEnum):
    """Lý do một sự vụ trong hàng chờ điều động chưa có đội (F14, FR-004): mỗi sự vụ chưa có đội có đúng một lý do.

    Nhãn tiếng Việt cho giao diện ở ``cuunan.dispatch.solver.UNASSIGNED_REASON_VI``. GĐ1 thêm ``THIEU_KY_NANG``."""

    THIEU_DOI = "THIEU_DOI"  # có đội trong tầm với nhưng không còn đội rảnh (hoặc đội đã nhận P1 khác)
    NGOAI_DIA_BAN = "NGOAI_DIA_BAN"  # tọa độ ngoài vùng hoạt động (Location.in_area is False)
    # GĐ1 (AC-F14-14): có đội rảnh trong tầm với nhưng không đội nào có kỹ năng, phương tiện bảng kỹ năng đòi
    THIEU_KY_NANG = "THIEU_KY_NANG"
    NGOAI_TAM_VOI = "NGOAI_TAM_VOI"  # mọi căn cứ đội cách sự vụ quá ngưỡng tầm với (dispatch_max_km)
    # F23 (FR-007, AC-F23-07): có đội rảnh trong tầm với nhưng vùng ngập chặn mọi đường bộ và không ca nô nào rảnh
    KHONG_TOI_DUOC = "KHONG_TOI_DUOC"


class ActorKind(StrEnum):
    HUMAN = "human"
    SYSTEM = "system"  # mã tất định (supervisor, quy tắc, solver)
    MODEL = "model"  # đầu ra LLM (đã qua schema)


class Role(StrEnum):
    TRUC_XA = "truc_xa"  # cán bộ trực bàn xã
    CHI_HUY = "chi_huy"  # người có thẩm quyền phê duyệt điều động
    DOI_TRUONG = "doi_truong"
    QUAN_TRI = "quan_tri"


class ResultSource(StrEnum):
    """Nhãn trung thực trên giao diện (bất biến 7)."""

    LIVE = "live"
    CACHED = "cached"
    RULES = "rules"  # bộ trích xuất quy tắc, không dùng LLM


class Verdict(StrEnum):
    CHO_PHEP = "CHO_PHEP"
    HOI_NGUOI = "HOI_NGUOI"
    CHAN = "CHAN"


# ------------------------------------------------------------------ F28 T073: kênh phản ánh của chủ thể dữ liệu
class DataRequestKind(StrEnum):
    """Loại yêu cầu của người có dữ liệu bị xử lý (Luật 91/2025/QH15 Điều 4 khoản 1); người xử lý chọn khi phản hồi."""

    XEM = "xem"
    SUA = "sua"
    CUNG_CAP = "cung_cap"
    HAN_CHE = "han_che"
    PHAN_DOI = "phan_doi"
    XOA = "xoa"
    PHAN_ANH = "phan_anh"  # phản ánh, kiến nghị khác


class DataRequestState(StrEnum):
    MOI = "MOI"
    DA_PHAN_HOI = "DA_PHAN_HOI"
    DA_DONG = "DA_DONG"


class DataRequestOutcome(StrEnum):
    DA_THUC_HIEN = "da_thuc_hien"
    # Luật 91/2025/QH15 Điều 10 khoản 1, Điều 14 khoản 2: hạn chế, phản đối, xóa không áp dụng khi xử lý theo Điều 19
    KHONG_AP_DUNG_DIEU_19 = "khong_ap_dung_dieu_19"
    KHONG_THUC_HIEN = "khong_thuc_hien"
