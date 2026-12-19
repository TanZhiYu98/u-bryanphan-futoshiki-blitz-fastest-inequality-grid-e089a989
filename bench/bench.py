"""Paired CPU benchmark: null, refmimic and main.py variants A-D.

Each program runs as `python3.13 -P -s <prog>` with MAKEFUN_* env pointing at a
temp dir holding just that file. CPU = delta of RUSAGE_CHILDREN (user + sys).
Programs are interleaved inside each rep; the median per (program, file) is used.
Variants are scratch copies of main.py with the module switches flipped.
"""
import argparse
import glob
import os
import resource
import statistics
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KIT = os.path.join(
    ROOT, "..", "kit",
    "u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989-kit",
)
PY = "/home/hatch/workspace/python313/python/bin/python3.13"
VAR_DIR = os.path.join(ROOT, "bench", "out", "variants")

VARIANTS = {
    "A": [("HIDDEN_SINGLES = True", "HIDDEN_SINGLES = False")],
    "B": [],
    "C": [("PROBE_ROOT = False", "PROBE_ROOT = True")],
    "D": [("DEGREE = False", "DEGREE = True")],
}


def make_variant(label, src_path):
    with open(src_path, "r") as fh:
        text = fh.read()
    for old, new in VARIANTS[label]:
        if old not in text:
            raise SystemExit(
                "variant switches were removed from main.py when A was chosen; "
                "run variants B-D against commit 'test: seeded generator...' via --src"
            )
        text = text.replace(old, new)
    os.makedirs(VAR_DIR, exist_ok=True)
    path = os.path.join(VAR_DIR, "main" + label + ".py")
    with open(path, "w") as fh:
        fh.write(text)
    return path


def program_path(name, src):
    if name == "null":
        os.makedirs(VAR_DIR, exist_ok=True)
        path = os.path.join(VAR_DIR, "null.py")
        with open(path, "w") as fh:
            fh.write("pass\n")
        return path
    if name == "refmimic":
        return os.path.join(HERE, "refmimic.py")
    if name == "main":
        return src
    return make_variant(name[len("main"):], src)


def run_once(prog, in_path):
    with tempfile.TemporaryDirectory() as din, tempfile.TemporaryDirectory() as dout:
        base = os.path.basename(in_path)
        with open(in_path, "rb") as a, open(os.path.join(din, base), "wb") as b:
            b.write(a.read())
        env = dict(os.environ, MAKEFUN_INPUT_DIR=din, MAKEFUN_OUTPUT_DIR=dout)
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        t0 = time.perf_counter()
        subprocess.run([PY, "-P", "-s", prog], env=env, check=True)
        wall = time.perf_counter() - t0
        r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
        outp = os.path.join(dout, base[:-3] + ".out")
        got = open(outp, "rb").read() if os.path.exists(outp) else b""
        return cpu, wall, got


def expected_for(path):
    base = os.path.splitext(path)[0]
    if os.path.exists(base + ".sol"):
        return open(base + ".sol", "rb").read()
    ref = os.path.join(KIT, "examples", "reference", os.path.basename(base) + ".out")
    return open(ref, "rb").read()


def counts(files):
    """In-process search node / propagate-call counts for main.py, plus refmimic nodes."""
    sys.path.insert(0, ROOT)
    sys.path.insert(0, HERE)
    import main as m
    import refmimic
    stat = {"prop": 0, "solve": 0}
    orig_prop = m.propagate
    orig_solve = m.solve

    def cp(*a):
        stat["prop"] += 1
        return orig_prop(*a)

    def cs(*a):
        stat["solve"] += 1
        return orig_solve(*a)

    m.propagate = cp
    m.solve = cs
    rows = {}
    for f in files:
        puz = m.parse(open(f, "rb").read())
        stat["prop"] = stat["solve"] = 0
        refmimic.NODES[0] = 0
        for n, grid, ineqs in puz:
            m.solve_puzzle(n, grid, ineqs)
            refmimic.solve_all(n, grid, ineqs, 1)
        rows[f] = (stat["solve"], stat["prop"], refmimic.NODES[0])
    m.propagate = orig_prop
    m.solve = orig_solve
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--progs", default="null,refmimic,mainA,mainB,mainC,mainD")
    ap.add_argument("--src", default=os.path.join(ROOT, "main.py"))
    ap.add_argument("--files", nargs="+", required=True)
    ap.add_argument("--report", default="")
    ap.add_argument("--counts", action="store_true")
    args = ap.parse_args()
    names = args.progs.split(",")
    paths = {n: program_path(n, args.src) for n in names}
    files = sorted(args.files)
    cpu = {(n, f): [] for n in names for f in files}
    wall = {(n, f): [] for n in names for f in files}
    bad = []
    for f in files:
        want = expected_for(f)
        for _ in range(args.reps):
            for n in names:
                c, w, got = run_once(paths[n], f)
                cpu[(n, f)].append(c)
                wall[(n, f)].append(w)
                if n != "null" and got.split() != want.split():
                    bad.append((n, f))
    med = {k: statistics.median(v) for k, v in cpu.items()}
    short = [os.path.basename(f)[:-3] for f in files]
    net = {}
    for n in names:
        if n == "null":
            continue
        for f in files:
            net[(n, f)] = med[(n, f)] - med[("null", f)]
    progs = [n for n in names if n != "null"]
    lines = []
    lines.append("net CPU ms per file (median of %d reps, minus null)" % args.reps)
    lines.append("%-10s" % "file" + "".join("%10s" % n for n in progs))
    for f, s in zip(files, short):
        lines.append("%-10s" % s + "".join("%10.1f" % (net[(n, f)] * 1000) for n in progs))
    agg = {n: sum(net[(n, f)] for f in files) for n in progs}
    lines.append("%-10s" % "AGGREGATE" + "".join("%10.1f" % (agg[n] * 1000) for n in progs))
    lines.append("null CPU ms (sum): %.1f" % (sum(med[("null", f)] for f in files) * 1000))
    if "refmimic" in agg:
        lines.append("ratio vs refmimic net: " + ", ".join(
            "%s=%.3f" % (n, agg[n] / agg["refmimic"]) for n in progs if n != "refmimic"))
    lines.append("slowest single wall (s): " + ", ".join(
        "%s=%.3f" % (n, max(max(wall[(n, f)]) for f in files)) for n in names))
    mains = [n for n in progs if n.startswith("main")]
    if mains:
        best = min(mains, key=lambda n: agg[n])
        lines.append("")
        lines.append("best variant by aggregate: %s (%.1f ms)" % (best, agg[best] * 1000))
        lines.append("per-case excess over best (ms, %% of best aggregate):")
        for f, s in zip(files, short):
            row = ["%s=%+.1f(%+.1f%%)" % (n, (net[(n, f)] - net[(best, f)]) * 1000,
                                           (net[(n, f)] - net[(best, f)]) / agg[best] * 100)
                   for n in mains if n != best]
            lines.append("  %-6s %s" % (s, "  ".join(row)))
        lines.append("leave-one-workload-out winner:")
        for f, s in zip(files, short):
            rest = {n: agg[n] - net[(n, f)] for n in mains}
            w = min(rest, key=lambda n: rest[n])
            lines.append("  without %-6s -> %s%s" % (s, w, "   <-- ranking changes" if w != best else ""))
    if args.counts:
        lines.append("")
        lines.append("counts (main.py as written): file, solve nodes, propagate calls, refmimic nodes")
        for f, (a, b, c) in counts(files).items():
            lines.append("  %-6s %8d %8d %8d" % (os.path.basename(f)[:-3], a, b, c))
    lines.append("")
    lines.append("output mismatches: %s" % (bad if bad else "none"))
    text = "\n".join(lines)
    print(text)
    if args.report:
        os.makedirs(os.path.dirname(args.report), exist_ok=True)
        with open(args.report, "w") as fh:
            fh.write(text + "\n")


if __name__ == "__main__":
    main()
