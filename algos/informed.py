import heapq
from itertools import count
from time import perf_counter

from algos.base import SearchNode, reconstruct_path, successors
from algos.heuristics import combined_score


def astar(
    puzzle,
    max_nodes: int = 250000,
    max_seconds: float = 3.5,
    heuristic_weight: float = 2.0,
) -> list[str] | None:
    """Weighted A* with practical caps for interactive solving."""
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    tie = count()
    open_heap: list[tuple[int, int, SearchNode]] = []
    best_g: dict[tuple[int, ...], int] = {root.state: 0}

    h0 = combined_score(root.state, puzzle.goal)
    heapq.heappush(open_heap, (h0, next(tie), root))
    expanded = 0
    t0 = perf_counter()

    while open_heap:
        if expanded >= max_nodes:
            return None
        if perf_counter() - t0 >= max_seconds:
            return None

        _, _, node = heapq.heappop(open_heap)
        expanded += 1

        if node.cost > best_g.get(node.state, float("inf")):
            continue

        if puzzle.checkEnd(node.state):
            return reconstruct_path(node)

        for child in successors(node, puzzle):
            g = child.cost
            if g >= best_g.get(child.state, float("inf")):
                continue

            best_g[child.state] = g
            h = combined_score(child.state, puzzle.goal)
            f = g + int(round(heuristic_weight * h))
            heapq.heappush(open_heap, (f, next(tie), child))

    return None
