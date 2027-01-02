"""F38 T005, T006: nạp sổ hộ mẫu S1, đợt đang mở, chỉ mục lưới 200 m (research.md R-04, R-07)."""

from __future__ import annotations

import json
from pathlib import Path

from cuunan.domain.households import HouseholdState
from cuunan.service import CommandCenter
from cuunan.service.households import load_registry_file
from tests.test_household_review import hh, load

S1 = (
    Path(__file__).resolve().parents[2] / "data" / "scenarios" / "S1-dong-dak-lak-2025-11" / "households.json"
)


def test_registry_loads_s1(settings):
    raw = json.loads(S1.read_text(encoding="utf-8"))
    households, initial = load_registry_file(S1)
    assert len(households) == len(raw["households"]) >= 100
    center = CommandCenter(settings, use_configured_client=False)
    center.households.load(households)  # sổ mẫu, chưa có tin nào và chưa nạp trạng thái ban đầu
    svc = center.households
    assert len(svc.all_households()) == len(households)
    episode = svc.episode
    assert episode.closed_at is None
    assert episode.episode_id == "EP-1"
    # Mọi hộ đọc ra "chưa rõ": không hộ nào được coi là an toàn khi chưa có bằng chứng
    assert {svc.current_state(h.household_id) for h in households} == {HouseholdState.CHUA_RO}
    assert initial  # tệp mẫu có vài trạng thái ban đầu cho kịch bản demo; chúng chỉ nạp khi đọc theo kịch bản


def test_grid_index_finds_households_within_radius(center):
    # Ba hộ: cách điểm gốc ~40 m, ~300 m, và một hộ ở ô lưới kề (qua ranh ô 200 m)
    base = (12.8900, 109.2600)
    svc = load(
        center,
        hh("GAN", at=(12.89036, 109.2600)),  # ~40 m về phía bắc
        hh("XA", at=(12.89270, 109.2600)),  # ~300 m
        hh("O-KE", at=(12.8900, 109.26085)),  # ~92 m về phía đông
    )
    near = svc.nearby(*base, radius_m=100)
    assert [h.household_id for h, _ in near] == ["GAN", "O-KE"]  # gần trước
    assert all(d <= 100 for _, d in near)
    assert 35 < near[0][1] < 45
    assert [h.household_id for h, _ in svc.nearby(*base, radius_m=500)] == ["GAN", "O-KE", "XA"]
    assert svc.nearby(13.5, 109.0, radius_m=100) == []
