"""Triage (tầng L1): quy tắc tất định + điểm đa tiêu chí. LLM KHÔNG xếp mức ưu tiên (bất biến 2).

Lý do thiết kế: LLM áp phân loại START chỉ đúng 63,9%, phân loại thừa 32,9% và dao động 25 điểm
theo cách viết prompt (báo cáo mục 5.2, [104]). Vì vậy:

* **Sàn P1** — quy tắc ``R_TINH_MANG_*`` đọc từ TRƯỜNG đã trích (không đọc văn bản tự do); chỉ
  cần một quy tắc kích hoạt là P1, bất kể điểm U hay độ tin cậy C.
* **Điểm khẩn cấp U** (0–100, trọng số minh họa, sẽ hiệu chỉnh cùng cán bộ xã):

      U = 100·(0,30·L + 0,20·V + 0,15·W + 0,15·R + 0,10·N + 0,10·I)

  L nguy hiểm tính mạng · V nhóm dễ tổn thương · W thời gian chờ · R nguy cơ xấu đi ·
  N số người (log) · I mức cô lập.
* **Từ chối tự quyết** — không có dấu hiệu tính mạng mà dữ liệu bất định → ``CHO_NGUOI_DUYET``;
  tin CHIA SẺ LẠI có dấu hiệu tính mạng cũng chờ người xác minh nguồn (video giả, tin cũ đăng lại).
* **Tin "đã an toàn"** — quy tắc tính mạng chỉ đọc các tin CHƯA báo an toàn. Sự vụ chỉ gồm tin
  đã an toàn → P3 theo dõi; có cả hai loại tin → giữ P1 nếu có (chỉ người hạ, bất biến I3),
  không thì chờ người duyệt. Tin vừa báo an toàn vừa báo nguy hiểm tính mạng (``partly_safe``) không bao giờ là tin
  chỉ-an-toàn: "hàng xóm đã an toàn, còn nhà tôi kẹt" là tin chưa an toàn; "bố vẫn kẹt, mẹ đã được cứu" vẫn là tin đã
  an toàn nhưng xét như có cả hai loại tin (chờ người gọi lại, không tự P3).
* **Lời kêu cứu** — tin chưa an toàn có lời kêu cứu ("cứu với", "SOS", "help") mà không luật tính mạng nào kích hoạt
  thì chờ người gọi lại (``R_KEU_CUU``), không bao giờ tự xếp P2/P3: thêm tên xã vào "cứu với" không được làm hạ mức.
* **Giá trị chỉ do mô hình** (F07 AC-F07-21) — mô hình nhỏ có thể bịa "trẻ sơ sinh" cho tin không nhắc trẻ con. Giá trị
  luật không thấy và tin không có từ nào làm căn cứ thì không được một mình dựng P1: luật tính mạng chỉ đứng được nhờ
  nó thì chờ người duyệt (``R_CHI_DO_MO_HINH``), không bao giờ tự P2/P3; điểm U cũng không tính nó (bất biến 2).
  Số người chỉ mô hình nói ra (F18 T062) cũng vậy khi không có luật tính mạng; đã là P1 thì mức và U giữ nguyên.
* **Công bằng** — công thức không dùng văn phong, dấu, kênh hay việc người báo là người thân.
* **Vùng ngập minh họa** — điểm nằm trong lớp ngập vẫn được coi là dấu hiệu ở trong vùng nước, kể cả khi lớp đó là
  dữ liệu tổng hợp của bản demo: sàn P1 thà xếp thừa còn hơn bỏ sót. Khi một luật tính mạng chỉ đứng được nhờ lớp
  minh họa, quyết định mang thêm mã ``R_VUNG_NGAP_MINH_HOA`` và lý do nói rõ cần gọi lại xác minh. Lớp ngập thật mà vị
  trí mới là gần đúng thì cũng vậy, với mã ``R_VUNG_NGAP_GAN_DUNG``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Mapping
from datetime import datetime

from cuunan import RULESET_VERSION
from cuunan.config import TRIAGE_THETA1_DEFAULT, TRIAGE_THETA2_DEFAULT
from cuunan.domain.enums import (
    EvidenceType,
    Hazard,
    LocationResolution,
    Priority,
    Vulnerable,
    WaterTrend,
)
from cuunan.domain.models import (
    APPROXIMATE_ZONE_RULE,
    ILLUSTRATIVE_FLOOD_VI,
    ILLUSTRATIVE_ZONE_RULE,
    OUT_OF_AREA_VI,
    CommuneRiskScore,
    ExtractedRequest,
    Incident,
    TriageDecision,
)
from cuunan.fusion.evidence import VN_TZ, W_CALLBACK, unreachable_after_confirmation
from cuunan.triage.commune_risk import worsening_with_risk
from cuunan.triage.conformal import CONFORMAL_RULE, ConformalThresholds, prediction_set

WEIGHTS = {"L": 0.30, "V": 0.20, "W": 0.15, "R": 0.15, "N": 0.10, "I": 0.10}
CRITERIA_VI = {
    "L": "nguy hiểm tính mạng",
    "V": "nhóm dễ tổn thương",
    "W": "thời gian chờ",
    "R": "nguy cơ xấu đi",
    "N": "số người",
    "I": "mức cô lập",
}
# Dưới ngưỡng này độ tin cậy C bị coi là thấp: ca không có luật tính mạng thì chờ người duyệt; ca P1 vẫn giữ P1
# và lý do yêu cầu xác minh song song (issue #13 mục 6.2). C không bao giờ dùng để loại hay hạ một ca P1.
LOW_CREDIBILITY = 0.25
HELP_CRY_RULE = "R_KEU_CUU"  # kêu cứu mà chưa nhận ra nguy hiểm cụ thể: người trực gọi lại
# U ≥ θ1 mà không có luật tính mạng: vùng "gần P1", người trực xem (F11, AC-F11-03). Không bắt đầu bằng R_TINH_MANG
# nên không bao giờ là căn cứ của P1.
HIGH_URGENCY_RULE = "R_U_VUOT_NGUONG"
# Luật tính mạng chỉ đứng được nhờ giá trị mô hình đọc ra mà tin không có căn cứ (F07 AC-F07-21).
MODEL_ONLY_RULE = "R_CHI_DO_MO_HINH"
SAFE_BUT_NEEDS_RULE = "R_AN_TOAN_CON_THIEU"
# Bị cắt đường ra nhưng còn gác, lầu để trú: ít nhất P2 (eval/HUONG-DAN-GAN-NHAN.md), dù U thấp vì tin nói rất ít
UPSTAIRS_RULE = "R_TRU_TREN_GAC"
# Hai trường hợp nữa mà U thấp nhưng hướng dẫn xếp P2: sắp sạt lở phía trên nhà dân; mất liên lạc với người ở vùng ngập
LANDSLIDE_SIGNS_RULE = "R_DAU_HIEU_SAT_LO"
CONTACT_LOST_RULE = "R_MAT_LIEN_LAC_CHO_NGAP"
# mcda-v7: người bệnh cần thuốc hay y tế; người khó tự đi cần được đưa đi; nhà bị nước cắt đường ra (extraction/needs.py)
CARE_RULE = "R_CAN_THUOC_Y_TE"
MOVING_RULE = "R_CAN_DUA_DI"
CUT_OFF_RULE = "R_BI_CAT_DUONG_RA"
# Từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong, tin cũ, tin đồn, diễn tập: không mở P1, người trực thấy vì sao
TOLD_AS_OVER_RULE = "R_KE_CHUYEN_DA_XONG"
# Tin về điểm tránh trú và thông báo chung (extraction/situation.py): không ai trong tin đang ở trong nước
SHELTER_RULE = "R_DIEM_TRANH_TRU"
NOTICE_RULE = "R_THONG_BAO_CHUNG"
WAIT_SATURATE_MIN = 360.0
# mcda-v3: thêm θ1 (nhánh U vượt ngưỡng) và θ2 lấy từ cấu hình thay cho hằng 40 (F11 T015).
# mcda-v4: giá trị chỉ do mô hình, không có căn cứ trong tin, không dựng được P1 và không vào điểm U (F07 T044).
# mcda-v5: người khó tự sơ tán đã an toàn mà còn thiếu thuốc men, đồ dùng thì P2, trước đây luôn P3.
# mcda-v6: người còn trú trên gác, lầu trong nhà ngập, dấu hiệu sắp sạt lở trên nhà dân, mất liên lạc với người ở vùng
# ngập thì ít nhất P2, trước đây P3 khi tin không nói thêm gì.
# mcda-v7: thêm ba sàn P2 (cần thuốc hay y tế, cần được đưa đi, bị cắt đường ra) và ghi mọi sàn đã kích hoạt; người đã an
# toàn mà cần thuốc hay y tế là P2 kể cả khi tin không nói họ thuộc nhóm nào (specs/011-triage-scoring/research.md R-12).
# mcda-v8: số người chỉ do mô hình nói ra thì sự vụ không có luật tính mạng chờ người duyệt (F18 T062).
# mcda-v9: mọi giá trị chỉ do mô hình đọc ra không có căn cứ ("trẻ sơ sinh", "nước đang lên"…) còn trên sự vụ không có
# luật tính mạng đều chờ người duyệt, không để nằm yên trên sự vụ P2/P3 (F18 T062, chủ F07).
# mcda-v10: vị trí gần đúng mà quanh đó có nước trên ảnh vệ tinh vẫn là dấu hiệu ở trong vùng nước, kèm mã nói rõ căn cứ ấy
# (F10 T035).
TRIAGE_MODEL_VERSION = "mcda-v10"

H, V = Hazard, Vulnerable

# (mã, điều kiện, diễn giải). Mỗi luật là một hàm thuần trên Incident.
LifeRule = tuple[str, Callable[[Incident], bool], str]


def _in_flood_zone(i: Incident) -> bool:
    return any(e.type == EvidenceType.VUNG_NGAP and e.active for e in i.evidence)  # bỏ bằng chứng đã bị thay


def _exposed(i: Incident) -> bool:
    """Đang ở trong nước: tin nói rõ, HOẶC vị trí nằm trong vùng ngập đã biết và nước chưa rút."""
    if H.NUOC_DANG in i.hazards or H.MAC_KET in i.hazards:
        return i.water_trend != WaterTrend.DANG_RUT or H.MAC_KET in i.hazards
    return _in_flood_zone(i) and i.water_trend != WaterTrend.DANG_RUT


def _contact_lost(i: Incident) -> bool:
    return any(r.contact_lost for r in i.requests)


_CANNOT_SELF_EVACUATE = {V.NGUOI_GIA, V.NAM_LIET, V.TRE_SO_SINH, V.THAI_PHU, V.KHUYET_TAT, V.BENH_NEN}

LIFE_RULES: tuple[LifeRule, ...] = (
    (
        "R_TINH_MANG_MAC_KET_NUOC_LEN",
        lambda i: (
            H.MAC_KET in i.hazards and H.NUOC_DANG in i.hazards and i.water_trend != WaterTrend.DANG_RUT
        ),
        "mắc kẹt trong khi nước chưa rút",
    ),
    (
        "R_TINH_MANG_TRE_SO_SINH_NUOC",
        lambda i: V.TRE_SO_SINH in i.vulnerable and _exposed(i),
        "có trẻ sơ sinh trong vùng nước",
    ),
    (
        "R_TINH_MANG_KHONG_TU_DI_CHUYEN",
        lambda i: bool({V.NAM_LIET, V.KHUYET_TAT} & set(i.vulnerable)) and _exposed(i),
        "người không tự di chuyển được trong vùng nước",
    ),
    ("R_TINH_MANG_CAP_CUU_Y_TE", lambda i: H.CAP_CUU_Y_TE in i.hazards, "cần cấp cứu y tế"),
    (
        "R_TINH_MANG_SAT_LO",
        lambda i: H.SAT_LO in i.hazards and (H.MAC_KET in i.hazards or bool(i.people_count)),
        "sạt lở/sập nhà có người ở hiện trường",
    ),
    (
        "R_TINH_MANG_NGUOI_GIA_NUOC_LEN",
        lambda i: (
            V.NGUOI_GIA in i.vulnerable and H.NUOC_DANG in i.hazards and i.water_trend == WaterTrend.DANG_LEN
        ),
        "người già khi nước đang lên",
    ),
    (
        "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP",
        lambda i: _contact_lost(i) and _exposed(i) and bool(_CANNOT_SELF_EVACUATE & set(i.vulnerable)),
        "mất liên lạc với người khó tự sơ tán trong vùng nước",
    ),
    (
        "R_TINH_MANG_NOI_THANG",
        lambda i: any(r.life_threat_stated for r in i.requests),
        "tin nói thẳng có người nguy hiểm tính mạng",
    ),
)
# Có nhắc nguy hiểm tính mạng mà chưa rõ có thật hay đang xảy ra không: người trực đọc, không bao giờ tự thành P3.
# Không bắt đầu bằng R_TINH_MANG: tiền tố đó là căn cứ của P1 ở nhiều nơi khác (state_machine, automation, POL-005)
LIFE_UNCLEAR_RULE = "R_NGUY_HIEM_CHUA_RO"
# Quy tắc nói P3, người đọc thứ hai (extraction/second_reader.py) nghi có người đang nguy: hai bên bất đồng thì người đọc.
SECOND_READER_RULE = "R_NGUOI_DOC_THU_HAI"


def _said(i: Incident, flag: str) -> bool:
    """Có tin CHƯA báo an toàn nào mang dấu hiệu ``flag`` không."""
    return any(getattr(r, flag) for r in i.requests if not r.says_already_safe)


def _water_not_falling(i: Incident) -> bool:
    return i.water_trend != WaterTrend.DANG_RUT


# Sàn P2: (mã, điều kiện, câu cho người trực). Chỉ xét khi không có luật tính mạng và hệ thống không từ chối; mỗi dấu hiệu là
# một trường đã trích. U thấp vì tin nói ít không được đưa các ca này xuống P3 (eval/HUONG-DAN-GAN-NHAN.md).
P2_FLOORS: tuple[LifeRule, ...] = (
    (
        CARE_RULE,
        lambda i: _said(i, "needs_care"),
        "Có người ốm, cần thuốc hoặc cần y tế: xếp ít nhất P2 để có người ghé trong vài giờ.",
    ),
    (
        MOVING_RULE,
        lambda i: _said(i, "needs_moving"),
        "Có người khó tự đi cần được đưa đi, hoặc chỗ đang ở không còn an toàn: xếp ít nhất P2, đưa đi khi còn kịp.",
    ),
    (
        CUT_OFF_RULE,
        lambda i: (
            _said(i, "cut_off")
            and (_water_not_falling(i) or bool(i.vulnerable) or H.THIEU_NHU_YEU_PHAM in i.hazards)
        ),
        "Có người bị nước hoặc sạt lở cắt đường ra: xếp ít nhất P2.",
    ),
    (
        UPSTAIRS_RULE,
        lambda i: _water_not_falling(i) and _said(i, "sheltering_upstairs"),
        "Còn người trú trên gác hoặc tầng trên trong nhà ngập, chưa ra được: xếp ít nhất P2.",
    ),
    (
        LANDSLIDE_SIGNS_RULE,
        lambda i: _said(i, "landslide_signs"),
        "Có dấu hiệu sắp sạt lở phía trên chỗ có người ở: xếp ít nhất P2, gọi lại để sơ tán sớm.",
    ),
    (
        CONTACT_LOST_RULE,
        lambda i: _said(i, "contact_lost") and _water_not_falling(i) and H.NUOC_DANG in i.hazards,
        "Không liên lạc được với người ở vùng ngập: xếp ít nhất P2, cần người tới xem.",
    ),
)


# Các luật tính mạng dựa vào "người yếu ở trong vùng nước", không dựa vào một nguy hiểm được kể ra
_EXPOSURE_RULES = frozenset(
    {
        "R_TINH_MANG_TRE_SO_SINH_NUOC",
        "R_TINH_MANG_KHONG_TU_DI_CHUYEN",
        "R_TINH_MANG_NGUOI_GIA_NUOC_LEN",
        "R_TINH_MANG_MAT_LIEN_LAC_VUNG_NGAP",
    }
)


def _life_rules_hit(view: Incident | None) -> list[tuple[str, str]]:
    """(mã, lý do) các luật tính mạng kích hoạt. Khi mọi tin còn hiệu lực đều là tin về điểm tránh trú hay thông báo chung thì
    bỏ các luật "người yếu trong vùng nước": tin kể 5 cụ già ở trường học có lầu, không phải 5 cụ già ở trong nước."""
    if view is None:
        return []
    nobody_in_water = all(r.at_shelter or r.general_notice for r in view.requests)
    return [
        (code, why)
        for code, cond, why in LIFE_RULES
        if cond(view) and not (nobody_in_water and code in _EXPOSURE_RULES)
    ]


def _weak_zone_basis(i: Incident, hits: list[str]) -> str | None:
    """Có luật tính mạng đã kích hoạt mà bỏ bằng chứng vùng ngập không tính điểm đi thì không còn kích hoạt: trả mã nói
    bằng chứng đó yếu vì đâu (lớp minh họa, hay vị trí gần đúng)."""
    weak = [e for e in i.evidence if e.type == EvidenceType.VUNG_NGAP and e.active and e.weight == 0]
    if not weak:
        return None
    observed = i.model_copy(update={"evidence": [e for e in i.evidence if e not in weak]})
    if not any(code in hits and not cond(observed) for code, cond, _ in LIFE_RULES):
        return None
    return ILLUSTRATIVE_ZONE_RULE if any(e.illustrative for e in weak) else APPROXIMATE_ZONE_RULE


def _active_view(i: Incident) -> Incident | None:
    """Sự vụ nhìn qua các tin CHƯA báo an toàn; ``None`` nếu mọi tin đều báo đã an toàn."""
    if not i.requests:
        return i
    active = [r for r in i.requests if not r.says_already_safe]
    if not active:
        return None
    if len(active) == len(i.requests):
        return i
    hazards = list(dict.fromkeys(h for r in active for h in r.hazards))
    if len(hazards) > 1 and H.KHAC in hazards:
        hazards.remove(H.KHAC)
    vulnerable = list(dict.fromkeys(v for r in active for v in r.vulnerable))
    return i.model_copy(update={"requests": active, "hazards": hazards, "vulnerable": vulnerable})


def _without_unsupported(i: Incident, unsupported: Mapping[str, Collection[str]]) -> Incident:
    """Sự vụ khi bỏ các giá trị ``trường:giá trị`` không có căn cứ, theo từng tin (``report_id``).

    Chỉ bỏ một giá trị của sự vụ khi MỌI tin nêu nó đều không có căn cứ: một tin có căn cứ là đủ, và giá trị do người
    sửa tay (không tin nào nêu) luôn được giữ.
    """
    if not any(unsupported.get(r.report_id) for r in i.requests):
        return i

    def kept[T](name: str, values: list[T], said: Callable[[ExtractedRequest], list[T]]) -> list[T]:
        out = []
        for v in values:
            by = [r for r in i.requests if v in said(r)]
            if not by or any(f"{name}:{v}" not in unsupported.get(r.report_id, ()) for r in by):
                out.append(v)
        return out

    requests = []
    for r in i.requests:
        bad = unsupported.get(r.report_id, ())
        requests.append(
            r.model_copy(
                update={
                    "vulnerable": [v for v in r.vulnerable if f"vulnerable:{v}" not in bad],
                    "hazards": [h for h in r.hazards if f"hazards:{h}" not in bad] or [H.KHAC],
                    "water_trend": WaterTrend.KHONG_RO
                    if f"water_trend:{r.water_trend}" in bad
                    else r.water_trend,
                    "contact_lost": r.contact_lost and "contact_lost:true" not in bad,
                }
            )
        )
    # số người thì giữ ở đây: luật sạt lở đọc nó, và số do mô hình nghĩ ra không được làm mất một P1 (_guessed_count)
    trends = [r.water_trend for r in requests if r.water_trend != WaterTrend.KHONG_RO]
    stated = [r.water_trend for r in i.requests if r.water_trend != WaterTrend.KHONG_RO]
    from_reports = bool(stated) and i.water_trend == stated[-1]
    return i.model_copy(
        update={
            "requests": requests,
            "vulnerable": kept("vulnerable", i.vulnerable, lambda r: r.vulnerable),
            "hazards": kept("hazards", i.hazards, lambda r: r.hazards) or [H.KHAC],
            "water_trend": (trends[-1] if trends else WaterTrend.KHONG_RO) if from_reports else i.water_trend,
        }
    )


def _guessed_count(i: Incident, unsupported: Mapping[str, Collection[str]]) -> tuple[int, int | None] | None:
    """(số người chỉ do mô hình nói ra, số lớn nhất mà một tin có căn cứ nêu), khi số của sự vụ không có tin nào nêu có căn cứ.

    F18 T062. Người trực sửa số thì số của sự vụ khác số mô hình nêu nên không còn tính là đoán."""
    said = {r.report_id: r.people_count for r in i.requests if r.people_count}
    grounded = [n for rid, n in said.items() if f"people_count:{n}" not in unsupported.get(rid, ())]
    if i.people_count is None or i.people_count not in said.values() or i.people_count in grounded:
        return None
    return i.people_count, max(grounded, default=None)


_UNGROUNDED_VI: dict[str, str] = {
    f"vulnerable:{V.TRE_SO_SINH}": "trẻ sơ sinh",
    f"vulnerable:{V.TRE_EM}": "trẻ em",
    f"vulnerable:{V.NGUOI_GIA}": "người già",
    f"vulnerable:{V.THAI_PHU}": "thai phụ",
    f"vulnerable:{V.KHUYET_TAT}": "người khuyết tật",
    f"vulnerable:{V.BENH_NEN}": "bệnh nền",
    f"vulnerable:{V.NAM_LIET}": "người nằm liệt",
    f"hazards:{H.NUOC_DANG}": "nước dâng",
    f"hazards:{H.MAC_KET}": "mắc kẹt",
    f"hazards:{H.SAT_LO}": "sạt lở",
    f"hazards:{H.CAP_CUU_Y_TE}": "cấp cứu y tế",
    f"water_trend:{WaterTrend.DANG_LEN}": "nước đang lên",
    "contact_lost:true": "mất liên lạc",
}


def _ungrounded_claims(before: Incident, after: Incident) -> list[str]:
    """Các giá trị chỉ do mô hình nói ra (không có căn cứ trong tin và chưa được người trực sửa) còn nằm trên sự vụ.

    F18 T062 (chủ F07): so ``before`` với ``after`` (sau ``_without_unsupported``) để không sót trường nào nhưng cũng
    không báo nhầm giá trị đã có tin khác xác nhận hay do người trực tự đặt."""
    out: list[str] = []
    for v in before.vulnerable:
        if v not in after.vulnerable:
            out.append(_UNGROUNDED_VI.get(f"vulnerable:{v}", str(v)))
    for h in before.hazards:
        if h not in after.hazards:
            out.append(_UNGROUNDED_VI.get(f"hazards:{h}", str(h)))
    if before.water_trend == WaterTrend.DANG_LEN and after.water_trend != WaterTrend.DANG_LEN:
        out.append(_UNGROUNDED_VI[f"water_trend:{WaterTrend.DANG_LEN}"])
    if _contact_lost(before) and not _contact_lost(after):
        out.append(_UNGROUNDED_VI["contact_lost:true"])
    return out


def _life(i: Incident) -> float:
    hz = set(i.hazards)
    if hz & {H.MAC_KET, H.CAP_CUU_Y_TE, H.SAT_LO} or any(r.life_threat_stated for r in i.requests):
        return 1.0
    if H.NUOC_DANG in hz:
        return 0.8 if i.water_trend == WaterTrend.DANG_LEN else 0.5
    if hz == {H.THIEU_NHU_YEU_PHAM}:
        return 0.2
    return 0.3


def _vulnerable(i: Incident) -> float:
    vs = set(i.vulnerable)
    if vs & {V.TRE_SO_SINH, V.NAM_LIET, V.THAI_PHU}:
        return 1.0
    if vs & {V.NGUOI_GIA, V.KHUYET_TAT, V.BENH_NEN}:
        return 0.8
    return 0.7 if V.TRE_EM in vs else 0.0


def _worsening(i: Incident) -> float:
    # Theo xu hướng nước trong tin. F22: ``triage`` lấy max với điểm nguy cơ của xã khi được truyền vào.
    return {WaterTrend.DANG_LEN: 1.0, WaterTrend.DUNG: 0.4, WaterTrend.DANG_RUT: 0.1}.get(i.water_trend, 0.5)


def _people(i: Incident) -> float:
    if not i.people_count:
        return 0.3
    return min(math.log1p(i.people_count) / math.log1p(50), 1.0)


def _isolation(i: Incident) -> float:
    if H.MAC_KET in i.hazards:
        return 1.0
    return 0.6 if H.NUOC_DANG in i.hazards and i.water_trend == WaterTrend.DANG_LEN else 0.2


def criteria(i: Incident, now: datetime) -> dict[str, float]:
    waited = max((now - i.first_reported_at).total_seconds() / 60.0, 0.0)
    return {
        "L": _life(i),
        "V": _vulnerable(i),
        "W": round(min(waited / WAIT_SATURATE_MIN, 1.0), 3),
        "R": _worsening(i),
        "N": round(_people(i), 3),
        "I": _isolation(i),
    }


def actionability(i: Incident) -> float:
    a = {
        LocationResolution.TOA_DO: 0.7,
        LocationResolution.SO_NHA: 0.6,
        LocationResolution.THON_TO: 0.45,
        LocationResolution.XA: 0.3,
        LocationResolution.KHONG_RO: 0.0,
    }[i.location.resolution]
    if i.location.in_area is False:
        a = 0.0  # đội xã không tới được tọa độ ngoài địa bàn; chỉ còn gọi lại để xác minh
    if any(r.contact_ref for r in i.requests):
        a += 0.3
    return round(min(a, 1.0), 2)


def triage(
    i: Incident,
    now: datetime,
    *,
    abstain_below_confidence: float,
    commune_risk: CommuneRiskScore | None = None,
    theta1: float = TRIAGE_THETA1_DEFAULT,
    theta2: float = TRIAGE_THETA2_DEFAULT,
    unsupported: Mapping[str, Collection[str]] | None = None,
    conformal: ConformalThresholds | None = None,
    weights: Mapping[str, float] = WEIGHTS,
    life_boost: float = 0.0,
) -> TriageDecision:
    """``commune_risk`` (F22, tùy chọn): điểm nguy cơ của xã. Trong hạn thì R = max(R theo xu hướng nước, điểm xã);
    ngoài hạn thì R như cũ và lý do ghi "lớp nguy cơ ngoài thời hạn, không dùng". Không đổi tiêu chí khác, luật tính
    mạng, độ tin cậy hay bằng chứng (contracts/commune-risk-function.md mục 4).

    ``unsupported`` (F07 T044, tùy chọn): mã tin → các giá trị ``trường:giá trị`` chỉ do mô hình, không có căn cứ trong
    tin.

    ``weights``, ``life_boost`` chỉ dành cho phân tích độ nhạy (``sensitivity.py``): đổi trọng số, cộng thêm vào tiêu chí
    L. Lõi điều phối không truyền hai tham số này."""
    claimed_view = _active_view(i)
    claimed = [why for _, why in _life_rules_hit(claimed_view)]
    guessed = _guessed_count(i, unsupported or {})
    raw_i = i
    i = _without_unsupported(i, unsupported or {})
    ungrounded_fields = _ungrounded_claims(raw_i, i)
    has_ungrounded = bool(ungrounded_fields) or bool(guessed)
    view = _active_view(i)
    life = _life_rules_hit(view)
    crit = criteria(i, now)
    if guessed and not life:
        crit["N"] = _people(i.model_copy(update={"people_count": guessed[1]}))
    crit["R"], r_source = worsening_with_risk(crit["R"], commune_risk)
    if life_boost:
        crit["L"] = min(1.0, crit["L"] + life_boost)
    u = round(100 * sum(weights[k] * v for k, v in crit.items()), 1)
    hits = [code for code, _ in life]
    reasons = [why for _, why in life]
    extra: list[str] = []
    model_only_basis = bool(claimed) and not hits
    if model_only_basis or (has_ungrounded and not hits):
        extra.append(MODEL_ONLY_RULE)
    zone_basis = _weak_zone_basis(view, hits) if view is not None else None
    if zone_basis:
        extra.append(zone_basis)
    safe_reports = [r for r in i.requests if r.says_already_safe]
    active_reports = [r for r in i.requests if not r.says_already_safe]
    partly_safe = any(r.partly_safe for r in i.requests)
    # tin "đã an toàn" mà vế trước còn báo nguy hiểm tính mạng: không biết ai còn kẹt
    safe_but_danger = any(r.partly_safe for r in safe_reports)
    safe_only = bool(safe_reports) and not active_reports and not partly_safe
    contradiction = (bool(safe_reports) and bool(active_reports)) or partly_safe
    reshare_only = bool(active_reports) and all(r.is_reshare for r in active_reports)
    help_cry = any(r.asks_for_help for r in active_reports)
    if safe_reports or partly_safe:
        extra.append("R_BAO_DA_AN_TOAN")
    told_as_over = not hits and any(r.told_as_over for r in i.requests)
    if told_as_over:
        extra.append(TOLD_AS_OVER_RULE)
    # tin tình hình: mọi tin còn hiệu lực đều nói về điểm tránh trú, hoặc đều là thông báo chung
    situation = ""
    if active_reports and all(r.at_shelter for r in active_reports):
        situation = SHELTER_RULE
    elif active_reports and all(r.general_notice for r in active_reports):
        situation = NOTICE_RULE
    if situation:
        extra.append(situation)
    if reshare_only:
        extra.append("R_TIN_LAN_TRUYEN")
    if i.location.resolution == LocationResolution.KHONG_RO:
        extra.append("R_THIEU_VI_TRI")
    elif i.location.in_area is False:
        extra.append("R_NGOAI_DIA_BAN")
    only_supplies = set(i.hazards) == {H.THIEU_NHU_YEU_PHAM}
    if only_supplies:
        extra.append("R_CHI_NHU_YEU_PHAM")
    min_conf = min((r.extraction_confidence for r in i.requests), default=0.0)
    # F10 T017 giữ lần xác nhận trong C khi lần gọi sau "chưa liên lạc được". Trước đó lần gọi không được đưa C về mức
    # không có xác nhận, và ca không có luật tính mạng mà C thấp thì về người trực. Giữ đường người trực đó.
    confirmation_unreachable = (
        unreachable_after_confirmation(i) and i.credibility - W_CALLBACK < LOW_CREDIBILITY
    )

    abstained = False
    why_abstain = ""
    floors: list[tuple[str, str]] = []
    if hits and reshare_only:
        # dấu hiệu tính mạng nhưng chỉ từ tin chia sẻ lại: người trực xác minh nguồn trước khi điều đội
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        why_abstain = "tin chia sẻ lại, chưa rõ nguồn và thời điểm (có thể là tin cũ hoặc video dựng)"
    elif hits:
        category = Priority.P1  # sàn P1: không bao giờ hạ tự động, kể cả khi có tin "đã an toàn"
    elif model_only_basis:
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        why_abstain = (
            f"chỉ mô hình đọc ra dấu hiệu tính mạng ({'; '.join(claimed)}), tin không có từ nào làm căn cứ,"
            " cần gọi lại hỏi rõ"
        )
    elif any(r.life_threat_unclear for r in i.requests):
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        extra.append(LIFE_UNCLEAR_RULE)
        why_abstain = "tin nhắc tới hoặc kể một chuyện có thể nguy hiểm tính mạng nhưng chưa rõ có thật hay đang xảy ra không, cần gọi lại hỏi ngay"
    elif safe_only and not has_ungrounded:
        # người già, trẻ sơ sinh, người bệnh đã tới chỗ an toàn mà còn thiếu thuốc, sữa: vẫn phải có người ghé, không để
        # chìm cuối hàng P3
        # hướng dẫn gán nhãn: "đã tới chỗ an toàn nhưng vẫn cần thuốc hoặc y tế thì là P2"
        still_needs = any(r.needs_care for r in safe_reports) or (
            H.THIEU_NHU_YEU_PHAM in i.hazards and bool(_CANNOT_SELF_EVACUATE & set(i.vulnerable))
        )
        category = Priority.P2 if still_needs else Priority.P3
        if still_needs:
            extra.append(SAFE_BUT_NEEDS_RULE)
    elif (
        contradiction
        or min_conf < abstain_below_confidence
        or i.credibility < LOW_CREDIBILITY
        or confirmation_unreachable
    ):
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        if contradiction:
            why_abstain = (
                "tin nói đã an toàn nhưng cũng báo dấu hiệu nguy hiểm tính mạng, chưa rõ còn ai gặp nguy"
                if safe_but_danger
                else "có tin nói đã an toàn"
            )
        elif min_conf < abstain_below_confidence:
            why_abstain = "độ tin cậy trích xuất thấp"
        elif i.credibility < LOW_CREDIBILITY:
            why_abstain = "độ tin cậy thấp"
        else:
            why_abstain = "lần gọi lại gần nhất không liên lạc được, chỉ còn lần xác nhận trước đó"
    elif help_cry:
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        extra.append(HELP_CRY_RULE)
        why_abstain = "người gửi kêu cứu nhưng hệ thống chưa nhận ra nguy hiểm cụ thể, cần gọi lại hỏi rõ"
    elif has_ungrounded:
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        if ungrounded_fields and guessed:
            joined = ", ".join(ungrounded_fields)
            why_abstain = (
                f"chỉ mô hình đọc ra {joined} và {guessed[0]} người, tin không có căn cứ, cần gọi lại hỏi rõ"
            )
        elif ungrounded_fields:
            joined = ", ".join(ungrounded_fields)
            why_abstain = f"chỉ mô hình đọc ra {joined}, tin không có từ nào làm căn cứ, cần gọi lại hỏi rõ"
        else:
            assert guessed is not None
            why_abstain = (
                f"chỉ mô hình nói có {guessed[0]} người, tin không có con số nào, cần gọi lại hỏi rõ"
            )
    elif situation:
        # tiếp tế và nắm tình hình; còn người ốm, cần thuốc hoặc nước tới gần chỗ trú thì vẫn là P2
        floors = [(code, why) for code, cond, why in P2_FLOORS if cond(i)]
        category = Priority.P2 if floors else Priority.P3
        extra += [code for code, _ in floors]
    elif u >= theta1:
        # sau sàn P1, nhánh "đã an toàn" và các nhánh bất định; U đúng bằng θ1 cũng chờ người
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        extra.append(HIGH_URGENCY_RULE)
        why_abstain = f"U cao (từ θ1 = {theta1:g} trở lên) nhưng không có luật tính mạng, xem xét P1"
    elif floors := [(code, why) for code, cond, why in P2_FLOORS if cond(i)]:
        category = Priority.P2
        extra += [code for code, _ in floors]
    elif only_supplies and not i.vulnerable:
        category = Priority.P3
    elif conformal is not None and len(prediction_set(u, conformal)) >= 2:
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        extra.append(CONFORMAL_RULE)
        why_abstain = (
            f"tập dự đoán hiệu chuẩn ({conformal.version}) có nhiều mức quanh ngưỡng θ2 = {theta2:g}"
        )
    else:
        category = Priority.P2 if u >= theta2 else Priority.P3

    if category == Priority.P3 and any(r.second_reader_alarm for r in i.requests):
        # chỉ tới được từ P3 và chỉ đi về phía người trực: không đặt mức, không hạ mức
        category, abstained = Priority.CHO_NGUOI_DUYET, True
        extra.append(SECOND_READER_RULE)
        why_abstain = "quy tắc không thấy dấu hiệu nguy hiểm, nhưng bộ soát chữ thứ hai thấy tin giống những tin kể người đang gặp nguy, cần đọc lại cả tin"

    parts = ", ".join(f"{CRITERIA_VI[k]} {v:.2f}" for k, v in crit.items() if v > 0)
    lines = [f"{category.value}" + (f" vì {'; '.join(reasons)}." if reasons else ".")]
    lines.append(f"U={u:.0f}/100 ({parts}). C={i.credibility:.2f}.")
    if zone_basis == APPROXIMATE_ZONE_RULE:
        lines.append(
            "Ảnh vệ tinh thấy nước quanh đây nhưng vị trí mới là gần đúng: vẫn tính để không bỏ sót người gặp nguy, cần"
            " gọi lại xác minh."
        )
    elif zone_basis:
        lines.append(
            f"{ILLUSTRATIVE_FLOOD_VI} là căn cứ duy nhất cho dấu hiệu ở trong vùng nước, chưa phải quan trắc:"
            " vẫn tính để không bỏ sót người gặp nguy, cần gọi lại xác minh."
        )
    if abstained:
        lines.append(f"Hệ thống không tự quyết: {why_abstain}. Cần người trực xem.")
    elif SAFE_BUT_NEEDS_RULE in extra:
        lines.append(
            "Đã tới chỗ an toàn nhưng còn thiếu thuốc men, y tế hoặc đồ dùng cho người yếu: xếp P2 để có người ghé."
        )
    elif floors:
        lines += [why for _, why in floors]
    elif safe_only:
        lines.append(
            "Tin báo đã an toàn/đã sơ tán, đã xong hoặc rút lại lời nhờ: xếp P3 để theo dõi, không đề xuất điều đội."
        )
    elif contradiction and hits:
        lines.append("Có tin nói đã an toàn: giữ P1 cho tới khi người trực gọi lại xác nhận.")
    elif situation and not hits and not abstained:
        lines.append(
            "Tin về người đang ở điểm tránh trú, nước chưa vào: xếp P3 để lo tiếp tế."
            if situation == SHELTER_RULE
            else "Thông báo chung, không nêu người hay nhà nào đang cần giúp: xếp P3 để nắm tình hình."
        )
    if guessed and "chỉ mô hình nói có" not in why_abstain:
        lines.append(
            f"Số người ({guessed[0]}) chỉ do mô hình nói ra, tin không có con số nào: hỏi lại khi gọi."
        )
    if told_as_over:
        lines.append(
            "Từ nguy hiểm chỉ nằm trong câu kể chuyện đã xong, tin cũ, diễn tập hoặc lời mời giúp nên không tính là đang gặp nạn."
        )
    if i.location.in_area is False:
        lines.append(f"{OUT_OF_AREA_VI}: tọa độ nằm ngoài tỉnh đang trực nên không đề xuất điều đội.")
    elif i.location.commune_centre and i.location.resolution != LocationResolution.XA:
        named = "số nhà" if i.location.resolution == LocationResolution.SO_NHA else "tên thôn"
        lines.append(f"Tin có {named} nhưng điểm trên bản đồ mới là tâm xã: gọi lại để chốt chỗ.")
    elif i.location.resolution in {LocationResolution.XA, LocationResolution.THON_TO}:
        lines.append(
            f"Vị trí mới ở cấp {'thôn' if i.location.resolution == LocationResolution.THON_TO else 'xã'}: gọi lại để chốt nhà."
        )
    elif i.location.resolution == LocationResolution.KHONG_RO:
        lines.append("Chưa xác định được vị trí: đã gửi mẫu hỏi vị trí.")
    if i.location.doubt_vi:
        lines.append(i.location.doubt_vi)
    # Sau các dòng vị trí: lý do bị cắt ở 800 ký tự, dòng này không được đẩy dòng ngoài địa bàn ra ngoài.
    if category == Priority.P1 and i.credibility < LOW_CREDIBILITY:
        lines.append("Độ tin cậy thấp: giữ P1, xác minh song song (gọi lại, hỏi tổ trưởng).")
    if commune_risk is not None and r_source == "diem_xa":
        lines.append(
            f"Nguy cơ xấu đi {_vi(commune_risk.score)} theo lớp nguy cơ xã (phiên bản {commune_risk.snapshot_version},"
            f" dữ liệu {commune_risk.data_time.astimezone(VN_TZ):%d/%m/%Y %H:%M})."
        )
    elif r_source == "ngoai_thoi_han":
        lines.append("Lớp nguy cơ ngoài thời hạn, không dùng.")

    return TriageDecision(
        incident_id=i.incident_id,
        urgency=u,
        credibility=i.credibility,
        actionability=actionability(i),
        criteria=crit,
        category=category,
        abstained=abstained,
        rule_hits=hits + extra,
        rationale_vi=" ".join(lines)[:800],
        evidence_ids=[e.evidence_id for e in i.evidence] or ["ev-none"],
        ruleset_version=RULESET_VERSION,
        model_version=TRIAGE_MODEL_VERSION
        + ("+cr" if r_source == "diem_xa" else "")
        + ("+d2" if SECOND_READER_RULE in extra else ""),
    )


def _vi(x: float) -> str:
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def sort_key(i: Incident) -> tuple[int, float]:
    """Thứ tự hàng đợi: P1 trước, rồi U giảm dần. CHO_NGUOI_DUYET đứng sau P1 để không bị chìm."""
    order = {Priority.P1: 0, Priority.CHO_NGUOI_DUYET: 1, Priority.P2: 2, Priority.P3: 3}
    if i.triage is None:
        return (4, 0.0)
    return (order[i.triage.category], -i.triage.urgency)
