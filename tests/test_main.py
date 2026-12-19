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


if __name__ == "__main__":
    unittest.main()
