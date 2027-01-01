#!/usr/bin/env python3
"""Kiểm máy rồi bật máy chủ bằng đúng cấu hình Chung kết, chạy thẳng trên laptop, không qua Docker.

    cd backend
    uv run --no-sync python -X utf8 ../tools/chung_ket.py           # kiểm, in cấu hình, rồi chạy ở cổng 8000
    uv run --no-sync python -X utf8 ../tools/chung_ket.py --kiem    # chỉ kiểm; mã thoát 1 khi còn mục chưa đạt

Chế độ, mô hình, người đọc thứ hai và bộ tìm đường lấy từ ``infra/offline/demo.env``, cùng tệp với gói Docker, nên hai cách chạy
không lệch nhau. Mọi biến ``CUUNAN_*`` khác còn sót trong cửa sổ lệnh bị bỏ và được nêu tên: sót một ngưỡng của lần thử trước thì máy chủ vẫn
lên bình thường và không ai thấy. Chỉ giữ các biến nói máy chủ nghe ở đâu và ghi vào đâu (``KEPT``). Lệnh không mở, không in tệp
``.env``, chỉ báo khi có.

Khi chạy thật, chỉ cổng đang bận mới làm lệnh dừng. Các mục khác chỉ cảnh báo: sáng thi, máy chủ lên được vẫn hơn là không.
"""

from __future__ import annotations

import argparse
import errno
import http.client
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend" / "src"))  # venv có thể cài trỏ về một cây khác
DEMO_ENV = ROOT / "infra" / "offline" / "demo.env"
# Bộ nhớ đệm và địa chỉ Ollama trong demo.env là của vùng chứa Docker, không dùng khi chạy thẳng
FROM_DEMO = ("CUUNAN_MODE", "CUUNAN_LLM_PROVIDER", "CUUNAN_SECOND_READER", "CUUNAN_ROUTER")
# Ba biến kho đi cùng nhau: thiếu một biến là máy chủ từ chối khởi động (docker-compose.yml đặt cùng giá trị)
DURABLE = {
    "CUUNAN_STORE_BACKEND": "sqlite",
    "CUUNAN_CHECKPOINT_BACKEND": "sqlite",
    "CUUNAN_PERSIST_LEDGER": "true",
}
# Nơi nghe và nơi ghi, không đổi cách xếp mức: runbook mục 7 (đổi ổ khi đầy) và mục 8 (điện thoại qua mạng LAN) đặt các biến này
KEPT = ("CUUNAN_API_HOST", "CUUNAN_API_PORT", "CUUNAN_CORS_ORIGINS", "CUUNAN_STATE_DIR")
WEB_PORT = 3000
BUSY = "ĐANG BẬN: đóng máy chủ cũ rồi chạy lại"
NEED_FREE_GB = 5
# Tệp đi vào bản dựng của web
WEB_SOURCES = ("web/src", "web/public", "web/package.json", "web/pnpm-lock.yaml", "web/next.config.ts")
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


def set_env(env: dict[str, str]) -> list[str]:
    """Đặt đúng cấu hình Chung kết. Trả tên các biến sót lại đã bỏ hay đã ghi đè; giá trị không in."""
    left = [
        k for k in os.environ if k.startswith("CUUNAN_") and k not in KEPT and os.environ[k] != env.get(k)
    ]
    for k in left:
        del os.environ[k]
    os.environ.update(env)
    return sorted(left)


def port_problem(port: int, host: str = "127.0.0.1") -> str | None:
    """Thử chiếm cổng đúng như máy chủ sẽ làm. Chỉ thử nối thì không thấy cổng Windows giữ riêng, cổng đã bị chiếm mà chưa nghe, hay
    máy chủ cũ đang treo; chỉ thử chiếm thì không thấy máy chủ đang nghe ở 0.0.0.0."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if sys.platform != "win32":  # uvicorn cũng đặt: kết nối vừa đóng không tính là bận
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
        except PermissionError:
            return f"bị hệ điều hành giữ riêng (xem: netsh interface ipv4 show excludedportrange protocol=tcp), không mở được ở {host}"
        except OSError as exc:  # ngoài cổng bận còn có địa chỉ không thuộc máy này
            return BUSY if exc.errno == errno.EADDRINUSE else f"không mở được ở {host}: {exc.strerror}"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return None if s.connect_ex(("127.0.0.1", port)) else BUSY


def ask_web(path: str) -> bytes | None:
    """Nội dung web ở cổng 3000 trả cho ``path``; ``None`` khi không trả lời hay không có trang đó."""
    web = http.client.HTTPConnection("127.0.0.1", WEB_PORT, timeout=2)
    try:
        web.request("GET", path)
        said = web.getresponse()
        return said.read() if said.status == http.client.OK else None
    except (OSError, http.client.HTTPException):
        return None
    finally:
        web.close()


def check_web_port(root: Path = ROOT) -> Check:
    """Khởi động lại máy chủ giữa buổi thì web đang chạy ở cổng này: đó là đúng, miễn là nó phục vụ bản vừa dựng. Máy chủ bật từ
    trước lần dựng cuối, hay của một cây khác, không có tệp mang mã của bản này."""
    problem = port_problem(WEB_PORT)
    if problem is None:
        return True, f"Cổng {WEB_PORT} của web còn trống"
    if b'"tiles"' not in (ask_web("/basemap-status") or b""):
        return False, f"Cổng {WEB_PORT} của web {problem}"
    build = root / "web/.next/BUILD_ID"
    ident = build.read_text(encoding="utf-8").strip() if build.is_file() else ""
    if ident and ask_web(f"/_next/static/{ident}/_buildManifest.js") is not None:
        return True, f"Web đang chạy ở cổng {WEB_PORT}, đúng bản vừa dựng"
    return False, f"Web ở cổng {WEB_PORT} là bản khác với bản dựng ở cây này: tắt đi rồi chạy lại pnpm start"


def check_disks() -> list[Check]:
    """Ổ chứa repo và ổ tạm: đầy ổ thì nút làm mới dữ liệu demo bị từ chối (gặp thật ngày 25/12)."""
    drives = {Path(p).resolve().anchor for p in (ROOT, tempfile.gettempdir())}
    out = []
    for d in sorted(drives):
        free = shutil.disk_usage(d).free / 1e9
        said = f"{free:.1f}".replace(".", ",")
        out.append((free >= NEED_FREE_GB, f"Ổ {d} còn {said} GB (cần {NEED_FREE_GB} GB)"))
    return out


def git(*args: str, root: Path = ROOT) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, encoding="utf-8", check=True, timeout=30
    ).stdout.strip()


def check_web(root: Path = ROOT) -> Check:
    """Bản dựng phải mới hơn mọi tệp nguồn của web: dựng rồi mới kéo mã về hay sửa thêm thì sáng thi chạy giao diện cũ."""
    build = root / "web/.next/BUILD_ID"
    if not build.is_file():
        return False, "Web chưa dựng: chạy pnpm build"
    try:
        names = git("ls-files", "-z", "--", *WEB_SOURCES, root=root)
    except (OSError, subprocess.SubprocessError):
        return False, "Không đọc được danh sách tệp web bằng git"
    built = build.stat().st_mtime
    newer = [n for n in names.split("\0") if n and (f := root / n).is_file() and f.stat().st_mtime > built]
    if newer:
        return (
            False,
            f"Web dựng TRƯỚC lần sửa cuối ({len(newer)} tệp mới hơn, ví dụ {newer[0]}): chạy lại pnpm build",
        )
    return True, "Web đã dựng, mới hơn mọi tệp nguồn"


def check_files(root: Path = ROOT) -> list[Check]:
    return [
        (all((root / m).is_file() for m in MAPS), "Nền và nhãn bản đồ có sẵn trên máy"),
        check_web(root),
    ]


def check_env_file(folder: Path | None = None) -> list[Check]:
    """Máy chủ đọc ``.env`` ở thư mục đang đứng. Lệnh này không mở tệp đó nên không biết trong đó đổi gì."""
    path = (folder or Path.cwd()) / ".env"
    return (
        [(False, f"Có tệp {path}: biến trong đó vẫn đổi cấu hình, dời tệp đi rồi chạy lại")]
        if path.exists()
        else []
    )


def check_roads(env: dict[str, str], folder: Path = ROOT / "data/reference/road_graph") -> list[Check]:
    """Bật tìm đường mà một tệp mạng đường cụt hay trống thì cả vùng của tệp đó âm thầm về ước lượng."""
    if env["CUUNAN_ROUTER"] != "local":
        return []
    from cuunan.geo.road_router import LocalRoadRouter

    router = LocalRoadRouter(folder)
    missing = router.missing()
    return [(missing is None, f"Mạng đường: {missing or f'đọc được cả {len(router.regions)} tệp'}")]


def check_commit() -> Check:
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
    if hasattr(sys.stdout, "reconfigure"):  # quên -X utf8 mà đầu ra vào ống hay tệp thì vẫn in được
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
        sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kiem", action="store_true", help="chỉ kiểm máy, không bật máy chủ")
    args = ap.parse_args(argv)

    env = final_env()
    left = set_env(env)
    from cuunan.config import get_settings  # nạp sau khi đặt biến: cấu hình đọc một lần lúc nạp

    s = get_settings()
    problem = port_problem(s.api_port, s.api_host)
    checks = [
        (problem is None, f"Cổng {s.api_port} " + (problem or "còn trống")),
        check_web_port(),
        *check_disks(),
        *check_files(),
        *check_env_file(),
        *check_roads(env),
        check_commit(),
    ]
    print("Cấu hình Chung kết")
    for line in describe(env):
        print(f"  {line}")
    if left:
        print(f"  Đã bỏ biến sót lại trong cửa sổ: {', '.join(left)}")
    if kept := [k for k in KEPT if k in os.environ]:
        print(f"  Giữ biến của cửa sổ: {', '.join(kept)}")
    print("Kiểm máy")
    for ok, text in checks:
        print(f"  {'[đạt]' if ok else '[CHƯA]'} {text}")
    if args.kiem:
        return 0 if all(ok for ok, _ in checks) else 1
    if problem is not None:
        return 1

    from cuunan.api.main import run

    wide = "" if s.api_host == "127.0.0.1" else f", nghe ở {s.api_host}"
    print(f"Đang bật http://127.0.0.1:{s.api_port}{wide}. Dừng bằng Ctrl+C.", flush=True)
    run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
