
import pygame
import queue
import threading
from time import perf_counter

import puzzle
import ui
from algos.uninformed import bfs, dfs
from algos.informed import astar
from algos.extra import divide_and_conquer


DEFAULT_PUZZLE_SIZE = 20
DEFAULT_SCRAMBLE_STEPS = 24

BFS_MAX_NODES = 50000
DFS_MAX_DEPTH = 90
DFS_MAX_NODES = 50000
ASTAR_MAX_NODES = 500000
ASTAR_MAX_SECONDS = 8.0
ASTAR_WEIGHT = 2.0
HINT_MAX_NODES = 180000
HINT_MAX_SECONDS = 3.0
HINT_WEIGHT = 2.2
DC_MAX_NODES = 150000


def newPuzzle(n):
    p = puzzle.Puzzle(n, tuple(range(1, n+1)))
    p.genRandom(scramble_steps=DEFAULT_SCRAMBLE_STEPS)
    return p


def solve_fastest(puzzle_obj, state: tuple[int, ...]) -> tuple[list[str], str]:
    """Try multiple solvers and pick the quickest valid result by wall-clock time."""
    candidates: list[tuple[str, callable]] = [
        (
            "A*",
            lambda p: astar(
                p,
                max_nodes=ASTAR_MAX_NODES,
                max_seconds=ASTAR_MAX_SECONDS,
                heuristic_weight=ASTAR_WEIGHT,
            ),
        ),
        ("D&C", lambda p: divide_and_conquer(p, max_nodes=DC_MAX_NODES)),
        ("BFS", lambda p: bfs(p, max_nodes=BFS_MAX_NODES)),
        ("DFS", lambda p: dfs(p, max_depth=DFS_MAX_DEPTH, max_nodes=DFS_MAX_NODES)),
    ]

    best_name = ""
    best_solution: list[str] | None = None
    best_time = float("inf")

    for name, solver in candidates:
        puzzle_obj.initial_state = state
        t0 = perf_counter()
        result = solver(puzzle_obj)
        dt = perf_counter() - t0

        if result is None:
            continue
        if dt < best_time:
            best_time = dt
            best_name = name
            best_solution = result

    if best_solution is None:
        return [], "No solver found a path"
    return best_solution, f"Fastest: {best_name} ({best_time:.3f}s)"


def solve_fastest_for_state(size: int, state: tuple[int, ...]) -> tuple[list[str], str]:
    """Try multiple solvers from an immutable state snapshot."""
    candidates: list[tuple[str, callable]] = [
        (
            "A*",
            lambda p: astar(
                p,
                max_nodes=ASTAR_MAX_NODES,
                max_seconds=ASTAR_MAX_SECONDS,
                heuristic_weight=ASTAR_WEIGHT,
            ),
        ),
        ("D&C", lambda p: divide_and_conquer(p, max_nodes=DC_MAX_NODES)),
        ("BFS", lambda p: bfs(p, max_nodes=BFS_MAX_NODES)),
        ("DFS", lambda p: dfs(p, max_depth=DFS_MAX_DEPTH, max_nodes=DFS_MAX_NODES)),
    ]

    best_name = ""
    best_solution: list[str] | None = None
    best_time = float("inf")

    for name, solver in candidates:
        p = puzzle.Puzzle(size, state)
        t0 = perf_counter()
        result = solver(p)
        dt = perf_counter() - t0

        if result is None:
            continue
        if dt < best_time:
            best_time = dt
            best_name = name
            best_solution = result

    if best_solution is None:
        return [], "No solver found a path"
    return best_solution, f"Fastest: {best_name} ({best_time:.3f}s)"


def compute_hint(puzzle_obj, state: tuple[int, ...]) -> tuple[str, str]:
    """Return a one-step hint and source algorithm info."""
    puzzle_obj.initial_state = state
    plan = astar(
        puzzle_obj,
        max_nodes=HINT_MAX_NODES,
        max_seconds=HINT_MAX_SECONDS,
        heuristic_weight=HINT_WEIGHT,
    ) or []
    if not plan:
        if puzzle_obj.checkEnd(state):
            return "Already solved", "A*"
        return "No hint found", "A*"
    return plan[0], "A*"

def main():
    pygame.init()
    screen = pygame.display.set_mode((ui.WIN_W, ui.WIN_H))
    pygame.display.set_caption("Top Spin")
    clock = pygame.time.Clock()

    font       = pygame.font.SysFont("arial", 20, bold=True)
    font_small = pygame.font.SysFont("arial", 13)

    p = newPuzzle(DEFAULT_PUZZLE_SIZE)
    state    = p.initial_state
    solution = []  # pending moves from solver
    status_text = ""
    hint_text = ""
    run      = True
    solver_busy = False
    solver_job_id = 0
    solver_result_queue: queue.Queue = queue.Queue()

    def apply(action: str):
        nonlocal state
        if action == "rotate_left":
            state = p.rotate_left(state)
            p.addToLog("LeftR")
        elif action == "rotate_right":
            state = p.rotate_right(state)
            p.addToLog("RightR")
        elif action == "switch":
            state = p.switch(state)
            p.addToLog("Switch")

    initial_state = p.initial_state
    solveAssist = False

    def start_solver(label: str, solver_fn):
        nonlocal solver_busy, solver_job_id, status_text, hint_text, solveAssist, solution
        if solver_busy:
            status_text = "A solver is already running"
            return

        solver_busy = True
        solver_job_id += 1
        current_job = solver_job_id
        solveAssist = True
        solution = []
        hint_text = ""
        status_text = f"Solving with {label}..."

        def worker(job_id: int):
            t0 = perf_counter()
            raw = solver_fn()
            dt = perf_counter() - t0

            if isinstance(raw, tuple):
                moves, msg = raw
            else:
                moves, msg = (raw or []), ""

            solver_result_queue.put((job_id, label, moves, msg, dt))

        threading.Thread(target=worker, args=(current_job,), daemon=True).start()

    while run:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_LEFT:
                    apply("rotate_left")
                elif event.key == pygame.K_RIGHT:
                    apply("rotate_right")
                elif event.key in (pygame.K_SPACE,):
                    apply("switch")

            elif ui.bfs_btn.is_clicked(event):
                snapshot = state
                size = p.size
                start_solver("BFS", lambda: bfs(puzzle.Puzzle(size, snapshot), max_nodes=BFS_MAX_NODES))
            elif ui.dfs_btn.is_clicked(event):
                snapshot = state
                size = p.size
                start_solver(
                    "DFS",
                    lambda: dfs(
                        puzzle.Puzzle(size, snapshot),
                        max_depth=DFS_MAX_DEPTH,
                        max_nodes=DFS_MAX_NODES,
                    ),
                )
            elif ui.astar_btn.is_clicked(event):
                snapshot = state
                size = p.size
                start_solver(
                    "A*",
                    lambda: astar(
                        puzzle.Puzzle(size, snapshot),
                        max_nodes=ASTAR_MAX_NODES,
                        max_seconds=ASTAR_MAX_SECONDS,
                        heuristic_weight=ASTAR_WEIGHT,
                    ),
                )
            elif ui.dc_btn.is_clicked(event):
                snapshot = state
                size = p.size
                start_solver(
                    "D&C",
                    lambda: divide_and_conquer(puzzle.Puzzle(size, snapshot), max_nodes=DC_MAX_NODES),
                )
            elif ui.fast_btn.is_clicked(event):
                snapshot = state
                size = p.size
                start_solver("Fastest", lambda: solve_fastest_for_state(size, snapshot))
            elif ui.hint_btn.is_clicked(event):
                move, source = compute_hint(p, state)
                hint_text = f"{move} ({source})"
                status_text = "Hint ready"
            elif ui.new_btn.is_clicked(event):
                p = newPuzzle(DEFAULT_PUZZLE_SIZE)
                state = p.initial_state
                initial_state = p.initial_state
                solution = []
                solveAssist = False
                solver_busy = False
                solver_job_id += 1
                status_text = f"New game ({DEFAULT_SCRAMBLE_STEPS} scramble steps)"
                hint_text = ""
            elif ui.reset_btn.is_clicked(event):
                state = initial_state
                p.log = {}
                solution = []
                solveAssist = False
                solver_busy = False
                solver_job_id += 1
                status_text = "Reset"
                hint_text = ""

        while not solver_result_queue.empty():
            job_id, label, moves, msg, elapsed = solver_result_queue.get()
            if job_id != solver_job_id:
                continue

            solver_busy = False
            solution = moves
            if msg:
                status_text = msg
            elif moves:
                status_text = f"{label}: {len(moves)} moves ({elapsed:.3f}s)"
            else:
                status_text = f"{label}: no solution found under current limits"

        # Animate one solution step per frame
        if solution:
            apply(solution.pop(0))

        ui.draw(screen, state, p, font, font_small, status_text, hint_text)

        if p.checkEnd(state) and not solveAssist:
            run = False
            print("you won!!!!")

        pygame.display.flip()
        clock.tick(60)

if __name__ == "__main__":
    main()
