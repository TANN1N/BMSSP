from typing import List, Tuple

class Block:
    """
    Unsorted block storing up to M pairs (key, value).
    We maintain block-level min and max for fast boundary checks.
    """
    __slots__ = ("pairs", "min_val", "max_val")

    def __init__(self):
        self.pairs: List[Tuple[int, float]] = []
        self.min_val: float = float("inf")
        self.max_val: float = float("-inf")

    def __len__(self) -> int:
        return len(self.pairs)

    def recalc_bounds(self) -> None:
        if not self.pairs:
            self.min_val = float("inf")
            self.max_val = float("-inf")
            return
        # O(size) scan (OK for skeleton)
        vs = [v for _, v in self.pairs]
        self.min_val = min(vs)
        self.max_val = max(vs)

    def append(self, key: int, value: float) -> None:
        self.pairs.append((key, value))
        if value < self.min_val:
            self.min_val = value
        if value > self.max_val:
            self.max_val = value

    def pop_some(self, k: int) -> List[Tuple[int, float]]:
        """
        Remove up to k elements from this block and return them.
        For skeleton simplicity we pop from the back (unordered).
        In practice you may want to pop the M smallest within the block,
        but the algorithm only needs cross-block ordering, not inner sort.
        """
        take = min(k, len(self.pairs))
        out = self.pairs[-take:]
        del self.pairs[-take:]
        self.recalc_bounds()
        return out