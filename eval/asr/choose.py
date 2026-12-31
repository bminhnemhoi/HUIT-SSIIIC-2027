"""Chọn bộ nhận dạng và ngưỡng "đọc lại" trên phần chọn (F20 T040). Luật ở eval/asr/GIAO-THUC.md, viết trước khi có số.

Chỉ đọc phần ``chon``. Bản nhận dạng lấy từ ``recognise.py``.

Cách dùng (trong backend/):
  uv run python ../eval/asr/choose.py --hyp a.json b.json --out ../eval/asr/lua-chon.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cuunan.config import LlmProvider, OperatingMode, Settings  # noqa: E402
from cuunan.domain.enums import Channel, ResultSource  # noqa: E402
from cuunan.domain.models import RawMessage, Transcript, TranscriptSegment  # noqa: E402
from cuunan.extraction.reread import reread_flags  # noqa: E402
from cuunan.extraction.service import ExtractionService  # noqa: E402
from cuunan.geo import AdminResolver  # noqa: E402
from cuunan.nlp.normalize import PiiVault  # noqa: E402
from cuunan.service.voice import masked  # noqa: E402

from eval.asr.check_set import MANIFEST  # noqa: E402
from eval.asr.recognise import PROTOCOL, frozen_inputs  # noqa: E402
from eval.asr.wer import (  # noqa: E402
    ACCENTS,
    EvalError,
    consented,
    critical_misses,
    critical_phrases,
    evaluate,
    load_clips,
    words,
)
from eval.freeze import sha256_lf  # noqa: E402

DEFAULT_THRESHOLD = 0.6  # bằng CUUNAN_ASR_REREAD_BELOW mặc định
THRESHOLDS = tuple(round(0.3 + 0.05 * i, 2) for i in range(14))  # 0,30 đến 0,95
CATCH = 0.9  # [Mục tiêu], chờ Vai A duyệt cùng giao thức
MIN_WRONG = 10  # ít trường sai hơn thì không đủ để chọn ngưỡng


@lru_cache(maxsize=1)
def _product() -> tuple[ExtractionService, PiiVault]:
    """Bộ trích xuất của sản phẩm ở cấu hình Chung kết: chỉ quy tắc, không mô hình ngôn ngữ."""
    settings = Settings(_env_file=None, mode=OperatingMode.OFFLINE, llm_provider=LlmProvider.NONE)
    return ExtractionService(settings, AdminResolver.for_area(settings)), PiiVault()


def product_flags(segments: Sequence[dict[str, Any]]) -> Callable[[float], set[str]]:
    """Trường nào mang cờ "đọc lại" ở một ngưỡng, tính bằng chính ``reread_flags`` như lúc tin thoại vào bàn trực."""
    extraction, vault = _product()
    # Cờ chỉ xét chữ, độ tin cậy và thứ tự đoạn; mốc giờ ở đây chỉ để dựng được bản phiên âm hợp lệ
    raw = [
        TranscriptSegment(
            start_s=i,
            end_s=i + 1,
            text=s["text"],
            confidence=s["confidence"],
            speaker="khong_ro",
            unclear=s["unclear"],
        )
        for i, s in enumerate(segments)
    ]
    kept, _ = masked(raw, vault)
    transcript = Transcript(
        msg_id="do",
        duration_s=min(len(raw), 120),
        segments=[
            s.model_copy(update={"start_s": i / 100, "end_s": (i + 1) / 100}) for i, s in enumerate(kept)
        ],
        engine="do",
        model_version="do",
        params_version="do",
        source=ResultSource.LIVE,
        synthetic=True,
    )
    msg = RawMessage(msg_id="do", channel=Channel.WEB, received_at=datetime.now(UTC), text=transcript.text)
    req = extraction.extract(msg, rules_only=True).request
    return lambda below: {f.field for f in reread_flags(msg.text, req, transcript, below=below)}


@dataclass(frozen=True, slots=True)
class Unit:
    """Một trường quan trọng trong một đoạn: nghe đúng hay sai, và ngưỡng thấp nhất làm bàn trực thấy cờ ở trường đó."""

    clip_id: str
    field: str
    wrong: bool
    flag_at: float | None  # None: không ngưỡng nào có cờ


def units(clip: dict[str, Any], segments: Sequence[dict[str, Any]]) -> list[Unit]:
    if absent := critical_misses(clip["critical"], words(clip["reference"])):
        raise EvalError(f"đoạn {clip['clip_id']}: trường {', '.join(absent)} không có trong bản chép")
    said = " ".join(s["text"] for s in segments if not s["unclear"])
    if not said.strip():
        return []  # sản phẩm đưa cả tin sang người nghe, ngưỡng nào cũng vậy
    missed = critical_misses(clip["critical"], words(said))
    flags = product_flags(segments)
    at = {t: flags(t) for t in THRESHOLDS}
    return [
        Unit(clip["clip_id"], field, field in missed, next((t for t in THRESHOLDS if field in at[t]), None))
        for field in dict.fromkeys(name for name, _ in critical_phrases(clip["critical"]))
    ]


@dataclass(frozen=True, slots=True)
class ThresholdRow:
    threshold: float
    caught: float  # phần trường sai có cờ trên bàn trực
    flagged: float  # phần mọi trường có cờ: việc thêm cho người trực


def _seen(rows: Sequence[Unit], below: float) -> int:
    return sum(u.flag_at is not None and u.flag_at <= below for u in rows)


def threshold_table(rows: Sequence[Unit]) -> list[ThresholdRow]:
    wrong = [u for u in rows if u.wrong]
    return [
        ThresholdRow(
            t,
            _seen(wrong, t) / len(wrong) if wrong else 0.0,
            _seen(rows, t) / len(rows) if rows else 0.0,
        )
        for t in THRESHOLDS
    ]


def choose_threshold(rows: Sequence[Unit]) -> tuple[float, str]:
    wrong = sum(u.wrong for u in rows)
    if wrong < MIN_WRONG:
        return DEFAULT_THRESHOLD, f"chỉ có {wrong} trường sai, ít hơn {MIN_WRONG}: giữ mặc định"
    table = threshold_table(rows)
    for row in table:
        if row.caught >= CATCH:
            return row.threshold, f"ngưỡng thấp nhất bắt được ít nhất {CATCH:.0%} trong {wrong} trường sai"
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
    wrong: int = 0
    never_flagged: int = 0  # trường sai mà không ngưỡng nào làm hiện cờ: người trực không được nhắc

    @property
    def rank(self) -> tuple[float, float, float]:
        """Thứ tự của research.md R3: lỗi trường quan trọng, rồi WER, rồi thời gian."""
        return self.critical_error, self.wer, self.seconds_per_second


def judge(manifest: Path, hyp: dict[str, Any]) -> Candidate:
    if hyp.get("split") != "chon":
        raise EvalError("chỉ được chọn trên phần chon")
    if hyp.get("manifest_sha256") != sha256_lf(manifest):
        raise EvalError(
            f"{hyp['engine']} đã nghe theo một bản bảng khai khác: chạy lại recognise.py --split chon"
        )
    clips = [c for c in load_clips(manifest) if c["split"] == "chon" and consented(c)]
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
        wrong=sum(u.wrong for u in rows),
        never_flagged=sum(u.wrong and u.flag_at is None for u in rows),
    )


def choice(candidates: Sequence[Candidate], inputs: dict[str, str] | None = None) -> dict[str, Any]:
    """Nội dung ``lua-chon.json``. Số trong đó là số khám phá trên phần chọn, không công bố.

    ``inputs`` là mã băm bảng khai và giao thức lúc chọn; lượt chạy phần kiểm đòi đúng hai bản đó.
    """
    ranked = sorted(candidates, key=lambda c: c.rank)
    best = ranked[0]
    return {
        "note": "Chọn trên phần chon; số khám phá, không công bố. Đóng băng tệp này trước khi chạy phần kiem.",
        "sha256": inputs or {},
        "engine": best.engine,
        "params": best.params,
        "reread_below": best.threshold,
        "reread_why": best.why,
        "wrong_fields": best.wrong,
        "wrong_fields_never_flagged": best.never_flagged,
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
        inputs = frozen_inputs((args.manifest, PROTOCOL))
        picked = choice([judge(args.manifest, h) for h in hyps], inputs)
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
