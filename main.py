"""64-Maze Blitz: exact shortest-path solver (BFS), pure Python 3.13 stdlib.

Reads a batch of mazes from /input/<id>.in and writes one answer per maze
to /output/<id>.out: the fewest 4-directional steps from 'S' to 'E', or -1
if unreachable. stdin/stdout are not used.

Method: bidirectional breadth-first search over a flat grid padded with
walls, with one shared distance array (positive = distance from 'S' + 1,
negative = -(distance from 'E' + 1), 0 = unvisited). The side with the
smaller frontier expands next; a meeting is scored exactly from the other
side's stored distance, taking the minimum over the whole new layer. If
both frontiers stay tiny for many layers the maze is a thin corridor, so
the search finishes one-sided from 'S' (same distance array, no restart).
Exact: plain BFS, no heuristic, no diagonal moves, no wrapping.
"""
import sys, os

TVIS = bytes(1 if b == 35 else 0 for b in range(256))  # '#' -> 1, else -> 0
_SWITCH_LAYERS = 60
_SWITCH_CELLS = 6


def parse(data):
    lines = data.split(b'\n')
    t = int(lines[0])
    pos = 1
    mazes = []
    for _ in range(t):
        R, C = map(int, lines[pos].split())
        pos += 1
        rows = lines[pos:pos + R]
        pos += R
        s = e = None
        for r, row in enumerate(rows):
            if s is None:
                j = row.find(b'S')
                if j >= 0:
                    s = (r, j)
            if e is None:
                j = row.find(b'E')
                if j >= 0:
                    e = (r, j)
        mazes.append((R, C, rows, s, e))
    return mazes


def _finish(frontier, dist, walls, end, d, W):
    """One-sided BFS from 'S', continuing from frontier at distance d."""
    while frontier:
        nxt = []
        ap = nxt.append
        nd = d + 1
        for idx in frontier:
            if idx == end:
                return d
            nb = idx - W
            if dist[nb] <= 0 and not walls[nb]:
                dist[nb] = nd + 1
                ap(nb)
            nb = idx + W
            if dist[nb] <= 0 and not walls[nb]:
                dist[nb] = nd + 1
                ap(nb)
            nb = idx - 1
            if dist[nb] <= 0 and not walls[nb]:
                dist[nb] = nd + 1
                ap(nb)
            nb = idx + 1
            if dist[nb] <= 0 and not walls[nb]:
                dist[nb] = nd + 1
                ap(nb)
        frontier = nxt
        d = nd
    return -1


def solve_one(R, C, rows, s, e):
    if s is None or e is None:
        return -1
    W = C + 2
    n = (R + 2) * W
    walls = bytearray(b'\x01' * n)
    for r, row in enumerate(rows):
        walls[(r + 1) * W + 1:(r + 1) * W + 1 + C] = row.translate(TVIS)
    start = (s[0] + 1) * W + s[1] + 1
    end = (e[0] + 1) * W + e[1] + 1
    dist = [0] * n
    dist[start] = 1
    dist[end] = -1
    fA = [start]
    fB = [end]
    da = db = 0
    BIG = 10 ** 9
    while True:
        if len(fA) <= len(fB):
            nxt = []
            ap = nxt.append
            best = BIG
            nd = da + 1
            for idx in fA:
                nb = idx - W
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = nd + 1
                    ap(nb)
                elif v < 0 and nd - v - 1 < best:
                    best = nd - v - 1
                nb = idx + W
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = nd + 1
                    ap(nb)
                elif v < 0 and nd - v - 1 < best:
                    best = nd - v - 1
                nb = idx - 1
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = nd + 1
                    ap(nb)
                elif v < 0 and nd - v - 1 < best:
                    best = nd - v - 1
                nb = idx + 1
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = nd + 1
                    ap(nb)
                elif v < 0 and nd - v - 1 < best:
                    best = nd - v - 1
            if best != BIG:
                return best
            if not nxt:
                return -1
            da = nd
            fA = nxt
            if da + db >= _SWITCH_LAYERS and len(fA) <= _SWITCH_CELLS and len(fB) <= _SWITCH_CELLS:
                return _finish(fA, dist, walls, end, da, W)
        else:
            nxt = []
            ap = nxt.append
            best = BIG
            nd = db + 1
            for idx in fB:
                nb = idx - W
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = -(nd + 1)
                    ap(nb)
                elif v > 0 and nd + v - 1 < best:
                    best = nd + v - 1
                nb = idx + W
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = -(nd + 1)
                    ap(nb)
                elif v > 0 and nd + v - 1 < best:
                    best = nd + v - 1
                nb = idx - 1
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = -(nd + 1)
                    ap(nb)
                elif v > 0 and nd + v - 1 < best:
                    best = nd + v - 1
                nb = idx + 1
                v = dist[nb]
                if v == 0 and not walls[nb]:
                    dist[nb] = -(nd + 1)
                    ap(nb)
                elif v > 0 and nd + v - 1 < best:
                    best = nd + v - 1
            if best != BIG:
                return best
            if not nxt:
                return -1
            db = nd
            fB = nxt
            if da + db >= _SWITCH_LAYERS and len(fA) <= _SWITCH_CELLS and len(fB) <= _SWITCH_CELLS:
                return _finish(fA, dist, walls, end, da, W)


def solve_data(data):
    return [solve_one(R, C, rows, s, e) for R, C, rows, s, e in parse(data)]


def main(argv):
    if len(argv) >= 3:
        in_path, out_path = argv[1], argv[2]
    elif len(argv) == 2:
        in_path, out_path = argv[1], argv[1] + '.out'
    else:
        in_dir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
        out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
        names = os.listdir(in_dir)
        in_path = in_dir + '/' + names[0]
        out_path = out_dir + '/' + names[0][:-3] + '.out'
    with open(in_path, 'rb') as fh:
        data = fh.read()
    ans = solve_data(data)
    out = ('\n'.join(str(a) for a in ans) + '\n').encode()
    d = os.path.dirname(out_path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(out_path, 'wb') as fh:
        fh.write(out)


if __name__ == '__main__':
    main(sys.argv)
