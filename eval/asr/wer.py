"""Tỉ lệ lỗi từ (WER) theo giọng Bắc, Trung, Nam cho tập ghi âm có đồng ý (F20 T039, research.md R9).

Chỉ dùng thư viện chuẩn; bảng khai đọc bằng PyYAML của nhóm dev. Bộ tính không gọi mô hình và không có mục tiêu: nó đọc
bản nhận dạng đã ghi sẵn (JSON ``{"engine": …, "params": …, "clips": {clip_id: văn bản}}``).

Cách dùng (trong backend/):
  uv run python ../eval/asr/wer.py --split chon --hyp ban-nhan-dang.json
  uv run python ../eval/asr/wer.py --split kiem --hyp ban-nhan-dang.json --result --out ../eval/asr/KET-QUA.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.freeze import DEFAULT_FROZEN_MD, FreezeError, sha256_file, verify  # noqa: E402

ACCENTS = {"bac": "Bắc", "trung": "Trung", "nam": "Nam"}
SPLITS = ("chon", "kiem")
CRITICAL = ("people_count", "location", "hazard")
BOOTSTRAP = 2000
SEED = 20
WORST = 3
AUDIO_DIR_ENV = "CUUNAN_ASR_EVAL_DIR"


class EvalError(ValueError):
    """Tập ghi âm sai luật: dừng, không in số."""


# ---------------------------------------------------------------- chuẩn hóa
_DIGITS = ("không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín")
# Không có "không": "năm, à không, sáu người" vẫn là sáu người
_NUMBER_WORDS = frozenset(
    (*_DIGITS[1:], "mười", "mươi", "mốt", "tư", "lăm", "trăm", "nghìn", "ngàn", "rưỡi", "chục", "phẩy")
)
_TOKEN = re.compile(r"\d+|[^\W\d_]+")
_DECIMAL = re.compile(r"(?<=\d),(?=\d)")


def _below_1000(n: int, *, padded: bool = False) -> list[str]:
    hundreds, tens, ones = n // 100, n // 10 % 10, n % 10
    out: list[str] = []
    if hundreds or padded:
        out += [_DIGITS[hundreds], "trăm"]
        if not tens and ones:
            out.append("lẻ")
    if tens == 1:
        out.append("mười")
    elif tens:
        out += [_DIGITS[tens], "mươi"]
    if ones == 1 and tens > 1:
        out.append("mốt")
    elif ones == 5 and tens:
        out.append("lăm")
    elif ones or not out:
        out.append(_DIGITS[ones])
    return out


def number_words(digits: str) -> list[str]:
    """Đọc một dãy chữ số. Số điện thoại, số có số 0 đứng đầu và số từ năm chữ số trở lên đọc từng chữ số."""
    if len(digits) > 4 or (len(digits) > 1 and digits[0] == "0"):
        return [_DIGITS[int(d)] for d in digits]
    n = int(digits)
    if n < 1000:
        return _below_1000(n)
    rest = n % 1000
    return [_DIGITS[n // 1000], "nghìn", *(_below_1000(rest, padded=True) if rest else [])]


def words(text: str) -> list[str]:
    """Chữ thường, NFC, bỏ dấu câu, giữ dấu thanh; chữ số thành chữ theo một quy tắc cho cả hai bản."""
    spoken = _DECIMAL.sub(" phẩy ", unicodedata.normalize("NFC", text).lower())
    out: list[str] = []
    for token in _TOKEN.findall(spoken):
        out += number_words(token) if token.isdigit() else [token]
    return out


def without_tones(tokens: Sequence[str]) -> list[str]:
    """Bỏ mọi dấu ("hòa" thành "hoa", "đ" thành "d") để thấy lỗi nằm ở dấu hay ở từ."""
    plain = (unicodedata.normalize("NFD", t.replace("đ", "d")) for t in tokens)
    return ["".join(c for c in t if not unicodedata.combining(c)) for t in plain]


# ---------------------------------------------------------------- lỗi
def word_errors(reference: Sequence[str], heard: Sequence[str]) -> int:
    """Số từ thay, xóa, chèn ít nhất để đổi bản chép thành bản nhận dạng."""
    row = list(range(len(heard) + 1))
    for i, want in enumerate(reference, 1):
        before, row[0] = row[0], i
        for j, got in enumerate(heard, 1):
            before, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, before + (want != got))
    return row[-1]


def phrase_starts(heard: Sequence[str], phrase: Sequence[str], *, whole_number: bool = False) -> list[int]:
    """Các chỗ cụm từ đứng nguyên vẹn."""
    size = len(phrase)
    found: list[int] = []
    for i in range(len(heard) - size + 1):
        if list(heard[i : i + size]) != list(phrase):
            continue
        around = {*heard[max(0, i - 1) : i], *heard[i + size : i + size + 1]}
        # "sáu" trong "sáu mươi" hay "sáu tuổi" không phải là sáu người
        if not whole_number or not around & (_NUMBER_WORDS | {"tuổi"}):
            found.append(i)
    return found


def critical_phrases(critical: dict[str, Any]) -> list[tuple[str, list[str]]]:
    """Từng cụm phải nghe đúng: (tên trường, các từ)."""
    out: list[tuple[str, list[str]]] = []
    for name in CRITICAL:
        wanted = critical.get(name) or []
        out += [(name, words(str(v))) for v in (wanted if isinstance(wanted, list) else [wanted])]
    return out


def critical_misses(critical: dict[str, Any], heard: Sequence[str]) -> list[str]:
    """Các trường quan trọng không còn nguyên trong bản nhận dạng."""
    lost = {
        name
        for name, phrase in critical_phrases(critical)
        if not phrase_starts(heard, phrase, whole_number=name == "people_count")
    }
    return [name for name in CRITICAL if name in lost]


@dataclass(frozen=True)
class ClipScore:
    clip_id: str
    accent: str
    n_words: int
    errors: int
    toneless_errors: int
    missed: tuple[str, ...]
    reference: str
    heard: str

    @property
    def wer(self) -> float:
        return self.errors / self.n_words


def score_clip(clip: dict[str, Any], text: str) -> ClipScore:
    reference, heard = words(clip["reference"]), words(text)
    if not reference:
        raise EvalError(f"đoạn {clip['clip_id']} chưa có bản chép chuẩn")
    return ClipScore(
        clip_id=clip["clip_id"],
        accent=clip["accent"],
        n_words=len(reference),
        errors=word_errors(reference, heard),
        toneless_errors=word_errors(without_tones(reference), without_tones(heard)),
        missed=tuple(critical_misses(clip["critical"], heard)),
        reference=clip["reference"],
        heard=text,
    )


# ---------------------------------------------------------------- gộp theo giọng
@dataclass(frozen=True)
class AccentReport:
    accent: str
    clips: int
    wer: float
    toneless_wer: float
    critical_error: float
    ci95: tuple[float, float]
    worst: tuple[ClipScore, ...]


@dataclass(frozen=True)
class Report:
    split: str
    result: bool
    accents: tuple[AccentReport, ...]
    without_consent: int
    not_heard: int
    engine: str = "không ghi"
    params: str = "không ghi"
    ref_diff: float | None = None  # số từ hai lượt chép khác nhau / số từ bản chép; None khi chưa đủ hai lượt

    @property
    def clips(self) -> int:
        return sum(a.clips for a in self.accents)


def _bootstrap(scores: Sequence[ClipScore], seed: int) -> tuple[float, float]:
    """Khoảng 95% của WER khi rút lại các đoạn có hoàn lại (percentile). Đơn vị là đoạn, không phải từ."""
    rng = random.Random(seed)
    draws: list[float] = []
    for _ in range(BOOTSTRAP):
        picked = rng.choices(scores, k=len(scores))
        draws.append(sum(s.errors for s in picked) / sum(s.n_words for s in picked))
    draws.sort()
    return draws[int(0.025 * BOOTSTRAP)], draws[int(0.975 * BOOTSTRAP) - 1]


def by_accent(scores: Iterable[ClipScore], *, seed: int = SEED) -> tuple[AccentReport, ...]:
    groups: dict[str, list[ClipScore]] = defaultdict(list)
    for s in scores:
        groups[s.accent].append(s)
    out: list[AccentReport] = []
    for accent in (a for a in ACCENTS if a in groups):
        rows = sorted(groups[accent], key=lambda s: s.clip_id)
        total = sum(s.n_words for s in rows)
        out.append(
            AccentReport(
                accent=accent,
                clips=len(rows),
                wer=sum(s.errors for s in rows) / total,
                toneless_wer=sum(s.toneless_errors for s in rows) / total,
                critical_error=sum(bool(s.missed) for s in rows) / len(rows),
                ci95=_bootstrap(rows, seed),
                worst=tuple(sorted(rows, key=lambda s: (-len(s.missed), -s.wer, s.clip_id))[:WORST]),
            )
        )
    return tuple(out)


# ---------------------------------------------------------------- bảng khai và luật
def load_clips(manifest: Path) -> list[dict[str, Any]]:
    """Các đoạn ghi âm của bảng khai; bản chép và trường quan trọng lấy từ kịch bản khi đoạn không ghi riêng."""
    data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    scripts = {s["script_id"]: s for s in data.get("scripts") or []}
    clips: list[dict[str, Any]] = []
    for row in data.get("clips") or []:
        script = scripts.get(row.get("script_id"), {})
        clip = {"critical": script.get("critical", {}), **row}
        for key in ("clip_id", "speaker_code", "accent", "split"):
            if not clip.get(key):
                raise EvalError(f"đoạn {clip.get('clip_id', '?')} thiếu {key}")
        if clip["accent"] not in ACCENTS or clip["split"] not in SPLITS:
            raise EvalError(f"đoạn {clip['clip_id']}: accent hay split không hợp lệ")
        clips.append(clip)
    twice = [c for c, n in Counter(c["clip_id"] for c in clips).items() if n > 1]
    if twice:
        raise EvalError(f"clip_id lặp: {', '.join(sorted(twice))}")
    both = {c["speaker_code"] for c in clips if c["split"] == "chon"} & {
        c["speaker_code"] for c in clips if c["split"] == "kiem"
    }
    if both:
        raise EvalError(f"người đọc có ở cả phần chọn và phần kiểm: {', '.join(sorted(both))}")
    return clips


def check_audio(clips: Iterable[dict[str, Any]], audio_dir: Path) -> None:
    """Mỗi đoạn phải còn đúng tệp đã khai: ``<clip_id>.wav`` với đúng mã băm."""
    for clip in clips:
        path = audio_dir / f"{clip['clip_id']}.wav"
        if not path.is_file():
            raise EvalError(f"thiếu tệp âm thanh của đoạn {clip['clip_id']}")
        if sha256_file(path) != str(clip.get("sha256", "")).lower():
            raise EvalError(f"lệch mã băm của đoạn {clip['clip_id']}: không ra kết quả")


def evaluate(
    manifest: Path,
    recognised: dict[str, Any],
    *,
    split: str,
    result: bool = False,
    audio_dir: Path | None = None,
    frozen: Path = DEFAULT_FROZEN_MD,
    root: Path = ROOT,
    seed: int = SEED,
) -> Report:
    """Chạy trọn các luật của contracts/asr-eval-set.md mục 3 rồi tính. Sai luật nào thì ném lỗi trước khi có số."""
    if split == "kiem" and not result:
        raise EvalError("phần kiểm chỉ chạy ở chế độ ra kết quả (--result), sau khi đã chốt bộ nhận dạng")
    clips = [c for c in load_clips(manifest) if c["split"] == split]
    agreed = [c for c in clips if c.get("consent_ref")]
    if not agreed:
        raise EvalError(f"phần {split} chưa có đoạn ghi âm nào có đồng ý")
    if result:
        try:
            verify(manifest, "ket-qua", frozen_path=frozen, root=root)
        except FreezeError as exc:
            raise EvalError(str(exc)) from exc
        if audio_dir is None:
            raise EvalError(f"chế độ ra kết quả cần thư mục âm thanh ({AUDIO_DIR_ENV})")
        check_audio(agreed, audio_dir)
        once = [c["clip_id"] for c in agreed if c.get("ref_passes") != 2]
        if once:
            raise EvalError(f"chưa có bản chép thống nhất từ hai lượt: {', '.join(once)}")
    heard: dict[str, str] = recognised.get("clips") or {}
    # Đoạn không có bản nhận dạng là đoạn hỏng hoàn toàn, không được bỏ ra khỏi phép tính.
    scores = [score_clip(c, heard.get(c["clip_id"]) or "") for c in agreed]
    return Report(
        split=split,
        result=result,
        accents=by_accent(scores, seed=seed),
        without_consent=len(clips) - len(agreed),
        not_heard=sum(not s.heard.strip() for s in scores),
        engine=str(recognised.get("engine") or "không ghi"),
        params=str(recognised.get("params") or "không ghi"),
        ref_diff=(
            sum(int(c["ref_diff"]) for c in agreed) / sum(s.n_words for s in scores)
            if all(c.get("ref_passes") == 2 and "ref_diff" in c for c in agreed)
            else None
        ),
    )


# ---------------------------------------------------------------- báo cáo
def _pct(x: float) -> str:
    return f"{x * 100:.1f}%".replace(".", ",")


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "/") or "(trống)"


_FIELD_VI = {"people_count": "số người", "location": "địa danh", "hazard": "từ chỉ nguy hiểm"}


def render(report: Report, *, manifest_sha256: str, today: date) -> str:
    phase = "phần kiểm, chế độ ra kết quả" if report.result else "phần chọn, số khám phá, không công bố"
    lines = [
        "# Kết quả nhận dạng giọng nói theo giọng (F20)",
        "",
        f"Tập của đội, {report.clips} đoạn, chưa đại diện; không đặt mục tiêu.",
        "",
        f"- Phần: {report.split} ({phase}); ngày chạy: {today:%d/%m/%Y}",
        f"- Bộ nhận dạng: {report.engine}; tham số: {report.params}",
        f"- Bảng khai: sha256 `{manifest_sha256[:16]}`",
        f"- Đoạn bị loại vì thiếu đồng ý: {report.without_consent}; đoạn không ra chữ nào: {report.not_heard}"
        " (vẫn tính là sai hết)",
        "- Hai lượt chép chuẩn khác nhau: "
        + (f"{_pct(report.ref_diff)} số từ" if report.ref_diff is not None else "chưa đủ hai lượt chép"),
        "",
        "| Giọng | N đoạn | WER | WER bỏ dấu thanh | Lỗi trường quan trọng | Khoảng tin cậy 95% của WER | Ghi chú |",
        "|---|---|---|---|---|---|---|",
    ]
    for a in report.accents:
        note = "mỗi khoảng rút lại theo đoạn" if a.clips > 1 else "một đoạn, khoảng không có nghĩa"
        lines.append(
            f"| {ACCENTS[a.accent]} | {a.clips} | {_pct(a.wer)} | {_pct(a.toneless_wer)} | {_pct(a.critical_error)} "
            f"| {_pct(a.ci95[0])}–{_pct(a.ci95[1])} | {note} |"
        )
    for a in report.accents:
        lines += [
            "",
            f"## Ca sai nặng nhất, giọng {ACCENTS[a.accent]}",
            "",
            "| Đoạn | WER | Trường sai | Bản chép chuẩn | Bản nhận dạng |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| {s.clip_id} | {_pct(s.wer)} | {', '.join(_FIELD_VI[m] for m in s.missed) or 'không'} "
            f"| {_cell(s.reference)} | {_cell(s.heard)} |"
            for s in a.worst
        ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="WER theo giọng cho tập ghi âm có đồng ý (F20)")
    parser.add_argument("--manifest", type=Path, default=ROOT / "eval" / "asr" / "manifest.yaml")
    parser.add_argument("--split", choices=SPLITS, default="chon")
    parser.add_argument("--hyp", type=Path, required=True, help="JSON bản nhận dạng: engine, params, clips")
    parser.add_argument(
        "--result", action="store_true", help="kiểm sổ đóng băng và mã băm từng tệp rồi mới ra số"
    )
    parser.add_argument("--audio-dir", type=Path, help=f"thư mục âm thanh (mặc định: biến {AUDIO_DIR_ENV})")
    parser.add_argument("--frozen", type=Path, default=DEFAULT_FROZEN_MD)
    parser.add_argument("--out", type=Path, help="ghi báo cáo markdown ra tệp")
    args = parser.parse_args(argv)
    folder = args.audio_dir or (Path(os.environ[AUDIO_DIR_ENV]) if os.environ.get(AUDIO_DIR_ENV) else None)
    try:
        report = evaluate(
            args.manifest,
            json.loads(args.hyp.read_text(encoding="utf-8")),
            split=args.split,
            result=args.result,
            audio_dir=folder,
            frozen=args.frozen,
        )
    except (EvalError, OSError, json.JSONDecodeError) as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    sha = hashlib.sha256(args.manifest.read_bytes()).hexdigest()
    text = render(report, manifest_sha256=sha, today=date.today())
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
