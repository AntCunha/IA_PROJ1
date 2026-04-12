import math
from typing import Iterable

from puzzle import SWITCH_SIZE


def _reversed_goal(goal: tuple[int, ...]) -> tuple[int, ...]:
    return goal[::-1]


def n_missorted_ratio(state: tuple[int, ...], goal: tuple[int, ...]) -> float:
    """Fraction of pieces that are not in the expected index."""
    n = len(state)
    if n == 0:
        return 0.0

    rev_goal = _reversed_goal(goal)
    miss_goal = sum(1 for i, v in enumerate(state) if v != goal[i])
    miss_rev = sum(1 for i, v in enumerate(state) if v != rev_goal[i])
    return min(miss_goal, miss_rev) / n


def _inversion_count(values: Iterable[int]) -> int:
    arr = list(values)
    inv = 0
    for i in range(len(arr)):
        ai = arr[i]
        for j in range(i + 1, len(arr)):
            if ai > arr[j]:
                inv += 1
    return inv


def unbalanced_ratio(state: tuple[int, ...], goal: tuple[int, ...]) -> float:
    """Normalized inversion count as a measure of global disorder."""
    n = len(state)
    if n < 2:
        return 0.0

    rank_goal = {value: i for i, value in enumerate(goal)}
    rank_rev = {value: i for i, value in enumerate(_reversed_goal(goal))}

    encoded_goal = [rank_goal[v] for v in state]
    encoded_rev = [rank_rev[v] for v in state]

    max_inv = n * (n - 1) / 2
    inv = min(_inversion_count(encoded_goal), _inversion_count(encoded_rev))
    return inv / max_inv


def _adjacency_gaps(state: tuple[int, ...], n: int) -> int:
    """Count adjacent pairs that are not consecutive modulo n."""
    gaps = 0
    for i in range(n):
        a = state[i]
        b = state[(i + 1) % n]
        consecutive = ((a % n) + 1) == b
        if not consecutive:
            gaps += 1
    return gaps


def gaps_ratio(state: tuple[int, ...], goal: tuple[int, ...]) -> float:
    """Fraction of broken circular adjacencies."""
    n = len(state)
    if n == 0:
        return 0.0

    gaps_forward = _adjacency_gaps(state, n)
    gaps_reverse = _adjacency_gaps(state[::-1], n)
    return min(gaps_forward, gaps_reverse) / n


def combined_ratio(
    state: tuple[int, ...],
    goal: tuple[int, ...],
    w_missorted: float = 0.4,
    w_unbalanced: float = 0.3,
    w_gaps: float = 0.3,
) -> float:
    """Weighted mix of the three README heuristics."""
    miss = n_missorted_ratio(state, goal)
    unb = unbalanced_ratio(state, goal)
    gap = gaps_ratio(state, goal)
    return w_missorted * miss + w_unbalanced * unb + w_gaps * gap


def combined_score(state: tuple[int, ...], goal: tuple[int, ...]) -> int:
    """Integer score used by A* priority queue."""
    return int(round(100 * combined_ratio(state, goal)))


def h_gaps(state: tuple[int, ...], goal: tuple[int, ...]) -> int:
    n = len(state)
    b = min(_adjacency_gaps(state, n), _adjacency_gaps(state[::-1], n))
    return math.ceil(b / (SWITCH_SIZE + 1))


def h_missorted(state: tuple[int, ...], goal: tuple[int, ...]) -> int:
    n = len(state)
    rev_goal = _reversed_goal(goal)
    best = n
    for i in range(n):
        rotated = state[i:] + state[:i]
        m = min(
            sum(1 for a, b in zip(rotated, goal) if a != b),
            sum(1 for a, b in zip(rotated, rev_goal) if a != b),
        )
        if m < best:
            best = m
        if best == 0:
            break
    return math.ceil(best / SWITCH_SIZE)


def h_inversions(state: tuple[int, ...], goal: tuple[int, ...]) -> int:
    rank_fwd = {v: i for i, v in enumerate(goal)}
    rank_rev = {v: i for i, v in enumerate(_reversed_goal(goal))}
    inv_fwd = _inversion_count(rank_fwd[v] for v in state)
    inv_rev = _inversion_count(rank_rev[v] for v in state)
    dist = min(inv_fwd, inv_rev)
    max_pairs = SWITCH_SIZE * (SWITCH_SIZE - 1) // 2
    return math.ceil(dist / max_pairs)


HEURISTICS: dict[str, callable] = {
    "combined_score": combined_score,
    "h_gaps":         h_gaps,
    "h_missorted":    h_missorted,
    "h_inversions":   h_inversions,
}
