"""Self-contained correctness check: python3 tests/test_solve.py

Compares main.solve against an independent textbook Dijkstra on hand
edge cases and seeded random maps (zero weights, parallel roads,
self-loops, unreachable parts, M=0, S=N, dense-branch sizes).
"""

import heapq
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from main import solve  # noqa: E402


def reference(maps):
    out = []
    for n, hubs, edges in maps:
        adj = [[] for _ in range(n)]
        for u, v, w in edges:
            adj[u].append((v, w))
        dist = [None] * n
        heap = []
        for h in hubs:
            dist[h] = 0
            heap.append((0, h))
        heapq.heapify(heap)
        while heap:
            d, v = heapq.heappop(heap)
            if d != dist[v]:
                continue
            for nv, w in adj[v]:
                nd = d + w
                if dist[nv] is None or nd < dist[nv]:
                    dist[nv] = nd
                    heapq.heappush(heap, (nd, nv))
        reach = [d for d in dist if d is not None]
        out.append(f"{len(reach)} {sum(reach)}")
    return "\n".join(out) + "\n"


def encode(maps):
    lines = [str(len(maps))]
    for n, hubs, edges in maps:
        lines.append(f"{n} {len(edges)} {len(hubs)}")
        lines.append(" ".join(map(str, hubs)))
        lines += [f"{u} {v} {w}" for u, v, w in edges]
    return ("\n".join(lines) + "\n").encode()


def main():
    edge_maps = [
        [(1, [0], [])],
        [(5, [2], [])],                                    # M=0
        [(4, [0, 1, 2, 3], [(0, 1, 5), (2, 3, 7)])],      # S=N
        [(3, [0], [(0, 0, 0), (0, 1, 0), (1, 2, 0), (0, 2, 9)])],
        [(3, [0], [(0, 1, 10), (0, 1, 3), (0, 1, 7), (1, 2, 1)])],
        [(6, [5], [(0, 1, 1), (1, 2, 1)])],               # isolated hub
        [(2, [0], [(0, 1, 1000000), (1, 0, 1000000)])],
        [(3, [0, 0, 0], [(0, 1, 5), (1, 2, 7)])],          # duplicate hubs
        [(3, [0, 1, 2], [(0, 1, 5), (1, 2, 7)])],          # every node a hub
    ]
    cases = 0
    for maps in edge_maps:
        assert solve(encode(maps)) == reference(maps), maps
        cases += 1

    rng = random.Random(20261216)
    for trial in range(600):
        maps = []
        for _ in range(rng.randrange(1, 6)):
            n = rng.choice([1, 2, 3, 5, 10, 30, 80, 150, 300])
            m = min(rng.choice([0, 1, n, 5 * n, 50 * n, 2000]), 25000)
            s = rng.randrange(1, min(10, n) + 1)
            hubs = rng.sample(range(n), s)
            wmax = rng.choice([0, 1, 5, 100, 1000000])
            edges = [(rng.randrange(n), rng.randrange(n),
                      rng.randrange(wmax + 1) if wmax else 0)
                     for _ in range(m)]
            maps.append((n, hubs, edges))
        assert solve(encode(maps)) == reference(maps), trial
        cases += 1
    print(f"OK: {cases} cases agree with the reference implementation")


if __name__ == "__main__":
    main()
