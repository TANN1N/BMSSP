from .block import Block
from .simple_upper_bound_index import SimpleUpperBoundIndex
from typing import Dict, List, Tuple, Iterable, Optional
from collections import deque

class PartialOrderQueue:
    """
    DS-B (Lemma 3.3-like) skeleton.
    - D0: deque of blocks, used only by BatchPrepend (new minimum values).
    - D1: list of blocks, supports Insert/Split via upper-bound index.
    Invariants (simplified skeleton version):
    - All values in D0 blocks <= all values in D1 blocks.
    - For D1, block.max_val is nondecreasing along the list (enforced via index).
    - Blocks are individually unsorted; we maintain min/max per block.
    """
    def __init__(self):
        self.M: int = 0
        self.B: float = float("inf")
        self.D0: deque[Block] = deque()
        self.D1: List[Block] = []
        self.index = SimpleUpperBoundIndex()
        self._next_id = 0
        self._block_id: Dict[int, int] = {}  # id -> position in D1
        self._id_of: Dict[int, int] = {}     # position -> id
        self.sizeN: int = 0  # total pairs count (approx., maintained lazily)

    # --------------- Initialization ---------------

    def initialize(self, M: int, B: float) -> None:
        assert M >= 1
        self.M = M
        self.B = B
        self.D0.clear()
        self.D1.clear()
        self.index = SimpleUpperBoundIndex()
        self._next_id = 0
        self._block_id.clear()
        self._id_of.clear()
        self.sizeN = 0

    # --------------- Helpers ---------------

    def _new_block_D1(self) -> Tuple[int, int]:
        blk = Block()
        self.D1.append(blk)
        pos = len(self.D1) - 1
        bid = self._next_id
        self._next_id += 1
        self._block_id[bid] = pos
        self._id_of[pos] = bid
        # insert into index with -inf upper (empty)
        self.index.insert(bid, blk.max_val)
        return bid, pos

    def _ensure_at_least_one_block_D1(self) -> None:
        if not self.D1:
            self._new_block_D1()

    def _block_by_id(self, block_id: int) -> Block:
        pos = self._block_id[block_id]
        return self.D1[pos]

    def _update_block_upper(self, block_id: int) -> None:
        blk = self._block_by_id(block_id)
        self.index.insert(block_id, blk.max_val)

    def _split_block(self, block_id: int) -> None:
        """
        Split D1[block_id] into two blocks along its median value.
        For skeleton: we use sorting to find the median (O(M log M)).
        Replace with deterministic linear-time selection for optimality.
        """
        blk = self._block_by_id(block_id)
        if len(blk) <= self.M:
            return  # nothing to do

        # 1) find median
        vals = [v for _, v in blk.pairs]
        vals_sorted = sorted(vals)  # TODO: replace with median-of-medians
        med = vals_sorted[len(vals_sorted) // 2]

        # 2) partition
        left = Block()
        right = Block()
        for (k, v) in blk.pairs:
            if v <= med:
                left.append(k, v)
            else:
                right.append(k, v)

        # Ensure each <= ceil(M/2) if you want stricter balancing;
        # for skeleton we accept any split that reduces size.

        # 3) place [left, right] in D1 at the same position
        pos = self._block_id[block_id]

        # remove old index entry
        self.index.delete(block_id)

        # replace blk with left
        self.D1[pos] = left
        # keep same id for left
        self._id_of[pos] = block_id
        self._update_block_upper(block_id)

        # insert right block just after
        # assign new id for right
        new_id = self._next_id
        self._next_id += 1
        self.D1.insert(pos + 1, right)
        # fix id maps (shift subsequent positions)
        for p in range(len(self.D1) - 1, pos + 1, -1):
            old_id = self._id_of.get(p - 1)
            if old_id is not None:
                self._id_of[p] = old_id
                self._block_id[old_id] = p
        self._id_of[pos + 1] = new_id
        self._block_id[new_id] = pos + 1

        # add right block to index
        self.index.insert(new_id, right.max_val)

    def _find_block_id_for_value(self, value: float) -> Optional[int]:
        """
        Find the first D1 block whose upper bound >= value.
        If none (all upper < value), return None.
        """
        return self.index.first_block_with_upper_ge(value)

    # --------------- Public API ---------------

    def insert(self, key: int, value: float) -> None:
        """
        Insert (key, value) into D1 respecting cross-block ordering.
        Amortized O(max{1, log(N/M)}) in the ideal implementation.
        """
        self.sizeN += 1
        self._ensure_at_least_one_block_D1()

        bid = self._find_block_id_for_value(value)
        if bid is None:
            # Append to the last block
            last_pos = len(self.D1) - 1
            last_id = self._id_of[last_pos]
            blk = self.D1[last_pos]
            blk.append(key, value)
            self._update_block_upper(last_id)
            if len(blk) > self.M:
                self._split_block(last_id)
            return

        # Insert into the located block
        blk = self._block_by_id(bid)
        blk.append(key, value)
        self._update_block_upper(bid)
        if len(blk) > self.M:
            self._split_block(bid)

    def batch_prepend(self, pairs: Iterable[Tuple[int, float]]) -> None:
        """
        All incoming values are strictly less than current global minimum.
        We build small blocks (size ≤ ceil(M/2)) and push them to D0 (front).
        """
        # Chunk size for new blocks (≤ ceil(M/2))
        max_chunk = max(1, (self.M + 1) // 2)
        chunk: List[Tuple[int, float]] = []
        for (k, v) in pairs:
            chunk.append((k, v))
            if len(chunk) >= max_chunk:
                blk = Block()
                for (kk, vv) in chunk:
                    blk.append(kk, vv)
                self.D0.appendleft(blk)
                self.sizeN += len(chunk)
                chunk = []
        if chunk:
            blk = Block()
            for (kk, vv) in chunk:
                blk.append(kk, vv)
            self.D0.appendleft(blk)
            self.sizeN += len(chunk)

    def pull(self) -> Tuple[List[int], float]:
        """
        Pop up to M keys with the smallest values across DS-B.
        Returns (keys, x) where x is the lower bound for remaining values
        (i.e., next "boundary"); if empty, x = self.B.
        NOTE: returns only keys; values can be read from external arrays.
        """
        taken: List[int] = []
        remaining_quota = self.M

        # 1) Prefer D0 blocks (known to be globally smallest)
        while remaining_quota > 0 and self.D0:
            blk = self.D0[0]
            # extract up to remaining_quota pairs
            out = blk.pop_some(remaining_quota)
            taken.extend([k for (k, _) in out])
            remaining_quota -= len(out)
            if len(blk) == 0:
                self.D0.popleft()

        if remaining_quota == 0:
            # still elements remain, compute next boundary x
            x = self._next_boundary_lower_bound()
            return taken, x

        # 2) If quota remains, take from the first D1 block(s)
        while remaining_quota > 0 and self.D1:
            # find the first non-empty block (by position)
            first_pos = None
            for pos, blk in enumerate(self.D1):
                if len(blk) > 0:
                    first_pos = pos
                    break
            if first_pos is None:
                break  # D1 empty
            blk = self.D1[first_pos]
            out = blk.pop_some(remaining_quota)
            taken.extend([k for (k, _) in out])
            remaining_quota -= len(out)
            # update index for this block
            bid = self._id_of[first_pos]
            self._update_block_upper(bid)

        # If nothing left anywhere, return B
        if not self.D0 and all(len(blk) == 0 for blk in self.D1):
            return taken, self.B

        # Otherwise, compute the next boundary x
        x = self._next_boundary_lower_bound()
        return taken, x

    def delete(self, key: int) -> None:
        """
        Optional: delete one occurrence of 'key' from DS.
        Not strictly required for the top-level algorithm in this skeleton.
        """
        # TODO: maintain key→(block,pos) index if you need arbitrary deletions.
        raise NotImplementedError("Arbitrary Delete is not implemented in this skeleton.")

    # --------------- Boundary helper ---------------

    def _next_boundary_lower_bound(self) -> float:
        """
        Compute a lower bound x on the next smallest value remaining in D.
        For D0: it's min of front block's min_val (if any).
        For D1: it's min upper bound (since blocks are ordered by max).
        The true next min is >= min(D0.front.min, D1.min_upper).
        """
        x0 = self.D0[0].min_val if self.D0 else float("inf")
        x1 = self.index.min_upper() if not self.index.is_empty() else float("inf")
        return min(x0, x1)