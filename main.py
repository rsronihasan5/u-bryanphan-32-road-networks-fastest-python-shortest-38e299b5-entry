"""Fastest multi-source shortest paths over up to 32 road networks.

For each map, print "<reachable_count> <distance_sum>": how many nodes are
reachable from any hub, and the sum of their shortest distances.

Design (all choices benchmarked at hidden-test scale, 30k-80k roads/case;
see BENCHMARKS.md):

* Streaming parse: ``map(int, data.split())`` converts lazily in C, and
  ``zip(it, it, it)`` over an ``islice`` pulls road triples without ever
  materialising a list of every integer in the file.  This beat building
  the full int list first by ~9% end to end.
* Packed edges: each road is one int, ``(w << 13) | v`` (v < 5000 < 8192),
  so adjacency lists hold plain ints -- no tuple allocation per road.
  Weight-first packing measured consistently faster than node-first.
* Packed heap entries: ``(dist << 13) | node``, so the C heap compares
  plain ints instead of tuples.
* Dense small maps (N <= 160 and M > 4*N*N, i.e. many parallel roads)
  collapse parallels into a min-weight matrix during the parse and run
  heap-free O(N^2) Dijkstra: ``min``/``index`` (C scans) pick the next
  node and one list comprehension relaxes its row.  This removes the
  parallel-road relaxations that dominate tiny dense maps.
* Trivial maps skip the graph entirely: with no roads, or with every
  node a hub, the answer is ``"<distinct hubs> 0"``.  The road tokens
  still have to be consumed from the stream so the next map parses
  correctly, but no adjacency list is built and no Dijkstra runs --
  measured ~2x faster on an all-hubs map at hidden scale (75k roads),
  at the cost of one branch per map on ordinary maps.
* The answer is aggregated with C loops: ``dist.count(INF)`` for the
  unreachable count and ``sum(dist) - INF * unreachable`` for the total,
  instead of a Python loop over every node.
* Imports are kept to os / heapq / itertools.islice; interpreter start
  and import time count against the per-case cap.

Zero-length roads, self-loops, parallel roads and unreachable components
need no special cases: Dijkstra with non-negative weights handles them,
and a relaxation only fires on a strict improvement.
"""

from heapq import heapify, heappop, heappush
from itertools import islice
from os import environ, listdir, makedirs

# Larger than any real distance: a shortest path uses at most N-1 roads
# of length <= 10^6, so distances stay below 5*10^9 << INF.
INF = 1 << 34


def solve(data):
    """Return the output text for one input file's bytes."""
    it = map(int, data.split())
    out = []
    push = heappush
    pop = heappop
    for _ in range(next(it)):
        n = next(it)
        m = next(it)
        s = next(it)
        hubs = [next(it) for _ in range(s)]
        roads = islice(it, 3 * m)

        if m == 0 or s == n and len(set(hubs)) == n:
            # No roads, or every node is a hub: all hubs are reachable
            # at distance 0 and nothing else is.  Consume the road
            # tokens so the next map starts at the right place.
            for _ in roads:
                pass
            out.append(f"{len(set(hubs))} 0")
            continue

        if n <= 160 and m > 4 * n * n:
            # Dense map: keep only the cheapest parallel road per pair.
            mat = [[INF] * n for _ in range(n)]
            for u, v, w in zip(roads, roads, roads):
                row = mat[u]
                if w < row[v]:
                    row[v] = w
            dist = [INF] * n
            for h in hubs:
                dist[h] = 0
            used = bytearray(n)
            count = 0
            total = 0
            for _ in range(n):
                d = min(dist)          # C scan for the closest unsettled
                if d >= INF:
                    break              # everything left is unreachable
                v = dist.index(d)      # C scan for its position
                used[v] = 1
                count += 1
                total += d
                row = mat[v]
                # Relax the whole row; settled nodes are pinned to INF so
                # the next min() scan skips them.  Their true distances
                # are already accumulated in count/total above.
                dist = [INF if u else (x if x <= d + w else d + w)
                        for x, w, u in zip(dist, row, used)]
            out.append(f"{count} {total}")
            continue

        adj = [[] for _ in range(n)]
        for u, v, w in zip(roads, roads, roads):
            adj[u].append((w << 13) | v)

        dist = [INF] * n
        heap = []
        for h in hubs:
            if dist[h]:
                # First sighting of this hub (dist is still INF).
                # A repeated hub must not enter the heap twice: the
                # duplicate pop would count as another settled node
                # and could trip the settled == n early exit before
                # every reachable node was actually settled.
                dist[h] = 0
                heap.append(h)         # packed entry (0 << 13) | hub
        heapify(heap)

        settled = 0
        while heap:
            e = pop(heap)
            v = e & 8191
            d = e >> 13
            if d != dist[v]:
                continue               # stale entry, already improved
            settled += 1
            if settled == n:
                break                  # no need to drain stale entries
            for ed in adj[v]:
                nv = ed & 8191
                nd = d + (ed >> 13)
                if nd < dist[nv]:
                    dist[nv] = nd
                    push(heap, (nd << 13) | nv)

        unreachable = dist.count(INF)
        out.append(f"{n - unreachable} {sum(dist) - INF * unreachable}")

    return "\n".join(out) + "\n"


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    name = next(f for f in listdir(in_dir) if f.endswith(".in"))
    with open(f"{in_dir}/{name}", "rb") as fh:
        data = fh.read()
    makedirs(out_dir, exist_ok=True)
    with open(f"{out_dir}/{name[:-3]}.out", "wb") as fh:
        fh.write(solve(data).encode())


if __name__ == "__main__":
    main()
