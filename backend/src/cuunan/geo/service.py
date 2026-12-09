"""Dịch vụ vị trí trực tuyến: danh bạ cục bộ + Goong (khi được phép) + bộ đệm, có cổng an toàn.

Thứ tự cổng cho MỖI lượt gọi ra ngoài (bất biến 3, 6, 7):

1. cấu hình: ``geo_provider=goong`` + có khóa + chế độ cho phép (ONLINE, hoặc DEGRADED khi
   ``geo_live_in_degraded``). OFFLINE thì máy khách KHÔNG được tạo;
2. ngắt mạch (N lỗi liên tiếp → nghỉ một khoảng) và trần lượt gọi/ngày (giờ Việt Nam);
3. ``PolicyEngine.check`` với hành động ``GOI_DICH_VU_BAN_DO`` (POL-007).

Truy vấn gửi đi CHỈ dựng từ thẻ địa danh có cấu trúc (tên thôn bắt bằng mẫu, tên xã/tỉnh đã giải
bằng danh bạ) — không bao giờ là nguyên văn tin nhắn. Tên người và SĐT/email bị gỡ trước khi tách thẻ.
Kết quả ngoài khung địa bàn bị loại; mỗi kết quả mang nhãn ``local`` / ``cached`` / ``live``.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta, timezone
from typing import Any, Literal, TypeVar

import httpx

from cuunan.config import OperatingMode, Settings
from cuunan.domain.enums import ActorKind, LocationResolution
from cuunan.domain.models import Location, ProposedAction, in_vietnam
from cuunan.geo.admin import AdminResolver, GazetteerHit
from cuunan.geo.cache import GeoCache
from cuunan.geo.coords import haversine_m
from cuunan.geo.online.goong import COMMUNE_DEFAULT_M, GoongClient, GoongError
from cuunan.geo.ports import GeoCandidate, GeoStatus, Suggestion
from cuunan.nlp.normalize import PiiVault, fold, redact_phones
from cuunan.policy import PolicyEngine
from cuunan.policy.pii_patterns import EMAIL, HONORIFICS, has_honorific_name, has_phone_or_email

log = logging.getLogger(__name__)
T = TypeVar("T")

VN_TZ = timezone(timedelta(hours=7))  # Asia/Ho_Chi_Minh, không có giờ mùa hè
MAX_LIVE_CALLS_PER_REQUEST = 4
MIN_LIVE_QUERY_CHARS = 3
ACTOR_ID = "dich-vu-ban-do"
_RES_RANK = {
    LocationResolution.TOA_DO: 0,
    LocationResolution.SO_NHA: 1,
    LocationResolution.THON_TO: 2,
    LocationResolution.XA: 3,
    LocationResolution.KHONG_RO: 4,
}

# ------------------------------------------------------------------ tách thẻ địa danh (không mạng)
_HAMLET_MARKERS: tuple[tuple[str, ...], ...] = (
    ("to", "dan", "pho"),
    ("khu", "pho"),
    ("thon",),
    ("xom",),
    ("buon",),
    ("plei",),
    ("kp",),
    ("ap",),
    ("lang",),
)
_NEED_CAPITAL = frozenset({"ap", "lang"})  # "áp thấp", "làng xóm": chỉ nhận khi tên viết hoa
_HAMLET_STOP = frozenset(
    {
        "xa", "x", "phuong", "p", "thi", "tran", "tt", "huyen", "h", "quan", "q", "tinh", "tp", "thanh",
        "o", "tai", "co", "va", "nha", "gan", "ben", "cua", "dang", "bi", "nuoc", "cuu", "sdt", "so",
        "duong", "khu", "thon", "xom", "ap", "buon", "lang", "kp", "to", "voi", "oi", "di", "len", "ngap",
        "ket", "can", "giup", "dt", "lh", "lien", "he", "goi", "nguoi", "em", "be", "gia", "tuoi", "mai",
        "toi", "minh", "chung", "ho", "dan",
    }
)  # fmt: skip
_TOKEN = re.compile(r"\w+|[^\w\s]")
_NEW_TYPE = re.compile(r"^(xã|phường|thị trấn|đặc khu)\s+", re.I)
_OLD_TYPE = re.compile(r"^(xã|phường|thị trấn|huyện|quận|thị xã|thành phố|tỉnh)\s+", re.I)
_PROV_TYPE = re.compile(r"^(tỉnh|thành phố)\s+", re.I)


def mask_contacts(text: str) -> str:
    """Che SĐT (bằng bộ che của ``cuunan.nlp``) và email trước mọi bước tách thẻ."""
    masked, _ = redact_phones(text, PiiVault())
    return EMAIL.sub("[EMAIL]", masked)


def strip_person_names(text: str) -> str:
    """Gỡ cụm "danh xưng + Tên Viết Hoa" ("bà Nguyễn Thị Lan" → "bà …"): tên người không được rời máy."""
    words = text.split()
    out: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        out.append(w)
        bare = w.strip(".,;:!?()[]\"'").lower()
        if bare in HONORIFICS and w[-1:] not in ",.;:!?)":
            j = i + 1
            while j < len(words) and j - i <= 4 and words[j][:1].isupper():
                ends = words[j][-1:] in ",.;:!?)"
                j += 1
                if ends:
                    break
            if j > i + 1:
                out.append("…")
                i = j
                continue
        i += 1
    return " ".join(out)


def hamlet_tokens(text: str, max_tokens: int = 2) -> list[str]:
    """Tên thôn/xóm/buôn/khu phố viết sau từ chỉ loại ("thôn Mỹ Xuân" → "Mỹ Xuân"), tối đa 4 từ."""
    clean = strip_person_names(mask_contacts(text))
    toks = _TOKEN.findall(clean)
    folded = [fold(t) for t in toks]
    found: list[str] = []
    i = 0
    while i < len(toks) and len(found) < max_tokens:
        marker = next((m for m in _HAMLET_MARKERS if tuple(folded[i : i + len(m)]) == m), None)
        if marker is None:
            i += 1
            continue
        j = i + len(marker)
        words: list[str] = []
        while j < len(toks) and len(words) < 4:
            t, f = toks[j], folded[j]
            if not t[:1].isalnum() or f in _HAMLET_STOP or f in HONORIFICS:
                break
            if any(ch.isdigit() for ch in t) and (len(t) > 3 or not t.isdigit()):
                break
            words.append(t)
            j += 1
        name = " ".join(words)
        ok = bool(words) and not (
            marker[0] in _NEED_CAPITAL and not (words[0][:1].isupper() or words[0].isdigit())
        )
        if ok and not has_phone_or_email(name) and not has_honorific_name(name) and name not in found:
            found.append(name)
        i = max(j, i + 1)
    return found


def _short(name: str | None, pattern: re.Pattern[str]) -> str | None:
    if not name:
        return None
    s = pattern.sub("", name.strip()).strip()
    return s or None


def _plain(name: str | None) -> str:
    return fold(_short(name, _OLD_TYPE) or "")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


# ------------------------------------------------------------------ kết quả
@dataclass(frozen=True, slots=True)
class IncidentTokens:
    hamlets: tuple[str, ...]
    commune: str | None  # tên xã MỚI rút gọn: "Hòa Thịnh"
    province: str | None  # "Đắk Lắk"
    old_commune: str | None
    old_district: str | None
    commune_code: str | None


@dataclass(slots=True)
class SuggestResult:
    items: list[Suggestion]
    live_used: bool = False
    note_vi: str | None = None


@dataclass(slots=True)
class CandidatesResult:
    items: list[GeoCandidate]
    live_calls: int = 0
    cache_hits: int = 0
    note_vi: str | None = None
    query_sha256: list[str] = field(default_factory=list)

    @property
    def sources(self) -> list[str]:
        return sorted({c.source for c in self.items})


BlockKind = Literal["mode", "budget", "breaker", "policy", "error"]


class GeoUnavailableError(RuntimeError):
    """Không lấy được kết quả trực tuyến (chế độ/hạn mức/ngắt mạch/lỗi) và bộ đệm không có.

    ``kind``: mode (cấu hình/chế độ) | budget | breaker | policy (POL-007) | error (Goong lỗi).
    """

    def __init__(self, reason_vi: str, kind: BlockKind = "error") -> None:
        super().__init__(reason_vi)
        self.reason_vi = reason_vi
        self.kind: BlockKind = kind


class _BlockedError(Exception):
    def __init__(self, reason_vi: str, kind: BlockKind = "error") -> None:
        super().__init__(reason_vi)
        self.reason_vi = reason_vi
        self.kind: BlockKind = kind


# ------------------------------------------------------------------ dịch vụ
class GeoService:
    def __init__(
        self,
        settings: Settings,
        policy: PolicyEngine,
        resolver: AdminResolver,
        transport: httpx.BaseTransport | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self._s = settings
        self._policy = policy
        self._resolver = resolver
        self._transport = transport
        self._clock = clock or (lambda: datetime.now(UTC))  # đồng hồ THẬT, không phải giờ kịch bản
        self._lock = threading.Lock()
        self._client: GoongClient | None = None
        self._cache: GeoCache | None = (
            GeoCache(settings.geo_cache_file, settings.geo_cache_ttl_h, clock=self._clock)
            if settings.geo_provider == "goong"
            else None
        )
        self._day: date = self._today()
        self._calls_today = 0
        self._fails = 0
        self._open_until: datetime | None = None
        self._last_error: str | None = None
        self._quota_remaining: int | None = None
        self._quota_limit: int | None = None
        self._metrics: Counter[str] = Counter()

    # ------------------------------------------------------------ trạng thái
    @property
    def provider(self) -> str:
        return self._s.geo_provider

    @property
    def client_constructed(self) -> bool:
        return self._client is not None

    @property
    def allow_coords(self) -> bool:
        """Cấu hình có cho gửi tọa độ người dân ra ngoài không (POL-007 vẫn kiểm lại mỗi lượt)."""
        return self._s.geo_allow_coords_online

    def _today(self) -> date:
        return self._clock().astimezone(VN_TZ).date()

    def _roll_day(self) -> None:
        today = self._today()
        if today != self._day:
            self._day, self._calls_today, self._quota_remaining = today, 0, None

    def configured(self) -> tuple[bool, str]:
        """Cổng cấu hình + chế độ (không xét ngắt mạch/hạn mức)."""
        s = self._s
        if s.geo_provider != "goong":
            return False, "Chưa bật dịch vụ bản đồ trực tuyến: chỉ dùng danh bạ địa danh cục bộ"
        if s.goong_api_key is None or not s.goong_api_key.get_secret_value().strip():
            return False, "Chưa đặt khóa Goong (CUUNAN_GOONG_API_KEY): chỉ dùng danh bạ cục bộ và bộ đệm"
        if s.mode == OperatingMode.OFFLINE:
            return False, "Chế độ OFFLINE: không gọi dịch vụ ngoài, dùng danh bạ cục bộ và bộ đệm"
        if s.mode == OperatingMode.DEGRADED and not s.geo_live_in_degraded:
            return (
                False,
                "Chế độ DEGRADED: chỉ dùng bộ đệm (đặt CUUNAN_GEO_LIVE_IN_DEGRADED=true để gọi trực tiếp)",
            )
        return True, f"Đang dùng Goong trực tiếp (chế độ {s.mode.value})"

    def _runtime_block(self, now: datetime) -> tuple[str, str] | None:
        """(loại, lý do) nếu đang ngắt mạch hoặc hết lượt hôm nay. Gọi trong ``self._lock``."""
        self._roll_day()
        if self._open_until is not None and now < self._open_until:
            until = self._open_until.astimezone(VN_TZ).strftime("%H:%M")
            return (
                "breaker",
                f"Tạm ngừng gọi Goong tới {until} sau {self._fails} lỗi liên tiếp ({self._last_error})",
            )
        limit = self._s.geo_daily_limit
        used_by_key = (
            self._quota_limit - self._quota_remaining
            if self._quota_limit is not None and self._quota_remaining is not None
            else 0
        )
        if self._calls_today >= limit or used_by_key >= limit or self._quota_remaining == 0:
            return "budget", f"Đã chạm trần {limit} lượt gọi Goong hôm nay: dùng danh bạ cục bộ và bộ đệm"
        return None

    def _bump(self, name: str, n: int = 1) -> None:
        with self._lock:
            self._metrics[name] += n

    def status(self) -> GeoStatus:
        ok, reason = self.configured()
        with self._lock:
            now = self._clock()
            block = self._runtime_block(now) if ok else None
            breaker = self._open_until if self._open_until is not None and now < self._open_until else None
            return GeoStatus(
                provider=self.provider,
                active=ok and block is None,
                reason_vi=block[1] if block else reason,
                mode=self._s.mode.value,
                quota_remaining=self._quota_remaining,
                calls_today=self._calls_today,
                daily_limit=self._s.geo_daily_limit,
                cache_entries=len(self._cache) if self._cache is not None else 0,
                breaker_open_until=breaker,
                last_error=self._last_error,
                key_status=self._s.goong_key_masked,
                coords_online=self._s.geo_allow_coords_online,
                routing_provider=self._s.routing_provider,
                metrics=dict(sorted(self._metrics.items())),
            )

    def close(self) -> None:
        with self._lock:
            if self._client is not None:
                self._client.close()
                self._client = None

    def calls_left(self) -> int:
        """Số lượt gọi còn được dùng hôm nay: trần riêng của hệ thống và hạn mức còn lại của khóa."""
        with self._lock:
            self._roll_day()
            limit = self._s.geo_daily_limit
            left = limit - self._calls_today
            if self._quota_limit is not None and self._quota_remaining is not None:
                left = min(left, limit - (self._quota_limit - self._quota_remaining))
            if self._quota_remaining is not None:
                left = min(left, self._quota_remaining)
            return max(left, 0)

    # ------------------------------------------------------------ ma trận đường đi (định tuyến)
    def distance_matrix(
        self,
        origins: list[tuple[float, float]],
        destinations: list[tuple[float, float]],
        vehicle: str = "car",
    ) -> list[list[tuple[int, int] | None]]:
        """Một lượt Distance Matrix qua đủ các cổng, với ``has_coords=True`` (POL-007).

        Truy vấn đưa cho POL-007 chỉ mô tả kích thước ("ma trận 3×4 car"), không chứa tọa độ.
        Ném ``GeoUnavailableError`` (kèm ``kind``) nếu không gọi được. Không dùng bộ đệm: bộ đệm từng
        cặp điểm do ``cuunan.geo.matrix.GoongMatrix`` quản lý qua ``matrix_cache_*``.
        """
        if self.provider != "goong":
            raise GeoUnavailableError("Chưa bật dịch vụ bản đồ trực tuyến", "mode")
        query = f"ma trận {len(origins)}×{len(destinations)} {vehicle}"
        try:
            return self._live(
                "matrix",
                query,
                lambda c: c.distance_matrix(origins, destinations, vehicle),
                has_coords=True,
            )
        except _BlockedError as b:
            raise GeoUnavailableError(b.reason_vi, b.kind) from None

    def matrix_cache_get(self, query: str) -> Any | None:
        """Một cặp điểm trong bộ đệm (khóa băm; ``query`` = phương tiện + tọa độ đã làm tròn)."""
        if self._cache is None:
            return None
        hit = self._cache.get(GeoCache.key("matrix", self.provider, query))
        if hit is not None:
            self._bump("matrix_cache_pairs")
        return hit

    def matrix_cache_put(self, items: dict[str, Any]) -> None:
        if self._cache is not None and items:
            self._cache.put_many({GeoCache.key("matrix", self.provider, q): v for q, v in items.items()})

    # ------------------------------------------------------------ cổng gọi ra ngoài
    def _live(self, kind: str, query: str, fn: Callable[[GoongClient], T], *, has_coords: bool = False) -> T:
        """Một lượt gọi Goong sau đủ ba cổng. Ném ``_BlockedError`` (kèm lý do tiếng Việt) nếu không gọi."""
        ok, reason = self.configured()
        if not ok:
            self._bump("blocked_mode")
            raise _BlockedError(reason, "mode")
        with self._lock:
            block = self._runtime_block(self._clock())
            if block is not None:
                self._metrics[f"blocked_{block[0]}"] += 1
                raise _BlockedError(block[1], "breaker" if block[0] == "breaker" else "budget")
        decision = self._policy.check(
            ProposedAction(
                action="GOI_DICH_VU_BAN_DO",
                actor_kind=ActorKind.SYSTEM,
                actor_id=ACTOR_ID,
                payload={
                    "kind": kind,
                    "mode": self._s.mode.value,
                    "query": query,
                    "has_coords": has_coords,
                    "allow_degraded": self._s.geo_live_in_degraded,
                    "allow_coords": self._s.geo_allow_coords_online,
                },
            )
        )
        if not decision.allowed:
            self._bump("blocked_policy")
            raise _BlockedError("; ".join(decision.reasons_vi), "policy")
        with self._lock:
            if self._client is None:
                key = self._s.goong_api_key
                assert key is not None  # configured() đã kiểm
                self._client = GoongClient(
                    key, self._s.goong_base_url, self._s.geo_timeout_s, self._transport
                )
            client = self._client
            self._calls_today += 1  # giữ chỗ trước khi gọi để các luồng song song không vượt trần
        try:
            result = fn(client)
        except GoongError as err:
            with self._lock:
                self._record_failure(err)
            raise _BlockedError(err.message_vi, "error") from None
        with self._lock:
            self._fails, self._open_until = 0, None
            self._quota_remaining = client.quota_remaining
            self._quota_limit = client.quota_limit
            self._metrics["live_calls"] += 1
        return result

    def _record_failure(self, err: GoongError) -> None:
        self._metrics["live_errors"] += 1
        self._last_error = err.code
        self._quota_remaining = self._client.quota_remaining if self._client else self._quota_remaining
        threshold = self._s.geo_breaker_fails
        self._fails = max(self._fails + 1, threshold if err.fatal or err.rate_limited else 0)
        if self._fails >= threshold:
            self._open_until = self._clock() + timedelta(seconds=self._s.geo_breaker_cooldown_s)
            log.warning("ngắt mạch Goong %ss sau lỗi %s", self._s.geo_breaker_cooldown_s, err.code)

    def _cached(self, kind: str, query: str) -> Any | None:
        if self._cache is None:
            return None
        hit = self._cache.get(GeoCache.key(kind, self.provider, query))
        if hit is not None:
            self._bump("cache_hits")
        return hit

    def _store(self, kind: str, query: str, payload: Any) -> None:
        if self._cache is not None:
            self._cache.put(GeoCache.key(kind, self.provider, query), payload)

    # ------------------------------------------------------------ hậu xử lý kết quả
    def _in_area(self, lat: float, lon: float) -> bool:
        box = self._resolver.operating_bbox()
        if box is None:
            return in_vietnam(lat, lon)
        return box[0] <= lat <= box[2] and box[1] <= lon <= box[3]

    def _commune_radius(self, commune: str | None) -> int:
        if commune:
            for hit in self._resolver.search(commune, limit=5):
                if hit.old_ward is None and _plain(hit.ward) == _plain(commune):
                    return self._resolver.commune_radius_m(hit.ward_code) or COMMUNE_DEFAULT_M
        return COMMUNE_DEFAULT_M

    def _finish(
        self, cand: GeoCandidate, tokens: IncidentTokens | None, origin: tuple[float, float] | None
    ) -> GeoCandidate | None:
        if not self._in_area(cand.lat, cand.lon):
            return None
        changes: dict[str, Any] = {}
        if cand.resolution == LocationResolution.XA and cand.source != "local":
            changes["uncertainty_m"] = self._commune_radius(cand.commune_new)
        if tokens is not None and (tokens.commune or tokens.old_commune):
            new_ok = bool(
                cand.commune_new and tokens.commune and _plain(cand.commune_new) == _plain(tokens.commune)
            )
            old_ok = bool(
                cand.commune_old
                and tokens.old_commune
                and _plain(cand.commune_old) == _plain(tokens.old_commune)
            )
            if cand.commune_new or cand.commune_old:
                changes["in_commune"] = new_ok or old_ok
        if origin is not None:
            changes["distance_km"] = round(haversine_m(origin[0], origin[1], cand.lat, cand.lon) / 1000, 2)
        return cand.with_(**changes) if changes else cand

    def _local_candidate(self, hit: GazetteerHit) -> GeoCandidate:
        old = hit.old_ward is not None
        return GeoCandidate(
            lat=hit.lat,
            lon=hit.lon,
            label=f"Tâm {hit.label}" + (f", {hit.old_district}" if old and hit.old_district else ""),
            commune_new=_short(hit.ward, _NEW_TYPE),
            province=_short(hit.province, _PROV_TYPE),
            commune_old=_short(hit.old_ward, _OLD_TYPE),
            district_old=_short(hit.old_district, _OLD_TYPE),
            resolution=LocationResolution.XA,
            uncertainty_m=self._resolver.commune_radius_m(hit.ward_code) or COMMUNE_DEFAULT_M,
            source="local",
            provider="local",
            place_ref=hit.ref,
            old_label=", ".join(p for p in (hit.old_ward, hit.old_district, hit.old_province) if p) or None,
        )

    # ------------------------------------------------------------ gợi ý địa danh
    def suggest(self, q: str, limit: int = 8, *, live: bool = True) -> SuggestResult:
        """Gợi ý cho ô tìm địa chỉ: danh bạ cục bộ (luôn có) + Goong (khi được phép)."""
        q = " ".join(q.split())[:120]
        limit = max(1, min(limit, 15))
        local = [
            Suggestion(
                label=h.label,
                secondary=h.secondary,
                place_ref=h.ref,
                lat=h.lat,
                lon=h.lon,
                commune_new=_short(h.ward, _NEW_TYPE),
                province=_short(h.province, _PROV_TYPE),
                commune_old=_short(h.old_ward, _OLD_TYPE),
                source="local",
                provider="local",
                old_label=", ".join(p for p in (h.old_ward, h.old_district, h.old_province) if p) or None,
            )
            for h in self._resolver.search(q, limit)
        ]
        self._bump("local_results", len(local))
        remote: list[Suggestion] = []
        note: str | None = None
        live_used = False
        if live and self.provider == "goong" and len(q) >= MIN_LIVE_QUERY_CHARS:
            hit = self._cached("autocomplete", q)
            if hit is not None:
                remote = [Suggestion.from_dict(x) for x in hit]
            else:
                try:
                    remote = self._live("autocomplete", q, lambda c: c.autocomplete(q, limit=5))
                    live_used = True
                    self._store("autocomplete", q, [s.to_dict() for s in remote])
                except _BlockedError as b:
                    note = b.reason_vi
            remote = [s for s in remote if self._resolver.in_scope(s.province) or not s.province]
        elif not live:
            note = "Chỉ gợi ý từ danh bạ cục bộ"
        if remote:
            local = local[: max(limit - len(remote), limit // 2)]
        return SuggestResult(items=(local + remote)[:limit], live_used=live_used, note_vi=note)

    # ------------------------------------------------------------ tra một địa điểm
    def place(self, ref: str) -> GeoCandidate | None:
        """``local:<mã>`` (danh bạ) hoặc ``goong:<place_id>`` (bộ đệm, rồi Goong nếu được phép)."""
        if ref.startswith("local:"):
            hit = self._resolver.lookup(ref)
            return self._local_candidate(hit) if hit is not None else None
        if not ref.startswith("goong:") or self.provider != "goong":
            return None
        place_id = ref.removeprefix("goong:")
        cached = self._cached("detail", place_id)
        if cached is not None:
            cand = GeoCandidate.from_dict(cached) if cached else None
        else:
            try:
                cand = self._live("detail", place_id, lambda c: c.place_detail(place_id))
            except _BlockedError as b:
                raise GeoUnavailableError(b.reason_vi, b.kind) from None
            self._store("detail", place_id, cand.to_dict() if cand is not None else {})
        return self._finish(cand, None, None) if cand is not None else None

    # ------------------------------------------------------------ ứng viên cho một sự vụ
    def incident_tokens(self, location: Location, texts: list[str]) -> IncidentTokens:
        hamlets: list[str] = []
        for t in texts:
            for h in hamlet_tokens(t):
                if fold(h) not in {fold(x) for x in hamlets}:
                    hamlets.append(h)
        old = [p.strip() for p in (location.old_admin_text or "").split(",")]
        return IncidentTokens(
            hamlets=tuple(hamlets[:2]),
            commune=_short(location.commune_name, _NEW_TYPE),
            province=_short(location.province_name, _PROV_TYPE),
            old_commune=_short(old[0], _OLD_TYPE) if len(old) >= 1 and old[0] else None,
            old_district=_short(old[1], _OLD_TYPE) if len(old) >= 2 else None,
            commune_code=location.commune_code,
        )

    def candidates_for_incident(self, location: Location, texts: list[str]) -> CandidatesResult:
        """Ứng viên vị trí cho bàn trực. ``texts``: tin ĐÃ che SĐT của sự vụ (+ ô địa chỉ người dân gõ).

        Không gọi gì nếu không có tên thôn: tâm xã cục bộ đã có sẵn, gọi ra ngoài chỉ tốn hạn mức.
        """
        tokens = self.incident_tokens(location, texts)
        origin = (
            (location.lat, location.lon) if location.lat is not None and location.lon is not None else None
        )
        out = CandidatesResult(items=[])
        found: list[GeoCandidate] = []

        # 1) cục bộ: tâm xã mới và tâm xã cũ (nếu tin dùng tên cũ)
        if tokens.commune_code:
            refs = [f"local:{tokens.commune_code}"]
            if tokens.old_commune:
                refs.insert(0, f"local:{tokens.commune_code}:{fold(tokens.old_commune).replace(' ', '-')}")
            for ref in refs:
                if (hit := self._resolver.lookup(ref)) is not None:
                    found.append(self._local_candidate(hit))
        center = (found[-1].lat, found[-1].lon) if found else None  # tâm xã MỚI: dữ liệu công khai

        # 2) trực tuyến (hoặc bộ đệm): thôn → autocomplete → chi tiết; tọa độ → reverse (nếu cho phép)
        budget = MAX_LIVE_CALLS_PER_REQUEST

        def fetch(
            kind: str,
            query: str,
            fn: Callable[[GoongClient], Any],
            decode: Callable[[Any], T],
            encode: Callable[[T], Any],
            *,
            coords: bool = False,
        ) -> T | None:
            nonlocal budget
            out.query_sha256.append(_sha(f"{kind}|{query}"))
            cached = self._cached(kind, query)
            if cached is not None:
                out.cache_hits += 1
                return decode(cached)
            if budget <= 0:
                return None
            try:
                budget -= 1
                value = self._live(kind, query, fn, has_coords=coords)
            except _BlockedError as b:
                out.note_vi = out.note_vi or b.reason_vi
                return None
            out.live_calls += 1
            self._store(kind, query, encode(value))
            return value

        if self.provider == "goong" and tokens.commune and tokens.hamlets:
            queries = [f"{h}, {tokens.commune}, {tokens.province or ''}".strip(", ") for h in tokens.hamlets]
            if tokens.old_commune and tokens.old_district:
                queries += [f"{h}, {tokens.old_commune}, {tokens.old_district}" for h in tokens.hamlets[:1]]
            for query in queries:
                preds = fetch(
                    "autocomplete",
                    query,
                    lambda c, q=query: c.autocomplete(
                        q, near=center, limit=5, radius_km=30 if center else None
                    ),
                    lambda raw: [Suggestion.from_dict(x) for x in raw],
                    lambda v: [s.to_dict() for s in v],
                )
                preds = [p for p in preds or [] if self._resolver.in_scope(p.province) or not p.province]
                if not preds:
                    continue
                hamlet = fold(query.split(",")[0])
                picks = [p for p in preds if p.place_ref and fold(p.label).endswith(hamlet)]
                picks.sort(key=lambda p: not self._matches_commune(p.commune_new, p.commune_old, tokens))
                for p in picks[:2]:
                    pid = (p.place_ref or "").removeprefix("goong:")
                    cand = fetch(
                        "detail",
                        pid,
                        lambda c, i=pid: c.place_detail(i),
                        lambda raw: GeoCandidate.from_dict(raw) if raw else None,
                        lambda v: v.to_dict() if v is not None else {},
                    )
                    if cand is not None:
                        found.append(cand)
                if any(
                    c.source != "local" and self._matches_commune(c.commune_new, c.commune_old, tokens)
                    for c in found
                ):
                    break  # đã có ứng viên đúng xã: không tốn thêm lượt cho truy vấn tên cũ
        if (
            self.provider == "goong"
            and origin is not None
            and location.resolution == LocationResolution.TOA_DO
            and self._s.geo_allow_coords_online
        ):
            lat, lon = round(origin[0], 4), round(origin[1], 4)  # ~11 m: đủ để gán nhãn, bớt chính xác
            rev = fetch(
                "reverse",
                f"{lat},{lon}",
                lambda c: c.reverse(lat, lon),
                lambda raw: [GeoCandidate.from_dict(x) for x in raw],
                lambda v: [c.to_dict() for c in v],
                coords=True,
            )
            found.extend((rev or [])[:1])

        # 3) hậu xử lý: loại ngoài địa bàn, cờ nhất quán, khoảng cách, bỏ trùng, xếp hạng
        seen: set[tuple[float, float]] = set()
        for cand in found:
            done = self._finish(cand, tokens, origin)
            if done is None:
                self._bump("dropped_out_of_area")
                continue
            key = (round(done.lat, 4), round(done.lon, 4))
            if key in seen:
                continue
            seen.add(key)
            out.items.append(done)
        out.items.sort(
            key=lambda c: (
                c.in_commune is False,
                c.source == "local",
                _RES_RANK[c.resolution],
                c.uncertainty_m,
                c.distance_km or 0.0,
            )
        )
        if not tokens.hamlets and self.provider == "goong" and out.note_vi is None:
            out.note_vi = "Tin không nêu tên thôn/xóm: chỉ có tâm xã từ danh bạ cục bộ"
        return out

    @staticmethod
    def _matches_commune(new: str | None, old: str | None, tokens: IncidentTokens) -> bool:
        return bool(
            (new and tokens.commune and _plain(new) == _plain(tokens.commune))
            or (old and tokens.old_commune and _plain(old) == _plain(tokens.old_commune))
        )


def build_geo_service(
    settings: Settings,
    policy: PolicyEngine,
    resolver: AdminResolver,
    transport: httpx.BaseTransport | None = None,
    clock: Callable[[], datetime] | None = None,
) -> GeoService:
    return GeoService(settings, policy, resolver, transport=transport, clock=clock)
