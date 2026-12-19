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
import math
import re
import threading
from collections import Counter
from collections.abc import Callable, Sequence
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
from cuunan.geo.online.goong import COMMUNE_DEFAULT_M, GoongClient, GoongError, valid_place_id
from cuunan.geo.ports import GeoCandidate, GeoStatus, Suggestion
from cuunan.nlp.normalize import PiiVault, fold, has_diacritics, redact_phones
from cuunan.policy import PolicyEngine
from cuunan.policy.pii_patterns import (
    EMAIL,
    HONORIFICS,
    MIDDLE_NAMES,
    MIDDLE_NAMES_ASCII,
    SURNAMES,
    SURNAMES_ASCII,
    full_name_at,
    has_person_name,
    has_phone_or_email,
    name_follows,
)

log = logging.getLogger(__name__)
T = TypeVar("T")

VN_TZ = timezone(timedelta(hours=7))  # Asia/Ho_Chi_Minh, không có giờ mùa hè
MAX_LIVE_CALLS_PER_REQUEST = 4
MIN_LIVE_QUERY_CHARS = 3
ACTOR_ID = "dich-vu-ban-do"
# Khi chỉ header hạn mức của khóa (X-RateLimit-*) chặn — không phải trần riêng — cho MỘT lượt thử lại sau
# khoảng này để làm mới header: Goong không công bố giờ đặt lại hạn mức, số cũ có thể đã hết hiệu lực.
QUOTA_PROBE_AFTER = timedelta(minutes=15)
OPERATOR_ONLY_VI = "Tra Goong trực tiếp chỉ dành cho bàn trực (cần vai Cán bộ trực xã hoặc Người chỉ huy)"
_RES_RANK = {
    LocationResolution.TOA_DO: 0,
    LocationResolution.SO_NHA: 1,
    LocationResolution.THON_TO: 2,
    LocationResolution.XA: 3,
    LocationResolution.KHONG_RO: 4,
}

# ------------------------------------------------------------------ tách thẻ địa danh (không mạng)
# (từ chỉ loại đã gấp, tên hiển thị chuẩn). "kp" và "khu phố" là một loại.
_HAMLET_MARKERS: tuple[tuple[tuple[str, ...], str], ...] = (
    (("to", "dan", "pho"), "Tổ dân phố"),
    (("khu", "pho"), "Khu phố"),
    (("thon",), "Thôn"),
    (("xom",), "Xóm"),
    (("buon",), "Buôn"),
    (("plei",), "Plei"),
    (("kp",), "Khu phố"),
    (("ap",), "Ấp"),
    (("lang",), "Làng"),
)
_NEED_CAPITAL = frozenset({"ap", "lang"})  # "áp thấp", "làng xóm": chỉ nhận khi tên viết hoa
_NOT_MARKER_AFTER = frozenset({"hang", "lang"})  # "hàng xóm", "làng xóm" không mở đầu tên xóm
# Tên thôn có chữ hầu hết 2 tiếng ("Mỹ Xuân", "Ea Kmar"), thêm được một số ở cuối ("Phú Hòa 1").
# Giới hạn 2 để tên riêng viết liền sau tên thôn ("thôn Mỹ Xuân Lan bị kẹt") không lọt ra ngoài.
MAX_HAMLET_WORDS = 2
# Từ dừng VIẾT CÓ DẤU: tin có dấu thì so nguyên dạng chữ thường, nên "Thanh" ≠ "thành", "Tịnh" ≠ "tỉnh".
_STOP_VI = frozenset(
    {
        "xã", "phường", "thị", "trấn", "huyện", "quận", "tỉnh", "thành", "đặc",
        "khu", "thôn", "xóm", "ấp", "buôn", "làng", "tổ", "đường", "số", "hẻm", "ngõ", "kiệt",
        "ở", "tại", "có", "và", "nhà", "gần", "bên", "cạnh", "của", "đang", "bị", "nước", "cứu", "với",
        "ơi", "đi", "lên", "ngập", "kẹt", "cần", "giúp", "liên", "hệ", "gọi", "người", "em", "bé", "già",
        "tuổi", "mái", "tôi", "mình", "chúng", "hộ", "dân", "đã", "đưa", "không", "kịp", "nhắn", "nói",
        "nào", "mấy", "hơn", "cho", "hỏi", "rồi", "còn", "hết", "nay", "thuộc", "cũ", "mới", "sát",
        "phía", "trên", "dưới", "trong", "ngoài", "qua", "chỗ", "lúc", "mẹ", "cha", "con", "vợ", "chồng",
        "đó", "này", "kia", "ấy", "tránh",
    }
)  # fmt: skip
_STOP_ABBREV = frozenset(
    {"x", "p", "tt", "tp", "h", "q", "kp", "tdp", "sdt", "sđt", "dt", "đt", "lh", "ko", "k"}
)
# Tin KHÔNG dấu: so dạng gấp (nhập nhằng hơn; thà cắt bớt tên thôn còn hơn gửi thừa chữ ra ngoài)
_STOP_ASCII = frozenset(fold(w) for w in _STOP_VI) | _STOP_ABBREV
# "tinh"/"thanh" không dấu là "tỉnh"/"thành phố" chỉ khi đứng SAU tên thôn và có một tên khác theo sau
# ("thon my xuan tinh phu yen"); cuối tên thôn thì là "Tịnh"/"Thanh" ("thon canh tinh xa hoa thinh").
_SOFT_ASCII = frozenset({"tinh", "thanh"})
# Tiếng đầu tên thôn hay gặp mà dạng gấp trùng từ dừng ("canh" ← "cạnh", "ben" ← "bên"): tin không
# dấu thì ở vị trí đầu tên vẫn nhận ("thon canh tinh", "xom ben do").
_NAME_START_ASCII = _SOFT_ASCII | frozenset(
    {"canh", "ben", "gia", "minh", "mai", "cua", "dan", "ho", "co", "can", "moi", "sat", "qua", "con", "cho"}
)
_TOKEN = re.compile(r"\w+|[^\w\s]")
_NEW_TYPE = re.compile(r"^(xã|phường|thị trấn|đặc khu)\s+", re.I)
_OLD_TYPE = re.compile(r"^(xã|phường|thị trấn|huyện|quận|thị xã|thành phố|tỉnh)\s+", re.I)
_PROV_TYPE = re.compile(r"^(tỉnh|thành phố)\s+", re.I)


def mask_contacts(text: str) -> str:
    """Che SĐT (bằng bộ che của ``cuunan.nlp``) và email trước mọi bước tách thẻ."""
    masked, _ = redact_phones(text, PiiVault())
    return EMAIL.sub("[EMAIL]", masked)


def strip_person_names(text: str) -> str:
    """Gỡ tên người trước khi tách thẻ — tên người không được rời máy.

    * danh xưng + tên: "bà Nguyễn Thị Lan" → "bà …", "bà lan" → "bà …";
    * họ tên đầy đủ không danh xưng: "Lê Văn Tám" → "…".
    """
    words = text.split()
    out: list[str] = []
    i = 0
    while i < len(words):
        w = words[i]
        if full_name_at(words, i):
            j = i + 3
            while (
                j < len(words) and j - i < 5 and words[j - 1][-1:] not in ",.;:!?)" and words[j][:1].isupper()
            ):
                j += 1
            out.append("…" + (words[j - 1][-1:] if words[j - 1][-1:] in ",.;:!?)" else ""))
            i = j
            continue
        out.append(w)
        bare = w.strip(".,;:!?()[]\"'").lower()
        if bare in HONORIFICS and w[-1:] not in ",.;:!?)":
            j = i + 1
            while j < len(words) and j - i <= 4 and name_follows(w, words[j]):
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


@dataclass(frozen=True, slots=True)
class HamletToken:
    """Một thẻ thôn/xóm: từ chỉ loại chuẩn ("Thôn", "Khu phố") + tên ("Mỹ Xuân", "2")."""

    marker: str
    name: str

    @property
    def numbered(self) -> bool:
        return self.name.isdigit()

    @property
    def text(self) -> str:
        """Chuỗi đưa vào truy vấn: thôn đánh số giữ từ chỉ loại ("Thôn 2"), thôn có tên chỉ lấy tên."""
        return f"{self.marker} {self.name}" if self.numbered else self.name

    def matches(self, label: str) -> bool:
        """Nhãn gợi ý (``main_text`` của Goong) có đúng thôn này không: so NGUYÊN TỪ sau khi gấp.

        "thôn 2" không khớp "Thôn 12", "Thôn 22" hay "Khu phố 2"; "Mỹ Xuân" khớp "Mỹ Xuân" và
        "Thôn Mỹ Xuân" nhưng không khớp "Mỹ Xuân 1".
        """
        words = _TOKEN.findall(fold(label))
        marker, rest = _split_marker(words)
        if self.numbered:
            return (
                marker == self.marker
                and len(rest) == 1
                and rest[0].isdigit()
                and int(rest[0]) == int(self.name)
            )
        return rest == fold(self.name).split()


def _split_marker(folded_words: list[str]) -> tuple[str | None, list[str]]:
    for key, display in _HAMLET_MARKERS:
        if tuple(folded_words[: len(key)]) == key:
            return display, folded_words[len(key) :]
    return None, folded_words


def _letters(text: str) -> int:
    return sum(ch.isalpha() for ch in text)


def hamlet_tokens(text: str, max_tokens: int = 2, stop_names: Sequence[str] = ()) -> list[HamletToken]:
    """Tên thôn/xóm/buôn/khu phố viết sau từ chỉ loại ("thôn Mỹ Xuân" → Thôn "Mỹ Xuân").

    An toàn trước hết — tên người không được lọt vào thẻ:

    * gỡ SĐT/email và tên người trước (``mask_contacts``, ``strip_person_names``);
    * dừng ở danh xưng, ở họ phổ biến (Nguyễn, Trần, Lê...), ở tên đệm Văn/Thị và ở từ đứng ngay
      trước Văn/Thị; tối đa ``MAX_HAMLET_WORDS`` tiếng (+ một số ở cuối);
    * thôn đánh số dừng ngay sau số ("thôn 2 hoa thinh" → Thôn "2");
    * dừng ở tên xã/tỉnh đã biết (``stop_names``, ví dụ "Hòa Thịnh") khi chúng đứng sau tên thôn;
    * tin có dấu so từ dừng nguyên dạng có dấu ("Thanh Bình", "Canh Tịnh" giữ nguyên); tin không dấu
      so dạng gấp.
    """
    clean = strip_person_names(mask_contacts(text))
    toks = _TOKEN.findall(clean)
    folded = [fold(t) for t in toks]
    accented = has_diacritics(clean)
    stops = [tuple(fold(n).split()) for n in stop_names if n and fold(n).strip()]
    found: list[HamletToken] = []
    seen: set[tuple[str, str]] = set()
    i = 0
    while i < len(toks) and len(found) < max_tokens:
        hit = next(((k, d) for k, d in _HAMLET_MARKERS if tuple(folded[i : i + len(k)]) == k), None)
        if hit is None or (hit[0] == ("xom",) and i > 0 and folded[i - 1] in _NOT_MARKER_AFTER):
            i += 1
            continue
        key, display = hit
        j = i + len(key)
        words = _name_words(toks, folded, j, accented, stops)
        j += len(words)
        name = " ".join(words)
        ok = (
            bool(words)
            and (words[0].isdigit() or _letters(name) >= 3)
            and not (key[0] in _NEED_CAPITAL and not (words[0][:1].isupper() or words[0].isdigit()))
            and not has_phone_or_email(name)
            and not has_person_name(name)
        )
        tok = HamletToken(display, name)
        ident = (display if tok.numbered else "", fold(name))
        if ok and ident not in seen:
            seen.add(ident)
            found.append(tok)
        i = max(j, i + 1)
    return found


def _name_words(
    toks: list[str], folded: list[str], j: int, accented: bool, stops: list[tuple[str, ...]]
) -> list[str]:
    """Các tiếng của tên thôn bắt đầu từ ``toks[j]`` (xem ``hamlet_tokens``)."""
    words: list[str] = []
    while j < len(toks):
        t, f = toks[j], folded[j]
        low = t.lower()
        pos = len(words)
        if not t[:1].isalnum():
            break
        if t.isdigit():
            if len(t) <= 3:
                words.append(t)  # số kết thúc tên thôn: "thôn 2", "Phú Hòa 1"
            break
        if any(ch.isdigit() for ch in t) or pos >= MAX_HAMLET_WORDS:
            break
        if pos > 0 and any(tuple(folded[j : j + len(s)]) == s for s in stops):
            break  # "thon my xuan hoa thinh": tên xã đã biết, không thuộc tên thôn
        if _is_stop(toks, folded, j, pos, accented) or low in HONORIFICS or f in HONORIFICS:
            break
        if low in SURNAMES or (f == low and f in SURNAMES_ASCII and (t[:1].isupper() or not accented)):
            break
        if pos > 0 and (low in MIDDLE_NAMES or (f == low and f in MIDDLE_NAMES_ASCII)):
            break
        if j + 1 < len(toks) and _is_middle_name(toks, folded, j + 1):
            break  # từ đứng trước Văn/Thị là họ (kể cả họ hiếm): "Đồng Lương Văn Tám" → "Đồng"
        words.append(t)
        j += 1
    return words


def _is_middle_name(toks: list[str], folded: list[str], k: int) -> bool:
    low, f = toks[k].lower(), folded[k]
    if not (low in MIDDLE_NAMES or (f == low and f in MIDDLE_NAMES_ASCII)):
        return False
    after = folded[k + 1] if k + 1 < len(folded) else ""
    return not (f == "thi" and after in {"tran", "xa"})  # "thị trấn", "thị xã"


def _is_stop(toks: list[str], folded: list[str], j: int, pos: int, accented: bool) -> bool:
    low, f = toks[j].lower(), folded[j]
    if low in _STOP_ABBREV:
        return True
    if accented:
        return low in _STOP_VI
    if f not in _STOP_ASCII:
        return False
    if pos == 0 and f in _NAME_START_ASCII:
        return False  # "thon thanh binh", "thon canh tinh": tên thôn, không phải "thành phố"/"cạnh"
    if f in _SOFT_ASCII:
        nxt = folded[j + 1] if j + 1 < len(folded) else ""
        return bool(nxt) and nxt[:1].isalnum() and nxt not in _STOP_ASCII
    return True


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
    hamlets: tuple[HamletToken, ...]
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
        mode: Callable[[], OperatingMode] | None = None,
    ) -> None:
        self._s = settings
        # Chế độ vận hành lúc chạy (F19): ``CommandCenter`` truyền chế độ hiện hành của ModeState, nên hạ xuống
        # OFFLINE là Goong ngừng ngay ở lượt kế tiếp. Không truyền (lệnh cuunan-geo-check, kiểm thử) thì theo cấu hình.
        self._mode: Callable[[], OperatingMode] = mode or (lambda: settings.mode)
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
        self._quota_seen_at: datetime | None = None  # lúc nhận header hạn mức gần nhất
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
        """Sang ngày mới (giờ Việt Nam): xóa bộ đếm và mọi số hạn mức của khóa từ hôm qua."""
        today = self._today()
        if today != self._day:
            self._day, self._calls_today = today, 0
            self._quota_remaining = self._quota_limit = self._quota_seen_at = None

    def configured(self) -> tuple[bool, str]:
        """Cổng cấu hình + chế độ (không xét ngắt mạch/hạn mức)."""
        s = self._s
        if s.geo_provider != "goong":
            return False, "Chưa bật dịch vụ bản đồ trực tuyến: chỉ dùng danh bạ địa danh cục bộ"
        if s.goong_api_key is None or not s.goong_api_key.get_secret_value().strip():
            return False, "Chưa đặt khóa Goong (CUUNAN_GOONG_API_KEY): chỉ dùng danh bạ cục bộ và bộ đệm"
        mode = self._mode()
        if mode == OperatingMode.OFFLINE:
            return False, "Chế độ OFFLINE: không gọi dịch vụ ngoài, dùng danh bạ cục bộ và bộ đệm"
        if mode == OperatingMode.DEGRADED and not s.geo_live_in_degraded:
            return (
                False,
                "Chế độ DEGRADED: chỉ dùng bộ đệm (đặt CUUNAN_GEO_LIVE_IN_DEGRADED=true để gọi trực tiếp)",
            )
        return True, f"Đang dùng Goong trực tiếp (chế độ {mode.value})"

    def _used_by_key(self) -> int:
        if self._quota_limit is not None and self._quota_remaining is not None:
            return self._quota_limit - self._quota_remaining
        return 0

    def _key_quota_blocks(self, now: datetime) -> bool:
        """Header hạn mức của khóa đang chặn (đã dùng ≥ trần, hoặc còn 0) và chưa tới lúc thử lại."""
        limit = self._s.geo_daily_limit
        if not (self._used_by_key() >= limit or self._quota_remaining == 0):
            return False
        return self._quota_seen_at is None or now - self._quota_seen_at < QUOTA_PROBE_AFTER

    def _runtime_block(self, now: datetime, *, probe: bool = False) -> tuple[str, str] | None:
        """(loại, lý do) nếu đang ngắt mạch hoặc hết lượt hôm nay. Gọi trong ``self._lock``.

        ``probe=True`` (chỉ ``_live``): khi header hạn mức đã cũ quá ``QUOTA_PROBE_AFTER``, lượt này được
        đi để làm mới header, và giữ chỗ thử lại cho riêng nó (các luồng khác vẫn bị chặn).
        """
        self._roll_day()
        if self._open_until is not None and now < self._open_until:
            minutes = max(1, math.ceil((self._open_until - now).total_seconds() / 60))
            return (
                "breaker",
                f"Tạm ngừng gọi Goong thêm khoảng {minutes} phút (theo đồng hồ thực) sau "
                f"{self._fails} lỗi liên tiếp ({self._last_error})",
            )
        limit = self._s.geo_daily_limit
        if self._calls_today >= limit:
            return "budget", f"Đã chạm trần {limit} lượt gọi Goong hôm nay: dùng danh bạ cục bộ và bộ đệm"
        if self._used_by_key() >= limit or self._quota_remaining == 0:
            if self._key_quota_blocks(now):
                used = (
                    f"{self._used_by_key()}/{self._quota_limit}" if self._quota_limit is not None else "hết"
                )
                return (
                    "budget",
                    f"Khóa Goong báo đã dùng {used} lượt hôm nay (trần riêng {limit}): dùng danh bạ cục bộ "
                    "và bộ đệm, thử lại sau ít phút",
                )
            if probe:
                self._quota_seen_at = now  # giữ chỗ: chỉ một lượt thử lại trong mỗi khoảng chờ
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
                mode=self._mode().value,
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
            stale = (
                self._quota_seen_at is not None and self._clock() - self._quota_seen_at >= QUOTA_PROBE_AFTER
            )
            if not stale:  # header cũ: lượt gọi tới sẽ làm mới, đừng chặn theo số cũ
                left = min(left, limit - self._used_by_key())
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
    def _live(
        self,
        kind: str,
        query: str,
        fn: Callable[[GoongClient], T],
        *,
        has_coords: bool = False,
        record: bool = True,
    ) -> T:
        """Một lượt gọi Goong sau đủ các cổng. Ném ``_BlockedError`` (kèm lý do tiếng Việt) nếu không gọi.

        Kiểm ngắt mạch/hạn mức và giữ chỗ một lượt trong CÙNG một khóa, để các luồng song song không
        vượt trần; POL-007 từ chối hoặc lỗi phát hiện trên máy (chưa gửi gì) thì trả lại lượt đã giữ.
        ``record=False``: POL-007 chặn thì không ghi nhật ký (ô gợi ý theo phím gõ), chỉ đếm metrics.
        """
        ok, reason = self.configured()
        if not ok:
            self._bump("blocked_mode")
            raise _BlockedError(reason, "mode")
        with self._lock:
            block = self._runtime_block(self._clock(), probe=True)
            if block is not None:
                self._metrics[f"blocked_{block[0]}"] += 1
                raise _BlockedError(block[1], "breaker" if block[0] == "breaker" else "budget")
            self._calls_today += 1
            day = self._day
        try:
            decision = self._policy.check(
                ProposedAction(
                    action="GOI_DICH_VU_BAN_DO",
                    actor_kind=ActorKind.SYSTEM,
                    actor_id=ACTOR_ID,
                    payload={
                        "kind": kind,
                        "mode": self._mode().value,
                        "query": query,
                        "has_coords": has_coords,
                        "allow_degraded": self._s.geo_live_in_degraded,
                        "allow_coords": self._s.geo_allow_coords_online,
                    },
                ),
                record=record,
            )
        except BaseException:
            self._refund(day)
            raise
        if not decision.allowed:
            self._refund(day)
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
        try:
            result = fn(client)
        except GoongError as err:
            if not err.sent:
                self._refund(day)
            else:
                with self._lock:
                    self._record_failure(err, client)
            raise _BlockedError(err.message_vi, "error") from None
        except Exception as exc:  # phản hồi lạ làm hỏng bước đọc: coi như BAD_RESPONSE, không làm sập API
            log.warning("goong %s: không đọc được phản hồi (%s)", kind, type(exc).__name__)
            err = GoongError("BAD_RESPONSE", None, "Goong trả về dữ liệu không đọc được")
            with self._lock:
                self._record_failure(err, client)
            raise _BlockedError(err.message_vi, "error") from None
        with self._lock:
            self._fails, self._open_until = 0, None
            self._take_quota(client)
            self._metrics["live_calls"] += 1
        return result

    def _refund(self, day: date) -> None:
        """Trả lại lượt đã giữ chỗ (chưa có yêu cầu nào tới Goong). Bỏ qua nếu đã sang ngày mới."""
        with self._lock:
            if self._day == day and self._calls_today > 0:
                self._calls_today -= 1

    def _take_quota(self, client: GoongClient) -> None:
        """Lấy header hạn mức của CHÍNH lượt vừa gọi (cùng luồng). Gọi trong ``self._lock``."""
        remaining, limit = client.last_quota()
        if remaining is None and limit is None:
            return  # lượt này không có phản hồi (mất mạng, quá giờ): giữ nguyên, không lấy số cũ
        if remaining is not None:
            self._quota_remaining = remaining
        if limit is not None:
            self._quota_limit = limit
        self._quota_seen_at = self._clock()

    def _record_failure(self, err: GoongError, client: GoongClient) -> None:
        self._metrics["live_errors"] += 1
        self._last_error = err.code
        self._take_quota(client)
        if not err.trips_breaker:
            return  # lỗi của riêng yêu cầu này (mã địa điểm lạ...): Goong vẫn trả lời bình thường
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
                    remote = self._live("autocomplete", q, lambda c: c.autocomplete(q, limit=5), record=False)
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
    def place(self, ref: str, *, live: bool = True) -> GeoCandidate | None:
        """``local:<mã>`` (danh bạ) hoặc ``goong:<place_id>`` (bộ đệm, rồi Goong nếu được phép).

        Mã Goong sai dạng → ``None`` (không tốn lượt, không tính vào ngắt mạch). ``live=False``: chỉ
        bộ đệm; không có thì ``GeoUnavailableError`` (API dùng khi yêu cầu không có danh tính người trực).
        """
        if ref.startswith("local:"):
            hit = self._resolver.lookup(ref)
            return self._local_candidate(hit) if hit is not None else None
        if not ref.startswith("goong:") or self.provider != "goong":
            return None
        place_id = ref.removeprefix("goong:")
        if not valid_place_id(place_id):
            return None
        cached = self._cached("detail", place_id)
        if cached is not None:
            cand = GeoCandidate.from_dict(cached) if cached else None
        elif not live:
            raise GeoUnavailableError(OPERATOR_ONLY_VI, "mode")
        else:
            try:
                cand = self._live("detail", place_id, lambda c: c.place_detail(place_id))
            except _BlockedError as b:
                raise GeoUnavailableError(b.reason_vi, b.kind) from None
            self._store("detail", place_id, cand.to_dict() if cand is not None else {})
        return self._finish(cand, None, None) if cand is not None else None

    # ------------------------------------------------------------ ứng viên cho một sự vụ
    def incident_tokens(self, location: Location, texts: list[str]) -> IncidentTokens:
        old = [p.strip() for p in (location.old_admin_text or "").split(",")]
        commune = _short(location.commune_name, _NEW_TYPE)
        province = _short(location.province_name, _PROV_TYPE)
        old_commune = _short(old[0], _OLD_TYPE) if len(old) >= 1 and old[0] else None
        old_district = _short(old[1], _OLD_TYPE) if len(old) >= 2 else None
        stop_names = [n for n in (commune, province, old_commune, old_district) if n]
        hamlets: list[HamletToken] = []
        for t in texts:
            for h in hamlet_tokens(t, stop_names=stop_names):
                if all(h.text.lower() != x.text.lower() and fold(h.text) != fold(x.text) for x in hamlets):
                    hamlets.append(h)
        return IncidentTokens(
            hamlets=tuple(hamlets[:2]),
            commune=commune,
            province=province,
            old_commune=old_commune,
            old_district=old_district,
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
            queries = [
                (h, f"{h.text}, {tokens.commune}, {tokens.province or ''}".strip(", "))
                for h in tokens.hamlets
            ]
            if tokens.old_commune and tokens.old_district:
                queries += [
                    (h, f"{h.text}, {tokens.old_commune}, {tokens.old_district}") for h in tokens.hamlets[:1]
                ]
            for hamlet, query in queries:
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
                picks = [p for p in preds if p.place_ref and hamlet.matches(p.label)]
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
    mode: Callable[[], OperatingMode] | None = None,
) -> GeoService:
    return GeoService(settings, policy, resolver, transport=transport, clock=clock, mode=mode)
