# Futoshiki Blitz: Bitmask Queue Propagation + MRV Backtracking, 4x4-8x8, 32 Grids/Run

[![make.fun](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/TanZhiYu98/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/TanZhiYu98/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

Solves batches of up to 32 Futoshiki grids (4x4 to 8x8, unique solution each) with the least CPU. Standard library only (`sys`, `os`, `gc`).

## Approach

- Each cell's candidates are an int bitmask in one flat list.
- A work queue holds the cells whose mask shrank. A cell that becomes a single value removes it from its row and column.
- Each inequality `a < b` pushes bounds across: `b` loses every value at or below the lowest of `a`, and `a` loses every value at or above the highest of `b`. Both use 256-entry lookup tables, and the bounds also work through empty cells.
- When the queue is empty, the search branches on the first cell with the fewest candidates (MRV), smallest value first, on a copy of the list (`dom[:]`).
- Dead ends are detected as soon as a mask reaches zero. When every cell is a single value, propagation has already checked rows, columns and inequalities.
- `gc` is disabled, input is read once and output is written once.
- No randomness, so two runs write identical bytes.
- Hidden-singles scans, root probing and a degree tie-break were built and measured (see below) and left out because they did not beat this version beyond noise.

## Run

```
python3.13 -P -s main.py          # reads $MAKEFUN_INPUT_DIR/<id>.in (default /input), writes $MAKEFUN_OUTPUT_DIR/<id>.out (default /output)
python3.13 -P -s main.py < in > out   # fallback when /input is missing: stdin -> stdout
python3.13 bench/gen.py --out bench/data --verify       # seeded puzzles + independent solution-count oracle
python3.13 tests/test_main.py -v
python3.13 bench/bench.py --reps 9 --progs null,refmimic,main --counts --files bench/data/s*.in <kit>/examples/input/p1-practice.in
```

## Measured locally (not the grader)

Net CPU = run CPU minus a do-nothing Python run, median of 9 runs, summed over 10 generated files plus `p1-practice` on this machine. `refmimic` is my reading of the reference sweep solver.

| | aggregate net CPU | slowest single wall |
|---|---|---|
| refmimic | 1405.1 ms | 0.290 s |
| main.py | 154.1 ms | 0.043 s |

Ratio main/refmimic: 0.110. All outputs matched the oracle solutions.

Variant comparison (5-9 runs, same files; the three close variants differ by under 3% in the nine-run comparison, within noise; the five-run spread exceeded 3%):

| variant | aggregate net CPU (5 runs / 9 runs) |
|---|---|
| A: no hidden singles (shipped) | 166.3 / 160.5 ms |
| B: + hidden singles | 161.1 / 162.0 ms |
| D: B + degree tie-break | 159.2 / 158.0 ms |
| C: B + root probing | 351.7 ms (5 runs) |

Hidden singles cut search nodes by roughly 10x (for example 170 against 1736 on `p1-practice`) but cost the same CPU overall.

The grader's wall times and the hidden tests are not measured here, and the paid-place gap is unknown.
