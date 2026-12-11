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

Method: layer-synchronous bidirectional BFS that always grows the smaller
frontier and picks, layer by layer, the cheaper of three expansion engines:

* wide frontiers are expanded as Python big-integer bitboards (the raw input
  rows, whose newline bytes act as a wall column, padded with one wall row
  above and below): one layer of the whole maze costs five shift/or
  operations plus a mask;
* thin frontiers are expanded cell by cell on a flat byte grid;
* a frontier of one or two cells that sit at the mouths of straight
  corridors is walked to the corridors' ends in one go with C-level slice
  searches (all cells advance the same number of layers).

Wall-heavy mazes (corridors, perfect mazes) start cell by cell, open ones as
bitboards; the engine then switches with the frontier size.  Because the
search is layer-synchronous and the grid graph is bipartite, the first layer
of one side that touches the other side gives the exact shortest distance.
Only the Python standard library is used; there is no network access.
"""

import os

# Input byte -> cell byte: 1 for an open cell ('.', 'S', 'E'), 0 for a wall
# ('#') or a row separator ('\n').
OPEN = bytes.maketrans(b'.SE#\n', b'\x01\x01\x01\x00\x00')
TO_ASCII = bytes.maketrans(b'\x00\x01', b'01')
FROM_ASCII = bytes.maketrans(b'01', b'\x00\x01')
OPEN_ASCII = bytes.maketrans(b'.SE#\n', b'11100')     # same, as '1'/'0' text

# Tuning (measured on the kit practice file and synthetic profiles).
UP_BASE = 2         # per-cell -> bitboard when a frontier exceeds
UP_SHIFT = 10       #   UP_BASE + (cells >> UP_SHIFT) cells
THIN_CHECKS = 2     # bitboard -> per-cell after this many thin checks in a row
COUNT_MASK = 7      # bitboard frontiers are counted every 8th layer
DENSE_PERMILLE = 470    # start cell by cell above this wall share
JUMP_MAX = 2        # corridor jumps for frontiers of at most this many cells
JUMP_RETRY = 3      # after a failed jump wait 3, 6, 12, ... layers before the
JUMP_GAP_MAX = 64   #   next try (capped), back to 3 after a successful jump


def _span(a, k, step):
    """Slice of the k cells a, a+step, ..., a+(k-1)*step."""
    z = a + k * step
    return slice(a, z if z >= 0 else None, step)


def _jump(A, B, fs, w):
    """Advance a small frontier through straight corridors in one go.

    Every cell of ``fs`` must have exactly one free neighbour; all of them
    then walk their straight corridors for the same k layers (k = the
    shortest run before a side branch), which keeps the search layer-
    synchronous.  Returns ``(k, new_frontier, met)``; ``k == 0`` means no
    jump was made, ``met`` means the other side was reached after k layers.
    """
    runs = []
    k = 1 << 30
    n = len(A)
    for u in fs:
        if A[u + 1]:
            if A[u - 1] or A[u + w] or A[u - w]:
                return 0, 0, 0
            step = 1; side = w; lim = w
        elif A[u - 1]:
            if A[u + w] or A[u - w]:
                return 0, 0, 0
            step = -1; side = w; lim = w
        elif A[u + w]:
            if A[u - w]:
                return 0, 0, 0
            step = w; side = 1; lim = n
        elif A[u - w]:
            step = -w; side = 1; lim = n
        else:
            return 0, 0, 0      # dead end: the generic step handles it
        a = u + step
        b = a + step
        if not A[b] or A[a + side] or A[a - side] or not A[b + step] \
                or A[b + side] or A[b - side]:
            return 0, 0, 0      # run shorter than 3: not worth a jump
        r = A[_span(a, min(lim, k + 1), step)].find(0)   # free run length
        if r < 0:
            r = k + 1
        if r < 3:
            return 0, 0, 0
        j = A[_span(a + side, r - 1, step)].find(1)
        if j >= 0:
            r = j + 1
        j = A[_span(a - side, r - 1, step)].find(1)
        if j >= 0:
            r = j + 1
        if r < 3:
            return 0, 0, 0
        if r < k:
            k = r
        runs.append((u, a, step))
    best = 0
    for u, a, step in runs:
        m = B[_span(a, k, step)].find(0)    # cell visited by the other side
        if m >= 0 and (not best or m + 1 < best):
            best = m + 1
    if best:
        return best, 0, 1
    zero = bytes(k)
    nf = []
    done = []
    for u, a, step in runs:
        sl = _span(a, k, step)
        if A[sl].find(0) >= 0:          # runs overlap: undo, step normally
            one = b'\x01' * k
            for sl2 in done:
                A[sl2] = one
            return 0, 0, 0
        A[sl] = zero
        done.append(sl)
        nf.append(u + k * step)
    return k, nf, 0


def _solve_maze(blk, w):
    """Shortest S->E distance in one maze; ``blk`` is its raw rows joined
    by newlines (row stride ``w`` = columns + 1).  Returns -1 if none."""
    if 35 not in blk:       # no '#': the Manhattan distance is exact
        a = blk.find(b'S')
        b = blk.find(b'E')
        return abs(a // w - b // w) + abs(a % w - b % w)
    L = len(blk)
    n_cells = L + 2 * w
    s = blk.find(b'S') + w
    e = blk.find(b'E') + w
    up = UP_BASE + (n_cells >> UP_SHIFT)
    down = up >> 1
    w1 = w + 1
    d = 0
    retry = 0
    gap = JUMP_RETRY
    pad = b'0' * w
    o = int(pad + blk.translate(OPEN_ASCII) + pad, 2)
    cellwise = (L - o.bit_count()) * 1000 > DENSE_PERMILLE * L
    if cellwise:
        pad = bytes(w)
        A = bytearray(pad + blk.translate(OPEN) + pad)
        B = A[:]
        A[s] = 0
        B[e] = 0
        fs = [s]
        fe = [e]
    else:
        bs = 1 << (n_cells - 1 - s)
        be = 1 << (n_cells - 1 - e)
        ra = o ^ bs
        rb = o ^ be
        cs = ce = 1
    while True:
        if cellwise:
            # ---------------- per-cell mode ----------------
            # The search is symmetric in S and E: swap the sides so that
            # (A, fs) is always the smaller frontier, the one grown next.
            # A/B hold 1 for cells still free for that side.
            while True:
                if len(fs) > len(fe):
                    A, B, fs, fe = B, A, fe, fs
                if len(fs) <= JUMP_MAX and d >= retry:
                    k, v, met = _jump(A, B, fs, w)
                    if k:
                        d += k
                        if met:
                            return d
                        fs = v
                        gap = JUMP_RETRY
                        continue
                    retry = d + gap
                    if gap < JUMP_GAP_MAX:
                        gap += gap
                nxt = []
                for u in fs:
                    v = u + 1
                    if A[v]:
                        if not B[v]:
                            return d + 1
                        A[v] = 0
                        nxt.append(v)
                    v = u - 1
                    if A[v]:
                        if not B[v]:
                            return d + 1
                        A[v] = 0
                        nxt.append(v)
                    v = u + w
                    if A[v]:
                        if not B[v]:
                            return d + 1
                        A[v] = 0
                        nxt.append(v)
                    v = u - w
                    if A[v]:
                        if not B[v]:
                            return d + 1
                        A[v] = 0
                        nxt.append(v)
                if not nxt:
                    return -1
                d += 1
                fs = nxt
                if len(nxt) > up:
                    break
            # ---------------- per-cell -> bitboard ----------------
            # Cell p of the byte grid is bit n_cells-1-p of the integer; the
            # neighbour offsets +-1, +-w are symmetric, so the mirror is
            # harmless.
            ra = int(A.translate(TO_ASCII), 2)
            rb = int(B.translate(TO_ASCII), 2)
            z = bytearray(b'0') * n_cells
            for u in fs:
                z[u] = 49
            bs = int(z, 2)
            z = bytearray(b'0') * n_cells
            for u in fe:
                z[u] = 49
            be = int(z, 2)
            cs = len(fs)
            ce = len(fe)
        cellwise = True
        # ---------------- bitboard mode ----------------
        # ra/rb: cells still free for each side; bs/be: current frontiers;
        # cs/ce: their sizes, refreshed every few layers (bit_count is the
        # dearest operation of a layer).
        thin = 0
        while True:
            if cs > ce:
                ra, rb, bs, be, cs, ce = rb, ra, be, bs, ce, cs
            # Neighbours in 5 operations: y holds offsets +1 and +w,
            # y >> (w+1) the offsets -w and -1.
            y = (bs << 1) | (bs << w)
            n = (y | (y >> w1)) & ra
            if not n:
                return -1
            d += 1
            if n & be:      # a new layer can only meet the other frontier
                return d
            ra ^= n
            bs = n
            if not d & COUNT_MASK:
                cs = n.bit_count()
                if cs < down and ce < up:
                    thin += 1
                    if thin >= THIN_CHECKS:
                        break
                else:
                    thin = 0
        # ---------------- bitboard -> per-cell ----------------
        fmt = '0%db' % n_cells
        A = bytearray(format(ra, fmt).encode().translate(FROM_ASCII))
        B = bytearray(format(rb, fmt).encode().translate(FROM_ASCII))
        t = format(bs, fmt)
        fs = []
        i = t.find('1')
        while i >= 0:
            fs.append(i)
            i = t.find('1', i + 1)
        t = format(be, fmt)
        fe = []
        i = t.find('1')
        while i >= 0:
            fe.append(i)
            i = t.find('1', i + 1)


def solve_batch(data):
    """Solve one whole input file; return the output bytes."""
    if b'\r' in data:
        data = data.replace(b'\r', b'')
    nl = data.find(b'\n')
    total = int(data[:nl])
    pos = nl + 1
    answers = []
    for _ in range(total):
        nl = data.find(b'\n', pos)
        while nl >= 0 and not data[pos:nl].strip():     # skip blank lines
            pos = nl + 1
            nl = data.find(b'\n', pos)
        r, c = data[pos:nl].split()
        w = int(c) + 1
        pos = nl + 1
        end = pos + int(r) * w
        answers.append(str(_solve_maze(data[pos:end], w)))
        pos = end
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
