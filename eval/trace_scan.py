"""Quét dữ liệu cá nhân trong vết đã gửi đi khi phát lại một kịch bản phát triển (F25 T016, tiêu chí SC-002).

    CUUNAN_LLM_CACHE_PATH=<tệp tạm> backend/.venv/Scripts/python.exe eval/trace_scan.py --provider ollama

Truy vết bật ở OFFLINE, gửi OTLP tới một bộ nhận chạy trong chính lệnh này trên 127.0.0.1. Vết được giải mã từ đúng những byte
bộ gửi đã đẩy ra, rồi mọi tên đoạn, thuộc tính, sự kiện và tài nguyên được quét bằng ``backend/tests/obs_scan.py``.

Chỉ in số đếm và tên thuộc tính khớp, không in giá trị. Mã thoát: 0 khi không có dãy nào khớp, 1 khi có, 2 khi không đo được
(kịch bản giữ riêng, thiếu đoạn vết, hay ``--provider`` khác ``none`` mà không tin nào được mô hình đọc trực tiếp).
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from collections.abc import Iterator
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for entry in (str(ROOT / "backend"), str(ROOT / "backend" / "src")):
    if entry not in sys.path:
        sys.path.insert(0, entry)

from cuunan.config import EPHEMERAL_STATE, LlmProvider, OperatingMode, Settings, get_settings  # noqa: E402
from cuunan.obs.usage import counting  # noqa: E402
from cuunan.replay.cli import _commit  # noqa: E402
from cuunan.replay.frozen import is_held_out  # noqa: E402
from cuunan.replay.image_report import temporary_media  # noqa: E402
from cuunan.replay.runner import ReplayRunner  # noqa: E402
from cuunan.replay.scenario import load_scenario, settings_for  # noqa: E402
from cuunan.service.center import CommandCenter  # noqa: E402
from tests.obs_scan import scan_spans  # noqa: E402


def _value(v: Any) -> Any:
    kind = v.WhichOneof("value")
    if kind == "array_value":
        return [_value(x) for x in v.array_value.values]
    return getattr(v, kind) if kind else None


def _attrs(pairs: Any) -> dict[str, Any]:
    return {p.key: _value(p.value) for p in pairs}


def decode(body: bytes) -> Iterator[SimpleNamespace]:
    """Các đoạn vết trong một lần gửi OTLP, đúng hình mà ``scan_spans`` đọc."""
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

    for group in ExportTraceServiceRequest.FromString(body).resource_spans:
        resource = SimpleNamespace(attributes=_attrs(group.resource.attributes))
        for scope in group.scope_spans:
            for s in scope.spans:
                events = [SimpleNamespace(name=e.name, attributes=_attrs(e.attributes)) for e in s.events]
                yield SimpleNamespace(
                    name=s.name, attributes=_attrs(s.attributes), events=events, resource=resource
                )


class Receiver:
    """Bộ nhận OTLP qua HTTP trên 127.0.0.1, giữ các đoạn vết trong bộ nhớ."""

    def __init__(self) -> None:
        bodies: list[bytes] = []
        self.bodies = bodies

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                bodies.append(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
                self.send_response(200)
                self.end_headers()

            def log_message(self, format: str, *args: Any) -> None: ...

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_address[1]}/v1/traces"

    def __enter__(self) -> Receiver:
        Thread(target=self._server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_: object) -> None:
        self._server.shutdown()
        self._server.server_close()

    def spans(self) -> list[SimpleNamespace]:
        return [s for body in self.bodies for s in decode(body)]


def measure(base: Settings, scenario_id: str, provider: str, limit: int | None = None) -> dict[str, Any]:
    scenario = load_scenario(base.data_dir, scenario_id)
    with Receiver() as receiver, tempfile.TemporaryDirectory(prefix="quet-vet-") as tmp:
        settings = settings_for(base, scenario).model_copy(
            update={
                **EPHEMERAL_STATE,
                "mode": OperatingMode.OFFLINE,
                "state_dir": Path(tmp),
                "llm_cache_path": Path(tmp) / "llm-cache.json",  # rỗng: không tin nào lấy từ bộ đệm cũ
                "llm_provider": LlmProvider(provider),
                "trace_enabled": True,
                "trace_endpoint": receiver.url,
            }
        )
        center = CommandCenter(temporary_media(settings, scenario))
        try:
            with counting() as usage:
                status = ReplayRunner(center).run_sync(scenario, limit)
        finally:
            center.tracing.shutdown()
        trace = center.tracing.health()
        spans = receiver.spans()
    hits, table = scan_spans(spans), usage.table(None)
    return {
        "scenario": scenario_id,
        "provider": provider,
        "messages": status.sent,
        "replay_errors": status.errors,
        "read_by_model": table["messages"] - table["messages_cached"] - table["messages_rules_only"],
        "llm_usage": table,
        "tracing": trace,
        "spans": len(spans),
        "attributes": sum(len(s.attributes) for s in spans),
        "by_name": dict(Counter(s.name for s in spans).most_common()),
        "genai_attributes": sorted({k for s in spans for k in s.attributes if k.startswith("gen_ai.")}),
        "matches": len(hits),
        "matched_keys": dict(Counter(f"{name} / {key}" for name, key, _, _ in hits)),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Quét dữ liệu cá nhân trong vết của một lượt phát lại")
    ap.add_argument("--scenario", default="S1-dong-dak-lak-2025-11")
    ap.add_argument("--provider", choices=["none", "ollama"], default="none")
    ap.add_argument("--limit", type=int, default=None)
    args = ap.parse_args(argv)
    base = get_settings()
    if is_held_out(base.data_dir, args.scenario):
        print(f"{args.scenario} thuộc tập giữ riêng, không phát lại ở đây.", file=sys.stderr)
        return 2
    report = {
        "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "git_commit": _commit(ROOT),
        "model": base.ollama_model if args.provider == "ollama" else None,
        **measure(base, args.scenario, args.provider, args.limit),
    }
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    print(json.dumps(report, ensure_ascii=False, indent=1, default=str))
    unread = args.provider != "none" and not report["read_by_model"]
    if unread or report["replay_errors"] or not report["spans"]:
        print("Không đo được: thiếu vết, có lỗi phát lại, hoặc mô hình không đọc tin nào.", file=sys.stderr)
        return 2
    return 1 if report["matches"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
