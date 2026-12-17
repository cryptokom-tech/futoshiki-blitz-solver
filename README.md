# Futoshiki Blitz Solver

[![Futoshiki Blitz](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Rank](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/cryptokom-tech/futoshiki-blitz-solver/rank.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
[![Reward](https://make.fun/badge/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989/cryptokom-tech/futoshiki-blitz-solver/reward.svg)](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)

A fast Futoshiki (inequality Latin-square) solver in a single Python file,
built for the [Futoshiki Blitz: Fastest Inequality Grid Solver](https://make.fun/bounty/u-bryanphan-futoshiki-blitz-fastest-inequality-grid-e089a989)
bounty on make.fun.

## How it works

`main.py` reads a batch of puzzles — from `/input/<id>.in` when graded
(`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`, falling back to `/input` /
`/output`), or from stdin when run by hand — and writes the solved grids
to `/output/<id>.out` (or stdout).

- **Bitmask domains** — each cell's possible values are one integer mask.
- **Queue-driven propagation** — a singleton removes its value from its
  row/column peers; every inequality trims the other cell's bound from
  the first cell's current min/max, carried through empty cells. The work
  queue is deduped and only units whose cells changed are re-scanned.
- **Hidden singles** — in every row/column, a value with exactly one
  possible cell is placed there.
- **Search** — depth-first, branching on the cell with the fewest values
  (MRV, ties by static degree) and trying values rarest-first across the
  cell's peers. Deterministic: the same input always yields the same bytes.

Standard library only; runs as `python3 -P -s main.py`.

## Local results

All three public examples match the kit's reference outputs token for
token. On self-generated hard batches (minimal-clue 8x8 puzzles, the same
shape as the hidden tests), whole runs including interpreter startup:

| batch | puzzles | wall time |
| --- | --- | --- |
| 20x 8x8, few givens, many inequalities | 20 | 0.33 s |
| 32x mixed 4–8, minimal clues | 32 | 0.23 s |
| 32x 8x8, minimal clues | 32 | 0.19 s |
| practice file (31 puzzles) | 31 | 0.05 s |

Every batch is far inside the 1.9 s per-test cap, and two runs on the same
input write byte-identical output.

## License

MIT — see [LICENSE](LICENSE).
