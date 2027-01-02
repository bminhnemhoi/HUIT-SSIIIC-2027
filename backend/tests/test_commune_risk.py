"""F22: lớp nguy cơ theo xã (data-model mục 1-8, contracts/commune-risk-api.md, contracts/commune-risk-function.md).

Kiểm thử gom từ T002, T004, T010, T016, T017, T022 (Vai E, Vai C) ở phạm vi cần để các việc Vai B (T003, T007, T014,
T015, T019, T024) có kiểm. Số trong các tệp lớp ở đây là dữ liệu tổng hợp cho kiểm thử, không phải dự báo.
"""

from __future__ import annotations

import copy
import csv
import importlib.util
import json
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import ModuleType

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from cuunan.api import main as api
from cuunan.config import Settings
from cuunan.dispatch import plan_dispatch
from cuunan.domain.enums import Channel, Hazard, IncidentState, Priority, TeamMode, Vulnerable, WaterTrend
from cuunan.domain.models import CommuneRiskEntry, CommuneRiskScore, CommuneRiskSnapshot, Team
from cuunan.fusion.rain import RainCache
from cuunan.geo.risk_layer import band_of, load_risk_layer
from cuunan.replay import ReplayRunner, load_scenario
from cuunan.service import CommandCenter
from cuunan.triage.commune_risk import count_open, score_for
from cuunan.triage.scoring import WEIGHTS, triage
from tests.conftest import TZ, Clock
from tests.durable_tools import durable, kill
from tests.intake_helpers import deliver
from tests.test_dispatch import _inc as _ranked
from tests.test_triage import _inc as _bare_incident

REPO = Path(__file__).resolve().parents[2]
REF = REPO / "data" / "reference"
STATIC = REF / "commune_risk_static.json"
EXPOSURE = REF / "commune_exposure_s1.csv"
RAIN = REF / "rainfall_s1_tong_hop.json"
COMPUTED = REF / "commune_risk_s1_tong_hop.json"
S1_CODES = {"22015", "22081", "22111", "22147", "22165", "22240", "22250", "22261", "22276", "22285", "22319"}
VALID_FROM = datetime(2025, 11, 19, 18, 0, tzinfo=TZ)
VALID_TO = datetime(2025, 11, 21, 6, 0, tzinfo=TZ)

# Tin không có luật tính mạng, nước đang rút: R theo xu hướng nước là 0,1 (AC-F22-13, AC-F22-24)
RECEDING = (
    "nha o xa Hoa Thinh huyen Tay Hoa Phu Yen, nuoc dang rut roi, can them gao va nuoc uong cho 3 nguoi"
)
LIFE = "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa"


def _computed(**over: object) -> dict:
    layer = {
        "version": "kiem-thu-2026.12.16",
        "kind": "da_tinh",
        "source": "tổng hợp cho kiểm thử",
        "license": "CC-BY-4.0",
        "attribution": "Dữ liệu tổng hợp cho kiểm thử, không phải dự báo",
        "data_time": VALID_FROM.isoformat(),
        "valid_from": VALID_FROM.isoformat(),
        "valid_to": VALID_TO.isoformat(),
        "province": "Đắk Lắk",
        "entries": [
            {"commune_code": "22276", "commune_name": "Xã Hòa Thịnh", "old_names": ["Xã Hòa Thịnh, huyện Tây Hòa"],
             "lat": 12.8896, "lon": 109.257, "p": 0.8, "p_kind": "xap_xi", "e": 1.0},
            {"commune_code": "22285", "commune_name": "Xã Hòa Mỹ", "lat": 12.8858, "lon": 109.158,
             "p": 0.6, "p_kind": "xap_xi", "e": 0.5},
            {"commune_code": "22250", "commune_name": "Xã Sơn Thành", "lat": 12.9447, "lon": 109.083,
             "no_data": True},
        ],
    }  # fmt: skip
    layer.update(over)
    return layer


def _write(path: Path, layer: dict) -> Path:
    path.write_text(json.dumps(layer, ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture(scope="module")
def valid_codes() -> frozenset[str]:
    from cuunan.geo import AdminResolver

    return frozenset(AdminResolver(["Đắk Lắk"]).area.commune_radius_m)


# ------------------------------------------------------------------ T002, T003: hợp đồng
def test_static_file_is_a_valid_illustration():
    snap = CommuneRiskSnapshot.model_validate_json(STATIC.read_text(encoding="utf-8"))
    assert snap.kind == "minh_hoa"
    assert {e.commune_code for e in snap.entries} == S1_CODES
    assert all(e.level is not None and e.p is None for e in snap.entries)
    assert "không phải dự báo" in snap.attribution


@pytest.mark.parametrize(
    ("entry", "kind"),
    [
        ({"level": 0.5, "p": 0.5, "p_kind": "xap_xi", "e": 0.5}, "minh_hoa"),  # minh họa không mang p, e
        ({"p": 0.5}, "da_tinh"),  # đã tính thì đủ p, p_kind, e, hoặc no_data
        ({"level": 0.5}, "da_tinh"),  # đã tính không mang mức minh họa
        ({"no_data": True, "p": 0.5, "p_kind": "xap_xi", "e": 0.5}, "da_tinh"),
    ],
)
def test_entry_shape_follows_layer_kind(entry, kind):
    base = {"commune_code": "22276", "commune_name": "Xã Hòa Thịnh", "lat": 12.8896, "lon": 109.257}
    layer = _computed(kind=kind, entries=[base | entry])
    with pytest.raises(ValidationError):
        CommuneRiskSnapshot.model_validate(layer)


def test_snapshot_rejects_duplicate_codes_and_reversed_validity():
    layer = _computed()
    layer["entries"].append(copy.deepcopy(layer["entries"][0]))
    with pytest.raises(ValidationError, match="trùng"):
        CommuneRiskSnapshot.model_validate(layer)
    with pytest.raises(ValidationError, match="valid_from"):
        CommuneRiskSnapshot.model_validate(
            _computed(valid_from=VALID_TO.isoformat(), valid_to=VALID_FROM.isoformat())
        )


def test_entry_outside_vietnam_rejected():
    with pytest.raises(ValidationError):
        CommuneRiskEntry(commune_code="22276", commune_name="Xã Hòa Thịnh", lat=1.0, lon=1.0, level=0.5)


# ------------------------------------------------------------------ T002, T004, T007: bộ nạp có kiểm (AC-F22-06)
def test_snapshot_rejects_score_outside_unit_interval(tmp_path, valid_codes):
    layer = _computed()
    layer["entries"][0]["p"] = 1.4
    res = load_risk_layer(_write(tmp_path / "l.json", layer), valid_codes)
    assert res.status == "tu_choi"
    assert res.snapshot is None
    assert "22276" in res.reason_vi
    assert "1,4" in res.reason_vi


def test_snapshot_rejects_commune_outside_province(tmp_path, valid_codes):
    layer = _computed()
    layer["entries"][1]["commune_code"] = "00004"  # Hà Nội: ngoài tỉnh hoạt động
    res = load_risk_layer(_write(tmp_path / "l.json", layer), valid_codes)
    assert res.status == "tu_choi"
    assert "00004" in res.reason_vi


@pytest.mark.parametrize("missing", ["version", "data_time"])
def test_snapshot_requires_version_and_data_time(tmp_path, valid_codes, missing):
    layer = _computed()
    del layer[missing]
    res = load_risk_layer(_write(tmp_path / "l.json", layer), valid_codes)
    assert res.status == "tu_choi"
    assert missing in res.reason_vi


def test_broken_or_missing_file_never_raises(tmp_path, valid_codes):
    (tmp_path / "hong.json").write_text("{ không phải json", encoding="utf-8")
    assert load_risk_layer(tmp_path / "hong.json", valid_codes).status == "tu_choi"
    assert load_risk_layer(tmp_path / "khong-co.json", valid_codes).status == "khong_co"


def test_content_hash_is_computed_not_read(tmp_path, valid_codes):
    a = load_risk_layer(_write(tmp_path / "a.json", _computed(content_hash="gia-mao")), valid_codes)
    assert a.status == "tu_choi"  # trường lạ: băm do bộ nạp tính, không đọc từ tệp
    b = load_risk_layer(_write(tmp_path / "b.json", _computed()), valid_codes)
    c = load_risk_layer(_write(tmp_path / "c.json", _computed(source="nguồn khác")), valid_codes)
    assert b.snapshot is not None
    assert c.snapshot is not None
    assert len(b.snapshot.content_hash) == 64
    assert b.snapshot.content_hash == c.snapshot.content_hash  # băm theo các dòng, không theo thông tin chung
    layer = _computed()
    layer["entries"][0]["p"] = 0.7
    d = load_risk_layer(_write(tmp_path / "d.json", layer), valid_codes)
    assert d.snapshot is not None
    assert d.snapshot.content_hash != b.snapshot.content_hash


@pytest.mark.parametrize(("x", "band"), [(0.0, "thap"), (0.329, "thap"), (0.33, "trung_binh"), (0.66, "cao")])
def test_band_thresholds(x, band):
    assert band_of(x) == band


# ------------------------------------------------------------------ T012: bảng phơi nhiễm tổng hợp
def test_exposure_table_is_synthetic_and_covers_s1(valid_codes):
    with EXPOSURE.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    codes = [r["commune_code"] for r in rows]
    assert list(rows[0]) == ["commune_code", "e", "basis", "synthetic"]
    assert len(codes) == len(set(codes))
    assert S1_CODES <= set(codes) <= valid_codes
    for r in rows:
        assert 0.0 <= float(r["e"]) <= 1.0, r
        assert "Giả định do AI soạn, chưa ai rà, không phải số đo" in r["basis"], r
        assert r["synthetic"] == "1", r


# ------------------------------------------------------------------ T010, T013: công cụ tính sẵn (AC-F22-01, -08, -11)
def _tool() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "build_commune_risk", REPO / "data" / "tools" / "build_commune_risk.py"
    )
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


tool = _tool()
WINDOWS = [(VALID_FROM + timedelta(hours=h), VALID_FROM + timedelta(hours=h + 6)) for h in range(0, 36, 6)]


def _rain(communes: dict[str, list], *, field: str = "mm", **over: object) -> dict:
    """``communes``: mã xã → sáu giá trị, một cho mỗi khung 6 giờ của cửa sổ S1."""
    return {
        "provider": "nguồn mưa thử",
        "licence": "CC-BY-4.0",
        "attribution": "Câu ghi công của nguồn mưa",
        "cached_at": "2026-12-24T09:00:00+07:00",
        "synthetic": False,
        "communes": {
            code: [
                {"start": a.isoformat(), "end": b.isoformat(), "mm": 0.0, field: v}
                for (a, b), v in zip(WINDOWS, values, strict=False)
            ]
            for code, values in communes.items()
        },
    } | over


def _entry(layer: dict, code: str = "22276") -> dict:
    return next(e for e in layer["entries"] if e["commune_code"] == code)


def test_every_s1_commune_scored_with_version_and_time(valid_codes):
    """AC-F22-01: từ bảng mưa lưu sẵn và bảng phơi nhiễm, mọi xã của S1 có điểm trong [0, 1] kèm phiên bản, thời điểm."""
    layer = tool.build(RAIN, EXPOSURE)
    assert layer == json.loads(COMPUTED.read_text(encoding="utf-8"))  # tệp đã lưu là đúng kết quả của công cụ
    res = load_risk_layer(COMPUTED, valid_codes)
    assert res.status == "ok", res.reason_vi
    snap = res.snapshot
    assert snap is not None
    assert (snap.kind, snap.valid_from, snap.valid_to) == ("da_tinh", VALID_FROM, VALID_TO)
    assert {e.commune_code for e in snap.entries} == valid_codes  # xã nào của tỉnh cũng có dòng
    scored = {c: score_for(snap, c, 0, VALID_FROM) for c in valid_codes}
    assert {c for c, s in scored.items() if s is not None} == S1_CODES
    for s in scored.values():
        if s is not None:
            assert 0.0 <= s.score <= 1.0
            assert (s.snapshot_version, s.data_time) == (snap.version, VALID_FROM)
    # số dựng thì tự nói ra ở cả ba chỗ người đọc thấy: phiên bản (có trong lý do xếp mức), nguồn, câu ghi công
    assert snap.version.startswith("tong-hop-")
    assert "đội dựng" in snap.source
    assert "đội dựng để diễn tập, không phải số đo hay dự báo" in snap.attribution


def test_uncovered_commune_in_built_layer_is_no_data(tmp_path):
    """AC-F22-08: thiếu mưa, thiếu một khung giờ hay thiếu mức phơi nhiễm đều là "chưa có dữ liệu", không phải 0."""
    heavy = [60.0] * 6
    rain = _rain({"22276": heavy, "22285": heavy[:5], "22045": heavy})  # 22045 không có trong bảng phơi nhiễm
    layer = tool.build(_write(tmp_path / "mua.json", rain), EXPOSURE)
    assert (_entry(layer)["p"], _entry(layer)["e"]) == (1.0, 0.8)
    for code in ("22285", "22045", "22015"):
        assert _entry(layer, code)["no_data"] is True, code
        assert not {"p", "p_kind", "e"} & set(_entry(layer, code)), code


@pytest.mark.parametrize(("peak", "p"), [(0, 0.0), (25, 0.0), (30, 0.2), (37.5, 0.5), (50, 1.0), (180, 1.0)])
def test_p_kind_marked_approx_without_ensemble(tmp_path, peak, p):
    """AC-F22-11: mỗi xã một giá trị thì p là đường dốc 25 đến 50 mm trong 6 giờ và mang kiểu "xấp xỉ"."""
    rain = _write(tmp_path / "mua.json", _rain({"22276": [0, 1, peak, 0, 0, 0]}))
    e = _entry(tool.build(rain, EXPOSURE))
    assert (e["p"], e["p_kind"]) == (pytest.approx(p), "xap_xi")


def test_ensemble_p_is_the_share_of_members_over_threshold(tmp_path):
    """Mỗi thành viên tính bằng khung mưa lớn nhất của chính nó; bốn thành viên thì ba thành viên đạt 50 mm."""
    dry = [0.0] * 4
    members = [[50.0, 10.0, 0.0, 49.0], [0.0, 80.0, 0.0, 49.0], [0.0, 0.0, 51.0, 49.0], dry, dry, dry]
    rain = _rain({"22276": members}, field="mm_members")
    e = _entry(tool.build(_write(tmp_path / "mua.json", rain), EXPOSURE))
    assert (e["p"], e["p_kind"]) == (0.75, "tap_du_bao")


def test_rain_outside_validity_does_not_count(tmp_path):
    rain = _rain({"22276": [0.0] * 6})
    after = {
        "start": VALID_TO.isoformat(),
        "end": (VALID_TO + timedelta(hours=6)).isoformat(),
        "mm": 99.0,
    }
    rain["communes"]["22276"].append(after)
    assert _entry(tool.build(_write(tmp_path / "mua.json", rain), EXPOSURE))["p"] == 0.0


def test_real_rain_keeps_its_credit_line_and_changes_the_version(tmp_path):
    """Nguồn mưa thật: câu ghi công chép nguyên văn. Đổi số thì đổi phiên bản, nếu không bộ nạp từ chối tệp mới."""
    first = tool.build(_write(tmp_path / "a.json", _rain({"22276": [30.0] * 6})), EXPOSURE)
    assert "Câu ghi công của nguồn mưa" in first["attribution"]
    assert "giả định của đội" in first["attribution"]  # mức phơi nhiễm vẫn là số dựng
    assert first["license"] == "CC-BY-4.0"
    assert "tong-hop" not in first["version"]
    again = tool.build(_write(tmp_path / "b.json", _rain({"22276": [31.0] * 6})), EXPOSURE)
    assert again["version"] != first["version"]


def _broken(name: str, value: object) -> dict:
    rain = _rain({"22276": [10.0] * 6})
    if name in rain:
        rain[name] = value
    else:
        rain["communes"]["22276"][0][name] = value
    return rain


@pytest.mark.parametrize(
    ("rain", "why"),
    [
        (_broken("mm", -1.0), "lượng mưa"),
        (_broken("mm", float("nan")), "lượng mưa"),
        (_broken("end", (VALID_FROM + timedelta(hours=5)).isoformat()), "6 giờ"),
        (_broken("start", "2025-11-19T18:00:00"), "múi giờ"),
        (_broken("start", WINDOWS[1][0].isoformat()), "6 giờ"),
        (_rain({"00004": [10.0] * 6}), "00004"),
        (_broken("licence", ""), "licence"),
    ],
    ids=["am", "khong-phai-so", "5-gio", "khong-mui-gio", "lech-khung", "xa-ngoai-tinh", "thieu-giay-phep"],
)
def test_bad_rain_table_is_refused(tmp_path, rain, why):
    with pytest.raises(SystemExit, match=why):
        tool.build(_write(tmp_path / "mua.json", rain), EXPOSURE)


def test_repeated_rain_window_is_refused(tmp_path):
    rain = _rain({"22276": [10.0] * 6})
    rain["communes"]["22276"].append(rain["communes"]["22276"][0])
    with pytest.raises(SystemExit, match="chồng"):
        tool.build(_write(tmp_path / "mua.json", rain), EXPOSURE)


@pytest.mark.parametrize(
    ("row", "why"),
    [("22276,1.4,thử,1", "1,4"), ("00004,0.4,thử,1", "00004"), ("22276,0.4,,1", "basis")],
)
def test_bad_exposure_row_is_refused(tmp_path, row, why):
    table = tmp_path / "e.csv"
    table.write_text(f"commune_code,e,basis,synthetic\n{row}\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=why):
        tool.build(_write(tmp_path / "mua.json", _rain({"22276": [10.0] * 6})), table)


def test_made_up_rain_never_lands_on_the_default_path(tmp_path, monkeypatch):
    """commune_risk_s1.json được nạp tự động lúc khởi động: chỉ mưa thật mới được ghi ở đó."""
    monkeypatch.setattr(tool, "REFERENCE", tmp_path)
    made_up = _write(tmp_path / "dung.json", _rain({"22276": [10.0] * 6}, synthetic=True))
    real = _write(tmp_path / "that.json", _rain({"22276": [10.0] * 6}))
    with pytest.raises(SystemExit, match="mưa dựng"):
        tool.main(["--rain", str(made_up), "--out", str(tmp_path / "commune_risk_s1.json")])
    tool.main(["--rain", str(made_up)])
    assert not (tmp_path / "commune_risk_s1.json").exists()
    assert (tmp_path / "commune_risk_s1_tong_hop.json").exists()
    tool.main(["--rain", str(real)])
    first = (tmp_path / "commune_risk_s1.json").read_bytes()
    tool.main(["--rain", str(real)])
    assert (tmp_path / "commune_risk_s1.json").read_bytes() == first  # chạy hai lần ra cùng tệp


def test_made_up_rain_table_loads_but_counts_as_synthetic():
    """Cùng dạng tệp với bộ nạp mưa của F10; nếu có người trỏ CUUNAN_RAINFALL_FILE vào đây thì trọng số là 0."""
    cache = RainCache.load(RAIN, threshold_mm=50.0)
    assert cache.synthetic
    assert set(cache.communes) == S1_CODES


# ------------------------------------------------------------------ T014: hàm tính điểm (AC-F22-07, -08, -09)
def _snapshot(**over: object) -> CommuneRiskSnapshot:
    return CommuneRiskSnapshot.model_validate(_computed(**over) | {"content_hash": "0" * 64})


def test_formula_clips_and_keeps_components():
    snap = _snapshot()
    now = VALID_FROM + timedelta(hours=3)
    s = score_for(snap, "22285", 2, now)  # p 0,6, e 0,5, n 2
    assert s is not None
    assert (s.raw, s.score, s.capped) == (pytest.approx(0.9), pytest.approx(0.9), False)
    s = score_for(snap, "22285", 3, now)
    assert s is not None
    assert (s.raw, s.score, s.capped) == (pytest.approx(1.2), 1.0, True)
    assert (s.p, s.p_kind, s.e, s.n) == (0.6, "xap_xi", 0.5, 3)
    assert (s.snapshot_version, s.data_time, s.in_validity) == ("kiem-thu-2026.12.16", VALID_FROM, True)


def test_score_validator_checks_the_formula():
    with pytest.raises(ValidationError):
        CommuneRiskScore(
            commune_code="22285", p=0.6, p_kind="xap_xi", e=0.5, n=2, raw=0.9, score=0.5, capped=False,
            snapshot_version="v", data_time=VALID_FROM, in_validity=True, computed_at=VALID_FROM,
        )  # fmt: skip


def test_uncovered_commune_is_no_data_not_zero():
    snap = _snapshot()
    now = VALID_FROM
    assert score_for(snap, "22250", 0, now) is None  # dòng no_data: "chưa có dữ liệu", không phải 0
    assert score_for(snap, "22111", 0, now) is None  # xã không có trong lớp


def test_illustration_is_never_scored():
    snap = CommuneRiskSnapshot.model_validate_json(STATIC.read_text(encoding="utf-8"))
    assert score_for(snap, "22276", 0, VALID_FROM) is None


def test_validity_window_is_inclusive():
    snap = _snapshot()
    assert score_for(snap, "22276", 0, VALID_TO).in_validity is True  # type: ignore[union-attr]
    assert score_for(snap, "22276", 0, VALID_TO + timedelta(seconds=1)).in_validity is False  # type: ignore[union-attr]


def test_open_count_excludes_closed_and_reshare(center, operator):
    texts = [
        "Cứu với nước lên tới mái rồi, cả nhà 6 người kẹt trên mái ở thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa",
        "nha toi o thon Phu Thu xa Hoa Thinh, nuoc ngap toi nguc, 3 nguoi gia can cuu",
        "Chia sẻ lại: nghe nói thôn Đông Bình xã Hòa Thịnh có người kẹt, mọi người share giúp",
    ]
    ids = [center.ingest(t, Channel.ZALO, phone=f"090000035{k}").incident_id for k, t in enumerate(texts)]
    incs = [center.incident(i) for i in dict.fromkeys(ids)]
    assert all(i.location.commune_code == "22276" for i in incs)
    reshare = [i for i in incs if all(r.is_reshare for r in i.requests)]
    assert reshare, "tin chia sẻ lại phải thành một sự vụ riêng chỉ gồm tin chia sẻ"
    counted = count_open(incs, "22276")
    assert counted == len(incs) - len(reshare)
    from cuunan.domain.state_machine import transition

    first = next(i for i in incs if i not in reshare)  # sự vụ đã đóng không được đếm
    if first.state != IncidentState.REVIEW:
        transition(
            first, IncidentState.REVIEW, actor=operator, ledger=center.ledger, reason="xem", at=center.now()
        )
    transition(
        first, IncidentState.REJECTED, actor=operator, ledger=center.ledger, reason="bác bỏ", at=center.now()
    )
    assert count_open(incs, "22276") == counted - 1
    assert count_open(incs, "22285") == 0


def test_resolved_rejected_and_reshare_leave_one_open_case():
    """AC-F22-09: một ca đã xong, một ca đã bác bỏ, một ca chỉ gồm tin chia sẻ lại, một ca đã xếp mức: n = 1."""
    here = _bare_incident([Hazard.NUOC_DANG]).location.model_copy(update={"commune_code": "22276"})
    cases = [
        (IncidentState.RESOLVED, False),
        (IncidentState.REJECTED, False),
        (IncidentState.TRIAGED, True),
        (IncidentState.TRIAGED, False),
    ]
    incs = []
    for state, reshare in cases:
        inc = _bare_incident([Hazard.NUOC_DANG])
        req = inc.requests[0].model_copy(update={"is_reshare": reshare})
        incs.append(inc.model_copy(update={"state": state, "location": here, "requests": [req]}))
    assert count_open(incs, "22276") == 1


# ------------------------------------------------------------------ T016 (Vai C) / T018: R = max(xu hướng, điểm xã)
def _receding(center) -> object:
    res = center.ingest(RECEDING, Channel.ZALO, phone="0900000361")
    inc = center.incident(res.incident_id)
    assert inc.water_trend == WaterTrend.DANG_RUT
    assert inc.location.commune_code == "22276"
    return inc


def test_worsening_is_max_of_trend_and_commune_score(center):
    inc = _receding(center)
    now = center.now()
    snap = _snapshot()
    risk = score_for(snap, "22276", 0, now)  # 0,8 × 1,0 × 1 = 0,8
    plain = triage(inc, now, abstain_below_confidence=0.0)
    boosted = triage(inc, now, abstain_below_confidence=0.0, commune_risk=risk)
    assert plain.criteria["R"] == 0.1
    assert boosted.criteria["R"] == pytest.approx(0.8)
    assert boosted.urgency == pytest.approx(plain.urgency + 10.5, abs=0.15)  # trọng số R là 0,15
    assert {k: v for k, v in boosted.criteria.items() if k != "R"} == {
        k: v for k, v in plain.criteria.items() if k != "R"
    }
    assert "lớp nguy cơ xã" in boosted.rationale_vi
    assert "kiem-thu-2026.12.16" in boosted.rationale_vi
    assert boosted.model_version.endswith("+cr")
    assert (boosted.credibility, boosted.evidence_ids) == (plain.credibility, plain.evidence_ids)


def test_rising_water_keeps_its_own_r(center):
    inc = center.incident(center.ingest(LIFE, Channel.ZALO, phone="0900000362").incident_id)
    now = center.now()
    snap = _snapshot()
    risk = score_for(snap, "22276", 0, now)
    low = CommuneRiskScore.model_validate(risk.model_dump() | {"p": 0.2, "raw": 0.2, "score": 0.2})  # type: ignore[union-attr]
    d = triage(inc, now, abstain_below_confidence=0.0, commune_risk=low)
    assert d.criteria["R"] == triage(inc, now, abstain_below_confidence=0.0).criteria["R"]
    assert not d.model_version.endswith("+cr")


def test_expired_snapshot_falls_back_to_water_trend(center):
    inc = _receding(center)
    later = VALID_TO + timedelta(hours=1)
    risk = score_for(_snapshot(), "22276", 0, later)
    assert risk is not None
    assert risk.in_validity is False
    d = triage(inc, later, abstain_below_confidence=0.0, commune_risk=risk)
    assert d.criteria["R"] == 0.1
    assert "lớp nguy cơ ngoài thời hạn, không dùng" in d.rationale_vi.lower()


def test_risk_drop_never_lowers_p1(center):
    inc = center.incident(center.ingest(LIFE, Channel.ZALO, phone="0900000363").incident_id)
    assert inc.triage.category == Priority.P1
    now = center.now()
    zero = score_for(_snapshot(entries=[_computed()["entries"][0] | {"p": 0.0}]), "22276", 0, now)
    assert triage(inc, now, abstain_below_confidence=0.0, commune_risk=zero).category == Priority.P1


def _risk(p: float, now: datetime) -> CommuneRiskScore:
    risk = score_for(_snapshot(entries=[_computed()["entries"][0] | {"p": p}]), "22276", 0, now)
    assert risk is not None
    return risk


def test_risk_rise_changes_only_worsening_criterion(center):
    """AC-F22-02: điểm xã tăng thì chỉ tiêu chí R đổi, U tăng đúng theo trọng số của R."""
    inc, now = _receding(center), center.now()
    low, high = (
        triage(inc, now, abstain_below_confidence=0.0, commune_risk=_risk(p, now)) for p in (0.2, 0.9)
    )
    assert {k for k in high.criteria if high.criteria[k] != low.criteria[k]} == {"R"}
    assert high.criteria["R"] - low.criteria["R"] == pytest.approx(0.7)
    assert high.urgency - low.urgency == pytest.approx(100 * WEIGHTS["R"] * 0.7, abs=0.1)


@pytest.mark.parametrize("p", [0.0, 0.5, 1.0])
def test_risk_never_touches_credibility_or_evidence(center, p):
    """AC-F22-14: lớp nguy cơ không phải bằng chứng cho lời báo; chấm lại không sửa sự vụ."""
    inc, now = _receding(center), center.now()
    before = inc.model_dump()
    plain = triage(inc, now, abstain_below_confidence=0.0)
    scored = triage(inc, now, abstain_below_confidence=0.0, commune_risk=_risk(p, now))
    assert inc.model_dump() == before
    assert (scored.credibility, scored.evidence_ids) == (plain.credibility, plain.evidence_ids)


def test_risk_can_lift_p3_to_p2_with_reason():
    """AC-F22-24: U khoảng 35 (P3) ở xã có điểm 0,9 lên khoảng 47 (P2), lý do nêu điểm xã."""
    inc = _bare_incident([Hazard.NUOC_DANG], [Vulnerable.TRE_EM], trend=WaterTrend.DANG_RUT, people=2)
    now = VALID_FROM + timedelta(hours=3)
    plain = triage(inc, now, abstain_below_confidence=0.0)
    lifted = triage(inc, now, abstain_below_confidence=0.0, commune_risk=_risk(0.9, now))
    assert (plain.category, lifted.category) == (Priority.P3, Priority.P2)
    assert plain.urgency == pytest.approx(35, abs=1)
    assert lifted.urgency == pytest.approx(plain.urgency + 12, abs=0.1)
    assert "Nguy cơ xấu đi 0,9 theo lớp nguy cơ xã" in lifted.rationale_vi
    assert "dữ liệu 19/11/2025 18:00" in lifted.rationale_vi
    from_utc = _risk(0.9, now).model_copy(update={"data_time": VALID_FROM.astimezone(UTC)})
    same = triage(inc, now, abstain_below_confidence=0.0, commune_risk=from_utc)
    assert "dữ liệu 19/11/2025 18:00" in same.rationale_vi  # lớp ghi giờ UTC, người trực vẫn đọc giờ Việt Nam
    assert len(lifted.rationale_vi) <= 800


# ------------------------------------------------------------------ T014, T019: nối vào bộ điều phối
@pytest.fixture
def computed_layer(data_dir: Path) -> Path:
    return _write(data_dir / "reference" / "commune_risk_s1.json", _computed())


def _center(settings, **over) -> CommandCenter:
    return CommandCenter(settings.model_copy(update=over), use_configured_client=False, clock=Clock())


def _loads(c: CommandCenter) -> list[str]:
    return [e.action for e in c.ledger if e.action.startswith("RISK_SNAPSHOT")]


def test_snapshot_load_writes_one_ledger_entry(settings, computed_layer):
    """AC-F22-10: mỗi lần khởi động đúng một bản ghi nạp lớp, chuỗi băm vẫn kiểm đúng."""
    c = _center(settings, persist_ledger=True)
    rows = [e for e in c.ledger if e.action.startswith("RISK_SNAPSHOT")]
    assert [e.action for e in rows] == ["RISK_SNAPSHOT_LOADED"]
    p = rows[0].payload
    assert (p["version"], p["kind"], p["communes_scored"], p["communes_no_data"]) == (
        "kiem-thu-2026.12.16", "da_tinh", 2, 1,
    )  # fmt: skip
    assert len(p["content_hash"]) == 64
    assert rows[0].actor_id == "risk_layer"
    assert not c.store.incidents  # không chấm lại sự vụ nào
    again = _center(settings, persist_ledger=True)
    assert _loads(again) == ["RISK_SNAPSHOT_LOADED"] * 2
    assert again.ledger.verify()


def test_same_version_with_other_content_is_refused_after_restart(settings, computed_layer):
    _center(settings, persist_ledger=True)
    layer = _computed()
    layer["entries"][0]["p"] = 0.3
    _write(computed_layer, layer)
    c = _center(settings, persist_ledger=True)
    assert _loads(c) == ["RISK_SNAPSHOT_LOADED", "RISK_SNAPSHOT_REJECTED"]
    assert c.risk_layer.snapshot is None
    assert "đặt phiên bản mới" in c.risk_layer.reason_vi


def test_configured_layer_file_resolves_from_repo_root(tmp_path, monkeypatch):
    """Lớp dựng chỉ dùng khi có người đặt CUUNAN_COMMUNE_RISK_FILE; đường dẫn ghi như trong tài liệu, chạy ở đâu cũng đúng."""
    monkeypatch.chdir(tmp_path)
    s = Settings(_env_file=None, commune_risk_file=Path("data/reference/commune_risk_s1_tong_hop.json"))
    assert s.commune_risk_file == COMPUTED
    monkeypatch.setenv("CUUNAN_COMMUNE_RISK_FILE", "")
    assert Settings(_env_file=None).commune_risk_file is None


def test_configured_layer_file_missing_is_reported(settings, tmp_path, caplog):
    c = _center(settings, commune_risk_file=tmp_path / "khong-co.json")
    assert c.risk_layer.snapshot is None
    assert "khong-co.json" in caplog.text


@pytest.mark.parametrize("p", [0.8, 1.4], ids=["nap-duoc", "bi-tu-choi"])
def test_loading_a_layer_does_not_block_the_replay(settings, computed_layer, p):
    """Máy chủ khởi động theo giờ máy (12/2026) rồi mới phát S1 (11/2025): dòng nạp lớp không phải dữ liệu của sự vụ nên
    không được làm trình phát từ chối vì "đồng hồ lùi"."""
    layer = _computed()
    layer["entries"][0]["p"] = p
    _write(computed_layer, layer)
    c = CommandCenter(
        settings, use_configured_client=False, clock=Clock(datetime(2026, 12, 24, 9, 0, tzinfo=TZ))
    )
    assert len(_loads(c)) == 1
    status = ReplayRunner(c).run_sync(load_scenario(REPO / "data", "S1-dong-dak-lak-2025-11"), limit=1)
    assert (status.sent, status.errors) == (1, [])


def test_illustration_never_written_to_ledger(settings):
    c = _center(settings)  # không có tệp đã tính: rơi về lớp minh họa (nếu có), không ghi gì
    assert not [e for e in c.ledger if e.action.startswith("RISK_SNAPSHOT")]


def test_rejected_computed_layer_is_logged(settings, data_dir):
    layer = _computed()
    layer["entries"][0]["p"] = 1.4
    _write(data_dir / "reference" / "commune_risk_s1.json", layer)
    c = _center(settings)
    [row] = [e for e in c.ledger if e.action.startswith("RISK_SNAPSHOT")]
    assert row.action == "RISK_SNAPSHOT_REJECTED"
    assert "1,4" in row.payload["reason"]
    assert row.payload["version"] == "kiem-thu-2026.12.16"


def test_triage_ledger_records_risk_source(settings, computed_layer):
    off = _center(settings)
    on = _center(settings, commune_risk_in_triage=True)
    for c in (off, on):
        c.ingest(RECEDING, Channel.ZALO, phone="0900000364")
    [row_off] = [e for e in off.ledger if e.action == "TRIAGE"]
    [row_on] = [e for e in on.ledger if e.action == "TRIAGE"]
    assert (row_off.payload["r_source"], row_off.payload["risk_snapshot"], row_off.payload["commune_score"]) == (
        "tat", None, None,
    )  # fmt: skip
    assert row_on.payload["r_source"] == "diem_xa"
    assert row_on.payload["risk_snapshot"] == "kiem-thu-2026.12.16"
    # n đếm cả chính sự vụ đang chấm (đã vào kho, đang mở): 0,8 × 1,0 × (1 + 1) = 1,6, chặn ở 1
    assert row_on.payload["commune_score"] == 1.0
    assert row_on.payload["urgency"] > row_off.payload["urgency"]


def test_no_data_commune_scores_by_water_trend(settings, computed_layer):
    """AC-F22-08: xã "chưa có dữ liệu" thì R theo xu hướng nước như khi không có lớp, và nhật ký nói vì sao."""
    text = RECEDING.replace("Hoa Thinh", "Son Thanh")
    seen = []
    for on in (False, True):
        c = _center(settings, commune_risk_in_triage=on)
        inc = c.incident(c.ingest(text, Channel.ZALO, phone="0900000367").incident_id)
        assert inc.location.commune_code == "22250"
        [row] = [e for e in c.ledger if e.action == "TRIAGE"]
        seen.append((inc.triage.criteria, inc.triage.urgency, inc.triage.rationale_vi))
    assert seen[0] == seen[1]
    assert (row.payload["r_source"], row.payload["commune_score"]) == ("chua_co_du_lieu", None)


def _side_effects(c: CommandCenter) -> dict[str, object]:
    """Mọi thứ một hành động của máy có thể để lại: đề nghị chờ duyệt, phương án, thẻ, tin gửi đi, cảnh báo."""
    st = c.store
    return {
        "de_nghi": sorted(p.action.action for p in st.pending.values()),
        "phuong_an": len(st.plans),
        "the": len(st.cards),
        "tin_gui": sorted(m.template_id for m in st.outbox),
        "canh_bao": len(st.alerts_sent),
        "diem_danh": len(st.checkin_rounds),
        "bao_cao": len(st.reports),
        "nhat_ky": sorted(e.action for e in c.ledger),
    }


def test_risk_change_triggers_no_action(settings, tmp_path):
    """AC-F22-02: lớp mới đưa điểm xã từ thấp lên cao. Nạp lớp không chấm lại ca nào; tin sau của ca đó làm R và mức đổi,
    còn dấu vết của mọi hành động thì giống hệt lần chạy mà điểm xã không tăng."""
    clock = Clock()

    def run(name: str, p_after: float) -> tuple[list[dict[str, object]], list[Priority], list[float]]:
        def layer(version: str, p: float) -> Path:
            body = _computed(version=version)
            body["entries"][0]["p"] = p
            return _write(tmp_path / f"{name}.json", body)

        s = durable(
            settings.model_copy(update={"state_dir": tmp_path / name, "commune_risk_in_triage": True})
        )
        effects, levels, r = [], [], []

        def note(c: CommandCenter, incident_id: str) -> None:
            triage_now = c.incident(incident_id).triage
            effects.append(_side_effects(c))
            levels.append(triage_now.category)
            r.append(triage_now.criteria["R"])

        s = s.model_copy(update={"commune_risk_file": layer("v1", 0.05)})
        c = CommandCenter(s, use_configured_client=False, clock=clock)
        iid = c.ingest(RECEDING, Channel.ZALO, phone="0900000365").incident_id
        note(c, iid)
        kill(c)
        layer("v2", p_after)
        c = CommandCenter(s, use_configured_client=False, clock=clock)
        c.tick()
        note(c, iid)
        again = c.ingest(RECEDING + ", nha co 1 em be", Channel.ZALO, phone="0900000365")
        assert again.incident_id == iid
        note(c, iid)
        kill(c)
        return effects, levels, r

    flat, flat_levels, flat_r = run("thap", 0.05)
    risen, risen_levels, risen_r = run("cao", 0.9)
    assert risen == flat
    assert flat[1]["nhat_ky"].count("TRIAGE") == flat[0]["nhat_ky"].count("TRIAGE")  # nạp lớp không chấm lại
    assert risen_r[1] == flat_r[1] == 0.1
    assert (flat_r[2], risen_r[2]) == (0.1, 1.0)
    assert (flat_levels[2], risen_levels[2]) == (
        Priority.P3,
        Priority.P2,
    )  # đổi mức mà vẫn không sinh hành động


@pytest.mark.parametrize(
    ("bare", "marked", "r_source", "r"),
    [
        (  # câu của AC-F22-15: tin không nói nước lên hay xuống
            "nha bi ngap, o xa Hoa Thinh, huyen Tay Hoa, Phu Yen, co 4 nguoi, chua ai toi",
            "nhà bị ngập, ở xã Hòa Thịnh, huyện Tây Hòa, Phú Yên, có 4 người, chưa ai tới",
            "diem_xa",
            0.8,
        ),
        (  # "ngập tới ngực" được hiểu là nước đang lên: R đã là 1,0 nên điểm xã không kéo xuống 0,8
            "nha bi ngap toi nguc, o xa Hoa Thinh, huyen Tay Hoa, Phu Yen, co 4 nguoi, chua ai toi",
            "nhà bị ngập tới ngực, ở xã Hòa Thịnh, huyện Tây Hòa, Phú Yên, có 4 người, chưa ai tới",
            "xu_huong_nuoc",
            1.0,
        ),
        (
            RECEDING,
            "nhà ở xã Hòa Thịnh huyện Tây Hòa Phú Yên, nước đang rút rồi, cần mang gạo và nước uống cho 3 người",
            "diem_xa",
            0.8,
        ),
    ],
    ids=["khong-noi-xu-huong", "nuoc-dang-len", "nuoc-dang-rut"],
)
def test_field_text_without_diacritics_gets_same_boost(settings, computed_layer, bare, marked, r_source, r):
    """AC-F22-15: tin không dấu viết tên cũ ra cùng xã, cùng R và cùng U với tin có dấu."""
    layer = _computed()
    layer["entries"][0]["p"] = 0.4  # một ca đang mở: 0,4 × 1,0 × (1 + 1) = 0,8
    _write(computed_layer, layer)
    seen = []
    for text in (bare, marked):
        c = _center(settings, commune_risk_in_triage=True)
        inc = c.incident(c.ingest(text, Channel.ZALO, phone="0900000366").incident_id)
        [row] = [e for e in c.ledger if e.action == "TRIAGE"]
        assert (row.payload["r_source"], row.payload["commune_score"]) == (r_source, 0.8)
        seen.append((inc.location.commune_code, inc.triage.criteria["R"], inc.triage.urgency))
    assert seen[0] == seen[1]
    assert seen[0][:2] == ("22276", r)


def test_risk_boost_never_lets_p2_outrank_p1():
    """AC-F22-17: hai P2 được lớp nâng U lên 60, ở gần đội hơn, vẫn đứng sau một P1 đủ chỗ cho cả chuyến.

    Xanh nhờ phần chia tầng P1 của F14; đúng cả với VROOM lẫn phương án dự phòng.
    """
    now = VALID_FROM + timedelta(hours=3)
    p1 = _ranked("P1", 12.80, 109.20, people=6, urgency=61)
    p2s = [_ranked("P2", lat, 109.27, people=3, urgency=60) for lat in (12.949, 12.951)]
    team = Team(team_id="t1", name="Ca nô", mode=TeamMode.CA_NO, capacity=6, lat=12.95, lon=109.27)
    plan = plan_dispatch([*p2s, p1], [team], now)
    assert [a.incident_id for a in plan.assignments] == [p1.incident_id]
    assert set(plan.unassigned) == {i.incident_id for i in p2s}


# ------------------------------------------------------------------ T004, T015, T022, T024: điểm đọc
@pytest.fixture
def client_for(settings, monkeypatch):
    class _Client(TestClient):
        def __enter__(self):
            c = super().__enter__()
            c.app.state.center.set_clock(lambda: VALID_FROM + timedelta(hours=3))  # type: ignore[attr-defined]
            return c

    def make(s=settings) -> TestClient:
        monkeypatch.setattr(api, "get_settings", lambda: s)
        return _Client(api.app)

    return make


def test_static_layer_served_as_cached_illustration(client_for, settings, data_dir):
    (data_dir / "reference" / "commune_risk_static.json").write_text(
        STATIC.read_text(encoding="utf-8"), "utf-8"
    )
    with client_for() as client:
        n = len(client.app.state.center.ledger)  # type: ignore[attr-defined]
        r = client.get("/api/reference/commune-risk")
        assert r.status_code == 200
        assert r.headers["content-type"].startswith("application/geo+json")
        body = r.json()
        layer = body["layer"]
        assert (layer["status"], layer["kind"], layer["source_label"], layer["geometry"]) == (
            "ok", "minh_hoa", "cached", "tam_xa",
        )  # fmt: skip
        assert layer["version"]
        assert layer["data_time"]
        assert {f["properties"]["commune_code"] for f in body["features"]} == S1_CODES
        f = next(f for f in body["features"] if f["properties"]["commune_code"] == "22276")
        assert f["geometry"] == {"type": "Point", "coordinates": [109.257, 12.8896]}
        assert f["properties"]["band"] in {"thap", "trung_binh", "cao"}
        assert len(client.app.state.center.ledger) == n  # type: ignore[attr-defined]  # đọc không ghi nhật ký


@pytest.mark.parametrize("in_triage", [False, True], ids=["tat-diem-xa", "bat-diem-xa"])
def test_static_layer_never_touches_triage(settings, data_dir, in_triage):
    """AC-F22-05: lớp minh họa chỉ để nhìn. Có hay không có tệp, mức và nhật ký phải giống hệt, kể cả khi điểm xã bật."""

    def run() -> tuple[list[dict], list[str]]:
        c = _center(settings, commune_risk_in_triage=in_triage)
        texts = (RECEDING, LIFE, "xã Hòa Mỹ ngập 1 mét, cần áo phao cho 2 trẻ em")
        ids = [c.ingest(t, Channel.ZALO, phone=f"090000037{n}").incident_id for n, t in enumerate(texts)]
        decisions = [c.incident(i).triage for i in ids]
        assert all(d is not None and len(d.criteria) == 6 for d in decisions)
        return [d.model_dump(exclude={"incident_id", "evidence_ids"}) for d in decisions if d], [
            r.action for r in c.ledger
        ]

    static = data_dir / "reference" / "commune_risk_static.json"
    static.unlink(missing_ok=True)
    without = run()
    static.write_text(STATIC.read_text(encoding="utf-8"), encoding="utf-8")
    assert run() == without


def test_static_layer_leaves_the_whole_s1_replay_unchanged(settings, tmp_path):
    """AC-F22-05 đúng câu chữ: phát trọn S1 ở OFFLINE hai lần, có và không có tệp lớp; U, mức, sáu tiêu chí và số bản ghi
    nhật ký của mọi sự vụ giống hệt nhau."""
    scenario = load_scenario(REPO / "data", "S1-dong-dak-lak-2025-11")
    ref = tmp_path / "s1" / "reference"
    shutil.copytree(REF, ref)

    def run() -> tuple[list[tuple], int]:
        c = CommandCenter(settings.model_copy(update={"data_dir": ref.parent}), use_configured_client=False)
        status = ReplayRunner(c).run_sync(scenario)
        assert (status.sent, status.errors) == (77, [])
        rows = []
        for inc in c.store.incidents.values():
            d = inc.triage
            rows.append((inc.state, d and (d.urgency, d.category, d.criteria, d.rule_hits)))
        return rows, len(c.ledger)

    with_layer = run()
    (ref / STATIC.name).unlink()
    assert len(with_layer[0]) > 50
    assert run() == with_layer


def test_invalid_snapshot_is_rejected_not_crashing(client_for, data_dir):
    layer = _computed(kind="minh_hoa")
    layer["entries"] = [{"commune_code": "22276", "commune_name": "Xã Hòa Thịnh", "lat": 12.8896, "lon": 109.257,
                         "level": 1.4}]  # fmt: skip
    _write(data_dir / "reference" / "commune_risk_static.json", layer)
    with client_for() as client:
        body = client.get("/api/reference/commune-risk").json()
        for path in ("/health", "/api/meta", "/api/incidents", "/api/teams"):
            assert client.get(path).status_code == 200, path  # lớp hỏng không kéo theo màn khác
    assert body["layer"]["status"] == "tu_choi"
    assert "1,4" in body["layer"]["reason_vi"]
    assert "22276" in body["layer"]["reason_vi"]
    assert body["features"] == []


def test_missing_layer_is_khong_co(client_for):
    with client_for() as client:
        body = client.get("/api/reference/commune-risk").json()
    assert body["layer"]["status"] == "khong_co"
    assert body["features"] == []


def test_computed_layer_exposes_components(client_for, computed_layer):
    with client_for() as client:
        deliver(client, LIFE, "zalo", phone="0900000366")
        body = client.get("/api/reference/commune-risk").json()
    assert body["layer"]["kind"] == "da_tinh"
    assert body["layer"]["in_validity"] is True  # đồng hồ đặt trong khoảng hiệu lực
    props = {f["properties"]["commune_code"]: f["properties"] for f in body["features"]}
    hoa_thinh = props["22276"]
    assert hoa_thinh["n"] == 1
    assert (hoa_thinh["raw"], hoa_thinh["score"], hoa_thinh["capped"]) == (pytest.approx(1.6), 1.0, True)
    assert (hoa_thinh["p"], hoa_thinh["p_kind"], hoa_thinh["e"], hoa_thinh["band"]) == (
        0.8,
        "xap_xi",
        1.0,
        "cao",
    )
    assert props["22250"]["band"] == "chua_co_du_lieu"
    assert props["22250"]["no_data"] is True
    assert props["22250"]["score"] is None


def test_layer_uses_polygons_when_boundaries_present(client_for, computed_layer, data_dir):
    square = [[[109.2, 12.85], [109.3, 12.85], [109.3, 12.93], [109.2, 12.93], [109.2, 12.85]]]
    boundaries = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"commune_code": "22276"},
         "geometry": {"type": "Polygon", "coordinates": square}}]}  # fmt: skip
    _write(data_dir / "reference" / "communes.geojson", boundaries)
    with client_for() as client:
        body = client.get("/api/reference/commune-risk").json()
    assert body["layer"]["geometry"] == "da_giac"
    geoms = {f["properties"]["commune_code"]: f["geometry"] for f in body["features"]}
    assert geoms["22276"]["type"] == "Polygon"
    assert geoms["22285"]["type"] == "Point"  # xã chưa có đa giác: vẫn ở tâm xã


def test_online_mode_reads_cached_file_only(client_for, settings, computed_layer, monkeypatch):
    import socket

    from cuunan.config import OperatingMode

    def no_network(*a, **k):
        raise AssertionError("lớp nguy cơ không được mở kết nối mạng")

    monkeypatch.setattr(socket, "create_connection", no_network)
    with client_for(settings.model_copy(update={"mode": OperatingMode.ONLINE})) as client:
        body = client.get("/api/reference/commune-risk").json()
    assert body["layer"]["source_label"] == "cached"
    assert body["layer"]["status"] == "ok"
