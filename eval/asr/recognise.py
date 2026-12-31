"""Chạy bộ nhận dạng thật trên tập ghi âm và ghi bản nhận dạng cho ``choose.py`` và ``wer.py`` (F20 T040).

Dùng đúng bộ nhận dạng của sản phẩm (``cuunan.extraction.asr``), OFFLINE, không bộ đệm. Phần ``chon`` chạy bao nhiêu lần cũng được.
Phần ``kiem`` chỉ chạy một lần: lệnh kiểm tập đã đủ, bảng khai, giao thức và lựa chọn đã đóng băng, rồi để lại dấu ``kiem-da-chay.json``
trước khi nghe đoạn đầu tiên. Có dấu đó thì lệnh từ chối.

Cách dùng (trong backend/, cần gói faster-whisper và thư mục mô hình):
  uv run python ../eval/asr/recognise.py --split chon --model-dir C:/mo-hinh/a --out <thư mục>/a.json
  uv run python ../eval/asr/recognise.py --split kiem --model-dir C:/mo-hinh/a --out <thư mục>/kiem.json
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
import time
import wave
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cuunan.extraction.asr import Recogniser, open_recogniser  # noqa: E402

from eval.asr.check_set import MANIFEST, MAX_BYTES, MAX_SECONDS, audio_problems, not_ready  # noqa: E402
from eval.asr.wer import (  # noqa: E402
    AUDIO_DIR_ENV,
    MARK,
    SPLITS,
    EvalError,
    consented,
    load_clips,
)
from eval.freeze import DEFAULT_FROZEN_MD, FreezeError, sha256_file, sha256_lf, verify  # noqa: E402

HERE = Path(__file__).resolve().parent
CHOICE = HERE / "lua-chon.json"
PROTOCOL = HERE / "GIAO-THUC.md"


def _silence() -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(16_000)
        f.writeframes(bytes(32_000))
    return out.getvalue()


def warm_up(recogniser: Recogniser) -> tuple[str, str]:
    """Nạp mô hình trước khi bấm giờ; trả tên bộ nhận dạng và tham số."""
    heard = recogniser.recognise(_silence(), "khoang-lang")
    if not recogniser.ready:
        raise EvalError(f"bộ nhận dạng chưa sẵn sàng: {recogniser.status()['reason']}")
    if heard.duration_s is None:
        raise EvalError("bộ nhận dạng không giải mã được cả một tệp im lặng")
    return heard.model_version, heard.params_version


def listen(recogniser: Recogniser, clips: Sequence[dict[str, Any]], audio_dir: Path) -> dict[str, Any]:
    """Nghe từng đoạn. Đoạn đã nghe mà không ra chữ vẫn có mặt với văn bản rỗng để bộ tính đếm là sai hết.

    Tệp mà bộ nhận dạng không đọc được (``duration_s`` trống) thì khác: đó là hỏng tệp hay hỏng máy, không phải nghe sai.
    """
    out: dict[str, Any] = {"clips": {}, "segments": {}, "took_s": {}, "duration_s": {}}
    for clip in clips:
        clip_id = clip["clip_id"]
        path = audio_dir / f"{clip_id}.wav"
        audio = path.read_bytes()
        with wave.open(str(path), "rb") as f:
            seconds = f.getnframes() / f.getframerate()
        started = time.perf_counter()
        heard = recogniser.recognise(audio, clip["sha256"])
        took = time.perf_counter() - started
        if not recogniser.ready:
            raise EvalError(f"bộ nhận dạng dừng ở đoạn {clip_id}: {recogniser.status()['reason']}")
        if heard.duration_s is None:
            raise EvalError(f"bộ nhận dạng không đọc được đoạn {clip_id} ({heard.unheard}): không chấm")
        out["clips"][clip_id] = " ".join(s.text for s in heard.segments if not s.unclear)
        out["segments"][clip_id] = [
            {"text": s.text, "confidence": s.confidence, "unclear": s.unclear} for s in heard.segments
        ]
        out["took_s"][clip_id] = round(took, 3)
        out["duration_s"][clip_id] = round(seconds, 3)
    return out


def frozen_inputs(
    paths: Sequence[Path], *, frozen: Path = DEFAULT_FROZEN_MD, root: Path = ROOT
) -> dict[str, str]:
    """Mã băm của các tệp đã đóng băng; tệp nào chưa có trong sổ hoặc đã đổi thì dừng."""
    try:
        for path in paths:
            verify(path, "ket-qua", frozen_path=frozen, root=root)
        return {p.name: sha256_lf(p) for p in paths}
    except (FreezeError, OSError) as exc:
        raise EvalError(f"chưa đóng băng đủ: {exc}") from exc


def allow_final(
    manifest: Path,
    audio_dir: Path,
    made_by: tuple[str, str],
    *,
    choice: Path = CHOICE,
    protocol: Path = PROTOCOL,
    frozen: Path = DEFAULT_FROZEN_MD,
    root: Path = ROOT,
) -> dict[str, str]:
    """Đủ điều kiện chạy phần kiểm hay chưa; trả mã băm của những thứ đã đóng băng."""
    if why := not_ready(manifest, audio_dir):
        raise EvalError("tập chưa đủ để chạy phần kiem: " + "; ".join(why))
    rules = frozen_inputs((manifest, protocol), frozen=frozen, root=root)
    final = rules | frozen_inputs((choice,), frozen=frozen, root=root)
    picked = json.loads(choice.read_text(encoding="utf-8"))
    if picked.get("sha256") != rules:
        raise EvalError(
            "lựa chọn được làm trên bảng khai hay giao thức khác bản đang đóng băng: chạy lại choose.py"
        )
    if (picked["engine"], picked["params"]) != made_by:
        raise EvalError(f"mô hình đang nạp ({made_by[0]}, {made_by[1]}) khác lựa chọn đã đóng băng")
    return final


def leave_mark(mark: Path, made_by: tuple[str, str], frozen: dict[str, str]) -> None:
    body = {
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
        "engine": made_by[0],
        "params": made_by[1],
        "sha256": frozen,
    }
    try:
        with mark.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(body, ensure_ascii=False, indent=2) + "\n")
    except FileExistsError as exc:
        raise EvalError(f"phần kiem đã chạy một lần ({mark.name}): không chạy lại") from exc


def seal(mark: Path, hyp: Path) -> None:
    """Ghi mã băm bản nhận dạng vào dấu: ``wer.py --result`` chỉ nhận đúng tệp này."""
    body = json.loads(mark.read_text(encoding="utf-8")) | {"hyp_sha256": sha256_file(hyp)}
    mark.write_text(json.dumps(body, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def run(
    recogniser: Recogniser,
    split: str,
    audio_dir: Path,
    *,
    manifest: Path = MANIFEST,
    mark: Path = MARK,
    **final: Any,
) -> dict[str, Any]:
    if audio_dir.resolve().is_relative_to(ROOT):
        raise EvalError("thư mục âm thanh nằm trong kho mã")
    clips = [c for c in load_clips(manifest) if c["split"] == split and consented(c)]
    if not clips:
        raise EvalError(f"phần {split} chưa có đoạn ghi âm nào có đồng ý")
    # Đọc trọn mọi tệp trước khi nghe: không để hỏng giữa chừng, nhất là sau khi đã để dấu phần kiem
    if bad := audio_problems(clips, audio_dir):
        raise EvalError("; ".join(bad))
    made_by = warm_up(recogniser)
    if split == "kiem":
        leave_mark(mark, made_by, allow_final(manifest, audio_dir, made_by, **final))
    return {
        "engine": made_by[0],
        "params": made_by[1],
        "split": split,
        "manifest_sha256": sha256_lf(manifest),
        **listen(recogniser, clips, audio_dir),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Nghe tập ghi âm bằng bộ nhận dạng của sản phẩm (F20 T040)")
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--compute-type", default="int8")
    parser.add_argument("--audio-dir", type=Path, help=f"thư mục âm thanh (mặc định: biến {AUDIO_DIR_ENV})")
    parser.add_argument("--out", type=Path, required=True, help="tệp JSON ra, ngoài kho mã")
    args = parser.parse_args(argv)
    folder = args.audio_dir or (Path(os.environ[AUDIO_DIR_ENV]) if os.environ.get(AUDIO_DIR_ENV) else None)
    try:
        if folder is None:
            raise EvalError(f"cần thư mục âm thanh: --audio-dir hoặc biến {AUDIO_DIR_ENV}")
        # Kiểm chỗ ghi trước: phần kiem không được hỏng vì sai đường dẫn sau khi đã nghe
        if args.out.exists() or not args.out.parent.is_dir() or args.out.resolve().is_relative_to(ROOT):
            raise EvalError("--out phải là tệp mới, trong thư mục có sẵn, ngoài kho mã")
        recogniser = open_recogniser(
            "faster_whisper",
            model_dir=args.model_dir,
            compute_type=args.compute_type,
            max_seconds=MAX_SECONDS,
            max_bytes=MAX_BYTES,
        )
        heard = run(recogniser, args.split, folder)
        with args.out.open("x", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(heard, ensure_ascii=False, indent=1) + "\n")
        if args.split == "kiem":
            seal(MARK, args.out)
    except (EvalError, OSError, wave.Error, json.JSONDecodeError, KeyError) as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    print(f"{heard['engine']}: đã nghe {len(heard['clips'])} đoạn phần {args.split}, ghi {args.out.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
