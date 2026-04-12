import heapq
from itertools import count
from time import perf_counter
from typing import Callable

from algos.base import SearchNode, reconstruct_path, successors
from algos.heuristics import combined_score

HeuristicFn = Callable[[tuple, tuple], int]


def weighted_astar(
    puzzle,
    max_nodes: int = 250000,
    max_seconds: float = 3.5,
    heuristic_weight: float = 1.0,
    heuristic_fn: HeuristicFn | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """Weighted A* with practical caps for interactive solving."""
    h_fn = heuristic_fn or combined_score
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    tie = count()
    open_heap: list[tuple[int, int, SearchNode]] = []
    best_g: dict[tuple[int, ...], int] = {root.state: 0}

    h0 = h_fn(root.state, puzzle.goal)
    heapq.heappush(open_heap, (h0, next(tie), root))
    expanded = 0
    t0 = perf_counter()

    while open_heap:
        if expanded >= max_nodes:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None
        if perf_counter() - t0 >= max_seconds:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None

        _, _, node = heapq.heappop(open_heap)
        expanded += 1

        if node.cost > best_g.get(node.state, float("inf")):
            continue

        if puzzle.checkEnd(node.state):
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return reconstruct_path(node)

        for child in successors(node, puzzle):
            g = child.cost
            if g >= best_g.get(child.state, float("inf")):
                continue

            best_g[child.state] = g
            h = h_fn(child.state, puzzle.goal)
            f = g + int(round(heuristic_weight * h))
            heapq.heappush(open_heap, (f, next(tie), child))

    if expanded_ref is not None:
        expanded_ref[0] = expanded
    return None


def astar(
    puzzle,
    max_nodes: int = 250000,
    max_seconds: float = 3.5,
    heuristic_weight: float = 1.0,
    heuristic_fn: HeuristicFn | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """A* wrapper (heuristic_weight=1.0 is classical A*)."""
    return weighted_astar(
        puzzle,
        max_nodes=max_nodes,
        max_seconds=max_seconds,
        heuristic_weight=heuristic_weight,
        heuristic_fn=heuristic_fn,
        expanded_ref=expanded_ref,
    )


def greedy_best_first(
    puzzle,
    max_nodes: int = 250000,
    max_seconds: float = 3.5,
    heuristic_fn: HeuristicFn | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """Greedy Best-First Search ordered only by heuristic value."""
    h_fn = heuristic_fn or combined_score
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    tie = count()
    open_heap: list[tuple[int, int, SearchNode]] = []
    visited: set[tuple[int, ...]] = set()

    h0 = h_fn(root.state, puzzle.goal)
    heapq.heappush(open_heap, (h0, next(tie), root))
    expanded = 0
    t0 = perf_counter()

    while open_heap:
        if expanded >= max_nodes:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None
        if perf_counter() - t0 >= max_seconds:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None

        _, _, node = heapq.heappop(open_heap)
        if node.state in visited:
            continue
        visited.add(node.state)
        expanded += 1

        if puzzle.checkEnd(node.state):
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return reconstruct_path(node)

        for child in successors(node, puzzle):
            if child.state in visited:
                continue
            h = h_fn(child.state, puzzle.goal)
            heapq.heappush(open_heap, (h, next(tie), child))

    if expanded_ref is not None:
        expanded_ref[0] = expanded
    return None
