"""Sửa phương án của một bậc để đội tới nơi sớm hơn (F14, ``specs/014-dispatch-proposal/research.md`` quyết định 6).

``improve`` nhận phương án khởi đầu (của VROOM hay của luật dự phòng) và sửa dần theo một danh sách mục tiêu có thứ tự.
Hai phương án được so từng dòng, dòng dưới chỉ xét khi mọi dòng trên bằng nhau:

1. ít sự vụ không có lệnh nào;
2. ít lệnh không đưa đội tới tận nơi (xe dừng ở mép nước, hoặc đội đã báo không tiếp cận được);
3. tổng U của các sự vụ ở dòng 1 và 2 nhỏ;
4. ít lệnh cho đội ngoài nhóm được ưu tiên;
5. ít người chưa có chỗ trên chuyến đầu;
6. tổng của U nhân thời gian tới nơi nhỏ;
7. hòa thì theo mã: sự vụ đứng trước nhận đội đứng trước.

Mỗi dòng là một số nguyên cộng được theo từng đội, nên cả danh sách gói vào MỘT số nguyên: trọng số của một dòng lớn hơn
tổng lớn nhất có thể có của mọi dòng dưới nó. Cộng và so hai số đó đúng bằng cộng và so từng dòng, không có làm tròn.

Bước sửa là một chuỗi đổi chỗ: lấy một sự vụ khỏi đội của nó, đưa sang đội khác; nếu thế chỗ một sự vụ thì sự vụ bị đẩy ra
đi tìm chỗ tiếp, tối đa ``CHAIN`` lần, và được phép về đội ban đầu. Chuyển đội, đổi chéo hai sự vụ và đổi vòng ba đội đều là
trường hợp riêng. Thứ tự thử cố định theo mã, không số ngẫu nhiên, không đọc đồng hồ. Chỉ nhận chuỗi làm phương án tốt hơn,
nên kết quả không bao giờ kém phương án khởi đầu.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations, permutations

SERVICE_S = 15 * 60  # thời gian đưa người lên xuồng/xe tại mỗi điểm
CHAIN = 2  # số lần thế chỗ tối đa trong một chuỗi
MAX_STEPS = 5000  # chặn trên số lần sửa của một bậc; phương án tốt dần nên luôn dừng, đây chỉ là lưới an toàn

Stops = tuple[int, ...]  # chỉ số sự vụ
Trips = Sequence[Sequence[int]]  # chỉ số sự vụ của từng đội


@dataclass(frozen=True, slots=True)
class Need:
    """Một sự vụ của bậc đang giải."""

    people: int
    urgency: int  # U, ít nhất 1


@dataclass(frozen=True, slots=True)
class Crew:
    """Phần còn lại của một đội. Các dãy theo chỉ số sự vụ."""

    free_at_s: int  # giây tới khi đội xong việc của bậc trên
    seats: int
    stops: int  # số điểm còn nhận được
    idle: bool  # chưa có việc nào: được nhận riêng một sự vụ đông hơn số chỗ
    first: Sequence[int]  # giây từ chỗ đội đứng tới từng sự vụ
    between: Sequence[Sequence[int]]  # giây từ sự vụ này tới sự vụ kia
    allowed: frozenset[int]
    favoured: frozenset[int]
    short: frozenset[int]  # sự vụ mà đội này không tới tận nơi được


class _Board:
    """Phương án đang sửa: mỗi đội một nhóm sự vụ, kèm bảng giá của mọi bước một đội."""

    def __init__(self, needs: Sequence[Need], crews: Sequence[Crew], start: Trips) -> None:
        self.needs, self.crews = needs, crews
        n, base = len(needs), len(crews) + 1
        # Trọng số từng dòng, từ dưới lên: lớn hơn tổng lớn nhất của các dòng dưới.
        self.by_id = [base ** (n - 1 - j) for j in range(n)]
        urgency = sum(x.urgency for x in needs)
        hop = max((max(c.first, default=0) for c in crews), default=0)
        hop = max(hop, max((max(row, default=0) for c in crews for row in c.between), default=0))
        latest = max((c.free_at_s + c.stops * (hop + SERVICE_S) for c in crews), default=0)
        self.w_time = base**n
        self.w_seats = self.w_time * (urgency * latest + 1)
        self.w_favoured = self.w_seats * (sum(x.people for x in needs) + 1)
        self.w_urgency = self.w_favoured * (n + 1)
        self.w_short = self.w_urgency * (urgency + 1)
        self.w_none = self.w_short * (n + 1)
        self.never = self.w_none * (n + 1)
        self.out = [
            self.w_none + self.w_urgency * x.urgency + (base - 1) * self.by_id[j] for j, x in enumerate(needs)
        ]
        self.known: list[dict[Stops, tuple[int, Stops]]] = [{(): (0, ())} for _ in crews]
        self.home = [-1] * n
        self.held: list[Stops] = [()] * len(crews)
        for t, stops in enumerate(start):
            kept = tuple(sorted(j for j in stops if self.home[j] < 0))
            if kept and self.price(t, kept) < self.never:  # nhóm sai luật thì bỏ, bước sửa sẽ giao lại
                self.held[t] = kept
                for j in kept:
                    self.home[j] = t
        self.rows: list[dict[Stops, list[int]]] = [{} for _ in crews]
        self._refresh(range(len(crews)))

    # ------------------------------------------------------------------ giá của một đội

    def price(self, t: int, group: Stops) -> int:
        """Giá của đội ``t`` khi nhận đúng nhóm này (chỉ số tăng dần), theo thứ tự ghé tốt nhất."""
        found = self.known[t].get(group)
        if found is None:
            found = self.known[t][group] = self._price(t, group)
        return found[0]

    def _price(self, t: int, group: Stops) -> tuple[int, Stops]:
        crew, needs = self.crews[t], self.needs
        if len(group) > crew.stops or not crew.allowed.issuperset(group):
            return self.never, group
        lacking = max(0, sum(needs[j].people for j in group) - crew.seats)
        if lacking and not (crew.idle and len(group) == 1):
            return self.never, group
        best, order = -1, group
        for trip in permutations(group):
            clock, waited, at = crew.free_at_s, 0, -1
            for j in trip:
                clock += crew.first[j] if at < 0 else crew.between[at][j]
                waited += needs[j].urgency * clock
                clock, at = clock + SERVICE_S, j
            if best < 0 or waited < best:
                best, order = waited, trip
        short = [j for j in group if j in crew.short]
        total = best * self.w_time + lacking * self.w_seats + sum(t * self.by_id[j] for j in group)
        total += self.w_favoured * sum(j not in crew.favoured for j in group)
        total += self.w_short * len(short) + self.w_urgency * sum(needs[j].urgency for j in short)
        return total, order

    def order(self, t: int) -> Stops:
        self.price(t, self.held[t])
        return self.known[t][self.held[t]][1]

    def total(self) -> int:
        served = sum(self.price(t, group) for t, group in enumerate(self.held))
        return served + sum(self.out[j] for j, t in enumerate(self.home) if t < 0)

    # ------------------------------------------------------------------ bảng giá của mọi bước một đội

    def _refresh(self, touched: Sequence[int]) -> None:
        """``row[t][pushed][j]``: giá phương án đổi bao nhiêu khi đội ``t`` nhận ``j`` và đẩy nhóm ``pushed`` ra."""
        n = len(self.needs)
        for t in touched:
            group, allowed = self.held[t], self.crews[t].allowed
            now = self.price(t, group)
            rows = {}
            for size in range(min(len(group), CHAIN) + 1):
                for pushed in combinations(group, size):
                    kept = tuple(x for x in group if x not in pushed)
                    rows[pushed] = [
                        self.price(t, tuple(sorted((*kept, j)))) - now
                        if j in allowed and j not in group
                        else self.never
                        for j in range(n)
                    ]
            self.rows[t] = rows
        # Cách rẻ nhất để ``j`` có chỗ mà không đẩy ai: thêm vào một đội, hoặc nằm ở "chưa có đội".
        self.cheapest = [min(row) for row in zip(self.out, *(r[()] for r in self.rows), strict=True)]

    # ------------------------------------------------------------------ một chuỗi đổi chỗ

    def step(self, first: int) -> bool:
        """Chuỗi tốt nhất bắt đầu bằng việc lấy sự vụ ``first`` ra; nhận nó nếu phương án tốt hơn."""
        home = self.home[first]
        if home < 0:
            gain, changed = -self.out[first], {}
        else:
            rest = tuple(x for x in self.held[home] if x != first)
            gain = self.price(home, rest) - self.price(home, self.held[home])
            changed = {home: rest}
        self.best: tuple[int, dict[int, Stops]] = (0, {})
        self._place((first,), gain, changed, CHAIN)
        if self.best[0] >= 0:
            return False
        self._apply(self.best[1])
        return True

    def _place(self, waiting: Stops, gain: int, changed: dict[int, Stops], pushes: int) -> None:
        """Tìm chỗ cho mọi sự vụ trong ``waiting``. ``gain``: giá phương án đã đổi bao nhiêu; ``changed``: nhóm mới của
        các đội đã động tới; ``pushes``: còn được đẩy bao nhiêu sự vụ ra khỏi đội đang giữ nó."""
        j, later = waiting[0], waiting[1:]
        floor = sum(self.cheapest[x] for x in later)
        for t, group in changed.items():  # đội vừa bớt việc
            more = tuple(sorted((*group, j)))
            then = gain + self.price(t, more) - self.price(t, group)
            if then < self.best[0]:
                self._go_on(later, then, {**changed, t: more}, pushes)
        if gain + self.cheapest[j] + floor < self.best[0]:
            if gain + self.out[j] + floor < self.best[0]:
                self._go_on(later, gain + self.out[j], changed, pushes)
            for t, rows in enumerate(self.rows):
                if gain + rows[()][j] + floor < self.best[0] and t not in changed:
                    group = tuple(sorted((*self.held[t], j)))
                    self._go_on(later, gain + rows[()][j], {**changed, t: group}, pushes)
        if not pushes:
            return
        for t, rows in enumerate(self.rows):
            if t in changed:
                continue
            for pushed, row in rows.items():
                if pushed and len(pushed) <= pushes and (then := gain + row[j]) < self.best[0]:
                    group = tuple(sorted((*(x for x in self.held[t] if x not in pushed), j)))
                    self._place((*pushed, *later), then, {**changed, t: group}, pushes - len(pushed))

    def _go_on(self, waiting: Stops, gain: int, changed: dict[int, Stops], pushes: int) -> None:
        if waiting:
            self._place(waiting, gain, changed, pushes)
        elif gain < self.best[0]:
            self.best = (gain, changed)

    def _apply(self, changed: dict[int, Stops]) -> None:
        for t in changed:
            for j in self.held[t]:
                self.home[j] = -1
        for t, group in changed.items():
            self.held[t] = group
            for j in group:
                self.home[j] = t
        self._refresh(sorted(changed))

    def one_for_two(self, k: int) -> bool:
        """Đội của ``k`` bỏ ``k`` để nhận hai sự vụ đang chưa có đội; ``k`` về chỗ rẻ nhất còn lại."""
        t = self.home[k]
        if t < 0:
            return False
        rest = tuple(x for x in self.held[t] if x != k)
        waiting = [j for j, at in enumerate(self.home) if at < 0 and j in self.crews[t].allowed]
        now = self.price(t, self.held[t])
        best: tuple[int, dict[int, Stops]] = (0, {})
        places = [(self.out[k], -1)] + [(rows[()][k], d) for d, rows in enumerate(self.rows) if d != t]
        cost, d = min(places)
        for i, j in combinations(waiting, 2):
            group = tuple(sorted((*rest, i, j)))
            gain = self.price(t, group) - now - self.out[i] - self.out[j] + cost
            if gain < best[0]:
                best = (gain, {t: group} | ({d: tuple(sorted((*self.held[d], k)))} if d >= 0 else {}))
        if best[0] >= 0:
            return False
        self._apply(best[1])
        return True


def improve(needs: Sequence[Need], crews: Sequence[Crew], start: Trips) -> list[Stops]:
    """Các sự vụ của từng đội (cùng thứ tự với ``crews``), theo thứ tự ghé, sửa dần từ phương án khởi đầu ``start``."""
    board = _Board(needs, crews, start)
    steps, moved = 0, True
    while moved and steps < MAX_STEPS:
        moved = False
        for j in range(len(needs)):
            if board.step(j) or board.one_for_two(j):
                moved, steps = True, steps + 1
    return [board.order(t) for t in range(len(crews))]


__all__ = ["CHAIN", "SERVICE_S", "Crew", "Need", "Trips", "improve"]
