import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MAIN = os.path.join(ROOT, "main.py")
KIT = os.environ.get(
    "FUTO_KIT",
    os.path.join(
        ROOT, "..", "kit",
        "u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989-kit",
    ),
)
PY = os.environ.get("FUTO_PY", sys.executable)


def read(path):
    with open(path, "rb") as fh:
        return fh.read()


def run_entry(in_bytes, name):
    with tempfile.TemporaryDirectory() as din, tempfile.TemporaryDirectory() as dout:
        with open(os.path.join(din, name + ".in"), "wb") as fh:
            fh.write(in_bytes)
        env = dict(os.environ, MAKEFUN_INPUT_DIR=din, MAKEFUN_OUTPUT_DIR=dout)
        subprocess.run([PY, "-P", "-s", MAIN], env=env, check=True)
        return read(os.path.join(dout, name + ".out"))


class TestExamples(unittest.TestCase):
    def test_examples(self):
        for name in ("ex1-brief", "ex2-edges", "p1-practice"):
            inp = read(os.path.join(KIT, "examples", "input", name + ".in"))
            want = read(os.path.join(KIT, "examples", "reference", name + ".out"))
            got = run_entry(inp, name)
            self.assertEqual(got, want, name)
            self.assertEqual(got.split(), want.split(), name)

    def test_env_io(self):
        inp = read(os.path.join(KIT, "examples", "input", "ex1-brief.in"))
        want = read(os.path.join(KIT, "examples", "reference", "ex1-brief.out"))
        self.assertEqual(run_entry(inp, "zz-9"), want)
        env = {k: v for k, v in os.environ.items()
               if k not in ("MAKEFUN_INPUT_DIR", "MAKEFUN_OUTPUT_DIR")}
        if not os.path.isdir("/input"):
            res = subprocess.run([PY, "-P", "-s", MAIN], input=inp, env=env,
                                 capture_output=True, check=True)
            self.assertEqual(res.stdout, want)


DATA = os.path.join(ROOT, "bench", "data")


def check_grids(test, in_bytes, out_bytes):
    """Independent re-check: Latin rows/columns, givens kept, inequalities hold."""
    toks = list(map(int, in_bytes.split()))
    outs = list(map(int, out_bytes.split()))
    t = toks[0]
    p = 1
    o = 0
    for _ in range(t):
        n, k = toks[p], toks[p + 1]
        p += 2
        given = toks[p:p + n * n]
        p += n * n
        qs = [toks[p + 4 * q:p + 4 * q + 4] for q in range(k)]
        p += 4 * k
        g = outs[o:o + n * n]
        o += n * n
        want = list(range(1, n + 1))
        for r in range(n):
            test.assertEqual(sorted(g[r * n:r * n + n]), want)
            test.assertEqual(sorted(g[r::n]), want)
        for i in range(n * n):
            if given[i]:
                test.assertEqual(g[i], given[i])
        for r1, c1, r2, c2 in qs:
            test.assertLess(g[r1 * n + c1], g[r2 * n + c2])
    test.assertEqual(o, len(outs))


class TestGenerated(unittest.TestCase):
    def test_generated_vs_oracle(self):
        for name in ("mixed", "s06"):
            path = os.path.join(DATA, name + ".in")
            if not os.path.exists(path):
                self.skipTest("run bench/gen.py first")
            inp = read(path)
            got = run_entry(inp, name)
            self.assertEqual(got, read(os.path.join(DATA, name + ".sol")), name)
            check_grids(self, inp, got)

    def test_determinism(self):
        path = os.path.join(DATA, "s04.in")
        if not os.path.exists(path):
            self.skipTest("run bench/gen.py first")
        inp = read(path)
        self.assertEqual(run_entry(inp, "s04"), run_entry(inp, "s04"))

    def test_refmimic_examples(self):
        ref = os.path.join(ROOT, "bench", "refmimic.py")
        for name in ("ex1-brief", "ex2-edges", "p1-practice"):
            inp = read(os.path.join(KIT, "examples", "input", name + ".in"))
            want = read(os.path.join(KIT, "examples", "reference", name + ".out"))
            with tempfile.TemporaryDirectory() as din, tempfile.TemporaryDirectory() as dout:
                with open(os.path.join(din, name + ".in"), "wb") as fh:
                    fh.write(inp)
                env = dict(os.environ, MAKEFUN_INPUT_DIR=din, MAKEFUN_OUTPUT_DIR=dout)
                subprocess.run([PY, "-P", "-s", ref], env=env, check=True)
                self.assertEqual(read(os.path.join(dout, name + ".out")).split(), want.split())


if __name__ == "__main__":
    unittest.main()
