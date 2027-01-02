"""Đo tốc độ và bộ nhớ của mô hình đọc ảnh trên máy này (F21 T003, research.md R-01).

Mỗi ảnh gọi mô hình đúng MỘT lần, không thử lại, không bộ đệm, không giới hạn 60 giây: để biết tỷ lệ trả đúng lược đồ ngay lần đầu và
thời gian thật. Lần gọi đầu tính riêng vì còn phải nạp mô hình. ``--with-text`` xen một lượt gọi mô hình văn bản trước mỗi ảnh: máy
thiếu bộ nhớ thì Ollama phải đẩy mô hình này ra để nạp mô hình kia, và thời gian tăng vọt.

Chạy ở gốc repo trên đúng máy sẽ dùng ở buổi trình bày, khi không có việc nặng nào khác:
  backend/.venv/Scripts/python.exe eval/image_timing.py --labels data/media/dev/labels.jsonl --model gemma4:e4b [--with-text qwen3:1.7b]
"""

from __future__ import annotations

import argparse
import ctypes
import json
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path
from statistics import median
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parents[1]
for _p in (str(ROOT), str(ROOT / "backend" / "src")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cuunan.config import get_settings  # noqa: E402
from cuunan.extraction.vision import OllamaVisionClient, VisionError  # noqa: E402

from eval.run_summary import machine_info  # noqa: E402


def gpu_mb() -> int | None:
    cmd = ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=True)
        return int(done.stdout.split()[0])
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        return None


def ram_used_mb() -> int | None:
    """Bộ nhớ hệ điều hành đã hứa cấp cho mọi tiến trình (Windows: commit charge), không tính bộ đệm tệp."""
    if platform.system() != "Windows":
        return None
    status = (ctypes.c_ulonglong * 8)()
    ctypes.cast(status, ctypes.POINTER(ctypes.c_ulong))[0] = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return None
    return (status[3] - status[4]) // 2**20  # total_page - avail_page


def wait_for_free_gpu(url: str, limit_s: float = 60) -> None:
    """Chờ card đồ họa trả hết bộ nhớ của mô hình vừa gỡ. Nạp sớm hơn thì Ollama tưởng card đầy và để phần đọc ảnh chạy bằng CPU,
    chậm khoảng bốn lần (nhật ký Ollama: "disabling multimodal projector offload")."""
    end, last = time.monotonic() + limit_s, None
    while time.monotonic() < end:
        now = None if httpx.get(f"{url}/api/ps", timeout=5).json()["models"] else gpu_mb() or 0
        if now is not None and last is not None and abs(now - last) < 20:
            return
        last = now
        time.sleep(5)


class Peak(threading.Thread):
    """Đỉnh bộ nhớ card đồ họa và RAM của cả máy, lấy mẫu mỗi nửa giây.

    Không dùng ``size`` của ``/api/ps``: với Gemma 4 trên Ollama 0.40 nó báo 0,4 GB cho mô hình chiếm hơn 3 GB."""

    def __init__(self) -> None:
        super().__init__(daemon=True)
        self.stop, self.gpu, self.ram = threading.Event(), 0, 0

    def run(self) -> None:
        while not self.stop.wait(0.5):
            self.gpu, self.ram = max(self.gpu, gpu_mb() or 0), max(self.ram, ram_used_mb() or 0)


def measure(labels: Path, model: str, count: int, text_model: str | None) -> dict[str, Any]:
    url = get_settings().vision_endpoint()
    for row in httpx.get(f"{url}/api/ps", timeout=5).json()["models"]:  # bắt đầu từ bộ nhớ trống
        httpx.post(f"{url}/api/generate", json={"model": row["name"], "keep_alive": 0}, timeout=60)
    wait_for_free_gpu(url)
    rows = [json.loads(x) for x in labels.read_text(encoding="utf-8").splitlines() if x.strip()]
    rows = [r for r in rows if r["fields"] is not None and r["duplicate_of"] is None]
    rows = rows[:: max(1, len(rows) // count)][:count]  # trải đều các mực nước
    client, gpu, ram, peak = OllamaVisionClient(url, model, timeout_s=600), gpu_mb(), ram_used_mb(), Peak()
    peak.start()
    seconds, text_seconds, bad = [], [], []
    for row in rows:
        if text_model:
            began = time.perf_counter()
            body = {"model": text_model, "prompt": "Nước lên tới nóc nhà, tóm tắt một câu.", "stream": False}
            httpx.post(f"{url}/api/generate", json=body, timeout=600).raise_for_status()
            text_seconds.append(round(time.perf_counter() - began, 1))
        began = time.perf_counter()
        try:
            client.describe((labels.parent / row["file"]).read_bytes(), "image/jpeg")
        except VisionError as exc:
            bad.append({"file": row["file"], "reason": str(exc)})
        seconds.append(round(time.perf_counter() - began, 1))
    peak.stop.set()
    peak.join(3)
    return {
        "model": model,
        "with_text": text_model,
        "images": len(rows),
        "first_s": seconds[0],
        "median_s": median(seconds[1:]),
        "max_s": max(seconds[1:]),
        "over_60s": sum(s > 60 for s in seconds),
        "valid_first_time": len(rows) - len(bad),
        "bad": bad,
        "text_median_s": median(text_seconds) if text_seconds else None,
        "gpu_peak_mb": peak.gpu,
        "gpu_added_mb": peak.gpu - gpu if gpu is not None else None,
        "ram_peak_mb": peak.ram,
        "ram_added_mb": peak.ram - ram if ram is not None else None,
        "seconds": seconds,
        "machine": machine_info(),
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--labels", type=Path, required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--count", type=int, default=10)
    ap.add_argument("--with-text", default=None, help="mô hình văn bản gọi xen kẽ")
    args = ap.parse_args()
    print(
        json.dumps(measure(args.labels, args.model, args.count, args.with_text), ensure_ascii=False, indent=1)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
