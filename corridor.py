"""Corridor engines for 64-Maze Blitz, imported lazily by main.py
only when a maze turns out to be a corridor system, so runs without
one never pay to compile this file."""

MARKS = bytes.maketrans(b"SE\n", b"\x01\x02#")
OPEN = bytes(0 if i == 35 else 1 for i in range(256))


def padded(grid, width):
    return bytearray(b"#" * width) + bytearray(grid.translate(MARKS)) \
        + bytearray(b"#" * width)


def solve_cells(grid, width):
    """Per-cell bidirectional BFS; marks live in the grid (1/3 seen and
    frontier from S, 2/4 from E, 35 wall)."""
    g = padded(grid, width)
    front_a = [g.find(1)]
    front_b = [g.find(2)]
    g[front_a[0]] = 3
    g[front_b[0]] = 4
    dist = 0
    while front_a and front_b:
        nxt = []
        append = nxt.append
        for p in front_a:
            g[p] = 1
            q = p - 1
            cell = g[q]
            if cell == 46:
                g[q] = 3
                append(q)
            elif cell == 4:
                return dist + 1
            q = p + 1
            cell = g[q]
            if cell == 46:
                g[q] = 3
                append(q)
            elif cell == 4:
                return dist + 1
            q = p - width
            cell = g[q]
            if cell == 46:
                g[q] = 3
                append(q)
            elif cell == 4:
                return dist + 1
            q = p + width
            cell = g[q]
            if cell == 46:
                g[q] = 3
                append(q)
            elif cell == 4:
                return dist + 1
        dist += 1
        front_a = nxt
        if not front_a:
            break
        nxt = []
        append = nxt.append
        for p in front_b:
            g[p] = 2
            q = p - 1
            cell = g[q]
            if cell == 46:
                g[q] = 4
                append(q)
            elif cell == 3:
                return dist + 1
            q = p + 1
            cell = g[q]
            if cell == 46:
                g[q] = 4
                append(q)
            elif cell == 3:
                return dist + 1
            q = p - width
            cell = g[q]
            if cell == 46:
                g[q] = 4
                append(q)
            elif cell == 3:
                return dist + 1
            q = p + width
            cell = g[q]
            if cell == 46:
                g[q] = 4
                append(q)
            elif cell == 3:
                return dist + 1
        dist += 1
        front_b = nxt
    return -1


def solve_chains(grid, width):
    """Dijkstra over corridor junctions.  Walking a chain marks its
    interior cells 5 so each chain is walked once; long straight runs
    are jumped by finding the next wall or side opening at C level.
    Distances are integers, so a dict of buckets replaces a heap."""
    g = padded(grid, width)
    start = g.find(1)
    goal = g.find(2)
    dist = [-1] * len(g)
    dist[start] = 0
    buckets = {0: [start]}
    pending = 1
    cur = 0
    while pending:
        while cur not in buckets:
            cur += 1
        for p in buckets.pop(cur):
            pending -= 1
            if dist[p] != cur:
                continue
            if p == goal:
                return cur
            for q in (p - 1, p + 1, p - width, p + width):
                cell = g[q]
                if cell == 35 or cell == 5:
                    continue
                prev, node, length = p, q, 1
                while True:
                    if node == goal or g[node] == 5:
                        break
                    nxt = -1
                    count = 0
                    r = node - 1
                    if r != prev and g[r] != 35:
                        count += 1
                        nxt = r
                    r = node + 1
                    if r != prev and g[r] != 35:
                        count += 1
                        nxt = r
                    r = node - width
                    if r != prev and g[r] != 35:
                        count += 1
                        nxt = r
                    r = node + width
                    if r != prev and g[r] != 35:
                        count += 1
                        nxt = r
                    if count != 1:
                        break
                    step = nxt - node
                    if step == 1 and prev == node - 1:
                        row = node - node % width
                        wall = g.find(35, node, row + width)
                        if wall - node > 6:
                            above = g[node - width + 1:wall - width] \
                                .translate(OPEN).find(1)
                            below = g[node + width + 1:wall + width] \
                                .translate(OPEN).find(1)
                            stop = wall - 1
                            if above >= 0:
                                stop = min(stop, node + 1 + above)
                            if below >= 0:
                                stop = min(stop, node + 1 + below)
                            hit = g.find(2, node, wall)
                            if hit >= 0:
                                stop = min(stop, hit)
                            if stop > node:
                                g[node:stop] = b"\x05" * (stop - node)
                                length += stop - node
                                prev, node = stop - 1, stop
                                continue
                    elif step == -1 and prev == node + 1:
                        row = node - node % width
                        wall = g.rfind(35, row, node + 1)
                        if wall < 0:
                            wall = row - 1
                        if node - wall > 6:
                            above = g[wall - width + 1:node - width] \
                                .translate(OPEN).rfind(1)
                            below = g[wall + width + 1:node + width] \
                                .translate(OPEN).rfind(1)
                            stop = wall + 1
                            if above >= 0:
                                stop = max(stop, wall + 1 + above)
                            if below >= 0:
                                stop = max(stop, wall + 1 + below)
                            hit = g.rfind(2, wall, node + 1)
                            if hit >= 0:
                                stop = max(stop, hit)
                            if stop < node:
                                g[stop + 1:node + 1] = b"\x05" * (node - stop)
                                length += node - stop
                                prev, node = stop + 1, stop
                                continue
                    g[node] = 5
                    prev, node = node, nxt
                    length += 1
                nd = cur + length
                if dist[node] < 0 or nd < dist[node]:
                    dist[node] = nd
                    buckets.setdefault(nd, []).append(node)
                    pending += 1
    return -1


