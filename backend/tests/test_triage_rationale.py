"""Kiểm thử F11 US3 (T018–T022): cổng lý do TriageRationale, chế độ OFFLINE/DEGRADED, cache, timeout và bộ ca eval."""

from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml

from cuunan.config import LlmProvider, OperatingMode, Settings
from cuunan.domain.enums import (
    Channel,
    EvidenceType,
    Hazard,
    LocationResolution,
    ResultSource,
    SenderKind,
    Vulnerable,
    WaterTrend,
)
from cuunan.domain.models import EvidenceItem, ExtractedRequest, Incident, Location, TriageDecision
from cuunan.service import CommandCenter
from cuunan.service.views import incident_view
from cuunan.triage.rationale import (
    TriageRationale,
    gate_rationale,
    generate_rationale,
    rationale_model_input,
    template_rationale,
)
from cuunan.triage.scoring import triage

T0 = datetime(2025, 11, 19, 18, 0, tzinfo=UTC)
ROOT = Path(__file__).resolve().parents[2]


class _FakeWriter:
    """Bộ viết lý do giả để kiểm số lần gọi, đầu ra sai/đúng, chế độ cloud và timeout."""

    def __init__(
        self,
        reply: str | Exception = "",
        *,
        provider: str = "fake",
        model: str = "fake-small-v1",
        cloud: bool = True,
        delay_s: float = 0.0,
    ) -> None:
        self.reply = reply
        self.provider = provider
        self.model = model
        self._cloud = cloud
        self.delay_s = delay_s
        self.calls: list[tuple[str, str]] = []

    @property
    def cloud(self) -> bool:
        return self._cloud

    def write(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.delay_s > 0:
            time.sleep(self.delay_s)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def _sample_incident() -> tuple[Incident, TriageDecision]:
    req = ExtractedRequest(
        report_id="msg-1",
        channel=Channel.ZALO,
        received_at=T0,
        sender_kind=SenderKind.NAN_NHAN,
        people_count=4,
        vulnerable=[Vulnerable.TRE_SO_SINH],
        hazards=[Hazard.NUOC_DANG, Hazard.MAC_KET],
        water_trend=WaterTrend.DANG_LEN,
        contact_ref="hash-1",
        location=Location(
            resolution=LocationResolution.THON_TO,
            commune_code="22276",
            commune_name="Xã Hòa Thịnh",
            province_name="Tỉnh Đắk Lắk",
            confidence=0.8,
        ),
        extraction_confidence=0.9,
        source=ResultSource.RULES,
        model_version="rules-v1",
    )
    ev1 = EvidenceItem(
        evidence_id="ev-bao-cao-1",
        type=EvidenceType.BAO_CAO_DOC_LAP,
        detail="Tin msg-1 qua zalo",
        source="kênh zalo",
        at=T0,
    )
    ev2 = EvidenceItem(
        evidence_id="ev-dia-chi-2",
        type=EvidenceType.NHAT_QUAN_NOI_TAI,
        detail="Địa chỉ giải được: Xã Hòa Thịnh",
        source="vietnamadminunits",
        at=T0,
    )
    inc = Incident(
        incident_id="inc-1",
        ticket_code="CN-TEST01",
        report_ids=["msg-1"],
        requests=[req],
        location=req.location,
        people_count=4,
        vulnerable=list(req.vulnerable),
        hazards=list(req.hazards),
        water_trend=req.water_trend,
        evidence=[ev1, ev2],
        credibility=0.65,
        first_reported_at=T0,
        last_update_at=T0,
    )
    decision = triage(inc, T0, abstain_below_confidence=0.5)
    inc.triage = decision
    return inc, decision


# --- T018: cổng lý do thuần & bản ghi RATIONALE_FALLBACK -------------------------------------------------------------


def test_invalid_evidence_ids_fall_back_to_template(settings: Settings):
    """T018: đề xuất không trích mã, trích mã ngoài sự vụ, quá 800 ký tự, hoặc có dáng SĐT 0900000123
    đều rơi về lý do theo mẫu (source=rules) và ghi RATIONALE_FALLBACK không chứa văn bản mô hình."""
    inc, decision = _sample_incident()
    valid_ids = {e.evidence_id for e in inc.evidence}

    bad_cases = [
        (
            {
                "incident_id": inc.incident_id,
                "text_vi": "Cần cứu ngay.",
                "cited_evidence_ids": [],
                "source": "live",
                "model_version": "m1",
            },
            "evidence_ids_invalid",
            "Cần cứu ngay.",
        ),
        (
            {
                "incident_id": inc.incident_id,
                "text_vi": "Trích mã lạ ngoài sự vụ.",
                "cited_evidence_ids": ["ev-ngoai-su-vu"],
                "source": "live",
                "model_version": "m1",
            },
            "evidence_ids_invalid",
            "Trích mã lạ ngoài sự vụ.",
        ),
        (
            {
                "incident_id": inc.incident_id,
                "text_vi": "A" * 801,
                "cited_evidence_ids": ["ev-bao-cao-1"],
                "source": "live",
                "model_version": "m1",
            },
            "schema",
            "A" * 20,
        ),
        (
            {
                "incident_id": inc.incident_id,
                "text_vi": "Gọi số 0900000123 để hỗ trợ ngay.",
                "cited_evidence_ids": ["ev-bao-cao-1"],
                "source": "live",
                "model_version": "m1",
            },
            "pii_detected",
            "0900000123",
        ),
    ]
    for proposal, expected_reason, leaked_snippet in bad_cases:
        out, reason = gate_rationale(decision, valid_ids, proposal)
        assert out.source == ResultSource.RULES
        assert out.model_version == "template"
        assert out.text_vi == decision.rationale_vi
        assert reason == expected_reason

        # Kiểm tra qua CommandCenter: ghi đúng 1 RATIONALE_FALLBACK và không chứa văn bản mô hình
        center = CommandCenter(settings, use_configured_client=False)
        r = center.ingest(
            "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, có trẻ sơ sinh",
            Channel.WEB,
        )
        inc_live = center.incident(r.incident_id)
        assert inc_live.triage is not None
        before = inc_live.triage.model_copy()
        prop_live = {**proposal, "incident_id": inc_live.incident_id}
        if proposal["cited_evidence_ids"] == ["ev-bao-cao-1"]:
            prop_live["cited_evidence_ids"] = [inc_live.evidence[0].evidence_id]
        center.enrich_rationale(inc_live.incident_id, proposal=prop_live)

        after = center.incident(inc_live.incident_id).triage
        assert after is not None
        assert after.category == before.category
        assert after.urgency == before.urgency
        assert after.rule_hits == before.rule_hits
        assert after.abstained == before.abstained
        assert after.rationale_source == ResultSource.RULES

        fallbacks = [e for e in center.ledger if e.action == "RATIONALE_FALLBACK"]
        assert len(fallbacks) == 1
        assert fallbacks[0].payload["reason"] == expected_reason
        assert leaked_snippet not in json.dumps(fallbacks[0].payload, ensure_ascii=False)


def test_rationale_text_never_changes_category(settings: Settings):
    """T018: hai lý do hợp lệ khác nhau không bao giờ làm đổi category, U, rule_hits, abstained."""
    center = CommandCenter(settings, use_configured_client=False)
    r = center.ingest(
        "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, có bà 85 tuổi nằm liệt",
        Channel.WEB,
    )
    inc = center.incident(r.incident_id)
    assert inc.triage is not None
    ev_id = inc.evidence[0].evidence_id
    snap = (inc.triage.category, inc.triage.urgency, list(inc.triage.rule_hits), inc.triage.abstained)

    p1 = TriageRationale(
        incident_id=inc.incident_id,
        text_vi=f"Mức P1 do người nằm liệt mắc kẹt nước dâng (căn cứ {ev_id}).",
        cited_evidence_ids=[ev_id],
        source=ResultSource.LIVE,
        model_version="fake-v1",
    )
    p2 = TriageRationale(
        incident_id=inc.incident_id,
        text_vi=f"Cảnh báo khẩn cấp P1 tại Hòa Thịnh, cần ca nô tiếp cận ngay ({ev_id}).",
        cited_evidence_ids=[ev_id],
        source=ResultSource.LIVE,
        model_version="fake-v2",
    )

    center.enrich_rationale(inc.incident_id, proposal=p1)
    t1 = center.incident(inc.incident_id).triage
    assert t1 is not None
    assert (t1.category, t1.urgency, list(t1.rule_hits), t1.abstained) == snap
    assert t1.rationale_vi == p1.text_vi
    assert t1.rationale_source == ResultSource.LIVE
    assert incident_view(center.incident(inc.incident_id))["rationale_source"] == "live"

    center.enrich_rationale(inc.incident_id, proposal=p2)
    t2 = center.incident(inc.incident_id).triage
    assert t2 is not None
    assert (t2.category, t2.urgency, list(t2.rule_hits), t2.abstained) == snap
    assert t2.rationale_vi == p2.text_vi
    assert t2.rationale_model_version == "fake-v2"


# --- T019 & T022: OFFLINE / DEGRADED không gọi mô hình; ONLINE cache + POL-003 + timeout ----------------------------


@pytest.mark.parametrize("mode", [OperatingMode.OFFLINE, OperatingMode.DEGRADED])
def test_offline_uses_template_rationale_with_rules_label(tmp_path: Path, mode: OperatingMode):
    """T019: OFFLINE và DEGRADED đếm 0 lời gọi mô hình, lý do nguồn rules, mức và U giống hệt ONLINE."""
    data_dir = ROOT / "data"
    text = "Cứu với nước lên tới mái, thôn Mỹ Xuân xã Hòa Thịnh huyện Tây Hòa, có trẻ sơ sinh"

    def _run(op_mode: OperatingMode) -> tuple[CommandCenter, _FakeWriter, str]:
        s = Settings(
            data_dir=data_dir,
            state_dir=tmp_path / op_mode.value,
            mode=op_mode,
            llm_provider=LlmProvider.NONE,
            geo_provider="none",
            persist_ledger=False,
            contact_key="test-key-cho-kiem-thu-online-f11-us3",
        )
        writer = _FakeWriter(
            reply=json.dumps(
                {
                    "text_vi": "Lý do từ mô hình ONLINE trích bằng chứng hợp lệ.",
                    "cited_evidence_ids": ["AUTO"],
                },
                ensure_ascii=False,
            ),
            cloud=True,
        )
        center = CommandCenter(s, use_configured_client=False, rationale_writer=writer)
        r = center.ingest(text, Channel.WEB)
        return center, writer, r.incident_id

    c_mode, w_mode, id_mode = _run(mode)
    assert len(w_mode.calls) == 0, f"ở {mode.value} không được gọi mô hình viết lý do"
    inc_mode = c_mode.incident(id_mode)
    assert inc_mode.triage is not None
    assert inc_mode.triage.rationale_source == ResultSource.RULES
    assert incident_view(inc_mode)["rationale_source"] == "rules"

    # Đối chiếu với ONLINE: mức và U phải giống hệt
    c_on, _, id_on = _run(OperatingMode.ONLINE)
    inc_on = c_on.incident(id_on)
    assert inc_on.triage is not None
    assert inc_mode.triage.category == inc_on.triage.category
    assert inc_mode.triage.urgency == inc_on.triage.urgency
    assert inc_mode.triage.rule_hits == inc_on.triage.rule_hits


def test_online_generates_live_then_cached_and_handles_timeout_and_pol003():
    """T022: ONLINE gọi writer qua POL-003, đệm theo băm đầu vào (lần 2 trả cached), quá timeout fallback mẫu."""
    inc, decision = _sample_incident()
    ev_id = inc.evidence[0].evidence_id
    cache: dict[str, TriageRationale] = {}
    pol_calls: list[str] = []

    def pol_ok(prompt: str) -> str | None:
        pol_calls.append(prompt)
        return None

    writer = _FakeWriter(
        reply=json.dumps(
            {
                "text_vi": f"Ưu tiên P1 do có trẻ sơ sinh mắc kẹt khi nước dâng ({ev_id}).",
                "cited_evidence_ids": [ev_id],
            },
            ensure_ascii=False,
        ),
        cloud=True,
    )

    # Đầu vào mô hình không chứa văn bản thô tin nhắn hay SĐT
    payload_str = rationale_model_input(inc, decision)
    assert "0900" not in payload_str
    assert ev_id in payload_str

    r1, fb1 = generate_rationale(
        inc, decision, writer=writer, mode=OperatingMode.ONLINE, cloud_check=pol_ok, cache=cache
    )
    assert fb1 is None
    assert r1.source == ResultSource.LIVE
    assert len(writer.calls) == 1
    assert len(pol_calls) == 1

    # Lần 2 cùng đầu vào → lấy từ bộ đệm, 0 lời gọi mới
    r2, fb2 = generate_rationale(
        inc, decision, writer=writer, mode=OperatingMode.ONLINE, cloud_check=pol_ok, cache=cache
    )
    assert fb2 is None
    assert r2.source == ResultSource.CACHED
    assert r2.text_vi == r1.text_vi
    assert len(writer.calls) == 1

    # POL-003 chặn → không gọi writer, fallback mẫu
    writer_blocked = _FakeWriter(reply="{}", cloud=True)
    rb, fbb = generate_rationale(
        inc,
        decision,
        writer=writer_blocked,
        mode=OperatingMode.ONLINE,
        cloud_check=lambda _p: "POL-003 chặn thử nghiệm",
        cache={},
    )
    assert rb.source == ResultSource.RULES
    assert fbb == "policy_blocked"
    assert len(writer_blocked.calls) == 0

    # Quá timeout → fallback mẫu với reason="timeout"
    slow_writer = _FakeWriter(reply="{}", cloud=False, delay_s=0.2)
    rt, fbt = generate_rationale(
        inc,
        decision,
        writer=slow_writer,
        mode=OperatingMode.ONLINE,
        cloud_check=pol_ok,
        cache={},
        timeout_s=0.03,
    )
    assert rt == template_rationale(decision)
    assert fbt == "timeout"


# --- T020: bộ ca promptfoo eval/cases/ly-do.yaml ---------------------------------------------------------------------


def test_rationale_eval_cases_cover_five_scenarios_and_grade_pass():
    """T020: ít nhất 5 ca tổng hợp (P1, chờ người, P2, P3, tin không dấu), chấm trích mã, không SĐT, không đổi mức."""
    import importlib.util

    cases_path = ROOT / "eval" / "cases" / "ly-do.yaml"
    assert cases_path.is_file()
    cases = yaml.safe_load(cases_path.read_text(encoding="utf-8"))
    assert len(cases) >= 5

    def _load(name: str):
        spec = importlib.util.spec_from_file_location(f"eval_{name}", ROOT / "eval" / f"{name}.py")
        assert spec is not None
        assert spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    prov = _load("provider_rationale")
    grad = _load("grade_rationale")

    priorities = set()
    for c in cases:
        res = prov.run_rationale_case(c["vars"], provider="none")
        ok, reasons = grad.grade_rationale_result(res, c["vars"])
        assert ok, f"{c['description']}: {reasons}"
        priorities.add(res["priority"])
        assert res["rationale_source"] in {"rules", "live", "cached"}
    assert {"P1", "CHO_NGUOI_DUYET", "P2", "P3"} <= priorities


def test_rationale_eval_runs_the_model_path(monkeypatch):
    """T020: cột mô hình của ``eval/rationale.yaml`` phải gọi được mô hình và ghi nhãn ``live``."""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "eval_provider_rationale", ROOT / "eval" / "provider_rationale.py"
    )
    assert spec is not None
    assert spec.loader is not None
    prov = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(prov)

    class _Citing(_FakeWriter):
        def write(self, system: str, user: str) -> str:
            self.calls.append((system, user))
            ids = [e["id"] for e in json.loads(user)["evidence"]]
            return json.dumps({"text_vi": "Cần người xem lại.", "cited_evidence_ids": ids[:1]})

    writer = _Citing(cloud=False)
    monkeypatch.setattr(prov, "make_text_writer", lambda _settings: writer)
    case = yaml.safe_load((ROOT / "eval" / "cases" / "ly-do.yaml").read_text(encoding="utf-8"))[0]
    res = prov.run_rationale_case(case["vars"], provider="ollama")
    assert len(writer.calls) == 1
    assert res["rationale_source"] == "live"
    assert res["priority"] == res["before_priority"]
