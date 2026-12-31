"""Kiểm bảng khai tập ghi âm và cho biết còn thiếu gì (F20 T025, T037, T038, T051, T052).

Chỉ đọc. Không sinh mã người đọc, mã đồng ý, mã băm hay bản chép: những thứ đó chỉ có khi có người và tệp thật.

Cách dùng (trong backend/):
  uv run python ../eval/asr/check_set.py                    # lỗi trong các dòng đã khai, và việc nào còn thiếu bao nhiêu
  uv run python ../eval/asr/check_set.py --audio-dir <thư mục>   # thêm: đối chiếu mã băm và thời lượng từng tệp
  uv run python ../eval/asr/check_set.py --complete         # mã thoát 1 khi tập chưa đủ để đóng băng
  uv run python ../eval/asr/check_set.py --describe a.wav   # mã băm và thời lượng của một đoạn sạch, để chép vào clips
"""

from __future__ import annotations

import argparse
import os
import re
import sys
import wave
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cuunan.nlp.normalize import PHONE  # noqa: E402
from cuunan.nlp.spoken_numbers import digits_from_speech  # noqa: E402

from eval.asr.wer import (  # noqa: E402
    ACCENTS,
    AUDIO_DIR_ENV,
    EvalError,
    check_audio,
    critical_misses,
    load_clips,
    words,
)
from eval.freeze import sha256_file  # noqa: E402

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.yaml"
PLAN = HERE / "ke-hoach.yaml"
NOISES = ("sach", "mua", "gio", "may_no")
MAX_SECONDS = 120  # bằng CUUNAN_ASR_MAX_SECONDS: đoạn dài hơn thì bộ nhận dạng từ chối
MIN_PER_ACCENT, MIN_READERS, MIN_TOTAL, MAX_TOTAL = 16, 3, 50, 100
MIN_DEMO = 3

_SPEAKER = {"bac": "B", "trung": "T", "nam": "N"}
_CONSENT = re.compile(r"DY-20\d\d-\d{3}")
_CLIP_ID = re.compile(r"[a-z0-9-]+")
_SHA = re.compile(r"[0-9a-f]{64}")


def clip_problems(clip: dict[str, Any], scripts: set[str]) -> list[str]:
    """Lỗi của một dòng. Không in lại giá trị sai: nó có thể là tên hay số điện thoại thật."""
    out: list[str] = []
    if not _CLIP_ID.fullmatch(str(clip["clip_id"])):
        out.append("clip_id chỉ gồm chữ thường không dấu, số và gạch nối")
    if not re.fullmatch(_SPEAKER[clip["accent"]] + r"\d\d", str(clip["speaker_code"])):
        out.append("speaker_code phải là mã ẩn danh như B01, T01, N01 theo đúng giọng")
    if not _CONSENT.fullmatch(str(clip.get("consent_ref") or "")):
        out.append("thiếu consent_ref dạng DY-2026-001")
    if not _SHA.fullmatch(str(clip.get("sha256") or "")):
        out.append("sha256 phải là 64 chữ số hex")
    if clip.get("script_id") not in scripts:
        out.append("script_id không có trong scripts")
    seconds = clip.get("duration_s")
    if not isinstance(seconds, int | float) or not 0 < seconds <= MAX_SECONDS:
        out.append(f"duration_s phải lớn hơn 0 và không quá {MAX_SECONDS}")
    noise, snr = clip.get("noise"), clip.get("snr_db")
    if noise not in NOISES:
        out.append(f"noise phải là một trong {', '.join(NOISES)}")
    elif noise == "sach" and snr is not None:
        out.append("đoạn sạch không có snr_db")
    elif noise != "sach" and not isinstance(snr, int | float):
        out.append("đoạn đã trộn cần snr_db mà mix_noise.py in ra")
    if clip.get("reference"):
        if clip.get("ref_passes") not in (1, 2):
            out.append("có reference thì cần ref_passes là 1 hoặc 2")
        if missed := critical_misses(clip["critical"], words(clip["reference"])):
            out.append(f"trường quan trọng không có trong bản chép ({', '.join(missed)}): ghi critical riêng")
        numbers = PHONE.finditer(digits_from_speech(clip["reference"]))
        if any(not re.fullmatch(r"0900000\d{3}", m.group()) for m in numbers):
            out.append("bản chép có số điện thoại ngoài dạng 0900000xxx")
    return out


def problems(manifest: Path, audio_dir: Path | None = None) -> list[str]:
    try:
        clips = load_clips(manifest)
    except EvalError as exc:
        return [str(exc)]
    data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    scripts = {s["script_id"] for s in data.get("scripts") or []}
    out = [f"{c['clip_id']}: {why}" for c in clips for why in clip_problems(c, scripts)]
    shas = Counter(c["sha256"] for c in clips if c.get("sha256"))
    out += [f"{c['clip_id']}: trùng tệp với đoạn khác" for c in clips if shas[c.get("sha256")] > 1]
    # Mỗi bản ký là của một người
    for one, many, what in (
        ("consent_ref", "speaker_code", "một consent_ref dùng cho nhiều người đọc"),
        ("speaker_code", "consent_ref", "một người đọc có nhiều consent_ref"),
        ("speaker_code", "accent", "một người đọc có nhiều giọng"),
    ):
        seen: dict[str, set[str]] = defaultdict(set)
        for c in clips:
            if c.get(one) and c.get(many):
                seen[str(c[one])].add(str(c[many]))
        out += [f"{key}: {what}" for key, values in sorted(seen.items()) if len(values) > 1]
    if audio_dir is not None:
        out += _audio_problems(clips, audio_dir)
    return out


def describe(path: Path) -> str:
    with wave.open(str(path), "rb") as f:
        seconds = f.getnframes() / f.getframerate()
    return f'sha256: "{sha256_file(path)}"\nduration_s: {seconds:.1f}'


def _audio_problems(clips: list[dict[str, Any]], audio_dir: Path) -> list[str]:
    if audio_dir.resolve().is_relative_to(ROOT):
        return ["thư mục âm thanh nằm trong kho mã"]
    out: list[str] = []
    for clip in clips:
        try:
            check_audio([clip], audio_dir)
            with wave.open(str(audio_dir / f"{clip['clip_id']}.wav"), "rb") as f:
                seconds = f.getnframes() / f.getframerate()
        except (EvalError, wave.Error, EOFError) as exc:
            out.append(f"{clip['clip_id']}: {exc}")
            continue
        said = clip.get("duration_s")
        if isinstance(said, int | float) and abs(said - seconds) > 0.1:
            out.append(f"{clip['clip_id']}: duration_s khác thời lượng của tệp")
    return out


@dataclass(frozen=True, slots=True)
class Step:
    task: str
    what: str
    have: int
    need: int

    @property
    def done(self) -> bool:
        return self.have >= self.need


def progress(manifest: Path) -> list[Step]:
    """Đối chiếu với DoD trong tasks.md. Chỉ đếm đoạn có đồng ý."""
    clips = [c for c in load_clips(manifest) if c.get("consent_ref") and c.get("sha256")]
    data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    demo = {r["script_id"] for r in data.get("demo_scripts") or []}
    by = {a: [c for c in clips if c["accent"] == a] for a in ACCENTS}
    readers = {a: len({c["speaker_code"] for c in rows}) for a, rows in by.items()}
    steps = [
        Step(
            "T025",
            "đoạn demo: kịch bản trong demo_scripts, có tiếng mưa, thuộc phần chọn",
            len(
                {
                    c["script_id"]
                    for c in clips
                    if c.get("script_id") in demo and c.get("noise") == "mua" and c["split"] == "chon"
                }
            ),
            MIN_DEMO,
        ),
        Step("T037", "đoạn giọng Bắc và Nam", len(by["bac"]) + len(by["nam"]), 34),
    ]
    for accent, name in ACCENTS.items():
        task = "T038" if accent == "trung" else "T037"
        steps += [
            Step(task, f"đoạn giọng {name}", len(by[accent]), MIN_PER_ACCENT),
            Step(task, f"người đọc giọng {name}", readers[accent], MIN_READERS),
            Step(
                task,
                f"đoạn giọng {name} đã trộn tiếng nền",
                sum(c.get("noise") != "sach" for c in by[accent]),
                1,
            ),
            Step(task, f"phần có giọng {name} (chọn, kiểm)", len({c["split"] for c in by[accent]}), 2),
        ]
    need = max(MIN_TOTAL, len(clips))
    return [
        *steps,
        Step("T038", "đoạn của cả tập", len(clips), MIN_TOTAL),
        Step("T051", "đoạn có bản chép lượt một", sum(bool(c.get("reference")) for c in clips), need),
        Step(
            "T052",
            "đoạn có bản chép thống nhất từ hai lượt",
            sum(bool(c.get("reference")) and c.get("ref_passes") == 2 and "ref_diff" in c for c in clips),
            need,
        ),
    ]


def missing_from_plan(manifest: Path, plan: Path = PLAN) -> Counter[tuple[str, str, str, str]]:
    """Các đoạn trong kế hoạch chưa có dòng nào khớp: (giọng, phần, kịch bản, tiếng nền)."""
    data = yaml.safe_load(plan.read_text(encoding="utf-8"))
    slots = {s["slot"]: s for s in data["slots"]}
    want = Counter(
        (slots[c["slot"]]["accent"], slots[c["slot"]]["split"], c["script_id"], c["noise"])
        for c in data["clips"]
    )
    return want - Counter(
        (c["accent"], c["split"], str(c.get("script_id")), str(c.get("noise")))
        for c in load_clips(manifest)
        if c.get("consent_ref")
    )


def not_ready(manifest: Path, audio_dir: Path | None = None) -> list[str]:
    """Vì sao tập chưa được đóng băng; rỗng khi đủ."""
    if found := problems(manifest, audio_dir):
        return found
    out = [f"{s.task}: {s.what} {s.have}/{s.need}" for s in progress(manifest) if not s.done]
    if (total := len(load_clips(manifest))) > MAX_TOTAL:
        out.append(f"T038: tập có {total} đoạn, quá {MAX_TOTAL}")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm bảng khai tập ghi âm đánh giá (F20)")
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument(
        "--audio-dir", type=Path, help=f"đối chiếu với tệp thật (mặc định: biến {AUDIO_DIR_ENV})"
    )
    parser.add_argument("--complete", action="store_true", help="mã thoát 1 khi tập chưa đủ để đóng băng")
    parser.add_argument("--describe", type=Path, help="chỉ in mã băm và thời lượng của một tệp WAV")
    args = parser.parse_args(argv)
    if args.describe:
        try:
            print(describe(args.describe))
        except (OSError, EOFError, wave.Error) as exc:
            print(f"DỪNG: không đọc được WAV ({type(exc).__name__})", file=sys.stderr)
            return 2
        return 0
    folder = args.audio_dir or (Path(os.environ[AUDIO_DIR_ENV]) if os.environ.get(AUDIO_DIR_ENV) else None)
    if found := problems(args.manifest, folder):
        print("LỖI trong bảng khai:", *found, sep="\n  ", file=sys.stderr)
        return 2
    for s in progress(args.manifest):
        print(f"{'ĐỦ   ' if s.done else 'THIẾU'} {s.task}  {s.what}: {s.have}/{s.need}")
    print(f"Còn {missing_from_plan(args.manifest).total()} đoạn trong kế hoạch chưa ghi (ke-hoach.yaml).")
    if folder is None:
        print(f"Chưa đối chiếu tệp âm thanh: không có --audio-dir hay {AUDIO_DIR_ENV}.")
    return 1 if args.complete and not_ready(args.manifest, folder) else 0


if __name__ == "__main__":
    raise SystemExit(main())
