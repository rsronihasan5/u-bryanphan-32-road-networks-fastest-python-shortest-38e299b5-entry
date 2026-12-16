# Benchmarks

Measured locally (Python 3.12, shared-CPU VM; the grader runs Python 3.13,
so treat these as relative, not absolute). Synthetic cases mimic each
hidden-test kind at hidden scale: roughly 75k roads per case unless noted.
Times are for `solve()` on the in-memory input bytes, best/median of 7.

## Final entry

| Case kind | Input | Best | Median |
| --- | ---: | ---: | ---: |
| Dense small, 3× (N=50, M=25,000) | 695 KiB | 36.4 ms | 36.7 ms |
| Dense, 3× (N=200, M=25,000) | 936 KiB | 48.6 ms | 49.4 ms |
| Dense, 3× (N=300, M=25,000) | 963 KiB | 51.8 ms | 52.0 ms |
| Largest, N=5000/4800/4600, M=25,000, 10 hubs | 1,203 KiB | 78.6 ms | 83.6 ms |
| Sparse, 3× (N=5000, M=25,000, 1 hub) | 985 KiB | 73.7 ms | 76.2 ms |
| Grid, 7× (N=4970, ~19.6k roads) — oversized, ~137k roads | 1,549 KiB | 107.7 ms | 111.1 ms |
| Chain + shortcuts, 3× (N=5000, M≈25,000) | 1,118 KiB | 75.1 ms | 80.9 ms |
| Zero-length roads (80% zero, rest 1–5), 3× (N=5000, M=25,000) | 846 KiB | 60.4 ms | 61.0 ms |
| Small weights 0–5, 3× (N=5000, M=25,000) | 846 KiB | 63.1 ms | 65.4 ms |
| 32 maps, 32× (N=1500, M=2,400) | 1,006 KiB | 75.5 ms | 78.4 ms |
| Separate parts (mostly unreachable), 3× (N=5000, M=25,000) | 854 KiB | 47.5 ms | 51.3 ms |
| Long roads 700k–1M, 3× (N=3000, M=25,000) | 1,190 KiB | 67.5 ms | 69.1 ms |

Sum of bests: 785.9 ms over the 12 synthetic cases. Parsing alone
(`list(map(int, data.split()))`) is ~27–35 ms of a typical case, which is
why the streaming parse matters.

## Variant comparison (iteration history)

Round 1 — list-of-ints parse, per case kind, best of 5:

- Tuple edges + tuple heap entries: baseline.
- Packed-int edges + packed-int heap: ~7–12% faster than tuples.
- \+ dense-matrix path for small dense maps: dense N=50 case 51.4 → 41.7 ms;
  no change at N=300, so the dense path is gated to `N <= 160, M > 4·N²`.
- \+ Dial bucket queue for max weight <= 16: zero-weight case ~71 → 68.5 ms,
  but tracking the max weight cost ~0.5–1 ms on every ordinary case.
  With only one zero-weight hidden case, that nets out negative — rejected.

Round 2 — parsing and edge building:

- `eval` after translating separators to commas: 312–603 ms parse vs
  25–41 ms for `map(int, data.split())` — rejected outright.
- Building adjacency via `zip(it, it, it)` triples: 4.07 ms vs 6.13 ms for
  index arithmetic per 25,000 roads.
- Streaming the whole parse (lazy `map` + `islice` triples, never building
  the full int list): ~9% faster end to end across all kinds
  (961 → 875 ms summed bests in that round).

Round 3 — micro-variants on the streaming design, best of 7 interleaved:

- Weight-first edge packing `(w << 13) | v` vs node-first `(v << 20) | w`:
  consistently 3–7% faster (e.g. zero-weight 64.3 → 59.4 ms, grid
  111.7 → 105.8 ms) — adopted.
- Sorting adjacency lists by weight: slower everywhere (sort overhead
  beats the saved heap pushes) — rejected.
- Binding `list.append` methods into a parallel list: slower — rejected.
- `divmod` edge decoding: slower or neutral — rejected.
- Early stop once all N nodes are settled: neutral within noise, kept
  because it provably skips draining stale heap entries on
  shortcut-heavy maps at a cost of one increment per settled node.

Round 4 — trivial maps and duplicate hubs:

- Shortcut for maps with no roads or with every node a hub: consume the
  road tokens from the stream, answer `"<distinct hubs> 0"`, build no
  adjacency and run no Dijkstra. On a synthetic all-hubs case
  (3× N=5000, M=25,000, S=N, ~75k roads) this measured 67.8–74.1 ms →
  31.9–37.8 ms best-of-15 (shared-CPU VM, so ranges across runs);
  interleaved A/B on sparse/dense/grid cases was neutral within noise
  (one branch per map).
- Duplicate-hub guard: a repeated hub previously entered the heap once
  per occurrence, so duplicate pops inflated the settled count and
  could trip the `settled == n` early exit before all reachable nodes
  were settled (e.g. hubs `[0, 0, 0]` on a 0–1–2 chain answered
  `2 5` instead of `3 17`). Hubs now enter the heap only on first
  sighting (`dist[h]` still INF); cost is one check per hub (≤10/map),
  ordinary-case timings unchanged within noise.

## Correctness

- 3/3 public examples match their reference outputs byte for byte.
- 609 cases vs an independent reference implementation (9 hand edge cases
  + 600 random multi-map cases incl. zero weights, parallel roads,
  self-loops, unreachable parts, M=0, S=N, duplicate hubs): all agree.
