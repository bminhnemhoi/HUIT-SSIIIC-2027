"""Sửa phương án của một bậc để đội tới nơi sớm hơn (F14, ``specs/014-dispatch-proposal/research.md`` quyết định 6).

``improve`` nhận phương án khởi đầu (của VROOM hay của luật dự phòng) và sửa dần theo một danh sách mục tiêu có thứ tự.
Hai phương án được so từng dòng, dòng dưới chỉ xét khi mọi dòng trên bằng nhau:

1. ít sự vụ không có lệnh nào;
2. ít lệnh không đưa đội tới tận nơi (xe dừng ở mép nước, hoặc đội đã báo không tiếp cận được);
3. tổng U của các sự vụ ở dòng 1 và 2 nhỏ;
4. ít lệnh cho đội ngoài nhóm được ưu tiên;
5. ít người chưa có chỗ trên chuyến đầu;
6. tổng của U nhân thời gian tới nơi nhỏ;
7. hòa thì theo thứ tự đầu vào (``solver.plan_dispatch`` xếp sự vụ theo giờ báo): sự vụ đứng trước nhận đội đứng trước.

Mỗi dòng là một số nguyên cộng được theo từng đội, nên cả danh sách gói vào MỘT số nguyên: trọng số của một dòng lớn hơn
tổng lớn nhất có thể có của mọi dòng dưới nó. Cộng và so hai số đó đúng bằng cộng và so từng dòng, không có làm tròn.

Bước sửa là một chuỗi đổi chỗ: lấy một sự vụ khỏi đội của nó, đưa sang đội khác; nếu thế chỗ một sự vụ thì sự vụ bị đẩy ra
đi tìm chỗ tiếp, tối đa ``CHAIN`` lần, và được phép về đội ban đầu. Chuyển đội, đổi chéo hai sự vụ và đổi vòng ba đội đều là
trường hợp riêng. Chuỗi ngắn thử trước, chuỗi dài sau; ở mỗi độ dài, sự vụ chưa ai tới được xét trước. Hết chuỗi tốt hơn mà
còn sự vụ chưa ai tới thì thử dành hẳn một đội cho nó rồi sửa lại phần còn lại (``rescue``), rồi thử làm lại từ phương án rỗng.
Sau cùng cũng thử như vậy với mọi sự vụ, để rút ngắn giờ tới, trong nửa phần việc.

Thứ tự thử cố định theo đầu vào, không số ngẫu nhiên, không đọc đồng hồ. Chỉ nhận thay đổi làm phương án tốt hơn, nên kết quả không
bao giờ kém phương án khởi đầu. Phần việc của mỗi bậc bị chặn bằng số đếm (``MAX_WORK``), nên thời gian giải có trần; hết phần
việc thì phương án vẫn đúng luật, vẫn không để sự vụ nào chờ khi còn đội nhận thêm được nó (``settle``), và các bước đơn còn
sót được làm nốt bằng một phần việc riêng nhỏ (``polish``).
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from itertools import combinations, permutations, product

SERVICE_S = 15 * 60  # thời gian đưa người lên xuồng/xe tại mỗi điểm
CHAIN = 3  # số lần thế chỗ tối đa trong một chuỗi
# Phần việc tối đa của một bậc: số nhóm được tính giá cộng số lần tìm chỗ. 200 sự vụ, 50 đội thì khoảng 2 tới 3 giây.
MAX_WORK = 100_000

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

    def __init__(
        self,
        needs: Sequence[Need],
        crews: Sequence[Crew],
        start: Trips,
        budget: int = MAX_WORK,
        work: int = 0,
    ) -> None:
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
        self.known: list[dict[Stops, tuple[int, Stops]]] = [{} for _ in crews]
        self.budget = self.limit = budget
        self.work = work
        self.pinned = -1  # sự vụ không được dời trong lúc ``rescue`` sửa phần còn lại
        self.home = [-1] * n
        self.held: list[Stops] = [()] * len(crews)
        for t, stops in enumerate(start):
            kept = tuple(sorted(j for j in stops if self.home[j] < 0))
            if kept and self.price(t, kept) < self.never:  # nhóm sai luật thì bỏ, bước sửa sẽ giao lại
                self.held[t] = kept
                for j in kept:
                    self.home[j] = t
        self.rows: list[dict[Stops, tuple[Stops, dict[int, int]]]] = [{} for _ in crews]
        self.deepen(0)

    # ------------------------------------------------------------------ giá của một đội

    def price(self, t: int, group: Stops) -> int:
        """Giá của đội ``t`` khi nhận đúng nhóm này (chỉ số tăng dần), theo thứ tự ghé tốt nhất."""
        found = self.known[t].get(group)
        if found is None:
            found = self.known[t][group] = self._price(t, group)
        return found[0]

    def _price(self, t: int, group: Stops) -> tuple[int, Stops]:
        self.work += 1
        crew, needs = self.crews[t], self.needs
        if len(group) > crew.stops or not crew.allowed.issuperset(group):
            return self.never, group
        lacking = max(0, sum(needs[j].people for j in group) - crew.seats)
        if lacking and not (crew.idle and len(group) == 1):
            return self.never, group
        best, order = -1, group
        first, between = crew.first, crew.between
        for trip in permutations(group):
            clock, waited, at = crew.free_at_s, 0, -1
            for j in trip:
                clock += first[j] if at < 0 else between[at][j]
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

    def deepen(self, pushes: int) -> None:
        """Mở các bước đẩy tối đa ``pushes`` sự vụ khỏi một đội."""
        self.pushes = pushes
        self._refresh(range(len(self.crews)))

    def _refresh(self, touched: Iterable[int]) -> None:
        """``rows[t][pushed]``: nhóm còn lại khi đội ``t`` bỏ nhóm ``pushed``, và giá phương án đổi bao nhiêu khi đội nhận
        thêm từng sự vụ vào nhóm đó. Giá chỉ tính khi ``ways`` hỏi tới."""
        for t in touched:
            group = self.held[t]
            self.known[t] = {}  # bỏ giá quanh nhóm cũ: bộ nhớ không lớn dần theo số lần sửa
            loose = [x for x in group if x != self.pinned]
            sizes = range(max(0, len(group) + 1 - self.crews[t].stops), min(len(loose), self.pushes) + 1)
            self.rows[t] = {
                pushed: (tuple(x for x in group if x not in pushed), {})
                for size in sizes
                for pushed in combinations(loose, size)
            }
        self.sorted: dict[int, tuple[list[tuple[int, int]], list[tuple[int, int, Stops]]]] = {}

    def ways(self, j: int) -> tuple[list[tuple[int, int]], list[tuple[int, int, Stops]]]:
        """Mọi cách cho ``j`` một chỗ, rẻ trước: (giá, đội) không đẩy ai, đội -1 là "chưa có đội"; (giá, đội, nhóm bị
        đẩy ra)."""
        found = self.sorted.get(j)
        if found is not None:
            return found
        adds, swaps = [(self.out[j], -1)], []
        for t, rows in enumerate(self.rows):
            if t == self.home[j] or j not in self.crews[t].allowed:
                continue
            for pushed, (kept, row) in rows.items():
                extra = row.get(j)
                if extra is None:
                    price = self.price(t, tuple(sorted((*kept, j))))
                    extra = row[j] = price - self.price(t, self.held[t]) if price < self.never else price
                if extra >= self.never:
                    continue
                if pushed:
                    swaps.append((extra, t, pushed))
                else:
                    adds.append((extra, t))
        found = self.sorted[j] = (sorted(adds), sorted(swaps))
        return found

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
        self._place((first,), gain, changed, self.pushes)
        if self.best[0] >= 0:
            return False
        self._apply(self.best[1])
        return True

    def _place(self, waiting: Stops, gain: int, changed: dict[int, Stops], pushes: int) -> None:
        """Tìm chỗ cho mọi sự vụ trong ``waiting``. ``gain``: giá phương án đã đổi bao nhiêu; ``changed``: nhóm mới của
        các đội đã động tới; ``pushes``: còn được đẩy bao nhiêu sự vụ ra khỏi đội đang giữ nó."""
        self.work += 1
        j, later = waiting[0], waiting[1:]
        for t, group in changed.items():  # đội vừa bớt việc
            more = tuple(sorted((*group, j)))
            then = gain + self.price(t, more) - self.price(t, group)
            if then < self.best[0]:
                self._go_on(later, then, {**changed, t: more}, pushes)
        adds, swaps = self.ways(j)
        floor = sum(self.ways(x)[0][0][0] for x in later)
        for extra, t in adds:
            if gain + extra + floor >= self.best[0]:
                break
            if t not in changed:
                group = {t: tuple(sorted((*self.held[t], j)))} if t >= 0 else {}
                self._go_on(later, gain + extra, changed | group, pushes)
        if not pushes:
            return
        for extra, t, pushed in swaps:
            if gain + extra >= self.best[0] or self.work >= self.limit:
                break
            if t not in changed and len(pushed) <= pushes:
                group = tuple(sorted((*(x for x in self.held[t] if x not in pushed), j)))
                self._place((*pushed, *later), gain + extra, {**changed, t: group}, pushes - len(pushed))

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
        if t < 0 or len(self.held[t]) >= self.crews[t].stops:
            return False
        crew, needs = self.crews[t], self.needs
        rest = tuple(x for x in self.held[t] if x != k)
        room = crew.seats - sum(needs[j].people for j in rest)
        waiting = [j for j, at in enumerate(self.home) if at < 0 and j in crew.allowed]
        now = self.price(t, self.held[t])
        best: tuple[int, dict[int, Stops]] = (0, {})
        cost, d = self.ways(k)[0][0]
        for i, j in combinations(waiting, 2):
            if needs[i].people + needs[j].people > room:
                continue
            group = tuple(sorted((*rest, i, j)))
            gain = self.price(t, group) - now - self.out[i] - self.out[j] + cost
            if gain < best[0]:
                best = (gain, {t: group} | ({d: tuple(sorted((*self.held[d], k)))} if d >= 0 else {}))
        if best[0] >= 0:
            return False
        self._apply(best[1])
        return True

    def unreached(self, j: int) -> bool:
        """Sự vụ chưa có đội, hoặc đội của nó không tới tận nơi."""
        t = self.home[j]
        return t < 0 or j in self.crews[t].short

    def left_out(self) -> int:
        """Ba dòng đầu của danh sách mục tiêu."""
        return self.total() // self.w_urgency

    # ------------------------------------------------------------------ cả phương án

    def solve(self) -> None:
        for pushes in range(CHAIN + 1):
            self.deepen(pushes)
            self.search(everyone=False)
            if pushes:
                self.limit = (
                    self.budget * 4 // 5
                )  # chừa một phần năm cho giờ tới, kể cả khi còn nhiều sự vụ phải chờ
                self.rescue()
                self.limit = self.budget
            self.search(everyone=True)
        self.limit = self.budget // 2  # từ đây chỉ gọt giờ tới: nhường phần còn lại cho sự vụ chưa ai tới
        self.rescue(everyone=True)
        self.settle()
        self.polish()

    def search(self, *, everyone: bool) -> None:
        """Sửa tới khi không còn bước nào làm phương án tốt hơn, hoặc hết phần việc. ``everyone=False``: chỉ chuỗi bắt
        đầu từ sự vụ chưa ai tới tận nơi."""
        moved = True
        while moved:
            moved = False
            for j in range(len(self.needs)):
                if self.work >= self.limit:
                    return
                if j == self.pinned:
                    continue
                if everyone or self.unreached(j):
                    moved |= self.step(j)
                moved |= self.one_for_two(j)

    def rescue(self, *, everyone: bool = False) -> None:
        """Hết bước tốt hơn thì thử dành hẳn một đội cho một sự vụ rồi sửa tiếp; tốt hơn thì nhận, không thì về phương án
        cũ. Cần bước này vì mỗi chuỗi chỉ đi qua những phương án tốt dần. Mặc định chỉ xét sự vụ chưa ai tới và chỉ nhận
        khi ít người bị bỏ lại hơn, và giữ sự vụ đó tại chỗ trong lúc sửa phần còn lại, vì sự vụ vừa phải nhường có thể khẩn
        cấp hơn và đòi lại đội ngay. ``everyone``: xét mọi sự vụ, so cả danh sách mục tiêu."""
        again = True
        while again:
            again = False
            for j, t in product(range(len(self.needs)), range(len(self.crews))):
                if self.work >= self.limit:
                    return
                if t == self.home[j] or not (
                    everyone or (self.unreached(j) and j not in self.crews[t].short)
                ):
                    continue
                if self.price(t, (j,)) >= self.never:
                    continue
                before = self.home[:], self.held[:], self.known[:], self.rows[:]
                worth = self.total if everyone else self.left_out
                was, home = worth(), self.home[j]
                rest = {home: tuple(x for x in self.held[home] if x != j)} if home >= 0 else {}
                self.pinned = -1 if everyone else j
                self._apply({**rest, t: (j,)})
                self.search(everyone=False)
                if self.pinned >= 0:
                    self.pinned = -1
                    self._refresh([self.home[j]])
                    self.search(everyone=False)
                if worth() < was:
                    again = True
                else:
                    self.home, self.held, self.known, self.rows = before
                    self.sorted = {}

    def settle(self) -> None:
        """Hết phần việc giữa chừng thì vẫn không để sự vụ nào chờ khi còn đội nhận thêm được nó. Mỗi vòng giao thêm
        được một sự vụ, nên bước này luôn dừng."""
        self.deepen(0)
        while any(self.step(j) for j, t in enumerate(self.home) if t < 0):
            pass

    def polish(self) -> None:
        """Làm nốt các bước chuyển hay đổi chỗ đơn còn sót khi phần việc chính đã hết. Phần việc riêng, một phần mười, nên trần
        thời gian giải vẫn giữ."""
        self.limit = self.work + self.budget // 10
        self.deepen(1)
        moved = True
        while moved and self.work < self.limit:
            moved = False
            for j in range(len(self.needs)):
                moved |= self.work < self.limit and self.step(j)


def improve(
    needs: Sequence[Need], crews: Sequence[Crew], start: Trips, budget: int = MAX_WORK
) -> list[Stops]:
    """Các sự vụ của từng đội (cùng thứ tự với ``crews``), theo thứ tự ghé, sửa dần từ phương án khởi đầu ``start``.

    Còn sự vụ chưa ai tới mà chưa hết phần việc ``budget`` thì làm lại một lần từ phương án rỗng và lấy phương án tốt hơn."""
    board = _Board(needs, crews, start, budget)
    board.solve()
    if board.left_out() and board.work < budget:
        other = _Board(needs, crews, [()] * len(crews), budget, board.work)
        other.solve()
        board = min(board, other, key=_Board.total)
    return [board.order(t) for t in range(len(crews))]


__all__ = ["CHAIN", "MAX_WORK", "SERVICE_S", "Crew", "Need", "Trips", "improve"]
