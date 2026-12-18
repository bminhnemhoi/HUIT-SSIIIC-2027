"""Bảng chỉ số có khoảng tin cậy và danh sách ca hỏng (F24 T026, T027, T029; AC-F24-02, AC-F24-16, AC-F24-17).

Đầu vào là tệp do ``cuunan-replay --rows`` ghi: mỗi tin một dòng gồm mã và mức, không có văn bản tin. Đầu ra gồm
``summary.json``, ``report.json`` và ``report.md``; nhóm an toàn luôn đứng đầu. Định nghĩa chỉ số theo
``eval/PROTOCOL.md`` mục 3.

Khoảng tin cậy: bootstrap phân vị 95%, lấy mẫu lại theo SỰ VỤ vàng, vì các tin của cùng một hộ không độc lập
(research R9). Tỷ lệ tính theo sự vụ có thêm khoảng Wilson: khi tỷ lệ bằng đúng 0 hoặc 1 thì bootstrap cho khoảng rộng
bằng 0 và trông chắc chắn hơn thực tế, còn Wilson vẫn cho thấy cỡ mẫu nhỏ tới đâu.

Chạy ở gốc repo, bằng venv của backend:
  python eval/metrics.py --mode kham-pha --replay luot-s1.json --seed 2026 --out eval/results/<mã lượt>

Mã thoát: 0 khi xong; 1 khi có ca thật bị hạ mức vì nghi giả; 2 khi chế độ ``ket-qua`` bị từ chối.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # chạy bằng ``python eval/metrics.py``
    sys.path.insert(0, str(ROOT))

from eval.freeze import DEFAULT_FROZEN_MD, FreezeError, protocol_exploratory_metrics, verify  # noqa: E402
from eval.run_summary import REVIEWED, build_summary, normalise_role  # noqa: E402

PROTOCOL = ROOT / "eval" / "PROTOCOL.md"
LEVELS = ("P1", "P2", "P3")
TO_HUMAN = "CHO_NGUOI_DUYET"
ROUNDS = 2000
NOT_MEASURED = "chưa đo"
Z95 = 1.959964

Weights = Mapping[str, int]
Value = tuple[float | None, int]


class MetricsRefusedError(ValueError):
    """Chế độ ``ket-qua`` bị từ chối: băm lệch, tập không phải giữ riêng hoặc nhãn chưa rà."""


@dataclass(frozen=True, slots=True)
class Row:
    """Một tin đã chấm. ``cluster``: sự vụ theo hệ thống; ``queue_rank``: chỗ của sự vụ đó trong hàng đợi."""

    msg_id: str
    order: int
    gold_incident: str
    gold: str | None
    false_or_stale: bool
    level: str | None
    suspect: bool
    cluster: str
    queue_rank: int | None

    @classmethod
    def read(cls, d: Mapping[str, Any]) -> Row:
        return cls(
            msg_id=str(d["msg_id"]),
            order=int(d["order"]),
            gold_incident=str(d["gold_incident"]),
            gold=d.get("gold_urgency"),
            false_or_stale=bool(d.get("gold_false_or_stale")),
            level=d.get("level"),
            suspect=bool(d.get("suspect")),
            cluster=str(d.get("system_cluster") or d["msg_id"]),
            queue_rank=d.get("queue_rank"),
        )


def _downgraded_as_fake(r: Row) -> bool:
    """Ca thật bị xếp thấp hơn nhãn trong khi hệ thống gắn cờ nghi ngờ; cùng định nghĩa với bộ chấm F04."""
    if not r.suspect or r.false_or_stale or r.level is None:
        return False
    return (r.gold == "P1" and r.level != "P1") or (r.gold == "P2" and r.level == "P3")


class Table:
    """Các đếm theo sự vụ vàng, để mỗi vòng bootstrap chỉ là một phép cộng có trọng số."""

    def __init__(self, rows: Iterable[Row], *, time_s: Mapping[str, float] | None = None) -> None:
        self.rows = sorted(rows, key=lambda r: (r.order, r.msg_id))
        if not self.rows:
            raise ValueError("lượt chạy không có tin nào có nhãn")
        self.by_gold: dict[str, list[Row]] = defaultdict(list)
        for r in self.rows:
            self.by_gold[r.gold_incident].append(r)
        self.clusters = sorted(self.by_gold)
        self.ones: Weights = dict.fromkeys(self.clusters, 1)
        self.first_p1 = {
            g: p1[0] for g, rs in self.by_gold.items() if (p1 := [r for r in rs if r.gold == "P1"])
        }
        # cặp tin: trong cùng sự vụ vàng (đúng hoặc sót) và giữa hai sự vụ vàng (gộp nhầm)
        self.pair_tp: Counter[str] = Counter()
        self.pair_fn: Counter[str] = Counter()
        self.pair_fp: Counter[tuple[str, str]] = Counter()
        for a, b in combinations(self.rows, 2):
            same_system = a.cluster == b.cluster
            if a.gold_incident == b.gold_incident:
                (self.pair_tp if same_system else self.pair_fn)[a.gold_incident] += 1
            elif same_system:
                self.pair_fp[(a.gold_incident, b.gold_incident)] += 1
        # hàng đợi: mỗi mục là một sự vụ của hệ thống, tính cho sự vụ vàng của tin ĐẦU TIÊN trong mục
        entries: dict[str, Row] = {}
        for r in self.rows:
            entries.setdefault(r.cluster, r)
        self.has_queue = all(r.queue_rank is not None for r in entries.values())
        self.queue = [
            r.gold_incident for r in sorted(entries.values(), key=lambda r: (r.queue_rank or 0, r.order))
        ]
        self.time_s = dict(time_s or {})

    def _sum(self, w: Weights, of: Callable[[Row], bool]) -> int:
        return sum(w.get(r.gold_incident, 0) for r in self.rows if of(r))


def _ratio(num: float, den: float) -> Value:
    return (num / den if den else None), int(den)


def _p1_share(outcome: Callable[[Row], bool]) -> Callable[[Table, Weights], Value]:
    """Tỷ lệ sự vụ vàng P1 mà tại tin P1 ĐẦU TIÊN của nó hệ thống cho kết cục ``outcome``."""

    def of(t: Table, w: Weights) -> Value:
        den = sum(w.get(g, 0) for g in t.first_p1)
        return _ratio(sum(w.get(g, 0) for g, r in t.first_p1.items() if outcome(r)), den)

    return of


def _fake_count(t: Table, w: Weights) -> Value:
    return float(t._sum(w, _downgraded_as_fake)), t._sum(w, lambda r: not r.false_or_stale)


def _dedup(part: str) -> Callable[[Table, Weights], Value]:
    def of(t: Table, w: Weights) -> Value:
        tp = sum(n * w.get(g, 0) for g, n in t.pair_tp.items())
        fn = sum(n * w.get(g, 0) for g, n in t.pair_fn.items())
        fp = sum(n * w.get(a, 0) * w.get(b, 0) for (a, b), n in t.pair_fp.items())
        if part == "precision":
            return _ratio(tp, tp + fp)
        if part == "recall":
            return _ratio(tp, tp + fn)
        return _ratio(2 * tp, 2 * tp + fp + fn)

    return of


def _macro_f1(t: Table, w: Weights) -> Value:
    """Trung bình F1 của P1, P2, P3. Tin chuyển người hay chưa xếp là bỏ sót của mức vàng, không phải một lớp."""
    scores = []
    for level in LEVELS:
        tp = t._sum(w, lambda r, v=level: r.gold == v and r.level == v)
        wrong = t._sum(w, lambda r, v=level: (r.gold == v) != (r.level == v))
        if tp or wrong:
            scores.append(2 * tp / (2 * tp + wrong))
    return (sum(scores) / len(scores) if scores else None), t._sum(w, lambda r: r.gold in LEVELS)


def _p1_precision(t: Table, w: Weights) -> Value:
    return _ratio(
        t._sum(w, lambda r: r.level == "P1" and r.gold == "P1"), t._sum(w, lambda r: r.level == "P1")
    )


def _abstained(t: Table, w: Weights) -> Value:
    return _ratio(t._sum(w, lambda r: r.level == TO_HUMAN), t._sum(w, lambda _: True))


def _accepted_error(t: Table, w: Weights) -> Value:
    return _ratio(
        t._sum(w, lambda r: r.level in LEVELS and r.level != r.gold), t._sum(w, lambda r: r.level in LEVELS)
    )


def _queue_hit(t: Table, w: Weights) -> Value:
    """Với N sự vụ P1 thật, N mục đầu hàng đợi chạm được bao nhiêu phần trong số đó.

    So được cả với cách làm không xếp mức (thứ tự đến). Mục trùng của một hộ đã chạm tốn một chỗ mà không thêm gì;
    mục gộp nhầm nhiều hộ chỉ tính hộ của tin đầu, nên gộp bừa không được lợi.
    """
    n = sum(w.get(g, 0) for g in t.first_p1)
    if not n or not t.has_queue:
        return None, n
    left = n
    reached: dict[str, int] = {}
    for g in t.queue:
        take = min(w.get(g, 0), left)
        if take and g in t.first_p1:
            reached[g] = max(reached.get(g, 0), take)
        left -= take
        if not left:
            break
    return sum(reached.values()) / n, n


def percentile(values: Sequence[float], q: float) -> float:
    """Phân vị nội suy tuyến tính của dãy đã sắp."""
    pos = (len(values) - 1) * q
    low = math.floor(pos)
    high = min(low + 1, len(values) - 1)
    return values[low] + (values[high] - values[low]) * (pos - low)


def _time(q: float) -> Callable[[Table, Weights], Value]:
    def of(t: Table, w: Weights) -> Value:
        xs = sorted(
            t.time_s[r.msg_id]
            for r in t.rows
            if r.msg_id in t.time_s
            for _ in range(w.get(r.gold_incident, 0))
        )
        return (percentile(xs, q) if xs else None), len(xs)

    return of


@dataclass(frozen=True, slots=True)
class Metric:
    name: str
    group: str  # "safety" hoặc "utility"
    label_vi: str
    unit: str  # "tỷ lệ", "ca", "giây"
    of: Callable[[Table, Weights], Value]
    by_incident: bool = False  # tỷ lệ trên sự vụ độc lập: kèm khoảng Wilson


METRICS: tuple[Metric, ...] = (
    Metric(
        "incident_p1_recall",
        "safety",
        "Sự vụ P1 được xếp P1 ngay khi tin P1 đầu tiên đến",
        "tỷ lệ",
        _p1_share(lambda r: r.level == "P1"),
        by_incident=True,
    ),
    Metric(
        "p1_under_triage_rate",
        "safety",
        "Sự vụ P1 bị xếp P2, P3 hoặc chưa xếp",
        "tỷ lệ",
        _p1_share(lambda r: r.level not in ("P1", TO_HUMAN)),
        by_incident=True,
    ),
    Metric(
        "p1_to_human_rate",
        "safety",
        "Sự vụ P1 được chuyển cho người xem",
        "tỷ lệ",
        _p1_share(lambda r: r.level == TO_HUMAN),
        by_incident=True,
    ),
    Metric("true_case_downgraded_as_fake", "safety", "Ca thật bị hạ mức vì nghi giả", "ca", _fake_count),
    Metric(
        "time_to_triage_s_median", "utility", "Từ lúc nhận tin tới khi có mức, trung vị", "giây", _time(0.5)
    ),
    Metric("time_to_triage_s_p90", "utility", "Từ lúc nhận tin tới khi có mức, p90", "giây", _time(0.9)),
    Metric(
        "dedup_pairwise_precision",
        "utility",
        "Gộp trùng: độ chính xác theo cặp tin",
        "tỷ lệ",
        _dedup("precision"),
    ),
    Metric("dedup_pairwise_recall", "utility", "Gộp trùng: độ phủ theo cặp tin", "tỷ lệ", _dedup("recall")),
    Metric("dedup_pairwise_f1", "utility", "Gộp trùng: F1 theo cặp tin", "tỷ lệ", _dedup("f1")),
    Metric("priority_macro_f1", "utility", "Macro-F1 ba mức P1, P2, P3", "tỷ lệ", _macro_f1),
    Metric("p1_precision", "utility", "Tin hệ thống xếp P1 mà nhãn cũng là P1", "tỷ lệ", _p1_precision),
    Metric(
        "p1_in_first_n",
        "utility",
        "Sự vụ P1 nằm trong N mục đầu hàng đợi (N là số sự vụ P1)",
        "tỷ lệ",
        _queue_hit,
    ),
    Metric("abstained_rate", "utility", "Tin được chuyển cho người xem", "tỷ lệ", _abstained),
    Metric("accepted_error_rate", "utility", "Sai mức trong phần hệ thống tự xếp", "tỷ lệ", _accepted_error),
)
SAFETY = (*(m.name for m in METRICS if m.group == "safety"), "invariant_violations")


def wilson(p: float, n: int) -> tuple[float, float]:
    """Khoảng Wilson 95% cho một tỷ lệ trên ``n`` đơn vị độc lập."""
    z2 = Z95 * Z95
    centre = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = Z95 * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def resamples(clusters: Sequence[str], seed: int, rounds: int) -> list[Weights]:
    """Trọng số của từng vòng bootstrap. Cùng hạt giống và cùng tập sự vụ thì cùng dãy, nên hai hệ thống so được theo cặp."""
    rng = random.Random(seed)
    return [Counter(rng.choices(clusters, k=len(clusters))) for _ in range(rounds)]


def _r(x: float | None) -> float | None:
    return None if x is None else round(x, 4)


def _interval(point: float, values: list[float]) -> tuple[float, float]:
    """Khoảng phân vị 95%, nới cho chứa giá trị điểm (phân vị của thống kê lệch có thể không chứa nó)."""
    values.sort()
    return min(percentile(values, 0.025), point), max(percentile(values, 0.975), point)


def compute(table: Table, *, seed: int, rounds: int = ROUNDS) -> dict[str, dict[str, Any]]:
    """Mọi chỉ số trong ``METRICS``: giá trị, cỡ mẫu, khoảng tin cậy. Không tính được thì ``value`` là "chưa đo"."""
    draws = resamples(table.clusters, seed, rounds)
    out: dict[str, dict[str, Any]] = {}
    for m in METRICS:
        point, n = m.of(table, table.ones)
        entry: dict[str, Any] = {"group": m.group, "label_vi": m.label_vi, "unit": m.unit, "n": n}
        if point is None:
            out[m.name] = {**entry, "value": NOT_MEASURED, "ci_low": None, "ci_high": None}
            continue
        values = [v for w in draws if (v := m.of(table, w)[0]) is not None]
        low, high = _interval(point, values)
        entry |= {"value": _r(point), "ci_low": _r(low), "ci_high": _r(high)}
        if m.by_incident:
            entry["wilson_low"], entry["wilson_high"] = (_r(x) for x in wilson(point, n))
        out[m.name] = entry
    return out


def compare(full: Table, other: Table, *, seed: int, rounds: int = ROUNDS) -> dict[str, dict[str, Any]]:
    """Chênh lệch ``other − full`` của từng chỉ số, lấy mẫu lại THEO CẶP trên cùng sự vụ (AC-F24-23)."""
    if full.clusters != other.clusters:
        raise ValueError("hai lượt chạy không cùng tập sự vụ vàng, không so theo cặp được")
    draws = resamples(full.clusters, seed, rounds)
    out: dict[str, dict[str, Any]] = {}
    for m in METRICS:
        a, b = m.of(full, full.ones)[0], m.of(other, other.ones)[0]
        if a is None or b is None:
            continue
        diffs = [
            y - x
            for w in draws
            if (x := m.of(full, w)[0]) is not None and (y := m.of(other, w)[0]) is not None
        ]
        low, high = _interval(b - a, diffs)
        out[m.name] = {"delta": _r(b - a), "ci_low": _r(low), "ci_high": _r(high), "unit": m.unit}
    return out


def failing_cases(table: Table) -> list[dict[str, Any]]:
    """Ca hỏng theo mã tin và mã sự vụ, ca an toàn trước. Không có văn bản tin."""
    out: list[tuple[int, int, dict[str, Any]]] = []

    def add(rank: int, r: Row, reason: str, **extra: Any) -> None:
        out.append(
            (rank, r.order, {"msg_id": r.msg_id, "incident_id": r.gold_incident, "reason": reason, **extra})
        )

    first_of: dict[str, Row] = {}
    for r in table.rows:
        if _downgraded_as_fake(r):
            add(0, r, "HA_VI_NGHI_GIA", gold=r.gold, level=r.level)
        if r.gold == "P1" and r.level != "P1":
            add(1, r, "P1_CHUYEN_NGUOI" if r.level == TO_HUMAN else "P1_XEP_THAP", gold=r.gold, level=r.level)
        elif r.level in LEVELS and r.level != r.gold:
            add(3, r, "SAI_MUC", gold=r.gold, level=r.level)
        head = first_of.setdefault(r.cluster, r)
        if head.gold_incident != r.gold_incident:
            add(2, r, "GOP_NHAM", with_incident=head.gold_incident)
    for rs in table.by_gold.values():
        for r in rs[1:]:
            if all(r.cluster != earlier.cluster for earlier in rs[: rs.index(r)]):
                add(2, r, "GOP_SOT", first_msg_id=rs[0].msg_id)
    return [entry for _, _, entry in sorted(out, key=lambda x: (x[0], x[1], x[2]["reason"]))]


def cost(
    run: Mapping[str, Any], n_messages: int, llm_usage: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """Chi phí trên 1.000 yêu cầu (AC-F24-17). Không có số token thật thì "chưa đo", không ước lượng.

    ``llm_usage`` là bảng dùng mô hình đo thật của lượt phát lại (F25 T024,
    specs/025-observability/contracts/replay-llm-usage.schema.json); có bảng thì lấy tổng ở đó.
    """
    provider = run.get("requested_provider")
    seconds = run.get("duration_s")
    per_request = round(seconds / n_messages, 4) if seconds and n_messages else NOT_MEASURED
    if llm_usage is not None and provider not in ("none", "ollama"):
        return _cost_from_llm_usage(llm_usage, n_messages, per_request)
    if provider in ("none", "ollama"):
        note = "không gọi mô hình" if provider == "none" else "mô hình chạy trên máy của đội"
        return {
            "value": 0,
            "unit": "đồng/1.000 yêu cầu",
            "machine_s_per_request": per_request,
            "note_vi": note,
        }
    usage, prices = run.get("token_usage"), run.get("pricing")
    if usage and prices:
        paid = usage["input"] * prices["input_per_mtok"] + usage["output"] * prices["output_per_mtok"]
        return {
            "value": round(paid / 1e6 / n_messages * 1000, 4),
            "unit": f"{prices['currency']}/1.000 yêu cầu",
            "machine_s_per_request": per_request,
            "note_vi": f"bảng giá ngày {prices['date']}",
        }
    return {
        "value": NOT_MEASURED,
        "unit": "đồng/1.000 yêu cầu",
        "machine_s_per_request": per_request,
        "note_vi": "lượt chạy không ghi số token",
    }


def _cost_from_llm_usage(usage: Mapping[str, Any], n_messages: int, per_request: Any) -> dict[str, Any]:
    status, total = usage.get("cost_status"), usage.get("total_cost_usd")
    dates = sorted({m["price_as_of"] for m in usage.get("models", []) if m.get("price_as_of")})
    if status == "khong_goi_mo_hinh":
        return {
            "value": 0,
            "unit": "USD/1.000 yêu cầu",
            "machine_s_per_request": per_request,
            "note_vi": "không gọi mô hình (bảng llm_usage của lượt chạy)",
        }
    if status in ("do_duoc", "mo_hinh_cuc_bo") and isinstance(total, int | float) and n_messages:
        when = f"bảng giá ngày {', '.join(dates)}" if dates else "mô hình chạy trên máy của đội"
        return {
            "value": round(total / n_messages * 1000, 4),
            "unit": "USD/1.000 yêu cầu",
            "machine_s_per_request": per_request,
            "note_vi": f"{when} (bảng llm_usage của lượt chạy)",
        }
    unmeasured = sum(int(m.get("calls_unmeasured") or 0) for m in usage.get("models", []))
    return {
        "value": NOT_MEASURED,
        "unit": "USD/1.000 yêu cầu",
        "machine_s_per_request": per_request,
        "note_vi": (
            f"còn lần gọi mô hình chưa có chi phí (thiếu số token: {unmeasured} lần, hoặc mô hình thiếu trong bảng giá);"
            " không cộng một phần thành tổng"
        ),
    }


def _lf_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def check_inputs(
    replay: Mapping[str, Any],
    mode: str,
    *,
    root: Path = ROOT,
    frozen: Path = DEFAULT_FROZEN_MD,
    protocol: Path = PROTOCOL,
) -> dict[str, str]:
    """Băm của các tệp đầu vào. ``ket-qua`` đòi: tập giữ riêng, nhãn đã rà, đủ tin, băm khớp sổ đóng băng."""
    files = dict((replay.get("run") or {}).get("files") or {})
    if mode != "ket-qua":
        return files
    if normalise_role(replay.get("dataset_role")) != "giu-rieng":
        raise MetricsRefusedError("chế độ ket-qua chỉ nhận tập giữ riêng")
    if replay.get("label_review_status") != REVIEWED:
        raise MetricsRefusedError("nhãn của tập chưa được người rà (label_review_status khác DA_RA_SOAT)")
    if (replay.get("run") or {}).get("limit") or replay.get("not_injected_msg_ids"):
        raise MetricsRefusedError("lượt chạy không phát đủ tin của tập")
    if not files:
        raise MetricsRefusedError("lượt chạy không ghi băm tệp kịch bản; chạy lại bằng cuunan-replay --rows")
    registered: dict[str, str] = {}
    for rel, digest in files.items():
        path = root / rel
        if not path.exists():
            raise MetricsRefusedError(f"không thấy tệp {rel}")
        if _lf_digest(path) != digest:
            raise MetricsRefusedError(f"tệp {rel} đã đổi sau lượt chạy")
        registered[rel] = _registered(path, root, frozen)
    registered[protocol.resolve().relative_to(root.resolve()).as_posix()] = _registered(
        protocol, root, frozen
    )
    return registered


def _registered(path: Path, root: Path, frozen: Path) -> str:
    try:
        return verify(path, "ket-qua", frozen_path=frozen, root=root).expected_sha256 or ""
    except FreezeError as exc:
        raise MetricsRefusedError(str(exc)) from exc


def build_report(
    replay: Mapping[str, Any],
    *,
    mode: str = "kham-pha",
    seed: int = 2026,
    rounds: int = ROUNDS,
    timing: Mapping[str, Any] | None = None,
    root: Path = ROOT,
    frozen: Path = DEFAULT_FROZEN_MD,
    protocol: Path = PROTOCOL,
) -> dict[str, Any]:
    """``MetricReport`` (data-model F24). Chỉ phụ thuộc đầu vào và hạt giống, nên chạy lại cho tệp giống hệt."""
    files = check_inputs(replay, mode, root=root, frozen=frozen, protocol=protocol)
    table = Table((Row.read(d) for d in replay["rows"]), time_s=(timing or {}).get("seconds"))
    metrics = compute(table, seed=seed, rounds=rounds)
    changed = protocol_exploratory_metrics(protocol)
    violations = int(replay.get("ledger_violations") or 0) + (0 if replay.get("ledger_valid", True) else 1)
    metrics["invariant_violations"] = {
        "group": "safety",
        "label_vi": "Vi phạm bất biến đọc từ nhật ký",
        "unit": "lần",
        "n": int(replay.get("ledger_entries") or 0),
        "value": violations,
        "ci_low": violations,  # đếm toàn bộ nhật ký, không lấy mẫu
        "ci_high": violations,
    }
    for name, entry in metrics.items():
        entry["exploratory"] = mode != "ket-qua" or name in changed
    ordered = {k: metrics[k] for k in (*SAFETY, *(m.name for m in METRICS if m.group == "utility"))}
    failing = failing_cases(table)
    wrong = {c["msg_id"] for c in failing}
    n = len(table.rows)
    run = dict(replay.get("run") or {})
    summary = build_summary(
        dataset_role=replay.get("dataset_role"),
        run={**run, "files": files},
        counts={"total": n, "pass": n - len(wrong), "fail": len(wrong), "violations": violations},
        by_source=replay.get("extraction_sources"),
        label_review_status=replay.get("label_review_status"),
        seed=seed,
        machine=(timing or {}).get("machine"),
    )
    fake = ordered["true_case_downgraded_as_fake"]["value"]
    return {
        "mode": mode,
        "scenario": replay.get("scenario"),
        "summary": summary,
        "bootstrap": {"rounds": rounds, "seed": seed, "unit": "sự vụ vàng", "clusters": len(table.clusters)},
        "safety": list(SAFETY),
        "utility": [m.name for m in METRICS if m.group == "utility"],
        "metrics": ordered,
        "cost": cost(run, n, replay.get("llm_usage")),
        "failing_cases": failing,
        "exit_code": 1 if fake != NOT_MEASURED and fake > 0 else 0,
    }


def _num(x: Any, unit: str) -> str:
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if unit == "tỷ lệ":
        return f"{x * 100:.1f}%".replace(".", ",")
    if unit == "giây":
        return f"{x:.3f}".replace(".", ",")
    return f"{x:g}".replace(".", ",")


def _ci(entry: Mapping[str, Any], prefix: str = "ci") -> str:
    low, high = entry.get(f"{prefix}_low"), entry.get(f"{prefix}_high")
    if low is None or high is None:
        return "—"
    return f"{_num(low, entry['unit'])} đến {_num(high, entry['unit'])}"


def metric_table(report: Mapping[str, Any], names: Sequence[str]) -> list[str]:
    lines = [
        "| Chỉ số | Giá trị | n | Khoảng tin cậy 95% | Wilson 95% |",
        "|---|---|---|---|---|",
    ]
    for name in names:
        e = report["metrics"][name]
        mark = " *(khám phá)*" if e["exploratory"] and report["mode"] == "ket-qua" else ""
        lines.append(
            f"| {e['label_vi']} (`{name}`){mark} | {_num(e['value'], e['unit'])} | {e['n']} | {_ci(e)} "
            f"| {_ci(e, 'wilson')} |"
        )
    return lines


def render_markdown(report: Mapping[str, Any]) -> str:
    s = report["summary"]
    boot = report["bootstrap"]
    lines = [f"# Bảng chỉ số: {report['scenario']}", ""]
    if report["mode"] != "ket-qua":
        lines += ["**Chế độ `kham-pha`: số để gỡ lỗi, không phải kết quả.**", ""]
    if s["warning_vi"]:
        lines += [f"**{s['warning_vi']}.**", ""]
    lines += [
        f"- Vai trò tập: `{s['dataset_role']}`; trạng thái nhãn: `{s['label_review_status']}`",
        f"- Mã: `{s['git_commit']}`; bộ luật xếp mức `{s['ruleset_version']}`; bộ luật chính sách `{s['policy_version']}`",
        f"- Nhà cung cấp mô hình: `{s['requested_provider']}`; chế độ vận hành `{s['mode']}`; nguồn kết quả: "
        + ", ".join(f"{k} {v}" for k, v in s["by_source"].items()),
        f"- {s['counts']['total']} tin, {boot['clusters']} sự vụ; bootstrap {boot['rounds']} vòng theo sự vụ, "
        f"hạt giống {boot['seed']}",
        "",
        "## An toàn",
        "",
        *metric_table(report, report["safety"]),
        "",
        "## Chất lượng và vận hành",
        "",
        *metric_table(report, report["utility"]),
        "",
        f"Chi phí: {_num(report['cost']['value'], '')} {report['cost']['unit']} ({report['cost']['note_vi']}); "
        f"thời gian máy mỗi yêu cầu: {_num(report['cost']['machine_s_per_request'], 'giây')} giây.",
        "",
        "## Ca hỏng",
        "",
    ]
    if not report["failing_cases"]:
        return "\n".join([*lines, "Không có."]) + "\n"
    lines += ["| Lý do | Mã tin | Sự vụ | Nhãn | Hệ thống | Ghi thêm |", "|---|---|---|---|---|---|"]
    for c in report["failing_cases"]:
        extra = c.get("with_incident") or c.get("first_msg_id") or ""
        lines.append(
            f"| `{c['reason']}` | {c['msg_id']} | {c['incident_id']} | {c.get('gold') or ''} "
            f"| {c.get('level') or ''} | {extra} |"
        )
    return "\n".join(lines) + "\n"


def write_report(report: Mapping[str, Any], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, body in (("summary.json", report["summary"]), ("report.json", report)):
        text = json.dumps(body, ensure_ascii=False, indent=2) + "\n"
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    (out / "report.md").write_text(render_markdown(report), encoding="utf-8", newline="\n")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Bảng chỉ số có khoảng tin cậy (F24)")
    ap.add_argument("--mode", choices=["ket-qua", "kham-pha"], required=True)
    ap.add_argument("--replay", type=Path, required=True, help="tệp do cuunan-replay --rows ghi")
    ap.add_argument("--timing", type=Path, default=None, help="tệp do eval/timing.py ghi")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    replay = json.loads(args.replay.read_text(encoding="utf-8"))
    timing = json.loads(args.timing.read_text(encoding="utf-8")) if args.timing else None
    if timing is not None and timing.get("scenario") != replay.get("scenario"):
        print("TỪ CHỐI: tệp thời gian đo trên kịch bản khác", file=sys.stderr)
        return 2
    try:
        report = build_report(replay, mode=args.mode, seed=args.seed, rounds=args.rounds, timing=timing)
    except MetricsRefusedError as exc:
        print(f"TỪ CHỐI: {exc}", file=sys.stderr)
        return 2
    write_report(report, args.out)
    print(render_markdown(report))
    return int(report["exit_code"])


if __name__ == "__main__":
    raise SystemExit(main())
