"""Hai tệp giữ chỗ ``synthetic://S1/media/...`` không làm hỏng luồng S1 (F21 T002).

S1 có hai tin kèm tệp đa phương tiện giả (S1-0050 video, S1-0062 ảnh cũ đăng lại). Ở GĐ0 chưa có đọc ảnh: bộ đọc
kịch bản phải bỏ qua phần đính kèm, và hai tin chia sẻ lại này không được bị đóng (``REJECTED``) mà vẫn nằm trong hàng
đợi hay hàng duyệt của người (bất biến: không tự bác bỏ khi chưa có người).
"""

from __future__ import annotations

import pytest

from cuunan.config import get_settings
from cuunan.domain.enums import IncidentState
from cuunan.replay import ReplayRunner, list_scenarios, load_scenario
from cuunan.service import CommandCenter

S1 = "S1-dong-dak-lak-2025-11"
PLACEHOLDER_MSGS = ("S1-0050", "S1-0062")


@pytest.mark.skipif(S1 not in list_scenarios(get_settings().data_dir), reason="chưa có S1")
def test_s1_media_placeholders_ignored_and_reshares_stay_in_queue():
    s = get_settings().model_copy(update={"llm_provider": "none", "persist_ledger": False})
    scenario = load_scenario(s.data_dir, S1)
    by_id = {m.msg_id: m for m in scenario.messages}
    for mid in PLACEHOLDER_MSGS:
        assert mid in by_id, mid

    center = CommandCenter(s, use_configured_client=False)
    status = ReplayRunner(center).run_sync(scenario)
    assert not status.errors  # tệp giữ chỗ không làm bộ đọc hay luồng tiếp nhận ném lỗi

    queued = {q["incident_id"] for q in center.queue()}
    pending_review = set(center.pending_reviews())
    for mid in PLACEHOLDER_MSGS:
        incident_id = next(
            inc.incident_id for inc in center.store.incidents.values() if mid in _source_refs(center, inc)
        )
        inc = center.incident(incident_id)
        assert inc.state != IncidentState.REJECTED, (mid, inc.state)
        assert incident_id in queued or incident_id in pending_review, (mid, inc.state)


def _source_refs(center: CommandCenter, inc) -> set[str]:
    refs = {
        m.source_ref for m in center.store.messages.values() if m.msg_id in inc.report_ids and m.source_ref
    }
    return {r for r in refs if r}
