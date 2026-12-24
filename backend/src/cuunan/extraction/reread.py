"""Cờ "đọc lại" cho trường nghe không chắc của cuộc gọi và tin thoại (F20 T031, data-model mục 2.3).

Bốn lý do: người gọi tự sửa, nêu hai số người khác nhau, có nhiễu sát giá trị, đoạn có độ tin cậy thấp. Mỗi trường tối đa
một cờ, lấy lý do rõ nhất theo thứ tự đó. Cờ chỉ để người trực đọc lại với người gọi: không đổi phiếu, và bước xếp mức
không đọc cờ. Tin gõ chữ không qua bước này.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import pairwise

from cuunan.domain.enums import Hazard
from cuunan.domain.models import ExtractedRequest, RereadField, RereadFlag, RereadReason, Speaker, Transcript
from cuunan.extraction.rules import ages, analyse, people_counts
from cuunan.extraction.transcript import NOISE_MARK, call_lines
from cuunan.nlp.address import find_address_segments
from cuunan.nlp.normalize import normalize_for_match

_GAP = "\x1f"  # chỗ không nghe được trong một lượt lời
_NEAR = 3  # giá trị nằm trong ba từ sát chỗ nhiễu
_WINDOW = 9
_NOTHING_HEARD = "(không nghe rõ)"
_DANGER = frozenset({Hazard.NUOC_DANG, Hazard.MAC_KET, Hazard.SAT_LO, Hazard.CAP_CUU_Y_TE})

_FIX = re.compile(r"\b(?:à\s+(?:không|nhầm)|(?:nói\s+)?nhầm|xin\s+lỗi)\b", re.IGNORECASE)
_NOT_BUT = re.compile(r"\bkhông\s+phải\s+(.{1,40}?)[\s,.…]+mà\s+(?:là\s+)?(.{1,40})", re.IGNORECASE)
_DIGIT_WORD = r"(?:một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|mươi|mốt|tư|lăm)"
_NUMBER = rf"(?:\d{{1,3}}|{_DIGIT_WORD}(?:\s+{_DIGIT_WORD}){{0,2}})"
_NUMBER_LAST = re.compile(rf"(?<!\w)({_NUMBER})\W*$", re.IGNORECASE)
_NUMBER_ALONE = re.compile(rf"\W*({_NUMBER})\W*(?:[,.!?…]|$)", re.IGNORECASE)
# "hai người kia", "2 người già": một phần của hộ, không phải số người của cả hộ
_PART_OF_HOME = re.compile(
    r"\b\w+ (?:nguoi|nhan khau|mang) (?:kia|khac|nua|gia|lon|nho|benh|liet|bi|dang|mac|ket|tren|duoi|o|ra|da|chua|khong"
    r"|chet|mat|thuong)\b"
)
_ONE_PERSON = re.compile(r"\bmot nguoi\b")  # bộ quy tắc bỏ qua vì hay là "một người trong nhà"
_WHERE = re.compile(
    r"\bở\s+đâu\b|\bđịa\s+chỉ\b|\bchỗ\s+nào\b"
    r"|\b(?:thôn|xóm|ấp|buôn|tổ|xã|phường|huyện|khu\s+phố|đường)\b[^.!]{0,20}(?:\bnào\b|\bmấy\b|\bgì\b|\?)",
    re.IGNORECASE,
)
_LANDMARK = re.compile(r"\b(?:gần|cạnh|đối\s+diện|sau\s+lưng)(?:\s+\w+){1,5}", re.IGNORECASE)
_PAUSE = re.compile(rf"[{_GAP}.!?…]+")
_GREETING = re.compile(r"^(?:dạ|ừ|ờ|à|alo)\b[\s,]*", re.IGNORECASE)

type _Reader = Callable[[str], list[str]]


@dataclass(frozen=True, slots=True)
class _Turn:
    said: str
    where: bool  # trả lời câu hỏi địa chỉ của tổng đài viên
    segments: tuple[int, ...] = ()


def _turns(text: str, transcript: Transcript | None) -> list[_Turn]:
    """Lượt lời của người gọi; chỗ nhiễu và đoạn không rõ lời thay bằng ``_GAP``. Tin gõ chữ: không có lượt nào."""
    parts: list[tuple[Speaker, str, tuple[int, ...]]]
    if transcript is not None:
        parts = [
            (s.speaker, _GAP if s.unclear or not s.text else s.text, (i,))
            for i, s in enumerate(transcript.segments)
        ]
    else:
        parts = [(who, NOISE_MARK.sub(_GAP, said), ()) for who, said in call_lines(text) or ()]
    turns: list[_Turn] = []
    where = False
    speaker: Speaker | None = None
    for who, said, index in parts:
        if who == "tong_dai_vien" and said != _GAP:
            where = bool(_WHERE.search(said))
        elif turns and index and speaker != "tong_dai_vien" and (who == speaker or said == _GAP):
            before = turns.pop()
            turns.append(_Turn(f"{before.said} {said}", before.where, before.segments + index))
            continue
        else:
            turns.append(_Turn(said, where, index))
        speaker = who
    return turns


# ------------------------------------------------------------------ giá trị nghe được của từng trường
def _people(text: str, *, whole_home: bool = False) -> list[str]:
    t = normalize_for_match(text)
    if whole_home:
        t = _PART_OF_HOME.sub(" ", t)
    return [str(n) for n in people_counts(_ONE_PERSON.sub("1 nguoi", t))]


def _ages(text: str) -> list[str]:
    return [str(n) for n in ages(normalize_for_match(text))]


def _places(text: str) -> list[str]:
    return [s.text for s in find_address_segments(text)] + [m.group() for m in _LANDMARK.finditer(text)]


def _dangers(text: str) -> list[str]:
    return [h.value for h in analyse(text).hazards if h in _DANGER]


def _groups(text: str) -> list[str]:
    return [v.value for v in analyse(text).vulnerable]


_READERS: dict[RereadField, _Reader] = {
    "people_count": _people,
    "location": _places,
    "age": _ages,
    "hazard": _dangers,
    "vulnerable": _groups,
}


# ------------------------------------------------------------------ bốn lý do
def _number(text: str, read: _Reader, noun: str, *, last: bool) -> tuple[str | None, bool]:
    """Số sát chỗ tự sửa và nó có danh từ đếm không. Số đứng trơ ("Năm... à không") được đọc như có danh từ."""
    bare = _NUMBER_LAST.search(text) if last else _NUMBER_ALONE.match(text)
    if bare:
        word = bare[1].lower()
        return ("1" if word == "một" else next(iter(read(f"{word} {noun}")), None)), False
    heard = read(text)
    return (heard[-1 if last else 0] if heard else None), True


_NUMBERS: tuple[tuple[RereadField, _Reader, str], ...] = (
    ("people_count", _people, "người"),
    ("age", _ages, "tuổi"),
)


def _corrections(said: str) -> Iterator[tuple[RereadField, list[str]]]:
    """Trường người gọi tự sửa trong một lượt: giá trị trước rồi giá trị sau."""
    pairs = [
        (said[max(0, m.start() - 60) : m.start()], said[m.end() : m.end() + 60]) for m in _FIX.finditer(said)
    ]
    pairs += [(m[1], m[2]) for m in _NOT_BUT.finditer(said)]
    for whole_before, whole_after in pairs:
        before, after = whole_before.split(_GAP)[-1], whole_after.split(_GAP)[0]
        for field, read, noun in _NUMBERS:
            old, old_named = _number(before, read, noun, last=True)
            new, new_named = _number(after, read, noun, last=False)
            named = old_named or new_named or field == "people_count"  # hai số đứng trơ: coi là số người
            if old and new and old != new and named:
                yield field, [old, new]
        places = _places(before)[-1:] + _places(after)[:1]
        if len(set(places)) == 2:
            yield "location", places


def _beside_gap(said: str, read: _Reader) -> list[str]:
    """Giá trị nằm trong ba từ sát trước hoặc sát sau một chỗ nhiễu."""
    heard: list[str] = []
    pieces = said.split(_GAP)
    for i, piece in enumerate(pieces):
        words = piece.split()
        sides = [(words[-_WINDOW:], words[-_WINDOW:-_NEAR])] if i + 1 < len(pieces) else []
        sides += [(words[:_WINDOW], words[_NEAR:_WINDOW])] if i else []
        for near, further in sides:
            away = read(" ".join(further))
            heard += [v for v in read(" ".join(near)) if v not in away]
    return heard


def _evidence(transcript: Transcript, field: RereadField) -> list[tuple[tuple[int, ...], list[str]]]:
    """Đoạn nào tạo nên giá trị nào. Cụm bị cắt giữa hai đoạn ("nước lên tới" + "cổ rồi") tính cho cả hai đoạn."""
    read = _READERS[field]
    clear = [
        (i, s.text)
        for i, s in enumerate(transcript.segments)
        if s.text and not s.unclear and s.speaker != "tong_dai_vien"
    ]
    out: list[tuple[tuple[int, ...], list[str]]] = [((i,), v) for i, text in clear if (v := read(text))]
    alone = {v for _, values in out for v in values}
    for (i, first), (j, second) in pairwise(clear):
        if values := [v for v in read(f"{first} {second}") if v not in alone]:
            out.append(((i, j), values))
    return out


def critical_confidence(transcript: Transcript) -> float | None:
    """Độ tin cậy nhỏ nhất của các đoạn chứa trường quan trọng; ``None`` khi không đoạn nào chứa trường quan trọng."""
    used = {i for field in _READERS for indexes, _ in _evidence(transcript, field) for i in indexes}
    return min((transcript.segments[i].confidence for i in used), default=None)


def reread_flags(
    text: str, req: ExtractedRequest, transcript: Transcript | None = None, *, below: float
) -> list[RereadFlag]:
    """Cờ của một tin. ``text`` là văn bản lưu của tin (đã che số), ``below`` là ngưỡng độ tin cậy gắn cờ."""
    if transcript is not None and transcript.placeholder:
        return []  # chưa nghe được gì: cả tin chờ người, không có trường nào để đọc lại
    chosen: dict[RereadField, str | None] = {
        "people_count": str(req.people_count) if req.people_count is not None else None,
        "location": req.location.commune_name,
        "age": None,  # phiếu không giữ tuổi, chỉ giữ nhóm
        "hazard": ", ".join(h.value for h in req.hazards),
        "vulnerable": ", ".join(v.value for v in req.vulnerable) or None,
    }
    on_request: dict[RereadField, set[str]] = {
        "hazard": {h.value for h in req.hazards},
        "vulnerable": {v.value for v in req.vulnerable},
    }
    flags: dict[RereadField, RereadFlag] = {}

    def add(field: RereadField, reason: RereadReason, heard: list[str], segments: tuple[int, ...]) -> None:
        values = [v for v in dict.fromkeys(heard) if v in on_request.get(field, {v})]
        if field in flags or not values:
            return
        if transcript is not None and len(segments) > 1:
            read = _READERS[field]
            segments = (
                tuple(i for i in segments if set(read(transcript.segments[i].text)) & set(values)) or segments
            )
        flags[field] = RereadFlag(
            field=field,
            reason=reason,
            heard=[v[:200] for v in values[:5]],
            chosen=chosen[field],
            segment_index=list(segments),
        )

    turns = _turns(text, transcript)
    for turn in turns:
        for field, heard in _corrections(turn.said):
            add(field, "self_correction", heard, turn.segments)
    counts = [(v, turn.segments) for turn in turns for v in _people(turn.said, whole_home=True)]
    if len({v for v, _ in counts}) > 1:
        # Chỉ xét số người: hai tuổi hay hai địa danh khác nhau thường là hai người, hai chỗ khác nhau
        segments = tuple(sorted({i for _, seg in counts for i in seg}))
        add("people_count", "conflicting_values", [v for v, _ in counts], segments)
    for turn in turns:
        if _GAP not in turn.said:
            continue
        if turn.where:
            pieces = [_GREETING.sub("", p.strip(" ,")) for p in _PAUSE.split(turn.said)]
            add("location", "noise_adjacent", [p for p in pieces if p] or [_NOTHING_HEARD], turn.segments)
        for field, read in _READERS.items():
            add(field, "noise_adjacent", _beside_gap(turn.said, read), turn.segments)
    if transcript is not None:
        for field in _READERS:
            for indexes, heard in _evidence(transcript, field):
                if min(transcript.segments[i].confidence for i in indexes) < below:
                    add(field, "low_confidence", heard, indexes)
    return list(flags.values())
