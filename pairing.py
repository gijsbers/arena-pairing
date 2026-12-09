"""Experimental, UI-independent Arena pairing model. Python 3.10+; no dependencies."""
from dataclasses import dataclass
from math import isfinite
from typing import Iterable


RATING_SYSTEMS = ('club', 'elo')
ELO_MIN, ELO_MAX = 1, 4000
ELO_UNIT = 160.0  # 2.5 cost units = 400 Elo points


def rating_bounds(system):
    if system == 'club': return (1, 10)
    if system == 'elo': return (ELO_MIN, ELO_MAX)
    raise ValueError('Ongeldig speelsterktesysteem')


def clamp(value: float, lower: float = 1, upper: float = 10) -> float:
    return max(lower, min(upper, value))


@dataclass(frozen=True)
class Player:
    id: int
    name: str
    base: float
    performance: float
    ready_seconds: int = 0
    status: str = 'Ready'
    results: tuple[float, ...] = ()  # oldest to newest; 0, .5, 1

    rating_system: str = 'club'

    def __post_init__(self):
        lower, upper = rating_bounds(self.rating_system)
        if not (isfinite(self.base) and lower <= self.base <= upper and
                isfinite(self.performance) and lower <= self.performance <= upper):
            raise ValueError('Invalid strength')
        if self.ready_seconds < 0 or self.status not in {'Ready', 'Playing', 'Paused', 'Stopped'}:
            raise ValueError('Invalid player state')
        if any(x not in (0, .5, 1) for x in self.results):
            raise ValueError('Invalid result')

    @property
    def points(self):
        return sum(self.results)


@dataclass(frozen=True)
class Encounter:
    count: int = 0
    # number of OTHER completed games since the latest mutual game, for each player
    gap_a: int = 0
    gap_b: int = 0

    def __post_init__(self):
        if min(self.count, self.gap_a, self.gap_b) < 0:
            raise ValueError('Negative encounter data')


@dataclass(frozen=True)
class Parameters:
    rating_k: float = .85
    rating_scale: float = 2.5
    rank_bonus_max: float = .45
    repeat_weight: float = .18
    repeat_count_cap: int | None = 4
    repeat_wait_relief: bool = True
    recent_penalties: tuple[float, ...] = (.95, .48, .22)
    cost_limit: float = 1.8
    wait_relax_per_min: float = .08
    max_wait_minutes: float = 8
    cap_relax_per_min: float = .075
    absolute_gap_cap: float = 4
    candidate_wait_bonus: float = .015
    last_pair_fallback: bool = True
    extra_candidates: bool = True


@dataclass(frozen=True)
class Candidate:
    id: int
    previous_meetings: int
    recent: bool
    fallback: bool = False  # outside normal preferences, but within absolute gap cap
    # no virtual strength or score in the public suggestion


def update_strengths(a: float, b: float, result_a: float,
                     params: Parameters = Parameters(), *, rating_system='club') -> tuple[float, float]:
    """Use performance strengths at the start of the game; simultaneous update."""
    lower, upper = rating_bounds(rating_system)
    if result_a not in (0, .5, 1) or not all(isfinite(x) and lower <= x <= upper for x in (a, b)):
        raise ValueError('Invalid game')
    unit = ELO_UNIT if rating_system == 'elo' else 1
    expected = 1 / (1 + 10 ** ((b - a) / (params.rating_scale * unit)))
    delta = params.rating_k * unit * (result_a - expected)
    return clamp(a + delta, lower, upper), clamp(b - delta, lower, upper)


def rank_bonus(p: Player, participants: Iterable[Player], params: Parameters) -> float:
    # All participants who have completed games, including paused and stopped.
    pool = [q for q in participants if q.results and q.id != p.id]
    if len(p.results) < 3 or len(pool) < 2 or p.points <= 0:
        return 0
    percentile = (sum(q.points < p.points for q in pool) +
                  .5 * sum(q.points == p.points for q in pool)) / len(pool)
    return params.rank_bonus_max * max(0, (percentile - .65) / .35) * min(1, len(p.results) / 5)


def form_offset(results: tuple[float, ...]) -> float:
    last = results[-3:]
    if last == (1, 1, 1): return 1
    if last == (0, 0, 0): return -1
    if last[-2:] == (0, 0): return -.8
    if last[-2:] == (1, 1): return .5
    if len(last) == 3 and last[0] == 1 and .5 in last[1:]: return .7
    return 0


def gap_cap(strength: float) -> float:
    # wider in the middle; both players must be protected
    centrality = max(0, 1 - abs(strength - 5.5) / 4.5)
    return 2 + 1.4 * centrality


def suggest(players: Iterable[Player], encounters: dict[tuple[int, int], Encounter] | None = None,
            params: Parameters = Parameters(), *, limit: int | None = 4) -> dict[int, list[Candidate]]:
    """Return Ready rows in wait order; default four candidates, limit=None for all.
    Encounter keys are sorted player IDs; gaps need not be reordered for this model.
    Results are deterministic for the same input. No side effects or auto-pairing.
    """
    everyone = list(players)
    if len({p.id for p in everyone}) != len(everyone):
        raise ValueError('Duplicate player id')
    encounters = encounters or {}
    ready = sorted((p for p in everyone if p.status == 'Ready'), key=lambda p: (-p.ready_seconds, p.id))
    systems = {p.rating_system for p in everyone}
    if len(systems) > 1: raise ValueError('Mixed rating systems')
    system = next(iter(systems), 'club')
    unit = ELO_UNIT if system == 'elo' else 1
    lower, upper = rating_bounds(system)
    def bounded(x): return clamp(x, lower / unit, upper / unit)
    virtual = {p.id: bounded(p.performance / unit + rank_bonus(p, everyone, params)) for p in ready}
    target = {p.id: bounded(virtual[p.id] + form_offset(p.results)) for p in ready}
    def local_cap(x): return 2.5 if system == 'elo' else gap_cap(x)
    output = {}
    for p in ready:
        ranked = []
        extras = []
        for q in ready:
            if p.id == q.id: continue
            h = encounters.get(tuple(sorted((p.id, q.id))), Encounter())
            gap = abs(virtual[p.id] - virtual[q.id])
            wait = min(params.max_wait_minutes, max(p.ready_seconds, q.ready_seconds) / 60)
            cap = min(params.absolute_gap_cap, min(local_cap(virtual[p.id]), local_cap(virtual[q.id])) + params.cap_relax_per_min * wait)
            if gap > params.absolute_gap_cap: continue
            recency = min(h.gap_a, h.gap_b)
            penalty = params.recent_penalties[recency] if h.count and recency < len(params.recent_penalties) else 0
            # Bilateral fit; extra penalty for large mismatches and both players' needs.
            cost = (abs(virtual[q.id] - target[p.id]) + abs(virtual[p.id] - target[q.id])) / 2
            repeat_cost = params.repeat_weight * (h.count if params.repeat_count_cap is None else min(h.count, params.repeat_count_cap)) + penalty
            if params.repeat_wait_relief:
                # Both must have waited; preserve preference for fresh opponents.
                shared_wait = min(p.ready_seconds, q.ready_seconds) / 60
                repeat_cost *= max(.15, 1 - max(0, shared_wait - 2) * .17)
            cost += .25 * max(0, gap - 1.5) ** 2 + repeat_cost
            ordinary = gap <= cap and cost <= params.cost_limit + params.wait_relax_per_min * wait
            order_cost = cost - params.candidate_wait_bonus * min(10, q.ready_seconds / 60)
            row = (order_cost, -q.ready_seconds, q.id, Candidate(q.id, h.count, bool(h.count and recency <= 1), not ordinary))
            if ordinary:
                ranked.append(row)
            elif params.extra_candidates and len(ready) > 2:
                extras.append(row)
        output[p.id] = [row[3] for row in (sorted(ranked) + sorted(extras))[:limit]]
    # With exactly two Ready players, allow the only pairing outside the
    # ordinary cost/local gap filters, but retain the absolute safety cap.
    if params.last_pair_fallback and len(ready) == 2:
        a, b = ready
        if abs(virtual[a.id] - virtual[b.id]) <= params.absolute_gap_cap:
            h = encounters.get(tuple(sorted((a.id, b.id))), Encounter())
            recent = bool(h.count and min(h.gap_a, h.gap_b) <= 1)
            if not output[a.id] or not output[b.id]:
                output[a.id] = [Candidate(b.id, h.count, recent, True)]
                output[b.id] = [Candidate(a.id, h.count, recent, True)]
    return output
