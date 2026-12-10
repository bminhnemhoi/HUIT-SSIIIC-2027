"""F14 T008 (AC-F14-07): đề xuất điều động qua trung tâm điều phối với tin gõ tay ngoài hiện trường.

Tin không dấu, dùng tên huyện và tỉnh cũ, thành sự vụ P1 ở xã Hòa Thịnh (Đắk Lắk). Chỉ còn một ca nô rảnh,
sức chứa vừa đủ cho số người của sự vụ P1. Hai sự vụ P2 (U = 62) ở gần căn cứ ca nô hơn, cộng lại cũng vừa đủ
sức chứa đó. Phương án phải giao ca nô cho P1; hai P2 nằm trong danh sách chưa có đội, lý do THIEU_DOI.

Kiểm thử đặt ở tệp riêng thay cho ``test_center_flow.py`` ghi trong tasks.md, để không thêm xung đột với #27.
Vế AC-F14-09 đã có ở ``test_team_busy.py`` (756a361, PR #46), không viết lại.
"""

from __future__ import annotations

import pytest

from cuunan.domain.enums import Channel, Priority, TeamStatus
from cuunan.service import CommandCenter

BOAT = "doi-ca-no-1"
FIELD_P1 = (
    "nha ba ngoai em o thon My Xuan xa Hoa Thinh huyen Tay Hoa Phu Yen, nuoc len toi mai, ba 85 tuoi liet, "
    "ko lien lac dc"
)
NEAR_P2 = [
    "nuoc dang len o thon Phu Thu xa Hoa Dong, nha co 2 chau nho, xin ho tro so tan",
    "nuoc dang len o thon Dong Phuoc xa Hoa Binh 1, nha co 2 chau nho, xin ho tro so tan",
]


def _setup(center: CommandCenter) -> tuple[str, list[str]]:
    p1 = center.ingest(FIELD_P1, Channel.ZALO, phone="0900000501")
    p2s = [center.ingest(t, Channel.ZALO, phone=f"090000050{k + 2}") for k, t in enumerate(NEAR_P2)]
    inc = center.incident(p1.incident_id)
    assert inc.triage is not None
    assert inc.triage.category == Priority.P1
    assert inc.location.commune_name == "Xã Hòa Thịnh"
    assert inc.location.old_admin_text
    for r in p2s:
        assert not r.merged
        p2 = center.incident(r.incident_id)
        assert p2.triage is not None
        assert p2.triage.category == Priority.P2
        assert p2.triage.urgency >= 60
    # Tin của AC không nêu số người: đặt 2 người cho sự vụ P1 để sức chứa "vừa đủ cho P1" và "vừa đủ cho hai P2"
    # (mỗi P2 tính 1 người khi tin không nêu số) cùng đúng.
    inc.people_count = 2
    for tid, t in list(center.store.teams.items()):
        if tid == BOAT:
            # Căn cứ đặt ở phía bắc: hai P2 cách khoảng 3 km và 4 km, P1 khoảng 12 km.
            center.store.teams[tid] = t.model_copy(update={"capacity": 2, "lat": 12.99, "lon": 109.26})
        else:
            center.store.teams[tid] = t.model_copy(update={"status": TeamStatus.DANG_LAM_NHIEM_VU})
    return p1.incident_id, [r.incident_id for r in p2s]


def test_field_input_p1_gets_the_only_team_assignment(center, commander):
    """Phần đã có trên mã (#46, giải theo tầng): ca nô duy nhất về P1, hai P2 chưa có đội."""
    p1, p2s = _setup(center)
    plan = center.propose_dispatch(commander)
    assert [(a["incident_id"], a["team_id"]) for a in plan["assignments"]] == [(p1, BOAT)]
    assert set(plan["unassigned"]) == set(p2s)


@pytest.mark.xfail(
    strict=True,
    reason="chờ F14 T010 (Vai B): bản ghi PLAN:DE_XUAT chưa có unassigned_reasons (THIEU_DOI cho từng sự vụ)",
)
def test_field_input_p1_gets_the_only_team(center, commander):
    p1, p2s = _setup(center)
    plan = center.propose_dispatch(commander)
    assert [(a["incident_id"], a["team_id"]) for a in plan["assignments"]] == [(p1, BOAT)]
    [entry] = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"]
    assert set(entry.payload["unassigned"]) == set(p2s)
    assert entry.payload["unassigned_reasons"] == dict.fromkeys(p2s, "THIEU_DOI")
