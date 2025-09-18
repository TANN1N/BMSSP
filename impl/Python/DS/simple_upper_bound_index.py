from typing import List, Tuple, Dict, Optional
import bisect

class SimpleUpperBoundIndex:
    """
    Simplified 'balanced BST' over block upper bounds (max_val).
    Maintains a sorted list of (max_val, block_id) pairs.
    For skeleton only: O(log B) ops via bisect. Ties handled by (max_val, id).
    """
    def __init__(self):
        self.keys: List[Tuple[float, int]] = []  # sorted
        self.id_to_key: Dict[int, Tuple[float, int]] = {}

    def insert(self, block_id: int, upper: float) -> None:
        key = (upper, block_id)
        # If exists, delete first
        if block_id in self.id_to_key:
            self.delete(block_id)
        i = bisect.bisect_left(self.keys, key)
        self.keys.insert(i, key)
        self.id_to_key[block_id] = key

    def delete(self, block_id: int) -> None:
        if block_id not in self.id_to_key:
            return
        key = self.id_to_key.pop(block_id)
        i = bisect.bisect_left(self.keys, key)
        if i < len(self.keys) and self.keys[i] == key:
            self.keys.pop(i)

    def first_block_with_upper_ge(self, value: float) -> Optional[int]:
        """
        Return the earliest block_id whose upper_bound >= value,
        or None if all upper < value.
        """
        i = bisect.bisect_left(self.keys, (value, -1))
        if i < len(self.keys):
            return self.keys[i][1]
        return None

    def min_upper(self) -> float:
        if not self.keys:
            return float("inf")
        return self.keys[0][0]

    def is_empty(self) -> bool:
        return not self.keys