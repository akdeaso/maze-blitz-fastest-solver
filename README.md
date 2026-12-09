# 64-Maze Blitz: Fastest Python Solver Wins

[![make.fun · 64-Maze Blitz: Fastest Python Solver Wins](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/akdeaso/maze-blitz-fastest-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/akdeaso/maze-blitz-fastest-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Exact shortest-path solver for batches of grid mazes. Pure Python 3.13, standard library only.

## How it works

`main.py` reads the batch from `/input/<id>.in` and writes one answer per maze to `/output/<id>.out`: the fewest 4-directional steps from `S` to `E`, or `-1` if unreachable. stdin/stdout are not used.

The solver is a **bidirectional breadth-first search** over a flat grid padded with walls, sharing one distance array (positive = distance from `S` + 1, negative = -(distance from `E` + 1), 0 = unvisited). The side with the smaller frontier expands next; a meeting is scored exactly from the other side's stored distance, taking the minimum over the whole new layer — so the first meeting found is the true shortest path. If both frontiers stay tiny for many layers the maze is a thin corridor, and the search finishes one-sided from `S` on the same distance array (no restart).

Exact BFS throughout: no heuristics, no diagonal moves, no edge wrapping, no step cap.

## Local results (this machine, Python 3.12)

- All 3 kit examples byte-exact vs reference (`ex1-brief`, `ex2-edges`, `p1-practice`).
- Practice test (40 mazes, 212,393 cells): ~20 ms solve time, ~53 ms end-to-end including Python startup.
- 300 random fuzz mazes + all 12 hidden-test profile shapes (small, random walls, dense walls, rooms+doors, open grids, unreachable pockets, caves, serpentine/spiral, perfect/braided) verified against an independent slow BFS oracle — all exact.
- Deterministic: repeated runs produce byte-identical output.
