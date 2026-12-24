from heapq import heapify, heappop, heappush
from itertools import count

type Block = tuple[str, int, int]
type Path = tuple[Block, ...]


class PrefixCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.parents: dict[Block, Block | None] = {}
        self.children: dict[Block, int] = {}
        self.recency: dict[Block, int] = {}
        self.generation: dict[Block, int] = {}
        self.leaves: list[tuple[int, Block]] = []
        self.clock = count()
        self.evictions = 0

    def match(self, path: Path) -> int:
        for index, block in enumerate(path):
            if block not in self.parents:
                return index
        return len(path)

    def reserve(self, path: Path) -> int:
        if len(path) > self.capacity:
            raise ValueError("request exceeds physical capacity")
        hits = self.match(path)
        protected = path[hits - 1] if hits else None
        while len(self.parents) + len(path) - hits > self.capacity:
            self.evict(protected)
        for index, block in enumerate(path):
            if block not in self.parents:
                parent = path[index - 1] if index else None
                self.parents[block] = parent
                self.children[block] = 0
                self.generation[block] = next(self.clock)
                if parent is not None:
                    self.children[parent] += 1
            self.recency[block] = next(self.clock)
        if path and not self.children[path[-1]]:
            leaf = path[-1]
            heappush(self.leaves, (self.recency[leaf], leaf))
        if len(self.leaves) > self.capacity * 2:
            self.leaves = [(self.recency[block], block) for block in self.parents
                           if not self.children[block]]
            heapify(self.leaves)
        return hits

    def evict(self, protected: Block | None) -> None:
        saved = None
        while True:
            stamp, victim = heappop(self.leaves)
            if self.recency.get(victim) != stamp or self.children[victim]:
                continue
            if victim == protected:
                saved = (stamp, victim)
                continue
            break
        if saved is not None:
            heappush(self.leaves, saved)
        parent = self.parents.pop(victim)
        del self.children[victim]
        del self.recency[victim]
        del self.generation[victim]
        if parent is not None:
            self.children[parent] -= 1
            if not self.children[parent]:
                heappush(self.leaves, (self.recency[parent], parent))
        self.evictions += 1
