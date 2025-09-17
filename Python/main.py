from __future__ import annotations

from Graph import Graph
from DS import PartialOrderQueue

from typing import Dict, List, Tuple, Set
import math
import heapq

class SSSP:
    """
    Holds the global state shared across recursion levels.
    """
    def __init__(self, G: Graph, s: int):
        self.G = G
        self.n = G.n
        self.s = s
        
        # Let k := ⌊log^(1/3)(n)⌋ and t := ⌊log^(2/3)(n)⌋ 
        self.k = max(1, int((math.log(max(2, self.n))) ** (1.0/3.0)))
        self.t = max(1, int((math.log(max(2, self.n))) ** (2.0/3.0)))
        
        self.d_hat: List[float] = [float("inf")] * self.n
        self.complete: List[bool] = [False] * self.n

        self.d_hat[self.s] = 0.0
        self.complete[self.s] = True

        self.DS = PartialOrderQueue()

    # --- BaseCase (l == 0) ---
    def base_case(self, B: float, S: List[int]) -> Tuple[float, Set[int]]:
        """
        BaseCase: S must be a singleton {x}, and x is complete.
        Perform a small Dijkstra from x and collect up to k+1 vertices
        with distance < B (using <= in relax).
        """
        assert len(S) == 1
        x = S[0]
        assert self.complete[x]

        U0: Set[int] = set()
        H: List[Tuple[float, int]] = []
        heapq.heappush(H, (self.d_hat[x], x))
        seen: Set[int] = set()

        while H and len(U0) < self.k + 1:
            du, u = heapq.heappop(H)
            if u in seen:
                continue
            seen.add(u)
            U0.add(u)

            for e in self.G.out_edges(u):
                cand = du + e.w
                if cand <= self.d_hat[e.to] and cand < B:
                    if cand < self.d_hat[e.to]:
                        self.d_hat[e.to] = cand
                    heapq.heappush(H, (self.d_hat[e.to], e.to))

        if len(U0) <= self.k:
            # success up to B
            return B, U0
        else:
            # cut at the largest distance inside U0
            max_d = max(self.d_hat[v] for v in U0)
            U = {v for v in U0 if self.d_hat[v] < max_d}
            return max_d, U

    # --- FindPivots ---
    def find_pivots(self, B: float, S: List[int]) -> Tuple[List[int], Set[int]]:
        """
        k rounds of BF-style relax confined to edges reachable from S.
        Return (P, W):
            - P ⊆ S = pivot roots whose shortest-path subtrees have size ≥ k
            - W = vertices visited within bound B during k rounds
        NOTE: This is a simplified skeleton; in a full implementation
        you may want to work on the layered frontier to avoid revisits.
        """
        W: Set[int] = set(S)
        frontier: Set[int] = set(S)

        for _ in range(self.k):
            next_frontier: Set[int] = set()
            for u in frontier:
                for e in self.G.out_edges(u):
                    cand = self.d_hat[u] + e.w
                    # BF-style: relax without strict B filter for d_hat,
                    # but limit W growth using B.
                    if cand <= self.d_hat[e.to]:
                        if cand < self.d_hat[e.to]:
                            self.d_hat[e.to] = cand
                        if cand < B:
                            if e.to not in W:
                                next_frontier.add(e.to)
                            W.add(e.to)
            frontier = next_frontier
            if len(W) > self.k * len(S):
                # S is already "large enough" in this sense
                return list(S), W

        # Build a lightweight parent forest (optional in skeleton)
        # Criterion: count nodes in each S-rooted region using a reverse BFS.
        # For skeleton, we approximate: mark pivot if many descendants were seen.
        # You should replace this with an actual subtree-size computation.
        P: List[int] = []
        threshold = self.k
        contrib: Dict[int, int] = {s: 0 for s in S}
        # crude: attribute each w in W to an arbitrary s in S with smallest d_hat[s]
        # (replace with proper predecessor tracking for correctness in full impl)
        s0 = min(S, key=lambda x: self.d_hat[x])
        contrib[s0] = len(W)
        for s in S:
            if contrib.get(s, 0) >= threshold:
                P.append(s)
        if not P:
            # fallback: at least keep one pivot to make progress
            P = [s0]
        return P, W

    # --- BMSSP(l, B, S) ---
    def bmssp(self, l: int, B: float, S: List[int]) -> Tuple[float, Set[int]]:
        """
        Boundary-limited SSSP subroutine at level l.
        Returns (B_prime, U) where U are vertices finalized with d_hat < B_prime.
        """
        if l == 0:
            return self.base_case(B, S)

        # 1) Find pivots and W (work-limited expansion)
        P, W = self.find_pivots(B, S)

        # 2) Initialize DS-B
        M = 1 << max(0, (l - 1) * self.t)  # 2^{(l-1)*t} -- enormous; clamp if needed
        # To keep skeleton runtime sane, we clamp M to a small multiple of n
        M = min(M, max(1, 4 * self.n))
        self.DS.initialize(M, B)

        for x in P:
            self.DS.insert(x, self.d_hat[x])

        U: Set[int] = set()

        while True:
            S_i, B_i = self.DS.pull()  # S_i: up to M smallest keys
            if not S_i:
                # success execution
                B_prime = B
                break

            # Pulled vertices are now considered complete
            for u in S_i:
                if not self.complete[u]:
                    self.complete[u] = True

            # 3) Recurse
            B_i_prime, U_i = self.bmssp(l - 1, B_i, S_i)
            for u in U_i:
                self.complete[u] = True
            U |= U_i

            # 4) Batch relax edges from U_i
            batch_pairs: List[Tuple[int, float]] = []
            for u in U_i:
                for e in self.G.out_edges(u):
                    cand = self.d_hat[u] + e.w
                    if cand <= self.d_hat[e.to]:
                        if cand < self.d_hat[e.to]:
                            self.d_hat[e.to] = cand
                        if B_i <= cand < B:
                            self.DS.insert(e.to, cand)
                        elif B_i_prime <= cand < B_i:
                            batch_pairs.append((e.to, cand))

            # 5) BatchPrepend
            if batch_pairs:
                self.DS.batch_prepend(batch_pairs)

            # 6) Early stop if workload too large (skeleton threshold)
            # In the paper: |U| > k * 2^{l*t}. Here we clamp for sanity.
            if len(U) > self.k * (2 ** min(30, l * self.t)):
                B_prime = B_i_prime
                break

            # If DS is empty we will stop at next loop (handled above).

        # 7) Merge W under B'
        for x in W:
            if self.d_hat[x] < B_prime:
                U.add(x)
                self.complete[x] = True

        return B_prime, U

    # --- Top-level ---
    def run(self) -> List[float]:
        """
        Run a single BMSSP from s with l_top = ceil(log n / t).
        """
        if self.n == 0:
            return []
        # In theory, l_top ≈ log n / t. We clamp to >= 1.
        l_top = max(1, math.ceil((math.log(max(2, self.n))) / max(1, self.t)))
        # calls BMSSP with parameters l = ceil(log n) / t, S = {s}, B = inf.
        # Because |U| <= |V| = o(kn), it must be a successful execution.
        self.bmssp(l_top, float("inf"), [self.s])
        return self.d_hat


if __name__ == "__main__":
    # Tiny demo graph
    n = 5
    G = Graph(n)
    G.add_edge(0, 1, 2.0)
    G.add_edge(0, 2, 5.0)
    G.add_edge(1, 2, 1.0)
    G.add_edge(1, 3, 2.0)
    G.add_edge(2, 3, 1.0)
    G.add_edge(3, 4, 3.0)

    dist = SSSP(G, 0).run()
    print("Distances:", dist)
