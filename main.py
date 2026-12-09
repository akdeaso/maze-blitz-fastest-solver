#!/usr/bin/env python3
"""64-Maze Blitz: fastest exact shortest-path solver for batches of grid mazes.

Reads every ``*.in`` file in the input directory (``MAKEFUN_INPUT_DIR``,
default ``/input``) and writes one ``*.out`` file per input into the output
directory (``MAKEFUN_OUTPUT_DIR``, default ``/output``), same stem, one
answer line per maze, in input order, no header.

Input format (per file): first line ``T`` (number of mazes), then per maze a
line ``R C`` followed by ``R`` lines of exactly ``C`` characters: ``.`` open,
``#`` wall, ``S`` start, ``E`` exit.  Exactly one ``S`` and one ``E`` per
maze, on different cells.  The answer per maze is the fewest 4-directional
steps from ``S`` to ``E``, or ``-1`` when ``E`` cannot be reached.

Method: bidirectional breadth-first search on a flat grid padded with a
one-cell wall border, so neighbour lookup needs no bounds checks.  The two
frontiers grow layer by layer; the first layer in which they meet yields the
exact shortest distance (the minimum over that layer's meetings).  A maze
with no walls at all is answered directly by the Manhattan distance.  Only
the Python standard library is used; there is no network access.
"""

import os

WALL = 35  # ord('#')


def _solve_maze(flat, rows, cols, start, goal):
    """Shortest 4-directional distance from start to goal in a flat grid.

    ``flat`` is the maze as ``rows * cols`` bytes ('.', '#', 'S', 'E').
    ``start`` and ``goal`` are flat indices of 'S' and 'E'.  Returns the
    number of steps, or -1 when the goal is unreachable.
    """
    # No walls: the Manhattan distance is the shortest path.
    if WALL not in flat:
        sr, sc = divmod(start, cols)
        gr, gc = divmod(goal, cols)
        return abs(sr - gr) + abs(sc - gc)

    # Pad the grid with a wall border so neighbours never leave the grid.
    width = cols + 2
    size = (rows + 2) * width
    grid = bytearray(b'#' * size)
    for r in range(rows):
        src = r * cols
        dst = (r + 1) * width + 1
        grid[dst:dst + cols] = flat[src:src + cols]
    s = (start // cols + 1) * width + (start % cols) + 1
    e = (goal // cols + 1) * width + (goal % cols) + 1

    dist_s = [-1] * size
    dist_e = [-1] * size
    dist_s[s] = 0
    dist_e[e] = 0
    front_s = [s]
    front_e = [e]
    while front_s and front_e:
        # Always grow the smaller frontier: when one end sits boxed in a
        # pocket, that side exhausts (or meets) cheaply instead of paying
        # for layer after layer of the wide-open side.  Neighbours are
        # unrolled to skip building a tuple per cell.
        if len(front_s) <= len(front_e):
            nxt = []
            best = -1
            for u in front_s:
                du = dist_s[u] + 1
                v = u - 1
                if grid[v] != WALL and dist_s[v] < 0:
                    dist_s[v] = du
                    if dist_e[v] >= 0:
                        cand = du + dist_e[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u + 1
                if grid[v] != WALL and dist_s[v] < 0:
                    dist_s[v] = du
                    if dist_e[v] >= 0:
                        cand = du + dist_e[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u - width
                if grid[v] != WALL and dist_s[v] < 0:
                    dist_s[v] = du
                    if dist_e[v] >= 0:
                        cand = du + dist_e[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u + width
                if grid[v] != WALL and dist_s[v] < 0:
                    dist_s[v] = du
                    if dist_e[v] >= 0:
                        cand = du + dist_e[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
            if best >= 0:
                return best
            front_s = nxt
        else:
            nxt = []
            best = -1
            for u in front_e:
                du = dist_e[u] + 1
                v = u - 1
                if grid[v] != WALL and dist_e[v] < 0:
                    dist_e[v] = du
                    if dist_s[v] >= 0:
                        cand = du + dist_s[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u + 1
                if grid[v] != WALL and dist_e[v] < 0:
                    dist_e[v] = du
                    if dist_s[v] >= 0:
                        cand = du + dist_s[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u - width
                if grid[v] != WALL and dist_e[v] < 0:
                    dist_e[v] = du
                    if dist_s[v] >= 0:
                        cand = du + dist_s[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
                v = u + width
                if grid[v] != WALL and dist_e[v] < 0:
                    dist_e[v] = du
                    if dist_s[v] >= 0:
                        cand = du + dist_s[v]
                        if best < 0 or cand < best:
                            best = cand
                    nxt.append(v)
            if best >= 0:
                return best
            front_e = nxt
    return -1


def solve_batch(data):
    """Solve one whole input file; return the output bytes."""
    lines = data.split(b'\n')
    total = int(lines[0])
    pos = 1
    answers = []
    for _ in range(total):
        r, c = lines[pos].split()
        rows, cols = int(r), int(c)
        pos += 1
        flat = b''.join(lines[pos:pos + rows])
        pos += rows
        answers.append(str(_solve_maze(
            flat, rows, cols,
            flat.find(b'S'), flat.find(b'E'),
        )))
    return ('\n'.join(answers) + '\n').encode('ascii')


def main():
    in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith('.in'):
            continue
        with open(os.path.join(in_dir, name), 'rb') as f:
            data = f.read()
        out = solve_batch(data)
        with open(os.path.join(out_dir, name[:-3] + '.out'), 'wb') as f:
            f.write(out)


if __name__ == '__main__':
    main()
