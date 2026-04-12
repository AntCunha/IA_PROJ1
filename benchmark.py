import argparse
import statistics
import tracemalloc
from dataclasses import dataclass
from pathlib import Path
from time import perf_counter

from algos.extra import divide_and_conquer, random_algorithm
from algos.heuristics import h_gaps, h_inversions, h_missorted
from algos.informed import astar, greedy_best_first, weighted_astar
from algos.uninformed import bfs, dfs, ids, ucs
from puzzle import Puzzle


@dataclass
class RunResult:
    case_id: int
    size: int
    algorithm: str
    solved: bool
    moves: int
    time_s: float
    peak_kib: float
    expanded: int = -1


DEFAULT_SIZE_LIMITS = {
    "bfs": 10,
    "dfs": 10,
    "ids": 10,
    "ucs": 10,
    "greedy": 20,
    "astar": 20,
    "wastar": 20,
    "dc": 20,
    "random": 20,
    "astar_gaps": 20,
    "astar_miss": 20,
    "astar_inv": 20,
    "greedy_gaps": 20,
    "greedy_miss": 20,
    "greedy_inv": 20,
}


def parse_state_line(line: str) -> tuple[int, ...] | None:
    stripped = line.strip()
    if not stripped or stripped.startswith("#"):
        return None

    chunks = [x for x in stripped.replace(",", " ").split() if x]
    if not chunks:
        return None

    values = tuple(int(x) for x in chunks)
    n = len(values)
    if set(values) != set(range(1, n + 1)):
        raise ValueError(
            f"Invalid state '{line.strip()}': values must be a permutation of 1..{n}."
        )
    return values


def read_states_from_file(path: Path) -> list[tuple[int, ...]]:
    states: list[tuple[int, ...]] = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        parsed = parse_state_line(ln)
        if parsed is not None:
            states.append(parsed)

    if not states:
        raise ValueError(f"No valid states found in '{path}'.")
    return states


def generate_random_cases(size: int, trials: int, scramble_steps: int) -> list[tuple[int, ...]]:
    cases: list[tuple[int, ...]] = []
    for _ in range(trials):
        p = Puzzle(size, tuple(range(1, size + 1)))
        p.genRandom(scramble_steps=scramble_steps)
        cases.append(p.initial_state)
    return cases


def get_solver(name: str):
    name = name.lower()
    if name == "bfs":
        return lambda p, expanded_ref=None: bfs(p, max_nodes=120000, expanded_ref=expanded_ref)
    if name == "dfs":
        return lambda p, expanded_ref=None: dfs(p, max_depth=90, max_nodes=120000, expanded_ref=expanded_ref)
    if name == "ids":
        return lambda p, expanded_ref=None: ids(p, max_depth=80, max_nodes=160000, expanded_ref=expanded_ref)
    if name == "ucs":
        return lambda p, expanded_ref=None: ucs(p, max_nodes=180000, expanded_ref=expanded_ref)
    if name == "greedy":
        return lambda p, expanded_ref=None: greedy_best_first(p, max_nodes=500000, max_seconds=8.0, expanded_ref=expanded_ref)
    if name == "astar":
        return lambda p, expanded_ref=None: astar(p, max_nodes=500000, max_seconds=8.0, heuristic_weight=1.0, expanded_ref=expanded_ref)
    if name == "wastar":
        return lambda p, expanded_ref=None: weighted_astar(p, max_nodes=500000, max_seconds=8.0, heuristic_weight=2.0, expanded_ref=expanded_ref)
    if name == "dc":
        return lambda p, expanded_ref=None: divide_and_conquer(p, max_nodes=200000)
    if name == "random":
        return lambda p, expanded_ref=None: random_algorithm(p, max_steps=5000)
    if name == "astar_gaps":
        return lambda p, expanded_ref=None: astar(p, max_nodes=500000, max_seconds=8.0, heuristic_weight=1.0, heuristic_fn=h_gaps, expanded_ref=expanded_ref)
    if name == "astar_miss":
        return lambda p, expanded_ref=None: astar(p, max_nodes=500000, max_seconds=8.0, heuristic_weight=1.0, heuristic_fn=h_missorted, expanded_ref=expanded_ref)
    if name == "astar_inv":
        return lambda p, expanded_ref=None: astar(p, max_nodes=500000, max_seconds=8.0, heuristic_weight=1.0, heuristic_fn=h_inversions, expanded_ref=expanded_ref)
    if name == "greedy_gaps":
        return lambda p, expanded_ref=None: greedy_best_first(p, max_nodes=500000, max_seconds=8.0, heuristic_fn=h_gaps, expanded_ref=expanded_ref)
    if name == "greedy_miss":
        return lambda p, expanded_ref=None: greedy_best_first(p, max_nodes=500000, max_seconds=8.0, heuristic_fn=h_missorted, expanded_ref=expanded_ref)
    if name == "greedy_inv":
        return lambda p, expanded_ref=None: greedy_best_first(p, max_nodes=500000, max_seconds=8.0, heuristic_fn=h_inversions, expanded_ref=expanded_ref)
    raise ValueError(f"Unknown algorithm: {name}")


def run_solver(size: int, state: tuple[int, ...], algorithm: str) -> RunResult:
    p = Puzzle(size, state)
    solver = get_solver(algorithm)
    expanded_ref = [0]

    tracemalloc.start()
    t0 = perf_counter()
    path = solver(p, expanded_ref=expanded_ref)
    elapsed = perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    solved = path is not None
    return RunResult(
        case_id=-1,
        size=size,
        algorithm=algorithm,
        solved=solved,
        moves=(-1 if path is None else len(path)),
        time_s=elapsed,
        peak_kib=peak_bytes / 1024.0,
        expanded=expanded_ref[0],
    )


def summarize(results: list[RunResult], algorithm: str) -> str:
    subset = [r for r in results if r.algorithm == algorithm]
    if not subset:
        return f"{algorithm}: no runs"

    solved = [r for r in subset if r.solved]
    solved_times = [r.time_s for r in solved]
    solved_moves = [r.moves for r in solved]
    all_memory = [r.peak_kib for r in subset]

    base = f"{algorithm}: solved {len(solved)}/{len(subset)}"
    solved_expanded = [r.expanded for r in solved if r.expanded >= 0]
    if solved:
        base += (
            f" | avg_time {statistics.mean(solved_times):.4f}s"
            f" | med_time {statistics.median(solved_times):.4f}s"
            f" | avg_moves {statistics.mean(solved_moves):.2f}"
        )
        if solved_expanded:
            base += f" | avg_expanded {statistics.mean(solved_expanded):.0f}"
    else:
        base += " | avg_time n/a | med_time n/a | avg_moves n/a | avg_expanded n/a"

    base += f" | avg_peak_mem {statistics.mean(all_memory):.1f} KiB"
    return base


def write_results_txt(path: Path, all_results: list[RunResult], algorithms: list[str]) -> None:
    lines: list[str] = []
    lines.append("Per-case results")
    lines.append("case,size,algorithm,solved,moves,expanded,time_s,peak_kib")

    for r in all_results:
        lines.append(
            f"{r.case_id},{r.size},{r.algorithm},{int(r.solved)},{r.moves},{r.expanded},{r.time_s:.6f},{r.peak_kib:.2f}"
        )

    lines.append("")
    lines.append("Summary")
    for algo in algorithms:
        lines.append(summarize(all_results, algo))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def choose_algorithms(raw: str) -> list[str]:
    if raw.strip().lower() == "all":
        return [
            "bfs", "dfs", "ids", "ucs",
            "greedy", "astar", "wastar", "dc", "random",
            "astar_gaps", "astar_miss", "astar_inv",
            "greedy_gaps", "greedy_miss", "greedy_inv",
        ]

    algos = [x.strip().lower() for x in raw.split(",") if x.strip()]
    if not algos:
        raise ValueError("No algorithms selected.")
    for algo in algos:
        get_solver(algo)  # validation
    return algos


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark search algorithms for Top Spin")
    parser.add_argument("--trials", type=int, default=8, help="Random trials per size (when not using --states-file)")
    parser.add_argument("--sizes", type=str, default="10,20", help="Comma-separated sizes, e.g. 10,20")
    parser.add_argument("--scramble", type=int, default=24, help="Scramble steps for random instances")
    parser.add_argument("--algorithms", type=str, default="all", help="all or comma-separated list")
    parser.add_argument("--states-file", type=str, default="", help="Text file with one state per line")
    parser.add_argument("--out", type=str, default="results/benchmark_results.txt", help="Output txt file")
    parser.add_argument(
        "--force-all-sizes",
        action="store_true",
        help="Disable safety size limits and run selected algorithms on every size",
    )
    args = parser.parse_args()

    sizes = [int(x.strip()) for x in args.sizes.split(",") if x.strip()]
    algorithms = choose_algorithms(args.algorithms)

    state_pool: list[tuple[int, ...]] | None = None
    if args.states_file:
        state_pool = read_states_from_file(Path(args.states_file))

    all_results: list[RunResult] = []
    case_id = 0

    print(f"Algorithms: {', '.join(algorithms)}")
    print(f"Sizes: {sizes}")

    for size in sizes:
        if state_pool is None:
            states = generate_random_cases(size=size, trials=args.trials, scramble_steps=args.scramble)
        else:
            states = [s for s in state_pool if len(s) == size]
            if not states:
                print(f"Skipping size={size}: no matching states in file")
                continue

        print(f"\nRunning size={size} with {len(states)} case(s)")

        for state in states:
            case_id += 1
            print(f"  case {case_id:03d}")

            for algo in algorithms:
                limit = DEFAULT_SIZE_LIMITS.get(algo, 50)
                if (not args.force_all_sizes) and size > limit:
                    print(f"    {algo:<7} skipped (size>{limit})")
                    continue

                result = run_solver(size=size, state=state, algorithm=algo)
                result.case_id = case_id
                all_results.append(result)

                moves_msg = "-" if result.moves < 0 else str(result.moves)
                solved_msg = "yes" if result.solved else "no"
                print(
                    f"    {algo:<7} solved={solved_msg} moves={moves_msg:<4} "
                    f"time={result.time_s:.4f}s mem={result.peak_kib:.1f}KiB"
                )

    out_path = Path(args.out)
    write_results_txt(out_path, all_results, algorithms)

    print("\nSummary")
    for algo in algorithms:
        print("  " + summarize(all_results, algo))
    print(f"\nSaved results to: {out_path}")


if __name__ == "__main__":
    main()
