"""Lớp nguy cơ theo xã (F22): nạp tệp có kiểm và dựng GeoJSON cho bàn trực.

Bộ nạp không ném lỗi với tệp hỏng và không gọi mạng (contracts/commune-risk-function.md mục 1): tệp đọc được và hợp lệ
thì ``ok`` kèm lớp có ``content_hash`` đã tính; sai bất kỳ chỗ nào thì từ chối cả tệp với lý do tiếng Việt (AC-F22-06);
không có tệp thì ``khong_co``. Mã xã phải thuộc tỉnh hoạt động theo danh bạ địa danh của ``AdminResolver``
(``OperatingArea.commune_radius_m`` phủ mọi xã của tỉnh), không theo ``admin_aliases.csv`` vốn chỉ có 11 xã của S1.

Mô-đun này không import gì từ ``triage``: lớp minh họa chỉ để vẽ, không bao giờ vào bộ chấm.
"""

from __future__ import annotations

import hashlib
import json
import logging
from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from cuunan.domain.models import CommuneRiskScore, CommuneRiskSnapshot

log = logging.getLogger(__name__)

LayerStatus = Literal["ok", "tu_choi", "khong_co"]
# Ba bậc hiển thị (F22 research R-10, spec "Giả định"): thấp < 0,33 ≤ trung bình < 0,66 ≤ cao [Mục tiêu], Vai A duyệt.
BAND_MID = 0.33
BAND_HIGH = 0.66
_REQUIRED = (
    "version",
    "kind",
    "source",
    "license",
    "attribution",
    "data_time",
    "valid_from",
    "valid_to",
    "province",
)
_UNIT_FIELDS = ("level", "p", "e")


@dataclass(frozen=True, slots=True)
class RiskLayerResult:
    status: LayerStatus
    snapshot: CommuneRiskSnapshot | None = None
    reason_vi: str = ""
    version: str | None = None  # đọc được dù bị từ chối, để ghi nhật ký


def band_of(x: float | None) -> str:
    if x is None:
        return "chua_co_du_lieu"
    if x >= BAND_HIGH:
        return "cao"
    return "trung_binh" if x >= BAND_MID else "thap"


def _vi_number(x: object) -> str:
    return str(x).replace(".", ",")


def content_hash(entries: list[dict[str, Any]]) -> str:
    """Băm SHA-256 của danh sách dòng (khóa sắp xếp, không khoảng trắng): hai tệp cùng dòng cho cùng băm."""
    canon = json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def load_risk_layer(path: Path, valid_codes: Collection[str]) -> RiskLayerResult:
    """Đọc và kiểm một tệp lớp. ``valid_codes``: mã xã mới của tỉnh hoạt động."""
    if not path.exists():
        return RiskLayerResult("khong_co")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return RiskLayerResult("tu_choi", reason_vi=f"tệp lớp không đọc được ({type(exc).__name__})")
    if not isinstance(raw, dict):
        return RiskLayerResult("tu_choi", reason_vi="tệp lớp phải là một đối tượng JSON")
    version = raw.get("version") if isinstance(raw.get("version"), str) else None

    def reject(why: str) -> RiskLayerResult:
        return RiskLayerResult("tu_choi", reason_vi=why, version=version)

    if missing := [k for k in _REQUIRED if raw.get(k) in (None, "")]:
        return reject(f"thiếu trường {', '.join(missing)}")
    if "content_hash" in raw:
        return reject("tệp không được tự ghi content_hash: băm do bộ nạp tính")
    entries = raw.get("entries")
    if not isinstance(entries, list) or not entries:
        return reject("lớp không có xã nào")
    if not valid_codes:
        return reject("không kiểm được mã xã: thiếu danh bạ đơn vị hành chính của tỉnh hoạt động")
    for e in entries:
        if not isinstance(e, dict):
            return reject("mỗi dòng của lớp phải là một đối tượng")
        code = e.get("commune_code")
        for f in _UNIT_FIELDS:  # lời báo có số theo kiểu Việt ("1,4"), như cán bộ đọc trên tệp
            v = e.get(f)
            if isinstance(v, int | float) and not 0.0 <= v <= 1.0:
                return reject(
                    f"xã {code}: {'điểm' if f != 'e' else 'phơi nhiễm'} {_vi_number(v)} nằm ngoài [0, 1]"
                )
        if code not in valid_codes:
            return reject(f"mã xã {code} không thuộc tỉnh hoạt động")
    try:
        snap = CommuneRiskSnapshot.model_validate(raw | {"content_hash": content_hash(entries)})
    except ValidationError as exc:
        first = exc.errors()[0]
        where = ".".join(str(x) for x in first["loc"])
        return reject(f"tệp lớp sai dạng ở {where}: {first['msg']}")
    return RiskLayerResult("ok", snap, version=snap.version)


def load_boundaries(path: Path) -> dict[str, dict[str, Any]]:
    """Đa giác xã theo ``commune_code`` từ tệp ranh giới của F08 (T026); không có hay hỏng thì rỗng."""
    if not path.exists():
        return {}
    try:
        gj = json.loads(path.read_text(encoding="utf-8"))
        out: dict[str, dict[str, Any]] = {}
        for f in gj.get("features", []):
            code = str((f.get("properties") or {}).get("commune_code") or "")
            geom = f.get("geometry") or {}
            if code and geom.get("type") in ("Polygon", "MultiPolygon"):
                out[code] = geom
        return out
    except (OSError, ValueError, AttributeError):
        log.warning("tệp ranh giới xã %s hỏng: lớp nguy cơ vẽ theo tâm xã", path)
        return {}


def layer_geojson(
    result: RiskLayerResult,
    now: datetime,
    *,
    open_count: Callable[[str], int],
    score: Callable[[CommuneRiskSnapshot, str, int, datetime], CommuneRiskScore | None],
    boundaries: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """FeatureCollection theo contracts/commune-risk-api.md. ``source_label`` luôn ``cached``: lớp là tệp lưu sẵn."""
    snap = result.snapshot
    if result.status != "ok" or snap is None:
        layer: dict[str, Any] = {"status": result.status, "source_label": "cached"}
        if result.reason_vi:
            layer["reason_vi"] = result.reason_vi
        return {"type": "FeatureCollection", "layer": layer, "features": []}
    boundaries = boundaries or {}
    features = []
    for e in snap.entries:
        props: dict[str, Any] = {
            "commune_code": e.commune_code,
            "commune_name": e.commune_name,
            "old_names": e.old_names,
        }
        if snap.kind == "minh_hoa":
            props |= {"level": e.level, "band": band_of(e.level)}
        else:
            n = open_count(e.commune_code)
            s = score(snap, e.commune_code, n, now)
            props |= {
                "p": e.p,
                "p_kind": e.p_kind,
                "e": e.e,
                "n": n,
                "raw": s.raw if s else None,
                "score": s.score if s else None,
                "capped": s.capped if s else False,
                "no_data": e.no_data,
                "band": band_of(s.score if s else None),
            }
        geom = boundaries.get(e.commune_code) or {"type": "Point", "coordinates": [e.lon, e.lat]}
        features.append({"type": "Feature", "geometry": geom, "properties": props})
    return {
        "type": "FeatureCollection",
        "layer": {
            "status": "ok",
            "version": snap.version,
            "kind": snap.kind,
            "source_label": "cached",
            "source": snap.source,
            "license": snap.license,
            "attribution": snap.attribution,
            "data_time": snap.data_time.isoformat(),
            "valid_from": snap.valid_from.isoformat(),
            "valid_to": snap.valid_to.isoformat(),
            "in_validity": snap.valid_from <= now <= snap.valid_to,
            "geometry": "da_giac" if any(e.commune_code in boundaries for e in snap.entries) else "tam_xa",
        },
        "features": features,
    }
