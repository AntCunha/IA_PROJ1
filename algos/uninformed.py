from collections import deque
import heapq
from itertools import count
from time import perf_counter
from algos.base import SearchNode, reconstruct_path, successors


def _is_immediate_backtrack(parent_action: str | None, child_action: str | None) -> bool:
    return (
        (parent_action == "rotate_left" and child_action == "rotate_right")
        or (parent_action == "rotate_right" and child_action == "rotate_left")
    )


def bfs(
    puzzle,
    max_nodes: int | None = None,
    max_seconds: float | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """Breadth-First Search — optimal (fewest moves)."""
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)
    t0 = perf_counter()
    expanded = 0
    if puzzle.checkEnd(root.state):
        return []

    frontier = deque([root])
    visited  = {root.state}

    while frontier:
        if max_seconds is not None and perf_counter() - t0 >= max_seconds:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None
        node = frontier.popleft()
        expanded += 1
        for child in successors(node, puzzle):
            if _is_immediate_backtrack(node.action, child.action):
                continue
            if child.state in visited:
                continue
            if puzzle.checkEnd(child.state):
                if expanded_ref is not None:
                    expanded_ref[0] = expanded
                return reconstruct_path(child)
            visited.add(child.state)
            if max_nodes is not None and len(visited) > max_nodes:
                if expanded_ref is not None:
                    expanded_ref[0] = expanded
                return None
            frontier.append(child)

    if expanded_ref is not None:
        expanded_ref[0] = expanded
    return None


def dfs(
    puzzle,
    max_depth: int = 50,
    max_nodes: int | None = None,
    max_seconds: float | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """Depth-First Search (depth-limited) with path-cycle check."""
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    _expanded_ref = expanded_ref if expanded_ref is not None else [0]
    on_path = {root.state}
    found = _dls(
        puzzle,
        root,
        depth_limit=max_depth,
        on_path=on_path,
        expanded_ref=_expanded_ref,
        max_nodes=max_nodes,
        t0=perf_counter(),
        max_seconds=max_seconds,
    )
    if found is None:
        return None
    return reconstruct_path(found)


def ucs(puzzle, max_nodes: int | None = None, expanded_ref: list[int] | None = None) -> list[str] | None:
    """Uniform-Cost Search (optimal for unit costs)."""
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    tie = count()
    frontier: list[tuple[int, int, SearchNode]] = [(0, next(tie), root)]
    best_cost: dict[tuple[int, ...], int] = {root.state: 0}
    expanded = 0

    while frontier:
        g, _, node = heapq.heappop(frontier)
        if g > best_cost.get(node.state, float("inf")):
            continue

        if puzzle.checkEnd(node.state):
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return reconstruct_path(node)

        expanded += 1
        if max_nodes is not None and expanded > max_nodes:
            if expanded_ref is not None:
                expanded_ref[0] = expanded
            return None

        for child in successors(node, puzzle):
            if _is_immediate_backtrack(node.action, child.action):
                continue
            new_cost = child.cost
            if new_cost >= best_cost.get(child.state, float("inf")):
                continue
            best_cost[child.state] = new_cost
            heapq.heappush(frontier, (new_cost, next(tie), child))

    if expanded_ref is not None:
        expanded_ref[0] = expanded
    return None


def _dls(
    puzzle,
    node: SearchNode,
    depth_limit: int,
    on_path: set[tuple[int, ...]],
    expanded_ref: list[int],
    max_nodes: int | None,
    t0: float,
    max_seconds: float | None,
) -> SearchNode | None:
    if max_seconds is not None and perf_counter() - t0 >= max_seconds:
        return None

    if puzzle.checkEnd(node.state):
        return node

    if node.cost >= depth_limit:
        return None

    for child in successors(node, puzzle):
        if _is_immediate_backtrack(node.action, child.action):
            continue
        if child.state in on_path:
            continue

        expanded_ref[0] += 1
        if max_nodes is not None and expanded_ref[0] > max_nodes:
            return None

        on_path.add(child.state)
        found = _dls(
            puzzle,
            child,
            depth_limit,
            on_path,
            expanded_ref,
            max_nodes,
            t0,
            max_seconds,
        )
        if found is None and max_seconds is not None and perf_counter() - t0 >= max_seconds:
            return None
        on_path.remove(child.state)
        if found is not None:
            return found

    return None


def ids(
    puzzle,
    max_depth: int = 50,
    max_nodes: int | None = None,
    max_seconds: float | None = None,
    expanded_ref: list[int] | None = None,
) -> list[str] | None:
    """Iterative Deepening Search (optimal in moves for unit costs)."""
    root = SearchNode(state=puzzle.initial_state, parent=None, action=None, cost=0)

    if puzzle.checkEnd(root.state):
        return []

    _expanded_ref = expanded_ref if expanded_ref is not None else [0]
    t0 = perf_counter()
    for depth in range(max_depth + 1):
        if max_seconds is not None and perf_counter() - t0 >= max_seconds:
            return None
        on_path = {root.state}
        found = _dls(
            puzzle,
            root,
            depth,
            on_path,
            _expanded_ref,
            max_nodes,
            t0,
            max_seconds,
        )
        if found is not None:
            return reconstruct_path(found)
        if max_nodes is not None and _expanded_ref[0] > max_nodes:
            return None

    return None

