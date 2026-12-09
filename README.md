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

Without those variables it defaults to `/input` and `/output`. Every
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

- **Bidirectional BFS.** Two breadth-first searches grow from `S` and from
  `E` at the same time, layer by layer, always expanding the smaller
  frontier first. The first layer where the frontiers meet yields the exact
  shortest distance (the minimum over that layer's meetings). When one end
  is boxed in a pocket, that side exhausts cheaply instead of paying for
  layer after layer of the wide-open side.
- **Flat grid with a wall border.** The maze is stored as one flat byte
  array padded with a one-cell `#` border, so neighbour lookup is plain
  index arithmetic (`u - 1`, `u + 1`, `u - width`, `u + width`) with no
  bounds checks, no row/column pairs, and no wrapping at the edges.
- **Open-grid fast path.** A maze with no walls at all is answered directly
  by the Manhattan distance between `S` and `E`.
- **Fast byte parsing.** The whole input file is read as bytes and split
  once; mazes are handled as flat byte strings. No per-cell Python objects,
  no dictionaries or sets in the search.
- **Exactness.** Only up/down/left/right moves, no diagonals, no edge
  wrapping, no assumption that mazes are square, and no step cap: a maze is
  reported unreachable only after a frontier is exhausted.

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
  two flat integer distance arrays per maze and nothing per cell beyond
  that, well inside the 1024 MB limit.

## License

MIT — see [LICENSE](LICENSE).
