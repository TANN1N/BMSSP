from dataclasses import dataclass
from typing import List, Iterable

@dataclass
class Edge:
    to: int
    w: float

class Graph:
    """
    Directed graph using adjacency lists.
    Vertices are 0..n-1.
    """
    def __init__(self, n: int):
        self.n = n
        self.adj: List[List[Edge]] = [[] for _ in range(n)]

    def add_edge(self, u: int, v: int, w: float) -> None:
        assert w >= 0.0, "This skeleton assumes non-negative weights."
        self.adj[u].append(Edge(v, w))

    def out_edges(self, u: int) -> Iterable[Edge]:
        return self.adj[u]