# 32 Road Networks: Fastest Python Shortest Paths

![make.fun](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)
![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/rsronihasan5/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-entry/rank.svg)
![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/rsronihasan5/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5-entry/reward.svg)

Entry for the make.fun competition
[32 Road Networks: Fastest Python Shortest Paths](https://make.fun/c/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5).

## Task

Each run reads the single `<id>.in` file in the input directory. It holds
up to 32 maps; each map has up to 5,000 nodes, up to 25,000 directed roads
(lengths 0 to 10^6, self-loops and parallel roads allowed) and 1–10 hubs.
For every map the program writes one line to `<id>.out`:

```
reachable_count distance_sum
```

— how many nodes are reachable from any hub, and the sum of their
shortest distances. Lowest CPU time wins among entries that pass every
hidden test, so the whole design is about shaving constant factors in
pure-stdlib Python.

## Algorithm

Multi-source Dijkstra per map (all hubs start at distance 0), with two
paths chosen by map shape:

- **General maps** — binary heap over packed-integer entries
  `(dist << 13) | node`, adjacency lists of packed-integer roads
  `(weight << 13) | node`. No tuples are allocated per road or per heap
  push, and the C heap compares plain ints. Stale heap entries are
  skipped by comparing against the settled distance, and the loop stops
  as soon as every node is settled instead of draining stale entries.
- **Dense small maps** (`N <= 160` and `M > 4·N²`, i.e. many parallel
  roads) — parallels are collapsed into a min-weight matrix while
  parsing, then heap-free O(N²) Dijkstra runs: `min()`/`index()` C scans
  pick the next node and one list comprehension relaxes its row. This
  removes the parallel-road relaxations that dominate tiny dense maps
  (measured ~19% faster on N=50, M=25,000 maps).

Trivial maps (no roads, or every node a hub) skip the graph entirely:
the road tokens are consumed from the stream so the next map parses
correctly, but no adjacency is built and no Dijkstra runs (~2x faster
on an all-hubs map at 75k roads). Repeated hubs are also guarded: a
duplicate hub never enters the heap twice, so it cannot inflate the
settled-node count and trip the early exit prematurely.

Zero-length roads, self-loops, parallel roads and unreachable components
need no special cases: relaxations only fire on strict improvement, and
unreachable nodes simply keep the `INF` sentinel.

## Where the time goes

Parsing is roughly 40% of runtime at hidden-test scale, so it is
streamed: `map(int, data.split())` converts lazily in C, and
`zip(it, it, it)` over an `itertools.islice` pulls road triples without
materialising a list of every integer in the file (~9% faster end to end
than building the full int list first). Weight-first edge packing
measured consistently faster than node-first packing. The final
aggregation uses C loops — `dist.count(INF)` and
`sum(dist) - INF * unreachable` — instead of a Python loop over nodes.
Imports are kept to `os`, `heapq` and `itertools.islice`, because
interpreter start and import time count against the per-case cap.

Variants that were benchmarked and rejected (details in
[BENCHMARKS.md](BENCHMARKS.md)): tuple edges/heap entries, a Dial
bucket queue for small weights (tracking the max weight cost more on
ordinary maps than the bucket queue saved on zero-weight maps), sorting
adjacency lists by weight, binding `list.append` methods, `divmod`
edge decoding, and `eval`-based parsing (10x slower than `map(int, …)`).

## Verification

- All 3 public examples reproduce their reference `.out` files exactly.
- 609 correctness cases pass against an independent reference
  implementation: 9 hand-written edge cases (single node, M=0, S=N,
  self-loops, zero-length roads, parallel roads, isolated hub,
  duplicate hubs, every node a hub) plus 600
  random multi-map cases covering dense-branch sizes and weight ranges
  0, 0–1, 0–5, 0–100 and 0–10^6. A compact version lives in
  `tests/test_solve.py`.
- Synthetic cases mimicking every hidden-test kind at 30k–80k roads per
  case run in 36–79 ms each locally (best of 7); see
  [BENCHMARKS.md](BENCHMARKS.md).

## Layout

- `main.py` — the whole program, single file, stdlib only.
- `BENCHMARKS.md` — measured timings and the variant comparison.
- `tests/test_solve.py` — self-contained correctness check.
- `LICENSE` — MIT.
