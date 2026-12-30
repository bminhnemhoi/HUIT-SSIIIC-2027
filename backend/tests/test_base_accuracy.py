"""F13 T029 (AC-F13-20): từ kết quả đo một lần trên tập giữ riêng tới dòng "Độ chính xác nền" của bàn trực.

Mọi số ở đây là dựng cho kiểm thử; không ca nào mở tập giữ riêng.
"""

from __future__ import annotations

import json
import sys
from itertools import product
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
    readers=(True, False),
    rules_only_rows=None,
    rows=ROWS,
    commit: str | None = "a" * 12,
    errors=(),
    **manifest,
) -> Path:
    folder = tmp_path / "2026-12-30-do-mot-lan"
    metrics = {"true_case_downgraded_as_fake": {"value": 0}, "invariant_violations": {"value": violations}}
    for (setup, reader), (scenario, ruleset) in product(
        zip(mo.SETUPS, readers, strict=True), zip(mo.OFFICIAL.scenarios, rulesets, strict=True)
    ):
        said = rules_only_rows if rules_only_rows and setup is mo.RULES_ONLY else rows
        body = {
            "dataset_role": role,
            "run": {
                "ruleset_version": ruleset,
                "requested_provider": "none",
                "second_reader": reader,
                "git_commit": commit if setup is mo.RULES_ONLY else "a" * 12,
            },
            "replay_errors": list(errors),
            "rows": [
                {
                    "msg_id": f"X-{i}",
                    "order": i,
                    "gold_incident": f"I{i}",
                    "gold_urgency": gold,
                    "level": level,
                }
                for i, (level, gold) in enumerate(said)
            ],
        }
        mo._write(folder / setup.folder / scenario / "tung-tin.json", body)
        mo._write(folder / setup.folder / scenario / "report.json", {"metrics": metrics})
    for setup, name in product(mo.SETUPS, mo.OFFICIAL.cases):
        mo._write(
            folder / setup.folder / f"{Path(name).stem}.json", {"summary": {"counts": {"violations": 0}}}
        )
    body = {
        "notice_vi": mo.NOTICE,
        "rehearsal": False,
        "git_commit": "a" * 40,
        "finished_at": "2026-12-29T18:30:00+00:00",
        "files": {p.relative_to(folder).as_posix(): mo.sha256(p) for p in folder.rglob("*.json")},
    }
    mo._write(folder / mo.MANIFEST, body | manifest)
    return folder


def test_exported_file_reaches_the_console(settings, tmp_path, capsys):
    out = tmp_path / "base.json"
    assert ba.main([str(_run_dir(tmp_path)), "--out", str(out)]) == 0
    assert "Chung kết: 66,7% (n = 6, đo ngày 2026-12-30)" in capsys.readouterr().out
    body = json.loads(out.read_text(encoding="utf-8"))
    assert [r["second_reader"] for r in body] == [True, False]
    assert body[0]["by_scenario"] == {s: {"right": 2, "n": 3} for s in mo.OFFICIAL.scenarios}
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


def test_a_step_where_git_was_slow_is_still_exported(tmp_path):
    """Lệnh đo nhận bước đó sau khi hỏi lại bản chép; ở đây từ chối thì lần đo duy nhất không ra được độ chính xác nền."""
    assert len(ba.export(_run_dir(tmp_path, commit=None))) == 2


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ({"rehearsal": True, "notice_vi": mo.REHEARSAL_NOTICE}, "tập phát triển"),
        ({"role": "phat_trien"}, "không phải tập giữ riêng"),
        ({"finished_at": None}, "chưa chạy xong"),
        ({"violations": 1}, "dừng công bố"),
        ({"rulesets": (RULESET_VERSION, "rules-khac")}, "cùng một cấu hình"),
        ({"rows": [("CHO_NGUOI_DUYET", "P1")]}, "không tự xếp mức"),
        ({"readers": (True, True)}, "không chạy đúng cấu hình chỉ quy tắc"),
        ({"commit": "c45d97cd3fe3"}, "commit khác"),
        ({"commit": "a" * 12 + "-dirty"}, "commit khác"),
        ({"errors": ["X-9: RuntimeError"]}, "1 tin làm hệ thống ném lỗi"),
        ({"files": {}}, "bị sửa sau khi đo"),
    ],
    ids=[
        "chay-thu",
        "tap-phat-trien",
        "do-dang",
        "vi-pham",
        "lech-luat",
        "khong-mau",
        "nham-cau-hinh",
        "commit-khac",
        "sua-do",
        "tin-loi",
        "so-khong-ghi-tep",
    ],
)
def test_export_refuses(tmp_path, capsys, change, why):
    out = tmp_path / "base.json"
    assert ba.main([str(_run_dir(tmp_path, **change)), "--out", str(out)]) == 2
    assert why in capsys.readouterr().err
    assert not out.exists()


def test_export_refuses_a_result_edited_after_the_run(tmp_path, capsys):
    folder = _run_dir(tmp_path)
    path = folder / mo.FINAL.folder / mo.OFFICIAL.scenarios[0] / "tung-tin.json"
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
    mo._write(path, [row | change for row in ba.export(_run_dir(tmp_path))])
    assert load_base_accuracy(path) == UNMEASURED


def test_console_shows_the_number_of_the_setup_it_runs(settings, tmp_path):
    """Chung kết bật người đọc thứ hai: không mượn số của cấu hình chỉ quy tắc, và ngược lại."""
    path = tmp_path / "base.json"
    mo._write(path, ba.export(_run_dir(tmp_path, rules_only_rows=[("P1", "P1"), ("P3", "P1")])))
    shown = {}
    for on in (True, False):
        update = {"base_accuracy_path": path, "second_reader": on}
        center = CommandCenter(settings.model_copy(update=update), use_configured_client=False)
        shown[on] = center.blind.stats()["base_accuracy"]["accuracy"]
    assert shown == {True: 0.6667, False: 0.5}
    mo._write(path, json.loads(path.read_text(encoding="utf-8"))[1:])
    assert load_base_accuracy(path, second_reader=True) == UNMEASURED


def test_running_a_model_does_not_borrow_the_rules_only_number(settings, tmp_path):
    path = tmp_path / "base.json"
    mo._write(path, ba.export(_run_dir(tmp_path)))
    update = {"base_accuracy_path": path, "llm_provider": LlmProvider.OLLAMA}
    center = CommandCenter(settings.model_copy(update=update), use_configured_client=False)
    assert center.blind.stats()["base_accuracy"] == UNMEASURED
