"""F17 T017 (AC-F17-11): báo cáo nhanh và CAP không làm lộ dữ liệu cá nhân.

Sau kịch bản S1 cộng một tin có số điện thoại và họ tên (dữ liệu tổng hợp), bản báo cáo và tệp CAP không có số điện
thoại (biểu thức của ``nlp/normalize.py``), không có họ tên trong tin, không có mã phiếu (khóa của cổng tra cứu), và không
có đoạn nguyên văn từ 20 ký tự trở lên của bất kỳ tin gốc nào.
"""

from __future__ import annotations

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import Channel
from cuunan.nlp.normalize import PHONE
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.reports import ledger_anchor, sitrep_numbers, sitrep_text
from cuunan.service import CommandCenter
from tests.conftest import Clock
from tests.report_data import signed_cap

S1 = "S1-dong-dak-lak-2025-11"
NAME = "Phạm Thị Mơ"  # tên tổng hợp
TEXT = (
    f"Tôi là {NAME}, số 0900000456. Nhà tôi ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, nước lên tới mái, "
    "có 2 cháu nhỏ đang ở trên gác."
)


def _windows(text: str, size: int = 20) -> set[str]:
    words = " ".join(text.split())
    return {words[k : k + size] for k in range(max(0, len(words) - size + 1))}


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_no_personal_data_in_sitrep_or_cap(commander):
    settings = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    center = CommandCenter(settings, use_configured_client=False, clock=Clock())
    ReplayRunner(center).run_sync(load_scenario(center.settings.data_dir, S1))
    center.ingest(TEXT, Channel.SMS)
    with center.store.lock:
        numbers = sitrep_numbers(
            list(center.store.incidents.values()), list(center.store.teams.values()), center.now()
        )
    report = sitrep_text(numbers, area="Đắk Lắk", anchor=ledger_anchor(center.ledger))
    cap = signed_cap(center, commander)
    codes = {i.ticket_code for i in center.store.incidents.values() if i.ticket_code}
    assert len(codes) > 10
    originals = [m.text for m in center.store.messages.values()] + [TEXT]
    for name, out in (("sitrep", report), ("cap", cap)):
        assert not PHONE.search(out), f"{name} có số điện thoại"
        assert NAME not in out, f"{name} có họ tên"
        assert not [c for c in codes if c in out], f"{name} có mã phiếu, khóa mở cổng tra cứu của dân"
        flat = " ".join(out.split())
        leaked = [w for t in originals for w in _windows(t) if w in flat]
        assert not leaked, f"{name} có nguyên văn tin gốc: {leaked[:3]}"
