"""Thời gian từ lúc nhận tin tới khi có mức, đo bằng đồng hồ thật (F24 T028, AC-F24-16, giả thuyết H4).

Trình phát lại chạy theo giờ của kịch bản, nên giờ trong nhật ký của nó không nói gì về tốc độ xử lý. Ở đây mỗi tin
được nạp vào trung tâm chỉ huy bằng giờ máy, lần lượt, trong MỘT phiên: sự vụ tích lại dần như lúc vận hành, nên bước
gộp trùng phải so với mọi sự vụ đã có. Số đo lấy từ nhật ký quyết định: giờ của bản ghi ``TRIAGE`` trừ giờ của
``MSG:RECEIVED`` cùng tin.

Chạy ở gốc repo, bằng venv của backend:
  python eval/timing.py --scenario S1-dong-dak-lak-2025-11 --provider none --out <tệp.json>

Đây là thời gian xử lý khi các tin đến lần lượt, chưa phải thời gian chờ khi nhiều tin đến cùng lúc.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cuunan.config import EPHEMERAL_STATE, LlmProvider, get_settings  # noqa: E402
from cuunan.domain.models import DecisionLogEntry  # noqa: E402
from cuunan.replay.scenario import load_scenario, settings_for  # noqa: E402
from cuunan.service.center import CommandCenter  # noqa: E402

from eval.metrics import percentile  # noqa: E402
from eval.run_summary import machine_info  # noqa: E402


def time_to_triage(
    entries: Iterable[DecisionLogEntry], msg_to_incident: Mapping[str, str]
) -> tuple[dict[str, float], list[str]]:
    """Giây từ ``MSG:RECEIVED`` tới bản ghi ``TRIAGE`` đầu tiên sau đó của sự vụ chứa tin, theo ``source_ref``.

    Trả thêm danh sách tin chưa có mức (ví dụ đang chờ vị trí): đếm riêng, không gán số giả.
    """
    waiting: dict[str, list[tuple[str, Any]]] = {}
    seconds: dict[str, float] = {}
    for e in entries:
        if e.action == "MSG:RECEIVED":
            iid = msg_to_incident.get(str(e.payload.get("msg_id")))
            ref = str(e.payload.get("source_ref") or e.payload.get("msg_id"))
            waiting.setdefault(iid or "", []).append((ref, e.at))
        elif e.action == "TRIAGE" and e.incident_id in waiting:
            for ref, at in waiting.pop(e.incident_id):
                seconds[ref] = round((e.at - at).total_seconds(), 6)
    return seconds, sorted(ref for rest in waiting.values() for ref, _ in rest)


def measure(scenario_id: str, provider: str = "none") -> dict[str, Any]:
    """Nạp từng tin của kịch bản bằng giờ máy. Bộ đệm mô hình để ở thư mục tạm: số đo là của lượt gọi thật."""
    base = get_settings()
    scenario = load_scenario(base.data_dir, scenario_id)
    with tempfile.TemporaryDirectory() as tmp:
        settings = settings_for(base, scenario).model_copy(
            update={
                "llm_provider": LlmProvider(provider),
                "cloud_llm_synthetic_only": True,
                "llm_cache_path": Path(tmp) / "llm_cache.json",
                **EPHEMERAL_STATE,
            }
        )
        center = CommandCenter(settings, use_configured_client=provider != "none")
        for m in scenario.messages:
            center.ingest(m.text, m.channel, sender_kind=m.sender_kind, source_ref=m.msg_id)
    seconds, unranked = time_to_triage(center.ledger, center.store.msg_to_incident)
    sources: dict[str, int] = {}
    for req in center._requests.values():
        sources[req.source.value] = sources.get(req.source.value, 0) + 1
    xs = sorted(seconds.values())
    return {
        "scenario": scenario_id,
        "requested_provider": provider,
        "by_source": sources,
        "n": len(xs),
        "median_s": round(percentile(xs, 0.5), 6) if xs else None,
        "p90_s": round(percentile(xs, 0.9), 6) if xs else None,
        "unranked_msg_ids": unranked,
        "machine": machine_info(),
        "seconds": seconds,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description="Đo thời gian từ lúc nhận tin tới khi có mức (F24)")
    ap.add_argument("--scenario", default=get_settings().scenario)
    ap.add_argument("--provider", choices=[p.value for p in LlmProvider], default="none")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    result = measure(args.scenario, args.provider)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps({k: v for k, v in result.items() if k != "seconds"}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
