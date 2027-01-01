#!/usr/bin/env python3
"""Kiểm máy rồi bật máy chủ bằng đúng cấu hình Chung kết, chạy thẳng trên laptop, không qua Docker.

    cd backend
    uv run --no-sync python -X utf8 ../tools/chung_ket.py           # kiểm, in cấu hình, rồi chạy ở cổng 8000
    uv run --no-sync python -X utf8 ../tools/chung_ket.py --kiem    # chỉ kiểm; mã thoát 1 khi còn mục chưa đạt

Chế độ, mô hình, người đọc thứ hai và bộ tìm đường lấy từ ``infra/offline/demo.env``, cùng tệp với gói Docker, nên hai cách chạy không lệch
nhau. Biến đang đặt sẵn trong cửa sổ lệnh bị ghi đè: quên bật người đọc thứ hai, hay còn sót một biến của lần thử trước, thì máy
chủ vẫn lên bình thường và không ai thấy. Lệnh không mở, không in tệp ``.env`` nào khác.

Khi chạy thật, chỉ cổng đang bận mới làm lệnh dừng. Các mục khác chỉ cảnh báo: sáng thi, máy chủ lên được vẫn hơn là không.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO_ENV = ROOT / "infra" / "offline" / "demo.env"
# Bộ nhớ đệm và địa chỉ Ollama trong demo.env là của vùng chứa Docker, không dùng khi chạy thẳng
FROM_DEMO = ("CUUNAN_MODE", "CUUNAN_LLM_PROVIDER", "CUUNAN_SECOND_READER", "CUUNAN_ROUTER")
# Ba biến kho đi cùng nhau: thiếu một biến là máy chủ từ chối khởi động (docker-compose.yml đặt cùng giá trị)
DURABLE = {
    "CUUNAN_STORE_BACKEND": "sqlite",
    "CUUNAN_CHECKPOINT_BACKEND": "sqlite",
    "CUUNAN_PERSIST_LEDGER": "true",
}
PORT = 8000
NEED_FREE_GB = 5
MAPS = (
    "web/public/tiles/vn-dak-lak.pmtiles",
    "web/public/basemaps-assets/fonts/Noto Sans Regular/0-255.pbf",
)
Check = tuple[bool, str]


def final_env(demo_env: Path = DEMO_ENV) -> dict[str, str]:
    lines = [ln.strip() for ln in demo_env.read_text(encoding="utf-8").splitlines()]
    pairs = dict(ln.split("=", 1) for ln in lines if ln and not ln.startswith("#"))
    missing = [k for k in FROM_DEMO if k not in pairs]
    if missing:
        raise SystemExit(f"{demo_env.name} thiếu {', '.join(missing)}")
    return {k: pairs[k] for k in FROM_DEMO} | DURABLE


def port_free(port: int = PORT) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


def check_disks() -> list[Check]:
    """Ổ chứa repo và ổ tạm: đầy ổ thì nút làm mới dữ liệu demo bị từ chối (gặp thật ngày 25/12)."""
    drives = {Path(p).resolve().anchor for p in (ROOT, tempfile.gettempdir())}
    out = []
    for d in sorted(drives):
        free = shutil.disk_usage(d).free / 1e9
        out.append((free >= NEED_FREE_GB, f"Ổ {d} còn {free:.1f} GB (cần {NEED_FREE_GB} GB)"))
    return out


def check_files(root: Path = ROOT) -> list[Check]:
    out = [(all((root / m).is_file() for m in MAPS), "Nền và nhãn bản đồ có sẵn trên máy")]
    out.append(((root / "web/.next/BUILD_ID").is_file(), "Web đã dựng (pnpm build)"))
    return out


def check_roads(env: dict[str, str], folder: Path = ROOT / "data/reference/road_graph") -> list[Check]:
    """Bật tìm đường mà một tệp mạng đường cụt hay trống thì cả vùng của tệp đó âm thầm về ước lượng."""
    if env["CUUNAN_ROUTER"] != "local":
        return []
    from cuunan.geo.road_router import LocalRoadRouter

    router = LocalRoadRouter(folder)
    missing = router.missing()
    return [(missing is None, f"Mạng đường: {missing or f'đọc được cả {len(router.regions)} tệp'}")]


def check_commit() -> Check:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=ROOT, capture_output=True, encoding="utf-8", check=True, timeout=30
        ).stdout.strip()

    try:
        head, dirty = git("rev-parse", "--short", "HEAD"), git("status", "--porcelain")
    except (OSError, subprocess.SubprocessError):
        return False, "Không đọc được commit bằng git"
    return not dirty, f"Commit {head}, " + ("mã sạch" if not dirty else "CÓ thay đổi chưa commit")


def describe(env: dict[str, str]) -> list[str]:
    reader = env["CUUNAN_SECOND_READER"].lower() == "true"
    return [
        f"Chế độ {env['CUUNAN_MODE']}; mô hình ngôn ngữ: {env['CUUNAN_LLM_PROVIDER']}",
        "Người đọc thứ hai: "
        + ("BẬT (bộ phân loại thống kê, chỉ chuyển tin P3 sang người trực)" if reader else "tắt"),
        "Đường đi của xe: "
        + (
            "tìm trên mạng đường, tránh vùng ngập"
            if env["CUUNAN_ROUTER"] == "local"
            else "chưa tránh vùng ngập"
        ),
        "Dữ liệu ghi xuống đĩa, tắt máy vẫn còn",
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kiem", action="store_true", help="chỉ kiểm máy, không bật máy chủ")
    args = ap.parse_args(argv)

    env = final_env()
    free = port_free()
    checks = [
        (free, f"Cổng {PORT} " + ("còn trống" if free else "ĐANG BẬN: đóng máy chủ cũ rồi chạy lại")),
        *check_disks(),
        *check_files(),
        *check_roads(env),
        check_commit(),
    ]
    print("Cấu hình Chung kết")
    for line in describe(env):
        print(f"  {line}")
    print("Kiểm máy")
    for ok, text in checks:
        print(f"  {'[đạt]' if ok else '[CHƯA]'} {text}")
    if args.kiem:
        return 0 if all(ok for ok, _ in checks) else 1
    if not free:
        return 1

    os.environ.update(env)
    from cuunan.api.main import run  # nạp sau khi đặt biến: cấu hình đọc một lần lúc nạp

    print(f"Đang bật http://127.0.0.1:{PORT}. Dừng bằng Ctrl+C.", flush=True)
    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
