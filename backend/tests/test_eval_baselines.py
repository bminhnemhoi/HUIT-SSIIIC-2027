"""F24 US8 (GĐ1): đường cơ sở máy, biến thể cắt bỏ, bảng so sánh (AC-F24-22, AC-F24-23).

Không cần mô hình: đường cơ sở B4 được kiểm bằng máy chủ giả trong tiến trình.
"""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import ablations, compare  # noqa: E402
from eval.baselines import BASELINES, BaselineUnavailableError, llm_zero_shot, rows_from_levels  # noqa: E402
from eval.metrics import Row, Table, compute  # noqa: E402

from cuunan.config import Settings, get_settings  # noqa: E402
from cuunan.dispatch import solver  # noqa: E402
from cuunan.domain.enums import Channel, SenderKind  # noqa: E402
from cuunan.replay.scenario import (  # noqa: E402
    Scenario,
    ScenarioMessage,
    load_scenario,
    settings_at_startup,
    settings_for,
)
from cuunan.service import center as center_module  # noqa: E402

S1 = "S1-dong-dak-lak-2025-11"


def _scenario(*items: tuple[str, str, str]) -> Scenario:
    """Mỗi phần tử: văn bản tin, sự vụ vàng, mức vàng."""
    messages = [
        ScenarioMessage(f"T-{i}", i * 60, Channel.ZALO, SenderKind.KHONG_RO, text)
        for i, (text, _, _) in enumerate(items)
    ]
    labels = {
        f"T-{i}": {"incident_id": inc, "urgency": level, "is_false_or_stale": False}
        for i, (_, inc, level) in enumerate(items)
    }
    return Scenario("T", datetime(2025, 11, 19, tzinfo=UTC), messages, labels, {"dataset_role": "phat_trien"})


SMALL = _scenario(
    ("trạm y tế hỏi lịch phát quà", "I0", "P3"),
    ("nhà em bị NGẬP, có người già", "I1", "P2"),
    ("cuu voi nuoc toi mai nha roi", "I2", "P1"),
    ("ông nội khó thở, nhà sập một góc", "I3", "P1"),
)


def _by_key(key: str):
    return next(b for b in BASELINES if b.key == key)


# --- T040 ------------------------------------------------------------------------------------------------------------
def test_fcfs_and_keyword_baselines():
    fifo = _by_key("thu-tu-den").run(SMALL)
    assert [r["queue_rank"] for r in fifo] == [0, 1, 2, 3]
    assert {r["level"] for r in fifo} == {None}

    words = _by_key("tu-khoa").run(SMALL)
    assert [r["level"] for r in words] == ["P3", "P2", "P1", "P1"]
    assert [r["queue_rank"] for r in words] == [3, 2, 0, 1]

    a, b = (compute(Table(Row.read(r) for r in rows), seed=1, rounds=50) for rows in (fifo, words))
    assert a["p1_in_first_n"]["value"] == 0  # hai mục đầu theo thứ tự đến không có P1 nào
    assert b["p1_in_first_n"]["value"] == 1
    assert b["incident_p1_recall"]["value"] == 1


def test_keywords_match_whole_words_without_marks():
    from eval.baselines.keyword import level_of

    assert level_of("CỨU VỚI!!! nước lên") == "P1"
    assert level_of("đường ngập, mắc-kẹt ở cầu") == "P2"
    assert level_of("chuyện ngập ngừng của bà") == "P2"  # cố ý thô: đường cơ sở không hiểu ngữ cảnh
    assert level_of("cảm ơn đội cứu hộ") == "P3"


def test_missing_baseline_has_reason():
    columns = [compare.baseline_column(b, SMALL, seed=1, rounds=20, use_model=False) for b in BASELINES]
    reasons = {c["key"]: c["reason"] for c in columns if "reason" in c}
    assert set(reasons) == {"phan-loai-cong-dong", "llm-truc-tiep", "nhom-nguoi"}
    assert all(len(r) > 20 for r in reasons.values())


def test_level_metrics_are_not_applicable_to_arrival_order():
    column = compare.baseline_column(_by_key("thu-tu-den"), SMALL, seed=1, rounds=20, use_model=False)
    values = {k: v["value"] for k, v in column["metrics"].items()}
    assert values["incident_p1_recall"] == values["true_case_downgraded_as_fake"] == "không áp dụng"
    assert values["p1_in_first_n"] == 0


# --- B4 --------------------------------------------------------------------------------------------------------------
def _fake_ollama(monkeypatch, reply, seen=None):
    real = httpx.Client

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "m"}]})
        text = json.loads(request.content)["messages"][1]["content"]
        if seen is not None:
            seen.append(text)
        return httpx.Response(200, json={"message": {"content": reply(text)}})

    monkeypatch.setattr(
        llm_zero_shot.httpx, "Client", lambda **_: real(transport=httpx.MockTransport(handler))
    )


def _settings(monkeypatch, **kw):
    values = {"ollama_url": "http://127.0.0.1:11434", "ollama_model": "m", **kw}
    monkeypatch.setattr(llm_zero_shot, "get_settings", lambda: get_settings().model_copy(update=values))


def test_llm_baseline_masks_phones_and_keeps_bad_answers(monkeypatch, capsys):
    scenario = _scenario(("cứu với 0900000123", "I1", "P1"), ("hết gạo", "I2", "P2"))
    seen: list[str] = []
    _settings(monkeypatch)
    _fake_ollama(monkeypatch, lambda t: '{"muc": "P1"}' if "cứu" in t else "không phải json", seen)
    rows = llm_zero_shot.run(scenario)
    assert [r["level"] for r in rows] == ["P1", None]
    assert "0900000123" not in "".join(seen)
    assert "gạo" not in capsys.readouterr().err


@pytest.mark.parametrize(
    ("kw", "why"),
    [({"ollama_url": "http://example.com:11434"}, "máy này"), ({"ollama_model": "khac"}, "chưa có mô hình")],
)
def test_llm_baseline_unavailable(monkeypatch, kw, why):
    _settings(monkeypatch, **kw)
    _fake_ollama(monkeypatch, lambda _: "{}")
    with pytest.raises(BaselineUnavailableError, match=why):
        llm_zero_shot.run(SMALL)


# --- T044 ------------------------------------------------------------------------------------------------------------
def test_ablation_keeps_product_config():
    def files() -> set[Path]:
        roots = (ROOT / "data", ROOT / "eval", ROOT / "backend" / ".state")
        return {p for r in roots if r.exists() for p in r.rglob("*") if "__pycache__" not in p.parts}

    before = (get_settings().model_dump(), center_module.credibility, solver._main_orders, files())
    short = load_scenario(get_settings().data_dir, S1)
    short.messages = short.messages[:12]
    full = ablations.run_variant(short)
    for v in ablations.VARIANTS:
        if v.reason is None:
            other = ablations.run_variant(short, v.change)
            assert [r["msg_id"] for r in other.rows] == [r["msg_id"] for r in full.rows]
    after = (get_settings().model_dump(), center_module.credibility, solver._main_orders, files())
    assert after == before


def test_patches_are_removed_when_the_run_fails():
    before = center_module.credibility

    def failing_run() -> None:
        with ablations.without_credibility():
            assert center_module.credibility is not before
            raise RuntimeError

    with pytest.raises(RuntimeError):
        failing_run()
    assert center_module.credibility is before


def test_a_failed_run_names_the_message_not_its_words(monkeypatch):
    """Lần đo trên tập giữ riêng chạy qua đây: câu ngoại lệ mang chữ của tin không được đi tiếp ra ngoài."""

    def ingest(_self, text, *_, **__):
        raise ValueError(f"không đọc được: {text}")

    monkeypatch.setattr(center_module.CommandCenter, "ingest", ingest)
    with pytest.raises(RuntimeError) as caught:
        ablations.run_variant(SMALL)
    assert str(caught.value).startswith("lượt phát lại có 4 tin lỗi (T-0: ValueError; T-1: ValueError")
    assert "nước" not in str(caught.value)
    assert "không đọc được" not in str(caught.value)


def test_dispatch_delta_counts_unserved_and_late_incidents():
    full = {
        "a": {"level": "P1", "eta_minutes": 10.0},
        "b": {"level": "P1", "eta_minutes": 50.0},
        "c": {"level": "P2", "eta_minutes": 5.0},
    }
    other = {
        "a": {"level": "P1", "eta_minutes": 90.0},
        "b": {"level": "P1", "eta_minutes": None},
        "c": {"level": "P2", "eta_minutes": 5.0},
    }
    d = compare.dispatch_delta(full, other, seed=1, rounds=100)
    assert {k: (v["full"], v["other"], v["delta"]) for k, v in d.items()} == {
        "p1_served_rate": (1, 0.5, -0.5),
        "p1_within_60_min": (1, 0, -1),
        "p1_eta_median_min": (30, 90, 60),
    }
    with pytest.raises(ValueError, match="cùng tập"):
        compare.dispatch_delta(full, {"a": other["a"]}, seed=1, rounds=10)


def test_comparison_renders_reasons_and_paired_differences():
    rows = rows_from_levels(SMALL, lambda m: SMALL.labels[m.msg_id]["urgency"])
    replay = {
        "scenario": "T",
        "dataset_role": "phat_trien",
        "rows": rows,
        "run": {},
        "extraction_sources": {},
    }
    other = {**replay, "rows": rows_from_levels(SMALL, lambda _: "P3")}
    result = compare.build_comparison(replay, SMALL, rounds=40, model_replay=other, variants=False)
    delta = result["ablations"][0]["delta"]["incident_p1_recall"]
    assert (delta["full"], delta["other"], delta["delta"]) == (1, 0, -1)
    text = compare.render_markdown(result)
    assert "kham-pha" in text
    assert "B5 Nhóm người: chưa đo" in text
    assert "−100,0 điểm %" in text


# --- địa bàn theo kịch bản -------------------------------------------------------------------------------------------
def _area_scenario(data_dir: Path, sid: str = "T-AREA") -> Scenario:
    ref = data_dir / "scenarios" / sid / "reference"
    ref.mkdir(parents=True)
    (ref / "teams.json").write_text("[]", encoding="utf-8")
    return Scenario(
        sid,
        datetime(2025, 1, 1, tzinfo=UTC),
        [],
        {},
        {"suggested_env": {"CUUNAN_OPERATING_PROVINCES": ["Hà Nội"], "CUUNAN_TRIAGE_THETA1": 1}},
    )


def test_replay_uses_the_area_of_the_scenario(tmp_path):
    (tmp_path / "reference").mkdir()
    for name in ("teams.json", "admin_aliases.csv"):
        (tmp_path / "reference" / name).write_text("[]", encoding="utf-8")
    scenario = _area_scenario(tmp_path)
    base = Settings(data_dir=tmp_path)
    got = settings_for(base, scenario)
    assert got.operating_provinces == ["Hà Nội"]
    assert got.reference_file("teams.json").parent.parent.name == "T-AREA"
    assert got.reference_file("admin_aliases.csv").parent == tmp_path / "reference"  # không có thì dùng chung
    assert got.triage_theta1 == base.triage_theta1  # chỉ áp khóa địa bàn, không áp ngưỡng
    assert base.reference_file("teams.json").parent == tmp_path / "reference"


def test_explicit_area_settings_win(tmp_path):
    scenario = _area_scenario(tmp_path)
    base = Settings(data_dir=tmp_path, operating_provinces=["Lào Cai"], area_reference_dir=tmp_path)
    got = settings_for(base, scenario)
    assert got.operating_provinces == ["Lào Cai"]
    assert got.area_reference_dir == tmp_path


def test_s1_keeps_the_default_area():
    base = Settings()
    got = settings_for(base, load_scenario(base.data_dir, S1))
    # chỉ khác hai tệp của đúng sự kiện này: ảnh ngập và mưa (F10 T035); địa bàn, đội và mọi khóa khác giữ mặc định
    changed = {k for k, v in got.model_dump().items() if v != base.model_dump()[k]}
    assert changed == {"flood_layer_file", "rainfall_file"}
    assert settings_at_startup(base.model_copy(update={"scenario": "khong-co"})).scenario == "khong-co"


def test_relative_paths_start_at_the_repo_root(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    s = Settings(flood_layer_file=Path("data/reference/flood_zones.geojson"))
    assert s.flood_layer_file is not None
    assert s.flood_layer_file.is_file()


def test_an_incident_whose_team_is_held_for_review_still_counts_as_waiting():
    """S3 có một sự vụ P1 chờ người xem lại mà phương án giữ sẵn đội: thiếu nó thì hai phương án lệch tập sự vụ và bảng so
    sánh dừng giữa chừng (thấy khi chạy thử lệnh đo một lần, 24/12/2026)."""
    messages = {k: SimpleNamespace(msg_id=k, source_ref=f"S-{k}") for k in ("m1", "m2", "m3")}
    incidents = {
        f"i-{k}": SimpleNamespace(triage=SimpleNamespace(category=SimpleNamespace(value="P1")))
        for k in messages
    }
    plan = SimpleNamespace(
        assignments=[SimpleNamespace(incident_id="i-m1", eta_minutes=12.0)],
        unassigned=["i-m2"],
        held_for_review=["i-m3"],
    )
    store = SimpleNamespace(
        messages=messages,
        msg_to_incident={k: f"i-{k}" for k in messages},
        plans={"p": plan},
        incidents=incidents,
    )
    center = SimpleNamespace(store=store, propose_dispatch=lambda: {"plan_id": "p"})
    got = ablations._dispatch(center, [{"system_cluster": f"S-{k}"} for k in messages])  # pyright: ignore[reportArgumentType]
    assert {k: v["eta_minutes"] for k, v in got.items()} == {"S-m1": 12.0, "S-m2": None, "S-m3": None}
