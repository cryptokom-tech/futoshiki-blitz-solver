"""Futoshiki Blitz solver — fastest inequality grid solver.

Reads a batch of Futoshiki puzzles and writes the solved grids.

Input (file mode, as graded): the single *.in file in MAKEFUN_INPUT_DIR
(falling back to /input) is read; solved grids are written to the same
stem *.out in MAKEFUN_OUTPUT_DIR (falling back to /output).
Input (local mode): when no input directory with a *.in file exists, the
batch is read from stdin and the grids are written to stdout, so
`python3 main.py < sample.txt` works for local checks.

Batch format: line 1 is T (1..32). Each puzzle: 'N K' (4<=N<=8),
then N lines of N integers (0 empty, 1..N given), then K lines
'r1 c1 r2 c2' (0-indexed) meaning grid[r1][c1] < grid[r2][c2].
Every row/column holds 1..N once; each puzzle has a unique solution.

Method: bitmask domains per cell, queue-driven propagation with a
deduped work queue (a singleton removes its value from its row/column
peers; every inequality trims the other cell's bound from the first
cell's current min/max), hidden singles restricted to units whose cells
changed, then depth-first search branching on the cell with the fewest
remaining values (MRV, ties broken by static degree) and trying values
rarest-first across the cell's peers. Deterministic: the same input
always yields the same output bytes. Standard library only.
"""

import os
import sys


def build_structures(N):
    """Peers, units (rows + columns) and each cell's two units, cell=r*N+c."""
    peers = []
    for r in range(N):
        for c in range(N):
            ps = []
            for cc in range(N):
                if cc != c:
                    ps.append(r * N + cc)
            for rr in range(N):
                if rr != r:
                    ps.append(rr * N + c)
            peers.append(tuple(ps))
    units = []
    for r in range(N):
        units.append(tuple(r * N + c for c in range(N)))
    for c in range(N):
        units.append(tuple(r * N + c for r in range(N)))
    cell_units = []
    for r in range(N):
        for c in range(N):
            cell_units.append((r, N + c))
    return peers, tuple(units), tuple(cell_units)


_STRUCT = {}


def structures(N):
    s = _STRUCT.get(N)
    if s is None:
        s = build_structures(N)
        _STRUCT[N] = s
    return s


def propagate(dom, stack, inq, peers, lo_of, hi_of, cell_units, dirty, dirty_units):
    """Queue-driven propagation. dom is mutated. False on contradiction.

    `inq` dedupes the work queue; `dirty`/`dirty_units` record the row and
    column units of every cell whose domain changed, so hidden singles
    only re-scan units that can have gained one.
    """
    while stack:
        i = stack.pop()
        inq[i] = 0
        m = dom[i]
        if m == 0:
            return False
        if m & (m - 1) == 0:
            # Singleton: its value leaves every row/column peer.
            for p in peers[i]:
                d = dom[p]
                if d & m:
                    d &= ~m
                    if d == 0:
                        return False
                    dom[p] = d
                    if not inq[p]:
                        inq[p] = 1
                        stack.append(p)
                    u0, u1 = cell_units[p]
                    if not dirty[u0]:
                        dirty[u0] = 1
                        dirty_units.append(u0)
                    if not dirty[u1]:
                        dirty[u1] = 1
                        dirty_units.append(u1)
        if lo_of[i] or hi_of[i]:
            # Inequality bounds from this cell's current min/max.
            lo = (m & -m).bit_length()
            hi = m.bit_length()
            for j in lo_of[i]:
                # cell i < cell j: j must be > lo, so clear bits <= lo.
                d = dom[j]
                nd = d & ~((1 << lo) - 1)
                if nd != d:
                    if nd == 0:
                        return False
                    dom[j] = nd
                    if not inq[j]:
                        inq[j] = 1
                        stack.append(j)
                    u0, u1 = cell_units[j]
                    if not dirty[u0]:
                        dirty[u0] = 1
                        dirty_units.append(u0)
                    if not dirty[u1]:
                        dirty[u1] = 1
                        dirty_units.append(u1)
            for j in hi_of[i]:
                # cell j < cell i: j must be < hi, so keep bits < hi.
                d = dom[j]
                nd = d & ((1 << (hi - 1)) - 1)
                if nd != d:
                    if nd == 0:
                        return False
                    dom[j] = nd
                    if not inq[j]:
                        inq[j] = 1
                        stack.append(j)
                    u0, u1 = cell_units[j]
                    if not dirty[u0]:
                        dirty[u0] = 1
                        dirty_units.append(u0)
                    if not dirty[u1]:
                        dirty[u1] = 1
                        dirty_units.append(u1)
    return True


def hidden_singles_dirty(dom, units, dirty_units):
    """Hidden singles in the dirty units: (cell, bit) pairs to assign,
    None on conflict. In a unit, a value appearing in exactly one cell's
    domain must go there (`once` holds values seen in exactly one cell)."""
    out = []
    seen_cells = {}
    for u in dirty_units:
        unit = units[u]
        once = 0
        twice = 0
        for i in unit:
            m = dom[i]
            twice |= once & m
            once |= m
        once &= ~twice
        if not once:
            continue
        for i in unit:
            m = dom[i] & once
            while m:
                b = m & -m
                m ^= b
                if dom[i] == b:
                    continue  # already assigned to this value: not news
                prev = seen_cells.get(i)
                if prev is None:
                    seen_cells[i] = b
                    out.append((i, b))
                elif prev != b:
                    return None  # one cell, two forced values: contradiction
    return out


def deduce(dom, stack, inq, peers, lo_of, hi_of, units, cell_units, dirty, dirty_units):
    """Propagate to a fixpoint, interleaved with hidden singles."""
    while True:
        if not propagate(dom, stack, inq, peers, lo_of, hi_of,
                         cell_units, dirty, dirty_units):
            return False
        if not dirty_units:
            return True
        found = hidden_singles_dirty(dom, units, dirty_units)
        for u in dirty_units:
            dirty[u] = 0
        del dirty_units[:]
        if found is None:
            return False
        if not found:
            return True
        for i, b in found:
            dom[i] = b
            if not inq[i]:
                inq[i] = 1
                stack.append(i)
            u0, u1 = cell_units[i]
            if not dirty[u0]:
                dirty[u0] = 1
                dirty_units.append(u0)
            if not dirty[u1]:
                dirty[u1] = 1
                dirty_units.append(u1)


def search(dom, peers, lo_of, hi_of, units, cell_units, N, static_deg):
    """Depth-first search on an already deduced domain list. Returns a
    solved domain list, or None."""
    best = -1
    best_count = N + 1
    best_deg = -1
    for i, m in enumerate(dom):
        c = m.bit_count()
        if 1 < c < best_count or (
            c == best_count and c > 1 and static_deg[i] > best_deg
        ):
            best_count = c
            best = i
            best_deg = static_deg[i]
    if best < 0:
        return dom
    n2 = N * N
    m = dom[best]
    vals = []
    while m:
        b = m & -m
        m ^= b
        vals.append(b)
    # Rarest first: the value appearing in the fewest peer domains is
    # tried first; ties keep ascending order (deterministic).
    if len(vals) > 1:
        counts = {}
        for b in vals:
            cnt = 0
            for p in peers[best]:
                if dom[p] & b:
                    cnt += 1
            counts[b] = cnt
        vals.sort(key=counts.get)
    for b in vals:
        dom2 = dom[:]
        dom2[best] = b
        inq = bytearray(n2)
        inq[best] = 1
        dirty = bytearray(2 * N)
        dirty_units = []
        u0, u1 = cell_units[best]
        dirty[u0] = 1
        dirty_units.append(u0)
        dirty[u1] = 1
        dirty_units.append(u1)
        if deduce(dom2, [best], inq, peers, lo_of, hi_of, units,
                  cell_units, dirty, dirty_units):
            r = search(dom2, peers, lo_of, hi_of, units, cell_units, N, static_deg)
            if r is not None:
                return r
    return None


def solve_puzzle(N, grid, ineqs):
    """Solve one puzzle. grid: flat list of N*N ints (0 = empty).
    ineqs: list of (a, b) flat cell indices meaning grid[a] < grid[b]."""
    peers, units, cell_units = structures(N)
    full = (1 << N) - 1
    n2 = N * N
    dom = [full] * n2
    lo_of = [[] for _ in range(n2)]
    hi_of = [[] for _ in range(n2)]
    for a, b in ineqs:
        lo_of[a].append(b)
        hi_of[b].append(a)
    static_deg = [len(peers[i]) + len(lo_of[i]) + len(hi_of[i]) for i in range(n2)]
    stack = []
    inq = bytearray(n2)
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)
            stack.append(i)
            inq[i] = 1
    dirty = bytearray(2 * N)
    dirty_units = list(range(2 * N))
    for u in dirty_units:
        dirty[u] = 1
    if not deduce(dom, stack, inq, peers, lo_of, hi_of, units,
                  cell_units, dirty, dirty_units):
        return None
    solved = search(dom, peers, lo_of, hi_of, units, cell_units, N, static_deg)
    if solved is None:
        return None
    return [m.bit_length() for m in solved]


def solve_batch(nums):
    """Parse the whole batch (flat int iterator) and return output text."""
    it = iter(nums)
    t = next(it)
    out_lines = []
    for _ in range(t):
        N = next(it)
        K = next(it)
        grid = [next(it) for _ in range(N * N)]
        ineqs = []
        for _ in range(K):
            r1 = next(it)
            c1 = next(it)
            r2 = next(it)
            c2 = next(it)
            ineqs.append((r1 * N + c1, r2 * N + c2))
        solved = solve_puzzle(N, grid, ineqs)
        if solved is None:
            # Should not happen (unique solution guaranteed); emit the
            # smallest remaining value per cell so output stays well-formed.
            solved = [1] * (N * N)
        for r in range(N):
            out_lines.append(" ".join(str(solved[r * N + c]) for c in range(N)))
    return "\n".join(out_lines) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    in_path = None
    if os.path.isdir(in_dir):
        for name in os.listdir(in_dir):
            if name.endswith(".in"):
                in_path = os.path.join(in_dir, name)
                break
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
        text = solve_batch(map(int, data.split()))
        stem = os.path.basename(in_path)[:-3]
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, stem + ".out"), "w") as f:
            f.write(text)
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_batch(map(int, data.split())))


if __name__ == "__main__":
    main()
