"""Đo hệ thống trên kịch bản có nhãn vàng. Đây là chỗ con số "đo được" sinh ra (bất biến 8).

Chỉ số chính (đề án mục 8 — chỉ số an toàn đặt trước chỉ số tiện lợi):
* ``p1_recall`` — tỷ lệ tin P1 (nhãn vàng) nằm trong sự vụ được hệ thống xếp P1. Mục tiêu ≥ 0,95.
* ``p1_precision``, ``urgency_accuracy`` (tính cả ca từ chối tự quyết là "chưa xếp"), ``p1_undertriage_rate``.
* gộp trùng: precision/recall/F1 theo cặp tin.
* vị trí: tỷ lệ khớp xã mới; tỷ lệ tin có vị trí.
* trích xuất: F1 từng trường (``field_f1``); nhóm dễ tổn thương còn có micro-F1 theo tin (``vulnerable_micro``).
* ca thật bị hạ mức vì bị nghi là giả (``true_downgraded_as_suspect``), mục tiêu 0 là ``[Mục tiêu]``.

Cách chấm mức (F04 AC-F04-15): nhãn vàng là mức tại thời điểm tin đến. Khi có ảnh chụp mức sau từng tin
(``ReplayRunner.arrivals``), các khóa mức ở gốc bảng chỉ số chấm theo ảnh chụp (``scoring = "at_arrival"``) và
``final_state`` giữ cùng các khóa đó chấm theo trạng thái cuối để so. Không có ảnh chụp thì gốc bảng là trạng thái cuối
(``scoring = "final_state"``). Các khóa ``incident_p1_*`` luôn theo trạng thái cuối, như trước.

Bảng chỉ số chỉ chứa mã tin kịch bản và số, không chứa văn bản tin.
"""

from __future__ import annotations

import shutil
import subprocess
from collections import defaultdict
from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from itertools import combinations
from pathlib import Path
from typing import Any

from cuunan.domain.enums import ActorKind, Priority
from cuunan.domain.models import ExtractedRequest, Incident
from cuunan.ledger.audit import audit
from cuunan.nlp.normalize import fold
from cuunan.replay.frozen import require_frozen
from cuunan.replay.runner import Arrival
from cuunan.replay.scenario import Scenario
from cuunan.service.center import CommandCenter
from cuunan.triage.scoring import LOW_CREDIBILITY, triage

# Trường trích xuất được chấm F1 (data-model F04 mục 5). Hai trường đầu là tập nhãn, còn lại là một giá trị.
FIELDS = ("vulnerable", "hazards", "people_count", "water_trend", "reporter_is_victim", "ward_code")
_SET_FIELDS = frozenset({"vulnerable", "hazards"})
_UNFILLED = frozenset({"", "khong_ro"})  # cùng với None: coi là "không điền"

DATASET_ROLES = ("phat_trien", "hieu_chuan", "giu_rieng")
REVIEWED = "DA_RA_SOAT"


@dataclass(frozen=True, slots=True)
class Judged:
    """Một tin kịch bản nhìn từ bộ chấm: nhãn vàng cạnh đầu ra hệ thống, chỉ có mã và giá trị.

    ``fields``: sáu trường trích xuất của chính tin (``FIELDS``), ``None`` khi tin không có kết quả trích xuất.
    ``level``: mức của sự vụ dùng để chấm (lúc tin đến hoặc lúc cuối), ``None`` khi chưa xếp.
    ``suspect``: hệ thống gắn cờ nghi ngờ (chia sẻ lại, báo đã an toàn, độ tin cậy của sự vụ thấp).
    """

    msg_id: str
    gold: Mapping[str, Any]
    fields: Mapping[str, Any] | None = None
    level: str | None = None
    abstained: bool = False
    suspect: bool = False
    incident_id: str | None = None


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def _ratio(num: int, den: int) -> float | None:
    return round(num / den, 3) if den else None


def _ward(s: str | None) -> str:
    if not s:
        return ""
    head = fold(s.split(",")[0])
    for prefix in ("xa ", "phuong ", "thi tran ", "dac khu "):
        head = head.removeprefix(prefix)
    return head.strip()


def _value(v: Any) -> Any:
    return None if v is None or (isinstance(v, str) and v in _UNFILLED) else v


def field_f1(items: Iterable[Judged]) -> dict[str, float | None]:
    """F1 từng trường trích xuất (AC-F04-04).

    Trường tập nhãn (nhóm dễ tổn thương, hiểm họa): micro-F1 theo từng nhãn. Trường một giá trị: kiểu điền khe, đúng
    giá trị là TP; điền sai giá trị tính cả FP lẫn FN; điền khi nhãn trống là FP; bỏ trống khi nhãn có là FN.
    ``khong_ro`` và chuỗi rỗng coi như không điền. Nhãn thiếu hẳn một trường thì trường đó không chấm ở tin ấy.
    Trường không có gì để chấm trả ``None``.
    """
    counts = {f: [0, 0, 0] for f in FIELDS}
    for it in items:
        system = it.fields or {}
        for f in FIELDS:
            if f not in it.gold:
                continue
            c = counts[f]
            if f in _SET_FIELDS:
                g, s = set(it.gold.get(f) or []), set(system.get(f) or [])
                c[0] += len(g & s)
                c[1] += len(s - g)
                c[2] += len(g - s)
                continue
            g, s = _value(it.gold.get(f)), _value(system.get(f))
            if g is not None and s == g:
                c[0] += 1
            else:
                c[1] += s is not None
                c[2] += g is not None
    return {f: _prf(*c)["f1"] if any(c) else None for f, c in counts.items()}


def priority_metrics(items: Iterable[Judged]) -> dict[str, Any]:
    """Chỉ số mức theo tin. Thiếu P1 (``p1_undertriage_rate``): tin nhãn P1 mà hệ thống không xếp P1, kể cả khi chuyển
    người duyệt, trên số tin nhãn P1 (tiêu chí 4 của F04)."""
    rows = list(items)
    gold_p1 = [r for r in rows if r.gold.get("urgency") == "P1"]
    caught = sum(1 for r in gold_p1 if r.level == "P1")
    sys_p1 = sum(1 for r in rows if r.level == "P1")
    exact = sum(1 for r in rows if r.level is not None and r.level == r.gold.get("urgency"))
    return {
        "p1_recall": _ratio(caught, len(gold_p1)),
        "p1_precision": _ratio(caught, sys_p1),
        "p1_missed": [r.msg_id for r in gold_p1 if r.level != "P1"],
        "p1_undertriage_rate": _ratio(len(gold_p1) - caught, len(gold_p1)),
        "urgency_accuracy": _ratio(exact, len(rows)),
        "abstained_rate": _ratio(sum(1 for r in rows if r.abstained), len(rows)),
    }


def _pairwise_from_clusters(gold: Mapping[str, str], system: Mapping[str, str]) -> dict[str, float]:
    tp = fp = fn = 0
    for a, b in combinations(gold, 2):
        g = gold[a] == gold[b]
        s = system[a] == system[b]
        tp += g and s
        fp += s and not g
        fn += g and not s
    return _prf(tp, fp, fn)


def pairwise_dedup(items: Iterable[Judged]) -> dict[str, float]:
    """Precision, recall, F1 gộp trùng theo cặp tin: cặp cùng sự vụ vàng so với cặp cùng sự vụ hệ thống."""
    rows = list(items)
    gold = {r.msg_id: str(r.gold.get("incident_id") or r.msg_id) for r in rows}
    system = {r.msg_id: str(r.incident_id or r.msg_id) for r in rows}
    return _pairwise_from_clusters(gold, system)


def queue_reduction_ratio(message_count: int, incident_count: int) -> float | None:
    """Tỉ lệ giảm hàng đợi: số tin trên số sự vụ (AC-F09-19); ``None`` khi chưa có sự vụ nào."""
    return round(message_count / incident_count, 3) if incident_count > 0 else None


def dedup_baselines(
    items: Iterable[Judged], contact_refs: Mapping[str, str | None]
) -> dict[str, dict[str, Any]]:
    """Hai cách làm cơ sở để đối chiếu với bộ gộp (F09 T036, AC-F09-19):
    ``no_merge`` ("không gộp") và ``phone_only`` ("chỉ gộp khi trùng số")."""
    rows = list(items)
    n = len(rows)
    gold = {r.msg_id: str(r.gold.get("incident_id") or r.msg_id) for r in rows}
    no_merge_pred = {r.msg_id: r.msg_id for r in rows}
    phone_pred = {
        r.msg_id: (f"contact:{ref}" if (ref := contact_refs.get(r.msg_id)) else f"msg:{r.msg_id}")
        for r in rows
    }
    phone_incidents = len(set(phone_pred.values()))
    return {
        "no_merge": {
            "label_vi": "không gộp",
            "pairwise": _pairwise_from_clusters(gold, no_merge_pred),
            "incidents": n,
            "queue_reduction_ratio": queue_reduction_ratio(n, n),
        },
        "phone_only": {
            "label_vi": "chỉ gộp khi trùng số",
            "pairwise": _pairwise_from_clusters(gold, phone_pred),
            "incidents": phone_incidents,
            "queue_reduction_ratio": queue_reduction_ratio(n, phone_incidents),
        },
    }


def _git_commit() -> str | None:
    """Mã commit đang đo (rút gọn 12 ký tự), ``None`` khi không có git."""
    git = shutil.which("git")
    if git is None:
        return None
    try:
        r = subprocess.run(  # noqa: S603 (tham số cố định, không có đầu vào người dùng)
            [git, "describe", "--always", "--dirty", "--abbrev=12", "--exclude=*"],
            cwd=Path(__file__).resolve().parents[4],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.strip() or None if r.returncode == 0 else None


def duplicate_handling(
    items: Iterable[Judged], flagged: Collection[frozenset[str]]
) -> dict[str, int | float | None]:
    """Số phận của mỗi tin trùng: đã gộp, chỉ gắn cờ cho người trực, hay không có dấu hiệu nào.

    Tin trùng là tin có ít nhất một tin ĐẾN TRƯỚC cùng sự vụ vàng. ``flagged``: các cặp sự vụ hệ thống đã gắn cờ. Độ phủ
    theo cặp (``pairwise_dedup``) không cho thấy cờ, trong khi F09 cố ý để ca không chắc cho người quyết.
    ``false_flags``: cặp cờ mà hai bên không chung sự vụ vàng nào.
    """
    rows = list(items)
    seen: dict[str, list[str | None]] = {}
    merged = only_flagged = missed = 0
    truth: dict[str, set[str]] = {}
    for r in rows:
        gold = r.gold.get("incident_id") or r.msg_id
        if r.incident_id:
            truth.setdefault(r.incident_id, set()).add(gold)
        before = seen.setdefault(gold, [])
        if before:
            if r.incident_id in before:
                merged += 1
            elif any(frozenset((r.incident_id or "", b or "")) in flagged for b in before):
                only_flagged += 1
            else:
                missed += 1
        before.append(r.incident_id)
    wrong = sum(1 for pair in flagged if not set.intersection(*(truth.get(i, set()) for i in pair)))
    total = merged + only_flagged + missed
    return {
        "duplicates": total,
        "merged": merged,
        "flagged": only_flagged,
        "missed": missed,
        "surfaced_rate": round((merged + only_flagged) / total, 3) if total else None,
        "flags": len(flagged),
        "false_flags": wrong,
    }


def _flagged_pairs(center: CommandCenter) -> set[frozenset[str]]:
    return {
        frozenset((e.incident_id, str(e.payload["other_incident_id"])))
        for e in center.ledger
        if e.action == "DEDUP_FLAG" and e.incident_id
    }


def _lower_than_gold(gold: str | None, level: str | None) -> bool:
    """Nhãn P1 mà hệ thống không xếp P1 (kể cả chuyển người duyệt); nhãn P2 mà hệ thống xếp P3."""
    if level is None:
        return False
    if gold == "P1":
        return level != "P1"
    return gold == "P2" and level == "P3"


def downgraded_as_suspect(items: Iterable[Judged]) -> dict[str, Any]:
    """Ca thật (nhãn không phải tin sai hay lỗi thời) bị xếp thấp hơn nhãn trong khi hệ thống gắn cờ nghi ngờ
    (AC-F04-16). Mục tiêu bằng 0 là ``[Mục tiêu]``."""
    ids = sorted(
        r.msg_id
        for r in items
        if r.suspect
        and not r.gold.get("is_false_or_stale")
        and _lower_than_gold(r.gold.get("urgency"), r.level)
    )
    return {"count": len(ids), "msg_ids": ids}


def dataset_header(scenario: Scenario) -> dict[str, Any]:
    """Tên kịch bản, vai trò tập, trạng thái rà nhãn và câu cảnh báo (AC-F04-12, FR-011).

    Vai trò thiếu hoặc lạ thì coi là tập phát triển; trạng thái rà nhãn thiếu thì coi là chưa rà.
    """
    role = scenario.meta.get("dataset_role")
    role = role if role in DATASET_ROLES else "phat_trien"
    review = str(scenario.meta.get("label_review_status") or "CHUA_RA_SOAT")
    parts = (["Số trên tập phát triển"] if role == "phat_trien" else []) + (
        ["nhãn chưa rà"] if review != REVIEWED else []
    )
    warning = None
    if parts:
        text = ", ".join(parts)
        warning = f"{text[0].upper()}{text[1:]}; không dùng làm kết quả"
    return {
        "scenario": scenario.scenario_id,
        "dataset_role": role,
        "label_review_status": review,
        "warning": warning,
    }


def _fields(req: ExtractedRequest | None) -> dict[str, Any] | None:
    if req is None:
        return None
    return {
        "vulnerable": [v.value for v in req.vulnerable],
        "hazards": [h.value for h in req.hazards],
        "people_count": req.people_count,
        "water_trend": req.water_trend.value,
        "reporter_is_victim": req.reporter_is_victim,
        "ward_code": req.location.commune_code,
    }


def _judged(
    sid: str,
    gold: Mapping[str, Any],
    inc: Incident | None,
    req: ExtractedRequest | None,
    arrival: Arrival | None,
    *,
    at_arrival: bool,
) -> Judged:
    if at_arrival:
        snap = arrival or Arrival(None)
        level, abstained, credibility = snap.level, snap.abstained, snap.credibility
    else:
        triage = inc.triage if inc else None
        level = triage.category.value if triage else None
        abstained = bool(triage and triage.abstained)
        credibility = inc.credibility if inc else 0.0
    flagged = bool(req and (req.is_reshare or req.says_already_safe))
    return Judged(
        msg_id=sid,
        gold=gold,
        fields=_fields(req),
        level=level,
        abstained=abstained,
        suspect=flagged or (level is not None and credibility < LOW_CREDIBILITY),
        incident_id=inc.incident_id if inc else None,
    )


def _score_u(center: CommandCenter, inc: Incident, now: datetime) -> float | None:
    """Điểm U của sự vụ khi chính điểm đó quyết mức; ``None`` khi luật, sàn mức hay người đã quyết trước."""
    if inc.triage is None or inc.triage.decided_by == ActorKind.HUMAN:
        return None
    s = center.settings
    # θ2 thấp nhất cho P2, cao nhất cho P3: mức đổi theo θ2 nghĩa là không gì khác quyết trước
    low, high = (
        triage(
            inc,
            now,
            abstain_below_confidence=s.abstain_below_extraction_confidence,
            theta1=s.triage_theta1,
            theta2=theta2,
        )
        for theta2 in (0.0, s.triage_theta1 - 0.001)
    )
    # U đúng bản ghi lúc hệ thống xếp mức. Chấm lại ở giờ cuối thì phần thời gian chờ đã kịch trần, U cao hơn khoảng 15 điểm
    return inc.triage.urgency if (low.category, high.category) == (Priority.P2, Priority.P3) else None


def message_rows(
    center: CommandCenter, scenario: Scenario, arrivals: Mapping[str, Arrival] | None = None
) -> list[dict[str, Any]]:
    """Một dòng cho mỗi tin có nhãn, theo thứ tự đến: mã và mức, KHÔNG có văn bản tin hay ghi chú của người gán nhãn.

    Đầu vào của script chỉ số F24 (``eval/metrics.py``), nơi cần từng tin để lấy mẫu lại theo sự vụ. ``level`` là mức
    lúc tin đến (thiếu ảnh chụp thì là mức cuối); ``system_cluster`` là mã tin đầu tiên của sự vụ do hệ thống gộp
    (mã sự vụ sinh ngẫu nhiên mỗi lượt nên không dùng); ``queue_rank`` là chỗ của sự vụ trong hàng đợi sau tin cuối;
    ``commune`` là mã xã máy đọc từ chính tin đó, để đặt cạnh xã người làm tay chọn (``eval/human_baseline.py``);
    ``score_u`` là điểm U của sự vụ sau tin cuối khi mức do điểm đó quyết, để áp ngưỡng conformal lên kết quả đã lưu mà
    không phát lại (``eval/conformal_report.py``).
    """
    require_frozen(center.settings.data_dir, scenario)
    src_to_msg = {m.source_ref: m.msg_id for m in center.store.messages.values() if m.source_ref}
    ranks = {r["incident_id"]: i for i, r in enumerate(center.queue())}
    snaps = arrivals or {}
    end = max(map(scenario.at, scenario.messages))
    scores = {i.incident_id: _score_u(center, i, end) for i in center.store.incidents.values()}
    first_of: dict[str, str] = {}
    out: list[dict[str, Any]] = []
    for order, m in enumerate(scenario.messages):
        gold, mid = scenario.labels.get(m.msg_id), src_to_msg.get(m.msg_id)
        if gold is None or mid is None:
            continue
        iid = center.store.msg_to_incident.get(mid)
        inc = center.store.incidents.get(iid) if iid else None
        j = _judged(
            m.msg_id,
            gold,
            inc,
            center._requests.get(mid),
            snaps.get(m.msg_id),
            at_arrival=arrivals is not None,
        )
        out.append(
            {
                "msg_id": m.msg_id,
                "order": order,
                "gold_incident": gold.get("incident_id") or m.msg_id,
                "gold_urgency": gold.get("urgency"),
                "gold_false_or_stale": bool(gold.get("is_false_or_stale")),
                "gold_commune": gold.get("ward_code"),
                "commune": (j.fields or {}).get("ward_code"),
                "level": j.level,
                "abstained": j.abstained,
                "suspect": j.suspect,
                "system_cluster": first_of.setdefault(iid, m.msg_id) if iid else None,
                "final_level": inc.triage.category.value if inc and inc.triage else None,
                "queue_rank": ranks.get(iid) if iid else None,
                "score_u": scores.get(iid) if iid else None,
            }
        )
    return out


def _priority_block(items: list[Judged]) -> dict[str, Any]:
    return {**priority_metrics(items), "true_downgraded_as_suspect": downgraded_as_suspect(items)}


def evaluate(
    center: CommandCenter, scenario: Scenario, arrivals: Mapping[str, Arrival] | None = None
) -> dict[str, Any]:
    """Chấm một lượt phát. ``arrivals``: ảnh chụp mức sau từng tin (``ReplayRunner.arrivals``); thiếu thì chấm theo
    trạng thái cuối. Tập giữ riêng khác sổ đóng băng thì không chấm (``FrozenMismatchError``, AC-F04-18)."""
    src_to_msg = {m.source_ref: m.msg_id for m in center.store.messages.values() if m.source_ref}
    header = {
        **dataset_header(scenario),
        "frozen_hash_ok": require_frozen(center.settings.data_dir, scenario),
    }
    scenario_ids = [m.msg_id for m in scenario.messages]
    coverage = {
        "unlabeled_msg_ids": sorted(sid for sid in scenario_ids if sid not in scenario.labels),
        "not_injected_msg_ids": sorted((set(scenario_ids) | set(scenario.labels)) - set(src_to_msg)),
    }
    rows = []
    contact_refs: dict[str, str | None] = {}
    for sid, gold in scenario.labels.items():
        mid = src_to_msg.get(sid)
        if mid is None:
            continue
        iid = center.store.msg_to_incident.get(mid)
        inc = center.store.incidents.get(iid) if iid else None
        req = center._requests.get(mid)
        raw = center.store.messages.get(mid)
        contact_refs[sid] = (req.contact_ref if req and req.contact_ref else None) or (
            raw.contact_ref if raw and raw.contact_ref else None
        )
        rows.append((sid, gold, inc, req))
    n = len(rows)
    if n == 0:
        return {**header, "messages": 0, **coverage}

    extracts = [e.payload for e in center.ledger if e.action == "EXTRACT"]
    escalated = sum(1 for p in extracts if p.get("escalated"))
    need_look = sum(1 for p in extracts if p.get("needs_review"))
    at_arrival = arrivals is not None
    snaps = arrivals or {}
    final = [_judged(sid, g, inc, req, None, at_arrival=False) for sid, g, inc, req in rows]
    scored = (
        [_judged(sid, g, inc, req, snaps.get(sid), at_arrival=True) for sid, g, inc, req in rows]
        if at_arrival
        else final
    )
    main = _priority_block(scored)

    # --- mức ưu tiên theo SỰ VỤ, như eval/PROTOCOL.md 3.1 và eval/metrics.py: sự vụ vàng P1 được bắt nếu tin P1 ĐẦU
    # TIÊN của nó được xếp P1. Đo đúng câu hỏi vận hành "có bỏ sót hộ nguy hiểm tính mạng không".
    order = {sid: i for i, sid in enumerate(scenario_ids)}
    first_p1: dict[str, Judged] = {}
    for j in sorted(scored, key=lambda j: order.get(j.msg_id, len(order))):
        if j.gold.get("urgency") == "P1":
            first_p1.setdefault(j.gold.get("incident_id") or j.msg_id, j)
    inc_missed = [gid for gid, j in first_p1.items() if j.level != "P1"]
    sys_p1_incs: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        if _is_p1(r[2]):
            sys_p1_incs[r[2].incident_id].add(r[1].get("incident_id") or r[0])
    inc_fp = sum(1 for golds in sys_p1_incs.values() if golds.isdisjoint(first_p1))

    # --- vị trí (theo tin, dùng kết quả trích xuất của chính tin đó)
    with_gold_loc = [r for r in rows if r[1].get("admin_new")]
    loc_hit = sum(
        1 for r in with_gold_loc if r[3] and _ward(r[3].location.commune_name) == _ward(r[1]["admin_new"])
    )
    resolved = sum(1 for r in rows if r[3] and r[3].location.commune_code)

    # --- nhóm dễ tổn thương
    v_tp = v_fp = v_fn = 0
    for r in rows:
        g = set(r[1].get("vulnerable") or [])
        s = {v.value for v in r[3].vulnerable} if r[3] else set()
        v_tp += len(g & s)
        v_fp += len(s - g)
        v_fn += len(g - s)

    # --- tin sai/lỗi thời có bị gắn cờ không
    stale = [r for r in rows if r[1].get("is_false_or_stale")]
    stale_flag = sum(1 for r in stale if r[3] and (r[3].says_already_safe or r[3].is_reshare))

    by_source: dict[str, int] = defaultdict(int)
    for r in rows:
        if r[3]:
            by_source[r[3].source.value] += 1

    incidents_system = len({j.incident_id or j.msg_id for j in final})
    flagged_pairs = _flagged_pairs(center)
    return {
        **header,
        "measured_meta": {
            "label": "da_do",
            "scenario": scenario.scenario_id,
            "dataset_role": header["dataset_role"],
            "commit": _git_commit(),
        },
        "scoring": "at_arrival" if at_arrival else "final_state",
        "messages": n,
        "incidents_system": incidents_system,
        "incidents_gold": len({r[1].get("incident_id") or r[0] for r in rows}),
        "queue_reduction_ratio": queue_reduction_ratio(n, incidents_system),
        "p1_recall": main["p1_recall"],
        "p1_precision": main["p1_precision"],
        "p1_missed": main["p1_missed"],
        "p1_undertriage_rate": main["p1_undertriage_rate"],
        "incident_p1_recall": round(1 - len(inc_missed) / len(first_p1), 3) if first_p1 else None,
        "incident_p1_precision": round((len(sys_p1_incs) - inc_fp) / len(sys_p1_incs), 3)
        if sys_p1_incs
        else None,
        "incident_p1_missed": inc_missed,
        "urgency_accuracy": main["urgency_accuracy"],
        "abstained_rate": main["abstained_rate"],
        "true_downgraded_as_suspect": main["true_downgraded_as_suspect"],
        "final_state": _priority_block(final),
        "dedup_pairwise": pairwise_dedup(final),
        "dedup_flag_count": len(flagged_pairs),
        "dedup_baselines": dedup_baselines(final, contact_refs),
        "duplicate_handling": duplicate_handling(final, flagged_pairs),
        "field_f1": field_f1(final),
        "location_commune_accuracy": round(loc_hit / len(with_gold_loc), 3) if with_gold_loc else None,
        "location_resolved_rate": round(resolved / n, 3),
        "vulnerable_micro": _prf(v_tp, v_fp, v_fn),
        "stale_flag_recall": round(stale_flag / len(stale), 3) if stale else None,
        **coverage,
        "extraction_sources": dict(by_source),
        # F07 T042 (AC-F07-19): tỷ lệ tin chuyển lên mô hình lớn; mục tiêu khoảng 15% [Mục tiêu]. 0 khi không gọi mô hình
        "escalation_rate": round(escalated / len(extracts), 3) if extracts else 0.0,
        "needs_review_rate": round(need_look / len(extracts), 3) if extracts else 0.0,
        "ledger_entries": len(center.ledger),
        "ledger_valid": center.ledger.check()["valid"],
        "ledger_violations": len(audit(center.ledger)),  # AG4, I1, I6 (F02 T038); mục tiêu 0 là [Mục tiêu]
    }


def _is_p1(inc: Incident | None) -> bool:
    return bool(inc and inc.triage and inc.triage.category.value == "P1")
