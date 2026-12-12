# 64-Maze Blitz: Fastest Python Solver Wins

[![64-Maze Blitz](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Rank](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/akdeaso/maze-blitz-fastest-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)
[![Reward](https://make.fun/badge/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142/akdeaso/maze-blitz-fastest-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142)

Entry for the [make.fun bounty](https://make.fun/bounty/u-bryanphan-64-maze-blitz-fastest-python-solver-wins-c2420142): an exact, fast shortest-path solver for batches of grid mazes, written in Python 3.13 with the standard library only.

## What it does

For every maze in a batch, `main.py` finds the fewest 4-directional steps
from `S` to `E`, or `-1` when `E` cannot be reached. The answer counts
**steps between cells**, not cells on the path.

## Running it

The program reads files, not standard input, and writes files, not standard
output:

```sh
MAKEFUN_INPUT_DIR=/input MAKEFUN_OUTPUT_DIR=/output python3 main.py
```

Without those variables it defaults to `/input` and `/output`. The single
`<id>.in` file in the input directory produces a `<id>.out` file with the
same stem, one answer line per maze, in input order, with no header.

## Input / output format

Input file: first line `T`, the number of mazes. Each maze starts with a
line `R C` (rows, columns), followed by `R` lines of exactly `C` characters:
`.` open, `#` wall, `S` start, `E` exit. Each maze has exactly one `S` and
one `E`, on different cells. Output file: `T` lines, one integer per maze.

Example input:

```text
2
4 5
S.#..
..#..
.#..E
.....
3 3
S#E
###
...
```

Expected output:

```text
8
-1
```

## How the solver works

- **Slim bitboard main.** `main.py` is deliberately small so each run pays
  little to compile it. A maze becomes one Python big integer: open cells
  are 1 bits, walls and the newline at each row end are 0 bits (the newline
  doubles as a wall column, so steps never wrap between rows). Parsing is
  C-level throughout: the batch is read as bytes, each maze is sliced out
  of the raw text, translated to binary digits in one call, and converted
  with `int(..., 2)`.
- **Bidirectional BFS, strict alternation.** Two searches grow from `S`
  and from `E`, one whole layer at a time in strict alternation. One layer
  is a bitboard dilation (`y = f << 1 | f << w`, then
  `(y | y >> (w + 1)) & avail`, where `avail` tracks unvisited open
  cells). With strict alternation on a bipartite grid, the first layer
  that touches the other side's frontier gives the exact distance; a side
  that runs out of cells proves the maze unreachable.
- **Corridor engines, imported lazily.** If after 32 layers both
  frontiers are still only a few cells wide, the maze is a corridor
  system where big-integer layers waste work on the whole board. Only
  then does `main.py` import `corridor.py` (runs without such a maze
  never compile it) and restart that maze with a corridor engine:
  chain-walking Dijkstra over corridor junctions for one-cell-wide
  corridors, jumping long straight runs with C-level `find` searches for
  the next wall or side opening; per-cell bidirectional BFS on a flat
  byte grid for wider corridors.
- **Exactness.** Only up/down/left/right moves, no diagonals, no edge
  wrapping, no assumption that mazes are square, and no step cap.

## Correctness notes

- `S` and `E` are open cells, and the answer is at least 1 whenever they
  are connected (they are never the same cell).
- A maze where `S` or `E` is shut inside a walled pocket returns `-1`;
  the search stops as soon as one frontier runs out of cells.
- Mazes are solved independently and in order; a batch of 64 mazes writes
  exactly 64 answer lines, never a header line and never the answers in
  reverse.
- The solver is deterministic: the same input file always produces the
  same output bytes (the grader runs each entry twice and compares them).
- A single test can hold up to 250,000 cells in total; the solver keeps
  two byte grids or a few big integers per maze, a few hundred kilobytes
  at most, well inside the 1024 MB limit.

## License

MIT — see [LICENSE](LICENSE).
