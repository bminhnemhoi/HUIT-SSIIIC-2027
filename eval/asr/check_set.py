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
import math
import os
import re
import sys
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

from eval.asr.mix_noise import MixError, read_wav  # noqa: E402
from eval.asr.wer import (  # noqa: E402
    ACCENTS,
    AUDIO_DIR_ENV,
    CLIP_ID,
    CODE,
    EvalError,
    check_audio,
    consented,
    critical_misses,
    load_clips,
    read_manifest,
    shown,
    words,
)
from eval.freeze import sha256_file  # noqa: E402

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.yaml"
PLAN = HERE / "ke-hoach.yaml"
NOISES = ("sach", "mua", "gio", "may_no")
MAX_SECONDS = 120  # bằng CUUNAN_ASR_MAX_SECONDS: đoạn dài hơn thì bộ nhận dạng từ chối
MAX_BYTES = 10_000_000  # bằng CUUNAN_ASR_MAX_BYTES: WAV 48 kHz quá 104 giây là vượt
MIN_PER_ACCENT, MIN_READERS, MIN_TOTAL, MAX_TOTAL = 16, 3, 50, 100
MIN_DEMO = 3

_SPEAKER = {"bac": "B", "trung": "T", "nam": "N"}
_SHA = re.compile(r"[0-9a-f]{64}")
# Bảng khai là tệp công khai: cột ngoài danh sách này (tên, số điện thoại, ghi chú về người đọc) bị từ chối
_COLUMNS = frozenset(
    [
        "clip_id",
        "speaker_code",
        "accent",
        "noise",
        "snr_db",
        "split",
        "sha256",
        "duration_s",
        "script_id",
        "reference",
        "critical",
        "consent_ref",
        "demo_consent",
        "ref_passes",
        "ref_diff",
    ]
)


def _number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def clip_problems(clip: dict[str, Any], scripts: set[str]) -> list[str]:
    """Lỗi của một dòng. Không in lại giá trị sai: nó có thể là tên hay số điện thoại thật."""
    out: list[str] = []
    if extra := sorted(set(map(str, clip)) - _COLUMNS):
        out.append(f"cột lạ: {', '.join(extra)}")
    if not CLIP_ID.fullmatch(str(clip["clip_id"])) or not clip["clip_id"].startswith(clip["accent"] + "-"):
        out.append("clip_id phải có dạng như trung-01-mua-01, theo đúng giọng, không có tên người")
    code = str(clip["speaker_code"])
    if not CODE.fullmatch(code) or code[0] != _SPEAKER[clip["accent"]]:
        out.append("speaker_code phải là mã ẩn danh như B01, T01, N01 theo đúng giọng")
    if not consented(clip):
        out.append("thiếu consent_ref dạng DY-2026-001")
    if not isinstance(clip.get("demo_consent", False), bool):
        out.append("demo_consent chỉ là true hoặc false, theo đúng bản ký")
    if not _SHA.fullmatch(str(clip.get("sha256") or "")):
        out.append("sha256 phải là 64 chữ số hex viết thường")
    if clip.get("script_id") not in scripts:
        out.append("script_id không có trong scripts")
    seconds = clip.get("duration_s")
    if not _number(seconds) or not 0 < seconds <= MAX_SECONDS:
        out.append(f"duration_s phải lớn hơn 0 và không quá {MAX_SECONDS}")
    noise, snr = clip.get("noise"), clip.get("snr_db")
    if noise not in NOISES:
        out.append(f"noise phải là một trong {', '.join(NOISES)}")
    elif noise == "sach" and snr is not None:
        out.append("đoạn sạch không có snr_db")
    elif noise != "sach" and not _number(snr):
        out.append("đoạn đã trộn cần snr_db mà mix_noise.py in ra")
    if clip.get("reference"):
        if clip.get("ref_passes") not in (1, 2):
            out.append("có reference thì cần ref_passes là 1 hoặc 2")
        if clip.get("ref_passes") == 2 and type(clip.get("ref_diff")) is not int:
            out.append("ref_passes 2 cần ref_diff; cả hai do transcripts.py settle ghi")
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
    scripts = {s["script_id"] for s in read_manifest(manifest).get("scripts") or []}
    out = [
        f"đoạn thứ {i} {shown(c['clip_id'])}: {why}"
        for i, c in enumerate(clips, 1)
        for why in clip_problems(c, scripts)
    ]
    shas = Counter(c["sha256"] for c in clips if c.get("sha256"))
    out += [f"{shown(c['clip_id'])}: trùng tệp với đoạn khác" for c in clips if shas[c.get("sha256")] > 1]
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
        out += [f"{shown(key)}: {what}" for key, values in sorted(seen.items()) if len(values) > 1]
    said = {s: {str(c.get("script_id")) for c in clips if c["split"] == s} for s in ("chon", "kiem")}
    # Bộ nhận dạng được chọn trên lời nào thì không được chấm lại trên lời đó
    out += [
        f"{k}: kịch bản có ở cả phần chọn và phần kiểm" for k in sorted(said["chon"] & said["kiem"] & scripts)
    ]
    if audio_dir is not None:
        out += audio_problems(clips, audio_dir)
    return out


def playable_seconds(path: Path) -> float:
    """Thời lượng của WAV một kênh, 16 bit mà bộ nhận dạng chắc chắn nghe được.

    Đọc hết mẫu, không tin phần đầu tệp: tệp bị cắt, quá cỡ hay chỉ có im lặng (quên bật mic) đều bị từ chối ở đây.
    """
    if path.stat().st_size > MAX_BYTES:
        raise MixError(f"{path.name}: quá 10 MB, bộ nhận dạng không nghe; đổi sang 16 kHz")
    rate, samples = read_wav(path)
    if not any(samples):
        raise MixError(f"{path.name}: chỉ có im lặng")
    if len(samples) > MAX_SECONDS * rate:
        raise MixError(f"{path.name}: dài quá {MAX_SECONDS} giây")
    return len(samples) / rate


def describe(path: Path) -> str:
    return f'duration_s: {playable_seconds(path):.1f}\nsha256: "{sha256_file(path)}"'


def unlisted_audio(manifest: Path, audio_dir: Path) -> list[str]:
    """Tệp trong thư mục âm thanh mà bảng khai không có: chưa thêm dòng, hoặc đã rút đồng ý mà chưa xóa."""
    listed = {f"{c['clip_id']}.wav" for c in load_clips(manifest)}
    return sorted(p.name for p in audio_dir.rglob("*") if p.is_file() and p.name not in listed)


def audio_problems(clips: list[dict[str, Any]], audio_dir: Path) -> list[str]:
    if audio_dir.resolve().is_relative_to(ROOT):
        return ["thư mục âm thanh nằm trong kho mã"]
    out: list[str] = []
    for clip in clips:
        try:
            check_audio([clip], audio_dir)
            seconds = playable_seconds(audio_dir / f"{clip['clip_id']}.wav")
        except (EvalError, MixError, OSError) as exc:
            out.append(f"{shown(clip['clip_id'])}: {exc}")
            continue
        said = clip.get("duration_s")
        if _number(said) and abs(said - seconds) > 0.1:
            out.append(f"{shown(clip['clip_id'])}: duration_s khác thời lượng của tệp")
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
    clips = [c for c in load_clips(manifest) if consented(c) and c.get("sha256")]
    demo = {r["script_id"] for r in read_manifest(manifest).get("demo_scripts") or []}
    by = {a: [c for c in clips if c["accent"] == a] for a in ACCENTS}
    readers = {a: len({c["speaker_code"] for c in rows}) for a, rows in by.items()}
    steps = [
        Step(
            "T025",
            "đoạn demo: có tiếng mưa, thuộc phần chọn, người đọc đồng ý phát (demo_consent)",
            len(
                {
                    c["script_id"]
                    for c in clips
                    if c.get("script_id") in demo
                    and c.get("noise") == "mua"
                    and c["split"] == "chon"
                    and c.get("demo_consent") is True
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
        if consented(c)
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
        except (OSError, MixError) as exc:
            print(f"DỪNG: {exc}", file=sys.stderr)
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
    elif extra := unlisted_audio(args.manifest, folder):
        print(
            "Tệp không có dòng trong clips (chưa khai, hoặc đã rút đồng ý thì phải xóa):", *extra, sep="\n  "
        )
    if not args.complete:
        return 0
    why = not_ready(args.manifest, folder)
    if folder is None:
        why.append("chưa đối chiếu với thư mục âm thanh")
    if why:
        print("CHƯA ĐÓNG BĂNG ĐƯỢC:", *why, sep="\n  ", file=sys.stderr)
    return 1 if why else 0


if __name__ == "__main__":
    raise SystemExit(main())
