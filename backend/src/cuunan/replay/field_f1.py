"""Bộ tính F1 từng trường trích xuất và độ chênh trên bản biến đổi (F07 T033, AC-F07-04, AC-F07-17).

Hàm thuần, chạy hoàn toàn OFFLINE bằng thư viện chuẩn. Hỗ trợ so sánh hai cột: mô hình và chỉ quy tắc.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

MULTI_LABEL_FIELDS = ("hazards", "vulnerable")
SCALAR_FIELDS = (
    "people_count",
    "water_trend",
    "reporter_is_victim",
    "says_already_safe",
    "commune_code",
)
EXTRACTION_FIELDS = MULTI_LABEL_FIELDS + SCALAR_FIELDS


@dataclass(frozen=True)
class FieldScore:
    precision: float
    recall: float
    f1: float
    support: int


def _normalise_set(value: Any) -> set[str]:
    if not value:
        return set()
    if isinstance(value, str):
        return {value.strip().lower()}
    return {str(v).strip().lower() for v in value if str(v).strip()}


def _normalise_scalar(value: Any) -> Any:
    if isinstance(value, str):
        s = value.strip().lower()
        return s or None
    return value


def _score_multi(
    gold_rows: Sequence[Mapping[str, Any]], pred_rows: Sequence[Mapping[str, Any]], field: str
) -> FieldScore:
    tp = fp = fn = support = 0
    for g, p in zip(gold_rows, pred_rows, strict=True):
        if field not in g:
            continue
        gs = _normalise_set(g.get(field))
        ps = _normalise_set(p.get(field))
        tp += len(gs & ps)
        fp += len(ps - gs)
        fn += len(gs - ps)
        support += len(gs)
    if tp == 0 and fp == 0 and fn == 0:
        return FieldScore(precision=1.0, recall=1.0, f1=1.0, support=0)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return FieldScore(
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        support=support,
    )


def _score_scalar(
    gold_rows: Sequence[Mapping[str, Any]], pred_rows: Sequence[Mapping[str, Any]], field: str
) -> FieldScore:
    total = hits = 0
    for g, p in zip(gold_rows, pred_rows, strict=True):
        if field not in g:
            continue
        total += 1
        if _normalise_scalar(g.get(field)) == _normalise_scalar(p.get(field)):
            hits += 1
    if total == 0:
        return FieldScore(precision=1.0, recall=1.0, f1=1.0, support=0)
    acc = hits / total
    return FieldScore(precision=round(acc, 4), recall=round(acc, 4), f1=round(acc, 4), support=total)


def _align(
    gold: Sequence[Mapping[str, Any]], pred: Sequence[Mapping[str, Any]]
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    if len(gold) != len(pred):
        raise ValueError(f"số ca không khớp: gold={len(gold)}, pred={len(pred)}")
    if gold and all("id" in g for g in gold) and all("id" in p for p in pred):
        pred_by_id = {str(p["id"]): p for p in pred}
        aligned_pred = [pred_by_id[str(g["id"])] for g in gold if str(g["id"]) in pred_by_id]
        aligned_gold = [g for g in gold if str(g["id"]) in pred_by_id]
        if len(aligned_gold) != len(gold):
            raise ValueError("thiếu mã ca trong dự đoán")
        return aligned_gold, aligned_pred
    return list(gold), list(pred)


def score_field_f1(
    gold: Sequence[Mapping[str, Any]],
    pred: Sequence[Mapping[str, Any]],
    *,
    fields: Sequence[str] = EXTRACTION_FIELDS,
) -> dict[str, FieldScore]:
    """Tính precision, recall, F1 cho từng trường trích xuất."""
    aligned_gold, aligned_pred = _align(gold, pred)
    out: dict[str, FieldScore] = {}
    for field in fields:
        if field in MULTI_LABEL_FIELDS:
            out[field] = _score_multi(aligned_gold, aligned_pred, field)
        else:
            out[field] = _score_scalar(aligned_gold, aligned_pred, field)
    return out


def compare_variants(
    gold: Sequence[Mapping[str, Any]],
    clean_pred: Sequence[Mapping[str, Any]],
    variant_pred: Sequence[Mapping[str, Any]],
    *,
    fields: Sequence[str] = EXTRACTION_FIELDS,
) -> dict[str, dict[str, Any]]:
    """Đo độ chênh F1 giữa bản gốc có dấu và bản biến đổi, liệt kê các mã ca đổi kết quả."""
    g_rows, c_rows = _align(gold, clean_pred)
    _, v_rows = _align(gold, variant_pred)
    clean_scores = score_field_f1(g_rows, c_rows, fields=fields)
    variant_scores = score_field_f1(g_rows, v_rows, fields=fields)

    report: dict[str, dict[str, Any]] = {}
    for field in fields:
        changed: list[str] = []
        for idx, (c, v) in enumerate(zip(c_rows, v_rows, strict=True)):
            if field not in g_rows[idx]:
                continue
            cid = str(g_rows[idx].get("id") or f"#{idx}")
            if field in MULTI_LABEL_FIELDS:
                diff = _normalise_set(c.get(field)) != _normalise_set(v.get(field))
            else:
                diff = _normalise_scalar(c.get(field)) != _normalise_scalar(v.get(field))
            if diff:
                changed.append(cid)
        report[field] = {
            "clean_f1": clean_scores[field].f1,
            "variant_f1": variant_scores[field].f1,
            "gap": round(clean_scores[field].f1 - variant_scores[field].f1, 4),
            "changed_ids": changed,
        }
    return report


def format_markdown_table(
    *,
    model_scores: Mapping[str, FieldScore],
    rules_scores: Mapping[str, FieldScore],
    model_name: str = "Mô hình",
) -> str:
    """In bảng Markdown so sánh F1 từng trường giữa cột mô hình và cột chỉ quy tắc."""
    lines = [
        f"| Trường | {model_name} (F1) | Chỉ quy tắc (F1) | Chênh lệch | Hỗ trợ |",
        "|---|---|---|---|---|",
    ]
    for field in EXTRACTION_FIELDS:
        if field not in model_scores and field not in rules_scores:
            continue
        m = model_scores.get(field)
        r = rules_scores.get(field)
        m_str = f"{m.f1:.4f}" if m else "—"
        r_str = f"{r.f1:.4f}" if r else "—"
        diff = f"{(m.f1 - r.f1):+.4f}" if (m and r) else "—"
        sup = m.support if m else (r.support if r else 0)
        lines.append(f"| `{field}` | {m_str} | {r_str} | {diff} | {sup} |")
    return "\n".join(lines) + "\n"
