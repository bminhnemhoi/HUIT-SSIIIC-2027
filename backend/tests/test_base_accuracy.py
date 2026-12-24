"""F13 T029 (AC-F13-20): từ kết quả đo một lần trên tập giữ riêng tới dòng "Độ chính xác nền" của bàn trực.

Mọi số ở đây là dựng cho kiểm thử; không ca nào mở tập giữ riêng.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval import base_accuracy as ba  # noqa: E402
from eval import measure_once as mo  # noqa: E402

from cuunan import RULESET_VERSION  # noqa: E402
from cuunan.config import LlmProvider  # noqa: E402
from cuunan.service import CommandCenter  # noqa: E402
from cuunan.service.blind import UNMEASURED, load_base_accuracy  # noqa: E402

# (mức hệ thống xếp, nhãn): 3 tin tự xếp mức, 2 đúng; tin chuyển người không tính vào mẫu
ROWS = [("P1", "P1"), ("P2", "P3"), ("P3", "P3"), ("CHO_NGUOI_DUYET", "P1")]


def _run_dir(
    tmp_path,
    *,
    role="giu_rieng",
    rulesets=(RULESET_VERSION, RULESET_VERSION),
    violations=0,
    rows=ROWS,
    **manifest,
) -> Path:
    folder = tmp_path / "2026-12-30-do-mot-lan"
    metrics = {"true_case_downgraded_as_fake": {"value": 0}, "invariant_violations": {"value": violations}}
    for scenario, ruleset in zip(mo.OFFICIAL.scenarios, rulesets, strict=True):
        body = {
            "dataset_role": role,
            "run": {"ruleset_version": ruleset, "requested_provider": "none"},
            "rows": [
                {
                    "msg_id": f"X-{i}",
                    "order": i,
                    "gold_incident": f"I{i}",
                    "gold_urgency": gold,
                    "level": level,
                }
                for i, (level, gold) in enumerate(rows)
            ],
        }
        mo._write(folder / scenario / "tung-tin.json", body)
        mo._write(folder / scenario / "report.json", {"metrics": metrics})
    for name in mo.OFFICIAL.cases:
        mo._write(folder / f"{Path(name).stem}.json", {"summary": {"counts": {"violations": 0}}})
    body = {
        "notice_vi": mo.NOTICE,
        "rehearsal": False,
        "git_commit": "a" * 40,
        "finished_at": "2026-12-29T18:30:00+00:00",
        "files": {p.relative_to(folder).as_posix(): mo.sha256(p) for p in folder.rglob("*.json")},
    }
    mo._write(folder / mo.MANIFEST, body | manifest)
    return folder


def test_exported_file_reaches_the_console(settings, tmp_path):
    out = tmp_path / "base.json"
    assert ba.main([str(_run_dir(tmp_path)), "--out", str(out)]) == 0
    body = json.loads(out.read_text(encoding="utf-8"))
    assert body["by_scenario"] == {s: {"right": 2, "n": 3} for s in mo.OFFICIAL.scenarios}
    center = CommandCenter(
        settings.model_copy(update={"base_accuracy_path": out}), use_configured_client=False
    )
    assert center.blind.stats()["base_accuracy"] == {
        "measured": True,
        "accuracy": 0.6667,  # 4 trong 6 tin tự xếp mức
        "measured_on": "2026-12-30",  # ngày ở Việt Nam, không phải ngày UTC
        "n": 6,
        "notice_vi": mo.NOTICE,
    }


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"rehearsal": True, "notice_vi": mo.REHEARSAL_NOTICE}, "tập phát triển"),
        ({"role": "phat_trien"}, "không phải tập giữ riêng"),
        ({"finished_at": None}, "chưa chạy xong"),
        ({"violations": 1}, "dừng công bố"),
        ({"rulesets": (RULESET_VERSION, "rules-khac")}, "cùng một cấu hình"),
        ({"rows": [("CHO_NGUOI_DUYET", "P1")]}, "không tự xếp mức"),
    ],
    ids=["chay-thu", "tap-phat-trien", "do-dang", "vi-pham", "lech-luat", "khong-mau"],
)
def test_export_refuses(tmp_path, capsys, change, why):
    out = tmp_path / "base.json"
    assert ba.main([str(_run_dir(tmp_path, **change)), "--out", str(out)]) == 2
    assert why in capsys.readouterr().err
    assert not out.exists()


def test_export_refuses_a_result_edited_after_the_run(tmp_path, capsys):
    folder = _run_dir(tmp_path)
    path = folder / mo.OFFICIAL.scenarios[0] / "tung-tin.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"P2"', '"P3"'), encoding="utf-8")
    assert ba.main([str(folder), "--out", str(tmp_path / "base.json")]) == 2
    assert "bị sửa sau khi đo" in capsys.readouterr().err


@pytest.mark.parametrize(
    "change",
    [
        {"role": "phat_trien"},
        {"role": None},
        {"notice_vi": ""},
        {"ruleset_version": "rules-2026.01.01"},
        {"provider": "ollama"},
        {"n": 0},
        {"measured_on": ""},
    ],
    ids=["s1", "khong-ghi-tap", "thieu-cau-kem", "luat-khac", "mo-hinh-khac", "khong-mau", "khong-ngay"],
)
def test_console_shows_no_number_from_an_unfit_file(tmp_path, change):
    """Số đo trên S1, của bộ luật khác hay thiếu câu phải kèm: bàn trực ghi "chưa đo", không có con số nào."""
    path = tmp_path / "base.json"
    mo._write(path, ba.export(_run_dir(tmp_path)) | change)
    assert load_base_accuracy(path) == UNMEASURED


def test_running_a_model_does_not_borrow_the_rules_only_number(settings, tmp_path):
    path = tmp_path / "base.json"
    mo._write(path, ba.export(_run_dir(tmp_path)))
    update = {"base_accuracy_path": path, "llm_provider": LlmProvider.OLLAMA}
    center = CommandCenter(settings.model_copy(update=update), use_configured_client=False)
    assert center.blind.stats()["base_accuracy"] == UNMEASURED
