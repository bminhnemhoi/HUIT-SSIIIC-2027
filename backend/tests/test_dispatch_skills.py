"""F14 User Story 4 (GĐ1), AC-F14-14: bộ giải tôn trọng kỹ năng và phương tiện theo bảng ánh xạ do Vai A duyệt (FR-014).

- Ngập sâu (nước dâng và mắc kẹt) chỉ cho đội đường thủy; sạt lở chỉ cho đội xử lý sạt lở.
- Trẻ sơ sinh hoặc người nằm liệt: ưu tiên đội có sơ cấp cứu khi có đội như vậy, nhưng không vì thế mà bỏ sự vụ.
- Không đội rảnh nào đủ kỹ năng: sự vụ ở danh sách chưa có đội với lý do "thiếu đội đủ kỹ năng".
- Bảng chưa duyệt hoặc chưa có: bộ giải chạy như GĐ0 (research.md của F14, câu hỏi 4).

Mọi đội, sự vụ và bảng là dữ liệu tổng hợp.
"""

from __future__ import annotations

import json

import pytest

from cuunan.dispatch import plan_dispatch, solver
from cuunan.dispatch.skills import SkillTable, load_skill_table
from cuunan.dispatch.solver import UNASSIGNED_REASON_VI
from cuunan.domain.enums import Channel, Hazard, SenderKind, TeamMode, UnassignedReason, Vulnerable
from tests.conftest import T0
from tests.test_dispatch import TEAM, _inc

H, V, U = Hazard, Vulnerable, UnassignedReason

TABLE = {
    "version": "skills-test-1",
    "source": "kiểm thử",
    "approved_by": "chi-huy-a",
    "approved_on": "2026-12-12",
    "rules": [
        {
            "when_hazards": ["nuoc_dang", "mac_ket"],
            "require_any": ["cuu_nan_duong_thuy"],
            "note_vi": "ngập sâu",
        },
        {
            "when_hazards": ["nuoc_dang"],
            "require_any": ["cuu_nan_duong_thuy", "xe_loi_nuoc"],
            "note_vi": "nước",
        },
        {"when_hazards": ["mac_ket"], "note_vi": "kẹt, chưa rõ vì sao"},
        {"when_hazards": ["sat_lo"], "require_any": ["xu_ly_sat_lo"], "note_vi": "sạt lở"},
        {"when_hazards": ["cap_cuu_y_te"], "prefer_any": ["so_cap_cuu"], "note_vi": "y tế"},
        {"when_hazards": ["thieu_nhu_yeu_pham"], "prefer_any": ["tiep_te"], "note_vi": "tiếp tế"},
        {"when_hazards": ["khac"], "note_vi": "khác"},
        {
            "when_vulnerable": ["tre_so_sinh", "nam_liet"],
            "prefer_any": ["so_cap_cuu"],
            "note_vi": "dễ tổn thương",
        },
    ],
}
SKILLS = SkillTable.model_validate(TABLE)

BOAT = TEAM.model_copy(update={"team_id": "ca-no", "skills": ["cuu_nan_duong_thuy"]})
AMPHIBIAN = TEAM.model_copy(
    update={"team_id": "xe-loi-nuoc", "mode": TeamMode.DUONG_BO, "capacity": 20, "skills": ["xe_loi_nuoc"]}
)
LANDSLIDE = TEAM.model_copy(
    update={"team_id": "sat-lo", "mode": TeamMode.DUONG_BO, "skills": ["xu_ly_sat_lo", "mo_duong"]}
)
# Ca nô có sơ cấp cứu, căn cứ xa hơn ca nô thường
MEDIC_BOAT = TEAM.model_copy(
    update={
        "team_id": "ca-no-y-te",
        "skills": ["cuu_nan_duong_thuy", "so_cap_cuu"],
        "lat": 13.02,
        "lon": 109.30,
    }
)


def _case(cat, lat, lon, hazards, vulnerable=(), people=3):
    i = _inc(cat, lat, lon, people=people)
    i.hazards = list(hazards)
    i.vulnerable = list(vulnerable)
    return i


def _team(plan, inc):
    return {a.incident_id: a.team_id for a in plan.assignments}.get(inc.incident_id)


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_deep_water_needs_boat(monkeypatch, fallback):
    # Xe lội nước gần hơn và chở nhiều hơn, nhưng nước tới mái thì chỉ đường thủy.
    deep = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET])
    far_boat = BOAT.model_copy(update={"lat": 13.0, "lon": 109.3})
    if fallback:
        monkeypatch.setattr(
            solver, "_solve_vroom", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("giả lập"))
        )
    plan = plan_dispatch([deep], [AMPHIBIAN, far_boat], T0, skills=SKILLS)
    assert _team(plan, deep) == "ca-no"
    # Nước dâng mà không mắc kẹt: xe lội nước đủ, và nó gần hơn.
    shallow = _case("P2", 12.951, 109.271, [H.NUOC_DANG])
    assert _team(plan_dispatch([shallow], [AMPHIBIAN, far_boat], T0, skills=SKILLS), shallow) == "xe-loi-nuoc"


def test_landslide_needs_landslide_skill():
    # Tin sạt lở thật được trích ra mắc kẹt cùng sạt lở; mắc kẹt không tự đòi ca nô.
    slide = _case("P1", 12.951, 109.271, [H.MAC_KET, H.SAT_LO])
    deep = _case("P1", 12.93, 109.26, [H.NUOC_DANG, H.MAC_KET])
    plan = plan_dispatch([slide, deep], [BOAT, LANDSLIDE, AMPHIBIAN], T0, skills=SKILLS)
    assert _team(plan, slide) == "sat-lo"
    assert _team(plan, deep) == "ca-no"


def test_no_skilled_team_means_lack_of_skill():
    slide = _case("P1", 12.951, 109.271, [H.SAT_LO])
    plan = plan_dispatch([slide], [BOAT, AMPHIBIAN], T0, skills=SKILLS)
    assert plan.assignments == []
    assert plan.unassigned_reasons == {slide.incident_id: U.THIEU_KY_NANG}
    assert UNASSIGNED_REASON_VI[U.THIEU_KY_NANG] == "thiếu đội đủ kỹ năng"


def test_skilled_team_busy_is_lack_of_team_not_lack_of_skill():
    """Đội đủ kỹ năng đang bận, đội rảnh thì không đủ: vẫn là thiếu kỹ năng ở lúc này (data-model F14: "không đội rảnh
    nào có kỹ năng"). Chỉ khi chẳng còn đội rảnh nào trong tầm với thì mới là thiếu đội."""
    slide = _case("P1", 12.951, 109.271, [H.SAT_LO])
    busy = LANDSLIDE.model_copy(update={"status": "dang_lam_nhiem_vu"})
    assert plan_dispatch([slide], [busy, BOAT], T0, skills=SKILLS).unassigned_reasons == {
        slide.incident_id: U.THIEU_KY_NANG
    }
    assert plan_dispatch([slide], [busy], T0, skills=SKILLS).unassigned_reasons == {
        slide.incident_id: U.THIEU_DOI
    }


def test_newborn_prefers_first_aid_team():
    newborn = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET], [V.TRE_SO_SINH])
    plan = plan_dispatch([newborn], [BOAT, MEDIC_BOAT], T0, skills=SKILLS)
    assert _team(plan, newborn) == "ca-no-y-te"
    # Đối chứng: không có nhóm dễ tổn thương thì đội gần hơn được chọn.
    adult = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET])
    assert _team(plan_dispatch([adult], [BOAT, MEDIC_BOAT], T0, skills=SKILLS), adult) == "ca-no"


def test_preference_never_leaves_an_incident_without_a_team():
    """Hai hộ có trẻ sơ sinh, chỉ một đội có sơ cấp cứu và nó chỉ chở được một hộ: hộ kia nhận ca nô thường."""
    a = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET], [V.TRE_SO_SINH], people=4)
    b = _case("P1", 12.96, 109.275, [H.NUOC_DANG, H.MAC_KET], [V.NAM_LIET], people=4)
    medic = MEDIC_BOAT.model_copy(update={"capacity": 4})
    plan = plan_dispatch([a, b], [BOAT, medic], T0, skills=SKILLS)
    assert {_team(plan, a), _team(plan, b)} == {"ca-no", "ca-no-y-te"}
    assert plan.unassigned == []


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_preference_never_costs_another_p1_its_team(monkeypatch, fallback):
    """Ca của Tiến ở #103 (AC-F14-14): X có sơ cấp cứu và xử lý sạt lở, Y không có kỹ năng nào, mỗi đội chở 3. Ca y tế
    chỉ ưu tiên sơ cấp cứu, ca sạt lở bắt buộc X. Ưu tiên không được làm ca sạt lở mất đội trong khi Y ngồi không."""
    if fallback:
        monkeypatch.setattr(
            solver, "_solve_vroom", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("giả lập"))
        )
    x = TEAM.model_copy(
        update={
            "team_id": "x",
            "mode": TeamMode.DUONG_BO,
            "capacity": 3,
            "skills": ["so_cap_cuu", "xu_ly_sat_lo"],
        }
    )
    y = TEAM.model_copy(update={"team_id": "y", "mode": TeamMode.DUONG_BO, "capacity": 3, "skills": []})
    medical = _case("P1", 12.951, 109.271, [H.CAP_CUU_Y_TE])
    slide = _case("P1", 12.952, 109.272, [H.SAT_LO])
    plan = plan_dispatch([medical, slide], [x, y], T0, skills=SKILLS)
    assert plan.unassigned == []
    assert _team(plan, slide) == "x"
    assert _team(plan, medical) == "y"


def test_preference_still_wins_when_it_costs_nothing():
    """Đối chứng: đủ đội cho cả hai thì ca y tế vẫn nhận đội có sơ cấp cứu."""
    x = TEAM.model_copy(
        update={"team_id": "x", "mode": TeamMode.DUONG_BO, "capacity": 3, "skills": ["so_cap_cuu"]}
    )
    y = TEAM.model_copy(update={"team_id": "y", "mode": TeamMode.DUONG_BO, "capacity": 3, "skills": []})
    z = LANDSLIDE.model_copy(update={"capacity": 3})
    medical = _case("P1", 12.951, 109.271, [H.CAP_CUU_Y_TE])
    slide = _case("P1", 12.952, 109.272, [H.SAT_LO])
    plan = plan_dispatch([medical, slide], [x, y, z], T0, skills=SKILLS)
    assert plan.unassigned == []
    assert _team(plan, medical) == "x"
    assert _team(plan, slide) == "sat-lo"


def test_without_an_approved_table_the_solver_is_unchanged():
    slide = _case("P1", 12.951, 109.271, [H.SAT_LO])
    plan = plan_dispatch([slide], [BOAT], T0)  # GĐ0: không xét kỹ năng
    assert _team(plan, slide) == "ca-no"


def test_table_needs_a_row_for_every_hazard_and_an_approver(tmp_path):
    rows = [r for r in TABLE["rules"] if r.get("when_hazards") != ["khac"]]
    with pytest.raises(ValueError, match="khac"):
        SkillTable.model_validate({**TABLE, "rules": rows})
    path = tmp_path / "dispatch_skills.json"
    assert load_skill_table(path) is None  # chưa có bảng: tắt
    path.write_text(json.dumps({**TABLE, "approved_by": None}, ensure_ascii=False), encoding="utf-8")
    assert load_skill_table(path) is None  # chưa duyệt: tắt
    path.write_text(json.dumps(TABLE, ensure_ascii=False), encoding="utf-8")
    assert load_skill_table(path) == SKILLS


def test_center_uses_the_approved_table_and_logs_its_version(center, settings, commander):
    text = "Cứu với, sạt lở đất vùi một phần nhà em ở thôn Phú Thứ xã Tây Hòa, 3 người kẹt bên trong"
    iid = center.ingest(text, Channel.ZALO, sender_kind=SenderKind.NAN_NHAN).incident_id
    path = settings.data_dir / "reference" / "dispatch_skills.json"

    path.write_text(json.dumps({**TABLE, "approved_by": None}, ensure_ascii=False), encoding="utf-8")
    first = center.propose_dispatch(commander)  # bảng chưa duyệt: như GĐ0, đội có tầm với nhận việc
    assert iid in {a["incident_id"] for a in first["assignments"]}
    entry = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1]
    assert entry.payload["skills_table"] is None
    center.decide_plan(first["plan_id"], _reject_all(first), commander)

    path.write_text(json.dumps(TABLE, ensure_ascii=False), encoding="utf-8")
    second = center.propose_dispatch(commander)  # đội tổng hợp của kiểm thử không có kỹ năng sạt lở
    assert second["assignments"] == []
    assert second["unassigned_reasons"][iid] == "THIEU_KY_NANG"
    entry = [e for e in center.ledger if e.action == "PLAN:DE_XUAT"][-1]
    assert entry.payload["skills_table"] == "skills-test-1"


def _reject_all(_plan):
    from cuunan.service import PlanDecision

    return PlanDecision(approve=[], note="kiểm thử: không duyệt lệnh nào, đề xuất lại")


def test_shipped_table_is_approved_and_uses_known_skills():
    """Bảng T025 nạp được, Vai A đã duyệt ngày 19/12/2026 (nên bộ giải dùng), và mọi tên kỹ năng có ở ít nhất một đội:
    gõ sai tên là bắt được."""
    from pathlib import Path

    ref = Path(__file__).resolve().parents[2] / "data" / "reference"
    table = SkillTable.model_validate(json.loads((ref / "dispatch_skills.json").read_text(encoding="utf-8")))
    assert table.approved
    assert (table.approved_by, str(table.approved_on)) == ("vai_a", "2026-12-19")
    assert load_skill_table(ref / "dispatch_skills.json") == table
    known = {
        s for t in json.loads((ref / "teams.json").read_text(encoding="utf-8"))["teams"] for s in t["skills"]
    }
    named = {s for r in table.rules for s in r.require_any + r.prefer_any}
    assert named <= known, named - known


# --- Đội vừa báo "Không tiếp cận được" xếp sau đội khác, không bị loại (F14, trường hợp biên) ----------------------------
def test_team_that_could_not_get_through_yields_to_another_team():
    house = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET])
    far = BOAT.model_copy(update={"team_id": "ca-no-xa", "lat": BOAT.lat + 0.05})
    assert _team(plan_dispatch([house], [BOAT, far], T0), house) == BOAT.team_id
    failed = frozenset({(BOAT.team_id, house.incident_id)})
    assert _team(plan_dispatch([house], [BOAT, far], T0, failed=failed), house) == "ca-no-xa"


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_the_only_team_is_still_proposed_after_it_could_not_get_through(monkeypatch, fallback):
    """Một xã có thể chỉ có một đội: loại hẳn đội đó là bỏ mặc người kẹt."""
    if fallback:
        monkeypatch.setattr(
            solver, "_solve_vroom", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("giả lập"))
        )
    house = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET])
    failed = frozenset({(BOAT.team_id, house.incident_id)})
    plan = plan_dispatch([house], [BOAT], T0, failed=failed)
    assert _team(plan, house) == BOAT.team_id
    assert plan.unassigned == []


def test_yielding_never_costs_another_p1_its_team():
    """Đội X không tới được nhà A. Đội Y chỉ chở nổi một nhà. Nhà B vẫn phải có đội, kể cả khi A phải giao lại cho X."""
    a = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET], people=4)
    b = _case("P1", 12.952, 109.272, [H.NUOC_DANG, H.MAC_KET], people=4)
    x = BOAT.model_copy(update={"team_id": "x", "capacity": 4})
    y = BOAT.model_copy(update={"team_id": "y", "capacity": 4, "lat": BOAT.lat + 0.02})
    plan = plan_dispatch([a, b], [x, y], T0, failed=frozenset({("x", a.incident_id)}))
    assert plan.unassigned == []
    assert (_team(plan, a), _team(plan, b)) == ("y", "x")


def test_failed_team_yields_before_skill_preference():
    """Đội có kỹ năng ưu tiên vừa không tới được: nhường đội đủ kỹ năng khác, không giữ ưu tiên cho đội đã hỏng."""
    newborn = _case("P1", 12.951, 109.271, [H.NUOC_DANG, H.MAC_KET], [V.TRE_SO_SINH])
    failed = frozenset({(MEDIC_BOAT.team_id, newborn.incident_id)})
    plan = plan_dispatch([newborn], [BOAT, MEDIC_BOAT], T0, skills=SKILLS, failed=failed)
    assert _team(plan, newborn) == BOAT.team_id


# ------------------------------------------------------------------ AC-F14-15: tách sự vụ đông người (T023, T027)
# Thiết kế Vai A duyệt 18/12/2026: một lệnh chính chạy máy trạng thái; đội thêm là đội hỗ trợ ở danh sách riêng, mỗi lệnh
# ghi số người đội đó chở. Ba đội đường bộ cùng phía bắc sự vụ, gần dần theo thứ tự 20, 12, 8.
T20 = TEAM.model_copy(update={"team_id": "doi-20", "mode": TeamMode.DUONG_BO, "capacity": 20})
T12 = TEAM.model_copy(update={"team_id": "doi-12", "mode": TeamMode.DUONG_BO, "capacity": 12, "lat": 12.96})
T8 = TEAM.model_copy(update={"team_id": "doi-8", "mode": TeamMode.DUONG_BO, "capacity": 8, "lat": 12.97})
CAP = {t.team_id: t.capacity for t in (T20, T12, T8)}


def _no_vroom(monkeypatch, fallback):
    if fallback:
        monkeypatch.setattr(
            solver, "_solve_vroom", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("giả lập"))
        )


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_large_household_split_across_teams(monkeypatch, fallback):
    _no_vroom(monkeypatch, fallback)
    big = _inc("P1", 12.951, 109.271, people=60)
    plan = plan_dispatch([big], [T20, T12, T8], T0)
    [main] = plan.assignments
    support = plan.support_assignments
    assert main.team_id == "doi-20"
    assert [s.team_id for s in support] == ["doi-12", "doi-8"]  # đội tới sớm hơn đi trước
    assert all(s.incident_id == big.incident_id for s in support)
    orders = [main, *support]
    # Không lệnh nào chở quá sức chứa của đội nhận lệnh; mọi lệnh vẫn ghi số người thật của sự vụ (không cắt).
    assert all(o.people_carried is not None and o.people_carried <= CAP[o.team_id] for o in orders)
    assert sum(o.people_carried or 0 for o in orders) == 40
    assert all(o.people_total == 60 for o in orders)
    # Phần còn thiếu ghi rõ trên lệnh chính; lệnh hỗ trợ không mang cảnh báo riêng.
    assert main.capacity_warning == "còn thiếu 20 người: 60 người, 3 đội chở 40"
    assert all(s.capacity_warning is None for s in support)
    assert not plan.unassigned


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_split_stops_once_everyone_fits(monkeypatch, fallback):
    _no_vroom(monkeypatch, fallback)
    big = _inc("P1", 12.951, 109.271, people=30)
    plan = plan_dispatch([big], [T20, T12, T8], T0)
    [main] = plan.assignments
    [extra] = plan.support_assignments
    assert (main.team_id, main.people_carried) == ("doi-20", 20)
    assert (extra.team_id, extra.people_carried) == ("doi-12", 10)
    assert main.capacity_warning is None


@pytest.mark.parametrize("fallback", [False, True], ids=["vroom", "du-phong"])
def test_split_never_takes_the_team_of_another_p1(monkeypatch, fallback):
    """Mọi P1 có đội trước, rồi mới tách: đội duy nhất với tới P1 kia không bị lấy làm đội hỗ trợ."""
    _no_vroom(monkeypatch, fallback)
    big = _inc("P1", 12.951, 109.271, people=60)
    # Tầm với 50 km. P1 nhỏ ở xa phía bắc: chỉ "doi-bac" (cách nó ~44 km) với tới. "doi-bac" lại gần sự vụ đông người
    # hơn đội 8 (~17 km so với ~28 km), nên nếu tách trước khi mọi P1 có đội thì nó bị lấy làm đội hỗ trợ.
    small = _inc("P1", 13.50, 109.271, people=2)
    north = T12.model_copy(update={"team_id": "doi-bac", "lat": 13.10})
    south8 = T8.model_copy(update={"lat": 12.70})
    plan = plan_dispatch([big, small], [T20, south8, north], T0, max_km=50)
    assert _team(plan, big) == "doi-20"
    assert _team(plan, small) == "doi-bac"
    assert [s.team_id for s in plan.support_assignments] == ["doi-8"]


def test_household_that_fits_is_never_split():
    small = _inc("P1", 12.951, 109.271, people=15)
    plan = plan_dispatch([small], [T20, T12, T8], T0)
    assert plan.support_assignments == []
    assert plan.assignments[0].people_carried is None  # chỉ ghi khi sự vụ được tách


def test_without_a_spare_team_the_gd0_warning_stays():
    """Không còn đội rảnh để tách: giữ cảnh báo GĐ0 (AC-F14-10), không tách."""
    big = _inc("P1", 12.951, 109.271, people=60)
    plan = plan_dispatch([big], [T20], T0)
    assert plan.support_assignments == []
    assert plan.assignments[0].capacity_warning == "cần nhiều chuyến hoặc nhiều đội: 60 người, đội chở 20"


def test_split_keeps_every_team_an_unserved_p1_could_use():
    """Lưới an toàn của ``_support``: P1 còn chưa có đội thì mọi đội với tới nó được để dành, không đem đi hỗ trợ."""
    big = _inc("P1", 12.951, 109.271, people=60)
    waiting = _inc("P1", 12.96, 109.28, people=2)
    screened = solver._Screened(
        jobs=[big, waiting],
        reach={big.incident_id: {"doi-20", "doi-12", "doi-8"}, waiting.incident_id: {"doi-12"}},
        reasons={},
        qualified={},
    )
    main = solver._order(big, T20, 5.0)
    [kept], support = solver._support([main], screened, [T20, T12, T8], solver._travel())
    assert [s.team_id for s in support] == ["doi-8"]
    assert kept.capacity_warning == "còn thiếu 32 người: 60 người, 2 đội chở 28"


def test_team_that_could_not_get_through_is_not_sent_as_support():
    big = _inc("P1", 12.951, 109.271, people=60)
    failed = frozenset({("doi-12", big.incident_id)})
    plan = plan_dispatch([big], [T20, T12, T8], T0, failed=failed)
    assert [s.team_id for s in plan.support_assignments] == ["doi-8"]
