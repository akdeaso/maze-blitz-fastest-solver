import os

# Bitboard bidirectional BFS by default: a maze is one big integer, open
# cells are 1 bits, walls and row-end newlines are 0 bits, and one BFS
# layer is a few shifts/ands.  If after 32 layers both frontiers are
# still only a few cells wide the maze is a corridor system, where
# big-integer layers waste work on the whole board, so it restarts with
# a corridor engine: chain-walking Dijkstra for one-cell-wide corridors
# (straight runs are jumped with C-level find), per-cell bidirectional
# BFS for wider ones.  Both BFS engines expand one layer from each end
# in strict alternation, which makes the first frontier touch exact.
BITS = bytes.maketrans(b".SE#\n", b"11100")

in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name = [n for n in os.listdir(in_dir) if n.endswith(".in")][0]
data = open(os.path.join(in_dir, name), "rb").read()

pos = data.find(b"\n")
count = int(data[:pos])
pos += 1
answers = []

for _ in range(count):
    space = data.find(b" ", pos)
    nl = data.find(b"\n", space)
    rows = int(data[pos:space])
    cols = int(data[space + 1:nl])
    width = cols + 1            # row stride, newline included
    size = rows * width
    grid = data[nl + 1:nl + 1 + size]
    pos = nl + 1 + size

    free = int(grid.translate(BITS), 2)
    front_a = 1 << (size - 1 - grid.find(b"S"))
    front_b = 1 << (size - 1 - grid.find(b"E"))
    avail_a = free ^ front_a
    avail_b = free ^ front_b

    # One dilation layer: y holds right+down neighbours, and
    # y >> (width + 1) turns those into left+up neighbours.
    dist = 0
    answer = -1
    narrow32 = 99
    while front_a and front_b:
        y = front_a << 1 | front_a << width
        front_a = (y | y >> (width + 1)) & avail_a
        avail_a ^= front_a
        dist += 1
        if front_a & front_b:
            answer = dist
            break
        if not front_a:
            break
        y = front_b << 1 | front_b << width
        front_b = (y | y >> (width + 1)) & avail_b
        avail_b ^= front_b
        dist += 1
        if front_b & front_a:
            answer = dist
            break
        if dist in (32, 64, 128) and size > 2000:
            narrow = front_a.bit_count() + front_b.bit_count()
            if dist == 32:
                narrow32 = narrow
            if (narrow <= 4 if dist == 32 else narrow <= 6 and narrow32 <= 6) \
                    and dist < 128 and free.bit_count() * 100 <= 56 * rows * cols:
                from corridor import solve_chains
                answer = solve_chains(grid, width)
                break
            if narrow <= 8 and size > 10000 and dist == 32:
                from corridor import solve_cells
                answer = solve_cells(grid, width)
                break
    answers.append(str(answer))

with open(os.path.join(out_dir, name[:-3] + ".out"), "w") as fh:
    fh.write("\n".join(answers) + "\n")
