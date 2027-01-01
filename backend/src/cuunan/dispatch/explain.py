"""Lời diễn giải của phương án điều động (F14 US5: T032, T033; FR-016).

Bộ giải đã quyết xong; ở đây chỉ viết vài câu cho người chỉ huy đọc. Không hàm nào nhận hay trả lệnh để sửa.

- Câu theo mẫu (nhãn ``rules``) luôn có và là lời được dùng khi không có mô hình. Mỗi câu là một điều đọc được từ phương
  án; "sớm nhất trong các đội đang rảnh" chỉ viết sau khi tính lại thời gian của mọi đội đang rảnh.
- Mô hình (nếu có cấu hình) nhận mã, mức, số người, phương tiện, phút và lý do; không nhận tên đội, tên xã, tọa độ, mã
  phiếu, văn tin. Mô hình ngoài máy chỉ được gọi khi không OFFLINE và sau POL-003.
- Văn của mô hình qua ``gate_explanation``: chỉ nhắc mã có trong phương án, đúng cặp đội và sự vụ, đúng số và mức, chỉ
  dùng từ trong ``ALLOWED_WORDS``, không bỏ sót P1 chưa có đội. Sai một điều thì bỏ cả văn, dùng câu theo mẫu. Bộ kiểm
  chặt có chủ ý: thà dùng mẫu.
- Khi đang đánh giá độc lập (F13) và phương án có sự vụ còn che, lời không nêu mức nào và không hỏi mô hình.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from cuunan.config import OperatingMode
from cuunan.dispatch.handover import HAZARD_VI, VULNERABLE_VI
from cuunan.dispatch.matrix import RoadTable
from cuunan.dispatch.solver import UNASSIGNED_REASON_VI, order_for
from cuunan.domain.enums import Hazard, Priority, ResultSource, TeamStatus, UnassignedReason
from cuunan.domain.models import Assignment, DispatchPlan, Incident, PlanExplanation, Team
from cuunan.policy.pii_patterns import has_person_name, has_phone_or_email
from cuunan.reports.rewrite import TextWriter, call_with_timeout

EXPLAIN_PROMPT_VERSION = "dispatch-explain-2026.12.24.2"
# [Mục tiêu] Hỏi nơi chạy của Ollama rồi mới gọi, mỗi bước tối đa ngần này: phương án vẫn ra trong 10 giây (AC-F14-01)
EXPLAIN_TIMEOUT_S = 4.0
MAX_TEXT_CHARS = 800
READABLE_CHARS = 600  # câu theo mẫu dài hơn thì kể bớt lệnh: bảng lệnh đã nằm ngay bên cạnh
FAR_FROM_ROAD_M = 500  # xe dừng xa nơi cần tới hơn mức này thì phải nói; khớp ``web/src/lib/plans.ts``
SHOWN = 3  # số lệnh, số P1 chưa có đội được kể từng cái; phần còn lại chỉ đếm
CLOSING = "Thời gian là ước tính. Người chỉ huy quyết định."
LEFT_OUT = "Chưa kể sự vụ khác chưa có đội, như sự vụ chưa rõ vị trí, chờ xem lại hoặc ở phương án khác."
CHANGED_NOTE = "Lời của bản máy đề xuất, trước khi người chỉ huy sửa: "

# Ngoài mã, số, P1, P2, "chưa có đội" và lý do có sẵn, văn của mô hình chỉ được ghép từ các từ này. Danh sách chặn thì
# luôn sót: "nước đang dâng", "hãy duyệt ngay", một tên người viết trần đều không có dấu hiệu gì để bắt.
_WORDS = (
    "phương án có máy đề xuất lệnh cho đội sự vụ mức người phút khoảng đi tới đến nơi sau trước cùng và với vì là đây "
    "giữ đang chờ xem lại còn"
)
ALLOWED_WORDS = frozenset(_WORDS.split())

SYSTEM_PROMPT = (
    "Bạn viết lời diễn giải ngắn bằng tiếng Việt có dấu cho phương án điều động cứu hộ đã được bộ giải tính sẵn.\n"
    "- KHÔNG đổi, thêm hay bỏ lệnh. Đây là đề xuất: không viết là đã duyệt, đã giao hay đã xuất phát.\n"
    "- Gọi sự vụ và đội bằng đúng mã trong đầu vào. Không viết tên đội, địa danh, tên người, số điện thoại, tọa độ.\n"
    "- Mỗi câu chỉ nói về một sự vụ và mức của chính nó. Câu có mã đội thì phải có mã sự vụ của đội đó.\n"
    "- Số phút là của `team_id`: câu nhắc đội trong `support_team_ids` thì không nêu số phút.\n"
    "- Mọi số viết bằng chữ số và lấy từ đầu vào.\n"
    '- Sự vụ trong `waiting` viết là "chưa có đội". Phải nhắc mọi P1 trong `waiting` và mọi sự vụ trong `held`.\n'
    '- Sự vụ trong `held` viết là "giữ <mã đội> cho <mã sự vụ> đang chờ người xem lại".\n'
    "- Không nêu nguyên nhân, lời khuyên hay việc phải làm. Ngoài mã, số, P1, P2 và `reason`, chỉ dùng các từ: "
    f"{_WORDS}.\n"
    '- Tối đa 6 câu. Trả về DUY NHẤT một đối tượng JSON: {"text_vi": "...", "cited_ids": [mọi mã đã nhắc]}.'
)


# ------------------------------------------------------------------ dữ kiện đọc từ phương án
@dataclass(frozen=True, slots=True)
class OrderFact:
    incident_id: str
    team_id: str
    team: str
    mode: str
    priority: Priority
    place: str | None
    people: int | None
    eta_minutes: int
    stop: int  # điểm dừng thứ mấy của đội trong phương án
    capacity: int
    over_capacity: bool
    support: tuple[tuple[str, str, int], ...]  # (mã, tên, số phút tới nơi) của đội đi cùng
    no_seat: int  # số người vẫn chưa có chỗ dù đã có đội đi cùng
    earliest: bool
    access_point_only: bool
    crosses_closure: bool
    crosses_drawn: bool
    off_road_m: int


@dataclass(frozen=True, slots=True)
class WaitFact:
    incident_id: str
    priority: Priority
    place: str | None
    people: int | None
    reason: UnassignedReason


@dataclass(frozen=True, slots=True)
class HeldFact:
    incident_id: str
    place: str | None
    people: int | None
    team_id: str
    team: str


@dataclass(frozen=True, slots=True)
class PlanFacts:
    """Mọi điều lời diễn giải được nói. Chụp dưới khóa kho, dùng ngoài khóa."""

    orders: tuple[OrderFact, ...]  # P1 trước, rồi theo thời gian tới
    waiting: tuple[WaitFact, ...]
    held: tuple[HeldFact, ...]
    levels_hidden: bool = False
    left_out: bool = False  # còn sự vụ chưa có đội không nằm trong phương án (chưa rõ vị trí, chờ xem lại...)


def _place(inc: Incident) -> str | None:
    """ "Xã Hòa Thịnh" → "xã Hòa Thịnh" (đứng giữa câu)."""
    name = (inc.location.commune_name or "").strip()
    return name[0].lower() + name[1:] if name else None


def _team_name(team: Team | None, team_id: str) -> str:
    """Tên hiển thị, bỏ nhãn "(TỔNG HỢP)" như ``teamDisplayName`` của bàn trực."""
    name = re.sub(r"\s*\(tổng hợp\)", "", team.name, flags=re.IGNORECASE).strip() if team else ""
    return name or team_id


def _mid(name: str) -> str:
    """Tên đội đứng giữa câu: "Đội ca nô Tuy Hòa" → "đội ca nô Tuy Hòa"."""
    return name[0].lower() + name[1:] if name.split()[0] in {"Đội", "Tổ", "Nhóm"} else name


def _minutes(eta: float) -> int:
    return max(1, int(eta + 0.5))  # làm tròn như số phút trên tờ lệnh


def _is_earliest(order: Assignment, inc: Incident, free: Sequence[Team], road: RoadTable | None) -> bool:
    others = [t for t in free if t.team_id != order.team_id]
    return bool(others) and all(order_for(inc, t, road).eta_minutes >= order.eta_minutes for t in others)


def plan_facts(
    plan: DispatchPlan,
    incidents: Mapping[str, Incident],
    teams: Mapping[str, Team],
    *,
    reserved: Mapping[str, str] | None = None,
    hidden: Collection[str] = (),
    free: Sequence[Team] = (),
    road: RoadTable | None = None,
    left_out: bool = False,
) -> PlanFacts:
    """``reserved``: đội giữ cho từng P1 chờ người xem lại. ``hidden``: sự vụ còn che mức (F13). ``free``: mọi đội
    đang rảnh, kể cả đội đang giữ cho việc khác; để trống khi thời gian lấy từ nguồn mà ``order_for`` không tính lại được
    (tuyến tránh ngập, Goong). ``left_out``: còn sự vụ P1, P2 chưa có đội mà phương án này không xét."""

    def level(iid: str) -> Priority:
        triage = incidents[iid].triage
        return triage.category if triage is not None else Priority.P2

    available = [t for t in free if t.status == TeamStatus.SAN_SANG]
    support: dict[str, list[tuple[str, str, int]]] = {}
    carried: Counter[str] = Counter()
    for a in plan.support_assignments:
        name = _team_name(teams.get(a.team_id), a.team_id)
        support.setdefault(a.incident_id, []).append((a.team_id, name, _minutes(a.eta_minutes)))
        carried[a.incident_id] += a.people_carried or 0
    stops: Counter[str] = Counter()
    rows: list[tuple[Assignment, int]] = []
    for a in sorted(plan.assignments, key=lambda a: a.eta_minutes):
        stops[a.team_id] += 1
        rows.append((a, stops[a.team_id]))
    any_hidden = bool(set(hidden))
    if not any_hidden:
        rows.sort(key=lambda r: level(r[0].incident_id) != Priority.P1)
    orders = [
        OrderFact(
            incident_id=a.incident_id,
            team_id=a.team_id,
            team=_team_name(teams.get(a.team_id), a.team_id),
            mode=a.mode.value,
            priority=level(a.incident_id),
            place=_place(incidents[a.incident_id]),
            people=a.people_total,
            eta_minutes=_minutes(a.eta_minutes),
            stop=stop,
            capacity=teams[a.team_id].capacity if a.team_id in teams else 0,
            over_capacity=a.capacity_warning is not None,
            support=tuple(support.get(a.incident_id, ())),
            no_seat=max(0, (a.people_total or 0) - (a.people_carried or 0) - carried[a.incident_id])
            if a.incident_id in support
            else 0,
            earliest=n < SHOWN and stop == 1 and _is_earliest(a, incidents[a.incident_id], available, road),
            access_point_only=a.access_point_only,
            crosses_closure=a.crosses_closure,
            crosses_drawn=a.crosses_drawn,
            off_road_m=a.off_road_m,
        )
        for n, (a, stop) in enumerate(rows)
    ]
    waiting = [
        WaitFact(
            iid,
            level(iid),
            _place(incidents[iid]),
            incidents[iid].people_count or None,
            plan.unassigned_reasons[iid],
        )
        for iid in plan.unassigned
    ]
    held = [
        HeldFact(
            iid,
            _place(incidents[iid]),
            incidents[iid].people_count or None,
            team_id,
            _team_name(teams.get(team_id), team_id),
        )
        for iid, team_id in (reserved or {}).items()
    ]
    return PlanFacts(tuple(orders), tuple(waiting), tuple(held), any_hidden, left_out)


# ------------------------------------------------------------------ câu theo mẫu
def _people(n: int | None) -> str:
    return f"{n} người" if n else "chưa rõ số người"


def _where(place: str | None) -> str:
    return f"ở {place}" if place else "chưa rõ xã"


def _incident_vi(level: Priority, place: str | None, people: int | None, hide: bool) -> str:
    return f"sự vụ{'' if hide else f' {level.value}'} {_where(place)} ({_people(people)})"


def _waiting_vi(rows: list[WaitFact], shown: int, label: str) -> tuple[str, list[str]]:
    """Kể nơi và số người của tối đa ``shown`` sự vụ. Cùng một lý do thì nói một lần; khác lý do thì ghi vào từng sự vụ
    được kể, hoặc đếm theo lý do khi không kể sự vụ nào."""
    listed, more = rows[:shown], len(rows) - len(rows[:shown])
    reasons = Counter(UNASSIGNED_REASON_VI[w.reason] for w in rows).most_common()
    text = f"Còn {len(rows)} sự vụ{label} chưa có đội"
    if len(reasons) == 1:
        text += f" ({reasons[0][0]})"
    elif not listed:
        text += f" ({'; '.join(f'{n} {reason}' for reason, n in reasons)})"
    if listed:
        each = [
            f"{_where(w.place)} ({_people(w.people)}"
            f"{'' if len(reasons) == 1 else f', {UNASSIGNED_REASON_VI[w.reason]}'})"
            for w in listed
        ]
        text += f": {', '.join(each).replace(', ở ', ', ')}{f' và {more} sự vụ khác' if more else ''}"
    return f"{text}.", [w.incident_id for w in listed]


def _order_vi(o: OrderFact, hide: bool) -> str:
    where = _incident_vi(o.priority, o.place, o.people, hide)
    first = f"{o.team} đi {where}" if o.stop == 1 else f"Sau đó {_mid(o.team)} đi tiếp {where}"
    text = f"{first}, tới nơi sau khoảng {o.eta_minutes} phút"
    text += ", sớm nhất trong các đội đang rảnh." if o.earliest else "."
    if o.support:
        helpers = "; ".join(f"{name} đi cùng, tới nơi sau khoảng {eta} phút" for _, name, eta in o.support)
        text += f" {helpers}{'.' if o.no_seat else ', để chở đủ người.'}"
        if o.no_seat:
            text += f" Vẫn còn {o.no_seat} người chưa có chỗ: cần thêm chuyến hoặc thêm đội."
    elif o.over_capacity:
        text += f" Sự vụ này đông hơn sức chở của đội ({o.capacity} người): cần thêm chuyến hoặc thêm đội."
    if o.access_point_only:
        text += " Xe chỉ tới được mép vùng ngập."
    elif o.crosses_drawn:
        text += " Đường thẳng tới đó cắt vùng chặn người trực vẽ, máy chưa tìm đường tránh: hỏi đội trước khi duyệt."
    elif o.crosses_closure:
        text += " Đường thẳng tới đó cắt vùng ngập nên có thể lâu hơn."
    if o.off_road_m >= FAR_FROM_ROAD_M:
        text += f" Xe không vào tới nơi: đường gần nhất còn cách {_km_vi(o.off_road_m)}."
    return text


def _km_vi(metres: int) -> str:
    return f"{metres} m" if metres < 1000 else f"{metres / 1000:.1f} km".replace(".", ",")


def _render(facts: PlanFacts, shown: int, shown_orders: int) -> tuple[str, list[str]]:
    hide = facts.levels_hidden
    if not (facts.orders or facts.waiting or facts.held):
        if facts.left_out:
            return f"Máy không đề xuất lệnh nào: chưa có sự vụ nào đủ điều kiện giao đội. {LEFT_OUT}", []
        return "Không có sự vụ P1 hoặc P2 nào đang chờ đội, nên máy không đề xuất lệnh nào.", []
    out: list[str] = []
    cited: list[str] = []
    if facts.orders:
        teams = {o.team_id for o in facts.orders} | {tid for o in facts.orders for tid, *_ in o.support}
        levels = Counter(o.priority.value for o in facts.orders)
        split = ", ".join(f"{levels[p]} sự vụ {p}" for p in sorted(levels))
        head = f"Máy đề xuất {len(facts.orders)} lệnh cho {len(teams)} đội"
        out.append(f"{head}." if hide else f"{head}: {split}.")
    else:
        out.append("Máy chưa đề xuất được lệnh nào.")

    # P1 chưa có đội đứng ngay sau câu đầu: đó là việc người chỉ huy phải lo trước
    urgent = [w for w in facts.waiting if hide or w.priority == Priority.P1]
    later = [w for w in facts.waiting if w not in urgent]
    if urgent:
        text, ids = _waiting_vi(urgent, shown, "" if hide else " P1")
        out.append(text)
        cited += ids
    for h in facts.held[:shown]:
        where = _incident_vi(Priority.P1, h.place, h.people, hide)
        out.append(f"Giữ {_mid(h.team)} cho {where} đang chờ người xem lại.")
        cited += [h.incident_id, h.team_id]
    if len(facts.held) > shown:
        more = len(facts.held) - shown
        out.append(f"Còn {more} sự vụ {'khác ' if shown else ''}đang chờ người xem lại đã có đội giữ sẵn.")
    for o in facts.orders[:shown_orders]:
        out.append(_order_vi(o, hide))
        cited += [o.incident_id, o.team_id, *(tid for tid, *_ in o.support)]
    if 0 < shown_orders < len(facts.orders):
        out.append(f"Còn {len(facts.orders) - shown_orders} lệnh khác trong danh sách.")
    if later:
        out.append(_waiting_vi(later, 0, " P2")[0])
    if facts.left_out:
        out.append(LEFT_OUT)
    if facts.orders:
        out.append(CLOSING)
    return " ".join(out), list(dict.fromkeys(cited))


def template_explanation(facts: PlanFacts) -> PlanExplanation:
    """Lời theo mẫu. Phương án lớn thì bớt phần kể từng lệnh trước, rồi tới P1 chưa có đội; không cắt ngang câu và không
    mất số tổng."""
    text, cited = "", []
    for shown, shown_orders in ((SHOWN, 3), (SHOWN, 2), (SHOWN, 1), (SHOWN, 0), (1, 0), (0, 0)):
        text, cited = _render(facts, shown, shown_orders)
        if len(text) <= READABLE_CHARS:
            break
    return PlanExplanation(text_vi=text, source=ResultSource.RULES, cited_ids=cited)


def after_changes(explanation: PlanExplanation) -> PlanExplanation:
    """Người chỉ huy đổi đội hoặc chỉ duyệt một phần: lời cũ nêu đội và số phút cũ, nên phải nói rõ là lời lúc đề xuất."""
    return explanation.model_copy(update={"text_vi": CHANGED_NOTE + explanation.text_vi})


# ------------------------------------------------------------------ mô hình
def model_input(facts: PlanFacts) -> str:
    """Đầu vào gửi mô hình: chỉ mã và số, không tên đội, xã, tọa độ, mã phiếu (T033)."""
    payload = {
        "orders": [
            {
                "incident_id": o.incident_id,
                "team_id": o.team_id,
                "priority": o.priority.value,
                "people": o.people,
                "mode": o.mode,
                "eta_minutes": o.eta_minutes,
                "stop": o.stop,
                "support_team_ids": [tid for tid, *_ in o.support],
                "over_capacity": o.over_capacity,
            }
            for o in facts.orders
        ],
        "waiting": [
            {
                "incident_id": w.incident_id,
                "priority": w.priority.value,
                "people": w.people,
                "reason": UNASSIGNED_REASON_VI[w.reason],
            }
            for w in facts.waiting
        ],
        "held": [{"incident_id": h.incident_id, "team_id": h.team_id} for h in facts.held],
    }
    return json.dumps(payload, ensure_ascii=False)


_FENCE = re.compile(r"\A```(?:json)?\s*(.*?)\s*```\Z", re.DOTALL)
_SENTENCE = re.compile(r"[.;!?\n]+")
_CODE_LIKE = re.compile(r"\w+(?:[-_]\w+)+|\b(?=\w*\d)(?=\w*[^\W\d])\w+\b")
_COUNT = re.compile(r"(?<![P\d])(\d+)\s*(?:(phút|người|lệnh|đội|sự vụ)(?:\s+(P[12])\b)?)?", re.IGNORECASE)
_LEVEL = re.compile(r"\bP\d\b")
_ODD_SIGN = re.compile(r"""[^\w\s.,;:!?()"'-]""")
_WORD_COUNT = re.compile(
    r"\b(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|chục|trăm|nửa|vài)\s+(?:phút|giờ|tiếng|người|lệnh|sự vụ)\b",
    re.IGNORECASE,
)
_NAMED = re.compile(
    r"\b(?:đội|tổ|xã|phường|thị trấn|thôn|xóm|buôn|ấp|huyện|tỉnh|sông)\s+(\w+)", re.IGNORECASE
)
_DONE = re.compile(
    r"\bđã\s+(?:được\s+)?(?:duyệt|giao|xuất phát|lên đường|tới|đến|cứu|điều|nhận)", re.IGNORECASE
)
_NO_TEAM = re.compile(r"(?:chưa|không|thiếu|chờ)\s+(?:có\s+|được\s+giao\s+)?đội", re.IGNORECASE)
_GROUPS = re.compile(
    "|".join(
        re.escape(label)
        for label in (
            *VULNERABLE_VI.values(),
            *(label for hazard, label in HAZARD_VI.items() if hazard != Hazard.KHAC),
        )
    ),
    re.IGNORECASE,
)


def _codes(ids: Iterable[str]) -> re.Pattern[str]:
    alternatives = "|".join(re.escape(i) for i in sorted(ids, key=len, reverse=True))
    return re.compile(rf"(?<![\w-])(?:{alternatives})(?![\w-])")


def _wrong_sentence(sentence: str, codes: re.Pattern[str], facts: PlanFacts) -> str | None:
    """Mã lý do khi một câu nói sai so với phương án; ``None`` nếu không thấy sai."""
    found = set(codes.findall(sentence))
    rest = codes.sub(" ", sentence)
    orders = {o.incident_id: o for o in facts.orders}
    waiting = {w.incident_id: w for w in facts.waiting}
    held = {h.incident_id: h for h in facts.held}
    incidents = found & (orders.keys() | waiting.keys() | held.keys())
    teams = found - incidents
    pairs = {(t, o.incident_id) for o in facts.orders for t in (o.team_id, *(tid for tid, *_ in o.support))}
    pairs |= {(h.team_id, h.incident_id) for h in facts.held}
    if any((t, i) not in pairs for t in teams for i in incidents) or (teams and not incidents):
        return "wrong_pair"
    says_no_team = _NO_TEAM.search(rest) is not None
    if any((i in waiting) != says_no_team for i in incidents):
        return "wrong_status"
    words = {w.lower() for w in re.findall(r"\w+", rest)}
    if bool(incidents & held.keys()) != ("giữ" in words) or ("xem" in words and "giữ" not in words):
        return "wrong_status"
    if len(incidents) > 1 and (incidents - waiting.keys() or _COUNT.search(rest)):
        return "many_incidents"  # số phút, số người hay thứ tự của sự vụ này dễ bị gán cho sự vụ kia
    if "trước" in words and any(i not in orders or orders[i].stop != 1 for i in incidents):
        return "wrong_order"

    levels = {orders[i].priority.value for i in incidents & orders.keys()}
    levels |= {waiting[i].priority.value for i in incidents & waiting.keys()}
    levels |= {Priority.P1.value} if incidents & held.keys() else set()
    said = set(_LEVEL.findall(rest))
    if not said <= {"P1", "P2"} or (incidents and said and said != levels):
        return "wrong_level"
    if any(token not in {"P1", "P2"} for token in _CODE_LIKE.findall(rest)):
        return "unknown_code"

    if _WORD_COUNT.search(rest):
        return "wrong_number"
    counts = _COUNT.findall(rest)
    if incidents:
        minutes = {orders[i].eta_minutes for i in incidents & orders.keys() if teams <= {orders[i].team_id}}
        people = {(orders.get(i) or waiting.get(i) or held[i]).people for i in incidents}
        allowed = {"phút": minutes, "người": people}
        right = all(int(n) in allowed.get(unit.lower(), ()) for n, unit, _ in counts)
    else:
        rows = facts.waiting if says_no_team else facts.orders
        totals = {
            "lệnh": len(facts.orders),
            "đội": len({t for t, i in pairs if i in orders}),
            **{f"sự vụ{p}": sum(p in ("", r.priority.value) for r in rows) for p in ("", "P1", "P2")},
        }
        right = all(totals.get(unit.lower() + level) == int(n) for n, unit, level in counts)
        # "2 sự vụ là P1": mức đứng rời thì số đi trước nó chưa được đối chiếu với mức đó
        right = (
            right
            and bool(counts or not says_no_team)
            and not (counts and _LEVEL.search(_COUNT.sub(" ", rest)))
        )
    if not right:
        return "wrong_number"

    reasons = {UNASSIGNED_REASON_VI[waiting[i].reason] for i in incidents & waiting.keys()}
    if len(reasons) == 1:
        rest = re.sub(rf"(?:vì\s+)?{re.escape(reasons.pop())}", " ", rest, flags=re.IGNORECASE)
    rest = _NO_TEAM.sub(lambda m: m.group() if m.group().lower().startswith("thiếu") else " ", rest)
    left = {w.lower() for w in re.findall(r"\w+", _COUNT.sub(" ", rest))} - {"p1", "p2"}
    if left - ALLOWED_WORDS or _ODD_SIGN.search(rest) or (says_no_team and "vì" in left):
        return "unknown_word"
    return None


def gate_explanation(
    facts: PlanFacts, reply: str, *, model: str, source: ResultSource = ResultSource.LIVE
) -> tuple[PlanExplanation, str | None]:
    """Kiểm văn của mô hình. Trả (lời dùng được, ``None``) hoặc (câu theo mẫu, mã lý do ngắn, không chép văn)."""
    fallback = template_explanation(facts)
    fenced = _FENCE.match(reply.strip())
    try:
        data: Any = json.loads(fenced.group(1) if fenced else reply)
    except json.JSONDecodeError:
        return fallback, "schema"
    if not isinstance(data, dict) or set(data) != {"text_vi", "cited_ids"}:
        return fallback, "schema"
    text, cited = data["text_vi"], data["cited_ids"]
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT_CHARS:
        return fallback, "schema"
    if not isinstance(cited, list) or not cited or not all(isinstance(c, str) for c in cited):
        return fallback, "schema"

    names = {o.team_id: o.team for o in facts.orders}
    names |= {tid: name for o in facts.orders for tid, name, _ in o.support}
    names |= {h.team_id: h.team for h in facts.held}
    for row in (*facts.orders, *facts.waiting):
        names[row.incident_id] = _incident_vi(row.priority, row.place, row.people, hide=False)
    for h in facts.held:
        names[h.incident_id] = _incident_vi(Priority.P1, h.place, h.people, hide=False)
    names = {code: _mid(name) for code, name in names.items()}
    if not names:
        return fallback, "unknown_code"
    codes = _codes(names)
    in_text = set(codes.findall(text))
    if not set(cited) <= names.keys():
        return fallback, "unknown_code"
    if set(cited) != in_text:
        return fallback, "citation_mismatch"

    rest = codes.sub(" ", text)
    if has_phone_or_email(rest) or has_person_name(rest):
        return fallback, "pii_detected"
    if any(w[0].isupper() or w[0].isdigit() or w.lower() == "số" for w in _NAMED.findall(rest)):
        return fallback, "unknown_name"
    if _DONE.search(rest) or _GROUPS.search(rest):
        return fallback, "not_in_plan"
    for sentence in _SENTENCE.split(text):
        if (wrong := _wrong_sentence(sentence, codes, facts)) is not None:
            return fallback, wrong
    must = {w.incident_id for w in facts.waiting if w.priority == Priority.P1}
    must |= {h.incident_id for h in facts.held}
    if not must <= in_text:
        return fallback, "p1_missing"

    shown = codes.sub(lambda m: names[m.group(0)], text.strip())
    shown = re.sub(r"(\A|[.!?]\s+)(\w)", lambda m: m.group(1) + m.group(2).upper(), shown)
    if len(shown) > MAX_TEXT_CHARS - len(CHANGED_NOTE):  # chừa chỗ cho ``after_changes``
        return fallback, "too_long"
    return (
        PlanExplanation(
            text_vi=shown, source=source, model_version=model, cited_ids=list(dict.fromkeys(cited))
        ),
        None,
    )


def explain_plan(
    facts: PlanFacts,
    *,
    writer: TextWriter | None,
    mode: OperatingMode,
    cloud_check: Callable[[str], str | None],
    cache: dict[str, str] | None = None,
    timeout_s: float = EXPLAIN_TIMEOUT_S,
) -> tuple[PlanExplanation, str | None]:
    """Lời do mô hình viết nếu được phép hỏi và văn qua kiểm; không thì câu theo mẫu. Gọi NGOÀI khóa kho.

    Mã lý do là ``None`` khi lời của mô hình được dùng, hoặc khi không có gì để hỏi (không mô hình, OFFLINE với mô hình
    ngoài máy, phương án rỗng, đang che mức). ``cache`` giữ văn thô theo câu hỏi; lấy ra vẫn kiểm lại."""
    fallback = template_explanation(facts)
    if writer is None or facts.levels_hidden or not (facts.orders or facts.waiting or facts.held):
        return fallback, None
    # Mô hình không được viết các cảnh báo này (thiếu chỗ, vùng ngập, sự vụ chưa kể), nên lời của nó sẽ làm mất cảnh báo
    if facts.left_out or any(
        o.over_capacity or o.access_point_only or o.crosses_closure or o.off_road_m >= FAR_FROM_ROAD_M
        for o in facts.orders
    ):
        return fallback, None
    cloud = writer.cloud
    if cloud and mode == OperatingMode.OFFLINE:
        return fallback, None
    user = model_input(facts)
    key = hashlib.sha256(f"{EXPLAIN_PROMPT_VERSION}|{writer.model}|{user}".encode()).hexdigest()
    if cache is not None and key in cache:
        got, reason = gate_explanation(facts, cache[key], model=writer.model, source=ResultSource.CACHED)
        if reason is None:
            return got, None
        del cache[key]
    if cloud and cloud_check(user) is not None:
        return fallback, "policy_blocked"
    reply, error = call_with_timeout(writer, SYSTEM_PROMPT, user, timeout_s)
    if reply is None:
        return fallback, error or "model_error"
    got, reason = gate_explanation(facts, reply, model=writer.model)
    if reason is None and cache is not None:
        cache[key] = reply
    return got, reason
