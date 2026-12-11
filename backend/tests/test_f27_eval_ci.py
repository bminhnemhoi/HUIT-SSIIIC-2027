"""F27 T053: the eval job is always present, with a conditional expensive step."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def test_eval_job_is_present_and_gates_only_the_expensive_steps():
    workflow = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
    assert "paths" not in (workflow[True]["pull_request"] or {})
    job = workflow["jobs"]["eval"]
    assert "if" not in job
    scope = next(step for step in job["steps"] if step.get("id") == "scope")
    assert "backend/src/cuunan/extraction/" in scope["run"]
    assert "eval/" in scope["run"]
    evaluation = next(step for step in job["steps"] if "promptfooconfig.ci.yaml" in step.get("run", ""))
    assert "steps.scope.outputs.changed == 'true'" in evaluation["if"]
    artifact = next(
        step for step in job["steps"] if step.get("uses", "").startswith("actions/upload-artifact@")
    )
    assert "always()" in artifact["if"]
    assert "steps.scope.outputs.changed == 'true'" in artifact["if"]
