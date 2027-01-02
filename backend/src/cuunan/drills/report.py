"""Báo cáo sau một buổi diễn tập (F35 US3, bản rút gọn): ai nhận từng ca và nhanh thế nào, người đã sửa gì, gộp nhầm và
bỏ sót, dòng thời gian từng ca.

``build_report`` là hàm thuần: chỉ đọc nhật ký và nhãn của kịch bản được truyền vào, không đọc đồng hồ máy, kho hay mạng,
không gọi mô hình; cùng đầu vào cho cùng từng byte (T061). Cách tính theo specs/035-tabletop-drills/contracts/scoring.md
mục 1, 2, 3; những chỗ rút gọn ghi ở mục 10 của hợp đồng đó.

Báo cáo không có văn bản tin, lý do người gõ, họ tên, số điện thoại, tọa độ hay mã người thao tác, và không so sánh từng
người: mỗi ca chỉ ghi VAI của người nhận kèm số thứ tự bản ghi để chỉ huy tra trong nhật ký khi cần.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from itertools import combinations
from typing import Any

from cuunan.drills.corrections import human_corrections
from cuunan.drills.ownership import (
    PRIORITIES,
    Case,
    LedgerCases,
    Row,
    read_cases,
    time_to_ownership,
)

SCORING_VERSION = "f35-rut-gon-1"
# Mã người của thao tác do kịch bản máy bấm (``drills/scripted_operator.py``). Người tự khai mã có tiền tố này thì thời
# gian cũng bị ghi là dữ liệu kịch bản: sai về phía không khoe số.
SCRIPT_PREFIX = "kich-ban-thao-tac"

HEADER_VI = "Số đo trong diễn tập, không phải hiệu quả ứng cứu thật. Không dùng cho thi đua hay kỷ luật."
SCRIPTED_VI = "Thao tác trong buổi này do kịch bản máy bấm: thời gian là dữ liệu đầu vào của kịch bản, không phải số đo trên người."
MIXED_VI = "Buổi này có cả thao tác do kịch bản máy bấm lẫn thao tác của người: không dùng thời gian làm số đo trên người."
NOT_COMPUTABLE = "khong_tinh_duoc"

ROLE_VI = {
    "truc_xa": "trực ban xã",
    "chi_huy": "chỉ huy",
    "doi_truong": "đội trưởng",
    "quan_tri": "quản trị",
}
OWNER_VI = {
    "duyet": "duyệt ở bàn trực",
    "duyet_phuong_an": "duyệt phương án",
    "doi_nhan": "đội bấm Nhận",
}
CORRECTION_VI = {
    "DOI_MUC": "đổi mức ưu tiên",
    "BAC_BO": "bác bỏ tin",
    "SUA_TRUONG": "sửa trường đã đọc",
    "TACH": "tách tin khỏi sự vụ",
    "GOP": "gộp tay hai sự vụ",
}
_ACTION_VI = {
    "MSG:RECEIVED": "nhận tin",
    "MERGE": "gộp tin vào sự vụ",
    "SPLIT": "tách một tin",
    "MANUAL_MERGE": "gộp tay một sự vụ khác vào",
    "DEDUP_FLAG": "gắn cờ có thể trùng",
    "CALLBACK": "gọi lại",
    "SET_LOCATION": "đặt vị trí",
    "ON_SITE": "ghi xác nhận tại chỗ",
    "HANDOVER": "bàn giao sự vụ",
    "TEAM:DA_TOI": "đội báo đã tới",
    "TEAM:SILENT": "cảnh báo đội im lặng",
    "TEAM:SILENT_CHECKED": "ghi kết quả gọi đội",
    "TEAM:BAO_MUON": "đội cũ bấm nút sau khi lệnh đã rút",
    "ALERT:P1_QUA_HAN": "cảnh báo P1 quá hạn chưa có đội",
    "ALERT:P1_KHONG_DU_DOI": "cảnh báo P1 không đủ đội",
    "STATE:TRIAGED->PROPOSED": "đưa vào phương án điều động",
    "STATE:PROPOSED->ASSIGNED": "duyệt giao đội",
    "STATE:PROPOSED->TRIAGED": "không duyệt phương án",
    "STATE:ASSIGNED->EN_ROUTE": "đội bấm Nhận",
    "STATE:ASSIGNED->TRIAGED": "chỉ huy thu hồi lệnh giao đội",
    "STATE:EN_ROUTE->RESOLVED": "đội báo đã đưa người tới nơi an toàn",
    "STATE:REVIEW->REJECTED": "bác bỏ",
    "STATE:TRIAGED->ESCALATED": "đề nghị cấp trên hỗ trợ",
}
_LEVEL_VI = {"CHO_NGUOI_DUYET": "chờ người duyệt"}
_RANK = {p: i for i, p in enumerate(PRIORITIES)}


@dataclass(frozen=True, slots=True)
class Drill:
    """Phần của buổi diễn tập không nằm trong nhật ký."""

    scenario_id: str
    base_time: datetime
    schedule: Sequence[tuple[str, datetime]]  # (mã tin kịch bản, giờ kịch bản), theo thứ tự đến
    labels: Mapping[str, Mapping[str, Any]]
    # Mức của sự vụ ngay sau từng tin (``ReplayRunner.arrivals``). Thiếu tin nào thì cột "hệ thống khi tin đến" của ca đó
    # là "không tính được": ảnh chụp không sống qua lần khởi động lại máy chủ.
    arrivals: Mapping[str, str | None] = field(default_factory=dict)
    sent: int | None = None  # số tin đã tiêm, kể cả tin lỗi; ``None``: đếm từ nhật ký
    max_lag_s: float | None = None  # tin trễ nhất so với lịch, giây thật
    late_count: int = 0
    label_note_vi: str | None = None  # câu cảnh báo về tập nhãn (``evaluate.dataset_header``)


def _hhmm(at: datetime, base: datetime) -> str:
    return f"{at.astimezone(base.tzinfo):%H:%M ngày %d/%m/%Y}"


def _session_rows(rows: Sequence[Row]) -> tuple[list[Row], Row | None]:
    """Các bản ghi từ lần bắt đầu phát gần nhất; không có lần nào (phát hết ngay một lượt) thì cả nhật ký."""
    start = next((r for r in reversed(rows) if r.action == "REPLAY:BAT_DAU"), None)
    return [r for r in rows if start is None or r.seq >= start.seq], start


def _same_home(a: Mapping[str, Any], b: Mapping[str, Any]) -> bool:
    """Cùng hộ theo nhãn. Tin không gắn hộ nào (thông báo chung) thì so theo mã sự vụ vàng."""
    if a.get("household_id") and b.get("household_id"):
        return a["household_id"] == b["household_id"]
    return bool(a.get("incident_id")) and a.get("incident_id") == b.get("incident_id")


def _highest(levels: Sequence[Any]) -> str | None:
    known = [str(x) for x in levels if x in _RANK]
    return min(known, key=_RANK.__getitem__) if known else None


class _Scorer:
    def __init__(self, rows: Sequence[Row], drill: Drill) -> None:
        self.drill = drill
        self.rows, self.start = _session_rows(rows)
        self.ledger: LedgerCases = read_cases(self.rows)
        planned = dict(drill.schedule)
        self.ref = {  # mã tin trong kho → mã tin kịch bản
            m: ref
            for m, r in self.ledger.received.items()
            if (ref := str(r.payload.get("source_ref") or "")) in planned
        }
        self.msg = {ref: m for m, ref in self.ref.items()}
        self.rows_of: dict[
            str, list[Row]
        ] = {}  # mã sự vụ → bản ghi của nó; mã tin → bản ghi chưa gắn sự vụ nào
        for r in self.rows:
            self.rows_of.setdefault(r.incident_id or str(r.payload.get("msg_id")), []).append(r)
        self.role_by_actor: dict[str, str] = {}
        for r in self.rows:
            if r.actor_kind == "human" and (role := r.payload.get("role")):
                self.role_by_actor.setdefault(r.actor_id, str(role))
        speed = float(self.start.payload.get("speed") or 0) if self.start else 0.0
        self.speed = speed if speed > 0 else None
        self.stop = next((r for r in reversed(self.rows) if r.action == "REPLAY:DUNG"), None)
        self.sent = len(self.ref) if drill.sent is None else drill.sent
        self.complete = self.sent >= len(drill.schedule)
        self.cases = sorted(self.ledger.cases.values(), key=lambda c: self._seqs(c)[0])
        self.gold = {
            c.incident_id: _highest([self._label(m).get("urgency") for m in c.messages]) for c in self.cases
        }

    # ---- tiện ích
    def _label(self, msg_id: str) -> Mapping[str, Any]:
        return self.drill.labels.get(self.ref.get(msg_id, ""), {})

    def _seqs(self, c: Case) -> list[int]:
        return [self.ledger.received[m].seq for m in c.messages]

    def _refs(self, msg_ids: Sequence[str]) -> list[str]:
        return [self.ref[m] for m in msg_ids if m in self.ref]

    def _iso(self, at: datetime) -> str:
        return at.astimezone(self.drill.base_time.tzinfo).isoformat(timespec="milliseconds")

    def _who(self, r: Row) -> str:
        """Tác nhân của một bản ghi, chỉ ở mức vai."""
        if r.actor_kind != "human":
            return "hệ thống"
        if r.actor_id.startswith("dan:"):
            return "người dân"
        role = str(r.payload.get("role") or self.role_by_actor.get(r.actor_id) or "")
        return ROLE_VI.get(role, "người, không rõ vai")

    def _played_until(self) -> datetime | None:
        """Giờ kịch bản lúc thôi phát: sau mốc này đồng hồ chạy 1x. ``None`` khi chưa phát tin nào."""
        if self.stop is not None:
            return self.stop.at
        if not self.sent:
            return None
        return self.drill.schedule[min(self.sent, len(self.drill.schedule)) - 1][1]

    def _operator_s(self, c: Case) -> float | None:
        """Giây thật người thao tác đã có: đổi từ giờ kịch bản theo tốc độ phát, phần sau khi thôi phát là 1x."""
        if c.tto_s is None or self.speed is None or c.owner is None or c.first is None:
            return None
        first, taken = c.first.at, c.owner.row.at
        until = self._played_until() or taken
        split = min(max(until, first), taken)
        return round((split - first).total_seconds() / self.speed + (taken - split).total_seconds(), 3)

    # ---- các mục của báo cáo
    def operator(self) -> str | None:
        owners = {c.owner.row.actor_id.startswith(SCRIPT_PREFIX) for c in self.cases if c.owner is not None}
        acted = {
            r.actor_id.startswith(SCRIPT_PREFIX)
            for r in self.rows
            if r.actor_kind == "human" and r.incident_id is not None and not r.actor_id.startswith("dan:")
        }
        if not acted:
            return None
        if len(acted | owners) == 2:
            return "lan_lon"
        return "kich_ban" if True in acted else "nguoi"

    def tto(self) -> dict[str, Any]:
        by_clock = time_to_ownership(self.cases, level_of=self.gold)
        out: dict[str, Any] = {
            "speed": self.speed,
            "level_from": "nhan_kich_ban",
            "scenario_seconds": by_clock,
            "operator_seconds": None,
        }
        if self.speed is not None:
            seconds = {c.incident_id: s for c in self.cases if (s := self._operator_s(c)) is not None}
            out["operator_seconds"] = time_to_ownership(self.cases, level_of=self.gold, seconds_of=seconds)
        return out

    def under(self, c: Case) -> dict[str, Any] | None:
        """P1 thiếu ở hai cột cho một sự vụ có nhãn P1 (AC-F35-16); ``None`` khi sự vụ không có nhãn P1.

        Cột hệ thống: mức ngay sau tin ĐẦU TIÊN mang nhãn P1. Cột người: mức ngay sau khi có người nhận; chưa ai nhận,
        hoặc tin P1 tới sau lúc đó, thì là mức ở cuối buổi. Như F04, "chờ người duyệt" cũng là chưa xếp P1.
        """
        p1 = [m for m in c.messages if self._label(m).get("urgency") == "P1"]
        if not p1:
            return None
        ref = self.ref[p1[0]]
        known = ref in self.drill.arrivals
        system = self.drill.arrivals.get(ref)
        late = c.owner is not None and self.ledger.received[p1[0]].seq > c.owner.row.seq
        person = c.level if c.owner is None or late else c.level_at_owner
        return {
            "message": ref,
            "system_level": system if known else NOT_COMPUTABLE,
            "system_under": system != "P1" if known else None,
            "person_level": person,
            "person_under": person != "P1",
            "no_owner": c.owner is None,
            "p1_message_after_owner": late,
        }

    def merge_errors(self) -> dict[str, Any]:
        """Gộp nhầm và bỏ sót theo cặp tin có nhãn ở cuối buổi (AC-F35-17), kèm bên đã đặt chúng như vậy."""
        flagged = {
            frozenset((str(r.incident_id), str(r.payload.get("other_incident_id"))))
            for r in self.rows
            if r.action == "DEDUP_FLAG"
        }
        wrong: list[dict[str, Any]] = []
        missed: list[dict[str, Any]] = []
        scored = [ref for ref, _ in self.drill.schedule if ref in self.msg and ref in self.drill.labels]
        where = self.ledger.message_incident
        for a, b in combinations([r for r in scored if self.msg[r] in where], 2):
            ma, mb = self.msg[a], self.msg[b]
            home = _same_home(self.drill.labels[a], self.drill.labels[b])
            together = where[ma] == where[mb]
            if home == together:
                continue
            last = self.ledger.pair_changed_by.get(frozenset((ma, mb)))
            by = "nguoi" if last is not None and last.actor_kind == "human" else "he_thong"
            pair: dict[str, Any] = {"messages": [a, b], "by": by}
            if together:
                wrong.append({**pair, "incident_id": where[ma]})
            else:
                missed.append(
                    {
                        **pair,
                        "incident_ids": [where[ma], where[mb]],
                        "flagged": frozenset((where[ma], where[mb])) in flagged,
                    }
                )

        def count(rows: list[dict[str, Any]]) -> dict[str, Any]:
            by = Counter(r["by"] for r in rows)
            return {"n": len(rows), "by_system": by["he_thong"], "by_person": by["nguoi"], "pairs": rows}

        return {
            "wrong": count(wrong),
            "missed": {**count(missed), "flagged": sum(1 for r in missed if r["flagged"])},
        }

    def corrections(self) -> dict[str, Any]:
        """Người đã sửa gì của máy: chỉ số lần, không ghi ai sửa. Duyệt giữ nguyên mức không phải lần sửa."""
        kinds: Counter[str] = Counter()
        fields: Counter[str] = Counter()
        levels: Counter[tuple[str, str]] = Counter()
        for _, (kind, name, before, after) in human_corrections(self.rows):
            kinds[kind] += 1
            if kind == "SUA_TRUONG":
                fields[str(name)] += 1
            elif kind == "DOI_MUC":
                levels[str(before), str(after)] += 1
        kept = sum(
            1
            for r in self.rows
            if r.action == "PRIORITY_OVERRIDE"
            and r.actor_kind == "human"
            and r.payload["from"] == r.payload["to"]
        )
        return {
            "total": sum(kinds.values()),
            "by_kind": {k: kinds[k] for k in CORRECTION_VI},
            "fields": dict(sorted(fields.items())),
            "levels": [{"from": a, "to": b, "n": n} for (a, b), n in sorted(levels.items())],
            "kept_level": kept,
        }

    def timeline(self, c: Case) -> list[dict[str, Any]]:
        ids = {c.incident_id}
        for old, kept in reversed(
            self.ledger.absorbed_into.items()
        ):  # gộp nhiều lần: gộp vào sự vụ rồi gộp tiếp
            if kept in ids:
                ids.add(old)
        rows = [r for key in (*ids, *c.messages) for r in self.rows_of.get(key, [])]
        return [
            {
                "seq": r.seq,
                "at": self._iso(r.at),
                "action": r.action,
                "text_vi": _describe(r),
                "by": self._who(r),
            }
            for r in sorted(rows, key=lambda r: r.seq)
        ]

    def case_rows(self) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for i, c in enumerate(self.cases, 1):
            owner = c.owner
            out.append(
                {
                    "no": i,
                    "incident_id": c.incident_id,
                    "messages": self._refs(c.messages),
                    "messages_outside_scenario": len(c.messages) - len(self._refs(c.messages)),
                    "label_level": self.gold[c.incident_id],
                    "final_level": c.level,
                    "final_state": c.last_state,
                    "owner": None
                    if owner is None
                    else {
                        "kind": owner.kind,
                        "kind_vi": OWNER_VI[owner.kind],
                        "by": self._who(owner.row),
                        "at": self._iso(owner.row.at),
                        "ledger_seq": owner.row.seq,
                    },
                    "tto_scenario_s": c.tto_s,
                    "tto_operator_s": self._operator_s(c),
                    "tto_not_computable_vi": c.not_computable,
                    "under_triage": self.under(c),
                    "timeline": self.timeline(c),
                }
            )
        return out

    def notices(self, operator: str | None) -> list[str]:
        d, out = self.drill, []
        if not self.complete:
            at = self._played_until() or d.base_time
            out.append(
                f"Buổi chưa hoàn tất: dừng ở giờ kịch bản {_hhmm(at, d.base_time)}; không dùng để so trước và sau."
            )
        if operator == "kich_ban":
            out.append(SCRIPTED_VI)
        elif operator == "lan_lon":
            out.append(MIXED_VI)
        if d.label_note_vi:
            out.append(d.label_note_vi + ".")
        return out

    def warnings(self) -> list[str]:
        d, out = self.drill, []
        if d.late_count:
            out.append(
                f"{d.late_count} tin vào trễ so với lịch, trễ nhất {_num(d.max_lag_s or 0.0)} giây thật: thời gian của "
                "các ca quanh đó có thể ngắn hơn thật chừng ấy."
            )
        if n := len(self.ledger.unlinked):
            out.append(f"{n} tin đã nhận nhưng chưa thuộc sự vụ nào (đang xử lý hoặc xử lý lỗi), không tính.")
        if n := sum(1 for m in self.ledger.message_incident if m not in self.ref):
            out.append(f"{n} tin gửi trực tiếp trong buổi, không thuộc kịch bản nên không có nhãn để chấm.")
        if refs := sorted(ref for ref in self.msg if ref not in d.labels):
            out.append("Tin kịch bản không có nhãn, không chấm: " + ", ".join(refs) + ".")
        return out

    def report(self) -> dict[str, Any]:
        operator = self.operator()
        cases = self.case_rows()
        under = [c["under_triage"] for c in cases if c["under_triage"] is not None]
        until = self._played_until()
        return {
            "scoring_version": SCORING_VERSION,
            "header_vi": HEADER_VI,
            "notices_vi": self.notices(operator),
            "scenario_id": self.drill.scenario_id,
            "complete": self.complete,
            "operator": operator,
            "playback": {
                "speed": self.speed,
                "messages_sent": self.sent,
                "messages_total": len(self.drill.schedule),
                "stopped_at": None if until is None else self._iso(until),
                "pauses": sum(1 for r in self.rows if r.action == "REPLAY:TAM_DUNG"),
                "seeks": sum(1 for r in self.rows if r.action == "REPLAY:TUA"),
                "late_messages": self.drill.late_count,
                "max_lag_s": self.drill.max_lag_s,
            },
            "tto": self.tto(),
            "under_triage": {
                "label_p1": len(under),
                "system_on_arrival": sum(1 for u in under if u["system_under"]),
                "sent_to_person": sum(1 for u in under if u["system_level"] == "CHO_NGUOI_DUYET"),
                "system_not_computable": sum(1 for u in under if u["system_under"] is None),
                "after_person": sum(1 for u in under if u["person_under"]),
                "after_person_no_owner": sum(1 for u in under if u["person_under"] and u["no_owner"]),
            },
            "merge_errors": self.merge_errors(),
            "corrections": self.corrections(),
            "cases": cases,
            "warnings_vi": self.warnings(),
        }


def build_report(rows: Sequence[Row], drill: Drill) -> dict[str, Any]:
    """Báo cáo sau diễn tập từ các bản ghi nhật ký (``ownership.read_rows``) và thông tin buổi."""
    return _Scorer(rows, drill).report()


def to_json(report: Mapping[str, Any]) -> str:
    return json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"


# ------------------------------------------------------------------ câu chữ
def _level(value: Any) -> str:
    return "chưa xếp" if value is None else _LEVEL_VI.get(str(value), str(value))


def _describe(r: Row) -> str:
    """Một bản ghi thành câu ngắn. Chỉ dùng mã hành động và mức: không bao giờ chép lý do, ghi chú hay giá trị trường."""
    p = r.payload
    if r.action == "TRIAGE":
        return f"xếp mức {_level(p.get('category'))}"
    if r.action == "PRIORITY_OVERRIDE":
        a, b = p.get("from"), p.get("to")
        return f"giữ mức {_level(a)}" if a == b else f"đổi mức {_level(a)} thành {_level(b)}"
    if r.action == "BLIND_REVEAL":
        return f"chốt mức {_level(p.get('final'))} sau khi tự đánh giá"
    if r.action == "EDIT_FIELDS":
        return f"sửa trường {p.get('field')}"
    return _ACTION_VI.get(r.action, r.action)


def _num(x: float) -> str:
    text = f"{x:,.1f}".removesuffix(".0")
    return text.replace(",", " ").replace(".", ",").replace(" ", ".")


def _duration(seconds: float | None) -> str:
    """Giây thành chữ đọc được: ``95`` là ``1 phút 35 giây``."""
    if seconds is None:
        return "không có"
    if seconds < 60:
        return f"{_num(round(seconds, 1))} giây"
    minutes, rest = divmod(round(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    parts = [(hours, "giờ"), (minutes, "phút"), (rest, "giây")]
    return " ".join(f"{n} {unit}" for n, unit in parts if n)


# Bản ghi đủ để đọc một ca trong bản in; bản JSON có mọi bản ghi
_KEY_ACTIONS = frozenset({*_ACTION_VI, "TRIAGE", "PRIORITY_OVERRIDE", "BLIND_REVEAL", "EDIT_FIELDS"})


def to_markdown(report: Mapping[str, Any]) -> str:
    """Bản đọc của ``build_report``. Chỉ trình bày lại, không tính thêm số nào."""
    play, tto, under = report["playback"], report["tto"], report["under_triage"]
    out = ["# DIỄN TẬP: báo cáo sau buổi", "", f"**{report['header_vi']}**", ""]
    out += [f"- {line}" for line in report["notices_vi"]]
    out += [
        f"- Kịch bản {report['scenario_id']}: đã phát {play['messages_sent']}/{play['messages_total']} tin"
        + (f", tốc độ {_num(play['speed'])} lần." if play["speed"] else ", phát hết ngay một lượt.")
    ]
    if play["pauses"] or play["seeks"]:
        out.append(f"- Tạm dừng {play['pauses']} lần, tua {play['seeks']} lần.")

    real = tto["operator_seconds"]
    shown = real or tto["scenario_seconds"]
    unit = "giây thật của người thao tác" if real else "giờ kịch bản"
    out += [
        "",
        "## Thời gian tới khi có người nhận",
        "",
        "Tính từ tin đầu của sự vụ tới lần đầu có người duyệt, duyệt phương án hoặc đội bấm Nhận. Chia nhóm theo mức "
        f"trong nhãn của kịch bản. Đơn vị: {unit}.",
        "",
        "| Mức | Có số đo | Trung vị | 90% số ca nhanh hơn | Chưa ai nhận | Không tính được |",
        "|---|---|---|---|---|---|",
    ]
    for name, row in [*shown["by_priority"].items(), ("Không có nhãn", shown["other_level"])]:
        if name in PRIORITIES or row["n"] or row["unowned"] or row["not_computable"]:
            out.append(
                f"| {name} | {row['n']} | {_duration(row['median_s'])} | {_duration(row['p90_s'])} "
                f"| {row['unowned']} | {row['not_computable']} |"
            )
    if real:
        clock = tto["scenario_seconds"]["by_priority"]["P1"]
        out += ["", f"Theo giờ kịch bản, trung vị của P1 là {_duration(clock['median_s'])}."]

    out += [
        "",
        "## P1 bị xếp thấp",
        "",
        f"Có {under['label_p1']} sự vụ chứa tin mang nhãn P1. Hệ thống xếp thấp hơn P1 khi tin đến: "
        f"{under['system_on_arrival']} (trong đó {under['sent_to_person']} chuyển người duyệt). Sau quyết định của người: "
        f"{under['after_person']} (trong đó {under['after_person_no_owner']} chưa ai nhận).",
    ]
    if n := under["system_not_computable"]:
        out.append(f"{n} sự vụ không tính được cột hệ thống vì máy chủ đã khởi động lại sau khi phát.")
    low = [
        c for c in report["cases"] if (u := c["under_triage"]) and (u["system_under"] or u["person_under"])
    ]
    if low:
        out += ["", "| Ca | Tin | Hệ thống khi tin đến | Sau khi có người nhận |", "|---|---|---|---|"]
        for c in low:
            u = c["under_triage"]
            system = "không tính được" if u["system_level"] == NOT_COMPUTABLE else _level(u["system_level"])
            person = _level(u["person_level"]) + (" (chưa ai nhận)" if u["no_owner"] else "")
            out.append(f"| {c['no']} | {u['message']} | {system} | {person} |")

    out += ["", "## Gộp nhầm và bỏ sót", ""]
    wrong, missed = report["merge_errors"]["wrong"], report["merge_errors"]["missed"]
    out += [
        f"- Gộp nhầm hai hộ: {wrong['n']} cặp tin (hệ thống {wrong['by_system']}, người {wrong['by_person']}).",
        f"- Bỏ sót tin cùng hộ: {missed['n']} cặp tin (hệ thống {missed['by_system']}, người tách ra "
        f"{missed['by_person']}); {missed['flagged']} cặp đã được gắn cờ có thể trùng mà chưa ai gộp.",
    ]
    out += [f"- Gộp nhầm: {' và '.join(p['messages'])}." for p in wrong["pairs"]]
    out += [f"- Bỏ sót: {' và '.join(p['messages'])}." for p in missed["pairs"]]

    fixed = report["corrections"]
    out += ["", "## Người đã sửa gì", "", f"Tổng {fixed['total']} lần sửa."]
    out += [f"- {CORRECTION_VI[k]}: {n}" for k, n in fixed["by_kind"].items() if n]
    out += [f"- từ {_level(x['from'])} thành {_level(x['to'])}: {x['n']}" for x in fixed["levels"]]
    out += [f"- trường {name}: {n}" for name, n in fixed["fields"].items()]
    if fixed["kept_level"]:
        out.append(f"- xem và giữ nguyên mức của máy: {fixed['kept_level']} (không tính là sửa)")

    out += ["", "## Từng ca", ""]
    for c in report["cases"]:
        label = _level(c["label_level"]) if c["label_level"] else "không có"
        head = f"### Ca {c['no']}: {', '.join(c['messages']) or 'tin gửi trực tiếp'}"
        out += [head, "", f"Nhãn {label}, mức cuối {_level(c['final_level'])}. {_taken(c)}", ""]
        out += [
            f"- {datetime.fromisoformat(t['at']):%d/%m %H:%M:%S} {t['text_vi']} ({t['by']})"
            for t in c["timeline"]
            if t["action"] in _KEY_ACTIONS
        ]
        out.append("")
    if report["warnings_vi"]:
        out += ["## Lưu ý", "", *(f"- {w}" for w in report["warnings_vi"]), ""]
    return "\n".join(out).rstrip("\n") + "\n"


def _taken(c: Mapping[str, Any]) -> str:
    owner = c["owner"]
    if owner is None:
        return "Chưa ai nhận."
    who = f"{owner['kind_vi']} ({owner['by']})"
    if c["tto_not_computable_vi"]:
        return f"Người nhận: {who}; thời gian không tính được vì {c['tto_not_computable_vi']}."
    seconds = c["tto_operator_s"]
    if seconds is None:
        return f"Người nhận: {who} sau {_duration(c['tto_scenario_s'])} theo giờ kịch bản."
    return f"Người nhận: {who} sau {_duration(seconds)}."
