"""Lưu sẵn lượng mưa 6 giờ theo xã cho kịch bản S1, từ Open-Meteo (F10 T032, research.md R-06).

    cd backend && uv run python ../data/tools/cache_rainfall.py

Đây là lần duy nhất cần mạng. Yêu cầu gửi đi chỉ có tọa độ tâm 11 xã (đọc từ ``scenario.json`` của S1) và khoảng ngày, không
có tên dự án, email hay khóa. Ra ``data/reference/rainfall_s1.json`` theo dạng ``cuunan.fusion.rain`` đọc. Mạng hỏng, thiếu
giờ hay thiếu xã thì công cụ báo lỗi, thoát mã 1 và không ghi tệp: không có số nào do công cụ điền vào.

Số này là phân tích lại của mô hình thời tiết trên ô lưới khoảng 9 đến 25 km (ECMWF IFS, ERA5, ERA5-Land), không phải số đo của
trạm mưa. Lũ quét và mưa đỉnh ở vùng núi thường bị mô hình làm nhẹ đi, nên mưa dưới ngưỡng không có nghĩa là mưa nhỏ.

Giờ của nguồn: ``precipitation`` là tổng của MỘT GIỜ TRƯỚC mốc ghi, nên khoảng 00:00 đến 06:00 là tổng các mốc 01:00 đến 06:00.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DATA = Path(__file__).resolve().parents[1]
SCENARIO = DATA / "scenarios" / "S1-dong-dak-lak-2025-11" / "scenario.json"
OUT = DATA / "reference" / "rainfall_s1.json"

API = "https://archive-api.open-meteo.com/v1/archive"
VN = timezone(timedelta(hours=7))
FIRST, LAST = (
    datetime(2025, 11, 19, tzinfo=VN),
    datetime(2025, 11, 22, tzinfo=VN),
)  # trọn ba ngày, giờ Việt Nam
WINDOW_H = 6
MAX_BYTES = 5_000_000

Fetch = Callable[[str], Any]


class SourceError(RuntimeError):
    """Không lấy được số, hoặc số lấy về không đủ và không đúng dạng."""


def communes_of(scenario: Path = SCENARIO) -> list[dict[str, Any]]:
    """Mã xã mới và tâm xã của kịch bản, theo thứ tự mã."""
    rows = json.loads(scenario.read_text(encoding="utf-8"))["communes"]
    found = {r["ward_code"]: r["new_centroid"] for r in rows}
    return [{"code": code, "lat": found[code][0], "lon": found[code][1]} for code in sorted(found)]


def request_url(communes: Sequence[dict[str, Any]]) -> str:
    query = {
        "latitude": ",".join(f"{c['lat']:.4f}" for c in communes),
        "longitude": ",".join(f"{c['lon']:.4f}" for c in communes),
        "start_date": f"{FIRST.astimezone(UTC):%Y-%m-%d}",
        "end_date": f"{LAST.astimezone(UTC):%Y-%m-%d}",
        "hourly": "precipitation",
        "timezone": "GMT",
    }
    return f"{API}?{urllib.parse.urlencode(query, safe=',')}"


def fetch_json(url: str) -> Any:
    request = urllib.request.Request(url, headers={"User-Agent": "rainfall-cache/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            body = reply.read(MAX_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise SourceError(f"không gọi được Open-Meteo: {e}") from e
    if len(body) > MAX_BYTES:
        raise SourceError("Open-Meteo trả về quá nhiều dữ liệu so với yêu cầu")
    try:
        return json.loads(body)
    except ValueError as e:
        raise SourceError("Open-Meteo trả về nội dung không phải JSON") from e


def windows_of(place: dict[str, Any]) -> list[dict[str, Any]]:
    """Các khoảng 6 giờ liền nhau từ ``FIRST`` đến ``LAST``. Thiếu một giờ là lỗi, không suy ra từ giờ bên cạnh."""
    hourly = place.get("hourly") or {}
    if place.get("utc_offset_seconds") != 0 or (place.get("hourly_units") or {}).get("precipitation") != "mm":
        raise SourceError("Open-Meteo trả về múi giờ hoặc đơn vị khác yêu cầu (cần GMT và mm)")
    amounts = {
        datetime.fromisoformat(t).replace(tzinfo=UTC): mm
        for t, mm in zip(hourly.get("time", []), hourly.get("precipitation", []), strict=True)
    }
    out, start = [], FIRST
    while start < LAST:
        hours = [start + timedelta(hours=h) for h in range(1, WINDOW_H + 1)]  # mốc ghi là CUỐI mỗi giờ
        values = [amounts.get(h) for h in hours]
        if any(not isinstance(v, int | float) or v < 0 for v in values):
            raise SourceError(f"thiếu số mưa trong khoảng bắt đầu {start.isoformat()}")
        end = start + timedelta(hours=WINDOW_H)
        out.append({"start": start.isoformat(), "end": end.isoformat(), "mm": round(sum(values), 1)})  # type: ignore[arg-type]
        start = end
    return out


def build(communes: Sequence[dict[str, Any]], fetch: Fetch, cached_at: datetime) -> dict[str, Any]:
    url = request_url(communes)
    reply = fetch(url)
    places = reply if isinstance(reply, list) else [reply]
    if len(places) != len(communes):
        raise SourceError(f"hỏi {len(communes)} xã nhưng nhận {len(places)} chỗ")
    for c, p in zip(communes, places, strict=True):
        if abs(p["latitude"] - c["lat"]) > 0.3 or abs(p["longitude"] - c["lon"]) > 0.3:
            raise SourceError(f"ô lưới trả về cho xã {c['code']} ở quá xa tâm xã")
    return {
        "provider": "Open-Meteo, phân tích lại của mô hình thời tiết theo ô lưới, không phải trạm đo",
        "licence": "CC-BY-4.0",
        "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "attribution": "Weather data by Open-Meteo.com (https://open-meteo.com/), đã cộng thành từng 6 giờ",
        "cached_at": cached_at.isoformat(timespec="seconds"),
        "synthetic": False,
        "source_url": url,
        "underlying_models": "ECMWF IFS, ERA5, ERA5-Land (Open-Meteo tự chọn cho từng nơi, từng giờ)",
        "grid_points": {
            c["code"]: [round(p["latitude"], 4), round(p["longitude"], 4)]
            for c, p in zip(communes, places, strict=True)
        },
        "communes": {c["code"]: windows_of(p) for c, p in zip(communes, places, strict=True)},
    }


def write(cache: dict[str, Any], out: Path) -> None:
    out.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def main(argv: Sequence[str] | None = None, fetch: Fetch = fetch_json) -> int:
    parser = argparse.ArgumentParser(description="Lưu sẵn mưa 6 giờ theo xã cho S1 từ Open-Meteo.")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args(argv)
    try:
        cache = build(communes_of(), fetch, datetime.now(VN))
    except SourceError as e:
        print(f"Không ghi tệp mưa: {e}", file=sys.stderr)
        return 1
    write(cache, args.out)
    top = max((r["mm"], code, r["start"]) for code, rows in cache["communes"].items() for r in rows)
    print(
        f"{len(cache['communes'])} xã, khoảng mưa lớn nhất {top[0]:g} mm (xã {top[1]}, từ {top[2]}) -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.stderr.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    sys.exit(main())
