"""Seeded Futoshiki puzzle generator plus an independent solution counter.

count_solutions shares no code with main.py: it recomputes each empty cell's
candidates from scratch (row, column, filled neighbours, and the end-value rule
for empty neighbours) and re-checks every full grid against all rules.

Uniqueness while generating uses refmimic.solve_all (counting up to 2) for speed;
every finished puzzle is then re-verified with count_solutions.
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refmimic  # noqa: E402


def count_solutions(n, grid, ineqs, limit=2):
    g = list(grid)
    nn = n * n
    lt = [[] for _ in range(nn)]  # lt[i]: cells that must be smaller than i
    gt = [[] for _ in range(nn)]  # gt[i]: cells that must be larger than i
    for r1, c1, r2, c2 in ineqs:
        a = r1 * n + c1
        b = r2 * n + c2
        gt[a].append(b)
        lt[b].append(a)
    count = [0]

    def cands(i):
        r, c = divmod(i, n)
        used = set()
        for k in range(n):
            used.add(g[r * n + k])
            used.add(g[k * n + c])
        out = []
        for v in range(1, n + 1):
            if v in used:
                continue
            ok = True
            for j in gt[i]:  # i < j
                if g[j]:
                    if not v < g[j]:
                        ok = False
                        break
                elif v == n:
                    ok = False
                    break
            if ok:
                for j in lt[i]:  # j < i
                    if g[j]:
                        if not g[j] < v:
                            ok = False
                            break
                    elif v == 1:
                        ok = False
                        break
            if ok:
                out.append(v)
        return out

    def full_ok():
        for r in range(n):
            if sorted(g[r * n:r * n + n]) != list(range(1, n + 1)):
                return False
        for c in range(n):
            if sorted(g[c::n]) != list(range(1, n + 1)):
                return False
        for r1, c1, r2, c2 in ineqs:
            if not g[r1 * n + c1] < g[r2 * n + c2]:
                return False
        return True

    def rec():
        if count[0] >= limit:
            return
        best = None
        for i in range(nn):
            if g[i] == 0:
                cs = cands(i)
                if not cs:
                    return
                if best is None or len(cs) < len(best[1]):
                    best = (i, cs)
        if best is None:
            if full_ok():
                count[0] += 1
            return
        i, cs = best
        for v in cs:
            g[i] = v
            rec()
            g[i] = 0
            if count[0] >= limit:
                break

    rec()
    return count[0]


def random_latin(rng, n):
    g = [0] * (n * n)

    def fill(i):
        if i == n * n:
            return True
        r, c = divmod(i, n)
        vals = list(range(1, n + 1))
        rng.shuffle(vals)
        for v in vals:
            if all(g[r * n + k] != v for k in range(c)) and all(
                g[k * n + c] != v for k in range(r)
            ):
                g[i] = v
                if fill(i + 1):
                    return True
                g[i] = 0
        return False

    fill(0)
    return g


BUDGET = 150  # node budget per uniqueness proof; unproven means "keep the clue"


def unique(n, grid, ineqs):
    refmimic.NODES[0] = 0
    refmimic.MAX_NODES[0] = BUDGET
    try:
        return len(refmimic.solve_all(n, grid, ineqs, 2)) == 1
    except refmimic.Budget:
        return False
    finally:
        refmimic.MAX_NODES[0] = 0


def make_puzzle(rng, n, ineq_prob, extra_clues=0):
    sol = random_latin(rng, n)
    allq = []
    for r in range(n):
        for c in range(n):
            for dr, dc in ((0, 1), (1, 0)):
                r2, c2 = r + dr, c + dc
                if r2 < n and c2 < n and rng.random() < ineq_prob:
                    if sol[r * n + c] < sol[r2 * n + c2]:
                        allq.append((r, c, r2, c2))
                    else:
                        allq.append((r2, c2, r, c))
    grid = [0] * (n * n)
    order = list(range(n * n))
    rng.shuffle(order)
    for i in order:
        if unique(n, grid, allq):
            break
        grid[i] = sol[i]
    # remove clues one at a time in shuffled order
    clues = [("g", i) for i in range(n * n) if grid[i]] + [
        ("q", k) for k in range(len(allq))
    ]
    rng.shuffle(clues)
    keep_q = [True] * len(allq)
    for kind, x in clues:
        if kind == "g":
            old = grid[x]
            grid[x] = 0
            cur = [q for q, k in zip(allq, keep_q) if k]
            if not unique(n, grid, cur):
                grid[x] = old
        else:
            keep_q[x] = False
            cur = [q for q, k in zip(allq, keep_q) if k]
            if not unique(n, grid, cur):
                keep_q[x] = True
    ineqs = [q for q, k in zip(allq, keep_q) if k]
    empties = [i for i in range(n * n) if not grid[i]]
    rng.shuffle(empties)
    for i in empties[:extra_clues]:
        grid[i] = sol[i]
    return grid, ineqs, sol


def node_count(n, grid, ineqs):
    refmimic.NODES[0] = 0
    refmimic.solve_all(n, grid, ineqs, 1)
    return refmimic.NODES[0]


def render(puzzles):
    out = [str(len(puzzles))]
    sols = []
    for n, grid, ineqs, sol in puzzles:
        out.append("%d %d" % (n, len(ineqs)))
        for r in range(n):
            out.append(" ".join(map(str, grid[r * n:r * n + n])))
        for q in ineqs:
            out.append(" ".join(map(str, q)))
        for r in range(n):
            sols.append(" ".join(map(str, sol[r * n:r * n + n])))
    return "\n".join(out) + "\n", "\n".join(sols) + "\n"


def hard8(rng, min_nodes=50):
    while True:
        grid, ineqs, sol = make_puzzle(rng, 8, 0.6)
        if node_count(8, grid, ineqs) >= min_nodes:
            return (8, grid, ineqs, sol)


def plain(rng, ns, prob, extra=0):
    n = rng.choice(ns)
    grid, ineqs, sol = make_puzzle(rng, n, prob, extra)
    return (n, grid, ineqs, sol)


# (file, count, sizes, ineq_prob, extra_clues, hard8_count)
SUITE = [
    ("s01", 20, [8], 0.6, 0, 2),
    ("s02", 30, [5, 6, 7, 8], 0.35, 0, 2),  # a third with K=0, handled below
    ("s03", 25, [7, 8], 0.15, 6, 2),
    ("s04", 30, [8], 0.35, 0, 2),
    ("s05", 30, [7, 7, 7, 6, 8], 0.35, 0, 2),
    ("s06", 8, [8], 0.1, 0, 8),
    ("s07", 25, [6, 7, 8], 0.35, 4, 2),
    ("s08", 30, [4, 5, 6, 7, 8], 0.35, 0, 2),
    ("s09", 20, [5, 6, 7, 8], 0.2, 0, 2),
    ("s10", 25, [5, 6, 7, 8], 0.2, 0, 2),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261217)
    ap.add_argument("--out", default="bench/data")
    ap.add_argument("--verify", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    allp = {}
    for idx, (name, cnt, ns, prob, extra, nh) in enumerate(SUITE):
        rng = random.Random(args.seed * 100 + idx)
        puz = [hard8(rng) for _ in range(nh)]
        while len(puz) < cnt:
            p = prob
            if name == "s02" and len(puz) % 3 == 0:
                p = 0.0
            puz.append(plain(rng, ns, p, extra))
        rng.shuffle(puz)
        allp[name] = puz
        text, sol = render(puz)
        with open(os.path.join(args.out, name + ".in"), "w") as fh:
            fh.write(text)
        with open(os.path.join(args.out, name + ".sol"), "w") as fh:
            fh.write(sol)
        print(name, len(puz), "puzzles", flush=True)
    rng = random.Random(args.seed)
    mixed = [plain(rng, [4, 5, 6, 7, 8], rng.choice([0.0, 0.2, 0.4, 0.6])) for _ in range(24)]
    mixed.append(hard8(rng))
    text, sol = render(mixed)
    with open(os.path.join(args.out, "mixed.in"), "w") as fh:
        fh.write(text)
    with open(os.path.join(args.out, "mixed.sol"), "w") as fh:
        fh.write(sol)
    allp["mixed"] = mixed
    if args.verify:
        for name, puz in allp.items():
            for n, grid, ineqs, sol in puz:
                assert count_solutions(n, grid, ineqs, 2) == 1, name
        print("independent oracle: every puzzle has exactly one solution")


if __name__ == "__main__":
    main()
