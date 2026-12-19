import os
import sys

NODES = [0]


def sweep(dom, n, pairs):
    """Sweep every cell until nothing changes. False on contradiction."""
    nn = n * n
    changed = True
    while changed:
        changed = False
        for i in range(nn):
            d = dom[i]
            if d == 0:
                return False
            if d & (d - 1) == 0:
                r, c = divmod(i, n)
                for k in range(n):
                    for j in (r * n + k, k * n + c):
                        if j != i and dom[j] & d:
                            dom[j] &= ~d
                            changed = True
                            if dom[j] == 0:
                                return False
        for a, b in pairs:
            da = dom[a]
            db = dom[b]
            # a < b: a below max(b), b above min(a)
            na = da & ((1 << (db.bit_length() - 1)) - 1)
            nb = db & ~((((da & -da) << 1) - 1))
            if na != da:
                dom[a] = na
                changed = True
            if nb != db:
                dom[b] = nb
                changed = True
            if dom[a] == 0 or dom[b] == 0:
                return False
    return True


class Budget(Exception):
    pass


MAX_NODES = [0]  # 0 = unlimited


def search(dom, n, pairs, limit, found):
    NODES[0] += 1
    if MAX_NODES[0] and NODES[0] > MAX_NODES[0]:
        raise Budget()
    if not sweep(dom, n, pairs):
        return
    best = -1
    bc = 99
    for i in range(n * n):
        c = bin(dom[i]).count("1")
        if 1 < c < bc:
            best = i
            bc = c
    if best < 0:
        found.append(list(dom))
        return
    d = dom[best]
    while d:
        b = d & -d
        d ^= b
        child = list(dom)
        child[best] = b
        search(child, n, pairs, limit, found)
        if len(found) >= limit:
            return


def solve_all(n, grid, ineqs, limit=1):
    dom = [(1 << n) - 1] * (n * n)
    for i, v in enumerate(grid):
        if v:
            dom[i] = 1 << (v - 1)
    pairs = [(r1 * n + c1, r2 * n + c2) for r1, c1, r2, c2 in ineqs]
    found = []
    search(dom, n, pairs, limit, found)
    return [[d.bit_length() for d in s] for s in found]


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [f for f in os.listdir(in_dir) if f.endswith(".in")]
    with open(os.path.join(in_dir, names[0]), "rb") as fh:
        toks = list(map(int, fh.read().split()))
    t = toks[0]
    p = 1
    lines = []
    for _ in range(t):
        n, k = toks[p], toks[p + 1]
        p += 2
        grid = toks[p:p + n * n]
        p += n * n
        ineqs = [toks[p + 4 * q:p + 4 * q + 4] for q in range(k)]
        p += 4 * k
        sol = solve_all(n, grid, ineqs, 1)[0]
        for r in range(n):
            lines.append(" ".join(map(str, sol[r * n:r * n + n])))
    with open(os.path.join(out_dir, names[0][:-3] + ".out"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
