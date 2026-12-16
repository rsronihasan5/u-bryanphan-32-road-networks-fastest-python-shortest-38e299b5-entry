# Verification notes

Final checks run against the submitted `main.py` exactly as the harness
invokes it (`python3 -P -s main.py`, input/output dirs via
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`).

## Public examples

All three public examples reproduce their reference outputs byte for byte
(`diff` clean), end-to-end wall time including interpreter start:

| Example | Result | Wall time |
| --- | --- | ---: |
| ex1-brief | match | 31 ms |
| ex2-edges | match | 35 ms |
| p1-practice | match | 79 ms |

## Unprivileged run (uid/gid 65534)

Run as `nobody` via `setpriv --reuid=65534 --regid=65534 --clear-groups`
with the program copied to a world-traversable directory:

- Fresh output directory (did not exist beforehand): created by the
  program, exit 0, output matches the reference.
- Populated output directory (previous `.out` plus an unrelated file):
  exit 0, new output byte-identical to the first run, the unrelated file
  untouched, and the output directory itself never removed.

## Correctness sweep

`tests/test_solve.py` compares against an independent textbook Dijkstra:
9 hand edge cases (single node, M=0, S=N, self-loops, zero-length roads,
parallel roads, isolated hub, max-length roads, duplicate hubs, every
node a hub) and 600 seeded random
multi-map cases spanning dense-branch sizes (N up to 300, up to 50·N
roads) and weight ranges 0, 0–1, 0–5, 0–100, 0–10^6. All 609 agree.

## Tuning decisions locked in

- Streaming parse (`map(int, …)` + `islice` triples) over building the
  full integer list: ~9% end to end.
- Weight-first packed edges `(w << 13) | v`: 3–7% over node-first.
- Dense-matrix path gated to `N <= 160 and M > 4·N²`: big win on tiny
  dense maps, neutral-to-negative at N=300, hence the gate.
- Dial bucket queue, adjacency sorting, `append`-binding, `divmod`
  decoding and `eval` parsing were all benchmarked and rejected; see
  BENCHMARKS.md for the numbers.
