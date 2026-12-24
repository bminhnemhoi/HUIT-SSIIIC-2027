"""F23 User Story 6 (GĐ1): so sánh với luật "đội gần nhất" (T033, T034, T035, T036; AC-F23-04, AC-F23-15).

Phần lớn kiểm thử dùng một mạng đường năm nút dựng ở đây, để biết trước đáp án. Kiểm thử không khẳng định bên nào thắng
trên bộ kịch bản thật: số đo nằm ở ``eval/routing/BAO-CAO.md``, kiểm thử chỉ giữ cho cách đo đúng. Dữ liệu tổng hợp.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import time
from pathlib import Path

import pytest

from cuunan.dispatch import plan_dispatch
from cuunan.dispatch.flood import prefetch_routes
from cuunan.dispatch.solver import SERVICE_S, _travel_s
from cuunan.domain.enums import TeamMode
from cuunan.replay import routing_compare as rc
from cuunan.replay.road_graph import RoadGraphRouter
from tests.test_road_graph import CUT_AB, CUT_BC, EDGES, NODES

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "eval" / "routing" / "kich-ban-duong-ngap.yaml"
FAR = [(109.30, 13.20), (109.31, 13.20), (109.31, 13.21), (109.30, 13.21), (109.30, 13.20)]
ZONES = {"DUT-AB": CUT_AB, "DUT-BC": CUT_BC, "XA": FAR}


@pytest.fixture(autouse=True)
def _few_resamples(monkeypatch):
    monkeypatch.setattr(rc, "RESAMPLES", 200)


def _team(tid, mode, node, capacity=8, skills=()):
    lat, lon = NODES[node]
    return {
        "ma": tid,
        "phuong_tien": mode,
        "suc_cho": capacity,
        "ky_nang": list(skills),
        "lat": lat,
        "lon": lon,
    }


def _need(iid, level, u, node, people=2, north=0.0, hazards=("mac_ket",)):
    lat, lon = NODES[node]
    return {
        "ma": iid,
        "muc": level,
        "u": u,
        "so_nguoi": people,
        "nguy_hiem": list(hazards),
        "lat": lat + north,
        "lon": lon,
    }


def _scene(code, zones, teams, needs, group=rc.RANDOM_GROUP):
    return {"ma": code, "nhom": group, "ten": code, "vung_chan": zones, "doi": teams, "su_vu": needs}


# Xe gần nhất (ở a) bị đường đứt chặn, phải vòng phía bắc; xe ở e xa hơn theo đường thẳng nhưng tới sớm hơn.
WRONG_BANK = _scene(
    "K1",
    ["DUT-AB"],
    [_team("xe-gan", "duong_bo", "a"), _team("xe-xa", "duong_bo", "e")],
    [_need("sv-1", "P1", 90, "b")],
)
# Không đoạn nào đứt. Xe ở b gần cả hai sự vụ; đưa nó cho sv-2 thì sv-1 chậm hơn nhưng tổng ngắn hơn.
ONE_TEAM_WANTED_TWICE = _scene(
    "K2",
    ["XA"],
    [_team("xe-1", "duong_bo", "b"), _team("xe-2", "duong_bo", "d")],
    [_need("sv-1", "P1", 90, "a"), _need("sv-2", "P1", 80, "c")],
)
# Hai đoạn đứt cô lập điểm b, không có ca nô: không đội nào tới được.
CUT_OFF = _scene(
    "K3",
    ["DUT-AB", "DUT-BC"],
    [_team("xe-1", "duong_bo", "a"), _team("xe-2", "duong_bo", "c")],
    [_need("sv-1", "P1", 95, "b"), _need("sv-2", "P2", 50, "d")],
    group=rc.HAND_GROUP,
)


def _write(folder: Path, *scenes) -> Path:
    network = {"phien_ban": "thu-1", "nut": {k: list(v) for k, v in NODES.items()}, "doan": EDGES}
    (folder / "mang.json").write_text(json.dumps(network), encoding="utf-8")
    features = [
        {
            "type": "Feature",
            "properties": {"zone_id": z, "source": "synthetic"},
            "geometry": {"type": "Polygon", "coordinates": [[list(p) for p in ring]]},
        }
        for z, ring in ZONES.items()
    ]
    zones = {"type": "FeatureCollection", "name": "vung-thu", "features": features}
    (folder / "vung.geojson").write_text(json.dumps(zones), encoding="utf-8")
    body = {
        "phien_ban": "thu-kb",
        "mang_duong": "mang.json",
        "vung_chan": "vung.geojson",
        "kich_ban": list(scenes),
    }
    path = folder / "kich-ban.yaml"
    path.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")  # JSON là YAML hợp lệ
    return path


def _compare(folder: Path, *scenes) -> list[rc.SceneResult]:
    suite = rc.load_suite(_write(folder, *scenes))
    router = RoadGraphRouter.load(suite.network_path)
    return [rc.compare(s, router, None) for s in suite.scenes]


def _report(folder: Path, *scenes) -> str:
    path = _write(folder, *scenes)
    return rc.run(path, folder / "khong-co.json", stamp="24/12/2026, commit thu", command="lenh thu")


def test_both_policies_are_timed_on_the_dry_road_of_the_chosen_team(tmp_path):
    [r] = _compare(tmp_path, WRONG_BANK)
    a, d = r.outcomes["A"]["K1/sv-1"], r.outcomes["D"]["K1/sv-1"]
    assert (a.team_id, d.team_id) == ("xe-gan", "xe-xa")
    router = RoadGraphRouter(NODES, EDGES, version="thu")
    around = router.route(NODES["a"], NODES["b"], exclude=[CUT_AB]).seconds / 60
    straight = _travel_s(NODES["a"], NODES["b"], TeamMode.DUONG_BO) / 60
    assert a.minutes == pytest.approx(around, abs=0.02)  # đường vòng thật, không phải ước lượng của luật
    assert a.minutes > 3 * straight
    assert d.minutes == pytest.approx(
        router.route(NODES["e"], NODES["b"], exclude=[CUT_AB]).seconds / 60, abs=0.02
    )
    # Bỏ qua vùng ngập thì bộ giải cũng chọn nhầm đội; biết vùng ngập thì luật gần nhất cũng chọn đúng.
    assert r.outcomes["C"]["K1/sv-1"].team_id == "xe-gan"
    assert r.outcomes["B"]["K1/sv-1"].team_id == "xe-xa"


def test_report_has_p95_for_both_policies(tmp_path):
    results = _compare(tmp_path, WRONG_BANK, ONE_TEAM_WANTED_TWICE)
    text = _report(tmp_path, WRONG_BANK, ONE_TEAM_WANTED_TWICE)
    head = next(line for line in text.splitlines() if line.startswith("| Chỉ số | A."))
    assert [c.strip()[:2] for c in head.split("|")[2:-1]] == ["A.", "B.", "C.", "D."]
    for title, values in (
        ("p95 có trần 240 phút", rc.capped),
        ("p95 của sự vụ tới tận nơi (phút)", rc.reached),
    ):
        row = next(line for line in text.splitlines() if line.startswith(f"| {title} |"))
        got = [c.strip() for c in row.split("|")[2:-1]]
        assert got == [rc._num(rc.quantile(values(results, p), 0.95)) for p in rc.POLICIES]
        assert got[0] != got[3]


def test_report_states_sources_unreachable_and_labels(tmp_path):
    text = _report(tmp_path, WRONG_BANK, ONE_TEAM_WANTED_TWICE, CUT_OFF)
    digests = rc.load_suite(tmp_path / "kich-ban.yaml").digests
    assert set(digests) == {"kich-ban.yaml", "mang.json", "vung.geojson"}
    for name, digest in digests.items():
        [row] = [line for line in text.splitlines() if line.startswith("| ") and f"`{name}`" in line]
        assert digest in row
    assert "mang-duong-tong-hop:thu-1" in text
    assert text.count("dữ liệu tổng hợp") >= 2  # mạng đường và vùng ngập
    # số sự vụ không tới được của từng cách, và sự vụ không ai tới được
    unreachable = next(
        line for line in text.splitlines() if line.startswith("| Giao cho đội không tới được |")
    )
    assert len(unreachable.split("|")) == 2 + 5
    lost = text.split("## Sự vụ không đội nào tới tận nơi được")[1]
    assert lost.strip().startswith("1 sự vụ")
    assert "| K3/sv-1 | xe-1 không tới được | chưa giao đội nào |" in lost
    # ca chậm hơn được nêu ra, không giấu
    slow = text.split("## Ca mà phương án của hệ thống chậm hơn đội gần nhất")[1].split("\n## ")[0]
    assert slow.strip().startswith("1 trên 5 sự vụ")
    assert "| K2/sv-1 | P1 | xe-1, " in slow
    # mọi mục có số đều nói số đo ở đâu và chưa phải kết quả trên tập giữ riêng
    for section in text.split("\n## ")[1:]:
        title = section.splitlines()[0]
        if "| " in section and title not in ("Nguồn và phiên bản",):
            assert "[Đã đo: 24/12/2026, commit thu, kịch bản tổng hợp thu-kb]" in section, title
            assert "[Mục tiêu]" in section, title


def test_boats_wait_at_each_stop_and_match_the_plan(tmp_path):
    scene = _scene(
        "K4",
        ["XA"],
        [_team("ca-no-1", "ca_no", "a")],
        [_need("sv-1", "P1", 90, "b"), _need("sv-2", "P2", 50, "c"), _need("sv-3", "P2", 45, "e")],
    )
    [r] = _compare(tmp_path, scene)
    hops = [("a", "b"), ("b", "c"), ("c", "e")]
    clock, want = 0, []
    for x, y in hops:
        clock += _travel_s(NODES[x], NODES[y], TeamMode.CA_NO)
        want.append(clock / 60)
        clock += SERVICE_S
    for policy in rc.POLICIES:
        got = [r.outcomes[policy][f"K4/sv-{k}"].minutes for k in (1, 2, 3)]
        assert got == pytest.approx(want), policy


def test_nearest_rule_gets_the_same_limits_as_the_solver(tmp_path):
    needs = [
        _need(f"sv-{k}", "P1" if k == 5 else "P2", 90 if k == 5 else 60 - k, "b", 3) for k in range(1, 6)
    ]
    scene = _scene("K5", ["XA"], [_team("xe-1", "duong_bo", "b"), _team("ca-no-1", "ca_no", "c")], needs)
    [s] = rc.load_suite(_write(tmp_path, scene)).scenes
    orders = rc.nearest_team(s, None)
    assert orders["xe-1"] == ["K5/sv-5"]  # P1 trước mọi P2; đội xe chỉ một điểm
    assert orders["ca-no-1"] == ["K5/sv-1", "K5/sv-2"]  # tám chỗ: hai lần ba người, không phải ba lần


def test_nearest_rule_counts_the_time_a_team_is_busy(tmp_path):
    needs = [_need("sv-1", "P1", 95, "b"), _need("sv-2", "P1", 85, "b", north=0.001)]
    scene = _scene("K6", ["XA"], [_team("ca-no-1", "ca_no", "b"), _team("ca-no-2", "ca_no", "c")], needs)
    [s] = rc.load_suite(_write(tmp_path, scene)).scenes
    # ca-no-1 ở sát sv-2 nhưng bận 15 phút ở sv-1; ca-no-2 cách 2,2 km (15 phút) vẫn không tới sớm hơn 15 phút rưỡi
    assert rc.nearest_team(s, None) == {"ca-no-1": ["K6/sv-1"], "ca-no-2": ["K6/sv-2"]}


def test_stopping_at_the_water_is_not_reaching_the_person(tmp_path):
    scene = _scene(
        "K7",
        ["DUT-AB"],
        [_team("xe-1", "duong_bo", "a")],
        [{**_need("sv-1", "P1", 90, "a"), "lon": 109.11}, _need("sv-2", "P2", 50, "d")],
    )
    [r] = _compare(tmp_path, scene)
    assert r.outcomes["D"]["K7/sv-1"].status == "toi_mep"
    assert r.hopeless == {"K7/sv-1"}
    assert rc.reached([r], "D") == []
    assert rc.capped([r], "D") == [rc.CAP_MIN]  # chỉ sv-2 vào p95; nó chưa có đội nên tính trần


def test_a_missed_case_costs_the_cap_not_silence(tmp_path):
    scene = _scene(
        "K8",
        ["XA"],
        [_team("xe-1", "duong_bo", "b")],
        [_need("sv-1", "P1", 90, "a"), _need("sv-2", "P2", 50, "c")],
    )
    [r] = _compare(tmp_path, scene)
    assert sorted(rc.capped([r], "D"))[-1] == rc.CAP_MIN
    assert len(rc.reached([r], "D")) == 1


def test_a_team_left_without_an_order_is_noticed(tmp_path):
    [r] = _compare(tmp_path, WRONG_BANK)
    assert r.idle_sooner == {"A": ["K1/sv-1"], "B": [], "C": ["K1/sv-1"], "D": []}


def test_summary_claims_a_winner_only_when_the_interval_excludes_zero(tmp_path):
    same = _scene("K9", ["XA"], [_team("xe-1", "duong_bo", "a")], [_need("sv-1", "P1", 90, "b")])
    faster, equal = _compare(tmp_path, WRONG_BANK, same)
    assert any("phương án của hệ thống nhanh hơn" in line for line in rc._brief([faster], ""))
    mixed = "\n".join(rc._brief([faster, equal, equal], ""))
    assert "chưa cho phép kết luận bên nào hơn" in mixed
    assert "nhanh hơn" not in mixed


def test_plans_that_change_between_runs_are_disclosed(tmp_path, monkeypatch):
    [steady] = _compare(tmp_path, WRONG_BANK)
    assert not steady.unstable
    assert "không đổi ở kịch bản nào" in rc._repeat_note([steady])

    real, calls = rc.solver_orders, []

    def flips(scene, skills, flood):
        calls.append(1)
        orders, version = real(scene, skills, flood)
        return ({} if len(calls) == 5 else orders), version  # lần giải thứ năm ra phương án khác

    monkeypatch.setattr(rc, "solver_orders", flips)
    [shaky] = _compare(tmp_path, WRONG_BANK)
    assert shaky.unstable
    assert "(K1)" in rc._repeat_note([shaky])


def test_difference_resamples_whole_scenarios(tmp_path):
    results = _compare(tmp_path, WRONG_BANK, ONE_TEAM_WANTED_TWICE)
    mean = rc.STATISTICS["Trung bình có trần (phút)"]
    point, low, high = rc.difference(results, mean, "A", "D")
    assert point == pytest.approx(mean(results, "D") - mean(results, "A"))
    assert low <= point <= high
    assert low < high
    assert rc.difference(results, mean, "A", "A") == (0.0, 0.0, 0.0)


def test_quantile_interpolates():
    assert rc.quantile([10.0], 0.95) == 10.0
    assert rc.quantile([4.0, 1.0, 3.0, 2.0], 0.5) == 2.5
    assert rc.quantile(list(range(101)), 0.95) == 95


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"vung_chan": ["KHONG-CO"]}, "vùng chặn"),
        ({"vung_chan": []}, "vùng chặn"),
        ({"doi": [_team("bo-1", "di_bo", "a")]}, "đi bộ"),
        ({"su_vu": [_need("sv-1", "P1", 90, "b", people=9)]}, "tách sự vụ"),
    ],
    ids=["vung-la", "khong-vung", "di-bo", "qua-dong"],
)
def test_scenes_the_comparison_cannot_measure_are_refused(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        rc.load_suite(_write(tmp_path, {**WRONG_BANK, **change}))


# ------------------------------------------------------------------ bộ kịch bản thật (T036)


def test_scenario_file_covers_the_required_situations():
    suite = rc.load_suite(SCENARIOS)
    codes = [s.code for s in suite.scenes]
    assert len(codes) == len(set(codes)) >= 10
    assert {s.group for s in suite.scenes} == {rc.RANDOM_GROUP, rc.HAND_GROUP}
    zones = json.loads(
        (ROOT / "data/reference/closures/vung-chan-tong-hop.geojson").read_text(encoding="utf-8")
    )
    assert zones["synthetic"] is True
    assert {f["properties"]["source"] for f in zones["features"]} == {"synthetic"}
    router = RoadGraphRouter.load(suite.network_path)
    by_code = {s.code: s for s in suite.scenes}

    def pair(code, team, need):
        s = by_code[code]
        wet = prefetch_routes(router, s.layer, s.teams, s.incidents)
        return (team, f"{code}/{need}") in wet.unreachable, wet.legs.get((team, f"{code}/{need}"))

    # T04: P1 trong thôn bị cô lập, không ca nô, không xe nào tới được
    assert all(t.mode == TeamMode.DUONG_BO for t in by_code["T04"].teams)
    assert by_code["T04"].incidents[0].triage.category == "P1"
    assert all(pair("T04", t.team_id, "sv-1") == (True, None) for t in by_code["T04"].teams)
    # T06: sự vụ trong vùng ngập, xe dừng ở mép
    assert pair("T06", "xe-1", "sv-1")[1].access_point_only


def test_scenarios_are_rebuilt_byte_for_byte(tmp_path, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("brs", ROOT / "data/tools/build_routing_scenarios.py")
    build = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build)
    names = {n: getattr(build, n) for n in ("NETWORK", "SCENARIOS", "ARRIVAL", "CLOSURES")}
    for name, path in names.items():
        monkeypatch.setattr(build, name, tmp_path / path.name)
    build.main()
    for path in names.values():
        want = path.read_text(encoding="utf-8")
        assert (tmp_path / path.name).read_text(encoding="utf-8") == want, path.name


def test_first_call_of_a_solver_is_not_counted_as_solving_time(tmp_path):
    """``eval/arrival_compare.py``: bộ giải cũ luôn chạy trước, nên lần gọi đầu gánh cả việc nạp thư viện. Tính nó vào thời
    gian giải thì "lâu nhất" của bộ giải cũ xấu đi mà không phải do cách giải."""
    spec = importlib.util.spec_from_file_location("arrival_compare", ROOT / "eval" / "arrival_compare.py")
    tool = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = tool
    spec.loader.exec_module(tool)
    path = _write(tmp_path, WRONG_BANK, ONE_TEAM_WANTED_TWICE)
    suite = rc.load_suite(path)
    calls = []

    def loads_on_first_call(*args, **kwargs):
        calls.append(1)
        if len(calls) == 1:
            time.sleep(1.0)
        return plan_dispatch(*args, **kwargs)

    rows = tool.compare_all(suite, RoadGraphRouter.load(suite.network_path), None, loads_on_first_call)
    assert [len(r.seconds["cu"]) for r in rows] == [tool.SOLVES] * 2
    assert max(x for r in rows for x in r.seconds["cu"]) < 0.9
