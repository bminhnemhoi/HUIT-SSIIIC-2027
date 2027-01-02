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


def _without_hashes(text: str, hashes: set[str]) -> str:
    """Bỏ đúng các mã băm có trong nhật ký và mã sự vụ có trong kho. Neo nhật ký ở báo cáo là 64 ký tự thập lục phân; khoảng
    0,4% mã băm có mười chữ số liền nhau giống một số điện thoại, làm kiểm thử đỏ ngẫu nhiên. Mã sự vụ (``inc-`` và mười ký
    tự) cũng vậy: khoảng 1 trên 2.400 mã, mà một bản tin CAP của S1 mang hơn 30 mã. Chuỗi lạ khác vẫn bị xét."""
    for h in hashes:
        text = text.replace(h, "[mã băm]")
    return text


def test_only_ledger_hashes_are_left_out_of_the_phone_check():
    ledger_hash = "c" * 20 + "0553069340" + "a" * 34
    note = f"Neo nhật ký quyết định #318 {ledger_hash} lúc 2025-11-20T08:00:00+07:00"
    assert PHONE.search(note)
    assert not PHONE.search(_without_hashes(note, {ledger_hash}))
    assert PHONE.search(_without_hashes(f"{note}, gọi 0900000456", {ledger_hash}))
    assert PHONE.search(_without_hashes(note, {"d" * 64}))  # chuỗi không có trong nhật ký


def test_an_incident_id_made_of_digits_is_not_taken_for_a_phone_number():
    line = "P1 · Xã Hòa Thịnh · 4 người · sự vụ inc-0509404850"
    assert PHONE.search(line)
    assert not PHONE.search(_without_hashes(line, {"inc-0509404850"}))
    assert PHONE.search(_without_hashes(f"{line}, gọi 0509404850", {"inc-0509404850"}))  # số trần vẫn bị bắt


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
    hashes = {e.hash for e in center.ledger} | set(center.store.incidents)
    codes = {i.ticket_code for i in center.store.incidents.values() if i.ticket_code}
    assert len(codes) > 10
    originals = [m.text for m in center.store.messages.values()] + [TEXT]
    for name, out in (("sitrep", report), ("cap", cap)):
        assert not PHONE.search(_without_hashes(out, hashes)), f"{name} có số điện thoại"
        assert NAME not in out, f"{name} có họ tên"
        assert not [c for c in codes if c in out], f"{name} có mã phiếu, khóa mở cổng tra cứu của dân"
        flat = " ".join(out.split())
        leaked = [w for t in originals for w in _windows(t) if w in flat]
        assert not leaked, f"{name} có nguyên văn tin gốc: {leaked[:3]}"
