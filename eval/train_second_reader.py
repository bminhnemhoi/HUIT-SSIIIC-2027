"""Học lại và kiểm "người đọc thứ hai" (``cuunan/extraction/second_reader.py``).

    cd backend
    uv run python ../eval/train_second_reader.py            # kiểm chứng chéo theo người viết, học lại, ghi trọng số
    uv run python ../eval/train_second_reader.py --check    # học lại trong bộ nhớ, so với trọng số đang dùng; mã thoát 1 khi lệch

Chỉ học trên tập phát triển ``eval/cases/doc-cap-cuu.yaml``. Không mở tập giữ riêng nào, không học trên S1 hay S3: hai kịch bản
đó chỉ dùng để đếm số tin P3 bị đưa thêm sang người trực."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))

from cuunan.extraction.second_reader import CARD, DIM, WEIGHTS, SecondReader, features  # noqa: E402

CASES = ROOT / "eval" / "cases" / "doc-cap-cuu.yaml"
VERSION = "second-reader-1"
THRESHOLD = 0.6  # chọn bằng kiểm chứng chéo dưới đây, trước khi chấm tập kiểm doc-cap-cuu-kiem.yaml
EPOCHS, RATE, BIAS_RATE, L2, SEED = 40, 0.1, 0.02, 2e-4, 0


def cases(path: Path = CASES) -> list[tuple[str, int, str]]:
    """(tin, 1 khi là P1, lô người viết). Bỏ các tin mơ hồ: chúng không có câu trả lời đúng để học."""
    out: list[tuple[str, int, str]] = []
    for case in yaml.safe_load(path.read_text(encoding="utf-8")):
        said = case["vars"]
        batch = case["description"].split("-")[0]
        if said.get("expect_priority") == "P1":
            out.append((said["text"], 1, batch))
        elif said.get("expect_not_priority") == "P1":
            out.append((said["text"], 0, batch))
    return out


def fit(rows: list[tuple[str, int, str]]) -> tuple[np.ndarray, float]:
    """Hồi quy logistic, hạ gradient từng tin (AdaGrad), hai lớp nặng bằng nhau. Cùng dữ liệu thì cùng kết quả."""
    rng = np.random.default_rng(SEED)
    found = [features(text) for text, _, _ in rows]
    gold = np.array([y for _, y, _ in rows], dtype=float)
    share = gold.mean()
    heavy = np.where(gold == 1, 0.5 / share, 0.5 / (1 - share))
    w, b, seen = np.zeros(DIM), 0.0, np.full(DIM, 1e-8)
    for _ in range(EPOCHS):
        for i in rng.permutation(len(rows)):
            at = found[i]
            scale = 1 / np.sqrt(len(at))
            p = 1 / (1 + np.exp(-(w[at].sum() * scale + b)))
            step = (p - gold[i]) * heavy[i]
            g = step * scale + L2 * w[at]
            seen[at] += g**2
            w[at] -= RATE * g / np.sqrt(seen[at])
            b -= BIAS_RATE * step
    return w, float(b)


def _reader(rows: list[tuple[str, int, str]]) -> SecondReader:
    w, b = fit(rows)
    return SecondReader(w, b, THRESHOLD, VERSION)


def cross_validate(rows: list[tuple[str, int, str]]) -> dict[str, float | int]:
    """Học các lô khác, chấm lô còn lại: mỗi lô do một nhóm người viết khác nhau, nên đây là phép thử với người viết mới."""
    score = np.zeros(len(rows))
    for batch in sorted({r[2] for r in rows}):
        reader = _reader([r for r in rows if r[2] != batch])
        for i, (text, _, mine) in enumerate(rows):
            if mine == batch:
                score[i] = reader.suspicion(text)
    gold = np.array([r[1] for r in rows])
    urgent, harmless = score[gold == 1], score[gold == 0]
    return {
        "auc": round(float((urgent[:, None] > harmless[None]).mean()), 3),
        "urgent": len(urgent),
        "urgent_suspected": int((urgent >= THRESHOLD).sum()),
        "harmless": len(harmless),
        "harmless_suspected": int((harmless >= THRESHOLD).sum()),
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="không ghi gì, chỉ so với trọng số đang dùng")
    args = ap.parse_args(argv)
    rows = cases()
    w, b = fit(rows)
    if args.check:
        card = json.loads(CARD.read_text(encoding="utf-8"))
        if card["trained_on_sha256"] != _sha(CASES):
            print("LỆCH: tập học đã đổi sau lần học cuối, chạy lại không kèm --check")
            return 1
        from cuunan.extraction.second_reader import second_reader

        now, stored = SecondReader(w, b, THRESHOLD, VERSION), second_reader()
        worst = max(abs(now.suspicion(t) - stored.suspicion(t)) for t, _, _ in rows)
        print(f"lệch điểm lớn nhất giữa trọng số đang dùng và lần học lại: {worst:.4f}")
        return 0 if worst < 0.01 else 1
    measured = cross_validate(rows)
    index = np.flatnonzero(w)
    np.savez_compressed(
        WEIGHTS,
        index=index.astype(np.uint16),
        weight=w[index].astype(np.float32),
        bias=np.float64(b),
    )
    card = {
        "version": VERSION,
        "threshold": THRESHOLD,
        "trained_on": "eval/cases/doc-cap-cuu.yaml",
        "trained_on_sha256": _sha(CASES),
        "sentences": len(rows),
        "weights": len(index),
        "cross_validation_by_batch": measured,
        "note_vi": "Tin do AI viết, nhãn AI đề xuất, chưa có người chuyên môn rà: số đo lạc quan so với tin thật.",
    }
    CARD.write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(card, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
