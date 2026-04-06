import random
from collections import deque


def _apply_action(puzzle, state: tuple[int, ...], action: str) -> tuple[int, ...]:
    if action == "rotate_left":
        return puzzle.rotate_left(state)
    if action == "rotate_right":
        return puzzle.rotate_right(state)
    return puzzle.switch(state)


def _is_immediate_backtrack(prev_action: str | None, next_action: str) -> bool:
    return (
        (prev_action == "rotate_left" and next_action == "rotate_right")
        or (prev_action == "rotate_right" and next_action == "rotate_left")
    )


def random_algorithm(puzzle, max_steps: int = 3000) -> list[str] | None:
    """Random walk with a small anti-loop memory."""
    actions = ["rotate_left", "rotate_right", "switch"]
    state = puzzle.initial_state
    plan: list[str] = []

    if puzzle.checkEnd(state):
        return plan

    recent = deque(maxlen=25)
    recent.append(state)

    for _ in range(max_steps):
        random.shuffle(actions)
        picked = None

        for action in actions:
            nxt = _apply_action(puzzle, state, action)
            if nxt not in recent:
                picked = (action, nxt)
                break

        if picked is None:
            action = random.choice(actions)
            nxt = _apply_action(puzzle, state, action)
        else:
            action, nxt = picked

        state = nxt
        recent.append(state)
        plan.append(action)

        if puzzle.checkEnd(state):
            return plan

    return None


def _build_forward_path(
    parents: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]],
    meet: tuple[int, ...],
) -> list[str]:
    path: list[str] = []
    cur = meet
    while True:
        parent, action = parents[cur]
        if parent is None or action is None:
            break
        path.append(action)
        cur = parent
    path.reverse()
    return path


def _build_goal_path(
    parents: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]],
    meet: tuple[int, ...],
) -> list[str]:
    inverse = {
        "rotate_left": "rotate_right",
        "rotate_right": "rotate_left",
        "switch": "switch",
    }
    path: list[str] = []
    cur = meet
    while True:
        parent, action = parents[cur]
        if parent is None or action is None:
            break
        path.append(inverse[action])
        cur = parent
    return path


def divide_and_conquer(puzzle, max_nodes: int = 60000) -> list[str] | None:
    """Meet-in-the-middle search from start and both valid goals."""
    start = puzzle.initial_state
    goals = [puzzle.goal, puzzle.goal[::-1]]

    if puzzle.checkEnd(start):
        return []

    best_path: list[str] | None = None

    for goal in goals:
        q_f = deque([start])
        q_b = deque([goal])

        p_f: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]] = {
            start: (None, None)
        }
        p_b: dict[tuple[int, ...], tuple[tuple[int, ...] | None, str | None]] = {
            goal: (None, None)
        }

        meet_state: tuple[int, ...] | None = None

        while q_f and q_b:
            if len(p_f) + len(p_b) > max_nodes:
                break

            if len(q_f) <= len(q_b):
                cur = q_f.popleft()
                prev_action = p_f[cur][1]
                for action in ("rotate_left", "rotate_right", "switch"):
                    if _is_immediate_backtrack(prev_action, action):
                        continue
                    nxt = _apply_action(puzzle, cur, action)
                    if nxt in p_f:
                        continue
                    p_f[nxt] = (cur, action)
                    if nxt in p_b:
                        meet_state = nxt
                        q_f.clear()
                        q_b.clear()
                        break
                    q_f.append(nxt)
            else:
                cur = q_b.popleft()
                prev_action = p_b[cur][1]
                for action in ("rotate_left", "rotate_right", "switch"):
                    if _is_immediate_backtrack(prev_action, action):
                        continue
                    nxt = _apply_action(puzzle, cur, action)
                    if nxt in p_b:
                        continue
                    p_b[nxt] = (cur, action)
                    if nxt in p_f:
                        meet_state = nxt
                        q_f.clear()
                        q_b.clear()
                        break
                    q_b.append(nxt)

        if meet_state is None:
            continue

        left_path = _build_forward_path(p_f, meet_state)
        right_path = _build_goal_path(p_b, meet_state)
        candidate = left_path + right_path

        if best_path is None or len(candidate) < len(best_path):
            best_path = candidate

    return best_path
