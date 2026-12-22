"""Gộp bốn nguồn thiên tai cho bản đồ.

* Người xem không bao giờ chờ mạng: trả ngay bản đang có, hết hạn thì làm mới ở luồng nền (một lượt cho mỗi khung).
* Chỉ chế độ ONLINE mới gọi mạng (ADR-0006: DEGRADED và OFFLINE dùng dữ liệu môi trường lưu sẵn).
* Nguồn lỗi thì giữ bản cũ, nhãn ``cached`` và giờ lấy thật. Không có bản nào thì ``unavailable``, không trả rỗng.
* Mỗi nguồn độc lập: một nguồn hỏng không ảnh hưởng nguồn khác.
* Không nối vào triage, dispatch hay mức ưu tiên.
"""

from __future__ import annotations

import logging
import os
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Self

import httpx
from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError, model_validator

from cuunan.config import OperatingMode, Settings
from cuunan.hazard import flood, storm, weather
from cuunan.hazard.frames import NATIONAL_FRAME, BBox, Frame, frame_for
from cuunan.hazard.http import Fetcher, SourceError
from cuunan.hazard.models import (
    CoverageCollection,
    FloodCollection,
    FloodLayer,
    HazardKind,
    HazardLayer,
    HazardsOut,
    RainCollection,
    RainLayer,
    RiverCollection,
    RiverLayer,
    StormCollection,
    StormLayer,
)

log = logging.getLogger(__name__)
KINDS: tuple[HazardKind, ...] = ("flood", "rain", "storm", "river")
TTL: dict[HazardKind, timedelta] = {
    "flood": timedelta(hours=3),  # ảnh mới có sau khi chụp vài giờ
    "rain": timedelta(hours=1),
    "storm": timedelta(hours=1),
    "river": timedelta(hours=6),  # mô hình chạy mỗi ngày một lần
}
RETRY_AFTER = timedelta(minutes=5)
MAX_PENDING = 8  # khung lạ dồn dập thì bỏ bớt, không xếp hàng vô hạn
MAX_CACHE_FILES = 200
WORKERS = 2
VN = timezone(timedelta(hours=7))
_CEMS = (
    "Copernicus, dùng tự do khi ghi nguồn: có chỉnh sửa thông tin của Copernicus Emergency Management Service"
)
SOURCES: dict[HazardKind, tuple[str, str]] = {
    "flood": (flood.SOURCE, _CEMS),
    "rain": (
        weather.RAIN_SOURCE,
        "CC BY 4.0 (Weather data by Open-Meteo.com); API miễn phí chỉ cho phi thương mại",
    ),
    "storm": (storm.SOURCE, "Điều khoản GDACS 3/2025: chỉ tham khảo; giấy phép dùng lại chưa xác nhận"),
    "river": (weather.RIVER_SOURCE, f"CC BY 4.0 (Open-Meteo.com, phi thương mại); {_CEMS}"),
}


class Entry(BaseModel):
    """Một lần lấy thành công. ``data`` null: nguồn trả lời được nhưng không có số liệu cho khung này."""

    model_config = ConfigDict(extra="forbid")

    kind: HazardKind
    frame: str
    fetched_at: AwareDatetime
    observed_at: AwareDatetime | None = None
    coverage: CoverageCollection | None = None
    flood: FloodCollection | None = None
    rain: RainCollection | None = None
    storm: StormCollection | None = None
    river: RiverCollection | None = None

    @model_validator(mode="after")
    def _one_kind(self) -> Self:
        others = [k for k in KINDS if k != self.kind and getattr(self, k) is not None]
        if others or (self.flood is None) != (self.coverage is None):
            raise ValueError("bản lưu lẫn lớp dữ liệu")
        return self


def _file_name(kind: str, frame: str) -> str:
    return f"{kind}_{frame}.json"


def write_entry(folder: Path, entry: Entry) -> None:
    """Ghi nguyên tử: tắt máy giữa chừng không để lại tệp dở."""
    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".ghi-", suffix=".tmp", dir=folder)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(entry.model_dump_json(exclude_none=True) + "\n")
        os.replace(tmp, folder / _file_name(entry.kind, entry.frame))
    finally:
        Path(tmp).unlink(missing_ok=True)


def read_entry(folder: Path, kind: HazardKind, frame: str) -> Entry | None:
    path = folder / _file_name(kind, frame)
    try:
        entry = Entry.model_validate_json(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValidationError, UnicodeDecodeError) as exc:
        log.warning("bỏ qua bản lưu thiên tai không đọc được: %s (%s)", path.name, type(exc).__name__)
        return None
    return entry if (entry.kind, entry.frame) == (kind, frame) else None


def frame_of(kind: HazardKind, frame: Frame) -> Frame:
    return NATIONAL_FRAME if kind == "storm" else frame  # bão luôn xét cho cả nước


def fetch_entry(
    kind: HazardKind, frame: Frame, fetcher: Fetcher, budget: weather.Budget, now: datetime
) -> Entry:
    """Gọi nguồn thật. Lỗi thì ném, không bao giờ trả bản rỗng thay cho lỗi."""
    got: dict[str, Any] = {}
    if kind == "flood":
        got["coverage"], got["flood"] = flood.fetch(fetcher, frame, now)
    elif kind == "rain":
        got["rain"] = weather.fetch_rain(fetcher, budget, frame, now)
    elif kind == "river":
        got["river"] = weather.fetch_river(fetcher, budget, frame, now)
    else:
        got["storm"], got["observed_at"] = storm.fetch(fetcher, now)
    return Entry(kind=kind, frame=frame.key, fetched_at=now, **got)


def _when(t: datetime) -> str:
    return f"{t.astimezone(VN):%H:%M ngày %d/%m/%Y}"


@dataclass(frozen=True, slots=True)
class _Tag:
    status: Any
    fetched_at: datetime | None
    saved: str  # tiền tố của câu ghi chú khi là bản lưu


class HazardService:
    def __init__(
        self,
        settings: Settings,
        mode: Callable[[], OperatingMode],
        *,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._mode, self._enabled = mode, settings.hazard_live
        # giờ thật của máy, không phải giờ kịch bản đang phát lại: đây là số liệu thật
        self._clock = clock or (lambda: datetime.now(UTC))
        self._cache_dir = settings.state_dir / "hazard_cache"
        self._snapshot_dir = settings.data_dir / "reference" / "hazard_snapshot"
        self._fetcher = Fetcher(allowed=self.online, timeout_s=settings.hazard_timeout_s, transport=transport)
        self._budget = weather.Budget(settings.hazard_open_meteo_daily_limit, self._clock)
        self._lock = threading.Lock()
        self._slots = threading.Semaphore(WORKERS)
        self._pending: dict[tuple[HazardKind, str], threading.Thread] = {}
        self._retry_at: dict[tuple[HazardKind, str], datetime] = {}
        self._entries: dict[tuple[HazardKind, str], Entry | None] = {}

    def online(self) -> bool:
        return self._enabled and self._mode() == OperatingMode.ONLINE

    # ------------------------------------------------------------------ đọc
    def layers(self, bbox: BBox) -> HazardsOut:
        frame = frame_for(bbox)
        return HazardsOut(layers=[self._layer(kind, frame, bbox) for kind in KINDS])

    def _layer(self, kind: HazardKind, frame: Frame, bbox: BBox) -> HazardLayer:
        own = frame_of(kind, frame)
        now = self._clock()
        online = self.online()
        entry = self._entry(kind, own.key)
        live = online and entry is not None and now - entry.fetched_at <= TTL[kind]
        if online and not live:
            self._refresh(kind, own, now)
        if entry is None and not own.national:  # khung nhỏ chưa có bản nào: dùng tạm bản cả nước
            entry = self._entry(kind, NATIONAL_FRAME.key)
        if entry is None:
            why = (
                "Đang lấy số liệu lần đầu, xem lại sau vài phút" if online else "Chưa có bản lưu cho khu này"
            )
            return self._unavailable(kind, None, f"{why}; chưa biết tình hình, không phải là an toàn.")
        saved = "" if live else f"Bản lưu lúc {_when(entry.fetched_at)}, có thể đã cũ. "
        try:
            return self._build(entry, _Tag("live" if live else "cached", entry.fetched_at, saved), bbox)
        except ValueError as exc:  # một lớp hỏng không được làm hỏng ba lớp còn lại
            log.warning("không dựng được lớp %s (%s)", kind, type(exc).__name__)
            return self._unavailable(kind, entry.fetched_at, "Số liệu của nguồn bị lỗi; chưa biết tình hình.")

    @staticmethod
    def _unavailable(kind: HazardKind, fetched_at: datetime | None, note: str) -> HazardLayer:
        source, licence = SOURCES[kind]
        cls = {"flood": FloodLayer, "rain": RainLayer, "storm": StormLayer, "river": RiverLayer}[kind]
        return cls(
            status="unavailable",
            source=source,
            licence=licence,
            observed_at=None,
            fetched_at=fetched_at,
            note_vi=note,
            coverage=None,
            data=None,
        )

    def _build(self, entry: Entry, tag: _Tag, bbox: BBox) -> HazardLayer:
        source, licence = SOURCES[entry.kind]
        common: dict[str, Any] = {
            "status": tag.status,
            "source": source,
            "licence": licence,
            "fetched_at": tag.fetched_at,
        }
        if entry.kind == "flood":
            seen, wet = (
                flood.clip(entry.coverage, entry.flood, bbox)
                if entry.coverage is not None and entry.flood is not None
                else (None, None)
            )
            if seen is None or wet is None:
                note = f"{tag.saved}Vệ tinh chưa nhìn được khu này trong {flood.LOOKBACK_DAYS} ngày; chưa biết có ngập không."
                return self._unavailable("flood", tag.fetched_at, note)
            times = [f.properties.observed_at for f in seen.features]
            first, last = (f"{t.astimezone(VN):%d/%m}" for t in (min(times), max(times)))
            days = f"ngày {last}" if first == last else f"từ {first} đến {last}"
            coarse = any(f.properties.resolution_m > 1000 for f in seen.features)
            note = (
                f"{tag.saved}Nước ngập vệ tinh chụp {days}, không có độ sâu; ngoài vùng đã quan sát là chưa biết"
                + ("; vệt ngập nhỏ có thể không hiện." if coarse else ".")
            )
            return FloodLayer(**common, observed_at=max(times), note_vi=note, coverage=seen, data=wet)
        if entry.kind == "storm":
            if entry.storm is None:
                raise ValueError("bản lưu bão thiếu dữ liệu")
            names = sorted({f.properties.name for f in entry.storm.features})
            note = (
                f"Đang có {', '.join(names)} gần Việt Nam; theo dõi tin chính thức của đài khí tượng."
                if names
                else "Nguồn không ghi nhận cơn bão nào đang hoạt động gần Việt Nam."
            )
            return StormLayer(
                **common, observed_at=entry.observed_at, note_vi=(tag.saved + note)[:300], data=entry.storm
            )
        if entry.kind == "rain":
            pad = weather.RAIN_STEP if entry.frame != NATIONAL_FRAME.key else weather.RAIN_STEP_NATIONAL
            rain = (
                [f for f in entry.rain.features if _in(f.geometry.coordinates, bbox, pad)]
                if entry.rain
                else []
            )
            if not rain:
                return self._unavailable(
                    "rain", tag.fetched_at, f"{tag.saved}Nguồn không có số liệu mưa cho khu này; chưa biết."
                )
            note = f"{tag.saved}Lượng mưa do máy tính dự báo, không phải số đo tại chỗ."
            return RainLayer(**common, observed_at=None, note_vi=note, data=RainCollection(features=rain))
        national = entry.frame == NATIONAL_FRAME.key
        river = [
            f
            for f in (entry.river.features if entry.river else [])
            if _in(f.geometry.coordinates, bbox, weather.RIVER_STEP)
        ]
        if entry.river is None or (national and not river):
            return self._unavailable(
                "river", tag.fetched_at, f"{tag.saved}Nguồn không có số liệu sông cho khu này; chưa biết."
            )
        note = f"{tag.saved}Lượng nước sông do máy tính ước tính, không phải mực nước đo" + (
            "." if river else "; khu này không có dòng nào đủ lớn để hiện."
        )
        return RiverLayer(**common, observed_at=None, note_vi=note, data=RiverCollection(features=river))

    def _entry(self, kind: HazardKind, frame: str) -> Entry | None:
        """Bản mới hơn giữa bộ đệm lúc chạy và bản chụp đi kèm repo; đọc đĩa một lần rồi giữ trong bộ nhớ."""
        key = (kind, frame)
        with self._lock:
            if key in self._entries:
                return self._entries[key]
        found = [e for d in (self._cache_dir, self._snapshot_dir) if (e := read_entry(d, kind, frame))]
        best = max(found, key=lambda e: e.fetched_at, default=None)
        with self._lock:
            if len(self._entries) >= MAX_CACHE_FILES:
                self._entries.clear()
            return self._entries.setdefault(key, best)

    # ------------------------------------------------------------------ làm mới ở nền
    def _refresh(self, kind: HazardKind, frame: Frame, now: datetime) -> None:
        key = (kind, frame.key)
        with self._lock:
            if key in self._pending or len(self._pending) >= MAX_PENDING:
                return
            if (retry := self._retry_at.get(key)) is not None and now < retry:
                return
            worker = threading.Thread(
                target=self._run, args=(kind, frame), name=f"cuunan-hazard-{kind}", daemon=True
            )
            self._pending[key] = worker
        worker.start()

    def _run(self, kind: HazardKind, frame: Frame) -> None:
        key = (kind, frame.key)
        try:
            with self._slots:
                entry = fetch_entry(kind, frame, self._fetcher, self._budget, self._clock())
            with self._lock:
                self._entries[key] = entry
                self._retry_at.pop(key, None)
            self._save(entry)
        except Exception as exc:  # luồng nền: mọi lỗi đều là "nguồn chưa lấy được", bản cũ còn nguyên
            log.warning(
                "chưa làm mới được lớp %s: %s",
                kind,
                exc if isinstance(exc, SourceError) else type(exc).__name__,
            )
            with self._lock:
                if len(self._retry_at) >= MAX_CACHE_FILES:
                    self._retry_at.clear()
                self._retry_at[key] = self._clock() + RETRY_AFTER
        finally:
            with self._lock:
                self._pending.pop(key, None)

    def _save(self, entry: Entry) -> None:
        try:
            write_entry(self._cache_dir, entry)
            files = sorted(self._cache_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
            for old in files[:-MAX_CACHE_FILES]:
                old.unlink(missing_ok=True)
        except OSError as exc:
            log.warning("không ghi được bộ đệm thiên tai (%s)", type(exc).__name__)

    def wait(self, timeout_s: float = 10.0) -> None:
        """Chờ các lượt làm mới đang chạy (kiểm thử và lệnh đo)."""
        with self._lock:
            workers = list(self._pending.values())
        for w in workers:
            w.join(timeout_s)


def _in(point: tuple[float, float], bbox: BBox, pad: float) -> bool:
    return bbox[0] - pad <= point[0] <= bbox[2] + pad and bbox[1] - pad <= point[1] <= bbox[3] + pad
