"""Fastest maze shortest-path solver (make.fun program/v1).

Reads the single /input/<id>.in file (MAKEFUN_INPUT_DIR overrides the
directory for local grading), which holds one or more mazes separated by
exactly one empty line, and writes one answer line per maze to
/output/<id>.out: the number of moves in a shortest S->E path, or -1.

Algorithm, chosen per maze by wall density (measured on synthetic mazes
of the kinds the brief describes: open, sparse, lattice, random, looped,
perfect, serpentine, barrier):
  * no walls            -> Manhattan distance (exact on an open grid)
  * under 30% walls     -> A* with the Manhattan heuristic, which walks a
                           narrow band instead of flooding the grid; if it
                           expands too many cells (a hidden barrier or a
                           sealed exit), it gives up and a flood search
                           takes over, so the waste is bounded
  * 42% walls or more   -> plain level-by-level BFS (perfect mazes and
                           serpentine corridors, where searching from
                           both ends only adds bookkeeping)
  * in between          -> bidirectional BFS, expanding the smaller
                           frontier one whole level at a time

The grid is kept as one flat bytearray with a one-cell wall padding made
from the row separators themselves: each row keeps its trailing newline
byte (translated to wall), and one extra newline row is added above and
below.  Neighbours are then plain index arithmetic (+-1, +-stride) with
no bounds checks and no wrap-around, because every step off the grid or
across a row boundary lands on a padding wall byte.

Visited state for the bidirectional search is one list of ints: 0 means
unvisited, a positive value d+1 means reached from S in d moves, and a
negative value -(d+1) means reached from E in d moves.  When a level
expansion touches a cell owned by the other side, the best such contact
over the whole level is the shortest path length.
"""

import os

# Translate table: open cells ('.', 'S', 'E') become 1, everything else
# ('#', the newline row separators, padding) becomes 0 = wall.
_t = bytearray(256)
_t[46] = _t[83] = _t[69] = 1
_TABLE = bytes(_t)
del _t

_INF = 1 << 30


def _astar(g, stride, start, goal, grow, gcol, cap):
    """A* with Manhattan heuristic.  Returns the distance, -1 if the goal
    is unreachable, or None if the expansion cap is hit (caller falls
    back to bidirectional BFS)."""
    from heapq import heappop, heappush

    srow, scol = divmod(start, stride)
    heap = [(abs(srow - grow) + abs(scol - gcol), 0, start)]
    best = [_INF] * len(g)
    best[start] = 0
    pops = 0
    while heap:
        _, neg_g, u = heappop(heap)
        gu = -neg_g
        if gu != best[u]:
            continue
        if u == goal:
            return gu
        pops += 1
        if pops > cap:
            return None
        gu1 = gu + 1
        for nb in (u - 1, u + 1, u - stride, u + stride):
            if g[nb] and gu1 < best[nb]:
                best[nb] = gu1
                r, c = divmod(nb, stride)
                heappush(heap, (gu1 + abs(r - grow) + abs(c - gcol), -gu1, nb))
    return -1


def _single(g, stride, start, goal):
    """Plain level-by-level BFS; visited cells are turned into walls."""
    g[start] = 0
    front = [start]
    dist = 0
    while front:
        dist += 1
        nxt = []
        append = nxt.append
        for u in front:
            nb = u - 1
            if g[nb]:
                if nb == goal:
                    return dist
                g[nb] = 0
                append(nb)
            nb = u + 1
            if g[nb]:
                if nb == goal:
                    return dist
                g[nb] = 0
                append(nb)
            nb = u - stride
            if g[nb]:
                if nb == goal:
                    return dist
                g[nb] = 0
                append(nb)
            nb = u + stride
            if g[nb]:
                if nb == goal:
                    return dist
                g[nb] = 0
                append(nb)
        front = nxt
    return -1


def _bidirectional(g, stride, start, goal):
    """Bidirectional BFS over the padded byte grid g (1 = open, 0 = wall)."""
    dist = [0] * len(g)
    dist[start] = 1
    dist[goal] = -1
    front_a = [start]
    front_b = [goal]
    da = 0  # distance of every cell in front_a from S
    db = 0  # distance of every cell in front_b from E
    while front_a and front_b:
        if len(front_a) <= len(front_b):
            # Expand the S side by one level.
            nd = da + 2  # stored value for cells at distance da + 1
            best = _INF
            nxt = []
            append = nxt.append
            for u in front_a:
                nb = u - 1
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v < 0:
                        cand = da - v
                        if cand < best:
                            best = cand
                nb = u + 1
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v < 0:
                        cand = da - v
                        if cand < best:
                            best = cand
                nb = u - stride
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v < 0:
                        cand = da - v
                        if cand < best:
                            best = cand
                nb = u + stride
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v < 0:
                        cand = da - v
                        if cand < best:
                            best = cand
            if best != _INF:
                return best
            front_a = nxt
            da += 1
        else:
            # Expand the E side by one level.
            nd = -db - 2  # stored value for cells at distance db + 1
            best = _INF
            nxt = []
            append = nxt.append
            for u in front_b:
                nb = u - 1
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v > 0:
                        cand = db + v
                        if cand < best:
                            best = cand
                nb = u + 1
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v > 0:
                        cand = db + v
                        if cand < best:
                            best = cand
                nb = u - stride
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v > 0:
                        cand = db + v
                        if cand < best:
                            best = cand
                nb = u + stride
                if g[nb]:
                    v = dist[nb]
                    if v == 0:
                        dist[nb] = nd
                        append(nb)
                    elif v > 0:
                        cand = db + v
                        if cand < best:
                            best = cand
            if best != _INF:
                return best
            front_b = nxt
            db += 1
    return -1


def solve(chunk):
    """Shortest S->E move count for one maze (rows joined by b'\\n'), or -1."""
    nl = chunk.find(b"\n")
    stride = len(chunk) + 1 if nl < 0 else nl + 1
    start = chunk.find(b"S")
    goal = chunk.find(b"E")
    if start < 0 or goal < 0:
        # Malformed maze (missing endpoint): report unreachable instead
        # of letting divmod(-1, stride) fabricate a bogus position.
        # One predictable branch on already-computed values, so the
        # search hot paths below are unaffected.
        return -1
    srow, scol = divmod(start, stride)
    grow, gcol = divmod(goal, stride)
    manhattan = abs(srow - grow) + abs(scol - gcol)
    if manhattan == 1:
        return 1
    walls = chunk.count(b"#")
    if walls == 0:
        return manhattan

    # Pad with one wall row above and below; the newline bytes inside the
    # chunk become the left/right wall padding after translation.
    pad = b"\n" * stride
    g = bytearray(pad + chunk + pad).translate(_TABLE)
    start += stride
    goal += stride

    cells = len(chunk) - chunk.count(b"\n")
    if walls * 10 < cells * 3 and cells > 4000 and 40 < manhattan * 20 < cells:
        # Open enough that A* should walk a narrow band.  Cap its
        # expansions so a hidden barrier cannot make it slower than
        # flooding the grid.
        ans = _astar(g, stride, start, goal, grow + 1, gcol, cells // 8 + 2000)
        if ans is not None:
            return ans
    if cells <= 2000 or stride <= 4 or cells // (stride - 1) <= 3 \
            or walls * 100 >= cells * 42:
        return _single(g, stride, start, goal)
    return _bidirectional(g, stride, start, goal)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = next(n for n in os.listdir(in_dir) if n.endswith(".in"))
    with open(os.path.join(in_dir, name), "rb") as fh:
        data = fh.read()
    # Tolerate CRLF line endings and any number of trailing newlines;
    # neither can occur inside a maze, so normalising here (once, off
    # the hot path) keeps solve()'s stride arithmetic unchanged.
    data = data.replace(b"\r\n", b"\n").rstrip(b"\n")
    answers = [str(solve(maze)) for maze in data.split(b"\n\n")] if data else []
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name[:-2] + "out"), "wb") as fh:
        fh.write(("\n".join(answers) + "\n").encode())


if __name__ == "__main__":
    main()
