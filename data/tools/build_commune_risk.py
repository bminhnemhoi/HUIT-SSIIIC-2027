"""Tính sẵn lớp nguy cơ theo xã từ bảng mưa lưu sẵn và bảng phơi nhiễm (F22 T013, research.md R-04, R-05).

Chỉ dùng thư viện chuẩn, không gọi mạng. Chạy ở gốc kho:

    python data/tools/build_commune_risk.py --rain data/reference/rainfall_s1_tong_hop.json

Bảng mưa có dạng của F10 (``backend/src/cuunan/fusion/rain.py``): mỗi xã một dãy khung 6 giờ. Khung nào có ``mm_members``
(lượng mưa của từng thành viên trong tập dự báo) thì p là tỷ lệ thành viên đạt ngưỡng; chỉ có ``mm`` thì p là xấp xỉ.

Mọi xã của tỉnh đều có dòng. Xã thiếu mức phơi nhiễm, hay thiếu mưa ở bất kỳ đoạn nào của khoảng hiệu lực, mang ``no_data``:
không biết thì không ghi thành thấp.

Mưa dựng không được ghi vào ``commune_risk_s1.json``, vì hệ thống tự nạp tệp đó lúc khởi động. Muốn dùng lớp dựng thì đặt
``CUUNAN_COMMUNE_RISK_FILE``.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timedelta
from itertools import pairwise
from pathlib import Path
from typing import Any, NamedTuple

REFERENCE = Path(__file__).resolve().parents[1] / "reference"
ALIASES = REFERENCE / "admin_aliases.csv"
COMMUNES = REFERENCE / "communes.geojson"
EXPOSURE = REFERENCE / "commune_exposure_s1.csv"
PROVINCE = "Đắk Lắk"
# Khoảng hiệu lực mặc định: cửa sổ của kịch bản S1 (research.md R-07)
VALID_FROM = "2025-11-19T18:00:00+07:00"
VALID_TO = "2025-11-21T06:00:00+07:00"
WINDOW = timedelta(hours=6)
# Hai ngưỡng mưa 6 giờ của R-04 [Mục tiêu]; T_HIGH bằng ngưỡng bằng chứng mưa của F10
T_LOW_MM = 25.0
T_HIGH_MM = 50.0


def _vi(x: object) -> str:
    return str(x).replace(".", ",")


def _time(value: object, where: str) -> datetime:
    out = datetime.fromisoformat(str(value))
    if out.tzinfo is None:
        raise SystemExit(f"{where}: thời điểm phải kèm múi giờ: {value}")
    return out


def _mm(value: Any, where: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value) or value < 0:
        raise SystemExit(f"{where}: lượng mưa phải là số không âm: {_vi(value)}")
    return float(value)


def communes() -> dict[str, dict[str, Any]]:
    """Mã, tên, tâm của mọi xã trong tỉnh. Xã của S1 lấy tâm và tên cũ ở admin_aliases.csv như lớp minh họa."""
    out: dict[str, dict[str, Any]] = {}
    for f in json.loads(COMMUNES.read_text(encoding="utf-8"))["features"]:
        lat, lon = _center(f["geometry"])
        code = f["properties"]["commune_code"]
        out[code] = {
            "commune_code": code,
            "commune_name": f["properties"]["name"],
            "old_names": [],
            "lat": lat,
            "lon": lon,
        }
    with ALIASES.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            c = out[r["ward_code"]]
            c["lat"], c["lon"] = float(r["new_lat"]), float(r["new_lon"])
            district = r["old_district"]
            old = f"{r['old_ward']}, {district[0].lower()}{district[1:]}"
            if old not in c["old_names"]:
                c["old_names"].append(old)
    return out


def _center(geometry: dict[str, Any]) -> tuple[float, float]:
    """Trọng tâm của mảnh lớn nhất (vĩ độ, kinh độ), chỉ để đặt dấu trên bản đồ."""
    polygons = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    best = (0.0, 0.0, 0.0)
    for ring in (p[0] for p in polygons):
        x0, y0 = ring[0]
        area = cx = cy = 0.0
        for (ax, ay), (bx, by) in pairwise(ring):
            ax, ay, bx, by = ax - x0, ay - y0, bx - x0, by - y0
            cross = ax * by - bx * ay
            area += cross
            cx += (ax + bx) * cross
            cy += (ay + by) * cross
        if abs(area) > abs(best[0]):
            best = (area, y0 + cy / (3 * area), x0 + cx / (3 * area))
    return round(best[1], 4), round(best[2], 4)


def read_exposure(path: Path, known: set[str]) -> tuple[dict[str, float], bool]:
    """Mức phơi nhiễm theo mã xã, và có dòng nào là số dựng không."""
    out: dict[str, float] = {}
    synthetic = False
    with path.open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            code, e = r["commune_code"], float(r["e"])
            if code not in known:
                raise SystemExit(f"bảng phơi nhiễm: mã xã {code} không thuộc tỉnh {PROVINCE}")
            if code in out:
                raise SystemExit(f"bảng phơi nhiễm: mã xã {code} có hai dòng")
            if not 0.0 <= e <= 1.0:
                raise SystemExit(f"bảng phơi nhiễm: xã {code} có mức {_vi(e)} nằm ngoài [0, 1]")
            if not r["basis"].strip():
                raise SystemExit(f"bảng phơi nhiễm: xã {code} thiếu basis (vì sao đặt mức đó)")
            out[code] = e
            synthetic = synthetic or r["synthetic"] != "0"
    return out, synthetic


class Window(NamedTuple):
    start: datetime
    end: datetime
    mm: list[float]  # một số, hoặc mỗi thành viên của tập dự báo một số


def _windows(code: str, rows: list[dict[str, Any]]) -> tuple[list[Window], bool]:
    """Các khung 6 giờ của một xã theo thứ tự, và nguồn có tập dự báo nhiều thành viên hay không."""
    where = f"mưa của xã {code}"
    ensemble = any("mm_members" in r for r in rows)
    out: list[Window] = []
    for r in rows:
        start, end = _time(r["start"], where), _time(r["end"], where)
        if end - start != WINDOW:
            raise SystemExit(f"{where}: mỗi khung phải dài đúng 6 giờ: {r['start']} đến {r['end']}")
        values = r.get("mm_members", []) if ensemble else [r["mm"]]
        out.append(Window(start, end, [_mm(v, where) for v in values]))
    out.sort()
    for a, b in pairwise(out):
        if b.start < a.end:
            raise SystemExit(f"{where}: hai khung chồng nhau lúc {b.start.isoformat()}")
    if len({len(w.mm) for w in out}) > 1 or any(not w.mm for w in out):
        raise SystemExit(f"{where}: các khung không cùng số thành viên dự báo")
    return out, ensemble


def exceedance(
    code: str, rows: list[dict[str, Any]], valid_from: datetime, valid_to: datetime
) -> tuple[float, str] | None:
    """p và kiểu của p (R-04) từ khung mưa lớn nhất giao với khoảng hiệu lực; ``None`` khi còn đoạn không có số."""
    windows, ensemble = _windows(code, rows)
    used = [w for w in windows if w.start < valid_to and w.end > valid_from]
    if not used or used[0].start > valid_from or used[-1].end < valid_to:
        return None
    if any(a.end != b.start for a, b in pairwise(used)):
        return None
    peaks = [max(values) for values in zip(*(w.mm for w in used), strict=True)]
    if ensemble:
        return sum(mm >= T_HIGH_MM for mm in peaks) / len(peaks), "tap_du_bao"
    return min(1.0, max(0.0, (peaks[0] - T_LOW_MM) / (T_HIGH_MM - T_LOW_MM))), "xap_xi"


def is_made_up(rain: dict[str, Any]) -> bool:
    """Như bộ nạp mưa của F10: không ghi rõ ``"synthetic": false`` thì coi là số dựng."""
    return rain.get("synthetic", True) is not False


def build(
    rain_path: Path, exposure_path: Path, valid_from: str = VALID_FROM, valid_to: str = VALID_TO
) -> dict[str, Any]:
    """Lớp ``da_tinh`` theo data-model.md mục 2, 4. Cùng đầu vào thì cùng kết quả."""
    rain = json.loads(rain_path.read_text(encoding="utf-8"))
    for key in ("provider", "licence", "attribution", "cached_at"):
        if not rain.get(key):
            raise SystemExit(f"bảng mưa thiếu {key}")
    cached_at = _time(rain["cached_at"], "bảng mưa")
    begin, end = _time(valid_from, "khoảng hiệu lực"), _time(valid_to, "khoảng hiệu lực")
    units = communes()
    if foreign := sorted(set(rain["communes"]) - set(units)):
        raise SystemExit(f"bảng mưa: mã xã {', '.join(foreign)} không thuộc tỉnh {PROVINCE}")
    exposure, assumed = read_exposure(exposure_path, set(units))
    p = {code: exceedance(code, rows, begin, end) for code, rows in rain["communes"].items()}

    entries = []
    for code, unit in sorted(units.items()):
        found = p.get(code)
        if found is None or code not in exposure:
            entries.append({**unit, "no_data": True})
        else:
            entries.append({**unit, "p": round(found[0], 4), "p_kind": found[1], "e": exposure[code]})
    credits = [rain["attribution"]]
    if assumed:
        credits.append("Mức phơi nhiễm là giả định của đội.")
    credits.append("Tâm xã: COD-AB Việt Nam, OCHA HDX, CC BY 3.0 IGO.")
    layer = {
        "kind": "da_tinh",
        "source": rain["provider"],
        "license": rain["licence"],
        "attribution": " ".join(credits),
        "data_time": valid_from,
        "valid_from": valid_from,
        "valid_to": valid_to,
        "province": PROVINCE,
        "entries": entries,
    }
    # Phiên bản mang băm nội dung: số đổi thì phiên bản đổi. Bộ nạp từ chối tệp cùng phiên bản mà khác nội dung.
    digest = hashlib.sha256(json.dumps(layer, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    prefix = "tong-hop-s1-mua" if is_made_up(rain) else "s1-mua"
    return {"version": f"{prefix}-{cached_at:%Y.%m.%d}-{digest[:8]}", **layer}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Tính sẵn lớp nguy cơ theo xã (F22 T013)")
    ap.add_argument("--rain", type=Path, required=True, help="bảng mưa 6 giờ theo xã, dạng của F10")
    ap.add_argument("--exposure", type=Path, default=EXPOSURE)
    ap.add_argument("--valid-from", default=VALID_FROM)
    ap.add_argument("--valid-to", default=VALID_TO)
    ap.add_argument("--out", type=Path, help="mặc định theo loại mưa: commune_risk_s1[_tong_hop].json")
    args = ap.parse_args(argv)
    made_up = is_made_up(json.loads(args.rain.read_text(encoding="utf-8")))
    auto_loaded = REFERENCE / "commune_risk_s1.json"
    out = args.out or (REFERENCE / "commune_risk_s1_tong_hop.json" if made_up else auto_loaded)
    if made_up and out.name == auto_loaded.name:
        raise SystemExit("mưa dựng không được ghi vào commune_risk_s1.json: hệ thống tự nạp tệp này")
    layer = build(args.rain, args.exposure, args.valid_from, args.valid_to)
    out.write_text(json.dumps(layer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    scored = sum(1 for e in layer["entries"] if not e.get("no_data"))
    print(f"đã ghi {out}: phiên bản {layer['version']}, {scored} xã có số, "
          f"{len(layer['entries']) - scored} xã chưa có dữ liệu")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
