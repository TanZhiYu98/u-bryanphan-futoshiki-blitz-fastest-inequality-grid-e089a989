import sys
import os
import gc

HIDDEN_SINGLES = True
PROBE_ROOT = False
DEGREE = False

POP = [bin(m).count("1") for m in range(256)]
VAL = {1 << k: k + 1 for k in range(8)}
ABOVE_MIN = [0] * 256
BELOW_MAX = [0] * 256
for _m in range(1, 256):
    ABOVE_MIN[_m] = ~(((_m & -_m) << 1) - 1) & 255
    BELOW_MAX[_m] = (1 << (_m.bit_length() - 1)) - 1
STR = [str(v) for v in range(9)]

_TABLES = {}


def tables(n):
    t = _TABLES.get(n)
    if t is None:
        peers = []
        for i in range(n * n):
            r, c = divmod(i, n)
            peers.append(
                tuple([r * n + k for k in range(n) if k != c]
                      + [k * n + c for k in range(n) if k != r])
            )
        units = [tuple(range(r * n, r * n + n)) for r in range(n)]
        units += [tuple(range(c, n * n, n)) for c in range(n)]
        t = (tuple(peers), tuple(units), (1 << n) - 1)
        _TABLES[n] = t
    return t


def propagate(dom, queue, peers, gt, lt, units, full):
    pop = queue.pop
    push = queue.append
    while True:
        while queue:
            i = pop()
            d = dom[i]
            if d & (d - 1) == 0:
                for p in peers[i]:
                    e = dom[p]
                    if e & d:
                        e ^= d
                        if not e:
                            return False
                        dom[p] = e
                        push(p)
            g = gt[i]
            if g:
                keep = ABOVE_MIN[d]
                for j in g:
                    e = dom[j]
                    ne = e & keep
                    if ne != e:
                        if not ne:
                            return False
                        dom[j] = ne
                        push(j)
            g = lt[i]
            if g:
                keep = BELOW_MAX[d]
                for j in g:
                    e = dom[j]
                    ne = e & keep
                    if ne != e:
                        if not ne:
                            return False
                        dom[j] = ne
                        push(j)
        if not HIDDEN_SINGLES:
            return True
        changed = False
        for unit in units:
            once = 0
            twice = 0
            for c in unit:
                d = dom[c]
                twice |= once & d
                once |= d
            if once != full:
                return False
            only = once & ~twice
            while only:
                b = only & -only
                only ^= b
                for c in unit:
                    if dom[c] & b:
                        if dom[c] != b:
                            dom[c] = b
                            push(c)
                            changed = True
                        break
        if not changed:
            return True


def solve(dom, queue, ctx):
    peers, gt, lt, units, full = ctx
    if not propagate(dom, queue, peers, gt, lt, units, full):
        return None
    best = -1
    bc = 9
    if DEGREE:
        bdeg = -1
        for i in range(len(dom)):
            c = POP[dom[i]]
            if 1 < c <= bc:
                deg = 0
                for p in peers[i]:
                    if dom[p] & (dom[p] - 1):
                        deg += 1
                if c < bc or deg > bdeg:
                    best = i
                    bc = c
                    bdeg = deg
    else:
        for i in range(len(dom)):
            c = POP[dom[i]]
            if 1 < c < bc:
                best = i
                bc = c
                if c == 2:
                    break
    if best < 0:
        return dom
    d = dom[best]
    while d:
        b = d & -d
        d ^= b
        child = dom[:]
        child[best] = b
        r = solve(child, [best], ctx)
        if r:
            return r
    return None


def solve_puzzle(n, grid, ineqs):
    peers, units, full = tables(n)
    nn = n * n
    dom = [full] * nn
    for i in range(nn):
        v = grid[i]
        if v:
            dom[i] = 1 << (v - 1)
    gl = [[] for _ in range(nn)]
    ll = [[] for _ in range(nn)]
    for r1, c1, r2, c2 in ineqs:
        a = r1 * n + c1
        b = r2 * n + c2
        gl[a].append(b)
        ll[b].append(a)
    gt = [tuple(x) for x in gl]
    lt = [tuple(x) for x in ll]
    ctx = (peers, gt, lt, units, full)
    if PROBE_ROOT:
        if not propagate(dom, list(range(nn)), peers, gt, lt, units, full):
            return None
        again = True
        while again:
            again = False
            for i in range(nn):
                d = dom[i]
                while d & (d - 1):
                    b = d & -d
                    d ^= b
                    child = dom[:]
                    child[i] = b
                    if not propagate(child, [i], peers, gt, lt, units, full):
                        dom[i] ^= b
                        if not propagate(dom, [i], peers, gt, lt, units, full):
                            return None
                        again = True
                        d = dom[i]
        return solve(dom, [], ctx)
    return solve(dom, list(range(nn)), ctx)


def parse(data):
    toks = list(map(int, data.split()))
    t = toks[0]
    p = 1
    out = []
    for _ in range(t):
        n = toks[p]
        k = toks[p + 1]
        p += 2
        grid = toks[p:p + n * n]
        p += n * n
        ineqs = [tuple(toks[p + 4 * q:p + 4 * q + 4]) for q in range(k)]
        p += 4 * k
        out.append((n, grid, ineqs))
    return out


def format_grids(results):
    chunks = []
    for n, dom in results:
        for r in range(n):
            chunks.append(" ".join([STR[VAL[dom[r * n + c]]] for c in range(n)]))
    return "\n".join(chunks) + "\n"


def main():
    gc.disable()
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = None
    try:
        for f in os.listdir(in_dir):
            if f.endswith(".in"):
                name = f
                break
    except OSError:
        name = None
    if name is None:
        data = sys.stdin.buffer.read()
    else:
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
    results = []
    for n, grid, ineqs in parse(data):
        results.append((n, solve_puzzle(n, grid, ineqs)))
    text = format_grids(results).encode()
    if name is None:
        sys.stdout.buffer.write(text)
    else:
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as fh:
            fh.write(text)


if __name__ == "__main__":
    main()
