"""Đo hệ thống trên kịch bản có nhãn vàng. Đây là chỗ con số "đo được" sinh ra (bất biến 8).

Chỉ số chính (đề án mục 8 — chỉ số an toàn đặt trước chỉ số tiện lợi):
* ``p1_recall`` — tỷ lệ tin P1 (nhãn vàng) nằm trong sự vụ được hệ thống xếp P1. Mục tiêu ≥ 0,95.
* ``p1_precision``, ``urgency_accuracy`` (tính cả ca từ chối tự quyết là "chưa xếp").
* gộp trùng: precision/recall/F1 theo cặp tin.
* vị trí: tỷ lệ khớp xã mới; tỷ lệ tin có vị trí.
* nhóm dễ tổn thương: micro-F1 theo tin.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from typing import Any

from cuunan.domain.models import Incident
from cuunan.ledger.audit import audit
from cuunan.nlp.normalize import fold
from cuunan.replay.scenario import Scenario
from cuunan.service.center import CommandCenter


def _prf(tp: int, fp: int, fn: int) -> dict[str, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3)}


def _ward(s: str | None) -> str:
    if not s:
        return ""
    head = fold(s.split(",")[0])
    for prefix in ("xa ", "phuong ", "thi tran ", "dac khu "):
        head = head.removeprefix(prefix)
    return head.strip()


def evaluate(center: CommandCenter, scenario: Scenario) -> dict[str, Any]:
    src_to_msg = {m.source_ref: m.msg_id for m in center.store.messages.values() if m.source_ref}
    rows = []
    for sid, gold in scenario.labels.items():
        mid = src_to_msg.get(sid)
        if mid is None:
            continue
        iid = center.store.msg_to_incident.get(mid)
        inc = center.store.incidents.get(iid) if iid else None
        req = center._requests.get(mid)
        rows.append((sid, gold, inc, req))
    n = len(rows)
    if n == 0:
        return {"messages": 0}

    # --- mức ưu tiên
    gold_p1 = [r for r in rows if r[1].get("urgency") == "P1"]
    sys_p1 = [r for r in rows if r[2] and r[2].triage and r[2].triage.category.value == "P1"]
    tp = sum(1 for r in gold_p1 if r in sys_p1)
    exact = sum(1 for r in rows if r[2] and r[2].triage and r[2].triage.category.value == r[1].get("urgency"))
    abstained = sum(1 for r in rows if r[2] and r[2].triage and r[2].triage.abstained)
    missed_p1 = [r[0] for r in gold_p1 if r not in sys_p1]

    # --- mức ưu tiên theo SỰ VỤ: sự vụ vàng là P1 nếu có tin P1; hệ thống bắt được nếu sự vụ chứa tin
    # đầu tiên của nó đang ở P1. Đo đúng câu hỏi vận hành "có bỏ sót hộ nguy hiểm tính mạng không".
    gold_inc_p1: dict[str, bool] = defaultdict(bool)
    first_row: dict[str, tuple] = {}
    for r in rows:
        gid = r[1].get("incident_id") or r[0]
        gold_inc_p1[gid] |= r[1].get("urgency") == "P1"
        first_row.setdefault(gid, r)
    inc_tp = sum(1 for gid, is_p1 in gold_inc_p1.items() if is_p1 and _is_p1(first_row[gid][2]))
    inc_missed = [gid for gid, is_p1 in gold_inc_p1.items() if is_p1 and not _is_p1(first_row[gid][2])]
    sys_p1_incs: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        if _is_p1(r[2]):
            sys_p1_incs[r[2].incident_id].add(r[1].get("incident_id") or r[0])
    inc_fp = sum(1 for golds in sys_p1_incs.values() if not any(gold_inc_p1[g] for g in golds))

    # --- gộp trùng theo cặp
    gold_cluster = {r[0]: r[1].get("incident_id") or r[0] for r in rows}
    sys_cluster = {r[0]: r[2].incident_id if r[2] else r[0] for r in rows}
    d_tp = d_fp = d_fn = 0
    for a, b in combinations(gold_cluster, 2):
        g = gold_cluster[a] == gold_cluster[b]
        s = sys_cluster[a] == sys_cluster[b]
        d_tp += g and s
        d_fp += s and not g
        d_fn += g and not s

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

    return {
        "messages": n,
        "incidents_system": len({sys_cluster[k] for k in sys_cluster}),
        "incidents_gold": len(set(gold_cluster.values())),
        "p1_recall": round(tp / len(gold_p1), 3) if gold_p1 else None,
        "p1_precision": round(tp / len(sys_p1), 3) if sys_p1 else None,
        "p1_missed": missed_p1,
        "incident_p1_recall": round(inc_tp / sum(gold_inc_p1.values()), 3)
        if any(gold_inc_p1.values())
        else None,
        "incident_p1_precision": round((len(sys_p1_incs) - inc_fp) / len(sys_p1_incs), 3)
        if sys_p1_incs
        else None,
        "incident_p1_missed": inc_missed,
        "urgency_accuracy": round(exact / n, 3),
        "abstained_rate": round(abstained / n, 3),
        "dedup_pairwise": _prf(d_tp, d_fp, d_fn),
        "location_commune_accuracy": round(loc_hit / len(with_gold_loc), 3) if with_gold_loc else None,
        "location_resolved_rate": round(resolved / n, 3),
        "vulnerable_micro": _prf(v_tp, v_fp, v_fn),
        "stale_flag_recall": round(stale_flag / len(stale), 3) if stale else None,
        "extraction_sources": dict(by_source),
        "ledger_entries": len(center.ledger),
        "ledger_valid": center.ledger.check()["valid"],
        "ledger_violations": len(audit(center.ledger)),  # AG4, I1, I6 (F02 T038); mục tiêu 0 là [Mục tiêu]
    }


def _is_p1(inc: Incident | None) -> bool:
    return bool(inc and inc.triage and inc.triage.category.value == "P1")
