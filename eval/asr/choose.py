"""Chọn bộ nhận dạng và ngưỡng "đọc lại" trên phần chọn (F20 T040). Luật ở eval/asr/GIAO-THUC.md, viết trước khi có số.

Chỉ đọc phần ``chon``. Bản nhận dạng lấy từ ``recognise.py``.

Cách dùng (trong backend/):
  uv run python ../eval/asr/choose.py --hyp a.json b.json --out ../eval/asr/lua-chon.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.asr.check_set import MANIFEST  # noqa: E402
from eval.asr.wer import (  # noqa: E402
    ACCENTS,
    EvalError,
    critical_phrases,
    evaluate,
    load_clips,
    phrase_starts,
    words,
)

DEFAULT_THRESHOLD = 0.6  # bằng CUUNAN_ASR_REREAD_BELOW mặc định
THRESHOLDS = tuple(round(0.3 + 0.05 * i, 2) for i in range(14))  # 0,30 đến 0,95
CATCH = 0.9  # [Mục tiêu], chờ Vai A duyệt cùng giao thức
MIN_WRONG = 10  # ít cụm sai hơn thì không đủ để chọn ngưỡng


def align(reference: Sequence[str], heard: Sequence[str]) -> list[int | None]:
    """Mỗi từ của bản chép ứng với từ thứ mấy của bản nhận dạng; ``None`` khi bị bỏ mất. Đường đi có ít lỗi nhất."""
    n, m = len(reference), len(heard)
    cost = [[i + j if not i or not j else 0 for j in range(m + 1)] for i in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            same = reference[i - 1] == heard[j - 1]
            cost[i][j] = min(cost[i - 1][j - 1] + (not same), cost[i - 1][j] + 1, cost[i][j - 1] + 1)
    out: list[int | None] = [None] * n
    i, j = n, m
    while i and j:
        if cost[i][j] == cost[i - 1][j - 1] + (reference[i - 1] != heard[j - 1]):
            i, j = i - 1, j - 1
            out[i] = j
        elif cost[i][j] == cost[i - 1][j] + 1:
            i -= 1
        else:
            j -= 1
    return out


@dataclass(frozen=True, slots=True)
class Unit:
    """Một cụm quan trọng trong một đoạn: nghe đúng hay sai, và độ tin cậy thấp nhất của các đoạn lời chứa nó."""

    clip_id: str
    field: str
    wrong: bool
    confidence: float


def units(clip: dict[str, Any], segments: Sequence[dict[str, Any]]) -> list[Unit]:
    heard: list[str] = []
    owner: list[float] = []  # độ tin cậy của đoạn lời chứa từng từ
    for s in segments:
        if s["unclear"]:
            continue
        said = words(s["text"])
        heard += said
        owner += [float(s["confidence"])] * len(said)
    reference = words(clip["reference"])
    where = align(reference, heard)
    out: list[Unit] = []
    for field, phrase in critical_phrases(clip["critical"]):
        number = field == "people_count"
        starts = phrase_starts(reference, phrase, whole_number=number)
        if not starts:
            raise EvalError(f"đoạn {clip['clip_id']}: trường {field} không có trong bản chép")
        at = starts[-1]  # người gọi tự sửa: con số nói sau cùng
        spots: list[int] = []
        for k in range(at, at + len(phrase)):
            if (j := where[k]) is not None:
                spots.append(j)
                continue
            # Từ bị bỏ mất: xét hai từ nghe được gần nhất ở hai bên chỗ mất
            spots += [j for j in where[:k] if j is not None][-1:] + [j for j in where[k:] if j is not None][
                :1
            ]
        out.append(
            Unit(
                clip_id=clip["clip_id"],
                field=field,
                wrong=not phrase_starts(heard, phrase, whole_number=number),
                confidence=min((owner[j] for j in spots), default=0.0),
            )
        )
    return out


@dataclass(frozen=True, slots=True)
class ThresholdRow:
    threshold: float
    caught: float  # phần cụm sai có cờ
    flagged: float  # phần mọi cụm có cờ: việc thêm cho người trực


def threshold_table(rows: Sequence[Unit]) -> list[ThresholdRow]:
    wrong = [u for u in rows if u.wrong]
    return [
        ThresholdRow(
            t,
            sum(u.confidence < t for u in wrong) / len(wrong) if wrong else 0.0,
            sum(u.confidence < t for u in rows) / len(rows) if rows else 0.0,
        )
        for t in THRESHOLDS
    ]


def choose_threshold(rows: Sequence[Unit]) -> tuple[float, str]:
    wrong = sum(u.wrong for u in rows)
    if wrong < MIN_WRONG:
        return DEFAULT_THRESHOLD, f"chỉ có {wrong} cụm sai, ít hơn {MIN_WRONG}: giữ mặc định"
    table = threshold_table(rows)
    for row in table:
        if row.caught >= CATCH:
            return row.threshold, f"ngưỡng thấp nhất bắt được ít nhất {CATCH:.0%} trong {wrong} cụm sai"
    best = max(table, key=lambda r: (r.caught, -r.threshold))
    return best.threshold, f"không ngưỡng nào bắt được {CATCH:.0%}: lấy ngưỡng bắt nhiều nhất"


@dataclass(frozen=True, slots=True)
class Candidate:
    engine: str
    params: str
    critical_error: float
    wer: float
    seconds_per_second: float
    threshold: float
    why: str
    table: tuple[ThresholdRow, ...]

    @property
    def rank(self) -> tuple[float, float, float]:
        """Thứ tự của research.md R3: lỗi trường quan trọng, rồi WER, rồi thời gian."""
        return self.critical_error, self.wer, self.seconds_per_second


def judge(manifest: Path, hyp: dict[str, Any]) -> Candidate:
    if hyp.get("split") != "chon":
        raise EvalError("chỉ được chọn trên phần chon")
    clips = [c for c in load_clips(manifest) if c["split"] == "chon" and c.get("consent_ref")]
    if {c["clip_id"] for c in clips} != set(hyp["clips"]):
        raise EvalError(f"bản nhận dạng của {hyp['engine']} không phủ đúng các đoạn của phần chon")
    report = evaluate(manifest, hyp, split="chon")
    if absent := [name for key, name in ACCENTS.items() if key not in {a.accent for a in report.accents}]:
        raise EvalError(f"phần chon thiếu giọng {', '.join(absent)}")
    rows = [u for c in clips for u in units(c, hyp["segments"][c["clip_id"]])]
    threshold, why = choose_threshold(rows)
    n = len(report.accents)
    return Candidate(
        engine=hyp["engine"],
        params=hyp["params"],
        # Mỗi giọng nặng như nhau, dù số đoạn khác nhau
        critical_error=sum(a.critical_error for a in report.accents) / n,
        wer=sum(a.wer for a in report.accents) / n,
        seconds_per_second=sum(hyp["took_s"].values()) / sum(hyp["duration_s"].values()),
        threshold=threshold,
        why=why,
        table=tuple(threshold_table(rows)),
    )


def choice(candidates: Sequence[Candidate]) -> dict[str, Any]:
    """Nội dung ``lua-chon.json``. Số trong đó là số khám phá trên phần chọn, không công bố."""
    ranked = sorted(candidates, key=lambda c: c.rank)
    best = ranked[0]
    return {
        "note": "Chọn trên phần chon; số khám phá, không công bố. Đóng băng tệp này trước khi chạy phần kiem.",
        "engine": best.engine,
        "params": best.params,
        "reread_below": best.threshold,
        "reread_why": best.why,
        "compared": [
            {
                "engine": c.engine,
                "params": c.params,
                "critical_error": round(c.critical_error, 4),
                "wer_mean_of_accents": round(c.wer, 4),
                "seconds_per_audio_second": round(c.seconds_per_second, 3),
            }
            for c in ranked
        ],
        "thresholds": [
            {"below": r.threshold, "caught": round(r.caught, 4), "flagged": round(r.flagged, 4)}
            for r in best.table
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chọn bộ nhận dạng và ngưỡng trên phần chon (F20 T040)")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--hyp", type=Path, nargs="+", required=True, help="các tệp của recognise.py")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        hyps = [json.loads(p.read_text(encoding="utf-8")) for p in args.hyp]
        picked = choice([judge(args.manifest, h) for h in hyps])
        text = json.dumps(picked, ensure_ascii=False, indent=2) + "\n"
        with args.out.open(
            "x", encoding="utf-8", newline="\n"
        ) as f:  # "x": đổi lựa chọn phải là việc có chủ ý
            f.write(text)
    except (EvalError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"DỪNG: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
