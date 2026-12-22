"""POL-007 — Gọi dịch vụ bản đồ bên ngoài (Goong) chỉ với địa danh, không kèm dữ liệu cá nhân.

Câu luật: Khi hệ thống sắp gửi truy vấn tới dịch vụ bản đồ trực tuyến thì CHAN nếu chế độ vận hành
không cho phép gọi ra ngoài, nếu truy vấn còn SĐT/email, nếu truy vấn có dáng tên người ("danh xưng +
tên" kể cả viết thường như "bà lan", hoặc họ tên đầy đủ "Nguyễn Văn A" không kèm danh xưng), hoặc nếu
truy vấn chứa tọa độ mà cấu hình chưa cho phép gửi tọa độ; ngược lại CHO_PHEP.

Tọa độ được nhận ra theo hai đường: ``has_coords`` do bên gọi khai (reverse, ma trận), và tọa độ
thập phân / độ-phút / Plus Code nằm ngay trong chuỗi truy vấn (ví dụ người trực dán "12.8896, 109.257"
vào ô tìm địa chỉ).

Căn cứ: bất biến 6 và 7 (AGENTS.md); Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và NĐ 356/2025
(vị trí của người dân là dữ liệu cá nhân nhạy cảm; máy chủ Goong đặt ở Việt Nam và Singapore).

``payload``: ``kind`` (autocomplete | detail | geocode | reverse | matrix), ``mode`` (ONLINE |
DEGRADED | OFFLINE), ``query`` (chuỗi sắp gửi), ``has_coords`` (truy vấn có tọa độ người dân),
``allow_degraded`` và ``allow_coords`` (cấu hình hiện hành, để luật là hàm thuần).
"""

from cuunan.domain.enums import Verdict
from cuunan.domain.models import PolicyVerdict, ProposedAction
from cuunan.policy.pii_patterns import has_coordinates, has_person_name, has_phone_or_email

RULE_ID = "POL-007"


def _chan(reason: str, *, reason_code: str) -> PolicyVerdict:
    return PolicyVerdict(rule_id=RULE_ID, verdict=Verdict.CHAN, reason_vi=reason, reason_code=reason_code)


def evaluate(action: ProposedAction) -> PolicyVerdict | None:
    if action.action != "GOI_DICH_VU_BAN_DO":
        return None
    p = action.payload
    mode = str(p.get("mode", "OFFLINE"))
    if mode == "OFFLINE":
        return _chan("Chế độ OFFLINE: không gọi dịch vụ bản đồ bên ngoài", reason_code="GEO_OFFLINE")
    if mode == "DEGRADED" and not p.get("allow_degraded", False):
        return _chan(
            "Chế độ DEGRADED: chỉ dùng bộ đệm, chưa cho phép gọi dịch vụ bản đồ trực tiếp",
            reason_code="GEO_DEGRADED_CACHE_ONLY",
        )
    if mode not in {"ONLINE", "DEGRADED"}:
        return _chan(f"Chế độ vận hành không hợp lệ: {mode[:20]}", reason_code="GEO_MODE_INVALID")
    query = str(p.get("query", ""))
    if has_phone_or_email(query):
        return _chan("Truy vấn bản đồ còn SĐT/email: không gửi ra ngoài", reason_code="GEO_QUERY_CONTACT")
    if has_person_name(query):
        return _chan(
            "Truy vấn bản đồ có dáng tên người (danh xưng + tên, hoặc họ tên đầy đủ): không gửi ra ngoài",
            reason_code="GEO_QUERY_PERSON_NAME",
        )
    coords = bool(p.get("has_coords", False)) or has_coordinates(query)
    if coords and not p.get("allow_coords", False):
        return _chan(
            "Tọa độ người dân là dữ liệu nhạy cảm: cấu hình chưa cho phép gửi ra ngoài",
            reason_code="GEO_COORDS_NOT_ALLOWED",
        )
    return PolicyVerdict(
        rule_id=RULE_ID,
        verdict=Verdict.CHO_PHEP,
        reason_vi="Chỉ gửi địa danh đã tách khỏi dữ liệu cá nhân",
        reason_code="GEO_PLACE_ONLY",
    )
