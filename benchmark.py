import argparse
import statistics
from time import perf_counter

from algos.extra import divide_and_conquer
from algos.informed import astar
from puzzle import Puzzle


def run_once(size: int, scramble_steps: int) -> tuple[tuple[int, ...], float, int, float, int]:
    p = Puzzle(size, tuple(range(1, size + 1)))
    p.genRandom(scramble_steps=scramble_steps)
    state = p.initial_state

    p_astar = Puzzle(size, state)
    t0 = perf_counter()
    r_astar = astar(
        p_astar,
        max_nodes=500000,
        max_seconds=8.0,
        heuristic_weight=2.0,
    )
    ta = perf_counter() - t0
    la = -1 if r_astar is None else len(r_astar)

    p_dc = Puzzle(size, state)
    t0 = perf_counter()
    r_dc = divide_and_conquer(p_dc, max_nodes=200000)
    td = perf_counter() - t0
    ld = -1 if r_dc is None else len(r_dc)

    return state, ta, la, td, ld


def summarize(times: list[float], lengths: list[int]) -> str:
    solved = [t for i, t in enumerate(times) if lengths[i] >= 0]
    solved_len = [l for l in lengths if l >= 0]
    if not solved:
        return "solved 0 | avg_time n/a | avg_moves n/a"

    avg_t = statistics.mean(solved)
    med_t = statistics.median(solved)
    avg_l = statistics.mean(solved_len)
    return (
        f"solved {len(solved)} | avg_time {avg_t:.4f}s | "
        f"median_time {med_t:.4f}s | avg_moves {avg_l:.2f}"
    )


def main():
    parser = argparse.ArgumentParser(description="Benchmark A* vs D&C for Top Spin")
    parser.add_argument("--trials", type=int, default=10, help="Number of random trials")
    parser.add_argument("--size", type=int, default=20, help="Puzzle size")
    parser.add_argument("--scramble", type=int, default=24, help="Scramble steps")
    parser.add_argument(
        "--show-cases",
        action="store_true",
        help="Print per-case timing and move counts",
    )
    args = parser.parse_args()

    astar_times: list[float] = []
    astar_moves: list[int] = []
    dc_times: list[float] = []
    dc_moves: list[int] = []

    print(
        f"Running {args.trials} trials | size={args.size} | scramble={args.scramble}"
    )

    for i in range(args.trials):
        state, ta, la, td, ld = run_once(args.size, args.scramble)
        astar_times.append(ta)
        astar_moves.append(la)
        dc_times.append(td)
        dc_moves.append(ld)

        if args.show_cases:
            a_msg = "no-solution" if la < 0 else f"{la} moves"
            d_msg = "no-solution" if ld < 0 else f"{ld} moves"
            print(
                f"trial {i + 1:02d}: A* {ta:.4f}s ({a_msg}) | D&C {td:.4f}s ({d_msg})"
            )
            print(f"  state head: {state[:8]} ...")

    print("\nA*  -> " + summarize(astar_times, astar_moves))
    print("D&C -> " + summarize(dc_times, dc_moves))

    a_solved = sum(1 for x in astar_moves if x >= 0)
    d_solved = sum(1 for x in dc_moves if x >= 0)

    head_to_head = 0
    wins_astar = 0
    wins_dc = 0
    ties = 0
    for i in range(args.trials):
        if astar_moves[i] >= 0 and dc_moves[i] >= 0:
            head_to_head += 1
            if abs(astar_times[i] - dc_times[i]) < 1e-9:
                ties += 1
            elif astar_times[i] < dc_times[i]:
                wins_astar += 1
            else:
                wins_dc += 1

    print("\nHead-to-head (both solved):", head_to_head)
    print("A* faster:", wins_astar)
    print("D&C faster:", wins_dc)
    print("Ties:", ties)
    print("A* solved:", a_solved, "| D&C solved:", d_solved)


if __name__ == "__main__":
    main()
