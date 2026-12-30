"""F25 T003, T016, T028: đo truy vết trên máy này với bộ nhận OTLP loopback.

Bộ nhận ở đây KHÔNG phải Langfuse hay Jaeger: nó chỉ nhận OTLP/HTTP thật trên 127.0.0.1, giải mã protobuf và giữ
trong bộ nhớ để quét. Mô hình cũng là giả lập, trừ khi truyền ``--ollama-url`` trỏ tới Ollama thật trên máy này.
Mọi kết quả in ra có ``mo_hinh`` và ``bo_nhan`` để không lẫn số giả lập với số thật.

Chạy trong ``backend/``:

    uv run python -m tests.obs_loopback scan                 # T016: phát S1, quét toàn bộ vết nhận được
    uv run python -m tests.obs_loopback api                  # T003, T028: API riêng ở cổng 8104, đo RAM, CPU, độ trễ
    uv run python -m tests.obs_loopback xem                  # T028: diễn tập có người, trang xem ở cổng 8114
    uv run --with playwright python -m tests.obs_loopback video --out <thư mục>   # T028: video dự phòng có nhãn
    uv run python -m tests.obs_loopback scan --ollama-url http://127.0.0.1:11434 --model qwen3:1.7b
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import gzip
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from datetime import UTC, datetime, timedelta
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from urllib.parse import quote, urlsplit

import httpx

from tests.obs_scan import find_private, scan_spans

S1 = "S1-dong-dak-lak-2025-11"
API_PORT = 8104
VIEWER_PORT = 8114
ROOT_SPAN = "Tiếp nhận tin"
STEPS = ["Trích xuất", "Gộp", "Xếp mức", "Phản hồi"]
MODEL_SPAN = "Gọi mô hình"
PHONE = "0900000123"  # số tổng hợp của AC-F25-04
FIELD_TEXT = (
    "nha e o thon 3 xa hoa thinh huyen tay hoa phu yen, nuoc ngap toi mai, 3 nguoi ko ra dc, sdt " + PHONE
)
FAKE_MODEL = "gia-lap:khong-phai-mo-hinh"


@contextmanager
def _serve(handler: type[BaseHTTPRequestHandler], port: int = 0) -> Iterator[str]:
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def handle(self) -> None:
        with suppress(ConnectionError):  # API hay trình duyệt đóng kết nối giữ sẵn khi lượt đo kết thúc
            super().handle()

    def body(self) -> bytes:
        return self.rfile.read(int(self.headers.get("Content-Length", "0")))

    def reply(self, data: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: object) -> None:
        return


def _value(any_value: Any) -> Any:
    kind = any_value.WhichOneof("value")
    if kind == "array_value":
        return [_value(v) for v in any_value.array_value.values]
    return getattr(any_value, kind) if kind else None


def _attrs(pairs: Any) -> dict[str, Any]:
    return {p.key: _value(p.value) for p in pairs}


class Receiver:
    """Đoạn đã giải mã từ các gói OTLP, có hình dạng ``scan_spans`` cần, kèm byte gốc và lúc nhận."""

    def __init__(self) -> None:
        self.spans: list[Any] = []
        self.payloads: list[bytes] = []
        self._changed = threading.Condition()

    def add(self, payload: bytes) -> None:
        from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

        request = ExportTraceServiceRequest.FromString(payload)
        now = time.perf_counter()
        decoded = [
            SimpleNamespace(
                name=s.name,
                trace_id=s.trace_id.hex(),
                span_id=s.span_id.hex(),
                parent_id=s.parent_span_id.hex(),
                start=s.start_time_unix_nano,
                end=s.end_time_unix_nano,
                attributes=_attrs(s.attributes),
                events=[SimpleNamespace(name=e.name, attributes=_attrs(e.attributes)) for e in s.events],
                resource=SimpleNamespace(attributes=_attrs(rs.resource.attributes)),
                status_message=s.status.message,
                received=now,
            )
            for rs in request.resource_spans
            for ss in rs.scope_spans
            for s in ss.spans
        ]
        with self._changed:
            self.payloads.append(payload)
            self.spans.extend(decoded)
            self._changed.notify_all()

    def wait_roots(self, count: int, timeout: float) -> list[Any]:
        def roots() -> list[Any]:
            return [s for s in self.spans if s.name == ROOT_SPAN]

        with self._changed:
            self._changed.wait_for(lambda: len(roots()) >= count, timeout)
            return roots()


NOTICE = "Trình xem dự phòng · bộ nhận loopback, không phải Langfuse · dữ liệu tổng hợp"


def page(sink: Receiver, notice: str = NOTICE) -> str:
    """Trang xem vết tối giản, mới nhất ở trên; dùng khi máy không có Langfuse hay Jaeger (T028)."""
    traces: dict[str, list[Any]] = {}
    for span in list(sink.spans):
        traces.setdefault(span.trace_id, []).append(span)
    blocks = []
    for trace_id, spans in sorted(traces.items(), key=lambda t: -min(s.start for s in t[1])):
        spans.sort(key=lambda s: (s.start, -s.end))  # cùng tích tắc thì đoạn cha (dài hơn) đứng trước
        first, last = spans[0].start, max(s.end for s in spans)
        parents = {s.span_id: s.parent_id for s in spans}
        rows = []
        for s in spans:
            depth, up = 0, s.parent_id
            while up in parents and depth < 8:  # vết hỏng có thể trỏ vòng
                depth, up = depth + 1, parents[up]
            left = 100 * (s.start - first) / max(last - first, 1)
            width = max(100 * (s.end - s.start) / max(last - first, 1), 0.5)
            attrs = " · ".join(f"{k}={v}" for k, v in s.attributes.items())
            rows.append(
                f'<tr><td style="padding-left:{12 + depth * 22}px">{escape(s.name)}</td>'
                f"<td>{(s.end - s.start) / 1e6:.1f} ms</td>"
                f'<td class="t"><i style="margin-left:{left:.1f}%;width:{min(width, 100 - left):.1f}%"></i></td>'
                f"<td><small>{escape(attrs)}</small></td></tr>"
            )
        msg = next(
            (s.attributes["cuunan.msg_id"] for s in spans if "cuunan.msg_id" in s.attributes), trace_id
        )
        blocks.append(f'<h2>{escape(str(msg))}</h2><table data-trace="{trace_id}">{"".join(rows)}</table>')
    return (
        '<!doctype html><html lang="vi"><meta charset="utf-8"><meta http-equiv="refresh" content="1">'
        "<title>Vết F25</title><style>body{font:15px system-ui;margin:0 24px 24px;color:#1c2733}"
        "header{position:sticky;top:0;background:#8a3b00;color:#fff;margin:0 -24px;padding:10px 24px}"
        "h2{font:600 17px ui-monospace,monospace;margin:22px 0 6px}table{width:100%;border-collapse:collapse}"
        "td{border-top:1px solid #d5dbe1;padding:6px 8px}td:first-child{width:190px}td:nth-child(2){width:80px}"
        ".t{width:30%}.t i{display:block;height:12px;background:#1f6f8b}small{overflow-wrap:anywhere}</style>"
        f"<header>{escape(notice)}</header><p>{len(traces)} vết đã nhận</p>{''.join(blocks)}</html>"
    )


@contextmanager
def receiver(port: int = 0, notice: str = NOTICE) -> Iterator[tuple[Receiver, str]]:
    sink = Receiver()

    class Handler(_Handler):
        def do_GET(self) -> None:
            self.reply(page(sink, notice).encode(), "text/html; charset=utf-8")

        def do_POST(self) -> None:
            body = self.body()
            sink.add(gzip.decompress(body) if self.headers.get("Content-Encoding") == "gzip" else body)
            self.reply(b"", "application/x-protobuf")

    with _serve(Handler, port) as url:
        yield sink, f"{url}/v1/traces"


@contextmanager
def fake_ollama() -> Iterator[tuple[str, list[str]]]:
    """Giả lập giao thức Ollama. Chép nguyên tin vào ``address_text`` để thử trường hợp mô hình nhại lại tin."""
    seen: list[str] = []

    class Handler(_Handler):
        def do_POST(self) -> None:
            body = json.loads(self.body())
            if self.path != "/api/chat":
                self.reply(b"{}", "application/json")
                return
            text = body["messages"][-1]["content"]
            seen.append(text)
            fields = {
                "reporter_is_victim": None,
                "people_count": None,
                "vulnerable": [],
                "hazards": [],
                "water_trend": body["format"]["$defs"]["WaterTrend"]["enum"][-1],
                "says_already_safe": False,
                "address_text": text,
                "confidence": 0.5,
            }
            answer = {
                "message": {"content": json.dumps(fields, ensure_ascii=False)},
                "prompt_eval_count": 100,
                "eval_count": 20,
            }
            self.reply(json.dumps(answer).encode(), "application/json")

    with _serve(Handler) as url:
        yield url, seen


def _require_loopback(url: str) -> None:
    if urlsplit(url).hostname not in {"127.0.0.1", "localhost"}:
        raise SystemExit("chỉ nhận Ollama trên máy này (127.0.0.1)")


@contextmanager
def _model(ollama_url: str | None, model: str) -> Iterator[tuple[str, str, str]]:
    if ollama_url:
        _require_loopback(ollama_url)
        httpx.get(f"{ollama_url}/api/version", timeout=5).raise_for_status()
        yield ollama_url, model, f"Ollama {model} (thật)"
        return
    with fake_ollama() as (url, _):
        yield url, FAKE_MODEL, "giả lập, không phải mô hình thật"


def leaks(sink: Receiver, texts: list[str]) -> dict[str, int]:
    """Đếm rò rỉ trên thuộc tính đã giải mã, thông điệp trạng thái và cả byte gốc của gói OTLP."""
    raw = b"\n".join(sink.payloads)
    return {
        "day_khop_mau": len(scan_spans(sink.spans)),
        "thong_diep_trang_thai_khop_mau": sum(bool(find_private(s.status_message)) for s in sink.spans),
        "so_dien_thoai_trong_byte": raw.count(PHONE.encode()) + raw.count(PHONE[1:].encode()),
        # Hai mươi ký tự đầu của mỗi tin: vết không được mang chữ của người dân.
        "doan_tin_trong_byte": sum(t[:20].encode() in raw for t in texts if len(t) >= 20),
    }


def coverage(sink: Receiver) -> dict[str, Any]:
    traces: dict[str, list[Any]] = {}
    for span in sink.spans:
        traces.setdefault(span.trace_id, []).append(span)
    full = sum(
        [s.name for s in sorted(spans, key=lambda s: s.start) if s.name in STEPS] == STEPS
        and sum(s.name == ROOT_SPAN for s in spans) == 1
        for spans in traces.values()
    )
    return {
        "vet": len(traces),
        "vet_du_goc_va_bon_doan": full,
        # Vết không có gốc "Tiếp nhận tin": luồng duyệt, điều động (F25 T013) là vết riêng theo thiết kế.
        "vet_khac": dict(
            Counter(
                min(spans, key=lambda s: s.start).name
                for spans in traces.values()
                if all(s.name != ROOT_SPAN for s in spans)
            )
        ),
        "doan": len(sink.spans),
        "thuoc_tinh": sum(len(s.attributes) for s in sink.spans),
        "goi_otlp": len(sink.payloads),
    }


def run_scan(ollama_url: str | None = None, model: str = "qwen3:1.7b", limit: int | None = None) -> dict:
    """T016: phát S1 với bộ đệm rỗng rồi thêm tin AC-F25-04, xuất qua OTLP thật, quét mọi thứ nhận được."""
    from cuunan.config import REPO_ROOT, LlmProvider, OperatingMode, Settings
    from cuunan.domain.enums import Channel
    from cuunan.replay import ReplayRunner, load_scenario
    from cuunan.service import CommandCenter

    with (
        tempfile.TemporaryDirectory(prefix="kairos-f25-", ignore_cleanup_errors=True) as tmp,
        receiver() as (sink, endpoint),
        _model(ollama_url, model) as (url, name, label),
    ):
        settings = Settings(
            _env_file=None,  # pyright: ignore[reportCallIssue]
            mode=OperatingMode.OFFLINE,
            data_dir=REPO_ROOT / "data",
            state_dir=Path(tmp),
            llm_cache_path=Path(tmp) / "llm_cache.json",
            llm_provider=LlmProvider.OLLAMA,
            ollama_url=url,
            ollama_model=name,
            trace_enabled=True,
            trace_endpoint=endpoint,
        )
        scenario = load_scenario(settings.data_dir, S1)
        sent = scenario.messages[:limit]
        center = CommandCenter(settings)
        started = time.perf_counter()
        status = ReplayRunner(center).run_sync(scenario, limit)
        center.ingest(FIELD_TEXT, Channel.WEB)
        elapsed = time.perf_counter() - started
        center.tracing.shutdown()
        calls = [s for s in sink.spans if s.name == MODEL_SPAN]
        return {
            "mo_hinh": label,
            "bo_nhan": "OTLP loopback trong tiến trình đo, không phải Langfuse hay Jaeger",
            "tin": len(sent) + 1,
            "loi_phat_lai": len(status.errors),
            "nhat_ky_hop_le": bool(center.ledger.verify()),
            "giay": round(elapsed, 2),
            **coverage(sink),
            "goi_mo_hinh": len(calls),
            "goi_mo_hinh_co_token": sum("gen_ai.usage.input_tokens" in s.attributes for s in calls),
            "goi_mo_hinh_loi": dict(
                Counter(s.attributes["error.type"] for s in calls if "error.type" in s.attributes)
            ),
            "trang_thai_chi_phi": dict(Counter(s.attributes.get("cuunan.cost_status") for s in calls)),
            "ro_ri": leaks(sink, [m.text for m in sent] + [FIELD_TEXT]),
            "truy_vet": center.tracing.health(),
        }


class _Memory(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
        (n, ctypes.c_ulonglong) for n in ("total", "free", "tp", "fp", "tv", "fv", "fe")
    ]


class _Counters(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [
        (n, ctypes.c_size_t) for n in ("peak_ws", "ws", "a", "b", "c", "d", "pagefile", "peak_pagefile")
    ]


def machine_memory_mib() -> tuple[int, int]:
    """(tổng, còn trống) của cả máy, MiB. Chỉ Windows."""
    m = _Memory()
    m.length = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.total >> 20, m.free >> 20


def process_usage(pid: int) -> tuple[int, float]:
    """(RAM đỉnh MiB, giây CPU đã dùng) của một tiến trình. Chỉ Windows."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p
    handle = ctypes.c_void_p(k32.OpenProcess(0x0410, False, pid))
    try:
        counters = _Counters()
        counters.cb = ctypes.sizeof(counters)
        ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        times = [ctypes.c_ulonglong() for _ in range(4)]
        k32.GetProcessTimes(handle, *(ctypes.byref(t) for t in times))
        return counters.peak_ws >> 20, (times[2].value + times[3].value) / 1e7
    finally:
        k32.CloseHandle(handle)


def _env(tmp: str, ollama_url: str, model: str, endpoint: str) -> dict[str, str]:
    return {
        "PYTHONIOENCODING": "utf-8",
        "CUUNAN_MODE": "OFFLINE",
        "CUUNAN_API_PORT": str(API_PORT),
        "CUUNAN_STATE_DIR": tmp,
        "CUUNAN_MEDIA_DIR": str(Path(tmp) / "media"),
        "CUUNAN_LLM_CACHE_PATH": str(Path(tmp) / "llm_cache.json"),
        "CUUNAN_LLM_PROVIDER": "ollama",
        "CUUNAN_OLLAMA_URL": ollama_url,
        "CUUNAN_OLLAMA_MODEL": model,
        "CUUNAN_TRACE_ENABLED": "true",
        "CUUNAN_TRACE_ENDPOINT": endpoint,
    }


@contextmanager
def _api(env: dict[str, str], cwd: Path) -> Iterator[tuple[str, int]]:
    base = f"http://127.0.0.1:{API_PORT}"
    code = "import os; print(os.getpid(), flush=True); from cuunan.api.main import run; run()"
    clean = {k: v for k, v in os.environ.items() if not k.startswith(("CUUNAN_", "OTEL_"))}
    # cwd là thư mục tạm nên không đọc phải backend/.env của máy.
    with (cwd / "api.log").open("wb") as log:
        proc = subprocess.Popen(
            [sys.executable, "-c", code], cwd=cwd, env=clean | env, stdout=subprocess.PIPE, stderr=log
        )
        try:
            assert proc.stdout is not None
            pid = int(proc.stdout.readline())
            threading.Thread(target=proc.stdout.read, daemon=True).start()
            for _ in range(120):
                if proc.poll() is not None:
                    raise SystemExit(
                        f"API dừng sớm: {(cwd / 'api.log').read_text('utf-8', 'replace')[-800:]}"
                    )
                try:
                    httpx.get(f"{base}/health", timeout=2).raise_for_status()
                    break
                except httpx.HTTPError:
                    time.sleep(0.25)
            else:
                raise SystemExit("API không sẵn sàng")
            yield base, pid
        finally:
            proc.terminate()
            proc.wait(10)


# Mã hex ngẫu nhiên do OpenTelemetry sinh: có thể chứa chín chữ số liền nhau mà không phải dữ liệu cá nhân.
_OTEL_IDS = {"id", "traceId", "parentObservationId"}


def _langfuse_attrs(row: dict[str, Any]) -> dict[str, Any]:
    """Trải phẳng một hàng của Langfuse, giữ nguyên kiểu số như khi quét vết ở bộ nhận loopback."""
    flat: dict[str, Any] = {}
    for key, value in row.items():
        if key in _OTEL_IDS:
            continue
        if isinstance(value, dict):
            flat |= {
                f"{key}.{k}": v if not isinstance(v, dict | list) else json.dumps(v) for k, v in value.items()
            }
        else:
            flat[key] = value
    return flat


class _Polled:
    """Dịch vụ truy vết thật trên máy này, đọc lại bằng cách hỏi API của nó."""

    spans: list[Any]
    payloads: list[bytes]

    def fetch(self) -> None:
        raise NotImplementedError

    def wait_roots(self, count: int, timeout: float) -> list[Any]:
        deadline = time.perf_counter() + timeout
        while True:
            self.fetch()
            roots = [s for s in self.spans if s.name == ROOT_SPAN]
            if len(roots) >= count or time.perf_counter() > deadline:
                return roots
            time.sleep(0.25)


class Jaeger(_Polled):
    """Jaeger v2 chạy gộp: nhận OTLP ở cổng 4318, đọc lại qua ``/api/v3/traces`` (OTLP JSON) ở cổng 16686."""

    endpoint = "http://127.0.0.1:4318/v1/traces"
    query = "http://127.0.0.1:16686/api/v3/traces"

    def __init__(self) -> None:
        self.spans, self.payloads = [], []
        self.since = datetime.now(UTC)

    def fetch(self) -> None:
        from google.protobuf import json_format
        from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import ExportTraceServiceRequest

        params: dict[str, Any] = {
            "query.service_name": "cuunan",
            "query.search_depth": 1500,
            "query.start_time_min": self.since.isoformat(),
            "query.start_time_max": (datetime.now(UTC) + timedelta(minutes=1)).isoformat(),
        }
        answer = httpx.get(self.query, params=params, timeout=30)
        if answer.status_code == 404:  # Jaeger trả 404 khi chưa có vết nào
            return
        answer.raise_for_status()
        # Mã vết ở dạng hex được json_format đọc như base64: giá trị khác đi nhưng vẫn phân biệt được từng vết.
        request = json_format.ParseDict(
            answer.json()["result"], ExportTraceServiceRequest(), ignore_unknown_fields=True
        )
        fresh = Receiver()
        fresh.add(request.SerializeToString())
        for (
            span
        ) in fresh.spans:  # chữ Jaeger tự thêm cho đoạn dài 0 ns, có mốc nano giây; không do bàn trực gửi
            span.attributes.pop("@jaeger@warnings", None)
        self.spans, self.payloads = fresh.spans, fresh.payloads


class Langfuse(_Polled):
    """Đọc lại đoạn từ Langfuse thật trên máy này, cùng hình dạng với ``Receiver`` để quét bằng ``leaks``.

    Khóa lấy từ biến môi trường ``F25_LANGFUSE_KEYS`` dạng ``pk:sk``, không in ra và không ghi vào tệp nào.
    """

    def __init__(self, url: str) -> None:
        _require_loopback(url)
        self.url = url.rstrip("/")
        pk, _, sk = os.environ["F25_LANGFUSE_KEYS"].partition(":")
        self.auth = (pk, sk)
        self.since = datetime.now(UTC).isoformat()
        self.spans: list[Any] = []
        self.payloads: list[bytes] = []

    @property
    def endpoint(self) -> str:
        return f"{self.url}/api/public/otel/v1/traces"

    @property
    def headers(self) -> str:
        token = base64.b64encode(":".join(self.auth).encode()).decode()
        return f"Authorization=Basic {quote(token)}"

    def fetch(self) -> None:
        rows: list[dict[str, Any]] = []
        cursor = None
        while True:
            params: dict[str, Any] = {
                "limit": 1000,
                "fromStartTime": self.since,
                "fields": "core,basic,time,io,metadata,model,usage,prompt,metrics",
            }
            if cursor:
                params["cursor"] = cursor
            answer = httpx.get(
                f"{self.url}/api/public/v2/observations", params=params, auth=self.auth, timeout=30
            )
            answer.raise_for_status()
            page_ = answer.json()
            rows += page_["data"]
            cursor = page_.get("meta", {}).get("cursor")
            if not cursor:
                break
        self.payloads = [json.dumps(rows, ensure_ascii=False).encode()]
        now = time.perf_counter()
        self.spans = [
            SimpleNamespace(
                name=row["name"],
                trace_id=row["traceId"],
                start=datetime.fromisoformat(row["startTime"]).timestamp(),
                attributes=_langfuse_attrs(row),
                events=[],
                resource=None,
                status_message=row.get("statusMessage") or "",
                received=now,
            )
            for row in rows
        ]


@contextmanager
def _sink(langfuse_url: str | None, jaeger: bool) -> Iterator[tuple[Any, str, dict[str, str], str]]:
    if jaeger:
        yield Jaeger(), Jaeger.endpoint, {}, "Jaeger thật tại 127.0.0.1:16686"
        return
    if langfuse_url:
        lf = Langfuse(langfuse_url)
        yield lf, lf.endpoint, {"CUUNAN_TRACE_HEADERS": lf.headers}, f"Langfuse thật tại {langfuse_url}"
        return
    with receiver() as (sink, endpoint):
        yield sink, endpoint, {}, "OTLP loopback trong tiến trình đo, không phải Langfuse hay Jaeger"


def run_api(
    messages: int = 20,
    ollama_url: str | None = None,
    model: str = "qwen3:1.7b",
    langfuse_url: str | None = None,
    jaeger: bool = False,
) -> dict:
    """T003 và phần tự động của T028: gửi từng tin qua API thật, đo tới lúc bộ nhận có vết của tin đó."""
    if sys.platform != "win32":
        raise SystemExit("phép đo RAM, CPU ở đây dùng API Windows")
    with (
        tempfile.TemporaryDirectory(prefix="kairos-f25-", ignore_cleanup_errors=True) as tmp,
        _sink(langfuse_url, jaeger) as (sink, endpoint, headers, where),
        _model(ollama_url, model) as (url, name, label),
    ):
        env = _env(tmp, url, name, endpoint) | headers
        total, free_before = machine_memory_mib()
        lowest = free_before
        posts: list[float] = []
        visible: list[float] = []
        texts = [FIELD_TEXT.replace("thon 3", f"thon {i + 1}") + f" nha so {i + 11}" for i in range(messages)]
        with _api(env, Path(tmp)) as (base, pid), httpx.Client(base_url=base, timeout=120) as http:
            _, cpu_before = process_usage(pid)
            started = time.perf_counter()
            for i, text in enumerate(texts):
                sent = time.perf_counter()
                http.post("/api/messages", json={"text": text}).raise_for_status()
                answered = time.perf_counter()
                roots = sink.wait_roots(i + 1, 15)
                if len(roots) > i:
                    visible.append(max(r.received for r in roots) - answered)
                posts.append(answered - sent)
                lowest = min(lowest, machine_memory_mib()[1])
            wall = time.perf_counter() - started
            peak, cpu_after = process_usage(pid)
            tracing = http.get("/health").json()["tracing"]
        return {
            "may": f"{platform.platform()}, {os.cpu_count()} luồng, {total} MiB RAM",
            "mo_hinh": label,
            "bo_nhan": where,
            "tin": messages,
            "ram_trong_truoc_mib": free_before,
            "ram_trong_thap_nhat_mib": lowest,
            "api_ram_dinh_mib": peak,
            "api_cpu_phan_tram_mot_luong": round(100 * (cpu_after - cpu_before) / wall, 1),
            "post_trung_vi_ms": round(1000 * statistics.median(posts), 1),
            "vet_toi_sau_tra_loi_trung_vi_s": round(statistics.median(visible), 2) if visible else None,
            "vet_toi_sau_tra_loi_lon_nhat_s": round(max(visible), 2) if visible else None,
            "tin_co_vet": len(visible),
            **coverage(sink),
            "ro_ri": leaks(sink, texts),
            "truy_vet": tracing,
        }


@contextmanager
def _viewer(
    tmp: str, prefix: str, ollama_url: str | None, model: str
) -> Iterator[tuple[Receiver, str, str, str, str]]:
    """Mô hình, bộ nhận có trang xem ở VIEWER_PORT và API riêng ở API_PORT."""
    with _model(ollama_url, model) as (url, name, label):
        notice = f"{prefix} · mô hình: {label} · {NOTICE}"
        with (
            receiver(VIEWER_PORT, notice) as (sink, endpoint),
            _api(_env(tmp, url, name, endpoint), Path(tmp)) as (base, _),
        ):
            yield sink, endpoint.removesuffix("/v1/traces"), base, notice, label


def run_view(ollama_url: str | None = None, model: str = "qwen3:1.7b") -> dict:
    """T028 có người thử: giữ API và trang xem chạy tới khi bấm Enter, rồi in kết quả quét vết của lượt đó."""
    with (
        tempfile.TemporaryDirectory(prefix="kairos-f25-", ignore_cleanup_errors=True) as tmp,
        _viewer(tmp, "DIỄN TẬP", ollama_url, model) as (sink, viewer, base, notice, label),
    ):
        sys.stderr.buffer.write(f"API {base}/docs · trang xem vết {viewer} · Enter để dừng\n".encode())
        sys.stderr.flush()
        sys.stdin.readline()
        cover = coverage(sink)
        roots = sum(s.name == ROOT_SPAN for s in sink.spans)
        return {"mo_hinh": label, "bo_nhan": notice, "tin": roots, **cover, "ro_ri": leaks(sink, [])}


def run_video(out: Path, ollama_url: str | None = None, model: str = "qwen3:1.7b") -> dict:
    """T028, bằng chứng dự phòng: quay trình duyệt mở vết của tin vừa gửi. Không thay lượt diễn tập có người."""
    from playwright.sync_api import sync_playwright  # pyright: ignore[reportMissingImports]

    out.mkdir(parents=True, exist_ok=True)
    with (
        tempfile.TemporaryDirectory(prefix="kairos-f25-", ignore_cleanup_errors=True) as tmp,
        _viewer(tmp, "GHI HÌNH TRƯỚC", ollama_url, model) as (sink, viewer, base, notice, label),
        sync_playwright() as p,
    ):
        browser = p.chromium.launch()
        size = {"width": 1280, "height": 720}
        context = browser.new_context(viewport=size, record_video_dir=tmp, record_video_size=size)
        tab = context.new_page()
        tab.goto(viewer)
        seconds = []
        for i, text in enumerate([FIELD_TEXT, FIELD_TEXT.replace("thon 3", "thon 7")]):
            tab.wait_for_timeout(2500)
            httpx.post(f"{base}/api/messages", json={"text": text}, timeout=120).raise_for_status()
            answered = time.perf_counter()
            tab.locator("table").nth(i).wait_for(timeout=30_000)
            seconds.append(round(time.perf_counter() - answered, 2))
        tab.wait_for_timeout(4000)
        tab.screenshot(path=out / "f25-vet-du-phong.png")
        video = tab.video
        context.close()
        assert video is not None
        video.save_as(out / "f25-vet-du-phong.webm")
        browser.close()
        return {
            "mo_hinh": label,
            "bo_nhan": notice,
            "tin": len(seconds),
            "tu_tra_loi_toi_hien_vet_s": seconds,
            **coverage(sink),
            "ro_ri": leaks(sink, [FIELD_TEXT]),
        }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("che_do", choices=["scan", "api", "video", "xem"])
    ap.add_argument(
        "--ollama-url", default=None, help="Ollama thật trên máy này; bỏ trống thì mô hình giả lập"
    )
    ap.add_argument("--model", default="qwen3:1.7b")
    ap.add_argument("--limit", type=int, default=None, help="số tin (scan: mặc định cả S1; api: 20)")
    ap.add_argument("--langfuse-url", default=None, help="api: gửi tới Langfuse thật trên máy này")
    ap.add_argument("--jaeger", action="store_true", help="api: gửi tới Jaeger đang chạy trên máy này")
    ap.add_argument("--out", type=Path, default=None, help="video: thư mục ghi .webm và .png")
    args = ap.parse_args()
    # Biến môi trường của máy không được đổi cấu hình phép đo.
    for key in [k for k in os.environ if k.startswith(("CUUNAN_", "OTEL_"))]:
        del os.environ[key]
    if args.che_do == "scan":
        result = run_scan(args.ollama_url, args.model, args.limit)
    elif args.che_do == "video":
        if args.out is None:
            ap.error("video cần --out")
        result = run_video(args.out, args.ollama_url, args.model)
    elif args.che_do == "xem":
        result = run_view(args.ollama_url, args.model)
    else:
        result = run_api(args.limit or 20, args.ollama_url, args.model, args.langfuse_url, args.jaeger)
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False, indent=2).encode() + b"\n")
    clean = not any(result["ro_ri"].values())
    return 0 if clean and result["vet_du_goc_va_bon_doan"] == result["tin"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
