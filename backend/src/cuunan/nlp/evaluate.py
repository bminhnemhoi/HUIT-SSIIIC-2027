"""Bộ chấm độ chính xác chuẩn hóa tiếng Việt trên tập cặp đóng băng (F06 GĐ1, T024, AC-F06-14).

Chạy OFFLINE hoàn toàn bằng thư viện chuẩn + PyYAML:
  uv run python -m cuunan.nlp.evaluate ../eval/normalise/cap-chuan-hoa.yaml --readme ../eval/normalise/README.md --json
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import yaml

from cuunan.nlp.normalize import _PUNCT, NORMALISER_VERSION, fold, normalize_for_match
from cuunan.nlp.schema import normalise
from cuunan.stdio import vietnamese_output

_SHA_RE = re.compile(r"(?im)^\s*sha256\s*:\s*([0-9a-f]{64})\s*$")


def _reference_words(reference: str) -> list[str]:
    """Tách từ trên bản chuẩn đã gấp theo đúng luật dấu câu giữ số thập phân của ``normalize_for_match``."""
    return _PUNCT.sub(" ", fold(reference)).split()


def word_accuracy(got: str, reference: str) -> tuple[int, int]:
    """Căn chỉnh hai chuỗi từ bằng ``difflib.SequenceMatcher`` → (số từ khớp, tổng số từ bản chuẩn)."""
    got_words = got.split()
    ref_words = _reference_words(reference)
    if not ref_words:
        return (0, 0)
    matcher = difflib.SequenceMatcher(a=ref_words, b=got_words, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return matched, len(ref_words)


def read_frozen_sha256(readme_path: Path) -> str:
    """Đọc mã băm SHA-256 đã đóng băng từ tệp README của tập cặp."""
    text = readme_path.read_text(encoding="utf-8")
    m = _SHA_RE.search(text)
    if not m:
        raise ValueError(f"không tìm thấy dòng sha256 hợp lệ trong {readme_path}")
    return m.group(1).lower()


def evaluate_pairs(pair_file: Path, readme_path: Path | None = None) -> dict[str, Any]:
    """Chấm tập cặp chuẩn hóa và trả về báo cáo JSON theo ``data-model.md`` mục 5."""
    raw_bytes = pair_file.read_bytes()
    actual_sha = hashlib.sha256(raw_bytes).hexdigest()
    if readme_path is not None:
        expected_sha = read_frozen_sha256(readme_path)
        lf_sha = hashlib.sha256(raw_bytes.replace(b"\r\n", b"\n")).hexdigest()
        if actual_sha != expected_sha and lf_sha != expected_sha:
            raise ValueError(
                f"tập đã đổi sau khi đóng băng (README={expected_sha[:12]}, thực tế={actual_sha[:12]})"
            )

    pairs = yaml.safe_load(raw_bytes.decode("utf-8"))
    if not isinstance(pairs, list):
        raise ValueError("tệp cặp chuẩn hóa phải là danh sách YAML")

    total_matched = 0
    total_ref_words = 0
    kp_matched = 0
    kp_total = 0
    failures: list[dict[str, str]] = []

    for item in pairs:
        pid = str(item["id"])
        inp = str(item["input"])
        ref = str(item["reference"])
        got = normalize_for_match(inp)
        expected_folded = " ".join(_reference_words(ref))
        matched, ref_len = word_accuracy(got, ref)
        total_matched += matched
        total_ref_words += ref_len
        if got != expected_folded:
            failures.append({"id": pid, "input": inp, "expected": expected_folded, "got": got})

        expected_kps = item.get("key_phrases")
        if isinstance(expected_kps, list) and expected_kps:
            nt = normalise(inp)
            got_kps = {kp.restored.lower() for kp in nt.key_phrases}
            for want_kp in expected_kps:
                kp_total += 1
                if str(want_kp).lower() in got_kps:
                    kp_matched += 1

    word_acc = round(total_matched / total_ref_words, 4) if total_ref_words else 0.0
    kp_acc = round(kp_matched / kp_total, 4) if kp_total else None
    return {
        "word_accuracy": word_acc,
        "key_phrase_accuracy": kp_acc,
        "pairs": len(pairs),
        "set_sha256": actual_sha,
        "normaliser_version": NORMALISER_VERSION,
        "measured_at": date.today().isoformat(),
        "failures": failures,
        "label": "đo trên tập tổng hợp",
    }


def main(argv: list[str] | None = None) -> int:
    vietnamese_output()
    parser = argparse.ArgumentParser(description="Đo độ chính xác chuẩn hóa tiếng Việt (F06)")
    parser.add_argument("pairs", type=Path, help="Đường dẫn tệp YAML tập cặp chuẩn hóa")
    parser.add_argument("--readme", type=Path, default=None, help="Tệp README chứa sha256 đóng băng")
    parser.add_argument("--json", action="store_true", dest="as_json", help="In báo cáo dạng JSON")
    args = parser.parse_args(argv)
    try:
        report = evaluate_pairs(args.pairs, args.readme)
    except ValueError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 1
    if args.as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            f"Độ chính xác cấp từ: {report['word_accuracy'] * 100:.2f}% "
            f"({report['pairs']} cặp, {len(report['failures'])} ca sai) — {report['label']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
